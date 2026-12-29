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
    expect(mobileCss).not.toContain('#journey-dock');
    expect(enhCss).toContain('.qx-mob-pop');
    expect(enhCss).toContain('.qx-mob-only-sec');

    // Metric-adjusted font fallbacks and fixed header geometry prevent boot-time CLS
    expect(themeCss).toContain("font-family: 'Fraunces Fallback'");
    expect(themeCss).toContain("font-family: 'Instrument Sans Fallback'");
    expect(themeCss).toContain('height: calc(48px + env(safe-area-inset-top, 0px))');
    expect(themeCss).toContain('height: 40px');
    expect(themeCss).toContain('height: calc(52px + env(safe-area-inset-top, 0px))');

    // Row 1 publication masthead: Unwritten wordmark, mobile Ch. XX chip, centered Search, persistent tracker (no starter or difficulty picker in header)
    expect(topbarSvelte).toContain('masthead-wordmark');
    expect(topbarSvelte).toContain('Unwritten');
    expect(topbarSvelte).not.toContain('<EditionSwitch');
    expect(extrasSvelte).not.toContain('<EditionSwitch');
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
    expect(chapterPath(stops[0] ?? '', 'unwritten')).toBe('/');
    for (const id of stops.slice(1)) {
      expect(chapterPath(id, 'unwritten')).toBe('/guide/unwritten/' + id);
    }
  });

  test('chapter and zone index tab labels match chapter numbers with unique post-game chips', () => {
    const topbarSvelte = readFileSync(resolve(import.meta.dirname, '../src/components/Topbar.svelte'), 'utf8');
    const postgameChipMap: Record<string, string> = {
      'boss-shauntal': 'Unova E4',
      'unova-backtracking': 'Unova Paths',
      'ch-10': 'Unova II',
      'v3-ch-9': 'Unova I',
      'ch-13': 'Indigo',
      'boss-red': 'Mt. Silver',
      'v3-kanto-1': 'K-01',
      'v3-kanto-4': 'K-04',
      'v3-sinnoh-1': 'S-01',
      'v3-sinnoh-10': 'S-10',
    };
    const seenChips = new Set<string>();
    for (const id of Object.keys(chapterNames)) {
      const chip = chapterChip(id, true);
      if (id !== 'ch-11' && id !== 'ch-12') {
        expect(seenChips.has(chip)).toBe(false);
        seenChips.add(chip);
      }
      if (postgameChipMap[id]) {
        expect(chip).toBe(postgameChipMap[id]);
      }
      const number = id.match(/(?:ch|a3)-(\d+)$/u)?.[1];
      if (!number) {
        continue;
      }
      const act = id.startsWith('v3-ch-') ? 'I' : id.startsWith('v3-a3-') || Number(number) >= 11 ? 'III' : 'II';
      const label = number.padStart(2, '0');
      const postgame = id === 'ch-10' || id === 'v3-ch-9' || id === 'ch-13';
      expect(chip).toBe(postgame ? (postgameChipMap[id] ?? '') : act + '-' + label);
      expect(chapterChip(id, false)).toBe('Ch. ' + label);
      expect(chapterCaption(id, true, 'Cap Lv 30')).toBe(
        (postgame ? 'Post Game' : 'Act ' + act) + ' · Ch. ' + label + ' · ' + chapterName(id, true) + ' (Cap 30)',
      );
    }
    expect(chapterCaption('v3-kanto-1', true, 'Cap 67')).toBe('Kanto · Ch. 01 · Pallet, Pewter & Cerulean (Cap 67)');
    expect(chapterCaption('v3-sinnoh-9', true, 'Cap 50–62')).toBe(
      'Sinnoh · Ch. 09 · Volkner & Sinnoh Pokémon League (Cap 50–62)',
    );
    expect(chapterCaption('boss-red', true, 'Lv 95')).toBe('Post Game · Mt. Silver & Red (Lv 95)');
    expect(chapterCaption('boss-shauntal', true, 'Cap 67')).toBe('Post Game · Victory Road & the League (Cap 67)');
    expect(chapterCaption('ch-5', false, 'Cap 35')).toBe('Ch. 05 · Driftveil & Clay (Cap 35)');
    expect(topbarSvelte).toContain('label: formatChapterChip(id)');
    expect(topbarSvelte).toContain('<span>Top of {selectedChapterMeta.label}</span>');
  });
});
