import { ITEM_ICONS, replaceUiEmojis } from './assets';
import { extractCoverStatsHtml, stripCoverHeader } from './cover-html';
import { TRK } from './state.svelte';
import {
  extractTopbarParts,
  normalizeDiffDropdownHtml,
  normalizeTopbarBrandHtml,
  splitTopbarJourneyHtml,
  splitTopbarNavRowHtml,
  splitTopbarRow1Sections,
  stripTopbarPatcherButtonHtml,
} from './topbar-patcher-btn';
import type { TopbarParts } from './topbar-patcher-btn';

export { COVER_BADGE, COVER_SUB, COVER_TITLE_HTML, extractCoverStatsHtml, stripCoverHeader } from './cover-html';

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

    if (v && /^\d+(?:\.\d+)?$/.test(v)) {
      return v;
    }
  } catch {
    /* ignore storage error */
  }

  return '0';
}

export function saveTrkPct(pct: number): void {
  try {
    localStorage.setItem('bb2_trk_pct_v1', String(pct));
  } catch {
    /* ignore storage error */
  }
}

/**
 * Synchronously patch static topbar HTML before first Svelte render so saved
 * difficulty, starter, theme, tracker %, and cleared Journey bosses paint on Frame 0
 * with 0.00px header layout shift.
 */
export function prepareBootTopbarHtml(rawHtml: string): string {
  const cleanHtml = replaceUiEmojis(
    normalizeDiffDropdownHtml(normalizeTopbarBrandHtml(stripTopbarPatcherButtonHtml(rawHtml))),
  );

  if (!cleanHtml || typeof document === 'undefined') {
    return cleanHtml;
  }

  const tpl = document.createElement('template');
  tpl.innerHTML = cleanHtml;
  const root = tpl.content;

  const dRaw = document.documentElement.dataset['diff'];
  const d = dRaw === 'easy' || dRaw === 'challenge' ? dRaw : 'normal';
  const diffLbl = root.querySelector('#tb-diff-lbl');

  if (diffLbl) {
    diffLbl.textContent = DIFF_LABELS[d] ?? d;
  }

  root.querySelectorAll('.tb-opt-diff[data-diff-opt]').forEach((btn) => {
    const on = (btn as HTMLElement).dataset['diffOpt'] === d;
    btn.classList.toggle('active', on);
    btn.setAttribute('aria-checked', on ? 'true' : 'false');
  });

  const stRaw = document.documentElement.dataset['starter'] || 'none';
  const stLbl = root.querySelector('#tb-st-lbl');
  const stRst = root.querySelector<HTMLElement>('#tb-st-reset');

  if (stLbl && STARTER_LABELS[stRaw]) {
    stLbl.textContent = STARTER_LABELS[stRaw];
  }

  if (stRst) {
    stRst.style.display = STARTER_LABELS[stRaw] ? 'block' : 'none';
  }

  root.querySelectorAll('.tb-opt-st[data-st-opt]').forEach((btn) => {
    const on = (btn as HTMLElement).dataset['stOpt'] === stRaw;
    btn.classList.toggle('active', on);
    btn.setAttribute('aria-checked', on ? 'true' : 'false');
  });

  const mode = document.documentElement.dataset['themeMode'] || 'system';
  const isDark = document.documentElement.dataset['theme'] === 'dark';
  const themeBtn = root.querySelector('#theme-btn');

  const themeHtml: Readonly<Record<string, string>> = {
    dark: `${SVG_DARK}<span>Dark</span>`,
    light: `${SVG_LIGHT}<span>Light</span>`,
    system: `${SVG_AUTO}<span>Auto</span>`,
  };

  if (themeBtn) {
    themeBtn.innerHTML = themeHtml[mode] ?? `${SVG_AUTO}<span>Auto</span>`;
    themeBtn.setAttribute('aria-pressed', isDark ? 'true' : 'false');
  }

  const trkBtn = root.querySelector('#tracker-btn');

  if (trkBtn) {
    const pct = getSavedTrkPct();
    trkBtn.innerHTML = `<svg class="ui-ic" aria-hidden="true"><use href="#ic-check"/></svg><span>${pct}%</span>`;
  }

  root.querySelectorAll('.j-step[data-boss]').forEach((el) => {
    const slug = (el as HTMLElement).dataset['boss'];

    if (slug && TRK[`boss:${slug}`]) {
      el.classList.add('cleared');
    }
  });

  const bootHash = document.documentElement.dataset['bootSection'] || location.hash.slice(1);
  const jSteps = [...root.querySelectorAll<HTMLElement>('#journey-bar .j-step')];

  if (jSteps.length > 1) {
    let curIdx = 0;

    if (bootHash) {
      for (const [i, step] of jSteps.entries()) {
        const ds = step.dataset;

        if (ds['sec'] === bootHash) {
          curIdx = i;
          break;
        }
      }
    }

    for (const [i, step] of jSteps.entries()) {
      step.classList.toggle('current', i === curIdx);
      step.classList.toggle('passed', i < curIdx);
    }

    const jFill = root.querySelector<HTMLElement>('#journey-fill');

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
export function prepareBootIntroHtml(rawHtml: string) {
  const cleanHtml = replaceUiEmojis(stripTopbarPatcherButtonHtml(rawHtml));
  // Always strip the generated cover (even without a DOM) so SSR / module init never
  // double-paints the long snapshot subtitle under the interactive cover.
  const figures = extractCoverStatsHtml(cleanHtml);
  const bodyHtml = stripCoverHeader(cleanHtml).replaceAll('src="ui/', 'src="/ui/');
  if (!cleanHtml || typeof document === 'undefined') {
    return { figures, bootIntroHtml: bodyHtml };
  }

  const tpl = document.createElement('template');
  tpl.innerHTML = bodyHtml;
  const root = tpl.content;

  const dRaw = document.documentElement.dataset['diff'];
  const d = dRaw === 'easy' || dRaw === 'challenge' ? dRaw : 'normal';
  const isMob = Boolean(window.matchMedia && window.matchMedia('(max-width: 720px)').matches);
  const cards = [...root.querySelectorAll<HTMLElement>('.diff-card[data-diff-card]')];
  cards.forEach((card) => {
    const on = card.dataset['diffCard'] === d;
    card.classList.toggle('active', on);
    card.setAttribute('aria-checked', on ? 'true' : 'false');
    const cta = card.querySelector<HTMLElement>('.dc-cta');

    if (!cta) {
      return;
    }

    let lbl = cta.querySelector<HTMLElement>('.dc-cta-lbl');

    if (!lbl) {
      const idle = cta.dataset['ctaIdle'] || cta.textContent?.trim() || 'Select';

      if (!cta.dataset['ctaIdle']) {
        cta.dataset['ctaIdle'] = idle;
      }

      cta.innerHTML =
        '<svg class="ui-ic dc-cta-check" aria-hidden="true"><use href="#ic-check"/></svg><span class="dc-cta-lbl"></span>';
      lbl = cta.querySelector('.dc-cta-lbl');
    } else {
      cta.querySelector('.dc-cta-check, .ui-ic')?.classList.add('dc-cta-check');
    }

    if (lbl) {
      lbl.textContent = on
        ? isMob
          ? 'Active'
          : 'Active Difficulty'
        : isMob
          ? 'Select'
          : cta.dataset['ctaIdle'] || 'Select';
    }
  });

  const mobDet = root.querySelector<HTMLElement>('#diff-mob-detail');

  if (mobDet && cards.length > 0) {
    mobDet.dataset['diffCard'] = d;
    mobDet.innerHTML = cards
      .map((card) => {
        const mode = card.dataset['diffCard'] || 'normal';
        const on = mode === d;

        const inner = ['.dc-pitch', '.dc-specs', '.dc-who']
          .map((sel) => card.querySelector(sel)?.outerHTML || '')
          .join('');

        return `<div class="diff-mob-pane${on ? ' active' : ''}" data-diff-pane="${mode}" aria-hidden="${on ? 'false' : 'true'}">${inner}</div>`;
      })
      .join('');
  }

  // Defensive: drop any cover that survived string strip (attribute order variants).
  root.querySelector('.cover')?.remove();

  return { figures, bootIntroHtml: tpl.innerHTML };
}

// Reuse the requested chunk while the virtual blocks above its anchor are measured.
// Keep preview nodes out of live tracking, keyboard and anchor queries.
export function previewChapterCards(shell: string): void {
  const preview = document.querySelector('#chapter-loading .chapter');
  if (!preview || !document.documentElement.dataset['bootHash']) {
    return;
  }
  const start = shell.indexOf('<div class="ch-bento">');
  if (start < 0) {
    return;
  }
  const template = document.createElement('template');
  const end = shell.indexOf('<div class="atlas-box"', start);
  template.innerHTML = replaceUiEmojis(shell.slice(start, end < 0 ? undefined : end));
  const cards = template.content.firstElementChild;
  if (!cards) {
    return;
  }
  for (const input of cards.querySelectorAll<HTMLInputElement>('input[data-trk]')) {
    input.checked = Boolean(TRK[input.dataset['trk'] ?? '']);
    input.removeAttribute('data-trk');
  }
  for (const node of cards.querySelectorAll('[id]')) {
    node.removeAttribute('id');
  }
  for (const img of cards.querySelectorAll<HTMLImageElement>('img[data-item]')) {
    const src = ITEM_ICONS[img.dataset['item'] ?? ''];
    if (src) {
      img.src = src;
    }
  }
  preview.append(cards);
}
