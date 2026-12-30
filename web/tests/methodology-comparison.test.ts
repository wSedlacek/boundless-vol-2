import { expect, test } from 'bun:test';
import { axis, games, labels, measures, studies } from '../src/lib/methodology-comparison';

test('team pressure uses comparable samples and holds Unwritten and Boundless Black 2 out of the reference medians', () => {
  expect(studies.filter((row) => !row.sets[1]).map((row) => row.name)).toEqual(['Emerald Kaizo · Normal']);
  expect(games[0]!.route[0]).toBeCloseTo((1196 + 297 + 190 + 95) / 478, 10);
  expect(games[0]!.boss[0]).toBeCloseTo((219 + 204 + 51 + 31) / 45, 10);
  const unwrittenChallenge = games.find((game) => game.name === 'Unwritten · Challenge')!;
  expect(unwrittenChallenge.route[0]).toBeCloseTo((1197 + 337 + 201 + 97) / 478, 10);
  expect(unwrittenChallenge.boss[0]).toBeCloseTo(557 / 45, 10);
  const boundless = games.find((game) => game.name === 'Boundless Black 2 · Challenge')!;
  expect(boundless.boss[0]).toBeCloseTo(557 / 45, 10);
  expect(boundless.route[0]).toBeCloseTo(1910 / 478, 10);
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
  expect(base[1]!.boss[2]).toBeCloseTo(217 / 45, 10);
  expect(games.filter((game) => game.unwritten).map((game) => game.name)).toEqual([
    'Unwritten · Normal',
    'Unwritten · Challenge',
  ]);
});
