import { BASE } from './assets';

export interface TutorMoveEntry {
  id: number;
  name: string;
  type: number;
  cat: number;
  bp: number;
  acc: number;
  pp: number;
  color: 'red' | 'blue' | 'yellow' | 'green' | 'special';
  location: string;
  cost: number;
  note?: string;
  compat: number[];
}

export interface TutorsDataset {
  schema: number;
  count: number;
  tutors: TutorMoveEntry[];
  byMon: Record<string, number[]>;
  shardSources: Array<{ shard: string; method: string; detail: string }>;
}

export interface FacilityMon {
  i: number;
  sp: number;
  fm: number;
  lv: number;
  it: string;
  nat: string;
  iv?: number;
  ev: number[];
  mvs: number[];
}

export interface FacilityTrainer {
  id: string;
  name: string;
  sub: string;
  mons: FacilityMon[];
}

export interface FacilityVenue {
  id: string;
  name: string;
  location: string;
  schedule: string;
  trainers: FacilityTrainer[];
}

export interface FacilitiesDataset {
  schema: number;
  venues: FacilityVenue[];
  totalTrainers: number;
}

export interface WildHeldDataset {
  schema: number;
  byPidx: Record<string, Array<[number, string, string, number]>>; // [itemId, name, normKey, pct]
  evoItems: Record<string, [string, string]>; // normKey -> [displayName, sourceHint]
}

export interface WorldMapNode {
  id: string;
  name: string;
  region: 'unova' | 'johto';
  x: number;
  y: number;
  type: 'city' | 'route' | 'dungeon' | 'landmark';
  anchor: string;
  encIds: number[];
  wildIds: number[];
  trIds: string[];
  itemKeys: string[];
  tms: string[];
  mapKeys: string[];
  /** In-game marker under this node: city | small | square | route ('' = none baked in) */
  mark?: string;
}

export interface WorldMapRegion {
  name: string;
  width: number;
  height: number;
  bg?: string;
  /** Route lines + location markers exactly as drawn on the in-game Town Map */
  overlay?: string;
  /** RLE pixel-ownership grid for the overlay (see tools/guide/build_town_map_hit.py) */
  hit?: string;
  nodes: WorldMapNode[];
  edges: [string, string][];
}

export interface WorldMapDataset {
  schema: number;
  regions: {
    unova: WorldMapRegion;
    johto: WorldMapRegion;
  };
}

let _tutors: TutorsDataset | null = null;
let _tutorsPromise: Promise<TutorsDataset> | null = null;

let _facilities: FacilitiesDataset | null = null;
let _facilitiesPromise: Promise<FacilitiesDataset> | null = null;

let _wildHeld: WildHeldDataset | null = null;
let _wildHeldPromise: Promise<WildHeldDataset> | null = null;

let _worldMap: WorldMapDataset | null = null;
let _worldMapPromise: Promise<WorldMapDataset> | null = null;

async function fetchExtra<T>(file: string): Promise<T> {
  const res = await fetch(`${BASE}extras/${file}`);
  if (!res.ok) throw new Error(`HTTP ${res.status} loading extras/${file}`);
  return res.json();
}

export function ensureTutorsLoaded(): Promise<TutorsDataset> {
  if (_tutors) return Promise.resolve(_tutors);
  if (!_tutorsPromise) {
    _tutorsPromise = fetchExtra<TutorsDataset>('tutors.json').then((d) => {
      _tutors = d;
      return d;
    });
  }
  return _tutorsPromise;
}

export function getTutorsSync(): TutorsDataset | null {
  return _tutors;
}

export function ensureFacilitiesLoaded(): Promise<FacilitiesDataset> {
  if (_facilities) return Promise.resolve(_facilities);
  if (!_facilitiesPromise) {
    _facilitiesPromise = fetchExtra<FacilitiesDataset>('facilities.json').then((d) => {
      _facilities = d;
      return d;
    });
  }
  return _facilitiesPromise;
}

export function getFacilitiesSync(): FacilitiesDataset | null {
  return _facilities;
}

export function ensureWildHeldLoaded(): Promise<WildHeldDataset> {
  if (_wildHeld) return Promise.resolve(_wildHeld);
  if (!_wildHeldPromise) {
    _wildHeldPromise = fetchExtra<WildHeldDataset>('wild_held.json').then((d) => {
      _wildHeld = d;
      return d;
    });
  }
  return _wildHeldPromise;
}

export function getWildHeldSync(): WildHeldDataset | null {
  return _wildHeld;
}

export function ensureWorldMapLoaded(): Promise<WorldMapDataset> {
  if (_worldMap) return Promise.resolve(_worldMap);
  if (!_worldMapPromise) {
    _worldMapPromise = fetchExtra<WorldMapDataset>('world_map.json').then((d) => {
      _worldMap = d;
      return d;
    });
  }
  return _worldMapPromise;
}

