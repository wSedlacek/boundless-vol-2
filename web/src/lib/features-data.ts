/**
 * Player-facing Features catalog for Boundless Black 2 Enhanced & Redux.
 * Opens with the Boundless Black 2 foundation note, then Enhanced, Redux, and New 3DS.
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

export const FEATURES_BASE_NOTE = {
  kicker: 'Foundation · Boundless Black 2 v1.1.0',
  headline: 'Includes every Boundless Black 2 feature',
  headerLead: 'Includes every Boundless Black 2 feature.',
  summary:
    'Enhanced, Redux, and the New 3DS port all start from magickappy’s Boundless Black 2. Gens 1–9, Mega Evolution, Johto as a second region, DexNav, Following Pokémon, Global EXP Share, and the rest of the original hack stay in every build. The cards below are what this project adds on top.',
  href: 'https://magickappy.github.io/boundless-black-2/',
  linkLabel: 'Boundless Black 2 features',
  stackAria: 'How this project layers on Boundless Black 2',
  stack: [
    { name: 'Boundless Black 2', hint: 'Original hack' },
    { name: 'Enhanced', hint: 'QoL and battle tools' },
    { name: 'Redux', hint: 'Balance overhaul' },
    { name: 'New 3DS', hint: 'Widescreen presentation' },
  ],
} as const;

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
      'Enhanced adds battle tools, field shortcuts, DexNav, and an optional Nuzlocke Challenge while keeping the original Boundless Black 2 progression.',
    iconId: 'bolt',
    tone: 'sky',
    entries: [
      {
        id: 'battle-info',
        name: 'Battle Info HUD',
        layer: 'enhanced',
        badge: 'Battle',
        blurb: 'See types and move effectiveness before you attack.',
        details:
          'Battle Info is on by default. Dual-type badges show both types, and the move and target screens show damage multipliers. A Poké Ball marks wild species you’ve caught.',
      },
      {
        id: 'mega-evolve',
        name: 'Mega Evolve',
        layer: 'enhanced',
        badge: 'Fight',
        blurb: 'Trigger Mega Evolution from the Fight screen.',
        details:
          'Once you have the Key Stone, tap the hex touch button in battle. It works on DS, emulators, and New 3DS.',
        guideHref: 'controls-options',
        guideLabel: 'Controls & Options',
      },
      {
        id: 'capture-odds',
        name: 'Capture Odds',
        layer: 'enhanced',
        badge: 'Battle Bag',
        blurb: 'Compare catch chances before choosing a Poké Ball.',
        details: 'Each ball shows a color-coded capture percentage in the Battle Bag list and on its detail screen.',
      },
      {
        id: 'quick-throw',
        name: 'Quick Throw',
        layer: 'enhanced',
        badge: 'X or touch',
        blurb: 'Throw your last used Poké Ball again.',
        details:
          'In a single-target wild battle, press X or tap the status bar to throw another ball without opening the Bag.',
      },
      {
        id: 'instant-ui',
        name: 'Instant UI',
        layer: 'enhanced',
        badge: 'Options',
        blurb: 'Skip the wait for text and HP and EXP bars.',
        details:
          'Text appears immediately and the bars jump to their final values. You can set battle animation speed separately.',
      },
      {
        id: 'fast-battles',
        name: 'Fast Battles',
        layer: 'enhanced',
        badge: 'Options',
        blurb: 'Play battle animations at double speed.',
        details:
          'Battle animations play at double speed, and walking around stays at normal speed. Instant UI still controls text and the HP and EXP bars.',
      },
      {
        id: 'quick-save',
        name: 'Quick Save',
        layer: 'enhanced',
        badge: 'Options',
        blurb: 'Save without the long save animation.',
        details: 'Turn on Quick Save to go straight to saving and get confirmation as soon as it finishes.',
      },
      {
        id: 'bag-auto-sort',
        name: 'Bag Auto-Sort',
        layer: 'enhanced',
        badge: 'Options',
        blurb: 'Keep each Bag pocket in your preferred order.',
        details:
          'Auto-Sort is on by default. Choose a sort order in each pocket and the Bag remembers it the next time you open it.',
      },
      {
        id: 'ui-theme',
        name: 'UI Theme',
        layer: 'enhanced',
        badge: 'Options',
        blurb: 'Switch between Black 2 and White 2 menu skins.',
        details: 'Change the skin during your adventure and choose an accent color separately.',
      },
      {
        id: 'color-theme',
        name: 'Color Theme',
        layer: 'enhanced',
        badge: 'Options',
        blurb: 'Choose from eight accent colors.',
        details: 'Your chosen accent appears in menus and on the battle HUD with either UI theme.',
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
        name: 'Extended SELECT Quick Menu',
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
        id: 'fast-centers',
        name: 'Fast Pokémon Centers',
        layer: 'enhanced',
        badge: 'Healing',
        blurb: 'Heal your party on the first press.',
        details:
          'The nurse skips the long hand-off sequence. You still hear the healing jingle and get a notice if a Pokémon has Pokérus.',
      },
      {
        id: 'capture-swap',
        name: 'Full-Party Capture Swap',
        layer: 'enhanced',
        badge: 'Catching',
        blurb: 'Add a new catch to a full party right away.',
        details:
          'If your PC has room, choose a party member to send to the box after a catch. You can even swap out an Egg.',
      },
      {
        id: 'battle-scan',
        name: 'Battle Scan',
        layer: 'enhanced',
        badge: 'Hold L/R',
        blurb: 'Inspect an opponent during battle.',
        details: 'Hold L or R to open a read-only summary of your foe without going through your party.',
        guideHref: 'trainers-school',
        guideLabel: 'Trainer’s School',
      },
      {
        id: 'redux-ai',
        name: 'Redux AI',
        layer: 'enhanced',
        badge: 'Battle',
        blurb: 'Opponents weigh damage, knockouts, and switch risks.',
        details:
          'Trainers account for immunities and entry hazards when choosing a move or switching. How much they know about your moves depends on the difficulty.',
      },
      {
        id: 'dexnav',
        name: 'Native DexNav',
        layer: 'enhanced',
        badge: 'C-Gear',
        blurb: 'Search for a wild species in the current area.',
        details:
          'Pick any species listed for the area, even if you’ve never seen or caught it. Follow the radar to find it.',
      },
      {
        id: 'strategy-dex',
        name: 'Strategy Pokédex',
        layer: 'enhanced',
        badge: 'Pokédex',
        blurb: 'Look up stats, habitats, moves, cries, and forms in game.',
        details:
          'Browse by habitat or National number. The five tabs include live base stats, move lists, and entries for Mega and regional forms.',
      },
      {
        id: 'complete-ost',
        name: 'Complete OST',
        layer: 'enhanced',
        badge: 'Music',
        blurb: 'Hear more music during key battles.',
        details: 'The expanded soundtrack adds themes for trainer fights and legendary Pokémon encounters.',
      },
      {
        id: 'overworld-encounters',
        name: 'Overworld Encounters',
        layer: 'enhanced',
        badge: 'Field',
        blurb: 'Spot roaming wild Pokémon in tall grass.',
        details: 'Bumping into a roaming Pokémon starts a battle. You can toggle these encounters in Options.',
      },
      {
        id: 'aggressive-overworld',
        name: 'Wild Pokémon Temperaments',
        layer: 'enhanced',
        badge: 'Field',
        blurb: 'Bold wild Pokémon spot you and give chase, while timid, outmatched, or repelled ones flee.',
        details:
          'Every species has a temperament from timid to ferocious, with subtle per-Pokémon personality variance and a brief spawn grace window so newly spawned Pokémon never ambush you instantly. While you stand in their grass or water, bold spawns pause with … overhead while noticing you, then switch to an angry face as they chase. Leaving their terrain or sight switches them to ? while searching, and re-entering resumes the chase right away without the … pause. Aggressive and ferocious species also keep a shrinking base chance to pick a fight no matter how high your level gets, so fewer and fewer challenge you as you outlevel them without ever disappearing completely. Chase speed scales with each Pokémon’s Base Speed and temperament effort: normal Pokémon can be outrun, while truly fast or ferocious sprinters run faster than your Running Shoes and chase far harder and longer before giving up. When a wild Pokémon pounces, it turns to face you (or your follower), other bubbles clear, and a bold ! pops over the exact one engaging you; when you walk into a wild Pokémon to attack it, ! pops over your head. Skittish or heavily outleveled spawns pause briefly with …, then switch to a scared face as they flee across their terrain (speed-scaled, still catchable by running). Spraying any Repel (or using Infinite Repel) keeps overworld Pokémon spawning normally, stops every lower-level wild Pokémon from attacking you, and makes them run away instead. Calm species like Snorlax and legendaries stay unbothered unless repelled. Turning off OVERWORLD ENC. in Options disables this and restores classic Repel behavior.',
        highlights: [
          { label: 'Temperaments', value: 'Timid → Ferocious' },
          { label: 'Indicators', value: '… Think · Angry Chase · ? Search · Scared Flee · ! Engage' },
          { label: 'Speed & Tenacity', value: 'Base Speed + effort scaling' },
          { label: 'Repels', value: 'Lower-level spawns flee instead of vanishing' },
        ],
        tags: ['Overworld', 'Wild Pokémon', 'Chase', 'Flee', 'Repel'],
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
    ],
  },
  {
    id: 'redux',
    shortTitle: 'Redux',
    anchor: 'features-redux',
    kicker: 'Layer 2 · Optional Redux',
    title: 'Redux-Specific Features',
    intro:
      'The optional balance overhaul stacked on Enhanced. Requires a new save. Adds Easy / Normal / Challenge, Edge EXP caps, and a full rewrite of species, moves, wilds, trainers, and shops. The Interactive Strategy Guide covers these changes.',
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
        blurb: 'Forced Set, no bag items in trainer battles, and major boss aces sit +1 above your cap.',
        details:
          'Full-game Edge EXP caps (Unova 13→62, Johto through Red 66→95, then Lv 100) with major boss aces sitting +1 level above your cap. Trainer battles lock Set style and block battle bag items; wild catches still allow Poké Balls. AI uses balanced spreads and smart move knowledge.',
        tags: ['Set only', 'No items', 'Caps ON'],
      },
      {
        id: 'diff-challenge',
        name: 'Challenge',
        layer: 'redux',
        badge: '+1…+4 foes',
        blurb: 'Same player cap as Normal, with +1…+4 enemy bonus levels active above you and bespoke boss rosters.',
        details:
          'Shares the exact same Edge EXP cap table as Normal (Unova 13→62, Johto through Red 66→95) so native +1…+4 Challenge bonus levels stay active above your cap (boss aces reach +1…+4 above you, up to Lv 99 Red). Eighteen Unova Gym / Elite Four / Champion pairs get unique Challenge kits with full EV spreads and move-knowledge AI. Mid-run: stepping up from Easy pauses EXP on over-capped Pokémon until your next badge; dropping to Easy lifts caps immediately.',
        tags: ['Hardest', 'Bespoke bosses'],
      },
      {
        id: 'redux-types',
        name: 'Type Changes',
        layer: 'redux',
        badge: '201 species',
        blurb: 'Build teams around new type combinations.',
        details: 'The type changes cover 201 base species, or 216 entries when alternate forms are included.',
      },
      {
        id: 'redux-stats',
        name: 'Base Stat Adjustments',
        layer: 'redux',
        badge: '14 changes',
        blurb: 'Some high base stat totals come down.',
        details: 'Redux reduces the base stat totals of 14 outliers in its review of 1,073 forms.',
      },
      {
        id: 'redux-catch',
        name: 'Catch Rates',
        layer: 'redux',
        badge: 'Wild Pokémon',
        blurb: 'Catch some of the toughest species more easily.',
        details: 'Minimum catch rates help with unusually hard catches. Beldum’s catch rate rises from 3 to 45.',
      },
      {
        id: 'redux-evolutions',
        name: 'Earlier Evolutions',
        layer: 'redux',
        badge: '32 changes',
        blurb: 'Evolve late bloomers earlier in your adventure.',
        details: 'Redux adjusts 32 evolutions so you can use more fully evolved Pokémon during the story.',
      },
      {
        id: 'redux-learnsets',
        name: 'Custom Learnsets',
        layer: 'redux',
        badge: '883 learnsets',
        blurb: 'Plan moves as your Pokémon evolve.',
        details: 'Revised learnsets pair moves with abilities so evolved Pokémon can put their strengths to use.',
        guideHref: 'app-moves',
        guideLabel: 'Moves directory',
      },
      {
        id: 'redux-abilities',
        name: 'Ability Changes',
        layer: 'redux',
        badge: 'Battle',
        blurb: 'Several abilities work differently in Redux.',
        details: 'The revised battle rules for abilities such as Iron Fist and Regenerator apply only in Redux.',
      },
      {
        id: 'redux-moves',
        name: 'Move Balance',
        layer: 'redux',
        badge: '301 moves',
        blurb: 'More attacks land reliably in battle.',
        details: 'Redux raises minimum accuracy and limits key setup and stall moves to 5–10 PP.',
      },
      {
        id: 'redux-tms',
        name: 'TM Compatibility',
        layer: 'redux',
        badge: 'TM01–TM199',
        blurb: 'Teach more Pokémon moves from your TM collection.',
        details: 'Redux adds 600 compatible Pokémon and move pairings for TM01–TM95 and another 403 for TM96–TM199.',
      },
      {
        id: 'redux-egg-moves',
        name: 'Egg Moves',
        layer: 'redux',
        badge: '164 lines',
        blurb: 'Breed for moves that match revised typings.',
        details: 'Egg move lists change for 164 breedable Pokémon lines that received new types.',
      },
      {
        id: 'redux-encounters',
        name: 'Seasonal Wild Encounters',
        layer: 'redux',
        badge: '219 locations',
        blurb: 'Find every Pokémon family and hunt starters in all four seasons.',
        details:
          'Surf, fishing, dark grass, and phenomena have distinct encounter pools. The Unova Town Map reflects the new habitats, and no family relies on a 1% encounter alone.',
      },
      {
        id: 'redux-grottos',
        name: 'Hidden Grottos',
        layer: 'redux',
        badge: '20 grottos',
        blurb: 'Find Pokémon with Hidden Abilities and special loot.',
        details:
          'All 20 grottos refill every 256 steps. You can catch Pokémon with Hidden Abilities directly in the wild.',
        guideHref: 'app-grottos',
        guideLabel: 'Hidden Grottos',
      },
      {
        id: 'redux-trainers',
        name: 'Route Trainers',
        layer: 'redux',
        badge: '1,139 trainers overall',
        blurb: 'Fight shorter route battles for more prize money.',
        details: 'Active route trainers average about 2.55 Pokémon per fight. Prize money increases by 20%.',
      },
      {
        id: 'redux-bosses',
        name: 'Boss Battles',
        layer: 'redux',
        badge: '62 strategies',
        blurb: 'Face teams built around a specific battle plan.',
        details: 'Each of the 62 plans gives you a strategy to counter. Mega bosses also offer Mega Stone rewards.',
      },
      {
        id: 'redux-briefings',
        name: 'Trainer Briefings',
        layer: 'redux',
        badge: '34 briefings',
        blurb: 'Get advice before taking on major opponents.',
        details: 'Gym guides, cameo characters, and League encounters offer hints about the battles ahead.',
      },
      {
        id: 'redux-facilities',
        name: 'Battle Subway and PWT',
        layer: 'redux',
        badge: '7,136 sets',
        blurb: 'Face fewer battles decided by lucky streaks.',
        details:
          'Revised teams in both facilities drop evasion strategies, one-hit knockout moves, and repeated flinch traps.',
      },
      {
        id: 'redux-economy',
        name: 'Poké Mart Prices',
        layer: 'redux',
        badge: '24 marts',
        blurb: 'Buy Poké Balls from ₽100 and Repels for ₽10.',
        details: 'All 139 story TMs cost under ₽10,000. Heart Scales cost ₽1,000 and Ability Capsules cost ₽5,000.',
        guideHref: 'app-econ',
        guideLabel: 'PokéMarts & Shops',
      },
      {
        id: 'redux-field-items',
        name: 'Field Items',
        layer: 'redux',
        badge: '133 upgrades',
        blurb: 'Find better items while exploring.',
        details:
          'Look for new pickups in visible and hidden locations. On Route 19, for example, you’ll find three Poké Balls in place of a Potion.',
      },
      {
        id: 'redux-trades',
        name: 'In-Game Trades',
        layer: 'redux',
        badge: '35 trades',
        blurb: 'Get better-equipped Pokémon from familiar trades.',
        details:
          'The same species change hands in 11 overworld trades and 24 Xtransceiver trades. The Pokémon you receive have revised levels, natures, abilities, IVs, and held items.',
      },
      {
        id: 'guide-pwa',
        name: 'Interactive Strategy Guide',
        layer: 'redux',
        badge: 'Offline PWA',
        blurb: 'Two-volume walkthrough, 3D route atlas, 1,372 Pokédex entries, and reference appendices.',
        details:
          'Check boss teams for your difficulty and search for Pokémon, moves, TMs, trainers, and maps. Open the guide at boundless.pokebw.dev to cache it for offline use.',
        tags: ['Walkthrough', 'Pokédex', 'Atlas'],
        guideHref: 'view-guide',
        guideLabel: 'Open Walkthrough',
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
      'Presentation and hardware features from the companion native New 3DS engine. Same Enhanced/Redux game data and cartridge-compatible saves  -  sharper screens, 60 FPS field, stereoscopic 3D, and ZL fast-forward.',
    iconId: 'install',
    tone: 'violet',
    entries: [
      {
        id: 'n3ds-widescreen',
        name: 'Widescreen',
        layer: '3ds',
        badge: 'Default on',
        blurb: 'See more of the world on the 400×240 upper screen.',
        details:
          'Field scenes, battles, the title screen, and cutscenes use a wider projection without stretching the image. The touch screen fills the lower display.',
      },
      {
        id: 'n3ds-supersampling',
        name: '3D Supersampling',
        layer: '3ds',
        badge: 'Default on',
        blurb: 'Smooth jagged edges in the 3D world.',
        details:
          'The PICA200 renders scenes at higher resolution before scaling them to the display. The optional pixel_field mode uses original DS pixels in the overworld.',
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
        name: 'HD Graphics Filters',
        layer: '3ds',
        badge: 'Display',
        blurb: 'Smooth textures while keeping text sharp.',
        details:
          'The default 2D filter combines Catmull-Rom, xBRZ, and FXAA. A separate xBRZ filter smooths textures on 3D models.',
      },
      {
        id: 'n3ds-sprites',
        name: 'Sprite Style',
        layer: '3ds',
        badge: 'Options',
        blurb: 'Switch between Smooth and Crisp sprites.',
        details:
          'Choose Smooth for the default HD look or Crisp for pixel art. The change appears immediately and carries over to your next session.',
      },
      {
        id: 'n3ds-fps-counter',
        name: 'FPS Counter',
        layer: '3ds',
        badge: 'Display',
        blurb: 'Check the frame rate as you play.',
        details: 'Turn on the optional counter to show frames per second beside the Wi-Fi icon.',
      },
      {
        id: 'n3ds-stereo',
        name: 'Stereoscopic 3D',
        layer: '3ds',
        badge: '3D slider',
        blurb: 'Per-eye PICA200 rendering with depth fitting, overscan guard, and diorama-style convergence.',
        details:
          'The hardware 3D slider controls depth (flat 2D at screen depth when down). Soft reset (L+R+START+SELECT) and HOME Menu suspend/resume restore the PICA200 pipeline cleanly.',
        tags: ['Stereo 3D', 'HOME'],
      },
      {
        id: 'n3ds-800px',
        name: '800-Pixel Display Mode',
        layer: '3ds',
        badge: '2D',
        blurb: 'Use the upper screen at 800×240 in 2D.',
        details:
          'On supported hardware, enable screen_800px and lower the 3D slider to use the full horizontal resolution.',
      },
      {
        id: 'n3ds-livesync',
        name: 'C-Gear LiveSync',
        layer: '3ds',
        badge: 'New 3DS only',
        blurb:
          'Wireless progress mirror from the New 3DS CIA to this Strategy Guide  -  not available on DS / emulator builds.',
        details:
          'Toggle LiveSync from Options / Title Game Sync Settings (livesync_autostart in settings.bin). Direct LAN uses *.lan.pokebw.dev TLS so the guide talks to your 3DS on the same Wi-Fi with zero relayed game traffic; Cloud Mirror is available when LAN TLS is not. Saves stay the 1 MiB Boundless layout and remain portable with DS/emulator files.',
        tags: ['LiveSync', 'LAN', 'Cloud'],
        guideHref: 'vol-sync',
        guideLabel: 'Open LiveSync',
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
