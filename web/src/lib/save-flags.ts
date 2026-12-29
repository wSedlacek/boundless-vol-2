/**
 * Extended ROM-verified Boundless Black 2 save flags, WorkVars, block readers, and story gates
 * (HoF/E4 rematch, Shadow Triad, Trainers' School, 40 PC box names, special bosses, pickups, story arcs).
 */
import { crc16Ccitt } from './living-dex';

// 1. Hall of Fame Counter (0x74000 / 0x75800) & Unova E4 Rematch Detection
export interface RematchStatus {
  hallCount: number | null;
  shauntal: boolean;
  grimsley: boolean;
  marshal: boolean;
  caitlin: boolean;
  iris: boolean;
  rematchComplete: boolean;
}

export function readHallOfFameCount(bytes: Uint8Array): number | null {
  if (bytes.length < 0x7_70_00) {
    return null;
  }

  const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);

  const valid = [0x7_40_00, 0x7_58_00].filter(
    (o) => o + 0x15_60 <= bytes.length && crc16Ccitt(bytes, o, 0x15_5c) === dv.getUint16(o + 0x15_5e, true),
  );

  if (valid[0] === undefined) {
    return null;
  }

  let best = valid[0];

  for (const o of valid.slice(1)) {
    const diff = ((dv.getUint16(o + 0x15_5c, true) - dv.getUint16(best + 0x15_5c, true)) << 16) >> 16;

    if (diff > 0) {
      best = o;
    }
  }

  const count = dv.getUint32(best + 0x15_58, true);

  return count <= 65_535 ? count : null;
}

// Trainer 834's defeat flag. 0x0AFA only hides Red until midnight, but it is all older builds record.
export const RED_DEFEATED_FLAG = 0x32_11;
const RED_HIDDEN_TODAY_FLAG = 0x0a_fa;

export function hasDefeatedRed(activeFlags: Set<number>): boolean {
  return activeFlags.has(RED_DEFEATED_FLAG) || activeFlags.has(RED_HIDDEN_TODAY_FLAG);
}

export function evaluateUnovaRematch(params: {
  firstLeague: boolean;
  johtoLeague: boolean;
  hasRegionalBlock: boolean;
  hallCount: number | null;
  zoneId: number | null;
  activeFlags: Set<number>;
}): RematchStatus {
  const { firstLeague, johtoLeague, hasRegionalBlock, hallCount, zoneId, activeFlags } = params;
  const fShauntal = activeFlags.has(0x9_67);
  const fGrimsley = activeFlags.has(0x9_68);
  const fMarshal = activeFlags.has(0x9_69);
  const fCaitlin = activeFlags.has(0x9_6a);
  const allFour = fShauntal && fGrimsley && fMarshal && fCaitlin;
  const insideUnovaLeague = zoneId !== null && zoneId !== undefined && zoneId >= 0x88 && zoneId <= 0x91;

  // Before any Johto clear, 2+ Hall of Fame entries prove a Unova League rematch.
  // After Lance is beaten (0x352B), require 3+ HoF entries + all 4 E4 room flags + outside league.
  const unovaOnly = !johtoLeague || !hasRegionalBlock;

  const rematchComplete =
    firstLeague &&
    hallCount !== null &&
    ((unovaOnly && hallCount >= 2) ||
      (johtoLeague && hallCount >= 3 && allFour && zoneId !== null && !insideUnovaLeague));

  const inRematch = firstLeague && insideUnovaLeague && hallCount !== null && hallCount >= 1;

  return {
    hallCount,
    shauntal: rematchComplete || (inRematch && fShauntal),
    grimsley: rematchComplete || (inRematch && fGrimsley),
    marshal: rematchComplete || (inRematch && fMarshal),
    caitlin: rematchComplete || (inRematch && fCaitlin),
    iris: rematchComplete,
    rematchComplete,
  };
}

// 2. Icirrus Shadow Triad 3-Fight Chain Tracker (0x1DA00 + 0x052B proxy)
export interface ShadowSnapshot {
  map: number;
  x: number;
  z: number;
  work: number;
  flag196: boolean;
  records: [number, number, number, number, number];
}

export interface ShadowTrackerState {
  identity: string | null;
  previous: ShadowSnapshot | null;
  sequence: number | null;
  seconds: number | null;
  chain: number;
  candidates: number; // 0..3 verified Shadow Triad wins
}

function latestStdBank(bytes: Uint8Array, off: number, size: number): number | null {
  const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);

  const copies = [0, 0x2_60_00, 0xc_50_00].filter(
    (b) =>
      b + off + size + 4 <= bytes.length && crc16Ccitt(bytes, b + off, size) === dv.getUint16(b + off + size + 2, true),
  );

  if (copies[0] === undefined) {
    return null;
  }

  let best = copies[0];

  for (const b of copies.slice(1)) {
    const diff = ((dv.getUint16(b + off + size, true) - dv.getUint16(best + off + size, true)) << 16) >> 16;

    if (diff > 0) {
      best = b;
    }
  }

  return best + off;
}

export function readShadowSnapshot(bytes: Uint8Array): ShadowSnapshot | null {
  const pos = latestStdBank(bytes, 0x1_95_00, 0xa8);
  const rec = latestStdBank(bytes, 0x1_da_00, 0x1_e0);
  const ev = latestStdBank(bytes, 0x1_ff_00, 0x4_e0);

  if (pos === null || rec === null || ev === null) {
    return null;
  }

  const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);

  // Decrypt Game Records copy without mutating caller's buffer
  const raw = Uint8Array.from(bytes.subarray(rec, rec + 0x1_e0));
  const d = new DataView(raw.buffer);
  let seed = d.getUint32(0x1_dc, true);

  for (let i = 4; i < 0x1_dc; i += 2) {
    seed = (Math.imul(seed, 0x41_c6_4e_6d) + 0x60_73) >>> 0;
    d.setUint16(i, d.getUint16(i, true) ^ (seed >>> 16), true);
  }

  const readRecord = (idx: number) =>
    idx < 68 ? d.getUint32(4 + idx * 4, true) : d.getUint16(4 + 68 * 4 + (idx - 68) * 2, true);

  return {
    map: dv.getUint16(pos + 4, true),
    x: dv.getUint16(pos + 0x86, true),
    z: dv.getUint16(pos + 0x8e, true),
    work: dv.getUint16(ev + 0x3_18, true),
    flag196: Boolean((bytes[ev + 0x3_90] ?? 0) & 0x40),
    records: [3, 5, 24, 83, 87].map(readRecord) as [number, number, number, number, number],
  };
}

const isShadowZone = (s: ShadowSnapshot | null | undefined): boolean =>
  Boolean(s?.map === 113 && s.x >= 215 && s.x <= 222 && s.z === 195);

const boundShadowCount = (n: number | undefined): number =>
  n !== undefined && Number.isInteger(n) && n >= 0 && n <= 3 ? n : 0;

export function advanceShadowTracker(
  params: {
    identity: string | null;
    snapshot: ShadowSnapshot | null;
    sequence: number | null;
    playSeconds: number | null;
    ppUpCollected: boolean; // Flag 0x052B (1323)
  },
  prev: ShadowTrackerState | null,
): ShadowTrackerState {
  const { identity, snapshot, sequence, playSeconds, ppUpCollected } = params;
  const same = typeof identity === 'string' && prev?.identity === identity;
  let candidates = same ? boundShadowCount(prev?.candidates) : 0;

  if (ppUpCollected) {
    candidates = 3;
  }

  let chain = same ? boundShadowCount(prev?.chain) : 0;
  const prevSnap = same ? (prev?.previous ?? null) : null;

  const forward =
    prev !== null &&
    prevSnap !== null &&
    sequence !== null &&
    prev.sequence !== null &&
    Number.isInteger(sequence) &&
    Number.isInteger(prev?.sequence) &&
    ((sequence - prev.sequence) | 0) >= 0 &&
    playSeconds !== null &&
    prev.seconds !== null &&
    Number.isFinite(playSeconds) &&
    Number.isFinite(prev?.seconds) &&
    playSeconds >= prev.seconds;

  if (!snapshot || !identity || !forward || snapshot.work === 0) {
    chain = 0;
  }

  if (snapshot && forward && isShadowZone(prevSnap) && snapshot.work === 4 && snapshot.flag196 && prevSnap) {
    const deltas = snapshot.records.map((v, i) => v - (prevSnap.records[i] ?? Number.NaN));
    const n = deltas[0] ?? 0;

    const validPattern =
      Number.isInteger(n) &&
      n >= 1 &&
      n <= 3 &&
      deltas[1] === n &&
      deltas[2] === 6 * n &&
      deltas[3] === 6 * n &&
      deltas[4] === n;

    if (prevSnap.work === 0 && !prevSnap.flag196 && validPattern) {
      chain = n;
      candidates = Math.max(candidates, chain);
    } else if (prevSnap.work === 4 && prevSnap.flag196 && chain > 0 && validPattern && chain + n <= 3) {
      chain += n;
      candidates = Math.max(candidates, chain);
    } else if (deltas.some((x) => x !== 0)) {
      chain = 0;
    }
  } else if (snapshot?.work !== 0) {
    chain = 0;
  }

  if (!isShadowZone(snapshot)) {
    chain = 0;
  }

  return {
    identity: identity || null,
    previous: snapshot || null,
    sequence,
    seconds: playSeconds,
    chain,
    candidates,
  };
}

// 3. Custom 40 PC Box Names Reader (CRC-validated Blocks 0 & 89)
export function readCustomBoxNames(bytes: Uint8Array, sequence?: number): Array<string> | null {
  if (bytes.length < 0x10_00_00) {
    return null;
  }

  const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const table = 0x3_62_00;

  const isValidBase = (b: number) => {
    if (b + 0x3_63_00 > bytes.length) {
      return false;
    }

    if (sequence !== null && sequence !== undefined && dv.getUint32(b + 0x3_62_b4, true) !== sequence) {
      return false;
    }

    if (crc16Ccitt(bytes, b + table, 180) !== dv.getUint16(b + 0x3_62_c2, true)) {
      return false;
    }

    const checks: Array<[number, number, number]> = [
      [0, 0x3_e0, 0],
      [0x3_5f_00, 0x2_90, 89],
    ];

    return checks.every(([off, len, idx]) => {
      const c = crc16Ccitt(bytes, b + off, len);

      return c === dv.getUint16(b + off + len + 2, true) && c === dv.getUint16(b + table + idx * 2, true);
    });
  };

  let base = [0, 0xc_50_00].find(isValidBase);

  if (base === undefined && sequence !== null && sequence !== undefined) {
    // Fallback without strict sequence equality (pick highest valid counter)
    const valid = [0, 0xc_50_00].filter((b) => {
      if (b + 0x3_63_00 > bytes.length) {
        return false;
      }

      return crc16Ccitt(bytes, b + table, 180) === dv.getUint16(b + 0x3_62_c2, true);
    });

    if (valid.length > 0) {
      valid.sort((a, b) => dv.getUint32(b + 0x3_62_b4, true) - dv.getUint32(a + 0x3_62_b4, true));
      base = valid[0];
    }
  }

  if (base === undefined) {
    return null;
  }

  return Array.from({ length: 40 }, (_, i) => {
    const off = base + (i < 24 ? 4 + i * 40 : 0x3_5f_00 + (i - 24) * 40);
    let s = '';

    for (let j = 0; j < 20; j++) {
      const c = dv.getUint16(off + j * 2, true);

      if (c === 0 || c === 0xff_ff) {
        break;
      }

      const genderChar = c === 0x24_6d ? 0x26_42 : c;
      s += String.fromCharCode(c === 0x24_6e ? 0x26_40 : genderChar);
    }

    const clean = s.trim();

    // oxlint-disable-next-line no-control-regex -- reject C0 controls and DEL in decoded box names.
    return clean && !/[\u0000-\u001F\u007F\uFFFD]/.test(clean) ? clean : `Box ${i + 1}`;
  });
}

// 4. ROM-Verified Special Boss, Cameo & Story Trainer Flag/WorkVar Rules
interface SpecialProgressRule {
  id: string;
  label: string;
  category: 'boss' | 'cameo' | 'evil' | 'johto' | 'item' | 'tm';
  /** Optional boss slug / TM num / normalized item name to auto-check in TRK */
  trkKeys?: Array<string>;
  flag?: number;
  legacyFlag?: number;
  varId?: number;
  varEq?: number;
  varMin?: number;
  varMax?: number;
}

const SPECIAL_TRAINER_RULES: ReadonlyArray<SpecialProgressRule> = [
  // V1.1.0 & Cameo Bosses
  { id: 'school-complete', label: "Trainers' School (Shauna / Tierno / Trevor)", category: 'cameo', flag: 0x30_90 },
  {
    id: 'boss-iono',
    label: 'Iono (v1.1.0 Boss + TM184)',
    category: 'cameo',
    flag: 12_468,
    trkKeys: ['tm:184', 'boss:iono'],
  },
  { id: 'boss-surge', label: 'Lt. Surge (Virbank Gym)', category: 'cameo', flag: 12_465, trkKeys: ['boss:lt-surge'] },
  {
    id: 'boss-valerie',
    label: 'Valerie (Nimbasa Gym)',
    category: 'cameo',
    varId: 20_529,
    varEq: 1,
    trkKeys: ['boss:valerie', 'tr:823'],
  },
  {
    id: 'boss-wattson',
    label: 'Wattson (Nimbasa Small Court)',
    category: 'cameo',
    flag: 12_531,
    trkKeys: ['boss:wattson'],
  },
  { id: 'boss-korrina', label: 'Korrina (Mistralton Gym)', category: 'cameo', flag: 12_757, trkKeys: ['boss:korrina'] },
  { id: 'boss-clemont', label: 'Clemont (Route 6)', category: 'cameo', flag: 12_756, trkKeys: ['boss:clemont'] },
  { id: 'boss-dawn', label: 'Dawn (Pokéstar Studios)', category: 'cameo', flag: 12_755, trkKeys: ['boss:dawn'] },
  {
    id: 'boss-misty',
    label: 'Misty (Undella Town)',
    category: 'cameo',
    flag: 12_647,
    trkKeys: ['boss:misty', 'tr:856'],
  },
  { id: 'boss-nessa', label: 'Nessa (Humilau Gym)', category: 'cameo', flag: 12_649, trkKeys: ['boss:nessa'] },
  {
    id: 'boss-diantha',
    label: 'Champion Diantha (Shopping Mall Nine)',
    category: 'cameo',
    flag: 12_648,
    trkKeys: ['boss:diantha'],
  },
  { id: 'boss-leon', label: 'Champion Leon (Opelucid City)', category: 'cameo', flag: 12_651, trkKeys: ['boss:leon'] },
  {
    id: 'boss-brycen',
    label: 'Brycen (Icirrus City)',
    category: 'cameo',
    varId: 20_572,
    varEq: 1,
    trkKeys: ['boss:brycen'],
  },
  { id: 'cameo-pippa', label: 'Pokéfan Pippa (Castelia City)', category: 'cameo', flag: 12_498 },
  { id: 'cameo-castelia-galactic', label: 'Team Galactic Grunt (Castelia)', category: 'evil', flag: 12_518 },
  {
    id: 'boss-morimoto',
    label: 'Game Freak Morimoto (Castelia)',
    category: 'cameo',
    flag: 2739,
    trkKeys: ['boss:morimoto'],
  },
  {
    id: 'boss-nishino',
    label: 'Game Freak Nishino (Castelia)',
    category: 'cameo',
    flag: 2762,
    trkKeys: ['boss:nishino'],
  },
  {
    id: 'boss-cynthia-undella',
    label: 'Cynthia (Undella Town)',
    category: 'boss',
    flag: 2745,
    trkKeys: ['boss:cynthia'],
  },
  {
    id: 'boss-cynthia-sinjoh',
    label: 'Cynthia (Sinjoh Ruins)',
    category: 'boss',
    varId: 20_873,
    varMin: 1,
    varMax: 3,
    trkKeys: ['boss:cynthia-sinjoh'],
  },
  {
    id: 'boss-red',
    label: 'Pokémon Trainer Red (Mt. Silver)',
    category: 'boss',
    flag: RED_DEFEATED_FLAG,
    legacyFlag: RED_HIDDEN_TODAY_FLAG,
    trkKeys: ['boss:red'],
  },
  {
    id: 'boss-az',
    label: 'AZ (Ecruteak City)',
    category: 'boss',
    varId: 20_877,
    varMin: 2,
    varMax: 3,
    trkKeys: ['boss:az'],
  },
  { id: 'boss-alder', label: 'Alder (Floccesy Town)', category: 'boss', flag: 428, trkKeys: ['boss:alder'] },
  { id: 'boss-cheren-r5', label: 'Cheren (Route 5)', category: 'boss', flag: 438 },
  { id: 'boss-bianca-r1', label: 'Bianca (Route 1)', category: 'boss', varId: 16_694, varEq: 2, trkKeys: ['tr:706'] },
  { id: 'boss-wake', label: 'Crasher Wake (Route 18)', category: 'cameo', flag: 849 },
  { id: 'boss-rood', label: 'Rood (Driftveil City)', category: 'boss', flag: 715 },
  {
    id: 'boss-subway-duo',
    label: 'Subway Bosses Ingo & Emmet (Gear Station)',
    category: 'boss',
    flag: 764,
    trkKeys: ['boss:ingo-emmet'],
  },
  {
    id: 'boss-n-castle',
    label: "N (N's Castle)",
    category: 'boss',
    varId: 16_660,
    varMin: 2,
    varMax: 3,
    trkKeys: ['boss:n'],
  },

  // Evil Teams & Story Arcs
  { id: 'boss-colress-r4', label: 'Colress (Route 4)', category: 'evil', flag: 757, trkKeys: ['boss:colress-1'] },
  {
    id: 'boss-colress-seaside',
    label: 'Colress (Seaside Cave)',
    category: 'evil',
    varId: 20_543,
    varMin: 5,
    varMax: 9,
  },
  {
    id: 'boss-colress-frigate',
    label: 'Colress (Plasma Frigate)',
    category: 'evil',
    varId: 0x40_f3,
    varEq: 3,
    trkKeys: ['boss:colress-2'],
  },
  {
    id: 'boss-colress-p2',
    label: 'Colress (P2 Laboratory)',
    category: 'evil',
    flag: 2793,
    trkKeys: ['boss:colress-p2'],
  },
  { id: 'boss-ghetsis', label: 'Ghetsis (Giant Chasm)', category: 'evil', flag: 0x3_75, trkKeys: ['boss:ghetsis'] },
  {
    id: 'boss-cyrus',
    label: 'Team Galactic Boss Cyrus (Distortion World)',
    category: 'evil',
    varId: 20_543,
    varMin: 8,
    varMax: 9,
    trkKeys: ['boss:cyrus'],
  },
  {
    id: 'boss-gladion',
    label: 'Gladion (Striaton City)',
    category: 'evil',
    varId: 20_552,
    varMin: 4,
    varMax: 11,
    trkKeys: ['boss:gladion', 'tr:837'],
  },
  {
    id: 'boss-guzma-plumeria',
    label: 'Team Skull Guzma & Plumeria (Dreamyard)',
    category: 'evil',
    varId: 20_552,
    varMin: 5,
    varMax: 11,
    trkKeys: ['boss:guzma', 'tr:844'],
  },
  {
    id: 'boss-lusamine',
    label: 'Mother Beast Lusamine (Ultra Space)',
    category: 'evil',
    varId: 20_555,
    varMin: 3,
    varMax: 5,
    trkKeys: ['boss:lusamine'],
  },
  {
    id: 'boss-mable',
    label: 'Team Flare Admin Mable (Slowpoke Well)',
    category: 'evil',
    varId: 20_749,
    varEq: 9,
    trkKeys: ['boss:mable'],
  },
  {
    id: 'boss-xerosic',
    label: 'Team Flare Xerosic (Mahogany)',
    category: 'evil',
    varId: 20_847,
    varMin: 4,
    varMax: 10,
    trkKeys: ['boss:xerosic'],
  },
  {
    id: 'boss-aliana',
    label: 'Team Flare Admin Aliana (Mahogany)',
    category: 'evil',
    varId: 20_847,
    varMin: 9,
    varMax: 10,
  },
  { id: 'boss-bryony', label: 'Team Flare Admin Bryony (Goldenrod)', category: 'evil', flag: 13_760 },
  {
    id: 'boss-lysandre',
    label: 'Team Flare Boss Lysandre (Goldenrod)',
    category: 'evil',
    varId: 20_856,
    varMin: 8,
    varMax: 20,
    trkKeys: ['boss:lysandre'],
  },

  // Johto League, Sprout Tower & Rivals
  {
    id: 'boss-elder-li',
    label: 'Sage Elder Li (Sprout Tower)',
    category: 'johto',
    flag: 0x34_76,
    trkKeys: ['boss:elder-li'],
  },
  {
    id: 'boss-e4-will',
    label: 'Elite Four Will (Indigo Plateau)',
    category: 'johto',
    flag: 13_841,
    trkKeys: ['boss:will'],
  },
  {
    id: 'boss-e4-koga',
    label: 'Elite Four Koga (Indigo Plateau)',
    category: 'johto',
    flag: 13_842,
    trkKeys: ['boss:koga'],
  },
  {
    id: 'boss-e4-bruno',
    label: 'Elite Four Bruno (Indigo Plateau)',
    category: 'johto',
    flag: 13_843,
    trkKeys: ['boss:bruno'],
  },
  {
    id: 'boss-e4-karen',
    label: 'Elite Four Karen (Indigo Plateau)',
    category: 'johto',
    flag: 13_844,
    trkKeys: ['boss:karen'],
  },
  {
    id: 'boss-lance',
    label: 'Champion Lance (Indigo Plateau)',
    category: 'johto',
    flag: 13_611,
    trkKeys: ['boss:lance'],
  },
  {
    id: 'boss-silver-sprout',
    label: 'Rival Silver (Sprout Tower)',
    category: 'johto',
    varId: 20_747,
    varEq: 1,
    trkKeys: ['boss:silver-1'],
  },
  {
    id: 'boss-silver-vr',
    label: 'Rival Silver (Johto Victory Road)',
    category: 'johto',
    varId: 20_866,
    varEq: 1,
    trkKeys: ['boss:silver-3'],
  },
  {
    id: 'boss-hugh-aspertia',
    label: 'Rival Hugh (Aspertia City)',
    category: 'boss',
    flag: 0x2_e9,
    trkKeys: ['boss:hugh-1'],
  },
  {
    id: 'boss-hugh-ranch',
    label: 'Rival Hugh (Floccesy Ranch)',
    category: 'boss',
    varId: 0x40_a7,
    varMin: 1,
    varMax: 5,
    trkKeys: ['boss:hugh-2'],
  },
  {
    id: 'boss-hugh-driftveil',
    label: 'Rival Hugh (Driftveil PWT)',
    category: 'boss',
    flag: 2779,
    trkKeys: ['boss:hugh-3'],
  },
  {
    id: 'boss-hugh-undella',
    label: 'Rival Hugh (Undella Town)',
    category: 'boss',
    varId: 0x40_cd,
    varEq: 1,
    trkKeys: ['boss:hugh-4'],
  },
  {
    id: 'boss-hugh-vr',
    label: 'Rival Hugh (Victory Road)',
    category: 'boss',
    varId: 0x41_24,
    varEq: 1,
    trkKeys: ['boss:hugh-5'],
  },
  { id: 'rocket-blackthorn', label: 'Team Rocket Grunt (Blackthorn)', category: 'johto', flag: 16_310 },
  { id: 'rocket-ilex', label: 'Team Rocket Grunt (Ilex Forest)', category: 'johto', varId: 20_832, varEq: 1 },
  { id: 'rocket-dragons-den', label: "Team Rocket Grunt (Dragon's Den)", category: 'johto', varId: 20_855, varEq: 1 },
  { id: 'rocket-ecruteak-1', label: 'Team Rocket (Ecruteak)', category: 'johto', varId: 20_745, varMin: 2, varMax: 3 },
  {
    id: 'rocket-ecruteak-2',
    label: 'Team Rocket (Ecruteak Towers)',
    category: 'johto',
    varId: 20_861,
    varMin: 3,
    varMax: 10,
  },

  // Unwritten Act III Story Bosses & Rocket / Neo Plasma Encounters
  {
    id: 'unwritten-pinwheel-plasma',
    label: 'Pinwheel Neo Plasma Straggler',
    category: 'evil',
    flag: 0x3e_48,
    trkKeys: ['boss:v3a3_1220'],
  },
  {
    id: 'unwritten-silver-sprout',
    label: 'Silver #1 (Sprout Tower 3F)',
    category: 'johto',
    flag: 0x3e_30,
    trkKeys: ['boss:v3a3_1083', 'boss:silver-1'],
  },
  {
    id: 'unwritten-azalea-plasma',
    label: 'Azalea Neo Plasma Defector',
    category: 'evil',
    flag: 0x3e_50,
    trkKeys: ['boss:v3a3_1222'],
  },
  {
    id: 'unwritten-silver-ilex',
    label: 'Silver (Ilex Forest)',
    category: 'johto',
    flag: 0x3e_32,
    trkKeys: ['boss:v3a3_1225'],
  },
  {
    id: 'unwritten-mahogany-rocket-1',
    label: 'Mahogany Rocket Patrol #1',
    category: 'johto',
    flag: 0x3e_35,
    trkKeys: ['boss:v3a3_1245'],
  },
  {
    id: 'unwritten-mahogany-rocket-2',
    label: 'Mahogany Rocket Patrol #2',
    category: 'johto',
    flag: 0x3e_36,
    trkKeys: ['boss:v3a3_1246'],
  },
  {
    id: 'unwritten-icepath-plasma',
    label: 'Ice Path Neo Plasma Veteran',
    category: 'evil',
    flag: 0x3e_54,
    trkKeys: ['boss:v3a3_1224'],
  },
  {
    id: 'unwritten-blackthorn-rocket',
    label: 'Blackthorn Rocket Patrol',
    category: 'johto',
    flag: 0x3e_38,
    trkKeys: ['boss:v3a3_1205'],
  },
  {
    id: 'unwritten-proton',
    label: 'Executive Proton (Dragon’s Den Gate)',
    category: 'johto',
    flag: 0x3e_33,
    trkKeys: ['boss:v3a3_1207'],
  },
  {
    id: 'unwritten-ilex-sentry-1',
    label: 'Ilex Siege Rocket Sentry #1',
    category: 'johto',
    flag: 0x3e_3a,
    trkKeys: ['boss:v3a3_1247'],
  },
  {
    id: 'unwritten-ilex-sentry-2',
    label: 'Ilex Siege Rocket Sentry #2',
    category: 'johto',
    flag: 0x3e_3b,
    trkKeys: ['boss:v3a3_1248'],
  },
  {
    id: 'unwritten-ilex-siege-giovanni',
    label: 'Team Rocket Boss Giovanni (Ilex Forest Shrine)',
    category: 'johto',
    flag: 0x3e_3c,
    trkKeys: ['boss:v3a3_1244', 'boss:silver-2', 'boss:v3a3_1249'],
  },
];

// 5. BB2-Extended Item Pickup Flags & Unique Reward WorkVars (77 rules)
const EXTENDED_ITEM_RULES: ReadonlyArray<SpecialProgressRule> = [
  // 5 Unique Reward WorkVars
  {
    id: 'item-keystone',
    label: 'Key Stone',
    category: 'item',
    varId: 20_483,
    varEq: 1,
    trkKeys: ['ki_app:tools:keystone'],
  },
  {
    id: 'item-lopunnite',
    label: 'Lopunnite',
    category: 'item',
    varId: 20_533,
    varEq: 3,
    trkKeys: ['ki_app:megastones:lopunnite'],
  },
  {
    id: 'item-oaksletter',
    label: "Oak's Letter",
    category: 'item',
    varId: 20_546,
    varEq: 1,
    trkKeys: ['ki_app:tools:oaksletter'],
  },
  {
    id: 'item-crabominite',
    label: 'Crabominite',
    category: 'item',
    varId: 20_572,
    varEq: 1,
    trkKeys: ['ki_app:megastones:crabominite'],
  },
  {
    id: 'item-clearbell-silverwing',
    label: 'Clear Bell + Silver Wing',
    category: 'item',
    varId: 20_888,
    varEq: 1,
    trkKeys: ['ki_app:tools:clearbellsilverwing'],
  },

  // Extended Mega Stones, Form Items & Legend Key Items (flags 12496..16382)
  {
    id: 'item-chandelurite',
    label: 'Chandelurite',
    category: 'item',
    flag: 12_496,
    trkKeys: ['ki_app:megastones:chandelurite'],
  },
  {
    id: 'item-banettite',
    label: 'Banettite',
    category: 'item',
    flag: 12_497,
    trkKeys: ['ki_app:megastones:banettite'],
  },
  {
    id: 'item-sablenite',
    label: 'Sablenite',
    category: 'item',
    flag: 12_502,
    trkKeys: ['ki_app:megastones:sablenite'],
  },
  {
    id: 'item-kangaskhanite',
    label: 'Kangaskhanite',
    category: 'item',
    flag: 12_503,
    trkKeys: ['ki_app:megastones:kangaskhanite'],
  },
  {
    id: 'item-blastoisinite',
    label: 'Blastoisinite',
    category: 'item',
    flag: 12_504,
    trkKeys: ['ki_app:megastones:blastoisinite'],
  },
  {
    id: 'item-victreebelite',
    label: 'Victreebelite',
    category: 'item',
    flag: 12_505,
    trkKeys: ['ki_app:megastones:victreebelite'],
  },
  {
    id: 'item-pidgeotite',
    label: 'Pidgeotite',
    category: 'item',
    flag: 12_530,
    trkKeys: ['ki_app:megastones:pidgeotite'],
  },
  {
    id: 'item-feraligatrite',
    label: 'Feraligatrite',
    category: 'item',
    flag: 12_536,
    trkKeys: ['ki_app:megastones:feraligatrite'],
  },
  {
    id: 'item-meganiumite',
    label: 'Meganiumite',
    category: 'item',
    flag: 12_537,
    trkKeys: ['ki_app:megastones:meganiumite'],
  },
  {
    id: 'item-tyranitarite',
    label: 'Tyranitarite',
    category: 'item',
    flag: 12_542,
    trkKeys: ['ki_app:megastones:tyranitarite'],
  },
  {
    id: 'item-baxcaliburite',
    label: 'Baxcaliburite',
    category: 'item',
    flag: 12_545,
    trkKeys: ['ki_app:megastones:baxcaliburite'],
  },
  {
    id: 'item-absolitez',
    label: 'Absolite Z',
    category: 'item',
    flag: 12_552,
    trkKeys: ['ki_app:megastones:absolitez'],
  },
  {
    id: 'item-snorlaxiteg',
    label: 'Snorlaxite G',
    category: 'item',
    flag: 12_639,
    trkKeys: ['ki_app:megastones:snorlaxiteg'],
  },
  {
    id: 'item-houndoominite',
    label: 'Houndoominite',
    category: 'item',
    flag: 12_640,
    trkKeys: ['ki_app:megastones:houndoominite'],
  },
  {
    id: 'item-butterfreeiteg',
    label: 'Butterfreeite G',
    category: 'item',
    flag: 12_641,
    trkKeys: ['ki_app:megastones:butterfreeiteg'],
  },
  { id: 'item-absolite', label: 'Absolite', category: 'item', flag: 12_644, trkKeys: ['ki_app:megastones:absolite'] },
  {
    id: 'item-aggronite',
    label: 'Aggronite',
    category: 'item',
    flag: 12_645,
    trkKeys: ['ki_app:megastones:aggronite'],
  },
  {
    id: 'item-sandaconditeg',
    label: 'Sandacondite G',
    category: 'item',
    flag: 12_646,
    trkKeys: ['ki_app:megastones:sandaconditeg'],
  },
  {
    id: 'item-blastoisiniteg',
    label: 'Blastoisinite G',
    category: 'item',
    flag: 12_649,
    trkKeys: ['ki_app:megastones:blastoisiniteg'],
  },
  {
    id: 'item-skarmorite',
    label: 'Skarmorite',
    category: 'item',
    flag: 12_652,
    trkKeys: ['ki_app:megastones:skarmorite'],
  },
  {
    id: 'item-glimmorite',
    label: 'Glimmorite',
    category: 'item',
    flag: 12_653,
    trkKeys: ['ki_app:megastones:glimmorite'],
  },
  {
    id: 'item-cameruptite',
    label: 'Cameruptite',
    category: 'item',
    flag: 12_654,
    trkKeys: ['ki_app:megastones:cameruptite'],
  },
  {
    id: 'item-coalossaliteg',
    label: 'Coalossalite G',
    category: 'item',
    flag: 12_655,
    trkKeys: ['ki_app:megastones:coalossaliteg'],
  },
  {
    id: 'item-lucarionitez',
    label: 'Lucarionite Z',
    category: 'item',
    flag: 12_656,
    trkKeys: ['ki_app:megastones:lucarionitez'],
  },
  {
    id: 'item-chimechite',
    label: 'Chimechite',
    category: 'item',
    flag: 12_657,
    trkKeys: ['ki_app:megastones:chimechite'],
  },
  {
    id: 'item-machampiteg',
    label: 'Machampite G',
    category: 'item',
    flag: 12_658,
    trkKeys: ['ki_app:megastones:machampiteg'],
  },
  {
    id: 'item-mewtwonitex',
    label: 'Mewtwonite X',
    category: 'item',
    flag: 12_661,
    trkKeys: ['ki_app:megastones:mewtwonitex'],
  },
  {
    id: 'item-mewtwonitey',
    label: 'Mewtwonite Y',
    category: 'item',
    flag: 12_662,
    trkKeys: ['ki_app:megastones:mewtwonitey'],
  },
  {
    id: 'item-rustedshield',
    label: 'Rusted Shield',
    category: 'item',
    flag: 12_680,
    trkKeys: ['ki_app:formitems:rustedshield'],
  },
  {
    id: 'item-rustedsword',
    label: 'Rusted Sword',
    category: 'item',
    flag: 12_682,
    trkKeys: ['ki_app:formitems:rustedsword'],
  },
  {
    id: 'item-corvikniteg',
    label: 'Corviknite G',
    category: 'item',
    flag: 12_684,
    trkKeys: ['ki_app:megastones:corvikniteg'],
  },
  {
    id: 'item-zeraorite',
    label: 'Zeraorite',
    category: 'item',
    flag: 12_699,
    trkKeys: ['ki_app:megastones:zeraorite'],
  },
  {
    id: 'item-prisonbottle',
    label: 'Prison Bottle',
    category: 'item',
    flag: 12_702,
    trkKeys: ['ki_app:formitems:prisonbottle'],
  },
  { id: 'item-diancite', label: 'Diancite', category: 'item', flag: 12_705, trkKeys: ['ki_app:megastones:diancite'] },
  {
    id: 'item-blazikenite',
    label: 'Blazikenite',
    category: 'item',
    flag: 12_728,
    trkKeys: ['ki_app:megastones:blazikenite'],
  },
  {
    id: 'item-falinksite',
    label: 'Falinksite',
    category: 'item',
    flag: 12_730,
    trkKeys: ['ki_app:megastones:falinksite'],
  },
  {
    id: 'item-beedrillite',
    label: 'Beedrillite',
    category: 'item',
    flag: 12_731,
    trkKeys: ['ki_app:megastones:beedrillite'],
  },
  {
    id: 'item-steelixite',
    label: 'Steelixite',
    category: 'item',
    flag: 12_733,
    trkKeys: ['ki_app:megastones:steelixite'],
  },
  {
    id: 'item-sharpedonite',
    label: 'Sharpedonite',
    category: 'item',
    flag: 12_734,
    trkKeys: ['ki_app:megastones:sharpedonite'],
  },
  {
    id: 'item-swampertite',
    label: 'Swampertite',
    category: 'item',
    flag: 12_735,
    trkKeys: ['ki_app:megastones:swampertite'],
  },
  {
    id: 'item-scolipedite',
    label: 'Scolipedite',
    category: 'item',
    flag: 12_736,
    trkKeys: ['ki_app:megastones:scolipedite'],
  },
  {
    id: 'item-darkranite',
    label: 'Darkranite',
    category: 'item',
    flag: 12_737,
    trkKeys: ['ki_app:megastones:darkranite'],
  },
  {
    id: 'item-heatranite',
    label: 'Heatranite',
    category: 'item',
    flag: 12_739,
    trkKeys: ['ki_app:megastones:heatranite'],
  },
  {
    id: 'item-hawluchanite',
    label: 'Hawluchanite',
    category: 'item',
    flag: 12_741,
    trkKeys: ['ki_app:megastones:hawluchanite'],
  },
  {
    id: 'item-dragoninite',
    label: 'Dragoninite',
    category: 'item',
    flag: 12_742,
    trkKeys: ['ki_app:megastones:dragoninite'],
  },
  {
    id: 'item-pyroarite',
    label: 'Pyroarite',
    category: 'item',
    flag: 12_743,
    trkKeys: ['ki_app:megastones:pyroarite'],
  },
  {
    id: 'item-sceptilite',
    label: 'Sceptilite',
    category: 'item',
    flag: 12_745,
    trkKeys: ['ki_app:megastones:sceptilite'],
  },
  {
    id: 'item-alakazite',
    label: 'Alakazite',
    category: 'item',
    flag: 12_746,
    trkKeys: ['ki_app:megastones:alakazite'],
  },
  {
    id: 'item-salamencite',
    label: 'Salamencite',
    category: 'item',
    flag: 12_747,
    trkKeys: ['ki_app:megastones:salamencite'],
  },
  {
    id: 'item-ampharosite',
    label: 'Ampharosite',
    category: 'item',
    flag: 12_748,
    trkKeys: ['ki_app:megastones:ampharosite'],
  },
  {
    id: 'item-galladite',
    label: 'Galladite',
    category: 'item',
    flag: 12_749,
    trkKeys: ['ki_app:megastones:galladite'],
  },
  {
    id: 'item-emboarite',
    label: 'Emboarite',
    category: 'item',
    flag: 12_750,
    trkKeys: ['ki_app:megastones:emboarite'],
  },
  {
    id: 'item-charizarditex',
    label: 'Charizardite X',
    category: 'item',
    flag: 12_753,
    trkKeys: ['ki_app:megastones:charizarditex'],
  },
  {
    id: 'item-charizarditey',
    label: 'Charizardite Y',
    category: 'item',
    flag: 12_754,
    trkKeys: ['ki_app:megastones:charizarditey'],
  },
  {
    id: 'item-adamantcrystal',
    label: 'Adamant Crystal',
    category: 'item',
    flag: 12_774,
    trkKeys: ['ki_app:formitems:adamantcrystal'],
  },
  {
    id: 'item-lustrousglobe',
    label: 'Lustrous Globe',
    category: 'item',
    flag: 12_775,
    trkKeys: ['ki_app:formitems:lustrousglobe'],
  },
  { id: 'item-tealmask', label: 'Teal Mask', category: 'item', flag: 12_779, trkKeys: ['ki_app:formitems:tealmask'] },
  {
    id: 'item-terapagostone',
    label: 'Terapagos Mega Stone',
    category: 'item',
    flag: 12_781,
    trkKeys: ['ki_app:megastones:terapagostone'],
  },
  {
    id: 'item-floettite',
    label: 'Floettite',
    category: 'item',
    flag: 16_353,
    trkKeys: ['ki_app:megastones:floettite'],
  },
  {
    id: 'item-zygardite',
    label: 'Zygardite',
    category: 'item',
    flag: 16_373,
    trkKeys: ['ki_app:megastones:zygardite'],
  },
  {
    id: 'item-cornerstonemask',
    label: 'Cornerstone Mask',
    category: 'item',
    flag: 16_378,
    trkKeys: ['ki_app:formitems:cornerstonemask'],
  },
  {
    id: 'item-wellspringmask',
    label: 'Wellspring Mask',
    category: 'item',
    flag: 16_380,
    trkKeys: ['ki_app:formitems:wellspringmask'],
  },
  {
    id: 'item-hearthflamemask',
    label: 'Hearthflame Mask',
    category: 'item',
    flag: 16_382,
    trkKeys: ['ki_app:formitems:hearthflamemask'],
  },

  // Extended TM pickup flags (Johto & v1.1.0)
  { id: 'tm-171', label: 'TM171', category: 'tm', flag: 14_388, trkKeys: ['tm:171'] },
  { id: 'tm-99', label: 'TM99', category: 'tm', flag: 14_585, trkKeys: ['tm:99'] },
  { id: 'tm-103', label: 'TM103', category: 'tm', flag: 14_600, trkKeys: ['tm:103'] },
  { id: 'tm-111', label: 'TM111', category: 'tm', flag: 14_591, trkKeys: ['tm:111'] },
  { id: 'tm-114', label: 'TM114', category: 'tm', flag: 14_422, trkKeys: ['tm:114'] },
  { id: 'tm-117', label: 'TM117', category: 'tm', flag: 14_438, trkKeys: ['tm:117'] },
  { id: 'tm-184', label: 'TM184 (Iono Reward)', category: 'tm', flag: 12_468, trkKeys: ['tm:184'] },
];

function matchesRule(rule: SpecialProgressRule, activeFlags: Set<number>, workVars: Record<number, number>): boolean {
  if (rule.flag !== null && rule.flag !== undefined && activeFlags.has(rule.flag)) {
    return true;
  }

  if (rule.legacyFlag !== undefined && activeFlags.has(rule.legacyFlag)) {
    return true;
  }

  if (rule.varId !== null && rule.varId !== undefined) {
    const val = Number(workVars[rule.varId] ?? 0);

    if (rule.varEq !== null && rule.varEq !== undefined && val === rule.varEq) {
      return true;
    }

    if (rule.varMin !== null && rule.varMin !== undefined) {
      if (rule.varMax !== null && rule.varMax !== undefined) {
        return val >= rule.varMin && val <= rule.varMax;
      }

      return val >= rule.varMin;
    }
  }

  return false;
}

export function evaluateSpecialRules(
  activeFlags: Set<number>,
  workVars: Record<number, number>,
): { matchedIds: Array<string>; trkUpdates: Array<[string, string]> } {
  const matchedIds: Array<string> = [];
  const trkUpdates: Array<[string, string]> = [];

  for (const rule of [...SPECIAL_TRAINER_RULES, ...EXTENDED_ITEM_RULES]) {
    if (matchesRule(rule, activeFlags, workVars)) {
      matchedIds.push(rule.id);

      for (const tk of rule.trkKeys || []) {
        trkUpdates.push([tk, rule.label]);
      }
    }
  }

  return { matchedIds, trkUpdates };
}

// 6. 24-Arc Unova & Johto "Next Story Objective" Live Tracker
export interface StoryMilestone {
  id: string;
  arc: string;
  region: 'Unova' | 'Postgame' | 'Johto';
  title: string;
  guidance: string;
  anchor: string;
  isDone: (ctx: {
    unovaBadgeMask: number;
    johtoBadgeMask: number;
    firstLeague: boolean;
    johtoLeague: boolean;
    activeFlags: Set<number>;
    workVars: Record<number, number>;
    rematchComplete: boolean;
  }) => boolean;
}

export const STORY_MILESTONES: ReadonlyArray<StoryMilestone> = [
  {
    id: 'st-u1',
    arc: 'Unova Badge 1',
    region: 'Unova',
    title: 'Choose Starter & Defeat Cheren (Aspertia Gym)',
    guidance:
      'Talk to Mom for Difficulty, meet Bianca on Aspertia Lookout, clear Floccesy Ranch, and earn the Basic Badge (Cap Lv 15).',
    anchor: 'ch-1',
    isDone: (c) => Boolean(c.unovaBadgeMask & 1),
  },
  {
    id: 'st-u2',
    arc: 'Unova Badge 2',
    region: 'Unova',
    title: 'Clear Virbank Complex & Defeat Roxie',
    guidance:
      'Train in Virbank Complex, challenge Virbank Gym for the Toxic Badge (Cap Lv 21), and take the ferry to Castelia City.',
    anchor: 'ch-2',
    isDone: (c) => Boolean(c.unovaBadgeMask & 2),
  },
  {
    id: 'st-u3',
    arc: 'Unova Badge 3',
    region: 'Unova',
    title: 'Clear Castelia Sewers & Defeat Burgh',
    guidance: 'Team up with Hugh in Castelia Sewers, unlock Castelia Garden, and earn the Insect Badge (Cap Lv 28).',
    anchor: 'ch-3',
    isDone: (c) => Boolean(c.unovaBadgeMask & 4),
  },
  {
    id: 'st-u4',
    arc: 'Unova Badge 4',
    region: 'Unova',
    title: 'Cross Route 4 & Defeat Elesa (Nimbasa Gym)',
    guidance: 'Battle Colress on Route 4, explore Desert Resort/Relic Castle, and earn the Bolt Badge (Cap Lv 34).',
    anchor: 'ch-4',
    isDone: (c) => Boolean(c.unovaBadgeMask & 8),
  },
  {
    id: 'st-u5',
    arc: 'Unova Badge 5',
    region: 'Unova',
    title: 'Defeat Clay & Clear PWT (Driftveil)',
    guidance: 'Cross Driftveil Drawbridge, visit Rood’s house for N’s Zorua, and earn the Quake Badge (Cap Lv 38).',
    anchor: 'ch-5',
    isDone: (c) => Boolean(c.unovaBadgeMask & 16),
  },
  {
    id: 'st-u6',
    arc: 'Unova Badge 6',
    region: 'Unova',
    title: 'Traverse Chargestone Cave & Defeat Skyla',
    guidance: 'Clear Driftveil Plasma Frigate, trek Route 6 & Chargestone Cave, and earn the Jet Badge (Cap Lv 45).',
    anchor: 'ch-6',
    isDone: (c) => Boolean(c.unovaBadgeMask & 32),
  },
  {
    id: 'st-u7',
    arc: 'Unova Badge 7',
    region: 'Unova',
    title: 'Fly to Lentimas & Defeat Drayden (Opelucid)',
    guidance:
      'Cross Reversal Mountain, Undella, Route 13 & Village Bridge to Opelucid City for the Legend Badge (Cap Lv 53).',
    anchor: 'ch-7',
    isDone: (c) => Boolean(c.unovaBadgeMask & 64),
  },
  {
    id: 'st-u8',
    arc: 'Unova Badge 8',
    region: 'Unova',
    title: 'Cross Marine Tube & Defeat Marlon (Humilau)',
    guidance: 'Repel Team Plasma in Opelucid, cross Undella Bay & Marine Tube, and earn the Wave Badge (Cap Lv 58).',
    anchor: 'ch-8',
    isDone: (c) => Boolean(c.unovaBadgeMask & 128),
  },
  {
    id: 'st-plasma',
    arc: 'Giant Chasm Finale',
    region: 'Unova',
    title: 'Board Plasma Frigate & Defeat Colress & Ghetsis',
    guidance:
      'Clear Seaside Cave, infiltrate Plasma Frigate on Route 21, and confront Kyurem & Ghetsis in Giant Chasm.',
    anchor: 'ch-9',
    isDone: (c) => c.activeFlags.has(0x3_75) || c.firstLeague,
  },
  {
    id: 'st-uleague',
    arc: 'Unova Pokémon League',
    region: 'Unova',
    title: 'Conquer Victory Road & Champion Iris',
    guidance:
      'Climb Victory Road, defeat the Unova Elite Four and Champion Iris (Cap Lv 74) to unlock Postgame & Johto.',
    anchor: 'ch-9',
    isDone: (c) => c.firstLeague,
  },
  {
    id: 'st-ncastle',
    arc: "Postgame · N's Castle",
    region: 'Postgame',
    title: "Visit N's Castle & Begin Johto Expedition",
    guidance: 'Speak to Cedric Juniper for the Super Rod, meet N in Victory Road ruins, and travel to Johto.',
    anchor: 'ch-10',
    isDone: (c) => (c.workVars[16_660] ?? 0) >= 2 || c.johtoBadgeMask > 0 || c.johtoLeague,
  },
  {
    id: 'st-j1',
    arc: 'Johto Badge 1',
    region: 'Johto',
    title: 'Clear Sprout Tower & Defeat Falkner (Violet City)',
    guidance:
      'Claim your Shiny Johto Starter in Elm’s Lab, defeat Elder Li in Sprout Tower, and earn the Zephyr Badge.',
    anchor: 'ch-11',
    isDone: (c) => Boolean(c.johtoBadgeMask & 1),
  },
  {
    id: 'st-j2',
    arc: 'Johto Badge 2',
    region: 'Johto',
    title: 'Clear Slowpoke Well & Defeat Bugsy (Azalea)',
    guidance: 'Stop Team Flare Admin Mable in Slowpoke Well and defeat Bugsy for the Hive Badge.',
    anchor: 'ch-11',
    isDone: (c) => Boolean(c.johtoBadgeMask & 2),
  },
  {
    id: 'st-j3',
    arc: 'Johto Badge 3',
    region: 'Johto',
    title: 'Defeat Whitney (Goldenrod Gym)',
    guidance: 'Traverse Ilex Forest to Goldenrod City and earn the Plain Badge.',
    anchor: 'ch-11',
    isDone: (c) => Boolean(c.johtoBadgeMask & 4),
  },
  {
    id: 'st-j4',
    arc: 'Johto Badge 4',
    region: 'Johto',
    title: 'Explore Burned Tower & Defeat Morty (Ecruteak)',
    guidance: 'Meet AZ & clear Team Rocket in Ecruteak, then defeat Morty for the Fog Badge.',
    anchor: 'ch-11',
    isDone: (c) => Boolean(c.johtoBadgeMask & 8),
  },
  {
    id: 'st-j5',
    arc: 'Johto Badge 5',
    region: 'Johto',
    title: 'Cross Whirl Islands & Defeat Chuck (Cianwood)',
    guidance: 'Surf Routes 40–41 to Cianwood City, collect the SecretPotion, and earn the Storm Badge.',
    anchor: 'ch-12',
    isDone: (c) => Boolean(c.johtoBadgeMask & 16),
  },
  {
    id: 'st-j6',
    arc: 'Johto Badge 6',
    region: 'Johto',
    title: 'Heal Amphy & Defeat Jasmine (Olivine Gym)',
    guidance: 'Climb Glitter Lighthouse, cure Amphy, and defeat Jasmine for the Mineral Badge.',
    anchor: 'ch-12',
    isDone: (c) => Boolean(c.johtoBadgeMask & 32),
  },
  {
    id: 'st-j7',
    arc: 'Johto Badge 7',
    region: 'Johto',
    title: 'Clear Team Flare Mahogany HQ & Defeat Pryce',
    guidance: 'Investigate Lake of Rage, defeat Xerosic & Aliana in Mahogany, and earn the Glacier Badge.',
    anchor: 'ch-12',
    isDone: (c) => Boolean(c.johtoBadgeMask & 64),
  },
  {
    id: 'st-j8',
    arc: 'Johto Badge 8',
    region: 'Johto',
    title: 'Clear Radio Tower Lysandre & Defeat Clair',
    guidance: 'Stop Lysandre in Goldenrod Radio Tower, traverse Ice Path, and earn the Rising Badge in Blackthorn.',
    anchor: 'ch-12',
    isDone: (c) => Boolean(c.johtoBadgeMask & 128),
  },
  {
    id: 'st-jleague',
    arc: 'Indigo Plateau League',
    region: 'Johto',
    title: 'Defeat Johto Elite Four & Champion Lance',
    guidance: 'Climb Johto Victory Road, defeat Silver, Will, Koga, Bruno, Karen, and Champion Lance.',
    anchor: 'ch-13',
    isDone: (c) => c.johtoLeague,
  },
  {
    id: 'st-rematch',
    arc: 'Postgame Mastery',
    region: 'Postgame',
    title: 'Conquer Unova League Rematch & Mt. Silver Red',
    guidance: 'Defeat the boosted Unova Elite Four + Iris Rematch and climb Mt. Silver Summit to challenge Red.',
    anchor: 'ch-13',
    isDone: (c) => c.rematchComplete && hasDefeatedRed(c.activeFlags),
  },
];

export function evaluateNextStoryObjective(ctx: {
  unovaBadgeMask: number;
  johtoBadgeMask: number;
  firstLeague: boolean;
  johtoLeague: boolean;
  activeFlags: Set<number>;
  workVars: Record<number, number>;
  rematchComplete: boolean;
}): { completed: number; total: number; current: StoryMilestone | null; upcoming: Array<StoryMilestone> } {
  const remaining = STORY_MILESTONES.filter((m) => !m.isDone(ctx));

  return {
    completed: STORY_MILESTONES.length - remaining.length,
    total: STORY_MILESTONES.length,
    current: remaining[0] || null,
    upcoming: remaining.slice(1, 4),
  };
}
