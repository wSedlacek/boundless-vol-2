import { readFileSync } from 'node:fs';
import { describe, expect, test } from 'bun:test';
import meta from '../src/generated/meta.json';
import {
  formatGateInteriorButtonLabel,
  resolveRouteGate,
  resolveRouteGatePin,
  wantsGateInterior,
} from '../src/lib/route-gates';
import type { RouteGateMapEntry } from '../src/lib/route-gates';

const { MAPS_META: maps }: { MAPS_META: Record<string, RouteGateMapEntry> } = JSON.parse(
  readFileSync(new URL('../public/' + meta.data.core, import.meta.url), 'utf8'),
);

const idMap: Record<string, string> = JSON.parse(
  readFileSync(new URL('../public/' + meta.data.idMap, import.meta.url), 'utf8'),
);

describe('route-gates resolver', () => {
  test('resolves Aspertia Gate cleanly in both directions and summarizes gate loot', () => {
    const toRoute19 = resolveRouteGate(427, 438, maps);
    expect(toRoute19).toEqual({
      gateZid: 438,
      gateTitle: 'Aspertia Gate',
      nextAnchor: 'zone-437',
      nextZid: 437,
      nextTitle: 'Route 19',
      contentsCount: 2,
      contentsSummary: '1 Item · 1 Event',
    });

    const toAspertia = resolveRouteGate(437, 438, maps);
    expect(toAspertia).toEqual({
      gateZid: 438,
      gateTitle: 'Aspertia Gate',
      nextAnchor: 'zone-427',
      nextZid: 427,
      nextTitle: 'Aspertia City',
      contentsCount: 2,
      contentsSummary: '1 Item · 1 Event',
    });
  });

  test('resolves split-route gates including base-ID spans (Marvelous Bridge East -> Route 15)', () => {
    expect(resolveRouteGate(44_602, 447, maps)?.nextAnchor).toBe('zone-448');
    expect(resolveRouteGate(448, 447, maps)?.nextAnchor).toBe('zone-44602');
    expect(resolveRouteGate(32_601, 51, maps)?.nextAnchor).toBe('zone-32');
    expect(resolveRouteGate(32, 51, maps)?.nextAnchor).toBe('zone-32601');
    expect(resolveRouteGate(32, 252, maps)?.nextAnchor).toBe('zone-155');
    expect(resolveRouteGate(26_302, 380, maps)).toMatchObject({
      gateZid: 380,
      gateTitle: 'Bridge Gate',
      nextAnchor: 'zone-378',
      nextZid: 378,
    });
  });

  test('does not misclassify Plasma Frigate or non-gate buildings as route gates', () => {
    expect(resolveRouteGate(552, 553, maps)).toBeNull();
    expect(resolveRouteGate(427, 435, maps)).toBeNull(); // Pokémon Center
    expect(resolveRouteGate(427, 429, maps)).toBeNull(); // House
  });

  test('returns null for ambiguous multi-exit and 0-exit gates so they still open interior maps', () => {
    // Route 4 North -> Route Gate 159 exits to both 157 and 158 (neither matches 326).
    expect(resolveRouteGate(326, 159, maps)).toBeNull();
    // Johto stub gates with 0 warp exits.
    expect(resolveRouteGate(1061, 1078, maps)).toBeNull();
    expect(resolveRouteGate(1052, 1154, maps)).toBeNull();
  });

  test('summarizes gifts, items, and events inside gates', () => {
    const nacreneGate = resolveRouteGate(16, 27, maps);
    expect(nacreneGate?.nextAnchor).toBe('zone-321');
    expect(nacreneGate?.contentsCount).toBe(1);
    expect(nacreneGate?.contentsSummary).toBe('1 Special');

    const route4Gate = resolveRouteGate(32_601, 51, maps);
    expect(route4Gate?.contentsSummary).toContain('1 Item');
    expect(route4Gate?.contentsSummary).toContain('1 Event');
  });

  test('resolveRouteGatePin requires an interior or warp pin with iz', () => {
    const aspertiaPins = maps['427']?.p || [];
    const gatePin = aspertiaPins.find((p) => p.iz === 438);
    expect(gatePin).toBeDefined();
    expect(resolveRouteGatePin(427, gatePin, maps)?.nextAnchor).toBe('zone-437');
    expect(resolveRouteGatePin(427, { k: 'item', iz: 438 }, maps)).toBeNull();
    expect(resolveRouteGatePin(427, { k: 'interior' }, maps)).toBeNull();
  });

  test('every resolved outdoor route gate points to a real guide anchor in id_map', () => {
    let resolvedCount = 0;
    for (const [zid, map] of Object.entries(maps)) {
      if (map.int === 1) {
        continue;
      }
      for (const pin of map.p || []) {
        const target = resolveRouteGatePin(zid, pin, maps);
        if (!target) {
          continue;
        }
        resolvedCount++;
        expect(idMap[target.nextAnchor]).toBeDefined();
      }
    }
    expect(resolvedCount).toBeGreaterThanOrEqual(67);
  });

  test('wantsGateInterior detects Alt or Shift without triggering on Ctrl/Meta/plain clicks', () => {
    expect(wantsGateInterior(null)).toBe(false);
    expect(wantsGateInterior({})).toBe(false);
    expect(wantsGateInterior({ altKey: true })).toBe(true);
    expect(wantsGateInterior({ shiftKey: true })).toBe(true);
    expect(wantsGateInterior({ altKey: true, shiftKey: true })).toBe(true);
    expect(wantsGateInterior({ altKey: false, shiftKey: false })).toBe(false);
  });

  test('formatGateInteriorButtonLabel renders compact interior loot counts or fallback label', () => {
    expect(formatGateInteriorButtonLabel({ contentsCount: 2, contentsSummary: '1 Item · 1 Event' })).toBe('Inside · 2');
    expect(formatGateInteriorButtonLabel({ contentsCount: 3, contentsSummary: '' })).toBe('Inside · 3');
    expect(formatGateInteriorButtonLabel({ contentsCount: 0, contentsSummary: '' })).toBe('Inside Gate');
  });
});
