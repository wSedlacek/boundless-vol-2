/**
 * Keep an anchored popover fully on screen.
 *
 * Popovers are placed relative to their trigger (e.g. right-aligned under the Team button). When that
 * would push them past a viewport edge, this nudges them sideways (CSS `translate`, so it composes with
 * entry animations that use `transform`) and caps their height to the space below the anchor.
 *
 * Usage: `<div class="qx-team-pop" use:keepInViewport={[top, right]}>` — pass the anchor values so
 * the popover is re-fitted whenever its anchor moves.
 */
const GUTTER = 8;

export interface KeepInViewportOpts {
  /** Centre the popover horizontally under this element (e.g. the Team button), then clamp */
  centerOn?: string;
  deps?: unknown;
}

export function keepInViewport(node: HTMLElement, opts?: KeepInViewportOpts | unknown) {
  let raf = 0;
  const centerSel = () => (opts && typeof opts === 'object' && 'centerOn' in opts ? (opts as KeepInViewportOpts).centerOn : undefined);

  const fit = () => {
    raf = 0;
    node.style.translate = '';
    const sel = centerSel();
    const anchor = sel ? document.querySelector<HTMLElement>(sel) : null;
    if (anchor && anchor.offsetParent !== null) {
      const ar = anchor.getBoundingClientRect();
      node.style.right = 'auto';
      node.style.left = `${Math.round(ar.left + ar.width / 2 - node.offsetWidth / 2)}px`;
    }
    const r = node.getBoundingClientRect();
    const vw = document.documentElement.clientWidth || window.innerWidth;
    const vh = window.visualViewport?.height ?? window.innerHeight;
    let dx = 0;
    if (r.width + GUTTER * 2 >= vw) dx = GUTTER - r.left;
    else if (r.left < GUTTER) dx = GUTTER - r.left;
    else if (r.right > vw - GUTTER) dx = vw - GUTTER - r.right;
    if (dx) node.style.translate = `${Math.round(dx)}px 0`;
    const room = Math.floor(vh - r.top - GUTTER);
    if (room > 120) {
      node.style.maxHeight = `${room}px`;
      if (getComputedStyle(node).overflowY === 'visible') node.style.overflowY = 'auto';
    }
  };
  const schedule = () => {
    if (!raf) raf = requestAnimationFrame(fit);
  };

  fit();
  window.addEventListener('resize', schedule, { passive: true });
  window.visualViewport?.addEventListener('resize', schedule, { passive: true });
  // Content (party loading in, language switch) can change the width after mount
  const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(schedule) : null;
  ro?.observe(node);

  return {
    update(next?: KeepInViewportOpts | unknown) {
      opts = next;
      schedule();
    },
    destroy() {
      if (raf) cancelAnimationFrame(raf);
      window.removeEventListener('resize', schedule);
      window.visualViewport?.removeEventListener('resize', schedule);
      ro?.disconnect();
    },
  };
}

/**
 * Right offset for a header popover: align with the header's last button (the ⚙ / ☰ menu) so every
 * header popover shares one right edge, instead of hanging off whichever button opened it.
 */
export function headerPopoverRight(triggerRect: DOMRect): number {
  const vw = document.documentElement.clientWidth || window.innerWidth;
  const last = document.getElementById('tb-menu-btn');
  const lr = last && last.offsetParent !== null ? last.getBoundingClientRect() : null;
  const right = lr && lr.right >= triggerRect.right ? lr.right : triggerRect.right;
  return Math.max(GUTTER, Math.round(vw - right));
}
