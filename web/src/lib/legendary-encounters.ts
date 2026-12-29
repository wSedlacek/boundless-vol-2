import { FIRST_JOURNEY } from './act-one-index';

import placements from './unwritten-placements.json';
import { t } from './i18n';

export const endingGift = placements.endingGift;
export const postgameSites = new Map(placements.sites.flatMap((site) => site.ids.map((id) => [id, site] as const)));
export const sinnohReserved = new Set<number>(placements.reserved);
export const sinnohSites = new Map(
  (placements.sinnohSites ?? []).flatMap((site) => site.ids.map((id) => [id, site] as const)),
);

// Suppress inherited cards even when the same species has a new Unwritten source.
export const UNWRITTEN_SUPPRESSED_STATIC_KEYS: ReadonlySet<string> = new Set([
  ...[endingGift.id, ...sinnohReserved, ...postgameSites.keys()].map((id) => `${id}-0`),
  '144-1',
  '145-1',
  '146-1',
  '487-1',
  '717-5',
  '1008-1',
  '1008-2',
  '1008-3',
]);

const UNWRITTEN_SUPPRESSED_DEX_IDS: ReadonlySet<number> = new Set([
  endingGift.id,
  ...sinnohReserved,
  ...postgameSites.keys(),
  691,
  1299,
  1300,
  1301,
  1526,
  1527,
  1528,
]);

/** High-level Johto Legends gated to Post Game in Unwritten (`kUnwrittenPostgameOnlyBw2Flags`). */
export const UNWRITTEN_POSTGAME_JOHTO_STATIC_KEYS: ReadonlySet<string> = new Set([
  '243-0',
  '244-0',
  '245-0',
  '249-0',
  '250-0',
]);

const UNWRITTEN_POSTGAME_UNOVA_STATIC_KEYS: ReadonlySet<string> = new Set([
  '377-0',
  '378-0',
  '379-0',
  '380-0',
  '381-0',
  '641-0',
  '642-0',
  '644-0',
  '648-0',
  '649-0',
]);

/** Grounded Johto overworld statics rescaled to Act III's level curve. */
export const UNWRITTEN_ACT3_STATIC_LEVELS: Readonly<Record<string, number>> = {
  '185-0': 34,
  '131-0': 44,
  '101-0': 48,
  '130-0': 52,
};

export function staticAnchorKey(anchor: string): string | null {
  const m = /(?:static|leg)-(\d+)-(\d+)\b/u.exec(anchor);
  return m ? `${m[1]}-${m[2]}` : null;
}

export function isUnwrittenSuppressedStatic(anchorOrRaw: string): boolean {
  const key = staticAnchorKey(anchorOrRaw);
  if (key && UNWRITTEN_SUPPRESSED_STATIC_KEYS.has(key)) {
    return true;
  }
  if (anchorOrRaw.includes('Rumination Field')) {
    return true;
  }
  return (
    anchorOrRaw.includes('Distortion World') ||
    anchorOrRaw.includes('Ultra Deep Sea') ||
    anchorOrRaw.includes('Ultra Desert') ||
    anchorOrRaw.includes('Ultra Jungle') ||
    anchorOrRaw.includes('Ultra Crater') ||
    anchorOrRaw.includes('Ultra Forest')
  );
}

export function isUnwrittenSuppressedDexId(personalId: number): boolean {
  return UNWRITTEN_SUPPRESSED_DEX_IDS.has(personalId);
}

export function firstJourneyEncounter(anchor: string) {
  const id = /(?:static|leg)-(\d+)-0\b/u.exec(anchor)?.[1];
  return id ? FIRST_JOURNEY.get(Number(id)) : undefined;
}

export interface ResettableRefNode {
  className: string;
  setAttribute(name: string, value: string): void;
}

export interface ResettableRefSection<TNode = Element> {
  readonly classList: Pick<DOMTokenList, 'contains' | 'add'>;
  readonly dataset: Record<string, string | undefined>;
  querySelector(selectors: string): TNode | null;
  readonly ownerDocument: { createElement(tag: string): TNode & ResettableRefNode };
  replaceChildren(...nodes: Array<TNode>): void;
  removeAttribute(qualifiedName: string): void;
}

export function resetEditionRefSection<TNode>(
  sec: ResettableRefSection<TNode> | null,
  chunkUrl: string | undefined,
): boolean {
  if (!sec || !chunkUrl) {
    return false;
  }
  if (sec.classList.contains('lazy-sec') && sec.dataset['chunk'] === chunkUrl) {
    return true;
  }
  const header = sec.querySelector(':scope > .sec-hdr, :scope > .ed-app-masthead');
  const skel = sec.ownerDocument.createElement('div');
  skel.className = 'sec-skel';
  skel.setAttribute('aria-busy', 'true');
  skel.setAttribute('aria-label', 'Loading reference section');
  sec.replaceChildren(...(header ? [header, skel] : [skel]));
  sec.classList.add('lazy-sec');
  sec.dataset['chunk'] = chunkUrl;
  delete sec.dataset['chunkLoading'];
  delete sec.dataset['chunkRetry'];
  sec.removeAttribute('aria-busy');
  return true;
}

export interface LegendaryDomElement {
  id: string;
  textContent: string | null;
  innerHTML: string;
  readonly dataset?: Record<string, string | undefined>;
  readonly classList: Pick<DOMTokenList, 'contains'>;
  getAttribute(name: string): string | null;
  querySelector(sel: string): { textContent: string | null } | null;
  remove(): void;
}

export interface LegendaryDomRoot {
  querySelector(sel: string): { remove(): void } | null;
  querySelectorAll(sel: string): Iterable<LegendaryDomElement>;
}

export function updateLegendaryReferences(fragment: LegendaryDomRoot) {
  for (const paragraph of fragment.querySelectorAll('p, .sd-bul li, .ev-beat-body')) {
    if (paragraph.classList.contains('lead-prose')) {
      continue;
    }
    const text = paragraph.textContent ?? '';
    if (text.includes('Visit Dragonspiral Tower for Reshiram and Zekrom')) {
      paragraph.textContent = t('unwritten.dragons') + ' ' + t('unwritten.unovaLegends');
    } else if (text.includes('Unlocks Dragonspiral Legendaries')) {
      paragraph.textContent = t('unwritten.dragons');
    } else if (text.includes('Karate King Kiyo and Galarian Moltres')) {
      paragraph.textContent =
        'With restored HM05 Waterfall, explore deeper into Mt. Mortar to challenge Karate King Kiyo, and revisit Dragon’s Den, Bell Tower, and Whirl Islands in Post Game for Johto’s legendary guardians.';
    } else if (text.includes('Surf east from New Bark Town onto Route') && text.includes('Iron Leaves')) {
      paragraph.textContent =
        'Surf east from New Bark Town onto Route 27, climb Tohjo Falls with Waterfall, and push north along Route 26 into Johto Victory Road (Cap 82) toward Indigo Plateau (Cap 86) and Mt. Silver (Cap 95).';
    } else if (text.includes('final boss fight of Boundless Black 2 Vol. II')) {
      paragraph.textContent = text.replace('Boundless Black 2 Vol. II', 'Boundless Black & White 2 Unwritten');
    }
  }
  const ultraBtn = fragment.querySelector('[data-lcat="ultra"]');
  if (ultraBtn) {
    ultraBtn.remove();
  }
  for (const card of fragment.querySelectorAll('.leg-dex-card')) {
    const key = staticAnchorKey(card.id);
    const dataset = card.dataset ?? {};
    const dex = Number(dataset['dex'] ?? '0');
    const variant = dataset['staticVariant'] ?? '';
    const id = key ? Number(key.split('-')[0]) : dex;
    const site = postgameSites.get(id);
    const gift = id === endingGift.id;
    if ((site || gift) && key?.endsWith('-0')) {
      const gate = t(gift ? 'unwritten.endingGift' : 'unwritten.postgame');
      const order =
        site && site.ids.length > 1
          ? ` · ${t('unwritten.sequence')} ${site.ids.indexOf(id) + 1}/${site.ids.length}`
          : '';
      const note = site ? `${site.location} · ${gate}${order}` : gate;
      const level = site?.level ?? endingGift.level;
      dataset['staticZone'] = site?.location ?? gate;
      dataset['staticLv'] = String(level);
      dataset['staticCat'] = gate;
      dataset['staticStory'] = note;
      dataset['cat'] = site?.region ?? 'unova';
      dataset['q'] = [card.querySelector('.dex-nm')?.textContent, note].join(' ').toLowerCase();
      card.innerHTML = card.innerHTML.replaceAll(/Lv(?:\s|&nbsp;)+\d+/gu, `Lv&nbsp;${level}`);
      const detail = card.querySelector('.dex-desc-snip');
      if (detail) {
        detail.textContent = note;
      }
      const location = card.querySelector('.dex-cat');
      if (location) {
        location.textContent = site?.location ?? gate;
      }
      continue;
    }
    if (sinnohReserved.has(id) || (key && UNWRITTEN_SUPPRESSED_STATIC_KEYS.has(key))) {
      card.remove();
      continue;
    }
    if (!card.id && variant === 'Postgame Respawn' && (dex === 638 || dex === 639 || dex === 640)) {
      card.remove();
      continue;
    }
    if (!card.id && variant === 'P2 Lab Gift' && (dex === 1001 || dex === 1002)) {
      card.remove();
      continue;
    }
    if (!card.id && dex === 133 && (dataset['staticZone'] ?? '').includes('Goldenrod')) {
      dataset['staticLv'] = '42';
      dataset['staticCat'] = 'Act III · Gift';
      card.innerHTML = card.innerHTML.replaceAll(/Lv(?:\s|&nbsp;)+\d+/gu, 'Lv&nbsp;42');
      continue;
    }
    const entry = firstJourneyEncounter(card.id);
    if (entry) {
      const gate = entry.requiresBw1Clear ? 'Post Game · Two Years Earlier' : 'Act I · ' + entry.minBadges + ' badges';
      dataset['staticLv'] = String(entry.level);
      dataset['staticZone'] = entry.location;
      dataset['staticCat'] = gate;
      dataset['staticStory'] = entry.note;
      dataset['q'] = [entry.species, entry.location, entry.note].join(' ').toLowerCase();
      card.innerHTML = card.innerHTML.replaceAll(/Lv(?:\s|&nbsp;)+\d+/gu, `Lv&nbsp;${entry.level}`);
      const detail = card.querySelector('.dex-desc-snip');
      if (detail) {
        detail.textContent = entry.note;
      }
      continue;
    }
    if (key && UNWRITTEN_POSTGAME_JOHTO_STATIC_KEYS.has(key)) {
      dataset['staticCat'] = 'Post Game · Johto';
      const detail = card.querySelector('.dex-desc-snip');
      if (detail && detail.textContent) {
        detail.textContent = detail.textContent.replace(
          /^Requires:\s*Champion/iu,
          'Requires: Post Game (Act III Complete)',
        );
      }
      continue;
    }
    if (key && UNWRITTEN_POSTGAME_UNOVA_STATIC_KEYS.has(key)) {
      dataset['staticCat'] = 'Post Game · Unova';
    }
  }
  for (const el of fragment.querySelectorAll('.ak-row[onclick*="static-"],article[id^="static-"]')) {
    const anchor = el.getAttribute('onclick') ?? el.id;
    if (isUnwrittenSuppressedStatic(anchor)) {
      el.remove();
      continue;
    }
    if (firstJourneyEncounter(anchor)) {
      el.remove();
    }
  }
}
