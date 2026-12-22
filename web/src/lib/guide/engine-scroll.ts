import { upgradeEncounterMoves } from './engine-encounter-moves';
import { flushSync } from 'svelte';
import { actOneTargetForAnchor } from '../act-one-index';
import { revealTrainer } from './filters';
import { Effect } from 'effect';
import { resolveAnchorScrollBehavior, scrollBehavior } from '../guide-motion';
import { optional } from '../tasks';
import { isElement, isHtmlElement } from '../dom-guards';
import { isSpritePackReady, replaceUiEmojis, replaceUiEmojisInNode } from '../assets';
import {
  coreReady,
  trMonsReady,
  ensureCoreLoaded,
  ensureTrMonsLoaded,
  ensureIdMapLoaded,
  getIdMapSync,
  getCachedSectionChunkSync,
  fetchSectionChunk,
  prefetchSectionChunk,
  prefetchBlockPack,
} from '../data';
import {
  computeRetryDelayMs,
  scrollSettleDelayMs,
  shouldEnterFastScroll,
  shouldExitFastScroll,
  shouldFlushOnScrollProgress,
} from '../lazy-recovery';
import { appState } from '../state.svelte';
import { addGrottoLinks } from '../where-map';
import { resolveRefPageId, resolveToolPageId } from '../page-routes';
import { writeRoute } from '../router';
import { syncMachineDirectory } from '../components/guide/machine-directory';
import { buildSectionSkeletonHtml } from '../guide-skeletons';
import { STICKY_SCROLL_GAP as _STICKY_SCROLL_GAP, STK_CARD_HDR_SEL as _STK_CARD_HDR_SEL } from '../sticky-scroll';
import { loadGiftCards } from '../vol3-gifts';
import { warmChapterArt } from './chapter-art';
import { setPlaybookPlanExpanded } from './editorial-bosses';
import { _syncTrkRoot } from './engine-tracker';
import {
  ANCHOR_HOLD_MS,
  BLOCK_MARGIN,
  READING_MARGIN,
  SECTION_MARGIN,
  VIEW_ROOT_ID,
  isHtmlDetailsElement,
  lookupGuideHeights,
} from './engine-context';
import type {
  GuideEngineContext,
  HydrateOpts,
  ScrollAnchorOpts,
  ScrollController,
  StickyCardHeader,
  VBlockPack,
} from './engine-context';
import {
  _anyOverlayOpen,
  _clearCachedIndexAndReload,
  _computeAnchorY,
  _findFollowingAnchor,
  _isEditableTarget,
  _pageMaxScrollY,
  getDiffMult,
  getJourneyHeight,
  getNavBarHeight,
  getRibbonHeight,
  getScrollBottomPad,
  getStickyHeaderOffset,
  getTopbarHeight,
  initTypeChart,
  viewForAnchor,
} from './engine-renderers';

// Showing a chapter styles and lays out every mounted card, most of them far below
// the screen. Leave those out of the first paint, then restore one per frame.
function deferCards(chapter: HTMLElement): HTMLElement[] {
  const cards = [...chapter.querySelectorAll<HTMLElement>(':scope > :not(:first-child), .vblock > *')].filter(
    (card) => !card.style.display && !card.matches('.vblock') && !card.querySelector('.vblock'),
  );
  for (const card of cards) {
    card.style.setProperty('display', 'none', 'important');
  }
  return cards;
}

const nextTask = (): Promise<void> =>
  new Promise((resolve) => {
    setTimeout(resolve);
  });

async function waitForOpening(work: ReadonlyArray<Promise<unknown> | null>): Promise<void> {
  await Promise.race([
    Promise.allSettled(work),
    new Promise((resolve) => {
      setTimeout(resolve, 250);
    }),
  ]);
}

const decodeOpeningArt = (images: readonly HTMLImageElement[]): Promise<void> =>
  waitForOpening(images.map((img) => img.decode()));

function _isSafariBrowser(): boolean {
  return document.documentElement.dataset['safari'] === '1';
}

function _getGuideChapters(): HTMLElement[] {
  return [...document.querySelectorAll<HTMLElement>('#view-guide > section.chapter')];
}

function _getTargetGuideChapterIndex(chapters: readonly HTMLElement[], target: 'top' | 'end' | Element): number | null {
  if (target === 'top') {
    return 0;
  }
  if (target === 'end' || target.id === 'guide-end') {
    return chapters.length;
  }
  const chapterEl = target.closest<HTMLElement>('#view-guide > section.chapter');
  if (chapterEl) {
    const idx = chapters.indexOf(chapterEl);
    if (idx >= 0) {
      return idx + 1;
    }
  }
  const guide = document.getElementById('view-guide');
  if (guide && (target === guide || guide.contains(target))) {
    return 0;
  }
  return null;
}

export function createScrollController(ctx: GuideEngineContext): ScrollController {
  const state = ctx.scrollState;
  function _finishBootHashReveal(): void {
    const wasBoot = state.isBootHydrating || document.documentElement.dataset['bootHash'] === '1';
    state.isBootHydrating = false;
    if (!wasBoot) {
      return;
    }
    syncHeaderOffsetVar();
    if (typeof ctx.modalShell.syncScrollEdgeFades === 'function') {
      ctx.modalShell.syncScrollEdgeFades(document);
    }
    if (typeof ctx.win._refreshJourneyBar === 'function') {
      ctx.win._refreshJourneyBar(true);
    }
    delete document.documentElement.dataset['pendingProgress'];
    delete document.documentElement.dataset['bootFill'];
    delete document.documentElement.dataset['bootSection'];
    // Start hold timers on the first painted frame after reveal so slow initial
    // layout/paint never consumes the hold window before Frame 0 lands.
    const bootAnchor = state.activeAnchor?.isBoot ? state.activeAnchor : null;
    const root = document.documentElement;
    delete root.dataset['bootHash'];
    document.querySelector('#chapter-loading')?.remove();
    requestAnimationFrame(() => {
      if (bootAnchor && state.activeAnchor === bootAnchor) {
        bootAnchor.until = performance.now() + ANCHOR_HOLD_MS;
      }
      if (root.classList.contains('[overflow-anchor:none]')) {
        setTimeout(() => root.classList.remove('[overflow-anchor:none]'), ANCHOR_HOLD_MS);
      }
      ctx.virtualizer.flushVisibleLazy();
      requestAnimationFrame(() => {
        document.documentElement.classList.remove('no-trans');
      });
    });
  }
  function _shouldDeferAbove(rectBottom: number, anchorCutoff: number): boolean {
    if (rectBottom > anchorCutoff) {
      return false;
    }
    // A measured slot can differ from the final card by a fraction of a
    // pixel. Keep preceding slots reserved during a deep-link landing until
    // the reader scrolls or interacts (which cancels state.activeAnchor).
    if (state.activeAnchor?.isBoot && state.activeAnchor.token === state.anchorJumpToken) {
      return true;
    }
    if (
      appState.view === 'guide' &&
      !state.isAnchorScrolling &&
      !state.isBootHydrating &&
      !state.activeAnchor?.painting
    ) {
      return state.scrollDir > 0 && state.isFastScrolling;
    }
    return state.scrollDir >= 0 || state.isFastScrolling;
  }

  function _setFastScrolling(val: boolean): void {
    const next = Boolean(val);
    if (state.isFastScrolling === next) {
      return;
    }
    state.isFastScrolling = next;
    document.documentElement.classList.toggle('is-fast-scrolling', next);
  }

  /** Min drift (px) before an anchor re-pin is allowed  -  avoids post-arrival micro-jumps. */
  const ANCHOR_PIN_EPS = 12;
  /** Larger drift from late image/vblock height changes that still warrants one correction. */
  const ANCHOR_CORRECT_EPS = 48;

  function _pinActiveAnchor(): boolean {
    const aa = state.activeAnchor;
    if (state.isAnchorScrolling) {
      return false;
    }
    if (!aa || aa.token !== state.anchorJumpToken || performance.now() > aa.until) {
      state.activeAnchor = null;
      return false;
    }
    if (!aa.el || !document.body.contains(aa.el)) {
      return false;
    }
    const desiredY = _computeAnchorY(aa.el, aa.opts);
    const curY = window.scrollY || window.pageYOffset || 0;
    if (Math.abs(desiredY - curY) >= ANCHOR_PIN_EPS) {
      window.scrollTo({ top: desiredY, behavior: 'instant' });
      state.lastScrollY = window.scrollY || window.pageYOffset || desiredY;
      state.lastScrollTs = performance.now();
      return true;
    }
    return false;
  }

  /** Mount the target's vblock (and nearby predecessors) so the first scrollY is already final. */
  function _stabilizeAnchorTarget(el: Element | null): Element | null {
    if (!el || !el.isConnected) {
      return el;
    }
    const host = el.closest('section.chapter, section.appendix');
    const homeVb = el.closest<HTMLElement>('.vblock');
    if (homeVb && homeVb.dataset['vbMounted'] !== '1') {
      void ctx.virtualizer.mountVBlock(homeVb, { skipAnchor: true, force: true });
    }
    if (host && homeVb) {
      const ahead: HTMLElement[] = [];
      for (const block of host.querySelectorAll<HTMLElement>('.vblock')) {
        if (block === homeVb) {
          break;
        }
        if (block.dataset['vbMounted'] !== '1') {
          ahead.push(block);
        }
      }
      // Warm the two blocks immediately above the target  -  enough to stop the post-land shove.
      for (const block of ahead.slice(-2)) {
        void ctx.virtualizer.mountVBlock(block, { skipAnchor: true, force: true });
      }
    }
    ctx.virtualizer.hydrateImgsNow(
      el.closest('.route-spread, .boss-spread, .mb-card, .gift-page, .sd-card, .trm-hero') || el,
    );
    return document.body.contains(el) ? el : document.getElementById(el.id) || el;
  }

  /** Return a corrected scrollY only when the target is clipped or badly drifted. */
  function _anchorCorrectionY(el: Element | null, opts?: ScrollAnchorOpts): number | null {
    if (!el || !el.isConnected) {
      return null;
    }
    const hdr = getStickyHeaderOffset(el);
    const r = el.getBoundingClientRect();
    const curY = window.scrollY || window.pageYOffset || 0;
    const desiredY = _computeAnchorY(el, opts);
    if (r.top < hdr - 8) {
      return desiredY;
    }
    if (Math.abs(desiredY - curY) > ANCHOR_CORRECT_EPS) {
      return desiredY;
    }
    return null;
  }

  function skippingWindow(): boolean {
    return (
      state.isFastScrolling &&
      appState.view === 'guide' &&
      Math.abs(state.lastScrollDelta) >= Math.min(blockMargin, innerHeight)
    );
  }

  function _trackScrollVelocity(): void {
    const now = performance.now();
    const y = window.scrollY || window.pageYOffset || 0;
    const dySigned = y - state.lastScrollY;
    const dy = Math.abs(dySigned);
    const wasSkipping = skippingWindow();
    state.lastScrollDelta = dySigned;
    if (wasSkipping && !skippingWindow()) {
      ctx.virtualizer.scheduleMountDrain();
    }
    const dt = now - state.lastScrollTs;
    const prevDir = state.scrollDir;
    const wasFast = state.isFastScrolling;
    // A browser hash jump can scroll to the top while its new block is still loading.
    // Only cancel the boot landing if it still owns the current navigation.
    if (
      dy > 2 &&
      state.activeAnchor?.isBoot &&
      state.activeAnchor.token === state.anchorJumpToken &&
      !state.isBootHydrating &&
      !state.isAnchorScrolling
    ) {
      _cancelAnchorAdjust();
    }
    if (dySigned > 2) {
      state.scrollDir = 1;
    } else if (dySigned < -2) {
      state.scrollDir = -1;
    }
    if (
      (prevDir !== state.scrollDir || (state.scrollVelocity === 0 && dy > 2)) &&
      !state.activeAnchor &&
      appState.view === 'guide' &&
      !state.isBootHydrating &&
      !state.isAnchorScrolling
    ) {
      // A slot already inside the observer margin gets no new entry on reversal.
      for (const chapter of document.querySelectorAll<HTMLElement>('#view-guide > .chapter')) {
        if (state.guidePages && !chapter.hasAttribute('data-page-active')) {
          continue;
        }
        const r = chapter.getBoundingClientRect();
        if (r.bottom < -blockMargin) {
          continue;
        }
        if (r.top > innerHeight + blockMargin) {
          break;
        }
        if (chapter.classList.contains('lazy-sec')) {
          ctx.virtualizer.enqueueSectionHydrate(chapter);
        } else {
          for (const slot of state.chapterSlots.get(chapter) ?? []) {
            ctx.virtualizer.enqueueVBlockMount(slot);
          }
        }
      }
    }
    let vel = state.scrollVelocity;
    if (state.lastScrollTs > 0 && dt > 0 && dt < 240) {
      vel = (dy / dt) * 1000; // Px/sec
      state.scrollVelocity = vel;
    }
    if (shouldEnterFastScroll(vel, dy)) {
      state.scrollVelocity = Math.max(state.scrollVelocity, vel, 16_000);
      _setFastScrolling(true);
    } else if (state.isFastScrolling && shouldExitFastScroll(vel)) {
      _setFastScrolling(false);
      ctx.virtualizer.scheduleFlushVisibleLazy();
      _schedStickyCardTitles();
      ctx.virtualizer.scheduleMountDrain();
    }
    // Guide observers already track each slot and sprite. Reserve a full
    // recovery sweep for settle instead of forcing layout every 400px.
    if (
      appState.view !== 'guide' &&
      shouldFlushOnScrollProgress(y, state.lastFlushScrollY, prevDir, state.scrollDir, state.isFastScrolling)
    ) {
      ctx.virtualizer.scheduleFlushVisibleLazy();
    }
    state.lastScrollY = y;
    state.lastScrollTs = now;
    if (state.scrollSettleTimer) {
      clearTimeout(state.scrollSettleTimer);
    }
    // A scroll event precedes layout and intersection delivery. A jump can
    // cross the entire preload margin between two frames, in either direction.
    state.viewportRevision++;
    const prepared = state.preparedScrollY === y;
    state.preparedScrollY = null;
    if (
      !prepared &&
      (state.viewportLoading || dy >= Math.min(480, innerHeight / 2)) &&
      !state.isBootHydrating &&
      !state.isAnchorScrolling &&
      appState.view === 'guide'
    ) {
      ctx.virtualizer.coverCurrentViewport();
    }
    const settleMs = scrollSettleDelayMs(wasFast || state.isFastScrolling);
    state.scrollSettleTimer = window.setTimeout(() => {
      state.wheelOrigin = null;
      ctx.virtualizer.coverCurrentViewport();
      ctx.virtualizer.schedEvictVBlocks();
      state.scrollVelocity = 0;
      _setFastScrolling(false);
      // Always run a lightweight visible sweep on scroll settle so edge-triggered
      // IntersectionObserver skips (e.g. upward scroll into a deferred/evicted block)
      // Can never leave a visible skeleton stuck on screen.
      ctx.virtualizer.scheduleFlushVisibleLazy();
      _schedStickyCardTitles();
      ctx.virtualizer.scheduleMountDrain();
      if (ctx.win._refreshJourneyBar) {
        ctx.win._refreshJourneyBar();
      }
    }, settleMs);
  }

  let _stkCardRaf = 0;
  const _stkHdrCache = new WeakMap<Element, StickyCardHeader[]>();
  const blockMargin = BLOCK_MARGIN;
  const _stuckSet = state.stuckSet;
  function _invalidateStkCache(sec: Element | null | undefined): void {
    if (sec) {
      _stkHdrCache.delete(sec);
    }
  }
  function _getSecStkHdrs(sec: Element): StickyCardHeader[] {
    let list = _stkHdrCache.get(sec);
    if (!list) {
      list = [...sec.querySelectorAll<HTMLElement>(_STK_CARD_HDR_SEL)].map((hdr) => {
        const card = hdr.classList.contains('rs-hdr')
          ? (hdr.closest<HTMLElement>('.route-spread') ?? hdr.parentElement)
          : hdr.parentElement;
        const bigTtl =
          card && hdr.classList.contains('card-stk-hdr')
            ? card.querySelector(
                '.mp-title, .mb-title, .sd-hdr h3, .gp-banner h3, .v2-reg-title, .v2-rival-title, .v2-faction-feature h2',
              )
            : null;
        return { hdr, card, bigTtl, isCardStk: hdr.classList.contains('card-stk-hdr') };
      });
      _stkHdrCache.set(sec, list);
    }
    return list;
  }
  function syncStickyCardTitles(): void {
    const view = document.documentElement.dataset['view'] || 'guide';
    if (view !== 'guide' && view !== 'ref' && view !== 'profile') {
      if (_stuckSet.size > 0) {
        _stuckSet.forEach((hdr) => hdr.classList.remove('is-stuck', 'show-sticky-title'));
        _stuckSet.clear();
      }
      return;
    }
    const tbH = state.lastTopbarH > 0 ? state.lastTopbarH : getTopbarHeight();
    const vh = window.innerHeight || 900;
    const rootId = VIEW_ROOT_ID[view] || 'view-guide';
    const root = document.getElementById(rootId) || document;
    // The walkthrough owns its chapter shells for the lifetime of the view.
    // Its direct children stay stable while thousands of descendants change.
    const containers =
      view === 'guide' && root !== document
        ? root.children
        : root.querySelectorAll(':scope > section, section.chapter, section.appendix');
    const scopes: ArrayLike<Element> = containers.length > 0 ? containers : isElement(root) ? [root] : [];

    // Phase 1: Pure DOM layout reads (zero writes  -  eliminates forced synchronous reflow thrashing!)
    const nextStuck = new Map<HTMLElement, boolean>();
    for (let si = 0; si < scopes.length; si++) {
      const sec = scopes[si];
      if (!sec || sec.classList?.contains('lazy-sec')) {
        continue;
      }
      const sr = sec.getBoundingClientRect();
      // Guide sections are in document order. Only the section crossing
      // the docking line can own a stuck header.
      if (view === 'guide' && sr.top > tbH + 2) {
        break;
      }
      if (sr.height === 0 || sr.bottom <= tbH || sr.top >= vh + 120) {
        continue;
      }
      const items = _getSecStkHdrs(sec);
      for (let i = 0; i < items.length; i++) {
        const it = items[i];
        if (!it || !it.card) {
          continue;
        }
        const cr = it.card.getBoundingClientRect();
        if (cr.height === 0 || cr.bottom <= tbH || cr.top >= tbH + 2) {
          continue;
        }
        const hr = it.hdr.getBoundingClientRect();
        // The glass starts as soon as the bar docks. Swap the text only
        // after the large title scrolls behind it, including on reverse scroll.
        if (hr.top <= tbH + 2 && hr.bottom > tbH && cr.top < hr.top) {
          // A small dead band prevents fractional scroll bounce from repeatedly
          // reversing the transition while the large title crosses the glass.
          const threshold = it.hdr.classList.contains('show-sticky-title') ? 8 : 2;
          const compact =
            it.isCardStk && (!it.bigTtl || it.bigTtl.getBoundingClientRect().bottom <= hr.bottom + threshold);
          nextStuck.set(it.hdr, compact);
        }
      }
    }

    // Phase 2: Pure DOM writes (only touch elements whose stuck state actually changed!)
    _stuckSet.forEach((hdr) => {
      if (!nextStuck.has(hdr)) {
        hdr.classList.remove('is-stuck', 'show-sticky-title');
        _stuckSet.delete(hdr);
      }
    });
    nextStuck.forEach((compact, hdr) => {
      hdr.classList.toggle('show-sticky-title', compact);
      if (!_stuckSet.has(hdr)) {
        // The exported battle card carries its section accent on its border.
        if (hdr.classList.contains('sd-topbar') && hdr.parentElement?.style.borderColor) {
          hdr.style.setProperty('--section-accent', hdr.parentElement.style.borderColor);
        }
        hdr.classList.add('is-stuck');
        _stuckSet.add(hdr);
      }
    });
  }
  function _schedStickyCardTitles(): void {
    // The sticky bar remains visible during flings. Keep it on the scroll
    // frame even when the heavier chapter mounting work is deferred.
    if (_stkCardRaf) {
      return;
    }
    _stkCardRaf = requestAnimationFrame(() => {
      _stkCardRaf = 0;
      syncStickyCardTitles();
    });
  }
  let _lastNavH = -1;
  let _lastQxH = -1;
  let _lastJourneyH = -1;

  let _lastBotPad = -1;
  let _hdrOffsetRaf = 0;
  function syncHeaderOffsetVar(): void {
    if (_hdrOffsetRaf) {
      cancelAnimationFrame(_hdrOffsetRaf);
      _hdrOffsetRaf = 0;
    }
    const navH = getNavBarHeight();
    const qxH = getRibbonHeight();
    const journeyH = getJourneyHeight();
    const hdrEl = document.querySelector('#site-header');
    const hdrH = hdrEl ? Math.floor(hdrEl.getBoundingClientRect().height) : 0;
    const tbH = hdrH > 0 ? hdrH : navH + qxH + journeyH;
    const botPad = getScrollBottomPad();
    if (navH !== _lastNavH) {
      _lastNavH = navH;
      document.documentElement.style.setProperty('--ctx.nav-h', `${navH}px`);
    }
    if (qxH !== _lastQxH) {
      _lastQxH = qxH;
      document.documentElement.style.setProperty('--qx-h', `${qxH}px`);
    }
    if (journeyH !== _lastJourneyH) {
      _lastJourneyH = journeyH;
      document.documentElement.style.setProperty('--journey-h', `${journeyH}px`);
    }
    if (tbH !== state.lastTopbarH) {
      state.lastTopbarH = tbH;
      document.documentElement.style.setProperty('--topbar-h', `${tbH}px`);
      document.documentElement.style.setProperty('--hdr-offset', `${tbH + _STICKY_SCROLL_GAP}px`);
    }
    if (botPad !== _lastBotPad) {
      _lastBotPad = botPad;
      document.documentElement.style.setProperty('--scroll-bot-pad', `${botPad}px`);
    }
    _schedStickyCardTitles();
  }
  function scheduleHeaderOffsetSync(): void {
    if (_hdrOffsetRaf) {
      return;
    }
    _hdrOffsetRaf = requestAnimationFrame(() => {
      _hdrOffsetRaf = 0;
      syncHeaderOffsetVar();
    });
  }
  syncHeaderOffsetVar();

  const _hdrObserver = 'ResizeObserver' in window ? new ResizeObserver(scheduleHeaderOffsetSync) : null;
  function _attachHdrObserver(): void {
    if (!_hdrObserver) {
      return;
    }
    _hdrObserver.disconnect();
    const shEl = document.getElementById('site-header');
    const tbEl = document.getElementById('guide-topbar') || document.querySelector('.topbar');
    const qxEl = document.querySelector('.qx-ribbon');
    const jdEl = document.getElementById('journey-dock');
    if (shEl) {
      _hdrObserver.observe(shEl);
    }
    if (qxEl) {
      _hdrObserver.observe(qxEl);
    }
    if (jdEl) {
      _hdrObserver.observe(jdEl);
    }
    if (tbEl) {
      _hdrObserver.observe(tbEl);
    }
  }

  function _cancelAnchorAdjust(): void {
    // Do not cancel the only pending landing while the page is still hidden.
    if (state.isBootHydrating) {
      return;
    }
    releaseChapters();
    state.anchorJumpToken++;
    state.activeAnchor = null;
    state.deepLinkPinUntil = 0;
    state.deepLinkPinnedVb = null;
    document.documentElement.classList.remove('[overflow-anchor:none]');
    if (state.isAnchorScrolling) {
      state.isAnchorScrolling = false;
      requestAnimationFrame(ctx.virtualizer.flushVisibleLazy);
    }
  }
  ['wheel', 'touchstart', 'touchmove', 'pointerdown', 'mousedown'].forEach((ev) => {
    window.addEventListener(ev, _cancelAnchorAdjust, { passive: true });
  });

  function jumpToPageEnd(): void {
    state.stopEndPin?.();
    state.stopEndPin = null;
    const token = ++state.endPinToken;
    _cancelAnchorAdjust();
    const view = document.documentElement.dataset['view'] || 'guide';
    const root = document.getElementById(view === 'ref' ? 'view-ref' : 'view-guide') || document;
    const secs = [...root.querySelectorAll<HTMLElement>('section.lazy-sec')].filter((s) => {
      const r = s.getBoundingClientRect();
      return r.width > 0 || r.height > 0;
    });
    const tail = secs.slice(-2);
    tail.forEach((s) => {
      hydrateSection(s, { skipAnchor: true, force: true }).catch(() => {});
    });
    const pin = () => {
      if (token !== state.endPinToken) {
        return;
      }
      const y = _pageMaxScrollY();
      if (Math.abs((window.scrollY || 0) - y) >= 1) {
        window.scrollTo({ top: y, behavior: 'instant' });
      }
      state.lastScrollY = window.scrollY || y;
      state.lastScrollTs = performance.now();
    };
    pin();
    // Mount the last virtual blocks of the tail section so their real heights replace the skeleton estimates
    const last = tail.at(-1);
    if (last) {
      const vbs = last.querySelectorAll<HTMLElement>('.vblock[data-vb]');
      for (let i = Math.max(0, vbs.length - 2); i < vbs.length; i++) {
        void ctx.virtualizer.mountVBlock(vbs[i], { skipAnchor: true, force: true });
      }
    }
    let lastH = -1;
    let stableSince = performance.now();
    const deadline = performance.now() + 6000;
    const stop = () => {
      if (state.stopEndPin === stop) {
        state.stopEndPin = null;
      }
      if (token === state.endPinToken) {
        state.endPinToken++;
      }
      ['wheel', 'touchstart', 'pointerdown'].forEach((ev) => {
        window.removeEventListener(ev, stop);
      });
      window.removeEventListener('keydown', onKey, true);
    };
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key !== 'End') {
        stop();
      }
    };
    state.stopEndPin = stop;
    ['wheel', 'touchstart', 'pointerdown'].forEach((ev) => {
      window.addEventListener(ev, stop, { passive: true });
    });
    window.addEventListener('keydown', onKey, true);
    const tick = () => {
      if (token !== state.endPinToken) {
        return;
      }
      const now = performance.now();
      const h = (document.scrollingElement || document.documentElement).scrollHeight;
      if (h !== lastH) {
        lastH = h;
        stableSince = now;
      }
      pin();
      if (now > deadline || now - stableSince > 900) {
        stop();
        return;
      }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }

  function _finishHydrateSection(
    sec: HTMLElement,
    frag: DocumentFragment,
    blocks: string[],
    packs: VBlockPack[],
    opts?: HydrateOpts,
  ): boolean | Promise<boolean> {
    if (!coreReady && frag.querySelector('[data-gym-layout]')) {
      return ensureCoreLoaded().then(() => {
        if (!sec.classList.contains('lazy-sec')) {
          return false;
        }
        if (opts?.current && !opts.current() && !sec.hasAttribute('data-page-active')) {
          delete sec.dataset['chunkLoading'];
          sec.removeAttribute('aria-busy');
          return false;
        }
        return _finishHydrateSection(sec, frag, blocks, packs, opts);
      });
    }
    // Finish all off-DOM fragment work before removing the skeleton so a
    // prehydration failure never leaves the chapter blank without a retry UI.
    replaceUiEmojisInNode(frag);
    ctx.virtualizer.prehydrateFragment(frag);
    if (sec.id === 'app-grottos') {
      addGrottoLinks(frag);
    }
    // Chapter summaries and end-of-chapter teams live outside the card
    // slots. Resolve their local sprites before the first visible frame.
    if (state.guideMaps?.[sec.id] && isSpritePackReady()) {
      ctx.virtualizer.hydrateImgsNow(frag);
    } else if (opts?.intent || opts?.milestone || opts?.viewport) {
      frag.querySelectorAll<HTMLImageElement>('img[data-item]').forEach(ctx.virtualizer.hydrateImgEl);
    }
    // The build measures the fully laid out chapter at both breakpoints.
    // Look up by stable section ID (with hash-stripped fallback) so chunk rebuilds never miss.
    const sizes = lookupGuideHeights(sec);
    if (sizes) {
      for (const slot of frag.querySelectorAll<HTMLElement>('.vblock[data-vb]')) {
        const index = Number(slot.dataset['vb']) + 1;
        const desktopH = sizes[0]?.[index];
        const mobileH = sizes[1]?.[index];
        if (desktopH && mobileH) {
          slot.style.setProperty('--vb-desktop', `${desktopH}px`);
          slot.style.setProperty('--vb-mobile', `${mobileH}px`);
          slot.style.minHeight = 'var(--vb-size)';
        }
      }
    }
    const skipAnchor = state.suppressAboveAnchor || opts?.skipAnchor;
    const rectBefore = opts?.viewport && skipAnchor ? null : sec.getBoundingClientRect();
    const anchorCutoff = rectBefore ? getTopbarHeight() : 0;
    const strictlyAbove = !skipAnchor && rectBefore && rectBefore.bottom <= anchorCutoff;
    let anchorEl: Element | null = null;
    let prevAnchorTop: number | null = null;
    if (strictlyAbove) {
      let cand = sec.nextElementSibling;
      while (cand?.getBoundingClientRect().height === 0) {
        cand = cand.nextElementSibling;
      }
      if (cand) {
        anchorEl = cand;
        prevAnchorTop = cand.getBoundingClientRect().top;
      }
    }
    const skel = sec.querySelector(':scope > .sec-skel');
    if (skel) {
      ctx.virtualizer.unobserveSkeleton(skel);
      skel.remove();
    }
    const loader = sec.querySelector(':scope > .sec-chunk-loading');
    if (loader) {
      loader.remove();
    }
    sec.removeAttribute('aria-busy');
    if (sec.id) {
      if (Array.isArray(blocks) && blocks.length > 0) {
        state.sectionBlocks[sec.id] = [...blocks];
        if (blocks[0] && !opts?.intent) {
          ctx.virtualizer.preloadMapsInHtml(blocks[0]);
        }
        if (blocks[1] && !opts?.intent) {
          ctx.virtualizer.preloadMapsInHtml(blocks[1]);
        }
      }
      if (Array.isArray(packs) && packs.length > 0) {
        state.sectionPacks[sec.id] = packs;
        for (let pi = 0; pi < packs.length; pi++) {
          const pk = packs[pi];
          if (pk) {
            state.packUrlToMeta[pk.url] = { secId: sec.id, start: pk.start, count: pk.count };
          }
        }
      }
    }
    sec.append(frag);
    state.guidePages?.divide(sec);
    sec.classList.remove('lazy-sec');
    ctx.atlas.upgradeEditorialSpreads(sec);
    upgradeEncounterMoves(sec);
    ctx.virtualizer.unobserveViewport(sec);
    if (_secObs) {
      _secObs.unobserve(sec);
    }
    delete sec.dataset['chunk'];
    delete sec.dataset['chunkLoading'];
    delete sec.dataset['chunkRetry'];
    const prevSecTimer = state.secRetryTimers.get(sec);
    if (prevSecTimer) {
      clearTimeout(prevSecTimer);
      state.secRetryTimers.delete(sec);
    }
    _invalidateStkCache(sec);
    if (sec.id === 'type-chart-sec') {
      initTypeChart();
    }
    if (sec.id === 'app-tms') {
      syncMachineDirectory(sec, appState.edition);
    } else if (sec.id === 'app-moves') {
      sec.querySelectorAll<HTMLElement>('#mv-tbl tbody tr').forEach((tr) => {
        if (tr.id) {
          return;
        }
        const mvEl = tr.querySelector<HTMLElement>('[data-move-link]');
        if (mvEl?.dataset['moveLink']) {
          tr.id = `mv-${mvEl.dataset['moveLink']}`;
        }
      });
    } else if (sec.id === 'app-parity-ref') {
      sec.querySelectorAll<HTMLElement>('#wh-tbody tr').forEach((tr) => {
        if (tr.id) {
          return;
        }
        const itEl = tr.querySelector<HTMLElement>('[data-item-link]');
        if (itEl?.dataset['itemLink']) {
          tr.id = `wh-${itEl.dataset['itemLink']}`;
        }
      });
    } else if (sec.id === 'ch-3') {
      const p1 = sec.querySelector('[data-cid="P1"][onclick*="app-legends"]');
      if (p1) {
        p1.setAttribute('onclick', "scrollToMapTarget('leg-494-0')");
      }
    }
    // Phase 1: Pure layout reads  -  find which .vblock slots are near viewport right now
    const vh = window.innerHeight || 900;
    const allVbs = [...sec.querySelectorAll('.vblock')];
    const htmlVbs = allVbs.filter(isHtmlElement);
    state.chapterSlots.set(sec, htmlVbs);
    if (state.guideMaps?.[sec.id]) {
      for (const slot of htmlVbs) {
        ctx.virtualizer.observePreparation(slot);
      }
    }
    // One input event can cross multiple viewports. Prepare the first
    // incoming block in the same batch as its chapter shell.
    const lead =
      state.isFastScrolling && rectBefore && rectBefore.top >= vh && !opts?.force
        ? Math.min(7200, Math.max(0, state.lastScrollDelta))
        : 0;
    const vbToMount: HTMLElement[] = [];
    const vbNearSkel: HTMLElement[] = [];
    for (const vb of opts?.viewport ? [] : htmlVbs) {
      const vr = vb.getBoundingClientRect();
      if (state.isFastScrolling && !opts?.force && (vr.top >= vh + lead || vr.bottom <= anchorCutoff)) {
        if (vr.top < vh + 1800 && vr.bottom > 0) {
          ctx.virtualizer.prefetchVBlockPack(vb);
        }
        continue;
      }
      if ((vr.width > 0 || vr.height > 0) && vr.top < vh + Math.max(1800, lead) && vr.bottom > -800) {
        vbToMount.push(vb);
      } else if ((vr.width > 0 || vr.height > 0) && vr.top < vh + 2800 && vr.bottom > -2800) {
        vbNearSkel.push(vb);
      }
    }
    // Phase 2: Pure DOM writes  -  mount on-screen head immediately on forced jumps, otherwise stream via budget queue!
    const isImmediate = !opts?.viewport && Boolean(opts && (opts.force || opts.skipAnchor));
    if (isImmediate && vbToMount.length === 0 && htmlVbs.length > 0) {
      const firstOpening = htmlVbs.find((vb) => !vb.hasAttribute('data-page-tail')) ?? htmlVbs[0];
      if (firstOpening && !firstOpening.dataset['vbMounted']) {
        vbToMount.push(firstOpening);
      }
    }
    for (let i = 0; i < vbToMount.length; i++) {
      const vb = vbToMount[i];
      if (!vb) {
        continue;
      }
      if (isImmediate || i === 0 || (lead > 0 && i === 1)) {
        void ctx.virtualizer.mountVBlock(vb, { skipAnchor: isImmediate });
      } else {
        ctx.virtualizer.populateVBlockSkeleton(vb);
        ctx.virtualizer.prefetchVBlockPack(vb);
        ctx.virtualizer.enqueueVBlockMount(vb);
      }
    }
    for (let i = 0; i < vbNearSkel.length; i++) {
      ctx.virtualizer.populateVBlockSkeleton(vbNearSkel[i]);
    }
    // Observe EVERY unmounted .vblock (including async/queued vbToMount) so none can ever be orphaned
    for (let i = 0; i < htmlVbs.length; i++) {
      const vb = htmlVbs[i];
      if (!vb || vb.dataset['vbMounted'] === '1') {
        continue;
      }
      if (isElement(vb)) {
        ctx.virtualizer.observeViewport(vb);
      }
      if (ctx.virtualizer.hasVBlockObserver()) {
        ctx.virtualizer.observeVBlock(vb);
      }
      if (ctx.virtualizer.hasSkeletonObserver() && !state.guideMaps?.[sec.id]) {
        ctx.virtualizer.observeSkeleton(vb);
      }
    }
    if (!_pinActiveAnchor() && anchorEl && prevAnchorTop !== null) {
      const residual = Math.round(anchorEl.getBoundingClientRect().top - prevAnchorTop);
      if (Math.abs(residual) > 1) {
        window.scrollBy({ top: residual, left: 0, behavior: 'instant' });
        state.lastScrollY = window.scrollY || window.pageYOffset || 0;
        state.lastScrollTs = performance.now();
      }
    }
    ctx.virtualizer.observeLazyImgs(sec);
    if (typeof ctx.preferences.applyDiffScaling === 'function') {
      if (getDiffMult() !== 0 && !trMonsReady) {
        ensureTrMonsLoaded()
          .then(() => {
            ctx.preferences.applyDiffScaling(sec);
          })
          .catch(() => {});
      } else {
        ctx.preferences.applyDiffScaling(sec);
      }
    }
    if (
      typeof ctx.preferences.applyGuideSeason === 'function' &&
      ctx.prefsState.guideSeason !== null &&
      ctx.prefsState.guideSeason !== undefined &&
      ctx.prefsState.guideSeason !== 0
    ) {
      ctx.preferences.applyGuideSeason(sec);
    }
    if (isImmediate) {
      ctx.tracker.syncTrkRoot(sec);
      if (typeof ctx.tracker.syncBadgeBars === 'function') {
        ctx.tracker.syncBadgeBars();
      }
      if (typeof ctx.modalShell.syncScrollEdgeFades === 'function') {
        ctx.modalShell.syncScrollEdgeFades(sec);
      }
      if (!state.isBootHydrating && ctx.win._refreshJourneyBar) {
        ctx.win._refreshJourneyBar();
      }
      ctx.virtualizer.schedEvictVBlocks();
    } else {
      // Defer non-critical tracker/fade layout reads to next frame
      requestAnimationFrame(() => {
        ctx.tracker.syncTrkRoot(sec);
        if (typeof ctx.tracker.syncBadgeBars === 'function') {
          ctx.tracker.syncBadgeBars();
        }
        if (typeof ctx.modalShell.syncScrollEdgeFades === 'function') {
          ctx.modalShell.syncScrollEdgeFades(sec);
        }
        if (!opts?.intent && !state.isFastScrolling && !state.isBootHydrating && ctx.win._refreshJourneyBar) {
          ctx.win._refreshJourneyBar();
        }
        ctx.virtualizer.schedEvictVBlocks();
      });
    }
    return true;
  }
  async function hydrateSection(sec: HTMLElement | null | undefined, opts?: HydrateOpts): Promise<boolean> {
    if (!sec) {
      return false;
    }
    const force = Boolean(opts && (opts.skipAnchor || opts.force));
    // Only the frame scheduler can hydrate while flinging.
    if (state.isFastScrolling && !force && !opts?.fromDrain) {
      if (sec.dataset['chunk']) {
        prefetchSectionChunk(sec.dataset['chunk']);
      }
      ctx.virtualizer.enqueueSectionHydrate(sec);
      return false;
    }
    try {
      const tpl = sec.querySelector<HTMLTemplateElement>(':scope > template.sec-tpl');
      if (tpl) {
        const frag = tpl.content.cloneNode(true) as DocumentFragment;
        const ok = await _finishHydrateSection(sec, frag, [], [], opts);
        if (ok) {
          tpl.remove();
        }
        return ok;
      }
      const chunkUrl = sec.dataset['chunk'];
      if (!chunkUrl) {
        return false;
      }
      // Zero-latency synchronous path when chunk is already prefetched in RAM!
      const cached = getCachedSectionChunkSync(chunkUrl);
      if (cached !== null) {
        const tmp = document.createElement('template');
        tmp.innerHTML = replaceUiEmojis(cached.shell || '');
        return await _finishHydrateSection(sec, tmp.content, cached.blocks || [], cached.packs || [], opts);
      }
      if (!sec.dataset['chunkLoading']) {
        sec.dataset['chunkLoading'] = '1';
        sec.setAttribute('aria-busy', 'true');
        const prevErr = sec.querySelector(':scope > .sec-chunk-loading');
        if (prevErr) {
          prevErr.remove();
        }
      }
      const payload = await fetchSectionChunk(chunkUrl);
      if (!sec.dataset['chunk']) {
        return true;
      }
      if (opts?.current && !opts.current() && !sec.hasAttribute('data-page-active')) {
        delete sec.dataset['chunkLoading'];
        sec.removeAttribute('aria-busy');
        return false;
      }
      // If the user already moved past or isn't scrolling up into this section while it was downloading,
      // Keep the payload cached in RAM and do NOT dump DOM above them (prevents Safari tile blackouts!).
      if (!force) {
        const r = sec.getBoundingClientRect();
        if (state.isFastScrolling && (r.top >= innerHeight || r.bottom < -SECTION_MARGIN)) {
          delete sec.dataset['chunkLoading'];
          sec.removeAttribute('aria-busy');
          ctx.virtualizer.enqueueSectionHydrate(sec);
          return false;
        }
        const anchorCutoff = getTopbarHeight();
        if (r.height > 0 && (r.bottom < -SECTION_MARGIN || _shouldDeferAbove(r.bottom, anchorCutoff))) {
          delete sec.dataset['chunkLoading'];
          sec.removeAttribute('aria-busy');
          if (_secObs) {
            _secObs.observe(sec);
          }
          return false;
        }
      }
      const tmp = document.createElement('template');
      tmp.innerHTML = replaceUiEmojis(payload.shell || '');
      return await _finishHydrateSection(
        sec,
        tmp.content,
        payload.blocks || [],
        payload.packs || [],
        opts || { skipAnchor: false },
      );
    } catch (error) {
      delete sec.dataset['chunkLoading'];
      sec.removeAttribute('aria-busy');
      if (opts?.current && !opts.current()) {
        return false;
      }
      const isStaleAsset = Boolean(error && typeof error === 'object' && 'isStaleAsset' in error && error.isStaleAsset);
      if (isStaleAsset) {
        if (ctx.virtualizer.triggerStaleAssetReload()) {
          throw error;
        }
      } else if (!force) {
        const attempt = Number(sec.dataset['chunkRetry'] || '0');
        const delay =
          typeof navigator === 'undefined' || navigator.onLine !== false ? computeRetryDelayMs(attempt) : null;
        if (delay !== null && sec.isConnected && sec.classList.contains('lazy-sec')) {
          sec.dataset['chunkRetry'] = String(attempt + 1);
          const prevTimer = state.secRetryTimers.get(sec);
          if (prevTimer) {
            clearTimeout(prevTimer);
          }
          const tid = window.setTimeout(() => {
            state.secRetryTimers.delete(sec);
            if (!sec.isConnected || !sec.classList.contains('lazy-sec') || sec.dataset['chunkLoading'] === '1') {
              return;
            }
            const r = sec.getBoundingClientRect();
            const vh = window.innerHeight || 900;
            if ((r.width > 0 || r.height > 0) && r.top < vh + 2600 && r.bottom > -1400) {
              hydrateSection(sec).catch(() => {});
            }
          }, delay);
          state.secRetryTimers.set(sec, tid);
          return false;
        }
      }
      let ld = sec.querySelector<HTMLButtonElement>(':scope > .sec-chunk-loading');
      if (!ld) {
        ld = document.createElement('button');
        ld.type = 'button';
        ld.className = 'sec-chunk-loading is-error';
        const skel = sec.querySelector(':scope > .sec-skel');
        if (skel) {
          sec.insertBefore(ld, skel);
        } else {
          sec.append(ld);
        }
      }
      if (isStaleAsset) {
        ld.textContent = 'Guide updated  -  tap to reload.';
        ld.onclick = () => {
          _clearCachedIndexAndReload();
        };
      } else {
        ld.textContent = 'Failed to load section  -  tap to retry.';
        ld.onclick = () => {
          ld.remove();
          delete sec.dataset['chunkRetry'];
          hydrateSection(sec, { force: true }).catch(() => {});
        };
      }
      throw error;
    }
  }
  function isHiddenChapter(section: Element): boolean {
    return Boolean(state.guidePages && section.matches('.chapter:not([data-page-active])'));
  }

  // Reserve the old chapter footprint while resolving a backward jump.
  // Its children can be measured offscreen without moving the outgoing page.
  const reservedChapters = new Map<HTMLElement, { height: string; overflow: string }>();
  function reserveChapter(
    sec: HTMLElement | null | undefined,
    reservations: Map<HTMLElement, { height: string; overflow: string }> = reservedChapters,
  ): void {
    if (!sec || reservations.has(sec) || state.isBootHydrating || appState.view !== 'guide' || isHiddenChapter(sec)) {
      return;
    }
    const rect = sec.getBoundingClientRect();
    if (rect.bottom > 0 || !rect.height || !sec.matches('section.chapter')) {
      return;
    }
    reservations.set(sec, { height: sec.style.height, overflow: sec.style.overflow });
    sec.style.height = `${rect.height}px`;
    sec.style.overflow = 'clip';
  }
  function releaseChapters(): void {
    for (const [chapter, style] of reservedChapters) {
      Object.assign(chapter.style, style);
    }
    reservedChapters.clear();
  }
  async function ensureTargetHydratedAsync(id: string, jumpToken?: number): Promise<HTMLElement | null> {
    if (!id) {
      return null;
    }
    let el = document.getElementById(id);
    if (el) {
      if (el.classList && el.classList.contains('lazy-sec')) {
        await hydrateSection(el, { skipAnchor: true, force: true });
      }
      const det = el.closest<HTMLDetailsElement>('details.rt-details');
      if (det) {
        hydrateDetails(det);
      }
      return el;
    }
    el = ensureTargetHydrated(id);
    if (el) {
      return el;
    }
    const map = await ensureIdMapLoaded();
    const loc = map[id];
    if (loc) {
      const parts = String(loc).split(':');
      const secId = parts[0] || '';
      const vbStr = parts.length > 1 ? parts[1] : null;
      const sec = secId ? document.getElementById(secId) : null;
      if (jumpToken === state.anchorJumpToken) {
        reserveChapter(sec);
      }
      if (sec && sec.classList.contains('lazy-sec')) {
        // A deep link mounts its own block below. Avoid rendering the opening
        // of a hidden chapter and fetching its neighbors on the way there.
        await hydrateSection(sec, { skipAnchor: true, force: true, viewport: vbStr !== null && isHiddenChapter(sec) });
      }
      if (sec && vbStr !== null) {
        const vb = sec.querySelector<HTMLElement>(`.vblock[data-vb="${vbStr}"]`);
        if (vb) {
          await ctx.virtualizer.mountVBlock(vb, { skipAnchor: true, force: true });
        }
      }
      el = ensureTargetHydrated(id);
      if (el) {
        return el;
      }
      // Id map still points here after a card rename/merge — land on the chapter
      // instead of leaving the Safari page strip on the cover.
      if (sec) {
        return sec;
      }
    }
    return null;
  }
  function hydrateDetails(det: Element | null | undefined): boolean {
    if (!det) {
      return false;
    }
    const tpl = det.querySelector<HTMLTemplateElement>(':scope > template.rt-tpl');
    if (!tpl) {
      return false;
    }
    const frag = tpl.content.cloneNode(true) as DocumentFragment;
    replaceUiEmojisInNode(frag);
    det.append(frag);
    tpl.remove();
    ctx.atlas.upgradeAtlasChrome(det);
    ctx.virtualizer.observeLazyImgs(det);
    ctx.tracker.syncTrkRoot(det);
    if (typeof ctx.preferences.applyDiffScaling === 'function') {
      ctx.preferences.applyDiffScaling(det);
    }
    if (typeof ctx.preferences.applyGuideSeason === 'function') {
      ctx.preferences.applyGuideSeason(det);
    }
    if (typeof ctx.modalShell.syncScrollEdgeFades === 'function') {
      ctx.modalShell.syncScrollEdgeFades(det);
    }
    return true;
  }
  function ensureTargetHydrated(id: string, milestone = false): HTMLElement | null {
    if (!id) {
      return null;
    }
    const floor = /^(vol3-(?:route|bt)-.+|v3-lm-.+)-floor-([a-z0-9_]+)$/i.exec(id);
    let el = document.getElementById(floor?.[1] ?? id);
    if (el && floor) {
      el.querySelector<HTMLButtonElement>(`[data-layer="${floor[2]}"]`)?.click();
    }
    if (el) {
      if (el.classList?.contains('lazy-sec') && !((milestone || isHiddenChapter(el)) && el.dataset['chunk'])) {
        hydrateSection(el).catch(() => {});
      }
      const det = el.closest<HTMLDetailsElement>('details.rt-details');
      if (det) {
        hydrateDetails(det);
      }
      return el;
    }
    // Check deferred section templates first
    const secTpls = document.querySelectorAll<HTMLTemplateElement>('section.lazy-sec > template.sec-tpl');
    for (const tpl of secTpls) {
      if (tpl.content.getElementById?.(id)) {
        hydrateSection(tpl.parentElement).catch(() => {});
        el = document.getElementById(id);
        if (el) {
          return el;
        }
      }
      // Also check nested route-trainer templates inside deferred chapters
      const subTpls = tpl.content.querySelectorAll<HTMLTemplateElement>('details.rt-details > template.rt-tpl');
      for (const st of subTpls) {
        if (st.content.getElementById?.(id)) {
          hydrateSection(tpl.parentElement).catch(() => {});
          const detId = st.parentElement?.id || '';
          const det = detId ? document.getElementById(detId) : null;
          if (det && isHtmlDetailsElement(det)) {
            hydrateDetails(det);
            det.open = true;
          }
          return document.getElementById(id);
        }
      }
    }
    // Check route-trainer templates inside already-hydrated chapters
    const rtTpls = document.querySelectorAll<HTMLTemplateElement>('details.rt-details > template.rt-tpl');
    for (const st of rtTpls) {
      if (st.content.getElementById?.(id)) {
        const det = st.parentElement;
        if (det && isHtmlDetailsElement(det)) {
          hydrateDetails(det);
          det.open = true;
        }
        return document.getElementById(id);
      }
    }
    return null;
  }

  // Resolve the viewport against real block heights before revealing a jump.
  // A chapter shell can expand into several blocks and change which of them
  // contains the requested fraction. Re-measure after each batch, never
  // scroll to an intermediate estimate, and try a failed slot only once.
  const prepareGuideLanding = Effect.fn('guide.prepareLanding')(function* (
    resolveY: () => number | null,
    current: () => boolean,
  ) {
    const attempted = new Set<HTMLElement>();
    const decoded = new WeakSet<HTMLImageElement>();
    const root = document.querySelector('#view-guide');
    if (!root) {
      return null;
    }
    while (current()) {
      const y = resolveY();
      if (y === null || y === undefined) {
        return null;
      }
      const top = y - window.scrollY;
      const bottom = top + window.innerHeight;
      const visibleTop = top + getTopbarHeight();
      // Mount the reading window above a seek first. Measured heights replace
      // the estimate when the virtualizer starts overscan after a long seek.
      const pending: HTMLElement[] = [];
      const nearby: HTMLElement[] = [];
      for (const section of root.querySelectorAll<HTMLElement>('section.chapter, section.lazy-sec, section.appendix')) {
        const rect = section.getBoundingClientRect();
        if (!rect.height || rect.bottom <= visibleTop || rect.top >= bottom) {
          continue;
        }
        if (section.classList.contains('lazy-sec')) {
          if (!attempted.has(section)) {
            pending.push(section);
          }
          continue;
        }
        nearby.push(section);
        for (const block of section.querySelectorAll<HTMLElement>('.vblock:not([data-vb-mounted])')) {
          if (attempted.has(block)) {
            continue;
          }
          const box = block.getBoundingClientRect();
          if (box.height && box.bottom > top - READING_MARGIN && box.top < bottom) {
            pending.push(block);
          }
        }
      }
      if (pending.length) {
        yield* Effect.forEach(
          pending,
          (slot) =>
            optional(async () => {
              if (!current()) {
                return false;
              }
              if (reservedChapters.size) {
                reserveChapter(slot.closest<HTMLElement>('section.chapter'));
              }
              attempted.add(slot);
              return slot.classList.contains('lazy-sec')
                ? hydrateSection(slot, { force: true })
                : ctx.virtualizer.mountVBlock(slot, { force: true });
            }),
          { concurrency: 4, discard: true },
        );
        // Trainer parties attach in microtasks after mount and can add thousands
        // of pixels above the target. Yield a task so the next pass measures them.
        yield* Effect.yieldNow;
        continue;
      }

      // Decode only artwork at the landing, leaving offscreen assets lazy.
      const visibleImages: HTMLImageElement[] = [];
      for (const section of nearby) {
        // Read every rect before changing any sources or loading attributes.
        for (const img of section.querySelectorAll<HTMLImageElement>('img')) {
          if (decoded.has(img)) {
            continue;
          }
          const box = img.getBoundingClientRect();
          if (box.height && box.bottom > visibleTop && box.top < bottom) {
            visibleImages.push(img);
          }
        }
      }
      const artwork: HTMLImageElement[] = [];
      for (const img of visibleImages) {
        if (img.matches('[data-map],[data-mon],[data-trspr],[data-item]')) {
          ctx.virtualizer.hydrateImgEl(img);
        }
        if (!img.currentSrc && !img.getAttribute('src')) {
          continue;
        }
        decoded.add(img);
        if (img.complete && img.naturalWidth) {
          continue;
        }
        img.loading = 'eager';
        artwork.push(img);
      }
      if (artwork.length) {
        // Intrinsic dimensions keep slow or offline artwork from blocking navigation.
        yield* Effect.forEach(artwork, (img) => optional(() => img.decode()), { concurrency: 6, discard: true }).pipe(
          Effect.timeoutOrElse({ duration: 100, orElse: () => Effect.void }),
        );
      }
      // Decoding and mounting neighboring blocks can move a proportional
      // track destination into another block. Validate the new viewport first.
      if (!current()) {
        return null;
      }
      const finalY = resolveY();
      if (finalY === y) {
        return y;
      }
    }
    return null;
  });

  let _pageNavToken = 0;

  // A hidden chapter never starts its lazy images, so they would all appear
  // after the page does. Load the opening ones first, but never hold a tap for long.
  function openingArt(id: string, opening?: Element | null): HTMLImageElement[] {
    const hero = warmChapterArt(id);
    const pending = hero ? [hero] : [];
    for (const img of [...(opening?.querySelectorAll<HTMLImageElement>('img') ?? [])].slice(0, 12)) {
      ctx.virtualizer.hydrateImgEl(img);
      if (img.getAttribute('src') && !img.complete) {
        img.loading = 'eager';
        pending.push(img);
      }
    }
    return pending;
  }

  function ensureActiveGuidePageHydrated(chapter: HTMLElement | null): void {
    if (!chapter) {
      return;
    }
    if (chapter.classList.contains('lazy-sec') && chapter.dataset['chunk']) {
      void hydrateSection(chapter, { force: true, skipAnchor: true }).catch(() => {});
      return;
    }
    const isBattles = Boolean(document.querySelector('#view-guide')?.hasAttribute('data-page-battles'));
    const firstUnmounted = isBattles
      ? chapter.querySelector<HTMLElement>(
          '[data-page-tail].vblock:not([data-vb-mounted]), [data-page-tail] .vblock:not([data-vb-mounted])',
        )
      : chapter.querySelector<HTMLElement>('.vblock:not([data-page-tail]):not([data-vb-mounted])');
    if (firstUnmounted) {
      void ctx.virtualizer.mountVBlock(firstUnmounted, { force: true, skipAnchor: true });
    }
    ctx.virtualizer.scheduleFlushVisibleLazy();
  }

  function restoreCards(chapter: HTMLElement, cards: HTMLElement[]): void {
    const restore = (): HTMLElement | undefined => {
      const card = cards.shift();
      card?.style.removeProperty('display');
      return card;
    };
    while (cards.length && (restore()?.getBoundingClientRect().bottom ?? 0) < innerHeight) {
      // Keep going until the screen is full.
    }
    if (!cards.length) {
      return;
    }
    // Missing cards pull later blocks closer, so the virtualizer waits for real positions.
    // Extra height keeps a quick swipe from hitting the bottom of the shortened page.
    state.restoringCards = chapter;
    chapter.style.minHeight = '1000vh';
    const next = (): void => {
      do {
        restore();
      } while (cards.length && !chapter.hasAttribute('data-page-active'));
      if (cards.length) {
        requestAnimationFrame(next);
        return;
      }
      chapter.style.removeProperty('min-height');
      if (state.restoringCards === chapter) {
        state.restoringCards = null;
        ctx.virtualizer.scheduleFlushVisibleLazy();
      }
    };
    requestAnimationFrame(() => requestAnimationFrame(next));
  }

  function selectGuidePage(id: string, target?: Element | null, opts?: ScrollAnchorOpts): boolean {
    if (!state.guidePages) {
      return false;
    }
    const next = state.guidePages.resolve(id, target ?? null);
    if (next < 0) {
      return false;
    }
    if (next === state.guidePages.index) {
      ensureActiveGuidePageHydrated(document.querySelector<HTMLElement>('#view-guide > .chapter[data-page-active]'));
      return false;
    }
    _pageNavToken++;
    const outgoing = document.querySelector('#view-guide > .chapter[data-page-active]');
    const mounted = outgoing ? [...state.mountedVBlocks].filter((slot) => outgoing.contains(slot)) : [];
    const heights = mounted.map((slot) => slot.getBoundingClientRect().height);
    const deferred = isHtmlElement(target) && target.matches('.chapter') ? deferCards(target) : [];
    state.guidePages.select(next);
    // Warm only this page's text packs after the first paint. A later
    // selection stops the queue without delaying a visible request.
    const chapter = document.querySelector<HTMLElement>('#view-guide > .chapter[data-page-active]');
    if (chapter) {
      if (!deferred.length && !target?.closest('.vblock[data-vb-mounted]')) {
        ensureActiveGuidePageHydrated(chapter);
      } else {
        ctx.virtualizer.scheduleFlushVisibleLazy();
      }
      setTimeout(() => {
        void ctx.journey.warmPageText(chapter, next);
      }, 120);
    }
    state.activeAnchor = null;
    state.viewportRevision++;
    state.endPinToken++;
    // Nobody can see the old page now, so clear it out after the new one paints.
    setTimeout(() => {
      const hidden = mounted.map((slot) => !slot.getClientRects().length);
      for (const [i, slot] of mounted.entries()) {
        const h = heights[i];
        if (hidden[i] && h) {
          ctx.virtualizer.evictVBlock(slot, h, null);
        }
      }
    }, 120);
    // Use the same sticky-header offset as the final landing before the
    // browser paints this page. Decoding its artwork can span several frames.
    syncHeaderOffsetVar();
    const top = target?.getClientRects().length ? _computeAnchorY(target, opts) : 0;
    window.scrollTo({ top, behavior: 'instant' });
    if (chapter) {
      restoreCards(chapter, deferred);
    }
    ctx.win._refreshJourneyBar?.(true, true);
    return true;
  }
  const JUMP_CARD_SELECTOR = [
    '.boss-spread',
    '.mb-card',
    '.route-spread',
    '.rt-card',
    '.gift-page',
    '.sd-card',
    '.leg-card',
    '.st-card',
    '.static-card',
    '.area-card',
    '.enc-card',
    '.v2-enc-card',
    '.ev-beat-card',
    '.wt-stage',
    '.mart-box',
    '.gr-card',
    '.bt-card',
    '.v2-plate',
    '.v2-ch-hero',
    '.ch-banner',
    '.tm-card',
    '.tr-card',
    '.ref-card',
    '.pf-card',
    '.ja-card',
    '.cp-box',
    '[data-jump-card]',
  ].join(', ');
  const JUMP_FLASH_CLASSES = ['guide-jump-hi', 'warp-jump-hi', 'tr-jump-hi', 'ls-battle-hi'] as const;
  const activeJumpFlashTimers = new WeakMap<Element, number>();

  function resolveJumpHighlightTarget(anchorEl: Element): Element {
    if (anchorEl.matches('section.chapter')) {
      return anchorEl.querySelector(':scope > .v2-ch-hero, :scope > .ch-banner') || anchorEl;
    }
    if (anchorEl.matches('section.app-sec, section[id^="app-"]')) {
      return anchorEl.querySelector(':scope > .v2-ch-hero, :scope > .app-hdr, :scope > .v2-plate') || anchorEl;
    }
    if (anchorEl.matches(JUMP_CARD_SELECTOR)) {
      return anchorEl;
    }
    const parentCard = anchorEl.closest(JUMP_CARD_SELECTOR);
    if (parentCard) {
      return parentCard;
    }
    const directCard = anchorEl.querySelector(
      ':scope > .gift-page, :scope > .sd-card, :scope > .leg-card, :scope > .boss-spread, :scope > .mb-card, :scope > .route-spread, :scope > .rt-card, :scope > .area-card, :scope > .v2-plate, :scope > .ev-beat-card',
    );
    if (directCard) {
      return directCard;
    }
    return anchorEl;
  }

  function triggerJumpHighlightNow(targetEl: Element, flashCls: string): void {
    if (!targetEl.isConnected) {
      return;
    }
    const prevTimer = activeJumpFlashTimers.get(targetEl);
    if (prevTimer !== undefined) {
      window.clearTimeout(prevTimer);
      activeJumpFlashTimers.delete(targetEl);
    }
    const clearSelector = JUMP_FLASH_CLASSES.map((c) => `.${c}`).join(', ');
    document.querySelectorAll(clearSelector).forEach((el) => {
      const t = activeJumpFlashTimers.get(el);
      if (t !== undefined) {
        window.clearTimeout(t);
        activeJumpFlashTimers.delete(el);
      }
      for (const cls of JUMP_FLASH_CLASSES) {
        el.classList.remove(cls);
      }
    });
    requestAnimationFrame(() => {
      if (!targetEl.isConnected) {
        return;
      }
      targetEl.classList.add(flashCls);
      const timerId = window.setTimeout(() => {
        if (targetEl.isConnected) {
          targetEl.classList.remove(flashCls);
        }
        if (activeJumpFlashTimers.get(targetEl) === timerId) {
          activeJumpFlashTimers.delete(targetEl);
        }
      }, 1950);
      activeJumpFlashTimers.set(targetEl, timerId);
    });
  }

  function _getCurrentGuideChapterIndex(chapters: readonly HTMLElement[]): number {
    const sy = window.scrollY || window.pageYOffset || 0;
    if (sy <= 2) {
      return 0;
    }
    const maxScrollY = Math.max(
      0,
      (document.documentElement.scrollHeight || document.body.scrollHeight || 0) - (window.innerHeight || 900),
    );
    if (maxScrollY > 0 && sy >= maxScrollY - 6) {
      return chapters.length;
    }
    const headerHeight = state.lastTopbarH > 0 ? state.lastTopbarH : getTopbarHeight();
    const hdrOff = getStickyHeaderOffset();
    const cutoff = hdrOff + Math.max(24, Math.round(hdrOff - headerHeight + 18));
    let curIdx = 0;
    for (let i = 0; i < chapters.length; i++) {
      const ch = chapters[i];
      if (!ch) {
        continue;
      }
      const rect = ch.getBoundingClientRect();
      if (rect.height === 0) {
        continue;
      }
      if (rect.top <= cutoff) {
        curIdx = i + 1;
      } else {
        break;
      }
    }
    return curIdx;
  }

  function _resolveScrollBehavior(
    requestedBehavior: ScrollBehavior | undefined,
    curView: string,
    originChapterIndex: number | null | undefined,
    target: 'top' | 'end' | Element | null,
  ): ScrollBehavior {
    const isSafari = _isSafariBrowser();
    if (isSafari || curView !== 'guide' || target === null) {
      return resolveAnchorScrollBehavior({
        requestedBehavior,
        reducedMotion: scrollBehavior() === 'instant',
        isSafari,
        currentChapterIndex: null,
        targetChapterIndex: null,
      });
    }
    const chapters = _getGuideChapters();
    const currentChapterIndex =
      originChapterIndex !== undefined ? originChapterIndex : _getCurrentGuideChapterIndex(chapters);
    const targetChapterIndex = _getTargetGuideChapterIndex(chapters, target);
    return resolveAnchorScrollBehavior({
      requestedBehavior,
      reducedMotion: scrollBehavior() === 'instant',
      isSafari: false,
      currentChapterIndex,
      targetChapterIndex,
    });
  }

  function _onSmoothScrollSettled(token: number, onDone: () => void, dist: number): void {
    let done = false;
    let idleTimer = 0;
    let maxTimer = 0;
    const cleanup = () => {
      window.removeEventListener('scrollend', finish);
      window.removeEventListener('scroll', onScroll);
      window.clearTimeout(idleTimer);
      window.clearTimeout(maxTimer);
    };
    const finish = () => {
      if (done) {
        return;
      }
      done = true;
      cleanup();
      if (token !== state.anchorJumpToken) {
        return;
      }
      onDone();
    };
    const armIdle = (delayMs: number) => {
      window.clearTimeout(idleTimer);
      idleTimer = window.setTimeout(finish, delayMs);
    };
    const onScroll = () => {
      if (token !== state.anchorJumpToken) {
        done = true;
        cleanup();
        return;
      }
      armIdle(180);
    };
    if (dist < 1) {
      requestAnimationFrame(() => {
        if (token === state.anchorJumpToken) {
          finish();
        }
      });
      return;
    }
    if ('onscrollend' in window) {
      window.addEventListener('scrollend', finish, { once: true });
    }
    window.addEventListener('scroll', onScroll, { passive: true });
    // Settle promptly when clamped (no scroll events), but let long smooth scrolls finish.
    armIdle(280);
    maxTimer = window.setTimeout(finish, 4000);
  }

  function scheduleJumpHighlight(
    targetEl: Element,
    flashCls: string,
    behavior: ScrollBehavior,
    dist: number,
    token: number,
  ): void {
    if (behavior !== 'smooth' || dist < 24) {
      triggerJumpHighlightNow(targetEl, flashCls);
      return;
    }
    _onSmoothScrollSettled(
      token,
      () => {
        triggerJumpHighlightNow(targetEl, flashCls);
      },
      dist,
    );
  }

  function scrollToAnchor(targetOrId: string | Element | null | undefined, opts?: ScrollAnchorOpts): boolean {
    const o = opts || {};
    if (typeof targetOrId === 'string') {
      releaseChapters();
    }
    const id = typeof targetOrId === 'string' ? targetOrId.replace(/^#/, '') : targetOrId?.id ? targetOrId.id : '';
    const curView = document.documentElement.dataset['view'] || 'guide';
    const originChapterIndex =
      o.originChapterIndex !== undefined
        ? o.originChapterIndex
        : curView === 'guide' && !_isSafariBrowser()
          ? _getCurrentGuideChapterIndex(_getGuideChapters())
          : null;
    const nextOpts: ScrollAnchorOpts = o.originChapterIndex !== undefined ? o : { ...o, originChapterIndex };
    const targetView = viewForAnchor(id);
    if (targetView === 'dex') {
      ctx.journey.setGuideView('dex');
      return true;
    }
    if (targetView === 'ref') {
      const targetRefPage = resolveRefPageId(id, getIdMapSync());
      const needsRefSwitch = curView !== 'ref' || appState.activeRefPage !== targetRefPage;
      if (needsRefSwitch) {
        ctx.journey.setGuideView('ref', id);
        return true;
      }
      if (id === targetRefPage) {
        window.scrollTo({
          top: 0,
          behavior: o.behavior === 'instant' || scrollBehavior() === 'instant' ? 'instant' : o.behavior || 'smooth',
        });
        return true;
      }
      ctx.modalShell.ensureTargetVisibleInRef(id);
      if (id.startsWith('tutor-') || id.startsWith('fac-')) {
        window.dispatchEvent(new CustomEvent('bb2:ref-subtarget', { detail: { id } }));
        if (o.updateHash) {
          try {
            writeRoute(
              { view: 'ref', page: resolveRefPageId(id, getIdMapSync()) || appState.activeRefPage, anchor: id },
              { replace: false },
            );
          } catch {
            // History writes can fail in restricted contexts.
          }
        }
        return true;
      }
    }
    if (targetView === 'profile') {
      const targetTool = resolveToolPageId(id);
      if (curView !== 'profile' || appState.activeToolPage !== targetTool) {
        ctx.journey.setGuideView('profile', targetTool);
        return true;
      }
      window.scrollTo({
        top: 0,
        behavior: o.behavior === 'instant' || scrollBehavior() === 'instant' ? 'instant' : o.behavior || 'smooth',
      });
      return true;
    }
    if (targetView !== curView) {
      const topTarget = id === 'view-guide' || id === 'top' ? 'top' : id;
      ctx.journey.setGuideView(targetView, topTarget);
      return true;
    }
    let topEndPageSwitched = false;
    if (curView === 'guide' && (id === 'top' || id === 'view-guide' || id === 'guide-end')) {
      topEndPageSwitched = selectGuidePage(id);
    }
    if (id === 'view-guide' || id === 'top') {
      const token = ++state.anchorJumpToken;
      state.scrollDir = 0;
      const curTopY = window.scrollY || window.pageYOffset || 0;
      const topBeh = topEndPageSwitched
        ? 'instant'
        : _resolveScrollBehavior(o.behavior, curView, originChapterIndex, curView === 'guide' ? 'top' : null);
      state.isAnchorScrolling = topBeh === 'smooth' && curTopY >= 1;
      window.scrollTo({ top: 0, behavior: topBeh });
      if (topBeh === 'instant') {
        document.documentElement.scrollTop = 0;
        document.body.scrollTop = 0;
      }
      state.lastScrollY = topBeh === 'instant' ? 0 : curTopY;
      state.lastScrollTs = performance.now();
      if (o.updateHash && id) {
        try {
          writeRoute({ view: 'guide' });
        } catch {
          // History writes can fail in restricted contexts.
        }
      }
      if (topBeh === 'smooth' && curTopY >= 1) {
        _onSmoothScrollSettled(
          token,
          () => {
            state.isAnchorScrolling = false;
            state.lastScrollY = window.scrollY || window.pageYOffset || 0;
            state.lastScrollTs = performance.now();
            ctx.virtualizer.flushVisibleLazy();
            ctx.win._refreshJourneyBar?.();
          },
          curTopY,
        );
      } else if (ctx.win._refreshJourneyBar) {
        ctx.win._refreshJourneyBar(topBeh === 'instant');
      }
      return true;
    }
    if (id === 'guide-end') {
      const isBoot = Boolean(o.isBoot || state.isBootHydrating);
      const token = ++state.anchorJumpToken;
      state.isAnchorScrolling = false;
      state.scrollDir = 0;
      state.suppressAboveAnchor = true;
      try {
        const ch13 = document.getElementById('ch-13');
        if (ch13 && ch13.classList.contains('lazy-sec') && ch13.dataset['chunk']) {
          hydrateSection(ch13, { skipAnchor: true, force: true })
            .then(() => {
              if (token === state.anchorJumpToken) {
                scrollToAnchor('guide-end', nextOpts);
              }
            })
            .catch(() => {
              if (isBoot && token === state.anchorJumpToken) {
                _finishBootHashReveal();
              }
            });
          return true;
        }
        if (ch13 && ch13.classList.contains('lazy-sec')) {
          hydrateSection(ch13, { skipAnchor: true, force: true }).catch(() => {});
        }
      } finally {
        state.suppressAboveAnchor = false;
      }
      const vh = window.innerHeight || 900;
      const maxY = Math.max(0, (document.documentElement.scrollHeight || document.body.scrollHeight || 0) - vh);
      const curY = window.scrollY || window.pageYOffset || 0;
      const endDist = Math.abs(maxY - curY);
      const endBeh = topEndPageSwitched
        ? 'instant'
        : _resolveScrollBehavior(o.behavior, curView, originChapterIndex, curView === 'guide' ? 'end' : null);
      state.isAnchorScrolling = endBeh === 'smooth' && endDist >= 1;
      window.scrollTo({ top: maxY, behavior: endBeh });
      if (endBeh === 'instant') {
        document.documentElement.scrollTop = maxY;
        document.body.scrollTop = maxY;
      }
      state.lastScrollY = endBeh === 'instant' ? maxY : curY;
      state.lastScrollTs = performance.now();
      if (o.updateHash) {
        try {
          const page = state.guidePages?.pageFor(id);
          writeRoute({ view: 'guide', ...(page ? { page } : null), anchor: id });
        } catch {
          // History writes can fail in restricted contexts.
        }
      }
      if (isBoot) {
        _finishBootHashReveal();
      } else if (endBeh === 'smooth' && endDist >= 1) {
        _onSmoothScrollSettled(
          token,
          () => {
            state.isAnchorScrolling = false;
            state.lastScrollY = window.scrollY || window.pageYOffset || maxY;
            state.lastScrollTs = performance.now();
            ctx.virtualizer.flushVisibleLazy();
            ctx.win._refreshJourneyBar?.();
          },
          endDist,
        );
      } else {
        requestAnimationFrame(() => {
          ctx.virtualizer.flushVisibleLazy();
          if (ctx.win._refreshJourneyBar) {
            ctx.win._refreshJourneyBar();
          }
        });
      }
      return true;
    }
    const isBoot = Boolean(o.isBoot || state.isBootHydrating);
    // Only navigation may mount a chapter. Probing an anchor must never unmount the visible page.
    const owner = curView === 'guide' && state.guidePages && !o.landingReady ? actOneTargetForAnchor(id) : undefined;
    const section = owner ? document.getElementById(owner.chapter) : null;
    if (section?.id === id && !isBoot && !o.openingReady && isHiddenChapter(section)) {
      const pending = openingArt(section.id);
      if (pending.length) {
        const navToken = ++_pageNavToken;
        void decodeOpeningArt(pending).then(() => {
          if (navToken === _pageNavToken && appState.view === 'guide') {
            scrollToAnchor(targetOrId, { ...nextOpts, openingReady: true });
          }
        });
        return true;
      }
    }
    const switchedActChapter = section ? selectGuidePage(section.id, section, nextOpts) : false;
    let materialized = false;
    if (section) {
      flushSync();
      if (owner?.block !== undefined && !document.getElementById(id)) {
        materialized = true;
        section.dispatchEvent(
          new CustomEvent('guide:materialize', { detail: { block: owner.block, pin: _pinActiveAnchor } }),
        );
        flushSync();
      }
    }
    const token = ++state.anchorJumpToken;
    const navToken = ++_pageNavToken;
    const isCurrentNav = (): boolean =>
      state.guidePages ? navToken === _pageNavToken : token === state.anchorJumpToken;
    let el: Element | null | undefined;
    state.suppressAboveAnchor = true;
    try {
      // The forced path below owns lazy chapter loading and backward reservation.
      el = typeof targetOrId === 'string' ? ensureTargetHydrated(id, o.milestone) : targetOrId;
      if (!el && section && section.id !== id) {
        return scrollToAnchor(section, nextOpts);
      }
      if (!el && typeof targetOrId === 'string' && id) {
        ensureTargetHydratedAsync(id, token)
          .then((found) => {
            if (!found && isCurrentNav()) {
              releaseChapters();
            }
            if (found && isCurrentNav()) {
              scrollToAnchor(found, nextOpts);
            } else if (isBoot && isCurrentNav()) {
              _finishBootHashReveal();
            }
          })
          .catch(() => {
            if (isCurrentNav()) {
              releaseChapters();
            }
            if (isBoot && isCurrentNav()) {
              _finishBootHashReveal();
            }
          });
        return true;
      }
      if (!el) {
        if (isBoot && isCurrentNav()) {
          _finishBootHashReveal();
        }
        return false;
      }
      if (isHtmlElement(el) && el.classList?.contains('lazy-sec') && el.dataset['chunk']) {
        const lazyTarget = el;
        reserveChapter(lazyTarget);
        const hidden = isHiddenChapter(lazyTarget);
        const hydrateOpts: HydrateOpts = {
          skipAnchor: isBoot || hidden,
          viewport: hidden,
          force: true,
        };
        if (o.milestone !== undefined) {
          hydrateOpts.milestone = o.milestone;
        }
        if (state.guidePages) {
          hydrateOpts.current = () => navToken === _pageNavToken || lazyTarget.hasAttribute('data-page-active');
        }
        hydrateSection(lazyTarget, hydrateOpts)
          .then(() => {
            if (isCurrentNav()) {
              scrollToAnchor(lazyTarget, nextOpts);
            }
          })
          .catch(() => {
            if (isCurrentNav()) {
              releaseChapters();
              // Show the chapter's retry control if its request failed.
              if (curView === 'guide') {
                selectGuidePage(id, lazyTarget);
              }
            }
            if (isBoot && isCurrentNav()) {
              _finishBootHashReveal();
            }
          });
        return true;
      }
      // A chapter shell can arrive before its opening cards. Prepare them in
      // the hidden chapter so switching pages never exposes that empty slot.
      if (
        state.guidePages &&
        curView === 'guide' &&
        !o.openingReady &&
        el.matches('.chapter:not([data-page-active])')
      ) {
        const targetEl = el;
        const current = () => navToken === _pageNavToken && targetEl.isConnected && appState.view === 'guide';
        const resume = () => {
          if (current()) {
            scrollToAnchor(targetEl, { ...nextOpts, openingReady: true });
          }
        };
        const prepare = async (): Promise<void> => {
          const first = targetEl.querySelector<HTMLElement>('.vblock:not([data-page-tail])');
          warmChapterArt(targetEl.id);
          if (first && !first.dataset['vbMounted']) {
            await ctx.virtualizer.mountVBlock(first, { force: true, skipAnchor: true, current });
          }
          // On a phone the first card starts below the screen. Load its images without waiting.
          const art = openingArt(targetEl.id, first);
          const visible = innerWidth > 768 ? art : art.filter((img) => !first?.contains(img));
          await nextTask();
          // A gift card loads its own checkboxes, which count towards the chapter's progress.
          const gift = first?.querySelector('[aria-busy="true"]') ? loadGiftCards().then(nextTask) : null;
          await waitForOpening([gift, ...visible.map((img) => img.decode())]);
          // The cards above attach their checkboxes a task after mounting.
          // Count them now so the chapter's progress is right when it appears.
          if (current()) {
            _syncTrkRoot(targetEl);
          }
        };
        void prepare().then(resume, resume);
        return true;
      }
      // Keep the outgoing page visible until the destination chapter has loaded.
      let pageSwitched = switchedActChapter;
      if (!section && curView === 'guide' && state.guidePages && !o.landingReady) {
        pageSwitched = selectGuidePage(id, el, nextOpts);
      }
      revealTrainer(el);
      // Open any enclosing <details> (e.g., route trainers or collapsed sections)
      let p = el.parentElement;
      while (p) {
        if (isHtmlDetailsElement(p)) {
          if (p.classList.contains('rt-details')) {
            hydrateDetails(p);
          }
          if (!p.open) {
            p.open = true;
          }
        } else if (p.classList.contains('v2-pb-plan') && p.dataset['open'] !== 'true') {
          setPlaybookPlanExpanded(p, true);
        }
        p = p.parentElement;
      }
      const hostSec = el.closest('section.chapter, section.appendix');
      const targetVb = el.closest<HTMLElement>('.vblock');
      if (targetVb) {
        state.deepLinkPinnedVb = targetVb;
        state.deepLinkPinUntil = performance.now() + (isBoot ? 3200 : 1800);
      } else if (isBoot) {
        state.deepLinkPinUntil = performance.now() + 2600;
      }
      if (curView === 'guide' && hostSec) {
        syncHeaderOffsetVar();
        // A newly mounted timeline card is already live. Scroll before neighboring cards or artwork load.
        if (!o.landingReady && !materialized) {
          const targetEl = el;
          const current = () => token === state.anchorJumpToken && targetEl.isConnected && appState.view === 'guide';
          const landingOpts: ScrollAnchorOpts = pageSwitched
            ? { ...nextOpts, landingReady: true, behavior: 'instant' }
            : { ...nextOpts, landingReady: true };
          // A distant warp target is still offscreen while its neighbors load.
          // Keep eviction from removing it before the scroll can commit.
          state.pendingLandingToken = token;
          void Effect.runPromise(prepareGuideLanding(() => _computeAnchorY(targetEl, o), current))
            .then((y) => {
              if (!current()) {
                return;
              }
              if (y !== null && y !== undefined) {
                scrollToAnchor(targetEl, landingOpts);
              } else if (isBoot) {
                _finishBootHashReveal();
              }
            })
            .catch(() => {
              if (current()) {
                scrollToAnchor(targetEl, landingOpts);
              }
            })
            .finally(() => {
              if (token === state.anchorJumpToken) {
                releaseChapters();
              }
              if (state.pendingLandingToken === token) {
                state.pendingLandingToken = null;
              }
            });
          return true;
        }
      } else {
        el = _stabilizeAnchorTarget(el) || el;
        syncHeaderOffsetVar();
      }
    } finally {
      state.suppressAboveAnchor = false;
    }
    releaseChapters();
    const anchorEl = el;
    const y0 = _computeAnchorY(anchorEl, o);
    const curStartY = window.scrollY || window.pageYOffset || 0;
    const dist = Math.abs(y0 - curStartY);
    const behavior = materialized
      ? 'instant'
      : _resolveScrollBehavior(o.behavior, curView, originChapterIndex, anchorEl);
    // A fractional change above a deep link can round to a whole pixel of
    // native scroll adjustment. Let only the guide pin the initial landing.
    const awaitingReveal = isBoot && state.isBootHydrating;
    if (awaitingReveal) {
      document.documentElement.classList.add('[overflow-anchor:none]');
    }
    state.activeAnchor = {
      el: anchorEl,
      opts: o,
      token,
      isBoot,
      until: awaitingReveal ? Infinity : performance.now() + ANCHOR_HOLD_MS,
    };
    if (o.milestone) {
      const anchor = state.activeAnchor;
      anchor.painting = true;
      requestAnimationFrame(() =>
        requestAnimationFrame(() => {
          anchor.painting = false;
        }),
      );
    }
    state.isAnchorScrolling = behavior === 'smooth';
    state.scrollDir = 0;
    state.scrollVelocity = 0;
    _setFastScrolling(false);
    if (isHtmlElement(anchorEl) && o.updateHash && !document.querySelector('dialog:modal, #guide-modal[open]')) {
      if (anchorEl.tabIndex < 0) {
        anchorEl.tabIndex = -1;
      }
      anchorEl.focus({ preventScroll: true });
    }
    window.scrollTo({ top: y0, behavior });
    state.lastScrollY = window.scrollY || window.pageYOffset || y0;
    state.lastScrollTs = performance.now();
    if (o.updateHash && id) {
      try {
        const cv = document.documentElement.dataset['view'] || 'guide';
        // Hash-only URL sync  -  never View-Transition (would remorph after we already scrolled).
        if (cv === 'ref') {
          writeRoute(
            { view: 'ref', page: appState.activeRefPage || resolveRefPageId(id, getIdMapSync()), anchor: id },
            { replace: false, viewTransition: false },
          );
        } else {
          const page = el.closest('#view-guide > .chapter')
            ? document.getElementById('view-guide')?.dataset['milestone']
            : undefined;
          writeRoute(
            { view: 'guide', anchor: id, ...(page ? { page } : null) },
            { replace: false, viewTransition: false },
          );
        }
      } catch {
        // History writes can fail in restricted contexts.
      }
    }
    // Opening a chapter's own page needs no pointer to what was opened.
    const opensPage = Boolean(state.guidePages) && anchorEl.matches('section.chapter');
    const effectiveFlashCls = !isBoot && !opensPage && o.flash !== false ? o.flashClass || 'guide-jump-hi' : '';
    if (effectiveFlashCls) {
      const highlightEl = resolveJumpHighlightTarget(anchorEl);
      scheduleJumpHighlight(highlightEl, effectiveFlashCls, behavior, dist, token);
    }
    // The permanent input listeners in _cancelAnchorAdjust invalidate this
    // token. Adding wheel/touch listeners for every jump makes WebKit rebuild
    // event regions across the entire guide before painting the destination.
    const verify = () => {
      if (token !== state.anchorJumpToken || !anchorEl.isConnected) {
        return;
      }
      state.isAnchorScrolling = false;
      if (state.activeAnchor?.token === token) {
        state.activeAnchor.until = performance.now() + ANCHOR_HOLD_MS;
      }
      syncHeaderOffsetVar();
      // Correct first (without flushing) so a lazy mount cannot invent a second jump.
      const desiredY = _anchorCorrectionY(anchorEl, o);
      if (desiredY !== null && desiredY !== undefined) {
        window.scrollTo({ top: desiredY, behavior: 'instant' });
        state.lastScrollY = window.scrollY || window.pageYOffset || desiredY;
        state.lastScrollTs = performance.now();
      }
      // Flush after the quiet land; state.activeAnchor + ANCHOR_PIN_EPS absorb small above-viewport mounts.
      ctx.virtualizer.flushVisibleLazy();
      if (ctx.win._refreshJourneyBar) {
        ctx.win._refreshJourneyBar();
      }
    };
    if (behavior === 'instant') {
      if (isBoot) {
        // Keep the placeholder through the first scroll/layout cycle. Recheck
        // the destination after native fragment navigation and sticky layout.
        requestAnimationFrame(() => {
          requestAnimationFrame(() => {
            if (token !== state.anchorJumpToken || !state.isBootHydrating) {
              return;
            }
            syncHeaderOffsetVar();
            if (anchorEl.isConnected) {
              const targetY = _computeAnchorY(anchorEl, o);
              window.scrollTo({ top: targetY, behavior: 'instant' });
              state.lastScrollY = window.scrollY || window.pageYOffset || targetY;
              state.lastScrollTs = performance.now();
            }
            _finishBootHashReveal();
          });
        });
      } else {
        if (!o.milestone) {
          _pinActiveAnchor();
        }
        // The scroll event can arrive a frame after a continuous guide jump.
        // Paged milestones already refresh the track in selectGuidePage.
        if (!o.milestone || !state.guidePages) {
          ctx.win._refreshJourneyBar?.(true);
        }
      }
      // One double-rAF check + one late catch  -  not a 3-beat jump cascade.
      requestAnimationFrame(() => {
        requestAnimationFrame(verify);
      });
      setTimeout(verify, 420);
    } else {
      _onSmoothScrollSettled(token, verify, dist);
    }
    return true;
  }

  const _secObs =
    'IntersectionObserver' in window
      ? new IntersectionObserver(
          (entries) => {
            if (state.isAnchorScrolling || state.isBootHydrating) {
              return;
            }
            const vh = window.innerHeight || 900;
            const anchorCutoff = getTopbarHeight();
            let prepared = false;
            for (const ent of entries) {
              if (!ent.isIntersecting) {
                continue;
              }
              const sec = ent.target;
              if (!isHtmlElement(sec)) {
                continue;
              }
              if (!sec.classList.contains('lazy-sec')) {
                _secObs?.unobserve(sec);
                continue;
              }
              if (sec.dataset['chunk']) {
                prefetchSectionChunk(sec.dataset['chunk']);
              }
              if (_shouldDeferAbove(ent.boundingClientRect.bottom, anchorCutoff)) {
                continue;
              }
              // The observer runs after layout. A large wheel delta can bring the
              // next chapter on screen before another queued frame gets to run.
              if (
                !prepared &&
                !skippingWindow() &&
                state.isFastScrolling &&
                state.lastScrollDelta > vh &&
                ent.boundingClientRect.top >= vh &&
                ent.boundingClientRect.top < vh + state.lastScrollDelta &&
                sec.dataset['chunk'] &&
                getCachedSectionChunkSync(sec.dataset['chunk']) !== null
              ) {
                prepared = true;
                hydrateSection(sec, { fromDrain: true }).catch(() => {});
                continue;
              }
              ctx.virtualizer.enqueueSectionHydrate(sec);
            }
          },
          { rootMargin: `${SECTION_MARGIN}px 0px` },
        )
      : null;
  // Give the network a second input interval on large flings. Only warm
  // chapter data here, leaving the DOM and artwork to the nearer observers.
  const chapterWarmup =
    'IntersectionObserver' in window && !ctx.nav.connection?.saveData
      ? new IntersectionObserver(
          (entries, observer) => {
            for (const { target, isIntersecting } of entries) {
              if (!isIntersecting || !isHtmlElement(target)) {
                continue;
              }
              const chunk = target.dataset['chunk'];
              if (chunk) {
                // A fast landing often skips the two inline blocks. Fetch
                // the next group with the shell, without constructing DOM.
                fetchSectionChunk(chunk)
                  .then(({ packs }) => {
                    const above = target.getBoundingClientRect().bottom <= 0;
                    const order = state.guideOrder?.[target.id];
                    if (order) {
                      for (const index of above ? order.slice(-3) : order.slice(0, 3)) {
                        ctx.virtualizer.warmArtwork(target.id, index);
                        const pack = packs?.find((p) => index >= p.start && index < p.start + p.count);
                        if (pack) {
                          prefetchBlockPack(pack.url);
                        }
                      }
                    }
                    const pack = above ? packs?.at(-1) : packs?.[0];
                    if (pack) {
                      prefetchBlockPack(pack.url);
                    }
                  })
                  .catch(() => {});
              }
              observer.unobserve(target);
            }
          },
          { rootMargin: '10000px 0px 24000px' },
        )
      : null;

  function boot(): void {
    window.addEventListener('scroll', _trackScrollVelocity, { passive: true });
    ['pointerdown', 'touchstart'].forEach((ev) => {
      window.addEventListener(
        ev,
        () => {
          if (state.isFastScrolling) {
            state.scrollVelocity = 0;
            _setFastScrolling(false);
            ctx.virtualizer.scheduleFlushVisibleLazy();
            _schedStickyCardTitles();
          }
        },
        { passive: true },
      );
    });
    let _lazyResizeTimer = 0;
    window.addEventListener(
      'resize',
      () => {
        if (_lazyResizeTimer) {
          clearTimeout(_lazyResizeTimer);
        }
        _lazyResizeTimer = window.setTimeout(() => {
          _lazyResizeTimer = 0;
          ctx.virtualizer.scheduleFlushVisibleLazy();
        }, 120);
      },
      { passive: true },
    );
    window.addEventListener(
      'orientationchange',
      () => {
        ctx.virtualizer.scheduleFlushVisibleLazy();
      },
      { passive: true },
    );
    window.addEventListener('pageshow', () => {
      state.scrollVelocity = 0;
      _setFastScrolling(false);
      state.isAnchorScrolling = false;
      if (state.isBootHydrating && document.documentElement.dataset['bootHash'] !== '1') {
        _finishBootHashReveal();
      }
      ctx.virtualizer.scheduleFlushVisibleLazy();
    });
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState !== 'visible') {
        return;
      }
      state.scrollVelocity = 0;
      _setFastScrolling(false);
      state.isAnchorScrolling = false;
      if (state.isBootHydrating && document.documentElement.dataset['bootHash'] !== '1') {
        _finishBootHashReveal();
      }
      document
        .querySelectorAll<HTMLElement>('.vblock[data-vb-retry], section.lazy-sec[data-chunk-retry]')
        .forEach((el) => {
          delete el.dataset['vbRetry'];
          delete el.dataset['chunkRetry'];
        });
      ctx.virtualizer.scheduleFlushVisibleLazy();
    });
    window.addEventListener('online', () => {
      document
        .querySelectorAll<HTMLElement>('.vblock[data-vb-retry], section.lazy-sec[data-chunk-retry]')
        .forEach((el) => {
          delete el.dataset['vbRetry'];
          delete el.dataset['chunkRetry'];
        });
      ctx.virtualizer.scheduleFlushVisibleLazy();
    });

    window.addEventListener('resize', scheduleHeaderOffsetSync, { passive: true });
    window.addEventListener('scroll', _schedStickyCardTitles, { passive: true });

    _attachHdrObserver();

    window.addEventListener(
      'keydown',
      (e) => {
        if (['ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Home', 'End', ' '].includes(e.key)) {
          _cancelAnchorAdjust();
        }
      },
      { passive: true },
    );

    // End / Cmd+↓: the page bottom is a moving target while the last lazy sections, virtual blocks & images
    // Stream in, so the native jump lands mid-page on first load. Hydrate the tail and keep re-pinning to the
    // Real bottom until the height settles (or the user scrolls away).

    window.addEventListener('keydown', (e) => {
      if (e.defaultPrevented || e.altKey || e.shiftKey) {
        return;
      }
      const isEnd = e.key === 'End' && !e.metaKey && !e.ctrlKey;
      const isCmdDown = e.key === 'ArrowDown' && (e.metaKey || e.ctrlKey);
      if (!isEnd && !isCmdDown) {
        return;
      }
      const v = document.documentElement.dataset['view'] || 'guide';
      if (v !== 'guide' && v !== 'ref') {
        return;
      }
      if (_isEditableTarget(e.target) || _anyOverlayOpen()) {
        return;
      }
      e.preventDefault();
      jumpToPageEnd();
    });

    // Lazy Section, Details & Season <template> Hydration Engine (95% smaller live DOM on boot!)

    document.querySelectorAll<HTMLElement>('section.lazy-sec').forEach((sec) => {
      const sizes = lookupGuideHeights(sec);
      if (sizes) {
        const desktopH = sizes[0]?.[0];
        const mobileH = sizes[1]?.[0];
        if (desktopH && mobileH) {
          sec.style.setProperty('--sec-h-d', `${desktopH}px`);
          sec.style.setProperty('--sec-h-m', `${mobileH}px`);
        }
      }
      if (sec.id.startsWith('ch-')) {
        chapterWarmup?.observe(sec);
      }
      ctx.virtualizer.observeViewport(sec);
      if (_secObs) {
        _secObs.observe(sec);
      } else {
        hydrateSection(sec).catch(() => {});
      }
      const sk = sec.querySelector(':scope > .sec-skel');
      if (sk && !ctx.virtualizer.observeSkeleton(sk)) {
        sk.innerHTML = buildSectionSkeletonHtml(sec.id);
      }
    });
    document.addEventListener(
      'toggle',
      (e) => {
        const det = e.target;
        if (isHtmlDetailsElement(det) && det.open) {
          hydrateDetails(det);
        }
      },
      true,
    );
    ctx.virtualizer.observeLazyImgs(document);
    if (!state.isBootHydrating) {
      const _bootVh = window.innerHeight || 900;
      const _bootImgs = document.querySelectorAll<HTMLImageElement>(
        '#view-guide img[data-mon],#view-guide img[data-map],#view-guide img[data-trspr],#view-guide img[data-item]',
      );
      // Batch all layout reads before mutating image sources to avoid read/write thrashing.
      const _bootVisible: HTMLImageElement[] = [];
      for (let i = 0; i < _bootImgs.length; i++) {
        const img = _bootImgs[i];
        if (!img) {
          continue;
        }
        const r = img.getBoundingClientRect();
        if (r.top < _bootVh + 600 && r.bottom > -200) {
          _bootVisible.push(img);
        }
      }
      for (let i = 0; i < _bootVisible.length; i++) {
        ctx.virtualizer.hydrateImgEl(_bootVisible[i]);
      }
    }
  }

  return {
    finishBootHashReveal: _finishBootHashReveal,
    shouldDeferAbove: _shouldDeferAbove,
    setFastScrolling: _setFastScrolling,
    pinActiveAnchor: _pinActiveAnchor,
    stabilizeAnchorTarget: _stabilizeAnchorTarget,
    anchorCorrectionY: _anchorCorrectionY,
    skippingWindow,
    invalidateStkCache: _invalidateStkCache,
    syncStickyCardTitles,
    syncHeaderOffsetVar,
    scheduleHeaderOffsetSync,
    attachHdrObserver: _attachHdrObserver,
    cancelAnchorAdjust: _cancelAnchorAdjust,
    jumpToPageEnd,
    hydrateSection,
    reserveChapter,
    releaseChapters,
    ensureTargetHydratedAsync,
    hydrateDetails,
    ensureTargetHydrated,
    prepareGuideLanding,
    selectGuidePage,
    scrollToAnchor,
    boot,
  };
}
