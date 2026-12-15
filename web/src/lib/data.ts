import { BASE, META } from './assets';
import type { DexEntry, MapMeta, TrainerMon, TrainerRec } from './types';

// Mutable registries populated in-place on first fetch so every consumer shares references
export const MAPS_META: Record<string, MapMeta> = {};
export const MOVES: Record<string, any> = {};
export const TM_STD: Record<string, any> = {};
export const TM_EXT: Record<string, any> = {};
export const ITEMS_DB: Record<string, any> = {};
export const ABILITIES_DB: Record<string, any> = {};
export const EVO_EDGES: Record<string, any[]> = {};
export const EVO_PARENTS: Record<number, number[]> = {};
export const DEX: DexEntry[] = [];
export const DEX_BY_I: Record<number, DexEntry> = {};
export const DEX_BY_NAME: Record<string, number> = {};
export const DEX_BY_DEXNUM: Record<number, DexEntry[]> = {};
export const PF_DATA: Record<string, any> = {};

let _trainersCache: Record<string, TrainerRec> = {};
let _trMonsCache: Record<string, TrainerMon> = {};
let _bossByPidxCache: Record<number, any[]> | null = null;
let _idMap: Record<string, string> | null = null;

export let coreReady = false;
export let dexReady = false;
export let trMonsReady = false;
export let pfReady = false;

let _corePromise: Promise<void> | null = null;
let _dexPromise: Promise<void> | null = null;
let _trMonsPromise: Promise<void> | null = null;
let _pfPromise: Promise<void> | null = null;
let _idMapPromise: Promise<Record<string, string>> | null = null;
const _chunkPromises: Record<string, Promise<string>> = Object.create(null);
const _chunkTextCache: Record<string, string> = Object.create(null);

const _onDexReadyListeners: Array<() => void> = [];
export function onDexReady(fn: () => void): void {
  if (dexReady) fn();
  else _onDexReadyListeners.push(fn);
}

async function fetchJson<T>(relUrl: string): Promise<T> {
  const res = await fetch(BASE + relUrl);
  if (!res.ok) throw new Error(`HTTP ${res.status} loading ${relUrl}`);
  return res.json();
}

export function ensureCoreLoaded(): Promise<void> {
  if (coreReady) return Promise.resolve();
  if (!_corePromise) {
    _corePromise = fetchJson<any>(META.data.core).then((d) => {
      Object.assign(MAPS_META, d.MAPS_META || {});
      Object.assign(MOVES, d.MOVES || {});
      Object.assign(TM_STD, d.TM_STD || {});
      Object.assign(TM_EXT, d.TM_EXT || {});
      Object.assign(ITEMS_DB, d.ITEMS_DB || {});
      Object.assign(ABILITIES_DB, d.ABILITIES_DB || {});
      Object.assign(EVO_EDGES, d.EVO_EDGES || {});
      _trainersCache = d.trainers || {};
      for (const [fromI, list] of Object.entries(EVO_EDGES)) {
        const fi = Number(fromI);
        for (const e of list) {
          const ti = e[0];
          if (!EVO_PARENTS[ti]) EVO_PARENTS[ti] = [];
          if (!EVO_PARENTS[ti].includes(fi)) EVO_PARENTS[ti].push(fi);
        }
      }
      coreReady = true;
    });
  }
  return _corePromise;
}

export function ensureDexLoaded(): Promise<void> {
  if (dexReady) return Promise.resolve();
  if (!_dexPromise) {
    _dexPromise = fetchJson<DexEntry[]>(META.data.dex).then((arr) => {
      if (DEX.length === 0 && Array.isArray(arr)) {
        DEX.push(...arr);
        for (const p of DEX) {
          DEX_BY_I[p.i] = p;
          const nk = p.n.toLowerCase().replace(/[^a-z0-9]/g, '');
          if (!(nk in DEX_BY_NAME)) DEX_BY_NAME[nk] = p.i;
          if (!DEX_BY_DEXNUM[p.d]) DEX_BY_DEXNUM[p.d] = [];
          DEX_BY_DEXNUM[p.d].push(p);
        }
      }
      dexReady = true;
      for (const fn of _onDexReadyListeners.splice(0)) fn();
    });
  }
  return _dexPromise;
}

export function ensureTrMonsLoaded(): Promise<void> {
  if (trMonsReady) return Promise.resolve();
  if (!_trMonsPromise) {
    _trMonsPromise = fetchJson<Record<string, TrainerMon>>(META.data.trMons).then((obj) => {
      _trMonsCache = obj || {};
      _bossByPidxCache = null;
      trMonsReady = true;
    });
  }
  return _trMonsPromise;
}

export function ensurePfDataLoaded(): Promise<void> {
  if (pfReady) return Promise.resolve();
  if (!_pfPromise) {
    _pfPromise = fetchJson<Record<string, any>>(META.data.pf).then((d) => {
      Object.assign(PF_DATA, d || {});
      pfReady = true;
    });
  }
  return _pfPromise;
}

export function ensureIdMapLoaded(): Promise<Record<string, string>> {
  if (_idMap) return Promise.resolve(_idMap);
  if (!_idMapPromise) {
    _idMapPromise = fetchJson<Record<string, string>>(META.data.idMap).then((m) => {
      _idMap = m || {};
      return _idMap;
    });
  }
  return _idMapPromise;
}

export function getIdMapSync(): Record<string, string> | null {
  return _idMap;
}

export function getTrainers(): Record<string, TrainerRec> {
  return _trainersCache;
}

export function getTrainerMons(): Record<string, TrainerMon> {
  return _trMonsCache;
}

export function getBossByPidx(): Record<number, any[]> {
  if (!_bossByPidxCache && coreReady && trMonsReady) {
    _bossByPidxCache = {};
    const trs = getTrainers();
    for (const [tmk, tm] of Object.entries(getTrainerMons())) {
      if (!_bossByPidxCache[tm.i]) _bossByPidxCache[tm.i] = [];
      const trRec = trs[String(tm.tid)] || null;
      const trNm = (trRec && trRec.n) || tm.tr;
      const trLoc = (trRec && (trRec.loc || trRec.ch)) || tm.md || '';
      const trSpr = trRec && trRec.s != null ? trRec.s : -1;
      const prio = trRec && trRec.p != null ? trRec.p : 0;
      _bossByPidxCache[tm.i].push([tmk, tm.tid, trNm, tm.lv, trLoc, trSpr, prio]);
    }
    for (const k of Object.keys(_bossByPidxCache)) {
      const list = _bossByPidxCache[Number(k)];
      list.sort((a, b) => b[6] - a[6] || a[3] - b[3]);
      if (list.length > 24) list.length = 24;
    }
  }
  return _bossByPidxCache || {};
}

export interface BlockPackMeta {
  start: number;
  count: number;
  url: string;
}

export interface SectionChunkPayload {
  shell: string;
  blocks: string[];
  packs?: BlockPackMeta[];
}

const _chunkJsonPromises: Record<string, Promise<SectionChunkPayload>> = Object.create(null);
const _chunkJsonCache: Record<string, SectionChunkPayload> = Object.create(null);
const _packPromises: Record<string, Promise<string[]>> = Object.create(null);
// Bounded LRU cache for HTML block packs (10 packs ~1.5-2MB on mobile, 24 on desktop;
// evicted packs stay on disk in Service Worker Cache Storage for ~2ms re-reads).
const _packCache = new Map<string, string[]>();
let _onPackEvict: ((url: string) => void) | null = null;

function _getMaxCachedPacks(): number {
  if (typeof navigator !== 'undefined') {
    const dm = (navigator as any).deviceMemory;
    if (typeof dm === 'number' && dm <= 4) return 10;
  }
  if (typeof window !== 'undefined' && window.matchMedia && window.matchMedia('(max-width: 768px)').matches) {
    return 10;
  }
  return 24;
}

export function setPackEvictHandler(fn: (url: string) => void): void {
  _onPackEvict = fn;
}

function _touchPackCache(relUrl: string, blocks: string[]): void {
  _packCache.delete(relUrl);
  _packCache.set(relUrl, blocks);
  const maxPacks = _getMaxCachedPacks();
  while (_packCache.size > maxPacks) {
    const oldest = _packCache.keys().next().value;
    if (!oldest) break;
    _packCache.delete(oldest);
    if (_onPackEvict) _onPackEvict(oldest);
  }
}

export function getCachedSectionChunkSync(relUrl: string): SectionChunkPayload | null {
  return _chunkJsonCache[relUrl] ?? null;
}

export function fetchSectionChunk(relUrl: string): Promise<SectionChunkPayload> {
  if (_chunkJsonCache[relUrl] !== undefined) {
    return Promise.resolve(_chunkJsonCache[relUrl]);
  }
  if (!_chunkJsonPromises[relUrl]) {
    _chunkJsonPromises[relUrl] = fetch(BASE + relUrl)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status} loading ${relUrl}`);
        return r.json() as Promise<SectionChunkPayload>;
      })
      .then((payload) => {
        _chunkJsonCache[relUrl] = payload;
        return payload;
      })
      .catch((err) => {
        delete _chunkJsonPromises[relUrl];
        throw err;
      });
  }
  return _chunkJsonPromises[relUrl];
}

export function prefetchSectionChunk(relUrl: string): void {
  if (!relUrl || _chunkJsonCache[relUrl] !== undefined || _chunkJsonPromises[relUrl]) return;
  fetchSectionChunk(relUrl).catch(() => {});
}

export function fetchBlockPack(relUrl: string): Promise<string[]> {
  const hit = _packCache.get(relUrl);
  if (hit !== undefined) {
    _packCache.delete(relUrl);
    _packCache.set(relUrl, hit);
    return Promise.resolve(hit);
  }
  if (!_packPromises[relUrl]) {
    _packPromises[relUrl] = fetch(BASE + relUrl)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status} loading ${relUrl}`);
        return r.json() as Promise<string[]>;
      })
      .then((blocks) => {
        _touchPackCache(relUrl, blocks);
        delete _packPromises[relUrl];
        return blocks;
      })
      .catch((err) => {
        delete _packPromises[relUrl];
        throw err;
      });
  }
  return _packPromises[relUrl];
}

export function prefetchBlockPack(relUrl: string): void {
  if (!relUrl || _packCache.has(relUrl) || _packPromises[relUrl]) return;
  fetchBlockPack(relUrl).catch(() => {});
}

export function getCachedChunkSync(relUrl: string): string | null {
  return _chunkTextCache[relUrl] ?? null;
}

export function fetchChunk(relUrl: string): Promise<string> {
  if (_chunkTextCache[relUrl] !== undefined) {
    return Promise.resolve(_chunkTextCache[relUrl]);
  }
  if (!_chunkPromises[relUrl]) {
    _chunkPromises[relUrl] = fetch(BASE + relUrl)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status} loading ${relUrl}`);
        return r.text();
      })
      .then((txt) => {
        _chunkTextCache[relUrl] = txt;
        return txt;
      })
      .catch((err) => {
        delete _chunkPromises[relUrl];
        throw err;
      });
  }
  return _chunkPromises[relUrl];
}

export function prefetchChunk(relUrl: string): void {
  if (!relUrl || _chunkTextCache[relUrl] !== undefined || _chunkPromises[relUrl]) return;
  fetchChunk(relUrl).catch(() => {});
}
