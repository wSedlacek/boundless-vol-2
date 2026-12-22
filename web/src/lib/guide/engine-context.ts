import { STORAGE_KEYS } from '../storage';
import type { Effect } from 'effect';
import type { createGuidePages } from '../guide-pages';
import type { VBlockCardSpec } from '../guide-skeletons';
import type { loadRomAnimation } from '../assets';
import type { RouteGateMapEntry } from '../route-gates';
import type { GuideRoute } from '../router';
import type { getFormatMeta } from '../trainer-dossier';
import type { DexEntry, MapMeta, MapPin, MoveRow, Starter, ThemeMode, TrainerMon, TrainerRec } from '../types';
import { isHtmlElement } from '../dom-guards';
import { MAPS_META } from '../data';
import guideHeights from '../guide-heights.json';
import type { GuideSpritesIndex } from '../guide-sprites';

declare global {
  interface DOMStringMap {
    warpBound?: string;
  }
}

interface EncounterCardEntry {
  ids: number[];
  types: number[];
}

interface GuideEncountersIndex {
  cards: Record<string, EncounterCardEntry>;
  moves: Record<string, MoveRow>;
}

declare const __GUIDE_ENCOUNTERS__: GuideEncountersIndex;
declare const __GUIDE_MAPS__: Record<string, string[][]> | undefined;
declare const __GUIDE_ORDER__: Record<string, number[]> | undefined;

export type GuideDomRoot = Document | DocumentFragment | Element;

export interface GuideNavigator extends Navigator {
  connection?: {
    saveData?: boolean;
    effectiveType?: string;
  };
  deviceMemory?: number;
}

export interface GuideMapPin extends MapPin {
  iz?: number;
  ch?: string;
  sub?: string;
  sh?: boolean | number;
  lv?: number;
  ab?: string;
  mvs?: number[];
  ev?: string;
  tr?: string;
  n?: string;
  desc?: string;
  sp?: number;
  bi?: number;
  gid?: number;
  act?: string;
  tid?: number;
}

export interface GuideMapMeta extends Omit<MapMeta, 'p' | 'vp'> {
  p: GuideMapPin[];
  vp?: Record<string, GuideMapPin[]>;
}

export interface GuideTrainerRec extends TrainerRec {
  pin?: string;
  b?: string;
  ch_id?: string;
  tid?: number;
}

export interface GuideDexEntry extends Omit<DexEntry, 'eg' | 'xt' | 'ot'> {
  dg?: string;
  eg?: Array<number | string>;
  xt?: Array<number | string>;
  ot?: number[];
}

export interface ScaledTrainerMon extends TrainerMon {
  challenge?: Partial<TrainerMon>;
  sh?: boolean | number;
  kind?: string;
  action?: string;
  location?: string;
  isEgg?: boolean;
  cat?: string;
  title?: string;
  status?: string;
  ball?: string;
  ballKey?: string;
  ot?: string;
  otName?: string;
  trainerId?: number | string;
  dateTxt?: string;
  text?: string;
  hint?: string;
  perfectIvs?: boolean;
  isHa?: boolean;
  itKey?: string;
  partyIdx?: number;
  _tmk?: string;
  n?: string;
  cardMode?: string;
  guideGift?: boolean;
  encounterAnchor?: string;
  dist?: string;
  extra?: string;
  note?: string;
  nick?: string;
  wants?: string;
  ribbons?: string[];
  origin?: string;
  giftTag?: string;
  giftWindow?: string;
  giftDesc?: string;
  giftSource?: string;
  code?: string;
  ivsText?: string;
  gender?: number;
  hp?: number;
  maxHp?: number;
  battleStatus?: number;
  stages?: number[];
  livePp?: number[];
  liveMaxPp?: number[];
  liveBattle?: boolean;
}

export interface GuideTeamMember {
  k: string;
  tm: ScaledTrainerMon;
  p: DexEntry | undefined;
}

export interface TeamCardScouting {
  readonly monDefenses: ReadonlyArray<{
    readonly weakAll: ReadonlyArray<{ readonly ti: number; readonly mult: number }>;
  }>;
}

export interface RenderTeamCardsOptions {
  highlightTmk?: string;
  activeDiff?: string;
  readonly fmtMeta: Readonly<ReturnType<typeof getFormatMeta>>;
}

export interface ScrollAnchorOpts {
  smooth?: boolean;
  instant?: boolean;
  behavior?: ScrollBehavior;
  centerIfSmall?: boolean;
  updateHash?: boolean;
  isBoot?: boolean;
  openingReady?: boolean;
  landingReady?: boolean;
  originChapterIndex?: number | null;
  flashClass?: string;
  flash?: boolean;
  noFlash?: boolean;
  milestone?: boolean;
  forceTop?: boolean;
  skipHistory?: boolean;
  skipUrl?: boolean;
  push?: boolean;
  fromBoot?: boolean;
  fromPop?: boolean;
  align?: 'top' | 'center' | 'start';
  pad?: number;
  offset?: number;
  keepView?: boolean;
  page?: string;
}

export interface HydrateOpts {
  skipAnchor?: boolean;
  force?: boolean;
  milestone?: boolean;
  eagerVBlocks?: boolean;
  targetId?: string;
  viewport?: boolean;
  current?: () => boolean;
  fromDrain?: boolean;
  intent?: boolean;
}

export interface VBlockMountOpts {
  skipAnchor?: boolean;
  force?: boolean;
  eager?: boolean;
  sync?: boolean;
  viewport?: boolean;
  current?: () => boolean;
  intent?: boolean;
}

export interface VBlockPack {
  start: number;
  count: number;
  url: string;
}

export interface StickyCardHeader {
  hdr: HTMLElement;
  card: HTMLElement | null;
  bigTtl: Element | null;
  isCardStk: boolean;
}

interface ActiveAnchorState {
  el: Element;
  opts: ScrollAnchorOpts;
  token: number;
  isBoot: boolean;
  until: number;
  painting?: boolean;
}

export interface ModalHistoryEntry {
  t: string;
  st?: number;
  zid?: number | string;
  pinIdx?: number;
  i?: number;
  tr?: string;
  cm?: ScaledTrainerMon | null;
  cardMode?: string;
  shiny?: boolean;
  tid?: string | number;
  hi?: string;
  k?: string;
  m?: number | string;
}

export interface StaticEncounterOpts {
  lv?: number | string;
  sh?: boolean | number;
  shiny?: boolean;
  loc?: string;
  zone?: string | undefined;
  place?: string;
  tr?: string;
  ab?: string;
  it?: string;
  mvs?: number[];
  kind?: string;
  title?: string;
  cat?: string;
  hint?: string | undefined;
  note?: string;
  extra?: string;
  zid?: number;
  pinIdx?: number;
  anchor?: string | undefined;
  anchorsTried?: boolean;
  guideGift?: boolean;
  isEgg?: boolean;
}

export interface TradeMonFields {
  lv: number;
  nat: string;
  ab: string;
  item: string;
  loc: string;
  ivRaw: number[];
}

export interface AtlasViewportJob {
  vp: HTMLElement;
  W: number;
  H: number;
  pins: HTMLElement[];
  markers: Array<{ x: number; y: number; width: number; height: number; warp: boolean }>;
  controls: Array<{ x: number; y: number; width: number; height: number }>;
}

export interface ScrollEdgeSnap {
  el: HTMLElement;
  shell: HTMLElement | null;
  hasT: boolean;
  hasB: boolean;
  hasL: boolean;
  hasR: boolean;
  isFormTrack: boolean;
  formOv: boolean;
}

export type RomAnimData = NonNullable<Awaited<ReturnType<typeof loadRomAnimation>>>;

export interface RomAnimState {
  monKey: string;
  anim: RomAnimData;
  cvs: HTMLCanvasElement;
  ctx: CanvasRenderingContext2D;
  imgData: ImageData;
  isShiny: boolean;
  seqIdx: number;
}

export interface DexSheetResult {
  body: string;
  foot: string;
  encounterAnchor?: string;
  activeTab: string;
  renderRows: Record<string, () => string>;
}

interface PreparedEncounter {
  dialog: HTMLDialogElement;
  chip: HTMLElement;
  body: string;
  foot: string;
  sheet: DexSheetResult;
  id: number;
  caught: boolean;
  lang: string;
  width: number;
  height: number;
}

export interface TileRow {
  p: DexEntry;
  badge?: string;
  tab?: string;
  extra?: string;
  search?: string;
}

export interface StubbedCalcFn {
  (tmk: string, side?: string): void;
  __stub?: boolean;
}

export interface GuideWindow extends Window {
  POKEBW_LIVESYNC_WS?: string;
  __bb2HydrateImgEl?: (el: HTMLImageElement) => void;
  __bb2InitTocMapSync?: () => void;
  __bb2InitTypeChart?: () => void;
  __bb2FinishBootHashReveal?: () => void;
  _refreshJourneyBar?: (force?: boolean, immediate?: boolean) => void;
  applyDiffScaling?: (root: GuideDomRoot) => void;
  applyGuideSeason?: (root: GuideDomRoot) => void;
  calcLoadTrainerMon?: StubbedCalcFn;
  closeUniversalSearch?: (opts?: { restoreScroll?: boolean }) => void;
  closeWorldMapModal?: (opts?: { animate?: boolean }) => void;
  filterWildHeld?: (inp?: HTMLInputElement | string | null) => void;
  hydrateGiftChoices?: () => void;
  selectGift?: PreferencesController['selectGift'];
  mountGuideCard?: (root: HTMLElement) => void;
  setGuideView?: (view: string, targetId?: string) => void;
  __bb2UpgradeRouteGates?: (root: GuideDomRoot | null | undefined) => void;
  hydrateImgsNow?: (root: GuideDomRoot) => void;
  observeLazyImgs?: (root: GuideDomRoot) => void;
  openInteriorMap?: (zid: number) => void;
  openAtlasZoomByZid?: (zid: number, chapterId?: string) => void;
  openWorldMapModal?: (opts?: string | Record<string, string | number | boolean | undefined>) => void;
  pfOpenPartyMonDetails?: (idx: number) => void;
  pfRenderAll?: () => void;
  jumpToGuideAnchor?: (anchorId: string) => void;
  scrollToAnchor?: (targetOrId: string | Element | null, opts?: ScrollAnchorOpts) => void;
  scrollToMapTarget?: (targetId: string) => void;
  selectNatureCell?: (td: HTMLElement, name: string, eff: string) => void;
  setProfileTab?: (tab: string) => void;
  syncBadgeBars?: () => void;
  syncDiffBtns?: () => void;
  syncScrollEdgeFades?: (root?: GuideDomRoot | null) => void;
  syncStarterBtns?: () => void;
  syncTrkGroups?: (root?: GuideDomRoot) => void;
}

export function isHtmlAnchorElement(value: EventTarget | Node | null | undefined): value is HTMLAnchorElement {
  return isHtmlElement(value) && value.tagName === 'A';
}

export function isHtmlDialogElement(value: EventTarget | Node | null | undefined): value is HTMLDialogElement {
  return isHtmlElement(value) && value.tagName === 'DIALOG';
}

export function isHtmlImageElement(value: EventTarget | Node | null | undefined): value is HTMLImageElement {
  return isHtmlElement(value) && value.tagName === 'IMG';
}

export function isHtmlDetailsElement(value: EventTarget | Node | null | undefined): value is HTMLDetailsElement {
  return isHtmlElement(value) && value.tagName === 'DETAILS';
}

export { isDifficulty, DIFF_INDEX, trainerProgress } from './trainer-scaling';
export function isStarter(value: string | undefined): value is Starter {
  return value === 'none' || value === 'snivy' || value === 'tepig' || value === 'oshawott';
}

export { enableKeyboardAction } from '../keyboard-action';
export function isModalOpen(el: Element | null | undefined): boolean {
  return Boolean(el && (el.classList.contains('open') || (isHtmlDialogElement(el) && el.open)));
}

export const routeGateMaps = MAPS_META as Readonly<Record<string, RouteGateMapEntry | undefined>>;
export const encounterIndex = __GUIDE_ENCOUNTERS__;

export const VIEW_ROOT_ID: Record<string, string> = {
  guide: '#view-guide',
  ref: '#view-ref',
};

const guideHeightsMap = guideHeights as Record<string, number[][]>;

export function lookupGuideHeights(sec: HTMLElement): number[][] | undefined {
  const id = sec.id;
  if (guideHeightsMap[id]) {
    return guideHeightsMap[id];
  }
  const chunk = sec.dataset['chunk'];
  if (!chunk) {
    return undefined;
  }
  const match = chunk.match(/\/([^/]+)\.html$/);
  const key = match ? match[1] : '';
  return key ? guideHeightsMap[key] : undefined;
}

function getGuideMapsGlobal(): Record<string, string[][]> {
  return __GUIDE_MAPS__ ?? {};
}

function getGuideOrderGlobal(): Record<string, number[]> {
  return __GUIDE_ORDER__ ?? {};
}

export const ANCHOR_HOLD_MS = 1400;
export const ANCHOR_PIN_EPS = 12;
export const ANCHOR_CORRECT_EPS = 48;
export const READING_MARGIN = 3400;
export const BLOCK_MARGIN = 5600;
export const SECTION_MARGIN = 6400;
export const GIFT_CHOICE_KEY = STORAGE_KEYS.giftChoices;

interface GuideScrollState {
  guidePages: ReturnType<typeof createGuidePages> | null;
  anchorJumpToken: number;
  pendingLandingToken: number | null;
  activeAnchor: ActiveAnchorState | null;
  deepLinkPinUntil: number;
  deepLinkPinnedVb: HTMLElement | null;
  suppressAboveAnchor: boolean;
  isAnchorScrolling: boolean;
  isBootHydrating: boolean;
  isFastScrolling: boolean;
  lastScrollDelta: number;
  scrollDir: number;
  scrollVelocity: number;
  lastScrollY: number;
  lastFlushScrollY: number;
  lastScrollTs: number;
  preparedScrollY: number | null;
  scrollSettleTimer: number;
  lastTopbarH: number;
  viewportRevision: number;
  viewportLoading: boolean;
  /** Chapter whose offscreen cards are still being restored after its first paint. */
  restoringCards: HTMLElement | null;
  preparing: boolean;
  endPinToken: number;
  stopEndPin: (() => void) | null;
  wheelOrigin: Element | null;
  readonly stuckSet: Set<HTMLElement>;
  guideSprites: GuideSpritesIndex;
  readonly guideMaps: Record<string, string[][]>;
  readonly guideOrder: Record<string, number[]>;
  readonly sectionBlocks: Record<string, Array<string | undefined>>;
  readonly sectionPacks: Record<string, VBlockPack[]>;
  readonly packUrlToMeta: Record<string, { secId: string; start: number; count: number }>;
  readonly mountedVBlocks: Set<HTMLElement>;
  readonly chapterSlots: WeakMap<Element, HTMLElement[]>;
  readonly vbCapturedSpecs: WeakMap<HTMLElement, VBlockCardSpec[]>;
  readonly secRetryTimers: WeakMap<HTMLElement, number>;
  readonly vbRetryTimers: WeakMap<HTMLElement, number>;
}

interface GuideModalState {
  readonly gmHistory: ModalHistoryEntry[];
  dexActiveTab: string;
  preparedEncounter: PreparedEncounter | undefined;
  encounterTimer: number | undefined;
  trmLockedShellH: number;
  wmSavedScrollY: number | null;
  wmClosingForJump: boolean;
}

interface GuidePrefsState {
  guideSeason: number | null;
  martCat: string;
  mvCat: string;
  legCat: string;
  trCat: string;
  kiCat: string;
}

interface GuideLoaders {
  ensureProfileLoaded: () => Promise<void>;
  ensurePatcherLoaded: () => Promise<void>;
  ensureMethodologyLoaded: () => Promise<void>;
  ensureCreditsLoaded: () => Promise<void>;
}

export interface VirtualizerController {
  hydrateImgEl: (el: HTMLImageElement | null | undefined) => void;
  preloadMapsInHtml: (htmlStr: string | undefined) => void;
  preloadUpcomingMaps: (secId: string, idx: number) => void;
  prehydrateFragment: (frag: DocumentFragment | null | undefined) => void;
  observeLazyImgs: (root?: GuideDomRoot | null) => void;
  hydrateImgsNow: (root?: GuideDomRoot | null) => void;
  warmArtwork: (id: string, index: number) => void;
  populateVBlockSkeleton: (el: HTMLElement | null | undefined) => void;
  prefetchVBlockPack: (el: HTMLElement | null | undefined) => void;
  scheduleMountDrain: () => void;
  enqueueVBlockMount: (el: HTMLElement | null | undefined) => void;
  enqueueSectionHydrate: (sec: HTMLElement | null | undefined) => void;
  scheduleFlushVisibleLazy: () => void;
  triggerStaleAssetReload: () => boolean;
  evictVBlock: (el: HTMLElement | null | undefined, measuredH?: number, capturedSpec?: VBlockCardSpec[] | null) => void;
  schedEvictVBlocks: () => void;
  mountVBlock: (el: HTMLElement | null | undefined, opts?: VBlockMountOpts) => boolean | Promise<boolean>;
  flushVisibleLazy: () => void;
  coverCurrentViewport: () => void;
  observeSkeleton: (el: Element) => boolean;
  unobserveSkeleton: (el: Element) => void;
  observePreparation: (el: Element) => void;
  observeViewport: (el: Element) => void;
  unobserveViewport: (el: Element) => void;
  observeVBlock: (el: Element) => void;
  unobserveVBlock: (el: Element) => void;
  hasVBlockObserver: () => boolean;
  hasSkeletonObserver: () => boolean;
  armListeners: () => void;
}

export interface ScrollController {
  finishBootHashReveal: () => void;
  shouldDeferAbove: (rectBottom: number, anchorCutoff: number) => boolean;
  setFastScrolling: (val: boolean) => void;
  pinActiveAnchor: () => boolean;
  stabilizeAnchorTarget: (el: Element | null) => Element | null;
  anchorCorrectionY: (el: Element | null, opts?: ScrollAnchorOpts) => number | null;
  skippingWindow: () => boolean;
  invalidateStkCache: (sec: Element | null | undefined) => void;
  syncStickyCardTitles: () => void;
  syncHeaderOffsetVar: () => void;
  scheduleHeaderOffsetSync: () => void;
  attachHdrObserver: () => void;
  cancelAnchorAdjust: () => void;
  jumpToPageEnd: () => void;
  hydrateSection: (sec: HTMLElement | null | undefined, opts?: HydrateOpts) => Promise<boolean>;
  reserveChapter: (
    sec: HTMLElement | null | undefined,
    reservations?: Map<HTMLElement, { height: string; overflow: string }>,
  ) => void;
  releaseChapters: () => void;
  ensureTargetHydratedAsync: (id: string, jumpToken?: number) => Promise<HTMLElement | null>;
  hydrateDetails: (det: Element | null | undefined) => boolean;
  ensureTargetHydrated: (id: string, milestone?: boolean) => HTMLElement | null;
  prepareGuideLanding: (resolveY: () => number | null, current: () => boolean) => Effect.Effect<number | null>;
  selectGuidePage: (id: string, target?: Element | null, opts?: ScrollAnchorOpts) => boolean;
  scrollToAnchor: (targetOrId: string | Element | null | undefined, opts?: ScrollAnchorOpts) => boolean;
  boot: () => void;
}

export interface AtlasController {
  showAtlasTip: (
    e:
      | { currentTarget?: EventTarget | null; target?: EventTarget | null; clientX: number; clientY: number }
      | null
      | undefined,
    htmlStr: string,
  ) => void;
  moveAtlasTip: (e: { clientX: number; clientY: number }) => void;
  hideAtlasTip: () => void;
  getActiveMapPins: (zid: number | string) => GuideMapPin[];
  jumpToRouteGate: (
    currentZid: number | string,
    gateZid: number | string,
    event?: { altKey?: boolean; shiftKey?: boolean } | Event | null,
  ) => void;
  jumpToAtlasPin: (
    zid: number | string,
    idx: number | string,
    event?: { altKey?: boolean; shiftKey?: boolean } | Event | null,
  ) => void;
  layoutAtlasViewport: (vp: HTMLElement | null | undefined) => void;
  setAtlasVariant: (zid: number | string, vKey: string, btn?: HTMLElement | null) => void;
  toggleAtlasLabels: (chId: string, on: boolean) => void;
  toggleAtlasLayer: (chId: string, kind: string, on: boolean) => void;
  openMapLayerMenu: (btn: HTMLElement) => void;
  closeMapLayerMenu: (restoreFocus?: boolean) => void;
  setMapLayer: (kind: string, on: boolean) => void;
  hiZonePin: (zid: number | string, idx: number | string, on: boolean) => void;
  hiCastelia: (cid: string, on: boolean) => void;
  toggleCasteliaZoom: (button: HTMLElement) => void;
  stepAtlasZoom: (delta: number) => void;
  setAtlasZoomPct: (s: number) => void;
  fitAtlasZoom: () => void;
  toggleModalAtlasLabels: () => void;
  openAtlasScene: (
    title: string,
    subtitle: string,
    render: (body: HTMLElement, variants: HTMLElement) => () => void,
  ) => void;
  openAtlasZoomByZid: (zid: number | string, chId?: string, grottoId?: number) => void;
  closeAtlasZoom: (opts?: { animate?: boolean }) => void;
  openInteriorMap: (zid: number | string) => void;
  exitInteriorMap: (zid: number | string) => void;
  hiModalPin: (idx: number | string, on: boolean) => void;
  scrollToMapTrainer: (zid: number | string, tid: number | string) => void;
  scrollToMapBattleEvent: (zid: number | string, pinIdx: number) => void;
  scrollToMapTarget: (targetId: string) => void;
  scrollToMapZone: (tzid: number | string) => void;
  upgradeRouteGates: (root: GuideDomRoot | null | undefined) => void;
  upgradeEditorialSpreads: (root: GuideDomRoot | null | undefined) => void;
  upgradeAtlasChrome: (root: GuideDomRoot | null | undefined) => void;
  flushPendingBossScouting: () => void;
  insertGymLayouts: (fragment: GuideDomRoot) => void;
  observeViewport: (vp: Element) => void;
  unobserveViewport: (vp: Element) => void;
  deleteDirtyViewport: (vp: HTMLElement) => void;
  boot: () => void;
}

/** Atlas actions on `window`, for generated markup and components. The engine must publish every one. */
export type AtlasActions = Pick<
  AtlasController,
  | 'showAtlasTip'
  | 'moveAtlasTip'
  | 'hideAtlasTip'
  | 'getActiveMapPins'
  | 'setAtlasVariant'
  | 'closeMapLayerMenu'
  | 'setMapLayer'
  | 'hiZonePin'
  | 'hiCastelia'
  | 'toggleCasteliaZoom'
  | 'stepAtlasZoom'
  | 'setAtlasZoomPct'
  | 'fitAtlasZoom'
  | 'toggleModalAtlasLabels'
  | 'openAtlasZoomByZid'
  | 'openAtlasScene'
  | 'closeAtlasZoom'
  | 'openInteriorMap'
  | 'exitInteriorMap'
  | 'hiModalPin'
  | 'scrollToMapTrainer'
  | 'jumpToAtlasPin'
  | 'jumpToRouteGate'
  | 'scrollToMapTarget'
  | 'layoutAtlasViewport'
  | 'openMapLayerMenu'
  | 'unobserveViewport'
>;

export interface ModalShellController {
  cancelPendingModal: () => void;
  observePendingModal: (settled: () => void) => (() => void) | undefined;
  prepareModal: (
    open: () => void,
    opts?: {
      indexOnly?: boolean;
      trainers?: boolean;
      sprites?: boolean;
      extras?: boolean;
      anchors?: boolean;
      sheets?: boolean;
    },
  ) => void;
  discardEncounter: () => void;
  prepareEncounter: (chip: HTMLElement) => void;
  showGuideModal: (
    kicker: string,
    title: string,
    bodyHtml: string,
    pushEntry?: ModalHistoryEntry | null,
    mtype?: string,
    restoreScroll?: number | null,
    navHtml?: string,
    footHtml?: string,
  ) => boolean;
  closeGuideModal: (opts?: { animate?: boolean }) => void;
  closeAllModals: (opts?: { animate?: boolean }) => void;
  guideModalBack: () => void;
  updateOneScrollEdge: (el: HTMLElement | null | undefined) => void;
  syncScrollEdgeFades: (root?: GuideDomRoot | null) => void;
  jumpToGuideAnchor: (anchorId: string) => void;
  holdMapScroll: () => () => void;
  ensureTargetVisibleInRef: (targetId: string) => void;
  boot: () => void;
}

export interface ModalDexController {
  /** Resolves once the detail sheets can render. */
  ready: () => Promise<void>;
  renderDexSheet: (
    rawP: DexEntry,
    tm: ScaledTrainerMon | null | undefined,
    activeTab: string,
    initShiny?: boolean,
  ) => DexSheetResult;
  switchDexMvTab: (btn: HTMLElement | null | undefined, tab: string) => void;
  balanceDexSheetCols: () => void;
  stopDexRomAnim: () => void;
  toggleDexModalShiny: (btn: HTMLElement | null | undefined) => void;
  toggleDexEditorialArt: (edArtToggle: HTMLElement) => void;
  openStaticEncounterModal: (personalIndex: number, opts?: StaticEncounterOpts, restoreScroll?: number) => void;
  openStaticFromAtlasPin: (zid: number | string, pinIdx: number, restoreScroll?: number) => void;
  openStaticFromLegCard: (card: HTMLElement | null | undefined) => void;
  openTradeMonFromEl: (el: HTMLElement | null | undefined, restoreScroll?: number, triedExtras?: boolean) => void;
  openDexModal: (
    personalIndex: number,
    trMonKey?: string,
    restoreScroll?: number,
    customMon?: ScaledTrainerMon | null,
    triedExtras?: boolean,
    cardMode?: string,
    initialShiny?: boolean,
  ) => void;
}

export interface ModalCatalogController {
  jumpToTrainerInGuide: (anchorId: string, isZone: boolean) => void;
  switchTrainerModalDiff: (mode: string) => void;
  openTrainerModal: (
    tid: string | number,
    highlightTmk?: string,
    restoreScroll?: number,
    keepShellHeight?: boolean,
    cardMode?: string,
  ) => void;
  gmFilterList: (inp: HTMLInputElement | null | undefined) => void;
  gmSwitchCompTab: (btn: Element | null | undefined, tabKey: string) => void;
  openItemModal: (itemKey: string, restoreScroll?: number) => void;
  openMoveModal: (mid: number | string, restoreScroll?: number, sprTried?: boolean) => void;
  openAbilityModal: (abKey: string, restoreScroll?: number, sprTried?: boolean) => void;
}

export interface TrackerController {
  syncTrkRoot: (root: GuideDomRoot | null | undefined) => void;
  syncBadgeBars: () => void;
  computeTrkTotals: () => void;
  toggleBossBadge: (slug: string) => void;
  updateTrackerBtn: (opts?: { userCheck?: boolean }) => void;
  setTrkHideDone: (on: boolean, notify?: boolean) => void;
  openTrackerModal: (preserveScroll?: boolean) => void;
  exportTrkJson: () => void;
  importTrkJson: () => void;
  confirmResetAllTrk: () => void;
  resetAllTrk: () => void;
  hydrateAllTrk: () => void;
  boot: () => void;
}

export interface PreferencesController {
  switchSeason: (btn: HTMLElement | null | undefined, panelId: string) => void;
  applyGuideSeason: (root?: GuideDomRoot | null) => void;
  filterTable: (inp: HTMLInputElement | null | undefined, tblId: string, immediate?: boolean) => void;
  setMartCat: (btn: HTMLElement, cat: string) => void;
  filterMarts: (immediate?: boolean) => void;
  setMoveCat: (btn: HTMLElement, cat: string) => void;
  filterMoves: (immediate?: boolean) => void;
  setLegendCat: (btn: HTMLElement, cat: string) => void;
  filterLegends: (immediate?: boolean) => void;
  setTradeCat: (btn: HTMLElement, cat: string) => void;
  filterTrades: (immediate?: boolean) => void;
  setKeyItemCat: (btn: HTMLElement, cat: string) => void;
  filterKeyItems: (immediate?: boolean) => void;
  setTrainerStage: (tid: string | number, stage: string) => void;
  applyDiffScaling: (root?: GuideDomRoot) => void;
  syncDiffBtns: () => void;
  setDifficulty: (mode: string, anchorEl?: Element | null) => void;
  syncStarterBtns: () => void;
  setStarter: (st: string, anchorEl?: Element | null, fromGiftChoice?: boolean) => void;
  saveGiftChoices: () => void;
  resetGiftChoices: () => void;
  selectGift: (group: string, value: string, options: Readonly<Record<string, string>>) => void;
  applyGiftChoice: (card: HTMLElement | null, nextVal: string, fromStarterSync?: boolean) => void;
  claimGiftChoice: (card: HTMLElement | null, val: string) => void;
  hydrateGiftChoices: () => void;
  applyThemeMode: (mode: ThemeMode) => void;
  toggleTheme: () => void;
  setThemeMode: (mode: string) => void;
  boot: () => void;
}

export interface JourneyController {
  closeAllTopMenus: (exceptId?: string) => void;
  toggleTopMenu: (wrapId: string, ev?: Event) => void;
  closeRefMenu: () => void;
  initJourneyScrollSpy: () => void;
  warmPageText: (chapter: Element, index: number) => Promise<void>;
  setGuideView: (view: string, targetId?: string) => void;
  toggleDexView: () => void;
  toggleProfileView: () => void;
  togglePatcherView: () => void;
  toggleCreditsView: () => void;
  toggleFeaturesView: () => void;
  applyRoute: (route: GuideRoute, opts?: { fromPop?: boolean }) => void;
  initTocMapSync: () => void;
  isGuideStarted: () => boolean;
  boot: () => void;
}

interface GuideControllers {
  readonly virtualizer: VirtualizerController;
  readonly scroll: ScrollController;
  readonly atlas: AtlasController;
  readonly modalShell: ModalShellController;
  readonly modalDex: ModalDexController;
  readonly modalCatalog: ModalCatalogController;
  readonly tracker: TrackerController;
  readonly preferences: PreferencesController;
  readonly journey: JourneyController;
}

export interface GuideEngineContext {
  readonly win: GuideWindow;
  readonly nav: GuideNavigator;
  readonly scrollState: GuideScrollState;
  readonly modalState: GuideModalState;
  readonly prefsState: GuidePrefsState;
  readonly loaders: GuideLoaders;
  readonly virtualizer: VirtualizerController;
  readonly scroll: ScrollController;
  readonly atlas: AtlasController;
  readonly modalShell: ModalShellController;
  readonly modalDex: ModalDexController;
  readonly modalCatalog: ModalCatalogController;
  readonly tracker: TrackerController;
  readonly preferences: PreferencesController;
  readonly journey: JourneyController;
}

export function createEngineContext(loaders: GuideLoaders): {
  ctx: GuideEngineContext;
  bindControllers: (controllers: GuideControllers) => void;
} {
  let bound: GuideControllers | null = null;
  const requireBound = (): GuideControllers => {
    if (!bound) {
      const msg = 'GuideEngineContext accessed before controllers were bound';
      throw new Error(msg);
    }
    return bound;
  };

  const scrollState: GuideScrollState = {
    guidePages: null,
    anchorJumpToken: 0,
    pendingLandingToken: null,
    activeAnchor: null,
    deepLinkPinUntil: 0,
    deepLinkPinnedVb: null,
    suppressAboveAnchor: false,
    isAnchorScrolling: false,
    isBootHydrating: document.documentElement.dataset['bootHash'] === '1',
    isFastScrolling: false,
    lastScrollDelta: 0,
    scrollDir: 0,
    scrollVelocity: 0,
    lastScrollY: 0,
    lastFlushScrollY: window.scrollY || window.pageYOffset || 0,
    lastScrollTs: 0,
    preparedScrollY: null,
    scrollSettleTimer: 0,
    lastTopbarH: -1,
    viewportRevision: 0,
    viewportLoading: false,
    restoringCards: null,
    preparing: false,
    endPinToken: 0,
    stopEndPin: null,
    wheelOrigin: null,
    stuckSet: new Set<HTMLElement>(),
    guideSprites: {},
    guideMaps: getGuideMapsGlobal(),
    guideOrder: getGuideOrderGlobal(),
    sectionBlocks: Object.create(null) as Record<string, Array<string | undefined>>,
    sectionPacks: Object.create(null) as Record<string, VBlockPack[]>,
    packUrlToMeta: Object.create(null) as Record<string, { secId: string; start: number; count: number }>,
    mountedVBlocks: new Set<HTMLElement>(),
    chapterSlots: new WeakMap<Element, HTMLElement[]>(),
    vbCapturedSpecs: new WeakMap<HTMLElement, VBlockCardSpec[]>(),
    secRetryTimers: new WeakMap<HTMLElement, number>(),
    vbRetryTimers: new WeakMap<HTMLElement, number>(),
  };

  const modalState: GuideModalState = {
    gmHistory: [],
    dexActiveTab: 'ls',
    preparedEncounter: undefined,
    encounterTimer: undefined,
    trmLockedShellH: 0,
    wmSavedScrollY: null,
    wmClosingForJump: false,
  };

  const prefsState: GuidePrefsState = {
    guideSeason: null,
    martCat: 'all',
    mvCat: 'all',
    legCat: 'all',
    trCat: 'all',
    kiCat: 'all',
  };

  const ctx: GuideEngineContext = {
    win: window as GuideWindow,
    nav: navigator,
    scrollState,
    modalState,
    prefsState,
    loaders,
    get virtualizer() {
      return requireBound().virtualizer;
    },
    get scroll() {
      return requireBound().scroll;
    },
    get atlas() {
      return requireBound().atlas;
    },
    get modalShell() {
      return requireBound().modalShell;
    },
    get modalDex() {
      return requireBound().modalDex;
    },
    get modalCatalog() {
      return requireBound().modalCatalog;
    },
    get tracker() {
      return requireBound().tracker;
    },
    get preferences() {
      return requireBound().preferences;
    },
    get journey() {
      return requireBound().journey;
    },
  };

  return {
    ctx,
    bindControllers(controllers: GuideControllers) {
      bound = controllers;
    },
  };
}
