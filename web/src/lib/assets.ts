import { CAT_LBL, battleIcon, categoryIconClass, typeIconHtml } from './components/guide/battle-icons';
export { CAT_LBL, typeIconHtml, esc };
import { decodeImage, spriteOffset } from './image-effects';
import { Effect } from 'effect';
import { t } from './i18n';
import { originalText } from './i18n-content';
import { asLoader, guideClient, resource, installDataset, boundedResources } from './guide-query';
import { binary, json } from './requests';
import { normalizeKey, esc } from './text-utils';
import { isElement, isTextNode } from './dom-guards';
import rawMeta from '../generated/meta.json';
import { UNWRITTEN_RETILED_MAP_KEYS } from './unwritten-retiled-maps';
import abilitycapsule from '../assets/items/abilitycapsule.svg';
import abilitypatch from '../assets/items/abilitypatch.svg';
import assaultvest from '../assets/items/assaultvest.svg';
import bellecostume from '../assets/items/bellecostume.svg';
import boosterenergy from '../assets/items/boosterenergy.svg';
import bottlecap from '../assets/items/bottlecap.svg';
import carefulmint from '../assets/items/carefulmint.svg';
import cornerstonemask from '../assets/items/cornerstonemask.svg';
import goldbottlecap from '../assets/items/goldbottlecap.svg';
import grassyseed from '../assets/items/grassyseed.svg';
import hearthflamemask from '../assets/items/hearthflamemask.svg';
import heavydutyboots from '../assets/items/heavydutyboots.svg';
import icestone from '../assets/items/icestone.svg';
import librecostume from '../assets/items/librecostume.svg';
import mtsilverpass from '../assets/items/mtsilverpass.svg';
import pixieplate from '../assets/items/pixieplate.svg';
import prisonbottle from '../assets/items/prisonbottle.svg';
import reinsofunity from '../assets/items/reinsofunity.svg';
import rustedshield from '../assets/items/rustedshield.svg';
import rustedsword from '../assets/items/rustedsword.svg';
import safetygoggles from '../assets/items/safetygoggles.svg';
import stoneblue from '../assets/items/stoneblue.svg';
import stonegold from '../assets/items/stonegold.svg';
import stonegreen from '../assets/items/stonegreen.svg';
import stonepink from '../assets/items/stonepink.svg';
import stonepurple from '../assets/items/stonepurple.svg';
import stonered from '../assets/items/stonered.svg';
import stonesteel from '../assets/items/stonesteel.svg';
import tealmask from '../assets/items/tealmask.svg';
import terrainextender from '../assets/items/terrainextender.svg';
import weaknesspolicy from '../assets/items/weaknesspolicy.svg';
import wellspringmask from '../assets/items/wellspringmask.svg';
import linkingCordIcon from '../assets/items/linkingcord.webp';
import type { GuideMeta } from './types';

export const META: GuideMeta = rawMeta;
export const BASE: string = import.meta.env.BASE_URL || './';

export const BLANK_GIF = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';

const CANONICAL_TYPE_COLORS: Readonly<Record<string, string>> = {
  normal: '#52525b',
  fire: '#dc2626',
  water: '#2563eb',
  electric: '#ca8a04',
  grass: '#16a34a',
  ice: '#0284c7',
  fighting: '#b91c1c',
  poison: '#9333ea',
  ground: '#b45309',
  flying: '#6366f1',
  psychic: '#db2777',
  bug: '#65a30d',
  rock: '#78716c',
  ghost: '#6d28d9',
  dragon: '#4f46e5',
  dark: '#3f3f46',
  steel: '#475569',
  fairy: '#c026d3',
};

export const TYPES: Array<string> = META.types;
export const TCOL: Array<string> = TYPES.map(
  (name, i) => CANONICAL_TYPE_COLORS[name.toLowerCase()] ?? META.tcol[i] ?? '#52525b',
);

export const TYPE_EFF: Array<number>[] = META.typeEff;

export const GYM_BADGES = META.gymBadges;
export const TRK_TOTALS_INIT = META.trkTotalsInit;
const TR_TID_TO_KEY = META.trTidToKey;

const MAP_KEY_SET = new Set([...META.mapKeys, '97', '1111']);
const SHINY_KEY_SET = new Set(META.shinyKeys);
const ANI_KEY_SET = new Set(META.aniKeys || []);

// Single-request binary sprite pack loader (2,039 mon/tr/item WebPs in 1.29 MB -> 0 HTTP requests & 0 pop-in!)
interface PackGroup {
  bytes: Uint8Array;
  index: Record<string, [number, number]>;
}

const _packGroups: Record<string, PackGroup> = Object.create(null);
const _blobCache: Record<string, string> = Object.create(null);

if (import.meta.hot) {
  import.meta.hot.dispose(() => {
    for (const url of Object.values(_blobCache)) {
      URL.revokeObjectURL(url);
    }
  });
}
let _corePackReady = false;
let _shinyPackReady = false;
let _mapLqip: Record<string, string> | null = null;

function _parseBinPack(buf: ArrayBuffer): void {
  if (buf.byteLength < 8) {
    throw new Error(t('error.sprites'));
  }

  const view = new DataView(buf);
  const hdrLen = view.getUint32(0, true);

  if (4 + hdrLen > buf.byteLength) {
    throw new Error(t('error.spriteHeader'));
  }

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

function spriteDataset(path: string, ready: () => void) {
  if (!path) {
    return Effect.void;
  }
  // Until the pack arrives, visible sprites load one by one. The pack must not
  // take bandwidth from those tiny files or from chapter artwork.
  return installDataset(path, binary(BASE + path, { priority: 'low' }), (buf) => {
    _parseBinPack(buf);
    ready();
  });
}

export const loadSpritePack = spriteDataset(META.data.spritesCore, () => {
  _corePackReady = true;
});
export const loadShinyPack = spriteDataset(META.data.spritesShiny, () => {
  _shinyPackReady = true;
});
export const ensureSpritePackLoaded = asLoader(Effect.ignore(loadSpritePack));
export const ensureShinyPackLoaded = asLoader(Effect.ignore(loadShinyPack));

const mapPreviewPath = META.data.mapLqip;
export const ensureMapLqipLoaded = asLoader(
  mapPreviewPath
    ? Effect.ignore(
        installDataset(mapPreviewPath, json<Record<string, string>>(BASE + mapPreviewPath), (data) => {
          _mapLqip = data;
        }),
      )
    : Effect.void,
);

export function getMapLqip(k: string | number): string {
  return (_mapLqip && _mapLqip[String(k || '')]) || '';
}

function _resolvePackUrl(grp: string, k: string, fallbackUrl: string): string {
  const ck = `${grp}:${k}`;
  const hit = _blobCache[ck];

  if (hit) {
    return hit;
  }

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
  const m = /\.([0-9a-f]{6,16})\.[a-z0-9]+$/i.exec(String(relUrl || ''));

  return m ? (m[1] ?? '') : '';
}

const _CORE_SPR_VER = _extractAssetHash(META.data && META.data.spritesCore);
const _SHINY_SPR_VER = _extractAssetHash(META.data && META.data.spritesShiny);

function makeSetProxy(
  keys: Array<string>,
  dir: string,
  grp: string,
  ver = '',
  staticAssets?: Readonly<Record<string, string>>,
): Record<string, string> {
  const ks = new Set(keys);
  const pfx = BASE + dir;
  const qs = ver ? `?v=${ver}` : '';
  const resolveUrl = (k: string): string => {
    const fallbackUrl = staticAssets?.[k] || `${pfx}${k}.webp${qs}`;
    return _resolvePackUrl(grp, k, fallbackUrl);
  };

  return new Proxy(
    {},
    {
      get(_, k) {
        if (typeof k !== 'string' || !ks.has(k)) {
          return '';
        }

        return resolveUrl(k);
      },
      has(_, k) {
        return typeof k === 'string' && ks.has(k);
      },
      ownKeys() {
        return [...ks];
      },
      getOwnPropertyDescriptor(_, k) {
        return typeof k === 'string' && ks.has(k)
          ? { enumerable: true, configurable: true, value: resolveUrl(k) }
          : undefined;
      },
    },
  );
}

const STATIC_ITEM_ICONS: Readonly<Record<string, string>> = {
  linkingcord: linkingCordIcon,
  abilitycapsule,
  abilitypatch,
  abomasite: stonegreen,
  absolite: stonepurple,
  absolitez: stonepurple,
  aerodactylite: stonesteel,
  aggronite: stonesteel,
  ampharosite: stonegold,
  assaultvest,
  audinite: stonepink,
  baxcalibrite: stonepurple,
  beedrillite: stonegreen,
  bellecostume,
  blastoisinite: stoneblue,
  blastoisiniteg: stoneblue,
  blazikenite: stonered,
  boosterenergy,
  bottlecap,
  butterfreeiteg: stonepurple,
  cameruptite: stonered,
  carefulmint,
  charizarditeg: stonered,
  charizarditex: stonesteel,
  chimechite: stonepink,
  coalossaliteg: stonesteel,
  cornerstonemask,
  corviknightiteg: stonepurple,
  diancite: stonepink,
  dragoninite: stonegold,
  emboarite: stonered,
  falinksite: stonegold,
  feraligite: stoneblue,
  froslassite: stoneblue,
  galladite: stonegreen,
  garbodoriteg: stonegreen,
  gardevoirite: stonepink,
  gengarite: stonepurple,
  glimmoranite: stonepurple,
  goldbottlecap,
  golisopite: stoneblue,
  golurkite: stoneblue,
  grassyseed,
  gyaradosite: stoneblue,
  hawluchanite: stonered,
  hearthflamemask,
  heatranite: stonered,
  heavydutyboots,
  heracronite: stoneblue,
  houndoominite: stonered,
  icestone,
  kangaskhanite: stonegold,
  librecostume,
  lopunnite: stonepink,
  lucarionitez: stoneblue,
  machampiteg: stonepurple,
  manectite: stonegold,
  mawilite: stonepink,
  medichamite: stonered,
  meganiumite: stonegreen,
  mtsilverpass,
  pidgeotite: stonegold,
  pinsirite: stonegold,
  pixieplate,
  prisonbottle,
  pyroarite: stonered,
  reinsofunity,
  rustedshield,
  rustedsword,
  sablenite: stonepurple,
  safetygoggles,
  salamencite: stoneblue,
  sceptilite: stonegreen,
  scizorite: stonered,
  scolipite: stonepurple,
  sharpedonite: stoneblue,
  skarmorite: stonesteel,
  slowbronite: stonepurple,
  staraptite: stonesteel,
  steelixite: stonesteel,
  swampertite: stoneblue,
  tealmask,
  terapagosite: stoneblue,
  terrainextender,
  tyranitarite: stonesteel,
  venusaurite: stonegreen,
  victreebelite: stonegreen,
  weaknesspolicy,
  wellspringmask,
  zeraorite: stonegold,
  zygardite: stonegreen,
};

export const MON_IMG = makeSetProxy(META.monKeys, 'mon/', 'm', _CORE_SPR_VER);
// Reserve a separate namespace so Act I never replaces a sequel trainer in the sprite pack.
export const BW1_SPRITE_IDS = {
  waiter: 10_008,
  twins: 10_016,
  lenora: 10_019,
  elesa: 10_021,
  cheren: 10_037,
  bianca: 10_038,
  plasmagrunt: 10_039,
  n: 10_040,
  richboy: 10_041,
  pilot: 10_043,
  acetrainerf: 10_049,
  iris: 10_055,
  backers: 10_069,
  plasmagruntf: 10_077,
  ghetsis: 10_082,
  policeman: 10_086,
  cyclist: 10_090,
  cyclistf: 10_091,
};
const originalSprites: Record<string, string> = Object.fromEntries(
  Object.entries(BW1_SPRITE_IDS).map(([slug, id]) => [id, BASE + 'art/trainers/bw1/' + slug + '.png']),
);
export const TR_SPR_IMG = makeSetProxy(
  [...META.trSprKeys, ...Object.keys(originalSprites)],
  'tr/',
  't',
  _CORE_SPR_VER,
  originalSprites,
);
export const ITEM_ICONS = makeSetProxy(
  [...META.itemKeys, ...Object.keys(STATIC_ITEM_ICONS)],
  'items/',
  'i',
  _CORE_SPR_VER,
  STATIC_ITEM_ICONS,
);

/** Canonical non-blob sprite URL safe for OBS browser sources and external consumers. */
export function getSpriteNetworkUrl(grp: 'mon' | 'shiny' | 'tr' | 'items', key: string): string {
  const s = String(key || '');

  if (grp === 'tr' && originalSprites[s]) {
    return originalSprites[s];
  }
  if (grp === 'items' && s && STATIC_ITEM_ICONS[s]) {
    return STATIC_ITEM_ICONS[s];
  }

  return s ? `${BASE}${grp}/${s}.webp` : '';
}

export function resolveMapAssetKey(k: string | number, edition?: 'vol2' | 'unwritten'): string {
  const s = String(k || '');
  if (!s) {
    return '';
  }
  const activeEdition =
    edition ??
    (typeof document !== 'undefined' && document.documentElement.dataset['edition'] === 'unwritten'
      ? 'unwritten'
      : 'vol2');
  if (activeEdition === 'unwritten' && UNWRITTEN_RETILED_MAP_KEYS.has(s)) {
    const retiled = `v3_${s}`;
    if (MAP_KEY_SET.has(retiled)) {
      return retiled;
    }
  }
  return s;
}

export function getMapImg(k: string | number, edition?: 'vol2' | 'unwritten'): string {
  const assetKey = resolveMapAssetKey(k, edition);

  return MAP_KEY_SET.has(assetKey) ? `${BASE}maps/${assetKey}.webp` : '';
}

// Keep a bounded adaptive ring of pre-decoded 3D map Images so Safari keeps them hot in GPU/RAM
// Without blowing mobile Safari's Jetsam RAM budget (6 maps ~15-20MB on mobile, 20 on desktop).
const _preloadedMapKeys = new Set<string>();
const _decodedMapRing: Array<[string, HTMLImageElement]> = [];

function _getMaxDecodedMaps(): number {
  if (typeof navigator !== 'undefined') {
    const dm = (navigator as any).deviceMemory;

    if (typeof dm === 'number' && dm <= 4) {
      return 6;
    }
  }

  if (typeof window !== 'undefined' && window.matchMedia && window.matchMedia('(max-width: 760px)').matches) {
    return 6;
  }

  return 20;
}

export function preloadMapImg(k: string | number, edition?: 'vol2' | 'unwritten'): void {
  const s = resolveMapAssetKey(k, edition);

  if (!s || !MAP_KEY_SET.has(s) || _preloadedMapKeys.has(s)) {
    return;
  }

  if (typeof navigator !== 'undefined' && (navigator as any).connection?.saveData) {
    return;
  }

  _preloadedMapKeys.add(s);

  if (typeof Image === 'undefined') {
    return;
  }

  const im = new Image();
  im.decoding = 'async';

  if ('fetchPriority' in im) {
    (im as any).fetchPriority = 'low';
  }

  im.src = `${BASE}maps/${s}.webp`;

  if (typeof im.decode === 'function') {
    im.decode().catch(() => {});
  }

  _decodedMapRing.push([s, im]);
  const maxMaps = _getMaxDecodedMaps();

  while (_decodedMapRing.length > maxMaps) {
    const old = _decodedMapRing.shift();

    if (old) {
      _preloadedMapKeys.delete(old[0]);
    }
  }
}

export function getShinyImg(k: string | number): string {
  const s = String(k || '');

  if (!SHINY_KEY_SET.has(s)) {
    return '';
  }

  const qs = _SHINY_SPR_VER ? `?v=${_SHINY_SPR_VER}` : '';

  return _resolvePackUrl('s', s, `${BASE}shiny/${s}.webp${qs}`);
}

// Animated Pokémon sprite resolver (Gen 5 pixel-art `gen5ani` -> `ani` fallback -> static ROM sprite)

const clean = (x: string) => normalizeKey(x);

function toShowdownSpriteSlug(name: string): string {
  let s = String(name || '').trim();

  if (!s) {
    return '';
  }

  s = s.normalize('NFD').replaceAll(/[\u0300-\u036F]/g, '');
  s = s.replaceAll('♀', 'f').replaceAll('♂', 'm');

  // Mega / Gigantamax / Primal / Regional prefixes
  let m: RegExpMatchArray | null;

  if ((m = /^Mega\s+(.+?)\s+G$/i.exec(s))) {
    return `${clean(m[1] ?? '')}-gmax`;
  }

  if ((m = /^Mega\s+(.+?)\s+([XY])$/i.exec(s))) {
    return `${clean(m[1] ?? '')}-mega${(m[2] ?? '').toLowerCase()}`;
  }

  if ((m = /^Mega\s+(.+)$/i.exec(s))) {
    return `${clean(m[1] ?? '')}-mega`;
  }

  if ((m = /^Primal\s+(.+)$/i.exec(s))) {
    return `${clean(m[1] ?? '')}-primal`;
  }

  if ((m = /^Alolan\s+(.+)$/i.exec(s))) {
    return `${clean(m[1] ?? '')}-alola`;
  }

  if ((m = /^Galarian\s+(.+)$/i.exec(s))) {
    return `${clean(m[1] ?? '')}-galar`;
  }

  if ((m = /^Hisuian\s+(.+)$/i.exec(s))) {
    return `${clean(m[1] ?? '')}-hisui`;
  }

  if ((m = /^Paldean\s+(.+)$/i.exec(s))) {
    const rest = m[1] ?? '';
    const pm = /^(.+?)\s*\((.+)\)$/.exec(rest);

    if (pm) {
      const f = clean((pm[2] ?? '').replaceAll(/\b(breed|form|forme)\b/gi, ''));

      return f ? `${clean(pm[1] ?? '')}-paldea${f}` : `${clean(pm[1] ?? '')}-paldea`;
    }

    return `${clean(rest)}-paldea`;
  }

  // Parenthesized forms: e.g. "Keldeo (Resolute Form)", "Zacian (Crowned Sword)", "Rotom (Wash)"
  if ((m = /^(.+?)\s*\((.+)\)$/.exec(s))) {
    const base = clean(m[1] ?? '');
    let formRaw = (m[2] ?? '').trim();

    if (/^Form\s*\d+$/i.test(formRaw)) {
      return base;
    }

    if (/^Crowned\b/i.test(formRaw)) {
      return `${base}-crowned`;
    }

    if (/^Original Cap$/i.test(formRaw)) {
      return `${base}-original`;
    }

    if (/^Partner Cap$/i.test(formRaw)) {
      return `${base}-partner`;
    }

    if (/^World Cap$/i.test(formRaw)) {
      return `${base}-world`;
    }

    formRaw = formRaw
      .replaceAll(/\b(Forme?|Style|Mode|Cloak|Coat|Size|Plumage|Mask|Breed|Drive|Cap|Rotom|Wings?|Mane)\b/gi, '')
      .trim();
    const form = clean(formRaw);

    if (
      !form ||
      form === 'normal' ||
      form === 'standard' ||
      form === 'incarnate' ||
      form === 'ordinary' ||
      form === 'average' ||
      form === 'altered' ||
      form === 'land' ||
      form === 'plant' ||
      form === 'redstriped' ||
      form === 'midday' ||
      form === 'solo' ||
      form === 'aria' ||
      form === 'shield' ||
      form === 'confined' ||
      form === 'hero' ||
      form === 'single' ||
      form === 'baile'
    ) {
      return base;
    }

    if (form === 'female') {
      return `${base}-f`;
    }

    return `${base}-${form}`;
  }

  return clean(s);
}

// Genuine in-game Boundless Black 2 Vol. II B2ST animated sprite decoder (.b2a)
interface RomSpriteAnim {
  w: number;
  h: number;
  palN: Uint8Array;
  palS: Uint8Array;
  seq: Array<[number, number]>;
  frames: Array<Uint8Array>;
}

export function hasRomAnimation(monKey: string): boolean {
  return Boolean(monKey) && ANI_KEY_SET.has(monKey);
}

async function _inflateZlib(bytes: Uint8Array): Promise<Uint8Array> {
  if (typeof DecompressionStream === 'undefined') {
    throw new Error(t('error.decompress'));
  }

  const ds = new DecompressionStream('deflate');
  const writer = ds.writable.getWriter();

  const [out] = await Promise.all([
    new Response(ds.readable).arrayBuffer(),
    writer.write(new Uint8Array(bytes)),
    writer.close(),
  ]);

  return new Uint8Array(out);
}

const animations = boundedResources<RomSpriteAnim | null>('animation', () => 16);

export async function loadRomAnimation(monKey: string): Promise<RomSpriteAnim | null> {
  if (!hasRomAnimation(monKey)) {
    return null;
  }

  return animations
    .load(
      monKey,
      binary(`${BASE}ani/${monKey}.b2a`).pipe(
        Effect.flatMap((buf) =>
          Effect.tryPromise(async () => {
            const u8 = new Uint8Array(buf);

            if (u8.byteLength < 120 || u8[0] !== 0x42 || u8[1] !== 0x32 || u8[2] !== 0x41 || u8[3] !== 0x31) {
              return null;
            }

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
            const frames: Array<Uint8Array> = [];
            let prev = new Uint8Array(fsz);

            for (let fi = 0; fi < nf; fi++) {
              const cur = new Uint8Array(fsz);
              const base = fi * fsz;

              for (let j = 0; j < fsz; j++) {
                cur[j] = (prev[j] ?? 0) ^ (deltas[base + j] || 0);
              }

              frames.push(cur);
              prev = cur;
            }

            const anim: RomSpriteAnim = { w, h, palN, palS, seq, frames };

            return anim;
          }),
        ),
      ),
    )
    .catch(() => null);
}

export async function resolveAnimatedSprite(name: string, isShiny: boolean) {
  // Authentic Gen 5 DS pixel-art animations only (NEVER fall back to 3D `ani/` models!)
  const slug = toShowdownSpriteSlug(name);

  if (!slug) {
    return null;
  }

  const base = 'https://play.pokemonshowdown.com/sprites/';
  const gen5Url = `${base}${isShiny ? 'gen5ani-shiny' : 'gen5ani'}/${slug}.gif`;

  return guideClient.fetchQuery(
    resource(
      'sprite-url',
      gen5Url,
      decodeImage(gen5Url, true).pipe(
        Effect.map((image) => ({ url: gen5Url, offset: spriteOffset(image) })),
        Effect.orElseSucceed(() => null),
      ),
    ),
  );
}

export function trkKeyForTid(tid: string | number): string {
  const s = String(tid || '');

  return TR_TID_TO_KEY[s] || `tr:${s}`;
}

const typeIcons = TYPES.map((name) => (name ? typeIconHtml(name) : ''));
const categoryIcons = CAT_LBL.map((name, i) => battleIcon(categoryIconClass(i), name));
export function tpill(ti: number): string {
  return typeIcons[ti] ?? '';
}
export function catImg(ci: number): string {
  return categoryIcons[ci] ?? '';
}

function uiIc(id: string, cls: string, glyph: string): string {
  return `<svg data-ui-glyph="${glyph}" class="ui-ic${cls ? ` ${cls}` : ''}" aria-hidden="true"><use href="#ic-${id}"/></svg>`;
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

const _UI_EMOJI_RE = new RegExp(`(${Object.keys(_UI_EMOJI_MAP).join('|')})\\uFE0F?`, 'g');
const _HTML_TAG_SPLIT_RE = /(<(?:[^>"']|"[^"]*"|'[^']*')*>)/g;

export function replaceUiEmojis(html: string): string {
  if (!html) {
    return html;
  }

  _UI_EMOJI_RE.lastIndex = 0;

  if (!_UI_EMOJI_RE.test(html)) {
    return html;
  }

  const swap = (segment: string) =>
    segment.replace(_UI_EMOJI_RE, (match: string, em: string) => {
      const pair = _UI_EMOJI_MAP[em];
      return pair ? uiIc(pair[0], pair[1], match) : em;
    });

  if (!html.includes('<')) {
    return swap(html);
  }

  // Split by HTML tags respecting quoted attributes so `>` inside attributes is never misread.
  return html
    .split(_HTML_TAG_SPLIT_RE)
    .map((part, idx) => (idx % 2 === 1 ? part : swap(part)))
    .join('');
}

function hydrateMissingItemIcons(root: Node): void {
  if (typeof document === 'undefined') {
    return;
  }

  const container =
    root.nodeType === Node.ELEMENT_NODE || root.nodeType === Node.DOCUMENT_FRAGMENT_NODE
      ? (root as Element | DocumentFragment)
      : null;

  if (!container) {
    return;
  }

  const targets = Array.from(container.querySelectorAll('[data-item-link]'));
  if (isElement(container) && container.hasAttribute('data-item-link')) {
    targets.push(container);
  }
  for (const el of targets) {
    const key = el.getAttribute('data-item-link') ?? '';
    if (!Object.hasOwn(STATIC_ITEM_ICONS, key) || el.classList.contains('atlas-pin') || el.querySelector('img')) {
      continue;
    }
    const src = ITEM_ICONS[key];
    if (!src) {
      continue;
    }
    const img = document.createElement('img');
    img.className = 'it-ic';
    img.dataset['item'] = key;
    img.src = src;
    img.width = 24;
    img.height = 24;
    img.decoding = 'async';
    img.alt = '';

    if (el.classList.contains('ki-card')) {
      const wrap = el.querySelector('.ki-nm-wrap');

      if (wrap) {
        wrap.prepend(img);
      }

      continue;
    }

    const cb = el.querySelector(':scope > input[type="checkbox"]');

    if (cb) {
      cb.after(img);
    } else {
      el.prepend(img);
    }
  }
}

export function replaceUiEmojisInNode(root: Node | null): void {
  if (!root || typeof document === 'undefined') {
    return;
  }

  hydrateMissingItemIcons(root);

  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  const targets: Array<Text> = [];
  let n: Node | null;

  while ((n = walker.nextNode())) {
    const parentTag = n.parentElement && n.parentElement.tagName;

    if (parentTag === 'SCRIPT' || parentTag === 'STYLE' || parentTag === 'TEXTAREA' || parentTag === 'OPTION') {
      continue;
    }

    const v = n.nodeValue || '';
    _UI_EMOJI_RE.lastIndex = 0;

    if (v && _UI_EMOJI_RE.test(v)) {
      targets.push(n as Text);
    }
  }

  for (const tn of targets) {
    // The translator may have observed this insertion before the icon renderer.
    const raw = originalText(tn);
    const escaped = esc(raw);
    const replaced = replaceUiEmojis(escaped);

    if (replaced === escaped) {
      continue;
    }

    const tpl = document.createElement('template');
    tpl.innerHTML = replaced;
    tn.parentNode?.replaceChild(tpl.content, tn);
  }
}

/** Normalize only changed branches. Walking the whole guide on each sprite,
 * tracker or virtual block update makes scroll cost grow with reading depth. */
export function observeGuideIcons(root: HTMLElement): () => void {
  const pending = new Set<Element>();
  const observerOpts: MutationObserverInit = { childList: true, subtree: true, characterData: true };
  let selfMutating = false;
  let stopped = false;

  const observer = new MutationObserver((records) => {
    if (selfMutating) {
      return;
    }

    for (const record of records) {
      if (record.type === 'characterData') {
        if (record.target.parentElement) {
          pending.add(record.target.parentElement);
        }
        continue;
      }

      for (const node of record.addedNodes) {
        if (isElement(node)) {
          pending.add(node);
        } else if (isTextNode(node) && node.parentElement) {
          pending.add(node.parentElement);
        }
      }
    }

    if (!pending.size) {
      return;
    }

    // MutationObserver already batches changes before paint. Disconnect while replacing
    // text nodes so our own DOM writes never enqueue a redundant follow-up callback.
    selfMutating = true;
    observer.disconnect();
    try {
      for (const branch of pending) {
        if (!root.contains(branch)) {
          continue;
        }

        const text = branch.textContent;

        if (!text) {
          continue;
        }

        if (text.includes('Linking Cord')) {
          hydrateMissingItemIcons(branch);
        }

        _UI_EMOJI_RE.lastIndex = 0;

        if (!_UI_EMOJI_RE.test(text)) {
          continue;
        }

        replaceUiEmojisInNode(branch);
      }
    } finally {
      pending.clear();
      selfMutating = false;
      if (!stopped) {
        observer.observe(root, observerOpts);
      }
    }
  });

  replaceUiEmojisInNode(root);
  observer.observe(root, observerOpts);

  return () => {
    stopped = true;
    observer.disconnect();
    pending.clear();
  };
}
