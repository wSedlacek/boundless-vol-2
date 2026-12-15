import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { computeTopMenuPosition } from '../src/lib/topbar-dropdown';

describe('topbar dropdown trigger alignment', () => {
  test('right-aligns Difficulty dropdown directly beneath far-right Easy trigger on iPhone', () => {
    // 402px viewport, Easy trigger on right edge (332..394), 318px dropdown
    const pos = computeTopMenuPosition({ left: 332, right: 394, bottom: 60 }, 318, 402);
    expect(pos).toEqual({ top: 66, left: 76 });
    expect(pos.left + 318).toBe(394);
  });

  test('right-aligns Starter dropdown directly beneath Starter trigger on iPhone and tablet', () => {
    const phone = computeTopMenuPosition({ left: 248, right: 328, bottom: 60 }, 278, 402);
    expect(phone).toEqual({ top: 66, left: 50 });
    expect(phone.left + 278).toBe(328);

    const tablet = computeTopMenuPosition({ left: 498, right: 578, bottom: 60 }, 278, 667);
    expect(tablet).toEqual({ top: 66, left: 300 });
    expect(tablet.left + 278).toBe(578);
  });

  test('left-aligns Reference dropdown directly beneath left-edge Ref trigger', () => {
    const phone = computeTopMenuPosition({ left: 8, right: 68, bottom: 60 }, 386, 402);
    expect(phone).toEqual({ top: 66, left: 8 });

    const tablet = computeTopMenuPosition({ left: 8, right: 68, bottom: 60 }, 416, 667);
    expect(tablet).toEqual({ top: 66, left: 8 });
  });

  test('clamps dropdown cleanly within viewport margins on narrow 320px screens', () => {
    const pos = computeTopMenuPosition({ left: 256, right: 312, bottom: 58 }, 304, 320);
    expect(pos).toEqual({ top: 64, left: 8 });
    expect(pos.left + 304).toBe(312);
  });

  test('mobile CSS explicitly aligns #tb-diff-pop and #tb-st-pop to the right edge so ID width never pins left', () => {
    const mobileCss = readFileSync(resolve(import.meta.dir, '../src/styles/08-mobile.css'), 'utf8');
    expect(mobileCss).toContain('#tb-ref-pop { left: 8px; right: auto; width: min(416px, calc(100vw - 16px)); }');
    expect(mobileCss).toContain('#tb-st-pop { left: auto; right: 8px; width: min(278px, calc(100vw - 16px)); }');
    expect(mobileCss).toContain('#tb-diff-pop { left: auto; right: 8px; width: min(318px, calc(100vw - 16px)); }');
  });
});
