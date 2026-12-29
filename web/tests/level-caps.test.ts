import { describe, expect, it } from 'bun:test';
import { LEVEL_CAP_ROWS, activeCapIndex, campaignCaps, capFor } from '../src/lib/level-caps-data';

function current({ rows, index }: ReturnType<typeof campaignCaps>) {
  return rows[index]?.normal;
}

describe('level-caps-data', () => {
  it('follows the active campaign through Act I, Act II Fracture, Act III Johto, and unified postgame', () => {
    const actOne = { era: 'bw1', bw1Completed: false, bw1E4Cleared: false } as const;
    expect(current(campaignCaps('unwritten', null, 0, 0))).toBe(15);
    expect(current(campaignCaps('unwritten', actOne, 8, 0))).toBe(55);
    expect(current(campaignCaps('unwritten', { ...actOne, bw1E4Cleared: true }, 8, 0))).toBe(58);
    expect(current(campaignCaps('unwritten', { ...actOne, bw1Completed: true }, 8, 0))).toBe(13);
    expect(current(campaignCaps('unwritten', { ...actOne, bw1Completed: true, irisCleared: true }, 8, 0))).toBe(75);
    expect(current(campaignCaps('unwritten', { ...actOne, era: 'bw2' }, 8, 0))).toBe(13);
    expect(current(campaignCaps('unwritten', { ...actOne, era: 'bw2' }, 8, 9))).toBe(67);
    expect(current(campaignCaps('unwritten', { ...actOne, era: 'bw2' }, 8, 10))).toBe(24);
    expect(current(campaignCaps('unwritten', { ...actOne, era: 'bw2' }, 8, 17))).toBe(59);
    expect(current(campaignCaps('unwritten', { ...actOne, era: 'bw2' }, 8, 19))).toBe(86);
    expect(current(campaignCaps('unwritten', { ...actOne, era: 'bw2' }, 8, 20))).toBe(95);
    // Act III campaignStage progression mirrors unwritten_compute_act3_level_cap()
    expect(current(campaignCaps('unwritten', { ...actOne, era: 'bw2', campaignStage: 2 }, 8, 9, 0))).toBe(18);
    const act3Gym0 = campaignCaps('unwritten', { ...actOne, era: 'bw2', campaignStage: 3 }, 8, 9, 0);
    const act3Gym1 = campaignCaps('unwritten', { ...actOne, era: 'bw2', campaignStage: 3 }, 8, 9, 1);
    const act3Gym2 = campaignCaps('unwritten', { ...actOne, era: 'bw2', campaignStage: 3 }, 8, 9, 2);
    expect(act3Gym0.rows[act3Gym0.index]).toMatchObject({ id: 'v3-morty', normal: 24 });
    expect(act3Gym1.rows[act3Gym1.index]).toMatchObject({ id: 'v3-chuck', normal: 29 });
    expect(act3Gym2.rows[act3Gym2.index]).toMatchObject({ id: 'v3-jasmine', normal: 34 });
    expect(current(campaignCaps('unwritten', { ...actOne, era: 'bw2', campaignStage: 3 }, 8, 9, 3))).toBe(39);
    expect(current(campaignCaps('unwritten', { ...actOne, era: 'bw2', campaignStage: 4 }, 8, 9, 7))).toBe(59);
    expect(current(campaignCaps('unwritten', { ...actOne, era: 'bw2', campaignStage: 4 }, 8, 9, 8))).toBe(62);
    expect(current(campaignCaps('unwritten', { ...actOne, era: 'bw2', campaignStage: 5 }, 8, 9, 8))).toBe(67);
    expect(current(campaignCaps('unwritten', { ...actOne, era: 'bw2', campaignStage: 6 }, 8, 9, 8))).toBe(67);
    expect(
      current(campaignCaps('unwritten', { ...actOne, era: 'bw2', campaignStage: 6, irisCleared: true }, 8, 9, 8)),
    ).toBe(82);
    expect(
      current(campaignCaps('unwritten', { ...actOne, era: 'bw2', campaignStage: 6, irisCleared: true }, 8, 19, 8)),
    ).toBe(86);
    expect(
      current(campaignCaps('unwritten', { ...actOne, era: 'bw2', campaignStage: 6, irisCleared: true }, 8, 20, 8)),
    ).toBe(95);
    expect(current(campaignCaps('unwritten', null, 8, -1))).toBeUndefined();
    expect(campaignCaps('unwritten', actOne, 8, 0).rows.length).toBeGreaterThan(LEVEL_CAP_ROWS.length);
  });
  it('has Unova → Johto → Postgame rows with shared player cap and active Boss Ace bonuses', () => {
    expect(LEVEL_CAP_ROWS.length).toBeGreaterThanOrEqual(20);
    expect(LEVEL_CAP_ROWS[0]?.region).toBe('Unova');
    expect(LEVEL_CAP_ROWS.at(-1)?.id).toBe('p-red');

    for (const row of LEVEL_CAP_ROWS) {
      expect(row.challenge).toBe(row.normal);
      expect(row.normalAce).toBe(row.normal + 1);
      expect(row.challengeAce).toBeGreaterThanOrEqual(row.normalAce);
      expect(row.challengeAce).toBeLessThanOrEqual(100);
      expect(capFor(row, 'easy')).toBeNull();
      expect(capFor(row, 'normal')).toBe(row.normal);
      expect(capFor(row, 'challenge')).toBe(row.normal);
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

describe('Vol. II party scaling', () => {
  it('preserves party gaps and +1 Ace bonus for all ten Act II Gym orders and all difficulties', () => {
    const west: [number, number][] = [
      [1086, 73],
      [1108, 75],
      [1141, 79],
    ];
    const east: [[number, number], [number, number]] = [
      [1153, 77],
      [1213, 81],
    ];
    for (let i = 0; i < 4; i++) {
      for (let j = i + 1; j < 5; j++) {
        const route = [...west];
        route.splice(i, 0, east[0]);
        route.splice(j, 0, east[1]);
        route.forEach(([tid, ace], slot) => {
          for (const mode of ['easy', 'normal', 'challenge'] as const) {
            const stage = 'j-' + (slot + 3);
            const modeDelta = { easy: -4, normal: 0, challenge: 4 } as const;
            const expected = 72 + 2 * slot + 1 + modeDelta[mode];
            expect(trainerLevel(tid, ace, 4, mode, stage)).toBe(expected);
            expect(trainerLevel(tid - 1, ace - 3, 4, mode, stage)).toBe(expected - 3);
          }
        });
      }
    }
  });
  it('scales Silver and Route 44, clamps Tower bosses to shared cap and leaves unrelated trainers alone', () => {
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

  it('scales Challenge Mode inline Johto Act II Gym Leader party IDs (936..940)', () => {
    const chalAct2: [number, number][] = [
      [936, 72],
      [937, 74],
      [938, 76],
      [939, 78],
      [940, 80],
    ];
    for (const [tid, romAce] of chalAct2) {
      expect(trainerStages(tid, 'challenge').map((r) => r.id)).toEqual(['j-3', 'j-4', 'j-5', 'j-6', 'j-7']);
      expect(trainerLevel(tid, romAce, 4, 'challenge', 'j-3')).toBe(76);
      expect(trainerLevel(tid, romAce, 4, 'challenge', 'j-7')).toBe(84);
    }
  });
});
