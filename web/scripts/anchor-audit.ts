import type { Page } from 'playwright-core';

// Install before parsing so a single frame of the cover or a restored scroll
// position cannot disappear before Playwright starts watching the destination.
function watchLanding(): void {
  const w = window as Window & { anchorIssues?: string[] };
  const id = location.hash.slice(1) || location.pathname.split('/').at(-1) || '';
  const issues = new Set<string>();
  let first: { left: number; top: number; time: number } | undefined;
  let preview: DOMRect | undefined;
  let markerX: number | undefined;
  const navEntry = performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming | undefined;
  const reload = navEntry?.type === 'reload';
  let initialFill: number | undefined;
  const sample = () => {
    const guide = document.getElementById('view-guide');
    const header = document.getElementById('site-header');
    const loading = document.getElementById('chapter-loading')?.offsetHeight;
    if (header && id === 'boss-elesa') {
      // A late observer callback can inflate a slot before the first visible
      // frame. Check reserved heights even when the final scroll masks it.
      for (const slot of document.querySelectorAll<HTMLElement>('#ch-4 .vblock[data-vb-skel="1"]')) {
        const reserved = Number.parseFloat(slot.style.minHeight);
        if (reserved > 0 && Math.abs(slot.getBoundingClientRect().height - reserved) > 1) {
          issues.add('skeleton resized block ' + (slot.dataset['vb'] ?? ''));
        }
      }
      const step = header.querySelector<HTMLElement>('.j-step.current');
      if (step?.dataset['sec'] !== 'ch-4') {
        issues.add('wrong chapter for Elesa');
      }
      const x = step?.querySelector('.j-dot')?.getBoundingClientRect().left;
      if (x !== undefined) {
        markerX ??= x;
        if (Math.abs(markerX - x) > 1) {
          issues.add('journey marker moved');
        }
      }
      const line = header.querySelector('#journey-fill');
      if (line && getComputedStyle(line).visibility === 'visible') {
        const fill = line.getBoundingClientRect().width;
        initialFill ??= fill;
        if (Math.abs(initialFill - fill) > 1) {
          issues.add('journey fill moved');
        }
      } else if (reload || !loading) {
        issues.add('missing journey fill');
      }
    }
    if (loading && header && id === 'ch-9') {
      const banner = document.querySelector('#chapter-loading .ch-banner');
      if (!banner) {
        issues.add('generic placeholder shown for chapter');
      } else {
        preview ??= banner.getBoundingClientRect();
      }
    }
    if (loading && document.querySelector('.footer')?.checkVisibility({ visibilityProperty: true })) {
      issues.add('footer exposed during loading');
    }
    if (guide && header && getComputedStyle(guide).visibility === 'visible') {
      const target = document.getElementById(id);
      if (!target || target.closest('.lazy-sec') || loading) {
        issues.add('guide revealed before target was ready');
      } else {
        // Chapter sections own top padding. Compare their visible heading.
        const content = target.matches('section.chapter') ? target.firstElementChild : target;
        if (!content) {
          issues.add('missing chapter heading');
        } else {
          const box = content.getBoundingClientRect();
          if (
            preview &&
            (Math.abs(box.top - preview.top) > 1 ||
              Math.abs(box.left - preview.left) > 1 ||
              Math.abs(box.height - preview.height) > 1)
          ) {
            issues.add(
              'chapter preview did not match landing ' +
                [preview.left, preview.top, preview.height].join(',') +
                ' → ' +
                [box.left, box.top, box.height].join(','),
            );
          }
          if (!first && preview && [...content.querySelectorAll('img')].some((img) => !img.complete)) {
            issues.add('chapter portraits still loading at reveal');
          }
          const offset = box.top - header.getBoundingClientRect().bottom;
          if (offset < -1 || offset > 48) {
            issues.add('incorrect header clearance ' + offset);
          }
          first ??= { left: box.left, top: box.top, time: performance.now() };
          if (Math.abs(first.top - box.top) > 1 / 64 || Math.abs(first.left - box.left) > 1 / 64) {
            issues.add(
              'landing moved from ' + [first.left, first.top].join(',') + ' to ' + [box.left, box.top].join(','),
            );
          }
        }
      }
    }
    if (first && performance.now() - first.time >= 800) {
      w.anchorIssues = [...issues];
    } else {
      requestAnimationFrame(sample);
    }
  };
  requestAnimationFrame(sample);
}

export async function auditAnchors(page: Page): Promise<void> {
  await auditJourneyJump(page);
  await page.goto('about:blank');
  await page.addInitScript(watchLanding);
  // Exceed the old 1.5s and 1.8s forced reveals. Reload the same URL with a
  // real scroll history entry, then land inside a virtualized route block.
  await page.route(
    /\/chunks\/ch-9\.[^.]+\.json$/,
    async (route) => {
      await new Promise<void>((resolve) => {
        setTimeout(resolve, 1900);
      });
      await route.continue();
    },
    { times: 1 },
  );
  for (const path of [
    '/guide/vol2/ch-9',
    'reload',
    '/guide/vol2/ch-4#zone-326',
    '/guide/vol2/ch-4#boss-elesa',
    'reload',
  ]) {
    // Split both a chapter reload and a cold nested landing before the
    // header initialization script. Neither may paint the default marker.
    if ((path === 'reload' && page.url().endsWith('/ch-9')) || path === '/guide/vol2/ch-4#boss-elesa') {
      await page.setExtraHTTPHeaders({ 'x-audit-split-header': '1' });
      try {
        if (path === 'reload') {
          await page.reload();
        } else {
          await page.goto('about:blank');
          await page.goto(path);
        }
      } finally {
        await page.setExtraHTTPHeaders({});
      }
    } else if (path === 'reload') {
      await page.reload();
    } else {
      if (path !== '/guide/vol2/ch-9') {
        await page.goto('about:blank');
      }
      await page.goto(path);
    }
    await page.waitForFunction(
      () => Array.isArray((window as Window & { anchorIssues?: string[] }).anchorIssues),
      null,
      { timeout: 15_000 },
    );
    const issues = await page.evaluate(() => (window as Window & { anchorIssues?: string[] }).anchorIssues ?? []);
    if (issues.length) {
      throw new Error((page.viewportSize()?.width ?? 0) + 'px ' + path + ' ' + issues.join(', '));
    }
  }
}

// Sample both sides of the jump, including the frames while a distant chapter
// is being prepared. A settled screenshot misses stale dots and premature fills.
async function auditJourneyJump(page: Page): Promise<void> {
  await page.goto('/');
  await page.waitForFunction(
    () => typeof (window as Window & { _refreshJourneyBar?: unknown })._refreshJourneyBar === 'function',
  );
  const issues = await page.evaluate(async () => {
    const errors = new Set<string>();
    const fill = document.querySelector('#journey-fill');
    const intro = document.querySelector<HTMLElement>('.j-step[data-sec="view-guide"]');
    const chapter = document.querySelector<HTMLElement>('.j-step[data-sec="ch-9"]');
    const journeyInner = document.querySelector('.journey-inner');
    if (!fill || !intro || !chapter || !journeyInner) {
      throw new Error('Missing journey bar elements');
    }
    for (const target of [chapter, intro]) {
      target.click();
      const deadline = performance.now() + 10_000;
      while (true) {
        await new Promise<number>(requestAnimationFrame);
        // Chapters are separate routes, so the landed page decides the milestone.
        // The clicked milestone may light up while the next page is still loading.
        const current = document.querySelector('.j-step.current');
        const expected = location.pathname.endsWith('/ch-9') ? chapter : intro;
        if (current !== expected && current !== target) {
          errors.add('wrong milestone at ' + location.pathname);
        }
        const dotEl = (current === target ? target : expected).querySelector('.j-dot');
        if (!dotEl) {
          throw new Error('Missing journey dot');
        }
        const dot = dotEl.getBoundingClientRect();
        if (Math.abs(fill.getBoundingClientRect().right - dot.left - dot.width / 2) > 1) {
          errors.add('fill out of sync at ' + location.pathname);
        }
        if (
          journeyInner.getAnimations({ subtree: true }).some((a) => {
            if (!('transitionProperty' in a)) {
              return false;
            }
            const effect = a.effect as KeyframeEffect | null;
            const effectTarget = effect?.target;
            return Boolean(effectTarget && 'matches' in effectTarget && effectTarget.matches('.j-dot'));
          })
        ) {
          errors.add('dot still transitioning after jump');
        }
        if (target === expected && current === target) {
          break;
        }
        if (performance.now() > deadline) {
          throw new Error('journey jump timed out');
        }
      }
    }
    return [...errors];
  });
  if (issues.length) {
    throw new Error((page.viewportSize()?.width ?? 0) + 'px ' + issues.join(', '));
  }
}
