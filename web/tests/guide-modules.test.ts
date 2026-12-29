import { expect, test } from 'bun:test';
import { Effect, Layer } from 'effect';
import { TYPE_CHART } from '../src/lib/stat-math';
import {
  GuidePrefStore,
  GuidePrefStoreLive,
  GuideScoutingService,
  GuideScoutingServiceLive,
  GuideStorageBackend,
  GuideTrackerStore,
  GuideTrackerStoreLive,
  TrackerImportError,
  buildBossScoutingInnerHtml,
  buildDexEditorialArtToggleHtml,
  computeGroupState,
  computeTrackerStats,
  createDebouncedFilter,
  createMemoryStorage,
  injectTrainerPortraitArt,
  isSafeTrackerKey,
  matchesCategoryAndQuery,
  matchesQuery,
  normalizeSearchQuery,
  parseTrackerImportJson,
  resolveDexEditorialArt,
} from '../src/lib/guide';
import type { EditorialScoutingContext, TrackerTotals } from '../src/lib/guide';
import { countTrackerCompletion, trackerBackup } from '../src/lib/guide/tracker';
import type { TrackerCheckboxLike, TrackerCompletionScope } from '../src/lib/guide/tracker';
import { loadCore, loadDex, loadProfileData } from './fixtures';
import { planOwnedEntries } from '../src/lib/profile/dex-planner';
import { normalizeWireMon } from '../src/lib/profile/battle-wire';
import { TYPE_NAMES } from '../src/lib/profile';
import type { DexEntry, TrainerMon, TrainerRec } from '../src/lib/types';

const SAMPLE_TOTALS: TrackerTotals = {
  mp: 10,
  ki: 5,
  tm: 20,
  gr: 4,
  gift: 3,
  trade: 2,
  leg: 6,
  boss: 8,
  obj: 12,
  tr: 30,
  dexSpecies: 100,
  dexForms: 110,
};

function makeMockDex(id: number, name: string, types: Array<number>): DexEntry {
  return {
    i: id,
    d: id,
    n: name,
    s: `${id}_f0`,
    t: types,
    bs: [70, 80, 70, 80, 70, 90],
    ab: ['Intimidate'],
  };
}

function makeMockTrainerMon(personalIndex: number, level: number, speed: number): TrainerMon {
  return {
    tr: 'Cheren',
    md: 'Normal',
    f: 'Single',
    tid: 156,
    i: personalIndex,
    lv: level,
    ab: 'Intimidate',
    it: '',
    mvs: [33],
    st: [120, 90, 80, 85, 80, speed],
    bs: [70, 80, 70, 80, 70, 90],
    nat: 'Hardy',
    pi: -1,
    mi: -1,
    iv: [20, 20, 20, 20, 20, 20],
    ev: [0, 0, 0, 0, 0, 0],
  };
}

// 1. Tracker pure helpers
test('isSafeTrackerKey blocks prototype-pollution keys and empty strings', () => {
  expect(isSafeTrackerKey('__proto__')).toBe(false);
  expect(isSafeTrackerKey('constructor')).toBe(false);
  expect(isSafeTrackerKey('prototype')).toBe(false);
  expect(isSafeTrackerKey('')).toBe(false);
  expect(isSafeTrackerKey('boss:cheren')).toBe(true);
  expect(isSafeTrackerKey('mon:495')).toBe(true);
});

test('tracker backups retain the edition and keep the two starter choices independent', () => {
  const edition = 'unwritten' as const;
  const items = { 'boss:bw1_gym1_striaton': 1, 'tm:83': 1 } as const;
  const giftChoices = { 'v3-gf-starter': 'tepig' };
  const backup = trackerBackup(edition, items, giftChoices, 'snivy');
  expect(backup.filename).toBe(`bb2-${edition}-guide-progress.json`);
  expect(parseTrackerImportJson(backup.txt)).toEqual({ edition, items, giftChoices, starter: 'snivy' });
  expect(parseTrackerImportJson('{"tm:83":1}').edition).toBeNull();
  expect(() => parseTrackerImportJson('{"v":2,"items":null}')).toThrow();
  expect(() => parseTrackerImportJson('{"edition":"vol2","items":{}}')).toThrow();
  expect(() => parseTrackerImportJson('{"edition":"unknown","items":{}}')).toThrow();
});

test('parseTrackerImportJson strips forbidden keys and preserves valid v2 backup fields', () => {
  const raw =
    '{"v":2,"savedAt":"2026-01-01","starter":"snivy","items":{"boss:cheren":1,"__proto__":1,"constructor":1,"prototype":1,"tm:83":true,"tm:84":0},"giftChoices":{"floccesy":"riolu","__proto__":"bad"}}';
  const parsed = parseTrackerImportJson(raw);

  expect(parsed.items).toEqual({ 'boss:cheren': 1, 'tm:83': 1 });
  expect(Object.hasOwn(parsed.items, '__proto__')).toBe(false);
  expect(Object.hasOwn(parsed.items, 'constructor')).toBe(false);
  expect(parsed.giftChoices).toEqual({ floccesy: 'riolu' });
  expect(parsed.starter).toBe('snivy');
  expect(() => parseTrackerImportJson('[1,2,3]')).toThrow();
  expect(() => parseTrackerImportJson('not-json')).toThrow();
});

test('computeTrackerStats counts unique caught species separately from forms', () => {
  const trackedSpecies = new Map<number, number>([
    [646, 646],
    [1000, 646],
    [495, 495],
  ]);
  const trk: Record<string, 1> = {
    'boss:cheren': 1,
    'boss:roxie': 1,
    'tm:83': 1,
    'mon:646': 1,
    'mon:1000': 1,
    'mon:495': 1,
  };
  const stats = computeTrackerStats(trk, SAMPLE_TOTALS, trackedSpecies);

  expect(stats.done.boss).toBe(2);
  expect(stats.done.tm).toBe(1);
  expect(stats.caughtSpecies).toBe(2);
  expect(stats.caughtForms).toBe(3);
  expect(stats.guideDone).toBe(5);
  expect(stats.guideTotal).toBe(200);
});

test('computeGroupState reports unchecked, indeterminate, and checked accurately', () => {
  const members = ['tr:1', 'tr:2', 'tr:3'];
  expect(computeGroupState([], {})).toEqual({ checked: false, indeterminate: false, done: 0, total: 0 });
  expect(computeGroupState(members, {})).toEqual({ checked: false, indeterminate: false, done: 0, total: 3 });
  expect(computeGroupState(members, { 'tr:1': 1 })).toEqual({
    checked: false,
    indeterminate: true,
    done: 1,
    total: 3,
  });
  expect(computeGroupState(members, { 'tr:1': 1, 'tr:2': 1, 'tr:3': 1 })).toEqual({
    checked: true,
    indeterminate: false,
    done: 3,
    total: 3,
  });
});

function makeMockTrackerCb(trk: string, checked: boolean): TrackerCheckboxLike {
  return {
    dataset: { trk },
    checked,
    closest: () => null,
  };
}

test('countTrackerCompletion deduplicates repeated data-trk keys and includes unhydrated templates', () => {
  const liveCbs = [
    makeMockTrackerCb('mp:445:8', true),
    makeMockTrackerCb('tr:181', true),
    makeMockTrackerCb('tr:181', true), // duplicate in Atlas Key + Route Trainer card
    makeMockTrackerCb('mon:179', false),
    makeMockTrackerCb('mon:179', false), // duplicate in Outer + Inner grass
  ];
  const tplCbs = [
    makeMockTrackerCb('mon:179', false), // already live (unchecked live must stay unchecked even if isTracked says true)
    makeMockTrackerCb('mon:194', false), // seasonal-only key inside unhydrated <template class="st-tpl">
    makeMockTrackerCb('mon:585', false), // seasonal-only key, not tracked
  ];
  const fakeRoot: TrackerCompletionScope = {
    querySelectorAll(selector: string) {
      if (selector === 'input.trk-cb[data-trk]') {
        return liveCbs;
      }
      if (selector === 'template.st-tpl, template.rt-tpl') {
        return [
          {
            content: {
              querySelectorAll: () => tplCbs,
            },
          },
        ];
      }
      return [];
    },
  };

  const tracked = new Set(['mon:179', 'mon:194']);
  const counts = countTrackerCompletion(fakeRoot, { isTracked: (k) => tracked.has(k) });
  // Unique keys: mp:445:8 (done), tr:181 (done), mon:179 (unchecked live), mon:194 (done via template), mon:585 (unchecked)
  expect(counts).toEqual({ done: 3, total: 5 });
});

// 2. Debounced filter engine
test('normalizeSearchQuery, matchesQuery, and matchesCategoryAndQuery filter cleanly', () => {
  expect(normalizeSearchQuery('  Ice Beam  ')).toBe('ice beam');
  expect(normalizeSearchQuery(null)).toBe('');
  expect(matchesQuery('TM13 Ice Beam', 'ice')).toBe(true);
  expect(matchesQuery('TM13 Ice Beam', 'fire')).toBe(false);
  expect(matchesQuery(undefined, '')).toBe(true);
  expect(matchesCategoryAndQuery('ice', 'all', 'Ice Beam', 'beam')).toBe(true);
  expect(matchesCategoryAndQuery('ice', 'fire', 'Ice Beam', 'beam')).toBe(false);
  expect(matchesCategoryAndQuery('ice', 'ice', 'Ice Beam', 'beam')).toBe(true);
});

test('createDebouncedFilter runs immediate calls synchronously and cancels pending timers cleanly', () => {
  const scheduler = createDebouncedFilter(250);
  const calls: Array<string> = [];

  scheduler.schedule('marts', () => calls.push('pending-1'), false);
  expect(scheduler.pendingCount()).toBe(1);
  expect(calls).toEqual([]);

  scheduler.schedule('marts', () => calls.push('immediate'), true);
  expect(scheduler.pendingCount()).toBe(0);
  expect(calls).toEqual(['immediate']);

  scheduler.schedule('moves', () => calls.push('moves'), false);
  scheduler.schedule('trades', () => calls.push('trades'), false);
  expect(scheduler.pendingCount()).toBe(2);

  scheduler.cancel('moves');
  expect(scheduler.pendingCount()).toBe(1);

  scheduler.cancelAll();
  expect(scheduler.pendingCount()).toBe(0);
});

// 3. Effect-TS Guide Services
test('GuidePrefStore reads, writes, validates enums, and falls back on storage errors', async () => {
  const mem = createMemoryStorage({ diff: 'invalid', hide: '1' });
  const layer = GuidePrefStoreLive.pipe(Layer.provide(Layer.succeed(GuideStorageBackend, mem)));

  const program = Effect.gen(function* () {
    const prefs = yield* GuidePrefStore;
    const diffFallback = yield* prefs.getEnum('diff', ['easy', 'normal', 'challenge'] as const, 'normal');
    const hideInit = yield* prefs.getBoolean('hide', false);
    yield* prefs.setString('diff', 'challenge');
    yield* prefs.setBoolean('hide', false);
    const diffNext = yield* prefs.getEnum('diff', ['easy', 'normal', 'challenge'] as const, 'normal');
    const hideNext = yield* prefs.getBoolean('hide', true);
    yield* prefs.remove('diff');
    const diffAfterRemove = yield* prefs.getString('diff', 'normal');
    return { diffFallback, hideInit, diffNext, hideNext, diffAfterRemove };
  });

  const out = await Effect.runPromise(program.pipe(Effect.provide(layer)));
  expect(out).toEqual({
    diffFallback: 'normal',
    hideInit: true,
    diffNext: 'challenge',
    hideNext: false,
    diffAfterRemove: 'normal',
  });
});

test('GuideTrackerStore manages Ref state, stats, safe JSON import, and persistence', async () => {
  const mem = createMemoryStorage();
  const layer = GuideTrackerStoreLive({ storageKey: 'test_trk', persistDebounceMs: 0 }).pipe(
    Layer.provide(Layer.succeed(GuideStorageBackend, mem)),
  );
  const trackedSpecies = new Map<number, number>([
    [495, 495],
    [498, 498],
  ]);

  const program = Effect.gen(function* () {
    const store = yield* GuideTrackerStore;
    yield* store.set('boss:cheren', true);
    const toggledOff = yield* store.toggle('boss:cheren');
    const toggledOn = yield* store.toggle('boss:cheren');
    const bulkChanged = yield* store.setMany([
      ['mon:495', true],
      ['__proto__', true],
      ['tm:83', true],
    ]);
    yield* store.flushPersist;
    const st = yield* store.stats(SAMPLE_TOTALS, trackedSpecies);
    const badImport = yield* Effect.flip(store.importJson('not-valid-json'));
    const goodImport = yield* store.importJson(
      '{"items":{"boss:roxie":1,"constructor":1},"giftChoices":{"castelia":"eevee"},"starter":"tepig"}',
    );
    const hasRoxie = yield* store.has('boss:roxie');
    const hasCherenAfterImport = yield* store.has('boss:cheren');
    return { toggledOff, toggledOn, bulkChanged, st, badImport, goodImport, hasRoxie, hasCherenAfterImport };
  });

  const result = await Effect.runPromise(program.pipe(Effect.provide(layer)));
  expect(result.toggledOff).toBe(false);
  expect(result.toggledOn).toBe(true);
  expect(result.bulkChanged).toBe(2);
  expect(result.st.done.boss).toBe(1);
  expect(result.st.done.tm).toBe(1);
  expect(result.st.caughtSpecies).toBe(1);
  expect(result.badImport).toBeInstanceOf(TrackerImportError);
  expect(result.goodImport.starter).toBe('tepig');
  expect(result.hasRoxie).toBe(true);
  expect(result.hasCherenAfterImport).toBe(false);
  expect(JSON.parse(mem.getItem('test_trk') || '{}')).toEqual({ 'boss:roxie': 1 });
});

test('GuideScoutingService memoizes boss weakness and speed reports and supports invalidation', async () => {
  const mons = [
    { k: '156:0', tm: makeMockTrainerMon(506, 12, 34), p: makeMockDex(506, 'Lillipup', [0]) },
    { k: '156:1', tm: makeMockTrainerMon(508, 13, 42), p: makeMockDex(508, 'Stoutland', [0]) },
  ];

  const program = Effect.gen(function* () {
    const svc = yield* GuideScoutingService;
    const first = yield* svc.scoutTeam('156:normal', mons, TYPE_NAMES, TYPE_CHART);
    const second = yield* svc.scoutTeam('156:normal', mons, TYPE_NAMES, TYPE_CHART);
    const midStats = yield* svc.getCacheStats;
    yield* svc.invalidate('156:normal');
    const third = yield* svc.scoutTeam('156:normal', mons, TYPE_NAMES, TYPE_CHART);
    const endStats = yield* svc.getCacheStats;
    return { first, second, third, midStats, endStats };
  });

  const out = await Effect.runPromise(program.pipe(Effect.provide(GuideScoutingServiceLive)));
  expect(out.second).toBe(out.first);
  expect(out.first.sharedWeaknesses[0]).toEqual({ ti: 1, count: 2 });
  expect(out.first.scouting.maxSpe).toBe(42);
  expect(out.first.aceSpe).toBe(42);
  expect(out.midStats).toEqual({ size: 1, hits: 1, misses: 1 });
  expect(out.endStats).toEqual({ size: 1, hits: 1, misses: 2 });
});

// 4. Editorial module helpers
test('editorial helpers resolve dex art, render scouting bars, and inject trainer portraits idempotently', () => {
  expect(resolveDexEditorialArt({ d: 646, s: '646_f2' })?.slug).toBe('kyurem-black');
  expect(resolveDexEditorialArt({ d: 646, s: '646_f1' })?.slug).toBe('kyurem-white');
  expect(resolveDexEditorialArt({ d: 448 })?.slug).toBe('lucario');
  expect(resolveDexEditorialArt({ d: 99_999 })).toBeUndefined();

  const lucario = resolveDexEditorialArt({ d: 448 });
  expect(buildDexEditorialArtToggleHtml(lucario)).toContain('data-ed-art-toggle="1"');
  expect(buildDexEditorialArtToggleHtml(lucario)).toContain('art/lucario.webp');
  expect(buildDexEditorialArtToggleHtml(undefined)).toBe('');

  const mons = [
    { k: '156:0', tm: makeMockTrainerMon(506, 12, 50), p: makeMockDex(506, 'Lillipup', [0]) },
    { k: '156:1', tm: makeMockTrainerMon(508, 13, 38), p: makeMockDex(508, 'Stoutland', [0]) },
  ];
  const trainer: TrainerRec = { n: 'Cheren', r: 'Gym Leader', f: 'Single', k: ['156:0', '156:1'] };
  const scoutingCache = new Map();
  const ctx: EditorialScoutingContext = {
    dataReady: true,
    activeDiff: 'normal',
    getTrainer: (tid) => (tid === '156' ? trainer : undefined),
    getTrainerParty: () => mons,
    types: TYPE_NAMES,
    typeEff: TYPE_CHART,
    renderTypePillSm: (ti) => `<i data-ti="${ti}"></i>`,
    scoutingCache,
  };

  const html = buildBossScoutingInnerHtml('156', 'normal', ctx);
  expect(html).toContain('Shared Weak');
  expect(html).toContain('×2');
  expect(html).toContain('Top 50 · Ace 38');
  expect(html).toContain('data-trainer-link="156"');
  expect(scoutingCache.has('156:normal')).toBe(true);

  const inserted: Array<string> = [];
  const mockHost = {
    dataset: {} as Record<string, string | undefined>,
    insertAdjacentHTML: (_pos: InsertPosition, markup: string) => {
      inserted.push(markup);
    },
  };
  const firstSlug = injectTrainerPortraitArt(mockHost, 'Leader Cheren');
  const secondSlug = injectTrainerPortraitArt(mockHost, 'Leader Cheren');
  expect(firstSlug).toBe('cheren');
  expect(secondSlug).toBe('cheren');
  expect(inserted.length).toBe(1);
  expect(inserted[0]).toContain('class="ed-trainer-art"');
  expect(inserted[0]).toContain('art/trainers/cheren.webp');
  expect(inserted[0]).toContain('onerror="this.hidden=true"');
});

test('Living Dex keeps a protected copy and ignores duplicate transfer snapshots', () => {
  const base = makeMockDex(1, 'Bulbasaur', [11, 3]);
  const evolved = makeMockDex(2, 'Ivysaur', [11, 3]);
  const mon = normalizeWireMon({ species: 1, level: 15, pid: 'abcd1234', markings: 0, fateful: false }, (id) => id);
  function plan(other: typeof mon) {
    return planOwnedEntries(
      [mon, other],
      {},
      new Set(),
      new Map([['1-0', base]]),
      { 1: base, 2: evolved },
      { 1: [[2, 'Lv 16', '', 0]] },
      {},
      new Set(),
      { living: true, protectMarked: true, protectEvent: true },
    ).suggestions;
  }
  expect(plan({ ...mon, slot: 1, pid: 'ABCD1234' })).toHaveLength(0);
  for (const protectedMon of [{ markings: 1 }, { fateful: true }, { shiny: true }]) {
    const rows = plan({ ...mon, slot: 1, pid: 'abcdef01', ...protectedMon });
    expect(rows).toHaveLength(1);
    expect(rows[0]?.location).toContain('#1');
    expect(rows[0]?.gap).toBe(1);
  }
});

test('planner checks overworld weather and day periods and leaves unknown conditions unresolved', () => {
  const dex = loadDex();
  const forms = new Map(dex.map((p) => [p.d + '-' + p.f, p]));
  const byIndex = Object.fromEntries(dex.map((p) => [p.i, p]));
  const core = loadCore();
  const stoneItems: Record<string, [string, string]> = {
    '109': ['Dawn Stone', 'dawnstone'],
    '81': ['Moon Stone', 'moonstone'],
    '107': ['Shiny Stone', 'shinystone'],
  };
  function available(
    species: number,
    timeOfDay?: number,
    form = 0,
    move = 33,
    fieldWeather?: number,
    ownedItems: ReadonlySet<number> = new Set(),
  ) {
    const mon = normalizeWireMon(
      { species, form, level: species === 705 ? 49 : 24, friendship: 220, moves: [move] },
      (id) => id,
    );
    return planOwnedEntries(
      [mon],
      {},
      new Set(),
      forms,
      byIndex,
      core.EVO_EDGES,
      stoneItems,
      ownedItems,
      ownedItems.size ? { itemsOnHand: true, timeOfDay, fieldWeather } : { fiveLevels: true, timeOfDay, fieldWeather },
      core.MOVES,
    ).suggestions.map((r) => r.target.i);
  }
  for (const period of [0, 1, 2]) {
    expect(available(744, period)).toEqual([724]);
  }
  for (const period of [3, 4]) {
    expect(available(744, period)).toEqual([1416]);
  }
  expect(available(744)).toEqual([]);
  expect(available(744, 5)).toEqual([]);
  expect(available(133, 1, 0, 33, undefined, new Set([109]))).toEqual([196]);
  expect(available(133, 3, 0, 33, undefined, new Set([81]))).toEqual([197]);
  expect(available(133, 1, 0, 204, undefined, new Set([107]))).toEqual([923]);
  expect(available(705, 1)).toEqual([]);
  for (const weather of [2, 6]) {
    expect(available(705, undefined, 0, 33, weather)).toEqual([876]);
  }
  for (const weather of [0, 1, 7]) {
    expect(available(705, 1, 0, 33, weather)).toEqual([]);
  }
  expect(available(744, 2)).toEqual([724]);
  expect(available(744, 2, 1)).toEqual([1417]);
  expect(available(744, 1, 1)).toEqual([724]);
  expect(available(744, 3, 1)).toEqual([1416]);
});

test('planner respects regional inheritance, split families and live companion requirements', () => {
  const dex = loadDex();
  const forms = new Map(dex.map((p) => [p.d + '-' + p.f, p]));
  const byIndex = Object.fromEntries(dex.map((p) => [p.i, p]));
  const core = loadCore();
  const data = loadProfileData();
  function plan(species: number, fields: Record<string, number> = {}) {
    const parent = normalizeWireMon({ species, gender: 1, level: 29, ...fields }, (id) => id);
    const ditto = normalizeWireMon({ species: 132, slot: 1, gender: 2 }, (id) => id);
    return planOwnedEntries(
      [parent, ditto],
      {},
      new Set(),
      forms,
      byIndex,
      core.EVO_EDGES,
      data.itemsById,
      new Set(),
      {},
      core.MOVES,
      new Set(),
    );
  }
  const regional = plan(19, { form: 1, heldItem: 229 }).breeding;
  expect(regional.find((r) => r.target.f === 1)?.item).toBe('Everstone');
  expect(regional.find((r) => !r.target.f)?.removeItem).toBe(true);
  expect(plan(862).breeding[0]?.target).toMatchObject({ d: 263, f: 1 });
  expect(
    plan(314)
      .breeding.filter((r) => r.split)
      .map((r) => r.target.d),
  ).toEqual([313, 314]);
  expect(plan(922, { companionSteps: 999 }).suggestions[0]?.effort).toBeGreaterThan(
    plan(922, { companionSteps: 1000 }).suggestions[0]?.effort ?? 0,
  );
  expect(plan(848, { nature: 0 }).suggestions.map((r) => r.target.f)).toEqual([0]);
  expect(plan(848, { nature: 1 }).suggestions.map((r) => r.target.f)).toEqual([1]);
});
