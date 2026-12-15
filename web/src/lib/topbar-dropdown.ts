export interface RectLike {
  left: number;
  right: number;
  bottom: number;
}

export interface FixedDropdownPos {
  top: number;
  left: number;
}

/**
 * Computes viewport-fixed coordinates for a mobile topbar dropdown so it opens
 * directly beneath its trigger button (left-aligned for left-half triggers like
 * Reference, right-aligned for right-half triggers like Starter & Difficulty),
 * while clamping cleanly inside the viewport margins.
 */
export function computeTopMenuPosition(
  triggerRect: RectLike,
  popWidth: number,
  viewportWidth: number,
  margin = 8,
  gap = 6,
): FixedDropdownPos {
  const triggerCenter = (triggerRect.left + triggerRect.right) / 2;
  const desiredLeft =
    triggerCenter < viewportWidth / 2
      ? triggerRect.left
      : triggerRect.right - popWidth;
  const maxLeft = Math.max(margin, viewportWidth - popWidth - margin);
  const left = Math.round(Math.max(margin, Math.min(desiredLeft, maxLeft)));
  const top = Math.round(triggerRect.bottom) + gap;
  return { top, left };
}
