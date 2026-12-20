import { HttpTransport } from './requests';
import { Cause, Data, Effect, Exit, Fiber } from 'effect';

export type GuideQueryKey = ReadonlyArray<unknown>;

export interface GuideResource<T, E = unknown> {
  readonly queryKey: GuideQueryKey;
  readonly queryFn: (ctx: { readonly signal: AbortSignal }) => Promise<T>;
  readonly effect?: Effect.Effect<T, E>;
}

export interface GuideQueryCacheEvent {
  readonly type: 'updated' | 'removed';
  readonly query: {
    readonly queryKey: GuideQueryKey;
    readonly state: {
      readonly status: 'pending' | 'success' | 'error';
      readonly data?: unknown;
      readonly error?: unknown;
    };
  };
}

export type GuideQueryCacheListener = (event: GuideQueryCacheEvent) => void;

interface CacheEntry {
  readonly queryKey: GuideQueryKey;
  readonly data: unknown;
}

interface InFlightEntry {
  readonly queryKey: GuideQueryKey;
  readonly controller: AbortController;
  readonly promise: Promise<unknown>;
  readonly exitPromise?: Promise<Exit.Exit<unknown, unknown>>;
  readonly cancel: () => void;
}

function serializeKey(key: GuideQueryKey): string {
  return JSON.stringify(key);
}

function matchesKeyPrefix(candidate: GuideQueryKey, target: GuideQueryKey, exact?: boolean): boolean {
  if (exact) {
    return serializeKey(candidate) === serializeKey(target);
  }
  if (target.length > candidate.length) {
    return false;
  }
  for (let i = 0; i < target.length; i++) {
    if (JSON.stringify(candidate[i]) !== JSON.stringify(target[i])) {
      return false;
    }
  }
  return true;
}

export class QueryFailure extends Data.TaggedError('QueryFailure')<{
  readonly group: string;
  readonly path: string;
  readonly cause: unknown;
}> {
  override get message() {
    return this.cause instanceof Error ? this.cause.message : `Could not load ${this.path}`;
  }
}

export interface EffectQueryCache {
  readonly subscribe: (listener: GuideQueryCacheListener) => () => void;
}

export interface EffectQueryClient {
  readonly getQueryData: <T>(queryKey: GuideQueryKey) => T | undefined;
  readonly fetchQuery: <T, E = unknown>(opts: GuideResource<T, E>) => Promise<T>;
  readonly prefetchQuery: <T, E = unknown>(opts: GuideResource<T, E>) => Promise<void>;
  readonly removeQueries: (opts: { readonly queryKey: GuideQueryKey; readonly exact?: boolean }) => void;
  readonly cancelQueries: (opts: { readonly queryKey: GuideQueryKey; readonly exact?: boolean }) => Promise<void>;
  readonly getQueryCache: () => EffectQueryCache;
  readonly runCachedEffect: <T, E>(
    group: string,
    path: string,
    read: Effect.Effect<T, E>,
  ) => Effect.Effect<T, E | QueryFailure>;
}

function createEffectQueryClient(): EffectQueryClient {
  const entries = new Map<string, CacheEntry>();
  const inFlight = new Map<string, InFlightEntry>();
  const listeners = new Set<GuideQueryCacheListener>();

  const emit = (event: GuideQueryCacheEvent): void => {
    for (const listener of listeners) {
      try {
        listener(event);
      } catch {
        // Isolate listener failures from cache operations.
      }
    }
  };

  const getQueryData = <T>(queryKey: GuideQueryKey): T | undefined => {
    const hit = entries.get(serializeKey(queryKey));
    return hit ? (hit.data as T) : undefined;
  };

  const fetchQuery = <T, E = unknown>(opts: GuideResource<T, E>): Promise<T> => {
    const k = serializeKey(opts.queryKey);
    const cached = entries.get(k);
    if (cached !== undefined) {
      return Promise.resolve(cached.data as T);
    }

    const existing = inFlight.get(k);
    if (existing) {
      return existing.promise as Promise<T>;
    }

    const controller = new AbortController();
    let activeFiber: Fiber.Fiber<T, E> | null = null;
    let settled = false;
    let record: InFlightEntry | null = null;

    const effect = opts.effect;
    const runFetch = async (): Promise<T> => {
      try {
        const data = effect
          ? await new Promise<T>((resolve, reject) => {
              const fiber = Effect.runFork(effect);
              activeFiber = fiber;
              const onAbort = () => {
                if (!settled) {
                  settled = true;
                  Effect.runFork(Fiber.interrupt(fiber));
                  reject(new DOMException('Query cancelled', 'AbortError'));
                }
              };
              controller.signal.addEventListener('abort', onAbort, { once: true });
              fiber.addObserver((exit) => {
                controller.signal.removeEventListener('abort', onAbort);
                if (settled) {
                  return;
                }
                settled = true;
                if (Exit.isSuccess(exit)) {
                  resolve(exit.value);
                } else {
                  reject(Cause.squash(exit.cause));
                }
              });
            })
          : await Promise.resolve().then(() => opts.queryFn({ signal: controller.signal }));
        if (record && inFlight.get(k) === record) {
          inFlight.delete(k);
        }
        if (controller.signal.aborted) {
          throw new DOMException('Query cancelled', 'AbortError');
        }
        entries.set(k, { queryKey: opts.queryKey, data });
        emit({
          type: 'updated',
          query: { queryKey: opts.queryKey, state: { status: 'success', data } },
        });
        return data;
      } catch (error) {
        if (record && inFlight.get(k) === record) {
          inFlight.delete(k);
        }
        emit({
          type: 'updated',
          query: { queryKey: opts.queryKey, state: { status: 'error', error } },
        });
        throw error;
      }
    };
    const promise = runFetch();

    record = {
      queryKey: opts.queryKey,
      controller,
      promise,
      cancel: () => {
        controller.abort();
        if (activeFiber) {
          Effect.runFork(Fiber.interrupt(activeFiber));
        }
      },
    };
    inFlight.set(k, record);
    return promise;
  };

  const prefetchQuery = async <T, E = unknown>(opts: GuideResource<T, E>): Promise<void> => {
    try {
      await fetchQuery(opts);
    } catch {
      // Prefetch failures are non-fatal; callers re-fetch on demand.
    }
  };

  const removeQueries = (opts: { readonly queryKey: GuideQueryKey; readonly exact?: boolean }): void => {
    for (const [k, entry] of entries.entries()) {
      if (matchesKeyPrefix(entry.queryKey, opts.queryKey, opts.exact)) {
        entries.delete(k);
        emit({
          type: 'removed',
          query: { queryKey: entry.queryKey, state: { status: 'pending' } },
        });
      }
    }
  };

  const cancelQueries = async (opts: { readonly queryKey: GuideQueryKey; readonly exact?: boolean }): Promise<void> => {
    for (const [k, record] of inFlight.entries()) {
      if (matchesKeyPrefix(record.queryKey, opts.queryKey, opts.exact)) {
        inFlight.delete(k);
        record.cancel();
      }
    }
  };

  // Pure Effect-native cached execution: preserves typed Effect errors `E` without double-boxing,
  // while keeping shared in-flight fibers alive when one view interrupts its wait.
  const runCachedEffect = <T, E>(
    group: string,
    path: string,
    read: Effect.Effect<T, E>,
  ): Effect.Effect<T, E | QueryFailure> =>
    Effect.suspend(() => {
      const queryKey = guideKey(group, path);
      const k = serializeKey(queryKey);
      const cached = entries.get(k);
      if (cached !== undefined) {
        return Effect.succeed(cached.data as T);
      }

      let record = inFlight.get(k);
      if (!record) {
        const controller = new AbortController();
        const spanned = Effect.withSpan(read, 'guide.read', { attributes: { group, path } });
        let resolveExit!: (exit: Exit.Exit<T, E | QueryFailure>) => void;
        const exitPromise = new Promise<Exit.Exit<T, E | QueryFailure>>((resolve) => {
          resolveExit = resolve;
        });

        const promise = exitPromise.then((exit) => {
          if (Exit.isSuccess(exit)) {
            return exit.value;
          }
          throw Cause.squash(exit.cause);
        });
        // Prevent unhandled rejection when all waiters detach before settlement.
        promise.catch(() => undefined);

        const nextRecord: InFlightEntry = {
          queryKey,
          controller,
          promise,
          exitPromise,
          cancel: () => {
            controller.abort();
          },
        };
        inFlight.set(k, nextRecord);
        record = nextRecord;

        const fiber = Effect.runFork(spanned);
        const onAbort = () => {
          Effect.runFork(Fiber.interrupt(fiber));
          resolveExit(
            Exit.fail(new QueryFailure({ group, path, cause: new DOMException('Query cancelled', 'AbortError') })),
          );
        };
        controller.signal.addEventListener('abort', onAbort, { once: true });

        fiber.addObserver((exit) => {
          controller.signal.removeEventListener('abort', onAbort);
          if (inFlight.get(k) === nextRecord) {
            inFlight.delete(k);
          }
          if (controller.signal.aborted) {
            resolveExit(
              Exit.fail(new QueryFailure({ group, path, cause: new DOMException('Query cancelled', 'AbortError') })),
            );
            return;
          }
          if (Exit.isSuccess(exit)) {
            entries.set(k, { queryKey, data: exit.value });
            emit({
              type: 'updated',
              query: { queryKey, state: { status: 'success', data: exit.value } },
            });
          } else {
            emit({
              type: 'updated',
              query: { queryKey, state: { status: 'error', error: Cause.squash(exit.cause) } },
            });
          }
          resolveExit(exit);
        });
      }

      const active = record;
      return Effect.callback<T, E | QueryFailure>((resume) => {
        let detached = false;
        if (active.exitPromise) {
          void active.exitPromise.then((exit) => {
            if (!detached) {
              resume(exit as Exit.Exit<T, E | QueryFailure>);
            }
          });
        } else {
          void (async () => {
            try {
              const data = await active.promise;
              if (!detached) {
                resume(Effect.succeed(data as T));
              }
            } catch (error) {
              if (!detached) {
                resume(Effect.fail(new QueryFailure({ group, path, cause: error })));
              }
            }
          })();
        }
        // Detaching a view stops only its waiter; cancelQueries cancels the shared fiber.
        return Effect.sync(() => {
          detached = true;
        });
      });
    });

  return {
    getQueryData,
    fetchQuery,
    prefetchQuery,
    removeQueries,
    cancelQueries,
    getQueryCache: () => ({
      subscribe: (listener) => {
        listeners.add(listener);
        return () => {
          listeners.delete(listener);
        };
      },
    }),
    runCachedEffect,
  };
}

export const guideClient: EffectQueryClient = createEffectQueryClient();

export const guideKey = (group: string, path: string) => ['guide', group, path] as const;

// The only execution boundary for cached reads. Effect owns the shared fiber.
export const resource = <T, E>(group: string, path: string, read: Effect.Effect<T, E>): GuideResource<T, E> => {
  const spanned = Effect.withSpan(read, 'guide.read', { attributes: { group, path } });
  return {
    queryKey: guideKey(group, path),
    effect: spanned,
    queryFn: async ({ signal }: { readonly signal: AbortSignal }): Promise<T> => Effect.runPromise(spanned, { signal }),
  };
};

// Interrupting a view stops its wait. Only cancelQueries can cancel a fill shared with
// another view. Pass the transport across that boundary, never the view scope.
export const cachedRead = <T, E>(group: string, path: string, read: Effect.Effect<T, E>) =>
  Effect.flatMap(HttpTransport, (transport) =>
    guideClient.runCachedEffect(group, path, Effect.provideService(read, HttpTransport, transport)),
  );

// Keep only a readiness marker when the engine owns the decoded data.
export const installDataset = <T, E>(path: string, read: Effect.Effect<T, E>, install: (value: T) => void) =>
  cachedRead(
    'dataset',
    path,
    read.pipe(
      Effect.tap((value) => Effect.sync(() => install(value))),
      Effect.as(true),
    ),
  ).pipe(Effect.asVoid);

// Promise adapter for event handlers in the generated guide and its legacy scripts.
export const asLoader =
  <A, E>(program: Effect.Effect<A, E>) =>
  async () =>
    Effect.runPromise(program);

// Decoded packs and sprite frames need a count limit in addition to freshness.
// Only keys live here. The native Effect cache owns the actual data and in-flight fibers.
export const boundedResources = <T>(group: string, limit: () => number, evict?: (path: string) => void) => {
  const recent = new Set<string>();

  const touch = (path: string): void => {
    recent.delete(path);
    recent.add(path);

    while (recent.size > limit()) {
      const oldest = recent.values().next().value;

      if (!oldest) {
        break;
      }

      recent.delete(oldest);
      guideClient.removeQueries({ queryKey: guideKey(group, oldest), exact: true });
      evict?.(oldest);
    }
  };

  return {
    get(path: string): T | null {
      const value = guideClient.getQueryData<T>(guideKey(group, path));

      if (value !== undefined) {
        touch(path);
      }

      return value ?? null;
    },
    async load<E>(path: string, read: Effect.Effect<T, E>): Promise<T> {
      const value = await guideClient.fetchQuery(resource(group, path, read));
      touch(path);

      return value;
    },
  };
};
