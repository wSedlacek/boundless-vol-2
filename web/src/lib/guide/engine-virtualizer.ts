import { prepareRouteParties } from './compiled-sections';
import { activeActChapter } from '../guide-pages';
import { aspertiaText } from './aspertia';
import { updateLegendaryReferences } from '../legendary-encounters';
import { updateUnwrittenCameoReferences } from '../unwritten-cameo-guide';
import { isElement, isHtmlElement } from '../dom-guards';
import {
  MON_IMG,
  TR_SPR_IMG,
  ITEM_ICONS,
  getMapImg,
  getShinyImg,
  isSpritePackReady,
  isShinyPackReady,
  getMapLqip,
  preloadMapImg,
} from '../assets';
import {
  coreReady,
  trMonsReady,
  ensureCoreLoaded,
  ensureTrMonsLoaded,
  getCachedBlockPackSync,
  fetchBlockPack,
  prefetchBlockPack,
  prefetchSectionChunk,
  setPackEvictHandler,
} from '../data';
import {
  computeRetryDelayMs,
  scrollSettleDelayMs,
  SLOW_SCROLL_SETTLE_MS,
  triggerStaleAssetReload,
} from '../lazy-recovery';
import { appState } from '../state.svelte';
import { upgradeWhereMapLinks } from '../where-map';
import {
  buildSectionSkeletonHtml,
  buildVBlockSkeletonHtml,
  captureVBlockSpec,
  inferVBlockSpec,
} from '../guide-skeletons';
import type { VBlockCardSpec } from '../guide-skeletons';
import { isBodyScrollLocked } from '../modal-scroll';
import {
  BLOCK_MARGIN as blockMargin,
  READING_MARGIN as readingMargin,
  isHtmlImageElement,
  trainerProgress,
} from './engine-context';
import type {
  GuideDomRoot,
  GuideEngineContext,
  HydrateOpts,
  VBlockMountOpts,
  VBlockPack,
  VirtualizerController,
} from './engine-context';
import {
  _clearCachedIndexAndReload,
  _clearShimmerWhenReady,
  _clearVBlockSkeleton,
  _computeAnchorY,
  _findFollowingAnchor,
  _pageMaxScrollY,
  getDiffMult,
  getStickyHeaderOffset,
  getTopbarHeight,
  parseCard,
} from './engine-renderers';

function _triggerStaleAssetReload(): boolean {
  return triggerStaleAssetReload();
}

export function createVirtualizerController(ctx: GuideEngineContext): VirtualizerController {
  const state = ctx.scrollState;
  function _hydrateImgEl(el: HTMLImageElement | null | undefined): void {
    if (!el || el.dataset['hyd'] === '1') {
      return;
    }
    let u = '';
    let isInRamSprite = false;
    const monKey = el.dataset['mon'];
    const mapKey = el.dataset['map'];
    const trsprKey = el.dataset['trspr'];
    const itemKey = el.dataset['item'];
    if (monKey) {
      const isShiny = el.dataset['monShiny'] === '1';
      u = (isShiny ? getShinyImg(monKey) || MON_IMG[monKey] : MON_IMG[monKey]) || '';
      isInRamSprite = isShiny ? isShinyPackReady() : isSpritePackReady();
    } else if (mapKey) {
      u = getMapImg(mapKey);
    } else if (trsprKey) {
      u = TR_SPR_IMG[trsprKey] || '';
      isInRamSprite = isSpritePackReady();
    } else if (itemKey) {
      u = ITEM_ICONS[itemKey] || '';
      isInRamSprite = isSpritePackReady();
    }
    el.dataset['hyd'] = '1';
    if (mapKey) {
      const lqip = getMapLqip(mapKey);
      if (lqip) {
        el.style.backgroundImage = `url("${lqip}")`;
        el.style.backgroundSize = 'cover';
        el.style.backgroundPosition = 'center';
        el.classList.remove('img-shimmer');
      }
      if (u) {
        el.src = u;
        const clearBg = () => {
          el.classList.remove('img-shimmer');
          el.style.backgroundImage = '';
        };
        if (el.complete && el.naturalWidth > 0) {
          clearBg();
        } else {
          el.addEventListener('load', clearBg, { once: true });
          el.addEventListener('error', clearBg, { once: true });
        }
      } else {
        el.classList.remove('img-shimmer');
      }
      const vp = el.closest?.('.atlas-viewport');
      // The generated aspect ratio already reserves the final map size.
      // Place pins in the first resize delivery before paint, even when
      // the full-resolution map is still decoding.
      if (vp) {
        ctx.atlas.observeViewport(vp);
      }
      return;
    }
    if (u) {
      if (isInRamSprite) {
        // In-memory blob: URL  -  decode asynchronously off the main thread so mounting
        // Heavy cards never stalls compositor tile rasterization during fast scrolling.
        el.decoding = 'async';
        el.removeAttribute('loading');
        el.classList.remove('img-shimmer');
        el.src = u;
      } else {
        el.decoding = 'async';
        el.src = u;
        _clearShimmerWhenReady(el);
      }
    } else {
      el.classList.remove('img-shimmer');
    }
  }

  const _DATA_MAP_RE = /data-map="([^"]+)"/g;
  function _preloadMapsInHtml(htmlStr: string | undefined): void {
    if (!htmlStr || htmlStr.indexOf('data-map="') < 0) {
      return;
    }
    _DATA_MAP_RE.lastIndex = 0;
    let m: RegExpExecArray | null;
    while ((m = _DATA_MAP_RE.exec(htmlStr)) !== null) {
      if (m[1]) {
        preloadMapImg(m[1]);
      }
    }
  }
  function _preloadUpcomingMaps(secId: string, idx: number): void {
    const maps = state.guideMaps?.[secId];
    if (maps) {
      const direction = state.scrollDir || 1;
      const order = state.guideOrder?.[secId];
      if (!order) {
        return;
      }
      const position = order.indexOf(idx);
      for (const offset of [-direction, direction, direction * 2]) {
        const neighbor = order[position + offset];
        if (neighbor !== undefined) {
          warmArtwork(secId, neighbor);
        }
      }
      return;
    }
    const list = state.sectionBlocks[secId];
    if (!list) {
      return;
    }
    if (list[idx + 1]) {
      _preloadMapsInHtml(list[idx + 1]);
    }
    if (list[idx + 2]) {
      _preloadMapsInHtml(list[idx + 2]);
    }
    if (idx > 0 && list[idx - 1]) {
      _preloadMapsInHtml(list[idx - 1]);
    }
  }
  function _prehydrateFragment(frag: DocumentFragment | null | undefined, chapter?: string): void {
    if (!frag) {
      return;
    }
    if (appState.edition === 'unwritten') {
      updateLegendaryReferences(frag);
      updateUnwrittenCameoReferences(frag);
      const lookout = chapter === 'ch-1' && frag.querySelector('#zone-427');
      if (lookout) {
        const walker = document.createTreeWalker(lookout, NodeFilter.SHOW_TEXT);
        for (let node = walker.nextNode(); node; node = walker.nextNode()) {
          if (node.nodeValue?.includes('Snivy')) {
            node.nodeValue = aspertiaText(node.nodeValue);
          }
        }
      }
      if (chapter === 'ch-9') {
        prepareRouteParties(frag);
        for (const el of frag.querySelectorAll('p, .mp-stat-val, .brief-box')) {
          for (const node of el.childNodes) {
            if (node.nodeType === Node.TEXT_NODE && node.textContent) {
              node.textContent = node.textContent
                .replace(
                  'Entering the Hall of Fame opens eastern Unova, Ultra Space, the Distortion World and the ferry to Johto.',
                  'In Unwritten Post Game (Cap 67), clearing Champion Iris opens eastern Unova’s legendary hunts and League Round 2 rematches.',
                )
                .replace(
                  'Hall of Fame · Johto Ferry (Olivine City) Unlocked!',
                  'Post Game Hall of Fame · Unova League Champion (Cap 67)',
                )
                .replace(
                  /,\s+and note post-Champ Unova rematches[^!]+!/u,
                  ', and use Celebi Time Travel anytime to jump between Unova, Hilbert’s eastern Unova (Cap 75), Indigo Plateau (Cap 86), and Mt. Silver (Cap 95)!',
                );
            }
          }
        }
      }
    }
    ctx.atlas.insertGymLayouts(frag);
    if (chapter) {
      for (const spread of frag.querySelectorAll<HTMLElement>('.route-spread')) {
        spread.dataset['folioChapter'] = chapter;
      }
    }
    if (typeof ctx.atlas.upgradeAtlasChrome === 'function') {
      ctx.atlas.upgradeAtlasChrome(frag);
    }
    // Only maps need an early request. The landing pass and image observer
    // resolve sprite blobs for the viewport instead of the entire chapter.
    frag.querySelectorAll<HTMLImageElement>('img[data-map]').forEach(_hydrateImgEl);
  }

  const _imgObs =
    'IntersectionObserver' in window
      ? new IntersectionObserver(
          (entries) => {
            if (state.isAnchorScrolling) {
              return;
            }

            for (const ent of entries) {
              if (!ent.isIntersecting) {
                continue;
              }
              // This observer only fires on entry to the margin. Skipping an
              // image here can leave it unloaded until the gesture ends.
              const t = ent.target;
              if (isHtmlImageElement(t)) {
                _hydrateImgEl(t);
              }
              _imgObs?.unobserve(t);
            }
          },
          { rootMargin: '2400px 0px' },
        )
      : null;

  // During a scrollbar scrub the next frame can be an entire chapter away.
  // Only mount its destination until the movement fits the lookahead window.

  function observeLazyImgs(root?: GuideDomRoot | null): void {
    const scope = root || document;
    // Clear shimmer on any native loading="lazy" images that already finished decoding
    scope
      .querySelectorAll<HTMLImageElement>(
        'img.img-shimmer:not([data-mon]):not([data-map]):not([data-trspr]):not([data-item])',
      )
      .forEach(_clearShimmerWhenReady);
    const imgs = scope.querySelectorAll<HTMLImageElement>('img[data-mon],img[data-map],img[data-trspr],img[data-item]');
    // A mounted walkthrough card is already bounded by the virtualizer.
    // Resolve its local sprites now, including cards prepared by a deep link.
    if (!_imgObs || (isSpritePackReady() && isElement(scope) && scope.matches('#view-guide .vblock'))) {
      imgs.forEach(_hydrateImgEl);
      return;
    }
    imgs.forEach((img) => {
      if (img.dataset['hyd'] === '1') {
        return;
      }
      _imgObs.observe(img);
    });
  }
  function hydrateImgsNow(root?: GuideDomRoot | null): void {
    if (!root) {
      return;
    }
    root
      .querySelectorAll<HTMLImageElement>('img[data-mon],img[data-map],img[data-trspr],img[data-item]')
      .forEach(_hydrateImgEl);
  }

  // Sticky Header Offset & Foolproof Scroll-To-Anchor Engine

  import('../guide-sprites')
    .then((mod) => {
      if (mod?.default) {
        state.guideSprites = mod.default;
      }
    })
    .catch(() => {});
  // Blob URLs still require a first load and decode. Warm each sprite once
  // across nearby cards, independently of the DOM and the map cache.
  const warmSprites = new Map<string, HTMLImageElement>();
  const spriteLimit = matchMedia('(max-width: 760px)').matches ? 96 : 256;
  function warmArtwork(id: string, index: number): void {
    for (const key of state.guideMaps?.[id]?.[index] ?? []) {
      preloadMapImg(key);
    }
    if (!isSpritePackReady()) {
      return;
    }
    for (const key of state.guideSprites?.[id]?.[index] ?? []) {
      if (warmSprites.has(key)) {
        continue;
      }
      let group = ITEM_ICONS;
      if (key[0] === 'm') {
        group = MON_IMG;
      } else if (key[0] === 't') {
        group = TR_SPR_IMG;
      }
      const url = group[key.slice(1)];
      if (!url?.startsWith('blob:')) {
        continue;
      }
      const image = new Image();
      image.decoding = 'async';
      image.src = url;
      // Let the browser schedule decoding alongside visible artwork.
      // Explicitly decoding every icon here can stall a reversing gesture.
      warmSprites.set(key, image);
      if (warmSprites.size > spriteLimit) {
        const oldest = warmSprites.keys().next().value;
        if (oldest !== undefined) {
          warmSprites.delete(oldest);
        }
      }
    }
  }

  // Keep one smaller window while reading. The outer observer still warms
  // text and images, and the 2,000px observer promotes cards before arrival.
  const sectionMargin = 6400;
  const _vbMountQueue = new Set<HTMLElement>();
  const _secHydQueue = new Set<HTMLElement>();
  let _mountDrainRaf = 0;
  let _flushLazyRaf = 0;
  let _evictTimer = 0;

  const pendingRoutes = new WeakMap<HTMLElement, () => void>();

  function _populateVBlockSkeleton(el: HTMLElement | null | undefined): void {
    if (!el || pendingRoutes.has(el) || el.dataset['vbMounted'] === '1' || el.dataset['vbSkel'] === '1') {
      return;
    }
    // Guide slots already reserve their measured height. Build real cards
    // directly without constructing and discarding an intermediate tree.
    const vbSec = el.dataset['vbSec'] || '';
    if (state.guideMaps?.[vbSec]) {
      return;
    }
    const spec = state.vbCapturedSpecs.get(el) || inferVBlockSpec(el);
    if (!spec || spec.length === 0) {
      return;
    }
    el.innerHTML = buildVBlockSkeletonHtml(spec);
    el.dataset['vbSkel'] = '1';
    el.classList.add('is-skel-vis');
    el.setAttribute('aria-busy', 'true');
  }

  // Lazy skeleton visibility observer: ONLY keeps skeleton DOM & GPU sweep active
  // Within ~2800px of the viewport (eliminates 8,000+ offscreen skeleton nodes!).
  const _skelObs =
    'IntersectionObserver' in window
      ? new IntersectionObserver(
          (entries) => {
            for (const ent of entries) {
              const t = ent.target;
              if (t.classList.contains('sec-skel')) {
                // The section reserves its own height. Keep detailed skeletons out of
                // hidden routes and distant chapters, even on a cold deep link.
                if (ent.isIntersecting && !t.hasChildNodes() && t.parentElement && !state.isFastScrolling) {
                  t.innerHTML = buildSectionSkeletonHtml(t.parentElement.id);
                } else if (!ent.isIntersecting && t.hasChildNodes()) {
                  t.replaceChildren();
                }
                t.classList.toggle('is-skel-vis', ent.isIntersecting);
                continue;
              }
              if (!isHtmlElement(t)) {
                continue;
              }
              if (t.dataset['vbMounted'] === '1') {
                _skelObs?.unobserve(t);
                continue;
              }
              if (ent.isIntersecting) {
                _populateVBlockSkeleton(t);
                t.classList.add('is-skel-vis');
              } else {
                t.classList.remove('is-skel-vis');
                // Keep nearby skeleton markup so scrolling still has texture; only strip
                // when well off-screen (eviction / far leave). Clearing at 2.8k left empty voids.
                const r = ent.boundingClientRect;
                const vh = window.innerHeight || 900;
                if (r.bottom < -7200 || r.top > vh + 7200) {
                  _clearVBlockSkeleton(t);
                }
              }
            }
          },
          { rootMargin: '2800px 0px' },
        )
      : null;

  // The outer ring only parses inert HTML. No connected nodes, observers,
  // mutable tracker state or layout until a card enters the mount window.
  const preparedCards = new Map<HTMLElement, { html: string; fragment: DocumentFragment }>();
  const prepareQueue = new Set<HTMLElement>();
  const prepareLimit = matchMedia('(max-width: 760px)').matches ? 3 : 8;
  function schedulePreparation(): void {
    if (state.preparing || !prepareQueue.size) {
      return;
    }
    state.preparing = true;
    const prepare = (deadline?: IdleDeadline) => {
      state.preparing = false;
      if (!deadline || deadline.timeRemaining() >= 3) {
        // Predict one more step from the latest input. Do this in idle
        // time, so reversals reprioritize work without a wheel-time reflow.
        const lead = state.scrollVelocity ? state.lastScrollDelta : 0;
        const center = innerHeight / 2 + lead;
        const candidates: Array<{ el: HTMLElement; distance: number }> = [];
        for (const el of prepareQueue) {
          if (!el.isConnected || el.dataset['vbMounted'] || preparedCards.has(el)) {
            prepareQueue.delete(el);
            continue;
          }
          const r = el.getBoundingClientRect();
          const distance = Math.max(0, r.top - center, center - r.bottom);
          candidates.push({ el, distance });
        }
        candidates.sort((a, b) => a.distance - b.distance);
        for (const { el } of candidates) {
          prepareQueue.delete(el);

          const id = el.dataset['vbSec'] || '';
          const index = Number(el.dataset['vb']);
          const { pack } = _findPackForIndex(id, index);
          const html =
            state.sectionBlocks[id]?.[index] ?? (pack && getCachedBlockPackSync(pack.url)?.[index - pack.start]);
          if (!html) {
            continue;
          }
          if (preparedCards.size >= prepareLimit) {
            const oldest = preparedCards.keys().next().value;
            if (oldest !== undefined) {
              preparedCards.delete(oldest);
            }
          }
          preparedCards.set(el, { html, fragment: parseCard(html) });
          break;
        }
      }
      schedulePreparation();
    };
    if (window.requestIdleCallback) {
      window.requestIdleCallback(prepare);
    } else {
      window.setTimeout(() => prepare(), 32);
    }
  }
  const nearCards = new WeakSet<HTMLElement>();
  const preparationObserver =
    globalThis.IntersectionObserver &&
    new IntersectionObserver(
      (entries) => {
        for (const { target, isIntersecting } of entries) {
          if (!isHtmlElement(target)) {
            continue;
          }
          if (!isIntersecting || target.dataset['vbMounted']) {
            nearCards.delete(target);
            prepareQueue.delete(target);
            preparedCards.delete(target);
            continue;
          }
          nearCards.add(target);
          const id = target.dataset['vbSec'] || '';
          const index = Number(target.dataset['vb']);
          warmArtwork(id, index);
          const { pack } = _findPackForIndex(id, index);
          if (pack && !state.sectionBlocks[id]?.[index] && !getCachedBlockPackSync(pack.url)) {
            if (ctx.nav.connection?.saveData) {
              continue;
            }
            // Re-check membership after I/O so a jump cannot fill the queue
            // with stale work from the previous chapter.
            fetchBlockPack(pack.url)
              .then(() => {
                if (target.isConnected && !target.dataset['vbMounted'] && nearCards.has(target)) {
                  prepareQueue.add(target);
                  schedulePreparation();
                }
              })
              .catch(() => {});
          } else {
            prepareQueue.add(target);
          }
        }
        schedulePreparation();
      },
      { rootMargin: '15000px 0px' },
    );

  function _prefetchVBlockPack(el: HTMLElement | null | undefined): void {
    if (!el || el.dataset['vbMounted'] === '1') {
      return;
    }
    const secId = el.dataset['vbSec'] || '';
    const idx = Number(el.dataset['vb']);
    const list = state.sectionBlocks[secId];
    warmArtwork(secId, idx);
    if (list?.[idx]) {
      _prefetchAdjacentPacks(secId, idx);
      return;
    }
    const { pack } = _findPackForIndex(secId, idx);
    if (pack) {
      prefetchBlockPack(pack.url);
    }
  }

  function _scheduleMountDrain(): void {
    if (_mountDrainRaf) {
      return;
    }
    _mountDrainRaf = requestAnimationFrame(_drainMountQueue);
  }

  function _enqueueVBlockMount(el: HTMLElement | null | undefined): void {
    if (!el || el.dataset['vbMounted'] === '1') {
      return;
    }
    _vbMountQueue.add(el);
    _scheduleMountDrain();
  }

  function _enqueueSectionHydrate(sec: HTMLElement | null | undefined): void {
    if (!sec?.classList?.contains('lazy-sec')) {
      return;
    }
    _secHydQueue.add(sec);
    _scheduleMountDrain();
  }

  function _scheduleFlushVisibleLazy(): void {
    if (_flushLazyRaf) {
      return;
    }
    _flushLazyRaf = requestAnimationFrame(() => {
      _flushLazyRaf = 0;
      _flushVisibleLazy();
    });
  }

  function _showVBlockErrorBtn(el: HTMLElement | null | undefined, isStale: boolean): void {
    if (!el || el.dataset['vbMounted'] === '1') {
      return;
    }
    let btn = el.querySelector<HTMLButtonElement>(':scope > .vb-chunk-error');
    if (!btn) {
      btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'sec-chunk-loading is-error vb-chunk-error';
      el.insertBefore(btn, el.firstChild);
    }
    if (isStale) {
      btn.textContent = 'Guide updated  -  tap to reload.';
      btn.onclick = () => {
        _clearCachedIndexAndReload();
      };
    } else {
      btn.textContent = 'Failed to load section  -  tap to retry.';
      btn.onclick = () => {
        btn.remove();
        delete el.dataset['vbRetry'];
        void _mountVBlock(el, { force: true });
      };
    }
  }

  // Resolve all lanes intersecting a destination. Reads are batched before
  // writes. A real card can be shorter than its measured size, so repeat
  // after every batch until the bottom edge is covered too.
  function mountScrollDestination(
    current: () => boolean,
    delta = 0,
    attempted = new Set<HTMLElement>(),
  ): Promise<void> | undefined {
    const root = document.getElementById('view-guide');
    if (!root || !current()) {
      return undefined;
    }
    const opts: HydrateOpts = { force: true, viewport: true, current };
    while (current()) {
      const top = getTopbarHeight() + delta;
      const bottom = innerHeight + delta;
      const visible: HTMLElement[] = [];
      for (const chapter of root.children) {
        if (!isHtmlElement(chapter) || !chapter.classList.contains('chapter')) {
          continue;
        }
        const bounds = chapter.getBoundingClientRect();
        if (bounds.top >= bottom) {
          break;
        }
        if (bounds.bottom <= top) {
          continue;
        }
        if (chapter.classList.contains('lazy-sec')) {
          if (!attempted.has(chapter)) {
            visible.push(chapter);
          }
        } else {
          for (const slot of state.chapterSlots.get(chapter) ?? []) {
            if (slot.dataset['vbMounted'] || attempted.has(slot)) {
              continue;
            }
            const r = slot.getBoundingClientRect();
            if (r.width && r.height && r.top < bottom && r.bottom > top) {
              visible.push(slot);
            }
          }
        }
        if (bounds.bottom >= bottom) {
          break;
        }
      }
      if (!visible.length) {
        return undefined;
      }
      const pending: Array<Promise<unknown>> = [];
      for (const node of visible) {
        attempted.add(node);
        const section = node.classList.contains('lazy-sec');
        if (section) {
          _secHydQueue.delete(node);
        } else {
          _vbMountQueue.delete(node);
        }
        const result = section ? ctx.scroll.hydrateSection(node, opts) : _mountVBlock(node, opts);
        if (
          result &&
          typeof result === 'object' &&
          'then' in result &&
          (section ? node.classList.contains('lazy-sec') : !node.dataset['vbMounted'])
        ) {
          pending.push(result);
        }
      }
      if (pending.length) {
        return Promise.allSettled(pending).then(() => {
          if (current()) {
            return mountScrollDestination(current, delta, attempted);
          }
          return undefined;
        });
      }
    }
    return undefined;
  }

  // Native scroll, scrollbar dragging and keyboard input can cross the
  // observer margins without a wheel event. Invalidate old network work
  // on every movement, even a one-pixel reversal.

  function coverCurrentViewport(): void {
    const revision = state.viewportRevision;
    const loading = mountScrollDestination(
      () =>
        revision === state.viewportRevision &&
        appState.view === 'guide' &&
        !state.isAnchorScrolling &&
        !state.isBootHydrating,
    );
    state.viewportLoading = Boolean(loading);
    void loading?.finally(() => {
      if (revision === state.viewportRevision) {
        state.viewportLoading = false;
      }
    });
  }

  // WebKit can latch a wheel sequence to the element under its first event.
  // Removing that subtree during the sequence drops subsequent input.
  // Apply large steps once in the input task without queuing the gesture tail.
  function largeWheelStep(event: WheelEvent): boolean {
    return Math.abs(event.deltaY) >= (safariWheel ? Math.max(1200, innerHeight) : 480);
  }
  function prepareLargeStep(event: WheelEvent): void {
    if (
      (!safariWheel && !largeWheelStep(event)) ||
      !event.cancelable ||
      event.defaultPrevented ||
      event.ctrlKey ||
      event.metaKey ||
      event.shiftKey ||
      event.deltaMode ||
      Math.abs(event.deltaX) >= Math.abs(event.deltaY) ||
      appState.view !== 'guide' ||
      state.isBootHydrating ||
      isBodyScrollLocked() ||
      document.querySelector('dialog[open]')
    ) {
      return;
    }
    for (const node of event.composedPath()) {
      if (node === document.body || node === document.documentElement) {
        break;
      }
      if (!isHtmlElement(node)) {
        continue;
      }
      if (node.scrollHeight > node.clientHeight && /auto|scroll/.test(getComputedStyle(node).overflowY)) {
        return;
      }
    }
    event.preventDefault();
    // WebKit can drop the first delta when a blocking listener hands the
    // gesture back. Apply that sample once without mounting or measuring
    // the destination. All remaining trackpad samples are native.
    if (safariWheel && !largeWheelStep(event)) {
      window.scrollBy({ left: event.deltaX, top: event.deltaY, behavior: 'instant' });
      return;
    }
    const revision = ++state.viewportRevision;
    const delta = Math.max(-scrollY, Math.min(event.deltaY, _pageMaxScrollY() - scrollY));
    const loading = mountScrollDestination(
      () => revision === state.viewportRevision && appState.view === 'guide',
      delta,
    );
    const before = scrollY;
    window.scrollBy({ top: event.deltaY, behavior: 'instant' });
    // A cold destination still needs the scroll listener to resume hydration
    // at the new coordinates. A fully prepared one needs no second layout.
    state.preparedScrollY = !loading && scrollY !== before ? scrollY : null;
  }
  // Keep sustained ordinary trackpad scrolling on the compositor thread.
  let nativeWheel = false;
  let wheelIdle = 0;
  let smallSteps = 0;
  function armLargeSteps(): void {
    wheelIdle = 0;
    smallSteps = 0;
    window.addEventListener('wheel', prepareLargeStep, { passive: false, capture: safariWheel });
  }
  // Only pre-mount full-screen Safari jumps. Hand ordinary gestures back
  // after their first sample and leave the entire momentum tail alone.
  const safariWheel = document.documentElement.dataset['safari'] === '1';
  // Let WebKit scroll through dense Victory Road cards without waiting for a wheel handler.
  activeActChapter.subscribe((chapter) => {
    nativeWheel =
      chapter.startsWith('v3-a3-') || (safariWheel && chapter === 'ch-9' && appState.edition === 'unwritten');
    clearTimeout(wheelIdle);
    wheelIdle = 0;
    if (nativeWheel) {
      window.removeEventListener('wheel', prepareLargeStep, safariWheel);
    } else {
      armLargeSteps();
    }
  });

  function _drainMountQueue(): void {
    _mountDrainRaf = 0;
    if (ctx.scroll.skippingWindow() || isBodyScrollLocked()) {
      return;
    }
    if (state.isBootHydrating && document.documentElement.dataset['bootHash'] !== '1') {
      ctx.scroll.finishBootHashReveal();
    }
    if (state.isAnchorScrolling || state.isBootHydrating) {
      return;
    }
    // A prepared jump already has its visible blocks. Let the browser paint
    // before mounting offscreen maps. New user input clears the anchor.
    if (state.activeAnchor?.painting || state.restoringCards) {
      _scheduleMountDrain();
      return;
    }
    // Keep up with sustained gestures by mounting ahead of the viewport.
    // The wide observers only signal once when a slot enters their margin.
    const flinging = state.isFastScrolling;
    const vh = window.innerHeight || 900;
    const centerY = vh * 0.5;
    const anchorCutoff = getTopbarHeight();
    // Prefetch further ahead so steady scrolling hits real cards, not empty shells.
    const reading = appState.view === 'guide' && !flinging && state.scrollVelocity === 0;
    const behind = reading ? readingMargin : blockMargin;
    const ahead = reading
      ? readingMargin
      : flinging
        ? sectionMargin
        : Math.min(7200, Math.max(3600, state.scrollVelocity * 0.22));
    const t0 = performance.now();
    const BUDGET_MS = flinging ? 4 : 8.5;

    // An offscreen chapter must never consume the frame budget while
    // another chapter still has an exposed slot. Check both grid lanes.
    for (const slot of _vbMountQueue) {
      if (!slot.isConnected || slot.dataset['vbMounted']) {
        continue;
      }
      const r = slot.getBoundingClientRect();
      if (r.width && r.top < vh && r.bottom > anchorCutoff) {
        coverCurrentViewport();
        if (state.viewportLoading || performance.now() - t0 >= BUDGET_MS) {
          _scheduleMountDrain();
          return;
        }
        break;
      }
    }

    // 1. Hydrate at most 1 queued lazy section per frame (closest to viewport first)
    if (_secHydQueue.size > 0) {
      const secCands: Array<{ sec: HTMLElement; dist: number }> = [];
      _secHydQueue.forEach((sec) => {
        if (!sec.isConnected || !sec.classList.contains('lazy-sec')) {
          _secHydQueue.delete(sec);
          return;
        }
        const r = sec.getBoundingClientRect();
        if (r.width === 0 && r.height === 0) {
          _secHydQueue.delete(sec);
          return;
        }
        if (r.bottom < -sectionMargin || r.top > vh + Math.max(3200, ahead)) {
          _secHydQueue.delete(sec);
          return;
        }
        // Avoid mounting behind an active downward fling.
        if (ctx.scroll.shouldDeferAbove(r.bottom, anchorCutoff)) {
          if (sec.dataset['chunk']) {
            prefetchSectionChunk(sec.dataset['chunk']);
          }
          _secHydQueue.delete(sec);
          return;
        }
        const dist =
          r.top <= vh && r.bottom >= 0 ? 0 : Math.min(Math.abs(r.top - centerY), Math.abs(r.bottom - centerY));
        secCands.push({ sec, dist });
      });
      if (secCands.length > 0) {
        secCands.sort((a, b) => a.dist - b.dist);
        const picked = secCands[0]?.sec;
        if (picked) {
          _secHydQueue.delete(picked);
          ctx.scroll.hydrateSection(picked, { fromDrain: true }).catch(() => {});
        }
        if (flinging || performance.now() - t0 >= BUDGET_MS) {
          if (_secHydQueue.size > 0 || _vbMountQueue.size > 0) {
            _scheduleMountDrain();
          }
          return;
        }
      }
    }

    // 2. Mount queued .vblock slots incrementally within per-frame time budget (on-screen first!)
    if (_vbMountQueue.size > 0) {
      const vbCands: Array<{ vb: HTMLElement; inView: boolean; dist: number; isCached: boolean }> = [];
      _vbMountQueue.forEach((vb) => {
        if (!vb.isConnected || vb.dataset['vbMounted'] === '1') {
          _vbMountQueue.delete(vb);
          return;
        }
        const r = vb.getBoundingClientRect();
        if (r.width === 0 && r.height === 0) {
          _vbMountQueue.delete(vb);
          return;
        }
        if (
          r.bottom < -behind ||
          r.top > vh + ahead ||
          (flinging && state.lastScrollDelta >= blockMargin && r.top >= vh)
        ) {
          _vbMountQueue.delete(vb);
          return;
        }
        const secId = vb.dataset['vbSec'] || '';
        const idx = Number(vb.dataset['vb']);
        const { pack } = _findPackForIndex(secId, idx);
        const isCached =
          Boolean(state.sectionBlocks[secId]?.[idx]) || Boolean(pack && getCachedBlockPackSync(pack.url));
        // Warm the pack even if the card is behind the reader.
        if (ctx.scroll.shouldDeferAbove(r.bottom, anchorCutoff)) {
          _prefetchVBlockPack(vb);
          _vbMountQueue.delete(vb);
          return;
        }
        // A multi-screen wheel jump can cross the next chapter boundary.
        // Expanding the departing chapter would push the destination away.
        // Keep the slot queued in case the gesture stops here.
        if (
          flinging &&
          state.lastScrollDelta >= blockMargin &&
          performance.now() - state.lastScrollTs < SLOW_SCROLL_SETTLE_MS
        ) {
          const chapter = vb.closest('section.chapter');
          if (chapter && chapter.getBoundingClientRect().bottom < vh + state.lastScrollDelta) {
            _prefetchVBlockPack(vb);
            return;
          }
        }
        const inView = r.top < vh && r.bottom > 0;
        const dist = Math.max(0, r.top - centerY, centerY - r.bottom);
        vbCands.push({ vb, inView, dist, isCached });
      });

      vbCands.sort((a, b) => (a.inView === b.inView ? a.dist - b.dist : a.inView ? -1 : 1));
      const maxPerFrame = flinging ? 1 : 3;
      let mountedCount = 0;
      for (let i = 0; i < vbCands.length; i++) {
        const cand = vbCands[i];
        if (!cand) {
          continue;
        }
        const { vb, isCached } = cand;
        _vbMountQueue.delete(vb);
        if (!isCached) {
          // Kick off async pack fetch (cheap, non-blocking); arrival will re-enqueue
          void _mountVBlock(vb);
          continue;
        }
        void _mountVBlock(vb);
        mountedCount++;
        if (mountedCount >= maxPerFrame || performance.now() - t0 >= 4) {
          break;
        }
      }
    }

    if (_vbMountQueue.size > 0 || _secHydQueue.size > 0) {
      _scheduleMountDrain();
    }
  }

  // When a pack ages out of the bounded LRU RAM cache, release its strings from state.sectionBlocks
  // So JS heap stays strictly capped on mobile (re-reads from Service Worker Cache Storage in ~2ms).
  setPackEvictHandler((url) => {
    const info = state.packUrlToMeta[url];
    if (!info) {
      return;
    }
    const list = state.sectionBlocks[info.secId];
    if (!list) {
      return;
    }
    for (let k = 0; k < info.count; k++) {
      list[info.start + k] = undefined;
    }
  });

  function _findPackForIndex(secId: string, idx: number): { pack: VBlockPack | null; packIdx: number } {
    const packs = state.sectionPacks[secId];
    if (!packs || packs.length === 0) {
      return { pack: null, packIdx: -1 };
    }
    for (let i = 0; i < packs.length; i++) {
      const p = packs[i];
      if (p && idx >= p.start && idx < p.start + p.count) {
        return { pack: p, packIdx: i };
      }
    }
    return { pack: null, packIdx: -1 };
  }

  function _prefetchAdjacentPacks(secId: string, idx: number): void {
    const packs = state.sectionPacks[secId];
    if (!packs || packs.length === 0) {
      return;
    }
    const { packIdx } = _findPackForIndex(secId, idx);
    if (packIdx < 0) {
      // Head blocks mounted -> prefetch pack 0 immediately so scrolling down is 0ms!
      if (packs[0]) {
        prefetchBlockPack(packs[0].url);
      }
      return;
    }
    const nextPack = packs[packIdx + 1];
    if (nextPack) {
      prefetchBlockPack(nextPack.url);
    }
    const prevPack = packIdx > 0 ? packs[packIdx - 1] : undefined;
    if (prevPack) {
      prefetchBlockPack(prevPack.url);
    }
  }

  // A deferred slot stays inside the wide prefetch margin on reversal.
  // Observe it again as it crosses the viewport, even during a fling.
  const viewportObserver =
    globalThis.IntersectionObserver &&
    new IntersectionObserver(
      (entries) => {
        if (state.isAnchorScrolling || state.isBootHydrating) {
          return;
        }
        for (const { target, isIntersecting } of entries) {
          if (!isIntersecting || !isHtmlElement(target)) {
            continue;
          }
          if (target.classList.contains('lazy-sec')) {
            if (target.dataset['chunk']) {
              prefetchSectionChunk(target.dataset['chunk']);
            }
            _enqueueSectionHydrate(target);
          } else if (target.classList.contains('vblock')) {
            _prefetchVBlockPack(target);
            _enqueueVBlockMount(target);
          }
        }
      },
      // A slow scroll can drop a candidate at the outer prefetch margin.
      // Give it another chance while it is still a screen away, before
      // the browser exposes the first strip at either edge.
      { rootMargin: '2000px 0px' },
    );

  // Retire blocks as they leave the render window, even during a long fling.
  // Keep a wider margin than _vbObs so eviction cannot immediately remount
  // the same block. The observer supplies measured heights without a layout
  // sweep over every mounted card on each scroll event.
  const retentionMargin = blockMargin + 1000;
  const retentionObserver =
    globalThis.IntersectionObserver &&
    new IntersectionObserver(
      (entries) => {
        if (
          state.isBootHydrating ||
          state.isAnchorScrolling ||
          state.pendingLandingToken === state.anchorJumpToken ||
          (state.activeAnchor && performance.now() < state.activeAnchor.until) ||
          appState.view !== 'guide'
        ) {
          return;
        }
        for (const { target, isIntersecting, boundingClientRect: rect } of entries) {
          if (
            !isHtmlElement(target) ||
            target === state.wheelOrigin ||
            isIntersecting ||
            !rect.height ||
            !target.isConnected ||
            !target.closest('#view-guide')
          ) {
            continue;
          }
          if (rect.bottom < -retentionMargin || rect.top > innerHeight + retentionMargin) {
            // An observer entry queued before a chapter jump can arrive after the landing.
            const current = target.getBoundingClientRect();
            if (current.height && (current.bottom < -retentionMargin || current.top > innerHeight + retentionMargin)) {
              _evictVBlock(target, current.height);
            }
          }
        }
      },
      { rootMargin: `${retentionMargin}px 0px` },
    );

  function _evictVBlock(
    el: HTMLElement | null | undefined,
    measuredH = 0,
    capturedSpec?: VBlockCardSpec[] | null,
  ): void {
    if (el?.dataset['vbMounted'] !== '1') {
      return;
    }
    if (el.contains(document.activeElement)) {
      return;
    }
    if (el.querySelector('details[open]')) {
      return;
    }
    const h = measuredH > 0 ? measuredH : el.getBoundingClientRect().height;
    if (capturedSpec && capturedSpec.length > 0) {
      state.vbCapturedSpecs.set(el, capturedSpec);
    }
    if (h > 0) {
      el.style.minHeight = `${h.toFixed(2)}px`;
    }
    for (const vp of el.querySelectorAll<HTMLElement>('.atlas-viewport')) {
      ctx.atlas.unobserveViewport(vp);
      ctx.atlas.deleteDirtyViewport(vp);
    }
    if (state.stuckSet.size > 0) {
      for (const hdr of state.stuckSet) {
        if (el.contains(hdr) || !hdr.isConnected) {
          hdr.classList.remove('is-stuck', 'show-sticky-title');
          state.stuckSet.delete(hdr);
        }
      }
    }
    el.textContent = '';
    delete el.dataset['vbMounted'];
    delete el.dataset['vbSkel'];
    el.classList.remove('is-skel-vis');
    el.removeAttribute('aria-busy');
    el.dataset['vbEvicted'] = '1';
    retentionObserver?.unobserve(el);
    state.mountedVBlocks.delete(el);
    const hostSec = el.closest('section.chapter, section.appendix');
    if (hostSec) {
      ctx.scroll.invalidateStkCache(hostSec);
    }
    if (_vbObs) {
      _vbObs.observe(el);
    }
    if (isElement(el)) {
      viewportObserver?.observe(el);
    }
    if (_skelObs && !state.guideMaps?.[el.dataset['vbSec'] || '']) {
      _skelObs.observe(el);
    }
  }

  function _evictFarVBlocks(): void {
    if (state.mountedVBlocks.size <= 3) {
      return;
    }
    const now = performance.now();
    // The idle sweep catches protected anchors and browsers without observers.
    if (
      state.isFastScrolling ||
      state.isAnchorScrolling ||
      state.pendingLandingToken === state.anchorJumpToken ||
      (state.activeAnchor && now < state.activeAnchor.until) ||
      now < state.deepLinkPinUntil ||
      now - state.lastScrollTs < 260
    ) {
      _schedEvictVBlocks();
      return;
    }
    const vh = window.innerHeight || 900;
    const isNarrow = window.innerWidth <= 760;
    const evictMargin = appState.view === 'guide' ? readingMargin + 200 : isNarrow ? blockMargin + 200 : 7800;
    // Phase 1: Pure layout reads (zero writes  -  avoids N forced reflows!)
    const toEvict: Array<[HTMLElement, number, VBlockCardSpec[] | null]> = [];
    let hasAbove = false;
    state.mountedVBlocks.forEach((el) => {
      if (state.deepLinkPinnedVb && el === state.deepLinkPinnedVb) {
        return;
      }
      const r = el.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) {
        return;
      }
      const vbSec = el.dataset['vbSec'] || '';
      if (r.bottom < -evictMargin) {
        toEvict.push([el, r.height, state.guideMaps?.[vbSec] ? null : captureVBlockSpec(el)]);
        hasAbove = true;
      } else if (r.top > vh + evictMargin) {
        toEvict.push([el, r.height, state.guideMaps?.[vbSec] ? null : captureVBlockSpec(el)]);
      }
    });
    if (toEvict.length === 0) {
      return;
    }
    // Capture visual anchor BEFORE evicting blocks above the viewport so Safari never bounces
    let anchorEl: Element | null = null;
    let prevAnchorTop: number | null = null;
    if (hasAbove) {
      if (state.activeAnchor?.el && document.body.contains(state.activeAnchor.el)) {
        anchorEl = state.activeAnchor.el;
      } else {
        const probeY = Math.min(vh - 20, getStickyHeaderOffset() + 24);
        const hit = document.elementFromPoint(Math.round((window.innerWidth || 1200) / 2), probeY);
        anchorEl =
          hit?.closest?.('section.chapter, section.appendix, .route-spread, .boss-spread, .area-card, .ch-banner') ||
          hit;
      }
      if (anchorEl?.getBoundingClientRect) {
        prevAnchorTop = anchorEl.getBoundingClientRect().top;
      }
    }
    // Phase 2: Pure DOM writes
    for (let i = 0; i < toEvict.length; i++) {
      const item = toEvict[i];
      if (item) {
        _evictVBlock(item[0], item[1], item[2]);
      }
    }
    // Compensate synchronously before paint so eviction above the viewport causes 0.0px jump
    if (hasAbove && !ctx.scroll.pinActiveAnchor() && anchorEl && prevAnchorTop !== null && anchorEl.isConnected) {
      const residual = Math.round(anchorEl.getBoundingClientRect().top - prevAnchorTop);
      if (Math.abs(residual) >= 2) {
        window.scrollBy({ top: residual, left: 0, behavior: 'instant' });
        state.lastScrollY = window.scrollY || window.pageYOffset || 0;
        state.lastScrollTs = performance.now();
      }
    }
  }

  function _schedEvictVBlocks(): void {
    if (_evictTimer) {
      return;
    }
    _evictTimer = window.setTimeout(() => {
      _evictTimer = 0;
      if (!state.isAnchorScrolling) {
        _evictFarVBlocks();
      }
    }, 360);
  }

  function _injectVBlockHtml(
    el: HTMLElement | null | undefined,
    htmlStr: string | undefined,
    opts?: VBlockMountOpts,
  ): boolean | Promise<boolean> {
    if (opts?.current && !opts.current()) {
      if (el) {
        delete el.dataset['vbLoading'];
      }
      return false;
    }
    if (!el || el.dataset['vbMounted'] === '1' || !htmlStr) {
      return false;
    }
    const finish = pendingRoutes.get(el);
    if (finish) {
      finish();
      return true;
    }
    // Build the floor cards before the block is measured, including on cold deep links.
    if (!coreReady && htmlStr.includes('data-gym-layout=')) {
      return ensureCoreLoaded().then(
        () => (el.isConnected ? _injectVBlockHtml(el, htmlStr, opts) : false),
        () => {
          delete el.dataset['vbLoading'];
          if (!opts?.current || opts.current()) {
            _showVBlockErrorBtn(el, false);
          }
          return false;
        },
      );
    }
    const skipAnchor = state.suppressAboveAnchor || opts?.skipAnchor;
    const rectBefore = skipAnchor ? null : el.getBoundingClientRect();
    const anchorCutoff = rectBefore ? getTopbarHeight() : 0;
    const strictlyAbove = rectBefore && rectBefore.bottom <= anchorCutoff;
    let anchorEl: Element | null = null;
    let prevAnchorTop: number | null = null;
    if (strictlyAbove) {
      const cand = _findFollowingAnchor(el);
      if (cand) {
        anchorEl = cand;
        prevAnchorTop = cand.getBoundingClientRect().top;
      }
    }
    const prepared = preparedCards.get(el);
    preparedCards.delete(el);
    prepareQueue.delete(el);
    const fragment = prepared?.html === htmlStr ? prepared.fragment : parseCard(htmlStr);
    if (
      htmlStr.includes('static-') ||
      htmlStr.includes('leg-dex-card') ||
      htmlStr.includes('Dragonspiral') ||
      htmlStr.includes('Ultra Space') ||
      htmlStr.includes('Galarian Moltres') ||
      htmlStr.includes('Iron Leaves') ||
      htmlStr.includes('Boundless Black 2 Vol. II') ||
      htmlStr.includes('zone-427') ||
      htmlStr.includes('Johto Ferry') ||
      htmlStr.includes('post-Champ Unova rematches') ||
      htmlStr.includes('lvar-5-b2') ||
      htmlStr.includes('Reshiram or Zekrom')
    ) {
      el.dataset['encounterEdition'] = appState.edition;
    }
    _prehydrateFragment(fragment, el.dataset['vbSec']);
    ctx.tracker.syncTrkRoot(fragment);
    const arriving =
      rectBefore &&
      rectBefore.bottom > anchorCutoff &&
      rectBefore.top < innerHeight &&
      !state.isBootHydrating &&
      !state.isAnchorScrolling &&
      el.closest('#view-guide');
    if (
      arriving ||
      opts?.viewport ||
      (rectBefore && rectBefore.bottom > -blockMargin && rectBefore.top < innerHeight + blockMargin)
    ) {
      hydrateImgsNow(fragment);
    }
    if (
      rectBefore &&
      rectBefore.top > innerHeight + 800 &&
      !opts?.force &&
      appState.edition === 'unwritten' &&
      el.dataset['vbSec'] === 'ch-9' &&
      el.closest('[data-page-tail]') &&
      stageRouteColumns(el, fragment)
    ) {
      return true;
    }
    el.replaceChildren(fragment);
    return finishBlock(el, !!strictlyAbove, anchorEl, prevAnchorTop);
  }

  // Keep the slot's measured height until all columns are live. A jump into
  // a pending route must restore every anchor before measuring the target.
  function stageRouteColumns(el: HTMLElement, fragment: DocumentFragment): boolean {
    const columns = fragment.querySelectorAll<HTMLElement>('.v2-rf-bot > :is(.rs-enc-wrap, .rs-tr-wrap)');
    if (!columns.length) {
      return false;
    }
    const parts = Array.from(columns, (column) => {
      const marker = document.createComment('route-column');
      column.replaceWith(marker);
      return { marker, column };
    });
    el.replaceChildren(fragment);
    let frame = requestAnimationFrame(() => advance(false));
    function advance(immediate: boolean) {
      if (immediate) {
        cancelAnimationFrame(frame);
      }
      do {
        const part = parts.shift();
        if (!part || !el.contains(part.marker)) {
          pendingRoutes.delete(el);
          return;
        }
        part.marker.replaceWith(part.column);
      } while (immediate && parts.length);
      if (parts.length) {
        frame = requestAnimationFrame(() => advance(false));
        return;
      }
      pendingRoutes.delete(el);
      if (el.isConnected) {
        finishBlock(el, false, null, null);
      }
    }
    pendingRoutes.set(el, () => advance(true));
    return true;
  }

  function finishBlock(
    el: HTMLElement,
    strictlyAbove: boolean,
    anchorEl: Element | null,
    prevAnchorTop: number | null,
  ) {
    // Roster stats and moves attach after mount. Releasing the measured height
    // earlier lets WebKit clamp scrollY against a temporarily shorter page.
    const holdHeight =
      strictlyAbove && el.dataset['vbEvicted'] && Boolean(el.querySelector('[data-battle-roster], .rt-party'));
    if (!holdHeight) {
      el.style.minHeight = '';
    }
    el.dataset['vbMounted'] = '1';
    delete el.dataset['vbEvicted'];
    delete el.dataset['vbLoading'];
    delete el.dataset['vbRetry'];
    delete el.dataset['vbSkel'];
    const prevTimer = state.vbRetryTimers.get(el);
    if (prevTimer) {
      clearTimeout(prevTimer);
      state.vbRetryTimers.delete(el);
    }
    el.classList.remove('is-skel-vis');
    el.removeAttribute('aria-busy');
    state.mountedVBlocks.add(el);
    retentionObserver?.observe(el);
    _vbMountQueue.delete(el);
    viewportObserver?.unobserve(el);
    if (_vbObs) {
      _vbObs.unobserve(el);
    }
    if (_skelObs) {
      _skelObs.unobserve(el);
    }
    // Preload & pre-decode upcoming 3D maps in adjacent blocks so scrolling into them has 0 pop-in!
    if (!ctx.scroll.skippingWindow()) {
      _preloadUpcomingMaps(el.dataset['vbSec'] || '', Number(el.dataset['vb']));
    }
    const hostSec = el.closest('section.chapter, section.appendix');
    if (hostSec) {
      ctx.scroll.invalidateStkCache(hostSec);
    }
    if (!ctx.scroll.pinActiveAnchor() && anchorEl && prevAnchorTop !== null) {
      const residual = Math.round(anchorEl.getBoundingClientRect().top - prevAnchorTop);
      if (Math.abs(residual) > 1) {
        window.scrollBy({ top: residual, left: 0, behavior: 'instant' });
        state.lastScrollY = window.scrollY || window.pageYOffset || 0;
        state.lastScrollTs = performance.now();
      }
    }
    observeLazyImgs(el);
    upgradeWhereMapLinks(el).catch(() => {});
    if (
      typeof ctx.preferences.applyDiffScaling === 'function' &&
      (getDiffMult() !== 0 ||
        trainerProgress.size ||
        (appState.edition === 'unwritten' && el.querySelector('[data-st-tmk], .sd-card[data-ed-v2-rival]')))
    ) {
      if (trMonsReady) {
        ctx.preferences.applyDiffScaling(el);
      } else {
        ensureTrMonsLoaded()
          .then(() => {
            ctx.preferences.applyDiffScaling(el);
          })
          .catch(() => {});
      }
    }
    if (
      typeof ctx.preferences.applyGuideSeason === 'function' &&
      ctx.prefsState.guideSeason !== null &&
      ctx.prefsState.guideSeason !== undefined &&
      ctx.prefsState.guideSeason !== 0
    ) {
      ctx.preferences.applyGuideSeason(el);
    }
    requestAnimationFrame(() => {
      if (!el.dataset['vbMounted']) {
        return;
      }
      if (holdHeight) {
        el.style.minHeight = '';
      }
      ctx.tracker.syncTrkRoot(el);
      if (typeof ctx.preferences.hydrateGiftChoices === 'function' && el.querySelector('.gift-choice-card')) {
        ctx.preferences.hydrateGiftChoices();
      }
      if (typeof ctx.modalShell.syncScrollEdgeFades === 'function') {
        ctx.modalShell.syncScrollEdgeFades(el);
      }
      if (!state.isFastScrolling && ctx.win._refreshJourneyBar) {
        ctx.win._refreshJourneyBar();
      }
      _schedEvictVBlocks();
    });
    return true;
  }

  function _mountVBlock(el: HTMLElement | null | undefined, opts?: VBlockMountOpts): boolean | Promise<boolean> {
    if (!el || el.dataset['vbMounted'] === '1') {
      return false;
    }
    const finish = pendingRoutes.get(el);
    if (finish) {
      if (opts?.force || opts?.skipAnchor) {
        finish();
      }
      return true;
    }
    const secId = el.dataset['vbSec'] || '';
    const idx = Number(el.dataset['vb']);
    const list = state.sectionBlocks[secId];
    const htmlStr = list?.[idx];
    if (htmlStr) {
      _prefetchAdjacentPacks(secId, idx);
      return _injectVBlockHtml(el, htmlStr, opts);
    }
    const { pack } = _findPackForIndex(secId, idx);
    if (!pack) {
      return false;
    }
    const cachedPack = getCachedBlockPackSync(pack.url);
    if (cachedPack) {
      let secList = state.sectionBlocks[secId];
      if (!secList) {
        secList = [];
        state.sectionBlocks[secId] = secList;
      }
      for (let k = 0; k < cachedPack.length; k++) {
        secList[pack.start + k] = cachedPack[k];
      }
      _prefetchAdjacentPacks(secId, idx);
      if (secList[idx]) {
        return _injectVBlockHtml(el, secList[idx], opts);
      }
    }
    if (el.dataset['vbLoading'] === '1' && !opts?.force) {
      return false;
    }
    el.dataset['vbLoading'] = '1';
    const prevErr = el.querySelector(':scope > .vb-chunk-error');
    if (prevErr) {
      prevErr.remove();
    }
    _populateVBlockSkeleton(el);
    const force = Boolean(opts && (opts.skipAnchor || opts.force));
    return (async (): Promise<boolean> => {
      let packBlocks: string[];
      try {
        packBlocks = await fetchBlockPack(pack.url);
      } catch (error) {
        delete el.dataset['vbLoading'];
        if (opts?.current && !opts.current()) {
          return false;
        }
        if (!el.isConnected || el.dataset['vbMounted'] === '1') {
          return false;
        }
        if (_vbObs) {
          _vbObs.observe(el);
        }
        if (_skelObs && !state.guideMaps?.[el.dataset['vbSec'] || '']) {
          _skelObs.observe(el);
        }
        if (
          error &&
          typeof error === 'object' &&
          'isStaleAsset' in error &&
          (error as { isStaleAsset?: boolean }).isStaleAsset
        ) {
          if (_triggerStaleAssetReload()) {
            return false;
          }
          _showVBlockErrorBtn(el, true);
          return false;
        }
        const attempt = Number(el.dataset['vbRetry'] || '0');
        const delay =
          typeof navigator === 'undefined' || navigator.onLine !== false ? computeRetryDelayMs(attempt) : null;
        if (delay === null) {
          _showVBlockErrorBtn(el, false);
        } else {
          el.dataset['vbRetry'] = String(attempt + 1);
          const prevTimer = state.vbRetryTimers.get(el);
          if (prevTimer) {
            clearTimeout(prevTimer);
          }
          const tid = window.setTimeout(() => {
            state.vbRetryTimers.delete(el);
            if (!el.isConnected || el.dataset['vbMounted'] === '1' || el.dataset['vbLoading'] === '1') {
              return;
            }
            const r = el.getBoundingClientRect();
            const vh = window.innerHeight || 900;
            if ((r.width > 0 || r.height > 0) && r.top < vh + 2400 && r.bottom > -1200) {
              void _mountVBlock(el);
            }
          }, delay);
          state.vbRetryTimers.set(el, tid);
        }
        return false;
      }
      delete el.dataset['vbLoading'];
      let secList = state.sectionBlocks[secId];
      if (!secList) {
        secList = [];
        state.sectionBlocks[secId] = secList;
      }
      for (let k = 0; k < packBlocks.length; k++) {
        secList[pack.start + k] = packBlocks[k];
      }
      if (opts?.current && !opts.current()) {
        return false;
      }
      _prefetchAdjacentPacks(secId, idx);
      if (el.dataset['vbMounted'] === '1') {
        return true;
      }
      if (!force) {
        const r = el.getBoundingClientRect();
        const vh = window.innerHeight || 900;
        const anchorCutoff = getTopbarHeight();
        if (
          (r.width === 0 && r.height === 0) ||
          r.bottom < -blockMargin ||
          r.top > vh + blockMargin ||
          ctx.scroll.shouldDeferAbove(r.bottom, anchorCutoff)
        ) {
          if (_vbObs) {
            _vbObs.observe(el);
          }
          return false;
        }
        if (r.top < vh && r.bottom > anchorCutoff && !state.isAnchorScrolling && !state.isBootHydrating) {
          return _injectVBlockHtml(el, secList[idx], opts);
        }
        // Queue through the frame-budgeted drainer so 4 blocks from one pack never freeze a frame.
        _enqueueVBlockMount(el);
        return true;
      }
      // Forced anchor jump mounts immediately so ctx.scroll.scrollToAnchor resolves synchronously
      return _injectVBlockHtml(el, secList[idx], opts);
    })();
  }

  const _vbObs =
    'IntersectionObserver' in window
      ? new IntersectionObserver(
          (entries) => {
            if (state.isAnchorScrolling || state.isBootHydrating) {
              return;
            }
            const anchorCutoff = getTopbarHeight();
            for (const ent of entries) {
              if (!ent.isIntersecting) {
                continue;
              }
              const vb = ent.target;
              if (!isHtmlElement(vb)) {
                continue;
              }
              if (vb.dataset['vbMounted'] === '1') {
                _vbObs?.unobserve(vb);
                continue;
              }
              // Always warm pack into RAM even when deferred; drain queue handles frame budgeting
              _prefetchVBlockPack(vb);
              if (ctx.scroll.shouldDeferAbove(ent.boundingClientRect.bottom, anchorCutoff)) {
                continue;
              }
              _enqueueVBlockMount(vb);
            }
          },
          { rootMargin: `${blockMargin}px 0px` },
        )
      : null;

  function _flushVisibleLazy(): void {
    if (state.isBootHydrating && document.documentElement.dataset['bootHash'] !== '1') {
      ctx.scroll.finishBootHashReveal();
    }
    if (state.isBootHydrating) {
      return;
    }
    // Mid-fling: never walk the whole document for mounts/decodes.
    if (state.isFastScrolling) {
      return;
    }
    state.lastFlushScrollY = window.scrollY || window.pageYOffset || 0;
    const vh = window.innerHeight || 900;
    const anchorCutoff = getTopbarHeight();
    // Phase 1: Pure layout reads (zero writes  -  eliminates interleaved forced reflows!)
    const secsToHyd: HTMLElement[] = [];
    if (state.guidePages && appState.view === 'guide') {
      const activeChapter = document.querySelector<HTMLElement>('#view-guide > .chapter[data-page-active].lazy-sec');
      if (activeChapter) {
        secsToHyd.push(activeChapter);
      }
    }
    document.querySelectorAll<HTMLElement>('section.lazy-sec').forEach((sec) => {
      if (secsToHyd.includes(sec)) {
        return;
      }
      const r = sec.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) {
        return;
      }
      if (r.top < vh + 2600 && r.bottom > -1400) {
        if (ctx.scroll.shouldDeferAbove(r.bottom, anchorCutoff)) {
          if (sec.dataset['chunk']) {
            prefetchSectionChunk(sec.dataset['chunk']);
          }
        } else {
          secsToHyd.push(sec);
        }
      }
    });
    const vbsToMount: HTMLElement[] = [];
    document.querySelectorAll<HTMLElement>('.vblock:not([data-vb-mounted])').forEach((vb) => {
      const r = vb.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) {
        return;
      }
      if (r.top < vh + 2200 && r.bottom > -1200) {
        if (ctx.scroll.shouldDeferAbove(r.bottom, anchorCutoff)) {
          _prefetchVBlockPack(vb);
        } else {
          vbsToMount.push(vb);
        }
      }
    });
    const imgsToHyd: HTMLImageElement[] = [];
    document
      .querySelectorAll<HTMLImageElement>(
        'img[data-mon]:not([data-hyd]),img[data-map]:not([data-hyd]),img[data-trspr]:not([data-hyd]),img[data-item]:not([data-hyd])',
      )
      .forEach((img) => {
        const r = img.getBoundingClientRect();
        if (r.width === 0 && r.height === 0) {
          return;
        }
        if (r.top < vh + 900 && r.bottom > -600) {
          imgsToHyd.push(img);
        }
      });
    // Phase 2: Enqueue sections & vblocks into the frame-budgeted drainer instead of dumping all in 1 frame
    for (let i = 0; i < secsToHyd.length; i++) {
      _enqueueSectionHydrate(secsToHyd[i]);
    }
    for (let i = 0; i < vbsToMount.length; i++) {
      _prefetchVBlockPack(vbsToMount[i]);
      _enqueueVBlockMount(vbsToMount[i]);
    }
    for (let i = 0; i < imgsToHyd.length; i++) {
      _hydrateImgEl(imgsToHyd[i]);
    }
    _schedEvictVBlocks();
  }

  function armListeners(): void {
    window.addEventListener(
      'wheel',
      (event) => {
        if (nativeWheel) {
          return;
        }
        state.wheelOrigin = isElement(event.target) ? event.target.closest('.vblock') : null;
        if (wheelIdle) {
          clearTimeout(wheelIdle);
        }
        if (largeWheelStep(event)) {
          smallSteps = 0;
          if (wheelIdle) {
            armLargeSteps();
          }
          return;
        }
        // Reset even after a one- or two-sample tail. Otherwise the first
        // small input of the next gesture disarms its accelerating step.
        if (++smallSteps === (safariWheel ? 1 : 3)) {
          window.removeEventListener('wheel', prepareLargeStep, safariWheel);
        }
        // A long paint can separate two samples in the same native gesture.
        // Avoid rebuilding WebKit's blocking event region mid-scroll.
        wheelIdle = window.setTimeout(armLargeSteps, safariWheel || smallSteps >= 3 ? 400 : scrollSettleDelayMs(true));
      },
      { passive: true },
    );

    // A modal can stay open indefinitely. Resume pending work on the final
    // unlock instead of running an animation loop behind the dialog.
    new MutationObserver(() => {
      if (!isBodyScrollLocked() && (_vbMountQueue.size || _secHydQueue.size)) {
        _scheduleMountDrain();
      }
    }).observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
  }

  return {
    hydrateImgEl: _hydrateImgEl,
    preloadMapsInHtml: _preloadMapsInHtml,
    preloadUpcomingMaps: _preloadUpcomingMaps,
    prehydrateFragment: _prehydrateFragment,
    observeLazyImgs,
    hydrateImgsNow,
    warmArtwork,
    populateVBlockSkeleton: _populateVBlockSkeleton,
    prefetchVBlockPack: _prefetchVBlockPack,
    scheduleMountDrain: _scheduleMountDrain,
    enqueueVBlockMount: _enqueueVBlockMount,
    enqueueSectionHydrate: _enqueueSectionHydrate,
    scheduleFlushVisibleLazy: _scheduleFlushVisibleLazy,
    triggerStaleAssetReload: _triggerStaleAssetReload,
    evictVBlock: _evictVBlock,
    schedEvictVBlocks: _schedEvictVBlocks,
    mountVBlock: _mountVBlock,
    flushVisibleLazy: _flushVisibleLazy,
    coverCurrentViewport,
    observeSkeleton(el: Element) {
      if (!_skelObs) {
        return false;
      }
      _skelObs.observe(el);
      return true;
    },
    unobserveSkeleton(el: Element) {
      _skelObs?.unobserve(el);
    },
    observePreparation(el: Element) {
      preparationObserver?.observe(el);
    },
    observeViewport(el: Element) {
      viewportObserver?.observe(el);
    },
    unobserveViewport(el: Element) {
      viewportObserver?.unobserve(el);
    },
    observeVBlock(el: Element) {
      _vbObs?.observe(el);
    },
    unobserveVBlock(el: Element) {
      _vbObs?.unobserve(el);
    },
    hasVBlockObserver() {
      return Boolean(_vbObs);
    },
    hasSkeletonObserver() {
      return Boolean(_skelObs);
    },
    armListeners,
  };
}
