import { mainDigest, slotDigest } from './bank-digest';
import { campaignSlots, matchesCampaign } from './vol3-binding';
import { Data, Effect } from 'effect';
import type { BoxEntry } from '../box-utils';
import { NATURE_LIST } from '../stat-math';
import { romSpeciesToNationalDex } from '../species-ids';
import type { ExtNationalDexTable } from '../species-ids';
import { evaluateUnovaRematch, readCustomBoxNames, readHallOfFameCount, readShadowSnapshot } from '../save-flags';
import type { RematchStatus, ShadowSnapshot } from '../save-flags';
import type { Difficulty, Starter } from '../types';

import { RAW_SAVE_SIZE, VOL3_SAVE_SIZE, DESMUME_FOOTER_SIZE, DESMUME_FOOTER_MAGIC } from './save-format';
export { RAW_SAVE_SIZE, VOL3_SAVE_SIZE, DESMUME_FOOTER_SIZE, DESMUME_FOOTER_MAGIC } from './save-format';
export interface Vol3SaveSummary {
  readonly version: number;
  readonly generation: number;
  readonly era: 'bw1' | 'bw2';
  readonly bw1Started: boolean;
  readonly bw1Completed: boolean;
  readonly campaignStage?: number;
  readonly ideologyChoice?: number;
  readonly irisCleared?: boolean;
  readonly bw1BadgeMask: number;
  readonly bw1Starter?: Starter | null;
  readonly bw1MegaRingClaimed: boolean;
  readonly bw1LibertyPassClaimed: boolean;
  readonly bw1E4Cleared: boolean;
  readonly bw1MegaStoneCount: number;
  readonly bw1MegaStones?: ReadonlyArray<number>;
  readonly bw1PlayerName: string;
  readonly memoryLinkActive: boolean;
  readonly vaultUnlocked: boolean;
  readonly vaultMonCount: number;
  readonly vaultClaimedCount: number;
  readonly act2FractureVaultActive?: boolean;
  readonly dexSnapshotFlags?: number;
  readonly caughtStaticsLo?: number;
  readonly caughtStaticsHi?: number;
}

export const NAT_NAMES: ReadonlyArray<string> = NATURE_LIST;

export const TYPE_NAMES = [
  'Normal',
  'Fighting',
  'Flying',
  'Poison',
  'Ground',
  'Rock',
  'Bug',
  'Ghost',
  'Steel',
  'Fire',
  'Water',
  'Grass',
  'Electric',
  'Psychic',
  'Ice',
  'Dragon',
  'Dark',
  'Fairy',
] as const;

export const GEN5_CHAR_MAP: Readonly<Record<number, string>> = {
  0x24_6c: '…',
  0x24_6d: '♂',
  0x24_6e: '♀',
  0x24_86: 'PK',
  0x24_87: 'MN',
};

export class SaveParseError extends Data.TaggedError('SaveParseError')<{
  readonly reason: 'size' | 'dex-block';
  readonly message: string;
}> {}

export interface ParsedMon {
  species: number;
  form: number;
  level: number;
  exp?: number;
  shiny: boolean;
  egg: boolean;
  heldItem: number;
  ability: number | null;
  hiddenAbility?: boolean;
  companionSteps?: number;
  markings?: number;
  fateful?: boolean;
  nature: number;
  gender?: number | string | null;
  friendship?: number;
  pokerus?: number;
  otGender?: number;
  metLevel?: number;
  metDate?: [number, number, number] | null;
  ivs: Array<number>;
  evs: Array<number>;
  moves: Array<number>;
  pp?: Array<number>;
  ppUps?: Array<number>;
  hp: number;
  maxHp: number;
  nickname: string;
  otName?: string;
  metLocation?: number;
  ball?: number;
  pid?: string;
  slot: number;
  status?: number;
  _box?: number;
  _bname?: string;
}

export interface StoredBox extends BoxEntry {
  name: string;
  mons: Array<ParsedMon>;
}

import type { LiveBattleMon, LiveBattleState } from './battle-wire';
export type { LiveBattleMon, LiveBattleState };
export type LiveBattleOpponent = Partial<LiveBattleMon> & { species: number };

export interface TowerProgress {
  black: number;
  white: number;
  run: { floor: number; room: number; flags: Array<number> } | null;
}

/** What a save, a live console and the stored profile all describe. */
export interface SaveProgress {
  tower?: TowerProgress | null;
  trainer: string | null;
  tid: number | null;
  sid: number | null;
  gender: number;
  playSeconds: number;
  money: number | null;
  difficulty: Difficulty | null;
  starter: Starter | null;
  zoneId: number | null;
  season: number | null;
  unovaBadgeMask: number;
  johtoBadgeMask: number;
  firstLeague: boolean;
  johtoLeague: boolean;
  hallCount?: number | null;
  rematchStatus?: RematchStatus | null;
  schoolComplete?: boolean;
  memoryLink?: boolean;
  vol3?: Vol3SaveSummary | null;
  caughtIds: Array<number>;
  seenIds: Array<number>;
  shinySpeciesIds: Array<number>;
  ownedForms: Array<string>;
  ownedItemIds: Array<number>;
  bagItems?: Array<number>;
  trainerWins: Array<number>;
  activeFlags: Array<number>;
  workVars: Record<number, number>;
  grottoVisitedMask: number;
  completedTradeIds: Array<number>;
  party: Array<ParsedMon>;
}

export interface ParsedSave extends SaveProgress {
  source: 'save' | 'livesync';
  shadowSnapshot?: ShadowSnapshot | null;
  shadowIdentity?: string | null;
  shadowPpUp?: boolean;
  sequence?: number | null;
  visitedZones?: Array<number>;
  boxes?: Record<number, StoredBox>;
  boxesTotal?: number;
  battle?: LiveBattleState | null;
}

export interface SaveParseOptions {
  readonly extNationalDex?: ExtNationalDexTable | undefined;
  readonly megaStones?:
    | Readonly<Record<string, readonly [number, number] | readonly [number, number, number, string]>>
    | undefined;
  readonly saveSizeError?: string | undefined;
  readonly dexBlockError?: string | undefined;
}

export const PK5_PERMS: ReadonlyArray<ReadonlyArray<number>> = (() => {
  const out: Array<Array<number>> = [];
  const genPerm = (pre: Array<number>, rest: Array<number>): void => {
    if (rest.length === 0) {
      out.push(pre);
      return;
    }
    for (let i = 0; i < rest.length; i++) {
      const item = rest[i];
      if (item !== undefined) {
        genPerm(
          [...pre, item],
          rest.filter((_, j) => j !== i),
        );
      }
    }
  };
  genPerm([], [0, 1, 2, 3]);
  return out;
})();

export function crc16(a: Uint8Array, start: number, size: number): number {
  let c = 0xff_ff;
  for (let i = start; i < start + size; i++) {
    c ^= (a[i] ?? 0) << 8;
    for (let j = 0; j < 8; j++) {
      c = ((c << 1) ^ (c & 0x80_00 ? 0x10_21 : 0)) & 0xff_ff;
    }
  }
  return c;
}

export function readAscii(a: Uint8Array, o: number, n: number): string {
  let s = '';
  for (let i = 0; i < n; i++) {
    s += String.fromCharCode(a[o + i] ?? 0);
  }
  return s;
}

export function readU16Str(dv: DataView, o: number, maxChars: number): string {
  let s = '';
  for (let i = 0; i < maxChars; i++) {
    const c = dv.getUint16(o + i * 2, true);
    if (!c || c === 0xff_ff) {
      break;
    }
    s += GEN5_CHAR_MAP[c] ?? String.fromCharCode(c);
  }
  return s;
}

export function trainerIdFromFlag(fid: number): number {
  if (fid === 0x35_0d) {
    return 1259;
  }
  if (fid >= 1521 && fid <= 2336) {
    return fid - 1520;
  }
  if (fid >= 0x32_00 && fid <= 0x32_b6) {
    return fid - 0x2e_cf;
  }
  if (fid >= 0x44_00 && fid <= 0x45_ff) {
    return fid - 0x40_18;
  }
  // Vol. III isolated Act I (BW1) trainer defeat flags: 0x6000 + 0x05F0 + rawBw1Tid -> 1344 + rawBw1Tid.
  if (fid >= 0x65_f0 && fid < 0x65_f0 + 616) {
    return 1344 + (fid - 0x65_f0);
  }
  return 0;
}

export function stripDesmumeFooter(buf: ArrayBuffer | Uint8Array): Uint8Array | null {
  const bytes = ArrayBuffer.isView(buf)
    ? new Uint8Array(buf.buffer, buf.byteOffset, buf.byteLength)
    : new Uint8Array(buf);
  if (bytes.length === RAW_SAVE_SIZE || bytes.length === VOL3_SAVE_SIZE) {
    return bytes;
  }
  if (
    bytes.length === RAW_SAVE_SIZE + DESMUME_FOOTER_SIZE &&
    readAscii(bytes, bytes.length - DESMUME_FOOTER_MAGIC.length, DESMUME_FOOTER_MAGIC.length) === DESMUME_FOOTER_MAGIC
  ) {
    return bytes.subarray(0, RAW_SAVE_SIZE);
  }
  return null;
}

function parseVol3Slot(
  a: Uint8Array,
  v: DataView,
  slot: number,
): { readonly summary: Vol3SaveSummary; readonly offset: number } | null {
  if (a.length < VOL3_SAVE_SIZE) {
    return null;
  }
  let bestOff = -1;
  let bestGen = -1n;
  for (const off of campaignSlots) {
    if (!matchesCampaign(a, off, slot)) {
      continue;
    }
    const gen = BigInt(v.getUint32(off + 8, true)) | (BigInt(v.getUint32(off + 12, true)) << 32n);
    if (gen > bestGen) {
      bestGen = gen;
      bestOff = off;
    }
  }
  if (bestOff < 0) {
    return null;
  }
  const version = v.getUint16(bestOff + 4, true);
  const headerFlags = v.getUint16(bestOff + 6, true);
  const activeEra = a[bestOff + 16] ?? 0;
  const bw1Started = Boolean(a[bestOff + 17]);
  const bw1Completed = Boolean(a[bestOff + 18]);
  const bw1BadgeMask = a[bestOff + 20] ?? 0;
  const rawBw1Starter = a[bestOff + 21] ?? 255;
  const bw1Starter: Starter | null =
    bw1Started && rawBw1Starter === 0
      ? 'snivy'
      : bw1Started && rawBw1Starter === 1
        ? 'tepig'
        : bw1Started && rawBw1Starter === 2
          ? 'oshawott'
          : null;
  const bw1MegaRingClaimed = Boolean(a[bestOff + 23]);
  const bw1PlayerName = readU16Str(v, bestOff + 24, 16);
  const memoryLinkFlags = v.getUint32(bestOff + 56, true);
  const campaignStage = a[bestOff + 60] ?? 0;
  const ideologyChoice = a[bestOff + 61] ?? 0;
  const act2FractureVaultActive = Boolean(a[bestOff + 62]);
  const dexSnapshotFlags = a[bestOff + 63] ?? 0;
  const caughtStaticsLo = v.getUint32(bestOff + 64, true);
  const caughtStaticsHi = v.getUint32(bestOff + 68, true);
  const bw1MegaStoneCount = Math.min(16, a[bestOff + 72] ?? 0);
  const vaultUnlocked = Boolean(a[bestOff + 73]);
  const vaultMonCount = v.getUint16(bestOff + 74, true);
  const bw1MegaStones: Array<number> = [];
  for (let i = 0; i < bw1MegaStoneCount; i++) {
    const iid = v.getUint16(bestOff + 88 + i * 2, true);
    if (iid > 0) {
      bw1MegaStones.push(iid);
    }
  }
  const vaultClaimedCount = v.getUint16(bestOff + 1530, true);

  return {
    offset: bestOff,
    summary: {
      version,
      generation: Number(bestGen),
      era: activeEra === 1 ? 'bw1' : 'bw2',
      bw1Started,
      bw1Completed,
      campaignStage,
      ideologyChoice,
      irisCleared: Boolean(headerFlags & 128),
      bw1BadgeMask,
      bw1Starter,
      bw1MegaRingClaimed,
      bw1LibertyPassClaimed: Boolean(headerFlags & (1 << 1)),
      bw1E4Cleared: Boolean(headerFlags & (1 << 0)),
      bw1MegaStoneCount,
      bw1MegaStones,
      bw1PlayerName,
      memoryLinkActive: activeEra === 0 && bw1Completed && memoryLinkFlags !== 0,
      vaultUnlocked,
      vaultMonCount,
      vaultClaimedCount,
      act2FractureVaultActive,
      dexSnapshotFlags,
      caughtStaticsLo,
      caughtStaticsHi,
    },
  };
}

export function parseVol3Metadata(a: Uint8Array, v: DataView, slot: number): Vol3SaveSummary | null {
  return parseVol3Slot(a, v, slot)?.summary ?? null;
}

export function decodePk5(
  v: DataView,
  o: number,
  isParty: boolean,
  extNationalDex?: ExtNationalDexTable,
): ParsedMon | null {
  const minSize = isParty ? 220 : 136;
  if (o < 0 || o + minSize > v.byteLength) {
    return null;
  }
  const pid = v.getUint32(o, true);
  const checksum = v.getUint16(o + 6, true);
  if (!pid && !checksum) {
    return null;
  }
  if (v.getUint16(o + 4, true) !== 0) {
    return null;
  }
  let seed = checksum;
  let sum = 0;
  const raw = new Uint8Array(128);
  const r = new DataView(raw.buffer);
  for (let i = 0; i < 128; i += 2) {
    seed = (Math.imul(seed, 0x41_c6_4e_6d) + 0x60_73) >>> 0;
    const w = v.getUint16(o + 8 + i, true) ^ (seed >>> 16);
    sum = (sum + w) & 0xff_ff;
    r.setUint16(i, w, true);
  }
  if (sum !== checksum) {
    return null;
  }
  const order = PK5_PERMS[((pid >>> 13) & 31) % 24];
  if (!order) {
    return null;
  }
  const plain = new Uint8Array(128);
  for (let i = 0; i < 4; i++) {
    const dst = order[i];
    if (dst !== undefined) {
      plain.set(raw.subarray(i * 32, i * 32 + 32), dst * 32);
    }
  }
  const d = new DataView(plain.buffer);
  const species = romSpeciesToNationalDex(d.getUint16(0, true), extNationalDex);
  if (!species) {
    return null;
  }
  const ivWord = d.getUint32(0x30, true);
  const egg = Boolean(ivWord & 0x40_00_00_00);
  const shinyXor = d.getUint16(4, true) ^ d.getUint16(6, true) ^ (pid >>> 16) ^ (pid & 0xff_ff);
  const hasB2A = plain[0x3c] === 0x42 && plain[0x3d] === 0x32 && plain[0x3e] === 0x41;
  const ability = hasB2A ? ((plain[0x3f] ?? 0) << 8) | (plain[0x0d] ?? 0) : (plain[0x0d] ?? 0);
  const form = (plain[0x38] ?? 0) >>> 3;
  const nature = plain[0x39] ?? 0;
  const exp = d.getUint32(0x08, true);
  const evs = [
    plain[0x10] ?? 0,
    plain[0x11] ?? 0,
    plain[0x12] ?? 0,
    plain[0x14] ?? 0,
    plain[0x15] ?? 0,
    plain[0x13] ?? 0,
  ];
  const ivs = [
    ivWord & 31,
    (ivWord >>> 5) & 31,
    (ivWord >>> 10) & 31,
    (ivWord >>> 20) & 31,
    (ivWord >>> 25) & 31,
    (ivWord >>> 15) & 31,
  ];
  const moves = [
    d.getUint16(0x20, true),
    d.getUint16(0x22, true),
    d.getUint16(0x24, true),
    d.getUint16(0x26, true),
  ].filter(Boolean);
  const pp = [plain[0x28] ?? 0, plain[0x29] ?? 0, plain[0x2a] ?? 0, plain[0x2b] ?? 0].slice(0, moves.length);
  const ppUps = [plain[0x2c] ?? 0, plain[0x2d] ?? 0, plain[0x2e] ?? 0, plain[0x2f] ?? 0].slice(0, moves.length);
  const hiddenAbility = Boolean((plain[0x3a] ?? 0) & 1);
  const gByte = plain[0x38] ?? 0;
  const gender = gByte & 4 ? null : gByte & 2 ? 1 : 0;
  const friendship = plain[0x0c] ?? 0;
  const pokerus = plain[0x7a] ?? 0;
  const otGender = (plain[0x7c] ?? 0) >>> 7;
  const metLevel = (plain[0x7c] ?? 0) & 0x7f;
  const metDate: [number, number, number] | null = plain[0x73]
    ? [2000 + plain[0x73], plain[0x74] ?? 0, plain[0x75] ?? 0]
    : null;
  const isNick = Boolean(ivWord >>> 31);
  const nickname = isNick ? readU16Str(d, 0x40, 11) : '';
  const otName = readU16Str(d, 0x60, 8);
  const heldItem = d.getUint16(2, true);
  const metLocation = d.getUint16(0x78, true);
  const ball = plain[0x7b] ?? 0;
  let hp = 0;
  let level: number;
  let maxHp = 0;
  if (isParty) {
    let bseed = pid;
    const braw = new Uint8Array(84);
    const br = new DataView(braw.buffer);
    for (let i = 0; i < 84; i += 2) {
      bseed = (Math.imul(bseed, 0x41_c6_4e_6d) + 0x60_73) >>> 0;
      br.setUint16(i, v.getUint16(o + 136 + i, true) ^ (bseed >>> 16), true);
    }
    level = braw[4] ?? 1;
    hp = br.getUint16(6, true);
    maxHp = br.getUint16(8, true);
  } else {
    level = Math.max(1, Math.min(100, Math.round(Math.cbrt(Math.max(1, exp)))));
  }
  return {
    species,
    form,
    level,
    exp,
    companionSteps: d.getUint16(0x18, true),
    markings: (plain[0x0e] ?? 0) & 63,
    fateful: Boolean((plain[0x38] ?? 0) & 1),
    shiny: shinyXor < 8,
    egg,
    heldItem,
    ability,
    hiddenAbility,
    nature,
    gender,
    friendship,
    pokerus,
    otGender,
    metLevel,
    metDate,
    ivs,
    evs,
    moves,
    pp,
    ppUps,
    hp,
    maxHp,
    nickname,
    otName,
    metLocation,
    ball,
    pid: pid.toString(16).padStart(8, '0'),
    slot: 0,
  };
}

interface DexSlot {
  offset: number;
  length: number;
  seq: number;
  caught: Array<number>;
  seen: Array<number>;
  shinyDex: Array<number>;
}

export function parseBb2Save(buf: ArrayBuffer | Uint8Array, options: SaveParseOptions = {}): ParsedSave {
  const a = stripDesmumeFooter(buf);
  if (!a) {
    throw new SaveParseError({
      reason: 'size',
      message:
        options.saveSizeError ??
        'Expected a 1 MiB (Vol. 2) or 2 MiB (Vol. 3) Boundless save file (.sav / .dsv / .srm).',
    });
  }
  const extNationalDex = options.extNationalDex;
  const v = new DataView(a.buffer, a.byteOffset, a.byteLength);
  const u16 = (o: number): number => v.getUint16(o, true);
  const u32 = (o: number): number => v.getUint32(o, true);

  // Find latest valid B2DEXEXT slot (0x80000 or 0xA0000)
  const slots: Array<DexSlot> = [];
  for (const o of [0x8_00_00, 0xa_00_00]) {
    if (readAscii(a, o, 8) !== 'B2DEXEXT' || u16(o + 8) !== 1 || u16(o + 10) !== 0x80 || u32(o + 16) !== 4096) {
      continue;
    }
    const length = u32(o + 12);
    if (length < 5 * 512 || length > 0x2_00_00 - 0x80) {
      continue;
    }
    if (a.length === VOL3_SAVE_SIZE) {
      const matchesBank = [0, 0xc_50_00].some(
        (base) => u32(base + 0x3_62_b4) === u32(o + 20) && mainDigest(a, base).every((b, i) => a[o + 52 + i] === b),
      );
      if (
        !matchesBank ||
        readAscii(a, o + 0x1_ff_f0, 16) !== 'B2DEX-COMMIT-v1!' ||
        !slotDigest(a.subarray(o), length).every((b, i) => a[o + 84 + i] === b)
      ) {
        continue;
      }
    }
    const caught: Array<number> = [];
    const seen: Array<number> = [];
    const shinyDex: Array<number> = [];
    for (let romSpecies = 1; romSpecies <= 1085; romSpecies++) {
      const nationalDex = romSpeciesToNationalDex(romSpecies, extNationalDex);
      if (!nationalDex) {
        continue;
      }
      const off = o + 0x80 + (romSpecies >>> 3);
      const mask = 1 << (romSpecies & 7);
      const c = Boolean((a[off] ?? 0) & mask);
      const sm = Boolean((a[off + 0x2_00] ?? 0) & mask);
      const sf = Boolean((a[off + 0x4_00] ?? 0) & mask);
      const ssm = Boolean((a[off + 0x6_00] ?? 0) & mask);
      const ssf = Boolean((a[off + 0x8_00] ?? 0) & mask);
      if (c) {
        caught.push(nationalDex);
      }
      if (c || sm || sf || ssm || ssf) {
        seen.push(nationalDex);
      }
      if (ssm || ssf) {
        shinyDex.push(nationalDex);
      }
    }
    slots.push({ offset: o, length, seq: u32(o + 20), caught, seen, shinyDex });
  }
  if (slots.length === 0) {
    throw new SaveParseError({
      reason: 'dex-block',
      message: options.dexBlockError ?? 'No valid B2DEXEXT extended save block found.',
    });
  }
  slots.sort(
    (x, y) =>
      (y.seq - x.seq) | 0 ||
      (a.length === VOL3_SAVE_SIZE
        ? Number(v.getBigUint64(y.offset + 28, true) - v.getBigUint64(x.offset + 28, true))
        : 0),
  );
  const slot = slots[0];
  if (!slot) {
    throw new SaveParseError({
      reason: 'dex-block',
      message: options.dexBlockError ?? 'No valid B2DEXEXT extended save block found.',
    });
  }

  // Pick latest valid standard save bank (main 0, vanilla backup 0x26000, or Boundless 1 MiB backup 0xC5000)
  const latestBank = (blkOff: number, blkSz: number): number => {
    const ok = [0, 0x2_60_00, 0xc_50_00].filter(
      (b) => b + blkOff + blkSz + 4 <= a.length && crc16(a, b + blkOff, blkSz) === u16(b + blkOff + blkSz + 2),
    );
    const first = ok[0];
    if (first === undefined) {
      return -1;
    }
    let best = first;
    for (const b of ok.slice(1)) {
      if (((u16(b + blkOff + blkSz) - u16(best + blkOff + blkSz)) << 16) >> 16 > 0) {
        best = b;
      }
    }
    return best;
  };

  let tower: TowerProgress | null = null;
  const keyBank = latestBank(0x2_58_00, 0x60);
  if (keyBank >= 0) {
    const key = keyBank + 0x2_58_00;
    const black = a[key + 32] ?? 255;
    const white = a[key + 31] ?? 255;
    const floor = a[key + 29] ?? 255;
    if (black <= 10 && white <= 10) {
      tower = {
        black,
        white,
        run:
          a[key + 28] === 1 && floor < 19
            ? {
                floor,
                room: a[key + 30] ?? 0,
                flags: Array.from({ length: 5 }, (_, i) => u32(key + 4 + 4 * i)),
              }
            : null,
      };
    }
  }
  const pBank = latestBank(0x1_94_00, 0xb0);
  let gender = 0;
  let money: number | null = null;
  let playSeconds = 0;
  let sid = 0;
  let tid = 0;
  let trainer = 'Trainer';
  let unovaBadgeMask = 0;
  if (pBank >= 0) {
    const po = pBank + 0x1_94_00;
    trainer = readU16Str(v, po + 4, 8) || 'Trainer';
    tid = u16(po + 0x14);
    sid = u16(po + 0x16);
    const rawGender = a[po + 0x21] ?? 0;
    gender = rawGender <= 1 ? rawGender : 0;
    playSeconds = u16(po + 0x24) * 3600 + (a[po + 0x26] ?? 0) * 60 + (a[po + 0x27] ?? 0);
    if (crc16(a, pBank + 0x2_11_00, 0xf0) === u16(pBank + 0x2_11_f2)) {
      money = u32(pBank + 0x2_11_00);
      unovaBadgeMask = a[pBank + 0x2_11_04] ?? 0;
    }
  }

  const posBank = latestBank(0x1_95_00, 0xa8);
  const zoneId = posBank >= 0 ? u16(posBank + 0x1_95_04) : null;

  // EventWork: Unova trainer wins, Hall of Fame, Starter var, standard flags 0..3063 & works 0x4020..0x41AE
  const evBank = latestBank(0x1_ff_00, 0x4_e0);
  let firstLeague = false;
  let grottoVisitedMask = 0;
  let starter: Starter | null = null;
  const trainerWins = new Set<number>();
  const activeFlags = new Set<number>();
  const workVars: Record<number, number> = {};
  const completedTradeIds = new Set<number>();
  if (evBank >= 0) {
    const wkBase = evBank + 0x1_ff_00;
    for (let wi = 0x20; wi <= 0x1_ae; wi++) {
      const wv = u16(wkBase + wi * 2);
      if (wv) {
        workVars[0x40_00 + wi] = wv;
      }
    }
    const flBase = evBank + 0x2_02_5e;
    firstLeague = Boolean((a[flBase + (0x9_60 >>> 3)] ?? 0) & (1 << (0x9_60 & 7)));
    for (let bitIdx = 1; bitIdx < 3064; bitIdx++) {
      if ((a[flBase + (bitIdx >>> 3)] ?? 0) & (1 << (bitIdx & 7))) {
        activeFlags.add(bitIdx);
        const trId = trainerIdFromFlag(bitIdx);
        if (trId) {
          trainerWins.add(trId);
        }
        if (bitIdx >= 2640 && bitIdx <= 2659) {
          grottoVisitedMask |= 1 << (bitIdx - 2640);
        }
      }
    }
    const stVal = u16(wkBase + 2 * (0x40_3d - 0x40_00));
    if (stVal === 0) {
      starter = 'snivy';
    } else if (stVal === 1) {
      starter = 'tepig';
    } else if (stVal === 2) {
      starter = 'oshawott';
    }
  }

  // Extended BB2 TLV blocks inside B2DEXEXT slot (EVNT / TMHM / RGNF / RGNV / HVAR + DexFormEntry)
  let johtoBadgeMask = 0;
  let johtoLeague = false;
  const ownedItems = new Set<number>();
  const shinySet = new Set<number>(slot.shinyDex);
  const formsSet = new Set<string>();
  const sStart = slot.offset + 0x80;
  const sEnd = sStart + slot.length;
  if (sStart + 0x44_e0 <= sEnd) {
    const fCnt = Math.min(512, u32(sStart + 0x44_dc));
    for (let fi = 0; fi < fCnt && sStart + 0x44_e0 + (fi + 1) * 20 <= sEnd; fi++) {
      const fo = sStart + 0x44_e0 + fi * 20;
      const nationalDex = romSpeciesToNationalDex(u16(fo), extNationalDex);
      const seenNm = u32(fo + 4);
      const seenSh = u32(fo + 8);
      const mask = seenNm | seenSh;
      if (nationalDex && mask) {
        for (let b = 0; b < 32; b++) {
          if (mask & (1 << b)) {
            formsSet.add(`${nationalDex}-${b}`);
          }
        }
        if (seenSh) {
          shinySet.add(nationalDex);
        }
      }
    }
  }
  const matchTag = (o: number, tag: string, sz: number): boolean =>
    o >= sStart && o + 8 + sz <= sEnd && readAscii(a, o, 4) === tag && (u16(o + 6) === sz || u32(o + 4) === sz);
  let foundEvnt = false;
  let foundHvar = false;
  let foundRgnf = false;
  let foundRgnv = false;
  let foundTmhm = false;
  for (let p = sStart + 0x44_e0; p + 8 <= sEnd; p++) {
    const ch0 = a[p];
    if (!foundEvnt && ch0 === 0x45 && matchTag(p, 'EVNT', 0x1_80)) {
      foundEvnt = true;
      const ev = p + 8;
      for (let bit = 0; bit < 128 * 8; bit++) {
        if ((a[ev + (bit >>> 3)] ?? 0) & (1 << (bit & 7))) {
          const fid = 0x30_00 + bit;
          activeFlags.add(fid);
          const trId = trainerIdFromFlag(fid);
          if (trId) {
            trainerWins.add(trId);
          }
        }
      }
      for (let wi = 0; wi < 128; wi++) {
        const wv = u16(ev + 0x80 + wi * 2);
        if (wv) {
          workVars[0x50_00 + wi] = wv;
        }
      }
    } else if (!foundTmhm && ch0 === 0x54 && matchTag(p, 'TMHM', 0x40)) {
      foundTmhm = true;
      for (let id = 1024; id <= 1178; id++) {
        const bIdx = id - 1024;
        if ((a[p + 8 + (bIdx >>> 3)] ?? 0) & (1 << (bIdx & 7))) {
          ownedItems.add(id);
        }
      }
    } else if (!foundRgnf && ch0 === 0x52 && matchTag(p, 'RGNF', 0x1_80)) {
      foundRgnf = true;
      for (let bit = 0; bit < 0x1_80 * 8; bit++) {
        if ((a[p + 8 + (bit >>> 3)] ?? 0) & (1 << (bit & 7))) {
          const fid = 0x34_00 + bit;
          activeFlags.add(fid);
          const trainer = trainerIdFromFlag(fid);
          if (trainer) {
            trainerWins.add(trainer);
          }
        }
      }
      for (let i = 0; i < 8; i++) {
        const bit = 0x3f_62 + i - 0x34_00;
        if ((a[p + 8 + (bit >>> 3)] ?? 0) & (1 << (bit & 7))) {
          johtoBadgeMask |= 1 << i;
        }
      }
      const jlBit = 0x35_2b - 0x34_00;
      johtoLeague = Boolean((a[p + 8 + (jlBit >>> 3)] ?? 0) & (1 << (jlBit & 7)));
    } else if (!foundRgnv && ch0 === 0x52 && matchTag(p, 'RGNV', 0x2_40)) {
      foundRgnv = true;
      const rv = p + 8;
      for (let wi = 0; wi < 256; wi++) {
        const wv = u16(rv + wi * 2);
        if (wv) {
          workVars[0x51_00 + wi] = wv;
        }
      }
      for (let bit = 0; bit < 64 * 8; bit++) {
        if ((a[rv + 0x2_00 + (bit >>> 3)] ?? 0) & (1 << (bit & 7))) {
          const fid = 0x44_00 + bit;
          activeFlags.add(fid);
          const trId = trainerIdFromFlag(fid);
          if (trId) {
            trainerWins.add(trId);
          }
        }
      }
    } else if (!foundHvar && ch0 === 0x48 && matchTag(p, 'HVAR', 0x80)) {
      foundHvar = true;
      const hv = p + 8;
      for (let wi = 0; wi < 64; wi++) {
        const wv = u16(hv + wi * 2);
        if (wv) {
          workVars[0x50_80 + wi] = wv;
        }
      }
    }
    if (foundEvnt && foundTmhm && foundRgnf && foundRgnv && foundHvar) {
      break;
    }
  }

  // MISC (Block 66: HollowRivalSave Xtransceiver + HiddenHollow)
  const miscBank = latestBank(0x2_3b_00, 0xfc);
  if (miscBank >= 0) {
    const mo = miscBank + 0x2_3b_00;
    const xHasSpecies = Boolean((a[mo + 0xc5] ?? 0) & 2);
    const xCounter = workVars[0x41_89] || 0;
    const xBase = gender === 1 ? 12 : 0;
    const xDoneCnt = xCounter === 0 && xHasSpecies ? 12 : Math.min(12, xCounter);
    for (let xi = 0; xi < xDoneCnt; xi++) {
      completedTradeIds.add(xBase + xi);
    }
    const activeHollow = a[mo + 0xf4] ?? 255;
    if (zoneId === 600 && activeHollow < 20) {
      grottoVisitedMask |= 1 << activeHollow;
    }
  }

  // TRADED_POKEMON (Block 65: 4x 0x20B slots, +0x1A bit 0 = traded)
  const trdBank = latestBank(0x2_3a_00, 0x80);
  if (trdBank >= 0) {
    const to = trdBank + 0x2_3a_00;
    const slotMap: ReadonlyArray<ReadonlyArray<number>> = [[24, 25], [24, 25], [29], [30]];
    for (let si = 0; si < 4; si++) {
      if ((a[to + si * 0x20 + 0x1a] ?? 0) & 1) {
        slotMap[si]?.forEach((ti) => completedTradeIds.add(ti));
      }
    }
  }

  // Bag items (Gen 5 B2W2 inventory block 0x18400, size 0x9ec, CRC at +0x9ee)
  const bagItems = new Set<number>();
  const bagBank = latestBank(0x1_84_00, 0x9_ec);
  if (bagBank >= 0) {
    const bo = bagBank + 0x1_84_00;
    for (let off = 0; off < 0x9_ec; off += 4) {
      const iid = u16(bo + off);
      const qty = u16(bo + off + 2);
      if (iid > 0 && iid < 1536 && qty > 0 && qty <= 999) {
        bagItems.add(iid);
        ownedItems.add(iid);
      }
    }
  }

  // Party (6 mons) + 40 PC Boxes (24 standard + 16 extended B2DEXNAV)
  const party: Array<ParsedMon> = [];
  const boxes: Record<number, StoredBox> = {};
  const recordMon = (m: ParsedMon | null): void => {
    if (!m || m.egg) {
      return;
    }
    if (m.heldItem > 0) {
      ownedItems.add(m.heldItem);
    }
    if (m.shiny) {
      shinySet.add(m.species);
    }
    if (m.form > 0) {
      formsSet.add(`${m.species}-${m.form}`);
    }
  };
  const ptBank = latestBank(0x1_8e_00, 0x5_34);
  if (ptBank >= 0) {
    const pCnt = Math.min(6, a[ptBank + 0x1_8e_04] ?? 0);
    for (let i = 0; i < pCnt; i++) {
      const m = decodePk5(v, ptBank + 0x1_8e_08 + i * 220, true, extNationalDex);
      if (m) {
        m.slot = i;
        party.push(m);
        recordMon(m);
      }
    }
  }
  const readBoxAt = (boxOff: number, bIdx: number): void => {
    if (crc16(a, boxOff, 0xf_f0) !== u16(boxOff + 0xf_f2)) {
      return;
    }
    const mons: Array<ParsedMon> = [];
    for (let s = 0; s < 30; s++) {
      const m = decodePk5(v, boxOff + s * 136, false, extNationalDex);
      if (m) {
        m.slot = s;
        mons.push(m);
        recordMon(m);
      }
    }
    boxes[bIdx] = { name: `Box ${bIdx + 1}`, mons };
  };
  if (pBank >= 0) {
    for (let i = 0; i < 24; i++) {
      readBoxAt(pBank + 0x4_00 + i * 0x10_00, i);
    }
  }
  if (readAscii(a, 0xc_00_00, 8) === 'B2DEXNAV' && u16(0xc_00_08) === 2) {
    for (let i = 0; i < 16; i++) {
      readBoxAt(0xe_af_00 + i * 0x10_00, 24 + i);
    }
  }

  const megaStones = options.megaStones ?? {};
  for (const iid of ownedItems) {
    const ms = megaStones[String(iid)];
    if (ms) {
      formsSet.add(`${ms[0]}-${ms[1]}`);
    }
  }

  const customBoxNames = readCustomBoxNames(a, slot.seq);
  if (customBoxNames) {
    for (let bi = 0; bi < 40; bi++) {
      const box = boxes[bi];
      const customName = customBoxNames[bi];
      if (box && customName) {
        box.name = customName;
      }
    }
  }

  const hallCount = readHallOfFameCount(a);
  const rematchStatus = evaluateUnovaRematch({
    firstLeague,
    johtoLeague,
    hasRegionalBlock: foundRgnf,
    hallCount,
    zoneId,
    activeFlags,
  });
  const shadowSnapshot = readShadowSnapshot(a);
  const shadowIdentity = trainer ? JSON.stringify([trainer, tid, sid, gender]) : null;
  const shadowPpUp = activeFlags.has(0x05_2b);
  const schoolComplete = activeFlags.has(0x30_90);

  const vol3Slot = parseVol3Slot(a, v, slot.offset);
  const vol3 = vol3Slot?.summary ?? null;
  if (a.length === VOL3_SAVE_SIZE && !vol3) {
    throw new SaveParseError({
      reason: 'dex-block',
      message: options.dexBlockError ?? 'No matching campaign metadata.',
    });
  }
  if (vol3Slot && vol3) {
    const vOff = vol3Slot.offset;
    // Isolated Act I (BW1) flags (384B at +120 -> 0x6000..0x6BFF) & works (512*u16 at +504 -> 0x6000..0x61FF)
    for (let bit = 0; bit < 3072; bit++) {
      if ((a[vOff + 120 + (bit >>> 3)] ?? 0) & (1 << (bit & 7))) {
        const fid = 0x60_00 + bit;
        activeFlags.add(fid);
        const trId = trainerIdFromFlag(fid);
        if (trId) {
          trainerWins.add(trId);
        }
      }
    }
    for (let wi = 0; wi < 512; wi++) {
      const wv = u16(vOff + 504 + wi * 2);
      if (wv) {
        workVars[0x60_00 + wi] = wv;
      }
    }
    if (vol3.campaignStage !== undefined && vol3.campaignStage > 0) {
      workVars[0x51_f0] = vol3.campaignStage;
    }
    if (vol3.ideologyChoice !== undefined && vol3.ideologyChoice > 0) {
      workVars[0x51_f1] = vol3.ideologyChoice;
    }
    for (const iid of vol3.bw1MegaStones ?? []) {
      ownedItems.add(iid);
      const ms = megaStones[String(iid)];
      if (ms) {
        formsSet.add(`${ms[0]}-${ms[1]}`);
      }
    }
    // Act I vaulted Bag snapshot (V3BG at 0x132000, header 64B + raw BagSave payload)
    if (a.length >= 0x13_30_00 && readAscii(a, 0x13_20_00, 4) === 'V3BG') {
      const bagSz = Math.min(0x9_ec, u32(0x13_20_08));
      const bo = 0x13_20_40;
      for (let off = 0; off + 4 <= bagSz; off += 4) {
        const iid = u16(bo + off);
        const qty = u16(bo + off + 2);
        if (iid > 0 && iid < 1536 && qty > 0 && qty <= 999) {
          ownedItems.add(iid);
          const ms = megaStones[String(iid)];
          if (ms) {
            formsSet.add(`${ms[0]}-${ms[1]}`);
          }
        }
      }
    }
  }
  const effectiveUnovaBadgeMask = vol3 && vol3.era === 'bw1' ? vol3.bw1BadgeMask : unovaBadgeMask;

  const parsed: ParsedSave = {
    source: 'save',
    tower,
    trainer,
    tid,
    sid,
    gender,
    playSeconds,
    money,
    difficulty: null,
    starter: vol3?.era === 'bw1' ? null : starter,
    vol3,
    zoneId,
    season: null,
    unovaBadgeMask: effectiveUnovaBadgeMask,
    johtoBadgeMask,
    firstLeague,
    johtoLeague,
    hallCount,
    rematchStatus,
    shadowSnapshot,
    shadowIdentity,
    shadowPpUp,
    schoolComplete,
    sequence: slot.seq,
    caughtIds: slot.caught,
    seenIds: slot.seen,
    shinySpeciesIds: [...shinySet].sort((x, y) => x - y),
    ownedForms: [...formsSet],
    ownedItemIds: [...ownedItems],
    bagItems: [...bagItems],
    trainerWins: [...trainerWins],
    activeFlags: [...activeFlags],
    workVars,
    grottoVisitedMask,
    completedTradeIds: [...completedTradeIds],
    party,
    boxes,
    boxesTotal: 40,
  };
  if (vol3) {
    parsed.memoryLink = vol3.memoryLinkActive;
  }
  return parsed;
}

export const parseBb2SaveEffect = (
  buf: ArrayBuffer | Uint8Array,
  options: SaveParseOptions = {},
): Effect.Effect<ParsedSave, SaveParseError> =>
  Effect.try({
    try: () => parseBb2Save(buf, options),
    catch: (cause) =>
      cause instanceof SaveParseError
        ? cause
        : new SaveParseError({
            reason: 'dex-block',
            message: cause instanceof Error ? cause.message : String(cause),
          }),
  });
