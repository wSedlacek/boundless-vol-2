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
  h: number;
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

test('every Johto pin selects its own entry on the native Boundless map', () => {
  expect([grid.w, grid.h]).toEqual([256, 168]);
  expect(pixels).toHaveLength(grid.w * grid.h);
  for (const node of johto.nodes) {
    const x = Math.floor((node.x * grid.w) / johto.width);
    const y = Math.floor((node.y * grid.h) / johto.height);
    const part = grid.parts[(pixels[y * grid.w + x] ?? 0) - 1];
    expect(grid.ids[part?.n ?? -1]).toBe(node.id);
  }
});

test('Johto landmark pixels and the roads beside them select distinct guide entries', () => {
  const checks = [
    [119, 59, 'Mt. Mortar', 'zone-1222', [201, 202, 203]],
    [110, 59, 'Route 42', 'zone-1050', [163]],
    [92, 47, 'Burned Tower', 'zone-1092', [171, 172]],
    [102, 47, 'Bell Tower', 'zone-1207', [188, 189, 190, 191, 192, 193, 194, 195, 196]],
    [131, 79, 'Sprout Tower', 'zone-1107', [173, 174]],
    [110, 149, 'Slowpoke Well', 'zone-1123', [179, 180]],
    [77, 89, 'Olivine Lighthouse', 'zone-1062', []],
    [185, 49, "Dragon's Den", 'zone-1182', [185]],
    [146, 89, 'Dark Cave (South)', 'zone-1225', [204]],
    [164, 109, 'Dark Cave (South)', 'zone-1225', [204]],
    [173, 72, 'Dark Cave (North)', 'enc-card-205', [205]],
    [119, 139, 'Union Cave', 'zone-1113', [175, 176, 177]],
    [92, 149, 'Ilex Forest', 'zone-1120', [178]],
    [56, 119, 'Whirl Islands', 'zone-1250', [214, 215, 216, 217]],
    [200, 129, 'Tohjo Falls', 'zone-1218', [187]],
    [190, 129, 'Route 27', 'zone-1178', [207]],
    [217, 89, 'Mt. Silver', 'zone-617', [137, 138, 139, 140, 141, 142, 143, 144]],
    [231, 89, 'Route 28', 'zone-1234', [212]],
    [245, 69, 'Indigo Plateau', 'zone-1180', []],
    [245, 89, 'Johto Victory Road', 'zone-1219', [198, 199, 200]],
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
