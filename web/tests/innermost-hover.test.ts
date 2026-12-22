import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { preferInnermostTarget } from '../tailwind/rules.ts';

const src = ['guide', 'rules']
  .map((name) => readFileSync(resolve(import.meta.dirname, `../tailwind/${name}.ts`), 'utf8'))
  .join('\n');
const baseSrc = readFileSync(resolve(import.meta.dirname, '../tailwind/base-topbar.ts'), 'utf8');
const enhSrc = readFileSync(resolve(import.meta.dirname, '../tailwind/enhancements.ts'), 'utf8');

describe('innermost hover targeting', () => {
  test('gates container hover and active selectors behind nested controls', () => {
    expect(src).toContain('preferInnermostTarget');
    expect(src).toContain(':hover:not(:has(${INNERMOST_TARGET}:is(:hover,:active)))');
    expect(src).toContain(':active:not(:has(${INNERMOST_TARGET}:active))');
    expect(src).toContain('[data-move-link]');
    expect(src).toContain('[data-ab-link]');
    expect(src).toContain('[data-item-link]');

    for (const sel of [
      '.dex-card:hover',
      '.trm-card:hover',
      '.clk-card:not(.rt-mon):hover',
      '.rt-mon.clk-card:active',
      '.gp-choice-opt:hover',
      '.gp-evo-pane.clk-card:hover',
      '.ak-row:hover',
      '.pf-tc.pf-tc-open:hover',
      '.pf-pmon.shiny-card:hover',
      '.uc-gift-card.shiny-card:hover',
      '.clk-row:hover',
      '.clk-link:hover',
      '.rt-hdr.clk-tr-hdr:hover .rt-name',
    ]) {
      expect(preferInnermostTarget(sel)).toContain(':not(:has(');
    }
  });

  test('skips :has() injection on leaf buttons, links, tabs and nested controls', () => {
    for (const sel of [
      '.tb-link:hover',
      '.qx-tab:hover',
      '.pf-btn:hover',
      '.topbar-brand:active',
      '.gp-choice-opt.claimed .gp-claim-btn:hover',
      '.atlas-viewport:hover .atlas-layer-btn, .atlas-layer-btn:focus-visible',
      ':where(button, [data-slot="button"]):not(:disabled):active',
    ]) {
      expect(preferInnermostTarget(sel)).toBe(sel);
    }

    const mixed = preferInnermostTarget(
      '.dex-card:hover .dex-spr, .pf-dash-kpi:hover > span, .trm-card:hover .mon-spr',
    );
    const parts = mixed.split(', ');
    expect(parts[0]).toContain(':not(:has(');
    expect(parts[1]).toBe('.pf-dash-kpi:hover > span');
    expect(parts[2]).toContain(':not(:has(');
  });

  test('keeps full-card hit layers from cancelling the card highlight', () => {
    expect(src).toContain("const CARD_HIT_SURFACE = 'button.inset-0'");
    expect(src).toContain(':not(${CARD_HIT_SURFACE})');
  });

  test('does not rewrite media queries that mention hover', () => {
    expect(src).toContain("selector.startsWith('@')");
    expect(preferInnermostTarget('@media (hover: hover)')).toBe('@media (hover: hover)');
  });

  test('uses lightweight zero-JS CSS :active feedback without WebKit 100vmax shadow hacks', () => {
    expect(src).not.toContain('PRESS_WASH_HOST');
    expect(src).not.toContain('--clk-rest-shadow');
    expect(src).not.toContain('100vmax');
    expect(src).toContain(':where(button, [data-slot="button"])');
    expect(src).toContain('.clk-card:not(.rt-mon):active');
    expect(src).toContain('opacity-85');
    expect(src).toContain('opacity-90');
  });

  test('avoids root-level html:has() selectors that trigger document-wide invalidation', () => {
    expect(baseSrc).not.toContain('html:has(');
    expect(enhSrc).not.toContain('html:has(');
    expect(enhSrc).toContain('html[data-view="map"], html[data-view="map"] body');
    expect(enhSrc).toContain('html[data-view="map"] body, html[data-view="map"] main');
  });
});

describe('compact trainer row feedback', () => {
  test('keeps hover and press fills stronger than the mobile transparent rest', () => {
    const walkthrough = readFileSync(resolve(import.meta.dirname, '../tailwind/walkthrough-dex.ts'), 'utf8');
    const mobile = readFileSync(resolve(import.meta.dirname, '../tailwind/mobile.ts'), 'utf8');
    expect(mobile).toContain('[background:transparent]!');
    expect(walkthrough).toContain("['.rt-mon.clk-card:hover', '[background:var(--color-slate-50)]!']");
    expect(walkthrough).toContain("['html[data-theme=\"dark\"] .rt-mon.clk-card:hover', '[background:#141418]!']");
    expect(walkthrough).toContain("['.rt-mon.clk-card:active', '[background:var(--color-slate-50)]!']");
    expect(walkthrough).toContain("['html[data-theme=\"dark\"] .rt-mon.clk-card:active', '[background:#141418]!']");
  });
});
