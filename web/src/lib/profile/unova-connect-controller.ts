import { Effect } from 'effect';
import { TCOL } from '../assets';
import { scrollBehavior } from '../guide-motion';
import { t } from '../i18n';
import { closeNativeDialog, isNativeDialogOpen, openNativeDialog } from '../native-dialog';
import { profileChecks, profileTabs } from '../profile-controls.svelte';
import { deviceCommand, deviceJson } from '../requests';
import type { DexEntry } from '../types';
import { formatGenderBadgeHtml, formatGenderSuffix, normalizeMonGender } from './battle-wire';
import {
  cleanAbilityName,
  closeUcProfileDialog,
  closeUcSettingsDialog,
  defaultLeaderboardMetric,
  getButtonEl,
  getDialogEl,
  getEl,
  getErrMessage,
  getInputEl,
  getSelectEl,
  popcount,
  ucSetGiftFilter,
} from './dom-helpers';
import type { ProfileRuntimeCtx, UnovaConnectController } from './dom-helpers';

function gtsGenderToCode(g: number | undefined): 0 | 1 | 2 {
  if (g === 1) {
    return 0;
  }
  if (g === 2) {
    return 1;
  }
  return 2;
}

function ucBytesToB64(bytes: Uint8Array): string {
  let bin = '';
  const chunk = 0x80_00;
  for (let i = 0; i < bytes.length; i += chunk) {
    bin += String.fromCharCode(...bytes.subarray(i, i + chunk));
  }
  return btoa(bin);
}

function ucB64ToBytes(b64: string): Uint8Array {
  const bin = atob(b64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) {
    out[i] = bin.charCodeAt(i);
  }
  return out;
}

function ucTimeAgo(ms: number | null | undefined): string {
  if (!ms) {
    return '';
  }
  const diff = Math.max(0, Math.floor((Date.now() - ms) / 1000));
  if (diff < 60) {
    return 'just now';
  }
  if (diff < 3600) {
    return Math.floor(diff / 60) + 'm ago';
  }
  if (diff < 86_400) {
    return Math.floor(diff / 3600) + 'h ago';
  }
  return `${Math.floor(diff / 86_400)}d ago`;
}

function ucFmtPlayTime(sec: number | null | undefined): string {
  if (!sec) {
    return '0h';
  }
  const h = Math.floor(sec / 3600);
  const m = Math.floor((sec % 3600) / 60);
  return `${h}h ${String(m).padStart(2, '0')}m`;
}

function ucResolveGiftAbility(p: DexEntry | null, abilityType: number | undefined): { name: string; isHa: boolean } {
  const abs = p?.ab || [];
  const ab2 = cleanAbilityName(abs[2]);
  if (abilityType === 2 && ab2) {
    return { name: ab2, isHa: true };
  }
  const ab1 = cleanAbilityName(abs[1]);
  if (abilityType === 1 && ab1) {
    return { name: ab1, isHa: false };
  }
  return {
    name: cleanAbilityName(abs[0]) || ab1 || ab2 || '',
    isHa: false,
  };
}

export function createUnovaConnectController(ctx: ProfileRuntimeCtx): UnovaConnectController {
  const {
    PF_DATA,
    MON_IMG,
    ITEM_ICONS = {},
    MOVES,
    ITEMS_DB,
    esc,
    tpill,
    catImg,
    getShinyImg,
    openDexModal,
    openItemModal,
    showGuideToast,
  } = ctx.deps;
  const PF = ctx.pf;
  const dexLookup = ctx.dexLookup;
  const pfImportSaveBytes = (bytes: Uint8Array, fileName: string) => ctx.team.pfImportSaveBytes(bytes, fileName);
  const pfGetMergedCaughtSet = () => ctx.team.pfGetMergedCaughtSet();
  const pfActiveParty = () => ctx.team.pfActiveParty();
  const lsHttpBase = () => ctx.liveSync.lsHttpBase();

  // 3c. Unova Connect Cloud Client (Leaderboards, Cloud Saves, Gifts, GTS)
  const UC_STORE_KEY = 'bb2_vol2_unova_connect_v1';
  const UC_DEFAULT_URL = 'https://unova-link.arcanus-studio.workers.dev';
  const UC: { baseUrl: string; backupToken: string; profileId: string; profileToken: string } = (() => {
    const def = { baseUrl: UC_DEFAULT_URL, backupToken: '', profileId: '', profileToken: '' };
    try {
      const saved = JSON.parse(localStorage.getItem(UC_STORE_KEY) || '{}');
      return Object.assign(def, saved || {});
    } catch {
      return def;
    }
  })();
  let _ucSubTab = 'lb';
  let _ucLoaded = { lb: false, saves: false, gifts: false, gts: false };
  let _ucHealthChecked = false;
  let _ucGiftsCache: Array<any> = [];
  let _ucGtsCache: Array<any> = [];

  function ucSaveCfg(): void {
    try {
      localStorage.setItem(UC_STORE_KEY, JSON.stringify(UC));
    } catch {
      /* ignore storage error */
    }
    ucSyncCfgUi();
  }
  function ucBase(): string {
    return (UC.baseUrl || UC_DEFAULT_URL).trim().replace(/\/+$/, '');
  }
  function ucSyncCfgUi(): void {
    const lbl = getEl('uc-relay-lbl');
    if (lbl) {
      lbl.textContent = ucBase().replace(/^https?:\/\//i, '');
    }
    const uIn = getInputEl('uc-url-input');
    if (uIn && document.activeElement !== uIn) {
      uIn.value = ucBase();
    }
    const tp = getEl('uc-cs-tok-pill');
    if (tp) {
      tp.className = `pf-pill ${UC.backupToken ? 'is-ok' : ''}`;
      tp.textContent = UC.backupToken ? `🔑 Key ${UC.backupToken.slice(0, 6)}…` : 'No Sync Key Yet';
    }
  }
  function ucFetch(path: string, opts?: RequestInit): Promise<any> {
    return Effect.runPromise(deviceCommand(ucBase() + path, opts || {}));
  }
  function ucMonSpr(speciesId: number, formIdx?: number, shiny?: boolean): string {
    const p = dexLookup(speciesId, formIdx || 0);
    if (!p) {
      return '';
    }
    return (shiny && typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || MON_IMG[p.s] || '';
  }

  async function ucDiscoverFromLiveSync(): Promise<void> {
    try {
      const d = await Effect.runPromise(deviceJson<{ httpUrl?: string }>(`${lsHttpBase()}/api/v1/cloud/relay`, 15_000));
      if (d?.httpUrl && /^https?:\/\//i.test(d.httpUrl) && d.httpUrl.replace(/\/+$/, '') !== ucBase()) {
        UC.baseUrl = d.httpUrl.replace(/\/+$/, '');
        ucSaveCfg();
      }
    } catch {
      /* ignore relay discovery failure */
    }
  }

  async function ucCheckHealth(): Promise<any> {
    _ucHealthChecked = true;
    const pill = getEl('uc-health-pill');
    const hero = getEl('uc-hero');
    const t0 = performance.now();
    try {
      const d = await ucFetch('/health');
      const ms = Math.max(1, Math.round(performance.now() - t0));
      if (pill) {
        pill.classList.remove('is-err');
        pill.classList.add('is-ok');
        pill.innerHTML = `<span class="uc-dot w-1.5 h-1.5 rounded-[50%] shrink-0 bg-current inline-block"></span>Online · ${ms}ms`;
      }
      if (hero) {
        hero.classList.add('is-online');
      }
      return d;
    } catch {
      if (pill) {
        pill.classList.remove('is-ok');
        pill.classList.add('is-err');
        pill.innerHTML =
          '<span class="uc-dot w-1.5 h-1.5 rounded-[50%] shrink-0 bg-current inline-block"></span>Offline';
      }
      if (hero) {
        hero.classList.remove('is-online');
      }
      return null;
    }
  }

  window.ucToggleSettings = function ucToggleSettings(): void {
    const modal = getDialogEl('uc-cfg-modal');
    if (!modal) {
      return;
    }
    if (isNativeDialogOpen(modal)) {
      closeNativeDialog(modal);
      return;
    }
    ucSyncCfgUi();
    openNativeDialog(modal);
    getInputEl('uc-synckey-input')?.focus({ preventScroll: true });
  };
  window.ucCloseSettings = closeUcSettingsDialog;
  window.ucSaveUrl = function ucSaveUrl(): void {
    const inp = getInputEl('uc-url-input');
    const v = (inp?.value || '').trim().replace(/\/+$/, '');
    if (!v || !/^https?:\/\//i.test(v)) {
      if (typeof showGuideToast === 'function') {
        showGuideToast('Enter a valid https:// or http:// Unova Connect URL');
      }
      return;
    }
    UC.baseUrl = v;
    ucSaveCfg();
    _ucLoaded = { lb: false, saves: false, gifts: false, gts: false };
    _ucHealthChecked = false;
    void ucCheckHealth();
    window.ucRefreshActive?.();
    closeUcSettingsDialog();
    if (typeof showGuideToast === 'function') {
      showGuideToast('Unova Connect server updated');
    }
  };
  window.ucCopySyncKey = async function ucCopySyncKey(): Promise<void> {
    if (!UC.backupToken && !UC.profileToken) {
      if (typeof showGuideToast === 'function') {
        showGuideToast('Upload a Cloud Save or Publish your Profile first to generate a Sync Key');
      }
      return;
    }
    const key = `UC1:${btoa(JSON.stringify({ b: UC.backupToken || '', p: UC.profileId || '', t: UC.profileToken || '' }))}`;
    try {
      await navigator.clipboard.writeText(key);
      if (typeof showGuideToast === 'function') {
        showGuideToast('Sync Key copied to clipboard');
      }
    } catch {
      const inp = getInputEl('uc-synckey-input');
      if (inp) {
        inp.value = key;
        inp.select();
      }
      if (typeof showGuideToast === 'function') {
        showGuideToast('Sync Key placed in box  -  copy it from there');
      }
    }
  };
  window.ucApplySyncKey = function ucApplySyncKey(): void {
    const inp = getInputEl('uc-synckey-input');
    const raw = (inp?.value || '').trim();
    if (!raw) {
      return;
    }
    try {
      if (raw.startsWith('UC1:')) {
        const obj = JSON.parse(atob(raw.slice(4)));
        if (obj.b) {
          UC.backupToken = String(obj.b);
        }
        if (obj.p) {
          UC.profileId = String(obj.p);
        }
        if (obj.t) {
          UC.profileToken = String(obj.t);
        }
      } else {
        UC.backupToken = raw;
      }
      ucSaveCfg();
      if (inp) {
        inp.value = '';
      }
      closeUcSettingsDialog();
      if (typeof showGuideToast === 'function') {
        showGuideToast('Sync Key linked  -  loading your Cloud Saves…');
      }
      void window.ucLoadCloudSaves?.();
    } catch {
      if (typeof showGuideToast === 'function') {
        showGuideToast('Invalid Sync Key format');
      }
    }
  };

  window.ucSetSubTab = function ucSetSubTab(tab: string): void {
    _ucSubTab = tab;
    profileTabs.connect = tab;
    let act: HTMLElement | null = null;
    document.querySelectorAll<HTMLElement>('.uc-stab').forEach((b) => {
      const on = b.dataset['uctab'] === tab;
      b.classList.toggle('active', on);
      if (on) {
        act = b;
      }
    });
    const activeBtn = act as HTMLElement | null;
    if (activeBtn && window.innerWidth <= 720 && typeof activeBtn.scrollIntoView === 'function') {
      try {
        activeBtn.scrollIntoView({ behavior: scrollBehavior(), inline: 'center', block: 'nearest' });
      } catch {
        /* ignore scroll error */
      }
    }
    document
      .querySelectorAll<HTMLElement>('.uc-pane')
      .forEach((p) => p.classList.toggle('active', p.dataset['ucpane'] === tab));
    if (tab === 'lb' && !_ucLoaded.lb) {
      void window.ucLoadLeaderboard?.();
    } else if (tab === 'saves' && !_ucLoaded.saves) {
      void window.ucLoadCloudSaves?.();
    } else if (tab === 'gifts' && !_ucLoaded.gifts) {
      void window.ucLoadGifts?.();
    } else if (tab === 'gts' && !_ucLoaded.gts) {
      void window.ucLoadGts?.();
    }
  };
  window.ucRefreshActive = function ucRefreshActive(): void {
    void ucCheckHealth();
    if (_ucSubTab === 'lb') {
      void window.ucLoadLeaderboard?.();
    } else if (_ucSubTab === 'saves') {
      void window.ucLoadCloudSaves?.();
    } else if (_ucSubTab === 'gifts') {
      void window.ucLoadGifts?.();
    } else if (_ucSubTab === 'gts') {
      void window.ucLoadGts?.();
    }
  };

  // 1. Leaderboards & Profiles
  function ucBuildLocalProfilePayload() {
    const caught = pfGetMergedCaughtSet();
    const uB = popcount(PF.unovaBadgeMask || 0);
    const jB = popcount(PF.johtoBadgeMask || 0);
    const shinies = new Set<number>(PF.shinySpeciesIds || []);
    for (const m of PF.party || []) {
      if (m.shiny) {
        shinies.add(m.species);
      }
    }
    for (const box of Object.values(PF.boxes || {})) {
      for (const m of box?.mons || []) {
        if (m?.shiny) {
          shinies.add(m.species);
        }
      }
    }
    const altOwned = new Set(PF.ownedForms || []);
    const legCnt = (PF_DATA.special?.['legend'] || []).filter((id) => caught.has(id)).length;
    const zonesDone = (PF_DATA.zoneDex || []).filter((z) => {
      const all = z[3].flat();
      return all.length > 0 && all.every((id) => caught.has(id));
    }).length;
    const team = pfActiveParty()
      .slice(0, 6)
      .map((m) => ({
        species: m.species,
        form: m.form || 0,
        gender: m.egg ? 2 : normalizeMonGender(m.gender),
        shiny: Boolean(m.shiny),
        level: m.level || 50,
      }));
    const diff = PF.difficulty || document.documentElement.dataset['diff'] || 'normal';
    const diffCap = diff.charAt(0).toUpperCase() + diff.slice(1);
    const starter = PF.starter || (typeof localStorage !== 'undefined' && localStorage.getItem('bb2_starter')) || '';
    const starterCap = starter ? starter.charAt(0).toUpperCase() + starter.slice(1) : '';
    const defId = UC.profileId || (PF.tid === null || PF.tid === undefined ? '' : `tid-${PF.tid}-${PF.sid || 0}`);
    return {
      id: defId || undefined,
      game: 'boundless-b2',
      public: true,
      profile: {
        trainerName: PF.trainer || 'Boundless Trainer',
        trainerId: PF.tid || 0,
        badges: uB + jB,
        unovaBadges: uB,
        johtoBadges: jB,
        dexCaught: caught.size,
        dexSeen: Math.max(caught.size, (PF.seenIds || []).length),
        shinies: shinies.size,
        altForms: altOwned.size,
        legendaries: legCnt,
        trainersDefeated: (PF.trainerWins || []).length,
        itemsCollected: (PF.ownedItemIds || []).length,
        zonesCompleted: zonesDone,
        playTimeSeconds: PF.playSeconds || 0,
        difficulty: diffCap,
        starter: starterCap,
        team,
      },
    };
  }

  const RANK_CLASSES: Record<number, string> = { 1: 'r1', 2: 'r2', 3: 'r3' };
  const RANK_MEDALS: Record<number, string> = { 1: '🥇', 2: '🥈', 3: '🥉' };

  window.ucLoadLeaderboard = async function ucLoadLeaderboard(): Promise<void> {
    const listEl = getEl('uc-lb-list');
    if (!listEl) {
      return;
    }
    const sort = getSelectEl('uc-lb-sort')?.value || 'dexCaught';
    const game = getSelectEl('uc-lb-game')?.value || 'boundless-b2';
    listEl.innerHTML = '<div class="loading-preview uc-empty">Loading leaderboard…</div>';
    try {
      const d = await ucFetch(
        `/api/v1/leaderboards?game=${encodeURIComponent(game)}&sort=${encodeURIComponent(sort)}&limit=50`,
      );
      _ucLoaded.lb = true;
      const entries: Array<any> = d.entries || [];
      if (entries.length === 0) {
        listEl.innerHTML =
          '<div class="uc-empty"><span>No profiles published yet for this board. Tap <strong class="font-semibold text-foreground">Publish My Profile</strong> above to claim #1!</span></div>';
        return;
      }
      const sortMeta: Record<string, (e: any) => [string | number, string]> = {
        dexCaught: defaultLeaderboardMetric,
        shinies: (e) => [e.shinies || 0, 'Shinies'],
        badges: (e) => [`${e.badges || 0}/16`, 'Badges'],
        altForms: (e) => [e.altForms || 0, 'Alt Forms'],
        legendaries: (e) => [e.legendaries || 0, 'Legends'],
        trainers: (e) => [e.trainersDefeated || 0, 'Trainers'],
        items: (e) => [e.itemsCollected || 0, 'Items'],
        zones: (e) => [e.zonesCompleted || 0, 'Zones'],
        playTime: (e) => [ucFmtPlayTime(e.playTimeSeconds), 'Play Time'],
        recent: (e) => [ucTimeAgo(e.updatedMs), 'Updated'],
      };
      const metricFn = sortMeta[sort] || defaultLeaderboardMetric;
      listEl.innerHTML = entries
        .map((e) => {
          const rk = Number(e.rank || 0);
          const rkCls = RANK_CLASSES[rk] || '';
          const rkTxt = RANK_MEDALS[rk] || `#${rk}`;
          const [val, lbl] = metricFn(e);
          const isMe = UC.profileId && e.id === UC.profileId;
          const teamHtml = (e.team || [])
            .slice(0, 6)
            .map((m: any) => {
              const sp = dexLookup(m.species, m.form || 0);
              const spr = ucMonSpr(m.species, m.form || 0, m.shiny);
              const gTxt = formatGenderSuffix(m.gender);
              return spr
                ? `<img src="${spr}" alt="${esc(sp?.n || '')}" title="${esc(`${(m.shiny ? '✨ ' : '') + (sp?.n || '') + gTxt} Lv ${m.level || '?'}`)}">`
                : '';
            })
            .join('');
          return (
            `<div class="uc-lb-row${isMe ? ' is-me' : ''}" role="button" tabindex="0" data-keyboard-action onclick="ucInspectProfile('${esc(e.id)}')">` +
            `<div class="uc-rank ${rkCls}">${rkTxt}</div>` +
            `<div class="uc-lb-main flex-1 min-w-0">` +
            `<div class="uc-lb-nm">${esc(e.trainerName || 'Trainer')}${isMe ? ' <span class="pf-pill is-ok">You</span>' : ''}${e.difficulty ? ` <span class="pf-pill">${esc(e.difficulty)}</span>` : ''}${e.starter ? ` <span class="pf-pill">${esc(e.starter)}</span>` : ''}</div>` +
            `<div class="uc-lb-meta text-[11.5px] [color:var(--muted,_#64748b)] mt-0.5">🏅 ${e.badges || 0}/16 · 📖 ${e.dexCaught || 0} Dex · ✨ ${e.shinies || 0} Shiny · ⏱ ${ucFmtPlayTime(e.playTimeSeconds)}${e.updatedMs ? ' · ' + ucTimeAgo(e.updatedMs) : ''}</div>` +
            `</div>${
              teamHtml ? `<div class="uc-lb-team flex items-center gap-0.5 shrink-0">${teamHtml}</div>` : ''
            }<div class="uc-lb-score text-right shrink-0"><b>${esc(String(val))}</b><span>${esc(lbl)}</span></div>` +
            `</div>`
          );
        })
        .join('');
    } catch (error) {
      listEl.innerHTML = `<div class="uc-empty">Could not load leaderboards: ${esc(getErrMessage(error))}</div>`;
    }
  };

  window.ucPublishProfile = async function ucPublishProfile(): Promise<void> {
    const btn = getButtonEl('uc-pub-btn');
    if (btn) {
      btn.disabled = true;
      btn.textContent = 'Publishing…';
    }
    try {
      const payload = ucBuildLocalProfilePayload();
      const hdrs: Record<string, string> = { 'Content-Type': 'application/json' };
      if (UC.profileToken) {
        hdrs['X-Profile-Token'] = UC.profileToken;
      }
      const d = await ucFetch('/api/v1/profile/publish', {
        method: 'POST',
        headers: hdrs,
        body: JSON.stringify(payload),
      });
      if (d.id) {
        UC.profileId = d.id;
      }
      if (d.token) {
        UC.profileToken = d.token;
      }
      ucSaveCfg();
      if (typeof showGuideToast === 'function') {
        showGuideToast('Profile published to Unova Connect!');
      }
      await window.ucLoadLeaderboard?.();
    } catch (error) {
      if (typeof showGuideToast === 'function') {
        showGuideToast('Publish failed: ' + getErrMessage(error));
      }
    } finally {
      if (btn) {
        btn.disabled = false;
        btn.innerHTML = '<span aria-hidden="true" class="ui-ic icon-[lucide--cloud]"></span> Publish My Profile';
      }
    }
  };

  window.ucInspectProfile = async function ucInspectProfile(id: string): Promise<void> {
    const modal = getDialogEl('uc-profile-modal');
    const body = getEl('uc-pm-body');
    const ttl = getEl('uc-pm-title');
    if (!modal || !body) {
      return;
    }
    if (ttl) {
      ttl.textContent = 'Trainer Profile';
    }
    body.innerHTML = '<div class="loading-preview uc-empty">Loading profile…</div>';
    openNativeDialog(modal);
    try {
      const d = await ucFetch(`/api/v1/profile/${encodeURIComponent(id)}`);
      const pr = d.profile || {};
      if (ttl) {
        ttl.textContent = '👤 ' + (pr.trainerName || d.id);
      }
      const team: Array<any> = (pr.team || pr.party || []).slice(0, 6);
      const teamHtml = team
        .map((m) => {
          const p = dexLookup(m.species, m.form || 0);
          const spr = ucMonSpr(m.species, m.form || 0, m.shiny);
          if (!p) {
            return '';
          }
          const gBadge = formatGenderBadgeHtml(m.gender, 'ml-0.5');
          return (
            `<div class="uc-gts-side cursor-pointer!" role="button" tabindex="0" data-keyboard-action data-dex="${p.i}" onclick="ucCloseProfileModal()">` +
            `<img src="${spr}" alt="${esc(p.n)}">` +
            `<div class="min-w-0"><div class="font-black text-[12.5px]">${m.shiny ? '✨ ' : ''}${esc(p.n)}${gBadge}</div>` +
            `<div class="pf-muted text-[11px]!">Lv ${m.level || '?'}</div></div></div>`
          );
        })
        .join('');
      body.innerHTML =
        `<div class="pf-row mb-2.5!">` +
        `<span class="pf-pill is-ok">${esc(d.game || 'boundless-b2')}</span>${
          pr.difficulty ? `<span class="pf-pill">${esc(pr.difficulty)}</span>` : ''
        }${pr.starter ? `<span class="pf-pill">Starter: ${esc(pr.starter)}</span>` : ''}${
          pr.trainerId ? `<span class="pf-pill">TID ${String(pr.trainerId).padStart(5, '0')}</span>` : ''
        }</div>` +
        `<div class="pf-grid-4 grid-cols-2! gap-2! mb-2.5!">` +
        `<div class="pf-kpi [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#e2e8f0)] rounded-[10px] py-[9px] px-[11px]"><div class="pf-kpi-lbl">Pokédex Caught</div><div class="pf-kpi-val text-[18px] font-black [margin:1px_0_2px] tabular-nums">${pr.dexCaught || 0}</div><div class="pf-kpi-sub">${pr.dexSeen || 0} seen · ${pr.altForms || 0} alt forms</div></div>` +
        `<div class="pf-kpi [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#e2e8f0)] rounded-[10px] py-[9px] px-[11px]"><div class="pf-kpi-lbl">Gym Badges</div><div class="pf-kpi-val text-[18px] font-black [margin:1px_0_2px] tabular-nums">${pr.badges || 0} / 16</div><div class="pf-kpi-sub">${pr.unovaBadges || 0} Unova · ${pr.johtoBadges || 0} Johto</div></div>` +
        `<div class="pf-kpi [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#e2e8f0)] rounded-[10px] py-[9px] px-[11px]"><div class="pf-kpi-lbl">Shinies &amp; Legends</div><div class="pf-kpi-val text-[18px] font-black [margin:1px_0_2px] tabular-nums">✨ ${pr.shinies || 0}</div><div class="pf-kpi-sub">${pr.legendaries || 0} legendaries</div></div>` +
        `<div class="pf-kpi [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#e2e8f0)] rounded-[10px] py-[9px] px-[11px]"><div class="pf-kpi-lbl">Progress</div><div class="pf-kpi-val text-[18px] font-black [margin:1px_0_2px] tabular-nums">${ucFmtPlayTime(pr.playTimeSeconds)}</div><div class="pf-kpi-sub">${pr.trainersDefeated || 0} trainers · ${pr.zonesCompleted || 0} zones</div></div>` +
        `</div>${
          teamHtml
            ? `<div class="text-[11px] font-extrabold uppercase text-muted-foreground mb-1.5">Team (${team.length})</div><div class="grid grid-cols-2 gap-[7px]">${teamHtml}</div>`
            : ''
        }`;
    } catch (error) {
      body.innerHTML = `<div class="uc-empty">Could not load profile: ${esc(getErrMessage(error))}</div>`;
    }
  };
  window.ucCloseProfileModal = closeUcProfileDialog;

  // 2. Cloud Saves (1 MiB .sav)
  window.ucLoadCloudSaves = async function ucLoadCloudSaves(): Promise<void> {
    ucSyncCfgUi();
    const listEl = getEl('uc-cs-list');
    if (!listEl) {
      return;
    }
    if (!UC.backupToken) {
      listEl.innerHTML =
        '<div class="uc-empty"><span>No Cloud Sync Key yet. Upload your save above to create one, or open <strong class="font-semibold text-foreground">Sync Key</strong> to paste your key from another device.</span></div>';
      return;
    }
    listEl.innerHTML = '<div class="loading-preview uc-empty">Loading your Cloud Saves…</div>';
    try {
      const d = await ucFetch('/api/v1/cloudsaves?game=boundless-b2', {
        headers: { 'X-Backup-Token': UC.backupToken },
      });
      _ucLoaded.saves = true;
      const backups: Array<any> = d.backups || [];
      if (backups.length === 0) {
        listEl.innerHTML =
          '<div class="uc-empty">No Cloud Saves stored under this Sync Key yet. Upload a save above to back it up!</div>';
        return;
      }
      listEl.innerHTML = backups
        .map((b) => {
          const m = b.meta || {};
          const kb =
            b.size >= 1_048_576 ? `${(b.size / 1_048_576).toFixed(2)} MiB` : `${Math.round((b.size || 0) / 1024)} KiB`;
          return (
            `<div class="uc-cs-card flex items-center justify-between gap-3 flex-wrap px-4 py-3">` +
            `<div class="min-w-0 flex-1">` +
            `<div class="font-bold text-[13px] text-foreground">${esc(b.label || b.id)}</div>` +
            `<div class="pf-muted text-[11.5px]! mt-0.5! font-mono tabular-nums">` +
            (m.trainerName ? `${esc(m.trainerName)} · ` : '') +
            (m.badges === null || m.badges === undefined ? '' : `${m.badges}/16 Badges · `) +
            (m.dexCaught === null || m.dexCaught === undefined ? '' : `${m.dexCaught} Dex · `) +
            `${kb}${b.updatedMs ? ` · ${ucTimeAgo(b.updatedMs)}` : ''}` +
            `</div></div>` +
            `<div class="pf-row">` +
            `<button type="button" class="pf-btn pf-btn-sm pf-emerald" onclick="ucLoadCloudSaveIntoGuide('${esc(b.id)}')"><span class="ui-ic icon-[lucide--zap]" aria-hidden="true"></span> Load in Guide</button>` +
            `<button type="button" class="pf-btn pf-btn-sm" onclick="ucDownloadCloudSaveFile('${esc(b.id)}')"><span class="ui-ic icon-[lucide--download]" aria-hidden="true"></span> .sav</button>` +
            `<button type="button" class="pf-btn pf-btn-sm pf-danger" onclick="ucDeleteCloudSave('${esc(b.id)}')" aria-label="Delete Cloud Save"><span class="ui-ic icon-[lucide--trash-2]" aria-hidden="true"></span></button>` +
            `</div></div>`
          );
        })
        .join('');
    } catch (error) {
      listEl.innerHTML = `<div class="uc-empty">Could not list Cloud Saves: ${esc(getErrMessage(error))}</div>`;
    }
  };

  async function ucUploadSaveBytes(bytes: Uint8Array, defaultLabel?: string): Promise<void> {
    const msgEl = getEl('uc-cs-msg');
    if (bytes.length > 1_048_576) {
      if (msgEl) {
        msgEl.textContent = 'Save exceeds 1 MiB limit (' + bytes.length + ' bytes).';
      }
      return;
    }
    const labelIn = getInputEl('uc-cs-label');
    const label = (labelIn?.value || '').trim() || defaultLabel || `Save ${new Date().toLocaleDateString()}`;
    if (msgEl) {
      msgEl.textContent = 'Uploading ' + Math.round(bytes.length / 1024) + ' KiB to Unova Connect…';
    }
    try {
      const hdrs: Record<string, string> = { 'Content-Type': 'application/json' };
      if (UC.backupToken) {
        hdrs['X-Backup-Token'] = UC.backupToken;
      }
      const caught = pfGetMergedCaughtSet();
      const body = {
        game: 'boundless-b2',
        label,
        dataB64: ucBytesToB64(bytes),
        meta: {
          trainerName: PF.trainer || '',
          trainerId: PF.tid || 0,
          badges: popcount(PF.unovaBadgeMask || 0) + popcount(PF.johtoBadgeMask || 0),
          dexCaught: caught.size,
          playTimeSeconds: PF.playSeconds || 0,
        },
      };
      const d = await ucFetch('/api/v1/cloudsaves', { method: 'POST', headers: hdrs, body: JSON.stringify(body) });
      if (d.token) {
        UC.backupToken = d.token;
      }
      ucSaveCfg();
      if (labelIn) {
        labelIn.value = '';
      }
      if (msgEl) {
        msgEl.textContent = `Uploaded "${d.label || label}" (${Math.round((d.size || bytes.length) / 1024)} KiB) to Unova Connect!`;
      }
      if (typeof showGuideToast === 'function') {
        showGuideToast('Cloud Save uploaded!');
      }
      await window.ucLoadCloudSaves?.();
    } catch (error) {
      if (msgEl) {
        msgEl.textContent = 'Upload failed: ' + getErrMessage(error);
      }
    }
  }

  window.ucUploadCurrentSave = async function ucUploadCurrentSave(): Promise<void> {
    const lastRawSaveBytes = ctx.getLastRawSaveBytes();
    if (!lastRawSaveBytes || lastRawSaveBytes.length === 0) {
      if (typeof showGuideToast === 'function') {
        showGuideToast('Import a .sav file or download a 3DS backup first, or tap "Upload .sav File"');
      }
      return;
    }
    await ucUploadSaveBytes(
      lastRawSaveBytes,
      `${PF.trainer || 'Trainer'} (${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })})`,
    );
  };
  window.ucUploadSaveFile = async function ucUploadSaveFile(input: HTMLInputElement): Promise<void> {
    const f = input?.files?.[0];
    if (input) {
      input.value = '';
    }
    if (!f) {
      return;
    }
    const bytes = new Uint8Array(await f.arrayBuffer());
    await pfImportSaveBytes(bytes, f.name);
    await ucUploadSaveBytes(bytes, f.name.replace(/\.(sav|dsv|srm)$/i, ''));
  };
  window.ucLoadCloudSaveIntoGuide = async function ucLoadCloudSaveIntoGuide(id: string): Promise<void> {
    if (!UC.backupToken) {
      return;
    }
    try {
      const d = await ucFetch(`/api/v1/cloudsaves/${encodeURIComponent(id)}`, {
        headers: { 'X-Backup-Token': UC.backupToken },
      });
      if (!d.dataB64) {
        throw new Error(t('error.emptySave'));
      }
      const bytes = ucB64ToBytes(d.dataB64);
      await pfImportSaveBytes(bytes, `${d.label || id}.sav`);
      if (typeof showGuideToast === 'function') {
        showGuideToast('Loaded Cloud Save "' + (d.label || id) + '" into guide!');
      }
    } catch (error) {
      if (typeof showGuideToast === 'function') {
        showGuideToast('Load failed: ' + getErrMessage(error));
      }
    }
  };
  window.ucDownloadCloudSaveFile = async function ucDownloadCloudSaveFile(id: string): Promise<void> {
    if (!UC.backupToken) {
      return;
    }
    try {
      const d = await ucFetch(`/api/v1/cloudsaves/${encodeURIComponent(id)}`, {
        headers: { 'X-Backup-Token': UC.backupToken },
      });
      if (!d.dataB64) {
        throw new Error(t('error.emptySave'));
      }
      const bytes = ucB64ToBytes(d.dataB64);
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([new Uint8Array(bytes)], { type: 'application/octet-stream' }));
      a.download = `${(d.label || id).replaceAll(/[^a-z0-9._-]+/gi, '_')}.sav`;
      a.click();
      setTimeout(() => {
        URL.revokeObjectURL(a.href);
      }, 5000);
    } catch (error) {
      if (typeof showGuideToast === 'function') {
        showGuideToast('Download failed: ' + getErrMessage(error));
      }
    }
  };
  window.ucDeleteCloudSave = async function ucDeleteCloudSave(id: string): Promise<void> {
    if (!UC.backupToken) {
      return;
    }
    try {
      await ucFetch(`/api/v1/cloudsaves/${encodeURIComponent(id)}`, {
        method: 'DELETE',
        headers: { 'X-Backup-Token': UC.backupToken },
      });
      if (typeof showGuideToast === 'function') {
        showGuideToast('Deleted Cloud Save');
      }
      await window.ucLoadCloudSaves?.();
    } catch (error) {
      if (typeof showGuideToast === 'function') {
        showGuideToast('Delete failed: ' + getErrMessage(error));
      }
    }
  };

  // 3. Mystery Gift Calendar (67 Live Wonder Cards)
  window.ucOpenGiftDetails = function ucOpenGiftDetails(giftId: string | number): void {
    const g = _ucGiftsCache.find((x) => String(x.id) === String(giftId));
    if (!g) {
      return;
    }
    const itemsById = PF_DATA.itemsById || {};
    const p = g.species ? dexLookup(g.species, g.form || 0) : null;
    const itemInfo = g.item ? itemsById[String(g.item)] : null;
    if (!p) {
      if (itemInfo && typeof openItemModal === 'function') {
        openItemModal(itemInfo[1]);
      }
      return;
    }
    const ab = ucResolveGiftAbility(p, g.abilityType);
    const ballInfo = g.ball ? itemsById[String(g.ball)] : null;
    const mvIds = ((g.moves || []) as Array<number>).filter((m) => m > 0 && Boolean(MOVES[m])).slice(0, 4);
    const st = g.status || (g.active ? 'active' : 'upcoming');
    const dateTxt = g.startsAt && g.endsAt ? `${g.startsAt} to ${g.endsAt}` : g.startsAt || 'Always Active';
    const giftPayload: {
      kind: string;
      tr: string;
      title: string;
      eventName: string;
      lv: number;
      ab: string;
      isHa: boolean;
      it: string;
      itKey: string;
      ball: string;
      ballKey: string;
      otName: string;
      trainerId: number;
      mvs: Array<number>;
      bs: Array<number>;
      sh: number;
      gender?: number;
      perfectIvs: boolean;
      isEgg: boolean;
      status: string;
      dateTxt: string;
      text: string;
    } = {
      kind: 'gift',
      tr: g.title || 'Mystery Gift',
      title: g.title || 'Mystery Gift',
      eventName: g.eventName || 'Special Distribution',
      lv: g.level || 1,
      ab: ab.name,
      isHa: ab.isHa,
      it: itemInfo ? itemInfo[0] : '',
      itKey: itemInfo ? itemInfo[1] : '',
      ball: ballInfo ? ballInfo[0] : '',
      ballKey: ballInfo ? ballInfo[1] : '',
      otName: g.otName || '',
      trainerId: g.trainerId || 0,
      mvs: mvIds,
      bs: (p.st || []).slice(0, 6),
      sh: g.shiny ? 1 : 0,
      perfectIvs: Boolean(g.perfectIvs),
      isEgg: Boolean(g.isEgg),
      status: st,
      dateTxt,
      text: (g.text || '').replaceAll(/\s+/g, ' ').trim(),
    };
    if (g.gender === 0 || g.gender === 1) {
      giftPayload.gender = g.gender;
    }
    openDexModal(p.i, '', undefined, giftPayload);
  };
  window.ucSetGiftFilter = ucSetGiftFilter;
  window.ucLoadGifts = async function ucLoadGifts(): Promise<void> {
    const grid = getEl('uc-gift-grid');
    if (grid && _ucGiftsCache.length === 0) {
      grid.innerHTML = '<div class="loading-preview uc-empty">Loading Mystery Gift calendar…</div>';
    }
    try {
      const d = await ucFetch('/api/v1/gifts?game=boundless-b2&schedule=all');
      _ucLoaded.gifts = true;
      _ucGiftsCache = d.gifts || [];
      const badge = getEl('uc-gifts-cnt');
      if (badge) {
        const act =
          d.activeCount === null || d.activeCount === undefined
            ? _ucGiftsCache.filter((g) => g.active || g.status === 'active').length
            : d.activeCount;
        badge.textContent = `${act} LIVE`;
        badge.hidden = act <= 0;
      }
      window.ucRenderGifts?.();
    } catch (error) {
      if (grid) {
        grid.innerHTML = `<div class="uc-empty">Could not load Mystery Gifts: ${esc(getErrMessage(error))}</div>`;
      }
    }
  };
  window.ucRenderGifts = function ucRenderGifts(): void {
    const grid = getEl('uc-gift-grid');
    if (!grid) {
      return;
    }
    const itemsById = PF_DATA.itemsById || {};
    const q = (getInputEl('uc-gift-q')?.value || '').trim().toLowerCase();
    const order: Record<string, number> = { active: 0, upcoming: 1, ended: 2 };
    const stLbls = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'];
    const rows = _ucGiftsCache
      .filter((g) => {
        const st = g.status || (g.active ? 'active' : 'upcoming');
        if (profileTabs.gifts !== 'all' && st !== profileTabs.gifts) {
          return false;
        }
        if (q) {
          const sp = g.species ? dexLookup(g.species, g.form || 0) : null;
          const it = g.item ? itemsById[String(g.item)]?.[0] : '';
          const ab = sp ? ucResolveGiftAbility(sp, g.abilityType).name : '';
          const mvs = ((g.moves || []) as Array<number>).map((m) => MOVES[m]?.[0] || '').join(' ');
          const hay =
            `${g.title || ''} ${g.eventName || ''} ${g.text || ''} ${sp?.n || ''} ${ab} ${it || ''} ${mvs} ${g.otName || ''}`.toLowerCase();
          if (!hay.includes(q)) {
            return false;
          }
        }
        return true;
      })
      .sort((a, b) => {
        const sa = order[a.status || (a.active ? 'active' : 'upcoming')] ?? 1;
        const sb = order[b.status || (b.active ? 'active' : 'upcoming')] ?? 1;
        if (sa !== sb) {
          return sa - sb;
        }
        return (a.startsAtMs || 0) - (b.startsAtMs || 0);
      });
    if (rows.length === 0) {
      grid.innerHTML = '<div class="uc-empty col-span-full!">No Mystery Gifts match this filter.</div>';
      return;
    }
    grid.innerHTML = rows
      .map((g) => {
        const st = g.status || (g.active ? 'active' : 'upcoming');
        const isLive = st === 'active';
        const isEnded = st === 'ended';
        const p = g.species ? dexLookup(g.species, g.form || 0) : null;
        const spr = g.species ? ucMonSpr(g.species, g.form || 0, g.shiny) : '';
        const itemInfo = g.item ? itemsById[String(g.item)] : null;
        const ballInfo = g.ball ? itemsById[String(g.ball)] : null;
        const dateTxt = g.startsAt && g.endsAt ? `${g.startsAt} to ${g.endsAt}` : g.startsAt || 'Always Active';
        const stPill = isLive
          ? '<span class="uc-gift-status is-live"><span class="uc-dot w-1.5 h-1.5 rounded-full shrink-0 bg-current inline-block"></span>LIVE</span>'
          : isEnded
            ? '<span class="uc-gift-status is-ended">Ended</span>'
            : '<span class="uc-gift-status is-upcoming"><span class="icon-[lucide--calendar] size-3 shrink-0" aria-hidden="true"></span>Upcoming</span>';
        const descTxt = (
          g.text ||
          'Claim from the Deliveryman inside any Pokémon Center via Mystery Gift, then Receive via Nintendo WFC.'
        )
          .replaceAll(/\s+/g, ' ')
          .trim();
        const evFoot = `${g.eventName || 'Special Distribution'} · ${dateTxt}`;

        if (!p) {
          const itKey = itemInfo ? itemInfo[1] : '';
          const itIcUrl = itKey ? ITEM_ICONS[itKey] : '';
          const itDesc =
            (itKey && ITEMS_DB[itKey]?.[3]) ||
            'Claim from the Deliveryman in any Pokémon Center via Mystery Gift, then Receive via Nintendo WFC.';
          return (
            `<article class="uc-gift-card is-item-gift${isLive ? ' is-live' : isEnded ? ' is-ended' : ''}" data-gift-id="${esc(String(g.id))}" role="button" tabindex="0">` +
            `<div class="uc-gift-hdr flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 border-b border-border bg-[var(--background)]/50">` +
            `<div class="uc-gift-hdr-l flex items-center gap-1.5 min-w-0 flex-1">` +
            `<span class="uc-gift-sp-nm font-bold text-[14px] text-foreground truncate" title="${esc(g.title || 'Mystery Gift')}">${esc(g.title || 'Mystery Gift')}</span>` +
            `</div>` +
            `<div class="uc-gift-hdr-r flex items-center gap-1.5 shrink-0">${stPill}</div>` +
            `</div>` +
            `<div class="uc-gift-body flex items-start gap-3.5 px-4 py-3.5 flex-1 min-w-0">` +
            `<div class="uc-gift-item-spr w-12 h-12 shrink-0 grid place-items-center">${itIcUrl ? `<img src="${itIcUrl}" alt="${esc(itemInfo?.[0] || '')}" class="w-10 h-10 object-contain [image-rendering:pixelated]" loading="lazy">` : `<span class="icon-[lucide--gift] size-6 text-muted-foreground" aria-hidden="true"></span>`}</div>` +
            `<div class="uc-gift-info flex-1 min-w-0 flex flex-col gap-1">` +
            `<div class="text-[11px] font-mono font-semibold uppercase tracking-[0.06em] text-muted-foreground">Special Item Distribution</div>` +
            `<div class="text-[12px] text-foreground">${itemInfo ? `<b class="clk-inline" role="button" tabindex="0" data-item-link="${esc(itKey)}">${esc(itemInfo[0])}</b>` : '<b>Mystery Gift Item</b>'} <span class="text-muted-foreground">· Deliveryman</span></div>` +
            `<div class="text-[11px] leading-[1.4] text-muted-foreground line-clamp-2" title="${esc(descTxt)}">${esc(descTxt)}</div>` +
            `</div>` +
            `</div>` +
            `<div class="uc-gift-item-eff-bar px-4 py-2.5 border-t border-border bg-[var(--background)]/40 text-[11px] leading-[1.4] text-muted-foreground">` +
            `<span class="uc-gift-item-eff" title="${esc(itDesc)}">${esc(itDesc)}</span>` +
            `</div>` +
            `<div class="uc-gift-foot flex items-center justify-between gap-2 px-4 py-2 border-t border-border bg-[var(--background)]/50 text-[11px] text-muted-foreground">` +
            `<span class="uc-gift-ev min-w-0 truncate font-mono text-[10.5px]" title="${esc(evFoot)}">${esc(evFoot)}</span>${
              itemInfo
                ? `<span class="uc-gift-cta inline-flex items-center gap-0.5 text-[11px] font-bold text-foreground shrink-0">Item <span class="icon-[lucide--chevron-right] size-3.5 shrink-0 text-muted-foreground" aria-hidden="true"></span></span>`
                : `<span class="font-mono text-[10.5px] text-muted-foreground shrink-0">WFC Event</span>`
            }</div>` +
            `</article>`
          );
        }

        const ab = ucResolveGiftAbility(p, g.abilityType);
        const abKey = ab.name ? ab.name.toLowerCase().replaceAll(/[^a-z0-9]/g, '') : '';
        const abHtml = ab.name
          ? `<b class="clk-inline font-semibold text-foreground${ab.isHa ? ' uc-gift-ha' : ''}" role="button" tabindex="0" data-ab-link="${esc(abKey)}">${ab.isHa ? 'HA: ' : ''}${esc(ab.name)}</b>`
          : '';
        const itKey = itemInfo ? itemInfo[1] : '';
        const itIc =
          itKey && ITEM_ICONS[itKey]
            ? `<img class="uc-gift-inline-ic w-3.5 h-3.5 object-contain [image-rendering:pixelated] shrink-0 align-middle" src="${ITEM_ICONS[itKey]}" alt="">`
            : '';
        const itemHtml = itemInfo
          ? `<span class="clk-inline uc-gift-item" role="button" tabindex="0" data-item-link="${esc(itKey)}">${itIc}${esc(itemInfo[0])}</span>`
          : '';
        const ballKey = ballInfo ? ballInfo[1] : '';
        const ballIc =
          ballKey && ITEM_ICONS[ballKey]
            ? `<img class="uc-gift-inline-ic w-3.5 h-3.5 object-contain [image-rendering:pixelated] shrink-0 align-middle" src="${ITEM_ICONS[ballKey]}" alt="" title="${esc(ballInfo?.[0] || '')}">`
            : '';
        const otHtml = g.otName
          ? `<span class="uc-gift-ot">${ballIc}OT: ${esc(g.otName)}</span>`
          : ballInfo
            ? `<span class="uc-gift-ot">${ballIc}${esc(ballInfo[0])}</span>`
            : '';
        const loadoutBits = [abHtml, itemHtml, otHtml]
          .filter(Boolean)
          .join('<span class="uc-gift-sep opacity-45">·</span>');

        const statsHtml =
          `<div class="uc-gift-stats grid grid-cols-6 gap-px bg-[var(--border)] border border-border rounded-[4px] overflow-hidden mt-0.5">` +
          stLbls
            .map(
              (lb, si) =>
                `<div class="uc-gift-stat bg-card py-1 px-0.5 text-center">` +
                `<span class="block font-mono text-[8px] font-bold uppercase tracking-[0.04em] text-muted-foreground leading-none">${lb}</span>` +
                `<b class="block font-mono text-[11px] font-bold text-foreground tabular-nums leading-tight mt-0.5">${p.st?.[si] ?? ''}</b>` +
                `</div>`,
            )
            .join('') +
          `</div>`;

        const mvRows: Array<string> = [];
        for (const mid of (g.moves || []) as Array<number>) {
          if (mvRows.length >= 4) {
            break;
          }
          if (mid <= 0) {
            continue;
          }
          const mv = MOVES[mid];
          if (!mv) {
            continue;
          }
          const isVar = mv[3] === 1;
          const bp = mv[3] > 1 ? String(mv[3]) : isVar ? 'Var' : '-';
          const bpCls = isVar
            ? ' text-muted-foreground text-[9.5px] uppercase'
            : mv[3] <= 0
              ? ' text-muted-foreground/60'
              : ' text-foreground';
          const isStab = mv[2] !== 0 && (p.t || []).includes(mv[1]);
          const stabMark = isStab
            ? '<span class="uc-gift-stab text-amber-500 dark:text-amber-400 text-[10px] leading-none shrink-0" title="1.5× Same-Type Attack Bonus">★</span>'
            : '';
          const tCol = TCOL[mv[1]] ?? '#52525b';
          mvRows.push(
            `<div class="uc-gift-mv clk-row flex items-center gap-1.5 px-3 py-2 bg-card hover:bg-[var(--surface-elevated)] cursor-pointer transition-colors min-w-0" style="box-shadow:inset 3px 0 0 ${tCol}" data-move-link="${mid}" role="button" tabindex="0" title="Click for full move details">` +
              `<span class="flex items-center gap-1 flex-1 min-w-0"><span class="uc-mv-txt text-[11.5px] font-semibold text-foreground truncate">${esc(mv[0])}</span>${stabMark}</span>` +
              `<span class="inline-flex items-center gap-1.5 shrink-0">${catImg(mv[2])}<span class="font-mono text-[11px] font-bold tabular-nums min-w-[2ch] text-right${bpCls}">${bp}</span></span>` +
              `</div>`,
          );
        }
        const mvRowsHtml = mvRows.join('');
        const typeBadges = (p.t || []).map(tpill).join('');

        return (
          `<article class="uc-gift-card${g.shiny ? ' shiny-card' : ''}${isLive ? ' is-live' : isEnded ? ' is-ended' : ''}" data-gift-id="${esc(String(g.id))}" role="button" tabindex="0">` +
          `<div class="uc-gift-hdr flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 border-b border-border bg-[var(--background)]/50">` +
          `<div class="uc-gift-hdr-l flex items-center gap-1.5 flex-wrap min-w-0">` +
          `<span class="font-mono text-[11px] font-bold text-muted-foreground tabular-nums shrink-0">#${String(p.d).padStart(3, '0')}</span>` +
          `<span class="uc-gift-sp-nm font-bold text-[14px] text-foreground truncate min-w-0">${esc(p.n)}</span>${
            g.gender === 0 || g.gender === 1 ? formatGenderBadgeHtml(g.gender, 'shrink-0 text-[10px]') : ''
          }${
            g.level
              ? `<span class="uc-gift-lv font-mono text-[10px] font-bold px-1.5 py-0.5 rounded-[4px] bg-[var(--surface-elevated)] border border-border text-muted-foreground whitespace-nowrap shrink-0 leading-none">Lv ${g.level}</span>`
              : ''
          }${g.shiny ? `<span class="uc-gift-tag is-shiny" title="Guaranteed Shiny!">★ SHINY</span>` : ''}${
            g.perfectIvs ? `<span class="uc-gift-tag is-iv" title="Guaranteed 6×31 IVs">6×31</span>` : ''
          }${g.isEgg ? `<span class="uc-gift-tag is-egg">EGG</span>` : ''}</div>` +
          `<div class="uc-gift-hdr-r flex items-center gap-1.5 shrink-0">` +
          `<div class="uc-gift-types flex items-center gap-1 shrink-0">${typeBadges}</div>${stPill}</div>` +
          `</div>` +
          `<div class="uc-gift-body flex items-start gap-3.5 px-4 py-3.5 flex-1 min-w-0">` +
          `<img class="uc-gift-spr w-16 h-16 object-contain [image-rendering:pixelated] shrink-0" src="${spr}" alt="${esc(p.n)}${g.shiny ? ' (Shiny)' : ''}" width="64" height="64" loading="lazy" decoding="async">` +
          `<div class="uc-gift-info flex-1 min-w-0 flex flex-col gap-1.5">` +
          `<div class="uc-gift-ev-ttl text-[12px] font-bold text-foreground truncate" title="${esc(g.title || 'Mystery Gift')}">${esc(g.title || 'Mystery Gift')}</div>` +
          `<div class="uc-gift-loadout flex items-center flex-wrap gap-x-1.5 gap-y-0.5 text-[11px] text-muted-foreground min-w-0">${loadoutBits || '<span>Special Distribution</span>'}</div>${
            statsHtml
          }<div class="text-[11px] leading-[1.4] text-muted-foreground line-clamp-2" title="${esc(descTxt)}">${esc(descTxt)}</div>` +
          `</div>` +
          `</div>${
            mvRowsHtml
              ? `<div class="uc-gift-mvs grid grid-cols-2 gap-px bg-[var(--border)] border-t border-border">${mvRowsHtml}</div>`
              : ''
          }<div class="uc-gift-foot flex items-center justify-between gap-2 px-4 py-2 border-t border-border bg-[var(--background)]/50 text-[11px] text-muted-foreground">` +
          `<span class="uc-gift-ev min-w-0 truncate font-mono text-[10.5px] tabular-nums" title="${esc(evFoot)}">BST <b class="text-foreground">${p.st?.[6] ?? ''}</b> · ${esc(evFoot)}</span>` +
          `<span class="uc-gift-cta inline-flex items-center gap-0.5 text-[11px] font-bold text-foreground shrink-0">Details <span class="icon-[lucide--chevron-right] size-3.5 shrink-0 text-muted-foreground" aria-hidden="true"></span></span>` +
          `</div>` +
          `</article>`
        );
      })
      .join('');
  };

  // 4. GTS Browser
  window.ucLoadGts = async function ucLoadGts(): Promise<void> {
    const grid = getEl('uc-gts-grid');
    if (grid) {
      grid.innerHTML = '<div class="loading-preview uc-empty col-span-full!">Loading live GTS listings…</div>';
    }
    try {
      const openOnly = profileChecks['uc-gts-open'] ? '&openOnly=1' : '';
      const d = await ucFetch(`/api/v1/dpw/gts/listings?game=boundless-b2${openOnly}`);
      _ucLoaded.gts = true;
      _ucGtsCache = d.listings || [];
      const badge = getEl('uc-gts-cnt');
      if (badge) {
        badge.textContent = String(_ucGtsCache.length);
        badge.hidden = _ucGtsCache.length === 0;
      }
      window.ucRenderGts?.();
    } catch (error) {
      if (grid) {
        grid.innerHTML = `<div class="uc-empty col-span-full!">Could not load GTS listings: ${esc(getErrMessage(error))}</div>`;
      }
    }
  };
  window.ucRenderGts = function ucRenderGts(): void {
    const grid = getEl('uc-gts-grid');
    if (!grid) {
      return;
    }
    const itemsById = PF_DATA.itemsById || {};
    const abilities = PF_DATA.abilities || [];
    const oq = (getInputEl('uc-gts-offer-q')?.value || '').trim().toLowerCase();
    const wq = (getInputEl('uc-gts-want-q')?.value || '').trim().toLowerCase();
    const rows = _ucGtsCache.filter((r) => {
      const op = dexLookup(r.species, r.form || 0);
      const wp = r.wantSpecies ? dexLookup(r.wantSpecies, 0) : null;
      if (oq && !`${op?.n || ''} ${r.trainerName || ''}`.toLowerCase().includes(oq)) {
        return false;
      }
      if (wq && !(wp?.n || '').toLowerCase().includes(wq)) {
        return false;
      }
      return true;
    });
    if (rows.length === 0) {
      grid.innerHTML =
        '<div class="uc-empty col-span-full!">No active GTS listings found right now. Deposit a Pokémon at any Pokémon Center GTS desk on 3DS to appear here live!</div>';
      return;
    }
    grid.innerHTML = rows
      .map((r) => {
        const op = dexLookup(r.species, r.form || 0);
        const wp = r.wantSpecies ? dexLookup(r.wantSpecies, 0) : null;
        const oSpr = ucMonSpr(r.species, r.form || 0, r.shiny);
        const wSpr = r.wantSpecies ? ucMonSpr(r.wantSpecies, 0, false) : '';
        const itInfo = r.heldItem ? itemsById[String(r.heldItem)] : null;
        const abNm = r.ability ? abilities[r.ability] || '' : '';
        const wantLv = !r.wantMinLv && !r.wantMaxLv ? 'Any Lv' : `Lv ${r.wantMinLv || 1}–${r.wantMaxLv || 100}`;
        const offerG = formatGenderBadgeHtml(gtsGenderToCode(r.gender), 'ml-0.5');
        const wantG =
          formatGenderBadgeHtml(gtsGenderToCode(r.wantGender), 'ml-0.5') ||
          ' <span class="text-muted-foreground font-semibold text-[11px]">Any</span>';
        return (
          `<div class="uc-gts-card rounded-[13px] py-3 px-[13px] flex flex-col gap-[9px] [background:var(--bg-soft,_#f8fafc)] [border:1px_solid_var(--border,_#e2e8f0)] min-w-0">` +
          `<div class="uc-gts-pair grid grid-cols-[minmax(0,_1fr)_auto_minmax(0,_1fr)] gap-2 items-center">` +
          `<div class="uc-gts-side cursor-pointer!"${op ? ` role="button" tabindex="0" data-keyboard-action data-dex="${op.i}"` : ''}>${
            oSpr ? `<img src="${oSpr}" alt="${esc(op?.n || '')}">` : ''
          }<div class="min-w-0"><div class="font-black text-[12.5px]">${r.shiny ? '✨ ' : ''}${esc(op?.n || '#' + r.species)}${offerG}</div>` +
          `<div class="pf-muted text-[11px]!">Lv ${r.level || '?'}${abNm ? ' · ' + esc(abNm) : ''}</div>${
            itInfo
              ? `<div class="pf-muted text-[10.5px]!">🎒 <span class="clk-inline" role="button" tabindex="0" data-item-link="${esc(itInfo[1])}">${esc(itInfo[0])}</span></div>`
              : ''
          }</div></div>` +
          `<div class="uc-gts-arr inline-flex flex-col items-center gap-0.5 font-mono text-[9.5px] font-bold uppercase text-milestone-fg"><span class="icon-[lucide--arrow-right-left] size-3.5" aria-hidden="true"></span><span>Wants</span></div>` +
          `<div class="uc-gts-side cursor-pointer!"${wp ? ` role="button" tabindex="0" data-keyboard-action data-dex="${wp.i}"` : ''}>${
            wSpr ? `<img src="${wSpr}" alt="${esc(wp?.n || '')}">` : ''
          }<div class="min-w-0"><div class="font-black text-[12.5px]">${esc(wp?.n || '#' + r.wantSpecies)}${wantG}</div>` +
          `<div class="pf-muted text-[11px]!">${esc(wantLv)}</div></div></div>` +
          `</div>` +
          `<div class="pf-row justify-between! text-[11px]!">` +
          `<span class="pf-muted">Trainer: <b>${esc(r.trainerName || 'Unknown')}</b>${r.otTid ? ' · TID ' + String(r.otTid).padStart(5, '0') : ''}</span>` +
          `<span class="pf-muted">${r.postedMs ? ucTimeAgo(r.postedMs) : ''}</span>` +
          `</div></div>`
        );
      })
      .join('');
  };

  function refreshUnovaTab(): void {
    ucSyncCfgUi();
    if (!_ucHealthChecked) {
      void ucCheckHealth();
    }
    window.ucSetSubTab?.(_ucSubTab);
  }

  return {
    getConfig: () => UC,
    ucBase,
    ucSyncCfgUi,
    ucDiscoverFromLiveSync,
    ucCheckHealth,
    ucUploadSaveBytes,
    refreshUnovaTab,
  };
}
