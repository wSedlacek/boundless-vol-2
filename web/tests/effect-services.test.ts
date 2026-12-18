import { expect, test } from 'bun:test';
import { rejects } from 'node:assert/strict';
import { Effect, Stream } from 'effect';
import { fetchGuideJson, DataFetchError } from '../src/lib/data';
import { HttpTransport, deviceCommand } from '../src/lib/requests';
import { patchBytes } from '../src/lib/patch-stream';
import { PatchWorker, workerTask, WorkerFailure } from '../src/lib/patcher-client';
import { listSnapshots, VaultFailure, VaultStorage } from '../src/lib/save-vault';

test('chapter requests are lazy, isolated and retain stale deployment signals', async () => {
  let calls = 0;
  const read = fetchGuideJson<string>('chapter.json');
  const stale = read.pipe(
    Effect.provideService(HttpTransport, async () => {
      calls++;
      return new Response('<html>', { headers: { 'content-type': 'text/html' } });
    }),
  );
  expect(calls).toBe(0);
  const error = await Effect.runPromise(Effect.flip(stale));
  expect(error).toBeInstanceOf(DataFetchError);
  expect(error.isStaleAsset).toBe(true);
  expect(error.status).toBe(200);
  expect(calls).toBe(1);
  const valid = read.pipe(Effect.provideService(HttpTransport, async () => Response.json('ready')));
  expect(await Effect.runPromise(valid)).toBe('ready');
  expect(calls).toBe(1);
});

test('a rejected LiveSync command is never cached or retried', async () => {
  let calls = 0;
  const send = deviceCommand('/device', { method: 'POST' }).pipe(
    Effect.provideService(HttpTransport, async (_url, init) => {
      calls++;
      expect(init.cache).toBe('no-store');
      return Response.json({ ok: false, error: 'Unavailable' });
    }),
  );
  await rejects(Effect.runPromise(send), /Unavailable/u);
  expect(calls).toBe(1);
});

test('ending a patch read early cancels the active body without opening another part', async () => {
  let reads = 0;
  let cancelled = false;
  const bytes = patchBytes(
    [
      { url: 'a', size: 100, sha256: '' },
      { url: 'b', size: 2, sha256: '' },
    ],
    () => {},
  ).pipe(
    Stream.take(1),
    Stream.runDrain,
    Effect.provideService(HttpTransport, async () => {
      reads++;
      return new Response(
        new ReadableStream<Uint8Array>({
          pull(controller) {
            controller.enqueue(new Uint8Array([1]));
          },
          cancel() {
            cancelled = true;
          },
        }),
      );
    }),
  );
  await Effect.runPromise(bytes);
  expect(reads).toBe(1);
  expect(cancelled).toBe(true);
});

test('worker callbacks ignore other jobs and unsubscribe when the job completes', async () => {
  const events = new EventTarget();
  let progress = 0;
  const worker = Object.assign(events, {
    postMessage({ id }: { id: number }) {
      for (const key of [id + 1, id]) {
        events.dispatchEvent(new MessageEvent('message', { data: { id: key, type: 'progress' } }));
      }
      events.dispatchEvent(new MessageEvent('message', { data: { id, type: 'done', result: { fileSize: 1 } } }));
      queueMicrotask(() => events.dispatchEvent(new MessageEvent('message', { data: { id, type: 'progress' } })));
    },
  });
  const task = workerTask('inspect-file', { file: new File(['a'], 'test') }, () => {
    progress++;
  });
  const result = await Effect.runPromise(
    task.pipe(Effect.provideService(PatchWorker, () => worker as unknown as Worker)),
  );
  expect(result.fileSize).toBe(1);
  expect(progress).toBe(1);
  await rejects(
    Effect.runPromise(
      task.pipe(
        Effect.provideService(PatchWorker, () => {
          throw new Error('disabled');
        }),
      ),
    ),
    WorkerFailure,
  );
});

test('disabled storage returns a typed vault failure', async () => {
  const unavailable = listSnapshots.pipe(
    Effect.provideService(VaultStorage, () => {
      throw new Error('denied');
    }),
  );
  await rejects(Effect.runPromise(unavailable), VaultFailure);
});
