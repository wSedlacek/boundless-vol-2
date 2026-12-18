type Box = Readonly<{ x: number; y: number; width: number; height: number }>;
type Marker = Box & Readonly<{ warp: boolean }>;

const gap = 2;

function touches(a: Box, b: Box): boolean {
  return Math.abs(a.x - b.x) < (a.width + b.width) / 2 + gap && Math.abs(a.y - b.y) < (a.height + b.height) / 2 + gap;
}

// The nearest free center lies on the original axes or along a blocking edge.
function nearestFree(pin: Box, occupied: readonly Box[], width: number, height: number): Box | undefined {
  const xs = [pin.x];
  const ys = [pin.y];
  for (const box of occupied) {
    const dx = (box.width + pin.width) / 2 + gap;
    const dy = (box.height + pin.height) / 2 + gap;
    xs.push(box.x - dx, box.x + dx);
    ys.push(box.y - dy, box.y + dy);
  }
  let best: Box | undefined;
  let distance = Infinity;
  for (const x of xs) {
    if (x < pin.width / 2 || x > width - pin.width / 2) continue;
    const dx2 = (x - pin.x) ** 2;
    if (dx2 >= distance) continue;
    for (const y of ys) {
      if (y < pin.height / 2 || y > height - pin.height / 2) continue;
      const d = dx2 + (y - pin.y) ** 2;
      if (d >= distance) continue;
      const candidate = { ...pin, x, y };
      if (occupied.some((box) => touches(candidate, box))) continue;
      best = candidate;
      distance = d;
    }
  }
  return best;
}

export function placeMarkers(
  markers: readonly Marker[],
  width: number,
  height: number,
  controls: readonly Box[] = [],
): Box[] {
  const occupied = [...controls];
  const result = new Map<Marker, Box>();
  const displaced: Marker[] = [];
  // Reserve every available tile before placing any displaced labels.
  for (const marker of [...markers].sort((a, b) => Number(b.warp) - Number(a.warp))) {
    const box = {
      ...marker,
      x: Math.max(marker.width / 2, Math.min(width - marker.width / 2, marker.x)),
      y: Math.max(marker.height / 2, Math.min(height - marker.height / 2, marker.y)),
    };
    if (occupied.some((other) => touches(box, other))) {
      displaced.push(marker);
      continue;
    }
    occupied.push(box);
    result.set(marker, box);
  }
  const dots = displaced.map(({ x, y }) => ({ x, y, width: 7, height: 7 }));
  for (const marker of displaced) {
    const box =
      nearestFree(marker, [...occupied, ...dots], width, height) ?? nearestFree(marker, occupied, width, height);
    if (box) {
      occupied.push(box);
      result.set(marker, box);
    }
  }
  return markers.map((marker) => result.get(marker) ?? marker);
}
