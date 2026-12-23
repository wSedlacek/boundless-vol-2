import assert from 'node:assert/strict';
import type { Locator, Page, Route } from 'playwright-core';
import { assertTutorFits, watchToolRoutes } from './browser-probes.ts';

export const auditBattleIconPairs = (table: HTMLElement): void => {
  if (!table.parentElement) {
    throw new Error(`${table.id} has no parent element`);
  }
  if (table.offsetWidth > table.parentElement.clientWidth + 1) {
    throw new Error(`${table.id} overflows its panel`);
  }
  const rows = table.querySelectorAll<HTMLTableRowElement>('tbody tr');
  if (!rows.length) {
    throw new Error(`${table.id} has no rows`);
  }
  for (const row of rows) {
    const typeEl = row.querySelector('.t-img');
    const categoryEl = row.querySelector('.cat-img');
    if (!typeEl || !categoryEl) {
      throw new Error(`Missing battle icons in ${table.id} row ${row.rowIndex}`);
    }
    const type = typeEl.getBoundingClientRect();
    const category = categoryEl.getBoundingClientRect();
    const gap = category.left - type.right;
    if (Math.abs(type.top - category.top) > 1 || gap < 4 || gap > 22) {
      throw new Error(`Misaligned battle icons in ${table.id} row ${row.rowIndex}`);
    }
  }
};

export const auditTutorDirectory = async (page: Page): Promise<void> => {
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
    const icons = new Map<string, string>();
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

export const auditTutorWidth = async (page: Page): Promise<void> => {
  await page.goto('/ref/app-tutors#tutor-442');
  await page.locator('.tutor-mon-chip').first().waitFor();
  await page.locator('#app-tutors').evaluate(assertTutorFits);
};

export const auditFacilityRoster = async (page: Page): Promise<void> => {
  await page.goto('/ref/app-facilities#fac-pwt');
  await page.locator('.fac-rt-card').nth(59).waitFor({ state: 'attached' });
  const query = page.locator('#app-facilities input[type=search]');
  await query.fill('leftovers');
  await page.locator('.fac-banner').getByText('27 Trainers').waitFor();
  const member = page.locator('.fac-mon-card').filter({ hasText: 'Leftovers' }).first();
  const dialog = page.locator('#guide-modal[open]');
  for (const [control, label] of [
    ['.v2-mc-hdr', '.v2-mc-name'],
    ['[data-move-link]', '.v2-mv-nm'],
    ['[data-item-link]', '[data-item-link]'],
  ] as const) {
    const name = await member
      .locator(label)
      .first()
      .evaluate((el) => {
        const copy = el.cloneNode(true) as HTMLElement;
        copy.querySelector('small')?.remove();
        return copy.textContent?.trim();
      });
    assert.ok(name);
    await member.locator(control).first().press('Enter');
    await dialog.locator('#gm-title').filter({ hasText: name }).waitFor({ timeout: 5000 });
    await page.keyboard.press('Escape');
    await dialog.waitFor({ state: 'hidden' });
  }
  await query.clear();
  await page.locator('.fac-banner').getByText('60 Trainers').waitFor();
};

export const auditStaticEncounter = async (page: Page): Promise<void> => {
  await page.goto('/guide/vol2/ch-4#zone-326');
  const route = page.locator('#zone-326');
  // Playwright's press() can dispatch before the deep link is visible.
  const marker = route.locator('.ak-row a.ak-link').filter({ hasText: 'Mandibuzz' });
  await marker.waitFor({ state: 'visible' });
  await marker.press('Enter');
  const encounter = page.locator('#static-630-0');
  await encounter.filter({ hasText: /Mandibuzz.*Lv\s*25/su }).waitFor();
  await encounter
    .locator('.gp-bst-line')
    .filter({ hasText: /BST.*525/su })
    .waitFor();
  await page.waitForFunction(() => {
    const top = document.querySelector('#static-630-0')?.getBoundingClientRect().top;
    return top !== undefined && top >= 0 && top < innerHeight;
  });
  await encounter.locator('.gp-hero[data-encounter-level]').first().click();
  const jump = page.locator('#guide-modal button.gm-walk-btn[data-guide-jump="static-630-0"]');
  await jump.waitFor();
  await page.waitForFunction(() => {
    const button = document.querySelector('#guide-modal button.gm-walk-btn[data-guide-jump="static-630-0"]');
    const rect = button?.getBoundingClientRect();
    return Boolean(rect && rect.top >= 0 && rect.bottom <= innerHeight);
  });
  await jump.click();
  await page.locator('#guide-modal[open]').waitFor({ state: 'detached' });
  await encounter.waitFor();
};

// Check the actual encounter moves, including gifts with fewer than four moves.
export const auditEncounterMoves = async (page: Page): Promise<void> => {
  const cases: ReadonlyArray<readonly [string, string, string]> = [
    ['ch-13', 'static-1006-0', '878,200,370,394'],
    ['ch-10', 'gift-443-0', '33,44'],
    ['ch-4', 'gift-trade-24', '235,345,78,577'],
  ];
  for (const [chapter, anchor, expected] of cases) {
    await page.goto(`/guide/vol2/${chapter}#${anchor}`);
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

const assertNoLeak = async (profile: Page): Promise<void> => {
  const leak = await profile.locator('html').getAttribute('data-wrong-pane');

  if (leak) {
    throw new Error(leak);
  }
};

const checkHistory = async (profile: Page): Promise<void> => {
  await profile.locator('#tb-prof-btn').click();
  await profile.locator('[data-pfpane="sync"]:not([inert])').waitFor();
  await assertNoLeak(profile);
  await profile.getByRole('button', { name: 'Open Trainer Profile', exact: true }).press('Enter');
  await profile.locator('.pf-dash-kpi').first().waitFor();
  await assertNoLeak(profile);
  await profile.goBack();
  await profile.locator('#pf-trainer-card').waitFor();
  await assertNoLeak(profile);
  await profile.goForward();
  await profile.locator('.pf-dash-kpi').first().waitFor();
  await assertNoLeak(profile);
};

// Hold profile data so the first paint of /tools/profile can be compared against Sync.
const holdProfileData = async (profile: Page): Promise<() => Promise<void>> => {
  const held: Route[] = [];

  const pause = (route: Route) => {
    held.push(route);
  };

  await profile.route('**/data/pf.*json*', pause);
  await profile.route('**/data/dex.*json*', pause);

  return async () => {
    await Promise.all(
      held.map(async (route) =>
        route.continue().catch(() => {
          /* Ignore already-closed routes during page teardown. */
        }),
      ),
    );
    await profile.unroute('**/data/pf.*json*');
    await profile.unroute('**/data/dex.*json*');
  };
};

export const auditProfileRoutes = async (profile: Page): Promise<Locator> => {
  await profile.addInitScript(watchToolRoutes);

  // Slow first open: Trainer Profile must never flash LiveSync controls.
  const release = await holdProfileData(profile);
  await profile.goto('/tools/profile');
  await profile.locator('.pf-skel').filter({ visible: true }).first().waitFor();
  // Tool bindings persist across visits. Hidden, inert nodes can be mounted
  // while the requested profile is loading, but must never paint or take focus.
  const exposed = await profile
    .locator('#pf-ls-card, #pf-trainer-card, .pf-sync-grid')
    .evaluateAll((nodes) => nodes.some((node) => node.getClientRects().length > 0 || !node.closest('[hidden][inert]')));
  if (exposed || (await profile.locator('.pf-skel-hero').count())) {
    throw new Error('Trainer Profile loading state showed LiveSync controls');
  }

  await release();
  await profile.waitForFunction(
    () => typeof (window as Window & { pfCopyObsOverlayUrl?: unknown }).pfCopyObsOverlayUrl === 'function',
  );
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
    const w = window as Window & { setGuideView?: (view: string, target?: string) => void };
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
const syncGeometry = (): number[] =>
  ['#site-header', '.pf-page-hdr', '.pf-tc', '.pf-tc-meta', '.pf-sync-card', '.pf-sav-card'].flatMap((selector) => {
    const element = [...document.querySelectorAll(selector)].find((node) => node.getClientRects().length);
    if (selector === '.pf-tc-meta' && !document.documentElement.hasAttribute('data-has-trainer')) {
      if (element || !document.querySelector(selector)) {
        throw new Error('Expected hidden trainer stats before save import');
      }
      return [0, 0, 0, 0];
    }
    const box = element?.getBoundingClientRect();
    if (!box?.width || !box.height) {
      throw new Error(`Missing LiveSync surface ${selector}`);
    }
    return [box.x, box.y, box.width, box.height];
  });

async function holdEntry(page: Page): Promise<() => void> {
  const entry = /\/(?:assets\/index-[^/]+\.js|src\/main\.ts)$/u;
  const gate = Promise.withResolvers<void>();
  await page.route(
    entry,
    async (route) => {
      await gate.promise;
      await route.continue();
    },
    { times: 1 },
  );
  return () => {
    gate.resolve();
  };
}

export async function auditCoverBoot(page: Page): Promise<void> {
  const release = await holdEntry(page);
  const geometry = async () =>
    page.evaluate(() => {
      const badge = document.querySelector('.cover-kicker');
      const title = document.querySelector('.cover h1');
      if (!badge || !title) {
        throw new Error('Missing cover kicker or title');
      }
      const gap = title.getBoundingClientRect().top - badge.getBoundingClientRect().bottom;
      if (Math.abs(gap - Number.parseFloat(getComputedStyle(badge).marginBottom)) > 0.1) {
        throw new Error(`Unexpected cover badge line box: ${gap}px gap`);
      }
      return [
        ...document.querySelectorAll(
          '.tb-mob-ch-lbl, .cover-kicker, .cover h1, .cover-sub, .cover nav a, #edition-select h2, #difficulty-select h2, .mob-bnav',
        ),
      ].map((el) => {
        const { x, y, width, height } = el.getBoundingClientRect();
        return [
          el.tagName,
          el.textContent?.trim(),
          ...[x, y, width, height].map((value) => Math.round(value * devicePixelRatio)),
        ];
      });
    });
  let boot;
  try {
    await page.goto('/', { waitUntil: 'commit' });
    await page.locator('#ssr-shell #edition-select h2').waitFor();
    // WebKit can defer fonts.ready until the blocked entry script runs.
    await page.waitForFunction(() => document.fonts.status === 'loaded');
    boot = await geometry();
  } finally {
    release();
  }
  await page.locator('#ssr-shell').waitFor({ state: 'detached' });
  await page.locator('#app #edition-select h2').waitFor();
  assert.deepEqual(await geometry(), boot, 'Cover moved during startup');
}

export const auditSyncBoot = async (page: Page): Promise<void> => {
  const release = await holdProfileData(page);
  const start = await holdEntry(page);
  await page.goto('/tools/sync', { waitUntil: 'commit' });
  // A committed response can be inspected before render-blocking CSS and
  // the inline header measurement run. Sample the first styled frame.
  await page.waitForFunction(() => document.documentElement.style.getPropertyValue('--topbar-h') !== '');
  await page.locator('#ssr-shell .sync-loading').waitFor();
  const boot = await page.evaluate(syncGeometry);
  start();
  await page.locator('#view-profile .sync-loading-body').waitFor();
  const pending = await page.evaluate(syncGeometry);
  await release();
  await page.locator('#pf-ls-card').waitFor();
  const ready = await page.evaluate(syncGeometry);
  for (const sample of [boot, pending]) {
    if (sample.some((value, index) => Math.abs(value - (ready[index] ?? 0)) > 1)) {
      throw new Error(`LiveSync moved on load: ${sample.join(',')} -> ${ready.join(',')}`);
    }
  }
};

export async function auditCasteliaDoors(page: Page): Promise<void> {
  await page.goto('/guide/vol2/ch-3#zone-32');
  const canvas = page.locator('#zone-32 .cm-canvas');
  const zoom = page.locator('#zone-32 .cm-zoom');
  await canvas.waitFor();
  const original = await canvas.boundingBox();
  const legend = page.locator('#zone-32 .cm-stage + .atlas-key');
  const bounds = await legend.boundingBox();
  assert.ok(original && bounds, 'Missing Castelia canvas or legend bounds');
  assert.ok(bounds.y >= original.y + original.height - 1, 'Castelia legend must sit below the map');
  const stamp = await page.locator('#zone-32 .cm-stage > .v2-map-stamp').boundingBox();
  const inset = original.x - bounds.x;
  assert.ok(stamp && inset > 0 && Math.abs(stamp.x - original.x) <= 1, 'Inset the atlas label with the map');
  assert.ok(Math.abs(bounds.width - original.width - 2 * inset) <= 1, 'Center the map with equal gutters');
  assert.ok(
    await legend.evaluate((el) => el.scrollWidth <= el.clientWidth + 1 && el.scrollHeight <= el.clientHeight + 1),
    'Castelia legend should scroll with the guide',
  );
  if (bounds.width >= 600) {
    assert.ok(
      await legend.evaluate((el) => {
        const [first, second] = el.querySelectorAll<HTMLElement>('.ak-row');
        return Boolean(first && second && first.offsetTop === second.offsetTop);
      }),
      'Use available legend columns',
    );
  }
  await zoom.click();
  assert.ok(await canvas.evaluate((el) => el.scrollWidth > el.clientWidth && el.scrollHeight > el.clientHeight));
  const enlarged = await canvas.boundingBox();
  assert.ok(enlarged, 'Missing enlarged Castelia canvas bounds');
  assert.equal(enlarged.height, original.height, 'Magnifying the city moved the guide');
  await zoom.click();
  assert.ok(
    await canvas.evaluate((el) => el.scrollWidth <= el.clientWidth + 1 && el.scrollHeight <= el.clientHeight + 1),
  );
  const doors: Readonly<Record<string, number>> = {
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
    const gate = code === 'SKY' || code === 'N3';
    const action = gate ? `jumpToRouteGate(32,${zone},event)` : `openInteriorMap(${zone})`;
    const key = page.locator(`#zone-32 .ak-row[onclick$="${action}"]`);
    await marker.waitFor();
    assert.equal(await key.count(), 1, code);
    if (gate) {
      await marker.click({ modifiers: ['Shift'] });
    } else if (code === 'N1') {
      await marker.press('Enter');
    } else {
      await marker.click();
    }
    const map = page.locator(`#atlas-modal.is-open #atlas-modal-body[data-zid="${zone}"] img.atlas-img`).first();
    await map.waitFor();
    await map.evaluate(async (image: HTMLImageElement) => image.decode());
    if (code === 'N2') {
      const measure = async () =>
        page.locator('#atlas-modal .atlas-modal-inner').evaluate((panel: HTMLElement) => {
          const split = panel.querySelector('.atlas-modal-split');
          const image = panel.querySelector<HTMLElement>('.atlas-img');
          if (!split || !image) {
            throw new Error('Missing interior map panel');
          }
          return {
            height: panel.offsetHeight,
            width: panel.offsetWidth,
            size: Math.min(image.offsetWidth, image.offsetHeight),
            clipped: split.scrollHeight > split.clientHeight + 1,
          };
        });
      const first = await measure();
      const viewport = page.viewportSize();
      assert.ok(viewport, 'Missing viewport size');
      assert.ok(
        first.size >= Math.min(viewport.width, viewport.height) * 0.45,
        'Small interiors must fill the available pane',
      );
      assert.ok(!first.clipped, 'Interior legend clipped');
      await page.locator('#atlas-modal-vars').getByText('47F').click();
      await page.locator('#atlas-modal-ttl').filter({ hasText: '47F' }).waitFor();
      const next = await measure();
      assert.equal(first.height, next.height, 'Changing floors resized the map panel');
      assert.equal(first.width, next.width, 'Changing floors resized the map panel');
      assert.ok(!next.clipped, 'Upper floor legend clipped');
      const pane = page.locator('#atlas-modal-body');
      const geometry = async () =>
        pane.evaluate((body) => {
          const frame = body.getBoundingClientRect();
          const imageEl = body.querySelector('.atlas-img');
          if (!imageEl) {
            throw new Error('Missing interior atlas image');
          }
          const image = imageEl.getBoundingClientRect();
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
      const presets: ReadonlyArray<readonly [string, number]> = [
        ['az-200-btn', 2],
        ['az-150-btn', 1.5],
      ];
      for (const [preset, scale] of presets) {
        await page.locator('#' + preset).click();
        const zoomed = await geometry();
        assert.ok(Math.abs(zoomed.width - fit.width * scale) < 4, 'Incorrect map zoom');
        assert.equal(zoomed.height, fit.height, 'Zoom moved the legend');
        assert.ok(Math.max(Math.abs(zoomed.dx), Math.abs(zoomed.dy)) < 2, 'Zoom lost the map center');
      }
      await pane.evaluate((body) => {
        body.scrollTo(0, 0);
      });
      assert.ok((await geometry()).start >= -1, 'Cannot pan to top left');
      await pane.evaluate((body) => {
        body.scrollTo(body.scrollWidth, body.scrollHeight);
      });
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
  await page.locator('#zone-32 .ak-row[onclick$="jumpToRouteGate(32,252,event)"]').click({ modifiers: ['Shift'] });
  await page.locator('#atlas-modal.is-open #atlas-modal-body[data-zid="252"]').waitFor();
  await page.keyboard.press('Escape');
  await page.locator('#atlas-modal').waitFor({ state: 'hidden' });
  await page.locator('#zone-32 .cm-node[data-cid="B1"]').click();
  const gym = page.locator('#zone-29');
  await gym.waitFor();
  await page.waitForURL('**/guide/vol2/ch-3#zone-29');
  assert.equal(await page.locator('#atlas-modal.is-open').count(), 0);
  const route = gym.locator('[data-cocoon-route]');
  assert.equal(await route.locator('li').count(), 6);
  assert.deepEqual(
    await route
      .locator('[data-trainer-link]')
      .evaluateAll((buttons) => buttons.map((button) => button.getAttribute('data-trainer-link'))),
    ['734', '735', '736', '737'],
  );
  await route.locator('img[alt^="Castelia Gym"]').evaluateAll(async (images: HTMLImageElement[]) => {
    if (images.length !== 5) {
      throw new Error('Missing cocoon ride');
    }
    await Promise.all(images.map(async (image) => image.decode()));
  });
  await route.locator('a[href="#boss-burgh"]').click();
  await page.waitForURL('**/guide/vol2/ch-3#boss-burgh');
}

// Overlay scrollbars do not reduce clientWidth. Measure the actual text edge.
export function auditLearnsetGutter(frame: Element): void {
  const body = frame.querySelector('.dex-ls-wrap, .gp-ls-wrap');
  const header = frame.querySelector<HTMLTableElement>('.ls-head-tbl.active, .ls-head-tbl:not([data-mv-head])');
  const table = body?.querySelector<HTMLTableElement>('.ls-tbl.active, .ls-tbl:not([data-mv-pane])');
  const headerRow = header?.rows[0];
  const row = table?.querySelector<HTMLTableRowElement>('tr:has(.cat-img, .cat-img-sm)');
  if (!body || !headerRow || !row) {
    throw new Error('Missing learnset table elements');
  }
  const headings = [...headerRow.cells].filter((cell) => cell.offsetWidth);
  const cells = [...row.cells].filter((cell) => cell.offsetWidth);
  const lastCell = cells.at(-1);
  if (!lastCell) {
    throw new Error('Missing learnset row cells');
  }
  const text = document.createRange();
  text.selectNodeContents(lastCell);
  if (body.getBoundingClientRect().right - text.getBoundingClientRect().right < 16) {
    throw new Error('Learnset numbers overlap the scrollbar lane');
  }
  if (
    cells.some((cell, i) => {
      const heading = headings[i];
      return !heading || Math.abs(cell.getBoundingClientRect().right - heading.getBoundingClientRect().right) > 1;
    })
  ) {
    throw new Error('Learnset header and body are misaligned');
  }
}

export async function auditDexTabs(page: Page): Promise<void> {
  await page.goto('/dex');
  await page.locator('.dex-card').first().click();
  const rail = page.locator('#guide-modal .dex-mv-tabs');
  await rail.waitFor();
  await page.locator('.dex-r-frame').evaluate(auditLearnsetGutter);
  await rail.evaluate((list: HTMLElement) => {
    const bar = list.parentElement;
    if (!bar?.parentElement) {
      throw new Error('Missing Pokédex tab bar');
    }
    const tabs = [...list.children] as HTMLElement[];
    const firstTab = tabs[0];
    if (!firstTab) {
      throw new Error('Missing Pokédex tabs');
    }
    const checkRow = () => {
      if (tabs.some((tab) => tab.offsetTop !== firstTab.offsetTop || getComputedStyle(tab).whiteSpace !== 'nowrap')) {
        throw new Error(`Wrapped Pokédex tabs at ${bar.clientWidth}px`);
      }
    };
    checkRow();
    for (const width of [492, 491, 426, 390, 389, 258]) {
      if (width > bar.parentElement.clientWidth) {
        continue;
      }
      bar.style.width = `${width}px`;
      checkRow();
      if (list.scrollWidth > list.clientWidth + 1) {
        throw new Error(`Unexpected tab overflow at ${width}px`);
      }
    }
    bar.style.width = '200px';
    checkRow();
    const last = tabs.at(-1);
    if (!last) {
      throw new Error('Missing last Pokédex tab');
    }
    last.focus({ preventScroll: true });
    if (last.getBoundingClientRect().right > list.getBoundingClientRect().right + 1) {
      throw new Error('Last Pokédex tab is out of reach');
    }
  });
}

export const auditGrottoLinks = async (page: Page): Promise<void> => {
  await page.goto('/ref/app-grottos');
  await page.locator('#grotto-0 .gr-map').waitFor();
  assert.equal(await page.locator('.gr-map').count(), 20);
  const cases: ReadonlyArray<readonly [number, number, string]> = [
    [0, 445, 'G1'],
    [3, 331, 'G1'],
    [5, 331, 'G2'],
  ];
  for (const [id, zone, marker] of cases) {
    const button = page.locator(`#grotto-${id} .gr-map`);
    if (id === 5) {
      await button.press('Enter');
    } else {
      await button.click();
    }
    const pin = page.locator(`#atlas-modal-body[data-zid="${zone}"] .ap-grotto.grotto-target`);
    await pin.waitFor();
    assert.equal(await pin.textContent(), marker);
    assert.ok(await pin.evaluate((el) => document.activeElement === el));
    await page.keyboard.press('Escape');
    await page.locator('#atlas-modal').waitFor({ state: 'hidden' });
  }
};
