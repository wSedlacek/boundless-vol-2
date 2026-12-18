// Refresh after exporting the guide or changing card CSS. Use real production
// fonts, map aspect ratios and responsive rules, one chapter at a time.
import { readFile, writeFile } from 'node:fs/promises';
import { chromium } from 'playwright-core';
import { preview } from 'vite-plus';

const read = async (file) => JSON.parse(await readFile(file, 'utf8'));
const { guideSections } = await read('src/generated/meta.json');
const chapters = guideSections.filter((s) => s.vblockCount);
const output = {};
const server = await preview({ preview: { host: '127.0.0.1', port: 0, open: false } });
try {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ serviceWorkers: 'block' });
    await page.goto(server.resolvedUrls.local[0]);
    await page.waitForFunction(() => typeof window.hydrateSection === 'function');
    for (const { id, chunkUrl, headerHtml, vblockCount } of chapters) {
      const { shell, blocks, packs } = await read('public/' + chunkUrl);
      for (const pack of packs) {
        const items = await read('public/' + pack.url);
        for (const [index, html] of items.entries()) blocks[pack.start + index] = html;
      }
      await page.evaluate(
        async ({ id, headerHtml, shell, blocks }) => {
          const chapter = document.createElement('section');
          chapter.className = 'chapter lazy-sec';
          chapter.id = 'measure-' + id;
          chapter.innerHTML = headerHtml;
          const template = document.createElement('template');
          template.className = 'sec-tpl';
          template.innerHTML = shell;
          for (const slot of template.content.querySelectorAll('.vblock')) {
            slot.innerHTML = blocks[Number(slot.dataset.vb)];
            slot.style.minHeight = '';
            slot.dataset.vbMounted = '1';
          }
          chapter.append(template);
          document.getElementById('view-guide').append(chapter);
          await window.hydrateSection(chapter, { force: true });
          window.hydrateImgsNow(chapter);
          await Promise.all([...chapter.querySelectorAll('img[data-map]')].map((img) => img.decode().catch(() => {})));
          await document.fonts.ready;
        },
        { id, headerHtml, shell, blocks },
      );
      const sizes = [];
      for (const width of [1280, 390]) {
        await page.setViewportSize({ width, height: 900 });
        const heights = await page.evaluate(async (id) => {
          const chapter = document.getElementById('measure-' + id);
          await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
          const heights = [Math.round(chapter.getBoundingClientRect().height)];
          for (const slot of chapter.querySelectorAll('.vblock'))
            heights[1 + Number(slot.dataset.vb)] = Math.round(slot.getBoundingClientRect().height);
          return heights;
        }, id);
        if (heights.length !== vblockCount + 1 || heights.some((n) => !(n > 0)))
          throw new Error(id + ' ' + JSON.stringify(heights));
        sizes.push(heights);
      }
      output[chunkUrl] = sizes;
      console.log(
        id,
        sizes.map((s) => s[0]),
      );
      await page.evaluate((id) => document.getElementById('measure-' + id).remove(), id);
    }
    await writeFile('src/lib/guide-heights.json', JSON.stringify(output, null, 2) + '\n');
  } finally {
    await browser.close();
  }
} finally {
  await server.close();
}
