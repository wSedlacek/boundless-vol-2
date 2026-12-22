import { guideWindow } from './guide/guide-window';
/**
 * Reuse Walkthrough zone markup in external views (such as the World Map drawer).
 * Clones prefix every id and rewrite inline handler references so they never collide with hydrated Walkthrough zones.
 */
import { META } from './assets';
import { ensureIdMapLoaded, fetchBlockPack, fetchSectionChunk } from './data';
import { ensureEventKeyCheckboxes } from './guide/editorial-routes';

export interface ZoneParts {
  zid: string;
  title: string;
  encounters: HTMLElement | null;
  trainers: HTMLElement | null;
  /** Map-key sections that list items / TMs (hidden items, field items, TM pickups…) */
  items: Array<HTMLElement>;
  /** Connections & Exits (+ other non-item jump rows) for in-drawer walkthrough navigation */
  links: Array<HTMLElement>;
}

const _articleCache = new Map<string, Promise<HTMLElement | null>>();

function chunkUrlFor(sectionId: string): string | null {
  const sec = [...META.guideSections, ...META.refSections].find((s) => s.id === sectionId);

  return sec?.chunkUrl || null;
}

async function blockHtml(sectionId: string, idx?: number): Promise<string | null> {
  const url = chunkUrlFor(sectionId);

  if (!url) {
    return null;
  }

  const payload = await fetchSectionChunk(url);

  if (idx === undefined) {
    return payload.shell;
  }
  if (idx < payload.blocks.length) {
    return payload.blocks[idx] ?? null;
  }

  const pack = (payload.packs || []).find((p) => idx >= p.start && idx < p.start + p.count);

  if (!pack) {
    return null;
  }

  const blocks = await fetchBlockPack(pack.url);

  return blocks[idx - pack.start] ?? null;
}

/** Fetch (cached) the `<article id="zone-<zid>">` from the walkthrough chunks */
async function loadZoneArticle(zid: string): Promise<HTMLElement | null> {
  const key = String(zid);
  let p = _articleCache.get(key);

  if (!p) {
    p = (async () => {
      const idMap = await ensureIdMapLoaded();
      const loc = idMap[`zone-${key}`];

      if (!loc) {
        return null;
      }

      const [sectionId = '', idxStr] = String(loc).split(':');
      const html = await blockHtml(sectionId, idxStr === undefined ? undefined : Number(idxStr));

      if (!html) {
        return null;
      }

      const tpl = document.createElement('template');
      tpl.innerHTML = html;

      const zone = tpl.content.querySelector<HTMLElement>(`#zone-${CSS.escape(key)}`);
      if (zone?.hasAttribute('data-gym-layout')) {
        // Most gym teams follow the layout slot directly. Humilau starts a new block there.
        const nextBlock = zone.nextElementSibling?.getAttribute('data-vb');
        if (nextBlock) {
          tpl.innerHTML = (await blockHtml(sectionId, Number(nextBlock))) ?? '';
        }
        return tpl.content.querySelector<HTMLElement>(`[data-gym-zone="${CSS.escape(key)}"]`) ?? zone;
      }
      return zone;
    })().catch(() => null);
    _articleCache.set(key, p);
  }

  return p;
}

/** Deep clone with every id prefixed; inline handlers that quote an id follow the rename */
function cloneScoped(el: Element, prefix: string): HTMLElement {
  const copy = el.cloneNode(true) as HTMLElement;
  const ids = new Set<string>();
  const all = [copy, ...copy.querySelectorAll<HTMLElement>('[id]')];

  for (const n of all) {
    if (n.id) {
      ids.add(n.id);
      n.id = prefix + n.id;
    }
  }

  // Season panels live inside <template>s too
  copy.querySelectorAll('template').forEach((t) => {
    t.content.querySelectorAll<HTMLElement>('[id]').forEach((n) => {
      ids.add(n.id);
      n.id = prefix + n.id;
    });
  });

  if (ids.size > 0) {
    // Walkthrough jump helpers must keep real guide anchors (zone-1051 etc.)  -
    // rewriting them to wm-zone-* makes World Map connection rows dead.
    const JUMP_CALL =
      /\b(?:scrollToMapTarget|scrollToMapZone|scrollToAnchor|jumpToGuideAnchor|jumpToAtlasPin|jumpToRouteGate)\s*\(\s*'[^']*'\s*\)/g;

    const walk = (root: ParentNode) => {
      root.querySelectorAll<HTMLElement>('[onclick],[for],[aria-controls],[aria-labelledby]').forEach((n) => {
        for (const attr of ['onclick', 'for', 'aria-controls', 'aria-labelledby']) {
          const v = n.getAttribute(attr);

          if (!v) {
            continue;
          }

          let next = v;

          if (attr === 'onclick') {
            const preserved: Array<string> = [];
            next = next.replaceAll(JUMP_CALL, (m) => {
              preserved.push(m);

              return `\0JUMP${preserved.length - 1}\0`;
            });

            for (const id of ids) {
              if (!next.includes(id)) {
                continue;
              }

              next = next.split(`'${id}'`).join(`'${prefix}${id}'`);
            }

            next = next.replaceAll(/\0JUMP(\d+)\0/g, (_, i) => preserved[Number(i)] || '');
          } else {
            for (const id of ids) {
              if (!next.includes(id)) {
                continue;
              }

              next = next
                .split(/\s+/)
                .map((tok) => (tok === id ? prefix + id : tok))
                .join(' ');
            }
          }

          if (next !== v) {
            n.setAttribute(attr, next);
          }
        }
      });
      root.querySelectorAll('template').forEach((t) => {
        walk(t.content);
      });
    };

    walk(copy);
  }

  return copy;
}

/** Johto tables can be standalone or embedded in an unrelated walkthrough zone.
 * Parse each indexed block once per selection and keep only the requested cards. */
export async function loadEncounterCards(ids: readonly number[]): Promise<ZoneParts | null> {
  if (!ids.length) {
    return null;
  }
  const index = await ensureIdMapLoaded();
  const groups = new Map<string, number[]>();
  for (const id of ids) {
    const location = index[`enc-card-${id}`];
    if (!location) {
      continue;
    }
    const group = groups.get(location) ?? [];
    group.push(id);
    groups.set(location, group);
  }
  const cards = new Map<number, HTMLElement>();
  await Promise.all(
    [...groups].map(async ([location, group]) => {
      const [section = '', block] = location.split(':');
      const template = document.createElement('template');
      template.innerHTML = (await blockHtml(section, block === undefined ? undefined : Number(block))) ?? '';
      for (const id of group) {
        const card = template.content.getElementById(`enc-card-${id}`);
        if (card) {
          cards.set(id, cloneScoped(card, 'wm-'));
        }
      }
    }),
  );
  const encounters = document.createElement('div');
  encounters.className = 'rs-enc-wrap';
  const grid = document.createElement('div');
  grid.className = 'rs-enc-grid';
  encounters.append(grid);
  for (const id of ids) {
    const card = cards.get(id);
    if (card) {
      grid.append(card);
    }
  }
  return cards.size ? { zid: 'encounters', title: '', encounters, trainers: null, items: [], links: [] } : null;
}

/** Split a zone into its reusable encounter / trainer / item blocks (scoped clones) */
export async function loadZoneParts(zid: string, prefix = 'wm-', includeEncounters = true): Promise<ZoneParts | null> {
  const art = await loadZoneArticle(zid);

  if (!art) {
    return null;
  }

  ensureEventKeyCheckboxes(art);

  const title = art.querySelector('.rs-title')?.textContent?.trim() || '';
  const enc = includeEncounters ? art.querySelector('.rs-enc-wrap') : null;
  const tr = art.matches('[data-gym-zone]') ? art : art.querySelector('.rs-tr-wrap');
  const allSecs = [...art.querySelectorAll('.atlas-key .ak-sec')];
  const itemSecs = allSecs.filter((sec) => sec.querySelector('[data-item-link], .ak-ic[data-item]'));

  // Warp / connection rows jump via scrollToMapTarget  -  keep them available in the World Map drawer.
  const linkSecs = allSecs.filter(
    (sec) =>
      !itemSecs.includes(sec) &&
      (sec.querySelector('.ak-row.ak-jump[onclick*="scrollToMapTarget"], a.ak-link[href^="#zone-"]') ||
        /connections?\s*&?\s*exits?/i.test(sec.querySelector('.ak-hdr')?.textContent || '')),
  );

  return {
    zid: String(zid),
    title,
    encounters: enc ? cloneScoped(enc, prefix) : null,
    trainers: tr ? cloneScoped(tr, prefix) : null,
    items: itemSecs.map((s) => cloneScoped(s, prefix)),
    links: linkSecs.map((s) => cloneScoped(s, prefix)),
  };
}

/** After mounting reused markup: lazy images, tracker checkboxes, UI emoji icons */
export function activateReusedMarkup(root: HTMLElement): void {
  const w = guideWindow();

  if (typeof w.hydrateImgsNow === 'function') {
    w.hydrateImgsNow(root);
  }

  if (typeof w.__bb2SyncTrkRoot === 'function') {
    w.__bb2SyncTrkRoot(root);
  }

  if (typeof w.__bb2UpgradeRouteGates === 'function') {
    w.__bb2UpgradeRouteGates(root);
  }
}
