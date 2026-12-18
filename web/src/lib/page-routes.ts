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

export const REF_EXTRA_IDS = ['app-tutors', 'app-facilities'] as const;

export const REF_EXTRA_SET = new Set<string>(REF_EXTRA_IDS);

export const REF_GROUPS: ReadonlyArray<{ id: RefGroupId; title: string; eyebrow: string }> = [
  { id: 'basics', title: 'Mechanics & Fundamentals', eyebrow: 'Core Guides' },
  { id: 'items', title: 'World, Items & Economy', eyebrow: 'Exploration' },
  { id: 'battles', title: 'Moves, Pokémon & Endgame', eyebrow: 'Compendium' },
];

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
    subtitle: 'Searchable table of all 822 moves with power, accuracy, priority & Redux buffs.',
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

export function isRefSubAnchor(anchorId: string): boolean {
  const clean = (anchorId || '').replace(/^#/, '');

  return (
    clean.startsWith('mart-') ||
    clean.startsWith('grotto-') ||
    clean.startsWith('leg-') ||
    clean.startsWith('trade-') ||
    clean.startsWith('ki-') ||
    clean.startsWith('tm-') ||
    clean.startsWith('hm-') ||
    clean.startsWith('mv-') ||
    clean.startsWith('wh-') ||
    clean.startsWith('tutor-') ||
    clean.startsWith('fac-')
  );
}

/** Legacy hub hashes  -  Reference pages are header-nav only, no All Appendices hub. */
export const DEFAULT_REF_PAGE_ID = REF_PAGES[0]?.id || 'controls-options';

export function resolveRefPageId(anchorId: string, idMap?: Record<string, string> | null): string {
  const clean = (anchorId || '').replace(/^#/, '');

  if (!clean || clean === 'vol-ref' || clean === 'view-ref') {
    return DEFAULT_REF_PAGE_ID;
  }

  if (REF_PAGE_BY_ID[clean]) {
    return clean;
  }

  if (clean === 'app-parity-ref') {
    return 'app-wild-held';
  }

  if (clean.startsWith('mart-')) {
    return 'app-econ';
  }

  if (clean.startsWith('grotto-')) {
    return 'app-grottos';
  }

  if (clean.startsWith('leg-')) {
    return 'app-legends';
  }

  if (clean.startsWith('trade-')) {
    return 'app-trades';
  }

  if (clean.startsWith('ki-')) {
    return 'app-megastones';
  }

  if (clean.startsWith('tm-') || clean.startsWith('hm-')) {
    return 'app-tms';
  }

  if (clean.startsWith('mv-')) {
    return 'app-moves';
  }

  if (clean.startsWith('wh-')) {
    return 'app-wild-held';
  }

  if (clean.startsWith('tutor-')) {
    return 'app-tutors';
  }

  if (clean.startsWith('fac-')) {
    return 'app-facilities';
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

export function hashForRefPage(pageId: string): string {
  return REF_PAGE_BY_ID[pageId]?.id || DEFAULT_REF_PAGE_ID;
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
  /** Legacy hash fragment (`#vol-sync`, `#tool-calc`)  -  kept for redirects / resolve aliases. */
  hash: string;
  /** Pathname for History API routing (`/tools/sync`, `/tools/calc`). */
  path: string;
  paneId: ToolPageId;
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
  hash: string;
  path: string;
}> = [
  { id: 'profile', label: 'Overview', hash: 'vol-profile', path: '/tools/profile' },
  { id: 'team', label: 'Team', hash: 'tool-team', path: '/tools/team' },
  { id: 'boxes', label: 'Boxes', hash: 'tool-boxes', path: '/tools/boxes' },
];

/** Pages that render inside the Trainer Profile shell  -  the tabs plus the `/tools/completion` deep link. */
export const PROFILE_TAB_IDS = new Set<ToolPageId>([...PROFILE_TABS.map((t) => t.id), 'completion']);

export function isProfileTabPage(pageId: string | null | undefined): boolean {
  return PROFILE_TAB_IDS.has((pageId || '') as ToolPageId);
}

export const TOOL_GROUPS: ReadonlyArray<{ id: ToolGroupId; title: string }> = [
  { id: 'sync', title: 'Trainer Profile' },
  { id: 'utilities', title: 'Companion Tools' },
];

export const SYNC_PAGE = {
  id: 'sync',
  hash: 'vol-sync',
  path: '/tools/sync',
  paneId: 'sync',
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
    hash: 'vol-profile',
    path: '/tools/profile',
    paneId: 'profile',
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
    hash: 'tool-team',
    path: '/tools/team',
    paneId: 'team',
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
    hash: 'tool-boxes',
    path: '/tools/boxes',
    paneId: 'boxes',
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
    hash: 'tool-completion',
    path: '/tools/completion',
    paneId: 'completion',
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
    hash: 'tool-unova',
    path: '/tools/unova',
    paneId: 'unova',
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
    hash: 'tool-calc',
    path: '/tools/calc',
    paneId: 'calc',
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
    hash: 'tool-shiny',
    path: '/tools/shiny',
    paneId: 'shiny',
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
    hash: 'tool-compare',
    path: '/tools/compare',
    paneId: 'compare',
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
    hash: 'tool-zones',
    path: '/tools/zones',
    paneId: 'zones',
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
    hash: 'tool-trainers',
    path: '/tools/trainers',
    paneId: 'trainers',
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
    hash: 'tool-journal',
    path: '/tools/journal',
    paneId: 'journal',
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
    hash: 'tool-vault',
    path: '/tools/vault',
    paneId: 'vault',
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
  hash: 'vol-tools',
  path: '/tools',
  title: 'All Tools',
  eyebrow: 'Trainer Profile · Companion Tools',
  subtitle: 'Every LiveSync, playthrough, and companion tool in one place.',
};

export const TOOL_PAGE_BY_ID: Readonly<Record<string, ToolPageDef>> = Object.fromEntries(
  TOOL_PAGES.map((p) => [p.id, p]),
);

const TOOL_HASH_ALIASES: Readonly<Record<string, ToolPageId>> = {
  // Tools hub → All Tools directory
  'vol-tools': 'all',
  tools: 'all',
  hub: 'all',
  all: 'all',
  'vol-sync': 'sync',
  'vol-profile': 'profile',
  'view-profile': 'profile',
  overview: 'profile',
  profile: 'profile',
  'tool-profile': 'profile',
  sync: 'sync',
  'tool-sync': 'sync',
  livesync: 'sync',
  'tool-team': 'team',
  team: 'team',
  'tool-boxes': 'boxes',
  boxes: 'boxes',
  'tool-completion': 'completion',
  completion: 'completion',
  tracker: 'completion',
  'tool-calc': 'calc',
  calc: 'calc',
  'tool-shiny': 'shiny',
  shiny: 'shiny',
  'tool-unova': 'unova',
  unova: 'unova',
  'tool-zones': 'zones',
  zones: 'zones',
  'tool-trainers': 'trainers',
  trainers: 'trainers',
  'trainer-dex': 'trainers',
  trainerdex: 'trainers',
  'tool-journal': 'journal',
  journal: 'journal',
  'tool-compare': 'compare',
  compare: 'compare',
  'tool-vault': 'vault',
  vault: 'vault',
};

export function resolveToolPageId(raw?: string | null): ToolPageId {
  const clean = (raw || '').replace(/^#/, '').toLowerCase();

  if (!clean) {
    return 'profile';
  }

  return Object.hasOwn(TOOL_HASH_ALIASES, clean) ? (TOOL_HASH_ALIASES[clean] ?? 'all') : 'all';
}

export function hashForToolPage(pageId: ToolPageId): string {
  if (pageId === 'all') {
    return TOOLS_INDEX.hash;
  }

  return TOOL_PAGE_BY_ID[pageId]?.hash || TOOLS_INDEX.hash;
}

/** Pathname for a companion tool page (`/tools/:id`). */
export function pathForToolPage(pageId: ToolPageId): string {
  if (pageId === 'all') {
    return TOOLS_INDEX.path;
  }

  return TOOL_PAGE_BY_ID[pageId]?.path || TOOLS_INDEX.path;
}

export function isToolAnchor(anchorId: string): boolean {
  const clean = (anchorId || '').replace(/^#/, '').toLowerCase();

  return (
    clean === 'vol-sync' ||
    clean === 'vol-tools' ||
    clean === 'vol-profile' ||
    clean === 'view-profile' ||
    clean.startsWith('tool-') ||
    clean.startsWith('pf-')
  );
}
