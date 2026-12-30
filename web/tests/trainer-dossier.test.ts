import { esc } from '../src/lib/text-utils';
import { readFileSync } from 'node:fs';
import { required } from '../src/lib/required';
import { describe, expect, test } from 'bun:test';
import {
  cleanTrainerName,
  trainerAdvice,
  rosterKeys,
  partySlots,
  cleanTrainerRole,
  computeMonDefense,
  computeTeamScouting,
  findTrainerBadge,
  formatNatureHint,
  getFormatMeta,
  resolveDifficultyTid,
  speedNotes,
} from '../src/lib/trainer-dossier';
import type { DexEntry, GymBadgeMeta, TrainerMon, TrainerRec } from '../src/lib/types';

const mkMon = (name: string, t: Array<number>, ab: string, lv: number, spe: number, bst: number, mg = 0) => ({
  k: name,
  tm: {
    tr: 'Bugsy',
    md: '',
    f: 'SINGLE',
    tid: 1108,
    i: 1,
    lv,
    dd: 4,
    ab,
    it: '',
    mvs: [],
    st: [200, 150, 150, 100, 150, spe],
    bs: [70, 70, 70, 70, 70, 70],
    nat: 'Adamant',
    pi: 1,
    mi: 3,
    iv: [31, 31, 31, 31, 31, 31],
    ev: [0, 0, 0, 0, 0, 0],
    mg,
  } as TrainerMon,
  p: {
    i: 1,
    d: 1,
    n: name,
    s: name,
    t,
    bs: [70, 70, 70, 70, 70, 70],
    st: [70, 70, 70, 70, 70, 70, bst],
    ab: [ab],
  } satisfies DexEntry,
});

// Minimal 18-type matrix subset for deterministic unit testing
const TYPES = [
  'Normal',
  'Fighting',
  'Flying',
  'Poison',
  'Ground',
  'Rock',
  'Bug',
  'Ghost',
  'Steel',
  'Fire',
  'Water',
  'Grass',
  'Electric',
  'Psychic',
  'Ice',
  'Dragon',
  'Dark',
  'Fairy',
];

function makeTypeEff(): Array<number>[] {
  const m = Array.from({ length: 18 }, () => Array(18).fill(1));

  const set = (atk: string, def: string, val: number) => {
    required(m[TYPES.indexOf(atk)])[TYPES.indexOf(def)] = val;
  };

  // Relevant interactions for Bugsy's team (Water/Bug, Bug/Dragon, Bug/Rock, Bug/Steel) + Levitate
  set('Rock', 'Bug', 2);
  set('Rock', 'Flying', 2);
  set('Rock', 'Steel', 0.5);
  set('Fire', 'Bug', 2);
  set('Fire', 'Steel', 2);
  set('Fire', 'Water', 0.5);
  set('Fire', 'Rock', 0.5);
  set('Fire', 'Dragon', 0.5);
  set('Flying', 'Bug', 2);
  set('Flying', 'Fighting', 2);
  set('Flying', 'Rock', 0.5);
  set('Flying', 'Steel', 0.5);
  set('Electric', 'Water', 2);
  set('Electric', 'Dragon', 0.5);
  set('Ice', 'Dragon', 2);
  set('Ice', 'Water', 0.5);
  set('Ice', 'Steel', 0.5);
  set('Ground', 'Steel', 2);
  set('Ground', 'Bug', 0.5);

  return m;
}

describe('trainer-dossier helpers', () => {
  test('normalizes uppercase battle formats and boss accents', () => {
    expect(getFormatMeta('SINGLE', false)).toEqual({
      key: 'single',
      label: 'Single',
      cls: 'f-single',
      accent: '#3b82f6',
    });
    expect(getFormatMeta('SINGLE', true)).toEqual({
      key: 'single',
      label: 'Single',
      cls: 'f-single',
      accent: '#f59e0b',
    });
    expect(getFormatMeta('DOUBLE', true)).toEqual({
      key: 'double',
      label: 'Double',
      cls: 'f-double',
      accent: '#8b5cf6',
    });
    expect(getFormatMeta('TRIPLE', false).cls).toBe('f-triple');
    expect(getFormatMeta('ROTATION', false).cls).toBe('f-rotation');
  });

  test('cleans difficulty suffixes from trainer names and roles', () => {
    expect(cleanTrainerName('Cheren (Challenge)')).toBe('Cheren');
    expect(cleanTrainerName('Iris (Normal)')).toBe('Iris');
    expect(cleanTrainerName('Bugsy')).toBe('Bugsy');
    expect(cleanTrainerRole('Hive Badge · Normal')).toBe('Hive Badge');
    expect(cleanTrainerRole('Elite Four · SW · Challenge')).toBe('Elite Four · SW');
  });

  test('matches Gym Badges by anchor or role name', () => {
    const badges: Array<GymBadgeMeta> = [
      { slug: 'hive', boss: 'bugsy', name: 'Hive Badge', leader: 'Bugsy', region: 'Johto' },
      { slug: 'basic', boss: 'cheren', name: 'Basic Badge', leader: 'Cheren', region: 'Unova' },
    ];

    const bugsy: TrainerRec = { n: 'Bugsy', r: 'Hive Badge · Normal', f: 'SINGLE', k: [], a: 'boss-bugsy' };

    expect(findTrainerBadge(bugsy, badges)?.slug).toBe('hive');

    const grunt: TrainerRec = { n: 'Plasma Grunt', r: 'Regular', f: 'SINGLE', k: [] };

    expect(findTrainerBadge(grunt, badges)).toBeNull();
  });

  test('resolves paired Normal <-> Challenge trainer IDs cleanly', () => {
    const trainers: Record<string, TrainerRec> = {
      '156': { n: 'Cheren (Normal)', r: 'Basic Badge · Normal', f: 'SINGLE', k: [], a: 'boss-cheren' },
      '764': { n: 'Cheren (Challenge)', r: 'Basic Badge · Challenge', f: 'SINGLE', k: [], a: 'boss-cheren' },
      '1108': { n: 'Bugsy', r: 'Hive Badge · Normal', f: 'SINGLE', k: [], a: 'boss-bugsy' },
    };

    expect(resolveDifficultyTid('156', 'challenge', trainers)).toBe('764');
    expect(resolveDifficultyTid('764', 'normal', trainers)).toBe('156');
    expect(resolveDifficultyTid('764', 'easy', trainers)).toBe('156');
    expect(resolveDifficultyTid('1108', 'challenge', trainers)).toBe('1108');
  });

  test('resolves multi-phase bosses sharing a section anchor by base name first', () => {
    const trainers: Record<string, TrainerRec> = {
      '1235': {
        n: 'Team Flare Boss Lysandre #1 (Normal)',
        r: 'Team Flare Boss · Route 12',
        f: 'SINGLE',
        k: [],
        a: 'sd-tr-1235',
      },
      '941': {
        n: 'Team Flare Boss Lysandre #1 (Challenge)',
        r: 'Team Flare Boss · Route 12 · Challenge',
        f: 'SINGLE',
        k: [],
        a: 'sd-tr-1235',
      },
      '1236': {
        n: 'Team Flare Boss Lysandre #2 (Normal)',
        r: 'Team Flare Boss · Route 12',
        f: 'SINGLE',
        k: [],
        a: 'sd-tr-1235',
      },
      '949': {
        n: 'Team Flare Boss Lysandre #2 (Challenge)',
        r: 'Team Flare Boss · Route 12 · Challenge',
        f: 'SINGLE',
        k: [],
        a: 'sd-tr-1235',
      },
    };

    expect(resolveDifficultyTid('1235', 'challenge', trainers)).toBe('941');
    expect(resolveDifficultyTid('941', 'normal', trainers)).toBe('1235');
    expect(resolveDifficultyTid('1236', 'challenge', trainers)).toBe('949');
    expect(resolveDifficultyTid('949', 'normal', trainers)).toBe('1236');
  });

  test('formats nature stat modifiers', () => {
    expect(formatNatureHint('Careful', 4, 3)).toEqual({
      name: 'Careful',
      boost: 'SpD',
      drop: 'SpA',
      summary: '+SpD −SpA',
    });
    expect(formatNatureHint('Hardy', -1, -1)).toEqual({
      name: 'Hardy',
      boost: '',
      drop: '',
      summary: 'Neutral',
    });
  });

  test('computes per-mon defense factoring active battle abilities', () => {
    const eff = makeTypeEff();
    // Araquanid (Water/Bug) with Water Bubble takes 0.5x from Fire, 2x from Rock/Flying/Electric
    const araq = computeMonDefense([10, 6], 'Water Bubble', TYPES, eff);

    expect(araq.mults[TYPES.indexOf('Fire')]).toBe(0.5);
    expect(araq.doubleWeak).toContain(TYPES.indexOf('Rock'));
    expect(araq.doubleWeak).toContain(TYPES.indexOf('Flying'));
    expect(araq.doubleWeak).toContain(TYPES.indexOf('Electric'));

    // Mega Scizor (Bug/Steel) is 4x weak to Fire
    const scizor = computeMonDefense([6, 8], 'Technician', TYPES, eff);

    expect(scizor.quadWeak).toEqual([TYPES.indexOf('Fire')]);
    expect(scizor.doubleWeak).toEqual([]);

    // Levitate grants Ground immunity (0x)
    const levMon = computeMonDefense([8], 'Levitate', TYPES, eff);

    expect(levMon.immunities).toContain(TYPES.indexOf('Ground'));
    expect(levMon.weakAll.some((w) => w.ti === TYPES.indexOf('Ground'))).toBe(false);
  });

  test('aggregates team scouting metrics and shared weaknesses', () => {
    const eff = makeTypeEff();

    const summary = computeTeamScouting(
      [
        mkMon('Araquanid', [10, 6], 'Water Bubble', 72, 85, 480),
        mkMon('Yanmega', [6, 15], 'Speed Boost', 72, 218, 525),
        mkMon('Mega Scizor', [6, 8], 'Technician', 74, 132, 600, 1),
      ],
      TYPES,
      eff,
    );

    expect(summary.count).toBe(3);
    expect(summary.minLv).toBe(72);
    expect(summary.maxLv).toBe(74);
    expect(summary.minSpe).toBe(85);
    expect(summary.maxSpe).toBe(218);
    expect(summary.fastestName).toBe('Yanmega');
    expect(summary.avgBst).toBe(535);
    expect(summary.hasMega).toBe(true);
    expect(summary.hasDiffScaling).toBe(true);

    // Rock hits Araquanid (2x) and Yanmega (2x); Flying hits Araquanid (2x) and Yanmega (2x)
    const rockEntry = summary.weaknesses.find((w) => w.ti === TYPES.indexOf('Rock'));

    expect(rockEntry?.count).toBe(2);
  });

  test('recognizes Eelevate as Ground immunity on Mega Eelektross', () => {
    const eff = makeTypeEff();
    const groundTi = TYPES.indexOf('Ground');
    const elecTi = TYPES.indexOf('Electric');
    required(eff[groundTi])[elecTi] = 2;
    const def = computeMonDefense([elecTi], 'Eelevate', TYPES, eff);
    expect(def.immunities).toContain(groundTi);
    expect(def.mults[groundTi]).toBe(0);
  });
});

describe('trainer speed notes', () => {
  const mon = {
    st: [126, 138, 79, 49, 55, 102],
    lv: 35,
    pi: 5,
    mi: 3,
    iv: [14, 22, 14, 14, 14, 22],
    ev: [0, 116, 0, 0, 0, 104],
    ab: 'Sand Rush',
    it: 'Excadrite',
    mg: 1,
    preMegaSpe: 88,
  };
  test('uses the original Speed and nature for Sand Rush before Mega Evolution', () => {
    expect(speedNotes(mon)).toBe('Before Mega 91 · In sand 182 · Mega Speed 102');
    expect(speedNotes({ ...mon, preMegaSpe: 0 })).toBe('Mega Speed 102');
  });
  test('reports ordinary and boosted speeds separately', () => {
    const normal = { ...mon, mg: 0, st: [0, 0, 0, 0, 0, 35], it: '', ab: 'Technician' };
    expect(speedNotes(normal)).toBe('Speed 35');
    expect(speedNotes({ ...normal, it: 'Choice Scarf' }, false, true)).toContain('Tailwind 104');
    expect(speedNotes(normal, false, false, true)).toContain('equal priority');
    expect(speedNotes({ ...normal, ab: 'Competitive' })).toContain('Intimidate');
    expect(speedNotes(normal, true)).toContain('bring 54 Speed');
    expect(speedNotes({ ...normal, st: [0, 0, 0, 0, 0, 34] }, true)).toContain('bring 53 Speed');
    expect(speedNotes({ ...normal, it: 'Choice Scarf' })).toBe('Speed 35 · With Scarf 52');
    expect(speedNotes({ ...normal, ab: 'Swift Swim' })).toBe('Speed 35 · In rain 70');
  });
});

const parties: Record<string, TrainerMon> = JSON.parse(
  readFileSync(new URL('../src/lib/unwritten-parties.json', import.meta.url), 'utf8'),
);

test('Unwritten selects full compiled parties and retains the map trainer for scaling', () => {
  const lookup = (key: string) => parties[key];
  expect(rosterKeys(560, lookup)).toHaveLength(4);
  const keys = rosterKeys(337, lookup);
  expect(partySlots(keys, false, lookup)).toHaveLength(2);
  const challenge = partySlots(keys, true, lookup);
  expect(challenge.map(({ k }) => k)).toEqual(['908:0', '908:1', '908:2']);
  expect(challenge.every(({ mon }) => mon.tid === 337 && mon.dd === parties['337:0']!.dd)).toBe(true);
  expect(parties['772:0']!.mvs).toEqual([89, 809, 776, 446]);
});

test('all Unwritten Challenge plans and responses have localizable text nodes', () => {
  const dictionaries = ['es', 'fr', 'it', 'ja'].map(
    (lang) =>
      JSON.parse(readFileSync(new URL(`../public/i18n/${lang}.json`, import.meta.url), 'utf8')) as Record<
        string,
        string
      >,
  );
  const plans = Object.entries(parties).filter(([, mon]) => mon.tough);
  expect(plans).toHaveLength(78);
  for (const [, mon] of plans) {
    const watch = required(mon.tough);
    const html = trainerAdvice(watch, 'challenge');
    expect(trainerAdvice(watch, 'normal')).toBe(esc(watch.tip ?? ''));
    for (const text of [watch.plan, ...watch.responses]) {
      expect(html).toContain(`<span>${esc(text)}</span>`);
      for (const dict of dictionaries) {
        expect(dict[text]).toBeTruthy();
      }
    }
  }
});
