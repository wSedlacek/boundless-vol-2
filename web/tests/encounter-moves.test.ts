import { describe, expect, test } from 'bun:test';

/** Mirrors guide-engine.js movesAtLevel — last 4 unique level-up moves at or below lv. */
function movesAtLevel(ls: Array<[number, number, number?]>, lv: number): number[] {
  const cap = Math.max(1, Number(lv) || 1);
  const ids = (ls || [])
    .filter((x) => Number(x[0]) <= cap && Number(x[1]) > 0)
    .map((x) => Number(x[1]));
  const stack: number[] = [];
  for (const mid of ids) {
    const at = stack.indexOf(mid);
    if (at >= 0) stack.splice(at, 1);
    stack.push(mid);
    if (stack.length > 4) stack.shift();
  }
  return stack;
}

describe('movesAtLevel (static encounter loadout)', () => {
  const ls: Array<[number, number, number?]> = [
    [1, 10],
    [1, 20],
    [1, 30],
    [1, 40],
    [8, 50],
    [15, 60],
    [20, 20], // re-learn / re-slot of 20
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
    expect(movesAtLevel(null as any, 50)).toEqual([]);
  });
});
