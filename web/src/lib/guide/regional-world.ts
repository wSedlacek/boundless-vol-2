import type { AtlasFrame } from '$lib/components/guide/atlas-frame';
import type { TrainerMon } from '$lib/types';
import {
  act1TrainerId,
  decodeTraining,
  getUnwrittenMoveMeta,
  getUnwrittenSpeciesMeta,
  trainerStats,
} from '$lib/unwritten-walkthrough';
import type {
  UnwrittenBossMon,
  UnwrittenHiddenItem,
  UnwrittenMapPin,
  UnwrittenPickupItem,
  UnwrittenWorldTrainer,
} from '$lib/unwritten-walkthrough';
import { registerBattleEncounter } from './battle-records';
import type { BattleRecord } from './battle-records';

export interface RegionalAreaWorld {
  readonly layers: ReadonlyArray<string>;
  readonly layerLabels?: Readonly<Record<string, string>>;
  readonly items: ReadonlyArray<UnwrittenPickupItem>;
  readonly hidden: ReadonlyArray<UnwrittenHiddenItem>;
  readonly trainers: ReadonlyArray<UnwrittenWorldTrainer>;
  readonly pins: ReadonlyArray<UnwrittenMapPin>;
  readonly notes?: ReadonlyArray<string>;
}

export interface RegionalWorldDataset {
  readonly frames: Readonly<Record<string, AtlasFrame & { readonly asset: string }>>;
  readonly areas: Readonly<Record<string, RegionalAreaWorld>>;
}

export type RegionalWorldKey = 'Kanto' | 'Sinnoh';

type JohtoExtrasMap = Readonly<Record<string, ReadonlyArray<UnwrittenWorldTrainer>>>;

interface RawPin {
  readonly k: string;
  readonly map?: string;
  readonly targetMap?: string;
  readonly iz?: number;
  readonly c: string;
  readonly x: number;
  readonly y: number;
  readonly ax: number;
  readonly ay: number;
  readonly l: string;
  readonly itemKey?: string;
  readonly tid?: number;
  readonly th?: string;
}

interface RawAreaWorld {
  readonly layers: ReadonlyArray<string>;
  readonly layerLabels?: Readonly<Record<string, string | undefined>>;
  readonly items: ReadonlyArray<UnwrittenPickupItem>;
  readonly hidden: ReadonlyArray<UnwrittenHiddenItem>;
  readonly trainers: ReadonlyArray<UnwrittenWorldTrainer>;
  readonly pins: ReadonlyArray<RawPin>;
  readonly notes?: ReadonlyArray<string>;
}

interface RawWorldJson {
  readonly frames: Readonly<Record<string, AtlasFrame & { readonly asset: string }>>;
  readonly areas: Readonly<Record<string, RawAreaWorld>>;
}

function toPinKind(kind: string): UnwrittenMapPin['k'] {
  switch (kind) {
    case 'item':
    case 'hidden':
    case 'trainer':
    case 'warp':
    case 'interior':
    case 'gift':
    case 'trade':
    case 'static':
      return kind;
    default:
      return 'warp';
  }
}

function normalizePin(raw: RawPin): UnwrittenMapPin {
  const pin: {
    k: UnwrittenMapPin['k'];
    map?: string;
    targetMap?: string;
    iz?: number;
    c: string;
    x: number;
    y: number;
    ax: number;
    ay: number;
    l: string;
    itemKey?: string;
    tid?: number;
    th?: string;
  } = {
    k: toPinKind(raw.k),
    c: raw.c,
    x: raw.x,
    y: raw.y,
    ax: raw.ax,
    ay: raw.ay,
    l: raw.l,
  };
  if (raw.map !== undefined) {
    pin.map = raw.map;
  }
  if (raw.targetMap !== undefined) {
    pin.targetMap = raw.targetMap;
  }
  if (raw.iz !== undefined) {
    pin.iz = raw.iz;
  }
  if (raw.itemKey !== undefined) {
    pin.itemKey = raw.itemKey;
  }
  if (raw.tid !== undefined) {
    pin.tid = raw.tid;
  }
  if (raw.th !== undefined) {
    pin.th = raw.th;
  }
  return pin;
}

export function buildUnwrittenTrainerMons(
  tid: number,
  trName: string,
  role: string,
  format: string,
  party: ReadonlyArray<UnwrittenBossMon>,
): ReadonlyArray<TrainerMon | undefined> {
  return party.map((mon) => {
    const meta = getUnwrittenSpeciesMeta(mon.species);
    if (!meta) {
      return undefined;
    }
    return {
      tr: trName,
      md: role,
      f: format,
      tid,
      i: meta.i,
      lv: mon.level,
      ab: mon.ability ?? '',
      it: mon.item === 'None' ? '' : mon.item,
      mvs: mon.moves.map((move) => Number(getUnwrittenMoveMeta(move)?.id)),
      bs: [...meta.st],
      st: trainerStats(meta.st, mon.level, mon.training.normal).map((s) => s.value),
      ...decodeTraining(mon.training.normal),
      tr3: (['easy', 'normal', 'challenge'] as const).map((diff) => {
        const { nat, pi, mi, iv, ev } = decodeTraining(mon.training[diff]);
        return [nat, pi, mi, iv, ev];
      }),
    };
  });
}

function slugifyArea(name: string): string {
  return name
    .toLowerCase()
    .replaceAll(/[^a-z0-9]+/gu, '-')
    .replaceAll(/^-|-$/gu, '');
}

function registerRegionalTrainers(
  trainers: ReadonlyArray<UnwrittenWorldTrainer>,
  loc: string,
  chapterLabel: string,
  areaAnchor?: string,
): void {
  for (const tr of trainers) {
    const tid = act1TrainerId(tr.tid);
    const name = `${tr.className} ${tr.name}`;
    const role = loc.includes('Gym') ? 'Gym Trainer' : 'Regular';
    const format = tr.isDouble ? 'DOUBLE' : 'SINGLE';
    const party = buildUnwrittenTrainerMons(tid, name, role, format, tr.party);
    const record: BattleRecord = {
      trainerClass: tr.className,
      n: name,
      loc,
      r: role,
      f: format,
      ch: chapterLabel,
      trackKey: `v3tr:${tr.tid}`,
      loadouts: tr.party.flatMap((m) => [m.species, m.item, m.ability, ...m.moves]).join(' '),
      k: party.map((_, idx) => `${tid}:${idx}`),
      ...(areaAnchor ? { a: `${areaAnchor}-tr-${tr.tid}`, mapAnchor: areaAnchor } : null),
    };
    registerBattleEncounter(tid, record, party);
  }
}

function normalizeWorld(raw: RawWorldJson, region: RegionalWorldKey): RegionalWorldDataset {
  const areas: Record<string, RegionalAreaWorld> = {};
  const anchorPrefix = region === 'Kanto' ? 'v3-kanto-area-' : 'v3-sinnoh-area-';
  for (const [name, area] of Object.entries(raw.areas)) {
    registerRegionalTrainers(area.trainers, name, region, `${anchorPrefix}${slugifyArea(name)}`);
    const out: {
      layers: ReadonlyArray<string>;
      layerLabels?: Readonly<Record<string, string>>;
      items: ReadonlyArray<UnwrittenPickupItem>;
      hidden: ReadonlyArray<UnwrittenHiddenItem>;
      trainers: ReadonlyArray<UnwrittenWorldTrainer>;
      pins: ReadonlyArray<UnwrittenMapPin>;
      notes?: ReadonlyArray<string>;
    } = {
      layers: area.layers,
      items: area.items,
      hidden: area.hidden,
      trainers: area.trainers,
      pins: area.pins.map(normalizePin),
    };
    if (area.layerLabels) {
      const labels: Record<string, string> = {};
      for (const [k, v] of Object.entries(area.layerLabels)) {
        if (v !== undefined) {
          labels[k] = v;
        }
      }
      if (Object.keys(labels).length > 0) {
        out.layerLabels = labels;
      }
    }
    if (area.notes && area.notes.length > 0) {
      out.notes = area.notes;
    }
    areas[name] = out;
  }
  return { frames: raw.frames, areas };
}

let kantoCache: RegionalWorldDataset | null = null;
let sinnohCache: RegionalWorldDataset | null = null;
let johtoExtrasCache: JohtoExtrasMap | null = null;

let kantoPromise: Promise<RegionalWorldDataset> | null = null;
let sinnohPromise: Promise<RegionalWorldDataset> | null = null;
let johtoExtrasPromise: Promise<JohtoExtrasMap> | null = null;

export function peekRegionalWorld(region: RegionalWorldKey): RegionalWorldDataset | null {
  return region === 'Kanto' ? kantoCache : sinnohCache;
}

export function loadRegionalWorld(region: RegionalWorldKey): Promise<RegionalWorldDataset> {
  if (region === 'Kanto') {
    if (kantoCache) {
      return Promise.resolve(kantoCache);
    }
    if (!kantoPromise) {
      kantoPromise = import('../unwritten-kanto-world.json').then((mod) => {
        kantoCache = normalizeWorld(mod.default, 'Kanto');
        return kantoCache;
      });
    }
    return kantoPromise;
  }
  if (sinnohCache) {
    return Promise.resolve(sinnohCache);
  }
  if (!sinnohPromise) {
    sinnohPromise = Promise.all([
      import('../unwritten-sinnoh-world-a.json'),
      import('../unwritten-sinnoh-world-b.json'),
    ]).then(([modA, modB]) => {
      const a = normalizeWorld(modA.default, 'Sinnoh');
      const b = normalizeWorld(modB.default, 'Sinnoh');
      sinnohCache = {
        frames: { ...a.frames, ...b.frames },
        areas: { ...a.areas, ...b.areas },
      };
      return sinnohCache;
    });
  }
  return sinnohPromise;
}

export function peekJohtoExtras(): JohtoExtrasMap | null {
  return johtoExtrasCache;
}

export function loadJohtoExtras(): Promise<JohtoExtrasMap> {
  if (johtoExtrasCache) {
    return Promise.resolve(johtoExtrasCache);
  }
  if (!johtoExtrasPromise) {
    johtoExtrasPromise = import('../unwritten-johto-extras.json').then((mod) => {
      johtoExtrasCache = mod.default;
      for (const [zoneKey, trainers] of Object.entries(johtoExtrasCache)) {
        registerRegionalTrainers(trainers, 'Johto', 'Johto', `v3-a3-${zoneKey}-extras`);
      }
      return johtoExtrasCache;
    });
  }
  return johtoExtrasPromise;
}
