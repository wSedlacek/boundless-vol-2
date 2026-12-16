import rawMeta from '../generated/meta.json';
import type { GuideMeta } from './types';

export const META: GuideMeta = rawMeta as GuideMeta;
export const BASE: string = import.meta.env.BASE_URL || './';

export const BLANK_GIF =
  'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';

export const TYPES: string[] = META.types;
export const TCOL: string[] = META.tcol;
export const TFG: string[] = TCOL.map((h) => {
  const s = String(h || '').replace('#', '');
  if (s.length !== 6) return '#ffffff';
  const lin = (c: number) => {
    const v = c / 255;
    return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
  };
  const lum =
    0.2126 * lin(parseInt(s.slice(0, 2), 16)) +
    0.7152 * lin(parseInt(s.slice(2, 4), 16)) +
    0.0722 * lin(parseInt(s.slice(4, 6), 16));
  return lum > 0.3 ? '#09090b' : '#ffffff';
});

export const TYPE_EFF: number[][] = META.typeEff;
export const TYPE_IMG: string[] = META.typeUrls.map((u) => (u.startsWith('data:') ? u : BASE + u));
export const CAT_IMG: string[] = META.catUrls.map((u) => (u.startsWith('data:') ? u : BASE + u));
export const CAT_LBL = ['Status', 'Physical', 'Special'] as const;
export const GYM_BADGES = META.gymBadges;
export const TRK_TOTALS_INIT = META.trkTotalsInit;
export const TR_TID_TO_KEY = META.trTidToKey;

const MAP_KEY_SET = new Set(META.mapKeys);
const SHINY_KEY_SET = new Set(META.shinyKeys);
const ANI_KEY_SET = new Set(META.aniKeys || []);
import { GUIDE_TO_REF_SECTION_IDS } from './page-routes';

export const REF_SEC_SET = new Set([...META.refSecIds, ...GUIDE_TO_REF_SECTION_IDS]);

// Single-request binary sprite pack loader (2,039 mon/tr/item WebPs in 1.29 MB -> 0 HTTP requests & 0 pop-in!)
interface PackGroup {
  bytes: Uint8Array;
  index: Record<string, [number, number]>;
}
const _packGroups: Record<string, PackGroup> = Object.create(null);
const _blobCache: Record<string, string> = Object.create(null);
let _corePackReady = false;
let _corePackPromise: Promise<void> | null = null;
let _shinyPackReady = false;
let _shinyPackPromise: Promise<void> | null = null;
let _mapLqip: Record<string, string> | null = null;
let _mapLqipPromise: Promise<void> | null = null;

function _parseBinPack(buf: ArrayBuffer): void {
  if (buf.byteLength < 8) return;
  const view = new DataView(buf);
  const hdrLen = view.getUint32(0, true);
  if (4 + hdrLen > buf.byteLength) return;
  const hdrStr = new TextDecoder().decode(new Uint8Array(buf, 4, hdrLen));
  const parsed = JSON.parse(hdrStr) as Record<string, Record<string, [number, number]>>;
  const dataBytes = new Uint8Array(buf, 4 + hdrLen);
  for (const [grp, idx] of Object.entries(parsed)) {
    _packGroups[grp] = { bytes: dataBytes, index: idx };
  }
}

export function isSpritePackReady(): boolean {
  return _corePackReady;
}

export function isShinyPackReady(): boolean {
  return _shinyPackReady;
}

export function ensureSpritePackLoaded(): Promise<void> {
  if (_corePackReady) return Promise.resolve();
  if (!_corePackPromise) {
    const url = META.data && META.data.spritesCore;
    if (!url) return Promise.resolve();
    _corePackPromise = fetch(BASE + url)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.arrayBuffer();
      })
      .then((buf) => {
        _parseBinPack(buf);
        _corePackReady = true;
      })
      .catch(() => {
        _corePackPromise = null;
      });
  }
  return _corePackPromise;
}

export function ensureShinyPackLoaded(): Promise<void> {
  if (_shinyPackReady) return Promise.resolve();
  if (!_shinyPackPromise) {
    const url = META.data && META.data.spritesShiny;
    if (!url) return Promise.resolve();
    _shinyPackPromise = fetch(BASE + url)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.arrayBuffer();
      })
      .then((buf) => {
        _parseBinPack(buf);
        _shinyPackReady = true;
      })
      .catch(() => {
        _shinyPackPromise = null;
      });
  }
  return _shinyPackPromise;
}

export function ensureMapLqipLoaded(): Promise<void> {
  if (_mapLqip) return Promise.resolve();
  if (!_mapLqipPromise) {
    const url = META.data && META.data.mapLqip;
    if (!url) return Promise.resolve();
    _mapLqipPromise = fetch(BASE + url)
      .then((r) => (r.ok ? r.json() : {}))
      .then((d) => {
        _mapLqip = d || {};
      })
      .catch(() => {
        _mapLqipPromise = null;
      });
  }
  return _mapLqipPromise;
}

export function getMapLqip(k: string | number): string {
  return (_mapLqip && _mapLqip[String(k || '')]) || '';
}

function _resolvePackUrl(grp: string, k: string, fallbackUrl: string): string {
  const ck = grp + ':' + k;
  const hit = _blobCache[ck];
  if (hit) return hit;
  const pg = _packGroups[grp];
  if (pg) {
    const span = pg.index[k];
    if (span) {
      const blob = new Blob([pg.bytes.subarray(span[0], span[0] + span[1]) as BlobPart], { type: 'image/webp' });
      const u = URL.createObjectURL(blob);
      _blobCache[ck] = u;
      return u;
    }
  }
  return fallbackUrl;
}

function _extractAssetHash(relUrl: string | undefined): string {
  const m = String(relUrl || '').match(/\.([0-9a-f]{6,16})\.[a-z0-9]+$/i);
  return m ? m[1] : '';
}
const _CORE_SPR_VER = _extractAssetHash(META.data && META.data.spritesCore);
const _SHINY_SPR_VER = _extractAssetHash(META.data && META.data.spritesShiny);

function makeSetProxy(keys: string[], dir: string, grp: string, ver = ''): Record<string, string> {
  const ks = new Set(keys);
  const pfx = BASE + dir;
  const qs = ver ? `?v=${ver}` : '';
  return new Proxy({} as Record<string, string>, {
    get(_, k) {
      if (typeof k !== 'string' || !ks.has(k)) return '';
      return _resolvePackUrl(grp, k, `${pfx}${k}.webp${qs}`);
    },
    has(_, k) {
      return typeof k === 'string' && ks.has(k);
    },
    ownKeys() {
      return Array.from(ks);
    },
    getOwnPropertyDescriptor(_, k) {
      return typeof k === 'string' && ks.has(k)
        ? { enumerable: true, configurable: true, value: _resolvePackUrl(grp, k, `${pfx}${k}.webp${qs}`) }
        : undefined;
    },
  });
}

export const MON_IMG = makeSetProxy(META.monKeys, 'mon/', 'm', _CORE_SPR_VER);
export const TR_SPR_IMG = makeSetProxy(META.trSprKeys, 'tr/', 't', _CORE_SPR_VER);
export const ITEM_ICONS = makeSetProxy(META.itemKeys, 'items/', 'i', _CORE_SPR_VER);

export function getMapImg(k: string | number): string {
  const s = String(k || '');
  return MAP_KEY_SET.has(s) ? `${BASE}maps/${s}.webp` : '';
}

// Keep a bounded adaptive ring of pre-decoded 3D map Images so Safari keeps them hot in GPU/RAM
// without blowing mobile Safari's Jetsam RAM budget (6 maps ~15-20MB on mobile, 20 on desktop).
const _preloadedMapKeys = new Set<string>();
const _decodedMapRing: HTMLImageElement[] = [];
function _getMaxDecodedMaps(): number {
  if (typeof navigator !== 'undefined') {
    const dm = (navigator as any).deviceMemory;
    if (typeof dm === 'number' && dm <= 4) return 6;
  }
  if (typeof window !== 'undefined' && window.matchMedia && window.matchMedia('(max-width: 768px)').matches) {
    return 6;
  }
  return 20;
}

export function preloadMapImg(k: string | number): void {
  const s = String(k || '');
  if (!s || !MAP_KEY_SET.has(s) || _preloadedMapKeys.has(s)) return;
  if (typeof navigator !== 'undefined' && (navigator as any).connection && (navigator as any).connection.saveData) return;
  _preloadedMapKeys.add(s);
  if (typeof Image === 'undefined') return;
  const im = new Image();
  im.decoding = 'async';
  if ('fetchPriority' in im) (im as any).fetchPriority = 'low';
  im.src = `${BASE}maps/${s}.webp`;
  if (typeof im.decode === 'function') im.decode().catch(() => {});
  _decodedMapRing.push(im);
  const maxMaps = _getMaxDecodedMaps();
  while (_decodedMapRing.length > maxMaps) {
    const old = _decodedMapRing.shift();
    if (old) {
      const m = old.src.match(/\/maps\/([^/.]+)\.webp$/);
      if (m) _preloadedMapKeys.delete(m[1]);
    }
  }
}

export function getShinyImg(k: string | number): string {
  const s = String(k || '');
  if (!SHINY_KEY_SET.has(s)) return '';
  const qs = _SHINY_SPR_VER ? `?v=${_SHINY_SPR_VER}` : '';
  return _resolvePackUrl('s', s, `${BASE}shiny/${s}.webp${qs}`);
}

// Animated Pokémon sprite resolver (Gen 5 pixel-art `gen5ani` -> `ani` fallback -> static ROM sprite)
const _animUrlCache = new Map<string, string | null>();
const _animPending = new Map<string, Promise<string | null>>();

function toShowdownSpriteSlug(name: string): string {
  let s = String(name || '').trim();
  if (!s) return '';
  s = s.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  s = s.replace(/♀/g, 'f').replace(/♂/g, 'm');

  const clean = (x: string) => x.toLowerCase().replace(/[^a-z0-9]/g, '');

  // Mega / Gigantamax / Primal / Regional prefixes
  let m: RegExpMatchArray | null;
  if ((m = s.match(/^Mega\s+(.+?)\s+G$/i))) return `${clean(m[1])}-gmax`;
  if ((m = s.match(/^Mega\s+(.+?)\s+([XY])$/i))) return `${clean(m[1])}-mega${m[2].toLowerCase()}`;
  if ((m = s.match(/^Mega\s+(.+)$/i))) return `${clean(m[1])}-mega`;
  if ((m = s.match(/^Primal\s+(.+)$/i))) return `${clean(m[1])}-primal`;
  if ((m = s.match(/^Alolan\s+(.+)$/i))) return `${clean(m[1])}-alola`;
  if ((m = s.match(/^Galarian\s+(.+)$/i))) return `${clean(m[1])}-galar`;
  if ((m = s.match(/^Hisuian\s+(.+)$/i))) return `${clean(m[1])}-hisui`;
  if ((m = s.match(/^Paldean\s+(.+)$/i))) {
    const rest = m[1];
    const pm = rest.match(/^(.+?)\s*\((.+)\)$/);
    if (pm) {
      const f = clean(pm[2].replace(/\b(breed|form|forme)\b/gi, ''));
      return f ? `${clean(pm[1])}-paldea${f}` : `${clean(pm[1])}-paldea`;
    }
    return `${clean(rest)}-paldea`;
  }

  // Parenthesized forms: e.g. "Keldeo (Resolute Form)", "Zacian (Crowned Sword)", "Rotom (Wash)"
  if ((m = s.match(/^(.+?)\s*\((.+)\)$/))) {
    const base = clean(m[1]);
    let formRaw = m[2].trim();
    if (/^Form\s*\d+$/i.test(formRaw)) return base;
    if (/^Crowned\b/i.test(formRaw)) return `${base}-crowned`;
    if (/^Original Cap$/i.test(formRaw)) return `${base}-original`;
    if (/^Partner Cap$/i.test(formRaw)) return `${base}-partner`;
    if (/^World Cap$/i.test(formRaw)) return `${base}-world`;
    formRaw = formRaw.replace(/\b(Forme?|Style|Mode|Cloak|Coat|Size|Plumage|Mask|Breed|Drive|Cap|Rotom|Wings?|Mane)\b/gi, '').trim();
    const form = clean(formRaw);
    if (!form || form === 'normal' || form === 'standard' || form === 'incarnate' || form === 'ordinary' || form === 'average' || form === 'altered' || form === 'land' || form === 'plant' || form === 'redstriped' || form === 'midday' || form === 'solo' || form === 'aria' || form === 'shield' || form === 'confined' || form === 'hero' || form === 'single' || form === 'baile') {
      return base;
    }
    if (form === 'female') return `${base}-f`;
    return `${base}-${form}`;
  }

  return clean(s);
}

function _probeImgUrl(url: string): Promise<string | null> {
  return new Promise((resolve) => {
    if (typeof Image === 'undefined') { resolve(null); return; }
    const im = new Image();
    im.onload = () => resolve(url);
    im.onerror = () => resolve(null);
    im.src = url;
  });
}

// Genuine in-game Boundless Black 2 Redux B2ST animated sprite decoder (.b2a)
export interface RomSpriteAnim {
  w: number;
  h: number;
  palN: Uint8Array;
  palS: Uint8Array;
  seq: Array<[number, number]>;
  frames: Uint8Array[];
}
const _romAniCache = new Map<string, RomSpriteAnim | null>();
const _romAniPending = new Map<string, Promise<RomSpriteAnim | null>>();

export function hasRomAnimation(monKey: string): boolean {
  return !!monKey && ANI_KEY_SET.has(monKey);
}

async function _inflateZlib(bytes: Uint8Array): Promise<Uint8Array> {
  if (typeof DecompressionStream === 'undefined') throw new Error('No DecompressionStream');
  const ds = new DecompressionStream('deflate');
  const writer = ds.writable.getWriter();
  writer.write(bytes as unknown as BufferSource);
  writer.close();
  const out = await new Response(ds.readable).arrayBuffer();
  return new Uint8Array(out);
}

export function loadRomAnimation(monKey: string): Promise<RomSpriteAnim | null> {
  if (!hasRomAnimation(monKey)) return Promise.resolve(null);
  if (_romAniCache.has(monKey)) return Promise.resolve(_romAniCache.get(monKey) ?? null);
  const inflight = _romAniPending.get(monKey);
  if (inflight) return inflight;

  const p = fetch(`${BASE}ani/${monKey}.b2a`)
    .then((r) => (r.ok ? r.arrayBuffer() : Promise.reject(new Error(`HTTP ${r.status}`))))
    .then(async (buf) => {
      const u8 = new Uint8Array(buf);
      if (u8.byteLength < 120 || u8[0] !== 0x42 || u8[1] !== 0x32 || u8[2] !== 0x41 || u8[3] !== 0x31) return null;
      const dv = new DataView(buf);
      const w = dv.getUint16(4, true);
      const h = dv.getUint16(6, true);
      const nf = dv.getUint16(8, true);
      const nseq = dv.getUint16(10, true);
      const palN = u8.slice(12, 60);
      const palS = u8.slice(60, 108);
      const seq: Array<[number, number]> = [];
      let pos = 108;
      for (let i = 0; i < nseq; i++) {
        seq.push([dv.getUint16(pos, true), dv.getUint16(pos + 2, true)]);
        pos += 4;
      }
      const deltas = await _inflateZlib(u8.subarray(pos));
      const fsz = (w * h) >> 1;
      const frames: Uint8Array[] = [];
      let prev = new Uint8Array(fsz);
      for (let fi = 0; fi < nf; fi++) {
        const cur = new Uint8Array(fsz);
        const base = fi * fsz;
        for (let j = 0; j < fsz; j++) {
          cur[j] = prev[j] ^ (deltas[base + j] || 0);
        }
        frames.push(cur);
        prev = cur;
      }
      const anim: RomSpriteAnim = { w, h, palN, palS, seq, frames };
      if (_romAniCache.size >= 16) {
        const oldest = _romAniCache.keys().next().value;
        if (oldest !== undefined) _romAniCache.delete(oldest);
      }
      _romAniCache.set(monKey, anim);
      return anim;
    })
    .catch(() => {
      _romAniCache.set(monKey, null);
      return null;
    })
    .finally(() => {
      _romAniPending.delete(monKey);
    });
  _romAniPending.set(monKey, p);
  return p;
}

export function resolveAnimatedSpriteUrl(name: string, isShiny: boolean): Promise<string | null> {
  // Authentic Gen 5 DS pixel-art animations only (NEVER fall back to 3D `ani/` models!)
  const slug = toShowdownSpriteSlug(name);
  if (!slug) return Promise.resolve(null);
  const key = `${isShiny ? 's' : 'n'}:${slug}`;
  if (_animUrlCache.has(key)) return Promise.resolve(_animUrlCache.get(key) ?? null);
  const inflight = _animPending.get(key);
  if (inflight) return inflight;

  const base = 'https://play.pokemonshowdown.com/sprites/';
  const gen5Url = `${base}${isShiny ? 'gen5ani-shiny' : 'gen5ani'}/${slug}.gif`;

  const p = _probeImgUrl(gen5Url)
    .then((found) => {
      _animUrlCache.set(key, found);
      _animPending.delete(key);
      return found;
    });
  _animPending.set(key, p);
  return p;
}

export function trkKeyForTid(tid: string | number): string {
  const s = String(tid || '');
  return TR_TID_TO_KEY[s] || 'tr:' + s;
}

export function esc(s: unknown): string {
  return String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

export function tpill(ti: number): string {
  const nm = TYPES[ti] || 'Normal';
  const u = TYPE_IMG[ti] || '';
  return u
    ? `<img class="t-img" src="${u}" alt="${nm}" title="${nm}" decoding="sync">`
    : `<span class="t-pill" style="background:${TCOL[ti]};color:${TFG[ti]}">${nm}</span>`;
}

export function catImg(ci: number): string {
  const u = CAT_IMG[ci] || '';
  const l = CAT_LBL[ci] || 'Status';
  return u ? `<img class="cat-img" src="${u}" alt="${l}" title="${l}" decoding="sync">` : l;
}

function uiIc(id: string, cls = ''): string {
  return `<svg class="ui-ic${cls ? ' ' + cls : ''}" aria-hidden="true"><use href="#ic-${id}"/></svg>`;
}

const _UI_EMOJI_MAP: Record<string, [string, string]> = {
  '📘': ['brand', 'ui-ic-brand'],
  '🔴': ['pokeball', 'ui-ic-red'],
  '⚔': ['swords', 'ui-ic-red'],
  '📍': ['pin', 'ui-ic-red'],
  '⚡': ['bolt', 'ui-ic-gold'],
  '💎': ['mega', 'ui-ic-sky'],
  '🌿': ['leaf', 'ui-ic-emerald'],
  '🌱': ['leaf', 'ui-ic-emerald'],
  '🌸': ['leaf', 'ui-ic-violet'],
  '🌺': ['leaf', 'ui-ic-red'],
  '🍂': ['leaf', 'ui-ic-amber'],
  '🔥': ['flame', 'ui-ic-amber'],
  '☄': ['flame', 'ui-ic-amber'],
  '🗺': ['map', 'ui-ic-sky'],
  '🧭': ['compass', 'ui-ic-gold'],
  '✈': ['compass', 'ui-ic-sky'],
  '🌊': ['wave', 'ui-ic-sky'],
  '💡': ['bulb', 'ui-ic-gold'],
  '🧠': ['bulb', 'ui-ic-violet'],
  '🎒': ['bag', 'ui-ic-amber'],
  '🏆': ['trophy', 'ui-ic-gold'],
  '🎉': ['trophy', 'ui-ic-gold'],
  '🏅': ['badge', 'ui-ic-gold'],
  '🥇': ['crown', 'ui-ic-gold'],
  '🥈': ['badge', 'ui-ic-sky'],
  '🥉': ['badge', 'ui-ic-amber'],
  '👑': ['crown', 'ui-ic-gold'],
  '✨': ['sparkle', 'ui-ic-gold'],
  '🌟': ['sparkle', 'ui-ic-gold'],
  '🏛': ['landmark', ''],
  '🗼': ['landmark', ''],
  '🧬': ['dna', 'ui-ic-violet'],
  '🎁': ['gift', 'ui-ic-amber'],
  '🔮': ['orb', 'ui-ic-violet'],
  '🕸': ['orb', ''],
  '💊': ['med', 'ui-ic-emerald'],
  '☕': ['med', 'ui-ic-amber'],
  '📖': ['book', 'ui-ic-sky'],
  '🎯': ['target', 'ui-ic-red'],
  '🔒': ['lock', ''],
  '🔓': ['unlock', 'ui-ic-emerald'],
  '💿': ['tm', 'ui-ic-sky'],
  '💬': ['chat', ''],
  '💧': ['drop', 'ui-ic-sky'],
  '🤝': ['trade', 'ui-ic-emerald'],
  '🔄': ['trade', 'ui-ic-sky'],
  '🛒': ['mart', 'ui-ic-emerald'],
  '🏬': ['mart', 'ui-ic-sky'],
  '🏪': ['mart', 'ui-ic-sky'],
  '🗝': ['key', 'ui-ic-gold'],
  '🔑': ['key', 'ui-ic-gold'],
  '🏷': ['tag', ''],
  '🎟': ['tag', 'ui-ic-amber'],
  '📟': ['tag', ''],
  '🎲': ['tag', ''],
  '🔢': ['tag', ''],
  '🔎': ['search', ''],
  '🔍': ['search', ''],
  '🌌': ['legend', 'ui-ic-violet'],
  '🌳': ['grotto', 'ui-ic-emerald'],
  '📡': ['signal', 'ui-ic-emerald'],
  '🎓': ['school', 'ui-ic-sky'],
  '🎮': ['gamepad', ''],
  '🎚': ['sliders', ''],
  '✂': ['sliders', ''],
  '❄': ['snow', 'ui-ic-sky'],
  '🥚': ['egg', 'ui-ic-amber'],
  '⚠': ['warn', 'ui-ic-amber'],
  '🚧': ['warn', 'ui-ic-amber'],
  '🌍': ['globe', 'ui-ic-sky'],
  '🌐': ['globe', 'ui-ic-sky'],
  '👗': ['ribbon', 'ui-ic-violet'],
  '🎀': ['ribbon', 'ui-ic-violet'],
  '📲': ['install', ''],
  '⭐': ['legend', 'ui-ic-gold'],
  '📊': ['stats', 'ui-ic-sky'],
  '📈': ['stats', 'ui-ic-emerald'],
  '🛡': ['shield', 'ui-ic-sky'],
  '⚖': ['shield', ''],
  '🕒': ['clock', ''],
  '⏱': ['clock', 'ui-ic-sky'],
  '📅': ['calendar', 'ui-ic-sky'],
  '🗓': ['calendar', 'ui-ic-sky'],
  '💾': ['save', 'ui-ic-sky'],
  '🗄': ['save', ''],
  '💰': ['coins', 'ui-ic-gold'],
  '☀': ['sun', 'ui-ic-amber'],
  '🌙': ['moon', 'ui-ic-violet'],
  '☁': ['cloud', 'ui-ic-sky'],
  '🌦': ['cloud', 'ui-ic-sky'],
  '🌧': ['cloud', 'ui-ic-sky'],
  '🌪': ['wind', 'ui-ic-sky'],
  '⛵': ['ship', 'ui-ic-sky'],
  '🚢': ['ship', 'ui-ic-sky'],
  '⚓': ['ship', 'ui-ic-sky'],
  '⚙': ['gear', ''],
  '🧰': ['gear', ''],
  '👤': ['user', 'ui-ic-sky'],
  '🧢': ['user', 'ui-ic-red'],
  '👷': ['user', 'ui-ic-amber'],
  '🤡': ['user', 'ui-ic-violet'],
  '📦': ['box', 'ui-ic-amber'],
  '📂': ['box', 'ui-ic-amber'],
  '📸': ['camera', 'ui-ic-sky'],
  '📷': ['camera', 'ui-ic-sky'],
  '🖼': ['camera', 'ui-ic-violet'],
  '🎬': ['camera', ''],
  '📺': ['camera', ''],
  '🪟': ['camera', ''],
  '🗑': ['trash', 'ui-ic-red'],
  '🔗': ['link', 'ui-ic-sky'],
  '📋': ['clipboard', ''],
  '📜': ['clipboard', 'ui-ic-amber'],
  '👁': ['eye', 'ui-ic-sky'],
  '🪞': ['eye', 'ui-ic-violet'],
  '🎵': ['music', 'ui-ic-violet'],
  '🎭': ['music', 'ui-ic-violet'],
  '🎡': ['music', 'ui-ic-amber'],
  '🎢': ['music', 'ui-ic-amber'],
  '🏟': ['landmark', 'ui-ic-sky'],
  '🎣': ['hook', 'ui-ic-sky'],
  '💪': ['swords', 'ui-ic-amber'],
  '🏋': ['swords', 'ui-ic-amber'],
  '🥋': ['swords', 'ui-ic-red'],
  '🟢': ['dot', 'ui-ic-emerald'],
  '💚': ['dot', 'ui-ic-emerald'],
  '🟣': ['dot', 'ui-ic-violet'],
  '⏹': ['stop', 'ui-ic-red'],
  '🪨': ['mega', ''],
  '🏺': ['orb', 'ui-ic-amber'],
  '🕊': ['sparkle', 'ui-ic-sky'],
  '🪶': ['sparkle', 'ui-ic-amber'],
  '🏠': ['home', 'ui-ic-amber'],
  '🏡': ['home', 'ui-ic-emerald'],
  '🏫': ['school', 'ui-ic-sky'],
  '★': ['legend', 'ui-ic-gold'],
  '☆': ['legend', ''],
  '✦': ['sparkle', 'ui-ic-gold'],
  '●': ['dot', ''],
  '○': ['dot', ''],
  '◆': ['sparkle', 'ui-ic-violet'],
  '◇': ['sparkle', ''],
  '✓': ['check', 'ui-ic-emerald'],
  '✔': ['check', 'ui-ic-emerald'],
  '✕': ['x', 'ui-ic-red'],
  '✖': ['x', 'ui-ic-red'],
  '🚲': ['compass', 'ui-ic-sky'],
  '✉': ['chat', ''],
  '♥': ['dot', 'ui-ic-red'],
  '❤': ['dot', 'ui-ic-red'],
};
const _UI_EMOJI_RE = new RegExp('(' + Object.keys(_UI_EMOJI_MAP).join('|') + ')\\uFE0F?', 'g');

export function replaceUiEmojis(html: string): string {
  if (!html) return html;
  const parts = html.split(/(<[^>]+>)/g);
  for (let i = 0; i < parts.length; i += 2) {
    const seg = parts[i];
    if (!seg) continue;
    _UI_EMOJI_RE.lastIndex = 0;
    if (_UI_EMOJI_RE.test(seg)) {
      _UI_EMOJI_RE.lastIndex = 0;
      parts[i] = seg.replace(_UI_EMOJI_RE, (_, em) => {
        const pair = _UI_EMOJI_MAP[em];
        return pair ? uiIc(pair[0], pair[1]) : em;
      });
    }
  }
  return parts.join('');
}

export function replaceUiEmojisInNode(root: Node | null): void {
  if (!root || typeof document === 'undefined') return;
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  const targets: Text[] = [];
  let n: Node | null;
  while ((n = walker.nextNode())) {
    const parentTag = n.parentElement && n.parentElement.tagName;
    if (parentTag === 'SCRIPT' || parentTag === 'STYLE' || parentTag === 'TEXTAREA' || parentTag === 'OPTION') continue;
    const v = n.nodeValue || '';
    _UI_EMOJI_RE.lastIndex = 0;
    if (v && _UI_EMOJI_RE.test(v)) targets.push(n as Text);
  }
  for (const tn of targets) {
    const raw = tn.nodeValue || '';
    const escaped = esc(raw);
    const replaced = replaceUiEmojis(escaped);
    if (replaced === escaped) continue;
    const tpl = document.createElement('template');
    tpl.innerHTML = replaced;
    tn.parentNode?.replaceChild(tpl.content, tn);
  }
}
