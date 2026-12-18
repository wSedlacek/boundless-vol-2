import { expect, test } from 'bun:test';
import { buildUniversalSearchIndex, queryUniversalSearch } from '../src/lib/universal-search';
import { readFileSync } from 'node:fs';
import {
  answerCounts,
  cheren,
  findings,
  firstEncounterChance,
  laws,
  regions,
  roxieAreas,
  schools,
} from '../src/lib/methodology';
import { parseLocation, routeFromViewTarget, routeToViewTarget, isNonGuidePath } from '../src/lib/router';

test('methodology deep links survive navigation in both directions', () => {
  const route = parseLocation({ pathname: '/methodology', hash: '#methodology-laws', search: '' });
  expect(isNonGuidePath('/methodology')).toBe(true);
  expect(route).toEqual({ view: 'methodology', anchor: 'methodology-laws' });
  const { view, targetId } = routeToViewTarget(route);
  expect(routeFromViewTarget(view, targetId)).toEqual(route);
});

test('study and audit charts match their published totals', () => {
  expect(laws).toHaveLength(13);
  expect(schools.reduce((sum, school) => sum + school.battles, 0)).toBe(2140);
  expect(findings.reduce((sum, finding) => sum + finding.count, 0)).toBe(1040);
});

test('regional chart matches active Redux trainer parties', () => {
  type Trainer = { region: string; role?: string; pokemon: { item?: string }[] };
  const { trainers }: { trainers: Trainer[] } = JSON.parse(
    readFileSync(new URL('../../data/redux/trainers_routes.json', import.meta.url), 'utf8'),
  );
  for (const region of regions) {
    const active = trainers.filter((t) => t.region === region.name && t.role !== 'unused_placeholder');
    const slots = active.flatMap((t) => t.pokemon);
    expect(active).toHaveLength(region.trainers);
    expect(slots).toHaveLength(region.slots);
    expect(slots.filter((m) => m.item)).toHaveLength(region.items);
  }
});

test('universal search opens the methodology view', () => {
  const index = buildUniversalSearchIndex({
    dexList: [],
    moves: {},
    tmStd: {},
    tmExt: {},
    itemsDb: {},
    abilitiesDb: {},
    trainers: {},
    mapsMeta: {},
    types: [],
  });
  const hit = queryUniversalSearch(index, 'methodology').items.find((it) => it.entry.uid === 'sec:methodology');
  expect(hit?.entry.action).toEqual({ kind: 'view', view: 'methodology' });
});
test('the preparation chart accounts for every recommended build in the curriculum', () => {
  type Milestone = { name: string; intended_solutions: { species: string; source_enc_id: number }[] };
  const { milestones }: { milestones: Milestone[] } = JSON.parse(
    readFileSync(new URL('../../data/redux/curriculum.json', import.meta.url), 'utf8'),
  );
  const counts = new Map<number, number>();
  for (const { intended_solutions } of milestones) {
    counts.set(intended_solutions.length, (counts.get(intended_solutions.length) ?? 0) + 1);
  }
  expect([...counts].sort(([a], [b]) => a - b).map(([answers, battles]) => ({ answers, battles }))).toEqual(
    answerCounts,
  );
  expect(milestones.flatMap((m) => m.intended_solutions)).toHaveLength(214);
  const roxie = milestones.find((m) => m.name.startsWith('Roxie '))!;
  expect(
    [46, 45].map((id) =>
      roxie.intended_solutions
        .filter((s) => s.source_enc_id === id)
        .map((s) => s.species)
        .join(' · '),
    ),
  ).toEqual(roxieAreas.map((area) => area.options));
});

test('first encounter odds count each area once and allow spent encounters', () => {
  expect(firstEncounterChance(roxieAreas.map((area) => area.chance))).toBe(68.5);
  expect(firstEncounterChance([65])).toBe(65);
  expect(firstEncounterChance([10])).toBe(10);
  expect(firstEncounterChance([])).toBe(0);
});

test('Cheren comparison shows the actual party order, moves and held items for each mode', () => {
  type Trainer = { name: string; mode: string; pokemon: { species: string; item?: string; moves: string[] }[] };
  const { trainers }: { trainers: Trainer[] } = JSON.parse(
    readFileSync(new URL('../../data/redux/trainers_unova.json', import.meta.url), 'utf8'),
  );
  for (const fight of cheren) {
    const trainer = trainers.find((t) => t.name === 'Cheren' && t.mode === fight.mode);
    expect(
      trainer?.pokemon.map((mon) => [mon.species, mon.moves.join(' · '), ...(mon.item ? [mon.item] : [])]),
    ).toEqual(fight.team.map((member) => [...member]));
  }
});

test('the testing section covers each registered balance check and links its evidence', async () => {
  const { audits, doctrine } = await import('../src/lib/methodology-testing');
  const read = (path: string) => readFileSync(new URL('../../' + path, import.meta.url), 'utf8');
  const registry = read('tools/redux_balance.py').match(/^LAWS = \(([^)]+)\)/m)?.[1];
  const rows = audits.flatMap((group) => group.rows);
  expect(rows.map(([id]) => id)).toEqual(registry?.match(/[\w-]+/g) ?? []);
  for (const law of laws) expect(law.tests.length).toBeGreaterThanOrEqual(2);
  for (const [, path] of doctrine.links) expect(read(path!)).toBeTruthy();
  const policy = JSON.parse(read('data/redux/balance_policy.json'));
  expect(rows.find(([id]) => id === '4h')?.[3]).toContain(policy.setup_band_pct.join('–') + '%');
  expect(rows.find(([id]) => id === '2f')?.[3]).toContain('₽' + policy.affordable_cost.toLocaleString('en-US'));
  expect(doctrine.odds[0][1]).toBeCloseTo(firstEncounterChance(roxieAreas.map(({ chance }) => chance)));
  expect(parseLocation({ pathname: '/methodology', hash: '#methodology-testing', search: '' })).toEqual({
    view: 'methodology',
    anchor: 'methodology-testing',
  });
});
