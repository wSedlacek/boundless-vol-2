export type ViewId = 'guide' | 'ref' | 'dex' | 'profile' | 'patcher' | 'credits' | 'features' | 'map';
export type Difficulty = 'easy' | 'normal' | 'challenge';
export type Starter = 'none' | 'snivy' | 'tepig' | 'oshawott';
export type ThemeMode = 'system' | 'light' | 'dark';

export interface DexEntry {
  i: number;
  d: number;
  n: string;
  s: string;
  t: number[];
  ot?: number[];
  bs: number[];
  obs?: number[];
  ab: string[];
  oab?: string[];
  rt?: number;
  ch?: number;
  m?: number;
  nt?: number;
  lg?: number;
  w?: any[];
  gr?: any[];
  sc?: any[];
  trd?: any[];
  lu?: any[];
  tm?: number[];
  tme?: number[];
  eg?: string[];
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
  n: string;
  r: string;
  f: string;
  k: string[];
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
  mvs: number[];
  st: number[];
  bs: number[];
  nat: string;
  pi: number;
  mi: number;
  iv: number[];
  ev: number[];
  mg?: number;
  tr3?: any[];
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
  its?: any[];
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
  p: MapPin[];
  ik?: string;
  v?: { k: string; l: string }[];
  vp?: Record<string, MapPin[]>;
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
  types: string[];
  tcol: string[];
  typeEff: number[][];
  typeUrls: string[];
  catUrls: string[];
  gymBadges: GymBadgeMeta[];
  trkTotalsInit: Record<string, number>;
  trTidToKey: Record<string, string>;
  mapKeys: string[];
  shinyKeys: string[];
  monKeys: string[];
  aniKeys?: string[];
  trSprKeys: string[];
  itemKeys: string[];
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
  guideSections: SectionMeta[];
  refHeaderHtml: string;
  refSections: SectionMeta[];
  refSecIds: string[];
  topbarHtml: string;
  liveBarHtml?: string;
  footerHtml?: string;
  dexCounts: {
    total: number;
    retyped: number;
    changed: number;
  };
}
