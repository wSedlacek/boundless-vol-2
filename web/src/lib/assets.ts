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
export const TYPE_IMG: string[] = META.typeUrls.map((u) => BASE + u);
export const CAT_IMG: string[] = META.catUrls.map((u) => BASE + u);
export const CAT_LBL = ['Status', 'Physical', 'Special'] as const;
export const GYM_BADGES = META.gymBadges;
export const TRK_TOTALS_INIT = META.trkTotalsInit;
export const TR_TID_TO_KEY = META.trTidToKey;

const MAP_KEY_SET = new Set(META.mapKeys);
const SHINY_KEY_SET = new Set(META.shinyKeys);
export const REF_SEC_SET = new Set(META.refSecIds);

function makeSetProxy(keys: string[], dir: string): Record<string, string> {
  const ks = new Set(keys);
  const pfx = BASE + dir;
  return new Proxy({} as Record<string, string>, {
    get(_, k) {
      return typeof k === 'string' && ks.has(k) ? `${pfx}${k}.webp` : '';
    },
    has(_, k) {
      return typeof k === 'string' && ks.has(k);
    },
    ownKeys() {
      return Array.from(ks);
    },
    getOwnPropertyDescriptor(_, k) {
      return typeof k === 'string' && ks.has(k)
        ? { enumerable: true, configurable: true, value: `${pfx}${k}.webp` }
        : undefined;
    },
  });
}

export const MON_IMG = makeSetProxy(META.monKeys, 'mon/');
export const TR_SPR_IMG = makeSetProxy(META.trSprKeys, 'tr/');
export const ITEM_ICONS = makeSetProxy(META.itemKeys, 'items/');

export function getMapImg(k: string | number): string {
  const s = String(k || '');
  return MAP_KEY_SET.has(s) ? `${BASE}maps/${s}.webp` : '';
}

export function getShinyImg(k: string | number): string {
  const s = String(k || '');
  return SHINY_KEY_SET.has(s) ? `${BASE}shiny/${s}.webp` : '';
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
    ? `<img class="t-img" src="${u}" alt="${nm}" title="${nm}" decoding="async">`
    : `<span class="t-pill" style="background:${TCOL[ti]};color:${TFG[ti]}">${nm}</span>`;
}

export function catImg(ci: number): string {
  const u = CAT_IMG[ci] || '';
  const l = CAT_LBL[ci] || 'Status';
  return u ? `<img class="cat-img" src="${u}" alt="${l}" title="${l}" decoding="async">` : l;
}
