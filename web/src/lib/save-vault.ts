import { VOL3_SAVE_SIZE } from './profile/save-format';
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

const open = Effect.flatMap(VaultStorage, (storage) =>
  Effect.callback<IDBDatabase, VaultFailure>((resume, signal) => {
    try {
      const request = storage().open('bb2_vol2_save_backups_v1', 2);
      request.onupgradeneeded = () => {
        if (!request.result.objectStoreNames.contains(storeName)) {
          request.result.createObjectStore(storeName, { keyPath: 'id', autoIncrement: true });
        }
        request.transaction?.objectStore(storeName).createIndex('owner', 'owner');
      };
      request.onerror = () => resume(Effect.fail(new VaultFailure({ cause: request.error })));
      request.onsuccess = () => {
        // An IDB open cannot be aborted once scheduled.
        if (signal.aborted) {
          request.result.close();
        } else {
          resume(Effect.succeed(request.result));
        }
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
    const old: Array<number> = [];
    let inserted = false;
    cursor.onsuccess = () => {
      const entry = cursor.result;
      if (!entry) {
        for (const key of old.slice(limit - 1)) {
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
          old.push(row.id);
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
    const { id, ts, label, trainer, badges, badgeTotal, tid, owner, caught, pinned, data } = entry.value as Snapshot;
    rows.push({
      id,
      ts,
      label,
      trainer,
      badges,
      badgeTotal: badgeTotal ?? (data.byteLength === VOL3_SAVE_SIZE ? 24 : 16),
      tid,
      owner,
      caught,
      pinned,
    });
    entry.continue();
  };
  return () => rows;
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
