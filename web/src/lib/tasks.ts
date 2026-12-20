import { Cause, Effect } from 'effect';

// A shared cache fill may have multiple subscribers. Interrupting one waiter
// Leaves the request running for the others.
export function load<A>(start: () => Promise<A>): Effect.Effect<A, Cause.UnknownError> {
  return Effect.tryPromise({ try: async () => start(), catch: (cause) => new Cause.UnknownError(cause) });
}

export function optional<A>(start: () => Promise<A>): Effect.Effect<A | null> {
  return load(start).pipe(Effect.orElseSucceed(() => null));
}

export const parallel = { concurrency: 'unbounded' } as const;

export type PrefetchSource = () => Promise<void | Record<string, string>>;

// Prefetches belong to the shared cache, independent of the active view.
export function prefetch(...sources: ReadonlyArray<PrefetchSource>): void {
  Effect.runFork(Effect.forEach(sources, optional, { concurrency: 4, discard: true }));
}

// Navigation and hover prefetch can race. Share a single module import and
// Allow the next navigation to try again after an offline failure.
export function lazyModule<A>(read: () => Promise<A>, install: (value: A) => void): () => Promise<void> {
  let pending: Promise<void> | undefined;

  const program = load(read).pipe(
    Effect.match({
      onSuccess: install,
      onFailure: () => {
        pending = undefined;
      },
    }),
  );

  return () => (pending ??= Effect.runPromise(program));
}
