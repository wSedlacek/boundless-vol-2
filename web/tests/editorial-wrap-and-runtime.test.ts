import { describe, expect, test } from 'bun:test';
import { Effect } from 'effect';
import { getArtWrapPolygon } from '../src/lib/editorial-art-contours';
import { getEditorialArtWrapPolygon, getTrainerArtWrapPolygon } from '../src/lib/editorial-art';
import {
  GuideAppRuntime,
  GuidePrefStore,
  GuideScoutingService,
  GuideTrackerStore,
  createGuideAppRuntime,
} from '../src/lib/guide/services';

describe('editorial wrap polygons', () => {
  test('getArtWrapPolygon returns left and right CSS polygons for known assets and null for unknown paths', () => {
    const left = getArtWrapPolygon('/art/trainers/elesa.webp', 'left');
    const right = getArtWrapPolygon('/art/trainers/elesa.webp', 'right');

    expect(left).toMatch(/^polygon\(0\.0% 0\.0%, .+, 0\.0% 100\.0%\)$/u);
    expect(right).toMatch(/^polygon\(100\.0% 0\.0%, .+, 100\.0% 100\.0%\)$/u);
    expect(getArtWrapPolygon('/art/does-not-exist.webp', 'left')).toBeNull();
  });

  test('getEditorialArtWrapPolygon and getTrainerArtWrapPolygon resolve slugs cleanly', () => {
    expect(getEditorialArtWrapPolygon('kyurem-black', 'right')).toMatch(/^polygon\(/u);
    expect(getTrainerArtWrapPolygon('cheren', 'left')).toMatch(/^polygon\(/u);
    expect(getEditorialArtWrapPolygon('missing-mon', 'left')).toBeNull();
    expect(getTrainerArtWrapPolygon('missing-trainer', 'right')).toBeNull();
  });
});

describe('GuideAppRuntime', () => {
  test('composes GuidePrefStore, GuideTrackerStore, and GuideScoutingService on the shared runtime', () => {
    const result = GuideAppRuntime.runSync(
      Effect.gen(function* () {
        const prefs = yield* GuidePrefStore;
        const tracker = yield* GuideTrackerStore;
        const scouting = yield* GuideScoutingService;
        const fallback = yield* prefs.getString('__wave2_missing_key__', 'ok');
        const stats = yield* scouting.getCacheStats;
        const items = yield* tracker.getAll;
        return { fallback, stats, items };
      }),
    );

    expect(result.fallback).toBe('ok');
    expect(result.stats.size).toBeGreaterThanOrEqual(0);
    expect(typeof result.items).toBe('object');
  });

  test('createGuideAppRuntime isolates prefs and tracker writes against an in-memory store', async () => {
    const backing = new Map<string, string>();
    const storage = {
      getItem: (key: string) => backing.get(key) ?? null,
      setItem: (key: string, value: string) => {
        backing.set(key, value);
      },
      removeItem: (key: string) => {
        backing.delete(key);
      },
    };
    const runtime = createGuideAppRuntime({ storage, tracker: { storageKey: 'test_trk' } });
    try {
      const out = await runtime.runPromise(
        Effect.gen(function* () {
          const prefs = yield* GuidePrefStore;
          const tracker = yield* GuideTrackerStore;
          yield* prefs.setString('diff', 'challenge');
          const diff = yield* prefs.getString('diff', 'normal');
          const toggled = yield* tracker.toggle('boss:elesa');
          yield* tracker.flushPersist;
          return { diff, toggled };
        }),
      );

      expect(out).toEqual({ diff: 'challenge', toggled: true });
      expect(backing.get('diff')).toBe('challenge');
      expect(backing.get('test_trk')).toContain('boss:elesa');
    } finally {
      await runtime.dispose();
    }
  });
});
