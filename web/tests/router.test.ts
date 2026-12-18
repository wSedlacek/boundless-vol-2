import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import {
  isGuideScrollAnchor,
  isNonGuidePath,
  parseLocation,
  pathForRoute,
  routeFromLegacyHash,
  routeFromViewTarget,
  routeToViewTarget,
} from '../src/lib/router';
import { DEFAULT_REF_PAGE_ID, pathForToolPage, TOOL_PAGES } from '../src/lib/page-routes';

describe('router: pathname routes', () => {
  test('pathForRoute maps each view to a stable pathname', () => {
    expect(pathForRoute({ view: 'guide' })).toBe('/');
    expect(pathForRoute({ view: 'guide', anchor: 'ch-1' })).toBe('/#ch-1');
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
    const engine = readFileSync(resolve(import.meta.dirname, '../src/lib/guide-engine.js'), 'utf8');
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

  test('legacy hash hubs map to pathname routes', () => {
    expect(routeFromLegacyHash('vol2-dex')).toEqual({ view: 'dex' });
    expect(routeFromLegacyHash('vol-patcher')).toEqual({ view: 'patcher' });
    expect(routeFromLegacyHash('vol-methodology')).toEqual({ view: 'methodology' });
    expect(routeFromLegacyHash('vol-credits')).toEqual({ view: 'credits' });
    expect(routeFromLegacyHash('methodology-laws')).toEqual({ view: 'methodology', anchor: 'methodology-laws' });
    expect(routeFromLegacyHash('credits-team')).toEqual({ view: 'credits', anchor: 'credits-team' });
    expect(routeFromLegacyHash('vol-features')).toEqual({ view: 'features' });
    expect(routeFromLegacyHash('vol-sync')).toEqual({ view: 'profile', tool: 'sync' });
    expect(routeFromLegacyHash('vol-profile')).toEqual({ view: 'profile', tool: 'profile' });
    expect(routeFromLegacyHash('tool-calc')).toEqual({ view: 'profile', tool: 'calc' });
    expect(routeFromLegacyHash('vol-tools')).toEqual({ view: 'profile', tool: 'all' });
    expect(routeFromLegacyHash('vol-ref')).toEqual({
      view: 'ref',
      page: DEFAULT_REF_PAGE_ID,
    });
    expect(routeFromLegacyHash('app-tms')).toEqual({ view: 'ref', page: 'app-tms' });
    expect(routeFromLegacyHash('grotto-5')).toEqual({
      view: 'ref',
      page: 'app-grottos',
      anchor: 'grotto-5',
    });
    expect(routeFromLegacyHash('ch-1')).toEqual({ view: 'guide', anchor: 'ch-1' });
  });

  test('routeFromViewTarget accepts tool page ids without hash prefixes', () => {
    expect(routeFromViewTarget('profile', 'calc')).toEqual({ view: 'profile', tool: 'calc' });
    expect(routeFromViewTarget('profile', 'tool-calc')).toEqual({ view: 'profile', tool: 'calc' });
    expect(routeFromViewTarget('profile', 'vol-profile')).toEqual({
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

  test('isGuideScrollAnchor / isNonGuidePath helpers', () => {
    expect(isGuideScrollAnchor('ch-1')).toBe(true);
    expect(isGuideScrollAnchor('zone-12')).toBe(true);
    expect(isGuideScrollAnchor('tool-calc')).toBe(false);
    expect(isGuideScrollAnchor('vol-sync')).toBe(false);
    expect(isNonGuidePath('/tools/calc')).toBe(true);
    expect(isNonGuidePath('/dex')).toBe(true);
    expect(isNonGuidePath('/')).toBe(false);
    expect(isNonGuidePath('/guide')).toBe(false);
  });

  test('mobile World Map is a routed page at /map', () => {
    expect(pathForRoute({ view: 'map' })).toBe('/map');
    expect(parseLocation({ pathname: '/map', hash: '', search: '' })).toEqual({ view: 'map' });
    expect(routeToViewTarget({ view: 'map' })).toEqual({ view: 'map', targetId: '' });
    expect(routeFromViewTarget('map')).toEqual({ view: 'map' });
    expect(routeFromLegacyHash('world-map')).toEqual({ view: 'map' });
    expect(isNonGuidePath('/map')).toBe(true);
  });
});
