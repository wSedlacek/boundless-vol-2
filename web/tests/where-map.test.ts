import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { resolveGrottoAnchor } from '../src/lib/specific-anchors';
import {
  grottoMapTarget,
  parseWhereMapAttr,
  resolveWhereMapTarget,
  TRADE_WHERE_MAP,
  whereMapAttr,
} from '../src/lib/where-map';

describe('where-map links', () => {
  test('all 20 grotto cards point back to their own atlas entrance', () => {
    expect(grottoMapTarget(0)).toEqual({ zid: 445, ordinal: 0 });
    expect(grottoMapTarget(5)).toEqual({ zid: 331, ordinal: 1 });
    expect(grottoMapTarget(20)).toBeNull();
    for (let id = 0; id < 20; id++) {
      const target = grottoMapTarget(id);
      expect(resolveGrottoAnchor('', `zone-${target?.zid}`, target?.ordinal)).toBe(`grotto-${id}`);
    }
  });

  test('curated trade buildings open interior maps', () => {
    expect(resolveWhereMapTarget('Route 4 (East House)')).toEqual({ mode: 'interior', zid: 520 });
    expect(resolveWhereMapTarget('Goldenrod City (Dept. Store 5F)')).toEqual({
      mode: 'interior',
      zid: 1142,
    });
    expect(TRADE_WHERE_MAP['route 4 (east house)']?.zid).toBe(520);
  });

  test('xtransceiver trades have no map target', () => {
    expect(resolveWhereMapTarget('Xtransceiver (Yancy)')).toBeNull();
    expect(resolveWhereMapTarget('Xtransceiver (Curtis)')).toBeNull();
  });

  test('attr helpers round-trip', () => {
    expect(whereMapAttr({ mode: 'interior', zid: 520 })).toBe('interior:520');
    expect(parseWhereMapAttr('atlas:326')).toEqual({ mode: 'atlas', zid: 326 });
    expect(parseWhereMapAttr('nope')).toBeNull();
  });

  test('guide-engine wires click + upgrade paths', () => {
    const src = readFileSync(resolve(import.meta.dirname, '../src/lib/guide-engine.js'), 'utf8');
    expect(src).toContain('upgradeWhereMapLinks');
    expect(src).toContain('data-where-map');
    expect(src).toContain('openWhereMapTarget');
  });

  test('build_full_guide stamps WHERE map links for trades', () => {
    const src = readFileSync(resolve(import.meta.dirname, '../../tools/guide/build_full_guide.py'), 'utf8');

    expect(src).toContain('TRADE_WHERE_MAP');
    expect(src).toContain('_trade_where_link');
    expect(src).toContain('data-where-map');
    expect(src).toContain('openInteriorMap');
  });
});
