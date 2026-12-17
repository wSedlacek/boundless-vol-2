import { readFileSync } from 'node:fs';
import { expect, test } from 'bun:test';
import meta from '../src/generated/meta.json';

type Pin = { k: string; iz?: number; tz?: number };
type MapEntry = { t: string; int?: number; p: Pin[] };
const { MAPS_META: maps }: { MAPS_META: Record<string, MapEntry> } = JSON.parse(
  readFileSync(new URL('../public/' + meta.data.core, import.meta.url), 'utf8'),
);

function destinations(zone: number, kind: 'interior' | 'warp') {
  return maps[zone]!.p.filter((p) => p.k === kind).map((p) => (kind === 'warp' ? p.tz : p.iz));
}

test('Aspertia Gate opens from both sides and exits to both maps', () => {
  expect(maps[438]!.t).toBe('Aspertia Gate');
  for (const side of [427, 437]) {
    expect(destinations(side, 'interior')).toContain(438);
    expect(destinations(438, 'warp')).toContain(side);
  }
});

test('gate exits land on the adjacent sections of split routes', () => {
  expect(destinations(447, 'warp')).toContain(44_602);
  expect(destinations(51, 'warp')).toContain(32_601);
  expect(destinations(51, 'warp')).toContain(32);
  expect(destinations(37_402, 'interior')).toContain(375);
  expect(destinations(375, 'warp')).toContain(37_402);
});

test('Centers and houses without pickups have packed maps and doors', () => {
  for (const [town, center] of [
    [427, 435],
    [439, 443],
    [1034, 1102],
  ] as const) {
    expect(destinations(town, 'interior')).toContain(center);
    expect(destinations(center, 'warp')).toContain(town);
    expect(maps[center]!.t).toBe('Pokémon Center');
  }
  expect(maps[41]!.t).toBe('Castelia Pokémon Center'); // Castelia uses a separate directory.
  expect(destinations(427, 'interior')).toContain(429);
  expect(destinations(429, 'interior')).toContain(430);
  for (const map of Object.values(maps)) {
    for (const pin of map.p.filter((p) => p.k === 'interior')) {
      expect(maps[String(pin.iz)]?.int).toBe(1);
      expect(meta.mapKeys).toContain(String(pin.iz));
    }
  }
});
