import {
  auditBattleIconPairs,
  auditDexTabs,
  auditCoverBoot,
  auditCasteliaDoors,
  auditProfileRoutes,
  auditSyncBoot,
  auditStaticEncounter,
  auditEncounterMoves,
  auditGrottoLinks,
  auditTutorDirectory,
  auditFacilityRoster,
  auditTutorWidth,
} from './directory-audit.mjs';
// Run against the built guide with "node scripts/layout-audit.mjs [preview URL]".
import {
  auditFastScroll,
  auditTrackLanding,
  auditPageSwitch,
  auditMapMotion,
  mapConnectorError,
  auditColoredHeader,
  auditMapHeader,
  auditWorldMapEntrance,
  nimbasaPoint,
  sectionInView,
  checkSearchPress,
  labelOffset,
  regionFits,
  requestedData,
} from './browser-probes.mjs';
import assert from 'node:assert/strict';
import { chromium } from 'playwright-core';

const baseURL = process.argv[2] || 'http://localhost:4173';
const browser = await chromium.launch({ channel: 'chrome' });

try {
  let delayedChunk = false;
  const journey = await browser.newPage({ baseURL, serviceWorkers: 'block', viewport: { width: 869, height: 1040 } });
  await journey.route('**/chunks/ch-2.*', async (route) => {
    delayedChunk = true;
    await new Promise((resolve) => setTimeout(resolve, 180));
    await route.continue();
  });
  await journey.goto('/#ch-7');
  await journey.waitForFunction(sectionInView, 'ch-7');
  // Keep a destination pack in flight across the idle eviction timer.
  await journey.route('**/chunks/ch-9.p2.*', async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 475));
    await route.continue();
  });
  for (const [from, to, next] of [
    ['ch-7', 'ch-2', 'ch-3'],
    ['ch-2', 'ch-9', 'boss-shauntal'],
  ]) {
    const first = await journey.locator(`.j-step[data-sec="${to}"] .j-dot`).boundingBox();
    const second = await journey.locator(`.j-step[data-sec="${next}"] .j-dot`).boundingBox();
    assert.ok(first && second);
    const landing = journey.waitForFunction(auditTrackLanding, { from, to });
    await journey.mouse.click(first.x + first.width / 2 + (second.x - first.x) * 0.53, first.y + first.height / 2);
    await landing;
  }
  assert.ok(delayedChunk, 'Expected a cold chapter request');
  for (const mode of ['no-preference', 'reduce']) {
    await journey.emulateMedia({ reducedMotion: mode });
    await journey.locator('#tb-patch-btn').hover();
    await journey.evaluate(auditPageSwitch, 'patcher');
    await journey.evaluate(auditPageSwitch, 'guide');
  }
  await journey.route('**/unova_town_map_hit.json*', async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 450));
    await route.continue();
  });
  for (const mode of ['no-preference', 'reduce']) {
    await journey.emulateMedia({ reducedMotion: mode });
    await journey.evaluate(auditWorldMapEntrance);
    await journey.keyboard.press('Escape');
    await journey.locator('.wm-modal:not(.wm-page)').waitFor({ state: 'detached' });
  }
  await journey.close();
  console.log('Cold journey track landing passed');

  // Start outside the guide so we also exercise the first return to its shared header.
  for (const width of [390, 1280]) {
    const page = await browser.newPage({ baseURL, viewport: { width, height: 830 }, serviceWorkers: 'block' });
    await page.goto('/methodology');
    await page.waitForFunction(() => typeof window.setGuideView === 'function');
    await page.locator('#methodology-odds figure button').first().waitFor();
    await page.evaluate(() => document.fonts.ready);
    for (const [section, clicks] of [
      ['research', [1, 2, 0]],
      ['odds', [0, 1, 0, 1]],
    ]) {
      const card = page.locator(`#methodology-${section} figure`).last();
      const geometry = () =>
        card.evaluate((el) => {
          const box = (node) => {
            const { x, y, width, height } = node.getBoundingClientRect();
            return [x, y + scrollY, width, height].map(Math.round);
          };
          return [el, ...el.querySelectorAll('button, figcaption, [aria-live] .bg-muted'), el.nextElementSibling].map(
            box,
          );
        });
      const initial = await geometry();
      for (const index of clicks) {
        await card.locator('button').nth(index).click();
        assert.deepEqual(await geometry(), initial, `${width}px ${section} option ${index}`);
      }
    }
    for (const view of [
      'methodology',
      'guide',
      'dex',
      'profile',
      'ref',
      'map',
      'features',
      'credits',
      'patcher',
      'guide',
    ]) {
      if (view !== 'methodology') await page.evaluate((next) => window.setGuideView(next), view);
      await page.waitForFunction((next) => document.documentElement.dataset.view === next, view);
      for (const selector of ['#tracker-btn', '#journey-dock']) {
        assert.equal(await page.locator(selector).isVisible(), view === 'guide', `${width}px ${view} ${selector}`);
      }
    }
    await page.locator('#tracker-btn').click();
    await page.locator('.guide-modal.is-open').waitFor();
    await page.close();
  }

  for (const width of [320, 390, 720, 768, 1280, 1440]) {
    const page = await browser.newPage({
      baseURL,
      viewport: { width, height: 860 },
      colorScheme: width === 390 || width === 1280 ? 'dark' : 'light',
    });

    page.setDefaultTimeout(8000);
    await auditCoverBoot(page);
    await page.locator('#app .cover a[href="#ch-1"]').waitFor();
    await page.locator('#tb-search-btn').waitFor();
    if (width === 390 || width === 1280) {
      const orbit = page.locator('#app .cover-compass [data-orbit]');
      const angle = () => orbit.evaluate((node) => node.getAttribute('transform'));
      const title = page.locator('#app .cover h1');
      await page.evaluate(() => document.fonts.ready.then(() => undefined));
      const before = await title.boundingBox();
      const start = await angle();
      await page.waitForFunction(
        (initial) => document.querySelector('#app .cover-compass [data-orbit]')?.getAttribute('transform') !== initial,
        start,
      );
      assert.deepEqual(await title.boundingBox(), before, 'Compass motion moved the hero title');
      const drift = await orbit.evaluate((node) => {
        const dial = node.ownerSVGElement.getScreenCTM();
        const ring = node.getScreenCTM();
        return Math.hypot(dial.e - ring.e, dial.f - ring.f);
      });
      assert.ok(drift < 0.5, 'Compass orbit drifted off center');
      await page.emulateMedia({ reducedMotion: 'reduce' });
      await page.evaluate(() => new Promise(requestAnimationFrame));
      const paused = await angle();
      await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      assert.equal(await angle(), paused, 'Compass continued under reduced motion');
      await page.emulateMedia({ reducedMotion: 'no-preference' });
    }
    await page.evaluate(checkSearchPress);

    // Verify the compiled style. Duplicate prefixed utilities can strip the
    // standard property during minification even when the source looks right.
    const glass = await page.locator('#app #site-header').evaluate((header) => {
      const surface = getComputedStyle(header, '::before');
      return {
        blur: surface.backdropFilter,
        rows: [...header.querySelectorAll('.topbar, .qx-ribbon, .journey-dock')]
          .filter((row) => row.getClientRects().length)
          .map((row) => getComputedStyle(row).backdropFilter),
      };
    });
    assert.match(glass.blur, /blur\(/u, `${width}px header glass`);
    assert.ok(
      glass.rows.every((blur) => blur === 'none'),
      `${width}px nested header blur`,
    );

    // Safari can change its safe area as browser controls collapse and expand.
    if (width === 390) {
      const session = await page.context().newCDPSession(page);
      const row = page.locator('#app #site-header .topbar-row1');
      const initialTop = await row.evaluate((el) => el.getBoundingClientRect().top);
      for (const top of [59, 0]) {
        await session.send('Emulation.setSafeAreaInsetsOverride', { insets: { top } });
        await page.waitForFunction((expected) => {
          const header = document.querySelector('#app #site-header');
          return (
            header.querySelector('.topbar-row1').getBoundingClientRect().top === expected &&
            Math.floor(header.getBoundingClientRect().height) ===
              Number.parseInt(document.documentElement.style.getPropertyValue('--topbar-h'), 10)
          );
        }, initialTop + top);
      }
      await session.detach();
    }

    const spacing = await page.locator('#journey-dock').evaluate((dock) => {
      const step = dock.querySelector('.j-step.current');
      const chip = step.getBoundingClientRect();
      const dot = step.querySelector('.j-dot').getBoundingClientRect();
      const line = dock.querySelector('.journey-track').getBoundingClientRect();
      return {
        above: chip.top - dock.getBoundingClientRect().top,
        below: dock.getBoundingClientRect().bottom - chip.bottom - 1,
        drift: Math.abs(dot.top + dot.height / 2 - line.top - line.height / 2),
      };
    });
    assert.ok(spacing.above >= 4 && spacing.below >= 3, `${width}px journey chip touches divider`);
    assert.ok(spacing.drift < 0.5, `${width}px journey rail does not bisect dots`);

    const overflow = await page
      .locator('.diff-card, .cover > *, .topbar-left')
      .evaluateAll((nodes) => nodes.filter((el) => el.scrollWidth > el.clientWidth + 1).map((el) => el.className));

    assert.deepEqual(overflow, [], `${width}px  -  clipped controls`);

    const accent = await page
      .locator('.diff-card.active')
      .first()
      .evaluate((el) => getComputedStyle(el).borderTopWidth);

    assert.equal(accent, '4px', `${width}px  -  difficulty accent`);

    if (width <= 720) {
      const label = await page
        .locator('.mob-bnav-btn')
        .first()
        .evaluate((el) => {
          const style = getComputedStyle(el);

          return [style.fontSize, style.fontWeight];
        });

      assert.deepEqual(label, ['10.5px', '800'], `${width}px  -  bottom navigation typography`);
    }

    await page.locator('.tb-search-btn:visible').first().click();
    const close = page.locator('.us-esc-btn');
    await close.waitFor();

    for (const query of ['', 'eevee']) {
      await page.locator('.us-input').fill(query);

      if (query) {
        await page.locator('.us-clear-btn').waitFor();
        await page.locator('.us-row').filter({ hasText: /eevee/iu }).first().waitFor();
      }

      const filters = page.locator('.us-cats');
      const first = await filters.locator('.us-cat-pill').first().boundingBox();
      const strip = await filters.boundingBox();
      assert.ok(
        first && strip && Math.round(first.x - strip.x) >= 10,
        `${width}px search filters lost their left inset`,
      );

      const offset = await close.evaluate(labelOffset);
      assert.ok(offset <= 2, `${width}px  -  search close label off center by ${offset}`);
    }

    await close.click();
    await close.waitFor({ state: 'hidden' });

    // Direct links used to render a fixed sidebar across the left edge of the page.
    for (const id of ['toc', 'ch-1']) {
      await page.goto('about:blank');
      await page.goto(`/#${id}`);
      await page.waitForFunction(sectionInView, id);
    }

    // Long route titles must wrap on phones instead of one cramped edge-to-edge line.
    if (width <= 720) {
      await page.goto('/#zone-44602');
      await page.locator('#zone-44602 .rs-title').waitFor();
      const title = await page.locator('#zone-44602 .rs-title').evaluate((el) => {
        const box = el.getBoundingClientRect();
        const parent = el.closest('.rs-hdr')?.getBoundingClientRect();
        const style = getComputedStyle(el);
        return {
          lines: Math.round(box.height / Number.parseFloat(style.lineHeight)),
          whiteSpace: style.whiteSpace,
          overflows: parent ? box.right > parent.right + 1 : false,
        };
      });
      assert.equal(title.whiteSpace, 'normal', `${width}px route title white-space`);
      assert.equal(title.overflows, false, `${width}px route title overflows header`);
      if (width <= 430) {
        assert.ok(title.lines >= 2, `${width}px route title should wrap (${title.lines} lines)`);
      }
    }

    // Trainer loadout actions (Walkthrough / Calc / Full Team) stay on one compact row.
    if (width === 390) {
      await page.evaluate(() => window.openDexModal(0, '1237:0'));
      await page.locator('#guide-modal[open] .dex-tm-bar-acts .gm-walk-btn').first().waitFor();
      const loadout = await page.locator('#guide-modal[open] .dex-tm-bar-acts').evaluate((acts) => {
        const buttons = [...acts.querySelectorAll('.gm-walk-btn')];
        const tops = new Set(buttons.map((btn) => Math.round(btn.getBoundingClientRect().top)));
        return {
          count: buttons.length,
          rows: tops.size,
          barH: Math.round(acts.closest('.dex-tm-bar').getBoundingClientRect().height),
        };
      });
      assert.ok(loadout.count >= 3, 'trainer loadout actions');
      assert.equal(loadout.rows, 1, 'trainer loadout actions wrap to a second row');
      assert.ok(loadout.barH <= 56, `trainer loadout bar ${loadout.barH}px`);
      await page.locator('#guide-modal').press('Escape');
      await page.locator('#guide-modal[open]').waitFor({ state: 'detached' });
    }

    // Tall chapter maps must fit even when the toolbar leaves little vertical space.
    if (width <= 720 || width === 1280) {
      if (width === 720) {
        await page.setViewportSize({ width, height: 360 });
      }

      const map = page.locator('.atlas-viewport img[data-map]').first();
      const zone = await map.getAttribute('data-map');
      const inlineError = await map.locator('..').evaluate(mapConnectorError);
      assert.ok(inlineError < 1, `${width}px inline connector offset ${inlineError}px`);
      const scrollBefore = await page.evaluate(() => scrollY);
      await page.evaluate((zone) => window.openAtlasZoomByZid(zone, 1), zone);
      await page.locator('#atlas-modal-body .atlas-img').waitFor();

      const fits = await page
        .locator('#atlas-modal-body')
        .evaluate(
          (el) =>
            el.clientWidth >= 220 &&
            el.querySelector('.atlas-img').clientWidth > 32 &&
            el.scrollWidth <= el.clientWidth + 1 &&
            el.scrollHeight <= el.clientHeight + 1,
        );

      assert.ok(fits, `${width}px  -  chapter map clipped`);
      const zoomError = await page.locator('#atlas-modal-body .atlas-viewport').evaluate(mapConnectorError);
      assert.ok(zoomError < 1, `${width}px zoomed connector offset ${zoomError}px`);
      await page.locator('#atlas-modal .atlas-modal-close').click();
      await page.locator('#atlas-modal').waitFor({ state: 'hidden' });
      assert.equal(await page.evaluate(() => scrollY), scrollBefore, `${width}px map changed guide position`);
      if (width === 390 || width === 1280) {
        await page.evaluate(auditMapMotion, zone);
        await page.emulateMedia({ reducedMotion: 'reduce' });
        await page.evaluate(auditMapMotion, zone);
        await page.emulateMedia({ reducedMotion: 'no-preference' });
      }
    }

    await page.locator('#ch-1 .atlas-layer-btn').first().evaluate(auditMapHeader);
    await page.goto('/#zone-437');
    // Route 19 used to absorb a whole gesture for just a few pixels of legend overflow.
    const legend = page.locator('#zone-437 .atlas-key').first();
    await legend.waitFor();
    assert.ok(
      await legend.evaluate(
        (el) => getComputedStyle(el).overflowY === 'visible' && el.scrollHeight <= el.clientHeight + 1,
      ),
      `${width}px Route 19 legend traps vertical scrolling`,
    );

    await page.goto('/#sd-tr-342');
    await page.locator('#sd-tr-342 .sd-topbar').evaluate(auditColoredHeader);
    await page.goto('/map');
    const frame = page.locator('.wm-map-frame');
    await frame.waitFor();

    async function assertRegionFits() {
      await frame.locator('picture img.wm-map-bg').waitFor();
      const fits = await frame.evaluate(regionFits);
      assert.ok(fits, `${width}px  -  world map does not fit its pane`);
    }

    const selectNimbasa = async () => {
      const point = await page.evaluate(nimbasaPoint);
      await page.mouse.click(point[0], point[1]);
      await page.locator('.wm-dr-hdr h3').filter({ hasText: 'Nimbasa City' }).waitFor({ state: 'attached' });
    };

    const assertCitySelection = async () => {
      await assertRegionFits();
      // Nimbasa switches to trainers without moving the map or tabs.
      const details = page.locator('.wm-dr-scroll[aria-busy="false"]');
      await details.waitFor({ state: 'attached' });
      const tabs = page.locator('.wm-dr-tabs');
      const before = await Promise.all([frame.boundingBox(), tabs.boundingBox()]);
      await selectNimbasa();
      await details.locator('.rt-card').first().waitFor({ state: 'attached' });
      assert.match(await tabs.locator('[aria-selected="true"]').textContent(), /Trainer/iu);
      assert.deepEqual(
        await Promise.all([frame.boundingBox(), tabs.boundingBox()]),
        before,
        `${width}px  -  city shift`,
      );
    };

    await assertCitySelection();

    // Walkthrough jumps must resolve every map pin, including cities without their own zone card.
    if (width === 390) {
      await page.addInitScript(() => {
        document.documentElement.dataset.safari = '1';
      });
      for (const [name, anchor] of [
        ['Black City / White Forest', 'sd-tr-201'],
        ['Tubeline Bridge', 'zone-120'],
        ['Nimbasa City', 'zone-62'],
      ]) {
        await page.goto('/map');
        await frame.locator('picture img.wm-map-bg').waitFor();
        const node = await page.evaluate(async (label) => {
          const data = await (await fetch('/extras/world_map.json')).json();
          for (const reg of Object.values(data.regions)) {
            const hit = reg.nodes.find((entry) => entry.name === label);
            if (hit) return hit;
          }
          return null;
        }, name);
        assert.equal(node?.anchor, anchor, `${name} map anchor`);
        await page.evaluate((id) => window.jumpToGuideAnchor(id), anchor);
        await page.waitForFunction(
          (id) => {
            const el = document.getElementById(id);
            if (!el || document.documentElement.dataset.view !== 'guide') return false;
            const top = el.getBoundingClientRect().top;
            return top >= 40 && top <= 220;
          },
          anchor,
          { timeout: 12_000 },
        );
      }
      await page.goto('/map');
      await frame.locator('picture img.wm-map-bg').waitFor();
    }

    if (width <= 820) {
      const initial = await frame.boundingBox();
      await page.locator('.wm-zoom-ctl [aria-label="Zoom in"]').click();
      assert.ok((await frame.boundingBox()).width > initial.width, 'Map did not zoom');
      await page.locator('.wm-zoom-ctl [aria-label="Show whole region"]').click();
      await assertRegionFits();
      await page.locator('.wm-zoom-ctl [aria-label="Zoom in"]').click();
    }

    const checkSecondRegion = async () => {
      await page.locator('.wm-reg-btn').nth(1).click();
      await frame.locator('svg[aria-label^="Johto"]').waitFor();
      await assertRegionFits();
    };

    await checkSecondRegion();
    await auditTutorWidth(page);
    await auditDexTabs(page);
    for (const [route, table] of [
      ['app-moves', '#mv-tbl'],
      ['app-tms', '#tm-tbl'],
    ]) {
      await page.goto(`/ref/${route}`);
      await page.locator(`${table} .cat-img`).first().waitFor();
      await page.locator(table).evaluate(auditBattleIconPairs);
    }
    if (width === 390 || width === 1280) await auditCasteliaDoors(page);
    console.log(`${width}px passed`);
    await page.close();
  }

  for (const width of [320, 390, 869, 1280]) {
    const sync = await browser.newPage({ baseURL, serviceWorkers: 'block', viewport: { width, height: 1040 } });
    await auditSyncBoot(sync);
    await sync.close();
  }
  console.log('LiveSync boot, pending and ready layouts passed');
  const profile = await browser.newPage({ baseURL });
  const cards = await auditProfileRoutes(profile);

  for (const width of [320, 390, 760, 1280]) {
    await profile.setViewportSize({ width, height: 900 });

    const layout = await cards.evaluateAll((nodes) => ({
      columns: nodes.filter((el) => el.offsetTop === nodes[0].offsetTop).length,
      clipped: nodes.some((el) => el.scrollWidth > el.clientWidth + 1),
    }));

    assert.deepEqual(layout, { columns: width < 760 ? 2 : 3, clipped: false }, `${width}px  -  profile progress`);
  }

  const [overlay] = await Promise.all([
    profile.waitForEvent('popup'),
    profile.evaluate(() => window.pfOpenObsOverlay()),
  ]);

  await overlay.locator('#obs-root').waitFor({ timeout: 8000 });
  assert.equal(new URL(overlay.url()).pathname, '/overlay.html');
  assert.equal(await overlay.locator('#obs-root').evaluate((el) => getComputedStyle(el).display), 'inline-flex');
  console.log('Trainer Profile overlay passed');
  await auditControls();
} finally {
  await browser.close();
}

async function auditControls() {
  const page = await browser.newPage({ baseURL, viewport: { width: 1440, height: 960 } });
  await page.goto('/');
  await page.locator('#tb-guide-tab').waitFor();
  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter');
  await page.keyboard.press('Tab');
  assert.equal(await page.locator('.cover a:focus').count(), 1);
  await page.locator('#tb-search-btn').press('Enter');
  await page.locator('.us-input').fill('eevee');
  await page.locator('.us-row').first().waitFor();
  await page.keyboard.press('Tab');
  assert.equal(await page.locator('.us-clear-btn:focus').count(), 1);
  await page.keyboard.press('Escape');
  await page.locator('#tb-search-btn:focus').waitFor();
  assert.equal(await page.locator('.j-step[tabindex="0"]').count(), 1);
  await page.locator('.j-step').first().press('ArrowRight');
  await page.keyboard.press('Enter');
  await page.locator('#ch-1:focus').waitFor();
  await page.locator('.j-step.current[data-sec="ch-1"][aria-current=step]').waitFor();
  assert.ok(await page.locator('#journey-fill').evaluate((el) => el.getBoundingClientRect().width > 0));
  await page.locator('#journey-bar').hover();
  const beforeWheel = await page.evaluate(() => scrollY);
  await page.mouse.wheel(0, 600);
  await page.waitForFunction((start) => scrollY > start, beforeWheel);
  assert.match(
    await page.evaluate(() => getComputedStyle(document.querySelector('.tb-search-btn .ui-ic')).maskImage),
    /data:image\/svg/u,
  );
  await page.locator('#tb-tools-btn').click();
  await page.locator('#tb-tools-pop').waitFor();
  await page.keyboard.press('Escape');
  await page.locator('#tb-ref-btn').click();
  assert.equal(await page.locator('#tb-ref-btn').getAttribute('aria-expanded'), 'true');
  await page.keyboard.press('Escape');
  await page.locator('#tb-dex-link').click();
  const details = page.locator('.dex-card [aria-haspopup=dialog]').first();
  await details.press('Enter');
  await page.locator('#guide-modal:modal').waitFor();
  await page.keyboard.press('Tab');
  assert.equal(await page.locator('#guide-modal :focus').count(), 1);
  await page.keyboard.press('Escape');
  await page.locator('.dex-card [aria-haspopup=dialog]:focus').waitFor();
  await page.locator('#tb-guide-tab').click();
  await page.locator('.cover a[href="#ch-1"]').click();
  await page.waitForFunction(() => document.querySelector('#ch-1')?.textContent.length > 1000);
  await page.waitForFunction(auditFastScroll, 170, { timeout: 20_000 });
  await auditTutorDirectory(page);
  await auditFacilityRoster(page);
  await auditStaticEncounter(page);
  await auditEncounterMoves(page);
  await auditGrottoLinks(page);
  await page.close();

  const controls = await browser.newPage({
    baseURL,
    viewport: { width: 320, height: 740 },
    hasTouch: true,
    isMobile: true,
    serviceWorkers: 'block',
  });

  controls.setDefaultTimeout(8000);
  const errors = [];
  controls.on('pageerror', (error) => errors.push(error.message));
  await controls.goto('/');

  for (const [trigger, panel] of [
    ['#tb-menu-btn', '.qx-mob-pop'],
    ['#tb-team-btn', '.qx-mob-team-pop'],
  ]) {
    await controls.locator(trigger).click();
    const popup = controls.locator(panel);
    await popup.waitFor();
    await controls.waitForFunction((selector) => {
      const bounds = document.querySelector(selector)?.getBoundingClientRect();

      return bounds && bounds.left >= 7 && bounds.right <= innerWidth - 7 && bounds.bottom <= innerHeight;
    }, panel);

    if (trigger === '#tb-menu-btn') {
      await controls.getByRole('radio', { name: 'Dark', exact: true }).click();
      assert.equal(await controls.locator('html').getAttribute('data-theme'), 'dark');
    }

    await controls.keyboard.press('Escape');
    await popup.waitFor({ state: 'hidden' });
  }

  await controls.evaluate(() => {
    if (!('showGuideToast' in window) || typeof window.showGuideToast !== 'function') {
      throw new Error('Missing toast handler');
    }

    window.showGuideToast('Touch placement');
  });
  await controls.locator('[data-sonner-toast]').waitFor();
  assert.equal(await controls.locator('[data-sonner-toaster]').getAttribute('data-y-position'), 'top');
  await controls.goto('/tools/sync');
  await controls.waitForFunction(() => typeof window.lsSetAutoFollow === 'function');
  const follow = controls.locator('#ls-autofollow-cb');
  const initial = await follow.getAttribute('aria-checked');
  await follow.click();
  assert.notEqual(await follow.getAttribute('aria-checked'), initial);
  await controls.goto('/tools/shiny');
  await controls.waitForFunction(() => typeof window.shStep === 'function');
  await controls.locator('.sh-big-btn').click();
  const count = controls.locator('#sh-count');
  const before = await count.textContent();
  assert.notEqual(before, '0');
  await controls.locator('.sh-reset-btn').click();
  await controls.locator('[data-slot=alert-dialog-cancel]').click();
  assert.equal(await count.textContent(), before);
  await controls.locator('.sh-reset-btn').click();
  await controls.locator('[data-slot=alert-dialog-action]').click();
  assert.equal(await count.textContent(), '0');
  const particles = controls.locator('.guide-confetti');
  assert.equal(await particles.count(), 0);
  await controls.emulateMedia({ reducedMotion: 'no-preference' });
  await controls.locator('.sh-caught-btn').click();
  await particles.first().waitFor({ state: 'attached' });
  await particles.first().waitFor({ state: 'detached' });
  await controls.emulateMedia({ reducedMotion: 'reduce' });
  await controls.locator('.sh-caught-btn').click();
  assert.equal(await particles.count(), 0);
  // Capture the very first layout, including frames before the manifest resolves.
  await controls.addInitScript(() => {
    if (location.pathname !== '/patcher') return;
    const gaps = new Set();
    const sample = () => {
      const choices = document.querySelector('.pform-choices');
      const note = document.querySelector('.patch-pipeline-note');
      if (choices && note) {
        gaps.add(Math.round(note.getBoundingClientRect().top - choices.getBoundingClientRect().bottom));
      }
      requestAnimationFrame(sample);
    };
    window.patchGaps = gaps;
    requestAnimationFrame(sample);
  });
  await controls.goto('/patcher');
  const steps = controls.locator('.pform-choice').first();
  await steps.waitFor();
  assert.equal(await steps.evaluate((el) => getComputedStyle(el).animationName), 'none');
  await controls.emulateMedia({ reducedMotion: 'no-preference' });
  assert.equal(await steps.evaluate((el) => getComputedStyle(el).animationName), 'none');
  await controls.waitForLoadState('networkidle');
  assert.deepEqual(await controls.evaluate(requestedData), [], 'Standalone patcher fetched guide data');
  assert.deepEqual(await controls.evaluate(() => [...window.patchGaps]), [12], 'Patch steps moved on load');
  await controls.emulateMedia({ reducedMotion: 'reduce' });
  await controls.goto('/dex');
  await controls.locator('.dex-card').first().waitFor();
  await controls.locator('#dex-type-btn').click();
  await controls.locator('[data-slot=select-item]').first().waitFor();
  await controls.keyboard.press('ArrowDown');
  await controls.keyboard.press('Enter');
  assert.match(await controls.locator('#dex-type-btn').textContent(), /Normal/u);
  const caught = controls.locator('.dex-card [role=checkbox]').first();
  const checkboxStyle = () =>
    caught.evaluate((el) => {
      const style = getComputedStyle(el);
      return [style.width === style.height, style.borderRadius, getComputedStyle(el, '::after').opacity];
    });
  assert.deepEqual(await checkboxStyle(), [true, '50%', '0']);
  await caught.click();
  await caught.evaluate((el) => Promise.allSettled(el.getAnimations({ subtree: true }).map((a) => a.finished)));
  assert.deepEqual(await checkboxStyle(), [true, '50%', '1']);
  assert.equal(await caught.getAttribute('aria-checked'), 'true');
  assert.equal(await controls.locator('#guide-modal.is-open').count(), 0);
  const cards = controls.locator('#dex-grid .dex-card');
  const initialCards = await cards.count();
  await cards.last().scrollIntoViewIfNeeded();
  await cards.nth(initialCards).waitFor({ state: 'attached' });
  assert.equal(await caught.getAttribute('aria-checked'), 'true');
  await controls.locator('#dex-q').fill('zzzznomatches');
  await controls.getByText('No matches found', { exact: true }).waitFor();
  await controls.locator('#dex-q').clear();
  await cards.first().waitFor();
  assert.deepEqual(errors, []);
  console.log('Touch popovers, notifications, LiveSync, hunt confirmations and Pokédex controls passed');
}
