import { describe, expect, test } from 'bun:test';
import {
  TOPBAR_PATCHER_BTN_HTML,
  ensureTopbarPatcherButtonHtml,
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
