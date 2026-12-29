// Local production benchmark. Hold detail responses to simulate network latency.
import { setTimeout as delay } from 'node:timers/promises';
import { withPreviewBrowser } from './lib/preview-browser.ts';

await withPreviewBrowser(async (browser, baseURL) => {
  for (const query of ['colress', 'eevee']) {
    const times: number[] = [];
    for (let i = 0; i < 5; i++) {
      const page = await browser.newPage({ serviceWorkers: 'block' });
      page.setDefaultTimeout(7000);
      await page.route(/\/data\/(dex|tr_mons)\.[\da-f]+\.json/u, async (route) => {
        await delay(180);
        await route.continue();
      });
      await page.goto(baseURL, { waitUntil: 'domcontentloaded' });
      await page.locator('.tb-search-btn:visible').first().click();
      await page.locator('.us-input').fill(query);
      const result = page
        .locator('.us-row [role="option"]')
        .filter({ hasText: new RegExp(query, 'iu') })
        .first();
      await result.waitFor();
      await page.waitForTimeout(500);
      times.push(
        await result.evaluate(async (row: HTMLElement) => {
          const start = performance.now();
          row.click();
          for (;;) {
            const shell = document.querySelector('#guide-modal[open][data-present] .gm-shell');
            if (shell && Number(getComputedStyle(shell).opacity) >= 0.9) {
              break;
            }
            if (performance.now() - start > 5000) {
              throw new Error('Detail did not appear');
            }
            await new Promise<number>(requestAnimationFrame);
          }
          return Math.round(performance.now() - start);
        }),
      );
      await page.close();
    }
    console.log(query, times, 'median ms', times.toSorted((a, b) => a - b)[2]);
  }
});
