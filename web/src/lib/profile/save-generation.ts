import { BB2_BLOCKS, TABLE_OFF, mainDigest, slotDigest } from './bank-digest';
import { RAW_SAVE_SIZE, UNWRITTEN_SAVE_SIZE } from './save-format';
import { campaignSlots, matchesCampaign } from './unwritten-binding';
import { required } from '../required';

const schema = [0x93, 0x31, 0xc9, 0xa0, 0xcd, 0xb7, 0x46, 0x25, 0x90, 0x48, 0xc4, 0x8a, 0x27, 0x6c, 0xe1, 0xaf];
const decoder = new TextDecoder();

const COPY_BASES = [0x0_00_00, 0xc_50_00] as const;
const COUNTER_OFF = 0x3_62_b4;
export const TABLE_CRC_OFF = 0x3_62_c2;
const CRC_TABLE = (() => {
  const tbl = new Uint16Array(256);

  for (let i = 0; i < 256; i++) {
    let c = i << 8;

    for (let b = 0; b < 8; b++) {
      c = c & 0x80_00 ? ((c << 1) ^ 0x10_21) & 0xff_ff : (c << 1) & 0xff_ff;
    }

    tbl[i] = c;
  }

  return tbl;
})();

export function crc16Ccitt(bytes: Uint8Array, offset: number, length: number): number {
  if (
    !Number.isInteger(offset) ||
    !Number.isInteger(length) ||
    offset < 0 ||
    length < 0 ||
    offset + length > bytes.length
  ) {
    throw new RangeError('Invalid checksum range');
  }
  let c = 0xff_ff;
  // Validate once above. Both reads stay in range, including the 8-bit table index.
  for (let i = offset; i < offset + length; i++) {
    c = ((c << 8) ^ (CRC_TABLE[(c >>> 8) ^ (bytes[i] ?? 0)] ?? 0)) & 0xff_ff;
  }

  return c;
}

export function boxDataOffset(base: number, boxIdx: number): number {
  return base + (boxIdx < 24 ? 0x4_00 + boxIdx * 0x10_00 : 0x2_5f_00 + (boxIdx - 24) * 0x10_00);
}

export function boxNameOffset(base: number, boxIdx: number): number {
  return base + (boxIdx < 24 ? 0x00_04 + boxIdx * 40 : 0x3_5f_00 + (boxIdx - 24) * 40);
}

export function validateBb2Copy(
  bytes: Uint8Array,
  base: number,
): { valid: boolean; blocksOk: number; counter: number } {
  if (bytes.length < base + 0x3_63_00) {
    return { valid: false, blocksOk: 0, counter: 0 };
  }

  const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const storedTblCrc = dv.getUint16(base + TABLE_CRC_OFF, true);
  const calcTblCrc = crc16Ccitt(bytes, base + TABLE_OFF, 0xb4);
  const counter = dv.getUint32(base + COUNTER_OFF, true);

  if (
    storedTblCrc !== calcTblCrc ||
    dv.getUint32(base + COUNTER_OFF + 4, true) !== 0x3_62_c4 ||
    dv.getUint32(base + COUNTER_OFF + 8, true) !== 0x31_05_35_27
  ) {
    return { valid: false, blocksOk: 0, counter };
  }

  let ok = 0;

  for (let i = 0; i < BB2_BLOCKS.length; i++) {
    const [bo, bl] = required(BB2_BLOCKS[i]);
    const calc = crc16Ccitt(bytes, base + bo, bl);
    const tblVal = dv.getUint16(base + TABLE_OFF + i * 2, true);
    const blkVal = dv.getUint16(base + bo + bl + 2, true);

    if (calc === tblVal && calc === blkVal) {
      ok++;
    }
  }

  return { valid: ok === BB2_BLOCKS.length, blocksOk: ok, counter };
}

export function resolveGeneration(bytes: Uint8Array) {
  if (bytes.length !== RAW_SAVE_SIZE && bytes.length !== UNWRITTEN_SAVE_SIZE) {
    return null;
  }
  const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const candidates = [];
  for (const base of COPY_BASES) {
    const { valid, counter } = validateBb2Copy(bytes, base);
    if (!valid) {
      continue;
    }
    const bankHash = mainDigest(bytes, base);
    for (const offset of [0x8_00_00, 0xa_00_00]) {
      const slot = bytes.subarray(offset, offset + 0x2_00_00);
      const view = new DataView(slot.buffer, slot.byteOffset, slot.byteLength);
      const size = view.getUint32(12, true);
      if (
        decoder.decode(slot.subarray(0, 8)) !== 'B2DEXEXT' ||
        view.getUint16(8, true) !== 1 ||
        view.getUint16(10, true) !== 0x80 ||
        size < 0x44_e0 ||
        size > 0x56_58 ||
        view.getUint32(16, true) !== 4096 ||
        view.getUint32(20, true) !== counter ||
        view.getUint32(24, true) !== 0 ||
        slot.subarray(28, 36).every((b) => b === 255) ||
        !schema.every((b, i) => slot[36 + i] === b) ||
        !bankHash.every((b, i) => slot[0x34 + i] === b) ||
        !slot.subarray(0x74, 0x80).every((b) => b === 0) ||
        decoder.decode(slot.subarray(0x1_ff_f0)) !== 'B2DEX-COMMIT-v1!' ||
        !slot.subarray(0x80 + size, 0x1_ff_f0).every((b) => b === 255) ||
        !slotDigest(slot, size).every((b, i) => slot[0x54 + i] === b)
      ) {
        continue;
      }

      const campaign =
        bytes.length === UNWRITTEN_SAVE_SIZE
          ? campaignSlots
              .filter((off) => matchesCampaign(bytes, off, offset))
              .sort((a, b) => Number(dv.getBigUint64(b + 8, true) - dv.getBigUint64(a + 8, true)))[0]
          : undefined;
      if (bytes.length === UNWRITTEN_SAVE_SIZE && campaign === undefined) {
        continue;
      }
      candidates.push({ base, counter, offset, length: size, campaign, generation: view.getBigUint64(28, true) });
    }
  }
  // Save counters wrap at 32 bits. The extension generation disambiguates repeated counters.
  candidates.sort((a, b) => (b.counter - a.counter) | 0 || Number(b.generation - a.generation));
  const first = candidates[0];
  const second = candidates.find((candidate) => candidate.offset !== first?.offset);
  if (
    first &&
    second &&
    first.counter === second.counter &&
    first.generation === second.generation &&
    !bytes.subarray(first.offset, first.offset + 128).every((b, i) => b === bytes[second.offset + i])
  ) {
    return null;
  }
  return first ?? null;
}
