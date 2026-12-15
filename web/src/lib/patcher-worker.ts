/// <reference lib="webworker" />
import { Sha256 } from './sha256';
import { LruBlockSource, decodeVcdiffStream, maybeGunzipStream } from './vcdiff';
import type {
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
      type: 'apply-patch';
      id: number;
      romFile: File;
      virtualRomSize?: number;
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
  const source = new LruBlockSource({
    actualSize: req.romFile.size,
    virtualSize: req.virtualRomSize || req.romFile.size,
    padByte: 0xff,
    blockSize: 256 * 1024,
    maxCacheBytes: 32 * 1024 * 1024,
    readBlock(offset, length) {
      return new Uint8Array(fileReader.readAsArrayBuffer(req.romFile.slice(offset, offset + length)));
    },
  });

  // Output sink selection:
  // 1) User-selected FileSystemFileHandle (Chromium showSaveFilePicker -> direct disk write!)
  // 2) OPFS SyncAccessHandle (Chrome, Firefox 111+, Safari 15.2+ -> zero-RAM disk-backed download!)
  // 3) In-memory Blob chunks fallback
  let delivery: 'fs-handle' | 'opfs' | 'blob' = 'blob';
  let writable: WritableStreamLike | null = null;
  let opfsSync: SyncAccessHandleLike | null = null;
  let opfsPath: string | undefined;
  let opfsDir: FileSystemDirectoryHandle | null = null;
  const blobChunks: Uint8Array[] = [];

  try {
    if (req.saveHandle && typeof req.saveHandle.createWritable === 'function') {
      writable = await req.saveHandle.createWritable();
      delivery = 'fs-handle';
    } else if (typeof navigator !== 'undefined' && navigator.storage && typeof navigator.storage.getDirectory === 'function') {
      try {
        opfsDir = await navigator.storage.getDirectory();
        // Clean up any stale temporary outputs from previous sessions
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

    const emitProgress = (
      phase: PatchProgressEvent['phase'],
      detail: string,
      force = false,
    ): void => {
      const now = performance.now();
      if (!force && now - lastReport < 80) return;
      lastReport = now;
      const elapsed = Math.max(0.001, (now - t0) / 1000);
      const frac =
        expectedOutputBytes > 0
          ? Math.min(0.99, outputBytes / expectedOutputBytes)
          : totalPatchBytes > 0
            ? Math.min(0.99, downloadBytes / totalPatchBytes)
            : 0;
      const progress: PatchProgressEvent = {
        phase,
        fraction: frac,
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
          `Applying local patch (${(outputBytes / 1048576).toFixed(1)} MB written)...`,
        );
      });
    } else if (req.parts && req.parts.length > 0) {
      rawPatchStream = createMultiPartStream(req.parts, controller.signal, (dlB, totB, pIdx, pCnt) => {
        downloadBytes = dlB;
        const partTag = pCnt > 1 ? ` · part ${pIdx}/${pCnt}` : '';
        emitProgress(
          outputBytes > 0 ? 'apply-patch' : 'download-patch',
          `Streaming patch (${(dlB / 1048576).toFixed(1)} / ${(totB / 1048576).toFixed(1)} MB${partTag}) · ${(outputBytes / 1048576).toFixed(1)} MB built`,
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
      source,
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
        emitProgress('apply-patch', `Building ${req.outputFilename} (${outMb}${totMb} MB · window ${info.windowIndex})...`);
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
      windows: result.windows,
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
