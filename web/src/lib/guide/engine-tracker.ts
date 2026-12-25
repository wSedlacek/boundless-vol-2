import { STORAGE_KEYS, readStored, removeStored } from '../storage';
import { syncActionPillLabel } from '../components/guide/action-pill';
import { downloadBlob } from '../download';
import { modalTabs, trackerAction } from '../components/guide/modal-controls';
import { badgeCaseHtml, badgeProgress, setBadgeEarned } from '../components/guide/badges';
import { VOL3_CAMPAIGN_KEYS, addCampaignTotals } from './campaign-progress';
import { VOL3_BOSS_KEY_ALIASES } from '../vol3-sync';
import { t } from '../i18n';
import { isHtmlElement, isHtmlInputElement } from '../dom-guards';
import johtoPickups from '../profile/johto-pickups.json';
import { TRK_TOTALS_INIT, esc } from '../assets';
import { DEX_IDX, MAPS_META, dexIdxReady, ensureCoreLoaded, ensureDexLoaded } from '../data';
import { TRK, saveTrk, isTrk, appState, setGuideEdition, showGuideToast } from '../state.svelte';
import { saveTrkPct, getSavedTrkPct } from '../boot-sync';
import {
  computeGroupState,
  computeTrackerStats,
  parseTrackerImportJson,
  trackerBackup,
  pulseJustChecked,
  registerTrackerLookup,
} from './tracker';
import { refreshRouteHeaderProgress, syncChapterTransitRailsV2, syncChecklistProgressV2 } from './editorial';
import { writeGuidePrefSync } from './services';
import type { TrackerCategoryKey, TrackerTotals } from './index';
import { isStarter } from './engine-context';
import type { GuideDomRoot, GuideEngineContext, TrackerController } from './engine-context';
import type { TrackerCard } from '../components/guide/progress';
import { trackerCard, progressList } from '../components/guide/progress';
import { _trkUiIc } from './engine-renderers';
import { isPinTrackerDone, resolveMapPinTracker } from './pin-tracker';

registerTrackerLookup({
  isTracked: isTrk,
  isEmpty: () => Object.keys(TRK).length === 0,
});

function pulseTrackerControl(cb: HTMLInputElement): void {
  pulseJustChecked(cb, 300);
  pulseJustChecked(cb.closest<HTMLElement>('label.trk-action-pill'), 300);
  pulseJustChecked(cb.closest<HTMLElement>('.dex-card'), 300);
}

function applyTrkToEl(cb: HTMLInputElement, on: boolean): void {
  cb.checked = on;
  cb.indeterminate = false;
  const lbl = cb.closest('label.trk-pill-lbl');
  if (lbl) {
    lbl.classList.toggle('trk-done', on);
    syncActionPillLabel(lbl, on);
  }
  const wrap = cb.closest(
    '.ak-row, .enc-chip, .mart-item, .gr-it, .dex-card, .grotto-card, .tr-card, .leg-dex-card, .trc-card, .ki-card, .gift-page, .boss-spread, .rt-card, .mb-card, .sd-card, .ev-beat-card, .sec-card, .mode-block, .trm-hero, .chk-list li, .data-tbl tbody tr',
  );
  if (wrap) {
    wrap.classList.toggle('trk-done', on);
  }
  const mp = cb.dataset['mp'];
  if (mp) {
    const [z, pi] = mp.split(':');
    const card = document.getElementById(`zone-${z}`);
    if (card) {
      card.querySelectorAll(`.atlas-pin[data-pi="${pi}"]`).forEach((p) => p.classList.toggle('collected', on));
    }
    const mb = document.querySelector('#atlas-modal-body');
    if (isHtmlElement(mb) && mb.dataset['zid'] === z) {
      mb.querySelectorAll(`.atlas-pin[data-pi="${pi}"]`).forEach((p) => p.classList.toggle('collected', on));
    }
  }
}

export function syncBadgeBars(): void {
  document.querySelectorAll('.badge-obtain-bar[data-badge-boss]').forEach((bar) => {
    if (!isHtmlElement(bar)) {
      return;
    }
    const key = 'boss:' + (bar.dataset['badgeBoss'] || '');
    const alias = VOL3_BOSS_KEY_ALIASES.get(key);
    const on = Boolean(TRK[key] || (alias && TRK[alias]));
    setBadgeEarned(bar, on);
  });
}

export function _gmSwitchTrkTab(btn: Element, pane: string): void {
  const bar = btn.closest('.gm-seg-bar');
  if (bar) {
    bar.querySelectorAll('.gm-seg-btn').forEach((b) => {
      const on = b === btn;
      b.classList.toggle('active', on);
      b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
  }
  const gmBody = document.querySelector('#gm-body');
  if (gmBody) {
    gmBody.querySelectorAll('.trk-tab-pane').forEach((p) => {
      if (isHtmlElement(p)) {
        p.classList.toggle('active', p.dataset['trkPane'] === pane);
      }
    });
    gmBody.scrollTop = 0;
  }
}

export function askResetAllTrk(): void {
  const bar = document.querySelector('#trk-actions-bar');
  if (bar) {
    bar.classList.add('is-confirming');
  }
}

export function cancelResetAllTrk(): void {
  const bar = document.querySelector('#trk-actions-bar');
  if (bar) {
    bar.classList.remove('is-confirming');
  }
}

function syncAtlasPinsInRoot(root: GuideDomRoot | null | undefined): void {
  if (!root || typeof root.querySelectorAll !== 'function') {
    return;
  }
  root.querySelectorAll<HTMLElement>('.atlas-viewport').forEach((vp) => {
    const modalBody = vp.closest<HTMLElement>('#atlas-modal-body');
    const zid =
      modalBody?.dataset['zid'] ||
      vp.closest<HTMLElement>('[data-zid]')?.dataset['zid'] ||
      vp.querySelector<HTMLElement>('img[data-map]')?.dataset['map'] ||
      '';
    const meta = zid ? MAPS_META[zid] : undefined;
    if (!meta) {
      return;
    }
    const host = modalBody ? document.querySelector('#atlas-modal') : vp.closest('.route-spread');
    const activeVk = host?.querySelector<HTMLElement>('.atlas-var-btn.active')?.dataset['vk'];
    const pins = (activeVk && meta.vp?.[activeVk]) || meta.p || [];
    vp.querySelectorAll<HTMLElement>(':scope > .atlas-pin[data-pi]:not([data-pin-track])').forEach((pinEl) => {
      const pi = Number(pinEl.dataset['pi']);
      const binding = resolveMapPinTracker(zid, pi, pins[pi]);
      if (binding) {
        pinEl.classList.toggle('collected', isPinTrackerDone(binding, TRK));
      }
    });
  });
}

export function syncTrkKey(key: string): void {
  const on = isTrk(key);
  const touchedSpreads = new Set<HTMLElement>();
  const touchedChecklists = new Set<HTMLElement>();
  const touchedChapters = new Set<HTMLElement>();
  document.querySelectorAll(`.trk-cb[data-trk="${CSS.escape(key)}"]`).forEach((cb) => {
    if (isHtmlInputElement(cb)) {
      applyTrkToEl(cb, on);
      const spread = cb.closest<HTMLElement>('.route-spread');
      if (spread) {
        touchedSpreads.add(spread);
      }
      const box = cb.closest<HTMLElement>('.ch-obj-box, .sidebar-box.obj-box, .ch-pickups, .sidebar-box.item-box');
      if (box) {
        touchedChecklists.add(box);
      }
      const ch = cb.closest<HTMLElement>('section.chapter');
      if (ch) {
        touchedChapters.add(ch);
      }
    }
  });
  touchedSpreads.forEach((spread) => {
    refreshRouteHeaderProgress(spread);
  });
  touchedChecklists.forEach((box) => {
    syncChecklistProgressV2(box);
  });
  touchedChapters.forEach((ch) => {
    syncChapterTransitRailsV2(ch);
  });
  syncAtlasPinsInRoot(document);
}

function _trackerBtnHtml(pct: number | string): string {
  return `<span class="ui-ic icon-[lucide--check]" aria-hidden="true"></span><span class="trk-pct-lbl">${pct}%</span>`;
}

function _trkHideBtnHtml(on: boolean): string {
  return on ? 'Hiding Completed' : 'Hide Completed';
}

export function syncTrkGroups(root?: GuideDomRoot): void {
  const scope = root || document;
  let dirty = false;
  scope.querySelectorAll('.trk-cb[data-trk-group]').forEach((gcb) => {
    if (!isHtmlInputElement(gcb)) {
      return;
    }
    const gKey = gcb.dataset['trk'];
    const members = (gcb.dataset['trkGroup'] || '')
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    if (!gKey || members.length === 0) {
      return;
    }
    const groupState = computeGroupState(members, TRK);
    const allDone = groupState.checked;
    if (allDone && !TRK[gKey]) {
      TRK[gKey] = 1;
      dirty = true;
    } else if (!allDone && TRK[gKey]) {
      delete TRK[gKey];
      dirty = true;
    }
    applyTrkToEl(gcb, allDone);
    gcb.indeterminate = groupState.indeterminate;
    const lbl = gcb.closest('label.trk-pill-lbl');
    if (isHtmlElement(lbl)) {
      if (groupState.indeterminate && lbl.classList.contains('trk-action-pill')) {
        syncActionPillLabel(
          lbl,
          false,
          `${groupState.done}/${groupState.total} ${lbl.dataset['trkVerbDone'] || 'Done'}`,
        );
      }
      lbl.title = allDone
        ? `All ${groupState.total} trainers defeated`
        : `${groupState.done}/${groupState.total} defeated  -  click to toggle all`;
    }
  });
  if (dirty) {
    saveTrk();
    syncAtlasPinsInRoot(scope);
  }
}

export function _syncTrkRoot(root: GuideDomRoot | null | undefined): void {
  if (!root || typeof applyTrkToEl !== 'function' || typeof isTrk !== 'function') {
    return;
  }
  root.querySelectorAll('.trk-cb[data-trk]').forEach((cb) => {
    if (isHtmlInputElement(cb) && cb.dataset['trk']) {
      const k = cb.dataset['trk'];
      const alias = VOL3_BOSS_KEY_ALIASES.get(k);
      applyTrkToEl(cb, isTrk(k) || Boolean(alias && isTrk(alias)));
    }
  });
  if (typeof syncTrkGroups === 'function') {
    syncTrkGroups(root);
  }
  syncAtlasPinsInRoot(root);
  refreshRouteHeaderProgress(root);
  syncChecklistProgressV2(root);
  syncChapterTransitRailsV2(root);
}

export function resetAllTrk(): void {
  askResetAllTrk();
}

function exportTrkJson(): void {
  const rawStarter = document.documentElement.dataset['starter'];
  const starter = isStarter(rawStarter) && rawStarter !== 'none' ? rawStarter : '';
  const { filename, txt } = trackerBackup(appState.edition, TRK, appState.giftChoices, starter);
  const blob = new Blob([txt], { type: 'application/json' });
  downloadBlob(blob, filename);
  showGuideToast(`Progress backup exported (${filename}).`, 'ok');
}

export function createTrackerController(ctx: GuideEngineContext): TrackerController {
  const TRK_STORE_KEY = STORAGE_KEYS.tracker;
  const TRK_HIDE_KEY = STORAGE_KEYS.trackerHideDone;

  // Cache total counts for each tracker category once on page init (precomputed across ALL lazy sections!)
  const TRK_TOTALS: TrackerTotals = {
    mp: 0,
    ki: 0,
    tm: 0,
    gr: 0,
    gift: 0,
    trade: 0,
    leg: 0,
    boss: 0,
    obj: 0,
    tr: 0,
    dexSpecies: 0,
    dexForms: 0,
  };
  const trackedSpecies = new Map<number, number>();
  function computeTrkTotals(): void {
    Object.assign(TRK_TOTALS, TRK_TOTALS_INIT);
    TRK_TOTALS.mp += Object.keys(johtoPickups).length;
    addCampaignTotals(TRK_TOTALS, appState.edition);
    for (const entry of DEX_IDX) {
      if (!entry.m && !entry.nt) {
        trackedSpecies.set(entry.i, entry.d);
      }
    }
    TRK_TOTALS.dexSpecies = new Set(trackedSpecies.values()).size;
    TRK_TOTALS.dexForms = trackedSpecies.size;
  }

  function getTrkStats(): {
    done: Record<TrackerCategoryKey, number>;
    caughtSpecies: number;
    caughtForms: number;
    guideDone: number;
    guideTotal: number;
  } {
    return computeTrackerStats(TRK, TRK_TOTALS, trackedSpecies, {
      keys: VOL3_CAMPAIGN_KEYS,
      active: appState.edition === 'vol3',
    });
  }

  let _lastTrackerRatio: number | null = null;

  function toggleBossBadge(slug: string): void {
    const key = `boss:${slug}`;
    const alias = VOL3_BOSS_KEY_ALIASES.get(key);
    const earned = !TRK[key];
    if (earned) {
      TRK[key] = 1;
      if (alias) {
        TRK[alias] = 1;
      }
      globalThis.dispatchEvent(new Event('guide:milestone'));
    } else {
      delete TRK[key];
      if (alias) {
        delete TRK[alias];
      }
    }
    saveTrk();
    syncTrkKey(key);
    if (alias) {
      syncTrkKey(alias);
    }
    if (earned) {
      document.querySelectorAll(`.trk-cb[data-trk="${CSS.escape(key)}"]`).forEach((cb) => {
        if (isHtmlInputElement(cb)) {
          pulseTrackerControl(cb);
        }
      });
    }
    updateTrackerBtn(earned ? { userCheck: true } : undefined);
  }

  function updateTrackerBtn(opts?: { userCheck?: boolean }): void {
    const btn = document.querySelector('#tracker-btn');
    if (!isHtmlElement(btn)) {
      return;
    }
    document.querySelectorAll('.j-step[data-boss]').forEach((el) => {
      if (isHtmlElement(el)) {
        const key = 'boss:' + (el.dataset['boss'] || '');
        const alias = VOL3_BOSS_KEY_ALIASES.get(key);
        el.classList.toggle('cleared', Boolean(TRK[key] || (alias && TRK[alias])));
      }
    });
    syncBadgeBars();
    if (!dexIdxReady) {
      const saved = getSavedTrkPct();
      if (saved !== '0') {
        const pctLbl = btn.querySelector('.trk-pct-lbl');
        if (pctLbl) {
          pctLbl.textContent = `${saved}%`;
        } else {
          btn.innerHTML = _trackerBtnHtml(saved);
        }
        btn.style.setProperty('--trk-pct', `${saved}%`);
        appState.trackerPct = saved;
        if (opts?.userCheck) {
          pulseJustChecked(btn, 260);
        }
        document.dispatchEvent(new Event('guide:tracker-updated'));
        return;
      }
    }
    const st = getTrkStats();
    const ratio = st.guideTotal > 0 ? st.guideDone / st.guideTotal : 0;
    const prevRatio = _lastTrackerRatio;
    _lastTrackerRatio = ratio;
    const pct = st.guideTotal > 0 ? Math.round(ratio * 1000) / 10 : 0;
    saveTrkPct(pct);
    appState.trackerPct = String(pct);
    const pctLbl = btn.querySelector('.trk-pct-lbl');
    if (pctLbl) {
      pctLbl.textContent = `${pct}%`;
    } else {
      btn.innerHTML = _trackerBtnHtml(pct);
    }
    btn.style.setProperty('--trk-pct', `${pct}%`);
    btn.setAttribute('aria-label', `Completion tracker, ${pct}% complete`);
    btn.title = `Completion Tracker: ${st.guideDone.toLocaleString()} / ${st.guideTotal.toLocaleString()} (${pct}%)  -  Click for Dashboard`;
    if (opts?.userCheck && prevRatio !== null && ratio > prevRatio) {
      pulseJustChecked(btn, 260);
    }
    document.dispatchEvent(new Event('guide:tracker-updated'));
  }

  function setTrkHideDone(on: boolean, notify?: boolean): void {
    document.documentElement.classList.toggle('trk-hide-done', on);
    writeGuidePrefSync(TRK_HIDE_KEY, on ? '1' : '0');
    document.querySelectorAll('.trk-hide-btn').forEach((btn) => {
      btn.classList.toggle('active', on);
      btn.setAttribute('aria-pressed', on ? 'true' : 'false');
      btn.innerHTML = _trkHideBtnHtml(on);
    });
    document.querySelectorAll<HTMLElement>('[data-ed-hide-done]').forEach((btn) => {
      btn.classList.toggle('active', on);
      btn.setAttribute('aria-pressed', on ? 'true' : 'false');
      btn.textContent = on ? 'Show Done' : 'Hide Done';
    });
    if (notify) {
      showGuideToast(on ? 'Completed checklist items hidden.' : 'Showing all checklist items.', 'info');
    }
  }

  function openTrackerModal(preserveScroll?: boolean): void {
    if (!dexIdxReady) {
      ctx.modalShell.prepareModal(
        () => {
          openTrackerModal(preserveScroll);
        },
        { indexOnly: true },
      );
      return;
    }
    if ((!TRK_TOTALS.dexSpecies || !TRK_TOTALS.dexForms) && DEX_IDX.length > 0) {
      computeTrkTotals();
    }
    const st = getTrkStats();
    const pct = st.guideTotal > 0 ? Math.round((st.guideDone / st.guideTotal) * 1000) / 10 : 0;
    const hideOn = document.documentElement.classList.contains('trk-hide-done');
    const pb =
      window.BB2Profile && typeof window.BB2Profile.getProgressBreakdown === 'function'
        ? window.BB2Profile.getProgressBreakdown()
        : null;
    const dexSub =
      pb && pb.seenCount > 0
        ? `${pb.seenCount.toLocaleString()} species seen · ${st.caughtForms.toLocaleString()}/${TRK_TOTALS.dexForms.toLocaleString()} Forms · Auto-synced`
        : `${st.caughtForms.toLocaleString()}/${TRK_TOTALS.dexForms.toLocaleString()} Forms tracked · Auto-synced w/ Wild &amp; Legendaries`;
    const trilogy = appState.edition === 'vol3';
    const start = trilogy ? 'v3-ch-1' : 'ch-1';
    const goToStart = `closeGuideModal({ animate: false });scrollToMapTarget('${start}')`;
    const cats: TrackerCard[] = [
      [
        'pokeball',
        'National Pokédex Caught',
        st.caughtSpecies,
        TRK_TOTALS.dexSpecies,
        dexSub,
        "closeGuideModal();setGuideView('dex')",
        '',
      ],
      [
        'map',
        'Overworld Map Pickups &amp; Hidden',
        st.done.mp,
        TRK_TOTALS.mp,
        'Map items, Dowsing spots, HM pickups, Static &amp; Grottos',
        goToStart,
        '',
      ],
      [
        'bag',
        'Key Treasures &amp; Mega Stones',
        st.done.ki,
        TRK_TOTALS.ki,
        'Highlighted chapter checklist pickups &amp; Mega Stones',
        goToStart,
        '',
      ],
      [
        'tm',
        'TMs Collected (TM01–TM199)',
        st.done.tm,
        TRK_TOTALS.tm,
        'All 199 reusable Technical Machines across Unova &amp; Johto',
        "closeGuideModal({ animate: false });scrollToMapTarget('app-tms')",
        '',
      ],
      [
        'grotto',
        'Hidden Grottos Discovered',
        st.done.gr,
        TRK_TOTALS.gr,
        'All 20 Unova Hidden Grottos (Hidden Abilities)',
        "closeGuideModal({ animate: false });scrollToMapTarget('app-grottos')",
        '',
      ],
      [
        'gift',
        'Spotlight Gift Pokémon',
        st.done.gift,
        TRK_TOTALS.gift,
        'Major story &amp; postgame Gift Pokémon spotlights',
        goToStart,
        '',
      ],
      [
        'trade',
        'In-Game Trades Completed',
        st.done.trade,
        TRK_TOTALS.trade,
        trilogy ? 'Act 1, Unova, Johto &amp; Xtransceiver trades' : '11 Overworld Milestone + 24 Xtransceiver Trades',
        "closeGuideModal({ animate: false });scrollToMapTarget('app-trades')",
        '',
      ],
      [
        'legend',
        'Static Legendaries &amp; Gifts',
        st.done.leg,
        TRK_TOTALS.leg,
        'Unova, Ultra Space, Johto, Mt. Silver &amp; Gift Eggs',
        "closeGuideModal({ animate: false });scrollToMapTarget('app-legends')",
        '',
      ],
      [
        'trophy',
        'Milestone Bosses Defeated',
        st.done.boss,
        TRK_TOTALS.boss,
        trilogy
          ? '24 Gym Leaders, rivals, Elite Four, Champions &amp; Red'
          : '16 Gym Leaders, 8 Elite Four, Champions &amp; Red',
        goToStart,
        '',
      ],
      [
        'compass',
        'Chapter Walkthrough Objectives',
        st.done.obj,
        TRK_TOTALS.obj,
        trilogy ? 'Story objectives across all three acts' : 'Story progression milestones across Chapters 1–9',
        goToStart,
        '',
      ],
    ];
    cats.push([
      'swords',
      'Trainers Defeated',
      pb?.trainersDone ?? st.done.tr + st.done.boss,
      pb?.trainersTotal ?? TRK_TOTALS.tr + TRK_TOTALS.boss,
      'All route, gym, story &amp; boss trainers (manual + 3DS LiveSync / .sav)',
      "closeGuideModal();setGuideView('profile','trainers')",
      'is-blue',
    ]);
    if (pb) {
      cats.push(
        [
          'sparkle',
          'Shiny Pokémon',
          pb.shinyCount,
          pb.shinyTotal,
          'Dex shiny-seen + Party &amp; 40 PC Boxes · Click for Shiny Hunt',
          "closeGuideModal();setGuideView('profile','shiny')",
          'is-gold',
        ],
        [
          'dna',
          'Alternate Forms',
          pb.altFormsCount,
          pb.altFormsTotal,
          'Regional variants, Mega/G-Max Stones &amp; tracked forms',
          "closeGuideModal();setGuideView('dex')",
          'is-purple',
        ],
        [
          'globe',
          'Wild Zones Completed',
          pb.zonesDone,
          pb.zonesTotal,
          'All local wild species caught · Click for Best Missing Zones',
          "closeGuideModal();setGuideView('profile','zones')",
          'is-purple',
        ],
      );
    }
    const cardsHtml = cats.map(trackerCard).join('');
    const badgeCase = badgeCaseHtml(badgeProgress(appState.edition, TRK, pb));
    const breakdownHtml = pb
      ? `<div class="trk-dex-break">` +
        `<div class="trk-bk-card">` +
        `<div class="trk-bk-hdr"><b>🌍 Pokédex by Gen</b>` +
        `<button type="button" class="gm-walk-btn is-sm is-sec" onclick="closeGuideModal();setGuideView('dex')"><svg class="ui-ic" aria-hidden="true"><use href="#ic-pokeball"/></svg><span>Pokédex</span></button></div>` +
        progressList(pb.gens) +
        `</div>` +
        `<div class="trk-bk-card">` +
        `<div class="trk-bk-hdr"><b>✨ Special Forms</b>` +
        `<span class="trk-bk-pill">${pb.altFormsCount} / ${pb.altFormsTotal} Forms</span></div>` +
        progressList(pb.special) +
        `<div class="trk-bk-subhdr">Alternate Forms (Regional · Mega &amp; G-Max Stones · Other)</div>` +
        progressList(pb.altCats, 'is-purple') +
        `<div class="trk-bk-foot"><span>🎒 Unique Items Owned: <b>${pb.uniqueItemsOwned.toLocaleString()}</b></span><span>👁 Species Seen: <b>${pb.seenCount.toLocaleString()}</b></span></div>` +
        `</div>` +
        `</div>`
      : '';
    let syncEyebrow = 'Saved Automatically in Browser localStorage';
    if (pb?.source === 'livesync') {
      syncEyebrow = `📡 Synced via 3DS LiveSync${pb.trainer ? ` · ${esc(pb.trainer)}` : ''}`;
    } else if (pb?.source === 'save') {
      syncEyebrow = `💾 Synced from Save File${pb.trainer ? ' · ' + esc(pb.trainer) : ''}`;
    }
    const syncBtnTxt = pb?.source === 'save' || pb?.source === 'livesync' ? 'Manage Sync' : '3DS LiveSync / .sav';
    const topBannerHtml =
      `<div class="trk-dash-top">` +
      `<div class="trk-dash-hdr"><div><div class="trk-dash-meta"><span class="trk-dash-eyebrow">${syncEyebrow}</span>` +
      `<button type="button" class="trk-sync-pill" onclick="closeGuideModal();setGuideView('profile','sync')"><span class="icon-[lucide--radio] size-3 shrink-0 opacity-75" aria-hidden="true"></span><span>${syncBtnTxt}</span><span class="icon-[lucide--chevron-right] size-3 shrink-0 opacity-75" aria-hidden="true"></span></button></div>` +
      `<div class="trk-dash-title">Overall 100% Completion Progress</div></div>` +
      `<div class="trk-dash-pct">${pct}% <span class="trk-dash-pct-sub">(${st.guideDone.toLocaleString()} / ${st.guideTotal.toLocaleString()})</span></div></div>` +
      `<div class="trk-bar"><div class="trk-bar-fill" style="width:${pct}%"></div></div></div>`;
    const navHtml = breakdownHtml
      ? modalTabs(
          'Progress Views',
          'overview',
          [
            ['overview', 'Overview'],
            ['dex', 'Dex Breakdown'],
          ],
          '_gmSwitchTrkTab',
        )
      : '';
    const body =
      `${topBannerHtml}<div class="trk-tab-pane active" data-trk-pane="overview">${
        badgeCase
      }<div class="trk-cat-grid">${cardsHtml}</div>` +
      `</div>${breakdownHtml ? `<div class="trk-tab-pane" data-trk-pane="dex">${breakdownHtml}</div>` : ''}`;
    const footHtml =
      `<div class="trk-actions" id="trk-actions-bar">` +
      `<button type="button" class="trk-act-btn trk-hide-btn${hideOn ? ' active' : ''}" aria-pressed="${hideOn ? 'true' : 'false'}" onclick="setTrkHideDone(!document.documentElement.classList.contains('trk-hide-done'), true)">${_trkHideBtnHtml(hideOn)}</button>` +
      `<div class="trk-actions-grp trk-actions-main">` +
      trackerAction('Export JSON', 'exportTrkJson') +
      trackerAction('Import JSON', 'importTrkJson') +
      trackerAction('Reset', 'askResetAllTrk') +
      `</div>` +
      `<div class="trk-actions-grp trk-actions-confirm" id="trk-reset-confirm" role="alertdialog" aria-label="Confirm reset all progress">` +
      `<span class="trk-confirm-txt">${_trkUiIc('warn', 'ui-ic-amber')} Reset all progress?</span>` +
      trackerAction('Yes, Reset Everything', 'confirmResetAllTrk') +
      trackerAction('Cancel', 'cancelResetAllTrk') +
      `</div></div>`;
    if (!preserveScroll) {
      ctx.modalState.gmHistory.length = 0;
    }
    const prevScroll = preserveScroll ? document.querySelector('#gm-body')?.scrollTop || 0 : null;
    ctx.modalShell.showGuideModal(
      'CATCH TRACKER',
      'Progress Dashboard',
      body,
      null,
      'tracker',
      prevScroll,
      navHtml,
      footHtml,
    );
    const gmNav = document.querySelector('#guide-modal #gm-nav');
    if (isHtmlElement(gmNav)) {
      gmNav.innerHTML = navHtml;
      gmNav.classList.toggle('has-nav', Boolean(navHtml));
    }
    const gmShell = document.querySelector<HTMLElement>('#guide-modal .gm-shell');
    if (gmShell && document.activeElement && document.activeElement !== gmShell) {
      gmShell.focus({ preventScroll: true });
    }
  }

  function importTrkJson(): void {
    const inp = document.createElement('input');
    inp.type = 'file';
    inp.accept = '.json,application/json';
    inp.onchange = () => {
      const f = inp.files && inp.files[0];
      if (!f) {
        return;
      }
      const fr = new FileReader();
      fr.onload = async () => {
        try {
          const imported = parseTrackerImportJson(typeof fr.result === 'string' ? fr.result : '{}', t('error.format'));
          for (const k of Object.keys(TRK)) {
            delete TRK[k];
          }
          Object.assign(TRK, imported.items);
          for (const k of Object.keys(appState.giftChoices)) {
            delete appState.giftChoices[k];
          }
          Object.assign(appState.giftChoices, imported.giftChoices);
          ctx.preferences.saveGiftChoices();
          if (imported.edition) {
            await setGuideEdition(imported.edition);
          }
          saveTrk();
          if (imported.starter !== null) {
            ctx.preferences.setStarter(imported.starter || 'none', null, true);
          }
          hydrateAllTrk();
          ctx.preferences.hydrateGiftChoices();
          if (typeof ctx.win.pfRenderAll === 'function') {
            ctx.win.pfRenderAll();
          }
          openTrackerModal();
          showGuideToast('Backup imported successfully.', 'ok');
        } catch (error) {
          const msg = error && typeof error === 'object' && 'message' in error ? String(error.message) : String(error);
          showGuideToast(`Could not import progress JSON: ${msg}`, 'err');
        }
      };
      fr.readAsText(f);
    };
    inp.click();
  }

  function confirmResetAllTrk(): void {
    for (const k of Object.keys(TRK)) {
      delete TRK[k];
    }
    ctx.preferences.resetGiftChoices();
    saveTrk();
    removeStored(TRK_STORE_KEY);
    if (window.BB2Profile && typeof window.BB2Profile.clearSyncedData === 'function') {
      window.BB2Profile.clearSyncedData({ silent: true, onlyIfSynced: true });
    }
    hydrateAllTrk();
    document.querySelectorAll('.atlas-pin.collected').forEach((p) => {
      p.classList.remove('collected');
    });
    if (typeof ctx.win.pfRenderAll === 'function') {
      ctx.win.pfRenderAll();
    }
    openTrackerModal();
    showGuideToast('All progress, caught Pokémon, and starter choices have been reset.', 'ok');
  }

  function hydrateAllTrk(): void {
    document.querySelectorAll('.trk-cb[data-trk]').forEach((cb) => {
      if (isHtmlInputElement(cb) && cb.dataset['trk']) {
        const k = cb.dataset['trk'];
        const alias = VOL3_BOSS_KEY_ALIASES.get(k);
        applyTrkToEl(cb, isTrk(k) || Boolean(alias && isTrk(alias)));
      }
    });
    syncTrkGroups(document);
    syncAtlasPinsInRoot(document);
    updateTrackerBtn();
    refreshRouteHeaderProgress(document);
    syncChecklistProgressV2(document);
    syncChapterTransitRailsV2(document);
  }

  function boot(): void {
    window.addEventListener('bb2:edition-change', () => {
      computeTrkTotals();
      updateTrackerBtn();
    });
    ctx.win.syncTrkGroups = syncTrkGroups;

    document.addEventListener('change', (e) => {
      const cb = e.target;
      if (!isHtmlInputElement(cb) || !cb.classList.contains('trk-cb') || !cb.dataset['trk']) {
        return;
      }
      const key = String(cb.dataset['trk']);
      const on = cb.checked;
      if (on && key.startsWith('boss:') && !TRK[key]) {
        globalThis.dispatchEvent(new Event('guide:milestone'));
      }
      if (on) {
        TRK[key] = 1;
      } else {
        delete TRK[key];
      }
      const aliasKey = VOL3_BOSS_KEY_ALIASES.get(key);
      if (aliasKey) {
        if (on) {
          TRK[aliasKey] = 1;
        } else {
          delete TRK[aliasKey];
        }
        syncTrkKey(aliasKey);
      }
      let touchedMon = key.startsWith('mon:');
      if (cb.dataset['trkGroup']) {
        cb.dataset['trkGroup']
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean)
          .forEach((mk) => {
            if (on) {
              TRK[mk] = 1;
            } else {
              delete TRK[mk];
            }
            syncTrkKey(mk);
          });
      }
      if (on && cb.dataset['trkAlso']) {
        cb.dataset['trkAlso']
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean)
          .forEach((ak) => {
            TRK[ak] = 1;
            syncTrkKey(ak);
            if (ak.startsWith('mon:')) {
              touchedMon = true;
            }
          });
      }
      syncTrkKey(key);
      syncTrkGroups(document);
      if (on) {
        pulseTrackerControl(cb);
      }
      saveTrk();
      updateTrackerBtn(on ? { userCheck: true } : undefined);
      refreshRouteHeaderProgress(document);
      syncChecklistProgressV2(document);
      if (touchedMon) {
        ensureCoreLoaded().catch(() => {});
        ensureDexLoaded()
          .then(() => {
            appState.dexReady = true;
          })
          .catch(() => {});
      }
    });

    // Initialize Tracker & Volume 2 Pokédex
    computeTrkTotals();
    if (readStored(TRK_HIDE_KEY) === '1') {
      document.documentElement.classList.add('trk-hide-done');
    }
    hydrateAllTrk();
  }

  return {
    syncTrkRoot: _syncTrkRoot,
    syncBadgeBars,
    computeTrkTotals,
    toggleBossBadge,
    updateTrackerBtn,
    setTrkHideDone,
    openTrackerModal,
    exportTrkJson,
    importTrkJson,
    confirmResetAllTrk,
    resetAllTrk,
    hydrateAllTrk,
    boot,
  };
}
