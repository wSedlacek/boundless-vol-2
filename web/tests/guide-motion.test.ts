import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { utilityList } from './tailwind';
import { motion, motionKeyframes } from '../tailwind/motion.mjs';

describe('guide motion system', () => {
  test('ships enter / pop / sheen keyframes and reduced-motion kill switch', () => {
    const names = motionKeyframes.map(([name]) => name);

    expect(names).toContain('@keyframes guide-enter');
    expect(names).not.toContain('@keyframes guide-rise');
    expect(names).toContain('@keyframes guide-pop');
    expect(names).toContain('@keyframes guide-sheen');
    expect(names).toContain('@keyframes guide-confirm');
    const css = utilityList([...motionKeyframes, ...motion]);

    expect(css).toContain('guide-enter');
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

  test('svelte-motion powers decorative and progress animations', () => {
    const src = readFileSync(resolve(import.meta.dirname, '../src/lib/guide-motion.ts'), 'utf8');

    expect(src).toContain("from 'svelte-motion'");
    expect(src).toContain("type: 'spring'");
    expect(src).toContain('animateCompass');
    expect(src).toContain('tweenProgress');
    expect(src).toContain('prefersReducedMotion');
    expect(src).not.toContain('revealRoute');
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
    const src = readFileSync(resolve(import.meta.dirname, '../src/components/WalkthroughView.svelte'), 'utf8');
    expect(src).toContain('class="cover"');
    expect(src).toContain('{@attach animateCompass}');
    expect(src).toContain('{@html COVER_COMPASS}');
    expect(src).not.toContain('staggerChildren');
    expect(src).not.toContain('revealContent');
  });
});
