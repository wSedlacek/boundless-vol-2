export interface AtlasKeyEntry {
  code: string;
  label: string;
  detail?: string | undefined;
  tag?: string | undefined;
  tone: 'trainer' | 'heal' | 'warp' | 'building' | 'note' | 'item' | 'hidden';
  key: string;
  href?: string;
  track?: string;
  itemKey?: string | undefined;
  mapPin?: string;
  activate?: ((event: MouseEvent) => void) | undefined;
  highlight?: (active: boolean) => void;
}
export const atlasSections = new WeakMap<HTMLElement, { title: string; entries: AtlasKeyEntry[] }>();
