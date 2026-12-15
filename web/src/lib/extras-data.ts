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
}

export interface WorldMapDataset {
  schema: number;
  regions: {
    unova: { name: string; width: number; height: number; nodes: WorldMapNode[]; edges: [string, string][] };
    johto: { name: string; width: number; height: number; nodes: WorldMapNode[]; edges: [string, string][] };
  };
}

export interface ReferenceNotesDataset {
  schema: number;
  keyItems: Array<{ name: string; category: string; req: string; where: string }>;
  mechanicsNotes: Array<{ title: string; detail: string }>;
}

let _tutors: TutorsDataset | null = null;
let _tutorsPromise: Promise<TutorsDataset> | null = null;

let _facilities: FacilitiesDataset | null = null;
let _facilitiesPromise: Promise<FacilitiesDataset> | null = null;

let _wildHeld: WildHeldDataset | null = null;
let _wildHeldPromise: Promise<WildHeldDataset> | null = null;

let _worldMap: WorldMapDataset | null = null;
let _worldMapPromise: Promise<WorldMapDataset> | null = null;

let _refNotes: ReferenceNotesDataset | null = null;
let _refNotesPromise: Promise<ReferenceNotesDataset> | null = null;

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

export function getWorldMapSync(): WorldMapDataset | null {
  return _worldMap;
}

export function ensureReferenceNotesLoaded(): Promise<ReferenceNotesDataset> {
  if (_refNotes) return Promise.resolve(_refNotes);
  if (!_refNotesPromise) {
    _refNotesPromise = fetchExtra<ReferenceNotesDataset>('reference_notes.json').then((d) => {
      _refNotes = d;
      return d;
    });
  }
  return _refNotesPromise;
}
