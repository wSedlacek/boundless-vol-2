import { Effect, Fiber } from 'effect';
import { scrollBehavior } from '../guide-motion';
import { optional, parallel } from '../tasks';
import { isElement, isHtmlInputElement } from '../dom-guards';
import { loadSpritePack, replaceUiEmojis } from '../assets';
import {
  DEX_BY_I,
  loadCore,
  loadDexIndex,
  loadDex,
  loadTrMons,
  ensureCoreLoaded,
  ensureDexLoaded,
  ensureIdMapLoaded,
} from '../data';
import { ensureTutorsLoaded, ensureWildHeldLoaded, loadTutors, loadWildHeld } from '../extras-data';
import { isTrk, appState, showGuideToast } from '../state.svelte';
import { lockBodyScroll, unlockBodyScroll } from '../modal-scroll';
import { showGuideDialog } from '../guide-dialog';
import { dismissDialog, presentDialog } from '../native-dialog';
import { isHtmlDialogElement, isModalOpen } from './engine-context';
import type {
  GuideDomRoot,
  GuideEngineContext,
  ModalHistoryEntry,
  ModalShellController,
  ScrollEdgeSnap,
} from './engine-context';
import {
  _applyScrollEdge,
  _resetModalScroll,
  _setScrollEdgeAttr,
  revealDexTab,
  viewForAnchor,
} from './engine-renderers';

export function createModalShellController(ctx: GuideEngineContext): ModalShellController {
  const mstate = ctx.modalState;
  let _gmScrollToken = 0;

  // A later click supersedes an earlier data wait. The shared cache fills
  // Continue for other consumers, but cannot reopen a dismissed dialog.
  let pendingModal: Fiber.Fiber<void, never> | null = null;
  function cancelPendingModal(): void {
    if (!pendingModal) {
      return;
    }
    Effect.runFork(Fiber.interrupt(pendingModal));
    pendingModal = null;
  }

  // Search owns only the request it started. A later selection may replace it.
  function observePendingModal(settled: () => void): (() => void) | undefined {
    const request = pendingModal;
    if (!request) {
      settled();
      return undefined;
    }
    const unsubscribe = request.addObserver(settled);
    return () => {
      unsubscribe();
      if (pendingModal === request) {
        cancelPendingModal();
      }
    };
  }

  function prepareModal(
    open: () => void,
    {
      indexOnly = false,
      trainers = false,
      sprites = false,
      extras = false,
      anchors = false,
    }: { indexOnly?: boolean; trainers?: boolean; sprites?: boolean; extras?: boolean; anchors?: boolean } = {},
  ): void {
    cancelPendingModal();
    const jobs: Array<Effect.Effect<any, any, never>> = [loadCore, indexOnly ? loadDexIndex : loadDex];
    if (anchors) {
      jobs.push(optional(ensureIdMapLoaded));
    }
    if (trainers) {
      jobs.push(loadTrMons);
    }
    if (sprites) {
      jobs.push(Effect.ignore(loadSpritePack));
    }
    if (extras) {
      jobs.push(Effect.ignore(loadTutors), Effect.ignore(loadWildHeld));
    }
    pendingModal = Effect.runFork(
      Effect.all(jobs, parallel).pipe(
        Effect.match({
          onFailure: (error: { message?: string }) => {
            pendingModal = null;
            showGuideToast(error?.message || 'Failed to load data', 'err');
          },
          onSuccess: () => {
            pendingModal = null;
            open();
          },
        }),
      ),
    );
  }

  // Lay out one likely encounter while the pointer rests on it. The closed
  // dialog stays hidden and unfocusable. Reuse only a matching ordinary
  // encounter with unchanged tracker state, language and viewport.

  function discardEncounter(): void {
    clearTimeout(mstate.encounterTimer);
    mstate.encounterTimer = undefined;
    if (!mstate.preparedEncounter) {
      return;
    }
    const { dialog } = mstate.preparedEncounter;
    mstate.preparedEncounter = undefined;
    delete dialog.dataset['ctx.scrollState.preparing'];
    if (!dialog.open) {
      dialog.querySelector('#gm-body')?.replaceChildren();
      const footEl = dialog.querySelector('#gm-foot');
      footEl?.replaceChildren();
      footEl?.classList.remove('has-foot');
    }
  }

  function prepareEncounter(chip: HTMLElement): void {
    if (mstate.preparedEncounter?.chip === chip) {
      return;
    }
    discardEncounter();
    const dialog = document.getElementById('guide-modal');
    if (!dialog || !isHtmlDialogElement(dialog) || dialog.open) {
      return;
    }
    const id = chip.dataset['dex'];
    if (!id) {
      return;
    }
    const current = () =>
      mstate.encounterTimer === timer &&
      !dialog.open &&
      chip.isConnected &&
      chip.matches(':hover, :focus-within') &&
      chip.dataset['dex'] === id &&
      !ctx.scrollState.isFastScrolling &&
      appState.view === 'guide';
    const timer = window.setTimeout(() => {
      void (async () => {
        if (!current()) {
          return;
        }
        try {
          await Promise.all([ensureCoreLoaded(), ensureDexLoaded(), ensureTutorsLoaded(), ensureWildHeldLoaded()]);
        } catch {
          return;
        }
        const mon = DEX_BY_I[Number(id)];
        if (!current() || !mon) {
          return;
        }
        const sheet = ctx.modalDex.renderDexSheet(mon, null, 'ls');
        const { body, foot } = sheet;
        dialog.dataset['mtype'] = 'dex';
        const bodyEl = dialog.querySelector('#gm-body');
        if (bodyEl) {
          bodyEl.innerHTML = replaceUiEmojis(body);
        }
        const footer = dialog.querySelector('#gm-foot');
        if (footer) {
          footer.innerHTML = replaceUiEmojis(foot || '');
          footer.classList.toggle('has-foot', Boolean(foot));
        }
        dialog.dataset['ctx.scrollState.preparing'] = '';
        // Size the move list and bind its scroll edges once, while hidden.
        ctx.modalDex.balanceDexSheetCols();
        mstate.preparedEncounter = {
          dialog,
          chip,
          body,
          foot,
          sheet,
          id: Number(id),
          caught: isTrk(`mon:${id}`),
          lang: document.documentElement.lang,
          width: innerWidth,
          height: innerHeight,
        };
        mstate.encounterTimer = window.setTimeout(discardEncounter, 3000);
      })();
    }, 100);
    mstate.encounterTimer = timer;
  }

  let releaseGuideFocus: (() => void) | undefined;
  function _showGuideModal(
    kicker: string,
    title: string,
    bodyHtml: string,
    pushEntry?: ModalHistoryEntry | null,
    mtype?: string,
    restoreScroll?: number | null,
    navHtml?: string,
    footHtml?: string,
  ): boolean {
    cancelPendingModal();
    const gm = document.querySelector<HTMLElement>('#guide-modal');
    const gmNav = document.querySelector('#gm-ctx.nav');
    const gmMain = document.querySelector('#gm-main');
    const gmBody = document.querySelector('#gm-body');
    const gmFoot = document.querySelector('#gm-foot');
    const wasOpen = isModalOpen(gm);
    const reuse =
      mstate.preparedEncounter &&
      mstate.preparedEncounter.width === innerWidth &&
      mstate.preparedEncounter.height === innerHeight &&
      mstate.preparedEncounter.body === bodyHtml &&
      mstate.preparedEncounter.foot === footHtml;
    if (reuse) {
      mstate.preparedEncounter = undefined;
    }
    discardEncounter();
    // Capture Forms/Evo pane scroll BEFORE swapping DOM so clicking forms or evos NEVER resets scroll!
    const prevFPane = gmBody ? gmBody.querySelector<HTMLElement>('.dex-forms-pane.active') : null;
    const prevFDex = prevFPane ? prevFPane.dataset['formDex'] || '' : '';
    const formTop = prevFDex && gmBody ? Math.max(gmBody.scrollTop, gmMain?.scrollTop || 0) : 0;
    const statsTop = prevFDex && gmBody ? gmBody.querySelector('.dex-col-l')?.scrollTop || 0 : 0;
    const prevEPane = gmBody ? gmBody.querySelector('.dex-evo-pane.active') : null;
    const prevLsw = (prevFPane || prevEPane) && gmBody ? gmBody.querySelector('.dex-ls-wrap') : null;
    const prevPaneScrollY = prevLsw ? prevLsw.scrollTop : 0;
    const prevPaneScrollX = prevLsw ? prevLsw.scrollLeft : 0;
    // Save current modal scroll position before pushing a deeper view (so ← Back can logically restore it)
    const lastHist = mstate.gmHistory.at(-1);
    if (
      pushEntry &&
      wasOpen &&
      lastHist &&
      (restoreScroll === null || restoreScroll === undefined) &&
      (gmBody || gmMain)
    ) {
      const trmScroll = gmBody ? gmBody.querySelector('.trm-team-scroll') : null;
      lastHist.st = Math.max(
        trmScroll ? trmScroll.scrollTop || 0 : 0,
        gmBody ? gmBody.scrollTop || 0 : 0,
        gmMain ? gmMain.scrollTop || 0 : 0,
      );
    }
    if (pushEntry) {
      mstate.gmHistory.push(pushEntry);
    }
    if (!gm) {
      return false;
    }
    const gmKicker = document.getElementById('gm-kicker');
    if (gmKicker) {
      gmKicker.textContent = kicker;
    }
    const gmTitle = document.getElementById('gm-title');
    if (gmTitle) {
      gmTitle.textContent = title;
    }
    if (gmNav) {
      const nh = replaceUiEmojis(navHtml || '');
      gmNav.innerHTML = nh;
      gmNav.classList.toggle('has-ctx.nav', Boolean(nh));
    }
    if (gmBody && !reuse) {
      gmBody.innerHTML = replaceUiEmojis(bodyHtml || '');
    }
    if (gmFoot && !reuse) {
      const fh = replaceUiEmojis(footHtml || '');
      gmFoot.innerHTML = fh;
      gmFoot.classList.toggle('has-foot', Boolean(fh));
    }
    const gmBack = document.getElementById('gm-back');
    if (gmBack) {
      gmBack.style.display = mstate.gmHistory.length > 1 ? 'inline-flex' : 'none';
    }
    const sameForms = Boolean(
      prevFDex && gmBody?.querySelector<HTMLElement>('.dex-forms-pane.active')?.dataset['formDex'] === prevFDex,
    );
    const targetTop = restoreScroll ?? (sameForms ? formTop : 0);
    gm.dataset['mtype'] = mtype || pushEntry?.t || 'tracker';
    if (!wasOpen) {
      gm.classList.add('is-open');
      if (isHtmlDialogElement(gm)) {
        releaseGuideFocus = showGuideDialog(gm);
      }
      if (reuse) {
        delete gm.dataset['ctx.scrollState.preparing'];
      }
      lockBodyScroll();
    }
    presentDialog(gm);
    const sh = gm.querySelector<HTMLElement>('.gm-shell');
    if (sh) {
      sh.style.height = '';
      sh.scrollTop = 0;
      const mt = gm.dataset['mtype'];
      if ((mt === 'move' || mt === 'item' || mt === 'ab' || mt === 'tracker') && gm.querySelector('.gm-seg-bar')) {
        const h = sh.offsetHeight;
        if (h > 120) {
          sh.style.height = `${h}px`;
        }
      }
    }
    const _restorePaneScroll = () => {
      if (!gmBody) {
        return;
      }
      const newLsw = gmBody.querySelector<HTMLElement>('.dex-ls-wrap');
      if (!newLsw) {
        return;
      }
      const newEP = gmBody.querySelector('.dex-evo-pane.active');
      if (sameForms) {
        const stats = gmBody.querySelector('.dex-col-l');
        if (stats) {
          stats.scrollTop = statsTop;
        }
        newLsw.scrollTop = prevPaneScrollY;
        _updateOneScrollEdge(newLsw);
      } else if (newEP && prevEPane) {
        newLsw.scrollTop = prevPaneScrollY;
        newLsw.scrollLeft = prevPaneScrollX;
        _updateOneScrollEdge(newLsw);
      }
    };
    if (reuse && !targetTop) {
      // The prepared body is new. Only persistent containers can retain a
      // previous offset. The closed dialog has no active pane to restore.
      _gmScrollToken++;
      if (gmMain) {
        gmMain.scrollTop = 0;
      }
      if (gmBody) {
        gmBody.scrollTop = 0;
      }
      return true;
    }
    // Reset scroll AFTER opening so live scrollbox resets reliably across Chrome, Safari & iOS
    _resetModalScroll(gm, gmBody, targetTop);
    // Sync scroll shadows synchronously BEFORE first paint (no fade-in on initial open or form switch!)
    if (gmBody && mtype !== 'dex') {
      syncScrollEdgeFades(gmBody);
    }
    _restorePaneScroll();
    const stTok = ++_gmScrollToken;
    requestAnimationFrame(() => {
      if (stTok !== _gmScrollToken) {
        return;
      }
      _resetModalScroll(gm, gmBody, targetTop);
      _restorePaneScroll();
      if (gmBody) {
        syncScrollEdgeFades(gmBody);
      }
    });
    return true;
  }
  function closeGuideModal(opts: { animate?: boolean } = {}): void {
    cancelPendingModal();
    discardEncounter();
    ctx.modalDex.stopDexRomAnim();
    mstate.trmLockedShellH = 0;
    const gm = document.querySelector<HTMLElement>('#guide-modal');
    const gmNav = document.querySelector('#gm-ctx.nav');
    const gmBody = document.querySelector('#gm-body');
    const gmFoot = document.querySelector('#gm-foot');
    const finishGuideClose = () => {
      if (gm && isModalOpen(gm)) {
        // Hide CSS shell before leaving the top layer  -  Esc can clear [open]/::backdrop
        // while .is-open alone keeps the modal painted.
        gm.classList.remove('is-open');
        if (isHtmlDialogElement(gm)) {
          gm.close();
          releaseGuideFocus?.();
          releaseGuideFocus = undefined;
        }
        const sh = gm.querySelector<HTMLElement>('.gm-shell');
        if (sh) {
          sh.style.height = '';
        }
        unlockBodyScroll();
      }
      mstate.gmHistory.length = 0;
      mstate.dexActiveTab = 'ls';
      if (gmNav) {
        gmNav.innerHTML = '';
        gmNav.classList.remove('has-ctx.nav');
      }
      if (gmBody) {
        gmBody.innerHTML = '';
      }
      if (gmFoot) {
        gmFoot.innerHTML = '';
        gmFoot.classList.remove('has-foot');
      }
    };
    if (gm) {
      dismissDialog(gm, finishGuideClose, !isModalOpen(gm) || opts.animate === false);
    }
  }
  function closeAllModals(opts: { animate?: boolean } = { animate: false }): void {
    const gm = document.getElementById('guide-modal');
    if (gm && (isModalOpen(gm) || (isHtmlDialogElement(gm) && gm.open))) {
      closeGuideModal(opts);
    }
    const am = document.getElementById('atlas-modal');
    if (am && (isModalOpen(am) || (isHtmlDialogElement(am) && am.open))) {
      ctx.atlas.closeAtlasZoom(opts);
    }
    if (typeof ctx.win.closeWorldMapModal === 'function') {
      try {
        ctx.win.closeWorldMapModal();
      } catch {
        // World Map may already be closed.
      }
    }
    if (typeof ctx.win.closeUniversalSearch === 'function') {
      try {
        ctx.win.closeUniversalSearch();
      } catch {
        // Universal Search may already be closed.
      }
    }
    ctx.atlas.closeMapLayerMenu(false);
    ctx.journey.closeAllTopMenus();
  }
  // Backdrop click + Esc dismissal for both fixed overlay modals
  ['atlas-modal', 'guide-modal'].forEach((id) => {
    const dlg = document.getElementById(id);
    if (!dlg) {
      return;
    }
    dlg.addEventListener('cancel', (event) => {
      event.preventDefault();
      if (id === 'atlas-modal') {
        ctx.atlas.closeAtlasZoom();
      } else {
        closeGuideModal();
      }
    });
    dlg.addEventListener('close', () => {
      // Safety net if the dialog left the top layer without our CSS teardown.
      if ((isHtmlDialogElement(dlg) && dlg.open) || !dlg.classList.contains('is-open')) {
        return;
      }
      if (id === 'atlas-modal') {
        ctx.atlas.closeAtlasZoom({ animate: false });
      } else {
        closeGuideModal({ animate: false });
      }
    });
    dlg.addEventListener('click', (e) => {
      if (e.target !== dlg) {
        return;
      }
      if (id === 'atlas-modal') {
        ctx.atlas.closeAtlasZoom();
      } else {
        closeGuideModal();
      }
    });
  });
  function guideModalBack(): void {
    if (mstate.gmHistory.length <= 1) {
      return;
    }
    mstate.gmHistory.pop();
    const prev = mstate.gmHistory.pop();
    if (!prev) {
      return;
    }
    const st = typeof prev.st === 'number' ? prev.st : 0;
    if (prev.t === 'static' && prev.zid !== undefined && prev.pinIdx !== undefined) {
      ctx.modalDex.openStaticFromAtlasPin(prev.zid, prev.pinIdx, st);
    } else if (prev.t === 'dex' && prev.i !== undefined) {
      ctx.modalDex.openDexModal(prev.i, prev.tr, st, prev.cm || null, false, prev.cardMode, prev.shiny);
    } else if (prev.t === 'tr' && prev.tid !== undefined) {
      ctx.modalCatalog.openTrainerModal(prev.tid, prev.hi || '', st, false, prev.cardMode);
    } else if (prev.t === 'item' && prev.k !== undefined) {
      ctx.modalCatalog.openItemModal(prev.k, st);
    } else if (prev.t === 'move' && prev.m !== undefined) {
      ctx.modalCatalog.openMoveModal(prev.m, st);
    } else if (prev.t === 'ab' && prev.k !== undefined) {
      ctx.modalCatalog.openAbilityModal(prev.k, st);
    }
  }

  const _SCROLL_EDGE_SEL =
    '.evo-scroll, .dex-form-track, .dex-mv-tabs, .gm-list-scroll, .trm-team-scroll, .ls-wrap, .gp-ls-wrap, .gm-loc-list, .gm-tr-list, .tm-bag, .rt-grid, .tbl-scroll, .tc-wrap, .pano-track, .atlas-key:not(.rs-body .atlas-key), .journey-bar, .dex-chip-rail, .pf-subtabs, .uc-subtabs';
  const _scrollAxisCache = new WeakMap<Element, { canY: boolean; canX: boolean }>();

  function _readScrollEdge(el: HTMLElement | null | undefined): ScrollEdgeSnap | null {
    if (!el) {
      return null;
    }
    const cw = el.clientWidth;
    const ch = el.clientHeight;
    if (cw === 0 && ch === 0) {
      return null;
    }
    const tol = 2;
    const sw = el.scrollWidth;
    const sh = el.scrollHeight;
    const st = el.scrollTop;
    const sl = el.scrollLeft;
    const rawT = st > tol;
    const rawB = sh - ch - st > tol;
    const rawL = sl > tol;
    const rawR = sw - cw - sl > tol;
    let canY = false;
    let canX = false;
    if (rawT || rawB || rawL || rawR) {
      let axes = _scrollAxisCache.get(el);
      if (!axes) {
        const cs = getComputedStyle(el);
        axes = {
          canY: cs.overflowY === 'auto' || cs.overflowY === 'scroll',
          canX: cs.overflowX === 'auto' || cs.overflowX === 'scroll',
        };
        _scrollAxisCache.set(el, axes);
      }
      canY = axes.canY;
      canX = axes.canX;
    }
    const shell = el.parentElement?.classList.contains('sc-shell') ? el.parentElement : null;
    const isFormTrack = el.classList.contains('dex-form-track');
    return {
      el,
      shell,
      hasT: canY && rawT,
      hasB: canY && rawB,
      hasL: canX && rawL,
      hasR: canX && rawR,
      isFormTrack,
      formOv: isFormTrack ? sw > cw + 3 : false,
    };
  }

  function _updateOneScrollEdge(el: HTMLElement | null | undefined): void {
    const snap = _readScrollEdge(el);
    if (snap) {
      _applyScrollEdge(snap);
    }
  }

  // Keep navigation local to the rail. scrollIntoView can move the entire dialog.

  function _bindScrollEdgeListeners(el: HTMLElement): void {
    el.dataset['sfBound'] = '1';
    if (el.classList.contains('dex-mv-tabs')) {
      el.addEventListener('focusin', (event) => {
        if (isElement(event.target)) {
          revealDexTab(event.target);
        }
      });
    }
    let scrollRaf = 0;
    el.addEventListener(
      'scroll',
      () => {
        if (scrollRaf) {
          return;
        }
        scrollRaf = requestAnimationFrame(() => {
          scrollRaf = 0;
          const sh = el.parentElement?.classList.contains('sc-shell') ? el.parentElement : null;
          if (sh && !sh.classList.contains('sf-anim')) {
            sh.classList.add('sf-anim');
          }
          _updateOneScrollEdge(el);
        });
      },
      { passive: true },
    );
    if (
      el.classList.contains('dex-form-track') ||
      el.classList.contains('dex-chip-rail') ||
      el.classList.contains('evo-scroll') ||
      el.classList.contains('dex-mv-tabs')
    ) {
      el.addEventListener(
        'wheel',
        (ev) => {
          if (Math.abs(ev.deltaY) > Math.abs(ev.deltaX) && el.scrollWidth > el.clientWidth + 2) {
            el.scrollLeft += ev.deltaY;
            ev.preventDefault();
          }
        },
        { passive: false },
      );
    } else if (el.classList.contains('dex-ls-wrap')) {
      el.addEventListener(
        'wheel',
        (ev) => {
          if (
            Math.abs(ev.deltaY) > Math.abs(ev.deltaX) &&
            el.scrollHeight <= el.clientHeight + 2 &&
            el.scrollWidth > el.clientWidth + 2
          ) {
            el.scrollLeft += ev.deltaY;
            ev.preventDefault();
          }
        },
        { passive: false },
      );
    }
  }

  function syncScrollEdgeFades(root?: GuideDomRoot | null): void {
    const scope = root || document;
    const nodes = scope.querySelectorAll<HTMLElement>(_SCROLL_EDGE_SEL);
    // Phase 1: Pure DOM reads across all matching scroll containers.
    const items: Array<{ el: HTMLElement; needsSelf: boolean; needsBind: boolean; snap: ScrollEdgeSnap | null }> = [];
    for (let i = 0; i < nodes.length; i++) {
      const el = nodes[i];
      if (!el) {
        continue;
      }
      const needsSelf =
        !el.parentElement?.classList.contains('sc-shell') &&
        !el.classList.contains('sc-mask-x') &&
        !el.classList.contains('sc-mask-y') &&
        !el.classList.contains('sc-self');
      const needsBind = !el.dataset['sfBound'];
      const snap = _readScrollEdge(el);
      if (needsSelf || needsBind || snap) {
        items.push({ el, needsSelf, needsBind, snap });
      }
    }
    // Phase 2: Pure DOM writes (dirty-checked) + one-time listener binding.
    let tabsToReveal: Element[] | null = null;
    for (let i = 0; i < items.length; i++) {
      const item = items[i];
      if (!item) {
        continue;
      }
      const { el, needsSelf, needsBind, snap } = item;
      if (needsSelf) {
        el.classList.add('sc-self');
      }
      if (needsBind) {
        _bindScrollEdgeListeners(el);
        if (el.classList.contains('dex-mv-tabs')) {
          const activeTab = el.querySelector('.active');
          if (activeTab) {
            if (!tabsToReveal) {
              tabsToReveal = [];
            }
            tabsToReveal.push(activeTab);
          }
        }
      }
      if (snap) {
        _applyScrollEdge(snap);
      }
    }
    if (tabsToReveal) {
      for (const tab of tabsToReveal) {
        revealDexTab(tab);
      }
    }
  }

  let _scrollEdgeResizeTimer = 0;
  let _scrollEdgeResizeRaf = 0;

  let _wmLastSafeScrollY = typeof window !== 'undefined' ? window.scrollY || window.pageYOffset || 0 : 0;

  let _wmModalWasPresent = false;
  let _wmRestoreTimers: Array<number> = [];

  function _clearWmRestoreTimers(): void {
    for (const id of _wmRestoreTimers) {
      window.clearTimeout(id);
    }
    _wmRestoreTimers = [];
  }

  function _restoreWmScroll(): void {
    if (mstate.wmClosingForJump) {
      mstate.wmClosingForJump = false;
      mstate.wmSavedScrollY = null;
      _clearWmRestoreTimers();
      return;
    }
    const targetY = mstate.wmSavedScrollY;
    mstate.wmSavedScrollY = null;
    if (targetY === null || typeof window === 'undefined') {
      return;
    }
    const apply = (): void => {
      if (Math.abs((window.scrollY || window.pageYOffset || 0) - targetY) >= 1) {
        window.scrollTo({ top: targetY, behavior: 'instant' });
      }
      ctx.scrollState.lastScrollY = targetY;
      _wmLastSafeScrollY = targetY;
    };
    apply();
    requestAnimationFrame(apply);
    _clearWmRestoreTimers();
    _wmRestoreTimers.push(window.setTimeout(apply, 60), window.setTimeout(apply, 220));
  }

  function jumpToGuideAnchor(anchorId: string): void {
    if (!anchorId) {
      return;
    }
    mstate.wmClosingForJump = true;
    mstate.wmSavedScrollY = null;
    _clearWmRestoreTimers();
    closeAllModals({ animate: false });
    if (typeof ctx.win.closeWorldMapModal === 'function') {
      try {
        ctx.win.closeWorldMapModal();
      } catch {
        // World Map may already be closed.
      }
    }
    const curView = document.documentElement.dataset['view'] || 'guide';
    const targetView = typeof viewForAnchor === 'function' ? viewForAnchor(anchorId) : 'guide';
    if (targetView !== curView) {
      ctx.journey.setGuideView(targetView, anchorId === 'vol-ref' || anchorId === 'view-ref' ? '' : anchorId);
      return;
    }
    const isBlock =
      anchorId.startsWith('zone-') ||
      anchorId.startsWith('ch-') ||
      anchorId.startsWith('app-') ||
      anchorId.startsWith('boss-') ||
      anchorId.startsWith('enc-card-') ||
      anchorId.startsWith('static-') ||
      anchorId.startsWith('gift-') ||
      anchorId === 'vol-ref';
    ctx.scroll.scrollToAnchor(anchorId, {
      behavior: scrollBehavior(),
      centerIfSmall: !isBlock,
      flashClass: 'warp-jump-hi',
      updateHash: true,
    });
  }

  function _ensureTargetVisibleInRef(targetId: string): void {
    const clean = String(targetId || '').replace(/^#/, '');
    if (!clean) {
      return;
    }
    const el = document.getElementById(clean);
    if (clean.startsWith('mart-')) {
      if (!el || el.style.display === 'none' || el.hidden) {
        const q = document.getElementById('mart-q');
        if (isHtmlInputElement(q)) {
          q.value = '';
        }
        const allBtn = document.querySelector<HTMLElement>('#app-econ [data-mcat="all"]');
        if (allBtn) {
          ctx.preferences.setMartCat(allBtn, 'all');
        } else {
          ctx.prefsState.martCat = 'all';
          ctx.preferences.filterMarts(true);
        }
      }
    } else if (clean.startsWith('leg-')) {
      if (!el || el.style.display === 'none' || el.hidden) {
        const q = document.getElementById('leg-q');
        if (isHtmlInputElement(q)) {
          q.value = '';
        }
        const allBtn = document.querySelector<HTMLElement>('#app-legends [data-lcat="all"]');
        if (allBtn) {
          ctx.preferences.setLegendCat(allBtn, 'all');
        } else {
          ctx.prefsState.legCat = 'all';
          ctx.preferences.filterLegends(true);
        }
      }
    } else if (clean.startsWith('trade-')) {
      if (!el || el.style.display === 'none' || el.hidden) {
        const q = document.getElementById('tr-q');
        if (isHtmlInputElement(q)) {
          q.value = '';
        }
        const allBtn = document.querySelector<HTMLElement>('#app-trades [data-tcat="all"]');
        if (allBtn) {
          ctx.preferences.setTradeCat(allBtn, 'all');
        } else {
          ctx.prefsState.trCat = 'all';
          ctx.preferences.filterTrades(true);
        }
      }
    } else if (clean.startsWith('ki-')) {
      if (!el || el.style.display === 'none' || el.hidden) {
        const q = document.getElementById('ki-q');
        if (isHtmlInputElement(q)) {
          q.value = '';
        }
        const allBtn = document.querySelector<HTMLElement>('#app-megastones [data-kcat="all"]');
        if (allBtn) {
          ctx.preferences.setKeyItemCat(allBtn, 'all');
        } else {
          ctx.prefsState.kiCat = 'all';
          ctx.preferences.filterKeyItems(true);
        }
      }
    } else if (clean.startsWith('tm-') || clean.startsWith('hm-')) {
      if (!el || el.style.display === 'none' || el.hidden) {
        const inp = document.querySelector<HTMLInputElement>('#app-tms .filter-bar input');
        if (inp?.value) {
          inp.value = '';
          ctx.preferences.filterTable(inp, 'tm-tbl', true);
        }
      }
    } else if (clean.startsWith('mv-')) {
      if (!el || el.style.display === 'none' || el.hidden) {
        const q = document.getElementById('mv-q');
        if (isHtmlInputElement(q)) {
          q.value = '';
        }
        const allBtn = document.querySelector<HTMLElement>('#app-moves [data-mvcat="all"]');
        if (allBtn) {
          ctx.preferences.setMoveCat(allBtn, 'all');
        } else {
          ctx.prefsState.mvCat = 'all';
          ctx.preferences.filterMoves(true);
        }
      }
    } else if (clean.startsWith('wh-')) {
      if (!el || el.style.display === 'none' || el.hidden) {
        const inp = document.querySelector<HTMLInputElement>('#app-wild-held .rp-search');
        if (inp?.value) {
          inp.value = '';
          ctx.win.filterWildHeld?.('');
        }
      }
    }
  }

  function boot(): void {
    window.addEventListener(
      'resize',
      () => {
        if (_scrollEdgeResizeTimer) {
          clearTimeout(_scrollEdgeResizeTimer);
        }
        _scrollEdgeResizeTimer = window.setTimeout(() => {
          _scrollEdgeResizeTimer = 0;
          if (_scrollEdgeResizeRaf) {
            return;
          }
          _scrollEdgeResizeRaf = requestAnimationFrame(() => {
            _scrollEdgeResizeRaf = 0;
            const gm = document.querySelector('#guide-modal');
            if (isModalOpen(gm)) {
              ctx.modalDex.balanceDexSheetCols();
            }
            syncScrollEdgeFades(document);
          });
        }, 100);
      },
      { passive: true },
    );
    syncScrollEdgeFades(document);
    requestAnimationFrame(() => {
      syncScrollEdgeFades(document);
    });

    window.addEventListener(
      'scroll',
      () => {
        if (!appState.mapOpen && !_wmModalWasPresent) {
          _wmLastSafeScrollY = window.scrollY || window.pageYOffset || 0;
        }
      },
      { passive: true },
    );
    ['wheel', 'touchstart', 'pointerdown'].forEach((ev) => {
      window.addEventListener(ev, _clearWmRestoreTimers, { passive: true });
    });

    if (typeof MutationObserver !== 'undefined' && document.body) {
      const _wmScrollObs = new MutationObserver(() => {
        const present = Boolean(document.querySelector('.wm-modal:not(.wm-page), .wm-backdrop'));
        if (present && !_wmModalWasPresent) {
          _wmModalWasPresent = true;
          mstate.wmClosingForJump = false;
          _clearWmRestoreTimers();
          if (mstate.wmSavedScrollY === null) {
            mstate.wmSavedScrollY = _wmLastSafeScrollY;
          }
        } else if (!present && _wmModalWasPresent) {
          _wmModalWasPresent = false;
          _restoreWmScroll();
        }
      });
      _wmScrollObs.observe(document.body, { childList: true, subtree: true });
    }
  }

  return {
    cancelPendingModal,
    observePendingModal,
    prepareModal,
    discardEncounter,
    prepareEncounter,
    showGuideModal: _showGuideModal,
    closeGuideModal,
    closeAllModals,
    guideModalBack,
    updateOneScrollEdge: _updateOneScrollEdge,
    syncScrollEdgeFades,
    jumpToGuideAnchor,
    ensureTargetVisibleInRef: _ensureTargetVisibleInRef,
    boot,
  };
}
