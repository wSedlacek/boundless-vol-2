import { ITEM_ICONS, replaceUiEmojis } from './assets';
import { extractCoverStatsHtml, stripCoverHeader } from './cover-html';
import { upgradeChapterChecklistsAndStoryBeats } from './guide/editorial-extras';
import { TRK, trackerPctKey, appState } from './state.svelte';
export { COVER_BADGE, COVER_SUB, COVER_TITLE_HTML, extractCoverStatsHtml, stripCoverHeader } from './cover-html';

export function getSavedTrkPct(): string {
  try {
    const v = localStorage.getItem(trackerPctKey(appState.edition));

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
    localStorage.setItem(trackerPctKey(appState.edition), String(pct));
  } catch {
    /* ignore storage error */
  }
}

/**
 * Synchronously patch static intro HTML before first Svelte render so the saved
 * Difficulty Mode card is already active on Frame 0 (zero selection flash or mobile shift).
 */
export function prepareBootIntroHtml(rawHtml: string) {
  const cleanHtml = replaceUiEmojis(rawHtml);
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
  const inputs = cards.querySelectorAll<HTMLInputElement>('input[data-trk]');
  for (const input of inputs) {
    input.checked = Boolean(TRK[input.dataset['trk'] ?? '']);
  }
  upgradeChapterChecklistsAndStoryBeats(cards);
  for (const input of inputs) {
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
