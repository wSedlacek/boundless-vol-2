// Run against the production build. Route markers keep this matrix in sync with the router.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { availableParallelism } from 'node:os';
import type { Browser, Page } from 'playwright-core';
import type { Plugin } from 'vite-plus';
import { auditAnchors } from './anchor-audit.ts';
import { withBrowser, withPreviewBrowser } from './lib/preview-browser.ts';
import { routes } from './navigation-routes.ts';

interface LayoutShiftSource {
  readonly node?: Element | null;
}

interface LayoutShiftEntry extends PerformanceEntry {
  readonly value: number;
  readonly sources: ReadonlyArray<LayoutShiftSource>;
}

// LayoutShift ignores transforms, small deltas and (in CLS) recent user input.
// Also sample screen coordinates, including the first frame of each new subtree.
async function measure({
  path,
  menu,
  direct,
}: {
  readonly path: string;
  readonly menu?: boolean;
  readonly direct?: boolean;
}): Promise<string[]> {
  const [, family, id] = path.split('/');
  const view = family === 'tools' ? 'profile' : family || 'guide';

  const issues = new Set<string>();
  const observer = new PerformanceObserver((list) => {
    for (const entry of list.getEntries() as LayoutShiftEntry[]) {
      issues.add(
        'layout shift ' +
          entry.value +
          ' at ' +
          entry.sources.map((s) => s.node?.id || s.node?.classList[0] || s.node?.nodeName).join(', '),
      );
    }
  });
  const previous = new WeakMap<Element, DOMRect>();
  const start = performance.now();
  if (direct) {
    observer.observe({ type: 'layout-shift', buffered: true });
  } else if (menu) {
    document.querySelector<HTMLElement>('#tb-tools-pop [data-tool="shiny"]')?.click();
  } else {
    const w = window as Window & { setGuideView?: (v: string, target?: string) => void };
    w.setGuideView?.(view, id || (family === 'tools' ? 'all' : ''));
  }
  let first = true;
  let readyAt: number | undefined;
  let lastChange = start;
  const changes = new MutationObserver(() => {
    lastChange = performance.now();
  });
  changes.observe(document.body, { childList: true, subtree: true, characterData: true });
  let settled = false;
  let samples = 0;
  do {
    await new Promise<number>(requestAnimationFrame);
    const root = document.getElementById('view-' + view);
    if (!root || root.hidden) {
      continue;
    }
    // This matrix starts without an imported save or LiveSync session.
    if (path === '/tools/sync') {
      const card = root.querySelector<HTMLElement>('#pf-trainer-card');
      if (card?.offsetHeight && card.innerText.trim() !== 'Trainer Profile') {
        issues.add('disconnected profile exposed trainer data');
      }
    }
    // The outgoing and incoming pages have different geometry by design. Begin
    // observing reflow after the swap paints, with frame one already measured.
    if (!direct && samples === 1) {
      observer.observe({ type: 'layout-shift' });
    }
    const nodes = [
      document.getElementById('site-header'),
      ...root.querySelectorAll(
        'h1,h2,h3,h4,button,input,select,p,.pf-pane.active,.pf-card,.dex-card,.sh-stage,.wm-map-frame,.sec-eyebrow,#sh-pad-status,#dex-cnt',
      ),
    ];
    let count = 0;
    for (const node of nodes) {
      if (!node || node.closest('[hidden]')) {
        continue;
      }
      const box = node.getBoundingClientRect();
      if (!box.width || box.top >= innerHeight || box.bottom <= 0) {
        continue;
      }
      const old = previous.get(node);
      // Chromium rounds independent layout boxes to 1/64 of a CSS pixel.
      if (old && (Math.abs(old.top - box.top) > 1 / 64 || Math.abs(old.left - box.left) > 1 / 64)) {
        const nodeLabel = node.id || node.classList[0] || node.nodeName;
        issues.add(nodeLabel + ' moved from ' + [old.left, old.top].join(',') + ' to ' + [box.left, box.top].join(','));
      }
      if (!old) {
        previous.set(node, box);
      }
      if (++count === 70) {
        break;
      }
    }
    samples++;
    if (first && scrollY !== 0) {
      issues.add('first scroll offset ' + scrollY);
    }
    first = false;
    const loading = [...root.querySelectorAll('.pf-skel,.patch-skel,.sec-skel,[aria-busy=true]')].some((n) => {
      const rect = n.getBoundingClientRect();
      return rect.width && rect.top < innerHeight && rect.bottom > 0;
    });
    if (location.pathname === path && !loading && document.fonts.status === 'loaded' && root.innerText.trim()) {
      readyAt ??= performance.now();
    } else {
      readyAt = undefined;
    }
    // Direct loads include delayed boot work. Warm routes can finish after a
    // quiet render window, with the original observation period as a fallback.
    const now = performance.now();
    if (readyAt && (now - readyAt >= 600 || (!direct && now - Math.max(readyAt, lastChange) >= 300 && samples >= 6))) {
      settled = true;
      break;
    }
  } while (performance.now() - start < 15_000);
  observer.disconnect();
  changes.disconnect();
  if (!settled) {
    issues.add('did not settle at ' + path + ' (at ' + location.pathname + ')');
  }
  return [...issues].slice(0, 5);
}

// Reproduce a response split between the header markup and its measurement script.
const splitHeader: Plugin = {
  name: 'audit-streamed-header',
  configurePreviewServer(server) {
    server.middlewares.use((req, res, next) => {
      if (req.url !== '/' || !req.headers['x-audit-split-header']) {
        next();
        return;
      }
      const html = readFileSync(new URL('../dist/index.html', import.meta.url), 'utf8');
      const header = html.indexOf('id="site-header"');
      const end = html.indexOf('</header>', header);
      if (header < 0 || end < 0) {
        throw new Error('Missing server-rendered header');
      }
      const cut = end + '</header>'.length;
      res.setHeader('Content-Type', 'text/html; charset=utf-8');
      res.write(html.slice(0, cut));
      setTimeout(() => res.end(html.slice(cut)), 300);
    });
  },
};

// Each stage replaces the header node, so the per-element observer cannot
// compare them. Hold scripts until each loading state has actually rendered.
// The static patcher must be the finished page, not a heading waiting for the rest.
// In another language, that includes its text, before the full language pack arrives.
async function auditPatcherBoot(page: Page, lang: 'en' | 'ja'): Promise<void> {
  const boot = Promise.withResolvers<void>();
  const pack = Promise.withResolvers<void>();
  const scripts = '**/*.js';
  const packs = '**/i18n/*.json*';
  await page.route(scripts, async (route) => {
    if (!route.request().url().includes('/shell-')) {
      await boot.promise;
    }
    await route.fallback();
  });
  await page.route(packs, async (route) => {
    await pack.promise;
    await route.fallback();
  });
  await page.evaluate((value) => localStorage.setItem('bb2_guide_lang_v1', value), lang);
  const painted = async (parent: string) => {
    await page.locator(parent + ' .patch-top-hdr:visible').waitFor();
    return page.evaluate(async (selector) => {
      await document.fonts.ready;
      const roots = [selector, '.mob-bnav', '.tb-mob-ch-btn', '#tb-menu-btn'];
      return [...document.querySelectorAll<HTMLElement>(roots.map((root) => `${root}, ${root} *`).join())].flatMap(
        (el) => {
          // The menu dot pulses while the full pack loads.
          if (!el.checkVisibility() || el.matches('.tb-menu-dot')) {
            return [];
          }
          const { x, y, width, height } = el.getBoundingClientRect();
          const { color, backgroundColor, opacity } = getComputedStyle(el);
          const text = el.childElementCount ? '' : (el.textContent?.trim() ?? '');
          return [[el.localName, text, x, y, width, height, color, backgroundColor, opacity].join(' ')];
        },
      );
    }, parent);
  };
  try {
    await page.goto('/patcher', { waitUntil: 'commit' });
    const initial = await painted('.patch-boot .patch-wrap');
    assert.equal(initial.join().includes('パッチャー'), lang === 'ja');
    boot.resolve();
    assert.deepEqual(await painted('#vol-patcher'), initial);
    await page.waitForFunction(() => 'setGuideView' in window);
  } finally {
    boot.resolve();
    pack.resolve();
    await page.unroute(scripts);
    await page.unroute(packs);
  }
}

// Taps on the static shell wait for the app. A link must not reload the document,
// and a setting tapped before it must still apply.
async function auditEarlyTaps(page: Page): Promise<void> {
  const boot = Promise.withResolvers<void>();
  const scripts = '**/*.js';
  let documents = 0;
  const countDocument = (request: { isNavigationRequest(): boolean }) => {
    documents += Number(request.isNavigationRequest());
  };
  await page.route(scripts, async (route) => {
    await boot.promise;
    await route.fallback();
  });
  page.on('request', countDocument);
  try {
    await page.goto('/', { waitUntil: 'commit' });
    await page.locator('#ssr-shell button[data-diff-card="challenge"]').dispatchEvent('click');
    await page.locator('#ssr-shell .cover-actions a[href="/patcher"]').dispatchEvent('click');
    await page.locator('#ssr-shell .cover-actions a[data-guide-page="v3-ch-1"]').dispatchEvent('click');
    boot.resolve();
    await page.waitForURL('**/bw1-1');
    await page.locator('#v3-ch-1:not(.lazy-sec)').waitFor();
    assert.equal(await page.locator('html').getAttribute('data-diff'), 'challenge');
    assert.equal(documents, 1);
  } finally {
    boot.resolve();
    page.off('request', countDocument);
    await page.unroute(scripts);
    await page.evaluate(() => localStorage.removeItem('bb2_guide_diff'));
  }
}

const runAudit = async (browser: Browser, baseURL: string): Promise<void> => {
  const failures: string[] = [];
  const shard = process.env['NAVIGATION_SHARD'];
  if (shard !== undefined && shard !== '1' && shard !== '2') {
    throw new Error('NAVIGATION_SHARD must be 1 or 2');
  }
  const queue = [320, 390, 869, 1440].filter((_, i) => !shard || (i % 2) + 1 === Number(shard));
  // Avoid starving 2-vCPU CI runners with 4 simultaneous Chromium renderers.
  const workers = Math.min(queue.length, Math.max(2, Math.floor(availableParallelism() / 2)));
  const runViewport = async (width: number): Promise<void> => {
    const page = await browser.newPage({
      baseURL,
      viewport: { width, height: width === 869 ? 1040 : 900 },
      serviceWorkers: 'block',
    });
    // Exercise the longer online label even when CI cannot reach the relay.
    await page.route('https://unova-link.arcanus-studio.workers.dev/health', async (route) => {
      await new Promise<void>((resolve) => {
        setTimeout(resolve, 180);
      });
      await route.fulfill({ headers: { 'Access-Control-Allow-Origin': '*' }, json: { ok: true } });
    });
    await auditEarlyTaps(page);
    await auditPatcherBoot(page, 'ja');
    await auditPatcherBoot(page, 'en');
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
  };
  await Promise.all(
    Array.from({ length: workers }, async () => {
      while (queue.length) {
        const width = queue.shift();
        if (width !== undefined) {
          await runViewport(width);
        }
      }
    }),
  );
  if (failures.length) {
    throw new Error(failures.length + ' unstable navigations');
  }
};

const explicitUrl = process.argv[2];
if (explicitUrl) {
  await withBrowser(async (browser) => runAudit(browser, explicitUrl));
} else {
  await withPreviewBrowser(runAudit, { previewOptions: { plugins: [splitHeader] } });
}

// Samurott loses the retype badge, gains an immunity and has a longer entry
// in its Hisuian form. None of those changes should move the comparison.
async function auditForms(page: Page): Promise<void> {
  await page.goto('/pokedex');
  await page.waitForFunction(() => typeof (window as Window & { openDexModal?: unknown }).openDexModal === 'function');
  await page.evaluate(() => {
    const w = window as Window & { openDexModal?: (id: number) => void };
    w.openDexModal?.(503);
  });
  await page.locator('[data-mv-tab="forms"]').click();
  await page.locator('.dex-form-card.cur').scrollIntoViewIfNeeded();
  const geometry = async () =>
    page.evaluate(async () => {
      await document.fonts.ready;
      await new Promise<void>((resolve) => {
        requestAnimationFrame(() => {
          requestAnimationFrame(() => {
            resolve();
          });
        });
      });
      return ['.bp-eff-box', '.bp-eff-col:last-child', '.dex-forms-grid']
        .map((selector) => {
          const el = document.querySelector(selector);
          if (!el) {
            throw new Error('Missing form selector ' + selector);
          }
          const { x, y, width, height } = el.getBoundingClientRect();
          return [x, y, width, height].join(',');
        })
        .join('/');
    });
  const before = await geometry();
  for (const hisuian of [true, false]) {
    await page.locator('.dex-form-card:not(.cur)').click();
    await page.locator(hisuian ? '.bp-eff-0x:visible' : '.dex-retype-inline:visible').waitFor();
    const after = await geometry();
    if (before !== after) {
      throw new Error((page.viewportSize()?.width ?? 0) + 'px form shift ' + before + ' → ' + after);
    }
  }
}
