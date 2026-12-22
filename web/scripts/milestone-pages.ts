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
        const active = async (id: string) => {
          await page.waitForSelector('#view-guide[data-milestone="' + id + '"]');
          await page.waitForSelector('.j-step.current[data-sec="' + id + '"]');
          await page.waitForSelector('#' + id);
          assert.equal(await chapters.count(), id === 'view-guide' || id === 'toc' ? 0 : 1);
        };
        await active('view-guide');
        const ids = await page
          .locator('.j-step')
          .evaluateAll((steps) => steps.map((step) => step.getAttribute('data-sec') ?? ''));
        assert.equal(ids.length, 18);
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
                location.pathname === '/guide/vol2/ch-4' &&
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
          assert.equal((await page.locator('.chapter > [data-page-tail]:visible').count()) > 0, id.startsWith('boss-'));
        }
        await page.locator('.guide-pager a').first().click();
        await active('ch-13');
        // The Walkthrough tab restores the saved page. The brand always
        // returns to Intro, even when the previous page was Chapter 7.
        await page.locator('.j-step[data-sec="ch-7"]').click();
        await active('ch-7');
        await page.waitForFunction(() => location.pathname === '/guide/vol2/ch-7');
        await page.locator('#tb-tools-btn').click();
        await page.locator('#tb-tools-pop [data-tool=patcher]').click();
        await page.locator('#tb-guide-tab').click();
        await active('ch-7');
        await page.locator('#tb-tools-btn').click();
        await page.locator('#tb-tools-pop [data-tool=patcher]').click();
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
        for (const [id, path] of [
          ['boss-red', 'boss-red'],
          ['boss-iris', 'boss-shauntal#boss-iris'],
          ['zone-385', 'ch-5#zone-385'],
        ] as const) {
          await page.goto('about:blank');
          await page.goto(new URL('/guide/vol2/' + path, url).href);
          await page.waitForFunction((targetId: string) => {
            const rect = document.getElementById(targetId)?.getBoundingClientRect();
            return Boolean(
              !document.documentElement.dataset['bootHash'] && rect?.width && rect.top >= 0 && rect.top < innerHeight,
            );
          }, id);
          assert.equal(await chapters.count(), 1);
        }
        await page.setViewportSize({ width: 1400, height: 900 });
        const footer = async (...paths: string[]) => {
          await page.waitForFunction((expected) => {
            const links = document.querySelectorAll<HTMLAnchorElement>('.guide-pager a');
            return links.length === expected.length && expected.every((path, i) => links[i]?.pathname === path);
          }, paths);
        };
        await page.goto(new URL('/guide/vol3/toc', url).href);
        await active('toc');
        await page.reload();
        await footer('/', '/guide/vol3/bw1-1', '/guide/vol3/ch-1');
        await page.locator('#tb-edition-switch button').first().click();
        await footer('/', '/guide/vol2/ch-1');
        await page.locator('#tb-edition-switch button').last().click();
        await footer('/', '/guide/vol3/bw1-1', '/guide/vol3/ch-1');
        await page.goto(new URL('/guide/vol3/bw1-5', url).href);
        await active('v3-ch-5');
        await page.reload();
        await footer('/guide/vol3/bw1-4', '/guide/vol3/bw1-6');
        await page.locator('.guide-pager a[rel=next]').click();
        await footer('/guide/vol3/bw1-5', '/guide/vol3/bw1-7');
        await page.goBack();
        await footer('/guide/vol3/bw1-4', '/guide/vol3/bw1-6');
        // A stale trainer link must not empty the current chapter and mount its destination hidden.
        await page.goto(new URL('/guide/vol3/bw1-2', url).href);
        await active('v3-ch-2');
        await page.evaluate(() => {
          const guide = window as Window & { jumpToGuideAnchor?: (id: string) => void };
          guide.jumpToGuideAnchor?.('vol3-route-Pinwheel%20Forest%20Inner%20(BW1)-tr-99999');
        });
        await active('v3-ch-3');
        await page.waitForSelector('#v3-ch-3 .ch-banner');
        await footer('/guide/vol3/bw1-2', '/guide/vol3/bw1-4');
        await page.goBack();
        await active('v3-ch-2');
        await page.waitForSelector('#v3-ch-2 .ch-banner');
        assert.deepEqual(errors, []);
        console.log(engine.name(), 'guide navigation passed');
      },
      { engine },
    );
  }
});
