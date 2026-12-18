import { expect, test } from 'bun:test';
import { inspectFrame, stride, width } from '../scripts/fling-coverage.mjs';

const bounds = { left: 2, right: 198, top: 20, bottom: 150 };
const tiles = [245, 6, 240];
const slots = [8, 230, 12];

function paint(left: number, right: number, top: number, bottom: number, color: number[]) {
  const frame = new Uint8Array(stride);
  for (let y = 0; y < 160; y++) {
    for (let x = 0; x < width; x++) {
      const value = x % 2 ? 180 : 10;
      frame.set(x >= left && x < right && y >= top && y < bottom ? color : [value, value, value], (y * width + x) * 3);
    }
  }
  return inspectFrame(frame, bounds);
}

test('a detailed upper half cannot hide an unpainted lower half', () => {
  const frame = paint(2, 198, 85, 150, tiles);
  expect(frame.detail).toBe(65);
  expect(frame.partial).toBe(true);
  expect(frame.tilePercent).toBe(50);
  expect(frame.gaps.map((gap) => gap.lane)).toEqual(['left', 'center', 'right']);
});

test('isolated edge strips and pending cards are visible independently', () => {
  expect(paint(2, 7, 30, 50, tiles).gaps).toEqual([{ lane: 'left', start: 30, end: 50 }]);
  expect(paint(193, 198, 120, 150, tiles).gaps).toEqual([{ lane: 'right', start: 120, end: 150 }]);
  const middle = paint(60, 120, 45, 65, slots);
  expect(middle.slotPercent).toBeGreaterThan(0);
  expect(middle.tilePercent).toBe(0);
  expect(middle.gaps).toEqual([{ lane: 'center', start: 45, end: 65 }]);
});

test('exclude chrome and isolated color noise, distinguish blank and full fallback', () => {
  expect(paint(0, 200, 0, 20, tiles).partial).toBe(false);
  expect(paint(0, 200, 150, 160, tiles).partial).toBe(false);
  expect(paint(20, 22, 45, 65, slots).partial).toBe(false);
  expect(paint(0, 200, 0, 160, tiles).fullFallback).toBe(true);
  expect(inspectFrame(new Uint8Array(stride), bounds).blank).toBe(true);
});
