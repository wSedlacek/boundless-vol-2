import { BLANK_GIF, TR_SPR_IMG, TYPES, TYPE_EFF, esc } from '../assets';
import { DEX_BY_I, DEX_IDX, ensureDexIndexLoaded, onDexIdxReady } from '../data';
import { isElement, isHtmlElement } from '../dom-guards';
import {
  DEX_EDITORIAL_ART,
  EDITORIAL_ART_CATALOG,
  TRAINER_PORTRAIT_ART,
  getEditorialArtUrl,
  getTrainerArtUrl,
  getTrainerArtWrapPolygon,
  resolveTrainerArtSlugFromSpriteId,
  resolveTrainerArtSlugs,
} from '../editorial-art';
import type { EditorialArtEntry, EditorialArtSlug } from '../editorial-art';
import type { DexEntry, Difficulty } from '../types';
import {
  buildScoutingInnerHtml,
  computeV2WeaknessHeat,
  extractPlaybookPlans,
  parseMonCardsFromDom,
  renderV2LedgerGridHtml,
  renderV2StandalonePlaybookHtml,
  resolveRosterFromContext,
  upgradeTrackerActionPill,
} from './editorial-bosses';
import type { EditorialHydrationContext, V2RosterMon } from './editorial-bosses';
import { upgradeEncounterContainerV2, upgradeRouteTrainerCardV2 } from './editorial-routes';
import { countTrackerCompletion } from './tracker';

export type MiniBossStarterChoice = 'snivy' | 'tepig' | 'oshawott';

interface StarterSyncWindow {
  readonly setStarter: (st: string, anchorEl?: Element | null) => void;
}

function isWindowWithStarterSync(w: Window | StarterSyncWindow): w is StarterSyncWindow {
  return 'setStarter' in w && typeof w.setStarter === 'function';
}

function isMiniBossStarter(val: string | undefined): val is MiniBossStarterChoice {
  return val === 'snivy' || val === 'tepig' || val === 'oshawott';
}

function resolveMiniBossStarter(starterRaw?: string, ctx?: EditorialHydrationContext): MiniBossStarterChoice {
  if (isMiniBossStarter(starterRaw)) {
    return starterRaw;
  }
  if (isMiniBossStarter(ctx?.activeStarter)) {
    return ctx.activeStarter;
  }
  if (typeof document !== 'undefined') {
    const ds = document.documentElement.dataset['starter'];
    if (isMiniBossStarter(ds)) {
      return ds;
    }
  }
  return 'snivy';
}

const CATALOG_ENTRIES: ReadonlyArray<EditorialArtEntry> = Object.values(EDITORIAL_ART_CATALOG).sort(
  (a, b) => b.name.length - a.name.length,
);

function collectNodes<T extends Element>(root: ParentNode, selector: string): Array<T> {
  const out: Array<T> = [];
  if (isElement(root) && root.matches(selector)) {
    out.push(root as T);
  }
  root.querySelectorAll<T>(selector).forEach((el) => {
    out.push(el);
  });
  return out;
}

function cleanText(raw: string | null | undefined): string {
  return String(raw ?? '')
    .replaceAll('\u00a0', ' ')
    .replaceAll('\u246d', '♂')
    .replaceAll('\u246e', '♀')
    .replaceAll(/\s+/g, ' ')
    .trim();
}

function resolveActiveDiff(ctx?: EditorialHydrationContext): Difficulty {
  if (ctx?.activeDiff === 'easy' || ctx?.activeDiff === 'challenge' || ctx?.activeDiff === 'normal') {
    return ctx.activeDiff;
  }
  if (typeof document !== 'undefined') {
    const raw = document.documentElement.dataset['diff'];
    if (raw === 'easy' || raw === 'challenge') {
      return raw;
    }
  }
  return 'normal';
}

function classifyBaseStatTier(val: number): string {
  if (val < 60) {
    return 'v2-tier-lo';
  }
  if (val < 90) {
    return 'v2-tier-md';
  }
  if (val < 115) {
    return 'v2-tier-hi';
  }
  return 'v2-tier-god';
}

function resolveEditorialStatColor(val: number): string {
  if (val < 60) {
    return '#e11d48';
  }
  if (val < 90) {
    return '#d97706';
  }
  if (val < 115) {
    return '#10b981';
  }
  return 'var(--primary, #fbbf24)';
}

function lookupMonEditorialArt(mon: V2RosterMon | undefined): EditorialArtEntry | undefined {
  if (!mon) {
    return undefined;
  }
  if (mon.dexId > 0 && DEX_EDITORIAL_ART[mon.dexId]) {
    return DEX_EDITORIAL_ART[mon.dexId];
  }
  const slug = mon.name
    .toLowerCase()
    .replaceAll(/[^a-z0-9]+/g, '-')
    .replaceAll(/^-|-$/g, '');
  if (slug && Object.hasOwn(EDITORIAL_ART_CATALOG, slug)) {
    return EDITORIAL_ART_CATALOG[slug as EditorialArtSlug];
  }
  return lookupCatalogByText(mon.name);
}

function ensureUnifiedActionPill(lbl: HTMLLabelElement, idle: string, done: string): void {
  if (lbl.classList.contains('trk-action-pill')) {
    return;
  }
  const cb = lbl.querySelector<HTMLInputElement>('input.trk-cb[data-trk]');
  if (!cb) {
    return;
  }
  lbl.classList.remove('trk-cb-only', 'trk-pill-sm');
  lbl.classList.add('trk-action-pill');
  lbl.dataset['trkVerbIdle'] = idle;
  lbl.dataset['trkVerbDone'] = done;

  const isDone = cb.checked;
  lbl.classList.toggle('trk-done', isDone);
  const existingTxt = lbl.querySelector<HTMLElement>('.trk-pill-txt');
  if (existingTxt) {
    existingTxt.dataset['trkIdle'] = idle;
    existingTxt.dataset['trkDone'] = done;
    existingTxt.textContent = isDone ? done : idle;
  } else {
    const span = lbl.ownerDocument.createElement('span');
    span.className = 'trk-pill-txt';
    span.dataset['trkIdle'] = idle;
    span.dataset['trkDone'] = done;
    span.textContent = isDone ? done : idle;
    lbl.append(span);
  }
  lbl.setAttribute('aria-label', isDone ? `${done}: click to unmark` : idle);
}

function lookupCatalogByText(raw: string): EditorialArtEntry | undefined {
  const lower = raw.trim().toLowerCase();
  if (!lower) {
    return undefined;
  }
  for (const item of CATALOG_ENTRIES) {
    const slugMatch = lower.includes(item.slug);
    const nameMatch = lower.includes(item.name.toLowerCase());
    if (slugMatch || nameMatch) {
      return item;
    }
  }
  return undefined;
}

function resolveChoiceOptionArt(opt: HTMLElement): EditorialArtEntry | undefined {
  const pidxRaw = opt.dataset['choicePidx'];
  if (pidxRaw) {
    const pidx = Number(pidxRaw);
    if (Number.isFinite(pidx) && DEX_EDITORIAL_ART[pidx]) {
      return DEX_EDITORIAL_ART[pidx];
    }
  }
  const valRaw = (opt.dataset['choiceVal'] || '').trim().toLowerCase();
  if (valRaw && Object.hasOwn(EDITORIAL_ART_CATALOG, valRaw)) {
    return EDITORIAL_ART_CATALOG[valRaw as keyof typeof EDITORIAL_ART_CATALOG];
  }
  const nmRaw = opt.dataset['choiceNm'] || opt.querySelector('.gp-ch-nm')?.textContent || '';
  return lookupCatalogByText(nmRaw);
}

function resolveSpecimenArt(card: HTMLElement): EditorialArtEntry | undefined {
  const heroes = [...card.querySelectorAll<HTMLElement>('.gp-hero[data-dex]')];
  const preferredHero = card.classList.contains('is-trade') ? heroes.at(-1) : heroes[0];
  const dexRaw = preferredHero?.dataset['dex'];
  if (dexRaw) {
    const dexId = Number(dexRaw);
    if (Number.isFinite(dexId) && DEX_EDITORIAL_ART[dexId]) {
      return DEX_EDITORIAL_ART[dexId];
    }
  }
  const titleText = card.querySelector('.gp-banner h3, .stk-ttl-txt')?.textContent || '';
  return lookupCatalogByText(`${card.id} ${titleText}`);
}

function deriveSpecimenStatsSummary(card: HTMLElement): string {
  const choiceOpts = card.querySelectorAll('.gp-choice-opt');
  const lvPill = card.querySelector('.gp-lv-pill')?.textContent?.replaceAll(/\s+/g, ' ').trim() || '';
  if (choiceOpts.length > 0) {
    const lvSuffix = lvPill ? ` · ${lvPill}` : '';
    return `${choiceOpts.length} Choices${lvSuffix}`;
  }
  const bstMatch = /\bBST\s*(\d{2,4})\b/i.exec(card.querySelector('.gp-sbox, .gp-subhdr-meta')?.textContent || '');
  if (bstMatch?.[1] && lvPill) {
    return `${lvPill} · BST ${bstMatch[1]}`;
  }
  if (bstMatch?.[1]) {
    return `BST ${bstMatch[1]}`;
  }
  if (lvPill) {
    return card.classList.contains('is-trade')
      ? `${lvPill} · In-Game Trade`
      : card.classList.contains('is-static')
        ? `${lvPill} · Static Encounter`
        : `${lvPill} · Gift Specimen`;
  }
  return '';
}

const INLINE_ARROW_RIGHT_HTML =
  '<span class="ui-ic icon-[lucide--arrow-right] inline-block align-[-0.12em] opacity-60 mx-0.5" aria-hidden="true"></span>';
const INLINE_ARROW_UP_RIGHT_HTML =
  '<span class="ui-ic icon-[lucide--arrow-up-right] inline-block align-[-0.12em] opacity-70 ml-0.5" aria-hidden="true"></span>';

function upgradeSpecimenStatBars(root: ParentNode): void {
  root.querySelectorAll<HTMLElement>('.gp-bst-line').forEach((line) => {
    if (line.dataset['v2Bst'] === '1' || line.querySelector('code')) {
      return;
    }
    const raw = cleanText(line.textContent);
    const diffMatch = /\bBST\s*(\d{2,4})\s*(?:\u2192|->)\s*(\d{2,4})\s*\(([+-]\d+)\)/i.exec(raw);
    if (diffMatch?.[1] && diffMatch[2] && diffMatch[3]) {
      const oldBst = diffMatch[1];
      const newBst = diffMatch[2];
      const delta = diffMatch[3];
      const deltaCls = delta.startsWith('-') ? 'is-dn' : 'is-up';
      line.dataset['v2Bst'] = '1';
      line.classList.add('is-v2-bst');
      line.title = `Vanilla BST ${oldBst}`;
      line.innerHTML =
        `<span class="gp-bst-k">BST</span> ` +
        `<span class="gp-bst-old text-muted-foreground">${esc(oldBst)}</span>` +
        INLINE_ARROW_RIGHT_HTML +
        `<span class="gp-bst-val">${esc(newBst)}</span>` +
        `<span class="gp-sdelta ${deltaCls}">${esc(delta)}</span>`;
      return;
    }
    const plainMatch = /\bBST\s*(\d{2,4})\b/i.exec(raw);
    if (plainMatch?.[1]) {
      line.dataset['v2Bst'] = '1';
      line.classList.add('is-v2-bst');
      line.innerHTML = `<span class="gp-bst-k">BST</span> <span class="gp-bst-val">${esc(plainMatch[1])}</span>`;
    }
  });

  root.querySelectorAll<HTMLElement>('.gp-subhdr-meta').forEach((meta) => {
    if (meta.dataset['v2Arrow'] === '1') {
      return;
    }
    const txt = cleanText(meta.textContent);
    if (/\u2197/u.test(txt)) {
      meta.dataset['v2Arrow'] = '1';
      meta.innerHTML = `${esc(txt.replaceAll(/[\u2197\u279c]/gu, '').trim())}${INLINE_ARROW_UP_RIGHT_HTML}`;
    }
  });

  root.querySelectorAll<HTMLElement>('.gp-ch-evo').forEach((evoEl) => {
    if (evoEl.dataset['v2Arrow'] === '1') {
      return;
    }
    const txt = cleanText(evoEl.textContent);
    if (/\u2192/u.test(txt)) {
      evoEl.dataset['v2Arrow'] = '1';
      evoEl.innerHTML = txt
        .split(/\u2192/u)
        .map((part) => esc(part.trim()))
        .join(INLINE_ARROW_RIGHT_HTML);
    }
  });

  root.querySelectorAll<HTMLElement>('.gp-srow').forEach((row) => {
    const valSpan = row.querySelector<HTMLElement>(':scope > span');
    let parsed = 0;
    if (valSpan) {
      valSpan.classList.add('gp-sval');
      if (row.dataset['v2Srow'] !== '1') {
        const rawVal = cleanText(valSpan.textContent);
        const m = /^(\d+)\s*(?:\(([+-]\d+)\)|([+-]\d+))?/.exec(rawVal);
        if (m?.[1]) {
          parsed = Number.parseInt(m[1], 10);
          const delta = m[2] || m[3] || '';
          const deltaHtml = delta
            ? `<span class="gp-sdelta ${delta.startsWith('-') ? 'is-dn' : 'is-up'}">${esc(delta)}</span>`
            : '';
          valSpan.innerHTML = `<span class="gp-snum">${esc(m[1])}</span>${deltaHtml}`;
          row.dataset['v2Srow'] = '1';
        } else {
          parsed = parseLeadingInt(rawVal);
        }
      } else {
        parsed = parseLeadingInt(valSpan.querySelector('.gp-snum')?.textContent ?? valSpan.textContent);
      }
    }
    const val = parsed > 0 ? parsed : 65;
    const track = row.querySelector<HTMLElement>('.gp-strack');
    const fill = row.querySelector<HTMLElement>('.gp-sfill');
    if (track) {
      track.classList.add('v2-sbar-track');
      track.style.setProperty('height', '4px', 'important');
      track.style.setProperty('border-radius', '1px', 'important');
      track.style.setProperty('background-image', 'none', 'important');
      track.style.setProperty('background-color', 'var(--surface-elevated)', 'important');
    }
    if (fill) {
      fill.style.removeProperty('background');
      fill.style.removeProperty('background-color');
      fill.classList.remove(
        'tier-lo',
        'tier-md',
        'tier-hi',
        'tier-god',
        'v2-tier-lo',
        'v2-tier-md',
        'v2-tier-hi',
        'v2-tier-god',
      );
      fill.classList.add('v2-sbar-fill', classifyBaseStatTier(val));
      fill.style.setProperty('background-color', resolveEditorialStatColor(val), 'important');
      fill.style.setProperty('height', '100%', 'important');
      fill.style.setProperty('border-radius', '1px', 'important');
    }
  });
}

function normalizeLearnsetBpCells(root: ParentNode): void {
  root
    .querySelectorAll<HTMLTableRowElement>(
      '.gp-ls-tbl tbody tr, .gp-ls-shell .ls-tbl tbody tr, .gp-ls-wrap .ls-tbl tbody tr',
    )
    .forEach((row) => {
      const bpCell = row.children[4];
      if (bpCell && bpCell.tagName === 'TD' && bpCell.textContent?.trim() === '1') {
        bpCell.textContent = 'Var';
      }
    });
}

function upgradeTmChipsV2(root: ParentNode): void {
  collectNodes<HTMLElement>(root, '.tm-chip').forEach((chip) => {
    const inlineBg = chip.style.backgroundColor || chip.style.background;
    if (inlineBg) {
      if (!chip.style.getPropertyValue('--tm-type-col')) {
        chip.style.setProperty('--tm-type-col', inlineBg);
      }
      chip.style.removeProperty('background');
      chip.style.removeProperty('background-color');
      chip.style.removeProperty('color');
    }
    if (!chip.querySelector('.tm-code')) {
      const raw = cleanText(chip.textContent);
      const match = /^((?:TM|HM)\d+)\s+(.+)$/i.exec(raw);
      if (match?.[1] && match[2]) {
        const doc = chip.ownerDocument;
        const codeSpan = doc.createElement('span');
        codeSpan.className = 'tm-code';
        codeSpan.textContent = match[1].toUpperCase();
        const mvSpan = doc.createElement('span');
        mvSpan.className = 'tm-mv';
        mvSpan.textContent = match[2];
        chip.replaceChildren(codeSpan, doc.createTextNode(' '), mvSpan);
      }
    }
  });
}

const TRADE_SWAP_SVG =
  '<svg class="size-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m16 3 4 4-4 4"/><path d="M20 7H4"/><path d="m8 21-4-4 4-4"/><path d="M4 17h16"/></svg>';

const INLINE_CHEVRON_RIGHT_HTML =
  '<span class="ui-ic icon-[lucide--chevron-right] inline-block align-[-0.14em] opacity-65 mx-0.5 size-3" aria-hidden="true"></span>';

function polishTradeHeroSide(hero: HTMLElement, doc: Document): void {
  const spr = hero.querySelector<HTMLElement>('.gp-hero-spr');
  if (spr) {
    spr.classList.add('ed-pixel-sprite');
  }
  const typeDiv = hero.querySelector<HTMLElement>('div[style*="margin:4px"], div:has(> .t-img, > .t-img-sm)');
  if (typeDiv && !typeDiv.classList.contains('gp-hero-nm') && !typeDiv.classList.contains('gp-ab-line')) {
    typeDiv.style.removeProperty('margin');
    typeDiv.classList.add('v2-trade-types', 'flex', 'items-center', 'flex-wrap', 'gap-1', 'mt-1');
  }
  const abLine = hero.querySelector<HTMLElement>('.gp-ab-line');
  if (abLine) {
    abLine.style.removeProperty('margin-bottom');
    abLine.classList.add(
      'v2-trade-meta-line',
      'flex',
      'flex-wrap',
      'items-center',
      'gap-x-1.5',
      'gap-y-0.5',
      'mt-1.5',
      'text-[11.5px]',
      'leading-snug',
      'text-muted-foreground',
    );
    const itemLink = abLine.querySelector<HTMLElement>('[data-item-link]');
    if (itemLink && !itemLink.closest('.v2-trade-item')) {
      const prevEl = itemLink.previousElementSibling;
      const itemImg = prevEl && prevEl.tagName === 'IMG' ? (prevEl as HTMLElement) : null;
      const wrap = doc.createElement('span');
      wrap.className = 'v2-trade-item inline-flex items-center gap-1 whitespace-nowrap';
      itemLink.before(wrap);
      if (itemImg) {
        itemImg.style.removeProperty('margin');
        itemImg.style.removeProperty('margin-right');
        itemImg.classList.add('size-4', 'shrink-0', 'object-contain', 'ed-pixel-sprite', 'm-0');
        wrap.append(itemImg);
      }
      wrap.append(itemLink);
    }
  }
}

function stripTradeHeroPrefix(hero: HTMLElement, prefixRe: RegExp): void {
  const nm = hero.querySelector<HTMLElement>('.gp-hero-nm');
  if (!nm) {
    return;
  }
  const first = nm.firstChild;
  if (first && first.nodeType === 3 && first.nodeValue) {
    first.nodeValue = first.nodeValue.replace(prefixRe, '');
  }
}

function relocateTradeEncounterMoves(card: HTMLElement, colLeft: HTMLElement): boolean {
  const encMoves = card.querySelector<HTMLElement>('.encounter-moves');
  if (!encMoves) {
    return false;
  }
  encMoves.classList.remove('mb-3');
  if (encMoves.parentElement !== colLeft) {
    colLeft.prepend(encMoves);
  }
  return true;
}

const TRADE_IV_DISPLAY_ORDER: ReadonlyArray<readonly [label: string, rawIdx: number]> = [
  ['HP', 0],
  ['ATK', 1],
  ['DEF', 2],
  ['SPA', 4],
  ['SPD', 5],
  ['SPE', 3],
];

function parseTradeIvValues(rawText: string): ReadonlyArray<number> | null {
  const m = /(\d{1,2})\s*\/\s*(\d{1,2})\s*\/\s*(\d{1,2})\s*\/\s*(\d{1,2})\s*\/\s*(\d{1,2})\s*\/\s*(\d{1,2})/.exec(
    rawText,
  );
  if (!m) {
    return null;
  }
  const vals: Array<number> = [];
  for (let i = 1; i <= 6; i++) {
    const parsed = Number.parseInt(m[i] || '', 10);
    if (!Number.isFinite(parsed)) {
      return null;
    }
    vals.push(parsed);
  }
  return vals;
}

function buildTradeIvsHtml(rawIvs: ReadonlyArray<number>, noteText: string): string {
  const cellsHtml = TRADE_IV_DISPLAY_ORDER.map(([label, rawIdx]) => {
    const val = rawIvs[rawIdx] ?? 0;
    const maxCls =
      val >= 31 ? ' is-max border-t-2 border-t-primary/70 bg-surface-elevated/60' : ' border-t-2 border-t-transparent';
    return `<div class="v2-st${maxCls}" title="${label} IV: ${val}"><span>${label}</span><strong>${val}</strong></div>`;
  }).join('');
  const noteHtml = noteText ? `<span class="v2-trade-ivs-note">${esc(noteText)}</span>` : '';
  return (
    '<div class="v2-trade-ivs-sec">' +
    `<div class="v2-trade-ivs-hdr"><span>FIXED IVs</span>${noteHtml}</div>` +
    `<div class="v2-mc-stats v2-trade-ivs-grid">${cellsHtml}</div>` +
    '</div>'
  );
}

function upgradeTradePlate(card: HTMLElement): void {
  const gpGrid = card.querySelector<HTMLElement>(':scope > .gp-grid');
  const colLeft = gpGrid?.querySelector<HTMLElement>(':scope > .gp-col-left');
  const colRight = gpGrid?.querySelector<HTMLElement>(':scope > .gp-col-right');
  if (!gpGrid || !colLeft || !colRight) {
    return;
  }

  if (card.dataset['v2TradeUpgraded'] === '1') {
    relocateTradeEncounterMoves(card, colLeft);
    return;
  }

  const heroes = [...colLeft.querySelectorAll<HTMLElement>(':scope > .gp-hero')];
  if (heroes.length !== 2) {
    return;
  }
  const giveHero = heroes[0];
  const receiveHero = heroes[1];
  if (!giveHero || !receiveHero) {
    return;
  }
  const firstHeroText = cleanText(giveHero.querySelector('.gp-hero-nm')?.textContent);
  if (!card.classList.contains('is-trade') && !/^give\b/i.test(firstHeroText)) {
    return;
  }

  card.dataset['v2TradeUpgraded'] = '1';
  card.classList.add('v2-trade-plate');

  const doc = card.ownerDocument;
  receiveHero.style.removeProperty('margin-top');
  stripTradeHeroPrefix(giveHero, /^\s*Give\s*[·:-]\s*/i);
  stripTradeHeroPrefix(receiveHero, /^\s*Receive\s*[·:-]\s*/i);
  polishTradeHeroSide(giveHero, doc);
  polishTradeHeroSide(receiveHero, doc);

  const topTitle = card.querySelector<HTMLElement>(':scope > .gp-topbar .stk-ttl-txt');
  if (topTitle && topTitle.textContent?.includes('\u21c4')) {
    const parts = topTitle.textContent.split('\u21c4').map((p) => esc(p.trim()));
    topTitle.innerHTML = parts.join(
      '<span class="ui-ic icon-[lucide--arrow-left-right] inline-block align-[-0.12em] opacity-70 mx-1.5 size-3" aria-hidden="true"></span>',
    );
  }

  const ivLine = receiveHero.querySelector<HTMLElement>('.gp-bst-line');
  const rawIvSource = receiveHero.dataset['tradeIvs'] || cleanText(ivLine?.textContent);
  const parsedIvs = parseTradeIvValues(rawIvSource);
  if (parsedIvs && ivLine) {
    ivLine.remove();
  }

  const exchange = doc.createElement('div');
  exchange.className = 'v2-trade-exchange';

  const giveSide = doc.createElement('div');
  giveSide.className = 'v2-trade-side is-give';
  const giveKicker = doc.createElement('div');
  giveKicker.className = 'v2-trade-kicker v2-mono';
  giveKicker.textContent = 'YOU GIVE';
  giveSide.append(giveKicker, giveHero);

  const swapMid = doc.createElement('div');
  swapMid.className = 'v2-trade-swap-mid';
  swapMid.setAttribute('aria-hidden', 'true');
  const swapBadge = doc.createElement('span');
  swapBadge.className = 'v2-trade-swap-badge';
  swapBadge.innerHTML = TRADE_SWAP_SVG;
  swapMid.append(swapBadge);

  const receiveSide = doc.createElement('div');
  receiveSide.className = 'v2-trade-side is-receive';
  const receiveKicker = doc.createElement('div');
  receiveKicker.className = 'v2-trade-kicker v2-mono';
  receiveKicker.textContent = 'YOU RECEIVE';
  receiveSide.append(receiveKicker, receiveHero);

  exchange.append(giveSide, swapMid, receiveSide);
  gpGrid.before(exchange);

  const sbox = colRight.querySelector<HTMLElement>(':scope > .gp-sbox');
  const statsHdr =
    sbox?.querySelector<HTMLElement>(':scope > .gp-subhdr') ??
    colRight.querySelector<HTMLElement>(':scope > .gp-subhdr');
  if (sbox && statsHdr) {
    sbox.prepend(statsHdr);
  }

  const fixedNote = colRight.querySelector<HTMLElement>(':scope > p.gp-tips-sum');
  if (parsedIvs) {
    const fixedText = cleanText(fixedNote?.textContent);
    if (fixedNote) {
      fixedNote.remove();
    }
    const ivWrap = doc.createElement('div');
    ivWrap.innerHTML = buildTradeIvsHtml(parsedIvs, fixedText);
    const ivSec = ivWrap.firstElementChild;
    if (ivSec) {
      if (sbox) {
        sbox.after(ivSec);
      } else {
        colRight.append(ivSec);
      }
    }
  } else if (sbox && fixedNote) {
    fixedNote.classList.add('v2-trade-fixed-note');
    sbox.append(fixedNote);
  }

  const tips = card.querySelector<HTMLElement>('.gp-tips, .gp-tips-box');
  if (tips) {
    tips.classList.remove('v2-gp-subpanel');
    if (tips.parentElement !== colLeft) {
      colLeft.append(tips);
    }
  }

  const movedMoves = relocateTradeEncounterMoves(card, colLeft);
  if (!movedMoves && typeof MutationObserver !== 'undefined') {
    const obs = new MutationObserver((records) => {
      for (const rec of records) {
        for (const added of rec.addedNodes) {
          if (isHtmlElement(added) && added.classList.contains('encounter-moves')) {
            added.classList.remove('mb-3');
            colLeft.prepend(added);
            obs.disconnect();
            return;
          }
        }
      }
    });
    obs.observe(receiveSide, { childList: true });
  }
}

const TRADE_BASE_STAT_LABELS = ['HP', 'ATK', 'DEF', 'SPA', 'SPD', 'SPE'] as const;

function lookupTradeDexEntry(dexId: number): DexEntry | undefined {
  if (!Number.isFinite(dexId) || dexId <= 0) {
    return undefined;
  }
  return DEX_BY_I[dexId] ?? DEX_IDX.find((entry) => entry.i === dexId);
}

function populateAppendixTradeStatsBox(sbox: HTMLElement, dexId: number): boolean {
  const entry = lookupTradeDexEntry(dexId);
  const stats = entry?.bs?.length ? entry.bs : entry?.st?.slice(0, 6);
  const loaded = Boolean(entry && stats?.length);
  const bst = loaded && stats ? stats.reduce((sum, v) => sum + (Number(v) || 0), 0) : 0;
  const rowsHtml = TRADE_BASE_STAT_LABELS.map((lbl, idx) => {
    const val = loaded && stats ? Number(stats[idx]) || 0 : 0;
    const orig = loaded ? entry?.obs?.[idx] : undefined;
    const diff = typeof orig === 'number' && orig !== val ? val - orig : 0;
    const deltaStr = diff > 0 ? `+${diff}` : diff < 0 ? String(diff) : '';
    const pct = loaded ? Math.min(100, Math.max(4, Math.round((val / 160) * 100))) : 0;
    const valTxt = loaded ? (deltaStr ? `${val} (${deltaStr})` : String(val)) : '-';
    const valHtml = loaded
      ? `<span>${esc(valTxt)}</span>`
      : '<span class="gp-sval"><span class="gp-snum">-</span></span>';
    return (
      '<div class="gp-srow">' +
      `<b>${lbl}</b>` +
      valHtml +
      `<div class="gp-strack"><div class="gp-sfill" style="width:${pct}%"></div></div>` +
      '</div>'
    );
  }).join('');

  sbox.innerHTML =
    '<div class="gp-subhdr">' +
    '<span class="inline-flex items-center gap-1.5">' +
    '<span class="icon-[lucide--bar-chart-2] size-3.5 shrink-0 opacity-75" aria-hidden="true"></span>' +
    '<span>Received Stats</span>' +
    '</span>' +
    `<span class="gp-subhdr-meta">${loaded ? `BST ${bst}` : 'BST -'}</span>` +
    '</div>' +
    rowsHtml;
  if (loaded) {
    upgradeSpecimenStatBars(sbox);
  }
  return loaded;
}

/** Upgrades Appendix F .trc-card plates to match the walkthrough .v2-trade-plate specimen design. */
export function upgradeAppendixTradeCards(root: ParentNode): void {
  const pendingStats: Array<{ sbox: HTMLElement; dexId: number }> = [];

  collectNodes<HTMLElement>(root, 'article.trc-card').forEach((card) => {
    if (card.dataset['v2TradeUpgraded'] === '1') {
      const colLeft = card.querySelector<HTMLElement>(':scope > .gp-grid > .gp-col-left');
      if (colLeft) {
        relocateTradeEncounterMoves(card, colLeft);
      }
      return;
    }

    const hdr = card.querySelector<HTMLElement>(':scope > .trc-hdr');
    const swap = card.querySelector<HTMLElement>(':scope > .trc-swap');
    const giveEl = swap?.querySelector<HTMLElement>('.trc-give');
    const recvEl = swap?.querySelector<HTMLElement>('.trc-recv');
    if (!hdr || !swap || !giveEl || !recvEl) {
      return;
    }

    const doc = card.ownerDocument;
    const isXtrans = card.dataset['tcat'] === 'xtransceiver';
    const locEl = hdr.querySelector<HTMLElement>('.trc-loc');
    const locText = cleanText(locEl?.textContent || recvEl.dataset['tradeLoc']);
    const trkLbl = hdr.querySelector<HTMLLabelElement>('label.trk-pill-lbl');
    const specsEl = card.querySelector<HTMLElement>(':scope > .trc-specs');
    const noteEl = card.querySelector<HTMLElement>(':scope > .trc-note');
    const encMovesEl = card.querySelector<HTMLElement>(':scope > .encounter-moves');

    const recvName = cleanText(recvEl.querySelector('.nw b')?.textContent) || 'Pokémon';
    const lvStr = cleanText(recvEl.dataset['tradeLv']);
    const dexId = Number(recvEl.dataset['dex'] || 0);
    const natText = cleanText(recvEl.dataset['tradeNat']);
    const abLinkEl = specsEl?.querySelector<HTMLElement>('[data-ab-link]') ?? null;
    const abFallback = cleanText(recvEl.dataset['tradeAb']);
    const itemLinkEl = specsEl?.querySelector<HTMLElement>('[data-item-link]') ?? null;
    const rawIvs = recvEl.dataset['tradeIvs'] || cleanText(specsEl?.querySelector('code')?.textContent);
    const parsedIvs = parseTradeIvValues(rawIvs);

    let helpsText = isXtrans ? 'Postgame / Xtransceiver' : 'Story Progression';
    let noteHtml = '';
    if (noteEl) {
      const noteClone = noteEl.cloneNode(true) as HTMLElement;
      const firstChild = noteClone.firstElementChild;
      if (firstChild && firstChild.tagName === 'B') {
        const extracted = cleanText(firstChild.textContent).replace(/:\s*$/, '');
        if (extracted) {
          helpsText = extracted;
        }
        firstChild.remove();
      }
      noteHtml = noteClone.innerHTML.trim().replace(/^[:\s]+/, '');
    }

    card.dataset['v2TradeUpgraded'] = '1';
    card.classList.add('gift-page', 'is-trade', 'ed-specimen-plate', 'v2-trade-plate');

    // 1. Topbar (.gp-topbar)
    const topbar = doc.createElement('div');
    topbar.className = 'gp-topbar';
    const kicker = doc.createElement('div');
    kicker.className = 'gp-kicker inline-flex items-center gap-1.5 min-w-0';
    const kindLabel = isXtrans ? 'XTRANSCEIVER TRADE' : 'IN-GAME TRADE';
    const kickerParts = [kindLabel, locText.toUpperCase(), lvStr ? `LV ${lvStr}` : ''].filter(Boolean);
    kicker.innerHTML = `${TRADE_SWAP_SVG}<span class="truncate">${esc(kickerParts.join(' · '))}</span>`;
    topbar.append(kicker);
    if (trkLbl) {
      ensureUnifiedActionPill(trkLbl, 'Obtained', 'Obtained');
      topbar.append(trkLbl);
    }

    // 2. Editorial Banner + 3-Column Swiss Hairline Ledger (.gp-banner)
    const banner = doc.createElement('div');
    banner.className = 'gp-banner ed-grain';
    const heading = doc.createElement('h3');
    heading.textContent = `Trade for ${recvName}`;
    banner.append(heading);

    const claim = doc.createElement('div');
    claim.className = 'gp-claim ed-specimen-ledger';

    const whereRow = doc.createElement('div');
    whereRow.className = 'gp-claim-row';
    whereRow.innerHTML =
      '<span class="gp-claim-k"><span class="ui-ic icon-[lucide--map-pin]" aria-hidden="true"></span><span>Where</span></span>';
    const whereVal = doc.createElement('span');
    whereVal.className = 'gp-claim-v';
    if (locEl) {
      locEl.classList.remove('trc-loc');
      whereVal.append(locEl);
    } else {
      whereVal.textContent = locText;
    }
    whereRow.append(whereVal);

    const helpsRow = doc.createElement('div');
    helpsRow.className = 'gp-claim-row';
    helpsRow.innerHTML =
      '<span class="gp-claim-k"><span class="ui-ic icon-[lucide--swords]" aria-hidden="true"></span><span>Helps</span></span>' +
      `<span class="gp-claim-v">${esc(helpsText)}</span>`;

    const statsRow = doc.createElement('div');
    statsRow.className = 'gp-claim-row';
    const statsLabel = `${lvStr ? `Lv ${lvStr} · ` : ''}${isXtrans ? 'Xtransceiver Trade' : 'In-Game Trade'}`;
    statsRow.innerHTML =
      '<span class="gp-claim-k"><span class="ui-ic icon-[lucide--bar-chart-2]" aria-hidden="true"></span><span>Stats</span></span>' +
      `<span class="gp-claim-v">${esc(statsLabel)}</span>`;

    claim.append(whereRow, helpsRow, statsRow);
    banner.append(claim);

    // 3. Symmetric Exchange Band (.v2-trade-exchange)
    const exchange = doc.createElement('div');
    exchange.className = 'v2-trade-exchange';

    const giveSide = doc.createElement('div');
    giveSide.className = 'v2-trade-side is-give';
    const giveKicker = doc.createElement('div');
    giveKicker.className = 'v2-trade-kicker v2-mono';
    giveKicker.textContent = 'YOU GIVE';
    giveEl.classList.add('gp-hero');
    if (giveEl.dataset['dex']) {
      giveEl.classList.add('clk-card');
    }
    const giveSpr = giveEl.querySelector<HTMLElement>('.trc-spr');
    if (giveSpr) {
      giveSpr.classList.add('gp-hero-spr', 'ed-pixel-sprite');
    }
    giveEl.querySelector('.tr-side-lbl')?.remove();
    const giveNw = giveEl.querySelector<HTMLElement>('.nw');
    if (giveNw) {
      giveNw.classList.add('gp-hero-nm');
    }
    const giveTypes = giveEl.querySelector<HTMLElement>('.t-pair');
    if (giveTypes) {
      giveTypes.style.removeProperty('margin-top');
      giveTypes.classList.add('v2-trade-types', 'flex', 'items-center', 'flex-wrap', 'gap-1', 'mt-1');
    }
    giveSide.append(giveKicker, giveEl);

    const swapMid = doc.createElement('div');
    swapMid.className = 'v2-trade-swap-mid';
    swapMid.setAttribute('aria-hidden', 'true');
    const swapBadge = doc.createElement('span');
    swapBadge.className = 'v2-trade-swap-badge';
    swapBadge.innerHTML = TRADE_SWAP_SVG;
    swapMid.append(swapBadge);

    const receiveSide = doc.createElement('div');
    receiveSide.className = 'v2-trade-side is-receive';
    const receiveKicker = doc.createElement('div');
    receiveKicker.className = 'v2-trade-kicker v2-mono';
    receiveKicker.textContent = 'YOU RECEIVE';
    recvEl.classList.add('gp-hero', 'clk-card');
    const recvSpr = recvEl.querySelector<HTMLElement>('.trc-spr');
    if (recvSpr) {
      recvSpr.classList.add('gp-hero-spr', 'ed-pixel-sprite');
    }
    recvEl.querySelector('.tr-side-lbl')?.remove();
    const recvNw = recvEl.querySelector<HTMLElement>('.nw');
    if (recvNw) {
      recvNw.classList.add('gp-hero-nm');
    }
    const recvTypes = recvEl.querySelector<HTMLElement>('.t-pair');
    if (recvTypes) {
      recvTypes.style.removeProperty('margin-top');
      recvTypes.classList.add('v2-trade-types', 'flex', 'items-center', 'flex-wrap', 'gap-1', 'mt-1');
    }
    const recvInfo = recvEl.querySelector<HTMLElement>('.trc-mon-info');
    if (recvInfo && (abLinkEl || abFallback || natText || itemLinkEl)) {
      const metaLine = doc.createElement('div');
      metaLine.className =
        'gp-ab-line v2-trade-meta-line flex flex-wrap items-center gap-x-1.5 gap-y-0.5 mt-1.5 text-[11.5px] leading-snug text-muted-foreground';
      let hasPrior = false;
      const appendDot = () => {
        if (hasPrior) {
          const dot = doc.createElement('span');
          dot.setAttribute('aria-hidden', 'true');
          dot.textContent = '·';
          metaLine.append(dot);
        }
        hasPrior = true;
      };
      if (abLinkEl) {
        appendDot();
        abLinkEl.classList.add('font-semibold', 'text-foreground');
        metaLine.append(abLinkEl);
      } else if (abFallback) {
        appendDot();
        const abSpan = doc.createElement('span');
        abSpan.className = 'font-semibold text-foreground';
        abSpan.textContent = abFallback;
        metaLine.append(abSpan);
      }
      if (natText) {
        appendDot();
        const natSpan = doc.createElement('span');
        natSpan.textContent = natText;
        metaLine.append(natSpan);
      }
      if (itemLinkEl) {
        appendDot();
        itemLinkEl.classList.add(
          'v2-trade-item',
          'inline-flex',
          'items-center',
          'gap-1',
          'whitespace-nowrap',
          'text-foreground',
        );
        metaLine.append(itemLinkEl);
      }
      recvInfo.append(metaLine);
    }
    receiveSide.append(receiveKicker, recvEl);
    exchange.append(giveSide, swapMid, receiveSide);

    // 4. Two-Column Hairline Body (.gp-grid)
    const gpGrid = doc.createElement('div');
    gpGrid.className = 'gp-grid';
    const colLeft = doc.createElement('div');
    colLeft.className = 'gp-col-left';
    const colRight = doc.createElement('div');
    colRight.className = 'gp-col-right';

    if (encMovesEl) {
      encMovesEl.classList.remove('mb-3');
      colLeft.append(encMovesEl);
    }

    if (noteHtml) {
      const tips = doc.createElement('div');
      tips.className = 'gp-tips';
      tips.innerHTML =
        '<div class="gp-subhdr">' +
        '<span class="inline-flex items-center gap-1.5">' +
        '<span class="icon-[lucide--lightbulb] size-3.5 shrink-0 opacity-75" aria-hidden="true"></span>' +
        '<span>Trade Notes</span>' +
        '</span>' +
        '</div>' +
        `<p class="gp-tips-sum">${noteHtml}</p>`;
      colLeft.append(tips);
    }

    const sbox = doc.createElement('div');
    sbox.className = 'gp-sbox';
    if (!populateAppendixTradeStatsBox(sbox, dexId)) {
      pendingStats.push({ sbox, dexId });
    }
    colRight.append(sbox);

    if (parsedIvs) {
      const ivWrap = doc.createElement('div');
      ivWrap.innerHTML = buildTradeIvsHtml(parsedIvs, 'Nature, Ability and IVs are fixed.');
      const ivSec = ivWrap.firstElementChild;
      if (ivSec) {
        colRight.append(ivSec);
      }
    }

    gpGrid.append(colLeft, colRight);
    card.replaceChildren(topbar, banner, exchange, gpGrid);

    if (!encMovesEl && typeof MutationObserver !== 'undefined') {
      const obs = new MutationObserver((records) => {
        for (const rec of records) {
          for (const added of rec.addedNodes) {
            if (isHtmlElement(added) && added.classList.contains('encounter-moves')) {
              added.classList.remove('mb-3');
              colLeft.prepend(added);
              obs.disconnect();
              return;
            }
          }
        }
      });
      obs.observe(receiveSide, { childList: true });
    }
  });

  if (pendingStats.length > 0) {
    void ensureDexIndexLoaded();
    onDexIdxReady(() => {
      for (const item of pendingStats) {
        populateAppendixTradeStatsBox(item.sbox, item.dexId);
      }
    });
  }
}

function upgradeGiftAndStaticPlates(root: ParentNode): void {
  upgradeTmChipsV2(root);
  normalizeLearnsetBpCells(root);

  collectNodes<HTMLElement>(root, '.gift-page').forEach((card) => {
    card.classList.add('ed-specimen-plate');
    card.querySelectorAll('img.gp-ch-spr, img.gp-hero-spr, img.gp-evo-tab-spr').forEach((img) => {
      img.classList.add('ed-pixel-sprite');
    });

    card
      .querySelectorAll<HTMLElement>('.gp-evo-box, .gp-cosplay-box, .gp-tips-box, .gp-tips, .gp-mega-banner')
      .forEach((panel) => {
        panel.classList.add('v2-gp-subpanel');
      });

    card.querySelectorAll<HTMLElement>('.gp-tm-block').forEach((el) => {
      el.remove();
    });

    const banner = card.querySelector<HTMLElement>(':scope > .gp-banner');
    if (banner) {
      banner.classList.add('ed-grain');
    }

    const isChoice = card.classList.contains('gift-choice-card');
    if (isChoice) {
      card.classList.add('ed-starter-triptych');
      card.querySelectorAll<HTMLElement>('.gp-choice-opt').forEach((opt) => {
        if (opt.dataset['edArt']) {
          return;
        }
        const art = resolveChoiceOptionArt(opt);
        if (!art) {
          return;
        }
        const top = opt.querySelector<HTMLElement>('.gp-ch-top');
        if (!top) {
          return;
        }
        opt.dataset['edArt'] = art.slug;
        opt.classList.add('has-ed-specimen-art');
        top.insertAdjacentHTML(
          'afterbegin',
          `<img class="ed-specimen-art" src="${getEditorialArtUrl(art.slug)}" alt="${esc(art.alt)}" width="88" height="88" loading="lazy" decoding="async" onerror="this.hidden=true">`,
        );
      });
      const statusBadge = card.querySelector<HTMLElement>('.gp-topbar .gp-choice-status');
      if (statusBadge) {
        statusBadge.classList.add('ed-choice-pill');
      }
    } else {
      if (banner && !banner.dataset['edSpecimenArt']) {
        const art = resolveSpecimenArt(card);
        if (art) {
          banner.dataset['edSpecimenArt'] = art.slug;
          banner.classList.add('has-ed-specimen-art');
          banner.insertAdjacentHTML(
            'afterbegin',
            `<img class="ed-specimen-banner-art" src="${getEditorialArtUrl(art.slug)}" alt="" aria-hidden="true" width="144" height="144" loading="lazy" decoding="async" onerror="this.hidden=true">`,
          );
        }
      }
      const actionLbl = card.querySelector<HTMLLabelElement>(':scope > .gp-topbar > label.trk-pill-lbl');
      if (actionLbl) {
        ensureUnifiedActionPill(actionLbl, 'Obtained', 'Obtained');
      }
    }

    upgradeSpecimenStatBars(card);
    upgradeTradePlate(card);

    card.querySelectorAll<HTMLElement>('.gp-ls-shell').forEach((shell) => {
      const rowCount = shell.querySelectorAll('tbody tr').length;
      if (rowCount > 0 && rowCount <= 8) {
        shell.classList.add('is-compact-ls');
      }
    });

    const claim = banner?.querySelector<HTMLElement>(':scope > .gp-claim');
    if (claim) {
      claim.classList.add('ed-specimen-ledger');
      const existingRows = claim.querySelectorAll(':scope > .gp-claim-row');
      if (existingRows.length > 0 && existingRows.length < 3 && !claim.querySelector('[data-ed-stats-row]')) {
        const statsSummary = deriveSpecimenStatsSummary(card);
        if (statsSummary) {
          const row = claim.ownerDocument.createElement('div');
          row.className = 'gp-claim-row';
          row.dataset['edStatsRow'] = '1';
          row.innerHTML =
            '<span class="gp-claim-k">Stats</span>' + `<span class="gp-claim-v">${esc(statsSummary)}</span>`;
          claim.append(row);
        }
      }
    }

    card.dataset['edExtrasV2'] = '1';
  });
}

function resolveMiniBossAccent(card: HTMLElement): string {
  const portBox = card.querySelector<HTMLElement>('.mb-port-box');
  const portAccent = portBox?.style.getPropertyValue('--mb-acc').trim();
  if (portAccent) {
    return portAccent;
  }
  const topbar = card.querySelector<HTMLElement>(':scope > .mb-topbar');
  const topBorderColor = topbar?.style.borderTopColor.trim();
  if (topBorderColor) {
    return topBorderColor;
  }
  return '#d97706';
}

interface MiniBossTrainerSprite {
  readonly tid: string;
  readonly trSpr: string;
  readonly src: string;
  readonly alt: string;
  readonly tip: string;
}

interface MiniBossRosterGroup {
  readonly tid: string;
  readonly label: string;
  readonly format: string;
  readonly aceLvHtml: string;
  readonly aceCapBase: number;
  readonly sprite: MiniBossTrainerSprite | null;
  readonly trackerLabel: HTMLLabelElement | null;
  readonly domMons: ReadonlyArray<V2RosterMon>;
}

interface MiniBossSplitDescMeta {
  readonly seriesTitle: string;
  readonly seriesSubtitle: string;
  readonly location: string;
  readonly slotNum: number;
  readonly totalCount: number;
  readonly parentDescHtml: string;
  readonly isStarterBranched: boolean;
}

interface ExtractedMiniBossPlate {
  readonly title: string;
  readonly subtitle: string;
  readonly hasStarterBranch: boolean;
  readonly staticGroups: ReadonlyArray<MiniBossRosterGroup>;
  readonly byStarter: Readonly<Record<MiniBossStarterChoice, ReadonlyArray<MiniBossRosterGroup>>>;
  readonly aceCapBase: number;
  readonly splitDescMeta?: MiniBossSplitDescMeta | undefined;
}

const miniBossPlateStore = new WeakMap<HTMLElement, ExtractedMiniBossPlate>();

function parseLeadingInt(raw: string | null | undefined): number {
  const m = /\d+/.exec(String(raw ?? ''));
  if (!m) {
    return 0;
  }
  const n = Number.parseInt(m[0], 10);
  return Number.isFinite(n) ? n : 0;
}

const MB_EMOJI_RE = /[\u{1F300}-\u{1FAFF}\u2600-\u27BF]\uFE0F?/gu;

function cleanMiniBossRewardHtml(rawHtml: string | undefined): string {
  if (!rawHtml) {
    return 'Battle Progression';
  }
  const cleaned = rawHtml
    .replaceAll(/<svg\b[^>]*>[\s\S]*?<\/svg>/gi, '')
    .replaceAll(MB_EMOJI_RE, '')
    .replaceAll(/\s{2,}/g, ' ')
    .trim();
  return cleaned || 'Battle Progression';
}

function cleanMiniBossDescHtml(descHtml: string, _hasStarterBranch: boolean): string {
  // Preserve original prose verbatim so static i18n packs match exact paragraph keys.
  return descHtml ? descHtml.trim() : '';
}

function cleanTrainerGroupLabel(raw: string): string {
  return raw
    .replace(/\s*·\s*Ace\s+Lv.*$/i, '')
    .replaceAll(/\(\s*([^()]+?)\s*\(\s*Lv\s*\d+\s*\)\s*\)/gi, '($1)')
    .replaceAll(/\b([A-Za-z]+)\s+\1\b/gi, '$1')
    .trim();
}

function extractPortBoxSprites(
  portBox: HTMLElement | null,
  fallbackTitle: string,
): {
  readonly all: ReadonlyArray<MiniBossTrainerSprite>;
  readonly byTid: ReadonlyMap<string, MiniBossTrainerSprite>;
} {
  const all: Array<MiniBossTrainerSprite> = [];
  const byTid = new Map<string, MiniBossTrainerSprite>();
  if (!portBox) {
    return { all, byTid };
  }
  portBox.querySelectorAll<HTMLImageElement>('img').forEach((img) => {
    const host = img.closest<HTMLElement>('[data-trainer-link]');
    const tid = host?.dataset['trainerLink'] || '';
    const trSpr = img.dataset['trspr'] || '';
    const rawSrc = img.getAttribute('src') || '';
    const src = (trSpr ? TR_SPR_IMG[trSpr] : '') || rawSrc || BLANK_GIF;
    const alt = cleanText(img.getAttribute('alt')) || fallbackTitle;
    const tip = cleanText(host?.getAttribute('title')) || alt;
    const sprite: MiniBossTrainerSprite = { tid, trSpr, src, alt, tip };
    all.push(sprite);
    if (tid && !byTid.has(tid)) {
      byTid.set(tid, sprite);
    }
    const svList = host?.dataset['trSv'];
    if (svList) {
      for (const svTid of svList.split(',')) {
        const cleanTid = svTid.trim();
        if (cleanTid && !byTid.has(cleanTid)) {
          byTid.set(cleanTid, sprite);
        }
      }
    }
  });
  return { all, byTid };
}

function extractModeBlockGroup(
  block: HTMLElement,
  fallbackTitle: string,
  portSpritesByTid: ReadonlyMap<string, MiniBossTrainerSprite>,
): MiniBossRosterGroup | null {
  const hdr = block.querySelector<HTMLElement>('.mode-hdr');
  const tid = hdr?.dataset['trainerLink'] || '';
  const fmt = cleanText(hdr?.querySelector('.fmt-pill')?.textContent);
  const rawLbl = cleanTrainerGroupLabel(cleanText(hdr?.querySelector('span')?.textContent || hdr?.textContent));
  const domMons = parseMonCardsFromDom(block);
  if (domMons.length === 0) {
    return null;
  }
  const lvSpan = hdr?.querySelector<HTMLElement>('span[data-lv-b]');
  let aceCapBase = parseLeadingInt(lvSpan?.dataset['lvB'] || lvSpan?.textContent);
  if (aceCapBase <= 0) {
    for (const m of domMons) {
      if (m.lv > aceCapBase) {
        aceCapBase = m.lv;
      }
    }
  }
  const aceLvHtml =
    aceCapBase > 0
      ? `<span class="mp-stat-val"${lvSpan?.dataset['lvB'] ? ` data-lv-b="${esc(lvSpan.dataset['lvB'])}" data-lv-tid="${esc(tid)}" data-lv-d="${esc(lvSpan.dataset['lvD'] || '0')}" data-lv-p="Lv "` : ''}>Lv&nbsp;${aceCapBase}</span>`
      : '';

  let sprite: MiniBossTrainerSprite | null = (tid ? portSpritesByTid.get(tid) : undefined) ?? null;
  if (!sprite) {
    const hdrImg = hdr?.querySelector<HTMLImageElement>('img.mode-tr-ico, img[data-trspr]');
    if (hdrImg) {
      const trSpr = hdrImg.dataset['trspr'] || '';
      const rawSrc = hdrImg.getAttribute('src') || '';
      const src = (trSpr ? TR_SPR_IMG[trSpr] : '') || rawSrc || BLANK_GIF;
      const alt = rawLbl || cleanText(hdrImg.getAttribute('alt')) || fallbackTitle;
      sprite = {
        tid,
        trSpr,
        src,
        alt,
        tip: `View ${alt}'s team`,
      };
    }
  }

  const trackerLabel = hdr?.querySelector<HTMLLabelElement>('label.trk-pill-lbl') ?? null;

  return {
    tid,
    label: rawLbl || fallbackTitle,
    format: fmt,
    aceLvHtml,
    aceCapBase,
    sprite,
    trackerLabel,
    domMons,
  };
}

function getActiveMiniBossGroups(
  data: ExtractedMiniBossPlate,
  starter: MiniBossStarterChoice,
): Array<MiniBossRosterGroup> {
  if (!data.hasStarterBranch) {
    return [...data.staticGroups];
  }
  const branchGroups = data.byStarter[starter];
  return [...data.staticGroups, ...branchGroups];
}

function resolveMiniBossGroupMons(
  groups: ReadonlyArray<MiniBossRosterGroup>,
  diff: Difficulty,
  ctx?: EditorialHydrationContext,
): {
  readonly resolved: ReadonlyArray<{ readonly group: MiniBossRosterGroup; readonly mons: ReadonlyArray<V2RosterMon> }>;
  readonly allMons: ReadonlyArray<V2RosterMon>;
  readonly maxLv: number;
} {
  const resolved: Array<{ readonly group: MiniBossRosterGroup; readonly mons: ReadonlyArray<V2RosterMon> }> = [];
  const allMons: Array<V2RosterMon> = [];
  let maxLv = 0;
  for (const group of groups) {
    const mons = resolveRosterFromContext(group.tid, diff, ctx, group.domMons);
    resolved.push({ group, mons });
    for (const mon of mons) {
      allMons.push(mon);
      if (mon.lv > maxLv) {
        maxLv = mon.lv;
      }
    }
  }
  return { resolved, allMons, maxLv };
}

function formatMiniBossCountBadge(groupCount: number, monCount: number, subtitle: string): string {
  if (groupCount > 1) {
    return `${groupCount} TEAMS · ${monCount} MONS`;
  }
  if (monCount > 0) {
    return `${monCount} ${monCount === 1 ? 'MON' : 'MONS'}`;
  }
  return subtitle ? subtitle.toUpperCase() : 'SPECIAL BATTLE';
}

function hasRegisteredTrainerArt(slug: string): boolean {
  return Object.hasOwn(TRAINER_PORTRAIT_ART, slug);
}

function resolveClassTrainerSlug(raw: string): string | null {
  const norm = raw.trim().toLowerCase();
  if (!norm) {
    return null;
  }
  let candidate: string | null = null;
  if (/\bkimono\s+girls?\b/.test(norm)) {
    candidate = 'kimono-girl';
  } else if (/\bworker\b/.test(norm)) {
    candidate = 'worker';
  } else if (/\bschool\s+kid\b/.test(norm)) {
    candidate = /\b(?:cassie|girl|♀)\b/.test(norm) ? 'school-kid-f' : 'school-kid-m';
  } else if (/\b(?:heartbreaker\s+charles|motorcyclist|biker)\b/.test(norm)) {
    candidate = 'biker';
  } else if (/\b(?:charlotte|beauty)\b/.test(norm)) {
    candidate = 'beauty';
  } else if (/\b(?:battle\s+company\s+president|gentleman)\b/.test(norm)) {
    candidate = 'gentleman';
  } else if (/\broute\s+20\s+chase\b/.test(norm)) {
    candidate = hasRegisteredTrainerArt('plasma-grunt-f') ? 'plasma-grunt-f' : 'plasma-grunt-m';
  } else if (/\bteam\s+plasma\b/.test(norm) || /\bplasma\s+grunt\b/.test(norm)) {
    if (
      /\b(?:female|♀|grunt\s*f|plasmagrunt-f|plasma-grunt-f)\b/.test(norm) &&
      hasRegisteredTrainerArt('plasma-grunt-f')
    ) {
      candidate = 'plasma-grunt-f';
    } else {
      candidate = 'plasma-grunt-m';
    }
  }
  return candidate && hasRegisteredTrainerArt(candidate) ? candidate : null;
}

function resolveMiniBossTrainerSlugs(card: HTMLElement): Array<string> {
  const spriteIds: Array<string> = [];
  card.querySelectorAll<HTMLImageElement>('.mb-port-box img[data-trspr], .mode-hdr img[data-trspr]').forEach((img) => {
    const trSpr = img.dataset['trspr'] || '';
    if (trSpr) {
      spriteIds.push(trSpr);
    }
  });
  const candidates: Array<string> = [
    cleanText(card.querySelector('.mb-title')?.textContent),
    cleanText(card.querySelector('.stk-ttl-txt')?.textContent),
    cleanText(card.querySelector('.mb-sub')?.textContent),
  ];
  card.querySelectorAll<HTMLElement>('.mb-port-single[title], .mb-port-q[title], .mode-hdr').forEach((el) => {
    const txt = cleanText(el.getAttribute('title') || el.textContent);
    if (txt) {
      candidates.push(txt);
    }
  });
  const trkKey = card.querySelector<HTMLElement>('.trk-cb[data-trk]')?.dataset['trk'] || '';
  if (trkKey) {
    candidates.push(trkKey);
  }
  return resolveTrainerSlugsFromCandidates(
    candidates,
    spriteIds.map((trSpr) => ({ tid: '', trSpr, src: '', alt: '', tip: '' })),
  );
}

function renderMiniBossRostersHtml(
  resolvedGroups: ReadonlyArray<{ readonly group: MiniBossRosterGroup; readonly mons: ReadonlyArray<V2RosterMon> }>,
  ctx?: EditorialHydrationContext,
): string {
  const types = ctx?.types.length ? ctx.types : TYPES;
  const typeEff = ctx?.typeEff.length ? ctx.typeEff : TYPE_EFF;
  return resolvedGroups
    .map(({ group, mons }) => {
      const countLabel = `${mons.length} ${mons.length === 1 ? 'MON' : 'MONS'}`;
      const barTitle =
        resolvedGroups.length > 1 ? `${group.label.toUpperCase()} · ${countLabel}` : `TACTICAL ROSTER · ${countLabel}`;
      const fmtBadge = group.format ? `<span class="v2-mb-fmt">${esc(group.format.toUpperCase())}</span>` : '';

      const topWeak = computeV2WeaknessHeat(mons, types, typeEff)[0];
      let maxSpe = 0;
      for (const mon of mons) {
        const spe = mon.stats[5]?.value ?? 0;
        if (spe > maxSpe) {
          maxSpe = spe;
        }
      }
      const scoutTags: Array<string> = [];
      if (topWeak) {
        scoutTags.push(
          '<span class="v2-mb-scout-tag">' +
            '<span>WEAK</span>' +
            `<i class="t-img t-bg-${esc(topWeak.typeSlug)}" role="img" aria-label="${esc(topWeak.typeName)}" title="${esc(topWeak.typeName)}"></i>` +
            `<span class="v2-mb-scout-ratio">${topWeak.count}/${topWeak.total}</span>` +
            '</span>',
        );
      }
      if (maxSpe > 0) {
        scoutTags.push(`<span class="v2-mb-scout-tag">TOP SPE <strong>${maxSpe}</strong></span>`);
      }
      const scoutInlineHtml =
        scoutTags.length > 0 ? `<span class="v2-mb-scout-inline max-[640px]:hidden">${scoutTags.join('')}</span>` : '';

      const dossierBtn = group.tid
        ? `<button type="button" class="v2-calc-btn v2-dossier-btn v2-btn-sm" data-trainer-link="${esc(group.tid)}" title="Open full trainer scouting dossier">Dossier</button>`
        : '';
      return (
        '<div class="v2-mb-roster-group">' +
        '<div class="v2-roster-bar">' +
        `<span class="v2-mb-roster-title">${esc(barTitle)}${fmtBadge}${scoutInlineHtml}</span>` +
        `<span class="v2-roster-acts">${dossierBtn}</span>` +
        '</div>' +
        renderV2LedgerGridHtml(mons, undefined, { ctx, formatLabel: group.format || undefined, hasLeftScout: true }) +
        '</div>'
      );
    })
    .join('');
}

function syncSingleMiniBossCard(
  card: HTMLElement,
  data: ExtractedMiniBossPlate,
  starter: MiniBossStarterChoice,
  diff: Difficulty,
  ctx?: EditorialHydrationContext,
): void {
  const activeGroups = getActiveMiniBossGroups(data, starter);
  const { resolved, allMons, maxLv } = resolveMiniBossGroupMons(activeGroups, diff, ctx);

  const isMultiTeam = resolved.length >= 2;
  const isCompactHero = !isMultiTeam && allMons.length <= 2;
  card.classList.toggle('is-multi-team', isMultiTeam);
  card.classList.toggle('is-compact-hero', isCompactHero);
  const spreadEl = card.querySelector<HTMLElement>('.v2-boss-spread');
  if (spreadEl) {
    spreadEl.classList.toggle('is-multi-team', isMultiTeam);
    spreadEl.classList.toggle('is-compact-hero', isCompactHero);
  }

  if (data.hasStarterBranch) {
    card.dataset['v2MbStarter'] = starter;
    card.dataset['starter'] = starter;
    card.querySelectorAll<HTMLElement>('[data-v2-mb-starter]').forEach((btn) => {
      const isOn = btn.dataset['v2MbStarter'] === starter;
      btn.setAttribute('aria-pressed', isOn ? 'true' : 'false');
      btn.classList.toggle('active', isOn);
    });
  }

  const slot = card.querySelector<HTMLElement>('[data-v2-mb-rosters]');
  if (slot) {
    slot.innerHTML = renderMiniBossRostersHtml(resolved, ctx);
  }

  const scoutBand = card.querySelector<HTMLElement>('[data-v2-mb-scout]');
  if (scoutBand) {
    scoutBand.innerHTML = buildScoutingInnerHtml(allMons, diff, maxLv || data.aceCapBase, ctx, 'ACE LV');
  }

  const regNum = card.querySelector<HTMLElement>('[data-v2-mb-count]');
  if (regNum) {
    regNum.textContent = formatMiniBossCountBadge(resolved.length, allMons.length, data.subtitle);
  }

  if (data.splitDescMeta) {
    const activeGroup = activeGroups[0];
    const deckEl = card.querySelector<HTMLElement>('.v2-wrap-stage > p.v2-deck');
    if (activeGroup && deckEl) {
      deckEl.innerHTML = buildSplitMiniBossDescHtml({
        group: activeGroup,
        ...data.splitDescMeta,
        diff,
        ctx,
      });
    }
  }
}

export function syncMiniBossStarterV2(root: ParentNode, starterRaw?: string, ctx?: EditorialHydrationContext): void {
  const starter = resolveMiniBossStarter(starterRaw, ctx);
  const diff = resolveActiveDiff(ctx);
  collectNodes<HTMLElement>(root, '.mb-card[data-ed-v2-mb="1"]').forEach((card) => {
    const stored = miniBossPlateStore.get(card);
    if (!stored || !stored.hasStarterBranch) {
      return;
    }
    if (!ctx && card.dataset['v2MbStarter'] === starter) {
      return;
    }
    syncSingleMiniBossCard(card, stored, starter, diff, ctx);
  });
}

export function refreshMiniBossPlatesV2(root: ParentNode, ctx?: EditorialHydrationContext): void {
  const diff = resolveActiveDiff(ctx);
  const starter = resolveMiniBossStarter(undefined, ctx);
  collectNodes<HTMLElement>(root, '.mb-card[data-ed-v2-mb="1"]').forEach((card) => {
    const stored = miniBossPlateStore.get(card);
    if (!stored) {
      return;
    }
    const cardStarterRaw = card.dataset['v2MbStarter'];
    const effStarter = isMiniBossStarter(cardStarterRaw) ? cardStarterRaw : starter;
    syncSingleMiniBossCard(card, stored, effStarter, diff, ctx);
  });
}

interface MiniBossCardBuildSpec {
  readonly extracted: ExtractedMiniBossPlate;
  readonly displayTitle: string;
  readonly kickerTailExtra: string;
  readonly descHtml: string;
  readonly aceLvValHtml: string;
  readonly rewardValHtml: string;
  readonly trackerLabel: HTMLLabelElement | null;
  readonly trainerSlugCandidates: ReadonlyArray<string>;
  readonly sprites: ReadonlyArray<MiniBossTrainerSprite>;
  readonly playbookHtml: string;
  readonly suffixId: string;
}

function resolveTrainerSlugsFromCandidates(
  candidates: ReadonlyArray<string>,
  sprites?: ReadonlyArray<MiniBossTrainerSprite>,
): Array<string> {
  const spriteSlugs: Array<string> = [];
  if (sprites) {
    for (const sp of sprites) {
      const fromId = sp.trSpr ? resolveTrainerArtSlugFromSpriteId(sp.trSpr) : null;
      if (fromId && !spriteSlugs.includes(fromId)) {
        spriteSlugs.push(fromId);
      } else if (!fromId && sp.src && /plasmagrunt-f|\/150\.(?:png|webp)/i.test(sp.src)) {
        if (!spriteSlugs.includes('plasma-grunt-f') && hasRegisteredTrainerArt('plasma-grunt-f')) {
          spriteSlugs.push('plasma-grunt-f');
        }
      }
      if (spriteSlugs.length >= 2) {
        break;
      }
    }
  }
  if (spriteSlugs.length > 0) {
    return spriteSlugs;
  }
  const slugs: Array<string> = [];
  for (const cand of candidates) {
    if (!cand) {
      continue;
    }
    for (const slug of resolveTrainerArtSlugs(cand)) {
      if (!slugs.includes(slug)) {
        slugs.push(slug);
      }
      if (slugs.length >= 2) {
        return slugs;
      }
    }
  }
  if (slugs.length > 0) {
    return slugs;
  }
  for (const cand of candidates) {
    if (!cand) {
      continue;
    }
    const classSlug = resolveClassTrainerSlug(cand);
    if (classSlug && !slugs.includes(classSlug)) {
      slugs.push(classSlug);
      return slugs;
    }
  }
  return slugs;
}

function buildMiniBossMediaHtml(
  targetCard: HTMLElement,
  displayTitle: string,
  trainerSlugs: ReadonlyArray<string>,
  sprites: ReadonlyArray<MiniBossTrainerSprite>,
  aceArt: EditorialArtEntry | undefined,
): string {
  // Priority 1: Named or trainer-class 2D portrait
  if (trainerSlugs.length > 0) {
    const slug = trainerSlugs[0] || '';
    const entry = TRAINER_PORTRAIT_ART[slug];
    const wrapPoly = getTrainerArtWrapPolygon(slug, 'left');
    const wrapStyle = wrapPoly ? ` style="shape-outside:${wrapPoly}"` : '';
    targetCard.dataset['edTrainerArt'] = slug;
    targetCard.classList.add('has-ed-trainer-art');
    return `<img class="v2-trainer-cutout v2-mb-art" src="${esc(getTrainerArtUrl(slug))}" alt="${esc(displayTitle)}" width="${entry?.width ?? 180}" height="${entry?.height ?? 360}" loading="lazy" decoding="async"${wrapStyle} onerror="this.hidden=true">`;
  }

  // Priority 2: Unboxed human trainer pixel sprite floating directly on the halftone stage
  if (sprites.length > 0) {
    const seenTrSpr = new Set<string>();
    const spriteItems: Array<string> = [];
    for (const sp of sprites) {
      const dedupKey = sp.trSpr || sp.src;
      if (dedupKey && seenTrSpr.has(dedupKey)) {
        continue;
      }
      if (dedupKey) {
        seenTrSpr.add(dedupKey);
      }
      const trSprAttr = sp.trSpr ? ` data-trspr="${esc(sp.trSpr)}"` : '';
      const resolvedSrc = (sp.trSpr ? TR_SPR_IMG[sp.trSpr] : '') || sp.src || BLANK_GIF;
      const imgTag = `<img class="ed-pixel-sprite w-[144px] h-[144px] object-contain [image-rendering:pixelated] drop-shadow-[0_12px_16px_rgba(0,0,0,0.6)]" src="${esc(resolvedSrc)}"${trSprAttr} width="144" height="144" decoding="async" alt="${esc(sp.alt || displayTitle)}">`;
      if (sp.tid) {
        spriteItems.push(
          `<button type="button" class="appearance-none border-0 bg-transparent p-0 inline-flex items-end justify-center cursor-pointer transition-opacity hover:opacity-85" data-trainer-link="${esc(sp.tid)}" title="${esc(sp.tip || sp.alt || displayTitle)}">${imgTag}</button>`,
        );
      } else {
        spriteItems.push(`<span class="inline-flex items-end justify-center">${imgTag}</span>`);
      }
    }
    return `<div class="v2-mb-sprite-pedestal">${spriteItems.join('')}</div>`;
  }

  // Priority 3: Ace Pokemon editorial art fallback (only when no trainer artwork or trainer sprite exists)
  if (aceArt) {
    return `<img class="v2-trainer-cutout v2-mb-art is-ace-art" src="${esc(getEditorialArtUrl(aceArt.slug))}" alt="${esc(aceArt.alt)}" width="160" height="160" loading="lazy" decoding="async" onerror="this.hidden=true">`;
  }

  return '';
}

function buildMiniBossDeckBodyHtml(descHtml: string): string {
  if (!descHtml) {
    return '';
  }
  const leadQuoteMatch = /^(?:\u201c([^"\u201d]{6,220})\u201d|"([^"]{6,220})")\s*([\s\S]*)$/.exec(descHtml);
  const extractedQuote = (leadQuoteMatch?.[1] || leadQuoteMatch?.[2] || '').trim();
  const remainingNarrative = (leadQuoteMatch?.[3] || '').trim();
  if (extractedQuote && remainingNarrative.length >= 16) {
    const remStartsWithQuote = /^["'\u201c\u2018]/.test(remainingNarrative.replace(/^<[^>]+>/, '').trim());
    return (
      `<div class="v2-mb-deck-host contents" data-i18n-mb-deck="${esc(descHtml)}">` +
      `<p class="v2-deck${remStartsWithQuote ? ' no-dropcap' : ''}">${remainingNarrative}</p>` +
      `<blockquote class="v2-pullquote">\u201c${extractedQuote}\u201d</blockquote>` +
      '</div>'
    );
  }
  const startsWithQuote = /^["'\u201c\u2018]/.test(descHtml.replace(/^<[^>]+>/, '').trim());
  return `<p class="v2-deck${startsWithQuote ? ' no-dropcap' : ''}">${descHtml}</p>`;
}

function mountMiniBossCardSpec(
  targetCard: HTMLElement,
  spec: MiniBossCardBuildSpec,
  shared: {
    readonly accent: string;
    readonly kickerLead: string;
    readonly kickerBaseTail: ReadonlyArray<string>;
    readonly location: string;
    readonly diff: Difficulty;
    readonly initialStarter: MiniBossStarterChoice;
    readonly ctx?: EditorialHydrationContext | undefined;
  },
): void {
  const { extracted, displayTitle } = spec;
  const normalizedAccent = shared.accent.trim().toLowerCase();
  const isNearBlackAccent =
    normalizedAccent === '#1e293b' ||
    normalizedAccent === '#0f172a' ||
    normalizedAccent === '#334155' ||
    normalizedAccent === '#111827' ||
    normalizedAccent === '#09090b';
  if (isNearBlackAccent) {
    targetCard.dataset['gymAccent'] = 'dark';
    targetCard.style.removeProperty('--gym');
    targetCard.style.removeProperty('--mb-plate-accent');
  } else {
    targetCard.style.setProperty('--mb-plate-accent', shared.accent);
    targetCard.style.setProperty('--gym', shared.accent);
  }

  const activeGroups = getActiveMiniBossGroups(extracted, shared.initialStarter);
  const { resolved, allMons, maxLv } = resolveMiniBossGroupMons(activeGroups, shared.diff, shared.ctx);

  const trainerSlugs = resolveTrainerSlugsFromCandidates(spec.trainerSlugCandidates, spec.sprites);
  const aceMon = allMons.find((m) => m.isAce) ?? allMons.at(-1);
  const aceArt = lookupMonEditorialArt(aceMon);
  const mediaHtml = buildMiniBossMediaHtml(targetCard, displayTitle, trainerSlugs, spec.sprites, aceArt);

  const kickerTailParts: Array<string> = [...shared.kickerBaseTail];
  if (spec.kickerTailExtra) {
    const upperExtra = spec.kickerTailExtra.toUpperCase();
    if (upperExtra !== shared.kickerLead && !kickerTailParts.some((p) => p === upperExtra || p.includes(upperExtra))) {
      kickerTailParts.unshift(upperExtra);
    }
  }
  const kickerSub = kickerTailParts.length > 0 ? `· ${kickerTailParts.join(' · ')}` : '';
  const bleedWord =
    displayTitle
      .replaceAll(/['\u2019]s\b/gi, '')
      .replace(
        /^(?:GAME\s+FREAK|Pokémon\s+Trainer|Team\s+Plasma|Team\s+Galactic|School\s+Kid|Aether\s+Employee|Rich\s+Boy|Lady|Worker|Beauty)\s+/i,
        '',
      )
      .split(/[\s&/]+/)[0]
      ?.toUpperCase() || 'BOSS';

  const spineTop = shared.kickerLead;
  const locShort = shared.location.split(/\s*·\s*/)[0]?.trim() || '';
  const spineBottomParts = [
    locShort && locShort.toUpperCase() !== displayTitle.toUpperCase() ? locShort : extracted.subtitle,
    displayTitle,
  ].flatMap((s) => (s ? [s.toUpperCase()] : []));
  const spineBottom = [...new Set(spineBottomParts)].join(' · ');

  const regNumText = formatMiniBossCountBadge(resolved.length, allMons.length, extracted.subtitle);
  const deckBodyHtml = buildMiniBossDeckBodyHtml(spec.descHtml);

  const starterSwitcherHtml = extracted.hasStarterBranch
    ? '<div class="v2-seg v2-st-seg rounded-[4px]" role="group" aria-label="Your starter">' +
      `<button type="button" class="rounded-[3px]" data-v2-mb-starter="snivy" data-st="snivy" aria-pressed="${shared.initialStarter === 'snivy'}">SNIVY</button>` +
      `<button type="button" class="rounded-[3px]" data-v2-mb-starter="tepig" data-st="tepig" aria-pressed="${shared.initialStarter === 'tepig'}">TEPIG</button>` +
      `<button type="button" class="rounded-[3px]" data-v2-mb-starter="oshawott" data-st="oshawott" aria-pressed="${shared.initialStarter === 'oshawott'}">OSHAWOTT</button>` +
      '</div>'
    : '';

  const scoutHtml = buildScoutingInnerHtml(allMons, shared.diff, maxLv || extracted.aceCapBase, shared.ctx, 'ACE LV');

  const doc = targetCard.ownerDocument;
  const isMultiTeam = resolved.length >= 2;
  const isCompactHero = !isMultiTeam && allMons.length <= 2;
  const layoutMods = [isMultiTeam ? 'is-multi-team' : '', isCompactHero ? 'is-compact-hero' : '']
    .filter(Boolean)
    .join(' ');
  const layoutSuffix = layoutMods ? ` ${layoutMods}` : '';
  const cleanRewardValHtml = spec.rewardValHtml.replaceAll(/[\u{1F300}-\u{1FAFF}\u2600-\u27BF]\uFE0F?\s*/gu, '');

  const wrapper = doc.createElement('div');
  wrapper.className = `v2-mb-shell${layoutSuffix}`;
  wrapper.innerHTML =
    '<header class="v2-folio-bar">' +
    `<div class="v2-folio-id"><span class="v2-folio-rule"></span><strong>${esc(shared.kickerLead)}</strong><span>${esc(kickerSub)}</span></div>` +
    `<div class="v2-ctrls">${starterSwitcherHtml}</div>` +
    '</header>' +
    `<div class="v2-boss-spread${layoutSuffix}">` +
    `<aside class="v2-spine" aria-hidden="true"><span>${esc(spineTop)}</span><strong>${esc(spineBottom)}</strong></aside>` +
    '<section class="v2-boss-left">' +
    '<div class="v2-mb-hero-col flex flex-col min-w-0">' +
    '<div class="v2-cover-stage v2-mb-stage">' +
    '<div class="v2-halftone" aria-hidden="true"></div>' +
    `<div class="v2-bleed-name" aria-hidden="true">${esc(bleedWord)}</div>` +
    `<div class="v2-bleed-echo" aria-hidden="true">${esc(shared.kickerLead)}</div>` +
    '<div class="v2-reg-hdr">' +
    `<h3 class="v2-reg-title">${esc(displayTitle)}</h3>` +
    `<span class="v2-reg-num" data-v2-mb-count="1">${esc(regNumText)}</span>` +
    '</div>' +
    `<div class="v2-wrap-stage">${mediaHtml}${deckBodyHtml}</div>` +
    '</div>' +
    '<div class="v2-mb-ledger">' +
    `<div><strong>Ace Level</strong>${spec.aceLvValHtml}</div>` +
    `<div><strong>Victory Reward</strong>${cleanRewardValHtml}</div>` +
    '</div>' +
    '</div>' +
    '<div class="v2-mb-telemetry flex flex-col min-w-0">' +
    `<div class="v2-scout-band" data-v2-mb-scout="1">${scoutHtml}</div>` +
    '</div>' +
    '</section>' +
    '<section class="v2-boss-right">' +
    `<div class="v2-mb-rosters" data-v2-mb-rosters="1">${renderMiniBossRostersHtml(resolved, shared.ctx)}</div>` +
    '</section>' +
    '</div>' +
    spec.playbookHtml;

  if (spec.trackerLabel) {
    upgradeTrackerActionPill(spec.trackerLabel, 'Defeated', 'Defeated');
    const ctrls = wrapper.querySelector('.v2-ctrls');
    if (ctrls) {
      ctrls.append(spec.trackerLabel);
    }
  }

  targetCard.replaceChildren();
  while (wrapper.firstChild) {
    targetCard.append(wrapper.firstChild);
  }

  miniBossPlateStore.set(targetCard, extracted);
  targetCard.classList.add('mb-card', 'ed-mb-plate', 'v2-mb-plate', 'v2-plate', 'ed-grain');
  targetCard.classList.toggle('is-multi-team', isMultiTeam);
  targetCard.classList.toggle('is-compact-hero', isCompactHero);
  targetCard.dataset['edV2Mb'] = '1';
  targetCard.dataset['edExtrasV2'] = '1';
  if (extracted.hasStarterBranch) {
    targetCard.dataset['v2MbStarter'] = shared.initialStarter;
    targetCard.dataset['starter'] = shared.initialStarter;
    targetCard.addEventListener('click', (ev) => {
      if (!isElement(ev.target)) {
        return;
      }
      const btn = ev.target.closest<HTMLElement>('[data-v2-mb-starter]');
      if (!btn) {
        return;
      }
      const nextSt = btn.dataset['v2MbStarter'];
      if (!isMiniBossStarter(nextSt)) {
        return;
      }
      syncSingleMiniBossCard(targetCard, extracted, nextSt, resolveActiveDiff(shared.ctx), shared.ctx);
      if (shared.ctx?.setStarter) {
        shared.ctx.setStarter(nextSt, targetCard);
      } else if (typeof window !== 'undefined' && isWindowWithStarterSync(window)) {
        window.setStarter(nextSt, targetCard);
      }
    });
  }
}

function extractLeadContextSentence(rawHtml: string): string {
  const plain = cleanText(rawHtml.replaceAll(/<[^>]+>/g, ' '));
  if (!plain || plain.length < 18) {
    return '';
  }
  const sentences = splitStageHtmlSentences(plain);
  const first = sentences[0] || plain;
  if (first.length <= 185) {
    return first;
  }
  return '';
}

function formatBattleKindText(rawFormat: string): string {
  const trimmed = cleanText(rawFormat);
  if (!trimmed) {
    return 'Single Battle';
  }
  if (/\bbattle\b/i.test(trimmed)) {
    return trimmed;
  }
  return `${trimmed} Battle`;
}

function shortTrainerDisplayName(label: string): string {
  return (
    label
      .replace(/^(?:Pok[eé]mon\s+Trainer|GAME\s+FREAK|School\s+Kid|Kimono\s+Girl|Clerk\s*[♂♀]?|Worker|Beauty)\s+/i, '')
      .trim() || label
  );
}

function buildSplitMiniBossDescHtml(opts: {
  readonly group: MiniBossRosterGroup;
  readonly seriesTitle: string;
  readonly seriesSubtitle: string;
  readonly location: string;
  readonly slotNum: number;
  readonly totalCount: number;
  readonly parentDescHtml: string;
  readonly isStarterBranched: boolean;
  readonly diff: Difficulty;
  readonly ctx?: EditorialHydrationContext | undefined;
}): string {
  const {
    group,
    seriesTitle,
    seriesSubtitle,
    location,
    slotNum,
    totalCount,
    parentDescHtml,
    isStarterBranched,
    diff,
    ctx,
  } = opts;
  const mons = resolveRosterFromContext(group.tid, diff, ctx, group.domMons);
  const types = ctx?.types.length ? ctx.types : TYPES;
  const typeEff = ctx?.typeEff.length ? ctx.typeEff : TYPE_EFF;

  const locShort = location.split(/\s*·\s*/)[0]?.trim() || '';
  const whereClause = locShort ? ` at ${esc(locShort)}` : seriesSubtitle ? ` (${esc(seriesSubtitle)})` : '';
  const sentences: Array<string> = [
    `Part of <strong>${esc(seriesTitle)}</strong>${whereClause} (${slotNum} of ${totalCount}).`,
  ];

  if (mons.length > 0) {
    let minLv = mons[0]?.lv ?? 0;
    let maxLv = minLv;
    let maxSpe = 0;
    for (const mon of mons) {
      if (mon.lv > 0 && (minLv === 0 || mon.lv < minLv)) {
        minLv = mon.lv;
      }
      if (mon.lv > maxLv) {
        maxLv = mon.lv;
      }
      const spe = mon.stats[5]?.value ?? 0;
      if (spe > maxSpe) {
        maxSpe = spe;
      }
    }
    const lvText = maxLv > 0 ? (minLv > 0 && minLv !== maxLv ? `Lv ${minLv} to ${maxLv}` : `Lv ${maxLv}`) : 'scaled';
    const formatText = formatBattleKindText(group.format);
    const ace = mons.find((m) => m.isAce) ?? mons.at(-1);
    const shortName = shortTrainerDisplayName(group.label);
    const aceExtras: Array<string> = [];
    if (ace?.ability) {
      aceExtras.push(ace.ability);
    }
    if (ace?.item) {
      aceExtras.push(ace.item);
    }
    const aceDetail = ace
      ? ` anchored by <strong>${esc(ace.name)}</strong>${aceExtras.length > 0 ? ` (${esc(aceExtras.join(', '))})` : ''}`
      : '';

    const topWeak = computeV2WeaknessHeat(mons, types, typeEff)[0];
    let prepClause = '';
    if (topWeak && topWeak.count >= 2) {
      prepClause = `, vulnerable to <strong>${esc(topWeak.typeName)}</strong> (${topWeak.count}/${topWeak.total})`;
    } else if (topWeak) {
      prepClause = `, with <strong>${esc(topWeak.typeName)}</strong> hitting ${topWeak.count}/${topWeak.total} for super-effective damage`;
    } else if (maxSpe > 0) {
      prepClause = `, topping out at ${maxSpe} Speed`;
    }

    sentences.push(
      `${esc(shortName)} leads a ${esc(lvText)} ${esc(formatText)} (${mons.length} Pokémon)${aceDetail}${prepClause}.`,
    );
  }

  if (isStarterBranched) {
    sentences.push('Switch your starter above to inspect the matching team branch.');
  } else {
    const parentLead = extractLeadContextSentence(parentDescHtml);
    if (parentLead && !parentLead.toLowerCase().startsWith('part of ')) {
      sentences.push(esc(parentLead));
    }
  }

  return sentences.join(' ');
}

function upgradeMiniBossPlates(root: ParentNode, ctx?: EditorialHydrationContext): void {
  const diff = resolveActiveDiff(ctx);
  const initialStarter = resolveMiniBossStarter(undefined, ctx);

  collectNodes<HTMLElement>(root, '.mb-card').forEach((card) => {
    if (card.dataset['edV2Mb'] === '1') {
      const stored = miniBossPlateStore.get(card);
      if (stored) {
        const cardStarterRaw = card.dataset['v2MbStarter'];
        const effStarter = isMiniBossStarter(cardStarterRaw) ? cardStarterRaw : initialStarter;
        syncSingleMiniBossCard(card, stored, effStarter, diff, ctx);
      }
      return;
    }

    const accent = resolveMiniBossAccent(card);
    const title = cleanText(card.querySelector('.mb-title, .stk-ttl-txt')?.textContent) || 'Special Battle';
    const subtitle = cleanText(card.querySelector('.mb-sub')?.textContent);
    const location = cleanText(card.querySelector('.mb-loc')?.textContent);
    const kickerRaw = cleanText(card.querySelector('.mb-kind-pill')?.textContent) || 'BOUNDLESS ENCOUNTER';
    const hasStarterBranch = Boolean(card.querySelector('.stvar-wrap'));
    const rawDescHtml = (card.querySelector<HTMLElement>('.mb-desc')?.innerHTML.trim() || '')
      .replaceAll('\u246d', '♂')
      .replaceAll('\u246e', '♀');
    const descHtml = cleanMiniBossDescHtml(rawDescHtml, hasStarterBranch);

    const statCells = [...card.querySelectorAll<HTMLElement>('.mb-stats-bar .mp-stat-cell')];
    const aceLvValEl = statCells[0]?.querySelector<HTMLElement>('.mp-stat-val');
    const aceLvValHtml = aceLvValEl?.outerHTML || '<span class="mp-stat-val">Special</span>';
    const aceCapBase = parseLeadingInt(aceLvValEl?.dataset['lvB'] || aceLvValEl?.textContent);
    const rewardValHtml = cleanMiniBossRewardHtml(statCells[1]?.querySelector<HTMLElement>('.mp-stat-val')?.innerHTML);

    const parentTrackerLabel = card.querySelector<HTMLLabelElement>(':scope > .mb-topbar > label.trk-pill-lbl');
    const existingPortBox = card.querySelector<HTMLElement>('.mb-port-box');
    const portSprites = extractPortBoxSprites(existingPortBox, title);

    const staticGroups: Array<MiniBossRosterGroup> = [];
    const byStarter: Record<MiniBossStarterChoice, Array<MiniBossRosterGroup>> = {
      snivy: [],
      tepig: [],
      oshawott: [],
    };

    if (hasStarterBranch) {
      card.querySelectorAll<HTMLElement>('.mode-block').forEach((block) => {
        if (block.closest('.stvar-wrap')) {
          return;
        }
        const grp = extractModeBlockGroup(block, title, portSprites.byTid);
        if (grp) {
          staticGroups.push(grp);
        }
      });

      const starters: ReadonlyArray<MiniBossStarterChoice> = ['snivy', 'tepig', 'oshawott'];
      for (const st of starters) {
        const panes = card.querySelectorAll<HTMLElement>(`.stvar-pane.stvar-${st}, .stvar-pane[data-st="${st}"]`);
        panes.forEach((pane) => {
          pane.querySelectorAll<HTMLElement>('.mode-block').forEach((block) => {
            const grp = extractModeBlockGroup(block, title, portSprites.byTid);
            if (grp) {
              byStarter[st].push(grp);
            }
          });
        });
      }
    } else {
      card.querySelectorAll<HTMLElement>('.mb-body > .mode-block, .mode-block').forEach((block) => {
        const grp = extractModeBlockGroup(block, title, portSprites.byTid);
        if (grp) {
          staticGroups.push(grp);
        }
      });
    }

    const solBoxes = [...card.querySelectorAll<HTMLElement>('.sol-box')];
    const playbookHtml = solBoxes
      .map((solBox, idx) => {
        const plans = extractPlaybookPlans(solBox);
        if (plans.length === 0) {
          return '';
        }
        return renderV2StandalonePlaybookHtml(plans, `${card.id || 'mb'}-${idx}`, 'STRATEGY PLAYBOOK', false, ctx);
      })
      .join('');

    const kickerParts = kickerRaw
      .split(/\s*[·|]\s*/)
      .map((s) => s.trim().toUpperCase())
      .filter(Boolean);
    const kickerLead = kickerParts[0] || 'SPECIAL BATTLE';
    const kickerBaseTail: Array<string> = kickerParts.slice(1);
    if (location && !kickerParts.some((p) => p.includes(location.toUpperCase()))) {
      kickerBaseTail.push(location.toUpperCase());
    }

    const maxBranchCount = Math.max(byStarter.snivy.length, byStarter.tepig.length, byStarter.oshawott.length);
    const shouldSplitStatic = !hasStarterBranch && staticGroups.length >= 2;
    const shouldSplitMixed = hasStarterBranch && staticGroups.length >= 1 && maxBranchCount >= 1;
    const shouldSplitBranches = hasStarterBranch && staticGroups.length === 0 && maxBranchCount >= 2;
    const specs: Array<MiniBossCardBuildSpec> = [];

    if (shouldSplitStatic) {
      const totalCount = staticGroups.length;
      staticGroups.forEach((grp, idx) => {
        const fallbackSprite = portSprites.all[idx];
        const grpSprites = grp.sprite ? [grp.sprite] : fallbackSprite ? [fallbackSprite] : [];
        const useSplitDesc = !(idx === 0 && descHtml.length >= 60);
        const splitDescMeta: MiniBossSplitDescMeta | undefined = useSplitDesc
          ? {
              seriesTitle: title,
              seriesSubtitle: subtitle,
              location,
              slotNum: idx + 1,
              totalCount,
              parentDescHtml: descHtml,
              isStarterBranched: false,
            }
          : undefined;
        const splitDesc = splitDescMeta
          ? buildSplitMiniBossDescHtml({
              group: grp,
              ...splitDescMeta,
              diff,
              ctx,
            })
          : descHtml;
        specs.push({
          extracted: {
            title: grp.label,
            subtitle: subtitle || title,
            hasStarterBranch: false,
            staticGroups: [grp],
            byStarter: { snivy: [], tepig: [], oshawott: [] },
            aceCapBase: grp.aceCapBase || aceCapBase,
            splitDescMeta,
          },
          displayTitle: grp.label,
          kickerTailExtra: title,
          descHtml: splitDesc,
          aceLvValHtml: grp.aceLvHtml || aceLvValHtml,
          rewardValHtml,
          trackerLabel: grp.trackerLabel ?? (idx === 0 ? parentTrackerLabel : null),
          trainerSlugCandidates: [grp.label, grp.sprite?.alt || ''],
          sprites: grpSprites,
          playbookHtml: idx === totalCount - 1 ? playbookHtml : '',
          suffixId: idx > 0 ? `t${idx + 1}` : '',
        });
      });
    } else if (shouldSplitMixed) {
      const totalCount = staticGroups.length + maxBranchCount;
      staticGroups.forEach((grp, idx) => {
        const fallbackSprite = portSprites.all[idx];
        const grpSprites = grp.sprite ? [grp.sprite] : fallbackSprite ? [fallbackSprite] : [];
        const useSplitDesc = !(idx === 0 && descHtml.length >= 60);
        const splitDescMeta: MiniBossSplitDescMeta | undefined = useSplitDesc
          ? {
              seriesTitle: title,
              seriesSubtitle: subtitle,
              location,
              slotNum: idx + 1,
              totalCount,
              parentDescHtml: descHtml,
              isStarterBranched: false,
            }
          : undefined;
        const splitDesc = splitDescMeta
          ? buildSplitMiniBossDescHtml({
              group: grp,
              ...splitDescMeta,
              diff,
              ctx,
            })
          : descHtml;
        specs.push({
          extracted: {
            title: grp.label,
            subtitle: subtitle || title,
            hasStarterBranch: false,
            staticGroups: [grp],
            byStarter: { snivy: [], tepig: [], oshawott: [] },
            aceCapBase: grp.aceCapBase || aceCapBase,
            splitDescMeta,
          },
          displayTitle: grp.label,
          kickerTailExtra: title,
          descHtml: splitDesc,
          aceLvValHtml: grp.aceLvHtml || aceLvValHtml,
          rewardValHtml,
          trackerLabel: grp.trackerLabel ?? (idx === 0 ? parentTrackerLabel : null),
          trainerSlugCandidates: [grp.label, grp.sprite?.alt || ''],
          sprites: grpSprites,
          playbookHtml: '',
          suffixId: idx > 0 ? `t${idx + 1}` : '',
        });
      });
      for (let bi = 0; bi < maxBranchCount; bi++) {
        const snivyGrp = byStarter.snivy[bi];
        const tepigGrp = byStarter.tepig[bi];
        const oshawottGrp = byStarter.oshawott[bi];
        const repGrp = snivyGrp ?? tepigGrp ?? oshawottGrp;
        if (!repGrp) {
          continue;
        }
        const overallIdx = staticGroups.length + bi;
        const fallbackSprite = portSprites.all[overallIdx];
        const grpSprites = repGrp.sprite ? [repGrp.sprite] : fallbackSprite ? [fallbackSprite] : [];
        const activeBranchGrp = byStarter[initialStarter][bi] ?? repGrp;
        const splitDescMeta: MiniBossSplitDescMeta = {
          seriesTitle: title,
          seriesSubtitle: subtitle,
          location,
          slotNum: overallIdx + 1,
          totalCount,
          parentDescHtml: descHtml,
          isStarterBranched: true,
        };
        const splitDesc = buildSplitMiniBossDescHtml({
          group: activeBranchGrp,
          ...splitDescMeta,
          diff,
          ctx,
        });
        specs.push({
          extracted: {
            title: repGrp.label,
            subtitle: subtitle || title,
            hasStarterBranch: true,
            staticGroups: [],
            byStarter: {
              snivy: snivyGrp ? [snivyGrp] : [],
              tepig: tepigGrp ? [tepigGrp] : [],
              oshawott: oshawottGrp ? [oshawottGrp] : [],
            },
            aceCapBase: repGrp.aceCapBase || aceCapBase,
            splitDescMeta,
          },
          displayTitle: repGrp.label,
          kickerTailExtra: title,
          descHtml: splitDesc,
          aceLvValHtml: repGrp.aceLvHtml || aceLvValHtml,
          rewardValHtml,
          trackerLabel: repGrp.trackerLabel,
          trainerSlugCandidates: [repGrp.label, repGrp.sprite?.alt || ''],
          sprites: grpSprites,
          playbookHtml: bi === maxBranchCount - 1 ? playbookHtml : '',
          suffixId: `t${overallIdx + 1}`,
        });
      }
    } else if (shouldSplitBranches) {
      for (let bi = 0; bi < maxBranchCount; bi++) {
        const snivyGrp = byStarter.snivy[bi];
        const tepigGrp = byStarter.tepig[bi];
        const oshawottGrp = byStarter.oshawott[bi];
        const repGrp = snivyGrp ?? tepigGrp ?? oshawottGrp;
        if (!repGrp) {
          continue;
        }
        const fallbackSprite = portSprites.all[bi];
        const grpSprites = repGrp.sprite ? [repGrp.sprite] : fallbackSprite ? [fallbackSprite] : [];
        const activeBranchGrp = byStarter[initialStarter][bi] ?? repGrp;
        const useSplitDesc = !(bi === 0 && descHtml.length >= 60);
        const splitDescMeta: MiniBossSplitDescMeta | undefined = useSplitDesc
          ? {
              seriesTitle: title,
              seriesSubtitle: subtitle,
              location,
              slotNum: bi + 1,
              totalCount: maxBranchCount,
              parentDescHtml: descHtml,
              isStarterBranched: true,
            }
          : undefined;
        const splitDesc = splitDescMeta
          ? buildSplitMiniBossDescHtml({
              group: activeBranchGrp,
              ...splitDescMeta,
              diff,
              ctx,
            })
          : descHtml;
        specs.push({
          extracted: {
            title: repGrp.label,
            subtitle: subtitle || title,
            hasStarterBranch: true,
            staticGroups: [],
            byStarter: {
              snivy: snivyGrp ? [snivyGrp] : [],
              tepig: tepigGrp ? [tepigGrp] : [],
              oshawott: oshawottGrp ? [oshawottGrp] : [],
            },
            aceCapBase: repGrp.aceCapBase || aceCapBase,
            splitDescMeta,
          },
          displayTitle: repGrp.label,
          kickerTailExtra: title,
          descHtml: splitDesc,
          aceLvValHtml: repGrp.aceLvHtml || aceLvValHtml,
          rewardValHtml,
          trackerLabel: repGrp.trackerLabel ?? (bi === 0 ? parentTrackerLabel : null),
          trainerSlugCandidates: [repGrp.label, repGrp.sprite?.alt || ''],
          sprites: grpSprites,
          playbookHtml: bi === maxBranchCount - 1 ? playbookHtml : '',
          suffixId: bi > 0 ? `t${bi + 1}` : '',
        });
      }
    } else {
      const cardSlugs = resolveMiniBossTrainerSlugs(card);
      specs.push({
        extracted: {
          title,
          subtitle,
          hasStarterBranch,
          staticGroups,
          byStarter,
          aceCapBase,
        },
        displayTitle: title,
        kickerTailExtra: '',
        descHtml,
        aceLvValHtml,
        rewardValHtml,
        trackerLabel: parentTrackerLabel,
        trainerSlugCandidates: cardSlugs.length > 0 ? cardSlugs : [title, subtitle],
        sprites: portSprites.all,
        playbookHtml,
        suffixId: '',
      });
    }

    const shared = {
      accent,
      kickerLead,
      kickerBaseTail,
      location,
      diff,
      initialStarter,
      ctx,
    };

    const doc = card.ownerDocument;
    const origId = card.id;
    let prevNode: HTMLElement = card;
    specs.forEach((spec, idx) => {
      let target: HTMLElement;
      if (idx === 0) {
        target = card;
      } else {
        target = doc.createElement('section');
        if (origId && spec.suffixId) {
          target.id = `${origId}-${spec.suffixId}`;
        }
        prevNode.after(target);
      }
      mountMiniBossCardSpec(target, spec, shared);
      prevNode = target;
    });
  });
}

export function upgradePokemartBoxesV2(root: ParentNode): void {
  collectNodes<HTMLElement>(root, '.mart-box').forEach((box) => {
    box.classList.add('v2-mart-shelf');
    box.querySelectorAll<HTMLElement>('.mart-sub, .mart-col').forEach((vendor) => {
      const hdr = vendor.querySelector<HTMLElement>(':scope > .mart-sub-hdr, :scope > .mart-col-hdr');
      if (!hdr || hdr.querySelector('.v2-mart-cnt')) {
        return;
      }
      const itemCount = vendor.querySelectorAll('.mart-item').length;
      if (itemCount > 0) {
        const badge = box.ownerDocument.createElement('span');
        badge.className = 'v2-mart-cnt';
        badge.textContent = `(${itemCount})`;
        hdr.append(' ', badge);
      }
    });
  });
}

function upgradeStandaloneAreasAndTrainers(root: ParentNode): void {
  collectNodes<HTMLElement>(root, '.area-card').forEach((area) => {
    area.classList.add('v2-area-card');
    upgradeEncounterContainerV2(area);
  });

  collectNodes<HTMLElement>(root, '.rt-card').forEach((card) => {
    upgradeRouteTrainerCardV2(card);
  });

  collectNodes<HTMLElement>(root, '.sol-box').forEach((solBox) => {
    if (!solBox.closest('.v2-plate, .v2-rival, .v2-mb-plate')) {
      solBox.classList.add('v2-sol-box');
    }
  });
}

const CHECKLIST_BOX_SELECTOR = '.ch-obj-box, .sidebar-box.obj-box, .ch-pickups, .sidebar-box.item-box';

export function syncChecklistProgressV2(root: ParentNode): void {
  const boxes = new Set<HTMLElement>(collectNodes<HTMLElement>(root, CHECKLIST_BOX_SELECTOR));
  if (isElement(root)) {
    const enclosing = root.closest<HTMLElement>(CHECKLIST_BOX_SELECTOR);
    if (enclosing) {
      boxes.add(enclosing);
    }
  }
  boxes.forEach((box) => {
    const prog = box.querySelector<HTMLElement>(':scope > .sb-title [data-ed-chk-prog]');
    if (!prog) {
      return;
    }
    const { done, total } = countTrackerCompletion(box);
    prog.textContent = `${done}/${total}`;
    prog.classList.toggle('is-complete', total > 0 && done === total);
  });
}

function upgradeChapterChecklistsAndStoryBeats(root: ParentNode): void {
  collectNodes<HTMLElement>(root, CHECKLIST_BOX_SELECTOR).forEach((box) => {
    box.classList.add('ed-field-checklist');
    const isObj = box.classList.contains('obj-box') || box.classList.contains('ch-obj-box');
    box.classList.toggle('is-objectives', isObj);
    box.classList.toggle('is-pickups', !isObj);

    const title = box.querySelector<HTMLElement>(':scope > .sb-title');
    if (title) {
      title.classList.add('ed-checklist-kicker');
      const { done, total } = countTrackerCompletion(box);
      if (total > 0) {
        let prog = title.querySelector<HTMLElement>('[data-ed-chk-prog]');
        if (!prog) {
          prog = box.ownerDocument.createElement('span');
          prog.dataset['edChkProg'] = '1';
          title.append(prog);
        }
        prog.className = `ed-checklist-prog${done === total ? ' is-complete' : ''}`;
        prog.textContent = `${done}/${total}`;
      }
    }

    const list = box.querySelector<HTMLElement>(':scope > ul.chk-list');
    if (list) {
      list.classList.add('ed-checklist-ledger');
    }

    box.querySelectorAll('img.it-ic').forEach((img) => {
      img.classList.add('ed-pixel-sprite');
    });

    box.dataset['edExtrasV2'] = '1';
  });

  collectNodes<HTMLElement>(root, '.ev-beat-card').forEach((card) => {
    card.classList.add('ed-story-plate', 'ed-grain');
    card.querySelector('.ev-beat-title')?.classList.add('ed-story-headline');
    card.querySelector('.ev-beat-code')?.classList.add('ed-story-code');
    card.querySelector('.ev-beat-rew')?.classList.add('ed-story-reward');

    const badge = card.querySelector<HTMLElement>(':scope > .ev-beat-top > .ev-beat-badge');
    if (badge && !badge.querySelector('.ev-beat-badge-full')) {
      const textNodes = [...badge.childNodes].filter(
        (node) => node.nodeType === 3 && Boolean(node.textContent?.trim()),
      );
      if (textNodes.length > 0) {
        const fullSpan = card.ownerDocument.createElement('span');
        fullSpan.className = 'ev-beat-badge-full';
        const firstText = textNodes[0];
        if (firstText) {
          badge.insertBefore(fullSpan, firstText);
          for (const textNode of textNodes) {
            fullSpan.append(textNode);
          }
          const raw = (fullSpan.textContent ?? '').trim();
          const sepIdx = raw.indexOf('·');
          if (sepIdx > 0) {
            const cat = raw.slice(0, sepIdx).trim();
            if (cat) {
              badge.dataset['cat'] = cat;
            }
          }
        }
      }
    }

    const actionLbl = card.querySelector<HTMLLabelElement>(':scope > .ev-beat-top .ev-beat-acts > label.trk-pill-lbl');
    if (actionLbl) {
      ensureUnifiedActionPill(actionLbl, 'Done', 'Done');
    }

    card.dataset['edExtrasV2'] = '1';
  });

  const emDash = String.fromCharCode(0x20_14);
  const fmtShort: Readonly<Record<string, string>> = {
    SINGLE: 'S',
    DOUBLE: 'D',
    TRIPLE: 'T',
    ROTATION: 'R',
  };

  collectNodes<HTMLElement>(root, 'details.rt-details > summary.rt-summary').forEach((summary) => {
    if (summary.dataset['v2SummaryCompact'] === '1') {
      return;
    }

    const titleSpan = summary.querySelector<HTMLElement>(':scope > span:not(.rt-sum-meta)');
    const metaSpan = summary.querySelector<HTMLElement>(':scope > .rt-sum-meta');
    let fallbackCount = 0;

    if (titleSpan && !titleSpan.querySelector('.rt-sum-title-full')) {
      titleSpan.classList.add('rt-sum-title');
      const textNodes = [...titleSpan.childNodes].filter(
        (node) => node.nodeType === 3 && Boolean(node.textContent?.trim()),
      );
      const firstText = textNodes[0];
      if (firstText) {
        const fullSpan = summary.ownerDocument.createElement('span');
        fullSpan.className = 'rt-sum-title-full';
        titleSpan.insertBefore(fullSpan, firstText);
        for (const textNode of textNodes) {
          fullSpan.append(textNode);
        }
        const rawTitle = (fullSpan.textContent ?? '').trim();
        const countMatch = /\((\d+)\s+[^)]+\)\s*$/u.exec(rawTitle);
        if (countMatch?.[1]) {
          fallbackCount = Number.parseInt(countMatch[1], 10) || 0;
        }
        const withoutCount = rawTitle.replace(/\s*\(\d+\s+[^)]+\)\s*$/u, '').trim();
        const dashIdx = withoutCount.indexOf(emDash);
        const shortTitle = (dashIdx > 0 ? withoutCount.slice(0, dashIdx) : withoutCount).trim();
        if (shortTitle) {
          titleSpan.dataset['shortTitle'] = shortTitle;
        }
      }
    }

    if (metaSpan && !metaSpan.querySelector('.rt-sum-count')) {
      const rawMeta = (metaSpan.textContent ?? '').trim();
      const fmtMatches = [...rawMeta.matchAll(/\b(SINGLE|DOUBLE|TRIPLE|ROTATION)\s*:\s*(\d+)/giu)];
      let total = 0;
      const fmtParts: Array<string> = [];
      for (const m of fmtMatches) {
        const key = (m[1] ?? '').toUpperCase();
        const count = Number.parseInt(m[2] ?? '0', 10) || 0;
        total += count;
        const suffix = fmtShort[key];
        if (suffix && count > 0) {
          fmtParts.push(`${count}${suffix}`);
        }
      }
      if (total <= 0) {
        total = fallbackCount;
      }

      const fullMeta = summary.ownerDocument.createElement('span');
      fullMeta.className = 'rt-sum-meta-full';
      while (metaSpan.firstChild) {
        fullMeta.append(metaSpan.firstChild);
      }
      metaSpan.append(fullMeta);

      if (fmtParts.length > 1) {
        const fmtEl = summary.ownerDocument.createElement('span');
        fmtEl.className = 'rt-sum-fmt';
        fmtEl.textContent = fmtParts.join(' · ');
        metaSpan.append(fmtEl);
      }

      if (total > 0) {
        const countEl = summary.ownerDocument.createElement('span');
        countEl.className = 'rt-sum-count';
        countEl.textContent = String(total);
        countEl.setAttribute('aria-label', `${total} trainers`);
        metaSpan.append(countEl);
      }

      const chev = summary.ownerDocument.createElement('span');
      chev.className = 'rt-sum-chev icon-[lucide--chevron-down] size-3.5';
      chev.setAttribute('aria-hidden', 'true');
      metaSpan.append(chev);
    }

    summary.dataset['v2SummaryCompact'] = '1';
  });
}

const STAGE_ABBREV_RE = /\b(?:mt|mr|mrs|ms|dr|prof|st|lt|lv|no|vs|jr|sr|etc|e\.g|i\.e)$/i;

function splitStageHtmlSentences(html: string): Array<string> {
  const sentences: Array<string> = [];
  let inTag = false;
  let openTagDepth = 0;
  let startIdx = 0;

  for (let i = 0; i < html.length; i++) {
    const ch = html[i];
    if (ch === '<') {
      inTag = true;
      const isClose = html[i + 1] === '/';
      if (isClose) {
        openTagDepth = Math.max(0, openTagDepth - 1);
      } else if (html[i + 1] !== '!' && !/^<(?:br|hr|img|input|use)\b/i.test(html.slice(i, i + 12))) {
        openTagDepth += 1;
      }
      continue;
    }
    if (ch === '>') {
      inTag = false;
      continue;
    }
    if (inTag || openTagDepth > 0) {
      continue;
    }
    if (ch === '.' || ch === '!' || ch === '?') {
      const nextCh = html[i + 1];
      if (!nextCh || !/\s/.test(nextCh)) {
        continue;
      }
      if (ch === '.') {
        const beforeText = html
          .slice(startIdx, i)
          .replaceAll(/<[^>]+>/g, ' ')
          .trim();
        if (STAGE_ABBREV_RE.test(beforeText) || /\b[A-Z]$/.test(beforeText)) {
          continue;
        }
      }
      const chunk = html.slice(startIdx, i + 1).trim();
      if (chunk) {
        sentences.push(chunk);
      }
      let nextStart = i + 1;
      while (nextStart < html.length && /\s/.test(html[nextStart] || '')) {
        nextStart += 1;
      }
      startIdx = nextStart;
      i = nextStart - 1;
    }
  }

  const tail = html.slice(startIdx).trim();
  if (tail) {
    sentences.push(tail);
  }
  return sentences;
}

function upgradeWalkthroughStagesV2(root: ParentNode): void {
  collectNodes<HTMLElement>(root, '.wt-stage').forEach((stage) => {
    if (stage.dataset['v2Stage'] === '1') {
      return;
    }
    const paragraphs = stage.querySelectorAll<HTMLParagraphElement>(':scope > p');
    if (paragraphs.length !== 1) {
      return;
    }
    const p = paragraphs[0];
    if (!p) {
      return;
    }
    const plainLen = cleanText(p.textContent).length;
    const h4Text = cleanText(stage.querySelector('h4')?.textContent);
    if (plainLen <= 320 && !/choose your next legendary hunt/i.test(h4Text)) {
      return;
    }
    const origHtml = p.innerHTML.trim();
    const sentences = splitStageHtmlSentences(origHtml);
    if (sentences.length < 3) {
      return;
    }

    const doc = stage.ownerDocument;
    const grid = doc.createElement('div');
    grid.className = 'v2-stage-grid';
    grid.dataset['i18nStageGrid'] = origHtml;
    const isOdd = sentences.length % 2 === 1;
    grid.innerHTML = sentences
      .map((sentHtml, idx) => {
        const num = String(idx + 1).padStart(2, '0');
        const spanCls = isOdd && idx === sentences.length - 1 ? ' is-span' : '';
        return (
          `<div class="v2-stage-item${spanCls}">` +
          `<span class="v2-stage-idx" aria-hidden="true">${num}</span>` +
          `<span class="v2-stage-txt">${sentHtml}</span>` +
          '</div>'
        );
      })
      .join('');
    p.replaceWith(grid);
    stage.classList.add('is-v2-stage-grid');
    stage.dataset['v2Stage'] = '1';
  });
}

function replaceInlineArrowsWithChevron(el: HTMLElement): void {
  if (el.dataset['v2ArrowClean'] === '1') {
    return;
  }
  const textNodes: Array<Text> = [];
  const stack: Array<Node> = [el];
  while (stack.length > 0) {
    const node = stack.pop();
    if (!node) {
      continue;
    }
    if (node.nodeType === 3) {
      if (node.nodeValue && /[\u2192\u279c]/.test(node.nodeValue)) {
        textNodes.push(node as Text);
      }
      continue;
    }
    if (isElement(node) && node.matches('svg, script, style, code')) {
      continue;
    }
    for (let i = node.childNodes.length - 1; i >= 0; i -= 1) {
      const child = node.childNodes[i];
      if (child) {
        stack.push(child);
      }
    }
  }
  if (textNodes.length === 0) {
    el.dataset['v2ArrowClean'] = '1';
    return;
  }
  const doc = el.ownerDocument;
  for (const textNode of textNodes) {
    const raw = textNode.nodeValue ?? '';
    const parts = raw.split(/\s*[\u2192\u279c]\s*/);
    if (parts.length < 2) {
      continue;
    }
    const frag = doc.createDocumentFragment();
    parts.forEach((part, idx) => {
      if (idx > 0) {
        const tmp = doc.createElement('span');
        tmp.innerHTML = INLINE_CHEVRON_RIGHT_HTML;
        const iconNode = tmp.firstElementChild;
        if (iconNode) {
          frag.append(iconNode);
        }
      }
      if (part) {
        frag.append(doc.createTextNode(part));
      }
    });
    textNode.replaceWith(frag);
  }
  el.dataset['v2ArrowClean'] = '1';
}

function upgradeWalkthroughDisclosuresAndArrows(root: ParentNode): void {
  collectNodes<HTMLElement>(root, 'details.wii-box').forEach((box) => {
    box.classList.add('v2-wii-box');
    const summary = box.querySelector<HTMLElement>(':scope > summary');
    if (summary && summary.dataset['v2WiiSum'] !== '1') {
      summary.dataset['v2WiiSum'] = '1';
      for (const node of summary.childNodes) {
        if (node.nodeType === 3 && node.nodeValue) {
          const cleaned = node.nodeValue
            .replaceAll(MB_EMOJI_RE, '')
            .replaceAll(/[\u25b8\u25be\u25b6\u25bc]\s*/g, '')
            .replace(/^\s+/, '');
          if (cleaned !== node.nodeValue) {
            node.nodeValue = cleaned;
          }
        }
      }
    }
  });

  collectNodes<HTMLElement>(root, '.ven-desc, .wt-sec-card, .wii-box, .ki-tip-card, .sec-card, .sec-trig').forEach(
    (el) => {
      replaceInlineArrowsWithChevron(el);
    },
  );
}

/** Upgrades Walkthrough specimen plates, mini-bosses, dense stages, marts, and checklists to Editorial V2. */
export function upgradeWalkthroughExtrasV2(root: ParentNode, ctx?: EditorialHydrationContext): void {
  if (!root || typeof root.querySelectorAll !== 'function') {
    return;
  }
  upgradeGiftAndStaticPlates(root);
  upgradeAppendixTradeCards(root);
  upgradeMiniBossPlates(root, ctx);
  upgradeWalkthroughStagesV2(root);
  upgradePokemartBoxesV2(root);
  upgradeStandaloneAreasAndTrainers(root);
  upgradeChapterChecklistsAndStoryBeats(root);
  upgradeWalkthroughDisclosuresAndArrows(root);
}
