// Run after bun run build with node scripts/test-live-tracker.mjs.
import assert from 'node:assert/strict';
import { chromium } from 'playwright-core';
import { preview } from 'vite';

const server = await preview({ preview: { host: '127.0.0.1', port: 0 } });
let browser;
try {
  browser = await chromium.launch({ headless: true, channel: process.env.CHROME_CHANNEL || undefined });
  for (const message of [
    { type: 'battle_end', kind: 'trainer', trainers: [165], result: 'win' },
    { type: 'flag_changed', flagId: 1520 + 165, value: true },
  ]) {
    const page = await browser.newPage({ serviceWorkers: 'block' });
    page.setDefaultTimeout(10_000);
    await page.goto(server.resolvedUrls.local[0] + '#zone-446');
    await page.waitForFunction(() => window.__bb2EnsureProfile);
    await page.evaluate(() => window.__bb2EnsureProfile());
    await page.waitForFunction(() => window.BB2Profile);
    const row = page.locator('#zone-446 .ak-row').filter({ hasText: 'Lass Isabel' }).first();
    const box = row.locator('input[data-trk="tr:165"]');
    await box.waitFor({ state: 'attached' });
    const send = (msg) => page.evaluate((m) => window.BB2Profile.handleLiveMsg(m), msg);
    if (message.type === 'battle_end') {
      await send({ type: 'hello' });
      await page.evaluate(() => window.lsSetAutoFollow(false));
      await send({
        type: 'battle_start',
        kind: 'trainer',
        trainers: [165],
        zoneId: 446,
        opponents: [
          { species: 742, level: 4 },
          { species: 509, level: 5 },
        ],
      });
      const buttons = page.locator('#ls-live-bar .ls-opponent');
      assert.deepEqual(
        (await buttons.allTextContents()).map((s) => s.trim()),
        ['Cutiefly', 'Purrloin'],
      );
      await buttons.first().click();
      const title = page.locator('#gm-title');
      await page.waitForFunction(() => document.querySelector('#gm-title').textContent.includes('Cutiefly'));
      assert.match(await page.locator('#guide-modal').innerText(), /Tinted Lens/);
      await page.keyboard.press('2');
      assert.match(await title.textContent(), /Purrloin/);
      assert.match(await page.locator('#guide-modal').innerText(), /Prankster/);
      await page.keyboard.press('b');
      assert.match(await title.textContent(), /Lass Isabel/);
      await page.evaluate(() => window.closeGuideModal());
      await page.locator('#guide-modal').waitFor({ state: 'hidden' });
      await page.keyboard.press('a');
      assert.match(await page.locator('#ls-af-btn').textContent(), /ON/);
      await page.keyboard.press('a');
      await page.evaluate(() => {
        const input = document.createElement('input');
        document.body.append(input);
        input.focus();
      });
      await page.keyboard.press('a');
      assert.match(await page.locator('#ls-af-btn').textContent(), /OFF/);
      await page.evaluate(() => document.activeElement.remove());
      await send({ type: 'zone_changed', zoneId: 446 });
      await page.keyboard.press('p');
      await page.waitForFunction(() => document.documentElement.dataset.view === 'profile');
      await page.keyboard.press('z');
      await page.waitForFunction(() => document.documentElement.dataset.view === 'guide');
      const bar = page.locator('#ls-live-bar');
      const checkMobile = async (width) => {
        await page.setViewportSize({ width, height: 740 });
        assert.ok(await bar.evaluate((el) => el.scrollWidth <= el.clientWidth && el.offsetHeight <= 96));
        assert.ok(
          await buttons.evaluateAll((els) =>
            els.every((el) => {
              const r = el.getBoundingClientRect();
              return r.width >= 32 && r.height >= 36 && r.left >= 0 && r.right <= innerWidth;
            }),
          ),
        );
      };
      await checkMobile(390);
      await checkMobile(320);
      await send({
        type: 'battle_start',
        kind: 'trainer',
        trainers: [165],
        opponents: [742, 509, 25, 7, 1, 4].map((species) => ({ species, level: 5 })),
      });
      assert.equal(await buttons.count(), 6);
      await checkMobile(390);
      await checkMobile(320);
      await page.setViewportSize({ width: 1280, height: 720 });
      console.log('Live opponent buttons and shortcuts passed');
    }
    await send({ type: 'battle_end', kind: 'trainer', trainers: [165], result: 'loss' });
    assert.equal(await page.locator('.ls-opponent').count(), 0);
    assert.equal(await box.isChecked(), false);
    await send(message);
    assert.equal(await page.evaluate(() => !!window.TRK['tr:165']), true);
    assert.equal(await box.isChecked(), true, message.type);
    assert.equal(await row.evaluate((el) => el.classList.contains('trk-done')), true);
    const pin = (await box.getAttribute('data-mp')).split(':')[1];
    assert.ok(await page.locator('#zone-446 .atlas-pin.collected[data-pi="' + pin + '"]').count());
    await page.close();
    console.log(message.type, 'passed');
  }
} finally {
  await browser?.close();
  server.httpServer.close();
}
