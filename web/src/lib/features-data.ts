/**
 * Player-facing Features catalog for Boundless Black 2 Enhanced & Redux.
 * Two sections only: Layer 1 Enhanced, then Layer 2 Redux-specific.
 * Rendered by FeaturesView.svelte and checked by web/tests/features.test.ts.
 */

export type FeatureTone = 'amber' | 'sky' | 'emerald' | 'violet' | 'rose' | 'teal';

export type FeatureLayer = 'enhanced' | 'redux' | '3ds';

export interface FeatureHighlight {
  label: string;
  value: string;
}

export interface FeatureEntry {
  id: string;
  name: string;
  layer: FeatureLayer;
  blurb: string;
  details: string;
  /** Compact chip under the title (e.g. SELECT, Options). */
  badge?: string;
  highlights?: Array<FeatureHighlight>;
  tags?: Array<string>;
  /** In-guide deep link (hash without #). */
  guideHref?: string;
  guideLabel?: string;
}

export interface FeatureGroup {
  id: 'enhanced' | 'redux' | '3ds';
  anchor: string;
  kicker: string;
  title: string;
  shortTitle: string;
  intro: string;
  iconId: string;
  tone: FeatureTone;
  entries: Array<FeatureEntry>;
}

export const FEATURES_START_NOTE = {
  headline: 'Start a fresh save for Redux',
  summary:
    'Layer 2 Redux rewrites abilities, learnsets, and trainer data. Gen 5 stores each Pokémon’s ability ID in the save, so loading a pre-Redux file leaves old party members with outdated kits. Always begin a new adventure on the Redux patch.',
  layers:
    'Every Redux build includes Enhanced. Play Enhanced alone for QoL, battle tools, DexNav, and opt-in Nuzlocke on the vanilla Boundless curve  -  or stack Redux for Easy / Normal / Challenge, curated wilds, modernized marts, and rebuilt trainers. The native New 3DS CIA (bw2-3ds) runs the same Enhanced/Redux ROM with widescreen, 60 FPS presentation, stereoscopic 3D, and LiveSync  -  without changing game rules or save compatibility.',
} as const;

export const FEATURE_GROUPS: ReadonlyArray<FeatureGroup> = [
  {
    id: 'enhanced',
    shortTitle: 'Enhanced',
    anchor: 'features-enhanced',
    kicker: 'Layer 1 · Base Enhanced',
    title: 'Enhanced Features',
    intro:
      'Everything in the Base Enhanced patch  -  UI polish, field QoL, DexNav, Strategy Pokédex, OST, opt-in Nuzlocke, and the companion guide tools  -  without changing Boundless Black 2’s vanilla progression balance.',
    iconId: 'bolt',
    tone: 'sky',
    entries: [
      {
        id: 'ui-improvements',
        name: 'UI Improvements',
        layer: 'enhanced',
        badge: 'Layer 1',
        blurb:
          'Battle HUD, Mega Evolve touch control, Instant UI / Fast Speed, Quick Save, Bag Auto-Sort, and Black 2 / White 2 themes.',
        details:
          'All of this ships in Base Enhanced on DS, emulator, and New 3DS alike. Battle Info (default ON) uses compact 9×9 dual-type badges, Gen 5 effectiveness pills (4× / 2× / ½ / ¼ / 0×), and caught wild [Ball] [Type] Name markers. Capture % pills sit on Battle Bag cards; Quick Throw (X or tap the status bar) reuses your last ball in single-target wilds. Mega Evolve is a Gen 5–styled hex touch button (with rotation medallion when needed) on the Fight screen after you have the Key Stone  -  not a 3DS exclusive. Options split Instant UI (text / HP / EXP bars) from Fast Speed (2× field and battle animations), plus Quick Save and Bag Auto-Sort (default ON; remembers each pocket’s last sort). UI Theme swaps Black 2 / White 2 skins; Color Theme cycles eight accents across menus and battle HUD.',
        highlights: [
          { label: 'Battle HUD', value: 'Types, effectiveness, balls' },
          { label: 'Mega Evolve', value: 'Hex button on Fight' },
          { label: 'Capture', value: 'Odds pills & Quick Throw' },
          { label: 'Pacing', value: 'Instant UI & Fast Speed' },
          { label: 'Menus', value: 'Quick Save & Auto-Sort' },
          { label: 'Themes', value: 'B2 / W2 skins & 8 colors' },
        ],
        tags: ['Battle', 'Mega', 'Themes'],
        guideHref: 'controls-options',
        guideLabel: 'Controls & Options',
      },
      {
        id: 'bw1-protagonists',
        name: 'Hilbert & Hilda',
        layer: 'enhanced',
        badge: 'New Game',
        blurb: 'Play as the original Black & White protagonists with full overworld, battle, and Trainer Card remaps.',
        details:
          'After Boy/Girl at New Game, pick Nate/Rosa or Hilbert/Hilda. Choosing Hilbert/Hilda sets the BW1 trainer style, skips the BW2 skin-tone screen, and remaps overworld animations, battle sprites, Trainer Card portraits, Fly, and Xtransceiver assets. Nate/Rosa keep Boundless Black 2’s Light/Dark skin-tone picker.',
        tags: ['Hilbert', 'Hilda', 'Protagonists'],
      },
      {
        id: 'select-menu',
        name: 'SELECT Quick Menu',
        layer: 'enhanced',
        badge: 'SELECT',
        blurb: 'Portable PC, Change Season, Day Cycle, Auto Run, and optional Infinite Repel.',
        details:
          'Stand idle with a starter in the party and press SELECT. Change Season swaps Auto / Spring / Summer / Autumn / Winter for seasonal wilds and Castelia Sewers water. Day Cycle defaults to Fake RTC (1 real hour = one in-game day) or Real DS clock. Infinite Repel unlocks from the Aspertia home Wii menu.',
        tags: ['Portable PC', 'Seasons', 'Auto Run'],
        guideHref: 'controls-options',
        guideLabel: 'Full controls guide',
      },
      {
        id: 'fast-center-capture',
        name: 'Fast Centers & Full-Party Capture Swap',
        layer: 'enhanced',
        badge: 'Field',
        blurb: 'Nurse heals on the first press; catch with a full party and swap any slot into the box.',
        details:
          'Pokémon Center dialogue skips the long hand-off sequence while keeping the heal jingle and Pokérus notice. With six party members and free PC space, a catch asks whether to add the new Pokémon now and opens the native party screen to swap any slot (including Eggs).',
        tags: ['Healing', 'Catching'],
      },
      {
        id: 'battle-scan-ai',
        name: 'Battle Scan & Boundless AI',
        layer: 'enhanced',
        badge: 'Hold L/R',
        blurb: 'Read-only foe summary in battle; smarter damage, KO, and hazard decisions for enemies.',
        details:
          'Hold L or R during battle for Battle Scan without changing your party summary flow. Press L/R on the Summary screen to inspect IVs/EVs. Enemy AI ranks damage/KO forecasts, hazard switches, and immunity penalties with difficulty-aware move knowledge.',
        tags: ['IVs/EVs', 'AI'],
        guideHref: 'trainers-school',
        guideLabel: "Trainer's School",
      },
      {
        id: 'dexnav-strategy-dex',
        name: 'Native DexNav & Strategy Pokédex',
        layer: 'enhanced',
        badge: 'C-Gear / Dex',
        blurb: 'BW2 Habitat + Dowsing DexNav UI, plus a five-tab in-game Strategy Pokédex.',
        details:
          'DexNav searches any listed area species without needing to see or catch it first. The Strategy Pokédex uses Habitat + National navigation with INFO / AREA / MOVES / CRY / FORMS, live base-stat pages, and curated Mega / Regional entries.',
        tags: ['DexNav', 'Pokédex'],
      },
      {
        id: 'overworld-ost-moves',
        name: 'Overworld Encounters, OST & Definitive Moves',
        layer: 'enhanced',
        badge: 'Engine',
        blurb: 'Bump-to-battle wilds in tall grass, the Complete OST pack, and the Definitive move engine.',
        details:
          'Roaming wild Pokémon can bump into you in grass. The Complete OST patch expands trainer and legendary music. Definitive Moves adds 142 modern moves with animations and learnset/TM support while Enhanced keeps vanilla BB2 encounter and trainer balance.',
        tags: ['Overworld', 'OST', 'Moves'],
      },
      {
        id: 'aggressive-overworld',
        name: 'Aggressive Overworld Encounters',
        layer: 'enhanced',
        badge: 'Field',
        blurb: 'Predators and territorial Pokémon spot you in the grass, give chase, and jump you into battle.',
        details:
          'Every species has a temperament: calm, territorial, aggressive or ferocious. While you stand in their grass or water, bolder spawns notice you (3 / 4 / 5 tiles) and chase, as long as they are not outleveled by your lead Pokémon by more than 3 / 7 / 15 levels. They move faster than you walk but slower than you run, so running or stepping out of the grass gets you away. Reach you or your Following Pokémon and the battle starts. Legendaries and gentle species like Chansey or Snorlax never chase. Turning off OVERWORLD ENC. in Options disables it with the rest of the overworld encounters.',
        highlights: [
          { label: 'Temperaments', value: 'Calm → Ferocious' },
          { label: 'Escape', value: 'Run or leave the grass' },
          { label: 'Level check', value: 'Your lead vs. the wild' },
        ],
        tags: ['Overworld', 'Wild Pokémon', 'Chase'],
      },
      {
        id: 'nuzlocke',
        name: 'Built-In Nuzlocke Challenge',
        layer: 'enhanced',
        badge: 'Opt-in',
        blurb: 'Asked once at New Game. Default is No  -  say Yes and the rules lock for that save.',
        details:
          '122-area first-encounter catch lock, permadeath (no Center/whiteout/PC healing or Revive items), forced nicknames, and a whiteout game-over menu (A continue / START title). Optional Dupes Clause, Shiny Clause, and Gifts/Statics/DexNav area counting. Set battle style still follows Difficulty when Redux is installed.',
        tags: ['Permadeath', 'Nicknames', 'Dupes'],
      },
      {
        id: 'guide-pwa',
        name: 'Interactive Strategy Guide',
        layer: 'enhanced',
        badge: 'Offline PWA',
        blurb: 'Two-volume walkthrough, 3D route atlas, 1,372 Pokédex entries, and reference appendices.',
        details:
          'Lazy chapter chunks, B2ST animated sprites, difficulty-aware boss dossiers, and Universal Search across Pokémon, moves, TMs, trainers, and maps  -  cached for offline play at boundless.pokebw.dev.',
        tags: ['Walkthrough', 'Pokédex', 'Atlas'],
        guideHref: 'view-guide',
        guideLabel: 'Open Walkthrough',
      },
      {
        id: 'trainer-profile',
        name: 'Trainer Profile & Save Tools',
        layer: 'enhanced',
        badge: 'Companion',
        blurb: 'Import DS or emulator saves, track badges and Dex progress, and open local companion tools.',
        details:
          'Drag-and-drop .sav / .dsv / .srm files, Living Dex organizer, damage calc, and shiny hunt helpers  -  all local in the browser. Live wireless mirroring is New 3DS–only (see C-Gear LiveSync).',
        tags: ['Save import', 'Profile'],
        guideHref: 'vol-sync',
        guideLabel: 'Trainer Profile',
      },
      {
        id: 'cia-patcher',
        name: 'In-Browser 3DS CIA / NDS Patcher',
        layer: 'enhanced',
        badge: 'Client-side',
        blurb: 'Patch a clean Black 2 dump to Enhanced or Redux .nds / New 3DS .cia entirely in your browser.',
        details:
          'VCDIFF chunks download to the client; zero ROMs are hosted by the site. Supply your own legal dump, apply the Boundless Enhanced / Redux patch locally, and install via FBI or your preferred DS loader.',
        tags: ['CIA', 'VCDIFF', 'NDS'],
        guideHref: 'vol-patcher',
        guideLabel: 'Open Patcher',
      },
    ],
  },
  {
    id: 'redux',
    shortTitle: 'Redux',
    anchor: 'features-redux',
    kicker: 'Layer 2 · Optional Redux',
    title: 'Redux-Specific Features',
    intro:
      'The optional balance overhaul stacked on Enhanced. Requires a new save. Adds Easy / Normal / Challenge, Edge EXP caps, and a full rewrite of species, moves, wilds, trainers, and shops.',
    iconId: 'sparkle',
    tone: 'emerald',
    entries: [
      {
        id: 'diff-easy',
        name: 'Easy (Classic Rules)',
        layer: 'redux',
        badge: 'Caps OFF',
        blurb: 'Shift/Set choice, bag items allowed, softer enemy levels and light organic IVs/EVs.',
        details:
          'Level caps stay off. Foes sit roughly −1…−5 levels with light IVs (1–20) and EVs (0–240). New Game defaults Battle Style to Set; you can still pick Shift in Options. Switch modes anytime under Unova Link → Key System → Difficulty.',
        tags: ['Casual', 'Items ON', 'Shift/Set'],
      },
      {
        id: 'diff-normal',
        name: 'Normal',
        layer: 'redux',
        badge: 'Edge EXP caps',
        blurb: 'Forced Set, no bag items in trainer battles, ace levels match the current cap.',
        details:
          'Full-game Edge EXP caps (Unova 13→62, Johto through Red 66→95, then Lv 100). Trainer battles lock Set style and block battle bag items; wild catches still allow Poké Balls. AI uses balanced spreads and smart move knowledge.',
        tags: ['Set only', 'No items', 'Caps ON'],
      },
      {
        id: 'diff-challenge',
        name: 'Challenge',
        layer: 'redux',
        badge: '+1…+4 foes',
        blurb: 'Normal’s rules plus hotter levels, bespoke Gym/E4/Champion rosters, and full competitive AI.',
        details:
          'Caps track Challenge offsets (Unova 14→66, Johto through Red 70→99). Eighteen Unova Gym / Elite Four / Champion pairs get unique Challenge kits with full EV spreads and move-knowledge AI. Mid-run: stepping up from Easy pauses EXP on over-capped Pokémon until your next badge; dropping to Easy lifts caps immediately.',
        tags: ['Hardest', 'Bespoke bosses'],
      },
      {
        id: 'redux-pokemon',
        name: 'Pokémon, Types & Evolutions',
        layer: 'redux',
        badge: '1,073 forms',
        blurb: 'Audited retypes, smoother catch rates, earlier late-game evolutions, signature kits.',
        details:
          '201 base retypes (216 with forms), 14 outlier BST trims, catch-rate floors (e.g. Beldum 3→45), 32 smoothed evolutions, 883 custom learnsets, and Law-gated ability/move pairs so finished evolutions keep usable kits. Includes 1,308 curated Mega & Regional Pokédex entries in ROM text.',
        tags: ['Retypes', 'Learnsets', 'Evolutions'],
        guideHref: 'app-moves',
        guideLabel: 'Moves directory',
      },
      {
        id: 'redux-moves-tms',
        name: 'Moves, TMs & Egg Moves',
        layer: 'redux',
        badge: '301 moves',
        blurb: 'Champions 2026 updates, accuracy floors, setup PP discipline, and expanded TM access.',
        details:
          '301 move updates with anti-RNG accuracy passes and 5–10 PP on key setup/stall tools. 429 TM01–TM95 compatibility upgrades (600 grants), 187 TM96–TM199 upgrades (403 grants), and 164 retyped breedable egg-move lines. Redux-only ability rules (Iron Fist, Regenerator, and more) apply only on this layer.',
        tags: ['TMs', 'Egg moves', 'Abilities'],
      },
      {
        id: 'redux-encounters',
        name: 'Wild Encounters & Grottos',
        layer: 'redux',
        badge: '219 locations',
        blurb: 'Four-season ecology, 100% family obtainability, and 20 zero-grind Hidden Grottos.',
        details:
          'All 219 tables curated across seasons with distinct Surf / Fish / Dark Grass / Phenomenon pools, wild starters in all four seasons, no 1%-only grinds, synced Unova Town Map habitats, and Hidden Grottos with direct-wild HAs plus unique loot.',
        tags: ['Wilds', 'Grottos', 'Seasons'],
        guideHref: 'app-grottos',
        guideLabel: 'Hidden Grottos',
      },
      {
        id: 'redux-trainers',
        name: 'Trainers, Bosses & Facilities',
        layer: 'redux',
        badge: '1,139 trainers',
        blurb: 'Route trainers trimmed, bosses hand-crafted, Subway/PWT scrubbed of RNG cheese.',
        details:
          '≈2.55 Pokémon per active route fight, +20% prize money, 62 boss counterplay plans, 34 Gym Guide / Cameo / League briefings, Mega-boss stone reward loops, and 7,136 Battle Subway & PWT sets cleared of evasion / OHKO / flinch-lock kits.',
        tags: ['Bosses', 'Subway', 'PWT'],
      },
      {
        id: 'redux-economy',
        name: 'Marts, Items & Trades',
        layer: 'redux',
        badge: '24 marts',
        blurb: 'Lean clerks, cheap balls/repels, story TMs under ₽10,000, upgraded field items and trades.',
        details:
          '139 affordable story TMs, ₽1,000 Heart Scales, ₽5,000 Ability Capsules, League Ether / Rare Candy pricing, 50%-off Poké Balls from ₽100, ₽10 Repels, 133 field-item upgrades, and 35 refreshed in-game trades.',
        tags: ['Economy', 'TMs', 'Trades'],
        guideHref: 'app-econ',
        guideLabel: 'PokéMarts & Shops',
      },
    ],
  },
  {
    id: '3ds',
    shortTitle: 'New 3DS',
    anchor: 'features-3ds',
    kicker: 'Native CIA · bw2-3ds',
    title: 'New 3DS Enhancements',
    intro:
      'Presentation and hardware features from the companion native New 3DS engine. Same Enhanced/Redux game data and cartridge-compatible saves  -  sharper screens, 60 FPS field, stereoscopic 3D, ZL fast-forward, and HOME Menu install from your own dump.',
    iconId: 'install',
    tone: 'violet',
    entries: [
      {
        id: 'n3ds-widescreen',
        name: 'Widescreen & Sharper 3D',
        layer: '3ds',
        badge: 'Default on',
        blurb: '400×240 upper screen, filled lower touch screen, widened 3D world, and 2×2 supersampled PICA200 3D.',
        details:
          'Both screens fill the New 3DS display (1.25× DS layout). Field, battle, title, and cutscenes use a wider 320×192 3D projection without stretch, with smooth3d supersampling (480×800 overworld / 240×400 battle) resolving cleanly to 400×240. Optional pixel_field mode renders the overworld at 1:1 DS pixels.',
        tags: ['Widescreen', 'SSAA', 'Touch'],
      },
      {
        id: 'n3ds-60fps',
        name: '60 FPS Field & Presentation',
        layer: '3ds',
        badge: 'New 3DS',
        blurb: 'Deadline-aligned 4-core pipeline with interpolated 60 Hz field, menus, and DRAWN_PLAIN battles.',
        details:
          'Always on for New 3DS (off on Old 3DS). Game simulation ticks stay unmodified  -  only presentation interpolates. Holds locked ~59.8 fps across overworld, Summary, X/Y menus, and Double Battles, with automatic step-down under load.',
        tags: ['60 FPS', 'New 3DS'],
      },
      {
        id: 'n3ds-zl-ff',
        name: 'ZL Fast-Forward',
        layer: '3ds',
        badge: 'Hold ZL',
        blurb: 'Hold ZL for 4× overworld and battle speed with automatic 1× in field menus, Title, and FMV.',
        details:
          'Audio stays continuous while you hold ZL. A lightweight warp-streak screen effect shows that fast-forward is active. Field menus and title/FMV scenes automatically drop back to 1× so dialogue and cutscenes stay readable.',
        tags: ['Speed', 'ZL'],
      },
      {
        id: 'n3ds-filters',
        name: 'HD 2D / 3D Filters & Sprite Style',
        layer: '3ds',
        badge: 'Options',
        blurb: 'Hybrid Catmull-Rom + xBRZ + FXAA 2D, xBRZ-smoothed 3D textures, and Smooth / Crisp sprite toggle.',
        details:
          'Default filter_2d 4 keeps authentic BW2 glyphs sharp. filter_3d 4 smooths textures while large battle and Summary sprites stay crisp at 1×. In-game Options: SPRITES SMOOTH (HD default) or CRISP (pixel-art sprites) with live switching and settings.bin persistence. Optional FPS counter badge sits beside the Wi-Fi icon.',
        tags: ['xBRZ', 'Sprites', 'Text'],
      },
      {
        id: 'n3ds-stereo',
        name: 'Stereoscopic 3D',
        layer: '3ds',
        badge: '3D slider',
        blurb: 'Per-eye PICA200 rendering with depth fitting, overscan guard, and diorama-style convergence.',
        details:
          'The hardware 3D slider controls depth (flat 2D at screen depth when down). Optional screen_800px mode enables native 800×240 slider-down upper-screen scanout on supported hardware. Soft reset (L+R+START+SELECT) and HOME Menu suspend/resume restore the PICA200 pipeline cleanly.',
        tags: ['Stereo 3D', 'HOME'],
      },
      {
        id: 'n3ds-livesync',
        name: 'C-Gear LiveSync',
        layer: '3ds',
        badge: 'New 3DS only',
        blurb:
          'Wireless progress mirror from the New 3DS CIA to this Strategy Guide  -  not available on DS / emulator builds.',
        details:
          'Toggle LiveSync from Options / Title Game Sync Settings (livesync_autostart in settings.bin). Direct LAN uses *.lan.pokebw.dev TLS so the guide talks to your 3DS on the same Wi-Fi with zero relayed game traffic; Cloud Mirror is available when LAN TLS is not. Saves stay the 1 MiB Boundless layout and remain portable with DS/emulator files. DS and emulator playthroughs still use local .sav / .dsv / .srm import in Trainer Profile.',
        tags: ['LiveSync', 'LAN', 'Cloud'],
        guideHref: 'vol-sync',
        guideLabel: 'Open LiveSync',
      },
      {
        id: 'n3ds-cia',
        name: 'HOME Menu CIA from Your Dump',
        layer: '3ds',
        badge: 'CIA',
        blurb: 'Standalone animated 3D Kyurem banner CIA  -  Black 2, White 2, or Boundless Enhanced/Redux.',
        details:
          'Install from the HOME Menu with an isolated save folder and Title ID. CIAs are built from your own legal ROM dump (zero copyrighted assets in the repos). Boundless uses Title ID 000400000B2D6100 with a 1 MiB SHA-256 save. Real battery level reports through PM / InfoWindow / C-Gear; Checkpoint-compatible SaveData & ExtData backup is supported.',
        tags: ['CIA', 'Banner', 'Saves'],
        guideHref: 'vol-patcher',
        guideLabel: 'Open Patcher',
      },
    ],
  },
];

export const ALL_FEATURES_FLAT: ReadonlyArray<FeatureEntry> = FEATURE_GROUPS.flatMap((g) => g.entries);

export function featureLayerLabel(layer: FeatureLayer): string {
  switch (layer) {
    case 'enhanced': {
      return 'Enhanced';
    }

    case 'redux': {
      return 'Redux';
    }

    case '3ds': {
      return 'New 3DS';
    }
  }
}
