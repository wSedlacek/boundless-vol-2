import { readFileSync } from 'node:fs';
import { describe, expect, test } from 'bun:test';
import {
  COVER_KICKER,
  COVER_SUB,
  COVER_TITLE_PREFIX,
  coverShortcuts,
  extractCoverStatsHtml,
  stripCoverHeader,
} from '../src/lib/cover-html';

const introHtml = JSON.parse(readFileSync(new URL('../src/generated/meta.json', import.meta.url), 'utf8'))
  .introHtml as string;

describe('cover-html', () => {
  test('extracts cover-stats without truncating nested cstat divs', () => {
    const stats = extractCoverStatsHtml(introHtml);
    expect(stats).toContain('class="cover-stats"');
    expect(stats).toContain('2 Regions');
    expect(stats).toContain('130 Megas');
    expect(stats).toContain('Across 116 Species');
    expect(stats).toContain('62 Key Battles');
    expect(stats).toContain('3+ Counters Each');
    expect(stats).not.toContain('199 TMs');
    expect(stats).not.toContain('13 → 95');
    expect((stats.match(/class="cstat"/g) || []).length).toBe(6);
  });

  test('strips the generated long cover header', () => {
    const stripped = stripCoverHeader(introHtml);
    expect(stripped).not.toContain('class="cover"');
    expect(stripped).not.toContain('Volume 1 Unova');
    expect(stripped).toContain('id="difficulty-select"');
  });

  test('WalkthroughCover shares cover copy constants and keeps primary CTAs', () => {
    const coverSrc = readFileSync(new URL('../src/components/WalkthroughCover.svelte', import.meta.url), 'utf8');
    expect(COVER_KICKER).toBeTruthy();
    expect(COVER_TITLE_PREFIX).toContain('Boundless Black');
    expect(COVER_SUB).toContain('Aspertia City');
    expect(coverSrc).toContain('data-guide-page="v3-ch-1"');
    expect(coverSrc).toContain('href="/patcher"');
    expect(coverSrc).toContain('href="/features"');
    expect(coverSrc).toContain('href="/dex"');
    // Mobile hero stays a single 2-button row (Start Walkthrough + 3DS Patcher)
    expect(coverShortcuts.start.class).not.toContain('max-[560px]:hidden');
    expect(coverShortcuts.patcher.class).not.toContain('max-[560px]:hidden');
    expect(coverShortcuts.features.class).toContain('max-[560px]:hidden');
    expect(coverShortcuts.dex.class).toContain('max-[560px]:hidden');
  });
});
