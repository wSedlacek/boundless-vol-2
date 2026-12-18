// Playwright serializes these functions for execution in the page.
export const requestedData = () =>
  performance
    .getEntriesByType('resource')
    .filter((entry) => entry.name.includes('/data/'))
    .map((entry) => entry.name);

/**
 * @param {Readonly<Element>} el - Region map frame.
 * @returns {Promise<boolean>} Whether the decoded map fits its pane.
 */
export const regionFits = async (el) => {
  const art = el.querySelector('picture img.wm-map-bg');

  if (!(art instanceof HTMLImageElement)) {
    return false;
  }

  await art.decode();

  if (art.naturalWidth !== Number(art.getAttribute('width'))) {
    return false;
  }

  const map = el.getBoundingClientRect();
  const pane = el.parentElement.getBoundingClientRect();

  return (
    map.width > 0 &&
    map.height > 0 &&
    map.top >= -1 &&
    map.bottom <= innerHeight + 1 &&
    map.left >= pane.left - 1 &&
    map.right <= pane.right + 1 &&
    map.top >= pane.top - 1 &&
    map.bottom <= pane.bottom + 1 &&
    Math.min(pane.width - map.width, pane.height - map.height) <= 1
  );
};

/**
 * @param {Readonly<HTMLElement>} button - Search dismiss button.
 * @returns {number} Largest center offset in CSS pixels.
 */
export const labelOffset = (button) => {
  const visible = [...button.querySelectorAll('span')].find((el) => el.offsetWidth);

  if (!visible) {
    throw new Error('Search close label is missing');
  }

  const text = document.createRange();
  text.selectNodeContents(visible);
  const bounds = button.getBoundingClientRect();
  const glyphs = text.getBoundingClientRect();

  return (
    Math.max(
      Math.abs(glyphs.top + glyphs.bottom - bounds.top - bounds.bottom),
      Math.abs(glyphs.left + glyphs.right - bounds.left - bounds.right),
    ) / 2
  );
};

export const checkSearchPress = async () => {
  await document.fonts.ready;
  const button = document.querySelector('#tb-search-btn');

  if (!(button instanceof HTMLElement)) {
    throw new TypeError('Missing search trigger');
  }

  const before = button.getBoundingClientRect();
  const pointer = { isPrimary: true, pointerId: 1, bubbles: true };
  button.dispatchEvent(new PointerEvent('pointerdown', pointer));

  try {
    await button.getAnimations().at(-1)?.finished;
    const after = button.getBoundingClientRect();
    const style = getComputedStyle(button);

    if (
      before.x !== after.x ||
      before.y !== after.y ||
      before.width !== after.width ||
      before.height !== after.height
    ) {
      throw new Error('Search moved on press');
    }

    if (!style.boxShadow.includes('inset') || style.opacity !== '1') {
      throw new Error('Expected a press tint with stable label opacity');
    }
  } finally {
    button.dispatchEvent(new PointerEvent('pointercancel', pointer));
  }
};

// Advance on every frame so a renderer which waits for scroll settle cannot pass.
/**
 * @param {number} frames - Number of samples across both directions.
 * @returns {boolean} Whether the fling finished.
 */
export const auditFastScroll = (frames) => {
  const stats = document.body.dataset;
  const frame = Number(stats.frame ?? 0);
  const slot = document.elementFromPoint(innerWidth / 2, innerHeight * 0.56)?.closest('section.lazy-sec,.vblock');
  stats.streak = slot instanceof HTMLElement && !slot.dataset.vbMounted ? String(Number(stats.streak ?? 0) + 1) : '0';
  stats.mounted = String(
    Number(stats.mounted ?? 0) + Number(slot instanceof HTMLElement && Boolean(slot.dataset.vbMounted)),
  );

  if (Number(stats.streak) > 10 || (frame === frames && Number(stats.mounted ?? 0) < 40)) {
    throw new Error(`Fling saw ${stats.mounted} rendered samples and ${stats.streak} consecutive placeholders`);
  }

  stats.frame = String(frame + 1);
  window.scrollBy({ top: frame < frames / 2 ? 640 : -640, behavior: 'instant' });

  return frame === frames;
};

export const assertTutorFits = () => {
  for (const element of document.querySelectorAll(
    '.tutor-row, .tutor-row td, #app-tutors [data-slot="table-container"]',
  )) {
    if (element.scrollWidth > element.clientWidth + 1) {
      throw new Error(`Tutor overflow at ${innerWidth}px in ${element.tagName}`);
    }
  }
};

export const nimbasaPoint = () => {
  const node = document.querySelector('.wm-node[aria-label="Nimbasa City"]');

  if (!(node instanceof SVGGraphicsElement)) {
    throw new TypeError('Missing Nimbasa marker');
  }

  const transform = node.getScreenCTM();

  return [transform.e, transform.f];
};

/**
 * @param {string} id - Deep-linked guide section.
 * @returns {boolean} Whether the header and sidebar leave the section visible.
 */
export const sectionInView = (id) => {
  const section = document.querySelector(`#${id}`);

  if (!section) {
    return false;
  }

  const rect = section.getBoundingClientRect();
  const header = document.querySelector('#site-header').getBoundingClientRect();
  const x = rect.left + 42;
  const y = rect.top + 36;

  return (
    Math.abs(rect.left + rect.right - innerWidth) <= 2 &&
    y > header.bottom &&
    y < header.bottom + 100 &&
    section.contains(document.elementFromPoint(x, y))
  );
};

// Sample before paint. A final DOM assertion alone misses a one-frame flash during hydration.
export const watchToolRoutes = () => {
  const checkFrame = () => {
    const path = location.pathname.replace(/\/$/, '') || '/';
    const onTools = path === '/tools' || path.startsWith('/tools/');
    const expected = path === '/tools' ? null : path.startsWith('/tools/') ? path.slice('/tools/'.length) : null;

    for (const pane of document.querySelectorAll('.pf-pane')) {
      if (!(pane instanceof HTMLElement)) {
        continue;
      }

      const id = pane.dataset.pfpane || '';
      const visible = pane.getClientRects().length > 0;

      if (!onTools) {
        if (visible) {
          document.documentElement.dataset.wrongPane = `${path} leaked tool pane ${id}`;
        }

        continue;
      }

      if (visible && id !== expected) {
        document.documentElement.dataset.wrongPane = `${path} rendered ${id}`;
      }

      // Stale .active without matching the URL must stay hidden.
      if (pane.classList.contains('active') && pane.hasAttribute('hidden') === false && id !== expected) {
        document.documentElement.dataset.wrongPane = `${path} active class on ${id}`;
      }
    }

    const tracker = document.querySelector('#guide-modal[open][data-mtype="tracker"]');

    if (tracker && path !== '/tools/completion') {
      document.documentElement.dataset.wrongPane = `${path} showed completion tracker`;
    }

    requestAnimationFrame(checkFrame);
  };

  requestAnimationFrame(checkFrame);
};

/**
 * Sample the real top layer on every frame. Compare the opacity of both
 * surfaces and measure layout independently from the intentional scale.
 * @param {string} zone - Loaded chapter map.
 */
export const auditMapMotion = async (zone) => {
  const dialog = document.querySelector('#atlas-modal');
  const panel = dialog.querySelector('.atlas-modal-inner');
  const initialY = scrollY;
  const sample = async (opening) => {
    let previous = opening ? 0 : 1;
    let animated = false;
    let moved = false;
    const start = performance.now();
    const box = [panel.offsetTop, panel.offsetLeft, panel.offsetWidth, panel.offsetHeight];
    while (dialog.open) {
      const style = getComputedStyle(panel);
      const alpha = Number(style.opacity);
      if (style.transform !== 'none' && alpha > 0 && alpha < 1) moved = true;
      const glass = Number(getComputedStyle(dialog, '::backdrop').opacity);
      const current = [panel.offsetTop, panel.offsetLeft, panel.offsetWidth, panel.offsetHeight];
      if (current.some((value, index) => value !== box[index]) || panel.style.viewTransitionName) {
        throw new Error('Map layout moved during transition');
      }
      if (alpha > glass + 0.04 || (opening ? alpha < previous : alpha > previous)) {
        throw new Error('Map or backdrop flashed during transition');
      }
      if (alpha > 0 && alpha < 1) animated = true;
      if (opening && alpha === 1 && !panel.getAnimations().length) break;
      if (performance.now() - start > 2000) throw new Error('Dialog transition stalled');
      previous = alpha;
      await new Promise(requestAnimationFrame);
    }
    if ((!animated || !moved) && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
      throw new Error('Map skipped its transition');
    }
  };
  window.openAtlasZoomByZid(zone, 1);
  await sample(true);
  dialog.querySelector('.atlas-modal-close').click();
  await sample(false);
  if (scrollY !== initialY) throw new Error('Map changed guide position');
};

// Poll from before the click so even a single frame of estimated content fails.
/** @param {{from:string, to:string}} route - Chapters on either side of a seek. */
export const auditTrackLanding = ({ from, to }) => {
  const hit = document.elementFromPoint(innerWidth / 2, innerHeight * 0.39);
  const state = document.body.dataset;
  if (!state.arrivedAt && hit?.closest(`#${from}`)) {
    return false;
  }
  const block = hit?.closest(`#${to} .vblock[data-vb-mounted="1"]`);
  if (!(block instanceof HTMLElement)) {
    throw new Error('Journey click exposed an intermediate chapter or placeholder');
  }
  const top = block.getBoundingClientRect().top;
  if (!state.arrivedAt) {
    state.arrivedAt = String(performance.now());
    state.landingBlock = block.dataset.vb;
    state.landingTop = String(top);
  }
  if (state.landingBlock !== block.dataset.vb || Math.abs(top - Number(state.landingTop)) > 1) {
    throw new Error('Journey destination shifted after first paint');
  }
  if (performance.now() - Number(state.arrivedAt) <= 800) return false;
  delete state.arrivedAt;
  delete state.landingBlock;
  delete state.landingTop;
  return true;
};

/** @param {string} view - Destination reached through the header. */
export const auditPageSwitch = async (view) => {
  const home = view === 'guide';
  const button = home ? '#tb-guide-tab' : '#tb-patch-btn';
  const targets = home
    ? ['.cover', '.diff-card']
    : ['.patch-top-hdr', '.pform-choice', '.patch-pipeline-note', '.patch-card:nth-child(2)'];
  const root = document.querySelector(`#view-${view}`);
  document.querySelector(home ? '.topbar-brand' : button).click();
  const start = performance.now();
  let initial;
  do {
    await new Promise(requestAnimationFrame);
    if (
      root.hidden ||
      getComputedStyle(root).opacity !== '1' ||
      scrollY !== 0 ||
      !document.querySelector(`${button}.active`)
    ) {
      throw new Error(`Incorrect first frame for ${view}`);
    }
    if (home && !document.querySelector('.j-step.current[data-sec="view-guide"]')) {
      throw new Error('The cover retained the previous chapter');
    }
    if (!home && root.querySelector('.patch-skel') && !initial && performance.now() - start < 3000) continue;
    const positions = targets.map((selector) => {
      const element = root.querySelector(selector);
      if (!element?.getClientRects().length || getComputedStyle(element).opacity !== '1') {
        throw new Error(`${selector} disappeared or faded on arrival`);
      }
      return element.getBoundingClientRect().top;
    });
    initial ??= { positions, time: performance.now() };
    if (positions.some((top, index) => Math.abs(initial.positions[index] - top) > 1)) {
      throw new Error(`${view} shifted from ${initial.positions} to ${positions}`);
    }
  } while (!initial || performance.now() - initial.time < 400);
};

// Check both sides of the title swap. Checking only the compact title misses
// the first stretch of scrolling where the colored bar is already pinned.
export const auditColoredHeader = async (header) => {
  const card = header.parentElement;
  const dock = document.querySelector('#site-header');
  const opaque = matchMedia('(prefers-reduced-transparency: reduce), (forced-colors: active)').matches;
  const height = header.getBoundingClientRect().height;
  // Release the deep-link position lock just as a reader starting to scroll would.
  dispatchEvent(new WheelEvent('wheel', { deltaY: 10 }));
  for (const offset of [10, 220, 10, -60]) {
    const delta = () => card.getBoundingClientRect().top - dock.getBoundingClientRect().bottom + offset;
    const deadline = performance.now() + 2000;
    const pinned = offset > 0;
    let settled = false;
    do {
      if (Math.abs(delta()) > 1) scrollBy({ top: delta(), behavior: 'instant' });
      await new Promise(requestAnimationFrame);
      const style = getComputedStyle(header);
      settled =
        Math.abs(delta()) <= 1 &&
        header.classList.contains('is-stuck') === pinned &&
        header.classList.contains('show-sticky-title') === (offset === 220) &&
        style.backdropFilter.includes('blur(') === (pinned && !opaque) &&
        header.getBoundingClientRect().height === height;
    } while (!settled && performance.now() < deadline);
    if (!settled) throw new Error(`Colored sticky header failed at offset ${offset}`);
    const title = header.querySelector('.stk-ttl');
    const kicker = header.querySelector('.stk-kicker');
    const compact = offset === 220;
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
    for (;;) {
      const incoming = getComputedStyle(title);
      const outgoing = getComputedStyle(kicker);
      const opacity = Number(incoming.opacity);
      const travel = Number.parseFloat(incoming.translate.split(' ')[1] ?? '0');
      if (Math.abs(opacity + Number(outgoing.opacity) - 1) > 0.02 || Math.abs(travel) > 5) {
        throw new Error('Sticky title left the crossfade area');
      }
      if (opacity === Number(compact)) break;
      if (reduced || performance.now() > deadline) throw new Error('Sticky title did not settle');
      await new Promise(requestAnimationFrame);
    }
  }
};

/** @param {Element} button - Inline atlas layer control. */
export const auditMapHeader = async (button) => {
  const header = button.closest('.route-spread').querySelector('.rs-hdr');
  const dock = document.querySelector('#site-header');
  const center = () => {
    const box = button.getBoundingClientRect();
    return [box.left + box.width / 2, box.top + box.height / 2];
  };
  const place = async (offset) => {
    // A chapter can finish mounting above the map while the first scroll settles.
    const delta = () => center()[1] - dock.getBoundingClientRect().bottom - offset;
    const deadline = performance.now() + 1500;
    do {
      scrollBy({ top: delta(), behavior: 'instant' });
      await new Promise(requestAnimationFrame);
      await new Promise(requestAnimationFrame);
    } while (Math.abs(delta()) > 1 && performance.now() < deadline);
    const [x, y] = center();
    return document.elementFromPoint(x, y);
  };
  const height = header.getBoundingClientRect().height;
  if (!button.contains(await place(height + 32))) throw new Error('Map layers control is obstructed');
  if (!header.contains(await place(height / 2))) throw new Error('Map layers control overlaps the sticky route header');
  const opaque = matchMedia('(prefers-reduced-transparency: reduce), (forced-colors: active)').matches;
  const deadline = performance.now() + 1000;
  while (!header.classList.contains('is-stuck') && performance.now() < deadline) {
    await new Promise(requestAnimationFrame);
  }
  const style = getComputedStyle(header);
  if (!header.classList.contains('is-stuck') || style.backdropFilter.includes('blur(') === opaque) {
    throw new Error('Sticky route header has the wrong backdrop for the current transparency preference');
  }
};

// Sample the first painted frame too. A settled screenshot misses a covered legend
// or a half-loaded drawer during the entrance transition.
export const auditWorldMapEntrance = async () => {
  window.openWorldMapModal('unova');
  const start = performance.now();
  let visible = false;
  do {
    await new Promise(requestAnimationFrame);
    const modal = document.querySelector('.wm-modal:not(.wm-page)');
    const body = modal?.querySelector('.wm-body');
    if (!body || !Number(getComputedStyle(modal).opacity) || !Number(getComputedStyle(body).opacity)) {
      if (visible) throw new Error('World map disappeared during entrance');
      continue;
    }
    const art = body.querySelector('img.wm-map-bg');
    const stage = body.querySelector('.wm-stage').getBoundingClientRect();
    const legend = body.querySelector('.wm-stage-foot').getBoundingClientRect();
    const drawer = body.querySelector('.wm-dr-scroll');
    if (!art?.naturalWidth || drawer?.ariaBusy !== 'false' || !body.querySelector('.wm-sel-blink')) {
      throw new Error('World map appeared before the art, selection and location details were ready');
    }
    if (!legend.height || stage.bottom > legend.top + 1) throw new Error('Map artwork overlaps the legend');
    visible = true;
    if (getComputedStyle(modal).opacity === '1' && getComputedStyle(body).opacity === '1') return;
  } while (performance.now() - start < 5000);
  throw new Error('World map entrance did not settle');
};

/**
 * @param {Element} viewport - Inline or zoomed map.
 * @returns {number} Largest distance in CSS pixels from a visible connector endpoint to its marker center.
 */
export function mapConnectorError(viewport) {
  let worst = 0;
  for (const segment of viewport.querySelectorAll('.al-seg')) {
    const pin = viewport.querySelector(`.atlas-pin[data-pi="${segment.getAttribute('data-pi')}"]`);
    const line = segment.querySelector('line.al-fg');
    if (!pin?.getClientRects().length || !line) continue;
    const endpoint = new DOMPoint(line.x2.baseVal.value, line.y2.baseVal.value).matrixTransform(line.getScreenCTM());
    const box = pin.getBoundingClientRect();
    worst = Math.max(worst, Math.hypot(endpoint.x - box.x - box.width / 2, endpoint.y - box.y - box.height / 2));
  }
  return worst;
}
