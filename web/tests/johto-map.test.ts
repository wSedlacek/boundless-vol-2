import { expect, test } from 'bun:test';
import { readFileSync } from 'node:fs';
import type { WorldMapDataset } from '../src/lib/extras-data';

function extra(name: string) {
  return JSON.parse(readFileSync(new URL(`../public/extras/${name}.json`, import.meta.url), 'utf8'));
}

const {
  regions: { johto, unova },
} = extra('world_map') as WorldMapDataset;
const grid = extra('johto_town_map_hit') as {
  w: number;
  hit: number[];
  parts: { n: number }[];
  ids: string[];
};
const pixels: number[] = [];
for (let i = 0; i < grid.hit.length; i += 2) {
  for (let n = grid.hit[i + 1] ?? 0; n > 0; n--) {
    pixels.push(grid.hit[i] ?? 0);
  }
}

test('Johto landmark pixels and the roads beside them select distinct guide entries', () => {
  const checks = [
    [115, 59, 'Mt. Mortar', 'zone-1222', [201, 202, 203]],
    [108, 59, 'Route 42', 'zone-1050', [163]],
    [91, 51, 'Burned Tower', 'zone-1092', [171, 172]],
    [99, 51, 'Bell Tower', 'zone-1207', [188, 189, 190, 191, 192, 193, 194, 195, 196]],
    [123, 75, 'Sprout Tower', 'zone-1107', [173, 174]],
    [107, 131, 'Slowpoke Well', 'zone-1123', [179, 180]],
    [75, 83, 'Olivine Lighthouse', 'zone-1062', []],
    [171, 51, "Dragon's Den", 'zone-1182', [185]],
    [139, 83, 'Dark Cave (South)', 'zone-1225', [204]],
    [155, 99, 'Dark Cave (South)', 'zone-1225', [204]],
    [163, 67, 'Dark Cave (North)', 'enc-card-205', [205]],
    [115, 123, 'Union Cave', 'zone-1113', [175, 176, 177]],
    [91, 131, 'Ilex Forest', 'zone-1120', [178]],
    [59, 107, 'Whirl Islands', 'zone-1250', [214, 215, 216, 217]],
    [187, 115, 'Tohjo Falls', 'zone-1218', [187]],
    [180, 115, 'Route 27', 'zone-1178', [207]],
    [203, 83, 'Mt. Silver', 'zone-617', [137, 138, 139, 140, 141, 142, 143, 144]],
    [215, 83, 'Route 28', 'zone-1234', [212]],
    [227, 67, 'Indigo Plateau', 'zone-1180', []],
    [227, 79, 'Johto Victory Road', 'zone-1219', [198, 199, 200]],
  ] as const;
  for (const [x, y, name, anchor, encIds] of checks) {
    const part = grid.parts[(pixels[y * grid.w + x] ?? 0) - 1];
    const id = grid.ids[part?.n ?? -1];
    expect(johto.nodes.find((node) => node.id === id)).toMatchObject({ name, anchor, encIds: [...encIds] });
  }
});

test('Unova map pins use guide zones and cannot collect similarly numbered Johto routes', () => {
  const johtoTables = new Set(johto.nodes.flatMap((node) => node.encIds));
  const nodes = new Map(unova.nodes.map((node) => [node.id, node]));
  expect(nodes.get('r4')).toMatchObject({ anchor: 'zone-32601', encIds: [104, 105], mapKeys: ['32601', '326'] });
  expect(nodes.get('r5')?.mapKeys).toEqual(['329']);
  expect(nodes.get('castelia')?.anchor).toBe('zone-500');
  expect(nodes.get('nimbasa')?.anchor).toBe('zone-62');
  for (const node of unova.nodes) {
    expect(node.encIds.filter((id) => johtoTables.has(id))).toEqual([]);
  }
});
