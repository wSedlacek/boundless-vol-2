type Box = Readonly<{ x: number; y: number; width: number; height: number }>;
type Marker = Box & Readonly<{ warp: boolean }>;

const gap = 2;

function touches(a: Box, b: Box): boolean {
  return Math.abs(a.x - b.x) < (a.width + b.width) / 2 + gap && Math.abs(a.y - b.y) < (a.height + b.height) / 2 + gap;
}

// The nearest free center lies on the original axes or along a blocking edge.
function nearestFree(pin: Box, occupied: readonly Box[], width: number, height: number): Box | undefined {
  const halfW = pin.width / 2;
  const halfH = pin.height / 2;
  const maxX = width - halfW;
  const maxY = height - halfH;
  if (halfW > maxX || halfH > maxY) {
    return undefined;
  }

  const xSet = new Set<number>();
  const ySet = new Set<number>();
  if (pin.x >= halfW && pin.x <= maxX) {
    xSet.add(pin.x);
  }
  if (pin.y >= halfH && pin.y <= maxY) {
    ySet.add(pin.y);
  }

  for (const box of occupied) {
    const dx = (box.width + pin.width) / 2 + gap;
    const dy = (box.height + pin.height) / 2 + gap;
    const lx = box.x - dx;
    const rx = box.x + dx;
    if (lx >= halfW && lx <= maxX) {
      xSet.add(lx);
    }
    if (rx >= halfW && rx <= maxX) {
      xSet.add(rx);
    }
    const ty = box.y - dy;
    const by = box.y + dy;
    if (ty >= halfH && ty <= maxY) {
      ySet.add(ty);
    }
    if (by >= halfH && by <= maxY) {
      ySet.add(by);
    }
  }

  if (xSet.size === 0 || ySet.size === 0) {
    return undefined;
  }
  const xs = Array.from(xSet).sort((a, b) => Math.abs(a - pin.x) - Math.abs(b - pin.x));
  const ys = Array.from(ySet).sort((a, b) => Math.abs(a - pin.y) - Math.abs(b - pin.y));

  let bestX = 0;
  let bestY = 0;
  let distance = Infinity;
  let found = false;
  const blocking: Box[] = [];

  for (const x of xs) {
    const dx = x - pin.x;
    const dx2 = dx * dx;
    if (dx2 >= distance) {
      break;
    }

    blocking.length = 0;
    for (const box of occupied) {
      if (Math.abs(x - box.x) < (pin.width + box.width) / 2 + gap) {
        blocking.push(box);
      }
    }

    for (const y of ys) {
      const dy = y - pin.y;
      const d = dx2 + dy * dy;
      if (d >= distance) {
        break;
      }

      let hit = false;
      for (const box of blocking) {
        if (Math.abs(y - box.y) < (pin.height + box.height) / 2 + gap) {
          hit = true;
          break;
        }
      }
      if (hit) {
        continue;
      }

      bestX = x;
      bestY = y;
      distance = d;
      found = true;
      break;
    }
  }

  return found ? { ...pin, x: bestX, y: bestY } : undefined;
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
  const occupiedWithDots = [...occupied, ...dots];
  for (const marker of displaced) {
    const box = nearestFree(marker, occupiedWithDots, width, height) ?? nearestFree(marker, occupied, width, height);
    if (box) {
      occupied.push(box);
      occupiedWithDots.push(box);
      result.set(marker, box);
    }
  }
  return markers.map((marker) => result.get(marker) ?? marker);
}
