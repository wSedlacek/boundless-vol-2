export type ViewId = 'guide' | 'ref' | 'dex' | 'profile' | 'patcher' | 'methodology' | 'credits' | 'features' | 'map';

export type Difficulty = 'easy' | 'normal' | 'challenge';

export type Starter = 'none' | 'snivy' | 'tepig' | 'oshawott';

export type ThemeMode = 'system' | 'light' | 'dark';

export interface DexEntry {
  rx?: string;
  wildSplit?: number | null;
  f?: number;
  i: number;
  d: number;
  n: string;
  s: string;
  t: Array<number>;
  ot?: Array<number>;
  bs: Array<number>;
  obs?: Array<number>;
  ab: Array<string>;
  oab?: Array<string>;
  rt?: number;
  ch?: number;
  m?: number;
  nt?: number;
  lg?: number;
  w?: Array<any>;
  gr?: Array<any>;
  sc?: Array<any>;
  trd?: Array<any>;
  lu?: Array<any>;
  lc?: Array<string>;
  ls?: Array<number>[];
  st?: Array<number>;
  tm?: Array<number>;
  tme?: Array<number>;
  eg?: Array<string>;
  grt?: number;
  cr?: number;
  exp?: string;
  ey?: number;
  ht?: string;
  wt?: string;
  desc?: string;
  cat?: string;
  q?: string;
  [key: string]: any;
}

export interface TrainerRec {
  loadouts?: string;
  lesson?: string;
  tough?: {
    access: string;
    rest: string;
    tier: 'miniboss' | 'tough';
    window: string;
    prize: string;
    recovery: boolean;
    label: string;
    title: string;
    tip: string;
    plan: string;
    responses: Array<string>;
  };
  n: string;
  r: string;
  f: string;
  k: Array<string>;
  p?: number;
  s?: number;
  loc?: string;
  ch?: string;
  z?: number;
  a?: string;
  [key: string]: any;
}

export interface TrainerMon {
  tr: string;
  md: string;
  f: string;
  tid: number;
  i: number;
  lv: number;
  dd?: number;
  ab: string;
  it: string;
  mvs: Array<number>;
  st: Array<number>;
  bs: Array<number>;
  nat: string;
  pi: number;
  mi: number;
  iv: Array<number>;
  ev: Array<number>;
  mg?: number;
  preMegaSpe?: number;
  tr3?: Array<any>;
  _slot?: string;
  baseLv?: number;
  lvDelta?: number;
  [key: string]: any;
}

export interface MapPin {
  k: string;
  l?: string;
  s?: string;
  c?: string;
  x: number;
  y: number;
  ax?: number;
  ay?: number;
  ld?: boolean;
  id?: number;
  a?: number;
  f?: string;
  t?: string;
  d?: string;
  ea?: string;
  it?: string;
  its?: Array<any>;
  ok?: string;
  hm?: string;
  hc?: string;
  unlock?: string;
  th?: string;
  tz?: number;
  tl?: string;
}

export interface MapMeta {
  t: string;
  s: string;
  w: number;
  h: number;
  e?: number;
  p: Array<MapPin>;
  ik?: string;
  v?: Array<{ k: string; l: string }>;
  vp?: Record<string, Array<MapPin>>;
  /** Parent overworld zone id for building interiors. */
  pz?: number;
  /** Parent map label for “back to map” chrome. */
  pt?: string;
  /** True when this zone is an enterable building interior. */
  int?: boolean | number;
  /** Multi-floor tabs for the same building. */
  fl?: Array<{ z: number; l: string; t?: string }>;
  /** Optional gym-leader walkthrough anchor. */
  ba?: string;
}

export interface SectionMeta {
  id: string;
  className: string;
  style: string;
  headerHtml: string;
  chunkUrl: string;
  vblockCount?: number;
}

export interface GymBadgeMeta {
  slug: string;
  boss: string;
  name: string;
  leader: string;
  region: string;
  [key: string]: any;
}

export interface GuideMeta {
  types: Array<string>;
  tcol: Array<string>;
  typeEff: Array<number>[];
  gymBadges: Array<GymBadgeMeta>;
  trkTotalsInit: Record<string, number>;
  trTidToKey: Record<string, string>;
  mapKeys: Array<string>;
  shinyKeys: Array<string>;
  monKeys: Array<string>;
  aniKeys?: Array<string>;
  trSprKeys: Array<string>;
  itemKeys: Array<string>;
  data: {
    core: string;
    dexIdx?: string;
    dex: string;
    trMons: string;
    pf: string;
    idMap: string;
    spritesCore: string;
    spritesShiny: string;
    mapLqip: string;
  };
  chunks?: {
    viewProfile?: string;
  };
  introHtml: string;
  guideSections: Array<SectionMeta>;
  refHeaderHtml: string;
  refSections: Array<SectionMeta>;
  refSecIds: Array<string>;
  topbarHtml: string;
  liveBarHtml?: string;
  footerHtml?: string;
  dexCounts: {
    total: number;
    retyped: number;
    changed: number;
  };
}

/** Shared display fields for trainer teams and wild battle previews. */
export interface BattleCard {
  readonly k?: string;
  readonly p: Readonly<Pick<DexEntry, 's' | 'n'> & { t: ReadonlyArray<number>; st: ReadonlyArray<number> }>;
  readonly tm: Readonly<
    Partial<Pick<TrainerMon, 'nat' | 'pi' | 'mi' | 'mg' | 'ab' | 'it' | 'baseLv' | 'lvDelta'>> & {
      lv: number;
      sh?: boolean;
      kind?: 'static';
      action?: string;
      location?: string;
      st: ReadonlyArray<number | string>;
      bs: ReadonlyArray<number>;
      iv?: ReadonlyArray<number>;
      ev?: ReadonlyArray<number>;
      mvs: ReadonlyArray<number>;
    }
  >;
}
