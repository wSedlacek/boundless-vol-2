import { expect, test } from 'bun:test';
import { axis, games, labels, measures, studies } from '../src/lib/methodology-comparison';

test('team pressure uses comparable samples and holds Unwritten and Boundless Black 2 out of the reference medians', () => {
  expect(studies.filter((row) => !row.sets[1]).map((row) => row.name)).toEqual(['Emerald Kaizo · Normal']);
  const [normal, challenge] = games;
  expect(normal!.route[0]).toBeCloseTo((2508 + 808 + 247 + 178) / 974, 8);
  expect(normal!.boss[0]).toBeCloseTo((362 + 340 + 71 + 52) / 76, 8);
  expect(challenge!.route[0]).toBeCloseTo((2508 + 859 + 263 + 179) / 974, 8);
  expect(challenge!.boss[0]).toBeCloseTo((384 + 369 + 79 + 54) / 76, 8);
  expect(axis('route', 0).median).toBeCloseTo((4.01348 + 4.11474) / 2, 5);
  expect(axis('boss', 0).median).toBeCloseTo((8.6386 + 9.3342) / 2, 5);
});

test('all five views keep labels separate and in bounds even on narrow phones', () => {
  for (const metric of measures.keys()) {
    const x = axis('route', metric);
    const y = axis('boss', metric);
    for (const width of [165, 230, 500, 900]) {
      const dots = labels(x.positions, y.positions, width, 392);
      expect(dots).toHaveLength(games.length);
      for (const [i, dot] of dots.entries()) {
        expect(Math.min(dot.x, width - dot.x, dot.y, 392 - dot.y)).toBeGreaterThanOrEqual(12);
        for (const other of dots.slice(0, i)) {
          expect(Math.hypot(other.x - dot.x, other.y - dot.y)).toBeGreaterThanOrEqual(29);
        }
      }
    }
  }
});

test('Boundless Black 2 is a matched baseline and stays separate from Unwritten and other hacks', () => {
  const base = games.filter((game) => game.baseline);
  expect(base.map((game) => game.name)).toEqual(['Boundless Black 2 · Normal', 'Boundless Black 2 · Challenge']);
  expect(base[0]!.route).toEqual(base[1]!.route);
  expect(base[1]!.boss[2]).toBeCloseTo(308 / 62, 8);
  expect(games.filter((game) => game.name.startsWith('Unwritten')).map((game) => game.name)).toEqual([
    'Unwritten · Normal',
    'Unwritten · Challenge',
  ]);
});
