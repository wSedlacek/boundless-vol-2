import { mkdir, writeFile } from 'node:fs/promises';
import { withPreviewBrowser } from './lib/preview-browser.ts';
import { routes } from './navigation-routes.ts';

if (process.env['CI']) {
  throw new Error('Navigation benchmarks are local only');
}
const widths = (process.env['WIDTHS'] || '390,1440').split(',').map(Number);
const paths = process.argv.slice(2);
const destinations = [
  ...routes,
  '/guide/unwritten/ch-9',
  '/guide/unwritten/ch-4#zone-326',
  '/guide/unwritten/ch-4#boss-elesa',
];
const targets = paths.length ? paths : destinations;
if (widths.some((w) => !Number.isInteger(w) || w < 1) || targets.some((path) => !destinations.includes(path))) {
  throw new Error('Expected viewport widths and guide route paths');
}

interface LayoutShiftSource {
  readonly node?: Element | null;
  readonly previousRect: DOMRectReadOnly;
  readonly currentRect: DOMRectReadOnly;
}

interface LayoutShiftEntry extends PerformanceEntry {
  readonly value: number;
  readonly hadRecentInput: boolean;
  readonly sources: ReadonlyArray<LayoutShiftSource>;
}

interface ShiftSummary {
  readonly ms: number;
  readonly value: number;
  readonly recentInput: boolean;
  readonly sources: ReadonlyArray<readonly [string | undefined, number, number, number, number]>;
}

interface NavigationRow {
  readonly path: string;
  readonly mode: 'hard' | 'soft';
  readonly readyMs: number;
  readonly firstFrameMs: number;
  readonly driftPx: number;
  readonly cls: number;
  readonly rawShift: number;
  readonly shifts: ShiftSummary[];
  readonly maxFrameMs: number;
  readonly blockingMs: number;
  readonly longTasks: number;
  readonly requests: number;
  bytes: number;
  fcpMs?: number;
  lcpMs?: number;
}

interface WidthNavigationRow extends NavigationRow {
  readonly width: number;
}

// Run before parsing on hard loads, and before initiating each soft navigation.
function install(): void {
  const events: PerformanceEntry[] = [];
  const observers: PerformanceObserver[] = [];
  for (const type of ['layout-shift', 'largest-contentful-paint', 'longtask', 'paint']) {
    if (!PerformanceObserver.supportedEntryTypes.includes(type)) {
      throw new Error('Missing performance entry ' + type);
    }
    const observer = new PerformanceObserver((list) => events.push(...list.getEntries()));
    observer.observe({ type, buffered: true });
    observers.push(observer);
  }
  const util = {
    visible(node: Element) {
      const b = node.getBoundingClientRect();
      return Boolean(b.width && b.height && b.top < innerHeight && b.bottom > 0);
    },
    ms(n: number) {
      return Math.round(n * 10) / 10;
    },
  };
  performance.setResourceTimingBufferSize(5000);
  const w = window as Window & {
    setGuideView?: (view: string, target?: string) => void;
    measureNavigation?: (path: string, hard: boolean) => Promise<NavigationRow>;
  };
  w.measureNavigation = async (path: string, hard: boolean): Promise<NavigationRow> => {
    const [pathname = '', fragment] = path.split('#');
    const [, family, id, chapter] = pathname.split('/');
    const anchor = fragment || chapter;
    const view = family === 'tools' ? 'profile' : family || 'guide';
    const start = hard ? 0 : performance.now();
    if (!hard) {
      w.setGuideView?.(view, anchor || id || (family === 'tools' ? 'all' : ''));
    }
    let ready: number | undefined;
    let firstFrame: number | undefined;
    let lastFrame = start;
    let top: number | undefined;
    let maxFrame = 0;
    let drift = 0;
    while (performance.now() - start < 15_000) {
      await new Promise<number>((resolve) => {
        requestAnimationFrame(resolve);
      });
      const now = performance.now();
      if (lastFrame) {
        maxFrame = Math.max(maxFrame, now - lastFrame);
      }
      lastFrame = now;
      const root = document.getElementById('view-' + view);
      if (
        location.pathname !== pathname ||
        !root ||
        root.hidden ||
        !w.setGuideView ||
        !root.checkVisibility({ visibilityProperty: true })
      ) {
        ready = undefined;
        continue;
      }
      firstFrame ??= now;
      if (
        [...root.querySelectorAll('.pf-skel,.patch-skel,.sec-skel,[aria-busy=true]')].some((node) =>
          util.visible(node),
        ) ||
        (!ready && !root.innerText.trim())
      ) {
        ready = undefined;
        continue;
      }
      if (anchor) {
        const target = document.getElementById(anchor);
        if (
          !target ||
          target.closest('.lazy-sec') ||
          !util.visible(target) ||
          document.getElementById('chapter-loading')?.offsetHeight
        ) {
          ready = undefined;
          continue;
        }
        const y = target.getBoundingClientRect().top;
        top ??= y;
        drift = Math.max(drift, Math.abs(top - y));
      }
      if (
        (view === 'dex' && !root.querySelector('.dex-card')) ||
        (view === 'profile' && !root.querySelector(id ? `.pf-pane.active[data-pfpane="${id}"]` : '.tools-index'))
      ) {
        ready = undefined;
        continue;
      }
      ready ??= now;
      if (now - ready >= 800) {
        break;
      }
    }
    if (ready === undefined || lastFrame - ready < 800) {
      throw new Error('Destination never settled ' + path + ' at ' + location.pathname);
    }
    for (const observer of observers) {
      events.push(...observer.takeRecords());
    }
    const entries = events.filter((e) => e.startTime >= start).sort((a, b) => a.startTime - b.startTime);
    const shifts = entries.filter((e): e is LayoutShiftEntry => e.entryType === 'layout-shift');
    let cls = 0;
    let session = 0;
    let first = 0;
    let previous = 0;
    for (const e of shifts) {
      if (e.hadRecentInput) {
        continue;
      }
      if (!session || e.startTime - previous >= 1000 || e.startTime - first >= 5000) {
        first = e.startTime;
        session = 0;
      }
      previous = e.startTime;
      session += e.value;
      cls = Math.max(cls, session);
    }
    const resources = (performance.getEntriesByType('resource') as PerformanceResourceTiming[]).filter(
      (e) => e.startTime >= start,
    );
    const tasks = entries.filter((e) => e.entryType === 'longtask');
    const result: NavigationRow = {
      path,
      mode: hard ? 'hard' : 'soft',
      readyMs: util.ms(ready - start),
      firstFrameMs: util.ms((firstFrame ?? ready) - start),
      driftPx: util.ms(drift),
      cls,
      rawShift: shifts.reduce((n, e) => n + e.value, 0),
      shifts: shifts.map((e) => ({
        ms: util.ms(e.startTime - start),
        value: e.value,
        recentInput: e.hadRecentInput,
        sources: e.sources.map((s) => [
          s.node?.id || s.node?.classList[0] || s.node?.nodeName,
          s.previousRect.x,
          s.previousRect.y,
          s.currentRect.x,
          s.currentRect.y,
        ]),
      })),
      maxFrameMs: util.ms(maxFrame),
      blockingMs: util.ms(tasks.reduce((n, e) => n + Math.max(0, e.duration - 50), 0)),
      longTasks: tasks.length,
      requests: resources.length + Number(hard),
      bytes: resources.reduce((n, e) => n + e.transferSize, 0),
    };
    if (hard) {
      const fcp = entries.find((e) => e.name === 'first-contentful-paint')?.startTime;
      const lcp = entries.filter((e) => e.entryType === 'largest-contentful-paint').at(-1)?.startTime;
      if (fcp !== undefined) {
        result.fcpMs = fcp;
      }
      if (lcp !== undefined) {
        result.lcpMs = lcp;
      }
      const nav = performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming | undefined;
      result.bytes += nav?.transferSize ?? 0;
    }
    events.length = 0;
    return result;
  };
}

const results: WidthNavigationRow[] = [];
try {
  await withPreviewBrowser(async (browser, baseURL) => {
    for (const width of widths) {
      const page = await browser.newPage({
        baseURL,
        viewport: { width, height: 900 },
        serviceWorkers: 'block',
      });
      await page.addInitScript(install);
      const errors: string[] = [];
      page.on('pageerror', (e) => errors.push(e.message));
      const measure = async (path: string, hard: boolean) => {
        if (hard) {
          // A hash-only goto otherwise stays in the previous document.
          await page.goto('about:blank');
          await page.goto(path, { waitUntil: 'commit' });
        }
        const row = await page.evaluate(
          async ([url, direct]: readonly [string, boolean]) => {
            const fn = (
              window as Window & { measureNavigation?: (path: string, hard: boolean) => Promise<NavigationRow> }
            ).measureNavigation;
            if (!fn) {
              throw new Error('Missing measureNavigation');
            }
            return fn(url, direct);
          },
          [path, hard] as const,
        );
        if (errors.length) {
          throw new Error(path + ' ' + errors.join(', '));
        }
        results.push({ width, ...row });
        console.log(
          width,
          row.mode,
          path,
          row.readyMs,
          'ms',
          row.rawShift,
          row.driftPx,
          JSON.stringify(row.shifts).slice(0, 440),
        );
      };
      await page.goto(targets[0] === '/patcher' ? '/' : '/patcher');
      await page.waitForFunction(
        () => typeof (window as Window & { setGuideView?: unknown }).setGuideView === 'function',
      );
      if (targets[0] !== '/patcher') {
        await page.locator('#vol-patcher .patch-top-hdr').waitFor();
      }
      await page.evaluate(async () => {
        await document.fonts.ready;
      });
      const session = await page.context().newCDPSession(page);
      await session.send('Network.enable');
      for (const path of targets) {
        await measure(path, false);
      }
      await session.send('Network.setCacheDisabled', { cacheDisabled: true });
      for (const path of targets) {
        await measure(path, true);
      }
      await page.close();
    }
  });
} finally {
  await mkdir('reports', { recursive: true });
  await writeFile('reports/navigation.json', JSON.stringify(results, null, 2) + '\n');
}
for (const width of widths) {
  for (const mode of ['soft', 'hard'] as const) {
    const group = results.filter((row) => row.width === width && row.mode === mode);
    const pct = (key: 'readyMs' | 'maxFrameMs' | 'blockingMs' | 'cls' | 'driftPx', p: number) =>
      group.map((row) => row[key]).sort((a, b) => a - b)[Math.ceil(p * group.length) - 1];
    console.log(width, mode, {
      readyP50: pct('readyMs', 0.5),
      readyP95: pct('readyMs', 0.95),
      frameGapP95: pct('maxFrameMs', 0.95),
      blockingP95: pct('blockingMs', 0.95),
      maxCLS: pct('cls', 1),
      maxDrift: pct('driftPx', 1),
    });
  }
}
const shifted = results.filter((row) => row.rawShift > 0 || row.driftPx > 1);
console.log(shifted.length, 'of', results.length, 'navigations shifted. See reports/navigation.json');
if (shifted.length) {
  process.exitCode = 1;
}
