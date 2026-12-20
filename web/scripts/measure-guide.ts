// Refresh after exporting the guide or changing card CSS. Use real production
// fonts, map aspect ratios and responsive rules, one chapter at a time.
import { readFile, writeFile } from 'node:fs/promises';
import { withPreviewBrowser } from './lib/preview-browser.ts';

interface GuideSectionMeta {
  readonly id: string;
  readonly chunkUrl: string;
  readonly headerHtml: string;
  readonly vblockCount?: number;
}

interface GuideMeta {
  readonly guideSections: ReadonlyArray<GuideSectionMeta>;
}

interface GuideChunk {
  readonly shell: string;
  readonly blocks: string[];
  readonly packs: ReadonlyArray<{ readonly start: number; readonly url: string }>;
}

const readJson = async <T>(file: string): Promise<T> => JSON.parse(await readFile(file, 'utf8')) as T;
const { guideSections } = await readJson<GuideMeta>('src/generated/meta.json');
const chapters = guideSections.filter((s): s is GuideSectionMeta & { readonly vblockCount: number } =>
  Boolean(s.vblockCount),
);
const output: Record<string, number[][]> = {};

await withPreviewBrowser(async (browser, baseURL) => {
  const page = await browser.newPage({ serviceWorkers: 'block' });
  await page.goto(baseURL);
  await page.waitForFunction(
    () => typeof (window as Window & { hydrateSection?: unknown }).hydrateSection === 'function',
  );
  for (const { id, chunkUrl, headerHtml, vblockCount } of chapters) {
    const { shell, blocks, packs } = await readJson<GuideChunk>('public/' + chunkUrl);
    for (const pack of packs) {
      const items = await readJson<string[]>('public/' + pack.url);
      for (const [index, html] of items.entries()) {
        blocks[pack.start + index] = html;
      }
    }
    await page.evaluate(
      async (payload: { id: string; headerHtml: string; shell: string; blocks: string[] }) => {
        const w = window as Window & {
          hydrateSection?: (el: Element, opts: { force: boolean }) => Promise<void>;
          hydrateImgsNow?: (el: Element) => void;
        };
        const guide = document.getElementById('view-guide');
        if (!guide || !w.hydrateSection || !w.hydrateImgsNow) {
          throw new Error('Missing guide hydration hooks');
        }
        const chapter = document.createElement('section');
        chapter.className = 'chapter lazy-sec';
        chapter.id = 'measure-' + payload.id;
        chapter.innerHTML = payload.headerHtml;
        const template = document.createElement('template');
        template.className = 'sec-tpl';
        template.innerHTML = payload.shell;
        for (const slot of template.content.querySelectorAll<HTMLElement>('.vblock')) {
          slot.innerHTML = payload.blocks[Number(slot.dataset['vb'])] ?? '';
          slot.style.minHeight = '';
          slot.dataset['vbMounted'] = '1';
        }
        chapter.append(template);
        guide.append(chapter);
        await w.hydrateSection(chapter, { force: true });
        w.hydrateImgsNow(chapter);
        await Promise.all(
          [...chapter.querySelectorAll<HTMLImageElement>('img[data-map]')].map(async (img) =>
            img.decode().catch(() => {
              /* Ignore decode errors for optional map artwork. */
            }),
          ),
        );
        await document.fonts.ready;
      },
      { id, headerHtml, shell, blocks },
    );
    const sizes: number[][] = [];
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 900 });
      const heights = await page.evaluate(async (chapterId: string) => {
        const chapter = document.getElementById('measure-' + chapterId);
        if (!chapter) {
          throw new Error('Missing chapter measure-' + chapterId);
        }
        await new Promise<void>((resolve) => {
          requestAnimationFrame(() => {
            requestAnimationFrame(() => {
              resolve();
            });
          });
        });
        const measured = [Math.round(chapter.getBoundingClientRect().height)];
        for (const slot of chapter.querySelectorAll<HTMLElement>('.vblock')) {
          measured[1 + Number(slot.dataset['vb'])] = Math.round(slot.getBoundingClientRect().height);
        }
        return measured;
      }, id);
      if (heights.length !== vblockCount + 1 || heights.some((n) => !(n > 0))) {
        throw new Error(id + ' ' + JSON.stringify(heights));
      }
      sizes.push(heights);
    }
    output[id] = sizes;
    console.log(
      id,
      sizes.map((s) => s[0]),
    );
    await page.evaluate((chapterId: string) => {
      document.getElementById('measure-' + chapterId)?.remove();
    }, id);
  }
  await writeFile('src/lib/guide-heights.json', JSON.stringify(output, null, 2) + '\n');
});
