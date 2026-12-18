import assert from 'node:assert/strict';
import { chromium, webkit } from 'playwright-core';
import { preview } from 'vite-plus';

// Block each lazy module or data file until the pending and ready headings can be compared.
const routes = [
  ['/patcher', 'PatcherView', '.patch-top-hdr h1', '.patch-pending'],
  ['/credits', 'CreditsView', '.cred-title', '#view-credits .loading-preview'],
  ['/tools/profile', 'ProfileView', '.pf-page-hdr h2', '.pf-skel'],
  ['/tools/sync', 'ProfileView', '.pf-page-hdr h2', '.sync-loading-body'],
  ['/ref/app-tutors', 'ReferenceExtras', '.ref-extra-sec h2', '.ref-extra-sec .loading-preview'],
  ['/ref/app-facilities', 'ReferenceExtras', '.ref-extra-sec h2', '.ref-extra-sec .loading-preview'],
  ['/dex', 'dex_idx', '#view-dex h2', '#dex-grid[aria-busy=true]'],
];
const server = await preview({ preview: { host: '127.0.0.1', port: 0 } });
try {
  for (const engine of [chromium, webkit]) {
    const browser = await engine.launch();
    try {
      const mobile = engine === webkit;
      const features = await browser.newPage({
        baseURL: server.resolvedUrls.local[0],
        viewport: { width: mobile ? 390 : 1280, height: 900 },
        serviceWorkers: 'block',
      });
      features.setDefaultTimeout(6000);
      try {
        await features.route('**/FeaturesView*', (route) => route.abort());
        await features.goto('/');
        await features.waitForFunction(() => typeof window.setGuideView === 'function');
        if (mobile) {
          await features.locator('#tb-menu-btn').click();
          await features.locator('.qx-mob-about').getByRole('button', { name: 'Features' }).click();
        } else {
          await features.locator('footer .ft-inline-link').filter({ hasText: 'Features' }).click();
        }
        for (const entry of ['soft', 'reload']) {
          if (entry === 'reload') await features.reload();
          await features.locator('#view-features .feat-card').first().waitFor();
          assert.equal(await features.locator('#view-features .loading-preview').count(), 0);
          const gap = await features.evaluate(
            () =>
              document.querySelector('.feat-kicker').getBoundingClientRect().top -
              document.querySelector('#site-header').getBoundingClientRect().bottom,
          );
          assert.ok(gap >= 16, entry + ' Features header gap ' + gap);
          console.log(engine.name(), entry, 'Features gap', gap);
        }
      } finally {
        await features.close();
      }
      for (const [url, chunk, title, pending] of routes) {
        const reducedMotion = engine === webkit ? 'reduce' : 'no-preference';
        const page = await browser.newPage({
          baseURL: server.resolvedUrls.local[0],
          viewport: { width: engine === webkit ? 390 : 1280, height: 900 },
          reducedMotion,
          serviceWorkers: 'block',
        });
        page.setDefaultTimeout(6000);
        const gate = Promise.withResolvers();
        try {
          await page.route('**/' + chunk + '*', async (route) => {
            await gate.promise;
            await route.continue().catch(() => {});
          });
          await page.goto(url, { waitUntil: 'domcontentloaded' });
          const placeholder = page.locator(pending).filter({ visible: true }).first();
          await placeholder.waitFor();
          await page.evaluate(() =>
            Promise.all([...document.fonts].filter((font) => font.status === 'loading').map((font) => font.loaded)),
          );
          const heading = page.locator('#main-content ' + title + ':visible').first();
          const measure = () =>
            heading.evaluate((el) => {
              const { x, y, width, height } = el.getBoundingClientRect();
              return [el.textContent.trim(), x, y, width, height];
            });
          const before = await measure();
          const opacity = await placeholder.evaluate((el) => {
            const anim = el.getAnimations().find((a) => a.animationName === 'loadingReveal');
            if (!anim) throw new Error('Missing reveal ' + el.outerHTML.slice(0, 130));
            anim.pause();
            return [0, 149, 225, 305].map((time) => {
              anim.currentTime = time;
              return Number(getComputedStyle(el).opacity);
            });
          });
          assert.equal(opacity[0], 0);
          assert.equal(opacity[1], 0);
          assert.equal(opacity[3], 1);
          assert.ok(reducedMotion === 'reduce' ? opacity[2] === 1 : opacity[2] > 0 && opacity[2] < 1);
          gate.resolve();
          await placeholder.waitFor({ state: 'hidden' });
          await page.evaluate(
            () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))),
          );
          assert.deepEqual(await measure(), before);
          console.log(engine.name(), url, 'passed');
        } catch (error) {
          console.error(engine.name(), url, error.message);
          process.exitCode = 1;
        } finally {
          gate.resolve();
          await page.close();
        }
      }
    } finally {
      await browser.close();
    }
  }
} finally {
  await server.close();
}
