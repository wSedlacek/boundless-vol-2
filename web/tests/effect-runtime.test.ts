import { required } from '../src/lib/required';
import { rejects } from 'node:assert/strict';
import { expect, test } from 'bun:test';
import { Effect, Stream } from 'effect';
import { request, RequestTimeout, HttpTransport } from '../src/lib/requests';
import { patchBytes } from '../src/lib/patch-stream';
import { loadPatchManifest } from '../src/lib/patcher-client';
import { loadWorldMap } from '../src/lib/extras-data';
import { lazyModule, optional, parallel, resilientLazyModule } from '../src/lib/tasks';

test('the request deadline interrupts stalled body reads', async () => {
  let aborted = false;

  const fetchImpl = async (_url: string, init: RequestInit): Promise<Response> => {
    if (!init.signal) {
      throw new Error('Expected an abort signal');
    }
    init.signal.addEventListener('abort', () => {
      aborted = true;
    });

    return new Response(new ReadableStream());
  };

  const operation = request('test', async (response) => response.text(), { timeoutMs: 20 }).pipe(
    Effect.provideService(HttpTransport, fetchImpl),
  );
  await rejects(Effect.runPromise(operation), RequestTimeout);

  expect(aborted).toBe(true);
});

test('optional datasets can fail without cancelling siblings', async () => {
  const offline = optional(async (): Promise<number> => {
    throw new Error('offline');
  });
  const ok = optional(async (): Promise<number> => 42);
  const result = await Effect.runPromise(Effect.all([offline, ok], parallel));

  expect(result[0]).toBeNull();
  expect(result[1]).toBe(42);
});

test('concurrent map consumers share a request and retry after failure', async () => {
  let count = 0;
  const transport = async (): Promise<Response> => {
    count += 1;

    if (count === 1) {
      return new Response(null, { status: 503 });
    }

    return Response.json({ schema: 1, regions: {} });
  };
  const readMap = () => Effect.runPromise(loadWorldMap.pipe(Effect.provideService(HttpTransport, transport)));

  const first = readMap();

  await Promise.all([rejects(first, /HTTP 503/u), rejects(readMap(), /HTTP 503/u)]);

  expect(count).toBe(1);

  const map = await readMap();

  expect(map.schema).toBe(1);
  expect(await readMap()).toBe(map);
  expect(count).toBe(2);
});

test('the patcher rejects malformed parts and preserves valid metadata', async () => {
  const manifest = {
    schemaVersion: 1,
    updatedAt: 'today',
    releases: [{ id: 'a', platform: 'nds-rom', parts: [{ url: 'a', size: 2, sha256: 'hash' }] }],
  };
  const readManifest = () =>
    Effect.runPromise(
      loadPatchManifest.pipe(Effect.provideService(HttpTransport, async () => Response.json(manifest))),
    );

  expect(await readManifest()).toMatchObject(manifest);

  required(required(manifest.releases[0]).parts[0]).size = -1;

  await rejects(readManifest());
});

const echoTransport = async (url: string): Promise<Response> => new Response(url);

test('patch downloads stay ordered and verify each part before continuing', async () => {
  const parts = [
    { url: 'a', size: 1, sha256: 'ca978112ca1bbdcafac231b39a23dc4da786eff8147c4e72b9807785afee48bb' },
    { url: 'b', size: 1, sha256: '3e23e8160039594a33894f6564e1b1348bbd7a0088d42c4acb73eeaed59c009d' },
  ];

  const progress: Array<number> = [];

  const read = async (): Promise<string> => {
    const stream = await Effect.runPromise(
      Stream.toReadableStreamEffect(
        patchBytes(parts, (bytes) => {
          progress.push(bytes);
        }),
      ).pipe(Effect.provideService(HttpTransport, echoTransport)),
    );
    return new Response(stream).text();
  };

  expect(await read()).toBe('ab');
  expect(progress).toEqual([1, 2]);

  required(parts[0]).sha256 = 'bad';
  await rejects(read(), /SHA-256 mismatch/u);

  expect(progress).toEqual([1, 2, 1]);
});

test('cancelling the patcher interrupts the transport and rejects the reader', async () => {
  const controller = new AbortController();
  let interrupted = false;
  const transport = async (_url: string, init: RequestInit): Promise<Response> =>
    new Promise<Response>((_resolve, reject) => {
      if (!init.signal) {
        throw new Error('Expected an abort signal');
      }
      init.signal.addEventListener('abort', () => {
        interrupted = true;
        reject(new DOMException('Cancelled', 'AbortError'));
      });
    });

  const cancelled = Effect.callback<never, DOMException>((resume) => {
    const abort = () => resume(Effect.fail(new DOMException('Patch cancelled', 'AbortError')));
    if (controller.signal.aborted) {
      return abort();
    }
    controller.signal.addEventListener('abort', abort, { once: true });
    return Effect.sync(() => controller.signal.removeEventListener('abort', abort));
  });

  const stream = await Effect.runPromise(
    Stream.toReadableStreamEffect(
      patchBytes([{ url: 'pending', size: 1, sha256: '' }], () => {
        throw new Error('Unexpected progress');
      }).pipe(Stream.interruptWhen(cancelled)),
    ).pipe(Effect.provideService(HttpTransport, transport)),
  );

  const pending = stream.getReader().read();
  controller.abort();
  await rejects(pending, { name: 'AbortError' });

  expect(interrupted).toBe(true);
});

test('hover and navigation share a lazy import and recover on a later attempt', async () => {
  let reads = 0;
  const installed: Array<string> = [];

  const open = lazyModule(
    async () => {
      reads += 1;

      if (reads === 1) {
        throw new Error('offline');
      }

      return 'view';
    },
    (value) => {
      installed.push(value);
    },
  );

  const first = open();

  expect(open()).toBe(first);

  await first;
  await open();
  await open();

  expect(reads).toBe(2);
  expect(installed).toEqual(['view']);
});

test('resilientLazyModule retries transient errors automatically and installs once', async () => {
  let reads = 0;
  const installed: Array<string> = [];
  const errors: Array<boolean> = [];

  const mod = resilientLazyModule(
    async () => {
      reads += 1;

      if (reads === 1) {
        throw new Error('temporary hiccup');
      }

      return 'patcher';
    },
    (value) => {
      installed.push(value);
    },
    {
      isActive: () => true,
      retryDelayMs: 0,
      reloadOnStale: () => false,
      onError: (stale) => {
        errors.push(stale);
      },
    },
  );

  await mod.load();
  await mod.load();

  expect(reads).toBe(2);
  expect(installed).toEqual(['patcher', 'patcher']);
  expect(errors).toEqual([]);
});

test('resilientLazyModule reloads on persistent stale chunk failures and falls back to error UI when guarded', async () => {
  let reloads = 0;
  let allowReload = true;
  const errors: Array<boolean> = [];

  const mod = resilientLazyModule(
    async (): Promise<string> => {
      throw new TypeError('Failed to fetch dynamically imported module: /assets/PatcherView-old.js');
    },
    () => {},
    {
      isActive: () => true,
      retryDelayMs: 0,
      reloadOnStale: () => {
        reloads += 1;

        return allowReload;
      },
      onError: (stale) => {
        errors.push(stale);
      },
    },
  );

  await mod.load();
  expect(reloads).toBe(1);
  expect(errors).toEqual([]);

  allowReload = false;
  await mod.load();
  expect(reloads).toBe(2);
  expect(errors).toEqual([true]);
});

test('resilientLazyModule keeps failed background preloads quiet until the view becomes active', async () => {
  let active = false;
  let reads = 0;
  let reloads = 0;
  const errors: Array<boolean> = [];
  const installed: Array<string> = [];

  const mod = resilientLazyModule(
    async () => {
      reads += 1;

      if (reads === 1) {
        throw new TypeError('Failed to fetch dynamically imported module: /assets/PatcherView-old.js');
      }

      return 'ready';
    },
    (value) => {
      installed.push(value);
    },
    {
      isActive: () => active,
      retryDelayMs: 0,
      reloadOnStale: () => {
        reloads += 1;

        return true;
      },
      onError: (stale) => {
        errors.push(stale);
      },
    },
  );

  await mod.preload();
  expect(reads).toBe(1);
  expect(reloads).toBe(0);
  expect(errors).toEqual([]);

  active = true;
  await mod.load();
  expect(reads).toBe(2);
  expect(installed).toEqual(['ready']);
});
