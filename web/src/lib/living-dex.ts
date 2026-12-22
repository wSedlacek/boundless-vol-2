import { campaignSlots, campaignMarker, matchesCampaign } from './profile/vol3-binding';
import { BB2_BLOCKS, TABLE_OFF, mainDigest, slotDigest } from './profile/bank-digest';
export { BB2_BLOCKS } from './profile/bank-digest';
import { RAW_SAVE_SIZE, VOL3_SAVE_SIZE } from './profile/save-format';
import { t } from './i18n';
import { required } from './required';
/**
 * Boundless Black 2 Living Dex PC Box organizer & exporter.
 * Validates all 90 CRC16 blocks, conserves 136-byte PK5 multiset and DeSmuME footer, and leaves Party untouched.
 */

export const BB2_RAW_SAVE_SIZE = RAW_SAVE_SIZE;
const COPY_BASES = [0x0_00_00, 0xc_50_00] as const;
const COUNTER_OFF = 0x3_62_b4;
const TABLE_CRC_OFF = 0x3_62_c2;
const PK5_BOX_SIZE = 136;
const SLOTS_PER_BOX = 30;
const TOTAL_BOXES = 40;
const TOTAL_SLOTS = TOTAL_BOXES * SLOTS_PER_BOX; // 1200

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

interface LivingDexSlotInfo {
  origBox: number;
  origSlot: number;
  species: number; // National Dex 1..1025
  form: number;
  shiny: boolean;
  isEgg: boolean;
  levelHint: number;
  raw136: Uint8Array;
}

interface LivingDexBoxPreview {
  boxIndex: number;
  name: string;
  rangeLabel: string;
  isExtra: boolean;
  slots: Array<{
    slot: number;
    empty: boolean;
    species?: number;
    form?: number;
    shiny?: boolean;
    isEgg?: boolean;
    overflow?: boolean;
  }>;
}

export interface LivingDexPlan {
  activeBase: number;
  saveCounter: number;
  sourceDigest: Uint8Array;
  hasDsvTrailer: boolean;
  totalMonsAndEggs: number;
  uniqueLivingCount: number;
  livingTargetSlots: number;
  missingLivingCount: number;
  shinyLivingCount: number;
  extrasCount: number;
  movedCount: number;
  overflowCount: number;
  boxNames: Array<string>;
  /** Length 1200 array of LivingDexSlotInfo | null */
  placed: Array<LivingDexSlotInfo | null>;
  overflowMask: Array<boolean>;
  boxes: Array<LivingDexBoxPreview>;
}

interface LivingDexTargetEntry {
  key: string; // `${nationalDex}-${form}`
  nationalDex: number;
  form: number;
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

export function detectActiveBb2Copy(bytes: Uint8Array): { base: number; counter: number; hasDsvTrailer: boolean } {
  if (bytes.length < BB2_RAW_SAVE_SIZE) {
    throw new Error(`Save file too small (${bytes.length} bytes). Expected 1 MiB Boundless Black 2 save.`);
  }

  const hasDsvTrailer = bytes.length > BB2_RAW_SAVE_SIZE && bytes.length < VOL3_SAVE_SIZE;
  const checks = COPY_BASES.flatMap((base) => {
    const check = { base, ...validateBb2Copy(bytes, base) };
    return check.valid ? [check] : [];
  });

  if (checks.length === 0) {
    throw new Error(t('error.saveCrc'));
  }

  checks.sort((a, b) => b.counter - a.counter);

  return { base: required(checks[0]).base, counter: required(checks[0]).counter, hasDsvTrailer };
}

// Block order permutation table for PK5 decryption (exact Gen 5 spec)
const BLOCK_PERM = [
  [0, 1, 2, 3],
  [0, 1, 3, 2],
  [0, 2, 1, 3],
  [0, 2, 3, 1],
  [0, 3, 1, 2],
  [0, 3, 2, 1],
  [1, 0, 2, 3],
  [1, 0, 3, 2],
  [1, 2, 0, 3],
  [1, 2, 3, 0],
  [1, 3, 0, 2],
  [1, 3, 2, 0],
  [2, 0, 1, 3],
  [2, 0, 3, 1],
  [2, 1, 0, 3],
  [2, 1, 3, 0],
  [2, 3, 0, 1],
  [2, 3, 1, 0],
  [3, 0, 1, 2],
  [3, 0, 2, 1],
  [3, 1, 0, 2],
  [3, 1, 2, 0],
  [3, 2, 0, 1],
  [3, 2, 1, 0],
] as const;

// The game also writes empty PK5s as a zero header followed by an encoded zero body.
const encodedEmptyPk5 = (() => {
  const slot = new Uint8Array(PK5_BOX_SIZE);
  const view = new DataView(slot.buffer);
  let seed = 0;
  for (let offset = 8; offset < PK5_BOX_SIZE; offset += 2) {
    seed = (Math.imul(seed, 0x41_c6_4e_6d) + 0x60_73) >>> 0;
    view.setUint16(offset, seed >>> 16, true);
  }
  return slot;
})();

function isEmptySlot(slot: Uint8Array) {
  return slot.every((b) => b === 0) || slot.every((b, i) => b === encodedEmptyPk5[i]);
}

function* boxRecords(bytes: Uint8Array, base: number) {
  for (let box = 0; box < TOTAL_BOXES; box++) {
    const offset = boxDataOffset(base, box);
    for (let slot = 0; slot < SLOTS_PER_BOX; slot++) {
      const start = offset + slot * PK5_BOX_SIZE;
      yield bytes.subarray(start, start + PK5_BOX_SIZE);
    }
  }
}

function decodeBoxPk5Header(
  raw136: Uint8Array,
  toNationalDex: (romSpecies: number) => number,
): { species: number; form: number; shiny: boolean; isEgg: boolean; exp: number } | null {
  const dv = new DataView(raw136.buffer, raw136.byteOffset, PK5_BOX_SIZE);
  const pid = dv.getUint32(0, true);
  const chk = dv.getUint16(6, true);

  if (pid === 0 && chk === 0) {
    return null;
  }

  // Decrypt 128 bytes (64 u16 words) using LCRNG seeded by checksum
  const dec = new Uint8Array(128);
  const ddv = new DataView(dec.buffer);
  let seed = chk >>> 0;
  let sum = 0;

  for (let i = 0; i < 64; i++) {
    seed = (Math.imul(seed, 0x41_c6_4e_6d) + 0x60_73) >>> 0;
    const w = dv.getUint16(8 + i * 2, true) ^ (seed >>> 16);
    ddv.setUint16(i * 2, w, true);
    sum = (sum + w) & 0xff_ff;
  }

  if (sum !== chk) {
    return null;
  }

  const perm = required(BLOCK_PERM[((pid >>> 13) & 31) % 24]);
  const offA = perm.indexOf(0) * 32;
  const offB = perm.indexOf(1) * 32;
  const romSpecies = ddv.getUint16(offA + 0, true);

  if (romSpecies <= 0) {
    return null;
  }

  const otid = ddv.getUint16(offA + 4, true);
  const sid = ddv.getUint16(offA + 6, true);
  const exp = ddv.getUint32(offA + 8, true);
  const shiny = (otid ^ sid ^ (pid & 0xff_ff) ^ (pid >>> 16)) >>> 0 < 8;

  const ivWord = ddv.getUint32(offB + 16, true);
  const isEgg = ((ivWord >>> 30) & 1) === 1;
  const form = (required(dec[offB + 24]) >>> 3) & 0x1f;
  const nationalDex = toNationalDex(romSpecies);

  if (nationalDex <= 0 || nationalDex > 1025) {
    return null;
  }

  return { species: nationalDex, form, shiny, isEgg, exp };
}

/**
 * Build canonical Living Dex slot catalog:
 *   1..1025 National Dex base forms (form 0) + optional permanent regional forms
 *   so total reserved slots fits comfortably inside the 40 PC boxes (1,200 slots).
 */
export function buildLivingDexCatalog(
  permanentRegionalForms: Array<{ nationalDex: number; form: number }> = [],
): Array<LivingDexTargetEntry> {
  const entries: Array<LivingDexTargetEntry> = [];
  // Regional forms are positive, so only they need duplicate tracking.
  const seen = new Set<string>();

  for (let d = 1; d <= 1025; d++) {
    const key = `${d}-0`;
    entries.push({ key, nationalDex: d, form: 0 });
  }

  for (const rf of permanentRegionalForms) {
    if (rf.nationalDex < 1 || rf.nationalDex > 1025 || rf.form <= 0) {
      continue;
    }

    const key = `${rf.nationalDex}-${rf.form}`;

    if (!seen.has(key) && entries.length < TOTAL_SLOTS - 30) {
      seen.add(key);
      entries.push({ key, nationalDex: rf.nationalDex, form: rf.form });
    }
  }

  return entries;
}

function writeBoxNameUtf16(bytes: Uint8Array, offset: number, name: string): void {
  const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const clipped = name.slice(0, 14);

  for (let i = 0; i < 20; i++) {
    const code = i < clipped.length ? clipped.charCodeAt(i) : 0xff_ff;
    dv.setUint16(offset + i * 2, code, true);
  }
}

/**
 * Analyze a 1 MiB BB2 save and compute a deterministic, zero-loss Living Dex sort plan.
 */
export function planLivingDexSort(
  saveBytes: Uint8Array,
  toNationalDex: (romSpecies: number) => number,
  permanentRegionalForms: Array<{ nationalDex: number; form: number }> = [],
): LivingDexPlan {
  const { base, counter, hasDsvTrailer } = detectActiveBb2Copy(saveBytes);
  const catalog = buildLivingDexCatalog(permanentRegionalForms);
  const slotByKey = new Map<string, number>();
  catalog.forEach((e, idx) => slotByKey.set(e.key, idx));

  // 1. Scan all 40 boxes (1,200 slots)
  const allMons: Array<LivingDexSlotInfo> = [];

  for (let bi = 0; bi < TOTAL_BOXES; bi++) {
    const boff = boxDataOffset(base, bi);

    for (let si = 0; si < SLOTS_PER_BOX; si++) {
      const soff = boff + si * PK5_BOX_SIZE;
      const slice = saveBytes.slice(soff, soff + PK5_BOX_SIZE);
      if (isEmptySlot(slice)) {
        continue;
      }

      const dec = decodeBoxPk5Header(slice, toNationalDex);

      if (!dec) {
        // Preserve unrecognized non-empty records as extras rather than ever dropping them
        allMons.push({
          origBox: bi,
          origSlot: si,
          species: 9999,
          form: 0,
          shiny: false,
          isEgg: true,
          levelHint: 0,
          raw136: slice,
        });
        continue;
      }

      allMons.push({
        origBox: bi,
        origSlot: si,
        species: dec.species,
        form: dec.form,
        shiny: dec.shiny,
        isEgg: dec.isEgg,
        levelHint: dec.exp,
        raw136: slice,
      });
    }
  }

  // 2. Partition into Living Dex winners (shinies first, then highest EXP) vs extras (duplicates & eggs)
  const placed: Array<LivingDexSlotInfo | null> = new Array(TOTAL_SLOTS).fill(null);
  const overflowMask: Array<boolean> = new Array(TOTAL_SLOTS).fill(false);
  const candidatesByTarget = new Map<number, Array<LivingDexSlotInfo>>();
  const extras: Array<LivingDexSlotInfo> = [];

  for (const m of allMons) {
    if (m.isEgg || m.species > 1025) {
      extras.push(m);
      continue;
    }

    const exactKey = `${m.species}-${m.form}`;
    const baseKey = `${m.species}-0`;
    const targetSlot = slotByKey.has(exactKey) ? slotByKey.get(exactKey) : slotByKey.get(baseKey);

    if (targetSlot === null || targetSlot === undefined) {
      extras.push(m);
      continue;
    }

    const bucket = candidatesByTarget.get(targetSlot) || [];
    bucket.push(m);
    candidatesByTarget.set(targetSlot, bucket);
  }

  let uniqueLivingCount = 0;
  let shinyLivingCount = 0;

  for (const [slotIdx, bucket] of candidatesByTarget.entries()) {
    // Prioritize: Shiny first -> exact form match -> higher EXP -> original box order
    bucket.sort((a, b) => {
      if (a.shiny !== b.shiny) {
        return a.shiny ? -1 : 1;
      }

      if (b.levelHint !== a.levelHint) {
        return b.levelHint - a.levelHint;
      }

      return a.origBox * 30 + a.origSlot - (b.origBox * 30 + b.origSlot);
    });
    const winner = required(bucket[0]);
    placed[slotIdx] = winner;
    uniqueLivingCount++;

    if (winner.shiny) {
      shinyLivingCount++;
    }

    extras.push(...bucket.slice(1));
  }

  // Sort extras: non-eggs by National Dex (shinies first), then eggs last
  extras.sort((a, b) => {
    if (a.isEgg !== b.isEgg) {
      return a.isEgg ? 1 : -1;
    }

    if (a.species !== b.species) {
      return a.species - b.species;
    }

    if (a.shiny !== b.shiny) {
      return a.shiny ? -1 : 1;
    }

    if (a.form !== b.form) {
      return a.form - b.form;
    }
    for (let i = 0; i < PK5_BOX_SIZE; i++) {
      const delta = required(a.raw136[i]) - required(b.raw136[i]);
      if (delta !== 0) {
        return delta;
      }
    }
    return 0;
  });

  // 3. Place extras into slots after catalog.length first, then overflow backwards into empty Living Dex slots
  let overflowCount = 0;
  let extraCursor = catalog.length;
  let backCursor = catalog.length - 1;

  for (const ex of extras) {
    while (extraCursor < TOTAL_SLOTS && placed[extraCursor] !== null) {
      extraCursor++;
    }

    if (extraCursor < TOTAL_SLOTS) {
      placed[extraCursor] = ex;
      extraCursor++;
    } else {
      while (backCursor >= 0 && placed[backCursor] !== null) {
        backCursor--;
      }

      if (backCursor < 0) {
        throw new Error(t('error.storage'));
      }

      placed[backCursor] = ex;
      overflowMask[backCursor] = true;
      overflowCount++;
      backCursor--;
    }
  }

  // 4. Compute moved count & box names
  let movedCount = 0;

  for (let idx = 0; idx < TOTAL_SLOTS; idx++) {
    const m = placed[idx];

    if (!m) {
      continue;
    }

    const origFlat = m.origBox * SLOTS_PER_BOX + m.origSlot;

    if (origFlat !== idx) {
      movedCount++;
    }
  }

  const boxNames: Array<string> = [];
  const boxes: Array<LivingDexBoxPreview> = [];

  for (let bi = 0; bi < TOTAL_BOXES; bi++) {
    const startFlat = bi * SLOTS_PER_BOX;
    const endFlat = startFlat + SLOTS_PER_BOX - 1;
    const isExtra = startFlat >= catalog.length;
    let name: string;
    let rangeLabel: string;

    if (isExtra) {
      const exNum = bi - Math.floor((catalog.length - 1) / SLOTS_PER_BOX);
      name = `EXTRA ${exNum}`;
      rangeLabel = 'Duplicates & Eggs';
    } else {
      const firstEntry = required(catalog[startFlat]);
      const lastEntry = required(catalog[Math.min(endFlat, catalog.length - 1)]);

      if (firstEntry.form === 0 && lastEntry.form === 0) {
        const s1 = String(firstEntry.nationalDex).padStart(3, '0');
        const s2 = String(lastEntry.nationalDex).padStart(3, '0');
        name = `${s1}-${s2}`;
        rangeLabel = `#${s1}–#${s2}`;
      } else if (firstEntry.form === 0) {
        name = `${String(firstEntry.nationalDex).padStart(3, '0')}+FRM`;
        rangeLabel = `#${firstEntry.nationalDex} + Regional Forms`;
      } else {
        name = 'FORMS';
        rangeLabel = 'Regional Forms';
      }
    }

    name = `${bi + 1}|${name}`;
    boxNames.push(name);
    const slotsPreview = [];

    for (let si = 0; si < SLOTS_PER_BOX; si++) {
      const flat = startFlat + si;
      const m = placed[flat];

      if (m) {
        slotsPreview.push({
          slot: si,
          empty: false,
          species: m.species,
          form: m.form,
          shiny: m.shiny,
          isEgg: m.isEgg,
          overflow: overflowMask[flat] ?? false,
        });
      } else {
        slotsPreview.push({ slot: si, empty: true });
      }
    }

    boxes.push({ boxIndex: bi, name, rangeLabel, isExtra, slots: slotsPreview });
  }

  return {
    activeBase: base,
    saveCounter: counter,
    sourceDigest: mainDigest(saveBytes, base),
    hasDsvTrailer,
    totalMonsAndEggs: allMons.length,
    uniqueLivingCount,
    livingTargetSlots: catalog.length,
    missingLivingCount: Math.max(0, catalog.length - uniqueLivingCount),
    shinyLivingCount,
    extrasCount: extras.length,
    movedCount,
    overflowCount,
    boxNames,
    placed,
    overflowMask,
    boxes,
  };
}

function resealDexSlots(original: Uint8Array, out: Uint8Array, plan: LivingDexPlan) {
  const base = plan.activeBase;
  const oldHash = mainDigest(original, base);
  if (!plan.sourceDigest.every((b, i) => oldHash[i] === b) || detectActiveBb2Copy(original).base !== base) {
    throw new Error(t('error.saveCrc'));
  }
  const newHash = mainDigest(out, base);
  const counter = new DataView(original.buffer, original.byteOffset).getUint32(base + COUNTER_OFF, true);
  const schema = [0x93, 0x31, 0xc9, 0xa0, 0xcd, 0xb7, 0x46, 0x25, 0x90, 0x48, 0xc4, 0x8a, 0x27, 0x6c, 0xe1, 0xaf];
  const decoder = new TextDecoder();
  let matched = false;
  let campaignBound = original.length !== VOL3_SAVE_SIZE;
  for (const offset of [0x8_00_00, 0xa_00_00]) {
    const slot = out.subarray(offset, offset + 0x2_00_00);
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
      !oldHash.every((b, i) => slot[0x34 + i] === b) ||
      !slot.subarray(0x74, 0x80).every((b) => b === 0) ||
      decoder.decode(slot.subarray(0x1_ff_f0)) !== 'B2DEX-COMMIT-v1!' ||
      !slot.subarray(0x80 + size, 0x1_ff_f0).every((b) => b === 255) ||
      !slotDigest(slot, size).every((b, i) => slot[0x54 + i] === b)
    ) {
      continue;
    }
    slot.set(newHash, 0x34);
    slot.set(slotDigest(slot, size), 0x54);
    if (original.length === VOL3_SAVE_SIZE) {
      const campaign = campaignSlots.find((off) => matchesCampaign(original, off, offset));
      if (campaign !== undefined) {
        out.set(required(campaignMarker(out, campaign, offset)), campaign + 0x1f_f0);
        campaignBound = true;
      }
    }
    matched = true;
  }
  if (!matched || !campaignBound) {
    throw new Error(t('error.dexBlock'));
  }
}

/**
 * Apply a computed LivingDexPlan onto a fresh copy of `saveBytes`, recompute all
 * affected block CRC16s + checksum table CRC16, and verify 90/90 block integrity +
 * exact Pokémon multiset conservation before returning the sorted bytes.
 */
export function exportLivingDexSave(saveBytes: Uint8Array, plan: LivingDexPlan): Uint8Array {
  const out = new Uint8Array(saveBytes); // Never mutate caller's buffer
  const base = plan.activeBase;
  const dv = new DataView(out.buffer, out.byteOffset, out.byteLength);

  const records = Array.from(boxRecords(saveBytes, base));
  const empty = records.filter(isEmptySlot);
  const used = new Set<number>();
  let emptyIndex = 0;
  let lastBox = 0;

  // Write all 40 boxes & box names
  for (let bi = 0; bi < TOTAL_BOXES; bi++) {
    const boff = boxDataOffset(base, bi);

    for (let si = 0; si < SLOTS_PER_BOX; si++) {
      const flat = bi * SLOTS_PER_BOX + si;
      const soff = boff + si * PK5_BOX_SIZE;
      const m = plan.placed[flat];

      if (m) {
        const source = m.origBox * SLOTS_PER_BOX + m.origSlot;
        const record = required(records[source]);
        if (used.has(source) || isEmptySlot(record) || !record.every((b, i) => m.raw136[i] === b)) {
          throw new Error(t('error.storage'));
        }
        lastBox = bi + 1;
        used.add(source);
        out.set(record, soff);
      } else {
        out.set(required(empty[emptyIndex++]), soff);
      }
    }

    writeBoxNameUtf16(out, boxNameOffset(base, bi), required(plan.boxNames[bi]));
  }

  // BoxMainSave.trayCount grows in groups of eight. Keep sorted entries reachable in Move Pokémon.
  const countOffset = base + 0x3_dd;
  out[countOffset] = Math.max(required(out[countOffset]), Math.ceil(lastBox / 8) * 8);

  // Recompute CRC16 for block 0 (box 1..24 names), boxes 1..24 (blocks 1..24),
  // Boxes 25..40 (blocks 73..88), and block 89 (box 25..40 names)
  const touchedBlockIndices = [
    0,
    ...Array.from({ length: 24 }, (_, i) => 1 + i),
    ...Array.from({ length: 16 }, (_, i) => 73 + i),
    89,
  ];

  for (const bi of touchedBlockIndices) {
    const [bo, bl] = required(BB2_BLOCKS[bi]);
    const c = crc16Ccitt(out, base + bo, bl);
    dv.setUint16(base + bo + bl + 2, c, true);
    dv.setUint16(base + TABLE_OFF + bi * 2, c, true);
  }

  // Recompute checksum table CRC16
  const newTblCrc = crc16Ccitt(out, base + TABLE_OFF, 0xb4);
  dv.setUint16(base + TABLE_CRC_OFF, newTblCrc, true);

  resealDexSlots(saveBytes, out, plan);

  // Final post-write integrity verification (must pass 90/90 blocks!)
  const verify = validateBb2Copy(out, base);

  if (!verify.valid) {
    throw new Error(`Post-sort integrity check failed (${verify.blocksOk}/90 blocks valid). Export aborted.`);
  }

  if (used.size !== plan.totalMonsAndEggs || emptyIndex !== empty.length) {
    throw new Error(t('error.storage'));
  }

  return out;
}
