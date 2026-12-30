import { expect, test } from 'bun:test';
import study from '../../research/snapshots/methodology_snapshot.json';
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
  virbankYards,
  unwrittenRegions,
} from '../src/lib/methodology';
import { parseLocation, routeFromViewTarget, routeToViewTarget } from '../src/lib/router';

test('methodology deep links survive navigation in both directions', () => {
  const route = parseLocation({ pathname: '/methodology', hash: '#methodology-laws', search: '' });
  expect(route).toEqual({ view: 'methodology', anchor: 'methodology-laws' });
  const { view, targetId } = routeToViewTarget(route);
  expect(routeFromViewTarget(view, targetId)).toEqual(route);
});

test('study and audit charts match their published totals', () => {
  expect(laws).toHaveLength(23);
  expect(study.groups.reduce((sum, school) => sum + school.battles, 0)).toBe(2112);
  expect(study.sample).toEqual({
    projects: 22,
    trainers: 17_163,
    milestones: 3331,
    encounters: 19_427,
    learnsets: 493_803,
  });
  expect(findings.reduce((sum, finding) => sum + finding.count, 0)).toBe(1040);
});

test('regional chart matches the source and campaign trainer parties', () => {
  type Trainer = { id: number; region: string; role?: string; pokemon: { item?: string }[] };
  const { trainers }: { trainers: Trainer[] } = JSON.parse(
    readFileSync(new URL('../../data/unwritten/base/trainers_routes.json', import.meta.url), 'utf8'),
  );
  const v3Teams: Record<string, { pokemon: { item?: string }[] }> = JSON.parse(
    readFileSync(new URL('../../data/unwritten/trainer_teams.json', import.meta.url), 'utf8'),
  );
  for (const region of regions) {
    const active = trainers.filter((t) => t.region === region.name && t.role !== 'unused_placeholder');
    const slots = active.flatMap((t) => t.pokemon);
    expect(active).toHaveLength(region.trainers);
    expect(slots).toHaveLength(region.slots);
    expect(slots.filter((m) => m.item)).toHaveLength(region.items);
  }
  for (const region of unwrittenRegions) {
    const active = trainers.filter((t) => t.region === region.name && t.role !== 'unused_placeholder');
    const slots = active.flatMap((t) => v3Teams[String(t.id)]!.pokemon);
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
    readFileSync(new URL('../../data/unwritten/base/curriculum.json', import.meta.url), 'utf8'),
  );
  const counts = new Map<number, number>();
  for (const { intended_solutions } of milestones) {
    counts.set(intended_solutions.length, (counts.get(intended_solutions.length) ?? 0) + 1);
  }
  expect([...counts].sort(([a], [b]) => a - b).map(([answers, battles]) => ({ answers, battles }))).toEqual(
    answerCounts,
  );
  expect(milestones.flatMap((m) => m.intended_solutions)).toHaveLength(216);
  const roxie = milestones.find((m) => m.name.startsWith('Roxie '))!;
  expect(
    [46, 45, 129].map((id) =>
      roxie.intended_solutions
        .filter((s) => s.source_enc_id === id)
        .map((s) => s.species)
        .join(' · '),
    ),
  ).toEqual(roxieAreas.map((area) => area.options));
});

test('first encounter odds count each area once and allow spent encounters', () => {
  expect(firstEncounterChance(roxieAreas.map((area) => area.chance))).toBe(77.69);
  expect(virbankYards.map((yard) => firstEncounterChance([yard.chance, 25, 15]))).toEqual([77.69, 61.75]);
  expect(firstEncounterChance([65])).toBe(65);
  expect(firstEncounterChance(roxieAreas.slice(1).map((area) => area.chance))).toBe(36.25);
  expect(firstEncounterChance([65, 15])).toBe(70.25);
  expect(firstEncounterChance([65, 25])).toBe(73.75);
  expect(firstEncounterChance([])).toBe(0);
});

test('Cheren comparison uses the guide trainer ID for each mode', () => {
  type Trainer = { id: number; name: string; mode: string };
  const { trainers }: { trainers: Trainer[] } = JSON.parse(
    readFileSync(new URL('../../data/unwritten/base/trainers_unova.json', import.meta.url), 'utf8'),
  );
  for (const fight of cheren) {
    const trainer = trainers.find((t) => t.name === 'Cheren' && t.mode === fight.mode);
    expect(trainer?.id).toBe(fight.id);
  }
});

const readRepoFile = (path: string) => readFileSync(new URL('../../' + path, import.meta.url), 'utf8');
const readVol2Json = (name: string) =>
  JSON.parse(readFileSync(new URL('../../data/unwritten/base/' + name + '.json', import.meta.url), 'utf8'));

test('the testing section covers each registered balance check and links its evidence', async () => {
  const { audits, doctrine } = await import('../src/lib/methodology-testing');
  const registry = readRepoFile('tools/unwritten/base_balance.py').match(/^LAWS = \(([^)]+)\)/m)?.[1];
  const rows = audits.flatMap((group) => group.rows);
  expect(rows.map(([id]) => id)).toEqual(registry?.match(/[\w-]+/g) ?? []);
  for (const law of laws) {
    expect(law.tests.length).toBeGreaterThanOrEqual(2);
  }
  for (const [, path] of doctrine.links) {
    expect(readRepoFile(path!)).toBeTruthy();
  }
  const policy = JSON.parse(readRepoFile('data/unwritten/base/balance_policy.json'));
  expect(rows.find(([id]) => id === '15e')?.[3]).toContain(policy.setup_band_pct.join('–') + '%');
  expect(rows.find(([id]) => id === '13f')?.[3]).toContain('₽' + policy.affordable_cost.toLocaleString('en-US'));
  expect(doctrine.odds[0][1]).toBeCloseTo(firstEncounterChance(roxieAreas.map(({ chance }) => chance)));
  expect(parseLocation({ pathname: '/methodology', hash: '#methodology-testing', search: '' })).toEqual({
    view: 'methodology',
    anchor: 'methodology-testing',
  });
});

test('comparison matrices keep route and milestone samples separate', async () => {
  const { default: charts } = await import('../../research/snapshots/methodology_snapshot.json');
  const ids = new Set<number>(
    readVol2Json('curriculum').milestones.map((m: { trainer_ids: { Normal: number } }) => m.trainer_ids.Normal),
  );
  type Trainer = { id: number; role: string };
  const { field, packed } = await import('../../research/snapshots/methodology_base.json');
  expect(field.milestones).toHaveLength(45);
  expect(field.routes).toHaveLength(478);
  expect(field.gymTrainers).toHaveLength(23);
  expect(field.gymTrainers).toContain(1106);
  const classified = [
    ...field.routes,
    ...field.gymTrainers,
    ...field.conditional,
    ...field.scriptOnly,
    ...field.unverified,
    ...field.retired,
    ...field.disabledArcs,
  ];
  expect(new Set(classified).size).toBe(classified.length);
  expect(charts.bosses[1]!.values).toEqual(packed.Challenge.matched);
  expect(charts.unwritten.trilogyBosses.Challenge).toEqual(packed.Challenge.trilogy);
  for (const id of [844, 849, 854]) {
    expect(field.disabledArcs).toContain(id);
  }
  for (const id of [136, 238]) {
    expect(field.scriptOnly).not.toContain(id);
  }
  expect(field.milestones).toContain(341);
  for (const id of [867, 868, 869, 1235, 1254, 1255]) {
    expect(field.retired).toContain(id);
    expect(field.milestones).not.toContain(id);
  }
  for (const id of [267, 563, 738]) {
    expect(field.routes).toContain(id);
  }
  const candidates: Trainer[] = readVol2Json('trainers_routes').trainers.filter(
    (t: Trainer) => t.role !== 'unused_placeholder' && !ids.has(t.id),
  );
  expect(new Set([...classified, ...field.milestones])).toEqual(new Set([...ids, ...candidates.map((t) => t.id)]));
  const trainers = candidates.filter((t) => field.routes.includes(t.id));
  for (const [i, mode] of ['Normal', 'Challenge'].entries()) {
    const [members, holders] = i ? [1197, 337] : [1196, 297];
    const route = charts.routes[i]!;
    expect(route.name).toBe('Unwritten · ' + mode);
    expect(route.values[0]).toBe(trainers.length);
    expect(route.values[1]).toBeCloseTo(members / trainers.length, 8);
    expect(route.values[2]).toBeCloseTo((100 * holders) / members, 8);
    expect(charts.gyms[i]!.sizes).toHaveLength(8);
  }
  for (const rows of [charts.routes, charts.bosses]) {
    expect(new Set(rows.map((r) => r.name)).size).toBe(rows.length);
    expect(rows.every((r) => r.values.length === 7 && r.values.every(Number.isFinite))).toBe(true);
    expect(rows.some((r) => r.name === 'Unwritten · Challenge')).toBe(true);
    expect(rows.some((r) => r.name === 'Radical Red 4.1 · Hardcore')).toBe(true);
  }
  expect(charts.groups.map((g) => g.battles)).toEqual([555, 712, 228, 617]);
  expect(charts.groups[1]!.ability).toBeNull();
  expect(charts.vol1.routes[0]).toBe(trainers.length);
  expect(charts.vol1.modes.Normal.gyms).toEqual(charts.vol1.modes.Challenge.gyms);
  expect(charts.vol1.species.name).toBe('Boundless Black 2 · Gen I–V');
  expect(charts.vol2.name).toBe('Unwritten · Gen I–V');
  expect(charts.vol2.count).toBeGreaterThan(500);
  expect(charts.vol2.count).toBeLessThanOrEqual(649);
  expect(charts.vol2.ability).toBeLessThanOrEqual(100);
  expect(charts.unwritten.milestones).toBe(charts.unwritten.act1Milestones + field.milestones.length);
  expect(charts.unwritten.act1Gyms.normal).toHaveLength(8);
  expect(charts.unwritten.act1Gyms.challenge).toHaveLength(8);
  expect(charts.unwritten.act1Campaign).toHaveLength(10);
  expect(charts.unwritten.regions).toEqual(unwrittenRegions);
  expect(charts.aiCounts.vol2Trainers).toBe(1131);
  expect(charts.aiCounts.unwrittenTrainers).toBe(1187);
  expect(charts.seasons).toHaveLength(4);
  for (const season of charts.seasons) {
    expect(season.reduce((sum, mon) => sum + mon.chance, 0)).toBe(100);
    expect(season.find((mon) => mon.name === 'Lechonk')?.chance).toBeGreaterThanOrEqual(14);
  }
  expect(charts.seasons[3]!.find((mon) => mon.name === 'Snom')?.chance).toBe(10);
  expect(charts.examples.map((m) => m.after.stats.reduce((a, b) => a + b, 0))).toEqual([545, 530, 440, 545]);
  for (const anchor of [
    'goals',
    'compare',
    'campaign',
    'teams',
    'habitats',
    'pokemon',
    'odds',
    'battle-ai',
    'laws',
    'testing',
    'review',
  ]) {
    expect(parseLocation({ pathname: '/methodology', hash: '#methodology-' + anchor, search: '' })).toEqual({
      view: 'methodology',
      anchor: 'methodology-' + anchor,
    });
  }
  expect(charts.campaign).toHaveLength(19);
  expect(charts.campaign[0]!.cap).toBe(13);
  expect(charts.campaign.at(-1)!.cap).toBe(95);
  expect(charts.bstBins.reduce((sum, b) => sum + b.before, 0)).toBe(charts.editedBaseTotal);
  expect(charts.bstBins.reduce((sum, b) => sum + b.after, 0)).toBe(charts.editedBaseTotal);
  expect(charts.bstBins.at(-1)!.before).toBe(charts.bstBins.at(-1)!.after);
  expect(charts.wildSplits).toHaveLength(8);
  expect(charts.wildSplits.every((s) => s.max <= s.ceiling)).toBe(true);
  expect(charts.gymFloors).toHaveLength(8);
  expect(charts.gymFloors.every((g) => g.afterLoss <= g.full)).toBe(true);
  expect(charts.openingSim.totalAfter).toBeLessThan(charts.openingSim.totalBefore);
  expect(charts.openingSim.starters).toHaveLength(3);
});
