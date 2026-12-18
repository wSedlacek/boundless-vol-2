import { createContext } from 'svelte';
import { isSpritePackReady } from './assets';
import { ABILITIES_DB, DEX_IDX, ITEMS_DB, MOVES } from './data';

export function methodologyAssets() {
  const moves = new Map<string, { id: number; type: number; category: number }>();
  for (const [id, [name, type, category]] of Object.entries(MOVES)) {
    moves.set(name, { id: Number(id), type, category });
  }
  return {
    sprites: isSpritePackReady(),
    pokemon: new Map(DEX_IDX.map((mon) => [mon.n, mon])),
    items: new Set(Object.keys(ITEMS_DB)),
    abilities: new Set(Object.keys(ABILITIES_DB)),
    moves,
  };
}
export const [useMethodologyAssets, provideMethodologyAssets] =
  createContext<() => ReturnType<typeof methodologyAssets> | undefined>();
