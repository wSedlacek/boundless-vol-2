// Run against the production build. Route markers keep this matrix in sync with the router.
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { auditAnchors } from './anchor-audit.mjs';
import { preview } from 'vite-plus';

import { routes } from './navigation-routes.mjs';

// LayoutShift ignores transforms, small deltas and (in CLS) recent user input.
// Also sample screen coordinates, including the first frame of each new subtree.
async function measure({ path, menu, direct }) {
  const [, family, id] = path.split('/');
  const view = family === 'tools' ? 'profile' : family || 'guide';

  const issues = new Set();
  const label = (n) => n?.id || n?.classList?.[0] || n?.nodeName;
  const observer = new PerformanceObserver((list) => {
    for (const entry of list.getEntries()) {
      issues.add('layout shift ' + entry.value + ' at ' + entry.sources.map((s) => label(s.node)).join(', '));
    }
  });
  const previous = new WeakMap();
  const start = performance.now();
  if (direct) observer.observe({ type: 'layout-shift', buffered: true });
  else if (menu) document.querySelector('#tb-tools-pop [data-tool="shiny"]').click();
  else window.setGuideView(view, id || (family === 'tools' ? 'all' : ''));
  let first = true;
  let readyAt;
  let samples = 0;
  do {
    await new Promise(requestAnimationFrame);
    const root = document.getElementById('view-' + view);
    if (!root || root.hidden) continue;
    // This matrix starts without an imported save or LiveSync session.
    if (path === '/tools/sync') {
      const card = root.querySelector('#pf-trainer-card');
      if (card?.offsetHeight && card.innerText.trim() !== 'Trainer Profile') {
        issues.add('disconnected profile exposed trainer data');
      }
    }
    // The outgoing and incoming pages have different geometry by design. Begin
    // observing reflow after the swap paints, with frame one already measured.
    if (!direct && samples === 1) observer.observe({ type: 'layout-shift' });
    const nodes = [
      document.getElementById('site-header'),
      ...root.querySelectorAll(
        'h1,h2,h3,h4,button,input,select,p,.pf-pane.active,.pf-card,.dex-card,.sh-stage,.wm-map-frame,.sec-eyebrow,#sh-pad-status,#dex-cnt',
      ),
    ];
    let count = 0;
    for (const node of nodes) {
      if (!node || node.closest('[hidden]')) continue;
      const box = node.getBoundingClientRect();
      if (!box.width || box.top >= innerHeight || box.bottom <= 0) continue;
      const old = previous.get(node);
      // Chromium rounds independent layout boxes to 1/64 of a CSS pixel.
      if (old && (Math.abs(old.top - box.top) > 1 / 64 || Math.abs(old.left - box.left) > 1 / 64)) {
        issues.add(label(node) + ' moved from ' + [old.left, old.top] + ' to ' + [box.left, box.top]);
      }
      if (!old) previous.set(node, box);
      if (++count === 70) break;
    }
    samples++;
    if (first && scrollY !== 0) issues.add('first scroll offset ' + scrollY);
    first = false;
    const loading = [...root.querySelectorAll('.pf-skel,.patch-skel,.sec-skel,[aria-busy=true]')].some((n) => {
      const rect = n.getBoundingClientRect();
      return rect.width && rect.top < innerHeight && rect.bottom > 0;
    });
    if (location.pathname === path && !loading && root.innerText.trim()) readyAt ??= performance.now();
    else readyAt = undefined;
    if (readyAt && performance.now() - readyAt >= 600) break;
  } while (performance.now() - start < 6000);
  observer.disconnect();
  if (!readyAt || performance.now() - readyAt < 600)
    issues.add('did not settle at ' + path + ' (at ' + location.pathname + ')');
  return [...issues].slice(0, 5);
}

// Reproduce a response split between the header markup and its measurement script.
const splitHeader = {
  name: 'audit-streamed-header',
  configurePreviewServer(server) {
    server.middlewares.use((req, res, next) => {
      if (req.url !== '/' || !req.headers['x-audit-split-header']) return next();
      const html = readFileSync(new URL('../dist/index.html', import.meta.url), 'utf8');
      const header = html.indexOf('id="site-header"');
      const end = html.indexOf('</header>', header);
      if (header < 0 || end < 0) throw new Error('Missing server-rendered header');
      const cut = end + '</header>'.length;
      res.setHeader('Content-Type', 'text/html; charset=utf-8');
      res.write(html.slice(0, cut));
      setTimeout(() => res.end(html.slice(cut)), 300);
    });
  },
};
const server = process.argv[2]
  ? null
  : await preview({ plugins: [splitHeader], preview: { host: '127.0.0.1', port: 0 } });
const baseURL = process.argv[2] || `http://127.0.0.1:${server.httpServer.address().port}`;
const browser = await chromium.launch();
try {
  const failures = [];
  await Promise.all(
    [320, 390, 869, 1440].map(async (width) => {
      const page = await browser.newPage({
        baseURL,
        viewport: { width, height: width === 869 ? 1040 : 900 },
        serviceWorkers: 'block',
      });
      // Exercise the longer online label even when CI cannot reach the relay.
      await page.route('https://unova-link.arcanus-studio.workers.dev/health', async (route) => {
        await new Promise((resolve) => setTimeout(resolve, 180));
        await route.fulfill({ headers: { 'Access-Control-Allow-Origin': '*' }, json: { ok: true } });
      });
      await page.goto('/patcher');
      await page.locator('#vol-patcher .patch-top-hdr').waitFor();
      await page.evaluate(() => document.fonts.ready);
      // Repeat the recorded journey after the profile bundle is already mounted.
      for (const path of [...routes, '/patcher', '/tools/shiny']) {
        const menu = width === 869 && path === '/tools/shiny';
        if (menu) {
          await page.locator('#tb-tools-btn').click();
          await page.locator('#tb-tools-pop [data-tool="shiny"]').waitFor();
        }
        const issues = await page.evaluate(measure, { path, menu });
        if (issues.length) {
          console.error(width, path, issues);
          failures.push(path);
        }
      }
      // Direct URLs take a separate boot path, including async storage and data loading.
      for (const path of routes) {
        await page.goto(path, { waitUntil: 'domcontentloaded' });
        const issues = await page.evaluate(measure, { path, direct: true });
        if (issues.length) {
          console.error(width, 'direct', path, issues);
          failures.push(path);
        }
      }
      await auditAnchors(page);
      await auditForms(page);
      await page.close();
      console.log(width, routes.length, 'destinations checked via in-app navigation and direct load');
    }),
  );
  if (failures.length) throw new Error(failures.length + ' unstable navigations');
} finally {
  await browser.close();
  await server?.close();
}

// Samurott loses the retype badge, gains an immunity and has a longer entry
// in its Hisuian form. None of those changes should move the comparison.
async function auditForms(page) {
  await page.goto('/pokedex');
  await page.waitForFunction(() => typeof window.openDexModal === 'function');
  await page.evaluate(() => window.openDexModal(503));
  await page.locator('[data-mv-tab="forms"]').click();
  await page.locator('.dex-form-card.cur').scrollIntoViewIfNeeded();
  const geometry = () =>
    page.evaluate(async () => {
      await document.fonts.ready;
      await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      return ['.bp-eff-box', '.bp-eff-col:last-child', '.dex-forms-grid']
        .map((selector) => {
          const { x, y, width, height } = document.querySelector(selector).getBoundingClientRect();
          return [x, y, width, height].join(',');
        })
        .join('/');
    });
  const before = await geometry();
  for (const hisuian of [true, false]) {
    await page.locator('.dex-form-card:not(.cur)').click();
    await page.locator(hisuian ? '.bp-eff-0x:visible' : '.dex-retype-inline:visible').waitFor();
    const after = await geometry();
    if (before !== after) throw new Error(page.viewportSize().width + 'px form shift ' + before + ' → ' + after);
  }
}
