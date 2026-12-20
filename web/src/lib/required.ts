/**
 * Fail at the point of an invalid read rather than propagating undefined
 * through binary arithmetic or trusting an unchecked array index.
 */
export function required<T>(value: T | undefined | null): T {
  if (value === null || value === undefined) {
    throw new RangeError('Missing required entry');
  }
  return value;
}
