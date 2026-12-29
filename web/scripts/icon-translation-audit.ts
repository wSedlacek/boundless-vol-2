// Run after i18n:check against the production build. The catalog scanner sees
// plain text, while the live guide replaces decorative characters with SVGs.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { withPreviewBrowser } from './lib/preview-browser.ts';

interface InventoryUnit {
  readonly source: string;
  readonly targets: Readonly<Record<string, string>>;
}

interface InventoryFile {
  readonly units: Readonly<Record<string, InventoryUnit>>;
}

const { units } = JSON.parse(readFileSync('i18n/work/inventory.json', 'utf8')) as InventoryFile;
const candidates = Object.values(units).filter(({ source }) => /[\p{Extended_Pictographic}\p{So}]/u.test(source));
const story = candidates.find(({ source }) => source.startsWith('As soon as Bianca'));
assert.ok(story, 'Missing Aspertia Lookout story in localization inventory');
await withPreviewBrowser(async (browser, baseURL) => {
  const page = await browser.newPage({
    baseURL,
    viewport: { width: 390, height: 900 },
    serviceWorkers: 'block',
  });
  await page.goto('/guide/unwritten/ch-1#sd-tr-161');
  const storySelector = '#sd-tr-161 :is(.v2-you-copy, .sd-story)';
  const card = page.locator(storySelector).first();
  await card.locator('svg').waitFor({ state: 'attached' });
  // Let the actual icon observer choose the affected entries, including
  // leading icons, sentence fragments and icons in the middle of prose.
  const indices = await page.evaluate(
    async (sources: string[]) => {
      const guide = document.querySelector('#view-guide');
      if (!guide) {
        throw new Error('Missing #view-guide');
      }
      const root = document.createElement('div');
      root.hidden = true;
      root.id = 'icon-probes';
      for (const source of sources) {
        const el = document.createElement('p');
        el.textContent = source;
        root.append(el);
      }
      guide.append(root);
      await new Promise<number>(requestAnimationFrame);
      return [...root.children].flatMap((el, i) => (el.querySelector('svg') ? [i] : []));
    },
    candidates.map(({ source }) => source),
  );
  assert.ok(indices.length, 'Icon observer did not run');
  await page.locator('#tb-menu-btn').click();
  for (const code of ['fr', 'it', 'es', 'ja', 'en']) {
    const expected = (unit: InventoryUnit) => (code === 'en' ? unit.source : (unit.targets[code] ?? ''));
    if (code !== 'en') {
      assert.notEqual(expected(story), story.source);
    }
    await page.evaluate((lang: string) => {
      const button = document.querySelector<HTMLElement>('.qx-mob-lang-seg [data-value="' + lang + '"]');
      if (!button) {
        throw new Error('Missing language button ' + lang);
      }
      button.click();
    }, code);
    await page.waitForFunction(
      ([sel, prefix]: [string, string]) => document.querySelector(sel)?.textContent?.startsWith(prefix) ?? false,
      [storySelector, expected(story).split('★')[0] ?? ''] as [string, string],
      { timeout: 10_000 },
    );
    const actual = await page.evaluate(
      ([sel, ids]: [string, number[]]) => {
        const probeRoot = document.querySelector('#icon-probes');
        const storyEl = document.querySelector(sel);
        if (!probeRoot || !storyEl) {
          throw new Error('Missing icon probe containers');
        }
        const probes = probeRoot.children;
        const elements: Array<Element | undefined> = [storyEl, ...ids.map((i) => probes[i])];
        return elements.map((el) =>
          el
            ? [...el.childNodes]
                .map(
                  (n) => (n.nodeType === 1 ? (n as HTMLElement).dataset['uiGlyph'] : undefined) ?? n.textContent ?? '',
                )
                .join('')
                .replaceAll(/\s+/g, ' ')
                .trim()
            : '',
        );
      },
      [storySelector, indices] as [string, number[]],
    );
    assert.equal(actual[0], expected(story), code + ' Aspertia Lookout');
    for (const [n, i] of indices.entries()) {
      const candidate = candidates[i];
      assert.ok(candidate, `Missing candidate ${i}`);
      assert.equal(actual[n + 1], expected(candidate), code + ' ' + candidate.source);
    }
    console.log(code, indices.length, 'icon translations checked');
  }
});
