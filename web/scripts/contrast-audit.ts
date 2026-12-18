#!/usr/bin/env node
/**
 * Contrast audit  -  renders every page of the built guide in headless Chromium (light + dark), scrolls through it so
 * lazy sections hydrate, ticks every tracker checkbox / gift claim it passes (to reach the "done" colour states), opens
 * the main modals, and reports every text run or icon below WCAG contrast.
 *
 *   bun run build && bun run audit:contrast               # full audit, fails on issues not in the baseline
 *   bun run audit:contrast -- --only modal:tracker,ref:app-econ
 *   bun run audit:contrast -- --update-baseline           # accept the current findings
 *   bun run audit:contrast -- --url http://localhost:5173
 *
 * Writes `reports/contrast-audit.json` and `reports/contrast-audit.md`.
 *
 * Run with Node (not Bun): Playwright's Chromium pipe transport does not work under Bun.
 */
import { preview } from 'vite-plus';
import type { PreviewServer } from 'vite-plus';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { chromium } from 'playwright-core';
import type { Page } from 'playwright-core';
import { REF_PAGES, TOOL_PAGES, pathForRefPage, pathForToolPage } from '../src/lib/page-routes.ts';
import { contrastProbe } from './contrast-probe.ts';
import type { ContrastIssue } from './contrast-probe.ts';

const WEB = resolve(import.meta.dirname, '..');
const REPORT_DIR = resolve(WEB, 'reports');
const BASELINE = resolve(WEB, 'contrast-baseline.json');

const args = process.argv.slice(2);
const flag = (n: string) => args.includes(n);

const opt = (n: string) => {
  const i = args.indexOf(n);

  return i !== -1 ? args[i + 1] : undefined;
};

const themes = (opt('--themes') || 'light,dark').split(',') as Array<'light' | 'dark'>;
const maxSteps = Number(opt('--max-steps') || 400);

interface Scenario {
  name: string;
  path: string;
  modal?: string;
  open?: string;
  scroll?: boolean;
}

const routes: Array<Scenario> = [
  { name: 'guide', path: '/', scroll: true },
  { name: 'dex', path: '/dex', scroll: true },
  { name: 'map', path: '/map' },
  { name: 'patcher', path: '/patcher', scroll: true },
  { name: 'credits', path: '/credits', scroll: true },
  { name: 'features', path: '/features', scroll: true },
  ...REF_PAGES.map((p) => ({ name: `ref:${p.id}`, path: pathForRefPage(p.id), scroll: true })),
  ...TOOL_PAGES.filter((p) => p.id !== 'completion').map((p) => ({
    name: `tools:${p.id}`,
    path: pathForToolPage(p.id),
    scroll: true,
  })),
];

const modals: Array<Scenario> = [
  { name: 'modal:tracker', path: '/', open: 'openTrackerModal()', modal: '.guide-modal.is-open' },
  { name: 'modal:dex', path: '/', open: 'openDexModal(DEX[0] && DEX[0].i)', modal: '.guide-modal.is-open' },
  { name: 'modal:item', path: '/', open: "openItemModal('leftovers')", modal: '.guide-modal.is-open' },
  { name: 'modal:move', path: '/', open: 'openMoveModal(85)', modal: '.guide-modal.is-open' },
  { name: 'modal:ability', path: '/', open: "openAbilityModal('intimidate')", modal: '.guide-modal.is-open' },
  { name: 'modal:atlas', path: '/', open: "openAtlasZoomByZid(6,'')", modal: '.atlas-modal.is-open' },
  { name: 'modal:interior', path: '/', open: 'openInteriorMap(7)', modal: '.atlas-modal.is-open' },
];

let scenarios = [...routes, ...modals];
const only = opt('--only');

if (only) {
  const keys = only.split(',');
  scenarios = scenarios.filter((s) => keys.some((k) => s.path === k || s.name === k || s.name.startsWith(k)));
}

async function startServer(): Promise<{ base: string; server?: PreviewServer }> {
  const url = opt('--url');

  if (url) {
    return { base: url.replace(/\/$/, '') };
  }

  if (!existsSync(resolve(WEB, 'dist/index.html'))) {
    throw new Error('web/dist missing  -  run `bun run build` first (or pass --url).');
  }

  const server = await preview({ root: WEB, preview: { port: 0, host: '127.0.0.1' } });
  const address = server.httpServer.address();

  if (!address || typeof address === 'string') {
    await server.close();
    throw new Error('Vite+ preview did not bind a TCP port');
  }

  return { base: `http://127.0.0.1:${address.port}`, server };
}

const settle = async (page: Page) =>
  page.evaluate(
    async () => new Promise<void>((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, 40)))),
  );

/** Tick tracker checkboxes and claim one option per gift choice inside the viewport, so "done" styles get probed. */
const completeVisible = async (page: Page) =>
  page.evaluate(() => {
    const vh = window.innerHeight;

    const inView = (el: Element) => {
      const r = el.getBoundingClientRect();

      return r.bottom > 0 && r.top < vh && r.width > 0;
    };

    let n = 0;
    document.querySelectorAll<HTMLInputElement>('input.trk-cb:not(:checked)').forEach((cb) => {
      if (inView(cb) && n < 40) {
        cb.click();
        n++;
      }
    });
    document.querySelectorAll('[data-choice-group]').forEach((g) => {
      if (!inView(g) || g.querySelector('.claimed')) {
        return;
      }

      const btn = g.querySelector<HTMLElement>('.gp-claim-btn');

      if (btn) {
        btn.click();
        n++;
      }
    });

    return n;
  });

async function auditScenario(page: Page, base: string, sc: Scenario): Promise<Array<ContrastIssue>> {
  await page.goto(base + sc.path, { waitUntil: 'domcontentloaded', timeout: 45_000 });
  await page.waitForSelector('#guide-topbar', { timeout: 10_000 });
  const found: Array<ContrastIssue> = [];
  const add = (xs: Array<ContrastIssue>) => found.push(...xs);

  if (sc.open) {
    if (!sc.modal) {
      throw new Error('Missing modal selector for ' + sc.name);
    }
    await page.waitForFunction("typeof window.openTrackerModal === 'function'", undefined, { timeout: 10_000 });
    await page.evaluate(
      `(async () => { if (window.ensureCoreLoaded) await window.ensureCoreLoaded(); ${sc.open}; })()`,
    );
    await page.locator(sc.modal).first().waitFor({ state: 'visible', timeout: 10_000 });
    await page.evaluate(async () => {
      await document.fonts.ready;
    });
    await page.waitForTimeout(600);
    add(await page.evaluate(contrastProbe, { viewportOnly: false, rootSelector: sc.modal }));

    return found;
  }

  add(await page.evaluate(contrastProbe, { viewportOnly: true }));

  if (!sc.scroll) {
    return found;
  }

  let lastY = -1;
  const steps = sc.name === 'guide' ? maxSteps : Math.min(maxSteps, 80);

  for (let step = 0; step < steps; step++) {
    await settle(page);

    if (await completeVisible(page)) {
      await settle(page);
      add(await page.evaluate(contrastProbe, { viewportOnly: true }));
    } else {
      add(await page.evaluate(contrastProbe, { viewportOnly: true }));
    }

    const y = await page.evaluate(() => {
      window.scrollBy(0, Math.round(window.innerHeight * 0.9));

      return window.scrollY;
    });

    if (y === lastY) {
      break;
    }

    lastY = y;

    if (step && step % 50 === 0) {
      console.log(`    … ${sc.name} step ${step} (y=${y})`);
    }
  }

  return found;
}

if (!scenarios.length) {
  throw new Error('No matching contrast scenarios');
}
const { base, server } = await startServer();

console.log(`Auditing ${scenarios.length} scenarios × ${themes.join('+')} @ ${base}`);

const browser = await chromium.launch({ headless: true });
const all = new Map<string, ContrastIssue & { theme: string; where: Set<string> }>();

try {
  for (const theme of themes) {
    const context = await browser.newContext({
      viewport: { width: 1280, height: 900 },
      colorScheme: theme,
    });

    await context.addInitScript((t) => {
      try {
        localStorage.setItem('bb2_guide_theme', t);
      } catch {
        /* Ignore */
      }
    }, theme);
    const page = await context.newPage();
    const pageErrors: Array<Error> = [];
    page.on('pageerror', (error) => pageErrors.push(error));

    for (const sc of scenarios) {
      const t0 = Date.now();
      const issues = await auditScenario(page, base, sc);

      if (pageErrors.length) {
        throw new AggregateError(pageErrors, 'Page error during ' + sc.name);
      }
      for (const is of issues) {
        const key = `${theme} ${is.sig}`;
        const prev = all.get(key);

        if (prev) {
          prev.where.add(sc.name);
        } else {
          all.set(key, { ...is, theme, where: new Set([sc.name]) });
        }
      }

      console.log(
        `[${theme}] ${sc.name.padEnd(28)} ${String(new Set(issues.map((i) => i.sig)).size).padStart(4)} issues  ${((Date.now() - t0) / 1000).toFixed(1)}s`,
      );
    }

    await context.close();
  }
} finally {
  await browser.close().catch(() => {});
  await server?.close();
}

const findings = [...all.values()].sort((a, b) => a.ratio - b.ratio);

mkdirSync(REPORT_DIR, { recursive: true });

writeFileSync(
  resolve(REPORT_DIR, 'contrast-audit.json'),
  JSON.stringify(
    findings.map((f) => ({ ...f, where: [...f.where] })),
    null,
    2,
  ),
);

const md = [
  `# Contrast audit  -  ${findings.length} findings`,
  '',
  '| ratio | min | theme | kind | fg on bg | element | sample | where |',
  '|---:|---:|---|---|---|---|---|---|',
  ...findings.map(
    (f) =>
      `| ${f.ratio} | ${f.min} | ${f.theme} | ${f.kind} | \`${f.fg}\` on \`${f.bg}\` | \`${(f.sig.split(' | ')[0] ?? f.sig).replace(/^\w+ /, '')}\` | ${f.sample.replaceAll('|', String.raw`\|`)} | ${[...f.where].slice(0, 3).join(', ')} |`,
  ),
].join('\n');

writeFileSync(resolve(REPORT_DIR, 'contrast-audit.md'), `${md}\n`);

const keys = findings.map((f) => `${f.theme} ${f.sig}`);

if (flag('--update-baseline')) {
  writeFileSync(BASELINE, `${JSON.stringify(keys.sort(), null, 2)}\n`);
  console.log(`\nBaseline updated with ${keys.length} accepted findings → ${BASELINE}`);
  process.exit(0);
}

const baseline = new Set<string>(existsSync(BASELINE) ? JSON.parse(readFileSync(BASELINE, 'utf8')) : []);
const fresh = findings.filter((f) => !baseline.has(`${f.theme} ${f.sig}`));

console.log(`\n${findings.length} findings (${fresh.length} new vs baseline). Report: web/reports/contrast-audit.md`);

for (const f of fresh.slice(0, 40)) {
  console.log(`  ${String(f.ratio).padStart(5)} < ${f.min}  [${f.theme}] ${f.sig}  “${f.sample}”`);
}

process.exit(fresh.length > 0 ? 1 : 0);
