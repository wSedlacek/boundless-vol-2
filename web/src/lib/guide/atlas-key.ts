// The titles and icons the compiled chapters print, so every act's key reads the same.
export const ATLAS_SECTIONS = {
  special: { title: 'Static, Gift & Trade Pokémon', icon: 'ic-legend', tone: 'ui-ic-gold' },
  item: { title: 'Item Pickups & NPC Gifts', icon: 'ic-pokeball', tone: 'ui-ic-red' },
  hidden: { title: 'Hidden Items · Dowsing Machine', icon: 'ic-sparkle', tone: 'ui-ic-gold' },
  trainer: { title: 'Overworld Trainers', icon: 'ic-swords', tone: 'ui-ic-red' },
  building: { title: 'Buildings & Interiors', icon: 'ic-home', tone: 'ui-ic-amber' },
  warp: { title: 'Connections & Exits', icon: '', tone: '' },
} as const;
export type AtlasSectionKind = keyof typeof ATLAS_SECTIONS;

export interface AtlasKeyEntry {
  code: string;
  label: string;
  detail?: string | undefined;
  tone: AtlasSectionKind;
  key: string;
  href?: string;
  track?: string;
  itemKey?: string | undefined;
  mapPin?: string;
  activate?: ((event: MouseEvent) => void) | undefined;
  highlight?: (active: boolean) => void;
}
export const atlasSections = new WeakMap<HTMLElement, { kind: AtlasSectionKind; entries: AtlasKeyEntry[] }>();
