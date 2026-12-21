import { describe, expect, test } from 'bun:test';
import { readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { isPinTrackerDone, resolveEventAnchorTracker, resolveMapPinTracker } from '../src/lib/guide/pin-tracker';
import type { GuideMapPin } from '../src/lib/guide/engine-context';

describe('event pin tracker resolution', () => {
  test('resolves woven story-beat anchors to ev:{zid}:{code}', () => {
    expect(resolveEventAnchorTracker('ev-437-e1')).toEqual({ key: 'ev:437:E1' });
    expect(resolveEventAnchorTracker('#ev-44602-e2')).toEqual({ key: 'ev:44602:E2' });
    expect(resolveEventAnchorTracker('join-avenue-hub')).toEqual({ key: 'ev:490:E1' });
  });

  test('resolves linked rival, boss, and multi-trainer event anchors', () => {
    expect(resolveEventAnchorTracker('sd-tr-166')).toEqual({ key: 'boss:hugh-2' });
    expect(resolveEventAnchorTracker('sd-hugh-pwt')).toEqual({ key: 'boss:hugh-3' });
    expect(resolveEventAnchorTracker('mb-tr-690')).toEqual({ key: 'tr:690' });
    expect(resolveEventAnchorTracker('sd-tr-852')).toEqual({ key: 'tr:852' });
    expect(resolveEventAnchorTracker('sd-tr-342')).toEqual({ key: 'sd:342', group: ['tr:342', 'tr:356'] });
    expect(resolveEventAnchorTracker('sd-tr-687')).toEqual({ key: 'sd:687', group: ['tr:687', 'tr:688', 'tr:689'] });
    expect(resolveEventAnchorTracker('mb-tr-821')).toEqual({ key: 'mb:821', group: ['tr:821', 'tr:820', 'tr:817'] });
  });

  test('evaluates single and multi-trainer group completion in TRK', () => {
    const groupBinding = resolveMapPinTracker(495, 1, { k: 'event', c: 'E2', ea: 'sd-tr-342' });
    expect(isPinTrackerDone(groupBinding, {})).toBe(false);
    expect(isPinTrackerDone(groupBinding, { 'tr:342': 1 })).toBe(false);
    expect(isPinTrackerDone(groupBinding, { 'tr:342': 1, 'tr:356': 1 })).toBe(true);
    expect(isPinTrackerDone(groupBinding, { 'sd:342': 1 })).toBe(true);

    expect(resolveMapPinTracker(437, 0, { k: 'warp', c: '→' })).toBeNull();
    expect(resolveMapPinTracker(437, 0, { k: 'interior', c: 'B1' })).toBeNull();
    expect(resolveMapPinTracker(446, 2, { k: 'trainer', c: 'T1', id: 392 })).toEqual({ key: 'tr:392' });
    expect(resolveMapPinTracker(437, 6, { k: 'item', c: '1' })).toEqual({ key: 'mp:437:6' });
  });

  test('every ea-linked event pin in unpacked core MAPS_META resolves to a tracker binding', () => {
    const dataDir = resolve(import.meta.dirname, '../public/data');
    let coreFile: string | undefined;
    try {
      coreFile = readdirSync(dataDir).find((f) => /^core\.[0-9a-f]+\.json$/u.test(f));
    } catch {
      return;
    }
    if (!coreFile) {
      return;
    }
    const core = JSON.parse(readFileSync(resolve(dataDir, coreFile), 'utf8')) as {
      MAPS_META?: Record<string, { p?: ReadonlyArray<GuideMapPin> }>;
    };
    const mapsMeta = core.MAPS_META ?? {};
    let checked = 0;
    for (const [zid, map] of Object.entries(mapsMeta)) {
      for (const [idx, pin] of (map.p ?? []).entries()) {
        if (pin.k === 'event' && pin.ea) {
          const binding = resolveMapPinTracker(zid, idx, pin);
          expect(binding).not.toBeNull();
          expect(binding?.key.startsWith('mp:')).toBe(false);
          checked += 1;
        }
      }
    }
    expect(checked).toBeGreaterThan(80);
  });
});
