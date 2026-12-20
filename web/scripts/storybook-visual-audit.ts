import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import type { AddressInfo } from 'node:net';
import { doubleRaf, withBrowser, withPage } from './lib/preview-browser.ts';

interface StorybookIndexEntry {
  readonly id: string;
  readonly title: string;
  readonly name: string;
  readonly type?: string | undefined;
}

interface StorybookIndexFile {
  readonly v?: number | undefined;
  readonly entries: Record<string, StorybookIndexEntry>;
}

interface AuditViewport {
  readonly name: 'desktop' | 'mobile';
  readonly width: number;
  readonly height: number;
}

type AuditTheme = 'dark' | 'light';

interface ImageAuditReport {
  readonly total: number;
  readonly broken: ReadonlyArray<string>;
}

interface LayoutAuditReport {
  readonly scrollWidth: number;
  readonly innerWidth: number;
  readonly appliedTheme: string;
  readonly rootChildCount: number;
}

interface AuditResultRow {
  readonly storyId: string;
  readonly theme: AuditTheme;
  readonly viewport: AuditViewport['name'];
  readonly screenshotPath: string;
  readonly imageCount: number;
  readonly brokenImages: ReadonlyArray<string>;
  readonly scrollWidth: number;
  readonly innerWidth: number;
  readonly overflowPx: number;
  readonly appliedTheme: string;
  readonly errors: ReadonlyArray<string>;
}

const WEB_ROOT = path.resolve(import.meta.dirname, '..');
const STATIC_DIR = path.join(WEB_ROOT, 'storybook-static');
const SCREENSHOT_DIR = path.join(WEB_ROOT, 'reports', 'storybook-screenshots');

const THEMES: ReadonlyArray<AuditTheme> = ['dark', 'light'];
const VIEWPORTS: ReadonlyArray<AuditViewport> = [
  { name: 'desktop', width: 1280, height: 900 },
  { name: 'mobile', width: 390, height: 844 },
];

const MIME_TYPES: Record<string, string> = {
  '.css': 'text/css; charset=utf-8',
  '.gif': 'image/gif',
  '.html': 'text/html; charset=utf-8',
  '.ico': 'image/x-icon',
  '.jpeg': 'image/jpeg',
  '.jpg': 'image/jpeg',
  '.js': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
  '.webp': 'image/webp',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
};

function getMimeType(filePath: string): string {
  const ext = path.extname(filePath).toLowerCase();
  return MIME_TYPES[ext] ?? 'application/octet-stream';
}

function isAddressInfo(address: string | AddressInfo | null): address is AddressInfo {
  return address !== null && typeof address !== 'string';
}

function resolveStaticFile(rootDir: string, requestUrl: string): string | null {
  const pathname = decodeURIComponent((requestUrl.split('?')[0] ?? '/').replaceAll('\\', '/'));
  const relativePath = pathname === '/' ? 'index.html' : pathname.replace(/^\/+/, '');
  const resolved = path.resolve(rootDir, relativePath);
  if (!resolved.startsWith(rootDir + path.sep) && resolved !== rootDir) {
    return null;
  }
  return resolved;
}

async function withStaticServer<T>(rootDir: string, fn: (baseUrl: string) => Promise<T>): Promise<T> {
  const server = http.createServer((req, res) => {
    const filePath = resolveStaticFile(rootDir, req.url ?? '/');
    if (!filePath) {
      res.writeHead(403, { 'content-type': 'text/plain; charset=utf-8' });
      res.end('Forbidden');
      return;
    }

    fs.stat(filePath, (statErr, stat) => {
      if (statErr || !stat.isFile()) {
        res.writeHead(404, { 'content-type': 'text/plain; charset=utf-8' });
        res.end('Not Found');
        return;
      }

      res.writeHead(200, { 'content-type': getMimeType(filePath) });
      fs.createReadStream(filePath).pipe(res);
    });
  });

  await new Promise<void>((resolve, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', () => {
      resolve();
    });
  });

  try {
    const address = server.address();
    if (!isAddressInfo(address)) {
      throw new Error('Static Storybook HTTP server did not bind a TCP port');
    }
    return await fn(`http://127.0.0.1:${address.port}`);
  } finally {
    await new Promise<void>((resolve) => {
      server.close(() => {
        resolve();
      });
    });
  }
}

function loadStoryEntries(): ReadonlyArray<StorybookIndexEntry> {
  const indexPath = path.join(STATIC_DIR, 'index.json');
  if (!fs.existsSync(indexPath)) {
    throw new Error(`Missing ${indexPath}. Run "bun run build-storybook" first.`);
  }
  const raw = fs.readFileSync(indexPath, 'utf8');
  const parsed: StorybookIndexFile = JSON.parse(raw);
  const stories: Array<StorybookIndexEntry> = [];
  for (const entry of Object.values(parsed.entries)) {
    if (entry.type === undefined || entry.type === 'story') {
      stories.push(entry);
    }
  }
  return stories.sort((a, b) => a.id.localeCompare(b.id));
}

async function runAudit(): Promise<void> {
  const stories = loadStoryEntries();
  if (stories.length === 0) {
    throw new Error('No stories discovered in storybook-static/index.json');
  }

  fs.rmSync(SCREENSHOT_DIR, { recursive: true, force: true });
  fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

  const results: Array<AuditResultRow> = [];

  await withStaticServer(STATIC_DIR, async (baseUrl) => {
    await withBrowser(async (browser) => {
      for (const viewport of VIEWPORTS) {
        await withPage(
          browser,
          async (page) => {
            for (const story of stories) {
              for (const theme of THEMES) {
                const errors: Array<string> = [];
                const onPageError = (err: Error): void => {
                  errors.push(`pageerror: ${err.message}`);
                };
                const onConsole = (msg: { type: () => string; text: () => string }): void => {
                  if (msg.type() === 'error') {
                    errors.push(`console.error: ${msg.text()}`);
                  }
                };
                const onRequestFailed = (req: {
                  url: () => string;
                  failure: () => { errorText: string } | null;
                }): void => {
                  const reason = req.failure()?.errorText ?? 'requestfailed';
                  errors.push(`network: ${req.url()} (${reason})`);
                };

                page.on('pageerror', onPageError);
                page.on('console', onConsole);
                page.on('requestfailed', onRequestFailed);

                try {
                  const url = `${baseUrl}/iframe.html?id=${encodeURIComponent(story.id)}&viewMode=story&globals=theme:${theme}`;
                  await page.goto(url, { waitUntil: 'networkidle' });
                  await page.waitForSelector('#storybook-root > *', { state: 'attached', timeout: 15_000 });

                  const imageReport: ImageAuditReport = await page.evaluate(async () => {
                    const imgs = Array.from(document.querySelectorAll('img'));
                    for (const img of imgs) {
                      if (img.loading === 'lazy') {
                        img.loading = 'eager';
                      }
                    }

                    await Promise.all(
                      imgs.map(
                        (img) =>
                          new Promise<void>((resolve) => {
                            if (img.complete) {
                              resolve();
                              return;
                            }
                            const done = (): void => {
                              img.removeEventListener('load', done);
                              img.removeEventListener('error', done);
                              resolve();
                            };
                            img.addEventListener('load', done);
                            img.addEventListener('error', done);
                          }),
                      ),
                    );

                    if (document.fonts && 'ready' in document.fonts) {
                      await document.fonts.ready;
                    }

                    const broken: Array<string> = [];
                    for (const img of imgs) {
                      if (!img.complete || img.naturalWidth === 0) {
                        broken.push(img.getAttribute('src') ?? '(missing src)');
                      }
                    }
                    return { total: imgs.length, broken };
                  });

                  await doubleRaf(page);

                  const layoutReport: LayoutAuditReport = await page.evaluate(() => {
                    const root = document.getElementById('storybook-root');
                    return {
                      scrollWidth: document.documentElement.scrollWidth,
                      innerWidth: window.innerWidth,
                      appliedTheme: document.documentElement.dataset['theme'] ?? '',
                      rootChildCount: root ? root.childElementCount : 0,
                    };
                  });

                  if (layoutReport.rootChildCount === 0) {
                    errors.push('Story root rendered 0 child elements');
                  }
                  if (layoutReport.appliedTheme !== theme) {
                    errors.push(`Expected data-theme="${theme}", got "${layoutReport.appliedTheme}"`);
                  }

                  const overflowPx = Math.max(0, layoutReport.scrollWidth - layoutReport.innerWidth);
                  const filename = `${story.id}--${theme}--${viewport.name}.png`;
                  const screenshotPath = path.join(SCREENSHOT_DIR, filename);

                  await page.screenshot({
                    path: screenshotPath,
                    fullPage: true,
                    animations: 'disabled',
                  });

                  results.push({
                    storyId: story.id,
                    theme,
                    viewport: viewport.name,
                    screenshotPath,
                    imageCount: imageReport.total,
                    brokenImages: imageReport.broken,
                    scrollWidth: layoutReport.scrollWidth,
                    innerWidth: layoutReport.innerWidth,
                    overflowPx,
                    appliedTheme: layoutReport.appliedTheme,
                    errors,
                  });
                } finally {
                  page.off('pageerror', onPageError);
                  page.off('console', onConsole);
                  page.off('requestfailed', onRequestFailed);
                }
              }
            }
          },
          { viewport: { width: viewport.width, height: viewport.height }, deviceScaleFactor: 1 },
        );
      }
    });
  });

  let totalErrors = 0;
  let totalBrokenImages = 0;
  let totalOverflows = 0;

  console.log('\nStorybook Visual Audit Summary');
  console.log('='.repeat(96));
  console.log(
    `${'Story ID'.padEnd(44)} ${'Theme'.padEnd(7)} ${'Viewport'.padEnd(9)} ${'Imgs'.padStart(4)} ${'Overflow'.padStart(9)} ${'Status'.padStart(8)}`,
  );
  console.log('-'.repeat(96));

  for (const row of results) {
    const hasOverflow = row.overflowPx > 1;
    const hasBroken = row.brokenImages.length > 0;
    const hasErr = row.errors.length > 0;
    if (hasErr) {
      totalErrors += row.errors.length;
    }
    if (hasBroken) {
      totalBrokenImages += row.brokenImages.length;
    }
    if (hasOverflow) {
      totalOverflows += 1;
    }
    const status = hasErr || hasBroken || hasOverflow ? 'FAIL' : 'PASS';
    console.log(
      `${row.storyId.slice(0, 44).padEnd(44)} ${row.theme.padEnd(7)} ${row.viewport.padEnd(9)} ${String(row.imageCount).padStart(4)} ${`${row.overflowPx}px`.padStart(9)} ${status.padStart(8)}`,
    );
    if (hasBroken) {
      console.error(`  Broken images: ${row.brokenImages.join(', ')}`);
    }
    if (hasOverflow) {
      console.error(`  Horizontal overflow: scrollWidth=${row.scrollWidth} > innerWidth=${row.innerWidth}`);
    }
    for (const err of row.errors) {
      console.error(`  Error: ${err}`);
    }
  }

  console.log('='.repeat(96));
  console.log(
    `Checked ${stories.length} stories x ${THEMES.length} themes x ${VIEWPORTS.length} viewports = ${results.length} screenshots -> ${path.relative(WEB_ROOT, SCREENSHOT_DIR)}`,
  );
  console.log(`Errors: ${totalErrors} | Broken images: ${totalBrokenImages} | Horizontal overflows: ${totalOverflows}`);

  if (totalErrors > 0 || totalBrokenImages > 0 || totalOverflows > 0) {
    process.exitCode = 1;
  }
}

await runAudit();
