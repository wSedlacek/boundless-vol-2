import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import {
  isProgrammaticNav,
  parseLocation,
  pathForRoute,
  registerNavigator,
  routeFromViewTarget,
  routeToViewTarget,
  writeRoute,
} from '../src/lib/router';
import { DEFAULT_REF_PAGE_ID, pathForToolPage, TOOL_PAGES } from '../src/lib/page-routes';
import { readGuideEngineSource } from './fixtures';

describe('router: pathname routes', () => {
  test('the report page round-trips through navigation and direct links', () => {
    const route = routeFromViewTarget('report-bug');
    const pathname = pathForRoute(route);
    expect(pathname).toBe('/report-bug');
    expect(routeToViewTarget(parseLocation({ pathname, hash: '', search: '' }))).toEqual({
      view: 'report-bug',
      targetId: '',
    });
  });

  test('chapter URLs preserve their edition and nested destinations', () => {
    for (const edition of ['vol2', 'vol3'] as const) {
      const sharedChapters = Array.from({ length: 13 }, (_, i) => 'ch-' + (i + 1)).filter(
        (id) => edition !== 'vol3' || (id !== 'ch-11' && id !== 'ch-12'),
      );
      const ids = ['toc', 'boss-red', 'boss-shauntal', 'unova-backtracking', ...sharedChapters];
      if (edition === 'vol3') {
        ids.push(
          ...Array.from({ length: 9 }, (_, i) => 'v3-ch-' + (i + 1)),
          ...Array.from({ length: 10 }, (_, i) => 'v3-a3-' + (i + 1)),
        );
      }
      for (const anchor of ids) {
        const route = { view: 'guide', edition, anchor } as const;
        const pathname = pathForRoute(route);
        expect(parseLocation({ pathname, hash: '', search: '' })).toEqual(route);
        expect(pathForRoute(parseLocation({ pathname, hash: '#zone-437', search: '' }))).toBe(pathname + '#zone-437');
      }
    }
  });

  test('pathForRoute maps each view to a stable pathname', () => {
    expect(pathForRoute({ view: 'guide' })).toBe('/');
    expect(pathForRoute({ view: 'guide', anchor: 'ch-1' })).toBe('/guide/vol2/ch-1');
    expect(pathForRoute({ view: 'dex' })).toBe('/dex');
    expect(pathForRoute({ view: 'patcher' })).toBe('/patcher');
    expect(pathForRoute({ view: 'methodology' })).toBe('/methodology');
    expect(pathForRoute({ view: 'credits' })).toBe('/credits');
    expect(pathForRoute({ view: 'methodology', anchor: 'methodology-laws' })).toBe('/methodology#methodology-laws');
    expect(pathForRoute({ view: 'credits', anchor: 'credits-team' })).toBe('/credits#credits-team');
    expect(pathForRoute({ view: 'features' })).toBe('/features');
    expect(pathForRoute({ view: 'profile', tool: 'sync' })).toBe('/tools/sync');
    expect(pathForRoute({ view: 'profile', tool: 'calc' })).toBe('/tools/calc');
    expect(pathForRoute({ view: 'ref', page: 'app-tms' })).toBe('/ref/app-tms');
    expect(pathForRoute({ view: 'ref', page: 'app-grottos', anchor: 'grotto-5' })).toBe('/ref/app-grottos#grotto-5');
  });

  test('Trainer Profile and unknown tool paths never fall through to LiveSync', () => {
    expect(routeFromViewTarget('profile')).toEqual({ view: 'profile', tool: 'profile' });
    expect(pathForRoute({ view: 'profile' })).toBe('/tools/profile');

    for (const pathname of ['/tools/unknown', '/tools/sync/other', '/tools/constructor']) {
      expect(parseLocation({ pathname, hash: '', search: '' })).toEqual({ view: 'profile', tool: 'all' });
    }
  });

  test('chapter links round-trip with an explicit edition and an in-page target', () => {
    for (const volume of ['vol2', 'vol3']) {
      const sharedPages = Array.from({ length: 13 }, (_, i) => 'ch-' + (i + 1)).filter(
        (id) => volume !== 'vol3' || (id !== 'ch-11' && id !== 'ch-12'),
      );
      const pages = ['toc', 'unova-backtracking', 'boss-shauntal', 'boss-red', ...sharedPages];
      if (volume === 'vol3') {
        pages.push(
          ...Array.from({ length: 8 }, (_, i) => 'bw1-' + (i + 1)),
          ...Array.from({ length: 10 }, (_, i) => 'act3-' + (i + 1)),
        );
      }
      for (const page of pages) {
        const pathname = '/guide/' + volume + '/' + page;
        for (const hash of ['', '#zone-64']) {
          const route = parseLocation({ pathname, hash, search: '' });
          expect(route).toMatchObject({ view: 'guide', edition: volume });
          expect(pathForRoute(route)).toBe(pathname + hash);
        }
      }
    }
  });

  test('every tool page has a unique /tools/:id path', () => {
    const paths = new Set<string>();

    for (const page of TOOL_PAGES) {
      expect(page.path).toBe(`/tools/${page.id}`);
      expect(pathForToolPage(page.id)).toBe(page.path);
      expect(paths.has(page.path)).toBe(false);

      paths.add(page.path);

      expect(parseLocation({ pathname: page.path, hash: '', search: '' })).toEqual({
        view: 'profile',
        tool: page.id,
      });
    }
  });

  test('navigation leaves scroll and animation to the live destination', () => {
    const src = readFileSync(resolve(import.meta.dirname, '../src/lib/router.ts'), 'utf8');
    expect(src).toContain('opts.viewTransition ?? false');
    // Guide-engine must not nest a second VT when syncing the URL after paint.
    const engine = readGuideEngineSource();
    expect(engine).toContain('viewTransition: false');
    expect(engine).not.toContain('_viewPaintVt');
    expect(engine).not.toContain('revealRoute(destination)');
  });

  test('parseLocation reads pathname + optional scroll hash', () => {
    expect(parseLocation({ pathname: '/', hash: '', search: '' })).toEqual({ view: 'guide' });
    expect(parseLocation({ pathname: '/', hash: '#ch-3', search: '' })).toEqual({
      view: 'guide',
      anchor: 'ch-3',
    });
    expect(parseLocation({ pathname: '/dex', hash: '', search: '' })).toEqual({ view: 'dex' });
    expect(parseLocation({ pathname: '/tools', hash: '', search: '' })).toEqual({
      view: 'profile',
      tool: 'all',
    });
    expect(parseLocation({ pathname: '/tools/trainers', hash: '', search: '' })).toEqual({
      view: 'profile',
      tool: 'trainers',
    });
    expect(parseLocation({ pathname: '/ref', hash: '', search: '' })).toEqual({
      view: 'ref',
      page: DEFAULT_REF_PAGE_ID,
    });
    expect(parseLocation({ pathname: '/ref/app-moves', hash: '#mv-1', search: '' })).toEqual({
      view: 'ref',
      page: 'app-moves',
      anchor: 'mv-1',
    });
  });

  test('page hashes cannot override the pathname', () => {
    for (const hash of ['#vol2-dex', '#vol-sync', '#tool-calc', '#vol-ref', '#view-map']) {
      expect(parseLocation({ pathname: '/', hash, search: '' }).view).toBe('guide');
      expect(parseLocation({ pathname: '/tools/team', hash, search: '' })).toEqual({ view: 'profile', tool: 'team' });
    }
    expect(pathForRoute(routeFromViewTarget('ref', 'grotto-5'))).toBe('/ref/app-grottos#grotto-5');
  });

  test('routeFromViewTarget accepts tool page ids without hash prefixes', () => {
    expect(routeFromViewTarget('profile', 'calc')).toEqual({ view: 'profile', tool: 'calc' });
    expect(routeFromViewTarget('profile', 'sync')).toEqual({ view: 'profile', tool: 'sync' });
    expect(routeFromViewTarget('profile', 'profile')).toEqual({
      view: 'profile',
      tool: 'profile',
    });
    expect(routeFromViewTarget('ref', 'app-econ')).toEqual({ view: 'ref', page: 'app-econ' });
    expect(routeFromViewTarget('guide', 'top')).toEqual({ view: 'guide' });
    expect(routeFromViewTarget('guide', 'zone-5')).toEqual({ view: 'guide', anchor: 'zone-5' });
  });

  test('routeToViewTarget feeds setGuideView-compatible pairs', () => {
    expect(routeToViewTarget({ view: 'profile', tool: 'vault' })).toEqual({
      view: 'profile',
      targetId: 'vault',
    });
    expect(routeToViewTarget({ view: 'ref', page: 'app-tms', anchor: 'tm-01' })).toEqual({
      view: 'ref',
      targetId: 'tm-01',
    });
    expect(routeToViewTarget({ view: 'guide', anchor: 'ch-2' })).toEqual({
      view: 'guide',
      targetId: 'ch-2',
    });
  });

  test('reference and tool paths take precedence over unrelated fragments', () => {
    for (const [pathname, view] of [
      ['/tools/calc', 'profile'],
      ['/dex', 'dex'],
      ['/ref/app-tms', 'ref'],
      ['/', 'guide'],
      ['/guide', 'guide'],
    ] as const) {
      expect(parseLocation({ pathname, hash: '#zone-326', search: '' }).view).toBe(view);
    }
  });

  test('mobile World Map is a routed page at /map', () => {
    expect(pathForRoute({ view: 'map' })).toBe('/map');
    expect(parseLocation({ pathname: '/map', hash: '', search: '' })).toEqual({ view: 'map' });
    expect(routeToViewTarget({ view: 'map' })).toEqual({ view: 'map', targetId: '' });
    expect(routeFromViewTarget('map')).toEqual({ view: 'map' });
  });

  test('only suppresses echoes of pending writes and releases them without a frame', async () => {
    const origLocation = Object.getOwnPropertyDescriptor(globalThis, 'location');
    const resolvers: (() => void)[] = [];
    Object.defineProperty(globalThis, 'location', {
      configurable: true,
      value: { origin: 'https://guide.test', pathname: '/', search: '', hash: '' },
    });
    registerNavigator(
      () =>
        new Promise((resolve) => {
          resolvers.push(() => resolve(new Error('nav')));
        }),
    );
    try {
      writeRoute({ view: 'dex' });
      writeRoute({ view: 'patcher' });
      expect(isProgrammaticNav('/dex')).toBe(true);
      expect(isProgrammaticNav('/patcher')).toBe(true);
      expect(isProgrammaticNav('/guide/vol3/bw1-5')).toBe(false);
      resolvers[0]?.();
      await Promise.resolve();
      expect(isProgrammaticNav('/dex')).toBe(false);
      expect(isProgrammaticNav('/patcher')).toBe(true);
      resolvers[1]?.();
      await Promise.resolve();
      expect(isProgrammaticNav('/patcher')).toBe(false);
    } finally {
      if (origLocation) {
        Object.defineProperty(globalThis, 'location', origLocation);
      } else {
        Reflect.deleteProperty(globalThis, 'location');
      }
    }
  });
});
