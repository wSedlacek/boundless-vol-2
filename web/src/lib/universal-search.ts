import { STORAGE_KEYS, readStored, removeStored, writeStored } from './storage';
import { campaignItems, pickupDestination, pickupLabel, hiddenMachine } from './guide/item-records';
import type { GuideEdition } from './state.svelte';
import { required } from './required';
import { isSet } from './dom-guards';
import type { AbilityRow, DexEntry, GuideMeta, ItemRow, MapMeta, MoveRow, TmRow, TrainerRec } from './types';
import type { TutorsDataset, WorldMapDataset } from './extras-data';
import { cleanTrainerName, cleanTrainerRole } from './trainer-dossier';
import { isLangPackLoaded, lookupInstantTranslation } from './i18n-content';
import { buildUnwrittenSearchRecords } from './unwritten-lookup';

export type SearchCategory = 'all' | 'pokemon' | 'move' | 'item' | 'ability' | 'trainer' | 'location' | 'section';

export type ConcreteSearchCategory = Exclude<SearchCategory, 'all'>;

export interface SearchItemAction {
  kind: 'dex' | 'move' | 'item' | 'ability' | 'trainer' | 'anchor' | 'view' | 'worldmap' | 'tracker';
  id?: string | number;
  view?: 'guide' | 'ref' | 'dex' | 'profile' | 'patcher' | 'map' | 'methodology' | 'credits' | 'features';
  profileTab?: string;
  anchor?: string | undefined;
  mapZid?: string | undefined;
}

export interface SearchEntry {
  uid: string;
  cat: ConcreteSearchCategory;
  title: string;
  subtitle: string;
  badge?: string | undefined;
  badgeTone?: 'default' | 'gold' | 'sky' | 'emerald' | 'violet' | 'red' | 'amber' | undefined;
  /** Normalized exact aliases/codes (e.g. `tm26`, `445`, `#445`, `ch5`) */
  codes: Array<string>;
  /** Primary searchable text (normalized) */
  titleNorm: string;
  /** Compact alphanumeric title for punctuation-free lookup (e.g. "hooh", "uturn") */
  titleCompact: string;
  /** Secondary searchable text (subtitle, types, abilities, locations, chapter, tags) */
  metaNorm: string;
  /** Tertiary searchable text (descriptions, pin labels, item sources) */
  descNorm: string;
  /** Localized names (FR/IT/ES/JA) normalized with `normalizeAliasText` */
  aliasNorm?: string | undefined;
  /** Inherent ranking weight (e.g. major bosses, base forms, key sections) */
  boost: number;
  /** Visual metadata for rendering crisp sprites/icons */
  monSprite?: string | undefined;
  trSprite?: string | undefined;
  itemIcon?: string | undefined;
  typeIds?: Array<number> | undefined;
  moveCat?: number | undefined;
  iconId?: string | undefined;
  /** Optional tracker key for checkmark display */
  trkKey?: string | undefined;
  /** Optional 3D map zoom quick action */
  mapZid?: string | undefined;
  action: SearchItemAction;
}

export interface SearchBuildInput {
  edition?: GuideEdition;
  dexList: Array<DexEntry>;
  moves: Record<string, MoveRow>;
  tmStd: Record<string, TmRow>;
  tmExt: Record<string, TmRow>;
  itemsDb: Record<string, ItemRow>;
  abilitiesDb: Record<string, AbilityRow>;
  trainers: Record<string, TrainerRec>;
  mapsMeta: Record<string, MapMeta>;
  types: Array<string>;
  catLabels?: ReadonlyArray<string>;
  guideSections?: GuideMeta['guideSections'];
  refSections?: GuideMeta['refSections'];
  mapKeys?: Set<string> | Array<string>;
  tutors?: TutorsDataset | null;
  worldMap?: WorldMapDataset | null;
  /** Localized species names keyed by English name; defaults to any loaded FR/IT/ES/JA pack */
  speciesAliases?: (enName: string) => Array<string>;
}

interface SearchResultItem {
  entry: SearchEntry;
  score: number;
}

interface SearchQueryResult {
  items: Array<SearchResultItem>;
  counts: Record<SearchCategory, number>;
  totalMatches: number;
  tokens: Array<string>;
}

export interface RecentSearchRecord {
  uid: string;
  cat: ConcreteSearchCategory;
  title: string;
  subtitle: string;
  badge?: string | undefined;
  badgeTone?: SearchEntry['badgeTone'] | undefined;
  monSprite?: string | undefined;
  trSprite?: string | undefined;
  itemIcon?: string | undefined;
  typeIds?: Array<number> | undefined;
  iconId?: string | undefined;
  action: SearchItemAction;
}

export const SEARCH_CATEGORIES: ReadonlyArray<{ id: SearchCategory; labelKey: string; fallback: string }> = [
  { id: 'all', labelKey: 'search.cat.all', fallback: 'All' },
  { id: 'pokemon', labelKey: 'search.cat.pokemon', fallback: 'Pokémon' },
  { id: 'move', labelKey: 'search.cat.move', fallback: 'Moves' },
  { id: 'item', labelKey: 'search.cat.item', fallback: 'Items' },
  { id: 'ability', labelKey: 'search.cat.ability', fallback: 'Abilities' },
  { id: 'trainer', labelKey: 'search.cat.trainer', fallback: 'Trainers' },
  { id: 'location', labelKey: 'search.cat.location', fallback: 'Locations' },
  { id: 'section', labelKey: 'search.cat.section', fallback: 'Guide' },
];

const CAT_LABELS_DEFAULT = ['Status', 'Physical', 'Special'] as const;

const RECENT_STORAGE_KEY = STORAGE_KEYS.recentSearches;
const MAX_RECENT = 6;

const CATEGORY_PREFIXES: Record<string, ConcreteSearchCategory> = {
  'p:': 'pokemon',
  'mon:': 'pokemon',
  'dex:': 'pokemon',
  'm:': 'move',
  'move:': 'move',
  'i:': 'item',
  'item:': 'item',
  'a:': 'ability',
  'ab:': 'ability',
  't:': 'trainer',
  'tr:': 'trainer',
  'boss:': 'trainer',
  'l:': 'location',
  'loc:': 'location',
  'map:': 'location',
  'g:': 'section',
  'guide:': 'section',
};

type SearchTextInput = string | number | null | undefined;

// Most guide fields are ASCII. Only pay for decomposition and gender
// expansion when the input can contain accents or symbols.
function foldSearchText(raw: SearchTextInput, compact: boolean): string {
  const text = String(raw ?? '');
  if (!/\P{ASCII}/u.test(text)) {
    return text.toLowerCase();
  }
  return text
    .normalize('NFD')
    .replaceAll(/[\u0300-\u036F]/g, '')
    .replaceAll('♀', compact ? 'f' : ' f ')
    .replaceAll('♂', compact ? 'm' : ' m ')
    .toLowerCase();
}

/** Normalize strings for diacritic-, punctuation-, and case-insensitive search. */
export function normalizeSearchText(raw: SearchTextInput): string {
  return foldSearchText(raw, false)
    .replaceAll(/[^a-z0-9#]+/g, ' ')
    .trim();
}

export function compactSearchText(raw: SearchTextInput): string {
  return foldSearchText(raw, true).replaceAll(/[^a-z0-9]+/g, '');
}

/** Decode minimal HTML entities and strip tags from static section headers. */
export function stripHeaderHtml(html: string): string {
  return String(html || '')
    .replaceAll(/<[^>]+>/g, ' ')
    .replaceAll(/&nbsp;/gi, ' ')
    .replaceAll(/&amp;/gi, '&')
    .replaceAll(/&lt;/gi, '<')
    .replaceAll(/&gt;/gi, '>')
    .replaceAll(/&quot;/gi, '"')
    .replaceAll(/&#39;|&apos;/gi, "'")
    .replaceAll(/\s+/g, ' ')
    .trim();
}

/** Parse optional category prefix (e.g. "m:earthquake") and query tokens. */
export function parseSearchQuery(rawQuery: string): {
  forcedCat: ConcreteSearchCategory | null;
  cleanQuery: string;
  normQuery: string;
  compactQuery: string;
  tokens: Array<string>;
  aliasQuery: string;
} {
  let q = String(rawQuery || '').trim();
  let forcedCat: ConcreteSearchCategory | null = null;

  const lower = q.toLowerCase();

  for (const [pfx, cat] of Object.entries(CATEGORY_PREFIXES)) {
    if (lower.startsWith(pfx)) {
      forcedCat = cat;
      q = q.slice(pfx.length).trim();
      break;
    }
  }

  // Normalize "TM 26" -> "tm26" and "HM 03" -> "hm03" as well as keeping regular tokens
  const normQuery = normalizeSearchText(q);
  const compactQuery = compactSearchText(q);
  const rawTokens = normQuery ? normQuery.split(' ').filter(Boolean) : [];

  // Combine adjacent "tm" + "26" or "hm" + "3" or "ch" + "5" into canonical code tokens too
  const tokens: Array<string> = [];

  for (let i = 0; i < rawTokens.length; i++) {
    const cur = rawTokens[i] ?? '';
    const next = rawTokens[i + 1];

    if ((cur === 'tm' || cur === 'hm') && next && /^\d{1,3}$/.test(next)) {
      tokens.push(`${cur}${next.padStart(2, '0')}`);
      i++;
      continue;
    }

    if (/^(tm|hm)(\d)$/.test(cur)) {
      tokens.push(cur.replace(/^(tm|hm)(\d)$/, '$10$2'));
      continue;
    }

    tokens.push(cur);
  }

  return { forcedCat, cleanQuery: q, normQuery, compactQuery, tokens, aliasQuery: normalizeAliasText(q) };
}

/**
 * Unicode-preserving normalizer for localized aliases (kana/kanji survive, Latin diacritics fold),
 * so "フシギダネ" and "Bulbizarre" both stay matchable.
 */
export function normalizeAliasText(raw: SearchTextInput): string {
  return String(raw ?? '')
    .normalize('NFKC')
    .normalize('NFD')
    .replaceAll(/[\u0300-\u036F]/g, '')
    .normalize('NFC')
    .toLowerCase()
    .replaceAll(/[^\p{L}\p{N}]+/gu, ' ')
    .replaceAll(/\s+/g, ' ')
    .trim();
}

/** Levenshtein distance with an early exit once every candidate in a row exceeds `max`. */
export function levenshtein(a: string, b: string, max = Infinity): number {
  if (a === b) {
    return 0;
  }

  if (Math.abs(a.length - b.length) > max) {
    return max + 1;
  }

  if (a.length === 0) {
    return b.length;
  }

  if (b.length === 0) {
    return a.length;
  }

  let prev = new Array<number>(b.length + 1);
  let cur = new Array<number>(b.length + 1);

  for (let j = 0; j <= b.length; j++) {
    prev[j] = j;
  }

  for (let i = 1; i <= a.length; i++) {
    cur[0] = i;
    let rowMin = cur[0];

    for (let j = 1; j <= b.length; j++) {
      const cost = a.charCodeAt(i - 1) === b.charCodeAt(j - 1) ? 0 : 1;
      cur[j] = Math.min(required(prev[j]) + 1, required(cur[j - 1]) + 1, required(prev[j - 1]) + cost);

      if (required(cur[j]) < rowMin) {
        rowMin = required(cur[j]);
      }
    }

    if (rowMin > max) {
      return max + 1;
    }

    [prev, cur] = [cur, prev];
  }

  return required(prev[b.length]);
}

function hasFuzzyWordMatch(haystack: string, tok: string): boolean {
  if (tok.length < 3 || /^\d+$/.test(tok)) {
    return false;
  }

  // With a one-edit budget, skip the first difference and compare the remaining suffix.
  let start = 0;
  while (start < haystack.length) {
    const space = haystack.indexOf(' ', start);
    const end = space < 0 ? haystack.length : space;
    const length = end - start;
    if (length >= 3 && Math.abs(length - tok.length) <= 1) {
      let i = start;
      let j = 0;
      while (i < end && j < tok.length && haystack.charCodeAt(i) === tok.charCodeAt(j)) {
        i++;
        j++;
      }
      if (length >= tok.length) {
        i++;
      }
      if (length <= tok.length) {
        j++;
      }
      while (i < end && haystack.charCodeAt(i) === tok.charCodeAt(j)) {
        i++;
        j++;
      }
      if (i >= end) {
        return true;
      }
    }
    start = end + 1;
  }

  return false;
}

const ALIAS_LANGS = ['fr', 'it', 'es', 'ja'] as const;

/** Localized species names from any already-loaded FR/IT/ES/JA content pack (no extra fetches). */
function loadedSpeciesAliases(enName: string): Array<string> {
  const out: Array<string> = [];

  for (const lang of ALIAS_LANGS) {
    if (!isLangPackLoaded(lang)) {
      continue;
    }

    const hit = lookupInstantTranslation(enName, lang);

    if (hit && hit !== enName && !out.includes(hit)) {
      out.push(hit);
    }
  }

  return out;
}

function isWordBoundaryMatch(haystack: string, needle: string): boolean {
  if (!needle) {
    return false;
  }

  let idx = haystack.indexOf(needle);

  while (idx !== -1) {
    if (idx === 0 || haystack[idx - 1] === ' ') {
      return true;
    }

    idx = haystack.indexOf(needle, idx + 1);
  }

  return false;
}

// One scan preserves the best of exact word, prefix and substring matches.
function wordScore(text: string, token: string, exact: number, prefix: number, substring: number): number {
  let score = 0;
  if (!token) {
    return 0;
  }
  for (let i = text.indexOf(token); i >= 0; i = text.indexOf(token, i + 1)) {
    if (i === 0 || text[i - 1] === ' ') {
      if (i + token.length === text.length || text[i + token.length] === ' ') {
        return exact;
      }
      score = prefix;
    } else if (!score) {
      score = substring;
    }
  }
  return score;
}

/** Curated static sections & companion tools so every guide area is instantly discoverable. */
function buildStaticGuideEntries(
  edition: GuideEdition,
  guideSections: GuideMeta['guideSections'] = [],
  refSections: GuideMeta['refSections'] = [],
): Array<SearchEntry> {
  const entries: Array<SearchEntry> = [];

  const pushSection = (opts: {
    uid: string;
    title: string;
    subtitle: string;
    badge: string;
    badgeTone?: SearchEntry['badgeTone'] | undefined;
    keywords: string;
    codes?: Array<string> | undefined;
    iconId: string;
    boost: number;
    action: SearchItemAction;
  }) => {
    entries.push({
      uid: opts.uid,
      cat: 'section',
      title: opts.title,
      subtitle: opts.subtitle,
      badge: opts.badge,
      badgeTone: opts.badgeTone || 'sky',
      codes: (opts.codes || []).map((c) => compactSearchText(c)).filter(Boolean),
      titleNorm: normalizeSearchText(opts.title),
      titleCompact: compactSearchText(opts.title),
      metaNorm: normalizeSearchText(`${opts.subtitle} ${opts.badge} ${opts.keywords}`),
      descNorm: '',
      boost: opts.boost,
      iconId: opts.iconId,
      action: opts.action,
    });
  };

  // Core Views & Interactive Companion Tools
  pushSection({
    uid: 'sec:pokedex',
    title: 'National Pokédex (1,372 Entries)',
    subtitle: 'Search stats, types, learnsets, evolutions, locations & Mega forms',
    badge: 'View',
    badgeTone: 'red',
    keywords: 'pokedex dex pokemon species filter national volume 2',
    codes: ['dex', 'pokedex'],
    iconId: 'pokeball',
    boost: 26,
    action: { kind: 'view', view: 'dex' },
  });
  pushSection({
    uid: 'sec:worldmap',
    title: 'Interactive Unova & Johto World Map',
    subtitle: 'Clickable region map with wild catches, trainers & item progress',
    badge: 'Tool',
    badgeTone: 'sky',
    keywords: 'world map region unova johto interactive explorer progress',
    codes: ['worldmap', 'map'],
    iconId: 'map',
    boost: 26,
    action: { kind: 'worldmap' },
  });
  pushSection({
    uid: 'sec:livesync',
    title: '3DS LiveSync & Save Import',
    subtitle: 'Connect C-Gear LiveSync or import a .sav / .dsv / .srm  -  then open Trainer Profile',
    badge: 'LiveSync',
    badgeTone: 'emerald',
    keywords: 'livesync save file import qr code c-gear wifi sync',
    codes: ['livesync', 'save', 'sync'],
    iconId: 'signal',
    boost: 25,
    action: { kind: 'view', view: 'profile', profileTab: 'sync' },
  });
  pushSection({
    uid: 'sec:profile',
    title: 'Trainer Profile',
    subtitle: 'Story objective, dex meters, badges, party, boxes & completion tracker',
    badge: 'Profile',
    badgeTone: 'gold',
    keywords: 'trainer profile badges living dex party boxes completion',
    codes: ['profile', 'trainer'],
    iconId: 'user',
    boost: 26,
    action: { kind: 'view', view: 'profile', profileTab: 'profile' },
  });
  pushSection({
    uid: 'sec:unova',
    title: 'Unova Connect (Cloud Saves & GTS)',
    subtitle: 'Cross-device cloud saves, community GTS listings & trainer leaderboard',
    badge: 'Tool',
    badgeTone: 'sky',
    keywords: 'unova connect cloud save gts leaderboard online mystery gift',
    codes: ['unova', 'gts'],
    iconId: 'globe',
    boost: 20,
    action: { kind: 'view', view: 'profile', profileTab: 'unova' },
  });
  pushSection({
    uid: 'sec:team',
    title: 'Team Builder & Type Coverage',
    subtitle: 'Inspect active party, synergy weaknesses & plan your 6-mon roster',
    badge: 'Tool',
    badgeTone: 'gold',
    keywords: 'team builder planner party coverage weaknesses synergy',
    codes: ['team'],
    iconId: 'bolt',
    boost: 22,
    action: { kind: 'view', view: 'profile', profileTab: 'team' },
  });
  pushSection({
    uid: 'sec:calc',
    title: 'Gen 5 Damage Calculator & Switch-In AI',
    subtitle: '16-roll damage calc, Mega forms, weather & post-KO AI switch predictor',
    badge: 'Tool',
    badgeTone: 'red',
    keywords: 'damage calculator calc ai switch in predictor rolls ohko 2hko',
    codes: ['calc', 'dmg'],
    iconId: 'swords',
    boost: 24,
    action: { kind: 'view', view: 'profile', profileTab: 'calc' },
  });
  pushSection({
    uid: 'sec:boxes',
    title: 'PC Boxes Inspector & Living Dex Organizer',
    subtitle: 'Browse all 40 PC boxes, filter IVs/shinies & export sorted Living Dex .sav',
    badge: 'Tool',
    badgeTone: 'amber',
    keywords: 'pc boxes storage living dex organizer sort export sav iv shiny',
    codes: ['boxes', 'pc', 'livingdex'],
    iconId: 'box',
    boost: 21,
    action: { kind: 'view', view: 'profile', profileTab: 'boxes' },
  });
  pushSection({
    uid: 'sec:shiny',
    title: 'Shiny Hunt Counter & Odds Tracker',
    subtitle: 'Gamepad/keyboard counter, PiP overlay, paused hunts & shiny dex',
    badge: 'Tool',
    badgeTone: 'gold',
    keywords: 'shiny hunt counter odds charm masuda dexnav pip',
    codes: ['shiny'],
    iconId: 'sparkle',
    boost: 21,
    action: { kind: 'view', view: 'profile', profileTab: 'shiny' },
  });
  pushSection({
    uid: 'sec:compare',
    title: 'Pokémon Comparator',
    subtitle: 'Compare up to 3 species side-by-side with stat winners & Damage Calc handoff',
    badge: 'Tool',
    badgeTone: 'gold',
    keywords: 'compare comparator side by side stats typing matchup',
    codes: ['compare'],
    iconId: 'shield',
    boost: 19,
    action: { kind: 'view', view: 'profile', profileTab: 'compare' },
  });
  pushSection({
    uid: 'sec:zones',
    title: 'Zone Explorer',
    subtitle: 'Browse every zone with progress bars, or rank routes by missing Dex species',
    badge: 'Tool',
    badgeTone: 'sky',
    keywords: 'zone explorer missing dex zones route recommender uncaught catch season all zones progress',
    codes: ['zones', 'explorer'],
    iconId: 'map',
    boost: 19,
    action: { kind: 'view', view: 'profile', profileTab: 'zones' },
  });
  pushSection({
    uid: 'sec:trainers',
    title: 'Trainer Battle Pokédex',
    subtitle: 'Search every trainer & boss, hide defeated fights, and open battle scouts',
    badge: 'Tool',
    badgeTone: 'red',
    keywords: 'trainer battle pokedex defeat tracker bosses hide completed gym leader',
    codes: ['trainers', 'battledex'],
    iconId: 'swords',
    boost: 20,
    action: { kind: 'view', view: 'profile', profileTab: 'trainers' },
  });
  pushSection({
    uid: 'sec:journal',
    title: 'Session Journal',
    subtitle: 'Timestamped catches, badge clears, difficulty changes & save sync log',
    badge: 'Tool',
    badgeTone: 'amber',
    keywords: 'session journal log catches badges history timeline',
    codes: ['journal'],
    iconId: 'clipboard',
    boost: 18,
    action: { kind: 'view', view: 'profile', profileTab: 'journal' },
  });
  pushSection({
    uid: 'sec:vault',
    title: 'Save Backup Vault',
    subtitle: 'Local IndexedDB .sav snapshots & restore',
    badge: 'Tool',
    badgeTone: 'emerald',
    keywords: 'save backup vault snapshots indexeddb restore',
    codes: ['vault'],
    iconId: 'save',
    boost: 19,
    action: { kind: 'view', view: 'profile', profileTab: 'vault' },
  });
  pushSection({
    uid: 'sec:patcher',
    title: '3DS CIA & NDS ROM Patcher',
    subtitle: 'In-browser client-side VCDIFF patcher for New 3DS .cia & DS .nds',
    badge: 'Tool',
    badgeTone: 'violet',
    keywords: '3ds cia nds rom patcher xdelta vcdiff build download install fbi',
    codes: ['patcher', 'cia'],
    iconId: 'install',
    boost: 24,
    action: { kind: 'view', view: 'patcher' },
  });
  pushSection({
    uid: 'sec:features',
    title: 'Vol. I, Unwritten & New 3DS Features',
    subtitle: 'Compare Base Boundless Black 2, Vol. I, Pokémon Unwritten (5 regions), and the New 3DS port',
    badge: 'Guide',
    badgeTone: 'sky',
    keywords:
      'features why play johto kanto sinnoh campaign vol1 unwritten trilogy vol. i enhanced layer ui improvements qol portable pc dexnav battle scan nuzlocke difficulty easy normal challenge level cap mega evolve touch hex following pokemon ost instant ui quick save bag auto-sort themes hilbert hilda overworld encounters strategy pokedex livesync patcher 3ds cia widescreen 60fps stereo zl fast forward xbrz boundless black 2 magickappy foundation every feature',
    codes: ['features', 'whats new', 'changelog', 'qol', '3ds'],
    iconId: 'sparkle',
    boost: 23,
    action: { kind: 'view', view: 'features' },
  });
  if (edition === 'unwritten') {
    pushSection({
      uid: 'sec:unwritten',
      title: 'Pokémon Unwritten: Complete Walkthrough (Unova, Johto, Kanto & Sinnoh)',
      subtitle: 'Act I Hilbert, Act II Rosa, Act III Johto, Connected Kanto, and Sinnoh Post Game',
      badge: 'Unwritten',
      badgeTone: 'emerald',
      keywords:
        'unwritten trilogy bw1 black 1 hilbert hilda timeskip pc boxes desert resort ancient key stone scolipite ecological succession route diffs burgh elesa clay skyla brycen drayden ghetsis reshiram kanto sinnoh 3ds exclusive',
      codes: ['unwritten', 'bw1', 'trilogy'],
      iconId: 'sparkle',
      boost: 23,
      action: { kind: 'view', view: 'guide', anchor: 'v3-ch-1' },
    });
    pushSection({
      uid: 'sec:kanto',
      title: 'Kanto · Eight Gyms & Cerulean Cave',
      subtitle:
        'Post Game Kanto: Brock, Misty, Lt. Surge, Erika, Janine, Sabrina, Blaine, Blue, 53 routes & 26 grottos',
      badge: 'Post Game',
      badgeTone: 'red',
      keywords:
        'kanto postgame pewter cerulean vermilion celadon fuchsia saffron seafoam viridian brock misty lt surge erika janine sabrina blaine blue mewtwo cerulean cave grottos',
      codes: ['kanto', 'cerulean', 'blue'],
      iconId: 'sparkle',
      boost: 22,
      action: { kind: 'view', view: 'guide', anchor: 'v3-kanto-1' },
    });
    pushSection({
      uid: 'sec:sinnoh',
      title: 'Sinnoh · Twinleaf to Battle Zone',
      subtitle:
        'Platinum Reforged in Unwritten: 8 Gyms, Distortion World, Cynthia, 5 Battle Frontier facilities & 18 legends',
      badge: 'Post Game',
      badgeTone: 'violet',
      keywords:
        'sinnoh platinum twinleaf oreburgh eterna hearthome veilstone pastoria canalave snowpoint sunyshore roark gardenia fantina maylene crasher wake byron candice volkner aaron bertha flint lucian cynthia cyrus distortion world giratina dialga palkia arceus battle frontier stark mountain heatran',
      codes: ['sinnoh', 'platinum', 'cynthia', 'frontier'],
      iconId: 'sparkle',
      boost: 22,
      action: { kind: 'view', view: 'guide', anchor: 'v3-sinnoh-1' },
    });
    for (const v3 of buildUnwrittenSearchRecords()) {
      pushSection({
        uid: v3.uid,
        title: v3.title,
        subtitle: v3.subtitle,
        badge: 'Unwritten',
        badgeTone: 'emerald',
        keywords: v3.keywords,
        codes: [...v3.codes],
        iconId: 'sparkle',
        boost: v3.boost,
        action: { kind: 'anchor', anchor: v3.anchor },
      });
    }
  }
  pushSection({
    uid: 'sec:methodology',
    title: 'Pokémon Unwritten Methodology',
    subtitle: 'How routes prepare you for Gym battles, how teams are built and how we check for fair answers',
    badge: 'Guide',
    badgeTone: 'sky',
    keywords:
      'research methodology balance statistics design doctrine difficulty laws comparison matrix matrices rom hacks radical red run bun habitats encounter building trainer teams movesets retypes type changes base stats learnsets counterplay feedback loops gpt sol astra claude gemini neon',
    codes: ['methodology', 'balance'],
    iconId: 'book',
    boost: 21,
    action: { kind: 'view', view: 'methodology' },
  });
  pushSection({
    uid: 'sec:credits',
    title: 'Credits, Patch Sources & Attributions',
    subtitle: 'Upstream ROM patches, 3DS build deps, recursive sources, AI & fan-project notice',
    badge: 'Guide',
    badgeTone: 'amber',
    keywords:
      'credits attribution sources license fan project disclaimer nintendo pokemon ai claude openai gpt sol astra codex gemini neon grok qwen3 apple foundation models pokeapi heartfelt gold trinsic64 platinum reforged smoldice anvil griseous platinum logdog2325 sinnoh unbound skeli tanstack lucide playwright vitest magickappy b4ya b4yaa livesync live sync autosync auto sync profile living dex landeel community guide shiny hunt obs overlay move tutors zone explorer android ios ost definitive collection charizardmt deluxe edition jukebox dialogue 3ds pokemon-unwritten 3ds_port pokebw2 ezequiel gabesud0 pokeplatinum unowncollectables frigate xbrz makerom bannertool pycgfx devkitpro pret cascade white drayano legacy buffel saft radical red research inspiration',
    codes: ['credits', 'about'],
    iconId: 'ribbon',
    boost: 20,
    action: { kind: 'view', view: 'credits' },
  });
  pushSection({
    uid: 'sec:tracker',
    title: 'Completion Progress Tracker',
    subtitle: 'Checklists for Gym Badges, Dex, Bosses, Items, TMs & Grottos',
    badge: 'Tool',
    badgeTone: 'emerald',
    keywords: 'progress tracker checklist completion percentage export backup',
    codes: ['tracker'],
    iconId: 'trophy',
    boost: 22,
    action: { kind: 'tracker' },
  });

  // Key Walkthrough Front-Matter Sections
  pushSection({
    uid: 'sec:difficulty',
    title: 'Difficulty Modes (Easy · Normal · Challenge)',
    subtitle: 'Compare level caps, AI rules, boss rosters & switch active mode',
    badge: 'Walkthrough',
    badgeTone: 'amber',
    keywords: 'difficulty easy normal challenge mode level cap nuzlocke rules',
    iconId: 'sliders',
    boost: 20,
    action: { kind: 'anchor', anchor: 'difficulty-select' },
  });
  pushSection({
    uid: 'sec:controls',
    title: 'Controls, Bag & QoL Options',
    subtitle: 'In-game shortcuts, DexNav, Auto-Run, Exp Share, Portable PC & settings',
    badge: 'Appendix',
    badgeTone: 'sky',
    keywords: 'controls options bag settings qol shortcuts dexnav portable pc exp share level cap',
    iconId: 'gamepad',
    boost: 20,
    action: { kind: 'anchor', anchor: 'controls-options' },
  });
  pushSection({
    uid: 'sec:typechart',
    title: '18×18 Type Effectiveness Chart',
    subtitle: 'Interactive offensive & dual-type defensive matchup matrix (incl. Fairy)',
    badge: 'Appendix',
    badgeTone: 'red',
    keywords: 'type chart effectiveness weakness resistance immunity fairy matrix',
    codes: ['types', 'typechart'],
    iconId: 'swords',
    boost: 25,
    action: { kind: 'anchor', anchor: 'type-chart-sec' },
  });
  pushSection({
    uid: 'sec:school',
    title: "Trainer's School  -  Mechanics & Competitive Primer",
    subtitle: 'Stats, Natures, IVs/EVs, Status, Weather/Terrain, Items, QoL & Shiny Odds',
    badge: 'Appendix',
    badgeTone: 'sky',
    keywords: 'trainers school stats natures iv ev training status weather terrain items shiny odds mechanics',
    iconId: 'school',
    boost: 21,
    action: { kind: 'anchor', anchor: 'trainers-school' },
  });
  pushSection({
    uid: 'sec:join-avenue',
    title: 'Join Avenue Guide',
    subtitle: 'Shop ranks, EV training Dojo, Nursery egg hatching & Antique Shop',
    badge: 'Walkthrough',
    badgeTone: 'emerald',
    keywords: 'join avenue dojo nursery raffle antique mart salon florist cafe',
    iconId: 'mart',
    boost: 18,
    action: { kind: 'anchor', anchor: 'join-avenue' },
  });

  // Dynamic Walkthrough Chapters from META.guideSections
  const seenGuideIds = new Set(['controls-options', 'type-chart-sec', 'trainers-school']);

  for (const sec of guideSections) {
    if (!sec?.id || seenGuideIds.has(sec.id)) {
      continue;
    }

    const raw = stripHeaderHtml(sec.headerHtml || '');
    const chMatch = /^ch-(\d+)$/.exec(sec.id);

    if (chMatch) {
      const chNum = chMatch[1];

      // Extract meaningful chapter title cleanly
      const cleaned = raw
        .replace(/^CHAPTER\s+\d+\s*·\s*/i, '')
        .replaceAll(/\bCap\s+Lv\s*\d+\b/gi, '')
        .replaceAll(/\s+/g, ' ')
        .trim();

      const capMatch = /(?:Cap\s+Lv|Lv)\s*\d+(?:[→–-]\d+)?/i.exec(raw);
      const badgeText = capMatch ? `Ch. ${chNum} · ${capMatch[0].replaceAll(/\s+/g, ' ')}` : `Chapter ${chNum}`;
      const titleParts = cleaned.split(/\s{2,}/);
      const shortTitle = `Chapter ${chNum}  -  ${(titleParts[0] || cleaned).slice(0, 74)}`;
      pushSection({
        uid: `sec:${sec.id}`,
        title: shortTitle,
        subtitle: raw.slice(0, 110),
        badge: badgeText,
        badgeTone: Number(chNum) >= 11 ? 'amber' : 'sky',
        keywords: `chapter ${chNum} ch ${chNum} walkthrough ${raw}`,
        codes: [`ch${chNum}`, `chapter${chNum}`],
        iconId: 'book',
        boost: 20,
        action: { kind: 'anchor', anchor: sec.id },
      });
    } else if (sec.id === 'unova-backtracking') {
      pushSection({
        uid: `sec:${sec.id}`,
        title: 'Unova Backtracking & HM / Super Rod Sweep',
        subtitle: 'Surf, Waterfall, Strength & Super Rod items and catches before Postgame',
        badge: 'Sweep',
        badgeTone: 'gold',
        keywords: `backtracking surf waterfall strength super rod sweep ${raw}`,
        codes: ['backtracking'],
        iconId: 'compass',
        boost: 21,
        action: { kind: 'anchor', anchor: sec.id },
      });
    } else if (raw) {
      pushSection({
        uid: `sec:${sec.id}`,
        title: raw.slice(0, 80),
        subtitle: 'Walkthrough Section',
        badge: 'Walkthrough',
        badgeTone: 'sky',
        keywords: raw,
        iconId: 'book',
        boost: 16,
        action: { kind: 'anchor', anchor: sec.id },
      });
    }
  }

  // Reference Appendices (A–I from META.refSections + J/K/L from ReferenceExtras)
  const REF_META: Record<
    string,
    { title: string; subtitle: string; badge: string; keywords: string; iconId: string; codes?: Array<string> }
  > = {
    'app-tms': {
      title: 'Appendix A  -  Complete TM01–TM199 Directory',
      subtitle: 'All 199 TMs & HMs with exact locations, shops, moves & types',
      badge: 'Appendix A',
      keywords: 'tm hm technical machine hidden machine directory list all 199',
      iconId: 'tm',
      codes: ['tms', 'hms', 'appendixa'],
    },
    'app-grottos': {
      title: 'Appendix B  -  Hidden Grottos Compendium (All 20)',
      subtitle: 'Every Hidden Ability Pokémon, rare item & shard spawn table across all 20 grottos',
      badge: 'Appendix B',
      keywords: 'hidden grotto grottos hidden ability ha spawn table routes',
      iconId: 'grotto',
      codes: ['grottos', 'appendixb'],
    },
    'app-econ': {
      title: 'Appendix C  -  PokéMart & Shop Directory (56 Marts)',
      subtitle: 'Complete shop inventory, badge unlocks, BP vendors & prices',
      badge: 'Appendix C',
      keywords: 'pokemart mart shop store buy vendor bp prices economy mall nine',
      iconId: 'mart',
      codes: ['marts', 'shops', 'appendixc'],
    },
    'app-moves': {
      title: 'Appendix D  -  Complete Moves Directory',
      subtitle: 'Filterable table of all moves with BP, Acc, PP, category & Unwritten changes',
      badge: 'Appendix D',
      keywords: 'moves directory table attack power accuracy pp status physical special',
      iconId: 'bolt',
      codes: ['moves', 'appendixd'],
    },
    'app-legends': {
      title: 'Appendix E  -  Static Legendaries, Mythicals & Gifts',
      subtitle: '148 static encounters, Ultra Beasts, roaming legendaries & gift Pokémon',
      badge: 'Appendix E',
      keywords: 'legendary legendaries mythical ultra beasts gift static encounters',
      iconId: 'legend',
      codes: ['legendaries', 'gifts', 'appendixe'],
    },
    'app-trades': {
      title: 'Appendix F  -  In-Game Trades Compendium (35 Trades)',
      subtitle: 'All NPC trade offers, requested Pokémon, held items & locations',
      badge: 'Appendix F',
      keywords: 'in game trades npc trade offers',
      iconId: 'trade',
      codes: ['trades', 'appendixf'],
    },
    'app-megastones': {
      title: 'Appendix G  -  Mega Stones, Form Items & Key Tools',
      subtitle: 'All 324 Mega Stones, evolution items, form changers & competitive gear',
      badge: 'Appendix G',
      keywords: 'mega stone megastones form items key tools competitive vendors evo items',
      iconId: 'mega',
      codes: ['megastones', 'appendixg'],
    },
    'app-secrets': {
      title: 'Appendix H  -  Hidden Secrets, Ultra Warp Ride & Venues',
      subtitle: 'Secret bosses, Ultra Warp Ride, PWT unlocks & hidden events',
      badge: 'Appendix H',
      keywords: 'secrets ultra warp ride hidden bosses cameo easter eggs venues',
      iconId: 'sparkle',
      codes: ['secrets', 'appendixh'],
    },
    'app-parity-ref': {
      title: 'Appendix I  -  Wild Held Items, Shiny Odds & 25-Nature Matrix',
      subtitle: 'Thief/Compound Eyes held item farming, shiny rates & full nature chart',
      badge: 'Appendix I',
      keywords: 'wild held items thief covet compound eyes shiny odds nature chart matrix',
      iconId: 'stats',
      codes: ['natures', 'wildheld', 'appendixi'],
    },
  };

  for (const sec of refSections) {
    const info = REF_META[sec.id];

    if (info) {
      pushSection({
        uid: `sec:${sec.id}`,
        title: info.title,
        subtitle: info.subtitle,
        badge: info.badge,
        badgeTone: 'violet',
        keywords: info.keywords,
        codes: info.codes,
        iconId: info.iconId,
        boost: 22,
        action: { kind: 'anchor', anchor: sec.id },
      });
    } else {
      const raw = stripHeaderHtml(sec.headerHtml || '');

      if (raw) {
        pushSection({
          uid: `sec:${sec.id}`,
          title: raw.slice(0, 82),
          subtitle: 'Reference Appendix',
          badge: 'Reference',
          badgeTone: 'violet',
          keywords: raw,
          iconId: 'book',
          boost: 18,
          action: { kind: 'anchor', anchor: sec.id },
        });
      }
    }
  }

  // Svelte ReferenceExtras Appendices (J, K)
  pushSection({
    uid: 'sec:app-tutors',
    title: 'Appendix J  -  Move Tutors & Shard Farming (69 Moves)',
    subtitle: 'Driftveil, Lentimas, Humilau, Nacrene & Special Move Tutors + shard sources',
    badge: 'Appendix J',
    badgeTone: 'sky',
    keywords: 'move tutors red shard blue shard yellow shard green shard driftveil lentimas humilau nacrene',
    codes: ['tutors', 'shards', 'appendixj'],
    iconId: 'school',
    boost: 24,
    action: { kind: 'anchor', anchor: 'app-tutors' },
  });
  pushSection({
    uid: 'sec:app-facilities',
    title: 'Appendix K  -  Battle Facilities & 230 Trainer Rosters',
    subtitle: 'Battle Subway, PWT, Black Tower, White Treehollow, Big Stadium, Royal Unova & Ferris Wheel',
    badge: 'Appendix K',
    badgeTone: 'gold',
    keywords:
      'battle facilities subway pwt world tournament black tower white treehollow stadium court royal unova ferris wheel',
    codes: ['facilities', 'pwt', 'subway', 'appendixk'],
    iconId: 'trophy',
    boost: 23,
    action: { kind: 'anchor', anchor: 'app-facilities' },
  });

  return entries;
}

function cleanSrcLabel(rawSrc: string): string {
  return (
    rawSrc
      .split('||')[0]
      ?.replace(/^[^\w#]+/u, '')
      .replace(/\s*\(PokéMart\s*#\d+\)\s*$/i, '')
      .trim() || ''
  );
}

/** Build the unified in-memory search index across all loaded datasets. */
export function buildUniversalSearchIndex(input: SearchBuildInput): Array<SearchEntry> {
  const entries: Array<SearchEntry> = [];
  const types = input.types || [];
  const catLabels = input.catLabels || CAT_LABELS_DEFAULT;
  const mapKeySet = isSet(input.mapKeys) ? input.mapKeys : new Set(input.mapKeys || []);
  const resolveAliases =
    input.speciesAliases ?? (ALIAS_LANGS.some((lang) => isLangPackLoaded(lang)) ? loadedSpeciesAliases : undefined);

  // Build moveId -> TM code & tutor metadata maps for cross-linking
  const moveToTm = new Map<number, string>();

  for (const rec of Object.values(input.tmStd || {})) {
    if (Array.isArray(rec) && rec[3] !== null && rec[3] !== undefined) {
      moveToTm.set(Number(rec[3]), String(rec[0]));
    }
  }

  for (const rec of Object.values(input.tmExt || {})) {
    if (Array.isArray(rec) && rec[3] !== null && rec[3] !== undefined) {
      moveToTm.set(Number(rec[3]), String(rec[0]));
    }
  }

  const moveToTutor = new Map<number, { location: string; color: string; cost: number }>();

  if (input.tutors?.tutors) {
    for (const tu of input.tutors.tutors) {
      moveToTutor.set(Number(tu.id), { location: tu.location, color: tu.color, cost: tu.cost });
    }
  }

  // Build TM/HM location lookups from ITEMS_DB (and MAPS_META pins as fallback) so TM search results always show exact pickup/mart/gym sources.
  const { items, locations } = campaignItems(input.itemsDb || {}, input.edition ?? 'unwritten');
  function itemSources(key: string, row: ItemRow) {
    const base = Array.isArray(row[4]) ? row[4].map(String) : [];
    const pickups = locations.get(key);
    return pickups
      ? [
          ...pickups.map((p) => (/^[th]m[0-9]+$/.test(key) ? pickupDestination(p) : pickupLabel(p) + ' · ' + p.detail)),
          ...base,
        ]
      : base;
  }
  const tmCodeToLocation = new Map<string, string>();
  const moveToTmLocation = new Map<number, string>();

  for (const [ik, it] of Object.entries(items)) {
    if (!Array.isArray(it) || !it[0]) {
      continue;
    }
    const nameStr = String(it[0]);
    const tmMatch = /^(TM|HM)0?(\d{1,3})\b/i.exec(nameStr);
    const srcs: Array<string> = itemSources(ik, it);
    const tmMid = Number(it[5] || 0);
    const firstLoc = srcs.length > 0 ? cleanSrcLabel(srcs[0] || '') : '';
    if (firstLoc) {
      if (tmMid > 0 && !moveToTmLocation.has(tmMid)) {
        moveToTmLocation.set(tmMid, firstLoc);
      }
      if (tmMatch) {
        const canonical = `${(tmMatch[1] ?? '').toLowerCase()}${(tmMatch[2] ?? '').padStart(2, '0')}`;
        if (!tmCodeToLocation.has(canonical)) {
          tmCodeToLocation.set(canonical, firstLoc);
        }
        if (!tmCodeToLocation.has(ik)) {
          tmCodeToLocation.set(ik, firstLoc);
        }
      }
    }
  }

  for (const mapMeta of Object.values(input.mapsMeta || {})) {
    const zoneTitle = String(mapMeta?.t || '').trim();
    if (!zoneTitle || !Array.isArray(mapMeta?.p)) {
      continue;
    }
    for (const pin of mapMeta.p) {
      const candidates: Array<string> = [];
      if (pin?.it) {
        candidates.push(String(pin.it));
      }
      if (pin?.l) {
        candidates.push(String(pin.l));
      }
      if (Array.isArray(pin?.its)) {
        for (const row of pin.its) {
          if (row?.[1]) {
            candidates.push(String(row[1]));
          }
        }
      }
      for (const raw of candidates) {
        const m = /\b(TM|HM)0?(\d{1,3})\b/i.exec(raw);
        if (m) {
          const canonical = `${(m[1] ?? '').toLowerCase()}${(m[2] ?? '').padStart(2, '0')}`;
          if (!tmCodeToLocation.has(canonical)) {
            tmCodeToLocation.set(canonical, zoneTitle);
          }
        }
      }
    }
  }

  // 1. Guide Sections & Companion Tools
  entries.push(...buildStaticGuideEntries(input.edition ?? 'unwritten', input.guideSections, input.refSections));

  // 2. Pokémon (DEX_IDX or DEX)
  for (const p of input.dexList || []) {
    if (!p?.n) {
      continue;
    }

    const dexStr = String(p.d || 0);
    const dexPad = dexStr.padStart(3, '0');
    const typeNames = (p.t || []).map((ti) => types[ti] || '').filter(Boolean);
    const abList = (p.ab || []).filter(Boolean);
    const bst = Array.isArray(p.st) ? p.st[6] : Array.isArray(p.bs) ? p.bs.reduce((a, b) => a + b, 0) : 0;
    const isMega = Boolean(p.m);
    const isRetyped = Boolean(p['r'] || p.rt);
    const isLegend = Boolean(p.lg);
    const isCosmForm = /\(Form\s*\d+\)$/i.test(p.n);

    const tags: Array<string> = [];

    if (isMega) {
      tags.push('mega evolution');
    }

    if (isRetyped) {
      tags.push('retyped changed');
    }

    if (isLegend) {
      tags.push('legendary mythical');
    }

    if (p['ms']) {
      tags.push(String(p['ms']));
    }

    const subtitleParts = [`#${dexPad}`, typeNames.join(' / '), bst ? `BST ${bst}` : ''].filter(Boolean);

    const badge = isMega ? 'Mega' : isRetyped ? 'Retyped' : isLegend ? 'Legend' : `#${dexPad}`;
    const badgeTone: SearchEntry['badgeTone'] = isMega ? 'violet' : isRetyped ? 'amber' : isLegend ? 'gold' : 'default';

    const codes = [dexStr, dexPad, `#${dexStr}`, `#${dexPad}`];

    if (p['ms']) {
      codes.push(compactSearchText(p['ms']));
    }

    let aliases: Array<string> = [];

    try {
      if (resolveAliases) {
        aliases = resolveAliases(p.n);
      }
    } catch {
      /* ignore storage error */
    }

    entries.push({
      uid: `mon:${p.i}`,
      cat: 'pokemon',
      title: p.n,
      subtitle: subtitleParts.join(' · '),
      badge,
      badgeTone,
      codes,
      titleNorm: normalizeSearchText(p.n),
      titleCompact: compactSearchText(p.n),
      metaNorm: normalizeSearchText(
        `${typeNames.join(' ')} ${abList.join(' ')} ${p['ct'] || p.cat || ''} ${tags.join(' ')} #${dexPad} ${dexStr} ${aliases.join(' ')}`,
      ),
      descNorm: normalizeSearchText(p['ds'] || p.desc || ''),
      aliasNorm: aliases.length > 0 ? normalizeAliasText(aliases.join(' ')) : undefined,
      boost: isCosmForm ? -6 : isMega ? 10 : isLegend ? 12 : 14,
      monSprite: p.s || undefined,
      typeIds: p.t || [],
      trkKey: `mon:${p.i}`,
      action: { kind: 'dex', id: p.i },
    });
  }

  // 3. Moves (MOVES + TM + Tutor links)
  for (const [midStr, mv] of Object.entries(input.moves || {})) {
    if (!Array.isArray(mv) || !mv[0]) {
      continue;
    }

    const mid = Number(midStr);
    const [nm, tp, cat, bp, acc, pp, desc, rxNote, tmField] = mv;
    const tmCode = String(
      tmField || (input.edition === 'unwritten' && hiddenMachine(mid)) || moveToTm.get(mid) || '',
    ).trim();
    const tutor = moveToTutor.get(mid);
    const typeName = types[tp] || 'Normal';
    const catName = catLabels[cat] || 'Status';
    const bpStr = bp > 1 ? `BP ${bp}` : bp === 1 ? 'Var' : 'Status';
    const accStr = acc >= 1 && acc <= 100 ? `${acc}%` : ' - ';

    const tmCodeNorm = tmCode ? compactSearchText(tmCode) : '';
    const tmLoc = moveToTmLocation.get(mid) || (tmCodeNorm ? tmCodeToLocation.get(tmCodeNorm) : undefined) || '';

    const subParts = [
      typeName,
      catName,
      bpStr,
      acc >= 1 && acc <= 100 ? `Acc ${accStr}` : '',
      pp ? `PP ${pp}` : '',
    ].filter(Boolean);

    if (tmCode && tmLoc) {
      subParts.push(`${tmCode}: ${tmLoc}`);
    }

    if (tutor) {
      subParts.push(`Tutor: ${tutor.location}`);
    }

    const codes: Array<string> = [];

    if (tmCode) {
      codes.push(compactSearchText(tmCode));
      // Also allow "tm1" for "TM01"
      const m = /^(TM|HM)0(\d)$/i.exec(tmCode);

      if (m) {
        codes.push(`${(m[1] ?? '').toLowerCase()}${m[2] ?? ''}`);
      }
    }

    const badge = tmCode || (tutor ? 'Tutor' : typeName);
    const badgeTone: SearchEntry['badgeTone'] = tmCode ? 'sky' : tutor ? 'emerald' : 'default';

    entries.push({
      uid: `move:${mid}`,
      cat: 'move',
      title: String(nm),
      subtitle: subParts.join(' · '),
      badge,
      badgeTone,
      codes,
      titleNorm: normalizeSearchText(nm),
      titleCompact: compactSearchText(nm),
      metaNorm: normalizeSearchText(
        `${typeName} ${catName} ${tmCode} ${tmLoc} ${rxNote || ''} ${tutor ? `tutor ${tutor.location} ${tutor.color} shard` : ''}`,
      ),
      descNorm: normalizeSearchText(desc || ''),
      boost: tmCode ? 13 : tutor ? 11 : 9,
      typeIds: [Number(tp)],
      moveCat: Number(cat),
      action: { kind: 'move', id: mid },
    });
  }

  // 4. Items & TMs (ITEMS_DB)
  for (const [ik, it] of Object.entries(items)) {
    if (!Array.isArray(it) || !it[0]) {
      continue;
    }

    const [nm, prRx, , desc, , tmMid, megaPersonalIndex] = it;
    const nameStr = String(nm);
    const srcList: Array<string> = itemSources(ik, it);

    const firstSrcRaw = srcList[0] ? cleanSrcLabel(srcList[0]) : '';
    const tmMatchEarly = /^(TM|HM)0?(\d{1,3})\b/i.exec(nameStr);
    const tmCanonical = tmMatchEarly
      ? `${(tmMatchEarly[1] ?? '').toLowerCase()}${(tmMatchEarly[2] ?? '').padStart(2, '0')}`
      : '';
    const firstSrc =
      firstSrcRaw ||
      (tmCanonical ? tmCodeToLocation.get(tmCanonical) || '' : '') ||
      (Number(tmMid) > 0 ? moveToTmLocation.get(Number(tmMid)) || '' : '');

    const isTm = /^(TM|HM)\d+/i.test(nameStr);
    const isMegaStone = Number(megaPersonalIndex) > 0;

    let tmMoveName = '';
    const tmMoveRow = Number(tmMid) > 0 ? input.moves?.[String(tmMid)] : undefined;

    if (tmMoveRow?.[0]) {
      tmMoveName = String(tmMoveRow[0]);
    }

    const subParts: Array<string> = [];

    if (tmMoveName && !isTm) {
      subParts.push(tmMoveName);
    }

    const price = Number(prRx) > 0 ? `₽${Number(prRx).toLocaleString()}` : '';

    if (price) {
      subParts.push(price);
    }

    if (firstSrc) {
      subParts.push(firstSrc);
    } else if (desc) {
      subParts.push(String(desc).slice(0, 72));
    }

    const codes = [ik];
    const tmMatch = /^(TM|HM)0?(\d{1,3})\b/i.exec(nameStr);

    if (tmMatch) {
      codes.push(
        `${(tmMatch[1] ?? '').toLowerCase()}${(tmMatch[2] ?? '').padStart(2, '0')}`,
        `${(tmMatch[1] ?? '').toLowerCase()}${Number(tmMatch[2] ?? '')}`,
      );
    }

    entries.push({
      uid: `item:${ik}`,
      cat: 'item',
      title:
        tmMoveName && isTm && !nameStr.toLowerCase().includes(tmMoveName.toLowerCase())
          ? `${nameStr}  -  ${tmMoveName}`
          : nameStr,
      subtitle: subParts.join(' · ') || 'Item',
      badge: isMegaStone ? 'Mega Stone' : isTm ? 'TM / HM' : price || 'Item',
      badgeTone: isMegaStone ? 'violet' : isTm ? 'sky' : 'default',
      codes,
      titleNorm: normalizeSearchText(tmMoveName && isTm ? `${nameStr} ${tmMoveName}` : nameStr),
      titleCompact: compactSearchText(nameStr),
      metaNorm: normalizeSearchText(`${tmMoveName} ${isMegaStone ? 'mega stone' : ''} ${srcList.join(' ')}`),
      descNorm: normalizeSearchText(desc || ''),
      boost: isMegaStone ? 12 : isTm ? 10 : 8,
      itemIcon: ik,
      iconId: isMegaStone ? 'mega' : isTm ? 'tm' : 'bag',
      action: { kind: 'item', id: ik },
    });
  }

  // 5. Abilities (ABILITIES_DB)
  for (const [ak, ab] of Object.entries(input.abilitiesDb || {})) {
    if (!Array.isArray(ab) || !ab[0]) {
      continue;
    }

    const [nm, desc] = ab;
    entries.push({
      uid: `ab:${ak}`,
      cat: 'ability',
      title: String(nm),
      subtitle: String(desc || 'Battle Ability'),
      badge: 'Ability',
      badgeTone: 'emerald',
      codes: [ak],
      titleNorm: normalizeSearchText(nm),
      titleCompact: compactSearchText(nm),
      metaNorm: 'ability talent',
      descNorm: normalizeSearchText(desc || ''),
      boost: 10,
      iconId: 'dna',
      action: { kind: 'ability', id: ak },
    });
  }

  // 6. Trainers & Bosses (deduplicated across Normal/Challenge pairs & starter variants)
  const seenTrainerKey = new Set<string>();

  const trainerList = Object.entries(input.trainers || {}).sort((a, b) => {
    const ap = Number(a[1]?.p || 0);
    const bp = Number(b[1]?.p || 0);

    if (bp !== ap) {
      return bp - ap;
    }

    const aNorm = /\(Normal\)\s*$/i.test(String(a[1]?.n || '')) ? 0 : 1;
    const bNorm = /\(Normal\)\s*$/i.test(String(b[1]?.n || '')) ? 0 : 1;

    if (aNorm !== bNorm) {
      return aNorm - bNorm;
    }

    return Number(a[0]) - Number(b[0]);
  });

  for (const [tid, tr] of trainerList) {
    if (!tr?.n) {
      continue;
    }

    const baseName = cleanTrainerName(tr.n);
    const role = cleanTrainerRole(tr.r);
    const loc = String(tr.loc || '').trim();
    const ch = String(tr.ch || '').trim();
    const anchor = String(tr.a || '').trim();

    // Collapse (Normal)/(Challenge) pairs and exact starter-variant triplicates cleanly
    const dedupKey = `${baseName.toLowerCase()}|${role.toLowerCase()}|${loc.toLowerCase()}|${anchor.toLowerCase()}`;

    if (seenTrainerKey.has(dedupKey)) {
      continue;
    }

    seenTrainerKey.add(dedupKey);

    const prio = Number(tr.p || 0);
    const isMajor = prio >= 3;
    const isMid = prio === 2;
    const fmt = String(tr.f || 'SINGLE').toUpperCase();
    const fmtTag = fmt === 'SINGLE' ? '' : fmt.charAt(0) + fmt.slice(1).toLowerCase();

    const subParts: Array<string> = [];

    if (role && role.toLowerCase() !== baseName.toLowerCase()) {
      subParts.push(role);
    }

    if (loc && loc.toLowerCase() !== role.toLowerCase()) {
      subParts.push(loc);
    }

    if (ch) {
      subParts.push(ch);
    }

    if (fmtTag) {
      subParts.push(fmtTag);
    }

    entries.push({
      uid: `tr:${tid}`,
      cat: 'trainer',
      title: baseName,
      subtitle: subParts.join(' · ') || 'Trainer Battle',
      badge: tr.tough?.label || (tr.lesson ? 'Specialist' : isMajor ? 'Boss' : isMid ? 'Key Battle' : ch || 'Trainer'),
      badgeTone: isMajor ? 'gold' : isMid || tr.tough ? 'amber' : 'default',
      codes: [tid, anchor].flatMap((code) => (code ? [compactSearchText(code)] : [])),
      titleNorm: normalizeSearchText(baseName),
      titleCompact: compactSearchText(baseName),
      metaNorm: normalizeSearchText(
        `${role} ${loc} ${ch} ${fmt} ${tr.tough ? `tough challenging challenge ${tr.tough.label} ${tr.tough.title} ${tr.tough.window} ${tr.tough.prize} ${tr.tough.plan} ${tr.tough.responses.join(' ')} ${tr.tough.tip} ${tr.tough.access} ${tr.tough.rest}` : tr.lesson ? `specialist ${tr.lesson}` : ''} ${isMajor ? 'boss gym leader elite four champion' : ''}`,
      ),
      descNorm: normalizeSearchText(tr.loadouts ?? ''),
      boost: isMajor ? 18 : isMid ? 12 : tr.tough ? 9 : prio === 1 ? 6 : 2,
      trSprite: tr.s !== null && tr.s !== undefined && tr.s >= 0 ? String(tr.s) : undefined,
      iconId: 'user',
      trkKey: anchor.startsWith('boss-') ? `boss:${anchor.slice(5)}` : `tr:${tid}`,
      action: { kind: 'trainer', id: tid, anchor: anchor || undefined },
    });
  }

  // 7. Locations & 3D Route Maps (MAPS_META + WorldMap nodes)
  const seenLocAnchors = new Set<string>();

  const mapEntries = Object.entries(input.mapsMeta || {}).sort(
    (a, b) => (Number(a[0]) >= 90_000 ? 1 : 0) - (Number(b[0]) >= 90_000 ? 1 : 0),
  );

  for (const [zid, m] of mapEntries) {
    if (!m?.t) {
      continue;
    }

    const anchor = `zone-${zid}`;
    seenLocAnchors.add(anchor);
    const zidNum = Number(zid);
    const isJohto = zidNum >= 1000 && zidNum < 90_000;
    const region = isJohto ? 'Johto' : 'Unova';
    const pins = Array.isArray(m.p) ? m.p : [];
    const pinTerms: Array<string> = [];
    let itemCount = 0;
    let warpCount = 0;

    for (const pin of pins) {
      if (pin.k === 'item' || pin.k === 'hidden' || pin.k === 'later') {
        itemCount++;
      }

      if (pin.k === 'warp') {
        warpCount++;
      }

      if (pin.l) {
        pinTerms.push(String(pin.l));
      }

      if (pin.it) {
        pinTerms.push(String(pin.it));
      }
    }

    const subParts: Array<string> = [];

    if (m.s) {
      subParts.push(m.s);
    } else {
      subParts.push(region);
    }

    if (itemCount > 0) {
      subParts.push(`${itemCount} item${itemCount === 1 ? '' : 's'}`);
    }

    if (warpCount > 0) {
      subParts.push(`${warpCount} link${warpCount === 1 ? '' : 's'}`);
    }

    const has3dMap = mapKeySet.has(zid);

    entries.push({
      uid: `loc:${zid}`,
      cat: 'location',
      title: m.t,
      subtitle: subParts.join(' · '),
      badge: region,
      badgeTone: isJohto ? 'amber' : 'sky',
      codes: [zid, `zone${zid}`],
      titleNorm: normalizeSearchText(m.t),
      titleCompact: compactSearchText(m.t),
      metaNorm: normalizeSearchText(`${m.s || ''} ${region} location route city map`),
      descNorm: normalizeSearchText(pinTerms.slice(0, 18).join(' ')),
      boost: zidNum < 90_000 ? 11 : 6,
      iconId: 'pin',
      mapZid: has3dMap ? zid : undefined,
      action: { kind: 'anchor', anchor, mapZid: has3dMap ? zid : undefined },
    });
  }

  // Merge any WorldMap nodes whose anchor isn't already represented in MAPS_META
  appendWorldMapEntries(entries, seenLocAnchors, input.worldMap);

  return entries;
}

function appendWorldMapEntries(
  entries: Array<SearchEntry>,
  seenLocAnchors: Set<string>,
  worldMap?: WorldMapDataset | null,
): void {
  if (!worldMap?.regions) {
    return;
  }

  for (const regKey of ['unova', 'johto'] as const) {
    const reg = worldMap.regions[regKey];

    if (!reg) {
      continue;
    }

    const regLabel = regKey === 'johto' ? 'Johto' : 'Unova';

    for (const node of reg.nodes || []) {
      if (!node.name || (node.anchor && seenLocAnchors.has(node.anchor))) {
        continue;
      }

      if (node.anchor) {
        seenLocAnchors.add(node.anchor);
      }

      entries.push({
        uid: `loc:wm:${node.id}`,
        cat: 'location',
        title: node.name,
        subtitle: `${regLabel} · ${node.type.charAt(0).toUpperCase() + node.type.slice(1)}`,
        badge: regLabel,
        badgeTone: regKey === 'johto' ? 'amber' : 'sky',
        codes: [compactSearchText(node.id)],
        titleNorm: normalizeSearchText(node.name),
        titleCompact: compactSearchText(node.name),
        metaNorm: normalizeSearchText(`${regLabel} ${node.type} ${(node.tms || []).join(' ')}`),
        descNorm: '',
        boost: 10,
        iconId: 'map',
        action: { kind: 'anchor', anchor: node.anchor || 'toc' },
      });
    }
  }
}

/**
 * Incrementally enrich an existing base search index with Move Tutor metadata and
 * World Map location nodes without rebuilding Pokémon, items, abilities, or trainers.
 */
export function enrichUniversalSearchIndex(
  baseIndex: ReadonlyArray<SearchEntry>,
  opts: { tutors?: TutorsDataset | null | undefined; worldMap?: WorldMapDataset | null | undefined },
): Array<SearchEntry> {
  const moveToTutor = new Map<number, { location: string; color: string; cost: number }>();

  if (opts.tutors?.tutors) {
    for (const tu of opts.tutors.tutors) {
      moveToTutor.set(Number(tu.id), { location: tu.location, color: tu.color, cost: tu.cost });
    }
  }

  const hasWorldMap = Boolean(opts.worldMap?.regions);

  if (moveToTutor.size === 0 && !hasWorldMap) {
    return baseIndex.slice();
  }

  const seenLocAnchors = hasWorldMap ? new Set<string>() : null;
  const out: Array<SearchEntry> = [];

  for (const entry of baseIndex) {
    if (seenLocAnchors && entry.cat === 'location' && entry.action.anchor) {
      seenLocAnchors.add(entry.action.anchor);
    }

    if (entry.cat === 'move' && moveToTutor.size > 0 && !entry.subtitle.includes('Tutor: ')) {
      const tutor = moveToTutor.get(Number(entry.action.id));

      if (tutor) {
        const hasTm = entry.badgeTone === 'sky';
        const tutorMeta = normalizeSearchText(`tutor ${tutor.location} ${tutor.color} shard`);
        out.push({
          ...entry,
          subtitle: entry.subtitle ? `${entry.subtitle} · Tutor: ${tutor.location}` : `Tutor: ${tutor.location}`,
          badge: hasTm ? entry.badge : 'Tutor',
          badgeTone: hasTm ? 'sky' : 'emerald',
          metaNorm: entry.metaNorm ? `${entry.metaNorm} ${tutorMeta}` : tutorMeta,
          boost: hasTm ? 13 : 11,
        });
        continue;
      }
    }

    out.push(entry);
  }

  if (seenLocAnchors) {
    appendWorldMapEntries(out, seenLocAnchors, opts.worldMap);
  }

  return out;
}

/** Score a single entry against parsed query tokens; returns 0 if it does not match. */
function scoreSearchEntry(
  entry: SearchEntry,
  normQuery: string,
  compactQuery: string,
  tokens: Array<string>,
  aliasQuery = '',
): number {
  if (aliasQuery && entry.aliasNorm && (!normQuery || tokens.length === 0)) {
    // Non-Latin queries (e.g. Japanese) normalize to nothing above; match localized names directly
    if (entry.aliasNorm === aliasQuery) {
      return 900 + entry.boost;
    }

    if (isWordBoundaryMatch(entry.aliasNorm, aliasQuery)) {
      return 600 + entry.boost;
    }

    if (entry.aliasNorm.includes(aliasQuery)) {
      return 300 + entry.boost;
    }

    return 0;
  }

  if (!normQuery || tokens.length === 0) {
    return 0;
  }

  let score = 0;

  // Every token must match somewhere (AND semantics for crisp multi-word filtering like "ice priority" or "steel fairy")
  let tokenTotal = 0;
  let allInTitle = true;

  for (const tok of tokens) {
    const tokCompact = tok.includes('#') ? tok.replaceAll('#', '') : tok;
    let best: number;

    if (entry.titleNorm === tok || (tokCompact.length >= 2 && entry.titleCompact === tokCompact)) {
      best = 320;
    } else if (tokCompact && entry.codes.includes(tokCompact)) {
      best = 290;
    } else if (entry.titleNorm.startsWith(tok)) {
      best = 240;
    } else {
      best = wordScore(entry.titleNorm, tok, 220, 185, 135);
      if (best < 140 && tokCompact.length >= 3 && entry.titleCompact.includes(tokCompact)) {
        best = 140;
      }
    }
    if (best === 0) {
      allInTitle = false;
      best = wordScore(entry.metaNorm, tok, 95, 75, 50);
      if (!best && entry.descNorm) {
        best = wordScore(entry.descNorm, tok, 36, 36, 22);
      }
      if (best === 0 && hasFuzzyWordMatch(entry.titleNorm, tok)) {
        best = 40;
      }
    }

    if (best === 0) {
      return 0;
    }

    tokenTotal += best;
  }

  // Fast exact / code match bonuses
  const exactTitle = entry.titleNorm === normQuery || (compactQuery.length >= 2 && entry.titleCompact === compactQuery);
  const exactCode = compactQuery.length > 0 && entry.codes.includes(compactQuery);

  if (exactTitle) {
    score += 1200;
  } else if (exactCode) {
    score += 1050;
  } else if (
    entry.titleNorm.startsWith(normQuery) ||
    (compactQuery.length >= 2 && entry.titleCompact.startsWith(compactQuery))
  ) {
    score += 780;
  } else if (isWordBoundaryMatch(entry.titleNorm, normQuery)) {
    score += 640;
  }

  score += tokenTotal;

  if (allInTitle && tokens.length > 1) {
    score += 120;
  }

  // Prefer shorter exact-feeling titles when tie-breaking prefix matches ("Route 2" over "Route 20" / "Route 21")
  const lengthPenalty = Math.min(40, Math.floor(entry.title.length * 0.45));

  return Math.max(1, score + entry.boost - lengthPenalty);
}

function compareSearchResults(a: SearchResultItem, b: SearchResultItem): number {
  const scoreDiff = b.score - a.score;

  if (scoreDiff !== 0) {
    return scoreDiff;
  }

  const at = a.entry.titleNorm;
  const bt = b.entry.titleNorm;

  if (at !== bt) {
    return at < bt ? -1 : 1;
  }

  return a.entry.title < b.entry.title ? -1 : a.entry.title > b.entry.title ? 1 : 0;
}

// Index snapshots are replaced on rebuild. Retain only the latest ranking for the category tabs.
const rankings = new WeakMap<
  Array<SearchEntry>,
  { rawQuery: string; length: number; counts: SearchQueryResult['counts']; items: Array<SearchResultItem> }
>();
/** Query the universal search index with category counts and top-ranked matches. */
export function queryUniversalSearch(
  index: Array<SearchEntry>,
  rawQuery: string,
  activeCat: SearchCategory = 'all',
  limit = 48,
): SearchQueryResult {
  const { forcedCat, normQuery, compactQuery, tokens, aliasQuery } = parseSearchQuery(rawQuery);
  const effectiveCat: SearchCategory = forcedCat || activeCat;

  const counts: Record<SearchCategory, number> = {
    all: 0,
    pokemon: 0,
    move: 0,
    item: 0,
    ability: 0,
    trainer: 0,
    location: 0,
    section: 0,
  };

  if ((!normQuery || tokens.length === 0) && !aliasQuery) {
    return { items: [], counts, totalMatches: 0, tokens: [] };
  }

  let ranking = rankings.get(index);
  if (!ranking || ranking.rawQuery !== rawQuery || ranking.length !== index.length) {
    const items: Array<SearchResultItem> = [];
    for (const entry of index) {
      const score = scoreSearchEntry(entry, normQuery, compactQuery, tokens, aliasQuery);
      if (score <= 0) {
        continue;
      }
      counts.all++;
      counts[entry.cat]++;
      items.push({ entry, score });
    }
    items.sort(compareSearchResults);
    ranking = { rawQuery, length: index.length, counts, items };
    rankings.set(index, ranking);
  }
  const totalMatches = ranking.counts[effectiveCat];
  const take = limit < 0 ? Math.max(0, totalMatches + limit) : Math.trunc(limit);
  const items: Array<SearchResultItem> = [];
  for (const item of ranking.items) {
    if (items.length >= take) {
      break;
    }
    if (effectiveCat === 'all' || item.entry.cat === effectiveCat) {
      items.push({ ...item });
    }
  }
  return { items, counts: { ...ranking.counts }, totalMatches, tokens };
}

let lastHighlight: { tokens: Array<string>; re: RegExp | null } | undefined;
function highlightPattern(tokens: ReadonlyArray<string>) {
  const cleanTokens = tokens
    .flatMap((t) => {
      const clean = t.replace(/^#/, '').trim();
      return clean.length >= 2 ? [clean] : [];
    })
    .sort((a, b) => b.length - a.length);

  if (cleanTokens.length === 0) {
    return null;
  }

  const escaped = cleanTokens.map((t) => t.replaceAll(/[.*+?^${}()|[\]\\]/g, String.raw`\$&`));
  return new RegExp(`(${escaped.join('|')})`, 'gi');
}
/** Split text into highlighted/unhighlighted segments for safe Svelte rendering (zero innerHTML). */
export function highlightSegments(text: string, tokens: ReadonlyArray<string>): Array<{ text: string; hit: boolean }> {
  if (!text) {
    return [];
  }

  if (
    !lastHighlight ||
    lastHighlight.tokens.length !== tokens.length ||
    tokens.some((token, i) => lastHighlight?.tokens[i] !== token)
  ) {
    lastHighlight = { tokens: tokens.slice(), re: highlightPattern(tokens) };
  }
  const { re } = lastHighlight;
  if (!re) {
    return [{ text, hit: false }];
  }
  re.lastIndex = 0;
  // Match on accent-stripped shadow string of equal character length for basic Latin/accents
  const plain = /\P{ASCII}/u.test(text) ? text.normalize('NFD').replaceAll(/[\u0300-\u036F]/g, '') : text;

  if (plain.length !== text.length) {
    const parts = text.split(re).filter(Boolean);

    return parts.map((p, idx) => ({ text: p, hit: idx % 2 === 1 }));
  }

  const out: Array<{ text: string; hit: boolean }> = [];
  let last = 0;
  let m: RegExpExecArray | null;

  while ((m = re.exec(plain)) !== null) {
    if (m.index > last) {
      out.push({ text: text.slice(last, m.index), hit: false });
    }

    out.push({ text: text.slice(m.index, m.index + m[0].length), hit: true });
    last = m.index + m[0].length;

    if (m[0].length === 0) {
      break;
    }
  }

  if (last < text.length) {
    out.push({ text: text.slice(last), hit: false });
  }

  return out.length > 0 ? out : [{ text, hit: false }];
}

/** Default quick-jump suggestions shown when the search input is empty. */
export const QUICK_JUMP_UIDS = [
  'sec:typechart',
  'sec:pokedex',
  'sec:worldmap',
  'sec:app-tutors',
  'sec:app-tms',
  'sec:app-grottos',
  'sec:app-megastones',
  'sec:calc',
  'sec:patcher',
  'sec:tracker',
] as const;

export function loadRecentSearches(): Array<RecentSearchRecord> {
  try {
    if (typeof localStorage === 'undefined') {
      return [];
    }

    const raw = readStored(RECENT_STORAGE_KEY);

    if (!raw) {
      return [];
    }

    const arr = JSON.parse(raw);

    if (!Array.isArray(arr)) {
      return [];
    }

    return arr
      .filter((x) => x && typeof x.uid === 'string' && typeof x.title === 'string' && x.action)
      .slice(0, MAX_RECENT);
  } catch {
    return [];
  }
}

export function pushRecentSearch(entry: SearchEntry | RecentSearchRecord): Array<RecentSearchRecord> {
  const rec: RecentSearchRecord = {
    uid: entry.uid,
    cat: entry.cat,
    title: entry.title,
    subtitle: entry.subtitle,
    badge: entry.badge,
    badgeTone: entry.badgeTone,
    monSprite: entry.monSprite,
    trSprite: entry.trSprite,
    itemIcon: entry.itemIcon,
    typeIds: entry.typeIds,
    iconId: entry.iconId,
    action: entry.action,
  };

  const next = [rec, ...loadRecentSearches().filter((x) => x.uid !== rec.uid)].slice(0, MAX_RECENT);

  writeStored(RECENT_STORAGE_KEY, JSON.stringify(next));

  return next;
}

export function clearRecentSearches(): void {
  removeStored(RECENT_STORAGE_KEY);
}
