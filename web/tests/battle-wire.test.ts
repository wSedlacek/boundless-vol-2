import { describe, expect, test } from 'bun:test';
import {
  BATTLE_MON_FLAGS,
  applyLiveBattleUpdate,
  decodeBattleMon,
  formatGenderBadgeHtml,
  formatGenderChar,
  formatGenderLabel,
  formatGenderSuffix,
  normalizeLiveBattle,
  normalizeMonGender,
  normalizeWireMon,
} from '../src/lib/profile/battle-wire';

const identitySpecies = (id: number) => id;

describe('Unova Link LiveSync v2 battle wire protocol', () => {
  test('decodes compact wild battle with full details including gender, shiny, IVs, moves, PP', () => {
    const raw = {
      type: 'battle_start',
      kind: 'wild',
      style: 'single',
      zoneId: 445,
      turn: 1,
      ally: [
        {
          i: 0,
          p: 0,
          sp: 501,
          lv: 15,
          g: 0,
          sh: 1,
          h: [42, 45],
          bs: [24, 20, 26, 19, 21],
          tp: [10],
          ab: 67,
          it: 234,
          nt: 3,
          mv: [55, 33],
          pp: [25, 35],
          mp: [25, 35],
          iv: [31, 28, 20, 31, 15, 30],
          bl: 4,
          pid: '12345678',
          nk: 'Shell',
          ot: 'Nate',
          fl: BATTLE_MON_FLAGS.NICKNAMED | BATTLE_MON_FLAGS.APPEARED,
        },
      ],
      foe: [
        {
          i: 0,
          p: 0,
          sp: 447,
          lv: 7,
          g: 1,
          sh: 1,
          h: [24, 24],
          bs: [16, 12, 11, 12, 15],
          tp: [1],
          ab: 39,
          nt: 13,
          mv: [98, 68],
          pp: [30, 20],
          mp: [30, 20],
          iv: [31, 31, 18, 4, 22, 31],
          pid: 'cafebabe',
          ml: 445,
        },
      ],
    };

    const battle = normalizeLiveBattle(raw, identitySpecies);
    expect(battle).not.toBeNull();
    expect(battle?.kind).toBe('wild');
    expect(battle?.style).toBe('single');
    expect(battle?.trainers).toEqual([]);
    expect(battle?.ally).toHaveLength(1);
    expect(battle?.foe).toHaveLength(1);
    expect(battle?.opponents).toEqual(battle?.foe);

    const wild = battle!.foe![0]!;
    expect(wild.species).toBe(447);
    expect(wild.gender).toBe(1);
    expect(wild.shiny).toBe(true);
    expect(wild.activeSlot).toBe(0);
    expect(wild.hp).toBe(24);
    expect(wild.maxHp).toBe(24);
    expect(wild.stats).toEqual([16, 12, 11, 12, 15]);
    expect(wild.types).toEqual([1]);
    expect(wild.ability).toBe(39);
    expect(wild.nature).toBe(13);
    expect(wild.moves).toEqual([98, 68]);
    expect(wild.pp).toEqual([30, 20]);
    expect(wild.maxPp).toEqual([30, 20]);
    expect(wild.ivs).toEqual([31, 31, 18, 4, 22, 31]);
    expect(wild.evs).toEqual([0, 0, 0, 0, 0, 0]);
    expect(wild.hasFullDetails).toBe(true);

    const lead = battle!.ally![0]!;
    expect(lead.nickname).toBe('Shell');
    expect(lead.isNicknamed).toBe(true);
    expect(lead.appeared).toBe(true);
    expect(lead.heldItem).toBe(234);
  });

  test('applies sparse battle_update deltas for damage, switches, Mega Evolution, and stage resets', () => {
    const start = normalizeLiveBattle(
      {
        kind: 'trainer',
        style: 'single',
        zoneId: 14,
        turn: 1,
        trainers: [108],
        ally: [
          {
            i: 0,
            p: 0,
            sp: 6,
            lv: 50,
            g: 0,
            h: [153, 153],
            ab: 66,
            it: 660,
            nt: 13,
            mv: [53],
            pp: [15],
            iv: [31, 31, 31, 31, 31, 31],
          },
          {
            i: 1,
            sp: 447,
            lv: 48,
            g: 1,
            h: [120, 120],
            ab: 39,
            nt: 3,
            mv: [396],
            pp: [20],
            iv: [20, 31, 15, 10, 18, 31],
          },
        ],
        foe: [
          {
            i: 0,
            p: 0,
            sp: 506,
            lv: 48,
            g: 1,
            h: [130, 130],
            ab: 22,
            nt: 3,
            mv: [36],
            pp: [20],
            iv: [20, 20, 20, 20, 20, 20],
          },
          {
            i: 1,
            sp: 504,
            lv: 49,
            g: 0,
            h: [125, 125],
            ab: 50,
            nt: 0,
            mv: [44],
            pp: [25],
            iv: [20, 20, 20, 20, 20, 20],
          },
        ],
      },
      identitySpecies,
    );

    // Mega evolve + boost + damage + paralysis
    const turn2 = applyLiveBattleUpdate(
      start,
      {
        type: 'battle_update',
        turn: 2,
        a: [{ i: 0, fm: 1, ab: 181, tp: [9, 15], bs: [150, 131, 150, 105, 152], pp: [14], sg: [1, 0, 0, 0, 1, 0, 0] }],
        f: [{ i: 0, h: [42, 130], st: 1 }],
      },
      identitySpecies,
    );
    expect(turn2?.turn).toBe(2);
    expect(turn2?.ally?.[0]?.form).toBe(1);
    expect(turn2?.ally?.[0]?.ability).toBe(181);
    expect(turn2?.ally?.[0]?.types).toEqual([9, 15]);
    expect(turn2?.ally?.[0]?.pp).toEqual([14]);
    expect(turn2?.ally?.[0]?.stages).toEqual([1, 0, 0, 0, 1, 0, 0]);
    expect(turn2?.ally?.[0]?.ivs).toEqual([31, 31, 31, 31, 31, 31]); // preserved across delta!
    expect(turn2?.foe?.[0]?.hp).toBe(42);
    expect(turn2?.foe?.[0]?.status).toBe(1);

    // Switch out + stage reset + foe faint + next foe sends in
    const turn3 = applyLiveBattleUpdate(
      turn2,
      {
        type: 'battle_update',
        turn: 3,
        a: [
          { i: 0, p: -1, sg: [] },
          { i: 1, p: 0 },
        ],
        f: [
          { i: 0, p: -1, h: [0, 130], st: 0 },
          { i: 1, p: 0 },
        ],
      },
      identitySpecies,
    );
    expect(turn3?.ally?.[0]?.activeSlot).toBe(-1);
    expect(turn3?.ally?.[0]?.stages).toEqual([0, 0, 0, 0, 0, 0, 0]);
    expect(turn3?.ally?.[1]?.activeSlot).toBe(0);
    expect(turn3?.foe?.[0]?.hp).toBe(0);
    expect(turn3?.foe?.[0]?.activeSlot).toBe(-1);
    expect(turn3?.foe?.[0]?.status).toBe(0);
    expect(turn3?.foe?.[1]?.activeSlot).toBe(0);
  });

  test('remains backwards compatible with legacy v1 opponents payloads and compact j_mon defaults', () => {
    const legacy = normalizeLiveBattle(
      {
        type: 'battle_start',
        kind: 'trainer',
        trainers: [165],
        zoneId: 14,
        opponents: [{ species: 506, form: 0, level: 11 }],
      },
      identitySpecies,
    );
    expect(legacy?.foe).toHaveLength(1);
    expect(legacy?.foe?.[0]?.species).toBe(506);
    expect(legacy?.foe?.[0]?.level).toBe(11);
    expect(legacy?.foe?.[0]?.hasFullDetails).toBe(false);

    const compactMon = normalizeWireMon(
      { slot: 0, species: 501, gender: 0, level: 12, ability: 67, nature: 3, ivs: [10, 20, 30, 15, 12, 25] },
      identitySpecies,
    );
    expect(compactMon.form).toBe(0);
    expect(compactMon.shiny).toBe(false);
    expect(compactMon.egg).toBe(false);
    expect(compactMon.heldItem).toBe(0);
    expect(compactMon.evs).toEqual([0, 0, 0, 0, 0, 0]);
    expect(compactMon.moves).toEqual([]);
    expect(compactMon.nickname).toBe('');

    const decoded = decodeBattleMon({ species: 25, level: 5 }, identitySpecies, 2);
    expect(decoded.slot).toBe(2);
    expect(decoded.gender).toBe(2);
    expect(decoded.shiny).toBe(false);
  });

  test('normalizes and formats Pokémon gender values consistently across UI surfaces', () => {
    expect(normalizeMonGender(0)).toBe(0);
    expect(normalizeMonGender('M')).toBe(0);
    expect(normalizeMonGender(1)).toBe(1);
    expect(normalizeMonGender('F')).toBe(1);
    expect(normalizeMonGender(2)).toBe(2);
    expect(normalizeMonGender(null)).toBe(2);
    expect(normalizeMonGender(undefined)).toBe(2);

    expect(formatGenderChar(0)).toBe('♂');
    expect(formatGenderChar(1)).toBe('♀');
    expect(formatGenderChar(2)).toBe('');
    expect(formatGenderSuffix(0)).toBe(' ♂');
    expect(formatGenderSuffix(1)).toBe(' ♀');
    expect(formatGenderSuffix(null)).toBe('');
    expect(formatGenderLabel(0)).toBe('Male');
    expect(formatGenderLabel(1)).toBe('Female');
    expect(formatGenderLabel(2)).toBe('Genderless');

    const maleBadge = formatGenderBadgeHtml(0);
    expect(maleBadge).toContain('♂');
    expect(maleBadge).toContain('title="Male"');
    const femaleBadge = formatGenderBadgeHtml('F');
    expect(femaleBadge).toContain('♀');
    expect(femaleBadge).toContain('title="Female"');
    expect(formatGenderBadgeHtml(2)).toBe('');
  });
});
