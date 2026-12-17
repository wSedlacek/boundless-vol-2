import { utilityList } from './tailwind';
import shellRules from '../tailwind/base-topbar.mjs';
import { describe, expect, test } from 'bun:test';

describe('Holistic line-break quality (no lone-word last lines)', () => {
  const base = utilityList(shellRules);

  test('body copy uses text-wrap: pretty', () => {
    expect(base).toMatch(/p, li, dd, td.* text-pretty/);
  });

  test('titles, headers, subtitles, chips & strips use text-wrap: balance', () => {
    const m = /h1, h2, h3.* text-balance/.exec(base);

    expect(m).not.toBeNull();

    for (const sel of [
      '[class*="-ttl"]',
      '[class*="-title"]',
      '[class*="-hdr"]',
      '[class*="-sub"]',
      '[class*="-strip"]',
    ]) {
      expect(m?.[0]).toContain(sel);
    }
  });

  test('difficulty strip segments never split mid-segment', () => {
    expect(base).toContain('.dseg whitespace-nowrap');
  });
});
