import { required } from '../src/lib/required';
import { readFileSync } from 'node:fs';
import { readGuideEngineSource } from './fixtures';
import { utilityList } from './tailwind';
import skelRules from '../tailwind/skeletons.ts';
import baseRules from '../tailwind/base-topbar.ts';
import enhRules from '../tailwind/enhancements.ts';
import { describe, expect, test } from 'bun:test';
import {
  buildDexCardSkeleton,
  buildSectionSkeletonHtml,
  buildVBlockSkeletonHtml,
  captureVBlockSpec,
  inferVBlockSpec,
  parseVBlockCardsAttr,
} from '../src/lib/guide-skeletons';
import type { SkeletonElementLike } from '../src/lib/guide-skeletons';

const GUIDE_SECTION_IDS = [
  'controls-options',
  'type-chart-sec',
  'trainers-school',
  'ch-1',
  'ch-7',
  'ch-10',
  'unova-backtracking',
];

const REF_SECTION_IDS = [
  'app-tms',
  'app-grottos',
  'app-econ',
  'app-moves',
  'app-legends',
  'app-trades',
  'app-megastones',
  'app-secrets',
  'app-parity-ref',
];

// Real interactive/sticky/tracker classes that skeletons MUST NOT reuse
const FORBIDDEN_LIVE_CLASSES = [
  'class="route-spread',
  'class="area-card',
  'class="boss-spread',
  'class="dex-card',
  'class="grotto-card',
  'class="trk-cb',
  'card-stk-hdr',
];

const mkClassList = (list: Array<string> = []) => {
  const s = new Set(list);

  return { contains: (c: string) => s.has(c) };
};

function makeMockEl(opts: {
  tagName?: string;
  classes?: Array<string>;
  dataset?: Record<string, string>;
  minHeight?: string;
  parentClasses?: Array<string>;
  prevClasses?: Array<string>;
  prevTag?: string;
  prevText?: string;
  children?: Array<{ classes: string[]; height: number; vbSkel?: boolean }>;
}): SkeletonElementLike {
  const parentElement = opts.parentClasses ? { classList: mkClassList(opts.parentClasses) } : null;

  const previousElementSibling =
    opts.prevClasses || opts.prevTag
      ? {
          tagName: (opts.prevTag || 'DIV').toUpperCase(),
          textContent: opts.prevText || '',
          classList: mkClassList(opts.prevClasses || []),
        }
      : null;

  const children = (opts.children || []).map((c) => ({
    classList: mkClassList(c.classes),
    dataset: c.vbSkel ? { vbSkel: '1' } : {},
    getBoundingClientRect: () => ({ height: c.height }),
  }));

  return {
    tagName: (opts.tagName || 'DIV').toUpperCase(),
    classList: mkClassList(opts.classes || ['vblock']),
    dataset: opts.dataset || {},
    style: { minHeight: opts.minHeight || '' },
    parentElement,
    previousElementSibling,
    children,
  };
}

describe('buildSectionSkeletonHtml', () => {
  test('renders shimmering boxes for every Walkthrough and Reference section without live-class collisions', () => {
    for (const id of [...GUIDE_SECTION_IDS, ...REF_SECTION_IDS]) {
      const html = buildSectionSkeletonHtml(id);

      expect(html.length).toBeGreaterThan(200);
      expect(html).toContain('gs-sk');
      expect(html).toContain('gs-card');

      for (const bad of FORBIDDEN_LIVE_CLASSES) {
        expect(html).not.toContain(bad);
      }
    }
  });

  test('includes sticky deep-scroll tail for tall chapters and backtracking', () => {
    expect(buildSectionSkeletonHtml('ch-1')).toContain('gs-sec-tail-sticky');
    expect(buildSectionSkeletonHtml('ch-10')).toContain('gs-sec-tail-sticky');
    expect(buildSectionSkeletonHtml('unova-backtracking')).toContain('gs-sec-tail-sticky');
    expect(buildSectionSkeletonHtml('controls-options')).not.toContain('gs-sec-tail-sticky');
    expect(buildSectionSkeletonHtml('app-tms')).not.toContain('gs-sec-tail-sticky');
  });

  test('matches specific reference appendix box layouts', () => {
    expect(buildSectionSkeletonHtml('app-tms')).toContain('gs-table-card');
    expect(buildSectionSkeletonHtml('app-grottos')).toContain('gs-grotto-card');
    expect(buildSectionSkeletonHtml('app-econ')).toContain('gs-mart-card');
    expect(buildSectionSkeletonHtml('app-legends')).toContain('gs-dex-card');
    expect(buildSectionSkeletonHtml('app-trades')).toContain('gs-trc-card');
    expect(buildSectionSkeletonHtml('app-megastones')).toContain('gs-ki-card');
    expect(buildSectionSkeletonHtml('app-parity-ref')).toContain('gs-parity-card');
  });
});

describe('parseVBlockCardsAttr', () => {
  test('parses single, repeated, and mixed card descriptors', () => {
    expect(parseVBlockCardsAttr('route:2')).toEqual([{ kind: 'route' }, { kind: 'route' }]);
    expect(parseVBlockCardsAttr('wt-stage,mb-card,ev-beat:2')).toEqual([
      { kind: 'wt-stage' },
      { kind: 'mb-card' },
      { kind: 'ev-beat' },
      { kind: 'ev-beat' },
    ]);
    expect(parseVBlockCardsAttr('milestone')).toEqual([{ kind: 'milestone' }]);
  });

  test('returns null on empty or unknown tokens', () => {
    expect(parseVBlockCardsAttr('')).toBeNull();
    expect(parseVBlockCardsAttr(null)).toBeNull();
    expect(parseVBlockCardsAttr('bogus:3')).toBeNull();
  });
});

describe('inferVBlockSpec', () => {
  test('prefers explicit data-vb-cards attribute when present', () => {
    const el = makeMockEl({
      classes: ['vblock'],
      parentClasses: ['atlas-stack'],
      dataset: { vbCards: 'route:3' },
      minHeight: '900px',
    });

    expect(inferVBlockSpec(el)).toEqual([{ kind: 'route' }, { kind: 'route' }, { kind: 'route' }]);
  });

  test('infers exact box kinds for every virtualized guide context', () => {
    const atlasVb = makeMockEl({ parentClasses: ['atlas-stack'], minHeight: '2100px' });

    expect(inferVBlockSpec(atlasVb).every((s) => s.kind === 'route')).toBe(true);
    expect(inferVBlockSpec(atlasVb).length).toBe(2);

    const encGridVb = makeMockEl({ classes: ['vblock', 'enc-grid'], minHeight: '1150px' });
    const encSpecs = inferVBlockSpec(encGridVb);

    expect(encSpecs.every((s) => s.kind === 'area')).toBe(true);
    expect(encSpecs.length % 2).toBe(0);

    const rodGridVb = makeMockEl({ classes: ['vblock', 'bt-rod-grid'], minHeight: '1260px' });

    expect(inferVBlockSpec(rodGridVb).every((s) => s.kind === 'bt-rod')).toBe(true);

    const btStackVb = makeMockEl({ parentClasses: ['bt-stack'], minHeight: '1300px' });

    expect(inferVBlockSpec(btStackVb).every((s) => s.kind === 'bt-route')).toBe(true);

    const tailVb = makeMockEl({ parentClasses: ['ch-tail-beats'], minHeight: '1200px' });

    expect(inferVBlockSpec(tailVb).map((s) => s.kind)).toEqual(['wt-stage', 'mb-card', 'ev-beat']);

    const bossPaneVb = makeMockEl({ parentClasses: ['boss-spread'], minHeight: '1360px' });

    expect(inferVBlockSpec(bossPaneVb)).toEqual([{ kind: 'boss-team' }]);

    const milestoneVb = makeMockEl({
      parentClasses: ['chapter'],
      prevClasses: ['gym-lead-card'],
      minHeight: '1750px',
    });

    expect(inferVBlockSpec(milestoneVb)).toEqual([{ kind: 'milestone' }]);

    const bentoVb = makeMockEl({
      parentClasses: ['chapter'],
      prevClasses: ['lead-prose'],
      minHeight: '767px',
    });

    expect(inferVBlockSpec(bentoVb)).toEqual([{ kind: 'bento' }]);

    const standaloneEncVb = makeMockEl({
      parentClasses: ['chapter'],
      prevTag: 'h4',
      prevText: 'Wild Encounters',
      minHeight: '699px',
    });

    expect(inferVBlockSpec(standaloneEncVb)).toEqual([{ kind: 'enc-grid' }]);
  });
});

describe('captureVBlockSpec & buildVBlockSkeletonHtml', () => {
  test('captures exact mounted child types and measured heights while skipping hidden/skeleton nodes', () => {
    const el = makeMockEl({
      children: [
        { classes: ['route-spread'], height: 1120.4 },
        { classes: ['diff-pane', 'diff-challenge'], height: 0 },
        { classes: ['gs-card', 'gs-route-card'], height: 500, vbSkel: true },
        { classes: ['boss-spread', 'milestone-page'], height: 1640.8 },
      ],
    });

    const specs = captureVBlockSpec(el);

    expect(specs).toEqual([
      { kind: 'route', height: 1120.4 },
      { kind: 'milestone', height: 1640.8 },
    ]);

    const html = buildVBlockSkeletonHtml(required(specs));

    expect(html).toContain('min-height:1120px');
    expect(html).toContain('min-height:1641px');
    expect(html).toContain('gs-route-card');
    expect(html).toContain('gs-boss-card');
  });

  test('buildDexCardSkeleton renders shimmering dex card matching card anatomy', () => {
    const html = buildDexCardSkeleton();

    expect(html).toContain('gs-dex-card');
    expect(html).toContain('gs-dex-spr');
    expect(html).toContain('gs-dex-stats');
    expect(html).toContain('gs-sk');
  });
});

describe('fast-scroll compositor safety', () => {
  test('loading previews reveal once without repeated sweeps or synchronous sprite decoding', async () => {
    const skelCss = utilityList(skelRules);
    const baseCss = utilityList(baseRules);
    const engineJs = readGuideEngineSource();

    expect(skelCss).not.toContain('background-position');
    expect(skelCss).toContain('loadingReveal_150ms_ease-out_150ms_both');
    expect(skelCss).toContain('loadingReveal_1ms_steps(1,end)_150ms_both');
    expect(skelCss).toContain('.vblock[data-vb-skel="1"] > [data-vb-skel]');
    expect(skelCss).not.toContain('infinite');
    expect(skelCss).toContain('html.is-fast-scrolling');
    // Keep the Chromium root scrolling layer uniform (--page-bg only) so missed tiles
    // during fast scroll never flash the center sheet's --background in the outer gutters.
    expect(skelCss).toContain('bg-transparent! [border-inline-color:transparent]!');
    expect(skelCss).toContain('[border-left:1px_solid_var(--border)] [border-right:1px_solid_var(--border)]');
    expect(baseCss).not.toContain('imgShimmer');
    expect(baseCss).toContain('img.img-shimmer bg-transparent');

    // Sprite hydration must decode asynchronously and use frame-budgeted mount draining
    expect(engineJs).not.toContain("el.decoding = 'sync'");
    expect(engineJs).toContain('function _drainMountQueue()');
    expect(engineJs).toContain('const _skelObs =');
    // Continued scrolling must not starve the visible slot.
    expect(engineJs).toContain('const maxPerFrame = flinging ? 1');
    expect(engineJs).toContain('buildSectionSkeletonHtml(t.parentElement.id)');
    expect(engineJs).toContain('shouldEnterFastScroll');
    expect(engineJs).toContain('scrollSettleDelayMs');
    expect(baseCss).not.toContain('html.is-fast-scrolling .route-spread');
    expect(baseCss).toContain('min-h-[var(--sec-h-d,_16000px)]');
    // Dense move/party rows must use inset focus wash  -  not the clipped global 3px outline
    expect(baseCss).toContain('.trm-mv:focus-visible');
    expect(baseCss).toContain('inset_3px_0_0_');
    // Global :focus-visible fallback stays zero-specificity (:where) so grid/row inset overrides win
    expect(baseCss).toContain(':where(body :focus-visible');
    // LiveSync wild highlight must never use an outward outline-offset clipped by encounter grids
    expect(baseCss).not.toMatch(/\.ls-wild-hi[^\n]*outline-offset:2px/);
    const editorialCss = readFileSync(new URL('../src/styles/editorial-shell.css', import.meta.url), 'utf8');
    expect(editorialCss).toContain('@keyframes guideJumpRingInset');
    expect(editorialCss).toContain('.ls-wild-hi');
  });

  test('header rows live inside a single fixed #site-header without sticky or backdrop-filter flicker', async () => {
    const baseCss = utilityList(baseRules);
    const enhCss = utilityList(enhRules);
    const layoutSvelte = readFileSync(new URL('../src/routes/layout.svelte', import.meta.url), 'utf8');
    const topbarSvelte = readFileSync(new URL('../src/components/Topbar.svelte', import.meta.url), 'utf8');
    const viteCfg = readFileSync(new URL('../vite.config.ts', import.meta.url), 'utf8');
    const ssrBootTs = readFileSync(new URL('../src/lib/ssr-boot-shell.ts', import.meta.url), 'utf8');

    // Single viewport-fixed header shell outside .page-shell
    expect(layoutSvelte).toContain('<Topbar />');
    expect(topbarSvelte).toContain('<TopbarExtras />');
    expect(layoutSvelte.indexOf('<Topbar />')).toBeLessThan(
      layoutSvelte.indexOf('<main id="main-content" class="page-shell"'),
    );
    expect(topbarSvelte).toContain('<header class="site-header" id="site-header">');
    expect(viteCfg).toContain('/src/lib/ssr-boot-shell.ts');
    expect(ssrBootTs).toContain('render(Topbar)');

    // .site-header is fixed; .topbar, .qx-ribbon, and .journey-dock are NOT sticky
    const siteHdrBlock = /^\.site-header .+$/m.exec(baseCss)?.[0] ?? '';

    expect(siteHdrBlock).toContain('fixed');
    expect(siteHdrBlock).not.toContain('transform:');

    const journeyBlock = /^\.journey-dock .+$/m.exec(baseCss)?.[0] ?? '';

    expect(journeyBlock).toContain('relative');
    expect(journeyBlock).not.toContain('sticky');
    const glass = /^\.site-header::before .+$/m.exec(baseCss)?.[0] ?? '';
    expect(glass).toContain('backdrop-filter:blur');
    expect(glass).toContain('pointer-events-none');
    expect(journeyBlock).not.toContain('backdrop-filter');
    expect(/^\.topbar .+$/m.exec(baseCss)?.[0]).not.toContain('backdrop-filter');

    const qxBlock = /^\.qx-ribbon .+$/m.exec(enhCss)?.[0] ?? '';

    expect(qxBlock).toContain('relative');
    expect(qxBlock).not.toContain('backdrop-filter');
    expect(qxBlock).not.toContain('sticky');

    // .page-shell reserves the full unified fixed header height
    const pageShellBlock = /^\.page-shell .+$/m.exec(baseCss)?.[0] ?? '';

    expect(pageShellBlock).toContain('pt-[var(--topbar-h');

    // Stable scrollbar gutter prevents the ~8–15px page-shell jump when overflow appears.
    expect(baseCss).toContain('[scrollbar-gutter:stable]');
    expect(baseCss).toContain('.journey-track.is-ready');
  });

  test('direction-aware hydration defers strictly-above DOM mutations and preserves boot images', async () => {
    const engineJs = readGuideEngineSource();

    // Must guard above-viewport lazy hydration with _shouldDeferAbove across observers, flushes, and async fetches
    expect(engineJs).toContain('function _shouldDeferAbove(');
    expect(engineJs).toContain('_shouldDeferAbove(r.bottom, anchorCutoff)');
    expect(engineJs).toContain('_shouldDeferAbove(ent.boundingClientRect.bottom, anchorCutoff)');

    // Async hydrateSection must preserve caller opts (e.g. skipAnchor / force) instead of hardcoding false
    expect(engineJs.replaceAll(/\s+/g, '')).toMatch(
      /returnawait_finishHydrateSection\(sec,tmp\.content,payload\.blocks\|\|\[\],payload\.packs\|\|\[\],opts\|\|\{skipAnchor:false\},?\);/,
    );

    // Sprite pack arrival must NOT overwrite already-painted images (prevents first-load sprite blink)
    expect(engineJs).toContain('!(img.complete && img.naturalWidth > 0)');

    // Only the route handler owns the initial jump, even when the intro mounts later.
    const introFn = engineJs.slice(engineJs.indexOf('export function onIntroChunkMounted'));

    expect(introFn).not.toContain('window.scrollToAnchor(bootHash');
    expect(introFn).not.toContain('requestAnimationFrame(() => window.scrollToAnchor(bootHash');
  });

  test('initial-load SSR shell and deep-link boot eliminate header shift and skeleton jumps', async () => {
    const indexHtml = readFileSync(new URL('../index.html', import.meta.url), 'utf8');

    const bootHead = readFileSync(new URL('../src/boot/head.ts', import.meta.url), 'utf8');
    const bootHeaderScript = readFileSync(new URL('../src/boot/header.ts', import.meta.url), 'utf8');
    const bootPage = readFileSync(new URL('../src/boot/page.ts', import.meta.url), 'utf8');
    expect(indexHtml).toContain('href="/src/styles/theme.css"');

    const viteCfg = readFileSync(new URL('../vite.config.ts', import.meta.url), 'utf8');
    const ssrBootTs = readFileSync(new URL('../src/lib/ssr-boot-shell.ts', import.meta.url), 'utf8');
    const topbarSvelte = readFileSync(new URL('../src/components/Topbar.svelte', import.meta.url), 'utf8');
    const mainTs = readFileSync(new URL('../src/main.ts', import.meta.url), 'utf8');
    const engineJs = readGuideEngineSource();
    const bootHeader = readFileSync(new URL('../src/components/Topbar.svelte', import.meta.url), 'utf8');
    const topbarExtras = readFileSync(new URL('../src/components/TopbarExtras.svelte', import.meta.url), 'utf8');

    // SSR boot shell renders real Svelte components for guaranteed 1:1 parity and zero layout shift
    expect(viteCfg).toContain('/src/lib/ssr-boot-shell.ts');
    expect(viteCfg).toContain('<template id="boot-page">');
    expect(bootPage).toContain('#boot-page');
    expect(ssrBootTs).toContain('render(Topbar)');
    expect(ssrBootTs).toContain('render(WalkthroughCover)');
    expect(topbarSvelte).toContain('<div class="topbar-util">');
    expect(topbarExtras).toContain('<div class="qx-nav">');
    // Difficulty moved into the settings menu  -  no ribbon run slot to reserve
    expect(topbarExtras).not.toContain('<div class="qx-run">');
    expect(bootHeaderScript).toContain('getBoundingClientRect().height');

    // SSR & Frame-0 boot-sync must pre-highlight hash-targeted Journey Bar steps
    expect(bootHeaderScript).toContain("step.dataset['sec'] === target");
    expect(bootHeader).toContain('step.sec === bootSection');
    expect(bootHead).toContain("dataset['bootSection'] = chapter");

    // Deep-link boot must keep views hidden across SSR -> Svelte mount until target chunk hydrates & scrolls
    expect(utilityList(baseRules)).toContain('html[data-boot-hash="1"] #view-guide');
    expect(utilityList(baseRules)).toContain('html[data-boot-hash="1"] #view-ref');
    expect(mainTs).toContain("document.documentElement.dataset['bootHash'] = '1'");
    expect(mainTs).toContain('prefetchSectionChunk(directSec.chunkUrl)');
    expect(engineJs).toContain('function _finishBootHashReveal()');
    expect(engineJs).toMatch(/if \(state\.isAnchorScrolling \|\| state\.isBootHydrating\) \{\s*return;\s*\}/u);
    expect(engineJs).toMatch(/if \(!sstate\.isBootHydrating\) \{\s*update\(true, true\);\s*\}/u);

    // TopbarExtras must initialize lang & cached summary synchronously (no post-mount pop-in)
    expect(topbarExtras).toContain('const lang = $derived(getLang());');
    expect(topbarExtras).toContain('const initialSummary = readInitialSummary();');
    expect(topbarExtras).toContain('let summary = $state.raw<MiniProfileSummary>(initialSummary);');
  });

  test('mobile lazy-loading recovery prevents stuck skeletons across scroll-settle, retries, and stale deploys', async () => {
    const engineJs = readGuideEngineSource();
    const dataTs = readFileSync(new URL('../src/lib/data.ts', import.meta.url), 'utf8');
    const mainTs = readFileSync(new URL('../src/main.ts', import.meta.url), 'utf8');
    const swJs = readFileSync(new URL('../public/sw.js', import.meta.url), 'utf8');

    // Scroll settle must unconditionally flush visible lazy blocks (never gated behind wasFast/queue sizes)
    expect(engineJs).not.toContain('if (wasFast || _vbMountQueue.size > 0 || _secHydQueue.size > 0)');
    expect(engineJs).toContain('shouldFlushOnScrollProgress(');

    // Every unmounted vblock in _finishHydrateSection must be observed so none can be orphaned
    expect(engineJs).toContain("const allVbs = [...sec.querySelectorAll('.vblock')];");
    expect(engineJs).toContain('getCachedBlockPackSync(pack.url)');

    // Failed block pack fetches must recover (stale-deploy reload, backoff retry, or visible tap-to-retry)
    expect(engineJs).toContain('_triggerStaleAssetReload()');
    expect(engineJs).toContain('_showVBlockErrorBtn(el');

    // Mobile tab resume / bfcache / network restore / orientation change must flush visible skeletons
    expect(engineJs).toContain("window.addEventListener('pageshow'");
    expect(engineJs).toContain("document.addEventListener('visibilitychange'");
    expect(engineJs).toContain("window.addEventListener('online'");
    expect(engineJs).toMatch(/window\.addEventListener\(\s*'orientationchange'/u);

    // Boot failsafe must stay in sync with guide-engine's isBootHydrating flag
    expect(engineJs).toContain('__bb2FinishBootHashReveal: scroll.finishBootHashReveal');
    expect(mainTs).toContain('__bb2FinishBootHashReveal');

    // Data.ts must abort hung mobile fetches, detect stale 404/HTML chunks, and share dataset fills
    expect(dataTs).toContain('RequestTimeout: (error) =>');
    expect(dataTs).toContain('isLikelyStaleChunkResponse(');

    // Service worker must allow enough network headroom for mobile cold handshakes on navigation
    expect(swJs).toContain('2500');
  });

  test('lazy-loaded views reserve full viewport height and render skeletons to prevent footer jump on load', async () => {
    const baseCss = utilityList(baseRules);
    const layoutSvelte = readFileSync(new URL('../src/routes/layout.svelte', import.meta.url), 'utf8');
    const patcherSvelte = readFileSync(new URL('../src/components/PatcherView.svelte', import.meta.url), 'utf8');

    // Every top-level view reserves viewport height so <Footer /> never flashes into view before lazy bundles mount
    const viewsBlock =
      /^#view-guide, #view-ref, #view-dex, #view-profile, #view-patcher, #view-methodology, #view-credits, #view-features, #view-report-bug .+$/m.exec(
        baseCss,
      )?.[0] ?? '';

    expect(viewsBlock).toContain('min-h-[calc(100dvh_-_var(--topbar-h');

    expect(layoutSvelte).toContain('label="Loading methodology"');

    // Patcher view renders a matching skeleton while PatcherView.svelte lazy-loads
    expect(layoutSvelte).toContain('<PatcherSkeleton />');

    // Both choices stay in the layout while the manifest is in flight.
    const selector = readFileSync(new URL('../src/components/PlatformSelector.svelte', import.meta.url), 'utf8');
    expect(patcherSvelte).toContain('<PlatformSelector');
    expect(selector).toContain('disabled={!manifestLoaded || patching || !hasNdsOption}');
    expect(selector).toContain('disabled={!manifestLoaded || patching || !hasCiaOption}');
    expect(patcherSvelte).not.toContain('{#if !manifestLoaded}');
  });
});
