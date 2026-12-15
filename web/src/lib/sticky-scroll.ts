export const STK_CARD_HDR_SEL =
  '.card-stk-hdr, .route-spread > .rs-hdr, .rs-main-sec > .rs-hdr, .area-card > .area-hdr, .gym-lead-card > .gym-lead-hdr, .ctl-card > .ctl-card-hdr, .opt-panel > .opt-panel-hdr, .toc-panel > .toc-panel-hdr, .map-card > .map-hdr, .sidebar-box > .sb-title, .ts-card > .ts-hdr, .grotto-card > .gr-hdr, .tr-card > .tr-hdr, .wr-card > .wr-hdr, .cp-box > .cp-hdr, .wt-secrets > .wt-sec-hdr, .sc-card > .sc-hdr, .pf-card > .pf-card-hdr, .ref-parity-card > .rp-hdr';

export interface StickyNodeLike {
  nodeType?: number;
  parentElement: StickyNodeLike | null;
  children: ArrayLike<StickyNodeLike>;
  matches?: (selector: string) => boolean;
  getBoundingClientRect: () => { height: number };
}

export interface StickyStyleLike {
  position: string;
  visibility?: string;
  top: string;
}

export interface StickyStopRoots {
  body?: StickyNodeLike | null;
  documentElement?: StickyNodeLike | null;
}

export function getEnclosingStickyBottom(
  el: StickyNodeLike | null | undefined,
  getStyle: (node: StickyNodeLike) => StickyStyleLike = (n) =>
    getComputedStyle(n as unknown as Element),
  stopAt?: StickyStopRoots,
): number {
  if (!el || el.nodeType !== 1) return 0;
  const body = stopAt
    ? stopAt.body
    : typeof document !== 'undefined'
      ? (document.body as unknown as StickyNodeLike)
      : null;
  const docEl = stopAt
    ? stopAt.documentElement
    : typeof document !== 'undefined'
      ? (document.documentElement as unknown as StickyNodeLike)
      : null;

  let maxBottom = 0;
  let cur: StickyNodeLike = el;
  let anc = cur.parentElement;
  while (anc && anc !== body && anc !== docEl) {
    const kids = anc.children;
    for (let i = 0; i < kids.length; i++) {
      const ch = kids[i];
      if (ch === cur) break;
      if (!ch.matches || !ch.matches(STK_CARD_HDR_SEL)) continue;
      const cs = getStyle(ch);
      if (cs.position !== 'sticky' || cs.visibility === 'hidden') continue;
      const topVal = parseFloat(cs.top);
      if (!Number.isFinite(topVal)) continue;
      const h = ch.getBoundingClientRect().height;
      if (h <= 0) continue;
      const bottomWhenStuck = topVal + h;
      if (bottomWhenStuck > maxBottom) maxBottom = bottomWhenStuck;
    }
    cur = anc;
    anc = cur.parentElement;
  }
  return maxBottom;
}

export function computeStickyHeaderOffset(
  topbarHeight: number,
  el?: StickyNodeLike | null,
  getStyle?: (node: StickyNodeLike) => StickyStyleLike,
  stopAt?: StickyStopRoots,
): number {
  const base = topbarHeight + 28;
  if (!el) return base;
  const stkBottom = getEnclosingStickyBottom(el, getStyle, stopAt);
  if (stkBottom > 0) {
    return Math.max(base, Math.ceil(stkBottom) + 28);
  }
  return base;
}
