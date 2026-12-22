import { utilityList } from './tailwind';
import cssRules from '../tailwind/modals.ts';
import mobileRules from '../tailwind/mobile.ts';
import baseRules from '../tailwind/base-topbar.ts';
import schoolRules from '../tailwind/school.ts';
import atlasRules from '../tailwind/atlas.ts';

import darkRules from '../tailwind/dark.ts';
import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import {
  canModalScrollInDirection,
  lockBodyScroll,
  unlockBodyScroll,
  isBodyScrollLocked,
} from '../src/lib/modal-scroll';
import type { ModalScrollNodeLike, ModalScrollStyleLike } from '../src/lib/modal-scroll';
import { readGuideEngineSource } from './fixtures';

interface FakeScrollEl extends ModalScrollNodeLike {
  classes: Set<string>;
  parentElement: FakeScrollEl | null;
  style: ModalScrollStyleLike;
}

function makeScrollEl(
  classes: Array<string>,
  opts: {
    scrollTop?: number;
    scrollLeft?: number;
    scrollHeight?: number;
    clientHeight?: number;
    scrollWidth?: number;
    clientWidth?: number;
    overflowY?: string;
    overflowX?: string;
  } = {},
  children: Array<FakeScrollEl> = [],
): FakeScrollEl {
  const el: FakeScrollEl = {
    classes: new Set(classes),
    parentElement: null,
    scrollTop: opts.scrollTop ?? 0,
    scrollLeft: opts.scrollLeft ?? 0,
    scrollHeight: opts.scrollHeight ?? 400,
    clientHeight: opts.clientHeight ?? 400,
    scrollWidth: opts.scrollWidth ?? 360,
    clientWidth: opts.clientWidth ?? 360,
    style: {
      overflowY: opts.overflowY ?? 'visible',
      overflowX: opts.overflowX ?? 'visible',
    },
    matches: (sel: string) => sel.split(',').some((part) => el.classes.has(part.trim().replace(/^\./, ''))),
    closest: (sel: string) => {
      let cur: FakeScrollEl | null = el;

      while (cur) {
        if (cur.matches && cur.matches(sel)) {
          return cur;
        }

        cur = cur.parentElement;
      }

      return null;
    },
  };

  for (const child of children) {
    child.parentElement = el;
  }

  return el;
}

const readStyle = (node: ModalScrollNodeLike): ModalScrollStyleLike => (node as FakeScrollEl).style;

describe('modal-scroll boundary & overscroll guard', () => {
  test('blocks upward drag on mobile dex footer when .gm-main is already at bottom', () => {
    const bpCell = makeScrollEl(['bp-cell']);
    const gmFoot = makeScrollEl(['gm-foot', 'has-foot'], {}, [bpCell]);

    const gmMain = makeScrollEl(
      ['gm-main'],
      { scrollTop: 600, scrollHeight: 1200, clientHeight: 600, overflowY: 'auto', overflowX: 'hidden' },
      [gmFoot],
    );

    const dlg = makeScrollEl(['guide-modal'], {}, [gmMain]);

    // Dragging finger UP (dy < 0) tries to scroll further past footer -> must block bounce
    expect(canModalScrollInDirection(bpCell, dlg, { dx: 0, dy: -8 }, readStyle)).toBe(false);
    // Dragging finger DOWN (dy > 0) scrolls back up toward stats/moves -> must allow
    expect(canModalScrollInDirection(bpCell, dlg, { dx: 0, dy: 8 }, readStyle)).toBe(true);
    // Tiny horizontal landing jitter (dx=1, dy=0) must not prematurely cancel a vertical gesture
    expect(canModalScrollInDirection(bpCell, dlg, { dx: 1, dy: 0 }, readStyle)).toBe(true);
    // Clear horizontal swipe on non-horizontally-scrollable .gm-main is blocked
    expect(canModalScrollInDirection(bpCell, dlg, { dx: 12, dy: 0 }, readStyle)).toBe(false);
  });

  test('blocks downward drag at top boundary of .gm-main', () => {
    const bodyChild = makeScrollEl(['dex-entry-bar']);
    const gmBody = makeScrollEl(['gm-body'], {}, [bodyChild]);

    const gmMain = makeScrollEl(
      ['gm-main'],
      { scrollTop: 0, scrollHeight: 1200, clientHeight: 600, overflowY: 'auto', overflowX: 'hidden' },
      [gmBody],
    );

    const dlg = makeScrollEl(['guide-modal'], {}, [gmMain]);

    expect(canModalScrollInDirection(bodyChild, dlg, { dx: 0, dy: 10 }, readStyle)).toBe(false);
    expect(canModalScrollInDirection(bodyChild, dlg, { dx: 0, dy: -10 }, readStyle)).toBe(true);
  });

  test('chains cleanly from nested .ls-wrap at bottom to parent .gm-main until both reach bottom', () => {
    const row = makeScrollEl(['clk-row']);

    const lsWrap = makeScrollEl(
      ['ls-wrap', 'dex-ls-wrap'],
      { scrollTop: 300, scrollHeight: 690, clientHeight: 390, overflowY: 'auto', overflowX: 'hidden' },
      [row],
    );

    const gmMain = makeScrollEl(
      ['gm-main'],
      { scrollTop: 200, scrollHeight: 1200, clientHeight: 600, overflowY: 'auto', overflowX: 'hidden' },
      [lsWrap],
    );

    const dlg = makeScrollEl(['guide-modal'], {}, [gmMain]);

    // .ls-wrap is at bottom, but .gm-main still has room below -> allow chaining down to footer
    expect(canModalScrollInDirection(row, dlg, { dx: 0, dy: -10 }, readStyle)).toBe(true);

    // Once .gm-main ALSO hits bottom -> block further downward pull
    gmMain.scrollTop = 600;

    expect(canModalScrollInDirection(row, dlg, { dx: 0, dy: -10 }, readStyle)).toBe(false);
  });

  test('blocks both wheel and touchmove on pinned .gm-foot when .gm-main has overflow: hidden', () => {
    const footBtn = makeScrollEl(['gm-walk-btn']);
    const gmFoot = makeScrollEl(['gm-foot', 'has-foot'], {}, [footBtn]);

    const gmMain = makeScrollEl(
      ['gm-main'],
      { scrollTop: 0, scrollHeight: 604, clientHeight: 600, overflowY: 'hidden', overflowX: 'hidden' },
      [gmFoot],
    );

    const dlg = makeScrollEl(['guide-modal'], {}, [gmMain]);

    expect(canModalScrollInDirection(footBtn, dlg, null, readStyle)).toBe(false);
    expect(canModalScrollInDirection(footBtn, dlg, { dx: 0, dy: -6 }, readStyle)).toBe(false);
  });

  test('blocks .gm-hdr drags while preserving horizontal scroll on .dex-form-track', () => {
    const title = makeScrollEl(['gm-title']);
    const pill = makeScrollEl(['dex-form-pill']);

    const formTrack = makeScrollEl(
      ['dex-form-track'],
      { scrollLeft: 40, scrollWidth: 500, clientWidth: 240, overflowY: 'hidden', overflowX: 'auto' },
      [pill],
    );

    const gmHdr = makeScrollEl(['gm-hdr'], {}, [title, formTrack]);
    const dlg = makeScrollEl(['guide-modal'], {}, [gmHdr]);

    expect(canModalScrollInDirection(title, dlg, { dx: 0, dy: -10 }, readStyle)).toBe(false);
    expect(canModalScrollInDirection(pill, dlg, { dx: -10, dy: 0 }, readStyle)).toBe(true);
    expect(canModalScrollInDirection(pill, dlg, { dx: 0, dy: 10 }, readStyle)).toBe(false);

    formTrack.scrollLeft = 260;

    expect(canModalScrollInDirection(pill, dlg, { dx: -10, dy: 0 }, readStyle)).toBe(false);
  });

  test('blocks .atlas-modal-hdr drags while preserving horizontal scroll on .atlas-modal-vars', () => {
    const ttl = makeScrollEl(['atlas-modal-ttl-wrap']);
    const btn = makeScrollEl(['atlas-var-btn']);

    const varsBar = makeScrollEl(
      ['atlas-modal-vars'],
      { scrollLeft: 20, scrollWidth: 420, clientWidth: 280, overflowY: 'hidden', overflowX: 'auto' },
      [btn],
    );

    const hdr = makeScrollEl(['atlas-modal-hdr'], {}, [ttl, varsBar]);
    const dlg = makeScrollEl(['atlas-modal'], {}, [hdr]);

    expect(canModalScrollInDirection(ttl, dlg, { dx: 0, dy: -10 }, readStyle)).toBe(false);
    expect(canModalScrollInDirection(btn, dlg, { dx: -10, dy: 0 }, readStyle)).toBe(true);
    expect(canModalScrollInDirection(btn, dlg, { dx: 0, dy: 10 }, readStyle)).toBe(false);

    varsBar.scrollLeft = 140;

    expect(canModalScrollInDirection(btn, dlg, { dx: -10, dy: 0 }, readStyle)).toBe(false);

    const atlasSvelte = readFileSync(resolve(import.meta.dirname, '../src/components/AtlasModal.svelte'), 'utf8');
    const engineJs = readGuideEngineSource();

    expect(atlasSvelte.indexOf('id="atlas-modal-vars"')).toBeLessThan(atlasSvelte.indexOf('id="atlas-modal-body"'));
    expect(engineJs).toContain('function buildAtlasModalVarsHtml(');
    expect(engineJs).not.toContain('border-radius:8px;border:1px solid #334155');
  });

  test('modal stylesheet enforces overscroll-behavior: none so modal footer never scroll-bounces', () => {
    const css = utilityList(cssRules);

    expect(css).toContain('.gm-main flex-auto min-h-0 flex flex-col overflow-hidden overscroll-none');
    expect(css).toContain('.gm-body [padding:18px_20px_22px] overflow-y-auto overflow-x-hidden overscroll-none');
    expect(css).toContain(
      '.gm-foot hidden shrink-0 [border-top:1px_solid_var(--color-slate-300)] bg-slate-50 touch-none overscroll-none',
    );
    expect(css).toContain(
      '.guide-modal[data-mtype="dex"] .gm-main block overflow-y-auto overflow-x-hidden overscroll-none',
    );
    expect(css).toContain('.guide-modal[data-mtype="dex"] .gm-foot [touch-action:pan-y]');
    expect(css).not.toMatch(/overscroll-behavior: contain|overscroll-contain/);
  });

  test('lockBodyScroll ref-counts and toggles html.modal-open', () => {
    // bun:test has no document  -  assert the shared ref-count; DOM class is browser-only.
    const hasDom = typeof document !== 'undefined' && !!document.documentElement;
    expect(isBodyScrollLocked()).toBe(false);
    lockBodyScroll();
    expect(isBodyScrollLocked()).toBe(true);

    if (hasDom) {
      expect(document.documentElement.classList.contains('modal-open')).toBe(true);
    }

    lockBodyScroll();
    expect(isBodyScrollLocked()).toBe(true);
    unlockBodyScroll(false);
    expect(isBodyScrollLocked()).toBe(true);

    if (hasDom) {
      expect(document.documentElement.classList.contains('modal-open')).toBe(true);
    }

    unlockBodyScroll(false);
    expect(isBodyScrollLocked()).toBe(false);

    if (hasDom) {
      expect(document.documentElement.classList.contains('modal-open')).toBe(false);
    }
  });

  test('base styles lock overflow while html.modal-open is set', () => {
    const baseCss = utilityList(baseRules);
    expect(baseCss).toContain('html.modal-open');
    expect(baseCss).toContain('overflow-hidden');
  });

  test('skip-to-content stays clipped until focus (no amber pill under header)', () => {
    const baseCss = utilityList(baseRules);
    expect(baseCss).toContain('.skip-to-content');
    expect(baseCss).toContain('[clip:rect(0,_0,_0,_0)]');
    expect(baseCss).toContain('.skip-to-content:focus, .skip-to-content:focus-visible');
    const layout = readFileSync(resolve(import.meta.dirname, '../src/routes/layout.svelte'), 'utf8');
    expect(layout).toContain('class="skip-to-content"');
    expect(layout).not.toContain('-translate-y-[200%]');
  });

  test('native dialogs keep edge gutters (never edge-to-edge)', () => {
    const baseCss = utilityList(baseRules);
    // dialog.* must carry padding  -  a bare .atlas-modal p-* loses to dialog p-0.
    expect(baseCss).toContain('dialog.guide-modal, dialog.atlas-modal, dialog.qr-modal');
    expect(baseCss).toContain('env(safe-area-inset-top)');

    const dialogRule = baseCss
      .split('\n')
      .find((line) => line.startsWith('dialog.guide-modal, dialog.atlas-modal, dialog.qr-modal'));

    expect(dialogRule).toBeTruthy();
    expect(dialogRule).not.toMatch(/\bp-0\b/);
    expect(dialogRule).toContain('padding');
  });

  test('desktop interiors share the viewport-sized atlas panel and inset the key sidebar', () => {
    const schoolCss = utilityList(schoolRules);
    const atlasCss = utilityList(atlasRules);
    expect(schoolCss).toContain('.atlas-modal-inner.is-interior');
    expect(schoolCss).toContain('h-[min(78dvh,_100%)]');
    expect(schoolCss).not.toContain('--floor-width');
    expect(schoolCss).toContain('flex-1 min-w-0 w-auto p-4');
    // Bare viewport-fill height is gone; max-h-full is fine as a ceiling.
    expect(schoolCss).not.toMatch(/\.atlas-modal-inner [^\n]*[^-\w]h-full\b/);
    expect(atlasCss).toContain('self-stretch');
    expect(atlasCss).toContain('m-0!');
    expect(atlasCss).toContain('rounded-none!');
  });

  test('floating chrome defaults off the bottom edge so iOS Safari keeps a matching URL-bar tint', () => {
    const mobileCss = utilityList(mobileRules);
    const baseCss = utilityList(baseRules);
    const toast = readFileSync(resolve(import.meta.dirname, '../src/components/Toast.svelte'), 'utf8');
    const darkCss = utilityList(darkRules);
    const bootHead = readFileSync(resolve(import.meta.dirname, '../src/boot/head.ts'), 'utf8');

    // Touch / unknown pointers: never dock FABs, toasts, or LiveSync to the bottom edge.
    expect(mobileCss).toContain('@media (max-width: 760px), (hover: none) and (pointer: coarse)');
    expect(mobileCss).toContain('.btt-btn hidden!');
    expect(baseCss).toContain('top-[calc(var(--topbar-h,_128px)_+_8px)] bottom-auto');
    expect(toast).toContain('calc(var(--topbar-h, 128px) + var(--toast-gap, 10px))');
    expect(toast).toContain("desktop.current ? 'bottom-center' : 'top-center'");
    // Fine-pointer desktops may re-enable bottom docking.
    expect(baseCss).toContain('@media (hover: hover) and (pointer: fine)');
    expect(toast).toContain('(hover: hover) and (pointer: fine)');

    // Desktop gutters keep the same black backing through boot and scrolling.
    expect(bootHead).toContain("style.backgroundColor = theme === 'dark' ? '#000' : '#eae6dc'");
    expect(darkCss).toContain('[--page-bg:#050507]');
    expect(mobileCss).toContain('[--page-bg:#09090b]');
    // Dark canvas == theme-color (#09090b) so a solid Safari bar cannot drift off-canvas.
    expect(darkCss).toContain('[--paper:#09090b]');
    expect(darkCss).toContain('html[data-theme="dark"] .page-shell bg-background');
    expect(mobileCss).toContain('html[data-theme="dark"] body bg-zinc-950');
    expect(darkCss).not.toMatch(/--paper:#070709/);
    expect(bootHead).toContain("setAttribute('content', theme === 'dark' ? '#09090b' : '#eae6dc')");
    expect(bootHead).not.toContain('#070709');
  });
});
