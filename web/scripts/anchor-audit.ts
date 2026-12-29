import type { Page } from 'playwright-core';

// Install before parsing so a single frame of the cover or a restored scroll
// position cannot disappear before Playwright starts watching the destination.
function watchLanding(): void {
  const w = window as Window & { anchorIssues?: string[] };
  const id = location.hash.slice(1) || location.pathname.split('/').at(-1) || '';
  const issues = new Set<string>();
  let first: { left: number; top: number; time: number } | undefined;
  let preview: DOMRect | undefined;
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
      if (guide?.dataset['milestone'] && guide.dataset['milestone'] !== 'ch-4') {
        issues.add('wrong chapter for Elesa');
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
    '/guide/unwritten/ch-9',
    'reload',
    '/guide/unwritten/ch-4#zone-326',
    '/guide/unwritten/ch-4#boss-elesa',
    'reload',
  ]) {
    // Split both a chapter reload and a cold nested landing before the
    // header initialization script. Neither may paint the default marker.
    if ((path === 'reload' && page.url().endsWith('/ch-9')) || path === '/guide/unwritten/ch-4#boss-elesa') {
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
      if (path !== '/guide/unwritten/ch-9') {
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
