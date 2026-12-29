/**
 * Resolve "📍 Where" location labels (trades, gifts, statics) to an atlas or
 * interior map modal target. Buildings open `openInteriorMap`; routes/towns
 * open `openAtlasZoomByZid`.
 */

import { SvelteMap } from 'svelte/reactivity';
import { normalizePlace } from './text-utils';
import { MAPS_META, ensureCoreLoaded } from './data';
import { t } from './i18n';
import { ZONE_TO_GROTTO_IDS } from './specific-anchors';

type WhereMapTarget =
  | Readonly<{ mode: 'interior' | 'atlas'; zid: number }>
  | Readonly<{ mode: 'chapter'; zid: string }>;

/** Curated overworld NPC trade buildings  -  prefer interior when the guide has one. */
export const TRADE_WHERE_MAP: Readonly<Record<string, WhereMapTarget>> = {
  'route 4 (east house)': { mode: 'interior', zid: 520 }, // House (Wide Lens) 1F
  'route 4 (west house · w2 variant)': { mode: 'interior', zid: 327 }, // House (Health Wing)
  'route 7 (cabin)': { mode: 'atlas', zid: 337 },
  'route 15 (trailer)': { mode: 'atlas', zid: 378 },
  'accumula town (house #1)': { mode: 'interior', zid: 403 }, // Fire Gem 1F
  'accumula town (house #2)': { mode: 'interior', zid: 405 }, // Metronome
  'humilau city (house)': { mode: 'interior', zid: 467 }, // Full Restore house
  'olivine city (house)': { mode: 'interior', zid: 1071 }, // Battle House
  'violet city (house)': { mode: 'interior', zid: 1102 }, // Gift House
  'goldenrod city (dept. store 5f)': { mode: 'interior', zid: 1142 },
  'blackthorn city (house)': { mode: 'atlas', zid: 1055 },
};

const detailTokens = (detail: string): Array<string> =>
  normalizePlace(detail)
    .replaceAll(/[·•]/g, ' ')
    .replaceAll(/[^a-z0-9#\s]/g, ' ')
    .split(/\s+/)
    .filter((t) => t.length >= 2 && !['the', 'and', 'for', 'w2', 'variant'].includes(t));

const scoreInterior = (title: string, detail: string): number => {
  const t = normalizePlace(title);
  const tokens = detailTokens(detail);

  if (!tokens.length) {
    return 0;
  }

  let score = 0;

  for (const tok of tokens) {
    if (t.includes(tok)) {
      score += tok.length >= 4 ? 4 : 2;
    }
  }

  // Prefer 1F entry floors over upstairs when both match.
  if (/\(1f\)|\b1f\b/.test(t)) {
    score += 1;
  }

  if (/\(2f\)|\b2f\b|\brooftop\b/.test(t)) {
    score -= 1;
  }

  // Prefer houses / dept stores over gyms / gates for vague "House" details.
  if (/\bhouse\b|\bdept\.?\s*store\b|\bcabin\b|\btrailer\b/.test(t)) {
    score += 2;
  }

  if (/\bgym\b|\bgate\b/.test(t)) {
    score -= 3;
  }

  return score;
};

// Core installs the atlas once. A lookup during startup must not freeze an empty catalog.
function indexAtlas() {
  const parents: Array<{ zid: number; title: string; base: string }> = [];
  const interiors = new Map<number, Array<{ zid: number; title: string }>>();
  for (const [id, meta] of Object.entries(MAPS_META)) {
    const zid = Number(id);
    if (!Number.isFinite(zid)) {
      continue;
    }
    const title = normalizePlace(meta.t);
    if (meta.pz !== null && meta.pz !== undefined) {
      const parent = Number(meta.pz);
      const children = interiors.get(parent) ?? [];
      children.push({ zid, title });
      interiors.set(parent, children);
    } else if (title) {
      const base = title.split(/\s*(?:\(|\u2014|\u2013|\s-\s)/u)[0]?.trim() || title;
      parents.push({ zid, title, base });
    }
  }
  return { parents, interiors };
}
let atlas: ReturnType<typeof indexAtlas> | undefined;
const ensureAtlas = (): ReturnType<typeof indexAtlas> | null => {
  if (!atlas) {
    const loaded = indexAtlas();
    if (!loaded.parents.length) {
      return null;
    }
    atlas = loaded;
  }
  return atlas;
};

/** Prefer exact / qualified top-level atlas title matches (e.g. "Relic Passage (Driftveil)" -> 504) before stripping "(...)". */
const findQualifiedAtlasZid = (fullLabel: string): number | null => {
  const want = normalizePlace(fullLabel);
  if (!want) {
    return null;
  }
  const idx = ensureAtlas();
  if (!idx) {
    return null;
  }
  let exactBest: number | null = null;
  let prefixBest: { zid: number; len: number } | null = null;
  const hasParen = want.includes('(');

  for (const { zid: n, title } of idx.parents) {
    if (title === want) {
      if (
        exactBest === null ||
        (n < 90_000 && exactBest >= 90_000) ||
        (n < exactBest && n < 90_000 === exactBest < 90_000)
      ) {
        exactBest = n;
      }
      continue;
    }
    if (hasParen && title.startsWith(want)) {
      if (
        !prefixBest ||
        (n < 90_000 && prefixBest.zid >= 90_000) ||
        (n < 90_000 === prefixBest.zid < 90_000 && title.length < prefixBest.len)
      ) {
        prefixBest = { zid: n, len: title.length };
      }
    }
  }

  return exactBest ?? prefixBest?.zid ?? null;
};

const findParentZid = (parentLabel: string): number | null => {
  const want = normalizePlace(parentLabel);

  if (!want) {
    return null;
  }

  const idx = ensureAtlas();
  if (!idx) {
    return null;
  }
  let best: { zid: number; len: number; exact: boolean } | null = null;
  for (const { zid: n, base, title } of idx.parents) {
    const exact = base === want || title === want;
    const hit = exact || base.startsWith(want) || title.startsWith(want) || want.startsWith(base);

    if (!hit) {
      continue;
    }

    const len = base.length;

    if (!best || (exact && !best.exact) || (exact === best.exact && len > best.len)) {
      best = { zid: n, len, exact };
    }
  }

  return best?.zid ?? null;
};

const findInteriorUnder = (parentZid: number, detail: string): number | null => {
  let best: { zid: number; score: number } | null = null;

  for (const { zid: n, title } of atlas?.interiors.get(parentZid) ?? []) {
    const score = scoreInterior(title, detail);
    if (score <= 0) {
      continue;
    }

    if (!best || score > best.score || (score === best.score && n < best.zid)) {
      best = { zid: n, score };
    }
  }

  return best?.zid ?? null;
};

/** Resolve a free-text Where label to an atlas or interior target. */
export const resolveWhereMapTarget = (locText: string): WhereMapTarget | null => {
  const raw = String(locText || '').trim();

  if (!raw) {
    return null;
  }

  const key = normalizePlace(raw);

  if (!key || key.startsWith('xtransceiver')) {
    return null;
  }

  const curated = TRADE_WHERE_MAP[key];

  if (curated) {
    return curated;
  }

  const directZid = findQualifiedAtlasZid(raw);
  if (directZid !== null) {
    return { mode: 'atlas', zid: directZid };
  }

  const m = raw.match(/^(.+?)\s*\((.+)\)\s*$/u);
  const parent = (m?.[1] || raw).trim();
  const detail = (m?.[2] || '').trim();
  const parentZid = findParentZid(parent);

  if (parentZid === null || parentZid === undefined) {
    return null;
  }

  if (detail) {
    const intZid = findInteriorUnder(parentZid, detail);

    if (intZid !== null && intZid !== undefined) {
      return { mode: 'interior', zid: intZid };
    }
  }

  return { mode: 'atlas', zid: parentZid };
};

export const parseWhereMapAttr = (attr: string | null | undefined): WhereMapTarget | null => {
  const raw = String(attr || '').trim();
  const chapterMap = /^chapter:(\w+)$/u.exec(raw)?.[1];
  if (chapterMap) {
    return { mode: 'chapter', zid: chapterMap };
  }
  const m = /^(interior|atlas):(\d+)$/u.exec(raw);

  if (!m) {
    return null;
  }

  return { mode: m[1] as 'interior' | 'atlas', zid: Number(m[2]) };
};

export const whereMapAttr = (target: WhereMapTarget): string => `${target.mode}:${target.zid}`;

type Openers = Readonly<{
  openInteriorMap?: (zid: number) => void;
  openAtlasZoomByZid?: (zid: number, chId?: string) => void;
}>;

// Mounted chapter maps own the floor switch, overlay pins and zoomed view.
const chapterMaps = new SvelteMap<string, () => void>();

export function chapterMapViewer(zone: string) {
  return chapterMaps.get(zone);
}

export function registerChapterMap(zone: string, open: () => void) {
  chapterMaps.set(zone, open);
  return () => {
    if (chapterMaps.get(zone) === open) {
      chapterMaps.delete(zone);
    }
  };
}

export const openWhereMapTarget = (target: WhereMapTarget, openers: Openers = globalThis as Openers): void => {
  if (target.mode === 'chapter') {
    chapterMapViewer(target.zid)?.();
    return;
  }
  if (target.mode === 'interior') {
    openers.openInteriorMap?.(target.zid);

    return;
  }

  openers.openAtlasZoomByZid?.(target.zid, '');
};

const isWhereLabel = (text: string): boolean => /where/i.test(text.replaceAll(/[^\w\s]/gu, ''));

const wireValueEl = (el: HTMLElement, target: WhereMapTarget): void => {
  if (el.dataset['whereMap']) {
    return;
  }

  const label = (el.textContent || '').trim();

  if (!label) {
    return;
  }

  el.dataset['whereMap'] = whereMapAttr(target);
  el.classList.add('where-map-link');

  if (!el.getAttribute('role') && el.tagName !== 'BUTTON' && el.tagName !== 'A') {
    el.setAttribute('role', 'button');
    el.tabIndex = 0;
  }

  if (!el.title) {
    el.title = target.mode === 'interior' ? `Open ${label} map` : `Open the ${label} map`;
  }
};

// Use the same ordered entrances as the atlas-to-guide links. Several routes
// have two clearings and the starter cards do not name their route.
export function grottoMapTarget(id: number) {
  for (const [zone, ids] of Object.entries(ZONE_TO_GROTTO_IDS)) {
    const ordinal = ids.indexOf(id);
    if (ordinal !== -1) {
      return { zid: Number(zone.slice(5)), ordinal };
    }
  }
  return null;
}

export function addGrottoLinks(root: ParentNode) {
  let count = 0;
  for (const card of root.querySelectorAll<HTMLElement>('.grotto-card[id]')) {
    const actions = card.querySelector('.gr-hdr-r');
    if (!actions || actions.querySelector('[data-where-map]')) {
      continue;
    }
    const id = Number(card.id.slice('grotto-'.length));
    const target = grottoMapTarget(id);
    if (!target) {
      continue;
    }
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'gr-map';
    button.dataset['whereMap'] = whereMapAttr({ mode: 'atlas', zid: target.zid });
    button.dataset['grotto'] = String(id);
    button.title = t('map.grotto').replace('{id}', String(id));
    button.setAttribute('aria-label', button.title);
    button.setAttribute('aria-haspopup', 'dialog');
    const icon = document.createElement('span');
    icon.className = 'icon-[lucide--map] size-3.5';
    icon.setAttribute('aria-hidden', 'true');
    const label = document.createElement('span');
    label.textContent = t('map.short');
    button.append(icon, label);
    actions.prepend(button);
    count++;
  }
  return count;
}

/**
 * Upgrade plain Where values (and compact trade location labels) into map links.
 * Safe to call repeatedly on newly mounted walkthrough chunks.
 */
export const upgradeWhereMapLinks = async (
  root: ParentNode | Document | null | undefined = document,
): Promise<number> => {
  if (!root) {
    return 0;
  }
  let count = addGrottoLinks(root);
  if (!root.querySelector('.gp-claim-row, .trc-loc, .tr-loc, .where-map-link[data-where-map]')) {
    return count;
  }

  await ensureCoreLoaded();

  // Reconcile pre-baked atlas links whose label exactly matches a more specific top-level zone
  // (e.g., "Relic Passage (Driftveil)" baked as Driftveil City 96 -> Relic Passage (Driftveil) 504).
  for (const link of root.querySelectorAll<HTMLElement>('.where-map-link[data-where-map]')) {
    const cur = parseWhereMapAttr(link.dataset['whereMap']);
    if (!cur || cur.mode !== 'atlas') {
      continue;
    }
    const exactZid = findQualifiedAtlasZid(link.textContent || '');
    if (exactZid !== null && exactZid !== cur.zid) {
      link.dataset['whereMap'] = whereMapAttr({ mode: 'atlas', zid: exactZid });
      if (link.hasAttribute('onclick')) {
        link.setAttribute('onclick', `event.stopPropagation();openAtlasZoomByZid(${exactZid},'')`);
      }
      count += 1;
    }
  }

  for (const row of root.querySelectorAll<HTMLElement>('.gp-claim-row')) {
    const keyEl = row.querySelector('.gp-claim-k');
    const valEl = row.querySelector<HTMLElement>('.gp-claim-v');

    if (!keyEl || !valEl || !isWhereLabel(keyEl.textContent || '')) {
      continue;
    }

    if (valEl.dataset['whereMap']) {
      continue;
    }

    const target = resolveWhereMapTarget(valEl.textContent || '');

    if (!target) {
      continue;
    }

    wireValueEl(valEl, target);
    count += 1;
  }

  for (const loc of root.querySelectorAll<HTMLElement>('.trc-loc, .tr-loc')) {
    if (loc.dataset['whereMap']) {
      continue;
    }

    const target = resolveWhereMapTarget(loc.textContent || '');

    if (!target) {
      continue;
    }

    wireValueEl(loc, target);
    count += 1;
  }

  return count;
};
