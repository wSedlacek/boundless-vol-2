import { battleMon } from './guide/battle-records';
import { Effect } from 'effect';
import { parallel, prefetch } from './tasks';
import { openWhereMapTarget, parseWhereMapAttr, upgradeWhereMapLinks } from './where-map';
import { isElement, isHtmlElement, isNode, isSvgElement } from './dom-guards';
import {
  TYPES,
  TCOL,
  TYPE_EFF,
  MON_IMG,
  TR_SPR_IMG,
  ITEM_ICONS,
  getMapImg,
  getShinyImg,
  trkKeyForTid,
  esc,
  tpill,
  catImg,
} from './assets';
import {
  MAPS_META,
  MOVES,
  ITEMS_DB,
  ABILITIES_DB,
  DEX,
  DEX_BY_I,
  DEX_BY_NAME,
  DEX_BY_DEXNUM,
  PF_DATA,
  dexReady,
  trMonsReady,
  ensureDexLoaded,
  ensureTrMonsLoaded,
  getIdMapSync,
  getTrainers,
  getTrainerMons,
  getBossByPidx,
  prefetchSectionChunk,
  onDexIdxReady,
  onDexReady,
} from './data';
import { TRK, saveTrk, isTrk, appState, showGuideToast, hideGuideToast } from './state.svelte';
import { loadTutors, getTutorsSync, loadWildHeld, getWildHeldSync } from './extras-data';
import { resolveToolPageId } from './page-routes';
import { handleEditorialPlaybookPlanClick, handleEditorialPlaybookTabClick } from './guide';
import { handleEditorialBossTabClick } from './guide/editorial';
import { createEngineContext, isHtmlImageElement } from './guide/engine-context';
import type { GuideDomRoot, GuideWindow, StaticEncounterOpts, StubbedCalcFn } from './guide/engine-context';
import {
  _prewarmDexAssets,
  _prewarmDexPage1Sprites,
  filterWildHeld,
  getScaledMon,
  initTypeChart,
  pinTooltipHtml,
  routeGateTooltipHtml,
  scrollFormBar,
  selectNatureCell,
  viewForAnchor,
} from './guide/engine-renderers';
import { createVirtualizerController } from './guide/engine-virtualizer';
import { createScrollController } from './guide/engine-scroll';
import { createAtlasController } from './guide/engine-atlas';
import { createModalShellController } from './guide/engine-modal-shell';
import { createModalDexController } from './guide/engine-modal-dex';
import { createModalCatalogController } from './guide/engine-modal-catalog';
import {
  _gmSwitchTrkTab,
  askResetAllTrk,
  cancelResetAllTrk,
  createTrackerController,
  syncBadgeBars,
  syncTrkGroups,
  syncTrkKey,
} from './guide/engine-tracker';
import {
  createPreferencesController,
  previewGiftChoice,
  switchGiftEvo,
  switchLocalVar,
} from './guide/engine-preferences';
import { registerRouteHandler } from './route-bridge';
import { currentRoute } from './router';
import { closeAllTopMenus, createJourneyController, toggleRefMenu } from './guide/engine-journey';

let _profileLoader: () => Promise<void> = async () => {};
export function setProfileLoader(fn: () => Promise<void>): void {
  _profileLoader = fn;
}
async function ensureProfileLoaded(): Promise<void> {
  await _profileLoader();
}

let _patcherLoader: () => Promise<void> = async () => {};
export function setPatcherLoader(fn: () => Promise<void>): void {
  _patcherLoader = fn;
}
async function ensurePatcherLoaded(): Promise<void> {
  await _patcherLoader();
}

let _methodologyLoader: () => Promise<void> = async () => {};
export function setMethodologyLoader(fn: () => Promise<void>): void {
  _methodologyLoader = fn;
}
async function ensureMethodologyLoaded(): Promise<void> {
  await _methodologyLoader();
}

let _creditsLoader: () => Promise<void> = async () => {};
export function setCreditsLoader(fn: () => Promise<void>): void {
  _creditsLoader = fn;
}
async function ensureCreditsLoaded(): Promise<void> {
  await _creditsLoader();
}

let _engineMounted = false;
let mountedJourney: ReturnType<typeof createJourneyController> | undefined;

export function restoreWalkthrough() {
  if (mountedJourney) {
    mountedJourney.initJourneyScrollSpy();
    mountedJourney.initTocMapSync();
    mountedJourney.applyRoute(currentRoute(), { fromPop: true });
  }
}
export function mountGuideEngine(): void {
  if (_engineMounted) {
    if (mountedJourney) {
      registerRouteHandler(mountedJourney.applyRoute);
    }
    return;
  }
  _engineMounted = true;

  const { ctx, bindControllers } = createEngineContext({
    ensureProfileLoaded,
    ensurePatcherLoaded,
    ensureMethodologyLoaded,
    ensureCreditsLoaded,
  });
  const { win, nav } = ctx;

  const virtualizer = createVirtualizerController(ctx);
  const scroll = createScrollController(ctx);
  const atlas = createAtlasController(ctx);
  const modalShell = createModalShellController(ctx);
  const modalDex = createModalDexController(ctx);
  const modalCatalog = createModalCatalogController(ctx);
  const tracker = createTrackerController(ctx);
  const preferences = createPreferencesController(ctx);
  const journey = createJourneyController(ctx);

  bindControllers({
    virtualizer,
    scroll,
    atlas,
    modalShell,
    modalDex,
    modalCatalog,
    tracker,
    preferences,
    journey,
  });

  virtualizer.armListeners();
  scroll.boot();
  atlas.boot();
  modalShell.boot();

  document.addEventListener('click', (e) => {
    const tgt = isElement(e.target) ? e.target : null;
    if (!tgt) {
      return;
    }
    const encounter = tgt.closest('[data-static-id]');
    if (isHtmlElement(encounter) && !tgt.closest('[data-move-link],[data-ab-link],[data-item-link]')) {
      const staticId = encounter.dataset['staticId'];
      const level = encounter.dataset['level'];
      const zone = encounter.dataset['zone'];
      const staticOpts: StaticEncounterOpts = { lv: Number(level) };
      if (zone !== undefined) {
        staticOpts.zone = zone;
      }
      modalDex.openStaticEncounterModal(Number(staticId), staticOpts);
      return;
    }
    if (
      tgt.closest(
        'a[href], button:not([data-trainer-link]):not([data-move-link]):not([data-item-link]):not([data-ab-link]):not([data-dex]):not([data-trmon]):not([data-guide-jump]):not([data-gift-id]):not([data-party-idx]):not([data-where-map]):not([data-ed-diff]):not([data-ed-pb-tab]):not([data-v2-pb-toggle]):not([data-ed-art-toggle]):not([data-ed-calc]):not([data-ed-hide-done]):not([data-ed-boss-tab]), input, select, summary, label.trk-pill-lbl, label.trk-obj-lbl',
      )
    ) {
      return;
    }
    const mvEl = tgt.closest('[data-move-link]');
    if (isHtmlElement(mvEl) && Number(mvEl.dataset['moveLink']) > 0) {
      e.stopPropagation();
      modalCatalog.openMoveModal(Number(mvEl.dataset['moveLink']));
      return;
    }
    const itEl = tgt.closest('[data-item-link]');
    if (isHtmlElement(itEl) && itEl.dataset['itemLink']) {
      e.stopPropagation();
      modalCatalog.openItemModal(itEl.dataset['itemLink']);
      return;
    }
    const abEl = tgt.closest('[data-ab-link]');
    if (isHtmlElement(abEl) && abEl.dataset['abLink']) {
      e.stopPropagation();
      modalCatalog.openAbilityModal(abEl.dataset['abLink']);
      return;
    }
    const jumpEl = tgt.closest('[data-guide-jump]');
    if (isHtmlElement(jumpEl) && jumpEl.dataset['guideJump']) {
      e.stopPropagation();
      if (jumpEl.closest('#gm-foot') && document.querySelector('#atlas-modal[open]')) {
        atlas.closeAtlasZoom({ animate: false });
      }
      modalShell.jumpToGuideAnchor(jumpEl.dataset['guideJump']);
      return;
    }
    const whereEl = tgt.closest('[data-where-map]');
    if (isHtmlElement(whereEl) && whereEl.dataset['whereMap']) {
      e.stopPropagation();
      e.preventDefault();
      const target = parseWhereMapAttr(whereEl.dataset['whereMap']);
      if (target && whereEl.dataset['grotto'] !== undefined) {
        atlas.openAtlasZoomByZid(target.zid, '', Number(whereEl.dataset['grotto']));
      } else if (target) {
        openWhereMapTarget(target, {
          openInteriorMap: atlas.openInteriorMap,
          openAtlasZoomByZid: atlas.openAtlasZoomByZid,
        });
      }
      return;
    }
    if (handleEditorialPlaybookPlanClick(tgt)) {
      e.stopPropagation();
      return;
    }
    if (handleEditorialPlaybookTabClick(tgt)) {
      e.stopPropagation();
      return;
    }
    if (handleEditorialBossTabClick(tgt)) {
      e.stopPropagation();
      return;
    }
    const edDiffEl = tgt.closest('[data-ed-diff]');
    if (isHtmlElement(edDiffEl) && edDiffEl.dataset['edDiff']) {
      e.stopPropagation();
      const diffAnchor = edDiffEl.closest('.boss-spread, .milestone-page, .ed-scouting-bar, .route-spread');
      preferences.setDifficulty(edDiffEl.dataset['edDiff'], diffAnchor);
      return;
    }
    const edArtToggle = tgt.closest('[data-ed-art-toggle]');
    if (isHtmlElement(edArtToggle)) {
      e.stopPropagation();
      modalDex.toggleDexEditorialArt(edArtToggle);
      return;
    }
    const edCalcBtn = tgt.closest('[data-ed-calc]');
    if (isHtmlElement(edCalcBtn) && edCalcBtn.dataset['edCalc']) {
      e.stopPropagation();
      if (typeof win.calcLoadTrainerMon === 'function') {
        win.calcLoadTrainerMon(edCalcBtn.dataset['edCalc'], 'b');
      }
      return;
    }
    const edHideDoneBtn = tgt.closest('[data-ed-hide-done]');
    if (isHtmlElement(edHideDoneBtn)) {
      e.stopPropagation();
      tracker.setTrkHideDone(!document.documentElement.classList.contains('trk-hide-done'), true);
      return;
    }
    const trLinkEl = tgt.closest('[data-trainer-link]');
    if (isHtmlElement(trLinkEl) && trLinkEl.dataset['trainerLink']) {
      e.stopPropagation();
      let tidToOpen = trLinkEl.dataset['trainerLink'];
      if (trLinkEl.dataset['trChal'] && document.documentElement.dataset['diff'] === 'challenge') {
        tidToOpen = trLinkEl.dataset['trChal'];
      } else if (trLinkEl.dataset['trSv']) {
        const svParts = trLinkEl.dataset['trSv'].split(',');
        const svIdx = ['snivy', 'tepig', 'oshawott'].indexOf(document.documentElement.dataset['starter'] || '');
        if (svIdx !== -1 && svParts[svIdx]) {
          tidToOpen = svParts[svIdx];
        }
      }
      modalCatalog.openTrainerModal(
        tidToOpen,
        trLinkEl.dataset['trHi'] || '',
        undefined,
        false,
        trLinkEl.dataset['cardMode'],
      );
      return;
    }
    const trEl = tgt.closest('[data-trmon], [data-dex]');
    if (isHtmlElement(trEl) && trEl.dataset['trmon']) {
      if (!trMonsReady) {
        modalDex.openDexModal(0, trEl.dataset['trmon']);
        return;
      }
      const tm = battleMon(trEl.dataset['trmon']);
      if (tm) {
        e.stopPropagation();
        modalDex.openDexModal(tm.i, trEl.dataset['trmon'], undefined, undefined, false, trEl.dataset['cardMode']);
        return;
      }
    }
    const giftEl = tgt.closest('[data-gift-id]');
    if (isHtmlElement(giftEl) && giftEl.dataset['giftId'] && typeof win.ucOpenGiftDetails === 'function') {
      e.stopPropagation();
      win.ucOpenGiftDetails(giftEl.dataset['giftId']);
      return;
    }
    const partyEl = tgt.closest('[data-party-idx]');
    if (
      isHtmlElement(partyEl) &&
      partyEl.dataset['partyIdx'] !== undefined &&
      typeof win.pfOpenPartyMonDetails === 'function'
    ) {
      e.stopPropagation();
      win.pfOpenPartyMonDetails(Number(partyEl.dataset['partyIdx']));
      return;
    }
    const legCard = tgt.closest('.leg-dex-card[data-dex]');
    if (isHtmlElement(legCard) && Number(legCard.dataset['dex']) > 0) {
      if (tgt.closest('input, label.trk-pill-lbl, a[href], [data-move-link], [data-item-link], [data-ab-link]')) {
        return;
      }
      e.stopPropagation();
      modalDex.openStaticFromLegCard(legCard);
      return;
    }
    const hero = tgt.closest('.gp-hero[data-encounter-level]');
    if (isHtmlElement(hero) && hero.dataset['encounterKind'] !== 'trade') {
      const page = hero.closest('.gift-page');
      const gift = hero.dataset['encounterKind'] === 'gift';
      const zoneTxt = page?.querySelector('.gp-claim-v, .gp-claim-row [data-where-map]')?.textContent;
      const heroOpts: StaticEncounterOpts = {
        lv: Number(hero.dataset['encounterLevel']),
        cat: gift ? 'Gift Pokémon' : 'Static Encounter',
        title: gift ? 'Gift Pokémon' : 'Static Encounter',
        guideGift: gift,
        shiny: Boolean(hero.querySelector('[data-mon-shiny]')),
      };
      if (page?.id) {
        heroOpts.anchor = page.id;
      }
      if (zoneTxt) {
        heroOpts.zone = zoneTxt;
      }
      modalDex.openStaticEncounterModal(Number(hero.dataset['dex']), heroOpts);
      return;
    }
    const tradeRecv = tgt.closest(
      '.trc-recv[data-dex], .tr-get[data-dex], .gift-page.is-trade .gp-hero[data-dex][data-trade-lv], [data-dex][data-trade-lv]',
    );
    if (isHtmlElement(tradeRecv) && Number(tradeRecv.dataset['dex']) > 0) {
      if (
        tgt.closest(
          'input, label.trk-pill-lbl, a[href], [data-move-link], [data-item-link], [data-ab-link], [data-where-map]',
        )
      ) {
        return;
      }
      e.stopPropagation();
      modalDex.openTradeMonFromEl(tradeRecv);
      return;
    }
    const tradeCardRecv = tgt.closest(
      '.trc-card .trc-recv[data-dex], .tr-card .tr-get[data-dex], .gift-page.is-trade .gp-hero[data-dex]',
    );
    if (
      isHtmlElement(tradeCardRecv) &&
      Number(tradeCardRecv.dataset['dex']) > 0 &&
      (tradeCardRecv.classList.contains('trc-recv') ||
        tradeCardRecv.classList.contains('tr-get') ||
        tradeCardRecv.querySelector('.gp-lv-pill'))
    ) {
      if (
        tgt.closest(
          'input, label.trk-pill-lbl, a[href], [data-move-link], [data-item-link], [data-ab-link], [data-where-map]',
        )
      ) {
        return;
      }
      e.stopPropagation();
      modalDex.openTradeMonFromEl(tradeCardRecv);
      return;
    }
    const dexEl = tgt.closest('[data-dex]');
    if (isHtmlElement(dexEl) && Number(dexEl.dataset['dex']) > 0) {
      e.stopPropagation();
      const shiny = Boolean(dexEl.querySelector('.gp-mega-spr[data-mon-shiny], .gp-evo-spr[data-mon-shiny]'));
      modalDex.openDexModal(Number(dexEl.dataset['dex']), '', undefined, null, false, undefined, shiny);
      return;
    }
  });

  document.addEventListener('keydown', (e) => {
    if (e.defaultPrevented || (e.key !== 'Enter' && e.key !== ' ')) {
      return;
    }
    if (isNode(e.target) && isSvgElement(e.target) && 'keyboardAction' in e.target.dataset) {
      e.preventDefault();
      e.target.dispatchEvent(
        new MouseEvent('click', {
          bubbles: true,
          cancelable: true,
          altKey: e.altKey,
          shiftKey: e.shiftKey,
          ctrlKey: e.ctrlKey,
          metaKey: e.metaKey,
        }),
      );
      return;
    }
    if (isHtmlElement(e.target) && 'keyboardAction' in e.target.dataset) {
      e.preventDefault();
      e.target.dispatchEvent(
        new MouseEvent('click', {
          bubbles: true,
          cancelable: true,
          altKey: e.altKey,
          shiftKey: e.shiftKey,
          ctrlKey: e.ctrlKey,
          metaKey: e.metaKey,
        }),
      );
      return;
    }
    const actEl = isElement(e.target)
      ? e.target.closest(
          '[role="button"][data-trainer-link], [role="button"][data-move-link], [role="button"][data-item-link], [role="button"][data-ab-link], [role="button"][data-gift-id], [role="button"][data-party-idx], [role="button"][data-where-map], [role="button"][data-guide-jump], [role="button"][data-dex], [role="button"][data-trmon]',
        )
      : null;
    if (isHtmlElement(actEl)) {
      if (isElement(e.target) && e.target !== actEl && e.target.closest('button, a, input, select')) {
        return;
      }
      e.preventDefault();
      actEl.click();
    }
  });

  tracker.boot();
  preferences.boot();
  journey.boot();
  mountedJourney = journey;

  win.filterWildHeld = filterWildHeld;
  win.selectNatureCell = selectNatureCell;
  const calcStub: StubbedCalcFn = function calcLoadTrainerMon(tmk: string, side?: string): void {
    ensureProfileLoaded()
      .then(() => {
        if (typeof win.calcLoadTrainerMon === 'function' && !win.calcLoadTrainerMon.__stub) {
          win.calcLoadTrainerMon(tmk, side);
        }
      })
      .catch(() => {});
  };
  calcStub.__stub = true;
  win.calcLoadTrainerMon = calcStub;
  win.setProfileTab = (tab?: string): void => {
    journey.setGuideView('profile', resolveToolPageId(tab));
  };

  document.addEventListener(
    'pointerover',
    (e) => {
      const a = isElement(e.target) ? e.target.closest('a[href^="#"]') : null;
      if (!a) {
        return;
      }
      const id = (a.getAttribute('href') || '').slice(1);
      if (!id) {
        return;
      }
      const sec = document.getElementById(id);
      if (sec?.dataset['chunk']) {
        prefetchSectionChunk(sec.dataset['chunk']);
      } else {
        const imap = getIdMapSync();
        const rawLoc = imap && imap[id];
        const secId = rawLoc ? String(rawLoc).split(':')[0] || '' : '';
        if (secId) {
          const s2 = document.getElementById(secId);
          if (s2?.dataset['chunk']) {
            prefetchSectionChunk(s2.dataset['chunk']);
          }
        }
      }
    },
    { passive: true },
  );

  // Expose interactive API on window for static chapter HTML onclick handlers & Svelte components
  Object.assign(window, {
    MAPS_META,
    MOVES,
    ITEMS_DB,
    ABILITIES_DB,
    DEX,
    DEX_BY_I,
    DEX_BY_NAME,
    DEX_BY_DEXNUM,
    MON_IMG,
    TR_SPR_IMG,
    ITEM_ICONS,
    TYPES,
    TCOL,
    TYPE_EFF,
    PF_DATA,
    TRK,
    saveTrk,
    isTrk,
    esc,
    tpill,
    catImg,
    trkKeyForTid,
    getMapImg,
    getShinyImg,
    getTrainers,
    getTrainerMons,
    getBossByPidx,
    observeLazyImgs: virtualizer.observeLazyImgs,
    hydrateImgsNow: virtualizer.hydrateImgsNow,
    hydrateSection: scroll.hydrateSection,
    hydrateDetails: scroll.hydrateDetails,
    ensureTargetHydrated: scroll.ensureTargetHydrated,
    ensureTargetHydratedAsync: scroll.ensureTargetHydratedAsync,
    scrollToAnchor: scroll.scrollToAnchor,
    syncHeaderOffsetVar: scroll.syncHeaderOffsetVar,
    syncScrollEdgeFades: modalShell.syncScrollEdgeFades,
    showAtlasTip: atlas.showAtlasTip,
    moveAtlasTip: atlas.moveAtlasTip,
    hideAtlasTip: atlas.hideAtlasTip,
    pinTooltipHtml,
    routeGateTooltipHtml,
    getActiveMapPins: atlas.getActiveMapPins,
    layoutAtlasViewport: atlas.layoutAtlasViewport,
    unobserveViewport: atlas.unobserveViewport,
    setAtlasVariant: atlas.setAtlasVariant,
    toggleAtlasLabels: atlas.toggleAtlasLabels,
    toggleAtlasLayer: atlas.toggleAtlasLayer,
    openMapLayerMenu: atlas.openMapLayerMenu,
    closeMapLayerMenu: atlas.closeMapLayerMenu,
    setMapLayer: atlas.setMapLayer,
    hiZonePin: atlas.hiZonePin,
    hiCastelia: atlas.hiCastelia,
    toggleCasteliaZoom: atlas.toggleCasteliaZoom,
    stepAtlasZoom: atlas.stepAtlasZoom,
    setAtlasZoomPct: atlas.setAtlasZoomPct,
    fitAtlasZoom: atlas.fitAtlasZoom,
    toggleModalAtlasLabels: atlas.toggleModalAtlasLabels,
    openAtlasZoomByZid: atlas.openAtlasZoomByZid,
    openAtlasScene: atlas.openAtlasScene,
    closeAtlasZoom: atlas.closeAtlasZoom,
    openInteriorMap: atlas.openInteriorMap,
    exitInteriorMap: atlas.exitInteriorMap,
    hiModalPin: atlas.hiModalPin,
    scrollToMapTrainer: atlas.scrollToMapTrainer,
    scrollToMapBattleEvent: atlas.scrollToMapBattleEvent,
    jumpToAtlasPin: atlas.jumpToAtlasPin,
    jumpToRouteGate: atlas.jumpToRouteGate,
    __bb2UpgradeRouteGates: atlas.upgradeRouteGates,
    scrollToMapTarget: atlas.scrollToMapTarget,
    scrollToMapZone: atlas.scrollToMapZone,
    switchSeason: preferences.switchSeason,
    applyGuideSeason: preferences.applyGuideSeason,
    switchLocalVar,
    switchGiftEvo,
    filterTable: preferences.filterTable,
    setMartCat: preferences.setMartCat,
    filterMarts: preferences.filterMarts,
    setMoveCat: preferences.setMoveCat,
    filterMoves: preferences.filterMoves,
    setLegendCat: preferences.setLegendCat,
    filterLegends: preferences.filterLegends,
    setTradeCat: preferences.setTradeCat,
    filterTrades: preferences.filterTrades,
    setKeyItemCat: preferences.setKeyItemCat,
    filterKeyItems: preferences.filterKeyItems,
    openTrainerModal: modalCatalog.openTrainerModal,
    setTrainerStage: preferences.setTrainerStage,
    switchTrainerModalDiff: modalCatalog.switchTrainerModalDiff,
    openDexModal: modalDex.openDexModal,
    openStaticEncounterModal: modalDex.openStaticEncounterModal,
    openStaticFromAtlasPin: modalDex.openStaticFromAtlasPin,
    openTradeMonFromEl: modalDex.openTradeMonFromEl,
    openItemModal: modalCatalog.openItemModal,
    openMoveModal: modalCatalog.openMoveModal,
    openAbilityModal: modalCatalog.openAbilityModal,
    observePendingModal: modalShell.observePendingModal,
    closeGuideModal: modalShell.closeGuideModal,
    closeAllModals: modalShell.closeAllModals,
    guideModalBack: modalShell.guideModalBack,
    scrollFormBar,
    switchDexMvTab: modalDex.switchDexMvTab,
    toggleDexModalShiny: modalDex.toggleDexModalShiny,
    _gmFilterList: modalCatalog.gmFilterList,
    _gmSwitchCompTab: modalCatalog.gmSwitchCompTab,
    _gmSwitchTrkTab,
    jumpToGuideAnchor: modalShell.jumpToGuideAnchor,
    jumpToTrainerInGuide: modalCatalog.jumpToTrainerInGuide,
    openTrackerModal: tracker.openTrackerModal,
    setTrkHideDone: tracker.setTrkHideDone,
    syncTrkKey,
    syncTrkGroups,
    syncBadgeBars,
    exportTrkJson: tracker.exportTrkJson,
    importTrkJson: tracker.importTrkJson,
    askResetAllTrk,
    cancelResetAllTrk,
    confirmResetAllTrk: tracker.confirmResetAllTrk,
    resetAllTrk: tracker.resetAllTrk,
    updateTrackerBtn: tracker.updateTrackerBtn,
    toggleBossBadge: tracker.toggleBossBadge,
    showGuideToast,
    hideGuideToast,
    setDifficulty: preferences.setDifficulty,
    applyDiffScaling: preferences.applyDiffScaling,
    syncDiffBtns: preferences.syncDiffBtns,
    setStarter: preferences.setStarter,
    syncStarterBtns: preferences.syncStarterBtns,
    previewGiftChoice,
    selectGift: preferences.selectGift,
    claimGiftChoice: preferences.claimGiftChoice,
    hydrateGiftChoices: preferences.hydrateGiftChoices,
    mountGuideCard(root: HTMLElement) {
      atlas.upgradeAtlasChrome(root);
      tracker.syncTrkRoot(root);
      virtualizer.observeLazyImgs(root);
      preferences.hydrateGiftChoices();
    },
    closeAllTopMenus,
    toggleTopMenu: journey.toggleTopMenu,
    toggleRefMenu,
    closeRefMenu: journey.closeRefMenu,
    viewForAnchor,
    setGuideView: journey.setGuideView,
    toggleDexView: journey.toggleDexView,
    toggleProfileView: journey.toggleProfileView,
    togglePatcherView: journey.togglePatcherView,
    toggleCreditsView: journey.toggleCreditsView,
    toggleFeaturesView: journey.toggleFeaturesView,
    __bb2EnsureMethodology: ensureMethodologyLoaded,
    __bb2EnsureCredits: ensureCreditsLoaded,
    toggleTheme: preferences.toggleTheme,
    setThemeMode: preferences.setThemeMode,
    __bb2InitTypeChart: initTypeChart,
    __bb2InitTocMapSync: journey.initTocMapSync,
    __bb2HydrateImgEl: virtualizer.hydrateImgEl,
    __bb2SyncTrkRoot: tracker.syncTrkRoot,
    __bb2FinishBootHashReveal: scroll.finishBootHashReveal,
    __bb2EnsureProfile: ensureProfileLoaded,
    __bb2GetProfileDeps: () => ({
      PF_DATA,
      DEX,
      DEX_BY_I,
      DEX_BY_NAME,
      DEX_BY_DEXNUM,
      MON_IMG,
      ITEM_ICONS,
      MOVES,
      ITEMS_DB,
      ABILITIES_DB,
      TYPES,
      TCOL,
      TYPE_EFF,
      TRK,
      saveTrk,
      updateTrackerBtn: tracker.updateTrackerBtn,
      syncTrkRoot: tracker.syncTrkRoot,
      syncTrkKey,
      syncBadgeBars,
      esc,
      tpill,
      catImg,
      getTrainers,
      getTrainerMons,
      getScaledMon,
      getShinyImg,
      openDexModal: modalDex.openDexModal,
      openStaticEncounterModal: modalDex.openStaticEncounterModal,
      openTradeMonFromEl: modalDex.openTradeMonFromEl,
      openTrainerModal: modalCatalog.openTrainerModal,
      openItemModal: modalCatalog.openItemModal,
      setGuideView: journey.setGuideView,
      scrollToAnchor: scroll.scrollToAnchor,
      showGuideToast,
      setDifficulty: preferences.setDifficulty,
      setStarter: preferences.setStarter,
      trkKeyForTid,
    }),
  });

  onDexIdxReady(() => {
    tracker.computeTrkTotals();
    tracker.updateTrackerBtn();
    appState.dexIdxReady = true;
    _prewarmDexPage1Sprites();
    atlas.flushPendingBossScouting();
  });
  onDexReady(() => {
    appState.dexIdxReady = true;
    appState.dexReady = true;
    tracker.updateTrackerBtn();
    atlas.flushPendingBossScouting();
  });

  const _dexBtn = document.querySelector('#tb-dex-link');
  if (_dexBtn && !nav.connection?.saveData) {
    _dexBtn.addEventListener('focus', _prewarmDexAssets, { once: true });
    _dexBtn.addEventListener('pointerenter', _prewarmDexAssets, { once: true, passive: true });
    _dexBtn.addEventListener('touchstart', _prewarmDexAssets, { once: true, passive: true });
  }

  const warmDetail = (event: Event): void => {
    if (nav.connection?.saveData || !isElement(event.target)) {
      return;
    }
    if (event.type === 'pointerover' && ctx.scrollState.isFastScrolling && event.target.closest('#view-guide')) {
      return;
    }
    const target = event.target.closest(
      '[data-trainer-link],[data-trmon],[data-dex],[data-static-id],[data-move-link]',
    );
    const relRaw = 'relatedTarget' in event ? (event as { relatedTarget?: EventTarget | null }).relatedTarget : null;
    const related = isNode(relRaw) ? relRaw : null;
    if (!isHtmlElement(target) || (related && target.contains(related))) {
      return;
    }
    if (target.hasAttribute('data-trainer-link')) {
      if (!trMonsReady) {
        prefetch(ensureTrMonsLoaded);
      }
      return;
    }
    if (target.hasAttribute('data-trmon') && !trMonsReady) {
      prefetch(ensureTrMonsLoaded);
    }
    const pointerType = 'pointerType' in event && typeof event.pointerType === 'string' ? event.pointerType : '';
    if (target.matches('.enc-chip[data-dex]') && pointerType !== 'touch') {
      modalShell.prepareEncounter(target);
    }
    if (!dexReady) {
      prefetch(ensureDexLoaded);
    }
    if (!target.hasAttribute('data-move-link') && (!getTutorsSync() || !getWildHeldSync())) {
      Effect.runFork(Effect.all([Effect.ignore(loadTutors), Effect.ignore(loadWildHeld)], parallel));
    }
  };
  for (const event of ['pointerover', 'focusin']) {
    document.addEventListener(event, warmDetail, { passive: true });
  }

  const warm = (): void => {
    if (
      journey.isGuideStarted() &&
      document.documentElement.dataset['diff'] &&
      document.documentElement.dataset['diff'] !== 'normal'
    ) {
      ensureTrMonsLoaded()
        .then(() => {
          preferences.applyDiffScaling(document);
        })
        .catch(() => {});
    }
    const hasSavedProfile = ((): boolean => {
      try {
        return Boolean(
          localStorage.getItem('bb2_vol2_livesync_host') ||
          localStorage.getItem('bb2_vol2_livesync_recent_hosts') ||
          localStorage.getItem('bb2_ls_host_v1') ||
          (appState.view !== 'patcher' &&
            (localStorage.getItem('bb2_vol2_profile_v1') || localStorage.getItem('bb2_pf_v1'))),
        );
      } catch {
        return false;
      }
    })();
    const hasLiveParam =
      /(?:lanWssUrl|lanWss|wss|livesync|sync|host)=/i.test(location.search + location.hash) ||
      Boolean(win.POKEBW_LIVESYNC_WS);
    if (hasSavedProfile || hasLiveParam) {
      ensureProfileLoaded().catch(() => {});
    }
  };
  if ('requestIdleCallback' in window) {
    requestIdleCallback(warm, { timeout: 2200 });
  } else {
    setTimeout(warm, 1200);
  }
}

export function onIntroChunkMounted(root: GuideDomRoot | null | undefined): void {
  if (!root) {
    return;
  }
  const win = window as GuideWindow;
  const bootHash = (location.hash || '').slice(1);
  if (typeof win.__bb2InitTypeChart === 'function') {
    win.__bb2InitTypeChart();
  }
  if (typeof win.__bb2InitTocMapSync === 'function') {
    win.__bb2InitTocMapSync();
  }
  if (!bootHash && typeof win.hydrateImgsNow === 'function') {
    // Synchronously hydrate above-the-fold boot images before paint so Cover sprites never flash shimmer.
    // Batch all getBoundingClientRect() reads before writing img.src to avoid forced reflows.
    const vh = window.innerHeight || 900;
    const aboveFold = root.querySelectorAll('img[data-mon],img[data-map],img[data-trspr],img[data-item]');
    const visible: HTMLImageElement[] = [];
    for (let i = 0; i < aboveFold.length; i++) {
      const img = aboveFold[i];
      if (!isHtmlImageElement(img)) {
        continue;
      }
      const r = img.getBoundingClientRect();
      if (r.top < vh + 600) {
        visible.push(img);
      }
    }
    if (typeof win.__bb2HydrateImgEl === 'function') {
      for (let i = 0; i < visible.length; i++) {
        const img = visible[i];
        if (img) {
          win.__bb2HydrateImgEl(img);
        }
      }
    }
  }
  if (typeof win.observeLazyImgs === 'function') {
    win.observeLazyImgs(root);
  }
  if (typeof win.syncTrkGroups === 'function') {
    win.syncTrkGroups(root);
  }
  if (typeof win.hydrateGiftChoices === 'function') {
    win.hydrateGiftChoices();
  }
  upgradeWhereMapLinks(root).catch(() => {});
  if (typeof win.syncDiffBtns === 'function') {
    win.syncDiffBtns();
  }
  if (typeof win.applyDiffScaling === 'function') {
    win.applyDiffScaling(document);
  }
  if (typeof win.syncStarterBtns === 'function') {
    win.syncStarterBtns();
  }
  if (typeof win.syncBadgeBars === 'function') {
    win.syncBadgeBars();
  }
  if (typeof win.applyGuideSeason === 'function') {
    win.applyGuideSeason(root);
  }
  if (typeof win.syncScrollEdgeFades === 'function') {
    win.syncScrollEdgeFades(root);
  }
  if (win._refreshJourneyBar) {
    requestAnimationFrame(() => win._refreshJourneyBar?.());
  }
  // The router owns the initial landing. Mounting the intro must never
  // start another scroll or release the pending route's loading state.
}
