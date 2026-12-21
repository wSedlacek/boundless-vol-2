import type { Browser, BrowserType } from 'playwright-core';
import { chromium, webkit } from 'playwright-core';
import { withBrowser, withPreviewServer } from './lib/preview-browser.ts';

if (process.env['CI']) {
  throw new Error('Modal benchmarks are local only');
}
const runs = Number(process.env['RUNS'] || 3);
const delay = Number(process.env['DATA_DELAY'] || 80);

type ModalCallArg =
  | string
  | number
  | null
  | { readonly lv: number; readonly zone: string; readonly kind?: string }
  | {
      readonly kind: string;
      readonly i: number;
      readonly lv: number;
      readonly mvs: readonly number[];
      readonly nick: string;
    };

type ModalFnName =
  | 'openDexModal'
  | 'openStaticEncounterModal'
  | 'openTradeMonFromEl'
  | 'openTrainerModal'
  | 'openItemModal'
  | 'openMoveModal'
  | 'openAbilityModal'
  | 'openTrackerModal'
  | 'openAtlasZoomByZid'
  | 'openInteriorMap'
  | 'openWorldMapModal'
  | 'openUniversalSearch'
  | 'shStep'
  | 'pfExportTrainerCardPng'
  | 'ucToggleSettings'
  | 'lsOpenQrScanner'
  | 'ucInspectProfile';

type ModalCall = readonly [ModalFnName, ...ModalCallArg[]];

interface EncounterSample {
  readonly title: string;
  readonly open: number;
  readonly close: number;
}

interface ModalSample {
  readonly first: number;
  readonly ready: number;
  readonly gap: number;
  readonly requests: string[];
}

// One clean context per interaction. DWELL=0 exercises clicks while startup requests are in flight.
const cases: Readonly<Record<string, ModalCall>> = {
  card: ['openDexModal', 1],
  pokemon: ['openDexModal', 705],
  scrolled: ['openDexModal', 705],
  static: ['openStaticEncounterModal', 646, { lv: 66, zone: 'Giant Chasm' }],
  gift: ['openStaticEncounterModal', 1, { lv: 5, kind: 'gift', zone: 'Aspertia City' }],
  trade: ['openTradeMonFromEl'],
  trainerPokemon: ['openDexModal', 0, '1237:0'],
  trainer: ['openTrainerModal', '1237'],
  item: ['openItemModal', 'potion'],
  move: ['openMoveModal', 33],
  ability: ['openAbilityModal', 'overgrow'],
  tracker: ['openTrackerModal'],
  atlas: ['openAtlasZoomByZid', 427, ''],
  interior: ['openInteriorMap', 58],
  world: ['openWorldMapModal', 'johto'],
  search: ['openUniversalSearch'],
  confirmation: ['shStep'],
  party: ['openDexModal', 1, '', null, { kind: 'party', i: 1, lv: 10, mvs: [33], nick: 'Sprout' }],
  share: ['pfExportTrainerCardPng'],
  settings: ['ucToggleSettings'],
  scanner: ['lsOpenQrScanner'],
  profile: ['ucInspectProfile', 'benchmark'],
};

// Bell Tower, as seen in the desktop guide. Time the settled frame, including
// transitions and scroll unlock, instead of stopping at the first nonzero opacity.
async function encounters(browser: Browser, baseURL: string): Promise<EncounterSample[]> {
  const page = await browser.newPage({
    baseURL,
    viewport: { width: 1280, height: 1613 },
    colorScheme: 'dark',
    serviceWorkers: 'block',
  });
  try {
    await page.goto('/guide/vol2/ch-13');
    await page.waitForFunction(
      () =>
        !document.documentElement.dataset['bootHash'] &&
        typeof (window as Window & { openDexModal?: unknown }).openDexModal === 'function',
    );
    const samples: EncounterSample[] = [];
    for (const id of [832, 196]) {
      const chip = page.locator(`#ch-13 .enc-chip[data-dex="${id}"]`).first();
      await chip.hover({ timeout: 8000 });
      await page.waitForTimeout(250);
      samples.push(
        await chip.evaluate(async (button: HTMLElement): Promise<EncounterSample> => {
          const dialog = document.querySelector<HTMLDialogElement>('#guide-modal');
          const shell = dialog?.querySelector<HTMLElement>('.gm-shell');
          if (!dialog || !shell) {
            throw new Error('Missing guide modal');
          }
          const startY = scrollY;
          const poll = {
            async until(done: () => boolean) {
              const start = performance.now();
              do {
                await new Promise<number>(requestAnimationFrame);
                if (done()) {
                  return;
                }
              } while (performance.now() - start < 5000);
              throw new Error('Encounter dialog did not settle');
            },
          };
          const start = performance.now();
          button.click();
          await poll.until(() => {
            if (!dialog.open || !shell.querySelector('#dex-hero-spr-btn')) {
              return false;
            }
            const image = shell.querySelector<HTMLImageElement>('#dex-hero-spr-img');
            if (image && image.naturalWidth <= 1 && !shell.querySelector('#dex-hero-spr-cvs:not([hidden])')) {
              return false;
            }
            return (
              getComputedStyle(shell).opacity === '1' &&
              ![shell, dialog].some((el) => el.getAnimations().some((a) => a.playState === 'running'))
            );
          });
          const open = performance.now() - start;
          const title = dialog.querySelector('#gm-title')?.textContent ?? '';
          await new Promise<void>((resolve) => {
            setTimeout(resolve, 300);
          });
          const exit = performance.now();
          const closeBtn = dialog.querySelector<HTMLElement>('.gm-close');
          if (!closeBtn) {
            throw new Error('Missing guide modal close button');
          }
          closeBtn.click();
          await poll.until(() => !dialog.open && !document.documentElement.classList.contains('modal-open'));
          if (Math.abs(scrollY - startY) > 1) {
            throw new Error('Guide moved on close');
          }
          return { title, open, close: performance.now() - exit };
        }),
      );
    }
    // Exercise real keyboard and pointer dismissal outside the timed samples.
    const trigger = page.locator('#ch-13 .enc-chip[data-dex="832"]').first();
    const origin = trigger.locator('input.trk-cb').first();
    await origin.focus();
    await trigger.evaluate((el: HTMLElement) => {
      el.click();
    });
    const panel = page.locator('#guide-modal[open]');
    await panel.waitFor();
    // Virtual card mutations are ignored by the shortcut observer. The
    // visible dialog must still get its hint and update the original chip.
    const caught = panel.locator('input.trk-cb[data-kbd="D"]');
    await caught.waitFor({ state: 'attached', timeout: 3000 });
    const initial = await origin.isChecked();
    for (const expected of [!initial, initial]) {
      await page.keyboard.press('d');
      if ((await caught.isChecked()) !== expected || (await origin.isChecked()) !== expected) {
        throw new Error('Encounter shortcut lost tracker synchronization');
      }
    }
    for (const key of ['Shift+Tab', 'Tab', 'Control+k']) {
      await page.keyboard.press(key);
      if (
        !(await panel.evaluate((el) => el.contains(document.activeElement) && !document.querySelector('.us-backdrop')))
      ) {
        throw new Error('Focus escaped encounter on ' + key);
      }
    }
    await page.keyboard.press('Escape');
    await panel.waitFor({ state: 'hidden' });
    if (!(await origin.evaluate((el) => el === document.activeElement))) {
      throw new Error('Encounter focus was lost');
    }
    await trigger.click();
    await panel.waitFor();
    await page.mouse.click(6, 6);
    await panel.waitFor({ state: 'hidden' });
    return samples;
  } finally {
    await page.close();
  }
}

async function measure(
  browser: Browser,
  width: number,
  name: string,
  call: ModalCall,
  baseURL: string,
): Promise<ModalSample> {
  const page = await browser.newPage({ baseURL, viewport: { width, height: 900 }, serviceWorkers: 'block' });
  try {
    page.setDefaultTimeout(8000);
    if (delay) {
      await page.route(/\/(data|extras)\//, async (route) => {
        await new Promise<void>((resolve) => {
          setTimeout(resolve, delay);
        });
        await route.continue();
      });
    }
    const dex = name === 'card' || name === 'pokemon' || name === 'scrolled';
    const tools = ['share', 'settings', 'scanner', 'profile'].includes(name);
    if (tools) {
      // Never request access to a real camera or external service.
      await page.addInitScript(() => Object.defineProperty(navigator, 'mediaDevices', { value: undefined }));
      await page.route('**/*', async (route) => {
        const url = new URL(route.request().url());
        if (url.origin === new URL(baseURL).origin) {
          return route.fallback();
        }
        if (url.pathname === '/api/v1/profile/benchmark') {
          await new Promise<void>((resolve) => {
            setTimeout(resolve, delay);
          });
          return route.fulfill({
            json: { id: 'benchmark', profile: { trainerName: 'Benchmark', team: [{ species: 1, level: 5 }] } },
            headers: { 'access-control-allow-origin': '*' },
          });
        }
        return route.abort();
      });
    }
    await page.goto(tools ? '/tools/sync' : name === 'confirmation' ? '/tools/shiny' : dex ? '/dex' : '/', {
      waitUntil: 'domcontentloaded',
    });
    await page.waitForFunction(
      (fn: ModalFnName) =>
        typeof (window as Window & Partial<Record<ModalFnName, (...params: (ModalCallArg | HTMLElement)[]) => void>>)[
          fn
        ] === 'function',
      call[0],
    );
    if (name === 'confirmation') {
      await page.locator('.sh-big-btn').click();
    }
    if (dex) {
      await page.locator('.dex-card [aria-haspopup="dialog"]').first().waitFor();
    }
    if (name === 'scrolled') {
      await page.waitForFunction(
        () => {
          const button = document.querySelector('.dex-card [aria-label*="Keldeo (Resolute Form)"]');
          if (!button) {
            window.scrollTo(0, document.documentElement.scrollHeight);
            return false;
          }
          button.scrollIntoView({ block: 'center' });
          return true;
        },
        undefined,
        { timeout: 30_000 },
      );
    }
    await page.waitForTimeout(Number(process.env['DWELL'] || 500));
    return await page.evaluate(
      async ({ caseName, caseCall }: { caseName: string; caseCall: ModalCall }): Promise<ModalSample> =>
        new Promise<ModalSample>((resolve, reject) => {
          const panelMap: Readonly<Record<string, string>> = {
            atlas: '#atlas-modal[open] .atlas-modal-inner',
            interior: '#atlas-modal[open] .atlas-modal-inner',
            world: '.wm-modal',
            search: '.us-modal',
            confirmation: '[role=alertdialog]',
            share: '#pf-share-modal[open] .qr-modal-card',
            settings: '#uc-cfg-modal[open] .qr-modal-card',
            scanner: '#ls-qr-modal[open] .qr-modal-card',
            profile: '#uc-profile-modal[open] .qr-modal-card',
          };
          const selectorMap: Readonly<Record<string, string>> = {
            share: '#pf-share-body button',
            settings: '#uc-synckey-input',
            scanner: '#ls-qr-video',
            profile: '#uc-pm-body .pf-kpi',
            confirmation: '[data-slot=alert-dialog-cancel]',
            world: '.wm-body:not([inert]) .wm-sel-blink',
            search: '#guide-results[aria-busy=false]',
            atlas: 'img.atlas-img',
            interior: 'img.atlas-img',
            move: '.gm-mon-tile',
            ability: '.gm-mon-tile',
            trainer: '.trm-card',
            item: '.gm-item-hero',
            tracker: '#gm-body > *',
          };
          const panel = panelMap[caseName] || '#guide-modal[open] .gm-shell';
          const start = performance.now();
          let first: number | undefined;
          let ready: number | undefined;
          let previous = start;
          let gap = 0;
          function sample() {
            const now = performance.now();
            gap = Math.max(gap, now - previous);
            previous = now;
            const el = document.querySelector(panel);
            if (
              el?.getBoundingClientRect().width &&
              el.checkVisibility({ opacityProperty: true, visibilityProperty: true })
            ) {
              first ??= now - start;
              const image = el.querySelector<HTMLImageElement>('#dex-hero-spr-img, img.atlas-img, img.wm-map-bg');
              const loaded = !image || image.naturalWidth > 1 || el.querySelector('#dex-hero-spr-cvs:not([hidden])');
              const selector = selectorMap[caseName] || '#dex-hero-spr-btn';
              const content =
                el.querySelector(selector) &&
                (caseName !== 'world' || el.querySelector('.wm-dr-scroll[aria-busy=false]'));
              if (loaded && content) {
                if (ready !== undefined) {
                  const requests = performance.getEntriesByType('resource').flatMap((r) => {
                    if (r.startTime < start || !/\/(data|extras)\//.test(r.name)) {
                      return [];
                    }
                    const base = r.name.split('/').pop()?.split('.')[0];
                    return base ? [base] : [];
                  });
                  resolve({ first: first ?? 0, ready, gap, requests });
                  return;
                }
                ready = now - start;
              }
            }
            if (now - start > 5000) {
              reject(new Error(caseName + ' timed out ' + (el?.textContent?.slice(0, 55) ?? '')));
              return;
            }
            requestAnimationFrame(sample);
          }
          requestAnimationFrame(sample);
          const [fn, ...args] = caseCall;
          const win = window as Window &
            Partial<Record<ModalFnName, (...params: (ModalCallArg | HTMLElement)[]) => void>>;
          if (caseName === 'confirmation') {
            document.querySelector<HTMLElement>('.sh-reset-btn')?.click();
          } else if (caseName === 'scrolled') {
            document.querySelector<HTMLElement>('.dex-card [aria-label*="Keldeo (Resolute Form)"]')?.click();
          } else if (caseName === 'card') {
            document.querySelector<HTMLElement>('.dex-card [aria-haspopup="dialog"]')?.click();
          } else if (caseName === 'trade') {
            const link = document.createElement('button');
            Object.assign(link.dataset, { dex: '1', tradeLv: '10' });
            win[fn]?.(link);
          } else {
            win[fn]?.(...args);
          }
        }),
      { caseName: name, caseCall: call },
    );
  } finally {
    await page.close();
  }
}

if (!Number.isInteger(runs) || runs < 1 || !Number.isFinite(delay) || delay < 0) {
  throw new Error('Invalid RUNS or DATA_DELAY');
}
for (const name of process.argv.slice(2)) {
  if (name !== 'encounters' && !Object.hasOwn(cases, name)) {
    throw new Error('Unknown modal ' + name);
  }
}
if (process.argv.includes('encounters')) {
  console.log('Bell Tower median milliseconds to settled open and close', { runs });
}
if (process.argv.length === 2 || process.argv.slice(2).some((name) => name !== 'encounters')) {
  console.log('Median milliseconds to first visible frame, content ready and largest frame gap', { runs, delay });
}
const engines: ReadonlyArray<readonly [BrowserType, number]> = [
  [chromium, 1280],
  [webkit, 390],
];
await withPreviewServer(
  async (baseURL) => {
    for (const [engine, width] of engines) {
      if (process.env['ENGINE'] && process.env['ENGINE'] !== engine.name()) {
        continue;
      }
      await withBrowser(
        async (browser) => {
          if (process.argv.slice(2).includes('encounters')) {
            const samples: EncounterSample[][] = [];
            for (let i = 0; i < runs; i++) {
              samples.push(await encounters(browser, baseURL));
            }
            const firstRun = samples[0] ?? [];
            for (const [index, { title }] of firstRun.entries()) {
              const median = (key: 'open' | 'close') => {
                const sorted = samples.map((pair) => pair[index]?.[key] ?? 0).sort((a, b) => a - b);
                return Math.round(10 * (sorted[Math.floor(runs / 2)] ?? 0)) / 10;
              };
              console.log(engine.name(), title, { open: median('open'), close: median('close') });
            }
          }
          for (const [name, call] of Object.entries(cases)) {
            if (process.argv.length > 2 && !process.argv.slice(2).includes(name)) {
              continue;
            }
            const samples: ModalSample[] = [];
            try {
              for (let i = 0; i < runs; i++) {
                samples.push(await measure(browser, width, name, call, baseURL));
              }
              const median = (k: 'first' | 'ready' | 'gap') => {
                const sorted = samples.map((s) => s[k]).sort((a, b) => a - b);
                return Math.round(sorted[Math.floor(runs / 2)] ?? 0);
              };
              console.log(
                engine.name(),
                name,
                JSON.stringify({
                  first: median('first'),
                  ready: median('ready'),
                  gap: median('gap'),
                  slowestReady: Math.round(Math.max(...samples.map((sample) => sample.ready))),
                  requests: samples[0]?.requests ?? [],
                }),
              );
            } catch (error) {
              const detail =
                typeof error === 'object' && error !== null && 'message' in error
                  ? String(error.message)
                  : String(error);
              console.error(name, detail);
              process.exitCode = 1;
            }
          }
        },
        { engine },
      );
    }
  },
  { build: { outDir: process.env['BENCH_DIST'] || 'dist' } },
);
