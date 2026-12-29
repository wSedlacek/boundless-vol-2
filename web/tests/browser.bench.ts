import { test } from 'vitest';
import { withPage, withPreviewBrowser } from '../scripts/lib/preview-browser.ts';

// Run separately from CPU measurements. The built app, browser scheduling and
// Playwright round trips all contribute to these user interaction timings.
test('production interactions', { timeout: 120_000 }, async ({ bench }) => {
  await withPreviewBrowser(async (browser, baseURL) => {
    for (const width of [390, 1440]) {
      const run = async (label: string, fn: () => Promise<void>) => {
        const result = await bench(width + 'px / ' + label, fn).run({
          time: 1200,
          iterations: 5,
          warmupTime: 250,
          warmupIterations: 1,
        });
        process.stdout.write(result.name + ' | ' + (result.latency.mean * 1000).toFixed(3) + ' us\n');
      };
      await withPage(
        browser,
        async (page) => {
          page.setDefaultTimeout(6000);
          await page.route('**/*', (route) =>
            route.request().url().startsWith(baseURL) ? route.continue() : route.abort(),
          );
          await run('load guide', async () => {
            await page.goto('/', { waitUntil: 'domcontentloaded' });
            await page.locator('#tb-zone-index-btn').waitFor({ state: 'attached' });
            await page.waitForFunction(
              () => 'setGuideView' in window && document.querySelector('.cover')?.getBoundingClientRect().height,
            );
            await page.evaluate(async () => {
              await document.fonts.ready;
            });
          });
          await run('scroll 12 frames', async () => {
            await page.evaluate(async () => {
              for (let i = 1; i <= 12; i++) {
                window.scrollTo({ top: Math.min(i, 12 - i) * 360, behavior: 'instant' });
                await new Promise(requestAnimationFrame);
                if (i === 6 && window.scrollY < 500) {
                  throw new Error('Guide did not scroll');
                }
              }
            });
          });
          await page.locator('.tb-search-btn:visible').first().click();
          const input = page.locator('.us-input');
          await input.waitFor();
          await run('search results round trip', async () => {
            for (const q of ['eevee', 'lucario']) {
              await input.fill(q);
              await page
                .locator('.us-row')
                .filter({ hasText: new RegExp(q, 'i') })
                .first()
                .waitFor();
            }
          });
        },
        { baseURL, viewport: { width, height: 900 } },
      );
    }
  });
});
