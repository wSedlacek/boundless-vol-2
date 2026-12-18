import { HttpTransport } from './requests';
import { Data, Effect } from 'effect';
import { QueryClient } from '@tanstack/query-core';

// The service worker can serve a request while navigator.onLine is false.
// Chapter retries belong to lazy-recovery, which also handles stale deployments.
export const guideClient = new QueryClient({
  defaultOptions: {
    queries: {
      networkMode: 'always',
      staleTime: Infinity,
      gcTime: Infinity,
      retry: false,
      refetchOnWindowFocus: false,
      refetchOnReconnect: false,
      structuralSharing: false,
    },
  },
});

export const guideKey = (group: string, path: string) => ['guide', group, path] as const;

// The only execution boundary for cached reads. Query owns the shared signal.
export const resource = <T, E>(group: string, path: string, read: Effect.Effect<T, E>) => ({
  queryKey: guideKey(group, path),
  queryFn: async ({ signal }: { readonly signal: AbortSignal }): Promise<T> =>
    Effect.runPromise(Effect.withSpan(read, 'guide.read', { attributes: { group, path } }), { signal }),
});

export class QueryFailure extends Data.TaggedError('QueryFailure')<{
  readonly group: string;
  readonly path: string;
  readonly cause: unknown;
}> {
  override get message() {
    return this.cause instanceof Error ? this.cause.message : `Could not load ${this.path}`;
  }
}

// Interrupting a view stops its wait. Only Query can cancel a fill shared with
// another view. Pass the transport across that boundary, never the view scope.
export const cachedRead = <T, E>(group: string, path: string, read: Effect.Effect<T, E>) =>
  Effect.flatMap(HttpTransport, (transport) =>
    Effect.tryPromise({
      try: async () =>
        guideClient.fetchQuery(resource(group, path, Effect.provideService(read, HttpTransport, transport))),
      catch: (cause) => new QueryFailure({ group, path, cause }),
    }),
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
// Only keys live here. Query owns the actual data and in-flight requests.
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
