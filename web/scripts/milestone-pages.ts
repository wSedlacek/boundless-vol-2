// Run against a fresh build with bun scripts/milestone-pages.ts.
import assert from 'node:assert/strict';
import { chromium, webkit } from 'playwright-core';
import { withBrowser, withPreviewServer } from './lib/preview-browser.ts';

await withPreviewServer(async (url) => {
  for (const engine of [webkit, chromium]) {
    await withBrowser(
      async (browser) => {
        const page = await browser.newPage({ serviceWorkers: 'block' });
        if (engine === webkit) {
          // Enforce strict Safari outerHTML behavior even on newer Playwright WebKit builds.
          await page.addInitScript(() => {
            const desc = Object.getOwnPropertyDescriptor(Element.prototype, 'outerHTML');
            if (!desc) {
              return;
            }
            Object.defineProperty(Element.prototype, 'outerHTML', {
              ...desc,
              set(this: Element, value: string) {
                if (this.parentNode?.nodeType !== Node.ELEMENT_NODE) {
                  throw new DOMException(
                    'Cannot set outerHTML on element because its parent is not an Element',
                    'NoModificationAllowedError',
                  );
                }
                desc.set?.call(this, value);
              },
            });
          });
        }
        const errors: string[] = [];
        page.on('pageerror', (error) => errors.push(error.message));
        await page.goto(url);
        await page.waitForFunction(
          () => typeof (window as Window & { _refreshJourneyBar?: unknown })._refreshJourneyBar === 'function',
        );
        const chapters = page.locator('#view-guide > .chapter:visible');
        if (engine === chromium) {
          assert.equal(await page.locator('.guide-pager').count(), 0);
          assert.equal(await chapters.count(), await page.locator('#view-guide > .chapter').count());
        } else {
          const active = async (id: string) => {
            await page.waitForSelector('#view-guide[data-milestone="' + id + '"]');
            await page.waitForSelector('.j-step.current[data-sec="' + id + '"]');
            await page.waitForSelector('#' + id);
            assert.equal(await chapters.count(), id === 'view-guide' ? 0 : 1);
          };
          await active('view-guide');
          const ids = await page
            .locator('.j-step')
            .evaluateAll((steps) => steps.map((step) => step.getAttribute('data-sec') ?? ''));
          assert.equal(ids.length, 17);
          const firstId = ids[0];
          const secondId = ids[1];
          assert.ok(firstId && secondId);
          await page.locator('.guide-pager a').last().click();
          await active(secondId);
          await page.goBack();
          await active(firstId);
          await page.goForward();
          await active(secondId);
          // Sample from the first painted frame, including time spent decoding
          // the destination map. The final URL alone misses intermediate jumps.
          await page.setViewportSize({ width: 1427, height: 1613 });
          await page.evaluate(() => {
            const w = window as Window & { bannerTops?: number[]; bannerFrame?: number };
            const tops: number[] = [];
            w.bannerTops = tops;
            function sample() {
              const banner = document.querySelector('#ch-4[data-page-active] .ch-banner');
              if (banner) {
                tops.push(banner.getBoundingClientRect().top);
              }
              w.bannerFrame = requestAnimationFrame(sample);
            }
            sample();
          });
          for (const id of ids.slice(2)) {
            await page.locator('.j-step[data-sec="' + id + '"]').click();
            await active(id);
            if (id === 'ch-4') {
              await page.waitForFunction(
                () =>
                  location.hash === '#ch-4' &&
                  ((window as Window & { bannerTops?: number[] }).bannerTops?.length ?? 0) >= 3,
              );
              const tops = await page.evaluate(() => {
                const w = window as Window & { bannerTops?: number[]; bannerFrame?: number };
                if (w.bannerFrame !== undefined) {
                  cancelAnimationFrame(w.bannerFrame);
                }
                return w.bannerTops ?? [];
              });
              assert.ok(Math.max(...tops) - Math.min(...tops) <= 1, 'Chapter banner shifted: ' + tops.join(','));
            }
            assert.equal(
              (await page.locator('.chapter > [data-page-tail]:visible').count()) > 0,
              id.startsWith('boss-'),
            );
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
          const progress = async () =>
            page.evaluate(() => {
              const fill = document.querySelector('#journey-fill');
              const parent = fill?.parentElement;
              if (!fill || !parent) {
                throw new Error('Missing journey fill');
              }
              return fill.getBoundingClientRect().width / parent.getBoundingClientRect().width;
            });
          assert.equal(await progress(), 0);
          assert.equal(await page.locator('.j-step.passed').count(), 0);
          await page.evaluate(() => {
            window.scrollTo({ top: document.body.scrollHeight, behavior: 'instant' });
          });
          await page.waitForFunction(
            () => (document.querySelector('#journey-fill')?.getBoundingClientRect().width ?? 0) > 0,
          );
          assert.ok((await progress()) < 0.1, 'Intro progress passed Start');
          await active('view-guide');
          await page.setViewportSize({ width: 390, height: 844 });
          for (const id of ['boss-red', 'boss-iris', 'zone-385']) {
            await page.goto('about:blank');
            await page.goto(url + '#' + id);
            await page.waitForFunction((targetId: string) => {
              const rect = document.getElementById(targetId)?.getBoundingClientRect();
              return Boolean(
                !document.documentElement.dataset['bootHash'] && rect?.width && rect.top >= 0 && rect.top < innerHeight,
              );
            }, id);
            assert.equal(await chapters.count(), 1);
          }
        }
        assert.deepEqual(errors, []);
        console.log(engine.name(), 'guide navigation passed');
      },
      { engine },
    );
  }
});
