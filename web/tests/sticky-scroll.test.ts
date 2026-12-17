import { describe, expect, test } from 'bun:test';
import {
  PADDED_SECTION_SEL,
  STICKY_SCROLL_GAP,
  STK_CARD_HDR_SEL,
  computeStickyHeaderOffset,
  getEnclosingStickyBottom,
} from '../src/lib/sticky-scroll';
import type { StickyNodeLike, StickyStyleLike } from '../src/lib/sticky-scroll';

interface FakeEl extends StickyNodeLike {
  matches(selector: string): boolean;
  classes: Set<string>;
  parentElement: FakeEl | null;
  children: Array<FakeEl>;
  height: number;
  style: StickyStyleLike;
}

function makeEl(
  classes: Array<string>,
  opts: { height?: number; position?: string; top?: string; visibility?: string; paddingTop?: string } = {},
  children: Array<FakeEl> = [],
): FakeEl {
  const el: FakeEl = {
    nodeType: 1,
    classes: new Set(classes),
    parentElement: null,
    children,
    height: opts.height ?? 0,
    style: {
      position: opts.position ?? 'static',
      top: opts.top ?? 'auto',
      visibility: opts.visibility ?? 'visible',
      paddingTop: opts.paddingTop ?? '0px',
    },
    getBoundingClientRect: () => ({ height: el.height }),
    matches: (sel: string) =>
      sel.split(',').some((part) => {
        const p = part.trim();

        if (p.includes('>')) {
          const [parentSel = '', childSel = ''] = p.split('>').map((s) => s.trim());

          return (
            !!el.parentElement &&
            el.parentElement.classes.has(parentSel.replace(/^\./, '')) &&
            el.classes.has(childSel.replace(/^\./, ''))
          );
        }

        return el.classes.has(p.replace(/^\./, ''));
      }),
  };

  for (const child of children) {
    child.parentElement = el;
  }

  return el;
}

const readStyle = (node: StickyNodeLike): StickyStyleLike => (node as FakeEl).style;

describe('sticky-scroll anchor offset calculation', () => {
  test('accounts for enclosing sticky .rs-hdr when jumping to an encounter card inside .rs-main-sec', () => {
    const areaHdr = makeEl(['area-hdr'], { height: 24, position: 'static', top: 'auto' });
    const encCard = makeEl(['area-card'], { height: 420 }, [areaHdr]);
    const encGrid = makeEl(['rs-enc-grid'], {}, [encCard]);
    const encWrap = makeEl(['rs-enc-wrap'], {}, [encGrid]);
    const rsHdr = makeEl(['rs-hdr'], { height: 47, position: 'sticky', top: '93px' });
    const mainSec = makeEl(['rs-main-sec'], {}, [rsHdr, encWrap]);
    const spread = makeEl(['route-spread'], {}, [mainSec]);
    const body = makeEl(['body'], {}, [spread]);

    expect(rsHdr.matches(STK_CARD_HDR_SEL)).toBe(true);
    expect(getEnclosingStickyBottom(encCard, readStyle, { body })).toBe(140);
    expect(computeStickyHeaderOffset(94, encCard, readStyle, { body })).toBe(140 + STICKY_SCROLL_GAP);
  });

  test('does NOT add .rs-hdr height when jumping to the .route-spread itself', () => {
    const rsHdr = makeEl(['rs-hdr'], { height: 47, position: 'sticky', top: '93px' });
    const mainSec = makeEl(['rs-main-sec'], {}, [rsHdr]);
    const spread = makeEl(['route-spread'], {}, [mainSec]);
    const body = makeEl(['body'], {}, [spread]);

    expect(getEnclosingStickyBottom(spread, readStyle, { body })).toBe(0);
    expect(computeStickyHeaderOffset(94, spread, readStyle, { body })).toBe(94 + STICKY_SCROLL_GAP);
  });

  test('does NOT add .rs-hdr height for sibling .area-beat-stack cards outside .rs-main-sec', () => {
    const rsHdr = makeEl(['rs-hdr'], { height: 47, position: 'sticky', top: '93px' });
    const mainSec = makeEl(['rs-main-sec'], {}, [rsHdr]);
    const giftCard = makeEl(['gift-page'], { height: 300 });
    const beatStack = makeEl(['area-beat-stack'], {}, [giftCard]);
    const spread = makeEl(['route-spread'], {}, [mainSec, beatStack]);
    const body = makeEl(['body'], {}, [spread]);

    expect(getEnclosingStickyBottom(giftCard, readStyle, { body })).toBe(0);
    expect(computeStickyHeaderOffset(94, giftCard, readStyle, { body })).toBe(94 + STICKY_SCROLL_GAP);
  });

  test('accounts for direct-child .rs-hdr on backtracking .route-spread.bt-card spreads', () => {
    const encCard = makeEl(['area-card'], { height: 320 });
    const encWrap = makeEl(['rs-enc-wrap'], {}, [encCard]);
    const rsHdr = makeEl(['rs-hdr'], { height: 52.4, position: 'sticky', top: '93px' });
    const btSpread = makeEl(['route-spread', 'bt-card'], {}, [rsHdr, encWrap]);
    const body = makeEl(['body'], {}, [btSpread]);

    expect(computeStickyHeaderOffset(94, encCard, readStyle, { body })).toBe(146 + STICKY_SCROLL_GAP);
  });

  test('ignores static .area-hdr inside .rs-enc-wrap and still clears sticky .rs-hdr for deeper targets', () => {
    const innerChip = makeEl(['enc-chip'], { height: 48 });
    const areaHdr = makeEl(['area-hdr'], { height: 30, position: 'static', top: '93px' });
    const encCard = makeEl(['area-card'], {}, [areaHdr, innerChip]);
    const encWrap = makeEl(['rs-enc-wrap'], {}, [encCard]);
    const rsHdr = makeEl(['rs-hdr'], { height: 46, position: 'sticky', top: '93px' });
    const mainSec = makeEl(['rs-main-sec'], {}, [rsHdr, encWrap]);
    const body = makeEl(['body'], {}, [mainSec]);

    expect(computeStickyHeaderOffset(94, innerChip, readStyle, { body })).toBe(139 + STICKY_SCROLL_GAP);
  });

  test('accounts for sticky .area-hdr for a child inside a standalone .area-card, but not for the card itself', () => {
    const innerChip = makeEl(['enc-chip'], { height: 48 });
    const areaHdr = makeEl(['area-hdr'], { height: 38, position: 'sticky', top: '93px' });
    const standaloneCard = makeEl(['area-card'], {}, [areaHdr, innerChip]);
    const body = makeEl(['body'], {}, [standaloneCard]);

    expect(computeStickyHeaderOffset(94, standaloneCard, readStyle, { body })).toBe(94 + STICKY_SCROLL_GAP);
    expect(computeStickyHeaderOffset(94, innerChip, readStyle, { body })).toBe(131 + STICKY_SCROLL_GAP);
  });

  test('ignores hidden or zero-height sticky headers and falls back to topbar + STICKY_SCROLL_GAP', () => {
    const target = makeEl(['rt-card'], { height: 120 });

    const hiddenHdr = makeEl(['rs-hdr'], {
      height: 50,
      position: 'sticky',
      top: '93px',
      visibility: 'hidden',
    });

    const zeroHdr = makeEl(['card-stk-hdr'], { height: 0, position: 'sticky', top: '93px' });
    const mainSec = makeEl(['rs-main-sec'], {}, [hiddenHdr, zeroHdr, target]);
    const body = makeEl(['body'], {}, [mainSec]);

    expect(computeStickyHeaderOffset(94, target, readStyle, { body })).toBe(94 + STICKY_SCROLL_GAP);
    expect(computeStickyHeaderOffset(94, null)).toBe(94 + STICKY_SCROLL_GAP);
  });

  test('absorbs excess section top padding on padded sections so the previous divider stays behind the header', () => {
    const chDesktop = makeEl(['chapter'], { paddingTop: '26px' });
    const chMobile = makeEl(['chapter'], { paddingTop: '18px' });
    const appendix = makeEl(['appendix', 'ref-extra-sec'], { paddingTop: '28px' });
    const tightSection = makeEl(['toc-section'], { paddingTop: '8px' });
    const unstyledSection = makeEl(['handbook']);
    const body = makeEl(['body'], {}, [chDesktop, chMobile, appendix, tightSection, unstyledSection]);

    expect(chDesktop.matches(PADDED_SECTION_SEL)).toBe(true);
    // Content inside chDesktop starts at offset + 26 = 127 + 12 = 139; section top sits 14px behind sticky header
    expect(computeStickyHeaderOffset(127, chDesktop, readStyle, { body })).toBe(127 - (26 - STICKY_SCROLL_GAP));
    // Content inside chMobile starts at offset + 18 = 148 + 12 = 160; section top sits 6px behind sticky header
    expect(computeStickyHeaderOffset(148, chMobile, readStyle, { body })).toBe(148 - (18 - STICKY_SCROLL_GAP));
    // Appendix with 28px padding-top tucks 16px behind sticky header
    expect(computeStickyHeaderOffset(77, appendix, readStyle, { body })).toBe(77 - (28 - STICKY_SCROLL_GAP));
    // Sections with paddingTop <= STICKY_SCROLL_GAP or unset align flush with topbarHeight (never reveal previous border)
    expect(computeStickyHeaderOffset(127, tightSection, readStyle, { body })).toBe(127);
    expect(computeStickyHeaderOffset(127, unstyledSection, readStyle, { body })).toBe(127);
  });
});
