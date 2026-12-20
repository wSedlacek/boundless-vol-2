import { Context, Data, Duration, Effect, Fiber, Layer, ManagedRuntime, Ref } from 'effect';
import { computeTeamScouting } from '../trainer-dossier';
import type { DossierMonInput, TeamScoutingSummary } from '../trainer-dossier';
import { computeTrackerStats, isSafeTrackerKey, parseTrackerImportJson } from './tracker';
import type { ParsedTrackerImport, TrackerStats, TrackerTotals } from './tracker';

export class GuidePrefError extends Data.TaggedError('GuidePrefError')<{
  readonly key: string;
  readonly cause: unknown;
}> {}

export class TrackerImportError extends Data.TaggedError('TrackerImportError')<{
  readonly message: string;
}> {}

export interface KeyValueStorage {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
}

export function createMemoryStorage(initial: Readonly<Record<string, string>> = {}): KeyValueStorage {
  const map = new Map<string, string>(Object.entries(initial));
  return {
    getItem: (key) => map.get(key) ?? null,
    setItem: (key, value) => {
      map.set(key, value);
    },
    removeItem: (key) => {
      map.delete(key);
    },
  };
}

export const GuideStorageBackend = Context.Reference<KeyValueStorage | null>('guide/GuideStorageBackend', {
  defaultValue: () => {
    try {
      return globalThis.localStorage !== undefined ? globalThis.localStorage : null;
    } catch {
      return null;
    }
  },
});

// 1. GuidePrefStore: typed preference read/write with fallback & validation
export interface GuidePrefStoreApi {
  readonly getString: (key: string, fallback: string) => Effect.Effect<string>;
  readonly setString: (key: string, value: string) => Effect.Effect<void, GuidePrefError>;
  readonly getBoolean: (key: string, fallback: boolean) => Effect.Effect<boolean>;
  readonly setBoolean: (key: string, value: boolean) => Effect.Effect<void, GuidePrefError>;
  readonly getEnum: <T extends string>(key: string, allowed: ReadonlyArray<T>, fallback: T) => Effect.Effect<T>;
  readonly remove: (key: string) => Effect.Effect<void, GuidePrefError>;
}

export class GuidePrefStore extends Context.Service<GuidePrefStore, GuidePrefStoreApi>()('guide/GuidePrefStore') {}

export const makeGuidePrefStore = Effect.fn('guide.prefStore.make')(function* () {
  const storage = yield* GuideStorageBackend;

  const getString = Effect.fn('guide.prefStore.getString')(function* (key: string, fallback: string) {
    if (!storage) {
      return fallback;
    }
    return yield* Effect.try({
      try: () => storage.getItem(key) ?? fallback,
      catch: () => fallback,
    }).pipe(Effect.orElseSucceed(() => fallback));
  });

  const setString = Effect.fn('guide.prefStore.setString')(function* (key: string, value: string) {
    if (!storage) {
      return;
    }
    yield* Effect.try({
      try: () => {
        storage.setItem(key, value);
      },
      catch: (cause) => new GuidePrefError({ key, cause }),
    });
  });

  const getBoolean = Effect.fn('guide.prefStore.getBoolean')(function* (key: string, fallback: boolean) {
    const raw = yield* getString(key, '');
    if (raw === '1' || raw === 'true') {
      return true;
    }
    if (raw === '0' || raw === 'false') {
      return false;
    }
    return fallback;
  });

  const setBoolean = Effect.fn('guide.prefStore.setBoolean')(function* (key: string, value: boolean) {
    yield* setString(key, value ? '1' : '0');
  });

  const getEnum = Effect.fn('guide.prefStore.getEnum')(function* <T extends string>(
    key: string,
    allowed: ReadonlyArray<T>,
    fallback: T,
  ) {
    const raw = yield* getString(key, fallback);
    for (const candidate of allowed) {
      if (candidate === raw) {
        return candidate;
      }
    }
    return fallback;
  });

  const remove = Effect.fn('guide.prefStore.remove')(function* (key: string) {
    if (!storage) {
      return;
    }
    yield* Effect.try({
      try: () => {
        storage.removeItem(key);
      },
      catch: (cause) => new GuidePrefError({ key, cause }),
    });
  });

  return {
    getString,
    setString,
    getBoolean,
    setBoolean,
    getEnum,
    remove,
  } satisfies GuidePrefStoreApi;
});

export const GuidePrefStoreLive = Layer.effect(GuidePrefStore, makeGuidePrefStore());

// 2. GuideTrackerStore: Ref-backed tracker state, batched debounced persistence, stats & safe JSON import
export interface GuideTrackerStoreOptions {
  readonly storageKey?: string;
  readonly persistDebounceMs?: number;
  readonly initial?: Readonly<Record<string, 1>>;
}

export interface GuideTrackerStoreApi {
  readonly getAll: Effect.Effect<Readonly<Record<string, 1>>>;
  readonly has: (key: string) => Effect.Effect<boolean>;
  readonly set: (key: string, checked: boolean) => Effect.Effect<boolean>;
  readonly toggle: (key: string) => Effect.Effect<boolean>;
  readonly setMany: (updates: ReadonlyArray<readonly [string, boolean]>) => Effect.Effect<number>;
  readonly reset: Effect.Effect<void>;
  readonly importJson: (rawJson: string) => Effect.Effect<ParsedTrackerImport, TrackerImportError>;
  readonly stats: (
    totals: Readonly<TrackerTotals>,
    trackedSpecies: ReadonlyMap<number, number>,
  ) => Effect.Effect<TrackerStats>;
  readonly flushPersist: Effect.Effect<void>;
}

export class GuideTrackerStore extends Context.Service<GuideTrackerStore, GuideTrackerStoreApi>()(
  'guide/GuideTrackerStore',
) {}

export const makeGuideTrackerStore = Effect.fn('guide.trackerStore.make')(function* (
  options: GuideTrackerStoreOptions = {},
) {
  const storage = yield* GuideStorageBackend;
  const storageKey = options.storageKey ?? 'bb2_redux_tracker_v1';
  const debounceMs = options.persistDebounceMs ?? 40;

  const seed: Record<string, 1> = {};
  if (options.initial) {
    for (const [key, val] of Object.entries(options.initial)) {
      if (val && isSafeTrackerKey(key)) {
        seed[key] = 1;
      }
    }
  } else if (storage) {
    const raw = yield* Effect.try(() => storage.getItem(storageKey)).pipe(Effect.orElseSucceed(() => null));
    if (raw) {
      const parsed = yield* Effect.try(() => parseTrackerImportJson(raw)).pipe(Effect.orElseSucceed(() => null));
      if (parsed) {
        Object.assign(seed, parsed.items);
      }
    }
  }

  const stateRef = yield* Ref.make<Record<string, 1>>(seed);
  let persistFiber: Fiber.Fiber<void> | null = null;

  const writeNow = Effect.fn('guide.trackerStore.writeNow')(function* () {
    if (!storage) {
      return;
    }
    const current = yield* Ref.get(stateRef);
    yield* Effect.ignore(
      Effect.try(() => {
        storage.setItem(storageKey, JSON.stringify(current));
      }),
    );
  });

  const schedulePersist = Effect.fn('guide.trackerStore.schedulePersist')(function* () {
    if (!storage) {
      return;
    }
    if (persistFiber) {
      yield* Fiber.interrupt(persistFiber);
      persistFiber = null;
    }
    if (debounceMs <= 0) {
      yield* writeNow();
      return;
    }
    persistFiber = yield* Effect.forkDetach(
      Effect.sleep(Duration.millis(debounceMs)).pipe(
        Effect.andThen(writeNow()),
        Effect.ensuring(
          Effect.sync(() => {
            persistFiber = null;
          }),
        ),
      ),
    );
  });

  const flushPersist: Effect.Effect<void> = Effect.gen(function* () {
    if (persistFiber) {
      yield* Fiber.interrupt(persistFiber);
      persistFiber = null;
    }
    yield* writeNow();
  }).pipe(Effect.withSpan('guide.trackerStore.flushPersist'));

  const getAll: Effect.Effect<Readonly<Record<string, 1>>> = Ref.get(stateRef);

  const has = (key: string) =>
    Effect.map(Ref.get(stateRef), (map) => (isSafeTrackerKey(key) ? Boolean(map[key]) : false));

  const set = Effect.fn('guide.trackerStore.set')(function* (key: string, checked: boolean) {
    if (!isSafeTrackerKey(key)) {
      return false;
    }
    const changed = yield* Ref.modify(stateRef, (current): readonly [boolean, Record<string, 1>] => {
      const prev = Boolean(current[key]);
      if (prev === checked) {
        return [false, current];
      }
      const next: Record<string, 1> = { ...current };
      if (checked) {
        next[key] = 1;
      } else {
        delete next[key];
      }
      return [true, next];
    });
    if (changed) {
      yield* schedulePersist();
    }
    return changed;
  });

  const toggle = Effect.fn('guide.trackerStore.toggle')(function* (key: string) {
    if (!isSafeTrackerKey(key)) {
      return false;
    }
    const nextVal = yield* Ref.modify(stateRef, (current): readonly [boolean, Record<string, 1>] => {
      const next: Record<string, 1> = { ...current };
      if (next[key]) {
        delete next[key];
        return [false, next];
      }
      next[key] = 1;
      return [true, next];
    });
    yield* schedulePersist();
    return nextVal;
  });

  const setMany = Effect.fn('guide.trackerStore.setMany')(function* (
    updates: ReadonlyArray<readonly [string, boolean]>,
  ) {
    const changedCount = yield* Ref.modify(stateRef, (current): readonly [number, Record<string, 1>] => {
      let count = 0;
      let next: Record<string, 1> | null = null;
      for (const [key, checked] of updates) {
        if (!isSafeTrackerKey(key)) {
          continue;
        }
        const target = next ?? current;
        const prev = Boolean(target[key]);
        if (prev === checked) {
          continue;
        }
        if (!next) {
          next = { ...current };
        }
        if (checked) {
          next[key] = 1;
        } else {
          delete next[key];
        }
        count += 1;
      }
      return [count, next ?? current];
    });
    if (changedCount > 0) {
      yield* schedulePersist();
    }
    return changedCount;
  });

  const reset: Effect.Effect<void> = Effect.gen(function* () {
    yield* Ref.set(stateRef, {});
    yield* flushPersist;
  }).pipe(Effect.withSpan('guide.trackerStore.reset'));

  const importJson = Effect.fn('guide.trackerStore.importJson')(function* (rawJson: string) {
    const parsed = yield* Effect.try({
      try: () => parseTrackerImportJson(rawJson),
      catch: (cause) =>
        new TrackerImportError({
          message: cause instanceof Error ? cause.message : String(cause),
        }),
    });
    yield* Ref.set(stateRef, { ...parsed.items });
    yield* flushPersist;
    return parsed;
  });

  const stats = (totals: Readonly<TrackerTotals>, trackedSpecies: ReadonlyMap<number, number>) =>
    Effect.map(Ref.get(stateRef), (trk) => computeTrackerStats(trk, totals, trackedSpecies));

  return {
    getAll,
    has,
    set,
    toggle,
    setMany,
    reset,
    importJson,
    stats,
    flushPersist,
  } satisfies GuideTrackerStoreApi;
});

export const GuideTrackerStoreLive = (options: GuideTrackerStoreOptions = {}) =>
  Layer.effect(GuideTrackerStore, makeGuideTrackerStore(options));

// 3. GuideScoutingService: memoized Boss Team Weakness & Speed Tier scouting
export interface BossScoutingReport {
  readonly scouting: TeamScoutingSummary;
  readonly sharedWeaknesses: ReadonlyArray<{ readonly ti: number; readonly count: number }>;
  readonly aceSpe: number;
  readonly aceName: string;
}

export interface ScoutingCacheStats {
  readonly size: number;
  readonly hits: number;
  readonly misses: number;
}

export interface GuideScoutingServiceApi {
  readonly scoutTeam: (
    cacheKey: string,
    mons: ReadonlyArray<DossierMonInput>,
    types: ReadonlyArray<string>,
    typeEff: ReadonlyArray<ReadonlyArray<number>>,
  ) => Effect.Effect<BossScoutingReport>;
  readonly invalidate: (cacheKey?: string) => Effect.Effect<void>;
  readonly getCacheStats: Effect.Effect<ScoutingCacheStats>;
}

export class GuideScoutingService extends Context.Service<GuideScoutingService, GuideScoutingServiceApi>()(
  'guide/GuideScoutingService',
) {}

export function buildBossScoutingReport(
  mons: ReadonlyArray<DossierMonInput>,
  types: ReadonlyArray<string>,
  typeEff: ReadonlyArray<ReadonlyArray<number>>,
): BossScoutingReport {
  const scouting = computeTeamScouting(
    [...mons],
    [...types],
    typeEff.map((row) => [...row]),
    false,
  );
  const sharedWeaknesses: Array<{ readonly ti: number; readonly count: number }> = [];
  for (const w of scouting.weaknesses) {
    if (w.count >= 2) {
      sharedWeaknesses.push({ ti: w.ti, count: w.count });
      if (sharedWeaknesses.length >= 4) {
        break;
      }
    }
  }
  const aceMember = mons.at(-1);
  const aceSpe = Number(aceMember?.tm.st?.[5] ?? 0);
  const aceName = aceMember?.p?.n || 'Ace';
  return {
    scouting,
    sharedWeaknesses,
    aceSpe,
    aceName,
  };
}

export const makeGuideScoutingService: Effect.Effect<GuideScoutingServiceApi> = Effect.sync(() => {
  const cache = new Map<string, BossScoutingReport>();
  let hits = 0;
  let misses = 0;

  const scoutTeam = (
    cacheKey: string,
    mons: ReadonlyArray<DossierMonInput>,
    types: ReadonlyArray<string>,
    typeEff: ReadonlyArray<ReadonlyArray<number>>,
  ): Effect.Effect<BossScoutingReport> =>
    Effect.sync(() => {
      const cached = cache.get(cacheKey);
      if (cached) {
        hits += 1;
        return cached;
      }
      misses += 1;
      const report = buildBossScoutingReport(mons, types, typeEff);
      cache.set(cacheKey, report);
      return report;
    });

  const invalidate = (cacheKey?: string) =>
    Effect.sync(() => {
      if (cacheKey === undefined) {
        cache.clear();
      } else {
        cache.delete(cacheKey);
      }
    });

  const getCacheStats: Effect.Effect<ScoutingCacheStats> = Effect.sync((): ScoutingCacheStats => ({
    size: cache.size,
    hits,
    misses,
  }));

  return {
    scoutTeam,
    invalidate,
    getCacheStats,
  } satisfies GuideScoutingServiceApi;
});

export const GuideScoutingServiceLive = Layer.effect(GuideScoutingService, makeGuideScoutingService);

// 4. Shared GuideAppRuntime composing all production Effect-TS guide services.
export type GuideAppServices = GuidePrefStore | GuideTrackerStore | GuideScoutingService;

export function createGuideAppLayer(
  options: {
    readonly storage?: KeyValueStorage | null;
    readonly tracker?: GuideTrackerStoreOptions;
  } = {},
): Layer.Layer<GuideAppServices> {
  const base = Layer.mergeAll(GuidePrefStoreLive, GuideTrackerStoreLive(options.tracker), GuideScoutingServiceLive);
  if (options.storage !== undefined) {
    return base.pipe(Layer.provide(Layer.succeed(GuideStorageBackend, options.storage)));
  }
  return base;
}

export const GuideAppLayer: Layer.Layer<GuideAppServices> = createGuideAppLayer();

export const GuideAppRuntime = ManagedRuntime.make(GuideAppLayer);

export function createGuideAppRuntime(
  options: {
    readonly storage?: KeyValueStorage | null;
    readonly tracker?: GuideTrackerStoreOptions;
  } = {},
) {
  return ManagedRuntime.make(createGuideAppLayer(options));
}

export function scoutBossTeamSync(
  cacheKey: string,
  mons: ReadonlyArray<DossierMonInput>,
  types: ReadonlyArray<string>,
  typeEff: ReadonlyArray<ReadonlyArray<number>>,
): BossScoutingReport {
  return GuideAppRuntime.runSync(
    Effect.gen(function* () {
      const scouting = yield* GuideScoutingService;
      return yield* scouting.scoutTeam(cacheKey, mons, types, typeEff);
    }),
  );
}

export function writeGuidePrefSync(key: string, value: string): void {
  GuideAppRuntime.runSync(
    Effect.gen(function* () {
      const prefs = yield* GuidePrefStore;
      yield* Effect.ignore(prefs.setString(key, value));
    }),
  );
}

export function syncGuideTrackerSet(key: string, checked: boolean): boolean {
  return GuideAppRuntime.runSync(
    Effect.gen(function* () {
      const store = yield* GuideTrackerStore;
      return yield* store.set(key, checked);
    }),
  );
}
