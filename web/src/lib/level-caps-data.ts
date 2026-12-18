/**
 * Redux Edge EXP Level Caps by Difficulty Mode, mirroring `src/difficulty_rules.c`
 * (`kUnovaRedux`, `kJohtoReduxCaps`, Challenge zone offsets) and docs/FEATURE_CATALOG.md.
 * Easy Mode has caps OFF; Lv 100 after Red in every mode.
 */
export type CapDifficulty = 'easy' | 'normal' | 'challenge';

export interface LevelCapRow {
  id: string;
  region: 'Unova' | 'Johto' | 'Postgame';
  label: string;
  normal: number;
  challenge: number;
}

export const LEVEL_CAP_ROWS: ReadonlyArray<LevelCapRow> = [
  { id: 'u-cheren', region: 'Unova', label: 'Cheren', normal: 13, challenge: 14 },
  { id: 'u-roxie', region: 'Unova', label: 'Roxie', normal: 18, challenge: 19 },
  { id: 'u-burgh', region: 'Unova', label: 'Burgh', normal: 24, challenge: 26 },
  { id: 'u-elesa', region: 'Unova', label: 'Elesa', normal: 30, challenge: 32 },
  { id: 'u-clay', region: 'Unova', label: 'Clay', normal: 35, challenge: 38 },
  { id: 'u-skyla', region: 'Unova', label: 'Skyla', normal: 41, challenge: 44 },
  { id: 'u-drayden', region: 'Unova', label: 'Drayden', normal: 47, challenge: 51 },
  { id: 'u-marlon', region: 'Unova', label: 'Marlon', normal: 52, challenge: 56 },
  { id: 'u-ghetsis', region: 'Unova', label: 'Colress & Ghetsis', normal: 57, challenge: 61 },
  { id: 'u-league', region: 'Unova', label: 'Elite Four & Iris', normal: 62, challenge: 66 },
  // Johto caps scale with badge count (any gym order), not a fixed leader
  { id: 'j-0', region: 'Johto', label: 'Gym 1 (0 badges)', normal: 66, challenge: 70 },
  { id: 'j-1', region: 'Johto', label: 'Gym 2 (1 badge)', normal: 68, challenge: 72 },
  { id: 'j-2', region: 'Johto', label: 'Gym 3 (2 badges)', normal: 70, challenge: 74 },
  { id: 'j-3', region: 'Johto', label: 'Gym 4 (3 badges)', normal: 72, challenge: 76 },
  { id: 'j-4', region: 'Johto', label: 'Gym 5 (4 badges)', normal: 74, challenge: 78 },
  { id: 'j-5', region: 'Johto', label: 'Gym 6 (5 badges)', normal: 76, challenge: 80 },
  { id: 'j-6', region: 'Johto', label: 'Gym 7 (6 badges)', normal: 78, challenge: 82 },
  { id: 'j-7', region: 'Johto', label: 'Gym 8 (7 badges)', normal: 80, challenge: 84 },
  { id: 'j-vr', region: 'Johto', label: 'Victory Road (8 badges)', normal: 87, challenge: 91 },
  { id: 'j-league', region: 'Johto', label: 'Elite Four & Lance', normal: 90, challenge: 94 },
  { id: 'p-red', region: 'Postgame', label: 'Mt. Silver Red', normal: 95, challenge: 99 },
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
  [1023, 1027, 78],
  [1084, 1086, 72],
  [1104, 1108, 74],
  [1137, 1141, 78],
  [1148, 1153, 76],
  [1208, 1213, 80],
  [1244, 1244, 80],
];

export function trainerStages(tid: number, mode: CapDifficulty) {
  const tower = (tid >= 183 && tid <= 202) || tid === 504 || tid === 505;
  if (tower && mode !== 'easy')
    return [
      ...LEVEL_CAP_ROWS.filter((r) => r.region !== 'Unova'),
      { id: 'clear', label: 'After Red', normal: 100, challenge: 100 },
    ];
  return ACT_II_GROUPS.some(([lo, hi]) => tid >= lo && tid <= hi)
    ? LEVEL_CAP_ROWS.filter((r) => /^j-[3-7]$/.test(r.id))
    : [];
}

export function trainerLevel(tid: number, level: number, delta: number, mode: CapDifficulty, stage = '') {
  const base = level + (mode === 'challenge' ? delta : mode === 'easy' ? -delta : 0);
  const row = trainerStages(tid, mode).find((r) => r.id === stage);
  const group = ACT_II_GROUPS.find(([lo, hi]) => tid >= lo && tid <= hi);
  const scaled = !row
    ? base
    : group
      ? base + row.normal - group[2]
      : Math.min(base, mode === 'challenge' ? row.challenge : row.normal);
  return Math.max(1, Math.min(100, scaled));
}
