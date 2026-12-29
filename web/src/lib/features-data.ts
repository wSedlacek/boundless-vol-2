/**
 * Player-facing Features catalog for Base Boundless Black 2 (v1.1.0), Vol. I,
 * Pokémon Unwritten, and the Native New 3DS Port.
 * Rendered by FeaturesView.svelte and verified by web/tests/features.test.ts.
 */

type FeatureTone = 'amber' | 'sky' | 'emerald' | 'violet' | 'rose' | 'teal';

type FeatureLayer = 'base' | 'vol1' | 'unwritten' | '3ds';

export type CreditKind = 'external' | 'extended' | 'inspired';

interface FeatureCredit {
  /** Short attribution chip label (e.g. "magickappy", "mymicrowaveisdry-web + Vol. I"). */
  label: string;
  /** Target CreditEntry.id on /credits so clicking jumps directly to full attribution. */
  creditId: string;
  /** Whether the feature is directly from an upstream author, extended by Vol. I, or design-inspired. */
  kind: CreditKind;
}

interface FeatureHighlight {
  label: string;
  value: string;
}

export interface FeatureMediaPlaceholder {
  /** Stable asset ID used as filename stem when real media is captured (e.g. media-vol1-battle-info). */
  id: string;
  kind: 'clip' | 'screenshot';
  /** Expected framing ratio for the placeholder canvas. */
  aspect: 'ds-dual' | 'ds-single' | '3ds-wide' | '3ds-dual';
  title: string;
  /** Concise shot list telling maintainers exactly what to capture. */
  capturePrompt: string;
  platforms: string;
  /** Optional real image/video URL once captured; renders placeholder frame when omitted. */
  src?: string;
}

export interface FeatureEntry {
  id: string;
  name: string;
  layer: FeatureLayer;
  category: string;
  blurb: string;
  details: string;
  /** Compact chip beside the title (e.g. SELECT, Options, Opt-in). */
  badge?: string;
  /** Attribution chip when authored externally, built on an upstream patch, or design-inspired. */
  credit?: FeatureCredit;
  highlights?: Array<FeatureHighlight>;
  tags?: Array<string>;
  /** Optional clip/screenshot showcase slot attached to flagship features. */
  media?: FeatureMediaPlaceholder;
  /** In-guide deep link (hash without #). */
  guideHref?: string;
  guideLabel?: string;
}

interface FeatureCategory {
  id: string;
  label: string;
  icon: string;
  summary: string;
  entries: Array<FeatureEntry>;
}

interface FeatureGroup {
  id: FeatureLayer;
  anchor: string;
  kicker: string;
  title: string;
  shortTitle: string;
  tagline: string;
  intro: string;
  icon: string;
  tone: FeatureTone;
  saveNote?: string;
  categories: Array<FeatureCategory>;
  /** Flattened entries across all categories for search, counts, and tests. */
  entries: Array<FeatureEntry>;
}

export interface LayerOverviewPoint {
  label: string;
  detail: string;
}

export interface LayerOverviewCard {
  id: FeatureLayer;
  step: string;
  anchor: string;
  name: string;
  role: string;
  platforms: string;
  saveSpec: string;
  tone: FeatureTone;
  icon: string;
  summary: string;
  points: ReadonlyArray<LayerOverviewPoint>;
}

interface MoveExpansionStep {
  id: string;
  label: string;
  sublabel: string;
  moves: number;
  tms: number;
  deltaMoves: string;
  deltaTms: string;
  tone: 'muted' | 'amber' | 'sky' | 'emerald';
}

export const FEATURES_START_NOTE = {
  headline: 'Start a fresh save for Pokémon Unwritten',
  summary:
    'Pokémon Unwritten reassigns species abilities, learnsets, and trainer rosters inside a 2 MiB three-act save. Gen 5 stores each Pokémon’s ability index inside the save file, so loading an old save produces mismatched abilities. Always start a new game.',
  layers:
    'Vol. I uses the shared 1 MiB boundless-1m save on DS, melonDS, and New 3DS. Pokémon Unwritten uses its own 2 MiB New 3DS save.',
} as const;

export const MOVE_EXPANSION_STEPS: ReadonlyArray<MoveExpansionStep> = [
  {
    id: 'vanilla',
    label: 'Retail Black 2',
    sublabel: 'Original Gen 5 ROM',
    moves: 559,
    tms: 95,
    deltaMoves: 'Baseline',
    deltaTms: 'TM01–TM95',
    tone: 'muted',
  },
  {
    id: 'base',
    label: 'Base BB2 v1.1.0',
    sublabel: 'magickappy',
    moves: 758,
    tms: 194,
    deltaMoves: '+199 moves',
    deltaTms: '+99 TMs (TM96–194)',
    tone: 'amber',
  },
  {
    id: 'vol1',
    label: 'Vol. I',
    sublabel: 'Keeps Base moves and save compat',
    moves: 758,
    tms: 194,
    deltaMoves: 'Same 758 moves as Base',
    deltaTms: 'TM01–TM194',
    tone: 'sky',
  },
  {
    id: 'unwritten',
    label: 'Unwritten',
    sublabel: '+ Definitive moves & full rebalance',
    moves: 822,
    tms: 199,
    deltaMoves: '+63 unique moves · 301 revised',
    deltaTms: '+5 TMs (TM195–199) · 1,081 grants',
    tone: 'emerald',
  },
];

export const LAYER_OVERVIEW_CARDS: ReadonlyArray<LayerOverviewCard> = [
  {
    id: 'base',
    step: '01',
    anchor: 'features-base',
    name: 'Base Boundless Black 2',
    role: 'Foundation · v1.1.0 by magickappy',
    platforms: 'DS & New 3DS',
    saveSpec: '1 MiB save',
    tone: 'amber',
    icon: 'icon-[lucide--layers]',
    summary:
      'Turns retail Pokémon Black 2 into a nine-generation, two-region RPG. Every build in this project starts here.',
    points: [
      {
        label: 'Full National Dex',
        detail: '1,025 Pokémon through Scarlet & Violet, regional forms, Fairy type, and Mega Evolution.',
      },
      {
        label: 'Johto post-Unova campaign',
        detail: 'Sail to Olivine City after the Unova League for 8 more Gyms, the Johto League, and Red on Mt. Silver.',
      },
      {
        label: 'Modern moves & TMs',
        detail: '758 moves (+199 over retail Black 2), TM01–TM194, and Gen 6–9 battle mechanics.',
      },
      {
        label: 'Built-in quality of life',
        detail: 'Following Pokémon, DexNav, Global EXP Share, Bag HMs, Party Move Relearner, and 1/512 shiny odds.',
      },
    ],
  },
  {
    id: 'vol1',
    step: '02',
    anchor: 'features-vol1',
    name: 'Vol. I',
    role: 'Engine, UI, Audio & Modes',
    platforms: 'DS & New 3DS',
    saveSpec: 'Loads Base v1.1.0 saves',
    tone: 'sky',
    icon: 'icon-[lucide--zap]',
    summary:
      'Upgrades the battle HUD, Pokédex, wild overworld, audio, and menus while leaving Base Boundless Black 2’s balance and progression intact.',
    points: [
      {
        label: 'Battle HUD & smart AI',
        detail:
          'Dual-type badges, effectiveness and catch-rate pills, Quick Throw (X), Battle Scan (L/R), reusable held items, and shared-C enemy AI.',
      },
      {
        label: 'Overworld & Strategy Dex',
        detail:
          'Wild temperaments that chase or flee, SELECT Portable PC and season control, a 5-tab Strategy Pokédex, rebuilt BW2 DexNav, and 100% Hidden Grotto respawns.',
      },
      {
        label: 'Sprites, skins & soundtrack',
        detail:
          'Playable Hilbert & Hilda, Black 2/White 2 UI themes with 8 accent colors, Complete OST (VIR8), 84 Legendary Transitions V32.3, and a 242-track Jukebox.',
      },
      {
        label: 'Opt-in Nuzlocke mode',
        detail:
          'Engine-enforced 122-area catch locks, permadeath, forced nicknames, and optional clauses offered once at New Game.',
      },
    ],
  },
  {
    id: 'unwritten',
    step: '03',
    anchor: 'features-unwritten',
    name: 'Pokémon Unwritten',
    role: '32-Badge, 5-Region Campaign & Balance Overhaul',
    platforms: 'New 3DS Exclusive',
    saveSpec: 'Separate 2 MiB save',
    tone: 'teal',
    icon: 'icon-[lucide--book-open]',
    summary:
      'Connects Black & White, Black 2, Johto, Connected Kanto, and Sinnoh on top of Vol. I, with every species, move, route, shop, and major trainer rebuilt.',
    points: [
      {
        label: 'Five connected regions',
        detail:
          'Play Act I as Hilbert in Black & White Unova, Act II as Rosa two years later, Act III across Johto, then open Connected Kanto’s 8 Gyms and the full Sinnoh region (8 Gyms, Distortion World, Cynthia, and Battle Frontier).',
      },
      {
        label: 'Rebuilt bosses & difficulty modes',
        detail:
          'Easy, Normal, and Challenge modes with Edge EXP level caps, 62 briefed Unova/Johto fights, Kanto and Sinnoh Gym/League teams, Mega Stone boss rewards, and fairer Subway/PWT sets.',
      },
      {
        label: 'Species, moves & abilities',
        detail:
          '187 type changes, 41 earlier evolutions, 63 Definitive Edition moves (822 total, TM01–TM199), 301 revised moves including Grass Cut and Rock Strength, and updated abilities.',
      },
      {
        label: 'All 1,025 species & offline Guide',
        detail:
          'Retabled encounters across Unova, Johto, Kanto (53 areas, 26 grottos), and Sinnoh (64 areas, 21 grottos, 18 legendaries) with zero breeding needed, paired with this offline Strategy Guide & Pokédex.',
      },
    ],
  },
  {
    id: '3ds',
    step: '04',
    anchor: 'features-3ds',
    name: 'Native New 3DS Port',
    role: 'Hardware Runtime · Runs Vol. I & Unwritten',
    platforms: 'New 3DS Hardware',
    saveSpec: '1 MiB (Vol. I) · 2 MiB (Unwritten)',
    tone: 'violet',
    icon: 'icon-[lucide--gamepad-2]',
    summary:
      'Compiled native ARM11 C port that runs both Vol. I and Pokémon Unwritten directly from the 3DS HOME Menu with widescreen rendering, online play, and LiveSync.',
    points: [
      {
        label: 'Widescreen, 60 FPS & 3D',
        detail:
          'Native 400×240 projection with 2×2 supersampling, 60 FPS presentation, stereoscopic 3D depth, and Smooth/Crisp sprite filters.',
      },
      {
        label: 'Online multiplayer & LinkRoom',
        detail:
          'Up to 8-player shared overworld with Following Pokémon, tunneled Union Room and IR battles, plus built-in GTS, Wonder Trade, and Mystery Gift.',
      },
      {
        label: 'ZL 4× fast-forward',
        detail:
          'Hold ZL for 4× overworld and battle speed with steady audio and automatic 1× in menus, fishing prompts, and FMVs.',
      },
      {
        label: 'C-Gear LiveSync',
        detail:
          'Direct LAN TLS sync mirrors your party, PC Boxes, badges, battle state, and map location straight into this Strategy Guide.',
      },
    ],
  },
];

function buildGroup(config: Omit<FeatureGroup, 'entries'>): FeatureGroup {
  return {
    ...config,
    entries: config.categories.flatMap((c) => c.entries),
  };
}

export const FEATURE_GROUPS: ReadonlyArray<FeatureGroup> = [
  buildGroup({
    id: 'base',
    shortTitle: 'Base BB2',
    anchor: 'features-base',
    kicker: 'Layer 01 · Boundless Black 2 v1.1.0',
    title: 'Base Boundless Black 2',
    tagline: 'Everything in magickappy’s original Gen 5 expansion stays intact across Vol. I, Unwritten, and New 3DS.',
    intro:
      'Before Vol. I or Unwritten touch a single byte, magickappy’s Boundless Black 2 expands retail Black 2 to nine generations and two regions. Knowing what Base already includes makes it clear what later layers add.',
    icon: 'icon-[lucide--layers]',
    tone: 'amber',
    saveNote: 'Defines the 1 MiB Boundless save layout (40 PC Boxes, extended Dex, expanded Bag).',
    categories: [
      {
        id: 'base-world-roster',
        label: 'Roster, Mechanics & Second Region',
        icon: 'icon-[lucide--globe]',
        summary: 'All nine generations of Pokémon, Mega Evolution, modern moves, and the Johto region.',
        entries: [
          {
            id: 'base-gen1-9-dex',
            name: 'Full Gens 1–9 National Dex',
            layer: 'base',
            category: 'base-world-roster',
            badge: '1,025 Pokémon',
            credit: { label: 'magickappy & artists', creditId: 'boundless-black-2', kind: 'external' },
            blurb: 'Every Pokémon through Scarlet & Violet with Gen 5 animated sprites, cries, and regional forms.',
            details:
              'Includes Alolan, Galarian, Hisuian, and Paldean forms, the Fairy type, modern abilities, 40 PC Boxes, and community-drawn animated Gen 5 battle sprites and box icons.',
            highlights: [
              { label: 'Species', value: '1,025 + forms' },
              { label: 'Typing', value: 'Fairy type' },
              { label: 'PC Storage', value: '40 Boxes' },
            ],
            tags: ['Gens 1–9', 'Regional Forms', 'Fairy'],
          },
          {
            id: 'base-megas',
            name: 'Mega Evolution & Primal Reversion',
            layer: 'base',
            category: 'base-world-roster',
            badge: 'Battle',
            credit: { label: 'magickappy', creditId: 'boundless-black-2', kind: 'external' },
            blurb: 'In-battle Mega Evolutions, Primal Reversions, and Gigantamax forms reworked as Megas.',
            details:
              'Places Mega Stones across Unova and Johto, bringing Legends: Z-A Megas and Gigantamax designs into standard battle rules as Mega forms instead of 2×-HP Dynamax.',
            media: {
              id: 'media-base-mega-evolution',
              kind: 'clip',
              aspect: 'ds-single',
              title: 'Mega Evolution Transformation',
              capturePrompt:
                'Short battle clip showing a Mega Evolution triggering mid-turn with animation and stat surge.',
              platforms: 'NDS · 3DS',
              src: '/media/features/media-base-mega-evolution.mp4',
            },
            tags: ['Mega Stones', 'Primal', 'G-Max Megas'],
          },
          {
            id: 'base-johto',
            name: 'Full Johto Second Region',
            layer: 'base',
            category: 'base-world-roster',
            badge: '16 Badges',
            credit: { label: 'magickappy', creditId: 'boundless-black-2', kind: 'external' },
            blurb: 'Sail from Unova to Olivine City for 8 Johto Gyms, the Johto League, and Red on Mt. Silver.',
            details:
              'Continues past the Unova League with a sequel story featuring N, cameos from Sinnoh, Kalos, and Alola trainers, and a 16-badge progression across both regions.',
            media: {
              id: 'media-base-johto-overworld',
              kind: 'screenshot',
              aspect: 'ds-single',
              title: 'Johto Region Overworld (Ecruteak City)',
              capturePrompt:
                'Overworld screenshot in Olivine City or Ecruteak City with a Gen 5 follower sprite active.',
              platforms: 'NDS · 3DS',
              src: '/media/features/media-base-johto-overworld.webp',
            },
            tags: ['Johto', 'Mt. Silver', 'Cross-Gen Story'],
          },
          {
            id: 'base-modern-moves',
            name: '758 Modern Moves & TM01–TM194',
            layer: 'base',
            category: 'base-world-roster',
            badge: '+199 vs B2',
            credit: { label: 'magickappy', creditId: 'boundless-black-2', kind: 'external' },
            blurb: 'Adds 199 moves beyond retail Black 2 and expands the TM bag from 95 to 194.',
            details:
              'Carries Gen 6–9 battle mechanics, modern held items, and v1.1.0 signature attacks such as Population Bomb, Gigaton Hammer, Rage Fist, and Thousand Arrows.',
            highlights: [
              { label: 'Named Moves', value: '758 (+199)' },
              { label: 'TMs', value: 'TM01–TM194' },
              { label: 'Mechanics', value: 'Gen 6–9 rules' },
            ],
            tags: ['758 Moves', 'TM01–194', 'v1.1.0'],
          },
        ],
      },
      {
        id: 'base-qol-foundation',
        label: 'Built-In QoL & Overworld Core',
        icon: 'icon-[lucide--sparkles]',
        summary: 'Quality-of-life systems already built into Base Boundless Black 2.',
        entries: [
          {
            id: 'base-followers-dexnav',
            name: 'Following Pokémon & Original DexNav',
            layer: 'base',
            category: 'base-qol-foundation',
            badge: 'Field',
            credit: { label: 'magickappy', creditId: 'boundless-black-2', kind: 'external' },
            blurb: 'Your lead Pokémon walks behind you on the map, and C-Gear DexNav chains wild encounters.',
            details:
              'Every species has an overworld follower sprite. Chaining encounters with DexNav boosts hidden ability odds, egg moves, and IVs.',
            tags: ['Followers', 'DexNav'],
          },
          {
            id: 'base-core-qol',
            name: 'Modern Training & Party QoL',
            layer: 'base',
            category: 'base-qol-foundation',
            badge: 'Core QoL',
            credit: { label: 'magickappy', creditId: 'boundless-black-2', kind: 'external' },
            blurb: 'Global EXP Share, Bag HMs, Party Move Relearner, IV/EV viewer, and 1/512 shiny odds.',
            details:
              'Use field HMs straight from the Bag without teaching them, relearn or forget moves (including HMs) from the Party screen, and customize builds with Nature Mints, Ability Capsules, Ability Patches, and Bottle Caps.',
            tags: ['EXP Share', 'Bag HMs', '1/512 Shiny'],
          },
          {
            id: 'base-trainers-facilities',
            name: 'Reworked Trainers & Battle Facilities',
            layer: 'base',
            category: 'base-qol-foundation',
            badge: 'Battles',
            credit: { label: 'magickappy', creditId: 'boundless-black-2', kind: 'external' },
            blurb: 'Updated story trainers, Battle Subway rosters, and PWT teams across all nine generations.',
            details:
              'Replaces retail Black 2 teams with Gens 1–9 species and Megas while keeping Base Boundless’s original encounter tables and badge level caps. Vol. I preserves this balance; Unwritten rebuilds it.',
            tags: ['Trainers', 'Battle Subway', 'PWT'],
          },
        ],
      },
    ],
  }),

  buildGroup({
    id: 'vol1',
    shortTitle: 'Vol. I',
    anchor: 'features-vol1',
    kicker: 'Layer 02 · Engine, UI, Audio & Modes',
    title: 'Vol. I: Engine, UI, QoL & Modes',
    tagline:
      'Upgrades the battle HUD, Pokédex, wild overworld, audio, and hunting tools without changing Base’s progression.',
    intro:
      'Vol. I folds community patches and custom C engine hooks into one conflict-free build with parity across Nintendo DS and the native New 3DS port. Existing Base v1.1.0 saves load as-is.',
    icon: 'icon-[lucide--zap]',
    tone: 'sky',
    saveNote: 'Compatible with existing Base Boundless Black 2 v1.1.0 1 MiB saves.',
    categories: [
      {
        id: 'vol1-battle',
        label: 'Battle Tools & AI',
        icon: 'icon-[lucide--swords]',
        summary: 'Readable battle HUD, one-press Poké Ball throws, opponent scouting, reusable items, and sharper AI.',
        entries: [
          {
            id: 'battle-info',
            name: 'Battle Info HUD & Capture Odds',
            layer: 'vol1',
            category: 'vol1-battle',
            badge: 'Default ON',
            credit: { label: 'mymicrowaveisdry-web + Vol. I', creditId: 'bb2-patch-collection', kind: 'extended' },
            blurb: 'Dual-type badges, move and target effectiveness pills, and color-coded Battle Bag catch odds.',
            details:
              'On by default. Draws 9×9 diagonal-split dual-type badges beside HP bars, marks caught species with a Poké Ball icon, labels move effectiveness on both move-select and Double/Triple target-select, and shows live catch percentages in the Battle Bag.',
            media: {
              id: 'media-vol1-battle-info',
              kind: 'screenshot',
              aspect: 'ds-dual',
              title: 'Battle Info HUD: Type Badges & Effectiveness',
              capturePrompt: 'Castelia Sewers Double Battle showing 9x9 dual-type badges and move effectiveness pills.',
              platforms: 'NDS · 3DS',
              src: '/media/features/media-vol1-battle-info.webp',
            },
            tags: ['Type Badges', 'Effectiveness', 'Catch %'],
          },
          {
            id: 'quick-throw',
            name: 'Quick Throw Poké Ball',
            layer: 'vol1',
            category: 'vol1-battle',
            badge: 'X or touch',
            blurb: 'Throw your last used Poké Ball straight from the battle root menu.',
            details:
              'In single-target wild encounters, the top bar shows (X), your last thrown Poké Ball, remaining count, and current catch rate. Press X or tap the bar to throw without opening the Bag. Respects Nuzlocke area catch locks.',
            media: {
              id: 'media-vol1-quick-throw',
              kind: 'clip',
              aspect: 'ds-dual',
              title: 'Quick Throw via X Button',
              capturePrompt:
                'Short clip in a wild battle pressing X on the root menu to instantly throw the last-used Poké Ball.',
              platforms: 'NDS · 3DS',
              src: '/media/features/media-vol1-quick-throw.mp4',
            },
            tags: ['Quick Throw', 'Wild Battles'],
          },
          {
            id: 'mega-evolve',
            name: 'Fight-Screen Mega Evolve Button',
            layer: 'vol1',
            category: 'vol1-battle',
            badge: 'Fight',
            blurb: 'Arm Mega Evolution from a dedicated hex touch button right on the Fight screen.',
            details:
              'Once you carry the Key Stone and a matching Mega Stone, tap the hex touch button on the move menu to arm Mega Evolution on DS hardware, emulators, and New 3DS.',
            guideHref: 'controls-options',
            guideLabel: 'Controls & Options',
            tags: ['Mega Evolve', 'Touch UI'],
          },
          {
            id: 'battle-scan',
            name: 'Battle Scan',
            layer: 'vol1',
            category: 'vol1-battle',
            badge: 'Hold L/R',
            credit: { label: 'Cascade W2', creditId: 'cascade-white-2', kind: 'inspired' },
            blurb: 'Hold L or R while opening Pokémon or Summary in battle to inspect the opposing team.',
            details:
              'Opens a read-only summary of the enemy’s typing, stats, moves, held items, and abilities so you can plan switches and damage rolls from real information.',
            media: {
              id: 'media-vol1-battle-scan',
              kind: 'screenshot',
              aspect: 'ds-dual',
              title: 'Battle Scan Opponent Roster',
              capturePrompt:
                'Hold L/R during a trainer battle to inspect the opposing leader’s full team and held items.',
              platforms: 'NDS · 3DS',
              src: '/media/features/media-vol1-battle-scan.webp',
            },
            guideHref: 'trainers-school',
            guideLabel: 'Trainer’s School',
            tags: ['Opponent Info', 'Hold L/R'],
          },
          {
            id: 'unwritten-ai',
            name: 'Boundless Enemy Battle AI',
            layer: 'vol1',
            category: 'vol1-battle',
            badge: 'Shared C',
            credit: { label: 'Cascade W2', creditId: 'cascade-white-2', kind: 'inspired' },
            blurb:
              'Trainers check KO ranges, Speed order, immunities, and entry hazards before attacking or switching.',
            details:
              'Built from shared C policy code compiled on both NDS and New 3DS. Opponents check real damage and Speed matchups, stop feeding immunity abilities, account for Stealth Rock and Spikes on switch-in, avoid hitting multi-battle partners, and gate knowledge of your moves by difficulty.',
            tags: ['Smart AI', 'Hazard Aware', 'NDS + 3DS'],
          },
          {
            id: 'reusable-items',
            name: 'Reusable Battle Held Items',
            layer: 'vol1',
            category: 'vol1-battle',
            badge: 'Always ON',
            blurb: 'Consumable battle held items return to your Pokémon after the fight ends.',
            details:
              'Focus Sash, Berries, type Gems, Booster Energy, Air Balloon, White/Mental/Power Herbs, Red Card, Eject Button, and Weakness Policy still activate once per battle, then restore automatically afterward.',
            tags: ['Focus Sash', 'Berries', 'No Re-farming'],
          },
        ],
      },
      {
        id: 'vol1-overworld',
        label: 'Overworld & Exploration',
        icon: 'icon-[lucide--compass]',
        summary: 'Roaming wild Pokémon, quick field utilities, landmark flying, and guaranteed Hidden Grottos.',
        entries: [
          {
            id: 'aggressive-overworld',
            name: 'Overworld Encounters & Wild Temperaments',
            layer: 'vol1',
            category: 'vol1-overworld',
            badge: 'Options toggle',
            credit: { label: 'r/PkmnBoundlessBlack2 + Vol. I', creditId: 'overworld-encounters', kind: 'extended' },
            blurb: 'Wild Pokémon roam tall grass and react to your approach by chasing, searching, or fleeing.',
            details:
              'Integrates community Overworld Encounters cleanly with Nuzlocke and save rules, then adds 7 species temperaments (Timid through Ferocious) with per-spawn PID variation. Aggressive spawns notice you with …, chase with an angry bubble at Speed-scaled pace, search with ? if you leave grass, and pounce with !. Skittish, outmatched, or Repelled spawns visibly run away. Toggle OVERWORLD ENC. off anytime for classic random grass.',
            highlights: [
              { label: 'Temperaments', value: '7 tiers (Timid to Ferocious)' },
              { label: 'Reactions', value: '… Notice · Angry Chase · ? Search · Flee' },
              { label: 'Repels', value: 'Lower-level spawns flee on sight' },
            ],
            media: {
              id: 'media-vol1-temperaments',
              kind: 'clip',
              aspect: 'ds-single',
              title: 'Wild Pokémon Temperaments in Action',
              capturePrompt:
                '8–12s clip showing a bold wild Pokémon noticing (…), chasing with angry bubble, searching (?) on terrain exit, and a repelled/timid spawn fleeing.',
              platforms: 'NDS · 3DS',
              src: '/media/features/media-vol1-temperaments.mp4',
            },
            tags: ['Overworld', 'Chase & Flee', 'Repel'],
          },
          {
            id: 'select-menu',
            name: 'Extended SELECT Quick Menu',
            layer: 'vol1',
            category: 'vol1-overworld',
            badge: 'SELECT',
            blurb:
              'Portable PC, persistent Change Season, 1-hour Day Cycle, Auto Run, and Wii-unlocked Infinite Repel.',
            details:
              'Press SELECT while standing in the overworld. Open Portable PC anywhere, force any season (Auto, Spring, Summer, Autumn, Winter) for seasonal spawns and Castelia Sewers water levels, run a 1-hour Fake RTC Day Cycle without disturbing daily events, toggle Auto Run, or enable Infinite Repel after unlocking it on your Aspertia Wii.',
            media: {
              id: 'media-vol1-select-menu',
              kind: 'screenshot',
              aspect: 'ds-single',
              title: 'SELECT Quick Menu',
              capturePrompt:
                'Overworld screenshot with the SELECT menu open showing Portable PC, Change Season, Day Cycle, and Auto Run.',
              platforms: 'NDS · 3DS',
              src: '/media/features/media-vol1-select-menu.webp',
            },
            guideHref: 'controls-options',
            guideLabel: 'Full controls guide',
            tags: ['Portable PC', 'Seasons', 'Fake RTC', 'Auto Run'],
          },
          {
            id: 'fly-landmarks',
            name: 'Fly to 15 Outdoor Landmarks',
            layer: 'vol1',
            category: 'vol1-overworld',
            badge: 'Town Map',
            credit: { label: 'mymicrowaveisdry-web', creditId: 'bb2-patch-collection', kind: 'external' },
            blurb: 'Fly directly to major dungeons and landmarks outside cities once you visit them.',
            details:
              'Adds 15 non-city Fly points (including Floccesy Ranch and Giant Chasm) to the Town Map after you reach their entrance, cutting down route backtracking.',
            tags: ['Fast Travel', '15 Landmarks'],
          },
          {
            id: 'grotto-respawn',
            name: '100% Hidden Grotto Respawn',
            layer: 'vol1',
            category: 'vol1-overworld',
            badge: '256 steps',
            blurb: 'Every empty Hidden Grotto refills after 256 steps instead of rolling a 5% chance.',
            details:
              'Replaces retail Black 2’s 5% refill check with a guaranteed respawn across all 20 Hidden Grottos, removing hours of empty step loops when hunting Hidden Abilities.',
            tags: ['Hidden Grottos', 'Zero RNG'],
          },
        ],
      },
      {
        id: 'vol1-pokedex',
        label: 'Pokédex & DexNav',
        icon: 'icon-[lucide--book-open]',
        summary: 'In-game stat and learnset reference plus a rebuilt BW2-native radar.',
        entries: [
          {
            id: 'strategy-dex',
            name: 'In-Game Strategy Guide Pokédex',
            layer: 'vol1',
            category: 'vol1-pokedex',
            badge: '5 Tabs',
            blurb:
              'Habitat-first Pokédex showing live base stats, abilities, weaknesses, interactive evolution jumps, and full learnsets.',
            details:
              'Opens to Habitat Dex (with National Dex beside it) and organizes the bottom bar into INFO, AREA, MOVES, CRY, and FORMS. Press SELECT on INFO to swap between Stats/Abilities/Weaknesses/Evolution jumps and Immunities/Resistances/Training & Breeding; press START to cycle forms; inspect LVL, TM, EGG, and TUTOR moves on MOVES; and read widened 240px Mega and Regional entries.',
            media: {
              id: 'media-vol1-strategy-dex',
              kind: 'clip',
              aspect: 'ds-dual',
              title: 'In-Game Strategy Pokédex Walkthrough',
              capturePrompt:
                'Clip cycling INFO page 1/2 (stats, abilities, weaknesses, evo jump) and the 4-tab MOVES inspector (LVL/TM/EGG/TUT).',
              platforms: 'NDS · 3DS',
              src: '/media/features/media-vol1-strategy-dex.mp4',
            },
            tags: ['Stats & Type Chart', 'Evo Jumps', 'Move Inspector'],
          },
          {
            id: 'dexnav',
            name: 'Native-BW2 DexNav Redesign',
            layer: 'vol1',
            category: 'vol1-pokedex',
            badge: 'C-Gear',
            credit: { label: 'mymicrowaveisdry-web + Vol. I', creditId: 'bb2-patch-collection', kind: 'extended' },
            blurb: 'Scan for any wild species on your current route, even unseen ones, in a native BW2 CRT layout.',
            details:
              'Replaces Boundless’s stock DexNav panel with a zero-permanent-RAM BW2 Pokédex and Dowsing Machine interface featuring touch species selection, ORAS shiny chain odds, and level-cap compliance.',
            media: {
              id: 'media-vol1-dexnav',
              kind: 'screenshot',
              aspect: 'ds-dual',
              title: 'Native-BW2 DexNav Overworld Radar',
              capturePrompt: 'Screenshot showing the rebuilt BW2-native DexNav species grid and overworld radar panel.',
              platforms: 'NDS · 3DS',
              src: '/media/features/media-vol1-dexnav.webp',
            },
            tags: ['Unseen Search', 'ORAS Odds', 'Touch UI'],
          },
        ],
      },
      {
        id: 'vol1-shiny',
        label: 'Shiny Hunting',
        icon: 'icon-[lucide--sparkles]',
        summary: 'Tools that keep full-odds, DexNav, and static shiny hunts fast and mistake-proof.',
        entries: [
          {
            id: 'shiny-sparkle',
            name: 'Shiny Sparkle & Wild Escape Guard',
            layer: 'vol1',
            category: 'vol1-shiny',
            badge: 'Always ON',
            credit: { label: 'mymicrowaveisdry-web', creditId: 'bb2-patch-collection', kind: 'external' },
            blurb: 'Visual and audio cues on shiny encounters plus a confirmation prompt before fleeing a shiny.',
            details:
              'Shiny Sparkle, ORAS DexNav shiny checks, and Shiny Odds displays stay enabled by default. Attempting to run from a wild shiny prompts for confirmation so habit never costs you a catch.',
            tags: ['Shiny Sparkle', 'Escape Prompt'],
          },
          {
            id: 'static-reroll',
            name: 'Save-Scum-Free Static Re-roll',
            layer: 'vol1',
            category: 'vol1-shiny',
            badge: 'Statics',
            credit: { label: 'mymicrowaveisdry-web', creditId: 'bb2-patch-collection', kind: 'external' },
            blurb: 'Flee a static encounter and re-roll its shiny and stat spread immediately by pressing A.',
            details:
              'Running from a static encounter asks “Meet the Pokémon again?” Choosing YES puts you back in front of the sprite so pressing A rolls a fresh encounter without soft resetting.',
            tags: ['No Soft Reset', 'Legendaries'],
          },
        ],
      },
      {
        id: 'vol1-qol',
        label: 'Speed & Everyday QoL',
        icon: 'icon-[lucide--gauge]',
        summary: 'Cuts waiting time out of text, battle bars, healing, saving, catching, and bag management.',
        entries: [
          {
            id: 'instant-ui',
            name: 'Instant UI & 2× Fast Battles',
            layer: 'vol1',
            category: 'vol1-qol',
            badge: 'Options',
            credit: { label: 'mymicrowaveisdry-web + Vol. I', creditId: 'bb2-patch-collection', kind: 'extended' },
            blurb: 'Instant dialogue and HP/EXP bars kept separate from 2× battle animation speed.',
            details:
              'Instant UI snaps text boxes and HP/EXP bars immediately without speeding up walking. Fast Battles toggles 2× battle animations on its own line in Options.',
            tags: ['Instant Text', 'Fast Bars', '2× Battles'],
          },
          {
            id: 'fast-centers',
            name: 'Fast Pokémon Centers & Quick Save',
            layer: 'vol1',
            category: 'vol1-qol',
            badge: 'Always ON',
            blurb: 'One-press Pokémon Center healing and animation-free saving.',
            details:
              'Talking to Nurse Joy heals your team right away while keeping the healing jingle, Nuzlocke fainted-slot protection, and Pokérus notice. Quick Save skips the save animation on both DS and New 3DS.',
            tags: ['Fast Heal', 'Quick Save'],
          },
          {
            id: 'capture-swap',
            name: 'Post-Capture Full-Party Swap',
            layer: 'vol1',
            category: 'vol1-qol',
            badge: 'Catching',
            blurb: 'Send a new catch straight into a full 6-Pokémon party.',
            details:
              'As long as your PC has an open slot, catching a 7th Pokémon opens the Party and Summary screens right away so you can swap any teammate (including Eggs) directly into the box.',
            tags: ['Party Swap', 'Box Send'],
          },
          {
            id: 'bag-autosort',
            name: 'Bag Auto-Sort, Party Rename & QWERTY',
            layer: 'vol1',
            category: 'vol1-qol',
            badge: 'Everyday QoL',
            blurb: 'Per-pocket Bag sorting, tap-to-rename in Summary, QWERTY keyboard default, and New Game overwrite.',
            details:
              'Bag Auto-Sort remembers each pocket’s sort order across Field and Battle Bags and fixes A–Z sorting across all 1,179+ Boundless items. Tap any nickname in Summary to rename on the spot, type on QWERTY by default, and start a New Game cleanly over an existing save.',
            tags: ['Auto-Sort', 'Tap Rename', 'QWERTY'],
          },
        ],
      },
      {
        id: 'vol1-customization',
        label: 'Customization & Audio',
        icon: 'icon-[lucide--music]',
        summary: 'Choose your protagonist, menu skin, Poké Balls, boss transitions, and soundtrack.',
        entries: [
          {
            id: 'bw1-protagonists',
            name: 'Hilbert & Hilda Playable Protagonists',
            layer: 'vol1',
            category: 'vol1-customization',
            badge: 'New Game',
            blurb: 'Play as the original Black & White heroes with full overworld, battle, and portrait swaps.',
            details:
              'After choosing Boy or Girl at New Game, pick Nate/Rosa (keeping Boundless’s Light/Dark skin-tone choice) or Hilbert/Hilda. Swaps all 18 overworld animations, battle front/back sprites, Trainer Card art, mini icons, Fly animations, and Xtransceiver portraits.',
            media: {
              id: 'media-vol1-bw1-protagonists',
              kind: 'screenshot',
              aspect: 'ds-dual',
              title: 'Hilbert & Hilda 3D Trainer Style Picker',
              capturePrompt:
                'Screenshot of the New Game BW1/BW2 Trainer Style Picker or Hilbert/Hilda on the overworld & Trainer Card.',
              platforms: 'NDS · 3DS',
              src: '/media/features/media-vol1-bw1-protagonists.webp',
            },
            tags: ['Hilbert', 'Hilda', '10 Archives'],
          },
          {
            id: 'ui-color-theme',
            name: 'Black 2 / White 2 UI & 8-Color Accent Themes',
            layer: 'vol1',
            category: 'vol1-customization',
            badge: 'Options',
            blurb: 'Swap between Black 2 and White 2 menu skins and 8 accent colors anytime in Options.',
            details:
              'UI Theme changes palettes and frames across menus, battle HUD, Start Menu, Trainer Card, and intro screens on the fly without altering your save. Color Theme independently shifts accents across Blue, Pink, Red, Green, Purple, Gold, Teal, and Black.',
            media: {
              id: 'media-vol1-themes',
              kind: 'clip',
              aspect: 'ds-dual',
              title: 'Live UI Theme & Color Accent Switching',
              capturePrompt:
                'Short clip toggling UI THEME (Black 2 / White 2) and cycling COLOR THEME accents inside Options.',
              platforms: 'NDS · 3DS',
              src: '/media/features/media-vol1-themes.mp4',
            },
            tags: ['UI Theme', '8 Accent Colors'],
          },
          {
            id: 'ball-changer',
            name: 'Mom’s Poké Ball Changer',
            layer: 'vol1',
            category: 'vol1-customization',
            badge: 'Aspertia',
            credit: { label: 'mymicrowaveisdry-web', creditId: 'bb2-patch-collection', kind: 'external' },
            blurb: 'Move any party Pokémon into another Poké Ball from your Bag.',
            details:
              'Talk to Mom in Aspertia City anytime to transfer a party Pokémon into a different Poké Ball you own (consuming the new ball).',
            tags: ['Poké Balls', 'Cosmetic'],
          },
          {
            id: 'complete-ost',
            name: 'Complete Battle OST (V26)',
            layer: 'vol1',
            category: 'vol1-customization',
            badge: '54+ Themes',
            credit: { label: 'teezgo', creditId: 'bb2-ost-patch', kind: 'external' },
            blurb: 'Expanded battle soundtrack for major trainers, legendaries, mythicals, Johto, Gladion, and PWT.',
            details:
              'Deduplicates and repacks swan_sound_data.sdat to fit 54+ custom battle themes and streamed tracks inside a standard cartridge footprint.',
            tags: ['OST V26', 'Boss Music', 'Legendaries'],
          },
          {
            id: 'battle-transitions-v28',
            name: '84 Legendary Battle Transitions (V32.3)',
            layer: 'vol1',
            category: 'vol1-customization',
            badge: '84 Cut-Ins',
            credit: { label: 'teezgo + Vol. I', creditId: 'bb2-transitions-v28', kind: 'extended' },
            blurb:
              'Custom 3D battle intro animations for 84 legendary, mythical, and Ultra Beast encounters on DS and widescreen New 3DS.',
            details:
              'teezgo’s Battle Transitions V32.3 adds bespoke 3D intro sequences for 84 encounters across Gen 1–9 Legendaries, Mythicals, all 6 Regis, and all 11 Ultra Beasts. We ported the full dispatcher, SE profiles, and timing natively to New 3DS with 400×240 widescreen framing.',
            tags: ['Transitions V32.3', 'Legendaries', '3D Cut-Ins', 'Widescreen'],
          },
          {
            id: 'jukebox',
            name: 'In-Game Jukebox (242 Tracks)',
            layer: 'vol1',
            category: 'vol1-customization',
            badge: '11 Categories',
            credit: { label: 'CharizardMT + Vol. I', creditId: 'bb2-deluxe-jukebox', kind: 'extended' },
            blurb: 'Play any of 242 verified BGM tracks across the overworld and battles with save persistence.',
            details:
              'Adapted from CharizardMT’s Deluxe Edition Jukebox catalog for DS and New 3DS and audited track-by-track against teezgo’s OST V26. Your chosen track carries over across devices.',
            tags: ['242 Tracks', 'Persistent BGM'],
          },
        ],
      },
      {
        id: 'vol1-challenge',
        label: 'Challenge Modes',
        icon: 'icon-[lucide--skull]',
        summary: 'Self-imposed challenge rules enforced natively when you ask for them.',
        entries: [
          {
            id: 'nuzlocke',
            name: 'Built-In Opt-In Nuzlocke Challenge',
            layer: 'vol1',
            category: 'vol1-challenge',
            badge: 'Opt-in',
            credit: { label: 'mymicrowaveisdry-web', creditId: 'bb2-patch-collection', kind: 'external' },
            blurb:
              'Offered once at New Game (default No). Turn it on to enforce Nuzlocke rules in-engine for that save.',
            details:
              'Tracks first-encounter catch locks across 122 areas, enforces permadeath (no Pokémon Center, PC, script, or item revives; fainted slots gray out with Release only), requires nicknames, adds a whiteout menu (A continue, START title), and lets you toggle Dupes, Shiny, and Gifts/Statics/DexNav clauses.',
            highlights: [
              { label: 'Catch Lock', value: '122 tracked areas' },
              { label: 'Clauses', value: 'Dupes · Shiny · Gifts/Statics' },
              { label: 'Default', value: 'Off unless enabled at New Game' },
            ],
            tags: ['Permadeath', 'Nicknames', 'Dupes Clause'],
          },
        ],
      },
    ],
  }),

  buildGroup({
    id: 'unwritten',
    shortTitle: 'Unwritten',
    anchor: 'features-unwritten',
    kicker: 'Layer 03 · 32 Badges · 5 Regions · New 3DS Exclusive',
    title: 'Pokémon Unwritten: The 5-Region Campaign & Rebalance',
    tagline:
      'Three connected story acts across Black & White Unova, Black 2 Unova, and Johto, followed by Connected Kanto and the full Sinnoh region.',
    intro:
      'Start as Hilbert in Act I, continue two years later as Rosa in Act II through Giant Chasm’s Fracture, and cross Johto at Lv 5 in Act III. Clearing the true ending opens Unova’s Leagues, Connected Kanto’s 8 Gyms, Mt. Silver, and a fresh-start Sinnoh campaign from Twinleaf Town to Cynthia and the Battle Frontier.',
    saveNote: 'New 3DS exclusive. Uses a separate 2 MiB save file; always start a fresh game.',
    icon: 'icon-[lucide--book-open]',
    tone: 'teal',
    categories: [
      {
        id: 'unwritten-journeys',
        label: 'Five Regions: Unova, Johto, Kanto & Sinnoh',
        icon: 'icon-[lucide--signpost]',
        summary:
          'Three main story acts (24 Badges) leading into Connected Kanto (8 Gyms) and Sinnoh (8 Badges + Battle Frontier).',
        entries: [
          {
            id: 'unwritten-hilbert',
            name: 'Act I · Hilbert in Black & White Unova',
            layer: 'unwritten',
            category: 'unwritten-journeys',
            badge: '8 Badges · Cap 58',
            blurb: 'Play the original Unova campaign with Truth/Ideals branching through N’s Castle.',
            details:
              'Defeat King N and Ghetsis (Cap 58) to finish Act I. Hilbert’s party and PC Boxes stay safely set aside for later while his Pokédex progress carries directly into Act II.',
            media: {
              id: 'media-unwritten-act1-hilbert',
              kind: 'clip',
              aspect: '3ds-wide',
              title: 'Unwritten Act I: Hilbert in BW1 Accumula Town',
              capturePrompt:
                '60 FPS widescreen clip of Hilbert and his Oshawott follower arriving at Team Plasma’s rally in BW1 Accumula Town.',
              platforms: 'New 3DS',
              src: '/media/features/media-unwritten-act1-hilbert.mp4',
            },
            guideHref: 'v3-ch-1',
            guideLabel: 'Act I walkthrough',
            tags: ['Hilbert', 'BW1 Unova', 'N’s Castle'],
          },
          {
            id: 'unwritten-rosa',
            name: 'Act II & Act III · Rosa’s Unova Fracture & Johto',
            layer: 'unwritten',
            category: 'unwritten-journeys',
            badge: '16 More Badges',
            blurb: 'Cross Unova two years later through Giant Chasm, then start fresh at Lv 5 for Mainland Johto.',
            details:
              'After Ghetsis triggers the Pokédex Fracture and seals away Rosa’s Act II team until you return, Act III begins in Aspertia City with Grookey, Fennekin, or Popplio. Earn 8 Johto Badges, track down Hilbert in Dragon’s Den, catch Ho-Oh, rescue Hilbert and N from Team Rocket in Kanto, and complete Return #1 and Return #2.',
            media: {
              id: 'media-unwritten-act3-rosa',
              kind: 'clip',
              aspect: '3ds-wide',
              title: 'Unwritten Act III: Rosa in Mainland Johto',
              capturePrompt:
                '60 FPS widescreen clip of Rosa exploring Ecruteak City with her Act III starter Thwackey.',
              platforms: 'New 3DS',
              src: '/media/features/media-unwritten-act3-rosa.mp4',
            },
            tags: ['Rosa', 'Johto', 'Kanto Rescue'],
          },
          {
            id: 'unwritten-kanto',
            name: 'Connected Kanto · 8 Gyms, 53 Areas & 26 Grottos',
            layer: 'unwritten',
            category: 'unwritten-journeys',
            badge: 'Post Game · Cap 67–75',
            blurb:
              'Cross east from Reception Gate after the true ending to battle all eight Kanto Gym Leaders and explore Cerulean Cave.',
            details:
              'Challenge Brock, Misty, Lt. Surge, Erika, Janine, Sabrina, and Blaine in any order at Cap 67 before facing Blue in Viridian Gym at Cap 75. Connected Kanto adds 53 curated wild areas (Gen 1 families plus Alolan and Galarian forms) and 26 Hidden Grottos.',
            guideHref: 'v3-kanto',
            guideLabel: 'Kanto walkthrough',
            tags: ['8 Kanto Gyms', '53 Areas', '26 Grottos'],
          },
          {
            id: 'unwritten-sinnoh',
            name: 'Sinnoh (Platinum Reforged) · 8 Badges & Battle Frontier',
            layer: 'unwritten',
            category: 'unwritten-journeys',
            badge: 'Post Game · Cap 14–62',
            blurb:
              'Fly from Mistralton Airfield to Twinleaf Town for a fresh 8-badge Sinnoh run, Distortion World, Cynthia, and 5 Frontier facilities.',
            details:
              'Starts fresh in Twinleaf Town with Rowlet, Scorbunny, or Piplup while keeping your Unova/Johto PC sealed until Champion Cynthia falls. Ships 64 curated Sinnoh wild areas, 21 Hidden Grottos, 71 Platinum tracks in the Jukebox, a Sinnoh Badge Case page, five widescreen Battle Frontier facilities, and all 18 Sinnoh legendaries.',
            guideHref: 'v3-sinnoh',
            guideLabel: 'Sinnoh walkthrough',
            tags: ['8 Sinnoh Badges', 'Battle Frontier', '18 Legends'],
          },
        ],
      },
      {
        id: 'unwritten-reunion',
        label: 'Team Reunions, Switching & Post Game',
        icon: 'icon-[lucide--history]',
        summary: 'Reunite every act’s roster, swap protagonists on the fly, and revisit each era with Celebi.',
        entries: [
          {
            id: 'unwritten-encounters',
            name: 'Changing Habitats Across Two Years',
            layer: 'unwritten',
            category: 'unwritten-reunion',
            badge: '63 Specials',
            blurb: 'Familiar Unova routes shift their wild species between Act I and Act II, alongside retabled Johto.',
            details:
              'Returning to Unova two years later turns up new wild species on routes you already walked as Hilbert. After the true ending, 63 special encounters open across 49 sites; at shared Poké Ball spots, catch the active encounter and interact again for the next.',
            tags: ['Two Eras', '49 Sites'],
          },
          {
            id: 'unwritten-travel',
            name: 'SELECT Switching & Celebi Time Travel',
            layer: 'unwritten',
            category: 'unwritten-reunion',
            badge: 'Post Game',
            blurb: 'Swap between Rosa and Hilbert with SELECT after Kanto’s Power Plant, then travel eras with Celebi.',
            details:
              'Press B at all three of N’s prompts to let go of every Pokémon and start anew with Lv 5 Celebi. With Celebi in your party, Time Travel moves freely between Act I Post Game (Alder Cap 75), Act II Post Game (Iris Cap 67), and Act III Post Game (Indigo Plateau Cap 86 and Red on Mt. Silver at Cap 95).',
            tags: ['SELECT Swap', 'Time Travel', 'Cap 95 Red'],
          },
          {
            id: 'unwritten-vault',
            name: 'Multi-Act PC Storage (2 MiB Save)',
            layer: 'unwritten',
            category: 'unwritten-reunion',
            badge: '2 MiB Save',
            blurb: 'Every act’s team and PC Boxes stay stored cleanly until the reunion and final decision.',
            details:
              'Hilbert’s Act I and Johto Pokémon merge into your PC Boxes when he meets Rosa at Kanto’s Power Plant. Rosa recovers her Act II party and boxes at Return #1 in Giant Chasm before facing N’s choice in Accumula, where only the Trainer you keep retains their team.',
            tags: ['Multi-Act Boxes', 'New 3DS Only'],
          },
        ],
      },
      {
        id: 'unwritten-battles-guide',
        label: 'Bosses, Facilities & Companion Guide',
        icon: 'icon-[lucide--trophy]',
        summary:
          'Gym trainers telegraph their Leader’s plan ahead of time, and this offline Guide lets you scout teams and counters.',
        entries: [
          {
            id: 'unwritten-bosses',
            name: 'Route Trainers & 62 Major Battles',
            layer: 'unwritten',
            category: 'unwritten-battles-guide',
            badge: '1,139 Trainers',
            blurb: 'Tighter route fights leave room to build real answers for each Gym Leader and boss.',
            details:
              'Route trainers average two to three Pokémon and pay 20% more prize money. Every major battle has at least three catchable Pokémon families that counter its gameplan in every season, and 17 boss fights award the Mega Stone your opponent used.',
            media: {
              id: 'media-unwritten-boss-battle',
              kind: 'clip',
              aspect: 'ds-dual',
              title: 'Unwritten Gym Battle: Castelia Leader Burgh',
              capturePrompt:
                'Castelia Gym battle against Burgh showing the Silk Canopy field effect and a Lv. 24 cap counter team.',
              platforms: 'New 3DS',
              src: '/media/features/media-unwritten-boss-battle.mp4',
            },
            tags: ['17 Mega Stones', '34 Briefings'],
          },
          {
            id: 'unwritten-facilities',
            name: 'Battle Subway & Tournament Streaks',
            layer: 'unwritten',
            category: 'unwritten-battles-guide',
            badge: '7,136 Sets',
            blurb:
              'Strips cheap RNG loss conditions like Quick Claw, OHKO moves, and Bright Powder from facility streaks.',
            details:
              'Battle Subway and Pokémon World Tournament foes no longer run Quick Claw, Guillotine, Bright Powder, Double Team, or King’s Rock. Normal move accuracy and critical hits still apply.',
            tags: ['Battle Subway', 'PWT'],
          },
          {
            id: 'guide-pwa',
            name: 'Interactive Strategy Guide & 1,372-Entry Pokédex',
            layer: 'unwritten',
            category: 'unwritten-battles-guide',
            badge: 'Unwritten Exclusive',
            credit: { label: 'B4Ya Guide', creditId: 'b4ya-community-guide', kind: 'inspired' },
            blurb: 'Scout enemy teams by difficulty, run damage calcs, and browse interactive 3D maps offline.',
            details:
              'Built directly from the same JSON data compiled into the game. Compare defenders in the damage calculator, trace encounters on the 3D Unova and Johto maps, and track Living Dex progress from your 2 MiB save offline.',
            guideHref: 'view-guide',
            guideLabel: 'Open Walkthrough',
            tags: ['3D Atlas', 'Damage Calc', 'Offline PWA'],
          },
        ],
      },
      {
        id: 'unwritten-difficulty',
        label: 'Difficulty Modes & Level Curves',
        icon: 'icon-[lucide--trending-up]',
        summary:
          'Pick Easy, Normal, or Challenge at New Game. Your mode sets level caps, battle rules, enemy EVs, and Challenge boss rosters.',
        entries: [
          {
            id: 'diff-modes',
            name: 'Easy, Normal & Challenge Modes',
            layer: 'unwritten',
            category: 'unwritten-difficulty',
            badge: 'New Game',
            blurb:
              'Choose open training and Bag healing on Easy, or Edge EXP level caps and Set rules on Normal and Challenge.',
            details:
              'Easy removes level caps, allows Bag items in trainer fights, and uses Switch mode. Normal and Challenge enforce Edge EXP level caps, Set battle style, and no Bag healing in trainer fights. Challenge also upgrades 18 major Unova teams and raises opponent levels by 1 to 4.',
            tags: ['Level Caps', 'Edge EXP', 'Set Style'],
          },
          {
            id: 'johto-curve',
            name: 'Badge-Scaled Johto Progression',
            layer: 'unwritten',
            category: 'unwritten-difficulty',
            badge: 'Lv 13–95',
            blurb: 'After Morty, challenge five Johto Gyms in any order as their teams scale to your badge count.',
            details:
              'On Normal and Challenge, the balance curve runs from Lv 13 through Lv 62 at Iris, then 66 (Chuck), 68 (Jasmine), and 70 (Morty) before five open-order Johto Gyms scale from 72 to 80 and climb to Red at 95.',
            tags: ['Johto', 'Badge Scaling'],
          },
        ],
      },
      {
        id: 'unwritten-pokemon',
        label: 'Pokémon, Moves & Abilities',
        icon: 'icon-[lucide--dna]',
        summary: 'Broad species buffs, 63 extra moves, 301 rebalanced attacks, and sharper ability effects.',
        entries: [
          {
            id: 'unwritten-species-retypes',
            name: 'New Typings & Earlier Evolutions',
            layer: 'unwritten',
            category: 'unwritten-pokemon',
            badge: '187 Type Changes',
            blurb:
              'Gives overlooked species real team roles, like Poison/Dark Arbok switching cleanly into Psychic attacks.',
            details:
              'Across 1,080 edited forms, 187 species gain revised typings, weak lines get stat and ability upgrades, and 41 late evolutions happen early enough to contribute during the main story.',
            media: {
              id: 'media-unwritten-retypes',
              kind: 'screenshot',
              aspect: 'ds-dual',
              title: 'Unwritten Retyped Arbok (Poison / Dark)',
              capturePrompt:
                'Summary screen for Rosa’s Lv. 24 Arbok showing its Unwritten Poison / Dark dual typing and Berry Juice.',
              platforms: 'New 3DS',
              src: '/media/features/media-unwritten-retypes.webp',
            },
            tags: ['128 Megas', '41 Earlier Evolutions'],
          },
          {
            id: 'unwritten-learnsets-tms',
            name: 'Expanded Level-Up, TM & Egg Learnsets',
            layer: 'unwritten',
            category: 'unwritten-pokemon',
            badge: 'TM01–TM199',
            blurb:
              'Broader coverage lets more Pokémon patch weaknesses without forcing the same six staples every run.',
            details:
              'Revises level-up moves for 916 Pokémon, adds 1,081 new TM compatibilities, and updates egg moves across 171 evolutionary families.',
            guideHref: 'app-moves',
            guideLabel: 'Moves directory',
            tags: ['Level Up', 'Egg Moves'],
          },
          {
            id: 'definitive-moves',
            name: '63 Extra Moves & TM195–TM199',
            layer: 'unwritten',
            category: 'unwritten-pokemon',
            badge: '822 Total',
            credit: {
              label: 'Background_Border_33 & rep0mancer',
              creditId: 'bb2-definitive-edition',
              kind: 'external',
            },
            blurb:
              'Adds 63 moves from Definitive Edition (such as Chilly Reception and Expanding Force) plus five TMs.',
            details:
              'Raises the move table from 758 to 822 moves (63 distinct additions across 64 slots) and extends the TM list to TM195–TM199, opening snow pivot lines, terrain payoffs, and modern coverage.',
            tags: ['822 Moves', '199 TMs'],
          },
          {
            id: 'unwritten-moves',
            name: '301 Revised Moves & Useful Field HMs',
            layer: 'unwritten',
            category: 'unwritten-pokemon',
            badge: '301 Moves',
            blurb: 'Cut becomes 65-power Grass, Strength becomes 85-power Rock, and Rock Smash hits at 60 power.',
            details:
              'Cleans up frustrating misses on common mid-game attacks, trims oppressive setup PP to 5 or 10 uses, and aligns move tuning with Champions 2026 standards.',
            tags: ['Champions 2026', 'HMs'],
          },
          {
            id: 'unwritten-abilities',
            name: 'Updated Battle Abilities',
            layer: 'unwritten',
            category: 'unwritten-pokemon',
            badge: 'Unwritten Only',
            credit: { label: 'Cascade W2', creditId: 'cascade-white-2', kind: 'inspired' },
            blurb:
              'Heatproof blocks burns, Truant allows status moves on loafing turns, and Iron Fist boosts punches by 30%.',
            details:
              'Targeted ability tweaks make niche traits worth building around while keeping stalwart pivots fair (Regenerator heals 25% max HP on switch-out instead of 33%).',
            tags: ['Iron Fist', 'Regenerator'],
          },
        ],
      },
      {
        id: 'unwritten-ecology-economy',
        label: 'Wild Encounters, Shops & Trades',
        icon: 'icon-[lucide--trees]',
        summary:
          'Every starter is catchable in the wild, rare 1% slots have 5%+ backups, and shops stock real prep tools.',
        entries: [
          {
            id: 'unwritten-wild-ecology',
            name: 'Seasonal Encounters & Zero-Breeding Dex',
            layer: 'unwritten',
            category: 'unwritten-ecology-economy',
            badge: '219 Locations',
            blurb: 'Catch all 27 starters in the wild and complete all 1,025 National Dex species without breeding.',
            details:
              'Every species with a 1% slot in one area has at least a 5% encounter path elsewhere (such as shaking grass, fishing, or Surf). 1,007 species span Unova, Johto, and Kanto, and the final 18 legendaries and mythicals unlock in Sinnoh.',
            guideHref: 'app-grottos',
            guideLabel: 'Hidden Grottos',
            tags: ['Four Seasons', '20 Grottos'],
          },
          {
            id: 'unwritten-economy',
            name: 'Repriced Poké Marts, Field Loot & Trades',
            layer: 'unwritten',
            category: 'unwritten-ecology-economy',
            badge: '33 Poké Marts',
            blurb:
              'Cheap Poké Balls and Repels, early Castelia Mints and Capsules, and useful pickups like Floccesy Berry Juice.',
            details:
              'Poké Balls cost ₽100 and Repels cost ₽10. Castelia stocks Nature Mints, Ability Capsules (₽5,000), and Rare Candies so catching up a new teammate takes minutes, while Driftveil sells EV-resetting Berries.',
            guideHref: 'app-econ',
            guideLabel: 'PokéMarts & Shops',
            tags: ['147 Pickups', '35 Trades'],
          },
        ],
      },
    ],
  }),

  buildGroup({
    id: '3ds',
    shortTitle: 'New 3DS',
    anchor: 'features-3ds',
    kicker: 'Layer 04 · Native Hardware Runtime',
    title: 'Native New 3DS Port Enhancements',
    tagline: 'Runs both Vol. I (1 MiB save shared with DS and melonDS) and Pokémon Unwritten (2 MiB New 3DS save).',
    intro:
      'Instead of running inside a DS emulator, the native ARM11 C port renders directly on New 3DS hardware with widescreen 3D, 60 FPS presentation, online multiplayer, ZL fast-forward, and C-Gear LiveSync.',
    icon: 'icon-[lucide--gamepad-2]',
    tone: 'violet',
    categories: [
      {
        id: 'n3ds-display',
        label: 'Widescreen, 60 FPS & Stereoscopic 3D',
        icon: 'icon-[lucide--monitor]',
        summary: 'Native PICA200 rendering across both 3DS screens without aspect stretching.',
        entries: [
          {
            id: 'n3ds-widescreen',
            name: 'Native 400×240 Widescreen & 2×2 Supersampling',
            layer: '3ds',
            category: 'n3ds-display',
            badge: 'Default ON',
            credit: { label: 'pokebw2 · Ezequiel · GabeSud0', creditId: 'ezequiel-bw2-3ds', kind: 'extended' },
            blurb: 'True widened 3D projection across 108 validated layout tables with 480×800 PICA200 supersampling.',
            details:
              'Overworld, battles, Title, and cutscenes fill the 400×240 top display naturally without horizontal stretching, while the bottom screen fills 320×240 with exact 1.25× touch coordinates. Includes optional pixel_field and 800×240 2D scanout modes.',
            media: {
              id: 'media-3ds-widescreen',
              kind: 'screenshot',
              aspect: '3ds-wide',
              title: 'New 3DS Native 400×240 Widescreen Overworld',
              capturePrompt:
                'Side-by-side or native 400×240 New 3DS overworld & battle capture showing widescreen framing and 2×2 SSAA clarity.',
              platforms: 'New 3DS',
              src: '/media/features/media-3ds-widescreen.webp',
            },
            tags: ['400×240 Wide', '480×800 SSAA', '800px 2D'],
          },
          {
            id: 'n3ds-60fps',
            name: '60 FPS Field & Presentation',
            layer: '3ds',
            category: 'n3ds-display',
            badge: 'New 3DS',
            blurb: '4-core frame pipeline holding ~59.8 FPS across the overworld, menus, and Double Battles.',
            details:
              'Interpolates camera and menu motion to 60 Hz on New 3DS while keeping underlying game ticks at exact DS cadence. Includes an optional on-screen FPS counter.',
            media: {
              id: 'media-3ds-60fps',
              kind: 'clip',
              aspect: '3ds-wide',
              title: '60 FPS Overworld & Smooth Menu Motion',
              capturePrompt: '60 fps clip walking through Castelia/Aspertia and opening the eased 60 Hz X-Menu.',
              platforms: 'New 3DS',
              src: '/media/features/media-3ds-60fps.mp4',
            },
            tags: ['60 FPS', '4-Core Pipeline', 'FPS Counter'],
          },
          {
            id: 'n3ds-filters',
            name: 'HD Graphics Filters & Crisp / Smooth Sprites',
            layer: '3ds',
            category: 'n3ds-display',
            badge: 'Options',
            credit: { label: 'Zenju (xBRZ)', creditId: '3ds-embedded-libs-relay', kind: 'extended' },
            blurb: 'Catmull-Rom, xBRZ, and FXAA scaling paired with a live Smooth vs Crisp sprite switch.',
            details:
              'Keeps BW2 text sharp while smoothing 3D textures and UI frames. Switch Sprite Style between Smooth (HD) and Crisp (1× pixel art) directly inside Options.',
            tags: ['xBRZ + FXAA', 'Sprite Style'],
          },
          {
            id: 'n3ds-stereo',
            name: 'Stereoscopic 3D & Animated 3D CIA Banner',
            layer: '3ds',
            category: 'n3ds-display',
            badge: '3D Slider',
            credit: { label: 'GabeSud0 + Project_CTR', creditId: 'pokeplatinum-3ds', kind: 'extended' },
            blurb: 'Per-eye PICA200 stereoscopic 3D depth, clean HOME resume, and a rotating 3D Kyurem CIA banner.',
            details:
              'Raise the 3D slider for genuine diorama-style depth on New 3DS hardware. Builds from your own ROM into a standalone HOME Menu CIA with an animated 3D banner and L+R+START+SELECT soft reset.',
            tags: ['Stereo 3D', 'HOME Menu CIA', '3D Banner'],
          },
        ],
      },
      {
        id: 'n3ds-hardware',
        label: 'Multiplayer, Hardware Controls & LiveSync',
        icon: 'icon-[lucide--wifi]',
        summary: 'Shared-overworld co-op, online wireless/IR play, built-in GTS, ZL fast-forward, and LiveSync.',
        entries: [
          {
            id: 'n3ds-multiplayer',
            name: 'Online Multiplayer, LinkRoom Co-Op & Built-In GTS',
            layer: '3ds',
            category: 'n3ds-hardware',
            badge: 'New 3DS only',
            credit: { label: 'pokebw2 + LinkRoom Relay', creditId: '3ds-embedded-libs-relay', kind: 'extended' },
            blurb:
              'Walk Unova and Johto with up to 8 friends and their Following Pokémon, play Union Room/IR over the internet, and use built-in GTS, Wonder Trade, and Mystery Gift.',
            details:
              'Create or join a 4-character LinkRoom code from Game Sync Settings or C-Gear to see friends and their Following Pokémon live on your map. LinkRooms also tunnel DS Local Wireless (WM) and Infrared (IR) frames over WebSockets for online Union Room, Entralink, Multi Battle Subway, IR Battles/Trades, and Join Avenue, alongside Global Terminal GTS, Wonder Trade, Mystery Gift, Battle Videos, and Wi-Fi Club matchmaking.',
            highlights: [
              { label: 'Shared Overworld', value: 'Up to 8 players + followers' },
              { label: 'Wireless Tunnel', value: 'Union Room · Entralink · IR' },
              { label: 'Online Suite', value: 'GTS · Wonder Trade · Mystery Gift' },
            ],
            media: {
              id: 'media-3ds-multiplayer',
              kind: 'clip',
              aspect: '3ds-wide',
              title: 'LinkRoom Shared Overworld Co-Op (New 3DS)',
              capturePrompt:
                'Clip on Mistralton City Airport runway showing live LinkRoom co-op friends (Hilda + Garchomp and Rosa + Lucario) sprinting alongside Nate + Magnezone in native 400×240 widescreen.',
              platforms: 'New 3DS',
              src: '/media/features/media-3ds-multiplayer.mp4',
            },
            tags: ['Multiplayer', 'LinkRoom Co-Op', 'Union Room', 'GTS & Wonder Trade'],
          },
          {
            id: 'n3ds-zl-ff',
            name: 'ZL 4× Fast-Forward',
            layer: '3ds',
            category: 'n3ds-hardware',
            badge: 'Hold ZL',
            blurb: 'Hold ZL for 4× overworld and battle speed with steady audio and automatic 1× in menus and FMVs.',
            details:
              'Shows a small FF badge while held without dropping visual quality. Release ZL to drop straight back to normal speed. Menus, fishing bite timing, and opening cutscenes stay at 1×.',
            media: {
              id: 'media-3ds-zl-ff',
              kind: 'clip',
              aspect: '3ds-wide',
              title: 'ZL 4× Fast-Forward',
              capturePrompt:
                'Sprint along Mistralton City runway at normal speed, hold ZL to run at 4× with the FF indicator showing, then release back to 1×.',
              platforms: 'New 3DS',
              src: '/media/features/media-3ds-zl-ff.mp4',
            },
            tags: ['Hold ZL', '4× Speed'],
          },
          {
            id: 'n3ds-livesync',
            name: 'C-Gear LiveSync (Direct LAN TLS)',
            layer: '3ds',
            category: 'n3ds-hardware',
            badge: 'New 3DS only',
            credit: { label: 'B4Ya BB2-LiveSync', creditId: 'b4ya-livesync-tech', kind: 'inspired' },
            blurb:
              'Wireless live progress mirror from your New 3DS CIA to this Strategy Guide (not available on DS or emulators).',
            details:
              'Turn on LiveSync in Options or Game Sync Settings. Direct LAN connects over *.lan.pokebw.dev TLS on your home Wi-Fi using stateless Bunny Scriptable DNS, syncing party, PC Boxes, battle state, badges, and current location straight into this PWA.',
            media: {
              id: 'media-3ds-livesync',
              kind: 'clip',
              aspect: '3ds-dual',
              title: 'C-Gear LiveSync to Strategy Guide',
              capturePrompt:
                'Short clip showing a New 3DS battle/party update mirroring live onto the Strategy Guide Trainer Profile.',
              platforms: 'New 3DS + Web',
              src: '/media/features/media-3ds-livesync.mp4',
            },
            guideHref: 'vol-sync',
            guideLabel: 'Open LiveSync',
            tags: ['LiveSync', 'Direct LAN', 'TLS'],
          },
        ],
      },
    ],
  }),
];

export const ALL_FEATURES_FLAT: ReadonlyArray<FeatureEntry> = FEATURE_GROUPS.flatMap((g) => g.entries);

export const ALL_MEDIA_PLACEHOLDERS: ReadonlyArray<FeatureMediaPlaceholder> = ALL_FEATURES_FLAT.flatMap((entry) =>
  entry.media ? [entry.media] : [],
);
