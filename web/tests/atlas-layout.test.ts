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
});
