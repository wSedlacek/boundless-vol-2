// Run with a local dev server. Touching the lockfile simulates a completed Bun install.
import assert from 'node:assert/strict';
import { utimes } from 'node:fs/promises';
import { chromium } from 'playwright-core';

const measureFormat = () =>
  ['.pform-choice:first-child', '.pform-choice:last-child', '.ps-copy', '.patch-action-cta .ui-ic'].map((selector) => {
    const bounds = document.querySelector(selector).getBoundingClientRect();

    return [bounds.left + globalThis.scrollX, bounds.top + globalThis.scrollY, bounds.width, bounds.height];
  });

async function audit() {
  const browser = await chromium.launch({ channel: 'chrome' });

  try {
    const page = await browser.newPage({ baseURL: 'http://127.0.0.1:5173', serviceWorkers: 'block', hasTouch: true });
    page.setDefaultTimeout(15_000);
    const errors = [];
    page.on('pageerror', (error) => errors.push(error.message));
    page.on('response', (response) => {
      if (response.status() >= 400) {
        errors.push(response.url());
      }
    });
    const ready = async () => page.waitForFunction(() => typeof globalThis.setGuideView === 'function');
    await page.goto('/');
    await ready();
    await page.waitForLoadState('networkidle');
    const reload = page.waitForEvent('framenavigated', (frame) => frame === page.mainFrame());
    const now = new Date();
    await utimes(new URL('../bun.lockb', import.meta.url), now, now);
    await reload;
    await ready();
    await page.locator('.tb-search-btn:visible').first().click();
    await page.locator('.us-input').fill('eevee');
    await page.locator('.us-row').filter({ hasText: /eevee/iu }).first().waitFor();
    await page.keyboard.press('Escape');
    await page.locator('.cover a[href="#ch-1"]').click();
    await page.waitForFunction(() => document.querySelector('#ch-1')?.textContent.length > 1000);
    assert.deepEqual(errors, []);
    console.log('Dependency restart, search, and chapter loading passed.');
    // Force an expired import on one navigation. A fresh document must recover.
    await page.route(
      '**/src/main.ts*',
      async (route) => route.fulfill({ status: 504, body: 'Outdated Optimize Dep' }),
      {
        times: 1,
      },
    );
    await page.goto('/', { waitUntil: 'commit' });
    await ready();
    assert.equal(errors.length, 1);
    assert.match(errors.pop(), /src\/main\.ts/u);
    console.log('Expired module recovery passed.');
    let reads = 0;
    await page.route('**/patcher/manifest.json', async (route) => {
      reads += 1;

      return reads <= 2 ? route.fulfill({ json: { schemaVersion: 0 } }) : route.continue();
    });
    await page.goto('/patcher');
    await page.getByRole('button', { name: 'Retry', exact: true }).click();
    await page.getByText('Coming soon...', { exact: true }).first().waitFor();
    assert.equal(reads, 3);
    const initial = await page.evaluate(measureFormat);
    await page.getByRole('radio', { name: /New 3DS/iu }).tap();
    await page.locator('.patch-action-cta').filter({ hasText: '.cia' }).waitFor();
    assert.deepEqual(await page.evaluate(measureFormat), initial, 'Changing output format moved the patcher controls');
    assert.deepEqual(errors, []);
    console.log('Manifest validation, automatic retry, and manual recovery passed.');
  } finally {
    await browser.close();
  }
}

await audit();
