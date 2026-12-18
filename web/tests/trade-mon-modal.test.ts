import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

describe('trade receive → full mon modal', () => {
  test('guide-engine opens trade mons with nature, IVs, ability, held item, and moves', () => {
    const src = readFileSync(resolve(import.meta.dirname, '../src/lib/guide-engine.js'), 'utf8');
    expect(src).toContain('function openTradeMonFromEl');
    expect(src).toContain("kind: 'trade'");
    expect(src).toContain('tradeIvsToDisplay');
    expect(src).toContain('movesAtLevel');
    expect(src).toContain('.trc-recv[data-dex]');
    expect(src).toContain('.tr-get[data-dex]');
    expect(src).toContain("tm.kind === 'trade'");
    expect(src).toContain('is-trade');
  });

  test('build_full_guide stamps trade receive sides with data-trade-* attrs', () => {
    const src = readFileSync(resolve(import.meta.dirname, '../../tools/guide/build_full_guide.py'), 'utf8');

    expect(src).toContain('data-trade-lv');
    expect(src).toContain('data-trade-nat');
    expect(src).toContain('data-trade-ab');
    expect(src).toContain('data-trade-ivs');
    expect(src).toContain('data-trade-loc');
    expect(src).toContain('trc-recv clk-link');
    expect(src).toContain('tr-get clk-link');
  });
});
