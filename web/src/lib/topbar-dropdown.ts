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
 * Viewport-fixed position for a mobile topbar dropdown beneath its trigger,
 * left- or right-aligned by trigger half and clamped inside viewport margins.
 */
export function computeTopMenuPosition(
  triggerRect: RectLike,
  popWidth: number,
  viewportWidth: number,
  margin = 8,
  gap = 12,
): FixedDropdownPos {
  const triggerCenter = (triggerRect.left + triggerRect.right) / 2;
  const desiredLeft = triggerCenter < viewportWidth / 2 ? triggerRect.left : triggerRect.right - popWidth;
  const maxLeft = Math.max(margin, viewportWidth - popWidth - margin);
  const left = Math.round(Math.max(margin, Math.min(desiredLeft, maxLeft)));
  const top = Math.round(triggerRect.bottom) + gap;

  return { top, left };
}
