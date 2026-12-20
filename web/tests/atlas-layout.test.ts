import { describe, expect, it } from 'bun:test';
import { placeMarkers } from '../src/lib/atlas-layout';

const warp = { x: 40, y: 50, width: 24, height: 24, warp: true };
const event = { x: 50, y: 50, width: 22, height: 18, warp: false };

describe('atlas marker placement', () => {
  it('reserves warp tiles first and leaves unrelated markers in place', () => {
    const item = { ...event, x: 78 };
    const [moved, exit, untouched] = placeMarkers([event, warp, item], 100, 100);
    expect(exit).toEqual(warp);
    expect(untouched).toEqual(item);
    expect(moved).not.toEqual(event);
    expect(placeMarkers([event, item], 100, 100)).toEqual([event, item]);
  });

  it('returns both markers to their tiles when zoom creates space', () => {
    const zoomed = [event, warp].map((pin) => ({ ...pin, x: pin.x * 3, y: pin.y * 3 }));
    expect(placeMarkers(zoomed, 300, 300)).toEqual(zoomed);
  });

  it('keeps edge markers inside the viewport and avoids the layer control', () => {
    const edge = { ...warp, x: 2 };
    const control = { x: 40, y: 50, width: 30, height: 30 };
    expect(placeMarkers([edge], 100, 100)[0]?.x).toBe(12);
    expect(placeMarkers([warp], 100, 100, [control])[0]).not.toEqual(warp);
  });

  it('places 40 heavily overlapping markers without overlaps, within bounds, and quickly', () => {
    const width = 640;
    const height = 480;
    const controls = [{ x: 604, y: 24, width: 64, height: 32 }];
    const markers = Array.from({ length: 40 }, (_, i) => ({
      x: 300 + (i % 5) * 4,
      y: 220 + Math.floor(i / 5) * 3,
      width: i % 3 === 0 ? 28 : 22,
      height: i % 4 === 0 ? 24 : 18,
      warp: i < 8,
    }));

    const placed = placeMarkers(markers, width, height, controls);

    expect(placed).toHaveLength(40);

    const gap = 2;
    for (let i = 0; i < placed.length; i++) {
      const a = placed[i];
      expect(a).toBeDefined();
      if (!a) {
        continue;
      }
      expect(a.x).toBeGreaterThanOrEqual(a.width / 2 - 1e-6);
      expect(a.x).toBeLessThanOrEqual(width - a.width / 2 + 1e-6);
      expect(a.y).toBeGreaterThanOrEqual(a.height / 2 - 1e-6);
      expect(a.y).toBeLessThanOrEqual(height - a.height / 2 + 1e-6);
      for (const ctrl of controls) {
        const overlapX = Math.abs(a.x - ctrl.x) < (a.width + ctrl.width) / 2 + gap - 1e-6;
        const overlapY = Math.abs(a.y - ctrl.y) < (a.height + ctrl.height) / 2 + gap - 1e-6;
        expect(overlapX && overlapY).toBe(false);
      }
      for (let j = i + 1; j < placed.length; j++) {
        const b = placed[j];
        if (!b) {
          continue;
        }
        const overlapX = Math.abs(a.x - b.x) < (a.width + b.width) / 2 + gap - 1e-6;
        const overlapY = Math.abs(a.y - b.y) < (a.height + b.height) / 2 + gap - 1e-6;
        expect(overlapX && overlapY).toBe(false);
      }
    }
  });
});
