// Keep the destination and branch on the map. The key and tooltip carry the full instructions.
const destinations = new Map([
  ['North Cliffs & Lacunosa Trail', 'Lacunosa Trail'],
  ['West Trail & Celestial Tower', 'Celestial Tower Trail'],
  ['North-West Trail & Lab', 'NW Trail & Lab'],
  ['North-East Beams & Marsh', 'NE Beams & Marsh'],
  ['Reversal Mountain (Heatran Room)', 'Heatran Room'],
  ['Reversal Mountain (Outer)', 'Reversal Mt. (Outer)'],
  ['Giant Chasm (Kyurem’s Cave)', 'Kyurem’s Cave'],
  ['Nimbasa Amusement Park', 'Nimbasa Park'],
]);

export function warpLabel(label: string): string {
  const arrow = /^[→←↑↓➜]\s*/u.exec(label)?.[0] ?? '';
  const name = label.slice(arrow.length).replaceAll('\u00a0', ' ');
  const destination = /^Exit \((.+)\)$/u.exec(name)?.[1] ?? name;
  const route = /^(Route \d+) — (East|West|North|South|Upper|Lower)\b/u.exec(destination);
  if (route) {
    return `${arrow}${route[1]} ${route[2]}`;
  }

  return arrow + (destinations.get(destination) ?? destination);
}

// The exported arrow prefix often means "go to", even on westbound gates.
// Use the real warp tile, independent of the collision-adjusted marker.
export function warpAngle(x: number, y: number, label = ''): number {
  // Explicit north/south exits can sit closer to a side edge than the top or bottom.
  if (label.startsWith('↑')) return -90;
  if (label.startsWith('↓')) return 90;

  if (Math.abs(x - 50) > Math.abs(y - 50)) {
    return x < 50 ? 180 : 0;
  }

  return y < 50 ? -90 : 90;
}
