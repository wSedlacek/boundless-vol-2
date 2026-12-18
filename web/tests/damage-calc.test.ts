import { describe, expect, it } from 'bun:test';
import {
  TYPE_ID,
  calculateDamage,
  compareSpeeds,
  computeAllRawStats,
  findNatureId,
  getNatureMultipliers,
  mapItemNameToCalcKey,
  rankGen5SwitchIn,
} from '../src/lib/damage-calc';
import type { CalcFieldState, CalcMonSpec, CalcSideState } from '../src/lib/damage-calc';

const GARCHOMP: CalcMonSpec = {
  id: 445,
  name: 'Garchomp',
  types: [TYPE_ID.Dragon, TYPE_ID.Ground],
  baseStats: [108, 130, 95, 80, 85, 102],
  abilities: ['Sand Veil', 'Rough Skin'],
};

const HAXORUS: CalcMonSpec = {
  id: 612,
  name: 'Haxorus',
  types: [TYPE_ID.Dragon],
  baseStats: [76, 147, 90, 60, 70, 97],
  abilities: ['Rivalry', 'Mold Breaker'],
};

const BRONZONG: CalcMonSpec = {
  id: 437,
  name: 'Bronzong',
  types: [TYPE_ID.Steel, TYPE_ID.Psychic],
  baseStats: [67, 89, 116, 79, 116, 33],
  abilities: ['Levitate', 'Heatproof'],
};

const AZUMARILL: CalcMonSpec = {
  id: 184,
  name: 'Azumarill',
  types: [TYPE_ID.Water, TYPE_ID.Fairy],
  baseStats: [100, 50, 80, 60, 80, 50],
  abilities: ['Thick Fat', 'Huge Power'],
};

const MEGA_VENUSAUR: CalcMonSpec = {
  id: 3,
  name: 'Mega Venusaur',
  types: [TYPE_ID.Grass, TYPE_ID.Poison],
  baseStats: [85, 90, 128, 127, 125, 85],
  abilities: ['Thick Fat'],
};

function makeSide(overrides: Partial<CalcSideState> = {}): CalcSideState {
  return {
    pidx: 1,
    lv: 50,
    nat: 0,
    item: '',
    ab: '',
    status: '',
    ivs: [31, 31, 31, 31, 31, 31],
    evs: [0, 0, 0, 0, 0, 0],
    stages: [0, 0, 0, 0, 0, 0],
    moveId: 89,
    moves: [89],
    hpPct: 100,
    ...overrides,
  };
}

function makeField(overrides: Partial<CalcFieldState> = {}): CalcFieldState {
  return {
    weather: '',
    terrain: '',
    crit: false,
    reflect: false,
    lightScreen: false,
    spread: false,
    helpingHand: false,
    gravity: false,
    tailwindA: false,
    tailwindB: false,
    ...overrides,
  };
}

describe('Gen 5 Damage Calculator engine', () => {
  it('computes exact Level 50 stats with nature, IVs, and EVs', () => {
    const jolly = findNatureId('Jolly');

    expect(getNatureMultipliers(jolly)).toEqual({ plus: 5, minus: 3, label: '+Spe / −SpA' });

    const stats = computeAllRawStats(GARCHOMP, makeSide({ lv: 50, nat: jolly, evs: [4, 252, 0, 0, 0, 252] }));

    // Lv 50 4 HP / 252 Atk / 252 Spe Jolly Garchomp = 184 / 182 / 115 / 90 / 105 / 169
    expect(stats).toEqual([184, 182, 115, 90, 105, 169]);
  });

  it('calculates STAB super-effective OHKO and 16 rolls cleanly', () => {
    const res = calculateDamage(
      GARCHOMP,
      makeSide({ lv: 50, nat: findNatureId('Adamant'), evs: [0, 252, 0, 0, 0, 0] }),
      HAXORUS,
      makeSide({ lv: 50 }),
      { id: 200, name: 'Outrage', type: TYPE_ID.Dragon, cat: 1, bp: 120 },
      makeField(),
    );

    expect(res.rolls.length).toBe(16);
    expect(res.eff).toBe(2);
    expect(res.stab).toBe(true);
    expect(res.koTier).toBe('ohko');
    expect(res.koVerdict).toBe('Guaranteed OHKO');
    expect(res.lo).toBeGreaterThanOrEqual(res.maxHp);
  });

  it('uses Gen 5 internal type order accurately (Ground vs Grass/Poison = 1x, Thick Fat halves Fire)', () => {
    const earthPower = { id: 414, name: 'Earth Power', type: TYPE_ID.Ground, cat: 2, bp: 90 };

    const ep = calculateDamage(
      GARCHOMP,
      makeSide(),
      MEGA_VENUSAUR,
      makeSide({ ab: 'Thick Fat' }),
      earthPower,
      makeField(),
    );

    expect(ep.eff).toBe(1);

    const flamethrower = { id: 53, name: 'Flamethrower', type: TYPE_ID.Fire, cat: 2, bp: 90 };

    const ft = calculateDamage(
      GARCHOMP,
      makeSide(),
      MEGA_VENUSAUR,
      makeSide({ ab: 'Thick Fat' }),
      flamethrower,
      makeField(),
    );

    expect(ft.eff).toBe(2);
    expect(ft.modifiers).toContain('Thick Fat');
  });

  it('respects Levitate immunity and Mold Breaker / Gravity bypass', () => {
    const eq = { id: 89, name: 'Earthquake', type: TYPE_ID.Ground, cat: 1, bp: 100 };

    const blocked = calculateDamage(
      GARCHOMP,
      makeSide({ ab: 'Rough Skin' }),
      BRONZONG,
      makeSide({ ab: 'Levitate' }),
      eq,
      makeField(),
    );

    expect(blocked.immune).toBe(true);
    expect(blocked.immuneReason).toBe('Levitate');

    const moldBroken = calculateDamage(
      HAXORUS,
      makeSide({ ab: 'Mold Breaker' }),
      BRONZONG,
      makeSide({ ab: 'Levitate' }),
      eq,
      makeField(),
    );

    expect(moldBroken.immune).toBe(false);
    expect(moldBroken.eff).toBe(2);
    expect(moldBroken.lo).toBeGreaterThan(0);

    const underGravity = calculateDamage(
      GARCHOMP,
      makeSide({ ab: 'Rough Skin' }),
      BRONZONG,
      makeSide({ ab: 'Levitate' }),
      eq,
      makeField({ gravity: true }),
    );

    expect(underGravity.immune).toBe(false);
    expect(underGravity.eff).toBe(2);
    const hit = (ab: string, gravity: boolean) =>
      calculateDamage(GARCHOMP, makeSide({ ab: 'Rough Skin' }), BRONZONG, makeSide({ ab }), eq, makeField({ gravity }));
    expect(hit('Eelevate', false).immune).toBe(true);
    expect(hit('Eelevate', true).immune).toBe(false);
    expect(hit('Earth Eater', true).immune).toBe(true);
  });

  it('applies Huge Power and Crit bypassing Reflect and negative Atk stages', () => {
    const waterfall = { id: 127, name: 'Waterfall', type: TYPE_ID.Water, cat: 1, bp: 80 };

    const normalHit = calculateDamage(
      AZUMARILL,
      makeSide({ ab: 'Huge Power', evs: [0, 252, 0, 0, 0, 0], stages: [0, -1, 0, 0, 0, 0] }),
      GARCHOMP,
      makeSide({ stages: [0, 0, 1, 0, 0, 0] }),
      waterfall,
      makeField({ reflect: true }),
    );

    const critHit = calculateDamage(
      AZUMARILL,
      makeSide({ ab: 'Huge Power', evs: [0, 252, 0, 0, 0, 0], stages: [0, -1, 0, 0, 0, 0] }),
      GARCHOMP,
      makeSide({ stages: [0, 0, 1, 0, 0, 0] }),
      waterfall,
      makeField({ reflect: true, crit: true }),
    );

    expect(critHit.lo).toBeGreaterThan(normalHit.hi * 2.5);
    expect(critHit.modifiers).toContain('Huge Power');
    expect(critHit.modifiers).toContain('Crit');
    expect(critHit.modifiers).not.toContain('Reflect');
  });

  it('compares effective speeds with Choice Scarf, Tailwind, and Paralysis', () => {
    const baseCmp = compareSpeeds(
      GARCHOMP,
      makeSide({ nat: findNatureId('Jolly'), evs: [0, 0, 0, 0, 0, 252] }),
      HAXORUS,
      makeSide({ nat: findNatureId('Jolly'), evs: [0, 0, 0, 0, 0, 252] }),
      makeField(),
    );

    expect(baseCmp.faster).toBe('a');
    expect(baseCmp.speA).toBe(169);
    expect(baseCmp.speB).toBe(163);

    const scarfCmp = compareSpeeds(
      GARCHOMP,
      makeSide({ nat: findNatureId('Jolly'), evs: [0, 0, 0, 0, 0, 252] }),
      HAXORUS,
      makeSide({ nat: findNatureId('Jolly'), evs: [0, 0, 0, 0, 0, 252], item: 'choicescarf' }),
      makeField(),
    );

    expect(scarfCmp.faster).toBe('b');
    expect(scarfCmp.speB).toBe(244);

    const paraCmp = compareSpeeds(
      GARCHOMP,
      makeSide({ nat: findNatureId('Jolly'), evs: [0, 0, 0, 0, 0, 252], status: 'par' }),
      HAXORUS,
      makeSide({ nat: findNatureId('Jolly'), evs: [0, 0, 0, 0, 0, 252] }),
      makeField(),
    );

    expect(paraCmp.faster).toBe('b');
    expect(paraCmp.speA).toBe(84);
  });

  it('maps real in-game item names to calculator item keys', () => {
    expect(mapItemNameToCalcKey('Life Orb')).toBe('lifeorb');
    expect(mapItemNameToCalcKey('Choice Scarf')).toBe('choicescarf');
    expect(mapItemNameToCalcKey('Dragon Gem')).toBe('gem');
    expect(mapItemNameToCalcKey('Miracle Seed')).toBe('typeboost');
    expect(mapItemNameToCalcKey('Focus Sash')).toBe('focussash');
    expect(mapItemNameToCalcKey('Oran Berry')).toBe('');
  });

  it('supports Trick Room speed inversion, Stealth Rock chip, and Gen 5 Post-KO Switch-In AI', () => {
    const trCmp = compareSpeeds(
      GARCHOMP,
      makeSide({ evs: [0, 0, 0, 0, 0, 252] }),
      BRONZONG,
      makeSide(),
      makeField({ trickRoom: true }),
    );

    expect(trCmp.faster).toBe('b');

    const srHit = calculateDamage(
      HAXORUS,
      makeSide(),
      GARCHOMP,
      makeSide({ item: 'focussash' }),
      { id: 200, name: 'Outrage', type: TYPE_ID.Dragon, cat: 1, bp: 120 },
      makeField({ stealthRock: true }),
    );

    expect(srHit.modifiers.some((m) => m.startsWith('Stealth Rock'))).toBe(true);
    expect(srHit.koVerdict).not.toContain('Focus Sash');

    const ranks = rankGen5SwitchIn(
      GARCHOMP,
      makeSide(),
      [
        {
          mon: BRONZONG,
          side: makeSide(),
          pidx: 437,
          moves: [{ id: 94, name: 'Psychic', type: TYPE_ID.Psychic, cat: 2, bp: 90 }],
        },
        {
          mon: AZUMARILL,
          side: makeSide({ ab: 'Huge Power' }),
          pidx: 184,
          moves: [{ id: 583, name: 'Play Rough', type: TYPE_ID.Fairy, cat: 1, bp: 90 }],
        },
      ],
      makeField(),
    );

    expect(ranks[0]?.name).toBe('Azumarill');
    expect(ranks[0]?.aiScore).toBe(180); // 90 BP * 2x SE Fairy vs Dragon
    expect(ranks[1]?.name).toBe('Bronzong');
    expect(ranks[1]?.aiScore).toBe(90);
  });
});

describe('Redux boss mechanics', () => {
  const zone: CalcMonSpec = {
    id: 462,
    name: 'Magnezone',
    types: [TYPE_ID.Electric, TYPE_ID.Steel],
    baseStats: [70, 70, 115, 130, 90, 60],
    abilities: ['Sturdy'],
  };
  const eq = { id: 89, name: 'Earthquake', cat: 1, type: TYPE_ID.Ground, bp: 100 };
  const press = { id: 776, name: 'Body Press', cat: 1, type: TYPE_ID.Fighting, bp: 80 };
  it('keeps Jasmine’s Balloon through Mold Breaker and handles Sturdy after it pops', async () => {
    const { trainers } = (await import('../../data/redux/trainers_johto.json')).default;
    const mon = trainers.find((t) => t.id === 1061)!.pokemon.find((p) => p.species === 'Magnezone')!;
    expect(mon.moves).toContain('Body Press');
    const side = makeSide({ lv: mon.level, ab: mon.ability, item: mapItemNameToCalcKey(mon.item) });
    const hit = (ab = '', field = makeField()) =>
      calculateDamage(GARCHOMP, makeSide({ lv: 90, ab }), zone, side, eq, field);
    expect(hit('Mold Breaker').immuneReason).toBe('Air Balloon');
    expect(hit('', makeField({ gravity: true })).immune).toBe(false);
    side.item = '';
    expect(hit().koVerdict).toContain('Sturdy');
    expect(hit().ohkoChance).toBe(0);
    expect(hit().remMinPct).toBeGreaterThan(0);
    expect(hit('Mold Breaker').ohkoChance).toBe(100);
    side.item = 'focussash';
    expect(hit('Mold Breaker').ohkoChance).toBe(0);
    expect(hit('Mold Breaker').koTier).not.toBe('ohko');
    expect(hit('', makeField({ stealthRock: true })).ohkoChance).toBe(100);
    side.hpPct = 80;
    expect(hit().ohkoChance).toBe(100);
  });
  it('uses the Defense stat and stage for Body Press', () => {
    const hit = (atk: number, def: number) =>
      calculateDamage(zone, makeSide({ stages: [0, atk, def, 0, 0, 0] }), GARCHOMP, makeSide(), press, makeField()).hi;
    expect(hit(2, 0)).toBe(hit(0, 0));
    expect(hit(0, 2)).toBeGreaterThan(hit(0, 0));
  });
});
