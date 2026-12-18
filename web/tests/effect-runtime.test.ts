import { required } from '../src/lib/required';
import { rejects } from 'node:assert/strict';
import { expect, test } from 'bun:test';
import { Effect } from 'effect';
import { request, RequestTimeout, HttpTransport } from '../src/lib/requests';
import { createMultiPartStream } from '../src/lib/patch-stream';
import { loadPatchManifest } from '../src/lib/patcher-client';
import { ensureWorldMapLoaded } from '../src/lib/extras-data';
import { lazyModule, optional, parallel } from '../src/lib/tasks';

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
  const original = globalThis.fetch;
  let count = 0;
  globalThis.fetch = Object.assign(async () => {
    count += 1;

    if (count === 1) {
      return new Response(null, { status: 503 });
    }

    return Response.json({ schema: 1, regions: {} });
  }, original);

  try {
    const first = ensureWorldMapLoaded();

    await Promise.all([rejects(first, /HTTP 503/u), rejects(ensureWorldMapLoaded(), /HTTP 503/u)]);

    expect(count).toBe(1);

    const map = await ensureWorldMapLoaded();

    expect(map.schema).toBe(1);
    expect(await ensureWorldMapLoaded()).toBe(map);
    expect(count).toBe(2);
  } finally {
    globalThis.fetch = original;
  }
});

test('the patcher rejects malformed parts and preserves valid metadata', async () => {
  const original = globalThis.fetch;

  const manifest = {
    schemaVersion: 1,
    updatedAt: 'today',
    releases: [{ id: 'a', platform: 'nds-rom', parts: [{ url: 'a', size: 2, sha256: 'hash' }] }],
  };

  globalThis.fetch = Object.assign(async () => Response.json(manifest), original);

  try {
    expect(await Effect.runPromise(loadPatchManifest)).toMatchObject(manifest);

    required(required(manifest.releases[0]).parts[0]).size = -1;

    await rejects(Effect.runPromise(loadPatchManifest));
  } finally {
    globalThis.fetch = original;
  }
});

test('patch downloads stay ordered and verify each part before continuing', async () => {
  const original = globalThis.fetch;

  const parts = [
    { url: 'a', size: 1, sha256: 'ca978112ca1bbdcafac231b39a23dc4da786eff8147c4e72b9807785afee48bb' },
    { url: 'b', size: 1, sha256: '3e23e8160039594a33894f6564e1b1348bbd7a0088d42c4acb73eeaed59c009d' },
  ];

  const progress: Array<number> = [];
  globalThis.fetch = Object.assign(async (url: string) => new Response(url), original);

  const read = async (): Promise<string> =>
    new Response(
      createMultiPartStream(parts, new AbortController().signal, (bytes) => {
        progress.push(bytes);
      }),
    ).text();

  try {
    expect(await read()).toBe('ab');
    expect(progress).toEqual([1, 2]);

    required(parts[0]).sha256 = 'bad';
    await rejects(read(), /SHA-256 mismatch/u);

    expect(progress).toEqual([1, 2, 1]);
  } finally {
    globalThis.fetch = original;
  }
});

test('cancelling the patcher interrupts the transport and rejects the reader', async () => {
  const original = globalThis.fetch;
  const controller = new AbortController();
  let interrupted = false;
  globalThis.fetch = Object.assign(
    async (_url: string, init: RequestInit) =>
      new Promise<Response>((_resolve, reject) => {
        if (!init.signal) {
          throw new Error('Expected an abort signal');
        }
        init.signal.addEventListener('abort', () => {
          interrupted = true;
          reject(new DOMException('Cancelled', 'AbortError'));
        });
      }),
    original,
  );

  try {
    const stream = createMultiPartStream([{ url: 'pending', size: 1, sha256: '' }], controller.signal, () => {
      throw new Error('Unexpected progress');
    });

    const pending = stream.getReader().read();
    controller.abort();
    await rejects(pending, { name: 'AbortError' });

    expect(interrupted).toBe(true);
  } finally {
    globalThis.fetch = original;
  }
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
