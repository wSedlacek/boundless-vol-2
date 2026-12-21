import { trainerStages } from '../level-caps-data';
import type { CapDifficulty } from '../level-caps-data';
import { profileTabs } from '../profile-controls.svelte';
import { closeNativeDialog } from '../native-dialog';
import { isElement, isHtmlElement, isHtmlInputElement, isNode } from '../dom-guards';
import { trainerGuideRankMap } from '../trainer-guide-order';
import type { initProfileEnhancements } from '../profile-enhancements';
import type { RematchStatus, ShadowTrackerState } from '../save-flags';
import type { LiveBattleOpponent, LiveBattleState, ParsedMon, ParsedSave, StoredBox } from './save-parser';
import type { DexEntry, Difficulty, ItemRow, MoveRow, PfData, Starter, TrainerMon, TrainerRec } from '../types';

declare const __TRAINER_GUIDE_ORDER__: ReadonlyArray<number> | undefined;

export type JsQrResult = { data: string } | null;
export type JsQrFn = (
  data: Uint8ClampedArray,
  width: number,
  height: number,
  options?: { inversionAttempts?: string },
) => JsQrResult;

export interface BarcodeDetectorInstance {
  detect(source: ImageBitmapSource): Promise<Array<{ rawValue?: string }>>;
}

export interface BarcodeDetectorCtor {
  new (options?: { formats?: Array<string> }): BarcodeDetectorInstance;
  getSupportedFormats?: () => Promise<Array<string>>;
}

export interface FileSystemFileHandleLike {
  name?: string;
  getFile(): Promise<File>;
}

export interface DocumentPictureInPictureLike {
  requestWindow(options?: { width?: number; height?: number }): Promise<Window>;
}

export function getDocumentPiP(): DocumentPictureInPictureLike | undefined {
  const win: { document: Document; documentPictureInPicture?: DocumentPictureInPictureLike } = window;
  return win.documentPictureInPicture;
}

export interface ManualPartyMon {
  species: number;
  form: number;
  level: number;
  gender?: number | string | null;
  shiny?: boolean;
  nickname?: string;
  heldItem?: number;
  ability?: number | null;
  nature?: number;
  ivs?: Array<number>;
  evs?: Array<number>;
  moves?: Array<number>;
  pp?: Array<number>;
  hp?: number;
  maxHp?: number;
  egg?: boolean;
  slot?: number;
  pidx?: number;
}

export function trainerKey(profile: Pick<ProfileState, 'trainer' | 'tid' | 'sid'>): string {
  return JSON.stringify([profile.trainer, profile.tid, profile.sid]);
}

export function recordJournal(profile: ProfileState, icon: string, text: string): void {
  const source = ({ livesync: 'LiveSync', save: '.sav' } as Record<string, string>)[profile.source ?? ''] ?? '';
  const ts = [source, new Date().toLocaleString()].filter(Boolean).join(' · ');
  profile.journal.unshift({ ts, icon, text });
  if (profile.journal.length > 200) {
    profile.journal.length = 200;
  }
}

export interface JournalEntry {
  ts: string;
  icon: string;
  text: string;
}

export interface ProfileState {
  tower?: ParsedSave['tower'];
  source: 'save' | 'livesync' | null;
  trainer: string | null;
  tid: number | null;
  sid: number | null;
  gender: number;
  playSeconds: number;
  money: number | null;
  difficulty: Difficulty | null;
  starter: Starter | null;
  zoneId: number | null;
  season: number | null;
  unovaBadgeMask: number;
  johtoBadgeMask: number;
  firstLeague: boolean;
  johtoLeague: boolean;
  hallCount?: number | null;
  rematchStatus?: RematchStatus | null;
  shadowTracker?: ShadowTrackerState | null;
  schoolComplete?: boolean;
  specialMatchedIds?: Array<string>;
  memoryLink?: boolean;
  caughtIds: Array<number>;
  seenIds: Array<number>;
  shinySpeciesIds: Array<number>;
  shinyIds?: Array<number>;
  ownedForms: Array<string>;
  ownedItemIds: Array<number>;
  bagItems?: Array<number>;
  trainerWins: Array<number>;
  activeFlags: Array<number>;
  workVars: Record<number, number>;
  grottoVisitedMask: number;
  completedTradeIds: Array<number>;
  visitedZones: Array<number>;
  party: Array<ParsedMon>;
  boxes: Record<number, StoredBox>;
  boxesTotal: number;
  manualParty: Array<ManualPartyMon>;
  journal: Array<JournalEntry>;
  journals?: Record<string, Array<JournalEntry>>;
  lastRawSaveB64: string | null;
}

export interface CalcEnemySlot {
  pidx: number;
  name: string;
  lv: number;
  nat: number;
  ability: string;
  item: string;
  ivs: Array<number>;
  evs: Array<number>;
  moves: Array<number>;
  fainted: boolean;
}

export interface ComboItem {
  val: string;
  label: string;
  search: string;
  num?: string;
  sub?: string;
  slug?: string;
  types?: Array<number>;
  type?: number;
  cat?: number;
  bp?: number;
}

export interface ComboHandle {
  setValue(val: string | number | null | undefined): void;
  focus(): void;
  close(): void;
}

export interface ComboOptions {
  mode?: 'species' | 'move' | 'boss';
  placeholder?: string;
  ariaLabel?: string;
  clearOnSelect?: boolean;
  allowEmpty?: boolean;
  value?: string | number | null;
  onSelect?: (value: string, item: ComboItem | null) => void;
}

export interface ShinyHuntHistoryEntry {
  pidx: number;
  name: string;
  count: number;
  method: string;
  date: string;
}

export interface ShinyHuntState {
  targetPidx: number;
  count: number;
  method: number;
  charm: boolean;
  history: Array<ShinyHuntHistoryEntry>;
  elapsedSec: number;
}

export interface ProfileEngineDeps {
  PF_DATA: PfData;
  DEX: Array<DexEntry>;
  DEX_BY_I: Record<number, DexEntry>;
  DEX_BY_NAME?: Record<string, DexEntry>;
  DEX_BY_DEXNUM: Record<number, Array<DexEntry>>;
  MON_IMG: Record<string, string>;
  ITEM_ICONS?: Record<string, string>;
  MOVES: Record<number, MoveRow>;
  ITEMS_DB: Record<string, ItemRow>;
  ABILITIES_DB?: Record<string, Array<string>>;
  TYPES: Array<string>;
  TCOL?: Array<string>;
  TYPE_EFF?: ReadonlyArray<ReadonlyArray<number>>;
  TRK: Record<string, 1>;
  saveTrk: () => void;
  updateTrackerBtn: () => void;
  syncTrkRoot: (root?: ParentNode) => void;
  syncTrkKey?: (key: string) => void;
  syncBadgeBars?: () => void;
  esc: (s: string | number | boolean | null | undefined) => string;
  tpill: (ti: number) => string;
  catImg: (cat: number) => string;
  getTrainers: () => Record<string, TrainerRec>;
  getTrainerMons: () => Record<string, TrainerMon>;
  getScaledMon: (tm: TrainerMon, mode?: string, stageId?: string) => TrainerMon;
  getShinyImg: (spriteKey: string) => string;
  openDexModal: (
    idx: number,
    trMonKey?: string,
    restoreScroll?: number,
    customMon?: any,
    triedExtras?: boolean,
    cardMode?: string,
    shiny?: boolean,
  ) => void;
  openTrainerModal: (trKey: string | number, mode?: string) => void;
  openItemModal: (itemKey: string) => void;
  setGuideView: (view: string, tab?: string) => void;
  scrollToAnchor: (anchorId: string, opts?: { behavior?: ScrollBehavior; flashClass?: string }) => boolean;
  showGuideToast: (msg: string, kind?: string) => void;
  setDifficulty: (diff: Difficulty) => void;
  setStarter: (starter: Starter) => void;
  trkKeyForTid?: (tid: number) => string | null;
}

export type ProfilePanelId =
  | 'header'
  | 'kpis'
  | 'party'
  | 'boxes'
  | 'zones'
  | 'trainers'
  | 'journal'
  | 'dashboard'
  | 'livingdex'
  | 'topbar';

export type ProfileEnhApi = ReturnType<typeof initProfileEnhancements>;

export type SyncedProfileInput = { [K in keyof ParsedSave]?: ParsedSave[K] | null | undefined };

export type PfNumberArrayKey =
  | 'activeFlags'
  | 'trainerWins'
  | 'ownedItemIds'
  | 'visitedZones'
  | 'completedTradeIds'
  | 'caughtIds'
  | 'seenIds'
  | 'shinySpeciesIds';

export type PfStringArrayKey = 'ownedForms';

export interface ProgressBreakdown {
  source: ProfileState['source'];
  trainer: string;
  caughtCount: number;
  seenCount: number;
  shinyCount: number;
  shinyTotal: number;
  altFormsCount: number;
  altFormsTotal: number;
  unovaBadgeMask: number;
  johtoBadgeMask: number;
  trainersDone: number;
  trainersTotal: number;
  uniqueItemsOwned: number;
  zonesDone: number;
  zonesTotal: number;
  gens: Array<{ lbl: string; got: number; tot: number }>;
  special: Array<{ lbl: string; got: number; tot: number; cls: string }>;
  altCats: Array<{ lbl: string; got: number; tot: number }>;
}

export interface SaveSyncController {
  pfCommitTrkUpdates: (addedKeys: Array<string>) => void;
  pfMarkTrk: (
    key: string,
    label: string | undefined,
    newlyAdded: Array<string>,
    newlyLabels?: Array<string>,
  ) => boolean;
  pfMarkPairList: (
    pairs: ReadonlyArray<readonly [string, string] | string> | undefined,
    newlyAdded: Array<string>,
    newlyLabels?: Array<string>,
  ) => number;
  pfEvalWorkVar: (
    varId: string | number,
    val: number,
    newlyAdded: Array<string>,
    newlyLabels?: Array<string>,
  ) => number;
  pfMarkStarterChosen: (
    starterVal: string | null | undefined,
    newlyAdded: Array<string>,
    newlyLabels?: Array<string>,
  ) => void;
  pfSyncChapterObjectives: (newlyAdded: Array<string>, newlyLabels?: Array<string>) => void;
  pfSyncStoryEventsFromProgress: (newlyAdded: Array<string>, newlyLabels?: Array<string>) => void;
  pfSyncAutoFollowUi: () => void;
  pfScrollToGuideAnchor: (anchorId: string, flashClass?: string, extraElId?: string) => boolean;
  pfScrollToActiveBattle: (battleMsg: LiveBattleState | null | undefined, force?: boolean) => boolean;
  applySyncedProfile: (
    next: SyncedProfileInput,
    label?: string,
    opts?: { silent?: boolean; immediate?: boolean },
  ) => number;
}

export interface TeamBoxesController {
  pfZoneName: (zid: number | null | undefined) => string;
  pfUpdateLiveBar: () => void;
  pfImportSaveBytes: (bytes: Uint8Array, fileName: string) => Promise<ParsedSave | null>;
  pfResetSyncedData: (opts?: { onlyIfSynced?: boolean; silent?: boolean }) => void;
  pfGetMergedCaughtSet: () => Set<number>;
  pfSyncTopDot: (lsState?: string) => void;
  pfRenderHeaderCard: () => void;
  pfGetProgressBreakdown: () => ProgressBreakdown;
  pfRenderKpis: () => void;
  pfActiveParty: () => Array<ParsedMon | ManualPartyMon>;
  pfRenderParty: () => void;
  pfRenderJournal: () => void;
  mountPlannerCombo: () => void;
}

export interface CalcController {
  syncBattle: () => boolean;
  applySmartDefaultCalcAttacker: () => boolean;
  calcLoadEnemyTeam: (label: string, slots: Array<CalcEnemySlot>, selectIdx?: number) => void;
  calcRenderBoth: () => void;
  calcLoadMonObjTo: (side: 'a' | 'b', m: ParsedMon | ManualPartyMon, srcLabel?: string) => void;
  setActiveSide: (side: 'a' | 'b') => void;
}

export interface TrainerDexController {
  mountCompareCombos: () => void;
}

export interface ShinyVaultController {
  getSh: () => ShinyHuntState;
  saveSh: () => void;
  shRender: () => void;
  setShinyTargetCombo: (pidx: number) => void;
  mountShinyControls: () => void;
  onVisibilityHidden: () => void;
  onVisibilityVisible: () => void;
  shOnLiveWildEncounter: (opps: Array<LiveBattleOpponent>) => void;
  shOnLiveShinyCaught: (speciesId: number) => void;
  pfSaveBackupBytes: (bytes: Uint8Array, label: string) => Promise<boolean>;
  pfRenderBackups: () => Promise<void>;
  pfSyncMemoryLinkUi: () => void;
}

export interface UnovaConnectController {
  getConfig: () => { baseUrl: string; backupToken: string; profileId: string; profileToken: string };
  ucBase: () => string;
  ucSyncCfgUi: () => void;
  ucDiscoverFromLiveSync: () => Promise<void>;
  ucCheckHealth: () => Promise<any>;
  ucUploadSaveBytes: (bytes: Uint8Array, defaultLabel?: string) => Promise<void>;
  refreshUnovaTab: () => void;
}

export interface UnovaLiveSyncController {
  readonly unova: UnovaConnectController;
  liveWorld: () => { timeOfDay: number | undefined; fieldWeather: number | undefined } | undefined;
  isWsOpen: () => boolean;
  sendWsJson: (payload: { type: string }) => boolean;
  lsIsHttpsPage: () => boolean;
  lsDefaultIdleMsg: () => string;
  lsHttpBase: () => string;
  lsWsUrl: (rawOverride?: string | null) => string;
  lsFlushBurst: () => void;
  lsHandleMessage: (ev: { data: string }) => void;
  lsConnect: (hostOverride?: string | null) => void;
  lsPassiveAutoDiscover: () => Promise<void>;
  lsParseQrPayload: (raw: string) => string;
  lsDecodeQrImageFile: (file: File | null | undefined) => Promise<string>;
  onVisibilityHidden: () => void;
  onVisibilityVisible: () => void;
  onNetworkOnline: () => void;
}

export interface ProfileIndexSets {
  readonly flags: Set<number>;
  readonly trainerWins: Set<number>;
  readonly ownedItems: Set<number>;
  readonly ownedForms: Set<string>;
  readonly visitedZones: Set<number>;
  readonly trades: Set<number>;
  readonly caught: Set<number>;
  readonly seen: Set<number>;
  readonly shiny: Set<number>;
}

export interface ProfileRuntimeCtx {
  readonly deps: ProfileEngineDeps;
  readonly dexBySf: Map<string, DexEntry>;
  readonly dexBaseById: Map<number, DexEntry>;
  readonly altFormCats: Record<
    'alolan' | 'galarian' | 'hisuian' | 'paldean' | 'mega' | 'gmax' | 'other',
    Array<DexEntry>
  >;
  dexLookup: (speciesId: number, formIdx?: number) => DexEntry | null;

  readonly pf: ProfileState;
  readonly indexSets: ProfileIndexSets;
  getLastRawSaveBytes: () => Uint8Array | null;
  setLastRawSaveBytes: (bytes: Uint8Array | null) => void;
  getLastRawSaveName: () => string;
  setLastRawSaveName: (name: string) => void;
  getActiveBattle: () => LiveBattleState | null;
  setActiveBattle: (battle: LiveBattleState | null) => void;
  getLsSessionSynced: () => number;
  addLsSessionSynced: (delta: number) => void;
  getLsAutoFollow: () => boolean;
  setLsAutoFollow: (on: boolean) => void;
  getEnh: () => ProfileEnhApi | null;

  pfRebuildIndexSets: () => void;
  pfAddUnique: {
    (arrKey: PfNumberArrayKey, setRef: Set<number>, val: number): boolean;
    (arrKey: PfStringArrayKey, setRef: Set<string>, val: string): boolean;
  };
  pfAddSortedUnique: (arrKey: PfNumberArrayKey, setRef: Set<number>, val: number) => boolean;
  insertSortedCopy: (arr: ReadonlyArray<number> | null | undefined, setRef: Set<number>, val: number) => Array<number>;
  appendUniqueCopy: <T>(arr: ReadonlyArray<T> | null | undefined, setRef: Set<T>, val: T) => Array<T>;

  savePfState: (opts?: { immediate?: boolean }) => void;
  flushPfState: () => void;
  cancelPendingPfSave: () => void;
  pfIsProfileVisible: () => boolean;
  pfGetActiveToolPage: () => string;
  pfMarkDirty: (...panels: Array<ProfilePanelId>) => void;
  pfClearDirtyPanel: (panel: ProfilePanelId) => void;
  pfFlushDirtyPanels: (forceAll?: boolean, pageOverride?: string | null) => void;
  addJournal: (icon: string, text: string) => void;
  pfToast: (msg: string, kind?: string) => void;

  normBb2InternalSpecies: (raw: number | string | null | undefined) => number;
  normWireSpecies: (raw: number | string | null | undefined) => number;
  parseBb2Save: (buf: ArrayBuffer | Uint8Array) => ParsedSave;

  pfMountCombo: (host: HTMLElement | null, opts: ComboOptions) => ComboHandle | null;
  openDialog: (dialog: HTMLDialogElement | null) => void;
  closeDialog: (dialog: HTMLDialogElement | null) => void;
  compareTrainerDexRows: (a: { tid: number }, b: { tid: number }) => number;

  readonly sync: SaveSyncController;
  readonly team: TeamBoxesController;
  readonly calc: CalcController;
  readonly trainerDex: TrainerDexController;
  readonly shinyVault: ShinyVaultController;
  readonly liveSync: UnovaLiveSyncController;
}

declare global {
  interface Window {
    jsQR?: JsQrFn;
    BarcodeDetector?: BarcodeDetectorCtor;
    showOpenFilePicker?: (options?: {
      multiple?: boolean;
      types?: Array<{ description?: string; accept?: Record<string, Array<string>> }>;
    }) => Promise<Array<FileSystemFileHandleLike>>;
    POKEBW_LIVESYNC_WS?: string;
    GIFT_CHOICES?: Record<string, string>;
    applyGiftChoice?: (el: Element, choice: string, silent?: boolean) => void;
    openTrackerModal?: (keepOpen?: boolean) => void;
    closeGuideModal?: () => void;
    setGuideSeason?: (season: number) => void;
    trkKeyForTid?: (tid: number) => string | null;
    __bb2HandleDroppedFiles?: (files: FileList | Array<File>) => boolean;
    _shFloatUpdate?: (() => void) | null;
    BB2Profile?: {
      getState: () => ProfileState;
      getProgressBreakdown: () => any;
      clearSyncedData: (opts?: { onlyIfSynced?: boolean; silent?: boolean }) => void;
      parseSave: (buf: ArrayBuffer | Uint8Array) => ParsedSave;
      importSaveBytes: (bytes: Uint8Array, fileName: string) => Promise<ParsedSave | null>;
      connectLiveSync: (hostOverride?: string | null) => void;
      resolveWsUrl: (raw?: string | null) => string;
      handleLiveMsg: (msg: string | { type?: string }) => void;
      onProfileShown: () => void;
      flushDirtyPanels: (forceAll?: boolean, pageOverride?: string | null) => void;
      flushState: () => void;
      openLiveBattleModal: (() => void) | undefined;
      setSeason: (s: number) => any;
      parseQrPayload: (raw: string) => string;
      decodeQrImageFile: (file: File | null | undefined) => Promise<string>;
      unovaConnect: {
        getConfig: () => { baseUrl: string; backupToken: string; profileId: string; profileToken: string };
        checkHealth: () => Promise<any>;
        loadLeaderboard: (() => Promise<void>) | undefined;
        loadCloudSaves: (() => Promise<void>) | undefined;
        loadGifts: (() => Promise<void>) | undefined;
        loadGts: (() => Promise<void>) | undefined;
        setSubTab: ((tab: string) => void) | undefined;
      };
      setTab: ((tab: string) => void) | undefined;
    };
    setProfileTab?: (tab: string) => void;
    refreshToolPage?: (page?: string) => void;
    lsToggleConnect?: () => void;
    lsAddPeer?: (host: string, label?: string) => boolean;
    lsRemovePeer?: (id: string) => void;
    lsFocusPeerOnMap?: (id: string) => void;
    lsRequestSnapshot?: () => void;
    lsFetchBoxes?: () => void;
    lsDownload3dsSave?: () => Promise<void>;
    lsSetAutoFollow?: (enabled: boolean) => void;
    lsToggleAutoFollow?: () => void;
    lsOpenQrScanner?: () => void;
    lsCloseQrScanner?: () => void;
    lsQrSwitchCamera?: () => void;
    lsHandleQrFile?: (input: HTMLInputElement) => Promise<void>;
    ucToggleSettings?: () => void;
    ucCloseSettings?: () => void;
    ucSaveUrl?: () => void;
    ucCopySyncKey?: () => Promise<void>;
    ucApplySyncKey?: () => void;
    ucSetSubTab?: (tab: string) => void;
    ucRefreshActive?: () => void;
    ucPublishProfile?: () => Promise<void>;
    ucLoadLeaderboard?: () => Promise<void>;
    ucInspectProfile?: (keyOrId: string) => Promise<void>;
    ucCloseProfileModal?: () => void;
    ucLoadCloudSaves?: () => Promise<void>;
    ucUploadCurrentSave?: () => Promise<void>;
    ucUploadSaveFile?: (input: HTMLInputElement) => Promise<void>;
    ucLoadCloudSaveIntoGuide?: (id: string) => Promise<void>;
    ucDownloadCloudSaveFile?: (id: string) => Promise<void>;
    ucDeleteCloudSave?: (id: string) => Promise<void>;
    ucLoadGifts?: () => Promise<void>;
    ucRenderGifts?: () => void;
    ucSetGiftFilter?: (f: string) => void;
    ucOpenGiftDetails?: (giftId: string | number) => void;
    ucLoadGts?: () => Promise<void>;
    ucRenderGts?: () => void;
    pfJumpLiveZone?: () => void;
    pfOpenLiveMap?: () => void;
    pfOpenLiveBattleModal?: () => void;
    pfOpenLiveBattle?: () => void;
    pfHandleSaveInput?: (input: HTMLInputElement) => Promise<void>;
    pfToggleFileAutoSync?: () => Promise<void>;
    pfClearSyncedData?: () => void;
    pfSetTeamMode?: (mode: string) => void;
    pfAddManualPartyMon?: () => void;
    pfAddManualPartyByIdx?: (pidx: number) => void;
    pfRemoveManualPartyMon?: (idx: number) => void;
    pfCopySyncedToPlanner?: () => void;
    pfFocusPlannerAdder?: () => void;
    pfUpdatePlannerLevel?: (idx: number, val: string | number) => void;
    pfSelectCovType?: (ti: number) => void;
    pfOpenPartyMonDetails?: (idx: number) => void;
    pfRenderBoxes?: (resetPage?: boolean) => void;
    pfToggleBoxMap?: () => void;
    pfJumpToBox?: (bi: number | string) => void;
    pfOnBoxSelectChange?: () => void;
    pfStepBox?: (delta: number) => void;
    pfSetBoxPage?: (p: number) => void;
    pfResetBoxFilters?: () => void;
    pfSelectBoxMon?: (bi: number, slot: number) => void;
    pfOpenStoredMonModal?: (bi: number, slot: number) => void;
    pfSendBoxMonToCalc?: (bi: number, slot: number, side?: 'a' | 'b') => void;
    pfAddBoxMonToPlanner?: (bi: number, slot: number) => void;
    CALC_SET?: (side: 'a' | 'b', prop: string, val: string | number) => void;
    CALC_SET_ARR?: (side: 'a' | 'b', prop: 'ivs' | 'evs' | 'stages', idx: number, val: string | number) => void;
    calcToggleAiDrawer?: () => void;
    calcSelectEnemySlot?: (idx: number) => void;
    calcToggleEnemyKo?: (idx: number) => void;
    calcResetEnemyKos?: () => void;
    calcClearFightLog?: () => void;
    calcSetMon?: (side: 'a' | 'b', pidx: string | number) => void;
    calcSelectMove?: (side: 'a' | 'b', mid: number) => void;
    calcApplyEvPreset?: (side: 'a' | 'b', preset: string) => void;
    calcLoadPartySlot?: (slotIdx: number, side?: 'a' | 'b') => void;
    calcLoadPartyTo?: (side: 'a' | 'b', slotIdx?: number) => void;
    calcLoadTeamMon?: (slotIdx: number, side: 'a' | 'b', isPlanner?: boolean) => void;
    calcLoadTrainerMon?: (trMonKey: string, sideKey?: 'a' | 'b') => void;
    calcSwapSides?: () => void;
    calcResetField?: () => void;
    calcToggleRolls?: () => void;
    calcCopySummary?: () => void;
    calcFollow?: (on: boolean) => void;
    calcBench?: (slot: number) => void;
    calcRun?: () => void;
    shSelectTarget?: (pidx: number) => void;
    shStep?: (delta: number) => void;
    shPromptEditCount?: () => void;
    shUpdateOdds?: () => void;
    shToggleTimer?: () => void;
    shMarkCaught?: () => void;
    shReset?: () => void;
    shDeleteHistory?: (idx: number) => void;
    shOpenFloating?: () => Promise<void>;
    pfSetZoneMode?: (mode: string) => void;
    pfToggleZoneRecsAll?: () => void;
    pfRenderZoneRecs?: () => void;
    pfToggleTrainerDexAll?: () => void;
    pfRenderTrainerDex?: () => void;
    pfOpenTrainerDexRow?: (tid: string | number) => void;
    pfRenderJournal?: () => void;
    pfSetJournalFilter?: (f: string) => void;
    pfClearJournal?: () => void;
    pfRenderCompare?: () => void;
    pfSendCompareToCalc?: () => void;
    pfBackupCurrentSave?: () => Promise<void>;
    pfPinBackup?: (id: number) => Promise<void>;
    pfExportVault?: () => Promise<void>;
    pfLoadBackup?: (id: number) => Promise<void>;
    pfDownloadBackup?: (id: number) => Promise<void>;
    pfDeleteBackup?: (id: number) => Promise<void>;
    pfInspectMemoryLink?: (input: { files?: FileList | Array<File> | null; value: string } | null) => Promise<void>;
    pfDownloadMemoryLinkCopy?: () => void;
    pfUnlockMemoryLinkDirect?: () => void;
    pfRenderAll?: (forceAll?: boolean) => void;
  }
}

export const PF_STORE_KEY = 'bb2_vol2_profile_v1';
export const SH_STORE_KEY = 'bb2_vol2_shinyhunt_v1';
export const LS_HOST_KEY = 'bb2_vol2_livesync_host';
export const LS_PEERS_KEY = 'bb2_vol2_livesync_peers_v1';
export const LS_RECENT_HOSTS_KEY = 'bb2_vol2_livesync_recent_hosts';
export const LS_AF_KEY = 'bb2_vol2_ls_autofollow_v1';

export const UNOVA_BADGES: ReadonlyArray<readonly [string, string, string]> = [
  ['Basic', 'Cheren', 'boss-cheren'],
  ['Toxic', 'Roxie', 'boss-roxie'],
  ['Insect', 'Burgh', 'boss-burgh'],
  ['Bolt', 'Elesa', 'boss-elesa'],
  ['Quake', 'Clay', 'boss-clay'],
  ['Jet', 'Skyla', 'boss-skyla'],
  ['Legend', 'Drayden', 'boss-drayden'],
  ['Wave', 'Marlon', 'boss-marlon'],
];

export const JOHTO_BADGES: ReadonlyArray<readonly [string, string, string]> = [
  ['Zephyr', 'Falkner', 'boss-falkner'],
  ['Hive', 'Bugsy', 'boss-bugsy'],
  ['Plain', 'Whitney', 'boss-whitney'],
  ['Fog', 'Morty', 'boss-morty'],
  ['Storm', 'Chuck', 'boss-chuck'],
  ['Mineral', 'Jasmine', 'boss-jasmine'],
  ['Glacier', 'Pryce', 'boss-pryce'],
  ['Rising', 'Clair', 'boss-clair'],
];

export const GEN_RANGES: ReadonlyArray<readonly [string, number, number]> = [
  ['Gen 1 · Kanto', 1, 151],
  ['Gen 2 · Johto', 152, 251],
  ['Gen 3 · Hoenn', 252, 386],
  ['Gen 4 · Sinnoh', 387, 493],
  ['Gen 5 · Unova', 494, 649],
  ['Gen 6 · Kalos', 650, 721],
  ['Gen 7 · Alola', 722, 809],
  ['Gen 8 · Galar/Hisui', 810, 905],
  ['Gen 9 · Paldea', 906, 1025],
];

export const SEASON_LABELS = ['🌸 Spring', '☀ Summer', '🍂 Autumn', '❄ Winter'];

export const ALL_PANELS: ReadonlyArray<ProfilePanelId> = [
  'header',
  'kpis',
  'party',
  'boxes',
  'zones',
  'trainers',
  'journal',
  'dashboard',
  'livingdex',
  'topbar',
];

export const PAGE_PANELS: Record<string, ReadonlyArray<ProfilePanelId>> = {
  sync: ['header', 'kpis'],
  profile: ['header', 'kpis', 'dashboard'],
  team: ['party', 'kpis'],
  boxes: ['boxes', 'livingdex', 'kpis'],
  zones: ['zones', 'kpis'],
  trainers: ['trainers', 'kpis'],
  journal: ['journal', 'kpis'],
  completion: ['kpis'],
};

export function getEl(id: string): HTMLElement | null {
  return document.getElementById(id);
}

export function getInputEl(id: string): HTMLInputElement | null {
  const el = document.getElementById(id);
  return isHtmlInputElement(el) ? el : null;
}

export function getSelectEl(id: string): HTMLSelectElement | null {
  const el = document.getElementById(id);
  return isHtmlElement(el) && el.tagName === 'SELECT' ? (el as HTMLSelectElement) : null;
}

export function getButtonEl(id: string): HTMLButtonElement | null {
  const el = document.getElementById(id);
  return isHtmlElement(el) && el.tagName === 'BUTTON' ? (el as HTMLButtonElement) : null;
}

export function getVideoEl(id: string): HTMLVideoElement | null {
  const el = document.getElementById(id);
  return isHtmlElement(el) && el.tagName === 'VIDEO' ? (el as HTMLVideoElement) : null;
}

export function getDialogEl(id: string): HTMLDialogElement | null {
  const el = document.getElementById(id);
  return isHtmlElement(el) && el.tagName === 'DIALOG' ? (el as HTMLDialogElement) : null;
}

export function getErrMessage(error: any, fallback = 'Unknown error'): string {
  if (typeof error === 'string' && error) {
    return error;
  }
  if (error && typeof error === 'object' && typeof error.message === 'string' && error.message) {
    return error.message;
  }
  return fallback;
}

export function safeDecodeURIComponent(raw: string): string {
  try {
    return decodeURIComponent(raw);
  } catch {
    return raw;
  }
}

export function cleanAbilityName(s: string | undefined): string {
  return s && s !== '--' ? s : '';
}

export function genderSymbol(g: number | undefined): string {
  if (g === 1) {
    return '♂';
  }
  if (g === 2) {
    return '♀';
  }
  return '';
}

export function closeUcSettingsDialog(): void {
  closeNativeDialog(getDialogEl('uc-cfg-modal'));
}

export function closeUcProfileDialog(): void {
  closeNativeDialog(getDialogEl('uc-profile-modal'));
}

export function ucSetGiftFilter(f: string): void {
  profileTabs.gifts = f;
  window.ucRenderGifts?.();
}

export function defaultLeaderboardMetric(e: any): [string | number, string] {
  return [e.dexCaught || 0, 'Dex Caught'];
}

export function fmtPlayHours(sec: number): string {
  if (!sec) {
    return ' - ';
  }
  const h = Math.floor(sec / 3600);
  const m = Math.floor((sec % 3600) / 60);
  return `${h}h ${String(m).padStart(2, '0')}m`;
}

export function setTextById(id: string, value: string): void {
  const el = document.getElementById(id);
  if (el) {
    el.textContent = value;
  }
}

export function toStatTuple(
  arr: ReadonlyArray<number> | undefined,
  fallback: number,
): [number, number, number, number, number, number] {
  if (Array.isArray(arr) && arr.length >= 6) {
    return [
      Number(arr[0] ?? fallback),
      Number(arr[1] ?? fallback),
      Number(arr[2] ?? fallback),
      Number(arr[3] ?? fallback),
      Number(arr[4] ?? fallback),
      Number(arr[5] ?? fallback),
    ];
  }
  return [fallback, fallback, fallback, fallback, fallback, fallback];
}

export function toggleCalcRollsDrawer(): void {
  const drawer = getEl('calc-rolls-drawer');
  const btn = getButtonEl('calc-rolls-toggle');
  if (!drawer) {
    return;
  }
  const open = drawer.hidden;
  drawer.hidden = !open;
  if (btn) {
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    btn.innerHTML = open
      ? '16 Rolls <span aria-hidden="true" class="ui-ic icon-[lucide--chevron-up] opacity-70"></span>'
      : '16 Rolls <span aria-hidden="true" class="ui-ic icon-[lucide--chevron-down] opacity-70"></span>';
  }
}

export function trainerTrackKey(tid: number): string {
  return (typeof window.trkKeyForTid === 'function' ? window.trkKeyForTid(tid) : null) || `tr:${tid}`;
}

export function wireSaveDrop(el: Element | null, onFile: (file: File) => Promise<void>): void {
  if (!el) {
    return;
  }
  el.addEventListener('dragenter', (e) => {
    e.preventDefault();
    el.classList.add('drag');
  });
  el.addEventListener('dragover', (e) => {
    const de = e as DragEvent;
    de.preventDefault();
    if (de.dataTransfer) {
      de.dataTransfer.dropEffect = 'copy';
    }
    el.classList.add('drag');
  });
  el.addEventListener('dragleave', (e) => {
    const de = e as DragEvent;
    if (isNode(de.relatedTarget) && el.contains(de.relatedTarget)) {
      return;
    }
    el.classList.remove('drag');
  });
  el.addEventListener('drop', (e) => {
    const de = e as DragEvent;
    de.preventDefault();
    de.stopPropagation();
    el.classList.remove('drag');
    const files = de.dataTransfer?.files ? [...de.dataTransfer.files] : [];
    if (files.length === 0) {
      return;
    }
    const saveFile = files.find((f) => /\.(sav|dsv|srm)$/i.test(f.name || ''));
    const otherFiles = files.filter((f) => f !== saveFile);
    if (saveFile) {
      void onFile(saveFile).then(() => {
        if (otherFiles.length > 0 && typeof window.__bb2HandleDroppedFiles === 'function') {
          window.__bb2HandleDroppedFiles(otherFiles);
        }
      });
      return;
    }
    if (
      files.some((f) => /\.(nds|dsi|srl|vcdiff|xdelta|delta|patch|gz)$/i.test(f.name || '')) &&
      typeof window.__bb2HandleDroppedFiles === 'function'
    ) {
      window.__bb2HandleDroppedFiles(files);
      return;
    }
    if (files[0]) {
      void onFile(files[0]);
    }
  });
}

export function readTrainerGuideOrder(): Array<number> {
  try {
    return Array.isArray(__TRAINER_GUIDE_ORDER__) ? [...__TRAINER_GUIDE_ORDER__] : [];
  } catch {
    return [];
  }
}

export const TRAINER_GUIDE_RANKS = trainerGuideRankMap(readTrainerGuideOrder());

let _jsQrPromise: Promise<void> | null = null;
export function __loadJsQr(): Promise<void> {
  if (typeof window.jsQR === 'function') {
    return Promise.resolve();
  }
  if (!_jsQrPromise) {
    _jsQrPromise = (async () => {
      try {
        const m = await import('jsqr');
        window.jsQR = (m.default || m) as JsQrFn;
      } catch (error) {
        _jsQrPromise = null;
        throw error;
      }
    })();
  }
  return _jsQrPromise;
}

export function popcount(n: number): number {
  let c = 0;
  let x = n | 0;
  while (x) {
    x &= x - 1;
    c++;
  }
  return c;
}

export function parseHexBitmap(hex: string | null | undefined, startId: number, maxBits: number): Array<number> {
  const out: Array<number> = [];
  if (!hex || typeof hex !== 'string') {
    return out;
  }
  const len = Math.min(hex.length >>> 1, Math.ceil(maxBits / 8));
  for (let bi = 0; bi < len; bi++) {
    const byte = Number.parseInt(hex.slice(bi * 2, bi * 2 + 2), 16);
    if (!byte) {
      continue;
    }
    for (let b = 0; b < 8; b++) {
      if (byte & (1 << b)) {
        const id = startId + bi * 8 + b;
        if (id <= startId + maxBits) {
          out.push(id);
        }
      }
    }
  }
  return out;
}

export function createComboBoxFactory(
  deps: ProfileEngineDeps,
): (host: HTMLElement | null, opts: ComboOptions) => ComboHandle | null {
  const { DEX, DEX_BY_I, MON_IMG, MOVES, TYPES, esc, tpill, catImg, getTrainerMons, getScaledMon } = deps;

  let _comboSpeciesCache: Array<ComboItem> | null = null;
  let _comboSpeciesLen = -1;
  function _getComboSpecies(): Array<ComboItem> {
    if (_comboSpeciesCache && _comboSpeciesLen === DEX.length) {
      return _comboSpeciesCache;
    }
    _comboSpeciesLen = DEX.length;
    _comboSpeciesCache = DEX.map((p) => ({
      val: String(p.i),
      label: p.n,
      num: `#${String(p.d).padStart(3, '0')}`,
      slug: p.s,
      types: p.t || [],
      search:
        `${p.n} #${p.d} ${String(p.d).padStart(3, '0')} ${(p.t || []).map((ti) => TYPES[ti] || '').join(' ')}`.toLowerCase(),
    }));
    return _comboSpeciesCache;
  }

  let _comboMovesCache: Array<ComboItem> | null = null;
  function _getComboMoves(): Array<ComboItem> {
    if (_comboMovesCache) {
      return _comboMovesCache;
    }
    const items: Array<ComboItem> = [];
    for (const [mid, mv] of Object.entries(MOVES)) {
      if (!mv || mv[3] <= 0) {
        continue;
      }
      items.push({
        val: String(mid),
        label: mv[0],
        type: mv[1],
        cat: mv[2],
        bp: mv[3],
        search: `${mv[0]} ${TYPES[mv[1]] || ''} ${mv[2] === 1 ? 'physical' : 'special'}`.toLowerCase(),
      });
    }
    items.sort((a, b) => a.label.localeCompare(b.label));
    _comboMovesCache = items;
    return _comboMovesCache;
  }

  let _comboBossCache: Array<ComboItem> | null = null;
  let bossDifficulty = '';
  function _getComboBosses(): Array<ComboItem> {
    const rawDiff = document.documentElement.dataset['diff'];
    const diff: CapDifficulty = rawDiff === 'easy' || rawDiff === 'challenge' ? rawDiff : 'normal';
    if (_comboBossCache && bossDifficulty === diff) {
      return _comboBossCache;
    }
    const rawMap = typeof getTrainerMons === 'function' ? getTrainerMons() || {} : {};
    const list: Array<ComboItem> = [];
    for (const [k, raw] of Object.entries(rawMap)) {
      if (raw?.i === null || raw?.i === undefined) {
        continue;
      }
      const p = DEX_BY_I[raw.i];
      if (!p) {
        continue;
      }
      const trNm = raw.tr || k.split(':')[0] || 'Trainer';
      const stages = trainerStages(Number(raw.tid), diff);
      for (const stage of stages.length ? stages : [null]) {
        const scaled = getScaledMon(raw, diff, stage?.id);
        list.push({
          val: stage ? k + '@' + stage.id : k,
          label: `${trNm} - ${p.n}${stage ? ' · ' + stage.label : ''}`,
          sub: `Lv ${scaled.lv || '?'}${scaled.it ? ' · ' + scaled.it : ''}`,
          slug: p.s,
          types: p.t || [],
          search: `${trNm} ${p.n} ${scaled.it || ''} ${raw.ab || ''} ${raw.md || ''}`.toLowerCase(),
        });
      }
    }
    bossDifficulty = diff;
    _comboBossCache = list;
    return list;
  }

  let _activeComboClose: (() => void) | null = null;
  let _comboSeq = 0;
  document.addEventListener('mousedown', (e) => {
    if (_activeComboClose && !(isElement(e.target) && e.target.closest('.pf-combo'))) {
      _activeComboClose();
    }
  });

  function comboSpriteFor(it: ComboItem | null): string {
    return it?.slug ? MON_IMG[it.slug] || '' : '';
  }

  return function pfMountCombo(host: HTMLElement | null, opts: ComboOptions): ComboHandle | null {
    if (!host) {
      return null;
    }
    const mode = opts.mode || 'species';
    const placeholder = opts.placeholder || host.dataset['placeholder'] || 'Search…';
    const ariaLabel = opts.ariaLabel || host.dataset['ariaLabel'] || placeholder;
    const clearOnSelect = Boolean(opts.clearOnSelect);
    const allowEmpty = Boolean(opts.allowEmpty);
    let curVal = opts.value === null || opts.value === undefined ? '' : String(opts.value);
    const comboUid = `pf-combo-${++_comboSeq}`;
    const listId = `${comboUid}-list`;

    const getItems = (): Array<ComboItem> => {
      if (mode === 'move') {
        return _getComboMoves();
      }
      if (mode === 'boss') {
        return _getComboBosses();
      }
      return _getComboSpecies();
    };
    const findItem = (v: string): ComboItem | null => getItems().find((it) => it.val === String(v)) || null;

    host.classList.add('pf-combo');
    host.innerHTML =
      `<div class="pf-combo-ctrl flex items-center gap-[5px] h-7 min-h-7 py-0 px-[7px] rounded-[7px] [border:1px_solid_#cbd5e1] bg-white box-border [transition:border-color_.14s,_box-shadow_.14s]">` +
      `<span class="pf-combo-lead" aria-hidden="true"></span>` +
      `<input type="text" class="pf-combo-inp" placeholder="${esc(placeholder)}" aria-label="${esc(ariaLabel)}" autocomplete="off" spellcheck="false" role="combobox" aria-expanded="false" aria-autocomplete="list" aria-controls="${listId}">${
        allowEmpty
          ? `<button type="button" class="pf-combo-clr" title="Clear" aria-label="Clear selection" hidden>×</button>`
          : ''
      }<span class="pf-combo-chev icon-[lucide--chevron-down] size-3.5 shrink-0 pointer-events-none" aria-hidden="true"></span>` +
      `</div>` +
      `<div class="pf-combo-pop" id="${listId}" role="listbox" aria-label="${esc(ariaLabel)}" hidden></div>`;

    const lead = host.querySelector<HTMLElement>('.pf-combo-lead');
    const inp = host.querySelector<HTMLInputElement>('.pf-combo-inp');
    const clrBtn = host.querySelector<HTMLButtonElement>('.pf-combo-clr');
    const pop = host.querySelector<HTMLElement>('.pf-combo-pop');
    if (!lead || !inp || !pop) {
      return null;
    }

    let isOpen = false;
    let hiIdx = 0;
    let filtered: Array<ComboItem> = [];

    const syncActiveOption = (scrollIntoView: boolean): void => {
      const optEls = pop.querySelectorAll<HTMLElement>('.pf-combo-opt');
      let activeId = '';
      optEls.forEach((el, i) => {
        const isHi = i === hiIdx;
        el.classList.toggle('is-hi', isHi);
        if (isHi) {
          activeId = el.id;
          if (scrollIntoView) {
            el.scrollIntoView({ block: 'nearest' });
          }
        }
      });
      if (activeId) {
        inp.setAttribute('aria-activedescendant', activeId);
      } else {
        inp.removeAttribute('aria-activedescendant');
      }
    };

    const syncDisplay = (): void => {
      const it = findItem(curVal);
      if (it && !clearOnSelect) {
        inp.value = mode === 'species' ? `${it.num || ''} ${it.label}` : it.label;
        if (mode === 'species' || mode === 'boss') {
          const spr = comboSpriteFor(it);
          lead.innerHTML = spr
            ? `<img class="pf-combo-spr w-5 h-5 object-contain [image-rendering:pixelated] block" src="${spr}" alt="">`
            : '';
        } else {
          lead.innerHTML = tpill(it.type ?? 0);
        }
        lead.hidden = !lead.innerHTML;
      } else {
        inp.value = '';
        lead.innerHTML = `<svg class="ui-ic" aria-hidden="true"><use href="#ic-search"/></svg>`;
        lead.hidden = false;
      }
      if (clrBtn) {
        clrBtn.hidden = !curVal || clearOnSelect;
      }
    };

    const close = (): void => {
      if (!isOpen) {
        return;
      }
      isOpen = false;
      pop.hidden = true;
      inp.setAttribute('aria-expanded', 'false');
      inp.removeAttribute('aria-activedescendant');
      if (_activeComboClose === close) {
        _activeComboClose = null;
      }
      syncDisplay();
    };

    const renderList = (query: string): void => {
      const q = (query || '').trim().toLowerCase();
      const all = getItems();
      if (q) {
        const starts: Array<ComboItem> = [];
        const contains: Array<ComboItem> = [];
        for (const it of all) {
          if (it.label.toLowerCase().startsWith(q) || it.num?.includes(q)) {
            starts.push(it);
          } else if (it.search.includes(q)) {
            contains.push(it);
          }
          if (starts.length + contains.length >= 60) {
            break;
          }
        }
        filtered = starts.concat(contains).slice(0, 42);
      } else {
        filtered = all.slice(0, 42);
      }
      hiIdx = 0;
      if (filtered.length === 0) {
        pop.innerHTML = `<div class="pf-combo-empty p-2.5 text-center text-[11px] text-slate-500">No matches for “${esc(query)}”</div>`;
        inp.removeAttribute('aria-activedescendant');
        return;
      }
      pop.innerHTML = filtered
        .map((it, idx) => {
          const optId = `${comboUid}-opt-${idx}`;
          const isSel = it.val === curVal;
          const activeCls = (idx === hiIdx ? ' is-hi' : '') + (isSel ? ' is-sel' : '');
          if (mode === 'move') {
            return (
              `<button type="button" id="${optId}" class="pf-combo-opt${activeCls}" data-cidx="${idx}" role="option" aria-selected="${isSel ? 'true' : 'false'}">` +
              `${tpill(it.type ?? 0)}<span class="pf-combo-nm flex-auto min-w-0 overflow-hidden text-ellipsis whitespace-nowrap flex flex-col">${esc(it.label)}</span>` +
              `<span class="pf-combo-meta inline-flex items-center gap-[5px] shrink-0 text-[10.5px] tabular-nums">${catImg(it.cat ?? 0)}<b>${it.bp ?? 0}</b></span>` +
              `</button>`
            );
          }
          const spr = comboSpriteFor(it);
          if (mode === 'boss') {
            return (
              `<button type="button" id="${optId}" class="pf-combo-opt${activeCls}" data-cidx="${idx}" role="option" aria-selected="${isSel ? 'true' : 'false'}">${
                spr
                  ? `<img class="pf-combo-opt-spr w-6 h-6 object-contain [image-rendering:pixelated] shrink-0" src="${spr}" alt="" loading="lazy">`
                  : ''
              }<span class="pf-combo-nm flex-auto min-w-0 overflow-hidden text-ellipsis whitespace-nowrap flex flex-col"><b>${esc(it.label)}</b><small>${esc(it.sub)}</small></span>` +
              `</button>`
            );
          }
          return (
            `<button type="button" id="${optId}" class="pf-combo-opt${activeCls}" data-cidx="${idx}" role="option" aria-selected="${isSel ? 'true' : 'false'}">${
              spr
                ? `<img class="pf-combo-opt-spr w-6 h-6 object-contain [image-rendering:pixelated] shrink-0" src="${spr}" alt="" loading="lazy">`
                : ''
            }<span class="pf-combo-num">${it.num || ''}</span>` +
            `<span class="pf-combo-nm flex-auto min-w-0 overflow-hidden text-ellipsis whitespace-nowrap flex flex-col">${esc(it.label)}</span>` +
            `<span class="pf-combo-types inline-flex gap-[3px] shrink-0">${(it.types || []).map(tpill).join('')}</span>` +
            `</button>`
          );
        })
        .join('');
      inp.setAttribute('aria-activedescendant', `${comboUid}-opt-${hiIdx}`);
    };

    const open = (initialQ?: string): void => {
      if (_activeComboClose && _activeComboClose !== close) {
        _activeComboClose();
      }
      isOpen = true;
      _activeComboClose = close;
      renderList(initialQ ?? '');
      pop.hidden = false;
      inp.setAttribute('aria-expanded', 'true');
    };

    const choose = (it: ComboItem | null | undefined): void => {
      if (!it) {
        return;
      }
      curVal = clearOnSelect ? '' : it.val;
      close();
      opts.onSelect?.(it.val, it);
    };

    inp.addEventListener('focus', () => {
      if (!isOpen) {
        inp.value = '';
        open('');
      }
    });
    inp.addEventListener('click', () => {
      if (!isOpen) {
        inp.value = '';
        open('');
      }
    });
    inp.addEventListener('input', () => {
      if (isOpen) {
        renderList(inp.value);
      } else {
        open(inp.value);
      }
    });
    inp.addEventListener('keydown', (e) => {
      if (!isOpen && (e.key === 'ArrowDown' || e.key === 'Enter')) {
        e.preventDefault();
        open('');
        return;
      }
      if (!isOpen) {
        return;
      }
      if (e.key === 'Escape') {
        e.preventDefault();
        close();
        inp.blur();
        return;
      }
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        if (filtered.length > 0) {
          hiIdx = (hiIdx + 1) % filtered.length;
          syncActiveOption(true);
        }
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        if (filtered.length > 0) {
          hiIdx = (hiIdx - 1 + filtered.length) % filtered.length;
          syncActiveOption(true);
        }
      } else if (e.key === 'Enter') {
        e.preventDefault();
        if (filtered[hiIdx]) {
          choose(filtered[hiIdx]);
        }
      }
    });

    pop.addEventListener('mousedown', (e) => {
      const btn = isElement(e.target) ? e.target.closest<HTMLElement>('.pf-combo-opt') : null;
      if (!btn) {
        return;
      }
      e.preventDefault();
      const idx = Number(btn.dataset['cidx']);
      if (filtered[idx]) {
        choose(filtered[idx]);
      }
    });

    if (clrBtn) {
      clrBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        curVal = '';
        close();
        opts.onSelect?.('', null);
      });
    }

    syncDisplay();
    return {
      setValue(v) {
        curVal = v === null || v === undefined ? '' : String(v);
        syncDisplay();
      },
      focus() {
        inp.focus();
      },
      close,
    };
  };
}
