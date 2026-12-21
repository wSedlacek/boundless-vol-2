import { TCOL, TYPE_EFF, TYPES } from '../assets';
import {
  DEX,
  DEX_BY_DEXNUM,
  DEX_BY_I,
  DEX_BY_NAME,
  DEX_IDX,
  MOVES,
  ensureCoreLoaded,
  ensureTrMonsLoaded,
  getTrainerMons,
  onDexIdxReady,
  onDexReady,
} from '../data';
import { isElement, isHtmlElement } from '../dom-guards';
import { formatGenderBadgeHtml } from '../profile/battle-wire';
import { computeMonDefense } from '../trainer-dossier';
import { countTrackerCompletion } from './tracker';
import { resolveEventAnchorTracker } from './pin-tracker';

export interface AtlasKeyNodeLike {
  readonly nodeType: number;
  nodeValue: string | null;
  readonly childNodes: ArrayLike<AtlasKeyNodeLike>;
  readonly previousSibling: AtlasKeyNodeLike | null;
  readonly nextSibling: AtlasKeyNodeLike | null;
  textContent: string | null;
  remove(): void;
}

export interface AtlasKeyElementLike extends AtlasKeyNodeLike {
  readonly childElementCount: number;
  readonly parentElement: AtlasKeyElementLike | null;
  innerHTML: string;
  readonly classList: {
    add(...tokens: Array<string>): void;
  };
  matches(selector: string): boolean;
  closest(selector: string): AtlasKeyElementLike | null;
  querySelector(selector: string): AtlasKeyElementLike | null;
  querySelectorAll(selector: string): ArrayLike<AtlasKeyElementLike>;
}

function isAtlasKeyElement(node: AtlasKeyNodeLike): node is AtlasKeyElementLike {
  return node.nodeType === 1 && 'matches' in node;
}

function isLiveHtmlElement(el: HTMLElement | AtlasKeyElementLike): el is HTMLElement {
  return 'isConnected' in el && isHtmlElement(el);
}

function stripInlineKeyEmojis(root: AtlasKeyElementLike): void {
  const stack: Array<AtlasKeyNodeLike> = [root];
  while (stack.length > 0) {
    const node = stack.pop();
    if (!node) {
      continue;
    }
    if (node.nodeType === 3) {
      const val = node.nodeValue;
      if (val && (val.includes('🚪') || val.includes('🎁'))) {
        node.nodeValue = val.replaceAll(/[🚪🎁]\uFE0F?\s*/gu, '').replaceAll(/\s{2,}/g, ' ');
      }
      continue;
    }
    if (isAtlasKeyElement(node) && node.matches('.ak-code, button, svg, script, style')) {
      continue;
    }
    for (let i = node.childNodes.length - 1; i >= 0; i -= 1) {
      const child = node.childNodes[i];
      if (child) {
        stack.push(child);
      }
    }
  }
}

type MoveEntryLike =
  | readonly [string, number, ...ReadonlyArray<unknown>]
  | { readonly t?: number; readonly 0?: string; readonly 1?: number; readonly 2?: number; readonly 3?: number };

interface ResolvedMoveMeta {
  readonly typeIdx: number | null;
  readonly color: string | null;
  readonly cat: number | null;
  readonly bp: number | null;
}

interface DexEntryLike {
  readonly t?: ReadonlyArray<number>;
  readonly bs?: ReadonlyArray<number>;
  readonly s?: string;
  readonly i?: number;
  readonly d?: number;
}

interface RuntimeProfileDepsLike {
  readonly MOVES?: Readonly<Record<string | number, MoveEntryLike | undefined>>;
  readonly DEX?: ReadonlyArray<DexEntryLike>;
  readonly DEX_BY_DEXNUM?: Readonly<Record<string | number, DexEntryLike | ReadonlyArray<DexEntryLike> | undefined>>;
  readonly DEX_BY_I?: Readonly<Record<string | number, DexEntryLike | undefined>>;
  readonly DEX_BY_NAME?: Readonly<Record<string, number | undefined>>;
}

interface GuideGlobalLike {
  __bb2GetProfileDeps?: () => RuntimeProfileDepsLike | undefined;
}

const TYPE_INDEX_BY_SLUG: Readonly<Record<string, number>> = Object.fromEntries(
  TYPES.map((name, idx) => [name.toLowerCase(), idx]),
);

const moveNameLookupCache = new WeakMap<object, { size: number; map: Map<string, MoveEntryLike> }>();
let deferredRefreshScheduled = false;

function normalizeMoveName(raw: string): string {
  return raw
    .trim()
    .toLowerCase()
    .replaceAll(/[^a-z0-9]+/g, '');
}

function getRuntimeDeps(): RuntimeProfileDepsLike {
  const g = globalThis as typeof globalThis & GuideGlobalLike;
  if (typeof g.__bb2GetProfileDeps === 'function') {
    try {
      const deps = g.__bb2GetProfileDeps();
      if (deps) {
        return deps;
      }
    } catch {
      // Fall through to module registries.
    }
  }
  return {
    MOVES,
    DEX,
    DEX_BY_I,
    DEX_BY_DEXNUM,
    DEX_BY_NAME,
  };
}

function extractMoveTypeIndex(entry: MoveEntryLike | undefined): number | null {
  if (!entry) {
    return null;
  }
  if (Array.isArray(entry)) {
    return typeof entry[1] === 'number' ? entry[1] : null;
  }
  if ('t' in entry && typeof entry.t === 'number') {
    return entry.t;
  }
  return typeof entry[1] === 'number' ? entry[1] : null;
}

function extractMoveCat(entry: MoveEntryLike | undefined): number | null {
  if (!entry) {
    return null;
  }
  const raw = Array.isArray(entry) ? entry[2] : entry[2];
  return typeof raw === 'number' ? raw : null;
}

function extractMoveBp(entry: MoveEntryLike | undefined): number | null {
  if (!entry) {
    return null;
  }
  const raw = Array.isArray(entry) ? entry[3] : entry[3];
  return typeof raw === 'number' ? raw : null;
}

function getMoveNameIndex(
  movesObj: Readonly<Record<string | number, MoveEntryLike | undefined>>,
): Map<string, MoveEntryLike> {
  const keys = Object.keys(movesObj);
  const cached = moveNameLookupCache.get(movesObj);
  if (cached && cached.size === keys.length) {
    return cached.map;
  }
  const map = new Map<string, MoveEntryLike>();
  for (const key of keys) {
    const entry = movesObj[key];
    if (!entry) {
      continue;
    }
    const nameRaw = Array.isArray(entry) ? entry[0] : entry[0];
    if (typeof nameRaw === 'string' && nameRaw) {
      map.set(normalizeMoveName(nameRaw), entry);
    }
  }
  moveNameLookupCache.set(movesObj, { size: keys.length, map });
  return map;
}

function resolveMoveMeta(
  moveIdRaw: string,
  moveNameRaw: string,
  mvTypeSlug: string,
  deps: RuntimeProfileDepsLike | undefined,
): ResolvedMoveMeta {
  let typeIdx: number | null = null;
  if (mvTypeSlug) {
    const ti = TYPE_INDEX_BY_SLUG[mvTypeSlug.trim().toLowerCase()];
    if (typeof ti === 'number') {
      typeIdx = ti;
    }
  }
  let entry: MoveEntryLike | undefined;
  const movesObj = deps?.MOVES;
  if (movesObj) {
    if (moveIdRaw) {
      entry = movesObj[moveIdRaw] ?? movesObj[Number(moveIdRaw)];
    }
    if (!entry && moveNameRaw) {
      const norm = normalizeMoveName(moveNameRaw);
      if (norm) {
        entry = getMoveNameIndex(movesObj).get(norm);
      }
    }
  }
  if (typeIdx === null) {
    typeIdx = extractMoveTypeIndex(entry);
  }
  const color = typeIdx !== null ? (TCOL[typeIdx] ?? null) : null;
  return {
    typeIdx,
    color,
    cat: extractMoveCat(entry),
    bp: extractMoveBp(entry),
  };
}

function resolveDexEntry(
  monSpriteKey: string,
  monName: string,
  deps: RuntimeProfileDepsLike | undefined,
): DexEntryLike | null {
  const dexRaw = monSpriteKey.split('_')[0] || '';
  const dexNum = Number.parseInt(dexRaw, 10);

  if (Number.isFinite(dexNum) && deps) {
    const byI = deps.DEX_BY_I?.[dexNum];
    if (byI && (!monSpriteKey || !byI.s || byI.s === monSpriteKey)) {
      return byI;
    }
    const byDex = deps.DEX_BY_DEXNUM?.[dexNum];
    if (Array.isArray(byDex)) {
      const list = byDex as ReadonlyArray<DexEntryLike>;
      const exact = monSpriteKey ? list.find((e) => e.s === monSpriteKey) : undefined;
      const hit = exact ?? list[0];
      if (hit) {
        return hit;
      }
    } else if (byDex && typeof byDex === 'object' && ('t' in byDex || 'bs' in byDex)) {
      return byDex;
    }
    if (byI) {
      return byI;
    }
  }

  const lowerName = monName.trim().toLowerCase();
  if (lowerName && deps?.DEX_BY_NAME) {
    const nameIdx = deps.DEX_BY_NAME[lowerName];
    if (typeof nameIdx === 'number') {
      const byNameEntry = deps.DEX_BY_I?.[nameIdx];
      if (byNameEntry) {
        return byNameEntry;
      }
    }
  }

  const listSources: ReadonlyArray<ReadonlyArray<DexEntryLike> | undefined> = [deps?.DEX, DEX_IDX];
  for (const list of listSources) {
    if (!list || list.length === 0) {
      continue;
    }
    if (monSpriteKey) {
      const bySprite = list.find((e) => e.s === monSpriteKey);
      if (bySprite) {
        return bySprite;
      }
    }
    if (Number.isFinite(dexNum)) {
      const byNum = list.find((e) => e.i === dexNum || e.d === dexNum);
      if (byNum) {
        return byNum;
      }
    }
  }

  return null;
}

function resolveMonTypes(
  monSpriteKey: string,
  monName: string,
  deps: RuntimeProfileDepsLike | undefined,
): ReadonlyArray<number> {
  const hit = resolveDexEntry(monSpriteKey, monName, deps);
  return hit?.t && hit.t.length > 0 ? hit.t : [];
}

const RT_STAT_LABELS = ['HP', 'ATK', 'DEF', 'SPA', 'SPD', 'SPE'] as const;

interface MonStatSummary {
  readonly computed: boolean;
  readonly stats: readonly [number, number, number, number, number, number];
  readonly pi: number;
  readonly mi: number;
}

function resolveMonStatSummary(mon: HTMLElement, deps: RuntimeProfileDepsLike | undefined): MonStatSummary | null {
  const trMonKey = mon.dataset['trmon'] || '';
  if (trMonKey) {
    const trMons = getTrainerMons();
    const rec = Object.hasOwn(trMons, trMonKey) ? trMons[trMonKey] : undefined;
    const st = rec?.st;
    if (st && st.length >= 6 && st.every((v) => typeof v === 'number' && Number.isFinite(v) && v > 0)) {
      return {
        computed: true,
        stats: [st[0] ?? 0, st[1] ?? 0, st[2] ?? 0, st[3] ?? 0, st[4] ?? 0, st[5] ?? 0],
        pi: typeof rec?.pi === 'number' ? rec.pi : -1,
        mi: typeof rec?.mi === 'number' ? rec.mi : -1,
      };
    }
  }

  const sprKey = mon.querySelector<HTMLElement>('img.rt-spr')?.dataset['mon'] || '';
  const monTop = mon.querySelector<HTMLElement>('.rt-mon-top');
  const monName = monTop?.querySelector('b')?.textContent?.trim() || '';
  const dexHit = resolveDexEntry(sprKey, monName, deps);
  const bs = dexHit?.bs;
  if (bs && bs.length >= 6 && bs.every((v) => typeof v === 'number' && Number.isFinite(v) && v > 0)) {
    return {
      computed: false,
      stats: [bs[0] ?? 0, bs[1] ?? 0, bs[2] ?? 0, bs[3] ?? 0, bs[4] ?? 0, bs[5] ?? 0],
      pi: -1,
      mi: -1,
    };
  }
  return null;
}

function injectMonStatStrip(mon: HTMLElement, doc: Document, deps: RuntimeProfileDepsLike | undefined): boolean {
  const summary = resolveMonStatSummary(mon, deps);
  if (!summary) {
    return false;
  }
  const existing = mon.querySelector<HTMLElement>('.v2-rt-stats');
  if (existing && existing.dataset['v2Computed'] === '1') {
    return true;
  }

  const strip = existing ?? doc.createElement('div');
  strip.className = 'v2-mc-stats v2-rt-stats';
  strip.dataset['v2Computed'] = summary.computed ? '1' : '0';

  const trMonKey = mon.dataset['trmon'] || '';
  if (trMonKey) {
    strip.dataset['stTmk'] = trMonKey;
  }

  let maxThreatStat = 0;
  for (let si = 1; si < 6; si += 1) {
    const sv = summary.stats[si] ?? 0;
    if (sv > maxThreatStat) {
      maxThreatStat = sv;
    }
  }

  const frag = doc.createDocumentFragment();
  for (let i = 0; i < 6; i += 1) {
    const lbl = RT_STAT_LABELS[i] ?? 'HP';
    const val = summary.stats[i] ?? 0;
    const isUp = summary.computed && i > 0 && summary.pi === i;
    const isDn = summary.computed && i > 0 && summary.mi === i && summary.mi !== summary.pi;
    const isPeak = i > 0 && maxThreatStat > 0 && val >= maxThreatStat;
    const cell = doc.createElement('div');
    const modCls = isUp ? ' up' : isDn ? ' dn' : '';
    const peakCls = isPeak
      ? modCls
        ? ' border-t-2 border-t-primary/70'
        : ' border-t-2 border-t-primary/70 bg-surface-elevated/60'
      : ' border-t-2 border-t-transparent';
    cell.className = `v2-st${modCls}${peakCls}`;
    if (isPeak) {
      cell.title = `${lbl} ${val} (${summary.computed ? 'primary stat' : 'base stat'})`;
    }
    const lblEl = doc.createElement('span');
    lblEl.textContent = lbl;
    const valEl = doc.createElement('strong');
    valEl.textContent = val > 0 ? String(val) : '-';
    cell.append(lblEl, valEl);
    frag.append(cell);
  }
  strip.replaceChildren(frag);

  if (!existing) {
    const weakEl = mon.querySelector<HTMLElement>('.v2-rt-weak');
    const idCol = mon.querySelector<HTMLElement>('.v2-rt-id-col');
    if (weakEl && weakEl.parentElement) {
      weakEl.before(strip);
    } else if (idCol) {
      idCol.append(strip);
    } else {
      const monTop = mon.querySelector<HTMLElement>('.rt-mon-top');
      monTop?.after(strip);
    }
  }
  return summary.computed;
}

function runDeferredTrainerRefresh(): void {
  if (typeof document !== 'undefined') {
    refreshRouteTrainerMovesV2(document);
  }
}

function scheduleDeferredTrainerRefresh(): void {
  if (deferredRefreshScheduled || typeof document === 'undefined') {
    return;
  }
  const g = globalThis as typeof globalThis & GuideGlobalLike;
  if (typeof g.__bb2GetProfileDeps !== 'function') {
    return;
  }
  deferredRefreshScheduled = true;
  onDexIdxReady(runDeferredTrainerRefresh);
  onDexReady(runDeferredTrainerRefresh);
  ensureCoreLoaded()
    .then(runDeferredTrainerRefresh)
    .catch(() => {});
  ensureTrMonsLoaded()
    .then(runDeferredTrainerRefresh)
    .catch(() => {});
}

function resolveRegionLabel(spread: HTMLElement): string {
  const secId = spread.closest<HTMLElement>('section.chapter')?.id || '';
  const match = /^ch-(\d+)$/.exec(secId);
  if (match?.[1]) {
    const num = Number.parseInt(match[1], 10);
    return num >= 11 ? 'JOHTO' : 'UNOVA';
  }
  return 'ATLAS';
}

function resolveFolioIndex(spread: HTMLElement): string {
  const parent = spread.closest<HTMLElement>('section.chapter, section.appendix');
  if (parent) {
    const spreads = [...parent.querySelectorAll<HTMLElement>('.route-spread')];
    const idx = spreads.indexOf(spread);
    if (idx >= 0) {
      return String(idx + 1).padStart(2, '0');
    }
  }
  const zid = spread.dataset['zid'];
  return zid ? zid.slice(-2).padStart(2, '0') : '01';
}

function parseEncounterRatePercent(text: string | null | undefined): number {
  const m = /(\d+(?:\.\d+)?)\s*%/.exec(text || '');
  if (!m?.[1]) {
    return 20;
  }
  const rate = Number.parseFloat(m[1]);
  if (!Number.isFinite(rate) || rate <= 0) {
    return 12;
  }
  return Math.max(12, Math.min(100, Math.round(rate * 2)));
}

function syncRowCompletionState(spread: HTMLElement): { done: number; total: number } {
  return countTrackerCompletion(spread, { syncRowClasses: true });
}

const HEADER_EXITS_ARROW_SVG =
  '<svg class="size-3 shrink-0 text-muted-foreground" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 3.5 13.5 6 11 8.5"/><path d="M13.5 6H2.5"/><path d="M5 12.5 2.5 10 5 7.5"/><path d="M2.5 10h11"/></svg>';

const RIGHT_ARROW_SVG =
  '<svg class="size-3 shrink-0" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3.5 8h9"/><path d="M9 4.5 12.5 8 9 11.5"/></svg>';
const LEFT_ARROW_SVG =
  '<svg class="size-3 shrink-0" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12.5 8h-9"/><path d="M7 4.5 3.5 8 7 11.5"/></svg>';
const UP_ARROW_SVG =
  '<svg class="size-3 shrink-0" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 12.5v-9"/><path d="M4.5 7 8 3.5 11.5 7"/></svg>';
const DOWN_ARROW_SVG =
  '<svg class="size-3 shrink-0" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 3.5v9"/><path d="M4.5 9 8 12.5 11.5 9"/></svg>';

const CODE_ARROW_RIGHT_RE = /^(?:[\u2192\u279c\u2197\u2198\u21d2]|->)$/u;
const CODE_ARROW_LEFT_RE = /^[\u2190\u2199\u2196]$/u;
const CODE_ARROW_UP_RE = /^\u2191$/u;
const CODE_ARROW_DOWN_RE = /^\u2193$/u;
const CODE_ARROW_BIDI_RE = /^[\u21c4\u2194]$/u;

function resolveCodeArrowSvg(raw: string): string | undefined {
  if (CODE_ARROW_RIGHT_RE.test(raw)) {
    return RIGHT_ARROW_SVG;
  }
  if (CODE_ARROW_LEFT_RE.test(raw)) {
    return LEFT_ARROW_SVG;
  }
  if (CODE_ARROW_UP_RE.test(raw)) {
    return UP_ARROW_SVG;
  }
  if (CODE_ARROW_DOWN_RE.test(raw)) {
    return DOWN_ARROW_SVG;
  }
  if (CODE_ARROW_BIDI_RE.test(raw)) {
    return HEADER_EXITS_ARROW_SVG;
  }
  return undefined;
}

const UNICODE_ARROW_ANY_RE = /[\u2190-\u2199\u21c4\u21d0-\u21d4\u2794\u279c-\u27a4]/gu;
const UNICODE_BIDI_ARROW_RE = /\s*[\u2194\u21c4\u21d4]\s*/gu;

function stripTextArrows(raw: string): string {
  return raw
    .replaceAll(UNICODE_BIDI_ARROW_RE, ' · ')
    .replaceAll(UNICODE_ARROW_ANY_RE, '')
    .replaceAll(/(?:^|\s)->(?:\s|$)/g, ' ')
    .replaceAll('\u246d', '♂')
    .replaceAll('\u246e', '♀')
    .replaceAll(/\s{2,}/g, ' ');
}

function normalizeAtlasLabel(raw: string): string {
  return raw.replaceAll('\u00a0', ' ').replaceAll(/\s+/g, ' ').trim().toLowerCase();
}

function cleanAbilityScope(scope: HTMLElement, doc: Document): void {
  const nodes = [...scope.childNodes];
  for (const node of nodes) {
    if (node.nodeType === 3 && node.nodeValue) {
      let val = node.nodeValue
        .replace(/^\s*\[\s*/, '')
        .replace(/\s*\]\s*(?=@|$)/, '')
        .replace(/^\s*\]\s*/, '');
      if (val.includes('@')) {
        const atIdx = val.indexOf('@');
        const beforeAt = val.slice(0, atIdx).trim();
        const afterAt = val.slice(atIdx + 1).trim();
        if (afterAt) {
          if (beforeAt) {
            node.nodeValue = beforeAt;
          } else {
            node.remove();
          }
          const itemSpan = doc.createElement('span');
          itemSpan.className = 'v2-rt-item';
          itemSpan.textContent = afterAt;
          if (node.parentNode === scope) {
            node.after(itemSpan);
          } else {
            scope.append(itemSpan);
          }
          continue;
        }
        val = beforeAt;
      }
      const trimmed = val.trim();
      if (trimmed) {
        node.nodeValue = trimmed;
      } else {
        node.remove();
      }
      continue;
    }
    if (isHtmlElement(node)) {
      if (node.matches('[data-item-link]')) {
        node.classList.add('v2-rt-item');
      } else if (node.matches('.route-standard, .route-challenge')) {
        cleanAbilityScope(node, doc);
      }
    }
  }
}

function stripAbilityBrackets(mon: HTMLElement): void {
  const abEl = mon.querySelector<HTMLElement>('.rt-ab');
  if (!abEl || abEl.dataset['v2AbClean'] === '1') {
    return;
  }
  abEl.dataset['v2AbClean'] = '1';
  cleanAbilityScope(abEl, mon.ownerDocument);
}

function cleanAtlasHeaderArrows(hdr: HTMLElement): void {
  hdr.classList.add('v2-band-hdr', 'v2-mono');
  let hadArrow = false;
  for (const child of hdr.childNodes) {
    if (child.nodeType !== 3 || !child.nodeValue) {
      continue;
    }
    const raw = child.nodeValue;
    const cleaned = stripTextArrows(raw).replace(/^\s+/, '');
    if (cleaned !== raw) {
      hadArrow = true;
      child.nodeValue = cleaned;
    }
  }
  if (hadArrow && !hdr.querySelector('svg')) {
    hdr.insertAdjacentHTML('afterbegin', HEADER_EXITS_ARROW_SVG);
  }
}

function cleanAtlasSubText(akSub: AtlasKeyElementLike): void {
  akSub.classList.add('v2-ir-loc');
  if (akSub.childElementCount !== 0 || !akSub.textContent) {
    return;
  }
  const raw = akSub.textContent;
  const cleaned = stripTextArrows(raw)
    .replace(/^\s*Jump to\s+/i, '')
    .replaceAll(/\s*\u2014\s*/g, ' · ')
    .replace(/\s*·\s*Open map\s*$/i, '')
    .replace(/\.{3}\s*$/, '.')
    .replaceAll(/(?:\s*·\s*){2,}/g, ' · ')
    .replaceAll(/^\s*·\s*|\s*·\s*$/g, '')
    .replaceAll(/\s{2,}/g, ' ')
    .trim();
  if (cleaned !== raw) {
    akSub.textContent = cleaned;
  }
}

function cleanAtlasGateButton(btn: AtlasKeyElementLike): void {
  btn.classList.add('v2-gl-inside', 'v2-gate-in-btn', 'shrink-0', 'whitespace-nowrap', 'h-6', 'px-2', 'text-[10px]');
  if (isLiveHtmlElement(btn)) {
    btn.classList.remove('min-h-9');
  }
  if (btn.childElementCount === 0 && btn.textContent) {
    const cleaned = stripTextArrows(btn.textContent).trim();
    if (cleaned !== btn.textContent) {
      btn.textContent = cleaned;
    }
  }
}

function stripAllRowTextArrows(row: AtlasKeyElementLike): void {
  const stack: Array<AtlasKeyNodeLike> = [row];
  while (stack.length > 0) {
    const node = stack.pop();
    if (!node) {
      continue;
    }
    if (node.nodeType === 3) {
      const val = node.nodeValue;
      if (val) {
        const cleaned = stripTextArrows(val);
        const finalVal = node.previousSibling ? cleaned : cleaned.replace(/^\s+/, '');
        const trimmedEnd = node.nextSibling ? finalVal : finalVal.replace(/\s+$/, '');
        if (trimmedEnd !== val) {
          node.nodeValue = trimmedEnd;
        }
      }
      continue;
    }
    if (isAtlasKeyElement(node) && node.matches('.ak-code, svg, script, style')) {
      continue;
    }
    for (let i = node.childNodes.length - 1; i >= 0; i -= 1) {
      const child = node.childNodes[i];
      if (child) {
        stack.push(child);
      }
    }
  }
}

function extractAtlasRowTitle(row: AtlasKeyElementLike): string {
  const explicit = row.querySelector('.ak-link > b, .ak-jump > b, .v2-ir-head > b, :scope > div > b, .ak-link');
  if (explicit) {
    return normalizeAtlasLabel(explicit.textContent || '');
  }
  const textDiv = row.querySelector(':scope > div');
  if (!textDiv) {
    return '';
  }
  let buf = '';
  for (let i = 0; i < textDiv.childNodes.length; i += 1) {
    const child = textDiv.childNodes[i];
    if (!child || (isAtlasKeyElement(child) && child.matches('.ak-sub, .v2-ir-loc'))) {
      continue;
    }
    buf += child.textContent || '';
  }
  return normalizeAtlasLabel(buf);
}

function wrapInlineKeyIcon(textDiv: HTMLElement, iconEl: HTMLElement | null): void {
  if (iconEl && iconEl.parentElement && iconEl.parentElement !== textDiv) {
    iconEl.style.removeProperty('margin-right');
    textDiv.prepend(iconEl);
  }
  const existingHead = textDiv.querySelector<HTMLElement>(':scope > .v2-ir-head, :scope > .ak-link > .v2-ir-head');
  if (existingHead) {
    if (iconEl && !existingHead.contains(iconEl)) {
      iconEl.style.removeProperty('margin-right');
      existingHead.prepend(iconEl);
    }
    return;
  }
  const ic =
    iconEl ?? textDiv.querySelector<HTMLElement>(':scope > img.ak-ic, :scope > img.ak-ico, :scope > img.it-ico');
  if (!ic) {
    return;
  }
  ic.style.removeProperty('margin-right');
  const head = textDiv.ownerDocument.createElement('span');
  head.className = 'v2-ir-head';
  const toMove: Array<Node> = [];
  for (const child of textDiv.childNodes) {
    if (isElement(child) && child.matches('.ak-sub, .v2-ir-loc')) {
      break;
    }
    toMove.push(child);
  }
  if (toMove.length > 0) {
    textDiv.prepend(head);
    for (const node of toMove) {
      head.append(node);
    }
  }
}

export function polishAtlasKeyRow(row: HTMLElement | AtlasKeyElementLike, restructureItemRow: boolean): void {
  stripInlineKeyEmojis(row);
  const codeElRef = row.querySelector('.ak-code');
  if (codeElRef) {
    codeElRef.classList.add('v2-code-pill', 'v2-mono');
    const rawCode = (codeElRef.textContent || '').trim();
    const arrowSvg = resolveCodeArrowSvg(rawCode);
    if (arrowSvg) {
      codeElRef.innerHTML = arrowSvg;
    }
  }
  stripAllRowTextArrows(row);
  const akSub = row.querySelector('.ak-sub');
  if (akSub) {
    cleanAtlasSubText(akSub);
    const subNorm = normalizeAtlasLabel(akSub.textContent || '');
    const titleNorm = extractAtlasRowTitle(row);
    const secHdrText = (row.closest('.ak-sec')?.querySelector('.ak-hdr')?.textContent || '').toUpperCase();
    if (
      !subNorm ||
      (titleNorm && subNorm === titleNorm) ||
      (subNorm === 'dowsing machine' && secHdrText.includes('DOWSING MACHINE'))
    ) {
      akSub.remove();
    }
  }

  const bundleEl = row.querySelector('.ak-bundle');
  const isMultiItem =
    Boolean(bundleEl) ||
    Boolean(row.textContent?.includes('Multi-item spot')) ||
    row.querySelectorAll('[data-item-link], img.ak-ic, img.ak-ico').length >= 3;
  if (isMultiItem) {
    row.classList.add('is-multi-item');
    if (bundleEl) {
      const sepNodes: Array<AtlasKeyNodeLike> = [];
      for (let i = 0; i < bundleEl.childNodes.length; i += 1) {
        const child = bundleEl.childNodes[i];
        if (child && child.nodeType === 3 && /^\s*[·•]\s*$/.test(child.nodeValue || '')) {
          sepNodes.push(child);
        }
      }
      for (const sep of sepNodes) {
        sep.remove();
      }
    }
  }

  const gateBtn = row.querySelector('.ak-gate-btn, .ak-interior-btn');
  if (gateBtn) {
    row.classList.add('v2-gate-row', 'flex', 'items-center', 'justify-between', 'gap-2.5', 'flex-nowrap');
    cleanAtlasGateButton(gateBtn);
    if (isLiveHtmlElement(row)) {
      const gateTextDiv = row.querySelector<HTMLElement>(':scope > div');
      if (gateTextDiv) {
        gateTextDiv.classList.add('min-w-0', 'flex-1');
      }
    }
  } else if (isLiveHtmlElement(row)) {
    const cb = row.querySelector<HTMLInputElement>(':scope > input.trk-cb');
    const codeEl = row.querySelector<HTMLElement>(':scope > .ak-code');
    const iconEl = row.querySelector<HTMLElement>(':scope > img.ak-ic, :scope > img.ak-ico, :scope > img.it-ico');
    const textDiv = row.querySelector<HTMLElement>(':scope > div');
    const akTxt = row.querySelector<HTMLElement>(':scope > .ak-txt');
    if (row.classList.contains('bt-item-row') || (cb && akTxt && !textDiv)) {
      row.classList.add('v2-hm-row', 'flex', 'items-center', 'gap-2.5', 'py-2', 'px-3', 'flex-nowrap');
      if (cb) {
        cb.classList.add('shrink-0');
        row.prepend(cb);
      }
      if (codeEl && codeEl.parentElement === row) {
        codeEl.classList.add('shrink-0');
        if (cb) {
          cb.after(codeEl);
        }
      }
      if (akTxt) {
        akTxt.classList.add('inline-flex', 'items-center', 'flex-nowrap', 'gap-1.5', 'min-w-0', 'flex-1');
        akTxt.querySelectorAll<HTMLElement>('img.it-ic, img.ak-ic, img.ak-ico').forEach((img) => {
          img.classList.add('size-5', 'shrink-0', 'object-contain', 'ed-pixel-sprite');
        });
        const hmTag = akTxt.querySelector<HTMLElement>('.bt-hm-tag');
        if (hmTag) {
          hmTag.classList.add('ml-auto', 'shrink-0', 'whitespace-nowrap');
        }
      }
    } else if (restructureItemRow && cb && textDiv) {
      row.classList.add('v2-item-row');
      textDiv.classList.add('v2-ir-name');
      if (!isMultiItem) {
        wrapInlineKeyIcon(textDiv, iconEl);
      }
      row.prepend(cb);
      if (codeEl && codeEl.parentElement === row) {
        row.append(codeEl);
      }
    } else if (textDiv && !isMultiItem) {
      textDiv.classList.add('v2-ir-name');
      if (iconEl || textDiv.querySelector(':scope > img.ak-ic, :scope > img.ak-ico, :scope > img.it-ico')) {
        wrapInlineKeyIcon(textDiv, iconEl);
      }
    }
  }
}

function observeAtlasGateUpgrades(atlasKey: HTMLElement): void {
  if (atlasKey.dataset['v2GateObs'] === '1' || typeof MutationObserver === 'undefined') {
    return;
  }
  atlasKey.dataset['v2GateObs'] = '1';
  let polishing = false;
  const observer = new MutationObserver((records) => {
    if (polishing) {
      return;
    }
    const dirtyRows = new Set<HTMLElement>();
    for (const rec of records) {
      if (isElement(rec.target)) {
        const row = rec.target.closest<HTMLElement>('.ak-row');
        if (row) {
          dirtyRows.add(row);
        }
      }
      for (const added of rec.addedNodes) {
        if (isElement(added)) {
          const row = added.closest<HTMLElement>('.ak-row');
          if (row) {
            dirtyRows.add(row);
          }
        }
      }
    }
    if (dirtyRows.size === 0) {
      return;
    }
    polishing = true;
    try {
      for (const row of dirtyRows) {
        polishAtlasKeyRow(row, false);
      }
    } finally {
      polishing = false;
    }
  });
  observer.observe(atlasKey, { childList: true, subtree: true });
}

function resolveMonTypesForEl(mon: HTMLElement, deps: RuntimeProfileDepsLike | undefined): ReadonlyArray<number> {
  const sprKey = mon.querySelector<HTMLElement>('img.rt-spr')?.dataset['mon'] || '';
  const monTop = mon.querySelector<HTMLElement>('.rt-mon-top');
  const monName = monTop?.querySelector('b')?.textContent?.trim() || '';
  if (!sprKey && !monName) {
    return [];
  }
  return resolveMonTypes(sprKey, monName, deps);
}

function injectMonTypePills(
  mon: HTMLElement,
  doc: Document,
  deps: RuntimeProfileDepsLike | undefined,
  prefetchedTypes?: ReadonlyArray<number>,
): boolean {
  if (mon.querySelector('.v2-rt-types, .rt-types')) {
    return true;
  }
  const monTop = mon.querySelector<HTMLElement>('.rt-mon-top');
  const typesSlot = mon.querySelector<HTMLElement>('.v2-rt-types-slot');
  if (!monTop && !typesSlot) {
    return true;
  }
  const typeIds = prefetchedTypes ?? resolveMonTypesForEl(mon, deps);
  if (typeIds.length === 0) {
    return false;
  }
  const pillWrap = doc.createElement('span');
  pillWrap.className = 'v2-rt-types rt-types';
  for (const ti of typeIds) {
    const tName = TYPES[ti];
    if (!tName) {
      continue;
    }
    const pill = doc.createElement('i');
    pill.className = `t-img t-bg-${tName.toLowerCase()}`;
    pill.setAttribute('role', 'img');
    pill.setAttribute('aria-label', tName);
    pill.title = tName;
    pillWrap.append(pill);
  }
  if (pillWrap.childElementCount > 0) {
    if (typesSlot) {
      typesSlot.append(pillWrap);
    } else if (monTop) {
      const lvEl = monTop.querySelector('.rt-lv');
      if (lvEl) {
        lvEl.after(pillWrap);
      } else {
        const abEl = monTop.querySelector('.rt-ab');
        if (abEl) {
          abEl.before(pillWrap);
        } else {
          monTop.append(pillWrap);
        }
      }
    }
  }
  return true;
}

function injectMonWeakRow(mon: HTMLElement, doc: Document, typeIds: ReadonlyArray<number>): boolean {
  if (mon.querySelector('.v2-rt-weak')) {
    return true;
  }
  if (typeIds.length === 0) {
    return false;
  }
  const monTop = mon.querySelector<HTMLElement>('.rt-mon-top');
  if (!monTop) {
    return true;
  }
  const abLink = mon.querySelector<HTMLElement>('.rt-ab [data-ab-link]');
  const abText =
    abLink?.textContent?.trim() || mon.querySelector<HTMLElement>('.rt-ab')?.firstChild?.nodeValue?.trim() || '';
  const def = computeMonDefense(
    [...typeIds],
    abText,
    [...TYPES],
    TYPE_EFF.map((row) => [...row]),
  );
  if (def.weakAll.length === 0) {
    return true;
  }
  const sorted = [...def.weakAll].sort((a, b) => b.mult - a.mult);
  const weakRow = doc.createElement('div');
  weakRow.className = 'v2-rt-weak';
  const lbl = doc.createElement('span');
  lbl.className = 'v2-rt-wk-lbl v2-mono';
  lbl.textContent = 'WEAK';
  weakRow.append(lbl);
  for (const w of sorted) {
    const tName = TYPES[w.ti];
    if (!tName) {
      continue;
    }
    const is4x = w.mult >= 3.5;
    const chip = doc.createElement('span');
    chip.className = is4x ? 'v2-rt-wk-chip is-4x' : 'v2-rt-wk-chip';
    chip.title = `${tName}: ${w.mult}× damage taken`;
    const pill = doc.createElement('i');
    pill.className = `t-img t-bg-${tName.toLowerCase()}`;
    pill.setAttribute('role', 'img');
    pill.setAttribute('aria-label', tName);
    chip.append(pill);
    if (is4x) {
      const multEl = doc.createElement('b');
      multEl.className = 'v2-rt-wk-4x v2-mono';
      multEl.textContent = '4×';
      chip.append(multEl);
    }
    weakRow.append(chip);
  }
  const idCol = mon.querySelector<HTMLElement>('.v2-rt-id-col');
  if (idCol) {
    idCol.append(weakRow);
  } else {
    monTop.after(weakRow);
  }
  return true;
}

const CAT_TITLE: ReadonlyArray<string> = ['Status', 'Physical', 'Special'];

function paintMoveRowBar(
  row: HTMLElement,
  monTypeIds: ReadonlyArray<number>,
  deps: RuntimeProfileDepsLike | undefined,
): boolean {
  const bar = row.querySelector<HTMLElement>(':scope > .v2-tr-bar');
  if (!bar) {
    return true;
  }
  const mvEl = row.querySelector<HTMLElement>('[data-move-link], .rt-mv-chip, .v2-tr-mv-name');
  const moveId = mvEl?.dataset['moveLink'] || '';
  const mvType = mvEl?.dataset['mvType'] || '';
  const moveName = mvEl?.textContent?.trim() || row.textContent?.trim() || '';
  const meta = resolveMoveMeta(moveId, moveName, mvType, deps);
  if (meta.color && !bar.style.background && !bar.style.backgroundColor) {
    bar.style.background = meta.color;
  }
  const doc = row.ownerDocument;
  const isStab = meta.cat !== null && meta.cat !== 0 && meta.typeIdx !== null && monTypeIds.includes(meta.typeIdx);
  if (mvEl) {
    mvEl.classList.toggle('is-stab', isStab);
    if (isStab && !mvEl.title) {
      mvEl.title = '1.5× Same-Type Attack Bonus';
    }
  }
  if (meta.cat !== null && !row.querySelector(':scope > .cat-img, :scope > .v2-mv-cat')) {
    const catTitle = CAT_TITLE[meta.cat];
    if (catTitle) {
      const catEl = doc.createElement('i');
      catEl.className = `cat-img cat-bg-${meta.cat}`;
      catEl.setAttribute('role', 'img');
      catEl.setAttribute('aria-label', catTitle);
      catEl.title = catTitle;
      row.append(catEl);
    }
    const pwEl = doc.createElement('span');
    pwEl.className = 'v2-mv-pw';
    pwEl.textContent = meta.bp !== null && meta.bp > 1 ? String(meta.bp) : meta.bp === 1 ? 'Var' : '-';
    row.append(pwEl);
  }
  return Boolean(meta.color && meta.cat !== null);
}

function upgradeMoveListContainer(
  container: HTMLElement,
  doc: Document,
  monTypeIds: ReadonlyArray<number>,
  deps: RuntimeProfileDepsLike | undefined,
): boolean {
  if (container.dataset['v2Mvs'] === '1') {
    let allPainted = true;
    container.querySelectorAll<HTMLElement>(':scope > .v2-tr-mv').forEach((row) => {
      if (!paintMoveRowBar(row, monTypeIds, deps)) {
        allPainted = false;
      }
    });
    return allPainted;
  }

  const diffWraps = [...container.querySelectorAll<HTMLElement>(':scope > .route-standard, :scope > .route-challenge')];
  if (diffWraps.length > 0) {
    container.dataset['v2Mvs'] = '1';
    let allPainted = true;
    for (const wrap of diffWraps) {
      if (!upgradeMoveListContainer(wrap, doc, monTypeIds, deps)) {
        allPainted = false;
      }
    }
    return allPainted;
  }

  const moveSpans = [...container.querySelectorAll<HTMLElement>(':scope > [data-move-link], :scope > .rt-mv-chip')];
  if (moveSpans.length > 0) {
    container.dataset['v2Mvs'] = '1';
    container.classList.add('v2-tr-mvs');
    const frag = doc.createDocumentFragment();
    let allPainted = true;
    for (const mvSpan of moveSpans) {
      const row = doc.createElement('div');
      row.className = 'v2-tr-mv';
      const bar = doc.createElement('span');
      bar.className = 'v2-tr-bar';
      bar.setAttribute('aria-hidden', 'true');
      row.append(bar, mvSpan);
      if (!paintMoveRowBar(row, monTypeIds, deps)) {
        allPainted = false;
      }
      frag.append(row);
    }
    container.replaceChildren(frag);
    return allPainted;
  }

  const rawText = (container.textContent || '').trim();
  if (!rawText) {
    return true;
  }
  const parts: Array<string> = [];
  for (const rawPart of rawText.split(/\s*\/\s*/)) {
    const trimmed = rawPart.trim();
    if (trimmed) {
      parts.push(trimmed);
    }
  }
  if (parts.length === 0) {
    return true;
  }
  container.dataset['v2Mvs'] = '1';
  container.classList.add('v2-tr-mvs');
  const frag = doc.createDocumentFragment();
  let allPainted = true;
  for (const moveName of parts) {
    const row = doc.createElement('div');
    row.className = 'v2-tr-mv';
    const bar = doc.createElement('span');
    bar.className = 'v2-tr-bar';
    bar.setAttribute('aria-hidden', 'true');
    const nameSpan = doc.createElement('span');
    nameSpan.className = 'v2-tr-mv-name';
    nameSpan.textContent = moveName;
    row.append(bar, nameSpan);
    if (!paintMoveRowBar(row, monTypeIds, deps)) {
      allPainted = false;
    }
    frag.append(row);
  }
  container.replaceChildren(frag);
  return allPainted;
}

/**
 * Paints unpainted `.v2-tr-bar` move type bars and injects missing `.v2-rt-types`, `.v2-rt-weak`,
 * STAB stars, and move category/power badges on route and gym trainers once registries load.
 */
function ensureRouteMonGenderBadge(mon: HTMLElement, doc: Document): void {
  const mediaSlot = mon.querySelector<HTMLElement>('.v2-rt-media');
  if (mediaSlot) {
    if (mediaSlot.querySelector('.pf-g-badge')) {
      return;
    }
    const existing = mon.querySelector<HTMLElement>('.rt-mon-top .pf-g-badge');
    if (existing) {
      existing.className = `${existing.className} absolute bottom-[1px] right-[2px] text-[9px]! pointer-events-none`;
      mediaSlot.append(existing);
      return;
    }
  }
  const monTop = mon.querySelector<HTMLElement>('.rt-mon-top');
  if (mon.querySelector('.pf-g-badge')) {
    return;
  }
  const rawDom = mon.dataset['gender'];
  const tmk = mon.dataset['trmon'] || '';
  const gVal =
    rawDom === '0' || rawDom === '1' || rawDom === '2' ? Number(rawDom) : tmk ? getTrainerMons()[tmk]?.g : undefined;
  const html = formatGenderBadgeHtml(
    gVal,
    mediaSlot ? 'absolute bottom-[1px] right-[2px] text-[9px]! pointer-events-none' : 'shrink-0 text-[9px]! ml-0.5',
  );
  if (!html) {
    return;
  }
  const tpl = doc.createElement('template');
  tpl.innerHTML = html;
  const node = tpl.content.firstElementChild;
  if (!node) {
    return;
  }
  if (mediaSlot) {
    mediaSlot.append(node);
    return;
  }
  const nameBold = monTop?.querySelector<HTMLElement>(':scope > b');
  if (nameBold) {
    nameBold.after(node);
  }
}

export function refreshRouteTrainerMovesV2(
  root: ParentNode | null | undefined = typeof document !== 'undefined' ? document : undefined,
): void {
  if (!root || typeof root.querySelectorAll !== 'function') {
    return;
  }
  const deps = getRuntimeDeps();
  const mons: Array<HTMLElement> = [];
  if (isHtmlElement(root) && root.matches('.rt-mon')) {
    mons.push(root);
  }
  root.querySelectorAll<HTMLElement>('.rt-mon').forEach((mon) => {
    mons.push(mon);
  });

  for (const mon of mons) {
    const doc = mon.ownerDocument;
    stripAbilityBrackets(mon);
    ensureRouteMonGenderBadge(mon, doc);
    const monTypeIds = resolveMonTypesForEl(mon, deps);
    injectMonTypePills(mon, doc, deps, monTypeIds);
    injectMonStatStrip(mon, doc, deps);
    injectMonWeakRow(mon, doc, monTypeIds);
    mon.querySelectorAll<HTMLElement>('.v2-tr-mv').forEach((row) => {
      paintMoveRowBar(row, monTypeIds, deps);
    });
  }
}

/**
 * Synchronizes a V2 Route Cartographic Folio's header progress badge,
 * embedded 2px emerald progress bar, hide-done toggle state, row completion classes,
 * and deferred trainer move colors/type pills.
 */
export function syncRouteFolioProgressV2(spread: HTMLElement): void {
  const { done, total } = syncRowCompletionState(spread);
  const pct = total > 0 ? Math.round((done / total) * 100) : 0;

  const hdr = spread.querySelector<HTMLElement>(':scope > .rs-main-sec > .rs-hdr, :scope > .rs-hdr');
  if (!hdr) {
    return;
  }

  const badge = hdr.querySelector<HTMLElement>('[data-ed-route-prog]');
  if (badge) {
    badge.textContent = `${done} / ${total} DONE`;
    badge.classList.toggle('is-complete', total > 0 && done === total);
    badge.title = `${done} of ${total} checklist items completed in this route`;
  }

  const progLine = hdr.querySelector<HTMLElement>('[data-v2-rf-prog-line]');
  if (progLine) {
    progLine.style.width = `${pct}%`;
  }

  const hideBtn = hdr.querySelector<HTMLElement>('[data-ed-hide-done]');
  if (hideBtn) {
    hideBtn.remove();
  }
}

function upgradeFolioHeader(spread: HTMLElement, mainSec: HTMLElement, folioNum: string, region: string): void {
  const hdr = mainSec.querySelector<HTMLElement>(':scope > .rs-hdr');
  if (!hdr) {
    return;
  }
  const doc = spread.ownerDocument;
  hdr.classList.add('v2-rf-hdr');

  const hdrLeft = hdr.querySelector<HTMLElement>('.rs-hdr-left');
  const titleEl = hdr.querySelector<HTMLElement>('.rs-title');
  if (titleEl) {
    titleEl.classList.add('v2-rf-title');
  }
  if (hdrLeft) {
    hdrLeft.classList.add('v2-rf-id');
    const existingNum = hdrLeft.querySelector<HTMLElement>('.v2-rf-num');
    if (existingNum) {
      existingNum.remove();
    }
    const numSpan = doc.createElement('span');
    numSpan.className = 'v2-rf-num v2-mono';
    numSpan.textContent = `${region} · #${folioNum}`;
    if (titleEl && titleEl.parentElement === hdrLeft) {
      titleEl.after(numSpan);
    } else {
      hdrLeft.append(numSpan);
    }
  }

  const hasChecklistItems = countTrackerCompletion(spread).total > 0;
  let controls = hdr.querySelector<HTMLElement>('.ed-route-hdr-acts');
  if (!controls && hasChecklistItems) {
    controls = doc.createElement('div');
    controls.className = 'ed-route-hdr-acts v2-rf-ctrls inline-flex items-center gap-1.5 ml-auto shrink-0';

    const prog = doc.createElement('span');
    prog.className = 'ed-route-prog v2-rf-prog v2-mono';
    prog.dataset['edRouteProg'] = '1';

    controls.append(prog);
    hdr.append(controls);
    hdr.dataset['edRouteHdr'] = '1';
  } else if (controls) {
    controls.classList.add('v2-rf-ctrls');
    controls.querySelector('[data-ed-route-prog]')?.classList.add('v2-rf-prog', 'v2-mono');
    controls.querySelector('[data-ed-hide-done]')?.remove();
  }

  if (!hdr.querySelector('[data-v2-rf-prog-line]')) {
    const progLine = doc.createElement('div');
    progLine.className = 'v2-rf-prog-line';
    progLine.dataset['v2RfProgLine'] = '1';
    progLine.style.width = '0%';
    progLine.setAttribute('aria-hidden', 'true');
    hdr.append(progLine);
  }
}

function unwrapStackedKeyColumns(container: HTMLElement): void {
  const colsWraps = [...container.querySelectorAll<HTMLElement>(':scope > .ak-cols')];
  for (const colsWrap of colsWraps) {
    const sections = [...colsWrap.querySelectorAll<HTMLElement>('.ak-sec')];
    if (sections.length === 0) {
      continue;
    }
    const frag = container.ownerDocument.createDocumentFragment();
    for (const sec of sections) {
      frag.append(sec);
    }
    colsWrap.replaceWith(frag);
  }
}

function getMapAspectRatio(rsBody: HTMLElement): number | null {
  const vp = rsBody.querySelector<HTMLElement>('.atlas-viewport');
  if (vp) {
    const marRaw = vp.style.getPropertyValue('--mar');
    const mar = Number.parseFloat(marRaw);
    if (Number.isFinite(mar) && mar > 0) {
      return mar;
    }
  }
  const img = rsBody.querySelector<HTMLImageElement>('img.atlas-img');
  if (img) {
    const w = Number.parseFloat(img.getAttribute('width') || '') || img.naturalWidth || 0;
    const h = Number.parseFloat(img.getAttribute('height') || '') || img.naturalHeight || 0;
    if (w > 0 && h > 0) {
      return w / h;
    }
  }
  return null;
}

function isTallPortraitMap(rsBody: HTMLElement): boolean {
  const aspect = getMapAspectRatio(rsBody);
  if (aspect !== null) {
    return aspect < 0.72;
  }
  return rsBody.classList.contains('rs-body-port');
}

function sanitizeJoinAvenueArrows(root: HTMLElement | null): void {
  if (!root) {
    return;
  }
  const stack: Array<Node> = [root];
  while (stack.length > 0) {
    const node = stack.pop();
    if (!node) {
      continue;
    }
    if (node.nodeType === 3) {
      const val = node.nodeValue;
      if (val && /\u2192/u.test(val)) {
        node.nodeValue = val.replaceAll(/\s*\u2192\s*/g, ' to ');
      }
      continue;
    }
    if (isElement(node) && node.matches('svg, script, style')) {
      continue;
    }
    for (let i = node.childNodes.length - 1; i >= 0; i -= 1) {
      const child = node.childNodes[i];
      if (child) {
        stack.push(child);
      }
    }
  }
}

export function hoistJoinAvenueDirectory(mainSec: HTMLElement, rsBody: HTMLElement): void {
  const jaBody =
    rsBody.querySelector<HTMLElement>(':scope > .ja-side-col > .ja-body, :scope > .ja-body') ??
    mainSec.querySelector<HTMLElement>(':scope > .ja-body');
  if (!jaBody) {
    return;
  }
  if (jaBody.parentElement !== mainSec) {
    rsBody.after(jaBody);
  }
  jaBody.classList.add('v2-ja-hoisted', 'border-t', 'border-border');
  const firstIntro = jaBody.querySelector<HTMLElement>(':scope > .ja-intro:first-child');
  if (firstIntro) {
    firstIntro.style.borderTop = '0';
  }
  sanitizeJoinAvenueArrows(jaBody);
  sanitizeJoinAvenueArrows(mainSec.querySelector<HTMLElement>(':scope > .ja-tips-wrap'));
}

function extractSeasonPanelSignature(panel: HTMLElement): string {
  const tpl = panel.querySelector<HTMLTemplateElement>(':scope > template.st-tpl');
  let root: ParentNode = panel;
  if (tpl) {
    if (tpl.content && tpl.content.childNodes.length > 0) {
      root = tpl.content;
    } else if (tpl.innerHTML) {
      const scratch = panel.ownerDocument.createElement('div');
      scratch.innerHTML = tpl.innerHTML;
      root = scratch;
    }
  }
  const methods = [...root.querySelectorAll<HTMLElement>('.enc-method')];
  if (methods.length > 0) {
    const parts: Array<string> = [];
    for (const m of methods) {
      const badge = (m.querySelector('.enc-badge')?.textContent || '').replaceAll(/\s+/g, ' ').trim();
      const chips: Array<string> = [];
      for (const chip of m.querySelectorAll<HTMLElement>('.enc-chip')) {
        const sp = (chip.querySelector('.enc-sp')?.textContent || '').replaceAll(/\s+/g, ' ').trim();
        const rate = (chip.querySelector('.enc-rate')?.textContent || '').replaceAll(/\s+/g, ' ').trim();
        const lv = (chip.querySelector('.enc-lv')?.textContent || '').replaceAll(/\s+/g, ' ').trim();
        const dex = chip.dataset['dex'] || '';
        chips.push(`${dex}|${sp}|${rate}|${lv}`);
      }
      parts.push(`${badge}::${chips.join(';')}`);
    }
    return parts.join('||');
  }
  return (root.textContent || '').replaceAll(/\s+/g, ' ').trim();
}

export function collapseIdenticalSeasonCards(root: HTMLElement): void {
  const candidates: Array<HTMLElement> = [];
  if (root.matches('.area-card')) {
    candidates.push(root);
  }
  root.querySelectorAll<HTMLElement>('.area-card').forEach((card) => {
    candidates.push(card);
  });

  for (const card of candidates) {
    const stBar = card.querySelector<HTMLElement>(':scope > .st-bar, .st-bar');
    if (!stBar) {
      continue;
    }
    const panelSet = new Set<HTMLElement>();
    stBar.querySelectorAll<HTMLElement>('.st-btn[data-panel]').forEach((btn) => {
      const pid = btn.dataset['panel'];
      if (!pid) {
        return;
      }
      const found = card.querySelector<HTMLElement>(`[id="${pid}"]`) ?? card.ownerDocument?.getElementById(pid);
      if (found && card.contains(found)) {
        panelSet.add(found);
      }
    });
    if (panelSet.size < 2) {
      card.querySelectorAll<HTMLElement>(':scope > .st-panel, .st-panel').forEach((panel) => {
        panelSet.add(panel);
      });
    }
    const panels = [...panelSet];
    if (panels.length < 2) {
      continue;
    }

    const firstPanel = panels[0];
    if (!firstPanel) {
      continue;
    }
    const firstSig = extractSeasonPanelSignature(firstPanel);
    if (!firstSig) {
      continue;
    }
    let allIdentical = true;
    for (let i = 1; i < panels.length; i += 1) {
      const panel = panels[i];
      if (!panel || extractSeasonPanelSignature(panel) !== firstSig) {
        allIdentical = false;
        break;
      }
    }
    if (!allIdentical) {
      continue;
    }

    const keptPanel = panels.find((p) => p.classList.contains('active')) ?? firstPanel;
    const tpl = keptPanel.querySelector<HTMLTemplateElement>(':scope > template.st-tpl');
    if (tpl) {
      if (tpl.content && tpl.content.childNodes.length > 0) {
        tpl.replaceWith(tpl.content.cloneNode(true));
      } else {
        keptPanel.innerHTML = tpl.innerHTML;
      }
    }
    keptPanel.classList.add('active');
    keptPanel.hidden = false;

    for (const panel of panels) {
      if (panel !== keptPanel) {
        panel.remove();
      }
    }
    card.querySelectorAll('.st-bar').forEach((el) => el.remove());
    card.querySelectorAll('.tag-season').forEach((el) => el.remove());
    card.classList.remove('area-seasonal');
    const areaIdEl = card.querySelector<HTMLElement>(':scope > .area-hdr > .area-id');
    if (areaIdEl && !(areaIdEl.textContent || '').trim()) {
      areaIdEl.textContent = 'Wild Encounters';
    }
  }
}

function upgradeTopCartographicBand(mainSec: HTMLElement, folioNum: string): void {
  const rsBody = mainSec.querySelector<HTMLElement>(':scope > .rs-body');
  if (!rsBody) {
    return;
  }
  const doc = mainSec.ownerDocument;
  rsBody.classList.add('v2-rf-top');
  hoistJoinAvenueDirectory(mainSec, rsBody);

  const mapStage = rsBody.querySelector<HTMLElement>(':scope > .atlas-stage-col, :scope > .atlas-map-wrap');
  if (mapStage) {
    mapStage.classList.add('v2-map-stage');
    mapStage.querySelectorAll('img.atlas-img').forEach((img) => {
      img.classList.add('ed-pixel-sprite');
    });
    const staleStamp = mapStage.querySelector('.atlas-viewport > .v2-map-stamp');
    staleStamp?.remove();
    if (!mapStage.querySelector(':scope > .v2-map-stamp')) {
      const stamp = doc.createElement('span');
      stamp.className = 'v2-map-stamp v2-mono';
      stamp.setAttribute('aria-hidden', 'true');
      stamp.textContent = `SECTOR ${folioNum} · PIXEL ATLAS`;
      mapStage.prepend(stamp);
    }
  }

  const atlasKey = rsBody.querySelector<HTMLElement>(':scope > .atlas-key, :scope > .ja-side-col > .atlas-key');
  const activeVarPane = atlasKey?.querySelector<HTMLElement>(':scope > .ak-var-pane.active');
  const keyRowCount = (activeVarPane ?? atlasKey)?.querySelectorAll('.ak-row').length ?? 0;
  const aspect = getMapAspectRatio(rsBody);
  const isNarrowPortrait = isTallPortraitMap(rsBody);
  const isNearSquarePortrait =
    !isNarrowPortrait && (rsBody.classList.contains('rs-body-port') || (aspect !== null && aspect < 0.95));
  // Truly narrow tall portrait maps (aspect < 0.72: Plasma Frigate, Join Avenue, vertical gyms)
  // ALWAYS stay side-by-side. Near-square portrait maps (e.g. Castelia Sewers) stack underneath
  // into a multi-column grid once the legend has 12+ rows.
  const shouldStack =
    !isNarrowPortrait &&
    (isNearSquarePortrait
      ? keyRowCount >= 12
      : rsBody.classList.contains('rs-body-wide') || rsBody.classList.contains('rs-body-pano') || keyRowCount >= 7);
  rsBody.classList.toggle('v2-rf-stacked', shouldStack);

  if (atlasKey) {
    atlasKey.classList.add('v2-key-col');
    if (shouldStack) {
      unwrapStackedKeyColumns(atlasKey);
      atlasKey.querySelectorAll<HTMLElement>(':scope > .ak-var-pane').forEach((pane) => {
        unwrapStackedKeyColumns(pane);
      });
    }
    atlasKey.querySelectorAll<HTMLElement>('.ak-sec').forEach((sec) => {
      sec.classList.add('v2-key-sec');
    });
    atlasKey.querySelectorAll<HTMLElement>('.ak-hdr').forEach((hdr) => {
      cleanAtlasHeaderArrows(hdr);
    });
    atlasKey.querySelectorAll<HTMLElement>('.ak-row').forEach((row) => {
      polishAtlasKeyRow(row, true);
    });
    observeAtlasGateUpgrades(atlasKey);
  }
}

export function upgradeEncounterContainerV2(encWrap: HTMLElement): void {
  collapseIdenticalSeasonCards(encWrap);
  const doc = encWrap.ownerDocument;
  encWrap.querySelectorAll<HTMLElement>('.enc-mhdr').forEach((mhdr) => {
    const borderCol = mhdr.style.borderLeftColor;
    if (borderCol) {
      mhdr.style.setProperty('--v2-enc-acc', borderCol);
    }
    mhdr.style.removeProperty('background');
    mhdr.style.removeProperty('border-left');
    mhdr.classList.add('v2-enc-mhdr', 'v2-band-hdr', 'v2-mono');
    const badge = mhdr.querySelector<HTMLElement>('.enc-badge');
    if (badge) {
      badge.style.removeProperty('background');
      badge.style.removeProperty('border-color');
      badge.classList.add('v2-enc-badge');
    }
  });

  encWrap.querySelectorAll<HTMLElement>('.enc-chips, .enc-grid').forEach((grid) => {
    grid.classList.add('v2-enc-ledger');
  });

  encWrap.querySelectorAll<HTMLElement>('.enc-chip').forEach((chip) => {
    chip.classList.add('v2-enc-cell');
    chip.querySelectorAll('img.enc-spr').forEach((img) => {
      img.classList.add('ed-pixel-sprite');
    });
    chip.querySelector('.enc-row1')?.classList.add('v2-enc-r1');
    chip.querySelector('.enc-sp')?.classList.add('v2-enc-nm', 'v2-cond');
    chip.querySelector('.enc-rate')?.classList.add('v2-enc-od', 'v2-mono');
    chip.querySelector('.enc-row2')?.classList.add('v2-enc-r2');
    const cb = chip.querySelector<HTMLInputElement>('input.trk-cb');
    if (cb) {
      chip.classList.toggle('done', cb.checked);
      chip.classList.toggle('is-done', cb.checked);
    }
    if (!chip.querySelector('.v2-enc-bar')) {
      const rateEl = chip.querySelector('.enc-rate');
      const barPct = parseEncounterRatePercent(rateEl?.textContent);
      const bar = doc.createElement('span');
      bar.className = 'v2-enc-bar';
      bar.style.width = `${barPct}%`;
      bar.setAttribute('aria-hidden', 'true');
      chip.append(bar);
    }
  });
}

function upgradeEncounterLedger(encWrap: HTMLElement): void {
  encWrap.classList.add('v2-bot-col');
  encWrap.querySelector<HTMLElement>(':scope > .rs-enc-hdr')?.classList.add('v2-band-hdr', 'v2-mono');
  upgradeEncounterContainerV2(encWrap);

  // Deduplicate repeated Later-Access Deferred bars across multi-area sub-cards into one flush footer bar
  const deferBars = [...encWrap.querySelectorAll<HTMLElement>('.enc-defer-bar')];
  if (deferBars.length > 1) {
    const firstBar = deferBars[0];
    if (firstBar) {
      const seenTexts = new Set<string>();
      const kept: Array<HTMLElement> = [];
      for (const bar of deferBars) {
        const norm = (bar.textContent || '').replaceAll(/\s+/g, ' ').trim();
        if (seenTexts.has(norm)) {
          bar.remove();
        } else {
          seenTexts.add(norm);
          kept.push(bar);
        }
      }
      if (kept.length === 1 && kept[0] && kept[0].parentElement !== encWrap) {
        encWrap.append(kept[0]);
      }
    }
  }
}

function extractRouteItemNodes(abEl: HTMLElement): Array<HTMLElement> {
  const extracted: Array<HTMLElement> = [];
  for (const child of abEl.children) {
    if (!isHtmlElement(child)) {
      continue;
    }
    if (child.matches('.v2-rt-item, [data-item-link]')) {
      extracted.push(child);
    } else if (
      child.matches('.route-standard, .route-challenge') &&
      Boolean(child.querySelector('.v2-rt-item, [data-item-link]')) &&
      !child.querySelector('[data-ab-link]')
    ) {
      extracted.push(child);
    }
  }
  return extracted;
}

function styleRouteTrainerMonCellV2(mon: HTMLElement, doc: Document): void {
  if (mon.dataset['v2MonCard'] === '1') {
    return;
  }
  mon.dataset['v2MonCard'] = '1';
  mon.classList.add('v2-rt-mon-card', 'bg-[var(--card)]', 'flex', 'flex-col', 'min-w-0');
  mon.style.setProperty('display', 'flex', 'important');
  mon.style.setProperty('flex-direction', 'column', 'important');
  mon.style.setProperty('gap', '0', 'important');
  mon.style.setProperty('padding', '12px 14px', 'important');
  mon.style.setProperty('background', 'var(--card)', 'important');
  mon.style.setProperty('border-bottom', '0', 'important');
  mon.style.setProperty('min-width', '0', 'important');

  const spr = mon.querySelector<HTMLElement>('img.rt-spr');
  if (spr) {
    spr.classList.add('ed-pixel-sprite', 'shrink-0');
    spr.style.setProperty('width', '52px', 'important');
    spr.style.setProperty('height', '52px', 'important');
    spr.style.setProperty('background', 'transparent', 'important');
    spr.style.setProperty('border', '0', 'important');
    spr.style.setProperty('border-radius', '0', 'important');
    spr.style.setProperty('padding', '0', 'important');
    spr.style.setProperty('filter', 'drop-shadow(0 3px 8px rgba(0, 0, 0, 0.42))', 'important');
  }

  const monBody = mon.querySelector<HTMLElement>(':scope > .rt-mon-body');
  const monTop = mon.querySelector<HTMLElement>('.rt-mon-top');
  const abEl = monTop?.querySelector<HTMLElement>(':scope > .rt-ab') ?? mon.querySelector<HTMLElement>('.rt-ab');
  const typesEl = monTop?.querySelector<HTMLElement>('.v2-rt-types, .rt-types') ?? null;
  const mvsEl = mon.querySelector<HTMLElement>('.rt-mvs');
  const weakEl = mon.querySelector<HTMLElement>('.v2-rt-weak');

  const layout = doc.createElement('div');
  layout.className =
    'v2-rt-cell-layout grid grid-cols-1 @[440px]:grid-cols-[minmax(0,1.08fr)_minmax(0,0.92fr)] @[440px]:items-start gap-y-2 @[440px]:gap-x-4 min-w-0 w-full';

  const idCol = doc.createElement('div');
  idCol.className = 'v2-rt-id-col flex flex-col gap-2 min-w-0 w-full';

  const hdrRow = doc.createElement('div');
  hdrRow.className = 'v2-rt-hdr grid grid-cols-[52px_minmax(0,1fr)] items-center gap-2.5 min-h-[52px] min-w-0';

  if (spr) {
    const sprSlot = doc.createElement('div');
    sprSlot.className = 'v2-rt-media relative w-[52px] h-[52px] grid place-items-center shrink-0';
    sprSlot.append(spr);
    const existingG = monTop?.querySelector<HTMLElement>('.pf-g-badge');
    if (existingG) {
      existingG.classList.add('absolute', 'bottom-[1px]', 'right-[2px]', 'text-[9px]!', 'pointer-events-none');
      sprSlot.append(existingG);
    }
    hdrRow.append(sprSlot);
  }

  const metaStack = doc.createElement('div');
  metaStack.className = 'v2-rt-meta-stack flex flex-col gap-1 min-w-0';

  if (monTop) {
    ensureRouteMonGenderBadge(mon, doc);
    monTop.classList.add('v2-tr-mon-line');
    monTop.style.setProperty('margin-bottom', '0', 'important');
    metaStack.append(monTop);
  }

  const typesSlot = doc.createElement('div');
  typesSlot.className = 'v2-rt-types-slot v2-mc-types flex items-center gap-1 flex-wrap mt-0';
  if (typesEl) {
    typesSlot.append(typesEl);
  }
  metaStack.append(typesSlot);
  hdrRow.append(metaStack);
  idCol.append(hdrRow);

  // Dedicated ABILITY + ITEM hairline bar matching Boss .v2-mc-meta 1:1
  const metaBar = doc.createElement('div');
  metaBar.className = 'v2-rt-meta v2-mc-meta';

  const abGroup = doc.createElement('div');
  abGroup.className = 'inline-flex items-center gap-1 min-w-0';
  const abKicker = doc.createElement('span');
  abKicker.className =
    'font-mono text-[8.5px] font-bold uppercase tracking-[0.08em] text-muted-foreground mr-0.5 shrink-0';
  abKicker.textContent = 'ABILITY';
  abGroup.append(abKicker);

  const itemNodes = abEl ? extractRouteItemNodes(abEl) : [];

  if (abEl && (abEl.textContent?.trim() || abEl.childElementCount > 0)) {
    abEl.classList.add(
      'inline-flex',
      'items-center',
      'gap-1',
      'text-[11px]',
      'font-semibold',
      '[color:var(--body-ink)]',
      'min-w-0',
      'truncate',
    );
    abGroup.append(abEl);
  } else {
    const dash = doc.createElement('span');
    dash.className = 'text-[11px] text-muted-foreground';
    dash.textContent = '-';
    abGroup.append(dash);
  }
  metaBar.append(abGroup);

  if (itemNodes.length > 0) {
    const itemGroup = doc.createElement('div');
    itemGroup.className = 'v2-rt-item-group inline-flex items-center gap-1 min-w-0 shrink-0 max-w-[52%]';
    const itemKicker = doc.createElement('span');
    itemKicker.className =
      'font-mono text-[8.5px] font-bold uppercase tracking-[0.08em] text-muted-foreground mr-0.5 shrink-0';
    itemKicker.textContent = 'ITEM';
    itemGroup.append(itemKicker);
    for (const itemNode of itemNodes) {
      itemNode.classList.add('v2-mc-item', 'text-[11px]', 'font-semibold', 'truncate');
      itemGroup.append(itemNode);
    }
    metaBar.append(itemGroup);
  }

  idCol.append(metaBar);

  if (weakEl) {
    weakEl.style.setProperty('margin-top', '0', 'important');
    idCol.append(weakEl);
  }

  layout.append(idCol);

  if (mvsEl) {
    const mvsCol = doc.createElement('div');
    mvsCol.className =
      'v2-rt-mvs-col flex flex-col min-w-0 w-full @[440px]:border-l @[440px]:border-border @[440px]:pl-3.5 @[440px]:self-stretch';
    const mvHdr = doc.createElement('div');
    mvHdr.className =
      'v2-mc-mv-hdr v2-rt-mv-hdr flex items-center justify-between gap-2 pb-1 mb-0.5 border-b border-border';
    const mvHdrL = doc.createElement('span');
    mvHdrL.textContent = 'MOVESET';
    const mvHdrR = doc.createElement('span');
    mvHdrR.textContent = 'CAT · BP';
    mvHdr.append(mvHdrL, mvHdrR);
    mvsCol.append(mvHdr);
    mvsEl.style.setProperty('margin-top', '0', 'important');
    mvsEl.querySelectorAll<HTMLElement>(':scope > .v2-tr-mvs').forEach((pane) => {
      pane.style.setProperty('margin-top', '0', 'important');
    });
    mvsCol.append(mvsEl);
    layout.append(mvsCol);
  }

  if (monBody) {
    const leftover: Array<Node> = [];
    for (const child of monBody.childNodes) {
      if (child.nodeType === 1) {
        leftover.push(child);
      }
    }
    for (const extra of leftover) {
      idCol.append(extra);
    }
    monBody.remove();
  }

  mon.prepend(layout);
}

export function upgradeRouteTrainerCardV2(card: HTMLElement): void {
  const doc = card.ownerDocument;
  const deps = getRuntimeDeps();
  card.classList.add('v2-tr-entry');
  const hdr = card.querySelector<HTMLElement>('.rt-hdr');
  hdr?.classList.add('v2-tr-top');
  const rtNameEl = card.querySelector<HTMLElement>('.rt-name');
  if (rtNameEl) {
    rtNameEl.classList.add('v2-tr-who');
    if (rtNameEl.textContent && /[\u246d\u246e]/.test(rtNameEl.textContent)) {
      rtNameEl.innerHTML = rtNameEl.innerHTML.replaceAll('\u246d', '♂').replaceAll('\u246e', '♀');
    }
  }
  const fmtPill = card.querySelector<HTMLElement>('.rt-hdr .fmt-pill');
  if (fmtPill) {
    fmtPill.style.removeProperty('background');
    fmtPill.style.removeProperty('background-color');
    fmtPill.style.removeProperty('color');
    fmtPill.classList.add(
      'inline-flex',
      'items-center',
      'rounded-[3px]',
      'border',
      'border-border',
      'bg-[var(--background)]',
      'px-1.5',
      'py-px',
      'font-mono',
      'text-[9px]',
      'font-bold',
      'leading-[1.2]',
      'tracking-[0.06em]',
      'uppercase',
      'text-muted-foreground',
    );
  }
  card.querySelectorAll('img.rt-spr').forEach((img) => {
    img.classList.add('ed-pixel-sprite');
  });

  const cbLbl = card.querySelector<HTMLElement>('.rt-hdr-cb');
  if (cbLbl && hdr && cbLbl.parentElement !== hdr) {
    cbLbl.classList.add('v2-rt-lead-cb');
    hdr.prepend(cbLbl);
  }
  const cbInput = card.querySelector<HTMLInputElement>('input.trk-cb[data-trk]');
  if (cbInput) {
    card.classList.toggle('done', cbInput.checked);
    card.classList.toggle('is-done', cbInput.checked);
  }

  // Condense stacked .trainer-warning and top-level .rt-mvs bands into at most 1 compact note strip below .rt-hdr.
  // Move warning/lesson badges (Miniboss, Specialist, Tough in Challenge, etc.) into .rt-hdr alongside format & level.
  if (hdr && card.dataset['v2HdrCondensed'] !== '1') {
    card.dataset['v2HdrCondensed'] = '1';
    const warnEl = card.querySelector<HTMLElement>(':scope > .trainer-warning');
    const topNotes = [...card.querySelectorAll<HTMLElement>(':scope > .rt-mvs')];
    const hdrBadges: HTMLElement[] = [];
    const noteFragments: HTMLElement[] = [];

    if (warnEl) {
      card.dataset['hasWarn'] = '1';
      const badges = [
        ...warnEl.querySelectorAll<HTMLElement>(
          '.tough-badge, .lesson-badge, .rt-chal-tag, .rt-warn-pill, .chal-warn-pill',
        ),
      ];
      for (const badge of badges) {
        badge.classList.add('v2-tr-hdr-badge');
        hdrBadges.push(badge);
        badge.remove();
      }
      const remHtml = warnEl.innerHTML.trim().replace(/^(?:&middot;|·)\s*/u, '');
      if (remHtml) {
        const remChildEls = [...warnEl.children];
        const hasLooseText = [...warnEl.childNodes].some((n) => n.nodeType === 3 && Boolean(n.textContent?.trim()));
        const warnModeCls =
          !hasLooseText && remChildEls.length > 0 && remChildEls.every((el) => el.classList.contains('route-challenge'))
            ? 'route-challenge '
            : !hasLooseText &&
                remChildEls.length > 0 &&
                remChildEls.every((el) => el.classList.contains('route-standard'))
              ? 'route-standard '
              : '';
        const span = doc.createElement('span');
        span.className = `${warnModeCls}v2-tr-note-part text-foreground font-medium`;
        span.innerHTML = remHtml;
        noteFragments.push(span);
      }
      warnEl.remove();
    }

    if (hdrBadges.length > 0) {
      const metaEl = hdr.querySelector<HTMLElement>(':scope > .rt-meta');
      if (metaEl) {
        metaEl.prepend(...hdrBadges);
      } else {
        hdr.append(...hdrBadges);
      }
    }

    for (const noteEl of topNotes) {
      const html = noteEl.innerHTML.trim().replace(/^(?:&middot;|·)\s*/u, '');
      if (html) {
        const span = doc.createElement('span');
        const modeCls = noteEl.classList.contains('route-challenge')
          ? 'route-challenge '
          : noteEl.classList.contains('route-standard')
            ? 'route-standard '
            : '';
        const isPrize = /^Prize\b/iu.test((noteEl.textContent ?? '').trim());
        span.className = `${modeCls}v2-tr-note-part${isPrize ? ' v2-tr-note-prize' : ''}`;
        span.innerHTML = html;
        noteFragments.push(span);
      }
      noteEl.remove();
    }

    if (noteFragments.length > 0) {
      const strip = doc.createElement('div');
      strip.className = 'v2-tr-note';
      for (const frag of noteFragments) {
        strip.append(frag);
      }
      card.append(strip);
    }
  }

  const partyEl = card.querySelector<HTMLElement>(':scope > .rt-party, :scope > .rt-mons');
  const mons = partyEl
    ? [...partyEl.querySelectorAll<HTMLElement>('.rt-mon')]
    : [...card.querySelectorAll<HTMLElement>('.rt-mon')];

  card.querySelectorAll<HTMLElement>('[data-ed-calc]').forEach((btn) => btn.remove());

  if (partyEl && mons.length > 0 && partyEl.dataset['v2PartyGrid'] !== '1') {
    partyEl.dataset['v2PartyGrid'] = '1';
    const host = doc.createElement('div');
    host.className = 'v2-tr-party-host [container-type:inline-size] w-full';
    const grid = doc.createElement('div');
    grid.className =
      mons.length >= 2
        ? 'v2-tr-party-grid grid grid-cols-1 @[680px]:grid-cols-2 gap-px bg-[var(--border)]'
        : 'v2-tr-party-grid grid grid-cols-1 gap-px bg-[var(--border)]';
    const hasTrailingOdd = mons.length >= 3 && mons.length % 2 === 1;
    mons.forEach((mon, idx) => {
      if (hasTrailingOdd && idx === mons.length - 1) {
        mon.classList.add('@[680px]:col-span-2');
      }
      grid.append(mon);
    });
    host.append(grid);
    partyEl.append(host);
  }

  let needsDeferredRefresh = false;

  mons.forEach((mon) => {
    stripAbilityBrackets(mon);
    const monTypeIds = resolveMonTypesForEl(mon, deps);
    if (!injectMonTypePills(mon, doc, deps, monTypeIds)) {
      needsDeferredRefresh = true;
    }
    styleRouteTrainerMonCellV2(mon, doc);
    if (!injectMonStatStrip(mon, doc, deps)) {
      needsDeferredRefresh = true;
    }
    if (!injectMonWeakRow(mon, doc, monTypeIds)) {
      needsDeferredRefresh = true;
    }

    const mvsEl = mon.querySelector<HTMLElement>('.rt-mvs');
    if (!mvsEl) {
      return;
    }
    const modePanes = [...mvsEl.querySelectorAll<HTMLElement>(':scope > .route-standard, :scope > .route-challenge')];
    if (modePanes.length > 0) {
      mvsEl.dataset['v2Mvs'] = '1';
      for (const pane of modePanes) {
        if (!upgradeMoveListContainer(pane, doc, monTypeIds, deps)) {
          needsDeferredRefresh = true;
        }
      }
    } else if (!upgradeMoveListContainer(mvsEl, doc, monTypeIds, deps)) {
      needsDeferredRefresh = true;
    }
  });

  if (needsDeferredRefresh) {
    scheduleDeferredTrainerRefresh();
  }
}

function upgradeRouteTrainerColumn(trWrap: HTMLElement): void {
  trWrap.classList.add('v2-bot-col');
  trWrap.querySelector<HTMLElement>(':scope > .rs-tr-hdr')?.classList.add('v2-band-hdr', 'v2-mono');

  trWrap.querySelectorAll<HTMLElement>('.rs-tr-grid, .rt-grid').forEach((grid) => {
    grid.classList.add('v2-tr-rows');
  });

  trWrap.querySelectorAll<HTMLElement>('.rt-card').forEach((card) => {
    upgradeRouteTrainerCardV2(card);
  });
}

function upgradeBottomSplit(mainSec: HTMLElement): void {
  const encWrap = mainSec.querySelector<HTMLElement>(':scope > .rs-enc-wrap');
  const trWrap = mainSec.querySelector<HTMLElement>(':scope > .rs-tr-wrap');
  if (!encWrap && !trWrap) {
    return;
  }

  if (encWrap) {
    upgradeEncounterLedger(encWrap);
  }
  if (trWrap) {
    upgradeRouteTrainerColumn(trWrap);
  }

  const isSingle = !(encWrap && trWrap);
  const isStacked = !isSingle;

  let rfBot = mainSec.querySelector<HTMLElement>(':scope > .v2-rf-bot');
  if (!rfBot) {
    rfBot = mainSec.ownerDocument.createElement('div');
    rfBot.className = 'v2-rf-bot';
    const rsBody = mainSec.querySelector<HTMLElement>(':scope > .rs-body');
    const firstLower = encWrap ?? trWrap;
    if (rsBody) {
      rsBody.after(rfBot);
    } else if (firstLower) {
      firstLower.before(rfBot);
    } else {
      mainSec.append(rfBot);
    }
  }

  rfBot.classList.toggle('is-single', isSingle);
  rfBot.classList.toggle('is-stacked', isStacked);
  if (isSingle || isStacked) {
    rfBot.style.gridTemplateColumns = 'minmax(0, 1fr)';
  } else {
    rfBot.style.removeProperty('grid-template-columns');
  }

  if (encWrap && encWrap.parentElement !== rfBot) {
    rfBot.append(encWrap);
  }
  if (trWrap && trWrap.parentElement !== rfBot) {
    rfBot.append(trWrap);
  }
}

const HI_ZONE_PIN_RE = /hiZonePin\(\s*(\d+)\s*,\s*(\d+)\s*,/;
const SCROLL_MAP_TARGET_RE = /scrollToMapTarget\(\s*['"]([^'"]+)['"]\s*\)/;
const EVENT_CODE_RE = /^E\d+$/i;

/**
 * Ensures Story Event legend rows (`E1`, `E2`, ...) carry tracker checkboxes wired to
 * both the event's tracker key and its map pin (`data-mp`), matching item and trainer rows.
 */
export function ensureEventKeyCheckboxes(root: ParentNode | null | undefined): void {
  if (!root || typeof root.querySelectorAll !== 'function') {
    return;
  }
  const rows = root.querySelectorAll<HTMLElement>('.atlas-key .ak-row');
  for (const row of rows) {
    if (row.querySelector(':scope > input.trk-cb')) {
      continue;
    }
    const codeText = (row.querySelector('.ak-code')?.textContent || '').trim();
    if (!EVENT_CODE_RE.test(codeText)) {
      continue;
    }
    const hover = row.getAttribute('onmouseenter') || '';
    const pinMatch = HI_ZONE_PIN_RE.exec(hover);
    if (!pinMatch?.[1] || !pinMatch[2]) {
      continue;
    }
    const href = row.querySelector<HTMLAnchorElement>('a.ak-link')?.getAttribute('href');
    const onclickMatch = SCROLL_MAP_TARGET_RE.exec(row.getAttribute('onclick') || '');
    const anchor = href || onclickMatch?.[1];
    const binding = resolveEventAnchorTracker(anchor);
    if (!binding) {
      continue;
    }
    const doc = row.ownerDocument;
    const cb = doc.createElement('input');
    cb.type = 'checkbox';
    cb.className = 'trk-cb';
    cb.dataset['trk'] = binding.key;
    cb.dataset['mp'] = `${pinMatch[1]}:${pinMatch[2]}`;
    if (binding.group && binding.group.length > 0) {
      cb.dataset['trkGroup'] = binding.group.join(',');
    }
    cb.title = 'Mark as obtained / completed';
    cb.setAttribute('onclick', 'event.stopPropagation()');
    row.append(cb);
  }
}

/**
 * Transforms a live `.route-spread` into the V2 Route Cartographic Folio (`.v2-route-folio`),
 * reparenting live interactive DOM nodes so every pin, gate button, checkbox, and modal link stays intact.
 */
export function upgradeRouteFolioV2(spread: HTMLElement): void {
  if (spread.dataset['edV2Route'] === '1') {
    spread.querySelectorAll<HTMLElement>('.ak-hdr').forEach((hdr) => {
      cleanAtlasHeaderArrows(hdr);
    });
    spread.querySelectorAll<HTMLElement>('.ak-row').forEach((row) => {
      polishAtlasKeyRow(row, false);
    });
    refreshRouteTrainerMovesV2(spread);
    syncRouteFolioProgressV2(spread);
    return;
  }

  spread.dataset['edV2Route'] = '1';
  spread.classList.add('v2-route-folio');
  ensureEventKeyCheckboxes(spread);

  const mainSec = spread.querySelector<HTMLElement>(':scope > .rs-main-sec') ?? spread;
  const folioNum = resolveFolioIndex(spread);
  const region = resolveRegionLabel(spread);

  upgradeFolioHeader(spread, mainSec, folioNum, region);
  upgradeTopCartographicBand(mainSec, folioNum);
  upgradeBottomSplit(mainSec);

  spread.querySelectorAll<HTMLElement>('.atlas-note-bar a').forEach((link) => {
    const raw = link.textContent || '';
    if (/[\u2190-\u2199\u279C]/.test(raw)) {
      link.textContent = raw.replaceAll(/[\u2190-\u2199\u279C]+/g, '').trim();
      const ic = document.createElement('span');
      ic.className = 'ui-ic icon-[lucide--chevron-right] size-3.5 shrink-0';
      ic.setAttribute('aria-hidden', 'true');
      link.append(ic);
    }
    link.removeAttribute('style');
  });

  spread.addEventListener('change', (event) => {
    if (isElement(event.target) && event.target.matches('input.trk-cb[data-trk]')) {
      syncRouteFolioProgressV2(spread);
    }
  });

  spread.addEventListener('click', (event) => {
    if (!isElement(event.target)) {
      return;
    }
    const seasonBtn = event.target.closest<HTMLElement>('.st-btn, .s-tab, .season-tab, .enc-season-btn');
    if (!seasonBtn) {
      return;
    }
    const areaCard = seasonBtn.closest<HTMLElement>('.area-card');
    if (areaCard && typeof requestAnimationFrame === 'function') {
      requestAnimationFrame(() => {
        upgradeEncounterContainerV2(areaCard);
      });
    }
  });

  syncRouteFolioProgressV2(spread);
}
