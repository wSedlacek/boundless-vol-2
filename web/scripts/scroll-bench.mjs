import { mkdir, writeFile } from 'node:fs/promises';
import { chromium, webkit } from 'playwright-core';
import { preview } from 'vite-plus';

if (process.env.CI) throw new Error('Scroll benchmarks are local only');
const engine = process.env.BROWSER === 'webkit' ? webkit : chromium;
const kinds = process.env.JUMP_PAIR
  ? ['forward', 'backward']
  : process.env.MILESTONE_ONLY
    ? ['distant']
    : ['milestone', 'distant', 'track', 'wheel'];
const height = Number(process.env.HEIGHT || (process.env.JUMP_PAIR ? 1613 : 900));
const runs = Number(process.env.RUNS || 3);
const widths = (process.env.WIDTHS || (process.env.JUMP_PAIR ? '1280' : '390,1440')).split(',').map(Number);
if (![height, runs, ...widths].every((n) => Number.isInteger(n) && n > 0))
  throw new Error('Expected positive integers');

// Observe from the actual input event. Do not discard layout shifts attributed to recent input.
function arm(kind) {
  const step = (id) => document.querySelector('.j-step[data-sec="ch-' + id + '"] .j-dot').getBoundingClientRect();
  const destination = kind === 'backward' ? 5 : kind === 'forward' ? 8 : kind === 'distant' ? 9 : 2;
  const bar = document.getElementById('journey-bar').getBoundingClientRect();
  const center = (r) => r.left + r.width / 2;
  const x = kind === 'track' ? (center(step(2)) + center(step(3))) / 2 : center(step(destination));
  let y = step(destination).top + step(destination).height / 2;
  if (kind === 'track') {
    for (let offset = 0; offset < bar.height; offset++) {
      const hit = document.elementFromPoint(x, y);
      if (hit?.closest('#journey-bar') && !hit.closest('.j-step')) break;
      y = bar.top + offset + 0.5;
    }
    const hit = document.elementFromPoint(x, y);
    if (!hit?.closest('#journey-bar') || hit.closest('.j-step')) throw new Error('No free track at ' + x);
  }
  const target = document.getElementById('ch-' + destination);
  const header = document.getElementById('site-header');
  const shifts = [];
  const observer = new PerformanceObserver((list) => shifts.push(...list.getEntries()));
  if (PerformanceObserver.supportedEntryTypes.includes('layout-shift')) observer.observe({ type: 'layout-shift' });
  const gaps = [];
  let click;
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
  let lastInput;
  const onInput = (event) => {
    lastInput = performance.now();
    remaining -= wheel ? event.deltaY : 1;
  };
  window.addEventListener(wheel ? 'wheel' : 'pointerdown', onInput, { capture: true, passive: true });
  const initialY = scrollY;
  window.sample = new Promise((resolve, reject) => {
    window.addEventListener(
      wheel ? 'wheel' : 'pointerdown',
      () => {
        window.sampleStarted = true;
        const start = lastInput;
        let previous = start;
        let lastY = initialY;
        let firstMove;
        let stopped;
        let banner;
        let ready;
        let landing;
        let drift = 0;
        let firstTop;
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
          const visible = (el) => {
            const r = el.getBoundingClientRect();
            return r.width && r.height && r.top < innerHeight && r.bottom > cutoff;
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
              if (!wheel && visible(target.querySelector('.ch-banner') || target)) banner ??= now;
              const busy = [
                ...target.querySelectorAll('.vblock:not([data-vb-mounted]),.sec-skel,.vb-skel,[aria-busy=true]'),
              ].some(visible);
              const pending = [...target.querySelectorAll('img')].some(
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
              } else ready = undefined;
            } else ready = undefined;
          }
          if (!ready || now - Math.max(ready, stopped) < 600) {
            requestAnimationFrame(frame);
            return;
          }
          shifts.push(...observer.takeRecords());
          observer.disconnect();
          const active = gaps.filter((g) => g.at - g.gap < Math.max(ready, stopped) + 100);
          const ms = (n) => Math.round(n * 10) / 10;
          resolve({
            kind,
            firstMoveMs: ms(firstMove - start),
            clickToBannerMs: banner && click ? ms(banner - click) : undefined,
            // The first rAF runs before paint. The following frame includes work blocking that paint.
            clickToNextFrameMs: click ? ms(gaps.find((g) => g.at > ready).at - click) : undefined,
            clickToReadyMs: click ? ms(ready - click) : undefined,
            readyMs: ms(ready - start),
            afterInputMs: ms(ready - lastInput),
            afterStopMs: ms(Math.max(0, ready - stopped)),
            maxGapMs: ms(Math.max(...active.map((g) => g.gap))),
            over33ms: active.filter((g) => g.gap > 1000 / 30).length,
            over50ms: active.filter((g) => g.gap > 50).length,
            driftPx: ms(drift),
            shiftSources: shifts.map((e) => e.sources.slice(0, 2).map((s) => s.node?.id || s.node?.classList?.[0])),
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
const server = await preview({ preview: { host: '127.0.0.1', port: 0, open: false } });
const rows = [];
try {
  const browser = await engine.launch();
  try {
    for (const width of widths)
      for (let run = 1; run <= runs; run++)
        for (const kind of kinds) {
          const page = await browser.newPage({ viewport: { width, height }, serviceWorkers: 'block' });
          const errors = [];
          page.on('pageerror', (e) => errors.push(e.message));
          await page.goto(server.resolvedUrls.local[0] + (kind === 'distant' ? '#ch-3' : ''));
          if (kind === 'distant') {
            await page.waitForFunction(() => scrollY > 0 && !document.documentElement.dataset.bootHash);
          }
          await page.waitForFunction(() => typeof window._refreshJourneyBar === 'function');
          await page.evaluate(() => document.fonts.ready);
          await page.waitForTimeout(500);
          if (kind === 'wheel' && (await page.locator('#view-guide[data-milestone]').count())) {
            await page.locator('.j-step[data-sec="ch-2"]').click();
            await page.waitForFunction(() => location.hash === '#ch-2' && scrollY > 0);
          }
          if (kind === 'backward') {
            await page.locator('.j-step[data-sec="ch-8"]').click();
            await page.waitForFunction(() => location.hash === '#ch-8' && scrollY > 0);
            await page.waitForTimeout(700);
          }
          if (['distant', 'forward', 'backward'].includes(kind)) {
            const chapter = kind === 'distant' ? 9 : kind === 'forward' ? 8 : 5;
            await page.locator(`.j-step[data-sec="ch-${chapter}"]`).evaluate((el) => {
              const bar = document.getElementById('journey-bar');
              bar.scrollLeft = el.offsetLeft - bar.clientWidth / 2;
            });
          }
          const { x, y, delta } = await page.evaluate(arm, kind);
          if (kind === 'wheel') {
            await page.mouse.move(width / 2, 450);
            for (let i = 0; i < 4; i++) await page.mouse.wheel(0, delta);
          } else {
            if (['forward', 'backward'].includes(kind) || (kind === 'distant' && width >= 768)) {
              await page.mouse.move(x, y);
              await page.waitForTimeout(180);
            }
            await page.mouse.click(x, y);
          }
          await page.waitForFunction(() => window.sampleStarted, undefined, { timeout: 3000 });
          const row = { browser: engine.name(), width, height, run, ...(await page.evaluate(() => window.sample)) };
          if (errors.length) throw new Error(errors.join(', '));
          console.log(JSON.stringify(row));
          rows.push(row);
          await page.close();
        }
  } finally {
    await browser.close();
  }
} finally {
  await server.close();
  await mkdir('reports', { recursive: true });
  await writeFile(
    process.env.MILESTONE_ONLY ? 'reports/milestone-' + engine.name() + '.json' : 'reports/scroll.json',
    JSON.stringify(rows, null, 2) + '\n',
  );
}

const summary = [];
for (const width of widths) {
  for (const kind of kinds) {
    const group = rows.filter((row) => row.width === width && row.kind === kind);
    const result = { width, kind };
    for (const key of [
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
    ]) {
      const sorted = group
        .map((row) => row[key])
        .filter(Number.isFinite)
        .sort((a, b) => a - b);
      if (!sorted.length) continue;
      const mid = Math.floor(sorted.length / 2);
      result[key] = sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
    }
    summary.push(result);
  }
}
console.log('Medians across ' + runs + ' runs');
console.table(summary);
