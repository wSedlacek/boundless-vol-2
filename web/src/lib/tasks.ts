import { Cause, Effect, Exit } from 'effect';
import { VIEW_IMPORT_RETRY_DELAY_MS, isLikelyDynamicImportError, triggerStaleAssetReload } from './lazy-recovery';
import type { LazyErrorInput } from './lazy-recovery';

// A shared cache fill may have multiple subscribers. Interrupting one waiter
// Leaves the request running for the others.
export function load<A>(start: () => Promise<A>): Effect.Effect<A, Cause.UnknownError> {
  return Effect.tryPromise({ try: async () => start(), catch: (cause) => new Cause.UnknownError(cause) });
}

export function optional<A>(start: () => Promise<A>): Effect.Effect<A | null> {
  return load(start).pipe(Effect.orElseSucceed(() => null));
}

export const parallel = { concurrency: 'unbounded' } as const;

type PrefetchSource = () => Promise<void | Record<string, string>>;

// Prefetches belong to the shared cache, independent of the active view.
export function prefetch(...sources: ReadonlyArray<PrefetchSource>): void {
  Effect.runFork(Effect.forEach(sources, optional, { concurrency: 4, discard: true }));
}

export function whenIdle(run: () => void): () => void {
  if (window.requestIdleCallback) {
    const id = window.requestIdleCallback(run);

    return () => window.cancelIdleCallback(id);
  }

  const timer = window.setTimeout(run, 500);

  return () => window.clearTimeout(timer);
}

interface LazyModuleOptions {
  readonly onStart?: () => void;
  readonly onError?: (error: Cause.UnknownError) => void;
}

// Navigation and hover prefetch can race. Share a single module import and
// Allow the next navigation to try again after an offline failure.
export function lazyModule<A>(
  read: () => Promise<A>,
  install: (value: A) => void,
  options?: LazyModuleOptions,
): () => Promise<void> {
  let pending: Promise<void> | undefined;

  const program = load(read).pipe(
    Effect.match({
      onSuccess: install,
      onFailure: (error) => {
        pending = undefined;
        options?.onError?.(error);
      },
    }),
  );

  return () => {
    if (!pending) {
      options?.onStart?.();
      pending = Effect.runPromise(program);
    }

    return pending;
  };
}

// WebKit does not render new elements while a stylesheet is loading, so let the loading
// State paint before a view requests its own. Hidden tabs get no frames, hence the timer.
const afterPaint = Effect.promise(
  () =>
    new Promise<void>((resolve) => {
      if (typeof document === 'undefined' || document.hidden) {
        resolve();

        return;
      }

      requestAnimationFrame(() => setTimeout(resolve));
      setTimeout(resolve, 250);
    }),
);

interface ResilientModuleOptions {
  readonly isActive: () => boolean;
  readonly onStart?: () => void;
  readonly onError?: (stale: boolean) => void;
  readonly retryDelayMs?: number;
  readonly reloadOnStale?: () => boolean;
}

interface ResilientModuleHandle {
  readonly load: () => Promise<void>;
  readonly preload: () => Promise<void>;
}

// Background prewarms fail quietly; active views retry once, then reload stale deploys or report failure.
export function resilientLazyModule<A>(
  read: () => Promise<A>,
  install: (value: A) => void,
  options: ResilientModuleOptions,
): ResilientModuleHandle {
  let pending: Promise<void> | undefined;
  let cached: { readonly value: A } | undefined;
  const retryDelayMs = options.retryDelayMs ?? VIEW_IMPORT_RETRY_DELAY_MS;
  const reloadOnStale = options.reloadOnStale ?? (() => triggerStaleAssetReload());

  const run = (): Promise<void> => {
    if (cached) {
      install(cached.value);

      return Promise.resolve();
    }

    if (!pending) {
      const program = Effect.gen(function* loadResilient() {
        yield* afterPaint;

        const first = yield* Effect.exit(load(read));

        if (Exit.isSuccess(first)) {
          cached = { value: first.value };
          install(first.value);

          return;
        }

        const firstCause = Cause.squash(first.cause) as LazyErrorInput;

        if (!options.isActive()) {
          pending = undefined;

          return;
        }

        const isOnline = typeof navigator === 'undefined' || navigator.onLine !== false;

        if (isOnline) {
          if (retryDelayMs > 0) {
            yield* Effect.sleep(`${retryDelayMs} millis`);
          }

          if (!options.isActive()) {
            pending = undefined;

            return;
          }

          const second = yield* Effect.exit(load(read));

          if (Exit.isSuccess(second)) {
            cached = { value: second.value };
            install(second.value);

            return;
          }

          const secondCause = Cause.squash(second.cause) as LazyErrorInput;
          pending = undefined;

          if (!options.isActive()) {
            return;
          }

          const stale = isLikelyDynamicImportError(secondCause) || isLikelyDynamicImportError(firstCause);

          if (stale && reloadOnStale()) {
            return;
          }

          options.onError?.(stale);

          return;
        }

        pending = undefined;
        options.onError?.(isLikelyDynamicImportError(firstCause));
      });

      pending = Effect.runPromise(program);
    }

    return pending;
  };

  return {
    load() {
      options.onStart?.();

      return run();
    },
    preload() {
      return run();
    },
  };
}
