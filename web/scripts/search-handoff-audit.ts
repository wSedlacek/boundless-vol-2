// Run locally after building the guide with bun scripts/search-handoff-audit.ts.
import assert from 'node:assert/strict';
import { chromium, webkit } from 'playwright-core';
import { withBrowser, withPreviewServer } from './lib/preview-browser.ts';

await withPreviewServer(async (baseURL) => {
  for (const engine of [chromium, webkit]) {
    await withBrowser(
      async (browser) => {
        for (const width of [1280, 390]) {
          const page = await browser.newPage({
            serviceWorkers: 'block',
            viewport: { width, height: 880 },
            hasTouch: width < 720,
          });
          page.setDefaultTimeout(6000);
          const errors: string[] = [];
          page.on('pageerror', (error) => errors.push(error.message));
          const gate = Promise.withResolvers<void>();
          await page.route(/\/data\/dex\.[\da-f]+\.json/u, async (route) => {
            await gate.promise;
            await route.continue();
          });
          await page.goto(baseURL, { waitUntil: 'domcontentloaded' });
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
          const stable = await result.evaluate(async (row: HTMLElement) => {
            const guide = document.querySelector<HTMLDialogElement>('#guide-modal');
            const initialBackdrop = document.querySelector('.us-backdrop');
            if (!guide || !initialBackdrop) {
              return false;
            }
            const initial = getComputedStyle(initialBackdrop);
            const tint = initial.backgroundColor;
            const blur = initial.backdropFilter;
            const y = scrollY;
            row.click();
            const deadline = performance.now() + 4000;
            do {
              await new Promise<number>(requestAnimationFrame);
              const overlay = document.querySelector('.us-backdrop');
              const from = overlay && getComputedStyle(overlay);
              const to = getComputedStyle(guide, '::backdrop');
              const target = guide.open && to.opacity !== '0';
              const source = Boolean(from && from.visibility !== 'hidden' && from.opacity !== '0');
              const visible = target ? to : from;
              if (
                source === target ||
                !visible ||
                visible.opacity !== '1' ||
                visible.backgroundColor !== tint ||
                visible.backdropFilter !== blur ||
                scrollY !== y
              ) {
                return false;
              }
              if (target && !overlay && !document.querySelector('.us-modal')) {
                return true;
              }
            } while (performance.now() < deadline);
            return false;
          });
          assert.deepEqual(errors, []);
          assert.ok(stable, 'Expected a single uninterrupted backdrop until trainer details open');
          console.log(engine.name(), width, 'search handoff and cancellation passed');
          await page.close();
        }
      },
      { engine },
    );
  }
});
