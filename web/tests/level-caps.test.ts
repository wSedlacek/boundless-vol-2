import { describe, expect, it } from 'bun:test';
import { LEVEL_CAP_ROWS, activeCapIndex, capFor } from '../src/lib/level-caps-data';

describe('level-caps-data', () => {
  it('has Unova → Johto → Postgame rows with Challenge above Normal', () => {
    expect(LEVEL_CAP_ROWS.length).toBeGreaterThanOrEqual(20);
    expect(LEVEL_CAP_ROWS[0]?.region).toBe('Unova');
    expect(LEVEL_CAP_ROWS.at(-1)?.id).toBe('p-red');

    for (const row of LEVEL_CAP_ROWS) {
      expect(row.challenge).toBeGreaterThanOrEqual(row.normal);
      expect(capFor(row, 'easy')).toBeNull();
      expect(capFor(row, 'normal')).toBe(row.normal);
      expect(capFor(row, 'challenge')).toBe(row.challenge);
    }
  });

  it('tracks the active Edge EXP cap from badge and league progress', () => {
    expect(
      activeCapIndex({
        unovaBadgeMask: 0,
        johtoBadgeMask: 0,
        ghetsisDefeated: false,
        firstLeague: false,
        johtoVictoryRoadDone: false,
        johtoLeague: false,
        redDefeated: false,
      }),
    ).toBe(0);

    expect(
      activeCapIndex({
        unovaBadgeMask: 0xff,
        johtoBadgeMask: 0,
        ghetsisDefeated: false,
        firstLeague: false,
        johtoVictoryRoadDone: false,
        johtoLeague: false,
        redDefeated: false,
      }),
    ).toBe(LEVEL_CAP_ROWS.findIndex((r) => r.id === 'u-ghetsis'));

    expect(
      activeCapIndex({
        unovaBadgeMask: 0xff,
        johtoBadgeMask: 0,
        ghetsisDefeated: true,
        firstLeague: true,
        johtoVictoryRoadDone: false,
        johtoLeague: false,
        redDefeated: false,
      }),
    ).toBe(LEVEL_CAP_ROWS.findIndex((r) => r.id === 'j-0'));

    expect(
      activeCapIndex({
        unovaBadgeMask: 0xff,
        johtoBadgeMask: 0xff,
        ghetsisDefeated: true,
        firstLeague: true,
        johtoVictoryRoadDone: true,
        johtoLeague: true,
        redDefeated: false,
      }),
    ).toBe(LEVEL_CAP_ROWS.findIndex((r) => r.id === 'p-red'));

    expect(
      activeCapIndex({
        unovaBadgeMask: 0xff,
        johtoBadgeMask: 0xff,
        ghetsisDefeated: true,
        firstLeague: true,
        johtoVictoryRoadDone: true,
        johtoLeague: true,
        redDefeated: true,
      }),
    ).toBe(-1);
  });
});

import { trainerLevel, trainerStages } from '../src/lib/level-caps-data';

describe('Redux party scaling', () => {
  it('preserves party gaps for all ten Act II Gym orders and all difficulties', () => {
    const west: [number, number][] = [
      [1086, 72],
      [1108, 74],
      [1141, 78],
    ];
    const east: [[number, number], [number, number]] = [
      [1153, 76],
      [1213, 80],
    ];
    for (let i = 0; i < 4; i++)
      for (let j = i + 1; j < 5; j++) {
        const route = [...west];
        route.splice(i, 0, east[0]);
        route.splice(j, 0, east[1]);
        route.forEach(([tid, ace], slot) => {
          for (const mode of ['easy', 'normal', 'challenge'] as const) {
            const stage = 'j-' + (slot + 3);
            const expected = 72 + 2 * slot + (mode === 'easy' ? -4 : mode === 'challenge' ? 4 : 0);
            expect(trainerLevel(tid, ace, 4, mode, stage)).toBe(expected);
            expect(trainerLevel(tid - 1, ace - 2, 4, mode, stage)).toBe(expected - 2);
          }
        });
      }
  });
  it('scales Silver and Route 44, clamps Tower bosses and leaves unrelated trainers alone', () => {
    expect(trainerLevel(1244, 80, 4, 'normal', 'j-3')).toBe(72);
    expect(trainerLevel(1023, 77, 4, 'normal', 'j-3')).toBe(71);
    for (const id of [183, 202, 504, 505]) {
      expect(trainerLevel(id, 85, 4, 'normal', 'j-3')).toBe(72);
      expect(trainerLevel(id, 85, 4, 'challenge', 'j-3')).toBe(76);
      expect(trainerLevel(id, 85, 4, 'easy', 'j-3')).toBe(81);
      expect(trainerLevel(id, 85, 4, 'normal', 'clear')).toBe(85);
    }
    expect(trainerStages(203, 'normal')).toEqual([]);
  });
});
