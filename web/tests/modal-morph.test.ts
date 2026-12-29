import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { utilityList } from './tailwind';
import { motion as motionRules } from '../tailwind/motion.ts';
import { dismissDialog, presentDialog } from '../src/lib/native-dialog';
import { readGuideEngineSource } from './fixtures';

describe('shared dialog motion', () => {
  test('dialogs paint immediately and only animate on dismissal', () => {
    const css = utilityList(motionRules);
    expect(css).not.toContain('modal-panel-in');
    expect(css).not.toContain('modal-backdrop-in');
    expect(css).not.toContain('dialog-panel-in');
    expect(css).toContain('body:has(#guide-modal[open][data-present]) :is(.us-backdrop,.us-modal)[data-state=closed]');
    expect(css).toContain('dialog[open]:not([data-present])::backdrop');
    expect(css).toContain('dialog[open]:not([data-present]) > :is(.atlas-modal-inner,.gm-shell,.qr-modal-card)');
    expect(css).toContain('modal-backdrop-out');
    expect(css).toContain('dialog-panel-out');
    expect(css).not.toContain('.atlas-modal-inner,.gm-shell,.qr-modal-card) transition-none');
    expect(css).not.toContain('view-transition-group(modal-shell)');
  });

  test('native and Bits UI dialogs use the shared motion rules', () => {
    const engine = readGuideEngineSource();
    expect(engine).toContain('presentDialog(gm)');
    expect(engine).toContain('dismissDialog(modal');
    const wm = readFileSync(resolve(import.meta.dirname, '../src/components/WorldMapModal.svelte'), 'utf8');
    expect(wm).not.toContain('morphModalOpen');
    expect(wm).not.toContain('morphModalClose');
    expect(wm).toContain('Dialog.Root');
    expect(wm).toContain('frameClass="wm-backdrop"');
    // Always mounted so bits-ui can run data-closed exit animations.
    expect(wm).not.toContain('{:else if open}');

    const us = readFileSync(resolve(import.meta.dirname, '../src/components/UniversalSearchModal.svelte'), 'utf8');

    expect(us).not.toContain('morphModalOpen');
    expect(us).not.toContain('morphModalClose');
    expect(us).toContain('Dialog.Root');
    expect(us).toContain('frameClass="us-backdrop"');

    const dialog = readFileSync(
      resolve(import.meta.dirname, '../src/lib/components/ui/dialog/dialog-content.svelte'),
      'utf8',
    );

    expect(dialog).toContain('dialog-panel');
    expect(dialog).toContain('DialogOverlay');

    const popover = readFileSync(
      resolve(import.meta.dirname, '../src/lib/components/ui/popover/popover-content.svelte'),
      'utf8',
    );

    expect(popover).toContain('floating-panel');
    expect(utilityList(motionRules)).toContain('[data-ending-style]');
  });

  test('Escape follows the same exit as backdrop dismissal', () => {
    const shell = readFileSync(resolve(import.meta.dirname, '../src/lib/components/layout/DialogShell.svelte'), 'utf8');
    expect(shell).toMatch(/oncancel=[^>]*>\s*\{\s*event.preventDefault\(\);\s*onDismiss\(\);/);
    expect(shell).toMatch(/event.target === event.currentTarget\)\s*\{\s*onDismiss\(\);/);
    for (const [component, handler] of [
      ['GuideModal', 'closeGuideModal'],
      ['AtlasModal', 'closeAtlasZoom'],
    ] as const) {
      const viewer = readFileSync(resolve(import.meta.dirname, `../src/components/${component}.svelte`), 'utf8');
      expect(viewer).toMatch(/<DialogShell\s+onDismiss=\{dismiss\}/);
      expect(viewer).toContain('onclick={dismiss}');
      expect(viewer).toContain(`.${handler}?.()`);
    }
  });

  test('reopening invalidates pending cleanup and duplicate dismissals finish once', async () => {
    const completed = Promise.withResolvers<void>();
    const dialog = {
      getAnimations: () => [{ transitionProperty: 'opacity', finished: completed.promise }],
      querySelector: () => null,
      removeAttribute: () => undefined,
      hasAttribute: () => true,
    };
    let count = 0;
    const finish = () => {
      count += 1;
    };
    dismissDialog(dialog, finish);
    presentDialog(dialog);
    completed.resolve();
    await new Promise<void>((resolve) => {
      queueMicrotask(resolve);
    });
    await new Promise<void>((resolve) => {
      queueMicrotask(resolve);
    });
    expect(count).toBe(0);
    dismissDialog(dialog, finish);
    dismissDialog(dialog, finish);
    await new Promise<void>((resolve) => {
      queueMicrotask(resolve);
    });
    await new Promise<void>((resolve) => {
      queueMicrotask(resolve);
    });
    expect(count).toBe(1);
  });

  test('a navigation can finish immediately without the old exit running twice', async () => {
    const completed = Promise.withResolvers<void>();
    const dialog = {
      getAnimations: () => [{ transitionProperty: 'scale', finished: completed.promise }],
      querySelector: () => null,
      removeAttribute: () => undefined,
    };
    let count = 0;
    const finish = () => {
      count += 1;
    };
    dismissDialog(dialog, finish);
    dismissDialog(dialog, finish, true);
    expect(count).toBe(1);
    completed.resolve();
    await new Promise<void>((resolve) => {
      queueMicrotask(resolve);
    });
    await new Promise<void>((resolve) => {
      queueMicrotask(resolve);
    });
    expect(count).toBe(1);
  });

  test('reduced motion finishes immediately without waiting for unrelated animations', () => {
    const dialog = {
      getAnimations: () => [{ transitionProperty: 'color', finished: new Promise(() => {}) }],
      querySelector: () => null,
      removeAttribute: () => undefined,
    };
    let closed = false;
    dismissDialog(dialog, () => {
      closed = true;
    });
    expect(closed).toBe(true);
  });
});
