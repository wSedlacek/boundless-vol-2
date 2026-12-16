import { replaceUiEmojis } from './assets';
import { TRK } from './state.svelte';
import {
  extractTopbarParts,
  normalizeDiffDropdownHtml,
  normalizeTopbarBrandHtml,
  splitTopbarJourneyHtml,
  splitTopbarNavRowHtml,
  splitTopbarRow1Sections,
  stripTopbarPatcherButtonHtml,
  type TopbarParts,
} from './topbar-patcher-btn';

const SVG_AUTO =
  '<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="8" cy="8" r="5.5"/><path d="M8 2.5v11A5.5 5.5 0 0 1 8 2.5Z" fill="currentColor"/></svg>';
const SVG_DARK =
  '<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M13 9.5A5.5 5.5 0 0 1 6.5 3a5.5 5.5 0 1 0 6.5 6.5Z"/></svg>';
const SVG_LIGHT =
  '<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="8" cy="8" r="3"/><path d="M8 1.5v1.5M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M12.6 3.4l-1.1 1.1M4.5 11.5l-1.1 1.1"/></svg>';

const DIFF_LABELS: Record<string, string> = {
  easy: 'Easy',
  normal: 'Normal',
  challenge: 'Challenge',
};

const STARTER_LABELS: Record<string, string> = {
  snivy: 'Snivy',
  tepig: 'Tepig',
  oshawott: 'Oshawott',
};

export function getSavedTrkPct(): string {
  try {
    const v = localStorage.getItem('bb2_trk_pct_v1');
    if (v && /^\d+(?:\.\d+)?$/.test(v)) return v;
  } catch {}
  return '0';
}

export function saveTrkPct(pct: number): void {
  try {
    localStorage.setItem('bb2_trk_pct_v1', String(pct));
  } catch {}
}

/**
 * Synchronously patch static topbar HTML before first Svelte render so saved
 * difficulty, starter, theme, tracker %, and cleared Journey bosses paint on Frame 0
 * with 0.00px header layout shift.
 */
export function prepareBootTopbarHtml(rawHtml: string): string {
  const cleanHtml = replaceUiEmojis(
    normalizeDiffDropdownHtml(
      normalizeTopbarBrandHtml(stripTopbarPatcherButtonHtml(rawHtml)),
    ),
  );
  if (!cleanHtml || typeof document === 'undefined') return cleanHtml;
  const tpl = document.createElement('template');
  tpl.innerHTML = cleanHtml;
  const root = tpl.content;

  const dRaw = document.documentElement.dataset.diff;
  const d = dRaw === 'easy' || dRaw === 'challenge' ? dRaw : 'normal';
  const diffLbl = root.querySelector('#tb-diff-lbl');
  if (diffLbl) diffLbl.textContent = DIFF_LABELS[d];
  root.querySelectorAll('.tb-opt-diff[data-diff-opt]').forEach((btn) => {
    const on = (btn as HTMLElement).dataset.diffOpt === d;
    btn.classList.toggle('active', on);
    btn.setAttribute('aria-checked', on ? 'true' : 'false');
  });

  const stRaw = document.documentElement.dataset.starter || 'none';
  const stLbl = root.querySelector('#tb-st-lbl');
  const stRst = root.querySelector('#tb-st-reset') as HTMLElement | null;
  if (stLbl && STARTER_LABELS[stRaw]) {
    stLbl.textContent = STARTER_LABELS[stRaw];
  }
  if (stRst) stRst.style.display = STARTER_LABELS[stRaw] ? 'block' : 'none';
  root.querySelectorAll('.tb-opt-st[data-st-opt]').forEach((btn) => {
    const on = (btn as HTMLElement).dataset.stOpt === stRaw;
    btn.classList.toggle('active', on);
    btn.setAttribute('aria-checked', on ? 'true' : 'false');
  });

  const mode = document.documentElement.dataset.themeMode || 'system';
  const isDark = document.documentElement.dataset.theme === 'dark';
  const themeBtn = root.querySelector('#theme-btn');
  if (themeBtn) {
    themeBtn.innerHTML =
      mode === 'dark'
        ? SVG_DARK + '<span>Dark</span>'
        : mode === 'light'
          ? SVG_LIGHT + '<span>Light</span>'
          : SVG_AUTO + '<span>Auto</span>';
    themeBtn.setAttribute('aria-pressed', isDark ? 'true' : 'false');
  }

  const trkBtn = root.querySelector('#tracker-btn');
  if (trkBtn) {
    const pct = getSavedTrkPct();
    trkBtn.innerHTML =
      `<svg class="ui-ic ui-ic-emerald" aria-hidden="true"><use href="#ic-check"/></svg><span>${pct}%</span>`;
  }

  root.querySelectorAll('.j-step[data-boss]').forEach((el) => {
    const slug = (el as HTMLElement).dataset.boss;
    if (slug && TRK['boss:' + slug]) el.classList.add('cleared');
  });

  const bootHash = typeof location !== 'undefined' ? (location.hash || '').slice(1) : '';
  const jSteps = Array.from(root.querySelectorAll<HTMLElement>('#journey-bar .j-step'));
  if (jSteps.length > 1) {
    let curIdx = 0;
    if (bootHash) {
      for (let i = 0; i < jSteps.length; i++) {
        const ds = jSteps[i].dataset;
        if (ds.sec === bootHash || (ds.boss && 'boss-' + ds.boss === bootHash)) {
          curIdx = i;
          break;
        }
      }
    }
    for (let i = 0; i < jSteps.length; i++) {
      jSteps[i].classList.toggle('current', i === curIdx);
      jSteps[i].classList.toggle('passed', i < curIdx);
    }
    const jFill = root.querySelector('#journey-fill') as HTMLElement | null;
    if (jFill) {
      const ratio = curIdx / (jSteps.length - 1);
      jFill.style.transform = `scaleX(${ratio.toFixed(4)})`;
    }
  }

  return tpl.innerHTML;
}

/**
 * Prepares the boot topbar HTML and splits the Walkthrough Journey Track
 * (`#journey-sc`) out of `<nav class="topbar">` so `.qx-ribbon` can render
 * between Row 1 and the track without shifting vertically across tab switches.
 */
export function splitBootTopbarHtml(rawHtml: string): {
  navHtml: string;
  navWrapped: boolean;
  row1InnerHtml: string;
  hasSections: boolean;
  leftHtml: string;
  toolsHtml: string;
  journeyHtml: string;
} {
  const { navHtml, journeyHtml } = splitTopbarJourneyHtml(prepareBootTopbarHtml(rawHtml));
  const { wrapped, row1InnerHtml } = splitTopbarNavRowHtml(navHtml);
  const { hasSections, leftHtml, toolsHtml } = splitTopbarRow1Sections(row1InnerHtml);
  return { navHtml, navWrapped: wrapped, row1InnerHtml, hasSections, leftHtml, toolsHtml, journeyHtml };
}

export function extractBootTopbarParts(rawHtml: string): TopbarParts {
  return extractTopbarParts(prepareBootTopbarHtml(rawHtml));
}

/**
 * Synchronously patch static intro HTML before first Svelte render so the saved
 * Difficulty Mode card is already active on Frame 0 (zero selection flash or mobile shift).
 */
export function prepareBootIntroHtml(rawHtml: string): string {
  const cleanHtml = replaceUiEmojis(stripTopbarPatcherButtonHtml(rawHtml));
  if (!cleanHtml || typeof document === 'undefined') return cleanHtml;
  const tpl = document.createElement('template');
  tpl.innerHTML = cleanHtml;
  const root = tpl.content;

  const dRaw = document.documentElement.dataset.diff;
  const d = dRaw === 'easy' || dRaw === 'challenge' ? dRaw : 'normal';
  const isMob = !!(window.matchMedia && window.matchMedia('(max-width: 720px)').matches);
  const cards = Array.from(root.querySelectorAll<HTMLElement>('.diff-card[data-diff-card]'));
  cards.forEach((card) => {
    const on = card.dataset.diffCard === d;
    card.classList.toggle('active', on);
    card.setAttribute('aria-checked', on ? 'true' : 'false');
    const cta = card.querySelector('.dc-cta') as HTMLElement | null;
    if (cta) {
      cta.innerHTML = on
        ? `<svg class="ui-ic ui-ic-emerald" aria-hidden="true"><use href="#ic-check"/></svg><span>${isMob ? 'Active' : 'Active Difficulty'}</span>`
        : isMob
          ? 'Select'
          : cta.dataset.ctaIdle || 'Select';
    }
  });

  const mobDet = root.querySelector('#diff-mob-detail') as HTMLElement | null;
  if (mobDet && cards.length > 0) {
    mobDet.dataset.diffCard = d;
    mobDet.innerHTML = cards
      .map((card) => {
        const mode = card.dataset.diffCard || 'normal';
        const on = mode === d;
        const inner = ['.dc-pitch', '.dc-specs', '.dc-who']
          .map((sel) => card.querySelector(sel)?.outerHTML || '')
          .join('');
        return `<div class="diff-mob-pane${on ? ' active' : ''}" data-diff-pane="${mode}" aria-hidden="${on ? 'false' : 'true'}">${inner}</div>`;
      })
      .join('');
  }

  return tpl.innerHTML;
}
