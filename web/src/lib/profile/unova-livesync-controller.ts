import { readStored, writeStored } from '../storage';
import { downloadBytes } from '../download';
import { setGuideEdition } from '../state.svelte';
import { setNuvemaStarter } from '../unwritten-starters';
import {
  UNWRITTEN_BW1_FLAG_BASE,
  UNWRITTEN_BW1_WORK_BASE,
  UNWRITTEN_WORK_CAMPAIGN_STAGE,
  UNWRITTEN_WORK_IDEOLOGY_CHOICE,
  evaluateUnwrittenProgress,
  resolveUnwrittenTrainerSync,
} from '../unwritten-sync';
import { badgeAtBit } from '../components/guide/badges';
import { trainerProgressEntry, battleTrainer } from '../guide/battle-records';
import { Effect } from 'effect';
import { isElement } from '../dom-guards';
import { decodeImage, withObjectUrl } from '../image-effects';
import {
  describeLiveSyncConnection,
  httpBaseFromWsUrl,
  isLanTlsWsUrl,
  isLoopbackWsUrl,
  normalizeSavedLanHost,
  parseLiveSyncQrPayload,
  parseSavedLanHosts,
  recordSavedLanHost,
  resolveLiveSyncWsUrl,
} from '../livesync-url';
import type { LiveSyncConnectionMeta, LiveSyncResolveOptions } from '../livesync-url';
import { closeNativeDialog, isNativeDialogOpen, openNativeDialog } from '../native-dialog';
import { deviceJson, deviceSave } from '../requests';
import { evaluateSpecialRules } from '../save-flags';
import {
  getLivePeersSnapshot,
  pickPeerColor,
  removeLivePeer,
  setLiveSessionMeta,
  setLiveSyncConnected,
  updateLivePeerPos,
  updateLivePeerZone,
  updateLivePlayerPos,
  updateLiveZone,
  upsertLivePeer,
} from '../live-location';
import { parseLiveSyncFrame } from '../livesync-bin';
import { createLiveSyncBus } from '../livesync-bus';
import type { LiveSyncRawFrame } from '../livesync-bus';
import { openSharedLiveSocket } from '../livesync-shared-socket';
import type { SharedLiveSocket } from '../livesync-shared-socket';
import { openMapAt } from '../open-map-at';
import {
  LIVESYNC_BURST_MS,
  createBurstCoalescer,
  createReconnectController,
  liveSyncReconnectSchedule,
} from './livesync-service';
import { buildQrCropPasses, createCameraSessionController } from './qr-scanner';
import {
  applyLiveBattleUpdate,
  formatGenderSuffix,
  normalizeLiveBattle,
  normalizeLiveSyncCapabilities,
  normalizeWireMon,
} from './battle-wire';
import { trainerIdFromFlag } from './save-parser';
import type { LiveBattleOpponent, LiveBattleState, ParsedMon, StoredBox, UnwrittenSaveSummary } from './save-parser';
import {
  LS_HOST_KEY,
  LS_PEERS_KEY,
  LS_RECENT_HOSTS_KEY,
  SEASON_LABELS,
  __loadJsQr,
  getButtonEl,
  getDialogEl,
  getEl,
  getErrMessage,
  getInputEl,
  getVideoEl,
  parseBitmap,
  recordJournal,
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
  openMapAt(peer?.zoneId, peer?.pos ?? null);
}

function lsReadRecentHosts(): Array<string> {
  try {
    return parseSavedLanHosts(readStored(LS_RECENT_HOSTS_KEY), readStored(LS_HOST_KEY));
  } catch {
    return [];
  }
}

function lsRememberVerifiedHost(hostOrWsUrl: string): void {
  const norm = normalizeSavedLanHost(hostOrWsUrl);
  if (!norm) {
    return;
  }
  try {
    const next = recordSavedLanHost(lsReadRecentHosts(), norm);
    writeStored(LS_RECENT_HOSTS_KEY, JSON.stringify(next));
    writeStored(LS_HOST_KEY, norm);
  } catch {
    /* ignore storage error */
  }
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

function lsDefaultIdleMsg(): string {
  return 'Ready · Scan the 3DS QR code or enter your 3DS LAN IP';
}

export function createUnovaLiveSyncController(ctx: ProfileRuntimeCtx): UnovaLiveSyncController {
  const { PF_DATA, TRK, setDifficulty, setStarter, showGuideToast } = ctx.deps;
  const PF = ctx.pf;
  const DEX_BASE_BY_NATIONAL_DEX = ctx.dexBaseByNationalDex;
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
  const romSpeciesToNationalDex = ctx.romSpeciesToNationalDex;
  const wireSpeciesToNationalDex = ctx.wireSpeciesToNationalDex;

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
  const ucDiscoverFromLiveSync = () => unova.ucDiscoverFromLiveSync();

  // 3. 3DS C-Gear LiveSync WebSocket + HTTP Client (Direct LAN TLS / LAN, shared across tabs)
  const _lsBus = createLiveSyncBus();
  let dayPeriod: number | undefined;
  let fieldWeather: number | undefined;
  let _ws: SharedLiveSocket | null = null;
  let _wsConnSeq = 0;
  let _wsHost = '';
  let _wsIntentional = false;
  let _wsMode = 'lan';
  let _wsResolvedUrl = '';
  let _wsSharedFollower = false;
  let _passiveProbeInFlight = false;
  let _lastPassiveProbeAt = 0;
  let _wsProtocol = 2;
  let _wsCapabilities = new Set<string>();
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
  function lsResolveOpts(): LiveSyncResolveOptions {
    return { isHttps: lsIsHttpsPage() };
  }
  function lsHttpBase(): string {
    const wsUrl = lsWsUrl();
    const fallback = _wsHost || getInputEl('ls-host-input')?.value || '';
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
    const isRetrying = state === 'error' && Boolean(_ws || _wsReconnect.isPending());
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

  function updateWorld(value?: number | null, weather?: number | null, flush = true) {
    const next = typeof value === 'number' && Number.isInteger(value) && value >= 0 && value <= 4 ? value : undefined;
    const nextWeather =
      typeof weather === 'number' && Number.isInteger(weather) && weather >= 0 && weather < 15 ? weather : undefined;
    if (dayPeriod !== next || fieldWeather !== nextWeather) {
      fieldWeather = nextWeather;
      dayPeriod = next;
      pfMarkDirty('zones');
      if (flush) {
        pfFlushDirtyPanels();
      }
    }
  }

  function lsHandleSnapshot(s: any): void {
    if (!s || s.inGame === false) {
      updateWorld();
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
      parseBitmap(dex.vanilla.caughtBytes ?? dex.vanilla.caughtHex, 1, 649).forEach((id) => {
        caught.add(id);
        seen.add(id);
      });
      parseBitmap(dex.vanilla.seenMaleBytes ?? dex.vanilla.seenMaleHex, 1, 649).forEach((id) => seen.add(id));
      parseBitmap(dex.vanilla.seenFemaleBytes ?? dex.vanilla.seenFemaleHex, 1, 649).forEach((id) => seen.add(id));
      parseBitmap(dex.vanilla.seenShinyMaleBytes ?? dex.vanilla.seenShinyMaleHex, 1, 649).forEach((id) => {
        seen.add(id);
        shiny.add(id);
      });
      parseBitmap(dex.vanilla.seenShinyFemaleBytes ?? dex.vanilla.seenShinyFemaleHex, 1, 649).forEach((id) => {
        seen.add(id);
        shiny.add(id);
      });
    }
    if (dex.extended) {
      parseBitmap(dex.extended.caughtBytes ?? dex.extended.caughtHex, 0, 1232).forEach((romSpecies) => {
        const nationalDex = romSpeciesToNationalDex(romSpecies);
        if (nationalDex > 0) {
          caught.add(nationalDex);
          seen.add(nationalDex);
        }
      });
      parseBitmap(dex.extended.seenMaleBytes ?? dex.extended.seenMaleHex, 0, 1232).forEach((romSpecies) => {
        const nationalDex = romSpeciesToNationalDex(romSpecies);
        if (nationalDex > 0) {
          seen.add(nationalDex);
        }
      });
      parseBitmap(dex.extended.seenFemaleBytes ?? dex.extended.seenFemaleHex, 0, 1232).forEach((romSpecies) => {
        const nationalDex = romSpeciesToNationalDex(romSpecies);
        if (nationalDex > 0) {
          seen.add(nationalDex);
        }
      });
      parseBitmap(dex.extended.seenShinyMaleBytes ?? dex.extended.seenShinyMaleHex, 0, 1232).forEach((romSpecies) => {
        const nationalDex = romSpeciesToNationalDex(romSpecies);
        if (nationalDex > 0) {
          seen.add(nationalDex);
          shiny.add(nationalDex);
        }
      });
      parseBitmap(dex.extended.seenShinyFemaleBytes ?? dex.extended.seenShinyFemaleHex, 0, 1232).forEach(
        (romSpecies) => {
          const nationalDex = romSpeciesToNationalDex(romSpecies);
          if (nationalDex > 0) {
            seen.add(nationalDex);
            shiny.add(nationalDex);
          }
        },
      );
      for (const f of dex.extended.forms || []) {
        const nationalDex = romSpeciesToNationalDex(f.species);
        if (!nationalDex) {
          continue;
        }
        const mask = (f.normalMask || 0) | (f.shinyMask || 0);
        for (let b = 0; b < 32; b++) {
          if (mask & (1 << b)) {
            forms.add(nationalDex + '-' + b);
          }
        }
        if (f.shinyMask) {
          shiny.add(nationalDex);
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
    const bagItems = [...items];
    if (s.extraTmBytes || s.extraTmHex) {
      parseBitmap(s.extraTmBytes ?? s.extraTmHex, 1024, 155).forEach((id) => items.add(id));
    }
    const own = s.ownedSummary || {};
    (own.shinies || []).forEach((x: any) => {
      const sp = wireSpeciesToNationalDex(x.species);
      if (sp) {
        shiny.add(sp);
      }
    });
    (own.forms || []).forEach((x: any) => {
      const sp = wireSpeciesToNationalDex(x.species);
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
      ? s.party.map((rawMon: any, idx: number) => normalizeWireMon(rawMon, wireSpeciesToNationalDex, idx))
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
    if (s.flags?.standardBytes || s.flags?.standardHex) {
      parseBitmap(s.flags.standardBytes ?? s.flags.standardHex, 0, 3072).forEach(addFlagBit);
    }
    if (s.flags?.extBytes || s.flags?.extHex) {
      parseBitmap(s.flags.extBytes ?? s.flags.extHex, 0x30_00, 1024).forEach(addFlagBit);
    }
    if (s.flags?.regionalBytes || s.flags?.regionalHex) {
      parseBitmap(s.flags.regionalBytes ?? s.flags.regionalHex, 0x34_00, 3072).forEach(addFlagBit);
    }
    if (s.flags?.regionalExtraBytes || s.flags?.regionalExtraHex) {
      parseBitmap(s.flags.regionalExtraBytes ?? s.flags.regionalExtraHex, 0x44_00, 512).forEach(addFlagBit);
    }

    // Unwritten Trilogy snapshot metadata + isolated BW1 flags/works (0x6000+)
    let unwritten: UnwrittenSaveSummary | null = null;
    if (s.unwritten && typeof s.unwritten === 'object') {
      const v3 = s.unwritten;
      const bw1StarterRaw = typeof v3.bw1Starter === 'string' ? v3.bw1Starter.toLowerCase() : null;
      const bw1Starter =
        bw1StarterRaw === 'snivy' || bw1StarterRaw === 'tepig' || bw1StarterRaw === 'oshawott' ? bw1StarterRaw : null;
      const bw1MegaStones: Array<number> = Array.isArray(v3.bw1MegaStones)
        ? (v3.bw1MegaStones as Array<unknown>).map(Number).filter((n) => Number.isInteger(n) && n > 0)
        : [];
      for (const iid of bw1MegaStones) {
        items.add(iid);
        const ms = megaStones[String(iid)];
        if (ms) {
          forms.add(ms[0] + '-' + ms[1]);
        }
      }
      if (v3.bw1FlagsBytes || v3.bw1FlagsHex) {
        parseBitmap(v3.bw1FlagsBytes ?? v3.bw1FlagsHex, UNWRITTEN_BW1_FLAG_BASE, 3072).forEach(addFlagBit);
      }
      unwritten = {
        version: Number(v3.version ?? 3),
        generation: Number(v3.generation ?? 0),
        era: v3.era === 'bw1' ? 'bw1' : 'bw2',
        bw1Started: Boolean(v3.bw1Started),
        bw1Completed: Boolean(v3.bw1Completed),
        campaignStage: Number(v3.campaignStage ?? 0),
        ideologyChoice: Number(v3.ideologyChoice ?? 0),
        irisCleared: Boolean(v3.irisCleared),
        bw1BadgeMask: Number(v3.bw1BadgeMask ?? 0),
        bw1Starter,
        bw1MegaRingClaimed: Boolean(v3.bw1MegaRingClaimed),
        bw1LibertyPassClaimed: Boolean(v3.bw1LibertyPassClaimed),
        bw1E4Cleared: Boolean(v3.bw1E4Cleared),
        bw1MegaStoneCount: Number(v3.bw1MegaStoneCount ?? bw1MegaStones.length),
        bw1MegaStones,
        bw1PlayerName: typeof v3.bw1PlayerName === 'string' ? v3.bw1PlayerName : '',
        memoryLinkActive: Boolean(v3.memoryLinkActive),
        vaultUnlocked: Boolean(v3.vaultUnlocked),
        vaultMonCount: Number(v3.vaultMonCount ?? 0),
        vaultClaimedCount: Number(v3.vaultClaimedCount ?? 0),
        act2FractureVaultActive: Boolean(v3.act2FractureVaultActive),
        dexSnapshotFlags: Number(v3.dexSnapshotFlags ?? 0),
        caughtStaticsLo: Number(v3.caughtStaticsLo ?? 0),
        caughtStaticsHi: Number(v3.caughtStaticsHi ?? 0),
      };
    }
    void setGuideEdition('unwritten');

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
    if (s.unwritten?.bw1WorksHex) {
      parseWorkHex(s.unwritten.bw1WorksHex, UNWRITTEN_BW1_WORK_BASE);
    }
    if (s.unwritten?.bw1Works && typeof s.unwritten.bw1Works === 'object') {
      for (const [k, v] of Object.entries(s.unwritten.bw1Works)) {
        const val = Number(v);
        if (val) {
          workVars[UNWRITTEN_BW1_WORK_BASE + Number(k)] = val;
        }
      }
    }
    if (s.vars && typeof s.vars === 'object') {
      for (const [k, v] of Object.entries(s.vars)) {
        workVars[Number(k)] = Number(v);
      }
    }
    if (unwritten?.campaignStage !== undefined && unwritten.campaignStage > 0) {
      workVars[UNWRITTEN_WORK_CAMPAIGN_STAGE] = unwritten.campaignStage;
    }
    if (unwritten?.ideologyChoice !== undefined && unwritten.ideologyChoice > 0) {
      workVars[UNWRITTEN_WORK_IDEOLOGY_CHOICE] = unwritten.ideologyChoice;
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

    const sameTrainer = PF.tid === s.trainer?.tid && PF.sid === s.trainer?.sid && PF.trainer === s.trainer?.name;
    const boxes: Record<number, StoredBox> = sameTrainer ? { ...PF.boxes } : {};
    if (s.boxesMeta && Array.isArray(s.boxesMeta.names)) {
      (s.boxesMeta.names as Array<string>).forEach((bn, bi) => {
        if (!boxes[bi]) {
          boxes[bi] = { name: bn || 'Box ' + (bi + 1), mons: [] };
        } else if (bn) {
          boxes[bi].name = bn;
        }
      });
    }

    const tower = s.tower;
    const run = tower?.run;
    const validTower = tower && [tower.black, tower.white].every((n) => Number.isInteger(n) && n >= 0 && n <= 10);
    const validRun =
      run &&
      Number.isInteger(run.floor) &&
      run.floor >= 0 &&
      run.floor < 19 &&
      Number.isInteger(run.room) &&
      Array.isArray(run.flags) &&
      run.flags.length === 5 &&
      run.flags.every(Number.isInteger);
    updateWorld(s.timeOfDay, s.location?.zoneId === s.zoneId ? s.location?.weather : undefined, false);
    ctx.setActiveBattle(normalizeLiveBattle(s.activeBattle || s.battle || null, wireSpeciesToNationalDex));
    const snapshotInput: SyncedProfileInput = {
      source: 'livesync',
      unwritten,
      memoryLink: unwritten?.memoryLinkActive ?? true,
      tower: validTower
        ? {
            black: tower.black,
            white: tower.white,
            run: validRun ? { floor: run.floor, room: run.room, flags: run.flags } : null,
          }
        : null,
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
      bagItems,
      trainerWins: [...trWins],
      activeFlags: [...activeFlags],
      workVars,
      grottoVisitedMask,
      completedTradeIds: [...completedTradeIds],
      party: normalizedParty,
      boxes,
      boxesTotal: s.boxesMeta?.total || 40,
    };
    applySyncedProfile(snapshotInput, `Synced live 3DS snapshot (${s.trainer?.name || 'Trainer'})`);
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
    if (runSpecial || runObj || runStory) {
      for (const [tk, lbl] of evaluateUnwrittenProgress({
        unwritten: PF.unwritten,
        activeFlags: ctx.indexSets.flags,
        workVars: PF.workVars || {},
        trainerWins: ctx.indexSets.trainerWins,
        visitedZones: ctx.indexSets.visitedZones,
        zoneId: PF.zoneId,
        johtoBadgeMask: PF.johtoBadgeMask || 0,
        ownedItemIds: ctx.indexSets.ownedItems,
        caughtIds: ctx.indexSets.caught,
      })) {
        pfMarkTrk(tk, lbl, added, labels);
      }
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
      for (const [icon, text] of journals) {
        recordJournal(PF, icon, text);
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
  };
  const MON_EVENT_VERBS: Record<string, string> = {
    pokemon_caught: 'Caught',
    egg_hatched: 'Hatched',
  };

  function lsHandleMessage(ev: { data: LiveSyncRawFrame }): void {
    const msg: any = parseLiveSyncFrame(ev.data);
    if (!msg?.type) {
      return;
    }
    const sync = PF_DATA.sync || {};
    if ((msg.type === 'item_obtained' || msg.type === 'item_used') && Number.isInteger(msg.itemId) && msg.itemId > 0) {
      const bag = new Set(PF.bagItems);
      const available = Number(msg.total ?? (msg.type === 'item_obtained' ? 1 : 0)) > 0;
      if (bag.has(msg.itemId) !== available) {
        if (available) {
          bag.add(msg.itemId);
        } else {
          bag.delete(msg.itemId);
        }
        PF.bagItems = [...bag];
        _lsBurst.dirtyPanels.add('zones');
        lsScheduleBurstFlush();
      }
    }
    switch (msg.type) {
      case 'hello': {
        _wsProtocol = Number(msg.protocol ?? 2) || 2;
        _wsCapabilities = normalizeLiveSyncCapabilities(msg.capabilities);
        const lsCard = getEl('pf-ls-card');
        if (lsCard) {
          lsCard.dataset['lsProtocol'] = String(_wsProtocol);
          lsCard.dataset['lsCapabilities'] = Array.from(_wsCapabilities).join(',');
        }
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
      case 'capabilities': {
        if (msg.protocol !== undefined) {
          _wsProtocol = Number(msg.protocol) || _wsProtocol;
        }
        _wsCapabilities = normalizeLiveSyncCapabilities(msg.capabilities);
        const lsCard = getEl('pf-ls-card');
        if (lsCard) {
          lsCard.dataset['lsProtocol'] = String(_wsProtocol);
          lsCard.dataset['lsCapabilities'] = Array.from(_wsCapabilities).join(',');
        }
        break;
      }
      case 'snapshot': {
        lsHandleSnapshot(msg);
        break;
      }
      case 'zone_changed': {
        updateWorld(dayPeriod, undefined, false);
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
        pfMarkDirty('topbar', 'header', 'zones');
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
        if (PF.unwritten?.era === 'bw1') {
          const choice = String(msg.starter).toLowerCase();
          if (choice === 'snivy' || choice === 'tepig' || choice === 'oshawott') {
            setNuvemaStarter(choice);
            addJournal('🌱', `Starter chosen: ${choice}${formatGenderSuffix(msg.gender)}`);
          }
          break;
        }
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
          if (PF.unwritten?.era === 'bw1') {
            PF.unwritten = { ...PF.unwritten, bw1BadgeMask: msg.unovaMask };
          }
        }
        if (msg.johtoMask !== null && msg.johtoMask !== undefined) {
          PF.johtoBadgeMask = msg.johtoMask;
        }
        const badgeIdx = Math.max(0, Number(msg.badge || 1) - 1);
        const rawReg = String(msg.region || '').toLowerCase();
        const isSinnohBadge = rawReg === 'sinnoh' || Number(msg.region) === 3;
        const SINNOH_BADGE_NAMES = ['Coal', 'Forest', 'Relic', 'Cobble', 'Fen', 'Mine', 'Icicle', 'Beacon'];
        const region = rawReg === 'johto' ? 'johto' : PF.unwritten?.era === 'bw1' ? 'bw1' : 'unova';
        const bName = isSinnohBadge
          ? SINNOH_BADGE_NAMES[badgeIdx] || `Sinnoh #${msg.badge || ''}`
          : badgeAtBit(PF_DATA, region, badgeIdx)?.name.replace(' Badge', '') || `#${msg.badge || ''}`;
        applySyncedProfile(PF, `Earned ${bName} Badge!`, { silent: true });
        pfToast(`Earned ${bName} Badge  -  Gym & chapter milestones checked!`, 'ok');
        break;
      }
      case 'flag_changed': {
        const rawFid = Number(msg.flagId || 0);
        // Normalize raw Act I (BW1) flags into the isolated 0x6000..0x6BFF bank so they never collide with Act II.
        const fid =
          PF.unwritten?.era === 'bw1' && rawFid >= 0x00_64 && rawFid < 3072 ? UNWRITTEN_BW1_FLAG_BASE + rawFid : rawFid;
        if (fid > 0 && msg.value) {
          pfAddUnique('activeFlags', ctx.indexSets.flags, fid);
          _lsBurst.dirtyPanels.add('zones');
          pfMarkPairList((sync.flagToTrk || {})[String(fid)], _lsBurst.newlyAdded, _lsBurst.newlyLabels);
          if (fid >= 0x3f_62 && fid <= 0x3f_69) {
            PF.johtoBadgeMask = (PF.johtoBadgeMask || 0) | (1 << (fid - 0x3f_62));
            _lsBurst.dirtyPanels.add('header');
            _lsBurst.dirtyPanels.add('topbar');
          }
          if (fid >= 2640 && fid <= 2659) {
            const gid = fid - 2640;
            PF.grottoVisitedMask = ((PF.grottoVisitedMask || 0) | (1 << gid)) >>> 0;
            pfMarkPairList((sync.grottoToTrk || {})[String(gid)], _lsBurst.newlyAdded, _lsBurst.newlyLabels);
          }
          const tid = trainerIdFromFlag(fid);
          if (tid > 0) {
            pfAddUnique('trainerWins', ctx.indexSets.trainerWins, tid);
            _lsBurst.dirtyPanels.add('trainers');
            const v3Tr = resolveUnwrittenTrainerSync(tid);
            if (v3Tr) {
              for (const [tk, lbl] of v3Tr.keys) {
                pfMarkTrk(tk, lbl, _lsBurst.newlyAdded, _lsBurst.newlyLabels);
              }
            }
            const bInfo = (sync.tidToBoss || {})[String(tid)];
            if (bInfo) {
              pfMarkTrk(`boss:${bInfo[0]}`, bInfo[1], _lsBurst.newlyAdded, _lsBurst.newlyLabels);
            } else if (!v3Tr) {
              const { key, label } = trainerProgressEntry(tid);
              pfMarkTrk(key, label, _lsBurst.newlyAdded, _lsBurst.newlyLabels);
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
        const rawVid = Number(msg.varId === null || msg.varId === undefined ? msg.workId || 0 : msg.varId);
        const vid =
          PF.unwritten?.era === 'bw1' && rawVid >= 0x40_20 && rawVid < 0x42_00
            ? UNWRITTEN_BW1_WORK_BASE + (rawVid - 0x40_00)
            : rawVid;
        const val = Number(msg.value || 0);
        if (vid > 0) {
          if (!PF.workVars || typeof PF.workVars !== 'object') {
            PF.workVars = {};
          }
          PF.workVars[vid] = val;
          if (vid === UNWRITTEN_WORK_CAMPAIGN_STAGE && PF.unwritten) {
            PF.unwritten = { ...PF.unwritten, campaignStage: val };
            _lsBurst.syncObjectives = true;
            _lsBurst.syncStoryEvents = true;
          } else if (vid === UNWRITTEN_WORK_IDEOLOGY_CHOICE && PF.unwritten) {
            PF.unwritten = { ...PF.unwritten, ideologyChoice: val };
            _lsBurst.syncStoryEvents = true;
          }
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
        const sp = wireSpeciesToNationalDex(msg.species);
        const trGender = formatGenderSuffix(msg.gender);
        if (sp > 0) {
          if (pfAddSortedUnique('caughtIds', ctx.indexSets.caught, sp)) {
            for (const [, name, , seasons] of PF_DATA.zoneDex ?? []) {
              const pool = seasons.flat();
              if (pool.includes(sp) && pool.every((id) => ctx.indexSets.caught.has(id))) {
                _lsBurst.journalEntries.push(['🗺', name + ' · 100%']);
              }
            }
          }
          pfAddSortedUnique('seenIds', ctx.indexSets.seen, sp);
          if (msg.shiny) {
            pfAddSortedUnique('shinySpeciesIds', ctx.indexSets.shiny, sp);
          }
          const b = DEX_BASE_BY_NATIONAL_DEX.get(sp);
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
            updateWorld(dayPeriod);
            pfUpdateLiveBar();
          }
        }
        break;
      }
      case 'script_started': {
        // Optional cutscene/story-event tracking: if zone has a non-trainer story event, highlight/sync gracefully
        if (msg.zoneId !== null && msg.zoneId !== undefined && PF.zoneId !== msg.zoneId) {
          PF.zoneId = msg.zoneId;
          updateWorld(dayPeriod);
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
          ? msg.party.map((rawMon: any, idx: number) => normalizeWireMon(rawMon, wireSpeciesToNationalDex, idx))
          : [];
        savePfState();
        pfMarkDirty('party', 'dashboard', 'livingdex', 'topbar', 'zones');
        pfFlushDirtyPanels();
        break;
      }
      case 'box_data':
      case 'box_changed': {
        if (msg.box !== null && msg.box !== undefined) {
          PF.boxes[msg.box] = {
            name: msg.name || 'Box ' + (msg.box + 1),
            mons: Array.isArray(msg.mons)
              ? msg.mons.map((rawMon: any, idx: number) => normalizeWireMon(rawMon, wireSpeciesToNationalDex, idx))
              : [],
          };
          _lsBurst.dirtyPanels.add('boxes');
          _lsBurst.dirtyPanels.add('zones');
          _lsBurst.dirtyPanels.add('livingdex');
          _lsBurst.dirtyPanels.add('dashboard');
          lsScheduleBurstFlush();
        }
        break;
      }
      case 'battle_start': {
        const battle = normalizeLiveBattle(msg, wireSpeciesToNationalDex);
        ctx.setActiveBattle(battle);
        pfUpdateLiveBar();
        if (battle?.kind === 'wild' && Array.isArray(battle.foe) && battle.foe.length > 0) {
          shOnLiveWildEncounter(battle.foe);
          pfScrollToActiveBattle(battle, false);
        } else if (battle?.kind === 'trainer' && Array.isArray(battle.trainers) && battle.trainers[0]) {
          const tid = battle.trainers[0];
          const bInfo = (sync.tidToBoss || {})[String(tid)];
          const tn = bInfo?.[1] || battleTrainer(String(tid))?.n || 'Trainer #' + tid;
          addJournal('⚔', `Battle started vs ${tn}`);
          pfScrollToActiveBattle(battle, false);
        }
        break;
      }
      case 'battle_update': {
        const nextBattle = applyLiveBattleUpdate(ctx.getActiveBattle(), msg, wireSpeciesToNationalDex);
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
              const v3Tr = resolveUnwrittenTrainerSync(trId);
              if (v3Tr) {
                for (const [tk, lbl] of v3Tr.keys) {
                  pfMarkTrk(tk, lbl, _lsBurst.newlyAdded, _lsBurst.newlyLabels);
                }
              }
              const bInfo = (sync.tidToBoss || {})[String(trId)];
              if (bInfo) {
                pfMarkTrk('boss:' + bInfo[0], bInfo[1], _lsBurst.newlyAdded, _lsBurst.newlyLabels);
              } else if (!v3Tr) {
                const { key, label } = trainerProgressEntry(trId);
                pfMarkTrk(key, label, _lsBurst.newlyAdded, _lsBurst.newlyLabels);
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
          _lsBurst.syncStoryEvents = true;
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
        const nationalDex = wireSpeciesToNationalDex(mon.species);
        const fmIdx = Number(mon.form || 0);
        const isSh = Boolean(mon.shiny);
        const gTxt = formatGenderSuffix(mon.gender ?? mon.g);
        if (nationalDex > 0) {
          const mName = dexLookup(nationalDex, fmIdx)?.n || `#${nationalDex}`;
          if (msg.type === 'egg_received') {
            const newlyAdded: Array<string> = [];
            const newlyLabels: Array<string> = [];
            pfMarkPairList((sync.spToTrk || {})[String(nationalDex)], newlyAdded, newlyLabels);
            if (newlyAdded.length > 0) {
              pfCommitTrkUpdates(newlyAdded);
              pfToast(`Received ${mName}${gTxt} Egg  -  checked off!`, 'ok');
            }
            addJournal('🥚', `Received ${mName}${gTxt} Egg`);
            break;
          }
          const formKey = fmIdx > 0 ? `${nationalDex}-${fmIdx}` : '';
          const verb = MON_EVENT_VERBS[String(msg.type)] || 'Received';
          applySyncedProfile(
            {
              caughtIds: insertSortedCopy(PF.caughtIds, ctx.indexSets.caught, nationalDex),
              seenIds: insertSortedCopy(PF.seenIds, ctx.indexSets.seen, nationalDex),
              shinySpeciesIds: isSh
                ? insertSortedCopy(PF.shinySpeciesIds, ctx.indexSets.shiny, nationalDex)
                : PF.shinySpeciesIds,
              ownedForms: formKey ? appendUniqueCopy(PF.ownedForms, ctx.indexSets.ownedForms, formKey) : PF.ownedForms,
            },
            `${isSh ? '✨ SHINY ' : ''}${verb} ${mName}${gTxt}${mon.level ? ` (Lv ${mon.level})` : ''}`,
            { silent: true },
          );
          pfToast(`${isSh ? 'SHINY ' : ''}${verb} ${mName}${gTxt}  -  Pokédex updated!`, 'ok');
          if (isSh) {
            shOnLiveShinyCaught(nationalDex);
          }
        }
        break;
      }
      case 'pokemon_evolved': {
        const toNationalDex = wireSpeciesToNationalDex(msg.toSpecies);
        const fromNationalDex = wireSpeciesToNationalDex(msg.fromSpecies);
        const fmIdx = Number(msg.form || 0);
        const evoGender = formatGenderSuffix(msg.gender);
        const isSh = Boolean(msg.shiny);
        if (toNationalDex) {
          const toNm = dexLookup(toNationalDex, fmIdx)?.n || `#${toNationalDex}`;
          applySyncedProfile(
            {
              caughtIds: insertSortedCopy(PF.caughtIds, ctx.indexSets.caught, toNationalDex),
              seenIds: insertSortedCopy(PF.seenIds, ctx.indexSets.seen, toNationalDex),
              shinySpeciesIds: isSh
                ? insertSortedCopy(PF.shinySpeciesIds, ctx.indexSets.shiny, toNationalDex)
                : PF.shinySpeciesIds,
            },
            `Evolved ${dexLookup(fromNationalDex, 0)?.n || ''} into ${isSh ? '✨ SHINY ' : ''}${toNm}${evoGender}`,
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
            // Identical pickups need the exact flag, even when only one pin remains unchecked.
            const ambiguous = zPairs.filter(([key]) => key.startsWith('mp:')).length > 1;
            for (const [key, label] of zPairs) {
              if (TRK[key] || (ambiguous && key.startsWith('mp:'))) {
                continue;
              }
              pfMarkTrk(key, label, _lsBurst.newlyAdded, _lsBurst.newlyLabels);
            }
          }
          const inm = (PF_DATA.itemsById || {})[String(msg.itemId)]?.[0] || 'Item #' + msg.itemId;
          if (_lsBurst.newlyAdded.length > prevAdded && !_lsBurst.toastMsg) {
            _lsBurst.toastMsg = `Picked up ${inm}  -  checked off!`;
          }
          _lsBurst.syncStoryEvents = true;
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
        updateWorld(msg.timeOfDay, undefined, false);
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
            if (changed) {
              const sLbl = SEASON_LABELS[nextS] || 'Season ' + nextS;
              addJournal(sLbl.split(' ')[0] || '🍂', `Season switched to ${sLbl.split(' ').slice(1).join(' ')}`);
              pfToast(`${sLbl}  -  seasonal encounters & teams updated`, 'ok');
            }
          }
        }
        pfFlushDirtyPanels();
        break;
      }
      case 'save_loaded': {
        updateWorld();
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
    const shortLbl =
      isLanTls && displayHint && displayHint !== conn.label ? `${displayHint} · ${conn.label}` : conn.label;
    _wsResolvedUrl = url;
    _wsMode = conn.mode;
    _wsSharedFollower = false;
    lsSetUi('connecting', isLanTls ? `Connecting directly over LAN TLS (${shortLbl})…` : 'Connecting to ' + url + '…');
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
          if (isLanTls) {
            lsRememberVerifiedHost(url);
          }
          lsSetUi('live', isLanTls ? `${sharedTag}Direct LAN TLS · ${shortLbl}` : `${sharedTag}Connected to ${url}`);
          return;
        }
        if (state === 'connecting') {
          lsSetUi(
            'connecting',
            isLanTls ? `Connecting directly over LAN TLS (${shortLbl})…` : 'Connecting to ' + url + '…',
          );
          return;
        }
        if (state === 'error' && !_wsIntentional) {
          lsSetUi(
            'error',
            errDetail
              ? `WebSocket blocked or invalid URL (${errDetail}). Enter your 3DS LAN IP (e.g. 10.0.0.46).`
              : isLanTls
                ? `Could not reach 3DS at ${
                    conn.lanHost || conn.label
                  }. Check same Wi-Fi, LiveSync ON, and router DNS rebind protection.`
                : 'Could not reach ' + url + '. Make sure C-Gear is ON and both devices are on the same Wi-Fi.',
          );
        }
      },
      onOpen: () => {
        if (seq !== _wsConnSeq || _ws !== shared) {
          return;
        }
        // 3DS server already pushes hello + snapshot automatically on WebSocket upgrade.
        if (typeof ucDiscoverFromLiveSync === 'function') {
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
        updateWorld();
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
        if (/^ws:\/\//i.test(_wsHost)) {
          inp.value = _wsHost.replace(/^ws:\/\//i, '').replace(/\/ws$/i, '');
        } else {
          inp.value = _wsHost;
        }
      }
    } else {
      _wsHost = (getInputEl('ls-host-input')?.value || '').trim();
    }
    if (_wsHost) {
      writeStored(LS_HOST_KEY, _wsHost);
    }
    _wsIntentional = false;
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

    const url = lsWsUrl(_wsHost);
    if (!url) {
      lsSetUi('error', 'Scan the 3DS QR code or enter your 3DS LAN IP (e.g. 192.168.1.x).');
      return;
    }
    if (lsIsHttpsPage() && /^ws:\/\//i.test(url) && !lsIsLoopbackWs(url)) {
      lsSetUi('error', 'HTTPS requires your 3DS LAN IP (e.g. 10.0.0.46) or a wss:// URL.');
      return;
    }
    lsOpenWebSocket(url, seq, '');
  }

  // Silent parallel Direct LAN TLS probe across the last 4 verified 3DS LAN IPs.
  async function lsPassiveAutoDiscover(): Promise<void> {
    if (!lsIsHttpsPage()) {
      return;
    }
    if (_ws || _wsIntentional || _wsReconnect.isPending() || _passiveProbeInFlight) {
      return;
    }
    const now = Date.now();
    if (now - _lastPassiveProbeAt < 3000) {
      return;
    }
    const candidates = lsReadRecentHosts();
    if (candidates.length === 0) {
      return;
    }
    const opts = lsResolveOpts();
    const probes: Array<Promise<{ host: string; wsUrl: string }>> = [];
    for (const host of candidates) {
      const wsUrl = resolveLiveSyncWsUrl(host, opts);
      if (!wsUrl || !isLanTlsWsUrl(wsUrl)) {
        continue;
      }
      const healthUrl = `${httpBaseFromWsUrl(wsUrl)}/api/v1/health`;
      probes.push(
        Effect.runPromise(deviceJson<{ ok?: boolean }>(healthUrl, 2000)).then((health) => {
          if (health?.ok === true) {
            return { host, wsUrl };
          }
          throw new Error();
        }),
      );
    }
    if (probes.length === 0) {
      return;
    }
    _passiveProbeInFlight = true;
    _lastPassiveProbeAt = now;
    let winner: { host: string; wsUrl: string } | null = null;
    try {
      winner = await Promise.any(probes);
    } catch {
      winner = null;
    } finally {
      _passiveProbeInFlight = false;
    }
    if (!winner || _ws || _wsIntentional || _wsReconnect.isPending()) {
      return;
    }
    const seq = ++_wsConnSeq;
    _wsHost = winner.host;
    const inp = getInputEl('ls-host-input');
    if (inp) {
      inp.value = _wsHost;
    }
    lsOpenWebSocket(winner.wsUrl, seq, '');
  }

  function lsWakeReconnect(): void {
    if (_wsIntentional) {
      return;
    }
    if (_ws) {
      return;
    }
    if (_wsReconnect.isPending() && _wsHost) {
      _wsReconnect.reset();
      lsConnect(_wsHost);
      return;
    }
    if (lsIsHttpsPage()) {
      _lastPassiveProbeAt = 0;
      void lsPassiveAutoDiscover();
    }
  }

  window.lsToggleConnect = function lsToggleConnect(): void {
    if (_ws || _wsReconnect.isPending()) {
      _wsConnSeq++;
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
      updateWorld();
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
      const raw = readStored(LS_PEERS_KEY);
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
    writeStored(LS_PEERS_KEY, JSON.stringify(peers));
  }

  function _handlePeerMessage(peerId: string, raw: LiveSyncRawFrame): void {
    const msg: any = parseLiveSyncFrame(raw);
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
      onOpen: () => {
        // 3DS server already pushes hello + snapshot automatically on WebSocket upgrade.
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
    try {
      const buf = new Uint8Array(await Effect.runPromise(deviceSave(`${lsHttpBase()}/api/v1/save`)));
      ctx.setLastRawSaveBytes(buf);
      await pfSaveBackupBytes(buf, `${PF.trainer || '3DS'}_livesync.sav`);
      downloadBytes(
        buf,
        `boundless-b2-${(PF.trainer || 'trainer').replaceAll(/[^a-z0-9_-]/gi, '')}-${new Date().toISOString().slice(0, 10)}.sav`,
      );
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
    const displayTarget = conn.mode === 'lan-tls' ? `Direct LAN TLS (${conn.label})` : host;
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
    liveWorld: () => (_ws?.isLive() ? { timeOfDay: dayPeriod, fieldWeather } : undefined),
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
    onVisibilityVisible: lsWakeReconnect,
    onNetworkOnline: lsWakeReconnect,
  };
}
