import { asLoader, guideClient, guideKey, cachedRead } from './guide-query';
import { json } from './requests';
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
  compat: Array<number>;
}

export interface TutorsDataset {
  schema: number;
  count: number;
  tutors: Array<TutorMoveEntry>;
  byMon: Record<string, Array<number>>;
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
  ev: Array<number>;
  mvs: Array<number>;
}

export interface FacilityTrainer {
  id: string;
  name: string;
  sub: string;
  mons: Array<FacilityMon>;
}

export interface FacilityVenue {
  id: string;
  name: string;
  location: string;
  schedule: string;
  trainers: Array<FacilityTrainer>;
}

export interface FacilitiesDataset {
  towerPool?: Array<[id: number, white: number, areas: number, name: string, team: Array<number>]>;
  schema: number;
  venues: Array<FacilityVenue>;
  totalTrainers: number;
}

export interface WildHeldDataset {
  schema: number;
  byPidx: Record<string, Array<[number, string, string, number]>>; // [itemId, name, normKey, pct]
  evoItems: Record<string, [string, string]>; // NormKey -> [displayName, sourceHint]
}

export interface WorldMapNode {
  id: string;
  name: string;
  region: 'unova' | 'johto';
  x: number;
  y: number;
  type: 'city' | 'route' | 'dungeon' | 'landmark';
  anchor: string;
  encIds: Array<number>;
  wildIds: Array<number>;
  trIds: Array<string>;
  itemKeys: Array<string>;
  tms: Array<string>;
  mapKeys: Array<string>;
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
  nodes: Array<WorldMapNode>;
  edges: Array<[string, string]>;
}

export interface WorldMapDataset {
  schema: number;
  regions: {
    unova: WorldMapRegion;
    johto: WorldMapRegion;
  };
}

/** [minX, minZ, spanX, spanZ, tilt] in renderer world units for one atlas image. */
export type MapBoundsTuple = readonly [minX: number, minZ: number, spanX: number, spanZ: number, tilt: number];

export interface MapBoundsDataset {
  schema: number;
  maps: Record<string, MapBoundsTuple>;
  byZone: Record<string, Array<string>>;
}

function dataset<A>(file: string) {
  const url = `${BASE}extras/${file}`;
  const program = cachedRead('extras', url, json<A>(url));

  return {
    program,
    ensure: asLoader(program),
    current: () => guideClient.getQueryData<A>(guideKey('extras', url)) ?? null,
  };
}

export const {
  program: loadTutors,
  ensure: ensureTutorsLoaded,
  current: getTutorsSync,
} = dataset<TutorsDataset>('tutors.json');

export const {
  program: loadFacilities,
  ensure: ensureFacilitiesLoaded,
  current: getFacilitiesSync,
} = dataset<FacilitiesDataset>('facilities.json');

export const {
  program: loadWildHeld,
  ensure: ensureWildHeldLoaded,
  current: getWildHeldSync,
} = dataset<WildHeldDataset>('wild_held.json');
export const {
  program: loadWorldMap,
  ensure: ensureWorldMapLoaded,
  current: getWorldMapSync,
} = dataset<WorldMapDataset>('world_map.json');

export const {
  program: loadMapBounds,
  ensure: ensureMapBoundsLoaded,
  current: getMapBoundsSync,
} = dataset<MapBoundsDataset>('map_bounds.json');
