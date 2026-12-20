import { Effect, Stream } from 'effect';
import { loadSpritePack } from './assets';
import { loadCore, loadDex, loadDexIndex, loadTrMons, dexReady } from './data';
import { loadTutors, loadWildHeld, loadWorldMap } from './extras-data';
import { parallel } from './tasks';
import type { SearchItemAction } from './universal-search';

// Core is sufficient for a useful search. Publish optional aliases separately
// when they arrive later, without keeping the first results behind them.
const base = Effect.all(
  [Effect.ignore(loadCore), Effect.suspend(() => (dexReady ? Effect.void : Effect.ignore(loadDexIndex)))],
  parallel,
).pipe(Effect.as('base' as const));
const aliases = Effect.all([Effect.ignore(loadTutors), Effect.ignore(loadWorldMap)], parallel).pipe(
  Effect.as('aliases' as const),
);

export const searchUpdates = Effect.fn('Search.index')(function* (publish: () => void) {
  yield* Effect.forkChild(Effect.ignore(loadSpritePack));
  let baseSettled = false;
  yield* Stream.merge(Stream.fromEffect(base), Stream.fromEffect(aliases)).pipe(
    Stream.runForEach((part) =>
      Effect.sync(() => {
        if (part === 'base') {
          baseSettled = true;
        }
        if (baseSettled) {
          publish();
        }
      }),
    ),
  );
});

type NetworkNavigator = Navigator & { readonly connection?: { readonly saveData?: boolean } };

// SER interrupts the dwell timer when selection changes. Once started, reads
// share Query's cache with the real click, including in-flight requests.
export function warmSearchDetail(kind: SearchItemAction['kind']): Effect.Effect<void> {
  if ((navigator as NetworkNavigator).connection?.saveData) {
    return Effect.void;
  }

  const jobs = [Effect.ignore(loadDex)];
  switch (kind) {
    case 'trainer':
      return Effect.ignore(loadTrMons).pipe(Effect.delay('140 millis'));
    case 'dex':
      jobs.push(Effect.ignore(loadWildHeld));
      break;
    case 'move':
      break;
    default:
      return Effect.void;
  }

  return Effect.all(jobs, { ...parallel, discard: true }).pipe(Effect.delay('140 millis'));
}
