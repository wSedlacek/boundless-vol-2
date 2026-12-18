import { chromium, webkit } from 'playwright-core';
import { preview } from 'vite-plus';

if (process.env.CI) throw new Error('Map benchmarks are local only');
const server = await preview({ preview: { host: '127.0.0.1', port: 0 } });
try {
  for (const [engine, width] of [
    [chromium, 1280],
    [webkit, 390],
  ]) {
    const browser = await engine.launch();
    try {
      const page = await browser.newPage({ baseURL: server.resolvedUrls.local[0], viewport: { width, height: 950 } });
      page.setDefaultTimeout(10_000);
      await page.goto('/');
      await page.waitForFunction(() => typeof window.openWorldMapModal === 'function');
      await page.evaluate(() => window.openWorldMapModal('unova'));
      const root = page.locator('.wm-modal:visible');
      await root.locator('.wm-sel-blink').waitFor();
      await root.locator('.wm-dr-scroll[aria-busy=false]').waitFor({ state: 'attached' });
      await page.waitForTimeout(500);
      const runs = [];
      for (let i = 0; i < 12; i++) {
        const target = i % 2 ? 'Unova' : 'Johto';
        const button = root.locator('.wm-reg-btn').filter({ hasText: target });
        await button.evaluate((tab, name) => {
          window.mapSample = new Promise((resolve, reject) => {
            tab.addEventListener(
              'pointerdown',
              (event) => {
                const start = event.timeStamp;
                const panel = tab.closest('.wm-modal');
                const old = panel.querySelector('img.wm-map-bg');
                let map;
                let details;
                let previous = start;
                let gap = 0;
                let blank = 0;
                function sample() {
                  const now = performance.now();
                  const elapsed = now - start;
                  gap = Math.max(gap, now - previous);
                  previous = now;
                  const art = panel.querySelector('img.wm-map-bg');
                  if (!art?.naturalWidth) blank++;
                  if (
                    art !== old &&
                    art?.naturalWidth &&
                    panel.querySelector('.wm-svg')?.ariaLabel?.startsWith(name) &&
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
          });
        }, target);
        await button.click();
        runs.push(await page.evaluate(() => window.mapSample));
      }
      const warm = runs.slice(2);
      const percentile = (p) =>
        Object.fromEntries(
          Object.keys(runs[0]).map((key) => [
            key,
            Number(
              warm
                .map((row) => row[key])
                .sort((a, b) => a - b)
                .at(Math.ceil(warm.length * p) - 1)
                .toFixed(1),
            ),
          ]),
        );
      console.log(engine.name(), width, { first: runs.slice(0, 2), median: percentile(0.5), p95: percentile(0.95) });
    } finally {
      await browser.close();
    }
  }
} finally {
  await server.close();
}
