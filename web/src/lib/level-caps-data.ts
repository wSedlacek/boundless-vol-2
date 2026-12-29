import type { GuideEdition } from './state.svelte';
import type { UnwrittenSaveSummary } from './profile/save-parser';
/**
 * Vol. II Edge EXP caps mirroring `src/difficulty_rules.c` (`kUnovaVol2`, `kJohtoVol2Caps`).
 * Easy has caps OFF; Normal/Challenge share the player cap (Lv 100 after Red).
 */
export type CapDifficulty = 'easy' | 'normal' | 'challenge';

export interface LevelCapRow {
  id: string;
  region: 'Act 1 Unova' | 'Unova' | 'Johto' | 'Kanto' | 'Sinnoh' | 'Postgame';
  label: string;
  normal: number;
  challenge: number;
  normalAce: number;
  challengeAce: number;
}

/** Unwritten Act I (BW1 Prologue) Edge EXP caps mirroring `unwritten_campaign.c` (`kBw1BadgeCaps`). */
export const UNWRITTEN_BW1_LEVEL_CAP_ROWS: ReadonlyArray<LevelCapRow> = [
  {
    id: 'bw1-striaton',
    region: 'Act 1 Unova',
    label: 'Striaton Trio',
    normal: 15,
    challenge: 15,
    normalAce: 15,
    challengeAce: 16,
  },
  {
    id: 'bw1-lenora',
    region: 'Act 1 Unova',
    label: 'Lenora',
    normal: 21,
    challenge: 21,
    normalAce: 21,
    challengeAce: 22,
  },
  {
    id: 'bw1-burgh',
    region: 'Act 1 Unova',
    label: 'Burgh',
    normal: 25,
    challenge: 25,
    normalAce: 26,
    challengeAce: 27,
  },
  {
    id: 'bw1-elesa',
    region: 'Act 1 Unova',
    label: 'Elesa',
    normal: 30,
    challenge: 30,
    normalAce: 31,
    challengeAce: 32,
  },
  { id: 'bw1-clay', region: 'Act 1 Unova', label: 'Clay', normal: 35, challenge: 35, normalAce: 36, challengeAce: 38 },
  {
    id: 'bw1-skyla',
    region: 'Act 1 Unova',
    label: 'Skyla',
    normal: 40,
    challenge: 40,
    normalAce: 41,
    challengeAce: 43,
  },
  {
    id: 'bw1-brycen',
    region: 'Act 1 Unova',
    label: 'Brycen',
    normal: 44,
    challenge: 44,
    normalAce: 45,
    challengeAce: 47,
  },
  {
    id: 'bw1-drayden',
    region: 'Act 1 Unova',
    label: 'Drayden / Iris',
    normal: 48,
    challenge: 48,
    normalAce: 49,
    challengeAce: 51,
  },
  {
    id: 'bw1-e4',
    region: 'Act 1 Unova',
    label: 'Act 1 Elite Four',
    normal: 55,
    challenge: 55,
    normalAce: 56,
    challengeAce: 58,
  },
  {
    id: 'bw1-climax',
    region: 'Act 1 Unova',
    label: 'King N & Ghetsis',
    normal: 58,
    challenge: 58,
    normalAce: 59,
    challengeAce: 61,
  },
];

export const LEVEL_CAP_ROWS: ReadonlyArray<LevelCapRow> = [
  { id: 'u-cheren', region: 'Unova', label: 'Cheren', normal: 13, challenge: 13, normalAce: 14, challengeAce: 14 },
  { id: 'u-roxie', region: 'Unova', label: 'Roxie', normal: 18, challenge: 18, normalAce: 19, challengeAce: 19 },
  { id: 'u-burgh', region: 'Unova', label: 'Burgh', normal: 24, challenge: 24, normalAce: 25, challengeAce: 26 },
  { id: 'u-elesa', region: 'Unova', label: 'Elesa', normal: 30, challenge: 30, normalAce: 31, challengeAce: 32 },
  { id: 'u-clay', region: 'Unova', label: 'Clay', normal: 35, challenge: 35, normalAce: 36, challengeAce: 38 },
  { id: 'u-skyla', region: 'Unova', label: 'Skyla', normal: 41, challenge: 41, normalAce: 42, challengeAce: 44 },
  { id: 'u-drayden', region: 'Unova', label: 'Drayden', normal: 47, challenge: 47, normalAce: 48, challengeAce: 51 },
  { id: 'u-marlon', region: 'Unova', label: 'Marlon', normal: 52, challenge: 52, normalAce: 53, challengeAce: 56 },
  {
    id: 'u-ghetsis',
    region: 'Unova',
    label: 'Colress & Ghetsis',
    normal: 57,
    challenge: 57,
    normalAce: 58,
    challengeAce: 61,
  },
  {
    id: 'u-league',
    region: 'Unova',
    label: 'Elite Four & Iris',
    normal: 62,
    challenge: 62,
    normalAce: 63,
    challengeAce: 66,
  },
  // Johto caps scale with badge count (any gym order), not a fixed leader
  { id: 'j-0', region: 'Johto', label: 'Gym 1 (0 badges)', normal: 66, challenge: 66, normalAce: 67, challengeAce: 70 },
  { id: 'j-1', region: 'Johto', label: 'Gym 2 (1 badge)', normal: 68, challenge: 68, normalAce: 69, challengeAce: 72 },
  { id: 'j-2', region: 'Johto', label: 'Gym 3 (2 badges)', normal: 70, challenge: 70, normalAce: 71, challengeAce: 74 },
  { id: 'j-3', region: 'Johto', label: 'Gym 4 (3 badges)', normal: 72, challenge: 72, normalAce: 73, challengeAce: 76 },
  { id: 'j-4', region: 'Johto', label: 'Gym 5 (4 badges)', normal: 74, challenge: 74, normalAce: 75, challengeAce: 78 },
  { id: 'j-5', region: 'Johto', label: 'Gym 6 (5 badges)', normal: 76, challenge: 76, normalAce: 77, challengeAce: 80 },
  { id: 'j-6', region: 'Johto', label: 'Gym 7 (6 badges)', normal: 78, challenge: 78, normalAce: 79, challengeAce: 82 },
  { id: 'j-7', region: 'Johto', label: 'Gym 8 (7 badges)', normal: 80, challenge: 80, normalAce: 81, challengeAce: 84 },
  {
    id: 'j-vr',
    region: 'Johto',
    label: 'Victory Road (8 badges)',
    normal: 87,
    challenge: 87,
    normalAce: 88,
    challengeAce: 91,
  },
  {
    id: 'j-league',
    region: 'Johto',
    label: 'Elite Four & Lance',
    normal: 90,
    challenge: 90,
    normalAce: 91,
    challengeAce: 94,
  },
  {
    id: 'p-red',
    region: 'Postgame',
    label: 'Mt. Silver Red',
    normal: 95,
    challenge: 95,
    normalAce: 96,
    challengeAce: 99,
  },
];

/** Unwritten Act III (Fresh-Start Eastern Unova Prologue, Mainland-First Johto & Convergence) caps. */
export const UNWRITTEN_ACT3_LEVEL_CAP_ROWS: ReadonlyArray<LevelCapRow> = [
  {
    id: 'v3-prologue',
    region: 'Johto',
    label: 'Eastern Unova Prologue',
    normal: 18,
    challenge: 18,
    normalAce: 19,
    challengeAce: 20,
  },
  {
    id: 'v3-morty',
    region: 'Johto',
    label: 'Morty (Ecruteak)',
    normal: 24,
    challenge: 24,
    normalAce: 25,
    challengeAce: 26,
  },
  {
    id: 'v3-chuck',
    region: 'Johto',
    label: 'Chuck (Cianwood)',
    normal: 29,
    challenge: 29,
    normalAce: 30,
    challengeAce: 31,
  },
  {
    id: 'v3-jasmine',
    region: 'Johto',
    label: 'Jasmine (Olivine)',
    normal: 34,
    challenge: 34,
    normalAce: 35,
    challengeAce: 37,
  },
  {
    id: 'v3-falkner',
    region: 'Johto',
    label: 'Falkner (Violet)',
    normal: 39,
    challenge: 39,
    normalAce: 40,
    challengeAce: 42,
  },
  {
    id: 'v3-bugsy',
    region: 'Johto',
    label: 'Bugsy (Azalea)',
    normal: 44,
    challenge: 44,
    normalAce: 45,
    challengeAce: 47,
  },
  {
    id: 'v3-whitney',
    region: 'Johto',
    label: 'Whitney (Goldenrod)',
    normal: 49,
    challenge: 49,
    normalAce: 50,
    challengeAce: 52,
  },
  {
    id: 'v3-pryce',
    region: 'Johto',
    label: 'Pryce (Mahogany)',
    normal: 54,
    challenge: 54,
    normalAce: 55,
    challengeAce: 57,
  },
  {
    id: 'v3-clair',
    region: 'Johto',
    label: 'Clair & Ilex Siege',
    normal: 59,
    challenge: 59,
    normalAce: 60,
    challengeAce: 62,
  },
  {
    id: 'v3-return1',
    region: 'Johto',
    label: 'Return #1 (Giant Chasm)',
    normal: 62,
    challenge: 62,
    normalAce: 63,
    challengeAce: 65,
  },
];

/** Unwritten Post Game ladder across all three acts. */
export const UNWRITTEN_POSTGAME_LEVEL_CAP_ROWS: ReadonlyArray<LevelCapRow> = [
  {
    id: 'v3-pg-iris',
    region: 'Postgame',
    label: 'Unova League & Iris (Act II)',
    normal: 67,
    challenge: 67,
    normalAce: 68,
    challengeAce: 71,
  },
  {
    id: 'v3-pg-alder',
    region: 'Postgame',
    label: 'Eastern Unova & Alder (Act I)',
    normal: 75,
    challenge: 75,
    normalAce: 76,
    challengeAce: 78,
  },
  {
    id: 'v3-pg-jvr',
    region: 'Postgame',
    label: 'Johto Victory Road (Act III)',
    normal: 82,
    challenge: 82,
    normalAce: 83,
    challengeAce: 86,
  },
  {
    id: 'v3-pg-lance',
    region: 'Postgame',
    label: 'Indigo Plateau & Lance (Act III)',
    normal: 86,
    challenge: 86,
    normalAce: 87,
    challengeAce: 90,
  },
  {
    id: 'p-red',
    region: 'Postgame',
    label: 'Mt. Silver Red (Act III)',
    normal: 95,
    challenge: 95,
    normalAce: 96,
    challengeAce: 99,
  },
];

/** Connected Kanto Post Game Gym Leader caps. */
export const UNWRITTEN_KANTO_LEVEL_CAP_ROWS: ReadonlyArray<LevelCapRow> = [
  {
    id: 'v3-kanto-7',
    region: 'Kanto',
    label: 'Kanto Gyms 1–7 (Brock to Blaine)',
    normal: 67,
    challenge: 67,
    normalAce: 67,
    challengeAce: 70,
  },
  {
    id: 'v3-kanto-blue',
    region: 'Kanto',
    label: 'Viridian Gym Blue',
    normal: 75,
    challenge: 75,
    normalAce: 75,
    challengeAce: 78,
  },
];

/** Sinnoh (Platinum Reforged) fresh 8-badge progression caps. */
export const UNWRITTEN_SINNOH_LEVEL_CAP_ROWS: ReadonlyArray<LevelCapRow> = [
  {
    id: 'sn-roark',
    region: 'Sinnoh',
    label: 'Roark (Oreburgh)',
    normal: 14,
    challenge: 14,
    normalAce: 14,
    challengeAce: 15,
  },
  {
    id: 'sn-gardenia',
    region: 'Sinnoh',
    label: 'Gardenia (Eterna)',
    normal: 22,
    challenge: 22,
    normalAce: 22,
    challengeAce: 23,
  },
  {
    id: 'sn-fantina',
    region: 'Sinnoh',
    label: 'Fantina (Hearthome)',
    normal: 26,
    challenge: 26,
    normalAce: 26,
    challengeAce: 27,
  },
  {
    id: 'sn-maylene',
    region: 'Sinnoh',
    label: 'Maylene (Veilstone)',
    normal: 32,
    challenge: 32,
    normalAce: 32,
    challengeAce: 33,
  },
  {
    id: 'sn-wake',
    region: 'Sinnoh',
    label: 'Crasher Wake (Pastoria)',
    normal: 37,
    challenge: 37,
    normalAce: 37,
    challengeAce: 38,
  },
  {
    id: 'sn-byron',
    region: 'Sinnoh',
    label: 'Byron (Canalave)',
    normal: 41,
    challenge: 41,
    normalAce: 41,
    challengeAce: 42,
  },
  {
    id: 'sn-candice',
    region: 'Sinnoh',
    label: 'Candice (Snowpoint)',
    normal: 44,
    challenge: 44,
    normalAce: 44,
    challengeAce: 45,
  },
  {
    id: 'sn-volkner',
    region: 'Sinnoh',
    label: 'Volkner (Sunyshore)',
    normal: 50,
    challenge: 50,
    normalAce: 50,
    challengeAce: 51,
  },
  {
    id: 'sn-cynthia',
    region: 'Sinnoh',
    label: 'Sinnoh League & Cynthia',
    normal: 62,
    challenge: 62,
    normalAce: 62,
    challengeAce: 64,
  },
];

export function capFor(row: LevelCapRow, diff: CapDifficulty): number | null {
  if (diff === 'easy') {
    return null;
  }

  return diff === 'challenge' ? row.challenge : row.normal;
}

/** Index of the active cap row given badge masks + league flags, or -1 once Red is beaten. */
export const UNWRITTEN_ACT2_LEVEL_CAP_ROWS = LEVEL_CAP_ROWS.slice(0, 9);
const trilogyCaps: ReadonlyArray<LevelCapRow> = [
  ...UNWRITTEN_BW1_LEVEL_CAP_ROWS,
  ...UNWRITTEN_ACT2_LEVEL_CAP_ROWS,
  ...UNWRITTEN_ACT3_LEVEL_CAP_ROWS,
  ...UNWRITTEN_POSTGAME_LEVEL_CAP_ROWS,
  ...UNWRITTEN_KANTO_LEVEL_CAP_ROWS,
  ...UNWRITTEN_SINNOH_LEVEL_CAP_ROWS,
];

export function campaignCaps(
  _edition: GuideEdition,
  save:
    | Pick<UnwrittenSaveSummary, 'era' | 'bw1Completed' | 'bw1E4Cleared' | 'irisCleared' | 'campaignStage'>
    | null
    | undefined,
  firstBadges: number,
  laterIndex: number,
  johtoBadges?: number,
) {
  if (laterIndex < 0) {
    return { rows: trilogyCaps, index: -1 };
  }
  const stage = save?.campaignStage;
  if (save?.era === 'bw1' && !save.bw1Completed) {
    const index = firstBadges < 8 ? firstBadges : save.bw1E4Cleared ? 9 : 8;
    return { rows: trilogyCaps, index };
  }
  if (!save && laterIndex === 0) {
    const index = firstBadges < 8 ? firstBadges : 8;
    return { rows: trilogyCaps, index };
  }
  if (save?.era === 'bw1' && save.bw1Completed) {
    const targetId = save.irisCleared || (stage !== undefined && stage >= 6) ? 'v3-pg-alder' : 'u-cheren';
    return { rows: trilogyCaps, index: trilogyCaps.findIndex((row) => row.id === targetId) };
  }
  const act2Offset = UNWRITTEN_BW1_LEVEL_CAP_ROWS.length;
  const act3Offset = act2Offset + UNWRITTEN_ACT2_LEVEL_CAP_ROWS.length;
  // Mirror unwritten_compute_act3_level_cap() when campaignStage is present on the save.
  if (stage === 2) {
    return { rows: trilogyCaps, index: act3Offset };
  }
  if (stage === 3 || stage === 4) {
    const jb =
      johtoBadges !== undefined
        ? johtoBadges
        : laterIndex >= 10 && laterIndex <= 17
          ? laterIndex - 10
          : laterIndex >= 18
            ? 8
            : 0;
    if (jb < 8) {
      return { rows: trilogyCaps, index: act3Offset + 1 + jb };
    }
    return { rows: trilogyCaps, index: trilogyCaps.findIndex((row) => row.id === 'v3-return1') };
  }
  if (stage === 5) {
    return { rows: trilogyCaps, index: trilogyCaps.findIndex((row) => row.id === 'v3-pg-iris') };
  }
  if (stage !== undefined && stage >= 6) {
    if (laterIndex === 18) {
      return { rows: trilogyCaps, index: trilogyCaps.findIndex((row) => row.id === 'v3-pg-jvr') };
    }
    if (laterIndex === 19) {
      return { rows: trilogyCaps, index: trilogyCaps.findIndex((row) => row.id === 'v3-pg-lance') };
    }
    if (laterIndex >= 20) {
      return { rows: trilogyCaps, index: trilogyCaps.findIndex((row) => row.id === 'p-red') };
    }
    const targetId = save?.irisCleared ? 'v3-pg-jvr' : 'v3-pg-iris';
    return { rows: trilogyCaps, index: trilogyCaps.findIndex((row) => row.id === targetId) };
  }
  if (laterIndex < UNWRITTEN_ACT2_LEVEL_CAP_ROWS.length) {
    return { rows: trilogyCaps, index: act2Offset + laterIndex };
  }
  if (laterIndex === 9) {
    return { rows: trilogyCaps, index: trilogyCaps.findIndex((row) => row.id === 'v3-pg-iris') };
  }
  if (laterIndex >= 10 && laterIndex <= 17) {
    // Johto badge stages 0..7 map to Morty (1) .. Clair (8) inside UNWRITTEN_ACT3_LEVEL_CAP_ROWS
    return { rows: trilogyCaps, index: act3Offset + 1 + (laterIndex - 10) };
  }
  if (laterIndex === 18) {
    return { rows: trilogyCaps, index: trilogyCaps.findIndex((row) => row.id === 'v3-pg-jvr') };
  }
  if (laterIndex === 19) {
    return { rows: trilogyCaps, index: trilogyCaps.findIndex((row) => row.id === 'v3-pg-lance') };
  }
  return { rows: trilogyCaps, index: trilogyCaps.findIndex((row) => row.id === 'p-red') };
}

export function activeCapIndex(p: {
  unovaBadgeMask: number;
  johtoBadgeMask: number;
  ghetsisDefeated: boolean;
  firstLeague: boolean;
  johtoVictoryRoadDone: boolean;
  johtoLeague: boolean;
  redDefeated: boolean;
}): number {
  const ids = LEVEL_CAP_ROWS.map((r) => r.id);

  if (p.redDefeated) {
    return -1;
  }

  if (p.johtoLeague) {
    return ids.indexOf('p-red');
  }

  if (p.firstLeague) {
    let jb = 0;

    for (let b = 0; b < 8; b++) {
      if (p.johtoBadgeMask & (1 << b)) {
        jb++;
      }
    }

    if (jb < 8) {
      return ids.indexOf(`j-${jb}`);
    }

    return ids.indexOf(p.johtoVictoryRoadDone ? 'j-league' : 'j-vr');
  }

  for (let b = 0; b < 8; b++) {
    if (!(p.unovaBadgeMask & (1 << b))) {
      return b;
    }
  }

  return ids.indexOf(p.ghetsisDefeated ? 'u-league' : 'u-ghetsis');
}

// Keep in sync with kAct2Gyms and the Black Tower clamp in difficulty_rules.c.
// The level delta applies to every party slot, preserving the gap from the ace.
const ACT_II_GROUPS: [number, number, number][] = [
  [1002, 1010, 72],
  [1016, 1016, 74],
  [1018, 1021, 74],
  [1023, 1027, 78],
  [1075, 1081, 72],
  [1084, 1103, 72],
  [1104, 1108, 74],
  [1109, 1112, 72],
  [1114, 1117, 72],
  [1118, 1136, 74],
  [1137, 1141, 78],
  [1142, 1147, 74],
  [1148, 1185, 76],
  [1205, 1234, 80],
  [1240, 1241, 76],
  [1244, 1251, 80],
  [1256, 1259, 76],
  [1263, 1266, 76],
];

// Challenge Mode inline party IDs for Johto Act II Gym Leaders (Falkner, Bugsy, Pryce, Whitney, Clair) to base Normal TID.
const ACT_II_CHALLENGE_BASE_TID: Record<number, number> = {
  936: 1086,
  937: 1108,
  938: 1153,
  939: 1141,
  940: 1213,
};

const DIFF_DELTA_SIGN: Readonly<Record<CapDifficulty, number>> = {
  easy: -1,
  normal: 0,
  challenge: 1,
};

export function canonicalTrainerId(tid: number): number {
  return ACT_II_CHALLENGE_BASE_TID[tid] ?? tid;
}

export function trainerStages(tid: number, mode: CapDifficulty) {
  const effTid = ACT_II_CHALLENGE_BASE_TID[tid] ?? tid;
  const tower = (effTid >= 183 && effTid <= 202) || effTid === 504 || effTid === 505;
  if (tower && mode !== 'easy') {
    return [
      ...LEVEL_CAP_ROWS.filter((r) => r.region !== 'Unova'),
      { id: 'clear', label: 'After Red', normal: 100, challenge: 100, normalAce: 100, challengeAce: 100 },
    ];
  }
  return ACT_II_GROUPS.some(([lo, hi]) => effTid >= lo && effTid <= hi)
    ? LEVEL_CAP_ROWS.filter((r) => /^j-[3-7]$/.test(r.id))
    : [];
}

export function trainerLevel(tid: number, level: number, delta: number, mode: CapDifficulty, stage = '') {
  const effTid = ACT_II_CHALLENGE_BASE_TID[tid] ?? tid;
  const base = level + DIFF_DELTA_SIGN[mode] * delta;
  const row = trainerStages(tid, mode).find((r) => r.id === stage);
  const group = ACT_II_GROUPS.find(([lo, hi]) => effTid >= lo && effTid <= hi);
  const scaled = !row
    ? base
    : group
      ? base + row.normal - group[2]
      : Math.min(base, mode === 'challenge' ? Math.min(100, row.challenge + 4) : row.normal);
  return Math.max(1, Math.min(100, scaled));
}

export function unwrittenAdjustedLevel(baseLevel: number, diff: CapDifficulty): number {
  if (diff === 'easy') {
    return Math.max(5, baseLevel - 2);
  }
  if (diff === 'challenge') {
    return Math.min(100, baseLevel + (baseLevel >= 48 ? 2 : 1));
  }
  return baseLevel;
}
