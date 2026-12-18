import { mkdir, writeFile } from 'node:fs/promises';
import { chromium } from 'playwright-core';
import { preview } from 'vite-plus';
import { routes } from './navigation-routes.mjs';

if (process.env.CI) throw new Error('Navigation benchmarks are local only');
const widths = (process.env.WIDTHS || '390,1440').split(',').map(Number);
const paths = process.argv.slice(2);
const destinations = [...routes, '/#ch-9', '/#zone-326', '/#boss-elesa'];
const targets = paths.length ? paths : destinations;
if (widths.some((w) => !Number.isInteger(w) || w < 1) || targets.some((path) => !destinations.includes(path)))
  throw new Error('Expected viewport widths and guide route paths');

// Run before parsing on hard loads, and before initiating each soft navigation.
function install() {
  const events = [];
  const observers = [];
  for (const type of ['layout-shift', 'largest-contentful-paint', 'longtask', 'paint']) {
    if (!PerformanceObserver.supportedEntryTypes.includes(type)) throw new Error('Missing performance entry ' + type);
    const observer = new PerformanceObserver((list) => events.push(...list.getEntries()));
    observer.observe({ type, buffered: true });
    observers.push(observer);
  }
  const label = (node) => node?.id || node?.classList?.[0] || node?.nodeName;
  const visible = (node) => {
    const b = node.getBoundingClientRect();
    return b.width && b.height && b.top < innerHeight && b.bottom > 0;
  };
  performance.setResourceTimingBufferSize(5000);
  window.measureNavigation = async (path, hard) => {
    const [pathname, anchor] = path.split('#');
    const [, family, id] = pathname.split('/');
    const view = family === 'tools' ? 'profile' : family || 'guide';
    const start = hard ? 0 : performance.now();
    if (!hard) window.setGuideView(view, anchor || id || (family === 'tools' ? 'all' : ''));
    let ready;
    let firstFrame;
    let lastFrame;
    let top;
    let maxFrame = 0;
    let drift = 0;
    const frame = () => new Promise((resolve) => requestAnimationFrame(resolve));
    while (performance.now() - start < 15_000) {
      await frame();
      const now = performance.now();
      if (lastFrame) maxFrame = Math.max(maxFrame, now - lastFrame);
      lastFrame = now;
      const root = document.getElementById('view-' + view);
      if (
        location.pathname !== pathname ||
        !root ||
        root.hidden ||
        !window.setGuideView ||
        !root.checkVisibility({ visibilityProperty: true })
      ) {
        ready = undefined;
        continue;
      }
      firstFrame ??= now;
      if (
        [...root.querySelectorAll('.pf-skel,.patch-skel,.sec-skel,[aria-busy=true]')].some(visible) ||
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
          !visible(target) ||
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
      if (now - ready >= 800) break;
    }
    if (!ready || lastFrame - ready < 800)
      throw new Error('Destination never settled ' + path + ' at ' + location.pathname);
    for (const observer of observers) events.push(...observer.takeRecords());
    const entries = events.filter((e) => e.startTime >= start).sort((a, b) => a.startTime - b.startTime);
    const shifts = entries.filter((e) => e.entryType === 'layout-shift');
    let cls = 0;
    let session = 0;
    let first = 0;
    let previous = 0;
    for (const e of shifts) {
      if (e.hadRecentInput) continue;
      if (!session || e.startTime - previous >= 1000 || e.startTime - first >= 5000) {
        first = e.startTime;
        session = 0;
      }
      previous = e.startTime;
      session += e.value;
      cls = Math.max(cls, session);
    }
    const resources = performance.getEntriesByType('resource').filter((e) => e.startTime >= start);
    const tasks = entries.filter((e) => e.entryType === 'longtask');
    const ms = (n) => Math.round(n * 10) / 10;
    const result = {
      path,
      mode: hard ? 'hard' : 'soft',
      readyMs: ms(ready - start),
      firstFrameMs: ms(firstFrame - start),
      driftPx: ms(drift),
      cls,
      rawShift: shifts.reduce((n, e) => n + e.value, 0),
      shifts: shifts.map((e) => ({
        ms: ms(e.startTime - start),
        value: e.value,
        recentInput: e.hadRecentInput,
        sources: e.sources.map((s) => [
          label(s.node),
          s.previousRect.x,
          s.previousRect.y,
          s.currentRect.x,
          s.currentRect.y,
        ]),
      })),
      maxFrameMs: ms(maxFrame),
      blockingMs: ms(tasks.reduce((n, e) => n + Math.max(0, e.duration - 50), 0)),
      longTasks: tasks.length,
      requests: resources.length + Number(hard),
      bytes: resources.reduce((n, e) => n + e.transferSize, 0),
    };
    if (hard) {
      result.fcpMs = entries.find((e) => e.name === 'first-contentful-paint')?.startTime;
      result.lcpMs = entries.filter((e) => e.entryType === 'largest-contentful-paint').at(-1)?.startTime;
      result.bytes += performance.getEntriesByType('navigation')[0].transferSize;
    }
    events.length = 0;
    return result;
  };
}

const server = await preview({ preview: { host: '127.0.0.1', port: 0, open: false } });
const results = [];
try {
  const browser = await chromium.launch();
  try {
    for (const width of widths) {
      const page = await browser.newPage({
        baseURL: server.resolvedUrls.local[0],
        viewport: { width, height: 900 },
        serviceWorkers: 'block',
      });
      await page.addInitScript(install);
      const errors = [];
      page.on('pageerror', (e) => errors.push(e.message));
      const measure = async (path, hard) => {
        if (hard) {
          // A hash-only goto otherwise stays in the previous document.
          await page.goto('about:blank');
          await page.goto(path, { waitUntil: 'commit' });
        }
        const row = await page.evaluate(([url, direct]) => window.measureNavigation(url, direct), [path, hard]);
        if (errors.length) throw new Error(path + ' ' + errors.join(', '));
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
      await page.waitForFunction(() => typeof window.setGuideView === 'function');
      if (targets[0] !== '/patcher') await page.locator('#vol-patcher .patch-top-hdr').waitFor();
      await page.evaluate(() => document.fonts.ready);
      const session = await page.context().newCDPSession(page);
      await session.send('Network.enable');
      for (const path of targets) await measure(path, false);
      await session.send('Network.setCacheDisabled', { cacheDisabled: true });
      for (const path of targets) await measure(path, true);
      await page.close();
    }
  } finally {
    await browser.close();
  }
} finally {
  await server.close();
  await mkdir('reports', { recursive: true });
  await writeFile('reports/navigation.json', JSON.stringify(results, null, 2) + '\n');
}
for (const width of widths)
  for (const mode of ['soft', 'hard']) {
    const group = results.filter((row) => row.width === width && row.mode === mode);
    const pct = (key, p) => group.map((row) => row[key]).sort((a, b) => a - b)[Math.ceil(p * group.length) - 1];
    console.log(width, mode, {
      readyP50: pct('readyMs', 0.5),
      readyP95: pct('readyMs', 0.95),
      frameGapP95: pct('maxFrameMs', 0.95),
      blockingP95: pct('blockingMs', 0.95),
      maxCLS: pct('cls', 1),
      maxDrift: pct('driftPx', 1),
    });
  }
const shifted = results.filter((row) => row.rawShift > 0 || row.driftPx > 1);
console.log(shifted.length, 'of', results.length, 'navigations shifted. See reports/navigation.json');
if (shifted.length) process.exitCode = 1;
