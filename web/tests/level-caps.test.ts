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
