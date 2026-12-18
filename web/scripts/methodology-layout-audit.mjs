import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

const browser = await chromium.launch({ channel: 'chrome' });
try {
  const page = await browser.newPage({ baseURL: process.argv[2] || 'http://127.0.0.1:5173', serviceWorkers: 'block' });
  await page.goto('/methodology');
  await page.locator('#methodology-compare .metrics').waitFor({ timeout: 15_000 });
  const article = page.locator('#vol-methodology');
  await article.locator('#methodology-pokemon [data-ab-link]').first().waitFor();
  await page.evaluate(() => document.fonts.ready);
  await article.locator('img').evaluateAll((images) => Promise.all(images.map((image) => image.decode())));
  assert.equal(await article.locator('#methodology-pokemon .picker img').count(), 4);
  assert.equal(await article.locator('#methodology-teams .gb-art').count(), 8);
  await article.locator('#methodology-balance .trm-compact').first().waitFor();
  assert.equal(await article.locator('#methodology-balance [data-item-link] img').count(), 3);
  assert.equal(await article.locator('#methodology-balance [data-move-link] .cat-img').count(), 28);
  assert.equal(await article.locator('#methodology-balance [data-move-link] .t-img').count(), 28);
  const { trainers } = JSON.parse(
    readFileSync(new URL('../../data/redux/trainers_unova.json', import.meta.url), 'utf8'),
  );
  const comparison = article.locator('#methodology-balance');
  const dialog = page.locator('#guide-modal[open]');
  for (const id of [156, 764]) {
    const team = trainers.find((t) => t.id === id);
    const cards = comparison.locator('.trm-compact').filter({ has: page.locator('[data-trmon^="' + id + ':"]') });
    assert.deepEqual(
      await cards.evaluateAll((nodes) =>
        nodes.map((card) => ({
          species: card.querySelector('.trm-mon-name').textContent,
          item: card.querySelector('[data-item-link]')?.textContent || '',
          moves: [...card.querySelectorAll('[data-move-link]')].map((move) => move.textContent),
        })),
      ),
      team.pokemon.map(({ species, item, moves }) => ({ species, item: item || '', moves })),
    );
    const ace = cards.last();
    const level = (await ace.locator('.trm-lv-pill').textContent()).match(/\d+/)[0];
    await ace.locator('.trm-open').press('Enter');
    await dialog.waitFor({ timeout: 5000 });
    assert.ok((await dialog.locator('#gm-title').textContent()).endsWith('Lv ' + level));
    await page.keyboard.press('Escape');
    await dialog.waitFor({ state: 'hidden' });
    await comparison.locator('[data-trainer-link="' + id + '"]').click();
    await dialog.waitFor({ timeout: 5000 });
    assert.equal(await dialog.locator('.trm-card').count(), team.pokemon.length);
    await page.keyboard.press('Escape');
    await dialog.waitFor({ state: 'hidden' });
  }
  for (const width of [1280, 1024, 768, 390, 320]) {
    await page.setViewportSize({ width, height: 900 });
    const gaps = await article
      .locator('#methodology-teams .layout:first-of-type > div, #methodology-habitats .layout:first-of-type > div')
      .evaluateAll((columns) =>
        columns.flatMap((column) =>
          Array.from(column.children)
            .slice(1)
            .map(
              (child) =>
                child.getBoundingClientRect().top - child.previousElementSibling.getBoundingClientRect().bottom,
            ),
        ),
      );
    assert.ok(gaps.length > 0 && Math.max(...gaps) <= 16, 'stretched text at ' + width);
    const heights = await article
      .locator('#methodology-odds button[aria-pressed]')
      .evaluateAll((cards) => cards.map((card) => card.getBoundingClientRect().height));
    assert.equal(heights.length, 3);
    assert.equal(new Set(heights).size, 1, 'Uneven encounter cards at ' + width + 'px');
    if (width >= 1024) {
      const gap = await article.locator('#methodology-odds').evaluate((section) => {
        const note = section.querySelector(':scope > div > div:last-child');
        const calculator = section.querySelector(':scope > figure');
        return Math.abs(note.getBoundingClientRect().bottom - calculator.getBoundingClientRect().bottom);
      });
      assert.ok(gap <= 48, 'Unbalanced encounter calculator columns at ' + width + 'px');
    }
    const typography = await article.evaluate((el) => {
      const sizes = (selector) => [
        ...new Set(
          [...el.querySelectorAll(selector)].map((node) => Number.parseFloat(getComputedStyle(node).fontSize)),
        ),
      ];
      return {
        levels: [
          'h1',
          'h2',
          'h3:not(footer h3)',
          'h4',
          '#methodology-balance > p',
          'footer p, figcaption:not(.chart-intro)',
        ].map(sizes),
        sections: el.querySelectorAll('h2').length,
        overflow: document.documentElement.scrollWidth > innerWidth,
        inherited: [...el.querySelectorAll('[data-dex],[data-move-link],[data-ab-link],[data-item-link]')].every(
          (node) => {
            const link = getComputedStyle(node);
            const parent = getComputedStyle(node.parentElement);
            return link.fontSize === parent.fontSize && link.fontWeight === parent.fontWeight;
          },
        ),
      };
    });
    assert.equal(typography.sections, 12);
    assert.ok(typography.inherited);
    assert.ok(!typography.overflow, 'page overflow at ' + width);
    assert.ok(
      typography.levels.every((sizes, i, levels) => sizes.length === 1 && (i === 0 || sizes[0] < levels[i - 1][0])),
      JSON.stringify(typography),
    );
    for (const name of ['research', 'compare', 'habitats', 'pokemon', 'odds']) {
      const section = page.locator('#methodology-' + name);
      const controls = section.locator('button[aria-pressed], input[type=radio]');
      const measure = () =>
        section.evaluate((el) =>
          [
            el,
            ...el.querySelectorAll(
              '.metrics tr, .metrics thead th, button[aria-pressed], input[type=radio], figcaption, details, .picker',
            ),
          ]
            .filter((n) => !n.closest('[aria-hidden=true]') && !n.matches('.point'))
            .flatMap((n) => {
              const r = n.getBoundingClientRect();
              return [r.left + scrollX, r.top + scrollY, r.width, r.height].map((x) => Math.round(x));
            }),
        );
      await section.evaluate(
        () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))),
      );
      const initial = await measure();
      assert.ok(await controls.count());
      for (const control of await controls.all()) {
        await control.evaluate((n) => n.click());
        const after = await measure();
        const i = after.findIndex((v, i) => v !== initial[i]);
        assert.equal(
          i,
          -1,
          name + ' at ' + width + 'px, measurement ' + i + ' moved from ' + initial[i] + ' to ' + after[i],
        );
      }
    }
    const index = article.getByRole('navigation', { name: 'Methodology sections' });
    const picker = index.locator('select');
    if (await picker.isVisible()) await picker.selectOption({ index: 7 });
    else await index.getByRole('link', { name: /The 24 laws/ }).click();
    await page.waitForURL('**/methodology#methodology-laws');
    await index
      .locator('.rail a[aria-current][href$="#methodology-laws"]')
      .waitFor({ state: 'attached', timeout: 3000 });
    const heading = await article.locator('#methodology-laws h2').boundingBox();
    const bar = await index.boundingBox();
    assert.ok(
      heading.y >= bar.y + ((await picker.isVisible()) ? bar.height : 0) && heading.y < 260,
      'heading obscured at ' + width,
    );
    const search = article.getByRole('searchbox', { name: 'Search design laws' });
    await search.fill('14');
    const results = article.locator('#methodology-laws button[aria-expanded]');
    assert.equal(await results.count(), 1);
    assert.match(await results.first().innerText(), /^14/);
    await results.first().click();
    assert.equal(await results.first().getAttribute('aria-expanded'), 'true');
    await results.first().click();
    await search.fill('zzzz-no-match');
    await article.getByRole('button', { name: 'Clear search' }).click();
    assert.equal(await results.count(), 24);
    await index
      .locator('a[href$="#methodology-research"]')
      .first()
      .evaluate((a) => a.click());
    await page.waitForURL('**/methodology#methodology-research');
    console.log(width, 'stable');
  }
} finally {
  await browser.close();
}
