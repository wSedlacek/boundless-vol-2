import { describe, expect, test } from 'bun:test';
import {
  STK_CARD_HDR_SEL,
  computeStickyHeaderOffset,
  getEnclosingStickyBottom,
  type StickyNodeLike,
  type StickyStyleLike,
} from '../src/lib/sticky-scroll';

interface FakeEl extends StickyNodeLike {
  classes: Set<string>;
  parentElement: FakeEl | null;
  children: FakeEl[];
  height: number;
  style: StickyStyleLike;
}

function makeEl(
  classes: string[],
  opts: { height?: number; position?: string; top?: string; visibility?: string } = {},
  children: FakeEl[] = [],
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
    },
    getBoundingClientRect: () => ({ height: el.height }),
    matches: (sel: string) => {
      return sel.split(',').some((part) => {
        const p = part.trim();
        if (p.includes('>')) {
          const [parentSel, childSel] = p.split('>').map((s) => s.trim());
          return (
            !!el.parentElement &&
            el.parentElement.classes.has(parentSel.replace(/^\./, '')) &&
            el.classes.has(childSel.replace(/^\./, ''))
          );
        }
        return el.classes.has(p.replace(/^\./, ''));
      });
    },
  };
  for (const child of children) child.parentElement = el;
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

    expect(rsHdr.matches!(STK_CARD_HDR_SEL)).toBe(true);
    expect(getEnclosingStickyBottom(encCard, readStyle, { body })).toBe(140);
    expect(computeStickyHeaderOffset(94, encCard, readStyle, { body })).toBe(168);
  });

  test('does NOT add .rs-hdr height when jumping to the .route-spread itself', () => {
    const rsHdr = makeEl(['rs-hdr'], { height: 47, position: 'sticky', top: '93px' });
    const mainSec = makeEl(['rs-main-sec'], {}, [rsHdr]);
    const spread = makeEl(['route-spread'], {}, [mainSec]);
    const body = makeEl(['body'], {}, [spread]);

    expect(getEnclosingStickyBottom(spread, readStyle, { body })).toBe(0);
    expect(computeStickyHeaderOffset(94, spread, readStyle, { body })).toBe(122);
  });

  test('does NOT add .rs-hdr height for sibling .area-beat-stack cards outside .rs-main-sec', () => {
    const rsHdr = makeEl(['rs-hdr'], { height: 47, position: 'sticky', top: '93px' });
    const mainSec = makeEl(['rs-main-sec'], {}, [rsHdr]);
    const giftCard = makeEl(['gift-page'], { height: 300 });
    const beatStack = makeEl(['area-beat-stack'], {}, [giftCard]);
    const spread = makeEl(['route-spread'], {}, [mainSec, beatStack]);
    const body = makeEl(['body'], {}, [spread]);

    expect(getEnclosingStickyBottom(giftCard, readStyle, { body })).toBe(0);
    expect(computeStickyHeaderOffset(94, giftCard, readStyle, { body })).toBe(122);
  });

  test('accounts for direct-child .rs-hdr on backtracking .route-spread.bt-card spreads', () => {
    const encCard = makeEl(['area-card'], { height: 320 });
    const encWrap = makeEl(['rs-enc-wrap'], {}, [encCard]);
    const rsHdr = makeEl(['rs-hdr'], { height: 52.4, position: 'sticky', top: '93px' });
    const btSpread = makeEl(['route-spread', 'bt-card'], {}, [rsHdr, encWrap]);
    const body = makeEl(['body'], {}, [btSpread]);

    expect(computeStickyHeaderOffset(94, encCard, readStyle, { body })).toBe(174);
  });

  test('ignores static .area-hdr inside .rs-enc-wrap and still clears sticky .rs-hdr for deeper targets', () => {
    const innerChip = makeEl(['enc-chip'], { height: 48 });
    const areaHdr = makeEl(['area-hdr'], { height: 30, position: 'static', top: '93px' });
    const encCard = makeEl(['area-card'], {}, [areaHdr, innerChip]);
    const encWrap = makeEl(['rs-enc-wrap'], {}, [encCard]);
    const rsHdr = makeEl(['rs-hdr'], { height: 46, position: 'sticky', top: '93px' });
    const mainSec = makeEl(['rs-main-sec'], {}, [rsHdr, encWrap]);
    const body = makeEl(['body'], {}, [mainSec]);

    expect(computeStickyHeaderOffset(94, innerChip, readStyle, { body })).toBe(167);
  });

  test('accounts for sticky .area-hdr for a child inside a standalone .area-card, but not for the card itself', () => {
    const innerChip = makeEl(['enc-chip'], { height: 48 });
    const areaHdr = makeEl(['area-hdr'], { height: 38, position: 'sticky', top: '93px' });
    const standaloneCard = makeEl(['area-card'], {}, [areaHdr, innerChip]);
    const body = makeEl(['body'], {}, [standaloneCard]);

    expect(computeStickyHeaderOffset(94, standaloneCard, readStyle, { body })).toBe(122);
    expect(computeStickyHeaderOffset(94, innerChip, readStyle, { body })).toBe(159);
  });

  test('ignores hidden or zero-height sticky headers and falls back to topbar + 28', () => {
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

    expect(computeStickyHeaderOffset(94, target, readStyle, { body })).toBe(122);
    expect(computeStickyHeaderOffset(94, null)).toBe(122);
  });
});
