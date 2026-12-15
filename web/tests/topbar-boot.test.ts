import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import {
  TOPBAR_PATCHER_BTN_HTML,
  ensureTopbarPatcherButtonHtml,
  splitTopbarJourneyHtml,
  splitTopbarNavRowHtml,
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

  test('mobile CSS hides the 3rd .qx-ribbon row and consolidates actions into 2 rows + More menu', () => {
    const baseCss = readFileSync(resolve(import.meta.dir, '../src/styles/01-base-topbar.css'), 'utf8');
    const mobileCss = readFileSync(resolve(import.meta.dir, '../src/styles/08-mobile.css'), 'utf8');
    const enhCss = readFileSync(resolve(import.meta.dir, '../src/styles/11-enhancements.css'), 'utf8');
    const topbarSvelte = readFileSync(resolve(import.meta.dir, '../src/components/Topbar.svelte'), 'utf8');
    const extrasSvelte = readFileSync(resolve(import.meta.dir, '../src/components/TopbarExtras.svelte'), 'utf8');

    expect(baseCss).toContain('.tb-mob-only { display: none; }');
    expect(mobileCss).toContain('--qx-h: 0px;');
    expect(mobileCss).toContain('.qx-ribbon { display: none; }');
    expect(mobileCss).toContain('#theme-btn { display: none; }');
    expect(mobileCss).toContain('.tb-mob-only { display: inline-flex; }');
    expect(enhCss).toContain('.qx-mob-pop');
    expect(topbarSvelte).toContain('id="tb-mob-map-btn"');
    expect(topbarSvelte).toContain('id="tb-mob-team-btn"');
    expect(topbarSvelte).toContain('id="tb-mob-more-btn"');
    expect(extrasSvelte).toContain('class="qx-mob-pop"');
    expect(extrasSvelte).toContain('class="qx-team-pop qx-mob-team-pop"');
  });
});
