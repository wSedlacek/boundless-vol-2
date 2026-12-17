import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { resolveGrottoAnchor } from '../src/lib/specific-anchors';

describe('atlas pin ↔ legend link parity', () => {
  test('guide engine routes map markers through jumpToAtlasPin (including grottos)', () => {
    const src = readFileSync(resolve(import.meta.dirname, '../src/lib/guide-engine.js'), 'utf8');
    expect(src).toContain('function jumpToAtlasPin');
    expect(src).toContain("p.k === 'grotto'");
    expect(src).toContain('grottoOrdinalInZone');
    expect(src).toContain('resolveGrottoAnchor');
    expect(src).toContain('jumpToAtlasPin(${zid},${idx})');
    expect(src).toContain('jumpToAtlasPin(${Number(zid)},${pi})');
    // Upgrade path rewrites SSR pins so prebuilt HTML without grotto onclick still works.
    expect(src).toContain('atlasPinIsClickable');
  });

  test('build_full_guide emits jumpToAtlasPin for grotto map markers', () => {
    const src = readFileSync(resolve(import.meta.dirname, '../../tools/guide/build_full_guide.py'), 'utf8');
    expect(src).toContain("k in ('static', 'gift', 'trade', 'grotto')");
    expect(src).toContain('jumpToAtlasPin({zid},{idx})');
  });

  test('Floccesy Ranch G1 resolves to the same Appendix B card as the legend', () => {
    expect(resolveGrottoAnchor('Hidden Grotto', 'zone-445', 0)).toBe('grotto-0');
    expect(resolveGrottoAnchor('G1', 'zone-445', 0)).toBe('grotto-0');
  });

  test('journey milestone clicks route through scrollToAnchor (not bare hash)', () => {
    const src = readFileSync(resolve(import.meta.dirname, '../src/lib/guide-engine.js'), 'utf8');
    const block = src.slice(
      src.indexOf('function initJourneyScrollSpy'),
      src.indexOf("document.addEventListener('guide:header-mounted'"),
    );
    expect(block).toContain("closest?.('.j-step')");
    expect(block).toContain('scrollToAnchor(id');
    expect(block).not.toContain('pinnedStepIdx');
    // Scrub follows absolute pointer X; scroll-spy must not overwrite fill while dragging.
    expect(block).toContain('seek(contentX(e.clientX))');
    expect(block).toContain('scrubbing && lastScrubX');
    expect(block).not.toContain('seek(drag.startContentX + dx)');
    // Scrub seeks must not enter fling-empty mode  -  mount under the thumb while dragging.
    expect(block).toContain('setScrubbing(true)');
    expect(block).toContain('_journeyScrubbing');
  });

  test('connection / warp jumps close the World Map before scrolling the guide', () => {
    const src = readFileSync(resolve(import.meta.dirname, '../src/lib/guide-engine.js'), 'utf8');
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
