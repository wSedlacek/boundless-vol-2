import { describe, expect, test } from 'bun:test';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createHash } from 'node:crypto';
import { createGunzip, gzipSync } from 'node:zlib';

// Bun 1.0 lacks global DecompressionStream (present in Chrome/Firefox/Safari/Node 18+);
// Shim it in tests using node:zlib so gzip streaming tests run under Bun 1.0 too.
if ((globalThis as any).DecompressionStream === undefined) {
  (globalThis as any).DecompressionStream = class {
    readable: ReadableStream<Uint8Array>;
    writable: WritableStream<Uint8Array>;
    constructor(_fmt: string) {
      const gunzip = createGunzip();
      this.readable = new ReadableStream<Uint8Array>({
        start(controller) {
          gunzip.on('data', (chunk: Buffer) => {
            controller.enqueue(new Uint8Array(chunk));
          });
          gunzip.on('end', () => {
            controller.close();
          });
          gunzip.on('error', (err) => {
            controller.error(err);
          });
        },
      });
      this.writable = new WritableStream<Uint8Array>({
        async write(chunk) {
          return new Promise((resolve, reject) => {
            gunzip.write(Buffer.from(chunk), (err) => {
              if (err) {
                reject(err);
              } else {
                resolve();
              }
            });
          });
        },
        async close() {
          return new Promise((resolve) => {
            gunzip.end(() => {
              resolve();
            });
          });
        },
      });
    }
  };
}

import { Sha256 } from '../src/lib/sha256';
import {
  CompositeSource,
  LruBlockSource,
  MemorySource,
  decodeVcdiffStream,
  maybeGunzipStream,
} from '../src/lib/vcdiff';

function nodeSha256(buf: Uint8Array): string {
  return createHash('sha256').update(buf).digest('hex');
}

function bytesToStream(buf: Uint8Array, chunkSize = 4096): ReadableStream<Uint8Array> {
  let off = 0;

  return new ReadableStream<Uint8Array>({
    pull(controller) {
      if (off >= buf.length) {
        controller.close();

        return;
      }

      const end = Math.min(off + chunkSize, buf.length);
      controller.enqueue(buf.subarray(off, end));
      off = end;
    },
  });
}

function makePseudoRandom(len: number, seed = 1337): Uint8Array {
  const out = new Uint8Array(len);
  let x = seed >>> 0;

  for (let i = 0; i < len; i++) {
    x = (Math.imul(x, 1_664_525) + 1_013_904_223) >>> 0;
    out[i] = (x >>> 24) & 0xff;
  }

  return out;
}

describe('Streaming Sha256', () => {
  test('matches Node crypto across empty, small, block-boundary, and multi-chunk payloads', () => {
    const cases = [
      new Uint8Array(0),
      new TextEncoder().encode('abc'),
      new Uint8Array(55).fill(0x61),
      new Uint8Array(56).fill(0x62),
      new Uint8Array(64).fill(0x63),
      makePseudoRandom(250_000, 42),
    ];

    for (const buf of cases) {
      const h = new Sha256();

      // Feed in uneven chunks
      for (let off = 0; off < buf.length; off += 137) {
        h.update(buf.subarray(off, Math.min(buf.length, off + 137)));
      }

      expect(h.digestHex()).toBe(nodeSha256(buf));
    }
  });
});

describe('Streaming VCDIFF decoder (against real xdelta3)', () => {
  test('decodes raw & gzipped multi-window xdelta3 -S none patches bit-for-bit', async () => {
    const dir = mkdtempSync(join(tmpdir(), 'vcdiff-test-'));

    try {
      // Source: 1.5 MB pseudo-random + trailing 0xFF padding
      const src = new Uint8Array(1_500_000);
      src.set(makePseudoRandom(1_200_000, 101), 0);
      src.fill(0xff, 1_200_000);

      // Target: reordered slices of source + runs + repeating patterns (exercises overlapping RLE COPY) + new random bytes
      const tgt = new Uint8Array(1_650_000);
      tgt.set(makePseudoRandom(50_000, 999), 0); // New header

      // Inject a 3-byte repeating pattern to guarantee overlapping target self-COPY (addr < here < addr + size)
      for (let i = 40_000; i < 48_000; i++) {
        tgt[i] = (i % 3) + 1;
      }

      tgt.set(src.subarray(800_000, 1_150_000), 50_000); // Out-of-order copy from late source
      tgt.fill(0xaa, 400_000, 480_000); // RUN
      tgt.set(src.subarray(10_000, 610_000), 480_000); // Copy from early source
      tgt.set(makePseudoRandom(120_000, 777), 1_080_000); // Literal ADD
      tgt.set(src.subarray(1_150_000, 1_500_000), 1_200_000); // Includes 0xFF padding region
      tgt.set(tgt.subarray(50_000, 150_000), 1_550_000); // Repeated region

      const srcPath = join(dir, 'src.bin');
      const tgtPath = join(dir, 'tgt.bin');
      const patchPath = join(dir, 'patch.vcdiff');
      writeFileSync(srcPath, src);
      writeFileSync(tgtPath, tgt);

      // Force small 256 KB windows (-W 262144) so we get 7+ windows!
      execFileSync('xdelta3', [
        '-f',
        '-e',
        '-S',
        'none',
        '-W',
        '262144',
        '-B',
        '2097152',
        '-s',
        srcPath,
        tgtPath,
        patchPath,
      ]);
      const rawPatchBuf = readFileSync(patchPath);
      const rawPatch = new Uint8Array(rawPatchBuf);
      const gzPatch = new Uint8Array(gzipSync(rawPatchBuf));
      const expectedSha = nodeSha256(tgt);

      // 1) Test raw VCDIFF with MemorySource
      {
        const out = new Uint8Array(tgt.length);
        const { stream, isGzip } = await maybeGunzipStream(bytesToStream(rawPatch, 3333));

        expect(isGzip).toBe(false);

        const res = await decodeVcdiffStream({
          stream,
          source: new MemorySource(src),
          onWindow(win, off) {
            out.set(win, off);
          },
        });

        expect(res.windows).toBeGreaterThanOrEqual(6);
        expect(res.outputBytes).toBe(tgt.length);
        expect(nodeSha256(out)).toBe(expectedSha);
      }

      // 2) Test gzipped VCDIFF + LruBlockSource with trimmed 0xFF auto-untrimming!
      {
        const trimmedSrc = src.subarray(0, 1_200_000); // Stripped 300 KB of trailing 0xFF

        const lru = new LruBlockSource({
          actualSize: trimmedSrc.length,
          virtualSize: src.length,
          padByte: 0xff,
          blockSize: 32 * 1024,
          maxCacheBytes: 128 * 1024, // Force cache evictions!
          readBlock(offset, length) {
            return trimmedSrc.subarray(offset, offset + length);
          },
        });

        const outHasher = new Sha256();
        const { stream, isGzip } = await maybeGunzipStream(bytesToStream(gzPatch, 2048));

        expect(isGzip).toBe(true);

        const res = await decodeVcdiffStream({
          stream,
          source: lru,
          onWindow(win) {
            outHasher.update(win);
          },
        });

        expect(res.outputBytes).toBe(tgt.length);
        expect(outHasher.digestHex()).toBe(expectedSha);
      }
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  });

  test('decodes 3-way merge VCDIFF over CompositeSource spanning two input files', async () => {
    const dir = mkdtempSync(join(tmpdir(), 'vcdiff-composite-'));

    try {
      const partA = makePseudoRandom(300_000, 11);
      const partB = makePseudoRandom(200_000, 22);
      const concat = new Uint8Array(partA.length + partB.length);
      concat.set(partA, 0);
      concat.set(partB, partA.length);

      // Target pulls from partA, spans the exact partA|partB boundary, pulls from partB, and adds new bytes
      const tgt = new Uint8Array(420_000);
      tgt.set(partB.subarray(10_000, 110_000), 0);
      tgt.set(concat.subarray(250_000, 350_000), 100_000); // Crosses partA -> partB boundary!
      tgt.set(partA.subarray(0, 120_000), 200_000);
      tgt.set(makePseudoRandom(100_000, 33), 320_000);

      const concatPath = join(dir, 'concat.bin');
      const tgtPath = join(dir, 'tgt.bin');
      const patchPath = join(dir, 'merge.vcdiff');
      writeFileSync(concatPath, concat);
      writeFileSync(tgtPath, tgt);

      execFileSync('xdelta3', [
        '-f',
        '-e',
        '-9',
        '-S',
        'none',
        '-W',
        '131072',
        '-B',
        '1048576',
        '-s',
        concatPath,
        tgtPath,
        patchPath,
      ]);

      const patchBytes = new Uint8Array(readFileSync(patchPath));
      const { stream } = await maybeGunzipStream(bytesToStream(patchBytes, 4096));
      const composite = new CompositeSource([new MemorySource(partA), new MemorySource(partB)]);
      const out = new Uint8Array(tgt.length);

      const res = await decodeVcdiffStream({
        stream,
        source: composite,
        onWindow(win, off) {
          out.set(win, off);
        },
      });

      expect(res.outputBytes).toBe(tgt.length);
      expect(nodeSha256(out)).toBe(nodeSha256(tgt));
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  });

  test('rejects secondary-compressed (LZMA) xdelta3 patches with clear error', async () => {
    const dir = mkdtempSync(join(tmpdir(), 'vcdiff-lzma-'));

    try {
      const src = makePseudoRandom(16_384, 1);
      const tgt = makePseudoRandom(16_384, 2);
      const srcPath = join(dir, 's.bin');
      const tgtPath = join(dir, 't.bin');
      const patchPath = join(dir, 'p.xdelta');
      writeFileSync(srcPath, src);
      writeFileSync(tgtPath, tgt);
      execFileSync('xdelta3', ['-f', '-e', '-S', 'djw', '-s', srcPath, tgtPath, patchPath]);
      const patch = new Uint8Array(readFileSync(patchPath));
      const { stream } = await maybeGunzipStream(bytesToStream(patch));

      let caught = '';

      try {
        await decodeVcdiffStream({
          stream,
          source: new MemorySource(src),
          onWindow() {},
        });
      } catch (error: any) {
        caught = error.message;
      }

      expect(caught).toContain('xdelta3 -S none');
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  });
});

test('awaits prior-window reads before overlapping copies and subsequent instructions', async () => {
  // ADD "abcd", then COPY four prior bytes and six spanning the window boundary.
  const patch = Uint8Array.of(
    0xd6,
    0xc3,
    0xc4,
    0,
    0,
    0,
    10,
    4,
    0,
    4,
    1,
    0,
    97,
    98,
    99,
    100,
    5,
    2,
    4,
    0,
    9,
    10,
    0,
    0,
    2,
    2,
    20,
    22,
    0,
    2,
  );
  const output = new Uint8Array(14);
  await decodeVcdiffStream({
    stream: bytesToStream(patch),
    source: new MemorySource(new Uint8Array()),
    async readTarget(offset, length, dest, start) {
      await Promise.resolve();
      dest.set(output.subarray(offset, offset + length), start);
    },
    onWindow(data, start) {
      output.set(data, start);
    },
  });
  expect(new TextDecoder().decode(output)).toBe('abcdabcdcdabcd');
});
