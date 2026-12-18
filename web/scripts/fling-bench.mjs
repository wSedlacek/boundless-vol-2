import { execFileSync } from 'node:child_process';
import { mkdir, writeFile } from 'node:fs/promises';
import { chromium, webkit } from 'playwright-core';
import { preview } from 'vite-plus';

if (process.env.CI) throw new Error('Fling benchmarks are local only');
const output = 'reports/fling';
await mkdir(output, { recursive: true });
// Playwright records at 25 fps. Decode after the run so analysis never blocks scrolling.
function inspect(path) {
  const pixels = execFileSync(
    'ffmpeg',
    ['-v', 'error', '-i', path, '-vf', 'fps=25,scale=200:160,format=gray', '-f', 'rawvideo', '-'],
    { maxBuffer: 64 * 1024 * 1024 },
  );
  const frames = [];
  let streak = 0;
  let worst = 0;
  // A white corner marker bounds the gesture in the recording, independently
  // of browser startup, frame delivery delays and encoder timestamps.
  const stride = 200 * 160;
  for (let i = 0; i < pixels.length / stride; i++) {
    const data = pixels.subarray(i * stride, (i + 1) * stride);
    if (data[201] < 210) continue;
    // Ignore the sticky header, track, margins, scrollbar and floating controls.
    let rows = 0;
    let detail = 0;
    for (let y = 40; y < 152; y++) {
      let min = 255;
      let max = 0;
      for (const value of data.subarray(y * 200 + 20, y * 200 + 180)) {
        min = Math.min(min, value);
        max = Math.max(max, value);
      }
      if (max - min >= 12) rows++;
      if (max - min >= 55) detail++;
    }
    const blank = rows < 6;
    frames.push({ ms: i * 40, rows, detail, blank });
    streak = blank ? streak + 1 : 0;
    worst = Math.max(worst, streak);
  }
  if (frames.length < 10) throw new Error('Too few recorded frames');
  return {
    samples: frames.length,
    lowDetailMs: frames.filter((f) => f.detail < 6).length * 40,
    blankMs: frames.filter((f) => f.blank).length * 40,
    worstMs: worst * 40,
    frames,
  };
}
const server = await preview({ preview: { host: '127.0.0.1', port: 0, open: false } });
const results = [];
try {
  for (const engine of [chromium, webkit]) {
    const browser = await engine.launch();
    try {
      for (const width of [1280, 390]) {
        const height = width === 390 ? 844 : 1100;
        const context = await browser.newContext({
          viewport: { width, height },
          serviceWorkers: 'block',
          colorScheme: 'dark',
          recordVideo: { dir: output, size: { width, height } },
        });
        const page = await context.newPage();
        const video = page.video();
        const errors = [];
        page.on('pageerror', (e) => errors.push(e.message));
        await page.goto(server.resolvedUrls.local[0] + '#ch-5');
        await page.waitForFunction(
          () =>
            typeof window._refreshJourneyBar === 'function' &&
            scrollY > 0 &&
            !document.documentElement.dataset.bootHash,
        );
        await page.waitForTimeout(600);
        const initial = await page.evaluate(() => {
          for (const view of document.querySelectorAll('#main-content > [id^="view-"]:not(#view-guide)')) {
            if (view.getClientRects().length) throw new Error('Inactive route occupies guide space: ' + view.id);
          }
          return scrollY;
        });
        await page.mouse.move(6, height / 2);
        await page.evaluate(() => {
          const marker = document.createElement('div');
          marker.id = 'fling-recording';
          marker.style.cssText =
            'position:fixed;inset:0 auto auto 0;width:24px;height:24px;background:white;pointer-events:none;z-index:2147483647';
          document.body.append(marker);
        });
        let furthest = initial;
        for (const sign of [1, -1]) {
          for (let i = 0; i < 40; i++) await page.mouse.wheel(0, sign * 1800);
          if (sign === 1) furthest = await page.evaluate(() => scrollY);
        }

        await page.waitForTimeout(900);
        const final = await page.evaluate(() => {
          document.getElementById('fling-recording').remove();
          return scrollY;
        });
        await page.waitForTimeout(150);
        await context.close();
        const path = await video.path();
        if (furthest - initial < 10_000 || furthest - final < 10_000)
          throw new Error('Insufficient scroll travel ' + JSON.stringify({ initial, furthest, final }));
        const { frames, ...stats } = inspect(path);
        const result = { browser: engine.name(), width, initial, furthest, final, path, ...stats };
        console.log(result);
        results.push({ ...result, frames });
        if (errors.length) throw new Error(errors.join('\n'));
      }
    } finally {
      await browser.close();
    }
  }
} finally {
  await server.close();
  await writeFile(output + '/results.json', JSON.stringify(results, null, 2) + '\n');
}

if (results.some((result) => result.blankMs > 0)) {
  throw new Error('Blank frames detected. Review the timestamps and recordings in ' + output);
}
