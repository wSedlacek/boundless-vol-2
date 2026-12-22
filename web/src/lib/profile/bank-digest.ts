import { Sha256 } from '../sha256';

export const TABLE_OFF = 0x3_62_00;
// Exact 90-block BB2 1 MiB save layout (verified 90/90 on real BB2 saves)
export const BB2_BLOCKS: ReadonlyArray<readonly [number, number]> = [
  [0x0_00_00, 0x3_e0],
  ...Array.from({ length: 24 }, (_, i) => [0x4_00 + i * 0x10_00, 0xf_f0] as const),
  [0x1_84_00, 0x9_ec],
  [0x1_8e_00, 0x5_34],
  [0x1_94_00, 0xb0],
  [0x1_95_00, 0xa8],
  [0x1_96_00, 0x13_38],
  [0x1_aa_00, 0x7_c4],
  [0x1_b2_00, 0xd_54],
  [0x1_c0_00, 0x94],
  [0x1_c1_00, 0x6_58],
  [0x1_c8_00, 0xa_94],
  [0x1_d3_00, 0x1_ac],
  [0x1_d5_00, 0x3_ec],
  [0x1_d9_00, 0x5c],
  [0x1_da_00, 0x1_e0],
  [0x1_dc_00, 0xa8],
  [0x1_dd_00, 0x4_60],
  [0x1_e2_00, 0x14_00],
  [0x1_f7_00, 0x2_a4],
  [0x1_fa_00, 0xe0],
  [0x1_fb_00, 0x3_4c],
  [0x1_ff_00, 0x4_e0],
  [0x2_04_00, 0xf8],
  [0x2_05_00, 0x2_fc],
  [0x2_08_00, 0x94],
  [0x2_09_00, 0x3_5c],
  [0x2_0d_00, 0x1_d4],
  [0x2_0f_00, 0x1_e0],
  [0x2_11_00, 0xf0],
  [0x2_12_00, 0x1_b4],
  [0x2_14_00, 0x4_dc],
  [0x2_19_00, 0x34],
  [0x2_1a_00, 0x3c],
  [0x2_1b_00, 0x1_ac],
  [0x2_1d_00, 0xb_90],
  [0x2_29_00, 0xac],
  [0x2_2a_00, 0x8_50],
  [0x2_33_00, 0x2_84],
  [0x2_36_00, 0x10],
  [0x2_37_00, 0xa8],
  [0x2_38_00, 0x1_6c],
  [0x2_3a_00, 0x80],
  [0x2_3b_00, 0xfc],
  [0x2_3c_00, 0x16_a8],
  [0x2_53_00, 0x4_98],
  [0x2_58_00, 0x60],
  [0x2_59_00, 0xfc],
  [0x2_5a_00, 0x3_e4],
  [0x2_5e_00, 0xf0],
  ...Array.from({ length: 16 }, (_, i) => [0x2_5f_00 + i * 0x10_00, 0xf_f0] as const),
  [0x3_5f_00, 0x2_90],
];

// Match compute_main_save_sha256 in bb2_ext_save.c, including the NUL and little-endian block metadata.
export function mainDigest(bytes: Uint8Array, base: number) {
  const hash = new Sha256().update(new TextEncoder().encode('B2DEX-native-v2\0'));
  const metadata = new Uint8Array(8);
  const view = new DataView(metadata.buffer);
  for (const [index, [offset, size]] of BB2_BLOCKS.entries()) {
    view.setUint32(0, index, true);
    view.setUint32(4, size, true);
    hash.update(metadata).update(bytes.subarray(base + offset, base + offset + size));
  }
  return hash.update(bytes.subarray(base + TABLE_OFF, base + TABLE_OFF + 0xc4)).digestBytes();
}

export function slotDigest(slot: Uint8Array, size: number) {
  return new Sha256()
    .update(slot.subarray(0, 0x54))
    .update(new Uint8Array(32))
    .update(slot.subarray(0x74, 0x80 + size))
    .digestBytes();
}
