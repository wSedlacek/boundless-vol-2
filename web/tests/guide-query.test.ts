import { Effect } from 'effect';
import { rejects } from 'node:assert/strict';
import { expect, test } from 'bun:test';
import { boundedResources, guideClient, guideKey, installDataset } from '../src/lib/guide-query';

test('prefetch and navigation install the dataset once without retaining its payload', async () => {
  const installed: Array<string> = [];

  const load = async () =>
    Effect.runPromise(
      installDataset('test-core', Effect.succeed('data'), (value) => {
        installed.push(value);
      }),
    );

  await Promise.all([load(), load()]);
  await load();

  expect(installed).toEqual(['data']);
  expect(guideClient.getQueryData(guideKey('dataset', 'test-core'))).toBe(true);
});

test('cancelling a read prevents late installation and permits a fresh request', async () => {
  const installed: Array<string> = [];

  const save = (value: string): void => {
    installed.push(value);
  };

  const late = Promise.withResolvers<string>();
  const pending = rejects(
    Effect.runPromise(
      installDataset(
        'test-cancel',
        Effect.promise(async () => late.promise),
        save,
      ),
    ),
  );
  await guideClient.cancelQueries({ queryKey: guideKey('dataset', 'test-cancel') });
  late.resolve('obsolete');
  await pending;
  await Effect.runPromise(installDataset('test-cancel', Effect.succeed('fresh'), save));

  expect(installed).toEqual(['fresh']);
});

test('a synchronous chapter read keeps its pack hot and evicts the least recently used pack', async () => {
  const evicted: Array<string> = [];

  const packs = boundedResources<string>(
    'test-pack',
    () => 2,
    (path) => {
      evicted.push(path);
    },
  );

  await packs.load('a', Effect.succeed('first'));
  await packs.load('b', Effect.succeed('second'));

  expect(packs.get('a')).toBe('first');

  await packs.load('c', Effect.succeed('third'));

  expect(packs.get('b')).toBeNull();
  expect(evicted).toEqual(['b']);
});

test('interrupting one view detaches its waiter and preserves the shared transport', async () => {
  const late = Promise.withResolvers<string>();
  const values: Array<string> = [];
  let reads = 0;
  const read = Effect.promise(async () => {
    reads++;
    return late.promise;
  });
  const program = installDataset('test-shared-view', read, (value) => {
    values.push(value);
  });
  expect(reads).toBe(0);
  const view = new AbortController();
  const detached = rejects(Effect.runPromise(program, { signal: view.signal }));
  const other = Effect.runPromise(program);
  view.abort();
  await detached;
  late.resolve('ready');
  await other;
  expect(values).toEqual(['ready']);
  expect(reads).toBe(1);
});
