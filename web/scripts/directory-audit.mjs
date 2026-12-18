import assert from 'node:assert/strict';
import { assertTutorFits, watchToolRoutes } from './browser-probes.mjs';

/** @param {Element} table - Rendered move or TM directory. */
export const auditBattleIconPairs = (table) => {
  if (table.offsetWidth > table.parentElement.clientWidth + 1) throw new Error(`${table.id} overflows its panel`);
  const rows = table.querySelectorAll('tbody tr');
  if (!rows.length) throw new Error(`${table.id} has no rows`);
  for (const row of rows) {
    const type = row.querySelector('.t-img').getBoundingClientRect();
    const category = row.querySelector('.cat-img').getBoundingClientRect();
    const gap = category.left - type.right;
    if (Math.abs(type.top - category.top) > 1 || gap < 4 || gap > 22) {
      throw new Error(`Misaligned battle icons in ${table.id} row ${row.rowIndex}`);
    }
  }
};

/**
 * @param {Readonly<Pick<import('playwright-core').Page, 'locator' | 'getByRole' | 'goto'>>} page - Desktop guide in the layout audit.
 * @returns {Promise<void>} Resolves after checking static headers and keyboard navigation.
 */
export const auditTutorDirectory = async (page) => {
  await page.locator('body').press('Control+k');
  await page.locator('.us-input').waitFor();
  await page.locator('.us-input').press('Escape');
  await page.goto('/ref/app-tutors#tutor-442');
  await page.locator('#tutor-442 [aria-expanded=true]').waitFor();

  if (await page.locator('.tutor-tbl th:is([aria-sort], :has(button))').count()) {
    throw new Error('Tutor headers should be static');
  }

  await page.getByRole('button', { name: /Compatible Pokémon for Sleep Talk/u }).click();
  await page.locator('.tutor-mon-chip').first().press('End');
  await page.locator('[data-learner="1348"]:focus').waitFor();

  if ((await page.locator('.tutor-mon-chip').count()) >= 120) {
    throw new Error('The learner list mounted too many buttons');
  }

  await page.locator('.tutor-compat-grid input').fill('eevee');
  await page.getByRole('button', { name: 'Eevee', exact: true }).waitFor();

  await page.goto('/ref/app-moves');
  await page.locator('#app-moves .cat-img').first().waitFor();
  await page.locator('#app-moves').evaluate((directory) => {
    const icons = new Map();
    for (const icon of directory.querySelectorAll('.t-img, .cat-img')) {
      const label = icon.getAttribute('aria-label');
      if (!label || icon.getAttribute('title') !== label) {
        throw new Error('Missing battle icon label');
      }

      if (!icons.has(label)) {
        const glyph = getComputedStyle(icon, '::before');
        if (glyph.maskImage === 'none' || Number.parseFloat(glyph.width) < 10 || glyph.content === 'none') {
          throw new Error(`Missing battle icon for ${label}`);
        }
        icons.set(label, glyph.maskImage);
      }
    }

    if (new Set(icons.values()).size !== 21) {
      throw new Error('Expected distinct icons for 18 types and 3 move categories');
    }
  });
};

/**
 * @param {Readonly<Pick<import('playwright-core').Page, 'locator' | 'goto'>>} page - Guide at the current audit width.
 * @returns {Promise<void>} Resolves once the expanded table fits.
 */
export const auditTutorWidth = async (page) => {
  await page.goto('/ref/app-tutors#tutor-442');
  await page.locator('.tutor-mon-chip').first().waitFor();
  await page.locator('#app-tutors').evaluate(assertTutorFits);
};

/**
 * @param {Readonly<Pick<import('playwright-core').Page, 'locator' | 'goto' | 'waitForFunction'>>} page - Desktop guide.
 * @returns {Promise<void>} Resolves after filtering and restoring the full PWT roster.
 */
export const auditFacilityRoster = async (page) => {
  await page.goto('/ref/app-facilities#fac-pwt');
  await page.locator('.fac-rt-card').nth(54).waitFor({ state: 'attached' });
  const query = page.locator('#app-facilities input[type=search]');
  await query.fill('leftovers');
  await page.locator('.fac-banner').getByText('23 Trainers').waitFor();
  await query.clear();
  await page.locator('.fac-banner').getByText('55 Trainers').waitFor();
};

/**
 * @param {Readonly<Pick<import('playwright-core').Page, 'locator' | 'goto' | 'waitForFunction'>>} page - Desktop guide.
 * @returns {Promise<void>} Resolves after opening the level-specific battle from the map key.
 */
export const auditStaticEncounter = async (page) => {
  await page.goto('/#zone-326');
  const route = page.locator('#zone-326');
  // Playwright's press() can dispatch before the deep link is visible.
  const marker = route.locator('.ak-row button').filter({ hasText: 'Mandibuzz' });
  await marker.waitFor({ state: 'visible' });
  await marker.press('Enter');
  const encounter = page.locator('#static-630-0');
  await encounter.filter({ hasText: /Mandibuzz.*Lv\s*25/su }).waitFor();
  await encounter
    .getByText(/Base Stats/u)
    .first()
    .waitFor();
  await page.waitForFunction(() => {
    const top = document.querySelector('#static-630-0')?.getBoundingClientRect().top;
    return top >= 0 && top < innerHeight;
  });
  await encounter.locator('.gp-hero[data-encounter-level]').first().click();
  const jump = page.locator('#gm-foot [data-guide-jump="static-630-0"]');
  await jump.waitFor();
  await page.waitForFunction(() => {
    const button = document.querySelector('#gm-foot [data-guide-jump="static-630-0"]');
    const rect = button?.getBoundingClientRect();
    return rect && rect.top >= 0 && rect.bottom <= innerHeight;
  });
  await jump.click();
  await page.locator('#guide-modal[open]').waitFor({ state: 'detached' });
  await encounter.waitFor();
};

/** @typedef {Readonly<Pick<import('playwright-core').Page, 'locator'|'addInitScript'|'goto'|'goBack'|'goForward'|'waitForFunction'|'evaluate'|'route'|'unroute'>>} ProfilePage */

/** Check the actual encounter moves, including gifts with fewer than four moves.
 * @param {Readonly<Pick<import('playwright-core').Page, 'locator' | 'goto'>>} page - Guide.
 */
export const auditEncounterMoves = async (page) => {
  for (const [anchor, expected] of [
    ['static-1006-0', '416,878,200,370'],
    ['gift-443-0', '33,44'],
    ['trade-24', '235,345,78,577'],
  ]) {
    await page.goto(`/#${anchor}`);
    const card = page.locator(`#${anchor}`);
    const rows = card.locator('.encounter-moves [data-move-link]');
    await rows.first().waitFor();
    const inline = await rows.evaluateAll((nodes) =>
      nodes.map((node) => node.getAttribute('data-move-link')).join(','),
    );
    await card.locator('[data-encounter-level]').press('Enter');
    const active = page.locator('#guide-modal [data-mv-pane=act].active [data-move-link]');
    await active.first().waitFor();
    const modal = await active.evaluateAll((nodes) =>
      nodes.map((node) => node.getAttribute('data-move-link')).join(','),
    );
    if (inline !== expected || modal !== inline) {
      throw new Error(`${anchor} expected ${expected}, got card ${inline} and modal ${modal}`);
    }
    await page.locator('#guide-modal').press('Escape');
    await page.locator('#guide-modal').waitFor({ state: 'hidden' });
  }
};

/**
 * @param {ProfilePage} profile - Guide tab.
 * @returns {Promise<void>} Throws when a wrong pane or completion modal leaked.
 */
const assertNoLeak = async (profile) => {
  const leak = await profile.locator('html').getAttribute('data-wrong-pane');

  if (leak) {
    throw new Error(leak);
  }
};

/**
 * @param {ProfilePage} profile - Guide tab.
 * @returns {Promise<void>} Resolves after both history directions restore the correct page.
 */
const checkHistory = async (profile) => {
  await profile.locator('#tb-prof-btn').click();
  await profile.locator('[data-pfpane="sync"]:not([inert])').waitFor();
  await assertNoLeak(profile);
  await profile.locator('#pf-trainer-card').press('Enter');
  await profile.locator('.pf-dash-kpi').first().waitFor();
  await assertNoLeak(profile);
  await profile.goBack();
  await profile.locator('#pf-trainer-card').waitFor();
  await assertNoLeak(profile);
  await profile.goForward();
  await profile.locator('.pf-dash-kpi').first().waitFor();
  await assertNoLeak(profile);
};

/**
 * Hold profile data so the first paint of /tools/profile can be compared against Sync.
 * @param {ProfilePage} profile - Guide tab with Playwright routing.
 * @returns {Promise<() => Promise<void>>} Release function that continues blocked responses.
 */
const holdProfileData = async (profile) => {
  /** @type {import('playwright-core').Route[]} */
  const held = [];

  /** @param {import('playwright-core').Route} route */
  const pause = (route) => {
    held.push(route);
  };

  await profile.route('**/data/pf.*json*', pause);
  await profile.route('**/data/dex.*json*', pause);

  return async () => {
    await Promise.all(held.map(async (route) => route.continue().catch(() => {})));
    await profile.unroute('**/data/pf.*json*');
    await profile.unroute('**/data/dex.*json*');
  };
};

/**
 * @param {ProfilePage} profile - Guide tab.
 * @returns {Promise<import('playwright-core').Locator>} Active dashboard metrics.
 */
export const auditProfileRoutes = async (profile) => {
  await profile.addInitScript(watchToolRoutes);

  // Slow first open: Trainer Profile must never flash LiveSync controls.
  const release = await holdProfileData(profile);
  await profile.goto('/tools/profile');
  await profile.locator('.pf-skel').waitFor();
  // Tool bindings persist across visits. Hidden, inert nodes can be mounted
  // while the requested profile is loading, but must never paint or take focus.
  const exposed = await profile
    .locator('#pf-ls-card, #pf-trainer-card, .pf-sync-grid')
    .evaluateAll((nodes) => nodes.some((node) => node.getClientRects().length > 0 || !node.closest('[hidden][inert]')));
  if (exposed || (await profile.locator('.pf-skel-hero').count())) {
    throw new Error('Trainer Profile loading state showed LiveSync controls');
  }

  await release();
  await profile.waitForFunction(() => typeof window.pfCopyObsOverlayUrl === 'function');
  const cards = profile.locator('.pf-dash-kpi');
  await cards.first().waitFor();

  if ((await cards.count()) !== 6) {
    throw new Error('Expected six profile metrics');
  }

  if (await profile.locator('[data-pfpane="sync"]:not([inert])').count()) {
    throw new Error('Sync pane visible on /tools/profile');
  }

  await assertNoLeak(profile);

  // Completion modal must not survive navigation to an outer page.
  await profile.goto('/tools/completion');
  await profile.locator('#guide-modal[open]').waitFor();
  await profile.evaluate(() => {
    /** @type {{ setGuideView?: (view: string, target?: string) => void }} */
    const w = window;
    w.setGuideView?.('dex');
  });
  await profile.locator('#view-dex:not([hidden])').waitFor();
  await profile.locator('#guide-modal[open]').waitFor({ state: 'detached' });
  await assertNoLeak(profile);

  await profile.goto('/tools/profile');
  await cards.first().waitFor();
  await checkHistory(profile);

  return cards;
};

// The static response, the Svelte pending state and the interactive page must
// agree even when the script and profile data arrive on different frames.
const syncGeometry = () =>
  ['#site-header', '.pf-page-hdr', '.pf-tc', '.pf-tc-meta', '.pf-sync-card', '.pf-sav-card'].flatMap((selector) => {
    const element = [...document.querySelectorAll(selector)].find((node) => node.getClientRects().length);
    const box = element?.getBoundingClientRect();
    if (!box?.width || !box.height) throw new Error(`Missing LiveSync surface ${selector}`);
    return [box.x, box.y, box.width, box.height];
  });

async function holdEntry(page) {
  const entry = /\/(?:assets\/index-[^/]+\.js|src\/main\.ts)$/u;
  const gate = Promise.withResolvers();
  await page.route(
    entry,
    async (route) => {
      await gate.promise;
      await route.continue();
    },
    { times: 1 },
  );
  return () => gate.resolve();
}

export async function auditCoverBoot(page) {
  const release = await holdEntry(page);
  const geometry = () =>
    page.evaluate(() => {
      const badge = document.querySelector('.cover-badge');
      const title = document.querySelector('.cover h1');
      const gap = title.getBoundingClientRect().top - badge.getBoundingClientRect().bottom;
      if (Math.abs(gap - Number.parseFloat(getComputedStyle(badge).marginBottom)) > 0.1) {
        throw new Error(`Unexpected cover badge line box: ${gap}px gap`);
      }
      return [
        ...document.querySelectorAll(
          '.cover-badge, .cover h1, .cover-sub, .cover nav a, .cover-stats, #difficulty-select h2',
        ),
      ].map((el) => {
        const { x, y, width, height } = el.getBoundingClientRect();
        return [el.tagName, ...[x, y, width, height].map((value) => Math.round(value * devicePixelRatio))];
      });
    });
  await page.goto('/', { waitUntil: 'commit' });
  await page.locator('#ssr-shell .cover-stats').waitFor();
  await page.evaluate(() => document.fonts.ready.then(() => undefined));
  const boot = await geometry();
  release();
  await page.locator('#ssr-shell').waitFor({ state: 'detached' });
  await page.locator('#app .cover-stats').waitFor();
  assert.deepEqual(await geometry(), boot, 'Cover moved during startup');
}

/** @param {ProfilePage} page - Fresh browser page with service workers disabled. */
export const auditSyncBoot = async (page) => {
  const release = await holdProfileData(page);
  const start = await holdEntry(page);
  await page.goto('/tools/sync', { waitUntil: 'commit' });
  // A committed response can be inspected before render-blocking CSS and
  // the inline header measurement run. Sample the first styled frame.
  await page.waitForFunction(() => document.documentElement.style.getPropertyValue('--topbar-h') !== '');
  await page.locator('#ssr-shell .sync-loading').waitFor();
  const boot = await page.evaluate(syncGeometry);
  start();
  await page.locator('#view-profile .sync-loading').waitFor();
  const pending = await page.evaluate(syncGeometry);
  await release();
  await page.locator('#pf-ls-card').waitFor();
  const ready = await page.evaluate(syncGeometry);
  for (const sample of [boot, pending]) {
    if (sample.some((value, index) => Math.abs(value - ready[index]) > 1)) {
      throw new Error(`LiveSync moved on load: ${sample} -> ${ready}`);
    }
  }
};

/**
 * @param {import('playwright-core').Page} page - Guide with the Castelia schematic.
 * @returns {Promise<void>} Resolves once every building has opened its own image.
 */
export async function auditCasteliaDoors(page) {
  await page.goto('/#zone-32');
  const canvas = page.locator('#zone-32 .cm-canvas');
  const zoom = page.locator('#zone-32 .cm-zoom');
  await canvas.waitFor();
  const original = await canvas.boundingBox();
  const legend = page.locator('#zone-32 .cm-stage + .atlas-key');
  const bounds = await legend.boundingBox();
  assert.ok(bounds.y >= original.y + original.height - 1, 'Castelia legend must sit below the map');
  assert.ok(Math.abs(bounds.width - original.width) <= 1, 'Castelia map must fill the card');
  assert.ok(
    await legend.evaluate((el) => el.scrollWidth <= el.clientWidth + 1 && el.scrollHeight <= el.clientHeight + 1),
    'Castelia legend should scroll with the guide',
  );
  if (bounds.width >= 600) {
    assert.ok(
      await legend.evaluate((el) => {
        const [first, second] = el.querySelectorAll('.ak-row');
        return first.offsetTop === second.offsetTop;
      }),
      'Use available legend columns',
    );
  }
  await zoom.click();
  assert.ok(await canvas.evaluate((el) => el.scrollWidth > el.clientWidth && el.scrollHeight > el.clientHeight));
  const enlarged = await canvas.boundingBox();
  assert.equal(enlarged.height, original.height, 'Magnifying the city moved the guide');
  await zoom.click();
  assert.ok(
    await canvas.evaluate((el) => el.scrollWidth <= el.clientWidth + 1 && el.scrollHeight <= el.clientHeight + 1),
  );
  const doors = {
    SKY: 252,
    N3: 51,
    B2: 56,
    B3: 632,
    B4: 53,
    B6: 43,
    B7: 47,
    W1: 42,
    W2: 44,
    W3: 41,
    N1: 49,
    N2: 58,
    P4: 52,
  };
  for (const [code, zone] of Object.entries(doors)) {
    const marker = page.locator(`#zone-32 .cm-node[data-cid="${code}"]`);
    const key = page.locator(`#zone-32 .ak-row[onclick="openInteriorMap(${zone})"]`);
    await marker.waitFor();
    assert.equal(await key.count(), 1, code);
    if (code === 'N3') await marker.press('Enter');
    else await marker.click();
    const map = page.locator(`#atlas-modal.is-open #atlas-modal-body[data-zid="${zone}"] img.atlas-img`).first();
    await map.waitFor();
    await map.evaluate((image) => image.decode());
    if (code === 'N2') {
      const measure = () =>
        page.locator('#atlas-modal .atlas-modal-inner').evaluate((panel) => {
          const split = panel.querySelector('.atlas-modal-split');
          const image = panel.querySelector('.atlas-img');
          return {
            height: panel.offsetHeight,
            width: panel.offsetWidth,
            size: Math.min(image.offsetWidth, image.offsetHeight),
            clipped: split.scrollHeight > split.clientHeight + 1,
          };
        });
      const first = await measure();
      const { width, height } = page.viewportSize();
      assert.ok(first.size >= Math.min(width, height) * 0.45, 'Small interiors must fill the available pane');
      assert.ok(!first.clipped, 'Interior legend clipped');
      await page.locator('#atlas-modal-vars').getByText('47F').click();
      await page.locator('#atlas-modal-ttl').filter({ hasText: '47F' }).waitFor();
      const next = await measure();
      assert.equal(first.height, next.height, 'Changing floors resized the map panel');
      assert.equal(first.width, next.width, 'Changing floors resized the map panel');
      assert.ok(!next.clipped, 'Upper floor legend clipped');
      const pane = page.locator('#atlas-modal-body');
      const geometry = () =>
        pane.evaluate((body) => {
          const frame = body.getBoundingClientRect();
          const image = body.querySelector('.atlas-img').getBoundingClientRect();
          return {
            width: image.width,
            height: frame.height,
            dx: image.left + image.width / 2 - frame.left - body.clientWidth / 2,
            dy: image.top + image.height / 2 - frame.top - body.clientHeight / 2,
            start: Math.min(image.left - frame.left, image.top - frame.top),
            end: Math.min(frame.right - image.right, frame.bottom - image.bottom),
          };
        });
      const fit = await geometry();
      for (const [preset, scale] of [
        ['az-200-btn', 2],
        ['az-150-btn', 1.5],
      ]) {
        await page.locator('#' + preset).click();
        const enlarged = await geometry();
        assert.ok(Math.abs(enlarged.width - fit.width * scale) < 4, 'Incorrect map zoom');
        assert.equal(enlarged.height, fit.height, 'Zoom moved the legend');
        assert.ok(Math.max(Math.abs(enlarged.dx), Math.abs(enlarged.dy)) < 2, 'Zoom lost the map center');
      }
      await pane.evaluate((body) => body.scrollTo(0, 0));
      assert.ok((await geometry()).start >= -1, 'Cannot pan to top left');
      await pane.evaluate((body) => body.scrollTo(body.scrollWidth, body.scrollHeight));
      assert.ok((await geometry()).end >= -1, 'Cannot pan to bottom right');
      await page.locator('#az-fit-btn').click();
      const restored = await geometry();
      assert.equal(restored.width, fit.width);
      assert.ok(Math.min(restored.start, restored.end) >= -1, 'Fit clipped the map');
    }
    assert.equal(new URL(page.url()).hash, '#zone-32');
    await page.keyboard.press('Escape');
    await page.locator('#atlas-modal').waitFor({ state: 'hidden' });
  }
  await page.locator('#zone-32 .ak-row[onclick="openInteriorMap(252)"]').click();
  await page.locator('#atlas-modal.is-open #atlas-modal-body[data-zid="252"]').waitFor();
  await page.keyboard.press('Escape');
  await page.locator('#atlas-modal').waitFor({ state: 'hidden' });
  await page.locator('#zone-32 .cm-node[data-cid="B1"]').click();
  const gym = page.locator('#zone-29');
  await gym.waitFor();
  await page.waitForURL('**/#zone-29');
  assert.equal(await page.locator('#atlas-modal.is-open').count(), 0);
  const route = gym.locator('[data-cocoon-route]');
  assert.equal(await route.locator('li').count(), 6);
  assert.deepEqual(
    await route
      .locator('[data-trainer-link]')
      .evaluateAll((buttons) => buttons.map((button) => button.dataset.trainerLink)),
    ['734', '735', '736', '737'],
  );
  await route.locator('img[alt^="Castelia Gym"]').evaluateAll(async (images) => {
    if (images.length !== 5) throw new Error('Missing cocoon ride');
    await Promise.all(images.map((image) => image.decode()));
  });
  await route.locator('a[href="#boss-burgh"]').click();
  await page.waitForURL('**/#boss-burgh');
}

// Overlay scrollbars do not reduce clientWidth. Measure the actual text edge.
export function auditLearnsetGutter(frame) {
  const body = frame.querySelector('.dex-ls-wrap, .gp-ls-wrap');
  const header = frame.querySelector('.ls-head-tbl.active, .ls-head-tbl:not([data-mv-head])');
  const table = body.querySelector('.ls-tbl.active, .ls-tbl:not([data-mv-pane])');
  const visibleCells = (row) => [...row.cells].filter((cell) => cell.offsetWidth);
  const headings = visibleCells(header.rows[0]);
  const row = table.querySelector('tr:has(.cat-img, .cat-img-sm)');
  const cells = visibleCells(row);
  const right = (el) => el.getBoundingClientRect().right;
  const text = document.createRange();
  text.selectNodeContents(cells.at(-1));
  if (right(body) - right(text) < 16) throw new Error('Learnset numbers overlap the scrollbar lane');
  if (cells.some((cell, i) => Math.abs(right(cell) - right(headings[i])) > 1)) {
    throw new Error('Learnset header and body are misaligned');
  }
}

export async function auditDexTabs(page) {
  await page.goto('/dex');
  await page.locator('.dex-card').first().click();
  const rail = page.locator('#guide-modal .dex-mv-tabs');
  await rail.waitFor();
  await page.locator('.dex-r-frame').evaluate(auditLearnsetGutter);
  await rail.evaluate((list) => {
    const bar = list.parentElement;
    const tabs = [...list.children];
    const checkRow = () => {
      if (tabs.some((tab) => tab.offsetTop !== tabs[0].offsetTop || getComputedStyle(tab).whiteSpace !== 'nowrap')) {
        throw new Error(`Wrapped Pokédex tabs at ${bar.clientWidth}px`);
      }
    };
    checkRow();
    for (const width of [492, 491, 426, 390, 389, 258]) {
      if (width > bar.parentElement.clientWidth) continue;
      bar.style.width = `${width}px`;
      checkRow();
      if (list.scrollWidth > list.clientWidth + 1) throw new Error(`Unexpected tab overflow at ${width}px`);
    }
    bar.style.width = '200px';
    checkRow();
    const last = tabs.at(-1);
    last.focus({ preventScroll: true });
    if (last.getBoundingClientRect().right > list.getBoundingClientRect().right + 1) {
      throw new Error('Last Pokédex tab is out of reach');
    }
  });
}

/** @param {import('playwright-core').Page} page - Guide with the reference routes mounted. */
export const auditGrottoLinks = async (page) => {
  await page.goto('/ref/app-grottos');
  await page.locator('#grotto-0 .gr-map').waitFor();
  assert.equal(await page.locator('.gr-map').count(), 20);
  for (const [id, zone, marker] of [
    [0, 445, 'G1'],
    [3, 331, 'G1'],
    [5, 331, 'G2'],
  ]) {
    const button = page.locator(`#grotto-${id} .gr-map`);
    if (id === 5) await button.press('Enter');
    else await button.click();
    const pin = page.locator(`#atlas-modal-body[data-zid="${zone}"] .ap-grotto.grotto-target`);
    await pin.waitFor();
    assert.equal(await pin.textContent(), marker);
    assert.ok(await pin.evaluate((el) => document.activeElement === el));
    await page.keyboard.press('Escape');
    await page.locator('#atlas-modal').waitFor({ state: 'hidden' });
  }
};
