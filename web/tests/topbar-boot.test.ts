import { utilityList } from './tailwind';
import baseRules from '../tailwind/base-topbar.ts';
import mobileRules from '../tailwind/mobile.ts';
import enhRules from '../tailwind/enhancements.ts';
import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import {
  TOPBAR_PATCHER_BTN_HTML,
  enrichRefMenuHtml,
  ensureTopbarPatcherButtonHtml,
  extractTopbarParts,
  normalizeDiffDropdownHtml,
  normalizeTopbarBrandHtml,
  splitTopbarJourneyHtml,
  splitTopbarNavRowHtml,
  splitTopbarRow1Sections,
  stripTopbarPatcherButtonHtml,
} from '../src/lib/topbar-patcher-btn';

const LEGACY_TOPBAR = `<nav class="topbar" id="guide-topbar">
  <div class="topbar-row1">
    <div class="topbar-tools">
      <div class="tb-dd" id="tb-diff-wrap"></div>
      <button type="button" class="tb-link tb-prof-btn" id="tb-prof-btn" onclick="toggleProfileView()"></button>
      <button type="button" class="tracker-btn" id="tracker-btn">✓ 0%</button>
      <button type="button" class="theme-btn" id="theme-btn">Auto</button>
    </div>
  </div>
</nav>`;

describe('stripTopbarPatcherButtonHtml', () => {
  test('removes any legacy #tb-patch-btn from the sticky primary topbar', () => {
    const withBtn = ensureTopbarPatcherButtonHtml(LEGACY_TOPBAR);

    expect(withBtn).toContain('id="tb-patch-btn"');

    const stripped = stripTopbarPatcherButtonHtml(withBtn);

    expect(stripped).not.toContain('id="tb-patch-btn"');
    expect(stripped).toContain('id="tb-prof-btn"');
  });

  test('is a no-op when #tb-patch-btn is not present', () => {
    expect(stripTopbarPatcherButtonHtml(LEGACY_TOPBAR)).toBe(LEGACY_TOPBAR);
    expect(stripTopbarPatcherButtonHtml('')).toBe('');
  });
});

describe('ensureTopbarPatcherButtonHtml', () => {
  test('injects #tb-patch-btn immediately before #tb-prof-btn when missing', () => {
    const out = ensureTopbarPatcherButtonHtml(LEGACY_TOPBAR);
    const patchIdx = out.indexOf('id="tb-patch-btn"');
    const profIdx = out.indexOf('id="tb-prof-btn"');

    expect(patchIdx).toBeGreaterThan(-1);
    expect(profIdx).toBeGreaterThan(patchIdx);
    expect(out).toContain('onclick="togglePatcherView()"');
    expect(out).toContain('<span class="tb-ref-long">3DS Patcher</span><span class="tb-ref-short">CIA</span>');
  });

  test('is idempotent when #tb-patch-btn is already present', () => {
    const once = ensureTopbarPatcherButtonHtml(LEGACY_TOPBAR);
    const twice = ensureTopbarPatcherButtonHtml(once);

    expect(twice).toBe(once);
    expect(twice.match(/id="tb-patch-btn"/g)?.length).toBe(1);
  });

  test('handles empty input and fallback when #tb-prof-btn is absent', () => {
    expect(ensureTopbarPatcherButtonHtml('')).toBe('');

    const noProf = '<div class="topbar-tools"><button id="theme-btn">Auto</button></div>';
    const out = ensureTopbarPatcherButtonHtml(noProf);

    expect(out).toContain(TOPBAR_PATCHER_BTN_HTML);
    expect(out.endsWith('</div>')).toBe(true);
  });
});

describe('splitTopbarJourneyHtml', () => {
  const TOPBAR_WITH_JOURNEY = `<nav class="topbar" id="guide-topbar">
  <div class="topbar-row1">
    <div class="topbar-tools">
      <button type="button" class="theme-btn" id="theme-btn">Auto</button>
    </div>
  </div>
  <div class="sc-shell sc-shell-flush journey-sc" id="journey-sc">
    <div class="journey-bar" id="journey-bar">
      <div class="journey-inner" id="journey-inner">
        <div class="journey-track"><div class="journey-fill" id="journey-fill"></div></div>
        <a class="j-step" href="#ch-1"><span class="j-dot"></span><span class="j-lbl">Start</span></a>
      </div>
    </div>
  </div>
</nav>`;

  test('extracts #journey-sc out of <nav class="topbar"> while preserving Row 1 intact', () => {
    const { navHtml, journeyHtml } = splitTopbarJourneyHtml(TOPBAR_WITH_JOURNEY);

    expect(navHtml).toContain('id="guide-topbar"');
    expect(navHtml).toContain('class="topbar-row1"');
    expect(navHtml).not.toContain('id="journey-sc"');
    expect(navHtml).not.toContain('id="journey-bar"');
    expect(navHtml.trim().endsWith('</nav>')).toBe(true);

    expect(journeyHtml.startsWith('<div class="sc-shell sc-shell-flush journey-sc" id="journey-sc">')).toBe(true);
    expect(journeyHtml).toContain('id="journey-bar"');
    expect(journeyHtml).toContain('id="journey-fill"');
    expect(journeyHtml.endsWith('</div>')).toBe(true);
  });

  test('returns original HTML and empty journeyHtml when #journey-sc is absent', () => {
    expect(splitTopbarJourneyHtml(LEGACY_TOPBAR)).toEqual({
      navHtml: LEGACY_TOPBAR,
      journeyHtml: '',
    });
    expect(splitTopbarJourneyHtml('')).toEqual({
      navHtml: '',
      journeyHtml: '',
    });
  });
});

describe('splitTopbarNavRowHtml & 2-row mobile header layout', () => {
  test('unwraps <nav class="topbar"><div class="topbar-row1">...</div></nav> cleanly', () => {
    const { wrapped, row1InnerHtml } = splitTopbarNavRowHtml(LEGACY_TOPBAR);

    expect(wrapped).toBe(true);
    expect(row1InnerHtml).toContain('class="topbar-tools"');
    expect(row1InnerHtml).not.toContain('id="guide-topbar"');
    expect(row1InnerHtml).not.toContain('class="topbar-row1"');
  });

  test('falls back safely when topbar wrapper markup is absent or empty', () => {
    expect(splitTopbarNavRowHtml('')).toEqual({ wrapped: false, row1InnerHtml: '' });

    const raw = '<div class="custom">hi</div>';

    expect(splitTopbarNavRowHtml(raw)).toEqual({ wrapped: false, row1InnerHtml: raw });
  });

  test('splitTopbarRow1Sections splits .topbar-left and .topbar-tools for middle search placement', () => {
    const inner =
      '<div class="topbar-left"><a class="topbar-brand">BB2 Vol. II</a></div>\n    <div class="topbar-tools"><button id="theme-btn">Auto</button></div>';

    const res = splitTopbarRow1Sections(inner);

    expect(res.hasSections).toBe(true);
    expect(res.leftHtml).toContain('class="topbar-left"');
    expect(res.leftHtml).not.toContain('class="topbar-tools"');
    expect(res.toolsHtml.startsWith('<div class="topbar-tools">')).toBe(true);
    expect(splitTopbarRow1Sections('')).toEqual({ hasSections: false, leftHtml: '', toolsHtml: '' });
    expect(splitTopbarRow1Sections('<div class="topbar-tools"></div>')).toEqual({
      hasSections: false,
      leftHtml: '',
      toolsHtml: '<div class="topbar-tools"></div>',
    });
  });

  test('extractTopbarParts splits controls cleanly and enriches Reference with Tutors & Facilities', () => {
    const sample = `<nav class="topbar" id="guide-topbar"><div class="topbar-row1"><div class="topbar-left"><a class="topbar-brand">BB2 Vol. II</a></div><div class="topbar-tools"><div class="tb-dd" id="tb-ref-wrap"><div class="tb-pop" id="tb-ref-pop"><a class="tb-ref-item" href="#app-natures">25-Nature Matrix</a></div></div><button id="tb-dex-link">Pokédex</button><div class="tb-dd" id="tb-st-wrap"></div><div class="tb-dd" id="tb-diff-wrap"></div><button id="tb-prof-btn"></button><button id="tracker-btn">✓ 0%</button></div></div><div id="journey-sc"><div id="journey-bar"></div></div></nav>`;
    const parts = extractTopbarParts(sample);

    expect(parts.ready).toBe(true);
    expect(parts.leftHtml).toContain('topbar-brand');
    expect(parts.refHtml).toContain('href="#app-tutors"');
    expect(parts.refHtml).toContain('href="#app-facilities"');
    expect(parts.dexHtml).toContain('id="tb-dex-link"');
    expect(parts.starterHtml).toContain('id="tb-st-wrap"');
    expect(parts.diffHtml).toContain('id="tb-diff-wrap"');
    expect(parts.profHtml).toContain('id="tb-prof-btn"');
    expect(parts.trackerHtml).toContain('id="tracker-btn"');
    expect(parts.journeyHtml).toContain('id="journey-sc"');
    expect(enrichRefMenuHtml(parts.refHtml)).toBe(parts.refHtml);
  });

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
    expect(mobileCss).toContain('.tb-desk-only hidden');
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
    expect(topbarSvelte).toContain('VOL.II');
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

  test('normalizes topbar brand link to top of guide (#view-guide) and shortens uniform difficulty subtitles', () => {
    const legacyBrand =
      '<a href="#toc" class="topbar-brand" title="Back to Table of Contents &amp; Region Map">BB2 Vol. II</a>';

    const normBrand = normalizeTopbarBrandHtml(legacyBrand);

    expect(normBrand).toContain('href="#view-guide"');
    expect(normBrand).not.toContain('href="#toc"');
    expect(normBrand).toContain('title="Back to Top of Strategy Guide"');
    expect(normBrand).toContain('data-no-press');
    // Idempotent  -  don't stack the attribute on a second pass.
    expect(normalizeTopbarBrandHtml(normBrand).match(/data-no-press/g)?.length).toBe(1);

    const legacyDiff = `<div id="tb-diff-pop">
      <button data-diff-opt="easy"><span class="tb-opt-main"><b>Easy Mode</b><small>Caps OFF · Switch · Items ON · Light IV/EV · −Lv</small></span></button>
      <button data-diff-opt="normal"><span class="tb-opt-main"><b>Normal Mode</b><small>Caps ON · Set · No Items · Scaling IV/EV</small></span></button>
      <button data-diff-opt="challenge"><span class="tb-opt-main"><b>Challenge Mode</b><small>Caps ON · Set · No Items · +Lv · Comp IV/EV</small></span></button>
    </div>`;

    const normDiff = normalizeDiffDropdownHtml(legacyDiff);
    const smalls = [...normDiff.matchAll(/<small>([^<]+)<\/small>/g)].map((m) => m[1] ?? '');

    expect(smalls).toEqual([
      'Caps OFF · Switch · Items ON · −Lv',
      'Caps ON · Set · No Items · Standard',
      'Caps ON · Set · No Items · +Lv · Comp',
    ]);

    for (const s of smalls) {
      expect(s.length).toBeLessThanOrEqual(38);
      expect(s).not.toContain('...');
      expect(s).not.toContain('…');
    }
  });

  test('moves Controls, Type Chart, and Trainer School into Appendices grid in Reference menu', () => {
    const legacyRef = `<div class="tb-dd" id="tb-ref-wrap"><div class="tb-pop" id="tb-ref-pop">
      <div class="tb-ref-hdr-row"><div class="tb-ref-hdr">Walkthrough Sections</div></div>
      <div class="tb-ref-grid">
        <a class="tb-ref-item" href="#difficulty-select">Difficulty Modes</a>
        <a class="tb-ref-item" href="#controls-options">Controls &amp; Options</a>
        <a class="tb-ref-item" href="#toc">Map &amp; TOC</a>
        <a class="tb-ref-item" href="#trainers-school">Trainer’s School</a>
        <a class="tb-ref-item" href="#type-chart-sec">18×18 Type Chart</a>
      </div>
      <div class="tb-ref-hdr-row tb-ref-hdr-sep"><div class="tb-ref-hdr">Appendices</div></div>
      <div class="tb-ref-grid">
        <a class="tb-ref-item" href="#app-tms">TM01–TM199</a>
        <a class="tb-ref-item" href="#app-natures">25-Nature Matrix</a>
      </div>
    </div></div>`;

    const enriched = enrichRefMenuHtml(legacyRef);
    const sepIdx = enriched.indexOf('tb-ref-hdr-sep');
    const walkthroughPart = enriched.slice(0, sepIdx);
    const appendixPart = enriched.slice(sepIdx);

    expect(walkthroughPart).toContain('href="#difficulty-select"');
    // "Map & TOC" became "Map", which opens the World Map modal
    expect(walkthroughPart).not.toContain('href="#toc"');
    expect(walkthroughPart).toContain('data-ref="world-map"');
    expect(walkthroughPart).toContain('openWorldMapModal');

    // Reference items are each their own page  -  no "Open Page →" hub link
    const withHub = enrichRefMenuHtml(
      legacyRef.replace('</div>', '<a class="tb-ref-open-all" href="#vol-ref">Open Page →</a></div>'),
    );

    expect(withHub).not.toContain('tb-ref-open-all');
    expect(walkthroughPart).not.toContain('href="#controls-options"');
    expect(walkthroughPart).not.toContain('href="#type-chart-sec"');
    expect(walkthroughPart).not.toContain('href="#trainers-school"');

    expect(appendixPart).toContain('href="#controls-options"');
    expect(appendixPart).toContain('href="#type-chart-sec"');
    expect(appendixPart).toContain('href="#trainers-school"');
    expect(appendixPart).toContain('href="#app-tutors"');
    expect(appendixPart).toContain('href="#app-facilities"');
    expect(appendixPart).not.toContain('href="#app-v110-notes"');
  });

  test('chapter and zone index tab labels match chapter numbers instead of journey badge counts', () => {
    const topbarSvelte = readFileSync(resolve(import.meta.dirname, '../src/components/Topbar.svelte'), 'utf8');
    expect(topbarSvelte).toContain('function formatChapterTabLabel(id: string, fallback: string): string');
    expect(topbarSvelte).toContain('label: formatChapterTabLabel(id, step.label)');
    expect(topbarSvelte).toContain('<span>Top of {selectedChapterMeta.label}</span>');
  });
});
