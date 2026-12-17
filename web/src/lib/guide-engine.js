// Core Guide Runtime Engine (Hydration, 3D Atlas, Modals, Tracker, Difficulty, Season, Journey Spy)
// Extracted into a clean ES module orchestrated by Svelte 5 (App.svelte + components/*).
import { giftRowTarget, giftTargets } from './atlas-gifts';
import {
  BASE, META, BLANK_GIF, TYPES, TCOL, TFG, TYPE_EFF, TYPE_IMG, CAT_IMG, CAT_LBL,
  GYM_BADGES, TRK_TOTALS_INIT, TR_TID_TO_KEY, REF_SEC_SET,
  MON_IMG, TR_SPR_IMG, ITEM_ICONS, getMapImg, getShinyImg,
  isSpritePackReady, isShinyPackReady, ensureSpritePackLoaded, ensureShinyPackLoaded,
  getMapLqip, preloadMapImg, replaceUiEmojis, replaceUiEmojisInNode,
  hasRomAnimation, loadRomAnimation, resolveAnimatedSpriteUrl,
  trkKeyForTid, esc, tpill, catImg,
} from './assets';
import {
  MAPS_META, MOVES, TM_STD, TM_EXT, ITEMS_DB, ABILITIES_DB,
  EVO_EDGES, EVO_PARENTS, DEX, DEX_IDX, DEX_BY_I, DEX_BY_NAME, DEX_BY_DEXNUM, PF_DATA,
  coreReady, dexIdxReady, dexReady, trMonsReady,
  ensureCoreLoaded, ensureDexIndexLoaded, ensureDexLoaded, ensureTrMonsLoaded, ensureIdMapLoaded,
  getIdMapSync, getTrainers, getTrainerMons, getBossByPidx,
  getCachedSectionChunkSync, getCachedBlockPackSync, fetchSectionChunk, prefetchSectionChunk,
  fetchBlockPack, prefetchBlockPack, setPackEvictHandler, onDexIdxReady, onDexReady,
} from './data';
import {
  computeRetryDelayMs,
  shouldAutoReloadForStaleAsset,
  shouldFlushOnScrollProgress,
} from './lazy-recovery';
import {
  TRK, saveTrk, isTrk, savePref, appState, showGuideToast, hideGuideToast,
} from './state.svelte';
import { trainerLevel, trainerStages } from './level-caps-data';
import { saveTrkPct, getSavedTrkPct } from './boot-sync';
import { ensureTutorsLoaded, getTutorsSync, ensureWildHeldLoaded, getWildHeldSync } from './extras-data';
import {
  REF_PAGE_BY_ID,
  TOOL_PAGE_BY_ID,
  isRefSubAnchor,
  isToolAnchor,
  resolveRefPageId,
  resolveToolPageId,
} from './page-routes';
import {
  bindRouter,
  migrateLegacyHashIfNeeded,
  routeFromViewTarget,
  routeToViewTarget,
  writeRoute,
} from './router';
import {
  resolveDexSpecialAnchor,
  resolveGrottoAnchor,
  resolveMartAnchor,
  resolveTmAnchor,
} from './specific-anchors';
import { buildVBlockSkeletonHtml, captureVBlockSpec, inferVBlockSpec } from './guide-skeletons';
import {
  STAT_LABELS,
  getFormatMeta,
  cleanTrainerName,
  cleanTrainerRole,
  findTrainerBadge,
  resolveDifficultyTid,
  formatNatureHint,
  computeTeamScouting,
} from './trainer-dossier';
import {
  STICKY_SCROLL_GAP as _STICKY_SCROLL_GAP,
  STK_CARD_HDR_SEL as _STK_CARD_HDR_SEL,
  computeStickyHeaderOffset,
} from './sticky-scroll';
import { canModalScrollInDirection } from './modal-scroll';
import { computeTopMenuPosition } from './topbar-dropdown';

let _profileLoader = () => Promise.resolve();
export function setProfileLoader(fn) {
  _profileLoader = fn;
}
function ensureProfileLoaded() {
  return _profileLoader();
}

let _patcherLoader = () => Promise.resolve();
export function setPatcherLoader(fn) {
  _patcherLoader = fn;
}
function ensurePatcherLoaded() {
  return _patcherLoader();
}

let _creditsLoader = () => Promise.resolve();
export function setCreditsLoader(fn) {
  _creditsLoader = fn;
}
function ensureCreditsLoaded() {
  return _creditsLoader();
}
let _featuresLoader = () => Promise.resolve();
export function setFeaturesLoader(fn) {
  _featuresLoader = fn;
}
function ensureFeaturesLoaded() {
  return _featuresLoader();
}

let _engineMounted = false;
export function mountGuideEngine() {
  if (_engineMounted) return;
  _engineMounted = true;

// Lazy Viewport Image Hydrator (decodes only sprites/maps near viewport — prevents mobile GPU RAM spikes)
function _clearShimmerWhenReady(el) {
  if (!el || !el.classList || !el.classList.contains('img-shimmer')) return;
  const done = () => el.classList.remove('img-shimmer');
  if (el.complete && el.naturalWidth > 0) done();
  else {
    el.addEventListener('load', done, { once: true });
    el.addEventListener('error', done, { once: true });
  }
}
function _hydrateImgEl(el) {
  if (!el || el.dataset.hyd === '1') return;
  let u = '';
  let isInRamSprite = false;
  if (el.dataset.mon) {
    const isShiny = el.dataset.monShiny === '1';
    u = (isShiny ? (getShinyImg(el.dataset.mon) || MON_IMG[el.dataset.mon]) : MON_IMG[el.dataset.mon]) || '';
    isInRamSprite = isShiny ? isShinyPackReady() : isSpritePackReady();
  } else if (el.dataset.map) {
    u = getMapImg(el.dataset.map);
  } else if (el.dataset.trspr) {
    u = TR_SPR_IMG[el.dataset.trspr] || '';
    isInRamSprite = isSpritePackReady();
  } else if (el.dataset.item) {
    u = ITEM_ICONS[el.dataset.item] || '';
    isInRamSprite = isSpritePackReady();
  }
  el.dataset.hyd = '1';
  if (el.dataset.map) {
    const lqip = getMapLqip(el.dataset.map);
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
      if (el.complete && el.naturalWidth > 0) clearBg();
      else {
        el.addEventListener('load', clearBg, { once: true });
        el.addEventListener('error', clearBg, { once: true });
      }
    } else {
      el.classList.remove('img-shimmer');
    }
    const vp = el.closest && el.closest('.atlas-viewport');
    if (vp) {
      const runLay = () => requestAnimationFrame(() => layoutAtlasViewport(vp));
      if (el.complete && el.naturalWidth > 0) runLay();
      else el.addEventListener('load', runLay, { once: true });
    }
    return;
  }
  if (u) {
    if (isInRamSprite) {
      // In-memory blob: URL — decode asynchronously off the main thread so mounting
      // heavy cards never stalls compositor tile rasterization during fast scrolling.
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
function _preloadMapsInHtml(htmlStr) {
  if (!htmlStr || htmlStr.indexOf('data-map="') < 0) return;
  _DATA_MAP_RE.lastIndex = 0;
  let m;
  while ((m = _DATA_MAP_RE.exec(htmlStr)) !== null) {
    preloadMapImg(m[1]);
  }
}
function _preloadUpcomingMaps(secId, idx) {
  const list = _sectionBlocks[secId];
  if (!list) return;
  if (list[idx + 1]) _preloadMapsInHtml(list[idx + 1]);
  if (list[idx + 2]) _preloadMapsInHtml(list[idx + 2]);
  if (idx > 0 && list[idx - 1]) _preloadMapsInHtml(list[idx - 1]);
}
function _prehydrateFragment(frag) {
  if (!frag) return;
  if (typeof _upgradeAtlasChrome === 'function') _upgradeAtlasChrome(frag);
  const packReady = isSpritePackReady();
  frag.querySelectorAll('img[data-mon],img[data-map],img[data-trspr],img[data-item]').forEach(img => {
    // Always hydrate sprites synchronously when binary sprite pack is in RAM, AND kick off 3D maps immediately!
    if (img.dataset.map || packReady) _hydrateImgEl(img);
  });
}
let _anchorJumpToken = 0;
let _activeAnchor = null;
let _suppressAboveAnchor = false;
let _isAnchorScrolling = false;
let _isBootHydrating = document.documentElement.dataset.bootHash === '1';
let _isFastScrolling = false;
let _scrollDir = 0; // +1 down, -1 up, 0 idle / programmatic jump
let _scrollVelocity = 0;
let _lastScrollY = 0;
let _lastFlushScrollY = window.scrollY || window.pageYOffset || 0;
let _lastScrollTs = 0;
let _scrollSettleTimer = 0;

function _finishBootHashReveal() {
  const wasBoot = _isBootHydrating || document.documentElement.dataset.bootHash === '1';
  _isBootHydrating = false;
  if (!wasBoot) return;
  syncHeaderOffsetVar();
  if (typeof syncScrollEdgeFades === 'function') syncScrollEdgeFades(document);
  if (typeof window._refreshJourneyBar === 'function') window._refreshJourneyBar(true);
  delete document.documentElement.dataset.bootHash;
  requestAnimationFrame(() => {
    _flushVisibleLazy();
    requestAnimationFrame(() => document.documentElement.classList.remove('no-trans'));
  });
}
if (_isBootHydrating) {
  setTimeout(() => {
    if (_isBootHydrating) _finishBootHashReveal();
  }, 1800);
}

function _shouldDeferAbove(rectBottom, anchorCutoff) {
  if (rectBottom > anchorCutoff) return false;
  // Never mutate DOM height strictly above the sticky header while idle,
  // right after an anchor jump, while scrolling down, or during fast flings:
  // mutating height above triggers window.scrollBy() coordinate jumps that
  // evict iOS Safari's compositor tile cache and flash black tiles.
  return _scrollDir >= 0 || _isFastScrolling;
}

function _setFastScrolling(val) {
  const next = !!val;
  if (_isFastScrolling === next) return;
  _isFastScrolling = next;
  document.documentElement.classList.toggle('is-fast-scrolling', next);
}

function _findFollowingAnchor(el) {
  let cand = el ? el.nextElementSibling : null;
  while (cand && cand.getBoundingClientRect().height === 0) cand = cand.nextElementSibling;
  if (!cand && el) {
    let secCand = el.closest && el.closest('section') ? el.closest('section').nextElementSibling : null;
    while (secCand && secCand.getBoundingClientRect().height === 0) secCand = secCand.nextElementSibling;
    cand = secCand;
  }
  return cand || null;
}

function _pinActiveAnchor() {
  const aa = _activeAnchor;
  if (!aa || aa.token !== _anchorJumpToken || performance.now() > aa.until) {
    _activeAnchor = null;
    return false;
  }
  if (!aa.el || !document.body.contains(aa.el)) return false;
  const desiredY = _computeAnchorY(aa.el, aa.opts);
  const curY = window.scrollY || window.pageYOffset || 0;
  if (Math.abs(desiredY - curY) >= 1) {
    window.scrollTo({ top: desiredY, behavior: 'instant' });
    _lastScrollY = window.scrollY || window.pageYOffset || desiredY;
    _lastScrollTs = performance.now();
    return true;
  }
  return false;
}
const _imgObs = ('IntersectionObserver' in window) ? new IntersectionObserver(entries => {
  if (_isAnchorScrolling) return;
  const packReady = isSpritePackReady();
  if (_isFastScrolling && !packReady) return;
  for (const ent of entries) {
    if (!ent.isIntersecting) continue;
    const t = ent.target;
    if (_isFastScrolling && t.dataset.map) continue;
    _hydrateImgEl(t);
    _imgObs.unobserve(t);
  }
}, { rootMargin: '2400px 0px' }) : null;

function _trackScrollVelocity() {
  const now = performance.now();
  const y = window.scrollY || window.pageYOffset || 0;
  const dySigned = y - _lastScrollY;
  const dy = Math.abs(dySigned);
  const dt = now - _lastScrollTs;
  const prevDir = _scrollDir;
  if (dySigned > 2) _scrollDir = 1;
  else if (dySigned < -2) _scrollDir = -1;
  if (dy > 2400) {
    _scrollVelocity = Math.max(_scrollVelocity, 16000);
    _setFastScrolling(true);
  } else if (_lastScrollTs > 0 && dt > 0 && dt < 240) {
    const vel = (dy / dt) * 1000; // px/sec
    _scrollVelocity = vel;
    if (vel > 6500) {
      _setFastScrolling(true);
    } else if (_isFastScrolling && vel < 1800) {
      _setFastScrolling(false);
      _scheduleFlushVisibleLazy();
      _schedStickyCardTitles();
    }
  }
  if (shouldFlushOnScrollProgress(y, _lastFlushScrollY, prevDir, _scrollDir, _isFastScrolling)) {
    _scheduleFlushVisibleLazy();
  }
  _lastScrollY = y;
  _lastScrollTs = now;
  if (_scrollSettleTimer) clearTimeout(_scrollSettleTimer);
  _scrollSettleTimer = setTimeout(() => {
    _scrollVelocity = 0;
    _setFastScrolling(false);
    // Always run a lightweight visible sweep on scroll settle so edge-triggered
    // IntersectionObserver skips (e.g. upward scroll into a deferred/evicted block)
    // can never leave a visible skeleton stuck on screen.
    _scheduleFlushVisibleLazy();
    _schedStickyCardTitles();
    if (window._refreshJourneyBar) window._refreshJourneyBar();
  }, 110);
}
window.addEventListener('scroll', _trackScrollVelocity, { passive: true });
['pointerdown', 'touchstart'].forEach(ev => window.addEventListener(ev, () => {
  if (_isFastScrolling) {
    _scrollVelocity = 0;
    _setFastScrolling(false);
    _scheduleFlushVisibleLazy();
    _schedStickyCardTitles();
  }
}, { passive: true }));
window.addEventListener('resize', () => _scheduleFlushVisibleLazy(), { passive: true });
window.addEventListener('orientationchange', () => _scheduleFlushVisibleLazy(), { passive: true });
window.addEventListener('pageshow', () => {
  _scrollVelocity = 0;
  _setFastScrolling(false);
  _isAnchorScrolling = false;
  if (_isBootHydrating && document.documentElement.dataset.bootHash !== '1') _finishBootHashReveal();
  _scheduleFlushVisibleLazy();
});
document.addEventListener('visibilitychange', () => {
  if (document.visibilityState !== 'visible') return;
  _scrollVelocity = 0;
  _setFastScrolling(false);
  _isAnchorScrolling = false;
  if (_isBootHydrating && document.documentElement.dataset.bootHash !== '1') _finishBootHashReveal();
  document.querySelectorAll('.vblock[data-vb-retry], section.lazy-sec[data-chunk-retry]').forEach(el => {
    delete el.dataset.vbRetry;
    delete el.dataset.chunkRetry;
  });
  _scheduleFlushVisibleLazy();
});
window.addEventListener('online', () => {
  document.querySelectorAll('.vblock[data-vb-retry], section.lazy-sec[data-chunk-retry]').forEach(el => {
    delete el.dataset.vbRetry;
    delete el.dataset.chunkRetry;
  });
  _scheduleFlushVisibleLazy();
});

function observeLazyImgs(root) {
  const scope = root || document;
  // Clear shimmer on any native loading="lazy" images that already finished decoding
  scope.querySelectorAll('img.img-shimmer:not([data-mon]):not([data-map]):not([data-trspr]):not([data-item])').forEach(_clearShimmerWhenReady);
  const imgs = scope.querySelectorAll('img[data-mon],img[data-map],img[data-trspr],img[data-item]');
  if (!_imgObs) { imgs.forEach(_hydrateImgEl); return; }
  imgs.forEach(img => {
    if (img.dataset.hyd === '1') return;
    _imgObs.observe(img);
  });
}
function hydrateImgsNow(root) {
  if (!root) return;
  root.querySelectorAll('img[data-mon],img[data-map],img[data-trspr],img[data-item]').forEach(_hydrateImgEl);
}

// Sticky Header Offset & Foolproof Scroll-To-Anchor Engine
function getNavBarHeight() {
  const tb = document.getElementById('guide-topbar') || document.querySelector('.topbar');
  return tb ? Math.floor(tb.getBoundingClientRect().height) : 44;
}
function getRibbonHeight() {
  const qx = document.querySelector('.qx-ribbon');
  return qx ? Math.floor(qx.getBoundingClientRect().height) : 0;
}
function getJourneyHeight() {
  const jd = document.getElementById('journey-dock');
  return jd ? Math.floor(jd.getBoundingClientRect().height) : 0;
}
function getTopbarHeight() {
  const hdr = document.getElementById('site-header');
  if (hdr) {
    const h = Math.floor(hdr.getBoundingClientRect().height);
    if (h > 0) return h;
  }
  return getNavBarHeight() + getRibbonHeight() + getJourneyHeight();
}
function getStickyHeaderOffset(el) {
  return computeStickyHeaderOffset(getTopbarHeight(), el);
}
function getScrollBottomPad() {
  const lsBar = document.getElementById('ls-live-bar');
  const hasBar = !!(lsBar && !lsBar.hidden && lsBar.getBoundingClientRect().height > 0);
  return hasBar ? 76 : 52;
}
let _stkCardRaf = 0;
const _stkHdrCache = new WeakMap();
const _stuckSet = new Set();
function _invalidateStkCache(sec) {
  if (sec) _stkHdrCache.delete(sec);
}
function _getSecStkHdrs(sec) {
  let list = _stkHdrCache.get(sec);
  if (!list) {
    list = Array.from(sec.querySelectorAll(_STK_CARD_HDR_SEL)).map(hdr => {
      const card = hdr.parentElement;
      const bigTtl = (card && hdr.classList.contains('card-stk-hdr'))
        ? card.querySelector('.mp-title, .mb-title, .sd-hdr h3, .gp-banner h3')
        : null;
      return { hdr, card, bigTtl, isCardStk: hdr.classList.contains('card-stk-hdr') };
    });
    _stkHdrCache.set(sec, list);
  }
  return list;
}
function syncStickyCardTitles() {
  const view = document.documentElement.dataset.view || 'guide';
  if (view === 'dex') {
    if (_stuckSet.size) {
      _stuckSet.forEach(hdr => hdr.classList.remove('is-stuck'));
      _stuckSet.clear();
    }
    return;
  }
  const tbH = getTopbarHeight();
  const vh = window.innerHeight || 900;
  const rootId = view === 'ref' ? 'view-ref' : (view === 'profile' ? 'view-profile' : 'view-guide');
  const root = document.getElementById(rootId) || document;
  const containers = root.querySelectorAll(':scope > section, section.chapter, section.appendix');
  const scopes = containers.length ? containers : [root];

  // Phase 1: Pure DOM layout reads (zero writes — eliminates forced synchronous reflow thrashing!)
  const nextStuck = new Set();
  for (let si = 0; si < scopes.length; si++) {
    const sec = scopes[si];
    if (sec.classList && sec.classList.contains('lazy-sec')) continue;
    const sr = sec.getBoundingClientRect();
    if (sr.height === 0 || sr.bottom <= tbH || sr.top >= vh + 120) continue;
    const items = _getSecStkHdrs(sec);
    for (let i = 0; i < items.length; i++) {
      const it = items[i];
      if (!it.card) continue;
      const cr = it.card.getBoundingClientRect();
      if (cr.height === 0 || cr.bottom <= tbH || cr.top >= vh) continue;
      const hr = it.hdr.getBoundingClientRect();
      if (hr.top <= tbH + 2 && cr.bottom > hr.bottom + 8) {
        if (it.isCardStk && it.bigTtl) {
          if (it.bigTtl.getBoundingClientRect().bottom <= hr.bottom + 4) nextStuck.add(it.hdr);
        } else {
          nextStuck.add(it.hdr);
        }
      }
    }
  }

  // Phase 2: Pure DOM writes (only touch elements whose stuck state actually changed!)
  _stuckSet.forEach(hdr => {
    if (!nextStuck.has(hdr)) {
      hdr.classList.remove('is-stuck');
      _stuckSet.delete(hdr);
    }
  });
  nextStuck.forEach(hdr => {
    if (!_stuckSet.has(hdr)) {
      hdr.classList.add('is-stuck');
      _stuckSet.add(hdr);
    }
  });
}
function _schedStickyCardTitles() {
  if (_stkCardRaf || _isFastScrolling) return;
  _stkCardRaf = requestAnimationFrame(() => {
    _stkCardRaf = 0;
    if (_isFastScrolling) return;
    syncStickyCardTitles();
  });
}
let _lastNavH = -1;
let _lastQxH = -1;
let _lastJourneyH = -1;
let _lastTopbarH = -1;
let _lastBotPad = -1;
function syncHeaderOffsetVar() {
  const navH = getNavBarHeight();
  const qxH = getRibbonHeight();
  const journeyH = getJourneyHeight();
  const hdrEl = document.getElementById('site-header');
  const hdrH = hdrEl ? Math.floor(hdrEl.getBoundingClientRect().height) : 0;
  const tbH = hdrH > 0 ? hdrH : (navH + qxH + journeyH);
  const botPad = getScrollBottomPad();
  if (navH !== _lastNavH) {
    _lastNavH = navH;
    document.documentElement.style.setProperty('--nav-h', navH + 'px');
  }
  if (qxH !== _lastQxH) {
    _lastQxH = qxH;
    document.documentElement.style.setProperty('--qx-h', qxH + 'px');
  }
  if (journeyH !== _lastJourneyH) {
    _lastJourneyH = journeyH;
    document.documentElement.style.setProperty('--journey-h', journeyH + 'px');
  }
  if (tbH !== _lastTopbarH) {
    _lastTopbarH = tbH;
    document.documentElement.style.setProperty('--topbar-h', tbH + 'px');
    document.documentElement.style.setProperty('--hdr-offset', (tbH + _STICKY_SCROLL_GAP) + 'px');
  }
  if (botPad !== _lastBotPad) {
    _lastBotPad = botPad;
    document.documentElement.style.setProperty('--scroll-bot-pad', botPad + 'px');
  }
  _schedStickyCardTitles();
}
syncHeaderOffsetVar();
window.addEventListener('resize', syncHeaderOffsetVar, { passive: true });
window.addEventListener('scroll', _schedStickyCardTitles, { passive: true });
const _shEl = document.getElementById('site-header');
const _tbEl = document.getElementById('guide-topbar') || document.querySelector('.topbar');
const _qxEl = document.querySelector('.qx-ribbon');
const _jdEl = document.getElementById('journey-dock');
if (_shEl && 'ResizeObserver' in window) new ResizeObserver(syncHeaderOffsetVar).observe(_shEl);
if (_qxEl && 'ResizeObserver' in window) new ResizeObserver(syncHeaderOffsetVar).observe(_qxEl);
if (_jdEl && 'ResizeObserver' in window) new ResizeObserver(syncHeaderOffsetVar).observe(_jdEl);
if (_shEl || _tbEl || _jdEl) {
  if (_tbEl && 'ResizeObserver' in window) new ResizeObserver(syncHeaderOffsetVar).observe(_tbEl);
  let _tbTx = 0, _tbTy = 0;
  const _onHdrTouchStart = (e) => {
    if (e.touches && e.touches.length) { _tbTx = e.touches[0].clientX; _tbTy = e.touches[0].clientY; }
  };
  const _guardTopbarScroll = (e) => {
    const pop = e.target && e.target.closest && e.target.closest('.tb-pop, .qx-team-pop, .qx-mob-pop');
    if (pop && pop.scrollHeight > pop.clientHeight + 1) return;
    const jbar = e.target && e.target.closest && e.target.closest('.journey-bar');
    if (jbar && jbar.scrollWidth > jbar.clientWidth + 1) {
      if (e.type === 'wheel') {
        if (Math.abs(e.deltaY) > Math.abs(e.deltaX) && e.cancelable) e.preventDefault();
        return;
      }
      if (e.type === 'touchmove' && e.touches && e.touches.length) {
        const dx = Math.abs(e.touches[0].clientX - _tbTx);
        const dy = Math.abs(e.touches[0].clientY - _tbTy);
        if (dy > dx && e.cancelable) e.preventDefault();
        return;
      }
    }
    if (e.cancelable) e.preventDefault();
  };
  const _guardTarget = _shEl || null;
  if (_guardTarget) {
    _guardTarget.addEventListener('touchstart', _onHdrTouchStart, { passive: true });
    _guardTarget.addEventListener('wheel', _guardTopbarScroll, { passive: false });
    _guardTarget.addEventListener('touchmove', _guardTopbarScroll, { passive: false });
  } else {
    if (_tbEl) {
      _tbEl.addEventListener('touchstart', _onHdrTouchStart, { passive: true });
      _tbEl.addEventListener('wheel', _guardTopbarScroll, { passive: false });
      _tbEl.addEventListener('touchmove', _guardTopbarScroll, { passive: false });
    }
    if (_jdEl) {
      _jdEl.addEventListener('touchstart', _onHdrTouchStart, { passive: true });
      _jdEl.addEventListener('wheel', _guardTopbarScroll, { passive: false });
      _jdEl.addEventListener('touchmove', _guardTopbarScroll, { passive: false });
    }
  }
}

const _sectionBlocks = Object.create(null);
const _sectionPacks = Object.create(null);
const _packUrlToMeta = Object.create(null);
const _mountedVBlocks = new Set();
const _vbCapturedSpecs = new WeakMap();
const _vbMountQueue = new Set();
const _secHydQueue = new Set();
let _mountDrainRaf = 0;
let _flushLazyRaf = 0;
let _evictTimer = 0;

function _populateVBlockSkeleton(el) {
  if (!el || el.dataset.vbMounted === '1' || el.dataset.vbSkel === '1') return;
  const spec = _vbCapturedSpecs.get(el) || inferVBlockSpec(el);
  if (!spec || !spec.length) return;
  el.innerHTML = buildVBlockSkeletonHtml(spec);
  el.dataset.vbSkel = '1';
  el.classList.add('is-skel-vis');
  el.setAttribute('aria-busy', 'true');
}

function _clearVBlockSkeleton(el) {
  if (!el || el.dataset.vbMounted === '1' || el.dataset.vbLoading === '1') return;
  if (el.dataset.vbSkel === '1') {
    el.textContent = '';
    delete el.dataset.vbSkel;
    el.classList.remove('is-skel-vis');
    el.removeAttribute('aria-busy');
  }
}

// Lazy skeleton visibility observer: ONLY keeps skeleton DOM & GPU sweep active
// within ~2800px of the viewport (eliminates 8,000+ offscreen skeleton nodes!).
const _skelObs = ('IntersectionObserver' in window) ? new IntersectionObserver(entries => {
  for (const ent of entries) {
    const t = ent.target;
    if (t.classList.contains('sec-skel')) {
      t.classList.toggle('is-skel-vis', ent.isIntersecting);
      continue;
    }
    if (t.dataset.vbMounted === '1') {
      _skelObs.unobserve(t);
      continue;
    }
    if (ent.isIntersecting) {
      _populateVBlockSkeleton(t);
      t.classList.add('is-skel-vis');
    } else {
      t.classList.remove('is-skel-vis');
      _clearVBlockSkeleton(t);
    }
  }
}, { rootMargin: '2800px 0px' }) : null;

function _prefetchVBlockPack(el) {
  if (!el || el.dataset.vbMounted === '1') return;
  const secId = el.dataset.vbSec;
  const idx = Number(el.dataset.vb);
  const list = _sectionBlocks[secId];
  if (list && list[idx]) {
    _prefetchAdjacentPacks(secId, idx);
    return;
  }
  const { pack } = _findPackForIndex(secId, idx);
  if (pack) prefetchBlockPack(pack.url);
}

function _scheduleMountDrain() {
  if (_mountDrainRaf) return;
  _mountDrainRaf = requestAnimationFrame(_drainMountQueue);
}

function _enqueueVBlockMount(el) {
  if (!el || el.dataset.vbMounted === '1') return;
  _vbMountQueue.add(el);
  _scheduleMountDrain();
}

function _enqueueSectionHydrate(sec) {
  if (!sec || !sec.classList || !sec.classList.contains('lazy-sec')) return;
  _secHydQueue.add(sec);
  _scheduleMountDrain();
}

function _scheduleFlushVisibleLazy() {
  if (_flushLazyRaf) return;
  _flushLazyRaf = requestAnimationFrame(() => {
    _flushLazyRaf = 0;
    _flushVisibleLazy();
  });
}

const _vbRetryTimers = new WeakMap();
const _secRetryTimers = new WeakMap();
let _staleReloadPending = false;

function _clearCachedIndexAndReload() {
  const doReload = () => window.location.reload();
  if (typeof caches !== 'undefined' && caches && typeof caches.keys === 'function') {
    caches.keys()
      .then(keys => Promise.all(keys.map(k => caches.open(k).then(c => Promise.all([
        c.delete('./'),
        c.delete('./index.html'),
        c.delete(location.origin + location.pathname),
      ].map(p => p.catch(() => {})))))))
      .catch(() => {})
      .finally(doReload);
    return;
  }
  doReload();
}

function _triggerStaleAssetReload() {
  if (_staleReloadPending) return true;
  if (typeof navigator !== 'undefined' && navigator.onLine === false) return false;
  let store = null;
  try { store = window.sessionStorage; } catch {}
  if (!shouldAutoReloadForStaleAsset(Date.now(), store)) return false;
  _staleReloadPending = true;
  _clearCachedIndexAndReload();
  return true;
}

function _showVBlockErrorBtn(el, isStale) {
  if (!el || el.dataset.vbMounted === '1') return;
  let btn = el.querySelector(':scope > .vb-chunk-error');
  if (!btn) {
    btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'sec-chunk-loading is-error vb-chunk-error';
    el.insertBefore(btn, el.firstChild);
  }
  if (isStale) {
    btn.textContent = 'Guide updated — tap to reload.';
    btn.onclick = () => _clearCachedIndexAndReload();
  } else {
    btn.textContent = 'Failed to load section — tap to retry.';
    btn.onclick = () => {
      btn.remove();
      delete el.dataset.vbRetry;
      _mountVBlock(el, { force: true });
    };
  }
}

function _drainMountQueue() {
  _mountDrainRaf = 0;
  if (_isBootHydrating && document.documentElement.dataset.bootHash !== '1') {
    _finishBootHashReveal();
  }
  if (_isAnchorScrolling || _isBootHydrating) return;
  const vh = window.innerHeight || 900;
  const centerY = vh * 0.5;
  const anchorCutoff = getTopbarHeight();
  const extremeFling = _isFastScrolling && _scrollVelocity > 14000;
  const t0 = performance.now();
  const BUDGET_MS = _isFastScrolling ? 4.5 : 7.5;

  // 1. Hydrate at most 1 queued lazy section per frame (closest to viewport first)
  if (_secHydQueue.size > 0 && !extremeFling) {
    const secCands = [];
    _secHydQueue.forEach(sec => {
      if (!sec.isConnected || !sec.classList.contains('lazy-sec')) {
        _secHydQueue.delete(sec);
        return;
      }
      const r = sec.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) {
        _secHydQueue.delete(sec);
        if (_secObs) _secObs.observe(sec);
        return;
      }
      if (r.bottom < -1400 || r.top > vh + 3200) {
        _secHydQueue.delete(sec);
        if (_secObs) _secObs.observe(sec);
        return;
      }
      // Defer strictly-above sections unless actively scrolling upward slowly (avoids scrollBy tile blackouts)
      if (_shouldDeferAbove(r.bottom, anchorCutoff)) {
        if (sec.dataset && sec.dataset.chunk) prefetchSectionChunk(sec.dataset.chunk);
        _secHydQueue.delete(sec);
        if (_secObs) _secObs.observe(sec);
        return;
      }
      const dist = r.top <= vh && r.bottom >= 0 ? 0 : Math.min(Math.abs(r.top - centerY), Math.abs(r.bottom - centerY));
      secCands.push({ sec, dist });
    });
    if (secCands.length > 0) {
      secCands.sort((a, b) => a.dist - b.dist);
      const picked = secCands[0].sec;
      _secHydQueue.delete(picked);
      hydrateSection(picked).catch(() => {});
      if (performance.now() - t0 >= BUDGET_MS) {
        if (_secHydQueue.size > 0 || _vbMountQueue.size > 0) _scheduleMountDrain();
        return;
      }
    }
  }

  // 2. Mount queued .vblock slots incrementally within per-frame time budget (on-screen first!)
  if (_vbMountQueue.size > 0) {
    const vbCands = [];
    _vbMountQueue.forEach(vb => {
      if (!vb.isConnected || vb.dataset.vbMounted === '1') {
        _vbMountQueue.delete(vb);
        return;
      }
      const r = vb.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) {
        _vbMountQueue.delete(vb);
        if (_vbObs) _vbObs.observe(vb);
        return;
      }
      if (r.bottom < -1400 || r.top > vh + 2600) {
        _vbMountQueue.delete(vb);
        if (_vbObs) _vbObs.observe(vb);
        return;
      }
      if (extremeFling) {
        _prefetchVBlockPack(vb);
        return;
      }
      const secId = vb.dataset.vbSec;
      const idx = Number(vb.dataset.vb);
      const { pack } = _findPackForIndex(secId, idx);
      const isCached = !!(_sectionBlocks[secId] && _sectionBlocks[secId][idx]) || !!(pack && getCachedBlockPackSync(pack.url));
      // Defer strictly-above vblocks unless actively scrolling upward slowly (avoids scrollBy tile blackouts)
      if (_shouldDeferAbove(r.bottom, anchorCutoff)) {
        _prefetchVBlockPack(vb);
        _vbMountQueue.delete(vb);
        if (_vbObs) _vbObs.observe(vb);
        return;
      }
      // During fast scrolling, only stream cached non-above blocks so scroll never jumps
      if (_isFastScrolling && !isCached) {
        _prefetchVBlockPack(vb);
        return;
      }
      const inView = r.top < vh && r.bottom > 0;
      const dist = inView ? 0 : Math.min(Math.abs(r.top - centerY), Math.abs(r.bottom - centerY));
      vbCands.push({ vb, inView, dist, isCached });
    });

    vbCands.sort((a, b) => (a.inView === b.inView ? a.dist - b.dist : (a.inView ? -1 : 1)));
    const maxPerFrame = _isFastScrolling ? 1 : 2;
    let mountedCount = 0;
    for (let i = 0; i < vbCands.length; i++) {
      const { vb, isCached } = vbCands[i];
      _vbMountQueue.delete(vb);
      if (!isCached) {
        // Kick off async pack fetch (cheap, non-blocking); arrival will re-enqueue
        _mountVBlock(vb);
        continue;
      }
      _mountVBlock(vb);
      mountedCount++;
      if (mountedCount >= maxPerFrame || performance.now() - t0 >= (_isFastScrolling ? 3.5 : 4.0)) {
        break;
      }
    }
  }

  if ((_vbMountQueue.size > 0 || _secHydQueue.size > 0) && !extremeFling) {
    _scheduleMountDrain();
  }
}

// When a pack ages out of the bounded LRU RAM cache, release its strings from _sectionBlocks
// so JS heap stays strictly capped on mobile (re-reads from Service Worker Cache Storage in ~2ms).
setPackEvictHandler(url => {
  const info = _packUrlToMeta[url];
  if (!info) return;
  const list = _sectionBlocks[info.secId];
  if (!list) return;
  for (let k = 0; k < info.count; k++) {
    list[info.start + k] = undefined;
  }
});

function _findPackForIndex(secId, idx) {
  const packs = _sectionPacks[secId];
  if (!packs || !packs.length) return { pack: null, packIdx: -1 };
  for (let i = 0; i < packs.length; i++) {
    const p = packs[i];
    if (idx >= p.start && idx < p.start + p.count) return { pack: p, packIdx: i };
  }
  return { pack: null, packIdx: -1 };
}

function _prefetchAdjacentPacks(secId, idx) {
  const packs = _sectionPacks[secId];
  if (!packs || !packs.length) return;
  const { packIdx } = _findPackForIndex(secId, idx);
  if (packIdx < 0) {
    // Head blocks mounted -> prefetch pack 0 immediately so scrolling down is 0ms!
    if (packs[0]) prefetchBlockPack(packs[0].url);
    return;
  }
  if (packs[packIdx + 1]) prefetchBlockPack(packs[packIdx + 1].url);
  if (packIdx > 0 && packs[packIdx - 1]) prefetchBlockPack(packs[packIdx - 1].url);
}

function _evictVBlock(el, measuredH, capturedSpec) {
  if (!el || el.dataset.vbMounted !== '1') return;
  if (el.contains(document.activeElement)) return;
  if (el.querySelector('details[open]')) return;
  const h = measuredH > 0 ? measuredH : el.getBoundingClientRect().height;
  if (capturedSpec && capturedSpec.length) _vbCapturedSpecs.set(el, capturedSpec);
  if (h > 0) el.style.minHeight = h.toFixed(2) + 'px';
  el.textContent = '';
  delete el.dataset.vbMounted;
  delete el.dataset.vbSkel;
  el.classList.remove('is-skel-vis');
  el.removeAttribute('aria-busy');
  el.dataset.vbEvicted = '1';
  _mountedVBlocks.delete(el);
  const hostSec = el.closest('section.chapter, section.appendix');
  if (hostSec) _invalidateStkCache(hostSec);
  if (_vbObs) _vbObs.observe(el);
  if (_skelObs) _skelObs.observe(el);
}

function _evictFarVBlocks() {
  if (_mountedVBlocks.size <= 3) return;
  const now = performance.now();
  if (_isFastScrolling || _isAnchorScrolling || (_activeAnchor && now < _activeAnchor.until) || (now - _lastScrollTs < 260)) {
    _schedEvictVBlocks();
    return;
  }
  const vh = window.innerHeight || 900;
  const isNarrow = window.innerWidth <= 768;
  const evictMargin = isNarrow ? 3800 : 5600;
  // Phase 1: Pure layout reads (zero writes — avoids N forced reflows!)
  const toEvict = [];
  let hasAbove = false;
  _mountedVBlocks.forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) return;
    if (r.bottom < -evictMargin) {
      toEvict.push([el, r.height, captureVBlockSpec(el)]);
      hasAbove = true;
    } else if (r.top > vh + evictMargin) {
      toEvict.push([el, r.height, captureVBlockSpec(el)]);
    }
  });
  if (!toEvict.length) return;
  // Capture visual anchor BEFORE evicting blocks above the viewport so Safari never bounces
  let anchorEl = null;
  let prevAnchorTop = null;
  if (hasAbove) {
    if (_activeAnchor && _activeAnchor.el && document.body.contains(_activeAnchor.el)) {
      anchorEl = _activeAnchor.el;
    } else {
      const probeY = Math.min(vh - 20, getStickyHeaderOffset() + 24);
      const hit = document.elementFromPoint(Math.round((window.innerWidth || 1200) / 2), probeY);
      anchorEl = (hit && hit.closest && hit.closest('section.chapter, section.appendix, .route-spread, .boss-spread, .area-card, .ch-banner')) || hit;
    }
    if (anchorEl && anchorEl.getBoundingClientRect) {
      prevAnchorTop = anchorEl.getBoundingClientRect().top;
    }
  }
  // Phase 2: Pure DOM writes
  for (let i = 0; i < toEvict.length; i++) _evictVBlock(toEvict[i][0], toEvict[i][1], toEvict[i][2]);
  // Compensate synchronously before paint so eviction above the viewport causes 0.0px jump
  if (hasAbove && !_pinActiveAnchor() && anchorEl && prevAnchorTop !== null && anchorEl.isConnected) {
    const residual = Math.round(anchorEl.getBoundingClientRect().top - prevAnchorTop);
    if (Math.abs(residual) >= 2) {
      window.scrollBy({ top: residual, left: 0, behavior: 'instant' });
      _lastScrollY = window.scrollY || window.pageYOffset || 0;
      _lastScrollTs = performance.now();
    }
  }
}

function _schedEvictVBlocks() {
  if (_evictTimer) return;
  _evictTimer = setTimeout(() => {
    _evictTimer = 0;
    if (!_isFastScrolling && !_isAnchorScrolling) _evictFarVBlocks();
  }, 360);
}

function _injectVBlockHtml(el, htmlStr, opts) {
  if (!el || el.dataset.vbMounted === '1' || !htmlStr) return false;
  const skipAnchor = _suppressAboveAnchor || (opts && opts.skipAnchor);
  const rectBefore = skipAnchor ? null : el.getBoundingClientRect();
  const anchorCutoff = getTopbarHeight();
  const strictlyAbove = !skipAnchor && rectBefore && rectBefore.bottom <= anchorCutoff;
  let anchorEl = null;
  let prevAnchorTop = null;
  if (strictlyAbove) {
    const cand = _findFollowingAnchor(el);
    if (cand) {
      anchorEl = cand;
      prevAnchorTop = cand.getBoundingClientRect().top;
    }
  }
  const tmp = document.createElement('template');
  tmp.innerHTML = replaceUiEmojis(htmlStr);
  _prehydrateFragment(tmp.content);
  el.replaceChildren(tmp.content);
  el.style.minHeight = '';
  el.dataset.vbMounted = '1';
  delete el.dataset.vbEvicted;
  delete el.dataset.vbLoading;
  delete el.dataset.vbRetry;
  delete el.dataset.vbSkel;
  const prevTimer = _vbRetryTimers.get(el);
  if (prevTimer) {
    clearTimeout(prevTimer);
    _vbRetryTimers.delete(el);
  }
  el.classList.remove('is-skel-vis');
  el.removeAttribute('aria-busy');
  _mountedVBlocks.add(el);
  _vbMountQueue.delete(el);
  if (_vbObs) _vbObs.unobserve(el);
  if (_skelObs) _skelObs.unobserve(el);
  // Preload & pre-decode upcoming 3D maps in adjacent blocks so scrolling into them has 0 pop-in!
  _preloadUpcomingMaps(el.dataset.vbSec, Number(el.dataset.vb));
  // Ensure any atlas viewport inside newly appended block lays out pins once map loads
  el.querySelectorAll('.atlas-viewport img[data-map]').forEach(img => {
    const vp = img.closest('.atlas-viewport');
    if (!vp) return;
    const runLay = () => requestAnimationFrame(() => layoutAtlasViewport(vp));
    if (img.complete && img.naturalWidth > 0) runLay();
    else img.addEventListener('load', runLay, { once: true });
  });
  const hostSec = el.closest('section.chapter, section.appendix');
  if (hostSec) _invalidateStkCache(hostSec);
  if (!_pinActiveAnchor() && anchorEl && prevAnchorTop !== null) {
    const residual = Math.round(anchorEl.getBoundingClientRect().top - prevAnchorTop);
    if (Math.abs(residual) > 1) {
      window.scrollBy({ top: residual, left: 0, behavior: 'instant' });
      _lastScrollY = window.scrollY || window.pageYOffset || 0;
      _lastScrollTs = performance.now();
    }
  }
  observeLazyImgs(el);
  if (typeof applyDiffScaling === 'function' && (getDiffMult() !== 0 || trainerProgress.size)) {
    if (!trMonsReady) ensureTrMonsLoaded().then(() => applyDiffScaling(el)).catch(() => {});
    else applyDiffScaling(el);
  }
  if (typeof applyGuideSeason === 'function' && _guideSeason !== 0) applyGuideSeason(el);
  requestAnimationFrame(() => {
    _syncTrkRoot(el);
    if (typeof hydrateGiftChoices === 'function' && el.querySelector('.gift-choice-card')) hydrateGiftChoices();
    if (typeof syncScrollEdgeFades === 'function') syncScrollEdgeFades(el);
    if (window._refreshJourneyBar) window._refreshJourneyBar();
    _schedEvictVBlocks();
  });
  return true;
}

function _mountVBlock(el, opts) {
  if (!el || el.dataset.vbMounted === '1') return false;
  const secId = el.dataset.vbSec;
  const idx = Number(el.dataset.vb);
  let list = _sectionBlocks[secId];
  const htmlStr = list && list[idx];
  if (htmlStr) {
    _prefetchAdjacentPacks(secId, idx);
    return _injectVBlockHtml(el, htmlStr, opts);
  }
  const { pack } = _findPackForIndex(secId, idx);
  if (!pack) return false;
  const cachedPack = getCachedBlockPackSync(pack.url);
  if (cachedPack) {
    if (!_sectionBlocks[secId]) _sectionBlocks[secId] = [];
    for (let k = 0; k < cachedPack.length; k++) {
      _sectionBlocks[secId][pack.start + k] = cachedPack[k];
    }
    _prefetchAdjacentPacks(secId, idx);
    if (_sectionBlocks[secId][idx]) {
      return _injectVBlockHtml(el, _sectionBlocks[secId][idx], opts);
    }
  }
  if (el.dataset.vbLoading === '1' && !(opts && opts.force)) return false;
  el.dataset.vbLoading = '1';
  const prevErr = el.querySelector(':scope > .vb-chunk-error');
  if (prevErr) prevErr.remove();
  _populateVBlockSkeleton(el);
  const force = !!(opts && (opts.skipAnchor || opts.force));
  return fetchBlockPack(pack.url).then(packBlocks => {
    delete el.dataset.vbLoading;
    if (!_sectionBlocks[secId]) _sectionBlocks[secId] = [];
    for (let k = 0; k < packBlocks.length; k++) {
      _sectionBlocks[secId][pack.start + k] = packBlocks[k];
    }
    _prefetchAdjacentPacks(secId, idx);
    if (el.dataset.vbMounted === '1') return true;
    if (!force) {
      const r = el.getBoundingClientRect();
      const vh = window.innerHeight || 900;
      const anchorCutoff = getTopbarHeight();
      if ((r.width === 0 && r.height === 0) || r.bottom < -1600 || r.top > vh + 2400 || _shouldDeferAbove(r.bottom, anchorCutoff)) {
        if (_vbObs) _vbObs.observe(el);
        return false;
      }
      // Queue through the frame-budgeted drainer so 4 blocks from one pack never freeze a frame
      _enqueueVBlockMount(el);
      return true;
    }
    // Forced anchor jump mounts immediately so scrollToAnchor resolves synchronously
    return _injectVBlockHtml(el, _sectionBlocks[secId][idx], { skipAnchor: !!(opts && opts.skipAnchor) });
  }).catch((err) => {
    delete el.dataset.vbLoading;
    if (!el.isConnected || el.dataset.vbMounted === '1') return false;
    if (_vbObs) _vbObs.observe(el);
    if (_skelObs) _skelObs.observe(el);
    if (err && err.isStaleAsset) {
      if (_triggerStaleAssetReload()) return false;
      _showVBlockErrorBtn(el, true);
      return false;
    }
    const attempt = Number(el.dataset.vbRetry || '0');
    const delay = (typeof navigator === 'undefined' || navigator.onLine !== false) ? computeRetryDelayMs(attempt) : null;
    if (delay !== null) {
      el.dataset.vbRetry = String(attempt + 1);
      const prevTimer = _vbRetryTimers.get(el);
      if (prevTimer) clearTimeout(prevTimer);
      const tid = setTimeout(() => {
        _vbRetryTimers.delete(el);
        if (!el.isConnected || el.dataset.vbMounted === '1' || el.dataset.vbLoading === '1') return;
        const r = el.getBoundingClientRect();
        const vh = window.innerHeight || 900;
        if ((r.width > 0 || r.height > 0) && r.top < vh + 2400 && r.bottom > -1200) {
          _mountVBlock(el);
        }
      }, delay);
      _vbRetryTimers.set(el, tid);
    } else {
      _showVBlockErrorBtn(el, false);
    }
    return false;
  });
}

const _vbObs = ('IntersectionObserver' in window) ? new IntersectionObserver(entries => {
  if (_isAnchorScrolling || _isBootHydrating) return;
  const anchorCutoff = getTopbarHeight();
  for (const ent of entries) {
    if (!ent.isIntersecting) continue;
    const vb = ent.target;
    if (vb.dataset.vbMounted === '1') {
      _vbObs.unobserve(vb);
      continue;
    }
    // Always warm pack into RAM even when deferred; drain queue handles frame budgeting
    _prefetchVBlockPack(vb);
    if (_shouldDeferAbove(ent.boundingClientRect.bottom, anchorCutoff)) continue;
    _enqueueVBlockMount(vb);
  }
}, { rootMargin: '2200px 0px' }) : null;

function _flushVisibleLazy() {
  if (_isBootHydrating && document.documentElement.dataset.bootHash !== '1') {
    _finishBootHashReveal();
  }
  if (_isBootHydrating) return;
  _lastFlushScrollY = window.scrollY || window.pageYOffset || 0;
  const vh = window.innerHeight || 900;
  const anchorCutoff = getTopbarHeight();
  // Phase 1: Pure layout reads (zero writes — eliminates interleaved forced reflows!)
  const secsToHyd = [];
  document.querySelectorAll('section.lazy-sec').forEach(sec => {
    const r = sec.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) return;
    if (r.top < vh + 2600 && r.bottom > -1400) {
      if (_shouldDeferAbove(r.bottom, anchorCutoff)) {
        if (sec.dataset && sec.dataset.chunk) prefetchSectionChunk(sec.dataset.chunk);
      } else {
        secsToHyd.push(sec);
      }
    }
  });
  const vbsToMount = [];
  document.querySelectorAll('.vblock:not([data-vb-mounted])').forEach(vb => {
    const r = vb.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) return;
    if (r.top < vh + 2200 && r.bottom > -1200) {
      if (_shouldDeferAbove(r.bottom, anchorCutoff)) {
        _prefetchVBlockPack(vb);
      } else {
        vbsToMount.push(vb);
      }
    }
  });
  const imgsToHyd = [];
  document.querySelectorAll('img[data-mon]:not([data-hyd]),img[data-map]:not([data-hyd]),img[data-trspr]:not([data-hyd]),img[data-item]:not([data-hyd])').forEach(img => {
    const r = img.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) return;
    if (r.top < vh + 900 && r.bottom > -600) imgsToHyd.push(img);
  });
  // Phase 2: Enqueue sections & vblocks into the frame-budgeted drainer instead of dumping all in 1 frame
  for (let i = 0; i < secsToHyd.length; i++) _enqueueSectionHydrate(secsToHyd[i]);
  for (let i = 0; i < vbsToMount.length; i++) {
    _prefetchVBlockPack(vbsToMount[i]);
    _enqueueVBlockMount(vbsToMount[i]);
  }
  for (let i = 0; i < imgsToHyd.length; i++) _hydrateImgEl(imgsToHyd[i]);
  _schedEvictVBlocks();
}
function _cancelAnchorAdjust() {
  _anchorJumpToken++;
  _activeAnchor = null;
  if (_isAnchorScrolling) {
    _isAnchorScrolling = false;
    requestAnimationFrame(_flushVisibleLazy);
  }
}
['wheel', 'touchstart', 'touchmove', 'pointerdown', 'mousedown'].forEach(ev => window.addEventListener(ev, _cancelAnchorAdjust, { passive: true }));
window.addEventListener('keydown', e => {
  if (['ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Home', 'End', ' '].includes(e.key)) _cancelAnchorAdjust();
}, { passive: true });

// End / Cmd+↓: the page bottom is a moving target while the last lazy sections, virtual blocks & images
// stream in, so the native jump lands mid-page on first load. Hydrate the tail and keep re-pinning to the
// real bottom until the height settles (or the user scrolls away).
let _endPinToken = 0;
function _isEditableTarget(t) {
  return !!(t && t.closest && t.closest('input, textarea, select, [contenteditable=""], [contenteditable="true"]'));
}
function _anyOverlayOpen() {
  return !!document.querySelector('.is-open[class*="modal"], dialog[open], [aria-modal="true"]:not([hidden])');
}
function _pageMaxScrollY() {
  const se = document.scrollingElement || document.documentElement;
  return Math.max(0, se.scrollHeight - window.innerHeight);
}
function jumpToPageEnd() {
  const token = ++_endPinToken;
  _cancelAnchorAdjust();
  const view = document.documentElement.dataset.view || 'guide';
  const root = document.getElementById(view === 'ref' ? 'view-ref' : 'view-guide') || document;
  const secs = Array.from(root.querySelectorAll('section.lazy-sec')).filter(s => {
    const r = s.getBoundingClientRect();
    return r.width > 0 || r.height > 0;
  });
  const tail = secs.slice(-2);
  tail.forEach(s => { hydrateSection(s, { skipAnchor: true, force: true }); });
  const pin = () => {
    if (token !== _endPinToken) return;
    const y = _pageMaxScrollY();
    if (Math.abs((window.scrollY || 0) - y) >= 1) window.scrollTo({ top: y, behavior: 'instant' });
    _lastScrollY = window.scrollY || y;
    _lastScrollTs = performance.now();
  };
  pin();
  // Mount the last virtual blocks of the tail section so their real heights replace the skeleton estimates
  const last = tail[tail.length - 1];
  if (last) {
    const vbs = last.querySelectorAll('.vblock[data-vb]');
    for (let i = Math.max(0, vbs.length - 2); i < vbs.length; i++) _mountVBlock(vbs[i], { skipAnchor: true, force: true });
  }
  let lastH = -1;
  let stableSince = performance.now();
  const deadline = performance.now() + 6000;
  const stop = () => {
    if (token === _endPinToken) _endPinToken++;
    ['wheel', 'touchstart', 'pointerdown'].forEach(ev => window.removeEventListener(ev, stop, { passive: true }));
    window.removeEventListener('keydown', onKey, true);
  };
  const onKey = (ev) => { if (ev.key !== 'End') stop(); };
  ['wheel', 'touchstart', 'pointerdown'].forEach(ev => window.addEventListener(ev, stop, { passive: true }));
  window.addEventListener('keydown', onKey, true);
  const tick = () => {
    if (token !== _endPinToken) return;
    const now = performance.now();
    const h = (document.scrollingElement || document.documentElement).scrollHeight;
    if (h !== lastH) { lastH = h; stableSince = now; }
    pin();
    if (now > deadline || now - stableSince > 900) { stop(); return; }
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}
window.addEventListener('keydown', e => {
  if (e.defaultPrevented || e.altKey || e.shiftKey) return;
  const isEnd = e.key === 'End' && !e.metaKey && !e.ctrlKey;
  const isCmdDown = e.key === 'ArrowDown' && (e.metaKey || e.ctrlKey);
  if (!isEnd && !isCmdDown) return;
  const v = document.documentElement.dataset.view || 'guide';
  if (v !== 'guide' && v !== 'ref') return;
  if (_isEditableTarget(e.target) || _anyOverlayOpen()) return;
  e.preventDefault();
  jumpToPageEnd();
});

// Lazy Section, Details & Season <template> Hydration Engine (95% smaller live DOM on boot!)
function _syncTrkRoot(root) {
  if (!root || typeof applyTrkToEl !== 'function' || typeof isTrk !== 'function') return;
  root.querySelectorAll('.trk-cb[data-trk]').forEach(cb => applyTrkToEl(cb, isTrk(cb.dataset.trk)));
  if (typeof syncTrkGroups === 'function') syncTrkGroups(root);
}
function _finishHydrateSection(sec, frag, blocks, packs, opts) {
  const skipAnchor = _suppressAboveAnchor || (opts && opts.skipAnchor);
  const rectBefore = sec.getBoundingClientRect();
  const anchorCutoff = getTopbarHeight();
  const strictlyAbove = !skipAnchor && rectBefore.bottom <= anchorCutoff;
  let anchorEl = null;
  let prevAnchorTop = null;
  if (strictlyAbove) {
    let cand = sec.nextElementSibling;
    while (cand && cand.getBoundingClientRect().height === 0) cand = cand.nextElementSibling;
    if (cand) {
      anchorEl = cand;
      prevAnchorTop = cand.getBoundingClientRect().top;
    }
  }
  const skel = sec.querySelector(':scope > .sec-skel');
  if (skel) {
    if (_skelObs) _skelObs.unobserve(skel);
    skel.remove();
  }
  const loader = sec.querySelector(':scope > .sec-chunk-loading');
  if (loader) loader.remove();
  sec.removeAttribute('aria-busy');
  if (sec.id) {
    if (Array.isArray(blocks) && blocks.length) {
      _sectionBlocks[sec.id] = blocks.slice();
      if (blocks[0]) _preloadMapsInHtml(blocks[0]);
      if (blocks[1]) _preloadMapsInHtml(blocks[1]);
    }
    if (Array.isArray(packs) && packs.length) {
      _sectionPacks[sec.id] = packs;
      for (let pi = 0; pi < packs.length; pi++) {
        _packUrlToMeta[packs[pi].url] = { secId: sec.id, start: packs[pi].start, count: packs[pi].count };
      }
    }
  }
  replaceUiEmojisInNode(frag);
  _prehydrateFragment(frag);
  sec.appendChild(frag);
  sec.classList.remove('lazy-sec');
  if (_secObs) _secObs.unobserve(sec);
  delete sec.dataset.chunk;
  delete sec.dataset.chunkLoading;
  delete sec.dataset.chunkRetry;
  const prevSecTimer = _secRetryTimers.get(sec);
  if (prevSecTimer) {
    clearTimeout(prevSecTimer);
    _secRetryTimers.delete(sec);
  }
  _invalidateStkCache(sec);
  if (sec.id === 'type-chart-sec') initTypeChart();
  if (sec.id === 'app-tms') {
    sec.querySelectorAll('#tm-tbl tbody tr').forEach(tr => {
      if (tr.id) return;
      const tmCell = tr.querySelector('[data-item-link]');
      const anc = resolveTmAnchor((tmCell && tmCell.dataset.itemLink) || tr.dataset.q || tr.textContent || '');
      if (anc) tr.id = anc;
    });
  } else if (sec.id === 'app-moves') {
    sec.querySelectorAll('#mv-tbl tbody tr').forEach(tr => {
      if (tr.id) return;
      const mvEl = tr.querySelector('[data-move-link]');
      if (mvEl && mvEl.dataset.moveLink) tr.id = 'mv-' + mvEl.dataset.moveLink;
    });
  } else if (sec.id === 'app-parity-ref') {
    sec.querySelectorAll('#wh-tbody tr').forEach(tr => {
      if (tr.id) return;
      const itEl = tr.querySelector('[data-item-link]');
      if (itEl && itEl.dataset.itemLink) tr.id = 'wh-' + itEl.dataset.itemLink;
    });
  } else if (sec.id === 'ch-3') {
    const p1 = sec.querySelector('[data-cid="P1"][onclick*="app-legends"]');
    if (p1) p1.setAttribute('onclick', "scrollToMapTarget('leg-494-0')");
  }
  // Phase 1: Pure layout reads — find which .vblock slots are near viewport right now
  const vh = window.innerHeight || 900;
  const allVbs = Array.from(sec.querySelectorAll('.vblock'));
  const vbToMount = [];
  const vbNearSkel = [];
  allVbs.forEach(vb => {
    const vr = vb.getBoundingClientRect();
    if ((vr.width > 0 || vr.height > 0) && vr.top < vh + 1800 && vr.bottom > -800) {
      vbToMount.push(vb);
    } else if ((vr.width > 0 || vr.height > 0) && vr.top < vh + 2800 && vr.bottom > -2800) {
      vbNearSkel.push(vb);
    }
  });
  // Phase 2: Pure DOM writes — mount on-screen head immediately on forced jumps, otherwise stream via budget queue!
  const isImmediate = !!(opts && (opts.force || opts.skipAnchor));
  for (let i = 0; i < vbToMount.length; i++) {
    if (isImmediate || i === 0) _mountVBlock(vbToMount[i], { skipAnchor: isImmediate });
    else {
      _populateVBlockSkeleton(vbToMount[i]);
      _prefetchVBlockPack(vbToMount[i]);
      _enqueueVBlockMount(vbToMount[i]);
    }
  }
  for (let i = 0; i < vbNearSkel.length; i++) _populateVBlockSkeleton(vbNearSkel[i]);
  // Observe EVERY unmounted .vblock (including async/queued vbToMount) so none can ever be orphaned
  for (let i = 0; i < allVbs.length; i++) {
    const vb = allVbs[i];
    if (vb.dataset.vbMounted === '1') continue;
    if (_vbObs) _vbObs.observe(vb);
    if (_skelObs) _skelObs.observe(vb);
  }
  if (!_pinActiveAnchor() && anchorEl && prevAnchorTop !== null) {
    const residual = Math.round(anchorEl.getBoundingClientRect().top - prevAnchorTop);
    if (Math.abs(residual) > 1) {
      window.scrollBy({ top: residual, left: 0, behavior: 'instant' });
      _lastScrollY = window.scrollY || window.pageYOffset || 0;
      _lastScrollTs = performance.now();
    }
  }
  observeLazyImgs(sec);
  if (typeof applyDiffScaling === 'function') {
    if (getDiffMult() !== 0 && !trMonsReady) {
      ensureTrMonsLoaded().then(() => applyDiffScaling(sec)).catch(() => {});
    } else {
      applyDiffScaling(sec);
    }
  }
  if (typeof applyGuideSeason === 'function' && _guideSeason !== 0) applyGuideSeason(sec);
  if (isImmediate) {
    _syncTrkRoot(sec);
    if (typeof syncBadgeBars === 'function') syncBadgeBars();
    if (typeof syncScrollEdgeFades === 'function') syncScrollEdgeFades(sec);
    if (!_isBootHydrating && window._refreshJourneyBar) window._refreshJourneyBar();
    _schedEvictVBlocks();
  } else {
    // Defer non-critical tracker/fade layout reads to next frame
    requestAnimationFrame(() => {
      _syncTrkRoot(sec);
      if (typeof syncBadgeBars === 'function') syncBadgeBars();
      if (typeof syncScrollEdgeFades === 'function') syncScrollEdgeFades(sec);
      if (!_isBootHydrating && window._refreshJourneyBar) window._refreshJourneyBar();
      _schedEvictVBlocks();
    });
  }
  return true;
}
function hydrateSection(sec, opts) {
  if (!sec) return Promise.resolve(false);
  const tpl = sec.querySelector(':scope > template.sec-tpl');
  if (tpl) {
    const frag = tpl.content.cloneNode(true);
    tpl.remove();
    return Promise.resolve(_finishHydrateSection(sec, frag, [], [], opts));
  }
  const chunkUrl = sec.dataset && sec.dataset.chunk;
  if (!chunkUrl) return Promise.resolve(false);
  // Zero-latency synchronous path when chunk is already prefetched in RAM!
  const cached = getCachedSectionChunkSync(chunkUrl);
  if (cached !== null) {
    const tmp = document.createElement('template');
    tmp.innerHTML = replaceUiEmojis(cached.shell || '');
    return Promise.resolve(_finishHydrateSection(sec, tmp.content, cached.blocks || [], cached.packs || [], opts));
  }
  if (!sec.dataset.chunkLoading) {
    sec.dataset.chunkLoading = '1';
    sec.setAttribute('aria-busy', 'true');
    const prevErr = sec.querySelector(':scope > .sec-chunk-loading');
    if (prevErr) prevErr.remove();
  }
  const force = !!(opts && (opts.skipAnchor || opts.force));
  return fetchSectionChunk(chunkUrl).then((payload) => {
    if (!sec.dataset.chunk) return true;
    // If the user already moved past or isn't scrolling up into this section while it was downloading,
    // keep the payload cached in RAM and do NOT dump DOM above them (prevents Safari tile blackouts!).
    if (!force) {
      const r = sec.getBoundingClientRect();
      const anchorCutoff = getTopbarHeight();
      if (r.height > 0 && (r.bottom < -1400 || _shouldDeferAbove(r.bottom, anchorCutoff))) {
        delete sec.dataset.chunkLoading;
        sec.removeAttribute('aria-busy');
        if (_secObs) _secObs.observe(sec);
        return false;
      }
    }
    const tmp = document.createElement('template');
    tmp.innerHTML = replaceUiEmojis(payload.shell || '');
    return _finishHydrateSection(sec, tmp.content, payload.blocks || [], payload.packs || [], opts || { skipAnchor: false });
  }).catch((err) => {
    delete sec.dataset.chunkLoading;
    sec.removeAttribute('aria-busy');
    if (err && err.isStaleAsset) {
      if (_triggerStaleAssetReload()) throw err;
    } else if (!force) {
      const attempt = Number(sec.dataset.chunkRetry || '0');
      const delay = (typeof navigator === 'undefined' || navigator.onLine !== false) ? computeRetryDelayMs(attempt) : null;
      if (delay !== null && sec.isConnected && sec.classList.contains('lazy-sec')) {
        sec.dataset.chunkRetry = String(attempt + 1);
        const prevTimer = _secRetryTimers.get(sec);
        if (prevTimer) clearTimeout(prevTimer);
        const tid = setTimeout(() => {
          _secRetryTimers.delete(sec);
          if (!sec.isConnected || !sec.classList.contains('lazy-sec') || sec.dataset.chunkLoading === '1') return;
          const r = sec.getBoundingClientRect();
          const vh = window.innerHeight || 900;
          if ((r.width > 0 || r.height > 0) && r.top < vh + 2600 && r.bottom > -1400) {
            hydrateSection(sec).catch(() => {});
          }
        }, delay);
        _secRetryTimers.set(sec, tid);
        return false;
      }
    }
    let ld = sec.querySelector(':scope > .sec-chunk-loading');
    if (!ld) {
      ld = document.createElement('button');
      ld.type = 'button';
      ld.className = 'sec-chunk-loading is-error';
      const skel = sec.querySelector(':scope > .sec-skel');
      if (skel) sec.insertBefore(ld, skel);
      else sec.appendChild(ld);
    }
    if (err && err.isStaleAsset) {
      ld.textContent = 'Guide updated — tap to reload.';
      ld.onclick = () => _clearCachedIndexAndReload();
    } else {
      ld.textContent = 'Failed to load section — tap to retry.';
      ld.onclick = () => {
        ld.remove();
        delete sec.dataset.chunkRetry;
        hydrateSection(sec, { force: true }).catch(() => {});
      };
    }
    throw err;
  });
}
async function ensureTargetHydratedAsync(id) {
  if (!id) return null;
  let el = document.getElementById(id);
  if (el) {
    if (el.classList && el.classList.contains('lazy-sec')) {
      await hydrateSection(el, { skipAnchor: true, force: true });
    }
    const det = el.closest && el.closest('details.rt-details');
    if (det) hydrateDetails(det);
    return el;
  }
  el = ensureTargetHydrated(id);
  if (el) return el;
  const map = await ensureIdMapLoaded();
  const loc = map && map[id];
  if (loc) {
    const parts = String(loc).split(':');
    const secId = parts[0];
    const vbStr = parts.length > 1 ? parts[1] : null;
    const sec = document.getElementById(secId);
    if (sec && sec.classList.contains('lazy-sec')) {
      await hydrateSection(sec, { skipAnchor: true, force: true });
    }
    if (sec && vbStr !== null) {
      const vb = sec.querySelector(`.vblock[data-vb="${vbStr}"]`);
      if (vb) await _mountVBlock(vb, { skipAnchor: true, force: true });
    }
    el = ensureTargetHydrated(id);
    if (el) return el;
  }
  return null;
}
function hydrateDetails(det) {
  if (!det) return false;
  const tpl = det.querySelector(':scope > template.rt-tpl');
  if (!tpl) return false;
  const frag = tpl.content.cloneNode(true);
  replaceUiEmojisInNode(frag);
  det.appendChild(frag);
  tpl.remove();
  _upgradeAtlasChrome(det);
  observeLazyImgs(det);
  _syncTrkRoot(det);
  if (typeof applyDiffScaling === 'function') applyDiffScaling(det);
  if (typeof applyGuideSeason === 'function') applyGuideSeason(det);
  if (typeof syncScrollEdgeFades === 'function') syncScrollEdgeFades(det);
  return true;
}
function ensureTargetHydrated(id) {
  if (!id) return null;
  let el = document.getElementById(id);
  if (el) {
    if (el.classList && el.classList.contains('lazy-sec')) hydrateSection(el);
    const det = el.closest('details.rt-details');
    if (det) hydrateDetails(det);
    return el;
  }
  // Check deferred section templates first
  const secTpls = document.querySelectorAll('section.lazy-sec > template.sec-tpl');
  for (const tpl of secTpls) {
    if (tpl.content.getElementById && tpl.content.getElementById(id)) {
      hydrateSection(tpl.parentElement);
      el = document.getElementById(id);
      if (el) return el;
    }
    // Also check nested route-trainer templates inside deferred chapters
    const subTpls = tpl.content.querySelectorAll('details.rt-details > template.rt-tpl');
    for (const st of subTpls) {
      if (st.content.getElementById && st.content.getElementById(id)) {
        hydrateSection(tpl.parentElement);
        const det = document.getElementById(st.parentElement.id);
        if (det) { hydrateDetails(det); det.open = true; }
        return document.getElementById(id);
      }
    }
  }
  // Check route-trainer templates inside already-hydrated chapters
  const rtTpls = document.querySelectorAll('details.rt-details > template.rt-tpl');
  for (const st of rtTpls) {
    if (st.content.getElementById && st.content.getElementById(id)) {
      const det = st.parentElement;
      hydrateDetails(det);
      det.open = true;
      return document.getElementById(id);
    }
  }
  return null;
}

function _computeAnchorY(el, opts) {
  const hdr = getStickyHeaderOffset(el);
  const botPad = getScrollBottomPad();
  const vh = window.innerHeight || 900;
  const r = el.getBoundingClientRect();
  const docTop = r.top + (window.scrollY || window.pageYOffset || 0);
  const visH = Math.max(160, vh - hdr - botPad);
  let y = docTop - hdr;
  if (opts && opts.centerIfSmall && r.height > 0 && r.height < visH * 0.65) {
    const extra = Math.min(Math.round((visH - r.height) * 0.35), 160);
    y = docTop - (hdr + extra);
  }
  if (r.height > 0 && r.height <= visH) {
    const minYForBottom = (docTop + r.height) - (vh - botPad);
    if (y < minYForBottom) y = minYForBottom;
  }
  const maxYForHeader = docTop - hdr;
  if (y > maxYForHeader) y = maxYForHeader;
  const maxY = Math.max(0, (document.documentElement.scrollHeight || 0) - vh);
  return Math.max(0, Math.min(maxY, Math.round(y)));
}

function scrollToAnchor(targetOrId, opts) {
  const o = opts || {};
  const id = typeof targetOrId === 'string' ? targetOrId.replace(/^#/, '') : (targetOrId && targetOrId.id ? targetOrId.id : '');
  const curView = document.documentElement.dataset.view || 'guide';
  const targetView = typeof viewForAnchor === 'function' ? viewForAnchor(id) : (id === 'vol2-dex' ? 'dex' : 'guide');
  if (targetView === 'dex') { setGuideView('dex'); return true; }
  if (targetView === 'ref') {
    const targetRefPage = resolveRefPageId(id, getIdMapSync());
    const needsRefSwitch = curView !== 'ref' || appState.activeRefPage !== targetRefPage || id === 'vol-ref' || id === 'view-ref';
    if (needsRefSwitch) {
      setGuideView('ref', (id === 'vol-ref' || id === 'view-ref') ? '' : id);
      return true;
    }
    if (id === targetRefPage) {
      window.scrollTo({ top: 0, behavior: o.behavior === 'instant' ? 'instant' : 'smooth' });
      return true;
    }
    _ensureTargetVisibleInRef(id);
    if (id.startsWith('tutor-') || id.startsWith('fac-')) {
      window.dispatchEvent(new CustomEvent('bb2:ref-subtarget', { detail: { id } }));
      if (o.updateHash) {
        try {
          writeRoute(
            { view: 'ref', page: resolveRefPageId(id, getIdMapSync()) || appState.activeRefPage, anchor: id },
            { replace: false },
          );
        } catch(e) {}
      }
      return true;
    }
  }
  if (targetView === 'profile') {
    const targetTool = resolveToolPageId(id);
    if (curView !== 'profile' || appState.activeToolPage !== targetTool) {
      setGuideView('profile', targetTool);
      return true;
    }
    window.scrollTo({ top: 0, behavior: o.behavior === 'instant' ? 'instant' : 'smooth' });
    return true;
  }
  if (targetView !== curView) {
    const topTarget = (id === 'view-guide' || id === 'top') ? 'top' : (id === 'vol-ref' || id === 'view-ref' ? '' : id);
    setGuideView(targetView, topTarget);
    return true;
  }
  if (id === 'view-guide' || id === 'view-ref' || id === 'vol-ref' || id === 'top') {
    _anchorJumpToken++;
    _isAnchorScrolling = false;
    _scrollDir = 0;
    const curTopY = window.scrollY || window.pageYOffset || 0;
    const topBeh = (o.behavior === 'instant' || curTopY > window.innerHeight * 2.5) ? 'instant' : (o.behavior || 'smooth');
    window.scrollTo({ top: 0, behavior: topBeh });
    if (topBeh === 'instant') {
      document.documentElement.scrollTop = 0;
      document.body.scrollTop = 0;
    }
    _lastScrollY = 0;
    _lastScrollTs = performance.now();
    if (o.updateHash && id) {
      try {
        if (id === 'view-guide' || id === 'top') writeRoute({ view: 'guide' }, { replace: false });
        else writeRoute({ view: 'guide', anchor: id }, { replace: false });
      } catch(e) {}
    }
    if (window._refreshJourneyBar) requestAnimationFrame(() => window._refreshJourneyBar());
    return true;
  }
  if (id === 'guide-end') {
    const isBoot = !!(o.isBoot || _isBootHydrating);
    _anchorJumpToken++;
    _isAnchorScrolling = false;
    _scrollDir = 0;
    _suppressAboveAnchor = true;
    const ch13 = document.getElementById('ch-13');
    if (ch13 && ch13.classList.contains('lazy-sec') && ch13.dataset && ch13.dataset.chunk) {
      _suppressAboveAnchor = false;
      hydrateSection(ch13, { skipAnchor: true, force: true }).then(() => scrollToAnchor('guide-end', o)).catch(() => {
        if (isBoot) _finishBootHashReveal();
      });
      return true;
    }
    if (ch13 && ch13.classList.contains('lazy-sec')) hydrateSection(ch13, { skipAnchor: true, force: true });
    _suppressAboveAnchor = false;
    const vh = window.innerHeight || 900;
    const maxY = Math.max(0, (document.documentElement.scrollHeight || document.body.scrollHeight || 0) - vh);
    const curY = window.scrollY || window.pageYOffset || 0;
    const endBeh = (o.behavior === 'instant' || Math.abs(maxY - curY) > vh * 2.5) ? 'instant' : (o.behavior || 'smooth');
    window.scrollTo({ top: maxY, behavior: endBeh });
    if (endBeh === 'instant') {
      document.documentElement.scrollTop = maxY;
      document.body.scrollTop = maxY;
    }
    _lastScrollY = maxY;
    _lastScrollTs = performance.now();
    if (o.updateHash) {
      try { writeRoute({ view: 'guide', anchor: 'guide-end' }, { replace: false }); } catch(e) {}
    }
    if (isBoot) {
      _finishBootHashReveal();
    } else {
      requestAnimationFrame(() => {
        _flushVisibleLazy();
        if (window._refreshJourneyBar) window._refreshJourneyBar();
      });
    }
    return true;
  }
  const isBoot = !!(o.isBoot || _isBootHydrating);
  const token = ++_anchorJumpToken;
  _suppressAboveAnchor = true;
  let el = typeof targetOrId === 'string' ? ensureTargetHydrated(id) : targetOrId;
  if (!el && typeof targetOrId === 'string' && id) {
    _suppressAboveAnchor = false;
    ensureTargetHydratedAsync(id).then((found) => {
      if (found && token === _anchorJumpToken) scrollToAnchor(found, o);
      else if (isBoot) _finishBootHashReveal();
    }).catch(() => {
      if (isBoot) _finishBootHashReveal();
    });
    return true;
  }
  if (!el) {
    _suppressAboveAnchor = false;
    if (isBoot) _finishBootHashReveal();
    return false;
  }
  if (el.classList && el.classList.contains('lazy-sec') && el.dataset && el.dataset.chunk) {
    _suppressAboveAnchor = false;
    hydrateSection(el, { skipAnchor: true, force: true }).then(() => {
      if (token === _anchorJumpToken) scrollToAnchor(el, o);
      else if (isBoot) _finishBootHashReveal();
    }).catch(() => {
      if (isBoot) _finishBootHashReveal();
    });
    return true;
  }
  // Open any enclosing <details> (e.g., route trainers or collapsed sections)
  let p = el.parentElement;
  while (p) {
    if (p.tagName === 'DETAILS') {
      if (p.classList.contains('rt-details')) hydrateDetails(p);
      if (!p.open) p.open = true;
    }
    p = p.parentElement;
  }
  // Hydrate the target chapter's head blocks synchronously if cached, and kick off adjacent lazy sections in background
  const hostSec = el.closest('section.chapter, section.appendix');
  if (hostSec) {
    const nextSec = hostSec.nextElementSibling;
    if (nextSec && nextSec.classList && nextSec.classList.contains('lazy-sec')) hydrateSection(nextSec, { skipAnchor: false });
  }
  hydrateImgsNow(el.closest('.route-spread, .boss-spread, .mb-card, .gift-page, .sd-card') || el);
  _suppressAboveAnchor = false;
  syncHeaderOffsetVar();
  const y0 = _computeAnchorY(el, o);
  const curStartY = window.scrollY || window.pageYOffset || 0;
  const dist = Math.abs(y0 - curStartY);
  // Use instant jump for chapter/section jumps or long distances so lazy block hydration mid-flight cannot shift smooth-scroll destination
  const isChapterJump = !!(id && (id.startsWith('ch-') || id.startsWith('app-') || id.startsWith('boss-') || id === 'unova-backtracking' || id === 'toc' || id === 'trainers-school' || id === 'type-chart-sec'));
  const behavior = (o.behavior === 'instant' || isChapterJump || dist > window.innerHeight * 1.2) ? 'instant' : (o.behavior || 'smooth');
  _activeAnchor = { el, opts: o, token, until: performance.now() + 1800 };
  _isAnchorScrolling = (behavior === 'smooth');
  _scrollDir = 0;
  _scrollVelocity = 0;
  _setFastScrolling(false);
  window.scrollTo({ top: y0, behavior });
  _lastScrollY = window.scrollY || window.pageYOffset || y0;
  _lastScrollTs = performance.now();
  if (o.updateHash && id) {
    try {
      const cv = document.documentElement.dataset.view || 'guide';
      if (cv === 'ref') {
        writeRoute(
          { view: 'ref', page: appState.activeRefPage || resolveRefPageId(id, getIdMapSync()), anchor: id },
          { replace: false },
        );
      } else {
        writeRoute({ view: 'guide', anchor: id }, { replace: false });
      }
    } catch(e) {}
  }
  if (o.flashClass) {
    el.classList.remove(o.flashClass);
    void el.offsetWidth;
    el.classList.add(o.flashClass);
    setTimeout(() => el.classList.remove(o.flashClass), 1950);
  }
  // Post-layout self-verification: corrects height drift from images/lazy chunks, aborted immediately on real user input
  let _userAborted = false;
  const _abortOnUser = (ev) => {
    if (ev && ev.type === 'keydown' && !['ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Home', 'End', ' '].includes(ev.key)) return;
    _userAborted = true;
    _isAnchorScrolling = false;
    if (_activeAnchor && _activeAnchor.token === token) _activeAnchor = null;
    _cleanupUserListeners();
  };
  const _cleanupUserListeners = () => {
    window.removeEventListener('wheel', _abortOnUser, { passive: true });
    window.removeEventListener('touchstart', _abortOnUser, { passive: true });
    window.removeEventListener('pointerdown', _abortOnUser, { passive: true });
    window.removeEventListener('keydown', _abortOnUser);
  };
  window.addEventListener('wheel', _abortOnUser, { passive: true });
  window.addEventListener('touchstart', _abortOnUser, { passive: true });
  window.addEventListener('pointerdown', _abortOnUser, { passive: true });
  window.addEventListener('keydown', _abortOnUser);
  setTimeout(_cleanupUserListeners, 1800);

  const verify = () => {
    _isAnchorScrolling = false;
    if (_userAborted || token !== _anchorJumpToken || !document.body.contains(el)) return;
    syncHeaderOffsetVar();
    _flushVisibleLazy();
    const curY = window.scrollY || window.pageYOffset || 0;
    const hdr = getStickyHeaderOffset(el);
    const r = el.getBoundingClientRect();
    const desiredY = _computeAnchorY(el, o);
    if (r.top < hdr - 4 || Math.abs(desiredY - curY) > 3) {
      window.scrollTo({ top: desiredY, behavior: 'instant' });
      _lastScrollY = window.scrollY || window.pageYOffset || desiredY;
      _lastScrollTs = performance.now();
    }
    if (window._refreshJourneyBar) window._refreshJourneyBar();
  };
  if (behavior === 'instant') {
    if (isBoot) {
      _pinActiveAnchor();
      _finishBootHashReveal();
    } else {
      _flushVisibleLazy();
      _pinActiveAnchor();
      if (window._refreshJourneyBar) window._refreshJourneyBar();
    }
    requestAnimationFrame(() => verify());
    setTimeout(verify, 180);
    setTimeout(verify, 500);
  } else {
    let settled = false;
    const onEnd = () => {
      if (!settled) {
        settled = true;
        verify();
        setTimeout(verify, 260);
      }
    };
    if ('onscrollend' in window) window.addEventListener('scrollend', onEnd, { once: true });
    setTimeout(onEnd, 750);
  }
  return true;
}

const _secObs = ('IntersectionObserver' in window) ? new IntersectionObserver(entries => {
  if (_isAnchorScrolling || _isBootHydrating) return;
  const anchorCutoff = getTopbarHeight();
  for (const ent of entries) {
    if (!ent.isIntersecting) continue;
    const sec = ent.target;
    if (!sec.classList.contains('lazy-sec')) {
      _secObs.unobserve(sec);
      continue;
    }
    if (sec.dataset && sec.dataset.chunk) prefetchSectionChunk(sec.dataset.chunk);
    if (_shouldDeferAbove(ent.boundingClientRect.bottom, anchorCutoff)) continue;
    _enqueueSectionHydrate(sec);
  }
}, { rootMargin: '4200px 0px' }) : null;
document.querySelectorAll('section.lazy-sec').forEach(sec => {
  if (_secObs) _secObs.observe(sec);
  else hydrateSection(sec);
  const sk = sec.querySelector(':scope > .sec-skel');
  if (sk && _skelObs) _skelObs.observe(sk);
});
document.addEventListener('toggle', e => {
  const det = e.target;
  if (det && det.tagName === 'DETAILS' && det.open) hydrateDetails(det);
}, true);
observeLazyImgs(document);
if (!_isBootHydrating) {
  const _bootVh = window.innerHeight || 900;
  const _bootImgs = document.querySelectorAll('#view-guide img[data-mon],#view-guide img[data-map],#view-guide img[data-trspr],#view-guide img[data-item]');
  for (let i = 0; i < _bootImgs.length; i++) {
    const r = _bootImgs[i].getBoundingClientRect();
    if (r.top < _bootVh + 600 && r.bottom > -200) _hydrateImgEl(_bootImgs[i]);
  }
}


// Interactive Full 3D Route, City & Dungeon Atlas Renderer (All 142 Maps Visible Directly On Page!)
let atlasTip = null;
function cleanPin(s) { return String(s || '').replace(/Pokémon/g, 'Pokémon').replace(/Pokémon/g, 'Pokémon').replace(/♂/g, '♂').replace(/♀/g, '♀'); }
function showAtlasTip(e, htmlStr) {
  if (!atlasTip) atlasTip = document.getElementById('atlas-tip');
  if (!atlasTip || !htmlStr) return;
  const tgt = e && (e.currentTarget || e.target);
  _atlasTipOwner = tgt && tgt.closest ? (tgt.closest('.atlas-pin, .al-dot-pin, .ak-row') || tgt) : tgt;
  _bindAtlasTipGuards();
  if (tgt && tgt.removeAttribute) {
    if (tgt.hasAttribute('title')) tgt.removeAttribute('title');
    const vp = tgt.closest && tgt.closest('.atlas-viewport');
    if (vp && vp.hasAttribute('title')) vp.removeAttribute('title');
  }
  const am = document.getElementById('atlas-modal');
  const host = (am && am.classList.contains('is-open')) ? am : document.body;
  if (atlasTip.parentNode !== host) host.appendChild(atlasTip);
  atlasTip.innerHTML = replaceUiEmojis(htmlStr);
  atlasTip.style.left = '0px';
  atlasTip.style.top = '0px';
  atlasTip.style.display = 'block';
  moveAtlasTip(e);
}
function moveAtlasTip(e) {
  if (!atlasTip) atlasTip = document.getElementById('atlas-tip');
  if (!atlasTip) return;
  if (atlasTip.style.display !== 'block') return;
  const pad = 14;
  let x = e.clientX + pad, y = e.clientY + pad;
  const r = atlasTip.getBoundingClientRect();
  if (x + r.width > window.innerWidth - 10) x = Math.max(8, e.clientX - r.width - pad);
  if (y + r.height > window.innerHeight - 10) y = Math.max(8, e.clientY - r.height - pad);
  atlasTip.style.left = x + 'px';
  atlasTip.style.top = y + 'px';
}
function hideAtlasTip() {
  _atlasTipOwner = null;
  if (!atlasTip) atlasTip = document.getElementById('atlas-tip');
  if (!atlasTip) return; atlasTip.style.display = 'none'; }

// mouseleave never fires when the page scrolls under a still cursor, a pin is re-rendered / removed while
// hovered, or a touch "hover" ends — so the tip also closes once the pointer is no longer over its owner.
let _atlasTipOwner = null;
let _atlasTipGuarded = false;
function _bindAtlasTipGuards() {
  if (_atlasTipGuarded) return;
  _atlasTipGuarded = true;
  const isOpen = () => atlasTip && atlasTip.style.display === 'block';
  document.addEventListener('pointermove', (e) => {
    if (!isOpen()) return;
    const o = _atlasTipOwner;
    if (!o || !o.isConnected || !(e.target instanceof Node) || !o.contains(e.target)) hideAtlasTip();
  }, { passive: true });
  const hide = () => { if (isOpen()) hideAtlasTip(); };
  window.addEventListener('scroll', hide, { passive: true, capture: true });
  document.addEventListener('pointerdown', hide, { passive: true, capture: true });
  window.addEventListener('blur', hide);
  document.addEventListener('visibilitychange', hide);
}

function pinTooltipHtml(p) {
  if (!p) return '';
  const lbl = cleanPin(p.l);
  const sub = cleanPin(p.s);
  const codeTag = p.c ? `<span style="background:#334155;color:#fbbf24;padding:1px 5px;border-radius:4px;font-size:10px;margin-right:4px">${esc(p.c)}</span>` : '';
  if (p.k === 'event') {
    return `<div>${codeTag}<b>⚡ ${esc(lbl)}</b></div>` +
           (sub ? `<div style="margin-top:3px;color:#e2e8f0">${esc(sub)}</div>` : '') +
           (p.ea ? `<div style="margin-top:3px;font-size:10px;color:#fbbf24;font-weight:800">Click to jump to Story Beat in Walkthrough&nbsp;→</div>` : '');
  }
  if (p.k === 'static' || p.k === 'gift') {
    const ic = p.k === 'gift' ? '🎁' : '⭐';
    return `<div>${codeTag}<b>${ic} ${esc(lbl)}</b></div>` +
           (sub ? `<div style="margin-top:3px;color:#fbcfe8">${esc(sub)}</div>` : '') +
           `<div style="margin-top:2px;font-size:10px;color:#f9a8d4;font-weight:800">Click for encounter moveset&nbsp;→</div>`;
  }
  if (p.k === 'trainer') {
    return `<div>${codeTag}<b>${esc(lbl)}</b> <span style="color:#93c5fd">(${esc(p.f || 'SINGLE')} · Ace&nbsp;Lv&nbsp;${p.a || '?'})</span></div>` +
           `<div style="margin-top:3px;color:#e2e8f0">${esc(p.t || 'Overworld Trainer')}</div>` +
           `<div style="margin-top:2px;font-size:10px;color:#94a3b8">Facing ${esc(p.d || '•')} · <span style="color:#fca5a5;font-weight:700">Click to view trainer team&nbsp;→</span></div>`;
  }
  const _pinItemNm = p.it || (p.its && p.its.length && p.its[0] && p.its[0][1]) || '';
  const _itemClickHint = _pinItemNm ? '<div style="margin-top:2px;font-size:10px;color:#fde68a;font-weight:700">Click for item details&nbsp;→</div>' : '';
  if (p.k === 'item') return `${codeTag}<b>🔴 Item Pickup:</b> ${esc(lbl)}` + (sub ? `<div style="margin-top:2px;color:#fde68a;font-size:10.5px">${esc(sub)}</div>` : '') + _itemClickHint;
  if (p.k === 'hidden') return `${codeTag}<b>✦ Hidden Item (Dowsing Machine):</b> ${esc(lbl)}` + (sub ? `<div style="margin-top:2px;color:#bae6fd;font-size:10.5px">${esc(sub)}</div>` : '') + _itemClickHint;
  if (p.k === 'later') {
    const kindTxt = p.ok === 'hidden' ? 'Hidden Item (Dowsing Machine)' : 'Item Pickup';
    return `<div>${codeTag}<b style="color:#5eead4">🌊 Return Later (${esc(p.hm || 'HM')}):</b> ${esc(lbl)}</div>` +
           `<div style="margin-top:3px;color:#cbd5e1;font-size:10.5px">${kindTxt} · Unlocks ${esc(p.hc || 'later chapter')}</div>` + _itemClickHint;
  }
  if (p.k === 'postgame') {
    return `<div>${codeTag}<b style="color:#a5b4fc">🔒 Return Later (Postgame / Climax):</b> ${esc(lbl)}</div>` +
           `<div style="margin-top:3px;color:#cbd5e1;font-size:10.5px">Unlocks ${esc(p.unlock || 'Chapter 10 · Postgame')}</div>` + _itemClickHint;
  }
  if (p.k === 'grotto') return `${codeTag}<b>🌿 Hidden Grotto Entrance</b><br><span style="color:#cbd5e1">Check Appendix B for Hidden Ability spawns &amp; loot!</span>`;
  if (p.k === 'interior') {
    const im = (typeof MAPS_META !== 'undefined' && p.iz) ? MAPS_META[String(p.iz)] : null;
    const ttl = im ? im.t : lbl.replace(/^[→←↑↓➜]\s*/, '');
    return `<div>${codeTag}<b>${esc(lbl)}</b></div>` +
           (im && im.t && !lbl.includes(im.t) ? `<div style="margin-top:2px;color:#e2e8f0">${esc(ttl)}</div>` : '') +
           (sub ? `<div style="margin-top:3px;color:#a5f3fc;font-size:10.5px">${esc(sub)}</div>` : '') +
           `<div style="margin-top:2px;font-size:10px;color:#67e8f9;font-weight:800">Click to open interior map&nbsp;→</div>`;
  }
  const warpLbl = lbl.replace(/^[→←↑↓➜]\s*/, '');
  return `<b>➜ Exit / Warp:</b> ${esc(warpLbl)}` +
    (p.tl ? `<div style="margin-top:2px;font-size:10.5px;color:#6ee7b7;font-weight:700">Click to jump to ${esc(p.tl)}&nbsp;→</div>` : '');
}

const atlasActiveVar = {};
function getActiveMapPins(zid) {
  const m = MAPS_META[String(zid)];
  if (!m) return [];
  const vk = atlasActiveVar[String(zid)] || String(zid);
  return (m.vp && m.vp[vk]) ? m.vp[vk] : (m.p || []);
}
function buildAtlasPinsLayerHtml(zid, pinsList) {
  const leaders = [];
  const pinsHtml = (pinsList || []).map((p, idx) => {
    let cls = 'atlas-pin ';
    let inner = '';
    const lbl = cleanPin(p.l);
    const tag = (p.k !== 'warp' && p.k !== 'trainer') ? `<span class="ap-tag">${esc(lbl)}</span>` : '';
    if (p.k === 'event') { cls += 'ap-event'; inner = esc(p.c || 'E') + tag; }
    else if (p.k === 'static' || p.k === 'gift') { cls += 'ap-special'; inner = esc(p.c || '★') + tag; }
    else if (p.k === 'trainer') { cls += 'ap-trainer'; inner = esc(p.c || p.d || 'T'); }
    else if (p.k === 'item') { cls += 'ap-item'; inner = esc(p.c || '●') + tag; }
    else if (p.k === 'hidden') { cls += 'ap-hidden'; inner = esc(p.c || 'H') + tag; }
    else if (p.k === 'later') { cls += 'ap-later'; inner = esc(p.c || '🌊') + tag; }
    else if (p.k === 'postgame') { cls += 'ap-postgame'; inner = esc(p.c || '🔒') + tag; }
    else if (p.k === 'grotto') { cls += 'ap-grotto'; inner = esc(p.c || 'G'); }
    else if (p.k === 'interior') { cls += 'ap-interior'; inner = esc(p.c || 'B') + tag; }
    else { cls += 'ap-warp'; inner = esc(lbl); }
    let clickAttr = '';
    const gift = giftTargets[`${zid}:${idx}`];
    if (gift) {
      clickAttr = ` onclick="event.stopPropagation();closeAtlasZoom();jumpToGuideAnchor('${gift}')"`;
    } else if (p.k === 'interior' && p.iz) {
      clickAttr = ` onclick="event.stopPropagation();hideAtlasTip();openInteriorMap(${Number(p.iz)})"`;
    } else if (p.k === 'trainer' && p.id) {
      clickAttr = ` onclick="event.stopPropagation();scrollToMapTrainer(${zid},${p.id})"`;
    } else if (p.k === 'event' && p.ea) {
      clickAttr = ` onclick="event.stopPropagation();scrollToMapTarget('${esc(p.ea)}')"`;
    } else if (p.k === 'event' && /battle:/i.test(lbl)) {
      clickAttr = ` onclick="event.stopPropagation();scrollToMapBattleEvent(${zid},${idx})"`;
    } else if (p.k === 'static' || p.k === 'gift') {
      clickAttr = ` onclick="event.stopPropagation();hideAtlasTip();openStaticFromAtlasPin(${zid},${idx})"`;
    } else if (p.k === 'item' || p.k === 'hidden' || p.k === 'later' || p.k === 'postgame') {
      const itNm = p.it || (p.its && p.its.length && p.its[0] && p.its[0][1]) || '';
      const ik = itNm ? String(itNm).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]/g, '') : '';
      if (ik) {
        clickAttr = ` data-item-link="${esc(ik)}" onclick="event.stopPropagation();hideAtlasTip();openItemModal('${esc(ik)}')"`;
      }
    } else if (p.k === 'warp' && (p.th || p.tz)) {
      const th = p.th || ('zone-' + p.tz);
      clickAttr = ` onclick="event.stopPropagation();scrollToMapTarget('${esc(th)}')"`;
    }
    const _pinTrkK = (p.k === 'trainer' && p.id > 0) ? trkKeyForTid(p.id) : `mp:${zid}:${idx}`;
    const colCls = (typeof TRK !== 'undefined' && TRK[_pinTrkK]) ? ' collected' : '';
    let pxS = Number(p.x), pyS = Number(p.y), wStyle = '';
    if (p.k === 'warp') {
      pxS = Math.round(Math.max(2.0, Math.min(98.0, pxS)) * 100) / 100;
      pyS = Math.round(Math.max(3.0, Math.min(97.0, pyS)) * 100) / 100;
      wStyle = `;--wtx:${-pxS}%;--wty:${-pyS}%;--wox:${pxS}%;--woy:${pyS}%`;
    } else {
      pxS = Math.round(Math.max(3.0, Math.min(97.0, pxS)) * 100) / 100;
      pyS = Math.round(Math.max(3.5, Math.min(96.5, pyS)) * 100) / 100;
    }
    const ax = (p.ax !== undefined) ? Number(p.ax) : pxS;
    const ay = (p.ay !== undefined) ? Number(p.ay) : pyS;
    const showLd = (p.ld !== undefined) ? !!p.ld : (Math.hypot(pxS - ax, pyS - ay) >= 1.1);
    const lk = (p.k === 'static' || p.k === 'gift') ? 'special' : (p.k === 'postgame' ? 'later' : p.k);
    let dotHtml = '';
    if (showLd) {
      leaders.push(`<g class="al-seg al-${lk}" data-pi="${idx}"><line class="al-bg" x1="${ax}" y1="${ay}" x2="${pxS}" y2="${pyS}" vector-effect="non-scaling-stroke"/><line class="al-fg" x1="${ax}" y1="${ay}" x2="${pxS}" y2="${pyS}" vector-effect="non-scaling-stroke"/></g>`);
      dotHtml = `<span class="al-dot-pin al-${lk}" data-pi="${idx}" style="left:${ax}%;top:${ay}%"></span>`;
    }
    return dotHtml + `<div class="${cls}${colCls}" data-pi="${idx}" data-ax="${ax}" data-ay="${ay}" data-lk="${lk}" style="left:${pxS}%;top:${pyS}%${wStyle}" ` +
           `onmouseenter="showAtlasTip(event, pinTooltipHtml(getActiveMapPins('${zid}')[${idx}]))" ` +
           `onmousemove="moveAtlasTip(event)" onmouseleave="hideAtlasTip()"${clickAttr}>${inner}</div>`;
  }).join('');
  const leaderSvg = leaders.length ? `<svg class="atlas-leaders" viewBox="0 0 100 100" preserveAspectRatio="none">${leaders.join('')}</svg>` : '';
  return leaderSvg + pinsHtml;
}
function layoutAtlasViewport(vp) {
  if (!vp) return;
  const vr = vp.getBoundingClientRect();
  const W = vr.width, H = vr.height;
  if (W < 40 || H < 40) return;
  const pins = Array.from(vp.querySelectorAll('.atlas-pin')).filter(el => el.offsetWidth > 0 && el.offsetHeight > 0);
  const n = pins.length;
  if (n < 2) return;
  const ax = new Float64Array(n), ay = new Float64Array(n);
  const cx = new Float64Array(n), cy = new Float64Array(n);
  const oCx = new Float64Array(n), oCy = new Float64Array(n);
  const hw = new Float64Array(n), hh = new Float64Array(n);
  const isWarp = new Uint8Array(n);
  const pad = 2.5;
  let needsFix = false;
  for (let i = 0; i < n; i++) {
    const el = pins[i];
    const er = el.getBoundingClientRect();
    const dax = parseFloat(el.dataset.ax);
    const day = parseFloat(el.dataset.ay);
    const x0 = (er.left - vr.left) + er.width * 0.5;
    const y0 = (er.top - vr.top) + er.height * 0.5;
    ax[i] = isNaN(dax) ? x0 : (dax * W / 100);
    ay[i] = isNaN(day) ? y0 : (day * H / 100);
    hw[i] = er.width * 0.5 + pad;
    hh[i] = er.height * 0.5 + pad;
    isWarp[i] = el.classList.contains('ap-warp') ? 1 : 0;
    oCx[i] = x0; oCy[i] = y0;
    // Start from clamped true anchor when resizing back up, or current rendered center
    const mx = Math.min(W * 0.45, hw[i] + 1);
    const my = Math.min(H * 0.45, hh[i] + 1);
    cx[i] = Math.max(mx, Math.min(W - mx, x0));
    cy[i] = Math.max(my, Math.min(H - my, y0));
    if (Math.abs(cx[i] - x0) > 1 || Math.abs(cy[i] - y0) > 1) needsFix = true;
  }
  if (!needsFix) {
    for (let i = 0; i < n && !needsFix; i++) {
      for (let j = i + 1; j < n; j++) {
        if (Math.abs(cx[i] - cx[j]) < (hw[i] + hw[j]) && Math.abs(cy[i] - cy[j]) < (hh[i] + hh[j])) {
          needsFix = true; break;
        }
      }
    }
  }
  if (!needsFix) return;
  const DOT_R = 7.5;
  for (let step = 0; step < 150; step++) {
    let moved = false;
    // (a) Keep moved badges clear of circular anchor dots (early passes only so pin-vs-pin always wins!)
    if (step < 55) {
      for (let i = 0; i < n; i++) {
        for (let k = 0; k < n; k++) {
          if (Math.hypot(cx[k] - ax[k], cy[k] - ay[k]) < 5.0) continue;
          const ox = (hw[i] - 1.5 + DOT_R) - Math.abs(cx[i] - ax[k]);
          const oy = (hh[i] - 1.5 + DOT_R) - Math.abs(cy[i] - ay[k]);
          if (ox > 0.2 && oy > 0.2) {
            moved = true;
            let vx = cx[i] - ax[k], vy = cy[i] - ay[k];
            let dd = Math.hypot(vx, vy);
            if (dd < 0.5) { vx = (ax[k] < W * 0.5) ? 1 : -1; vy = (ay[k] > H * 0.35) ? -1 : 1; dd = Math.hypot(vx, vy); }
            const push = Math.min(ox, oy) * 0.45 + 0.6;
            cx[i] += (vx / dd) * push;
            cy[i] += (vy / dd) * push;
          }
        }
      }
    }
    // (b) Pin-vs-Pin bounding-box separation (runs every pass so zero overlaps remain!)
    for (let i = 0; i < n; i++) {
      for (let j = i + 1; j < n; j++) {
        const ox = (hw[i] + hw[j]) - Math.abs(cx[i] - cx[j]);
        const oy = (hh[i] + hh[j]) - Math.abs(cy[i] - cy[j]);
        if (ox > 0.2 && oy > 0.2) {
          moved = true;
          let wi = 0.5, wj = 0.5;
          if (isWarp[i] && !isWarp[j]) { wi = 0.2; wj = 0.8; }
          else if (!isWarp[i] && isWarp[j]) { wi = 0.8; wj = 0.2; }
          let sx = cx[i] < cx[j] ? -1 : 1;
          let sy = cy[i] < cy[j] ? -1 : 1;
          if (Math.abs(cx[i] - cx[j]) < 0.5) sx = (ax[i] < W * 0.5) ? 1 : -1;
          if (Math.abs(cy[i] - cy[j]) < 0.5) sy = (ay[i] > H * 0.5) ? -1 : 1;
          const damp = (step < 90) ? 0.65 : 0.9;
          if (ox < oy) {
            const p = (ox + 0.8) * damp;
            cx[i] += sx * p * wi;
            cx[j] -= sx * p * wj;
          } else {
            const p = (oy + 0.8) * damp;
            cy[i] += sy * p * wi;
            cy[j] -= sy * p * wj;
          }
        }
      }
    }
    for (let i = 0; i < n; i++) {
      const mx = Math.min(W * 0.45, hw[i] + 1);
      const my = Math.min(H * 0.45, hh[i] + 1);
      cx[i] = Math.max(mx, Math.min(W - mx, cx[i]));
      cy[i] = Math.max(my, Math.min(H - my, cy[i]));
    }
    if (!moved) break;
  }
  const NS = 'http://www.w3.org/2000/svg';
  let svg = vp.querySelector('svg.atlas-leaders');
  for (let i = 0; i < n; i++) {
    const el = pins[i];
    const pi = el.dataset.pi;
    const lk = el.dataset.lk || 'item';
    const nx = +(cx[i] / W * 100).toFixed(2);
    const ny = +(cy[i] / H * 100).toFixed(2);
    const axp = +(ax[i] / W * 100).toFixed(2);
    const ayp = +(ay[i] / H * 100).toFixed(2);
    if (Math.abs(cx[i] - oCx[i]) >= 0.5 || Math.abs(cy[i] - oCy[i]) >= 0.5) {
      el.style.left = nx + '%';
      el.style.top = ny + '%';
      if (isWarp[i]) {
        el.style.setProperty('--wtx', '-50%');
        el.style.setProperty('--wty', '-50%');
        el.style.setProperty('--wox', '50%');
        el.style.setProperty('--woy', '50%');
      }
    }
    const dist = Math.hypot(cx[i] - ax[i], cy[i] - ay[i]);
    let seg = svg ? svg.querySelector(`g.al-seg[data-pi="${pi}"]`) : null;
    let dot = vp.querySelector(`.al-dot-pin[data-pi="${pi}"]`);
    if (dist >= 6.0) {
      if (!svg) {
        svg = document.createElementNS(NS, 'svg');
        svg.setAttribute('class', 'atlas-leaders');
        svg.setAttribute('viewBox', '0 0 100 100');
        svg.setAttribute('preserveAspectRatio', 'none');
        const imgEl = vp.querySelector('img.atlas-img');
        if (imgEl && imgEl.nextSibling) vp.insertBefore(svg, imgEl.nextSibling);
        else vp.appendChild(svg);
      }
      if (!seg) {
        seg = document.createElementNS(NS, 'g');
        seg.setAttribute('class', 'al-seg al-' + lk);
        seg.setAttribute('data-pi', pi);
        const l1 = document.createElementNS(NS, 'line');
        l1.setAttribute('class', 'al-bg'); l1.setAttribute('vector-effect', 'non-scaling-stroke');
        const l2 = document.createElementNS(NS, 'line');
        l2.setAttribute('class', 'al-fg'); l2.setAttribute('vector-effect', 'non-scaling-stroke');
        seg.appendChild(l1); seg.appendChild(l2);
        svg.appendChild(seg);
      }
      seg.querySelectorAll('line').forEach(ln => {
        ln.setAttribute('x1', axp); ln.setAttribute('y1', ayp);
        ln.setAttribute('x2', nx);  ln.setAttribute('y2', ny);
      });
      if (!dot) {
        dot = document.createElement('span');
        dot.className = 'al-dot-pin al-' + lk;
        dot.dataset.pi = pi;
        vp.insertBefore(dot, el);
      }
      dot.style.left = axp + '%';
      dot.style.top = ayp + '%';
    } else {
      if (seg) seg.remove();
      if (dot) dot.remove();
    }
  }
}
let _atlasResizeT = null;
window.addEventListener('resize', () => {
  clearTimeout(_atlasResizeT);
  _atlasResizeT = setTimeout(() => {
    document.querySelectorAll('.atlas-viewport').forEach(vp => {
      if (vp.offsetWidth > 40) layoutAtlasViewport(vp);
    });
  }, 160);
}, { passive: true });
function _refreshViewportPins(vp, zid) {
  if (!vp) return;
  vp.querySelectorAll('.atlas-pin, .atlas-leaders, .al-dot-pin').forEach(el => el.remove());
  vp.insertAdjacentHTML('beforeend', replaceUiEmojis(buildAtlasPinsLayerHtml(zid, getActiveMapPins(zid))));
  requestAnimationFrame(() => layoutAtlasViewport(vp));
}
function setAtlasVariant(zid, vKey, btnEl) {
  if (!coreReady) { ensureCoreLoaded().then(() => setAtlasVariant(zid, vKey, btnEl)); return; }
  const uri = getMapImg(vKey);
  if (!uri) return;
  atlasActiveVar[String(zid)] = String(vKey);
  const m = MAPS_META[String(zid)];
  const hasVarPins = !!(m && m.vp);
  const card = document.getElementById('zone-' + zid);
  if (card) {
    const vp = card.querySelector('.atlas-viewport');
    const img = vp && vp.querySelector('img.atlas-img');
    if (img) img.src = uri;
    card.querySelectorAll('.atlas-var-btn').forEach(b => b.classList.toggle('active', b.dataset.vk === String(vKey)));
    card.querySelectorAll('.ak-var-pane').forEach(p => p.classList.toggle('active', p.dataset.vk === String(vKey)));
    if (hasVarPins) _refreshViewportPins(vp, zid);
  }
  const mb = document.getElementById('atlas-modal-body');
  if (mb && mb.dataset.zid === String(zid)) {
    const mvp = mb.querySelector('.atlas-viewport');
    const mimg = mvp && mvp.querySelector('img.atlas-img');
    if (mimg) mimg.src = uri;
    const amVars = document.getElementById('atlas-modal-vars');
    if (amVars) {
      amVars.querySelectorAll('.atlas-var-btn').forEach(b => b.classList.toggle('active', b.dataset.vk === String(vKey)));
    }
    if (btn && btn.closest && btn.closest('.atlas-modal-vars') && typeof btn.scrollIntoView === 'function') {
      btn.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'nearest' });
    }
    if (hasVarPins) _refreshViewportPins(mvp, zid);
  }
}

function buildAtlasModalVarsHtml(zid) {
  const m = MAPS_META[String(zid)];
  if (!m || !m.v || m.v.length <= 1) return '';
  const activeKey = atlasActiveVar[String(zid)] || String(zid);
  return `<span class="atlas-var-lbl"><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-map"/></svg><span><span class="amv-lbl-long">Map </span>Variant:</span></span>` +
    m.v.map(v => `<button type="button" class="atlas-var-btn${v.k === activeKey ? ' active' : ''}" data-vk="${esc(v.k)}" onclick="setAtlasVariant(${zid},'${esc(v.k)}',this)">${esc(v.l)}</button>`).join('');
}

function buildAtlasViewportHtml(zid) {
  const m = MAPS_META[String(zid)];
  if (!m) return '';
  const activeKey = atlasActiveVar[String(zid)] || String(zid);
  const src = getMapImg(activeKey) || getMapImg(m.ik || zid) || '';
  const pinsLayer = buildAtlasPinsLayerHtml(zid, getActiveMapPins(zid));
  return `<div class="atlas-viewport">` +
         `<img class="atlas-img" src="${src}" alt="${esc(m.t)}" width="${m.w}" height="${m.h}">${pinsLayer}</div>`;
}

// ── Map layer settings (one site-wide preference, opened from the sliders button on each map) ──
const MAP_LAYER_KEY = 'bb2-map-layers';
const MAP_LAYERS = [
  ['event', '⚡ Events'], ['special', '★ Static'], ['item', '● Items'], ['hidden', '✦ Hidden'],
  ['later', '🌊 Later HM'], ['trainer', '⚔ Trainers'], ['grotto', '🌿 Grottos'], ['interior', '🏠 Buildings'],
  ['warp', '➜ Exits'],
];
function _readMapLayers() {
  try {
    const v = JSON.parse(localStorage.getItem(MAP_LAYER_KEY) || '{}');
    return { hidden: Array.isArray(v.hidden) ? v.hidden : [], labels: !!v.labels };
  } catch (e) {
    return { hidden: [], labels: false };
  }
}
function _applyMapLayers(st) {
  const root = document.documentElement;
  for (const [k] of MAP_LAYERS) root.classList.toggle('map-hide-' + k, st.hidden.includes(k));
  root.classList.toggle('map-show-labels', st.labels);
  const lblBtn = document.getElementById('az-lbl-btn');
  if (lblBtn) lblBtn.classList.toggle('active', st.labels);
}
function setMapLayer(kind, on) {
  const st = _readMapLayers();
  if (kind === 'labels') st.labels = !!on;
  else st.hidden = on ? st.hidden.filter((k) => k !== kind) : [...new Set([...st.hidden, kind])];
  try { localStorage.setItem(MAP_LAYER_KEY, JSON.stringify(st)); } catch (e) {}
  _applyMapLayers(st);
}
function _mapLayerMenuHtml() {
  const st = _readMapLayers();
  const row = (k, lbl, on) =>
    `<label class="mlp-row mlp-${k}"><input type="checkbox"${on ? ' checked' : ''} onchange="setMapLayer('${k}',this.checked)"><span>${lbl}</span></label>`;
  return `<div class="mlp-hdr">Show on maps</div>` +
    `<div class="mlp-grid">${MAP_LAYERS.map(([k, lbl]) => row(k, lbl, !st.hidden.includes(k))).join('')}</div>` +
    `<div class="mlp-sep"></div>${row('labels', '🏷 Callouts', st.labels)}`;
}
function closeMapLayerMenu() {
  const pop = document.getElementById('map-layer-pop');
  if (pop) pop.hidden = true;
  document.querySelectorAll('.atlas-layer-btn.is-on').forEach((b) => {
    b.classList.remove('is-on');
    b.setAttribute('aria-expanded', 'false');
  });
}
function openMapLayerMenu(btn) {
  let pop = document.getElementById('map-layer-pop');
  if (pop && !pop.hidden && btn.classList.contains('is-on')) { closeMapLayerMenu(); return; }
  closeMapLayerMenu();
  if (!pop) {
    pop = document.createElement('div');
    pop.id = 'map-layer-pop';
    pop.className = 'map-layer-pop';
    pop.setAttribute('role', 'dialog');
    pop.setAttribute('aria-label', 'Map layers');
    document.body.appendChild(pop);
    document.addEventListener('click', (e) => {
      const p = document.getElementById('map-layer-pop');
      if (p && !p.hidden && !e.target.closest('#map-layer-pop, .atlas-layer-btn')) closeMapLayerMenu();
    });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeMapLayerMenu(); });
    window.addEventListener('resize', closeMapLayerMenu, { passive: true });
    window.addEventListener('scroll', (e) => {
      if (!(e.target instanceof Element && e.target.closest('#map-layer-pop'))) closeMapLayerMenu();
    }, { passive: true, capture: true });
  }
  pop.innerHTML = replaceUiEmojis(_mapLayerMenuHtml());
  pop.hidden = false;
  btn.classList.add('is-on');
  btn.setAttribute('aria-expanded', 'true');
  // Right-aligned under the button (flips above when there's no room), kept 8px inside the viewport
  const r = btn.getBoundingClientRect();
  const pw = pop.offsetWidth;
  const ph = pop.offsetHeight;
  const vw = document.documentElement.clientWidth;
  const vh = window.innerHeight;
  const left = Math.max(8, Math.min(vw - pw - 8, r.right - pw));
  const top = (r.bottom + 6 + ph <= vh - 8) ? r.bottom + 6 : Math.max(8, r.top - ph - 6);
  pop.style.left = `${Math.round(left)}px`;
  pop.style.top = `${Math.round(top)}px`;
}
const _MAP_LAYER_BTN = '<button type="button" class="atlas-layer-btn" aria-label="Map layers" aria-haspopup="dialog" aria-expanded="false" title="Map layers" onclick="event.stopPropagation();openMapLayerMenu(this)"><svg class="ui-ic" aria-hidden="true"><use href="#ic-sliders"/></svg></button>';
/** Build-time atlas markup: drop the inline layer pills + jump bar; give each map its layers button */
function _upgradeAtlasChrome(root) {
  if (!root || !root.querySelectorAll) return;
  root.querySelectorAll('.ak-row[onmouseenter^="hiZonePin"]:not([data-guide-jump])').forEach(row => {
    const target = giftRowTarget(row.getAttribute('onmouseenter'));
    const title = row.querySelector('b');
    if (!target || !title || title.closest('a')) return;
    row.dataset.guideJump = target;
    row.classList.add('ak-jump');
    const link = document.createElement('a');
    link.className = 'ak-link';
    link.href = '#' + target;
    title.replaceWith(link);
    link.append(title);
  });
  root.querySelectorAll('.atlas-filters, .atlas-jumpbar').forEach((el) => el.remove());
  root.querySelectorAll('.atlas-viewport').forEach((vp) => {
    if (vp.closest('#atlas-modal') || vp.querySelector(':scope > .atlas-layer-btn')) return;
    const zid = vp.querySelector('img[data-map]')?.dataset.map;
    vp.querySelectorAll('.atlas-pin[data-pi]').forEach(pin => {
      const gift = giftTargets[`${zid}:${pin.dataset.pi}`];
      if (gift) pin.onclick = event => {
        event.stopPropagation();
        hideAtlasTip();
        jumpToGuideAnchor(gift);
      };
    });
    vp.insertAdjacentHTML('beforeend', _MAP_LAYER_BTN);
  });
}
_applyMapLayers(_readMapLayers());
if (document.readyState !== 'loading') _upgradeAtlasChrome(document);
else document.addEventListener('DOMContentLoaded', () => _upgradeAtlasChrome(document), { once: true });

function toggleAtlasLabels(chId, on) {
  const box = document.getElementById('atlas-' + chId);
  if (box) box.classList.toggle('show-labels', on);
}

function toggleAtlasLayer(chId, kind, on) {
  const box = document.getElementById('atlas-' + chId);
  if (box) box.classList.toggle('hide-' + kind, !on);
}

function hiZonePin(zid, idx, on) {
  for (const id of ['zone-' + zid, 'bt-z' + zid]) {
    const card = document.getElementById(id);
    if (card) card.querySelectorAll(`[data-pi="${idx}"]`).forEach(el => el.classList.toggle('hi', on));
  }
}

function hiCastelia(cid, on) {
  document.querySelectorAll(`.cm-node[data-cid="${cid}"]`).forEach(el => el.classList.toggle('hi', on));
}

// Zero-reflow background scroll lock: never uses showModal() inert walk or <html>/<body> overflow mutations!
function isModalOpen(el) { return !!(el && el.classList && el.classList.contains('is-open')); }
function syncModalScrollLock() { /* Handled natively via contain:strict + overscroll-behavior:none + backdrop/boundary guard */ }
['atlas-modal', 'guide-modal'].forEach(id => {
  const dlg = document.getElementById(id);
  if (!dlg) return;
  let lastTouchX = 0;
  let lastTouchY = 0;
  dlg.addEventListener('touchstart', (e) => {
    if (!isModalOpen(dlg) || !e.touches || e.touches.length !== 1) return;
    lastTouchX = e.touches[0].clientX;
    lastTouchY = e.touches[0].clientY;
  }, { passive: true });
  const guardBgScroll = (e) => {
    if (!isModalOpen(dlg)) return;
    const isTouch = e.type === 'touchmove';
    if (isTouch && (!e.touches || e.touches.length !== 1)) return;
    let delta = null;
    if (isTouch) {
      const t = e.touches[0];
      delta = { dx: t.clientX - lastTouchX, dy: t.clientY - lastTouchY };
      lastTouchX = t.clientX;
      lastTouchY = t.clientY;
    }
    if (!canModalScrollInDirection(e.target, dlg, delta) && e.cancelable) {
      e.preventDefault();
    }
  };
  dlg.addEventListener('wheel', guardBgScroll, { passive: false });
  dlg.addEventListener('touchmove', guardBgScroll, { passive: false });
});
document.addEventListener('keydown', e => {
  if (e.key !== 'Escape') return;
  const gm = document.getElementById('guide-modal');
  if (isModalOpen(gm)) { e.preventDefault(); closeGuideModal(); return; }
  const am = document.getElementById('atlas-modal');
  if (isModalOpen(am)) { e.preventDefault(); closeAtlasZoom(); }
});

let _azBaseW = 900;
let _azScale = 1.0;
let _azFitScale = 1.0;

function _syncAtlasZoomBtns() {
  const fitBtn = document.getElementById('az-fit-btn');
  const b150 = document.getElementById('az-150-btn');
  const b200 = document.getElementById('az-200-btn');
  if (fitBtn) fitBtn.classList.toggle('active', Math.abs(_azScale - _azFitScale) < 0.04);
  if (b150) b150.classList.toggle('active', Math.abs(_azScale - 1.5) < 0.04);
  if (b200) b200.classList.toggle('active', Math.abs(_azScale - 2.0) < 0.04);
}

function _applyAtlasZoom(scale, focusRx, focusRy) {
  const mb = document.getElementById('atlas-modal-body');
  if (!mb) return;
  const vp = mb.querySelector('.atlas-viewport');
  if (!vp) return;
  const prevW = vp.offsetWidth || (_azBaseW * _azScale);
  const prevH = vp.offsetHeight || 1;
  const rx = (typeof focusRx === 'number') ? focusRx : ((mb.scrollLeft + mb.clientWidth / 2) / Math.max(1, prevW));
  const ry = (typeof focusRy === 'number') ? focusRy : ((mb.scrollTop + mb.clientHeight / 2) / Math.max(1, prevH));
  _azScale = Math.max(0.5, Math.min(3.5, scale));
  const targetW = Math.round(_azBaseW * _azScale);
  vp.style.width = targetW + 'px';
  const pctEl = document.getElementById('az-pct');
  if (pctEl) pctEl.textContent = Math.round(_azScale * 100) + '%';
  _syncAtlasZoomBtns();
  requestAnimationFrame(() => {
    layoutAtlasViewport(vp);
    const newW = vp.offsetWidth || targetW;
    const newH = vp.offsetHeight || prevH;
    mb.scrollLeft = Math.max(0, Math.round(rx * newW - mb.clientWidth / 2));
    mb.scrollTop = Math.max(0, Math.round(ry * newH - mb.clientHeight / 2));
  });
}

function stepAtlasZoom(delta) { _applyAtlasZoom(_azScale + delta); }
function setAtlasZoomPct(s) { _applyAtlasZoom(s); }
function fitAtlasZoom() { _applyAtlasZoom(_azFitScale, 0.5, 0.5); }
function toggleModalAtlasLabels() {
  setMapLayer('labels', !_readMapLayers().labels);
}

function openAtlasZoomByZid(zid, chId, clickEv) {
  if (!coreReady) { ensureCoreLoaded().then(() => openAtlasZoomByZid(zid, chId, clickEv)); return; }
  const box = document.getElementById('atlas-' + chId);
  const m = MAPS_META[String(zid)];
  if (!m) return;
  // Measure inline map width & clicked focus coordinates before opening fullscreen
  let inlineW = 0;
  let focusRx = 0.5, focusRy = 0.5;
  const srcCard = (clickEv && clickEv.currentTarget) ? clickEv.currentTarget : document.querySelector(`#zone-${zid} .atlas-viewport`);
  if (srcCard) {
    const rect = srcCard.getBoundingClientRect();
    inlineW = rect.width || 0;
    if (clickEv && typeof clickEv.clientX === 'number' && rect.width > 10 && rect.height > 10) {
      focusRx = Math.max(0.05, Math.min(0.95, (clickEv.clientX - rect.left) / rect.width));
      focusRy = Math.max(0.05, Math.min(0.95, (clickEv.clientY - rect.top) / rect.height));
    }
  }
  _setAtlasInteriorMode(false);
  document.getElementById('atlas-modal-ttl').textContent = m.t || 'Map Zoom';
  const amSub = document.getElementById('atlas-modal-sub');
  if (amSub) amSub.textContent = m.s || '';
  const amVars = document.getElementById('atlas-modal-vars');
  if (amVars) {
    const varsHtml = buildAtlasModalVarsHtml(zid);
    amVars.innerHTML = replaceUiEmojis(varsHtml);
    amVars.hidden = !varsHtml;
    amVars.scrollLeft = 0;
  }
  const mb = document.getElementById('atlas-modal-body');
  mb.dataset.zid = String(zid);
  mb.innerHTML = `<div class="atlas-stage-shell">${buildAtlasViewportHtml(zid)}</div>`;
  const modal = document.getElementById('atlas-modal');
  modal.className = 'atlas-modal is-open';
  if (box) {
    ['event','special','trainer','item','hidden','later','grotto','warp'].forEach(k => {
      if (box.classList.contains('hide-' + k)) modal.classList.add('hide-' + k);
    });
    if (box.classList.contains('show-labels')) modal.classList.add('show-labels');
  }
  const lblBtn = document.getElementById('az-lbl-btn');
  if (lblBtn) lblBtn.classList.toggle('active', modal.classList.contains('show-labels') || _readMapLayers().labels);
  mb.scrollTop = 0; mb.scrollLeft = 0;
  // Fit entire map cleanly within the fullscreen viewport on initial open (zero clipping!)
  const availW = Math.max(280, mb.clientWidth - 48);
  const availH = Math.max(220, mb.clientHeight - 48);
  const aspect = (m.w && m.h) ? (m.w / m.h) : 1.33;
  const fitW = Math.min(availW, availH * aspect);
  const maxSharpW = m.w ? Math.max(m.w * 1.6, 560) : fitW;
  _azBaseW = Math.max(260, Math.round(Math.min(fitW, maxSharpW)));
  _azFitScale = 1.0;
  _applyAtlasZoom(1.0, 0.5, 0.5);
}

// Interactive drag-to-pan, wheel zoom & keyboard shortcuts inside full-screen map viewer
(function initAtlasPanZoom() {
  const mb = document.getElementById('atlas-modal-body');
  const modal = document.getElementById('atlas-modal');
  if (!mb || !modal) return;
  let dragging = false, sx = 0, sy = 0, sl = 0, st = 0;
  mb.addEventListener('mousedown', e => {
    if (e.button !== 0 || e.target.closest('.atlas-pin, button')) return;
    dragging = true; sx = e.clientX; sy = e.clientY; sl = mb.scrollLeft; st = mb.scrollTop;
    mb.classList.add('dragging');
  });
  window.addEventListener('mousemove', e => {
    if (!dragging) return;
    mb.scrollLeft = sl - (e.clientX - sx);
    mb.scrollTop = st - (e.clientY - sy);
  });
  window.addEventListener('mouseup', () => {
    if (!dragging) return;
    dragging = false;
    mb.classList.remove('dragging');
  });
  mb.addEventListener('dblclick', e => {
    if (e.target.closest('.atlas-pin, button')) return;
    const vp = mb.querySelector('.atlas-viewport');
    let rx = 0.5, ry = 0.5;
    if (vp) {
      const r = vp.getBoundingClientRect();
      if (r.width > 10 && r.height > 10) {
        rx = Math.max(0, Math.min(1, (e.clientX - r.left) / r.width));
        ry = Math.max(0, Math.min(1, (e.clientY - r.top) / r.height));
      }
    }
    _applyAtlasZoom(_azScale >= 1.65 ? _azFitScale : 1.75, rx, ry);
  });
  mb.addEventListener('wheel', e => {
    if (!isModalOpen(modal) || (!e.ctrlKey && !e.metaKey)) return;
    e.preventDefault();
    const vp = mb.querySelector('.atlas-viewport');
    let rx = 0.5, ry = 0.5;
    if (vp) {
      const r = vp.getBoundingClientRect();
      if (r.width > 10 && r.height > 10) {
        rx = Math.max(0, Math.min(1, (e.clientX - r.left) / r.width));
        ry = Math.max(0, Math.min(1, (e.clientY - r.top) / r.height));
      }
    }
    _applyAtlasZoom(_azScale * (e.deltaY < 0 ? 1.15 : 0.87), rx, ry);
  }, { passive: false });
  document.addEventListener('keydown', e => {
    if (!isModalOpen(modal)) return;
    if (e.key === '+' || e.key === '=') { e.preventDefault(); stepAtlasZoom(0.25); }
    else if (e.key === '-' || e.key === '_') { e.preventDefault(); stepAtlasZoom(-0.25); }
    else if (e.key === '0') { e.preventDefault(); fitAtlasZoom(); }
  });
})();

function closeAtlasZoom() {
  const modal = document.getElementById('atlas-modal');
  if (modal) modal.classList.remove('is-open');
  const amVars = document.getElementById('atlas-modal-vars');
  if (amVars) { amVars.innerHTML = ''; amVars.hidden = true; amVars.scrollLeft = 0; }
  const mb = document.getElementById('atlas-modal-body');
  if (mb) { mb.scrollTop = 0; mb.scrollLeft = 0; mb.innerHTML = ''; }
  _setAtlasInteriorMode(false);
  hideAtlasTip();
  if (atlasTip.parentNode !== document.body) document.body.appendChild(atlasTip);
}

// ---------------------------------------------------------------------------
// Building Interior Maps (modal-only): floors, doors, trainers & items legend
// ---------------------------------------------------------------------------
const _AK_COLORS = {
  event: ['#f59e0b', '#0f172a'], special: ['#db2777', '#fff'], item: ['#fef08a', '#0f172a'],
  hidden: ['#0284c7', '#fff'], later: ['#0f766e', '#f0fdfa'], postgame: ['#4338ca', '#eef2ff'],
  trainer: ['#dc2626', '#fff'], interior: ['#0e7490', '#ecfeff'], warp: ['#065f46', '#ecfdf5'],
  grotto: ['#7c3aed', '#fff'],
};

function _setAtlasInteriorMode(on) {
  const inner = document.querySelector('#atlas-modal .atlas-modal-inner');
  if (inner) inner.classList.toggle('is-interior', !!on);
  const key = document.getElementById('atlas-modal-key');
  if (key) { key.hidden = !on; if (!on) key.innerHTML = ''; }
  const mb = document.getElementById('atlas-modal-body');
  if (mb && !on) delete mb.dataset.interior;
}

function _interiorPoiSummary(pins) {
  const n = (k) => pins.filter(p => (Array.isArray(k) ? k.includes(p.k) : p.k === k)).length;
  const t = n('trainer'), i = n(['item', 'hidden', 'later', 'postgame']), s = n(['static', 'gift']);
  const parts = [];
  if (t) parts.push(`${t} Trainer${t === 1 ? '' : 's'}`);
  if (i) parts.push(`${i} Item${i === 1 ? '' : 's'}`);
  if (s) parts.push(`${s} Special`);
  return parts.join(' · ');
}

function hiModalPin(idx, on) {
  const mb = document.getElementById('atlas-modal-body');
  if (mb) mb.querySelectorAll(`[data-pi="${idx}"]`).forEach(el => el.classList.toggle('hi', on));
}

function _akRowHtml(p, idx, kind, sub, onclickJs) {
  const [bg, fg] = _AK_COLORS[kind] || _AK_COLORS.warp;
  const lbl = cleanPin(p.l || '');
  const code = p.c ? `<span class="ak-code" style="background:${bg};color:${fg}">${esc(p.c)}</span>` : '';
  const itNm = p.it || '';
  const ik = itNm ? String(itNm).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]/g, '') : '';
  const ic = (ik && ITEM_ICONS && ITEM_ICONS[ik]) ? `<img class="ak-ic" src="${ITEM_ICONS[ik]}" width="24" height="24" decoding="async" alt="">` : '';
  const oc = onclickJs || (ik ? `openItemModal('${esc(ik)}')` : '');
  const cls = oc ? 'ak-row ak-jump' : 'ak-row';
  const title = oc ? `<span class="ak-link"><b>${esc(lbl)}</b></span>` : `<b>${esc(lbl)}</b>`;
  const subEl = sub ? `<span class="ak-sub">${esc(cleanPin(sub))}</span>` : '';
  return `<div class="${cls}" onmouseenter="hiModalPin(${idx},true)" onmouseleave="hiModalPin(${idx},false)"${oc ? ` onclick="${oc}"` : ''}>` +
         `${code}${ic}<div>${title}${subEl}</div></div>`;
}

function buildInteriorKeyHtml(zid) {
  const m = MAPS_META[String(zid)];
  if (!m) return '';
  const pins = m.p || [];
  const groups = [
    ['trainer', '⚔ Trainers', (p) => p.k === 'trainer'],
    ['item', '🔴 Item Pickups &amp; NPC Gifts', (p) => p.k === 'item'],
    ['hidden', '✦ Hidden Items — Dowsing Machine', (p) => p.k === 'hidden'],
    ['later', '🌊 Return Later — Requires HM', (p) => p.k === 'later'],
    ['postgame', '🔒 Return Later — Postgame / Story Unlock', (p) => p.k === 'postgame'],
    ['special', '⭐ Static &amp; Gift Pokémon', (p) => p.k === 'static' || p.k === 'gift'],
    ['event', '⚡ Story Events &amp; NPCs', (p) => p.k === 'event'],
    ['interior', '🪜 Stairs, Floors &amp; Rooms', (p) => p.k === 'interior'],
    ['warp', '➜ Exits', (p) => p.k === 'warp'],
  ];
  const secs = [];
  for (const [kind, title, test] of groups) {
    const rows = [];
    pins.forEach((p, idx) => {
      if (!test(p)) return;
      let sub = p.s || '';
      let oc = '';
      if (kind === 'trainer') {
        sub = `${p.f || 'SINGLE'} · ${p.t || ''}`;
        if (p.id) oc = `scrollToMapTrainer(${zid},${Number(p.id)})`;
      } else if (kind === 'interior' && p.iz) {
        sub = (p.s ? p.s + ' · ' : '') + 'Go →';
        oc = `openInteriorMap(${Number(p.iz)})`;
      } else if (kind === 'warp') {
        const th = p.th || (p.tz ? 'zone-' + p.tz : '');
        // A gate's other exit can lead somewhere without a guide map.
        if (th) oc = `scrollToMapTarget('${esc(th)}')`;
        sub = th ? 'Open map →' : 'No map available';
      } else if (kind === 'event' && p.ea) {
        oc = `scrollToMapTarget('${esc(p.ea)}')`;
      } else if (kind === 'event' && /battle:/i.test(cleanPin(p.l || ''))) {
        oc = `scrollToMapBattleEvent(${zid},${idx})`;
      } else if (kind === 'later') {
        sub = `Requires ${p.hm || 'HM'}${p.hc ? ' · Unlocks ' + p.hc : ''}`;
      } else if (kind === 'postgame') {
        sub = `Unlocks ${p.unlock || 'Postgame (Ch. 10)'}`;
      } else if (kind === 'hidden' && !sub) {
        sub = 'Dowsing Machine';
      }
      const gift = giftTargets[`${zid}:${idx}`];
      if (gift) oc = `closeAtlasZoom();jumpToGuideAnchor('${gift}')`;
      rows.push(_akRowHtml(p, idx, kind, sub, oc));
    });
    if (rows.length) {
      secs.push(`<div class="ak-sec"><div class="ak-hdr">${title} (${rows.length})</div><div class="ak-rows">${rows.join('')}</div></div>`);
    }
  }
  if (!secs.length) return '<div class="ak-empty">No trainers or items on this floor — use the stairs or floor tabs to explore the rest of the building.</div>';
  return secs.join('');
}

function _interiorNavHtml(zid) {
  const m = MAPS_META[String(zid)];
  if (!m) return '';
  let h = '';
  if (m.fl && m.fl.length > 1) {
    h += `<span class="atlas-var-lbl"><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-map"/></svg><span>Floor:</span></span>`;
    h += m.fl.map(f => {
      const fm = MAPS_META[String(f.z)];
      if (!fm) return '';
      const cnt = (fm.p || []).filter(p => p.k === 'trainer' || p.k === 'item' || p.k === 'hidden').length;
      return `<button type="button" class="atlas-var-btn${Number(f.z) === Number(zid) ? ' active' : ''}" onclick="openInteriorMap(${Number(f.z)})">${esc(f.l)}${cnt ? `<span class="aiv-cnt">${cnt}</span>` : ''}</button>`;
    }).join('');
  }
  const acts = [];
  if (m.ba) acts.push(`<button type="button" class="gm-walk-btn" onclick="closeAtlasZoom();scrollToMapTarget('${esc(m.ba)}')" title="Jump to the Gym Leader in the Walkthrough"><svg class="ui-ic" aria-hidden="true"><use href="#ic-target"/></svg><span>Gym Leader</span><span class="gm-walk-arr" aria-hidden="true">→</span></button>`);
  if (m.pz && MAPS_META[String(m.pz)]) acts.push(`<button type="button" class="gm-walk-btn is-sec" onclick="exitInteriorMap(${zid})"><span class="gm-walk-arr is-back" aria-hidden="true">←</span><span>${esc(m.pt || 'Back to map')}</span></button>`);
  if (acts.length) h += `<span class="aiv-acts">${acts.join('')}</span>`;
  return h;
}

function openInteriorMap(zid) {
  if (!coreReady) { ensureCoreLoaded().then(() => openInteriorMap(zid)); return; }
  const m = MAPS_META[String(zid)];
  if (!m) return;
  hideAtlasTip();
  const modal = document.getElementById('atlas-modal');
  const wasOpen = isModalOpen(modal);
  _setAtlasInteriorMode(true);
  document.getElementById('atlas-modal-ttl').textContent = m.t || 'Interior';
  const amSub = document.getElementById('atlas-modal-sub');
  if (amSub) {
    const poi = _interiorPoiSummary(m.p || []);
    amSub.textContent = [m.pt, poi].filter(Boolean).join(' · ');
  }
  const amVars = document.getElementById('atlas-modal-vars');
  if (amVars) {
    const nh = _interiorNavHtml(zid);
    amVars.innerHTML = replaceUiEmojis(nh || '');
    amVars.hidden = !nh;
  }
  const key = document.getElementById('atlas-modal-key');
  if (key) { key.innerHTML = replaceUiEmojis(buildInteriorKeyHtml(zid)); key.scrollTop = 0; }
  const mb = document.getElementById('atlas-modal-body');
  mb.dataset.zid = String(zid);
  mb.dataset.interior = '1';
  mb.innerHTML = `<div class="atlas-stage-shell">${buildAtlasViewportHtml(zid)}</div>`;
  if (!wasOpen) modal.className = 'atlas-modal is-open';
  const lblBtn = document.getElementById('az-lbl-btn');
  if (lblBtn) lblBtn.classList.toggle('active', modal.classList.contains('show-labels') || _readMapLayers().labels);
  mb.scrollTop = 0; mb.scrollLeft = 0;
  requestAnimationFrame(() => {
    const availW = Math.max(240, mb.clientWidth - 40);
    const availH = Math.max(200, mb.clientHeight - 40);
    const aspect = (m.w && m.h) ? (m.w / m.h) : 1.0;
    const fitW = Math.min(availW, availH * aspect);
    const maxSharpW = m.w ? Math.max(m.w * 1.8, 420) : fitW;
    _azBaseW = Math.max(220, Math.round(Math.min(fitW, maxSharpW)));
    _azFitScale = 1.0;
    _applyAtlasZoom(1.0, 0.5, 0.5);
  });
}

function exitInteriorMap(zid) {
  const m = MAPS_META[String(zid)];
  closeAtlasZoom();
  if (m && m.pz) scrollToMapTarget('zone-' + m.pz);
}

function _flashJumpTarget(el) {
  if (!el) return;
  scrollToAnchor(el, { behavior: 'smooth', centerIfSmall: true, flashClass: 'tr-jump-hi' });
}

function scrollToMapTrainer(zid, tid) {
  const modal = document.getElementById('atlas-modal');
  const mbI = document.getElementById('atlas-modal-body');
  // Inside a building interior modal: stack the trainer dossier on top and keep the floor map open
  if (isModalOpen(modal) && mbI && mbI.dataset.interior === '1' && tid && typeof openTrainerModal === 'function' && getTrainers()[String(tid)]) {
    hideAtlasTip();
    openTrainerModal(String(tid));
    return;
  }
  if (isModalOpen(modal)) closeAtlasZoom();
  hideAtlasTip();
  if (tid && typeof openTrainerModal === 'function' && getTrainers()[String(tid)]) {
    openTrainerModal(String(tid));
    return;
  }
  const el = ensureTargetHydrated(`tr-z${zid}-${tid}`) || document.querySelector(`.rt-card[data-tid="${tid}"]`);
  if (el) _flashJumpTarget(el);
}

function scrollToMapBattleEvent(zid, pinIdx) {
  const modal = document.getElementById('atlas-modal');
  if (isModalOpen(modal)) closeAtlasZoom();
  hideAtlasTip();
  const m = MAPS_META[String(zid)];
  const p = m && m.p && m.p[pinIdx];
  if (!p) return;
  // Prefer a curated walkthrough anchor when the pin was wired at build time
  if (p.ea) {
    scrollToMapTarget(String(p.ea));
    return;
  }
  const raw = cleanPin(p.l || '');
  const who = raw.replace(/^.*battle:\s*/i, '').replace(/\//g, ' ').trim().toLowerCase();
  const stop = new Set(['worker','team','plasma','grunt','boss','trainer','event','pokémon','pokemon','motorcyclist','musician','cameo','kalos','trio','multi','battle','classroom']);
  const tokens = who.split(/\s+/).filter(w => w.length >= 3 && !stop.has(w));
  // Interior modals have no #zone-{zid} spread — search the parent overworld zone / whole chapter
  const parentZ = m && m.pz ? Number(m.pz) : 0;
  const zoneEl = document.getElementById('zone-' + zid)
    || (parentZ ? document.getElementById('zone-' + parentZ) : null);
  const ch = (zoneEl && zoneEl.closest('section.chapter'))
    || document.getElementById('ch-1')
    || document.querySelector('section.chapter');
  const scope = ch || zoneEl || document;
  const cands = [...scope.querySelectorAll('.mb-card, .rt-card, .boss-spread, .sd-card, .ev-beat-card')];
  let target = null;
  if (tokens.length) {
    target = cands.find(c => tokens.every(t => c.textContent.toLowerCase().includes(t)))
          || cands.find(c => tokens.some(t => c.textContent.toLowerCase().includes(t)));
  }
  if (!target && zoneEl) target = zoneEl.querySelector('.mb-card, .rs-tr-wrap, .sd-card');
  if (target) _flashJumpTarget(target);
}

function scrollToMapTarget(targetId) {
  const modal = document.getElementById('atlas-modal');
  if (isModalOpen(modal)) closeAtlasZoom();
  hideAtlasTip();
  const isBlock = targetId.startsWith('zone-') || targetId.startsWith('ch-') || targetId.startsWith('app-') || targetId.startsWith('boss-') || targetId.startsWith('enc-card-') || targetId.startsWith('gift-') || targetId === 'join-avenue';
  scrollToAnchor(targetId, { behavior: 'smooth', centerIfSmall: !isBlock, flashClass: 'warp-jump-hi', updateHash: true });
}

function scrollToMapZone(tzid) {
  scrollToMapTarget('zone-' + tzid);
}
// Native <dialog> handles Escape dismissal & top-layer focus trapping automatically!

// 4-Season Tabs on Encounter Cards (hydrates inactive season <template> on demand!)
function switchSeason(btn, panelId) {
  const card = btn.closest('.area-card');
  card.querySelectorAll('.st-btn').forEach(b => b.classList.remove('active'));
  card.querySelectorAll('.st-panel').forEach(p => p.classList.remove('active'));
  btn.classList.add('active');
  const target = document.getElementById(panelId);
  if (target) {
    const tpl = target.querySelector(':scope > template.st-tpl');
    if (tpl) {
      target.appendChild(tpl.content.cloneNode(true));
      tpl.remove();
      hydrateImgsNow(target);
      _syncTrkRoot(target);
    }
    target.classList.add('active');
  }
}
const _SEASON_KEYS = ['spring', 'summer', 'autumn', 'winter'];
let _guideSeason = null;
function applyGuideSeason(root) {
  if (_guideSeason == null || _guideSeason < 0 || _guideSeason > 3) return;
  const scope = root || document;
  const sStr = String(_guideSeason);
  const sKey = _SEASON_KEYS[_guideSeason];
  scope.querySelectorAll(`.area-card.area-seasonal .st-btn[data-season="${sStr}"]`).forEach(btn => {
    if (!btn.classList.contains('active') && btn.dataset.panel) {
      switchSeason(btn, btn.dataset.panel);
    }
  });
  scope.querySelectorAll(`.var-switcher .lvar-btn[data-season-key="${sKey}"]`).forEach(btn => {
    if (!btn.classList.contains('active')) {
      const m = (btn.getAttribute('onclick') || '').match(/switchLocalVar\(this,'([^']+)'\)/);
      if (m && typeof switchLocalVar === 'function') switchLocalVar(btn, m[1]);
    }
  });
}
window.setGuideSeason = function(seasonIdx, opts) {
  const s = Number(seasonIdx);
  if (!Number.isFinite(s) || s < 0 || s > 3) return false;
  const changed = _guideSeason !== s;
  _guideSeason = s;
  appState.season = s;
  document.documentElement.dataset.season = String(s);
  applyGuideSeason(document);
  const zSel = document.getElementById('zrec-season');
  if (zSel && zSel.value !== String(s)) {
    zSel.value = String(s);
    if (typeof pfRenderZoneRecs === 'function') pfRenderZoneRecs();
  }
  return changed;
};

// Route Trainers Filter
function filterRT(el) {
  const box = el.closest('.rt-details');
  const q = (box.querySelector('.rt-search').value || '').trim().toLowerCase();
  const fmt = box.querySelector('.rt-fmt-sel').value;
  box.querySelectorAll('.rt-card').forEach(c => {
    const okQ = !q || c.dataset.q.includes(q);
    const okF = !fmt || c.dataset.fmt === fmt;
    c.style.display = (okQ && okF) ? '' : 'none';
  });
}

// Generic Table Search Filter
function filterTable(inp, tblId) {
  const q = (inp.value || '').trim().toLowerCase();
  const rows = document.querySelectorAll('#' + tblId + ' tbody tr');
  rows.forEach(r => {
    r.style.display = (!q || (r.dataset.q || r.textContent.toLowerCase()).includes(q)) ? '' : 'none';
  });
}

// Appendix C PokéMarts & Shops Category + Search Filter (with item match highlighting)
let MART_CAT = 'all';
function setMartCat(btn, cat) {
  MART_CAT = cat;
  btn.parentElement.querySelectorAll('[data-mcat]').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  filterMarts();
}
function filterMarts() {
  const q = ((document.getElementById('mart-q') || {}).value || '').trim().toLowerCase();
  const hiItem = q.length >= 2;
  document.querySelectorAll('#mart-grid .mart-dir-card').forEach(r => {
    const okC = MART_CAT === 'all' || r.dataset.mcat === MART_CAT;
    const okQ = !q || (r.dataset.q || r.textContent.toLowerCase()).includes(q);
    const show = okC && okQ;
    r.style.display = show ? '' : 'none';
    if (show) {
      r.querySelectorAll('.mart-dir-item').forEach(it => {
        const hit = hiItem && (it.dataset.iq || '').includes(q);
        it.classList.toggle('is-match', hit);
      });
    }
  });
}

// Appendix D Complete Moves Directory Category + Search Filter
let MV_CAT = 'all';
function setMoveCat(btn, cat) {
  MV_CAT = cat;
  btn.parentElement.querySelectorAll('[data-mvcat]').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  filterMoves();
}
function filterMoves() {
  const q = ((document.getElementById('mv-q') || {}).value || '').trim().toLowerCase();
  document.querySelectorAll('#mv-tbl tbody tr').forEach(r => {
    const okC = MV_CAT === 'all' || r.dataset.mcat === MV_CAT;
    const okQ = !q || (r.dataset.q || r.textContent.toLowerCase()).includes(q);
    r.style.display = (okC && okQ) ? '' : 'none';
  });
}

// Appendix E Legendaries & Gifts Category + Search Filter
let LEG_CAT = 'all';
function setLegendCat(btn, cat) {
  LEG_CAT = cat;
  btn.parentElement.querySelectorAll('[data-lcat]').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  filterLegends();
}
function filterLegends() {
  const q = ((document.getElementById('leg-q') || {}).value || '').trim().toLowerCase();
  document.querySelectorAll('#leg-grid .dex-card, #leg-grid .leg-card').forEach(r => {
    const okC = LEG_CAT === 'all' || r.dataset.cat === LEG_CAT;
    const okQ = !q || (r.dataset.q || r.textContent.toLowerCase()).includes(q);
    r.style.display = (okC && okQ) ? '' : 'none';
  });
}

let TR_CAT = 'all';
function setTradeCat(btn, cat) {
  TR_CAT = cat;
  btn.parentElement.querySelectorAll('[data-tcat]').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  filterTrades();
}
function filterTrades() {
  const q = ((document.getElementById('tr-q') || {}).value || '').trim().toLowerCase();
  document.querySelectorAll('#tr-grid .trc-card').forEach(r => {
    const okC = TR_CAT === 'all' || r.dataset.tcat === TR_CAT;
    const okQ = !q || (r.dataset.q || r.textContent.toLowerCase()).includes(q);
    r.style.display = (okC && okQ) ? '' : 'none';
  });
}
let KI_CAT = 'all';
function setKeyItemCat(btn, cat) {
  KI_CAT = cat;
  btn.parentElement.querySelectorAll('[data-kcat]').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  filterKeyItems();
}
function filterKeyItems() {
  const q = ((document.getElementById('ki-q') || {}).value || '').trim().toLowerCase();
  document.querySelectorAll('#ki-grid .ki-card').forEach(r => {
    const okC = KI_CAT === 'all' || r.dataset.kcat === KI_CAT;
    const okQ = !q || (r.dataset.q || r.textContent.toLowerCase()).includes(q);
    r.style.display = (okC && okQ) ? '' : 'none';
  });
}

// Interactive 18x18 Type Chart Highlighter
function initTypeChart() {
  const tbl = document.getElementById('type-chart');
  if (!tbl || tbl.dataset.tcBound) return;
  tbl.dataset.tcBound = '1';
  let active = null;
  tbl.addEventListener('click', e => {
    const th = e.target.closest('th.tc-row, th.tc-col');
    if (!th) return;
    const isRow = th.classList.contains('tc-row');
    const ti = th.dataset.ti;
    const key = (isRow ? 'r' : 'c') + ti;
    tbl.querySelectorAll('.tc-hi').forEach(x => x.classList.remove('tc-hi'));
    if (active === key) { active = null; return; }
    active = key;
    th.classList.add('tc-hi');
    tbl.querySelectorAll(isRow ? `td[data-a="${ti}"]` : `td[data-d="${ti}"]`).forEach(td => td.classList.add('tc-hi'));
  });
}
initTypeChart();


function sbarColor(v) {
  if (v >= 120) return '#059669';
  if (v >= 95) return '#16a34a';
  if (v >= 75) return '#ca8a04';
  if (v >= 55) return '#ea580c';
  return '#dc2626';
}

const EGG_GROUPS = ['—','Monster','Water 1','Bug','Flying','Field','Fairy','Grass','Human-Like','Water 3','Mineral','Amorphous','Water 2','Ditto','Dragon','Undiscovered'];
const EXP_GROUPS = ['Medium Fast (1,000,000)','Erratic (600,000)','Fluctuating (1,640,000)','Medium Slow (1,059,860)','Fast (800,000)','Slow (1,250,000)'];
const DEF_AB_NOTES = {
  levitate: 'Levitate grants Ground immunity (0×).',
  flashfire: 'Flash Fire grants Fire immunity (0×) and boosts Fire moves.',
  waterabsorb: 'Water Absorb grants Water immunity (0×) and restores 25% HP.',
  stormdrain: 'Storm Drain grants Water immunity (0×) and boosts Sp. Atk.',
  dryskin: 'Dry Skin grants Water immunity (0×) but makes Fire 1.25× stronger.',
  voltabsorb: 'Volt Absorb grants Electric immunity (0×) and restores 25% HP.',
  lightningrod: 'Lightning Rod grants Electric immunity (0×) and boosts Sp. Atk.',
  motordrive: 'Motor Drive grants Electric immunity (0×) and boosts Speed.',
  sapsipper: 'Sap Sipper grants Grass immunity (0×) and boosts Attack.',
  eartheater: 'Earth Eater grants Ground immunity (0×) and restores 25% HP.',
  wellbakedbody: 'Well-Baked Body grants Fire immunity (0×) and sharply boosts Defense.',
  thickfat: 'Thick Fat halves Fire and Ice damage taken.',
  heatproof: 'Heatproof halves Fire damage taken.',
  waterbubble: 'Water Bubble halves Fire damage taken and doubles Water power.',
  purifyingsalt: 'Purifying Salt halves Ghost damage taken and blocks status.',
  filter: 'Filter reduces super-effective damage taken by 25%.',
  solidrock: 'Solid Rock reduces super-effective damage taken by 25%.',
  prismarmor: 'Prism Armor reduces super-effective damage taken by 25%.',
  fluffy: 'Fluffy halves contact damage but doubles Fire damage taken.',
  wonderguard: 'Wonder Guard blocks all non-super-effective direct attacks.',
};

function calcStatRange(base, lv, isHp) {
  if (isHp) {
    if (base === 1) return [1, 1];
    const mn = Math.floor((2 * base * lv) / 100) + lv + 10;
    const mx = Math.floor(((2 * base + 31 + 63) * lv) / 100) + lv + 10;
    return [mn, mx];
  }
  const mn = Math.floor((Math.floor((2 * base * lv) / 100) + 5) * 0.9);
  const mx = Math.floor((Math.floor(((2 * base + 31 + 63) * lv) / 100) + 5) * 1.1);
  return [mn, mx];
}

function calcGiftStatRange(base, lv, isHp, perfectIvs) {
  const minIv = perfectIvs ? 31 : 0;
  const maxIv = 31;
  if (isHp) {
    if (base === 1) return [1, 1];
    const mn = Math.floor(((2 * base + minIv) * lv) / 100) + lv + 10;
    const mx = Math.floor(((2 * base + maxIv) * lv) / 100) + lv + 10;
    return [mn, mx];
  }
  const mn = Math.floor((Math.floor(((2 * base + minIv) * lv) / 100) + 5) * 0.9);
  const mx = Math.floor((Math.floor(((2 * base + maxIv) * lv) / 100) + 5) * 1.1);
  return [mn, mx];
}

function formatGenderHtml(gr) {
  if (gr === 255) return '<div class="bp-val bp-muted">Genderless</div><div class="bp-sub">Unknown gender</div>';
  if (gr === 0) return '<div class="bp-val" style="color:#1d4ed8">100% ♂ Male</div><div class="gen-bar-wrap"><div class="gen-bar"><div class="gen-m" style="width:100%"></div></div></div>';
  if (gr === 254) return '<div class="bp-val" style="color:#db2777">100% ♀ Female</div><div class="gen-bar-wrap"><div class="gen-bar"><div class="gen-f" style="width:100%"></div></div></div>';
  const fPct = Math.round((gr / 254) * 1000) / 10;
  const mPct = Math.round((100 - fPct) * 10) / 10;
  return `<div class="bp-val"><span style="color:#1d4ed8">${mPct}% ♂</span> / <span style="color:#db2777">${fPct}% ♀</span></div>` +
         `<div class="gen-bar-wrap"><div class="gen-bar"><div class="gen-m" style="width:${mPct}%"></div><div class="gen-f" style="width:${fPct}%"></div></div></div>`;
}

function renderEvoNodeHtml(pidx, curI, edge, showBase) {
  const mon = DEX_BY_I[pidx];
  if (!mon) return '';
  const spr = (false ? (getShinyImg(mon.s) || MON_IMG[mon.s]) : MON_IMG[mon.s]) || 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
  const curCls = pidx === curI ? ' evo-cur' : '';
  const megaCls = mon.m ? ' evo-mega' : '';
  const numTag = mon.m ? 'MEGA' : ('#' + String(mon.d).padStart(3, '0'));
  let reqHtml = '';
  if (edge) {
    const [, cond, ik, isMega] = edge;
    const whData = getWildHeldSync();
    let effIk = ik || '';
    if (!effIk && whData && whData.evoItems) {
      const normCond = String(cond || '').toLowerCase().replace(/[^a-z0-9]/g, '');
      for (const ek of Object.keys(whData.evoItems)) {
        if (normCond.includes(ek)) { effIk = ek; break; }
      }
    }
    const evoHint = effIk && whData?.evoItems?.[effIk] ? whData.evoItems[effIk][1] : '';
    const ic = (effIk && ITEM_ICONS[effIk]) ? `<img src="${ITEM_ICONS[effIk]}" alt="">` : (isMega ? '<span>◆</span>' : '');
    const reqCls = isMega ? 'evo-req mega-req' : 'evo-req';
    const itemAttr = (effIk && ITEMS_DB[effIk])
      ? ` class="${reqCls} clk-inline" data-item-link="${esc(effIk)}" title="Click for item location &amp; price: ${esc(cond)}${evoHint ? ' · ' + esc(evoHint) : ''}"`
      : ` class="${reqCls}" title="${esc(cond)}${evoHint ? ' · Where to find: ' + esc(evoHint) : ''}"`;
    reqHtml = `<div${itemAttr}>${ic}<span class="evo-req-txt">${esc(cond)}</span></div>`;
  } else if (showBase) {
    reqHtml = `<div class="evo-req evo-req-base">BASE</div>`;
  }
  return `<div class="evo-node${curCls}${megaCls}" data-dex="${mon.i}" title="Click to view ${esc(mon.n)}">` +
    reqHtml +
    `<div class="evo-body">` +
    `<img class="evo-spr" src="${spr}" alt="${esc(mon.n)}">` +
    `<div class="evo-info">` +
    `<div class="evo-meta-row"><span class="evo-num">${numTag}</span><span class="evo-bst">BST ${mon.st[6]}</span></div>` +
    `<div class="evo-nm">${esc(mon.n)}</div>` +
    `<div class="evo-types">${mon.t.map(ti => `<img class="t-img-sm" src="${TYPE_IMG[ti]}" alt="${TYPES[ti]}" title="${TYPES[ti]}">`).join('')}</div>` +
    `</div></div></div>`;
}

function renderEvoConnHtml(edge) {
  const isMega = edge && edge[3];
  return `<div class="evo-conn${isMega ? ' mega-conn' : ''}" aria-hidden="true">→</div>`;
}

function renderEvoSubtree(pidx, curI, visited, inEdge) {
  if (visited.has(pidx) || !DEX_BY_I[pidx]) return '';
  visited.add(pidx);
  const nodeHtml = renderEvoNodeHtml(pidx, curI, inEdge || null, !inEdge);
  const edges = (EVO_EDGES[String(pidx)] || []).filter(e => DEX_BY_I[e[0]] && !visited.has(e[0]));
  if (!edges.length) return nodeHtml;
  if (edges.length === 1) {
    return nodeHtml + renderEvoConnHtml(edges[0]) + renderEvoSubtree(edges[0][0], curI, visited, edges[0]);
  }
  const allLeaf = edges.every(e => !((EVO_EDGES[String(e[0])] || []).some(ce => DEX_BY_I[ce[0]] && !visited.has(ce[0]))));
  const isWide = edges.length >= 4 && allLeaf;
  const wideCls = isWide ? ' wide' : '';
  const leadConn = isWide ? renderEvoConnHtml(edges[0]) : '';
  const branchRows = edges.map(e => `<div class="evo-branch-row">${renderEvoConnHtml(e)}${renderEvoSubtree(e[0], curI, new Set(visited), e)}</div>`).join('');
  return nodeHtml + leadConn + `<div class="evo-branches${wideCls}">${branchRows}</div>`;
}

function _hasEvoFamily(pidx) {
  const roots = new Set();
  const seenUp = new Set();
  const stack = [pidx];
  while (stack.length) {
    const cur = stack.pop();
    if (seenUp.has(cur)) continue;
    seenUp.add(cur);
    const pars = (EVO_PARENTS[cur] || []).filter(x => DEX_BY_I[x]);
    if (!pars.length) roots.add(cur);
    else pars.forEach(pr => stack.push(pr));
  }
  return Array.from(roots).some(r => (EVO_EDGES[String(r)] || []).length > 0);
}

function _shortDexFormLabel(fullNm, baseNm) {
  if (!fullNm) return '';
  if (fullNm === baseNm) return 'Base';
  if (baseNm && fullNm.startsWith(baseNm + ' ')) {
    let rest = fullNm.slice(baseNm.length + 1).trim();
    if (rest.startsWith('(') && rest.endsWith(')')) rest = rest.slice(1, -1).trim();
    return rest || fullNm;
  }
  if (baseNm && fullNm.startsWith('Mega ' + baseNm)) {
    const tail = fullNm.slice(('Mega ' + baseNm).length).trim();
    return tail ? ('Mega ' + tail) : 'Mega';
  }
  if (baseNm && fullNm.endsWith(' ' + baseNm)) {
    const pre = fullNm.slice(0, fullNm.length - baseNm.length - 1).trim();
    if (pre) return pre;
  }
  return fullNm;
}

function renderDexNavBars(p, tm) {
  return '';
}

function renderEvoChain(pidx) {
  // Walk up EVO_PARENTS to find root ancestor(s) of this evolutionary line
  const roots = new Set();
  const seenUp = new Set();
  const stack = [pidx];
  while (stack.length) {
    const cur = stack.pop();
    if (seenUp.has(cur)) continue;
    seenUp.add(cur);
    const pars = (EVO_PARENTS[cur] || []).filter(x => DEX_BY_I[x]);
    if (!pars.length) roots.add(cur);
    else pars.forEach(pr => stack.push(pr));
  }
  const hasAnyEdge = Array.from(roots).some(r => (EVO_EDGES[String(r)] || []).length > 0);
  if (!hasAnyEdge) {
    return `<div class="evo-sec dex-full">` +
      `<div class="evo-sec-hdr"><span>🧬 Evolution Chain</span><span style="font-size:10.5px;color:#64748b;font-weight:700">Single-stage Pokémon — does not evolve</span></div>` +
      `<div class="evo-tree">${renderEvoNodeHtml(pidx, pidx, null, false)}</div></div>`;
  }
  const treesHtml = `<div class="evo-roots">` + Array.from(roots).map(r => `<div class="evo-tree">${renderEvoSubtree(r, pidx, new Set(), null)}</div>`).join('') + `</div>`;
  return `<div class="evo-sec dex-full">` +
    `<div class="evo-sec-hdr"><span>🧬 Evolution Chain</span><span style="font-size:10.5px;color:#475569;font-weight:700">Click any Pokémon or Evolution Item for full details</span></div>` +
    `<div class="sc-shell sc-shell-flush evo-scroll-shell"><div class="evo-scroll sc-mask-x">${treesHtml}</div></div></div>`;
}

function renderTypeDefTable(p) {
  const g4 = [], g2 = [], gh = [], gq = [], g0 = [];
  for (let atk = 0; atk < TYPES.length; atk++) {
    let mult = 1;
    for (const def of p.t) mult *= TYPE_EFF[atk][def];
    if (mult === 0) g0.push(atk);
    else if (mult >= 4) g4.push(atk);
    else if (mult >= 2) g2.push(atk);
    else if (mult <= 0.25) gq.push(atk);
    else if (mult < 1) gh.push(atk);
  }
  const tSm = (ti) => `<img class="t-img-sm" src="${TYPE_IMG[ti]}" alt="${TYPES[ti]}" title="${TYPES[ti]}" decoding="sync">`;
  const row = (lbl, tip, cls, arr) => arr.length
    ? `<div class="bp-eff-row"><span class="bp-eff-tag ${cls}" title="${tip}">${lbl}</span><div class="bp-eff-chips">${arr.map(tSm).join('')}</div></div>`
    : '';
  const weakRows = row('4×', 'Quadruple damage taken', 'bp-eff-4x', g4) + row('2×', 'Double damage taken', 'bp-eff-2x', g2);
  const resRows = row('½×', 'Half damage taken', 'bp-eff-half', gh) + row('¼×', 'Quarter damage taken', 'bp-eff-qtr', gq) + row('0×', 'Immune — no damage taken', 'bp-eff-0x', g0);
  const weakHtml = `<div class="bp-eff-col-hdr is-weak">Weaknesses</div>` + (weakRows || '<div class="bp-eff-none">None</div>');
  const resHtml = `<div class="bp-eff-col-hdr is-res">Resistances &amp; Immunities</div>` + (resRows || '<div class="bp-eff-none">None</div>');
  const abNotes = [];
  (p.ab || []).forEach(a => {
    if (!a || a === '--') return;
    const ak = a.toLowerCase().replace(/[^a-z0-9]/g, '');
    if (DEF_AB_NOTES[ak] && !abNotes.includes(DEF_AB_NOTES[ak])) abNotes.push(DEF_AB_NOTES[ak]);
  });
  const abBox = abNotes.length ? `<div class="bp-eff-ab">⚡ <span><b>Ability:</b> ${abNotes.map(esc).join(' · ')}</span></div>` : '';
  return `<div class="bp-eff-box"><div class="bp-eff-grid">` +
    `<div class="bp-eff-col">${weakHtml}</div>` +
    `<div class="bp-eff-col">${resHtml}</div>` +
    `</div>${abBox}</div>`;
}

function renderDexSheet(p, tm, activeTab) {
  const snames = ['HP','Atk','Def','SpA','SpD','Spe'];
  const isGift = Boolean(tm && tm.kind === 'gift');
  const isStatic = Boolean(tm && tm.kind === 'static');
  const isEncounterMon = isGift || isStatic;
  const isFixedTm = Boolean(tm && !isEncounterMon && Array.isArray(tm.st));
  const evTot = isFixedTm ? (tm.ev || []).reduce((a, b) => a + b, 0) : 0;
  const statRows = snames.map((sn, i) => {
    const v = (tm && Array.isArray(tm.bs)) ? tm.bs[i] : p.st[i];
    const pct = Math.min(100, Math.round(v / 180 * 100));
    if (isFixedTm) {
      const nCls = i === tm.pi ? ' st-plus' : (i === tm.mi ? ' st-minus' : '');
      const nArr = i === tm.pi ? '▲' : (i === tm.mi ? '▼' : '');
      const ivEv = tm.ev[i] > 0 ? `<b>${tm.ev[i]}&nbsp;EV</b> · ${tm.iv[i]}&nbsp;IV` : `${tm.iv[i]}&nbsp;IV`;
      return `<tr><td><b>${sn}</b></td><td class="num"><b>${v}</b></td>` +
        `<td style="width:38%"><div class="sbar-track"><div class="sbar-fill" style="width:${pct}%;background:${sbarColor(v)}"></div></div></td>` +
        `<td class="num st-act${nCls}">${tm.st[i]}${nArr}</td><td class="num st-ivev">${ivEv}</td></tr>`;
    }
    if (isEncounterMon) {
      const [mLv, xLv] = calcGiftStatRange(v, tm.lv || 1, i === 0, Boolean(tm.perfectIvs));
      const lvTxt = mLv === xLv ? String(mLv) : `${mLv}–${xLv}`;
      const [m100, x100] = calcStatRange(v, 100, i === 0);
      return `<tr><td><b>${sn}</b></td><td class="num"><b>${v}</b></td>` +
        `<td style="width:42%"><div class="sbar-track"><div class="sbar-fill" style="width:${pct}%;background:${sbarColor(v)}"></div></div></td>` +
        `<td class="num st-act">${lvTxt}</td><td class="num">${m100}–${x100}</td></tr>`;
    }
    const [m50, x50] = calcStatRange(v, 50, i === 0);
    const [m100, x100] = calcStatRange(v, 100, i === 0);
    return `<tr><td><b>${sn}</b></td><td class="num"><b>${v}</b></td>` +
      `<td style="width:42%"><div class="sbar-track"><div class="sbar-fill" style="width:${pct}%;background:${sbarColor(v)}"></div></div></td>` +
      `<td class="num">${m50}–${x50}</td><td class="num">${m100}–${x100}</td></tr>`;
  }).join('');
  const statThead = isFixedTm
    ? `<tr><th>Stat</th><th class="num">Base</th><th>Distribution</th><th class="num">Lv&nbsp;${tm.lv}</th><th class="num">EV / IV</th></tr>`
    : isEncounterMon
      ? `<tr><th>Stat</th><th class="num">Base</th><th>Distribution</th><th class="num">Lv&nbsp;${tm.lv || 1}</th><th class="num">Lv 100</th></tr>`
      : `<tr><th>Stat</th><th class="num">Base</th><th>Distribution</th><th class="num">Lv 50</th><th class="num">Lv 100</th></tr>`;
  const statTotSub = isFixedTm
    ? `${tm.mg ? 'Mega Form · ' : ''}${esc(tm.nat)} Nature · ${evTot}&nbsp;EVs · IVs ${tm.iv.join('/')}`
    : isGift
      ? `Lv ${tm.lv || 1} Gift · ${tm.perfectIvs ? '6×31 IV' : '0–31 IV'} · 0 EV · Random Nature (−/+10%)`
      : isStatic
        ? `Lv ${tm.lv || '?'} encounter · 0–31 IV · 0 EV · Random Nature (−/+10%)`
        : `Min: 0 IV / 0 EV / −Nature · Max: 31 IV / 252 EV / +Nature`;
  const bstVal = (tm && Array.isArray(tm.bs)) ? tm.bs.reduce((a, b) => a + b, 0) : p.st[6];
  const bstDelta = p.st[6] - p.ob;
  const bstStr = (!tm && bstDelta !== 0) ? `${p.ob} → <b>${p.st[6]}</b> <span style="color:${bstDelta > 0 ? '#15803d' : '#dc2626'}">(${bstDelta > 0 ? '+' : ''}${bstDelta})</span>` : `<b>${bstVal}</b>`;
  const tSm = (ti) => `<img class="t-img-sm" src="${TYPE_IMG[ti]}" alt="${TYPES[ti]}" title="${TYPES[ti]}">`;
  const retypePill = p.r ? `<span class="dex-retype-inline" title="Updated typing in Redux — originally ${p.ot.map(ti => TYPES[ti]).join(' / ')}">✨ Was ${p.ot.map(tSm).join('')}</span>` : '';

  // Biology / Training / Breeding Infobox (Always pinned on Modal Footer!)
  const bi = p.bi || [0,0,0,0,70,0,127,20,0,0,'None',[]];
  const [ht, wt, cr, bx, fr, xg, gr, ec, eg1, eg2, evy, witems] = bi;
  const eggStr = eg1 === eg2 ? (EGG_GROUPS[eg1] || '—') : `${EGG_GROUPS[eg1] || '—'} / ${EGG_GROUPS[eg2] || '—'}`;
  const wildItHtml = (witems && witems.length)
    ? `<div class="bp-wild-list">` + witems.map(([wnm, wpct, wik]) => {
        const ic = ITEM_ICONS[wik] ? `<img src="${ITEM_ICONS[wik]}" style="width:15px;height:15px;image-rendering:pixelated;flex-shrink:0">` : '';
        return `<span class="bp-wild-it clk-inline" data-item-link="${esc(wik)}">${ic}<span>${esc(wnm)}</span> <span class="bp-sub">(${wpct})</span></span>`;
      }).join('') + `</div>` + (witems.length === 1 ? '<div class="bp-sub">Wild encounter drop</div>' : '')
    : '<div class="bp-val bp-muted">None</div><div class="bp-sub">No wild drops</div>';
  const catchPct = cr > 0 ? Math.min(100, Math.round((cr / 765) * 1000) / 10) : 0;
  const infoboxHtml = `<div class="bp-infobox">` +
    `<div class="bp-cell"><div class="bp-lbl">Biology</div><div class="bp-val">${(ht / 10).toFixed(1)} m · ${(wt / 10).toFixed(1)} kg</div><div class="bp-sub">${esc(p.ct || 'Pokémon')}</div></div>` +
    `<div class="bp-cell"><div class="bp-lbl">Catch Rate &amp; EXP</div><div class="bp-val" title="Catch Rate ${cr} (~${catchPct}% with a Poké Ball at full HP)">Rate ${cr} <span class="bp-sub">(~${catchPct}% <span class="bp-ball-pre">Poké </span>Ball)</span></div><div class="bp-sub">EXP <b>${bx}</b> · Friendship <b>${fr}</b></div></div>` +
    `<div class="bp-cell"><div class="bp-lbl">Training &amp; Growth</div><div class="bp-val">EV: ${esc(evy)}</div><div class="bp-sub">${esc(EXP_GROUPS[xg] || 'Medium Fast')}</div></div>` +
    `<div class="bp-cell"><div class="bp-lbl">Gender Ratio</div>${formatGenderHtml(gr)}</div>` +
    `<div class="bp-cell"><div class="bp-lbl">Breeding</div><div class="bp-val">${esc(eggStr)}</div><div class="bp-sub">${ec} Cycles (~${(ec * 256).toLocaleString()} steps)</div></div>` +
    `<div class="bp-cell"><div class="bp-lbl">Wild Held Items</div>${wildItHtml}</div>` +
    `</div>`;

  // Obtainability (clickable chips inside 📍 Find tab)
  let locHtml = '';
  const fmtLocChip = (raw) => {
    const full = String(raw || '').trim();
    const segs = full.split('||');
    const s = (segs[0] || '').trim();
    let tip = '';
    let anc = '';
    for (let i = 1; i < segs.length; i++) {
      const sg = (segs[i] || '').trim();
      if (sg.startsWith('#')) anc = sg.slice(1);
      else if (sg) tip = sg;
    }
    if (anc) anc = resolveDexSpecialAnchor(anc, s, tip);
    const tipTxt = tip || s;
    const tipAttr = tipTxt ? ` title="${esc(tipTxt)}${anc ? ' · Click to jump to guide' : ''}"` : '';
    const jumpAttr = anc ? ` data-guide-jump="${esc(anc)}"` : '';
    const linkCls = anc ? ' gm-loc-link' : '';
    const isSpec = /^[⭐🎁🤝🟣💎⚡✨🌿🥚🌌🧬👑☄️🌺🪞⚔️🎵🏺☀️🌙🛡️🎭🌟]/.test(s) || /^(?:Static|Gift|Trade|Grotto|Hidden Grotto|Starter|Boss)/i.test(s);
    const parts = s.split(/\s+[—–]\s+/);
    if (parts.length >= 2) {
      return `<span class="gm-loc-chip${isSpec ? ' gm-loc-special' : ''}${linkCls}"${jumpAttr}${tipAttr}><b>${esc(parts[0])}</b> <span class="gm-loc-meta">${esc(parts.slice(1).join(' · '))}</span></span>`;
    }
    const m = !isSpec && s.match(/^(.*?)\s*\(((?:GRASS|DARK GRASS|SHIMMER|SURF|RIPPLE SURF|SUPER ROD|RIPPLE ROD|FISHING|CAVE|DUST|SHADOW|BRIDGE|HEADBUTT)[^)]*)\)$/i);
    if (m) {
      return `<span class="gm-loc-chip${linkCls}"${jumpAttr}${tipAttr}><b>${esc(m[1])}</b> <span class="gm-loc-meta">${esc(m[2])}</span></span>`;
    }
    return `<span class="gm-loc-chip${isSpec ? ' gm-loc-special' : ''}${linkCls}"${jumpAttr}${tipAttr}>${esc(s)}</span>`;
  };
  if (p.lc.length) {
    locHtml = `<div class="gm-chip-wrap">${p.lc.map(fmtLocChip).join('')}</div>`;
  } else {
    const pars = (EVO_PARENTS[p.i] || []).map(pi => DEX_BY_I[pi]).filter(Boolean);
    if (pars.length) {
      locHtml = `<div style="font-size:12px;color:#334155">Evolve from: ${pars.map(pr => `<span class="clk-inline" data-dex="${pr.i}" style="color:#1d4ed8;font-weight:800">${esc(pr.n)}</span>`).join(' / ')}</div>`;
    } else {
      locHtml = '<div style="font-size:11.5px;color:#64748b">Special event, gift, or Mega form—see Evolution Chain &amp; Chapter Guide.</div>';
    }
  }

  // Notable Trainer Appearances (compact shortened chips inside 📍 Find tab)
  const _shortTrName = (s) => {
    let x = String(s || '').trim();
    x = x.replace(/\s*\([^)]*\)/g, '').replace(/\s*[—–-]\s+.*$/, '').trim();
    return x.length > 24 ? (x.slice(0, 22).trim() + '…') : x;
  };
  const _shortTrLoc = (s) => {
    let x = String(s || '').trim();
    x = x.replace(/\s*\([^)]*\)/g, '').replace(/\s*[—–]\s+.*$/, '').replace(/\s*·\s*Sub-Area\s*\/\s*Interior/i, '').trim();
    const parts = x.split(/\s*·\s*/);
    x = parts[0] || x;
    return x.length > 22 ? (x.slice(0, 20).trim() + '…') : x;
  };
  // A trainer fielding Mega Scizor still fields Scizor: fold Mega-form appearances into the base species' list
  const _bossByPidx = getBossByPidx();
  const _megaIds = new Set((EVO_EDGES[String(p.i)] || []).filter(e => e[3] && DEX_BY_I[e[0]]).map(e => e[0]));
  const trApps = [...(_bossByPidx[p.i] || []), ..._megaIds.size ? [..._megaIds].flatMap(mi => _bossByPidx[mi] || []) : []]
    .sort((a, b) => (b[6] || 0) - (a[6] || 0) || a[3] - b[3])
    .slice(0, 24);
  const _megaTmks = new Set(_megaIds.size ? [..._megaIds].flatMap(mi => (_bossByPidx[mi] || []).map(a => a[0])) : []);
  const trAppHtml = trApps.length
    ? `<div class="dex-find-sec"><div class="bp-sec-hdr"><span>⚔ Notable Trainer Appearances (${trApps.length})</span><span style="font-size:10px;color:#64748b">Click trainer for full team</span></div>` +
      `<div class="gm-chip-wrap">${trApps.map(([tmk, tid, trn, lv, loc, sprIdx]) => {
        const sImg = (sprIdx >= 0 && TR_SPR_IMG[String(sprIdx)]) ? `<img src="${TR_SPR_IMG[String(sprIdx)]}" width="22" height="22" alt="">` : '';
        const sNm = _shortTrName(trn);
        const sLoc = _shortTrLoc(loc);
        const locBit = sLoc ? ` <span class="gm-tr-chip-loc">· ${esc(sLoc)}</span>` : '';
        const fullTip = `${trn} (Lv ${lv})${loc ? ' · ' + loc : ''} — Click for full team`;
        const megaBit = _megaTmks.has(tmk) ? ' <span class="gm-tr-chip-mega" title="Mega Evolves in battle">Mega</span>' : '';
        return `<span class="gm-mon-chip gm-tr-chip" data-trainer-link="${tid}" data-tr-hi="${esc(tmk)}" title="${esc(fullTip)}">${sImg}<b>${esc(sNm)}</b> <span class="gm-tr-chip-lv">Lv&nbsp;${lv}</span>${megaBit}${locBit}</span>`;
      }).join('')}</div></div>`
    : '';

  // Active 4-move loadout (integrated seamlessly as first tab when opened from a trainer battle or Mystery Gift!)
  let actMoveRows = '';
  let tmLoadoutHtml = '';
  const hasActMvs = Boolean(tm && (tm.mvs || []).length);
  if (tm) {
    const abKey = (tm.ab || '').toLowerCase().replace(/[^a-z0-9]/g, '');
    const abRec = ABILITIES_DB[abKey];
    const itKey = tm.itKey || (tm.it || '').toLowerCase().replace(/[^a-z0-9]/g, '');
    const itRec = ITEMS_DB[itKey];
    const itIc = ITEM_ICONS[itKey] ? `<img src="${ITEM_ICONS[itKey]}" style="width:16px;height:16px;image-rendering:pixelated;vertical-align:middle;margin-right:4px">` : '';
    const abLbl = isGift ? (tm.isHa ? 'Hidden Ability' : 'Gift Ability') : (isStatic ? 'Species Ability' : 'Active Ability');
    const abDescHtml = (!isGift && abRec && abRec[1]) ? `<div class="dex-tm-desc" title="${esc(abRec[1])}">${esc(abRec[1])}</div>` : '';
    const itDescHtml = (!isGift && itRec && itRec[3]) ? `<div class="dex-tm-desc" title="${esc(itRec[3])}">${esc(itRec[3])}</div>` : '';
    const abChip = tm.ab
      ? `<div class="dex-tm-chip dex-tm-ab-cell"${abRec && abRec[1] ? ` title="${esc(abRec[1])}"` : ''}><span class="dex-tm-lbl">${abLbl}</span><span class="clk-inline dex-tm-ab" data-ab-link="${esc(abKey)}">${tm.isHa ? 'HA: ' : ''}${esc(tm.ab)}</span>${abDescHtml}</div>`
      : '';
    const itChip = `<div class="dex-tm-chip"${itRec && itRec[3] ? ` title="${esc(itRec[3])}"` : ''}><span class="dex-tm-lbl">Held Item</span>` +
      (tm.it
        ? `<span class="clk-inline dex-tm-it" data-item-link="${esc(itKey)}">${itIc}${esc(tm.it)}</span>${itDescHtml}`
        : `<span style="color:#64748b;font-weight:700">None</span>`) + `</div>`;
    if (isGift) {
      const ballKey = tm.ballKey || '';
      const ballIc = (ballKey && ITEM_ICONS[ballKey]) ? `<img src="${ITEM_ICONS[ballKey]}" style="width:14px;height:14px;image-rendering:pixelated;vertical-align:middle;margin-right:3px">` : '';
      const otMainRaw = tm.otName
        ? `OT: ${tm.otName}${tm.trainerId ? ` · ID ${String(tm.trainerId).padStart(5, '0')}` : ''}`
        : (tm.isEgg ? 'Hatches as Your OT' : 'Special Distribution');
      const ballPart = tm.ball
        ? (ITEMS_DB[ballKey]
          ? `<span class="clk-inline" data-item-link="${esc(ballKey)}" style="font-weight:800">${ballIc}${esc(tm.ball)}</span>`
          : `<b>${ballIc}${esc(tm.ball)}</b>`)
        : `<b>${esc(otMainRaw)}</b>`;
      const giftExtraRaw = [
        tm.ball ? otMainRaw : '',
        tm.perfectIvs ? '6×31 IV' : '',
        tm.isEgg ? 'Egg' : '',
      ].filter(Boolean).join(' · ');
      const distTip = [tm.ball, otMainRaw, tm.sh ? 'Shiny' : '', tm.perfectIvs ? '6×31 IV' : '', tm.isEgg ? 'Mystery Egg' : ''].filter(Boolean).join(' · ');
      const distChip = `<div class="dex-tm-chip" title="${esc(distTip)}"><span class="dex-tm-lbl">Distribution</span><div class="dex-tm-dist-row">${ballPart}${giftExtraRaw ? `<span class="dex-tm-dist-meta"> · ${esc(giftExtraRaw)}</span>` : ''}</div></div>`;
      const stCls = tm.status === 'active' ? ' is-live' : (tm.status === 'ended' ? ' is-ended' : ' is-upcoming');
      const stTxt = tm.status === 'active' ? 'LIVE' : (tm.status === 'ended' ? 'Ended' : 'Upcoming');
      const stPillHtml = `<span class="dex-tm-status${stCls}">${stTxt}${tm.dateTxt ? ` · ${esc(tm.dateTxt)}` : ''}</span>`;
      const noteHtml = tm.text ? `<div class="dex-tm-note" title="${esc(tm.text)}">${esc(tm.text)}</div>` : '';
      tmLoadoutHtml = `<div class="dex-tm-box is-gift"><div class="dex-tm-bar"><span class="dex-tm-bar-ttl">🎁 ${esc(tm.title || 'Mystery Gift')}</span>${stPillHtml}</div><div class="dex-tm-loadout">${abChip}${itChip}${distChip}</div>${noteHtml}</div>`;
    } else if (isStatic) {
      const whereChip = `<div class="dex-tm-chip"><span class="dex-tm-lbl">Location</span><b>${esc(tm.md || tm.tr || 'Unknown')}</b><div class="dex-tm-desc">Lv&nbsp;${tm.lv || '?'} · Level-up moves at encounter</div></div>`;
      const noteHtml = tm.hint ? `<div class="dex-tm-note" title="${esc(tm.hint)}">${esc(tm.hint)}</div>` : '';
      tmLoadoutHtml = `<div class="dex-tm-box is-static"><div class="dex-tm-bar"><span class="dex-tm-bar-ttl">⭐ ${esc(tm.title || tm.cat || 'Static Encounter')}</span></div><div class="dex-tm-loadout">${abChip}${itChip}${whereChip}</div>${noteHtml}</div>`;
    } else if (tm.kind === 'party') {
      const natChip = `<div class="dex-tm-chip"><span class="dex-tm-lbl">Nature &amp; Training</span><b>${esc(tm.nat)}</b><div class="dex-tm-desc">${tm.sh ? '✨ Shiny · ' : ''}${evTot}&nbsp;EVs · Lv&nbsp;${tm.lv}</div></div>`;
      const calcBtn = (tm.partyIdx != null)
        ? `<span class="dex-tm-bar-acts"><button type="button" class="gm-walk-btn is-sm is-sec" onclick="event.stopPropagation();closeGuideModal();calcLoadPartySlot(${Number(tm.partyIdx)})" title="Load this Pokémon into the Damage Calculator"><svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-swords"/></svg><span>Load in Calc</span><span class="gm-walk-arr" aria-hidden="true">→</span></button></span>`
        : '';
      tmLoadoutHtml = `<div class="dex-tm-box"><div class="dex-tm-bar"><span class="dex-tm-bar-ttl">🎒 ${esc(tm.tr || 'Team Party')} · Loadout</span>${calcBtn}</div><div class="dex-tm-loadout">${abChip}${itChip}${natChip}</div></div>`;
    } else {
      const natChip = `<div class="dex-tm-chip"><span class="dex-tm-lbl">Nature &amp; Training</span><b>${esc(tm.nat)}</b><div class="dex-tm-desc">${tm.sh ? '✨ Shiny · ' : ''}${tm.mg ? 'Mega Evolves · ' : ''}${evTot}&nbsp;EVs · Lv&nbsp;${tm.lv}</div></div>`;
      const trRec = tm.tid != null ? getTrainers()[String(tm.tid)] : null;
      const trWalkBtn = (trRec && trRec.a)
        ? `<button type="button" class="gm-walk-btn is-sm" onclick="event.stopPropagation();jumpToTrainerInGuide('${esc(trRec.a)}', ${(trRec.a.startsWith('zone-') || trRec.a.startsWith('boss-') || trRec.a.startsWith('ch-')) ? 'true' : 'false'})" title="Jump to this trainer in the Walkthrough"><svg class="ui-ic" aria-hidden="true"><use href="#ic-target"/></svg><span>Walkthrough</span><span class="gm-walk-arr" aria-hidden="true">→</span></button>`
        : '';
      const fullTeamBtn = `<button type="button" class="gm-walk-btn is-sm is-sec" data-trainer-link="${tm.tid}" data-tr-hi="${esc(tm.tid + ':' + (tm._slot ?? ''))}" title="Open trainer dossier &amp; full team"><svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-user"/></svg><span>Full Team</span><span class="gm-walk-arr" aria-hidden="true">→</span></button>`;
      tmLoadoutHtml = `<div class="dex-tm-box"><div class="dex-tm-bar"><span class="dex-tm-bar-ttl">⚔ ${esc(tm.tr)} · Loadout</span><span class="dex-tm-bar-acts">${trWalkBtn}${fullTeamBtn}</span></div><div class="dex-tm-loadout">${abChip}${itChip}${natChip}</div></div>`;
    }

    actMoveRows = (tm.mvs || []).map(mid => {
      const mv = MOVES[mid];
      if (!mv) return '';
      const bp = mv[3] > 1 ? mv[3] : (mv[3] === 1 ? 'Var' : '—');
      const acc = (mv[4] >= 1 && mv[4] <= 100) ? mv[4] + '%' : '—';
      const isStab = mv[2] !== 0 && p.t.includes(mv[1]);
      const stabTag = isStab ? '&nbsp;<span class="mcb-stab" title="1.5× Same-Type Attack Bonus">STAB</span>' : '';
      return `<tr class="clk-row" data-move-link="${mid}">` +
        `<td><b>${esc(mv[0])}</b>${stabTag}<div class="dex-mv-desc">${mv[6] ? esc(mv[6]) : ''}</div></td>` +
        `<td>${tpill(mv[1])}</td><td>${catImg(mv[2])}</td><td><b>${bp}</b></td><td>${acc}</td><td>${mv[5] || '—'}</td></tr>`;
    }).join('');
  }

  const _fmtMoveRow = (srcHtml, mid, isNew) => {
    const mv = MOVES[mid];
    if (!mv) return '';
    const bp = mv[3] > 1 ? mv[3] : (mv[3] === 1 ? 'Var' : '—');
    const acc = (mv[4] >= 1 && mv[4] <= 100) ? mv[4] + '%' : '—';
    const pp = mv[5] || '—';
    const isStab = mv[2] !== 0 && p.t.includes(mv[1]);
    const stabTag = isStab ? '&nbsp;<span class="mcb-stab" title="1.5× Same-Type Attack Bonus">STAB</span>' : '';
    const tag = isNew ? '&nbsp;<span style="color:#d97706;font-weight:900" title="New Move">★</span>' : '';
    return `<tr class="clk-row ${isNew ? 'ls-new' : ''}" data-move-link="${mid}"><td>${srcHtml}</td><td><b>${esc(mv[0])}</b>${stabTag}${tag}</td><td>${tpill(mv[1])}</td><td>${catImg(mv[2])}</td><td>${bp}</td><td>${acc}</td><td>${pp}</td></tr>`;
  };
  const lsRows = p.ls.map(x => {
    const lv = x[0] === 0 ? 'Evo' : (x[0] === 1 ? 'Lv&nbsp;1' : 'Lv&nbsp;' + x[0]);
    return _fmtMoveRow(`<b>${lv}</b>`, x[1], x[2]);
  }).join('');
  const tmEntries = [
    ...p.tm.map(b => TM_STD[b]).filter(Boolean),
    ...p.xt.map(b => TM_EXT[b]).filter(Boolean),
  ];
  const mvCols = window.innerWidth <= 720 ? 6 : 7;
  const tmRows = tmEntries.length
    ? tmEntries.map(t => _fmtMoveRow(`<span class="dex-tm-code">${esc(t[0])}</span>`, t[3] || 0, 0)).join('')
    : `<tr><td colspan="${mvCols}" class="dex-mv-empty">No compatible TMs recorded for this form.</td></tr>`;
  const eggList = p.eg || [];
  const eggRows = eggList.length
    ? eggList.map(m => _fmtMoveRow('<span class="dex-egg-src">Egg</span>', m, 0)).join('')
    : `<tr><td colspan="${mvCols}" class="dex-mv-empty">No Egg / DexNav moves recorded for this form.</td></tr>`;

  // ROM-extracted Move Tutors (60 Shard + 9 Special)
  const tutorsDb = getTutorsSync();
  const tutorById = tutorsDb ? new Map(tutorsDb.tutors.map(t => [t.id, t])) : null;
  const monTutorIds = (tutorsDb && tutorsDb.byMon && tutorsDb.byMon[String(p.i)]) ? tutorsDb.byMon[String(p.i)] : [];
  const tutorRows = monTutorIds.length
    ? monTutorIds.map(mid => {
        const tr = tutorById ? tutorById.get(mid) : null;
        let badge = '<span class="dex-tm-code">Tutor</span>';
        if (tr) {
          if (tr.cost > 0) {
            const colorFull = `${tr.color[0].toUpperCase()}${tr.color.slice(1)}`;
            badge = `<span class="tutor-shard-pill is-${esc(tr.color)}" title="${esc(colorFull)} Shard ×${tr.cost}">${esc(colorFull[0])}·${tr.cost}</span>`;
          } else {
            badge = '<span class="tutor-shard-pill is-special" title="Special Tutor">Special</span>';
          }
        }
        return _fmtMoveRow(badge, mid, 0);
      }).join('')
    : `<tr><td colspan="${mvCols}" class="dex-mv-empty">No Move Tutor moves recorded for this form.</td></tr>`;

  // Inline Wild Held Item badges (from ROM a/0/1/6)
  const whDb = getWildHeldSync();
  const wildHeldList = (whDb && whDb.byPidx && whDb.byPidx[String(p.i)]) ? whDb.byPidx[String(p.i)] : [];
  const wildHeldHtml = wildHeldList.length
    ? `<div class="dex-find-sec"><div class="bp-sec-hdr"><span>🎒 Wild Held Items (${wildHeldList.length})</span><span style="font-size:10px;color:#64748b">Compound Eyes boosts 50%→60%, 5%→20%</span></div>` +
      `<div class="gm-chip-wrap">${wildHeldList.map(([, inm, ik, pct]) => {
        const ce = pct === 50 ? '60%' : (pct === 5 ? '20%' : (pct === 1 ? '5%' : '100%'));
        const ic = ITEM_ICONS[ik] ? `<img src="${ITEM_ICONS[ik]}" width="18" height="18" style="image-rendering:pixelated" alt="">` : '';
        return `<span class="gm-mon-chip clk-inline" data-item-link="${esc(ik)}" title="Wild drop rate: ${pct}% (With Compound Eyes: ${ce}) — Click for item details">${ic}<b>${esc(inm)}</b> <span class="wh-pct">${pct}%</span></span>`;
      }).join('')}</div></div>`
    : '';
  const wildHeldMini = wildHeldList.length
    ? ` · Wild Held: ` + wildHeldList.map(([, inm, ik, pct]) => `<span class="clk-inline wh-mini-chip" data-item-link="${esc(ik)}" title="Wild drop rate: ${pct}%">${esc(inm)} (${pct}%)</span>`).join(', ')
    : '';

  const normUri = MON_IMG[p.s] || 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
  const shinyUri = getShinyImg(p.s) || normUri;
  const initShiny = Boolean(tm && tm.sh);
  const initUri = initShiny ? shinyUri : normUri;
  const catLeft = p.ct ? `📖 ${esc(p.ct)}` : '📖 Pokédex Entry';
  const catRight = p.dg ? `<span class="dex-flavor-sep">·</span><span class="dex-flavor-src">Pokémon ${esc(p.dg)}</span>` : '';
  const catLine = `<div class="dex-flavor-cat"><span>${catLeft}</span>${catRight}</div>`;
  const descLine = p.ds ? `<p class="dex-flavor-txt">“${esc(p.ds)}”</p>` : '<p class="dex-flavor-txt" style="color:#64748b">No Pokédex entry recorded for this form.</p>';
  const abLinks = (p.ab || []).filter((a, idx) => a && a !== '--' && (idx !== 1 || a !== p.ab[0])).map((a, idx) => {
    const ak = a.toLowerCase().replace(/[^a-z0-9]/g, '');
    const isHa = (!p.m && idx === 2) || (!p.m && p.ab[2] === a && a !== p.ab[0] && a !== p.ab[1]);
    return `<span class="clk-inline" data-ab-link="${esc(ak)}" style="font-weight:800;color:${isHa ? '#7c3aed' : '#0f172a'}">${isHa ? 'HA: ' : ''}${esc(a)}</span>`;
  }).join(' · ');
  const msLink = p.m && p.ms ? ` · <span style="white-space:nowrap">Hold <span class="clk-inline" data-item-link="${esc(p.ms.toLowerCase().replace(/[^a-z0-9]/g,''))}" style="color:#b45309;font-weight:800">${esc(p.ms)}</span></span>` : '';
  const hasPreEvo = (EVO_PARENTS[p.i] || []).length > 0 && !p.m;
  const hasEvo = _hasEvoFamily(p.i);
  const siblings = (DEX_BY_DEXNUM[p.d] || []);
  const hasForms = siblings.length > 1;
  const findCount = p.lc.length + trApps.length;

  const availTabs = [];
  if (hasActMvs) availTabs.push('act');
  availTabs.push('ls', 'tm', 'tutor', 'egg');
  if (hasEvo) availTabs.push('evo');
  if (hasForms) availTabs.push('forms');
  availTabs.push('find');
  const effTab = availTabs.includes(activeTab) ? activeTab : (hasActMvs ? 'act' : 'ls');

  const lsFoot = hasPreEvo
    ? '💡 Pokémon Summary Move Relearner: recall level-up moves from earlier evolutionary stages anytime!'
    : '💡 Click any move for full Power, Accuracy, Effect & compatible learners.';
  const isParty = Boolean(tm && tm.kind === 'party');
  const footByTab = {
    act: isGift
      ? `🎁 Lv ${(tm && tm.lv) || 1} Mystery Gift moveset — click any move for full Power, Accuracy & Effect.`
      : isStatic
        ? `⭐ Lv ${(tm && tm.lv) || '?'} encounter moveset (level-up at battle) — click any move for full Power, Accuracy & Effect.`
        : isParty
          ? `🎒 Lv ${(tm && tm.lv) || 50} party moveset — click any move for full Power, Accuracy & Effect.`
          : `⚔ Lv ${(tm && tm.lv) || ''} battle loadout — click any move for full Power, Accuracy & Effect.`,
    ls: lsFoot,
    tm: '💿 Compatible TMs & HMs — click any move for location, Effect & learners.',
    tutor: '🎓 Shard Tutors (Driftveil Red, Lentimas Blue, Humilau Yellow, Nacrene Green) & Special Tutors.',
    egg: '🥚 Egg & DexNav moves — click any move for Power, Accuracy & Effect.',
    evo: '🧬 Click any Pokémon or Evolution Item for full details.',
    forms: `✨ ${siblings.length} forms — click any form to preview its stats, typing & moveset.`,
    find: '📍 Click any location to jump to its chapter, or a trainer for their full team.',
  };
  const isRelearnActive = (effTab === 'ls' && hasPreEvo);

  const tabBtn = (key, label, countHtml, tip) => {
    const on = (key === effTab);
    const reAttr = (key === 'ls' && hasPreEvo) ? ' data-foot-relearn="1"' : '';
    return `<button type="button" class="dex-mv-tab${on ? ' active' : ''}" role="tab" aria-selected="${on ? 'true' : 'false'}" data-mv-tab="${key}" data-foot-txt="${esc(footByTab[key] || '')}"${reAttr} title="${esc(tip)}" onclick="switchDexMvTab(this,'${key}')">${label}${countHtml}</button>`;
  };
  const tabsHtml =
    (hasActMvs ? tabBtn('act', isGift ? '🎁 Event' : (isStatic ? '⭐ Encounter' : (isParty ? '🎒 Moves' : '⚔ Battle')), ` <span>${(tm.mvs || []).length}</span>`, isGift ? 'Mystery Gift Event Moveset' : (isStatic ? 'Static / Gift Encounter Moveset' : (isParty ? 'Active Party Moveset' : 'Active Trainer Battle Moveset'))) : '') +
    tabBtn('ls', '📖 Level-Up', ` <span>${p.ls.length}</span>`, 'Level-Up Learnset') +
    tabBtn('tm', '💿 TMs', ` <span>${tmEntries.length}</span>`, 'Compatible TMs & HMs') +
    tabBtn('tutor', '🎓 Tutors', ` <span>${monTutorIds.length}</span>`, 'Move Tutor Moves (Shard & Special)') +
    tabBtn('egg', '🥚 Egg', ` <span>${eggList.length}</span>`, 'Egg & DexNav Moves') +
    (hasEvo ? tabBtn('evo', '🧬 Evo', '', 'Evolution Chain & Mega Forms') : '') +
    (hasForms ? tabBtn('forms', '✨ Forms', ` <span>${siblings.length}</span>`, 'All Regional, Alternate & Mega Forms') : '') +
    tabBtn('find', '📍 Find', findCount ? ` <span>${findCount}</span>` : '', 'Wild Locations, Gifts & Trainer Appearances');

  const actPaneHtml = hasActMvs
    ? `<table class="ls-tbl ls-tbl-mvs dex-mv-pane${effTab === 'act' ? ' active' : ''}" data-mv-pane="act"><tbody>${actMoveRows}</tbody></table>`
    : '';
  const actHeadHtml = hasActMvs
    ? `<table class="ls-tbl ls-tbl-mvs ls-head-tbl${effTab === 'act' ? ' active' : ''}" data-mv-head="act"><thead><tr><th>Move</th><th>Type</th><th>Cat</th><th>BP</th><th>Acc</th><th>PP</th></tr></thead></table>`
    : '';
  const isTblTab = effTab === 'act' || effTab === 'ls' || effTab === 'tm' || effTab === 'tutor' || effTab === 'egg';
  const evoPaneHtml = hasEvo
    ? `<div class="dex-mv-pane dex-evo-pane${effTab === 'evo' ? ' active' : ''}" data-mv-pane="evo">${renderEvoChain(p.i)}</div>`
    : '';
  const formsPaneHtml = hasForms
    ? (() => {
        const baseNm0 = siblings[0].n;
        const cards = siblings.map(sf => {
          const fUri = (false ? (getShinyImg(sf.s) || MON_IMG[sf.s]) : MON_IMG[sf.s]) || 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
          const isCur = sf.i === p.i;
          const fShort = _shortDexFormLabel(sf.n, baseNm0);
          return `<div class="dex-form-card${isCur ? ' cur' : ''}" title="${esc(sf.n)} · BST ${sf.st[6]}" ${isCur ? '' : `data-dex="${sf.i}"`}>` +
            `<img class="df-spr" src="${fUri}" alt="${esc(sf.n)}">` +
            `<div class="dex-form-card-info">` +
            `<div class="dex-form-card-nm">${esc(fShort)}</div>` +
            `<div class="dex-form-card-sub">${sf.t.map(tSm).join('')}<span class="dex-form-card-bst">${sf.st[6]}</span></div>` +
            `</div></div>`;
        }).join('');
        return `<div class="dex-mv-pane dex-forms-pane${effTab === 'forms' ? ' active' : ''}" data-mv-pane="forms" data-form-dex="${p.d}"><div class="dex-forms-grid">${cards}</div></div>`;
      })()
    : '';
  const findPaneHtml = `<div class="dex-mv-pane dex-find-pane${effTab === 'find' ? ' active' : ''}" data-mv-pane="find">` +
    `<div class="dex-find-sec"><div class="bp-sec-hdr"><span>📍 Where to Find (Wild, Grotto, Gift &amp; Static)${p.lc.length ? ` (${p.lc.length})` : ''}</span></div>${locHtml}</div>` +
    `${wildHeldHtml}${trAppHtml}</div>`;

  const heroChkHtml = (p.m || p.nt)
    ? ''
    : `<label class="trk-pill-lbl trk-cb-only dex-hero-chk${isTrk('mon:' + p.i) ? ' trk-done' : ''}" onclick="event.stopPropagation()" title="Mark as caught" aria-label="Mark as caught"><input type="checkbox" class="trk-cb" data-trk="mon:${p.i}"${isTrk('mon:' + p.i) ? ' checked' : ''}></label>`;

  const bodyHtml = `<div class="dex-sheet">
    <div class="dex-entry-bar">
      <button type="button" class="dex-spr-box dex-spr-toggle${initShiny ? ' shiny-box' : ''}" id="dex-hero-spr-btn" data-mon-name="${esc(p.n)}" data-mon-key="${esc(p.s || '')}" data-shiny="${initShiny ? '1' : '0'}" onclick="toggleDexModalShiny(this)" title="Click to toggle Shiny / Normal sprite" aria-pressed="${initShiny ? 'true' : 'false'}">
        <div class="dex-spr-stage"><img id="dex-hero-spr-img" src="${initUri}" decoding="sync" alt="${esc(p.n)}${initShiny ? ' Shiny' : ''}"><canvas id="dex-hero-spr-cvs" class="dex-spr-cvs" hidden></canvas></div>
        <span class="dex-spr-lbl" id="dex-hero-spr-lbl">${initShiny ? '✨ Shiny' : 'Normal'}</span>
      </button>
      <div class="dex-entry-main">
        <div class="dex-hero-meta">
          <div class="dex-hero-lead"><div class="dex-hero-types">${p.t.map(tpill).join('')}</div><div class="dex-hero-abs">${abLinks}${msLink}${wildHeldMini}</div></div>
          ${heroChkHtml}
        </div>
        ${tm ? tmLoadoutHtml : `<div class="dex-flavor-block">${catLine}${descLine}</div>`}
      </div>
    </div>
    <div class="dex-cols">
      <div class="dex-col-l">
        <div class="bp-sec-hdr"><span>📊 ${isFixedTm ? `Stats at Lv&nbsp;${tm.lv}${tm.lvDelta ? ` (${tm.lvDelta > 0 ? '+' + tm.lvDelta : tm.lvDelta})` : ''} &amp; Base Spread` : isGift ? `Stats at Lv&nbsp;${tm.lv || 1} (Mystery Gift) &amp; Base Spread` : isStatic ? `Stats at Lv&nbsp;${tm.lv || '?'} (Encounter) &amp; Base Spread` : 'Base Stats &amp; Ranges'}</span><span style="font-size:11px;color:#475569">BST ${bstStr}</span></div>
        <div class="tbl-scroll">
        <table class="bp-stat-tbl">
          <thead>${statThead}</thead>
          <tbody>${statRows}<tr class="tot-row"><td>Total</td><td class="num">${bstVal}</td><td colspan="3" style="font-size:10px;color:#64748b;font-weight:600">${statTotSub}</td></tr></tbody>
        </table>
        </div>
        <div class="bp-sec-hdr"><span>🛡 Type Effectiveness (Defensive)</span>${retypePill}</div>
        ${renderTypeDefTable(p)}
      </div>
      <div class="dex-col-r">
        <div class="dex-mv-bar">
          <div class="dex-mv-tabs sc-mask-x" role="tablist" aria-label="Pokémon Details Tabs">${tabsHtml}</div>
        </div>
        <div class="dex-r-frame">
          <div class="ls-head-bar" id="dex-ls-head"${isTblTab ? '' : ' hidden'}>
            ${actHeadHtml}
            <table class="ls-tbl ls-head-tbl${effTab === 'ls' ? ' active' : ''}" data-mv-head="ls"><thead><tr><th>Lv</th><th>Move</th><th>Type</th><th>Cat</th><th>BP</th><th>Acc</th><th>PP</th></tr></thead></table>
            <table class="ls-tbl ls-head-tbl${effTab === 'tm' ? ' active' : ''}" data-mv-head="tm"><thead><tr><th>TM</th><th>Move</th><th>Type</th><th>Cat</th><th>BP</th><th>Acc</th><th>PP</th></tr></thead></table>
            <table class="ls-tbl ls-head-tbl${effTab === 'tutor' ? ' active' : ''}" data-mv-head="tutor"><thead><tr><th>Tutor</th><th>Move</th><th>Type</th><th>Cat</th><th>BP</th><th>Acc</th><th>PP</th></tr></thead></table>
            <table class="ls-tbl ls-head-tbl${effTab === 'egg' ? ' active' : ''}" data-mv-head="egg"><thead><tr><th>Src</th><th>Move</th><th>Type</th><th>Cat</th><th>BP</th><th>Acc</th><th>PP</th></tr></thead></table>
          </div>
          <div class="sc-shell sc-shell-flush dex-ls-sc" data-sc-for="ls">
            <div class="ls-wrap dex-ls-wrap sc-mask-y">
              ${actPaneHtml}
              <table class="ls-tbl dex-mv-pane${effTab === 'ls' ? ' active' : ''}" data-mv-pane="ls"><tbody>${lsRows}</tbody></table>
              <table class="ls-tbl dex-mv-pane${effTab === 'tm' ? ' active' : ''}" data-mv-pane="tm"><tbody>${tmRows}</tbody></table>
              <table class="ls-tbl dex-mv-pane${effTab === 'tutor' ? ' active' : ''}" data-mv-pane="tutor"><tbody>${tutorRows}</tbody></table>
              <table class="ls-tbl dex-mv-pane${effTab === 'egg' ? ' active' : ''}" data-mv-pane="egg"><tbody>${eggRows}</tbody></table>
              ${evoPaneHtml}
              ${formsPaneHtml}
              ${findPaneHtml}
            </div>
          </div>
          <div class="dex-r-foot${isRelearnActive ? ' is-relearn' : ''}">${esc(footByTab[effTab] || '')}</div>
        </div>
      </div>
    </div>
  </div>`;
  return { body: bodyHtml, foot: infoboxHtml, activeTab: effTab };
}

// =========================================================================
// Unified Interactive Guide Modal (Pokédex + Trainer Instance + Items + Moves + Abilities)
// =========================================================================
const gmHistory = [];
const _MOVE_LEARNERS_CACHE = {};
const _AB_BEARERS_CACHE = {};
let _gmScrollToken = 0;

function _resetModalScroll(gm, gmBody, targetTop) {
  const y = (typeof targetTop === 'number' && targetTop > 0) ? targetTop : 0;
  const gmMain = document.getElementById('gm-main');
  if (gm) gm.scrollTop = 0;
  if (gmMain) {
    const mainScrolls = gmMain.scrollHeight > gmMain.clientHeight + 1;
    gmMain.scrollTop = mainScrolls ? y : 0;
  }
  if (gmBody) {
    const trmScroll = gmBody.querySelector('.trm-team-scroll');
    if (trmScroll && trmScroll.scrollHeight > trmScroll.clientHeight + 1) {
      trmScroll.scrollTop = y;
      gmBody.scrollTop = 0;
    } else {
      const bodyScrolls = gmBody.scrollHeight > gmBody.clientHeight + 1;
      gmBody.scrollTop = bodyScrolls ? y : 0;
    }
    if (y === 0) {
      gmBody.querySelectorAll('.ls-wrap, .gm-chip-wrap, .tm-bag, .trm-team-scroll').forEach(el => { el.scrollTop = 0; });
    }
  }
}

let _dexActiveTab = 'ls';

function _showGuideModal(kicker, title, bodyHtml, pushEntry, mtype, restoreScroll, navHtml, footHtml) {
  const gm = document.getElementById('guide-modal');
  const gmNav = document.getElementById('gm-nav');
  const gmMain = document.getElementById('gm-main');
  const gmBody = document.getElementById('gm-body');
  const gmFoot = document.getElementById('gm-foot');
  const wasOpen = isModalOpen(gm);
  // Capture Forms/Evo pane scroll BEFORE swapping DOM so clicking forms or evos NEVER resets scroll!
  const prevFPane = gmBody ? gmBody.querySelector('.dex-forms-pane.active') : null;
  const prevFDex = prevFPane ? (prevFPane.dataset.formDex || '') : '';
  const prevEPane = gmBody ? gmBody.querySelector('.dex-evo-pane.active') : null;
  const prevLsw = (prevFPane || prevEPane) ? gmBody.querySelector('.dex-ls-wrap') : null;
  const prevPaneScrollY = prevLsw ? prevLsw.scrollTop : 0;
  const prevPaneScrollX = prevLsw ? prevLsw.scrollLeft : 0;
  // Save current modal scroll position before pushing a deeper view (so ← Back can logically restore it)
  if (pushEntry && wasOpen && gmHistory.length > 0 && restoreScroll == null && (gmBody || gmMain)) {
    const trmScroll = gmBody ? gmBody.querySelector('.trm-team-scroll') : null;
    gmHistory[gmHistory.length - 1].st = Math.max(
      trmScroll ? (trmScroll.scrollTop || 0) : 0,
      gmBody ? (gmBody.scrollTop || 0) : 0,
      gmMain ? (gmMain.scrollTop || 0) : 0,
    );
  }
  if (pushEntry) gmHistory.push(pushEntry);
  document.getElementById('gm-kicker').textContent = kicker;
  document.getElementById('gm-title').textContent = title;
  if (gmNav) {
    const nh = replaceUiEmojis(navHtml || '');
    gmNav.innerHTML = nh;
    gmNav.classList.toggle('has-nav', !!nh);
  }
  if (gmBody) gmBody.innerHTML = replaceUiEmojis(bodyHtml || '');
  if (gmFoot) {
    const fh = replaceUiEmojis(footHtml || '');
    gmFoot.innerHTML = fh;
    gmFoot.classList.toggle('has-foot', !!fh);
  }
  document.getElementById('gm-back').style.display = gmHistory.length > 1 ? 'inline-flex' : 'none';
  const targetTop = (typeof restoreScroll === 'number' && restoreScroll > 0) ? restoreScroll : 0;
  if (gm) {
    gm.dataset.mtype = mtype || (pushEntry && pushEntry.t) || 'tracker';
    if (!wasOpen) gm.classList.add('is-open');
    const sh = gm.querySelector('.gm-shell');
    if (sh) {
      sh.style.height = '';
      sh.scrollTop = 0;
      const mt = gm.dataset.mtype;
      if ((mt === 'move' || mt === 'item' || mt === 'ab' || mt === 'tracker') && gm.querySelector('.gm-seg-bar')) {
        const h = sh.offsetHeight;
        if (h > 120) sh.style.height = h + 'px';
      }
    }
  }
  const _restorePaneScroll = () => {
    if (!gmBody) return;
    const newLsw = gmBody.querySelector('.dex-ls-wrap');
    if (!newLsw) return;
    const newFP = gmBody.querySelector('.dex-forms-pane.active');
    const newEP = gmBody.querySelector('.dex-evo-pane.active');
    if (newFP && prevFDex && newFP.dataset.formDex === prevFDex) {
      newLsw.scrollTop = prevPaneScrollY;
      _updateOneScrollEdge(newLsw);
    } else if (newEP && prevEPane) {
      newLsw.scrollTop = prevPaneScrollY;
      newLsw.scrollLeft = prevPaneScrollX;
      _updateOneScrollEdge(newLsw);
    }
  };
  // Reset scroll AFTER opening so live scrollbox resets reliably across Chrome, Safari & iOS
  _resetModalScroll(gm, gmBody, targetTop);
  // Sync scroll shadows synchronously BEFORE first paint (no fade-in on initial open or form switch!)
  if (gmBody) syncScrollEdgeFades(gmBody);
  _restorePaneScroll();
  const stTok = ++_gmScrollToken;
  requestAnimationFrame(() => {
    if (stTok !== _gmScrollToken) return;
    _resetModalScroll(gm, gmBody, targetTop);
    _restorePaneScroll();
    if (gmBody) syncScrollEdgeFades(gmBody);
  });
}
function closeGuideModal() {
  _stopDexRomAnim();
  _trmLockedShellH = 0;
  const gm = document.getElementById('guide-modal');
  const gmNav = document.getElementById('gm-nav');
  const gmMain = document.getElementById('gm-main');
  const gmBody = document.getElementById('gm-body');
  const gmFoot = document.getElementById('gm-foot');
  if (gmMain) gmMain.scrollTop = 0;
  if (gmBody) gmBody.scrollTop = 0;
  if (gm) {
    gm.classList.remove('is-open');
    const sh = gm.querySelector('.gm-shell');
    if (sh) sh.style.height = '';
  }
  gmHistory.length = 0;
  _dexActiveTab = 'ls';
  if (gmNav) { gmNav.innerHTML = ''; gmNav.classList.remove('has-nav'); }
  if (gmBody) gmBody.innerHTML = '';
  if (gmFoot) { gmFoot.innerHTML = ''; gmFoot.classList.remove('has-foot'); }
}
// Backdrop click dismissal for both fixed overlay modals
['atlas-modal', 'guide-modal'].forEach(id => {
  const dlg = document.getElementById(id);
  if (!dlg) return;
  dlg.addEventListener('click', e => {
    if (e.target !== dlg) return;
    if (id === 'atlas-modal') closeAtlasZoom();
    else closeGuideModal();
  });
});
function guideModalBack() {
  if (gmHistory.length <= 1) return;
  gmHistory.pop();
  const prev = gmHistory.pop();
  const st = typeof prev.st === 'number' ? prev.st : 0;
  if (prev.t === 'dex') openDexModal(prev.i, prev.tr, st, prev.cm || null);
  else if (prev.t === 'tr') openTrainerModal(prev.tid, prev.hi || '', st);
  else if (prev.t === 'item') openItemModal(prev.k, st);
  else if (prev.t === 'move') openMoveModal(prev.m, st);
  else if (prev.t === 'ab') openAbilityModal(prev.k, st);
}

function scrollFormBar(btn, dir) {
  const bar = btn && btn.closest('.dex-form-bar');
  const trk = bar && bar.querySelector('.dex-form-track');
  if (!trk) return;
  const step = Math.max(160, Math.round(trk.clientWidth * 0.65));
  trk.scrollBy({ left: dir * step, behavior: 'smooth' });
}

function _updateOneScrollEdge(el) {
  if (!el) return;
  const tol = 2;
  const cs = getComputedStyle(el);
  const canY = cs.overflowY === 'auto' || cs.overflowY === 'scroll';
  const canX = cs.overflowX === 'auto' || cs.overflowX === 'scroll';
  const hasT = canY && el.scrollTop > tol;
  const hasB = canY && (el.scrollHeight - el.clientHeight - el.scrollTop) > tol;
  const hasL = canX && el.scrollLeft > tol;
  const hasR = canX && (el.scrollWidth - el.clientWidth - el.scrollLeft) > tol;
  const setF = (node, k, on) => {
    if (!node) return;
    if (on) node.setAttribute(k, '1');
    else node.removeAttribute(k);
  };
  const shell = el.parentElement && el.parentElement.classList.contains('sc-shell') ? el.parentElement : null;
  if (el.classList.contains('dex-form-track')) {
    const bar = el.closest('.dex-form-bar');
    if (bar) {
      const ov = el.scrollWidth > el.clientWidth + 3;
      bar.classList.toggle('is-overflow', ov);
      const bL = bar.querySelector('.dex-form-nav[data-fdir="-1"]');
      const bR = bar.querySelector('.dex-form-nav[data-fdir="1"]');
      if (bL) bL.disabled = !hasL;
      if (bR) bR.disabled = !hasR;
    }
  }
  // Keep external fixed .ls-head-bar column widths aligned with scrollport scrollbar gutter
  if (shell) {
    const prevHead = shell.previousElementSibling;
    if (prevHead && prevHead.classList && prevHead.classList.contains('ls-head-bar')) {
      const sbw = Math.max(0, el.offsetWidth - el.clientWidth);
      prevHead.style.paddingRight = sbw ? (sbw + 'px') : '';
    }
    shell.style.removeProperty('--sc-top');
    shell.classList.remove('has-thead');
    el.classList.remove('has-thead');
  }
  setF(el, 'data-sf-t', hasT);
  setF(el, 'data-sf-b', hasB);
  setF(el, 'data-sf-l', hasL);
  setF(el, 'data-sf-r', hasR);
  if (shell) {
    setF(shell, 'data-sf-t', hasT);
    setF(shell, 'data-sf-b', hasB);
    setF(shell, 'data-sf-l', hasL);
    setF(shell, 'data-sf-r', hasR);
  }
}

function syncScrollEdgeFades(root) {
  const scope = root || document;
  const sel = '.evo-scroll, .dex-form-track, .dex-mv-tabs, .gm-list-scroll, .trm-team-scroll, .ls-wrap, .gp-ls-wrap, .gm-loc-list, .gm-tr-list, .tm-bag, .rt-grid, .tbl-scroll, .tc-wrap, .pano-track, .atlas-key, .journey-bar, .dex-chip-rail, .pf-subtabs, .uc-subtabs';
  scope.querySelectorAll(sel).forEach(el => {
    if (!el.parentElement || !el.parentElement.classList.contains('sc-shell')) {
      if (!el.classList.contains('sc-mask-x') && !el.classList.contains('sc-mask-y')) {
        el.classList.add('sc-self');
      }
    }
    if (!el.dataset.sfBound) {
      el.dataset.sfBound = '1';
      el.addEventListener('scroll', () => {
        const sh = el.parentElement && el.parentElement.classList.contains('sc-shell') ? el.parentElement : null;
        if (sh) sh.classList.add('sf-anim');
        _updateOneScrollEdge(el);
      }, { passive: true });
      if (el.classList.contains('dex-form-track') || el.classList.contains('dex-chip-rail') || el.classList.contains('evo-scroll') || el.classList.contains('dex-mv-tabs')) {
        el.addEventListener('wheel', ev => {
          if (Math.abs(ev.deltaY) > Math.abs(ev.deltaX) && el.scrollWidth > el.clientWidth + 2) {
            el.scrollLeft += ev.deltaY;
            ev.preventDefault();
          }
        }, { passive: false });
      } else if (el.classList.contains('dex-ls-wrap')) {
        el.addEventListener('wheel', ev => {
          if (Math.abs(ev.deltaY) > Math.abs(ev.deltaX) && el.scrollHeight <= el.clientHeight + 2 && el.scrollWidth > el.clientWidth + 2) {
            el.scrollLeft += ev.deltaY;
            ev.preventDefault();
          }
        }, { passive: false });
      }
    }
    _updateOneScrollEdge(el);
  });
}

function switchDexMvTab(btn, tab) {
  const colR = btn && btn.closest('.dex-col-r');
  if (!colR) return;
  _dexActiveTab = tab;
  colR.querySelectorAll('.dex-mv-tab').forEach(b => {
    const on = (b === btn);
    b.classList.toggle('active', on);
    b.setAttribute('aria-selected', on ? 'true' : 'false');
  });
  colR.querySelectorAll('.dex-mv-pane').forEach(p => {
    p.classList.toggle('active', p.dataset.mvPane === tab);
  });
  const headBar = colR.querySelector('.ls-head-bar');
  if (headBar) {
    const isTbl = tab === 'act' || tab === 'ls' || tab === 'tm' || tab === 'tutor' || tab === 'egg';
    headBar.hidden = !isTbl;
    headBar.querySelectorAll('[data-mv-head]').forEach(h => {
      h.classList.toggle('active', h.dataset.mvHead === tab);
    });
  }
  const foot = colR.querySelector('.dex-r-foot');
  if (foot) {
    foot.innerHTML = replaceUiEmojis(esc(btn.dataset.footTxt || ''));
    foot.classList.toggle('is-relearn', btn.dataset.footRelearn === '1');
  }
  const lsEl = colR.querySelector('.dex-ls-wrap');
  if (lsEl) {
    const sh = lsEl.parentElement && lsEl.parentElement.classList.contains('sc-shell') ? lsEl.parentElement : null;
    if (sh) sh.classList.remove('sf-anim');
    lsEl.scrollTop = 0;
    lsEl.scrollLeft = 0;
    balanceDexSheetCols();
  }
}

function balanceDexSheetCols() {
  const sheet = document.querySelector('#gm-body .dex-sheet');
  if (!sheet) return;
  const colR = sheet.querySelector('.dex-col-r');
  const lsEl = colR && colR.querySelector('.dex-ls-wrap');
  if (lsEl) {
    // Sync every move table's empty-state colspan with the exact visible column count (6 on mobile when PP is hidden, 7 on desktop)
    const headBar = colR && colR.querySelector('.ls-head-bar');
    const _visCols = (tbl) => {
      const paneKey = tbl && tbl.dataset && tbl.dataset.mvPane;
      const headTbl = headBar && paneKey ? headBar.querySelector(`[data-mv-head="${paneKey}"]`) : null;
      const row = (headTbl && headTbl.tHead && headTbl.tHead.rows[0]) || (tbl && tbl.tHead && tbl.tHead.rows[0]);
      if (!row) return paneKey === 'act' ? (window.innerWidth <= 720 ? 5 : 6) : (window.innerWidth <= 720 ? 6 : 7);
      const vis = Array.from(row.cells).filter(c => getComputedStyle(c).display !== 'none').length;
      return vis || row.cells.length || 7;
    };
    lsEl.querySelectorAll('table.dex-mv-pane').forEach(tbl => {
      const emptyCell = tbl.querySelector('td.dex-mv-empty');
      if (emptyCell) emptyCell.colSpan = _visCols(tbl);
    });
    // Pad any short active move table with empty row slots so the table fills 100% of the fixed right-column height
    const wrapH = lsEl.clientHeight || 0;
    if (wrapH > 80) {
      const actTbl = lsEl.querySelector('table.dex-mv-pane.active');
      if (actTbl) {
        const tb = actTbl.tBodies && actTbl.tBodies[0];
        if (tb) {
          tb.querySelectorAll('tr.ls-pad-row').forEach(r => r.remove());
          const realRows = Array.from(tb.rows);
          const hasEmptyMsg = realRows.length === 1 && realRows[0].querySelector('.dex-mv-empty');
          if (realRows.length > 0 && !hasEmptyMsg) {
            const colSpan = _visCols(actTbl);
            const usedH = tb.offsetHeight || 0;
            const remH = wrapH - usedH;
            // One invisible filler absorbs leftover height — no stubby fake rows
            if (remH >= 8) {
              tb.insertAdjacentHTML(
                'beforeend',
                `<tr class="ls-pad-row is-slot-fill" aria-hidden="true"><td colspan="${colSpan}" style="height:${Math.floor(remH)}px"></td></tr>`,
              );
            }
          }
        }
      }
    }
    _updateOneScrollEdge(lsEl);
  }
  syncScrollEdgeFades(sheet);
}
window.addEventListener('resize', () => {
  const gm = document.getElementById('guide-modal');
  if (isModalOpen(gm)) balanceDexSheetCols();
  syncScrollEdgeFades(document);
});
syncScrollEdgeFades(document);
requestAnimationFrame(() => syncScrollEdgeFades(document));

function jumpToGuideAnchor(anchorId) {
  if (!anchorId) return;
  closeGuideModal();
  const curView = document.documentElement.dataset.view || 'guide';
  const targetView = typeof viewForAnchor === 'function' ? viewForAnchor(anchorId) : 'guide';
  if (targetView !== curView) {
    setGuideView(targetView, anchorId === 'vol-ref' || anchorId === 'view-ref' ? '' : anchorId);
    return;
  }
  const isBlock = anchorId.startsWith('zone-') || anchorId.startsWith('ch-') || anchorId.startsWith('app-') || anchorId.startsWith('boss-') || anchorId.startsWith('enc-card-') || anchorId.startsWith('gift-') || anchorId === 'vol-ref';
  scrollToAnchor(anchorId, {
    behavior: 'smooth',
    centerIfSmall: !isBlock,
    flashClass: 'warp-jump-hi',
    updateHash: true,
  });
}

function _ensureTargetVisibleInRef(targetId) {
  const clean = String(targetId || '').replace(/^#/, '');
  if (!clean) return;
  const el = document.getElementById(clean);
  if (clean.startsWith('mart-')) {
    if (!el || el.style.display === 'none' || el.hidden) {
      const q = document.getElementById('mart-q');
      if (q) q.value = '';
      const allBtn = document.querySelector('#app-econ [data-mcat="all"]');
      if (allBtn) setMartCat(allBtn, 'all');
      else { MART_CAT = 'all'; filterMarts(); }
    }
  } else if (clean.startsWith('leg-')) {
    if (!el || el.style.display === 'none' || el.hidden) {
      const q = document.getElementById('leg-q');
      if (q) q.value = '';
      const allBtn = document.querySelector('#app-legends [data-lcat="all"]');
      if (allBtn) setLegendCat(allBtn, 'all');
      else { LEG_CAT = 'all'; filterLegends(); }
    }
  } else if (clean.startsWith('trade-')) {
    if (!el || el.style.display === 'none' || el.hidden) {
      const q = document.getElementById('tr-q');
      if (q) q.value = '';
      const allBtn = document.querySelector('#app-trades [data-tcat="all"]');
      if (allBtn) setTradeCat(allBtn, 'all');
      else { TR_CAT = 'all'; filterTrades(); }
    }
  } else if (clean.startsWith('ki-')) {
    if (!el || el.style.display === 'none' || el.hidden) {
      const q = document.getElementById('ki-q');
      if (q) q.value = '';
      const allBtn = document.querySelector('#app-megastones [data-kcat="all"]');
      if (allBtn) setKeyItemCat(allBtn, 'all');
      else { KI_CAT = 'all'; filterKeyItems(); }
    }
  } else if (clean.startsWith('tm-') || clean.startsWith('hm-')) {
    if (!el || el.style.display === 'none' || el.hidden) {
      const inp = document.querySelector('#app-tms .filter-bar input');
      if (inp && inp.value) { inp.value = ''; filterTable(inp, 'tm-tbl'); }
    }
  } else if (clean.startsWith('mv-')) {
    if (!el || el.style.display === 'none' || el.hidden) {
      const q = document.getElementById('mv-q');
      if (q) q.value = '';
      const allBtn = document.querySelector('#app-moves [data-mvcat="all"]');
      if (allBtn) setMoveCat(allBtn, 'all');
      else { MV_CAT = 'all'; filterMoves(); }
    }
  } else if (clean.startsWith('wh-')) {
    if (!el || el.style.display === 'none' || el.hidden) {
      const inp = document.querySelector('#app-wild-held .rp-search');
      if (inp && inp.value) { inp.value = ''; window.filterWildHeld(''); }
    }
  }
}

let _MAP_TITLE_IDX = null;
function _resolveItemSourceAnchor(srcText, itemKey, fullTip) {
  const s = String(srcText || '').trim();
  const tip = String(fullTip || '').trim();
  if (!s) return '';
  if (/Hidden Grotto|Grotto\s*#/i.test(s)) return resolveGrottoAnchor(`${s} ${tip}`);
  if (/^(?:TM|HM)\d+/i.test(s)) return resolveTmAnchor(s) || 'app-tms';
  if (/^[🛒🏛]/u.test(s) || /^🛒\s*(?:Mart:|PokéMarts\b|Unova\s+PokéMarts|Pokémon\s+League\s+Mart)/iu.test(s) || /\bBP\b/iu.test(s)) {
    const martAnc = resolveMartAnchor(s, tip, itemKey);
    if (martAnc) return martAnc;
    return 'app-econ';
  }
  if (/^[💎🔮]/u.test(s) && /₽|market|mall\s*nine|goldenrod|pwt/i.test(`${s} ${tip}`)) {
    const martAnc = resolveMartAnchor(s, tip, itemKey);
    if (martAnc) return martAnc;
  }
  if (/goldenrod/i.test(s)) {
    const martAnc = resolveMartAnchor(s, tip, itemKey);
    if (martAnc) return martAnc;
    return 'zone-1040';
  }
  if (/^(?:Mega Stone|Form Item|Key Tool|Costume|Evo Item|Battle Item|Stat\s*\/?\s*Training)\s*:/i.test(s)) {
    return itemKey ? ('ki-' + itemKey) : 'app-megastones';
  }
  if (!_MAP_TITLE_IDX) {
    const mapPairs = [];
    const seenFull = new Set();
    const seenBase = new Set();
    const entries = Object.entries(MAPS_META || {}).sort((a, b) => (Number(a[0]) >= 90000 ? 1 : 0) - (Number(b[0]) >= 90000 ? 1 : 0));
    for (const [zid, m] of entries) {
      const full = String(m.t || '').toLowerCase().replace(/[’‘]/g, "'").trim();
      if (!full) continue;
      if (!seenFull.has(full)) {
        seenFull.add(full);
        mapPairs.push([full, 'zone-' + zid, true]);
      }
      const base = full.split(/\s*[—–(]/)[0].trim();
      if (base.length >= 4 && base !== full && !seenBase.has(base)) {
        seenBase.add(base);
        mapPairs.push([base, 'zone-' + zid, false]);
      }
    }
    mapPairs.sort((a, b) => b[0].length - a[0].length);
    _MAP_TITLE_IDX = mapPairs;
  }
  const low = s.toLowerCase().replace(/[’‘]/g, "'");
  const bodyLow = low.replace(/^[^:]*:\s*/, '');
  const fullClean = bodyLow
    .replace(/^[^\w]+/, '')
    .replace(/\s*\[(?:hidden|later:[^\]]*)\]/gi, '')
    .replace(/\s*\(visible\s*&\s*hidden\)/gi, '')
    .replace(/\s*[×x]\s*\d+\s*$/i, '')
    .trim();
  const _wordBoundPrefix = (a, b) => a === b || a.startsWith(b + ' ') || a.startsWith(b + '(') || a.startsWith(b + '—') || a.startsWith(b + ',');
  const _wordBoundIn = (hay, needle) => {
    let idx = hay.indexOf(needle);
    while (idx !== -1) {
      const before = idx === 0 ? ' ' : hay[idx - 1];
      const after = idx + needle.length >= hay.length ? ' ' : hay[idx + needle.length];
      if (!/[a-z0-9]/.test(before) && !/[a-z0-9]/.test(after)) return true;
      idx = hay.indexOf(needle, idx + 1);
    }
    return false;
  };
  // Pass 1: exact match on full cleaned map title (preserves sub-maps like "(Inner)", "(B1F)", "— Summit Trail")
  if (fullClean.length >= 4) {
    for (const [ttl, anc] of _MAP_TITLE_IDX) {
      if (ttl === fullClean) return anc;
    }
  }
  const prefix = fullClean
    .split(/[—–·(\[]/)[0]
    .replace(/\s+(?:b?\d+f|inner|outer|grounds|lobby)\s*$/i, '')
    .trim();
  // Pass 2: exact match on base prefix, then word-bounded prefix match
  if (prefix.length >= 4) {
    for (const [ttl, anc] of _MAP_TITLE_IDX) {
      if (ttl === prefix) return anc;
    }
    for (const [ttl, anc] of _MAP_TITLE_IDX) {
      if (_wordBoundPrefix(ttl, prefix) || _wordBoundPrefix(prefix, ttl)) return anc;
    }
  }
  // Pass 3: word-bounded substring match (prevents "Route 2" matching "Route 20")
  for (const [ttl, anc] of _MAP_TITLE_IDX) {
    if (ttl.length >= 5 && _wordBoundIn(low, ttl)) return anc;
  }
  // Direct landmark, city, shop, and boss aliases
  if (/mall\s*nine|shopping\s*mall|diantha/i.test(s)) return 'zone-348';
  if (/pwt|world\s*tournament|battle\s*subway/i.test(s)) return 'ch-5';
  if (/castelia['’]?s?\s*park/i.test(s)) return 'zone-500';
  if (/castelia/i.test(s)) return 'ch-3';
  if (/lacunosa/i.test(s)) return 'zone-37002';
  if (/juniper['’]?s?\s*lab|nuvema/i.test(s)) return 'zone-389';
  if (/pok[eé]star|dawn\b/i.test(s)) return 'zone-448';
  if (/small\s*court|big\s*stadium|wattson|valerie|nimbasa/i.test(s)) return 'zone-62';
  if (/nacrene|steven/i.test(s)) return 'zone-16';
  if (/olivine/i.test(s)) return 'zone-1024';
  if (/embedded\s*tower|cianwood/i.test(s)) return 'zone-1079';
  if (/black\s*city|white\s*forest|plasma\s*frigate|alder|cynthia/i.test(s)) return 'ch-10';
  const bossM = low.match(/\b(cheren|roxie|burgh|elesa|clay|skyla|drayden|marlon|colress|ghetsis|iris|falkner|bugsy|whitney|morty|chuck|jasmine|pryce|clair|lance|red)\b/);
  if (bossM) return 'boss-' + bossM[1];
  const chM = s.match(/\bCh\.?\s*(\d{1,2})\b/i);
  if (chM) return 'ch-' + chM[1];
  const spM = s.match(/\bSplit\s*(\d{1,2})\b/i);
  if (spM) {
    const sn = Number(spM[1]);
    if (sn >= 1 && sn <= 9) return 'ch-' + sn;
    if (sn >= 10) return 'ch-10';
  }
  if (/PokéMart|Mart|Dept\.?\s*Store|Market/i.test(s)) return resolveMartAnchor(s, tip, itemKey) || 'app-econ';
  if (/Mega Stone|^[💎🔮🗝👗🧬⚔💊]/u.test(s)) return itemKey ? ('ki-' + itemKey) : 'app-megastones';
  return '';
}

function jumpToTrainerInGuide(anchorId, isZone) {
  closeGuideModal();
  if (!anchorId) return;
  scrollToAnchor(anchorId, {
    behavior: 'smooth',
    centerIfSmall: !isZone,
    flashClass: isZone ? 'warp-jump-hi' : 'tr-jump-hi',
    updateHash: true,
  });
}

let _trmLockedShellH = 0;

function switchTrainerModalDiff(mode) {
  const d = (mode === 'easy' || mode === 'challenge') ? mode : 'normal';
  const cur = gmHistory[gmHistory.length - 1];
  if (!cur || cur.t !== 'tr') { setDifficulty(d); return; }
  const gm = document.getElementById('guide-modal');
  const sh = gm ? gm.querySelector('.gm-shell') : null;
  if (sh) {
    const curH = sh.offsetHeight;
    if (curH > 120) _trmLockedShellH = Math.max(_trmLockedShellH, curH);
  }
  const gmBody = document.getElementById('gm-body');
  const trmScroll = gmBody ? gmBody.querySelector('.trm-team-scroll') : null;
  const st = Math.max(trmScroll ? (trmScroll.scrollTop || 0) : 0, gmBody ? (gmBody.scrollTop || 0) : 0);
  setDifficulty(d);
  const nextTid = resolveDifficultyTid(cur.tid, d, getTrainers());
  gmHistory.pop();
  openTrainerModal(nextTid, cur.hi || '', st, true);
}

function openTrainerModal(tid, highlightTmk, restoreScroll, keepShellHeight) {
  if (!keepShellHeight) _trmLockedShellH = 0;
  if (!coreReady || !trMonsReady || !dexReady) { Promise.all([ensureCoreLoaded(), ensureTrMonsLoaded(), ensureDexLoaded()]).then(() => openTrainerModal(tid, highlightTmk, restoreScroll, keepShellHeight)); return; }
  const tidStr = String(tid || '');
  const trainersMap = getTrainers();
  const tr = trainersMap[tidStr];
  if (!tr) return;

  const rawDiff = document.documentElement.dataset.diff;
  const globalDiff = (rawDiff === 'easy' || rawDiff === 'challenge') ? rawDiff : 'normal';
  const isChalNamed = /\(Challenge\)\s*$/i.test(String(tr.n || ''));
  const isNormNamed = /\(Normal\)\s*$/i.test(String(tr.n || ''));
  const hasPairedDiff = isChalNamed || isNormNamed;
  const activeDiff = isChalNamed ? 'challenge' : (isNormNamed && globalDiff === 'challenge' ? 'normal' : globalDiff);

  const allMons = getTrainerMons();
  const keys = (tr.k || []).filter(k => allMons[k]);
  const mons = keys.map(k => ({ k, tm: getScaledMon(allMons[k], activeDiff), p: DEX_BY_I[allMons[k].i] }));
  const scouting = computeTeamScouting(mons, TYPES, TYPE_EFF, hasPairedDiff);
  const badge = findTrainerBadge(tr, GYM_BADGES);
  const isMajorBoss = Boolean(badge) || Number(tr.p || 0) >= 3;
  const fmtMeta = getFormatMeta(tr.f, isMajorBoss);
  const roleBase = cleanTrainerRole(tr.r);
  const displayName = hasPairedDiff ? cleanTrainerName(tr.n) : String(tr.n || 'Trainer');
  const sprUri = (tr.s != null && TR_SPR_IMG[String(tr.s)]) ? TR_SPR_IMG[String(tr.s)] : 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';

  const tMini = (ti) => {
    const nm = TYPES[ti] || 'Normal';
    const u = TYPE_IMG[ti] || '';
    return u
      ? `<img class="t-img-sm" src="${u}" alt="${esc(nm)}" title="${esc(nm)}" decoding="sync">`
      : `<span class="t-pill" style="background:${TCOL[ti]};color:${TFG[ti]}">${esc(nm)}</span>`;
  };
  const catMini = (ci) => {
    const u = CAT_IMG[ci] || '';
    const l = CAT_LBL[ci] || 'Status';
    return u ? `<img class="cat-img-sm" src="${u}" alt="${esc(l)}" title="${esc(l)}" decoding="sync">` : esc(l);
  };

  const jumpBtns = [];
  if (tr.z && MAPS_META[String(tr.z)] && tr.a !== ('zone-' + tr.z)) {
    const _zmPins = MAPS_META[String(tr.z)].p || [];
    const _tidNum = Number(tidStr);
    const _baseNm = String(tr.n || '').toLowerCase().replace(/^(?:boss trainer|team plasma|team rocket|kimono girl)\s+/i, '').trim();
    const _hasTrainerOnMap = Boolean(tr.pin) || _zmPins.some(p =>
      (p.k === 'trainer' || p.k === 'event') && (
        Number(p.id) === _tidNum ||
        Number(p.tid) === _tidNum ||
        (_baseNm.length >= 3 && p.l && p.l.toLowerCase().includes(_baseNm))
      )
    );
    if (_hasTrainerOnMap) {
      jumpBtns.push(`<button type="button" class="gm-walk-btn is-sec" onclick="jumpToTrainerInGuide('zone-${tr.z}', true)" title="View Route Map"><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-map"/></svg><span>Route Map</span></button>`);
    }
  }
  if (tr.a) {
    const isZoneA = tr.a.startsWith('zone-') || tr.a.startsWith('boss-') || tr.a.startsWith('ch-');
    jumpBtns.push(`<button type="button" class="gm-walk-btn" onclick="jumpToTrainerInGuide('${esc(tr.a)}', ${isZoneA ? 'true' : 'false'})" title="Jump to this trainer in the Walkthrough"><svg class="ui-ic" aria-hidden="true"><use href="#ic-target"/></svg><span>Walkthrough</span><span class="gm-walk-arr" aria-hidden="true">→</span></button>`);
  }

  const _trCalcSvg = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="14.5 17.5 3 6 3 3 6 3 17.5 14.5"/><line x1="13" y1="19" x2="19" y2="13"/><line x1="16" y1="16" x2="20" y2="20"/><line x1="19" y1="21" x2="21" y2="19"/><polyline points="14.5 6.5 18 3 21 3 21 6 17.5 9.5"/><line x1="5" y1="14" x2="9" y2="18"/><line x1="7" y1="17" x2="4" y2="20"/><line x1="3" y1="19" x2="5" y2="21"/></svg>';
  const spanAceCard = mons.length >= 3 && mons.length % 2 === 1;

  const cardsHtml = mons.map(({ k, tm, p }, idx) => {
    if (!p) return '';
    const isHi = !!(highlightTmk && k === highlightTmk);
    const isAce = mons.length > 1 && idx === mons.length - 1;
    const isSpanAce = isAce && spanAceCard;
    const spr = (tm.sh ? (getShinyImg(p.s) || MON_IMG[p.s]) : MON_IMG[p.s]) || 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
    const monTint = (p.t && p.t.length && TCOL[p.t[0]]) ? TCOL[p.t[0]] : fmtMeta.accent;
    const abKey = (tm.ab || '').toLowerCase().replace(/[^a-z0-9]/g, '');
    const itKey = (tm.it || '').toLowerCase().replace(/[^a-z0-9]/g, '');
    const abRec = abKey ? ABILITIES_DB[abKey] : null;
    const itRec = itKey ? ITEMS_DB[itKey] : null;
    const abTip = abRec && abRec[1] ? `${tm.ab} — ${abRec[1]}` : `View Ability: ${tm.ab || ''}`;
    const itTip = itRec && itRec[3] ? `${tm.it} — ${itRec[3]}` : `View Held Item: ${tm.it || ''}`;
    const isMegaStone = Boolean(tm.it && (tm.mg || /(?:ite|ite\s+[xy])$/i.test(tm.it)));
    const itIc = (itKey && ITEM_ICONS[itKey])
      ? `<img class="trm-item-ic" src="${ITEM_ICONS[itKey]}" width="16" height="16" alt="">`
      : (tm.it
        ? `<svg class="ui-ic trm-item-svg ${isMegaStone ? 'is-mega' : ''}" aria-hidden="true"><use href="#ic-${isMegaStone ? 'mega' : 'bag'}"/></svg>`
        : '');
    const abSlot = tm.ab
      ? `<div class="trm-slot is-link" data-ab-link="${esc(abKey)}" title="${esc(abTip)}"><span class="trm-slot-lbl">Ability</span><span class="trm-slot-val"><span class="trm-slot-txt">${esc(tm.ab)}</span><span class="trm-slot-chev" aria-hidden="true">›</span></span></div>`
      : `<div class="trm-slot"><span class="trm-slot-lbl">Ability</span><span class="trm-slot-val is-none">—</span></div>`;
    const itSlot = tm.it
      ? `<div class="trm-slot is-link" data-item-link="${esc(itKey)}" title="${esc(itTip)}"><span class="trm-slot-lbl">Held Item</span><span class="trm-slot-val">${itIc}<span class="trm-slot-txt">${esc(tm.it)}</span><span class="trm-slot-chev" aria-hidden="true">›</span></span></div>`
      : `<div class="trm-slot"><span class="trm-slot-lbl">Held Item</span><span class="trm-slot-val is-none">None</span></div>`;

    const lvDelta = Number(tm.lvDelta || 0);
    const lvCls = lvDelta > 0 ? ' is-up' : (lvDelta < 0 ? ' is-dn' : '');
    const lvTitle = lvDelta !== 0 ? `Base Lv ${tm.baseLv} (${lvDelta > 0 ? '+' : ''}${lvDelta} Lv with current settings)` : `Level ${tm.lv}`;

    const aceTag = (isAce && tm.mg)
      ? '<span class="trm-badge trm-badge-mega"><svg class="ui-ic" aria-hidden="true"><use href="#ic-mega"/></svg>Mega Ace</span>'
      : (isAce
        ? '<span class="trm-badge trm-badge-ace">★ Ace</span>'
        : (tm.mg ? '<span class="trm-badge trm-badge-mega"><svg class="ui-ic" aria-hidden="true"><use href="#ic-mega"/></svg>Mega</span>' : ''));
    const shTag = tm.sh ? '<span class="trm-badge trm-badge-shiny" title="Guaranteed Shiny in battle!">✨ Shiny</span>' : '';
    const hiTag = isHi ? '<span class="trm-badge trm-badge-hi">Viewing</span>' : '';
    const natHint = formatNatureHint(tm.nat, tm.pi, tm.mi);
    const natHtml = natHint.boost
      ? `<span class="trm-nat" title="${esc(natHint.name)} Nature (${esc(natHint.summary)})"><b>${esc(natHint.name)}</b> <span class="trm-nat-mod"><em class="is-up">+${natHint.boost}</em><em class="is-dn">−${natHint.drop}</em></span></span>`
      : `<span class="trm-nat" title="${esc(natHint.name)} Nature (Neutral)"><b>${esc(natHint.name)}</b></span>`;

    const statsHtml = Array.isArray(tm.st) && tm.st.length >= 6
      ? `<div class="trm-stats" aria-label="Battle Stats">${STAT_LABELS.map((lbl, si) => {
          const val = tm.st[si] ?? '—';
          const bs = (tm.bs && tm.bs[si]) || (p.st && p.st[si]) || 0;
          const iv = (tm.iv && tm.iv[si] != null) ? tm.iv[si] : 0;
          const ev = (tm.ev && tm.ev[si]) || 0;
          const isP = si === tm.pi;
          const isM = si === tm.mi;
          const cls = isP ? ' is-plus' : (isM ? ' is-minus' : '');
          const arrow = isP ? '▲' : (isM ? '▼' : '');
          const evHtml = `<span class="trm-st-ev${ev > 0 ? '' : ' is-empty'}"${ev > 0 ? '' : ' aria-hidden="true"'}>${ev > 0 ? '+' + ev : '&nbsp;'}</span>`;
          return `<div class="trm-st-cell${cls}" title="${lbl}: ${val} (Base ${bs} · IV ${iv} · EV ${ev})">` +
            `<span class="trm-st-lbl">${lbl}${arrow}</span>` +
            `<span class="trm-st-val">${val}</span>` +
            evHtml +
            `</div>`;
        }).join('')}</div>`
      : '';

    const mvHtml = (tm.mvs || []).map(mid => {
      const mv = MOVES[mid];
      if (!mv) return '';
      const isVar = mv[3] === 1;
      const bp = mv[3] > 1 ? mv[3] : (isVar ? 'Var' : '—');
      const bpCls = isVar ? ' is-var' : (mv[3] <= 0 ? ' is-dash' : '');
      const acc = (mv[4] >= 1 && mv[4] <= 100) ? mv[4] + '%' : '—';
      const accCls = acc === '—' ? ' is-dash' : (mv[4] < 95 ? ' is-risky' : '');
      const isStab = mv[2] !== 0 && p.t.includes(mv[1]);
      const stabTag = isStab ? '<span class="trm-stab" title="1.5× Same-Type Attack Bonus">STAB</span>' : '';
      const mvTip = `${mv[0]} · ${TYPES[mv[1]] || ''} ${CAT_LBL[mv[2]] || ''} · BP ${bp} · Acc ${acc} · PP ${mv[5] || '—'}${mv[6] ? '\n' + mv[6] : ''}`;
      return `<div class="trm-mv" data-move-link="${mid}" title="${esc(mvTip)}">${tMini(mv[1])}<span class="trm-mv-nm"><span class="trm-mv-txt">${esc(mv[0])}</span>${stabTag}</span>${catMini(mv[2])}<span class="trm-mv-bp${bpCls}">${bp}</span><span class="trm-mv-acc${accCls}">${acc}</span></div>`;
    }).join('');

    const monDef = scouting.monDefenses[idx];
    const weakHtml = monDef && monDef.weakAll.length
      ? `<div class="trm-card-wk"><span class="trm-wk-k">Weak</span><div class="trm-wk-list">${monDef.weakAll.map(w =>
          `<span class="trm-wk-chip${w.mult >= 3.5 ? ' is-4x' : ''}" title="${esc(TYPES[w.ti])}: ${w.mult}× damage taken">${tMini(w.ti)}${w.mult >= 3.5 ? '<b>4×</b>' : ''}</span>`
        ).join('')}</div></div>`
      : `<div class="trm-card-wk"><span class="trm-wk-k">Weak</span><span class="trm-wk-none">No direct weaknesses</span></div>`;

    const slotBadge = `<span class="trm-slot-num" title="${idx === 0 && mons.length > 1 ? 'Lead Pokémon' : (isAce ? 'Ace Pokémon' : `Team Slot #${idx + 1}`)}">${idx === 0 && mons.length > 1 ? 'LEAD' : '#' + (idx + 1)}</span>`;

    const identityBlock = `<div class="trm-card-top">` +
      `<div class="trm-mon-ped" style="--mon-tcol:${monTint}">${slotBadge}<img class="trm-mon-spr" src="${spr}" width="52" height="52" alt="${esc(p.n)}"></div>` +
      `<div class="trm-mon-info">` +
      `<div class="trm-mon-nm"><span class="trm-mon-name">${esc(p.n)}</span><span class="trm-lv-pill${lvCls}" title="${esc(lvTitle)}">Lv&nbsp;${tm.lv}</span>${aceTag}${shTag}${hiTag}</div>` +
      `<div class="trm-mon-sub"><span class="trm-mon-types">${p.t.map(tMini).join('')}</span><span class="trm-sub-dot" aria-hidden="true"></span><span class="trm-bst">BST <b>${p.st[6]}</b></span><span class="trm-sub-dot" aria-hidden="true"></span>${natHtml}</div>` +
      `</div>` +
      `<button type="button" class="trm-calc-btn" onclick="event.stopPropagation();calcLoadTrainerMon('${esc(k)}')" title="Load ${esc(p.n)} into the Damage Calculator" aria-label="Load ${esc(p.n)} into the Damage Calculator">${_trCalcSvg}<span>Calc</span></button>` +
      `</div>`;

    if (isSpanAce) {
      return `<div class="trm-card trm-card-ace trm-card-span${isHi ? ' trm-card-hi' : ''}${tm.sh ? ' shiny-card' : ''}" data-trmon="${esc(k)}">` +
        `<div class="trm-span-left">${identityBlock}${statsHtml}<div class="trm-loadout">${abSlot}${itSlot}</div>${weakHtml}</div>` +
        `<div class="trm-span-right"><div class="trm-mv-hdr"><span>Moveset</span><span>Cat</span><span>Pwr</span><span>Acc</span></div><div class="trm-mvs">${mvHtml}</div></div>` +
        `</div>`;
    }

    return `<div class="trm-card${isAce ? ' trm-card-ace' : ''}${isHi ? ' trm-card-hi' : ''}${tm.sh ? ' shiny-card' : ''}" data-trmon="${esc(k)}">` +
      identityBlock +
      statsHtml +
      `<div class="trm-loadout">${abSlot}${itSlot}</div>` +
      `<div class="trm-mvs">${mvHtml}</div>` +
      weakHtml +
      `</div>`;
  }).join('');

  const trTrkKey = trkKeyForTid(tidStr);
  const trDone = isTrk(trTrkKey);

  // Header right-side Difficulty Switcher (only when trainer supports difficulty scaling)
  const navHtml = scouting.hasDiffScaling
    ? `<div class="trm-diff-seg" role="radiogroup" aria-label="Battle difficulty">` +
      `<button type="button" class="trm-diff-btn is-easy${activeDiff === 'easy' ? ' active' : ''}" role="radio" aria-checked="${activeDiff === 'easy'}" onclick="switchTrainerModalDiff('easy')">Easy</button>` +
      `<button type="button" class="trm-diff-btn is-normal${activeDiff === 'normal' ? ' active' : ''}" role="radio" aria-checked="${activeDiff === 'normal'}" onclick="switchTrainerModalDiff('normal')">Normal</button>` +
      `<button type="button" class="trm-diff-btn is-challenge${activeDiff === 'challenge' ? ' active' : ''}" role="radio" aria-checked="${activeDiff === 'challenge'}" onclick="switchTrainerModalDiff('challenge')">Challenge</button>` +
      `</div>`
    : '';

  const stages = trainerStages(Number(tid), activeDiff);
  const selectedStage = trainerProgress.get(Number(tid));
  const aces = stages.map(row => Math.max(...keys.map(k => getScaledMon(allMons[k], activeDiff, row.id).lv)));
  const progressHtml = stages.length ? `<label>Johto progress <select onchange="setTrainerStage(${Number(tid)},this.value)">
    <option value="">Reference levels · possible ace Lv ${Math.min(...aces)}–${Math.max(...aces)}</option>
    ${stages.map(r => `<option value="${r.id}" ${selectedStage === r.id ? 'selected' : ''}>${esc(r.label)}</option>`).join('')}
    </select></label>` : '';
  const lvRangeStr = scouting.minLv && scouting.minLv !== scouting.maxLv
    ? `Lv\u00a0${scouting.minLv}–${scouting.maxLv}`
    : `Lv\u00a0${scouting.maxLv}`;
  const firstDelta = mons.find(m => m.tm && m.tm.lvDelta)?.tm.lvDelta || 0;
  // Always rendered beside the level (invisible at ±0) so switching difficulty never reflows the hero
  const lvDeltaChip = firstDelta !== 0
    ? `<span class="trm-delta-pill ${firstDelta > 0 ? 'is-up' : 'is-dn'}" title="${firstDelta > 0 ? '+' : ''}${firstDelta} levels vs reference">${firstDelta > 0 ? '+' : '−'}${Math.abs(firstDelta)}\u00a0Lv</span>`
    : `<span class="trm-delta-pill is-zero" aria-hidden="true">+0\u00a0Lv</span>`;

  const badgeHtml = badge
    ? `<span class="trm-gym-badge" title="${esc(badge.name)} · ${esc(badge.region)} Gym #${badge.num || ''}"><i class="gb-art trm-badge-art gb-bg-${esc(badge.slug)}" role="img" aria-label="${esc(badge.name)}"></i><span>${esc(badge.name)}</span></span>`
    : `<span class="trm-tag trm-role-tag">${esc(roleBase)}</span>`;

  const locLine = tr.loc
    ? `<span class="trm-loc"><svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-pin"/></svg><span>${esc(tr.loc)}${tr.pin ? ` · Pin ${esc(tr.pin)}` : ''}</span></span>`
    : (tr.ch ? `<span class="trm-loc"><svg class="ui-ic ui-ic-sky" aria-hidden="true"><use href="#ic-compass"/></svg><span>${esc(tr.ch)}</span></span>` : '');

  const kpiItems = [
    `<span class="trm-kpi"><b>${scouting.count}</b> Pokémon</span>`,
    `<span class="trm-kpi"><b>${lvRangeStr}</b>${lvDeltaChip}</span>`,
    scouting.maxSpe > 0 ? `<span class="trm-kpi" title="Fastest Pokémon: ${esc(scouting.fastestName)} (${scouting.maxSpe} Speed)">Top Spe <b>${scouting.maxSpe}</b></span>` : '',
    scouting.avgBst > 0 ? `<span class="trm-kpi" title="Average Base Stat Total across team">Avg BST <b>${scouting.avgBst}</b></span>` : '',
  ].filter(Boolean).join('<span class="trm-kpi-sep" aria-hidden="true"></span>');

  const scoutWeakHtml = scouting.weaknesses.length
    ? scouting.weaknesses.map(w => {
        const tName = TYPES[w.ti] || '';
        const quadNames = w.targets.filter(t => t.mult >= 3.5).map(t => t.name);
        const dblNames = w.targets.filter(t => t.mult < 3.5).map(t => t.name);
        const tipParts = [];
        if (quadNames.length) tipParts.push(`4×: ${quadNames.join(', ')}`);
        if (dblNames.length) tipParts.push(`2×: ${dblNames.join(', ')}`);
        const tip = `${tName} hits ${w.count}/${scouting.count} team members (${tipParts.join(' · ')})`;
        return `<span class="trm-scout-chip${w.quadCount > 0 ? ' is-quad' : ''}" title="${esc(tip)}">${tMini(w.ti)}<span class="trm-scout-cnt">${w.count}/${scouting.count}</span>${w.quadCount > 0 ? '<span class="trm-scout-4x">4×</span>' : ''}</span>`;
      }).join('')
    : '<span class="trm-scout-none">Balanced coverage — no shared weaknesses</span>';

  const threatBadges = [
    scouting.hasMega ? '<span class="trm-threat-pill is-mega"><svg class="ui-ic" aria-hidden="true"><use href="#ic-mega"/></svg>Mega Evo</span>' : '',
    scouting.hasShiny ? '<span class="trm-threat-pill is-shiny">✨ Shiny</span>' : '',
    (scouting.minSpe > 0 && scouting.maxSpe > scouting.minSpe)
      ? `<span class="trm-threat-pill is-spe" title="Team Speed range: ${scouting.minSpe} to ${scouting.maxSpe} (Fastest: ${esc(scouting.fastestName)})"><svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bolt"/></svg>Spe ${scouting.minSpe}–${scouting.maxSpe}</span>`
      : '',
  ].filter(Boolean).join('');

  const scoutHtml = `<div class="trm-scout">` +
    `<div class="trm-scout-l"><span class="trm-scout-lbl">Team Weaknesses</span><div class="trm-scout-chips">${scoutWeakHtml}</div></div>` +
    (threatBadges ? `<div class="trm-scout-r">${threatBadges}</div>` : '') +
    `</div>`;

  const heroCbHtml = `<label class="trk-pill-lbl trk-cb-only trm-hero-cb${trDone ? ' trk-done' : ''}" onclick="event.stopPropagation()" title="Mark trainer defeated" aria-label="Mark trainer defeated">` +
    `<input type="checkbox" class="trk-cb" data-trk="${esc(trTrkKey)}"${trDone ? ' checked' : ''}></label>`;

  const body = `<div class="trm-head">` +
    `<div class="trm-hero${trDone ? ' trk-done' : ''}${isMajorBoss ? ' is-boss' : ''}" style="--trm-accent:${fmtMeta.accent}">` +
    `<div class="trm-ped"><img class="trm-spr" src="${sprUri}" width="54" height="54" decoding="sync" alt="${esc(displayName)}"></div>` +
    `<div class="trm-info">` +
    `<div class="trm-hero-top">${badgeHtml}<span class="trm-tag trm-fmt-tag ${fmtMeta.cls}">${esc(fmtMeta.label)}</span>${locLine}</div>` +
    `<div class="trm-kpi-row">${kpiItems}</div>${progressHtml}` +
    `</div>` +
    heroCbHtml +
    `</div>` +
    scoutHtml +
    `</div>` +
    `<div class="trm-team-scroll"><div class="trm-team${mons.length === 1 ? ' trm-team-1' : ''}">${cardsHtml}</div></div>`;

  const kicker = `${tr.ch ? tr.ch.toUpperCase() + ' · ' : ''}${fmtMeta.label.toUpperCase()} BATTLE`;
  const footActsHtml = jumpBtns.length
    ? `<div class="gm-foot-acts">${jumpBtns.join('')}</div>`
    : `<span class="trm-foot-kbd"><kbd>Esc</kbd> Close</span>`;
  const footHtml = `<div class="gm-modal-foot trm-foot">` +
    `<span class="trm-foot-hint"><svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bulb"/></svg><span>Click any Pokémon, Ability, Held Item, or Move to inspect full details</span></span>` +
    footActsHtml +
    `</div>`;
  _showGuideModal(kicker, displayName, body, {t: 'tr', tid: tidStr, hi: highlightTmk || ''}, 'tr', restoreScroll, navHtml, footHtml);
  if (_trmLockedShellH > 0) {
    const gmEl = document.getElementById('guide-modal');
    const shEl = gmEl ? gmEl.querySelector('.gm-shell') : null;
    if (shEl) shEl.style.height = _trmLockedShellH + 'px';
  }
}

let _dexAnimToken = 0;
let _dexRomAnimTimer = 0;
let _dexRomAnimState = null;

function _stopDexRomAnim() {
  if (_dexRomAnimTimer) { clearTimeout(_dexRomAnimTimer); _dexRomAnimTimer = 0; }
  _dexRomAnimState = null;
}

function _drawRomAnimFrame(st) {
  if (!st || !st.cvs || !st.cvs.isConnected) { _stopDexRomAnim(); return; }
  const { anim, ctx, imgData, isShiny, seqIdx } = st;
  const fi = anim.seq[seqIdx][0];
  const frame = anim.frames[fi];
  if (!frame) return;
  const pal = isShiny ? anim.palS : anim.palN;
  const out = imgData.data;
  const nBytes = frame.length;
  for (let i = 0, p = 0; i < nBytes; i++) {
    const bv = frame[i];
    const c0 = bv & 0xF;
    if (c0) {
      const q = c0 * 3;
      out[p] = pal[q]; out[p + 1] = pal[q + 1]; out[p + 2] = pal[q + 2]; out[p + 3] = 255;
    } else {
      out[p + 3] = 0;
    }
    p += 4;
    const c1 = bv >> 4;
    if (c1) {
      const q = c1 * 3;
      out[p] = pal[q]; out[p + 1] = pal[q + 1]; out[p + 2] = pal[q + 2]; out[p + 3] = 255;
    } else {
      out[p + 3] = 0;
    }
    p += 4;
  }
  ctx.putImageData(imgData, 0, 0);
}

function _startDexRomAnim(cvs, img, monKey, anim, isShiny) {
  _stopDexRomAnim();
  if (!cvs || !cvs.isConnected || !anim) return;
  cvs.width = anim.w;
  cvs.height = anim.h;
  const ctx = cvs.getContext('2d');
  if (!ctx) return;
  const imgData = ctx.createImageData(anim.w, anim.h);
  const st = { monKey, anim, cvs, ctx, imgData, isShiny, seqIdx: 0 };
  _dexRomAnimState = st;
  if (img) img.hidden = true;
  cvs.hidden = false;
  const step = () => {
    if (_dexRomAnimState !== st || !cvs.isConnected) return;
    _drawRomAnimFrame(st);
    const dur = anim.seq[st.seqIdx][1] || 100;
    st.seqIdx = (st.seqIdx + 1) % anim.seq.length;
    _dexRomAnimTimer = setTimeout(step, dur);
  };
  step();
}

function _applyDexHeroSprite(btn, isShiny) {
  if (!btn) return;
  const img = btn.querySelector('#dex-hero-spr-img');
  const cvs = btn.querySelector('#dex-hero-spr-cvs');
  const lbl = btn.querySelector('#dex-hero-spr-lbl');
  const monName = btn.dataset.monName || '';
  const monKey = btn.dataset.monKey || '';
  btn.dataset.shiny = isShiny ? '1' : '0';
  btn.setAttribute('aria-pressed', isShiny ? 'true' : 'false');
  btn.classList.toggle('shiny-box', isShiny);
  if (lbl) {
    lbl.innerHTML = isShiny
      ? replaceUiEmojis('✨ Shiny')
      : 'Normal';
  }
  // Instant 0ms in-place palette swap if the genuine ROM B2ST animation is already playing!
  if (_dexRomAnimState && _dexRomAnimState.monKey === monKey && cvs && !cvs.hidden) {
    _dexRomAnimState.isShiny = isShiny;
    _drawRomAnimFrame(_dexRomAnimState);
    return;
  }
  _stopDexRomAnim();
  if (cvs) cvs.hidden = true;
  if (img) img.hidden = false;

  const fallbackUri = (isShiny ? (getShinyImg(monKey) || MON_IMG[monKey]) : MON_IMG[monKey]) ||
    'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
  if (img) {
    img.src = fallbackUri;
    img.alt = monName + (isShiny ? ' Shiny' : '');
  }
  const tok = ++_dexAnimToken;
  if (isShiny && !isShinyPackReady()) {
    ensureShinyPackLoaded().then(() => {
      if (tok !== _dexAnimToken || !img || !img.isConnected || img.hidden) return;
      if (img.src.includes('/shiny/') || img.src.startsWith('data:')) {
        const u = getShinyImg(monKey);
        if (u && !img.src.endsWith('.gif')) img.src = u;
      }
    }).catch(() => {});
  }
  // Priority 1: 100% genuine in-game Boundless Black 2 Redux B2ST pixel-art animation from ROM!
  if (hasRomAnimation(monKey)) {
    loadRomAnimation(monKey).then(anim => {
      if (tok !== _dexAnimToken || !cvs || !cvs.isConnected) return;
      if (anim) _startDexRomAnim(cvs, img, monKey, anim, isShiny);
    }).catch(() => {});
    return;
  }
  // Priority 2: Authentic Gen 5 DS pixel-art `gen5ani` GIF for vanilla Gen 1-5 species
  resolveAnimatedSpriteUrl(monName, isShiny).then(animUrl => {
    if (tok !== _dexAnimToken || !img || !img.isConnected) return;
    if (animUrl) img.src = animUrl;
    resolveAnimatedSpriteUrl(monName, !isShiny).catch(() => {});
  }).catch(() => {});
}
function toggleDexModalShiny(btn) {
  if (!btn) return;
  const nextShiny = btn.dataset.shiny !== '1';
  _applyDexHeroSprite(btn, nextShiny);
}

/** Last 4 level-up moves known at `lv` (Gen 5 wild/static battle loadout). */
function movesAtLevel(p, lv) {
  const cap = Math.max(1, Number(lv) || 1);
  const ids = (p && p.ls ? p.ls : [])
    .filter((x) => Number(x[0]) <= cap && Number(x[1]) > 0)
    .map((x) => Number(x[1]));
  // Keep the most recently learned unique moves (FIFO stack of 4)
  const stack = [];
  for (const mid of ids) {
    const at = stack.indexOf(mid);
    if (at >= 0) stack.splice(at, 1);
    stack.push(mid);
    if (stack.length > 4) stack.shift();
  }
  return stack;
}

/**
 * Open a Pokédex sheet with the encounter moveset for a static / gift / wild legendary,
 * matching the trainer-Pokémon battle tab.
 * opts: { lv, zone, place, kind, cat, hint, title }
 */
function openStaticEncounterModal(pidx, opts, restoreScroll) {
  ensureShinyPackLoaded().catch(() => {});
  if (!coreReady || !dexReady) {
    Promise.all([ensureCoreLoaded(), ensureDexLoaded()]).then(() => openStaticEncounterModal(pidx, opts, restoreScroll));
    return;
  }
  const p = DEX_BY_I[pidx];
  if (!p) return;
  const o = opts || {};
  const lvRaw = o.lv;
  const lvNum = typeof lvRaw === 'number' ? lvRaw : parseInt(String(lvRaw || '').replace(/[^\d].*$/, ''), 10);
  const lv = Number.isFinite(lvNum) && lvNum > 0 ? lvNum : 0;
  const kind = o.kind === 'gift' || o.kind === 'egg' ? 'gift' : 'static';
  const zone = String(o.zone || o.place || o.tr || '').trim();
  const cat = String(o.cat || (kind === 'gift' ? 'Gift Pokémon' : 'Static Encounter')).trim();
  const title = String(o.title || cat).trim();
  const mvs = lv > 0 ? movesAtLevel(p, lv) : movesAtLevel(p, 100).slice(-4);
  const payload = {
    kind,
    tr: zone || title,
    title,
    md: zone || title,
    lv: lv || (kind === 'gift' ? 1 : 50),
    mvs,
    bs: (p.st || []).slice(0, 6),
    ab: (p.ab && p.ab[0]) || '',
    hint: o.hint || '',
    isEgg: o.kind === 'egg' || !!o.isEgg,
    cat,
  };
  openDexModal(p.i, '', restoreScroll, payload);
}

function openStaticFromAtlasPin(zid, pinIdx) {
  const pins = getActiveMapPins(zid);
  const p = pins && pins[pinIdx];
  if (!p || (p.k !== 'static' && p.k !== 'gift')) return;
  const lbl = cleanPin(p.l || '');
  const m = lbl.match(/^(?:Static|Gift)\s*:\s*(.+?)(?:\s*\((?:Lv\.?\s*)?(\d+)(?:\s*[–-]\s*\d+)?\))?\s*$/i);
  const name = (m ? m[1] : lbl.replace(/^(?:Static|Gift)\s*:\s*/i, '')).trim();
  const lv = m && m[2] ? Number(m[2]) : 0;
  const nk = name.toLowerCase().replace(/[^a-z0-9]+/g, '');
  let pidx = (DEX_BY_NAME && (DEX_BY_NAME[nk] || DEX_BY_NAME[name] || DEX_BY_NAME[name.toLowerCase()])) || 0;
  if (!pidx) {
    const hit = (DEX || []).find((d) => d.n === name || String(d.n).toLowerCase() === name.toLowerCase());
    if (hit) pidx = hit.i;
  }
  if (!pidx) return;
  openStaticEncounterModal(pidx, {
    lv,
    zone: cleanPin(p.s || '') || undefined,
    kind: p.k,
    cat: p.k === 'gift' ? 'Gift Pokémon' : 'Static Encounter',
    hint: cleanPin(p.s || ''),
    title: p.k === 'gift' ? 'Gift Pokémon' : 'Static Encounter',
  });
}

function openStaticFromLegCard(card) {
  if (!card) return;
  const pidx = Number(card.dataset.dex);
  if (!pidx) return;
  let lv = Number(card.dataset.staticLv);
  if (!Number.isFinite(lv) || lv <= 0) {
    const pill = (card.querySelector('.gp-lv-pill')?.textContent || '').trim();
    const m = pill.match(/Lv\.?\s*(\d+)/i);
    lv = m ? Number(m[1]) : 0;
  }
  const zoneAttr = (card.dataset.staticZone || '').trim();
  const catEl = card.querySelector('.dex-cat');
  let zone = zoneAttr;
  let cat = (card.dataset.staticCat || '').trim();
  if (catEl) {
    const raw = catEl.textContent.replace(/^📍\s*/, '').trim();
    const parts = raw.split(/\s*·\s*/);
    if (!zone) zone = (parts[0] || '').trim();
    if (!cat) cat = (parts[1] || card.querySelector('.leg-cat-tag')?.textContent || '').trim();
  }
  const kind = (card.dataset.staticKind || card.dataset.cat || 'static').toLowerCase();
  const hint = (card.querySelector('.dex-desc-snip')?.getAttribute('title') || card.querySelector('.dex-desc-snip')?.textContent || '').trim();
  openStaticEncounterModal(pidx, { lv, zone, cat, kind, hint, title: cat || 'Static Encounter' });
}

function openDexModal(pidx, trMonKey, restoreScroll, customMon) {
  ensureShinyPackLoaded().catch(() => {});
  const needExtras = !getTutorsSync() || !getWildHeldSync();
  if (!coreReady || !dexReady || (trMonKey && !trMonsReady) || needExtras) {
    Promise.all([
      ensureCoreLoaded(),
      ensureDexLoaded(),
      trMonKey ? ensureTrMonsLoaded() : Promise.resolve(),
      ensureTutorsLoaded().catch(() => null),
      ensureWildHeldLoaded().catch(() => null),
    ]).then(() => openDexModal(pidx, trMonKey, restoreScroll, customMon));
    return;
  }
  const rawTm = trMonKey ? getTrainerMons()[trMonKey] : null;
  const tm = rawTm ? getScaledMon(rawTm) : (customMon || null);
  if (tm && trMonKey) tm._slot = trMonKey.split(':')[1] || '';
  const p = DEX_BY_I[pidx] || (tm ? DEX_BY_I[tm.i] : null);
  if (!p) return;
  const gm = document.getElementById('guide-modal');
  const alreadyDex = isModalOpen(gm) && gm.dataset.mtype === 'dex';
  const hasAct = Boolean(tm && (tm.mvs || []).length);
  const wantTab = hasAct ? 'act' : (alreadyDex ? _dexActiveTab : 'ls');
  const sheet = renderDexSheet(p, tm, wantTab);
  _dexActiveTab = sheet.activeTab;
  const isGift = Boolean(tm && tm.kind === 'gift');
  const isStatic = Boolean(tm && tm.kind === 'static');
  const isParty = Boolean(tm && tm.kind === 'party');
  const kicker = isGift
    ? `MYSTERY GIFT${tm.isEgg ? ' EGG' : ''}`
    : isStatic
      ? String(tm.cat || tm.title || 'STATIC ENCOUNTER').toUpperCase()
      : isParty
        ? `${String(tm.tr || 'ACTIVE PARTY').toUpperCase()} · ${String(tm.nat || 'HARDY').toUpperCase()}`
        : (tm
          ? `${tm.tr.toUpperCase()} · ${tm.md.toUpperCase()}`
          : (p.ct ? p.ct.toUpperCase() : 'POKÉDEX'));
  const title = isGift
    ? `${p.n} — Lv ${tm.lv || 1}${tm.isEgg ? ' (Egg)' : ''}`
    : isStatic
      ? `${p.n} — Lv ${tm.lv || '?'}${tm.md ? ` · ${tm.md}` : ''}`
      : isParty
        ? `${tm.nick && tm.nick !== p.n ? `${tm.nick} (${p.n})` : p.n} — Lv ${tm.lv || 50}`
        : (tm ? `${p.n} — Lv ${tm.lv}` : `#${String(p.d).padStart(3,'0')} ${p.n}`);
  _showGuideModal(kicker, title, sheet.body, {t: 'dex', i: p.i, tr: trMonKey || '', cm: customMon ? tm : null}, 'dex', restoreScroll, renderDexNavBars(p, tm), sheet.foot);
  const heroSprBtn = document.getElementById('dex-hero-spr-btn');
  if (heroSprBtn) _applyDexHeroSprite(heroSprBtn, Boolean(tm && tm.sh));
  balanceDexSheetCols();
  requestAnimationFrame(balanceDexSheetCols);
}

const _DEX_FORM_SUFFIX = {
  1291: 'Combat', 1292: 'Blaze', 1293: 'Aqua',
  1440: 'Male', 1441: 'Female',
  1491: 'Curly', 1492: 'Droopy', 1493: 'Stretchy',
  1500: 'Single Strike', 1501: 'Rapid Strike',
};
function _displayDexName(p) {
  if (!p) return '';
  const suf = _DEX_FORM_SUFFIX[p.i];
  return suf ? `${p.n} (${suf})` : p.n;
}
function _gmMonTileHtml(p, metaBadgeHtml, extraAttr) {
  const dispNm = _displayDexName(p);
  const spr = MON_IMG[p.s] || 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
  const typeBadges = (p.t || []).map(ti => `<img class="t-img-sm gm-tile-type" src="${TYPE_IMG[ti]}" alt="${TYPES[ti]}" title="${TYPES[ti]}" decoding="sync">`).join('');
  return `<div class="gm-mon-tile" data-dex="${p.i}" data-q="${esc(dispNm.toLowerCase())}"${extraAttr || ''}>` +
    `<img class="gm-tile-spr" src="${spr}" alt="${esc(dispNm)}" decoding="sync">` +
    `<div class="gm-mon-tile-info">` +
    `<div class="gm-mon-tile-top"><span class="gm-mon-tile-nm" title="${esc(dispNm)}">${esc(dispNm)}</span>${metaBadgeHtml || ''}</div>` +
    `<div class="gm-mon-tile-sub">${typeBadges}</div>` +
    `</div></div>`;
}
function _gmFilterList(inp) {
  const root = inp && inp.closest('.gm-comp-sec');
  if (!root) return;
  const q = String(inp.value || '').trim().toLowerCase();
  const activeTab = root.dataset.activeTab || 'all';
  const items = root.querySelectorAll('[data-gm-item]');
  let shown = 0;
  items.forEach(el => {
    const tabOk = activeTab === 'all' || (el.dataset.gmTab || '') === activeTab;
    const qOk = !q || (el.dataset.q || '').includes(q);
    const vis = tabOk && qOk;
    el.hidden = !vis;
    if (vis) shown++;
  });
  const emptyEl = root.querySelector('.gm-empty-state');
  if (emptyEl) emptyEl.hidden = shown > 0;
  const sc = root.querySelector('.gm-list-scroll');
  if (sc) { sc.scrollTop = 0; _updateOneScrollEdge(sc); }
}
function _gmSwitchCompTab(btn, tabKey) {
  const root = btn && btn.closest('.gm-comp-sec');
  if (!root) return;
  root.dataset.activeTab = tabKey;
  root.querySelectorAll('.gm-seg-btn').forEach(b => {
    const on = b === btn;
    b.classList.toggle('active', on);
    b.setAttribute('aria-selected', on ? 'true' : 'false');
  });
  const inp = root.querySelector('.gm-search-inp');
  if (inp) _gmFilterList(inp);
  else {
    const items = root.querySelectorAll('[data-gm-item]');
    let shown = 0;
    items.forEach(el => {
      const vis = tabKey === 'all' || (el.dataset.gmTab || '') === tabKey;
      el.hidden = !vis;
      if (vis) shown++;
    });
    const emptyEl = root.querySelector('.gm-empty-state');
    if (emptyEl) emptyEl.hidden = shown > 0;
    const sc = root.querySelector('.gm-list-scroll');
    if (sc) { sc.scrollTop = 0; _updateOneScrollEdge(sc); }
  }
}

let _TM_BY_MID = null;
function _getTmIndexForMid(mid) {
  if (!_TM_BY_MID) {
    _TM_BY_MID = {};
    for (const [k, t] of Object.entries(TM_STD || {})) {
      if (t && t[3]) (_TM_BY_MID[t[3]] = _TM_BY_MID[t[3]] || []).push({ ext: false, bit: Number(k), code: t[0] });
    }
    for (const [k, t] of Object.entries(TM_EXT || {})) {
      if (t && t[3]) (_TM_BY_MID[t[3]] = _TM_BY_MID[t[3]] || []).push({ ext: true, bit: Number(k), code: t[0] });
    }
  }
  return _TM_BY_MID[mid] || [];
}

function openItemModal(itemKey, restoreScroll) {
  if (!coreReady || !dexReady) { Promise.all([ensureCoreLoaded(), ensureDexLoaded()]).then(() => openItemModal(itemKey, restoreScroll)); return; }
  const ik = String(itemKey || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]/g, '');
  const it = ITEMS_DB[ik];
  if (!it) return;
  const [nm, prRx, prBs, desc, srcs, tmMid, megaPidx] = it;
  const ic = ITEM_ICONS[ik] ? `<div class="gm-item-ped"><img src="${ITEM_ICONS[ik]}" alt="${esc(nm)}" decoding="sync"></div>` : '';
  const prPill = prRx > 0
    ? (prRx !== prBs
        ? `<span class="gm-meta-pill is-price"><span class="gm-price-old">₽${prBs.toLocaleString()}</span> ₽${prRx.toLocaleString()}</span>`
        : `<span class="gm-meta-pill is-price">₽${prRx.toLocaleString()}</span>`)
    : '<span class="gm-meta-pill is-muted">World / Event Only</span>';
  let extraHtml = '';
  if (megaPidx && DEX_BY_I[megaPidx]) {
    const mp = DEX_BY_I[megaPidx];
    const mUri = MON_IMG[mp.s] || 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
    extraHtml += `<div class="gm-mega-card" data-dex="${mp.i}">` +
      `<div class="gm-mega-l">` +
      `<img class="gm-mega-spr" src="${mUri}" alt="${esc(mp.n)}" decoding="sync">` +
      `<div style="min-width:0">` +
      `<div class="gm-mega-k">💎 Mega Evolution Target</div>` +
      `<div class="gm-mega-nm">${esc(mp.n)}</div>` +
      `<div class="gm-mega-sub">${mp.t.map(tpill).join('')}<span>BST <b>${mp.st[6]}</b> · ${esc(mp.ab[0] || '')}</span></div>` +
      `</div></div>` +
      `<span class="gm-mega-cta">Inspect →</span></div>`;
  }
  if (tmMid && MOVES[tmMid]) {
    const mv = MOVES[tmMid];
    const bp = mv[3] > 1 ? mv[3] : (mv[3] === 1 ? 'Var' : '—');
    const acc = (mv[4] >= 1 && mv[4] <= 100) ? mv[4] + '%' : '—';
    const _normD = (s) => String(s || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
    const _d1 = _normD(desc), _d2 = _normD(mv[6]);
    const _isDupDesc = !_d2 || _d1 === _d2 || (_d1.slice(0, 32) === _d2.slice(0, 32));
    const mvDesc = _isDupDesc ? '' : mv[6];
    extraHtml += `<div class="gm-comp-card gm-tm-link-card" data-move-link="${tmMid}">` +
      `<div class="gm-mv-head">` +
      `<div class="gm-mv-badges">${tpill(mv[1])} ${catImg(mv[2])}<span class="gm-tm-mv-nm">Teaches <b>${esc(mv[0])}</b></span></div>` +
      `<div class="gm-mv-stats-inline">` +
      `<span class="gm-stat-chip"><span>BP</span><b>${bp}</b></span>` +
      `<span class="gm-stat-chip"><span>Acc</span><b>${acc}</b></span>` +
      `<span class="gm-stat-chip"><span>PP</span><b>${mv[5] || '—'}</b></span>` +
      `<span class="gm-link-cta">Inspect Move →</span>` +
      `</div></div>` +
      (mvDesc ? `<p class="gm-effect-txt gm-effect-sub">${esc(mvDesc)}</p>` : '') + `</div>`;
  }
  const srcItems = srcs.map(s => {
    const raw = String(s || '').trim();
    const parts = raw.split('||');
    const st = (parts[0] || '').trim();
    const fullTip = (parts[1] || '').trim();
    const cleanLead = st.replace(/^[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}\uFE0F\s]+/u, '').trim();
    const colon = cleanLead.indexOf(':');
    const bracketIdx = cleanLead.search(/[\[(]/);
    const hasPrefix = colon > 0 && colon < 22 && (bracketIdx < 0 || colon < bracketIdx);
    const prefix = hasPrefix ? cleanLead.slice(0, colon).trim() : '';
    let bodyTxt = hasPrefix ? cleanLead.slice(colon + 1).trim() : cleanLead;

    // Detect clean semantic source kind (check explicit prefix first; use /u alternation for surrogate-pair emojis!)
    const isGrotto = /^hidden grotto/i.test(cleanLead) || /^(?:🌿|🌳)/u.test(st);
    const isHidden = !isGrotto && (/^hidden$/i.test(prefix) || /\[Hidden\]/i.test(bodyTxt));
    const isPickup = !isGrotto && !isHidden && /^pickup$/i.test(prefix);
    const isShop = !isGrotto && !isHidden && !isPickup && (
      /^mart$|^shop$|^vendor$|^bp$/i.test(prefix) ||
      /^(?:🛒|🏪|🏬|🏛)/u.test(st) ||
      /\b(?:PokéMart|Department Store|Dept\.|Shopping Mall|PWT)\b/i.test(cleanLead)
    );
    const isSpecial = !isShop && !isHidden && !isPickup && !isGrotto && (
      /^(?:⭐|🎁|🤝|💎|🔮|🗝|👗|🧬|⚔|💊|🪶)/u.test(st) ||
      /\b(?:Gift|Reward|Mega|Boss|Trade|Event)\b/i.test(cleanLead)
    );

    const cat = isShop ? 'shop' : (isSpecial ? 'special' : 'world');
    let badgeLbl = 'World';
    let badgeCls = 'is-world';
    let badgeIc = 'map';
    if (isShop) { badgeLbl = 'Mart'; badgeCls = 'is-mart'; badgeIc = 'mart'; }
    else if (isHidden) { badgeLbl = 'Hidden'; badgeCls = 'is-hidden'; badgeIc = 'search'; }
    else if (isGrotto) { badgeLbl = 'Grotto'; badgeCls = 'is-grotto'; badgeIc = 'grotto'; }
    else if (isPickup) { badgeLbl = 'Pickup'; badgeCls = 'is-pickup'; badgeIc = 'bag'; }
    else if (isSpecial) {
      badgeLbl = /^💎/.test(st) ? 'Mega' : (/Gift|Reward/i.test(cleanLead) ? 'Gift' : 'Event');
      badgeCls = 'is-special';
      badgeIc = /^💎/.test(st) ? 'mega' : 'gift';
    }

    // Strip redundant "[Hidden]" tag when badge already says Hidden
    bodyTxt = bodyTxt.replace(/\s*\[Hidden\]/gi, '').trim();

    // Extract trailing quantity (e.g. "×3") into a crisp tabular pill
    let qtyTxt = '';
    const qtyM = bodyTxt.match(/\s*(×\s*\d+)\s*$/);
    if (qtyM) {
      qtyTxt = qtyM[1].replace(/\s+/g, '');
      bodyTxt = bodyTxt.slice(0, qtyM.index).trim();
    }

    // Split parenthetical subtitle or em-dash subtitle cleanly for fast scanning
    let mainTitle = bodyTxt;
    let subTitle = '';
    const parenM = bodyTxt.match(/^(.+?)\s*\(([^()]{3,})\)\s*$/);
    if (parenM && parenM[1].trim().length >= 3) {
      mainTitle = parenM[1].trim();
      subTitle = parenM[2].trim();
    } else if (bodyTxt.includes(' — ')) {
      const idxDash = bodyTxt.indexOf(' — ');
      mainTitle = bodyTxt.slice(0, idxDash).trim();
      subTitle = bodyTxt.slice(idxDash + 3).trim();
    }
    if (fullTip && fullTip !== mainTitle && fullTip !== bodyTxt && !subTitle && mainTitle.endsWith('…')) {
      mainTitle = fullTip;
    }

    const anc = _resolveItemSourceAnchor(st, ik, fullTip) || (fullTip ? _resolveItemSourceAnchor(fullTip, ik, st) : '');
    const jumpAttr = anc ? ` data-guide-jump="${esc(anc)}"` : '';
    const linkCls = anc ? ' is-link' : '';
    const tipAttr = (fullTip && fullTip !== mainTitle && fullTip !== subTitle) ? ` title="${esc(fullTip)}"` : '';
    const badgeHtml = `<span class="gm-loc-badge ${badgeCls}"><svg class="ui-ic" aria-hidden="true"><use href="#ic-${badgeIc}"/></svg><span>${badgeLbl}</span></span>`;
    const subHtml = subTitle ? `<span class="gm-loc-sub">${esc(subTitle)}</span>` : '';
    const rightHtml = (qtyTxt || anc)
      ? `<span class="gm-loc-right">${qtyTxt ? `<span class="gm-loc-qty">${esc(qtyTxt)}</span>` : ''}${anc ? '<span class="gm-loc-arrow" aria-hidden="true">→</span>' : ''}</span>`
      : '';
    return {
      cat,
      anc,
      html: `<div class="gm-loc-row${linkCls}" data-gm-item="1" data-gm-tab="${cat}" data-q="${esc((st + ' ' + fullTip).toLowerCase())}"${jumpAttr}${tipAttr}>` +
        `${badgeHtml}<div class="gm-loc-txt"><span class="gm-loc-name">${esc(mainTitle)}</span>${subHtml}</div>${rightHtml}</div>`
    };
  });
  const primaryItemAnc = (srcItems.find(x => x.anc && !x.anc.startsWith('app-')) || srcItems.find(x => x.anc))?.anc || '';
  const shopCnt = srcItems.filter(x => x.cat === 'shop').length;
  const worldCnt = srcItems.filter(x => x.cat === 'world').length;
  const specCnt = srcItems.filter(x => x.cat === 'special').length;
  const nonEmptyCats = [shopCnt > 0, worldCnt > 0, specCnt > 0].filter(Boolean).length;
  const itemTabs = nonEmptyCats > 1
    ? `<div class="gm-seg-bar" role="tablist">` +
      `<button type="button" class="gm-seg-btn active" role="tab" aria-selected="true" onclick="_gmSwitchCompTab(this,'all')">All <span>${srcItems.length}</span></button>` +
      (shopCnt ? `<button type="button" class="gm-seg-btn" role="tab" aria-selected="false" onclick="_gmSwitchCompTab(this,'shop')">Shops <span>${shopCnt}</span></button>` : '') +
      (worldCnt ? `<button type="button" class="gm-seg-btn" role="tab" aria-selected="false" onclick="_gmSwitchCompTab(this,'world')">Pickups <span>${worldCnt}</span></button>` : '') +
      (specCnt ? `<button type="button" class="gm-seg-btn" role="tab" aria-selected="false" onclick="_gmSwitchCompTab(this,'special')">Gifts &amp; Events <span>${specCnt}</span></button>` : '') +
      `</div>`
    : `<div class="gm-sec-ttl">📍 Where to Find / Buy <span class="gm-sec-cnt">${srcItems.length}</span></div>`;
  const itemSearch = srcItems.length >= 6
    ? `<input type="search" class="gm-search-inp" placeholder="Filter locations…" oninput="_gmFilterList(this)" aria-label="Filter item locations">`
    : '';
  const srcSecHtml = srcItems.length
    ? `<div class="gm-comp-sec" data-active-tab="all">` +
      `<div class="gm-comp-toolbar">${itemTabs}${itemSearch}</div>` +
      `<div class="sc-shell gm-list-shell gm-list-clean"><div class="gm-loc-rows gm-list-scroll sc-mask-y">${srcItems.map(x => x.html).join('')}<div class="gm-empty-state" hidden>No matching locations.</div></div></div>` +
      `</div>`
    : `<div class="gm-empty-box">Obtained via story events, gifts, or NPCs — check chapter checklists &amp; maps.</div>`;
  const body = `<div class="gm-comp-card gm-item-hero">` +
    `${ic}<div class="gm-item-info">` +
    `<p class="gm-effect-txt">${esc(desc || 'In-game item.')}</p>` +
    `<div class="gm-price-row">${prPill}${srcs.length ? `<span class="gm-meta-pill">${srcs.length} ${srcs.length === 1 ? 'Location' : 'Locations'}</span>` : ''}</div>` +
    `</div></div>` +
    extraHtml +
    srcSecHtml;
  const itemFootHtml = primaryItemAnc
    ? `<div class="gm-modal-foot"><span class="trm-foot-hint"><svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bulb"/></svg><span>Click any location above to jump directly to its map or section</span></span><div class="gm-foot-acts"><button type="button" class="gm-walk-btn" onclick="jumpToGuideAnchor('${esc(primaryItemAnc)}')" title="Jump to primary location in the Walkthrough"><svg class="ui-ic" aria-hidden="true"><use href="#ic-target"/></svg><span>Walkthrough</span><span class="gm-walk-arr" aria-hidden="true">→</span></button></div></div>`
    : '';
  _showGuideModal('ITEM DIRECTORY', nm, body, {t: 'item', k: ik}, 'item', restoreScroll, '', itemFootHtml);
}

function openMoveModal(mid, restoreScroll, _sprTried) {
  if (!coreReady || !dexReady || (!isSpritePackReady() && !_sprTried)) { Promise.all([ensureCoreLoaded(), ensureDexLoaded(), ensureSpritePackLoaded()]).then(() => openMoveModal(mid, restoreScroll, true)); return; }
  const mv = MOVES[mid];
  if (!mv) return;
  const [nm, tp, cat, bp, acc, pp, desc, rxNote, tmLbl] = mv;
  const bpStr = bp > 1 ? String(bp) : (bp === 1 ? 'Var' : '—');
  const accStr = (acc >= 1 && acc <= 100) ? acc + '%' : '—';
  const ppStr = pp ? String(pp) : '—';
  const tmBadge = tmLbl ? `<span class="clk-inline gm-tm-pill" data-item-link="${esc(tmLbl.toLowerCase())}">💿 ${esc(tmLbl)} →</span>` : '';

  let pack = _MOVE_LEARNERS_CACHE[mid];
  if (!pack) {
    const lvList = [], tmList = [], eggList = [];
    const seenLv = new Set(), seenTm = new Set(), seenEgg = new Set();
    const tmRefs = _getTmIndexForMid(Number(mid));
    for (const p of DEX) {
      if (p.m) continue;
      const isCosmForm = /\(Form\s*\d+\)$/i.test(p.n);
      const hit = (p.ls || []).find(x => x[1] == mid);
      if (hit) {
        const dk = `${p.d}:${hit[0]}`;
        if (!isCosmForm || !seenLv.has(dk)) {
          seenLv.add(dk);
          lvList.push([p, hit[0]]);
        }
      }
      if (tmRefs.length) {
        let tmCode = '';
        for (const tr of tmRefs) {
          const arr = tr.ext ? p.xt : p.tm;
          if (arr && arr.includes(tr.bit)) { tmCode = tr.code; break; }
        }
        if (tmCode && (!isCosmForm || !seenTm.has(p.d))) {
          seenTm.add(p.d);
          tmList.push([p, tmCode]);
        }
      }
      if ((p.eg || []).includes(Number(mid))) {
        if (!isCosmForm || !seenEgg.has(p.d)) {
          seenEgg.add(p.d);
          eggList.push(p);
        }
      }
    }
    // Sort Level-Up learners by level ascending (Evo first, then Lv 1, 5, 10...), then Dex #
    lvList.sort((a, b) => (a[1] - b[1]) || (a[0].d - b[0].d) || (a[0].i - b[0].i));
    pack = { lv: lvList, tm: tmList, egg: eggList };
    _MOVE_LEARNERS_CACHE[mid] = pack;
  }

  const defTab = pack.lv.length ? 'lv' : (pack.tm.length ? 'tm' : (pack.egg.length ? 'egg' : 'lv'));
  const totalAny = pack.lv.length + pack.tm.length + pack.egg.length;
  const tabBtns = [
    pack.lv.length ? `<button type="button" class="gm-seg-btn${defTab === 'lv' ? ' active' : ''}" role="tab" aria-selected="${defTab === 'lv'}" onclick="_gmSwitchCompTab(this,'lv')">Level-Up <span>${pack.lv.length}</span></button>` : '',
    pack.tm.length ? `<button type="button" class="gm-seg-btn${defTab === 'tm' ? ' active' : ''}" role="tab" aria-selected="${defTab === 'tm'}" onclick="_gmSwitchCompTab(this,'tm')">TM / HM <span>${pack.tm.length}</span></button>` : '',
    pack.egg.length ? `<button type="button" class="gm-seg-btn${defTab === 'egg' ? ' active' : ''}" role="tab" aria-selected="${defTab === 'egg'}" onclick="_gmSwitchCompTab(this,'egg')">Egg <span>${pack.egg.length}</span></button>` : '',
  ].filter(Boolean).join('');

  const lvTiles = pack.lv.map(([p, lv]) => {
    const lvS = lv === 0 ? 'Evo' : 'Lv ' + lv;
    const hideAttr = defTab !== 'lv' ? ' hidden' : '';
    return _gmMonTileHtml(p, `<span class="gm-lv-tag${lv === 0 ? ' is-evo' : ''}">${lvS}</span>`, ` data-gm-item="1" data-gm-tab="lv"${hideAttr}`);
  }).join('');
  const tmTiles = pack.tm.map(([p, code]) => {
    const hideAttr = defTab !== 'tm' ? ' hidden' : '';
    return _gmMonTileHtml(p, `<span class="gm-lv-tag is-tm">${esc(code)}</span>`, ` data-gm-item="1" data-gm-tab="tm"${hideAttr}`);
  }).join('');
  const eggTiles = pack.egg.map(p => {
    const hideAttr = defTab !== 'egg' ? ' hidden' : '';
    return _gmMonTileHtml(p, `<span class="gm-lv-tag is-egg">Egg</span>`, ` data-gm-item="1" data-gm-tab="egg"${hideAttr}`);
  }).join('');

  const learnersSec = totalAny
    ? `<div class="gm-comp-sec" data-active-tab="${defTab}">` +
      `<div class="gm-comp-toolbar">` +
      `<div class="gm-seg-bar" role="tablist">${tabBtns}</div>` +
      `<input type="search" class="gm-search-inp" placeholder="Filter Pokémon…" oninput="_gmFilterList(this)" aria-label="Filter compatible Pokémon">` +
      `</div>` +
      `<div class="sc-shell gm-list-shell gm-list-clean"><div class="gm-mon-grid gm-list-scroll sc-mask-y">${lvTiles}${tmTiles}${eggTiles}<div class="gm-empty-state" hidden>No matching Pokémon found.</div></div></div>` +
      `</div>`
    : `<div class="gm-empty-box">Signature / Tutor-only move — not learned via standard Level-Up, TM, or Egg.</div>`;

  const body = `<div class="gm-comp-card gm-mv-hero">` +
    `<div class="gm-mv-head">` +
    `<div class="gm-mv-badges">${tpill(tp)} ${catImg(cat)}${tmBadge}</div>` +
    `<div class="gm-mv-stats-inline">` +
    `<span class="gm-stat-chip"><span>Power</span><b>${bpStr}</b></span>` +
    `<span class="gm-stat-chip"><span>Acc</span><b>${accStr}</b></span>` +
    `<span class="gm-stat-chip"><span>PP</span><b>${ppStr}</b></span>` +
    `</div></div>` +
    `<p class="gm-effect-txt">${esc(desc || 'No in-game move description found.')}</p>` +
    `</div>` +
    learnersSec;
  const tmAnc = tmLbl ? (resolveTmAnchor(tmLbl) || 'app-tms') : '';
  const mvFootHtml = tmLbl
    ? `<div class="gm-modal-foot"><span class="trm-foot-hint"><svg class="ui-ic ui-ic-gold" aria-hidden="true"><use href="#ic-bulb"/></svg><span>Taught via ${esc(tmLbl)} — click any Pokémon to inspect full learnset</span></span><div class="gm-foot-acts"><button type="button" class="gm-walk-btn" onclick="jumpToGuideAnchor('${esc(tmAnc)}')" title="Jump to ${esc(tmLbl)} in TM &amp; HM Directory"><svg class="ui-ic" aria-hidden="true"><use href="#ic-target"/></svg><span>${esc(tmLbl)} Location</span><span class="gm-walk-arr" aria-hidden="true">→</span></button></div></div>`
    : '';
  _showGuideModal('MOVE COMPENDIUM', nm, body, {t: 'move', m: Number(mid)}, 'move', restoreScroll, '', mvFootHtml);
}

function openAbilityModal(abKey, restoreScroll, _sprTried) {
  if (!coreReady || !dexReady || (!isSpritePackReady() && !_sprTried)) { Promise.all([ensureCoreLoaded(), ensureDexLoaded(), ensureSpritePackLoaded()]).then(() => openAbilityModal(abKey, restoreScroll, true)); return; }
  const ak = String(abKey || '').toLowerCase().replace(/[^a-z0-9]/g, '');
  const rec = ABILITIES_DB[ak];
  if (!rec) return;
  const [nm, desc] = rec;
  let bearers = _AB_BEARERS_CACHE[ak];
  if (!bearers) {
    const seenSp = new Set();
    bearers = [];
    for (const p of DEX) {
      const abs = p.ab || [];
      const idx = abs.findIndex(a => a && a.toLowerCase().replace(/[^a-z0-9]/g, '') === ak);
      if (idx < 0) continue;
      const isCosmForm = /\(Form\s*\d+\)$/i.test(p.n);
      if (isCosmForm && seenSp.has(p.d)) continue;
      seenSp.add(p.d);
      const isHa = !p.m && idx === 2 && abs[2] !== abs[0] && abs[2] !== abs[1];
      bearers.push([p, isHa]);
    }
    _AB_BEARERS_CACHE[ak] = bearers;
  }
  const stdCnt = bearers.filter(([, isHa]) => !isHa).length;
  const haCnt = bearers.filter(([, isHa]) => isHa).length;
  const showFilterTabs = stdCnt > 0 && haCnt > 0;
  const tiles = bearers.map(([p, isHa]) =>
    _gmMonTileHtml(p, isHa ? '<span class="gm-ha-tag">HA</span>' : '', ` data-gm-item="1" data-gm-tab="${isHa ? 'ha' : 'std'}"`)
  ).join('');
  const abLeft = showFilterTabs
    ? `<div class="gm-seg-bar" role="tablist">` +
      `<button type="button" class="gm-seg-btn active" role="tab" aria-selected="true" onclick="_gmSwitchCompTab(this,'all')">All <span>${bearers.length}</span></button>` +
      `<button type="button" class="gm-seg-btn" role="tab" aria-selected="false" onclick="_gmSwitchCompTab(this,'std')">Standard <span>${stdCnt}</span></button>` +
      `<button type="button" class="gm-seg-btn" role="tab" aria-selected="false" onclick="_gmSwitchCompTab(this,'ha')">Hidden <span>${haCnt}</span></button>` +
      `</div>`
    : `<div class="gm-sec-ttl">🧬 Pokémon with ${esc(nm)} <span class="gm-sec-cnt">${bearers.length}</span></div>`;
  const listSec = bearers.length
    ? `<div class="gm-comp-sec" data-active-tab="all">` +
      `<div class="gm-comp-toolbar">${abLeft}` +
      (bearers.length >= 6 ? `<input type="search" class="gm-search-inp" placeholder="Filter Pokémon…" oninput="_gmFilterList(this)" aria-label="Filter Pokémon with ability">` : '') +
      `</div>` +
      `<div class="sc-shell gm-list-shell gm-list-clean"><div class="gm-mon-grid gm-list-scroll sc-mask-y">${tiles}<div class="gm-empty-state" hidden>No matching Pokémon found.</div></div></div>` +
      `</div>`
    : `<div class="gm-empty-box">No Pokémon currently carry this Ability.</div>`;
  const body = `<div class="gm-comp-card gm-ab-hero">` +
    `<p class="gm-effect-txt">${esc(desc || 'Pokémon Ability.')}</p></div>` +
    listSec;
  _showGuideModal('ABILITY DIRECTORY', nm, body, {t: 'ab', k: ak}, 'ab', restoreScroll);
}

// Global Click Delegation: click ANY Pokémon, Trainer Mon, Item, Move, or Ability anywhere in the guide!
document.addEventListener('click', e => {
  if (e.target.closest('a[href], button:not([data-trainer-link]):not([data-move-link]):not([data-item-link]):not([data-ab-link]):not([data-dex]):not([data-trmon]):not([data-guide-jump]):not([data-gift-id]):not([data-party-idx]), input, select, summary, label.trk-pill-lbl, label.trk-obj-lbl')) return;
  const mvEl = e.target.closest('[data-move-link]');
  if (mvEl && Number(mvEl.dataset.moveLink) > 0) { e.stopPropagation(); openMoveModal(Number(mvEl.dataset.moveLink)); return; }
  const itEl = e.target.closest('[data-item-link]');
  if (itEl && itEl.dataset.itemLink) { e.stopPropagation(); openItemModal(itEl.dataset.itemLink); return; }
  const abEl = e.target.closest('[data-ab-link]');
  if (abEl && abEl.dataset.abLink) { e.stopPropagation(); openAbilityModal(abEl.dataset.abLink); return; }
  const jumpEl = e.target.closest('[data-guide-jump]');
  if (jumpEl && jumpEl.dataset.guideJump) {
    e.stopPropagation();
    jumpToGuideAnchor(jumpEl.dataset.guideJump);
    return;
  }
  const trLinkEl = e.target.closest('[data-trainer-link]');
  if (trLinkEl && trLinkEl.dataset.trainerLink) {
    e.stopPropagation();
    let tidToOpen = trLinkEl.dataset.trainerLink;
    if (trLinkEl.dataset.trChal && document.documentElement.dataset.diff === 'challenge') {
      tidToOpen = trLinkEl.dataset.trChal;
    } else if (trLinkEl.dataset.trSv) {
      const svParts = trLinkEl.dataset.trSv.split(',');
      const svIdx = ['snivy', 'tepig', 'oshawott'].indexOf(document.documentElement.dataset.starter || '');
      if (svIdx >= 0 && svParts[svIdx]) tidToOpen = svParts[svIdx];
    }
    openTrainerModal(tidToOpen, trLinkEl.dataset.trHi || '');
    return;
  }
  const trEl = e.target.closest('[data-trmon]');
  if (trEl && trEl.dataset.trmon) {
    if (!trMonsReady) { openDexModal(0, trEl.dataset.trmon); return; }
    const tm = getTrainerMons()[trEl.dataset.trmon];
    if (tm) { e.stopPropagation(); openDexModal(tm.i, trEl.dataset.trmon); return; }
  }
  const giftEl = e.target.closest('[data-gift-id]');
  if (giftEl && giftEl.dataset.giftId && typeof window.ucOpenGiftDetails === 'function') {
    e.stopPropagation();
    window.ucOpenGiftDetails(giftEl.dataset.giftId);
    return;
  }
  const partyEl = e.target.closest('[data-party-idx]');
  if (partyEl && partyEl.dataset.partyIdx != null && typeof window.pfOpenPartyMonDetails === 'function') {
    e.stopPropagation();
    window.pfOpenPartyMonDetails(Number(partyEl.dataset.partyIdx));
    return;
  }
  // Appendix E legend / static / gift cards → encounter moveset modal (like trainer Pokémon)
  const legCard = e.target.closest('.leg-dex-card[data-dex]');
  if (legCard && Number(legCard.dataset.dex) > 0) {
    if (e.target.closest('input, label.trk-pill-lbl, a[href], [data-move-link], [data-item-link], [data-ab-link]')) return;
    e.stopPropagation();
    openStaticFromLegCard(legCard);
    return;
  }
  const dexEl = e.target.closest('[data-dex]');
  if (dexEl && Number(dexEl.dataset.dex) > 0) { e.stopPropagation(); openDexModal(Number(dexEl.dataset.dex), ''); return; }
});
document.addEventListener('keydown', e => {
  if (e.key !== 'Enter' && e.key !== ' ') return;
  const actEl = e.target && e.target.closest
    ? e.target.closest('[role="button"][data-trainer-link], [role="button"][data-move-link], [role="button"][data-item-link], [role="button"][data-ab-link], [role="button"][data-gift-id], [role="button"][data-party-idx]')
    : null;
  if (actEl) { e.preventDefault(); actEl.click(); }
});


// Completion & Catch Tracker (localStorage Persisted + Live Dashboard Modal)
// =========================================================================
const TRK_STORE_KEY = 'bb2_redux_tracker_v1';
const TRK_HIDE_KEY = 'bb2_redux_tracker_hide_v1';

function applyTrkToEl(cb, on) {
  cb.checked = on;
  const lbl = cb.closest('label.trk-pill-lbl');
  if (lbl) lbl.classList.toggle('trk-done', on);
  const wrap = cb.closest('.ak-row, .enc-chip, .dex-card, .grotto-card, .tr-card, .leg-card, .trc-card, .ki-card, .gift-page, .boss-spread, .rt-card, .mb-card, .sd-card, .mode-block, .trm-hero, .chk-list li, .data-tbl tbody tr');
  if (wrap) wrap.classList.toggle('trk-done', on);
  if (cb.dataset.mp) {
    const [z, pi] = cb.dataset.mp.split(':');
    const card = document.getElementById('zone-' + z);
    if (card) card.querySelectorAll(`.atlas-pin[data-pi="${pi}"]`).forEach(p => p.classList.toggle('collected', on));
    const mb = document.getElementById('atlas-modal-body');
    if (mb && mb.dataset.zid === z) mb.querySelectorAll(`.atlas-pin[data-pi="${pi}"]`).forEach(p => p.classList.toggle('collected', on));
  }
}

function syncTrkKey(key) {
  const on = isTrk(key);
  document.querySelectorAll(`.trk-cb[data-trk="${CSS.escape(key)}"]`).forEach(cb => applyTrkToEl(cb, on));
}

// Cache total counts for each tracker category once on page init (precomputed across ALL lazy sections!)
const TRK_TOTALS = {};
function computeTrkTotals() {
  Object.assign(TRK_TOTALS, TRK_TOTALS_INIT);
  const dexSpSet = new Set(DEX.filter(p => !p.m && !p.nt).map(p => p.d));
  TRK_TOTALS.dexSpecies = dexSpSet.size;
  TRK_TOTALS.dexForms = DEX.filter(p => !p.m && !p.nt).length;
}

function getTrkStats() {
  const done = { mp: 0, ki: 0, tm: 0, gr: 0, gift: 0, trade: 0, leg: 0, boss: 0, obj: 0, tr: 0 };
  const caughtSp = new Set();
  let caughtForms = 0;
  Object.keys(TRK).forEach(k => {
    if (!TRK[k]) return;
    const pref = k.split(':')[0];
    if (pref === 'mon') {
      const pidx = Number(k.slice(4));
      const m = DEX_BY_I[pidx];
      if (m && !m.m && !m.nt) { caughtForms++; caughtSp.add(m.d); }
    } else if (pref in done) {
      done[pref]++;
    }
  });
  const guideTotal = TRK_TOTALS.mp + TRK_TOTALS.ki + TRK_TOTALS.tm + TRK_TOTALS.gr + TRK_TOTALS.gift + TRK_TOTALS.trade + TRK_TOTALS.leg + TRK_TOTALS.boss + TRK_TOTALS.obj + (TRK_TOTALS.tr || 0) + TRK_TOTALS.dexSpecies;
  const guideDone = done.mp + done.ki + done.tm + done.gr + done.gift + done.trade + done.leg + done.boss + done.obj + done.tr + caughtSp.size;
  return { done, caughtSpecies: caughtSp.size, caughtForms, guideDone, guideTotal };
}

function syncBadgeBars() {
  document.querySelectorAll('.badge-obtain-bar[data-badge-boss]').forEach(bar => {
    const on = !!TRK['boss:' + bar.dataset.badgeBoss];
    bar.classList.toggle('is-earned', on);
    const btn = bar.querySelector('.bo-claim-btn');
    if (btn) btn.textContent = on ? '✓ Obtained' : 'Mark Obtained';
  });
}
function toggleBossBadge(slug) {
  const key = 'boss:' + slug;
  if (TRK[key]) delete TRK[key];
  else TRK[key] = 1;
  saveTrk();
  syncTrkKey(key);
  updateTrackerBtn();
}
function _trackerBtnHtml(pct) {
  // Colour comes from .tracker-btn (never force emerald — green-on-green on the green fill)
  return `${_trkUiIc('check')}<span>${pct}%</span>`;
}

function updateTrackerBtn() {
  const btn = document.getElementById('tracker-btn');
  if (!btn) return;
  document.querySelectorAll('.j-step[data-boss]').forEach(el => {
    el.classList.toggle('cleared', !!TRK['boss:' + el.dataset.boss]);
  });
  syncBadgeBars();
  if (!dexReady && Object.keys(TRK).some(k => TRK[k] && k.startsWith('mon:'))) {
    const saved = getSavedTrkPct();
    if (saved !== '0') {
      btn.innerHTML = _trackerBtnHtml(saved);
      appState.trackerPct = saved;
      return;
    }
  }
  const st = getTrkStats();
  const pct = st.guideTotal > 0 ? Math.round((st.guideDone / st.guideTotal) * 1000) / 10 : 0;
  saveTrkPct(pct);
  appState.trackerPct = String(pct);
  btn.innerHTML = _trackerBtnHtml(pct);
  btn.title = `Completion Tracker: ${st.guideDone.toLocaleString()} / ${st.guideTotal.toLocaleString()} (${pct}%) — Click for Dashboard`;
}

function _trkUiIc(name, tone) {
  return `<svg class="ui-ic${tone ? ` ${tone}` : ''}" aria-hidden="true"><use href="#ic-${name}"/></svg>`;
}

function _trkHideBtnHtml(on) {
  return on
    ? `${_trkUiIc('check')} Hiding Completed`
    : `${_trkUiIc('eye')} Hide Completed`;
}

function setTrkHideDone(on, notify) {
  document.documentElement.classList.toggle('trk-hide-done', on);
  try { localStorage.setItem(TRK_HIDE_KEY, on ? '1' : '0'); } catch(e) {}
  document.querySelectorAll('.trk-hide-btn').forEach(btn => {
    btn.classList.toggle('active', on);
    btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    btn.innerHTML = _trkHideBtnHtml(on);
  });
  if (notify) showGuideToast(on ? 'Completed checklist items hidden.' : 'Showing all checklist items.', 'info');
}

function openTrackerModal(preserveScroll) {
  if (!dexReady) { ensureDexLoaded().then(() => openTrackerModal(preserveScroll)); return; }
  if ((!TRK_TOTALS.dexSpecies || !TRK_TOTALS.dexForms) && DEX.length) computeTrkTotals();
  const st = getTrkStats();
  const pct = st.guideTotal > 0 ? Math.round((st.guideDone / st.guideTotal) * 1000) / 10 : 0;
  const hideOn = document.documentElement.classList.contains('trk-hide-done');
  const pb = (window.BB2Profile && typeof window.BB2Profile.getProgressBreakdown === 'function')
    ? window.BB2Profile.getProgressBreakdown() : null;
  const dexSub = pb && pb.seenCount > 0
    ? `${pb.seenCount.toLocaleString()} species seen · ${st.caughtForms.toLocaleString()}/${TRK_TOTALS.dexForms.toLocaleString()} Forms · Auto-synced`
    : `${st.caughtForms.toLocaleString()}/${TRK_TOTALS.dexForms.toLocaleString()} Forms tracked · Auto-synced w/ Wild &amp; Legendaries`;
  const cats = [
    ['📖 National Pokédex Caught', st.caughtSpecies, TRK_TOTALS.dexSpecies, dexSub, "closeGuideModal();setGuideView('dex')", ''],
    ['🗺 Overworld Map Pickups &amp; Hidden', st.done.mp, TRK_TOTALS.mp, 'Map items, Dowsing spots, HM pickups, Static &amp; Grottos', "closeGuideModal();scrollToMapTarget('ch-1')", ''],
    ['🎒 Key Treasures &amp; Mega Stones', st.done.ki, TRK_TOTALS.ki, 'Highlighted chapter checklist pickups &amp; Mega Stones', "closeGuideModal();scrollToMapTarget('ch-1')", ''],
    ['💿 TMs Collected (TM01–TM199)', st.done.tm, TRK_TOTALS.tm, 'All 199 reusable Technical Machines across Unova &amp; Johto', "closeGuideModal();scrollToMapTarget('app-tms')", ''],
    ['🌿 Hidden Grottos Discovered', st.done.gr, TRK_TOTALS.gr, 'All 20 Unova Hidden Grottos (Hidden Abilities)', "closeGuideModal();scrollToMapTarget('app-grottos')", ''],
    ['🎁 Spotlight Gift Pokémon', st.done.gift, TRK_TOTALS.gift, 'Major story &amp; postgame Gift Pokémon spotlights', "closeGuideModal();scrollToMapTarget('ch-1')", ''],
    ['🤝 In-Game Trades Completed', st.done.trade, TRK_TOTALS.trade, '11 Overworld Milestone + 24 Xtransceiver Trades', "closeGuideModal();scrollToMapTarget('app-trades')", ''],
    ['⭐ Static Legendaries &amp; Gifts', st.done.leg, TRK_TOTALS.leg, 'Unova, Ultra Space, Johto, Mt. Silver &amp; Gift Eggs', "closeGuideModal();scrollToMapTarget('app-legends')", ''],
    ['🏆 Milestone Bosses Defeated', st.done.boss, TRK_TOTALS.boss, '16 Gym Leaders, 8 Elite Four, Champions &amp; Red', "closeGuideModal();scrollToMapTarget('ch-1')", ''],
    ['🧭 Chapter Walkthrough Objectives', st.done.obj, TRK_TOTALS.obj, 'Story progression milestones across Chapters 1–9', "closeGuideModal();scrollToMapTarget('ch-1')", ''],
  ];
  if (pb) {
    cats.push(
      ['✨ Shiny Pokémon', pb.shinyCount, pb.shinyTotal, 'Dex shiny-seen + Party &amp; 40 PC Boxes · Click for Shiny Hunt', "closeGuideModal();setGuideView('profile','shiny')", 'is-gold'],
      ['🔄 Alternate Forms', pb.altFormsCount, pb.altFormsTotal, 'Regional variants, Mega/G-Max Stones &amp; tracked forms', "closeGuideModal();setGuideView('dex')", 'is-purple'],
      ['⚔ Trainers Defeated', pb.trainersDone, pb.trainersTotal, 'All route, gym, story &amp; boss trainers (manual + 3DS LiveSync / .sav)', "closeGuideModal();scrollToMapTarget('ch-1')", 'is-blue'],
      ['🌍 Wild Zones Completed', pb.zonesDone, pb.zonesTotal, 'All local wild species caught · Click for Best Missing Zones', "closeGuideModal();setGuideView('profile','tools')", 'is-purple']
    );
  }
  const cardsHtml = cats.map(([lbl, d, tot, sub, onclk, cls]) => {
    const p = tot > 0 ? Math.min(100, Math.round((d / tot) * 1000) / 10) : 0;
    return `<div class="trk-cat-card" onclick="${onclk}">` +
      `<div class="trk-cat-top"><span>${lbl}</span><span class="trk-cat-cnt">${d.toLocaleString()} / ${tot.toLocaleString()} (${p}%)</span></div>` +
      `<div class="trk-cat-bar"><div class="trk-cat-fill${cls ? ' ' + cls : ''}" style="width:${p}%"></div></div>` +
      `<div class="trk-cat-sub">${sub}</div></div>`;
  }).join('');
  const unovaBadges = GYM_BADGES.filter(b => b.region === 'Unova');
  const johtoBadges = GYM_BADGES.filter(b => b.region === 'Johto');
  const _isBadgeEarned = (b, idx) => {
    if (TRK['boss:' + b.boss]) return true;
    if (!pb) return false;
    return b.region === 'Unova' ? !!(pb.unovaBadgeMask & (1 << idx)) : !!(pb.johtoBadgeMask & (1 << idx));
  };
  const earnedBadges = unovaBadges.filter((b, i) => _isBadgeEarned(b, i)).length + johtoBadges.filter((b, i) => _isBadgeEarned(b, i)).length;
  const _renderBadgeSlot = (b, idx) => {
    const earned = _isBadgeEarned(b, idx);
    return `<button type="button" class="tbc-slot${earned ? ' earned' : ''}" onclick="closeGuideModal();scrollToMapTarget('boss-${b.boss}')" title="${esc(b.name)} — ${esc(b.leader)} (${esc(b.gym)})${earned ? ' · Obtained' : ' · Click to jump'}">` +
      `<i class="gb-art gb-art-case gb-bg-${b.slug}" role="img" aria-label="${esc(b.name)}"></i>` +
      `<span class="tbc-nm">${esc(b.name.replace(' Badge', ''))}</span>` +
      `<span class="tbc-ldr">${esc(b.leader)}</span>` +
      `</button>`;
  };
  const badgeCaseHtml = `<div class="trk-badge-case">` +
    `<div class="tbc-hdr"><b>🏅 16-Badge Case</b><span>${earnedBadges} / 16 Obtained</span></div>` +
    `<div class="tbc-reg-lbl">Unova League Badges (8)</div><div class="tbc-grid">${unovaBadges.map(_renderBadgeSlot).join('')}</div>` +
    `<div class="tbc-reg-lbl">Johto League Badges (8)</div><div class="tbc-grid">${johtoBadges.map(_renderBadgeSlot).join('')}</div>` +
    `</div>`;
  const _renderBkRow = (lbl, got, tot, cls) => {
    const bp = tot > 0 ? Math.min(100, Math.round((got / tot) * 100)) : 0;
    return `<div class="trk-bk-row"><div class="trk-bk-top"><span>${esc(lbl)}</span><span>${got.toLocaleString()} / ${tot.toLocaleString()}</span></div>` +
      `<div class="trk-bk-bar"><div class="trk-bk-fill${cls ? ' ' + cls : ''}" style="width:${bp}%"></div></div></div>`;
  };
  const breakdownHtml = pb ? (
    `<div class="trk-dex-break">` +
    `<div class="trk-bk-card">` +
      `<div class="trk-bk-hdr"><b>🌍 Pokédex by Gen</b>` +
      `<button type="button" class="gm-walk-btn is-sm is-sec" onclick="closeGuideModal();setGuideView('dex')"><svg class="ui-ic ui-ic-red" aria-hidden="true"><use href="#ic-pokeball"/></svg><span>Pokédex</span><span class="gm-walk-arr" aria-hidden="true">→</span></button></div>` +
      `<div class="trk-bk-list">${pb.gens.map(g => _renderBkRow(g.lbl, g.got, g.tot, '')).join('')}</div>` +
    `</div>` +
    `<div class="trk-bk-card">` +
      `<div class="trk-bk-hdr"><b>✨ Special Forms</b>` +
      `<span class="trk-bk-pill">${pb.altFormsCount} / ${pb.altFormsTotal} Forms</span></div>` +
      `<div class="trk-bk-list">${pb.special.map(s => _renderBkRow(s.lbl, s.got, s.tot, s.cls)).join('')}</div>` +
      `<div class="trk-bk-subhdr">Alternate Forms (Regional · Mega &amp; G-Max Stones · Other)</div>` +
      `<div class="trk-bk-list">${pb.altCats.map(a => _renderBkRow(a.lbl, a.got, a.tot, 'is-purple')).join('')}</div>` +
      `<div class="trk-bk-foot"><span>🎒 Unique Items Owned: <b>${pb.uniqueItemsOwned.toLocaleString()}</b></span><span>👁 Species Seen: <b>${pb.seenCount.toLocaleString()}</b></span></div>` +
    `</div>` +
    `</div>`
  ) : '';
  const syncEyebrow = pb && pb.source === 'livesync'
    ? `📡 Synced via 3DS LiveSync${pb.trainer ? ' · ' + esc(pb.trainer) : ''}`
    : pb && pb.source === 'save'
    ? `💾 Synced from Save File${pb.trainer ? ' · ' + esc(pb.trainer) : ''}`
    : 'Saved Automatically in Browser localStorage';
  const syncBtnLbl = pb && pb.source !== 'manual' ? '📡 Manage Sync' : '📡 3DS LiveSync / .sav →';
  const topBannerHtml = `<div class="trk-dash-top">` +
    `<div class="trk-dash-hdr"><div><div class="trk-dash-meta"><span class="trk-dash-eyebrow">${syncEyebrow}</span>` +
    `<button type="button" class="trk-sync-pill" onclick="closeGuideModal();setGuideView('profile','sync')">${syncBtnLbl}</button></div>` +
    `<div class="trk-dash-title">Overall 100% Completion Progress</div></div>` +
    `<div class="trk-dash-pct">${pct}% <span class="trk-dash-pct-sub">(${st.guideDone.toLocaleString()} / ${st.guideTotal.toLocaleString()})</span></div></div>` +
    `<div class="trk-bar"><div class="trk-bar-fill" style="width:${pct}%"></div></div></div>`;
  const navHtml = breakdownHtml
    ? `<div class="gm-seg-bar" role="tablist" aria-label="Progress Views">` +
      `<button type="button" class="gm-seg-btn active" role="tab" aria-selected="true" onclick="_gmSwitchTrkTab(this,'overview')">Overview</button>` +
      `<button type="button" class="gm-seg-btn" role="tab" aria-selected="false" onclick="_gmSwitchTrkTab(this,'dex')">Dex Breakdown</button>` +
      `</div>`
    : '';
  const body = topBannerHtml +
    `<div class="trk-tab-pane active" data-trk-pane="overview">` +
      badgeCaseHtml +
      `<div class="trk-cat-grid">${cardsHtml}</div>` +
    `</div>` +
    (breakdownHtml ? `<div class="trk-tab-pane" data-trk-pane="dex">${breakdownHtml}</div>` : '');
  const footHtml = `<div class="trk-actions" id="trk-actions-bar">` +
    `<button type="button" class="trk-act-btn trk-hide-btn${hideOn ? ' active' : ''}" aria-pressed="${hideOn ? 'true' : 'false'}" onclick="setTrkHideDone(!document.documentElement.classList.contains('trk-hide-done'), true)">${_trkHideBtnHtml(hideOn)}</button>` +
    `<div class="trk-actions-grp trk-actions-main">` +
    `<button type="button" class="trk-act-btn" onclick="exportTrkJson()">${_trkUiIc('install')} Export JSON</button>` +
    `<button type="button" class="trk-act-btn" onclick="importTrkJson()">${_trkUiIc('save')} Import JSON</button>` +
    `<button type="button" class="trk-act-btn danger" id="trk-reset-ask-btn" onclick="askResetAllTrk()">${_trkUiIc('trash')} Reset</button>` +
    `</div>` +
    `<div class="trk-actions-grp trk-actions-confirm" id="trk-reset-confirm" role="alertdialog" aria-label="Confirm reset all progress">` +
    `<span class="trk-confirm-txt">${_trkUiIc('warn', 'ui-ic-amber')} Reset all progress?</span>` +
    `<button type="button" class="trk-act-btn danger" onclick="confirmResetAllTrk()">${_trkUiIc('check')} Yes, Reset Everything</button>` +
    `<button type="button" class="trk-act-btn" onclick="cancelResetAllTrk()">Cancel</button>` +
    `</div></div>`;
  const prevScroll = preserveScroll ? (document.getElementById('gm-body')?.scrollTop || 0) : null;
  _showGuideModal('CATCH TRACKER', 'Progress Dashboard', body, null, 'tracker', prevScroll, navHtml, footHtml);
}
function _gmSwitchTrkTab(btn, pane) {
  const bar = btn.closest('.gm-seg-bar');
  if (bar) {
    bar.querySelectorAll('.gm-seg-btn').forEach(b => {
      const on = b === btn;
      b.classList.toggle('active', on);
      b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
  }
  const gmBody = document.getElementById('gm-body');
  if (gmBody) {
    gmBody.querySelectorAll('.trk-tab-pane').forEach(p => {
      p.classList.toggle('active', p.dataset.trkPane === pane);
    });
    gmBody.scrollTop = 0;
  }
}

function exportTrkJson() {
  const starter = ['snivy', 'tepig', 'oshawott'].includes(document.documentElement.dataset.starter)
    ? document.documentElement.dataset.starter : '';
  const txt = JSON.stringify({ v: 2, savedAt: new Date().toISOString(), items: TRK, giftChoices: GIFT_CHOICES, starter }, null, 2);
  const blob = new Blob([txt], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = 'bb2-redux-guide-progress.json';
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  showGuideToast('✓ Progress backup exported (bb2-redux-guide-progress.json).', 'ok');
}

function importTrkJson() {
  const inp = document.createElement('input');
  inp.type = 'file'; inp.accept = '.json,application/json';
  inp.onchange = () => {
    const f = inp.files && inp.files[0];
    if (!f) return;
    const fr = new FileReader();
    fr.onload = () => {
      try {
        const parsed = JSON.parse(String(fr.result || '{}'));
        const next = (parsed && parsed.items && typeof parsed.items === 'object') ? parsed.items : parsed;
        if (!next || typeof next !== 'object') throw new Error('Invalid format');
        for (const k of Object.keys(TRK)) delete TRK[k];
        Object.entries(next).forEach(([k, v]) => { if (v) TRK[k] = 1; });
        for (const k of Object.keys(GIFT_CHOICES)) delete GIFT_CHOICES[k];
        if (parsed && parsed.giftChoices && typeof parsed.giftChoices === 'object') {
          Object.assign(GIFT_CHOICES, parsed.giftChoices);
        }
        saveGiftChoices();
        saveTrk();
        if (parsed && typeof parsed.starter === 'string') {
          setStarter(parsed.starter || 'none', null, true);
        }
        hydrateAllTrk();
        hydrateGiftChoices();
        if (typeof window.pfRenderAll === 'function') window.pfRenderAll();
        openTrackerModal();
        showGuideToast('✓ Backup imported successfully.', 'ok');
      } catch(err) {
        showGuideToast(`⚠ Could not import progress JSON: ${err.message}`, 'err');
      }
    };
    fr.readAsText(f);
  };
  inp.click();
}

function askResetAllTrk() {
  const bar = document.getElementById('trk-actions-bar');
  if (bar) bar.classList.add('is-confirming');
}
function cancelResetAllTrk() {
  const bar = document.getElementById('trk-actions-bar');
  if (bar) bar.classList.remove('is-confirming');
}
function confirmResetAllTrk() {
  for (const k of Object.keys(TRK)) delete TRK[k];
  for (const k of Object.keys(GIFT_CHOICES)) delete GIFT_CHOICES[k];
  saveGiftChoices();
  saveTrk();
  try { localStorage.removeItem(TRK_STORE_KEY); localStorage.removeItem(GIFT_CHOICE_KEY); } catch(e) {}
  if (window.BB2Profile && typeof window.BB2Profile.clearSyncedData === 'function') {
    window.BB2Profile.clearSyncedData({ silent: true, onlyIfSynced: true });
  }
  setStarter('none', null, true);
  hydrateAllTrk();
  document.querySelectorAll('.atlas-pin.collected').forEach(p => p.classList.remove('collected'));
  document.querySelectorAll('.gift-choice-card').forEach(c => renderGiftChoiceState(c, ''));
  if (typeof window.pfRenderAll === 'function') window.pfRenderAll();
  openTrackerModal();
  showGuideToast('✓ All progress, caught Pokémon, and starter choices have been reset.', 'ok');
}
function resetAllTrk() { askResetAllTrk(); }

function syncTrkGroups(root) {
  const scope = root || document;
  let dirty = false;
  scope.querySelectorAll('.trk-cb[data-trk-group]').forEach(gcb => {
    const gKey = gcb.dataset.trk;
    const members = (gcb.dataset.trkGroup || '').split(',').map(s => s.trim()).filter(Boolean);
    if (!gKey || !members.length) return;
    const doneCnt = members.filter(mk => !!TRK[mk]).length;
    const allDone = doneCnt === members.length;
    if (allDone && !TRK[gKey]) { TRK[gKey] = 1; dirty = true; }
    else if (!allDone && TRK[gKey]) { delete TRK[gKey]; dirty = true; }
    applyTrkToEl(gcb, allDone);
    const lbl = gcb.closest('label.trk-pill-lbl');
    if (lbl) lbl.title = allDone ? `All ${members.length} trainers defeated` : `${doneCnt}/${members.length} defeated — click to toggle all`;
  });
  if (dirty) saveTrk();
}
window.syncTrkGroups = syncTrkGroups;

document.addEventListener('change', e => {
  const cb = e.target;
  if (!cb || !cb.classList || !cb.classList.contains('trk-cb') || !cb.dataset.trk) return;
  const key = cb.dataset.trk;
  const on = cb.checked;
  if (on) TRK[key] = 1; else delete TRK[key];
  let touchedMon = key.startsWith('mon:');
  if (cb.dataset.trkGroup) {
    cb.dataset.trkGroup.split(',').map(s => s.trim()).filter(Boolean).forEach(mk => {
      if (on) TRK[mk] = 1; else delete TRK[mk];
      syncTrkKey(mk);
    });
  }
  if (on && cb.dataset.trkAlso) {
    cb.dataset.trkAlso.split(',').map(s => s.trim()).filter(Boolean).forEach(ak => {
      TRK[ak] = 1;
      syncTrkKey(ak);
      if (ak.startsWith('mon:')) touchedMon = true;
    });
  }
  syncTrkKey(key);
  syncTrkGroups(document);
  saveTrk();
  updateTrackerBtn();
  if (touchedMon) {
    ensureCoreLoaded().catch(() => {});
    ensureDexLoaded().then(() => { appState.dexReady = true; }).catch(() => {});
  }
});

function hydrateAllTrk() {
  document.querySelectorAll('.trk-cb[data-trk]').forEach(cb => applyTrkToEl(cb, isTrk(cb.dataset.trk)));
  syncTrkGroups(document);
  updateTrackerBtn();
  if (document.documentElement.dataset.view === 'dex') {
    ensureCoreLoaded().catch(() => {});
    ensureDexLoaded().then(() => { appState.dexReady = true; }).catch(() => {});
  }
}

// Initialize Tracker & Volume 2 Pokédex
computeTrkTotals();
try { if (localStorage.getItem(TRK_HIDE_KEY) === '1') document.documentElement.classList.add('trk-hide-done'); } catch(e) {}
hydrateAllTrk();

const _STARTER_META = {
  snivy: { label: 'Snivy', spr: '495_f0' },
  tepig: { label: 'Tepig', spr: '498_f0' },
  oshawott: { label: 'Oshawott', spr: '501_f0' },
};

function _findViewportAnchor(selector) {
  const els = document.querySelectorAll(selector);
  const vh = window.innerHeight || 800;
  for (const el of els) {
    const r = el.getBoundingClientRect();
    if (r.bottom > 80 && r.top < vh) return el;
  }
  return null;
}

function _withZeroScrollShift(anchorEl, fn) {
  const prevTop = anchorEl ? anchorEl.getBoundingClientRect().top : null;
  fn();
  if (anchorEl && prevTop !== null) {
    const nextTop = anchorEl.getBoundingClientRect().top;
    const delta = Math.round(nextTop - prevTop);
    if (Math.abs(delta) > 0) {
      window.scrollBy({ top: delta, left: 0, behavior: 'instant' });
    }
  }
}

function getDiffIdx() {
  const d = document.documentElement.dataset.diff;
  return d === 'challenge' ? 2 : (d === 'easy' ? 0 : 1);
}
function getDiffMult() {
  const d = document.documentElement.dataset.diff;
  return d === 'challenge' ? 1 : (d === 'easy' ? -1 : 0);
}
const trainerProgress = new Map();
function setTrainerStage(tid, stage) {
  trainerProgress.set(Number(tid), stage);
  applyDiffScaling(document);
  const cur = gmHistory.at(-1);
  if (cur?.t === 'tr') {
    gmHistory.pop();
    openTrainerModal(tid, cur.hi || '', 0, true);
  }
}
function getScaledMon(tm, diffOverride, stage = trainerProgress.get(Number(tm?.tid))) {
  if (!tm) return tm;
  const d = (diffOverride === 'easy' || diffOverride === 'normal' || diffOverride === 'challenge')
    ? diffOverride
    : document.documentElement.dataset.diff;
  const dIdx = d === 'challenge' ? 2 : (d === 'easy' ? 0 : 1);
  const dd = tm.dd || 0;
  const effLv = trainerLevel(Number(tm.tid), tm.lv || 1, dd, d, stage);
  const tr3 = tm.tr3 && tm.tr3[dIdx];
  if (!tr3 && effLv === tm.lv) return tm;
  const bs = tm.bs || [0,0,0,0,0,0];
  const nat = tr3 ? tr3[0] : tm.nat;
  const pi = tr3 ? tr3[1] : tm.pi;
  const mi = tr3 ? tr3[2] : tm.mi;
  const iv = tr3 ? tr3[3] : (tm.iv || [0,0,0,0,0,0]);
  const ev = tr3 ? tr3[4] : (tm.ev || [0,0,0,0,0,0]);
  const st = [];
  for (let i = 0; i < 6; i++) {
    let v;
    if (i === 0) {
      v = (bs[0] === 1) ? 1 : (Math.floor(((2 * bs[0] + iv[0] + Math.floor(ev[0] / 4)) * effLv) / 100) + effLv + 10);
    } else {
      v = Math.floor(((2 * bs[i] + iv[i] + Math.floor(ev[i] / 4)) * effLv) / 100) + 5;
      if (i === pi) v = Math.floor((v * 110) / 100);
      else if (i === mi) v = Math.floor((v * 90) / 100);
    }
    st.push(v);
  }
  const scaledMd = tm.md ? String(tm.md).replace(/\b(Ace\s+Lv\s+)(\d+)\b/gi, (_, pre, n) => pre + trainerLevel(Number(tm.tid), parseInt(n, 10), dd, d, stage)) : tm.md;
  return Object.assign({}, tm, { lv: effLv, baseLv: tm.lv, lvDelta: effLv - tm.lv, md: scaledMd, st, nat, pi, mi, iv, ev });
}
const _DIFF_ST_LBLS = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'];
function applyDiffScaling(root) {
  const scope = root || document;
  const mult = getDiffMult();
  // Fast path: static HTML already ships with exact Normal-mode levels & stats!
  if (!trainerProgress.size && mult === 0 && scope !== document && scope.dataset && scope.dataset.diffScaled !== '1') {
    return;
  }
  if (scope !== document && scope.dataset) {
    scope.dataset.diffScaled = mult === 0 ? '0' : '1';
  } else if (scope === document) {
    document.querySelectorAll('section.chapter, section.appendix').forEach(s => {
      if (s.dataset) s.dataset.diffScaled = mult === 0 ? '0' : '1';
    });
  }
  scope.querySelectorAll('[data-lv-b]').forEach(el => {
    const b = parseInt(el.dataset.lvB, 10);
    const dd = parseInt(el.dataset.lvD || '0', 10);
    if (!b) return;
    const tid = Number(el.dataset.lvTid);
    const eff = trainerLevel(tid, b, dd, document.documentElement.dataset.diff, trainerProgress.get(tid));
    const pre = el.dataset.lvP != null ? el.dataset.lvP : 'Lv ';
    el.textContent = pre + eff;
    el.classList.toggle('lv-boost', mult > 0 && eff > b);
    el.classList.toggle('lv-drop', mult < 0 && eff < b);
  });
  if (mult === 0 && !trMonsReady) return;
  if (!trMonsReady) { ensureTrMonsLoaded().then(() => applyDiffScaling(scope)).catch(() => {}); return; }
  const allMons = getTrainerMons();
  scope.querySelectorAll('[data-st-tmk]').forEach(box => {
    const raw = allMons[box.dataset.stTmk];
    if (!raw) return;
    const sm = getScaledMon(raw);
    const vals = box.querySelectorAll('.ms-val, .mcb-bval');
    const lbls = box.querySelectorAll('.ms-lbl, .mcb-blbl');
    const cells = box.querySelectorAll('.ms-cell, .mcb-bar-row');
    const metas = box.querySelectorAll('.mcb-bmeta');
    let tot = 0;
    for (let i = 0; i < 6; i++) {
      const sv = sm.st[i];
      const evv = sm.ev[i] || 0;
      const bvv = sm.bs[i] || 0;
      tot += sv;
      if (vals[i]) vals[i].textContent = String(sv);
      const isP = i === sm.pi, isM = i === sm.mi;
      if (lbls[i]) lbls[i].textContent = _DIFF_ST_LBLS[i] + (isP ? '▲' : (isM ? '▼' : ''));
      if (cells[i]) {
        cells[i].classList.toggle('ms-plus', isP);
        cells[i].classList.toggle('ms-minus', isM);
        cells[i].title = `${_DIFF_ST_LBLS[i]}: ${sv} (Base ${bvv}, IV ${sm.iv[i]}, EV ${evv})`;
        const subEl = cells[i].querySelector('.ms-ev, .ms-bs');
        if (subEl) {
          subEl.className = evv > 0 ? 'ms-ev' : 'ms-bs';
          subEl.textContent = evv > 0 ? String(evv) : ('B' + bvv);
        }
      }
      if (metas[i]) {
        metas[i].innerHTML = evv > 0 ? `B${bvv} <span class="mcb-ev">+${evv}</span>` : `B${bvv}`;
      }
    }
    const ivSet = new Set(sm.iv || []);
    const ivSum = ivSet.size === 1 ? `${sm.iv[0]} IV` : `IV ${(sm.iv || []).join('/')}`;
    const evTot = (sm.ev || []).reduce((a, b) => a + b, 0);
    const evSum = evTot > 0 ? `${evTot} EV` : '0 EV';
    const natShort = (!sm.nat || sm.nat === 'Neutral / Rand') ? 'Neutral' : sm.nat;
    const natEff = (sm.pi >= 0 && sm.mi >= 0) ? `+${_DIFF_ST_LBLS[sm.pi]} / −${_DIFF_ST_LBLS[sm.mi]}` : 'Neutral (±0%)';
    const meta = box.querySelector('.mcb-sf-meta');
    if (meta) {
      meta.dataset.natEff = natEff;
      meta.textContent = `${natEff} · ${tot}`;
    }
    const hdrWrap = box.querySelector('.ms-hdr, .mcb-sec-hdr');
    if (hdrWrap) {
      const bst = (sm.bs || []).reduce((a, b) => a + b, 0);
      hdrWrap.title = `${natShort} · ${ivSum} · ${evSum} · BST ${bst}`;
    }
    const hdrL = box.querySelector('.ms-hdr-l, .mcb-sec-ttl');
    if (hdrL) {
      hdrL.innerHTML = `<b>${esc(natShort)}</b> · ${esc(ivSum)} · ${evSum}`;
    }
  });
}

function syncDiffBtns() {
  const raw = document.documentElement.dataset.diff;
  const d = (raw === 'easy' || raw === 'challenge') ? raw : 'normal';
  document.documentElement.dataset.diff = d;
  const ico = document.getElementById('tb-diff-ico');
  const lbl = document.getElementById('tb-diff-lbl');
  if (ico) {
    const ic = d === 'challenge' ? 'flame' : (d === 'easy' ? 'leaf' : 'swords');
    const tone = d === 'challenge' ? 'ui-ic-amber' : (d === 'easy' ? 'ui-ic-emerald' : 'ui-ic-red');
    ico.innerHTML = _trkUiIc(ic, tone);
  }
  if (lbl) lbl.textContent = d === 'challenge' ? 'Challenge' : (d === 'easy' ? 'Easy' : 'Normal');
  document.querySelectorAll('.tb-opt-diff[data-diff-opt]').forEach(btn => {
    const on = btn.dataset.diffOpt === d;
    btn.classList.toggle('active', on);
    btn.setAttribute('aria-checked', on ? 'true' : 'false');
  });
  const diffCards = Array.from(document.querySelectorAll('.diff-card[data-diff-card]'));
  const isMobDiff = window.matchMedia && window.matchMedia('(max-width: 720px)').matches;
  diffCards.forEach(card => {
    const on = card.dataset.diffCard === d;
    card.classList.toggle('active', on);
    card.setAttribute('aria-checked', on ? 'true' : 'false');
    const cta = card.querySelector('.dc-cta');
    if (cta) {
      cta.innerHTML = on
        ? `${_trkUiIc('check', 'ui-ic-emerald')}<span>${isMobDiff ? 'Active' : 'Active Difficulty'}</span>`
        : (isMobDiff ? 'Select' : (cta.dataset.ctaIdle || 'Select'));
    }
  });
  const mobDet = document.getElementById('diff-mob-detail');
  if (mobDet && diffCards.length > 0) {
    mobDet.dataset.diffCard = d;
    const existingPanes = mobDet.querySelectorAll('.diff-mob-pane[data-diff-pane]');
    if (existingPanes.length !== diffCards.length) {
      mobDet.innerHTML = diffCards.map(card => {
        const mode = card.dataset.diffCard || 'normal';
        const on = mode === d;
        const parts = ['.dc-pitch', '.dc-specs', '.dc-who'].map(sel => card.querySelector(sel)?.outerHTML || '');
        return `<div class="diff-mob-pane${on ? ' active' : ''}" data-diff-pane="${mode}" aria-hidden="${on ? 'false' : 'true'}">${parts.join('')}</div>`;
      }).join('');
    } else {
      existingPanes.forEach(pane => {
        const on = pane.dataset.diffPane === d;
        pane.classList.toggle('active', on);
        pane.setAttribute('aria-hidden', on ? 'false' : 'true');
      });
    }
  }
  applyDiffScaling(document);
}
function setDifficulty(mode) {
  const d = (mode === 'easy' || mode === 'challenge') ? mode : 'normal';
  const anchor = _findViewportAnchor('.diff-sec, .milestone-page, .boss-spread, .sd-card, .chapter');
  _withZeroScrollShift(anchor, () => {
    document.documentElement.dataset.diff = d;
    appState.diff = d;
    _savePref('bb2_guide_diff', d);
    syncDiffBtns();
    if (window._refreshJourneyBar) window._refreshJourneyBar();
  });
}
syncDiffBtns();
if (window.matchMedia) {
  const _mqDiff = window.matchMedia('(max-width: 720px)');
  if (_mqDiff.addEventListener) _mqDiff.addEventListener('change', syncDiffBtns);
}

function syncStarterBtns() {
  const raw = document.documentElement.dataset.starter;
  const s = ['snivy', 'tepig', 'oshawott'].includes(raw) ? raw : 'none';
  document.documentElement.dataset.starter = s;
  appState.starter = s;
  const ico = document.getElementById('tb-st-ico');
  const spr = document.getElementById('tb-st-btn-spr');
  const lbl = document.getElementById('tb-st-lbl');
  const rst = document.getElementById('tb-st-reset');
  const meta = _STARTER_META[s];
  if (meta && spr && ico && lbl) {
    const u = MON_IMG[meta.spr];
    if (u) {
      spr.src = u;
      spr.alt = meta.label;
      spr.style.display = 'inline-block';
      ico.style.display = 'none';
    } else {
      spr.style.display = 'none';
      ico.style.display = 'inline-flex';
    }
    lbl.textContent = meta.label;
  } else if (spr && ico && lbl) {
    spr.style.display = 'none';
    ico.style.display = 'inline-flex';
    if (!ico.querySelector('svg')) {
      ico.innerHTML = '<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M8 14V7"/><path d="M8 7C8 4 5.5 2.5 2.5 3c0 3 2 4.5 5.5 4Z"/><path d="M8 9c0-3 2.5-4.5 5.5-4 0 3-2 4.5-5.5 4Z"/></svg>';
    }
    lbl.textContent = 'Starter';
  }
  if (rst) rst.style.display = meta ? 'block' : 'none';
  document.querySelectorAll('.tb-opt-st[data-st-opt]').forEach(btn => {
    const on = btn.dataset.stOpt === s;
    btn.classList.toggle('active', on);
    btn.setAttribute('aria-checked', on ? 'true' : 'false');
  });
  document.querySelectorAll('.stvar-wrap').forEach(wrap => {
    const emp = wrap.querySelector('.stvar-empty');
    if (emp) {
      const hideEmp = (s !== 'none');
      emp.setAttribute('aria-hidden', hideEmp ? 'true' : 'false');
      if ('inert' in emp) emp.inert = hideEmp;
    }
    wrap.querySelectorAll('.stvar-pane').forEach(p => {
      const active = (s !== 'none') && p.classList.contains('stvar-' + s);
      p.setAttribute('aria-hidden', active ? 'false' : 'true');
      if ('inert' in p) p.inert = !active;
    });
  });
}
function setStarter(st, anchorEl, _fromGiftChoice) {
  const s = ['snivy', 'tepig', 'oshawott'].includes(st) ? st : 'none';
  const anchor = anchorEl || _findViewportAnchor('.gift-choice-card, .stvar-wrap, .sd-card, .mb-card, .chapter');
  _withZeroScrollShift(anchor, () => {
    document.documentElement.dataset.starter = s;
    _savePref('bb2_guide_starter', s === 'none' ? '' : s);
    syncStarterBtns();
    if (!_fromGiftChoice) {
      document.querySelectorAll('.gift-choice-card[data-starter-sync="1"]').forEach(card => {
        applyGiftChoice(card, s === 'none' ? '' : s, true);
      });
    }
    if (window._refreshJourneyBar) window._refreshJourneyBar();
  });
}
const GIFT_CHOICE_KEY = 'bb2_guide_gift_choices_v1';
let GIFT_CHOICES = {};
try { GIFT_CHOICES = JSON.parse(localStorage.getItem(GIFT_CHOICE_KEY) || '{}') || {}; } catch(e) { GIFT_CHOICES = {}; }
function saveGiftChoices() {
  try { localStorage.setItem(GIFT_CHOICE_KEY, JSON.stringify(GIFT_CHOICES)); } catch(e) {}
}
function previewGiftChoice(optEl, idx) {
  const card = optEl ? optEl.closest('.gift-choice-card') : null;
  if (!card) return;
  card.querySelectorAll('.gp-choice-opt').forEach(o => o.classList.toggle('previewing', Number(o.dataset.choiceIdx) === idx));
  card.querySelectorAll('.gp-choice-pane').forEach(p => {
    const on = Number(p.dataset.choicePane) === idx;
    p.classList.toggle('active', on);
    p.inert = !on;
    p.setAttribute('aria-hidden', on ? 'false' : 'true');
  });
}
function renderGiftChoiceState(card, chosenVal) {
  const opts = Array.from(card.querySelectorAll('.gp-choice-opt'));
  const statusEl = card.querySelector('[data-choice-status]');
  let chosenOpt = null;
  opts.forEach(o => {
    const val = o.dataset.choiceVal;
    const nm = o.dataset.choiceNm || val;
    const isClaimed = !!chosenVal && val === chosenVal;
    const isSkipped = !!chosenVal && val !== chosenVal;
    o.classList.toggle('claimed', isClaimed);
    o.classList.toggle('skipped', isSkipped);
    const ico = o.querySelector('.gp-claim-ico');
    const txt = o.querySelector('.gp-claim-txt');
    const btn = o.querySelector('.gp-claim-btn');
    if (isClaimed) {
      chosenOpt = o;
      // Inherit button text colour (white/dark) — never force emerald on the green fill
      if (ico) ico.innerHTML = _trkUiIc('check');
      if (txt) txt.innerHTML = 'Claimed<span class="gp-claim-long"> · In Pokédex</span>';
      if (btn) btn.title = `Click to unclaim ${nm}`;
    } else if (isSkipped) {
      if (ico) ico.textContent = '—';
      if (txt) txt.innerHTML = 'Switch<span class="gp-claim-long"> Pick</span>';
      if (btn) btn.title = `Switch your choice to ${nm} (unchecks previous pick)`;
    } else {
      if (ico) ico.innerHTML = _trkUiIc('dot');
      if (txt) txt.innerHTML = `Claim<span class="gp-claim-long"> ${esc(nm)}</span>`;
      if (btn) btn.title = `Claim ${nm} (marks others skipped & adds to Pokédex)`;
    }
  });
  if (statusEl) {
    if (chosenOpt) {
      statusEl.innerHTML = `${_trkUiIc('check')} ${esc(chosenOpt.dataset.choiceNm)}<span class="k-extra"> · In Pokédex</span>`;
      statusEl.title = `Claimed: ${chosenOpt.dataset.choiceNm} · In Pokédex`;
      statusEl.classList.add('claimed');
    } else {
      statusEl.innerHTML = `${_trkUiIc('dot')} Choose 1<span class="k-extra"> of ${opts.length}</span>`;
      statusEl.title = `Choose 1 of ${opts.length}`;
      statusEl.classList.remove('claimed');
    }
  }
  if (chosenOpt) {
    previewGiftChoice(chosenOpt, Number(chosenOpt.dataset.choiceIdx));
  } else {
    card.querySelectorAll('.gp-choice-pane').forEach(p => {
      const on = p.classList.contains('active');
      p.inert = !on;
      p.setAttribute('aria-hidden', on ? 'false' : 'true');
    });
  }
}
function applyGiftChoice(card, nextVal, fromStarterSync) {
  if (!card) return;
  const grp = card.dataset.choiceGroup || '';
  if (!grp) return;
  const prevVal = GIFT_CHOICES[grp] || '';
  const opts = Array.from(card.querySelectorAll('.gp-choice-opt'));
  const prevOpt = opts.find(o => o.dataset.choiceVal === prevVal);
  const nextOpt = opts.find(o => o.dataset.choiceVal === nextVal);
  const trkKey = 'gift:choice:' + grp;

  if (prevOpt && prevOpt !== nextOpt) {
    const prevPidx = prevOpt.dataset.choicePidx;
    if (prevPidx && TRK['mon:' + prevPidx]) {
      delete TRK['mon:' + prevPidx];
      syncTrkKey('mon:' + prevPidx);
    }
  }
  if (nextOpt) {
    GIFT_CHOICES[grp] = nextVal;
    TRK[trkKey] = 1;
    const nextPidx = nextOpt.dataset.choicePidx;
    if (nextPidx) {
      TRK['mon:' + nextPidx] = 1;
      syncTrkKey('mon:' + nextPidx);
    }
  } else {
    delete GIFT_CHOICES[grp];
    delete TRK[trkKey];
  }
  saveGiftChoices();
  saveTrk();
  syncTrkKey(trkKey);
  renderGiftChoiceState(card, nextOpt ? nextVal : '');
  updateTrackerBtn();
  appState.trkVersion++;
  if (!fromStarterSync && card.dataset.starterSync === '1') {
    setStarter(nextOpt ? nextVal : 'none', card, true);
  }
}
function claimGiftChoice(card, val) {
  if (!card) return;
  const grp = card.dataset.choiceGroup || '';
  const cur = GIFT_CHOICES[grp] || '';
  applyGiftChoice(card, cur === val ? '' : val, false);
}
function hydrateGiftChoices() {
  const curStarter = ['snivy', 'tepig', 'oshawott'].includes(document.documentElement.dataset.starter)
    ? document.documentElement.dataset.starter : '';
  document.querySelectorAll('.gift-choice-card').forEach(card => {
    const grp = card.dataset.choiceGroup || '';
    let val = GIFT_CHOICES[grp] || '';
    if (card.dataset.starterSync === '1') {
      if (curStarter && curStarter !== val) {
        val = curStarter;
        GIFT_CHOICES[grp] = val;
        saveGiftChoices();
      } else if (!curStarter && val) {
        document.documentElement.dataset.starter = val;
        _savePref('bb2_guide_starter', val);
        syncStarterBtns();
      }
    }
    if (val) {
      const opt = card.querySelector(`.gp-choice-opt[data-choice-val="${CSS.escape(val)}"]`);
      const trkKey = 'gift:choice:' + grp;
      let dirty = false;
      if (!TRK[trkKey]) { TRK[trkKey] = 1; dirty = true; }
      if (opt && opt.dataset.choicePidx && !TRK['mon:' + opt.dataset.choicePidx]) {
        TRK['mon:' + opt.dataset.choicePidx] = 1;
        syncTrkKey('mon:' + opt.dataset.choicePidx);
        dirty = true;
      }
      if (dirty) { saveTrk(); syncTrkKey(trkKey); updateTrackerBtn(); }
    }
    renderGiftChoiceState(card, val);
  });
}
function switchLocalVar(btn, paneId) {
  const box = btn.closest('.var-switcher');
  if (!box) return;
  box.querySelectorAll('.lvar-btn').forEach(b => b.classList.remove('active'));
  box.querySelectorAll('.lvar-pane').forEach(p => p.classList.remove('active'));
  btn.classList.add('active');
  const target = document.getElementById(paneId);
  if (target) target.classList.add('active');
}
function switchGiftEvo(btn, idx) {
  const box = btn.closest('.gp-evo-box');
  if (!box) return;
  box.querySelectorAll('.gp-evo-tab').forEach((b, i) => b.classList.toggle('active', i === idx));
  box.querySelectorAll('.gp-evo-pane').forEach(p => p.classList.toggle('active', Number(p.dataset.ep) === idx));
}
syncStarterBtns();
hydrateGiftChoices();

// Unified Header Dropdown Popovers (Reference, Starter, Difficulty) + Live Journey Path Scroll-Spy
function positionTopMenu(w) {
  if (!w || !w.classList.contains('open')) return;
  const pop = w.querySelector('.tb-pop');
  const btn = w.querySelector('button[aria-expanded]');
  if (!pop || !btn) return;
  if (window.innerWidth <= 720) {
    const tr = btn.getBoundingClientRect();
    const popW = pop.offsetWidth || pop.getBoundingClientRect().width || 278;
    const { top, left } = computeTopMenuPosition(tr, popW, window.innerWidth, 8, 12);
    pop.style.top = top + 'px';
    pop.style.left = left + 'px';
    pop.style.right = 'auto';
  } else {
    pop.style.top = '';
    pop.style.left = '';
    pop.style.right = '';
    const pr = pop.getBoundingClientRect();
    if (pr.left < 8) {
      pop.style.right = Math.round(pr.left - 8) + 'px';
    }
  }
}
function closeAllTopMenus(exceptId) {
  appState.mobTeamOpen = false;
  appState.mobMoreOpen = false;
  document.querySelectorAll('#site-header .tb-dd.open').forEach(w => {
    if (exceptId && w.id === exceptId) return;
    w.classList.remove('open');
    const b = w.querySelector('button[aria-expanded]');
    if (b) b.setAttribute('aria-expanded', 'false');
    const pop = w.querySelector('.tb-pop');
    if (pop) {
      pop.style.top = '';
      pop.style.left = '';
      pop.style.right = '';
    }
  });
}
function toggleTopMenu(wrapId, ev) {
  if (ev) ev.stopPropagation();
  const w = document.getElementById(wrapId);
  if (!w) return;
  const wasOpen = w.classList.contains('open');
  closeAllTopMenus(wrapId);
  const open = !wasOpen;
  w.classList.toggle('open', open);
  const b = w.querySelector('button[aria-expanded]');
  if (b) b.setAttribute('aria-expanded', open ? 'true' : 'false');
  if (open) {
    positionTopMenu(w);
  } else {
    const pop = w.querySelector('.tb-pop');
    if (pop) {
      pop.style.top = '';
      pop.style.left = '';
      pop.style.right = '';
    }
  }
}
window.addEventListener('resize', () => {
  document.querySelectorAll('#site-header .tb-dd.open').forEach(positionTopMenu);
}, { passive: true });
function toggleRefMenu(ev) { toggleTopMenu('tb-ref-wrap', ev); }
function closeRefMenu() { closeAllTopMenus(); }
document.addEventListener('click', (e) => {
  // Clicks inside the settings menu / team popover (or their toggles) keep them open
  if (!e.target.closest || !e.target.closest('.tb-dd, .qx-mob-pop, .qx-team-pop, #tb-menu-btn, #tb-team-btn')) closeAllTopMenus();
});
document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeAllTopMenus(); });

(function initJourneyScrollSpy() {
  const steps = Array.from(document.querySelectorAll('#journey-bar .j-step'));
  const fill = document.getElementById('journey-fill');
  const nowTxt = document.getElementById('hdr-now-txt');
  const nowDot = document.getElementById('hdr-now-dot');
  const dexLink = document.getElementById('tb-dex-link');
  const typesLink = document.getElementById('tb-types-link');
  const refBtn = document.getElementById('tb-ref-btn');
  if (!steps.length || !fill) return;

  const extraAnchors = [
    { id: 'toc', title: 'Map & Table of Contents', color: '#fbbf24', area: 'intro' },
  ];
  const refAnchors = [
    { id: 'controls-options', title: 'Controls, Bag & QoL Options', color: '#a855f7' },
    { id: 'app-tms', title: 'Appendix A · TM01–TM199', color: '#a855f7' },
    { id: 'app-grottos', title: 'Appendix B · Hidden Grottos (20)', color: '#10b981' },
    { id: 'app-econ', title: 'Appendix C · PokéMarts & Shops', color: '#f59e0b' },
    { id: 'app-moves', title: 'Appendix D · Complete Moves Directory', color: '#ec4899' },
    { id: 'app-legends', title: 'Appendix E · Legendaries & Gifts (155)', color: '#eab308' },
    { id: 'app-trades', title: 'Appendix F · In-Game Trades (35)', color: '#06b6d4' },
    { id: 'app-megastones', title: 'Appendix G · Mega Stones & Key Items', color: '#f59e0b' },
    { id: 'app-secrets', title: 'Appendix H · Secrets, Warp Ride & Venues', color: '#8b5cf6' },
    { id: 'app-parity-ref', title: 'Appendix I · Held Items, Shinies & Natures', color: '#0ea5e9' },
    { id: 'app-tutors', title: 'Appendix J · Move Tutors (69)', color: '#38bdf8' },
    { id: 'app-facilities', title: 'Appendix K · Battle Facilities (7)', color: '#fbbf24' },
  ].map(a => ({ ...a, el: document.getElementById(a.id) }));
  const refJumpPills = Array.from(document.querySelectorAll('#ref-jump-bar .ref-jump-pill'));
  const stepTargets = steps.map(el => ({
    el,
    secEl: document.getElementById(el.dataset.sec),
    bossEl: el.dataset.boss ? document.getElementById('boss-' + el.dataset.boss) : null,
    title: el.dataset.title || '',
    color: el.dataset.color || '#fbbf24',
  }));
  const allLocs = [
    ...stepTargets.map((s, idx) => ({ el: s.secEl, title: s.title, color: s.color, area: 'step', idx })),
    ...extraAnchors.map(a => ({ el: document.getElementById(a.id), title: a.title, color: a.color, area: a.area, idx: -1 })),
  ].filter(x => x.el);

  let raf = 0;
  let cachedDocH = -1;
  let cachedWinW = -1;
  let cachedYs = [];
  let cachedLocTops = [];
  let cachedEndY = 1;
  let cachedTrackLeft = 16;
  let cachedTrackW = 1;
  let cachedCenters = [];

  function getScrollY() {
    return window.scrollY || window.pageYOffset || document.documentElement.scrollTop || document.body.scrollTop || 0;
  }

  function measure(force) {
    const docH = document.documentElement.scrollHeight || document.body.scrollHeight || 0;
    const winW = window.innerWidth || 0;
    if (!force && docH === cachedDocH && winW === cachedWinW && cachedYs.length === stepTargets.length) return;
    cachedDocH = docH;
    cachedWinW = winW;
    const sy = getScrollY();
    cachedYs = stepTargets.map((s, idx) => {
      if (idx === 0) return 0;
      // RED (and any future battle-only stop) uses data-sec="boss-…" — prefer that block over the chapter shell
      if (s.el.dataset.sec && String(s.el.dataset.sec).startsWith('boss-')) {
        if (!s.bossEl || !s.bossEl.isConnected) {
          s.bossEl = document.getElementById(s.el.dataset.sec)
            || (s.el.dataset.boss ? document.getElementById('boss-' + s.el.dataset.boss) : null);
        }
        if (s.bossEl && s.bossEl.isConnected) return Math.max(0, s.bossEl.getBoundingClientRect().top + sy);
      }
      if ((!s.secEl || !s.secEl.isConnected) && s.el.dataset.sec) s.secEl = document.getElementById(s.el.dataset.sec);
      if (s.secEl && s.secEl.isConnected) return Math.max(0, s.secEl.getBoundingClientRect().top + sy);
      const fbId = s.el.dataset.fallbackSec;
      const fbEl = fbId ? document.getElementById(fbId) : null;
      if (fbEl && fbEl.isConnected) {
        const r = fbEl.getBoundingClientRect();
        return Math.max(0, r.top + sy + r.height * 0.65);
      }
      return Infinity;
    });
    cachedLocTops = allLocs.map(loc => (loc.el && loc.el.isConnected ? (loc.el.getBoundingClientRect().top + sy) : Infinity));
    cachedEndY = docH;
    const track = fill.parentElement;
    if (track && steps.length > 1) {
      cachedCenters = steps.map(st => st.offsetLeft + st.offsetWidth / 2);
      const firstC = cachedCenters[0];
      const lastC = cachedCenters[cachedCenters.length - 1];
      if (lastC > firstC) {
        track.style.left = firstC.toFixed(1) + 'px';
        track.style.right = 'auto';
        track.style.width = (lastC - firstC).toFixed(1) + 'px';
        cachedTrackLeft = firstC;
        cachedTrackW = lastC - firstC;
      } else {
        cachedTrackLeft = track.offsetLeft;
        cachedTrackW = Math.max(1, track.offsetWidth);
      }
    }
  }

  // ── Click / scrub the guide track ────────────────────────────────────────
  // Inverse of update()'s fill mapping: an x position on the track (journey-inner coords)
  // becomes the exact scrollY whose progress fill would end at that x.
  function trackXToScrollY(x) {
    measure(false);
    const n = cachedYs.length;
    if (n < 2 || cachedCenters.length !== n) return null;
    const ys = cachedYs;
    const hdrOff = getStickyHeaderOffset();
    const maxScrollY = Math.max(0, (document.documentElement.scrollHeight || 0) - (window.innerHeight || 900));
    const c = cachedCenters;
    if (x <= c[0]) return 0;
    // Last milestone is Trainer Red — scrubbing onto it lands on the battle, not the page footer
    if (x >= c[n - 1]) {
      if (!isFinite(ys[n - 1])) return maxScrollY;
      return Math.max(0, Math.min(maxScrollY, Math.round(ys[n - 1] - hdrOff)));
    }
    let i = 0;
    while (i < n - 2 && x > c[i + 1]) i++;
    const f = Math.max(0, Math.min(1, (x - c[i]) / Math.max(1, c[i + 1] - c[i])));
    let sy;
    if (i === 0) {
      sy = f * Math.max(1, ys[1] - hdrOff);
    } else {
      if (!isFinite(ys[i]) || !isFinite(ys[i + 1])) return null;
      sy = ys[i] + f * (ys[i + 1] - ys[i]) - hdrOff;
    }
    return Math.max(0, Math.min(maxScrollY, Math.round(sy)));
  }

  (function bindTrackScrub() {
    const bar = document.getElementById('journey-bar');
    const inner = document.getElementById('journey-inner') || bar;
    if (!bar || !inner) return;
    let drag = null; // { id, startClientX, startContentX, moved }
    let lastX = null;
    let settleT = 0;
    const contentX = (clientX) => clientX - inner.getBoundingClientRect().left;
    const seek = (x) => {
      lastX = x;
      const y = trackXToScrollY(x);
      if (y == null) return;
      window.scrollTo({ top: y, behavior: 'instant' });
    };
    // Lazy sections hydrating after a jump shift positions slightly — re-aim once things settle
    const settle = () => {
      clearTimeout(settleT);
      settleT = setTimeout(() => { if (!drag && lastX != null) seek(lastX); }, 300);
    };
    bar.addEventListener('pointerdown', (e) => {
      if (e.button !== 0 || document.documentElement.dataset.view !== 'guide') return;
      clearTimeout(settleT);
      drag = { id: e.pointerId, startClientX: e.clientX, startContentX: contentX(e.clientX), moved: false };
    });
    bar.addEventListener('pointermove', (e) => {
      if (!drag || e.pointerId !== drag.id) return;
      const dx = e.clientX - drag.startClientX;
      if (!drag.moved && Math.abs(dx) < 4) return;
      if (!drag.moved) {
        // Capture only once it's a real drag, so a plain click still reaches milestone links
        drag.moved = true;
        bar.classList.add('is-scrubbing');
        try { bar.setPointerCapture(drag.id); } catch (_) {}
      }
      // Offset from the grab point (stable even while the bar auto-scrolls to follow progress)
      seek(drag.startContentX + dx);
    });
    const end = (e) => {
      if (!drag || (e && e.pointerId !== drag.id)) return;
      const d = drag;
      drag = null;
      bar.classList.remove('is-scrubbing');
      try { bar.releasePointerCapture(d.id); } catch (_) {}
      if (e && e.type === 'pointerup' && !d.moved) {
        // Plain click on a milestone keeps its exact section jump; anywhere else seeks that position
        if (e.target && e.target.closest && e.target.closest('.j-step')) return;
        seek(d.startContentX);
        settle();
      }
      if (d.moved) {
        settle();
        // Swallow the click that follows a drag so a milestone link under the pointer doesn't jump
        const swallow = (ev) => { ev.preventDefault(); ev.stopPropagation(); };
        bar.addEventListener('click', swallow, { capture: true, once: true });
        setTimeout(() => bar.removeEventListener('click', swallow, { capture: true }), 0);
      }
    };
    bar.addEventListener('pointerup', end);
    bar.addEventListener('pointercancel', end);
  })();

  function update(forceMeasure, instantScroll) {
    raf = 0;
    const sy = getScrollY();
    const btt = document.getElementById('btt-btn');
    if (btt) btt.classList.toggle('show', sy > 560);
    const curView = document.documentElement.dataset.view || 'guide';
    if (curView === 'dex' || curView === 'profile' || curView === 'patcher' || curView === 'map') return;
    if (curView === 'ref') {
      const activePageDef = appState.activeRefPage ? REF_PAGE_BY_ID[appState.activeRefPage] : null;
      if (dexLink) dexLink.classList.remove('active');
      if (typesLink) typesLink.classList.remove('active');
      if (refBtn) refBtn.classList.add('active');
      if (nowTxt && nowDot) {
        nowTxt.textContent = activePageDef ? activePageDef.shortTitle : 'Reference & Appendices';
        nowDot.style.background = '#a855f7';
        nowDot.style.boxShadow = '0 0 8px #a855f7';
      }
      return;
    }
    if (!_isFastScrolling || forceMeasure || !cachedYs.length) measure(!!forceMeasure);
    const hdrOff = getStickyHeaderOffset();
    const y = sy <= 2 ? 0 : (sy + hdrOff);
    const ys = cachedYs;
    const n = ys.length;

    // Continuous smooth yellow progress fill from pixel 0 (Intro) through every milestone dot to End
    const maxScrollY = Math.max(1, (document.documentElement.scrollHeight || document.body.scrollHeight || 0) - (window.innerHeight || 900));
    const atBottom = sy >= maxScrollY - 6;
    let prog = 0;
    let curIdx = 0;
    if (atBottom) {
      curIdx = n - 1;
    } else {
      for (let i = 0; i < n; i++) {
        if (y + 6 >= ys[i]) curIdx = i;
      }
    }
    if (curIdx >= n - 1) {
      prog = n - 1;
    } else if (curIdx === 0) {
      const seg = Math.max(1, ys[1] - hdrOff);
      const frac = Math.max(0, Math.min(1, sy / seg));
      prog = frac;
    } else {
      const seg = Math.max(1, ys[curIdx + 1] - ys[curIdx]);
      const frac = Math.max(0, Math.min(1, (y - ys[curIdx]) / seg));
      prog = curIdx + frac;
    }

    let fillRatio = 0;
    if (cachedCenters.length === n && cachedTrackW > 1 && n > 1) {
      const i0 = Math.max(0, Math.min(n - 1, Math.floor(prog)));
      const i1 = Math.min(n - 1, i0 + 1);
      const f = prog - i0;
      const c0 = cachedCenters[i0];
      const c1 = cachedCenters[i1];
      const px = Math.max(0, Math.min(cachedTrackW, (c0 + (c1 - c0) * f) - cachedTrackLeft));
      fillRatio = px / cachedTrackW;
    } else {
      fillRatio = n > 1 ? Math.max(0, Math.min(1, prog / (n - 1))) : 0;
    }
    fill.style.transform = 'scaleX(' + fillRatio.toFixed(4) + ')';

    // Highlight current location across chapters + appendices + Pokédex
    let best = null;
    let bestTop = -Infinity;
    for (let i = 0; i < allLocs.length; i++) {
      const top = cachedLocTops[i];
      if (top <= (sy + hdrOff + 6) && top >= bestTop) {
        bestTop = top;
        best = allLocs[i];
      }
    }
    const inRef = best && best.area === 'ref';
    const inDex = best && best.area === 'dex';
    const inTypes = best && best.area === 'types';
    let curStepEl = null;
    steps.forEach((s, i) => {
      const isCur = !inRef && !inDex && i === curIdx;
      const isPassed = (inRef || inDex) ? true : (i < curIdx);
      s.classList.toggle('current', isCur);
      s.classList.toggle('passed', isPassed);
      if (isCur) curStepEl = s;
    });
    const jBar = document.getElementById('journey-bar');
    if (!_isFastScrolling && jBar && curStepEl && jBar.scrollWidth > jBar.clientWidth + 4) {
      const targetLeft = curStepEl.offsetLeft - (jBar.clientWidth / 2) + (curStepEl.offsetWidth / 2);
      if (Math.abs(jBar.scrollLeft - targetLeft) > 36) {
        if (instantScroll) {
          jBar.scrollLeft = Math.max(0, targetLeft);
        } else {
          jBar.scrollTo({ left: Math.max(0, targetLeft), behavior: 'smooth' });
        }
        if (typeof _updateOneScrollEdge === 'function') _updateOneScrollEdge(jBar);
      }
    }
    if (dexLink) dexLink.classList.toggle('active', document.documentElement.dataset.view === 'dex');
    // One page = one highlighted nav item: scrolling the Walkthrough never lights Reference / Types
    if (typesLink) typesLink.classList.remove('active');
    if (refBtn) refBtn.classList.remove('active');
    if (best && nowTxt && nowDot) {
      nowTxt.textContent = best.title;
      nowDot.style.background = best.color;
      nowDot.style.boxShadow = `0 0 8px ${best.color}`;
    } else if (nowTxt && nowDot && sy < 400) {
      nowTxt.textContent = 'Map & Contents';
      nowDot.style.background = '#fbbf24';
      nowDot.style.boxShadow = '0 0 8px #fbbf24';
    }
  }
  function sched() { if (!raf) raf = requestAnimationFrame(() => update(false, false)); }
  window._refreshJourneyBar = (instant) => update(true, !!instant);
  window.addEventListener('scroll', sched, { passive: true });
  window.addEventListener('resize', () => update(true, false), { passive: true });
  window.addEventListener('load', () => { if (!_isBootHydrating) update(true, false); }, { passive: true });
  window.addEventListener('hashchange', () => setTimeout(() => update(false, false), 60), { passive: true });
  if (!_isBootHydrating) update(true, true);
})();

// Four-Page View Switcher (Walkthrough <-> Reference Compendium <-> Volume 2 National Pokédex <-> Trainer Profile & LiveSync)
let _savedGuideScrollY = 0;
function viewForAnchor(id) {
  if (!id) return 'guide';
  if (id === 'vol2-dex' || id === 'view-dex') return 'dex';
  if (isToolAnchor(id)) return 'profile';
  if (id === 'vol-patcher' || id === 'view-patcher') return 'patcher';
  if (id === 'world-map' || id === 'view-map') return 'map';
  if (id === 'vol-credits' || id === 'view-credits' || id.startsWith('credits-')) return 'credits';
  if (id === 'vol-features' || id === 'view-features' || id.startsWith('features-')) return 'features';
  if (
    id === 'vol-ref' || id === 'view-ref' ||
    id === 'controls-options' || id === 'type-chart-sec' || id === 'trainers-school' ||
    id.startsWith('app-') || isRefSubAnchor(id)
  ) return 'ref';
  const _imap = getIdMapSync();
  const _imapSec = _imap && _imap[id] ? String(_imap[id]).split(':')[0] : '';
  if (REF_SEC_SET.has(id) || (_imapSec && REF_SEC_SET.has(_imapSec))) return 'ref';
  const el = document.getElementById(id);
  if (el && el.closest) {
    if (el.closest('#view-ref')) return 'ref';
    if (el.closest('#view-dex')) return 'dex';
    if (el.closest('#view-profile')) return 'profile';
    if (el.closest('#view-patcher')) return 'patcher';
    if (el.closest('#view-credits')) return 'credits';
    if (el.closest('#view-features')) return 'features';
  }
  return 'guide';
}
let _skipUrlWrite = false;

function _writeViewUrl(view, targetId) {
  if (_skipUrlWrite) return;
  try {
    writeRoute(routeFromViewTarget(view, targetId, getIdMapSync()), { replace: true });
  } catch (e) {}
}

function setGuideView(view, targetId) {
  const next = (view === 'dex' || view === 'ref' || view === 'profile' || view === 'patcher' || view === 'map' || view === 'credits' || view === 'features') ? view : 'guide';
  const prev = document.documentElement.dataset.view || 'guide';
  const vGuide = document.getElementById('view-guide');
  const vRef = document.getElementById('view-ref');
  const vDex = document.getElementById('view-dex');
  const vProf = document.getElementById('view-profile');
  const vPatch = document.getElementById('view-patcher');
  const vCred = document.getElementById('view-credits');
  const vFeat = document.getElementById('view-features');
  const vMap = document.getElementById('view-map');
  const dexBtn = document.getElementById('tb-dex-link');
  const profBtn = document.getElementById('tb-prof-btn');
  const patchBtn = document.getElementById('tb-patch-btn');
  const nowTxt = document.getElementById('hdr-now-txt');
  const nowDot = document.getElementById('hdr-now-dot');
  const typesLink = document.getElementById('tb-types-link');
  const refBtn = document.getElementById('tb-ref-btn');
  if (!vGuide || !vDex) return;

  const prevScrollY = window.scrollY || window.pageYOffset || document.documentElement.scrollTop || 0;
  if (prev === 'guide' && next !== 'guide') {
    _savedGuideScrollY = prevScrollY;
  }

  document.documentElement.dataset.view = next;
  appState.view = next;
  _scrollDir = 0;
  vGuide.hidden = (next !== 'guide');
  if (vRef) vRef.hidden = (next !== 'ref');
  vDex.hidden = (next !== 'dex');
  if (vProf) vProf.hidden = (next !== 'profile');
  if (vPatch) vPatch.hidden = (next !== 'patcher');
  if (vCred) vCred.hidden = (next !== 'credits');
  if (vFeat) vFeat.hidden = (next !== 'features');
  if (vMap) vMap.hidden = (next !== 'map');
  syncHeaderOffsetVar();
  requestAnimationFrame(syncHeaderOffsetVar);

  if (dexBtn) {
    const inDex = (next === 'dex');
    dexBtn.classList.toggle('active', inDex);
    dexBtn.setAttribute('aria-pressed', inDex ? 'true' : 'false');
    dexBtn.title = inDex
      ? 'Viewing Volume 2 National Pokédex (click to return to Walkthrough)'
      : 'Switch to Volume 2 National Pokédex (1372 Entries)';
  }
  if (profBtn) {
    // Sync icon is LiveSync-only — other tools highlight via the header Tools control.
    const syncPage = next === 'profile' ? resolveToolPageId(targetId) : null;
    const inSync = syncPage === 'sync';
    profBtn.classList.toggle('active', inSync);
    profBtn.setAttribute('aria-pressed', inSync ? 'true' : 'false');
  }
  if (patchBtn) {
    const inPatch = (next === 'patcher');
    patchBtn.classList.toggle('active', inPatch);
    patchBtn.setAttribute('aria-pressed', inPatch ? 'true' : 'false');
  }

  if (next === 'features') {
    if (typesLink) typesLink.classList.remove('active');
    if (refBtn) refBtn.classList.remove('active');
    if (nowTxt && nowDot) {
      nowTxt.textContent = 'Features & Redux';
      nowDot.style.background = '#38bdf8';
      nowDot.style.boxShadow = '0 0 8px #38bdf8';
    }
    const featSubTarget = (targetId && targetId.startsWith('features-')) ? targetId : '';
    ensureFeaturesLoaded().then(() => {
      if (featSubTarget) {
        requestAnimationFrame(() => scrollToAnchor(featSubTarget, { behavior: 'instant', centerIfSmall: false, updateHash: false }));
      }
    }).catch(() => {});
    if (!featSubTarget) {
      window.scrollTo({ top: 0, behavior: 'instant' });
    }
    if (_isBootHydrating) _finishBootHashReveal();
    _writeViewUrl('features', featSubTarget || '');
  } else if (next === 'credits') {
    if (typesLink) typesLink.classList.remove('active');
    if (refBtn) refBtn.classList.remove('active');
    if (nowTxt && nowDot) {
      nowTxt.textContent = 'Credits & Attributions';
      nowDot.style.background = '#fbbf24';
      nowDot.style.boxShadow = '0 0 8px #fbbf24';
    }
    const credSubTarget = (targetId && targetId.startsWith('credits-')) ? targetId : '';
    ensureCreditsLoaded().then(() => {
      if (credSubTarget) {
        requestAnimationFrame(() => scrollToAnchor(credSubTarget, { behavior: 'instant', centerIfSmall: false, updateHash: false }));
      }
    }).catch(() => {});
    if (!credSubTarget) {
      window.scrollTo({ top: 0, behavior: 'instant' });
    }
    if (_isBootHydrating) _finishBootHashReveal();
    _writeViewUrl('credits', credSubTarget || '');
  } else if (next === 'map') {
    // Mobile World Map page (/map) — the desktop modal is opened directly, not via a view
    if (typesLink) typesLink.classList.remove('active');
    if (refBtn) refBtn.classList.remove('active');
    if (nowTxt && nowDot) {
      nowTxt.textContent = 'World Map';
      nowDot.style.background = '#ffbd31';
      nowDot.style.boxShadow = '0 0 8px #ffbd31';
    }
    window.scrollTo({ top: 0, behavior: 'instant' });
    if (_isBootHydrating) _finishBootHashReveal();
    _writeViewUrl('map', '');
  } else if (next === 'patcher') {
    if (typesLink) typesLink.classList.remove('active');
    if (refBtn) refBtn.classList.remove('active');
    if (nowTxt && nowDot) {
      nowTxt.textContent = '3DS CIA & ROM Patcher';
      nowDot.style.background = '#fbbf24';
      nowDot.style.boxShadow = '0 0 8px #fbbf24';
    }
    ensurePatcherLoaded().catch(() => {});
    window.scrollTo({ top: 0, behavior: 'instant' });
    if (_isBootHydrating) _finishBootHashReveal();
    _writeViewUrl('patcher', '');
  } else if (next === 'profile') {
    const toolPage = resolveToolPageId(targetId);
    const toolDef = TOOL_PAGE_BY_ID[toolPage] || null;
    appState.activeToolPage = toolPage;
    if (typesLink) typesLink.classList.remove('active');
    if (refBtn) refBtn.classList.remove('active');
    if (nowTxt && nowDot) {
      nowTxt.textContent = toolDef ? toolDef.shortTitle : 'Tools';
      nowDot.style.background = '#38bdf8';
      nowDot.style.boxShadow = '0 0 8px #38bdf8';
    }
    ensureProfileLoaded().then(() => {
      if (typeof window.setProfileTab === 'function' && !window.setProfileTab.__stub) {
        // A caller may pick a tool right after opening the view (setGuideView('profile'); setProfileTab('calc')) —
        // honour the latest choice instead of snapping back to the page resolved when the view opened.
        const latest = appState.view === 'profile' && appState.activeToolPage ? appState.activeToolPage : toolPage;
        window.setProfileTab(latest, { skipHash: true });
      } else if (typeof window.pfRenderAll === 'function') {
        window.pfRenderAll();
      }
      if (vProf) syncScrollEdgeFades(vProf);
    }).catch(() => {});
    window.scrollTo({ top: 0, behavior: 'instant' });
    if (_isBootHydrating) _finishBootHashReveal();
    _writeViewUrl('profile', toolPage);
    requestAnimationFrame(() => { if (vProf) syncScrollEdgeFades(vProf); });
  } else if (next === 'dex') {
    if (typesLink) typesLink.classList.remove('active');
    if (refBtn) refBtn.classList.remove('active');
    if (nowTxt && nowDot) {
      nowTxt.textContent = 'Volume 2 · National Pokédex';
      nowDot.style.background = '#34d399';
      nowDot.style.boxShadow = '0 0 8px #34d399';
    }
    if (!dexIdxReady) {
      ensureDexIndexLoaded().then(() => { appState.dexIdxReady = true; }).catch(() => {});
    }
    if (!dexReady) {
      setTimeout(() => { ensureCoreLoaded().catch(() => {}); ensureDexLoaded().catch(() => {}); }, 80);
    }
    if (prevScrollY > 0) {
      window.scrollTo({ top: 0, behavior: 'instant' });
    }
    if (_isBootHydrating) _finishBootHashReveal();
    requestAnimationFrame(() => {
      const rail = vDex.querySelector('.dex-chip-rail');
      if (rail) syncScrollEdgeFades(rail.parentElement || rail);
    });
    const q = document.getElementById('dex-q');
    if (q && window.innerWidth > 720) setTimeout(() => q.focus({ preventScroll: true }), 60);
    _writeViewUrl('dex', '');
  } else if (next === 'ref') {
    const cleanTgt = (targetId || '').replace(/^#/, '');
    const pageId = resolveRefPageId(cleanTgt, getIdMapSync());
    const pageDef = pageId ? REF_PAGE_BY_ID[pageId] : null;
    appState.activeRefPage = pageId;
    if (typesLink) typesLink.classList.remove('active');
    if (refBtn) refBtn.classList.add('active');
    if (nowTxt && nowDot) {
      nowTxt.textContent = pageDef ? pageDef.shortTitle : 'Reference & Appendices';
      nowDot.style.background = '#a855f7';
      nowDot.style.boxShadow = '0 0 8px #a855f7';
    }
    _writeViewUrl('ref', cleanTgt || pageId || '');
    if (pageDef) {
      // Synchronously reveal the active appendix section so sub-anchor measurement never sees hidden=true before Svelte flushes
      if (vRef) {
        vRef.querySelectorAll('section[id]').forEach((s) => {
          s.hidden = s.id !== pageDef.sectionId;
        });
      }
      const secEl = document.getElementById(pageDef.sectionId);
      if (secEl) {
        secEl.hidden = false;
        if (pageDef.parityCardId) secEl.dataset.parityPage = pageDef.parityCardId;
        else if (secEl.id === 'app-parity-ref') delete secEl.dataset.parityPage;
      }
      const isSubAnchor = cleanTgt && cleanTgt !== pageId && cleanTgt !== pageDef.sectionId;
      window.scrollTo({ top: 0, behavior: 'instant' });
      const finishRefOpen = () => {
        if (isSubAnchor) {
          _ensureTargetVisibleInRef(cleanTgt);
          if (cleanTgt.startsWith('tutor-') || cleanTgt.startsWith('fac-')) {
            window.dispatchEvent(new CustomEvent('bb2:ref-subtarget', { detail: { id: cleanTgt } }));
            if (_isBootHydrating) _finishBootHashReveal();
          } else {
            scrollToAnchor(cleanTgt, {
              behavior: 'instant',
              centerIfSmall: true,
              flashClass: 'warp-jump-hi',
              updateHash: false,
              isBoot: _isBootHydrating,
            });
          }
        } else {
          window.scrollTo({ top: 0, behavior: 'instant' });
          if (_isBootHydrating) _finishBootHashReveal();
        }
        if (vRef) syncScrollEdgeFades(vRef);
      };
      if (secEl && secEl.classList.contains('lazy-sec')) {
        hydrateSection(secEl, { skipAnchor: true, force: true }).then(() => requestAnimationFrame(finishRefOpen)).catch(finishRefOpen);
      } else {
        requestAnimationFrame(finishRefOpen);
      }
    } else {
      window.scrollTo({ top: 0, behavior: 'instant' });
      if (_isBootHydrating) _finishBootHashReveal();
    }
    requestAnimationFrame(() => {
      if (vRef) syncScrollEdgeFades(vRef);
      if (!_isBootHydrating && window._refreshJourneyBar) window._refreshJourneyBar();
    });
  } else {
    _writeViewUrl(
      'guide',
      targetId && targetId !== 'top' && targetId !== 'view-guide' ? targetId : '',
    );
    if (targetId === 'top' || targetId === 'view-guide') {
      window.scrollTo({ top: 0, behavior: 'instant' });
      document.documentElement.scrollTop = 0;
      document.body.scrollTop = 0;
      if (_isBootHydrating) _finishBootHashReveal();
    } else if (targetId) {
      const isBlock = targetId.startsWith('zone-') || targetId.startsWith('ch-') || targetId.startsWith('app-') || targetId.startsWith('boss-') || targetId.startsWith('enc-card-') || targetId.startsWith('gift-') || targetId === 'join-avenue';
      scrollToAnchor(targetId, { behavior: 'instant', centerIfSmall: !isBlock, isBoot: _isBootHydrating });
    } else {
      window.scrollTo({ top: _savedGuideScrollY, behavior: 'instant' });
      if (_isBootHydrating) _finishBootHashReveal();
    }
    requestAnimationFrame(() => {
      _flushVisibleLazy();
      if (!_isBootHydrating && window._refreshJourneyBar) window._refreshJourneyBar();
    });
  }
  _lastScrollY = window.scrollY || window.pageYOffset || 0;
  _lastScrollTs = performance.now();
}
function toggleDexView() {
  setGuideView(document.documentElement.dataset.view === 'dex' ? 'guide' : 'dex');
}
function toggleProfileView() {
  const isSyncActive =
    document.documentElement.dataset.view === 'profile' &&
    appState.activeToolPage === 'sync';
  if (isSyncActive) setGuideView('guide');
  else setGuideView('profile', 'sync');
}
function togglePatcherView() {
  setGuideView(document.documentElement.dataset.view === 'patcher' ? 'guide' : 'patcher');
}
function toggleCreditsView() {
  setGuideView(document.documentElement.dataset.view === 'credits' ? 'guide' : 'credits');
}
function toggleFeaturesView() {
  setGuideView(document.documentElement.dataset.view === 'features' ? 'guide' : 'features');
}
document.addEventListener('click', e => {
  if (e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
  const a = e.target && e.target.closest ? e.target.closest('a[href^="#"]') : null;
  if (!a) return;
  let id = (a.getAttribute('href') || '').slice(1);
  if (!id) return;
  if (id === 'app-grottos') {
    const spread = a.closest('.route-spread[id^="zone-"]');
    if (spread) {
      const akRows = a.closest('.ak-rows');
      const siblings = akRows ? Array.from(akRows.querySelectorAll('a[href="#app-grottos"]')) : [];
      const idx = Math.max(0, siblings.indexOf(a));
      id = resolveGrottoAnchor(a.textContent || '', spread.id, idx);
    }
  } else if (id === 'app-legends' && /liberty|victini|pier/i.test((a.closest('.c-dir-row, .ak-row, .wt-stage')?.textContent || a.textContent || ''))) {
    id = 'leg-494-0';
  }
  e.preventDefault();
  if (typeof closeAllTopMenus === 'function') closeAllTopMenus();
  const curView = document.documentElement.dataset.view || 'guide';
  const targetView = viewForAnchor(id);
  if (targetView === 'dex') {
    setGuideView('dex');
  } else if (targetView !== curView) {
    const nextTgt = (id === 'view-guide' || id === 'top') ? 'top' : ((id === 'vol-ref' || id === 'view-ref') ? '' : id);
    setGuideView(targetView, nextTgt);
  } else {
    const isBlock = id === 'view-guide' || id === 'vol-ref' || id === 'view-ref' || id.startsWith('zone-') || id.startsWith('ch-') || id.startsWith('app-') || id.startsWith('boss-') || id.startsWith('enc-card-') || id.startsWith('gift-') || id === 'unova-backtracking' || id === 'toc' || id === 'trainers-school' || id === 'type-chart-sec';
    scrollToAnchor(id, { behavior: 'smooth', centerIfSmall: !isBlock, updateHash: true });
  }
});
function _applyRoute(route, { fromPop = false } = {}) {
  const { view, targetId } = routeToViewTarget(route);
  const curView = document.documentElement.dataset.view || 'guide';
  if (fromPop) _skipUrlWrite = true;
  try {
    if (view === 'guide' && targetId && curView === 'guide') {
      scrollToAnchor(targetId, { behavior: 'instant', updateHash: false });
    } else if (view === 'ref' && targetId && curView === 'ref' && route.anchor && route.page === appState.activeRefPage) {
      scrollToAnchor(targetId, { behavior: 'instant', updateHash: false });
    } else {
      setGuideView(view, targetId);
    }
  } finally {
    _skipUrlWrite = false;
  }
}

bindRouter((route, meta) => _applyRoute(route, meta));

{
  const _bootRoute = migrateLegacyHashIfNeeded();
  _applyRoute(_bootRoute, { fromPop: false });
}

// Two-Way Interactive TOC <-> Unova Region Map <-> Level Cap Ladder Sync
function initTocMapSync() {
  const toc = document.getElementById('toc');
  if (!toc || toc.dataset.tocBound) return;
  toc.dataset.tocBound = '1';
  // Expand button on the TOC map → full interactive World Map modal
  const mapHdr = toc.querySelector('.map-card > .map-hdr');
  if (mapHdr && !mapHdr.querySelector('.map-expand-btn')) {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'map-expand-btn';
    btn.title = 'Open the full interactive World Map';
    btn.setAttribute('aria-label', 'Open the full interactive World Map');
    btn.innerHTML = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9.5 2.5h4v4M13.5 2.5 9 7M6.5 13.5h-4v-4M2.5 13.5 7 9"/></svg>';
    mapHdr.appendChild(btn);
  }
  mapHdr?.querySelector('.map-expand-btn')?.addEventListener('click', (e) => {
    e.preventDefault();
    if (typeof window.openWorldMapModal === 'function') window.openWorldMapModal('unova');
  });
  const spotNum = document.getElementById('map-spot-num');
  const spotTtl = document.getElementById('map-spot-ttl');
  const spotSub = document.getElementById('map-spot-sub');
  const spotCap = document.getElementById('map-spot-cap');
  const rowsByPin = {};
  toc.querySelectorAll('.toc-ch-row[data-pin]').forEach(r => { rowsByPin[r.dataset.pin] = r; });
  const setActivePin = (pin) => {
    toc.querySelectorAll('[data-pin].is-hi').forEach(el => el.classList.remove('is-hi'));
    if (!pin) return;
    toc.querySelectorAll(`[data-pin="${CSS.escape(pin)}"]`).forEach(el => el.classList.add('is-hi'));
    const r = rowsByPin[pin];
    if (r && spotNum && spotTtl && spotSub && spotCap) {
      spotNum.textContent = r.dataset.spotNum || pin;
      spotNum.style.background = r.style.getPropertyValue('--pin-c') || '#fbbf24';
      spotNum.style.color = '#fff';
      spotTtl.textContent = r.dataset.spotTtl || '';
      spotSub.textContent = r.dataset.spotSub || '';
      spotCap.textContent = r.dataset.spotCap || '';
    }
  };
  toc.querySelectorAll('[data-pin]').forEach(el => {
    const p = el.dataset.pin;
    el.addEventListener('mouseenter', () => setActivePin(p));
    el.addEventListener('focus', () => setActivePin(p));
    el.addEventListener('mouseleave', () => setActivePin(''));
    el.addEventListener('blur', () => setActivePin(''));
  });
}
initTocMapSync();

// Theme Toggle (Auto/System, Dark, Light — live OS preference tracking + persistent storage)
const _themeMql = (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)')) || null;
const _savePref = savePref;
function _applyThemeMode(mode) {
  const osDark = !!(_themeMql && _themeMql.matches);
  const eff = (mode === 'system') ? (osDark ? 'dark' : 'light') : mode;
  document.documentElement.classList.add('no-trans');
  document.documentElement.dataset.themeMode = mode;
  document.documentElement.dataset.theme = eff;
  appState.themeMode = mode;
  appState.effectiveTheme = eff;
  const mtc = document.getElementById('meta-theme-color');
  if (mtc) mtc.setAttribute('content', eff === 'dark' ? '#09090b' : '#eae6dc');
  document.documentElement.style.backgroundColor = (eff === 'dark') ? '#09090b' : '#eae6dc';
  syncThemeBtn();
  if (!_isBootHydrating) {
    requestAnimationFrame(() => requestAnimationFrame(() => document.documentElement.classList.remove('no-trans')));
  }
}
function syncThemeBtn() {
  const btn = document.getElementById('theme-btn');
  if (!btn) return;
  const mode = document.documentElement.dataset.themeMode || 'system';
  const isDark = document.documentElement.dataset.theme === 'dark';
  const svgAuto = '<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="8" cy="8" r="5.5"/><path d="M8 2.5v11A5.5 5.5 0 0 1 8 2.5Z" fill="currentColor"/></svg>';
  const svgDark = '<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M13 9.5A5.5 5.5 0 0 1 6.5 3a5.5 5.5 0 1 0 6.5 6.5Z"/></svg>';
  const svgLight = '<svg class="tb-ico-svg" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="8" cy="8" r="3"/><path d="M8 1.5v1.5M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M12.6 3.4l-1.1 1.1M4.5 11.5l-1.1 1.1"/></svg>';
  if (mode === 'system') {
    btn.innerHTML = svgAuto + '<span>Auto</span>';
    btn.title = `Theme: System (${isDark ? 'Dark' : 'Light'}) — Click to override`;
  } else if (mode === 'dark') {
    btn.innerHTML = svgDark + '<span>Dark</span>';
    btn.title = 'Theme: Dark (saved) — Click to switch';
  } else {
    btn.innerHTML = svgLight + '<span>Light</span>';
    btn.title = 'Theme: Light (saved) — Click to switch';
  }
  btn.setAttribute('aria-pressed', isDark ? 'true' : 'false');
}
function toggleTheme() {
  const mode = document.documentElement.dataset.themeMode || 'system';
  const osDark = !!(_themeMql && _themeMql.matches);
  let next;
  if (mode === 'system') next = osDark ? 'light' : 'dark';
  else if (mode === 'dark') next = osDark ? 'system' : 'light';
  else next = osDark ? 'dark' : 'system';
  _savePref('bb2_guide_theme', next);
  _applyThemeMode(next);
}
function setThemeMode(mode) {
  const next = (mode === 'dark' || mode === 'light') ? mode : 'system';
  _savePref('bb2_guide_theme', next);
  _applyThemeMode(next);
}
if (_themeMql) {
  const _onOsTheme = () => {
    if ((document.documentElement.dataset.themeMode || 'system') === 'system') _applyThemeMode('system');
  };
  if (_themeMql.addEventListener) _themeMql.addEventListener('change', _onOsTheme);
  else if (_themeMql.addListener) _themeMql.addListener(_onOsTheme);
}
_applyThemeMode(document.documentElement.dataset.themeMode || 'system');
  // Reference Parity helpers (available without loading Profile bundle)
  window.filterWildHeld = function(q) {
    const s = (q || '').trim().toLowerCase();
    document.querySelectorAll('#wh-tbody tr').forEach((tr) => {
      tr.hidden = !!(s && !(tr.dataset.whq || '').includes(s));
    });
  };
  window.selectNatureCell = function(td, name, eff) {
    document.querySelectorAll('.nat-tbl td.active').forEach((x) => x.classList.remove('active'));
    td.classList.add('active');
    const out = document.getElementById('nat-readout');
    if (out) out.innerHTML = `<b>${esc(name)}</b> — ${esc(eff)}`;
  };
  window.calcLoadTrainerMon = function(tmk, side) {
    ensureProfileLoaded().then(() => {
      if (typeof window.calcLoadTrainerMon === 'function' && !window.calcLoadTrainerMon.__stub) {
        window.calcLoadTrainerMon(tmk, side);
      }
    });
  };
  window.calcLoadTrainerMon.__stub = true;
  window.setProfileTab = function(tab, opts) {
    const resolved = resolveToolPageId(tab);
    appState.activeToolPage = resolved;
    if (document.documentElement.dataset.view !== 'profile') {
      setGuideView('profile', resolved);
      return;
    }
    ensureProfileLoaded().then(() => {
      if (typeof window.setProfileTab === 'function' && !window.setProfileTab.__stub) {
        window.setProfileTab(resolved, opts);
      }
    });
  };
  window.setProfileTab.__stub = true;

  // Hover/focus prefetching for chapter & appendix chunks
  document.addEventListener('pointerover', (e) => {
    const a = e.target && e.target.closest ? e.target.closest('a[href^="#"]') : null;
    if (!a) return;
    const id = (a.getAttribute('href') || '').slice(1);
    if (!id) return;
    const sec = document.getElementById(id);
    if (sec && sec.dataset && sec.dataset.chunk) {
      prefetchSectionChunk(sec.dataset.chunk);
    } else {
      const imap = getIdMapSync();
      const rawLoc = imap && imap[id];
      const secId = rawLoc ? String(rawLoc).split(':')[0] : '';
      if (secId) {
        const s2 = document.getElementById(secId);
        if (s2 && s2.dataset && s2.dataset.chunk) prefetchSectionChunk(s2.dataset.chunk);
      }
    }
  }, { passive: true });

  // Expose interactive API on window for static chapter HTML onclick handlers & Svelte components
  Object.assign(window, {
    MAPS_META, MOVES, ITEMS_DB, ABILITIES_DB, DEX, DEX_BY_I, DEX_BY_NAME, DEX_BY_DEXNUM,
    MON_IMG, TR_SPR_IMG, ITEM_ICONS, TYPE_IMG, CAT_IMG, TYPES, TCOL, TFG, TYPE_EFF, CAT_LBL,
    PF_DATA, TRK, saveTrk, isTrk, esc, tpill, catImg, trkKeyForTid,
    getMapImg, getShinyImg, getTrainers, getTrainerMons, getBossByPidx,
    observeLazyImgs, hydrateImgsNow, hydrateSection, hydrateDetails, ensureTargetHydrated, ensureTargetHydratedAsync,
    scrollToAnchor, syncHeaderOffsetVar, syncScrollEdgeFades,
    showAtlasTip, moveAtlasTip, hideAtlasTip, pinTooltipHtml, getActiveMapPins,
    layoutAtlasViewport, setAtlasVariant, toggleAtlasLabels, toggleAtlasLayer,
    openMapLayerMenu, closeMapLayerMenu, setMapLayer,
    hiZonePin, hiCastelia, stepAtlasZoom, setAtlasZoomPct, fitAtlasZoom,
    toggleModalAtlasLabels, openAtlasZoomByZid, closeAtlasZoom,
    openInteriorMap, exitInteriorMap, hiModalPin,
    scrollToMapTrainer, scrollToMapBattleEvent, scrollToMapTarget, scrollToMapZone,
    switchSeason, applyGuideSeason, switchLocalVar, switchGiftEvo,
    filterRT, filterTable, setMartCat, filterMarts, setMoveCat, filterMoves,
    setLegendCat, filterLegends, setTradeCat, filterTrades,
    setKeyItemCat, filterKeyItems,
    openTrainerModal, setTrainerStage, switchTrainerModalDiff, openDexModal, openStaticEncounterModal, openStaticFromAtlasPin, openItemModal, openMoveModal, openAbilityModal,
    closeGuideModal, guideModalBack, scrollFormBar, switchDexMvTab, toggleDexModalShiny,
    _gmFilterList, _gmSwitchCompTab, _gmSwitchTrkTab,
    jumpToGuideAnchor, jumpToTrainerInGuide,
    openTrackerModal, setTrkHideDone, syncTrkKey, syncTrkGroups, syncBadgeBars,
    exportTrkJson, importTrkJson, askResetAllTrk, cancelResetAllTrk, confirmResetAllTrk, resetAllTrk,
    updateTrackerBtn, toggleBossBadge, showGuideToast, hideGuideToast,
    setDifficulty, applyDiffScaling, syncDiffBtns, setStarter, syncStarterBtns,
    previewGiftChoice, claimGiftChoice, hydrateGiftChoices,
    closeAllTopMenus, toggleTopMenu, toggleRefMenu, closeRefMenu,
    viewForAnchor, setGuideView, toggleDexView, toggleProfileView, togglePatcherView, toggleCreditsView, toggleFeaturesView,
    __bb2EnsureCredits: ensureCreditsLoaded,
    __bb2EnsureFeatures: ensureFeaturesLoaded,
    toggleTheme, setThemeMode,
    __bb2InitTypeChart: initTypeChart,
    __bb2InitTocMapSync: initTocMapSync,
    __bb2HydrateImgEl: _hydrateImgEl,
    __bb2SyncTrkRoot: _syncTrkRoot,
    __bb2FinishBootHashReveal: _finishBootHashReveal,
    __bb2EnsureProfile: ensureProfileLoaded,
    __bb2GetProfileDeps: () => ({
      PF_DATA, DEX, DEX_BY_I, DEX_BY_NAME, DEX_BY_DEXNUM,
      MON_IMG, ITEM_ICONS, MOVES, ITEMS_DB, ABILITIES_DB,
      TYPES, TCOL, TFG, TYPE_EFF, TYPE_IMG, CAT_IMG, CAT_LBL,
      TRK, saveTrk, updateTrackerBtn, syncTrkRoot: _syncTrkRoot,
      esc, tpill, catImg, getTrainers, getTrainerMons, getScaledMon, getShinyImg,
      openDexModal, openStaticEncounterModal, openTrainerModal, openItemModal,
      setGuideView, scrollToAnchor, showGuideToast,
      setDifficulty, setStarter, trkKeyForTid,
      syncToolPage: (pageId, opts) => {
        const resolved = resolveToolPageId(pageId);
        appState.activeToolPage = resolved;
        const toolDef = TOOL_PAGE_BY_ID[resolved] || null;
        const nowTxt = document.getElementById('hdr-now-txt');
        const nowDot = document.getElementById('hdr-now-dot');
        const profBtn = document.getElementById('tb-prof-btn');
        const inSync = document.documentElement.dataset.view === 'profile' && resolved === 'sync';
        if (profBtn) {
          profBtn.classList.toggle('active', inSync);
          profBtn.setAttribute('aria-pressed', inSync ? 'true' : 'false');
        }
        if (document.documentElement.dataset.view === 'profile' && nowTxt && nowDot) {
          nowTxt.textContent = toolDef ? toolDef.shortTitle : 'Tools';
          nowDot.style.background = '#38bdf8';
          nowDot.style.boxShadow = '0 0 8px #38bdf8';
        }
        if (!opts || !opts.skipHash) {
          writeRoute({ view: 'profile', tool: resolved }, { replace: true });
          window.scrollTo({ top: 0, behavior: 'instant' });
        }
      },
    }),
  });

  // Start core fetch + lightweight Pokédex card index (~75 KB gz) + 1-request binary sprite pack immediately!
  const _prewarmDexPage1Sprites = () => {
    if (!dexIdxReady || !isSpritePackReady()) return;
    for (let k = 0; k < 16 && k < DEX_IDX.length; k++) {
      const s = DEX_IDX[k].s;
      if (s) void MON_IMG[s];
    }
  };
  ensureCoreLoaded().catch(() => {});
  ensureDexIndexLoaded().then(_prewarmDexPage1Sprites).catch(() => {});
  ensureSpritePackLoaded().then(() => {
    // Hydrate any unhydrated sprites mounted before pack arrived; only upgrade fallback URLs
    // that have NOT finished painting so already-visible sprites never blink blank during blob decode.
    document.querySelectorAll('img[data-mon],img[data-trspr],img[data-item]').forEach((img) => {
      if (img.dataset.hyd !== '1') {
        _hydrateImgEl(img);
      } else if (
        img.src &&
        !img.src.startsWith('blob:') &&
        !img.src.endsWith('.gif') &&
        !(img.complete && img.naturalWidth > 0)
      ) {
        img.dataset.hyd = '';
        _hydrateImgEl(img);
      }
    });
    _prewarmDexPage1Sprites();
  }).catch(() => {});
  onDexIdxReady(() => {
    appState.dexIdxReady = true;
    _prewarmDexPage1Sprites();
  });
  onDexReady(() => {
    appState.dexIdxReady = true;
    appState.dexReady = true;
    updateTrackerBtn();
  });
  // Pre-warm full Pokédex + sprite pack on hover/touch of the topbar Pokédex button
  const _dexBtn = document.getElementById('tb-dex-link');
  if (_dexBtn) {
    const prewarmDex = () => {
      ensureDexIndexLoaded().catch(() => {});
      ensureSpritePackLoaded().catch(() => {});
      ensureDexLoaded().catch(() => {});
    };
    _dexBtn.addEventListener('pointerenter', prewarmDex, { once: true, passive: true });
    _dexBtn.addEventListener('touchstart', prewarmDex, { once: true, passive: true });
  }

  const warm = () => {
    const saveData = !!(navigator.connection && navigator.connection.saveData);
    ensureIdMapLoaded().catch(() => {});
    if (document.documentElement.dataset.diff && document.documentElement.dataset.diff !== 'normal') {
      ensureTrMonsLoaded().then(() => applyDiffScaling(document)).catch(() => {});
    }
    const hasSavedProfile = (() => {
      try {
        return !!(
          localStorage.getItem('bb2_redux_profile_v1') ||
          localStorage.getItem('bb2_redux_livesync_host') ||
          localStorage.getItem('bb2_pf_v1') ||
          localStorage.getItem('bb2_ls_host_v1')
        );
      }
      catch (_) { return false; }
    })();
    const hasLiveParam = /(?:lanWssUrl|lanWss|wss|cloudWs|cloud|token|livesync|sync|host)=/i.test(location.search + location.hash) || !!window.POKEBW_LIVESYNC_WS;
    if (hasSavedProfile || hasLiveParam) {
      ensureProfileLoaded().catch(() => {});
    }
    if (!saveData) {
      ensureTrMonsLoaded().catch(() => {});
      setTimeout(() => { ensureDexLoaded().catch(() => {}); }, 600);
      // Proactively warm Walkthrough chapter chunks into RAM + SW cache during idle time
      // (zero DOM mutation cost, 0ms instant hydration when user scrolls super fast!)
      const guideUrls = (META.guideSections || []).map(s => s.chunkUrl).filter(Boolean);
      let gi = 0;
      const prefetchNext = () => {
        if (gi >= guideUrls.length) return;
        const batch = guideUrls.slice(gi, gi + 2);
        gi += 2;
        Promise.all(batch.map(u => fetchSectionChunk(u).catch(() => {}))).then(() => {
          if (gi < guideUrls.length) {
            if ('requestIdleCallback' in window) requestIdleCallback(prefetchNext, { timeout: 1500 });
            else setTimeout(prefetchNext, 120);
          }
        });
      };
      setTimeout(prefetchNext, 700);
    }
  };
  if ('requestIdleCallback' in window) requestIdleCallback(warm, { timeout: 2200 });
  else setTimeout(warm, 1200);
}

export function onIntroChunkMounted(root) {
  if (!root) return;
  const bootHash = (location.hash || '').slice(1);
  if (typeof window.__bb2InitTypeChart === 'function') window.__bb2InitTypeChart();
  if (typeof window.__bb2InitTocMapSync === 'function') window.__bb2InitTocMapSync();
  if (!bootHash && typeof window.hydrateImgsNow === 'function') {
    // Synchronously hydrate above-the-fold boot images before paint so Cover sprites never flash shimmer.
    const vh = window.innerHeight || 900;
    const aboveFold = root.querySelectorAll('img[data-mon],img[data-map],img[data-trspr],img[data-item]');
    for (let i = 0; i < aboveFold.length; i++) {
      const r = aboveFold[i].getBoundingClientRect();
      if (r.top < vh + 600) {
        if (typeof window.__bb2HydrateImgEl === 'function') window.__bb2HydrateImgEl(aboveFold[i]);
      }
    }
  }
  if (typeof window.observeLazyImgs === 'function') window.observeLazyImgs(root);
  if (typeof window.syncTrkGroups === 'function') window.syncTrkGroups(root);
  if (typeof window.hydrateGiftChoices === 'function') window.hydrateGiftChoices();
  if (typeof window.syncDiffBtns === 'function') window.syncDiffBtns();
  if (typeof window.syncStarterBtns === 'function') window.syncStarterBtns();
  if (typeof window.syncBadgeBars === 'function') window.syncBadgeBars();
  if (typeof window.applyGuideSeason === 'function') window.applyGuideSeason(root);
  if (typeof window.syncScrollEdgeFades === 'function') window.syncScrollEdgeFades(root);
  if (window._refreshJourneyBar) requestAnimationFrame(() => window._refreshJourneyBar());
  if (bootHash && typeof window.scrollToAnchor === 'function') {
    const view = typeof window.viewForAnchor === 'function' ? window.viewForAnchor(bootHash) : 'guide';
    if (view === 'guide') {
      window.scrollToAnchor(bootHash, { behavior: 'instant' });
    }
  }
}
