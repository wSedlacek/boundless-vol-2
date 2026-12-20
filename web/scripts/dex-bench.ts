import assert from 'node:assert/strict';
import type { BrowserType } from 'playwright-core';
import { chromium, webkit } from 'playwright-core';
import { withBrowser, withPreviewServer } from './lib/preview-browser.ts';

if (process.env['CI']) {
  throw new Error('Pokédex benchmarks are local only');
}
const targets: ReadonlyArray<readonly [BrowserType, number]> = [
  [chromium, 1280],
  [webkit, 390],
];
await withPreviewServer(async (baseURL) => {
  for (const [engine, width] of targets) {
    await withBrowser(
      async (browser) => {
        const page = await browser.newPage({ baseURL, viewport: { width, height: 850 } });
        page.setDefaultTimeout(8000);
        await page.goto('/dex');
        await page.locator('.dex-card').first().waitFor();
        await page.waitForTimeout(600);
        const result = await page.evaluate(async () => {
          const grid = document.getElementById('dex-grid');
          const end = grid?.nextElementSibling;
          if (!grid || !end) {
            throw new Error('Missing dex grid or sentinel');
          }
          const rect = end.getBoundingClientRect.bind(end);
          let reads = 0;
          end.getBoundingClientRect = () => {
            reads++;
            return rect();
          };
          const initial = grid.childElementCount;
          const gaps: number[] = [];
          let last = await new Promise<number>(requestAnimationFrame);
          for (let i = 1; i <= 60; i++) {
            window.scrollTo(0, i * 6);
            const now = await new Promise<number>(requestAnimationFrame);
            gaps.push(now - last);
            last = now;
          }
          const before = grid.childElementCount;
          const start = performance.now();
          end.scrollIntoView();
          while (grid.childElementCount === before && performance.now() - start < 3000) {
            await new Promise<number>(requestAnimationFrame);
          }
          return {
            initial,
            before,
            after: grid.childElementCount,
            reads,
            p95FrameMs: Math.round(gaps.sort((a, b) => a - b)[56] ?? 0),
            appendMs: Math.round(performance.now() - start),
          };
        });
        console.log(engine.name(), result);
        assert.equal(result.before, result.initial);
        assert.ok(result.after > result.before);
      },
      { engine },
    );
  }
});
