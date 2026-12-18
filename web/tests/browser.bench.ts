import { chromium } from 'playwright-core';
import { test } from 'vitest';
import { preview } from 'vite-plus';

// Run separately from CPU measurements. The built app, browser scheduling and
// Playwright round trips all contribute to these user interaction timings.
test('production interactions', { timeout: 120_000 }, async ({ bench }) => {
  const server = await preview({ preview: { host: '127.0.0.1', port: 0, open: false } });
  try {
    const baseURL = server.resolvedUrls?.local[0];
    if (!baseURL) throw new Error('Preview did not publish a local URL');
    const browser = await chromium.launch();
    try {
      for (const width of [390, 1440]) {
        const page = await browser.newPage({ baseURL, viewport: { width, height: 900 }, serviceWorkers: 'block' });
        page.setDefaultTimeout(6000);
        await page.route('**/*', (route) =>
          route.request().url().startsWith(baseURL) ? route.continue() : route.abort(),
        );
        const run = async (label: string, fn: () => Promise<void>) => {
          const result = await bench(width + 'px / ' + label, fn).run({
            time: 1200,
            iterations: 5,
            warmupTime: 250,
            warmupIterations: 1,
          });
          process.stdout.write(result.name + ' | ' + (result.latency.mean * 1000).toFixed(3) + ' us\n');
        };
        await run('load guide', async () => {
          await page.goto('/', { waitUntil: 'domcontentloaded' });
          await page.locator('#journey-fill').waitFor({ state: 'attached' });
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
              if (i === 6 && window.scrollY < 500) throw new Error('Guide did not scroll');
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
        await page.close();
      }
    } finally {
      await browser.close();
    }
  } finally {
    await server.close();
  }
});
