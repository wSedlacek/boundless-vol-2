import { story } from './campaign-story';

/**
 * Player-facing Features catalog for Boundless Black 2 (Base v1.1.0), Vol. I–III and New 3DS.
 * Organized by player-facing categories within each layer, with explicit external credits and
 * media placeholder specs for clips & screenshots.
 * Rendered by FeaturesView.svelte and verified by web/tests/features.test.ts.
 */

type FeatureTone = 'amber' | 'sky' | 'emerald' | 'violet' | 'rose' | 'teal';

type FeatureLayer = 'base' | 'vol1' | 'vol2' | 'vol3' | '3ds';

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
  /** Stable asset ID used as filename stem when real media is captured (e.g. media-vol1-battle-hud). */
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

interface LayerMatrixRow {
  area: string;
  base: string;
  vol1: string;
  vol2: string;
  vol3: string;
  n3ds: string;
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
  headline: 'Start a fresh save for Vol. II',
  summary:
    'Vol. II rewrites abilities, learnsets, and trainer data. Gen 5 stores each Pokémon’s ability ID directly in the save, so loading a pre-Vol. II file leaves old party members with outdated kits. Always begin a new adventure on the Vol. II patch.',
  layers: 'Vol. I and II share saves with DS and melonDS. Vol. III uses a separate 2 MiB save.',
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
    sublabel: 'Preserves Base moves & compat',
    moves: 758,
    tms: 194,
    deltaMoves: 'Unchanged from Base',
    deltaTms: 'TM01–TM194 (unchanged)',
    tone: 'sky',
  },
  {
    id: 'vol2',
    label: 'Vol. II',
    sublabel: '+ Definitive moves & Champions balance',
    moves: 822,
    tms: 199,
    deltaMoves: '+63 unique moves · 301 rebalanced',
    deltaTms: '+5 TMs (TM195–199) · 1,081 grants',
    tone: 'emerald',
  },
];

export const LAYER_MATRIX_ROWS: ReadonlyArray<LayerMatrixRow> = [
  {
    area: 'Difficulty & AI',
    base: 'Boundless trainer rework + Badge caps (15–74, no Edge EXP)',
    vol1: 'Same Base level caps (no Edge EXP) · Battle Scan (L/R) · Boundless AI · Opt-in Nuzlocke',
    get vol2() {
      return story('aiMatrix');
    },
    vol3: '24 badges across three acts',
    n3ds: 'Shared C AI policy & identical battle math',
  },
  {
    area: 'Wilds, Marts & World',
    base: 'Original Boundless curve (~21.1 species/route) · stock marts & trades',
    vol1: 'Unchanged Base wilds & marts + Overworld Temperaments & 100% Grottos',
    get vol2() {
      return story('wildMatrix');
    },
    vol3: 'Changing habitats',
    n3ds: 'Identical encounters, marts, and level caps',
  },
  {
    area: 'Pokémon & Regions',
    base: '1,025 Gens 1–9 + Megas · Unova & Johto',
    vol1: 'Same roster + Mega/Regional Dex lore hooks',
    get vol2() {
      return story('roleMatrix');
    },
    vol3: '1,007 obtainable · 18 reserved for Sinnoh',
    n3ds: 'Vol. I · Vol. II · Vol. III',
  },
  {
    area: 'Moves & TMs',
    base: '758 moves (+199) · TM01–TM194',
    vol1: 'Unchanged from Base (758 moves · TM01–TM194 · vanilla compat)',
    vol2: 'Vol. II adds 63 moves and five TMs. For example, Cut becomes a Grass attack you can use against Water types.',
    vol3: 'Vol. II · TM01–TM199',
    n3ds: 'Full B2MA move animations at wide aspect',
  },
  {
    area: 'Battle & Field QoL',
    base: 'Global EXP Share · Following Pokémon · DexNav · Bag HMs',
    vol1: 'Strategy Dex · Native DexNav · Quick Throw · SELECT Menu · Reusable Items · Fly Landmarks',
    get vol2() {
      return story('tempoMatrix');
    },
    vol3: 'Act 1 · Xtransceiver',
    n3ds: 'LinkRoom Co-Op & Online GTS · Hold ZL 4× fast-forward · C-Gear LiveSync (Direct LAN)',
  },
  {
    area: 'Visuals & Audio',
    base: 'DS 256×192 · Gen 6–9 sprites & cries',
    vol1: 'UI/Color Themes · Hilbert & Hilda · Complete OST V26 · 35 Legendary Transitions V28 · 242-track Jukebox',
    vol2: 'You keep the menu themes, sprites and 242-track Jukebox from Vol. I.',
    vol3: 'New 3DS · 400×240 · 60 FPS',
    n3ds: '400×240 widescreen · 60 FPS field · Stereo 3D · HD xBRZ filters · 3D Kyurem CIA banner',
  },
  {
    area: 'Pokédex & Guide',
    base: 'Base ROM Dex + community wiki (B4Ya guide)',
    vol1: 'In-game Strategy Pokédex only (no Vol. I web guide)',
    get vol2() {
      return story('guideMatrix');
    },
    vol3: '27 Story Chapters + Post Game · Two journeys through Unova and one through Johto',
    n3ds: 'Wireless C-Gear LiveSync (Direct LAN TLS) into the Guide',
  },
  {
    area: 'Save Compatibility',
    base: '1 MiB Boundless save',
    vol1: 'Forward-compatible with Base v1.1.0 saves',
    vol2: 'Start a new save so your Pokémon receive the correct abilities.',
    vol3: 'Vol. III uses a separate 2 MiB save.',
    n3ds: 'Vol. I / II · 1 MiB (DS, melonDS) · Vol. III · 2 MiB',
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
    kicker: 'Foundation · Boundless Black 2 v1.1.0',
    title: 'Base Boundless Black 2',
    tagline:
      'Everything in magickappy’s original Gen 5 expansion, preserved in every Vol. I, Vol. II, and New 3DS build.',
    intro:
      'Before any Vol. I or Vol. II patch is applied, magickappy’s Boundless Black 2 already transforms retail Pokémon Black 2 into a two-region, nine-generation RPG. Understanding what Base includes makes it immediately clear what Vol. I and Vol. II add.',
    icon: 'icon-[lucide--layers]',
    tone: 'amber',
    saveNote: 'Establishes the 1 MiB Boundless save format (40 PC boxes, extended Dex & Bag).',
    categories: [
      {
        id: 'base-world-roster',
        label: 'Roster, Mechanics & Second Region',
        icon: 'icon-[lucide--globe]',
        summary: 'The core Gen 1–9 expansion, Mega Evolution, and the Johto sequel adventure.',
        entries: [
          {
            id: 'base-gen1-9-dex',
            name: 'Full Gens 1–9 National Dex',
            layer: 'base',
            category: 'base-world-roster',
            badge: '1,025 Pokémon',
            credit: { label: 'magickappy & artists', creditId: 'boundless-black-2', kind: 'external' },
            blurb: 'Every Pokémon through Scarlet & Violet with animated sprites, cries, and regional forms.',
            details:
              'Adds Alolan, Galarian, Hisuian, and Paldean regional forms, Fairy type, modern abilities, and animated Gen 5–style battle sprites and box icons built by the community.',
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
            blurb: 'In-battle Mega Evolutions, Primal Reversions, and Gigantamax forms integrated as Megas.',
            details:
              'Unlocks Mega Stones across Unova and Johto, with Legends: Z-A Megas and Gigantamax forms balanced as Mega transformations rather than 2×-HP Dynamax raids.',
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
            blurb: 'Sail from Unova to Olivine City for 8 more Gyms, the Johto League, and Red on Mt. Silver.',
            details:
              'Continues after the Unova League with an expanded sequel storyline alongside N, cross-generation character cameos from Sinnoh, Kalos, and Alola, and a full 16-badge campaign.',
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
            blurb: 'Boundless v1.1.0 adds 199 moves beyond retail Black 2 and doubles the TM list to 194.',
            details:
              'Includes modern battle mechanics, updated Gen 7–9 move buffs, signature moves added in v1.1.0 (such as Population Bomb, Gigaton Hammer, Rage Fist, and Thousand Arrows), plus modern held items.',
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
        summary: 'Core quality-of-life upgrades already shipped inside Base Boundless Black 2.',
        entries: [
          {
            id: 'base-followers-dexnav',
            name: 'Following Pokémon & Original DexNav',
            layer: 'base',
            category: 'base-qol-foundation',
            badge: 'Field',
            credit: { label: 'magickappy', creditId: 'boundless-black-2', kind: 'external' },
            blurb: 'Walk with your lead Pokémon behind you and hunt wild species with DexNav.',
            details:
              'Every species has an overworld follower sprite, and the C-Gear DexNav lets you chain encounters for hidden abilities, egg moves, and boosted IVs.',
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
              'Removes classic Gen 5 friction with field HMs usable straight from the Bag, a Party Move Relearner (including HM forgetting), Nature Mints, Ability Capsules/Patches, Bottle Caps, Badge Level Caps, and 1/512 base shiny rates.',
            tags: ['EXP Share', 'Bag HMs', '1/512 Shiny'],
          },
          {
            id: 'base-trainers-facilities',
            name: 'Reworked Trainers & Battle Facilities',
            layer: 'base',
            category: 'base-qol-foundation',
            badge: 'Battles',
            credit: { label: 'magickappy', creditId: 'boundless-black-2', kind: 'external' },
            blurb: 'Updated trainer rosters, Battle Subway, and PWT teams spanning all nine generations.',
            details:
              'Rebuilds vanilla Black 2 teams with Gens 1–9 species and Megas while preserving Boundless’s original encounter and level curve, which Vol. I preserves and Vol. II overhauls.',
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
    kicker: 'Vol. I · Engine & QoL',
    title: 'Vol. I: Engine, UI, QoL & Modes',
    tagline:
      'Upgrades the battle HUD, Pokédex, overworld, audio, and hunting tools while keeping Base Boundless Black 2’s vanilla progression.',
    intro:
      'Vol. I merges curated community patches with custom ARM9/overlay C features into a single zero-conflict build, with full parity across Nintendo DS and the native New 3DS port. Existing Base v1.1.0 saves load directly.',
    icon: 'icon-[lucide--zap]',
    tone: 'sky',
    saveNote: 'Save-compatible with Base Boundless Black 2 v1.1.0.',
    categories: [
      {
        id: 'vol1-battle',
        label: 'Battle Tools & AI',
        icon: 'icon-[lucide--swords]',
        summary: 'Clearer battle information, faster catching, enemy inspection, reusable items, and smarter AI.',
        entries: [
          {
            id: 'battle-info',
            name: 'Battle Info HUD & Capture Odds',
            layer: 'vol1',
            category: 'vol1-battle',
            badge: 'Default ON',
            credit: { label: 'mymicrowaveisdry-web + Vol. I', creditId: 'bb2-patch-collection', kind: 'extended' },
            blurb: 'Dual-type badges, move & target effectiveness pills, and color-coded Battle Bag catch percentages.',
            details:
              'Always on by default. Displays crisp 9×9 diagonal-split dual-type emblems beside HP gauges, a caught-species Poké Ball mark, rounded effectiveness pills on both move-select and Double/Triple target-select, and 4-tier capture percentage badges in the Battle Bag.',
            media: {
              id: 'media-vol1-battle-info',
              kind: 'screenshot',
              aspect: 'ds-dual',
              title: 'Battle Info HUD: Type Badges & Effectiveness',
              capturePrompt:
                'Wild battle showing 9x9 dual-type badges, caught Ball icon, move effectiveness pills, and Battle Bag catch % pills.',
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
            blurb: 'Re-throw your last used Poké Ball straight from the battle root menu.',
            details:
              'In single-target wild battles, the top status bar displays (X) with your last thrown Poké Ball, remaining stock, and live catch percentage. Press X or tap the bar to throw without opening the Bag, while fully respecting Nuzlocke catch locks.',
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
            blurb: 'Trigger Mega Evolution directly from a dedicated hex touch button on the Fight screen.',
            details:
              'Once you hold the Key Stone and a matching Mega Stone, tap the hex touch button on the move screen to arm Mega Evolution cleanly across DS hardware, emulators, and New 3DS.',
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
              'Opens a read-only battle summary of enemy typing, stats, moves, held items, and abilities so tactical fights reward reading the board rather than guessing blindly.',
            media: {
              id: 'media-vol1-battle-scan',
              kind: 'screenshot',
              aspect: 'ds-dual',
              title: 'Battle Scan Opponent Summary',
              capturePrompt: 'Hold L/R during a trainer battle to show the enemy Pokémon’s read-only Summary screen.',
              platforms: 'NDS · 3DS',
              src: '/media/features/media-vol1-battle-scan.webp',
            },
            guideHref: 'trainers-school',
            guideLabel: 'Trainer’s School',
            tags: ['Opponent Info', 'Hold L/R'],
          },
          {
            id: 'vol2-ai',
            name: 'Boundless Enemy Battle AI',
            layer: 'vol1',
            category: 'vol1-battle',
            badge: 'Shared C',
            credit: { label: 'Cascade W2', creditId: 'cascade-white-2', kind: 'inspired' },
            blurb: 'Trainers weigh KO ranges, Speed tiers, immunities, and entry hazards when attacking or switching.',
            details:
              'Compiled from shared C policy hooks on both NDS and New 3DS. Enemy trainers evaluate real damage/Speed forecasts, avoid immunity traps, respect Stealth Rock/Spikes switch risks, protect multi-battle allies, and gate player move knowledge by difficulty.',
            tags: ['Smart AI', 'Hazard Aware', 'NDS + 3DS'],
          },
          {
            id: 'reusable-items',
            name: 'Reusable Battle Held Items',
            layer: 'vol1',
            category: 'vol1-battle',
            badge: 'Always ON',
            blurb: 'Single-use battle items return to your Pokémon automatically once the fight ends.',
            details:
              'Focus Sash, type Gems, Berries, Booster Energy, Air Balloon, White/Mental/Power Herbs, Red Card, Eject Button, and Weakness Policy still trigger once per battle, then restore afterward so you actually use your best items.',
            tags: ['Focus Sash', 'Berries', 'No Re-farming'],
          },
        ],
      },
      {
        id: 'vol1-overworld',
        label: 'Overworld & Exploration',
        icon: 'icon-[lucide--compass]',
        summary: 'Living tall-grass encounters, instant field shortcuts, landmark flying, and zero-wait grottos.',
        entries: [
          {
            id: 'aggressive-overworld',
            name: 'Overworld Encounters & Wild Temperaments',
            layer: 'vol1',
            category: 'vol1-overworld',
            badge: 'Options toggle',
            credit: { label: 'r/PkmnBoundlessBlack2 + Vol. I', creditId: 'overworld-encounters', kind: 'extended' },
            blurb: 'Roaming wild Pokémon appear in tall grass and react dynamically: chasing, searching, or fleeing.',
            details:
              'Relocates and chains community Overworld Encounters cleanly into Nuzlocke and save hygiene, then adds 7 audited species temperaments (Timid to Ferocious) with individual PID variation. Bold spawns pause with …, chase with an angry bubble at Base-Speed-scaled pace, search with ? if you step away, and pounce with !. Wild Pokémon weigh their stats and type matchup against your lead, so skittish, outmatched, or Repelled spawns flee instead of vanishing. Toggle OVERWORLD ENC. off anytime for classic random encounters.',
            highlights: [
              { label: 'Temperaments', value: '7 tiers (Timid to Ferocious)' },
              { label: 'Bubbles', value: '… Notice · Angry Chase · ? Search · Scared Flee' },
              { label: 'Repels', value: 'Lower-level spawns flee visibly' },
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
              'Press SELECT while standing idle in the overworld. Swap boxes from anywhere via Portable PC, override the season (Auto / Spring / Summer / Autumn / Winter) for seasonal spawns and Castelia Sewers water, toggle Fake RTC Day Cycle (1 real hour = full 24h in-game day/night cycle without touching daily events), toggle Auto Run, and optionally unlock Infinite Repel from your Aspertia home Wii.',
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
            blurb: 'Fly directly to major dungeons and landmarks outside cities once visited.',
            details:
              'Adds 15 non-city Fly destinations (such as Floccesy Ranch and Giant Chasm) straight to the Town Map once you visit their outer area, cutting out repetitive backtracking.',
            tags: ['Fast Travel', '15 Landmarks'],
          },
          {
            id: 'grotto-respawn',
            name: '100% Hidden Grotto Respawn',
            layer: 'vol1',
            category: 'vol1-overworld',
            badge: '256 steps',
            blurb: 'Every empty Hidden Grotto refills guaranteed every 256 steps instead of a 5% RNG roll.',
            details:
              'Replaces vanilla Black 2’s 5% regeneration roll with a deterministic 100% refill across all 20 Hidden Grottos so hunting Hidden Abilities and grotto loot never turns into mindless step grinding.',
            tags: ['Hidden Grottos', 'Zero RNG'],
          },
        ],
      },
      {
        id: 'vol1-pokedex',
        label: 'Pokédex & DexNav',
        icon: 'icon-[lucide--book-open]',
        summary: 'Self-contained in-game strategy reference and rebuilt native-BW2 radar hunting.',
        entries: [
          {
            id: 'strategy-dex',
            name: 'In-Game Strategy Guide Pokédex',
            layer: 'vol1',
            category: 'vol1-pokedex',
            badge: '5 Tabs',
            blurb:
              'Habitat-first Pokédex with live base stats, abilities, type chart, interactive evolutions, and full learnsets.',
            details:
              'Opens directly to Habitat Dex (with National Dex alongside it) and unifies the bottom bar into INFO | AREA | MOVES | CRY | FORMS. Press SELECT on INFO to toggle Stats/Abilities/Weaknesses/Interactive Evolution jumps vs. Immunities/Resistances/Training & Breeding; press START to cycle forms; browse LVL, TM, EGG, and TUTOR moves on MOVES; and read widened 240px Mega & Regional entries.',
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
            blurb: 'Search any wild species in your current area (even unseen or uncaught) in native BW2 CRT UI.',
            details:
              'Replaces Boundless’s DexNav app and radar panel with a zero-permanent-RAM BW2 Pokédex + Dowsing Machine CRT interface, combined with touchscreen selection, ORAS shiny chain odds, and automatic level-cap compliance.',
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
        summary: 'Dedicated tools that make full-odds and DexNav shiny hunting fast, readable, and safe.',
        entries: [
          {
            id: 'shiny-sparkle',
            name: 'Shiny Sparkle & Wild Escape Guard',
            layer: 'vol1',
            category: 'vol1-shiny',
            badge: 'Always ON',
            credit: { label: 'mymicrowaveisdry-web', creditId: 'bb2-patch-collection', kind: 'external' },
            blurb: 'Audio-visual cues on shiny spots plus a safety prompt before running from a wild shiny.',
            details:
              'Shiny Sparkle, ORAS DexNav shiny checks, and Shiny Odds indicators are locked ON by default, and trying to flee from a wild shiny asks for confirmation first so muscle memory never costs you a find.',
            tags: ['Shiny Sparkle', 'Escape Prompt'],
          },
          {
            id: 'static-reroll',
            name: 'Save-Scum-Free Static Re-roll',
            layer: 'vol1',
            category: 'vol1-shiny',
            badge: 'Statics',
            credit: { label: 'mymicrowaveisdry-web', creditId: 'bb2-patch-collection', kind: 'external' },
            blurb: 'Run from a static encounter and immediately re-roll its shiny/stat spread with A.',
            details:
              'Fleeing a static encounter asks “Meet the Pokémon again?” Answering YES drops you back on the field so pressing A starts a fresh roll with zero soft resets required.',
            tags: ['No Soft Reset', 'Legendaries'],
          },
        ],
      },
      {
        id: 'vol1-qol',
        label: 'Speed & Everyday QoL',
        icon: 'icon-[lucide--gauge]',
        summary: 'Removes dead waiting time across text, battles, healing, saving, catching, and inventory.',
        entries: [
          {
            id: 'instant-ui',
            name: 'Instant UI & 2× Fast Battles',
            layer: 'vol1',
            category: 'vol1-qol',
            badge: 'Options',
            credit: { label: 'mymicrowaveisdry-web + Vol. I', creditId: 'bb2-patch-collection', kind: 'extended' },
            blurb: 'Instant text and HP/EXP bars separated cleanly from 2× battle animation speed.',
            details:
              'Instant UI snaps dialogue and HP/EXP bars immediately without speeding up overworld movement. Fast Battles toggles 2× battle animations independently in the consolidated Options menu.',
            tags: ['Instant Text', 'Fast Bars', '2× Battles'],
          },
          {
            id: 'fast-centers',
            name: 'Fast Pokémon Centers & Quick Save',
            layer: 'vol1',
            category: 'vol1-qol',
            badge: 'Always ON',
            blurb: 'Single-press Nurse Joy healing and animation-free instant saving.',
            details:
              'Talking to the Nurse heals your party immediately (preserving the jingle, Nuzlocke dead-skip, and Pokérus notice). Quick Save bypasses the lengthy save animation automatically on both DS and 3DS.',
            tags: ['Fast Heal', 'Quick Save'],
          },
          {
            id: 'capture-swap',
            name: 'Post-Capture Full-Party Swap',
            layer: 'vol1',
            category: 'vol1-qol',
            badge: 'Catching',
            blurb: 'Add a newly caught Pokémon directly to a full 6-Pokémon party.',
            details:
              'Whenever your PC has space, catching a 7th Pokémon lets you open the native Party & Summary screens immediately to swap any slot (including Eggs) straight into the box.',
            tags: ['Party Swap', 'Box Send'],
          },
          {
            id: 'bag-autosort',
            name: 'Bag Auto-Sort, Party Rename & QWERTY',
            layer: 'vol1',
            category: 'vol1-qol',
            badge: 'Everyday QoL',
            blurb:
              'Persistent per-pocket Bag sorting, tap-to-rename in Summary, default QWERTY, and clean New Game overwrite.',
            details:
              'Bag Auto-Sort (default ON) remembers each pocket’s sort order across Field and Battle Bags and fixes A–Z sorting for all 1,179+ Boundless items. Tap any nickname in Party Summary to rename anytime, type on QWERTY by default, and overwrite an existing save cleanly when starting a New Game.',
            tags: ['Auto-Sort', 'Tap Rename', 'QWERTY'],
          },
        ],
      },
      {
        id: 'vol1-customization',
        label: 'Customization & Audio',
        icon: 'icon-[lucide--music]',
        summary: 'Personalize your protagonist, menus, Poké Balls, and soundtrack.',
        entries: [
          {
            id: 'bw1-protagonists',
            name: 'Hilbert & Hilda Playable Protagonists',
            layer: 'vol1',
            category: 'vol1-customization',
            badge: 'New Game',
            blurb: 'Play as the original Black & White protagonists with complete overworld, battle, and UI remaps.',
            details:
              'Right after Boy/Girl at New Game, pick Nate/Rosa (keeping Boundless’s Light/Dark skin-tone picker) or Hilbert/Hilda, remapping all 18 overworld animations, battle front/back sprites, Trainer Card portraits, mini icons, Fly 3D animations, and Xtransceiver portraits.',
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
            blurb: 'Switch between Black 2 and White 2 menu skins and 8 BGR555 accent colors mid-adventure.',
            details:
              'UI Theme swaps palettes and graphics across menus, battle HUD, Start Menu, Trainer Card, and intro screens at runtime without mutating SaveData. Color Theme recolors accents (Blue, Pink, Red, Green, Purple, Gold, Teal, Black) independently.',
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
            blurb: 'Transfer any party Pokémon into another Poké Ball from your Bag.',
            details:
              'Visit Mom in Aspertia City anytime to move a party Pokémon into a different Poké Ball you own (consuming the new ball).',
            tags: ['Poké Balls', 'Cosmetic'],
          },
          {
            id: 'complete-ost',
            name: 'Complete Battle OST (V26)',
            layer: 'vol1',
            category: 'vol1-customization',
            badge: '54+ Themes',
            credit: { label: 'teezgo', creditId: 'bb2-ost-patch', kind: 'external' },
            blurb: 'Expanded custom soundtrack for major trainers, legendaries, mythicals, Johto, Gladion, and PWT.',
            details:
              'Compacts and deduplicates swan_sound_data.sdat to pack 54+ custom battle tracks and streamed themes into a clean cartridge-sized ROM.',
            tags: ['OST V26', 'Boss Music', 'Legendaries'],
          },
          {
            id: 'battle-transitions-v28',
            name: '35 Legendary Battle Transitions (V28)',
            layer: 'vol1',
            category: 'vol1-customization',
            badge: '35 Cut-Ins',
            credit: { label: 'teezgo + Vol. I', creditId: 'bb2-transitions-v28', kind: 'extended' },
            blurb:
              'Custom 3D battle intro animations for 35 legendary and mythical encounters on DS and widescreen New 3DS.',
            details:
              'teezgo’s Battle Transitions V28 adds bespoke 3D intro sequences for the Hoenn Weather Trio, Sinnoh Creation Trio, Johto Tower Duo, all 6 Regis (including Regieleki and Regidrago), Kanto Birds, Mewtwo, Mew, Roaming Beasts, Eon Duo, Lake Trio, and Mythicals. We ported the full dispatcher and timing natively to New 3DS with 400×240 widescreen framing.',
            tags: ['Transitions V28', 'Legendaries', '3D Cut-Ins', 'Widescreen'],
          },
          {
            id: 'jukebox',
            name: 'In-Game Jukebox (242 Tracks)',
            layer: 'vol1',
            category: 'vol1-customization',
            badge: '11 Categories',
            credit: { label: 'CharizardMT + Vol. I', creditId: 'bb2-deluxe-jukebox', kind: 'extended' },
            blurb: 'Play any of 242 audited BGM tracks across the overworld and battles with save persistence.',
            details:
              'CharizardMT created the jukebox catalog for his Deluxe Edition patch. We adapted it for DS and New 3DS and checked each track against teezgo’s OST V26. Your selection carries over between systems.',
            tags: ['242 Tracks', 'Persistent BGM'],
          },
        ],
      },
      {
        id: 'vol1-challenge',
        label: 'Challenge Modes',
        icon: 'icon-[lucide--skull]',
        summary: 'Hardcore self-imposed rules built natively into the engine when you want them.',
        entries: [
          {
            id: 'nuzlocke',
            name: 'Built-In Opt-In Nuzlocke Challenge',
            layer: 'vol1',
            category: 'vol1-challenge',
            badge: 'Opt-in',
            credit: { label: 'mymicrowaveisdry-web', creditId: 'bb2-patch-collection', kind: 'external' },
            blurb: 'Offered once at New Game (default No). Say Yes to enforce Nuzlocke rules in-engine for that save.',
            details:
              'Enforces 122-area first-encounter catch locks, permadeath (no Pokémon Center, PC, script, or item revives; fainted mons turn gray with Release only), forced nicknames, and a whiteout game-over menu (A continue / START title), plus optional Dupes, Shiny, and Gifts/Statics/DexNav clauses. Set battle style stays governed by Difficulty Mode.',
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
    id: 'vol2',
    shortTitle: 'Vol. II',
    anchor: 'features-vol2',
    kicker: 'Vol. II · Optional Balance Overhaul',
    title: 'Vol. II · How your team prepares for each Gym',
    tagline:
      'At the first Gym, Cheren’s Lillipup can use Work Up to raise both of its attacking stats. If you spend that turn switching Pokémon, your new teammate will face a stronger Headbutt on the next turn.',
    intro:
      'You can see the same move earlier in the Gym when a trainer sends out Litleo. That gives you a chance to try a response before facing Cheren. You could lower Lillipup’s Attack with Growl, or bring a Fighting type that can hit it for extra damage while it uses Work Up. On Normal, you can also give your Pokémon Berry Juice before the fight so it can recover HP even though you cannot use your Bag.',
    icon: 'icon-[lucide--sparkles]',
    tone: 'emerald',
    saveNote:
      'Start a new save for Vol. II. An existing save records each Pokémon’s ability by number, and the new ability assignments can give a previously caught Pokémon the wrong ability.',
    categories: [
      {
        id: 'vol2-battles-guide',
        label: 'Bosses, Facilities & Companion Guide',
        icon: 'icon-[lucide--trophy]',
        summary:
          'Gym trainers use some of the same tactics as their Leader. If a move catches you off guard, the Guide shows which nearby Pokémon can help and when they learn the move you need.',
        entries: [
          {
            id: 'vol2-bosses',
            name: 'Route trainers and 62 major battles',
            layer: 'vol2',
            category: 'vol2-battles-guide',
            badge: '1,139 Trainers',
            blurb: 'Short route battles leave you time to prepare for the next major opponent.',
            details:
              'Route trainers average two or three Pokémon and pay 20% more. Before each major battle, you can find at least three Pokémon families that can counter the opponent’s strategy in any season. In 17 fights, you win the Mega Stone your opponent used.',
            tags: ['17 Mega Stones', '34 Briefings'],
          },
          {
            id: 'vol2-facilities',
            name: 'Battle Subway and tournament streaks',
            layer: 'vol2',
            category: 'vol2-battles-guide',
            badge: '7,136 Sets',
            blurb: 'A lucky Quick Claw activation can no longer cost you a winning streak.',
            details:
              'Battle Subway and Pokémon World Tournament opponents no longer use Quick Claw, Guillotine, Bright Powder, Double Team or King’s Rock. Attacks can still miss, and critical hits still count.',
            tags: ['Battle Subway', 'PWT'],
          },
          {
            id: 'guide-pwa',
            name: 'Interactive Strategy Guide & 1,372-Entry Pokédex',
            layer: 'vol2',
            category: 'vol2-battles-guide',
            badge: 'Vol. II Exclusive',
            credit: { label: 'B4Ya Guide', creditId: 'b4ya-community-guide', kind: 'inspired' },
            blurb: 'Check the team you’ll face on your difficulty and see which Pokémon can survive its attacks.',
            details:
              'Use the damage calculator to compare teammates, then find them on the 3D maps of Unova and Johto. After downloading the Guide, you can use the maps, Pokédex and save tracker offline.',
            guideHref: 'view-guide',
            guideLabel: 'Open Walkthrough',
            tags: ['3D Atlas', 'Damage Calc'],
          },
        ],
      },
      {
        id: 'vol2-difficulty',
        label: 'Difficulty & Campaign Pacing',
        icon: 'icon-[lucide--trending-up]',
        summary:
          'You choose your difficulty when starting a New Game, and it stays locked to that save. Your choice affects how far you can train before each battle, which Pokémon your opponents bring and how much they know about your team.',
        entries: [
          {
            id: 'diff-modes',
            name: 'Easy, Normal & Challenge Modes',
            layer: 'vol2',
            category: 'vol2-difficulty',
            badge: 'New Game',
            blurb: 'Choose how far you can train and when you can switch Pokémon or use your Bag.',
            details:
              'Easy lets you train freely, heal from your Bag and switch after a knockout. Normal and Challenge enforce level caps and remove free switches and Bag use in trainer battles. On Challenge, 18 major Unova teams change and opponents can be one to four levels higher.',
            tags: ['Level Caps', 'Edge EXP'],
          },
          {
            id: 'johto-curve',
            name: 'How Johto’s Gyms adjust to your badge order',
            layer: 'vol2',
            category: 'vol2-difficulty',
            badge: 'Lv 13–95',
            blurb: 'After Morty, you can challenge five Johto Gyms in any order.',
            details:
              'On Normal and Challenge, your level limit rises from 62 at Iris to 66 for Chuck, 68 for Jasmine and 70 for Morty. The next five Gyms scale from 72 to 80 as you earn badges. Save a Leader for last and you’ll face a stronger team.',
            tags: ['Johto', 'Badge Scaling'],
          },
        ],
      },
      {
        id: 'vol2-pokemon',
        label: 'Pokémon, Moves & Abilities',
        icon: 'icon-[lucide--dna]',
        summary:
          'A Pokémon you remember from Black 2 may have a different type or ability in Vol. II. Check these changes before deciding which attacks it can survive and which moves to teach it.',
        entries: [
          {
            id: 'vol2-species-retypes',
            name: 'New types and earlier evolutions',
            layer: 'vol2',
            category: 'vol2-pokemon',
            badge: '187 type changes',
            blurb: 'Arbok’s new Dark typing lets it switch into Psychic attacks without taking damage.',
            details:
              'In Black 2, Psychic attacks dealt double damage to Arbok. Now it can protect a Fighting-type teammate by taking that attack for it. Across 1,080 forms, 187 species change type and 41 evolutions happen earlier.',
            tags: ['128 Megas', '41 Earlier Evolutions'],
          },
          {
            id: 'vol2-learnsets-tms',
            name: 'Which moves can your Pokémon learn?',
            layer: 'vol2',
            category: 'vol2-pokemon',
            badge: 'TM01–TM199',
            blurb: 'More Pokémon can learn the moves you need to cover a weakness in your team.',
            details:
              'Check the Guide before replacing a teammate. Vol. II revises level-up moves for 916 Pokémon, adds 1,081 ways to teach moves with TMs and updates egg moves across 171 evolutionary lines.',
            guideHref: 'app-moves',
            guideLabel: 'Moves directory',
            tags: ['Level Up', 'Egg Moves'],
          },
          {
            id: 'definitive-moves',
            name: '63 Extra Moves & TM195–TM199',
            layer: 'vol2',
            category: 'vol2-pokemon',
            badge: '822 total',
            credit: {
              label: 'Background_Border_33 & rep0mancer',
              creditId: 'bb2-definitive-edition',
              kind: 'external',
            },
            blurb: 'Chilly Reception starts snow and switches in a teammate in a single turn.',
            details:
              'A teammate that benefits from snow can attack immediately on its next turn. The new moves from Definitive Edition also include Expanding Force, which grows stronger on Psychic Terrain.',
            tags: ['822 Moves', '199 TMs'],
          },
          {
            id: 'vol2-moves',
            name: '301 revised moves, including Cut and Strength',
            layer: 'vol2',
            category: 'vol2-pokemon',
            badge: '301 Moves',
            blurb: 'Cut now hits Water types for extra damage, and Strength can take down Flying types.',
            details:
              'Cut is a Grass attack with 65 power. Strength is a Rock attack with 85 power. Rock Smash now has 60 power. The update also improves accuracy on several common attacks and limits some setup moves to five or ten uses.',
            tags: ['Champions 2026', 'HMs'],
          },
          {
            id: 'vol2-abilities',
            name: 'How abilities change in battle',
            layer: 'vol2',
            category: 'vol2-pokemon',
            badge: 'Vol. II Only',
            credit: { label: 'Cascade W2', creditId: 'cascade-white-2', kind: 'inspired' },
            blurb: 'Heatproof now prevents burns, protecting physical attackers from losing damage.',
            details:
              'Truant lets you use a status move on a resting turn. Iron Fist boosts punching moves by 30%, and Regenerator restores a quarter of a Pokémon’s maximum HP when it leaves battle.',
            tags: ['Iron Fist', 'Regenerator'],
          },
        ],
      },
      {
        id: 'vol2-ecology-economy',
        label: 'Wild Pokémon, shops and trades',
        icon: 'icon-[lucide--trees]',
        summary:
          'When you need a new teammate, the Area Map shows where to look. Shops, trades and items you find along the way can help you prepare that Pokémon for the next Gym.',
        entries: [
          {
            id: 'vol2-encounters',
            name: 'Where to find Pokémon in each season',
            layer: 'vol2',
            category: 'vol2-ecology-economy',
            badge: '219 Locations',
            blurb: 'Catch all 27 starters in the wild and complete the Pokédex without breeding.',
            details:
              'If a Pokémon appears at a rate of just 1%, another encounter offers at least a 5% chance. The Guide shows which season to visit and whether to search grass, fish or use Surf.',
            guideHref: 'app-grottos',
            guideLabel: 'Hidden Grottos',
            tags: ['Four Seasons', '20 Grottos'],
          },
          {
            id: 'vol2-economy',
            name: 'Shops, field items and trades',
            layer: 'vol2',
            category: 'vol2-ecology-economy',
            badge: '33 Poké Marts',
            blurb: 'Give a teammate the Berry Juice from Floccesy Ranch so it can heal during Cheren’s battle.',
            details:
              'A Poké Ball costs ₽100 and a Repel costs ₽10. Castelia sells Mints and Ability Capsules for ₽5,000 each. In Driftveil, you can buy Berries to redistribute a teammate’s training points.',
            guideHref: 'app-econ',
            guideLabel: 'PokéMarts & Shops',
            tags: ['147 Pickups', '35 Trades'],
          },
        ],
      },
    ],
  }),

  buildGroup({
    id: 'vol3',
    shortTitle: 'Vol. III',
    anchor: 'features-vol3',
    kicker: '24 Badges · New 3DS Exclusive',
    title: 'Vol. III · The Complete Trilogy',
    tagline: 'Three connected acts back-to-back, followed by a full Post Game across every era and region.',
    intro:
      'Play Hilbert’s Act I in Black & White Unova, continue two years later as Rosa in Act II through Giant Chasm’s Fracture, and cross Johto in Act III before unlocking all three acts’ post-games together.',
    saveNote: 'Vol. III uses a separate 2 MiB save.',
    icon: 'icon-[lucide--layers]',
    tone: 'teal',
    categories: [
      {
        id: 'vol3-journeys',
        label: 'Three Back-to-Back Acts',
        icon: 'icon-[lucide--signpost]',
        summary: 'One continuous 24-badge trilogy leading straight into Post Game across Unova and Johto.',
        entries: [
          {
            id: 'vol3-hilbert',
            name: 'Act I · Hilbert in Black & White Unova',
            layer: 'vol3',
            category: 'vol3-journeys',
            blurb: 'Play the original Unova campaign with dynamic Truth/Ideals branching through N’s Castle.',
            details:
              'Defeat King N and Ghetsis (Cap 58) to keep Hilbert’s Act I party and PC Boxes safe for later while carrying his Pokédex forward into Act II.',
            guideHref: 'v3-ch-1',
            guideLabel: 'Act I walkthrough',
          },
          {
            id: 'vol3-rosa',
            name: 'Act II & Act III · Rosa’s Unova Fracture & Johto Convergence',
            layer: 'vol3',
            category: 'vol3-journeys',
            blurb: 'Travel Unova two years later through Giant Chasm, then start fresh at Lv 5 for Johto.',
            details:
              'After Ghetsis triggers the Pokédex Fracture and locks Rosa’s Act II team away until you return, begin Act III in Aspertia City with Grookey, Fennekin, or Popplio, cross Mainland-first Johto across 8 Gyms, find Hilbert in Dragon’s Den, catch Ho-Oh, rescue him and N from Team Rocket in Kanto, and complete Return #1 and Return #2.',
          },
        ],
      },
      {
        id: 'vol3-reunion',
        label: 'Team Reunions, Switching & Post Game',
        icon: 'icon-[lucide--history]',
        summary: 'Reunite all three squads and explore every era’s post-game from one save.',
        entries: [
          {
            id: 'vol3-encounters',
            name: 'Changing Habitats Across Two Years',
            layer: 'vol3',
            category: 'vol3-reunion',
            blurb: 'Look for different Pokémon on familiar Unova routes and retabled Johto habitats.',
            details:
              'Revisit Unova two years later to find new species on familiar routes. After the true ending, look for 63 special encounters at 49 sites. At a shared Poké Ball, catch the current Pokémon and interact again for the next one.',
          },
          {
            id: 'vol3-travel',
            name: 'SELECT Switching & Celebi Time Travel',
            layer: 'vol3',
            category: 'vol3-reunion',
            blurb:
              'Switch between Rosa and Hilbert via SELECT once he joins at Kanto’s Power Plant, and travel across eras in post-game.',
            details:
              'Choose Continue after the true ending to receive Celebi in Nuvema Town. With Celebi in your party, use Time Travel to move between Act I Post Game (Alder Cap 75), Act II Post Game (Iris Cap 67), and Act III Post Game (Indigo Plateau Cap 86 and Red on Mt. Silver at Cap 95).',
          },
          {
            id: 'vol3-vault',
            name: 'Full Multi-Act PC Storage (2 MiB Save)',
            layer: 'vol3',
            category: 'vol3-reunion',
            blurb: 'Reunite your Act I, Act II, and Act III teams without losing a single Pokémon.',
            details:
              'Hilbert’s Act I and Johto teams join your PC Boxes when he meets Rosa at Kanto’s Power Plant. Recover Rosa’s Act II party and PC Boxes at Return #1 in Giant Chasm so every partner and Mega Stone from all three acts can challenge Post Game together.',
          },
        ],
      },
    ],
  }),

  buildGroup({
    id: '3ds',
    shortTitle: 'New 3DS',
    anchor: 'features-3ds',
    kicker: 'Native Hardware Presentation · New 3DS',
    title: 'Native New 3DS Port Enhancements',
    tagline: 'Vol. I and II share saves with DS and melonDS. Vol. III uses a separate 2 MiB save.',
    intro: 'Play in widescreen at 60 FPS with stereoscopic 3D, ZL fast-forward and C-Gear LiveSync.',
    icon: 'icon-[lucide--gamepad-2]',
    tone: 'violet',
    categories: [
      {
        id: 'n3ds-display',
        label: 'Widescreen, 60 FPS & Stereoscopic 3D',
        icon: 'icon-[lucide--monitor]',
        summary: 'Native PICA200 rendering that fills both 3DS screens cleanly without stretching.',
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
              'Overworld, battles, Title, and cutscenes render natively across the full 400×240 upper screen without stretching, while the lower display fills 320×240 with exact 1.25× touch mapping. Optional pixel_field and 800×240 2D scanout modes are included.',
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
            blurb:
              'Deadline-aligned 4-core pipeline holding locked ~59.8 FPS across overworld, menus, and Double Battles.',
            details:
              'Interpolates presentation at 60 Hz on New 3DS while keeping underlying game simulation ticks untouched for exact DS timing. Includes an optional on-screen FPS counter.',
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
            blurb: 'Hybrid Catmull-Rom + xBRZ + FXAA scaling with a live Smooth vs Crisp pixel-art sprite toggle.',
            details:
              'Keeps authentic BW2 glyphs razor-sharp while smoothing 3D world textures and UI panels. Toggle Sprite Style between Smooth (HD) and Crisp (1× pixel art) live inside Options.',
            tags: ['xBRZ + FXAA', 'Sprite Style'],
          },
          {
            id: 'n3ds-stereo',
            name: 'Stereoscopic 3D & Animated 3D CIA Banner',
            layer: '3ds',
            category: 'n3ds-display',
            badge: '3D Slider',
            credit: { label: 'GabeSud0 + Project_CTR', creditId: 'pokeplatinum-3ds', kind: 'extended' },
            blurb: 'Per-eye PICA200 stereoscopic depth, clean HOME resume, and a rotating 3D Kyurem HOME Menu banner.',
            details:
              'Slide up the hardware 3D slider for true diorama-style stereoscopic depth. Packages from your own ROM into a standalone HOME Menu CIA with an animated 3D Kyurem banner and clean L+R+START+SELECT soft reset.',
            tags: ['Stereo 3D', 'HOME Menu CIA', '3D Banner'],
          },
        ],
      },
      {
        id: 'n3ds-hardware',
        label: 'Multiplayer, Hardware Controls & LiveSync',
        icon: 'icon-[lucide--wifi]',
        summary:
          'Shared-overworld co-op, tunneled wireless/IR play, built-in online services, ZL fast-forward, and LiveSync.',
        entries: [
          {
            id: 'n3ds-multiplayer',
            name: 'Online Multiplayer, LinkRoom Co-Op & Built-In GTS',
            layer: '3ds',
            category: 'n3ds-hardware',
            badge: 'New 3DS only',
            credit: { label: 'pokebw2 + LinkRoom Relay', creditId: '3ds-embedded-libs-relay', kind: 'extended' },
            blurb:
              'Explore Unova and Johto live with up to 8 friends and their Following Pokémon, tunnel Union Room/IR battles over the internet, and use built-in GTS, Wonder Trade, and Mystery Gift.',
            details:
              'Host or join a 4-character LinkRoom code right from Game Sync Settings or C-Gear to see remote players and their Boundless Following Pokémon walk live beside you. Active LinkRooms automatically tunnel DS Local Wireless (WM) and Infrared (IR) frames over WebSockets for online Union Room, Entralink, Multi Battle Subway, IR Battles/Trades, and Join Avenue, alongside native Mystery Gift, Global Terminal GTS, Wonder Trade, Battle Videos, PWT Downloads, and Wi-Fi Club matchmaking.',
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
            blurb:
              'Hold ZL for 4× overworld and battle speed with continuous audio and automatic 1× in menus and FMVs.',
            details:
              'A small FF indicator appears in the corner while you fast-forward, and the picture keeps its full quality. Release ZL to return to normal speed. Menus, fishing bite prompts and the opening sequence stay at 1×.',
            media: {
              id: 'media-3ds-zl-ff',
              kind: 'clip',
              aspect: '3ds-wide',
              title: 'ZL 4× Fast-Forward',
              capturePrompt:
                'Run through Nimbasa City at normal speed, hold ZL to run at 4× with the FF indicator showing, then release it and keep running at 1×.',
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
              'Enable LiveSync in Options or Game Sync Settings. Direct LAN uses *.lan.pokebw.dev TLS on your home Wi-Fi via stateless Bunny Scriptable DNS, syncing party, boxes, battle state, badges, and live location directly into this PWA.',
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
