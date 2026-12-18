import { Effect } from 'effect';
import { guideClient, guideKey, resource } from './guide-query';
import { request, checked, HttpTransport } from './requests';
// Language packs are fetched on menu intent or directly for a saved locale.
// English snapshots stay attached to their nodes across language changes.
import type { GuideLang } from './i18n';
import { PHRASE_DICT, translatePattern } from './i18n-dict';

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
  exact: Record<string, string>;
  lower: Map<string, string>;
}

type NonEnLang = Exclude<GuideLang, 'en'>;

const NON_EN_LANGS: ReadonlyArray<NonEnLang> = ['fr', 'it', 'es', 'ja'];

const loadedPacks: Partial<Record<NonEnLang, LoadedPack>> = {};
const languageKey = (lang: NonEnLang) => guideKey('language', packUrlFor(lang));

export function registerStaticLangPack(lang: NonEnLang, entries: Record<string, string>): LoadedPack {
  const pack = { exact: entries, lower: new Map<string, string>() };
  for (const key of Object.keys(entries)) indexKey(pack, key);
  return installPack(lang, pack);
}

function indexKey(pack: LoadedPack, key: string): void {
  const value = pack.exact[key];
  if (typeof value !== 'string' || !value) return;
  const normalized = normalizeKey(key);
  if (!pack.lower.has(normalized)) pack.lower.set(normalized, value);
}

function installPack(lang: NonEnLang, pack: LoadedPack): LoadedPack {
  loadedPacks[lang] = pack;
  translations.delete(lang);
  guideClient.removeQueries({ queryKey: languageKey(lang), exact: true });

  return pack;
}

export function isLangPackLoaded(lang: GuideLang): boolean {
  return lang === 'en' || Boolean(loadedPacks[lang]);
}

const PACK_VERSION = '6';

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

  const work = indexing?.lang === lang ? indexing : beginIndex(lang);
  if (!work) return null;
  while (work.cursor < work.keys.length) indexBatch(work);
  return installPack(lang, work.pack);
}

function beginIndex(lang: NonEnLang): typeof indexing {
  const rawText = guideClient.getQueryData<string>(languageKey(lang));
  if (rawText === undefined) return undefined;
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
  while (work.cursor < end) indexKey(work.pack, work.keys[work.cursor++]!);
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
  if (!lang) return;
  if (!loadedPacks[lang]) {
    if (!indexing) {
      indexing = beginIndex(lang);
    } else {
      const until = performance.now() + 3;
      while (indexing.cursor < indexing.keys.length) {
        indexBatch(indexing);
        if (performance.now() >= until) break;
      }
      if (indexing.cursor === indexing.keys.length) installPack(lang, indexing.pack);
    }
  }
  if (!indexing || loadedPacks[lang]) {
    queued.delete(lang);
    indexing = undefined;
  }
  if (queued.size) scheduleIndex();
}

export function preloadLangPacks(fetchImpl: typeof fetch = fetch): void {
  if (typeof fetchImpl !== 'function') {
    return;
  }

  watchChapters();
  for (const lang of getOrderedPreloadLangs()) {
    if (loadedPacks[lang]) {
      continue;
    }

    void fetchRawLangPack(lang, fetchImpl).then(() => {
      if (typeof window === 'undefined' || loadedPacks[lang] || queued.has(lang)) return;
      queued.add(lang);
      if (queued.size === 1) scheduleIndex();
    });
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
    const exactValue = Object.hasOwn(pack.exact, collapsed) ? pack.exact[collapsed] : undefined;
    const hit = typeof exactValue === 'string' && exactValue ? exactValue : pack.lower.get(norm);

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
  if (!el) return false;
  const known = skipped.get(el);
  if (known !== undefined) return known;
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

// Keep the last rendered value so application edits (including non-ASCII
// text) become the new source instead of being overwritten on the next switch.
const renderedText = new WeakMap<Text, string>();

export function originalText(node: Text): string {
  const rendered = renderedText.get(node);
  return rendered === undefined || rendered === node.data ? (ORIGIN_TEXT.get(node) ?? node.data) : node.data;
}

function iconGlyph(node: Node | null): string | null {
  return node instanceof SVGElement ? node.getAttribute('data-ui-glyph') : null;
}

// The catalog contains the whole sentence before decorative icons become SVGs.
// Reassemble only adjacent text and our own icons, never links or authored markup.
function translateIconRun(node: Text, lang: NonEnLang): string | null {
  let start: Node = node;
  while (start.previousSibling) {
    const previous = start.previousSibling;
    if (!iconGlyph(previous) && !(previous instanceof Text && iconGlyph(start))) break;
    start = previous;
  }
  const glyphs: string[] = [];
  let source = '';
  let index = 0;
  for (let part: Node | null = start; part; part = part.nextSibling) {
    if (part instanceof Text) {
      if (part !== start && part.previousSibling instanceof Text) break;
      if (part === node) index = glyphs.length;
      source += originalText(part);
    } else {
      const glyph = iconGlyph(part);
      if (!glyph) break;
      glyphs.push(glyph);
      source += glyph;
    }
  }
  const translated = lookupInstantTranslation(source.trim(), lang);
  if (!translated) return null;
  const full = preserveEdgeSpace(source, translated);
  let offset = 0;
  for (const [i, glyph] of glyphs.entries()) {
    const end = full.indexOf(glyph, offset);
    if (end < 0) return null;
    if (index === i) return full.slice(offset, end);
    offset = end + glyph.length;
  }
  return full.slice(offset);
}

function translateText(node: Text, lang: GuideLang, refresh = false): void {
  const current = node.data;
  const rendered = renderedText.get(node);
  if (rendered === current && APPLIED_LANG.get(node) === lang && !refresh) return;
  if (!current && rendered === undefined) return;
  const source = originalText(node);
  if (lang === 'en' && rendered === undefined && !ORIGIN_TEXT.has(node)) return;
  const trimmed = source.trim();
  const skip = shouldSkipText(trimmed);
  const hasIcon = lang !== 'en' && (iconGlyph(node.previousSibling) || iconGlyph(node.nextSibling));
  if (rendered === undefined && skip && !hasIcon) return;
  if (lang !== 'en' && isElementSkipped(node.parentElement)) return;
  const fragment = hasIcon ? translateIconRun(node, lang) : null;
  const translated = lang === 'en' || skip || fragment !== null ? null : lookupInstantTranslation(trimmed, lang);
  const next = fragment ?? (translated ? preserveEdgeSpace(source, translated) : source);
  if (current !== next) node.data = next;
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
  if (proximity || typeof IntersectionObserver === 'undefined') return;
  proximity = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) {
          distant.add(entry.target);
        } else {
          distant.delete(entry.target);
          if (deferred.delete(entry.target)) applyPackToTree(entry.target, activeLang);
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
  if (!chapter) return;
  deferred.delete(chapter);
  if (chapter.isConnected) applyPackToTree(chapter, activeLang);
  skipped.clear();
  if (deferred.size) drainTimer = setTimeout(drainChapters, 16);
}

// Split at the walkthrough's boundaries only. Keep the rest of the app,
// including dialogs and the current chapter, in the same synchronous pass.
function translatePage(lang: GuideLang): void {
  clearTimeout(drainTimer);
  deferred.clear();
  const guide = document.getElementById('view-guide');
  const visit = (node: Node): void => {
    if (node instanceof Element && guide && node.contains(guide)) {
      if (node.matches(attrSelector)) translateAttributes(node, lang);
      for (const child of node.childNodes) visit(child);
    } else if (node instanceof Element && distant.has(node)) {
      deferred.add(node);
    } else {
      applyPackToTree(node, lang);
    }
  };
  visit(document.body);
  skipped.clear();
  // Complete offscreen content for Find and assistive technology even
  // when the reader never scrolls. A new selection replaces the queue.
  if (deferred.size) drainTimer = setTimeout(drainChapters, 150);
}

function applyPackToTree(root: Node, lang: GuideLang): void {
  if (root instanceof Text) {
    translateText(root, lang);
    return;
  }
  if (!(root instanceof Element)) return;
  if (root instanceof HTMLElement && root.classList.contains('chapter') && root.lang !== lang) root.lang = lang;
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let node: Node | null;
  while ((node = walker.nextNode())) translateText(node as Text, lang, true);
  if (root.matches(attrSelector)) translateAttributes(root, lang);
  root.querySelectorAll(attrSelector).forEach((el) => translateAttributes(el, lang));
}

function observeChanges(): void {
  mutObserver ??= new MutationObserver((records) => {
    const roots = new Set<Node>();
    const attributes = new Set<Element>();
    for (const record of records) {
      if (record.type === 'attributes' && record.target instanceof Element) attributes.add(record.target);
      else if (record.type === 'characterData') roots.add(record.target);
      else for (const node of record.addedNodes) roots.add(node);
    }
    for (const root of roots) {
      if (root.isConnected) applyPackToTree(root, activeLang);
    }
    for (const el of attributes) {
      if (el.isConnected) translateAttributes(el, activeLang);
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
  if (lang !== 'en') materializePrefetchedPack(lang);
  translatePage(lang);
  const pending = !isLangPackLoaded(lang);
  if (loadingPack !== pending) {
    loadingPack = pending;
    notifyBusy();
  }
  if (lang === 'en') return;
  observeChanges();

  // Revisit dictionary-only translations when the selected download completes.
  if (!loadedPacks[lang]) {
    void ensureLangPackLoaded(lang)
      .then((pack) => {
        if (pack && epoch === langEpoch && activeLang === lang) {
          mutObserver?.disconnect();
          translatePage(lang);
          observeChanges();
        }
      })
      .finally(() => {
        if (epoch !== langEpoch) return;
        loadingPack = false;
        notifyBusy();
      });
  }
}
