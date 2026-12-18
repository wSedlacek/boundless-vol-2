// Measure callback delivery and live DOM coverage separately from the video
// benchmark. The recorder samples at 25 Hz, too slowly to measure 120 Hz.
import { chromium, webkit } from 'playwright-core';
import { preview } from 'vite-plus';

if (process.env.CI) throw new Error('Guide traversal is a local benchmark');
const server = await preview({ preview: { host: '127.0.0.1', port: 0, open: false } });
try {
  for (const engine of [webkit, chromium]) {
    const browser = await engine.launch();
    try {
      const page = await browser.newPage({ viewport: { width: 1280, height: 1100 }, serviceWorkers: 'block' });
      const errors = [];
      page.on('pageerror', (error) => errors.push(error.message));
      await page.goto(server.resolvedUrls.local[0]);
      await page.waitForFunction(() => typeof window.hydrateSection === 'function');
      if (await page.locator('#view-guide[data-milestone]').count()) {
        await page.locator('.j-step[data-sec="ch-10"]').click();
        await page.waitForSelector('#ch-10:not(.lazy-sec)');
      }
      await page.waitForTimeout(1100);
      const stats = await page.evaluate(async () => {
        const max = () => document.scrollingElement.scrollHeight - innerHeight;
        let frames = 0;
        let incomplete = 0;
        let pendingMaps = 0;
        const start = performance.now();
        for (;;) {
          await new Promise(requestAnimationFrame);
          if (scrollY > 0) {
            frames++;
            let gap = false;
            let map = false;
            for (const el of document.querySelectorAll(
              '#view-guide .lazy-sec,#view-guide .vblock:not([data-vb-mounted]),#view-guide img[data-map]',
            )) {
              if (el instanceof HTMLImageElement && el.complete && el.naturalWidth) continue;
              const r = el.getBoundingClientRect();
              if (!r.width || !r.height || r.top >= innerHeight || r.bottom <= 130) continue;
              if (el instanceof HTMLImageElement) map = true;
              else gap = true;
            }
            if (gap) incomplete++;
            if (map) pendingMaps++;
          }
          const elapsed = performance.now() - start;
          scrollTo({ top: max() * Math.min(1, elapsed / 500), behavior: 'instant' });
          if (elapsed >= 500) break;
        }
        const elapsedMs = Math.round(performance.now() - start);
        await new Promise((resolve) => setTimeout(resolve, 500));
        return {
          elapsedMs,
          frames,
          incomplete,
          pendingMaps,
          pixels: max(),
          remaining: max() - scrollY,
          mounted: document.querySelectorAll('#view-guide .vblock[data-vb-mounted]').length,
        };
      });
      console.log(engine.name(), stats);
      if (errors.length) throw new Error(errors.join('\n'));
      if (
        !stats.frames ||
        stats.pixels < 100_000 ||
        stats.remaining > 100 ||
        stats.incomplete ||
        stats.pendingMaps ||
        stats.frames < 60
      )
        process.exitCode = 1;
    } finally {
      await browser.close();
    }
  }
} finally {
  await server.close();
}
