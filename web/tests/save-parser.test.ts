import { BB2_BLOCKS, mainDigest, slotDigest } from '../src/lib/profile/bank-digest';
import { Sha256 } from '../src/lib/sha256';
import { expect, test } from 'bun:test';
import { required } from '../src/lib/required';
import { planOwnedEntries } from '../src/lib/profile/dex-planner';
import type { DexEntry } from '../src/lib/types';
import { Effect } from 'effect';
import {
  CameraMediaProvider,
  CameraUnavailableError,
  DESMUME_FOOTER_MAGIC,
  DESMUME_FOOTER_SIZE,
  GEN5_CHAR_MAP,
  LIVESYNC_INITIAL_RETRY_MS,
  LIVESYNC_MAX_RETRY_MS,
  NAT_NAMES,
  PK5_PERMS,
  RAW_SAVE_SIZE,
  UNWRITTEN_SAVE_SIZE,
  SaveParseError,
  TYPE_NAMES,
  acquireCameraStream,
  buildQrCropPasses,
  computeReconnectDelayMs,
  crc16,
  createBurstCoalescer,
  createCameraSessionController,
  decodePk5,
  nextReconnectDelayMs,
  parseBb2Save,
  parseBb2SaveEffect,
  readU16Str,
  stripDesmumeFooter,
  trainerIdFromFlag,
} from '../src/lib/profile';
import type { MediaStreamLike } from '../src/lib/profile';

function writeAscii(buf: Uint8Array, offset: number, text: string): void {
  for (let i = 0; i < text.length; i++) {
    buf[offset + i] = text.charCodeAt(i);
  }
}

function writeU16Str(dv: DataView, offset: number, text: string): void {
  for (let i = 0; i < text.length; i++) {
    dv.setUint16(offset + i * 2, text.charCodeAt(i), true);
  }
  dv.setUint16(offset + text.length * 2, 0xff_ff, true);
}

interface SyntheticMonSpec {
  readonly pid: number;
  readonly species: number;
  readonly tid: number;
  readonly sid: number;
  readonly heldItem: number;
  readonly ability: number;
  readonly nature: number;
  readonly exp: number;
  readonly moves: ReadonlyArray<number>;
  readonly ivs: readonly [number, number, number, number, number, number];
  readonly level: number;
  readonly hp: number;
  readonly maxHp: number;
  readonly isParty: boolean;
  readonly nickname?: string;
  readonly otName?: string;
}

function encodeSyntheticPk5(spec: SyntheticMonSpec): Uint8Array {
  const plain = new Uint8Array(128);
  const d = new DataView(plain.buffer);
  d.setUint16(0x00, spec.species, true);
  d.setUint16(0x02, spec.heldItem, true);
  d.setUint16(0x04, spec.tid, true);
  d.setUint16(0x06, spec.sid, true);
  d.setUint32(0x08, spec.exp, true);
  plain[0x0c] = 70;
  plain[0x0d] = spec.ability & 0xff;
  if (spec.species === 448) {
    d.setUint16(0x18, 1000, true);
    plain[0x0e] = 5;
    plain[0x38] = 1;
  }
  plain[0x39] = spec.nature;
  for (let i = 0; i < 4; i++) {
    d.setUint16(0x20 + i * 2, spec.moves[i] ?? 0, true);
    plain[0x28 + i] = 15;
  }
  const [hpIv, atkIv, defIv, spaIv, spdIv, speIv] = spec.ivs;
  let ivWord =
    (hpIv & 31) |
    ((atkIv & 31) << 5) |
    ((defIv & 31) << 10) |
    ((speIv & 31) << 15) |
    ((spaIv & 31) << 20) |
    ((spdIv & 31) << 25);
  if (spec.nickname) {
    ivWord = (ivWord | 0x80_00_00_00) >>> 0;
    writeU16Str(d, 0x40, spec.nickname);
  }
  d.setUint32(0x30, ivWord >>> 0, true);
  if (spec.otName) {
    writeU16Str(d, 0x60, spec.otName);
  }

  let checksum = 0;
  for (let i = 0; i < 128; i += 2) {
    checksum = (checksum + d.getUint16(i, true)) & 0xff_ff;
  }

  const order = PK5_PERMS[((spec.pid >>> 13) & 31) % 24];
  const shuffled = new Uint8Array(128);
  for (let i = 0; i < 4; i++) {
    const srcBlock = order?.[i] ?? i;
    shuffled.set(plain.subarray(srcBlock * 32, srcBlock * 32 + 32), i * 32);
  }

  const out = new Uint8Array(spec.isParty ? 220 : 136);
  const ov = new DataView(out.buffer);
  ov.setUint32(0, spec.pid >>> 0, true);
  ov.setUint16(4, 0, true);
  ov.setUint16(6, checksum, true);

  const sv = new DataView(shuffled.buffer);
  let seed = checksum;
  for (let i = 0; i < 128; i += 2) {
    seed = (Math.imul(seed, 0x41_c6_4e_6d) + 0x60_73) >>> 0;
    ov.setUint16(8 + i, sv.getUint16(i, true) ^ (seed >>> 16), true);
  }

  if (spec.isParty) {
    const battle = new Uint8Array(84);
    const bv = new DataView(battle.buffer);
    battle[4] = spec.level;
    bv.setUint16(6, spec.hp, true);
    bv.setUint16(8, spec.maxHp, true);
    let bseed = spec.pid >>> 0;
    for (let i = 0; i < 84; i += 2) {
      bseed = (Math.imul(bseed, 0x41_c6_4e_6d) + 0x60_73) >>> 0;
      ov.setUint16(136 + i, bv.getUint16(i, true) ^ (bseed >>> 16), true);
    }
  }

  return out;
}

function sealSyntheticUnwrittenSave(buf: Uint8Array): Uint8Array {
  const dv = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
  for (const [i, [off, size]] of BB2_BLOCKS.entries()) {
    const crc = crc16(buf, off, size);
    dv.setUint16(off + size + 2, crc, true);
    dv.setUint16(0x3_62_00 + i * 2, crc, true);
  }
  dv.setUint16(0x3_62_c2, crc16(buf, 0x3_62_00, 180), true);
  dv.setUint32(0x3_62_b8, 0x3_62_c4, true);
  dv.setUint32(0x3_62_bc, 0x31_05_35_27, true);
  buf.set(Buffer.from('9331c9a0cdb746259048c48a276ce1af', 'hex'), 0x8_00_00 + 36);
  buf.fill(255, 0x8_00_00 + 128 + 0x56_58, 0x9_ff_f0);
  dv.setBigUint64(0x8_00_00 + 28, 2n, true);
  dv.setUint32(0x3_62_b4, 9, true);
  buf.set(mainDigest(buf, 0), 0x8_00_00 + 52);
  buf.set(slotDigest(buf.subarray(0x8_00_00), 0x56_58), 0x8_00_00 + 84);
  writeAscii(buf, 0x9_ff_f0, 'B2DEX-COMMIT-v1!');
  writeAscii(buf, 0x0f_c0_00, 'UNWR');
  dv.setUint16(0x0f_c0_04, 3, true);
  dv.setUint32(0x0f_c0_08, 1, true);
  buf[0x0f_c0_10] = 0; // BW2 era
  buf.set(new Sha256().update(buf.subarray(0x0f_c0_00, 0x0f_c0_00 + 2948)).digestBytes(), 0x0f_c0_00 + 2948);
  buf.set(
    new Sha256()
      .update(buf.subarray(0x8_00_00 + 84, 0x8_00_00 + 116))
      .update(buf.subarray(0x0f_c0_00 + 2948, 0x0f_c0_00 + 2980))
      .digestBytes()
      .subarray(0, 16),
    0x0f_c0_00 + 0x1f_f0,
  );
  return buf;
}

function buildSyntheticBb2Save(): Uint8Array {
  const buf = new Uint8Array(UNWRITTEN_SAVE_SIZE);
  const dv = new DataView(buf.buffer);

  // Older B2DEXEXT slot at 0xA0000 (seq = 3)
  writeAscii(buf, 0xa_00_00, 'B2DEXEXT');
  dv.setUint16(0xa_00_08, 1, true);
  dv.setUint16(0xa_00_0a, 0x80, true);
  dv.setUint32(0xa_00_0c, 0x56_58, true);
  dv.setUint32(0xa_00_10, 4096, true);
  dv.setUint32(0xa_00_14, 3, true);

  // Newer B2DEXEXT slot at 0x80000 (seq = 9)
  const slotOff = 0x8_00_00;
  writeAscii(buf, slotOff, 'B2DEXEXT');
  dv.setUint16(slotOff + 8, 1, true);
  dv.setUint16(slotOff + 10, 0x80, true);
  dv.setUint32(slotOff + 12, 0x56_58, true);
  dv.setUint32(slotOff + 16, 4096, true);
  dv.setUint32(slotOff + 20, 9, true);

  // Mark Snivy (Dex 495) caught + seen, Lucario (Dex 448) shiny seen
  const sStart = slotOff + 0x80;
  buf[sStart + (495 >>> 3)] = (buf[sStart + (495 >>> 3)] ?? 0) | (1 << (495 & 7));
  buf[sStart + 0x6_00 + (448 >>> 3)] = (buf[sStart + 0x6_00 + (448 >>> 3)] ?? 0) | (1 << (448 & 7));

  // Add RGNF TLV block (Johto badge #1 + Johto League flag)
  const rgnfOff = sStart + 0x45_00;
  writeAscii(buf, rgnfOff, 'RGNF');
  dv.setUint16(rgnfOff + 6, 0x1_80, true);
  const jBadgeBit = 0x3f_62 - 0x34_00;
  buf[rgnfOff + 8 + (jBadgeBit >>> 3)] = (buf[rgnfOff + 8 + (jBadgeBit >>> 3)] ?? 0) | (1 << (jBadgeBit & 7));
  const jlBit = 0x35_2b - 0x34_00;
  buf[rgnfOff + 8 + (jlBit >>> 3)] = (buf[rgnfOff + 8 + (jlBit >>> 3)] ?? 0) | (1 << (jlBit & 7));

  const bag = 0x1_84_00;
  dv.setUint16(bag, 83, true);
  dv.setUint16(bag + 2, 1, true);
  dv.setUint16(bag + 4, 85, true);
  dv.setUint16(bag + 0x9_ee, crc16(buf, bag, 0x9_ec), true);

  // Trainer info block (0x19400, size 0xB0)
  const pOff = 0x1_94_00;
  writeU16Str(dv, pOff + 4, 'Hilbert');
  dv.setUint16(pOff + 0x14, 12_345, true);
  dv.setUint16(pOff + 0x16, 54_321, true);
  buf[pOff + 0x21] = 0;
  dv.setUint16(pOff + 0x24, 12, true);
  buf[pOff + 0x26] = 34;
  buf[pOff + 0x27] = 56;
  dv.setUint16(pOff + 0xb2, crc16(buf, pOff, 0xb0), true);

  // Money + Unova badge mask (0x21100, size 0xF0)
  const mOff = 0x2_11_00;
  dv.setUint32(mOff, 98_765, true);
  buf[mOff + 4] = 0b0001_1111;
  dv.setUint16(mOff + 0xf2, crc16(buf, mOff, 0xf0), true);

  // Position block (0x19500, size 0xA8) -> Zone 427 (Aspertia City)
  const posOff = 0x1_95_00;
  dv.setUint16(posOff + 4, 427, true);
  dv.setUint16(posOff + 0xaa, crc16(buf, posOff, 0xa8), true);

  // EventWork block (0x1FF00, size 0x4E0): starter = Snivy (0), trainer win flag 1521 (tid 1), HoF 0x960
  const evOff = 0x1_ff_00;
  dv.setUint16(evOff + 2 * (0x40_3d - 0x40_00), 0, true);
  const flBase = 0x2_02_5e;
  buf[flBase + (1521 >>> 3)] = (buf[flBase + (1521 >>> 3)] ?? 0) | (1 << (1521 & 7));
  buf[flBase + (0x9_60 >>> 3)] = (buf[flBase + (0x9_60 >>> 3)] ?? 0) | (1 << (0x9_60 & 7));
  buf[flBase + (2642 >>> 3)] = (buf[flBase + (2642 >>> 3)] ?? 0) | (1 << (2642 & 7));
  dv.setUint16(evOff + 0x4_e2, crc16(buf, evOff, 0x4_e0), true);

  // Party block (0x18E00, size 0x534) with 1 shiny Lucario
  const ptOff = 0x1_8e_00;
  buf[ptOff + 4] = 1;
  // Make shinyXor < 8: tid 12345 (0x3039) ^ sid 54321 (0xD431) = 0xE408 -> pid 0x0000E408 gives shinyXor = 0
  const partyMon = encodeSyntheticPk5({
    pid: 0x00_00_e4_08,
    species: 448,
    tid: 12_345,
    sid: 54_321,
    heldItem: 270,
    ability: 39,
    nature: 13,
    exp: 125_000,
    moves: [396, 370, 418, 14],
    ivs: [31, 31, 30, 29, 28, 31],
    level: 50,
    hp: 145,
    maxHp: 145,
    isParty: true,
    nickname: 'Aura',
    otName: 'Hilbert',
  });
  buf.set(partyMon, ptOff + 8);
  dv.setUint16(ptOff + 0x5_36, crc16(buf, ptOff, 0x5_34), true);

  // PC Box 0 (0x400, size 0xFF0) with 1 Snivy
  const box0Off = 0x4_00;
  const boxMon = encodeSyntheticPk5({
    pid: 0x12_34_56_78,
    species: 495,
    tid: 12_345,
    sid: 54_321,
    heldItem: 0,
    ability: 65,
    nature: 10,
    exp: 8000,
    moves: [33, 43],
    ivs: [20, 21, 22, 23, 24, 25],
    level: 20,
    hp: 0,
    maxHp: 0,
    isParty: false,
    otName: 'Hilbert',
  });
  buf.set(boxMon, box0Off);
  dv.setUint16(box0Off + 0xf_f2, crc16(buf, box0Off, 0xf_f0), true);

  return sealSyntheticUnwrittenSave(buf);
}

// 1. CRC-16 CCITT-FALSE & static tables
test('extended bag includes late TMs and HM07 without reading usage bits as items', () => {
  const save = buildSyntheticBb2Save();
  const tm = 0x8_00_00 + 0x80 + 0x47_00;
  writeAscii(save, tm, 'TMHM');
  new DataView(save.buffer).setUint16(tm + 6, 0x40, true);
  for (const id of [1099, 1127, 1178, 1280]) {
    const off = tm + 8 + ((id - 1024) >>> 3);
    save[off] = (save[off] ?? 0) | (1 << (id & 7));
  }
  const ids = parseBb2Save(sealSyntheticUnwrittenSave(save)).ownedItemIds;
  for (const id of [1099, 1127, 1178]) {
    expect(ids).toContain(id);
  }
  expect(ids).not.toContain(1280);
});

test('Mt. Mortar records Kiyo before the party has space for Tyrogue', () => {
  const save = buildSyntheticBb2Save();
  const flag = 0x8_00_00 + 0x80 + 0x45_00 + 8 + ((0x35_0d - 0x34_00) >>> 3);
  save[flag] = (save[flag] ?? 0) | (1 << 5);
  const parsed = parseBb2Save(sealSyntheticUnwrittenSave(save));
  expect(parsed.trainerWins).toContain(1259);
  expect(parsed.activeFlags).not.toContain(0x35_0c);
  expect(trainerIdFromFlag(0x35_0c)).toBe(0);
  for (const id of [
    1028, 1029, 1030, 1031, 1045, 1046, 1047, 1048, 1049, 1050, 1051, 1052, 1053, 1054, 1267, 1268, 1269, 1270, 1271,
  ]) {
    expect(trainerIdFromFlag(0x44_00 + id - 1000)).toBe(id);
  }
});

test('Tower and Treehollow progress use the newest valid key block and isolate current run wins', () => {
  const save = buildSyntheticBb2Save();
  const view = new DataView(save.buffer);
  const key = 0x2_58_00;
  save.set([1, 18, 2, 4, 9], key + 28);
  view.setUint32(key + 4, 0x80_00_00_01, true);
  view.setUint16(key + 0x62, crc16(save, key, 0x60), true);
  expect(parseBb2Save(sealSyntheticUnwrittenSave(save)).tower).toEqual({
    black: 9,
    white: 4,
    run: { floor: 18, room: 2, flags: [0x80_00_00_01, 0, 0, 0, 0] },
  });
  save[key + 28] = 0;
  expect(() => parseBb2Save(save)).toThrow();
  view.setUint16(key + 0x62, crc16(save, key, 0x60), true);
  expect(parseBb2Save(sealSyntheticUnwrittenSave(save)).tower?.run).toBeNull();
});

test('crc16 matches standard CCITT-FALSE vectors and constants are complete', () => {
  const vec = new TextEncoder().encode('123456789');
  expect(crc16(vec, 0, vec.length)).toBe(0x29_b1);
  expect(crc16(new Uint8Array(0), 0, 0)).toBe(0xff_ff);
  expect(NAT_NAMES.length).toBe(25);
  expect(TYPE_NAMES.length).toBe(18);
  expect(GEN5_CHAR_MAP[0x24_6d]).toBe('♂');
  expect(GEN5_CHAR_MAP[0x24_6e]).toBe('♀');
});

test('readU16Str, species normalizers, and trainerIdFromFlag decode Gen 5 fields', () => {
  const bytes = new Uint8Array(12);
  const dv = new DataView(bytes.buffer);
  dv.setUint16(0, 0x00_4e, true);
  dv.setUint16(2, 0x24_6d, true);
  dv.setUint16(4, 0xff_ff, true);
  expect(readU16Str(dv, 0, 6)).toBe('N♂');

  expect(trainerIdFromFlag(1521)).toBe(1);
  expect(trainerIdFromFlag(0x32_00)).toBe(817);
  expect(trainerIdFromFlag(0x44_00)).toBe(1000);
  expect(trainerIdFromFlag(50)).toBe(0);
});

// 2. Full synthetic 2 MiB Unwritten .sav parsing & 1 MiB / .dsv rejection
test('parseBb2Save decodes a synthetic 2 MiB Pokémon Unwritten save including party and boxed PK5 mons', async () => {
  const save = buildSyntheticBb2Save();
  const parsed = parseBb2Save(sealSyntheticUnwrittenSave(save));
  expect(parsed.unwritten?.era).toBe('bw2');

  expect(parsed.source).toBe('save');
  expect(parsed.trainer).toBe('Hilbert');
  expect(parsed.tid).toBe(12_345);
  expect(parsed.sid).toBe(54_321);
  expect(parsed.playSeconds).toBe(12 * 3600 + 34 * 60 + 56);
  expect(parsed.money).toBe(98_765);
  expect(parsed.unovaBadgeMask).toBe(0b0001_1111);
  expect(parsed.johtoBadgeMask).toBe(1);
  expect(parsed.firstLeague).toBe(true);
  expect(parsed.johtoLeague).toBe(true);
  expect(parsed.starter).toBe('snivy');
  expect(parsed.zoneId).toBe(427);
  expect(parsed.sequence).toBe(9);
  expect(parsed.caughtIds).toContain(495);
  expect(parsed.shinySpeciesIds).toContain(448);
  expect(parsed.trainerWins).toContain(1);
  expect(parsed.grottoVisitedMask).toBe(1 << 2);

  expect(parsed.bagItems).toEqual([83]);
  expect(parsed.ownedItemIds).toContain(270);
  expect(parsed.party.length).toBe(1);
  const lead = parsed.party[0];
  expect(lead?.species).toBe(448);
  expect(lead?.companionSteps).toBe(1000);
  expect(lead?.markings).toBe(5);
  expect(lead?.fateful).toBe(true);
  expect(lead?.shiny).toBe(true);
  expect(lead?.nickname).toBe('Aura');
  expect(lead?.otName).toBe('Hilbert');
  expect(lead?.level).toBe(50);
  expect(lead?.hp).toBe(145);
  expect(lead?.maxHp).toBe(145);
  expect(lead?.ivs).toEqual([31, 31, 30, 29, 28, 31]);
  expect(lead?.moves).toEqual([396, 370, 418, 14]);

  const box0 = parsed.boxes?.[0];
  expect(box0?.mons.length).toBe(1);
  expect(box0?.mons[0]?.species).toBe(495);
  expect(box0?.mons[0]?.level).toBe(20);

  const viaEffect = await Effect.runPromise(parseBb2SaveEffect(save));
  expect(viaEffect.trainer).toBe('Hilbert');
});

test.each([0, 0xc_50_00])('reads all 40 boxes and trainer only from committed bank %i', (base) => {
  const bytes = buildSyntheticBb2Save();
  bytes.copyWithin(0x2_5f_00, 0x4_00, 0x14_00);
  bytes.copyWithin(0x3_4f_00, 0x4_00, 0x14_00);
  sealSyntheticUnwrittenSave(bytes);
  bytes.copyWithin(0xc_50_00, 0, 0x3_63_00);
  const other = 0xc_50_00 - base;
  const v = new DataView(bytes.buffer);
  const trainer = other + 0x1_94_00;
  writeU16Str(v, trainer + 4, 'Other');
  v.setUint16(trainer + 0xb0, 10, true);
  v.setUint16(trainer + 0xb2, crc16(bytes, trainer, 0xb0), true);
  bytes.fill(0, other + 0x2_5f_00, other + 0x3_5f_00);
  const parsed = parseBb2Save(bytes);
  expect(parsed.trainer).toBe('Hilbert');
  expect(parsed.boxes?.[24]?.mons).toHaveLength(1);
  expect(parsed.boxes?.[39]?.mons).toHaveLength(1);
});

test('a fully checksummed newer bank without a campaign commit cannot shadow the last complete generation', () => {
  const bytes = buildSyntheticBb2Save();
  const v = new DataView(bytes.buffer);
  const backup = 0xc_50_00;
  const extension = 0xa_00_00;
  bytes.copyWithin(backup, 0, 0x3_63_00);
  bytes.copyWithin(extension, 0x8_00_00, 0xa_00_00);
  v.setUint32(backup + 0x3_62_b4, 10, true);
  v.setUint32(extension + 20, 10, true);
  bytes.set(mainDigest(bytes, backup), extension + 52);
  bytes.set(slotDigest(bytes.subarray(extension), 0x56_58), extension + 84);
  expect(parseBb2Save(bytes).sequence).toBe(9);
  expect(parseBb2Save(bytes.subarray(0, RAW_SAVE_SIZE)).sequence).toBe(10);
});

test('conflicting committed extensions at equal generation fail closed even with identical banks', () => {
  const bytes = buildSyntheticBb2Save().subarray(0, RAW_SAVE_SIZE);
  bytes.copyWithin(0xc_50_00, 0, 0x3_63_00);
  bytes.copyWithin(0xa_00_00, 0x8_00_00, 0xa_00_00);
  bytes[0xa_00_80] = 1;
  bytes.set(slotDigest(bytes.subarray(0xa_00_00), 0x56_58), 0xa_00_00 + 84);
  expect(() => parseBb2Save(bytes)).toThrow();
});

test('accepts raw Vol. I and rejects .dsv containers', () => {
  const raw1m = buildSyntheticBb2Save().subarray(0, RAW_SAVE_SIZE);
  expect(stripDesmumeFooter(raw1m)?.length).toBe(RAW_SAVE_SIZE);
  expect(parseBb2Save(raw1m).unwritten).toBeNull();
  const dsv = new Uint8Array(RAW_SAVE_SIZE + DESMUME_FOOTER_SIZE);
  dsv.set(raw1m, 0);
  writeAscii(dsv, dsv.length - DESMUME_FOOTER_MAGIC.length, DESMUME_FOOTER_MAGIC);
  expect(stripDesmumeFooter(dsv)).toBeNull();
  expect(() => parseBb2Save(dsv)).toThrow();
});

test('parseBb2Save decodes native 2 MiB Pokémon Unwritten saves with dual-bank UNWR and UWPC metadata', () => {
  const unwritten = buildSyntheticBb2Save();
  unwritten.fill(0, 0x0f_c0_00);
  const dv = new DataView(unwritten.buffer);

  dv.setBigUint64(0x8_00_00 + 28, 2n, true);
  dv.setUint32(0x3_62_b4, 9, true);
  unwritten.set(mainDigest(unwritten, 0), 0x8_00_00 + 52);
  unwritten.set(slotDigest(unwritten.subarray(0x8_00_00), 0x56_58), 0x8_00_00 + 84);
  writeAscii(unwritten, 0x9_ff_f0, 'B2DEX-COMMIT-v1!');
  const seal = (off: number) =>
    unwritten.set(new Sha256().update(unwritten.subarray(off, off + 2948)).digestBytes(), off + 2948);
  // Older committed Slot A at 0x0FC000 (gen=2, BW1 era with 5 badges)
  writeAscii(unwritten, 0x0f_c0_00, 'UNWR');
  dv.setUint16(0x0f_c0_04, 3, true);
  dv.setUint32(0x0f_c0_08, 2, true);
  unwritten[0x0f_c0_10] = 1; // BW1 era
  unwritten[0x0f_c0_14] = 0x1f; // 5 BW1 badges
  writeAscii(unwritten, 0x0f_c0_00 + 0x1f_f0, 'UNWR-COMMIT-v1!!');

  // Uncommitted higher-gen Slot B at 0x0FE000 (missing commit marker -> must roll back to Slot A!)
  writeAscii(unwritten, 0x0f_e0_00, 'UNWR');
  dv.setUint16(0x0f_e0_04, 3, true); // version 3
  dv.setUint16(0x0f_e0_06, 0x03, true); // E4 cleared + Liberty Pass claimed
  dv.setUint32(0x0f_e0_08, 5, true); // generation 5
  unwritten[0x0f_e0_10] = 0; // active_era = BW2
  unwritten[0x0f_e0_11] = 1; // bw1_started
  unwritten[0x0f_e0_12] = 1; // bw1_completed
  unwritten[0x0f_e0_14] = 0xff; // 8 BW1 badges
  unwritten[0x0f_e0_17] = 1; // bw1_mega_ring_claimed
  const bw1Name = 'Hilda';
  for (let i = 0; i < bw1Name.length; i++) {
    dv.setUint16(0x0f_e0_18 + i * 2, bw1Name.charCodeAt(i), true);
  }
  dv.setUint16(0x0f_e0_18 + bw1Name.length * 2, 0xff_ff, true);
  dv.setUint32(0x0f_e0_38, 1, true); // memory_link_flags
  unwritten[0x0f_e0_48] = 11; // bw1_mega_stone_count
  unwritten[0x0f_e0_49] = 1; // vault_unlocked
  dv.setUint16(0x0f_e0_4a, 64, true); // vault_mon_count
  dv.setUint16(0x0f_e0_00 + 1530, 12, true); // vault_claimed_count

  seal(0xf_c0_00);
  const rolledBack = parseBb2Save(unwritten);
  expect(rolledBack.unwritten?.generation).toBe(2);
  expect(rolledBack.unwritten?.era).toBe('bw1');
  expect(rolledBack.starter).toBeNull();
  expect(rolledBack.unovaBadgeMask).toBe(0x1f);

  // Now write Slot B's commit marker & committed UWPC Vault Slot A
  seal(0xf_e0_00);
  unwritten.set(
    new Sha256()
      .update(unwritten.subarray(0x8_00_00 + 84, 0x8_00_00 + 116))
      .update(unwritten.subarray(0xf_e0_00 + 2948, 0xf_e0_00 + 2980))
      .digestBytes()
      .subarray(0, 16),
    0xf_ff_f0,
  );
  writeAscii(unwritten, 0x10_00_00, 'UWPC');
  dv.setUint16(0x10_00_04, 1, true);
  dv.setUint16(0x10_00_06, 64, true);
  dv.setUint32(0x10_00_10, 3, true);
  writeAscii(unwritten, 0x10_00_00 + 0x3_ff_f0, 'UWPC-COMMIT-v1!!');

  const parsed = parseBb2Save(unwritten);
  expect(parsed.memoryLink).toBe(true);
  expect(parsed.unwritten).toEqual({
    version: 3,
    generation: 5,
    era: 'bw2',
    bw1Started: true,
    bw1Completed: true,
    campaignStage: 0,
    ideologyChoice: 0,
    irisCleared: false,
    bw1BadgeMask: 0xff,
    bw1Starter: 'snivy',
    bw1MegaRingClaimed: true,
    bw1LibertyPassClaimed: true,
    bw1E4Cleared: true,
    bw1MegaStoneCount: 11,
    bw1MegaStones: [],
    bw1PlayerName: 'Hilda',
    memoryLinkActive: true,
    vaultUnlocked: true,
    vaultMonCount: 64,
    vaultClaimedCount: 12,
    act2FractureVaultActive: false,
    dexSnapshotFlags: 0,
    caughtStaticsLo: 0,
    caughtStaticsHi: 0,
  });
});

test('parseBb2Save and decodePk5 reject invalid sizes, missing B2DEXEXT, and corrupt checksums', async () => {
  const tooSmall = new Uint8Array(512);
  const sizeErr = await Effect.runPromise(Effect.flip(parseBb2SaveEffect(tooSmall)));
  expect(sizeErr).toBeInstanceOf(SaveParseError);
  expect(sizeErr.reason).toBe('size');

  const empty2M = new Uint8Array(UNWRITTEN_SAVE_SIZE);
  const dexErr = await Effect.runPromise(Effect.flip(parseBb2SaveEffect(empty2M)));
  expect(dexErr).toBeInstanceOf(SaveParseError);
  expect(dexErr.reason).toBe('dex-block');

  const corruptPk5 = encodeSyntheticPk5({
    pid: 0x01_02_03_04,
    species: 495,
    tid: 1,
    sid: 2,
    heldItem: 0,
    ability: 65,
    nature: 0,
    exp: 1000,
    moves: [33],
    ivs: [10, 10, 10, 10, 10, 10],
    level: 10,
    hp: 30,
    maxHp: 30,
    isParty: true,
  });
  corruptPk5[20] = (corruptPk5[20] ?? 0) ^ 0xff;
  expect(decodePk5(new DataView(corruptPk5.buffer), 0, true)).toBeNull();
});

// 3. Effect-TS QR Scanner Scope / acquireRelease track-stop guarantees
function makeTrackedStream(label: string, stoppedLog: Array<string>): MediaStreamLike {
  return {
    getTracks: () => [
      { stop: () => stoppedLog.push(`${label}:video`) },
      { stop: () => stoppedLog.push(`${label}:aux`) },
    ],
  };
}

test('acquireCameraStream stops all tracks on scope exit and downstream failure', async () => {
  const stopped: Array<string> = [];
  const provider = async (): Promise<MediaStreamLike> => makeTrackedStream('cam1', stopped);

  const okProgram = Effect.scoped(
    Effect.map(acquireCameraStream({ video: true, audio: false }), (stream) => stream.getTracks().length),
  ).pipe(Effect.provideService(CameraMediaProvider, provider));

  const trackCount = await Effect.runPromise(okProgram);
  expect(trackCount).toBe(2);
  expect(stopped).toEqual(['cam1:video', 'cam1:aux']);

  const failStopped: Array<string> = [];
  const failProgram = Effect.scoped(
    Effect.flatMap(acquireCameraStream({ video: true, audio: false }), () => Effect.fail('boom' as const)),
  ).pipe(Effect.provideService(CameraMediaProvider, async () => makeTrackedStream('cam2', failStopped)));

  const err = await Effect.runPromise(Effect.flip(failProgram));
  expect(err).toBe('boom');
  expect(failStopped).toEqual(['cam2:video', 'cam2:aux']);

  const unavailable = Effect.scoped(acquireCameraStream({ video: true, audio: false })).pipe(
    Effect.provideService(CameraMediaProvider, null),
  );
  const unavailErr = await Effect.runPromise(Effect.flip(unavailable));
  expect(unavailErr).toBeInstanceOf(CameraUnavailableError);
  expect(unavailErr.reason).toBe('unsupported');
});

test('createCameraSessionController deterministically stops prior tracks on camera switch and close', async () => {
  const stopped: Array<string> = [];
  let count = 0;
  const provider = async (): Promise<MediaStreamLike> => {
    count += 1;
    return makeTrackedStream(`cam-${count}`, stopped);
  };

  const controller = createCameraSessionController();
  const first = await Effect.runPromise(controller.acquire({ video: { facingMode: 'environment' } }, provider));
  expect(controller.isActive(first.sessionId)).toBe(true);
  expect(stopped).toEqual([]);

  const second = await Effect.runPromise(controller.acquire({ video: { facingMode: 'user' } }, provider));
  expect(controller.isActive(first.sessionId)).toBe(false);
  expect(controller.isActive(second.sessionId)).toBe(true);
  expect(stopped).toEqual(['cam-1:video', 'cam-1:aux']);

  await Effect.runPromise(controller.close);
  expect(controller.isActive(second.sessionId)).toBe(false);
  expect(stopped).toEqual(['cam-1:video', 'cam-1:aux', 'cam-2:video', 'cam-2:aux']);
  expect(buildQrCropPasses(1280, 720).length).toBe(4);
});

// 4. LiveSync backoff & burst coalescer
test('LiveSync reconnect backoff grows exponentially and caps at 12_000 ms', () => {
  expect(computeReconnectDelayMs(0)).toBe(LIVESYNC_INITIAL_RETRY_MS);
  expect(computeReconnectDelayMs(1)).toBe(2250);
  expect(computeReconnectDelayMs(2)).toBe(3375);
  expect(computeReconnectDelayMs(10)).toBe(LIVESYNC_MAX_RETRY_MS);
  expect(nextReconnectDelayMs(9000)).toBe(LIVESYNC_MAX_RETRY_MS);
});

test('createBurstCoalescer schedules once, flushes synchronously, and cancels cleanly', () => {
  let flushes = 0;
  const coalescer = createBurstCoalescer(() => {
    flushes += 1;
  }, 500);

  coalescer.schedule();
  coalescer.schedule();
  expect(coalescer.isPending()).toBe(true);
  expect(flushes).toBe(0);

  coalescer.flushNow();
  expect(coalescer.isPending()).toBe(false);
  expect(flushes).toBe(1);

  coalescer.schedule();
  expect(coalescer.isPending()).toBe(true);
  coalescer.cancel();
  expect(coalescer.isPending()).toBe(false);
  expect(flushes).toBe(1);
});

const entry = (id: number): DexEntry => ({ i: id, d: id, n: String(id), s: '', t: [], bs: [], ab: [] });

test('Living Dex reserves a real copy across party and PC transfers and stops at the first missing stage', () => {
  const save = parseBb2Save(buildSyntheticBb2Save());
  const snivy = required(save.boxes?.[0]?.mons[0]);
  const plan = (pid: string, living: boolean) =>
    planOwnedEntries(
      [{ ...snivy, pid, shiny: true }],
      save.boxes ?? {},
      new Set([495, 496]),
      new Map([['495-0', entry(495)]]),
      { 496: entry(496), 497: entry(497) },
      { 495: [[496, 'Lv 17', '', 0]], 496: [[497, 'Lv 36', '', 0]] },
      {},
      new Set(),
      { living },
    ).suggestions;
  expect(plan(required(snivy.pid), true)).toHaveLength(0);
  const spare = plan('12345679', true);
  expect(spare.map((row) => row.target.d)).toEqual([496]);
  expect(spare[0]?.location).toBe('PC 1 · #1');
  expect(spare[0]?.gap).toBe(1);
  expect(plan(required(snivy.pid), false)[0]?.steps.map((step) => step.target.d)).toEqual([496, 497]);
});

test('Day Care checks both Egg groups and separates the Incense baby from the ordinary hatch', () => {
  const save = parseBb2Save(buildSyntheticBb2Save());
  const mother = { ...required(save.party[0]), species: 184, form: 0, gender: 1, heldItem: 254 };
  const father = { ...required(save.boxes?.[0]?.mons[0]), species: 25, form: 0, gender: 0, slot: 29 };
  const azumarill = entry(184);
  azumarill.bi = [0, 0, 0, 0, 0, 0, 127, 0, 2, 6, '', []];
  const pikachu = entry(25);
  pikachu.bi = [0, 0, 0, 0, 0, 0, 127, 0, 5, 6, '', []];
  const dex = [azumarill, pikachu, entry(183), entry(298)];
  const pairs = (egg: boolean, noItems: boolean) =>
    planOwnedEntries(
      [mother],
      { 39: { name: 'PC', mons: [{ ...father, egg }] } },
      new Set([184, 25]),
      new Map(dex.map((p) => [p.d + '-0', p])),
      Object.fromEntries(dex.map((p) => [p.i, p])),
      { 298: [[183, 'High Friendship', '', 0]], 183: [[184, 'Lv 18', '', 0]] },
      { 254: ['Sea Incense', 'seaincense'] },
      new Set(),
      { noItems },
    ).breeding;
  const result = pairs(false, false);
  expect(result.map((row) => row.target.d)).toEqual([298, 183]);
  expect(result[0]?.partner?.location).toBe('PC 40 · #30');
  expect(result[0]?.itemLocation).toBe(result[0]?.parent.location);
  expect(result[1]?.removeItem).toBe(true);
  expect(pairs(false, true).map((row) => row.target.d)).toEqual([183]);
  expect(pairs(true, false)[0]?.partner).toBeUndefined();
});
