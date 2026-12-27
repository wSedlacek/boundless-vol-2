import { chapterPath, isChapter, parseChapter } from './chapter-path';
import type { GuideEdition } from './state.svelte';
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
  pathForRefPage,
  pathForToolPage,
  resolveRefPageId,
  resolveToolPageId,
} from './page-routes';
import type { ToolPageId } from './page-routes';

export type GuideRoute =
  | { view: 'guide'; anchor?: string | undefined; edition?: GuideEdition; page?: string }
  | { view: 'dex' }
  | { view: 'ref'; page?: string; anchor?: string | undefined }
  | { view: 'profile'; tool?: ToolPageId }
  | { view: 'patcher' }
  | { view: 'report-bug' }
  | { view: 'map' }
  | { view: 'methodology'; anchor?: string | undefined }
  | { view: 'credits'; anchor?: string | undefined }
  | { view: 'features'; anchor?: string | undefined };

interface NavigateOpts {
  replace?: boolean;
  /** Preserve location.search (LiveSync params, etc.). Default true. */
  keepSearch?: boolean;
  /** Live page swaps handle their own motion and scroll restoration. */
  viewTransition?: boolean;
}

export function isVol3WalkthroughAnchor(id: string): boolean {
  return /^(?:v3-(?:ch|a3|gf|tr|lm|ev|stage)-|vol3-(?:route-|boss-|static-|bt-|act))/u.test(id);
}

type Navigator = typeof routerNavigate;
let routeNavigator: Navigator | undefined;
export function getNavigator(): Navigator {
  if (!routeNavigator) {
    throw new Error(t('error.router'));
  }
  return routeNavigator;
}
const writes = new Set<{ href: string }>();

export function registerNavigator(navigateTo: Navigator): void {
  routeNavigator = navigateTo;
}

export function isProgrammaticNav(href: string): boolean {
  for (const write of writes) {
    if (write.href === href) {
      return true;
    }
  }
  return false;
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

export function parseLocation(
  loc: Pick<Location, 'pathname' | 'hash' | 'search'> = typeof location === 'undefined'
    ? { pathname: '/', hash: '', search: '' }
    : location,
  idMap?: Record<string, string> | null,
): GuideRoute {
  const pathname = normalizePathname(loc.pathname);
  const hash = cleanHash(loc.hash);
  const parts = pathname.split('/').filter(Boolean);

  if (parts[0] === 'guide' && parts.length === 3) {
    const chapter = parseChapter(parts[1], parts[2]);
    if (chapter) {
      return hash
        ? { view: 'guide', edition: chapter.edition, page: chapter.anchor, anchor: hash }
        : { view: 'guide', ...chapter };
    }
  }
  if (parts.length === 0 || parts[0] === 'guide' || parts[0] === 'index.html') {
    return { view: 'guide', anchor: hash || undefined };
  }

  const view = parts[0];
  if (view === 'vol3') {
    return { view: 'features', anchor: 'features-vol3' };
  }
  if (view === 'dex' || view === 'patcher' || view === 'map' || view === 'report-bug') {
    return { view };
  }
  if (view === 'methodology' || view === 'credits' || view === 'features') {
    return { view, anchor: hash || undefined };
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
    case 'dex':
    case 'patcher':
    case 'report-bug':
    case 'map':
      return '/' + route.view;
    case 'methodology':
    case 'credits':
    case 'features':
      return '/' + route.view + (route.anchor ? '#' + route.anchor : '');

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
        const page = route.page ?? route.anchor;
        if (isChapter(page)) {
          const edition =
            route.edition ??
            (typeof document !== 'undefined' && document.documentElement.dataset['edition'] === 'vol3'
              ? 'vol3'
              : 'vol2');
          return chapterPath(page, edition) + (page === route.anchor ? '' : '#' + route.anchor);
        }
        return `/#${route.anchor}`;
      }

      return '/';
    }
  }
}

export function routeToViewTarget(route: GuideRoute): { view: ViewId; targetId: string } {
  switch (route.view) {
    case 'dex':
    case 'patcher':
    case 'report-bug':
    case 'map':
      return { view: route.view, targetId: '' };
    case 'methodology':
    case 'credits':
    case 'features':
      return { view: route.view, targetId: route.anchor || '' };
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
 * `targetId` may be a tool page id, ref page id, or scroll anchor.
 */
export function routeFromViewTarget(
  view: string,
  targetId?: string | null,
  idMap?: Record<string, string> | null,
): GuideRoute {
  const tgt = cleanHash(targetId || '');
  if (view === 'dex' || view === 'patcher' || view === 'map' || view === 'report-bug') {
    return { view };
  }
  if (view === 'methodology' || view === 'credits' || view === 'features') {
    return { view, anchor: tgt.startsWith(view + '-') ? tgt : undefined };
  }

  if (view === 'profile') {
    return { view: 'profile', tool: resolveToolPageId(tgt) };
  }

  if (view === 'ref') {
    if (!tgt) {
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

/** Map a guide link id (Features/Credits cross-links) to the view that owns it. */
export function viewForGuideLink(target: string): ViewId {
  const id = cleanHash(target);
  if (id === 'vol-patcher') {
    return 'patcher';
  }
  if (id === 'vol-credits' || id.startsWith('credits-')) {
    return 'credits';
  }
  if (id === 'vol-methodology' || id.startsWith('methodology-')) {
    return 'methodology';
  }
  if (id === 'vol-features' || id.startsWith('features-')) {
    return 'features';
  }
  if (id === 'vol-sync' || id === 'vol-profile' || id.startsWith('tool-')) {
    return 'profile';
  }
  if (id === 'vol-ref' || resolveRefPageId(id)) {
    return 'ref';
  }
  return 'guide';
}

export function pathForGuideLink(target: string): string {
  const id = cleanHash(target);
  return pathForRoute(routeFromViewTarget(viewForGuideLink(id), id.startsWith('vol-') ? '' : id));
}

export function writeRoute(route: GuideRoute, opts: NavigateOpts = {}): void {
  if (typeof location === 'undefined') {
    return;
  }

  const url = new URL(pathForRoute(route), location.origin);
  if (opts.keepSearch !== false) {
    url.search = location.search;
  }
  const { pathname, search, hash } = url;
  const href = pathname + search + hash;
  if (href === location.pathname + location.search + location.hash) {
    return;
  }
  const viewTransition = opts.viewTransition ?? false;
  const navigateTo = getNavigator();
  const write = { href };
  writes.add(write);
  const done = () => writes.delete(write);
  try {
    void navigateTo(pathname as never, {
      replace: opts.replace ?? false,
      search,
      hash,
      scrollToTop: false,
      viewTransition,
    }).then(done, done);
  } catch (error) {
    done();
    throw error;
  }
}

export function currentRoute(idMap?: Record<string, string> | null): GuideRoute {
  if (typeof location === 'undefined') {
    return { view: 'guide' };
  }

  return parseLocation(location, idMap);
}
