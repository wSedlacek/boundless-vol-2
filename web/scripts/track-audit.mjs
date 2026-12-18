import assert from 'node:assert/strict';
import { chromium, webkit } from 'playwright-core';
import { preview } from 'vite-plus';
import { sectionInView } from './browser-probes.mjs';

const server = await preview({ preview: { host: '127.0.0.1', port: 0 } });
try {
  for (const engine of [chromium, webkit]) {
    const browser = await engine.launch();
    try {
      const page = await browser.newPage({
        baseURL: server.resolvedUrls.local[0],
        hasTouch: true,
        isMobile: true,
        viewport: { width: 390, height: 844 },
        serviceWorkers: 'block',
      });
      page.setDefaultTimeout(9000);
      await page.goto('/');
      const bar = page.locator('#journey-bar');
      await bar.locator('.journey-track.is-ready').waitFor();
      const y = await bar
        .locator('.j-dot')
        .first()
        .evaluate((el) => Math.round(el.getBoundingClientRect().top + 4));
      const left = () => bar.evaluate((el) => el.scrollLeft);
      if (engine === chromium) {
        const session = await page.context().newCDPSession(page);
        const send = (type, x) =>
          session.send('Input.dispatchTouchEvent', { type, touchPoints: x === undefined ? [] : [{ x, y }] });
        await send('touchStart', 325);
        for (let x = 315; x >= 75; x -= 10) {
          await send('touchMove', x);
          await page.waitForTimeout(16);
        }
        await send('touchEnd');
      } else {
        // Playwright WebKit supports taps only. Verify the native pan policy and a scrolled tap.
        await bar.evaluate((el) => {
          if (!['auto', 'manipulation'].includes(getComputedStyle(el).touchAction)) throw Error('Blocked swipes');
          el.scrollLeft = 200;
        });
      }
      await page.waitForTimeout(450);
      await page.evaluate(() => window._refreshJourneyBar(true));
      assert.ok((await left()) > 90, 'Track snapped back');
      assert.equal(await page.evaluate(() => window.scrollY), 0);
      await page.mouse.move(300, y);
      await page.mouse.down();
      await page.mouse.move(110, y, { steps: 12 });
      await page.mouse.up();
      await page.waitForTimeout(450);
      assert.equal(await page.evaluate(() => window.scrollY), 0, 'Drag navigated');
      const milestone = bar.locator('.j-step[data-sec="ch-7"]');
      await milestone.tap();
      await page.waitForFunction(sectionInView, 'ch-7');
      console.log(engine.name(), 'scrolled track, drag and milestone tap passed');
      await page.setViewportSize({ width: 1200, height: 850 });
      await page.waitForTimeout(400);
      const point = await bar.evaluate((el) => {
        const center = (id) => {
          const box = el.querySelector('[data-sec="' + id + '"] .j-dot').getBoundingClientRect();
          return box.left + box.width / 2;
        };
        const x = (center('ch-2') + center('ch-3')) / 2;
        const dot = el.querySelector('.j-dot').getBoundingClientRect();
        return [x, dot.top + dot.height / 2];
      });
      await page.touchscreen.tap(...point);
      await page.waitForFunction(() => document.elementFromPoint(innerWidth / 2, innerHeight / 2)?.closest('#ch-2'));
      console.log(engine.name(), 'point tap passed');
    } finally {
      await browser.close();
    }
  }
} finally {
  await server.close();
}
