import data from '../../../research/snapshots/methodology_snapshot.json';
import { required } from './required';

// The published milestone table omits the Normal suffix for single-mode studies.
export const studies = data.routes.map(({ name, values }) => {
  const boss = data.bosses.find((row) => row.name === name || row.name === name.replace(/ · Normal$/, ''));
  return { name, sets: [values, boss?.values] };
});

export const measures = ['Team pressure', 'Party size', 'Item holders', 'Priority users', 'Pivot users'];
function scores(values: number[], boss: boolean) {
  const size = required(values[boss ? 0 : 1]);
  const items = (size * required(values[boss ? 1 : 2])) / 100;
  const priority = (size * required(values[4])) / 100;
  const pivots = (size * required(values[5])) / 100;
  return [size + items + priority + pivots, size, items, priority, pivots];
}
export const games = studies.flatMap(({ name, sets }) =>
  sets[1]
    ? [
        {
          name,
          ours: name.startsWith('Unwritten base ·'),
          unwritten: name.startsWith('Unwritten ·'),
          baseline: name.startsWith('Boundless Black 2 ·'),
          route: scores(required(sets[0]), false),
          boss: scores(sets[1], true),
        },
      ]
    : [],
);

export function axis(side: 'route' | 'boss', metric: number) {
  const values = games.map((game) => required(game[side][metric]));
  const sample = values
    .filter((_, i) => {
      const g = required(games[i]);
      return !g.ours && !g.unwritten && !g.baseline;
    })
    .sort((a, b) => a - b);
  const median =
    (required(sample[Math.floor((sample.length - 1) / 2)]) + required(sample[Math.floor(sample.length / 2)])) / 2;
  const step = Math.max(0.1, Math.ceil((Math.max(...values) - Math.min(...values)) * 2.5) / 10);
  const low = Math.max(0, Math.floor(Math.min(...values) / step) * step);
  const high = low + step * Math.ceil((Math.max(...values) - low) / step);
  const pct = (value: number) => 6 + (88 * (value - low)) / (high - low);
  return {
    median,
    split: pct(median),
    ticks: Array.from({ length: 5 }, (_, i) => low + (i * (high - low)) / 4),
    positions: values.map(pct),
  };
}

// Keep the plotted locations exact. Offset only the numbered labels, with a leader to the point.
export function labels(xs: number[], ys: number[], width: number, height: number) {
  const placed: { x: number; y: number }[] = [];
  for (const [i, x] of xs.entries()) {
    const originX = (x * width) / 100;
    const originY = ((100 - required(ys[i])) * height) / 100;
    let spot = { x: originX, y: originY };
    outer: for (let r = 0; r < 160; r += 8) {
      for (let j = 0; j < 16; j++) {
        const a = (j * Math.PI) / 8;
        const px = originX + r * Math.cos(a);
        const py = originY + r * Math.sin(a);
        if (px < 13 || px > width - 13 || py < 13 || py > height - 13) {
          continue;
        }
        if (placed.every((p) => Math.hypot(p.x - px, p.y - py) >= 29)) {
          spot = { x: px, y: py };
          break outer;
        }
      }
    }
    placed.push(spot);
  }
  return placed;
}
