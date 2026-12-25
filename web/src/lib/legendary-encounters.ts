import { FIRST_JOURNEY } from './act-one-index';

/**
 * Vol. II overworld statics and tied event gifts suppressed in Vol. III
 * (`kVol3SuppressedBw2Flags` in `compat/boundless-vol3/src/vol3_save_timeskip.c`).
 * Kanto classics are reserved for the Kanto postgame, Celebi moves exclusively to
 * Ilex Forest Shrine, and out-of-era Gen 6 to 9 / Paradox / Ultra Space clutter is hidden.
 */
export const VOL3_SUPPRESSED_STATIC_KEYS: ReadonlySet<string> = new Set([
  // Kanto classics + Galarian bird duplicates
  '144-0',
  '145-0',
  '146-0',
  '150-0',
  '151-0',
  '144-1',
  '145-1',
  '146-1',
  // Unova suppressed statics & Distortion World / Hoenn / Sinnoh duplicates
  '382-0',
  '383-0',
  '385-0',
  '483-0',
  '484-0',
  '487-1',
  '491-0',
  '492-0',
  '959-0',
  '961-0',
  '965-0',
  '966-0',
  '967-0',
  '969-0',
  '971-0',
  '972-0',
  '974-0',
  '1001-0',
  '1002-0',
  '1003-0',
  '1004-0',
  '1012-0',
  '1013-0',
  '1014-0',
  '1015-0',
  '1016-0',
  '1017-0',
  '1030-0',
  '1032-0',
  '1038-0',
  '1039-0',
  '1047-0',
  '1048-0',
  '1051-0',
  '1065-0',
  '1070-0',
  '1071-0',
  // Suppressed P2 Lab Alola / Ultra Deep Sea & Team Flare AZ gifts
  '717-5',
  '1018-0',
  '1037-0',
  '1040-0',
  '1041-0',
  '1043-0',
  '1044-0',
  '1052-0',
  '1054-0',
  // Johto suppressed Paradox / Gen 6 to 9 / Hoenn statics
  '384-0',
  '386-0',
  '960-0',
  '968-0',
  '1000-0',
  '1006-0',
  '1007-0',
  '1008-0',
  '1008-1',
  '1008-2',
  '1008-3',
  '1021-0',
  '1029-0',
  '1062-0',
  '1063-0',
  '1064-0',
  '1080-0',
  '1081-0',
  '1082-0',
  '1083-0',
  '1085-0',
]);

/** Personal dex IDs whose Vol. II static encounters are suppressed in Vol. III (includes alt forms). */
const VOL3_SUPPRESSED_DEX_IDS: ReadonlySet<number> = new Set([
  144, 145, 146, 150, 151, 382, 383, 384, 385, 386, 483, 484, 487, 491, 492, 691, 959, 960, 961, 965, 966, 967, 968,
  969, 971, 972, 974, 1000, 1001, 1002, 1003, 1004, 1006, 1007, 1008, 1012, 1013, 1014, 1015, 1016, 1017, 1018, 1021,
  1029, 1030, 1032, 1037, 1038, 1039, 1040, 1041, 1043, 1044, 1047, 1048, 1051, 1052, 1054, 1062, 1063, 1064, 1065,
  1070, 1071, 1080, 1081, 1082, 1083, 1085, 1299, 1300, 1301, 1526, 1527, 1528,
]);

/** High-level Johto Legends gated to Post Game in Vol. III (`kVol3PostgameOnlyBw2Flags`). */
export const VOL3_POSTGAME_JOHTO_STATIC_KEYS: ReadonlySet<string> = new Set([
  '243-0',
  '244-0',
  '245-0',
  '249-0',
  '250-0',
  '493-0',
]);

const VOL3_POSTGAME_UNOVA_STATIC_KEYS: ReadonlySet<string> = new Set([
  '377-0',
  '378-0',
  '379-0',
  '380-0',
  '381-0',
  '480-0',
  '481-0',
  '482-0',
  '485-0',
  '486-0',
  '488-0',
  '641-0',
  '642-0',
  '644-0',
  '648-0',
  '649-0',
]);

const VOL3_POSTGAME_MTSILVER_STATIC_KEYS: ReadonlySet<string> = new Set(['1078-0', '1084-0']);

/** Grounded Johto overworld statics rescaled to Act III's level curve. */
export const VOL3_ACT3_STATIC_LEVELS: Readonly<Record<string, number>> = {
  '185-0': 34,
  '131-0': 44,
  '101-0': 48,
  '130-0': 52,
};

export function staticAnchorKey(anchor: string): string | null {
  const m = /(?:static|leg)-(\d+)-(\d+)\b/u.exec(anchor);
  return m ? `${m[1]}-${m[2]}` : null;
}

export function isVol3SuppressedStatic(anchorOrRaw: string): boolean {
  const key = staticAnchorKey(anchorOrRaw);
  if (key && VOL3_SUPPRESSED_STATIC_KEYS.has(key)) {
    return true;
  }
  if (anchorOrRaw.includes('static-251-0') || anchorOrRaw.includes('Rumination Field')) {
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

export function isVol3SuppressedDexId(personalId: number): boolean {
  return VOL3_SUPPRESSED_DEX_IDS.has(personalId);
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
      paragraph.textContent =
        'Climb Dragonspiral Tower with N’s Light or Dark Stone to awaken your counterpart dragon (Reshiram on the Ideals branch, Zekrom on the Truth branch), then revisit Giant Chasm for Kyurem. Find Regirock, Regice, and Registeel in the Underground Ruins, then visit Regigigas in Twist Mountain. Track Heatran in Reversal Mountain, Cresselia on Marvelous Bridge, Latias and Latios in the Dreamyard, Uxie, Mesprit, and Azelf across Unova, Tornadus, Thundurus, and Landorus, Meloetta, and Genesect inside P2 Laboratory.';
    } else if (text.includes('Unlocks Dragonspiral Legendaries')) {
      paragraph.textContent =
        'Climb Dragonspiral Tower with N’s Light or Dark Stone to awaken your counterpart dragon (Reshiram or Zekrom).';
    } else if (text.includes('Karate King Kiyo and Galarian Moltres')) {
      paragraph.textContent =
        'With restored HM05 Waterfall, explore deeper into Mt. Mortar to challenge Karate King Kiyo, and revisit Dragon’s Den, Bell Tower, Whirl Islands, and Sinjoh Ruins in Post Game for Johto’s legendary guardians.';
    } else if (text.includes('Surf east from New Bark Town onto Route') && text.includes('Iron Leaves')) {
      paragraph.textContent =
        'Surf east from New Bark Town onto Route 27, climb Tohjo Falls with Waterfall, and push north along Route 26 into Johto Victory Road (Cap 82) toward Indigo Plateau (Cap 86) and Mt. Silver (Cap 95).';
    } else if (text.includes('final boss fight of Boundless Black 2 Vol. II')) {
      paragraph.textContent = text.replace('Boundless Black 2 Vol. II', 'Boundless Black & White 2 Vol. III');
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
    if (key && VOL3_SUPPRESSED_STATIC_KEYS.has(key)) {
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
    if (card.id === 'leg-251-0') {
      const note =
        'Guardian of Ilex Forest Shrine. Unlocks free era time travel between Unova and Johto once Act III concludes.';
      dataset['cat'] = 'johto';
      dataset['staticZone'] = 'Ilex Forest Shrine';
      dataset['staticCat'] = 'Post Game · Johto';
      dataset['staticStory'] = note;
      dataset['q'] = `celebi ilex forest shrine johto post game ${note}`.toLowerCase();
      const detail = card.querySelector('.dex-desc-snip');
      if (detail) {
        detail.textContent = note;
      }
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
    if (key && VOL3_POSTGAME_JOHTO_STATIC_KEYS.has(key)) {
      dataset['staticCat'] = 'Post Game · Johto';
      const detail = card.querySelector('.dex-desc-snip');
      if (key === '493-0') {
        const note = 'Unlocks at Sinjoh Ruins in Post Game after Act III concludes.';
        dataset['staticStory'] = note;
        if (detail) {
          detail.textContent = note;
        }
      } else if (detail && detail.textContent) {
        detail.textContent = detail.textContent.replace(
          /^Requires:\s*Champion/iu,
          'Requires: Post Game (Act III Complete)',
        );
      }
      continue;
    }
    if (key && VOL3_POSTGAME_MTSILVER_STATIC_KEYS.has(key)) {
      dataset['staticCat'] = 'Post Game · Mt. Silver';
      continue;
    }
    if (key && VOL3_POSTGAME_UNOVA_STATIC_KEYS.has(key)) {
      dataset['staticCat'] = 'Post Game · Unova';
    }
  }
  for (const el of fragment.querySelectorAll('.ak-row[onclick*="static-"],article[id^="static-"]')) {
    const anchor = el.getAttribute('onclick') ?? el.id;
    if (isVol3SuppressedStatic(anchor)) {
      el.remove();
      continue;
    }
    if (!firstJourneyEncounter(anchor)) {
      continue;
    }
    // Dragonspiral Tower awakens Reshiram (White 2 / Ideals) or Zekrom (Black 2 / Truth) in Post Game.
    if (anchor.includes('static-643-0')) {
      if (el.classList.contains('ak-row')) {
        const link = el.querySelector('.ak-link');
        if (link) {
          link.textContent = 'Reshiram / Zekrom (Lv 66)';
        }
      }
      continue;
    }
    el.remove();
  }
}
