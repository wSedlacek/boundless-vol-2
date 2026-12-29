import { spawnSync } from 'node:child_process';
import { parseBb2Save } from '../src/lib/profile/save-parser';
import { createHash } from 'node:crypto';
import { required } from '../src/lib/required';
import { describe, expect, test } from 'bun:test';
import fs from 'node:fs';
import { casteliaSavePath } from './save-fixture';
import { UNWRITTEN_SAVE_SIZE } from '../src/lib/profile/save-format';
import {
  BB2_BLOCKS,
  BB2_RAW_SAVE_SIZE,
  crc16Ccitt,
  validateBb2Copy,
  detectActiveBb2Copy,
  planLivingDexSort,
  exportLivingDexSave,
  boxNameOffset,
  boxDataOffset,
} from '../src/lib/living-dex';

const slotBase = 0xa_00_00;
const payloadSize = 0x44_e0;

function mainHash(raw: Uint8Array) {
  const hash = createHash('sha256').update('B2DEX-native-v2\0');
  for (const [index, [offset, size]] of BB2_BLOCKS.entries()) {
    const meta = Buffer.alloc(8);
    meta.writeUInt32LE(index);
    meta.writeUInt32LE(size, 4);
    hash.update(meta).update(raw.subarray(offset, offset + size));
  }
  return hash.update(raw.subarray(0x3_62_00, 0x3_62_c4)).digest();
}

function slotHash(raw: Uint8Array) {
  const block = raw.slice(slotBase, slotBase + 128 + payloadSize);
  block.fill(0, 84, 116);
  return createHash('sha256').update(block).digest();
}

function addDexSlot(raw: Uint8Array) {
  const slot = Buffer.from(raw.buffer, raw.byteOffset + slotBase, 0x2_00_00);
  slot.write('B2DEXEXT');
  slot.writeUInt16LE(1, 8);
  slot.writeUInt16LE(128, 10);
  slot.writeUInt32LE(payloadSize, 12);
  slot.writeUInt32LE(4096, 16);
  slot.writeUInt32LE(7, 20);
  slot.write('9331c9a0cdb746259048c48a276ce1af', 36, 'hex');
  slot.fill(255, 128 + payloadSize, 0x1_ff_f0);
  slot.write('B2DEX-COMMIT-v1!', 0x1_ff_f0);
  slot.set(mainHash(raw), 52);
  slot.set(slotHash(raw), 84);
}

function makeSyntheticBb2Save(seedBoxes?: (buf: Uint8Array) => void): Uint8Array {
  const buf = new Uint8Array(UNWRITTEN_SAVE_SIZE);
  const dv = new DataView(buf.buffer);
  const base = 0;

  buf[0x3_dd] = 8;
  seedBoxes?.(buf);
  // Write valid CRCs for all 90 blocks + checksum table
  for (let i = 0; i < BB2_BLOCKS.length; i++) {
    const [bo, bl] = required(BB2_BLOCKS[i]);
    const c = crc16Ccitt(buf, base + bo, bl);
    dv.setUint16(base + bo + bl + 2, c, true);
    dv.setUint16(base + 0x3_62_00 + i * 2, c, true);
  }

  dv.setUint32(base + 0x3_62_b4, 7, true);
  dv.setUint16(base + 0x3_62_c2, crc16Ccitt(buf, base + 0x3_62_00, 0xb4), true);

  dv.setUint32(base + 0x3_62_b8, 0x3_62_c4, true);
  dv.setUint32(base + 0x3_62_bc, 0x31_05_35_27, true);
  addDexSlot(buf);
  const campaign = Buffer.from(buf.buffer, 0xf_c0_00, 8192);
  campaign.write('UNWR');
  campaign.writeUInt16LE(3, 4);
  const digest = createHash('sha256').update(campaign.subarray(0, 2948)).digest();
  campaign.set(digest, 2948);
  const marker = createHash('sha256').update(slotHash(buf)).update(digest).digest().subarray(0, 16);
  campaign.set(marker, 8176);
  return buf;
}

describe('Pokémon Unwritten 2 MiB Living Dex Organizer', () => {
  test('validates 90-block CRC16 layout and exports clean sorted copy', () => {
    const raw = makeSyntheticBb2Save();

    expect(validateBb2Copy(raw, 0).valid).toBe(true);
    expect(detectActiveBb2Copy(raw).counter).toBe(7);

    const plan = planLivingDexSort(raw, (sp) => sp);

    expect(plan.totalMonsAndEggs).toBe(0);
    expect(plan.boxNames[0]).toBe('1|001-030');
    expect(plan.boxes.length).toBe(40);

    const exported = exportLivingDexSave(raw, plan);

    expect(exported.length).toBe(raw.length);
    for (const [index, name] of plan.boxNames.entries()) {
      expect(name.startsWith(`${index + 1}|`)).toBe(true);
      expect(name.length).toBeLessThanOrEqual(14);
      const start = boxNameOffset(0, index);
      expect(new TextDecoder('utf-16le').decode(exported.slice(start, start + 2 * name.length))).toBe(name);
    }
    expect(validateBb2Copy(exported, 0).valid).toBe(true);
    // Original buffer untouched
    expect(exported).not.toBe(raw);
  });

  test('keeps encoded empty slots empty and preserves unfamiliar records exactly', () => {
    const raw = makeSyntheticBb2Save((bytes) => {
      const view = new DataView(bytes.buffer);
      const start = boxDataOffset(0, 0);
      let seed = 0;
      for (let i = 8; i < 136; i += 2) {
        seed = (Math.imul(seed, 0x41_c6_4e_6d) + 0x60_73) >>> 0;
        view.setUint16(start + i, seed >>> 16, true);
      }
      bytes[start + 136 + 12] = 7;
      bytes[start + 272 + 12] = 8;
    });
    const plan = planLivingDexSort(raw, (sp) => sp);
    expect(plan.totalMonsAndEggs).toBe(2);
    const sorted = exportLivingDexSave(raw, plan);
    expect(sorted[0x3_dd]).toBe(40);
    expect(raw[0x3_dd]).toBe(8);
    expect(sorted.slice(0x4_00, 0x4_88)).toEqual(raw.slice(0x4_00, 0x4_88));
    const firstExtra = boxDataOffset(0, 34) + 5 * 136;
    expect(sorted.slice(firstExtra, firstExtra + 272)).toEqual(raw.slice(0x4_88, 0x4_88 + 272));
    plan.placed[1026] = required(plan.placed[1025]);
    expect(() => exportLivingDexSave(raw, plan)).toThrow();
  });

  test('binds the updated bank to its committed extension and preserves the older slot', () => {
    const raw = makeSyntheticBb2Save();
    raw.copyWithin(0x8_00_00, slotBase, slotBase + 0x2_00_00);
    raw[0x8_00_00 + 20] = 6;
    const sorted = exportLivingDexSave(
      raw,
      planLivingDexSort(raw, (sp) => sp),
    );
    expect(sorted.slice(slotBase + 52, slotBase + 84)).toEqual(new Uint8Array(mainHash(sorted)));
    expect(sorted.slice(slotBase + 84, slotBase + 116)).toEqual(new Uint8Array(slotHash(sorted)));
    expect(sorted.subarray(0x8_00_00, slotBase)).toEqual(raw.subarray(0x8_00_00, slotBase));
    expect(sorted.subarray(slotBase + 128, slotBase + 0x2_00_00)).toEqual(
      raw.subarray(slotBase + 128, slotBase + 0x2_00_00),
    );
  });

  test('rejects a damaged or uncommitted extension before exporting', () => {
    for (const index of [52, 84, 128, 0x1_ff_f0]) {
      const raw = makeSyntheticBb2Save();
      raw[slotBase + index] = required(raw[slotBase + index]) ^ 1;
      expect(() => planLivingDexSort(raw, (sp) => sp)).toThrow();
    }
  });

  test('rejects a stale plan even when both saves have the same counter', () => {
    const original = makeSyntheticBb2Save();
    const plan = planLivingDexSort(original, (sp) => sp);
    const changed = exportLivingDexSave(original, plan);
    expect(() => exportLivingDexSave(changed, plan)).toThrow();
  });

  test.each([
    [0, 0],
    [0x50_57, 168],
    [0x50_58, 772],
    [0x50_59, 2188],
    [0x50_5a, 2656],
    [0x50_5b, 5072],
    [0x50_5c, 5168],
  ])('Unwritten banks and vault survive Living Dex export (format %i, %i bytes)', (format, size) => {
    const save = makeSyntheticBb2Save();
    save.fill(0x45, 0x0f_c0_00);
    const campaign = Buffer.from(save.buffer, 0xf_c0_00, 8192);
    campaign.write('UNWR');
    campaign.writeUInt16LE(3, 4);
    campaign.writeUInt16LE(format, 566);
    const digest = createHash('sha256').update(campaign.subarray(0, 2948)).digest();
    campaign.set(digest, 2948);
    const start = format === 0x50_5c ? 3008 : 3072;
    const marker = (raw: Uint8Array) =>
      createHash('sha256')
        .update(slotHash(raw))
        .update(digest)
        .update(campaign.subarray(start, start + size))
        .digest()
        .subarray(0, 16);
    campaign.set(marker(save), 8176);
    const expected = save.slice(0x0f_c0_00);
    const plan = planLivingDexSort(save, (sp) => sp);
    expect(plan.hasDsvTrailer).toBe(false);
    const out = exportLivingDexSave(save, plan);
    expected.set(marker(out), 8176);
    expect(out.slice(0x0f_c0_00)).toEqual(expected);
  });
  test('accepts raw 1 MiB and rejects DeSmuME .dsv saves', () => {
    const raw1m = makeSyntheticBb2Save().subarray(0, BB2_RAW_SAVE_SIZE);
    const out = exportLivingDexSave(
      raw1m,
      planLivingDexSort(raw1m, (sp) => sp),
    );
    expect(detectActiveBb2Copy(out).counter).toBe(7);
    const trailer = new TextEncoder().encode('|-DESMUME SAVE FILE-|');
    const dsv = new Uint8Array(raw1m.length + trailer.length);
    dsv.set(raw1m, 0);
    dsv.set(trailer, raw1m.length);
    expect(() => detectActiveBb2Copy(dsv)).toThrow();
  });

  test('round-trips the native save factory fixture and preserves the fallback bank', () => {
    const fixture = spawnSync(
      'python3',
      [
        '-c',
        `
import sys
from tests.port.test_save_factory import _make_synthetic_boundless_1m
sys.stdout.buffer.write(_make_synthetic_boundless_1m())
`,
      ],
      { cwd: import.meta.dirname + '/../..', maxBuffer: 2 * BB2_RAW_SAVE_SIZE },
    );
    expect(fixture.status, fixture.stderr.toString()).toBe(0);
    const raw = new Uint8Array(fixture.stdout);
    expect(parseBb2Save(raw).sequence).toBe(7);
    const sorted = exportLivingDexSave(
      raw,
      planLivingDexSort(raw, (sp) => sp),
    );
    expect(parseBb2Save(sorted).sequence).toBe(7);
    expect(sorted.subarray(0xc_50_00)).toEqual(raw.subarray(0xc_50_00));
  });

  if (fs.existsSync(casteliaSavePath)) {
    test('round-trips a real 1 MiB Boundless Black 2 save with 90/90 CRC16 validity', () => {
      const realBytes = new Uint8Array(fs.readFileSync(casteliaSavePath));
      const det = detectActiveBb2Copy(realBytes);

      expect(validateBb2Copy(realBytes, det.base).blocksOk).toBe(90);

      const plan = planLivingDexSort(realBytes, (sp) => sp);
      const sorted = exportLivingDexSave(realBytes, plan);

      expect(validateBb2Copy(sorted, det.base).valid).toBe(true);
      expect(validateBb2Copy(sorted, det.base).blocksOk).toBe(90);

      // Verify Party block (0x18e00..0x19334) is byte-for-byte untouched
      const partyOrig = realBytes.slice(det.base + 0x1_8e_00, det.base + 0x1_8e_00 + 0x5_34);
      const partyOut = sorted.slice(det.base + 0x1_8e_00, det.base + 0x1_8e_00 + 0x5_34);

      expect(partyOut).toEqual(partyOrig);
      // Verify box 0 offset is well-formed
      expect(boxDataOffset(det.base, 0)).toBe(det.base + 0x4_00);
    });
  }
});
