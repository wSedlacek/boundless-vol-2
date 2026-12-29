import { describe, expect, it } from 'bun:test';
import {
  calculateDamage,
  projectedDamage,
  compareSpeeds,
  computeAllRawStats,
  computeEffectiveSpeed,
  mapItemNameToCalcKey,
  rankGen5SwitchIn,
  switchEntry,
} from '../src/lib/damage-calc';
import { TYPE_ID, findNatureId, getNatureMultipliers } from '../src/lib/stat-math';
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
    personalIndex: 1,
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

  it('accounts for a single healing berry without changing damage rolls or reviving a fainted target', () => {
    const field = makeField();
    const hit = (item: string, ab = '', lv = 80) =>
      calculateDamage(
        GARCHOMP,
        makeSide({ lv, ab }),
        HAXORUS,
        makeSide({ item }),
        { id: 69, name: 'Seismic Toss', cat: 1, type: TYPE_ID.Fighting, bp: 1 },
        field,
      );
    const plain = hit('');
    expect(plain.maxHp).toBe(151);
    expect(plain.koTier).toBe('2hko');
    for (const [key, restored] of [
      ['oranberry', 10],
      ['sitrusberry', 37],
    ] as const) {
      const res = hit(key);
      expect(res.rolls).toEqual(plain.rolls);
      expect(res.remMinPct).toBe(Number((((71 + restored) * 100) / 151).toFixed(1)));
      expect(res.koTier).toBe('3hko');
      expect(hit(key, 'Unnerve').remMinPct).toBe(plain.remMinPct);
      expect(hit(key, '', 151).remMaxPct).toBe(0);
      expect(hit(key, '', 75).remMaxPct).toBe(hit('', '', 75).remMaxPct);
    }
  });
  it('checks intermediate rolls that cross the Sitrus threshold', () => {
    const result = calculateDamage(
      GARCHOMP,
      makeSide(),
      HAXORUS,
      makeSide({ item: 'sitrusberry' }),
      { id: 38, name: 'Double-Edge', cat: 1, type: TYPE_ID.Normal, bp: 130 },
      makeField(),
    );
    const remaining = result.rolls.map((d) => 151 - d + (d >= 76 ? 37 : 0));
    expect(result.lo).toBeLessThan(76);
    expect(result.hi).toBeGreaterThan(76);
    expect(result.remMinPct).toBe(Number(((Math.min(...remaining) * 100) / 151).toFixed(1)));
    expect(result.remMaxPct).toBe(Number(((Math.max(...remaining) * 100) / 151).toFixed(1)));
    expect(result.koVerdict).toBe('Possible 2HKO');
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
    expect(mapItemNameToCalcKey('Dragon Gem')).toBe(`gem:${TYPE_ID.Dragon}`);
    expect(mapItemNameToCalcKey('Miracle Seed')).toBe(`typeboost:${TYPE_ID.Grass}`);
    expect(mapItemNameToCalcKey('Focus Sash')).toBe('focussash');
    expect(mapItemNameToCalcKey('Oran Berry')).toBe('oranberry');
    expect(mapItemNameToCalcKey('Sitrus Berry')).toBe('sitrusberry');
    expect(mapItemNameToCalcKey('Booster Energy')).toBe('boosterenergy');
    expect(mapItemNameToCalcKey('Wide Lens')).toBe('widelens');
    expect(mapItemNameToCalcKey('Scizorite')).toBe('megastone');
    expect(mapItemNameToCalcKey('Charizardite Y')).toBe('megastone');
    expect(mapItemNameToCalcKey('Gengarite G')).toBe('megastone');
    expect(mapItemNameToCalcKey('None')).toBe('');
    expect(mapItemNameToCalcKey('')).toBe('');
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
          personalIndex: 437,
          moves: [{ id: 94, name: 'Psychic', type: TYPE_ID.Psychic, cat: 2, bp: 90 }],
        },
        {
          mon: AZUMARILL,
          side: makeSide({ ab: 'Huge Power' }),
          personalIndex: 184,
          moves: [{ id: 583, name: 'Play Rough', type: TYPE_ID.Fairy, cat: 1, bp: 90 }],
        },
      ],
      makeField(),
    );

    expect(ranks[0]?.name).toBe('Azumarill');
    expect(ranks[0]?.aiScore).toBe(270); // 90 BP * 2x SE * 1.5x STAB Fairy vs Dragon
    expect(ranks[1]?.name).toBe('Bronzong');
    expect(ranks[1]?.rankScore).toBe(118); // 135 × 7/8 for the Ground weakness
    expect(ranks[1]?.aiScore).toBe(135); // 90 BP * 1x * 1.5x STAB Psychic
  });
});

describe('Vol. II boss mechanics', () => {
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
    const { trainers } = (await import('../../data/unwritten/base/trainers_johto.json')).default;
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
    const protectedHit = hit();
    expect(protectedHit.lo).toBeGreaterThanOrEqual(protectedHit.curHp);
    expect(projectedDamage(protectedHit)).toEqual({ lo: protectedHit.curHp - 1, hi: protectedHit.curHp - 1 });
    const bypass = hit('Mold Breaker');
    expect(projectedDamage(bypass).hi).toBe(bypass.hi);
    expect(hit('Mold Breaker').ohkoChance).toBe(100);
    side.item = 'focussash';
    expect(hit('Mold Breaker').ohkoChance).toBe(0);
    expect(hit('Mold Breaker').koTier).not.toBe('ohko');
    expect(projectedDamage(hit('Mold Breaker')).hi).toBe(protectedHit.curHp - 1);
    expect(hit('', makeField({ stealthRock: true })).ohkoChance).toBe(100);
    side.hpPct = 80;
    expect(hit().ohkoChance).toBe(100);
  });
  it('uses the Defense stat and stage for Body Press', () => {
    const base = calculateDamage(
      zone,
      makeSide({ stages: [0, 0, 0, 0, 0, 0] }),
      GARCHOMP,
      makeSide(),
      press,
      makeField(),
    ).hi;
    const boostedAtk = calculateDamage(
      zone,
      makeSide({ stages: [0, 2, 0, 0, 0, 0] }),
      GARCHOMP,
      makeSide(),
      press,
      makeField(),
    ).hi;
    const boostedDef = calculateDamage(
      zone,
      makeSide({ stages: [0, 0, 2, 0, 0, 0] }),
      GARCHOMP,
      makeSide(),
      press,
      makeField(),
    ).hi;
    expect(boostedAtk).toBe(base);
    expect(boostedDef).toBeGreaterThan(base);
  });

  it('models Vol. II custom Pinch (1.15×), Rivalry (1.25×), and Heavy/Light Metal Def & Speed', () => {
    const flamethrower = { id: 53, name: 'Flamethrower', cat: 2, type: TYPE_ID.Fire, bp: 90 };
    const baseFire = calculateDamage(GARCHOMP, makeSide({ ab: '' }), BRONZONG, makeSide(), flamethrower, makeField());
    const blazeFire = calculateDamage(
      GARCHOMP,
      makeSide({ ab: 'Blaze' }),
      BRONZONG,
      makeSide(),
      flamethrower,
      makeField(),
    );
    expect(blazeFire.hi).toBeGreaterThan(baseFire.hi);
    expect(blazeFire.modifiers).toContain('Blaze 1.15×');

    const pinchBlaze = calculateDamage(
      GARCHOMP,
      makeSide({ ab: 'Blaze', hpPct: 33 }),
      BRONZONG,
      makeSide(),
      flamethrower,
      makeField(),
    );
    expect(pinchBlaze.hi).toBeGreaterThan(blazeFire.hi);
    expect(pinchBlaze.modifiers).toContain('Blaze 1.5×');

    // Well-Baked Body & Wind Rider immunities
    const wbb = calculateDamage(
      GARCHOMP,
      makeSide(),
      BRONZONG,
      makeSide({ ab: 'Well-Baked Body' }),
      flamethrower,
      makeField(),
    );
    expect(wbb.immune).toBe(true);
    expect(wbb.immuneReason).toBe('Well-Baked Body');

    const heatWave = { id: 257, name: 'Heat Wave', cat: 2, type: TYPE_ID.Fire, bp: 95 };
    const wr = calculateDamage(GARCHOMP, makeSide(), BRONZONG, makeSide({ ab: 'Wind Rider' }), heatWave, makeField());
    expect(wr.immune).toBe(true);
    expect(wr.immuneReason).toBe('Wind Rider');

    // Purifying Salt, Fluffy, Water Bubble, Sharpness, Punk Rock, Ruin, Rocky Payload
    const shadowBall = { id: 247, name: 'Shadow Ball', cat: 2, type: TYPE_ID.Ghost, bp: 80 };
    const sbBase = calculateDamage(GARCHOMP, makeSide(), BRONZONG, makeSide(), shadowBall, makeField());
    const sbSalt = calculateDamage(
      GARCHOMP,
      makeSide(),
      BRONZONG,
      makeSide({ ab: 'Purifying Salt' }),
      shadowBall,
      makeField(),
    );
    expect(sbSalt.hi).toBeLessThan(sbBase.hi);
    expect(sbSalt.modifiers).toContain('Purifying Salt');

    const crunch = { id: 242, name: 'Crunch', cat: 1, type: TYPE_ID.Dark, bp: 80 };
    const crBase = calculateDamage(GARCHOMP, makeSide(), BRONZONG, makeSide(), crunch, makeField());
    const crFluffy = calculateDamage(GARCHOMP, makeSide(), BRONZONG, makeSide({ ab: 'Fluffy' }), crunch, makeField());
    expect(crFluffy.hi).toBeLessThan(crBase.hi);
    expect(crFluffy.modifiers).toContain('Fluffy Contact 0.5×');

    const fireFluffy = calculateDamage(
      GARCHOMP,
      makeSide(),
      BRONZONG,
      makeSide({ ab: 'Fluffy' }),
      flamethrower,
      makeField(),
    );
    expect(fireFluffy.hi).toBeGreaterThan(baseFire.hi * 1.8);
    expect(fireFluffy.modifiers).toContain('Fluffy Fire 2×');

    const leafBlade = { id: 348, name: 'Leaf Blade', cat: 1, type: TYPE_ID.Grass, bp: 90 };
    const lbSharp = calculateDamage(
      GARCHOMP,
      makeSide({ ab: 'Sharpness' }),
      BRONZONG,
      makeSide(),
      leafBlade,
      makeField(),
    );
    expect(lbSharp.modifiers).toContain('Sharpness');

    const boomburst = { id: 586, name: 'Boomburst', cat: 2, type: TYPE_ID.Normal, bp: 140 };
    const bbPunk = calculateDamage(
      GARCHOMP,
      makeSide({ ab: 'Punk Rock' }),
      BRONZONG,
      makeSide(),
      boomburst,
      makeField(),
    );
    const bbPunkDef = calculateDamage(
      GARCHOMP,
      makeSide(),
      BRONZONG,
      makeSide({ ab: 'Punk Rock' }),
      boomburst,
      makeField(),
    );
    expect(bbPunk.modifiers).toContain('Punk Rock');
    expect(bbPunkDef.modifiers).toContain('Punk Rock 0.5×');

    const wbWater = calculateDamage(
      AZUMARILL,
      makeSide({ ab: 'Water Bubble' }),
      GARCHOMP,
      makeSide(),
      { id: 127, name: 'Waterfall', cat: 1, type: TYPE_ID.Water, bp: 80 },
      makeField(),
    );
    expect(wbWater.modifiers).toContain('Water Bubble 2×');

    const rockSlide = { id: 157, name: 'Rock Slide', cat: 1, type: TYPE_ID.Rock, bp: 75 };
    const rp = calculateDamage(
      GARCHOMP,
      makeSide({ ab: 'Rocky Payload' }),
      BRONZONG,
      makeSide(),
      rockSlide,
      makeField(),
    );
    expect(rp.modifiers).toContain('Rocky Payload');

    const ruin = calculateDamage(
      GARCHOMP,
      makeSide({ ab: 'Sword of Ruin' }),
      BRONZONG,
      makeSide(),
      crunch,
      makeField(),
    );
    expect(ruin.hi).toBeGreaterThan(crBase.hi);
    expect(ruin.modifiers).toContain('Sword of Ruin');

    const dragonClaw = { id: 337, name: 'Dragon Claw', cat: 1, type: TYPE_ID.Dragon, bp: 80 };
    const noRiv = calculateDamage(
      HAXORUS,
      makeSide({ ab: 'Mold Breaker' }),
      GARCHOMP,
      makeSide(),
      dragonClaw,
      makeField(),
    );
    const rivShared = calculateDamage(
      HAXORUS,
      makeSide({ ab: 'Rivalry' }),
      GARCHOMP,
      makeSide(),
      dragonClaw,
      makeField(),
    );
    expect(rivShared.hi).toBeGreaterThan(noRiv.hi);
    expect(rivShared.modifiers).toContain('Rivalry 1.25×');

    const heavyHit = calculateDamage(
      GARCHOMP,
      makeSide(),
      BRONZONG,
      makeSide({ ab: 'Heavy Metal' }),
      dragonClaw,
      makeField(),
    );
    const normalHit = calculateDamage(
      GARCHOMP,
      makeSide(),
      BRONZONG,
      makeSide({ ab: 'Heatproof' }),
      dragonClaw,
      makeField(),
    );
    const lightHit = calculateDamage(
      GARCHOMP,
      makeSide(),
      BRONZONG,
      makeSide({ ab: 'Light Metal' }),
      dragonClaw,
      makeField(),
    );
    expect(heavyHit.hi).toBeLessThan(normalHit.hi);
    expect(lightHit.hi).toBeGreaterThan(normalHit.hi);

    const speBase = computeEffectiveSpeed(BRONZONG, makeSide({ ab: 'Heatproof' }), '', false);
    const speHeavy = computeEffectiveSpeed(BRONZONG, makeSide({ ab: 'Heavy Metal' }), '', false);
    const speLight = computeEffectiveSpeed(BRONZONG, makeSide({ ab: 'Light Metal' }), '', false);
    expect(speHeavy).toBeLessThan(speBase);
    expect(speLight).toBeGreaterThan(speBase);
  });

  it('enforces eligibility for Sheer Force, Tough Claws, Analytic, Type Boost/Gem, Freeze-Dry, Corrosion, Psyshock, Foul Play, Unaware, Sound/Bullet/Priority immunities, and dynamic BP moves', () => {
    const eq = { id: 89, name: 'Earthquake', cat: 1, type: TYPE_ID.Ground, bp: 100 };
    const rockSlide = { id: 157, name: 'Rock Slide', cat: 1, type: TYPE_ID.Rock, bp: 75 };
    const crunch = { id: 242, name: 'Crunch', cat: 1, type: TYPE_ID.Dark, bp: 80 };

    // Sheer Force only boosts moves with secondary effects (Rock Slide YES, Earthquake NO)
    const sfEq = calculateDamage(GARCHOMP, makeSide({ ab: 'Sheer Force' }), HAXORUS, makeSide(), eq, makeField());
    const sfRs = calculateDamage(
      GARCHOMP,
      makeSide({ ab: 'Sheer Force' }),
      HAXORUS,
      makeSide(),
      rockSlide,
      makeField(),
    );
    expect(sfEq.modifiers).not.toContain('Sheer Force');
    expect(sfRs.modifiers).toContain('Sheer Force');

    // Tough Claws only boosts contact moves (Crunch YES, Earthquake NO)
    const tcEq = calculateDamage(GARCHOMP, makeSide({ ab: 'Tough Claws' }), HAXORUS, makeSide(), eq, makeField());
    const tcCr = calculateDamage(GARCHOMP, makeSide({ ab: 'Tough Claws' }), HAXORUS, makeSide(), crunch, makeField());
    expect(tcEq.modifiers).not.toContain('Tough Claws');
    expect(tcCr.modifiers).toContain('Tough Claws');

    // Analytic only triggers when attacker is slower
    const anFast = calculateDamage(GARCHOMP, makeSide({ ab: 'Analytic' }), BRONZONG, makeSide(), crunch, makeField());
    const anSlow = calculateDamage(BRONZONG, makeSide({ ab: 'Analytic' }), GARCHOMP, makeSide(), crunch, makeField());
    expect(anFast.modifiers).not.toContain('Analytic');
    expect(anSlow.modifiers).toContain('Analytic');

    // Type-specific Charcoal boosts Fire and NOT Water
    const charcoal = mapItemNameToCalcKey('Charcoal');
    const fireHit = calculateDamage(
      GARCHOMP,
      makeSide({ item: charcoal }),
      BRONZONG,
      makeSide(),
      { id: 53, name: 'Flamethrower', cat: 2, type: TYPE_ID.Fire, bp: 90 },
      makeField(),
    );
    const waterHit = calculateDamage(
      GARCHOMP,
      makeSide({ item: charcoal }),
      BRONZONG,
      makeSide(),
      { id: 57, name: 'Surf', cat: 2, type: TYPE_ID.Water, bp: 90 },
      makeField(),
    );
    expect(fireHit.modifiers).toContain('Type Boost');
    expect(waterHit.modifiers).not.toContain('Type Boost');

    // Freeze-Dry hits Water 2x; Corrosion hits Steel 1x with Poison
    const fd = calculateDamage(
      GARCHOMP,
      makeSide(),
      AZUMARILL,
      makeSide(),
      { id: 573, name: 'Freeze-Dry', cat: 2, type: TYPE_ID.Ice, bp: 70 },
      makeField(),
    );
    expect(fd.eff).toBe(2);
    const corr = calculateDamage(
      GARCHOMP,
      makeSide({ ab: 'Corrosion' }),
      BRONZONG,
      makeSide(),
      { id: 188, name: 'Sludge Bomb', cat: 2, type: TYPE_ID.Poison, bp: 90 },
      makeField(),
    );
    expect(corr.immune).toBe(false);
    expect(corr.eff).toBe(1);

    // Soundproof, Bulletproof, Dazzling immunities
    const spBlock = calculateDamage(
      GARCHOMP,
      makeSide(),
      BRONZONG,
      makeSide({ ab: 'Soundproof' }),
      { id: 586, name: 'Boomburst', cat: 2, type: TYPE_ID.Normal, bp: 140 },
      makeField(),
    );
    expect(spBlock.immuneReason).toBe('Soundproof');
    const bpBlock = calculateDamage(
      GARCHOMP,
      makeSide(),
      BRONZONG,
      makeSide({ ab: 'Bulletproof' }),
      { id: 247, name: 'Shadow Ball', cat: 2, type: TYPE_ID.Ghost, bp: 80 },
      makeField(),
    );
    expect(bpBlock.immuneReason).toBe('Bulletproof');
    const prioBlock = calculateDamage(
      GARCHOMP,
      makeSide(),
      BRONZONG,
      makeSide({ ab: 'Dazzling' }),
      { id: 418, name: 'Bullet Punch', cat: 1, type: TYPE_ID.Steel, bp: 40 },
      makeField(),
    );
    expect(prioBlock.immuneReason).toBe('Dazzling');

    // Unaware ignores attacker boosts; Psyshock targets Def; Foul Play uses target Atk
    const boosted = calculateDamage(
      GARCHOMP,
      makeSide({ stages: [0, 2, 0, 0, 0, 0] }),
      BRONZONG,
      makeSide(),
      crunch,
      makeField(),
    );
    const unaw = calculateDamage(
      GARCHOMP,
      makeSide({ stages: [0, 2, 0, 0, 0, 0] }),
      BRONZONG,
      makeSide({ ab: 'Unaware' }),
      crunch,
      makeField(),
    );
    expect(unaw.hi).toBeLessThan(boosted.hi);
    expect(unaw.modifiers).toContain('Unaware (Def)');

    const psyshock = calculateDamage(
      GARCHOMP,
      makeSide(),
      AZUMARILL,
      makeSide({ stages: [0, 0, 2, 0, 0, 0] }),
      { id: 473, name: 'Psyshock', cat: 2, type: TYPE_ID.Psychic, bp: 80 },
      makeField(),
    );
    expect(psyshock.modifiers).toContain('Targets Defense');

    const foulLow = calculateDamage(
      BRONZONG,
      makeSide(),
      AZUMARILL,
      makeSide({ evs: [0, 0, 0, 0, 0, 0] }),
      { id: 492, name: 'Foul Play', cat: 1, type: TYPE_ID.Dark, bp: 95 },
      makeField(),
    );
    const foulHigh = calculateDamage(
      BRONZONG,
      makeSide(),
      HAXORUS,
      makeSide({ evs: [0, 252, 0, 0, 0, 0] }),
      { id: 492, name: 'Foul Play', cat: 1, type: TYPE_ID.Dark, bp: 95 },
      makeField(),
    );
    expect(foulHigh.hi).toBeGreaterThan(foulLow.hi);

    // Dynamic BP moves: Facade (ignores burn), Acrobatics (itemless), Knock Off (with item), Triple Axel (6x base)
    const fac = calculateDamage(
      GARCHOMP,
      makeSide({ status: 'brn' }),
      HAXORUS,
      makeSide(),
      { id: 263, name: 'Facade', cat: 1, type: TYPE_ID.Normal, bp: 70 },
      makeField(),
    );
    expect(fac.modifiers).toContain('Facade 2×');
    expect(fac.modifiers).not.toContain('Burned');
    const acro = calculateDamage(
      GARCHOMP,
      makeSide({ item: '' }),
      HAXORUS,
      makeSide(),
      { id: 512, name: 'Acrobatics', cat: 1, type: TYPE_ID.Flying, bp: 55 },
      makeField(),
    );
    expect(acro.modifiers).toContain('Acrobatics 2×');
    const ko = calculateDamage(
      GARCHOMP,
      makeSide(),
      HAXORUS,
      makeSide({ item: 'leftovers' }),
      { id: 282, name: 'Knock Off', cat: 1, type: TYPE_ID.Dark, bp: 65 },
      makeField(),
    );
    expect(ko.modifiers).toContain('Knock Off 1.5×');
    const axel = calculateDamage(
      GARCHOMP,
      makeSide(),
      HAXORUS,
      makeSide(),
      { id: 813, name: 'Triple Axel', cat: 1, type: TYPE_ID.Ice, bp: 20 },
      makeField(),
    );
    expect(axel.modifiers).toContain('3-Hit Escalating');

    // Unburden & Surge Surfer speed
    expect(computeEffectiveSpeed(GARCHOMP, makeSide({ ab: 'Unburden', item: '' }), '', false)).toBeGreaterThan(
      computeEffectiveSpeed(GARCHOMP, makeSide({ ab: 'Unburden', item: 'sitrusberry' }), '', false),
    );
    expect(computeEffectiveSpeed(GARCHOMP, makeSide({ ab: 'Surge Surfer' }), '', false, 'electric')).toBeGreaterThan(
      computeEffectiveSpeed(GARCHOMP, makeSide({ ab: 'Surge Surfer' }), '', false, ''),
    );
  });

  it('handles multi-hit Focus Sash breaking, Psyshock defense modifiers, Body Press, Terrain groundedness, and Knock Off Mega Stones', () => {
    // Multi-hit breaks Focus Sash & Sturdy
    const td = calculateDamage(
      GARCHOMP,
      makeSide(),
      HAXORUS,
      makeSide({ item: 'focussash' }),
      { id: 865, name: 'Triple Dive', cat: 1, type: TYPE_ID.Water, bp: 35 },
      makeField(),
    );
    expect(td.modifiers).toContain('3-Hit');
    const ic = calculateDamage(
      HAXORUS,
      makeSide({ ab: 'Skill Link' }),
      GARCHOMP,
      makeSide({ item: 'focussash' }),
      { id: 333, name: 'Icicle Spear', cat: 1, type: TYPE_ID.Ice, bp: 25 },
      makeField(),
    );
    expect(ic.koVerdict).not.toContain('Focus Sash');
    expect(projectedDamage(ic).hi).toBe(ic.hi);
    expect(ic.ohkoChance).toBe(100);

    // Population Bomb scales 9x with Wide Lens vs 6x raw
    const pbRaw = calculateDamage(
      GARCHOMP,
      makeSide(),
      HAXORUS,
      makeSide(),
      { id: 860, name: 'Population Bomb', cat: 1, type: TYPE_ID.Normal, bp: 20 },
      makeField(),
    );
    const pbLens = calculateDamage(
      GARCHOMP,
      makeSide({ item: 'widelens' }),
      HAXORUS,
      makeSide(),
      { id: 860, name: 'Population Bomb', cat: 1, type: TYPE_ID.Normal, bp: 20 },
      makeField(),
    );
    expect(pbLens.hi).toBeGreaterThan(pbRaw.hi);

    // Psyshock ignores Assault Vest & Reflect (Special category), respects Fur Coat & Light Screen
    const psyBase = calculateDamage(
      BRONZONG,
      makeSide(),
      HAXORUS,
      makeSide(),
      { id: 473, name: 'Psyshock', cat: 2, type: TYPE_ID.Psychic, bp: 80 },
      makeField(),
    );
    const psyAv = calculateDamage(
      BRONZONG,
      makeSide(),
      HAXORUS,
      makeSide({ item: 'assaultvest' }),
      { id: 473, name: 'Psyshock', cat: 2, type: TYPE_ID.Psychic, bp: 80 },
      makeField({ reflect: true }),
    );
    const psyFur = calculateDamage(
      BRONZONG,
      makeSide(),
      HAXORUS,
      makeSide({ ab: 'Fur Coat' }),
      { id: 473, name: 'Psyshock', cat: 2, type: TYPE_ID.Psychic, bp: 80 },
      makeField({ lightScreen: true }),
    );
    expect(psyAv.hi).toBe(psyBase.hi);
    expect(psyFur.hi).toBeLessThan(Math.floor(psyBase.hi / 2));

    // Body Press ignores Choice Band & Huge Power, uses Fur Coat & Eviolite
    const bpBase = calculateDamage(
      BRONZONG,
      makeSide(),
      HAXORUS,
      makeSide(),
      { id: 776, name: 'Body Press', cat: 1, type: TYPE_ID.Fighting, bp: 80 },
      makeField(),
    );
    const bpBand = calculateDamage(
      BRONZONG,
      makeSide({ item: 'choiceband', ab: 'Huge Power' }),
      HAXORUS,
      makeSide(),
      { id: 776, name: 'Body Press', cat: 1, type: TYPE_ID.Fighting, bp: 80 },
      makeField(),
    );
    const bpFur = calculateDamage(
      BRONZONG,
      makeSide({ ab: 'Fur Coat', item: 'eviolite' }),
      HAXORUS,
      makeSide(),
      { id: 776, name: 'Body Press', cat: 1, type: TYPE_ID.Fighting, bp: 80 },
      makeField(),
    );
    expect(bpBand.hi).toBe(bpBase.hi);
    expect(bpFur.hi).toBeGreaterThan(bpBase.hi * 2);

    // Psychic Terrain blocks priority vs grounded target; flying/Levitate attacker gets no Electric Terrain boost
    const psyPri = calculateDamage(
      HAXORUS,
      makeSide(),
      GARCHOMP,
      makeSide(),
      { id: 98, name: 'Quick Attack', cat: 1, type: TYPE_ID.Normal, bp: 40 },
      makeField({ terrain: 'psychic' }),
    );
    expect(psyPri.immune).toBe(true);
    expect(psyPri.immuneReason).toBe('Psychic Terrain');

    const etAir = calculateDamage(
      BRONZONG,
      makeSide({ ab: 'Levitate' }),
      HAXORUS,
      makeSide(),
      { id: 85, name: 'Thunderbolt', cat: 2, type: TYPE_ID.Electric, bp: 90 },
      makeField({ terrain: 'electric' }),
    );
    expect(etAir.modifiers).not.toContain('Electric Terrain');

    // Aeroblast blocked by Wind Rider; Knock Off ignores unremovable Mega Stones
    const aero = calculateDamage(
      HAXORUS,
      makeSide(),
      GARCHOMP,
      makeSide({ ab: 'Wind Rider' }),
      { id: 177, name: 'Aeroblast', cat: 2, type: TYPE_ID.Flying, bp: 100 },
      makeField(),
    );
    expect(aero.immune).toBe(true);
    const koMega = calculateDamage(
      GARCHOMP,
      makeSide(),
      HAXORUS,
      makeSide({ item: 'garchompite' }),
      { id: 282, name: 'Knock Off', cat: 1, type: TYPE_ID.Dark, bp: 65 },
      makeField(),
    );
    expect(koMega.modifiers).not.toContain('Knock Off 1.5×');

    // rankGen5SwitchIn respects Surge Surfer in Electric Terrain
    const swRanks = rankGen5SwitchIn(
      GARCHOMP,
      makeSide({ evs: [0, 0, 0, 0, 0, 252] }),
      [
        {
          mon: BRONZONG,
          side: makeSide({ ab: 'Surge Surfer', evs: [0, 0, 0, 0, 0, 252] }),
          personalIndex: 437,
          moves: [{ id: 85, name: 'Thunderbolt', type: TYPE_ID.Electric, cat: 2, bp: 90 }],
        },
      ],
      makeField({ terrain: 'electric' }),
    );
    expect(swRanks[0]?.enemySpe).toBeGreaterThan(150);
  });

  it('handles Psyshock screens, Infiltrator, Hydro Steam Sun, Prism Armor/Shadow Shield, contact parity, conditional BP & boss abilities', () => {
    const psyshock = { id: 473, name: 'Psyshock', cat: 2, type: TYPE_ID.Psychic, bp: 80 };
    const noScreen = calculateDamage(BRONZONG, makeSide(), GARCHOMP, makeSide(), psyshock, makeField());
    const withReflect = calculateDamage(
      BRONZONG,
      makeSide(),
      GARCHOMP,
      makeSide(),
      psyshock,
      makeField({ reflect: true }),
    );
    const withLightScreen = calculateDamage(
      BRONZONG,
      makeSide(),
      GARCHOMP,
      makeSide(),
      psyshock,
      makeField({ lightScreen: true }),
    );
    const infiltratorLS = calculateDamage(
      BRONZONG,
      makeSide({ ab: 'Infiltrator' }),
      GARCHOMP,
      makeSide(),
      psyshock,
      makeField({ lightScreen: true }),
    );
    expect(withReflect.hi).toBe(noScreen.hi);
    expect(withLightScreen.hi).toBeLessThan(noScreen.hi);
    expect(withLightScreen.modifiers).toContain('Light Screen');
    expect(infiltratorLS.hi).toBe(noScreen.hi);

    // Hydro Steam is boosted 1.5x in Sun (never halved!)
    const hydroSteam = { id: 875, name: 'Hydro Steam', cat: 2, type: TYPE_ID.Water, bp: 80 };
    const hsClear = calculateDamage(BRONZONG, makeSide(), GARCHOMP, makeSide(), hydroSteam, makeField());
    const hsSun = calculateDamage(
      BRONZONG,
      makeSide(),
      GARCHOMP,
      makeSide(),
      hydroSteam,
      makeField({ weather: 'sun' }),
    );
    expect(hsSun.hi).toBeGreaterThan(hsClear.hi);
    expect(hsSun.modifiers).toContain('Sun 1.5×');

    // Prism Armor & Shadow Shield cannot be bypassed by Mold Breaker
    const iceBeam = { id: 58, name: 'Ice Beam', cat: 2, type: TYPE_ID.Ice, bp: 90 };
    const prismBase = calculateDamage(
      BRONZONG,
      makeSide({ ab: 'Mold Breaker' }),
      GARCHOMP,
      makeSide(),
      iceBeam,
      makeField(),
    );
    const prismHit = calculateDamage(
      BRONZONG,
      makeSide({ ab: 'Mold Breaker' }),
      GARCHOMP,
      makeSide({ ab: 'Prism Armor' }),
      iceBeam,
      makeField(),
    );
    const shieldHit = calculateDamage(
      BRONZONG,
      makeSide({ ab: 'Mold Breaker' }),
      GARCHOMP,
      makeSide({ ab: 'Shadow Shield' }),
      iceBeam,
      makeField(),
    );
    expect(prismHit.hi).toBeLessThan(prismBase.hi);
    expect(shieldHit.hi).toBeLessThan(prismBase.hi);

    // Contact flag parity: Mountain Gale is non-contact, Gear Grind IS contact
    const mg = calculateDamage(
      GARCHOMP,
      makeSide({ ab: 'Tough Claws' }),
      BRONZONG,
      makeSide(),
      { id: 836, name: 'Mountain Gale', cat: 1, type: TYPE_ID.Ice, bp: 100 },
      makeField(),
    );
    expect(mg.modifiers).not.toContain('Tough Claws');
    const gg = calculateDamage(
      GARCHOMP,
      makeSide({ ab: 'Tough Claws' }),
      BRONZONG,
      makeSide(),
      { id: 544, name: 'Gear Grind', cat: 1, type: TYPE_ID.Steel, bp: 50 },
      makeField(),
    );
    expect(gg.modifiers).toContain('Tough Claws');

    // Wind Rider blocks Air Slash; Bulletproof blocks Mist Ball; Zippy Zap always crits & has priority
    expect(
      calculateDamage(
        BRONZONG,
        makeSide(),
        GARCHOMP,
        makeSide({ ab: 'Wind Rider' }),
        { id: 403, name: 'Air Slash', cat: 2, type: TYPE_ID.Flying, bp: 75 },
        makeField(),
      ).immune,
    ).toBe(true);
    expect(
      calculateDamage(
        BRONZONG,
        makeSide(),
        GARCHOMP,
        makeSide({ ab: 'Bulletproof' }),
        { id: 296, name: 'Mist Ball', cat: 2, type: TYPE_ID.Psychic, bp: 95 },
        makeField(),
      ).immune,
    ).toBe(true);
    const zz = calculateDamage(
      GARCHOMP,
      makeSide(),
      BRONZONG,
      makeSide(),
      { id: 729, name: 'Zippy Zap', cat: 1, type: TYPE_ID.Electric, bp: 50 },
      makeField(),
    );
    expect(zz.modifiers).toContain('Crit');

    // Conditional BP & boss abilities: Rising Voltage, Expanding Force, Bolt Beak, Stored Power, Dark Aura, Neuroforce, Protosynthesis
    const rv = calculateDamage(
      BRONZONG,
      makeSide(),
      GARCHOMP,
      makeSide(),
      { id: 804, name: 'Rising Voltage', cat: 2, type: TYPE_ID.Electric, bp: 70 },
      makeField({ terrain: 'electric' }),
    );
    expect(rv.immune).toBe(true); // Ground immune
    const rvHit = calculateDamage(
      GARCHOMP,
      makeSide(),
      BRONZONG,
      makeSide(),
      { id: 804, name: 'Rising Voltage', cat: 2, type: TYPE_ID.Electric, bp: 70 },
      makeField({ terrain: 'electric' }),
    );
    expect(rvHit.modifiers).toContain('Rising Voltage 2×');

    const efHit = calculateDamage(
      BRONZONG,
      makeSide(),
      GARCHOMP,
      makeSide(),
      { id: 797, name: 'Expanding Force', cat: 2, type: TYPE_ID.Psychic, bp: 80 },
      makeField({ terrain: 'psychic' }),
    );
    expect(efHit.modifiers).toContain('Expanding Force 1.5×');

    const bbHit = calculateDamage(
      GARCHOMP,
      makeSide({ evs: [0, 0, 0, 0, 0, 252] }),
      BRONZONG,
      makeSide(),
      { id: 754, name: 'Bolt Beak', cat: 1, type: TYPE_ID.Electric, bp: 80 },
      makeField(),
    );
    expect(bbHit.modifiers).toContain('Bolt Beak 2×');

    const spHit = calculateDamage(
      BRONZONG,
      makeSide({ stages: [0, 0, 0, 2, 2, 0] }),
      GARCHOMP,
      makeSide(),
      { id: 500, name: 'Stored Power', cat: 2, type: TYPE_ID.Psychic, bp: 20 },
      makeField(),
    );
    expect(spHit.modifiers).toContain('Stored Power (100 BP)');

    const daHit = calculateDamage(
      GARCHOMP,
      makeSide({ ab: 'Dark Aura' }),
      BRONZONG,
      makeSide(),
      { id: 242, name: 'Crunch', cat: 1, type: TYPE_ID.Dark, bp: 80 },
      makeField(),
    );
    expect(daHit.modifiers).toContain('Dark Aura');

    const nfHit = calculateDamage(BRONZONG, makeSide({ ab: 'Neuroforce' }), GARCHOMP, makeSide(), iceBeam, makeField());
    expect(nfHit.modifiers).toContain('Neuroforce');

    const protoHit = calculateDamage(
      GARCHOMP,
      makeSide({ ab: 'Protosynthesis', evs: [0, 252, 0, 0, 0, 0] }),
      BRONZONG,
      makeSide(),
      { id: 89, name: 'Earthquake', cat: 1, type: TYPE_ID.Ground, bp: 100 },
      makeField({ weather: 'sun' }),
    );
    expect(protoHit.modifiers).toContain('Protosynthesis');
  });

  it('handles Foul Play, Stun Shock, variable/fixed BP, resist berries, Flying Gem Acrobatics, Aurora Veil, and custom BB2 abilities', () => {
    // Foul Play ignores attacker Choice Band / Huge Power and scales off target's Atk
    const fpMove = { id: 492, name: 'Foul Play', cat: 1, type: TYPE_ID.Dark, bp: 95 };
    const fpBase = calculateDamage(BRONZONG, makeSide(), HAXORUS, makeSide(), fpMove, makeField());
    const fpAtkBand = calculateDamage(
      BRONZONG,
      makeSide({ item: 'choiceband', ab: 'Huge Power' }),
      HAXORUS,
      makeSide(),
      fpMove,
      makeField(),
    );
    const fpDefHuge = calculateDamage(
      BRONZONG,
      makeSide(),
      HAXORUS,
      makeSide({ ab: 'Huge Power' }),
      fpMove,
      makeField(),
    );
    expect(fpAtkBand.hi).toBe(fpBase.hi);
    expect(fpDefHuge.hi).toBeGreaterThan(fpBase.hi * 1.8);

    // Stun Shock does NOT grant defensive 0.5x sound resistance (unlike Punk Rock)
    const hv = { id: 304, name: 'Hyper Voice', cat: 2, type: TYPE_ID.Normal, bp: 90 };
    const vsNeutral = calculateDamage(BRONZONG, makeSide(), GARCHOMP, makeSide(), hv, makeField());
    const amps = makeField({ amplifiers: true });
    const boosted = calculateDamage(BRONZONG, makeSide(), GARCHOMP, makeSide(), hv, amps);
    expect(boosted.hi).toBeGreaterThan(vsNeutral.hi);
    expect(calculateDamage(BRONZONG, makeSide(), GARCHOMP, makeSide({ ab: 'Soundproof' }), hv, amps).hi).toBe(0);
    const surf = { ...hv, name: 'Surf', id: 57, type: TYPE_ID.Water };
    expect(calculateDamage(BRONZONG, makeSide(), GARCHOMP, makeSide(), surf, amps).hi).toBe(
      calculateDamage(BRONZONG, makeSide(), GARCHOMP, makeSide(), surf, makeField()).hi,
    );
    const vsStunShock = calculateDamage(
      BRONZONG,
      makeSide(),
      GARCHOMP,
      makeSide({ ab: 'Stun Shock' }),
      hv,
      makeField(),
    );
    const vsPunkRock = calculateDamage(BRONZONG, makeSide(), GARCHOMP, makeSide({ ab: 'Punk Rock' }), hv, makeField());
    expect(vsStunShock.hi).toBe(vsNeutral.hi);
    expect(vsPunkRock.hi).toBeLessThan(vsNeutral.hi);

    // Fixed-damage & variable-BP moves (Seismic Toss, Super Fang, Gyro Ball, Dragon Energy)
    const sToss = calculateDamage(
      BRONZONG,
      makeSide({ lv: 75 }),
      GARCHOMP,
      makeSide(),
      { id: 69, name: 'Seismic Toss', cat: 1, type: TYPE_ID.Fighting, bp: 1 },
      makeField(),
    );
    expect(sToss.lo).toBe(75);
    expect(sToss.hi).toBe(75);

    const gBall = calculateDamage(
      BRONZONG,
      makeSide(),
      GARCHOMP,
      makeSide({ evs: [0, 0, 0, 0, 0, 252] }),
      { id: 360, name: 'Gyro Ball', cat: 1, type: TYPE_ID.Steel, bp: 1 },
      makeField(),
    );
    expect(gBall.effectiveBp).toBeGreaterThan(50);

    // Type-Resist Berry (Yache Berry halves SE Ice), Flying Gem + Acrobatics 2x, Aurora Veil
    const iceBeam = { id: 58, name: 'Ice Beam', cat: 2, type: TYPE_ID.Ice, bp: 90 };
    const noBerry = calculateDamage(BRONZONG, makeSide(), GARCHOMP, makeSide(), iceBeam, makeField());
    const yache = calculateDamage(
      BRONZONG,
      makeSide(),
      GARCHOMP,
      makeSide({ item: mapItemNameToCalcKey('Yache Berry') }),
      iceBeam,
      makeField(),
    );
    expect(yache.hi).toBeLessThan(noBerry.hi * 0.6);
    expect(yache.modifiers).toContain('Resist Berry 0.5×');

    const acroGem = calculateDamage(
      HAXORUS,
      makeSide({ item: mapItemNameToCalcKey('Flying Gem') }),
      BRONZONG,
      makeSide(),
      { id: 512, name: 'Acrobatics', cat: 1, type: TYPE_ID.Flying, bp: 55 },
      makeField(),
    );
    expect(acroGem.modifiers).toContain('Acrobatics 2×');
    expect(acroGem.modifiers).toContain('Type Gem');

    const veilHit = calculateDamage(
      BRONZONG,
      makeSide(),
      GARCHOMP,
      makeSide(),
      iceBeam,
      makeField({ auroraVeil: true }),
    );
    expect(veilHit.modifiers).toContain('Aurora Veil');
    expect(veilHit.hi).toBeLessThan(noBerry.hi * 0.6);

    // Active boss & custom BB2 abilities: Underdog, Good as Gold, Thunder Fist, Storm Commander, Nihil Core, Mega Sol
    const underdogHit = calculateDamage(
      BRONZONG,
      makeSide({ ab: 'Underdog' }),
      GARCHOMP,
      makeSide(),
      iceBeam,
      makeField(),
    );
    expect(underdogHit.modifiers).toContain('Underdog');
    expect(underdogHit.hi).toBeGreaterThan(noBerry.hi);

    const gagStatus = calculateDamage(
      BRONZONG,
      makeSide(),
      GARCHOMP,
      makeSide({ ab: 'Good as Gold' }),
      { id: 86, name: 'Thunder Wave', cat: 0, type: TYPE_ID.Electric, bp: 0 },
      makeField(),
    );
    expect(gagStatus.immune).toBe(true);
    expect(gagStatus.immuneReason).toBe('Good as Gold');

    const tfImm = calculateDamage(
      BRONZONG,
      makeSide(),
      GARCHOMP,
      makeSide({ ab: 'Thunder Fist' }),
      { id: 85, name: 'Thunderbolt', cat: 2, type: TYPE_ID.Electric, bp: 90 },
      makeField(),
    );
    expect(tfImm.immune).toBe(true);

    const scImm = calculateDamage(
      BRONZONG,
      makeSide(),
      GARCHOMP,
      makeSide({ ab: 'Storm Commander' }),
      { id: 57, name: 'Surf', cat: 2, type: TYPE_ID.Water, bp: 90 },
      makeField(),
    );
    expect(scImm.immune).toBe(true);

    const ncHit = calculateDamage(
      HAXORUS,
      makeSide({ ab: 'Nihil Core' }),
      { id: 282, name: 'Gardevoir', types: [TYPE_ID.Psychic, TYPE_ID.Fairy], baseStats: [68, 65, 65, 125, 115, 80] },
      makeSide({ stages: [0, 0, 2, 0, 0, 0] }),
      { id: 337, name: 'Dragon Claw', cat: 1, type: TYPE_ID.Dragon, bp: 85 },
      makeField(),
    );
    expect(ncHit.immune).toBe(false);
    expect(ncHit.modifiers).toContain('Nihil Core');

    const megaSolFire = calculateDamage(
      BRONZONG,
      makeSide({ ab: 'Mega Sol' }),
      HAXORUS,
      makeSide(),
      { id: 53, name: 'Flamethrower', cat: 2, type: TYPE_ID.Fire, bp: 90 },
      makeField(),
    );
    expect(megaSolFire.modifiers).toContain('Sun 1.5×');
  });

  it('enforces Foul Play Unaware, Mega Sol isolation, Canopy suppression, Stealth Rock breaking full-HP guards, Heavy Metal C parity, Unnerve vs Resist Berry, and Mold Breaker switch-in crit', () => {
    const foulPlay = { id: 492, name: 'Foul Play', cat: 1, type: TYPE_ID.Dark, bp: 95 };
    const fpNormal = calculateDamage(
      BRONZONG,
      makeSide(),
      HAXORUS,
      makeSide({ stages: [0, 2, 0, 0, 0, 0] }),
      foulPlay,
      makeField(),
    );
    const fpDefUnaware = calculateDamage(
      BRONZONG,
      makeSide(),
      HAXORUS,
      makeSide({ ab: 'Unaware', stages: [0, 2, 0, 0, 0, 0] }),
      foulPlay,
      makeField(),
    );
    const fpAtkUnaware = calculateDamage(
      BRONZONG,
      makeSide({ ab: 'Unaware' }),
      HAXORUS,
      makeSide({ stages: [0, 2, 0, 0, 0, 0] }),
      foulPlay,
      makeField(),
    );
    // Defender's Unaware does NOT suppress its own +2 Atk when hit by Foul Play; Attacker's Unaware DOES.
    expect(fpDefUnaware.hi).toBe(fpNormal.hi);
    expect(fpAtkUnaware.hi).toBeLessThan(fpNormal.hi);
    expect(fpAtkUnaware.modifiers).toContain('Unaware (Atk)');

    // Mega Sol does NOT grant Flower Gift SpD or Chlorophyll speed to the defender
    const msVsFg = calculateDamage(
      BRONZONG,
      makeSide({ ab: 'Mega Sol' }),
      HAXORUS,
      makeSide({ ab: 'Flower Gift' }),
      { id: 53, name: 'Flamethrower', cat: 2, type: TYPE_ID.Fire, bp: 90 },
      makeField(),
    );
    expect(msVsFg.modifiers).toContain('Sun 1.5×');
    expect(msVsFg.modifiers).not.toContain('Flower Gift SpD');
    const msVsChloroElectro = calculateDamage(
      BRONZONG,
      makeSide({ ab: 'Mega Sol' }),
      HAXORUS,
      makeSide({ ab: 'Chlorophyll' }),
      { id: 486, name: 'Electro Ball', cat: 2, type: TYPE_ID.Electric, bp: 1 },
      makeField(),
    );
    const plainElectro = calculateDamage(
      BRONZONG,
      makeSide(),
      HAXORUS,
      makeSide({ ab: 'Chlorophyll' }),
      { id: 486, name: 'Electro Ball', cat: 2, type: TYPE_ID.Electric, bp: 1 },
      makeField(),
    );
    expect(msVsChloroElectro.effectiveBp).toBe(plainElectro.effectiveBp);

    // Canopy suppresses weather in compareSpeeds and Sand SpD
    const rockDef: CalcMonSpec = {
      id: 248,
      name: 'Tyranitar',
      types: [TYPE_ID.Rock, TYPE_ID.Dark],
      baseStats: [100, 134, 110, 95, 100, 61],
    };
    const cmpSun = compareSpeeds(
      BRONZONG,
      makeSide({ ab: 'Canopy' }),
      HAXORUS,
      makeSide({ ab: 'Chlorophyll' }),
      makeField({ weather: 'sun' }),
    );
    const cmpClear = compareSpeeds(
      BRONZONG,
      makeSide({ ab: 'Canopy' }),
      HAXORUS,
      makeSide({ ab: 'Chlorophyll' }),
      makeField(),
    );
    expect(cmpSun.speB).toBe(cmpClear.speB);

    const canopyVsSandRock = calculateDamage(
      BRONZONG,
      makeSide({ ab: 'Canopy' }),
      rockDef,
      makeSide(),
      { id: 57, name: 'Surf', cat: 2, type: TYPE_ID.Water, bp: 90 },
      makeField({ weather: 'sand' }),
    );
    expect(canopyVsSandRock.modifiers).not.toContain('Sand SpD');

    // Stealth Rock breaks Tera Shell and Multiscale / Shadow Shield
    const iceBeam = { id: 58, name: 'Ice Beam', cat: 2, type: TYPE_ID.Ice, bp: 90 };
    const tsFull = calculateDamage(
      BRONZONG,
      makeSide(),
      GARCHOMP,
      makeSide({ ab: 'Tera Shell' }),
      iceBeam,
      makeField(),
    );
    const tsRocks = calculateDamage(
      BRONZONG,
      makeSide(),
      GARCHOMP,
      makeSide({ ab: 'Tera Shell' }),
      iceBeam,
      makeField({ stealthRock: true }),
    );
    expect(tsFull.modifiers).toContain('Tera Shell');
    expect(tsRocks.modifiers).not.toContain('Tera Shell');
    expect(tsRocks.eff).toBe(4);

    const msRocks = calculateDamage(
      BRONZONG,
      makeSide(),
      GARCHOMP,
      makeSide({ ab: 'Multiscale' }),
      iceBeam,
      makeField({ stealthRock: true }),
    );
    expect(msRocks.modifiers).not.toContain('Multiscale');

    // Heavy Metal mirrors OV167 CalcDefense: +25% Def on Physical moves & Psyshock (Event 0x3A flips category->1 before 0x3C), NOT attacker Body Press
    const bpNoHm = calculateDamage(
      BRONZONG,
      makeSide(),
      HAXORUS,
      makeSide(),
      { id: 776, name: 'Body Press', cat: 1, type: TYPE_ID.Fighting, bp: 80 },
      makeField(),
    );
    const bpWithHm = calculateDamage(
      BRONZONG,
      makeSide({ ab: 'Heavy Metal' }),
      HAXORUS,
      makeSide(),
      { id: 776, name: 'Body Press', cat: 1, type: TYPE_ID.Fighting, bp: 80 },
      makeField(),
    );
    expect(bpWithHm.hi).toBe(bpNoHm.hi);
    const psyVsHm = calculateDamage(
      BRONZONG,
      makeSide(),
      HAXORUS,
      makeSide({ ab: 'Heavy Metal' }),
      { id: 473, name: 'Psyshock', cat: 2, type: TYPE_ID.Psychic, bp: 80 },
      makeField(),
    );
    expect(psyVsHm.modifiers).toContain('Heavy Metal Def');

    // Newly added Sheer Force & Reckless moves (Blaze Kick, Pyro Ball, Draco Barrage)
    const sfPyro = calculateDamage(
      HAXORUS,
      makeSide({ ab: 'Sheer Force' }),
      BRONZONG,
      makeSide(),
      { id: 780, name: 'Pyro Ball', cat: 1, type: TYPE_ID.Fire, bp: 120 },
      makeField(),
    );
    expect(sfPyro.modifiers).toContain('Sheer Force');
    const rkDraco = calculateDamage(
      HAXORUS,
      makeSide({ ab: 'Reckless' }),
      BRONZONG,
      makeSide(),
      { id: 658, name: 'Draco Barrage', cat: 1, type: TYPE_ID.Dragon, bp: 120 },
      makeField(),
    );
    expect(rkDraco.modifiers).toContain('Reckless');

    // Unnerve blocks Resist Berry
    const yache = mapItemNameToCalcKey('Yache Berry');
    const berryBlocked = calculateDamage(
      BRONZONG,
      makeSide({ ab: 'Unnerve' }),
      GARCHOMP,
      makeSide({ item: yache }),
      iceBeam,
      makeField(),
    );
    expect(berryBlocked.modifiers).not.toContain('Resist Berry 0.5×');

    // rankGen5SwitchIn: Mold Breaker ignores Battle Armor for always-crit moves & uses effMoveType for pinch
    const swCrit = rankGen5SwitchIn(
      BRONZONG,
      makeSide({ ab: 'Battle Armor' }),
      [
        {
          mon: HAXORUS,
          side: makeSide({ ab: 'Mold Breaker' }),
          personalIndex: 612,
          moves: [{ id: 818, name: 'Wicked Blow', type: TYPE_ID.Dark, cat: 1, bp: 75 }],
        },
        {
          mon: HAXORUS,
          side: makeSide({ ab: 'Rivalry' }),
          personalIndex: 612,
          moves: [{ id: 818, name: 'Wicked Blow', type: TYPE_ID.Dark, cat: 1, bp: 75 }],
        },
      ],
      makeField(),
    );
    expect(swCrit[0]?.slotIndex).toBe(0);
    expect(swCrit[0]?.aiScore ?? 0).toBeGreaterThan(swCrit[1]?.aiScore ?? 0);

    // mapItemNameToCalcKey preserves Booster Energy, Wide Lens, Mega Stones, and generic held items for Knock Off / Acrobatics / Unburden
    const beBoost = calculateDamage(
      HAXORUS,
      makeSide({ ab: 'Protosynthesis', item: mapItemNameToCalcKey('Booster Energy') }),
      BRONZONG,
      makeSide(),
      { id: 337, name: 'Dragon Claw', cat: 1, type: TYPE_ID.Dragon, bp: 85 },
      makeField(),
    );
    expect(beBoost.modifiers).toContain('Protosynthesis');

    const wlPop = calculateDamage(
      GARCHOMP,
      makeSide({ item: mapItemNameToCalcKey('Wide Lens') }),
      HAXORUS,
      makeSide(),
      { id: 860, name: 'Population Bomb', cat: 1, type: TYPE_ID.Normal, bp: 20 },
      makeField(),
    );
    expect(wlPop.modifiers).toContain('Population Bomb (~9-Hit)');

    const koSitrus = calculateDamage(
      GARCHOMP,
      makeSide(),
      HAXORUS,
      makeSide({ item: mapItemNameToCalcKey('Sitrus Berry') }),
      { id: 282, name: 'Knock Off', cat: 1, type: TYPE_ID.Dark, bp: 65 },
      makeField(),
    );
    expect(koSitrus.modifiers).toContain('Knock Off 1.5×');

    const koMappedMega = calculateDamage(
      GARCHOMP,
      makeSide(),
      HAXORUS,
      makeSide({ item: mapItemNameToCalcKey('Garchompite') }),
      { id: 282, name: 'Knock Off', cat: 1, type: TYPE_ID.Dark, bp: 65 },
      makeField(),
    );
    expect(koMappedMega.modifiers).not.toContain('Knock Off 1.5×');

    const acroHeldOther = calculateDamage(
      GARCHOMP,
      makeSide({ item: mapItemNameToCalcKey('Rocky Helmet') }),
      HAXORUS,
      makeSide(),
      { id: 512, name: 'Acrobatics', cat: 1, type: TYPE_ID.Flying, bp: 55 },
      makeField(),
    );
    expect(acroHeldOther.modifiers).not.toContain('Acrobatics 2×');

    expect(
      computeEffectiveSpeed(
        GARCHOMP,
        makeSide({ ab: 'Unburden', item: mapItemNameToCalcKey('White Herb') }),
        '',
        false,
      ),
    ).toBe(computeEffectiveSpeed(GARCHOMP, makeSide({ item: '' }), '', false));

    // Grassy Terrain halves Earthquake/Bulldoze/Magnitude against grounded defenders
    const eqClear = calculateDamage(
      GARCHOMP,
      makeSide(),
      BRONZONG,
      makeSide({ ab: 'Heatproof' }),
      { id: 89, name: 'Earthquake', cat: 1, type: TYPE_ID.Ground, bp: 100 },
      makeField(),
    );
    const eqGrassy = calculateDamage(
      GARCHOMP,
      makeSide(),
      BRONZONG,
      makeSide({ ab: 'Heatproof' }),
      { id: 89, name: 'Earthquake', cat: 1, type: TYPE_ID.Ground, bp: 100 },
      makeField({ terrain: 'grassy' }),
    );
    expect(eqGrassy.modifiers).toContain('Grassy Terrain 0.5×');
    expect(eqGrassy.hi).toBeLessThan(Math.floor(eqClear.hi * 0.6));
  });
});

it('matches Boundless two-layer Spikes rounding and keeps lethal entry below support', () => {
  const side = makeSide({ liveHp: 43, liveStats: [256, 100, 100, 100, 100, 100] });
  const field = makeField({ spikes: 2 });
  expect(switchEntry(HAXORUS, side, field).chip).toBe(43);
  expect(switchEntry(HAXORUS, { ...side, item: 'heavydutyboots' }, field).chip).toBe(0);
  const ranks = rankGen5SwitchIn(
    GARCHOMP,
    makeSide(),
    [
      {
        mon: HAXORUS,
        side,
        personalIndex: 612,
        moves: [{ id: 200, name: 'Outrage', type: TYPE_ID.Dragon, cat: 1, bp: 120 }],
      },
      { mon: BRONZONG, side: makeSide(), personalIndex: 437, moves: [] },
    ],
    field,
  );
  expect(ranks.map((r) => r.rankScore)).toEqual([2, 1]);
});
