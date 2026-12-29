import assert from 'node:assert/strict';
import { chromium, webkit } from 'playwright-core';
import { withBrowser, withPreviewServer } from './lib/preview-browser.ts';

// Block each lazy module or data file until the pending and ready headings can be compared.
// Pages without a title in their loading state show only the placeholder until they are ready.
const routes: ReadonlyArray<readonly [string, string, string | null, string]> = [
  ['/patcher', 'PatcherView', '.patch-top-hdr h1', '.patch-pending'],
  ['/credits', 'CreditsView', null, '#view-credits .loading-preview'],
  ['/features', 'FeaturesView', null, '#view-features .loading-preview'],
  ['/methodology', 'MethodologyView', null, '#view-methodology .loading-preview'],
  ['/tools/profile', 'ProfileView', '.pf-page-hdr h2', '.pf-skel'],
  ['/tools/sync', 'ProfileView', '.pf-page-hdr h2', '.sync-loading-body'],
  ['/ref/app-tutors', 'ReferenceExtras', '.ref-extra-sec h2', '.ref-extra-sec .loading-preview'],
  ['/ref/app-facilities', 'ReferenceExtras', '.ref-extra-sec h2', '.ref-extra-sec .loading-preview'],
  ['/dex', 'dex_idx', '#view-dex h2', '#dex-grid[aria-busy=true]'],
];
await withPreviewServer(async (baseURL) => {
  for (const engine of [chromium, webkit]) {
    await withBrowser(
      async (browser) => {
        const mobile = engine === webkit;
        const chapter = await browser.newPage({
          baseURL,
          viewport: { width: 390, height: 844 },
          hasTouch: true,
          serviceWorkers: 'block',
        });
        chapter.setDefaultTimeout(6000);
        const startup = Promise.withResolvers<void>();
        try {
          await chapter.route('**/assets/index-*.js', async (route) => {
            await startup.promise;
            await route.continue();
          });
          await chapter.goto('/guide/unwritten/bw1-1', { waitUntil: 'commit' });
          await chapter.locator('#ssr-shell #tb-mob-ch-btn').tap();
          startup.resolve();
          await chapter.locator('.zi-item').filter({ hasText: 'Striaton Gym' }).tap();
          await chapter.waitForURL('**/bw1-1#uw-lm-striaton-gym');
          await chapter.locator('#uw-lm-striaton-gym').waitFor();
        } finally {
          startup.resolve();
          await chapter.close();
        }

        const features = await browser.newPage({
          baseURL,
          viewport: { width: mobile ? 390 : 1280, height: 900 },
          serviceWorkers: 'block',
        });
        features.setDefaultTimeout(6000);
        try {
          await features.goto('/');
          await features.waitForFunction(
            () => typeof (window as Window & { setGuideView?: unknown }).setGuideView === 'function',
          );
          if (mobile) {
            await features.locator('#tb-menu-btn').click();
            await features.locator('.qx-mob-pop').getByRole('button', { name: 'Features' }).click();
          } else {
            await features.locator('footer .ft-inline-link').filter({ hasText: 'Features' }).click();
          }
          for (const entry of ['soft', 'reload']) {
            if (entry === 'reload') {
              await features.reload();
            }
            await features.locator('#view-features .feat-card').first().waitFor();
            assert.equal(await features.locator('#view-features .loading-preview').count(), 0);
            const gap = await features.evaluate(() => {
              const kicker = document.querySelector('#view-features .kicker');
              const header = document.querySelector('#site-header');
              if (!kicker || !header) {
                throw new Error('Missing features header elements');
              }
              return kicker.getBoundingClientRect().top - header.getBoundingClientRect().bottom;
            });
            assert.ok(gap >= 16, entry + ' Features header gap ' + gap);
            console.log(engine.name(), entry, 'Features gap', gap);
          }
        } finally {
          await features.close();
        }
        for (const [url, chunk, title, pending] of routes) {
          const reducedMotion = engine === webkit ? 'reduce' : 'no-preference';
          const page = await browser.newPage({
            baseURL,
            viewport: { width: engine === webkit ? 390 : 1280, height: 900 },
            reducedMotion,
            serviceWorkers: 'block',
          });
          page.setDefaultTimeout(6000);
          const gate = Promise.withResolvers<void>();
          try {
            await page.route('**/' + chunk + '*', async (route) => {
              await gate.promise;
              await route.continue().catch(() => {
                /* Route may already be closed when the page tears down. */
              });
            });
            await page.goto(url, { waitUntil: 'domcontentloaded' });
            const placeholder = page.locator(pending).filter({ visible: true }).first();
            await placeholder.waitFor();
            await page.evaluate(async () =>
              Promise.all([...document.fonts].flatMap((font) => (font.status === 'loading' ? [font.loaded] : []))),
            );
            const heading = page.locator(title ? `#main-content ${title}:visible` : '#main-content h1:visible').first();
            if (!title) {
              assert.equal(await heading.count(), 0);
            }
            const measure = async () =>
              heading.evaluate((el) => {
                const { x, y, width, height } = el.getBoundingClientRect();
                return [el.textContent?.trim() ?? '', x, y, width, height] as const;
              });
            const before = title ? await measure() : undefined;
            const opacity = await placeholder.evaluate((el) => {
              const anim = el
                .getAnimations()
                .find((a) => 'animationName' in a && (a as CSSAnimation).animationName === 'loadingReveal');
              if (!anim) {
                throw new Error('Missing reveal ' + el.outerHTML.slice(0, 130));
              }
              anim.pause();
              return [0, 149, 225, 305].map((time) => {
                anim.currentTime = time;
                return Number(getComputedStyle(el).opacity);
              });
            });
            assert.equal(opacity[0], 0);
            assert.equal(opacity[1], 0);
            assert.equal(opacity[3], 1);
            const midOpacity = opacity[2] ?? -1;
            assert.ok(reducedMotion === 'reduce' ? midOpacity === 1 : midOpacity > 0 && midOpacity < 1);
            gate.resolve();
            await placeholder.waitFor({ state: 'hidden' });
            await page.evaluate(
              async () =>
                new Promise<void>((resolve) => {
                  requestAnimationFrame(() => {
                    requestAnimationFrame(() => {
                      resolve();
                    });
                  });
                }),
            );
            const after = await measure();
            if (before) {
              assert.deepEqual(after, before);
            }
            console.log(engine.name(), url, 'passed');
          } catch (error) {
            const detail =
              typeof error === 'object' && error !== null && 'message' in error ? String(error.message) : String(error);
            console.error(engine.name(), url, detail);
            process.exitCode = 1;
          } finally {
            gate.resolve();
            await page.close();
          }
        }
      },
      { engine },
    );
  }
});
