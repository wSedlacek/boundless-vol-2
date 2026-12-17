import { describe, expect, test } from 'bun:test';

import { encounterStatRange, movesAtLevel, staticChoices, staticLocation } from '../src/lib/static-encounters';

describe('movesAtLevel (static encounter loadout)', () => {
  const ls: Array<number>[] = [
    [1, 10],
    [1, 20],
    [1, 30],
    [1, 40],
    [8, 50],
    [15, 60],
    [20, 20], // Re-learn / re-slot of 20
    [50, 70],
  ];

  test('returns the most recent four moves at the encounter level', () => {
    expect(movesAtLevel(ls, 1)).toEqual([10, 20, 30, 40]);
    expect(movesAtLevel(ls, 15)).toEqual([30, 40, 50, 60]);
    expect(movesAtLevel(ls, 20)).toEqual([40, 50, 60, 20]);
    expect(movesAtLevel(ls, 50)).toEqual([50, 60, 20, 70]);
  });

  test('handles empty or missing learnsets', () => {
    expect(movesAtLevel([], 50)).toEqual([]);
    expect(movesAtLevel([].at(0), 50)).toEqual([]);
  });
});

test('static map markers preserve alternative levels and species, including shortened ROM names', () => {
  const names = { cobalion: 638, walkingwake: 1009, kyurem: 646 };

  expect(staticChoices('Static: Cobalion (Lv 50) / Cobalion (Lv 65)', names)).toEqual([
    { id: 638, level: 50 },
    { id: 638, level: 65 },
  ]);
  expect(staticChoices('Static: WalkngWake (Lv 72) / Kyurem (Lv 66)', names)).toEqual([
    { id: 1009, level: 72 },
    { id: 646, level: 66 },
  ]);
  expect(staticChoices('Static: Kyurem (Lv 66) / Kyurem (Lv 66)', names)).toHaveLength(1);
  expect(staticChoices('Foongus / Amoonguss Ambush', names)).toEqual([]);
  expect(
    staticLocation(
      '⭐ Lake of Rage  -  Static Lv 74||Lake of Rage (Lv 74)  -  Guaranteed Shiny Red Gyarados||#zone-1053',
    ),
  ).toEqual({ zone: 'Lake of Rage', level: 74, hint: 'Guaranteed Shiny Red Gyarados' });
});

test('wild stats use encounter level with no EV investment', () => {
  expect(encounterStatRange(112, 25, true)).toEqual([91, 98]);
  expect(encounterStatRange(65, 25, false)).toEqual([33, 49]);
});
