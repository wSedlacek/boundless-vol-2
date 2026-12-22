export interface AtlasFrame {
  width: number;
  height: number;
  classes: string;
}

export interface AtlasLayerLayout {
  frame: AtlasFrame | undefined;
  rows: number;
}

export function atlasNumber(region: string, folio: string) {
  return `${region} · #${folio}`;
}

export function stackAtlasKey(aspect: number | null, classes: string, rows: number) {
  const portrait = classes.includes('rs-body-port');
  if (aspect === null ? portrait : aspect < 0.72) {
    return false;
  }
  if (portrait || (aspect !== null && aspect < 0.95)) {
    return rows >= 12;
  }
  return classes.includes('rs-body-wide') || classes.includes('rs-body-pano') || rows >= 7;
}

export function resolveFolioLayout(layers: readonly AtlasLayerLayout[]) {
  const frames = layers.flatMap((layer) => (layer.frame ? [layer.frame] : []));
  const hasAnyKey = layers.some((layer) => layer.rows > 0);
  const hasAnyMap = frames.length > 0;
  const classes =
    frames.find((frame) => frame.classes.includes('rs-body-pano'))?.classes ??
    frames.find((frame) => frame.classes.includes('rs-body-wide'))?.classes ??
    frames.find((frame) => frame.classes.includes('rs-body-land'))?.classes ??
    frames[0]?.classes ??
    'rs-body';
  const stacked =
    !hasAnyKey ||
    !hasAnyMap ||
    layers.some(
      (layer) =>
        layer.frame !== undefined &&
        stackAtlasKey(layer.frame.width / layer.frame.height, layer.frame.classes, layer.rows),
    );
  return { classes, stacked, hasAnyKey };
}

export function atlasStampLabel(folio: string) {
  return `SECTOR ${folio} · PIXEL ATLAS`;
}

export function atlasStamp(stage: HTMLElement, folio: string) {
  const stamp = stage.ownerDocument.createElement('span');
  stamp.className = 'v2-map-stamp v2-mono';
  stamp.setAttribute('aria-hidden', 'true');
  stamp.textContent = atlasStampLabel(folio);
  stage.prepend(stamp);
  return () => stamp.remove();
}

export function resolveRegionLabel(spread: HTMLElement): string {
  const secId = spread.dataset['folioChapter'] || spread.closest<HTMLElement>('section.chapter')?.id || '';
  const match = /^ch-(\d+)$/.exec(secId);
  if (match?.[1]) {
    const num = Number.parseInt(match[1], 10);
    return num >= 11 ? 'JOHTO' : 'UNOVA';
  }
  return 'ATLAS';
}

declare const __GUIDE_FOLIOS__: Record<string, string[]>;

export function resolveFolioIndex(spread: HTMLElement) {
  const parent = spread.closest('section.chapter, section.appendix');
  const chapter = spread.dataset['folioChapter'] ?? parent?.id;
  const index = chapter ? __GUIDE_FOLIOS__[chapter]?.indexOf(spread.id) : undefined;
  if (index !== undefined && index >= 0) {
    return String(index + 1).padStart(2, '0');
  }
  const local = parent ? [...parent.querySelectorAll('.route-spread')].indexOf(spread) : -1;
  return local >= 0 ? String(local + 1).padStart(2, '0') : (spread.dataset['zid']?.slice(-2).padStart(2, '0') ?? '01');
}

export function layoutRouteDetails(node: HTMLElement, hasWild: boolean, hasTrainers: boolean) {
  const stacked = hasWild && hasTrainers;
  node.classList.toggle('is-single', !stacked);
  node.classList.toggle('is-stacked', stacked);
  node.style.gridTemplateColumns = 'minmax(0, 1fr)';
}
