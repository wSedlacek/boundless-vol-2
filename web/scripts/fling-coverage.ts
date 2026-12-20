// Tint only the two existing fallback surfaces in the recording. Keep the SVG,
// geometry, stacking contexts and native scrolling path intact.
export const diagnosticCss = `
  html[data-view="guide"] #main-content::before { background-color: #ff00ff !important }
  @supports (-webkit-nbsp-mode: space) {
    html[data-view="guide"] #main-content { background-color: #ff00ff !important }
  }
  #view-guide .vblock:not([data-vb-mounted]), #view-guide .sec-skel { background-color: #00ff00 !important }
`;

export const width = 200;
export const height = 160;
export const stride = width * height * 3;

export interface FrameBounds {
  readonly left: number;
  readonly right: number;
  readonly top: number;
  readonly bottom: number;
}

export interface FrameGap {
  readonly lane: 'left' | 'center' | 'right';
  readonly start: number;
  readonly end: number;
}

export interface FrameInspection {
  readonly rows: number;
  readonly detail: number;
  readonly blank: boolean;
  readonly partial: boolean;
  readonly fullFallback: boolean;
  readonly gaps: FrameGap[];
  readonly tilePercent: number;
  readonly slotPercent: number;
}

// Count solid runs instead of single pixels. Video compression softens tile
// borders and the guide itself contains small, brightly colored icons.
export function inspectFrame(data: Uint8Array, { left, right, top, bottom }: FrameBounds): FrameInspection {
  let rows = 0;
  let detail = 0;
  let tiles = 0;
  let slots = 0;
  const gaps: FrameGap[] = [];
  const starts: [number, number, number] = [top, top, top];
  const lanes = ['left', 'center', 'right'] as const;
  const edge = Math.ceil((right - left) / 10);
  for (let y = top; y < bottom; y++) {
    let min = 255;
    let max = 0;
    const hits: [boolean, boolean, boolean] = [false, false, false];
    let previous = 0;
    let run = 0;
    for (let x = left; x < right; x++) {
      const i = (y * width + x) * 3;
      const r = data[i] ?? 0;
      const g = data[i + 1] ?? 0;
      const b = data[i + 2] ?? 0;
      const marker = r > 175 && b > 175 && g < 85 ? 1 : g > 175 && r < 85 && b < 85 ? 2 : 0;
      if (!marker && !(g > r + 50 && g > b + 50) && !(r > g + 50 && b > g + 50)) {
        const value = (77 * r + 150 * g + 29 * b) >> 8;
        min = Math.min(min, value);
        max = Math.max(max, value);
      }
      run = marker === previous ? run + 1 : 1;
      previous = marker;
      if (!marker || run < 3) {
        continue;
      }
      if (marker === 1) {
        tiles += run === 3 ? 3 : 1;
      } else {
        slots += run === 3 ? 3 : 1;
      }
      hits[x < left + edge ? 0 : x >= right - edge ? 2 : 1] = true;
    }
    if (max - min >= 12) {
      rows++;
    }
    if (max - min >= 55) {
      detail++;
    }
    for (let i = 0; i < lanes.length; i++) {
      const lane = lanes[i];
      const hit = hits[i];
      const start = starts[i];
      if (lane === undefined || hit === undefined || start === undefined) {
        continue;
      }
      if (hit && y < bottom - 1) {
        continue;
      }
      const end = hit ? y + 1 : y;
      if (end - start >= 4) {
        gaps.push({ lane, start, end });
      }
      starts[i] = y + 1;
    }
  }
  const area = (right - left) * (bottom - top);
  const missing = (tiles + slots) / area;
  const partial = gaps.length > 0 && missing < 0.95;
  return {
    rows,
    detail,
    blank: rows < 6 && !gaps.length,
    partial,
    fullFallback: gaps.length > 0 && !partial,
    gaps,
    tilePercent: Math.round((1000 * tiles) / area) / 10,
    slotPercent: Math.round((1000 * slots) / area) / 10,
  };
}
