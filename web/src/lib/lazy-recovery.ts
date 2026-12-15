// Pure helpers for mobile lazy-chunk recovery, stale-deploy reload guards,
// and scroll-progress flush triggers (unit-tested in tests/data-loading.test.ts).

export const STALE_RELOAD_STORAGE_KEY = 'bb2_stale_chunk_reload_ts';
export const STALE_RELOAD_COOLDOWN_MS = 30_000;
export const CHUNK_FETCH_TIMEOUT_MS = 15_000;
export const SCROLL_FLUSH_DISTANCE_PX = 520;

const RETRY_DELAYS_MS = [1200, 3200] as const;

export function isLikelyStaleChunkResponse(status: number, contentType?: string | null): boolean {
  if (status === 404 || status === 410) return true;
  if (status >= 200 && status < 300 && contentType) {
    const ct = contentType.toLowerCase();
    if (ct.includes('text/html') || ct.includes('application/xhtml')) return true;
  }
  return false;
}

export function computeRetryDelayMs(attempt: number): number | null {
  if (attempt < 0 || attempt >= RETRY_DELAYS_MS.length) return null;
  return RETRY_DELAYS_MS[attempt];
}

export function shouldAutoReloadForStaleAsset(
  nowMs: number,
  storage?: Pick<Storage, 'getItem' | 'setItem'> | null,
  cooldownMs: number = STALE_RELOAD_COOLDOWN_MS,
): boolean {
  if (!storage) return false;
  try {
    const raw = storage.getItem(STALE_RELOAD_STORAGE_KEY);
    const prev = raw ? Number(raw) : 0;
    if (Number.isFinite(prev) && prev > 0 && nowMs - prev < cooldownMs) {
      return false;
    }
    storage.setItem(STALE_RELOAD_STORAGE_KEY, String(nowMs));
    return true;
  } catch {
    return false;
  }
}

export function shouldFlushOnScrollProgress(
  curY: number,
  lastFlushY: number,
  prevDir: number,
  curDir: number,
  isFastScrolling: boolean,
  thresholdPx: number = SCROLL_FLUSH_DISTANCE_PX,
): boolean {
  if (isFastScrolling) return false;
  if (curDir === -1 && prevDir !== -1) return true;
  return Math.abs(curY - lastFlushY) >= thresholdPx;
}
