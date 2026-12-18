import { execFileSync } from 'node:child_process';
import { mkdir, writeFile } from 'node:fs/promises';
import { chromium, webkit } from 'playwright-core';
import {
  diagnosticCss,
  height as sampleHeight,
  inspectFrame,
  stride,
  width as sampleWidth,
} from './fling-coverage.mjs';
import { preview } from 'vite-plus';

if (process.env.CI) throw new Error('Fling benchmarks are local only');
const scrub = process.env.SCRUB === '1' || process.env.ARTWORK === '1';
const burst = process.env.BURST === '1';
const ordinary = process.env.ORDINARY === '1';
const output =
  process.env.ARTWORK === '1'
    ? 'reports/fling-artwork'
    : scrub
      ? 'reports/fling-scrub'
      : ordinary
        ? 'reports/fling-ordinary'
        : burst
          ? 'reports/fling-burst'
          : 'reports/fling';
await mkdir(output, { recursive: true });
// Playwright records at 25 fps. Decode after the run so analysis never blocks scrolling.
function inspect(path, bounds) {
  const pixels = execFileSync(
    'ffmpeg',
    [
      '-v',
      'error',
      '-i',
      path,
      '-vf',
      `fps=25,scale=${sampleWidth}:${sampleHeight},format=rgb24`,
      '-f',
      'rawvideo',
      '-',
    ],
    { maxBuffer: 192 * 1024 * 1024 },
  );
  const frames = [];
  let streak = 0;
  let worst = 0;
  let lowDetailStreak = 0;
  let worstLowDetail = 0;
  // A white corner marker bounds the gesture in the recording, independently
  // of browser startup, frame delivery delays and encoder timestamps.
  let partialStreak = 0;
  let worstPartial = 0;
  for (let i = 0; i < pixels.length / stride; i++) {
    const data = pixels.subarray(i * stride, (i + 1) * stride);
    const corner = (sampleWidth + 1) * 3;
    if (Math.min(data[corner], data[corner + 1], data[corner + 2]) < 210) continue;
    const frame = inspectFrame(data, bounds);
    const { blank, detail, partial } = frame;
    frames.push({ ms: i * 40, ...frame });
    partialStreak = partial ? partialStreak + 1 : 0;
    worstPartial = Math.max(worstPartial, partialStreak);
    streak = blank ? streak + 1 : 0;
    worst = Math.max(worst, streak);
    // The repeated loading pattern has contrast but no readable content.
    // Measure consecutive frames so isolated sparse map rows don't fail a run.
    lowDetailStreak = detail < 6 ? lowDetailStreak + 1 : 0;
    worstLowDetail = Math.max(worstLowDetail, lowDetailStreak);
  }
  if (frames.length < 10) throw new Error('Too few recorded frames');
  return {
    samples: frames.length,
    bounds,
    partialMs: frames.filter((f) => f.partial).length * 40,
    fullFallbackMs: frames.filter((f) => f.fullFallback).length * 40,
    worstPartialMs: worstPartial * 40,
    firstPartialMs: frames.find((f) => f.partial)?.ms,

    lowDetailMs: frames.filter((f) => f.detail < 6).length * 40,
    worstLowDetailMs: worstLowDetail * 40,
    blankMs: frames.filter((f) => f.blank).length * 40,
    worstMs: worst * 40,
    frames,
  };
}
// A slow chapter must neither stall native travel nor pull the reader back
// after a reversal. Keep the response blocked through both movements.
async function checkReversal(browser, url) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 1613 }, serviceWorkers: 'block' });
  const gate = Promise.withResolvers();
  const chapterUrl = /\/chunks\/ch-11\.[^./]+\.json/;
  try {
    await page.route(chapterUrl, async (route) => {
      await gate.promise;
      await route.continue();
    });
    const requested = page.waitForRequest(chapterUrl);
    await page.goto(url + '#ch-5');
    await page.waitForFunction(
      () => scrollY > 0 && window.hydrateSection && !document.documentElement.dataset.bootHash,
    );
    await page.waitForTimeout(600);
    await page.mouse.move(6, 720);
    const initial = await page.evaluate(() => scrollY);
    if (await page.locator('#view-guide[data-milestone]').count()) {
      await page.locator('.j-step[data-sec="ch-11"]').click();
      await requested;
      await page.locator('.j-step[data-sec="ch-5"]').click();
      const completed = page.waitForResponse(chapterUrl);
      gate.resolve();
      await (await completed).finished();
      await page.waitForTimeout(300);
      if (!(await page.locator('#ch-5').isVisible()) || (await page.locator('#ch-11').isVisible()))
        throw new Error('An obsolete response replaced the selected page');
      return;
    }
    const distance = await page.evaluate(() => document.getElementById('ch-11').getBoundingClientRect().top + 3300);
    await page.mouse.wheel(0, distance);
    await requested;
    await page.waitForFunction(() => {
      const rect = document.getElementById('ch-11').getBoundingClientRect();
      return rect.top < 0 && rect.bottom > innerHeight;
    });
    await page.mouse.wheel(0, -distance);
    await page.waitForFunction((start) => Math.abs(scrollY - start) < 1500, initial);
    const reversed = await page.evaluate(() => scrollY);
    const completed = page.waitForResponse(chapterUrl);
    gate.resolve();
    await (await completed).finished();
    await page.waitForTimeout(300);
    if (
      !(await page.evaluate(
        (start) => Math.abs(scrollY - start) < 100 && document.getElementById('ch-11').classList.contains('lazy-sec'),
        reversed,
      ))
    )
      throw new Error('An obsolete chapter mounted after reversal');
  } finally {
    gate.resolve();
    await page.close();
  }
}

const server = await preview({ preview: { host: '127.0.0.1', port: 0, open: false } });
const results = [];
try {
  for (const engine of [chromium, webkit]) {
    const browser = await engine.launch();
    try {
      if (scrub) await checkReversal(browser, server.resolvedUrls.local[0]);
      // Include a sustained trackpad-like scroll on a tall desktop alongside
      // the larger jumps that can skip an entire viewport per wheel event.
      for (const { width, height, steps, delta } of scrub
        ? [{ width: 1280, height: 1613, steps: 0, delta: null }]
        : ordinary
          ? [{ width: 1280, height: 1613, steps: 90, delta: 220 }]
          : burst
            ? [{ width: 1280, height: 1613, steps: 5, delta: null }]
            : [
                { width: 1280, height: 1100, steps: 40, delta: 1800 },
                { width: 390, height: 844, steps: 40, delta: 1800 },
                { width: 1280, height: 1613, steps: 105, delta: 550 },
              ]) {
        const context = await browser.newContext({
          viewport: { width, height },
          deviceScaleFactor: scrub ? 2 : 1,
          serviceWorkers: 'block',
          colorScheme: 'dark',
          recordVideo: { dir: output, size: { width, height } },
        });
        const page = await context.newPage();
        const video = page.video();
        const errors = [];
        page.on('pageerror', (e) => errors.push(e.message));
        await page.goto(server.resolvedUrls.local[0] + (ordinary ? '#ch-8' : burst ? '#ch-3' : '#ch-5'));
        await page.waitForFunction(
          () =>
            typeof window._refreshJourneyBar === 'function' &&
            scrollY > 0 &&
            !document.documentElement.dataset.bootHash,
        );
        const paged = Boolean(await page.locator('#view-guide[data-milestone]').count());
        if (paged && scrub) {
          await page.locator('.j-step[data-sec="ch-10"]').click();
          await page.waitForSelector('#ch-10:not(.lazy-sec)');
        }
        if (paged && ordinary) await page.evaluate(() => window.scrollTo(0, 21_000));
        await page.addStyleTag({ content: diagnosticCss });
        await page.waitForTimeout(600);
        const bounds = await page.evaluate(
          ([w, h]) => {
            const guide = document.getElementById('view-guide').getBoundingClientRect();
            const header = document.getElementById('site-header').getBoundingClientRect();
            const main = document.getElementById('main-content');
            const shell = getComputedStyle(main);
            const backdrop = getComputedStyle(main, '::before');
            // WebKit paints the shell itself. Chromium uses a solid fixed
            // backing with the same outer edges and no chapter pattern.
            const webkitShell = CSS.supports('-webkit-nbsp-mode: space');
            const backing = webkitShell ? shell : backdrop;
            if (
              backing.backgroundColor !== 'rgb(255, 0, 255)' ||
              backing.boxSizing !== 'border-box' ||
              backing.width !== shell.width ||
              backing.borderLeftWidth !== shell.borderLeftWidth ||
              backing.borderRightWidth !== shell.borderRightWidth ||
              (webkitShell ? backdrop.content !== 'none' : backdrop.position !== 'fixed')
            )
              throw new Error('Fallback edges do not match the guide');
            const nav = document.querySelector('.mob-bnav')?.getBoundingClientRect().height ?? 0;
            return {
              left: Math.ceil((guide.left * w) / innerWidth),
              right: Math.floor((guide.right * w) / innerWidth),
              top: Math.ceil((header.bottom * h) / innerHeight),
              bottom: Math.floor(((innerHeight - nav) * h) / innerHeight),
            };
          },
          [sampleWidth, sampleHeight],
        );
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
        await page.evaluate(() => {
          const safari = document.documentElement.dataset.safari === '1';
          const nativeLimit = safari ? Math.max(1200, innerHeight) : 480;
          let lastSmallStep = -Infinity;
          window.intercepted = 0;
          window.addEventListener(
            'wheel',
            (event) => {
              if (Math.abs(event.deltaY) >= nativeLimit) return;
              // Safari explicitly applies the first sample during handoff.
              // Every subsequent sample in a sustained gesture must be native.
              if (event.defaultPrevented && (!safari || event.timeStamp - lastSmallStep < 400)) window.intercepted++;
              lastSmallStep = event.timeStamp;
            },
            { passive: true },
          );
        });
        let furthest = initial;
        if (scrub) {
          if (process.env.ARTWORK === '1') {
            // Run separately from the paint benchmark. Layout reads inside
            // animation frames change the timing of the compositor test.
            await page.evaluate(() => {
              const header = document.getElementById('site-header').getBoundingClientRect().bottom;
              let previous = scrollY;
              const stats = { movingFrames: 0, pendingFrames: 0, maps: 0, sprites: 0 };
              window.artwork = stats;
              function sample() {
                if (!document.getElementById('fling-recording')) return;
                requestAnimationFrame(sample);
                if (previous === scrollY) return;
                previous = scrollY;
                stats.movingFrames++;
                let missing = false;
                for (const img of document.querySelectorAll('#view-guide img')) {
                  const deferred = img.matches('[data-map],[data-mon],[data-item],[data-trspr]') && !img.dataset.hyd;
                  if (!deferred && img.complete && img.naturalWidth) continue;
                  const r = img.getBoundingClientRect();
                  if (
                    !r.width ||
                    !r.height ||
                    r.bottom <= header ||
                    r.top >= innerHeight ||
                    r.right <= 0 ||
                    r.left >= innerWidth
                  )
                    continue;
                  missing = true;
                  if (img.dataset.map) stats.maps++;
                  else stats.sprites++;
                }
                if (missing) stats.pendingFrames++;
              }
              sample();
            });
          }
          // Start in chapter five and accelerate through chapter boundaries.
          // Chromium scales intercepted event deltas by device pixel ratio.
          // Small samples travel natively, in CSS pixels in both engines.
          for (const sign of [1, 1, 1, -1, 1, 1]) {
            for (const dy of [230, 840, 1870, 2780, 4300, 5020, 3690, 2370, 1240, 510, 230, 60]) {
              await page.mouse.wheel(0, sign * dy * (engine === chromium && dy >= 480 ? 2 : 1));
            }
            await page.waitForTimeout(180);
            furthest = Math.max(furthest, await page.evaluate(() => scrollY));
          }
        } else if (ordinary) {
          for (let i = 0; i < steps; i++) await page.mouse.wheel(0, -Number(delta));
          await page.waitForTimeout(300);
          furthest = await page.evaluate(() => scrollY);
          for (let i = 0; i < steps; i++) await page.mouse.wheel(0, delta);
        } else if (burst) {
          await page.mouse.move(700, 520);
          for (const [id, offset] of [
            ['ch-4', 3500],
            ['ch-6', 11_500],
          ]) {
            if (paged) {
              await page.locator('.j-step[data-sec="' + id + '"]').click();
              await page.waitForFunction((id) => location.hash === '#' + id, id);
            }
            const distance = await page.evaluate(
              ([id, offset]) => document.getElementById(id).getBoundingClientRect().top + offset,
              [id, offset],
            );
            for (let i = 0; i < steps; i++) await page.mouse.wheel(0, Math.round(distance / steps));
            await page.waitForTimeout(900);
            furthest = await page.evaluate((id) => {
              const chapter = document.getElementById(id);
              const r = chapter.getBoundingClientRect();
              if (r.top >= innerHeight || r.bottom <= 0 || chapter.classList.contains('lazy-sec'))
                throw new Error('Missed ' + id);
              if (
                id === 'ch-6' &&
                ![...chapter.querySelectorAll('.vblock[data-vb-mounted]')].some(
                  (el) =>
                    el.textContent.includes('Chargestone Cave') &&
                    el.getBoundingClientRect().top < innerHeight &&
                    el.getBoundingClientRect().bottom > 0,
                )
              )
                throw new Error('Missed Chargestone Cave');
              return scrollY;
            }, id);
          }
        } else
          for (const sign of [1, -1]) {
            for (let i = 0; i < steps; i++) await page.mouse.wheel(0, sign * delta);
            if (sign === 1) furthest = await page.evaluate(() => scrollY);
          }

        await page.waitForTimeout(900);
        const final = await page.evaluate(() => {
          if (window.intercepted) throw new Error('Guide intercepted a native wheel movement');
          document.getElementById('fling-recording').remove();
          return scrollY;
        });
        const artwork = await page.evaluate(() => window.artwork);
        if (artwork && (!artwork.movingFrames || artwork.pendingFrames))
          errors.push('Incomplete artwork: ' + JSON.stringify(artwork));
        await page.waitForTimeout(150);
        await context.close();
        const path = await video.path();
        if (
          scrub
            ? final - initial < 67_000
            : ordinary
              ? initial - furthest < 17_000 || final - furthest < 17_000
              : furthest - initial < 10_000 || (!burst && furthest - final < 10_000)
        )
          throw new Error('Insufficient scroll travel ' + JSON.stringify({ initial, furthest, final }));
        const { frames, ...stats } = inspect(path, bounds);
        const result = {
          browser: engine.name(),
          width,
          height,
          delta,
          initial,
          furthest,
          final,
          path,
          artwork,
          ...stats,
        };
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

if (results.some((result) => result.worstLowDetailMs >= 1000)) {
  throw new Error('A full second without guide detail. Review the timestamps and recordings in ' + output);
}

if (results.some((result) => result.partialMs > 0 || result.fullFallbackMs > 0)) {
  throw new Error('Partial or full guide fallbacks detected. Inspect the timestamps and affected lanes in ' + output);
}
