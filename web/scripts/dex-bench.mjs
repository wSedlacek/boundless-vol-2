import assert from 'node:assert/strict';
import { chromium, webkit } from 'playwright-core';
import { preview } from 'vite-plus';

if (process.env.CI) throw new Error('Pokédex benchmarks are local only');
const server = await preview({ preview: { host: '127.0.0.1', port: 0 } });
try {
  for (const [engine, width] of [
    [chromium, 1280],
    [webkit, 390],
  ]) {
    const browser = await engine.launch();
    try {
      const page = await browser.newPage({ baseURL: server.resolvedUrls.local[0], viewport: { width, height: 850 } });
      page.setDefaultTimeout(8000);
      await page.goto('/dex');
      await page.locator('.dex-card').first().waitFor();
      await page.waitForTimeout(600);
      const result = await page.evaluate(async () => {
        const grid = document.getElementById('dex-grid');
        const end = grid.nextElementSibling;
        const rect = end.getBoundingClientRect.bind(end);
        let reads = 0;
        end.getBoundingClientRect = () => {
          reads++;
          return rect();
        };
        const next = () => new Promise(requestAnimationFrame);
        const initial = grid.childElementCount;
        const gaps = [];
        let last = await next();
        for (let i = 1; i <= 60; i++) {
          window.scrollTo(0, i * 6);
          const now = await next();
          gaps.push(now - last);
          last = now;
        }
        const before = grid.childElementCount;
        const start = performance.now();
        end.scrollIntoView();
        while (grid.childElementCount === before && performance.now() - start < 3000) await next();
        return {
          initial,
          before,
          after: grid.childElementCount,
          reads,
          p95FrameMs: Math.round(gaps.sort((a, b) => a - b)[56]),
          appendMs: Math.round(performance.now() - start),
        };
      });
      console.log(engine.name(), result);
      assert.equal(result.before, result.initial);
      assert.ok(result.after > result.before);
    } finally {
      await browser.close();
    }
  }
} finally {
  await server.close();
}
