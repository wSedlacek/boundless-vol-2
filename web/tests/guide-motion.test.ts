import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { utilityList } from './tailwind';
import { motion, motionKeyframes } from '../tailwind/motion.ts';
import { tweenProgress } from '../src/lib/guide-motion';

describe('guide motion system', () => {
  test('ships enter / pop / sheen / compass keyframes and reduced-motion kill switch', () => {
    const names = motionKeyframes.map(([name]) => name);

    expect(names).toContain('@keyframes guide-enter');
    expect(names).not.toContain('@keyframes guide-rise');
    expect(names).toContain('@keyframes guide-pop');
    expect(names).toContain('@keyframes guide-sheen');
    expect(names).toContain('@keyframes guide-confirm');
    expect(names).toContain('@keyframes compass-orbit');
    expect(names).toContain('@keyframes compass-bearing');
    const css = utilityList([...motionKeyframes, ...motion]);

    expect(css).toContain('guide-enter');
    expect(css).toContain('compass-orbit');
    expect(css).toContain('compass-bearing');
    expect(css).toContain('.cover.is-compass-active .cover-compass [data-orbit]');
    expect(css).toContain('.cover.is-compass-active .cover-compass [data-bearing]');
    expect(css).toContain('[animation-play-state:paused]');
    expect(css).toContain('prefers-reduced-motion: reduce');
    expect(css).toContain('animate-none!');
    expect(css).not.toContain('view-transition-name:guide-main');
    expect(css).not.toContain('::view-transition-group(modal-shell)');
    // The live destination owns cross-view motion  -  no CSS enter on profile chrome.
    expect(css).not.toContain('.pf-dash-kpis');
    expect(css).not.toContain('.pf-page-hdr h2');
    // Showing a cached page must not replay entrances on its cards.
    expect(css).not.toContain('.diff-card:nth-child(1)');
    expect(css).toContain('.trm-card');
    expect(css).not.toContain('.dex-grid > :nth-child(-n+18)');
    expect(css).not.toContain('.trm-card, .rt-card');
    expect(css).not.toContain('.vblock');
    // In-modal Pokémon swaps remount .gm-body children  -  rise/enter would flash black.
    expect(css).not.toContain('.guide-modal.is-open .gm-body > :first-child');
    expect(css).not.toContain('.guide-modal.is-open .gm-hdr');
  });

  test('uses compositor-only CSS compass motion and zero-dependency spring without svelte-motion', () => {
    const src = readFileSync(resolve(import.meta.dirname, '../src/lib/guide-motion.ts'), 'utf8');

    expect(src).not.toContain('svelte-motion');
    expect(src).not.toContain("setAttribute('transform'");
    expect(src).toContain('is-compass-active');
    expect(src).toContain('is-compass-paused');
    expect(src).toContain('animateCompass');
    expect(src).toContain('tweenProgress');
    expect(src).toContain('prefersReducedMotion');
    expect(src).not.toContain('revealRoute');
  });

  test('tweenProgress paints target immediately when unchanged or without rAF, and springs smoothly with rAF', () => {
    const sameValues: Array<number> = [];
    const stopSame = tweenProgress(50, 50, (v) => sameValues.push(v));
    stopSame();
    expect(sameValues).toEqual([50]);

    // Simulate a rAF environment to verify spring convergence and cancellation.
    const origRaf = globalThis.requestAnimationFrame;
    const origCancel = globalThis.cancelAnimationFrame;
    let nextId = 1;
    const queue = new Map<number, FrameRequestCallback>();
    globalThis.requestAnimationFrame = (cb: FrameRequestCallback) => {
      const id = nextId++;
      queue.set(id, cb);
      return id;
    };
    globalThis.cancelAnimationFrame = (id: number) => {
      queue.delete(id);
    };

    try {
      const frames: Array<number> = [];
      const stop = tweenProgress(0, 100, (v) => frames.push(v));
      let t = 0;

      for (let i = 0; i < 120 && queue.size > 0; i++) {
        t += 16.67;
        const batch = [...queue.entries()];
        queue.clear();
        for (const [, cb] of batch) {
          cb(t);
        }
      }

      expect(frames.length).toBeGreaterThan(5);
      expect(frames[0]).toBeGreaterThan(0);
      expect(frames[0]).toBeLessThan(100);
      expect(frames.at(-1)).toBe(100);
      expect(queue.size).toBe(0);
      stop();

      // Verify cancellation stops further paints.
      const cancelled: Array<number> = [];
      const stopEarly = tweenProgress(0, 100, (v) => cancelled.push(v));
      expect(queue.size).toBe(1);
      stopEarly();
      expect(queue.size).toBe(0);
      expect(cancelled).toEqual([]);
    } finally {
      globalThis.requestAnimationFrame = origRaf;
      globalThis.cancelAnimationFrame = origCancel;
    }
  });

  test('route content stays in place from its first frame', () => {
    const files = [
      '../src/components/ProfileView.svelte',
      '../src/components/PokedexView.svelte',
      '../src/components/CreditsView.svelte',
      '../src/components/FeaturesView.svelte',
      '../src/components/tool-route.svelte',
    ];

    for (const file of files) {
      const src = readFileSync(resolve(import.meta.dirname, file), 'utf8');

      expect(src).not.toMatch(/revealContent|staggerChildren|playReveal|transition:fly/);
    }
  });

  test('guide cover never opacity-staggers (SSR twin + no CLS on view swaps)', () => {
    const viewSrc = readFileSync(resolve(import.meta.dirname, '../src/components/WalkthroughView.svelte'), 'utf8');
    const coverSrc = readFileSync(resolve(import.meta.dirname, '../src/components/WalkthroughCover.svelte'), 'utf8');
    expect(viewSrc).toContain('<WalkthroughCover />');
    expect(coverSrc).toContain('class="cover"');
    expect(coverSrc).toContain('{@attach animateCompass}');
    expect(coverSrc).toContain('{@html COVER_COMPASS}');
    expect(coverSrc).not.toContain('staggerChildren');
    expect(coverSrc).not.toContain('revealContent');
  });
});
