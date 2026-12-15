/// <reference lib="webworker" />
import { Sha256 } from './sha256';
import {
  CompositeSource,
  LruBlockSource,
  decodeVcdiffStream,
  maybeGunzipStream,
  type RandomAccessSource,
} from './vcdiff';
import type {
  FileInspectResult,
  PatchDoneResult,
  PatchPart,
  PatchProgressEvent,
  RomInspectResult,
} from './patcher-types';

interface SyncAccessHandleLike {
  write(buffer: ArrayBufferView, options?: { at?: number }): number;
  read(buffer: ArrayBufferView, options?: { at?: number }): number;
  flush(): void;
  close(): void;
  truncate(newSize: number): void;
  getSize(): number;
}

interface WritableStreamLike {
  write(data: Uint8Array): Promise<void>;
  close(): Promise<void>;
  abort?(): Promise<void>;
}

interface FileHandleLike {
  createWritable?(): Promise<WritableStreamLike>;
  createSyncAccessHandle?(): Promise<SyncAccessHandleLike>;
}

type WorkerReq =
  | {
      type: 'inspect-rom';
      id: number;
      romFile: File;
      expectedSize?: number;
    }
  | {
      type: 'inspect-file';
      id: number;
      file: File;
    }
  | {
      type: 'apply-patch';
      id: number;
      romFile: File;
      virtualRomSize?: number;
      companionFile?: File;
      companionMode?: 'chain' | 'composite';
      companionStage1ExpectedSize?: number;
      companionStage1ExpectedSha256?: string;
      companionStage1Label?: string;
      localPatchFile?: File;
      parts?: PatchPart[];
      totalPatchSize?: number;
      expectedOutputSize?: number;
      expectedOutputSha256?: string;
      outputFilename: string;
      saveHandle?: FileHandleLike;
    }
  | {
      type: 'cancel';
      id: number;
    };

const activeControllers = new Map<number, AbortController>();

function postMsg(payload: Record<string, unknown>, transfer?: Transferable[]): void {
  if (transfer && transfer.length > 0) {
    self.postMessage(payload, transfer);
  } else {
    self.postMessage(payload);
  }
}

function readAscii(bytes: Uint8Array, start: number, len: number): string {
  let out = '';
  for (let i = start; i < start + len && i < bytes.length; i++) {
    const c = bytes[i];
    if (c === 0) break;
    if (c >= 0x20 && c < 0x7f) out += String.fromCharCode(c);
  }
  return out.trim();
}

class ChunkedMemorySource implements RandomAccessSource {
  readonly size: number;
  private readonly chunks: Uint8Array[];
  private readonly offsets: number[];

  constructor(chunks: Uint8Array[]) {
    this.chunks = chunks;
    this.offsets = [];
    let total = 0;
    for (const c of chunks) {
      this.offsets.push(total);
      total += c.length;
    }
    this.size = total;
  }

  read(offset: number, length: number, dest: Uint8Array, destOffset: number): void {
    if (offset < 0 || length < 0 || offset + length > this.size) {
      throw new Error(`ChunkedMemorySource read out of bounds: offset=${offset}, length=${length}, size=${this.size}`);
    }
    // Binary search first chunk containing offset
    let lo = 0;
    let hi = this.chunks.length - 1;
    while (lo < hi) {
      const mid = (lo + hi + 1) >>> 1;
      if (this.offsets[mid] <= offset) lo = mid;
      else hi = mid - 1;
    }
    let pos = offset;
    let rem = length;
    let outPos = destOffset;
    for (let i = lo; i < this.chunks.length && rem > 0; i++) {
      const chunk = this.chunks[i];
      const localOff = pos - this.offsets[i];
      const take = Math.min(rem, chunk.length - localOff);
      dest.set(chunk.subarray(localOff, localOff + take), outPos);
      pos += take;
      outPos += take;
      rem -= take;
    }
  }
}

function inspectRom(req: Extract<WorkerReq, { type: 'inspect-rom' }>): RomInspectResult {
  const { romFile } = req;
  const reader = new FileReaderSync();
  const hdrBuf = new Uint8Array(reader.readAsArrayBuffer(romFile.slice(0, Math.min(0x200, romFile.size))));
  const headerTitle = readAscii(hdrBuf, 0x00, 12);
  const gameCode = readAscii(hdrBuf, 0x0c, 4);
  const makerCode = readAscii(hdrBuf, 0x10, 2);

  // NDS ROM canonical size: next power-of-2 or expectedSize (e.g. 512 MB for Black 2)
  const expectedSize = req.expectedSize && req.expectedSize >= romFile.size ? req.expectedSize : romFile.size;
  const isTrimmed = romFile.size < expectedSize;

  const rawHasher = new Sha256();
  const padHasher = isTrimmed ? new Sha256() : null;
  const CHUNK = 2 * 1024 * 1024; // 2 MB streaming chunks
  const t0 = performance.now();
  let lastReport = 0;

  for (let off = 0; off < romFile.size; off += CHUNK) {
    const end = Math.min(off + CHUNK, romFile.size);
    const chunk = new Uint8Array(reader.readAsArrayBuffer(romFile.slice(off, end)));
    rawHasher.update(chunk);
    if (padHasher) padHasher.update(chunk);

    const now = performance.now();
    if (now - lastReport >= 80 || end === romFile.size) {
      lastReport = now;
      const elapsed = Math.max(0.001, (now - t0) / 1000);
      const progress: PatchProgressEvent = {
        phase: 'verify-rom',
        fraction: end / expectedSize,
        bytesDone: end,
        bytesTotal: expectedSize,
        speedBps: end / elapsed,
        detail: `Hashing ${romFile.name} (${(end / 1048576).toFixed(0)} / ${(romFile.size / 1048576).toFixed(0)} MB)...`,
      };
      postMsg({ type: 'progress', id: req.id, progress });
    }
  }

  if (padHasher && isTrimmed) {
    const padChunk = new Uint8Array(1024 * 1024);
    padChunk.fill(0xff);
    let rem = expectedSize - romFile.size;
    while (rem > 0) {
      const n = Math.min(rem, padChunk.length);
      padHasher.update(n === padChunk.length ? padChunk : padChunk.subarray(0, n));
      rem -= n;
    }
  }

  const rawSha256 = rawHasher.digestHex();
  const paddedSha256 = padHasher ? padHasher.digestHex() : rawSha256;

  return {
    fileName: romFile.name,
    fileSize: romFile.size,
    virtualSize: expectedSize,
    isTrimmed,
    headerTitle,
    gameCode,
    makerCode,
    rawSha256,
    paddedSha256,
  };
}

function inspectFile(req: Extract<WorkerReq, { type: 'inspect-file' }>): FileInspectResult {
  const { file } = req;
  const reader = new FileReaderSync();
  const hasher = new Sha256();
  const CHUNK = 2 * 1024 * 1024;
  const t0 = performance.now();
  let lastReport = 0;

  for (let off = 0; off < file.size; off += CHUNK) {
    const end = Math.min(off + CHUNK, file.size);
    const chunk = new Uint8Array(reader.readAsArrayBuffer(file.slice(off, end)));
    hasher.update(chunk);

    const now = performance.now();
    if (now - lastReport >= 80 || end === file.size) {
      lastReport = now;
      const elapsed = Math.max(0.001, (now - t0) / 1000);
      const progress: PatchProgressEvent = {
        phase: 'verify-rom',
        fraction: file.size > 0 ? end / file.size : 1,
        bytesDone: end,
        bytesTotal: file.size,
        speedBps: end / elapsed,
        detail: `Hashing ${file.name} (${(end / 1048576).toFixed(0)} / ${(file.size / 1048576).toFixed(0)} MB)...`,
      };
      postMsg({ type: 'progress', id: req.id, progress });
    }
  }

  return {
    fileName: file.name,
    fileSize: file.size,
    sha256: hasher.digestHex(),
  };
}

function createMultiPartStream(
  parts: PatchPart[],
  signal: AbortSignal,
  onDownloadProgress: (downloadedBytes: number, totalBytes: number, partIdx: number, partCount: number) => void,
): ReadableStream<Uint8Array> {
  const totalBytes = parts.reduce((acc, p) => acc + (p.size || 0), 0);
  let downloadedBytes = 0;

  return new ReadableStream<Uint8Array>({
    async start(controller) {
      try {
        for (let i = 0; i < parts.length; i++) {
          if (signal.aborted) {
            throw new DOMException('Patch cancelled', 'AbortError');
          }
          const part = parts[i];
          const resp = await fetch(part.url, { signal, cache: 'force-cache' });
          if (!resp.ok || !resp.body) {
            throw new Error(`Failed to fetch patch chunk ${i + 1}/${parts.length} (HTTP ${resp.status})`);
          }
          const partHasher = part.sha256 ? new Sha256() : null;
          const reader = resp.body.getReader();
          while (true) {
            const { value, done } = await reader.read();
            if (done) break;
            if (value && value.length > 0) {
              if (partHasher) partHasher.update(value);
              downloadedBytes += value.length;
              onDownloadProgress(downloadedBytes, totalBytes, i + 1, parts.length);
              controller.enqueue(value);
            }
          }
          if (partHasher && part.sha256) {
            const actual = partHasher.digestHex();
            if (actual !== part.sha256.toLowerCase()) {
              throw new Error(
                `Patch chunk ${i + 1}/${parts.length} corrupted (SHA-256 mismatch: expected ${part.sha256.slice(0, 12)}, got ${actual.slice(0, 12)}).`,
              );
            }
          }
        }
        controller.close();
      } catch (err) {
        controller.error(err);
      }
    },
  });
}

function createFileReadStream(
  file: File,
  signal: AbortSignal,
  onProgress: (readBytes: number, totalBytes: number) => void,
): ReadableStream<Uint8Array> {
  const reader = new FileReaderSync();
  const CHUNK = 1024 * 1024; // 1 MB
  let offset = 0;

  return new ReadableStream<Uint8Array>({
    pull(controller) {
      if (signal.aborted) {
        controller.error(new DOMException('Patch cancelled', 'AbortError'));
        return;
      }
      if (offset >= file.size) {
        controller.close();
        return;
      }
      const end = Math.min(offset + CHUNK, file.size);
      const buf = new Uint8Array(reader.readAsArrayBuffer(file.slice(offset, end)));
      offset = end;
      onProgress(offset, file.size);
      controller.enqueue(buf);
    },
  });
}

async function applyPatch(req: Extract<WorkerReq, { type: 'apply-patch' }>): Promise<PatchDoneResult> {
  const controller = new AbortController();
  activeControllers.set(req.id, controller);
  const t0 = performance.now();

  const fileReader = new FileReaderSync();
  const hasChainStage = req.companionMode === 'chain' && !!req.companionFile;
  const hasComposite = req.companionMode === 'composite' && !!req.companionFile;

  const baseSource = new LruBlockSource({
    actualSize: req.romFile.size,
    virtualSize: req.virtualRomSize || req.romFile.size,
    padByte: 0xff,
    blockSize: 256 * 1024,
    maxCacheBytes: hasComposite ? 20 * 1024 * 1024 : 32 * 1024 * 1024,
    readBlock(offset, length) {
      return new Uint8Array(fileReader.readAsArrayBuffer(req.romFile.slice(offset, offset + length)));
    },
  });

  // Output sink selection (for final output):
  // 1) User-selected FileSystemFileHandle (Chromium showSaveFilePicker -> direct disk write!)
  // 2) OPFS SyncAccessHandle (Chrome, Firefox 111+, Safari 15.2+ -> zero-RAM disk-backed download!)
  // 3) In-memory Blob chunks fallback
  let delivery: 'fs-handle' | 'opfs' | 'blob' = 'blob';
  let writable: WritableStreamLike | null = null;
  let opfsSync: SyncAccessHandleLike | null = null;
  let opfsPath: string | undefined;
  let opfsDir: FileSystemDirectoryHandle | null = null;
  const blobChunks: Uint8Array[] = [];

  // Optional Stage 1 temporary OPFS backing (used only for 'chain' mode)
  let stage1Sync: SyncAccessHandleLike | null = null;
  let stage1Path: string | undefined;
  let stage1Dir: FileSystemDirectoryHandle | null = null;

  try {
    if (typeof navigator !== 'undefined' && navigator.storage && typeof navigator.storage.getDirectory === 'function') {
      try {
        opfsDir = await navigator.storage.getDirectory();
      } catch {
        opfsDir = null;
      }
    }

    // -----------------------------------------------------------------------
    // Build the effective RandomAccessSource for the final delta:
    //   - default:     baseSource (single ROM)
    //   - 'composite': CompositeSource([baseSource, companionPatchSource]) (true 3-way merge!)
    //   - 'chain':     Stage 1 applies companionFile to baseSource -> temp OPFS -> Stage 2 reads it
    // -----------------------------------------------------------------------
    let finalSource: RandomAccessSource = baseSource;
    let stage1Windows = 0;

    if (hasComposite && req.companionFile) {
      const compFile = req.companionFile;
      const compSource = new LruBlockSource({
        actualSize: compFile.size,
        virtualSize: compFile.size,
        padByte: 0xff,
        blockSize: 256 * 1024,
        maxCacheBytes: 12 * 1024 * 1024,
        readBlock(offset, length) {
          return new Uint8Array(fileReader.readAsArrayBuffer(compFile.slice(offset, offset + length)));
        },
      });
      finalSource = new CompositeSource([baseSource, compSource]);
    } else if (hasChainStage && req.companionFile) {
      const stage1File = req.companionFile;
      const stage1Label = req.companionStage1Label || stage1File.name;
      const stage1ExpectedBytes = req.companionStage1ExpectedSize || req.virtualRomSize || req.romFile.size;
      const stage1Chunks: Uint8Array[] = [];

      if (opfsDir) {
        try {
          stage1Dir = opfsDir;
          stage1Path = `bb2-patch-stage1-${Date.now()}.bin`;
          const s1Handle = (await stage1Dir.getFileHandle(stage1Path, { create: true })) as unknown as FileHandleLike;
          if (typeof s1Handle.createSyncAccessHandle === 'function') {
            stage1Sync = await s1Handle.createSyncAccessHandle();
            stage1Sync.truncate(0);
          }
        } catch {
          stage1Sync = null;
          stage1Path = undefined;
        }
      }

      let s1LastReport = 0;
      const s1T0 = performance.now();
      const emitStage1 = (outBytes: number, detail: string, force = false): void => {
        const now = performance.now();
        if (!force && now - s1LastReport < 80) return;
        s1LastReport = now;
        const elapsed = Math.max(0.001, (now - s1T0) / 1000);
        const s1Frac = stage1ExpectedBytes > 0 ? Math.min(1, outBytes / stage1ExpectedBytes) : 0;
        const progress: PatchProgressEvent = {
          phase: 'stage-1',
          stageIndex: 1,
          stageCount: 2,
          fraction: s1Frac * 0.45,
          bytesDone: outBytes,
          bytesTotal: stage1ExpectedBytes,
          outputBytes: outBytes,
          outputTotal: stage1ExpectedBytes,
          speedBps: outBytes / elapsed,
          detail,
        };
        postMsg({ type: 'progress', id: req.id, progress });
      };

      emitStage1(0, `Stage 1/2: Applying ${stage1Label}...`, true);

      const s1RawStream = createFileReadStream(stage1File, controller.signal, () => {});
      const { stream: s1VcdiffStream } = await maybeGunzipStream(s1RawStream);
      const s1Hasher = new Sha256();
      const s1ReadTarget = stage1Sync
        ? (offset: number, length: number, dest: Uint8Array, destOffset: number) => {
            const view = dest.subarray(destOffset, destOffset + length);
            const got = stage1Sync!.read(view, { at: offset });
            if (got !== length) {
              throw new Error(`Stage 1 OPFS VCD_TARGET short read: got ${got}, expected ${length}`);
            }
          }
        : undefined;

      const s1Res = await decodeVcdiffStream({
        stream: s1VcdiffStream,
        source: baseSource,
        readTarget: s1ReadTarget,
        signal: controller.signal,
        onWindow(winData, targetOffset) {
          s1Hasher.update(winData);
          if (stage1Sync) {
            const wrote = stage1Sync.write(winData, { at: targetOffset });
            if (wrote !== winData.length) {
              throw new Error(`Stage 1 OPFS write failed (wrote ${wrote}/${winData.length} bytes — check free disk space).`);
            }
          } else {
            stage1Chunks.push(winData);
          }
        },
        onProgress(info) {
          const outMb = (info.outputBytes / 1048576).toFixed(1);
          const totMb = stage1ExpectedBytes > 0 ? ` / ${(stage1ExpectedBytes / 1048576).toFixed(1)}` : '';
          emitStage1(
            info.outputBytes,
            `Stage 1/2: Building ${stage1Label} (${outMb}${totMb} MB · window ${info.windowIndex})...`,
          );
        },
      });
      stage1Windows = s1Res.windows;

      const s1Sha = s1Hasher.digestHex();
      if (req.companionStage1ExpectedSha256 && s1Sha !== req.companionStage1ExpectedSha256.toLowerCase()) {
        throw new Error(
          `Stage 1 (${stage1Label}) verification failed! Expected SHA-256 ${req.companionStage1ExpectedSha256.slice(0, 16)}…, got ${s1Sha.slice(0, 16)}…. Check that you supplied the exact matching base ROM and ${stage1File.name}.`,
        );
      }

      if (stage1Sync) {
        stage1Sync.flush();
        const s1Handle = stage1Sync;
        finalSource = new LruBlockSource({
          actualSize: s1Res.outputBytes,
          virtualSize: s1Res.outputBytes,
          padByte: 0xff,
          blockSize: 256 * 1024,
          maxCacheBytes: 32 * 1024 * 1024,
          readBlock(offset, length) {
            const buf = new Uint8Array(length);
            const got = s1Handle.read(buf, { at: offset });
            return got === length ? buf : buf.subarray(0, got);
          },
        });
      } else {
        finalSource = new ChunkedMemorySource(stage1Chunks);
      }

      emitStage1(s1Res.outputBytes, `Stage 1/2 complete (${stage1Label} verified) — starting Stage 2/2...`, true);
    }

    // -----------------------------------------------------------------------
    // Prepare final output sink
    // -----------------------------------------------------------------------
    if (req.saveHandle && typeof req.saveHandle.createWritable === 'function') {
      writable = await req.saveHandle.createWritable();
      delivery = 'fs-handle';
    } else if (opfsDir) {
      try {
        opfsPath = `bb2-patch-out-${Date.now()}.bin`;
        const handle = (await opfsDir.getFileHandle(opfsPath, { create: true })) as unknown as FileHandleLike;
        if (typeof handle.createSyncAccessHandle === 'function') {
          opfsSync = await handle.createSyncAccessHandle();
          opfsSync.truncate(0);
          delivery = 'opfs';
        }
      } catch {
        opfsSync = null;
        opfsPath = undefined;
        delivery = 'blob';
      }
    }

    const totalPatchBytes =
      req.localPatchFile?.size ??
      req.totalPatchSize ??
      (req.parts ? req.parts.reduce((acc, p) => acc + (p.size || 0), 0) : 0);
    const expectedOutputBytes = req.expectedOutputSize || 0;

    let downloadBytes = 0;
    let outputBytes = 0;
    let lastReport = 0;
    const s2T0 = performance.now();
    const stagePrefix = hasChainStage ? 'Stage 2/2: ' : hasComposite ? '3-Way Merge: ' : '';

    const emitProgress = (
      phase: PatchProgressEvent['phase'],
      detail: string,
      force = false,
    ): void => {
      const now = performance.now();
      if (!force && now - lastReport < 80) return;
      lastReport = now;
      const elapsed = Math.max(0.001, (now - s2T0) / 1000);
      const rawFrac =
        expectedOutputBytes > 0
          ? Math.min(0.99, outputBytes / expectedOutputBytes)
          : totalPatchBytes > 0
            ? Math.min(0.99, downloadBytes / totalPatchBytes)
            : 0;
      const frac = hasChainStage ? 0.45 + rawFrac * 0.54 : rawFrac;
      const progress: PatchProgressEvent = {
        phase,
        stageIndex: hasChainStage ? 2 : 1,
        stageCount: hasChainStage ? 2 : 1,
        fraction: phase === 'finalize' ? 0.99 : frac,
        bytesDone: expectedOutputBytes > 0 ? outputBytes : downloadBytes,
        bytesTotal: expectedOutputBytes > 0 ? expectedOutputBytes : totalPatchBytes,
        downloadBytes,
        downloadTotal: totalPatchBytes,
        outputBytes,
        outputTotal: expectedOutputBytes,
        speedBps: (outputBytes > 0 ? outputBytes : downloadBytes) / elapsed,
        detail,
      };
      postMsg({ type: 'progress', id: req.id, progress });
    };

    let rawPatchStream: ReadableStream<Uint8Array>;
    if (req.localPatchFile) {
      rawPatchStream = createFileReadStream(req.localPatchFile, controller.signal, (readB) => {
        downloadBytes = readB;
        emitProgress(
          'apply-patch',
          `${stagePrefix}Applying local patch (${(outputBytes / 1048576).toFixed(1)} MB written)...`,
        );
      });
    } else if (req.parts && req.parts.length > 0) {
      rawPatchStream = createMultiPartStream(req.parts, controller.signal, (dlB, totB, pIdx, pCnt) => {
        downloadBytes = dlB;
        const partTag = pCnt > 1 ? ` · part ${pIdx}/${pCnt}` : '';
        emitProgress(
          outputBytes > 0 ? 'apply-patch' : 'download-patch',
          `${stagePrefix}Streaming patch (${(dlB / 1048576).toFixed(1)} / ${(totB / 1048576).toFixed(1)} MB${partTag}) · ${(outputBytes / 1048576).toFixed(1)} MB built`,
        );
      });
    } else {
      throw new Error('No patch source provided.');
    }

    const { stream: vcdiffStream } = await maybeGunzipStream(rawPatchStream);
    const outHasher = new Sha256();

    const readTarget = opfsSync
      ? (offset: number, length: number, dest: Uint8Array, destOffset: number) => {
          const view = dest.subarray(destOffset, destOffset + length);
          const got = opfsSync!.read(view, { at: offset });
          if (got !== length) {
            throw new Error(`OPFS VCD_TARGET short read: got ${got}, expected ${length}`);
          }
        }
      : undefined;

    const result = await decodeVcdiffStream({
      stream: vcdiffStream,
      source: finalSource,
      readTarget,
      signal: controller.signal,
      async onWindow(winData, targetOffset) {
        outHasher.update(winData);
        if (writable) {
          await writable.write(winData);
        } else if (opfsSync) {
          const wrote = opfsSync.write(winData, { at: targetOffset });
          if (wrote !== winData.length) {
            throw new Error(`OPFS write failed (wrote ${wrote}/${winData.length} bytes — check free disk space).`);
          }
        } else {
          blobChunks.push(winData);
        }
        outputBytes = targetOffset + winData.length;
      },
      onProgress(info) {
        outputBytes = info.outputBytes;
        const outMb = (outputBytes / 1048576).toFixed(1);
        const totMb = expectedOutputBytes > 0 ? ` / ${(expectedOutputBytes / 1048576).toFixed(1)}` : '';
        emitProgress('apply-patch', `${stagePrefix}Building ${req.outputFilename} (${outMb}${totMb} MB · window ${info.windowIndex})...`);
      },
    });

    emitProgress('finalize', 'Finalizing file and verifying SHA-256 checksum...', true);

    const outputSha256 = outHasher.digestHex();
    let sha256Verified: boolean | null = null;
    if (req.expectedOutputSha256) {
      sha256Verified = outputSha256 === req.expectedOutputSha256.toLowerCase();
      if (!sha256Verified) {
        throw new Error(
          `Output SHA-256 verification failed! Expected ${req.expectedOutputSha256.slice(0, 16)}…, got ${outputSha256.slice(0, 16)}….`,
        );
      }
    }

    if (writable) {
      await writable.close();
      writable = null;
    }
    if (opfsSync) {
      opfsSync.flush();
      opfsSync.close();
      opfsSync = null;
    }

    const done: PatchDoneResult = {
      outputFilename: req.outputFilename,
      outputBytes: result.outputBytes,
      outputSha256,
      sha256Verified,
      windows: result.windows + stage1Windows,
      elapsedMs: Math.round(performance.now() - t0),
      delivery,
      opfsPath: delivery === 'opfs' ? opfsPath : undefined,
      blob: delivery === 'blob' ? new Blob(blobChunks as BlobPart[], { type: 'application/octet-stream' }) : undefined,
    };
    return done;
  } catch (err) {
    // Clean up incomplete outputs on error/cancel
    if (writable) {
      try {
        if (writable.abort) await writable.abort();
        else await writable.close();
      } catch {}
    }
    if (opfsSync) {
      try {
        opfsSync.close();
      } catch {}
    }
    if (opfsDir && opfsPath) {
      try {
        await opfsDir.removeEntry(opfsPath);
      } catch {}
    }
    throw err;
  } finally {
    // Always remove temporary Stage 1 intermediate ROM from OPFS
    if (stage1Sync) {
      try {
        stage1Sync.close();
      } catch {}
      stage1Sync = null;
    }
    if (stage1Dir && stage1Path) {
      try {
        await stage1Dir.removeEntry(stage1Path);
      } catch {}
    }
    activeControllers.delete(req.id);
  }
}

self.onmessage = async (event: MessageEvent<WorkerReq>) => {
  const req = event.data;
  if (!req) return;

  if (req.type === 'cancel') {
    const ctrl = activeControllers.get(req.id);
    if (ctrl) ctrl.abort();
    return;
  }

  try {
    if (req.type === 'inspect-rom') {
      const result = inspectRom(req);
      postMsg({ type: 'done', id: req.id, result });
    } else if (req.type === 'inspect-file') {
      const result = inspectFile(req);
      postMsg({ type: 'done', id: req.id, result });
    } else if (req.type === 'apply-patch') {
      const result = await applyPatch(req);
      postMsg({ type: 'done', id: req.id, result });
    }
  } catch (err) {
    const aborted = err instanceof DOMException && err.name === 'AbortError';
    const message = err instanceof Error ? err.message : String(err);
    postMsg({ type: 'error', id: req.id, aborted, error: message });
  }
};
