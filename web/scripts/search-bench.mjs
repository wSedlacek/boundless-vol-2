// Local production benchmark. Hold detail responses to simulate network latency.
import { chromium } from 'playwright-core';
import { preview } from 'vite-plus';
import { setTimeout as delay } from 'node:timers/promises';

const server = await preview({ preview: { host: '127.0.0.1', port: 0, open: false } });
const browser = await chromium.launch();
try {
  for (const query of ['colress', 'eevee']) {
    const times = [];
    for (let i = 0; i < 5; i++) {
      const page = await browser.newPage({ serviceWorkers: 'block' });
      page.setDefaultTimeout(7000);
      await page.route(/\/data\/(dex|tr_mons)\.[\da-f]+\.json/u, async (route) => {
        await delay(180);
        await route.continue();
      });
      await page.goto(server.resolvedUrls.local[0], { waitUntil: 'domcontentloaded' });
      await page.locator('.tb-search-btn:visible').first().click();
      await page.locator('.us-input').fill(query);
      const result = page
        .locator('.us-row')
        .filter({ hasText: new RegExp(query, 'iu') })
        .first();
      await result.waitFor();
      await page.waitForTimeout(500);
      times.push(
        await result.evaluate(async (row) => {
          const start = performance.now();
          row.click();
          while (
            !document.querySelector('#guide-modal[open][data-present] .gm-shell') ||
            Number(getComputedStyle(document.querySelector('.gm-shell')).opacity) < 0.9
          ) {
            if (performance.now() - start > 5000) throw new Error('Detail did not appear');
            await new Promise(requestAnimationFrame);
          }
          return Math.round(performance.now() - start);
        }),
      );
      await page.close();
    }
    console.log(query, times, 'median ms', times.toSorted((a, b) => a - b)[2]);
  }
} finally {
  await browser.close();
  await server.close();
}
