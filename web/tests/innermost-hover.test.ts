import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

const src = readFileSync(resolve(import.meta.dirname, '../tailwind/guide.mjs'), 'utf8');

describe('innermost hover targeting', () => {
  test('gates plugin hover and active selectors behind nested controls', () => {
    expect(src).toContain('preferInnermostTarget');
    expect(src).toContain(':hover:not(:has(${INNERMOST_TARGET}:is(:hover,:active)))');
    expect(src).toContain(':active:not(:has(${INNERMOST_TARGET}:active))');
    expect(src).toContain('[data-move-link]');
    expect(src).toContain('[data-ab-link]');
    expect(src).toContain('[data-item-link]');
  });

  test('keeps full-card hit layers from cancelling the card highlight', () => {
    expect(src).toContain("const CARD_HIT_SURFACE = ':is(button.inset-0,.trm-open)'");
    expect(src).toContain(':not(${CARD_HIT_SURFACE})');
  });

  test('does not rewrite media queries that mention hover', () => {
    expect(src).toContain("selector.startsWith('@')");
  });

  test('clears the ancestor press wash during hold and after release', () => {
    expect(src).toContain("const PRESS_WASH_HOST = ':where(.clk-card,.dex-card,.trm-card,.leg-card)'");
    expect(src).toContain('[PRESS_WASH_HOST]: {');
    expect(src).toContain("'box-shadow': 'var(--clk-rest-shadow, none) !important'");
    expect(src).toContain("'--clk-rest-shadow': '0 2px 12px rgba(251,191,36,.12)'");
    expect(src).toContain('`.clk-card:not(.rt-mon)${HOVER_GATE}`');
  });
});

describe('compact trainer row feedback', () => {
  test('keeps hover and press fills stronger than the mobile transparent rest', () => {
    const walkthrough = readFileSync(resolve(import.meta.dirname, '../tailwind/walkthrough-dex.mjs'), 'utf8');
    const mobile = readFileSync(resolve(import.meta.dirname, '../tailwind/mobile.mjs'), 'utf8');
    expect(mobile).toContain('[background:transparent]!');
    expect(walkthrough).toContain("['.rt-mon.clk-card:hover', '[background:#f8fafc]!']");
    expect(walkthrough).toContain("['html[data-theme=\"dark\"] .rt-mon.clk-card:hover', '[background:#141418]!']");
    expect(walkthrough).toContain("['.rt-mon.clk-card:active', '[background:#f8fafc]!']");
    expect(walkthrough).toContain("['html[data-theme=\"dark\"] .rt-mon.clk-card:active', '[background:#141418]!']");
  });
});
