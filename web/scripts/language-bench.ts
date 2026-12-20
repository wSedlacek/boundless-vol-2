// Local only. Measure the actual language selector with the menu open and downloads prefetched.
import assert from 'node:assert/strict';
import { chromium, webkit } from 'playwright-core';
import { withBrowser, withPreviewServer } from './lib/preview-browser.ts';

if (process.env['CI']) {
  throw new Error('Run language benchmarks locally.');
}

interface LanguageSample {
  readonly sync: number;
  readonly frame: number;
  readonly lang: string;
  readonly changed: boolean;
}

await withPreviewServer(async (baseURL) => {
  for (const engine of [chromium, webkit]) {
    await withBrowser(
      async (browser) => {
        const results: { first: LanguageSample[]; repeat: LanguageSample[] } = { first: [], repeat: [] };
        for (let run = 0; run < 3; run++) {
          const page = await browser.newPage({
            baseURL,
            viewport: { width: engine === chromium ? 1280 : 390, height: 900 },
            serviceWorkers: 'block',
          });
          await page.goto('/');
          await page.locator('#tb-menu-btn').click();
          await page.waitForFunction(
            () => performance.getEntriesByType('resource').filter((r) => r.name.includes('/i18n/')).length >= 4,
            null,
            { timeout: 6000 },
          );
          await page.waitForTimeout(600);
          for (const [index, lang] of ['fr', 'es', 'it', 'ja', 'fr', 'es', 'it', 'ja', 'en'].entries()) {
            const sample = await page.evaluate(async (code: string): Promise<LanguageSample> => {
              const button = document.querySelector<HTMLElement>('.qx-mob-lang-seg [data-value="' + code + '"]');
              const heading = document.querySelector('#view-guide h2');
              if (!button || !heading) {
                throw new Error('Missing language controls');
              }
              const before = heading.textContent;
              await new Promise<number>(requestAnimationFrame);
              const start = performance.now();
              button.click();
              const sync = performance.now() - start;
              await new Promise<number>(requestAnimationFrame);
              const frame = performance.now() - start;
              return { sync, frame, lang: document.documentElement.lang, changed: heading.textContent !== before };
            }, lang);
            assert.equal(sample.lang, lang);
            assert.ok(sample.changed, lang + ' heading');
            if (lang !== 'en') {
              results[index < 4 ? 'first' : 'repeat'].push(sample);
            }
          }
          // Check the final locale after rapid switches, including a chapter
          // below the fold and new content injected after the initial pass.
          const switchTo = async (code: string) =>
            page.evaluate((lang: string) => {
              const button = document.querySelector<HTMLElement>('.qx-mob-lang-seg [data-value="' + lang + '"]');
              if (!button) {
                throw new Error('Missing language button ' + lang);
              }
              button.click();
            }, code);
          await switchTo('fr');
          await page.waitForFunction(
            () => document.querySelector('#ch-1 h2')?.textContent?.includes('Pavonnay') ?? false,
            null,
            {
              timeout: 4000,
            },
          );
          await page.evaluate(() => {
            const probe = document.createElement('div');
            probe.id = 'dynamic-translation';
            probe.textContent = 'Choose Your Difficulty Mode';
            probe.title = probe.textContent;
            document.body.append(probe);
          });
          const probe = page.locator('#dynamic-translation');
          assert.equal(await probe.textContent(), await page.locator('#difficulty-select h2').textContent());
          assert.equal(await probe.getAttribute('title'), await probe.textContent());
          await switchTo('en');
          assert.equal(await probe.textContent(), 'Choose Your Difficulty Mode');
          await page.waitForFunction(
            () => document.querySelector('#ch-1 h2')?.textContent?.includes('Floccesy Ranch') ?? false,
            null,
            { timeout: 4000 },
          );
          await page.close();
        }
        for (const [name, values] of Object.entries(results)) {
          const median = (key: 'sync' | 'frame') => {
            const mid = values
              .map((s) => s[key])
              .sort((a, b) => a - b)
              .at(Math.floor(values.length / 2));
            return (mid ?? 0).toFixed(1);
          };
          console.log(engine.name(), name, 'median handler', median('sync'), 'ms, next frame', median('frame'), 'ms');
        }
      },
      { engine },
    );
  }
});
