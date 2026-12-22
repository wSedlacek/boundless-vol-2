import { Context, Data, Effect, Predicate } from 'effect';

export class RequestTimeout extends Data.TaggedError('RequestTimeout') {}

export class RequestFailure extends Data.TaggedError('RequestFailure')<{
  readonly cause: unknown;
}> {
  override get message(): string {
    return requestFailureMessage(this.cause);
  }
}

function requestFailureMessage(cause: unknown): string {
  if (typeof cause === 'string') {
    return cause;
  }

  if (cause instanceof Error) {
    if (cause.message) {
      return cause.message;
    }

    const nested = (cause as Error & { cause?: unknown }).cause;

    if (nested !== undefined && nested !== cause) {
      return requestFailureMessage(nested);
    }
  }

  if (cause === null || cause === undefined) {
    return 'Request failed';
  }

  try {
    return JSON.stringify(cause);
  } catch {
    return 'Request failed';
  }
}

export type RequestError = RequestTimeout | RequestFailure;

type Transport = (url: string, options: RequestInit) => Promise<Response>;

// Resolve at execution time so tests and workers can supply their own transport
// without mutating globalThis or changing the program being run.
export const HttpTransport = Context.Reference<Transport>('guide/HttpTransport', {
  defaultValue: () => (url, options) => fetch(url, options),
});

interface RequestOptions {
  readonly init?: Omit<RequestInit, 'signal'>;
  readonly timeoutMs?: number;
}

// Keep the deadline active through body consumption. Effect supplies a fresh
// AbortSignal on each execution and aborts the transport on interruption.
export function request<A>(
  url: string,
  read: (response: Response) => Promise<A>,
  { init, timeoutMs = 15_000 }: RequestOptions = {},
): Effect.Effect<A, RequestError> {
  const operation = Effect.flatMap(HttpTransport, (transport) =>
    Effect.tryPromise({
      try: async (signal) => {
        const response = await transport(url, { ...init, signal });

        return read(response);
      },
      catch: (cause): RequestError => {
        if (Predicate.isTagged(cause, 'RequestTimeout')) {
          return cause as RequestTimeout;
        }
        if (Predicate.isTagged(cause, 'RequestFailure')) {
          return cause as RequestFailure;
        }
        return new RequestFailure({ cause });
      },
    }),
  );

  if (timeoutMs <= 0) {
    return operation;
  }

  return Effect.timeoutOrElse(operation, {
    duration: timeoutMs,
    orElse: () => Effect.fail(new RequestTimeout()),
  });
}

export function checked(response: Response): Response {
  if (!response.ok) {
    throw new RequestFailure({ cause: `HTTP ${response.status}` });
  }

  return response;
}

export const json = <A>(url: string, init?: RequestInit): Effect.Effect<A, RequestError> =>
  request<A>(url, async (response) => checked(response).json(), init ? { init } : {});

export const binary = (url: string, init: Omit<RequestInit, 'signal'> = {}): Effect.Effect<ArrayBuffer, RequestError> =>
  request(url, async (response) => checked(response).arrayBuffer(), { init, timeoutMs: 60_000 });

// LiveSync data changes on the device. Never serve an old save or health
// Response from the browser cache, and never automatically retry a write.
export const deviceJson = <A>(url: string, timeoutMs: number) =>
  request<A>(url, async (response) => checked(response).json(), {
    init: { cache: 'no-store' },
    timeoutMs,
  });

export const deviceSave = (url: string, timeoutMs = 60_000) =>
  request(url, async (response) => checked(response).arrayBuffer(), {
    init: { cache: 'no-store' },
    timeoutMs,
  });

export const deviceCommand = (url: string, init: RequestInit) =>
  request(
    url,
    async (response) => {
      const text = await response.text();
      let payload;
      try {
        payload = text ? JSON.parse(text) : {};
      } catch {
        payload = { raw: text };
      }
      if (!response.ok || payload?.ok === false) {
        throw new RequestFailure({ cause: payload?.error || `HTTP ${response.status}` });
      }
      return payload;
    },
    { init: { ...init, cache: 'no-store' }, timeoutMs: 60_000 },
  );
