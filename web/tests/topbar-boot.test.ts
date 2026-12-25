import { chapterPath } from '../src/lib/chapter-path';
import { chapterCaption, chapterChip, chapterName, chapterNames } from '../src/lib/guide/chapter-names';
import { utilityList } from './tailwind';
import baseRules from '../tailwind/base-topbar.ts';
import mobileRules from '../tailwind/mobile.ts';
import enhRules from '../tailwind/enhancements.ts';
import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

describe('shared guide header', () => {
  test('2-row publication masthead keeps dead-center search, promoted World Map, and centered-search 5-tab mobile bottom nav', () => {
    const baseCss = utilityList(baseRules);
    const mobileCss = utilityList(mobileRules);
    const enhCss = utilityList(enhRules);
    const themeCss = readFileSync(resolve(import.meta.dirname, '../src/styles/theme.css'), 'utf8');
    const topbarSvelte = readFileSync(resolve(import.meta.dirname, '../src/components/Topbar.svelte'), 'utf8');
    const extrasSvelte = readFileSync(resolve(import.meta.dirname, '../src/components/TopbarExtras.svelte'), 'utf8');
    const bottomNavSvelte = readFileSync(
      resolve(import.meta.dirname, '../src/components/MobileBottomNav.svelte'),
      'utf8',
    );

    // Strict symmetric 3-column desktop grid keeps Universal Search dead-center (0 CLS)
    expect(baseCss).toContain('grid-cols-[minmax(0,_1fr)_minmax(280px,_460px)_minmax(0,_1fr)]');
    expect(mobileCss).toContain('.tb-search-wide, .tb-search-txt, .tb-search-short, .tb-search-kbd hidden');
    expect(mobileCss).toContain('#journey-dock hidden!');
    expect(enhCss).toContain('.qx-mob-pop');
    expect(enhCss).toContain('.qx-mob-only-sec');

    // Metric-adjusted font fallbacks and fixed header geometry prevent boot-time CLS
    expect(themeCss).toContain("font-family: 'Fraunces Fallback'");
    expect(themeCss).toContain("font-family: 'Instrument Sans Fallback'");
    expect(themeCss).toContain('height: calc(48px + env(safe-area-inset-top, 0px))');
    expect(themeCss).toContain('height: 40px');
    expect(themeCss).toContain('height: calc(52px + env(safe-area-inset-top, 0px))');

    // Row 1 publication masthead: Boundless VOL.II wordmark, mobile Ch. XX chip, centered Search, persistent tracker (no starter or difficulty picker in header)
    expect(topbarSvelte).toContain('masthead-wordmark');
    expect(topbarSvelte).toContain('Boundless');
    const editionSwitch = readFileSync(
      resolve(import.meta.dirname, '../src/lib/components/layout/EditionSwitch.svelte'),
      'utf8',
    );
    expect(topbarSvelte).toContain('<EditionSwitch');
    expect(extrasSvelte).toContain('<EditionSwitch mobile');
    expect(editionSwitch).toContain("'VOL.II'");
    expect(editionSwitch).toContain("'VOL.III'");
    expect(topbarSvelte).toContain('id="tb-mob-ch-btn"');
    expect(topbarSvelte).not.toContain('id="tb-starter-dot"');
    expect(topbarSvelte).not.toContain('id="tb-diff-pill"');
    expect(topbarSvelte).toContain('id="tb-trk-btn"');
    expect(topbarSvelte).toContain('tb-tracker-persistent');
    expect(topbarSvelte).toContain('id="tb-search-btn"');
    expect(topbarSvelte).toContain('tb-search-kbd-slash');
    expect(topbarSvelte).toContain('id="tb-team-btn"');
    expect(topbarSvelte).toContain('id="tb-menu-btn"');
    expect(extrasSvelte).not.toContain('qx-mob-starter-seg');

    // Row 2 nav: Walkthrough, Pokédex, World Map, Reference (2 groups), Tools (incl. 3DS Patcher), Zone Index right trigger
    expect(extrasSvelte).toContain('id="tb-guide-tab"');
    expect(extrasSvelte).toContain('id="tb-world-map-tab"');
    expect(extrasSvelte).toContain('id="tb-tools-btn"');
    expect(extrasSvelte).toContain('id="tb-zone-index-btn"');
    expect(extrasSvelte).not.toContain('id="tb-patch-btn"');
    expect(extrasSvelte).toContain("id: 'patcher'");
    expect(extrasSvelte).toContain("path: '/patcher'");
    expect(extrasSvelte).toContain('class="qx-mob-pop"');
    expect(extrasSvelte).toContain('class="qx-team-pop qx-mob-team-pop"');
    expect(extrasSvelte).toContain('qx-mob-ref-link');

    // 5-tab mobile bottom nav in exact order: Guide | Dex | Search (dead-center hero pill) | Map | Tools
    expect(bottomNavSvelte).toContain('mob-bnav-5');
    expect(bottomNavSvelte).toContain('mob-bnav-search');
    const guideIdx = bottomNavSvelte.indexOf("go('guide')");
    const dexIdx = bottomNavSvelte.indexOf("go('dex')");
    const searchIdx = bottomNavSvelte.indexOf('onclick={openSearch}');
    const mapIdx = bottomNavSvelte.indexOf('onclick={openMap}');
    const toolsIdx = bottomNavSvelte.indexOf("go('tools')");
    expect(guideIdx).toBeGreaterThan(-1);
    expect(dexIdx).toBeGreaterThan(guideIdx);
    expect(searchIdx).toBeGreaterThan(dexIdx);
    expect(mapIdx).toBeGreaterThan(searchIdx);
    expect(toolsIdx).toBeGreaterThan(mapIdx);
  });

  test('every generated journey stop has a unique canonical destination in both editions', () => {
    const { topbarHtml } = JSON.parse(
      readFileSync(resolve(import.meta.dirname, '../src/generated/meta.json'), 'utf8'),
    ) as { topbarHtml: string };
    const stops = [...topbarHtml.matchAll(/<a class="j-step[^"]*"[^>]*data-sec="([^"]+)"/gu)].map(
      (match) => match[1] ?? '',
    );
    expect(stops).toEqual([
      'view-guide',
      ...Array.from({ length: 9 }, (_, i) => 'ch-' + (i + 1)),
      'boss-shauntal',
      'unova-backtracking',
      'ch-10',
      'ch-11',
      'ch-12',
      'ch-13',
      'boss-red',
    ]);
    for (const edition of ['vol2', 'vol3'] as const) {
      expect(chapterPath(stops[0] ?? '', edition)).toBe('/');
      for (const id of stops.slice(1)) {
        expect(chapterPath(id, edition)).toBe('/guide/' + edition + '/' + id);
      }
    }
  });

  test('chapter and zone index tab labels match chapter numbers instead of journey badge counts', () => {
    const topbarSvelte = readFileSync(resolve(import.meta.dirname, '../src/components/Topbar.svelte'), 'utf8');
    for (const id of Object.keys(chapterNames)) {
      const number = id.match(/(?:ch|a3)-(\d+)$/u)?.[1];
      if (!number) {
        continue;
      }
      const act = id.startsWith('v3-ch-') ? 'I' : id.startsWith('v3-a3-') || Number(number) >= 11 ? 'III' : 'II';
      const label = number.padStart(2, '0');
      const postgame = id === 'ch-10' || id === 'v3-ch-9' || id === 'ch-13';
      expect(chapterChip(id, true)).toBe(postgame ? 'Post Game' : act + '-' + label);
      expect(chapterChip(id, false)).toBe('Ch. ' + label);
      expect(chapterCaption(id, true, 'Cap Lv 30')).toBe(
        (postgame ? 'Post Game' : 'Act ' + act) + ' · Ch. ' + label + ' · ' + chapterName(id, true) + ' (Cap 30)',
      );
    }
    expect(chapterCaption('boss-red', true, 'Lv 95')).toBe('Post Game · Mt. Silver & Red (Lv 95)');
    expect(chapterCaption('boss-shauntal', true, 'Cap 67')).toBe('Post Game · Victory Road & the League (Cap 67)');
    expect(chapterCaption('ch-5', false, 'Cap 35')).toBe('Ch. 05 · Driftveil & Clay (Cap 35)');
    expect(topbarSvelte).toContain('label: formatChapterChip(id)');
    expect(topbarSvelte).toContain('<span>Top of {selectedChapterMeta.label}</span>');
  });
});
