import { Clock, Context, Data, Effect } from 'effect';

export interface Snapshot {
  readonly id: number;
  readonly ts: number;
  readonly trainer: string;
  readonly tid?: number | null | undefined;
  readonly owner?: string | undefined;
  readonly caught?: number | undefined;
  readonly pinned?: boolean | undefined;
  readonly badges: number;
  readonly badgeTotal?: number;
  readonly label: string;
  readonly data: Uint8Array;
}

export class VaultFailure extends Data.TaggedError('VaultFailure')<{ readonly cause: unknown }> {}

const storeName = 'saves';
const limit = 20;
export const VaultStorage = Context.Reference<() => IDBFactory>('guide/VaultStorage', {
  defaultValue: () => () => globalThis.indexedDB,
});

const legacyName = 'bb2_vol2_save_backups_v1';
const migrations = 'migrations';

function readRequest<T>(request: IDBRequest<T>) {
  return new Promise<T>((resolve, reject) => {
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

async function importLegacyVault(factory: IDBFactory, db: IDBDatabase) {
  if (await readRequest(db.transaction(migrations).objectStore(migrations).get(legacyName))) {
    return;
  }
  const request = factory.open(legacyName);
  let missing = false;
  request.onupgradeneeded = () => {
    missing = true;
    request.transaction?.abort();
  };
  let legacy: IDBDatabase | undefined;
  try {
    legacy = await readRequest(request);
  } catch (error) {
    if (!missing) {
      throw error;
    }
  }
  try {
    // A pinned history can exceed available RAM. Copy one save at a time and
    // commit its source ID with the bytes, so retries and concurrent tabs agree.
    if (legacy) {
      const keys = await readRequest(legacy.transaction(storeName).objectStore(storeName).getAllKeys());
      for (const key of keys) {
        const row: Snapshot | undefined = await readRequest(
          legacy.transaction(storeName).objectStore(storeName).get(key),
        );
        if (row) {
          await importSnapshot(db, row);
        }
      }
    }
    await readRequest(db.transaction(migrations, 'readwrite').objectStore(migrations).put(true, legacyName));
  } finally {
    legacy?.close();
  }
}

function importSnapshot(db: IDBDatabase, { id, ...row }: Snapshot) {
  return new Promise<void>((resolve, reject) => {
    const tx = db.transaction([migrations, storeName], 'readwrite');
    tx.oncomplete = () => resolve();
    tx.onabort = () => reject(tx.error);
    const marks = tx.objectStore(migrations);
    const checked = marks.get(id);
    checked.onsuccess = () => {
      if (!checked.result) {
        tx.objectStore(storeName).add(row);
        marks.put(true, id);
      }
    };
  });
}

const open = Effect.flatMap(VaultStorage, (storage) =>
  Effect.callback<IDBDatabase, VaultFailure>((resume, signal) => {
    try {
      const factory = storage();
      const request = factory.open('pokemon_unwritten_save_backups_v1', 3);
      request.onupgradeneeded = () => {
        if (!request.result.objectStoreNames.contains(storeName)) {
          request.result.createObjectStore(storeName, { keyPath: 'id', autoIncrement: true });
        }
        const store = request.transaction?.objectStore(storeName);
        if (store && !store.indexNames.contains('owner')) {
          store.createIndex('owner', 'owner');
        }
        request.result.createObjectStore(migrations);
      };
      request.onerror = () => resume(Effect.fail(new VaultFailure({ cause: request.error })));
      async function prepare(db: IDBDatabase) {
        try {
          if (!signal.aborted) {
            await importLegacyVault(factory, db);
          }
          if (signal.aborted) {
            db.close();
          } else {
            resume(Effect.succeed(db));
          }
        } catch (error) {
          db.close();
          resume(Effect.fail(new VaultFailure({ cause: error })));
        }
      }
      request.onsuccess = () => {
        void prepare(request.result);
      };
    } catch (error) {
      resume(Effect.fail(new VaultFailure({ cause: error })));
    }
  }),
);

// Keep request registration synchronous inside a transaction. Browsers may commit
// as soon as control returns to the event loop with no pending requests.
function transaction<A>(mode: IDBTransactionMode, start: (store: IDBObjectStore) => () => A) {
  return Effect.scoped(
    Effect.flatMap(
      Effect.acquireRelease(open, (db) => Effect.sync(() => db.close()), { interruptible: true }),
      (db) =>
        Effect.callback<A, VaultFailure>((resume) => {
          try {
            const tx = db.transaction(storeName, mode);
            tx.onabort = () => resume(Effect.fail(new VaultFailure({ cause: tx.error })));
            const result = start(tx.objectStore(storeName));
            tx.oncomplete = () => resume(Effect.succeed(result()));
            return Effect.sync(() => {
              try {
                tx.abort();
              } catch {
                /* Already committed. */
              }
            });
          } catch (error) {
            resume(Effect.fail(new VaultFailure({ cause: error })));
            return;
          }
        }),
    ),
  );
}

export const saveSnapshot = Effect.fn('vault.save')(function* (snapshot: Omit<Snapshot, 'id' | 'ts'>) {
  const ts = yield* Clock.currentTimeMillis;
  return yield* transaction('readwrite', (store) => {
    const cursor = snapshot.owner
      ? store.index('owner').openCursor(snapshot.owner, 'prev')
      : store.openCursor(null, 'prev');
    const old: Array<Pick<Snapshot, 'ts' | 'id'>> = [];
    let inserted = false;
    cursor.onsuccess = () => {
      const entry = cursor.result;
      if (!entry) {
        old.sort((a, b) => b.ts - a.ts);
        for (const { id: key } of old.slice(limit - 1)) {
          store.delete(key);
        }
        store.add({ ...snapshot, ts });
        inserted = true;
        return;
      }
      const row = entry.value as Snapshot;
      if (row.owner === snapshot.owner && row.trainer === snapshot.trainer) {
        if (row.data.length === snapshot.data.length && row.data.every((byte, i) => byte === snapshot.data[i])) {
          return;
        }
        if (!row.pinned) {
          old.push({ id: row.id, ts: row.ts });
        }
      }
      entry.continue();
    };
    return () => inserted;
  });
});

export const listSnapshots = transaction('readonly', (store) => {
  // Leave the save bytes in IndexedDB when rendering the list.
  const rows: Array<Omit<Snapshot, 'data'>> = [];
  const cursor = store.openCursor(null, 'prev');
  cursor.onsuccess = () => {
    const entry = cursor.result;
    if (!entry) {
      return;
    }
    const { id, ts, label, trainer, badges, badgeTotal, tid, owner, caught, pinned } = entry.value as Snapshot;
    rows.push({
      id,
      ts,
      label,
      trainer,
      badges,
      badgeTotal: badgeTotal ?? 24,
      tid,
      owner,
      caught,
      pinned,
    });
    entry.continue();
  };
  return () => rows.sort((a, b) => b.ts - a.ts);
});

export const readSnapshot = (id: number) =>
  transaction('readonly', (store) => {
    const read = store.get(id);
    return () => read.result as Snapshot | undefined;
  });

export const deleteSnapshot = (id: number) =>
  transaction('readwrite', (store) => {
    store.delete(id);
    return () => undefined;
  });

export const togglePin = (id: number) =>
  transaction('readwrite', (store) => {
    const read = store.get(id);
    read.onsuccess = () => {
      const row = read.result as Snapshot | undefined;
      if (row) {
        store.put({ ...row, pinned: !row.pinned });
      }
    };
    return () => undefined;
  });

export const vaultArchive = Effect.gen(function* () {
  const { zipSync } = yield* Effect.promise(() => import('fflate'));
  const files: Record<string, Uint8Array> = {};
  const rows = yield* listSnapshots;
  for (const row of rows) {
    const snapshot = yield* readSnapshot(row.id);
    if (!snapshot) {
      return yield* new VaultFailure({ cause: 'Snapshot changed' });
    }
    const trainer = row.trainer.replaceAll(/[^a-z0-9_-]/gi, '_');
    const ext = row.label.toLowerCase().endsWith('.dsv') ? 'dsv' : 'sav';
    files[`${trainer}-${row.id}.${ext}`] = snapshot.data;
  }
  files['index.json'] = new TextEncoder().encode(JSON.stringify(rows, null, 2));
  return zipSync(files, { level: 0 });
});
