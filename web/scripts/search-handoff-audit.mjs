// Run locally after building the guide with node scripts/search-handoff-audit.mjs.
import assert from 'node:assert/strict';
import { chromium, webkit } from 'playwright-core';
import { preview } from 'vite-plus';

const server = await preview({ preview: { host: '127.0.0.1', port: 0, open: false } });
try {
  for (const engine of [chromium, webkit]) {
    const browser = await engine.launch();
    try {
      for (const width of [1280, 390]) {
        const page = await browser.newPage({
          serviceWorkers: 'block',
          viewport: { width, height: 880 },
          hasTouch: width < 720,
        });
        page.setDefaultTimeout(6000);
        const errors = [];
        page.on('pageerror', (error) => errors.push(error.message));
        const gate = Promise.withResolvers();
        await page.route(/\/data\/dex\.[\da-f]+\.json/u, async (route) => {
          await gate.promise;
          await route.continue();
        });
        await page.goto(server.resolvedUrls.local[0], { waitUntil: 'domcontentloaded' });
        const search = page.locator('.tb-search-btn:visible').first();
        const input = page.locator('.us-input');
        const result = page
          .locator('.us-row')
          .filter({ hasText: /team plasma colress/iu })
          .first();
        await search.click();
        await input.fill('colress');
        await result.waitFor();
        await page.waitForTimeout(350);
        await result.click();
        await page.locator('.us-modal[aria-busy=true]').waitFor();
        await page.keyboard.press('Escape');
        await page.locator('.us-modal').waitFor({ state: 'detached' });
        gate.resolve();
        await page.waitForTimeout(500);
        assert.equal(await page.locator('#guide-modal[open]').count(), 0);
        await search.click();
        await input.fill('colress');
        await result.waitFor();
        await page.waitForTimeout(350);
        const stable = await result.evaluate(async (row) => {
          const guide = document.querySelector('#guide-modal');
          const glass = () => document.querySelector('.us-backdrop');
          const initial = getComputedStyle(glass());
          const tint = initial.backgroundColor;
          const blur = initial.backdropFilter;
          const y = scrollY;
          row.click();
          const deadline = performance.now() + 4000;
          do {
            await new Promise(requestAnimationFrame);
            const overlay = glass();
            const from = overlay && getComputedStyle(overlay);
            const to = getComputedStyle(guide, '::backdrop');
            const target = guide.open && to.opacity !== '0';
            const source = from && from.visibility !== 'hidden' && from.opacity !== '0';
            const visible = target ? to : from;
            if (
              Boolean(source) === Boolean(target) ||
              visible.opacity !== '1' ||
              visible.backgroundColor !== tint ||
              visible.backdropFilter !== blur ||
              scrollY !== y
            )
              return false;
            if (target && !overlay && !document.querySelector('.us-modal')) return true;
          } while (performance.now() < deadline);
          return false;
        });
        assert.deepEqual(errors, []);
        assert.ok(stable, 'Expected a single uninterrupted backdrop until trainer details open');
        console.log(engine.name(), width, 'search handoff and cancellation passed');
        await page.close();
      }
    } finally {
      await browser.close();
    }
  }
} finally {
  await server.close();
}
