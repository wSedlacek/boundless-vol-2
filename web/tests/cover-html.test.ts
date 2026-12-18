import { buildInteractiveCoverHtml } from '../src/lib/cover-shell';
import { readFileSync } from 'node:fs';
import { describe, expect, test } from 'vite-plus/test';
import { COVER_SUB, extractCoverStatsHtml, stripCoverHeader } from '../src/lib/cover-html';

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

  test('interactive cover matches WalkthroughView copy and keeps CTAs + stats', () => {
    const html = buildInteractiveCoverHtml(extractCoverStatsHtml(introHtml));
    expect(html).toContain(COVER_SUB);
    expect(html).toContain('Start walkthrough');
    expect(html).toContain('href="#vol-features"');
    expect(html).toContain('Features');
    expect(html).not.toContain('href="#toc"');
    expect(html).toContain('Browse Pokédex');
    expect(html).toContain('class="cover-stats"');
    expect(html).not.toContain('Volume 1 Unova');
  });
});
