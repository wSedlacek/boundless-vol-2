import { Effect } from 'effect';
import { isElement } from '../dom-guards';
import { decodeImage, withObjectUrl } from '../image-effects';
import {
  describeLiveSyncConnection,
  extractMdnsHost,
  httpBaseFromWsUrl,
  isLoopbackWsUrl,
  lanDiscoverUrl,
  parseLiveSyncQrPayload,
  resolveLiveSyncWsUrl,
  selectDiscoveredLanDevice,
} from '../livesync-url';
import type { LanDiscoveredDevice, LiveSyncConnectionMeta, LiveSyncResolveOptions } from '../livesync-url';
import { closeNativeDialog, isNativeDialogOpen, openNativeDialog } from '../native-dialog';
import { deviceJson, deviceSave } from '../requests';
import { evaluateSpecialRules } from '../save-flags';
import {
  getLivePeersSnapshot,
  pickPeerColor,
  pickPrimaryAtlasMapKey,
  removeLivePeer,
  setLiveSessionMeta,
  setLiveSyncConnected,
  updateLivePeerPos,
  updateLivePeerZone,
  updateLivePlayerPos,
  updateLiveZone,
  upsertLivePeer,
} from '../live-location';
import { createLiveSyncBus } from '../livesync-bus';
import { openSharedLiveSocket } from '../livesync-shared-socket';
import type { SharedLiveSocket } from '../livesync-shared-socket';
import { MAPS_META, ensureCoreLoaded } from '../data';
import { ensureMapBoundsLoaded, getMapBoundsSync } from '../extras-data';
import {
  LIVESYNC_BURST_MS,
  createBurstCoalescer,
  createReconnectController,
  liveSyncReconnectSchedule,
} from './livesync-service';
import { buildQrCropPasses, createCameraSessionController } from './qr-scanner';
import { applyLiveBattleUpdate, formatGenderSuffix, normalizeLiveBattle, normalizeWireMon } from './battle-wire';
import { trainerIdFromFlag } from './save-parser';
import type { LiveBattleOpponent, LiveBattleState, ParsedMon, StoredBox } from './save-parser';
import {
  JOHTO_BADGES,
  LS_HOST_KEY,
  LS_PEERS_KEY,
  SEASON_LABELS,
  UNOVA_BADGES,
  __loadJsQr,
  getButtonEl,
  getDialogEl,
  getEl,
  getErrMessage,
  getInputEl,
  getVideoEl,
  parseHexBitmap,
} from './dom-helpers';
import type {
  BarcodeDetectorInstance,
  ProfilePanelId,
  ProfileRuntimeCtx,
  SyncedProfileInput,
  UnovaLiveSyncController,
} from './dom-helpers';
import { createUnovaConnectController } from './unova-connect-controller';

function lsIsHttpsPage(): boolean {
  try {
    return location.protocol === 'https:';
  } catch {
    return false;
  }
}

function lsIsLoopbackWs(url: string): boolean {
  return isLoopbackWsUrl(url);
}

function lsFocusPeerOnMapImpl(id: string): void {
  const peer = getLivePeersSnapshot().find((p) => p.id === id);
  if (!peer || peer.zoneId === null) {
    (window as any).openWorldMapModal?.();
    return;
  }
  const openForPeer = () => {
    const mapKey = pickPrimaryAtlasMapKey(peer.zoneId, peer.pos, getMapBoundsSync(), MAPS_META);
    const meta = mapKey ? MAPS_META[mapKey] : undefined;
    if (mapKey && meta) {
      if (meta.int && typeof (window as any).openInteriorMap === 'function') {
        (window as any).openInteriorMap(Number(mapKey));
        return;
      }
      if (typeof (window as any).openAtlasZoomByZid === 'function') {
        (window as any).openAtlasZoomByZid(Number(mapKey), '');
        return;
      }
    }
    (window as any).openWorldMapModal?.();
  };
  if (!getMapBoundsSync() || !Object.keys(MAPS_META).length) {
    void Promise.all([ensureCoreLoaded(), ensureMapBoundsLoaded()])
      .then(openForPeer)
      .catch(() => {
        (window as any).openWorldMapModal?.();
      });
    return;
  }
  openForPeer();
}

function lsQrSetStatus(msg: string, cls?: string): void {
  const el = getEl('ls-qr-status');
  if (!el) {
    return;
  }
  el.className = `qr-status${cls ? ' ' + cls : ''}`;
  el.textContent = msg;
}

function lsDecodeCanvas(canvas: HTMLCanvasElement, canvasCtx: CanvasRenderingContext2D): string {
  if (typeof window.jsQR !== 'function') {
    return '';
  }
  const w = canvas.width;
  const h = canvas.height;
  if (!w || !h) {
    return '';
  }
  const imgData = canvasCtx.getImageData(0, 0, w, h);
  const hit = window.jsQR(imgData.data, w, h, { inversionAttempts: 'attemptBoth' });
  return hit?.data ? hit.data : '';
}

export function createUnovaLiveSyncController(ctx: ProfileRuntimeCtx): UnovaLiveSyncController {
  const { PF_DATA, TRK, getTrainers, setDifficulty, setStarter, showGuideToast } = ctx.deps;
  const PF = ctx.pf;
  const DEX_BASE_BY_ID = ctx.dexBaseById;
  const dexLookup = ctx.dexLookup;
  const pfToast = ctx.pfToast;
  const addJournal = ctx.addJournal;
  const savePfState = ctx.savePfState;
  const pfMarkDirty = ctx.pfMarkDirty;
  const pfFlushDirtyPanels = ctx.pfFlushDirtyPanels;
  const pfAddUnique = ctx.pfAddUnique;
  const pfAddSortedUnique = ctx.pfAddSortedUnique;
  const insertSortedCopy = ctx.insertSortedCopy;
  const appendUniqueCopy = ctx.appendUniqueCopy;
  const normBb2InternalSpecies = ctx.normBb2InternalSpecies;
  const normWireSpecies = ctx.normWireSpecies;

  const pfCommitTrkUpdates = (addedKeys: Array<string>) => ctx.sync.pfCommitTrkUpdates(addedKeys);
  const pfMarkTrk = (key: string, label: string | undefined, newlyAdded: Array<string>, newlyLabels?: Array<string>) =>
    ctx.sync.pfMarkTrk(key, label, newlyAdded, newlyLabels);
  const pfMarkPairList = (
    pairs: ReadonlyArray<readonly [string, string] | string> | undefined,
    newlyAdded: Array<string>,
    newlyLabels?: Array<string>,
  ) => ctx.sync.pfMarkPairList(pairs, newlyAdded, newlyLabels);
  const pfEvalWorkVar = (varId: string | number, val: number, newlyAdded: Array<string>, newlyLabels?: Array<string>) =>
    ctx.sync.pfEvalWorkVar(varId, val, newlyAdded, newlyLabels);
  const pfMarkStarterChosen = (
    starterVal: string | null | undefined,
    newlyAdded: Array<string>,
    newlyLabels?: Array<string>,
  ) => ctx.sync.pfMarkStarterChosen(starterVal, newlyAdded, newlyLabels);
  const pfSyncChapterObjectives = (newlyAdded: Array<string>, newlyLabels?: Array<string>) =>
    ctx.sync.pfSyncChapterObjectives(newlyAdded, newlyLabels);
  const pfSyncStoryEventsFromProgress = (newlyAdded: Array<string>, newlyLabels?: Array<string>) =>
    ctx.sync.pfSyncStoryEventsFromProgress(newlyAdded, newlyLabels);
  const pfScrollToActiveBattle = (battleMsg: LiveBattleState | null | undefined, force?: boolean) =>
    ctx.sync.pfScrollToActiveBattle(battleMsg, force);
  const applySyncedProfile = (
    next: SyncedProfileInput,
    label?: string,
    opts?: { silent?: boolean; immediate?: boolean },
  ) => ctx.sync.applySyncedProfile(next, label, opts);

  const pfZoneName = (zid: number | null | undefined) => ctx.team.pfZoneName(zid);
  const pfUpdateLiveBar = () => ctx.team.pfUpdateLiveBar();
  const pfSyncTopDot = (lsState?: string) => ctx.team.pfSyncTopDot(lsState);
  const pfSaveBackupBytes = (bytes: Uint8Array, label: string) => ctx.shinyVault.pfSaveBackupBytes(bytes, label);
  const shOnLiveWildEncounter = (opps: Array<LiveBattleOpponent>) => ctx.shinyVault.shOnLiveWildEncounter(opps);
  const shOnLiveShinyCaught = (speciesId: number) => ctx.shinyVault.shOnLiveShinyCaught(speciesId);

  const unova = createUnovaConnectController(ctx);
  const ucBase = () => unova.ucBase();
  const ucDiscoverFromLiveSync = () => unova.ucDiscoverFromLiveSync();

  // 3. 3DS C-Gear LiveSync WebSocket + HTTP Client (Direct LAN TLS / Cloud / LAN, shared across tabs)
  const _lsBus = createLiveSyncBus();
  let _ws: SharedLiveSocket | null = null;
  let _wsConnSeq = 0;
  let _wsDiscovering = false;
  let _wsHost = '';
  let _wsIntentional = false;
  let _wsMode = 'lan';
  let _wsResolvedUrl = '';
  let _wsSharedFollower = false;
  const _wsReconnect = createReconnectController(() => {
    lsConnect(_wsHost);
  }, liveSyncReconnectSchedule);

  // Additional watched 3DS peer sessions (map-only — never mutates primary PF profile/checklist)
  interface StoredPeer {
    readonly id: string;
    readonly host: string;
    readonly label: string;
    readonly color: string;
  }
  interface PeerRuntime {
    readonly spec: StoredPeer;
    socket: SharedLiveSocket | null;
    reconnect: ReturnType<typeof createReconnectController>;
    seq: number;
  }
  const MAX_PEER_SESSIONS = 6;
  const _peerRuntimes = new Map<string, PeerRuntime>();

  function lsRelayBase(): string {
    return typeof ucBase === 'function' ? ucBase() : 'https://unova-link.arcanus-studio.workers.dev';
  }
  function lsResolveOpts(): LiveSyncResolveOptions {
    return { isHttps: lsIsHttpsPage(), relayBaseUrl: lsRelayBase() };
  }
  function lsDefaultIdleMsg(): string {
    return lsIsHttpsPage()
      ? 'Ready · Tap Connect to find pokebw.local on Wi-Fi, scan QR, or enter IP / Cloud Token'
      : 'Ready · Ensure 3DS & browser are on the same Wi-Fi';
  }
  function lsHttpBase(): string {
    const wsUrl = lsWsUrl();
    const fallback = _wsHost || getInputEl('ls-host-input')?.value || 'pokebw.local:8765';
    return httpBaseFromWsUrl(wsUrl, fallback);
  }
  function lsWsUrl(rawOverride?: string | null): string {
    if ((rawOverride === null || rawOverride === undefined) && _wsResolvedUrl) {
      return _wsResolvedUrl;
    }
    if (window.POKEBW_LIVESYNC_WS && !_wsHost && (rawOverride === null || rawOverride === undefined)) {
      return window.POKEBW_LIVESYNC_WS;
    }
    const raw = (
      rawOverride === null || rawOverride === undefined
        ? _wsHost || getInputEl('ls-host-input')?.value || ''
        : rawOverride
    ).trim();
    return resolveLiveSyncWsUrl(raw, lsResolveOpts());
  }
  async function lsDiscoverLanDevice(preferredMdns?: string): Promise<LanDiscoveredDevice | null> {
    try {
      const data = await Effect.runPromise(
        deviceJson<Parameters<typeof selectDiscoveredLanDevice>[0]>(
          lanDiscoverUrl(preferredMdns || '', lsRelayBase()),
          4000,
        ),
      );
      return selectDiscoveredLanDevice(data, preferredMdns || '');
    } catch {
      return null;
    }
  }
  const LS_PILL_CLASSES: Record<string, string> = {
    live: 'is-ok',
    connecting: 'is-warn',
    error: 'is-err',
  };
  function lsSetUi(state: string, msg?: string): void {
    const pill = getEl('ls-status-pill');
    const btn = getButtonEl('ls-connect-btn');
    const msgEl = getEl('ls-msg');
    const snapBtn = getButtonEl('ls-snap-btn');
    const boxBtn = getButtonEl('ls-boxes-btn');
    const dlBtn = getButtonEl('ls-dl-sav-btn');
    const liveTools = getEl('pf-ls-live-tools');
    const lsCard = getEl('pf-ls-card');
    const liveBar = getEl('ls-live-bar');
    const isRetrying = state === 'error' && Boolean(_ws || _wsReconnect.isPending() || _wsDiscovering);
    if (pill) {
      pill.className = `pf-pill ${LS_PILL_CLASSES[state] || ''}`;
      let pillLabel = 'Offline';
      if (state === 'live') {
        pillLabel = '● Live';
      } else if (state === 'connecting') {
        pillLabel = 'Connecting…';
      } else if (state === 'error' && isRetrying) {
        pillLabel = 'Retrying…';
      }
      pill.textContent = pillLabel;
    }
    const activeConn = state === 'live' || state === 'connecting' || isRetrying;
    if (btn) {
      btn.textContent = activeConn ? 'Disconnect' : 'Connect';
      btn.classList.toggle('is-disconnect', activeConn);
      btn.classList.toggle('pf-emerald', !activeConn);
    }
    if (msgEl && msg !== undefined) {
      msgEl.textContent = msg || lsDefaultIdleMsg();
    }
    const on = state === 'live';
    if (lsCard) {
      lsCard.dataset['lsState'] = state || 'idle';
      lsCard.classList.toggle('is-live', on);
      lsCard.classList.toggle('is-connecting', state === 'connecting' || isRetrying);
    }
    if (liveTools) {
      liveTools.hidden = !on;
    }
    if (snapBtn) {
      snapBtn.disabled = !on;
    }
    if (boxBtn) {
      boxBtn.disabled = !on;
    }
    if (dlBtn) {
      dlBtn.disabled = !on;
    }
    if (liveBar) {
      liveBar.hidden = !on;
    }
    document.body.classList.toggle('ls-bar-open', Boolean(on));
    setLiveSyncConnected(Boolean(on), { sharedFollower: Boolean(on && _wsSharedFollower) });
    pfSyncTopDot(isRetrying ? 'connecting' : state);
  }

  function lsHandleSnapshot(s: any): void {
    if (!s || s.inGame === false) {
      lsSetUi('live', 'Connected to 3DS  -  waiting on title screen for save load…');
      return;
    }
    const caught = new Set<number>();
    const seen = new Set<number>();
    const shiny = new Set<number>();
    const forms = new Set<string>();
    const items = new Set<number>();
    const dex = s.dex || {};
    if (dex.vanilla) {
      parseHexBitmap(dex.vanilla.caughtHex, 1, 649).forEach((id) => {
        caught.add(id);
        seen.add(id);
      });
      parseHexBitmap(dex.vanilla.seenMaleHex, 1, 649).forEach((id) => seen.add(id));
      parseHexBitmap(dex.vanilla.seenFemaleHex, 1, 649).forEach((id) => seen.add(id));
      parseHexBitmap(dex.vanilla.seenShinyMaleHex, 1, 649).forEach((id) => {
        seen.add(id);
        shiny.add(id);
      });
      parseHexBitmap(dex.vanilla.seenShinyFemaleHex, 1, 649).forEach((id) => {
        seen.add(id);
        shiny.add(id);
      });
    }
    if (dex.extended) {
      parseHexBitmap(dex.extended.caughtHex, 0, 1232).forEach((rawId) => {
        const id = normBb2InternalSpecies(rawId);
        if (id > 0) {
          caught.add(id);
          seen.add(id);
        }
      });
      parseHexBitmap(dex.extended.seenMaleHex, 0, 1232).forEach((rawId) => {
        const id = normBb2InternalSpecies(rawId);
        if (id > 0) {
          seen.add(id);
        }
      });
      parseHexBitmap(dex.extended.seenFemaleHex, 0, 1232).forEach((rawId) => {
        const id = normBb2InternalSpecies(rawId);
        if (id > 0) {
          seen.add(id);
        }
      });
      parseHexBitmap(dex.extended.seenShinyMaleHex, 0, 1232).forEach((rawId) => {
        const id = normBb2InternalSpecies(rawId);
        if (id > 0) {
          seen.add(id);
          shiny.add(id);
        }
      });
      parseHexBitmap(dex.extended.seenShinyFemaleHex, 0, 1232).forEach((rawId) => {
        const id = normBb2InternalSpecies(rawId);
        if (id > 0) {
          seen.add(id);
          shiny.add(id);
        }
      });
      for (const f of dex.extended.forms || []) {
        const fSp = normBb2InternalSpecies(f.species);
        if (!fSp) {
          continue;
        }
        const mask = (f.normalMask || 0) | (f.shinyMask || 0);
        for (let b = 0; b < 32; b++) {
          if (mask & (1 << b)) {
            forms.add(fSp + '-' + b);
          }
        }
        if (f.shinyMask) {
          shiny.add(fSp);
        }
      }
    }
    if (s.bag && typeof s.bag === 'object') {
      for (const [k, qty] of Object.entries(s.bag)) {
        if (Number(qty) > 0) {
          items.add(Number(k));
        }
      }
    }
    if (s.extraTmHex) {
      parseHexBitmap(s.extraTmHex, 1024, 128).forEach((id) => items.add(id));
    }
    const own = s.ownedSummary || {};
    (own.shinies || []).forEach((x: any) => {
      const sp = normWireSpecies(x.species);
      if (sp) {
        shiny.add(sp);
      }
    });
    (own.forms || []).forEach((x: any) => {
      const sp = normWireSpecies(x.species);
      if (sp && x.form > 0) {
        forms.add(sp + '-' + x.form);
      }
    });
    (own.pcHeldItems || []).forEach((iid: number) => {
      if (iid > 0) {
        items.add(iid);
      }
    });
    const normalizedParty: Array<ParsedMon> = Array.isArray(s.party)
      ? s.party.map((rawMon: any, idx: number) => normalizeWireMon(rawMon, normWireSpecies, idx))
      : [];
    normalizedParty.forEach((m: ParsedMon) => {
      if (m.heldItem > 0) {
        items.add(m.heldItem);
      }
      if (m.shiny && m.species) {
        shiny.add(m.species);
      }
      if (m.form > 0 && m.species) {
        forms.add(m.species + '-' + m.form);
      }
    });
    const megaStones = PF_DATA.megaStones || {};
    for (const iid of items) {
      const ms = megaStones[String(iid)];
      if (ms) {
        forms.add(ms[0] + '-' + ms[1]);
      }
    }

    const trWins = new Set<number>();
    const activeFlags = new Set<number>();
    let grottoVisitedMask = 0;
    const addFlagBit = (fid: number): void => {
      activeFlags.add(fid);
      const trId = trainerIdFromFlag(fid);
      if (trId) {
        trWins.add(trId);
      }
      if (fid >= 2640 && fid <= 2659) {
        grottoVisitedMask |= 1 << (fid - 2640);
      }
    };
    if (s.flags?.standardHex) {
      parseHexBitmap(s.flags.standardHex, 0, 3072).forEach(addFlagBit);
    }
    if (s.flags?.extHex) {
      parseHexBitmap(s.flags.extHex, 0x30_00, 1024).forEach(addFlagBit);
    }
    if (s.flags?.regionalHex) {
      parseHexBitmap(s.flags.regionalHex, 0x34_00, 3072).forEach(addFlagBit);
    }
    if (s.flags?.regionalExtraHex) {
      parseHexBitmap(s.flags.regionalExtraHex, 0x44_00, 512).forEach(addFlagBit);
    }

    // Parse EventWork vars (compact s.vars dict + fallback s.works u16 LE hex arrays)
    const workVars: Record<number, number> = {};
    const parseWorkHex = (hex: string | null | undefined, baseId: number): void => {
      if (!hex || typeof hex !== 'string') {
        return;
      }
      const cnt = hex.length >>> 2;
      for (let i = 0; i < cnt; i++) {
        const lo = Number.parseInt(hex.slice(i * 4, i * 4 + 2), 16);
        const hi = Number.parseInt(hex.slice(i * 4 + 2, i * 4 + 4), 16);
        const val = lo | (hi << 8);
        if (val) {
          workVars[baseId + i] = val;
        }
      }
    };
    if (s.works) {
      parseWorkHex(s.works.standardHex, 0x40_00);
      parseWorkHex(s.works.extHex, 0x50_00);
      parseWorkHex(s.works.regionalHex, 0x51_00);
      parseWorkHex(s.works.highHex, 0x50_80);
    }
    if (s.vars && typeof s.vars === 'object') {
      for (const [k, v] of Object.entries(s.vars)) {
        workVars[Number(k)] = Number(v);
      }
    }

    // Hidden Grottos (s.grottos.visitedMask + currentGrottoId)
    if (s.grottos && typeof s.grottos === 'object') {
      if (s.grottos.visitedMask !== null && s.grottos.visitedMask !== undefined) {
        grottoVisitedMask |= Number(s.grottos.visitedMask) >>> 0;
      }
      if (
        s.grottos.currentGrottoId !== null &&
        s.grottos.currentGrottoId !== undefined &&
        s.grottos.currentGrottoId >= 0 &&
        s.grottos.currentGrottoId < 20
      ) {
        grottoVisitedMask |= 1 << Number(s.grottos.currentGrottoId);
      }
    }

    // In-Game & Xtransceiver Trades (s.trades)
    const completedTradeIds = new Set<number>();
    if (s.trades && typeof s.trades === 'object') {
      const xm = Number(s.trades.xtransceiverCompletedMask || 0) >>> 0;
      for (let b = 0; b < 24; b++) {
        if (xm & (1 << b)) {
          completedTradeIds.add(b);
        }
      }
      const fm = Number(s.trades.fieldTradedMask || 0) >>> 0;
      const fMap: ReadonlyArray<ReadonlyArray<number>> = [[24, 25], [24, 25], [29], [30]];
      for (let b = 0; b < 4; b++) {
        if (fm & (1 << b)) {
          fMap[b]?.forEach((ti) => completedTradeIds.add(ti));
        }
      }
    }

    const boxes: Record<number, StoredBox> = Object.assign({}, PF.boxes);
    if (s.boxesMeta && Array.isArray(s.boxesMeta.names)) {
      (s.boxesMeta.names as Array<string>).forEach((bn, bi) => {
        if (!boxes[bi]) {
          boxes[bi] = { name: bn || 'Box ' + (bi + 1), mons: [] };
        } else if (bn) {
          boxes[bi].name = bn;
        }
      });
    }

    ctx.setActiveBattle(normalizeLiveBattle(s.activeBattle || s.battle || null, normWireSpecies));
    applySyncedProfile(
      {
        source: 'livesync',
        trainer: s.trainer?.name || 'Trainer',
        tid: s.trainer?.tid ?? 0,
        sid: s.trainer?.sid ?? 0,
        gender: s.trainer?.gender ?? 0,
        playSeconds: s.trainer?.playSeconds ?? 0,
        difficulty: s.difficulty || null,
        starter: s.starter || null,
        zoneId: s.zoneId === null || s.zoneId === undefined ? null : s.zoneId,
        season: s.season === null || s.season === undefined ? null : s.season,
        unovaBadgeMask: s.badges?.unovaMask ?? 0,
        johtoBadgeMask: s.badges?.johtoMask ?? 0,
        firstLeague: Boolean(s.badges?.firstLeague),
        johtoLeague: Boolean(s.badges?.johtoLeague),
        caughtIds: [...caught].sort((a, b) => a - b),
        seenIds: [...seen].sort((a, b) => a - b),
        shinySpeciesIds: [...shiny].sort((a, b) => a - b),
        ownedForms: [...forms],
        ownedItemIds: [...items],
        trainerWins: [...trWins],
        activeFlags: [...activeFlags],
        workVars,
        grottoVisitedMask,
        completedTradeIds: [...completedTradeIds],
        party: normalizedParty,
        boxes,
        boxesTotal: s.boxesMeta?.total || 40,
      },
      `Synced live 3DS snapshot (${s.trainer?.name || 'Trainer'})`,
    );
    {
      const snapZone = s.zoneId === null || s.zoneId === undefined ? null : Number(s.zoneId);
      const zEntry = snapZone !== null ? (PF_DATA.zones || {})[String(snapZone)] : undefined;
      const pp = s.playerPos && typeof s.playerPos === 'object' ? s.playerPos : null;
      const snapPos =
        pp && Number.isFinite(Number(pp.x)) && Number.isFinite(Number(pp.y)) && Number.isFinite(Number(pp.z))
          ? {
              x: Number(pp.x),
              y: Number(pp.y),
              z: Number(pp.z),
              facing:
                pp.facing !== null && pp.facing !== undefined && Number.isFinite(Number(pp.facing))
                  ? Number(pp.facing)
                  : null,
            }
          : null;
      updateLiveZone({
        zoneId: snapZone,
        zoneName: snapZone !== null ? pfZoneName(snapZone) : '',
        zoneAnchor: zEntry?.[1] || '',
        source: 'livesync',
        connected: true,
        sessionId: typeof s.session === 'string' ? s.session : undefined,
        label: typeof s.trainer?.name === 'string' && s.trainer.name ? s.trainer.name : undefined,
        pos: snapPos,
      });
    }
    pfUpdateLiveBar();
    const curBattle = ctx.getActiveBattle();
    if (curBattle && ctx.getLsAutoFollow()) {
      pfScrollToActiveBattle(curBattle, false);
    }
  }

  const _lsBurst: {
    newlyAdded: Array<string>;
    newlyLabels: Array<string>;
    dirtyPanels: Set<ProfilePanelId>;
    syncObjectives: boolean;
    syncStoryEvents: boolean;
    evalSpecialRules: boolean;
    journalEntries: Array<[string, string]>;
    toastMsg: string;
    hasWork: boolean;
  } = {
    newlyAdded: [],
    newlyLabels: [],
    dirtyPanels: new Set<ProfilePanelId>(),
    syncObjectives: false,
    syncStoryEvents: false,
    evalSpecialRules: false,
    journalEntries: [],
    toastMsg: '',
    hasWork: false,
  };

  const _lsBurstCoalescer = createBurstCoalescer(lsFlushBurst, LIVESYNC_BURST_MS);

  function lsScheduleBurstFlush(): void {
    _lsBurst.hasWork = true;
    _lsBurstCoalescer.schedule();
  }

  function lsFlushBurst(): void {
    _lsBurstCoalescer.cancel();
    if (!_lsBurst.hasWork) {
      return;
    }
    const added = _lsBurst.newlyAdded;
    const labels = _lsBurst.newlyLabels;
    const panels = _lsBurst.dirtyPanels;
    const journals = _lsBurst.journalEntries;
    const runObj = _lsBurst.syncObjectives;
    const runStory = _lsBurst.syncStoryEvents;
    const runSpecial = _lsBurst.evalSpecialRules;
    const explicitToast = _lsBurst.toastMsg;

    _lsBurst.newlyAdded = [];
    _lsBurst.newlyLabels = [];
    _lsBurst.dirtyPanels = new Set<ProfilePanelId>();
    _lsBurst.syncObjectives = false;
    _lsBurst.syncStoryEvents = false;
    _lsBurst.evalSpecialRules = false;
    _lsBurst.journalEntries = [];
    _lsBurst.toastMsg = '';
    _lsBurst.hasWork = false;

    if (runSpecial) {
      const specEval = evaluateSpecialRules(ctx.indexSets.flags, PF.workVars || {});
      PF.specialMatchedIds = specEval.matchedIds;
      for (const [tk, lbl] of specEval.trkUpdates) {
        pfMarkTrk(tk, lbl, added, labels);
      }
    }
    if (runObj) {
      pfSyncChapterObjectives(added, labels);
    }
    if (runStory) {
      pfSyncStoryEventsFromProgress(added, labels);
    }

    if (added.length > 0) {
      pfCommitTrkUpdates(added);
      panels.add('kpis');
      panels.add('dashboard');
      panels.add('topbar');
      if (explicitToast && added.length === 1) {
        pfToast(explicitToast, 'ok');
      } else if (added.length === 1) {
        pfToast(`Auto-checked: ${labels[0] || added[0]}`, 'ok');
      } else {
        const preview = labels.slice(0, 3).join(', ');
        const more = added.length > 3 ? ` (+${added.length - 3} more)` : '';
        pfToast(`Auto-checked ${added.length} items: ${preview}${more}`, 'ok');
      }
      if (journals.length === 0) {
        const lbl = labels[0] || added[0] || '';
        const extra = added.length > 1 ? ` (+${added.length - 1} more)` : '';
        journals.push(['✓', `Auto-checked: ${lbl}${extra}`]);
      }
    }

    if (journals.length > 0) {
      const now = new Date();
      const ts = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
      for (const [icon, text] of journals) {
        PF.journal.unshift({ ts, icon, text });
      }
      if (PF.journal.length > 80) {
        PF.journal.length = 80;
      }
      panels.add('journal');
    }

    savePfState();
    if (panels.size > 0) {
      pfMarkDirty(...panels);
      pfFlushDirtyPanels();
    }
  }

  const WS_MODE_PREFIX: Record<string, string> = {
    'lan-tls': 'Direct LAN TLS · ',
    cloud: 'Cloud Mirror · ',
  };
  const MON_EVENT_VERBS: Record<string, string> = {
    pokemon_caught: 'Caught',
    egg_hatched: 'Hatched',
  };

  function lsHandleMessage(ev: { data: string }): void {
    let msg: any;
    try {
      msg = JSON.parse(ev.data);
    } catch {
      return;
    }
    if (!msg?.type) {
      return;
    }
    const sync = PF_DATA.sync || {};
    switch (msg.type) {
      case 'hello': {
        const prefix = WS_MODE_PREFIX[_wsMode] || 'Connected to ';
        const sharedPrefix = _wsSharedFollower ? 'Shared tab · ' : '';
        setLiveSessionMeta({
          sessionId: typeof msg.session === 'string' ? msg.session : undefined,
          label: typeof msg.hostname === 'string' && msg.hostname ? msg.hostname : undefined,
        });
        lsSetUi(
          'live',
          `${sharedPrefix}${prefix}${msg.hostname || '3DS'} (${msg.game || 'boundless-b2'}, ${msg.boxCount || 40} boxes)`,
        );
        break;
      }
      case 'snapshot': {
        lsHandleSnapshot(msg);
        break;
      }
      case 'zone_changed': {
        PF.zoneId = msg.zoneId;
        if (msg.zoneId !== null && msg.zoneId !== undefined) {
          pfAddUnique('visitedZones', ctx.indexSets.visitedZones, Number(msg.zoneId));
        }
        {
          const zId = msg.zoneId === null || msg.zoneId === undefined ? null : Number(msg.zoneId);
          const zEntry = zId !== null ? (PF_DATA.zones || {})[String(zId)] : undefined;
          updateLiveZone({
            zoneId: zId,
            zoneName: zId !== null ? pfZoneName(zId) : '',
            zoneAnchor: zEntry?.[1] || '',
            source: 'livesync',
            connected: true,
            keepPosIfSameZone: true,
          });
        }
        const newlyAdded: Array<string> = [];
        const newlyLabels: Array<string> = [];
        pfSyncChapterObjectives(newlyAdded, newlyLabels);
        if (newlyAdded.length > 0) {
          pfCommitTrkUpdates(newlyAdded);
          pfToast(`Objective reached: ${newlyLabels[0]}`, 'ok');
        }
        savePfState();
        pfMarkDirty('topbar', 'header');
        if (newlyAdded.length > 0) {
          pfMarkDirty('kpis', 'dashboard');
        }
        pfFlushDirtyPanels();
        addJournal('📍', `Entered ${pfZoneName(msg.zoneId)}`);
        if (ctx.getLsAutoFollow() && (document.documentElement.dataset['view'] || 'guide') === 'guide') {
          window.pfJumpLiveZone?.();
        }
        break;
      }
      case 'difficulty_changed': {
        PF.difficulty = msg.difficulty;
        if (typeof setDifficulty === 'function') {
          setDifficulty(msg.difficulty);
        }
        savePfState();
        pfMarkDirty('topbar', 'header', 'dashboard');
        pfFlushDirtyPanels();
        addJournal('🎚', `Difficulty changed to ${msg.difficulty}`);
        break;
      }
      case 'starter_chosen': {
        PF.starter = msg.starter;
        if (typeof setStarter === 'function') {
          setStarter(msg.starter);
        }
        const stGender = formatGenderSuffix(msg.gender);
        const newlyAdded: Array<string> = [];
        const newlyLabels: Array<string> = [];
        pfMarkStarterChosen(msg.starter, newlyAdded, newlyLabels);
        pfSyncChapterObjectives(newlyAdded, newlyLabels);
        if (newlyAdded.length > 0) {
          pfCommitTrkUpdates(newlyAdded);
          pfToast(`Starter chosen: ${msg.starter}${stGender}  -  gift & objective checked!`, 'ok');
        }
        savePfState();
        pfMarkDirty('topbar', 'header', 'dashboard', 'kpis');
        pfFlushDirtyPanels();
        addJournal('🌱', `Starter chosen: ${msg.starter}${stGender}`);
        break;
      }
      case 'badge_earned': {
        if (msg.unovaMask !== null && msg.unovaMask !== undefined) {
          PF.unovaBadgeMask = msg.unovaMask;
        }
        if (msg.johtoMask !== null && msg.johtoMask !== undefined) {
          PF.johtoBadgeMask = msg.johtoMask;
        }
        const badgeIdx = Math.max(0, Number(msg.badge || 1) - 1);
        const bList = String(msg.region || '').toLowerCase() === 'johto' ? JOHTO_BADGES : UNOVA_BADGES;
        const bName = bList[badgeIdx]?.[0] || `#${msg.badge || ''}`;
        applySyncedProfile(PF, `Earned ${bName} Badge!`, { silent: true });
        pfToast(`Earned ${bName} Badge  -  Gym & chapter milestones checked!`, 'ok');
        break;
      }
      case 'flag_changed': {
        const fid = Number(msg.flagId || 0);
        if (fid > 0 && msg.value) {
          pfAddUnique('activeFlags', ctx.indexSets.flags, fid);
          pfMarkPairList((sync.flagToTrk || {})[String(fid)], _lsBurst.newlyAdded, _lsBurst.newlyLabels);
          if (fid >= 2640 && fid <= 2659) {
            const gid = fid - 2640;
            PF.grottoVisitedMask = ((PF.grottoVisitedMask || 0) | (1 << gid)) >>> 0;
            pfMarkPairList((sync.grottoToTrk || {})[String(gid)], _lsBurst.newlyAdded, _lsBurst.newlyLabels);
          }
          const tid = trainerIdFromFlag(fid);
          if (tid > 0) {
            pfAddUnique('trainerWins', ctx.indexSets.trainerWins, tid);
            _lsBurst.dirtyPanels.add('trainers');
            const bInfo = (sync.tidToBoss || {})[String(tid)];
            if (bInfo) {
              pfMarkTrk(`boss:${bInfo[0]}`, bInfo[1], _lsBurst.newlyAdded, _lsBurst.newlyLabels);
            } else {
              const tk = (typeof window.trkKeyForTid === 'function' ? window.trkKeyForTid(tid) : null) || `tr:${tid}`;
              const trRec = typeof getTrainers === 'function' ? getTrainers()[String(tid)] : null;
              pfMarkTrk(tk, trRec?.n || `Trainer #${tid}`, _lsBurst.newlyAdded, _lsBurst.newlyLabels);
            }
            pfMarkPairList((sync.tidToEv || {})[String(tid)], _lsBurst.newlyAdded, _lsBurst.newlyLabels);
          }
          if (fid === 2400) {
            PF.firstLeague = true;
            pfMarkTrk('boss:iris', 'Champion Iris', _lsBurst.newlyAdded, _lsBurst.newlyLabels);
            _lsBurst.dirtyPanels.add('header');
          }
          if (fid === 0x35_2b) {
            PF.johtoLeague = true;
            pfMarkTrk('boss:lance', 'Champion Lance', _lsBurst.newlyAdded, _lsBurst.newlyLabels);
            _lsBurst.dirtyPanels.add('header');
          }
          _lsBurst.syncObjectives = true;
          _lsBurst.syncStoryEvents = true;
          _lsBurst.evalSpecialRules = true;
          _lsBurst.dirtyPanels.add('dashboard');
          lsScheduleBurstFlush();
        }
        break;
      }
      case 'work_changed':
      case 'var_changed': {
        const vid = Number(msg.varId === null || msg.varId === undefined ? msg.workId || 0 : msg.varId);
        const val = Number(msg.value || 0);
        if (vid > 0) {
          if (!PF.workVars || typeof PF.workVars !== 'object') {
            PF.workVars = {};
          }
          PF.workVars[vid] = val;
          pfEvalWorkVar(vid, val, _lsBurst.newlyAdded, _lsBurst.newlyLabels);
          // Xtransceiver Yancy/Curtis counter (0x4189)
          if (vid === 0x41_89) {
            const xBase = PF.gender === 1 ? 12 : 0;
            const prev = Number(msg.oldValue === null || msg.oldValue === undefined ? 0 : msg.oldValue);
            const doneIdx = val > 0 ? val - 1 : prev === 11 ? 11 : -1;
            if (doneIdx >= 0 && doneIdx < 12) {
              const tId = xBase + doneIdx;
              pfAddUnique('completedTradeIds', ctx.indexSets.trades, tId);
              pfMarkPairList((sync.tradeIdToTrk || {})[String(tId)], _lsBurst.newlyAdded, _lsBurst.newlyLabels);
            }
          }
          _lsBurst.evalSpecialRules = true;
          _lsBurst.dirtyPanels.add('dashboard');
          lsScheduleBurstFlush();
        }
        break;
      }
      case 'grotto_visited': {
        const gid = Number(msg.grottoId);
        const mask =
          msg.visitedMask === null || msg.visitedMask === undefined
            ? gid >= 0 && gid < 20
              ? 1 << gid
              : 0
            : Number(msg.visitedMask) >>> 0;
        PF.grottoVisitedMask = ((PF.grottoVisitedMask || 0) | mask) >>> 0;
        const prevAdded = _lsBurst.newlyAdded.length;
        const prevLbls = _lsBurst.newlyLabels.length;
        for (let g = 0; g < 20; g++) {
          if (PF.grottoVisitedMask & (1 << g)) {
            pfMarkPairList((sync.grottoToTrk || {})[String(g)], _lsBurst.newlyAdded, _lsBurst.newlyLabels);
          }
        }
        if (_lsBurst.newlyAdded.length > prevAdded) {
          const lbl = _lsBurst.newlyLabels[prevLbls] || `Hidden Grotto #${gid}`;
          _lsBurst.journalEntries.push(['🌿', `Visited ${lbl}  -  checked off!`]);
          if (!_lsBurst.toastMsg) {
            _lsBurst.toastMsg = `${lbl}  -  checked off!`;
          }
        }
        _lsBurst.dirtyPanels.add('dashboard');
        lsScheduleBurstFlush();
        break;
      }
      case 'npc_trade_completed': {
        const tid = Number(msg.tradeId);
        const prevAdded = _lsBurst.newlyAdded.length;
        const prevLbls = _lsBurst.newlyLabels.length;
        if (Number.isFinite(tid) && tid >= 0) {
          pfAddUnique('completedTradeIds', ctx.indexSets.trades, tid);
          pfMarkPairList((sync.tradeIdToTrk || {})[String(tid)], _lsBurst.newlyAdded, _lsBurst.newlyLabels);
        }
        const sp = normWireSpecies(msg.species);
        const trGender = formatGenderSuffix(msg.gender);
        if (sp > 0) {
          pfAddSortedUnique('caughtIds', ctx.indexSets.caught, sp);
          pfAddSortedUnique('seenIds', ctx.indexSets.seen, sp);
          if (msg.shiny) {
            pfAddSortedUnique('shinySpeciesIds', ctx.indexSets.shiny, sp);
          }
          const b = DEX_BASE_BY_ID.get(sp);
          if (b && !b.m && !b.nt) {
            pfMarkTrk('mon:' + b.i, b.n, _lsBurst.newlyAdded, _lsBurst.newlyLabels);
          }
          pfMarkPairList((sync.spToTrk || {})[String(sp)], _lsBurst.newlyAdded, _lsBurst.newlyLabels);
          _lsBurst.dirtyPanels.add('zones');
          _lsBurst.dirtyPanels.add('topbar');
        }
        if (_lsBurst.newlyAdded.length > prevAdded) {
          const lbl = _lsBurst.newlyLabels[prevLbls] || `Trade #${tid}`;
          _lsBurst.journalEntries.push([
            '<svg class="ui-ic ui-ic-emerald" aria-hidden="true"><use href="#ic-check"/></svg>',
            `Completed ${lbl}${trGender} - checked off!`,
          ]);
          if (!_lsBurst.toastMsg) {
            _lsBurst.toastMsg = `${lbl}${trGender}  -  checked off!`;
          }
        }
        _lsBurst.dirtyPanels.add('dashboard');
        _lsBurst.dirtyPanels.add('kpis');
        lsScheduleBurstFlush();
        break;
      }
      case 'player_position': {
        if (msg.zoneId !== null && msg.zoneId !== undefined) {
          const zId = Number(msg.zoneId);
          const zEntry = (PF_DATA.zones || {})[String(zId)];
          updateLivePlayerPos({
            zoneId: zId,
            x: Number(msg.x),
            y: Number(msg.y),
            z: Number(msg.z),
            facing: msg.facing === null || msg.facing === undefined ? null : Number(msg.facing),
            zoneName: pfZoneName(zId),
            zoneAnchor: zEntry?.[1] || '',
            sessionId: typeof msg.session === 'string' ? msg.session : undefined,
          });
          if (PF.zoneId !== zId) {
            PF.zoneId = zId;
            pfUpdateLiveBar();
          }
        }
        break;
      }
      case 'script_started': {
        // Optional cutscene/story-event tracking: if zone has a non-trainer story event, highlight/sync gracefully
        if (msg.zoneId !== null && msg.zoneId !== undefined && PF.zoneId !== msg.zoneId) {
          PF.zoneId = msg.zoneId;
          const zEntry = (PF_DATA.zones || {})[String(msg.zoneId)];
          updateLiveZone({
            zoneId: Number(msg.zoneId),
            zoneName: pfZoneName(msg.zoneId),
            zoneAnchor: zEntry?.[1] || '',
            source: 'livesync',
            connected: true,
            keepPosIfSameZone: true,
          });
          pfUpdateLiveBar();
        }
        break;
      }
      case 'party_changed': {
        PF.party = Array.isArray(msg.party)
          ? msg.party.map((rawMon: any, idx: number) => normalizeWireMon(rawMon, normWireSpecies, idx))
          : [];
        savePfState();
        pfMarkDirty('party', 'dashboard', 'livingdex', 'topbar');
        pfFlushDirtyPanels();
        break;
      }
      case 'box_data':
      case 'box_changed': {
        if (msg.box !== null && msg.box !== undefined) {
          PF.boxes[msg.box] = {
            name: msg.name || 'Box ' + (msg.box + 1),
            mons: Array.isArray(msg.mons)
              ? msg.mons.map((rawMon: any, idx: number) => normalizeWireMon(rawMon, normWireSpecies, idx))
              : [],
          };
          _lsBurst.dirtyPanels.add('boxes');
          _lsBurst.dirtyPanels.add('livingdex');
          _lsBurst.dirtyPanels.add('dashboard');
          lsScheduleBurstFlush();
        }
        break;
      }
      case 'battle_start': {
        const battle = normalizeLiveBattle(msg, normWireSpecies);
        ctx.setActiveBattle(battle);
        pfUpdateLiveBar();
        if (battle?.kind === 'wild' && Array.isArray(battle.foe) && battle.foe.length > 0) {
          shOnLiveWildEncounter(battle.foe);
          pfScrollToActiveBattle(battle, false);
        } else if (battle?.kind === 'trainer' && Array.isArray(battle.trainers) && battle.trainers[0]) {
          const tid = battle.trainers[0];
          const bInfo = (sync.tidToBoss || {})[String(tid)];
          const tn = bInfo?.[1] || getTrainers()[String(tid)]?.n || 'Trainer #' + tid;
          addJournal('⚔', `Battle started vs ${tn}`);
          pfScrollToActiveBattle(battle, false);
        }
        break;
      }
      case 'battle_update': {
        const nextBattle = applyLiveBattleUpdate(ctx.getActiveBattle(), msg, normWireSpecies);
        ctx.setActiveBattle(nextBattle);
        pfUpdateLiveBar();
        break;
      }
      case 'battle_end': {
        ctx.setActiveBattle(null);
        pfUpdateLiveBar();
        if (msg.kind === 'trainer' && msg.result === 'win' && Array.isArray(msg.trainers)) {
          const prevAdded = _lsBurst.newlyAdded.length;
          const prevLbls = _lsBurst.newlyLabels.length;
          for (const trId of msg.trainers as Array<number>) {
            if (trId > 0) {
              pfAddUnique('trainerWins', ctx.indexSets.trainerWins, trId);
              const bInfo = (sync.tidToBoss || {})[String(trId)];
              if (bInfo) {
                pfMarkTrk('boss:' + bInfo[0], bInfo[1], _lsBurst.newlyAdded, _lsBurst.newlyLabels);
              } else {
                const tk =
                  (typeof window.trkKeyForTid === 'function' ? window.trkKeyForTid(trId) : null) || 'tr:' + trId;
                const trRec = typeof getTrainers === 'function' ? getTrainers()[String(trId)] : null;
                pfMarkTrk(tk, trRec?.n || 'Trainer #' + trId, _lsBurst.newlyAdded, _lsBurst.newlyLabels);
              }
              pfMarkPairList((sync.tidToEv || {})[String(trId)], _lsBurst.newlyAdded, _lsBurst.newlyLabels);
            }
          }
          if (_lsBurst.newlyAdded.length > prevAdded) {
            const lbl = _lsBurst.newlyLabels[prevLbls] || 'Boss';
            _lsBurst.journalEntries.push(['🏆', `Defeated ${lbl}  -  checked off!`]);
            if (!_lsBurst.toastMsg) {
              _lsBurst.toastMsg = `Defeated ${lbl}  -  checked off!`;
            }
          }
          _lsBurst.syncObjectives = true;
          _lsBurst.dirtyPanels.add('kpis');
          _lsBurst.dirtyPanels.add('trainers');
          _lsBurst.dirtyPanels.add('dashboard');
          lsScheduleBurstFlush();
        }
        break;
      }
      case 'pokemon_caught':
      case 'pokemon_received':
      case 'egg_received':
      case 'egg_hatched': {
        const mon = msg.pokemon || msg;
        const sid = normWireSpecies(mon.species);
        const fmIdx = Number(mon.form || 0);
        const isSh = Boolean(mon.shiny);
        const gTxt = formatGenderSuffix(mon.gender ?? mon.g);
        if (sid > 0) {
          const mName = dexLookup(sid, fmIdx)?.n || `#${sid}`;
          if (msg.type === 'egg_received') {
            const newlyAdded: Array<string> = [];
            const newlyLabels: Array<string> = [];
            pfMarkPairList((sync.spToTrk || {})[String(sid)], newlyAdded, newlyLabels);
            if (newlyAdded.length > 0) {
              pfCommitTrkUpdates(newlyAdded);
              pfToast(`Received ${mName}${gTxt} Egg  -  checked off!`, 'ok');
            }
            addJournal('🥚', `Received ${mName}${gTxt} Egg`);
            break;
          }
          const formKey = fmIdx > 0 ? `${sid}-${fmIdx}` : '';
          const verb = MON_EVENT_VERBS[String(msg.type)] || 'Received';
          applySyncedProfile(
            {
              caughtIds: insertSortedCopy(PF.caughtIds, ctx.indexSets.caught, sid),
              seenIds: insertSortedCopy(PF.seenIds, ctx.indexSets.seen, sid),
              shinySpeciesIds: isSh
                ? insertSortedCopy(PF.shinySpeciesIds, ctx.indexSets.shiny, sid)
                : PF.shinySpeciesIds,
              ownedForms: formKey ? appendUniqueCopy(PF.ownedForms, ctx.indexSets.ownedForms, formKey) : PF.ownedForms,
            },
            `${isSh ? '✨ SHINY ' : ''}${verb} ${mName}${gTxt}${mon.level ? ` (Lv ${mon.level})` : ''}`,
            { silent: true },
          );
          pfToast(`${isSh ? 'SHINY ' : ''}${verb} ${mName}${gTxt}  -  Pokédex updated!`, 'ok');
          if (isSh) {
            shOnLiveShinyCaught(sid);
          }
        }
        break;
      }
      case 'pokemon_evolved': {
        const toSp = normWireSpecies(msg.toSpecies);
        const fromSp = normWireSpecies(msg.fromSpecies);
        const fmIdx = Number(msg.form || 0);
        const evoGender = formatGenderSuffix(msg.gender);
        const isSh = Boolean(msg.shiny);
        if (toSp) {
          const toNm = dexLookup(toSp, fmIdx)?.n || `#${toSp}`;
          applySyncedProfile(
            {
              caughtIds: insertSortedCopy(PF.caughtIds, ctx.indexSets.caught, toSp),
              seenIds: insertSortedCopy(PF.seenIds, ctx.indexSets.seen, toSp),
              shinySpeciesIds: isSh
                ? insertSortedCopy(PF.shinySpeciesIds, ctx.indexSets.shiny, toSp)
                : PF.shinySpeciesIds,
            },
            `Evolved ${dexLookup(fromSp, 0)?.n || ''} into ${isSh ? '✨ SHINY ' : ''}${toNm}${evoGender}`,
            { silent: true },
          );
          pfToast(`Evolved into ${isSh ? 'SHINY ' : ''}${toNm}${evoGender}  -  Pokédex updated!`, 'ok');
        }
        break;
      }
      case 'item_obtained': {
        const delta = Number(msg.delta ?? 1);
        if (msg.itemId > 0 && delta > 0 && !ctx.getActiveBattle()) {
          pfAddUnique('ownedItemIds', ctx.indexSets.ownedItems, msg.itemId);
          const ms = (PF_DATA.megaStones || {})[String(msg.itemId)];
          if (ms) {
            pfAddUnique('ownedForms', ctx.indexSets.ownedForms, ms[0] + '-' + ms[1]);
          }
          const prevAdded = _lsBurst.newlyAdded.length;
          pfMarkPairList((sync.itemToTrk || {})[String(msg.itemId)], _lsBurst.newlyAdded, _lsBurst.newlyLabels);
          const zId = msg.zoneId !== null && msg.zoneId !== undefined ? msg.zoneId : PF.zoneId;
          if (zId !== null && zId !== undefined) {
            const zPairs = (sync.zoneItemToTrk || {})[zId + ':' + msg.itemId] || [];
            // Check first unchecked mp: pin for this (zone, item), plus all linked ki: entries in this zone
            let checkedMp = false;
            for (const pair of zPairs) {
              if (!pair?.[0] || TRK[pair[0]]) {
                continue;
              }
              if (pair[0].startsWith('mp:')) {
                if (!checkedMp) {
                  pfMarkTrk(pair[0], pair[1], _lsBurst.newlyAdded, _lsBurst.newlyLabels);
                  checkedMp = true;
                }
              } else {
                pfMarkTrk(pair[0], pair[1], _lsBurst.newlyAdded, _lsBurst.newlyLabels);
              }
            }
          }
          const inm = (PF_DATA.itemsById || {})[String(msg.itemId)]?.[0] || 'Item #' + msg.itemId;
          if (_lsBurst.newlyAdded.length > prevAdded && !_lsBurst.toastMsg) {
            _lsBurst.toastMsg = `Picked up ${inm}  -  checked off!`;
          }
          _lsBurst.journalEntries.push(['🎒', `Obtained ${inm}${delta > 1 ? ' ×' + delta : ''}`]);
          _lsBurst.dirtyPanels.add('kpis');
          _lsBurst.dirtyPanels.add('dashboard');
          _lsBurst.dirtyPanels.add('topbar');
          lsScheduleBurstFlush();
        }
        break;
      }
      case 'item_used': {
        const delta = Number(msg.delta ?? -1);
        if (msg.itemId > 0 && delta < 0) {
          const inm = (PF_DATA.itemsById || {})[String(msg.itemId)]?.[0] || 'Item #' + msg.itemId;
          const usedQty = Math.abs(delta);
          _lsBurst.journalEntries.push(['🎒', `Used ${inm}${usedQty > 1 ? ' ×' + usedQty : ''}`]);
          lsScheduleBurstFlush();
        }
        break;
      }
      case 'world_state_changed': {
        if (msg.season !== null && msg.season !== undefined) {
          const nextS = Number(msg.season);
          if (Number.isFinite(nextS) && nextS >= 0 && nextS <= 3) {
            const changed = PF.season !== nextS;
            PF.season = nextS;
            savePfState();
            if (typeof window.setGuideSeason === 'function') {
              window.setGuideSeason(nextS);
            }
            pfMarkDirty('zones', 'header', 'topbar');
            pfFlushDirtyPanels();
            if (changed) {
              const sLbl = SEASON_LABELS[nextS] || 'Season ' + nextS;
              addJournal(sLbl.split(' ')[0] || '🍂', `Season switched to ${sLbl.split(' ').slice(1).join(' ')}`);
              pfToast(`${sLbl}  -  seasonal encounters & teams updated`, 'ok');
            }
          }
        }
        break;
      }
      case 'save_loaded': {
        addJournal('💾', '3DS save loaded  -  refreshing snapshot');
        break;
      }
    }
  }

  function lsOpenWebSocket(url: string, seq: number, displayHint: string): void {
    if (seq !== _wsConnSeq || _wsIntentional) {
      return;
    }
    const conn: LiveSyncConnectionMeta = describeLiveSyncConnection(url);
    const isLanTls = conn.mode === 'lan-tls';
    const isCloud = conn.mode === 'cloud';
    const shortLbl =
      isLanTls && displayHint && displayHint !== conn.label ? `${displayHint} · ${conn.label}` : conn.label;
    _wsResolvedUrl = url;
    _wsMode = conn.mode;
    _wsSharedFollower = false;
    lsSetUi(
      'connecting',
      isLanTls
        ? `Connecting directly over LAN TLS (${shortLbl})…`
        : isCloud
          ? 'Connecting via Cloud Mirror (' + shortLbl + ')…'
          : 'Connecting to ' + url + '…',
    );
    const shared = openSharedLiveSocket(_lsBus, url, {
      onState: (state, errDetail, role) => {
        if (seq !== _wsConnSeq || _ws !== shared) {
          return;
        }
        _wsSharedFollower = role === 'follower';
        const sharedTag = role === 'follower' ? 'Shared tab · ' : '';
        if (state === 'live') {
          _wsReconnect.reset();
          _wsMode = conn.mode;
          lsSetUi(
            'live',
            isLanTls
              ? `${sharedTag}Direct LAN TLS · ${shortLbl}`
              : isCloud
                ? `${sharedTag}Live via Cloud Mirror · ${shortLbl}`
                : `${sharedTag}Connected to ${url}`,
          );
          return;
        }
        if (state === 'connecting') {
          lsSetUi(
            'connecting',
            isLanTls
              ? `Connecting directly over LAN TLS (${shortLbl})…`
              : isCloud
                ? 'Connecting via Cloud Mirror (' + shortLbl + ')…'
                : 'Connecting to ' + url + '…',
          );
          return;
        }
        if (state === 'error' && !_wsIntentional) {
          lsSetUi(
            'error',
            errDetail
              ? `WebSocket blocked or invalid URL (${errDetail}). Enter pokebw.local, a 3DS LAN IP, or Cloud Token.`
              : isLanTls
                ? `Could not reach 3DS at ${
                    conn.lanHost || conn.label
                  }. Check same Wi-Fi, LiveSync ON, DNS rebind, or Cloud Token.`
                : isCloud
                  ? 'Could not reach Cloud Mirror (' + shortLbl + '). Check 3DS Wi-Fi & C-Gear ONLINE.'
                  : 'Could not reach ' + url + '. Make sure C-Gear is ON and both devices are on the same Wi-Fi.',
          );
        }
      },
      onOpen: (role) => {
        if (seq !== _wsConnSeq || _ws !== shared) {
          return;
        }
        if (role === 'leader') {
          shared.send(JSON.stringify({ type: 'request_snapshot' }));
        }
        if (!isCloud && typeof ucDiscoverFromLiveSync === 'function') {
          void ucDiscoverFromLiveSync();
        }
      },
      onMessage: (raw) => {
        if (seq !== _wsConnSeq || _ws !== shared) {
          return;
        }
        lsHandleMessage({ data: raw });
      },
      onClose: (intentional) => {
        if (seq !== _wsConnSeq || _ws !== shared) {
          return;
        }
        _ws = null;
        _wsSharedFollower = false;
        ctx.setActiveBattle(null);
        pfUpdateLiveBar();
        if (intentional || _wsIntentional) {
          _wsResolvedUrl = '';
          lsSetUi('off', 'Disconnected.');
        } else {
          const delayMs = _wsReconnect.scheduleNext();
          const waitSec = Math.max(1, Math.round(delayMs / 1000));
          lsSetUi('error', `Connection closed  -  retrying in ${waitSec}s…`);
        }
      },
    });
    _ws = shared;
  }

  function lsConnect(hostOverride?: string | null): void {
    const seq = ++_wsConnSeq;
    if (hostOverride !== null && hostOverride !== undefined && String(hostOverride).trim() !== '') {
      _wsHost = String(hostOverride).trim();
      const inp = getInputEl('ls-host-input');
      if (inp) {
        const cloudM = /\/livesync\/([a-z0-9_-]+)\/?$/i.exec(_wsHost);
        if (
          cloudM?.[1] &&
          _wsHost.toLowerCase().includes(
            ucBase()
              .replace(/^https?:\/\//i, '')
              .toLowerCase(),
          )
        ) {
          inp.value = cloudM[1];
        } else if (/^ws:\/\//i.test(_wsHost)) {
          inp.value = _wsHost.replace(/^ws:\/\//i, '').replace(/\/ws$/i, '');
        } else {
          inp.value = _wsHost;
        }
      }
    } else {
      _wsHost = (getInputEl('ls-host-input')?.value || '').trim();
      if (!_wsHost && !lsIsHttpsPage()) {
        _wsHost = 'pokebw.local:8765';
      }
    }
    if (_wsHost) {
      try {
        localStorage.setItem(LS_HOST_KEY, _wsHost);
      } catch {
        /* ignore storage error */
      }
    }
    _wsIntentional = false;
    _wsDiscovering = false;
    _wsResolvedUrl = '';
    _wsReconnect.cancel();
    if (_ws) {
      try {
        _ws.close();
      } catch {
        /* ignore close error */
      }
      _ws = null;
    }

    // On HTTPS, resolve pokebw.local / *.local or blank input via same-WAN-IP LAN auto-discovery
    const mdnsHost = extractMdnsHost(_wsHost);
    if (lsIsHttpsPage() && (!_wsHost || mdnsHost)) {
      _wsDiscovering = true;
      lsSetUi('connecting', mdnsHost ? `Discovering ${mdnsHost} on your Wi-Fi…` : 'Discovering 3DS on your Wi-Fi…');
      void lsDiscoverLanDevice(mdnsHost).then((dev) => {
        if (seq !== _wsConnSeq || _wsIntentional) {
          return;
        }
        _wsDiscovering = false;
        if (!dev?.wssUrl) {
          lsSetUi(
            'error',
            'No 3DS found on this Wi-Fi. Turn LiveSync ON on your 3DS, scan the QR, or enter its IP / Cloud Token.',
          );
          return;
        }
        if (!_wsHost) {
          _wsHost = dev.mdns || dev.ip;
          const inp = getInputEl('ls-host-input');
          if (inp) {
            inp.value = _wsHost;
          }
          try {
            localStorage.setItem(LS_HOST_KEY, _wsHost);
          } catch {
            /* ignore storage error */
          }
        }
        lsOpenWebSocket(dev.wssUrl, seq, dev.mdns || mdnsHost || '');
      });
      return;
    }

    const url = lsWsUrl(_wsHost);
    if (!url) {
      lsSetUi('error', 'Enter pokebw.local, your 3DS LAN IP (e.g. 192.168.1.x), or Cloud Token (pokebw-…).');
      return;
    }
    if (lsIsHttpsPage() && /^ws:\/\//i.test(url) && !lsIsLoopbackWs(url)) {
      lsSetUi('error', 'HTTPS blocks ws://  -  enter pokebw.local, your 3DS LAN IP, a wss:// URL, or a Cloud Token.');
      return;
    }
    lsOpenWebSocket(url, seq, '');
  }

  async function lsPassiveAutoDiscover(preferredMdns: string, savedHost: string): Promise<void> {
    if (!lsIsHttpsPage()) {
      return;
    }
    if (_ws || _wsDiscovering || _wsIntentional || _wsReconnect.isPending()) {
      return;
    }
    const dev = await lsDiscoverLanDevice(preferredMdns || '');
    if (!dev?.wssUrl) {
      return;
    }
    if (_ws || _wsDiscovering || _wsIntentional || _wsReconnect.isPending()) {
      return;
    }
    // Probe /api/v1/health directly over LAN TLS before auto-connecting so sleeping 3DSes
    // Or routers blocking private-IP DNS never trigger false error banners on page load.
    try {
      const health = await Effect.runPromise(
        deviceJson<{ ok?: boolean }>(`${httpBaseFromWsUrl(dev.wssUrl)}/api/v1/health`, 2500),
      );
      if (health?.ok !== true) {
        return;
      }
    } catch {
      return;
    }
    if (_ws || _wsDiscovering || _wsIntentional || _wsReconnect.isPending()) {
      return;
    }
    const seq = ++_wsConnSeq;
    _wsHost = extractMdnsHost(savedHost) ? savedHost : dev.mdns || dev.ip;
    const inp = getInputEl('ls-host-input');
    if (inp) {
      inp.value = _wsHost;
    }
    try {
      localStorage.setItem(LS_HOST_KEY, _wsHost);
    } catch {
      /* ignore storage error */
    }
    lsOpenWebSocket(dev.wssUrl, seq, dev.mdns || '');
  }

  window.lsToggleConnect = function lsToggleConnect(): void {
    if (_ws || _wsReconnect.isPending() || _wsDiscovering) {
      _wsConnSeq++;
      _wsDiscovering = false;
      _wsResolvedUrl = '';
      _wsIntentional = true;
      _wsReconnect.reset();
      if (_ws) {
        try {
          _ws.close();
        } catch {
          /* ignore close error */
        }
        _ws = null;
      }
      ctx.setActiveBattle(null);
      pfUpdateLiveBar();
      lsSetUi('off', 'Disconnected.');
    } else {
      lsConnect();
    }
  };
  window.lsRequestSnapshot = function lsRequestSnapshot(): void {
    if (_ws?.isLive()) {
      _ws.send(JSON.stringify({ type: 'request_snapshot' }));
    }
  };
  window.lsFetchBoxes = function lsFetchBoxes(): void {
    if (_ws?.isLive()) {
      _ws.send(JSON.stringify({ type: 'get_boxes' }));
      addJournal('📦', 'Requested all 40 PC boxes from 3DS…');
    }
  };

  // Multi-session peer helpers (map-only overlays for additional 3DS consoles)
  function _readStoredPeers(): Array<StoredPeer> {
    try {
      const raw = localStorage.getItem(LS_PEERS_KEY);
      if (!raw) {
        return [];
      }
      const parsed = JSON.parse(raw);
      if (!Array.isArray(parsed)) {
        return [];
      }
      const out: Array<StoredPeer> = [];
      for (const item of parsed) {
        if (item && typeof item === 'object' && typeof item.id === 'string' && typeof item.host === 'string') {
          out.push({
            id: item.id,
            host: item.host,
            label: typeof item.label === 'string' && item.label ? item.label : item.host,
            color: typeof item.color === 'string' && item.color ? item.color : pickPeerColor(out.length),
          });
        }
      }
      return out.slice(0, MAX_PEER_SESSIONS);
    } catch {
      return [];
    }
  }

  function _saveStoredPeers(peers: ReadonlyArray<StoredPeer>): void {
    try {
      localStorage.setItem(LS_PEERS_KEY, JSON.stringify(peers));
    } catch {
      /* ignore storage error */
    }
  }

  function _handlePeerMessage(peerId: string, raw: string): void {
    let msg: any;
    try {
      msg = JSON.parse(raw);
    } catch {
      return;
    }
    if (!msg?.type) {
      return;
    }
    const sid = typeof msg.session === 'string' ? msg.session : undefined;
    switch (msg.type) {
      case 'hello': {
        upsertLivePeer({
          id: peerId,
          host: _peerRuntimes.get(peerId)?.spec.host ?? '',
          sessionId: sid,
          label:
            !_peerRuntimes.get(peerId)?.spec.label ||
            _peerRuntimes.get(peerId)?.spec.label === _peerRuntimes.get(peerId)?.spec.host
              ? typeof msg.hostname === 'string' && msg.hostname
                ? msg.hostname
                : undefined
              : undefined,
          connected: true,
          status: 'live',
        });
        break;
      }
      case 'snapshot': {
        if (msg.inGame === false) {
          upsertLivePeer({
            id: peerId,
            host: _peerRuntimes.get(peerId)?.spec.host ?? '',
            sessionId: sid,
            connected: true,
            status: 'live',
          });
          break;
        }
        const snapZone = msg.zoneId === null || msg.zoneId === undefined ? null : Number(msg.zoneId);
        const pp = msg.playerPos && typeof msg.playerPos === 'object' ? msg.playerPos : null;
        const snapPos =
          pp && Number.isFinite(Number(pp.x)) && Number.isFinite(Number(pp.y)) && Number.isFinite(Number(pp.z))
            ? {
                x: Number(pp.x),
                y: Number(pp.y),
                z: Number(pp.z),
                facing:
                  pp.facing !== null && pp.facing !== undefined && Number.isFinite(Number(pp.facing))
                    ? Number(pp.facing)
                    : null,
              }
            : null;
        const trainerName = typeof msg.trainer?.name === 'string' && msg.trainer.name ? msg.trainer.name : undefined;
        const spec = _peerRuntimes.get(peerId)?.spec;
        const autoLabel = !spec?.label || spec.label === spec.host ? trainerName : undefined;
        updateLivePeerZone({
          id: peerId,
          zoneId: snapZone,
          zoneName: snapZone !== null ? pfZoneName(snapZone) : '',
          sessionId: sid,
          label: autoLabel,
          connected: true,
          status: 'live',
          pos: snapPos,
        });
        break;
      }
      case 'zone_changed': {
        const zId = msg.zoneId === null || msg.zoneId === undefined ? null : Number(msg.zoneId);
        updateLivePeerZone({
          id: peerId,
          zoneId: zId,
          zoneName: zId !== null ? pfZoneName(zId) : '',
          sessionId: sid,
          connected: true,
          status: 'live',
          keepPosIfSameZone: true,
        });
        break;
      }
      case 'player_position': {
        if (msg.zoneId !== null && msg.zoneId !== undefined) {
          const zId = Number(msg.zoneId);
          updateLivePeerPos({
            id: peerId,
            zoneId: zId,
            x: Number(msg.x),
            y: Number(msg.y),
            z: Number(msg.z),
            facing: msg.facing === null || msg.facing === undefined ? null : Number(msg.facing),
            zoneName: pfZoneName(zId),
            sessionId: sid,
          });
        }
        break;
      }
      default:
        break;
    }
  }

  function _connectPeerRuntime(rt: PeerRuntime): void {
    const seq = ++rt.seq;
    rt.reconnect.cancel();
    if (rt.socket) {
      rt.socket.close();
      rt.socket = null;
    }
    const url = lsWsUrl(rt.spec.host);
    if (!url || (lsIsHttpsPage() && /^ws:\/\//i.test(url) && !lsIsLoopbackWs(url))) {
      upsertLivePeer({
        id: rt.spec.id,
        host: rt.spec.host,
        label: rt.spec.label,
        color: rt.spec.color,
        connected: false,
        status: 'error',
      });
      return;
    }
    upsertLivePeer({
      id: rt.spec.id,
      host: rt.spec.host,
      label: rt.spec.label,
      color: rt.spec.color,
      connected: false,
      status: 'connecting',
    });
    const sock = openSharedLiveSocket(_lsBus, url, {
      onState: (state) => {
        if (seq !== rt.seq || rt.socket !== sock) {
          return;
        }
        if (state === 'live') {
          rt.reconnect.reset();
        }
        upsertLivePeer({
          id: rt.spec.id,
          host: rt.spec.host,
          connected: state === 'live',
          status: state,
        });
      },
      onOpen: (role) => {
        if (seq !== rt.seq || rt.socket !== sock) {
          return;
        }
        if (role === 'leader') {
          sock.send(JSON.stringify({ type: 'request_snapshot' }));
        }
      },
      onMessage: (raw) => {
        if (seq !== rt.seq || rt.socket !== sock) {
          return;
        }
        _handlePeerMessage(rt.spec.id, raw);
      },
      onClose: (intentional) => {
        if (seq !== rt.seq || rt.socket !== sock) {
          return;
        }
        rt.socket = null;
        upsertLivePeer({
          id: rt.spec.id,
          host: rt.spec.host,
          connected: false,
          status: intentional ? 'off' : 'error',
        });
        if (!intentional && _peerRuntimes.has(rt.spec.id)) {
          rt.reconnect.scheduleNext();
        }
      },
    });
    rt.socket = sock;
  }

  function _syncPeersFromStorage(): void {
    const desired = _readStoredPeers();
    const desiredIds = new Set(desired.map((p) => p.id));
    for (const [id, rt] of _peerRuntimes) {
      if (!desiredIds.has(id)) {
        rt.seq++;
        rt.reconnect.reset();
        rt.socket?.close();
        rt.socket = null;
        _peerRuntimes.delete(id);
        removeLivePeer(id);
      }
    }
    for (const spec of desired) {
      if (!_peerRuntimes.has(spec.id)) {
        const rt: PeerRuntime = {
          spec,
          socket: null,
          seq: 0,
          reconnect: createReconnectController(() => {
            if (_peerRuntimes.has(spec.id)) {
              _connectPeerRuntime(rt);
            }
          }, liveSyncReconnectSchedule),
        };
        _peerRuntimes.set(spec.id, rt);
        _connectPeerRuntime(rt);
      }
    }
  }

  _lsBus.subscribe((msg) => {
    if (msg.kind === 'peers_sync') {
      _syncPeersFromStorage();
    }
  });
  _syncPeersFromStorage();

  window.lsAddPeer = function lsAddPeer(rawHost: string, rawLabel?: string): boolean {
    const host = String(rawHost || '').trim();
    if (!host) {
      pfToast('Enter a 3DS IP, hostname, or Cloud Token to watch', 'warn');
      return false;
    }
    const url = lsWsUrl(host);
    if (!url) {
      pfToast('Invalid 3DS host or Cloud Token', 'warn');
      return false;
    }
    const cur = _readStoredPeers();
    if (cur.length >= MAX_PEER_SESSIONS) {
      pfToast(`Up to ${MAX_PEER_SESSIONS} additional 3DS sessions can be watched at once`, 'warn');
      return false;
    }
    const normHost = host.toLowerCase();
    if (cur.some((p) => p.host.toLowerCase() === normHost)) {
      pfToast(`Already watching ${host}`, 'warn');
      return false;
    }
    const usedColors = new Set(cur.map((p) => p.color));
    let color = pickPeerColor(cur.length);
    for (let i = 0; i < 6; i++) {
      const cand = pickPeerColor(i);
      if (!usedColors.has(cand)) {
        color = cand;
        break;
      }
    }
    const id = `peer-${Date.now().toString(36)}-${Math.floor(Math.random() * 1e4).toString(36)}`;
    const label = String(rawLabel || '').trim() || host;
    const next: Array<StoredPeer> = [...cur, { id, host, label, color }];
    _saveStoredPeers(next);
    _syncPeersFromStorage();
    _lsBus.post({ kind: 'peers_sync', tabId: _lsBus.tabId });
    pfToast(`Watching ${label} on the map`, 'ok');
    return true;
  };

  window.lsRemovePeer = function lsRemovePeer(id: string): void {
    const next = _readStoredPeers().filter((p) => p.id !== id);
    _saveStoredPeers(next);
    _syncPeersFromStorage();
    _lsBus.post({ kind: 'peers_sync', tabId: _lsBus.tabId });
  };

  window.lsFocusPeerOnMap = lsFocusPeerOnMapImpl;
  window.lsDownload3dsSave = async function lsDownload3dsSave(): Promise<void> {
    if (_wsMode === 'cloud') {
      lsSetUi(
        'live',
        'Save backup requires Direct LAN  -  enter your 3DS LAN IP (e.g. 192.168.1.x) instead of Cloud Token.',
      );
      return;
    }
    try {
      const buf = new Uint8Array(await Effect.runPromise(deviceSave(`${lsHttpBase()}/api/v1/save`)));
      ctx.setLastRawSaveBytes(buf);
      await pfSaveBackupBytes(buf, `${PF.trainer || '3DS'}_livesync.sav`);
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([buf], { type: 'application/octet-stream' }));
      a.download = `boundless-b2-${(PF.trainer || 'trainer').replaceAll(/[^a-z0-9_-]/gi, '')}-${new Date().toISOString().slice(0, 10)}.sav`;
      a.click();
      setTimeout(() => {
        URL.revokeObjectURL(a.href);
      }, 5000);
      addJournal('💾', 'Downloaded wireless 3DS .sav backup & archived to Backup Vault');
    } catch (error) {
      lsSetUi('live', 'Save download failed: ' + getErrMessage(error));
    }
  };

  // 3b. 3DS LiveSync QR Code Scanner (Live Camera via Effect Scope + iOS HTTP Photo Capture)
  let _qrActive = false;
  let _qrCanvas: HTMLCanvasElement | null = null;
  let _qrCtx: CanvasRenderingContext2D | null = null;
  let _qrDetector: BarcodeDetectorInstance | null = null;
  let _qrNativeSupported: boolean | null = null;
  let _qrFacing = 'environment';
  let _qrRaf: ReturnType<typeof setTimeout> | null = null;
  const _qrCamera = createCameraSessionController();

  async function lsEnsureQrDetector(): Promise<BarcodeDetectorInstance | null> {
    if (_qrNativeSupported === false) {
      return null;
    }
    if (_qrDetector) {
      return _qrDetector;
    }
    const Ctor = window.BarcodeDetector;
    if (!Ctor) {
      _qrNativeSupported = false;
      return null;
    }
    try {
      if (typeof Ctor.getSupportedFormats === 'function') {
        const formats = await Ctor.getSupportedFormats();
        if (!Array.isArray(formats) || !formats.includes('qr_code')) {
          _qrNativeSupported = false;
          return null;
        }
      }
      _qrDetector = new Ctor({ formats: ['qr_code'] });
      _qrNativeSupported = true;
      return _qrDetector;
    } catch {
      _qrNativeSupported = false;
      _qrDetector = null;
      return null;
    }
  }

  function lsParseQrPayload(raw: string): string {
    return parseLiveSyncQrPayload(raw, lsResolveOpts());
  }

  function lsQrStopCamera(): void {
    _qrActive = false;
    if (_qrRaf) {
      clearTimeout(_qrRaf);
      _qrRaf = null;
    }
    Effect.runFork(_qrCamera.close);
    const vid = getVideoEl('ls-qr-video');
    if (vid) {
      try {
        vid.pause();
      } catch {
        /* ignore video pause error */
      }
      vid.srcObject = null;
    }
    const wrap = getEl('ls-qr-video-wrap');
    const bar = getEl('ls-qr-cam-bar');
    if (wrap) {
      wrap.hidden = true;
    }
    if (bar) {
      bar.hidden = true;
    }
  }

  function lsQrOnDecoded(rawText: string): boolean {
    const host = lsParseQrPayload(rawText);
    if (!host) {
      lsQrSetStatus(`Scanned QR did not contain a 3DS LiveSync address: "${String(rawText).slice(0, 64)}"`, 'is-err');
      return false;
    }
    const conn = describeLiveSyncConnection(lsWsUrl(host));
    let displayTarget = host;
    if (conn.mode === 'lan-tls') {
      displayTarget = `Direct LAN TLS (${conn.label})`;
    } else if (conn.mode === 'cloud') {
      displayTarget = 'Cloud Mirror (' + conn.label + ')';
    }
    lsQrSetStatus(`Found 3DS LiveSync: ${displayTarget}  -  connecting…`, 'is-ok');
    window.lsCloseQrScanner?.();
    lsConnect(host);
    if (typeof showGuideToast === 'function') {
      showGuideToast(`QR scanned  -  connecting via ${displayTarget}`);
    }
    return true;
  }

  async function lsDecodeQrBitmap(
    src: CanvasImageSource & ImageBitmapSource,
    srcW: number,
    srcH: number,
  ): Promise<string> {
    await __loadJsQr();
    // 1. Hardware BarcodeDetector if available
    const Ctor = window.BarcodeDetector;
    if (Ctor) {
      try {
        if (!_qrDetector) {
          _qrDetector = new Ctor({ formats: ['qr_code'] });
        }
        const dets = await _qrDetector.detect(src);
        if (dets && dets.length > 0 && dets[0]?.rawValue) {
          return dets[0].rawValue;
        }
      } catch {
        /* fall through to jsQR */
      }
    }
    if (!_qrCanvas) {
      _qrCanvas = document.createElement('canvas');
      _qrCtx = _qrCanvas.getContext('2d', { willReadFrequently: true });
    }
    if (!_qrCtx) {
      return '';
    }
    // 2. Multi-scale + center & bottom-right crop passes via embedded jsQR (matches 3DS C-Gear QR placement)
    const attempts = buildQrCropPasses(srcW, srcH);
    for (const a of attempts) {
      if (a.sw < 32 || a.sh < 32) {
        continue;
      }
      const scale = Math.min(1, a.maxDim / Math.max(a.sw, a.sh));
      const dw = Math.max(32, Math.round(a.sw * scale));
      const dh = Math.max(32, Math.round(a.sh * scale));
      _qrCanvas.width = dw;
      _qrCanvas.height = dh;
      _qrCtx.drawImage(src, a.sx, a.sy, a.sw, a.sh, 0, 0, dw, dh);
      const raw = lsDecodeCanvas(_qrCanvas, _qrCtx);
      if (raw) {
        return raw;
      }
    }
    return '';
  }

  async function lsDecodeQrImageFile(file: File | null | undefined): Promise<string> {
    if (!file) {
      return '';
    }
    if (typeof createImageBitmap === 'function') {
      try {
        const bmp = await createImageBitmap(file);
        try {
          const out = await lsDecodeQrBitmap(bmp, bmp.width, bmp.height);
          if (out) {
            return out;
          }
        } finally {
          if (typeof bmp.close === 'function') {
            bmp.close();
          }
        }
      } catch {
        /* fall back to Image decode */
      }
    }
    return Effect.runPromise(
      withObjectUrl(file, (url) =>
        Effect.flatMap(decodeImage(url), (img) =>
          Effect.tryPromise(() =>
            lsDecodeQrBitmap(img, img.naturalWidth || img.width, img.naturalHeight || img.height),
          ),
        ),
      ).pipe(Effect.orElseSucceed(() => '')),
    );
  }

  async function lsQrTick(): Promise<void> {
    const modal = getDialogEl('ls-qr-modal');
    if (!_qrActive || document.hidden || (modal && !isNativeDialogOpen(modal))) {
      if (_qrActive) {
        lsQrStopCamera();
      }
      return;
    }
    const vid = getVideoEl('ls-qr-video');
    if (vid && vid.readyState >= 2 && vid.videoWidth > 0) {
      const det = await lsEnsureQrDetector();
      if (!_qrActive || document.hidden || (modal && !isNativeDialogOpen(modal))) {
        if (_qrActive) {
          lsQrStopCamera();
        }
        return;
      }
      if (det) {
        try {
          const dets = await det.detect(vid);
          if (!_qrActive || document.hidden) {
            return;
          }
          if (dets && dets.length > 0 && dets[0]?.rawValue && lsQrOnDecoded(dets[0].rawValue)) {
            return;
          }
        } catch {
          // Fall back cleanly to jsQR if native BarcodeDetector fails at runtime
          _qrNativeSupported = false;
          _qrDetector = null;
          void __loadJsQr().catch(() => {
            /* ignore lazy load failure */
          });
        }
      } else {
        try {
          if (typeof window.jsQR !== 'function') {
            await __loadJsQr();
            if (!_qrActive || document.hidden) {
              return;
            }
          }
          if (!_qrCanvas) {
            _qrCanvas = document.createElement('canvas');
            _qrCtx = _qrCanvas.getContext('2d', { willReadFrequently: true });
          }
          if (_qrCtx) {
            const scale = Math.min(1, 800 / Math.max(vid.videoWidth, vid.videoHeight));
            const dw = Math.max(64, Math.round(vid.videoWidth * scale));
            const dh = Math.max(64, Math.round(vid.videoHeight * scale));
            _qrCanvas.width = dw;
            _qrCanvas.height = dh;
            _qrCtx.drawImage(vid, 0, 0, dw, dh);
            const raw = lsDecodeCanvas(_qrCanvas, _qrCtx);
            if (raw && lsQrOnDecoded(raw)) {
              return;
            }
          }
        } catch {
          /* ignore frame decode error */
        }
      }
    }
    if (_qrActive && !document.hidden && (!modal || isNativeDialogOpen(modal))) {
      _qrRaf = setTimeout(() => {
        void lsQrTick();
      }, 150);
    } else if (_qrActive) {
      lsQrStopCamera();
    }
  }

  async function lsQrStartCamera(): Promise<void> {
    lsQrStopCamera();
    if (!navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== 'function') {
      lsQrSetStatus(
        'Live viewfinder requires HTTPS/localhost. Tap "📸 Snap QR Photo" below to open your phone camera directly and scan the 3DS QR code.',
      );
      return;
    }
    const detPromise = lsEnsureQrDetector();
    void detPromise
      .then((det) => {
        if (!det) {
          void __loadJsQr().catch(() => {
            /* ignore lazy load failure */
          });
        }
      })
      .catch(() => {
        /* ignore detector probe failure */
      });
    lsQrSetStatus('Starting camera…');
    try {
      const handle = await Effect.runPromise(
        _qrCamera.acquire({
          video: { facingMode: { ideal: _qrFacing }, width: { ideal: 1280 }, height: { ideal: 720 } },
          audio: false,
        }),
      );
      const modal = getDialogEl('ls-qr-modal');
      if (!_qrCamera.isActive(handle.sessionId) || document.hidden || (modal && !isNativeDialogOpen(modal))) {
        lsQrStopCamera();
        return;
      }
      const vid = getVideoEl('ls-qr-video');
      const wrap = getEl('ls-qr-video-wrap');
      const bar = getEl('ls-qr-cam-bar');
      if (vid) {
        // CameraMediaProvider returns a real browser MediaStream when navigator.mediaDevices is active.
        vid.srcObject = handle.stream as MediaStream;
        await vid.play();
        if (!_qrCamera.isActive(handle.sessionId) || document.hidden || (modal && !isNativeDialogOpen(modal))) {
          lsQrStopCamera();
          return;
        }
      }
      if (wrap) {
        wrap.hidden = false;
      }
      if (bar) {
        bar.hidden = false;
      }
      _qrActive = true;
      lsQrSetStatus('Point at the 3DS C-Gear ONLINE QR code  -  scanning automatically…');
      void lsQrTick();
    } catch (error: any) {
      const cause = error?.cause ?? error;
      if (cause === 'superseded') {
        return;
      }
      lsQrStopCamera();
      lsQrSetStatus(
        'Camera unavailable (' +
          (cause?.name ? cause.name : 'blocked') +
          '). Tap "📸 Snap QR Photo" or "🖼 Pick QR Image" below instead.',
        'is-err',
      );
    }
  }

  window.lsOpenQrScanner = function lsOpenQrScanner(): void {
    const modal = getDialogEl('ls-qr-modal');
    if (!modal) {
      return;
    }
    openNativeDialog(modal);
    void lsQrStartCamera();
  };

  window.lsCloseQrScanner = function lsCloseQrScanner(): void {
    lsQrStopCamera();
    closeNativeDialog(getDialogEl('ls-qr-modal'));
  };

  window.lsQrSwitchCamera = function lsQrSwitchCamera(): void {
    _qrFacing = _qrFacing === 'environment' ? 'user' : 'environment';
    void lsQrStartCamera();
  };

  window.lsHandleQrFile = async function lsHandleQrFile(input: HTMLInputElement): Promise<void> {
    const file = input?.files?.[0];
    if (input) {
      input.value = '';
    }
    if (!file) {
      return;
    }
    lsQrSetStatus('Decoding QR code from photo…');
    try {
      const raw = await lsDecodeQrImageFile(file);
      if (!raw) {
        lsQrSetStatus(
          'No QR code detected in that photo. Try moving closer so the 3DS QR fills the frame and avoid glare.',
          'is-err',
        );
        return;
      }
      lsQrOnDecoded(raw);
    } catch (error) {
      lsQrSetStatus('Failed to read image: ' + getErrMessage(error, String(error)), 'is-err');
    }
  };

  ['uc-profile-modal', 'ls-qr-modal', 'uc-cfg-modal'].forEach((id) => {
    const dlg = getDialogEl(id);
    if (!dlg) {
      return;
    }
    const guardQrScroll = (e: Event): void => {
      if (!isNativeDialogOpen(dlg)) {
        return;
      }
      const targetEl = isElement(e.target) ? e.target : null;
      if (targetEl?.closest('.qr-modal-hdr')) {
        if (e.cancelable) {
          e.preventDefault();
        }
        return;
      }
      const body = targetEl?.closest('.qr-modal-body');
      if (!body || body.scrollHeight <= body.clientHeight + 1) {
        if (e.cancelable) {
          e.preventDefault();
        }
      }
    };
    dlg.addEventListener('wheel', guardQrScroll, { passive: false });
    dlg.addEventListener('touchmove', guardQrScroll, { passive: false });
    if (id === 'ls-qr-modal') {
      dlg.addEventListener('close', lsQrStopCamera);
    }
  });

  return {
    unova,
    isWsOpen: () => Boolean(_ws?.isLive()),
    sendWsJson: (payload: { type: string }) => {
      if (!_ws?.isLive()) {
        return false;
      }
      return _ws.send(JSON.stringify(payload));
    },
    lsIsHttpsPage,
    lsDefaultIdleMsg,
    lsHttpBase,
    lsWsUrl,
    lsDiscoverLanDevice,
    lsFlushBurst,
    lsHandleMessage,
    lsConnect,
    lsPassiveAutoDiscover,
    lsParseQrPayload,
    lsDecodeQrImageFile,
    onVisibilityHidden: () => {
      if (_qrActive) {
        lsQrStopCamera();
        lsQrSetStatus('Camera paused while tab was hidden  -  tap Switch Camera or reopen to scan.');
      }
    },
  };
}
