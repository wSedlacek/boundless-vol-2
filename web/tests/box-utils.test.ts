import { describe, expect, it } from 'bun:test';
import { buildSingleBoxGrid, countPerfectIvs, filterAndSortBoxMons, flattenBoxes } from '../src/lib/box-utils';
import type { BoxEntry } from '../src/lib/box-utils';

const MOCK_BOXES: Record<number, BoxEntry> = {
  0: {
    name: 'Starters',
    mons: [
      { species: 497, slot: 0, level: 52, shiny: false, heldItem: 234, ivs: [31, 31, 31, 31, 20, 31] },
      { species: 445, slot: 5, level: 68, shiny: true, heldItem: 0, ivs: [31, 31, 31, 31, 31, 31], nickname: 'Chompy' },
      { species: 133, slot: 14, level: 1, egg: true, heldItem: 0, ivs: [10, 10, 10, 10, 10, 10] },
    ],
  },
  2: {
    name: 'Competitive',
    mons: [{ species: 248, slot: 29, level: 60, shiny: false, heldItem: 220, ivs: [31, 31, 28, 12, 31, 25] }],
  },
};

const MOCK_META: Record<
  number,
  { name: string; types: Array<number>; itemName: string; abilityName: string; moveNames: Array<string> }
> = {
  497: { name: 'Serperior', types: [4], itemName: 'Leftovers', abilityName: 'Contrary', moveNames: ['Leaf Storm'] },
  445: {
    name: 'Garchomp',
    types: [14, 8],
    itemName: '',
    abilityName: 'Rough Skin',
    moveNames: ['Earthquake', 'Outrage'],
  },
  133: { name: 'Eevee', types: [0], itemName: '', abilityName: 'Adaptability', moveNames: ['Tackle'] },
  248: {
    name: 'Tyranitar',
    types: [12, 15],
    itemName: 'Choice Band',
    abilityName: 'Sand Stream',
    moveNames: ['Crunch'],
  },
};

const resolve = (m: { species: number }) =>
  MOCK_META[m.species] || { name: `#${m.species}`, types: [], itemName: '', abilityName: '', moveNames: [] };

describe('PC Box Inspector utilities', () => {
  it('flattens 40 boxes and computes accurate occupancy and summary metrics', () => {
    const { allMons, stats } = flattenBoxes(MOCK_BOXES, 40);

    expect(allMons.length).toBe(4);
    expect(stats.totalStored).toBe(4);
    expect(stats.occupiedBoxes).toBe(2);
    expect(stats.shinies).toBe(1);
    expect(stats.eggs).toBe(1);
    expect(stats.holdingItem).toBe(2);
    expect(stats.perBoxCounts[0]).toBe(3);
    expect(stats.perBoxCounts[1]).toBe(0);
    expect(stats.perBoxCounts[2]).toBe(1);
  });

  it('preserves exact 30-slot positions in single-box 6x5 grid', () => {
    const { allMons } = flattenBoxes(MOCK_BOXES, 40);
    const grid = buildSingleBoxGrid(allMons, 0);

    expect(grid.length).toBe(30);
    expect(grid[0]?.species).toBe(497);
    expect(grid[1]).toBeNull();
    expect(grid[5]?.species).toBe(445);
    expect(grid[14]?.egg).toBe(true);
    expect(grid[29]).toBeNull();
  });

  it('filters by query, type, shiny, held item, egg mode, and perfect IV count', () => {
    const { allMons } = flattenBoxes(MOCK_BOXES, 40);

    expect(countPerfectIvs([31, 31, 31, 31, 20, 31])).toBe(5);

    const byMove = filterAndSortBoxMons(
      allMons,
      {
        boxFilter: 'all',
        query: 'earthquake',
        typeIdx: -1,
        shinyOnly: false,
        itemOnly: false,
        eggFilter: 'all',
        minPerfectIvs: 0,
        sort: 'box',
      },
      resolve,
    );

    expect(byMove.map((m) => m.species)).toEqual([445]);

    const highIvsNoEgg = filterAndSortBoxMons(
      allMons,
      {
        boxFilter: 'all',
        query: '',
        typeIdx: -1,
        shinyOnly: false,
        itemOnly: false,
        eggFilter: 'hide',
        minPerfectIvs: 5,
        sort: 'ivs',
      },
      resolve,
    );

    expect(highIvsNoEgg.map((m) => m.species)).toEqual([445, 497]);

    const itemsOnly = filterAndSortBoxMons(
      allMons,
      {
        boxFilter: 'all',
        query: '',
        typeIdx: -1,
        shinyOnly: false,
        itemOnly: true,
        eggFilter: 'all',
        minPerfectIvs: 0,
        sort: 'level',
      },
      resolve,
    );

    expect(itemsOnly.map((m) => m.species)).toEqual([248, 497]);

    const eggsOnly = filterAndSortBoxMons(
      allMons,
      {
        boxFilter: 'all',
        query: '',
        typeIdx: -1,
        shinyOnly: false,
        itemOnly: false,
        eggFilter: 'only',
        minPerfectIvs: 0,
        sort: 'box',
      },
      resolve,
    );

    expect(eggsOnly.map((m) => m.species)).toEqual([133]);
  });

  it('sorts by dex number with eggs last', () => {
    const { allMons } = flattenBoxes(MOCK_BOXES, 40);

    const sorted = filterAndSortBoxMons(
      allMons,
      {
        boxFilter: 'all',
        query: '',
        typeIdx: -1,
        shinyOnly: false,
        itemOnly: false,
        eggFilter: 'all',
        minPerfectIvs: 0,
        sort: 'dex',
      },
      resolve,
    );

    expect(sorted.map((m) => m.species)).toEqual([248, 445, 497, 133]);
  });
});
