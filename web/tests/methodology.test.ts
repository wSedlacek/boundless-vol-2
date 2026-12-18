import { expect, test } from 'bun:test';
import { buildUniversalSearchIndex, queryUniversalSearch } from '../src/lib/universal-search';
import { readFileSync } from 'node:fs';
import { findings, laws, regions, schools } from '../src/lib/methodology';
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
