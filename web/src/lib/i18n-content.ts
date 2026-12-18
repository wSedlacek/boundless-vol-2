import { Effect } from 'effect';
import { guideClient, guideKey, resource } from './guide-query';
import { request, checked, HttpTransport } from './requests';
/**
 * Full-Guide Instant Offline Content Translation Engine (EN <-> FR / IT / ES / JA)
 *
 * Zero-API, Lazy Static Pack Architecture:
 *  - English (en): downloads 0 bytes.
 *  - FR / IT / ES / JA: lazily fetches ONLY the single requested static pack
 *    (`./i18n/<lang>.json`, pre-generated at build time by `tools/guide/build_i18n_packs.py`)
 *    from the same origin, then caches it in memory + PWA Service Worker for instant,
 *    100% offline switching across all 13 chapters, Appendices A–L, Profile Hub, Pokédex,
 *    World Map, and 3DS Patcher.
 *  - Zero external runtime API calls.
 *  - 100% Reversible: Every original English Text node & placeholder attribute is snapshotted
 *    in WeakMaps so switching FR -> JA -> ES -> EN never double-translates and restores exact
 *    English verbatim in < 5ms.
 */
import type { GuideLang } from './i18n';
import { PHRASE_DICT, translatePattern } from './i18n-dict';

const SKIP_TAGS = new Set([
  'SCRIPT',
  'STYLE',
  'NOSCRIPT',
  'SVG',
  'PATH',
  'USE',
  'CODE',
  'PRE',
  'TEXTAREA',
  'INPUT',
  'SELECT',
  'OPTION',
  'KBD',
  'SAMP',
  'CANVAS',
]);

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

  const latinMatches = trimmed.match(/[A-Za-z]/g);

  if (!latinMatches || latinMatches.length < 2) {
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

export function normalizeKey(s: string): string {
  return s.trim().replaceAll(/\s+/g, ' ').toLowerCase();
}

export function preserveEdgeSpace(original: string, translatedCore: string): string {
  const lead = /^\s*/.exec(original)?.[0] || '';
  const trail = /\s*$/.exec(original)?.[0] || '';

  return `${lead}${translatedCore.trim()}${trail}`;
}

// =========================================================================
// Lazy On-Demand Per-Language Static Pack Loader (0 bytes upfront for EN!)
// =========================================================================
interface LoadedPack {
  exact: Map<string, string>;
  lower: Map<string, string>;
}

type NonEnLang = Exclude<GuideLang, 'en'>;

const NON_EN_LANGS: ReadonlyArray<NonEnLang> = ['fr', 'it', 'es', 'ja'];

const loadedPacks: Partial<Record<NonEnLang, LoadedPack>> = {};
const languageKey = (lang: NonEnLang) => guideKey('language', packUrlFor(lang));

export function registerStaticLangPack(lang: NonEnLang, entries: Record<string, string>): LoadedPack {
  const exact = new Map<string, string>();
  const lower = new Map<string, string>();

  for (const k of Object.keys(entries)) {
    const v = entries[k];
    if (typeof v !== 'string' || !v) {
      continue;
    }

    exact.set(k, v);
    const nk = normalizeKey(k);

    if (!lower.has(nk)) {
      lower.set(nk, v);
    }
  }

  const pack: LoadedPack = { exact, lower };
  loadedPacks[lang] = pack;
  translations.delete(lang);
  guideClient.removeQueries({ queryKey: languageKey(lang), exact: true });

  return pack;
}

export function isLangPackLoaded(lang: GuideLang): boolean {
  return lang === 'en' || Boolean(loadedPacks[lang]);
}

const PACK_VERSION = '4';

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
  } catch {}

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

  const rawText = guideClient.getQueryData<string>(languageKey(lang));

  if (rawText === undefined) {
    return null;
  }

  guideClient.removeQueries({ queryKey: languageKey(lang), exact: true });

  try {
    const raw = JSON.parse(rawText) as Record<string, string>;

    if (!raw || typeof raw !== 'object') {
      return null;
    }

    return registerStaticLangPack(lang, raw);
  } catch {
    return null;
  }
}

/**
 * Pre-downloads all unloaded non-English packs as raw text in parallel (ordered
 * with browser-preferred languages first) as soon as the user opens the language
 * dropdown. Parsing & Map indexing stay deferred until a language is selected so
 * the dropdown opens with zero main-thread jank, and selection is instant.
 */
export function preloadLangPacks(fetchImpl: typeof fetch = fetch): void {
  if (typeof fetchImpl !== 'function') {
    return;
  }

  for (const lang of getOrderedPreloadLangs()) {
    if (loadedPacks[lang]) {
      continue;
    }

    void fetchRawLangPack(lang, fetchImpl);
  }
}

export async function ensureLangPackLoaded(
  lang: NonEnLang,
  fetchImpl: typeof fetch = fetch,
): Promise<LoadedPack | null> {
  const ready = materializePrefetchedPack(lang);

  if (ready) {
    return ready;
  }

  await fetchRawLangPack(lang, fetchImpl);

  return materializePrefetchedPack(lang);
}

const phrases = new Map(Object.entries(PHRASE_DICT).map(([key, row]) => [normalizeKey(key), row]));

export function lookupSingleTerm(collapsed: string, lang: Exclude<GuideLang, 'en'>): string | null {
  const norm = collapsed.toLowerCase();

  // 1. Hand-crafted UI chrome dictionary takes precedence for crisp game terminology
  const exact = phrases.get(norm);

  if (exact && exact[lang]) {
    return exact[lang];
  }

  // 2. Structured recurring patterns (Chapter N, Appendix X, Level Caps, Counts)
  const pat = translatePattern(collapsed, lang);

  if (pat) {
    return pat;
  }

  // 3. Static pre-built full-guide + Pokémon/Move/Ability/Item pack
  const pack = loadedPacks[lang];

  if (pack) {
    const hit = pack.exact.get(collapsed) || pack.lower.get(norm);

    if (hit) {
      return hit;
    }
  }

  return null;
}

/**
 * Synchronous lookup: built-in UI dictionary -> structured patterns -> loaded static pack,
 * plus compound game-label decomposition ("Adaptability / Contrary", "HA: Overgrow", "(Intimidate)").
 */
const translations = new Map<NonEnLang, Map<string, string | null>>();
export function lookupInstantTranslation(enTrim: string, lang: NonEnLang): string | null {
  let cache = translations.get(lang);
  if (!cache) {
    cache = new Map();
    translations.set(lang, cache);
  }
  const cached = cache.get(enTrim);
  if (cached !== undefined) return cached;
  const value = translateContent(enTrim, lang);
  if (enTrim.length <= 128) {
    if (cache.size >= 2048) cache.clear();
    cache.set(enTrim, value);
  }
  return value;
}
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
      const pfx = lang === 'fr' ? 'TC : ' : lang === 'it' ? 'AN: ' : lang === 'es' ? 'HO: ' : '夢特性: ';

      return `${pfx}${inner}`;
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
    const laterLbl = lang === 'fr' ? 'Plus tard' : lang === 'it' ? 'Più avanti' : lang === 'es' ? 'Más tarde' : '後日';

    return `${loc} [${laterLbl}: ${req}]`;
  }

  // PokéMarts badge tier labels: "PokéMarts (3+ Badges · Nimbasa+)"
  const martM = /^(Unova\s+)?PokéMarts\s*\((.+)\)$/i.exec(collapsed);

  if (martM) {
    const uPfx = martM[1]
      ? lang === 'fr'
        ? 'Unys '
        : lang === 'it'
          ? 'Unima '
          : lang === 'es'
            ? 'Teselia '
            : 'イッシュ'
      : '';

    const martLbl =
      lang === 'fr'
        ? 'Boutiques Pokémon'
        : lang === 'it'
          ? 'Pokémon Market'
          : lang === 'es'
            ? 'Tiendas Pokémon'
            : 'フレンドリィショップ';

    const inner = (martM[2] ?? '').replace(/(\d+)\+\s*Badges/i, (_, n) =>
      lang === 'fr'
        ? `${n}+ Badges`
        : lang === 'it'
          ? `${n}+ Medaglie`
          : lang === 'es'
            ? `${n}+ Medallas`
            : `バッジ${n}個以上`,
    );

    const innerTr = lookupInstantTranslation(inner, lang) || inner;

    return `${uPfx}${martLbl} (${innerTr})`;
  }

  // Hidden Grotto labels: "Hidden Grotto #14"
  const grottoM = /^Hidden Grotto\s*#(\d+)$/i.exec(collapsed);

  if (grottoM) {
    const n = grottoM[1];

    return lang === 'fr'
      ? `Trouée Cachée #${n}`
      : lang === 'it'
        ? `Radura Nascosta #${n}`
        : lang === 'es'
          ? `Claro Oculto #${n}`
          : `隠し穴 #${n}`;
  }

  // Static encounter label: "Static: Articuno (Lv 66)" -> "Fixe : Artikodin (Lv 66)" / "固定シンボル: フリーザー (Lv 66)"
  const staticM = /^Static:\s*(.+?)(?:\s*\((Lv\.?\s*\d+(?:\s*[–-]\s*\d+)?)\))?$/i.exec(collapsed);

  if (staticM) {
    const target = lookupInstantTranslation((staticM[1] ?? '').trim(), lang) || (staticM[1] ?? '').trim();
    const lvPart = staticM[2] ? ` (${staticM[2]})` : '';
    const pfx = lang === 'fr' ? 'Fixe : ' : lang === 'it' ? 'Fisso: ' : lang === 'es' ? 'Fijo: ' : '固定シンボル: ';

    return `${pfx}${target}${lvPart}`;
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

  return null;
}

// =========================================================================
// Live Reversible Synchronous DOM Translator
// Persist WeakMaps on globalThis so Vite HMR never drops original English snapshots
// =========================================================================
const localAttrs = ['placeholder', 'aria-label', 'title', 'alt'] as const;

type LocalAttr = (typeof localAttrs)[number];

const attrSelector = localAttrs.map((name) => `[${name}]`).join(',');

interface GlobalI18nMaps {
  originText: WeakMap<Text, string>;
  appliedLang: WeakMap<Text, GuideLang>;
  originAttr: WeakMap<Element, Partial<Record<LocalAttr, string>>>;
  appliedAttrLang: WeakMap<Element, GuideLang>;
}

const _g = globalThis as unknown as { __bb2I18nMaps?: GlobalI18nMaps };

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
let isApplying = false;
let mutObserver: MutationObserver | null = null;
let pendingScanRaf = 0;
let loadingPackCount = 0;
const statusListeners = new Set<(busy: boolean) => void>();

function notifyBusy(): void {
  const busy = loadingPackCount > 0;

  for (const fn of statusListeners) {
    fn(busy);
  }
}

export function onTranslateBusyChange(fn: (busy: boolean) => void): () => void {
  statusListeners.add(fn);
  fn(loadingPackCount > 0);

  return () => statusListeners.delete(fn);
}

function isElementSkipped(el: Element | null): boolean {
  let cur: Element | null = el;

  while (cur) {
    if (SKIP_TAGS.has(cur.tagName)) {
      return true;
    }

    if (
      (cur instanceof HTMLElement && Object.hasOwn(cur.dataset, 'noTranslate')) ||
      cur.classList.contains('qx-lang') ||
      cur.classList.contains('no-i18n')
    ) {
      return true;
    }

    cur = cur.parentElement;
  }

  return false;
}

function translateAttributes(el: Element, lang: GuideLang): void {
  // Form controls skip text traversal but still have translatable attributes.
  if (isElementSkipped(el.parentElement) || el.matches('[data-no-translate], .no-i18n, .qx-lang')) {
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
      original && previous && previous !== 'en' ? (lookupInstantTranslation(original, previous) ?? original) : original;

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

function restoreElementAndChildrenToEnglish(root: Node): void {
  isApplying = true;

  try {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let node: Text | null;

    while ((node = walker.nextNode() as Text | null)) {
      const orig = ORIGIN_TEXT.get(node);

      if (orig !== undefined && node.nodeValue !== orig) {
        node.nodeValue = orig;
      }

      APPLIED_LANG.set(node, 'en');
    }

    if (root instanceof Element || root instanceof Document) {
      root.querySelectorAll(attrSelector).forEach((el) => {
        translateAttributes(el, 'en');
      });
    }
  } finally {
    isApplying = false;
  }
}

function applyPackToTree(root: Node, lang: Exclude<GuideLang, 'en'>): void {
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let node: Text | null;

  isApplying = true;

  try {
    while ((node = walker.nextNode() as Text | null)) {
      const parent = node.parentElement;

      if (!parent || isElementSkipped(parent)) {
        continue;
      }

      const curVal = node.nodeValue || '';
      let orig = ORIGIN_TEXT.get(node);
      const applied = APPLIED_LANG.get(node);

      if (orig === undefined) {
        orig = curVal;
        ORIGIN_TEXT.set(node, orig);
      } else if (applied === lang) {
        const expected = lookupInstantTranslation(orig, lang);

        if (expected && preserveEdgeSpace(orig, expected) === curVal) {
          continue;
        }

        // If app dynamically overwrote the text with new English text, refresh origin
        if (curVal !== orig && /^\p{ASCII}*$/u.test(curVal)) {
          orig = curVal;
          ORIGIN_TEXT.set(node, orig);
        }
      }

      const trimmed = orig.trim().replaceAll(/\s+/g, ' ');

      if (shouldSkipText(trimmed)) {
        APPLIED_LANG.set(node, lang);
        continue;
      }

      const tr = lookupInstantTranslation(trimmed, lang);

      if (tr) {
        const nextVal = preserveEdgeSpace(orig, tr);

        if (node.nodeValue !== nextVal) {
          node.nodeValue = nextVal;
        }

        APPLIED_LANG.set(node, lang);
      } else if (applied && applied !== lang && node.nodeValue !== orig) {
        // Switching between two non-EN languages: restore clean English if no match
        node.nodeValue = orig;
        APPLIED_LANG.set(node, lang);
      }
    }

    if (root instanceof Element || root instanceof Document) {
      root.querySelectorAll(attrSelector).forEach((el) => {
        translateAttributes(el, lang);
      });
    }
  } finally {
    isApplying = false;
  }
}

function scheduleTreeSync(): void {
  if (typeof window === 'undefined' || activeLang === 'en' || pendingScanRaf) {
    return;
  }

  pendingScanRaf = requestAnimationFrame(() => {
    pendingScanRaf = 0;

    if (activeLang === 'en') {
      return;
    }

    applyPackToTree(document.body, activeLang);
  });
}

function ensureObserverStarted(): void {
  if (typeof window === 'undefined' || typeof MutationObserver === 'undefined' || mutObserver) {
    return;
  }

  mutObserver = new MutationObserver((mutations) => {
    if (isApplying || activeLang === 'en') {
      return;
    }

    for (const m of mutations) {
      if (m.type === 'childList' && m.addedNodes.length > 0) {
        scheduleTreeSync();

        return;
      }

      if (m.type === 'characterData') {
        scheduleTreeSync();

        return;
      }

      if (m.type === 'attributes' && m.attributeName) {
        scheduleTreeSync();

        return;
      }
    }
  });

  mutObserver.observe(document.body, {
    childList: true,
    subtree: true,
    characterData: true,
    attributes: true,
    attributeFilter: ['hidden', ...localAttrs],
  });
  mutObserver.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ['data-view'],
  });
}

/**
 * Main entry point called by i18n.ts whenever the user switches language (or on boot).
 */
export function applyFullGuideTranslation(lang: GuideLang): void {
  if (typeof document === 'undefined') {
    return;
  }

  activeLang = lang;
  const epoch = ++langEpoch;

  if (lang === 'en') {
    restoreElementAndChildrenToEnglish(document.body);

    return;
  }

  ensureObserverStarted();

  // If this pack finished pre-downloading while the dropdown was open,
  // Index it synchronously (~15ms) so Pass 1 translates everything in one shot!
  materializePrefetchedPack(lang);

  // Pass 1: Instant 0ms synchronous pass (built-in UI dictionary + pack if already ready)
  applyPackToTree(document.body, lang);

  // Pass 2: Lazily fetch ONLY this single language's static pack if not loaded yet
  if (!loadedPacks[lang]) {
    loadingPackCount++;
    notifyBusy();
    void ensureLangPackLoaded(lang)
      .then((pack) => {
        if (pack && epoch === langEpoch && activeLang === lang) {
          applyPackToTree(document.body, lang);
        }
      })
      .finally(() => {
        loadingPackCount = Math.max(0, loadingPackCount - 1);
        notifyBusy();
      });
  }
}
