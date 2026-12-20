/**
 * Redux Edge EXP Level Caps by Difficulty Mode, mirroring `src/difficulty_rules.c`
 * (`kUnovaRedux`, `kJohtoReduxCaps`) and docs/FEATURE_CATALOG.md.
 * Easy Mode has caps OFF; Normal and Challenge share the exact same player cap so
 * boss Ace (+1 Normal) and native Challenge (+1..+4) bonus levels stay active above you.
 * Lv 100 after Red in every mode.
 */
export type CapDifficulty = 'easy' | 'normal' | 'challenge';

export interface LevelCapRow {
  id: string;
  region: 'Unova' | 'Johto' | 'Postgame';
  label: string;
  normal: number;
  challenge: number;
  normalAce: number;
  challengeAce: number;
}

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

export function capFor(row: LevelCapRow, diff: CapDifficulty): number | null {
  if (diff === 'easy') {
    return null;
  }

  return diff === 'challenge' ? row.challenge : row.normal;
}

/** Index of the active cap row given badge masks + league flags, or -1 once Red is beaten. */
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

// Challenge Mode inline party IDs for Johto Act II Gym Leaders -> their base Normal trainer ID.
const ACT_II_CHALLENGE_BASE_TID: Record<number, number> = {
  936: 1086, // Falkner
  937: 1108, // Bugsy
  938: 1153, // Pryce
  939: 1141, // Whitney
  940: 1213, // Clair
};

export function canonicalTrainerId(tid: number): number {
  return ACT_II_CHALLENGE_BASE_TID[tid] ?? tid;
}

export function trainerStages(tid: number, mode: CapDifficulty) {
  const effTid = ACT_II_CHALLENGE_BASE_TID[tid] ?? tid;
  const tower = (effTid >= 183 && effTid <= 202) || effTid === 504 || effTid === 505;
  if (tower && mode !== 'easy')
    return [
      ...LEVEL_CAP_ROWS.filter((r) => r.region !== 'Unova'),
      { id: 'clear', label: 'After Red', normal: 100, challenge: 100, normalAce: 100, challengeAce: 100 },
    ];
  return ACT_II_GROUPS.some(([lo, hi]) => effTid >= lo && effTid <= hi)
    ? LEVEL_CAP_ROWS.filter((r) => /^j-[3-7]$/.test(r.id))
    : [];
}

export function trainerLevel(tid: number, level: number, delta: number, mode: CapDifficulty, stage = '') {
  const effTid = ACT_II_CHALLENGE_BASE_TID[tid] ?? tid;
  const base = level + (mode === 'challenge' ? delta : mode === 'easy' ? -delta : 0);
  const row = trainerStages(tid, mode).find((r) => r.id === stage);
  const group = ACT_II_GROUPS.find(([lo, hi]) => effTid >= lo && effTid <= hi);
  const scaled = !row
    ? base
    : group
      ? base + row.normal - group[2]
      : Math.min(base, mode === 'challenge' ? Math.min(100, row.challenge + 4) : row.normal);
  return Math.max(1, Math.min(100, scaled));
}
