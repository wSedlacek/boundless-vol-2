/**
 * Guide route helpers and sv-router bridge. Pathname selects the page; hash is for scroll anchors.
 * main.ts registers the navigator to avoid a generated -> layout -> guide-engine -> router -> generated cycle.
 */
import { t } from './i18n';
import type { navigate as routerNavigate } from 'sv-router/generated';
import type { ViewId } from './types';
import {
  DEFAULT_REF_PAGE_ID,
  REF_PAGE_BY_ID,
  isRefSubAnchor,
  isToolAnchor,
  pathForRefPage,
  pathForToolPage,
  resolveRefPageId,
  resolveToolPageId,
} from './page-routes';
import type { ToolPageId } from './page-routes';

export type GuideRoute =
  | { view: 'guide'; anchor?: string | undefined }
  | { view: 'dex' }
  | { view: 'ref'; page?: string; anchor?: string | undefined }
  | { view: 'profile'; tool?: ToolPageId }
  | { view: 'patcher' }
  | { view: 'map' }
  | { view: 'methodology'; anchor?: string | undefined }
  | { view: 'credits'; anchor?: string | undefined }
  | { view: 'features'; anchor?: string | undefined };

export interface NavigateOpts {
  replace?: boolean;
  /** Preserve location.search (LiveSync params, etc.). Default true. */
  keepSearch?: boolean;
  /** Live page swaps handle their own motion and scroll restoration. */
  viewTransition?: boolean;
}

const GUIDE_SCROLL_PREFIXES = [
  'ch-',
  'zone-',
  'boss-',
  'enc-card-',
  'gift-',
  'join-avenue',
  'unova-backtracking',
  'toc',
  'difficulty-select',
  'guide-end',
] as const;

/** True while writeRoute → svNavigate is in flight (so afterLoad can ignore echo). */
type Navigator = typeof routerNavigate;
let routeNavigator: Navigator | undefined;
export function getNavigator(): Navigator {
  if (!routeNavigator) {
    throw new Error(t('error.router'));
  }
  return routeNavigator;
}
let _programmaticNavDepth = 0;

export function registerNavigator(navigateTo: Navigator): void {
  routeNavigator = navigateTo;
}

export function isProgrammaticNav(): boolean {
  return _programmaticNavDepth > 0;
}

function normalizePathname(pathname: string): string {
  let p = pathname || '/';

  if (p.length > 1 && p.endsWith('/')) {
    p = p.slice(0, -1);
  }

  // Strip Vite/GitHub Pages relative base quirks
  if (p.endsWith('/index.html')) {
    p = p.slice(0, -'/index.html'.length) || '/';
  }

  return p || '/';
}

function cleanHash(hash: string): string {
  return hash?.startsWith('#') ? hash.slice(1) : hash || '';
}

/** True when a hash fragment is a walkthrough/in-content scroll target (not a page hub). */
export function isGuideScrollAnchor(id: string): boolean {
  const clean = cleanHash(id);

  if (!clean || clean === 'top' || clean === 'view-guide') {
    return false;
  }

  if (GUIDE_SCROLL_PREFIXES.some((p) => (p.endsWith('-') ? clean.startsWith(p) : clean === p))) {
    return true;
  }

  return false;
}

/** Classify a legacy hash (or bare id) into a route without reading the pathname. */
export function routeFromLegacyHash(rawHash: string, idMap?: Record<string, string> | null): GuideRoute | null {
  const id = cleanHash(rawHash);

  if (!id) {
    return { view: 'guide' };
  }

  if (id.startsWith('zone-')) {
    return { view: 'guide', anchor: id };
  }

  if (id === 'vol2-dex' || id === 'view-dex') {
    return { view: 'dex' };
  }

  if (id === 'vol-patcher' || id === 'view-patcher') {
    return { view: 'patcher' };
  }

  if (id === 'world-map' || id === 'view-map') {
    return { view: 'map' };
  }

  if (id === 'vol-methodology' || id === 'view-methodology') {
    return { view: 'methodology' };
  }

  if (id.startsWith('methodology-')) {
    return { view: 'methodology', anchor: id };
  }

  if (id === 'vol-credits' || id === 'view-credits') {
    return { view: 'credits' };
  }

  if (id.startsWith('credits-')) {
    return { view: 'credits', anchor: id };
  }

  if (id === 'vol-features' || id === 'view-features') {
    return { view: 'features' };
  }

  if (id.startsWith('features-')) {
    return { view: 'features', anchor: id };
  }

  if (isToolAnchor(id) || id === 'vol-tools' || id === 'tools' || id === 'hub') {
    return { view: 'profile', tool: resolveToolPageId(id) };
  }

  if (id === 'vol-ref' || id === 'view-ref' || REF_PAGE_BY_ID[id] || id === 'app-parity-ref' || isRefSubAnchor(id)) {
    if (id === 'vol-ref' || id === 'view-ref') {
      return { view: 'ref', page: DEFAULT_REF_PAGE_ID };
    }

    const page = resolveRefPageId(id, idMap);
    const isSub = isRefSubAnchor(id) || (Boolean(page) && id !== page && id !== REF_PAGE_BY_ID[page]?.sectionId);

    return {
      view: 'ref',
      page: page || DEFAULT_REF_PAGE_ID,
      anchor: isSub ? id : undefined,
    };
  }

  if (id === 'top' || id === 'view-guide') {
    return { view: 'guide' };
  }

  if (isGuideScrollAnchor(id)) {
    return { view: 'guide', anchor: id };
  }

  // Unknown id-map section may resolve to ref
  if (idMap?.[id]) {
    const secId = String(idMap[id]).split(':')[0];

    if ((secId && REF_PAGE_BY_ID[secId]) || secId === 'app-parity-ref') {
      const page = resolveRefPageId(id, idMap);

      return { view: 'ref', page: page || DEFAULT_REF_PAGE_ID, anchor: id };
    }
  }

  // Default: treat as guide scroll target
  return { view: 'guide', anchor: id };
}

export function parseLocation(
  loc: Pick<Location, 'pathname' | 'hash' | 'search'> = typeof location === 'undefined'
    ? { pathname: '/', hash: '', search: '' }
    : location,
  idMap?: Record<string, string> | null,
): GuideRoute {
  const pathname = normalizePathname(loc.pathname);
  const hash = cleanHash(loc.hash);
  const parts = pathname.split('/').filter(Boolean);

  if (parts.length === 0 || parts[0] === 'guide' || parts[0] === 'index.html') {
    return { view: 'guide', anchor: hash || undefined };
  }

  if (parts[0] === 'dex') {
    return { view: 'dex' };
  }

  if (parts[0] === 'patcher') {
    return { view: 'patcher' };
  }

  if (parts[0] === 'map') {
    return { view: 'map' };
  }

  if (parts[0] === 'methodology') {
    return { view: 'methodology', anchor: hash || undefined };
  }

  if (parts[0] === 'credits') {
    return { view: 'credits', anchor: hash || undefined };
  }

  if (parts[0] === 'features') {
    return { view: 'features', anchor: hash || undefined };
  }

  if (parts[0] === 'tools') {
    // Bare /tools is the All Tools directory
    const toolSeg = parts.length === 2 ? parts[1] : 'all';

    return { view: 'profile', tool: resolveToolPageId(toolSeg) };
  }

  if (parts[0] === 'ref') {
    const pageSeg = parts[1] || '';
    const page = pageSeg ? resolveRefPageId(pageSeg, idMap) || DEFAULT_REF_PAGE_ID : DEFAULT_REF_PAGE_ID;
    const anchor = hash && hash !== page ? hash : undefined;

    return { view: 'ref', page, anchor };
  }

  // Unknown path → guide
  return { view: 'guide', anchor: hash || undefined };
}

export function pathForRoute(route: GuideRoute): string {
  switch (route.view) {
    case 'dex': {
      return '/dex';
    }

    case 'patcher': {
      return '/patcher';
    }

    case 'map': {
      return '/map';
    }

    case 'methodology':
    case 'credits': {
      const base = route.view === 'methodology' ? '/methodology' : '/credits';

      return route.anchor ? `${base}#${route.anchor}` : base;
    }

    case 'features': {
      const base = '/features';

      return route.anchor ? `${base}#${route.anchor}` : base;
    }

    case 'profile': {
      return pathForToolPage(route.tool || 'profile');
    }

    case 'ref': {
      const page = route.page || DEFAULT_REF_PAGE_ID;
      const base = pathForRefPage(page);

      if (route.anchor && route.anchor !== page) {
        return `${base}#${route.anchor}`;
      }

      return base;
    }

    case 'guide':
    default: {
      if (route.anchor && route.anchor !== 'top' && route.anchor !== 'view-guide') {
        return `/#${route.anchor}`;
      }

      return '/';
    }
  }
}

export function routeToViewTarget(route: GuideRoute): { view: ViewId; targetId: string } {
  switch (route.view) {
    case 'dex': {
      return { view: 'dex', targetId: '' };
    }

    case 'patcher': {
      return { view: 'patcher', targetId: '' };
    }

    case 'map': {
      return { view: 'map', targetId: '' };
    }

    case 'methodology':
    case 'credits': {
      return { view: route.view, targetId: route.anchor || '' };
    }

    case 'features': {
      return { view: 'features', targetId: route.anchor || '' };
    }

    case 'profile': {
      return { view: 'profile', targetId: route.tool || 'profile' };
    }

    case 'ref': {
      return { view: 'ref', targetId: route.anchor || route.page || '' };
    }

    case 'guide':
    default: {
      return {
        view: 'guide',
        targetId: route.anchor === 'top' || route.anchor === 'view-guide' ? 'top' : route.anchor || '',
      };
    }
  }
}

/**
 * Build a GuideRoute from setGuideView-style (view, targetId) args.
 * `targetId` may be a tool page id, legacy hash, ref page id, or scroll anchor.
 */
export function routeFromViewTarget(
  view: string,
  targetId?: string | null,
  idMap?: Record<string, string> | null,
): GuideRoute {
  const next =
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

  const tgt = cleanHash(targetId || '');

  if (next === 'dex') {
    return { view: 'dex' };
  }

  if (next === 'patcher') {
    return { view: 'patcher' };
  }

  if (next === 'map') {
    return { view: 'map' };
  }

  if (next === 'methodology') {
    return { view: 'methodology', anchor: tgt.startsWith('methodology-') ? tgt : undefined };
  }

  if (next === 'credits') {
    return { view: 'credits', anchor: tgt.startsWith('credits-') ? tgt : undefined };
  }

  if (next === 'features') {
    return { view: 'features', anchor: tgt.startsWith('features-') ? tgt : undefined };
  }

  if (next === 'profile') {
    return { view: 'profile', tool: resolveToolPageId(tgt) };
  }

  if (next === 'ref') {
    if (!tgt || tgt === 'vol-ref' || tgt === 'view-ref') {
      return { view: 'ref', page: DEFAULT_REF_PAGE_ID };
    }

    const page = resolveRefPageId(tgt, idMap) || DEFAULT_REF_PAGE_ID;
    const isSub = isRefSubAnchor(tgt) || (tgt !== page && tgt !== REF_PAGE_BY_ID[page]?.sectionId);

    return { view: 'ref', page, anchor: isSub ? tgt : undefined };
  }

  if (!tgt || tgt === 'top' || tgt === 'view-guide') {
    return { view: 'guide' };
  }

  return { view: 'guide', anchor: tgt };
}

function buildHref(route: GuideRoute, keepSearch: boolean): string {
  const pathHash = pathForRoute(route);
  const search = keepSearch && typeof location !== 'undefined' ? location.search || '' : '';

  // PathForRoute may already include a hash
  if (pathHash.includes('#')) {
    const [path, hash] = pathHash.split('#');

    return `${path}${search}${hash ? `#${hash}` : ''}`;
  }

  return `${pathHash}${search}`;
}

export function writeRoute(route: GuideRoute, opts: NavigateOpts = {}): void {
  if (typeof location === 'undefined') {
    return;
  }

  const keepSearch = opts.keepSearch !== false;
  const href = buildHref(route, keepSearch);
  const cur = `${location.pathname}${location.search}${location.hash}`;

  if (cur === href) {
    return;
  }

  const pathHash = pathForRoute(route);
  const hashIdx = pathHash.indexOf('#');
  const path = (hashIdx === -1 ? pathHash : pathHash.slice(0, hashIdx)) || '/';
  const hash = hashIdx === -1 ? '' : pathHash.slice(hashIdx);
  // sv-router clears search/hash unless we pass them through.
  const search = keepSearch && location.search ? location.search : undefined;
  const viewTransition = opts.viewTransition ?? false;
  const navigateTo = getNavigator();
  _programmaticNavDepth += 1;
  // The generated router is already loaded at boot. A second async import
  // can leave the old URL visible for a frame after a tool pane has changed.
  const go = (nav: Navigator) =>
    nav(path as never, {
      replace: opts.replace ?? false,
      search: search ?? '',
      hash,
      scrollToTop: false,
      viewTransition,
    });
  let navigation: ReturnType<Navigator>;
  try {
    navigation = go(navigateTo);
  } catch (error) {
    _programmaticNavDepth = Math.max(0, _programmaticNavDepth - 1);
    throw error;
  }
  const done = () => {
    _programmaticNavDepth = Math.max(0, _programmaticNavDepth - 1);
  };
  const scheduleDone = () => {
    // Hold past navigate + a frame so afterLoad ignores the echo even when
    // hash-only warp sync races navigation (otherwise deliverRoute
    // re-seeks mid-scroll and map connection jumps look dead / land wrong).
    if ((typeof document !== 'undefined' && document.hidden) || typeof requestAnimationFrame !== 'function') {
      setTimeout(done, 16);
    } else {
      queueMicrotask(() => {
        requestAnimationFrame(done);
      });
    }
  };
  // Handle both resolution and rejection in one microtask hop (avoiding unhandled rejections & extra ticks).
  void navigation.then(scheduleDone, scheduleDone);
}

export function navigate(route: GuideRoute, opts: NavigateOpts = {}): GuideRoute {
  writeRoute(route, opts);

  return route;
}

/**
 * If the URL still uses a legacy page hub hash on `/`, rewrite to the pathname route.
 * Returns the resolved route (after redirect). Scroll-only hashes on `/` are left alone.
 */
export function migrateLegacyHashIfNeeded(idMap?: Record<string, string> | null): GuideRoute {
  if (typeof location === 'undefined') {
    return { view: 'guide' };
  }

  const pathname = normalizePathname(location.pathname);
  const hash = cleanHash(location.hash);

  // Already on a real path route
  if (pathname !== '/' && pathname !== '/guide' && pathname !== '/index.html') {
    return parseLocation(location, idMap);
  }

  if (!hash) {
    return { view: 'guide' };
  }

  // Pure guide scroll anchors stay as `/#anchor`
  if (isGuideScrollAnchor(hash) || hash === 'top' || hash === 'view-guide') {
    return { view: 'guide', anchor: hash === 'top' || hash === 'view-guide' ? undefined : hash };
  }

  const legacy = routeFromLegacyHash(hash, idMap);

  if (!legacy) {
    return { view: 'guide' };
  }

  // Page hubs / tools / ref / etc. → pathname
  if (legacy.view !== 'guide' || !legacy.anchor) {
    writeRoute(legacy, { replace: true });

    return legacy;
  }

  // Guide with non-scroll legacy id that somehow fell through
  if (!isGuideScrollAnchor(legacy.anchor)) {
    writeRoute(legacy, { replace: true });

    return legacy;
  }

  return legacy;
}

export function currentRoute(idMap?: Record<string, string> | null): GuideRoute {
  if (typeof location === 'undefined') {
    return { view: 'guide' };
  }

  return parseLocation(location, idMap);
}

/** True when pathname indicates a non-guide page that should skip the SSR walkthrough shell. */
export function isNonGuidePath(pathname?: string): boolean {
  const p = normalizePathname(pathname ?? (typeof location === 'undefined' ? '/' : location.pathname));
  const head = p.split('/').filter(Boolean)[0] || '';

  return (
    head === 'dex' ||
    head === 'tools' ||
    head === 'ref' ||
    head === 'patcher' ||
    head === 'map' ||
    head === 'methodology' ||
    head === 'credits' ||
    head === 'features'
  );
}
