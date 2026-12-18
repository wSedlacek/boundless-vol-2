// Run against a fresh build with node scripts/milestone-pages.mjs.
import assert from 'node:assert/strict';
import { chromium, webkit } from 'playwright-core';
import { preview } from 'vite-plus';

const server = await preview({ preview: { host: '127.0.0.1', port: 0, open: false } });
try {
  for (const engine of [webkit, chromium]) {
    const browser = await engine.launch();
    try {
      const page = await browser.newPage({ serviceWorkers: 'block' });
      const errors = [];
      page.on('pageerror', (error) => errors.push(error.message));
      const url = server.resolvedUrls.local[0];
      await page.goto(url);
      await page.waitForFunction(() => typeof window._refreshJourneyBar === 'function');
      const chapters = page.locator('#view-guide > .chapter:visible');
      if (engine === chromium) {
        assert.equal(await page.locator('.guide-pager').count(), 0);
        assert.equal(await chapters.count(), await page.locator('#view-guide > .chapter').count());
      } else {
        const active = async (id) => {
          await page.waitForSelector('#view-guide[data-milestone="' + id + '"]');
          await page.waitForSelector('.j-step.current[data-sec="' + id + '"]');
          await page.waitForSelector('#' + id);
          assert.equal(await chapters.count(), id === 'view-guide' ? 0 : 1);
        };
        await active('view-guide');
        const ids = await page.locator('.j-step').evaluateAll((steps) => steps.map((step) => step.dataset.sec));
        assert.equal(ids.length, 17);
        await page.locator('.guide-pager a').last().click();
        await active(ids[1]);
        await page.goBack();
        await active(ids[0]);
        await page.goForward();
        await active(ids[1]);
        // Sample from the first painted frame, including time spent decoding
        // the destination map. The final URL alone misses intermediate jumps.
        await page.setViewportSize({ width: 1427, height: 1613 });
        await page.evaluate(() => {
          window.bannerTops = [];
          function sample() {
            const banner = document.querySelector('#ch-4[data-page-active] .ch-banner');
            if (banner) window.bannerTops.push(banner.getBoundingClientRect().top);
            window.bannerFrame = requestAnimationFrame(sample);
          }
          sample();
        });
        for (const id of ids.slice(2)) {
          await page.locator('.j-step[data-sec="' + id + '"]').click();
          await active(id);
          if (id === 'ch-4') {
            await page.waitForFunction(() => location.hash === '#ch-4' && window.bannerTops.length >= 3);
            const tops = await page.evaluate(() => {
              cancelAnimationFrame(window.bannerFrame);
              return window.bannerTops;
            });
            assert.ok(Math.max(...tops) - Math.min(...tops) <= 1, 'Chapter banner shifted: ' + tops);
          }
          assert.equal((await page.locator('.chapter > [data-page-tail]:visible').count()) > 0, id.startsWith('boss-'));
        }
        await page.locator('.guide-pager a').first().click();
        await active('ch-13');
        // The Walkthrough tab restores the saved page. The brand always
        // returns to Intro, even when the previous page was Chapter 7.
        await page.locator('.j-step[data-sec="ch-7"]').click();
        await active('ch-7');
        await page.waitForFunction(() => location.hash === '#ch-7');
        await page.locator('#tb-patch-btn').click();
        await page.locator('#tb-guide-tab').click();
        await active('ch-7');
        await page.locator('#tb-patch-btn').click();
        await page.locator('.topbar-brand').click();
        await active('view-guide');
        const progress = () =>
          page.evaluate(() => {
            const fill = document.querySelector('#journey-fill');
            return fill.getBoundingClientRect().width / fill.parentElement.getBoundingClientRect().width;
          });
        assert.equal(await progress(), 0);
        assert.equal(await page.locator('.j-step.passed').count(), 0);
        await page.evaluate(() => window.scrollTo({ top: document.body.scrollHeight, behavior: 'instant' }));
        await page.waitForFunction(() => document.querySelector('#journey-fill').getBoundingClientRect().width > 0);
        assert.ok((await progress()) < 0.1, 'Intro progress passed Start');
        await active('view-guide');
        await page.setViewportSize({ width: 390, height: 844 });
        for (const id of ['boss-red', 'boss-iris', 'zone-385']) {
          await page.goto('about:blank');
          await page.goto(url + '#' + id);
          await page.waitForFunction((id) => {
            const rect = document.getElementById(id)?.getBoundingClientRect();
            return !document.documentElement.dataset.bootHash && rect?.width && rect.top >= 0 && rect.top < innerHeight;
          }, id);
          assert.equal(await chapters.count(), 1);
        }
      }
      assert.deepEqual(errors, []);
      console.log(engine.name(), 'guide navigation passed');
    } finally {
      await browser.close();
    }
  }
} finally {
  await server.close();
}
