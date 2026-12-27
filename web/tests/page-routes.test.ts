import { utilityList } from './tailwind';
import walkRules from '../tailwind/walkthrough-dex.ts';
import { rules as searchRules } from '../tailwind/views/search.ts';
import { describe, expect, test } from 'bun:test';
import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import {
  GUIDE_TO_REF_SECTION_IDS,
  PARITY_SUBPAGE_IDS,
  REF_PAGES,
  TOOL_PAGES,
  PROFILE_TABS,
  isProfileTabPage,
  DEFAULT_REF_PAGE_ID,
  pathForToolPage,
  resolveRefPageId,
  resolveToolPageId,
} from '../src/lib/page-routes';

const routesDir = resolve(import.meta.dirname, '../src/routes');

describe('page-routes: separate appendices and tool pages', () => {
  test('every appendix and tool has its own sv-router file-based route', () => {
    const top = [
      'index.svelte',
      'dex.svelte',
      'patcher.svelte',
      'map.svelte',
      'methodology.svelte',
      'credits.svelte',
      'report-bug.svelte',
      'features.svelte',
    ];

    for (const file of top) {
      expect(existsSync(resolve(routesDir, file))).toBe(true);
    }

    expect(existsSync(resolve(routesDir, 'layout.svelte'))).toBe(true);
    expect(existsSync(resolve(routesDir, 'hooks.ts'))).toBe(true);

    for (const page of REF_PAGES) {
      expect(existsSync(resolve(routesDir, 'ref', `${page.id}.svelte`))).toBe(true);
    }

    expect(existsSync(resolve(routesDir, 'tools', 'index.svelte'))).toBe(true);

    for (const page of TOOL_PAGES) {
      expect(existsSync(resolve(routesDir, 'tools', `${page.id}.svelte`))).toBe(true);
    }
  });

  test('moves top-of-guide reference sections into REF_PAGES', () => {
    const refIds = new Set(REF_PAGES.map((p) => p.id));

    for (const id of GUIDE_TO_REF_SECTION_IDS) {
      expect(refIds.has(id)).toBe(true);
      expect(resolveRefPageId(id)).toBe(id);
    }

    for (const id of PARITY_SUBPAGE_IDS) {
      expect(refIds.has(id)).toBe(true);
      expect(resolveRefPageId(id)).toBe(id);
    }

    expect(DEFAULT_REF_PAGE_ID).toBe('controls-options');
    expect(resolveRefPageId('')).toBe('controls-options');
    expect(resolveRefPageId('grotto-5')).toBe('app-grottos');
    expect(resolveRefPageId('leg-reshiram')).toBe('app-legends');
    expect(resolveRefPageId('ki-lucarionite')).toBe('app-megastones');
    expect(resolveRefPageId('custom-move', { 'custom-move': 'app-moves:0' })).toBe('app-moves');
  });

  test('each tool has one canonical id and path', () => {
    expect(new Set(TOOL_PAGES.map((page) => page.path)).size).toBe(TOOL_PAGES.length);
    for (const page of TOOL_PAGES) {
      expect(resolveToolPageId(page.id)).toBe(page.id);
      expect(pathForToolPage(page.id)).toBe('/tools/' + page.id);
    }
    for (const alias of [
      'vol-profile',
      'overview',
      'vol-sync',
      'tool-trainers',
      'trainer-dex',
      'tool-calc',
      'constructor',
    ]) {
      expect(resolveToolPageId(alias)).toBe('all');
    }
    expect(pathForToolPage('all')).toBe('/tools');
    expect(TOOL_PAGES.some((p) => p.id === 'trainers' && p.title.includes('Trainer'))).toBe(true);
    expect(TOOL_PAGES.some((p) => p.id === 'zones' && p.title === 'Zone Explorer')).toBe(true);
  });

  test('enforces zero-CLS mobile difficulty grid stack and mobile search iOS viewport lock', () => {
    const walkCss = utilityList(walkRules);
    const searchCss = utilityList(searchRules);

    const searchSvelte = readFileSync(
      resolve(import.meta.dirname, '../src/components/UniversalSearchModal.svelte'),
      'utf8',
    );

    const walkSvelte = readFileSync(resolve(import.meta.dirname, '../src/components/WalkthroughView.svelte'), 'utf8');
    const refSvelte = readFileSync(resolve(import.meta.dirname, '../src/components/ReferenceView.svelte'), 'utf8');
    const profHtml = readFileSync(resolve(import.meta.dirname, '../src/components/ProfileTools.svelte'), 'utf8');

    // Difficulty cards: single-column mobile stack below 640px + zero-CLS grid stack on switch
    expect(walkCss).toContain('@media (max-width: 640px)');
    expect(walkCss).toContain('.diff-cards grid-cols-1 gap-2');
    expect(walkCss).toContain('.diff-mob-pane');
    expect(walkCss).toContain('[grid-area:1_/_1]');
    expect(walkCss).toContain('@media (hover: hover)');

    // Mobile search: visualViewport pinning, body scroll lock, preventScroll focus, and no transform animation
    expect(searchSvelte).toContain('lockMobileViewport');
    expect(searchSvelte).toContain('unlockMobileViewport');
    expect(searchSvelte).toContain('window.visualViewport');
    expect(searchSvelte).toContain('preventScroll: true');
    expect(searchCss).toContain('top-[var(--us-vv-top,_0px)]');
    expect(searchCss).toContain('h-[var(--us-vv-h,_100dvh)]');
    expect(searchCss).toContain('translate-none');

    // Walkthrough excludes moved reference sections; ReferenceView hosts them on individual pages
    expect(walkSvelte).toContain('GUIDE_TO_REF_SET');
    expect(refSvelte).toContain('appState.activeRefPage');
    expect(refSvelte).toContain('data-parity-page');
    // No All Appendices hub / subpage bar  -  appendices are header-nav only (same as Tools)
    expect(refSvelte).not.toContain('All Appendices');
    expect(refSvelte).not.toContain('subpage-bar');
    expect(refSvelte).not.toContain('ref-hub');

    // Sync & all tools live in distinct standalone panes without shared mega-subtabs
    expect(profHtml).not.toContain('class="pf-subtabs"');
    expect(profHtml).not.toContain('data-pftab=');
    expect(profHtml).not.toContain('pf-tab-btn');
    expect(profHtml).not.toMatch(/<section[^>]*id="vol-profile"/);

    for (const pane of [
      'sync',
      'profile',
      'completion',
      'unova',
      'team',
      'boxes',
      'calc',
      'shiny',
      'zones',
      'trainers',
      'journal',
      'compare',
      'vault',
    ]) {
      expect(profHtml).toContain(`<ToolRoute page="${pane}"`);
    }

    const toolRoute = readFileSync(resolve(import.meta.dirname, '../src/components/ToolRoute.svelte'), 'utf8');

    expect(toolRoute).toContain('data-pfpane={page}');
    expect(toolRoute).toContain('hidden={!active}');

    const topbar = readFileSync(resolve(import.meta.dirname, '../src/components/TopbarExtras.svelte'), 'utf8');

    expect(topbar).toContain('href={item.path}');
    expect(topbar).toContain('href={`/ref/${page.id}`}');
    // Header Tools menu lists playthrough pages; Completion is a deep link to the tracker modal, never a tab
    expect(TOOL_PAGES.filter((p) => p.group === 'sync' && !p.menuHidden).map((p) => p.id)).toEqual([
      'sync',
      'profile',
      'team',
      'boxes',
      'unova',
    ]);
    expect(TOOL_PAGES.filter((p) => p.menuHidden).map((p) => p.id)).toEqual(['completion']);
    // Tabs switch panes only  -  Completion opens a modal, so it is not a Profile tab (deep link still lives in the shell)
    expect(PROFILE_TABS.map((t) => t.id)).toEqual(['profile', 'team', 'boxes']);
    expect(isProfileTabPage('completion')).toBe(true);
    expect(TOOL_PAGES.filter((p) => p.group === 'utilities').map((p) => p.id)).toContain('calc');
    expect(pathForToolPage('calc')).toBe('/tools/calc');
    expect(profHtml).toContain('pf-tc-open');
    expect(profHtml).toMatch(/api\.setGuideView\?\.\('profile',\s*'profile'\)/);
  });

  test('world map reserves the aspect-ratio frame while the interactive map loads', () => {
    const mapSvelte = readFileSync(resolve(import.meta.dirname, '../src/components/WorldMapModal.svelte'), 'utf8');

    const { regions } = JSON.parse(
      readFileSync(resolve(import.meta.dirname, '../public/extras/world_map.json'), 'utf8'),
    ) as { regions: Record<'unova' | 'johto', { width: number; height: number }> };
    for (const { width, height } of [regions.unova, regions.johto]) {
      expect(mapSvelte).toContain(`const REGION_FRAME = { width: ${width}, height: ${height} }`);
    }
    expect(mapSvelte).toContain('regData ?? REGION_FRAME');
    const frameAt = mapSvelte.indexOf('class="wm-map-frame"');
    const loadingAt = mapSvelte.indexOf('Loading interactive map');
    expect(frameAt).toBeGreaterThan(0);
    expect(loadingAt).toBeGreaterThan(frameAt);
    expect(mapSvelte).toContain('aria-busy={loading || !regData}');
  });

  test('desktop masthead and mobile 5-tab nav keep search centered with full reference & tools parity', () => {
    const topbarSvelte = readFileSync(resolve(import.meta.dirname, '../src/components/Topbar.svelte'), 'utf8');
    const extrasSvelte = readFileSync(resolve(import.meta.dirname, '../src/components/TopbarExtras.svelte'), 'utf8');
    const bottomNavSvelte = readFileSync(
      resolve(import.meta.dirname, '../src/components/MobileBottomNav.svelte'),
      'utf8',
    );

    // Desktop Row 1 keeps centered Universal Search + uniform utility cluster (no starter or difficulty pill in header)
    expect(topbarSvelte).toContain('id="tb-search-btn"');
    expect(topbarSvelte).not.toContain('id="tb-starter-dot"');
    expect(topbarSvelte).not.toContain('id="tb-diff-pill"');
    expect(topbarSvelte).toContain('id="tb-trk-btn"');
    expect(extrasSvelte).not.toContain('qx-mob-starter-seg');

    // Desktop Row 2 & Mobile Sheet both expose 2-group Reference links and 3DS Patcher
    expect(extrasSvelte).toContain('id="tb-zone-index-btn"');
    expect(extrasSvelte).toContain('qx-mob-ref-link');
    expect(extrasSvelte).toContain('Damage Calc');
    expect(extrasSvelte).toContain('LiveSync');

    // Mobile bottom bar centers Search between Guide/Dex and Map/Tools
    const order = [
      bottomNavSvelte.indexOf("go('guide')"),
      bottomNavSvelte.indexOf("go('dex')"),
      bottomNavSvelte.indexOf('id="mob-bnav-search"'),
      bottomNavSvelte.indexOf('onclick={openMap}'),
      bottomNavSvelte.indexOf("go('tools')"),
    ];
    expect(order.every((idx) => idx > 0)).toBe(true);
    expect(order).toEqual([...order].sort((a, b) => a - b));
  });
});
