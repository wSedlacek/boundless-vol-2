// Pure helpers for mobile lazy-chunk recovery, stale-deploy reload guards,
// And scroll-progress flush triggers (unit-tested in tests/data-loading.test.ts).

export const STALE_RELOAD_STORAGE_KEY = 'bb2_stale_chunk_reload_ts';
export const STALE_RELOAD_COOLDOWN_MS = 30_000;
export const CHUNK_FETCH_TIMEOUT_MS = 15_000;
export const SCROLL_FLUSH_DISTANCE_PX = 400;

/** px/s  -  enter frame-budgeted fling mode. */
export const FAST_SCROLL_ENTER_PX_S = 5600;

/** px/s  -  leave fling mode once velocity cools. */
export const FAST_SCROLL_EXIT_PX_S = 1600;

/** Single-frame jump (px) that immediately counts as a fling. */
export const FAST_SCROLL_JUMP_PX = 2600;

/** Settle delay after a fling before the full visible sweep (ms). */
export const FAST_SCROLL_SETTLE_MS = 140;

/** Settle delay for ordinary slow scrolling (ms). */
export const SLOW_SCROLL_SETTLE_MS = 80;

const RETRY_DELAYS_MS = [1200, 3200] as const;
export const VIEW_IMPORT_RETRY_DELAY_MS = 400;

const DYNAMIC_IMPORT_ERROR_RE =
  /failed to fetch dynamically imported module|importing a module script failed|error loading dynamically imported module|unable to preload css|failed to load module script|outdated optimize dep|loading(?: css)? chunk|chunkloaderror/iu;

export interface LazyErrorLike {
  readonly name?: string;
  readonly message?: string;
  readonly isStaleAsset?: boolean;
  readonly cause?: LazyErrorLike | string | null;
}

export type LazyErrorInput = Error | LazyErrorLike | string | null | undefined;

export function isLikelyDynamicImportError(error: LazyErrorInput): boolean {
  if (!error) {
    return false;
  }

  if (typeof error === 'string') {
    return DYNAMIC_IMPORT_ERROR_RE.test(error);
  }

  if ('isStaleAsset' in error && error.isStaleAsset === true) {
    return true;
  }

  const name = typeof error.name === 'string' ? error.name : '';
  const message = typeof error.message === 'string' ? error.message : '';

  if (DYNAMIC_IMPORT_ERROR_RE.test(name) || DYNAMIC_IMPORT_ERROR_RE.test(message)) {
    return true;
  }

  if ('cause' in error && error.cause && error.cause !== error) {
    return isLikelyDynamicImportError(error.cause);
  }

  return false;
}

export function buildShellCacheKeys(origin: string, pathname: string): ReadonlyArray<string> {
  const keys = new Set<string>(['/', '/index.html', './', './index.html']);

  if (origin) {
    keys.add(`${origin}/`);
    keys.add(`${origin}/index.html`);

    if (pathname) {
      keys.add(`${origin}${pathname}`);
    }
  }

  return [...keys];
}

let _staleReloadPending = false;

export function isStaleReloadPending(): boolean {
  return _staleReloadPending;
}

function reloadWindow(): void {
  if (typeof window !== 'undefined') {
    window.location.reload();
  }
}

export function clearCachedShellAndReload(): void {
  if (typeof caches === 'undefined') {
    reloadWindow();
    return;
  }

  const origin = typeof location === 'undefined' ? '' : location.origin;
  const pathname = typeof location === 'undefined' ? '/' : location.pathname;
  const urls = buildShellCacheKeys(origin, pathname);

  void caches
    .keys()
    .then(async (keys) =>
      Promise.allSettled(
        keys.map(async (key) => {
          const cache = await caches.open(key);
          await Promise.allSettled(urls.map(async (url) => cache.delete(url)));
        }),
      ),
    )
    .catch(() => {})
    .finally(reloadWindow);
}

export function triggerStaleAssetReload(
  storage?: Pick<Storage, 'getItem' | 'setItem'> | null,
  nowMs: number = Date.now(),
): boolean {
  if (_staleReloadPending) {
    return true;
  }

  if (typeof navigator !== 'undefined' && navigator.onLine === false) {
    return false;
  }

  let store = storage ?? null;

  if (storage === undefined) {
    try {
      store = typeof window === 'undefined' ? null : window.sessionStorage;
    } catch {
      store = null;
    }
  }

  if (!shouldAutoReloadForStaleAsset(nowMs, store)) {
    return false;
  }

  _staleReloadPending = true;
  clearCachedShellAndReload();

  return true;
}

export function isLikelyStaleChunkResponse(status: number, contentType?: string | null): boolean {
  if (status === 404 || status === 410) {
    return true;
  }

  if (status >= 200 && status < 300 && contentType) {
    const ct = contentType.toLowerCase();

    if (ct.includes('text/html') || ct.includes('application/xhtml')) {
      return true;
    }
  }

  return false;
}

export function computeRetryDelayMs(attempt: number): number | null {
  if (attempt < 0 || attempt >= RETRY_DELAYS_MS.length) {
    return null;
  }

  return RETRY_DELAYS_MS[attempt] ?? null;
}

export function shouldAutoReloadForStaleAsset(
  nowMs: number,
  storage?: Pick<Storage, 'getItem' | 'setItem'> | null,
  cooldownMs: number = STALE_RELOAD_COOLDOWN_MS,
): boolean {
  if (!storage) {
    return false;
  }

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
  if (isFastScrolling) {
    return false;
  }

  if (curDir === -1 && prevDir !== -1) {
    return true;
  }

  return Math.abs(curY - lastFlushY) >= thresholdPx;
}

/** True when scroll velocity/jump should limit DOM mounts per frame. */
export function shouldEnterFastScroll(velPxS: number, jumpPx: number): boolean {
  return jumpPx >= FAST_SCROLL_JUMP_PX || velPxS >= FAST_SCROLL_ENTER_PX_S;
}

export function shouldExitFastScroll(velPxS: number): boolean {
  return velPxS < FAST_SCROLL_EXIT_PX_S;
}

export function scrollSettleDelayMs(wasFastScrolling: boolean): number {
  return wasFastScrolling ? FAST_SCROLL_SETTLE_MS : SLOW_SCROLL_SETTLE_MS;
}
