// Local only. Measure the actual language selector with the menu open and downloads prefetched.
import assert from 'node:assert/strict';
import { chromium, webkit } from 'playwright-core';
import { preview } from 'vite-plus';

if (process.env.CI) throw new Error('Run language benchmarks locally.');

const server = await preview({ preview: { host: '127.0.0.1', port: 0 } });
try {
  for (const engine of [chromium, webkit]) {
    const browser = await engine.launch();
    try {
      const results = { first: [], repeat: [] };
      for (let run = 0; run < 3; run++) {
        const page = await browser.newPage({
          baseURL: server.resolvedUrls.local[0],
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
          const sample = await page.evaluate(async (code) => {
            const button = document.querySelector('.qx-mob-lang-seg [data-value="' + code + '"]');
            const heading = document.querySelector('#view-guide h2');
            const before = heading.textContent;
            await new Promise(requestAnimationFrame);
            const start = performance.now();
            button.click();
            const sync = performance.now() - start;
            await new Promise(requestAnimationFrame);
            const frame = performance.now() - start;
            return { sync, frame, lang: document.documentElement.lang, changed: heading.textContent !== before };
          }, lang);
          assert.equal(sample.lang, lang);
          assert.ok(sample.changed, lang + ' heading');
          if (lang !== 'en') results[index < 4 ? 'first' : 'repeat'].push(sample);
        }
        // Check the final locale after rapid switches, including a chapter
        // below the fold and new content injected after the initial pass.
        const switchTo = (code) =>
          page.evaluate((lang) => {
            document.querySelector('.qx-mob-lang-seg [data-value="' + lang + '"]').click();
          }, code);
        await switchTo('fr');
        await page.waitForFunction(() => document.querySelector('#ch-1 h2').textContent.includes('Pavonnay'), null, {
          timeout: 4000,
        });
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
          () => document.querySelector('#ch-1 h2').textContent.includes('Floccesy Ranch'),
          null,
          { timeout: 4000 },
        );
        await page.close();
      }
      for (const [name, values] of Object.entries(results)) {
        const median = (key) =>
          values
            .map((s) => s[key])
            .sort((a, b) => a - b)
            .at(Math.floor(values.length / 2))
            .toFixed(1);
        console.log(engine.name(), name, 'median handler', median('sync'), 'ms, next frame', median('frame'), 'ms');
      }
    } finally {
      await browser.close();
    }
  }
} finally {
  await server.close();
}
