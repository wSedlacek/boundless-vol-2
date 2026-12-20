import type { BrowserType } from 'playwright-core';
import { chromium, webkit } from 'playwright-core';
import { withBrowser, withPreviewServer } from './lib/preview-browser.ts';

if (process.env['CI']) {
  throw new Error('Map benchmarks are local only');
}

interface MapSample {
  readonly map: number;
  readonly details: number;
  readonly gap: number;
  readonly blank: number;
}

const targets: ReadonlyArray<readonly [BrowserType, number]> = [
  [chromium, 1280],
  [webkit, 390],
];

await withPreviewServer(async (baseURL) => {
  for (const [engine, width] of targets) {
    await withBrowser(
      async (browser) => {
        const page = await browser.newPage({ baseURL, viewport: { width, height: 950 } });
        page.setDefaultTimeout(10_000);
        await page.goto('/');
        await page.waitForFunction(
          () => typeof (window as Window & { openWorldMapModal?: unknown }).openWorldMapModal === 'function',
        );
        await page.evaluate(() => {
          const w = window as Window & { openWorldMapModal?: (region: string) => void };
          w.openWorldMapModal?.('unova');
        });
        const root = page.locator('.wm-modal:visible');
        await root.locator('.wm-sel-blink').waitFor();
        await root.locator('.wm-dr-scroll[aria-busy=false]').waitFor({ state: 'attached' });
        await page.waitForTimeout(500);
        const runs: MapSample[] = [];
        for (let i = 0; i < 12; i++) {
          const target = i % 2 ? 'Unova' : 'Johto';
          const button = root.locator('.wm-reg-btn').filter({ hasText: target });
          await button.evaluate((tab, name: string) => {
            (window as Window & { mapSample?: Promise<MapSample> }).mapSample = new Promise<MapSample>(
              (resolve, reject) => {
                tab.addEventListener(
                  'pointerdown',
                  (event) => {
                    const start = event.timeStamp;
                    const panel = tab.closest('.wm-modal');
                    if (!panel) {
                      reject(new Error('Missing world map modal'));
                      return;
                    }
                    const old = panel.querySelector('img.wm-map-bg');
                    let map: number | undefined;
                    let details: number | undefined;
                    let previous = start;
                    let gap = 0;
                    let blank = 0;
                    function sample() {
                      const now = performance.now();
                      const elapsed = now - start;
                      gap = Math.max(gap, now - previous);
                      previous = now;
                      const art = panel?.querySelector<HTMLImageElement>('img.wm-map-bg');
                      if (!art?.naturalWidth) {
                        blank++;
                      }
                      if (
                        art !== old &&
                        art?.naturalWidth &&
                        panel?.querySelector('.wm-svg')?.ariaLabel?.startsWith(name) &&
                        panel.querySelector('.wm-sel-blink')
                      ) {
                        map ??= elapsed;
                        if (panel.querySelector('.wm-dr-scroll[aria-busy=false]')) {
                          details ??= elapsed;
                          if (elapsed > details) {
                            resolve({ map, details, gap, blank });
                            return;
                          }
                        }
                      }
                      if (elapsed > 5000) {
                        reject(new Error('Map switch stalled: ' + name));
                        return;
                      }
                      requestAnimationFrame(sample);
                    }
                    requestAnimationFrame(sample);
                  },
                  { once: true, capture: true },
                );
              },
            );
          }, target);
          await button.click();
          const result = await page.evaluate(async () => {
            const pending = (window as Window & { mapSample?: Promise<MapSample> }).mapSample;
            if (!pending) {
              throw new Error('Missing mapSample');
            }
            return pending;
          });
          runs.push(result);
        }
        const warm = runs.slice(2);
        const keys = ['map', 'details', 'gap', 'blank'] as const;
        const percentile = (p: number) =>
          Object.fromEntries(
            keys.map((key) => {
              const sorted = warm.map((row) => row[key]).sort((a, b) => a - b);
              const val = sorted.at(Math.ceil(warm.length * p) - 1) ?? 0;
              return [key, Number(val.toFixed(1))];
            }),
          );
        console.log(engine.name(), width, { first: runs.slice(0, 2), median: percentile(0.5), p95: percentile(0.95) });
      },
      { engine },
    );
  }
});
