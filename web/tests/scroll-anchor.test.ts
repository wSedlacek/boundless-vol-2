import { describe, expect, test } from 'bun:test';
import { anchorScrollBehavior } from '../src/lib/guide-motion';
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
    expect(src).toContain('anchorScrollBehavior');
    expect(src).not.toContain('window.innerHeight * 1.2');
    expect(src).not.toContain('window.innerHeight * 2.5');
    expect(src).not.toContain('vh * 2.5');
    expect(src).not.toContain('const isChapterJump =');
  });

  test('jumps glide unless the caller asks for an instant one', () => {
    expect(anchorScrollBehavior()).toBe('smooth');
    expect(anchorScrollBehavior('instant')).toBe('instant');
  });
});
