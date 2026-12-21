// Trainer Profile, 3DS C-Gear LiveSync, Save Reader, Team Coverage, 40-Box PC,
// Gen 5 Damage Calculator, Shiny Hunt Tracker & Companion Suite coordinator.
// Loaded lazily when Trainer Profile / LiveSync is opened; domain logic lives under ./profile/.
import { Effect } from 'effect';
import { t } from './i18n';
import { appState } from './state.svelte';
import { closeNativeDialog, openNativeDialog } from './native-dialog';
import { extractMdnsHost, isLanTlsHost, isRfc1918Ipv4 } from './livesync-url';
import { TYPE_CHART } from './damage-calc';
import { updateLiveZone } from './live-location';
import { compareTrainerGuideRanks } from './trainer-guide-order';
import { initProfileEnhancements } from './profile-enhancements';
import {
  normBb2InternalSpecies as normBb2InternalSpeciesWithTable,
  normWireSpecies as normWireSpeciesWithTable,
  parseBb2Save as parseBb2SaveBuffer,
} from './profile';
import type { LiveBattleOpponent, LiveBattleState, ParsedMon, ParsedSave, StoredBox } from './profile';
import type { DexEntry } from './types';
import {
  ALL_PANELS,
  LS_AF_KEY,
  LS_HOST_KEY,
  PAGE_PANELS,
  PF_STORE_KEY,
  TRAINER_GUIDE_RANKS,
  createComboBoxFactory,
  getButtonEl,
  getEl,
  getInputEl,
  getSelectEl,
  safeDecodeURIComponent,
  wireSaveDrop,
} from './profile/dom-helpers';
import type {
  CalcController,
  CalcEnemySlot,
  ComboHandle,
  ComboItem,
  ComboOptions,
  JournalEntry,
  ManualPartyMon,
  PfNumberArrayKey,
  PfStringArrayKey,
  ProfileEngineDeps,
  ProfileEnhApi,
  ProfilePanelId,
  ProfileRuntimeCtx,
  ProfileState,
  SaveSyncController,
  ShinyHuntHistoryEntry,
  ShinyHuntState,
  ShinyVaultController,
  TeamBoxesController,
  TrainerDexController,
  UnovaLiveSyncController,
} from './profile/dom-helpers';
import { createSaveSyncController } from './profile/save-sync-controller';
import { createTeamBoxesController } from './profile/team-boxes-controller';
import { createCalcController } from './profile/calc-controller';
import { createTrainerDexController } from './profile/trainer-dex-controller';
import { createShinyVaultController } from './profile/shiny-vault-controller';
import { createUnovaLiveSyncController } from './profile/unova-livesync-controller';

export type {
  CalcEnemySlot,
  ComboHandle,
  ComboItem,
  ComboOptions,
  JournalEntry,
  LiveBattleOpponent,
  LiveBattleState,
  ManualPartyMon,
  ParsedMon,
  ParsedSave,
  ProfileEngineDeps,
  ProfileState,
  ShinyHuntHistoryEntry,
  ShinyHuntState,
  StoredBox,
};

function requireController<T>(ctrl: T | null, name: string): T {
  if (!ctrl) {
    throw new Error(`[BB2Profile] ${name} controller accessed before initialization`);
  }
  return ctrl;
}

function insertSortedCopy(
  arr: ReadonlyArray<number> | null | undefined,
  setRef: Set<number>,
  val: number,
): Array<number> {
  if (setRef.has(val)) {
    return arr ? [...arr] : [];
  }
  const out = arr ? [...arr] : [];
  let lo = 0;
  let hi = out.length;
  while (lo < hi) {
    const mid = (lo + hi) >>> 1;
    if ((out[mid] ?? 0) < val) {
      lo = mid + 1;
    } else {
      hi = mid;
    }
  }
  out.splice(lo, 0, val);
  return out;
}

function appendUniqueCopy<T>(arr: ReadonlyArray<T> | null | undefined, setRef: Set<T>, val: T): Array<T> {
  if (setRef.has(val)) {
    return arr ? [...arr] : [];
  }
  const out = arr ? [...arr] : [];
  out.push(val);
  return out;
}

function pfIsProfileVisible(): boolean {
  if (document.documentElement.dataset['view'] !== 'profile') {
    return false;
  }
  const viewEl = getEl('view-profile');
  return !viewEl || !viewEl.hidden;
}

function pfGetActiveToolPage(): string {
  const activeEl = document.querySelector<HTMLElement>('.pf-pane.active');
  const activePane = activeEl?.dataset['pfpane'];
  return appState?.activeToolPage || activePane || '';
}

let _initialized = false;

export function initProfileEngine(deps: ProfileEngineDeps): void {
  if (_initialized) {
    return;
  }
  _initialized = true;

  const {
    PF_DATA,
    DEX,
    DEX_BY_I,
    DEX_BY_DEXNUM,
    MON_IMG,
    MOVES,
    TYPES,
    TRK,
    esc,
    tpill,
    getTrainers,
    getTrainerMons,
    getShinyImg,
    openDexModal,
    showGuideToast,
  } = deps;

  // Fast Dex lookup indexes
  const DEX_BY_SF = new Map<string, DexEntry>();
  const DEX_BASE_BY_ID = new Map<number, DexEntry>();
  const ALT_FORM_CATS: Record<
    'alolan' | 'galarian' | 'hisuian' | 'paldean' | 'mega' | 'gmax' | 'other',
    Array<DexEntry>
  > = {
    alolan: [],
    galarian: [],
    hisuian: [],
    paldean: [],
    mega: [],
    gmax: [],
    other: [],
  };
  for (const p of DEX) {
    const formIdx = p.f ?? 0;
    DEX_BY_SF.set(`${p.d}-${formIdx}`, p);
    if (formIdx === 0 && !DEX_BASE_BY_ID.has(p.d)) {
      DEX_BASE_BY_ID.set(p.d, p);
    }
    if (formIdx > 0) {
      const nm = p.n || '';
      if (p.m) {
        if (/Mega G|G-Max|Gigantamax/i.test(nm)) {
          ALT_FORM_CATS.gmax.push(p);
        } else {
          ALT_FORM_CATS.mega.push(p);
        }
      } else if (/Alolan/i.test(nm)) {
        ALT_FORM_CATS.alolan.push(p);
      } else if (/Galarian/i.test(nm)) {
        ALT_FORM_CATS.galarian.push(p);
      } else if (/Hisuian/i.test(nm)) {
        ALT_FORM_CATS.hisuian.push(p);
      } else if (/Paldean/i.test(nm)) {
        ALT_FORM_CATS.paldean.push(p);
      } else {
        ALT_FORM_CATS.other.push(p);
      }
    }
  }

  function dexLookup(speciesId: number, formIdx?: number): DexEntry | null {
    return DEX_BY_SF.get(`${speciesId}-${formIdx || 0}`) || DEX_BASE_BY_ID.get(speciesId) || null;
  }

  // Persistent Profile State
  const PF: ProfileState = {
    source: null,
    trainer: null,
    tid: null,
    sid: null,
    gender: 0,
    playSeconds: 0,
    money: null,
    difficulty: null,
    starter: null,
    zoneId: null,
    season: null,
    unovaBadgeMask: 0,
    johtoBadgeMask: 0,
    firstLeague: false,
    johtoLeague: false,
    caughtIds: [],
    seenIds: [],
    shinySpeciesIds: [],
    ownedForms: [],
    ownedItemIds: [],
    trainerWins: [],
    activeFlags: [],
    workVars: {},
    grottoVisitedMask: 0,
    completedTradeIds: [],
    visitedZones: [],
    party: [],
    boxes: {},
    boxesTotal: 40,
    manualParty: [],
    journal: [],
    lastRawSaveB64: null,
  };

  let _lastRawSaveBytes: Uint8Array | null = null;
  let _lastRawSaveName = '';
  let _activeBattle: LiveBattleState | null = null;
  let _lsSessionSynced = 0;
  let _lsAutoFollow = (() => {
    try {
      const v = localStorage.getItem(LS_AF_KEY);
      return v === null ? true : v === '1';
    } catch {
      return true;
    }
  })();
  let _enh: ProfileEnhApi | null = null;

  let _flagSet = new Set<number>();
  let _trainerWinSet = new Set<number>();
  let _ownedItemSet = new Set<number>();
  let _ownedFormSet = new Set<string>();
  let _visitedZoneSet = new Set<number>();
  let _tradeSet = new Set<number>();
  let _caughtSet = new Set<number>();
  let _seenSet = new Set<number>();
  let _shinySet = new Set<number>();

  function pfRebuildIndexSets(): void {
    _flagSet = new Set(PF.activeFlags || []);
    _trainerWinSet = new Set(PF.trainerWins || []);
    _ownedItemSet = new Set(PF.ownedItemIds || []);
    _ownedFormSet = new Set(PF.ownedForms || []);
    _visitedZoneSet = new Set(PF.visitedZones || []);
    _tradeSet = new Set(PF.completedTradeIds || []);
    _caughtSet = new Set(PF.caughtIds || []);
    _seenSet = new Set(PF.seenIds || []);
    _shinySet = new Set(PF.shinySpeciesIds || []);
  }

  function pfAddUnique(arrKey: PfNumberArrayKey, setRef: Set<number>, val: number): boolean;
  function pfAddUnique(arrKey: PfStringArrayKey, setRef: Set<string>, val: string): boolean;
  function pfAddUnique(arrKey: PfNumberArrayKey | PfStringArrayKey, setRef: Set<any>, val: number | string): boolean {
    if (setRef.has(val)) {
      return false;
    }
    setRef.add(val);
    if (arrKey === 'ownedForms') {
      if (!Array.isArray(PF.ownedForms)) {
        PF.ownedForms = [String(val)];
        return true;
      }
      PF.ownedForms.push(String(val));
      return true;
    }
    if (!Array.isArray(PF[arrKey])) {
      PF[arrKey] = [Number(val)];
      return true;
    }
    PF[arrKey].push(Number(val));
    return true;
  }

  function pfAddSortedUnique(arrKey: PfNumberArrayKey, setRef: Set<number>, val: number): boolean {
    if (setRef.has(val)) {
      return false;
    }
    setRef.add(val);
    if (!Array.isArray(PF[arrKey])) {
      PF[arrKey] = [];
    }
    const arr = PF[arrKey];
    let lo = 0;
    let hi = arr.length;
    while (lo < hi) {
      const mid = (lo + hi) >>> 1;
      if ((arr[mid] ?? 0) < val) {
        lo = mid + 1;
      } else {
        hi = mid;
      }
    }
    arr.splice(lo, 0, val);
    return true;
  }

  function pfToast(msg: string, kind?: string): void {
    if (typeof showGuideToast === 'function') {
      showGuideToast(msg, kind || 'ok');
    }
  }

  const PF_SAVE_DEBOUNCE_MS = 400;
  let _pfSaveTimer: ReturnType<typeof setTimeout> | null = null;
  let _pfSavePending = false;
  let _pfQuotaWarned = false;

  function loadPfState(): void {
    try {
      const s = localStorage.getItem(PF_STORE_KEY);
      if (s) {
        const parsed = JSON.parse(s);
        if (parsed && typeof parsed === 'object') {
          Object.assign(PF, parsed);
          if (PF.source !== 'save' && PF.source !== 'livesync') {
            PF.source = null;
          }
        }
      }
    } catch (error) {
      Effect.runSync(Effect.logWarning('[BB2Profile] Failed to load saved profile state', error));
    }
    pfRebuildIndexSets();
    if (PF.zoneId !== null && PF.zoneId !== undefined) {
      const zEntry = (PF_DATA.zones || {})[String(PF.zoneId)];
      updateLiveZone({
        zoneId: PF.zoneId,
        zoneName: zEntry?.[0] || `Zone #${PF.zoneId}`,
        zoneAnchor: zEntry?.[1] || '',
        source: PF.source === 'livesync' ? 'livesync' : 'save',
        connected: false,
      });
    }
  }

  function _writePfStateNow(): void {
    if (_pfSaveTimer) {
      clearTimeout(_pfSaveTimer);
      _pfSaveTimer = null;
    }
    _pfSavePending = false;
    try {
      const slim = Object.assign({}, PF, { lastRawSaveB64: null });
      localStorage.setItem(PF_STORE_KEY, JSON.stringify(slim));
      _pfQuotaWarned = false;
    } catch (error: any) {
      const isQuota =
        error?.name === 'QuotaExceededError' ||
        error?.name === 'NS_ERROR_DOM_QUOTA_REACHED' ||
        error?.code === 22 ||
        error?.code === 1014;
      Effect.runSync(Effect.logWarning('[BB2Profile] Failed to persist profile state', error));
      if (isQuota && !_pfQuotaWarned) {
        _pfQuotaWarned = true;
        pfToast('Browser storage is full - Profile changes could not be saved locally.', 'warn');
      }
    }
  }

  function flushPfState(): void {
    if (_pfSavePending || _pfSaveTimer) {
      _writePfStateNow();
    }
  }

  function cancelPendingPfSave(): void {
    if (_pfSaveTimer) {
      clearTimeout(_pfSaveTimer);
      _pfSaveTimer = null;
    }
    _pfSavePending = false;
  }

  function savePfState(opts?: { immediate?: boolean }): void {
    if (opts && opts.immediate) {
      _writePfStateNow();
      return;
    }
    _pfSavePending = true;
    if (_pfSaveTimer) {
      clearTimeout(_pfSaveTimer);
    }
    _pfSaveTimer = setTimeout(_writePfStateNow, PF_SAVE_DEBOUNCE_MS);
  }

  loadPfState();

  // Lazy Dirty-Panel Rendering
  const _dirtyPanels = new Set<ProfilePanelId>();
  const _renderedPanels = new Set<ProfilePanelId>();
  let _lastRenderedDiff = '';
  let _lastRenderedStarter = '';
  let _profileVisObserver: MutationObserver | null = null;

  function pfMarkDirty(...panels: Array<ProfilePanelId>): void {
    for (const panel of panels) {
      if (panel) {
        _dirtyPanels.add(panel);
      }
    }
  }

  function pfClearDirtyPanel(panel: ProfilePanelId): void {
    _dirtyPanels.delete(panel);
  }

  // Late-bound domain controllers
  let syncCtrl: SaveSyncController | null = null;
  let teamCtrl: TeamBoxesController | null = null;
  let calcCtrl: CalcController | null = null;
  let trainerDexCtrl: TrainerDexController | null = null;
  let shinyVaultCtrl: ShinyVaultController | null = null;
  let liveSyncCtrl: UnovaLiveSyncController | null = null;

  function pfFlushTopbarOnly(): void {
    document.documentElement.toggleAttribute('data-has-trainer', Boolean(PF.source));
    if (_enh) {
      _enh.notifyTopbarSummary();
    }
    teamCtrl?.pfUpdateLiveBar();
    teamCtrl?.pfSyncTopDot();
    _dirtyPanels.delete('topbar');
    _renderedPanels.add('topbar');
  }

  function pfRenderPanel(panel: ProfilePanelId): void {
    switch (panel) {
      case 'topbar': {
        pfFlushTopbarOnly();
        return;
      }
      case 'header': {
        teamCtrl?.pfRenderHeaderCard();
        break;
      }
      case 'kpis': {
        teamCtrl?.pfRenderKpis();
        break;
      }
      case 'party': {
        teamCtrl?.pfRenderParty();
        break;
      }
      case 'boxes': {
        window.pfRenderBoxes?.();
        break;
      }
      case 'zones': {
        window.pfRenderZoneRecs?.();
        break;
      }
      case 'trainers': {
        if (typeof window.pfRenderTrainerDex === 'function') {
          window.pfRenderTrainerDex();
        }
        break;
      }
      case 'journal': {
        teamCtrl?.pfRenderJournal();
        break;
      }
      case 'dashboard': {
        if (_enh) {
          _enh.renderDashboard();
        }
        break;
      }
      case 'livingdex': {
        if (_enh) {
          _enh.renderLivingDexPanel();
        }
        break;
      }
    }
    _dirtyPanels.delete(panel);
    _renderedPanels.add(panel);
  }

  function pfFlushDirtyPanels(forceAll = false, pageOverride: string | null = null): void {
    if (_dirtyPanels.size === 0) {
      return;
    }
    if (_dirtyPanels.has('topbar')) {
      pfFlushTopbarOnly();
    }
    if (_dirtyPanels.has('kpis')) {
      const gm = getEl('guide-modal');
      if (gm && gm.classList.contains('is-open') && gm.dataset['mtype'] === 'tracker') {
        pfRenderPanel('kpis');
      }
    }
    if (!forceAll && !pfIsProfileVisible()) {
      return;
    }
    const panelsToFlush = forceAll
      ? [..._dirtyPanels]
      : (PAGE_PANELS[pageOverride || pfGetActiveToolPage()] || []).filter((p) => _dirtyPanels.has(p));
    for (const panel of panelsToFlush) {
      pfRenderPanel(panel);
    }
  }

  function pfSetupProfileVisibilityObserver(): void {
    if (_profileVisObserver || typeof MutationObserver === 'undefined') {
      return;
    }
    const viewEl = getEl('view-profile');
    if (!viewEl) {
      return;
    }
    _profileVisObserver = new MutationObserver(() => {
      if (!viewEl.hidden && pfIsProfileVisible()) {
        pfFlushDirtyPanels();
      }
    });
    _profileVisObserver.observe(viewEl, { attributes: true, attributeFilter: ['hidden'] });
  }

  function addJournal(icon: string, text: string): void {
    const now = new Date();
    const ts = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    PF.journal.unshift({ ts, icon, text });
    if (PF.journal.length > 80) {
      PF.journal.length = 80;
    }
    savePfState();
    pfMarkDirty('journal');
    pfFlushDirtyPanels();
  }

  function normBb2InternalSpecies(raw: number | string | null | undefined): number {
    return normBb2InternalSpeciesWithTable(raw, PF_DATA.sidToNat);
  }
  function normWireSpecies(raw: number | string | null | undefined): number {
    return normWireSpeciesWithTable(raw, PF_DATA.sidToNat);
  }
  function parseBb2Save(buf: ArrayBuffer | Uint8Array): ParsedSave {
    return parseBb2SaveBuffer(buf, {
      sidToNat: PF_DATA.sidToNat,
      megaStones: PF_DATA.megaStones,
      saveSizeError: t('error.saveSize'),
      dexBlockError: t('error.dexBlock'),
    });
  }

  const pfMountCombo = createComboBoxFactory(deps);

  // Shared runtime context passed to every domain controller
  const ctx: ProfileRuntimeCtx = {
    deps,
    dexBySf: DEX_BY_SF,
    dexBaseById: DEX_BASE_BY_ID,
    altFormCats: ALT_FORM_CATS,
    dexLookup,
    pf: PF,
    indexSets: {
      get flags() {
        return _flagSet;
      },
      get trainerWins() {
        return _trainerWinSet;
      },
      get ownedItems() {
        return _ownedItemSet;
      },
      get ownedForms() {
        return _ownedFormSet;
      },
      get visitedZones() {
        return _visitedZoneSet;
      },
      get trades() {
        return _tradeSet;
      },
      get caught() {
        return _caughtSet;
      },
      get seen() {
        return _seenSet;
      },
      get shiny() {
        return _shinySet;
      },
    },
    getLastRawSaveBytes: () => _lastRawSaveBytes,
    setLastRawSaveBytes: (bytes) => {
      _lastRawSaveBytes = bytes;
    },
    getLastRawSaveName: () => _lastRawSaveName,
    setLastRawSaveName: (name) => {
      _lastRawSaveName = name;
    },
    getActiveBattle: () => _activeBattle,
    setActiveBattle: (battle) => {
      _activeBattle = battle;
    },
    getLsSessionSynced: () => _lsSessionSynced,
    addLsSessionSynced: (delta) => {
      _lsSessionSynced += delta;
    },
    getLsAutoFollow: () => _lsAutoFollow,
    setLsAutoFollow: (on) => {
      _lsAutoFollow = on;
    },
    getEnh: () => _enh,
    pfRebuildIndexSets,
    pfAddUnique,
    pfAddSortedUnique,
    insertSortedCopy,
    appendUniqueCopy,
    savePfState,
    flushPfState,
    cancelPendingPfSave,
    pfIsProfileVisible,
    pfGetActiveToolPage,
    pfMarkDirty,
    pfClearDirtyPanel,
    pfFlushDirtyPanels,
    addJournal,
    pfToast,
    normBb2InternalSpecies,
    normWireSpecies,
    parseBb2Save,
    pfMountCombo,
    openDialog: openNativeDialog,
    closeDialog: closeNativeDialog,
    compareTrainerDexRows: (a, b) => compareTrainerGuideRanks(a.tid, b.tid, TRAINER_GUIDE_RANKS),
    get sync() {
      return requireController(syncCtrl, 'save-sync');
    },
    get team() {
      return requireController(teamCtrl, 'team-boxes');
    },
    get calc() {
      return requireController(calcCtrl, 'calc');
    },
    get trainerDex() {
      return requireController(trainerDexCtrl, 'trainer-dex');
    },
    get shinyVault() {
      return requireController(shinyVaultCtrl, 'shiny-vault');
    },
    get liveSync() {
      return requireController(liveSyncCtrl, 'unova-livesync');
    },
  };

  // Instantiate domain controllers
  syncCtrl = createSaveSyncController(ctx);
  liveSyncCtrl = createUnovaLiveSyncController(ctx);
  teamCtrl = createTeamBoxesController(ctx);
  calcCtrl = createCalcController(ctx);
  shinyVaultCtrl = createShinyVaultController(ctx);
  trainerDexCtrl = createTrainerDexController(ctx);

  // Lifecycle listeners
  window.addEventListener('pagehide', () => {
    ctx.liveSync.lsFlushBurst();
    flushPfState();
  });
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden') {
      ctx.liveSync.onVisibilityHidden();
      ctx.shinyVault.onVisibilityHidden();
      ctx.liveSync.lsFlushBurst();
      flushPfState();
    } else {
      ctx.shinyVault.onVisibilityVisible();
    }
  });

  // Navigation belongs to the guide router. Only refresh the selected tool here.
  window.refreshToolPage = function refreshToolPage(resolved?: string): void {
    const page = resolved || '';
    const curDiff = document.documentElement.dataset['diff'] || 'normal';
    const curStarter = document.documentElement.dataset['starter'] || 'none';
    if (curDiff !== _lastRenderedDiff || curStarter !== _lastRenderedStarter) {
      _lastRenderedDiff = curDiff;
      _lastRenderedStarter = curStarter;
      pfMarkDirty('header', 'dashboard');
    }

    const pagePanels = PAGE_PANELS[page];
    if (pagePanels) {
      for (const panel of pagePanels) {
        if (!_renderedPanels.has(panel)) {
          _dirtyPanels.add(panel);
        }
      }
      pfFlushDirtyPanels(false, page);
    }

    if (page === 'unova') {
      ctx.liveSync.unova.refreshUnovaTab();
    } else if (page === 'calc') {
      ctx.calc.applySmartDefaultCalcAttacker();
      ctx.calc.calcRenderBoth();
    } else if (page === 'shiny') {
      ctx.shinyVault.shRender();
      if (_enh) {
        _enh.renderShinyPro();
      }
    } else if (page === 'compare') {
      window.pfRenderCompare?.();
    } else if (page === 'vault') {
      void ctx.shinyVault.pfRenderBackups();
      ctx.shinyVault.pfSyncMemoryLinkUi();
    } else if (page === 'completion') {
      const onCompletion =
        typeof location !== 'undefined' &&
        (location.pathname === '/tools/completion' || location.pathname.endsWith('/tools/completion'));
      if (onCompletion && typeof window.openTrackerModal === 'function') {
        window.openTrackerModal();
      }
    }
  };

  function pfRenderAll(forceAll = false): void {
    pfMarkDirty(...ALL_PANELS);
    pfFlushDirtyPanels(Boolean(forceAll));
  }
  window.pfRenderAll = pfRenderAll;

  function initProfileSuite(): void {
    // Populate Box Type filter
    const boxTypeSel = getSelectEl('pf-box-type');
    if (boxTypeSel) {
      boxTypeSel.innerHTML = `<option value="-1">All Types</option>${TYPES.map(
        (typeName, ti) => `<option value="${ti}">${esc(typeName)}</option>`,
      ).join('')}`;
    }

    // Mount Searchable Comboboxes (Team Planner, Shiny Target, Comparator ×3)
    ctx.team.mountPlannerCombo();
    ctx.shinyVault.mountShinyControls();
    ctx.trainerDex.mountCompareCombos();

    // Only reveal File Auto-Sync button on browsers supporting File System Access API (Chrome/Edge)
    const autoSyncBtn = getButtonEl('pf-autosync-btn');
    if (autoSyncBtn) {
      autoSyncBtn.hidden = typeof window.showOpenFilePicker !== 'function';
    }

    // Drag & Drop for Save File Import (zero child-boundary flicker + cross-file routing)
    wireSaveDrop(getEl('pf-dropzone'), async (f) => {
      await ctx.team.pfImportSaveBytes(new Uint8Array(await f.arrayBuffer()), f.name);
    });
    wireSaveDrop(document.querySelector('.uc-cs-upload'), async (f) => {
      const bytes = new Uint8Array(await f.arrayBuffer());
      await ctx.team.pfImportSaveBytes(bytes, f.name);
      await ctx.liveSync.unova.ucUploadSaveBytes(bytes, f.name.replace(/\.(sav|dsv|srm)$/i, ''));
    });
    const mlFileIn = getEl('ml-file-in');
    const mlCard = mlFileIn ? mlFileIn.closest('.pf-card') : null;
    wireSaveDrop(mlCard, async (f) => {
      if (typeof window.pfInspectMemoryLink === 'function') {
        await window.pfInspectMemoryLink({ files: [f], value: '' });
      }
    });

    // Restore saved LiveSync host & auto-connect if injected by 3DS, URL params, or same-Wi-Fi LAN discovery
    const savedHost = (() => {
      try {
        return localStorage.getItem(LS_HOST_KEY) || '';
      } catch {
        return '';
      }
    })();
    const inp = getInputEl('ls-host-input');
    const msgEl = getEl('ls-msg');
    if (msgEl) {
      msgEl.textContent = ctx.liveSync.lsDefaultIdleMsg();
    }
    if (inp) {
      if (savedHost) {
        inp.value = savedHost;
      } else if (ctx.liveSync.lsIsHttpsPage()) {
        inp.value = 'pokebw.local';
      }
    }
    const spLs = new URLSearchParams(location.search);
    const hashStr = location.hash || '';
    const hLanTls = /(?:lanWssUrl|lanWss|wss)=([^&]+)/i.exec(hashStr);
    const hCloud = /(?:cloudWs|cloud|token)=([^&]+)/i.exec(hashStr);
    const hLan = /(?:livesync|sync|host)=([^&]+)/i.exec(hashStr);
    const qsLanTls =
      spLs.get('lanWssUrl') ||
      spLs.get('lanWss') ||
      spLs.get('wss') ||
      (hLanTls?.[1] ? safeDecodeURIComponent(hLanTls[1]) : '');
    const qsCloud =
      spLs.get('cloudWs') ||
      spLs.get('cloud') ||
      spLs.get('token') ||
      (hCloud?.[1] ? safeDecodeURIComponent(hCloud[1]) : '');
    const qsLan =
      spLs.get('livesync') ||
      spLs.get('sync') ||
      spLs.get('host') ||
      (hLan?.[1] ? safeDecodeURIComponent(hLan[1]) : '');
    const qsLs = ctx.liveSync.lsIsHttpsPage() ? qsLanTls || qsCloud || qsLan : qsLan || qsLanTls || qsCloud;
    if (window.POKEBW_LIVESYNC_WS) {
      ctx.liveSync.lsConnect(window.POKEBW_LIVESYNC_WS);
    } else if (qsLs) {
      const parsed = ctx.liveSync.lsParseQrPayload(qsLs) || qsLs;
      ctx.liveSync.lsConnect(parsed);
    } else if (ctx.liveSync.lsIsHttpsPage()) {
      const savedMdns = extractMdnsHost(savedHost);
      const savedCleanHost = savedHost
        .replace(/^[a-z]+:\/\//i, '')
        .replace(/\/.*$/, '')
        .replace(/:\d+$/, '');
      const allowPassiveDiscover =
        !savedHost || Boolean(savedMdns) || isRfc1918Ipv4(savedCleanHost) || isLanTlsHost(savedCleanHost);
      if (allowPassiveDiscover) {
        void ctx.liveSync.lsPassiveAutoDiscover(savedMdns || 'pokebw.local', savedHost || 'pokebw.local');
      }
    }

    if (
      PF.season !== null &&
      PF.season !== undefined &&
      PF.season >= 0 &&
      PF.season <= 3 &&
      typeof window.setGuideSeason === 'function'
    ) {
      window.setGuideSeason(PF.season);
    }
    ctx.sync.pfSyncAutoFollowUi();
    ctx.team.pfUpdateLiveBar();
    ctx.liveSync.unova.ucSyncCfgUi();
    _enh = initProfileEnhancements({
      getPF: () => PF,
      getSH: () => ctx.shinyVault.getSh(),
      saveSH: () => ctx.shinyVault.saveSh(),
      shStep: (d) => window.shStep?.(d),
      shRender: () => ctx.shinyVault.shRender(),
      setShinyTargetCombo: (pidx) => ctx.shinyVault.setShinyTargetCombo(pidx),
      getLastSaveBytes: () => _lastRawSaveBytes,
      getLastSaveName: () => _lastRawSaveName,
      getActiveParty: () => ctx.team.pfActiveParty(),
      getMergedCaughtSet: () => ctx.team.pfGetMergedCaughtSet(),
      dexLookup,
      normSid: normBb2InternalSpecies,
      PF_DATA,
      DEX,
      DEX_BY_I,
      DEX_BY_DEXNUM,
      MOVES,
      TYPES,
      TYPE_EFF: TYPE_CHART.map((row) => [...row]),
      MON_IMG,
      getShinyImg: (s) => (typeof getShinyImg === 'function' ? getShinyImg(s) : MON_IMG[s]) || '',
      getTrainers,
      getTrainerMons,
      TRK,
      esc,
      tpill,
      openDexModal,
      pfToast,
      onLoadEnemyTeam: (label, slots) => {
        ctx.calc.calcLoadEnemyTeam(label, slots, 0);
      },
    });
    pfSetupProfileVisibilityObserver();
    _lastRenderedDiff = document.documentElement.dataset['diff'] || 'normal';
    _lastRenderedStarter = document.documentElement.dataset['starter'] || 'none';
    pfMarkDirty(...ALL_PANELS);
    pfFlushDirtyPanels();
    if (pfIsProfileVisible()) {
      const curPage = pfGetActiveToolPage();
      if (curPage === 'shiny') {
        ctx.shinyVault.shRender();
        if (_enh) {
          _enh.renderShinyPro();
        }
      } else if (curPage === 'compare') {
        window.pfRenderCompare?.();
      } else if (curPage === 'vault') {
        void ctx.shinyVault.pfRenderBackups();
        ctx.shinyVault.pfSyncMemoryLinkUi();
      }
    }
  }

  initProfileSuite();

  window.BB2Profile = {
    getState: () => PF,
    getProgressBreakdown: () => ctx.team.pfGetProgressBreakdown(),
    clearSyncedData: (opts) => ctx.team.pfResetSyncedData(opts),
    parseSave: parseBb2Save,
    importSaveBytes: (bytes, fileName) => ctx.team.pfImportSaveBytes(bytes, fileName),
    connectLiveSync: (hostOverride) => ctx.liveSync.lsConnect(hostOverride),
    discoverLan: (preferredMdns) => ctx.liveSync.lsDiscoverLanDevice(preferredMdns),
    resolveWsUrl: (raw) => ctx.liveSync.lsWsUrl(raw),
    handleLiveMsg: (msg) => {
      ctx.liveSync.lsHandleMessage({ data: typeof msg === 'string' ? msg : JSON.stringify(msg) });
    },
    onProfileShown: () => pfFlushDirtyPanels(),
    flushDirtyPanels: pfFlushDirtyPanels,
    flushState: () => {
      ctx.liveSync.lsFlushBurst();
      flushPfState();
    },
    openLiveBattleModal: window.pfOpenLiveBattleModal,
    setSeason: (s) => (typeof window.setGuideSeason === 'function' ? window.setGuideSeason(s) : false),
    parseQrPayload: (raw) => ctx.liveSync.lsParseQrPayload(raw),
    decodeQrImageFile: (file) => ctx.liveSync.lsDecodeQrImageFile(file),
    unovaConnect: {
      getConfig: () => ctx.liveSync.unova.getConfig(),
      checkHealth: () => ctx.liveSync.unova.ucCheckHealth(),
      loadLeaderboard: window.ucLoadLeaderboard,
      loadCloudSaves: window.ucLoadCloudSaves,
      loadGifts: window.ucLoadGifts,
      loadGts: window.ucLoadGts,
      setSubTab: window.ucSetSubTab,
    },
    setTab: window.setProfileTab,
  };
}
