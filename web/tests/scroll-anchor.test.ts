import { describe, expect, test } from 'bun:test';
import { resolveAnchorScrollBehavior } from '../src/lib/guide-motion';
import { readGuideEngineSource } from './fixtures';

describe('scroll-to anchor landing', () => {
  test('stabilizes the target before scrolling and avoids multi-beat post-land jumps', () => {
    const src = readGuideEngineSource();
    expect(src).toContain('function _stabilizeAnchorTarget');
    expect(src).toContain('function _anchorCorrectionY');
    expect(src).toContain('ANCHOR_CORRECT_EPS = 48');
    expect(src).toContain('ANCHOR_PIN_EPS = 12');
    // Correction happens before lazy flush so flush cannot invent a second jump.
    const verifyIdx = src.indexOf('const verify = () =>');
    const verify = src.slice(verifyIdx, verifyIdx + 900);
    expect(verify).toContain('_anchorCorrectionY');
    expect(verify).toContain('flushVisibleLazy');
    expect(verify.indexOf('_anchorCorrectionY')).toBeLessThan(verify.indexOf('flushVisibleLazy'));
    // Instant jumps use one double-rAF + one late catch (not 180ms + 500ms cascade).
    expect(src).toContain('setTimeout(verify, 420)');
    expect(src).not.toContain('setTimeout(verify, 180)');
    expect(src).not.toContain('setTimeout(verify, 500)');
    // Smooth-scroll range uses chapter-aware policy rather than the old viewport-distance caps.
    expect(src).toContain('resolveAnchorScrollBehavior');
    expect(src).not.toContain('window.innerHeight * 1.2');
    expect(src).not.toContain('window.innerHeight * 2.5');
    expect(src).not.toContain('vh * 2.5');
    expect(src).not.toContain('const isChapterJump =');
  });

  test('smooth-scroll policy has no limit on Safari and allows ±1 chapter on Chrome', () => {
    // Safari: unrestricted smooth scrolling regardless of chapter distance
    for (const [cur, target] of [
      [0, 0],
      [0, 1],
      [0, 14],
      [14, 0],
      [4, 9],
      [null, null],
    ] as const) {
      expect(
        resolveAnchorScrollBehavior({
          isSafari: true,
          reducedMotion: false,
          currentChapterIndex: cur,
          targetChapterIndex: target,
        }),
      ).toBe('smooth');
    }

    // Chrome / non-Safari: smooth within same chapter (0), +1 chapter, and -1 chapter
    for (const [cur, target] of [
      [0, 0],
      [0, 1],
      [1, 0],
      [4, 3],
      [4, 4],
      [4, 5],
      [13, 14],
      [14, 13],
      [null, null],
    ] as const) {
      expect(
        resolveAnchorScrollBehavior({
          isSafari: false,
          reducedMotion: false,
          currentChapterIndex: cur,
          targetChapterIndex: target,
        }),
      ).toBe('smooth');
    }

    // Chrome / non-Safari: instant for 2+ chapters away in either direction
    for (const [cur, target] of [
      [0, 2],
      [2, 0],
      [4, 2],
      [4, 6],
      [0, 9],
      [9, 0],
      [14, 12],
    ] as const) {
      expect(
        resolveAnchorScrollBehavior({
          isSafari: false,
          reducedMotion: false,
          currentChapterIndex: cur,
          targetChapterIndex: target,
        }),
      ).toBe('instant');
    }

    // Reduced motion and explicit instant requests always override on both browsers
    for (const isSafari of [true, false]) {
      expect(
        resolveAnchorScrollBehavior({
          isSafari,
          reducedMotion: true,
          currentChapterIndex: 4,
          targetChapterIndex: 4,
        }),
      ).toBe('instant');
      expect(
        resolveAnchorScrollBehavior({
          isSafari,
          reducedMotion: false,
          requestedBehavior: 'instant',
          currentChapterIndex: 4,
          targetChapterIndex: 4,
        }),
      ).toBe('instant');
    }
  });
});
