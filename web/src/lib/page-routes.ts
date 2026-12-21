export type RefGroupId = 'basics' | 'items' | 'battles';

export interface RefPageDef {
  id: string;
  sectionId: string;
  parityCardId?: string;
  isExtra?: boolean;
  group: RefGroupId;
  title: string;
  shortTitle: string;
  badge: string;
  subtitle: string;
  icon: string;
  iconTone?: string;
}

export const GUIDE_TO_REF_SECTION_IDS = ['controls-options', 'type-chart-sec', 'trainers-school'] as const;

export const GUIDE_TO_REF_SET = new Set<string>(GUIDE_TO_REF_SECTION_IDS);

export const PARITY_SUBPAGE_IDS = ['app-wild-held', 'app-shiny-rates', 'app-natures'] as const;

export const PARITY_SUBPAGE_SET = new Set<string>(PARITY_SUBPAGE_IDS);

export const REF_PAGES: ReadonlyArray<RefPageDef> = [
  {
    id: 'controls-options',
    sectionId: 'controls-options',
    group: 'basics',
    title: 'Controls, Bag & QoL Options',
    shortTitle: 'Controls & Options',
    badge: 'Guide',
    subtitle: 'SELECT menu, Y-register, Auto-Run, DexNav, Portable PC & in-game settings.',
    icon: 'gamepad',
    iconTone: 'ui-ic-violet',
  },
  {
    id: 'type-chart-sec',
    sectionId: 'type-chart-sec',
    group: 'basics',
    title: '18×18 Type Effectiveness Chart',
    shortTitle: '18×18 Type Chart',
    badge: 'Chart',
    subtitle: 'Interactive offensive & dual-type defensive matchup matrix including Fairy.',
    icon: 'swords',
    iconTone: 'ui-ic-red',
  },
  {
    id: 'trainers-school',
    sectionId: 'trainers-school',
    group: 'basics',
    title: "Trainer's School",
    shortTitle: "Trainer's School",
    badge: '8 Lessons',
    subtitle: 'Stats, Natures, IVs, EVs, status effects, weather, terrain & battle mechanics.',
    icon: 'school',
    iconTone: 'ui-ic-gold',
  },
  {
    id: 'app-tms',
    sectionId: 'app-tms',
    group: 'items',
    title: 'TM01–TM199 Directory',
    shortTitle: 'TM01–TM199',
    badge: 'Appendix A',
    subtitle: 'Every reusable Technical Machine & HM with exact route, shop, or gift location.',
    icon: 'tm',
    iconTone: 'ui-ic-sky',
  },
  {
    id: 'app-grottos',
    sectionId: 'app-grottos',
    group: 'items',
    title: 'Hidden Grottos',
    shortTitle: 'Hidden Grottos',
    badge: 'Appendix B',
    subtitle: 'All 20 Unova Hidden Grottos with Hidden Ability species & item drop odds.',
    icon: 'grotto',
    iconTone: 'ui-ic-emerald',
  },
  {
    id: 'app-econ',
    sectionId: 'app-econ',
    group: 'items',
    title: 'PokéMarts & Shops',
    shortTitle: 'PokéMarts & Shops',
    badge: 'Appendix C',
    subtitle: 'All 56 shop inventories, badge-tier unlocks, Battle Point prizes & specialty stalls.',
    icon: 'mart',
    iconTone: 'ui-ic-emerald',
  },
  {
    id: 'app-megastones',
    sectionId: 'app-megastones',
    group: 'items',
    title: 'Mega Stones & Key Items',
    shortTitle: 'Mega & Key Items',
    badge: 'Appendix G',
    subtitle: 'All Mega Stones, evolution stones, held battle items & key field unlocks.',
    icon: 'gem',
    iconTone: 'ui-ic-violet',
  },
  {
    id: 'app-wild-held',
    sectionId: 'app-parity-ref',
    parityCardId: 'app-wild-held',
    group: 'items',
    title: 'Farmable Wild Held Items',
    shortTitle: 'Wild Held Items',
    badge: 'Appendix I',
    subtitle: 'Every wild species held item drop rate with Compound Eyes & Thief routes.',
    icon: 'bag',
    iconTone: 'ui-ic-amber',
  },
  {
    id: 'app-moves',
    sectionId: 'app-moves',
    group: 'battles',
    title: 'Complete Moves Directory',
    shortTitle: 'Moves Directory',
    badge: 'Appendix D',
    subtitle: 'Searchable table of all 822 moves with power, accuracy, priority & Vol. II buffs.',
    icon: 'bolt',
    iconTone: 'ui-ic-gold',
  },
  {
    id: 'app-tutors',
    sectionId: 'app-tutors',
    isExtra: true,
    group: 'battles',
    title: 'Move Tutors (69 Moves)',
    shortTitle: 'Move Tutors',
    badge: 'Appendix J',
    subtitle: 'Driftveil, Lentimas, Humilau, Nacrene Shard Tutors & full Pokémon compatibility.',
    icon: 'school',
    iconTone: 'ui-ic-sky',
  },
  {
    id: 'app-legends',
    sectionId: 'app-legends',
    group: 'battles',
    title: 'Legendaries & Gift Pokémon',
    shortTitle: 'Legendaries',
    badge: 'Appendix E',
    subtitle: 'Every static Legendary encounter, event unlock & gift Pokémon across Unova & Johto.',
    icon: 'sparkle',
    iconTone: 'ui-ic-gold',
  },
  {
    id: 'app-trades',
    sectionId: 'app-trades',
    group: 'battles',
    title: 'In-Game Trades (35)',
    shortTitle: 'Trades (35)',
    badge: 'Appendix F',
    subtitle: 'All 35 NPC trades with requested species, held items, natures & IV spreads.',
    icon: 'trade',
    iconTone: 'ui-ic-sky',
  },
  {
    id: 'app-facilities',
    sectionId: 'app-facilities',
    isExtra: true,
    group: 'battles',
    title: 'Battle Facilities & PWT',
    shortTitle: 'Battle Facilities',
    badge: 'Appendix K',
    subtitle: 'Battle Subway, PWT, Black Tower, White Treehollow & Battle Frontier bosses.',
    icon: 'trophy',
    iconTone: 'ui-ic-gold',
  },
  {
    id: 'app-secrets',
    sectionId: 'app-secrets',
    group: 'battles',
    title: 'Secrets & Warp Ride',
    shortTitle: 'Secrets & Warp',
    badge: 'Appendix H',
    subtitle: 'Postgame mysteries, Ultra Warp Ride targets, hidden events & Mythical triggers.',
    icon: 'compass',
    iconTone: 'ui-ic-violet',
  },
  {
    id: 'app-shiny-rates',
    sectionId: 'app-parity-ref',
    parityCardId: 'app-shiny-rates',
    group: 'battles',
    title: 'Shiny Odds & DexNav Rates',
    shortTitle: 'Shiny Odds',
    badge: 'Appendix I',
    subtitle: 'Base odds, Shiny Charm, Masuda Method & DexNav chain probability tables.',
    icon: 'sparkle',
    iconTone: 'ui-ic-gold',
  },
  {
    id: 'app-natures',
    sectionId: 'app-parity-ref',
    parityCardId: 'app-natures',
    group: 'battles',
    title: '25-Nature Stat Matrix',
    shortTitle: '25-Nature Matrix',
    badge: 'Appendix I',
    subtitle: 'Quick reference for every +10% / −10% stat nature & neutral combinations.',
    icon: 'compass',
    iconTone: 'ui-ic-sky',
  },
];

export const REF_PAGE_BY_ID: Readonly<Record<string, RefPageDef>> = Object.fromEntries(REF_PAGES.map((p) => [p.id, p]));

const REF_PREFIXES: Readonly<Record<string, string>> = {
  mart: 'app-econ',
  grotto: 'app-grottos',
  leg: 'app-legends',
  trade: 'app-trades',
  ki: 'app-megastones',
  tm: 'app-tms',
  hm: 'app-tms',
  mv: 'app-moves',
  wh: 'app-wild-held',
  tutor: 'app-tutors',
  fac: 'app-facilities',
};

function refOwner(id: string) {
  const prefix = id.slice(0, id.indexOf('-'));
  return id.includes('-') && Object.hasOwn(REF_PREFIXES, prefix) ? REF_PREFIXES[prefix] : undefined;
}

export function isRefSubAnchor(anchorId: string): boolean {
  return Boolean(refOwner(anchorId.replace(/^#/, '')));
}

export const DEFAULT_REF_PAGE_ID = REF_PAGES[0]?.id || 'controls-options';

export function resolveRefPageId(anchorId: string, idMap?: Record<string, string> | null): string {
  const clean = (anchorId || '').replace(/^#/, '');

  if (!clean) {
    return DEFAULT_REF_PAGE_ID;
  }

  if (Object.hasOwn(REF_PAGE_BY_ID, clean)) {
    return clean;
  }

  if (clean === 'app-parity-ref') {
    return 'app-wild-held';
  }

  const owner = refOwner(clean);
  if (owner) {
    return owner;
  }

  const mapped = idMap?.[clean];

  if (mapped) {
    const secId = String(mapped).split(':')[0];

    if (secId && REF_PAGE_BY_ID[secId]) {
      return secId;
    }

    if (secId === 'app-parity-ref') {
      return 'app-wild-held';
    }
  }

  return '';
}

/** Pathname segment for a Reference appendix page (`/ref/:pageId`). */
export function pathForRefPage(pageId: string): string {
  const id = REF_PAGE_BY_ID[pageId]?.id || DEFAULT_REF_PAGE_ID;

  return `/ref/${id}`;
}

export type ToolPageId =
  | 'all'
  | 'sync'
  | 'profile'
  | 'team'
  | 'boxes'
  | 'completion'
  | 'calc'
  | 'shiny'
  | 'unova'
  | 'zones'
  | 'trainers'
  | 'journal'
  | 'compare'
  | 'vault';

export type ToolGroupId = 'sync' | 'utilities';

export interface ToolPageDef {
  id: ToolPageId;
  /** Pathname for History API routing (`/tools/sync`, `/tools/calc`). */
  path: string;
  group: ToolGroupId;
  title: string;
  shortTitle: string;
  eyebrow: string;
  subtitle: string;
  icon: string;
  iconTone?: string;
  /** Hide from the header Tools menu; still deep-linkable (e.g. Completion tracker modal). */
  menuHidden?: boolean;
}

/**
 * Trainer Profile sub-tabs (Overview + nested playthrough panes). Completion is deliberately not a tab: it is
 * the tracker modal (opened from the header trophy button), and a tab must never open a modal.
 */
export const PROFILE_TABS: ReadonlyArray<{
  id: Extract<ToolPageId, 'profile' | 'team' | 'boxes'>;
  label: string;
  path: string;
}> = [
  { id: 'profile', label: 'Overview', path: '/tools/profile' },
  { id: 'team', label: 'Team', path: '/tools/team' },
  { id: 'boxes', label: 'Boxes', path: '/tools/boxes' },
];

/** Pages that render inside the Trainer Profile shell  -  the tabs plus the `/tools/completion` deep link. */
export const PROFILE_TAB_IDS = new Set<ToolPageId>([...PROFILE_TABS.map((t) => t.id), 'completion']);

export function isProfileTabPage(pageId: string | null | undefined): boolean {
  return PROFILE_TAB_IDS.has((pageId || '') as ToolPageId);
}

export const SYNC_PAGE = {
  id: 'sync',
  path: '/tools/sync',
  group: 'sync',
  title: '3DS LiveSync & Save Import',
  shortTitle: 'LiveSync',
  eyebrow: 'C-Gear Wi-Fi · Local .sav / .dsv / .srm',
  subtitle:
    'Connect over Wi-Fi via 3DS C-Gear LiveSync or drop a local save file. When synced, open your Trainer Profile from the card.',
  icon: 'signal',
  iconTone: 'ui-ic-emerald',
} satisfies ToolPageDef;

export const TOOL_PAGES: ReadonlyArray<ToolPageDef> = [
  SYNC_PAGE,
  {
    id: 'profile',
    path: '/tools/profile',
    group: 'sync',
    title: 'Trainer Profile',
    shortTitle: 'Trainer Profile',
    eyebrow: 'Story · Dex · Badges · Party · Boxes',
    subtitle:
      'Your Trainer Card, next story objective, National Dex progress, Gym Badges, party coverage, PC boxes, and completion tracker.',
    icon: 'user',
    iconTone: 'ui-ic-gold',
  },
  {
    id: 'team',
    path: '/tools/team',
    group: 'sync',
    title: 'Team Builder & Type Coverage',
    shortTitle: 'Team & Coverage',
    eyebrow: '6-Slot Roster · 18-Type Defensive Matrix',
    subtitle:
      'Inspect your active party, spot shared team weaknesses, and plan swaps against upcoming Gym Leaders and bosses.',
    icon: 'bolt',
    iconTone: 'ui-ic-gold',
  },
  {
    id: 'boxes',
    path: '/tools/boxes',
    group: 'sync',
    title: 'PC Boxes & Living Dex (40 Boxes)',
    shortTitle: 'PC Boxes (40)',
    eyebrow: 'Storage Inspector · Living Dex Sorter',
    subtitle: 'Search all 40 PC boxes by species, shininess, or IVs, and export a cleanly sorted Living Dex .sav.',
    icon: 'box',
    iconTone: 'ui-ic-amber',
  },
  {
    id: 'completion',
    path: '/tools/completion',
    group: 'sync',
    title: 'Completion Tracker',
    shortTitle: 'Completion Tracker',
    eyebrow: 'Badges · Bosses · TMs · Grottos · Guide Checks',
    subtitle: 'Open the live Completion Tracker dashboard for every checklist tied to your playthrough.',
    icon: 'trophy',
    iconTone: 'ui-ic-emerald',
    menuHidden: true,
  },
  {
    id: 'unova',
    path: '/tools/unova',
    group: 'sync',
    title: 'Unova Connect',
    shortTitle: 'Unova Connect',
    eyebrow: 'Cross-Device Cloud Saves · GTS · Leaderboard',
    subtitle:
      'Sync private cloud save backups across devices, publish your Trainer Card, and browse community GTS listings.',
    icon: 'globe',
    iconTone: 'ui-ic-sky',
  },
  {
    id: 'calc',
    path: '/tools/calc',
    group: 'utilities',
    title: 'Gen 5 Damage Calculator & Switch Estimate',
    shortTitle: 'Damage Calc',
    eyebrow: '16-Roll Gen 5 Math · Mega Forms · Boss Presets',
    subtitle:
      'Compute exact Gen 5 damage rolls, OHKO/2HKO thresholds, weather modifiers, and post-KO trainer switch-in predictions.',
    icon: 'swords',
    iconTone: 'ui-ic-red',
  },
  {
    id: 'shiny',
    path: '/tools/shiny',
    group: 'utilities',
    title: 'Shiny Hunt Counter & Odds Tracker',
    shortTitle: 'Shiny Hunt',
    eyebrow: 'Encounter Counter · Chain Odds · PiP Overlay',
    subtitle:
      'Track active and paused shiny hunts with keyboard/gamepad hotkeys, Shiny Charm & DexNav odds, and floating PiP.',
    icon: 'sparkle',
    iconTone: 'ui-ic-gold',
  },
  {
    id: 'compare',
    path: '/tools/compare',
    group: 'utilities',
    title: 'Pokémon Comparator',
    shortTitle: 'Comparator',
    eyebrow: 'Side-by-Side Stats · Typing · Direct to Calc',
    subtitle:
      'Compare up to three species side-by-side with stat winners highlighted and 1-click Damage Calculator handoff.',
    icon: 'shield',
    iconTone: 'ui-ic-gold',
  },
  {
    id: 'zones',
    path: '/tools/zones',
    group: 'utilities',
    title: 'Zone Explorer',
    shortTitle: 'Zone Explorer',
    eyebrow: 'Missing Dex · All Zones · Seasonal Encounters',
    subtitle: 'Browse every zone by season with progress bars, or rank routes by the most uncaught Pokémon.',
    icon: 'map',
    iconTone: 'ui-ic-sky',
  },
  {
    id: 'trainers',
    path: '/tools/trainers',
    group: 'utilities',
    title: 'Trainer Battle Pokédex',
    shortTitle: 'Trainer Dex',
    eyebrow: 'Every Trainer · Bosses · Defeat Tracker',
    subtitle: 'Track every defeated trainer and boss from your save, search by name, and open battle scouts.',
    icon: 'swords',
    iconTone: 'ui-ic-red',
  },
  {
    id: 'journal',
    path: '/tools/journal',
    group: 'utilities',
    title: 'Session Journal',
    shortTitle: 'Session Journal',
    eyebrow: 'Live Catches · Badges · Save Diff Timeline',
    subtitle:
      'Review timestamped catches, badge clears, difficulty changes, and save sync activity from your playthrough.',
    icon: 'clipboard',
    iconTone: 'ui-ic-amber',
  },
  {
    id: 'vault',
    path: '/tools/vault',
    group: 'utilities',
    title: 'Save Backup Vault & Memory Link',
    shortTitle: 'Save Vault & Link',
    eyebrow: 'IndexedDB Snapshots · Instant Memory Link Unlock',
    subtitle: 'Manage up to 20 local .sav snapshots in browser storage and unlock Unova Memory Link events.',
    icon: 'save',
    iconTone: 'ui-ic-emerald',
  },
];

/** "All Tools" directory (`/tools`)  -  lists every tool page; not itself in TOOL_PAGES. */
export const TOOLS_INDEX = {
  id: 'all' as const,
  path: '/tools',
  title: 'All Tools',
  eyebrow: 'Trainer Profile · Companion Tools',
  subtitle: 'Every LiveSync, playthrough, and companion tool in one place.',
};

export const TOOL_PAGE_BY_ID: Readonly<Record<string, ToolPageDef>> = Object.fromEntries(
  TOOL_PAGES.map((p) => [p.id, p]),
);

export function resolveToolPageId(id?: string | null): ToolPageId {
  if (!id) {
    return 'profile';
  }
  return Object.hasOwn(TOOL_PAGE_BY_ID, id) ? (TOOL_PAGE_BY_ID[id]?.id ?? 'all') : 'all';
}

/** Pathname for a companion tool page (`/tools/:id`). */
export function pathForToolPage(pageId: ToolPageId): string {
  if (pageId === 'all') {
    return TOOLS_INDEX.path;
  }

  return TOOL_PAGE_BY_ID[pageId]?.path || TOOLS_INDEX.path;
}
