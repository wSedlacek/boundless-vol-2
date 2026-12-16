import { describe, expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import {
  canModalScrollInDirection,
  type ModalScrollNodeLike,
  type ModalScrollStyleLike,
} from '../src/lib/modal-scroll';

interface FakeScrollEl extends ModalScrollNodeLike {
  classes: Set<string>;
  parentElement: FakeScrollEl | null;
  style: ModalScrollStyleLike;
}

function makeScrollEl(
  classes: string[],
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
  children: FakeScrollEl[] = [],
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
    matches: (sel: string) =>
      sel.split(',').some((part) => el.classes.has(part.trim().replace(/^\./, ''))),
    closest: (sel: string) => {
      let cur: FakeScrollEl | null = el;
      while (cur) {
        if (cur.matches && cur.matches(sel)) return cur;
        cur = cur.parentElement;
      }
      return null;
    },
  };
  for (const child of children) child.parentElement = el;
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

    const atlasSvelte = readFileSync(resolve(import.meta.dir, '../src/components/AtlasModal.svelte'), 'utf8');
    const engineJs = readFileSync(resolve(import.meta.dir, '../src/lib/guide-engine.js'), 'utf8');
    expect(atlasSvelte.indexOf('id="atlas-modal-vars"')).toBeLessThan(atlasSvelte.indexOf('id="atlas-modal-body"'));
    expect(engineJs).toContain('function buildAtlasModalVarsHtml(');
    expect(engineJs).not.toContain('border-radius:8px;border:1px solid #334155');
  });

  test('modal stylesheet enforces overscroll-behavior: none so modal footer never scroll-bounces', () => {
    const css = readFileSync(resolve(import.meta.dir, '../src/styles/03-modals.css'), 'utf8');
    expect(css).toContain('.gm-main { flex: 1 1 auto; min-height: 0; display: flex; flex-direction: column; overflow: hidden; overscroll-behavior: none; }');
    expect(css).toContain('.gm-body { padding: 18px 20px 22px; overflow-y: auto; overflow-x: hidden; overscroll-behavior: none;');
    expect(css).toContain('.gm-foot { display: none; flex-shrink: 0; border-top: 1px solid #cbd5e1; background: #f8fafc; touch-action: none; overscroll-behavior: none; }');
    expect(css).toContain('.guide-modal[data-mtype="dex"] .gm-main { display: block; overflow-y: auto; overflow-x: hidden; overscroll-behavior: none; }');
    expect(css).toContain('.guide-modal[data-mtype="dex"] .gm-foot { touch-action: pan-y; }');
    expect(css).not.toContain('overscroll-behavior: contain');
  });

  test('floating chrome defaults off the bottom edge so iOS Safari keeps a matching URL-bar tint', () => {
    const mobileCss = readFileSync(resolve(import.meta.dir, '../src/styles/08-mobile.css'), 'utf8');
    const baseCss = readFileSync(resolve(import.meta.dir, '../src/styles/01-base-topbar.css'), 'utf8');
    const toastCss = readFileSync(resolve(import.meta.dir, '../src/styles/07-tracker-badges.css'), 'utf8');
    const darkCss = readFileSync(resolve(import.meta.dir, '../src/styles/06-dark.css'), 'utf8');
    const indexHtml = readFileSync(resolve(import.meta.dir, '../index.html'), 'utf8');

    // Touch / unknown pointers: never dock FABs, toasts, or LiveSync to the bottom edge.
    expect(mobileCss).toContain('@media (max-width: 720px), (hover: none) and (pointer: coarse)');
    expect(mobileCss).toContain('.btt-btn { display: none !important; }');
    expect(baseCss).toContain('top: calc(var(--topbar-h, 128px) + 8px); bottom: auto;');
    expect(toastCss).toContain('top: calc(var(--topbar-h, 128px) + 10px); bottom: auto;');
    // Fine-pointer desktops may re-enable bottom docking.
    expect(baseCss).toContain('@media (hover: hover) and (pointer: fine)');
    expect(toastCss).toContain('@media (hover: hover) and (pointer: fine)');

    // Dark canvas == theme-color (#09090b) so a solid Safari bar cannot drift off-canvas.
    expect(darkCss).toContain('--paper: #09090b;');
    expect(darkCss).toContain('html[data-theme="dark"] .page-shell { background: var(--paper);');
    expect(mobileCss).toContain('html[data-theme="dark"] body { background: #09090b; }');
    expect(darkCss).not.toMatch(/--paper:\s*#070709/);
    expect(indexHtml).toContain("mtc.setAttribute('content', (eff === 'dark') ? '#09090b' : '#eae6dc')");
    expect(indexHtml).not.toContain('#070709');
  });
});
