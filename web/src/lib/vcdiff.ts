import { patcherErrors } from './patcher-errors';
import { required } from './required';
// Streaming RFC 3284 VCDIFF (xdelta3 -S none) decoder for large NDS -> CIA patching.
// Supports arbitrary 512+ MB source files via bounded LRU block caching and automatic
// Trailing 0xFF untrimming, plus transparent gzip decompression via DecompressionStream.

const VCD_DECOMPRESS = 0x01;
const VCD_CODETABLE = 0x02;
const VCD_APPHEADER = 0x04;

const VCD_SOURCE = 0x01;
const VCD_TARGET = 0x02;
const VCD_ADLER32 = 0x04;

const OP_NOOP = 0;
const OP_ADD = 1;
const OP_RUN = 2;
const OP_COPY = 3;

const S_NEAR = 4;
const S_SAME = 3;

export interface RandomAccessSource {
  readonly size: number;
  read(offset: number, length: number, dest: Uint8Array, destOffset: number): void;
}

export class MemorySource implements RandomAccessSource {
  readonly size: number;
  private readonly data: Uint8Array;
  private readonly padByte: number;

  constructor(data: Uint8Array, virtualSize?: number, padByte = 0xff) {
    this.data = data;
    this.size = virtualSize !== undefined && virtualSize > data.length ? virtualSize : data.length;
    this.padByte = padByte;
  }

  read(offset: number, length: number, dest: Uint8Array, destOffset: number): void {
    if (offset < 0 || length < 0 || offset + length > this.size) {
      throw new Error(`Source read out of bounds: offset=${offset}, length=${length}, size=${this.size}`);
    }

    const avail = Math.max(0, Math.min(length, this.data.length - offset));

    if (avail > 0) {
      dest.set(this.data.subarray(offset, offset + avail), destOffset);
    }

    if (avail < length) {
      dest.fill(this.padByte, destOffset + avail, destOffset + length);
    }
  }
}

export type BlockReaderFn = (offset: number, length: number) => Uint8Array;

export class LruBlockSource implements RandomAccessSource {
  readonly size: number;
  private readonly actualSize: number;
  private readonly blockSize: number;
  private readonly maxBlocks: number;
  private readonly padByte: number;
  private readonly readBlockFn: BlockReaderFn;
  private readonly cache = new Map<number, Uint8Array>();

  constructor(opts: {
    actualSize: number;
    virtualSize?: number;
    padByte?: number;
    blockSize?: number;
    maxCacheBytes?: number;
    readBlock: BlockReaderFn;
  }) {
    this.actualSize = opts.actualSize;
    this.size = opts.virtualSize && opts.virtualSize > opts.actualSize ? opts.virtualSize : opts.actualSize;
    this.padByte = opts.padByte ?? 0xff;
    this.blockSize = opts.blockSize ?? 256 * 1024; // 256 KB
    const maxCacheBytes = opts.maxCacheBytes ?? 32 * 1024 * 1024; // 32 MB
    this.maxBlocks = Math.max(4, Math.floor(maxCacheBytes / this.blockSize));
    this.readBlockFn = opts.readBlock;
  }

  private getBlock(blockIndex: number): Uint8Array {
    const cached = this.cache.get(blockIndex);

    if (cached) {
      // Refresh LRU position
      this.cache.delete(blockIndex);
      this.cache.set(blockIndex, cached);

      return cached;
    }

    const start = blockIndex * this.blockSize;
    let block: Uint8Array;

    if (start >= this.actualSize) {
      block = new Uint8Array(this.blockSize);
      block.fill(this.padByte);
    } else {
      const toRead = Math.min(this.blockSize, this.actualSize - start);
      const raw = this.readBlockFn(start, toRead);

      if (raw.length === this.blockSize) {
        block = raw;
      } else {
        block = new Uint8Array(this.blockSize);
        block.set(raw, 0);
        block.fill(this.padByte, raw.length);
      }
    }

    if (this.cache.size >= this.maxBlocks) {
      const oldestKey = this.cache.keys().next().value;

      if (oldestKey !== undefined) {
        this.cache.delete(oldestKey);
      }
    }

    this.cache.set(blockIndex, block);

    return block;
  }

  read(offset: number, length: number, dest: Uint8Array, destOffset: number): void {
    if (offset < 0 || length < 0 || offset + length > this.size) {
      throw new Error(`Source read out of bounds: offset=${offset}, length=${length}, size=${this.size}`);
    }

    let pos = offset;
    let remaining = length;
    let outPos = destOffset;

    while (remaining > 0) {
      const blockIndex = Math.floor(pos / this.blockSize);
      const inBlock = pos - blockIndex * this.blockSize;
      const chunkLen = Math.min(remaining, this.blockSize - inBlock);
      const block = this.getBlock(blockIndex);
      dest.set(block.subarray(inBlock, inBlock + chunkLen), outPos);
      pos += chunkLen;
      outPos += chunkLen;
      remaining -= chunkLen;
    }
  }
}

/**
 * Concatenates multiple RandomAccessSource instances virtually end-to-end
 * (zero-copy 3-way merge source, e.g. [source.nds || companion.xdelta]).
 */
export class CompositeSource implements RandomAccessSource {
  readonly size: number;
  private readonly sources: Array<RandomAccessSource>;
  private readonly offsets: Array<number>;

  constructor(sources: Array<RandomAccessSource>) {
    this.sources = sources;
    this.offsets = [];
    let total = 0;

    for (const s of sources) {
      this.offsets.push(total);
      total += s.size;
    }

    this.size = total;
  }

  read(offset: number, length: number, dest: Uint8Array, destOffset: number): void {
    if (offset < 0 || length < 0 || offset + length > this.size) {
      throw new Error(`CompositeSource read out of bounds: offset=${offset}, length=${length}, size=${this.size}`);
    }

    let pos = offset;
    let remaining = length;
    let outPos = destOffset;

    for (let i = 0; i < this.sources.length && remaining > 0; i++) {
      const start = required(this.offsets[i]);
      const src = required(this.sources[i]);
      const end = start + src.size;

      if (pos >= end) {
        continue;
      }

      const localOff = pos - start;
      const take = Math.min(remaining, src.size - localOff);
      src.read(localOff, take, dest, outPos);
      pos += take;
      outPos += take;
      remaining -= take;
    }
  }
}

// RFC 3284 Section 5.6 Default Code Table (packed into flat typed arrays for fast lookup)
interface CodeTable {
  type1: Uint8Array;
  size1: Uint8Array;
  mode1: Uint8Array;
  type2: Uint8Array;
  size2: Uint8Array;
  mode2: Uint8Array;
}

function buildDefaultCodeTable(): CodeTable {
  const type1 = new Uint8Array(256);
  const size1 = new Uint8Array(256);
  const mode1 = new Uint8Array(256);
  const type2 = new Uint8Array(256);
  const size2 = new Uint8Array(256);
  const mode2 = new Uint8Array(256);

  let idx = 0;

  // Entry 0: RUN size=0
  type1[idx] = OP_RUN;
  size1[idx] = 0;
  idx++;

  // Entries 1..18: ADD size=0..17
  for (let s = 0; s <= 17; s++) {
    type1[idx] = OP_ADD;
    size1[idx] = s;
    idx++;
  }

  // Entries 19..162: COPY mode=0..8, size=0 and 4..18 (9 * 16 = 144 entries)
  for (let m = 0; m <= 8; m++) {
    type1[idx] = OP_COPY;
    size1[idx] = 0;
    mode1[idx] = m;
    idx++;

    for (let s = 4; s <= 18; s++) {
      type1[idx] = OP_COPY;
      size1[idx] = s;
      mode1[idx] = m;
      idx++;
    }
  }

  // Entries 163..234: ADD(1..4) + COPY(4..6, mode=0..5) (6 * 4 * 3 = 72 entries)
  for (let m = 0; m <= 5; m++) {
    for (let a = 1; a <= 4; a++) {
      for (let c = 4; c <= 6; c++) {
        type1[idx] = OP_ADD;
        size1[idx] = a;
        type2[idx] = OP_COPY;
        size2[idx] = c;
        mode2[idx] = m;
        idx++;
      }
    }
  }

  // Entries 235..246: ADD(1..4) + COPY(4, mode=6..8) (3 * 4 = 12 entries)
  for (let m = 6; m <= 8; m++) {
    for (let a = 1; a <= 4; a++) {
      type1[idx] = OP_ADD;
      size1[idx] = a;
      type2[idx] = OP_COPY;
      size2[idx] = 4;
      mode2[idx] = m;
      idx++;
    }
  }

  // Entries 247..255: COPY(4, mode=0..8) + ADD(1) (9 entries)
  for (let m = 0; m <= 8; m++) {
    type1[idx] = OP_COPY;
    size1[idx] = 4;
    mode1[idx] = m;
    type2[idx] = OP_ADD;
    size2[idx] = 1;
    idx++;
  }

  if (idx !== 256) {
    throw new Error(`Invalid VCDIFF code table size: ${idx}`);
  }

  return { type1, size1, mode1, type2, size2, mode2 };
}

const DEFAULT_TABLE = buildDefaultCodeTable();

class AddressCache {
  private readonly near = new Float64Array(S_NEAR);
  private readonly same = new Float64Array(S_SAME * 256);
  private nextSlot = 0;

  reset(): void {
    this.near.fill(0);
    this.same.fill(0);
    this.nextSlot = 0;
  }

  private update(addr: number): void {
    if (S_NEAR > 0) {
      this.near[this.nextSlot] = addr;
      this.nextSlot = (this.nextSlot + 1) % S_NEAR;
    }

    if (S_SAME > 0) {
      this.same[addr % (S_SAME * 256)] = addr;
    }
  }

  decode(here: number, mode: number, addrBuf: Uint8Array, state: { pos: number }): number {
    let addr: number;

    if (mode === 0) {
      // VCD_SELF
      addr = readVarintBuf(addrBuf, state);
    } else if (mode === 1) {
      // VCD_HERE
      addr = here - readVarintBuf(addrBuf, state);
    } else if (mode < 2 + S_NEAR) {
      // NEAR
      const m = mode - 2;
      addr = (this.near[m] ?? 0) + readVarintBuf(addrBuf, state);
    } else {
      // SAME
      const m = mode - (2 + S_NEAR);

      if (state.pos >= addrBuf.length) {
        throw new Error(patcherErrors.addressEnd);
      }

      const b = addrBuf[state.pos++] ?? 0;
      addr = this.same[m * 256 + b] ?? 0;
    }

    this.update(addr);

    return addr;
  }
}

function readVarintBuf(buf: Uint8Array, state: { pos: number }): number {
  let value = 0;

  for (let i = 0; i < 10; i++) {
    if (state.pos >= buf.length) {
      throw new Error(patcherErrors.integerEnd);
    }

    const b = buf[state.pos++] ?? 0;
    value = value * 128 + (b & 0x7f);

    if ((b & 0x80) === 0) {
      return value;
    }
  }

  throw new Error(patcherErrors.overflow);
}

function computeAdler32(buf: Uint8Array): number {
  let s1 = 1;
  let s2 = 0;
  const MOD = 65_521;
  let i = 0;
  const len = buf.length;

  while (i < len) {
    const end = Math.min(len, i + 5552);

    while (i < end) {
      s1 += buf[i++] ?? 0;
      s2 += s1;
    }

    s1 %= MOD;
    s2 %= MOD;
  }

  return ((s2 << 16) | s1) >>> 0;
}

class AsyncByteReader {
  private readonly reader: ReadableStreamDefaultReader<Uint8Array>;
  private readonly chunks: Array<Uint8Array> = [];
  private headOffset = 0;
  private available = 0;
  private done = false;
  bytesRead = 0;

  constructor(stream: ReadableStream<Uint8Array>) {
    this.reader = stream.getReader();
  }

  private async ensure(n: number): Promise<boolean> {
    while (this.available < n && !this.done) {
      const { value, done } = await this.reader.read();

      if (done) {
        this.done = true;
        break;
      }

      if (value && value.length > 0) {
        this.chunks.push(value);
        this.available += value.length;
      }
    }

    return this.available >= n;
  }

  async isEof(): Promise<boolean> {
    return !(await this.ensure(1));
  }

  async readByte(): Promise<number> {
    if (!(await this.ensure(1))) {
      throw new Error(patcherErrors.streamEnd);
    }

    const head = required(this.chunks[0]);
    const b = required(head[this.headOffset++]);
    this.available--;
    this.bytesRead++;

    if (this.headOffset >= head.length) {
      this.chunks.shift();
      this.headOffset = 0;
    }

    return b;
  }

  async readExact(n: number): Promise<Uint8Array> {
    if (n === 0) {
      return new Uint8Array(0);
    }

    if (!(await this.ensure(n))) {
      throw new Error(`Unexpected EOF in VCDIFF stream (needed ${n} bytes, have ${this.available})`);
    }

    // Fast path: fits inside head chunk
    const head = required(this.chunks[0]);

    if (this.headOffset + n <= head.length) {
      const slice = head.slice(this.headOffset, this.headOffset + n);
      this.headOffset += n;
      this.available -= n;
      this.bytesRead += n;

      if (this.headOffset >= head.length) {
        this.chunks.shift();
        this.headOffset = 0;
      }

      return slice;
    }

    const out = new Uint8Array(n);
    let pos = 0;

    while (pos < n) {
      const cur = required(this.chunks[0]);
      const take = Math.min(n - pos, cur.length - this.headOffset);
      out.set(cur.subarray(this.headOffset, this.headOffset + take), pos);
      pos += take;
      this.headOffset += take;
      this.available -= take;
      this.bytesRead += take;

      if (this.headOffset >= cur.length) {
        this.chunks.shift();
        this.headOffset = 0;
      }
    }

    return out;
  }

  async readVarint(): Promise<number> {
    let value = 0;

    for (let i = 0; i < 10; i++) {
      const b = await this.readByte();
      value = value * 128 + (b & 0x7f);

      if ((b & 0x80) === 0) {
        return value;
      }
    }

    throw new Error(patcherErrors.overflow);
  }

  async cancel(): Promise<void> {
    try {
      await this.reader.cancel();
    } catch {
      /* ignore stream cancel error */
    }
  }
}

/**
 * Peek the first 2 bytes of a stream; if gzip magic (0x1f 0x8b), pipe through
 * browser-native DecompressionStream('gzip'). Otherwise pass raw bytes through.
 */
export async function maybeGunzipStream(
  input: ReadableStream<Uint8Array>,
): Promise<{ stream: ReadableStream<Uint8Array>; isGzip: boolean }> {
  const reader = input.getReader();
  const initial: Array<Uint8Array> = [];
  let collected = 0;

  while (collected < 2) {
    const { value, done } = await reader.read();

    if (done) {
      break;
    }

    if (value && value.length > 0) {
      initial.push(value);
      collected += value.length;
    }
  }

  const head = new Uint8Array(collected);
  let pos = 0;

  for (const c of initial) {
    head.set(c, pos);
    pos += c.length;
  }

  const isGzip = head.length >= 2 && head[0] === 0x1f && head[1] === 0x8b;

  const replay = new ReadableStream<Uint8Array<ArrayBuffer>>({
    start(controller) {
      if (head.length > 0) {
        controller.enqueue(head);
      }
    },
    async pull(controller) {
      const { value, done } = await reader.read();

      if (done) {
        controller.close();
      } else if (value && value.length > 0) {
        controller.enqueue(new Uint8Array(value));
      }
    },
    async cancel(reason) {
      await reader.cancel(reason);
    },
  });

  if (isGzip) {
    if (typeof DecompressionStream === 'undefined') {
      throw new TypeError('This browser does not support DecompressionStream("gzip").');
    }

    return {
      stream: replay.pipeThrough(new DecompressionStream('gzip')),
      isGzip: true,
    };
  }

  return { stream: replay, isGzip: false };
}

export interface VcdiffDecodeOptions {
  stream: ReadableStream<Uint8Array>;
  source: RandomAccessSource;
  /** Optional random-access reader for previously written target bytes (only needed if VCD_TARGET windows appear). */
  readTarget?:
    | ((offset: number, length: number, dest: Uint8Array, destOffset: number) => void | Promise<void>)
    | undefined;
  /** Called once per decoded target window in sequential output order. */
  onWindow: (windowData: Uint8Array, targetOffset: number) => void | Promise<void>;
  /** Optional progress callback fired after each decoded window. */
  onProgress?: (info: { windowIndex: number; outputBytes: number; patchBytesRead: number }) => void;
  /** Optional AbortSignal for cancellation. */
  signal?: AbortSignal;
}

export interface VcdiffDecodeResult {
  windows: number;
  outputBytes: number;
  patchBytesRead: number;
  appHeader: string;
}

export async function decodeVcdiffStream(opts: VcdiffDecodeOptions): Promise<VcdiffDecodeResult> {
  const reader = new AsyncByteReader(opts.stream);
  const cache = new AddressCache();

  try {
    // 1. VCDIFF Header (RFC 3284 Section 4.1)
    const magic = await reader.readExact(4);

    if (magic[0] !== 0xd6 || magic[1] !== 0xc3 || magic[2] !== 0xc4) {
      throw new Error(
        `Invalid patch file: expected VCDIFF magic (D6 C3 C4), got ${[...magic]
          .map((b) => b.toString(16).padStart(2, '0'))
          .join(' ')}`,
      );
    }

    if (magic[3] !== 0x00) {
      throw new Error(`Unsupported VCDIFF version: ${magic[3]}`);
    }

    const hdrIndicator = await reader.readByte();

    if (hdrIndicator & VCD_DECOMPRESS) {
      const compId = await reader.readByte();
      throw new Error(
        `This patch uses VCDIFF secondary compression (id=${compId}, e.g. LZMA/DJW). ` +
          `Browser patches must be generated with "xdelta3 -S none" (and optionally gzipped into .vcdiff.gz).`,
      );
    }

    if (hdrIndicator & VCD_CODETABLE) {
      throw new Error(patcherErrors.codeTable);
    }

    let appHeader = '';

    if (hdrIndicator & VCD_APPHEADER) {
      const appLen = await reader.readVarint();
      const appBytes = await reader.readExact(appLen);
      appHeader = new TextDecoder('utf-8', { fatal: false }).decode(appBytes);
    }

    let windowIndex = 0;
    let outputBytes = 0;
    const { type1, size1, mode1, type2, size2, mode2 } = DEFAULT_TABLE;

    // 2. Window Loop (RFC 3284 Section 4.2)
    while (!(await reader.isEof())) {
      if (opts.signal?.aborted) {
        throw new DOMException('Patch cancelled', 'AbortError');
      }

      const winIndicator = await reader.readByte();
      const hasSource = (winIndicator & VCD_SOURCE) !== 0;
      const hasTarget = (winIndicator & VCD_TARGET) !== 0;
      const hasAdler = (winIndicator & VCD_ADLER32) !== 0;

      if (hasSource && hasTarget) {
        throw new Error(`Invalid VCDIFF window ${windowIndex}: both VCD_SOURCE and VCD_TARGET set`);
      }

      let copyWinLen = 0;
      let copyWinOff = 0;

      if (hasSource || hasTarget) {
        copyWinLen = await reader.readVarint();
        copyWinOff = await reader.readVarint();
      }

      await reader.readVarint();
      const targetWinLen = await reader.readVarint();
      const deltaIndicator = await reader.readByte();

      if (deltaIndicator !== 0) {
        throw new Error(
          `Window ${windowIndex} uses compressed delta sections (indicator=0x${deltaIndicator.toString(16)}). ` +
            `Re-encode the patch with "xdelta3 -S none" and gzip it.`,
        );
      }

      const dataLen = await reader.readVarint();
      const instLen = await reader.readVarint();
      const addrLen = await reader.readVarint();

      let expectedAdler = 0;

      if (hasAdler) {
        const ab = await reader.readExact(4);
        expectedAdler = new DataView(ab.buffer, ab.byteOffset, 4).getUint32(0);
      }

      const dataSec = await reader.readExact(dataLen);
      const instSec = await reader.readExact(instLen);
      const addrSec = await reader.readExact(addrLen);

      const targetWin = new Uint8Array(targetWinLen);
      let dataPos = 0;
      let outPos = 0;
      const instState = { pos: 0 };
      const addrState = { pos: 0 };
      cache.reset();

      // Only reads from prior target windows can suspend. Keep ordinary ADD/RUN/COPY synchronous.
      const execOp = (opType: number, opSize: number, opMode: number): void | Promise<void> => {
        if (opType === OP_NOOP) {
          return;
        }

        const size = opSize === 0 ? readVarintBuf(instSec, instState) : opSize;

        if (opType === OP_ADD) {
          if (dataPos + size > dataSec.length) {
            throw new Error(`Window ${windowIndex}: ADD out of data section bounds`);
          }

          if (outPos + size > targetWinLen) {
            throw new RangeError('ADD exceeds target window');
          }
          if (size <= 8) {
            for (let k = 0; k < size; k++) {
              targetWin[outPos + k] = dataSec[dataPos + k] ?? 0;
            }
          } else {
            targetWin.set(dataSec.subarray(dataPos, dataPos + size), outPos);
          }
          dataPos += size;
          outPos += size;
        } else if (opType === OP_RUN) {
          if (dataPos >= dataSec.length) {
            throw new Error(`Window ${windowIndex}: RUN out of data section bounds`);
          }

          const b = dataSec[dataPos++] ?? 0;
          targetWin.fill(b, outPos, outPos + size);
          outPos += size;
        } else if (opType === OP_COPY) {
          const here = copyWinLen + outPos;
          const addr = cache.decode(here, opMode, addrSec, addrState);

          if (addr < 0 || addr >= here || outPos + size > targetWinLen) {
            throw new Error(
              `Window ${windowIndex}: COPY out of bounds (addr=${addr}, size=${size}, here=${here}, outPos=${outPos}/${targetWinLen})`,
            );
          }

          if (addr + size <= copyWinLen) {
            // Purely from source (or prior target) window
            if (hasSource) {
              opts.source.read(copyWinOff + addr, size, targetWin, outPos);
            } else if (hasTarget) {
              if (!opts.readTarget) {
                throw new Error(`Window ${windowIndex} requires VCD_TARGET reader`);
              }

              const pending = opts.readTarget(copyWinOff + addr, size, targetWin, outPos);
              outPos += size;
              return pending;
            } else {
              throw new Error(`Window ${windowIndex}: COPY from copyWin without VCD_SOURCE/VCD_TARGET`);
            }

            outPos += size;
          } else if (addr >= copyWinLen) {
            // Purely from current target window (RFC 3284 allows overlapping RLE-style copies when addr < here!)
            let srcOff = addr - copyWinLen;

            if (srcOff + size <= outPos) {
              targetWin.copyWithin(outPos, srcOff, srcOff + size);
              outPos += size;
            } else {
              for (let k = 0; k < size; k++) {
                targetWin[outPos++] = targetWin[srcOff++] ?? 0;
              }
            }
          } else {
            // Spans boundary from copyWin into current targetWin (may also overlap newly written target bytes)
            const firstPart = copyWinLen - addr;

            const finishCopy = () => {
              outPos += firstPart;
              for (let k = 0; k < size - firstPart; k++) {
                targetWin[outPos++] = targetWin[k] ?? 0;
              }
            };
            if (hasSource) {
              opts.source.read(copyWinOff + addr, firstPart, targetWin, outPos);
            } else if (hasTarget) {
              if (!opts.readTarget) {
                throw new Error(`Window ${windowIndex} requires VCD_TARGET reader`);
              }

              const pending = opts.readTarget(copyWinOff + addr, firstPart, targetWin, outPos);
              if (pending) {
                return pending.then(finishCopy);
              }
            }
            finishCopy();
          }
        }
      };

      while (instState.pos < instSec.length) {
        // Each opcode is one byte and all six tables have exactly 256 entries.
        const opcode = instSec[instState.pos++];
        if (opcode === undefined) {
          throw new RangeError('Missing VCDIFF opcode');
        }
        const first = execOp(type1[opcode] ?? OP_NOOP, size1[opcode] ?? 0, mode1[opcode] ?? 0);
        if (first) {
          await first;
        }
        const next = type2[opcode] ?? OP_NOOP;
        if (next !== OP_NOOP) {
          const second = execOp(next, size2[opcode] ?? 0, mode2[opcode] ?? 0);
          if (second) {
            await second;
          }
        }
      }

      if (outPos !== targetWinLen) {
        throw new Error(`Window ${windowIndex}: decoded length mismatch (got ${outPos}, expected ${targetWinLen})`);
      }

      if (hasAdler) {
        const actualAdler = computeAdler32(targetWin);

        if (actualAdler !== expectedAdler) {
          throw new Error(
            `Window ${windowIndex}: Adler-32 mismatch (got 0x${actualAdler.toString(16)}, expected 0x${expectedAdler.toString(16)}). ` +
              `Check that you selected the exact required .nds ROM.`,
          );
        }
      }

      await opts.onWindow(targetWin, outputBytes);
      outputBytes += targetWinLen;
      windowIndex++;

      opts.onProgress?.({
        windowIndex,
        outputBytes,
        patchBytesRead: reader.bytesRead,
      });
    }

    return {
      windows: windowIndex,
      outputBytes,
      patchBytesRead: reader.bytesRead,
      appHeader,
    };
  } finally {
    await reader.cancel();
  }
}
