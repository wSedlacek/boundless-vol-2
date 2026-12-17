import { describe, expect, test } from 'bun:test';
import {
  FAST_SCROLL_ENTER_PX_S,
  FAST_SCROLL_EXIT_PX_S,
  FAST_SCROLL_JUMP_PX,
  FAST_SCROLL_SETTLE_MS,
  SLOW_SCROLL_SETTLE_MS,
  STALE_RELOAD_COOLDOWN_MS,
  STALE_RELOAD_STORAGE_KEY,
  computeRetryDelayMs,
  isLikelyStaleChunkResponse,
  scrollSettleDelayMs,
  shouldAutoReloadForStaleAsset,
  shouldEnterFastScroll,
  shouldExitFastScroll,
  shouldFlushOnScrollProgress,
} from '../src/lib/lazy-recovery';

function makeMemoryStorage() {
  const map = new Map<string, string>();

  return {
    getItem(k: string) {
      return map.get(k) ?? null;
    },
    setItem(k: string, v: string) {
      map.set(k, v);
    },
  };
}

describe('mobile lazy-loading recovery helpers', () => {
  test('detects 404/410 and HTML fallback responses as stale deployed chunks', () => {
    expect(isLikelyStaleChunkResponse(404, 'text/plain')).toBe(true);
    expect(isLikelyStaleChunkResponse(410, 'application/json')).toBe(true);
    expect(isLikelyStaleChunkResponse(200, 'text/html; charset=utf-8')).toBe(true);
    expect(isLikelyStaleChunkResponse(200, 'application/xhtml+xml')).toBe(true);
    expect(isLikelyStaleChunkResponse(200, 'application/json')).toBe(false);
    expect(isLikelyStaleChunkResponse(503, 'text/plain')).toBe(false);
    expect(isLikelyStaleChunkResponse(0, null)).toBe(false);
  });

  test('computes bounded exponential backoff retry delays', () => {
    expect(computeRetryDelayMs(0)).toBe(1200);
    expect(computeRetryDelayMs(1)).toBe(3200);
    expect(computeRetryDelayMs(2)).toBeNull();
    expect(computeRetryDelayMs(-1)).toBeNull();
  });

  test('guards stale-asset auto-reload with a 30s cooldown to prevent reload loops', () => {
    const store = makeMemoryStorage();
    const t0 = 1_700_000_000_000;

    expect(shouldAutoReloadForStaleAsset(t0, store)).toBe(true);
    expect(store.getItem(STALE_RELOAD_STORAGE_KEY)).toBe(String(t0));

    // Immediate repeat within cooldown must NOT reload again
    expect(shouldAutoReloadForStaleAsset(t0 + 5000, store)).toBe(false);
    expect(shouldAutoReloadForStaleAsset(t0 + STALE_RELOAD_COOLDOWN_MS - 1, store)).toBe(false);

    // Once cooldown expires, a fresh stale-deploy reload is allowed
    expect(shouldAutoReloadForStaleAsset(t0 + STALE_RELOAD_COOLDOWN_MS, store)).toBe(true);

    // Missing or throwing storage fails closed (shows manual reload button instead of looping)
    expect(shouldAutoReloadForStaleAsset(t0, null)).toBe(false);

    const brokenStore = {
      getItem() {
        throw new Error('blocked');
      },
      setItem() {
        throw new Error('blocked');
      },
    };

    expect(shouldAutoReloadForStaleAsset(t0, brokenStore)).toBe(false);
  });

  test('flushes visible lazy blocks on upward reversal and continuous slow scroll distance', () => {
    // Never flushes during high-velocity fast fling
    expect(shouldFlushOnScrollProgress(4000, 1000, 1, -1, true)).toBe(false);
    expect(shouldFlushOnScrollProgress(4000, 1000, -1, -1, true)).toBe(false);

    // Immediately flushes when reversing direction upward
    expect(shouldFlushOnScrollProgress(2950, 3000, 1, -1, false)).toBe(true);

    // Small continued scroll below threshold does not spam flushes
    expect(shouldFlushOnScrollProgress(2800, 3000, -1, -1, false)).toBe(false);

    // Continued steady upward scroll past threshold DOES flush previously-deferred blocks
    expect(shouldFlushOnScrollProgress(2400, 3000, -1, -1, false)).toBe(true);

    // Continued steady downward scroll past threshold also flushes
    expect(shouldFlushOnScrollProgress(3600, 3000, 1, 1, false)).toBe(true);
  });

  test('enters fling mode on velocity or jump, exits when cool, and settles longer after a fling', () => {
    expect(shouldEnterFastScroll(FAST_SCROLL_ENTER_PX_S, 0)).toBe(true);
    expect(shouldEnterFastScroll(FAST_SCROLL_ENTER_PX_S - 1, 0)).toBe(false);
    expect(shouldEnterFastScroll(0, FAST_SCROLL_JUMP_PX)).toBe(true);
    expect(shouldEnterFastScroll(0, FAST_SCROLL_JUMP_PX - 1)).toBe(false);

    expect(shouldExitFastScroll(FAST_SCROLL_EXIT_PX_S - 1)).toBe(true);
    expect(shouldExitFastScroll(FAST_SCROLL_EXIT_PX_S)).toBe(false);

    expect(scrollSettleDelayMs(true)).toBe(FAST_SCROLL_SETTLE_MS);
    expect(scrollSettleDelayMs(false)).toBe(SLOW_SCROLL_SETTLE_MS);
    expect(FAST_SCROLL_SETTLE_MS).toBeGreaterThan(SLOW_SCROLL_SETTLE_MS);
  });
});
