import { Effect } from 'effect';
import { guideClient, guideKey, resource } from './guide-query';
import { request, checked, HttpTransport } from './requests';
import { isElement, isHtmlElement, isSvgElement, isTextNode } from './dom-guards';
// Language packs are fetched on menu intent or directly for a saved locale.
// English snapshots stay attached to their nodes across language changes.
import type { GuideLang } from './i18n';
import type { LangRow } from './i18n-dict';
import type { ShellTextWindow } from './shell-text';

const skipTags = new Set(
  'SCRIPT STYLE NOSCRIPT svg path use CODE PRE TEXTAREA INPUT SELECT OPTION KBD SAMP CANVAS'.split(' '),
);
const excluded = '[data-no-translate],.qx-lang,.no-i18n';

// Game tokens & technical identifiers (used by tests & build-time extractor parity)
const PROTECTED_TOKEN_RE = new RegExp(
  [
    String.raw`\b(?:TM|HM)\d{1,3}\b`,
    String.raw`\b(?:Lv\.?\s*\d+(?:\s*[-–]\s*\d+)?)\b`,
    String.raw`\b0x[0-9A-Fa-f]+\b`,
    String.raw`(?:\.[a-z0-9]+)+(?=[\s,.)]|$)`,
    String.raw`\bpokebw\.local\b`,
    String.raw`\b(?:C-Gear|LiveSync|Unova Connect|TWiLight Menu\+\+|Luma3DS|melonDS|DeSmuME|RetroArch|Azahar|FBI|VCDIFF|SHA-256|CRC16|PK5)\b`,
    String.raw`\b(?:OHKO|2HKO|3HKO|4HKO|STAB|PWT|EVs?|IVs?|BP|PP|HP|Atk|Def|SpA|SpD|Spe|BST|HA|PiP|OBS|PNG|QR|CIA|NDS|3DS|ROM|PWA)\b`,
    String.raw`₽[\d,]+`,
    String.raw`\b\d+(?:\.\d+)?%`,
  ].join('|'),
  'g',
);

export function protectTokens(text: string): { masked: string; tokens: Array<string> } {
  const tokens: Array<string> = [];

  const masked = text.replaceAll(PROTECTED_TOKEN_RE, (match) => {
    const idx = tokens.length;
    tokens.push(match);

    return `[[T${idx}]]`;
  });

  return { masked, tokens };
}

export function restoreTokens(text: string, tokens: Array<string>): string {
  if (tokens.length === 0) {
    return text;
  }

  return text.replaceAll(/\[\[\s*T\s*(\d+)\s*\]\]/gi, (m, numStr) => {
    const idx = Number(numStr);

    return Number.isInteger(idx) && idx >= 0 && idx < tokens.length ? (tokens[idx] ?? m) : m;
  });
}

/**
 * Returns true if a trimmed string is purely numeric, punctuation, code-like,
 * or a short game token that should NOT be translated.
 */
export function shouldSkipText(trimmed: string): boolean {
  if (!trimmed || trimmed.length < 2) {
    return true;
  }

  if (!/[A-Za-z][^A-Za-z]*[A-Za-z]/.test(trimmed)) {
    return true;
  }

  if (/^(?:#?\d+|G\d|Lv\.?\s*\d+|TM\d+|HM\d+|U★|J★|₽[\d,]+|\d+\/\d+|[\d.,%×x+\- - –·/:() ]+)$/i.test(trimmed)) {
    return true;
  }

  if (/^(?:https?:\/\/|sdmc:|\/[a-z0-9_/-]+|--[a-z])/i.test(trimmed)) {
    return true;
  }

  if (/^(?:EN|FR|IT|ES|JA|日本語)$/.test(trimmed)) {
    return true;
  }

  return false;
}

function normalizePhrase(s: string): string {
  return s
    .trim()
    .replaceAll(/[\u201c\u201d]/g, '"')
    .replaceAll(/[\u2018\u2019]/g, "'")
    .replaceAll(/\s+/g, ' ')
    .toLowerCase();
}

export function preserveEdgeSpace(original: string, translatedCore: string): string {
  const lead = /^\s*/.exec(original)?.[0] || '';
  const trail = /\s*$/.exec(original)?.[0] || '';

  return `${lead}${translatedCore.trim()}${trail}`;
}

// Lazy On-Demand Per-Language Static Pack Loader (0 bytes upfront for EN!)
interface LoadedPack {
  exact: Record<string, string>;
  lower: Map<string, string>;
}

type NonEnLang = Exclude<GuideLang, 'en'>;

const NON_EN_LANGS: ReadonlyArray<NonEnLang> = ['fr', 'it', 'es', 'ja'];

const loadedPacks: Partial<Record<NonEnLang, LoadedPack>> = {};
const translations = new Map<NonEnLang, Map<string, string | null>>();
const languageKey = (lang: NonEnLang) => guideKey('language', packUrlFor(lang));

export function registerStaticLangPack(lang: NonEnLang, entries: Record<string, string>): LoadedPack {
  const pack = { exact: entries, lower: new Map<string, string>() };
  for (const key of Object.keys(entries)) {
    indexKey(pack, key);
  }
  return installPack(lang, pack);
}

function indexKey(pack: LoadedPack, key: string): void {
  const value = pack.exact[key];
  if (typeof value !== 'string' || !value) {
    return;
  }
  const normalized = normalizePhrase(key);
  if (!pack.lower.has(normalized)) {
    pack.lower.set(normalized, value);
  }
}

function installPack(lang: NonEnLang, pack: LoadedPack): LoadedPack {
  loadedPacks[lang] = pack;
  translations.delete(lang);
  guideClient.removeQueries({ queryKey: languageKey(lang), exact: true });
  notifyTranslationDataChange();

  return pack;
}

export function isLangPackLoaded(lang: GuideLang): boolean {
  return lang === 'en' || Boolean(loadedPacks[lang]);
}

const PACK_VERSION = '7';

function packUrlFor(lang: NonEnLang): string {
  const base = (import.meta as any)?.env?.BASE_URL || './';
  const normBase = base.endsWith('/') ? base : `${base}/`;

  return `${normBase}i18n/${lang}.json?v=${PACK_VERSION}`;
}

function getOrderedPreloadLangs(): Array<NonEnLang> {
  const preferred: Array<NonEnLang> = [];

  try {
    const navLangs: Array<string> = [];

    if (typeof navigator !== 'undefined') {
      if (Array.isArray(navigator.languages)) {
        navLangs.push(...navigator.languages);
      }

      if (navigator.language) {
        navLangs.push(navigator.language);
      }
    }

    for (const raw of navLangs) {
      const code = String(raw || '')
        .toLowerCase()
        .slice(0, 2) as NonEnLang;

      if (NON_EN_LANGS.includes(code) && !preferred.includes(code)) {
        preferred.push(code);
      }
    }
  } catch {
    /* ignore storage error */
  }

  for (const l of NON_EN_LANGS) {
    if (!preferred.includes(l)) {
      preferred.push(l);
    }
  }

  return preferred;
}

async function fetchRawLangPack(lang: NonEnLang, fetchImpl: typeof fetch): Promise<void> {
  const url = packUrlFor(lang);

  return guideClient.prefetchQuery(
    resource(
      'language',
      url,
      request(url, async (response) => checked(response).text(), {
        init: { credentials: 'same-origin' },
      }).pipe(Effect.provideService(HttpTransport, fetchImpl)),
    ),
  );
}

export function materializePrefetchedPack(lang: NonEnLang): LoadedPack | null {
  const existing = loadedPacks[lang];

  if (existing) {
    return existing;
  }

  const work = indexing?.lang === lang ? indexing : beginIndex(lang);
  if (!work) {
    return null;
  }
  while (work.cursor < work.keys.length) {
    indexBatch(work);
  }
  return installPack(lang, work.pack);
}

function beginIndex(lang: NonEnLang): typeof indexing {
  const rawText = guideClient.getQueryData<string>(languageKey(lang));
  if (rawText === undefined) {
    return undefined;
  }
  try {
    const exact = JSON.parse(rawText) as Record<string, string>;
    if (!exact || typeof exact !== 'object' || Array.isArray(exact)) {
      guideClient.removeQueries({ queryKey: languageKey(lang), exact: true });
      return undefined;
    }
    return { lang, pack: { exact, lower: new Map() }, keys: Object.keys(exact), cursor: 0 };
  } catch {
    guideClient.removeQueries({ queryKey: languageKey(lang), exact: true });
    return undefined;
  }
}

function indexBatch(work: NonNullable<typeof indexing>): void {
  const end = Math.min(work.cursor + 256, work.keys.length);
  while (work.cursor < end) {
    const key = work.keys[work.cursor++];
    if (key !== undefined) {
      indexKey(work.pack, key);
    }
  }
}

// Index one pack at a time between frames. A click can finish the current
// index immediately without parsing the same JSON twice.
const queued = new Set<NonEnLang>();
let indexing: { lang: NonEnLang; pack: LoadedPack; keys: string[]; cursor: number } | undefined;

function scheduleIndex(): void {
  if (typeof requestIdleCallback === 'function') {
    requestIdleCallback(indexSlice);
  } else {
    setTimeout(indexSlice, 16);
  }
}

function indexSlice(): void {
  const lang = queued.values().next().value;
  if (!lang) {
    return;
  }
  if (!loadedPacks[lang]) {
    if (!indexing) {
      indexing = beginIndex(lang);
    } else {
      const until = performance.now() + 3;
      while (indexing.cursor < indexing.keys.length) {
        indexBatch(indexing);
        if (performance.now() >= until) {
          break;
        }
      }
      if (indexing.cursor === indexing.keys.length) {
        installPack(lang, indexing.pack);
      }
    }
  }
  if (!indexing || loadedPacks[lang]) {
    queued.delete(lang);
    indexing = undefined;
  }
  if (queued.size) {
    scheduleIndex();
  }
}

export function preloadLangPacks(fetchImpl: typeof fetch = fetch): void {
  if (typeof fetchImpl !== 'function') {
    return;
  }

  void ensureDictLoaded();
  watchChapters();
  for (const lang of getOrderedPreloadLangs()) {
    if (loadedPacks[lang]) {
      continue;
    }

    void fetchRawLangPack(lang, fetchImpl).then(() => {
      if (typeof window === 'undefined' || loadedPacks[lang] || queued.has(lang)) {
        return;
      }
      queued.add(lang);
      if (queued.size === 1) {
        scheduleIndex();
      }
    });
  }
}

export async function ensureLangPackLoaded(
  lang: NonEnLang,
  fetchImpl: typeof fetch = fetch,
): Promise<LoadedPack | null> {
  const dictReady = ensureDictLoaded();
  const ready = materializePrefetchedPack(lang);

  if (ready) {
    await dictReady;

    return ready;
  }

  await Promise.all([dictReady, fetchRawLangPack(lang, fetchImpl)]);

  return materializePrefetchedPack(lang);
}

interface PhraseDictModule {
  readonly PHRASE_DICT: Record<string, LangRow>;
  readonly translatePattern: (s: string, lang: Exclude<GuideLang, 'en'>) => string | null;
}

let phrases: Map<string, LangRow> | null = null;
let patternTranslator: PhraseDictModule['translatePattern'] | null = null;
let dictLoadPromise: Promise<void> | null = null;

const dataListeners = new Set<() => void>();

function notifyTranslationDataChange(): void {
  for (const fn of dataListeners) {
    fn();
  }
}

export function onTranslationDataChange(fn: () => void): () => void {
  dataListeners.add(fn);

  return () => {
    dataListeners.delete(fn);
  };
}

export function registerPhraseDict(mod: PhraseDictModule): void {
  phrases = new Map(Object.entries(mod.PHRASE_DICT).map(([key, row]) => [normalizePhrase(key), row]));
  patternTranslator = mod.translatePattern;
  translations.clear();
  notifyTranslationDataChange();
}

function isPhraseDictLoaded(): boolean {
  return phrases !== null && patternTranslator !== null;
}

function ensureDictLoaded(): Promise<void> {
  if (isPhraseDictLoaded()) {
    return Promise.resolve();
  }

  dictLoadPromise ??= import('./i18n-dict')
    .then((mod) => {
      registerPhraseDict(mod);
    })
    .catch(() => {
      dictLoadPromise = null;
    });

  return dictLoadPromise;
}

// Keep non-browser test/CLI callers synchronous while Vite production builds tree-shake this branch.
if (typeof document === 'undefined' && !import.meta.env?.PROD) {
  const dictSpec = './i18n-dict.ts';
  const metaReq = (import.meta as { require?: (id: string) => PhraseDictModule }).require;

  if (typeof metaReq === 'function') {
    registerPhraseDict(metaReq(dictSpec));
  } else {
    const getBuiltin = (
      globalThis as {
        process?: {
          getBuiltinModule?: (id: string) => { createRequire?: (url: string) => (spec: string) => PhraseDictModule };
        };
      }
    ).process?.getBuiltinModule;
    const nodeReq = getBuiltin?.('node:module')?.createRequire?.(import.meta.url);

    if (typeof nodeReq === 'function') {
      registerPhraseDict(nodeReq(dictSpec));
    } else {
      void ensureDictLoaded();
    }
  }
}

export function lookupSingleTerm(collapsed: string, lang: Exclude<GuideLang, 'en'>): string | null {
  const norm = normalizePhrase(collapsed);

  // 1. Hand-crafted UI chrome dictionary takes precedence for crisp game terminology
  const exact = phrases?.get(norm);

  if (exact && exact[lang]) {
    return exact[lang];
  }

  // 2. Structured recurring patterns (Chapter N, Appendix X, Level Caps, Counts)
  const pat = patternTranslator ? patternTranslator(collapsed, lang) : null;

  if (pat) {
    return pat;
  }

  // 3. Static pre-built full-guide + Pokémon/Move/Ability/Item pack
  const pack = loadedPacks[lang];

  if (pack) {
    const exactValue = Object.hasOwn(pack.exact, collapsed) ? pack.exact[collapsed] : undefined;
    const hit = typeof exactValue === 'string' && exactValue ? exactValue : pack.lower.get(norm);

    if (hit) {
      return hit;
    }
  } else if (typeof window !== 'undefined') {
    // The static page's strings cover the first screen until the full pack arrives.
    const { __bb2ShellText: shell } = window as ShellTextWindow;
    if (shell?.lang === lang && Object.hasOwn(shell.text, collapsed)) {
      return shell.text[collapsed] ?? null;
    }
  }

  return null;
}

/**
 * Synchronous lookup: built-in UI dictionary -> structured patterns -> loaded static pack,
 * plus compound game-label decomposition ("Adaptability / Contrary", "HA: Overgrow", "(Intimidate)").
 */
export function lookupInstantTranslation(enTrim: string, lang: NonEnLang): string | null {
  let cache = translations.get(lang);
  if (!cache) {
    cache = new Map();
    translations.set(lang, cache);
  }
  const cached = cache.get(enTrim);
  if (cached !== undefined) {
    return cached;
  }
  const value = translateContent(enTrim, lang);
  if (enTrim.length <= 128) {
    if (cache.size >= 2048) {
      cache.clear();
    }
    cache.set(enTrim, value);
  }
  return value;
}
const HA_PREFIX: Readonly<Record<NonEnLang, string>> = {
  fr: 'TC : ',
  it: 'AN: ',
  es: 'HO: ',
  ja: '夢特性: ',
};

const LATER_LABEL: Readonly<Record<NonEnLang, string>> = {
  fr: 'Plus tard',
  it: 'Più avanti',
  es: 'Más tarde',
  ja: '後日',
};

const UNOVA_PREFIX: Readonly<Record<NonEnLang, string>> = {
  fr: 'Unys ',
  it: 'Unima ',
  es: 'Teselia ',
  ja: 'イッシュ',
};

const MART_LABEL: Readonly<Record<NonEnLang, string>> = {
  fr: 'Boutiques Pokémon',
  it: 'Pokémon Market',
  es: 'Tiendas Pokémon',
  ja: 'フレンドリィショップ',
};

const BADGES_PLUS_FORMAT: Readonly<Record<NonEnLang, (n: string) => string>> = {
  fr: (n) => `${n}+ Badges`,
  it: (n) => `${n}+ Medaglie`,
  es: (n) => `${n}+ Medallas`,
  ja: (n) => `バッジ${n}個以上`,
};

const HIDDEN_GROTTO_PREFIX: Readonly<Record<NonEnLang, string>> = {
  fr: 'Trouée Cachée',
  it: 'Radura Nascosta',
  es: 'Claro Oculto',
  ja: '隠し穴',
};

const STATIC_PREFIX: Readonly<Record<NonEnLang, string>> = {
  fr: 'Fixe : ',
  it: 'Fisso: ',
  es: 'Fijo: ',
  ja: '固定シンボル: ',
};

function translateContent(enTrim: string, lang: NonEnLang): string | null {
  const collapsed = enTrim.trim().replaceAll(/\s+/g, ' ');
  const direct = lookupSingleTerm(collapsed, lang);

  if (direct) {
    return direct;
  }

  // Parenthesized single term: "(Overgrow)" -> "(しんりょく)"
  if (collapsed.startsWith('(') && collapsed.endsWith(')') && collapsed.length > 3) {
    const inner = lookupSingleTerm(collapsed.slice(1, -1).trim(), lang);

    if (inner) {
      return `(${inner})`;
    }
  }

  // Prefixed Hidden Ability: "HA: Overgrow"
  const haMatch = /^HA:\s*(.+)$/i.exec(collapsed);

  if (haMatch) {
    const inner = lookupSingleTerm((haMatch[1] ?? '').trim(), lang);

    if (inner) {
      return `${HA_PREFIX[lang]}${inner}`;
    }
  }

  // Compound middot-separated labels (outer separator), including trailing/leading middot before a sibling span:
  // E.g. "Adaptability / Contrary ·" -> "てきおうりょく / あまのじゃく ·"
  if (collapsed.includes('·')) {
    const parts = collapsed.split(/\s*·\s*/);
    let changed = false;

    const mapped = parts.map((p) => {
      const tPart = p.trim();

      if (!tPart) {
        return '';
      }

      const tr = lookupInstantTranslation(tPart, lang);

      if (tr) {
        changed = true;

        return tr;
      }

      return tPart;
    });

    if (changed) {
      return mapped.join(' · ').trim();
    }
  }

  // Compound slash-separated abilities/items/species (inner separator): "Adaptability / Contrary"
  if (collapsed.includes(' / ')) {
    const parts = collapsed.split(' / ');
    let changed = false;

    const mapped = parts.map((p) => {
      const tr = lookupInstantTranslation(p.trim(), lang);

      if (tr) {
        changed = true;

        return tr;
      }

      return p;
    });

    if (changed) {
      return mapped.join(' / ');
    }
  }

  // Bracketed requirement suffix: "Route 19 [Later: Surf]" -> "19番道路 [後日: なみのり]"
  const laterM = /^(.+?)\s*\[Later:\s*(.+?)\]$/i.exec(collapsed);

  if (laterM) {
    const loc = lookupInstantTranslation((laterM[1] ?? '').trim(), lang) || (laterM[1] ?? '').trim();
    const req = lookupInstantTranslation((laterM[2] ?? '').trim(), lang) || (laterM[2] ?? '').trim();
    const laterLbl = LATER_LABEL[lang];

    return `${loc} [${laterLbl}: ${req}]`;
  }

  // PokéMarts badge tier labels: "PokéMarts (3+ Badges · Nimbasa+)"
  const martM = /^(Unova\s+)?PokéMarts\s*\((.+)\)$/i.exec(collapsed);

  if (martM) {
    const uPfx = martM[1] ? UNOVA_PREFIX[lang] : '';
    const martLbl = MART_LABEL[lang];
    const inner = (martM[2] ?? '').replace(/(\d+)\+\s*Badges/i, (_, n: string) => BADGES_PLUS_FORMAT[lang](n));

    const innerTr = lookupInstantTranslation(inner, lang) || inner;

    return `${uPfx}${martLbl} (${innerTr})`;
  }

  // Hidden Grotto labels: "Hidden Grotto #14"
  const grottoM = /^Hidden Grotto\s*#(\d+)$/i.exec(collapsed);

  if (grottoM) {
    const n = grottoM[1];

    return `${HIDDEN_GROTTO_PREFIX[lang]} #${n}`;
  }

  // Static encounter label: "Static: Articuno (Lv 66)" -> "Fixe : Artikodin (Lv 66)" / "固定シンボル: フリーザー (Lv 66)"
  const staticM = /^Static:\s*(.+?)(?:\s*\((Lv\.?\s*\d+(?:\s*[–-]\s*\d+)?)\))?$/i.exec(collapsed);

  if (staticM) {
    const target = lookupInstantTranslation((staticM[1] ?? '').trim(), lang) || (staticM[1] ?? '').trim();
    const lvPart = staticM[2] ? ` (${staticM[2]})` : '';

    return `${STATIC_PREFIX[lang]}${target}${lvPart}`;
  }

  // Trailing level suffix on species/trainer/location: "Arceus (Lv 72)" -> "アルセウス (Lv 72)"
  const lvTrailM = /^(.+?)\s*\((Lv\.?\s*\d+(?:\s*[–-]\s*\d+)?)\)$/i.exec(collapsed);

  if (lvTrailM) {
    const inner = lookupInstantTranslation((lvTrailM[1] ?? '').trim(), lang);

    if (inner) {
      return `${inner} (${lvTrailM[2]})`;
    }
  }

  // Trailing colon fallback: "Ability:" -> "特性:"
  if (collapsed.endsWith(':') && collapsed.length > 2) {
    const inner = lookupSingleTerm(collapsed.slice(0, -1).trim(), lang);

    if (inner) {
      return lang === 'fr' ? `${inner} :` : `${inner}:`;
    }
  }

  // Quoted dialogue fallback: `"..."` / `“...”`
  const quotedM = /^["\u201c](.+?)["\u201d]$/u.exec(collapsed);
  if (quotedM) {
    const inner = (quotedM[1] ?? '').trim();
    const innerTr = lookupSingleTerm(inner, lang);
    if (innerTr) {
      if (lang === 'ja') {
        return `「${innerTr}」`;
      }
      if (lang === 'fr') {
        return `« ${innerTr} »`;
      }
      return `“${innerTr}”`;
    }
  }

  // "vs. Tepig" / "vs. Snivy" / "vs. Oshawott"
  const vsM = /^vs\.\s+(.+)$/i.exec(collapsed);
  if (vsM) {
    const target = lookupInstantTranslation((vsM[1] ?? '').trim(), lang);
    if (target) {
      return lang === 'ja' ? `vs. ${target}` : `vs. ${target}`;
    }
  }

  // "SELECT YOUR STARTER · HUGH #1"
  const selStartM = /^SELECT YOUR STARTER\s*·\s*(.+)$/i.exec(collapsed);
  if (selStartM) {
    const pfx: Record<NonEnLang, string> = {
      fr: 'CHOISISSEZ VOTRE STARTER',
      it: 'SCEGLI IL TUO STARTER',
      es: 'ELIGE TU INICIAL',
      ja: '最初のパートナーを選択',
    };
    const tailRaw = (selStartM[1] ?? '').trim();
    const tail = lookupInstantTranslation(tailRaw, lang) || tailRaw;
    return `${pfx[lang]} · ${tail}`;
  }

  // "Target Grass (1/1 weak)"
  const targetWeakM = /^Target\s+([A-Za-z]+)\s*\((\d+\/\d+)\s+weak\)$/i.exec(collapsed);
  if (targetWeakM) {
    const tpRaw = (targetWeakM[1] ?? '').trim();
    const tp = lookupInstantTranslation(tpRaw, lang) || tpRaw;
    const ratio = targetWeakM[2] ?? '';
    const map: Record<NonEnLang, string> = {
      fr: `Viser ${tp} (${ratio} faibles)`,
      it: `Punta su ${tp} (${ratio} deboli)`,
      es: `Apuntar a ${tp} (${ratio} débiles)`,
      ja: `${tp}が弱点 (${ratio})`,
    };
    return map[lang];
  }

  // "WATER 2×" / "FIRE 4×"
  const typeMultM = /^([A-Za-z]+)\s+([24]×)$/i.exec(collapsed);
  if (typeMultM) {
    const tpRaw = (typeMultM[1] ?? '').trim();
    const tp = lookupInstantTranslation(tpRaw, lang);
    if (tp) {
      return `${tp.toUpperCase()} ${typeMultM[2]}`;
    }
  }

  // "· Hold Venusaurite" / "Hold Charizardite X"
  const holdM = /^(·\s*)?Hold\s+(.+)$/i.exec(collapsed);
  if (holdM) {
    const dot = holdM[1] ? '· ' : '';
    const itemRaw = (holdM[2] ?? '').trim();
    const item = lookupInstantTranslation(itemRaw, lang) || itemRaw;
    const map: Record<NonEnLang, string> = {
      fr: `${dot}Tenir ${item}`,
      it: `${dot}Tieni ${item}`,
      es: `${dot}Equipar ${item}`,
      ja: `${dot}${item}所持`,
    };
    return map[lang];
  }

  // "Emboar Mega" -> "Méga-Roitiflam" / "メガエンブオー"
  const megaTrailM = /^(.+?)\s+Mega$/i.exec(collapsed);
  if (megaTrailM) {
    const spRaw = (megaTrailM[1] ?? '').trim();
    const sp = lookupInstantTranslation(spRaw, lang);
    if (sp) {
      if (lang === 'ja') {
        return `メガ${sp}`;
      }
      if (lang === 'fr') {
        return `Méga-${sp}`;
      }
      return `Mega ${sp}`;
    }
  }

  return null;
}

// Live Reversible Synchronous DOM Translator
// Persist WeakMaps on globalThis so Vite HMR never drops original English snapshots
const localAttrs = ['placeholder', 'aria-label', 'title', 'alt'] as const;

type LocalAttr = (typeof localAttrs)[number];

const attrSelector = localAttrs.map((name) => `[${name}]`).join(',');

interface GlobalI18nMaps {
  originText: WeakMap<Text, string>;
  appliedLang: WeakMap<Text, GuideLang>;
  originAttr: WeakMap<Element, Partial<Record<LocalAttr, string>>>;
  appliedAttrLang: WeakMap<Element, GuideLang>;
}

const _g = globalThis as typeof globalThis & { __bb2I18nMaps?: GlobalI18nMaps };

const _maps: GlobalI18nMaps =
  _g.__bb2I18nMaps ||
  (_g.__bb2I18nMaps = {
    originText: new WeakMap<Text, string>(),
    appliedLang: new WeakMap<Text, GuideLang>(),
    originAttr: new WeakMap<Element, Partial<Record<LocalAttr, string>>>(),
    appliedAttrLang: new WeakMap<Element, GuideLang>(),
  });

const ORIGIN_TEXT = _maps.originText;
const APPLIED_LANG = _maps.appliedLang;
const ORIGIN_ATTR = _maps.originAttr;
const APPLIED_ATTR_LANG = _maps.appliedAttrLang;

let activeLang: GuideLang = 'en';
let langEpoch = 0;

let mutObserver: MutationObserver | null = null;

let loadingPack = false;
const statusListeners = new Set<(busy: boolean) => void>();

function notifyBusy(): void {
  const busy = loadingPack;

  for (const fn of statusListeners) {
    fn(busy);
  }
}

export function onTranslateBusyChange(fn: (busy: boolean) => void): () => void {
  statusListeners.add(fn);
  fn(loadingPack);

  return () => statusListeners.delete(fn);
}

// Cache shared ancestors only for this pass. A subtree can move between
// translatable and excluded containers without leaving stale decisions behind.
const skipped = new Map<Element, boolean>();
function isElementSkipped(el: Element | null): boolean {
  if (!el) {
    return false;
  }
  const known = skipped.get(el);
  if (known !== undefined) {
    return known;
  }
  const skip = skipTags.has(el.tagName) || el.matches(excluded) || isElementSkipped(el.parentElement);
  skipped.set(el, skip);
  return skip;
}

function translateAttributes(el: Element, lang: GuideLang): void {
  // Form controls skip text traversal but still have translatable attributes.
  if (isElementSkipped(el.parentElement) || el.matches(excluded)) {
    return;
  }

  const originals = ORIGIN_ATTR.get(el) ?? {};
  const previous = APPLIED_ATTR_LANG.get(el);

  for (const name of localAttrs) {
    const current = el.getAttribute(name);

    if (current === null) {
      delete originals[name];
      continue;
    }

    const original = originals[name];

    const expected =
      original !== undefined && previous && previous !== 'en'
        ? (lookupInstantTranslation(original, previous) ?? original)
        : original;

    if (previous === lang && current === expected) {
      continue;
    }

    if (current !== expected) {
      originals[name] = current;
    }

    const source = originals[name] ?? current;

    const next =
      lang === 'en' || shouldSkipText(source.trim()) ? source : (lookupInstantTranslation(source, lang) ?? source);

    if (current !== next) {
      el.setAttribute(name, next);
    }
  }

  ORIGIN_ATTR.set(el, originals);
  APPLIED_ATTR_LANG.set(el, lang);
}

// Keep the last rendered value so application edits (including non-ASCII
// text) become the new source instead of being overwritten on the next switch.
const renderedText = new WeakMap<Text, string>();

export function originalText(node: Text): string {
  const rendered = renderedText.get(node);
  return rendered === undefined || rendered === node.data ? (ORIGIN_TEXT.get(node) ?? node.data) : node.data;
}

function iconGlyph(node: Node | null): string | null {
  return isSvgElement(node) ? node.getAttribute('data-ui-glyph') : null;
}

// The catalog contains the whole sentence before decorative icons become SVGs.
// Reassemble only adjacent text and our own icons, never links or authored markup.
function translateIconRun(node: Text, lang: NonEnLang): string | null {
  let start: Node = node;
  while (start.previousSibling) {
    const previous = start.previousSibling;
    if (!iconGlyph(previous) && !(isTextNode(previous) && iconGlyph(start))) {
      break;
    }
    start = previous;
  }
  const glyphs: string[] = [];
  let source = '';
  let index = 0;
  for (let part: Node | null = start; part; part = part.nextSibling) {
    if (isTextNode(part)) {
      if (part !== start && isTextNode(part.previousSibling)) {
        break;
      }
      if (part === node) {
        index = glyphs.length;
      }
      source += originalText(part);
    } else {
      const glyph = iconGlyph(part);
      if (!glyph) {
        break;
      }
      glyphs.push(glyph);
      source += glyph;
    }
  }
  const translated = lookupInstantTranslation(source.trim(), lang);
  if (!translated) {
    return null;
  }
  const full = preserveEdgeSpace(source, translated);
  let offset = 0;
  for (const [i, glyph] of glyphs.entries()) {
    const end = full.indexOf(glyph, offset);
    if (end < 0) {
      return null;
    }
    if (index === i) {
      return full.slice(offset, end);
    }
    offset = end + glyph.length;
  }
  return full.slice(offset);
}

function translateText(node: Text, lang: GuideLang, refresh = false): void {
  const current = node.data;
  const rendered = renderedText.get(node);
  if (rendered === current && APPLIED_LANG.get(node) === lang && !refresh) {
    return;
  }
  if (!current && rendered === undefined) {
    return;
  }
  const source = originalText(node);
  if (lang === 'en' && rendered === undefined && !ORIGIN_TEXT.has(node)) {
    return;
  }
  const trimmed = source.trim();
  const skip = shouldSkipText(trimmed);
  const hasIcon = lang !== 'en' && (iconGlyph(node.previousSibling) || iconGlyph(node.nextSibling));
  if (rendered === undefined && skip && !hasIcon) {
    return;
  }
  if (lang !== 'en' && isElementSkipped(node.parentElement)) {
    return;
  }
  const fragment = hasIcon ? translateIconRun(node, lang) : null;
  const translated = lang === 'en' || skip || fragment !== null ? null : lookupInstantTranslation(trimmed, lang);
  const next = fragment ?? (translated ? preserveEdgeSpace(source, translated) : source);
  if (current !== next) {
    node.data = next;
  }
  const parent = node.parentElement;
  if (parent?.classList.contains('ev-beat-badge-full')) {
    const badge = parent.parentElement;
    if (badge?.classList.contains('ev-beat-badge')) {
      const sepIdx = next.indexOf('·');
      if (sepIdx > 0) {
        const cat = next.slice(0, sepIdx).trim();
        if (cat) {
          badge.dataset['cat'] = cat;
        }
      }
    }
  } else if (parent?.classList.contains('rt-sum-title-full')) {
    const titleEl = parent.parentElement;
    if (titleEl?.classList.contains('rt-sum-title')) {
      const withoutCount = next
        .trim()
        .replace(/\s*\(\d+\s+[^)]+\)\s*$/u, '')
        .trim();
      const dashIdx = withoutCount.indexOf(String.fromCharCode(0x20_14));
      const shortTitle = (dashIdx > 0 ? withoutCount.slice(0, dashIdx) : withoutCount).trim();
      if (shortTitle) {
        titleEl.dataset['shortTitle'] = shortTitle;
      }
    }
  }
  ORIGIN_TEXT.set(node, source);
  APPLIED_LANG.set(node, lang);
  renderedText.set(node, next);
}

// Track chapter proximity before the click, without forcing layout reads
// while the browser is changing fonts and text direction.
const distant = new WeakSet<Element>();
const deferred = new Set<Element>();
let proximity: IntersectionObserver | undefined;
let drainTimer: ReturnType<typeof setTimeout> | undefined;

function watchChapters(): void {
  if (proximity || typeof IntersectionObserver === 'undefined') {
    return;
  }
  proximity = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) {
          distant.add(entry.target);
        } else {
          distant.delete(entry.target);
          if (deferred.delete(entry.target)) {
            applyPackToTree(entry.target, activeLang);
          }
        }
      }
      skipped.clear();
    },
    { rootMargin: '100% 0px' },
  );
  document.querySelectorAll<HTMLElement>('#view-guide > .chapter').forEach((chapter) => {
    // Keep each chapter's pronunciation and font selection in sync with
    // its text instead of invalidating every offscreen line on selection.
    chapter.lang = activeLang;
    proximity?.observe(chapter);
  });
}

function drainChapters(): void {
  const chapter = deferred.values().next().value;
  if (!chapter) {
    return;
  }
  deferred.delete(chapter);
  if (chapter.isConnected) {
    applyPackToTree(chapter, activeLang);
  }
  skipped.clear();
  if (deferred.size) {
    drainTimer = setTimeout(drainChapters, 16);
  }
}

// Split at the walkthrough's boundaries only. Keep the rest of the app,
// including dialogs and the current chapter, in the same synchronous pass.
function translatePage(lang: GuideLang): void {
  clearTimeout(drainTimer);
  deferred.clear();
  const guide = document.getElementById('view-guide');
  const visit = (node: Node): void => {
    if (isElement(node) && guide && node.contains(guide)) {
      if (node.matches(attrSelector)) {
        translateAttributes(node, lang);
      }
      for (const child of node.childNodes) {
        visit(child);
      }
    } else if (isElement(node) && distant.has(node)) {
      deferred.add(node);
    } else {
      applyPackToTree(node, lang);
    }
  };
  visit(document.body);
  skipped.clear();
  // Complete offscreen content for Find and assistive technology even
  // when the reader never scrolls. A new selection replaces the queue.
  if (deferred.size) {
    drainTimer = setTimeout(drainChapters, 150);
  }
}

const compoundSelector = '[data-i18n-headline],[data-i18n-mb-deck],[data-i18n-stage-grid]';
const APPLIED_COMPOUND_LANG = new WeakMap<Element, GuideLang>();

function renderHeadlineWithItalic(el: Element, text: string): void {
  const clean = text.replaceAll(/\s+/g, ' ').trim();
  const doc = el.ownerDocument;
  el.replaceChildren();
  if (!clean) {
    return;
  }
  const ampIdx = clean.indexOf(' & ');
  if (ampIdx > 0) {
    el.append(doc.createTextNode(`${clean.slice(0, ampIdx)} `));
    const em = doc.createElement('em');
    em.textContent = clean.slice(ampIdx + 1);
    el.append(em);
    return;
  }
  const colonIdx = clean.indexOf(': ');
  if (colonIdx > 0) {
    el.append(doc.createTextNode(`${clean.slice(0, colonIdx + 1)} `));
    const em = doc.createElement('em');
    em.textContent = clean.slice(colonIdx + 2);
    el.append(em);
    return;
  }
  const waveIdx = clean.indexOf('〜');
  if (waveIdx > 0) {
    el.append(doc.createTextNode(clean.slice(0, waveIdx + 1)));
    const em = doc.createElement('em');
    em.textContent = clean.slice(waveIdx + 1);
    el.append(em);
    return;
  }
  const words = clean.split(' ');
  if (words.length >= 4) {
    const splitAt = Math.ceil(words.length / 2);
    el.append(doc.createTextNode(`${words.slice(0, splitAt).join(' ')} `));
    const em = doc.createElement('em');
    em.textContent = words.slice(splitAt).join(' ');
    el.append(em);
    return;
  }
  if (words.length >= 2) {
    el.append(doc.createTextNode(`${words.slice(0, -1).join(' ')} `));
    const em = doc.createElement('em');
    em.textContent = words.at(-1) ?? '';
    el.append(em);
    return;
  }
  const em = doc.createElement('em');
  em.textContent = clean;
  el.append(em);
}

function splitLocalizedSentences(html: string): Array<string> {
  const sentences: Array<string> = [];
  let inTag = false;
  let tagDepth = 0;
  let startIdx = 0;
  let i = 0;

  while (i < html.length) {
    const ch = html[i] ?? '';
    if (ch === '<') {
      inTag = true;
      const nextCh = html[i + 1] ?? '';
      if (nextCh === '/') {
        tagDepth = Math.max(0, tagDepth - 1);
      } else if (nextCh !== '!' && !/^<(?:br|hr|img|input|use)\b/i.test(html.slice(i, i + 12))) {
        tagDepth += 1;
      }
      i += 1;
      continue;
    }
    if (ch === '>') {
      inTag = false;
      i += 1;
      continue;
    }
    if (!inTag && tagDepth === 0) {
      // CJK sentence boundary
      if (ch === '。' || ch === '！' || ch === '？') {
        const nextCh = html[i + 1] ?? '';
        if (nextCh && !/[」』）)\s]/.test(nextCh)) {
          const piece = html.slice(startIdx, i + 1).trim();
          if (piece) {
            sentences.push(piece);
          }
          startIdx = i + 1;
          i += 1;
          continue;
        }
      }
      // Latin sentence boundary
      if ((ch === '.' || ch === '!' || ch === '?') && /\s/.test(html[i + 1] ?? '')) {
        const prefix = html.slice(startIdx, i + 1);
        const abbrevHit = /(?:^|[\s(>])(?:Lv|Mr|Ms|Mrs|Dr|Prof|St|Mt|Ch|No|vs|etc|e\.g|i\.e|Pt|Lt|Jr|Sr)\.$/i.test(
          prefix,
        );
        const nextNonSpace = html.slice(i + 1).match(/^\s*(.)/)?.[1] ?? '';
        if (!abbrevHit && /[A-Z0-9(“"«<À-ÖØ-Þ]/.test(nextNonSpace)) {
          const piece = prefix.trim();
          if (piece) {
            sentences.push(piece);
          }
          i += 1;
          while (i < html.length && /\s/.test(html[i] ?? '')) {
            i += 1;
          }
          startIdx = i;
          continue;
        }
      }
    }
    i += 1;
  }

  const tail = html.slice(startIdx).trim();
  if (tail) {
    sentences.push(tail);
  }
  return sentences;
}

function translateCompoundElement(el: Element, lang: GuideLang, refresh: boolean): void {
  if (!refresh && APPLIED_COMPOUND_LANG.get(el) === lang) {
    return;
  }
  const headlineSrc = el.getAttribute('data-i18n-headline');
  if (headlineSrc !== null) {
    const next = lang === 'en' ? headlineSrc : (lookupInstantTranslation(headlineSrc, lang) ?? headlineSrc);
    renderHeadlineWithItalic(el, next);
    APPLIED_COMPOUND_LANG.set(el, lang);
    return;
  }

  const deckSrc = el.getAttribute('data-i18n-mb-deck');
  if (deckSrc !== null) {
    const doc = el.ownerDocument;
    const tmp = doc.createElement('div');
    tmp.innerHTML = deckSrc;
    if (lang !== 'en') {
      applyPackToTree(tmp, lang, true);
    }
    const translatedHtml = tmp.innerHTML.trim();
    const quoteMatch =
      /^(?:“([^”]{6,260})”|"([^"]{6,260})"|«\s*([^»]{6,260})\s*»|「([^」]{4,260})」)\s*([\s\S]*)$/.exec(translatedHtml);
    const quoteBody = (quoteMatch?.[1] || quoteMatch?.[2] || quoteMatch?.[3] || quoteMatch?.[4] || '').trim();
    const remaining = (quoteMatch?.[5] || '').trim();
    el.replaceChildren();
    if (quoteBody && remaining.length >= 10) {
      const p = doc.createElement('p');
      const startsWithQ = /^["'\u201c\u2018«「]/.test(remaining.replace(/^<[^>]+>/, '').trim());
      p.className = `v2-deck${startsWithQ ? ' no-dropcap' : ''}`;
      p.innerHTML = remaining;
      const bq = doc.createElement('blockquote');
      bq.className = 'v2-pullquote';
      if (lang === 'ja') {
        bq.innerHTML = `「${quoteBody}」`;
      } else if (lang === 'fr') {
        bq.innerHTML = `« ${quoteBody} »`;
      } else {
        bq.innerHTML = `\u201c${quoteBody}\u201d`;
      }
      el.append(p, bq);
    } else {
      const p = doc.createElement('p');
      const startsWithQ = /^["'\u201c\u2018«「]/.test(translatedHtml.replace(/^<[^>]+>/, '').trim());
      p.className = `v2-deck${startsWithQ ? ' no-dropcap' : ''}`;
      p.innerHTML = translatedHtml;
      el.append(p);
    }
    APPLIED_COMPOUND_LANG.set(el, lang);
    return;
  }

  const stageSrc = el.getAttribute('data-i18n-stage-grid');
  if (stageSrc !== null) {
    const doc = el.ownerDocument;
    const tmp = doc.createElement('p');
    tmp.innerHTML = stageSrc;
    if (lang !== 'en') {
      applyPackToTree(tmp, lang, true);
    }
    const sentences = splitLocalizedSentences(tmp.innerHTML.trim());
    const items = sentences.length > 0 ? sentences : [tmp.innerHTML.trim()];
    const isOdd = items.length % 2 === 1;
    el.innerHTML = items
      .map((sentHtml, idx) => {
        const num = String(idx + 1).padStart(2, '0');
        const spanCls = isOdd && idx === items.length - 1 ? ' is-span' : '';
        return (
          `<div class="v2-stage-item${spanCls}">` +
          `<span class="v2-stage-idx" aria-hidden="true">${num}</span>` +
          `<span class="v2-stage-txt">${sentHtml}</span>` +
          '</div>'
        );
      })
      .join('');
    APPLIED_COMPOUND_LANG.set(el, lang);
  }
}

const textTreeFilter: NodeFilter = {
  acceptNode(node: Node): number {
    if (isElement(node)) {
      if (skipTags.has(node.tagName) || node.matches(excluded) || node.matches(compoundSelector)) {
        return NodeFilter.FILTER_REJECT;
      }

      return NodeFilter.FILTER_SKIP;
    }

    return NodeFilter.FILTER_ACCEPT;
  },
};

function applyPackToTree(root: Node, lang: GuideLang, refresh = true): void {
  if (isTextNode(root)) {
    if (root.parentElement?.closest(compoundSelector)) {
      return;
    }
    translateText(root, lang, refresh);
    return;
  }
  if (!isElement(root)) {
    return;
  }
  if (root.matches(excluded)) {
    return;
  }
  if (root.matches(compoundSelector)) {
    translateCompoundElement(root, lang, refresh);
    return;
  }
  if (root.closest(compoundSelector)) {
    return;
  }
  if (isHtmlElement(root) && root.classList.contains('chapter') && root.lang !== lang) {
    root.lang = lang;
  }
  root.querySelectorAll(compoundSelector).forEach((el) => {
    if (!isElementSkipped(el)) {
      translateCompoundElement(el, lang, refresh);
    }
  });
  if (!skipTags.has(root.tagName) && !(lang !== 'en' && isElementSkipped(root.parentElement))) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, textTreeFilter);
    let node: Node | null;
    while ((node = walker.nextNode())) {
      translateText(node as Text, lang, refresh);
    }
  }
  if (root.matches(attrSelector)) {
    translateAttributes(root, lang);
  }
  root.querySelectorAll(attrSelector).forEach((el) => translateAttributes(el, lang));
}

function observeChanges(): void {
  mutObserver ??= new MutationObserver((records) => {
    const roots = new Set<Node>();
    const attributes = new Set<Element>();
    for (const record of records) {
      if (record.type === 'attributes' && isElement(record.target)) {
        attributes.add(record.target);
      } else if (record.type === 'characterData') {
        roots.add(record.target);
      } else {
        for (const node of record.addedNodes) {
          roots.add(node);
        }
      }
    }
    for (const root of roots) {
      if (root.isConnected) {
        applyPackToTree(root, activeLang, false);
      }
    }
    for (const el of attributes) {
      if (el.isConnected) {
        translateAttributes(el, activeLang);
      }
    }
    // Discard only our own writes, before returning control to the app.
    skipped.clear();
    mutObserver?.takeRecords();
  });
  mutObserver.observe(document.body, {
    childList: true,
    subtree: true,
    characterData: true,
    attributes: true,
    attributeFilter: [...localAttrs],
  });
}

/**
 * Main entry point called by i18n.ts whenever the user switches language (or on boot).
 */
export function applyFullGuideTranslation(lang: GuideLang): void {
  if (typeof document === 'undefined') {
    return;
  }

  watchChapters();
  activeLang = lang;
  const epoch = ++langEpoch;

  mutObserver?.disconnect();
  if (lang !== 'en') {
    materializePrefetchedPack(lang);
  }
  translatePage(lang);
  const pending = lang !== 'en' && (!isLangPackLoaded(lang) || !isPhraseDictLoaded());
  if (loadingPack !== pending) {
    loadingPack = pending;
    notifyBusy();
  }
  if (lang === 'en') {
    return;
  }
  observeChanges();

  // Revisit dictionary-only translations when the lazy phrase dict or selected pack completes.
  if (!loadedPacks[lang] || !isPhraseDictLoaded()) {
    const loadPack = loadedPacks[lang] ? Promise.resolve(loadedPacks[lang]) : ensureLangPackLoaded(lang);

    void Promise.all([ensureDictLoaded(), loadPack])
      .then(([, pack]) => {
        if ((pack || isPhraseDictLoaded()) && epoch === langEpoch && activeLang === lang) {
          mutObserver?.disconnect();
          translatePage(lang);
          observeChanges();
        }
      })
      .finally(() => {
        if (epoch !== langEpoch) {
          return;
        }
        loadingPack = false;
        notifyBusy();
      });
  }
}
