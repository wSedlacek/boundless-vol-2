import { Effect } from 'effect';
import { createGuidePages } from '../guide-pages';
import { scrollBehavior } from '../guide-motion';
import { prefetch } from '../tasks';
import { isElement, isHtmlElement, isNode } from '../dom-guards';
import type { ViewId } from '../types';
import { ensureSpritePackLoaded, ensureMapLqipLoaded } from '../assets';
import {
  dexIdxReady,
  ensureCoreLoaded,
  ensureDexIndexLoaded,
  ensureDexLoaded,
  ensureTrMonsLoaded,
  ensureIdMapLoaded,
  getIdMapSync,
  fetchSectionChunk,
  fetchBlockPack,
  prefetchBlockPack,
  prefetchSectionChunk,
} from '../data';
import { ensureTutorsLoaded, ensureWildHeldLoaded } from '../extras-data';
import { appState, setGuideEdition } from '../state.svelte';
import { REF_PAGE_BY_ID, TOOL_PAGE_BY_ID, resolveRefPageId, resolveToolPageId } from '../page-routes';
import { registerRouteHandler } from '../route-bridge';
import { isVol3WalkthroughAnchor, currentRoute, routeFromViewTarget, routeToViewTarget, writeRoute } from '../router';
import type { GuideRoute } from '../router';
import { resolveGrottoAnchor } from '../specific-anchors';
import { computeStickyHeaderOffset } from '../sticky-scroll';
import { computeTopMenuPosition } from '../topbar-dropdown';
import { loadGiftCards } from '../vol3-gifts';
import { warmChapterArt } from './chapter-art';
import { isHtmlImageElement } from './engine-context';
import type { GuideEngineContext, JourneyController } from './engine-context';
import {
  _computeAnchorY,
  _getWindowScrollY,
  _prewarmDexAssets,
  _prewarmDexPage1Sprites,
  getStickyHeaderOffset,
  getTopbarHeight,
  viewForAnchor,
} from './engine-renderers';

function warmChapterPage(id: string | undefined): void {
  const chunk = id && document.getElementById(id)?.dataset['chunk'];
  if (chunk) {
    // The first block opens with the chapter, so its data is needed just as soon.
    void fetchSectionChunk(chunk).then(
      ({ packs }) => {
        if (packs?.[0]) {
          prefetchBlockPack(packs[0].url);
        }
      },
      () => {}, // Visible requests own retries and error UI.
    );
  }
  if (id) {
    warmChapterArt(id);
  }
  if (id === 'ch-1' && appState.edition === 'vol3') {
    loadGiftCards().catch(() => {});
  }
}

function positionTopMenu(w: Element | null): void {
  if (!w?.classList.contains('open')) {
    return;
  }
  const pop = w.querySelector('.tb-pop');
  const btn = w.querySelector('button[aria-expanded]');
  if (!isHtmlElement(pop) || !btn) {
    return;
  }
  if (window.innerWidth <= 720) {
    const tr = btn.getBoundingClientRect();
    const popW = pop.offsetWidth || pop.getBoundingClientRect().width || 278;
    const { top, left } = computeTopMenuPosition(tr, popW, window.innerWidth, 8, 12);
    pop.style.top = `${top}px`;
    pop.style.left = `${left}px`;
    pop.style.right = 'auto';
  } else {
    pop.style.top = '';
    pop.style.left = '';
    pop.style.right = '';
    const pr = pop.getBoundingClientRect();
    if (pr.left < 8) {
      pop.style.right = `${Math.round(pr.left - 8)}px`;
    }
  }
}

export function closeAllTopMenus(exceptId?: string): void {
  appState.refOpen = false;
  appState.toolsOpen = false;
  appState.mobTeamOpen = false;
  appState.mobMoreOpen = false;
  document.querySelectorAll('#site-header .tb-dd.open').forEach((w) => {
    if (exceptId && w.id === exceptId) {
      return;
    }
    w.classList.remove('open');
    const b = w.querySelector('button[aria-expanded]');
    if (b) {
      b.setAttribute('aria-expanded', 'false');
    }
    const pop = w.querySelector('.tb-pop');
    if (isHtmlElement(pop)) {
      pop.style.top = '';
      pop.style.left = '';
      pop.style.right = '';
    }
  });
}

export function toggleRefMenu(ev?: Event): void {
  ev?.stopPropagation();
  appState.refOpen = !appState.refOpen;
}

export function createJourneyController(ctx: GuideEngineContext): JourneyController {
  const sstate = ctx.scrollState;
  function toggleTopMenu(wrapId: string, ev?: Event): void {
    if (ev) {
      ev.stopPropagation();
    }
    const w = document.getElementById(wrapId);
    if (!w) {
      return;
    }
    const wasOpen = w.classList.contains('open');
    closeAllTopMenus(wrapId);
    const open = !wasOpen;
    w.classList.toggle('open', open);
    const b = w.querySelector('button[aria-expanded]');
    if (b) {
      b.setAttribute('aria-expanded', open ? 'true' : 'false');
    }
    if (open) {
      positionTopMenu(w);
    } else {
      const pop = w.querySelector('.tb-pop');
      if (isHtmlElement(pop)) {
        pop.style.top = '';
        pop.style.left = '';
        pop.style.right = '';
      }
    }
  }

  function closeRefMenu(): void {
    closeAllTopMenus();
  }

  let journeyBindings = new AbortController();
  function initJourneyScrollSpy(): void {
    journeyBindings.abort();
    journeyBindings = new AbortController();
    const { signal } = journeyBindings;
    ctx.scroll.syncHeaderOffsetVar();
    const fill = document.querySelector('#journey-fill');
    const nowTxt = document.querySelector('#hdr-now-txt');
    const nowDot = document.querySelector('#hdr-now-dot');
    const typesLink = document.querySelector('#tb-types-link');
    const refBtn = document.querySelector('#tb-ref-btn');
    // Scope the live collection to the track so scrolling never rescans mounted chapters.
    const jBar = document.getElementById('journey-bar');
    const stepNodes = jBar?.getElementsByClassName('j-step');
    const liveSteps = (): HTMLElement[] => Array.from(stepNodes ?? []).filter(isHtmlElement);
    let steps = liveSteps();
    const guide = document.getElementById('view-guide');
    if (guide) {
      const route = currentRoute();
      const requested =
        route.view === 'guide' && route.edition === appState.edition
          ? (route.page ?? route.anchor)
          : appState.edition === 'vol2' && guide.dataset['milestone']?.startsWith('v3-ch-')
            ? 'ch-1'
            : undefined;
      sstate.guidePages = createGuidePages(guide, appState.edition, requested);
      const initialActive = guide.querySelector<HTMLElement>(':scope > .chapter[data-page-active]');
      if (initialActive?.classList.contains('lazy-sec') && initialActive.dataset['chunk']) {
        void ctx.scroll.hydrateSection(initialActive, { force: true, skipAnchor: true }).catch(() => {});
      }
    }

    if (steps.length === 0 || !isHtmlElement(fill)) {
      return;
    }

    const fillEl = fill;
    const extraAnchors = [{ id: 'toc', title: 'Map & Table of Contents', color: '#fbbf24', area: 'intro' }];
    let stepTargets: Array<{
      el: HTMLElement;
      secEl: HTMLElement | null;
      bossEl: HTMLElement | null;
      title: string;
      color: string;
    }> = [];
    let allLocs: Array<{ el: HTMLElement | null; title: string; color: string; area: string; idx: number }> = [];

    const rebuildStepTargets = (): void => {
      steps = liveSteps();
      stepTargets = steps.map((el) => ({
        el,
        secEl: el.dataset['sec'] ? document.getElementById(el.dataset['sec']) : null,
        bossEl: el.dataset['boss'] ? document.getElementById(`boss-${el.dataset['boss']}`) : null,
        title: el.dataset['title'] || '',
        color: el.dataset['color'] || '#fbbf24',
      }));
      allLocs = [
        ...stepTargets.map((s, idx) => ({ el: s.secEl, title: s.title, color: s.color, area: 'step', idx })),
        ...extraAnchors.map((a) => ({
          el: document.getElementById(a.id),
          title: a.title,
          color: a.color,
          area: a.area,
          idx: -1,
        })),
      ].filter((x) => x.el);
    };
    rebuildStepTargets();

    let raf = 0;
    let resizeTimer = 0;
    let isResizing = false;
    let lastStep = -1;
    let lastDotColor = '';
    let cachedDocH = -1;
    let cachedWinW = -1;
    let cachedYs: number[] = [];
    let cachedLocTops: number[] = [];

    let cachedTrackLeft = 16;
    let cachedTrackW = 1;
    let cachedHasSpan = false;
    let cachedCenters: number[] = [];

    function setNowDotColor(color: string): void {
      if (!isHtmlElement(nowDot) || color === lastDotColor) {
        return;
      }
      lastDotColor = color;
      nowDot.style.background = color;
      nowDot.style.boxShadow = `0 0 8px ${color}`;
    }

    function measure(force: boolean): void {
      const docH = document.documentElement.scrollHeight || document.body.scrollHeight || 0;
      const winW = window.innerWidth || 0;
      if (stepNodes?.length !== steps.length || steps.some((el, i) => el !== stepNodes[i])) {
        rebuildStepTargets();
        lastStep = -1;
        force = true;
      }
      if (
        !force &&
        cachedYs.length === stepTargets.length &&
        (isResizing || (docH === cachedDocH && winW === cachedWinW))
      ) {
        return;
      }
      cachedDocH = docH;
      cachedWinW = winW;
      const sy = _getWindowScrollY();
      cachedYs = stepTargets.map((s, idx) => {
        if (idx === 0) {
          return 0;
        }
        // RED (and any future battle-only stop) uses data-sec="boss-…"  -  prefer that block over the chapter shell
        const secId = s.el.dataset['sec'];
        if (secId && String(secId).startsWith('boss-')) {
          if (!s.bossEl || !s.bossEl.isConnected) {
            s.bossEl =
              document.getElementById(secId) ||
              (s.el.dataset['boss'] ? document.getElementById(`boss-${s.el.dataset['boss']}`) : null);
          }
          if (s.bossEl && s.bossEl.isConnected) {
            return Math.max(0, s.bossEl.getBoundingClientRect().top + sy);
          }
        }
        if ((!s.secEl || !s.secEl.isConnected) && secId) {
          s.secEl = document.getElementById(secId);
        }
        if (s.secEl && s.secEl.isConnected) {
          return Math.max(0, s.secEl.getBoundingClientRect().top + sy);
        }
        const fbId = s.el.dataset['fallbackSec'];
        const fbEl = fbId ? document.getElementById(fbId) : null;
        if (fbEl && fbEl.isConnected) {
          const r = fbEl.getBoundingClientRect();
          return Math.max(0, r.top + sy + r.height * 0.65);
        }
        return Infinity;
      });
      cachedLocTops = allLocs.map((loc) =>
        loc.el && loc.el.isConnected ? loc.el.getBoundingClientRect().top + sy : Infinity,
      );

      const track = fillEl.parentElement;
      if (track && steps.length > 1) {
        // Phase 1: pure layout reads before writing track styles.
        cachedCenters = steps.map((st) => st.offsetLeft + st.offsetWidth / 2);
        const firstC = cachedCenters[0] ?? 0;
        const lastC = cachedCenters.at(-1) ?? 0;
        const hasSpan = lastC > firstC;
        const nextLeft = hasSpan ? firstC : track.offsetLeft;
        const nextW = hasSpan ? lastC - firstC : Math.max(1, track.offsetWidth);
        // Phase 2: pure DOM writes.
        if (hasSpan) {
          track.style.left = `${firstC.toFixed(1)}px`;
          track.style.right = 'auto';
          track.style.width = `${(lastC - firstC).toFixed(1)}px`;
        }
        cachedTrackLeft = nextLeft;
        cachedTrackW = nextW;
        cachedHasSpan = hasSpan;
        // Reveal only after left/width are set so the CSS fallback does not flash a shorter track.
        track.classList.add('is-ready');
      }
    }

    // Click or tap the guide track: inverse of update()'s fill mapping.
    function trackXToScrollY(x: number): number | null {
      measure(false);
      const n = cachedYs.length;
      if (n < 2 || cachedCenters.length !== n) {
        return null;
      }
      const ys = cachedYs;
      const hdrOff = getStickyHeaderOffset();
      const maxScrollY = Math.max(0, (document.documentElement.scrollHeight || 0) - (window.innerHeight || 900));
      const c = cachedCenters;
      if (x <= (c[0] ?? 0)) {
        return 0;
      }
      // Last milestone is Trainer Red  -  selecting it lands on the battle, not the page footer
      const lastCenter = c[n - 1] ?? 0;
      const lastY = ys[n - 1] ?? Infinity;
      if (x >= lastCenter) {
        if (!Number.isFinite(lastY)) {
          return maxScrollY;
        }
        return Math.max(0, Math.min(maxScrollY, Math.round(lastY - hdrOff)));
      }
      let i = 0;
      while (i < n - 2 && x > (c[i + 1] ?? 0)) {
        i++;
      }
      const ci = c[i] ?? 0;
      const ciNext = c[i + 1] ?? ci;
      const f = Math.max(0, Math.min(1, (x - ci) / Math.max(1, ciNext - ci)));
      let sy: number;
      if (i === 0) {
        sy = f * Math.max(1, (ys[1] ?? 0) - hdrOff);
      } else {
        const yi = ys[i] ?? Infinity;
        const yiNext = ys[i + 1] ?? Infinity;
        if (!Number.isFinite(yi) || !Number.isFinite(yiNext)) {
          return null;
        }
        sy = yi + f * (yiNext - yi) - hdrOff;
      }
      return Math.max(0, Math.min(maxScrollY, Math.round(sy)));
    }

    let pendingSeek = 0;
    let seekX = 0;
    const paintSeek = (x: number): void => {
      if (!isHtmlElement(fill) || cachedCenters.length < 2 || cachedTrackW <= 1) {
        return;
      }
      const px = Math.max(0, Math.min(cachedTrackW, x - cachedTrackLeft));
      fill.style.transform = `scaleX(${(px / cachedTrackW).toFixed(4)})`;
      let best = 0;
      for (let i = 0; i < cachedCenters.length; i++) {
        if ((cachedCenters[i] ?? Infinity) <= x + 0.5) {
          best = i;
        }
      }
      if (lastStep !== best) {
        lastStep = best;
        steps.forEach((step, index) => {
          if (index === best) {
            step.setAttribute('aria-current', 'step');
          } else {
            step.removeAttribute('aria-current');
          }
          step.classList.toggle('current', index === best);
          step.classList.toggle('passed', index < best);
        });
      }
    };
    const cancelSeek = (): void => {
      pendingSeek = 0;
    };
    (function bindTrackClicks(): void {
      const bar = document.querySelector('#journey-bar');
      const inner = document.querySelector('#journey-inner') || bar;
      if (!bar || !inner) {
        return;
      }

      // Viewport→content: getBoundingClientRect already reflects bar.scrollLeft.
      const contentX = (clientX: number): number => clientX - inner.getBoundingClientRect().left;
      const seek = async (x: number): Promise<void> => {
        seekX = x;
        measure(false);
        if (sstate.guidePages) {
          const closest = cachedCenters.reduce(
            (best, center, i) => (Math.abs(center - x) < Math.abs((cachedCenters[best] ?? 0) - x) ? i : best),
            0,
          );
          const secTarget = steps[closest]?.dataset['sec'];
          if (secTarget) {
            ctx.scroll.scrollToAnchor(secTarget, { milestone: true, behavior: 'instant', updateHash: true });
          }
          return;
        }
        const next = cachedCenters.findIndex((center) => center > x);
        const section = stepTargets[next < 0 ? stepTargets.length - 1 : Math.max(0, next - 1)]?.secEl;
        if (section?.dataset['chunk']) {
          prefetchSectionChunk(section.dataset['chunk']);
        }
        paintSeek(x);
        const token = ++sstate.anchorJumpToken;
        pendingSeek = token;
        const current = (): boolean => !signal.aborted && token === sstate.anchorJumpToken && appState.view === 'guide';
        // A seek prepares content far outside the current viewport. Protect it
        // from the same eviction pass that chapter links already defer.
        sstate.pendingLandingToken = token;
        let y: number | null;
        try {
          y = await Effect.runPromise(ctx.scroll.prepareGuideLanding(() => trackXToScrollY(x), current));
        } finally {
          if (sstate.pendingLandingToken === token) {
            sstate.pendingLandingToken = null;
          }
          if (pendingSeek === token) {
            pendingSeek = 0;
          }
        }
        if (!current() || y === null) {
          return;
        }
        sstate.scrollDir = 0;
        sstate.scrollVelocity = 0;
        ctx.scroll.setFastScrolling(false);
        window.scrollTo({ top: y, behavior: 'instant' });
        sstate.lastScrollY = _getWindowScrollY();
        sstate.lastScrollTs = performance.now();
        ctx.scroll.syncStickyCardTitles();
        ctx.virtualizer.scheduleFlushVisibleLazy();
        ctx.virtualizer.scheduleMountDrain();
        update(true, true);
      };
      // Keep an earlier chapter at its original height until the click. If
      // the pointer leaves, restore normal flow and preserve the reader's spot.
      let intentTimer: ReturnType<typeof setTimeout> | undefined;
      let intentId = 0;
      const staged = new Map<HTMLElement, { height: string; overflow: string }>();
      const cancelIntent = (): void => {
        clearTimeout(intentTimer);
        intentId++;
        for (const [chapter, style] of staged) {
          const before = chapter.getBoundingClientRect();
          Object.assign(chapter.style, style);
          if (before.height && before.bottom <= 0) {
            // The browser may already have anchored the viewport. Correct
            // only the remaining displacement, not the full height change.
            const delta = chapter.getBoundingClientRect().bottom - before.bottom;
            if (Math.abs(delta) > 1) {
              window.scrollBy({ top: delta, behavior: 'instant' });
              sstate.lastScrollY = window.scrollY;
              sstate.lastScrollTs = performance.now();
            }
          }
        }
        staged.clear();
      };
      const warmMilestone = (event: Event): void => {
        const step = isElement(event.target) ? event.target.closest('.j-step') : null;
        const relRaw =
          'relatedTarget' in event ? (event as { relatedTarget?: EventTarget | null }).relatedTarget : null;
        const related = isNode(relRaw) ? relRaw : null;
        const pointerType = 'pointerType' in event && typeof event.pointerType === 'string' ? event.pointerType : '';
        if (
          !isHtmlElement(step) ||
          (related && step.contains(related)) ||
          pointerType === 'touch' ||
          appState.view !== 'guide'
        ) {
          return;
        }
        const secId = step.dataset['sec'];
        const chapter = secId ? document.getElementById(secId) : null;
        if (sstate.guidePages) {
          if (chapter?.dataset['chunk'] && !ctx.nav.connection?.saveData) {
            prefetchSectionChunk(chapter.dataset['chunk']);
          }
          return;
        }
        if (!chapter?.matches('section.chapter') || ctx.nav.connection?.saveData) {
          return;
        }
        if (staged.has(chapter)) {
          return;
        }
        cancelIntent();
        const intent = intentId;
        const current = (): boolean => {
          if (intent !== intentId || appState.view !== 'guide' || !chapter.isConnected || sstate.isFastScrolling) {
            return false;
          }
          const rect = chapter.getBoundingClientRect();
          return rect.top >= innerHeight || rect.bottom <= 0;
        };
        const prepare = async (): Promise<void> => {
          if (!current()) {
            return;
          }
          const url = chapter.dataset['chunk'];
          if (url) {
            // A speculative failure must never show the route's retry UI.
            await fetchSectionChunk(url);
            if (!current() || chapter.dataset['chunk'] !== url) {
              return;
            }
            ctx.scroll.reserveChapter(chapter, staged);
            await ctx.scroll.hydrateSection(chapter, { intent: true });
          }
          if (!current()) {
            return;
          }
          // Tall windows can include the first route map. Prepare that one
          // block only when it will be visible under the sticky header.
          const first = chapter.querySelector('.vblock');
          const top = _computeAnchorY(chapter, {}) - window.scrollY;
          if (
            isHtmlElement(first) &&
            !first.dataset['vbMounted'] &&
            first.getBoundingClientRect().top < top + innerHeight
          ) {
            ctx.scroll.reserveChapter(chapter, staged);
            await ctx.virtualizer.mountVBlock(first, { intent: true, skipAnchor: staged.has(chapter) });
          }
          if (!current()) {
            return;
          }
          const bottom = _computeAnchorY(chapter, {}) - window.scrollY + innerHeight;
          const images = [...chapter.querySelectorAll('img')].filter((img) => {
            const box = img.getBoundingClientRect();
            return box.height && box.top < bottom;
          });
          for (const img of images) {
            if (img.matches('[data-map],[data-mon],[data-trspr],[data-item]')) {
              ctx.virtualizer.hydrateImgEl(img);
            }
            if (img.getAttribute('src') && !img.complete) {
              img.loading = 'eager';
              img.decode().catch(() => {});
            }
          }
        };
        const warm = (): void => {
          void prepare().catch(() => {});
        };
        if (event.type === 'pointerdown') {
          const pe = event as PointerEvent;
          if (pe.button === 0 && pe.isPrimary) {
            warm();
          }
        } else {
          intentTimer = setTimeout(warm, 120);
        }
      };
      bar.addEventListener('pointerover', warmMilestone, { signal });
      bar.addEventListener('focusin', warmMilestone, { signal });
      bar.addEventListener('pointerdown', warmMilestone, { signal });
      bar.addEventListener(
        'pointerout',
        (event) => {
          const pe = event as PointerEvent;
          const rel = isNode(pe.relatedTarget) ? pe.relatedTarget : null;
          if (!isElement(pe.target) || !pe.target.closest('.j-step')?.contains(rel)) {
            cancelIntent();
          }
        },
        { signal },
      );
      window.addEventListener('wheel', cancelIntent, { passive: true, signal });
      window.addEventListener('resize', cancelIntent, { signal });
      window.addEventListener(
        'keydown',
        (event) => {
          if (event.key !== 'Enter') {
            cancelIntent();
          }
        },
        { signal },
      );
      window.addEventListener('touchstart', cancelIntent, { passive: true, signal });
      bar.addEventListener('focusout', cancelIntent, { signal });
      signal.addEventListener('abort', cancelIntent, { once: true });
      // A native touch pan cancels the pointer. A mouse drag can still produce
      // a click on the common ancestor of its endpoints. Ignore that click.
      let press: { x: number; y: number } | null = null;
      bar.addEventListener(
        'pointerdown',
        (event) => {
          const pe = event as PointerEvent;
          if (pe.isPrimary) {
            press = { x: pe.clientX, y: pe.clientY };
          }
        },
        { passive: true, signal },
      );
      bar.addEventListener(
        'pointercancel',
        () => {
          press = null;
          cancelIntent();
        },
        { passive: true, signal },
      );
      // Milestone chips: native hash scroll ignores sticky offset / lazy settle and leaves the
      // fill parked on the previous step ("just before 3"). Route through ctx.scroll.scrollToAnchor instead.
      bar.addEventListener(
        'click',
        (event) => {
          const e = event as MouseEvent;
          if (appState.view !== 'guide') {
            return;
          }
          const start = press;
          press = null;
          if (e.detail && (!start || Math.hypot(e.clientX - start.x, e.clientY - start.y) > 8)) {
            e.preventDefault();
            e.stopPropagation();
            return;
          }
          const step = isElement(e.target) ? e.target.closest?.('.j-step') : null;
          // The padded milestone buttons touch at tablet widths. Keep the line between dots seekable.
          const dot = step?.querySelector('.j-dot')?.getBoundingClientRect();
          const betweenDots =
            e.detail &&
            dot &&
            Math.abs(e.clientY - dot.top - dot.height / 2) <= 2 &&
            (e.clientX < dot.left || e.clientX > dot.right);
          if (!isHtmlElement(step) || betweenDots) {
            if (e.detail) {
              e.preventDefault();
              e.stopPropagation();
              cancelIntent();
              void seek(contentX(e.clientX));
            }
            return;
          }
          const raw = step.getAttribute('href') || '';
          const id = (step.dataset['sec'] || raw.replace(/^#/, '') || '').trim();
          if (!id) {
            return;
          }
          e.preventDefault();
          e.stopPropagation();
          const chapter = document.getElementById(id);
          if (chapter && staged.has(chapter)) {
            Object.assign(chapter.style, staged.get(chapter));
            staged.delete(chapter);
          }
          cancelIntent();
          if (typeof ctx.scroll.scrollToAnchor === 'function') {
            ctx.scroll.scrollToAnchor(id, {
              milestone: true,
              behavior: scrollBehavior(),
              centerIfSmall: false,
              updateHash: true,
            });
          }
        },
        { signal },
      );
      globalThis.addEventListener('wheel', cancelSeek, { passive: true, signal });
      globalThis.addEventListener('keydown', cancelSeek, { signal });
      signal.addEventListener('abort', cancelSeek, { once: true });
      globalThis.addEventListener('pointerdown', cancelSeek, { passive: true, signal });
    })();

    function update(forceMeasure: boolean, instantScroll: boolean): void {
      raf = 0;
      if (sstate.isBootHydrating || signal.aborted) {
        return;
      }
      const sy = _getWindowScrollY();
      const btt = document.getElementById('btt-btn');
      if (btt) {
        btt.classList.toggle('show', sy > 560);
      }
      const curView = document.documentElement.dataset['view'] || 'guide';
      if (curView !== 'guide') {
        lastDotColor = '';
        return;
      }
      measure(Boolean(forceMeasure));
      const headerHeight = sstate.lastTopbarH > 0 ? sstate.lastTopbarH : getTopbarHeight();
      const hdrOff = computeStickyHeaderOffset(headerHeight);
      // Chapters dock via scroll-margin ≈ topbar−14; spy used topbar+12 and needed a wide slop.
      // Match the chapter land offset so a chip jump isn't stuck on the previous step.
      const spySlop = Math.max(24, Math.round(hdrOff - headerHeight + 18));
      const y = sy <= 2 ? 0 : sy + hdrOff;
      const ys = cachedYs;
      const n = ys.length;

      // Continuous smooth yellow progress fill from pixel 0 (Intro) through every milestone dot to End
      const maxScrollY = Math.max(
        1,
        (document.documentElement.scrollHeight || document.body.scrollHeight || 0) - (window.innerHeight || 900),
      );
      const atBottom = sy >= maxScrollY - 6;
      let prog: number;
      let curIdx = 0;
      if (sstate.guidePages && curView === 'guide') {
        curIdx = sstate.guidePages.index;
      } else if (atBottom) {
        curIdx = n - 1;
      } else {
        for (let i = 0; i < n; i++) {
          if (y + spySlop >= (ys[i] ?? Infinity)) {
            curIdx = i;
          }
        }
      }
      if (sstate.guidePages && curView === 'guide') {
        prog = curIdx + (curIdx < n - 1 ? Math.min(1, Math.max(0, sy / Math.max(1, maxScrollY))) : 0);
      } else if (curIdx >= n - 1) {
        prog = n - 1;
      } else if (curIdx === 0) {
        const seg = Math.max(1, (ys[1] ?? 0) - hdrOff);
        const frac = Math.max(0, Math.min(1, sy / seg));
        prog = frac;
      } else {
        const curY = ys[curIdx] ?? 0;
        const seg = Math.max(1, (ys[curIdx + 1] ?? curY) - curY);
        const frac = Math.max(0, Math.min(1, (y - curY) / seg));
        prog = curIdx + frac;
      }

      let fillRatio: number;
      if (cachedHasSpan && cachedCenters.length === n && cachedTrackW > 1 && n > 1) {
        const i0 = Math.max(0, Math.min(n - 1, Math.floor(prog)));
        const i1 = Math.min(n - 1, i0 + 1);
        const f = prog - i0;
        const c0 = cachedCenters[i0] ?? 0;
        const c1 = cachedCenters[i1] ?? c0;
        const px = Math.max(0, Math.min(cachedTrackW, c0 + (c1 - c0) * f - cachedTrackLeft));
        fillRatio = px / cachedTrackW;
      } else {
        fillRatio = n > 1 ? Math.max(0, Math.min(1, prog / (n - 1))) : 0;
      }
      // Keep the clicked position visible until its destination is ready.
      if (pendingSeek !== sstate.anchorJumpToken) {
        pendingSeek = 0;
      }
      if (isHtmlElement(fill)) {
        if (pendingSeek !== 0) {
          const px = Math.max(0, Math.min(cachedTrackW, seekX - cachedTrackLeft));
          fill.style.transform = `scaleX(${(cachedTrackW > 1 ? px / cachedTrackW : fillRatio).toFixed(4)})`;
        } else if (!cachedHasSpan) {
          fill.style.width = '';
          fill.style.transform = `scaleX(${fillRatio.toFixed(4)})`;
        } else if (sstate.guidePages) {
          // The dock is hidden in other views. Use the painted width on Safari
          // so returning to Intro cannot reuse a previously scaled fill layer.
          fill.style.transform = 'none';
          fill.style.width = (fillRatio * 100).toFixed(2) + '%';
        } else {
          fill.style.transform = `scaleX(${fillRatio.toFixed(4)})`;
        }
      }

      // Highlight current location across chapters + appendices + Pokédex
      let best: { title: string; color: string } | null | undefined = null;
      let bestTop = -Infinity;
      for (let i = 0; i < allLocs.length; i++) {
        const top = cachedLocTops[i] ?? Infinity;
        if (top <= sy + hdrOff + 6 && top >= bestTop) {
          bestTop = top;
          best = allLocs[i];
        }
      }
      if (sstate.guidePages && curView === 'guide') {
        best = stepTargets[curIdx];
      }
      const curStepEl = steps[curIdx];
      const stepChanged = lastStep !== curIdx;
      if (!pendingSeek && stepChanged) {
        lastStep = curIdx;
        steps.forEach((step, index) => {
          if (index === curIdx) {
            step.setAttribute('aria-current', 'step');
          } else {
            step.removeAttribute('aria-current');
          }
          step.classList.toggle('current', index === curIdx);
          step.classList.toggle('passed', index < curIdx);
        });
      }
      // Preserve manual horizontal scrolling across hydration and layout refreshes.
      if (
        stepChanged &&
        !pendingSeek &&
        jBar &&
        curStepEl &&
        !jBar.querySelector('.j-step:focus-visible') &&
        jBar.scrollWidth > jBar.clientWidth + 4
      ) {
        const targetLeft = Math.min(
          jBar.scrollWidth - jBar.clientWidth,
          Math.max(0, curStepEl.offsetLeft - jBar.clientWidth / 2 + curStepEl.offsetWidth / 2),
        );
        if (Math.abs(jBar.scrollLeft - targetLeft) > 36) {
          if (instantScroll || sstate.isFastScrolling) {
            jBar.scrollLeft = targetLeft;
          } else {
            jBar.scrollTo({ left: targetLeft, behavior: scrollBehavior() });
          }
          if (typeof ctx.modalShell.updateOneScrollEdge === 'function') {
            ctx.modalShell.updateOneScrollEdge(jBar);
          }
        }
      }
      // One page = one highlighted ctx.nav item: scrolling the Walkthrough never lights Reference / Types
      if (typesLink) {
        typesLink.classList.remove('active');
      }
      if (refBtn) {
        refBtn.classList.remove('active');
      }
      if (best && nowTxt && nowDot) {
        if (nowTxt.textContent !== best.title) {
          nowTxt.textContent = best.title;
        }
        setNowDotColor(best.color);
      } else if (nowTxt && nowDot && sy < 400) {
        if (nowTxt.textContent !== 'Map & Contents') {
          nowTxt.textContent = 'Map & Contents';
        }
        setNowDotColor('#fbbf24');
      }
    }
    function sched(): void {
      if (!raf) {
        raf = requestAnimationFrame(() => {
          update(false, false);
        });
      }
    }
    ctx.win._refreshJourneyBar = (instant?: boolean, resetSelection = false): void => {
      if (resetSelection) {
        pendingSeek = 0;
        lastStep = -1;
      }
      lastDotColor = '';
      update(true, Boolean(instant));
    };
    window.addEventListener('scroll', sched, { passive: true, signal });
    window.addEventListener(
      'resize',
      () => {
        isResizing = true;
        sched();
        if (resizeTimer) {
          clearTimeout(resizeTimer);
        }
        resizeTimer = window.setTimeout(() => {
          resizeTimer = 0;
          isResizing = false;
          if (signal.aborted) {
            return;
          }
          if (raf) {
            cancelAnimationFrame(raf);
            raf = 0;
          }
          raf = requestAnimationFrame(() => {
            update(true, false);
          });
        }, 100);
      },
      { passive: true, signal },
    );
    signal.addEventListener(
      'abort',
      () => {
        if (resizeTimer) {
          clearTimeout(resizeTimer);
          resizeTimer = 0;
        }
        if (raf) {
          cancelAnimationFrame(raf);
          raf = 0;
        }
      },
      { once: true },
    );
    window.addEventListener(
      'load',
      () => {
        if (!sstate.isBootHydrating) {
          update(true, false);
        }
      },
      { passive: true, signal },
    );
    window.addEventListener(
      'hashchange',
      () => {
        setTimeout(() => {
          update(false, false);
        }, 60);
      },
      { passive: true, signal },
    );
    if (!sstate.isBootHydrating) {
      update(true, true);
    }
  }

  let _savedGuideScrollY = 0;
  let _skipUrlWrite = false;

  function _writeViewUrl(view: ViewId, targetId: string): void {
    if (_skipUrlWrite) {
      return;
    }
    try {
      const route = routeFromViewTarget(view, targetId, getIdMapSync());
      const page = view === 'guide' && targetId ? sstate.guidePages?.pageFor(targetId) : undefined;
      writeRoute(route.view === 'guide' && page ? { ...route, page } : route, {
        replace: navigationId === 1,
        viewTransition: false,
      });
    } catch {
      // Ignore history API restrictions.
    }
  }

  // A user can enter through a standalone tool and open the guide later.
  let guideStarted = false;
  // Keep the serialized guide separate from the much smaller DOM window.
  // Two background reads at a time leave connection slots for visible assets.
  // The cover's start buttons and the pager's next chapter are the likely next taps.
  function warmLinkedChapters(): void {
    if (!sstate.guidePages || !canWarmGuideText()) {
      return;
    }
    const links = sstate.guidePages.index === 0 ? '.cover-actions a[data-guide-page]' : 'a.chapter-link.next';
    for (const link of document.querySelectorAll<HTMLElement>(links)) {
      // Checking the attribute avoids forcing a layout of the page that just opened.
      if (!link.closest('[hidden]')) {
        warmChapterPage(link.dataset['guidePage']);
      }
    }
  }
  async function warmPageText(chapter: Element, index: number): Promise<void> {
    if (sstate.guidePages?.index === index) {
      warmLinkedChapters();
    }
    if (innerWidth <= 768 || !canWarmGuideText()) {
      return;
    }
    for (const pack of sstate.sectionPacks[chapter.id] ?? []) {
      if (sstate.guidePages?.index !== index || appState.view !== 'guide' || document.hidden) {
        return;
      }
      try {
        await fetchBlockPack(pack.url);
      } catch {
        // Visible requests handle retry UI.
        return;
      }
    }
  }
  function canWarmGuideText(): boolean {
    const connection = ctx.nav.connection;
    return !(
      connection?.saveData ||
      /2g|3g/.test(connection?.effectiveType ?? '') ||
      (ctx.nav.deviceMemory && ctx.nav.deviceMemory <= 4)
    );
  }
  async function warmGuideText(): Promise<void> {
    if (!canWarmGuideText() || document.hidden || appState.view !== 'guide') {
      return;
    }
    // Artwork on the page comes before data for dialogs nobody has opened.
    await ensureSpritePackLoaded();
    warmLinkedChapters();
    if (document.hidden || appState.view !== 'guide') {
      return;
    }
    // The same resources are used by cold clicks, touch and keyboard opens.
    // Share the query cache with ctx.modalShell.prepareModal so input can join an in-flight
    // read. Finish those four requests before filling distant text packs.
    await Promise.allSettled([ensureDexLoaded(), ensureTutorsLoaded(), ensureWildHeldLoaded(), ensureTrMonsLoaded()]);
    // Phones can warm the detail dialogs without retaining the whole book.
    if (sstate.guidePages || innerWidth <= 768) {
      return;
    }
    const chapters = [...document.querySelectorAll('#view-guide > .chapter')].filter(
      (el): el is HTMLElement => isHtmlElement(el) && Boolean(sstate.guideMaps?.[el.id]),
    );
    const packs: string[] = [];
    async function readNext(): Promise<void> {
      while (appState.view === 'guide' && !document.hidden) {
        const chapter = chapters.shift();
        const url = chapter?.dataset['chunk'];
        try {
          if (chapter) {
            const entries = url ? (await fetchSectionChunk(url)).packs : sstate.sectionPacks[chapter.id];
            for (const pack of entries ?? []) {
              packs.push(pack.url);
            }
          } else {
            const nextPack = packs.shift();
            if (nextPack) {
              await fetchBlockPack(nextPack);
            } else {
              return;
            }
          }
        } catch {
          // Visible requests own retries and error UI.
        }
      }
    }
    void readNext();
    void readNext();
  }
  // Reference pages can use individual sprite URLs. Reserve the atlas and
  // map previews for the walkthrough, even when entered from a reference.
  const runWarmGuideText = (): void => {
    void warmGuideText();
  };
  const startGuideData = (view: ViewId): void => {
    if (view === 'ref') {
      prefetch(ensureCoreLoaded, ensureDexIndexLoaded, ensureIdMapLoaded);
      return;
    }
    if (guideStarted) {
      return;
    }
    guideStarted = true;
    if (window.requestIdleCallback) {
      window.requestIdleCallback(runWarmGuideText);
    } else {
      setTimeout(runWarmGuideText, 120);
    }
    prefetch(ensureCoreLoaded, ensureDexIndexLoaded, ensureMapLqipLoaded, ensureIdMapLoaded);
    ensureSpritePackLoaded()
      .then(() => {
        // Keep painted sprites in place while the archive finishes loading.
        document.querySelectorAll('img[data-mon],img[data-trspr],img[data-item]').forEach((img) => {
          if (!isHtmlImageElement(img)) {
            return;
          }
          if (img.dataset['hyd'] !== '1') {
            ctx.virtualizer.hydrateImgEl(img);
          } else if (
            img.src &&
            !img.src.startsWith('blob:') &&
            !img.src.endsWith('.gif') &&
            !(img.complete && img.naturalWidth > 0)
          ) {
            img.dataset['hyd'] = '';
            ctx.virtualizer.hydrateImgEl(img);
          }
        });
        _prewarmDexPage1Sprites();
      })
      .catch(() => {});
  };
  let navigationId = 0;
  function setGuideView(view: string, targetId?: string): void {
    ctx.scroll.cancelAnchorAdjust();
    ctx.modalShell.cancelPendingModal();
    ctx.modalShell.closeAllModals({ animate: false });
    const navigation = ++navigationId;
    const currentNavigation = (): boolean => navigation === navigationId;
    const next: ViewId =
      view === 'dex' ||
      view === 'ref' ||
      view === 'profile' ||
      view === 'patcher' ||
      view === 'map' ||
      view === 'methodology' ||
      view === 'credits' ||
      view === 'features'
        ? view
        : 'guide';
    const prev = document.documentElement.dataset['view'] || 'guide';
    const vGuide = document.querySelector('#view-guide');
    const vRef = document.querySelector('#view-ref');
    const vDex = document.querySelector('#view-dex');
    const vProf = document.querySelector('#view-profile');
    const vPatch = document.querySelector('#view-patcher');
    const vMethod = document.querySelector('#view-methodology');
    const vCred = document.querySelector('#view-credits');
    const vFeat = document.querySelector('#view-features');
    const vMap = document.querySelector('#view-map');
    const patchBtn = document.querySelector('#tb-patch-btn');
    const nowTxt = document.querySelector('#hdr-now-txt');
    const nowDot = document.querySelector('#hdr-now-dot');
    const typesLink = document.querySelector('#tb-types-link');
    const refBtn = document.querySelector('#tb-ref-btn');
    if (!isHtmlElement(vGuide) || !isHtmlElement(vDex)) {
      return;
    }

    const prevScrollY = window.scrollY || window.pageYOffset || document.documentElement.scrollTop || 0;
    if (prev === 'guide' && next !== 'guide') {
      _savedGuideScrollY = prevScrollY;
    }

    if (next === 'profile') {
      appState.activeToolPage = resolveToolPageId(targetId);
    }
    if (next === 'guide' || next === 'ref') {
      startGuideData(next);
    }
    sstate.scrollDir = 0;
    // Commit visibility, header dimensions, and scroll in one task before the next paint.
    if (sstate.guidePages && prev !== 'guide' && next === 'guide') {
      const fill = document.getElementById('journey-fill');
      if (fill) {
        fill.style.width = '0%';
      }
      for (const step of document.querySelectorAll('#journey-bar .j-step.current, #journey-bar .j-step.passed')) {
        step.classList.remove('current', 'passed');
        step.removeAttribute('aria-current');
      }
    }
    document.documentElement.dataset['view'] = next;
    appState.view = next;
    vGuide.hidden = next !== 'guide';
    if (isHtmlElement(vRef)) {
      vRef.hidden = next !== 'ref';
    }
    vDex.hidden = next !== 'dex';
    if (isHtmlElement(vProf)) {
      vProf.hidden = next !== 'profile';
    }
    if (isHtmlElement(vPatch)) {
      vPatch.hidden = next !== 'patcher';
    }
    if (isHtmlElement(vMethod)) {
      vMethod.hidden = next !== 'methodology';
    }
    if (isHtmlElement(vCred)) {
      vCred.hidden = next !== 'credits';
    }
    if (isHtmlElement(vFeat)) {
      vFeat.hidden = next !== 'features';
    }
    if (isHtmlElement(vMap)) {
      vMap.hidden = next !== 'map';
    }
    if (prev !== next) {
      const destination = document.getElementById(`view-${next}`);
      if (destination) {
        destination.tabIndex = -1;
        destination.focus({ preventScroll: true });
      }
    }
    ctx.scroll.syncHeaderOffsetVar();
    ctx.scroll.scheduleHeaderOffsetSync();

    if (patchBtn) {
      const inPatch = next === 'patcher';
      patchBtn.classList.toggle('active', inPatch);
      patchBtn.setAttribute('aria-pressed', inPatch ? 'true' : 'false');
    }

    if (next === 'features') {
      if (typesLink) {
        typesLink.classList.remove('active');
      }
      if (refBtn) {
        refBtn.classList.remove('active');
      }
      if (nowTxt && isHtmlElement(nowDot)) {
        nowTxt.textContent = 'Features';
        nowDot.style.background = '#38bdf8';
        nowDot.style.boxShadow = '0 0 8px #38bdf8';
      }
      const featSubTarget = targetId?.startsWith('features-') ? targetId : '';
      if (featSubTarget) {
        requestAnimationFrame(() => {
          if (currentNavigation()) {
            ctx.scroll.scrollToAnchor(featSubTarget, { behavior: 'instant', centerIfSmall: false, updateHash: false });
          }
        });
      } else {
        window.scrollTo({ top: 0, behavior: 'instant' });
      }
      if (sstate.isBootHydrating) {
        ctx.scroll.finishBootHashReveal();
      }
      _writeViewUrl('features', featSubTarget || '');
    } else if (next === 'credits' || next === 'methodology') {
      if (typesLink) {
        typesLink.classList.remove('active');
      }
      if (refBtn) {
        refBtn.classList.remove('active');
      }
      if (nowTxt && isHtmlElement(nowDot)) {
        nowTxt.textContent = next === 'methodology' ? 'Vol. II Methodology' : 'Credits & Attributions';
        nowDot.style.background = '#fbbf24';
        nowDot.style.boxShadow = '0 0 8px #fbbf24';
      }
      const infoTarget = targetId?.startsWith(next + '-') ? targetId : '';
      const loadInfo = next === 'methodology' ? ctx.loaders.ensureMethodologyLoaded : ctx.loaders.ensureCreditsLoaded;
      loadInfo()
        .then(() => {
          if (infoTarget) {
            requestAnimationFrame(() => {
              if (currentNavigation()) {
                ctx.scroll.scrollToAnchor(infoTarget, { behavior: 'instant', centerIfSmall: false, updateHash: false });
              }
            });
          }
        })
        .catch(() => {});
      if (!infoTarget) {
        window.scrollTo({ top: 0, behavior: 'instant' });
      }
      if (sstate.isBootHydrating) {
        ctx.scroll.finishBootHashReveal();
      }
      _writeViewUrl(next, infoTarget || '');
    } else if (next === 'map') {
      // Mobile World Map page (/map)  -  the desktop modal is opened directly, not via a view
      if (typesLink) {
        typesLink.classList.remove('active');
      }
      if (refBtn) {
        refBtn.classList.remove('active');
      }
      if (nowTxt && isHtmlElement(nowDot)) {
        nowTxt.textContent = 'World Map';
        nowDot.style.background = '#ffbd31';
        nowDot.style.boxShadow = '0 0 8px #ffbd31';
      }
      window.scrollTo({ top: 0, behavior: 'instant' });
      if (sstate.isBootHydrating) {
        ctx.scroll.finishBootHashReveal();
      }
      _writeViewUrl('map', '');
    } else if (next === 'patcher') {
      if (typesLink) {
        typesLink.classList.remove('active');
      }
      if (refBtn) {
        refBtn.classList.remove('active');
      }
      if (nowTxt && isHtmlElement(nowDot)) {
        nowTxt.textContent = '3DS CIA & ROM Patcher';
        nowDot.style.background = '#fbbf24';
        nowDot.style.boxShadow = '0 0 8px #fbbf24';
      }
      ctx.loaders.ensurePatcherLoaded().catch(() => {});
      window.scrollTo({ top: 0, behavior: 'instant' });
      if (sstate.isBootHydrating) {
        ctx.scroll.finishBootHashReveal();
      }
      _writeViewUrl('patcher', '');
    } else if (next === 'profile') {
      const toolPage = appState.activeToolPage;
      const toolDef = TOOL_PAGE_BY_ID[toolPage] || null;
      if (typesLink) {
        typesLink.classList.remove('active');
      }
      if (refBtn) {
        refBtn.classList.remove('active');
      }
      if (nowTxt && isHtmlElement(nowDot)) {
        nowTxt.textContent = toolDef ? toolDef.shortTitle : 'Tools';
        nowDot.style.background = '#38bdf8';
        nowDot.style.boxShadow = '0 0 8px #38bdf8';
      }
      ctx.loaders
        .ensureProfileLoaded()
        .then(() => {
          if (vProf && currentNavigation()) {
            ctx.modalShell.syncScrollEdgeFades(vProf);
          }
        })
        .catch(() => {});
      window.scrollTo({ top: 0, behavior: 'instant' });
      if (sstate.isBootHydrating) {
        ctx.scroll.finishBootHashReveal();
      }
      _writeViewUrl('profile', toolPage);
      requestAnimationFrame(() => {
        if (vProf) {
          ctx.modalShell.syncScrollEdgeFades(vProf);
        }
      });
    } else if (next === 'dex') {
      if (typesLink) {
        typesLink.classList.remove('active');
      }
      if (refBtn) {
        refBtn.classList.remove('active');
      }
      if (nowTxt && isHtmlElement(nowDot)) {
        nowTxt.textContent = 'Volume 2 · National Pokédex';
        nowDot.style.background = '#34d399';
        nowDot.style.boxShadow = '0 0 8px #34d399';
      }
      if (!dexIdxReady) {
        ensureDexIndexLoaded()
          .then(() => {
            appState.dexIdxReady = true;
          })
          .catch(() => {});
      }

      if (prevScrollY > 0) {
        window.scrollTo({ top: 0, behavior: 'instant' });
      }
      if (sstate.isBootHydrating) {
        ctx.scroll.finishBootHashReveal();
      }
      requestAnimationFrame(() => {
        const rail = vDex.querySelector('.dex-chip-rail');
        if (rail) {
          ctx.modalShell.syncScrollEdgeFades(rail.parentElement || rail);
        }
      });

      _writeViewUrl('dex', '');
    } else if (next === 'ref') {
      const cleanTgt = (targetId || '').replace(/^#/, '');
      const pageId = resolveRefPageId(cleanTgt, getIdMapSync());
      const pageDef = pageId ? REF_PAGE_BY_ID[pageId] : null;
      appState.activeRefPage = pageId;
      if (typesLink) {
        typesLink.classList.remove('active');
      }
      if (refBtn) {
        refBtn.classList.add('active');
      }
      if (nowTxt && isHtmlElement(nowDot)) {
        nowTxt.textContent = pageDef ? pageDef.shortTitle : 'Reference & Appendices';
        nowDot.style.background = '#a855f7';
        nowDot.style.boxShadow = '0 0 8px #a855f7';
      }
      _writeViewUrl('ref', cleanTgt || pageId || '');
      if (pageDef) {
        // Synchronously reveal the active appendix section so sub-anchor measurement never sees hidden=true before Svelte flushes
        if (vRef) {
          vRef.querySelectorAll('section[id]').forEach((s) => {
            if (isHtmlElement(s)) {
              s.hidden = s.id !== pageDef.sectionId;
            }
          });
        }
        const secEl = document.getElementById(pageDef.sectionId);
        if (secEl) {
          secEl.hidden = false;
          if (pageDef.parityCardId) {
            secEl.dataset['parityPage'] = pageDef.parityCardId;
          } else if (secEl.id === 'app-parity-ref') {
            delete secEl.dataset['parityPage'];
          }
        }
        const isSubAnchor = cleanTgt && cleanTgt !== pageId && cleanTgt !== pageDef.sectionId;
        window.scrollTo({ top: 0, behavior: 'instant' });
        const finishRefOpen = (): void => {
          if (!currentNavigation()) {
            return;
          }
          if (isSubAnchor) {
            ctx.modalShell.ensureTargetVisibleInRef(cleanTgt);
            if (cleanTgt.startsWith('tutor-') || cleanTgt.startsWith('fac-')) {
              window.dispatchEvent(new CustomEvent('bb2:ref-subtarget', { detail: { id: cleanTgt } }));
              if (sstate.isBootHydrating) {
                ctx.scroll.finishBootHashReveal();
              }
            } else {
              ctx.scroll.scrollToAnchor(cleanTgt, {
                behavior: 'instant',
                centerIfSmall: true,
                flashClass: 'warp-jump-hi',
                updateHash: false,
                isBoot: sstate.isBootHydrating,
              });
            }
          } else {
            window.scrollTo({ top: 0, behavior: 'instant' });
            if (sstate.isBootHydrating) {
              ctx.scroll.finishBootHashReveal();
            }
          }
          if (vRef) {
            ctx.modalShell.syncScrollEdgeFades(vRef);
          }
        };
        if (secEl && secEl.classList.contains('lazy-sec')) {
          ctx.scroll
            .hydrateSection(secEl, { skipAnchor: true, force: true })
            .then(() => {
              requestAnimationFrame(finishRefOpen);
            })
            .catch(finishRefOpen);
        } else {
          requestAnimationFrame(finishRefOpen);
        }
      } else {
        window.scrollTo({ top: 0, behavior: 'instant' });
        if (sstate.isBootHydrating) {
          ctx.scroll.finishBootHashReveal();
        }
      }
      requestAnimationFrame(() => {
        if (vRef) {
          ctx.modalShell.syncScrollEdgeFades(vRef);
        }
        if (!sstate.isBootHydrating && ctx.win._refreshJourneyBar) {
          ctx.win._refreshJourneyBar();
        }
      });
    } else {
      const openGuideTarget = (): void => {
        const destination = targetId || vGuide.dataset['milestone'];
        _writeViewUrl('guide', destination && destination !== 'top' && destination !== 'view-guide' ? destination : '');
        if (targetId === 'top' || targetId === 'view-guide') {
          ctx.scroll.selectGuidePage('view-guide');
          window.scrollTo({ top: 0, behavior: 'instant' });
          document.documentElement.scrollTop = 0;
          document.body.scrollTop = 0;
          // The dock retains the previous chapter while hidden. Reset it before
          // painting the cover, even when the browser delays its scroll event.
          if (!sstate.isBootHydrating) {
            ctx.win._refreshJourneyBar?.(true, true);
          }
          if (sstate.isBootHydrating) {
            ctx.scroll.finishBootHashReveal();
          }
        } else if (targetId) {
          const isVol3WalkthroughTarget = isVol3WalkthroughAnchor(targetId);
          const needsEditionFlip = isVol3WalkthroughTarget && appState.edition !== 'vol3';
          const isBlock =
            targetId.startsWith('zone-') ||
            targetId.startsWith('ch-') ||
            isVol3WalkthroughTarget ||
            targetId.startsWith('app-') ||
            targetId.startsWith('boss-') ||
            targetId.startsWith('enc-card-') ||
            targetId.startsWith('gift-') ||
            targetId === 'join-avenue';
          const doScroll = (): void => {
            ctx.scroll.scrollToAnchor(targetId, {
              behavior: 'instant',
              centerIfSmall: !isBlock,
              isBoot: sstate.isBootHydrating,
            });
          };
          if (needsEditionFlip) {
            void setGuideEdition('vol3').then(() => requestAnimationFrame(() => requestAnimationFrame(doScroll)));
          } else {
            doScroll();
          }
        } else {
          window.scrollTo({ top: _savedGuideScrollY, behavior: 'instant' });
          if (sstate.isBootHydrating) {
            ctx.scroll.finishBootHashReveal();
          }
        }
        requestAnimationFrame(() => {
          ctx.virtualizer.flushVisibleLazy();
          if (!sstate.isBootHydrating && ctx.win._refreshJourneyBar) {
            ctx.win._refreshJourneyBar();
          }
        });
      };
      openGuideTarget();
      if (sstate.guidePages && prev !== 'guide' && !sstate.isBootHydrating) {
        ctx.win._refreshJourneyBar?.(true, true);
      }
    }
    sstate.lastScrollY = window.scrollY || window.pageYOffset || 0;
    sstate.lastScrollTs = performance.now();
  }
  function toggleDexView(): void {
    setGuideView(document.documentElement.dataset['view'] === 'dex' ? 'guide' : 'dex');
  }
  function toggleProfileView(): void {
    const isSyncActive = document.documentElement.dataset['view'] === 'profile' && appState.activeToolPage === 'sync';
    if (isSyncActive) {
      setGuideView('guide');
    } else {
      setGuideView('profile', 'sync');
    }
  }
  function togglePatcherView(): void {
    setGuideView(document.documentElement.dataset['view'] === 'patcher' ? 'guide' : 'patcher');
  }
  function toggleCreditsView(): void {
    setGuideView(document.documentElement.dataset['view'] === 'credits' ? 'guide' : 'credits');
  }
  function toggleFeaturesView(): void {
    setGuideView(document.documentElement.dataset['view'] === 'features' ? 'guide' : 'features');
  }

  function _applyRoute(route: GuideRoute, { fromPop = false }: { fromPop?: boolean } = {}): void {
    if (route.view === 'guide' && route.edition && route.edition !== appState.edition) {
      const href = location.href;
      void setGuideEdition(route.edition).then(() =>
        requestAnimationFrame(() => {
          if (location.href === href && appState.edition === route.edition) {
            _applyRoute(route, { fromPop });
          }
        }),
      );
      return;
    }
    if (route.view === 'guide' && route.page && route.anchor && sstate.guidePages) {
      const { page, anchor } = route;
      const owner = sstate.guidePages.pageFor(anchor);
      if (owner !== page) {
        const href = location.href;
        const fallback = () => {
          if (location.href !== href) {
            return;
          }
          const chapter = { ...route, anchor: page };
          writeRoute(chapter, { replace: true });
          _applyRoute(chapter, { fromPop: true });
        };
        if (owner || viewForAnchor(anchor) !== 'guide') {
          fallback();
        } else {
          // A later chapter's virtualized cards may have no DOM owner until hydrated.
          void ctx.scroll.ensureTargetHydratedAsync(anchor).then((target) => {
            if (location.href !== href) {
              return;
            }
            if (target && sstate.guidePages?.pageFor(anchor) === page) {
              _applyRoute(route, { fromPop });
            } else {
              fallback();
            }
          }, fallback);
        }
        return;
      }
    }
    ctx.modalShell.closeAllModals({ animate: false });
    const { view, targetId } = routeToViewTarget(route);
    const curView = document.documentElement.dataset['view'] || 'guide';
    if (fromPop) {
      _skipUrlWrite = true;
    }
    try {
      if (sstate.guidePages && view === 'guide' && !targetId && fromPop) {
        setGuideView('guide', 'top');
      } else if (
        view === 'guide' &&
        targetId &&
        curView === 'guide' &&
        !(isVol3WalkthroughAnchor(targetId) && appState.edition !== 'vol3')
      ) {
        ctx.scroll.scrollToAnchor(targetId, { behavior: 'instant', updateHash: false });
      } else if (
        route.view === 'ref' &&
        targetId &&
        curView === 'ref' &&
        route.anchor &&
        route.page === appState.activeRefPage
      ) {
        ctx.scroll.scrollToAnchor(targetId, { behavior: 'instant', updateHash: false });
      } else {
        setGuideView(view, targetId);
      }
    } finally {
      _skipUrlWrite = false;
    }
  }

  function initTocMapSync(): void {
    const toc = document.querySelector('#toc');
    if (!isHtmlElement(toc) || toc.dataset['tocBound']) {
      return;
    }
    toc.dataset['tocBound'] = '1';
    toc.addEventListener('click', (event) => {
      const control = isElement(event.target)
        ? event.target.closest<HTMLElement>('.map-expand-btn, .map-trails')
        : null;
      if (control) {
        ctx.modalState.wmSavedScrollY = window.scrollY;
        const region = control.dataset['region'];
        const bounds = control.getBoundingClientRect();
        appState.mapPoint =
          region && event.detail && control.classList.contains('map-trails')
            ? {
                region,
                x: (event.clientX - bounds.left) / bounds.width,
                y: (event.clientY - bounds.top) / bounds.height,
              }
            : null;
        ctx.win.openWorldMapModal?.(region);
      }
    });
    const highlight = (event: Event) => {
      const link = isElement(event.target) ? event.target.closest<HTMLElement>('[data-pin]') : null;
      const pin = link?.dataset['pin'];
      if (!pin) {
        return;
      }
      const active = event.type === 'mouseover' || event.type === 'focusin';
      for (const el of toc.querySelectorAll(`[data-pin="${CSS.escape(pin)}"]`)) {
        el.classList.toggle('is-hi', active);
      }
    };
    for (const type of ['mouseover', 'mouseout', 'focusin', 'focusout']) {
      toc.addEventListener(type, highlight);
    }
  }

  function boot(): void {
    window.addEventListener(
      'resize',
      () => {
        document.querySelectorAll('#site-header .tb-dd.open').forEach(positionTopMenu);
      },
      { passive: true },
    );

    document.addEventListener('click', (e) => {
      // Clicks inside the settings menu / team popover (or their toggles) keep them open
      if (!isElement(e.target) || !e.target.closest('.tb-dd, .qx-mob-pop, .qx-team-pop, #tb-menu-btn, #tb-team-btn')) {
        closeAllTopMenus();
      }
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        closeAllTopMenus();
      }
    });

    document.addEventListener('guide:header-mounted', initJourneyScrollSpy);
    window.addEventListener('bb2:edition-change', () =>
      requestAnimationFrame(() => {
        initJourneyScrollSpy();
        const page = document.getElementById('view-guide')?.dataset['milestone'];
        if (
          appState.view === 'guide' &&
          page &&
          location.pathname.startsWith('/guide/') &&
          !location.pathname.startsWith('/guide/' + appState.edition + '/')
        ) {
          writeRoute({ view: 'guide', anchor: page, edition: appState.edition }, { replace: true });
        }
      }),
    );
    document.addEventListener('guide:header-mounted', ctx.scroll.attachHdrObserver);
    initJourneyScrollSpy();

    // A finger rests for about 100 ms before the click. Use it to start the request.
    document.addEventListener(
      'pointerdown',
      (e) => {
        const link = isElement(e.target) ? e.target.closest<HTMLElement>('a[data-guide-page]') : null;
        if (link && sstate.guidePages && !ctx.nav.connection?.saveData) {
          warmChapterPage(link.dataset['guidePage']);
        }
      },
      { passive: true },
    );
    document.addEventListener('click', (e) => {
      if (e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) {
        return;
      }
      const a = isElement(e.target) ? e.target.closest('a[href^="#"],a[data-guide-page]') : null;
      if (!a) {
        return;
      }
      let id = a.getAttribute('data-guide-page') || (a.getAttribute('href') || '').slice(1);
      if (!id) {
        return;
      }
      if (id === 'app-grottos') {
        const spread = a.closest('.route-spread[id^="zone-"]');
        if (spread) {
          const akRows = a.closest('.ak-rows');
          const siblings = akRows ? [...akRows.querySelectorAll('a[href="#app-grottos"]')] : [];
          const idx = Math.max(0, siblings.indexOf(a));
          id = resolveGrottoAnchor(a.textContent || '', spread.id, idx);
        }
      } else if (
        id === 'app-legends' &&
        /liberty|victini|pier/i.test(a.closest('.c-dir-row, .ak-row, .wt-stage')?.textContent || a.textContent || '')
      ) {
        id = 'leg-494-0';
      }
      e.preventDefault();
      if (typeof closeAllTopMenus === 'function') {
        closeAllTopMenus();
      }
      const curView = document.documentElement.dataset['view'] || 'guide';
      const targetView = viewForAnchor(id);
      if (targetView === 'dex') {
        setGuideView('dex');
      } else if (targetView === curView) {
        const isBlock =
          id === 'view-guide' ||
          id.startsWith('zone-') ||
          id.startsWith('ch-') ||
          id.startsWith('app-') ||
          id.startsWith('boss-') ||
          id.startsWith('enc-card-') ||
          id.startsWith('gift-') ||
          id === 'unova-backtracking' ||
          id === 'toc' ||
          id === 'trainers-school' ||
          id === 'type-chart-sec';
        ctx.scroll.scrollToAnchor(id, { behavior: scrollBehavior(), centerIfSmall: !isBlock, updateHash: true });
      } else {
        let nextTgt = id;
        if (id === 'view-guide' || id === 'top') {
          nextTgt = 'top';
        }
        setGuideView(targetView, nextTgt);
      }
    });

    registerRouteHandler(_applyRoute);
    const route = currentRoute();
    _applyRoute(route, { fromPop: true });
    if (route.view === 'guide') {
      startGuideData('guide');
    }

    initTocMapSync();
  }

  return {
    closeAllTopMenus,
    toggleTopMenu,
    closeRefMenu,
    initJourneyScrollSpy,
    warmPageText,
    setGuideView,
    toggleDexView,
    toggleProfileView,
    togglePatcherView,
    toggleCreditsView,
    toggleFeaturesView,
    applyRoute: _applyRoute,
    initTocMapSync,
    isGuideStarted() {
      return guideStarted;
    },
    boot,
  };
}
