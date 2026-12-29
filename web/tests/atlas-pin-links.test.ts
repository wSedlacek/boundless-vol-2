import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { resolveGrottoAnchor } from '../src/lib/specific-anchors';
import kanto from '../src/lib/unwritten-kanto-world.json';
import { readGuideEngineSource } from './fixtures';

describe('atlas pin ↔ legend link parity', () => {
  test('Route 2 exits line up with the two gates and the path to Viridian City', () => {
    const exits = kanto.areas['Route 2 (North)'].pins.filter((pin) => pin.k === 'warp');
    // The 32-tile map has gate triggers at columns 10–11 and 26–27, and a south opening at 0–5.
    expect(exits.map(({ x, y }) => [Math.round((x * 32) / 100), y < 50 ? 'north' : 'south'])).toEqual([
      [11, 'north'],
      [27, 'north'],
      [3, 'south'],
    ]);
  });

  test('guide engine routes map markers through jumpToAtlasPin (including grottos)', () => {
    const src = readGuideEngineSource();
    expect(src).toContain('function jumpToAtlasPin');
    expect(src).toContain("p.k === 'grotto'");
    expect(src).toContain('grottoOrdinalInZone');
    expect(src).toContain('resolveGrottoAnchor');
    expect(src).toContain('jumpToAtlasPin(${zid},${idx},event)');
    expect(src).toContain('jumpToAtlasPin(${Number(zid)},${pi},event)');
    // Upgrade path rewrites SSR pins so prebuilt HTML without grotto onclick still works.
    expect(src).toContain('atlasPinIsClickable');
  });

  test('build_full_guide emits jumpToAtlasPin for grotto map markers', () => {
    const src = readFileSync(resolve(import.meta.dirname, '../../tools/guide/build_full_guide.py'), 'utf8');
    expect(src).toContain("k in ('static', 'gift', 'trade', 'grotto')");
    expect(src).toContain('jumpToAtlasPin({zid},{idx},event)');
  });

  test('Floccesy Ranch G1 resolves to the same Appendix B card as the legend', () => {
    expect(resolveGrottoAnchor('Hidden Grotto', 'zone-445', 0)).toBe('grotto-0');
    expect(resolveGrottoAnchor('G1', 'zone-445', 0)).toBe('grotto-0');
  });

  test('connection / warp jumps close the World Map before scrolling the guide', () => {
    const src = readGuideEngineSource();
    const scrollFn = src.slice(src.indexOf('function scrollToMapTarget'), src.indexOf('function scrollToMapZone'));
    expect(scrollFn).toContain('closeWorldMapModal');
    const jumpFn = src.slice(
      src.indexOf('function jumpToGuideAnchor'),
      src.indexOf('function _ensureTargetVisibleInRef'),
    );
    expect(jumpFn).toContain('closeWorldMapModal');
    // <a.ak-link href="#zone-…"> must call scrollToMapTarget (not native hash scroll).
    expect(src).toContain('a.ak-link[href^="#"]');
    expect(src).toContain('dataset.warpBound');
  });

  test('zone-content exposes Connections & Exits for the World Map drawer', () => {
    const src = readFileSync(resolve(import.meta.dirname, '../src/lib/zone-content.ts'), 'utf8');
    expect(src).toContain('links: Array<HTMLElement>');
    expect(src).toContain('connections?');
    expect(src).toContain('scrollToMapTarget');
    // Cloning for the drawer must not rewrite scrollToMapTarget('zone-…') → wm-zone-….
    expect(src).toContain('JUMP_CALL');
    expect(src).toContain(String.raw`\0JUMP`);
  });
});
