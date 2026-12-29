import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import type { Browser } from 'playwright-core';
import { doubleRaf, withBrowser, withPage, withPreviewBrowser } from './lib/preview-browser.ts';

interface MethodologySnapshot {
  readonly examples: ReadonlyArray<Readonly<{ readonly id?: number }>>;
  readonly gyms: ReadonlyArray<{ readonly sizes: ReadonlyArray<number> }>;
}

interface TrainerMon {
  readonly species: string;
  readonly item?: string;
  readonly moves: ReadonlyArray<string>;
}

interface TrainerEntry {
  readonly id: number;
  readonly pokemon: ReadonlyArray<TrainerMon>;
}

const snapshot = JSON.parse(
  readFileSync(new URL('../../research/snapshots/methodology_snapshot.json', import.meta.url), 'utf8'),
) as MethodologySnapshot;
const { trainers } = JSON.parse(
  readFileSync(new URL('../../data/unwritten/base/trainers_unova.json', import.meta.url), 'utf8'),
) as { readonly trainers: ReadonlyArray<TrainerEntry> };
const cherenIds = [156, 764];
const cherenTeams = cherenIds.map((id) => {
  const team = trainers.find((t) => t.id === id);
  assert.ok(team, `Missing trainer ${id} in trainers_unova.json`);
  return team;
});
const expectedItems = cherenTeams.reduce((n, team) => n + team.pokemon.filter((p) => p.item).length, 0);
const expectedMoves = cherenTeams.reduce((n, team) => n + team.pokemon.reduce((m, p) => m + p.moves.length, 0), 0);

const runAudit = async (browser: Browser, baseURL: string): Promise<void> => {
  await withPage(
    browser,
    async (page) => {
      await page.goto('/methodology');
      await page.locator('#methodology-compare .metrics').waitFor({ timeout: 15_000 });
      const article = page.locator('#vol-methodology');
      await article.locator('#methodology-pokemon [data-ab-link]').first().waitFor();
      await page.evaluate(async () => {
        await document.fonts.ready;
      });
      await article.locator('img').evaluateAll(async (images: HTMLImageElement[]) => {
        // Offscreen lazy images can leave decode() pending until the page scrolls.
        for (const image of images) {
          image.loading = 'eager';
        }
        await Promise.all(images.map((image) => image.decode()));
      });
      assert.equal(await article.locator('#methodology-pokemon .picker img').count(), snapshot.examples.length);
      const firstGym = snapshot.gyms[0];
      assert.ok(firstGym, 'Missing first gym in methodology snapshot');
      assert.equal(await article.locator('#methodology-teams .gb-art').count(), firstGym.sizes.length);
      await article.locator('#methodology-cheren .v2-mon-cell').first().waitFor();
      assert.equal(await article.locator('#methodology-cheren [data-item-link] img').count(), expectedItems);
      assert.equal(await article.locator('#methodology-cheren [data-move-link] .cat-img').count(), expectedMoves);
      assert.equal(await article.locator('#methodology-cheren [data-move-link] .v2-mv-bar').count(), expectedMoves);
      const comparison = article.locator('#methodology-cheren');
      const dialog = page.locator('#guide-modal[open]');
      for (const team of cherenTeams) {
        const { id } = team;
        const cards = comparison.locator('.v2-mon-cell').filter({ has: page.locator('[data-trmon^="' + id + ':"]') });
        assert.deepEqual(
          await cards.evaluateAll((nodes) =>
            nodes.map((card) => ({
              species: card.querySelector('.v2-mc-name')?.textContent?.trim() ?? '',
              item: card.querySelector('[data-item-link]')?.textContent?.trim() || '',
              // Strip inline priority badges (e.g. "Mach Punch +1" -> "Mach Punch").
              moves: [...card.querySelectorAll('[data-move-link]')].map((move) =>
                (
                  move.querySelector('.v2-mv-nm')?.firstChild?.textContent ??
                  (move.textContent ?? '').replace(/\s+[+-]\d+$/, '')
                ).trim(),
              ),
            })),
          ),
          team.pokemon.map(({ species, item, moves }) => ({ species, item: item || '', moves })),
        );
        const ace = cards.last();
        const levelText = (await ace.locator('.v2-lv-tag').textContent()) ?? '';
        const level = /\d+/.exec(levelText)?.[0];
        assert.ok(level, `Missing level on trainer ${id} ace`);
        await ace.locator('.v2-mc-hdr').press('Enter');
        await dialog.waitFor({ timeout: 5000 });
        assert.ok(((await dialog.locator('#gm-title').textContent()) ?? '').endsWith('Lv ' + level));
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
                .map((child) => {
                  const prev = child.previousElementSibling;
                  if (!prev) {
                    throw new Error('Missing previous sibling');
                  }
                  return child.getBoundingClientRect().top - prev.getBoundingClientRect().bottom;
                }),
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
            const calculator = section.querySelector('#methodology-roxie-calc');
            if (!note || !calculator) {
              throw new Error('Missing encounter calculator columns');
            }
            return Math.abs(note.getBoundingClientRect().bottom - calculator.getBoundingClientRect().bottom);
          });
          assert.ok(gap <= 120, 'Unbalanced encounter calculator columns at ' + width + 'px');
        }
        const typography = await article.evaluate((el) => {
          const sizes = (selector: string) => [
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
              '#methodology-goals > p',
              'footer p, figcaption:not(.chart-intro)',
            ].map(sizes),
            sections: el.querySelectorAll('h2').length,
            overflow: document.documentElement.scrollWidth > innerWidth,
            inherited: [...el.querySelectorAll('[data-dex],[data-move-link],[data-ab-link],[data-item-link]')].every(
              (node) => {
                if (!node.parentElement) {
                  return false;
                }
                const link = getComputedStyle(node);
                const parent = getComputedStyle(node.parentElement);
                return link.fontSize === parent.fontSize && link.fontWeight === parent.fontWeight;
              },
            ),
          };
        });
        assert.equal(typography.sections, 11);
        assert.ok(typography.inherited);
        assert.ok(!typography.overflow, 'page overflow at ' + width);
        assert.ok(
          typography.levels.every((sizes, i, levels) => {
            const cur = sizes[0];
            const prev = levels[i - 1]?.[0];
            return sizes.length === 1 && cur !== undefined && (i === 0 || (prev !== undefined && cur < prev));
          }),
          JSON.stringify(typography),
        );
        for (const name of ['compare', 'campaign', 'habitats', 'pokemon', 'odds']) {
          const section = page.locator('#methodology-' + name);
          const controls = section.locator('button[aria-pressed], input[type=radio]');
          const measure = async () =>
            section.evaluate((el) =>
              [
                el,
                ...el.querySelectorAll(
                  '.metrics tr, .metrics thead th, button[aria-pressed], input[type=radio], figcaption, details, .picker',
                ),
              ].flatMap((n) => {
                if (n.closest('[aria-hidden=true]') || n.matches('.point')) {
                  return [];
                }
                const r = n.getBoundingClientRect();
                return [r.left + scrollX, r.top + scrollY, r.width, r.height].map((x) => Math.round(x));
              }),
            );
          await doubleRaf(page);
          const initial = await measure();
          assert.ok(await controls.count());
          for (const control of await controls.all()) {
            await control.evaluate((n: HTMLElement) => {
              n.click();
            });
            const after = await measure();
            const i = after.findIndex((v, idx) => v !== initial[idx]);
            assert.equal(
              i,
              -1,
              name + ' at ' + width + 'px, measurement ' + i + ' moved from ' + initial[i] + ' to ' + after[i],
            );
          }
        }
        const index = article.getByRole('navigation', { name: 'Methodology sections' });
        const picker = index.locator('select');
        if (await picker.isVisible()) {
          await picker.selectOption({ index: 8 });
        } else {
          await index.getByRole('link', { name: /The 23 laws/ }).click();
        }
        await page.waitForURL('**/methodology#methodology-laws');
        await index
          .locator('.rail a[aria-current][href$="#methodology-laws"]')
          .waitFor({ state: 'attached', timeout: 3000 });
        const heading = await article.locator('#methodology-laws h2').boundingBox();
        const bar = await index.boundingBox();
        assert.ok(heading && bar, 'Missing methodology laws heading or index bounds');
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
        assert.equal(await results.count(), 23);
        await index
          .locator('a[href$="#methodology-goals"]')
          .first()
          .evaluate((a: HTMLElement) => {
            a.click();
          });
        await page.waitForURL('**/methodology#methodology-goals');
        console.log(width, 'stable');
      }
    },
    { baseURL },
  );
};

const explicitUrl = process.argv[2];
if (explicitUrl) {
  await withBrowser(async (browser) => runAudit(browser, explicitUrl));
} else {
  await withPreviewBrowser(runAudit);
}
