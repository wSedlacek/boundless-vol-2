import { test, expect } from 'bun:test';
import { IDBFactory } from 'fake-indexeddb';
import { Effect } from 'effect';
import { migrateGuideStorage, STORAGE_KEYS } from '../src/lib/storage';
import { VaultStorage, listSnapshots, readSnapshot, deleteSnapshot } from '../src/lib/save-vault';

test('guide migration preserves current preferences and respects subsequent deletions', () => {
  const values = new Map([
    ['bb2_vol2_tracker_v1', '{"vol3-route-A":1,"v3-lm-b":1}'],
    ['bb2_vol2_profile_v1', 'old'],
    [STORAGE_KEYS.profile, 'current'],
  ]);
  const storage = {
    getItem: (key: string) => values.get(key) ?? null,
    setItem: (key: string, value: string) => {
      values.set(key, value);
    },
  };
  migrateGuideStorage(storage);
  expect(values.get(STORAGE_KEYS.profile)).toBe('current');
  expect(values.get(STORAGE_KEYS.tracker)).toBe('{"unwritten-route-A":1,"uw-lm-b":1}');
  values.delete(STORAGE_KEYS.profile);
  migrateGuideStorage(storage);
  expect(values.has(STORAGE_KEYS.profile)).toBe(false);
});

test('two tabs recover pinned backups once without overwriting current IDs', async () => {
  const factory = new IDBFactory();
  for (const name of ['bb2_vol2_save_backups_v1', 'pokemon_unwritten_save_backups_v1']) {
    await new Promise<void>((resolve, reject) => {
      const req = factory.open(name, 2);
      req.onupgradeneeded = () => {
        const store = req.result.createObjectStore('saves', { keyPath: 'id', autoIncrement: true });
        store.createIndex('owner', 'owner');
        store.add({ trainer: name, pinned: true, ts: 1, badges: 0, label: 'a.sav', data: new Uint8Array([42]) });
      };
      req.onerror = () => reject(req.error);
      req.onsuccess = () => {
        req.result.close();
        resolve();
      };
    });
  }
  const run = <A>(e: Effect.Effect<A, unknown>) =>
    Effect.runPromise(e.pipe(Effect.provideService(VaultStorage, () => factory)));
  const lists = await Promise.all([run(listSnapshots), run(listSnapshots)]);
  for (const list of lists) {
    expect(list).toHaveLength(2);
  }
  expect((await run(readSnapshot(1)))?.trainer).toBe('pokemon_unwritten_save_backups_v1');
  expect(await run(readSnapshot(2))).toMatchObject({
    trainer: 'bb2_vol2_save_backups_v1',
    pinned: true,
    data: new Uint8Array([42]),
  });
  await run(deleteSnapshot(2));
  expect(await run(listSnapshots)).toHaveLength(1);
});

test('first use without a legacy vault leaves no empty legacy database', async () => {
  const factory = new IDBFactory();
  expect(await Effect.runPromise(listSnapshots.pipe(Effect.provideService(VaultStorage, () => factory)))).toEqual([]);
  expect((await factory.databases()).map((d) => d.name)).toEqual(['pokemon_unwritten_save_backups_v1']);
});

test('migration retains Act I progress and stable chapter identifiers', () => {
  const values = new Map([
    ['bb2_vol2_profile_v1', '{"trainer":"Hilbert","vol3":{"era":"bw1"}}'],
    ['bb2_vol2_tracker_v1', '{"boss:vol3-boss-A":1,"obj:v3-ch-1:1":1}'],
  ]);
  migrateGuideStorage({
    getItem: (key) => values.get(key) ?? null,
    setItem: (key, value) => {
      values.set(key, value);
    },
  });
  expect(JSON.parse(values.get(STORAGE_KEYS.profile) ?? 'null')).toEqual({
    trainer: 'Hilbert',
    unwritten: { era: 'bw1' },
  });
  expect(JSON.parse(values.get(STORAGE_KEYS.tracker) ?? 'null')).toEqual({
    'boss:unwritten-boss-A': 1,
    'obj:v3-ch-1:1': 1,
  });
});
