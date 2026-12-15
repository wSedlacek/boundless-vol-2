import { BASE, META } from './assets';
import { CHUNK_FETCH_TIMEOUT_MS, isLikelyStaleChunkResponse } from './lazy-recovery';
import type { DexEntry, MapMeta, TrainerMon, TrainerRec } from './types';

export class DataFetchError extends Error {
  status?: number;
  isStaleAsset: boolean;
  isTimeout: boolean;

  constructor(message: string, opts?: { status?: number; isStaleAsset?: boolean; isTimeout?: boolean }) {
    super(message);
    this.name = 'DataFetchError';
    this.status = opts?.status;
    this.isStaleAsset = !!opts?.isStaleAsset;
    this.isTimeout = !!opts?.isTimeout;
  }
}

// Mutable registries populated in-place on first fetch so every consumer shares references
export const MAPS_META: Record<string, MapMeta> = {};
export const MOVES: Record<string, any> = {};
export const TM_STD: Record<string, any> = {};
export const TM_EXT: Record<string, any> = {};
export const ITEMS_DB: Record<string, any> = {};
export const ABILITIES_DB: Record<string, any> = {};
export const EVO_EDGES: Record<string, any[]> = {};
export const EVO_PARENTS: Record<number, number[]> = {};
export const DEX_IDX: DexEntry[] = [];
export const DEX: DexEntry[] = [];
export const DEX_BY_I: Record<number, DexEntry> = {};
export const DEX_BY_NAME: Record<string, number> = {};
export const DEX_BY_DEXNUM: Record<number, DexEntry[]> = {};
export const PF_DATA: Record<string, any> = {};

let _dexQuickBlobs: string[] | null = null;
let _dexDeepBlobs: Record<number, string> | null = null;

let _trainersCache: Record<string, TrainerRec> = {};
let _trMonsCache: Record<string, TrainerMon> = {};
let _bossByPidxCache: Record<number, any[]> | null = null;
let _idMap: Record<string, string> | null = null;

export let coreReady = false;
export let dexIdxReady = false;
export let dexReady = false;
export let trMonsReady = false;
let pfReady = false;

let _corePromise: Promise<void> | null = null;
let _dexIdxPromise: Promise<void> | null = null;
let _dexPromise: Promise<void> | null = null;
let _trMonsPromise: Promise<void> | null = null;
let _pfPromise: Promise<void> | null = null;
let _idMapPromise: Promise<Record<string, string>> | null = null;

const _onDexIdxReadyListeners: Array<() => void> = [];
export function onDexIdxReady(fn: () => void): void {
  if (dexIdxReady) fn();
  else _onDexIdxReadyListeners.push(fn);
}

const _onDexReadyListeners: Array<() => void> = [];
export function onDexReady(fn: () => void): void {
  if (dexReady) fn();
  else _onDexReadyListeners.push(fn);
}

async function fetchJson<T>(relUrl: string, timeoutMs: number = CHUNK_FETCH_TIMEOUT_MS): Promise<T> {
  const hasAbort = typeof AbortController !== 'undefined';
  const ctrl = hasAbort ? new AbortController() : null;
  let timedOut = false;
  const timer =
    ctrl && timeoutMs > 0
      ? setTimeout(() => {
          timedOut = true;
          try {
            ctrl.abort();
          } catch {}
        }, timeoutMs)
      : null;
  try {
    const res = await fetch(BASE + relUrl, ctrl ? { signal: ctrl.signal } : undefined);
    const contentType = res.headers && typeof res.headers.get === 'function' ? res.headers.get('content-type') : null;
    if (!res.ok) {
      throw new DataFetchError(`HTTP ${res.status} loading ${relUrl}`, {
        status: res.status,
        isStaleAsset: isLikelyStaleChunkResponse(res.status, contentType),
      });
    }
    if (isLikelyStaleChunkResponse(res.status, contentType)) {
      throw new DataFetchError(`Unexpected HTML response loading ${relUrl}`, {
        status: res.status,
        isStaleAsset: true,
      });
    }
    return (await res.json()) as T;
  } catch (err) {
    if (timedOut) {
      throw new DataFetchError(`Timeout loading ${relUrl}`, { isTimeout: true });
    }
    throw err;
  } finally {
    if (timer !== null) clearTimeout(timer);
  }
}

export function ensureCoreLoaded(): Promise<void> {
  if (coreReady) return Promise.resolve();
  if (!_corePromise) {
    _corePromise = fetchJson<any>(META.data.core)
      .then((d) => {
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
      })
      .catch((err) => {
        _corePromise = null;
        throw err;
      });
  }
  return _corePromise;
}

export function ensureDexIndexLoaded(): Promise<void> {
  if (dexIdxReady) return Promise.resolve();
  if (!META.data.dexIdx) return ensureDexLoaded();
  if (!_dexIdxPromise) {
    _dexIdxPromise = fetchJson<DexEntry[]>(META.data.dexIdx)
      .then((arr) => {
        if (DEX_IDX.length === 0 && Array.isArray(arr)) {
          DEX_IDX.push(...arr);
          _dexQuickBlobs = null;
        }
        dexIdxReady = true;
        for (const fn of _onDexIdxReadyListeners.splice(0)) fn();
      })
      .catch((err) => {
        _dexIdxPromise = null;
        throw err;
      });
  }
  return _dexIdxPromise;
}

export function getDexQuickBlobs(): string[] {
  if (!_dexQuickBlobs && DEX_IDX.length > 0) {
    const out = new Array<string>(DEX_IDX.length);
    for (let k = 0; k < DEX_IDX.length; k++) {
      const p = DEX_IDX[k];
      out[k] = (
        (p.n || '') + '\0' +
        (p.ct || '') + '\0' +
        (p.ab ? p.ab.join('\0') : '') + '\0' +
        (p.ms || '') + '\0' +
        (p.ds || '')
      ).toLowerCase();
    }
    _dexQuickBlobs = out;
  }
  return _dexQuickBlobs || [];
}

export function getDexDeepBlobs(): Record<number, string> | null {
  if (!dexReady || !coreReady) return null;
  if (!_dexDeepBlobs) {
    const map: Record<number, string> = Object.create(null);
    for (let k = 0; k < DEX.length; k++) {
      const p = DEX[k];
      const parts: string[] = [];
      if (p.lc) {
        for (let j = 0; j < p.lc.length; j++) {
          const s = p.lc[j];
          const cut = s.indexOf('||#');
          parts.push(cut >= 0 ? s.slice(0, cut) : s);
        }
      }
      if (p.ls) {
        for (let j = 0; j < p.ls.length; j++) {
          const mv = MOVES[p.ls[j][1]];
          if (mv) parts.push(mv[0]);
        }
      }
      if (p.eg) {
        for (let j = 0; j < p.eg.length; j++) {
          const mv = MOVES[p.eg[j]];
          if (mv) parts.push(mv[0]);
        }
      }
      if (p.tm) {
        for (let j = 0; j < p.tm.length; j++) {
          const t = TM_STD[p.tm[j]];
          if (t) parts.push(t[0] + ' ' + t[1]);
        }
      }
      if (p.xt) {
        for (let j = 0; j < p.xt.length; j++) {
          const t = TM_EXT[p.xt[j]];
          if (t) parts.push(t[0] + ' ' + t[1]);
        }
      }
      map[p.i] = parts.join('\0').toLowerCase();
    }
    _dexDeepBlobs = map;
  }
  return _dexDeepBlobs;
}

export function ensureDexLoaded(): Promise<void> {
  if (dexReady) return Promise.resolve();
  if (!_dexPromise) {
    _dexPromise = fetchJson<DexEntry[]>(META.data.dex)
      .then((arr) => {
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
        if (DEX_IDX.length === 0 && DEX.length > 0) {
          for (const p of DEX) {
            DEX_IDX.push({
              ...p,
              hw: p.lc && p.lc.length > 0 ? 1 : 0,
              ml: p.ls ? p.ls.length : 0,
            });
          }
          _dexQuickBlobs = null;
        }
        if (!dexIdxReady) {
          dexIdxReady = true;
          for (const fn of _onDexIdxReadyListeners.splice(0)) fn();
        }
        _dexDeepBlobs = null;
        dexReady = true;
        for (const fn of _onDexReadyListeners.splice(0)) fn();
      })
      .catch((err) => {
        _dexPromise = null;
        throw err;
      });
  }
  return _dexPromise;
}

export function ensureTrMonsLoaded(): Promise<void> {
  if (trMonsReady) return Promise.resolve();
  if (!_trMonsPromise) {
    _trMonsPromise = fetchJson<Record<string, TrainerMon>>(META.data.trMons)
      .then((obj) => {
        _trMonsCache = obj || {};
        _bossByPidxCache = null;
        trMonsReady = true;
      })
      .catch((err) => {
        _trMonsPromise = null;
        throw err;
      });
  }
  return _trMonsPromise;
}

export function ensurePfDataLoaded(): Promise<void> {
  if (pfReady) return Promise.resolve();
  if (!_pfPromise) {
    _pfPromise = fetchJson<Record<string, any>>(META.data.pf)
      .then((d) => {
        Object.assign(PF_DATA, d || {});
        pfReady = true;
      })
      .catch((err) => {
        _pfPromise = null;
        throw err;
      });
  }
  return _pfPromise;
}

export function ensureIdMapLoaded(): Promise<Record<string, string>> {
  if (_idMap) return Promise.resolve(_idMap);
  if (!_idMapPromise) {
    _idMapPromise = fetchJson<Record<string, string>>(META.data.idMap)
      .then((m) => {
        _idMap = m || {};
        return _idMap;
      })
      .catch((err) => {
        _idMapPromise = null;
        throw err;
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

export function getCachedBlockPackSync(relUrl: string): string[] | null {
  const hit = _packCache.get(relUrl);
  if (hit !== undefined) {
    _packCache.delete(relUrl);
    _packCache.set(relUrl, hit);
    return hit;
  }
  return null;
}

export function fetchSectionChunk(relUrl: string): Promise<SectionChunkPayload> {
  if (_chunkJsonCache[relUrl] !== undefined) {
    return Promise.resolve(_chunkJsonCache[relUrl]);
  }
  if (!_chunkJsonPromises[relUrl]) {
    _chunkJsonPromises[relUrl] = fetchJson<SectionChunkPayload>(relUrl)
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
  const hit = getCachedBlockPackSync(relUrl);
  if (hit !== null) {
    return Promise.resolve(hit);
  }
  if (!_packPromises[relUrl]) {
    _packPromises[relUrl] = fetchJson<string[]>(relUrl)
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
