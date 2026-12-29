import type { Browser, BrowserContextOptions, BrowserType, LaunchOptions, Page } from 'playwright-core';
import { chromium } from 'playwright-core';
import type { InlineConfig, PreviewServer } from 'vite-plus';
import { preview } from 'vite-plus';

export const CHROME_CHANNEL: string | undefined = process.env['CHROME_CHANNEL'] || undefined;
export const DEFAULT_CONTEXT_OPTIONS = { serviceWorkers: 'block' } as const;

export async function doubleRaf(page: Page): Promise<void> {
  await page.evaluate(
    async () =>
      new Promise<void>((resolve) => {
        requestAnimationFrame(() => {
          requestAnimationFrame(() => {
            resolve();
          });
        });
      }),
  );
}

export async function newCleanPage(browser: Browser, options: BrowserContextOptions = {}): Promise<Page> {
  return browser.newPage({ ...DEFAULT_CONTEXT_OPTIONS, ...options });
}

export async function withPage<T>(
  browser: Browser,
  fn: (page: Page) => Promise<T> | T,
  options: BrowserContextOptions = {},
): Promise<T> {
  const page = await newCleanPage(browser, options);

  try {
    return await fn(page);
  } finally {
    await page.close();
  }
}

export interface WithBrowserOptions {
  readonly engine?: BrowserType;
  readonly launchOptions?: LaunchOptions;
}

export interface WithPreviewBrowserOptions extends WithBrowserOptions {
  readonly previewOptions?: InlineConfig;
}

export async function withBrowser<T>(
  fn: (browser: Browser) => Promise<T> | T,
  { engine = chromium, launchOptions }: WithBrowserOptions = {},
): Promise<T> {
  const mergedLaunchOptions: LaunchOptions | undefined =
    engine === chromium && CHROME_CHANNEL && launchOptions?.channel === undefined
      ? { channel: CHROME_CHANNEL, ...launchOptions }
      : launchOptions;
  const browser = await engine.launch(mergedLaunchOptions);

  try {
    return await fn(browser);
  } finally {
    await browser.close();
  }
}

export async function withPreviewServer<T>(
  fn: (baseUrl: string, server: PreviewServer) => Promise<T> | T,
  previewOptions?: InlineConfig,
): Promise<T> {
  const server = await preview({
    ...previewOptions,
    preview: {
      host: '127.0.0.1',
      port: 0,
      open: false,
      ...previewOptions?.preview,
    },
  });

  try {
    let baseUrl = server.resolvedUrls?.local?.[0];

    if (!baseUrl) {
      const address = server.httpServer.address();

      if (!address || typeof address === 'string') {
        throw new Error('Vite+ preview did not bind a TCP port');
      }

      baseUrl = `http://127.0.0.1:${address.port}/`;
    }

    return await fn(baseUrl, server);
  } finally {
    await server.close();
  }
}

export async function withPreviewBrowser<T>(
  fn: (browser: Browser, baseUrl: string, server: PreviewServer) => Promise<T> | T,
  { engine = chromium, launchOptions, previewOptions }: WithPreviewBrowserOptions = {},
): Promise<T> {
  return withPreviewServer(
    async (baseUrl, server) =>
      withBrowser(
        async (browser) => fn(browser, baseUrl, server),
        launchOptions === undefined ? { engine } : { engine, launchOptions },
      ),
    previewOptions,
  );
}

export async function selectZoneChapter(page: Page, id: string) {
  await page.locator('#tb-zone-index-btn:visible, #tb-mob-ch-btn:visible').click();
  await page.locator(`.zi-ch-tab[data-chapter="${id}"]`).click();
  return page.locator('.zi-jump-ch, .zi-fs-chapters-band > button');
}

export async function jumpToChapter(page: Page, id: string) {
  const jump = await selectZoneChapter(page, id);
  await jump.click();
}
