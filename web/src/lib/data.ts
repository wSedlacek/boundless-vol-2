import { rosterKeys } from './trainer-dossier';
import type { PersonalIndex } from './species-ids';
import johtoPickups from './profile/johto-pickups.json';
import trilogyParties from './unwritten-parties.json?url';
import { asLoader, boundedResources, guideClient, guideKey, installDataset, resource } from './guide-query';
import { Data, Effect, Schema } from 'effect';
import { request } from './requests';
import { BASE, META } from './assets';
import { CHUNK_FETCH_TIMEOUT_MS, isLikelyStaleChunkResponse } from './lazy-recovery';
import { normalizeKey } from './text-utils';
import { patchGymMapsMeta } from './guide/gym-overlays';
import type {
  AbilityRow,
  DexEntry,
  EvoEdge,
  ItemRow,
  MapMeta,
  MoveRow,
  PfData,
  TmRow,
  TrainerMon,
  TrainerRec,
} from './types';

export class DataFetchError extends Data.TaggedError('DataFetchError')<{
  readonly message: string;
  readonly status?: number;
  readonly isStaleAsset: boolean;
  readonly isTimeout: boolean;
  readonly cause?: unknown;
}> {}

// Mutable registries populated in-place on first fetch so every consumer shares references
export const MAPS_META: Record<string, MapMeta> = {};
export const MOVES: Record<string, MoveRow> = {};
export const TM_STD: Record<string, TmRow> = {};
export const TM_EXT: Record<string, TmRow> = {};
export const ITEMS_DB: Record<string, ItemRow> = {};
export const ABILITIES_DB: Record<string, AbilityRow> = {};
export const EVO_EDGES: Record<string, Array<EvoEdge>> = {};
export const EVO_PARENTS: Record<number, Array<number>> = {};
export const DEX_IDX: Array<DexEntry> = [];
export const DEX: Array<DexEntry> = [];
export const DEX_BY_PERSONAL_INDEX: Record<number, DexEntry> = {};
export const DEX_BY_NAME: Record<string, PersonalIndex> = {};
export const DEX_BY_NATIONAL_DEX: Record<number, Array<DexEntry>> = {};
export const PF_DATA: PfData = {};

let _dexQuickBlobs: Array<string> | null = null;
let _dexDeepBlobs: Record<number, string> | null = null;

let _trainersCache: Record<string, TrainerRec> = {};
let _trMonsCache: Record<string, TrainerMon> = {};
let _bossByPidxCache: Record<number, Array<any>> | null = null;

export let coreReady = false;
export let dexIdxReady = false;
export let dexReady = false;
export let trMonsReady = false;
let pfReady = false;

const _onDexIdxReadyListeners: Array<() => void> = [];

function _invokeListener(fn: () => void): void {
  try {
    fn();
  } catch (error) {
    queueMicrotask(() => {
      throw error;
    });
  }
}

function _flushListeners(list: Array<() => void>): void {
  for (const fn of list.splice(0)) {
    _invokeListener(fn);
  }
}

export function onDexIdxReady(fn: () => void): void {
  if (dexIdxReady) {
    _invokeListener(fn);
  } else {
    _onDexIdxReadyListeners.push(fn);
  }
}

const _onDexReadyListeners: Array<() => void> = [];

export function onDexReady(fn: () => void): void {
  if (dexReady) {
    _invokeListener(fn);
  } else {
    _onDexReadyListeners.push(fn);
  }
}

export function fetchGuideJson<T>(relUrl: string): Effect.Effect<T, DataFetchError> {
  const operation = request(
    relUrl === trilogyParties ? relUrl : BASE + relUrl,
    async (res) => {
      const isStaleAsset = isLikelyStaleChunkResponse(res.status, res.headers?.get?.('content-type'));
      if (!res.ok || isStaleAsset) {
        throw new DataFetchError({
          message: `${res.ok ? 'Unexpected HTML response' : 'HTTP ' + res.status} loading ${relUrl}`,
          status: res.status,
          isStaleAsset,
          isTimeout: false,
        });
      }

      return (await res.json()) as T;
    },
    { timeoutMs: CHUNK_FETCH_TIMEOUT_MS },
  );

  return Effect.catchTags(operation, {
    RequestTimeout: (error) =>
      Effect.fail(
        new DataFetchError({
          message: `Timeout loading ${relUrl}`,
          isTimeout: true,
          isStaleAsset: false,
          cause: error,
        }),
      ),
    RequestFailure: (error) =>
      Effect.fail(
        error.cause instanceof DataFetchError
          ? error.cause
          : new DataFetchError({
              message: `Error loading ${relUrl}: ${error.message}`,
              isTimeout: false,
              isStaleAsset: false,
              cause: error.cause,
            }),
      ),
  });
}

export const loadCore = Effect.suspend(() => {
  if (coreReady) {
    return Effect.void;
  }

  const path = META.data.core;

  return installDataset(path, fetchGuideJson<any>(path), (d) => {
    Object.assign(MAPS_META, d.MAPS_META || {});
    Object.assign(MOVES, d.MOVES || {});
    Object.assign(TM_STD, d.TM_STD || {});
    Object.assign(TM_EXT, d.TM_EXT || {});
    Object.assign(ITEMS_DB, d.ITEMS_DB || {});
    Object.assign(ABILITIES_DB, d.ABILITIES_DB || {});
    Object.assign(EVO_EDGES, d.EVO_EDGES || {});
    _trainersCache = d.trainers || {};
    patchGymMapsMeta(MAPS_META, _trainersCache);

    for (const [fromI, list] of Object.entries(EVO_EDGES)) {
      const fi = Number(fromI);

      for (const e of list) {
        const ti = e[0];

        if (!EVO_PARENTS[ti]) {
          EVO_PARENTS[ti] = [];
        }

        if (!EVO_PARENTS[ti].includes(fi)) {
          EVO_PARENTS[ti].push(fi);
        }
      }
    }

    coreReady = true;
  });
});
export const ensureCoreLoaded = asLoader(loadCore);

export const loadDexIndex = Effect.suspend(() => {
  if (dexIdxReady) {
    return Effect.void;
  }

  if (!META.data.dexIdx) {
    return loadDex;
  }

  const path = META.data.dexIdx;

  return installDataset(path, fetchGuideJson<Array<DexEntry>>(path), (arr) => {
    if (DEX_IDX.length === 0 && Array.isArray(arr)) {
      DEX_IDX.push(...arr);
      _dexQuickBlobs = null;
    }

    dexIdxReady = true;

    _flushListeners(_onDexIdxReadyListeners);
  });
});
export const ensureDexIndexLoaded = asLoader(loadDexIndex);

export function getDexQuickBlobs(): Array<string> {
  if (!_dexQuickBlobs && DEX_IDX.length > 0) {
    const out = new Array<string>(DEX_IDX.length);

    for (const [k, p] of DEX_IDX.entries()) {
      out[k] = `${p.n || ''}\0${p['ct'] || ''}\0${p.ab ? p.ab.join('\0') : ''}\0${p['ms'] || ''}\0${
        p['ds'] || ''
      }`.toLowerCase();
    }

    _dexQuickBlobs = out;
  }

  return _dexQuickBlobs || [];
}

export function getDexDeepBlobs(): Record<number, string> | null {
  if (!dexReady || !coreReady) {
    return null;
  }

  if (!_dexDeepBlobs) {
    const map: Record<number, string> = Object.create(null);

    for (const p of DEX) {
      const parts: Array<string> = [];

      if (p.lc) {
        for (const entry of p.lc) {
          const s = entry;
          const cut = s.indexOf('||#');
          parts.push(cut !== -1 ? s.slice(0, cut) : s);
        }
      }

      if (p.ls) {
        for (const entry of p.ls) {
          if (entry[1] === undefined) {
            continue;
          }
          const mv = MOVES[entry[1]];

          if (mv) {
            parts.push(mv[0]);
          }
        }
      }

      if (p.eg) {
        for (const entry of p.eg) {
          const mv = MOVES[entry];

          if (mv) {
            parts.push(mv[0]);
          }
        }
      }

      if (p.tm) {
        for (const entry of p.tm) {
          const t = TM_STD[entry];

          if (t) {
            parts.push(t[0] + ' ' + t[1]);
          }
        }
      }

      if (p.xt) {
        for (const extKey of p.xt) {
          const t = TM_EXT[extKey];

          if (t) {
            parts.push(t[0] + ' ' + t[1]);
          }
        }
      }

      map[p.i] = parts.join('\0').toLowerCase();
    }

    _dexDeepBlobs = map;
  }

  return _dexDeepBlobs;
}

export const loadDex = Effect.suspend(() => {
  if (dexReady) {
    return Effect.void;
  }

  const path = META.data.dex;

  return installDataset(path, fetchGuideJson<Array<DexEntry>>(path), (arr) => {
    if (DEX.length === 0 && Array.isArray(arr)) {
      DEX.push(...arr);

      for (const p of DEX) {
        DEX_BY_PERSONAL_INDEX[p.i] = p;
        const nk = normalizeKey(p.n);

        if (!(nk in DEX_BY_NAME)) {
          DEX_BY_NAME[nk] = p.i;
        }

        (DEX_BY_NATIONAL_DEX[p.d] ??= []).push(p);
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

      _flushListeners(_onDexIdxReadyListeners);
    }

    _dexDeepBlobs = null;
    dexReady = true;

    _flushListeners(_onDexReadyListeners);
  });
});
export const ensureDexLoaded = asLoader(loadDex);

function teamPath() {
  return typeof document !== 'undefined' && document.documentElement.dataset['edition'] === 'unwritten'
    ? trilogyParties
    : META.data.trMons;
}

const parties = new Map<string, Record<string, TrainerMon>>();
let trilogyTrainers: Record<string, TrainerRec> | undefined;
function selectParties() {
  const active = parties.get(teamPath());
  _trMonsCache = active ?? {};
  trMonsReady = !!active;
  _bossByPidxCache = null;
}
if (typeof window !== 'undefined') {
  window.addEventListener('bb2:edition-change', selectParties);
}

export const loadTrMons = Effect.suspend(() => {
  if (trMonsReady) {
    return Effect.void;
  }

  const path = teamPath();

  return installDataset(path, fetchGuideJson<Record<string, TrainerMon>>(path), (obj) => {
    parties.set(path, obj);
    selectParties();
  });
});
export const ensureTrMonsLoaded = asLoader(loadTrMons);

export const loadPfData = Effect.suspend(() => {
  if (pfReady) {
    return Effect.void;
  }

  const path = META.data.pf;

  return installDataset(path, fetchGuideJson<PfData>(path), (d) => {
    // Earlier offline packs tied Kiyo's battle flag to the later gift in script 1731.
    const flags = d?.sync?.flagToTrk;
    if (flags?.['13581']?.some(([key]) => key.startsWith('gift:236_0_'))) {
      flags['13581'] = flags['13581'].filter(([key]) => !key.startsWith('gift:236_0_'));
    }
    if (flags?.['14388']) {
      flags['14388'] = flags['14388'].map((pair) => (pair[0] === 'tm:18' ? ['tm:171', 'TM171'] : pair));
    }
    if (flags) {
      for (const [flag, pickup] of Object.entries(johtoPickups)) {
        const [zone, item] = pickup;
        const label = d.itemsById?.[String(item)]?.[0];
        if (!label) {
          continue;
        }
        const pairs = (flags[flag] ??= []);
        const key = 'mp:pickup:' + flag;
        const zoneItems = d.sync?.zoneItemToTrk;
        if (zoneItems) {
          const locations = (zoneItems[zone + ':' + item] ??= []);
          if (!locations.some(([k]) => k === key)) {
            locations.push([key, label]);
          }
        }
        if (!pairs.some(([k]) => k === key)) {
          pairs.push([key, label + ' (' + (d.zones?.[String(zone)]?.[0] ?? zone) + ')']);
        }
      }
    }
    Object.assign(PF_DATA, d || {});
    pfReady = true;
  });
});
export const ensurePfDataLoaded = asLoader(loadPfData);

export async function ensureIdMapLoaded(): Promise<Record<string, string>> {
  const path = META.data.idMap;

  return guideClient.fetchQuery(resource('id-map', path, fetchGuideJson<Record<string, string>>(path)));
}

export function getIdMapSync(): Record<string, string> | null {
  return guideClient.getQueryData<Record<string, string>>(guideKey('id-map', META.data.idMap)) ?? null;
}

export function getTrainers(): Record<string, TrainerRec> {
  if (teamPath() !== trilogyParties || !coreReady || !trMonsReady || !dexIdxReady) {
    return _trainersCache;
  }
  if (!trilogyTrainers) {
    const names = new Map(DEX_IDX.map((p) => [p.i, p.n]));
    trilogyTrainers = {};
    const roster = { ..._trainersCache };
    for (const mon of Object.values(_trMonsCache)) {
      if (!mon.regionalLocation) {
        continue;
      }
      const keys = rosterKeys(mon.tid, (key) => _trMonsCache[key]);
      roster[mon.tid] = { n: mon.tr, r: 'Elite Route', f: mon.f, loc: mon.regionalLocation, k: keys };
    }
    for (const [id, trainer] of Object.entries(roster)) {
      const presentKeys = rosterKeys(id, (key) => _trMonsCache[key]);
      const keys = presentKeys.length > 0 ? presentKeys : trainer.k;
      const terms = keys.flatMap((key) => {
        const m = _trMonsCache[key];
        return m ? [names.get(m.i), m.ab, m.it, ...m.mvs.map((mid) => MOVES[mid]?.[0])] : [];
      });
      const { tough, lesson } = _trMonsCache[keys[0] ?? ''] ?? {};
      const { tough: baseAdvice, ...identity } = trainer;
      trilogyTrainers[id] = {
        ...identity,
        k: keys,
        loadouts: terms.filter(Boolean).join(' '),
        ...(baseAdvice && tough ? { tough: { ...baseAdvice, ...tough } } : null),
        ...(lesson ? { lesson } : null),
      };
    }
  }
  return trilogyTrainers;
}

export function getTrainerMons(): Record<string, TrainerMon> {
  return _trMonsCache;
}

export function getBossesByPersonalIndex(): Record<number, Array<any>> {
  if (!_bossByPidxCache && coreReady && trMonsReady) {
    _bossByPidxCache = {};
    const trs = getTrainers();

    for (const [tmk, tm] of Object.entries(getTrainerMons())) {
      const team = (_bossByPidxCache[tm.i] ??= []);

      const trRec = trs[String(tm.tid)] || null;
      const trNm = (trRec && trRec.n) || tm.tr;
      const trLoc = (trRec && (trRec.loc || trRec.ch)) || tm.md || '';
      const trSpr = trRec?.s ?? -1;
      const prio = trRec?.p ?? 0;
      team.push([tmk, tm.tid, trNm, tm.lv, trLoc, trSpr, prio]);
    }

    for (const list of Object.values(_bossByPidxCache)) {
      list.sort((a, b) => b[6] - a[6] || a[3] - b[3]);

      if (list.length > 24) {
        list.length = 24;
      }
    }
  }

  return _bossByPidxCache || {};
}

const packMeta = Schema.Struct({
  start: Schema.Number.check(Schema.isInt(), Schema.isGreaterThanOrEqualTo(0)),
  count: Schema.Number.check(Schema.isInt(), Schema.isGreaterThan(0)),
  url: Schema.NonEmptyString,
});
const blockList = Schema.mutable(Schema.Array(Schema.String));
const sectionPayload = Schema.Struct({
  shell: Schema.String,
  blocks: blockList,
  packs: Schema.optionalKey(Schema.mutable(Schema.Array(packMeta))),
});
type SectionChunkPayload = typeof sectionPayload.Type;

let _onPackEvict: ((url: string) => void) | null = null;
let _cachedMaxPacks: number | null = null;
let _mobilePackMqInit = false;

function _computeMaxCachedPacks(isMobileViewport: boolean): number {
  if (typeof navigator !== 'undefined') {
    const dm = (navigator as { deviceMemory?: number }).deviceMemory;

    if (typeof dm === 'number' && dm <= 4) {
      return 10;
    }
  }

  if (isMobileViewport) {
    return 10;
  }

  // Desktop can retain the current walkthrough's 61 text packs without
  // retaining the corresponding DOM, decoded images or event handlers.
  return 64;
}

function _getMaxCachedPacks(): number {
  if (_cachedMaxPacks !== null) {
    return _cachedMaxPacks;
  }

  let isMobile = false;

  if (typeof window !== 'undefined' && typeof window.matchMedia === 'function') {
    const mq = window.matchMedia('(max-width: 760px)');
    isMobile = Boolean(mq.matches);

    if (!_mobilePackMqInit) {
      _mobilePackMqInit = true;
      const onChange = (e: MediaQueryListEvent) => {
        _cachedMaxPacks = _computeMaxCachedPacks(e.matches);
      };

      if (typeof mq.addEventListener === 'function') {
        mq.addEventListener('change', onChange);
      } else if (typeof mq.addListener === 'function') {
        mq.addListener(onChange);
      }
    }
  }

  _cachedMaxPacks = _computeMaxCachedPacks(isMobile);

  return _cachedMaxPacks;
}

export function setPackEvictHandler(fn: (url: string) => void): void {
  _onPackEvict = fn;
}

const blockPacks = boundedResources<Array<string>>('pack', _getMaxCachedPacks, (url) => {
  _onPackEvict?.(url);
});

const sectionQuery = (path: string) =>
  resource(
    'section',
    path,
    fetchGuideJson<unknown>(path).pipe(Effect.flatMap(Schema.decodeUnknownEffect(sectionPayload))),
  );

export function getCachedSectionChunkSync(relUrl: string): SectionChunkPayload | null {
  return guideClient.getQueryData<SectionChunkPayload>(guideKey('section', relUrl)) ?? null;
}

export function getCachedBlockPackSync(path: string): Array<string> | null {
  return blockPacks.get(path);
}

export async function fetchSectionChunk(relUrl: string): Promise<SectionChunkPayload> {
  return guideClient.fetchQuery(sectionQuery(relUrl));
}

export function prefetchSectionChunk(relUrl: string): void {
  if (relUrl) {
    void guideClient.prefetchQuery(sectionQuery(relUrl));
  }
}

export async function fetchBlockPack(relUrl: string): Promise<Array<string>> {
  return blockPacks.load(
    relUrl,
    fetchGuideJson<unknown>(relUrl).pipe(Effect.flatMap(Schema.decodeUnknownEffect(blockList))),
  );
}

export function prefetchBlockPack(relUrl: string): void {
  if (relUrl && !blockPacks.get(relUrl)) {
    fetchBlockPack(relUrl).catch(() => {});
  }
}
