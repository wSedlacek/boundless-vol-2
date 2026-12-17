import { describe, expect, it } from 'bun:test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

describe('atlas statics route upgrade', () => {
  it('does not inject static battle cards into route spreads', () => {
    const src = readFileSync(resolve(import.meta.dirname, '../src/lib/atlas-statics.ts'), 'utf8');
    expect(src).toContain('jumpToAtlasPin');
    expect(src).not.toContain('insertAdjacentHTML');
    expect(src).not.toContain('battleCard(');
    expect(src).toContain('trm-card[data-static-id]');
  });
});
