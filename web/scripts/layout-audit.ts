import assert from 'node:assert/strict';
import { setTimeout as delay } from 'node:timers/promises';
import type { Browser, Page } from 'playwright-core';
import { actOneChapterForAnchor } from '../src/lib/act-one-index';
import { chapterPath } from '../src/lib/chapter-path';
import { actOneTrainerDestinations } from '../src/lib/vol3-timeline';
import {
  auditColoredHeader,
  auditFastScroll,
  auditMapHeader,
  auditMapMotion,
  auditPageSwitch,
  auditTrackLanding,
  auditWorldMapEntrance,
  labelOffset,
  mapConnectorError,
  nimbasaPoint,
  regionFits,
  requestedData,
  sectionInView,
} from './browser-probes.ts';
// Run against the built guide with "bun scripts/layout-audit.ts [preview URL]".
import {
  auditBattleIconPairs,
  auditCasteliaDoors,
  auditCoverBoot,
  auditDexTabs,
  auditEncounterMoves,
  auditFacilityRoster,
  auditGrottoLinks,
  auditProfileRoutes,
  auditStaticEncounter,
  auditSyncBoot,
  auditTutorDirectory,
  auditTutorWidth,
} from './directory-audit.ts';
import { doubleRaf, newCleanPage, withBrowser, withPreviewBrowser } from './lib/preview-browser.ts';

async function runAudit(browser: Browser, baseURL: string): Promise<void> {
  let delayedChunk = false;
  const journey = await newCleanPage(browser, { baseURL, viewport: { width: 869, height: 1040 } });
  await journey.route('**/chunks/ch-2.*', async (route) => {
    delayedChunk = true;
    await delay(180);
    await route.continue();
  });
  await journey.goto('/guide/vol2/ch-7');
  await journey.waitForFunction(sectionInView, 'ch-7');
  // Keep a destination pack in flight across the idle eviction timer.
  await journey.route('**/chunks/ch-9.p2.*', async (route) => {
    await delay(475);
    await route.continue();
  });
  const trackHops: ReadonlyArray<readonly [string, string, string]> = [
    ['ch-7', 'ch-2', 'ch-3'],
    ['ch-2', 'ch-9', 'boss-shauntal'],
  ];
  for (const [from, to, next] of trackHops) {
    const first = await journey.locator(`.j-step[data-sec="${to}"] .j-dot`).boundingBox();
    const second = await journey.locator(`.j-step[data-sec="${next}"] .j-dot`).boundingBox();
    assert.ok(first && second);
    const landing = journey.waitForFunction(auditTrackLanding, { from, to });
    await journey.mouse.click(first.x + first.width / 2 + (second.x - first.x) * 0.53, first.y + first.height / 2);
    await landing;
  }
  assert.ok(delayedChunk, 'Expected a cold chapter request');
  for (const mode of ['no-preference', 'reduce'] as const) {
    await journey.emulateMedia({ reducedMotion: mode });
    await journey.locator('#tb-tools-btn').click();
    await journey.locator('#tb-tools-pop [data-tool=patcher]').hover();
    await journey.evaluate(auditPageSwitch, 'patcher');
    await journey.evaluate(auditPageSwitch, 'guide');
  }
  await journey.route('**/unova_town_map_hit.json*', async (route) => {
    await delay(450);
    await route.continue();
  });
  for (const mode of ['no-preference', 'reduce'] as const) {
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
    await page.waitForFunction(
      () => typeof (window as Window & { setGuideView?: unknown }).setGuideView === 'function',
    );
    await page.locator('#methodology-odds figure button').first().waitFor();
    await page.evaluate(async () => {
      await document.fonts.ready;
    });
    const methodologyCases: ReadonlyArray<readonly [string, readonly number[]]> = [
      ['campaign', [1, 0]],
      ['odds', [0, 1, 0, 1]],
    ];
    for (const [section, clicks] of methodologyCases) {
      const card = page.locator(`#methodology-${section} figure`).last();
      const geometry = async () =>
        card.evaluate((el) => {
          const targets = [el, ...el.querySelectorAll('button, figcaption, [aria-live] .bg-muted')];
          if (el.nextElementSibling) {
            targets.push(el.nextElementSibling);
          }
          return targets.map((node) => {
            const { x, y, width: w, height: h } = node.getBoundingClientRect();
            return [x, y + scrollY, w, h].map((v) => Math.round(v));
          });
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
      if (view !== 'methodology') {
        await page.evaluate((next: string) => {
          const w = window as Window & { setGuideView?: (v: string) => void };
          w.setGuideView?.(next);
        }, view);
      }
      await page.waitForFunction((next: string) => document.documentElement.dataset['view'] === next, view);
      // Completion is global. The desktop journey rail sits inside a zero-height dock.
      assert.ok(await page.locator('#tracker-btn').isVisible(), `${width}px ${view} tracker`);
      assert.equal(
        await page.locator('#journey-bar .j-step').first().isVisible(),
        width > 760 && view === 'guide',
        `${width}px ${view} journey`,
      );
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
    await page.locator('#app .cover a[data-guide-page="ch-1"]').waitFor();
    const search = page.locator(width <= 760 ? '#mob-bnav-search' : '#tb-search-btn');
    await search.waitFor();
    if (width === 390 || width === 1280) {
      const orbit = page.locator('#app .cover-compass [data-orbit]');
      const angle = async () => orbit.evaluate((node) => getComputedStyle(node).transform);
      const title = page.locator('#app .cover h1');
      await page.evaluate(async () => {
        await document.fonts.ready;
      });
      const before = await title.boundingBox();
      const start = await angle();
      await page.waitForFunction((initial) => {
        const ring = document.querySelector('#app .cover-compass [data-orbit]');
        if (!ring) {
          return false;
        }
        const transform = getComputedStyle(ring).transform;
        return transform !== 'none' && transform !== initial;
      }, start);
      assert.deepEqual(await title.boundingBox(), before, 'Compass motion moved the hero title');
      const drift = await orbit.evaluate((node: SVGGraphicsElement) => {
        const dial = node.ownerSVGElement?.getScreenCTM();
        const ring = node.getScreenCTM();
        if (!dial || !ring) {
          throw new Error('Missing compass SVG transform');
        }
        return Math.hypot(dial.e - ring.e, dial.f - ring.f);
      });
      assert.ok(drift < 0.5, 'Compass orbit drifted off center');
      await page.emulateMedia({ reducedMotion: 'reduce' });
      await page.evaluate(async () => new Promise<number>(requestAnimationFrame));
      const paused = await angle();
      await doubleRaf(page);
      assert.equal(await angle(), paused, 'Compass continued under reduced motion');
      await page.emulateMedia({ reducedMotion: 'no-preference' });
    }
    await page.evaluate(async () => {
      await document.fonts.ready;
    });
    await search.hover();
    const resting = await search.boundingBox();
    const shadow = await search.evaluate((node) => getComputedStyle(node).boxShadow);
    await page.mouse.down();
    try {
      const pressed = await search.evaluate(async (node) => {
        await Promise.all(node.getAnimations().map((animation) => animation.finished));
        const style = getComputedStyle(node);
        return { shadow: style.boxShadow, opacity: style.opacity };
      });
      assert.deepEqual(await search.boundingBox(), resting, 'Search moved on press');
      assert.notEqual(pressed.shadow, shadow);
      assert.match(pressed.shadow, /inset/u);
      assert.equal(pressed.opacity, '1');
    } finally {
      await page.mouse.move(0, 0);
      await page.mouse.up();
    }

    // Verify the compiled style. Duplicate prefixed utilities can strip the
    // standard property during minification even when the source looks right.
    const glass = await page.locator('#app #site-header').evaluate((header) => {
      const surface = getComputedStyle(header, '::before');
      return {
        blur: surface.backdropFilter,
        rows: [...header.querySelectorAll('.topbar, .qx-ribbon, .journey-dock')].flatMap((row) =>
          row.getClientRects().length ? [getComputedStyle(row).backdropFilter] : [],
        ),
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
        await page.waitForFunction((expected: number) => {
          const header = document.querySelector('#app #site-header');
          const rowEl = header?.querySelector('.topbar-row1');
          if (!header || !rowEl) {
            return false;
          }
          return (
            rowEl.getBoundingClientRect().top === expected &&
            Math.floor(header.getBoundingClientRect().height) ===
              Number.parseInt(document.documentElement.style.getPropertyValue('--topbar-h'), 10)
          );
        }, initialTop + top);
      }
      await session.detach();
    }

    if (width <= 760) {
      await page.locator('#tb-mob-ch-btn').waitFor();
    } else {
      const spacing = await page.locator('#journey-sc').evaluate((dock) => {
        const step = dock.querySelector('.j-step.current');
        const dotEl = step?.querySelector('.j-dot');
        const lineEl = dock.querySelector('.journey-track');
        if (!step || !dotEl || !lineEl) {
          throw new Error('Missing journey dock elements');
        }
        const chip = step.getBoundingClientRect();
        const dot = dotEl.getBoundingClientRect();
        const line = lineEl.getBoundingClientRect();
        return {
          above: chip.top - dock.getBoundingClientRect().top,
          below: dock.getBoundingClientRect().bottom - chip.bottom - 1,
          drift: Math.abs(dot.top + dot.height / 2 - line.top - line.height / 2),
        };
      });
      assert.ok(spacing.above >= 4 && spacing.below >= 3, `${width}px journey chip touches divider`);
      assert.ok(spacing.drift < 0.5, `${width}px journey rail does not bisect dots`);
    }
    const overflow = await page
      .locator('.diff-card, .cover > *, .topbar-left')
      .evaluateAll((nodes) => nodes.flatMap((el) => (el.scrollWidth > el.clientWidth + 1 ? [el.className] : [])));

    assert.deepEqual(overflow, [], `${width}px  -  clipped controls`);

    const accents = await page
      .locator('.diff-card.active')
      .evaluateAll((cards) => cards.map((el) => getComputedStyle(el).borderTopWidth));
    const accent = width <= 720 ? '2px' : '3px';
    assert.deepEqual(accents, [accent, accent], `${width}px edition and difficulty accents`);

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

    await search.click();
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
      await page.goto(`/guide/vol2/${id}`);
      await page.waitForFunction(sectionInView, id);
    }

    // Long route titles must wrap on phones instead of one cramped edge-to-edge line.
    if (width <= 720) {
      await page.goto('/guide/vol2/ch-2#zone-44602');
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
      await page.evaluate(() => {
        const w = window as Window & { openDexModal?: (id: number, key: string) => void };
        w.openDexModal?.(0, '1237:0');
      });
      await page.locator('#guide-modal[open] .dex-tm-bar-acts .gm-walk-btn').first().waitFor();
      const loadout = await page.locator('#guide-modal[open] .dex-tm-bar-acts').evaluate((acts) => {
        const buttons = [...acts.querySelectorAll('.gm-walk-btn')];
        const tops = new Set(buttons.map((btn) => Math.round(btn.getBoundingClientRect().top)));
        const bar = acts.closest('.dex-tm-bar');
        if (!bar) {
          throw new Error('Missing trainer loadout bar');
        }
        return {
          count: buttons.length,
          rows: tops.size,
          barH: Math.round(bar.getBoundingClientRect().height),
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

      await page.goto('/guide/vol2/ch-1#zone-427');
      const map = page.locator('#zone-427 .atlas-viewport img[data-map]').first();
      await map.waitFor();
      const zone = await map.getAttribute('data-map');
      assert.ok(zone, 'Missing data-map attribute');
      const inlineError = await map.locator('..').evaluate(mapConnectorError);
      assert.ok(inlineError < 1, `${width}px inline connector offset ${inlineError}px`);
      const scrollBefore = await page.evaluate(() => scrollY);
      await page.evaluate((z: string) => {
        const w = window as Window & { openAtlasZoomByZid?: (zid: string, level: number) => void };
        w.openAtlasZoomByZid?.(z, 1);
      }, zone);
      await page.locator('#atlas-modal-body .atlas-img').waitFor();

      const fits = await page.locator('#atlas-modal-body').evaluate((el) => {
        const img = el.querySelector('.atlas-img');
        return Boolean(
          img &&
          el.clientWidth >= 220 &&
          img.clientWidth > 32 &&
          el.scrollWidth <= el.clientWidth + 1 &&
          el.scrollHeight <= el.clientHeight + 1,
        );
      });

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

    await page.goto('/guide/vol2/ch-1#gift-choice-unova-starter');
    await auditStarter(page, '#gift-choice-unova-starter');
    await page.locator('#ch-1 .atlas-layer-btn').first().evaluate(auditMapHeader);
    await page.goto('/guide/vol2/ch-1#zone-437');
    // Route 19 used to absorb a whole gesture for just a few pixels of legend overflow.
    const legend = page.locator('#zone-437 .atlas-key').first();
    await legend.waitFor();
    assert.ok(
      await legend.evaluate(
        (el) => getComputedStyle(el).overflowY === 'visible' && el.scrollHeight <= el.clientHeight + 1,
      ),
      `${width}px Route 19 legend traps vertical scrolling`,
    );

    await page.goto('/guide/vol2/ch-3#sd-tr-342');
    await page.locator('#sd-tr-342 .card-stk-hdr').evaluate(auditColoredHeader);
    await page.goto('/map');
    const frame = page.locator('.wm-map-frame');
    await frame.waitFor();

    async function assertRegionFits(): Promise<void> {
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
      assert.match((await tabs.locator('[aria-selected="true"]').textContent()) ?? '', /Trainer/iu);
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
        document.documentElement.dataset['safari'] = '1';
      });
      const pinCases: ReadonlyArray<readonly [string, string]> = [
        ['Black City / White Forest', 'sd-tr-201'],
        ['Tubeline Bridge', 'zone-120'],
        ['Nimbasa City', 'zone-62'],
      ];
      for (const [name, anchor] of pinCases) {
        await page.goto('/map');
        await frame.locator('picture img.wm-map-bg').waitFor();
        const node = await page.evaluate(async (label: string) => {
          const data = (await (await fetch('/extras/world_map.json')).json()) as {
            regions: Record<string, { nodes: Array<{ name: string; anchor?: string }> }>;
          };
          for (const reg of Object.values(data.regions)) {
            const hit = reg.nodes.find((entry) => entry.name === label);
            if (hit) {
              return hit;
            }
          }
          return null;
        }, name);
        assert.equal(node?.anchor, anchor, `${name} map anchor`);
        await page.evaluate((id: string) => {
          const w = window as Window & { jumpToGuideAnchor?: (target: string) => void };
          w.jumpToGuideAnchor?.(id);
        }, anchor);
        await page.waitForFunction(
          (id: string) => {
            const el = document.getElementById(id);
            if (!el || document.documentElement.dataset['view'] !== 'guide') {
              return false;
            }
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
      assert.ok(initial, 'Missing initial world map bounds');
      await page.locator('.wm-zoom-ctl [aria-label="Zoom in"]').click();
      const zoomed = await frame.boundingBox();
      assert.ok(zoomed && zoomed.width > initial.width, 'Map did not zoom');
      await page.locator('.wm-zoom-ctl [aria-label="Show whole region"]').click();
      await assertRegionFits();
      await page.locator('.wm-zoom-ctl [aria-label="Zoom in"]').click();
    }

    const checkSecondRegion = async () => {
      const layout = () =>
        Promise.all(['.wm-stage', '.wm-zoom-ctl', '.wm-drawer'].map((part) => page.locator(part).boundingBox()));
      const before = await layout();
      await page.locator('.wm-reg-btn').nth(1).click();
      await frame.locator('svg[aria-label^="Johto"]').waitFor();
      await assertRegionFits();
      assert.deepEqual(await layout(), before, `${width}px  -  region switch shifts the map layout`);
    };

    await checkSecondRegion();
    await auditTutorWidth(page);
    await auditDexTabs(page);
    const directoryTables: ReadonlyArray<readonly [string, string]> = [
      ['app-moves', '#mv-tbl'],
      ['app-tms', '#tm-tbl'],
    ];
    for (const [route, table] of directoryTables) {
      await page.goto(`/ref/${route}`);
      await page.locator(`${table} .cat-img`).first().waitFor();
      await page.locator(table).evaluate(auditBattleIconPairs);
    }
    if (width === 390 || width === 1280) {
      await auditCasteliaDoors(page);
    }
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

  for (const width of [320, 390, 760, 761, 1280]) {
    await profile.setViewportSize({ width, height: 900 });

    const layout = await cards.evaluateAll((nodes: HTMLElement[]) => {
      const firstTop = nodes[0]?.offsetTop;
      return {
        columns: nodes.filter((el) => el.offsetTop === firstTop).length,
        clipped: nodes.some((el) => el.scrollWidth > el.clientWidth + 1),
      };
    });

    assert.deepEqual(layout, { columns: width <= 760 ? 2 : 3, clipped: false }, `${width}px  -  profile progress`);
  }

  const [overlay] = await Promise.all([
    profile.waitForEvent('popup'),
    profile.evaluate(() => {
      const w = window as Window & { pfOpenObsOverlay?: () => void };
      w.pfOpenObsOverlay?.();
    }),
  ]);

  await overlay.locator('#obs-root').waitFor({ timeout: 8000 });
  assert.equal(new URL(overlay.url()).pathname, '/overlay.html');
  assert.equal(await overlay.locator('#obs-root').evaluate((el) => getComputedStyle(el).display), 'inline-flex');
  console.log('Trainer Profile overlay passed');
  await profile.close();
  await auditControls(browser, baseURL);
  await auditActOneTeams(browser, baseURL);
  await auditTrainerCalculator(browser, baseURL);
}

async function auditTrainerCalculator(browser: Browser, baseURL: string) {
  const page = await newCleanPage(browser, { baseURL, viewport: { width: 320, height: 820 } });
  await page.addInitScript(() => localStorage.setItem('bb2_guide_edition_v1', 'vol3'));
  await page.goto('/tools/trainers');
  await page.locator('.pf-zrec-row[data-trainer-link="1351"]').press('Enter');
  // Joey's first two slots are both Patrat. Species alone cannot identify the selected slot.
  await page.locator('#guide-modal[open] .trm-calc-btn').nth(1).click();
  const active = page.locator('.calc-ai-row.is-active');
  await active.waitFor();
  assert.equal(await active.getAttribute('data-slot-index'), '1');
  const rows = page.locator('.calc-ai-row');
  assert.equal(await rows.count(), 3);
  await active.getByRole('button', { name: 'KO', exact: true }).click();
  await page.locator('#calc-ai-toggle').filter({ hasText: '2/3' }).waitFor();
  await page.getByRole('button', { name: 'Reset KOs' }).click();
  await page.locator('#calc-ai-toggle').filter({ hasText: '3/3' }).waitFor();
  const input = page.locator('#calc-boss-combo-b input');
  await input.fill('Joyce');
  const list = page.locator('#calc-boss-combo-b [role=listbox]');
  const option = list.getByRole('option').filter({ hasText: 'Alomomola' }).filter({ hasText: 'Act 1' });
  await option.waitFor();
  assert.ok(
    await list.evaluate((node) => {
      const rect = node.getBoundingClientRect();
      return (
        rect.left >= 0 &&
        rect.right <= innerWidth &&
        [...node.querySelectorAll('b,small')].every((label) => label.scrollWidth <= label.clientWidth + 1)
      );
    }),
  );
  await option.click();
  await page.locator('#calc-ai-toggle').filter({ hasText: '1/1' }).waitFor();
  assert.equal(await rows.count(), 1);
  assert.equal(await page.locator('#calc-side-b .calc-side-spr').getAttribute('alt'), 'Alomomola');
  assert.equal(await page.locator('#calc-ai-drawer').isHidden(), true);
  await page.close();
  console.log('Trainer calculator slots, switch estimates and mobile results passed');
}

async function auditStarter(page: Page, selector: string) {
  const card = page.locator(selector);
  const pane = card.locator('.gp-choice-pane.active');
  await pane.locator('.gp-hero[data-dex]').waitFor();
  assert.equal(await card.locator('.gp-tm-block').count(), 0);
  assert.equal(await card.locator('.gp-choice-opt').count(), 3);
  assert.equal(await card.locator('.gp-claim-btn').count(), 3);
  for (const section of ['.gp-ls-wrap', '.gp-tips']) {
    const visible = await pane
      .locator(section)
      .evaluate((node) => node.clientHeight > 0 && node.scrollWidth <= node.clientWidth + 1);
    assert.ok(visible, selector + ' missing or overflowing ' + section);
  }
}

async function auditActOneTeams(browser: Browser, baseURL: string) {
  const page = await newCleanPage(browser, { baseURL, viewport: { width: 320, height: 820 } });
  await page.addInitScript(() => localStorage.setItem('bb2_guide_edition_v1', 'vol3'));
  await auditCoverBoot(page);
  await page.locator('#v3-ch-9').waitFor({ state: 'attached' });
  await page.goto('/guide/vol3/bw1-1');
  await auditStarter(page, '#v3-gf-starter');
  const targets = [...actOneTrainerDestinations()];
  assert.ok(targets.length >= 361);
  const totals = { mons: 0, moves: 0, priorities: 0, teams: 0 };
  const chapters = new Set(targets.map(([, { anchor }]) => actOneChapterForAnchor(anchor)));
  for (const chapter of chapters) {
    assert.ok(chapter, 'Every trainer belongs to a chapter');
    const chapterTargets = targets.filter(([, { anchor }]) => actOneChapterForAnchor(anchor) === chapter);
    await page.goto(chapterPath(chapter, 'vol3'));
    await page.waitForFunction(
      (ids) => ids.every((id) => document.getElementById(id)),
      chapterTargets.map(([, { anchor }]) => anchor),
    );
    assert.deepEqual(
      await page
        .locator('#view-guide > .chapter:has(> :nth-child(3))')
        .evaluateAll((nodes) => nodes.map((node) => node.id)),
      [chapter],
      'Only the open chapter is loaded',
    );
    const misplaced = await page.evaluate(
      (entries) =>
        entries.filter(([tid, { anchor, map }]) => {
          const card = document.getElementById(anchor);
          if (!card) {
            return true;
          }
          return map
            ? !document.getElementById(map)?.contains(card) || Number(card.dataset['tid']) !== tid
            : !card.querySelector('.boss-spread, .sd-card');
        }),
      chapterTargets,
    );
    assert.deepEqual(misplaced, [], `${chapter} trainers`);
    const cards = page.locator('.v2-rt-mon-card[data-mon-types]');
    const counts = await cards.evaluateAll((mons) => {
      const rows = mons.flatMap((mon) => [...mon.querySelectorAll('.v2-mv')]);
      const incomplete = mons.filter(
        (mon) =>
          !mon.querySelector('.v2-rt-types-slot .t-img') ||
          !mon.querySelector('.v2-mc-weak') ||
          !mon.querySelector('.v2-mc-stats') ||
          mon.scrollWidth > mon.clientWidth + 1,
      );
      return {
        mons: mons.length,
        incomplete: incomplete.map((mon) => mon.getAttribute('data-trmon')),
        moves: rows.length,
        missing: rows.filter(
          (row) =>
            !row.matches('button[data-move-link]') || !row.querySelector('.cat-img') || !row.querySelector('.v2-mv-pw'),
        ).length,
        priorities: rows.filter((row) => row.querySelector('.v2-mv-nm small')).length,
      };
    });
    totals.mons += counts.mons;
    totals.moves += counts.moves;
    totals.priorities += counts.priorities;
    assert.deepEqual(counts.incomplete, []);
    assert.equal(counts.missing, 0);
    const coverage = await page.locator('.route-folio').evaluateAll(async (folios) => {
      const missing: string[] = [];
      const teams = new Set<string>();
      for (const folio of folios) {
        const cards = folio.querySelectorAll<HTMLInputElement>('.rt-card input[data-trk^="v3tr:"]');
        const progress = () => folio.querySelector('[data-ed-route-prog]')?.textContent;
        const initial = progress();
        const keys = new Set<string>();
        const floors = [...folio.querySelectorAll<HTMLButtonElement>('.atlas-var-bar button[data-layer]')];
        const pins = new Set<string>();
        const rows = new Set<string>();
        for (const floor of floors.length ? floors : [null]) {
          if (floor) {
            floor.click();
            const deadline = performance.now() + 3000;
            do {
              await new Promise<number>(requestAnimationFrame);
            } while (floor.getAttribute('aria-pressed') !== 'true' && performance.now() < deadline);
          }
          if (initial !== progress()) {
            missing.push(folio.id + '/unstable-progress');
          }
          for (const cb of folio.querySelectorAll<HTMLInputElement>('input.trk-cb[data-trk]')) {
            const key = cb.dataset['trk'];
            if (key) {
              keys.add(key);
            }
          }
          for (const pin of folio.querySelectorAll<HTMLElement>('.atlas-pin[data-pin-track]')) {
            pins.add(pin.dataset['pinTrack'] ?? '');
          }
          for (const row of folio.querySelectorAll<HTMLElement>('.ak-row:has(input[data-trk^="v3tr:"])')) {
            const track = row.querySelector<HTMLInputElement>('input')?.dataset['trk'];
            if (
              track &&
              row.querySelector('button[aria-haspopup="dialog"]') &&
              row.scrollWidth <= row.clientWidth + 1
            ) {
              rows.add(track);
            }
          }
        }
        if (keys.size !== Number(initial?.match(/\/\s*(\d+)/u)?.[1] ?? 0)) {
          missing.push(folio.id + '/progress-total');
        }
        for (const card of cards) {
          const key = card.dataset['trk'] ?? '';
          teams.add(key);
          if (!pins.has(key) || !rows.has(key)) {
            missing.push(folio.id + '/' + key);
          }
        }
      }
      return { total: teams.size, missing };
    });
    totals.teams += coverage.total;
    assert.deepEqual(coverage.missing, []);
  }
  assert.ok(totals.mons >= 582 && totals.moves >= 2298 && totals.teams >= 290, JSON.stringify(totals));
  assert.ok(totals.priorities > 0);
  const first = page.locator('.v2-rt-mon-card[data-mon-types]').first();
  const move = first.locator('button[data-move-link]').first();
  const name = await move.getAttribute('data-mv-name');
  assert.ok(name);
  await move.press('Enter');
  const modal = page.locator('#guide-modal[open]');
  await modal.locator('#gm-title').filter({ hasText: name }).waitFor();
  await page.keyboard.press('Escape');
  await modal.waitFor({ state: 'hidden' });
  await page.close();
  console.log('Vol. III route teams passed');
}

const explicitUrl = process.argv[2];
if (explicitUrl) {
  await withBrowser(async (browser) => runAudit(browser, explicitUrl));
} else {
  await withPreviewBrowser(runAudit);
}

async function auditControls(browser: Browser, baseURL: string): Promise<void> {
  const page = await newCleanPage(browser, { baseURL, viewport: { width: 1440, height: 960 } });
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
  await page.locator('.j-step[data-sec="toc"]:focus').waitFor();
  await page.keyboard.press('ArrowRight');
  await page.keyboard.press('Enter');
  await page.locator('#ch-1:focus').waitFor();
  await page.locator('.j-step.current[data-sec="ch-1"][aria-current=step]').waitFor();
  assert.ok(await page.locator('#journey-fill').evaluate((el) => el.getBoundingClientRect().width > 0));
  await page.locator('#journey-bar').hover();
  const beforeWheel = await page.evaluate(() => scrollY);
  await page.mouse.wheel(0, 600);
  await page.waitForFunction((start: number) => scrollY > start, beforeWheel);
  assert.match(
    await page.evaluate(() => {
      const icon = document.querySelector('.tb-search-btn .ui-ic');
      return icon ? getComputedStyle(icon).maskImage : '';
    }),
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
  await page.locator('#guide-modal[open][aria-modal="true"]').waitFor();
  await page.keyboard.press('Tab');
  assert.equal(await page.locator('#guide-modal :focus').count(), 1);
  await page.keyboard.press('Escape');
  await page.locator('.dex-card [aria-haspopup=dialog]:focus').waitFor();
  await page.locator('#tb-guide-tab').click();
  await page.locator('.j-step').first().click();
  await page.locator('.cover a[data-guide-page="ch-1"]').click();
  await page.waitForFunction(() => (document.querySelector('#ch-1')?.textContent?.length ?? 0) > 1000);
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
  const errors: string[] = [];
  controls.on('pageerror', (error) => errors.push(error.message));
  await controls.goto('/');

  const touchMenus: ReadonlyArray<readonly [number, string, string]> = [
    [869, '#tb-team-btn', '.qx-mob-team-pop'],
    [320, '#tb-menu-btn', '.qx-mob-fullscreen'],
  ];
  for (const [width, trigger, panel] of touchMenus) {
    await controls.setViewportSize({ width, height: 740 });
    await controls.locator(trigger).click();
    const popup = controls.locator(panel);
    await popup.waitFor();
    await controls.waitForFunction((selector: string) => {
      const bounds = document.querySelector(selector)?.getBoundingClientRect();
      if (selector === '.qx-mob-fullscreen' && bounds) {
        return bounds.left === 0 && bounds.top === 0 && bounds.right === innerWidth && bounds.bottom === innerHeight;
      }

      return Boolean(bounds && bounds.left >= 7 && bounds.right <= innerWidth - 7 && bounds.bottom <= innerHeight);
    }, panel);

    if (trigger === '#tb-menu-btn') {
      await popup.getByRole('button', { name: 'Team', exact: true }).waitFor();
      await controls.getByRole('radio', { name: 'Dark', exact: true }).click();
      assert.equal(await controls.locator('html').getAttribute('data-theme'), 'dark');
    }

    await controls.keyboard.press('Escape');
    await popup.waitFor({ state: 'hidden' });
  }

  await controls.evaluate(() => {
    const w = window as Window & { showGuideToast?: (message: string) => void };
    if (typeof w.showGuideToast !== 'function') {
      throw new Error('Missing toast handler');
    }

    w.showGuideToast('Touch placement');
  });
  await controls.locator('[data-sonner-toast]').waitFor();
  assert.equal(await controls.locator('[data-sonner-toaster]').getAttribute('data-y-position'), 'top');
  await controls.goto('/tools/sync');
  await controls.waitForFunction(
    () => typeof (window as Window & { lsSetAutoFollow?: unknown }).lsSetAutoFollow === 'function',
  );
  const follow = controls.locator('#ls-autofollow-cb');
  const initial = await follow.getAttribute('aria-checked');
  await follow.click();
  assert.notEqual(await follow.getAttribute('aria-checked'), initial);
  await controls.goto('/tools/shiny');
  await controls.waitForFunction(() => typeof (window as Window & { shStep?: unknown }).shStep === 'function');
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
    if (location.pathname !== '/patcher') {
      return;
    }
    const gaps = new Set<number>();
    const sample = () => {
      const choices = document.querySelector('.pform-choices');
      const note = document.querySelector('.patch-pipeline-note');
      if (choices && note) {
        gaps.add(Math.round(note.getBoundingClientRect().top - choices.getBoundingClientRect().bottom));
      }
      requestAnimationFrame(sample);
    };
    (window as Window & { patchGaps?: Set<number> }).patchGaps = gaps;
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
  assert.equal(
    await controls.evaluate(() => (window as Window & { patchGaps?: Set<number> }).patchGaps?.size),
    1,
    'Patch steps moved on load',
  );
  await controls.emulateMedia({ reducedMotion: 'reduce' });
  await controls.goto('/dex');
  await controls.locator('.dex-card').first().waitFor();
  await controls.locator('#dex-type-btn').click();
  await controls.locator('[data-slot=select-item]').first().waitFor();
  await controls.keyboard.press('ArrowDown');
  await controls.keyboard.press('Enter');
  assert.match((await controls.locator('#dex-type-btn').textContent()) ?? '', /Normal/u);
  const caught = controls.locator('.dex-card [role=checkbox]').first();
  const checkboxStyle = async () =>
    caught.evaluate((el) => {
      const style = getComputedStyle(el);
      return [style.width === style.height, style.borderRadius, getComputedStyle(el, '::after').opacity];
    });
  assert.deepEqual(await checkboxStyle(), [true, '50%', '0']);
  await caught.click();
  await caught.evaluate(async (el) => Promise.allSettled(el.getAnimations({ subtree: true }).map((a) => a.finished)));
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
  await controls.close();
  console.log('Touch popovers, notifications, LiveSync, hunt confirmations and Pokédex controls passed');
}
