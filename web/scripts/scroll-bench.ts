import { mkdir, writeFile } from 'node:fs/promises';
import { chromium, webkit } from 'playwright-core';
import { withPreviewBrowser } from './lib/preview-browser.ts';

if (process.env['CI']) {
  throw new Error('Scroll benchmarks are local only');
}
const engine = process.env['BROWSER'] === 'webkit' ? webkit : chromium;
const kinds = process.env['JUMP_PAIR']
  ? ['forward', 'backward']
  : process.env['MILESTONE_ONLY']
    ? ['distant']
    : ['milestone', 'distant', 'track', 'wheel'];
const height = Number(process.env['HEIGHT'] || (process.env['JUMP_PAIR'] ? 1613 : 900));
const runs = Number(process.env['RUNS'] || 3);
const widths = (process.env['WIDTHS'] || (process.env['JUMP_PAIR'] ? '1280' : '390,1440')).split(',').map(Number);
if (![height, runs, ...widths].every((n) => Number.isInteger(n) && n > 0)) {
  throw new Error('Expected positive integers');
}

interface LayoutShiftEntry extends PerformanceEntry {
  readonly value: number;
  readonly sources: ReadonlyArray<{ readonly node?: Element | null }>;
}

interface ScrollSample {
  readonly kind: string;
  readonly firstMoveMs: number;
  readonly clickToBannerMs: number | undefined;
  readonly clickToNextFrameMs: number | undefined;
  readonly clickToReadyMs: number | undefined;
  readonly readyMs: number;
  readonly afterInputMs: number;
  readonly afterStopMs: number;
  readonly maxGapMs: number;
  readonly over33ms: number;
  readonly over50ms: number;
  readonly driftPx: number;
  readonly shiftSources: ReadonlyArray<ReadonlyArray<string | undefined>>;
  readonly shift: number | null;
  readonly motionCount: number;
  readonly travelPx: number;
}

interface ScrollRow extends ScrollSample {
  readonly browser: string;
  readonly width: number;
  readonly height: number;
  readonly run: number;
}

// Observe from the actual input event. Do not discard layout shifts attributed to recent input.
function arm(kind: string): { x: number; y: number; delta: number } {
  const destination = kind === 'backward' ? 5 : kind === 'forward' ? 8 : kind === 'distant' ? 9 : 2;
  const barEl = document.getElementById('journey-bar');
  const destDot = document.querySelector('.j-step[data-sec="ch-' + destination + '"] .j-dot');
  const target = document.getElementById('ch-' + destination);
  const header = document.getElementById('site-header');
  if (!barEl || !destDot || !target || !header) {
    throw new Error('Missing scroll benchmark elements');
  }
  const bar = barEl.getBoundingClientRect();
  const destRect = destDot.getBoundingClientRect();
  let x = destRect.left + destRect.width / 2;
  if (kind === 'track') {
    const d2 = document.querySelector('.j-step[data-sec="ch-2"] .j-dot');
    const d3 = document.querySelector('.j-step[data-sec="ch-3"] .j-dot');
    if (!d2 || !d3) {
      throw new Error('Missing track chapter dots');
    }
    const r2 = d2.getBoundingClientRect();
    const r3 = d3.getBoundingClientRect();
    x = (r2.left + r2.width / 2 + (r3.left + r3.width / 2)) / 2;
  }
  let y = destRect.top + destRect.height / 2;
  if (kind === 'track') {
    for (let offset = 0; offset < bar.height; offset++) {
      const hit = document.elementFromPoint(x, y);
      if (hit?.closest('#journey-bar') && !hit.closest('.j-step')) {
        break;
      }
      y = bar.top + offset + 0.5;
    }
    const hit = document.elementFromPoint(x, y);
    if (!hit?.closest('#journey-bar') || hit.closest('.j-step')) {
      throw new Error('No free track at ' + x);
    }
  }
  const shifts: LayoutShiftEntry[] = [];
  const observer = new PerformanceObserver((list) => shifts.push(...(list.getEntries() as LayoutShiftEntry[])));
  if (PerformanceObserver.supportedEntryTypes.includes('layout-shift')) {
    observer.observe({ type: 'layout-shift' });
  }
  const gaps: Array<{ at: number; gap: number }> = [];
  let click: number | undefined;
  window.addEventListener(
    'click',
    () => {
      click = performance.now();
    },
    { capture: true, once: true },
  );
  const wheel = kind === 'wheel';
  // Wheel events may coalesce, so count distance rather than callbacks.
  const delta = Math.round((target.getBoundingClientRect().top + 4400) / 4);
  let remaining = wheel ? 4 * delta : 1;
  let lastInput = performance.now();
  const onInput = (event: Event) => {
    lastInput = performance.now();
    remaining -= wheel ? (event as WheelEvent).deltaY : 1;
  };
  window.addEventListener(wheel ? 'wheel' : 'pointerdown', onInput, { capture: true, passive: true });
  const initialY = scrollY;
  const w = window as Window & { sample?: Promise<ScrollSample>; sampleStarted?: boolean };
  w.sample = new Promise<ScrollSample>((resolve, reject) => {
    window.addEventListener(
      wheel ? 'wheel' : 'pointerdown',
      () => {
        w.sampleStarted = true;
        const start = lastInput;
        let previous = start;
        let lastY = initialY;
        let firstMove: number | undefined;
        let stopped = start;
        let banner: number | undefined;
        let ready: number | undefined;
        let landing: Element | undefined;
        let drift = 0;
        let firstTop: number | undefined;
        let motionCount = 0;
        const frame = () => {
          const now = performance.now();
          if (now - start > 10_000) {
            reject(
              new Error(
                'Scroll never settled ' +
                  JSON.stringify({
                    targetTop: target.getBoundingClientRect().top,
                    remaining,
                    firstMove,
                    stopped,
                    ready,
                    lastY,
                    kind,
                  }),
              ),
            );
            return;
          }
          gaps.push({ at: now, gap: now - previous });
          previous = now;
          const cutoff = header.getBoundingClientRect().bottom;
          const visible = (el: Element) => {
            const r = el.getBoundingClientRect();
            return Boolean(r.width && r.height && r.top < innerHeight && r.bottom > cutoff);
          };
          if (scrollY !== lastY || (firstMove === undefined && !wheel && target.matches('[data-page-active]'))) {
            firstMove ??= now;
            ready = undefined;
            stopped = now;
            lastY = scrollY;
            motionCount++;
          }
          if (firstMove !== undefined && remaining <= 0) {
            const rect = target.getBoundingClientRect();
            if (rect.top < innerHeight && rect.bottom > cutoff && !target.classList.contains('lazy-sec')) {
              if (!wheel && visible(target.querySelector('.ch-banner') || target)) {
                banner ??= now;
              }
              const busy = [
                ...target.querySelectorAll('.vblock:not([data-vb-mounted]),.sec-skel,.vb-skel,[aria-busy=true]'),
              ].some(visible);
              const pending = [...target.querySelectorAll<HTMLImageElement>('img')].some(
                (img) =>
                  visible(img) &&
                  (!img.complete ||
                    (img.currentSrc && !img.naturalWidth) ||
                    (!img.getAttribute('src') && img.matches('[data-mon],[data-trspr],[data-map],[data-item]'))),
              );
              if (!busy && !pending) {
                ready ??= now;
                landing ??=
                  document
                    .elementFromPoint(innerWidth / 2, cutoff + 110)
                    ?.closest('.vblock,.ch-banner,.route-spread') || target;
                firstTop ??= landing.getBoundingClientRect().top;
                drift = Math.max(drift, Math.abs(landing.getBoundingClientRect().top - firstTop));
              } else {
                ready = undefined;
              }
            } else {
              ready = undefined;
            }
          }
          if (ready === undefined || now - Math.max(ready, stopped) < 600) {
            requestAnimationFrame(frame);
            return;
          }
          shifts.push(...(observer.takeRecords() as LayoutShiftEntry[]));
          observer.disconnect();
          const settledAt = ready;
          const active = gaps.filter((g) => g.at - g.gap < Math.max(settledAt, stopped) + 100);
          const fmt = {
            ms(n: number) {
              return Math.round(n * 10) / 10;
            },
          };
          const nextFrame = gaps.find((g) => g.at > settledAt);
          resolve({
            kind,
            firstMoveMs: fmt.ms((firstMove ?? start) - start),
            clickToBannerMs: banner !== undefined && click !== undefined ? fmt.ms(banner - click) : undefined,
            // The first rAF runs before paint. The following frame includes work blocking that paint.
            clickToNextFrameMs: click !== undefined && nextFrame ? fmt.ms(nextFrame.at - click) : undefined,
            clickToReadyMs: click !== undefined ? fmt.ms(settledAt - click) : undefined,
            readyMs: fmt.ms(settledAt - start),
            afterInputMs: fmt.ms(settledAt - lastInput),
            afterStopMs: fmt.ms(Math.max(0, settledAt - stopped)),
            maxGapMs: fmt.ms(Math.max(...active.map((g) => g.gap))),
            over33ms: active.filter((g) => g.gap > 1000 / 30).length,
            over50ms: active.filter((g) => g.gap > 50).length,
            driftPx: fmt.ms(drift),
            shiftSources: shifts.map((e) => e.sources.slice(0, 2).map((s) => s.node?.id || s.node?.classList[0])),
            shift: PerformanceObserver.supportedEntryTypes.includes('layout-shift')
              ? shifts.reduce((n, e) => n + e.value, 0)
              : null,
            motionCount,
            travelPx: scrollY,
          });
        };
        requestAnimationFrame(frame);
      },
      { once: true, capture: true, passive: true },
    );
  });
  return { x, y, delta };
}

const rows: ScrollRow[] = [];
try {
  await withPreviewBrowser(
    async (browser, baseURL) => {
      for (const width of widths) {
        for (let run = 1; run <= runs; run++) {
          for (const kind of kinds) {
            const page = await browser.newPage({ viewport: { width, height }, serviceWorkers: 'block' });
            const errors: string[] = [];
            page.on('pageerror', (e) => errors.push(e.message));
            await page.goto(baseURL + (kind === 'distant' ? 'guide/vol2/ch-3' : ''));
            if (kind === 'distant') {
              await page.waitForFunction(() => scrollY > 0 && !document.documentElement.dataset['bootHash']);
            }
            await page.waitForFunction(
              () => typeof (window as Window & { _refreshJourneyBar?: unknown })._refreshJourneyBar === 'function',
            );
            await page.evaluate(async () => {
              await document.fonts.ready;
            });
            await page.waitForTimeout(500);
            if (kind === 'wheel' && (await page.locator('#view-guide[data-milestone]').count())) {
              await page.locator('.j-step[data-sec="ch-2"]').click();
              await page.waitForFunction(() => location.pathname === '/guide/vol2/ch-2' && scrollY > 0);
            }
            if (kind === 'backward') {
              await page.locator('.j-step[data-sec="ch-8"]').click();
              await page.waitForFunction(() => location.pathname === '/guide/vol2/ch-8' && scrollY > 0);
              await page.waitForTimeout(700);
            }
            if (['distant', 'forward', 'backward'].includes(kind)) {
              const chapter = kind === 'distant' ? 9 : kind === 'forward' ? 8 : 5;
              await page.locator(`.j-step[data-sec="ch-${chapter}"]`).evaluate((el: HTMLElement) => {
                const bar = document.getElementById('journey-bar');
                if (bar) {
                  bar.scrollLeft = el.offsetLeft - bar.clientWidth / 2;
                }
              });
            }
            const { x, y, delta } = await page.evaluate(arm, kind);
            if (kind === 'wheel') {
              await page.mouse.move(width / 2, 450);
              for (let i = 0; i < 4; i++) {
                await page.mouse.wheel(0, delta);
              }
            } else {
              if (['forward', 'backward'].includes(kind) || (kind === 'distant' && width >= 768)) {
                await page.mouse.move(x, y);
                await page.waitForTimeout(180);
              }
              await page.mouse.click(x, y);
            }
            await page.waitForFunction(
              () => Boolean((window as Window & { sampleStarted?: boolean }).sampleStarted),
              undefined,
              { timeout: 3000 },
            );
            const sample = await page.evaluate(async () => {
              const pending = (window as Window & { sample?: Promise<ScrollSample> }).sample;
              if (!pending) {
                throw new Error('Missing scroll sample');
              }
              return pending;
            });
            const row: ScrollRow = { browser: engine.name(), width, height, run, ...sample };
            if (errors.length) {
              throw new Error(errors.join(', '));
            }
            console.log(JSON.stringify(row));
            rows.push(row);
            await page.close();
          }
        }
      }
    },
    { engine },
  );
} finally {
  await mkdir('reports', { recursive: true });
  await writeFile(
    process.env['MILESTONE_ONLY'] ? 'reports/milestone-' + engine.name() + '.json' : 'reports/scroll.json',
    JSON.stringify(rows, null, 2) + '\n',
  );
}

const metricKeys = [
  'clickToNextFrameMs',
  'clickToBannerMs',
  'clickToReadyMs',
  'readyMs',
  'maxGapMs',
  'over50ms',
  'afterInputMs',
  'afterStopMs',
  'driftPx',
  'shift',
] as const;

const summary: Array<Record<string, string | number>> = [];
for (const width of widths) {
  for (const kind of kinds) {
    const group = rows.filter((row) => row.width === width && row.kind === kind);
    const result: Record<string, string | number> = { width, kind };
    for (const key of metricKeys) {
      const sorted = group
        .flatMap((row) => {
          const val = row[key];
          return typeof val === 'number' && Number.isFinite(val) ? [val] : [];
        })
        .sort((a, b) => a - b);
      if (!sorted.length) {
        continue;
      }
      const mid = Math.floor(sorted.length / 2);
      const midVal = sorted[mid] ?? 0;
      const prevVal = sorted[mid - 1] ?? midVal;
      result[key] = sorted.length % 2 ? midVal : (prevVal + midVal) / 2;
    }
    summary.push(result);
  }
}
console.log('Medians across ' + runs + ' runs');
console.table(summary);
