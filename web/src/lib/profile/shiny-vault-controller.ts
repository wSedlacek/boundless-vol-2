import { Effect, Option, Schema } from 'effect';
import { t } from '../i18n';
import { confirmation, profileChecks } from '../profile-controls.svelte';
import { mountShinyCounter } from '../profile-popups';
import { deleteSnapshot, listSnapshots, readSnapshot, saveSnapshot, togglePin, vaultArchive } from '../save-vault';
import { crc16 } from './save-parser';
import type { LiveBattleOpponent } from './save-parser';
import { SH_STORE_KEY, getButtonEl, getDocumentPiP, getEl, getSelectEl, popcount, trainerKey } from './dom-helpers';
import type { ComboHandle, ProfileRuntimeCtx, ShinyHuntState, ShinyVaultController } from './dom-helpers';

const SH_ODDS: ReadonlyArray<readonly [number, number]> = [
  [512, 171],
  [512, 171],
  [455.4, 164.3],
  [409.9, 158],
  [372.7, 152.1],
  [341.7, 146.7],
  [256.4, 128.4],
  [293, 137],
  [228, 120.9],
  [158, 98],
];

const SH_METHOD_NAMES = [
  'Wild / Grass',
  'DexNav 0–4',
  'DexNav 5–9',
  'DexNav 10–24',
  'DexNav 25–49',
  'DexNav 50–99',
  'DexNav 50+ Chain 50+',
  'DexNav 100+',
  'DexNav 100+ Chain 50+',
  'DexNav 100+ Chain 100+',
];

const ShinyHuntHistoryEntrySchema = Schema.Struct({
  pidx: Schema.Finite,
  name: Schema.String,
  count: Schema.Finite,
  method: Schema.String,
  date: Schema.String,
});

const ShinyHuntStateSchema = Schema.Struct({
  targetPidx: Schema.optionalKey(Schema.Finite),
  count: Schema.optionalKey(Schema.Finite),
  method: Schema.optionalKey(Schema.Finite),
  charm: Schema.optionalKey(Schema.Boolean),
  history: Schema.optionalKey(Schema.Array(ShinyHuntHistoryEntrySchema)),
  elapsedSec: Schema.optionalKey(Schema.Finite),
});

const decodeShinyHuntState = Schema.decodeUnknownOption(Schema.fromJsonString(ShinyHuntStateSchema));

function fmtShTime(sec: number): string {
  const s = Math.max(0, Math.floor(sec || 0));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const r = s % 60;
  return h > 0 ? `${h}h ${String(m).padStart(2, '0')}m` : `${m}:${String(r).padStart(2, '0')}`;
}

export function createShinyVaultController(ctx: ProfileRuntimeCtx): ShinyVaultController {
  const { DEX, DEX_BY_I, MON_IMG, esc, getShinyImg, showGuideToast } = ctx.deps;
  const PF = ctx.pf;

  const SH: ShinyHuntState = {
    targetPidx: DEX[0]?.i || 1,
    count: 0,
    method: 0,
    charm: false,
    history: [],
    elapsedSec: 0,
  };

  try {
    const s = localStorage.getItem(SH_STORE_KEY);
    if (s) {
      const parsed = decodeShinyHuntState(s);
      if (Option.isSome(parsed)) {
        const v = parsed.value;
        if (typeof v.targetPidx === 'number' && Number.isFinite(v.targetPidx)) {
          SH.targetPidx = v.targetPidx;
        }
        if (typeof v.count === 'number' && Number.isFinite(v.count) && v.count >= 0) {
          SH.count = Math.floor(v.count);
        }
        if (typeof v.method === 'number' && Number.isFinite(v.method) && v.method >= 0) {
          SH.method = Math.floor(v.method);
        }
        if (typeof v.charm === 'boolean') {
          SH.charm = v.charm;
        }
        if (v.history) {
          SH.history = v.history.map((entry) => ({ ...entry }));
        }
        if (typeof v.elapsedSec === 'number' && Number.isFinite(v.elapsedSec) && v.elapsedSec >= 0) {
          SH.elapsedSec = Math.floor(v.elapsedSec);
        }
      }
    }
  } catch {
    /* ignore storage error */
  }

  let _shTimerId: ReturnType<typeof setInterval> | null = null;
  let _shTimerStartedAt = 0;
  let _shTimerBaseSec = 0;
  let _shTargetCombo: ComboHandle | null = null;

  function syncShElapsed(): void {
    if (_shTimerId && _shTimerStartedAt > 0) {
      SH.elapsedSec = _shTimerBaseSec + Math.max(0, Math.floor((Date.now() - _shTimerStartedAt) / 1000));
    }
  }

  function saveSh(): void {
    try {
      localStorage.setItem(SH_STORE_KEY, JSON.stringify(SH));
    } catch {
      /* ignore storage error */
    }
  }

  function shRender(): void {
    syncShElapsed();
    const p = DEX_BY_I[SH.targetPidx] || DEX[0];
    if (!p) {
      return;
    }
    const spr = (typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || MON_IMG[p.s] || '';
    const imgEl = document.querySelector<HTMLImageElement>('#sh-spr');
    const nmEl = getEl('sh-name');
    const cEl = getEl('sh-count');
    const oEl = getEl('sh-odds-line');
    if (imgEl) {
      imgEl.src = spr;
    }
    if (nmEl) {
      nmEl.textContent = `#${String(p.d).padStart(3, '0')} ${p.n}`;
    }
    if (cEl && cEl.tagName !== 'INPUT') {
      cEl.textContent = SH.count.toLocaleString();
    }
    const pair: readonly [number, number] = SH_ODDS[SH.method] ?? [2048, 683];
    const denom = SH.charm ? pair[1] : pair[0];
    const prob = 1 - (1 - 1 / denom) ** SH.count;
    const enc95 = Math.round(Math.log(0.05) / Math.log(1 - 1 / denom));

    const kOdds = getEl('sh-kpi-odds');
    const kCum = getEl('sh-kpi-cum');
    const k95 = getEl('sh-kpi-95');
    const kPace = getEl('sh-kpi-pace');
    if (kOdds) {
      kOdds.textContent = `1 / ${Math.round(denom).toLocaleString()}`;
    }
    if (kCum) {
      kCum.textContent = `${(prob * 100).toFixed(1)}%`;
    }
    if (k95) {
      k95.textContent = enc95.toLocaleString();
    }
    if (kPace) {
      if (SH.elapsedSec > 0) {
        const perHr = SH.count > 0 && SH.elapsedSec >= 10 ? Math.round((SH.count / SH.elapsedSec) * 3600) : 0;
        kPace.textContent = perHr > 0 ? `${perHr}/hr · ${fmtShTime(SH.elapsedSec)}` : fmtShTime(SH.elapsedSec);
      } else {
        kPace.textContent = 'Timer Off';
      }
    }

    // Visual Odds Progress Bar & Luck Pill
    const ratio = denom > 0 ? SH.count / denom : 0;
    const barFill = getEl('sh-prog-fill');
    const pLeft = getEl('sh-prog-left');
    const pRight = getEl('sh-prog-right');
    const luckPill = getEl('sh-luck-pill');
    if (barFill) {
      barFill.style.width = `${Math.min(100, Math.round(ratio * 100))}%`;
      barFill.className = `sh-prog-fill${ratio >= 1.5 ? ' is-over' : ratio >= 1 ? ' is-at' : ''}`;
    }
    if (pLeft) {
      pLeft.textContent = `${Math.round(ratio * 100)}% of expected odds (${ratio.toFixed(2)}×)`;
    }
    if (pRight) {
      pRight.textContent = `1× odds: ${Math.round(denom).toLocaleString()}`;
    }
    if (luckPill) {
      if (SH.count === 0) {
        luckPill.className = 'sh-luck-badge is-ready';
        luckPill.innerHTML = '<span class="sh-luck-dot" aria-hidden="true"></span><span>Ready</span>';
      } else if (ratio < 1) {
        luckPill.className = 'sh-luck-badge is-ok';
        luckPill.innerHTML = '<span class="sh-luck-dot" aria-hidden="true"></span><span>Under Odds</span>';
      } else if (ratio < 2) {
        luckPill.className = 'sh-luck-badge is-warn';
        luckPill.innerHTML = '<span class="sh-luck-dot" aria-hidden="true"></span><span>Over Odds</span>';
      } else {
        luckPill.className = 'sh-luck-badge is-err';
        luckPill.innerHTML = `<span class="sh-luck-dot" aria-hidden="true"></span><span>${ratio.toFixed(1)}× Over Odds</span>`;
      }
    }

    if (oEl) {
      oEl.innerHTML = `Odds: <b>1 / ${Math.round(denom)}</b> · Cumulative chance after ${SH.count}: <b>${(prob * 100).toFixed(1)}%</b> · 95% threshold: <b>${enc95.toLocaleString()}</b>`;
    }

    const tLbl = getEl('sh-timer-lbl');
    if (tLbl) {
      tLbl.textContent = _shTimerId
        ? `Pause (${fmtShTime(SH.elapsedSec)})`
        : SH.elapsedSec > 0
          ? `Resume (${fmtShTime(SH.elapsedSec)})`
          : 'Start Timer';
    }

    const hEl = getEl('sh-history');
    if (hEl) {
      hEl.innerHTML =
        SH.history.length > 0
          ? SH.history
              .map((h, idx) => {
                const hp = h.pidx ? DEX_BY_I[h.pidx] : null;
                const hSpr = hp ? (typeof getShinyImg === 'function' ? getShinyImg(hp.s) : MON_IMG[hp.s]) || '' : '';
                return (
                  `<div class="pf-journal-item sh-log-item">` +
                  `<span class="sh-log-l inline-flex items-center gap-2 min-w-0">${hSpr ? `<img class="sh-log-spr" src="${hSpr}" alt="">` : '✨'}<span><b>${esc(h.name)}</b> · <b>${Number(h.count || 0).toLocaleString()}</b> enc${h.method ? ` <small class="pf-muted">(${esc(h.method)})</small>` : ''}</span></span>` +
                  `<span class="pf-row"><span class="pf-muted">${esc(h.date)}</span><button type="button" class="pf-btn pf-btn-sm pf-danger" onclick="shDeleteHistory(${idx})" title="Remove log entry" aria-label="Remove log entry">✕</button></span>` +
                  `</div>`
                );
              })
              .join('')
          : '<div class="pf-flush-empty">No completed hunts logged yet. Mark a hunt Caught to build your Shiny Trophy Log.</div>';
    }
    if (window._shFloatUpdate) {
      window._shFloatUpdate();
    }
  }

  window.shSelectTarget = function shSelectTarget(v: number): void {
    SH.targetPidx = Number(v);
    _shTargetCombo?.setValue(String(SH.targetPidx));
    saveSh();
    shRender();
  };

  window.shUpdateOdds = function shUpdateOdds(): void {
    SH.method = Number(getSelectEl('sh-method-sel')?.value || 0);
    SH.charm = profileChecks['sh-charm-cb'];
    saveSh();
    shRender();
  };

  window.shStep = function shStep(delta: number): void {
    SH.count = Math.max(0, (SH.count || 0) + delta);
    saveSh();
    shRender();
  };

  window.shPromptEditCount = function shPromptEditCount(): void {
    const btn = getEl('sh-count');
    if (!btn || btn.tagName === 'INPUT') {
      return;
    }
    const inp = document.createElement('input');
    inp.type = 'number';
    inp.min = '0';
    inp.max = '999999';
    inp.id = 'sh-count';
    inp.className = 'sh-counter-inp';
    inp.value = String(SH.count || 0);
    const commit = (): void => {
      const next = Math.max(0, Math.min(999_999, Math.floor(Number(inp.value) || 0)));
      SH.count = next;
      saveSh();
      const restored = document.createElement('button');
      restored.type = 'button';
      restored.id = 'sh-count';
      restored.className = 'sh-counter';
      restored.title = 'Click to set encounter count directly';
      restored.setAttribute('onclick', 'shPromptEditCount()');
      restored.textContent = SH.count.toLocaleString();
      inp.replaceWith(restored);
      shRender();
    };
    inp.addEventListener('blur', commit);
    inp.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        e.preventDefault();
        inp.blur();
      } else if (e.key === 'Escape') {
        inp.value = String(SH.count || 0);
        inp.blur();
      }
    });
    btn.replaceWith(inp);
    inp.focus();
    inp.select();
  };

  window.shToggleTimer = function shToggleTimer(): void {
    if (_shTimerId) {
      syncShElapsed();
      clearInterval(_shTimerId);
      _shTimerId = null;
      _shTimerStartedAt = 0;
      saveSh();
      shRender();
    } else {
      _shTimerBaseSec = SH.elapsedSec || 0;
      _shTimerStartedAt = Date.now();
      let lastSavedSec = _shTimerBaseSec;
      _shTimerId = setInterval(() => {
        syncShElapsed();
        if (SH.elapsedSec - lastSavedSec >= 10) {
          lastSavedSec = SH.elapsedSec;
          saveSh();
        }
        if (!document.hidden && ctx.pfIsProfileVisible() && ctx.pfGetActiveToolPage() === 'shiny') {
          shRender();
        }
      }, 1000);
      shRender();
    }
  };

  function resetHunt(): void {
    if (_shTimerId) {
      clearInterval(_shTimerId);
      _shTimerId = null;
    }
    _shTimerStartedAt = 0;
    _shTimerBaseSec = 0;
    SH.count = 0;
    SH.elapsedSec = 0;
    saveSh();
    shRender();
    ctx.pfToast('Shiny hunt counter reset.');
  }

  window.shReset = function shReset(): void {
    if (!SH.count) {
      resetHunt();
      return;
    }
    confirmation.current = {
      title: 'Reset hunt?',
      message: 'Reset current encounter count and timer to 0?',
      action: 'Reset',
      accept: resetHunt,
    };
  };

  window.shDeleteHistory = function shDeleteHistory(idx: number): void {
    if (!SH.history?.[idx]) {
      return;
    }
    SH.history.splice(idx, 1);
    saveSh();
    shRender();
  };

  window.shMarkCaught = function shMarkCaught(): void {
    const p = DEX_BY_I[SH.targetPidx] || DEX[0];
    const mName = SH_METHOD_NAMES[SH.method] || 'Wild';
    SH.history.unshift({
      pidx: p ? p.i : 0,
      name: p ? p.n : 'Pokémon',
      count: SH.count,
      method: mName + (SH.charm ? ' + Charm' : ''),
      date: new Date().toLocaleDateString(),
    });
    if (p) {
      ctx.pfAddSortedUnique('shinySpeciesIds', ctx.indexSets.shiny, p.d);
      ctx.savePfState({ immediate: true });
      ctx.pfMarkDirty('kpis', 'dashboard', 'topbar');
      ctx.pfFlushDirtyPanels();
      ctx.addJournal('✨', `Shiny Hunt complete: ${p.n} in ${SH.count.toLocaleString()} encounters!`);
      ctx.pfToast(`Logged Shiny ${p.n} (${SH.count.toLocaleString()} encounters)!`);
    }
    if (_shTimerId) {
      clearInterval(_shTimerId);
      _shTimerId = null;
    }
    _shTimerStartedAt = 0;
    _shTimerBaseSec = 0;
    SH.count = 0;
    SH.elapsedSec = 0;
    saveSh();
    shRender();
    globalThis.dispatchEvent(new Event('guide:milestone'));
  };

  function shOnLiveWildEncounter(opps: Array<LiveBattleOpponent>): void {
    if (!profileChecks['sh-autols-cb']) {
      return;
    }
    const p = DEX_BY_I[SH.targetPidx];
    if (!p) {
      return;
    }
    if (opps.some((o) => o.species === p.d)) {
      window.shStep?.(1);
    }
  }

  function shOnLiveShinyCaught(speciesId: number): void {
    const p = DEX_BY_I[SH.targetPidx];
    if (p && p.d === speciesId && SH.count > 0) {
      window.shMarkCaught?.();
    }
  }

  function mountFloatingShinyWin(win: Window): void {
    const els = mountShinyCounter(win, (delta: number) => window.shStep?.(delta));
    window._shFloatUpdate = () => {
      if (win.closed) {
        window._shFloatUpdate = null;
        return;
      }
      const p = DEX_BY_I[SH.targetPidx] || DEX[0];
      if (p) {
        els.img.src = (typeof getShinyImg === 'function' ? getShinyImg(p.s) : MON_IMG[p.s]) || '';
        els.name.textContent = p.n;
      }
      els.count.textContent = SH.count.toLocaleString();
    };
    window._shFloatUpdate();
  }

  window.shOpenFloating = async function shOpenFloating(): Promise<void> {
    const docPip = getDocumentPiP();
    if (docPip && typeof docPip.requestWindow === 'function') {
      try {
        const pip = await docPip.requestWindow({ width: 240, height: 220 });
        mountFloatingShinyWin(pip);
        return;
      } catch {
        /* fall back to popup window */
      }
    }
    const pop = window.open('', 'bb2_shiny_counter', 'width=250,height=230');
    if (pop) {
      mountFloatingShinyWin(pop);
    } else {
      ctx.pfToast('Allow pop-ups to open the floating Shiny Counter.', 'warn');
    }
  };

  // Local Save Backups Vault (IndexedDB, up to 20 snapshots)
  async function pfSaveBackupBytes(bytes: Uint8Array, label: string): Promise<boolean> {
    try {
      const parsed = ctx.parseBb2Save(bytes);
      const owner = trainerKey(parsed);
      const inserted = await Effect.runPromise(
        saveSnapshot({
          label,
          owner,
          trainer: parsed.trainer || 'Trainer',
          tid: parsed.tid,
          caught: parsed.caughtIds.length,
          badges: popcount(parsed.unovaBadgeMask) + popcount(parsed.johtoBadgeMask),
          data: bytes,
        }),
      );
      if (inserted && owner === trainerKey(PF)) {
        ctx.addJournal('💾', 'Backup · ' + label);
      }
      void pfRenderBackups();
      return true;
    } catch {
      return false;
    }
  }

  window.pfPinBackup = async (id: number) => {
    if (!(await Effect.runPromise(Effect.isSuccess(togglePin(id))))) {
      ctx.pfToast(t('error.indexedDb'), 'warn');
    }
    void pfRenderBackups();
  };

  window.pfExportVault = async () => {
    try {
      const zip = await Effect.runPromise(vaultArchive);
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([new Uint8Array(zip)], { type: 'application/zip' }));
      a.download = 'boundless-backups.zip';
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    } catch {
      ctx.pfToast(t('error.indexedDb'), 'warn');
    }
  };

  async function pfRenderBackups(): Promise<void> {
    const el = getEl('pf-backups-list');
    if (!el) {
      return;
    }
    try {
      const items = await Effect.runPromise(listSnapshots);
      if (items.length === 0) {
        el.innerHTML =
          '<div class="pf-flush-empty">No backups yet. Importing a save or downloading a wireless 3DS backup archives a copy here automatically.</div>';
        return;
      }
      items.sort(
        (a, b) =>
          Number(b.owner === trainerKey(PF)) - Number(a.owner === trainerKey(PF)) ||
          (a.owner ?? '').localeCompare(b.owner ?? '') ||
          Number(Boolean(b.pinned)) - Number(Boolean(a.pinned)) ||
          b.id - a.id,
      );
      el.innerHTML =
        '<button type="button" class="pf-btn pf-btn-sm" onclick="pfExportVault()">↓ ZIP</button>' +
        items
          .map(
            (it) =>
              `<div class="pf-journal-item"><span><b>${esc(it.trainer)}</b> ${it.tid ?? ''} ${it.caught === undefined ? '' : `· ${it.caught}/1025`} · <span class="font-mono tabular-nums">${it.badges}/16</span> Badges · <span class="pf-muted">${new Date(it.ts).toLocaleString()}</span></span>` +
              `<span class="pf-row">` +
              `<button type="button" class="pf-btn pf-btn-sm" aria-label="Pin" aria-pressed="${Boolean(it.pinned)}" onclick="pfPinBackup(${it.id})">${it.pinned ? '★' : '☆'}</button><button type="button" class="pf-btn pf-btn-sm" onclick="pfLoadBackup(${it.id})" title="Load this snapshot into the viewer">Load</button>` +
              `<button type="button" class="pf-btn pf-btn-sm" onclick="pfDownloadBackup(${it.id})" title="Download .sav file" aria-label="Download .sav file"><span class="ui-ic icon-[lucide--download]" aria-hidden="true"></span></button>` +
              `<button type="button" class="pf-btn pf-btn-sm pf-danger" onclick="pfDeleteBackup(${it.id})" title="Delete snapshot" aria-label="Delete snapshot">×</button>` +
              `</span></div>`,
          )
          .join('');
    } catch {
      el.innerHTML = '<div class="pf-flush-empty">IndexedDB unavailable in this browser context.</div>';
    }
  }

  window.pfBackupCurrentSave = async function pfBackupCurrentSave(): Promise<void> {
    const lastBytes = ctx.getLastRawSaveBytes();
    if (!lastBytes) {
      ctx.pfToast('Import a .sav file or run a wireless 3DS backup first.', 'warn');
      return;
    }
    if (!(await pfSaveBackupBytes(lastBytes, `${PF.trainer || 'trainer'}.sav`))) {
      ctx.pfToast(t('error.indexedDb'), 'warn');
      return;
    }
    ctx.pfToast('Saved local snapshot to Save Backup Vault!');
  };

  window.pfLoadBackup = async function pfLoadBackup(id: number): Promise<void> {
    try {
      const it = await Effect.runPromise(readSnapshot(id));
      if (!it?.data) {
        return;
      }
      const bytes = ArrayBuffer.isView(it.data)
        ? new Uint8Array(it.data.buffer, it.data.byteOffset, it.data.byteLength)
        : new Uint8Array(it.data);
      await ctx.team.pfImportSaveBytes(bytes, it.label || 'vault-backup.sav');
      ctx.pfToast(`Restored ${it.trainer || 'Trainer'} snapshot into viewer!`);
    } catch {
      ctx.pfToast('Could not load backup snapshot.', 'warn');
    }
  };

  window.pfDownloadBackup = async function pfDownloadBackup(id: number): Promise<void> {
    const it = await Effect.runPromise(readSnapshot(id).pipe(Effect.orElseSucceed(() => null)));
    if (!it?.data) {
      ctx.pfToast(t('error.indexedDb'), 'warn');
      return;
    }
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([new Uint8Array(it.data)], { type: 'application/octet-stream' }));
    a.download = it.label || 'bb2-backup.sav';
    a.click();
    setTimeout(() => {
      URL.revokeObjectURL(a.href);
    }, 5000);
  };

  window.pfDeleteBackup = async function pfDeleteBackup(id: number): Promise<void> {
    if (!(await Effect.runPromise(Effect.isSuccess(deleteSnapshot(id))))) {
      ctx.pfToast(t('error.indexedDb'), 'warn');
      return;
    }
    void pfRenderBackups();
    ctx.pfToast('Removed backup snapshot.');
  };

  // Memory Link Activator (direct 1-click unlock without requiring a .sav, plus optional local .sav/.dsv patcher @ 0x7F000)
  let _mlBytes: Uint8Array | null = null;
  let _mlName = 'save.sav';

  function pfSyncMemoryLinkUi(): void {
    const pill = getEl('ml-status-pill');
    const msg = getEl('ml-msg');
    const uBtn = getButtonEl('ml-unlock-btn');
    const dlBtn = getButtonEl('ml-apply-btn');
    if (PF.memoryLink) {
      if (pill) {
        pill.className = 'pf-pill is-ok';
        pill.textContent = 'Unlocked';
      }
      if (uBtn) {
        uBtn.className = 'pf-btn pf-btn-sm pf-emerald';
        uBtn.innerHTML = '<svg class="ui-ic" aria-hidden="true"><use href="#ic-check"/></svg> Memory Link Unlocked';
      }
      if (msg && !msg.textContent?.trim()) {
        msg.textContent =
          'Memory Link is unlocked for your profile (N’s Pokémon, flashback scenes & Cheren/Bianca extras enabled).';
      }
    } else {
      if (pill) {
        pill.className = 'pf-pill';
        pill.textContent = 'Ready';
      }
      if (uBtn) {
        uBtn.className = 'pf-btn pf-btn-sm pf-emerald';
        uBtn.innerHTML = '<svg class="ui-ic" aria-hidden="true"><use href="#ic-link"/></svg> Unlock Memory Link';
      }
    }
    if (dlBtn) {
      dlBtn.hidden = !_mlBytes;
    }
  }

  window.pfUnlockMemoryLinkDirect = function pfUnlockMemoryLinkDirect(): void {
    const msg = getEl('ml-msg');
    const pill = getEl('ml-status-pill');
    const dlBtn = getButtonEl('ml-apply-btn');
    const wasUnlocked = Boolean(PF.memoryLink);
    PF.memoryLink = true;
    ctx.savePfState({ immediate: true });
    const sentWireless = ctx.liveSync.sendWsJson({ type: 'unlock_memory_link' });
    let stagedSave = false;
    const lastBytes = ctx.getLastRawSaveBytes();
    if (!_mlBytes && lastBytes && (lastBytes.length === 0x10_00_00 || lastBytes.length === 0x10_00_00 + 122)) {
      const dv = new DataView(lastBytes.buffer, lastBytes.byteOffset, lastBytes.byteLength);
      const alreadyOnSave =
        lastBytes[0x7_f0_00] !== 0 &&
        lastBytes[0x7_f0_00] !== 0xff &&
        crc16(lastBytes, 0x7_f0_00, 0x1c) === dv.getUint16(0x7_f0_1e, true);
      if (!alreadyOnSave) {
        _mlBytes = new Uint8Array(lastBytes);
        _mlName = `${(PF.trainer || 'boundless_b2').replaceAll(/[^a-z0-9_-]/gi, '') || 'save'}_memorylink.sav`;
        stagedSave = true;
      }
    }
    if (pill) {
      pill.className = 'pf-pill is-ok';
      pill.textContent = 'Unlocked';
    }
    if (msg) {
      if (sentWireless) {
        msg.textContent = 'Memory Link unlocked and sent to your connected 3DS via LiveSync!';
      } else if (stagedSave) {
        msg.textContent =
          'Memory Link unlocked! Your loaded save is also ready  -  click Download Patched Copy if you want a patched .sav.';
      } else {
        msg.textContent =
          'Memory Link unlocked  -  N’s Pokémon, flashback scenes & Cheren/Bianca extras are active. No save upload needed.';
      }
    }
    if (dlBtn) {
      dlBtn.hidden = !_mlBytes;
      dlBtn.disabled = !_mlBytes;
    }
    pfSyncMemoryLinkUi();
    if (!wasUnlocked || sentWireless) {
      ctx.addJournal(
        '<svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-link"/></svg>',
        sentWireless ? 'Unlocked Memory Link wirelessly on 3DS' : 'Unlocked Unova Memory Link',
      );
    }
    if (typeof showGuideToast === 'function') {
      showGuideToast(sentWireless ? 'Memory Link unlocked on 3DS!' : 'Memory Link unlocked!');
    }
  };

  window.pfInspectMemoryLink = async function pfInspectMemoryLink(
    inp: { files?: FileList | Array<File> | null; value: string } | null,
  ): Promise<void> {
    const f = inp?.files?.[0];
    if (!f) {
      return;
    }
    const msg = getEl('ml-msg');
    const pill = getEl('ml-status-pill');
    const btn = getButtonEl('ml-apply-btn');
    const bytes = new Uint8Array(await f.arrayBuffer());
    if (inp) {
      inp.value = '';
    }
    if (bytes.length !== 0x10_00_00 && bytes.length !== 0x10_00_00 + 122) {
      if (pill) {
        pill.className = 'pf-pill is-err';
        pill.textContent = 'Unsupported';
      }
      if (msg) {
        msg.textContent = 'Use a 1 MiB Boundless Black 2 .sav or DeSmuME .dsv file.';
      }
      if (btn) {
        btn.hidden = true;
        btn.disabled = true;
      }
      return;
    }
    // Check Gen 5 Memory Link block at 0x7F000 (size 0x20, CRC at +0x1E)
    const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const hasMl =
      bytes[0x7_f0_00] !== 0 &&
      bytes[0x7_f0_00] !== 0xff &&
      crc16(bytes, 0x7_f0_00, 0x1c) === dv.getUint16(0x7_f0_1e, true);
    if (hasMl) {
      PF.memoryLink = true;
      ctx.savePfState({ immediate: true });
      _mlBytes = null;
      if (pill) {
        pill.className = 'pf-pill is-ok';
        pill.textContent = 'Already Active';
      }
      if (msg) {
        msg.textContent = 'Memory Link is already active on this save file  -  no modification needed!';
      }
      if (btn) {
        btn.hidden = true;
        btn.disabled = true;
      }
      pfSyncMemoryLinkUi();
      return;
    }
    _mlBytes = bytes;
    _mlName = f.name.replace(/(\.[^.]+)$/, '_memorylink$1');
    if (pill) {
      pill.className = 'pf-pill is-warn';
      pill.textContent = 'Ready to Patch';
    }
    if (msg) {
      msg.textContent =
        'Save loaded. Click Download Patched Copy to export a Memory Link-enabled copy (original stays untouched).';
    }
    if (btn) {
      btn.hidden = false;
      btn.disabled = false;
    }
  };

  window.pfDownloadMemoryLinkCopy = function pfDownloadMemoryLinkCopy(): void {
    if (!_mlBytes) {
      return;
    }
    const out = new Uint8Array(_mlBytes);
    const dv = new DataView(out.buffer);
    // Activate standard B2W2 Memory Link unlocked flags block at 0x7F000 + update CRC-16
    out.fill(0, 0x7_f0_00, 0x7_f0_20);
    out[0x7_f0_00] = 0x01;
    out[0x7_f0_01] = 0xff;
    out[0x7_f0_02] = 0xff;
    dv.setUint16(0x7_f0_1e, crc16(out, 0x7_f0_00, 0x1c), true);
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([out], { type: 'application/octet-stream' }));
    a.download = _mlName;
    a.click();
    setTimeout(() => {
      URL.revokeObjectURL(a.href);
    }, 5000);
    PF.memoryLink = true;
    ctx.savePfState({ immediate: true });
    pfSyncMemoryLinkUi();
    ctx.addJournal(
      '<svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-link"/></svg>',
      `Generated Memory Link patched save copy: ${_mlName}`,
    );
  };

  function mountShinyControls(): void {
    const shHost = getEl('sh-target-combo');
    if (shHost) {
      _shTargetCombo = ctx.pfMountCombo(shHost, {
        mode: 'species',
        value: String(SH.targetPidx),
        placeholder: 'Search Shiny target Pokémon…',
        onSelect: (pidx) => {
          if (pidx) {
            window.shSelectTarget?.(Number(pidx));
          }
        },
      });
    }
    const mSel = getSelectEl('sh-method-sel');
    if (mSel) {
      mSel.value = String(SH.method || 0);
    }
    profileChecks['sh-charm-cb'] = Boolean(SH.charm);
  }

  return {
    getSh: () => SH,
    saveSh,
    shRender,
    setShinyTargetCombo: (pidx: number) => {
      _shTargetCombo?.setValue(String(pidx));
    },
    mountShinyControls,
    onVisibilityHidden: () => {
      if (_shTimerId) {
        syncShElapsed();
        saveSh();
      }
    },
    onVisibilityVisible: () => {
      if (_shTimerId && ctx.pfIsProfileVisible() && ctx.pfGetActiveToolPage() === 'shiny') {
        shRender();
      }
    },
    shOnLiveWildEncounter,
    shOnLiveShinyCaught,
    pfSaveBackupBytes,
    pfRenderBackups,
    pfSyncMemoryLinkUi,
  };
}
