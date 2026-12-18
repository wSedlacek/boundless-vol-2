// Run after i18n:check against the production build. The catalog scanner sees
// plain text, while the live guide replaces decorative characters with SVGs.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { preview } from 'vite-plus';

const { units } = JSON.parse(readFileSync('i18n/work/inventory.json', 'utf8'));
const candidates = Object.values(units).filter(({ source }) => /[\p{Extended_Pictographic}\p{So}]/u.test(source));
const story = candidates.find(({ source }) => source.startsWith('As soon as Bianca'));
assert.ok(story, 'Missing Aspertia Lookout story in localization inventory');
const server = await preview({ preview: { host: '127.0.0.1', port: 0 } });
const browser = await chromium.launch();
try {
  const page = await browser.newPage({
    baseURL: server.resolvedUrls.local[0],
    viewport: { width: 390, height: 900 },
    serviceWorkers: 'block',
  });
  await page.goto('/#sd-tr-161');
  const card = page.locator('#sd-tr-161 .sd-story');
  await card.locator('svg').waitFor();
  // Let the actual icon observer choose the affected entries, including
  // leading icons, sentence fragments and icons in the middle of prose.
  const indices = await page.evaluate(
    async (sources) => {
      const root = document.createElement('div');
      root.hidden = true;
      root.id = 'icon-probes';
      for (const source of sources) {
        const el = document.createElement('p');
        el.textContent = source;
        root.append(el);
      }
      document.querySelector('#view-guide').append(root);
      await new Promise(requestAnimationFrame);
      return [...root.children].flatMap((el, i) => (el.querySelector('svg') ? [i] : []));
    },
    candidates.map(({ source }) => source),
  );
  assert.ok(indices.length, 'Icon observer did not run');
  await page.locator('#tb-menu-btn').click();
  for (const code of ['fr', 'it', 'es', 'ja', 'en']) {
    const expected = (unit) => (code === 'en' ? unit.source : unit.targets[code]);
    if (code !== 'en') assert.notEqual(expected(story), story.source);
    await page.evaluate((lang) => document.querySelector('.qx-mob-lang-seg [data-value="' + lang + '"]').click(), code);
    await page.waitForFunction(
      (prefix) => document.querySelector('#sd-tr-161 .sd-story')?.textContent.startsWith(prefix),
      expected(story).split('★')[0],
      { timeout: 10_000 },
    );
    const actual = await page.evaluate((ids) => {
      const read = (el) =>
        [...el.childNodes]
          .map((n) => n.dataset?.uiGlyph ?? n.textContent)
          .join('')
          .replaceAll(/\s+/g, ' ')
          .trim();
      const probes = document.querySelector('#icon-probes').children;
      return [read(document.querySelector('#sd-tr-161 .sd-story')), ...ids.map((i) => read(probes[i]))];
    }, indices);
    assert.equal(actual[0], expected(story), code + ' Aspertia Lookout');
    for (const [n, i] of indices.entries()) {
      assert.equal(actual[n + 1], expected(candidates[i]), code + ' ' + candidates[i].source);
    }
    console.log(code, indices.length, 'icon translations checked');
  }
} finally {
  await browser.close();
  await server.close();
}
