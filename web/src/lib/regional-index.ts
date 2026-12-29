import type { ActThreeStop } from './act-three-index';

export interface RegionalChapterMeta {
  readonly id: string;
  readonly shortLabel: string;
  readonly title: string;
  readonly capLabel: string;
  readonly accent: string;
  readonly stops: ReadonlyArray<ActThreeStop>;
}

export const KANTO_CHAPTER_META: ReadonlyArray<RegionalChapterMeta> = [
  {
    id: 'v3-kanto-1',
    shortLabel: 'Pewter & Cerulean',
    title: 'Pallet, Pewter, Mt. Moon & Cerulean',
    capLabel: 'Cap Lv 67',
    accent: '#dc2626',
    stops: [
      { id: 'v3-kanto-stage-k1-01', label: 'Route 22 · Viridian Forest · Pewter City', isBoss: false },
      { id: 'v3-a3-boss-kanto-brock', label: 'Brock (Pewter Gym)', isBoss: true },
      { id: 'v3-kanto-stage-k1-02', label: 'Route 3 · Mt. Moon · Cerulean City · Cape', isBoss: false },
      { id: 'v3-a3-boss-kanto-misty', label: 'Misty (Cerulean Gym)', isBoss: true },
    ],
  },
  {
    id: 'v3-kanto-2',
    shortLabel: 'Vermilion & Celadon',
    title: 'Vermilion, Rock Tunnel, Power Plant & Celadon',
    capLabel: 'Cap Lv 67',
    accent: '#eab308',
    stops: [
      { id: 'v3-kanto-stage-k2-01', label: 'Routes 5–6 · Vermilion City · Diglett’s Cave · Route 11', isBoss: false },
      { id: 'v3-a3-boss-kanto-lt-surge', label: 'Lt. Surge (Vermilion Gym)', isBoss: true },
      { id: 'v3-kanto-stage-k2-02', label: 'Route 9 · Power Plant · Rock Tunnel · Lavender · Celadon', isBoss: false },
      { id: 'v3-a3-boss-kanto-erika', label: 'Erika (Celadon Gym)', isBoss: true },
    ],
  },
  {
    id: 'v3-kanto-3',
    shortLabel: 'Fuchsia & Saffron',
    title: 'Silence Bridge, Cycling Road, Fuchsia & Saffron',
    capLabel: 'Cap Lv 67',
    accent: '#a855f7',
    stops: [
      { id: 'v3-kanto-stage-k3-01', label: 'Routes 12–18 · Fuchsia City · Pal Park Sanctuary', isBoss: false },
      { id: 'v3-a3-boss-kanto-janine', label: 'Janine (Fuchsia Gym)', isBoss: true },
      { id: 'v3-kanto-stage-k3-02', label: 'Saffron City · Silph Co. · Fighting Dojo', isBoss: false },
      { id: 'v3-a3-boss-kanto-sabrina', label: 'Sabrina (Saffron Gym)', isBoss: true },
    ],
  },
  {
    id: 'v3-kanto-4',
    shortLabel: 'Seafoam, Blue & Mewtwo',
    title: 'Seafoam Islands, Cinnabar, Blue & Cerulean Cave',
    capLabel: 'Cap Lv 67–75',
    accent: '#1d4ed8',
    stops: [
      { id: 'v3-kanto-stage-k4-01', label: 'Routes 19–21 · Seafoam Islands · Cinnabar Island', isBoss: false },
      { id: 'v3-a3-boss-kanto-blaine', label: 'Blaine (Seafoam Gym)', isBoss: true },
      { id: 'v3-kanto-stage-k4-02', label: 'Viridian City Gym · Cerulean Cave B1F', isBoss: false },
      { id: 'v3-a3-boss-kanto-blue', label: 'Blue (Viridian Gym)', isBoss: true },
    ],
  },
];

export const SINNOH_CHAPTER_META: ReadonlyArray<RegionalChapterMeta> = [
  {
    id: 'v3-sinnoh-1',
    shortLabel: 'Twinleaf & Roark',
    title: 'Twinleaf Town, Lake Verity & Roark',
    capLabel: 'Cap Lv 14',
    accent: '#b45309',
    stops: [
      { id: 'v3-sinnoh-stage-sn-01', label: 'Mistralton Airfield · Twinleaf · Jubilife · Oreburgh', isBoss: false },
      { id: 'v3-sinnoh-boss-roark', label: 'Roark (Oreburgh Gym)', isBoss: true },
    ],
  },
  {
    id: 'v3-sinnoh-2',
    shortLabel: 'Eterna & Gardenia',
    title: 'Valley Windworks, Eterna Forest & Gardenia',
    capLabel: 'Cap Lv 22',
    accent: '#16a34a',
    stops: [
      { id: 'v3-sinnoh-stage-sn-02', label: 'Floaroma Town · Valley Windworks · Eterna Forest', isBoss: false },
      { id: 'v3-sinnoh-boss-mars-windworks', label: 'Commander Mars (Valley Windworks)', isBoss: true },
      { id: 'v3-sinnoh-boss-gardenia', label: 'Gardenia (Eterna Gym)', isBoss: true },
      { id: 'v3-sinnoh-boss-jupiter-eterna', label: 'Commander Jupiter (Eterna Bldg.)', isBoss: true },
    ],
  },
  {
    id: 'v3-sinnoh-3',
    shortLabel: 'Hearthome & Fantina',
    title: 'Cycling Road, Mt. Coronet & Fantina',
    capLabel: 'Cap Lv 26',
    accent: '#9333ea',
    stops: [
      { id: 'v3-sinnoh-stage-sn-03', label: 'Cycling Road · Wayward Cave · Hearthome', isBoss: false },
      { id: 'v3-sinnoh-boss-fantina', label: 'Fantina (Hearthome Gym)', isBoss: true },
    ],
  },
  {
    id: 'v3-sinnoh-4',
    shortLabel: 'Veilstone & Maylene',
    title: 'Solaceon Ruins, Game Corner & Maylene',
    capLabel: 'Cap Lv 32',
    accent: '#ea580c',
    stops: [
      { id: 'v3-sinnoh-stage-sn-04', label: 'Route 209 · Solaceon Town · Veilstone City', isBoss: false },
      { id: 'v3-sinnoh-boss-maylene', label: 'Maylene (Veilstone Gym)', isBoss: true },
    ],
  },
  {
    id: 'v3-sinnoh-5',
    shortLabel: 'Pastoria & Wake',
    title: 'Great Marsh, Trophy Garden & Crasher Wake',
    capLabel: 'Cap Lv 37',
    accent: '#0284c7',
    stops: [
      { id: 'v3-sinnoh-stage-sn-05', label: 'Route 214 · Great Marsh · Pastoria · Route 212', isBoss: false },
      { id: 'v3-sinnoh-boss-wake', label: 'Crasher Wake (Pastoria Gym)', isBoss: true },
    ],
  },
  {
    id: 'v3-sinnoh-6',
    shortLabel: 'Celestic, Canalave & Byron',
    title: 'Celestic Ruins, Iron Island & Byron',
    capLabel: 'Cap Lv 41',
    accent: '#475569',
    stops: [
      { id: 'v3-sinnoh-stage-sn-06', label: 'Celestic Town · Canalave City · Iron Island', isBoss: false },
      { id: 'v3-sinnoh-boss-cyrus-celestic', label: 'Galactic Boss Cyrus (Celestic Ruins)', isBoss: true },
      { id: 'v3-sinnoh-boss-byron', label: 'Byron (Canalave Gym)', isBoss: true },
    ],
  },
  {
    id: 'v3-sinnoh-7',
    shortLabel: 'Lake Crisis & Candice',
    title: 'Lake Crisis, Route 217 & Candice',
    capLabel: 'Cap Lv 44',
    accent: '#06b6d4',
    stops: [
      { id: 'v3-sinnoh-stage-sn-07', label: 'Lake Valor · Lake Verity · Routes 216–217 · Snowpoint', isBoss: false },
      { id: 'v3-sinnoh-boss-saturn-valor', label: 'Commander Saturn (Lake Valor)', isBoss: true },
      { id: 'v3-sinnoh-boss-mars-verity', label: 'Commander Mars (Lake Verity)', isBoss: true },
      { id: 'v3-sinnoh-boss-candice', label: 'Candice (Snowpoint Gym)', isBoss: true },
    ],
  },
  {
    id: 'v3-sinnoh-8',
    shortLabel: 'Spear Pillar & Distortion',
    title: 'Galactic HQ, Spear Pillar & Distortion World',
    capLabel: 'Cap Lv 46–50',
    accent: '#4f46e5',
    stops: [
      { id: 'v3-sinnoh-stage-sn-08a', label: 'Galactic Veilstone HQ', isBoss: false },
      { id: 'v3-sinnoh-boss-cyrus-hq', label: 'Galactic Boss Cyrus (Galactic HQ)', isBoss: true },
      { id: 'v3-sinnoh-boss-saturn-hq', label: 'Commander Saturn (Galactic HQ)', isBoss: true },
      { id: 'v3-sinnoh-stage-sn-08b', label: 'Mt. Coronet Summit · Spear Pillar · Distortion World', isBoss: false },
      { id: 'v3-sinnoh-boss-mars-spear', label: 'Commander Mars (Spear Pillar)', isBoss: true },
      { id: 'v3-sinnoh-boss-jupiter-spear', label: 'Commander Jupiter (Spear Pillar)', isBoss: true },
      { id: 'v3-sinnoh-boss-cyrus-distortion', label: 'Galactic Boss Cyrus (Distortion World)', isBoss: true },
    ],
  },
  {
    id: 'v3-sinnoh-9',
    shortLabel: 'Volkner & Cynthia',
    title: 'Sunyshore, Volkner & Sinnoh Pokémon League',
    capLabel: 'Cap Lv 50–62',
    accent: '#eab308',
    stops: [
      { id: 'v3-sinnoh-stage-sn-09a', label: 'Route 222 · Sunyshore City · Route 223', isBoss: false },
      { id: 'v3-sinnoh-boss-volkner', label: 'Volkner (Sunyshore Gym)', isBoss: true },
      { id: 'v3-sinnoh-stage-sn-09b', label: 'Victory Road · Sinnoh Pokémon League', isBoss: false },
      { id: 'v3-sinnoh-boss-aaron', label: 'Elite Four Aaron', isBoss: true },
      { id: 'v3-sinnoh-boss-bertha', label: 'Elite Four Bertha', isBoss: true },
      { id: 'v3-sinnoh-boss-flint', label: 'Elite Four Flint', isBoss: true },
      { id: 'v3-sinnoh-boss-lucian', label: 'Elite Four Lucian', isBoss: true },
      { id: 'v3-sinnoh-boss-cynthia', label: 'Champion Cynthia', isBoss: true },
    ],
  },
  {
    id: 'v3-sinnoh-10',
    shortLabel: 'Battle Zone & Legends',
    title: 'Battle Frontier, Stark Mountain & Sinnoh Legends',
    capLabel: 'Cap Lv 68–100',
    accent: '#dc2626',
    stops: [
      { id: 'v3-sinnoh-stage-sn-10', label: 'Fight Area · Stark Mountain · Resort Area', isBoss: false },
      { id: 'v3-sinnoh-boss-mars-stark', label: 'Commander Mars (Stark Mountain)', isBoss: true },
      { id: 'v3-sinnoh-boss-jupiter-stark', label: 'Commander Jupiter (Stark Mountain)', isBoss: true },
    ],
  },
];

const REGIONAL_ANCHOR_TO_CHAPTER = new Map<string, string>([
  ['v3-kanto', 'v3-kanto-1'],
  ['v3-kanto-exploration', 'v3-kanto-4'],
  ['v3-sinnoh', 'v3-sinnoh-1'],
  ['v3-sinnoh-legends', 'v3-sinnoh-10'],
]);

for (const ch of [...KANTO_CHAPTER_META, ...SINNOH_CHAPTER_META]) {
  REGIONAL_ANCHOR_TO_CHAPTER.set(ch.id, ch.id);
  for (const stop of ch.stops) {
    REGIONAL_ANCHOR_TO_CHAPTER.set(stop.id, ch.id);
  }
}

export function regionalChapterForAnchor(id: string): string | undefined {
  return REGIONAL_ANCHOR_TO_CHAPTER.get(id);
}
