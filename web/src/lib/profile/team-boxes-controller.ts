import { t } from '../i18n';
import { Effect, Fiber } from 'effect';
import { EMPTY_BATTLE_HUD, liveBattleHud, liveOpponents } from '../live-opponents';
import type { LiveBattleHudState, LiveOpponent } from '../live-opponents';
import { clearLiveLocation, getLiveLocationSnapshot, pickPrimaryAtlasMapKey } from '../live-location';
import { MAPS_META, ensureCoreLoaded } from '../data';
import { ensureMapBoundsLoaded, getMapBoundsSync } from '../extras-data';
import {
  BATTLE_STATUS_LABELS,
  GENDER_GLYPHS,
  buildBattleMonPayload,
  formatGenderBadgeHtml,
  formatGenderSuffix,
  normalizeMonGender,
} from './battle-wire';
import type { BattleMonPayloadOpts, LiveBattleMon } from './battle-wire';
import { confirmation, profileChecks, profileTabs } from '../profile-controls.svelte';
import { G5_NAT_DISP, NATURE_LIST, TYPE_CHART, getNatureMultipliers } from '../damage-calc';
import { buildSingleBoxGrid, countPerfectIvs, filterAndSortBoxMons, flattenBoxes, sumIvs } from '../box-utils';
import type { BoxMonLookup, BoxSortMode, StoredBoxMon } from '../box-utils';
import type { DexEntry } from '../types';
import type { LiveBattleState, ParsedMon, ParsedSave } from './save-parser';
import {
  ALL_PANELS,
  GEN_RANGES,
  PF_STORE_KEY,
  trainerKey,
  SEASON_LABELS,
  fmtPlayHours,
  getButtonEl,
  getEl,
  getErrMessage,
  getInputEl,
  getSelectEl,
  popcount,
  setTextById,
} from './dom-helpers';
import type {
  ComboHandle,
  FileSystemFileHandleLike,
  ManualPartyMon,
  ProfileRuntimeCtx,
  TeamBoxesController,
} from './dom-helpers';

const BATTLE_KIND_MAP: Readonly<Record<string, 'wild' | 'trainer'>> = {
  wild: 'wild',
  trainer: 'trainer',
};

function formatBattleChipTooltip(
  name: string,
  mon: Partial<LiveBattleMon> | null,
  level: number,
  shortcut?: number,
): string {
  const parts: string[] = [];
  const gSym = mon?.gender === undefined ? '' : (GENDER_GLYPHS[mon.gender] ?? '');
  parts.push(`${mon?.shiny ? '✦ ' : ''}${name}${gSym}`);
  if (level > 0) {
    parts.push(`Lv ${level}`);
  }
  if (mon?.maxHp && mon.maxHp > 0) {
    parts.push(`HP ${mon.hp ?? 0}/${mon.maxHp}`);
  }
  const stLbl = mon?.status ? BATTLE_STATUS_LABELS[mon.status] : '';
  if (stLbl) {
    parts.push(stLbl);
  }
  if (mon?.activeSlot !== undefined && mon.activeSlot >= 0) {
    parts.push('Active');
  } else if (mon?.maxHp && mon.maxHp > 0 && (mon.hp ?? 0) <= 0) {
    parts.push('Fainted');
  }
  return `${parts.join(' · ')}${shortcut ? ` (${shortcut})` : ''}`;
}

function pfComputePartyStats(m: ParsedMon | ManualPartyMon, p: DexEntry) {
  const lv = m.level || 50;
  const natId = m.nature === null || m.nature === undefined ? 0 : Number(m.nature);
  const natNm = NATURE_LIST[natId] || 'Hardy';
  const pRaw = Math.floor(natId / 5);
  const mRaw = natId % 5;
  const pi = pRaw === mRaw ? -1 : (G5_NAT_DISP[pRaw] ?? -1);
  const mi = pRaw === mRaw ? -1 : (G5_NAT_DISP[mRaw] ?? -1);
  const ivs = Array.isArray(m.ivs) && m.ivs.length === 6 ? m.ivs : [31, 31, 31, 31, 31, 31];
  const evs = Array.isArray(m.evs) && m.evs.length === 6 ? m.evs : [0, 0, 0, 0, 0, 0];
  const bs = (p.st || [50, 50, 50, 50, 50, 50]).slice(0, 6);
  const stats = bs.map((b, i) => {
    if (i === 0) {
      const maxHp = m.maxHp ?? 0;
      if (maxHp > 0) {
        return maxHp;
      }
      if (b === 1) {
        return 1;
      }
      return Math.floor(((2 * b + (ivs[0] ?? 0) + Math.floor((evs[0] ?? 0) / 4)) * lv) / 100) + lv + 10;
    }
    const raw = Math.floor(((2 * b + (ivs[i] ?? 0) + Math.floor((evs[i] ?? 0) / 4)) * lv) / 100) + 5;
    if (i === pi) {
      return Math.floor(raw * 1.1);
    }
    if (i === mi) {
      return Math.floor(raw * 0.9);
    }
    return raw;
  });
  return { lv, natNm, pi, mi, ivs, evs, bs, stats };
}

export function createTeamBoxesController(ctx: ProfileRuntimeCtx): TeamBoxesController {
  const {
    PF_DATA,
    DEX,
    DEX_BY_I,
    MON_IMG,
    ITEM_ICONS = {},
    MOVES,
    TYPES,
    TRK,
    updateTrackerBtn,
    esc,
    tpill,
    catImg,
    getTrainers,
    getTrainerMons,
    getScaledMon,
    getShinyImg,
    openDexModal,
    openTrainerModal,
    setGuideView,
  } = ctx.deps;
  const PF = ctx.pf;
  const ALT_FORM_CATS = ctx.altFormCats;
  const dexLookup = ctx.dexLookup;
  const pfToast = ctx.pfToast;
  const savePfState = ctx.savePfState;
  const cancelPendingPfSave = ctx.cancelPendingPfSave;
  const pfRebuildIndexSets = ctx.pfRebuildIndexSets;
  const pfMarkDirty = ctx.pfMarkDirty;
  const pfFlushDirtyPanels = ctx.pfFlushDirtyPanels;
  const parseBb2Save = ctx.parseBb2Save;
  const applySyncedProfile = (
    next: Parameters<ProfileRuntimeCtx['sync']['applySyncedProfile']>[0],
    label?: string,
    opts?: { silent?: boolean; immediate?: boolean },
  ) => ctx.sync.applySyncedProfile(next, label, opts);
  const pfScrollToGuideAnchor = (anchorId: string, flashClass?: string, extraElId?: string) =>
    ctx.sync.pfScrollToGuideAnchor(anchorId, flashClass, extraElId);
  const pfScrollToActiveBattle = (battleMsg: LiveBattleState | null | undefined, force?: boolean) =>
    ctx.sync.pfScrollToActiveBattle(battleMsg, force);
  const pfSyncAutoFollowUi = () => ctx.sync.pfSyncAutoFollowUi();
  const pfSaveBackupBytes = (bytes: Uint8Array, label: string) => ctx.shinyVault.pfSaveBackupBytes(bytes, label);
  const calcLoadMonObjTo = (side: 'a' | 'b', m: ParsedMon | ManualPartyMon, srcLabel?: string) =>
    ctx.calc.calcLoadMonObjTo(side, m, srcLabel);
  const lsFlushBurst = () => ctx.liveSync.lsFlushBurst();

  function pfZoneName(zid: number | null | undefined): string {
    if (zid === null || zid === undefined) {
      return ' - ';
    }
    const z = (PF_DATA.zones || {})[String(zid)];
    return z ? z[0] : 'Unknown Area';
  }
  function pfBuildBattleMonPayload(bm: LiveBattleMon, p: DexEntry, label: string, opts?: BattleMonPayloadOpts) {
    const payloadDeps: Parameters<typeof buildBattleMonPayload>[3] = {
      moves: MOVES,
    };
    if (PF_DATA.itemsById) {
      payloadDeps.itemsById = PF_DATA.itemsById;
    }
    if (PF_DATA.abilities) {
      payloadDeps.abilities = PF_DATA.abilities;
    }
    return buildBattleMonPayload(bm, p, label, payloadDeps, opts);
  }

  function makeBattleChip(
    bm: LiveBattleMon,
    slot: number,
    label: string,
    opts?: {
      kind?: string | undefined;
      tid?: number | undefined;
      slotKey?: string | undefined;
      partyIdx?: number | undefined;
      md?: string | undefined;
      mg?: number | undefined;
      fallbackAb?: string | undefined;
      fallbackMvs?: ReadonlyArray<number> | undefined;
      shortcut?: number | undefined;
    },
  ): LiveOpponent | null {
    const mon = dexLookup(bm.species, bm.form || 0);
    if (!mon) {
      return null;
    }
    const sprite =
      (bm.shiny && typeof getShinyImg === 'function' ? getShinyImg(mon.s) : MON_IMG[mon.s]) || MON_IMG[mon.s] || '';
    const maxHp = bm.maxHp || 0;
    const hp = bm.hp ?? 0;
    const hpPct = maxHp > 0 ? Math.max(0, Math.min(100, Math.round((hp / maxHp) * 100))) : -1;
    const status = bm.status || 0;
    const statusLabel = status ? BATTLE_STATUS_LABELS[status] || '' : '';
    const displayName = bm.nickname && bm.isNicknamed ? bm.nickname : mon.n;
    return {
      slot,
      name: opts?.kind === 'party' ? displayName : mon.n,
      sprite,
      level: bm.level || 0,
      gender: bm.gender,
      shiny: Boolean(bm.shiny),
      active: bm.activeSlot >= 0,
      activeSlot: bm.activeSlot,
      fainted: maxHp > 0 && hp <= 0,
      hp,
      maxHp,
      hpPct,
      status,
      statusLabel,
      isPartner: Boolean(bm.isPartner),
      tooltip: formatBattleChipTooltip(displayName, bm, bm.level || 0, opts?.shortcut),
      open: () => {
        if (bm.hasFullDetails) {
          const payload = pfBuildBattleMonPayload(bm, mon, label, opts);
          openDexModal(mon.i, '', undefined, payload);
        } else {
          openDexModal(mon.i, opts?.slotKey);
        }
      },
    };
  }

  function buildLiveBattleHud(battle: LiveBattleState | null): LiveBattleHudState {
    if (!battle) {
      return EMPTY_BATTLE_HUD;
    }
    const mons = getTrainerMons();
    const trainers = battle.trainers || [];
    const primaryTid = trainers[0] ? Number(trainers[0]) : undefined;
    const keys = trainers.flatMap((tid) => getTrainers()[String(tid)]?.k || []);
    const foesRaw: Array<LiveBattleMon | null> =
      battle.foe && battle.foe.length > 0
        ? battle.foe
        : battle.opponents && battle.opponents.length > 0
          ? battle.opponents
          : keys.map(() => null);

    let battleLabel = '';
    let battleTitle = '';
    let isShiny = false;
    let isWild = false;
    let trainerName = '';

    if (battle.kind === 'trainer' && primaryTid) {
      const bInfo = (PF_DATA.sync?.tidToBoss || {})[String(primaryTid)];
      const tr = getTrainers()[String(primaryTid)];
      trainerName = bInfo?.[1] || (tr ? tr.n : `Trainer #${primaryTid}`);
      battleLabel = trainerName;
      battleTitle = `Open battle modal: ${trainerName}`;
    }

    const allyRaw = Array.isArray(battle.ally) ? battle.ally : [];
    const allyLabel = PF.trainer ? `${PF.trainer}'s Team` : 'Your Team';
    const allyTeam: LiveOpponent[] = allyRaw.flatMap((bm, idx) => {
      const chip = makeBattleChip(bm, idx + 1, bm.isPartner ? 'Partner' : allyLabel, {
        kind: 'party',
        partyIdx: bm.isPartner ? undefined : bm.slot,
      });
      return chip ? [chip] : [];
    });
    const activeAllies = allyTeam
      .filter((a) => a.active && !a.fainted)
      .sort((a, b) => (a.activeSlot ?? 0) - (b.activeSlot ?? 0));

    const available = new Set(keys);
    const foeChips: LiveOpponent[] = foesRaw.slice(0, 6).flatMap((opp, index) => {
      const key = keys[index];
      const keyMon = key ? mons[key] : undefined;
      const mon = opp ? dexLookup(opp.species, opp.form || 0) : keyMon ? DEX_BY_I[keyMon.i] : null;
      if (!mon) {
        return [];
      }
      const matches = (k: string | undefined): boolean => Boolean(k && available.has(k) && mons[k]?.i === mon.i);
      const slotKey = matches(key) ? key : keys.find(matches);
      if (slotKey) {
        available.delete(slotKey);
      }
      const slotTm = slotKey ? mons[slotKey] : undefined;
      const slotScaled = slotTm ? getScaledMon(slotTm) : undefined;
      const slotTid = slotKey ? Number(slotKey.split(':')[0]) || primaryTid : primaryTid;
      const slotTrainerName =
        battle.kind === 'trainer' && slotTid
          ? (PF_DATA.sync?.tidToBoss || {})[String(slotTid)]?.[1] ||
            getTrainers()[String(slotTid)]?.n ||
            trainerName ||
            `Trainer #${slotTid}`
          : trainerName;
      if (opp && opp.hasFullDetails) {
        const chip = makeBattleChip(
          opp,
          index + 1,
          battle.kind === 'wild' ? 'Wild Encounter' : slotTrainerName || 'Opponent',
          {
            kind: battle.kind === 'wild' ? 'party' : undefined,
            tid: battle.kind === 'trainer' ? slotTid : undefined,
            slotKey,
            md: battle.kind === 'trainer' ? slotScaled?.md || 'Live Battle' : undefined,
            mg: !mon.m && slotScaled?.mg ? slotScaled.mg : undefined,
            fallbackAb: slotScaled?.ab,
            fallbackMvs: slotScaled?.mvs,
            shortcut: index + 1,
          },
        );
        return chip ? [chip] : [];
      }
      const lv = opp?.level || (slotScaled ? slotScaled.lv : 0);
      const sprite =
        (opp?.shiny && typeof getShinyImg === 'function' ? getShinyImg(mon.s) : MON_IMG[mon.s]) || MON_IMG[mon.s] || '';
      const maxHp = opp?.maxHp || 0;
      const hp = opp?.hp ?? 0;
      const hpPct = maxHp > 0 ? Math.max(0, Math.min(100, Math.round((hp / maxHp) * 100))) : -1;
      return [
        {
          slot: index + 1,
          name: mon.n,
          sprite,
          level: lv,
          gender: opp?.gender ?? 2,
          shiny: Boolean(opp?.shiny),
          active: (opp?.activeSlot ?? -1) >= 0,
          activeSlot: opp?.activeSlot ?? -1,
          fainted: maxHp > 0 && hp <= 0,
          hp,
          maxHp,
          hpPct,
          status: opp?.status || 0,
          statusLabel: opp?.status ? BATTLE_STATUS_LABELS[opp.status] || '' : '',
          tooltip: formatBattleChipTooltip(mon.n, opp, lv, index + 1),
          open: () => openDexModal(mon.i, slotKey),
        },
      ];
    });

    let wildMon: LiveOpponent | null = null;
    if (battle.kind === 'wild' && foeChips.length > 0) {
      const leadWild = foeChips.find((o) => o.shiny) || foeChips.find((o) => o.active) || foeChips[0];
      if (leadWild) {
        wildMon = leadWild;
        isWild = true;
        isShiny = Boolean(foeChips.some((o) => o.shiny));
        const extra = foeChips.length > 1 ? ` +${foeChips.length - 1}` : '';
        const lvTxt = leadWild.level ? ` Lv ${leadWild.level}` : '';
        battleLabel = `${leadWild.name}${extra}${lvTxt}`;
        battleTitle = leadWild.tooltip || `Open live wild details: ${leadWild.name}`;
      }
    }

    const opponents = battle.kind === 'wild' && foeChips.length === 1 ? [] : foeChips;

    return {
      active: Boolean(battleLabel || opponents.length > 0),
      kind: (battle.kind && BATTLE_KIND_MAP[battle.kind]) || '',
      style: battle.style || 'single',
      turn: battle.turn || 0,
      isWild,
      isShiny,
      label: battleLabel,
      title: battleTitle,
      wildMon,
      activeAllies,
      allyTeam,
      opponents,
    };
  }

  function pfUpdateLiveBar(): void {
    const activeBattle = ctx.getActiveBattle();
    const hud = buildLiveBattleHud(activeBattle);
    liveBattleHud.set(hud);
    liveOpponents.set(hud.opponents);

    const locEl = getEl('ls-live-loc');
    const seasonEl = getEl('ls-season-pill');
    const bBtn = getButtonEl('ls-battle-btn');
    const tbBtn = getButtonEl('tb-live-battle');
    const tbTxt = getEl('tb-lb-txt');
    const sPill = getEl('ls-synced-pill');
    const zoneName = PF.zoneId !== null && PF.zoneId !== undefined ? pfZoneName(PF.zoneId) : 'Connected';
    if (locEl) {
      locEl.textContent = zoneName;
    }
    const compactZone = getEl('ls-zone-name');
    if (compactZone) {
      compactZone.textContent = zoneName.replace(/ \(.+\)$/, '');
      if (compactZone.parentElement) {
        compactZone.parentElement.title = 'Jump to ' + zoneName;
      }
    }
    if (seasonEl) {
      const sLbl = PF.season !== null && PF.season !== undefined ? (SEASON_LABELS[PF.season] ?? '') : '';
      if (sLbl) {
        seasonEl.textContent = sLbl;
        seasonEl.hidden = false;
      } else {
        seasonEl.hidden = true;
      }
    }
    const lsSessionSynced = ctx.getLsSessionSynced();
    if (sPill) {
      if (lsSessionSynced > 0) {
        sPill.innerHTML = `<svg class="ui-ic ui-ic-emerald" aria-hidden="true"><use href="#ic-check"/></svg><span>${
          lsSessionSynced
        }<span class="synced-label"> synced</span></span>`;
        sPill.title = lsSessionSynced + ' synced';
        sPill.hidden = false;
      } else {
        sPill.hidden = true;
      }
    }
    pfSyncAutoFollowUi();
    if (bBtn) {
      if (hud.label) {
        bBtn.title = hud.title;
        bBtn.classList.toggle('is-wild', hud.isWild);
        bBtn.classList.toggle('is-shiny', hud.isShiny);
        bBtn.hidden = false;
      } else {
        bBtn.classList.remove('is-wild', 'is-shiny');
        bBtn.hidden = true;
      }
      bBtn.parentElement?.toggleAttribute('data-has-battle', Boolean(hud.label));
    }
    if (tbBtn) {
      if (hud.label) {
        if (tbTxt) {
          tbTxt.textContent = hud.label;
        }
        tbBtn.title = hud.title;
        tbBtn.classList.toggle('is-wild', hud.isWild);
        tbBtn.classList.toggle('is-shiny', hud.isShiny);
        tbBtn.hidden = false;
      } else {
        tbBtn.classList.remove('is-wild', 'is-shiny');
        tbBtn.hidden = true;
      }
    }
  }
  window.pfJumpLiveZone = function pfJumpLiveZone(): void {
    if (PF.zoneId === null || PF.zoneId === undefined) {
      return;
    }
    const z = (PF_DATA.zones || {})[String(PF.zoneId)];
    if (z?.[1]) {
      pfScrollToGuideAnchor(z[1], 'ls-battle-hi');
    } else {
      setGuideView('guide');
    }
  };
  window.pfOpenLiveMap = function pfOpenLiveMap(): void {
    const loc = getLiveLocationSnapshot();
    const zid = loc.zoneId ?? PF.zoneId;
    if (zid === null || zid === undefined) {
      (window as any).openWorldMapModal?.();
      return;
    }
    const openForZid = () => {
      const bounds = getMapBoundsSync();
      const mapKey = pickPrimaryAtlasMapKey(zid, loc.pos, bounds, MAPS_META);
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
        .then(openForZid)
        .catch(() => {
          (window as any).openWorldMapModal?.();
        });
      return;
    }
    openForZid();
  };
  window.pfOpenLiveBattleModal = function pfOpenLiveBattleModal(): void {
    const activeBattle = ctx.getActiveBattle();
    if (!activeBattle) {
      return;
    }
    if (activeBattle.kind === 'trainer' && activeBattle.trainers?.[0]) {
      const tid = Number(activeBattle.trainers[0]);
      if (typeof openTrainerModal === 'function' && getTrainers()[String(tid)]) {
        openTrainerModal(tid);
      } else {
        pfScrollToActiveBattle(activeBattle, true);
      }
    } else if (activeBattle.kind === 'wild') {
      const foes = activeBattle.foe?.length ? activeBattle.foe : activeBattle.opponents || [];
      const opp = foes.find((o) => o?.shiny) || foes.find((o) => (o?.activeSlot ?? -1) >= 0) || foes[0];
      if (!opp) {
        return;
      }
      const dm = dexLookup(opp.species, opp.form || 0);
      if (dm && typeof openDexModal === 'function') {
        if (opp.hasFullDetails) {
          const payload = pfBuildBattleMonPayload(opp, dm, 'Wild Encounter', { kind: 'party' });
          openDexModal(dm.i, '', undefined, payload);
        } else {
          openDexModal(dm.i, '', undefined, null, false, undefined, Boolean(opp.shiny));
        }
      }
    }
  };
  window.pfOpenLiveBattle = window.pfOpenLiveBattleModal;

  // 4. Local File Import + File System Access API Auto-Sync
  let _fileHandle: FileSystemFileHandleLike | null = null;
  let _filePollFiber: Fiber.Fiber<never, never> | null = null;
  let _filePickerOpen = false;
  let _lastFileMtime = 0;

  async function pfImportSaveBytes(bytes: Uint8Array, fileName: string): Promise<ParsedSave | null> {
    const msgEl = getEl('sav-msg');
    const pill = getEl('sav-status-pill');
    try {
      const parsed = parseBb2Save(bytes);
      ctx.setLastRawSaveBytes(bytes);
      ctx.setLastRawSaveName(fileName || 'bb2-save.sav');
      applySyncedProfile(parsed, `Imported ${fileName} (${parsed.trainer}, ${parsed.caughtIds.length} caught)`, {
        immediate: true,
      });
      if (pill) {
        pill.className = 'pf-pill is-ok';
        pill.textContent = fileName;
      }
      if (msgEl) {
        const boxTotal = Object.values(parsed.boxes || {}).reduce((a, b) => a + b.mons.length, 0);
        msgEl.textContent = `Loaded ${parsed.trainer} (ID ${parsed.tid}) · ${parsed.caughtIds.length} caught · ${popcount(parsed.unovaBadgeMask) + popcount(parsed.johtoBadgeMask)} badges · ${boxTotal} PC Pokémon.`;
      }
      if (!(await pfSaveBackupBytes(bytes, fileName))) {
        pfToast(t('error.indexedDb'), 'warn');
      }
      return parsed;
    } catch (error) {
      if (pill) {
        pill.className = 'pf-pill is-err';
        pill.textContent = 'Import Error';
      }
      if (msgEl) {
        msgEl.textContent = getErrMessage(error, String(error));
      }
      return null;
    }
  }

  window.pfHandleSaveInput = async function pfHandleSaveInput(inp: HTMLInputElement): Promise<void> {
    const f = inp?.files?.[0];
    if (!f) {
      return;
    }
    const buf = new Uint8Array(await f.arrayBuffer());
    await pfImportSaveBytes(buf, f.name);
    inp.value = '';
  };

  function stopFileAutoSync(statusMsg?: string, toastMsg?: string, toastKind?: string): void {
    const btn = getButtonEl('pf-autosync-btn');
    const msgEl = getEl('sav-msg');
    if (_filePollFiber) {
      const fiber = _filePollFiber;
      _filePollFiber = null;
      Effect.runFork(Fiber.interrupt(fiber));
    }
    _fileHandle = null;
    if (btn) {
      btn.innerHTML =
        '<svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-trade"/></svg><span>Auto-Sync</span>';
    }
    if (msgEl && statusMsg) {
      msgEl.textContent = statusMsg;
    }
    if (toastMsg) {
      pfToast(toastMsg, toastKind || 'warn');
    }
  }

  window.pfToggleFileAutoSync = async function pfToggleFileAutoSync(): Promise<void> {
    const btn = getButtonEl('pf-autosync-btn');
    const msgEl = getEl('sav-msg');
    if (_filePollFiber) {
      stopFileAutoSync('File Auto-Sync paused.');
      return;
    }
    if (_filePickerOpen) {
      return;
    }
    if (typeof window.showOpenFilePicker !== 'function') {
      if (btn) {
        btn.hidden = true;
      }
      return;
    }
    _filePickerOpen = true;
    try {
      const picked = await window.showOpenFilePicker({
        types: [
          {
            description: 'Boundless Black 2 Saves',
            accept: { 'application/octet-stream': ['.sav', '.dsv', '.srm'] },
          },
        ],
        multiple: false,
      });
      const h = picked[0];
      if (!h) {
        return;
      }
      _fileHandle = h;
      let consecutiveErrors = 0;
      const pollOnce = async (): Promise<void> => {
        if (_fileHandle !== h || document.hidden) {
          return;
        }
        const f = await _fileHandle.getFile();
        consecutiveErrors = 0;
        if (_fileHandle === h && f.lastModified !== _lastFileMtime) {
          const bytes = new Uint8Array(await f.arrayBuffer());
          if (_fileHandle !== h) {
            return;
          }
          await pfImportSaveBytes(bytes, f.name);
          if (_fileHandle === h) {
            _lastFileMtime = f.lastModified;
          }
        }
      };
      _lastFileMtime = 0;
      await pollOnce();
      // Slow reads must finish before the next poll can start.
      _filePollFiber = Effect.runFork(
        Effect.forever(
          Effect.gen(function* pollSave() {
            yield* Effect.sleep('3 seconds');
            if (document.hidden || _fileHandle !== h) {
              return;
            }
            yield* Effect.promise(async () => {
              try {
                await pollOnce();
              } catch (error: any) {
                consecutiveErrors += 1;
                const errName = error?.name || error?.cause?.name || '';
                const isPermOrMissing =
                  errName === 'NotAllowedError' || errName === 'SecurityError' || errName === 'NotFoundError';
                if (isPermOrMissing || consecutiveErrors >= 3) {
                  const detail = isPermOrMissing
                    ? 'File permission was revoked or the save file was moved.'
                    : 'Save file could no longer be read.';
                  stopFileAutoSync(`Auto-Sync stopped: ${detail}`, `File Auto-Sync stopped: ${detail}`, 'warn');
                }
              }
            });
          }),
        ),
      );
      if (btn) {
        btn.textContent = '⏹ Stop Auto-Sync';
      }
    } catch (error: any) {
      if (error?.name !== 'AbortError' && msgEl) {
        msgEl.textContent = 'Auto-Sync error: ' + getErrMessage(error);
      }
    } finally {
      _filePickerOpen = false;
    }
  };

  function pfResetSyncedData(opts?: { onlyIfSynced?: boolean; silent?: boolean }): void {
    const hadSynced =
      (PF.source !== null && PF.source !== undefined) ||
      (PF.trainer !== null && PF.trainer !== undefined) ||
      (PF.tid !== null && PF.tid !== undefined) ||
      (PF.caughtIds && PF.caughtIds.length > 0) ||
      (PF.seenIds && PF.seenIds.length > 0) ||
      (PF.shinySpeciesIds && PF.shinySpeciesIds.length > 0) ||
      (PF.ownedForms && PF.ownedForms.length > 0) ||
      (PF.ownedItemIds && PF.ownedItemIds.length > 0) ||
      (PF.trainerWins && PF.trainerWins.length > 0) ||
      Boolean(PF.unovaBadgeMask) ||
      Boolean(PF.johtoBadgeMask) ||
      PF.firstLeague ||
      PF.johtoLeague;
    if (opts?.onlyIfSynced && !hadSynced) {
      return;
    }
    lsFlushBurst();
    cancelPendingPfSave();
    if (PF.source && PF.journal.length) {
      (PF.journals ??= {})[trainerKey(PF)] = PF.journal;
      PF.journal = [];
    }
    PF.source = null;
    PF.trainer = null;
    PF.tid = null;
    PF.sid = null;
    PF.money = null;
    PF.playSeconds = 0;
    PF.difficulty = null;
    PF.starter = null;
    PF.zoneId = null;
    PF.season = null;
    PF.caughtIds = [];
    PF.seenIds = [];
    PF.shinySpeciesIds = [];
    PF.ownedForms = [];
    PF.ownedItemIds = [];
    PF.bagItems = [];
    PF.trainerWins = [];
    PF.activeFlags = [];
    PF.workVars = {};
    PF.grottoVisitedMask = 0;
    PF.completedTradeIds = [];
    PF.visitedZones = [];
    PF.party = [];
    PF.boxes = {};
    PF.unovaBadgeMask = 0;
    PF.johtoBadgeMask = 0;
    PF.tower = null;
    PF.firstLeague = false;
    PF.johtoLeague = false;
    clearLiveLocation();
    pfRebuildIndexSets();
    if (
      opts?.silent &&
      !Object.keys(PF.journals ?? {}).length &&
      (!PF.manualParty || PF.manualParty.length === 0) &&
      (!PF.journal || PF.journal.length === 0)
    ) {
      try {
        localStorage.removeItem(PF_STORE_KEY);
      } catch {
        /* ignore storage error */
      }
    } else {
      savePfState({ immediate: true });
    }
    pfMarkDirty(...ALL_PANELS);
    pfFlushDirtyPanels();
  }

  window.pfClearSyncedData = function pfClearSyncedData(): void {
    confirmation.current = {
      title: 'Clear imported data?',
      message: 'Clear imported save / LiveSync data from Profile? Your guide progress will stay intact.',
      action: 'Clear data',
      accept: () => {
        pfResetSyncedData();
      },
    };
  };

  // 5. Profile Dashboard Renderers (Trainer Card, KPIs, Badges, Gen, Alt-Forms)
  function pfGetMergedCaughtSet(): Set<number> {
    const s = new Set<number>(PF.caughtIds || []);
    for (const p of DEX) {
      if ((p.f ?? 0) === 0 && TRK[`mon:${p.i}`]) {
        s.add(p.d);
      }
    }
    return s;
  }

  function pfSyncTopDot(lsState?: string): void {
    const dot = getEl('tb-sync-dot');
    if (!dot) {
      return;
    }
    dot.className = 'tb-sync-dot';
    if (lsState === 'live' || ctx.liveSync.isWsOpen()) {
      dot.classList.add('is-live');
    } else if (lsState === 'connecting') {
      dot.classList.add('is-connecting');
    } else if (PF.source === 'save' || PF.source === 'livesync') {
      dot.classList.add('is-sav');
    }
  }

  const PF_SOURCE_PILL_CLS: Record<string, string> = {
    livesync: 'is-ok',
    save: 'is-warn',
  };
  const PF_SOURCE_PILL_TXT: Record<string, string> = {
    livesync: '📡 3DS LiveSync',
    save: '💾 Save Imported',
  };
  const PF_SOURCE_SUB_TXT: Record<string, string> = {
    livesync: 'Live connected to 3DS C-Gear · Pokédex, Party, Boxes, Badges & Location sync automatically',
    save: 'Imported from your Boundless Black 2 save file',
  };

  function pfRenderHeaderCard(): void {
    document.documentElement.toggleAttribute('data-has-trainer', Boolean(PF.source));
    setTextById('pf-tc-ava', PF.gender === 1 ? '🎀' : '🧢');
    setTextById('pf-tc-name', (PF.source && PF.trainer) || 'Trainer Profile');
    setTextById('pf-kv-tid', PF.tid === null || PF.tid === undefined ? ' - ' : String(PF.tid).padStart(5, '0'));
    setTextById('pf-kv-time', fmtPlayHours(PF.playSeconds));
    setTextById('pf-kv-money', PF.money === null || PF.money === undefined ? ' - ' : '₽' + PF.money.toLocaleString());
    const curDiff = PF.difficulty || document.documentElement.dataset['diff'] || 'normal';
    const curSt = PF.starter || document.documentElement.dataset['starter'] || 'none';
    setTextById(
      'pf-kv-mode',
      curDiff.charAt(0).toUpperCase() +
        curDiff.slice(1) +
        (curSt === 'none' ? '' : ' · ' + curSt.charAt(0).toUpperCase() + curSt.slice(1)),
    );
    setTextById('pf-kv-loc', pfZoneName(PF.zoneId));
    getEl('pf-star-u')?.classList.toggle('on', Boolean(PF.firstLeague));
    getEl('pf-star-j')?.classList.toggle('on', Boolean(PF.johtoLeague));
    const pill = getEl('pf-source-pill');
    if (pill) {
      pill.hidden = !PF.source;
      const src = PF.source || '';
      pill.className = `pf-pill ${PF_SOURCE_PILL_CLS[src] || ''}`;
      pill.textContent = PF_SOURCE_PILL_TXT[src] || '';
    }
    const clr = getEl('pf-clear-sync-btn');
    if (clr) {
      clr.hidden = !PF.source;
    }
    const sub = getEl('pf-tc-sub');
    if (sub) {
      sub.textContent = PF_SOURCE_SUB_TXT[PF.source || ''] || '';
    }
  }

  function pfGetProgressBreakdown() {
    const caught = pfGetMergedCaughtSet();
    const seen = new Set<number>([...(PF.seenIds || []), ...caught]);
    const shinies = new Set<number>(PF.shinySpeciesIds || []);
    const forms = new Set<string>(PF.ownedForms || []);
    const altCatDefs: ReadonlyArray<readonly [string, Array<DexEntry>]> = [
      ['Alolan', ALT_FORM_CATS.alolan],
      ['Galarian', ALT_FORM_CATS.galarian],
      ['Hisuian', ALT_FORM_CATS.hisuian],
      ['Paldean', ALT_FORM_CATS.paldean],
      ['Mega Stones', ALT_FORM_CATS.mega],
      ['G-Max Stones', ALT_FORM_CATS.gmax],
      ['Other Forms', ALT_FORM_CATS.other],
    ];
    let altFormsCount = 0;
    let altFormsTotal = 0;
    const altCats = altCatDefs.map(([lbl, arr]) => {
      const list = arr || [];
      const got = list.filter((p) => forms.has(`${p.d}-${p.f ?? 0}`) || Boolean(TRK['mon:' + p.i])).length;
      altFormsCount += got;
      altFormsTotal += list.length;
      return { lbl, got, tot: list.length };
    });
    const gens = GEN_RANGES.map(([lbl, lo, hi]) => {
      const tot = hi - lo + 1;
      let got = 0;
      for (let id = lo; id <= hi; id++) {
        if (caught.has(id)) {
          got++;
        }
      }
      return { lbl, got, tot };
    });
    const specMap = PF_DATA.special || {};
    const specialDefs: ReadonlyArray<readonly [string, Array<number> | undefined, string]> = [
      ['Legendaries', specMap['legend'], 'is-gold'],
      ['Mythicals', specMap['mythical'], 'is-purple'],
      ['Ultra Beasts', specMap['ub'], 'is-blue'],
      ['Paradox', specMap['paradox'], 'is-green'],
    ];
    const special = specialDefs.map(([lbl, ids, cls]) => ({
      lbl,
      got: (ids || []).filter((id) => caught.has(id)).length,
      tot: (ids || []).length,
      cls,
    }));
    const zoneDex = PF_DATA.zoneDex || [];
    const zonesDone = zoneDex.filter((z) => {
      const allSp = new Set(z[3].flat());
      return allSp.size > 0 && [...allSp].every((id) => caught.has(id));
    }).length;
    const defeatedTrKeys = new Set<string>();
    const _tkFn =
      typeof window.trkKeyForTid === 'function' ? window.trkKeyForTid : (tid: number): string => `tr:${tid}`;
    for (const tid of PF.trainerWins || []) {
      const tk = _tkFn(tid);
      if (tk) {
        defeatedTrKeys.add(tk);
      }
    }
    if (typeof TRK === 'object' && TRK) {
      Object.keys(TRK).forEach((k) => {
        if (TRK[k] && (k.startsWith('tr:') || k.startsWith('boss:'))) {
          defeatedTrKeys.add(k);
        }
      });
    }
    return {
      source: PF.source,
      trainer: PF.trainer || '',
      caughtCount: caught.size,
      seenCount: seen.size,
      shinyCount: shinies.size,
      shinyTotal: 1025,
      altFormsCount,
      altFormsTotal,
      unovaBadgeMask: PF.unovaBadgeMask || 0,
      johtoBadgeMask: PF.johtoBadgeMask || 0,
      trainersDone: defeatedTrKeys.size,
      trainersTotal: PF_DATA.totalTrainers || 1139,
      uniqueItemsOwned: (PF.ownedItemIds || []).length,
      zonesDone,
      zonesTotal: zoneDex.length,
      gens,
      special,
      altCats,
    };
  }

  function pfRenderKpis(): void {
    if (typeof updateTrackerBtn === 'function') {
      updateTrackerBtn();
    }
    const gm = getEl('guide-modal');
    if (
      gm &&
      gm.classList.contains('is-open') &&
      gm.dataset['mtype'] === 'tracker' &&
      typeof window.openTrackerModal === 'function'
    ) {
      window.openTrackerModal(true);
    }
  }

  let _teamViewMode = 'auto'; // 'auto' | 'synced' | 'planner'
  let _covSelectedType = -1;
  let _plannerCombo: ComboHandle | null = null;

  function pfActiveParty(): Array<ParsedMon | ManualPartyMon> {
    if (PF.party && PF.party.length > 0) {
      return PF.party;
    }
    return PF.manualParty || [];
  }

  function pfDisplayedTeam(): { team: Array<ParsedMon | ManualPartyMon>; isPlanner: boolean; hasSynced: boolean } {
    const hasSynced = Boolean(PF.party && PF.party.length);
    if (_teamViewMode === 'planner') {
      return { team: PF.manualParty || [], isPlanner: true, hasSynced };
    }
    if (_teamViewMode === 'synced') {
      return { team: PF.party || [], isPlanner: false, hasSynced };
    }
    return hasSynced
      ? { team: PF.party, isPlanner: false, hasSynced: true }
      : { team: PF.manualParty || [], isPlanner: true, hasSynced: false };
  }

  window.pfSetTeamMode = function pfSetTeamMode(mode: string): void {
    _teamViewMode = mode === 'planner' ? 'planner' : 'synced';
    pfRenderParty();
  };

  window.pfCopySyncedToPlanner = function pfCopySyncedToPlanner(): void {
    if (!(PF.party && PF.party.length > 0)) {
      pfToast('No synced party loaded yet to clone.', 'warn');
      return;
    }
    PF.manualParty = PF.party.slice(0, 6).map((m) => ({
      species: m.species,
      form: m.form || 0,
      level: m.level || 50,
      gender: normalizeMonGender(m.gender),
      shiny: Boolean(m.shiny),
      nickname: m.nickname || '',
      heldItem: m.heldItem || 0,
      ability: m.ability === null || m.ability === undefined ? null : m.ability,
      nature: m.nature === null || m.nature === undefined ? 0 : m.nature,
      ivs: Array.isArray(m.ivs) ? m.ivs.slice(0, 6) : [31, 31, 31, 31, 31, 31],
      evs: Array.isArray(m.evs) ? m.evs.slice(0, 6) : [0, 0, 0, 0, 0, 0],
      moves: Array.isArray(m.moves) ? m.moves.slice(0, 4) : [],
    }));
    _teamViewMode = 'planner';
    savePfState({ immediate: true });
    pfRenderParty();
    pfMarkDirty('topbar', 'dashboard');
    pfFlushDirtyPanels();
    pfToast(`Cloned ${PF.manualParty.length} synced Pokémon into Team Planner!`);
  };

  window.pfSelectCovType = function pfSelectCovType(ti: number): void {
    _covSelectedType = _covSelectedType === ti || ti < 0 ? -1 : ti;
    pfRenderParty();
  };

  window.pfUpdatePlannerLevel = function pfUpdatePlannerLevel(idx: number, lv: string | number): void {
    const slot = PF.manualParty?.[idx];
    if (!slot) {
      return;
    }
    slot.level = Math.max(1, Math.min(100, Number(lv) || 50));
    savePfState({ immediate: true });
    pfRenderParty();
    pfMarkDirty('topbar');
    pfFlushDirtyPanels();
  };

  function pfBuildCustomMonPayload(
    m: ParsedMon | ManualPartyMon,
    p: DexEntry,
    label: string,
  ): {
    kind: string;
    tr: string;
    nick: string;
    lv: number;
    ab: string;
    it: string;
    itKey: string;
    mvs: Array<number>;
    st: Array<number>;
    bs: Array<number>;
    nat: string;
    pi: number;
    mi: number;
    iv: Array<number>;
    ev: Array<number>;
    sh: number;
    gender?: number;
    hp?: number;
    maxHp?: number;
    partyIdx?: number;
  } {
    const itemsById = PF_DATA.itemsById || {};
    const abilities = PF_DATA.abilities || [];
    const itemInfo = m.heldItem ? itemsById[String(m.heldItem)] : null;
    const abNm = (m.ability !== null && m.ability !== undefined && abilities[m.ability]) || p.ab?.[0] || '';
    const mvIds = (m.moves || []).filter((mid) => mid > 0 && Boolean(MOVES[mid])).slice(0, 4);
    const sp = pfComputePartyStats(m, p);
    const out: {
      kind: string;
      tr: string;
      nick: string;
      lv: number;
      ab: string;
      it: string;
      itKey: string;
      mvs: Array<number>;
      st: Array<number>;
      bs: Array<number>;
      nat: string;
      pi: number;
      mi: number;
      iv: Array<number>;
      ev: Array<number>;
      sh: number;
      gender?: number;
      hp?: number;
      maxHp?: number;
      partyIdx?: number;
    } = {
      kind: 'party',
      tr: label,
      nick: m.nickname || '',
      lv: sp.lv,
      ab: abNm,
      it: itemInfo ? itemInfo[0] : '',
      itKey: itemInfo ? itemInfo[1] : '',
      mvs: mvIds,
      st: sp.stats,
      bs: sp.bs,
      nat: sp.natNm,
      pi: sp.pi,
      mi: sp.mi,
      iv: sp.ivs,
      ev: sp.evs,
      sh: m.shiny ? 1 : 0,
    };
    if (!m.egg && m.gender !== undefined && m.gender !== null) {
      out.gender = normalizeMonGender(m.gender);
    }
    if (m.maxHp && m.maxHp > 0) {
      out.hp = m.hp ?? m.maxHp;
      out.maxHp = m.maxHp;
    }
    return out;
  }

  window.pfOpenPartyMonDetails = function pfOpenPartyMonDetails(idx: number): void {
    const { team, isPlanner } = pfDisplayedTeam();
    const m = team[idx];
    if (!m) {
      return;
    }
    const p = dexLookup(m.species, m.form);
    if (!p) {
      return;
    }
    const label = isPlanner ? 'Team Planner' : PF.trainer ? `${PF.trainer}'s Party` : 'Active Party';
    const payload = pfBuildCustomMonPayload(m, p, label);
    payload.partyIdx = idx;
    openDexModal(p.i, '', undefined, payload);
  };

  function pfRenderParty(): void {
    const grid = getEl('pf-party-grid');
    const covGrid = getEl('pf-cov-grid');
    const covSum = getEl('pf-cov-summary');
    const covCallout = getEl('pf-cov-callout');
    const covClearBtn = getEl('pf-cov-clear-btn');
    const kpiBar = getEl('pf-team-kpis');
    if (!grid) {
      return;
    }
    const itemsById = PF_DATA.itemsById || {};
    const abilities = PF_DATA.abilities || [];

    const { team, isPlanner, hasSynced } = pfDisplayedTeam();
    const syncedCnt = (PF.party || []).length;
    const planCnt = (PF.manualParty || []).length;

    const scEl = getEl('pf-tm-synced-cnt');
    const pcEl = getEl('pf-tm-plan-cnt');
    if (scEl) {
      scEl.textContent = String(syncedCnt);
    }
    if (pcEl) {
      pcEl.textContent = String(planCnt);
    }

    profileTabs.party = isPlanner ? 'planner' : 'synced';
    document.querySelectorAll<HTMLElement>('#pf-team-mode-bar .pf-seg-btn').forEach((btn) => {
      const want = isPlanner ? 'planner' : 'synced';
      btn.classList.toggle('active', btn.dataset['tmode'] === want);
    });
    const cloneBtn = getEl('pf-copy-to-plan-btn');
    if (cloneBtn) {
      cloneBtn.hidden = !hasSynced;
    }
    const comboWrap = getEl('pf-manual-add-combo');
    if (comboWrap) {
      comboWrap.hidden = !isPlanner && hasSynced;
    }

    // Team summary KPI strip
    if (kpiBar) {
      if (team.length === 0) {
        kpiBar.hidden = true;
      } else {
        let bstSum = 0;
        let lvSum = 0;
        let maxSpe = 0;
        let maxSpeNm = '';
        let totalWeak3 = 0;
        for (const m of team) {
          const p = dexLookup(m.species, m.form);
          if (!p) {
            continue;
          }
          const sp = pfComputePartyStats(m, p);
          lvSum += sp.lv;
          bstSum += p.st?.[6] || 0;
          const speVal = sp.stats[5] ?? 0;
          if (speVal > maxSpe) {
            maxSpe = speVal;
            maxSpeNm = m.nickname || p.n;
          }
        }
        let seTypes = 0;
        for (let ti = 0; ti < TYPES.length; ti++) {
          let off = 0;
          let r = 0;
          let w = 0;
          const row = TYPE_CHART[ti];
          for (const m of team) {
            const p = dexLookup(m.species, m.form);
            if (!p || !row) {
              continue;
            }
            let dm = row[p.t[0] ?? 0] ?? 1;
            if (p.t.length > 1) {
              dm *= row[p.t[1] ?? 0] ?? 1;
            }
            if (dm >= 2) {
              w++;
            } else if (dm <= 0.5) {
              r++;
            }
            const mvs = m.moves && m.moves.length > 0 ? m.moves : [];
            let hit = false;
            for (const mid of mvs) {
              const mv = MOVES[mid];
              if (mv && mv[2] !== 0 && (TYPE_CHART[mv[1]]?.[ti] ?? 1) >= 2) {
                hit = true;
              }
            }
            if (mvs.length === 0) {
              for (const st of p.t) {
                if ((TYPE_CHART[st]?.[ti] ?? 1) >= 2) {
                  hit = true;
                }
              }
            }
            if (hit) {
              off++;
            }
          }
          if (off > 0) {
            seTypes++;
          }
          if (team.length >= 2 && w >= 2 && r === 0) {
            totalWeak3++;
          }
        }
        kpiBar.hidden = false;
        kpiBar.innerHTML =
          `<span class="pf-stat-chip"><b>${isPlanner ? 'Team Planner' : 'Live Synced'}</b></span>` +
          `<span class="pf-stat-chip">Avg <b>Lv ${Math.round(lvSum / team.length)}</b></span>` +
          `<span class="pf-stat-chip">Avg BST <b>${Math.round(bstSum / team.length)}</b></span>` +
          `<span class="pf-stat-chip">Fastest <b>${esc(maxSpeNm)} (${maxSpe})</b></span>` +
          `<span class="pf-stat-chip${totalWeak3 ? ' is-warn' : ' is-ok'}">SE <b>${seTypes}/18</b>${totalWeak3 ? ` · ${totalWeak3} threat${totalWeak3 > 1 ? 's' : ''}` : ' · Balanced'}</span>`;
      }
    }

    const stLbls = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'];
    if (team.length === 0) {
      if (!isPlanner && !hasSynced) {
        grid.innerHTML =
          `<div class="pf-empty-pro col-span-full!">` +
          `<div class="pf-empty-ico w-9.5 h-9.5 rounded-[10px] inline-flex items-center justify-center bg-white [border:1px_solid_#e2e8f0] mb-0.5"><svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bolt"/></svg></div>` +
          `<b>No Synced Party Loaded Yet</b>` +
          `<span>Connect 3DS LiveSync or import a save file, or switch to <b>Team Planner</b> to build a custom 6-slot squad.</span>` +
          `<div class="pf-row"><button type="button" class="pf-btn pf-btn-sm" onclick="setGuideView('profile','profile')">Go to Trainer Profile <span class="icon-[lucide--chevron-right] size-3.5 shrink-0" aria-hidden="true"></span></button>` +
          `<button type="button" class="pf-btn pf-btn-sm pf-primary" onclick="pfSetTeamMode('planner')">Open Team Planner</button></div>` +
          `</div>`;
      } else {
        grid.innerHTML = Array.from(
          { length: 6 },
          (_, i) =>
            `<button type="button" class="pf-pmon-empty" onclick="pfFocusPlannerAdder()">` +
            `<span class="pf-pmon-empty-slot text-[10px] font-extrabold uppercase tracking-[.06em] opacity-75">Slot ${i + 1}</span>` +
            `<span class="pf-pmon-empty-cta">+ Add Pokémon</span>` +
            `</button>`,
        ).join('');
      }
    } else {
      const cards = team.map((m, idx) => {
        const p = dexLookup(m.species, m.form);
        if (!p) {
          return '';
        }
        const spr =
          (m.shiny && typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || MON_IMG[p.s] || '';
        const itemInfo = m.heldItem ? itemsById[String(m.heldItem)] : null;
        const abNm = (m.ability !== null && m.ability !== undefined && abilities[m.ability]) || p.ab?.[0] || '';
        const abKey = abNm ? abNm.toLowerCase().replaceAll(/[^a-z0-9]/g, '') : '';
        const itKey = itemInfo ? itemInfo[1] : '';
        const itIc =
          itKey && ITEM_ICONS[itKey]
            ? `<img class="uc-gift-inline-ic w-3.5 h-3.5 object-contain [image-rendering:pixelated] shrink-0 align-middle" src="${ITEM_ICONS[itKey]}" alt="">`
            : '';
        const sp = pfComputePartyStats(m, p);
        const curMaxHp = m.maxHp ?? 0;
        const curHp = m.hp ?? 0;
        const hpPct = curMaxHp > 0 ? Math.max(0, Math.min(100, Math.round((curHp / curMaxHp) * 100))) : 100;
        const hpCol = hpPct > 50 ? '#22c55e' : hpPct > 20 ? '#eab308' : '#ef4444';
        const evTot = sp.evs.reduce((a, b) => a + b, 0);
        const all31 = sp.ivs.every((v) => v === 31);
        const ivSum = all31 ? '6×31 IV' : `IV ${sp.ivs.join('/')}`;
        const evSum = evTot > 0 ? ` · ${evTot} EV` : '';

        // Interactive type filter highlight badge
        let covRingCls = '';
        let covBadgeHtml = '';
        if (_covSelectedType >= 0) {
          const covRow = TYPE_CHART[_covSelectedType];
          let defM = covRow?.[p.t[0] ?? 0] ?? 1;
          if (p.t.length > 1) {
            defM *= covRow?.[p.t[1] ?? 0] ?? 1;
          }
          const mvs = m.moves && m.moves.length > 0 ? m.moves : [];
          let hitSe = mvs.some((mid) => {
            const mv = MOVES[mid];
            return Boolean(mv && mv[2] !== 0 && (TYPE_CHART[mv[1]]?.[_covSelectedType] ?? 1) >= 2);
          });
          if (mvs.length === 0) {
            hitSe = p.t.some((st) => (TYPE_CHART[st]?.[_covSelectedType] ?? 1) >= 2);
          }
          const badges: Array<string> = [];
          if (defM === 0) {
            covRingCls = ' is-cov-res';
            badges.push('<span class="pf-cov-tag is-imm">IMMUNE</span>');
          } else if (defM >= 4) {
            covRingCls = ' is-cov-weak';
            badges.push('<span class="pf-cov-tag is-weak">4× WEAK</span>');
          } else if (defM >= 2) {
            covRingCls = ' is-cov-weak';
            badges.push('<span class="pf-cov-tag is-weak">2× WEAK</span>');
          } else if (defM <= 0.5) {
            covRingCls = ' is-cov-res';
            badges.push(`<span class="pf-cov-tag is-res">${defM === 0.25 ? '¼×' : '½×'} RES</span>`);
          }
          if (hitSe) {
            if (!covRingCls) {
              covRingCls = ' is-cov-off';
            }
            badges.push('<span class="pf-cov-tag is-off">⚔ HITS SE</span>');
          }
          if (badges.length > 0) {
            covBadgeHtml = `<div class="pf-pmon-covbar flex items-center gap-[5px] py-1 px-2.5 [border-bottom:1px_solid_var(--border,_#e2e8f0)] [background:rgba(15,23,42,.03)]">${badges.join('')}</div>`;
          } else {
            covRingCls = ' is-cov-dim';
          }
        }

        const msCells = stLbls
          .map((lb, si) => {
            const cls = si === sp.pi ? ' ms-plus' : si === sp.mi ? ' ms-minus' : '';
            const arr =
              si === sp.pi ? '<sup class="pf-nat-mod">+</sup>' : si === sp.mi ? '<sup class="pf-nat-mod">−</sup>' : '';
            const evVal = sp.evs[si] ?? 0;
            const sub =
              evVal > 0 ? `<span class="ms-ev">+${evVal}</span>` : `<span class="ms-bs">B${sp.bs[si] ?? 0}</span>`;
            return (
              `<div class="ms-cell${cls}" title="${lb}: ${sp.stats[si] ?? 0} (Base ${sp.bs[si] ?? 0}, IV ${sp.ivs[si] ?? 0}, EV ${evVal})">` +
              `<span class="ms-lbl">${lb}${arr}</span><span class="ms-val">${sp.stats[si] ?? 0}</span>${sub}</div>`
            );
          })
          .join('');
        const mvHtml = (m.moves || [])
          .filter((mid) => mid > 0 && Boolean(MOVES[mid]))
          .slice(0, 4)
          .map((mid, mi) => {
            const mv = MOVES[mid];
            if (!mv) {
              return '';
            }
            const isVar = mv[3] === 1;
            const bp = mv[3] > 1 ? String(mv[3]) : isVar ? 'Var' : ' - ';
            const bpCls = isVar ? ' is-var' : mv[3] <= 0 ? ' is-dash' : '';
            const isStab = mv[2] !== 0 && (p.t || []).includes(mv[1]);
            const stabTag = isStab ? '<span class="mcb-stab" title="1.5× Same-Type Attack Bonus">STAB</span>' : '';
            const ppVal = m.pp?.[mi];
            const ppTip = ppVal !== null && ppVal !== undefined ? ` · ${ppVal} PP left` : '';
            return (
              `<div class="mv-row clk-row pf-pmon-mv" data-move-link="${mid}" role="button" tabindex="0" title="${esc(mv[0])}${ppTip}  -  Click for full move details">` +
              `${tpill(mv[1])}` +
              `<span class="mv-nm"><span class="uc-mv-txt whitespace-nowrap overflow-hidden text-ellipsis min-w-0">${esc(mv[0])}</span>${stabTag}</span>` +
              `${catImg(mv[2])}` +
              `<span class="mv-bp${bpCls}">${bp}</span>` +
              `</div>`
            );
          })
          .join('');
        const dispNm = m.nickname || p.n;
        const gBadge = m.egg ? '' : formatGenderBadgeHtml(m.gender, 'shrink-0 text-[10px]');
        const gSuffix = m.egg ? '' : formatGenderSuffix(m.gender);
        const abHtml = abNm
          ? `<b class="clk-inline" role="button" tabindex="0" data-ab-link="${esc(abKey)}">${esc(abNm)}</b>`
          : '<b> - </b>';
        const itHtml = itemInfo
          ? `<span class="clk-inline uc-gift-item" role="button" tabindex="0" data-item-link="${esc(itKey)}">${itIc}${esc(itemInfo[0])}</span>`
          : '<span class="pf-muted">No Item</span>';
        const lvHtml = isPlanner
          ? `<input type="number" class="pf-pmon-lv-inp" min="1" max="100" value="${sp.lv}" onclick="event.stopPropagation()" onchange="event.stopPropagation();pfUpdatePlannerLevel(${idx},this.value)" title="Edit planner level" aria-label="Level">`
          : `<span class="mon-lv">Lv ${sp.lv}</span>`;
        return (
          `<article class="dex-card pf-pmon${m.shiny ? ' shiny-card' : ''}${covRingCls}" data-party-idx="${idx}" role="button" tabindex="0">${
            covBadgeHtml
          }<div class="dex-card-hdr">` +
          `<div class="dex-nm">` +
          `<span class="dex-num">#${String(p.d).padStart(3, '0')}</span>` +
          `<span class="uc-gift-sp-nm whitespace-nowrap overflow-hidden text-ellipsis min-w-0" title="${esc(dispNm)}${esc(gSuffix)}">${esc(dispNm)}</span>${gBadge}${
            lvHtml
          }${
            m.shiny
              ? `<span class="shiny-boss-tag" title="Shiny Pokémon"><svg class="ui-ic" aria-hidden="true"><use href="#ic-sparkle"/></svg>SHINY</span>`
              : ''
          }</div>` +
          `<div class="dex-card-hdr-r"><div class="dex-card-types">${(p.t || []).map(tpill).join('')}</div></div>` +
          `</div>` +
          `<div class="dex-card-body">` +
          `<img class="dex-spr${m.shiny ? ' shiny-on' : ''}" src="${spr}" alt="${esc(p.n)}${m.shiny ? ' (Shiny)' : ''}" width="68" height="68" decoding="async">` +
          `<div class="pf-pmon-info flex-1 min-w-0 flex flex-col gap-[5px]">` +
          `<div class="dex-abs uc-gift-loadout">${abHtml}<span class="uc-gift-sep opacity-45">·</span>${itHtml}</div>${
            curMaxHp > 0
              ? `<div class="pf-pmon-hpwrap"><div class="pf-pmon-hpbar flex-1 h-[5px] rounded-full [background:rgba(148,163,184,.25)] overflow-hidden"><div class="pf-pmon-hpfill" style="width:${hpPct}%;background:${hpCol}"></div></div><span class="pf-pmon-hptxt text-[9.5px] font-extrabold text-slate-500 whitespace-nowrap tabular-nums">HP ${curHp}/${curMaxHp}</span></div>`
              : ''
          }<div class="mon-stats pf-pmon-stats">` +
          `<div class="ms-hdr"><span class="ms-hdr-l" title="${esc(sp.natNm + ' Nature · ' + ivSum + evSum)}"><b>${esc(sp.natNm)}</b> · ${esc(ivSum)}${esc(evSum)}</span><span class="ms-bst">BST ${p.st?.[6] ?? 0}</span></div>` +
          `<div class="ms-grid">${msCells}</div>` +
          `</div>` +
          `</div>` +
          `</div>` +
          `<div class="mv-list pf-pmon-mvs">${mvHtml || '<div class="pf-muted text-[11px]! py-1 px-1.5!">No moves recorded.</div>'}</div>` +
          `<div class="dex-card-foot pf-pmon-foot">` +
          `<div class="pf-pmon-acts inline-flex items-center gap-[5px]">` +
          `<button type="button" class="pf-pmon-act" onclick="event.stopPropagation();calcLoadTeamMon(${idx},'a',${isPlanner})" title="Load as Damage Calc Attacker"><svg class="ui-ic ui-ic-rose" aria-hidden="true"><use href="#ic-swords"/></svg>Atk</button>` +
          `<button type="button" class="pf-pmon-act" onclick="event.stopPropagation();calcLoadTeamMon(${idx},'b',${isPlanner})" title="Load as Damage Calc Defender"><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-shield"/></svg>Def</button>${
            isPlanner
              ? `<button type="button" class="pf-pmon-act is-del" onclick="event.stopPropagation();pfRemoveManualPartyMon(${idx})" title="Remove from Team Planner">✕</button>`
              : ''
          }</div>` +
          `<span class="dex-card-cta inline-flex items-center gap-0.5">Details <span class="icon-[lucide--chevron-right] size-3.5 shrink-0" aria-hidden="true"></span></span>` +
          `</div>` +
          `</article>`
        );
      });
      if (isPlanner && team.length < 6) {
        for (let i = team.length; i < 6; i++) {
          cards.push(
            `<button type="button" class="pf-pmon-empty" onclick="pfFocusPlannerAdder()">` +
              `<span class="pf-pmon-empty-slot text-[10px] font-extrabold uppercase tracking-[.06em] opacity-75">Slot ${i + 1}</span>` +
              `<span class="pf-pmon-empty-cta">+ Add Pokémon</span>` +
              `</button>`,
          );
        }
      }
      grid.innerHTML = cards.join('');
    }

    // 18-Type Defensive Weakness & Offensive Coverage Matrix (Interactive!)
    if (covGrid) {
      const weakAlerts: Array<{ ti: number; tnm: string; weak: number }> = [];
      const uncoveredTypes: Array<{ ti: number; tnm: string }> = [];
      let seCount = 0;
      covGrid.innerHTML = TYPES.map((tnm, ti) => {
        let immune = 0;
        let offSe = 0;
        let resist = 0;
        let weak = 0;
        const row = TYPE_CHART[ti];
        for (const m of team) {
          const p = dexLookup(m.species, m.form);
          if (!p || !row) {
            continue;
          }
          let defMult = row[p.t[0] ?? 0] ?? 1;
          if (p.t.length > 1) {
            defMult *= row[p.t[1] ?? 0] ?? 1;
          }
          if (defMult === 0) {
            immune++;
          } else if (defMult >= 2) {
            weak++;
          } else if (defMult <= 0.5) {
            resist++;
          }
          const mvs = m.moves && m.moves.length > 0 ? m.moves : [];
          let hitSe = false;
          for (const mid of mvs) {
            const mv = MOVES[mid];
            if (mv && mv[2] !== 0 && (TYPE_CHART[mv[1]]?.[ti] ?? 1) >= 2) {
              hitSe = true;
            }
          }
          if (mvs.length === 0) {
            for (const st of p.t) {
              if ((TYPE_CHART[st]?.[ti] ?? 1) >= 2) {
                hitSe = true;
              }
            }
          }
          if (hitSe) {
            offSe++;
          }
        }
        if (offSe > 0) {
          seCount++;
        } else if (team.length > 0) {
          uncoveredTypes.push({ ti, tnm });
        }
        const defRes = resist + immune;
        const danger = team.length >= 2 && ((weak >= 3 && defRes === 0) || (weak >= 2 && defRes === 0));
        if (danger) {
          weakAlerts.push({ ti, tnm, weak });
        }
        const safe = team.length >= 2 && defRes >= 2 && weak <= 1;
        const selected = _covSelectedType === ti;
        return (
          `<button type="button" class="pf-cov-cell${danger ? ' is-danger' : safe ? ' is-safe' : ''}${selected ? ' is-selected' : ''}" onclick="pfSelectCovType(${ti})" title="Click to highlight party members vs ${esc(tnm)}">` +
          `<div class="pf-cov-top flex items-center justify-between gap-1">${tpill(ti)}<span class="pf-cov-off${offSe > 0 ? ' has-se' : ''}">${offSe > 0 ? `⚔ ${offSe}` : ' - '}</span></div>` +
          `<div class="pf-cov-nums flex justify-between mt-1 font-extrabold tabular-nums">` +
          `<span class="pf-cov-w${weak >= 2 ? ' is-hi' : ''}">W ${weak}</span>` +
          `<span class="pf-cov-r${defRes >= 2 ? ' is-hi' : ''}">${immune > 0 ? `I${immune}·` : ''}R ${resist}</span>` +
          `</div>` +
          `</button>`
        );
      }).join('');

      if (covClearBtn) {
        covClearBtn.hidden = _covSelectedType < 0;
      }
      if (covSum) {
        covSum.textContent =
          team.length > 0
            ? `${seCount}/18 Types Covered Offensively${
                weakAlerts.length
                  ? ` · ${weakAlerts.length} Unresisted Threat${weakAlerts.length > 1 ? 's' : ''}`
                  : ' · Balanced Defense'
              }`
            : 'Add or sync Pokémon to analyze';
        covSum.className = `pf-pill${team.length ? (weakAlerts.length ? ' is-warn' : ' is-ok') : ''}`;
      }
      if (covCallout) {
        if (team.length === 0) {
          covCallout.hidden = true;
        } else {
          const parts: Array<string> = [];
          if (_covSelectedType >= 0) {
            parts.push(
              `<span class="pf-cov-focus font-bold text-blue-700">Inspecting <b>${esc(TYPES[_covSelectedType])}</b> matchup on party cards above  -  click type again to clear</span>`,
            );
          }
          if (weakAlerts.length > 0) {
            parts.push(
              `<div class="pf-cov-strip"><span class="pf-cov-strip-lbl is-warn">Shared Weaknesses (0 Resists):</span>${weakAlerts.map((w) => `<button type="button" class="pf-cov-chip" onclick="pfSelectCovType(${w.ti})">${tpill(w.ti)} <b>${w.weak}×</b></button>`).join('')}</div>`,
            );
          }
          if (uncoveredTypes.length > 0 && uncoveredTypes.length <= 10) {
            parts.push(
              `<div class="pf-cov-strip"><span class="pf-cov-strip-lbl">No Super-Effective Move vs:</span>${uncoveredTypes.map((u) => `<button type="button" class="pf-cov-chip" onclick="pfSelectCovType(${u.ti})">${tpill(u.ti)}</button>`).join('')}</div>`,
            );
          }
          covCallout.hidden = parts.length === 0;
          covCallout.innerHTML = parts.join('');
        }
      }
    }
  }

  window.pfFocusPlannerAdder = function pfFocusPlannerAdder(): void {
    _teamViewMode = 'planner';
    pfRenderParty();
    _plannerCombo?.focus();
  };

  window.pfAddManualPartyByIdx = function pfAddManualPartyByIdx(pidx: number): void {
    const p = DEX_BY_I[Number(pidx)];
    if (!p) {
      return;
    }
    if (!PF.manualParty) {
      PF.manualParty = [];
    }
    if (PF.manualParty.length >= 6) {
      pfToast('Team Planner already has 6 Pokémon  -  remove one first.', 'warn');
      return;
    }
    const topMoves = (p.ls || []).slice(-4).map((x) => x[1] ?? 0);
    PF.manualParty.push({
      species: p.d,
      form: p.f ?? 0,
      level: 50,
      shiny: false,
      heldItem: 0,
      ability: null,
      nature: 0,
      ivs: [31, 31, 31, 31, 31, 31],
      evs: [0, 0, 0, 0, 0, 0],
      moves: topMoves,
    });
    _teamViewMode = 'planner';
    savePfState({ immediate: true });
    pfRenderParty();
    pfMarkDirty('topbar', 'dashboard');
    pfFlushDirtyPanels();
    pfToast(`Added ${p.n} to Team Planner.`);
  };
  window.pfAddManualPartyMon = function pfAddManualPartyMon(): void {
    _plannerCombo?.focus();
  };
  window.pfRemoveManualPartyMon = function pfRemoveManualPartyMon(idx: number): void {
    if (!PF.manualParty) {
      return;
    }
    PF.manualParty.splice(idx, 1);
    savePfState({ immediate: true });
    pfRenderParty();
    pfMarkDirty('topbar', 'dashboard');
    pfFlushDirtyPanels();
  };

  // 7. 40-Box PC Storage Inspector (Split Inspector, 6×5 Layout, Filters & Pager)
  const BOX_PAGE_SIZE = 60;
  let _boxPage = 0;
  let _boxSelected: { box: number; slot: number } | null = null;
  let _boxMapOpen = false;

  function _resolveBoxMonMeta(m: StoredBoxMon): BoxMonLookup {
    const p = dexLookup(m.species, m.form);
    const itNm = m.heldItem ? (PF_DATA.itemsById || {})[String(m.heldItem)]?.[0] || '' : '';
    const abNm =
      (m.ability !== null && m.ability !== undefined && (PF_DATA.abilities || [])[m.ability]) || p?.ab?.[0] || '';
    const mvNms = (m.moves || []).map((mid) => MOVES[mid]?.[0] || '').filter(Boolean);
    return { name: p?.n || `#${m.species}`, types: p?.t || [], itemName: itNm, abilityName: abNm, moveNames: mvNms };
  }

  function _findStoredMon(boxIdx: number, slotIdx: number): (ParsedMon & { _box: number; _bname: string }) | null {
    const b = PF.boxes[boxIdx];
    const m = b?.mons?.find((x) => Number(x.slot) === Number(slotIdx));
    if (!m || !b) {
      return null;
    }
    return Object.assign({ _box: boxIdx, _bname: b.name || `Box ${boxIdx + 1}` }, m);
  }

  function pfRenderBoxInspector(): void {
    const panel = getEl('pf-box-inspector');
    if (!panel) {
      return;
    }
    if (!_boxSelected) {
      panel.innerHTML =
        `<div class="pf-insp-empty flex flex-col items-center text-center gap-[5px] py-6 px-3 text-slate-500">` +
        `<div class="pf-empty-ico w-9.5 h-9.5 rounded-[10px] inline-flex items-center justify-center bg-white [border:1px_solid_#e2e8f0] mb-0.5"><svg class="ui-ic ui-ic-amber" aria-hidden="true"><use href="#ic-box"/></svg></div>` +
        `<b>Select a Stored Pokémon</b>` +
        `<span>Click any Pokémon in the grid to inspect its IVs, EVs, nature, moveset, and send it straight to the Damage Calc or Team Planner.</span>` +
        `</div>`;
      return;
    }
    const m = _findStoredMon(_boxSelected.box, _boxSelected.slot);
    if (!m) {
      _boxSelected = null;
      pfRenderBoxInspector();
      return;
    }
    const p = dexLookup(m.species, m.form);
    if (!p) {
      return;
    }
    const itemsById = PF_DATA.itemsById || {};
    const abilities = PF_DATA.abilities || [];
    const spr = (m.shiny && typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || MON_IMG[p.s] || '';
    const itemInfo = m.heldItem ? itemsById[String(m.heldItem)] : null;
    const itKey = itemInfo ? itemInfo[1] : '';
    const itIc =
      itKey && ITEM_ICONS[itKey]
        ? `<img class="uc-gift-inline-ic w-3.5 h-3.5 object-contain [image-rendering:pixelated] shrink-0 align-middle" src="${ITEM_ICONS[itKey]}" alt="">`
        : '';
    const abNm = (m.ability !== null && m.ability !== undefined && abilities[m.ability]) || p.ab?.[0] || ' - ';
    const abKey = abNm === ' - ' ? '' : abNm.toLowerCase().replaceAll(/[^a-z0-9]/g, '');
    const sp = pfComputePartyStats(m, p);
    const natMeta = getNatureMultipliers(m.nature || 0);
    const perfCount = countPerfectIvs(sp.ivs);
    const ivTotal = sumIvs(sp.ivs);
    const evTotal = sp.evs.reduce((a, b) => a + b, 0);
    const stLbls = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'];
    const statRows = stLbls
      .map((lb, si) => {
        const cls = si === sp.pi ? ' is-plus' : si === sp.mi ? ' is-minus' : '';
        const ivVal = sp.ivs[si] ?? 0;
        const evVal = sp.evs[si] ?? 0;
        let ivCls = '';
        if (ivVal === 31) {
          ivCls = ' is-31';
        } else if (ivVal === 0) {
          ivCls = ' is-0';
        }
        return (
          `<div class="pf-insp-stat${cls}">` +
          `<span class="pf-insp-slbl text-[8px] font-extrabold text-slate-500">${lb}${si === sp.pi ? '<sup class="pf-nat-mod">+</sup>' : si === sp.mi ? '<sup class="pf-nat-mod">−</sup>' : ''}</span>` +
          `<b class="pf-insp-sval text-[11.5px] font-black tabular-nums leading-[1.2]">${sp.stats[si] ?? 0}</b>` +
          `<span class="pf-insp-siv${ivCls}">IV ${ivVal}</span>` +
          `<span class="pf-insp-sev text-[8px] font-extrabold text-blue-600">${evVal > 0 ? `+${evVal}` : '·'}</span>` +
          `</div>`
        );
      })
      .join('');
    const mvHtml = (m.moves || [])
      .filter((mid) => mid > 0 && Boolean(MOVES[mid]))
      .slice(0, 4)
      .map((mid) => {
        const mv = MOVES[mid];
        if (!mv) {
          return '';
        }
        const bp = mv[3] > 1 ? String(mv[3]) : mv[3] === 1 ? 'Var' : ' - ';
        return (
          `<div class="mv-row clk-row pf-pmon-mv" data-move-link="${mid}" role="button" tabindex="0">` +
          `${tpill(mv[1])}<span class="mv-nm"><span class="uc-mv-txt whitespace-nowrap overflow-hidden text-ellipsis min-w-0">${esc(mv[0])}</span></span>${catImg(mv[2])}<span class="mv-bp">${bp}</span>` +
          `</div>`
        );
      })
      .join('');

    const genderCode = normalizeMonGender(m.gender);
    const genderGlyph = m.egg ? '' : formatGenderBadgeHtml(genderCode);
    const genderlessSub = !m.egg && genderCode === 2 ? ' · Genderless' : '';
    const haTag = m.hiddenAbility ? ' <small title="Hidden Ability">(HA)</small>' : '';

    panel.innerHTML =
      `<div class="pf-insp-head flex items-center gap-[9px]">` +
      `<img class="pf-insp-spr${m.shiny ? ' is-shiny' : ''}" src="${spr}" alt="${esc(p.n)}">` +
      `<div class="pf-insp-id min-w-0 flex-1 flex flex-col gap-px">` +
      `<div class="pf-insp-loc">${esc(m._bname)} · Slot ${(m.slot || 0) + 1}</div>` +
      `<div class="pf-insp-name text-[14px] font-black text-slate-900 flex items-center gap-[5px] flex-wrap leading-[1.15]">${m.egg ? `Egg (${esc(p.n)})` : esc(m.nickname || p.n)}${genderGlyph} ${m.shiny ? '<span class="shiny-boss-tag"><svg class="ui-ic" aria-hidden="true"><use href="#ic-sparkle"/></svg>SHINY</span>' : ''}</div>` +
      `<div class="pf-insp-sub text-[11px] text-slate-500">#${String(p.d).padStart(3, '0')} ${esc(p.n)} · <b>Lv ${sp.lv}</b>${genderlessSub}${m.friendship === null || m.friendship === undefined ? '' : ` · ♥${m.friendship}`}</div>` +
      `<div class="pf-insp-types">${(p.t || []).map(tpill).join('')}</div>` +
      `</div>` +
      `</div>` +
      `<div class="pf-insp-kv-grid grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-[5px]">` +
      `<div class="pf-insp-kv"><span>Nature</span><b>${esc(sp.natNm)}</b><small>${esc(natMeta.label)}</small></div>` +
      `<div class="pf-insp-kv"><span>Ability</span><b class="clk-inline" data-ab-link="${esc(abKey)}">${esc(abNm)}</b>${haTag}</div>` +
      `<div class="pf-insp-kv"><span>Held Item</span>${itemInfo ? `<b class="clk-inline uc-gift-item" data-item-link="${esc(itKey)}">${itIc}${esc(itemInfo[0])}</b>` : '<b class="pf-muted">None</b>'}</div>` +
      `<div class="pf-insp-kv"><span>IVs / EVs</span><b>${perfCount === 6 ? '6×31' : `${ivTotal}/186 (${perfCount}×31)`}</b><small>${evTotal} EV</small></div>` +
      `</div>` +
      `<div class="pf-insp-stats grid grid-cols-[repeat(6,_minmax(0,_1fr))] gap-[3px]">${statRows}</div>` +
      `<div class="pf-insp-mvs flex flex-col gap-0.5">${mvHtml || '<div class="pf-muted text-[11px]!">No moves recorded.</div>'}</div>` +
      `<div class="pf-insp-acts grid grid-cols-[repeat(2,_minmax(0,_1fr))] gap-[5px] pt-1.5 [border-top:1px_solid_#e2e8f0]">` +
      `<button type="button" class="pf-btn pf-btn-sm pf-primary" onclick="pfSendBoxMonToCalc(${m._box},${m.slot},'a')"><svg class="ui-ic" aria-hidden="true"><use href="#ic-swords"/></svg> Attacker</button>` +
      `<button type="button" class="pf-btn pf-btn-sm" onclick="pfSendBoxMonToCalc(${m._box},${m.slot},'b')"><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-shield"/></svg> Defender</button>` +
      `<button type="button" class="pf-btn pf-btn-sm" onclick="pfAddBoxMonToPlanner(${m._box},${m.slot})">+ Planner</button>` +
      `<button type="button" class="pf-btn pf-btn-sm" onclick="pfOpenStoredMonModal(${m._box},${m.slot})">Full Sheet <span class="icon-[lucide--chevron-right] size-3.5 shrink-0" aria-hidden="true"></span></button>` +
      `</div>`;
  }

  window.pfSelectBoxMon = function pfSelectBoxMon(boxIdx: number, slotIdx: number): void {
    _boxSelected = { box: Number(boxIdx), slot: Number(slotIdx) };
    document.querySelectorAll<HTMLElement>('#pf-box-grid .pf-box-slot').forEach((el) => {
      const on = Number(el.dataset['box']) === _boxSelected?.box && Number(el.dataset['slot']) === _boxSelected?.slot;
      el.classList.toggle('is-selected', on);
    });
    pfRenderBoxInspector();
  };

  window.pfSendBoxMonToCalc = function pfSendBoxMonToCalc(boxIdx: number, slotIdx: number, side?: 'a' | 'b'): void {
    const m = _findStoredMon(boxIdx, slotIdx);
    if (!m) {
      return;
    }
    calcLoadMonObjTo(side || 'a', m, `${m._bname} Slot ${(m.slot || 0) + 1}`);
    window.setProfileTab?.('calc');
    pfToast(
      `Loaded ${m.nickname || dexLookup(m.species, m.form)?.n || 'Pokémon'}${m.egg ? '' : formatGenderSuffix(m.gender)} into Damage Calc (${side === 'b' ? 'Defender' : 'Attacker'}).`,
    );
  };

  window.pfAddBoxMonToPlanner = function pfAddBoxMonToPlanner(boxIdx: number, slotIdx: number): void {
    const m = _findStoredMon(boxIdx, slotIdx);
    if (!m) {
      return;
    }
    if (!PF.manualParty) {
      PF.manualParty = [];
    }
    if (PF.manualParty.length >= 6) {
      pfToast('Team Planner already has 6 Pokémon.', 'warn');
      return;
    }
    PF.manualParty.push({
      species: m.species,
      form: m.form || 0,
      level: m.level || 50,
      gender: normalizeMonGender(m.gender),
      shiny: Boolean(m.shiny),
      nickname: m.nickname || '',
      heldItem: m.heldItem || 0,
      ability: m.ability ?? null,
      nature: m.nature || 0,
      ivs: Array.isArray(m.ivs) ? m.ivs.slice(0, 6) : [31, 31, 31, 31, 31, 31],
      evs: Array.isArray(m.evs) ? m.evs.slice(0, 6) : [0, 0, 0, 0, 0, 0],
      moves: Array.isArray(m.moves) ? m.moves.slice(0, 4) : [],
    });
    savePfState({ immediate: true });
    pfMarkDirty('party', 'topbar', 'dashboard');
    pfFlushDirtyPanels();
    pfToast(
      `Added ${m.nickname || dexLookup(m.species, m.form)?.n || 'Pokémon'}${m.egg ? '' : formatGenderSuffix(m.gender)} to Team Planner!`,
    );
  };

  window.pfOnBoxSelectChange = function pfOnBoxSelectChange(): void {
    _boxPage = 0;
    window.pfRenderBoxes?.();
  };

  window.pfStepBox = function pfStepBox(delta: number): void {
    const sel = getSelectEl('pf-box-sel');
    if (!sel) {
      return;
    }
    const totalBoxes = PF.boxesTotal || 40;
    let next = sel.value === 'all' ? (delta > 0 ? 0 : totalBoxes - 1) : Number(sel.value) + delta;
    if (next < 0) {
      next = totalBoxes - 1;
    }
    if (next >= totalBoxes) {
      next = 0;
    }
    sel.value = String(next);
    _boxPage = 0;
    window.pfRenderBoxes?.();
  };

  window.pfJumpToBox = function pfJumpToBox(boxIdx: number | string): void {
    const sel = getSelectEl('pf-box-sel');
    if (sel) {
      sel.value = String(boxIdx);
    }
    _boxPage = 0;
    window.pfRenderBoxes?.();
  };

  window.pfToggleBoxMap = function pfToggleBoxMap(): void {
    _boxMapOpen = !_boxMapOpen;
    const mapEl = getEl('pf-box-map');
    const btn = getButtonEl('pf-box-map-btn');
    if (mapEl) {
      mapEl.hidden = !_boxMapOpen;
    }
    if (btn) {
      btn.classList.toggle('is-active', _boxMapOpen);
      btn.setAttribute('aria-expanded', _boxMapOpen ? 'true' : 'false');
    }
    if (_boxMapOpen) {
      window.pfRenderBoxes?.();
    }
  };

  window.pfSetBoxPage = function pfSetBoxPage(pg: number): void {
    _boxPage = Math.max(0, Number(pg) || 0);
    window.pfRenderBoxes?.();
  };

  window.pfResetBoxFilters = function pfResetBoxFilters(): void {
    const q = getInputEl('pf-box-q');
    const tp = getSelectEl('pf-box-type');
    const iv = getSelectEl('pf-box-iv');
    const so = getSelectEl('pf-box-sort');

    if (q) {
      q.value = '';
    }
    if (tp) {
      tp.value = '-1';
    }
    if (iv) {
      iv.value = '0';
    }
    if (so) {
      so.value = 'box';
    }
    profileChecks['pf-box-shiny'] = false;
    profileChecks['pf-box-item'] = false;
    profileChecks['pf-box-hideeggs'] = false;
    _boxPage = 0;
    window.pfRenderBoxes?.();
  };

  window.pfRenderBoxes = function pfRenderBoxes(resetPage?: boolean): void {
    const sel = getSelectEl('pf-box-sel');
    const grid = getEl('pf-box-grid');
    const sum = getEl('pf-box-summary');
    const kpisEl = getEl('pf-box-kpis');
    const mapEl = getEl('pf-box-map');
    const pagerEl = getEl('pf-box-pager');
    const resetBtn = getButtonEl('pf-box-reset-btn');
    if (!sel || !grid) {
      return;
    }
    if (resetPage) {
      _boxPage = 0;
    }

    const totalBoxes = PF.boxesTotal || 40;
    const { allMons, stats } = flattenBoxes(PF.boxes, totalBoxes);

    if (sum) {
      sum.textContent = `${stats.totalStored.toLocaleString()} Stored · ${stats.occupiedBoxes}/${totalBoxes} Boxes`;
    }

    // Populate Box Selector cleanly preserving current selection
    const prevVal = sel.value || 'all';
    const opts = [`<option value="all">All Boxes (${stats.totalStored})</option>`];
    for (let bi = 0; bi < totalBoxes; bi++) {
      const b = PF.boxes[bi];
      const cnt = stats.perBoxCounts[bi] || 0;
      const bnm = b?.name || `Box ${bi + 1}`;
      opts.push(`<option value="${bi}">${esc(bnm)} (${cnt}/30)</option>`);
    }
    sel.innerHTML = opts.join('');
    sel.value = [...sel.options].some((opt) => opt.value === prevVal) ? prevVal : 'all';

    // Compact Inline Summary Ribbon (zero vertical bloat)
    if (kpisEl) {
      kpisEl.hidden = !stats.totalStored;
      if (stats.totalStored) {
        kpisEl.innerHTML =
          `<span class="pf-stat-chip"><b>${stats.totalStored.toLocaleString()}</b> / ${(totalBoxes * 30).toLocaleString()} stored</span>` +
          `<span class="pf-stat-chip"><b>${stats.occupiedBoxes}</b>/${totalBoxes} boxes</span>` +
          `<span class="pf-stat-chip is-gold">★ <b>${stats.shinies}</b> shinies</span>` +
          `<span class="pf-stat-chip"><b>${stats.holdingItem}</b> held items</span>` +
          `<span class="pf-stat-chip"><b>${stats.eggs}</b> eggs</span>`;
      }
    }

    // Visual 40-Box Jump Map
    if (mapEl && _boxMapOpen) {
      mapEl.hidden = false;
      mapEl.innerHTML =
        `<button type="button" class="pf-bmap-tile${sel.value === 'all' ? ' active' : ''}" onclick="pfJumpToBox('all')">` +
        `<b>All</b><span>${stats.totalStored}</span>` +
        `</button>${Array.from({ length: totalBoxes }, (_, bi) => {
          const b = PF.boxes[bi];
          const cnt = stats.perBoxCounts[bi] || 0;
          const hasShiny = Boolean(b?.mons?.some((m) => m.shiny));
          const pct = Math.round((cnt / 30) * 100);
          const on = sel.value === String(bi);
          return (
            `<button type="button" class="pf-bmap-tile${on ? ' active' : ''}${cnt === 0 ? ' is-empty' : ''}${hasShiny ? ' has-shiny' : ''}" onclick="pfJumpToBox(${bi})" title="${esc(b?.name || 'Box ' + (bi + 1))}: ${cnt}/30">` +
            `<b>B${bi + 1}</b><span>${cnt}/30</span><i class="pf-bmap-bar block w-full h-[2.5px] rounded-full bg-slate-200 overflow-hidden mt-0.5"><i style="width:${pct}%"></i></i>` +
            `</button>`
          );
        }).join('')}`;
    }

    const q = (getInputEl('pf-box-q')?.value || '').trim();
    const typeIdx = Number(getSelectEl('pf-box-type')?.value ?? -1);
    const minPerfectIvs = Number(getSelectEl('pf-box-iv')?.value ?? 0);
    const sort = (getSelectEl('pf-box-sort')?.value || 'box') as BoxSortMode;
    const shinyOnly = profileChecks['pf-box-shiny'];
    const itemOnly = profileChecks['pf-box-item'];
    const hideEggs = profileChecks['pf-box-hideeggs'];
    const hasFilter = Boolean(
      q || typeIdx >= 0 || minPerfectIvs > 0 || shinyOnly || itemOnly || hideEggs || sort !== 'box',
    );
    if (resetBtn) {
      resetBtn.hidden = !hasFilter;
    }

    if (allMons.length === 0) {
      if (pagerEl) {
        pagerEl.hidden = true;
      }
      grid.classList.remove('is-single-box');
      grid.innerHTML =
        `<div class="pf-empty-pro col-span-full!">` +
        `<div class="pf-empty-ico w-9.5 h-9.5 rounded-[10px] inline-flex items-center justify-center bg-white [border:1px_solid_#e2e8f0] mb-0.5"><svg class="ui-ic ui-ic-amber" aria-hidden="true"><use href="#ic-box"/></svg></div>` +
        `<b>No PC Boxes Loaded Yet</b>` +
        `<span>Import a local <code>.sav</code> / <code>.dsv</code> / <code>.srm</code> file or tap <b>40 Boxes</b> while connected to 3DS LiveSync.</span>` +
        `<button type="button" class="pf-btn pf-btn-sm" onclick="setGuideView('profile','profile')">Go to Trainer Profile <span class="icon-[lucide--chevron-right] size-3.5 shrink-0" aria-hidden="true"></span></button>` +
        `</div>`;
      _boxSelected = null;
      pfRenderBoxInspector();
      return;
    }

    const list = filterAndSortBoxMons(
      allMons,
      {
        boxFilter: sel.value,
        query: q,
        typeIdx,
        shinyOnly,
        itemOnly,
        eggFilter: hideEggs ? 'hide' : 'all',
        minPerfectIvs,
        sort,
      },
      _resolveBoxMonMeta,
    );

    // Auto-select first matching mon if nothing selected yet
    if (!_boxSelected && list.length > 0 && list[0]) {
      _boxSelected = { box: list[0]._box, slot: list[0].slot };
    }

    const itemsById = PF_DATA.itemsById || {};
    const renderSlotTile = (m: StoredBoxMon): string => {
      const p = dexLookup(m.species, m.form);
      if (!p) {
        return '';
      }
      const spr =
        (m.shiny && typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || MON_IMG[p.s] || '';
      const itemInfo = m.heldItem ? itemsById[String(m.heldItem)] : null;
      const itKey = itemInfo ? itemInfo[1] : '';
      const itBadge =
        itKey && ITEM_ICONS[itKey]
          ? `<img class="pf-box-it-ic" src="${ITEM_ICONS[itKey]}" alt="" title="${esc(itemInfo?.[0] || '')}">`
          : itemInfo
            ? '<span class="pf-box-it-dot w-[5px] h-[5px] rounded-[50%] bg-sky-500" title="' +
              esc(itemInfo[0]) +
              '"></span>'
            : '';
      const isSel = _boxSelected && _boxSelected.box === m._box && _boxSelected.slot === m.slot;
      const perf = countPerfectIvs(m.ivs);
      const tileGender = m.egg
        ? ''
        : formatGenderBadgeHtml(m.gender, 'absolute top-[3px] left-1 text-[8.5px]! pointer-events-none');
      const tileGenderTxt = m.egg ? '' : formatGenderSuffix(m.gender);
      return (
        `<button type="button" class="pf-box-slot${m.shiny ? ' is-shiny' : ''}${isSel ? ' is-selected' : ''}" data-box="${m._box}" data-slot="${m.slot}" onclick="pfSelectBoxMon(${m._box},${m.slot})" ondblclick="pfOpenStoredMonModal(${m._box},${m.slot})" title="${esc(p.n)}${esc(tileGenderTxt)} · ${esc(m._bname)} Slot ${(m.slot || 0) + 1}${itemInfo ? ` · @ ${itemInfo[0]}` : ''}">` +
        `${tileGender}` +
        `<span class="pf-box-badges absolute top-[3px] right-1 inline-flex items-center gap-0.5">${m.shiny ? '<span class="pf-box-sh" aria-hidden="true">★</span>' : ''}${perf >= 5 ? `<span class="pf-box-ivb text-[8px] font-black py-0 px-[3px] rounded-[3px] [background:rgba(16,185,129,.16)] text-emerald-700">${perf}V</span>` : ''}${itBadge}</span>` +
        `<img class="pf-box-spr" src="${spr}" alt="${esc(p.n)}" loading="lazy">` +
        `<div class="pf-box-nm text-[10.5px] font-extrabold whitespace-nowrap overflow-hidden text-ellipsis">${m.egg ? 'Egg' : esc(m.nickname || p.n)}</div>` +
        `<div class="pf-box-sub text-[9px]">${sel.value === 'all' ? `${esc(m._bname)} · ` : ''}Lv ${m.level || '?'}</div>` +
        `</button>`
      );
    };

    // Single Box authentic 6×5 (30-slot) layout when viewing one box without active filter/custom sort
    if (sel.value !== 'all' && !hasFilter) {
      const boxIdx = Number(sel.value);
      const slots = buildSingleBoxGrid(allMons, boxIdx);
      grid.classList.add('is-single-box');
      if (pagerEl) {
        pagerEl.hidden = true;
      }
      grid.innerHTML = slots
        .map((m, si) => {
          if (!m) {
            return `<div class="pf-box-slot is-empty" aria-hidden="true"><span>${si + 1}</span></div>`;
          }
          return renderSlotTile(m);
        })
        .join('');
      pfRenderBoxInspector();
      return;
    }

    grid.classList.remove('is-single-box');
    if (list.length === 0) {
      if (pagerEl) {
        pagerEl.hidden = true;
      }
      grid.innerHTML = `<div class="pf-empty-pro col-span-full!"><b>No matching Pokémon</b><span>Try clearing one of your active filters or switching back to All Boxes.</span><button type="button" class="pf-btn pf-btn-sm" onclick="pfResetBoxFilters()">Reset Filters</button></div>`;
      pfRenderBoxInspector();
      return;
    }

    const totalPages = Math.max(1, Math.ceil(list.length / BOX_PAGE_SIZE));
    if (_boxPage >= totalPages) {
      _boxPage = totalPages - 1;
    }
    const start = _boxPage * BOX_PAGE_SIZE;
    const slice = list.slice(start, start + BOX_PAGE_SIZE);
    grid.innerHTML = slice.map(renderSlotTile).join('');

    if (pagerEl) {
      if (list.length > BOX_PAGE_SIZE) {
        pagerEl.hidden = false;
        pagerEl.innerHTML =
          `<span class="pf-muted">Showing <b>${start + 1}–${Math.min(start + BOX_PAGE_SIZE, list.length)}</b> of <b>${list.length.toLocaleString()}</b> matches</span>` +
          `<div class="pf-row">` +
          `<button type="button" class="pf-btn pf-btn-sm" ${_boxPage <= 0 ? 'disabled' : ''} onclick="pfSetBoxPage(${_boxPage - 1})">‹ Prev</button>` +
          `<span class="pf-pill">Page ${_boxPage + 1} / ${totalPages}</span>` +
          `<button type="button" class="pf-btn pf-btn-sm" ${_boxPage >= totalPages - 1 ? 'disabled' : ''} onclick="pfSetBoxPage(${_boxPage + 1})">Next ›</button>` +
          `</div>`;
      } else {
        pagerEl.hidden = true;
      }
    }
    pfRenderBoxInspector();
  };

  window.pfOpenStoredMonModal = function pfOpenStoredMonModal(boxIdx: number, slotIdx: number): void {
    const m = _findStoredMon(boxIdx, slotIdx);
    if (!m) {
      return;
    }
    const p = dexLookup(m.species, m.form);
    if (!p) {
      return;
    }
    const payload = pfBuildCustomMonPayload(m, p, `${m._bname} · Slot ${(m.slot || 0) + 1}`);
    openDexModal(p.i, '', undefined, payload);
  };

  window.pfSetJournalFilter = function pfSetJournalFilter(f: string): void {
    profileTabs.journal = f || 'all';
    pfRenderJournal();
  };

  function pfRenderJournal(): void {
    const el = getEl('pf-journal-list');
    if (!el) {
      return;
    }
    let items = PF.journal || [];
    if (profileTabs.journal !== 'all') {
      items = items.filter((j) => {
        const txt = String(j.text || '').toLowerCase();
        if (profileTabs.journal === 'catch') {
          return /caught|shiny|dex|species|hunt/.test(txt);
        }
        if (profileTabs.journal === 'badge') {
          return /badge|gym|champion|cleared/.test(txt);
        }
        if (profileTabs.journal === 'sync') {
          return /sync|save|import|backup|memory link|connect/.test(txt);
        }
        return true;
      });
    }
    el.innerHTML =
      items.length > 0
        ? items
            .map(
              (j) =>
                `<div class="pf-journal-item"><span class="inline-flex items-center gap-2 min-w-0">${j.icon} <span>${esc(j.text)}</span></span><span class="pf-muted font-mono tabular-nums shrink-0">${esc(j.ts)}</span></div>`,
            )
            .join('')
        : `<div class="pf-flush-empty">${PF.journal.length > 0 ? 'No journal entries in this category.' : 'No session events yet. Connect 3DS LiveSync or import a save to log live catches, badges &amp; diffs.'}</div>`;
  }
  window.pfClearJournal = function pfClearJournal(): void {
    PF.journal = [];
    savePfState({ immediate: true });
    pfRenderJournal();
    ctx.pfClearDirtyPanel('journal');
  };

  function mountPlannerCombo(): void {
    const plannerHost = getEl('pf-manual-add-combo');
    if (plannerHost) {
      _plannerCombo = ctx.pfMountCombo(plannerHost, {
        mode: 'species',
        clearOnSelect: true,
        placeholder: 'Add Pokémon to Planner…',
        onSelect: (pidx) => {
          if (pidx) {
            window.pfAddManualPartyByIdx?.(Number(pidx));
          }
        },
      });
    }
  }

  return {
    pfZoneName,
    pfUpdateLiveBar,
    pfImportSaveBytes,
    pfResetSyncedData,
    pfGetMergedCaughtSet,
    pfSyncTopDot,
    pfRenderHeaderCard,
    pfGetProgressBreakdown,
    pfRenderKpis,
    pfActiveParty,
    pfRenderParty,
    pfRenderJournal,
    mountPlannerCombo,
  };
}
