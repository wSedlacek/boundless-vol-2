import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

const css = (f: string) => readFileSync(join(import.meta.dir, '..', 'src', 'styles', f), 'utf8');

describe('Holistic line-break quality (no lone-word last lines)', () => {
  const base = css('01-base-topbar.css');

  test('body copy uses text-wrap: pretty', () => {
    expect(base).toMatch(/p, li, dd, td[^{]*\{\s*text-wrap: pretty;/);
  });

  test('titles, headers, subtitles, chips & strips use text-wrap: balance', () => {
    const m = base.match(/h1, h2, h3[^{]*\{\s*text-wrap: balance;/);
    expect(m).not.toBeNull();
    for (const sel of ['[class*="-ttl"]', '[class*="-title"]', '[class*="-hdr"]', '[class*="-sub"]', '[class*="-strip"]']) {
      expect(m![0]).toContain(sel);
    }
  });

  test('difficulty strip segments never split mid-segment', () => {
    expect(base).toContain('.dseg { white-space: nowrap; }');
  });
});
