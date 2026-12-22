import type { FacilitiesDataset, FacilityTrainer } from './extras-data';

const sizes = [1, 1, 1, 1, 1, 2, 3, 2, 3, 4];
export const towerNames = {
  en: { black: 'Black Tower', white: 'White Treehollow' },
  fr: { black: 'Tour Noire', white: 'Arbre Creux Blanc' },
  it: { black: 'Torre Nera', white: 'Cavità Bianca' },
  es: { black: 'Torre Negra', white: 'Cavernogal Blanco' },
  ja: { black: '黒の摩天楼', white: '白の樹洞' },
};
export const towerKeys = ['black', 'white'] as const;
let first = 0;
export const floors = sizes.map((size, index) => {
  const start = first;
  first += size;
  return { index, start, size, floor: 'F' + (start + 1) + (size > 1 ? '–' + first : '') };
});

export type TowerPool = NonNullable<FacilitiesDataset['towerPool']>;
export function towerAreas(pool: TowerPool) {
  return new Map(
    towerKeys.flatMap((key) => {
      return floors.map((area) => {
        const { index } = area;
        const white = key === 'white';
        // Black 2 uses the alternate final trainer for the other city's dungeon.
        const id = white && index === 9 ? 504 : (white ? 183 : 184) + 2 * index;
        const trainers = pool.filter(([, side, mask]) => side === Number(white) && mask & (1 << index));
        return ['tr-' + id, { ...area, key, trainers }] as const;
      });
    }),
  );
}

type TowerArea = (typeof floors)[number] & { key: (typeof towerKeys)[number]; trainers: TowerPool };
export type FacilityRow = FacilityTrainer & { area?: TowerArea; matchedPool?: boolean };
