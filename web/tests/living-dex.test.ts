import { required } from '../src/lib/required';
import { describe, expect, test } from 'bun:test';
import fs from 'node:fs';
import {
  BB2_BLOCKS,
  BB2_RAW_SAVE_SIZE,
  crc16Ccitt,
  validateBb2Copy,
  detectActiveBb2Copy,
  planLivingDexSort,
  exportLivingDexSave,
  boxDataOffset,
} from '../src/lib/living-dex';

function makeSyntheticBb2Save(): Uint8Array {
  const buf = new Uint8Array(BB2_RAW_SAVE_SIZE);
  const dv = new DataView(buf.buffer);
  const base = 0;

  // Write valid CRCs for all 90 blocks + checksum table
  for (let i = 0; i < BB2_BLOCKS.length; i++) {
    const [bo, bl] = required(BB2_BLOCKS[i]);
    const c = crc16Ccitt(buf, base + bo, bl);
    dv.setUint16(base + bo + bl + 2, c, true);
    dv.setUint16(base + 0x3_62_00 + i * 2, c, true);
  }

  dv.setUint32(base + 0x3_62_b4, 7, true);
  dv.setUint16(base + 0x3_62_c2, crc16Ccitt(buf, base + 0x3_62_00, 0xb4), true);

  return buf;
}

describe('Boundless Black 2 1 MiB Living Dex Organizer', () => {
  test('validates 90-block CRC16 layout and exports clean sorted copy', () => {
    const raw = makeSyntheticBb2Save();

    expect(validateBb2Copy(raw, 0).valid).toBe(true);
    expect(detectActiveBb2Copy(raw).counter).toBe(7);

    const plan = planLivingDexSort(raw, (sp) => sp);

    expect(plan.totalMonsAndEggs).toBe(0);
    expect(plan.boxNames[0]).toBe('001-030');
    expect(plan.boxes.length).toBe(40);

    const exported = exportLivingDexSave(raw, plan);

    expect(exported.length).toBe(raw.length);
    expect(validateBb2Copy(exported, 0).valid).toBe(true);
    // Original buffer untouched
    expect(exported).not.toBe(raw);
  });

  test('preserves DeSmuME .dsv footer verbatim on export', () => {
    const raw = makeSyntheticBb2Save();
    const trailer = new TextEncoder().encode('|-DESMUME SAVE FILE-|');
    const dsv = new Uint8Array(raw.length + trailer.length);
    dsv.set(raw, 0);
    dsv.set(trailer, raw.length);

    const plan = planLivingDexSort(dsv, (sp) => sp);

    expect(plan.hasDsvTrailer).toBe(true);

    const exported = exportLivingDexSave(dsv, plan);

    expect(exported.length).toBe(dsv.length);
    expect(new TextDecoder().decode(exported.slice(BB2_RAW_SAVE_SIZE))).toBe('|-DESMUME SAVE FILE-|');
    expect(validateBb2Copy(exported, 0).valid).toBe(true);
  });

  const realSavePath = '/Users/wsedlacek/Code/pokebw-3ds/build/save-collection/boundless-castelia-gym.sav';

  if (fs.existsSync(realSavePath)) {
    test('round-trips a real 1 MiB Boundless Black 2 save with 90/90 CRC16 validity', () => {
      const realBytes = new Uint8Array(fs.readFileSync(realSavePath));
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
