/**
 * History API router for the Strategy Guide PWA.
 * Pathname selects the page; hash is reserved for in-page scroll anchors.
 */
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
  type ToolPageId,
} from './page-routes';

export type GuideRoute =
  | { view: 'guide'; anchor?: string }
  | { view: 'dex' }
  | { view: 'ref'; page?: string; anchor?: string }
  | { view: 'profile'; tool?: ToolPageId }
  | { view: 'patcher' }
  | { view: 'map' }
  | { view: 'credits'; anchor?: string }
  | { view: 'features'; anchor?: string };

export interface NavigateOpts {
  replace?: boolean;
  /** Preserve location.search (LiveSync params, etc.). Default true. */
  keepSearch?: boolean;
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

let _suppressPop = false;
let _listenerBound = false;
let _onRoute: ((route: GuideRoute, meta: { fromPop: boolean }) => void) | null = null;

function normalizePathname(pathname: string): string {
  let p = pathname || '/';
  if (p.length > 1 && p.endsWith('/')) p = p.slice(0, -1);
  // Strip Vite/GitHub Pages relative base quirks
  if (p.endsWith('/index.html')) p = p.slice(0, -'/index.html'.length) || '/';
  return p || '/';
}

function cleanHash(hash: string): string {
  return (hash || '').replace(/^#/, '');
}

/** True when a hash fragment is a walkthrough/in-content scroll target (not a page hub). */
export function isGuideScrollAnchor(id: string): boolean {
  const clean = cleanHash(id);
  if (!clean || clean === 'top' || clean === 'view-guide') return false;
  if (GUIDE_SCROLL_PREFIXES.some((p) => (p.endsWith('-') ? clean.startsWith(p) : clean === p))) {
    return true;
  }
  return false;
}

/** Classify a legacy hash (or bare id) into a route without reading the pathname. */
export function routeFromLegacyHash(
  rawHash: string,
  idMap?: Record<string, string> | null,
): GuideRoute | null {
  const id = cleanHash(rawHash);
  if (!id) return { view: 'guide' };

  if (id === 'vol2-dex' || id === 'view-dex') return { view: 'dex' };
  if (id === 'vol-patcher' || id === 'view-patcher') return { view: 'patcher' };
  if (id === 'world-map' || id === 'view-map') return { view: 'map' };

  if (id === 'vol-credits' || id === 'view-credits') return { view: 'credits' };
  if (id.startsWith('credits-')) return { view: 'credits', anchor: id };

  if (id === 'vol-features' || id === 'view-features') return { view: 'features' };
  if (id.startsWith('features-')) return { view: 'features', anchor: id };

  if (isToolAnchor(id) || id === 'vol-tools' || id === 'tools' || id === 'hub') {
    return { view: 'profile', tool: resolveToolPageId(id) };
  }

  if (
    id === 'vol-ref' ||
    id === 'view-ref' ||
    REF_PAGE_BY_ID[id] ||
    id === 'app-parity-ref' ||
    isRefSubAnchor(id)
  ) {
    if (id === 'vol-ref' || id === 'view-ref') {
      return { view: 'ref', page: DEFAULT_REF_PAGE_ID };
    }
    const page = resolveRefPageId(id, idMap);
    const isSub =
      isRefSubAnchor(id) ||
      (!!page && id !== page && id !== REF_PAGE_BY_ID[page]?.sectionId);
    return {
      view: 'ref',
      page: page || DEFAULT_REF_PAGE_ID,
      anchor: isSub ? id : undefined,
    };
  }

  if (id === 'top' || id === 'view-guide') return { view: 'guide' };
  if (isGuideScrollAnchor(id)) return { view: 'guide', anchor: id };

  // Unknown id-map section may resolve to ref
  if (idMap?.[id]) {
    const secId = String(idMap[id]).split(':')[0];
    if (REF_PAGE_BY_ID[secId] || secId === 'app-parity-ref') {
      const page = resolveRefPageId(id, idMap);
      return { view: 'ref', page: page || DEFAULT_REF_PAGE_ID, anchor: id };
    }
  }

  // Default: treat as guide scroll target
  return { view: 'guide', anchor: id };
}

export function parseLocation(
  loc: Pick<Location, 'pathname' | 'hash' | 'search'> = typeof location !== 'undefined'
    ? location
    : { pathname: '/', hash: '', search: '' },
  idMap?: Record<string, string> | null,
): GuideRoute {
  const pathname = normalizePathname(loc.pathname);
  const hash = cleanHash(loc.hash);
  const parts = pathname.split('/').filter(Boolean);

  if (parts.length === 0 || parts[0] === 'guide' || parts[0] === 'index.html') {
    return { view: 'guide', anchor: hash || undefined };
  }

  if (parts[0] === 'dex') return { view: 'dex' };
  if (parts[0] === 'patcher') return { view: 'patcher' };
  if (parts[0] === 'map') return { view: 'map' };

  if (parts[0] === 'credits') {
    return { view: 'credits', anchor: hash.startsWith('credits-') ? hash : hash || undefined };
  }
  if (parts[0] === 'features') {
    return { view: 'features', anchor: hash.startsWith('features-') ? hash : hash || undefined };
  }

  if (parts[0] === 'tools') {
    // Bare /tools is the All Tools directory
    const toolSeg = parts[1] || 'all';
    return { view: 'profile', tool: resolveToolPageId(toolSeg) };
  }

  if (parts[0] === 'ref') {
    const pageSeg = parts[1] || '';
    const page = pageSeg
      ? resolveRefPageId(pageSeg, idMap) || DEFAULT_REF_PAGE_ID
      : DEFAULT_REF_PAGE_ID;
    const anchor = hash && hash !== page ? hash : undefined;
    return { view: 'ref', page, anchor };
  }

  // Unknown path → guide
  return { view: 'guide', anchor: hash || undefined };
}

export function pathForRoute(route: GuideRoute): string {
  switch (route.view) {
    case 'dex':
      return '/dex';
    case 'patcher':
      return '/patcher';
    case 'map':
      return '/map';
    case 'credits': {
      const base = '/credits';
      return route.anchor ? `${base}#${route.anchor}` : base;
    }
    case 'features': {
      const base = '/features';
      return route.anchor ? `${base}#${route.anchor}` : base;
    }
    case 'profile':
      return pathForToolPage(route.tool || 'sync');
    case 'ref': {
      const page = route.page || DEFAULT_REF_PAGE_ID;
      const base = pathForRefPage(page);
      if (route.anchor && route.anchor !== page) return `${base}#${route.anchor}`;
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
    case 'dex':
      return { view: 'dex', targetId: '' };
    case 'patcher':
      return { view: 'patcher', targetId: '' };
    case 'map':
      return { view: 'map', targetId: '' };
    case 'credits':
      return { view: 'credits', targetId: route.anchor || '' };
    case 'features':
      return { view: 'features', targetId: route.anchor || '' };
    case 'profile':
      return { view: 'profile', targetId: route.tool || 'sync' };
    case 'ref':
      return { view: 'ref', targetId: route.anchor || route.page || '' };
    case 'guide':
    default:
      return {
        view: 'guide',
        targetId: route.anchor === 'top' || route.anchor === 'view-guide' ? 'top' : route.anchor || '',
      };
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
  const next = (
    view === 'dex' ||
    view === 'ref' ||
    view === 'profile' ||
    view === 'patcher' ||
    view === 'map' ||
    view === 'credits' ||
    view === 'features'
      ? view
      : 'guide'
  ) as ViewId;
  const tgt = cleanHash(targetId || '');

  if (next === 'dex') return { view: 'dex' };
  if (next === 'patcher') return { view: 'patcher' };
  if (next === 'map') return { view: 'map' };
  if (next === 'credits') {
    return { view: 'credits', anchor: tgt.startsWith('credits-') ? tgt : undefined };
  }
  if (next === 'features') {
    return { view: 'features', anchor: tgt.startsWith('features-') ? tgt : undefined };
  }
  if (next === 'profile') {
    return { view: 'profile', tool: resolveToolPageId(tgt || 'sync') };
  }
  if (next === 'ref') {
    if (!tgt || tgt === 'vol-ref' || tgt === 'view-ref') {
      return { view: 'ref', page: DEFAULT_REF_PAGE_ID };
    }
    const page = resolveRefPageId(tgt, idMap) || DEFAULT_REF_PAGE_ID;
    const isSub = isRefSubAnchor(tgt) || (tgt !== page && tgt !== REF_PAGE_BY_ID[page]?.sectionId);
    return { view: 'ref', page, anchor: isSub ? tgt : undefined };
  }
  if (!tgt || tgt === 'top' || tgt === 'view-guide') return { view: 'guide' };
  return { view: 'guide', anchor: tgt };
}

function buildHref(route: GuideRoute, keepSearch: boolean): string {
  const pathHash = pathForRoute(route);
  const search =
    keepSearch && typeof location !== 'undefined' ? location.search || '' : '';
  // pathForRoute may already include a hash
  if (pathHash.includes('#')) {
    const [path, hash] = pathHash.split('#');
    return `${path}${search}${hash ? '#' + hash : ''}`;
  }
  return `${pathHash}${search}`;
}

export function writeRoute(route: GuideRoute, opts: NavigateOpts = {}): void {
  if (typeof history === 'undefined' || typeof location === 'undefined') return;
  const keepSearch = opts.keepSearch !== false;
  const href = buildHref(route, keepSearch);
  const cur = `${location.pathname}${location.search}${location.hash}`;
  if (cur === href) return;
  try {
    _suppressPop = true;
    if (opts.replace) history.replaceState(null, '', href);
    else history.pushState(null, '', href);
  } catch {
    /* ignore */
  } finally {
    // popstate is not fired by push/replaceState; clear on next tick for safety
    queueMicrotask(() => {
      _suppressPop = false;
    });
  }
}

export function navigate(route: GuideRoute, opts: NavigateOpts = {}): GuideRoute {
  writeRoute(route, opts);
  return route;
}

/**
 * If the URL still uses a legacy page hub hash on `/`, rewrite to the pathname route.
 * Returns the resolved route (after redirect). Scroll-only hashes on `/` are left alone.
 */
export function migrateLegacyHashIfNeeded(
  idMap?: Record<string, string> | null,
): GuideRoute {
  if (typeof location === 'undefined') return { view: 'guide' };

  const pathname = normalizePathname(location.pathname);
  const hash = cleanHash(location.hash);

  // Already on a real path route
  if (pathname !== '/' && pathname !== '/guide' && pathname !== '/index.html') {
    return parseLocation(location, idMap);
  }

  if (!hash) return { view: 'guide' };

  // Pure guide scroll anchors stay as `/#anchor`
  if (isGuideScrollAnchor(hash) || hash === 'top' || hash === 'view-guide') {
    return { view: 'guide', anchor: hash === 'top' || hash === 'view-guide' ? undefined : hash };
  }

  const legacy = routeFromLegacyHash(hash, idMap);
  if (!legacy) return { view: 'guide' };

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
  if (typeof location === 'undefined') return { view: 'guide' };
  return parseLocation(location, idMap);
}

/** Register the single popstate handler that applies routes (call once from guide-engine). */
export function bindRouter(onRoute: (route: GuideRoute, meta: { fromPop: boolean }) => void): void {
  _onRoute = onRoute;
  if (_listenerBound || typeof window === 'undefined') return;
  _listenerBound = true;
  window.addEventListener('popstate', () => {
    if (_suppressPop || !_onRoute) return;
    _onRoute(parseLocation(location), { fromPop: true });
  });
}

/** True when pathname indicates a non-guide page that should skip the SSR walkthrough shell. */
export function isNonGuidePath(pathname?: string): boolean {
  const p = normalizePathname(pathname ?? (typeof location !== 'undefined' ? location.pathname : '/'));
  const head = p.split('/').filter(Boolean)[0] || '';
  return (
    head === 'dex' ||
    head === 'tools' ||
    head === 'ref' ||
    head === 'patcher' ||
    head === 'map' ||
    head === 'credits' ||
    head === 'features'
  );
}

export function toolIdFromRoute(route: GuideRoute): ToolPageId | null {
  return route.view === 'profile' ? route.tool || 'sync' : null;
}

export function refPageFromRoute(route: GuideRoute): string | null {
  return route.view === 'ref' ? route.page || DEFAULT_REF_PAGE_ID : null;
}
