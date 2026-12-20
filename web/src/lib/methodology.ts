// Reference snapshots from docs/vol2/VOL2_PHILOSOPHY.md §1 and
// docs/vol2/BALANCE_AUDIT.md, “Outcome of the first review”.
export const schools = [
  { name: 'Legacy Team', battles: 555, utility: 33.9, item: 50.1, setup: 13.9 },
  { name: 'Drayano', battles: 712, utility: 34.4, item: 62.5, setup: 18.5 },
  { name: 'Buffel Saft', battles: 228, utility: 40.8, item: 81.1, setup: 16.2 },
  { name: 'Tactical / Modern', battles: 645, utility: 51.2, item: 83.3, setup: 24.3 },
];

export const findings = [
  { label: 'Recruitment', count: 498 },
  { label: 'Training', count: 216 },
  { label: 'Team plans, setup and threats', count: 2 + 2 + 92 },
  { label: 'Development', count: 79 },
  { label: 'Habitat and diversity', count: 16 + 48 + 8 },
  { label: 'Money and exploration', count: 1 + 41 },
  { label: 'Preparation and independent answers', count: 6 + 31 },
];

// Match Law 17 in tools/vol2/validate_vol2.py. Keep the full trainer file out of the browser.
export const regions = [
  { name: 'Unova', trainers: 740, slots: 1927, items: 125 },
  { name: 'Johto', trainers: 251, slots: 609, items: 65 },
];

export const laws = [
  // Domain I: Progression, pacing & difficulty (Laws 1-4)
  {
    domain: 'Progression & difficulty',
    title: 'Build backward from every milestone',
    summary:
      'Give the boss a clear battle plan and signature ace first, then work backward to the preceding town, routes, encounters and trainers that prepare the player for it.',
    example:
      'Clay’s sand team starts with one turn: stopping Excadrill from sweeping in sand. Instead of inflating levels, changing the weather gives you a concrete tactical lever before Excadrill even enters.',
    check:
      'We pin all 62 major fights with trainer ID, split, cap and verified counterplay paths, and synchronize every Unova and Johto level cap across C, TypeScript and JSON (Law 1a).',
    tests: [
      'We give each checkpoint a trainer ID and a place in the story. We check every starter branch, partner, opponent and phase against the actual party.',
      'We record four levels separately (cap, suggested level, verification level and ace level) and assert C-vs-JSON parity for Unova (13 to 62), Johto Act I/III (66 to 95) and dynamic Act II scaling (72 to 80).',
    ],
  },
  {
    domain: 'Progression & difficulty',
    title: 'Keep the campaign curve on the badge ladder',
    summary:
      'Model Gen 5 scaled experience across Weak, On-Par and Strong playstyles so Unova climbs smoothly to Lv 62 and leaves 33 real postgame levels for Johto through Red at Lv 95.',
    example:
      'Skip optional trainers and you should stay behind On-Par without hitting a sudden wall. Clear every route and you should approach the cap without trivializing it.',
    check:
      'We simulate a growing mixed-growth-curve party across all 10 Unova campaign windows under both Classic and Global EXP Share, while checking Johto’s Olivine-first ordering and Act III trainer supply (Laws 2a and 2b).',
    tests: [
      'Every newly reachable Unova trainer meets or exceeds the previous Normal cap; post-badge openers rise 1 to 3 levels, and Gym trainers stay 1 to 2 levels below their Leader.',
      'Simulate Weak (mandatory fights only), On-Par (optionals plus walking wilds) and Strong (light grinding) to verify monotonic ordering, keep Johto Act III trainers at Lv 78+ and price Edge-capped Rare Candies at ₽1,200.',
    ],
  },
  {
    domain: 'Progression & difficulty',
    title: 'Separate Easy, Normal and Challenge strictly',
    summary:
      'Scale IVs, EVs, natures and battle rules strictly across Easy, Normal and Challenge on every active trainer via the compiled TR3D table.',
    example:
      'Easy keeps Level Caps off, allows Shift and Bag items and stays light on stats. Normal climbs organically and reserves 31 IV / 508 EV strictly for six Pinnacle Aces. Challenge builds competitive spreads (including 0 Speed IVs for Trick Room).',
    check:
      'Every active trainer must satisfy Easy < Normal < Challenge on effective IVs and EVs, and all 18 paired Challenge bosses must escalate strictly in items, stats and roster identity (Laws 3a to 3e).',
    tests: [
      'Compare every trainer across all three modes to verify strict monotonicity, story-modest Bianca spreads and zero non-pinnacle perfects on Normal.',
      'Enforce role-matched natures (never anti-stat) and full 508 EV competitive builds on Challenge from Split 7 onward, with at least 10 of 18 paired bosses fielding larger parties.',
    ],
  },
  {
    domain: 'Progression & difficulty',
    title: 'Give Challenge mode distinct teams',
    summary:
      'Change actual moves, held items or roster threats in Challenge mode without changing which trainer you meet on the map.',
    example:
      'Molly’s Cottonee stalls for a turn with Protect on Challenge, so we removed its Oran Berry to ensure a clean hit sticks.',
    check:
      'All 60 Challenge route variants keep the trainer’s identity while changing real moves or items. Reordering moves or bumping IVs alone fails validation.',
    tests: [
      'Read the party selection bytes across Easy, Normal and Challenge and reject occupied archive slots.',
      'Compare decoded moves and held items across records 871–930 and verify full move legality and ability synergy on both sets.',
    ],
  },

  // Domain II: Pokémon, movesets & Megas (Laws 5-8)
  {
    domain: 'Pokémon, movesets & Megas',
    title: 'Overhaul every evolution line as a cohesive kit',
    summary:
      'Re-engineer stats, 3-pillar retypings, modern abilities, moves, TMs, egg moves and evolution timing together across 1,080 species and forms. Veteran muscle memory is explicitly a non-goal.',
    example:
      'Retyping Charizard to Fire/Dragon only pays off if stats, abilities and Dragon attacks arrive together during the story rather than after the League.',
    check:
      'We trace all 532 evolution edges, all 102 stone and item evolutions, all 128 Megas and every alternate form so nothing regresses on evolution or drops legal moves (Laws 5a to 5h).',
    tests: [
      'Enforce evolution stat non-regression, type consistency, anatomy-safe family move and TM inheritance within ARM9’s 25-move cap and retyped STAB coverage.',
      'Verify all 102 stone/item evolutions learn at least 8 moves above Lv 1 with zero slower shared moves, sync all 128 Megas and non-Mega alternate forms and enforce DS textbox and glyph safety.',
    ],
  },
  {
    domain: 'Pokémon, movesets & Megas',
    title: 'Guarantee a viable kit floor and purposeful level-up moves',
    summary:
      'Eliminate dead regular-ability pairs, enforce a universal viability floor across all 570 conventional fully evolved species and audit every compiled level-up move so each slot earns its place.',
    example:
      'An earlier weaker STAB stays because it carries the early curve; a later duplicate with no distinct secondary effect, priority or ability synergy (such as Technician or Strong Jaw) leaves the level-up pool.',
    check:
      'Every non-gimmick fully evolved species meets strict BST, STAB, coverage and movepool floors, and every legal (form, ability) scenario is checked for redundant level-up filler (Laws 6a to 6d).',
    tests: [
      'Block double filler-ability pairs under 540 BST and enforce 435+ effective BST, 12+ moves, 75+ BP STAB, 65+ BP in three types and no sole Truant, Slow Start or Defeatist lock under 600 BST.',
      'Audit every compiled level-up learnset across every legal form and ability slot (including Megas and in-battle forms) and ensure every non-exempt move in the ROM has a legal learner.',
    ],
  },
  {
    domain: 'Pokémon, movesets & Megas',
    title: 'Guard signature moves and abilities with clear tiers',
    summary:
      'Keep build-defining options generous for underdogs while locking cosmic, canonical and archetype signature moves and abilities behind explicit registry tiers.',
    example:
      'Box-art cosmic attacks like Dragon Ascent or Spacial Rend stay locked to their canonical owners, while cross-hack underdog favorites are explicitly registered so accidental leaks fail validation.',
    check:
      'Automated registries govern 140 signature moves and 154 signature abilities across Sacred, Canonical and Archetype tiers with zero unauthorized leaks (Laws 7a and 7b).',
    tests: [
      'Verify zero unauthorized signature move leaks across all 1,547 compiled learnsets and 1,139 trainers, owner acquisition by Lv 52/65 and a 90%+ accuracy floor on damaging Tier 1 and Tier 2 signatures.',
      'Verify zero unauthorized signature ability leaks across all 1,547 personal entries, all 128 Mega records and all 1,139 curated trainers.',
    ],
  },
  {
    domain: 'Pokémon, movesets & Megas',
    title: 'Connect Mega bosses to reachable Mega Stone rewards',
    summary:
      'Treat Gigantamax forms as balanced +100 BST Megas, remove BP stone locks, introduce Burgh’s Mega Scizor before Route 4’s Key Stone, and pair every Mega boss with its matching stone reward.',
    example:
      'Finding Garchompite starts a timeline: when can you catch Gible, evolve it and Mega Evolve it? Checking that window ensures a story stone pays off while it matters.',
    check:
      'All 17 Mega-evolving reward bosses hold and award matching stones, and all 45 story Mega Stones have reachable evolutionary lines at or before that split (Laws 8a and 8b).',
    tests: [
      'Verify 100% Mega-Boss to Mega-Stone reward parity across all 17 reward bosses, 9 reward scripts and restored Cameo bosses.',
      'Trace every story Mega Stone back to an obtainable evolutionary line at or before that split across wild tables, Hidden Grottos, trades and gifts.',
    ],
  },

  // Domain III: Curated habitats & fair economy (Laws 9-12)
  {
    domain: 'Habitats & economy',
    title: 'Cap wild power, levels and encounter odds by split',
    summary:
      'Keep wild locations lean (15 curated species max), enforce strict split BST ceilings, keep standard odds at 5%+ and clamp wild levels to their story act.',
    example:
      'Plugging Base Boundless leaks like Split 0 Miltank (490 BST) and Split 6 Goodra (600 BST) keeps every story split strictly inside its rising BST ceiling from 410 to 555.',
    check:
      'Zero 2% to 4% twilight odds exist anywhere in the ROM, and Gen 5’s native 1% slot is reserved strictly for 16 curated ultra-rare species with 5%+ phenomenon rescue (Laws 9a to 9c).',
    tests: [
      'Enforce <= 15 species per location, split wild BST ceilings (410 to 555 across Splits 0–7) and wild level ceilings (52 story, 56 Split 8, 58 postgame/grottos, 65 Victory Road, 70 Mt. Silver).',
      'Combine duplicate slots by species and form, enforce a 5% standard floor, reject all 2% to 4% entries and restrict 1% strictly to the 16 ultra-rare base species.',
    ],
  },
  {
    domain: 'Habitats & economy',
    title: 'Match species to real biomes, climates and seasons',
    summary:
      'Keep aquatic, terrestrial, snow and volcanic species in believable habitats, make every special encounter method distinct and sync the in-game Pokédex habitat tables.',
    example:
      'On Route 6, Alolan Vulpix and Alolan Sandshrew each hold a 5% winter slot, giving winter its own discoveries while common Gym counters stay available year-round.',
    check:
      'All 881 active seasonal pools pass biome and climate rules, multi-floor dungeons never copy identical land pools, and all 20 Hidden Grottos and 27 Starters follow zero-grind pacing (Laws 10a to 10d).',
    tests: [
      'Reject fish on land, grounded mammals in Surf, birds on rods, Ice specialists in volcanic/desert zones, out-of-climate snow natives and identical multi-floor dungeon land pools.',
      'Ensure all 324 phenomenon pools carry exclusive finds, pace all 27 4-season wild Starters (0 in Splits 0–3, 1 per split in Splits 4–8) and sync all 58 Habitat List and 133 Area Map tables.',
    ],
  },
  {
    domain: 'Habitats & economy',
    title: 'Keep the full Pokédex catchable without breeding',
    summary:
      'Preserve 100% of wild families and regional forms, make every non-legendary evolving base stage directly catchable and prevent route monoculture.',
    example:
      'Multi-floor caves collapse into one logical area before counting species spread, preventing staples like Gyarados or Basculin from flooding every water route.',
    check:
      'Every non-legendary base stage (354/354) is wild-catchable without postgame breeding, governed families span at least 2 areas, no species exceeds 8 areas and 100% of pre-evolutions stay visible (Laws 11a to 11c).',
    tests: [
      'Verify 100% preservation of wild families (421/421), base forms (418/418) and non-cosmetic regional/alternate forms (55/55), plus 438/438 pre-evolution visibility in every mode.',
      'Group 212 reachable encounter tables into 109 logical areas to enforce 354/354 base-stage catchability, >= 2 areas per governed family and <= 8 areas per species.',
    ],
  },
  {
    domain: 'Habitats & economy',
    title: 'Preserve item access, lean marts and fair trades and gifts',
    summary:
      'Keep every unique item obtainable, keep standard PokéMarts lean, unlock competitive teambuilding tools before Challenge peaks and tune every trade, gift and static encounter.',
    example:
      'Castelia unlocks Nature Mints, Ability Capsules and Edge-capped Rare Candies at Split 2, and Driftveil unlocks Power Items, Vitamins and EV Berries at Split 4 before Drayden hits 508 EVs.',
    check:
      'Every named item traces to a real player source, zero placeholder or arbitrage prices survive, all 35 trades carry useful builds and scripted gifts never break evolution levels (Laws 12a to 12c).',
    tests: [
      'Trace every named item to a source, cap standard marts at 12 early / 20 late additions, verify 238 item prices and stock 140 affordable story TMs (<= ₽10,000).',
      'Verify all 35 in-game trades for dialogue parity and milestone gear, clamp level-evolving gifts strictly below evolution level and act-cap all 122 static encounters with zero Self-KO traps.',
    ],
  },

  // Domain IV: Milestones, routes & fair battles (Laws 13-19)
  {
    domain: 'Milestones, routes & fairness',
    title: 'Teach, equip, then test every major fight',
    summary:
      'Preview a boss tactic through preceding trainers or dialogue, seed at least three independent low-investment answers before the fight and keep every guide claim honest.',
    example:
      'Before Cheren, a Gym trainer’s Litleo demonstrates Work Up and Buneary previews Fake Out while the stakes are low, giving you concrete cues before entering the Gym.',
    check:
      'All 62 mandatory major fights verify preview trainers, reachable Tier 1–2 answers in every season, Gym Guide briefings and compiled Strategy Guide accuracy (Laws 13a to 13c).',
    tests: [
      'Verify preview trainers share a relevant move within 15 levels (or explicit dialogue teaches it), and assemble three distinct accessible families per season with legal moves, items and evolutions at the cap.',
      'Enforce at least two independent named areas per Unova Gym in every season, verify Johto access order and fail builds on any mismatch between guide claims and compiled ROM data.',
    ],
  },
  {
    domain: 'Milestones, routes & fairness',
    title: 'Eliminate RNG robbery without banning player tools',
    summary:
      'Strip OHKO moves, evasion spam and luck-proc items from every enemy trainer and all 7,136 Battle Subway and PWT sets without imposing Hardcore player-only bans.',
    example:
      'A resist Berry saving an ace teaches you to chip it first next attempt; a random Quick Claw proc overturns the exact same Speed calculation by pure luck.',
    check:
      'We screen all opposing trainer and battle facility sets for banned items and moves while leaving Protect, weather, setup and obtainable player finds unrestricted.',
    tests: [
      'Exclude Double Team, Minimize, Swagger, Acupressure, Metronome, OHKO moves, No Guard + DynamicPunch and Serene Grace flinch locks from opposing rosters.',
      'Exclude BrightPowder, Lax Incense, Quick Claw, King’s Rock and Razor Fang across all trainers and all 6 Battle Subway and World Tournament archives.',
    ],
  },
  {
    domain: 'Milestones, routes & fairness',
    title: 'Win through survival, coverage and legal early power',
    summary:
      'Create challenge with survival items, coverage and coherent sets instead of stat inflation, ban contradictory combos and enforce strict early-game move legality and power ceilings.',
    example:
      'Light Clay on a Pokémon with no screens, or Focus Sash on Sturdy Garganacl, wastes a slot. Similarly, Lv 5 opening duels stay mirror-symmetric at 40 BP max.',
    check:
      'Every trainer and facility slot passes combat hygiene, ability/item synergy checks and stepped early-game BP and learn-level ceilings through Lv 24 (Laws 15a to 15c).',
    tests: [
      'Reject duplicate moves, unavailable ability slots and contradictory pairs (Sturdy + Focus Sash, Levitate + Air Balloon, No Guard + Wide Lens, unused Light Clay) across trainers and all 7,136 facility sets.',
      'Enforce mirror-symmetric Lv 5 opening duels (BP <= 40), natural level-up moves on early routes (stepped ceilings 45 to 85 BP) and early boss BP ceilings (65/75, 75/80, 85/95 across Splits 0–2).',
    ],
  },
  {
    domain: 'Milestones, routes & fairness',
    title: 'Save the climax for the signature ace',
    summary:
      'Keep each iconic boss’s canonical ace in the final slot with an active +1 level edge above the player cap, a BST spotlight and one fair anti-counter twist.',
    example:
      'Cheren’s Normal team runs Patrat (11), Stufful (12) and Lillipup (14) under a player cap of 13, ensuring the final-Pokémon theme lands on a genuine climax.',
    check: 'We verify final-slot placement, level hierarchy and cap alignment across Unova and Johto milestone teams.',
    tests: [
      'Give signature aces a +1 level edge above the cap, a 15–30 BST spotlight and last-slot placement aligned with BW2’s final-Pokémon music.',
      'Verify every Unova Gym ace is at least tied for highest level on the team while earlier teammates stay within support caps.',
    ],
  },
  {
    domain: 'Milestones, routes & fairness',
    title: 'Keep regular routes brisk and in-character',
    summary:
      'Average 2.2 to 2.8 Pokémon per regular route trainer, cap held items at 15% of slots, ban 6-mon route grinds and express trainer-class micro-themes.',
    example:
      'Route 6 has eight mapped trainers with 16 Pokémon total and zero held items, keeping exploration snappy between real boss exams.',
    check:
      'We verify Unova (740 trainers) and Johto (251 trainers) independently so neither region hides route bloat behind the global average.',
    tests: [
      'Keep active regular trainers between 2.2 and 2.8 average Pokémon, <= 15% held items and zero 6-Pokémon teams independently in Unova and Johto.',
      'Require valid region tags on every active route trainer and audit stretches between heals for fatiguing status or recovery clusters.',
    ],
  },
  {
    domain: 'Milestones, routes & fairness',
    title: 'Hold route checkpoints, tactics and consecutive fights to budget',
    summary:
      'Give route checkpoints clear lessons and fair prizes, verify Challenge route tactics by slot and budget back-to-back fights so detours never ambush depleted teams.',
    example:
      'On Route 47, Altaria sets Tailwind for Steelix; because Vol. II Altaria is Fairy/Dragon, Steelix uses High Horsepower instead of Earthquake so the plan stays intact.',
    check:
      'We audit all 60 marked Challenge route teams, cap minibosses at 2 per split and 2 tough teams per area, and carry HP across consecutive scripted battles (Laws 18a to 18c).',
    tests: [
      'Verify every checkpoint’s tactic, party order, <= 3 opening Pokémon, equal starter-branch prizes and reviewed Challenge tactics across 50–90 visible specialists with zero repeated central tactics per window.',
      'Separate optional detours from mandatory milestones, count Johto by destination and flag consecutive paired fights that wipe over two thirds of samples after healing.',
    ],
  },
  {
    domain: 'Milestones, routes & fairness',
    title: 'Show the prize and teach multi-battle formats cleanly',
    summary:
      'Document every tough trainer’s tactic, responses and victory prize in the guide before the fight, and introduce Doubles, Triples and Rotation with teams built for extra positions.',
    example:
      'The Route 4 twins teach coordinated targeting in Doubles and award a Pecha Berry you can save for Roxie, separately from Cleffa’s held Oran Berry.',
    check:
      'We match every marked trainer to its overworld map, read header prizes separately from held items and verify compiled battle formats against team size (Laws 19a and 19b).',
    tests: [
      'Match every tough trainer to an overworld map and chapter, preserve inherited prizes and read trainer-header victory rewards separately from held items.',
      'Read battle formats from compiled trainer headers, count ready partners and preserve original map triggers.',
    ],
  },

  // Domain V: Encounter odds, simulation & AI proof (Laws 20-23)
  {
    domain: 'Odds, simulation & AI proof',
    title: 'Guarantee independent early encounters and backup sources',
    summary:
      'Count one ordinary grass encounter per named location in every season, guarantee enough distinct early areas and verify at least two independent sources against every miniboss lead.',
    example:
      'Both Virbank Complex yards share one named location under Nuzlocke rules, and adding Budew in Pledge Grove gave players a second independent area before Lt. Surge.',
    check:
      'We require at least 4 named grass areas before Cheren, 5 before Roxie and 8 before Burgh in every season, plus >= 2 independent named sources per miniboss lead (Laws 20a and 20b).',
    tests: [
      'Count each named area once (merging multi-floor caves), verify seasonal grass access at or below cap and exclude unverified gifts, Eggs or fishing from baseline counts.',
      'Group verified direct-damage answers by named area per season and report how many backup sources remain after losing any single location.',
    ],
  },
  {
    domain: 'Odds, simulation & AI proof',
    title: 'Verify campaign-wide counter reliability across seasons',
    summary:
      'Carry first-encounter rolls forward across Gyms, enforce exact full and post-loss probability floors in every season and verify unfamiliar battle mechanics in Battle Lab.',
    example:
      'Even if you lose Virbank Complex before Roxie, Floccesy Ranch Psyduck and Route 20 Lechonk still hold a 26.9% ordinary-grass floor alongside guaranteed gifts and trades.',
    check:
      'Every Unova Gym enforces both a full-access probability floor and an after-worst-loss floor per season in progression_policy.json.',
    tests: [
      'Compute exact seasonal first-encounter probabilities using slot weights and equally likely regular ability slots, failing the build if any Gym drops below its full or post-loss floor.',
      'Keep first-encounter odds separate from battle simulations and verify unfamiliar ability or move interactions in Battle Lab before relying on them.',
    ],
  },
  {
    domain: 'Odds, simulation & AI proof',
    title: 'Stress-test the opening stretch before changing teams',
    summary:
      'Compare matched first-catch draws across all three starters and difficulties before shipping opening balance tweaks, flagging abnormal wipes or starter gaps.',
    example:
      'Moving Wooloo’s Double Kick to Lv 13 and Purrloin’s Snarl to Lv 11 cut modeled Challenge wipes from 1,759 to 1,680 across 3,000 matched runs while lifting Normal deathless clears to 2,464.',
    check:
      'We replay 30,000 opening runs plus 96 matched draws per Challenge route variant, tracking worst-quartile losses and treating outputs as stress tests rather than player win rates.',
    tests: [
      'Use each starter’s actual Shauna branch, enforce a 10-point starter gap ceiling and flag wipes above two thirds, swings over 12.5 percentage points or abnormal knockout drops.',
      'Model multi-hit counts, entry-turn rules (First Impression), abilities (Skill Link, Sturdy, Friend Guard) and held-item or berry consumption accurately.',
    ],
  },
  {
    domain: 'Odds, simulation & AI proof',
    title: 'Design every set around what the battle AI actually plays',
    summary:
      'Build Singles pivots, setup and items and Doubles ally combos around real Boundless AI scoring, rejecting unusable partner moves and unsafe spread attacks.',
    example:
      'Helping Hand wastes a turn in Singles, and Earthquake on Steelix would hit Fairy/Dragon Altaria in Doubles, so every set is checked against battle format and AI flags.',
    check:
      'We validate both tactical AI scoring cases and compiled Doubles AI flags, partner-move legality and ally spread-move safety (Laws 23a and 23b).',
    tests: [
      'Test AI move scoring under single-variable changes (immunities, weather, reserve health, Fake Out re-entry, hazard layers) across Singles and Doubles.',
      'Reject partner-only moves in Singles, verify Doubles AI flags on Doubles teams and confirm partner effects like Friend Guard in Battle Lab.',
    ],
  },
];

export const projectGoals = [
  {
    icon: 'icon-[lucide--dna]',
    title: 'Min-maxed Gen 5 full sandbox',
    body: 'Curate every Pokémon, move and habitat across Gens 1–9 for real tactical depth, even when diverging from canon with retypes, new abilities and sharper stat shapes.',
  },
  {
    icon: 'icon-[lucide--swords]',
    title: 'Milestones worth solving',
    body: 'Center the entire game around 62 distinct boss exams. Preceding routes teach the mechanic in miniature, and every fight stays challenging without RNG robbery or route slogs.',
  },
  {
    icon: 'icon-[lucide--shield-check]',
    title: 'Codified game design at scale',
    body: 'Replace guesswork with 23 executable laws, 14 AI laws and 30,000-run simulations so every Pokémon is catchable, every item is reachable and every boss has verified answers.',
  },
  {
    icon: 'icon-[lucide--book-open]',
    title: 'An integrated, ROM-compiled guide',
    body: 'Compile stats, effective Speed, cap-legal boss counters and encounter odds straight from the patched ROM, backed by build-time honesty gates so the guide can never drift.',
  },
  {
    icon: 'icon-[lucide--layers]',
    title: 'One 16-badge arc, three real modes',
    body: 'Easy (Classic Rules), Normal and Challenge scale teams, EVs and AI knowledge across Unova and dynamically scaled Act II Johto, switchable anytime and Nuzlocke-ready.',
  },
] as const;

export const nonGoals = [
  [
    'Not vanilla muscle memory',
    'Types, abilities and learnsets change whenever it makes a Pokémon more fun and cohesive.',
  ],
  [
    'Not Kaizo route exhaustion',
    'Regular route trainers average 2.55 Pokémon with under 15% held items, with no 6-mon route grinds.',
  ],
  [
    'Not 600-BST power creep',
    'Underdogs rise into a 500–559 sweet spot while the 600+ ceiling stays flat and split caps stay tight.',
  ],
] as const;

export const pipelineStages = [
  {
    step: '01',
    title: 'Empirical study',
    detail: '21 hacks · 15,576 trainers',
  },
  {
    step: '02',
    title: 'Codified laws',
    detail: '23 Vol. II + 14 AI laws',
  },
  {
    step: '03',
    title: 'Compiled ROM',
    detail: '29 NARCs · 1,080 forms',
  },
  {
    step: '04',
    title: 'Sim & AI audits',
    detail: '30k runs · 50+ rounds',
  },
  {
    step: '05',
    title: '1:1 Strategy Guide',
    detail: 'Cap & honesty gates',
  },
] as const;

export const aiMatrix = [
  {
    capability: 'Move knowledge',
    easy: 'Revealed player moves only',
    normal: 'Revealed + visible STAB threats',
    challenge: 'Full active player moveset',
  },
  {
    capability: 'Survival items (61 Sash · 69 Sturdy)',
    easy: 'Aware of intact survival & hazards',
    normal: 'Aware of intact survival & hazards',
    challenge: 'Full survival + priority & residual checks',
  },
  {
    capability: 'Safe setup & pivoting',
    easy: 'Respects Unaware, immunities & live reserves',
    normal: 'Weighs KO risk before boosting or pivoting',
    challenge: 'Optimizes setup windows, pivots & Trick Room',
  },
  {
    capability: 'Doubles coordination',
    easy: 'Avoids friendly-fire spread KOs',
    normal: 'Avoids friendly fire & respects partner abilities',
    challenge: 'Coordinates partner synergy & spread safety',
  },
  {
    capability: 'Input reading (cheating)',
    easy: 'Never',
    normal: 'Never',
    challenge: 'Never',
  },
] as const;

export const guideHonestyChecks = [
  [
    'Zero over-cap evolutions',
    'A build-time check (validate_strategy_card_caps) rejects any boss strategy card that recommends an evolution unavailable at that Gym’s level cap.',
  ],
  [
    'Compiled straight from the ROM',
    'Every Pokédex stat, learnset, effective Speed, item price, trainer team and encounter slot is extracted directly from the compiled Vol. II NARCs.',
  ],
  [
    'Damage calculator synced to OV 167',
    'The interactive battle workbench mirrors Vol. II’s exact custom ability rules and move edits so your in-browser calc matches what happens on hardware.',
  ],
] as const;

// The roster entries deliberately omit levels. Challenge applies an additional offset in battle.
export const cheren = [
  {
    mode: 'Normal',
    id: 156,
    takeaway:
      'Patrat can open with Work Up, and Stufful can pick off a weakened teammate with Mach Punch. Finish Stufful with someone who can pressure Lillipup right away. Give it a free turn and it can boost with Work Up, then heal with its Oran Berry.',
  },
  {
    mode: 'Challenge',
    id: 764,
    takeaway:
      'Patrat still has Work Up, but now Aipom’s Fake Out can chip away at your team before Stufful arrives. Finish Stufful with someone who can survive Lillipup’s Retaliate. It hits twice as hard on the turn after a teammate faints.',
  },
] as const;

export const researchNotes: [string, string, string][] = [
  [
    'What counts as one battle?',
    'We marked major fights such as Gym Leaders, rivals and League opponents as milestones. A trainer record describes one team. A rematch or a separate difficulty team can give the same character another record. The study contains 47,204 Pokémon in 15,576 trainer records. Neither number counts playthroughs.',
    'For the chart we selected projects in four comparison groups and kept milestone teams with at least three Pokémon. That left 2,140 of the 3,213 milestone records. A two-Pokémon rival battle might teach a great lesson, but it has no middle slot between the opener and the finisher.',
  ],
  [
    'How did we turn a moveset into a percentage?',
    'Take two opening Pokémon. The first knows Reflect and U-turn. The second knows four ordinary attacks. Reflect protects the team and U-turn lets its user switch out. Both appear on our list of useful opening moves, so the first Pokémon qualifies once. The second contributes zero. One of two leads qualifies, or 50%.',
    'We repeated that count within each group. A game with more qualifying teams contributes more battles. For example, 51.2% for Tactical / Modern and 33.9% for Legacy differ by 17.3 percentage points. That gap describes the teams we sampled. It says nothing about which game players enjoyed more.',
  ],
  [
    'How did we compare games from different generations?',
    'We kept the source game alongside each record. A move’s power or a species’ typing can change between generations. To identify a deliberate edit we compared each entry with its own starting game. The study recorded 8,411 species differences and 6,000 move differences.',
    'For access we linked 2,299 evolution steps to the ways a Pokémon learns moves. A damage calculator can show that an attack works. To recommend it, we also need to know where the tutor stands, what the lesson costs and whether you can get there yet. An unknown source leaves that question open.',
  ],
  [
    'Which ideas made it into Vol. II?',
    'From the Legacy games we took the rhythm of short routes and Gyms built around one idea. Drayano’s teams showed how much a small level edge or a Berry can do for a signature Pokémon. Buffel Saft’s teams gave us examples of leads that change the conditions for everyone who follows.',
    'Consider a rain team. One Pokémon spends its turn starting rain. Another uses the weather to attack. You can interrupt the first, replace the weather or defend until it ends. We liked how one visible change gave several different teams a reason to play differently.',
  ],
];

export const fieldNotes: [string, string, string][] = [
  [
    'Roxie · Why the ability matters',
    'Toxic Spikes poison susceptible Pokémon as they switch in. Venoshock then hits poisoned targets twice as hard. A grounded Poison type removes the spikes when it enters, so Koffing looks like an obvious answer.',
    'Check its ability first. Levitate keeps Koffing above the spikes, leaving them in place for the next teammate. Neutralizing Gas lets Koffing touch the ground and clear them. A hidden Ability Capsule in Virbank Complex can switch between its regular abilities.',
  ],
  [
    'Burgh · Why a super-effective hit can fall short',
    'On Challenge, Ribombee holds a Focus Sash. If it starts at full health, one otherwise lethal hit leaves it at 1 HP. That can be enough time to lay Sticky Web, which slows grounded teammates as they enter.',
    'Roggenrola’s Rock Blast can hit again in the same turn. Fletchinder can ignore the web by flying over it. Drilbur can remove it with Rapid Spin. One plan tries to prevent the hazard, one lives with it and one cleans it up. They have different failure points.',
  ],
  [
    'Elesa · What happens when you stop a switch?',
    'Volt Switch deals damage and lets Elesa bring in a teammate. If it hits a Ground type for no damage, the switch fails too. The payoff for a good prediction is knowing which opponent you will face next turn.',
    'Gligar can block the attack and then use U-turn to bring in a teammate of your choice. Lilligant takes a different approach. It resists Electric attacks and can use Quiver Dance to raise its special defenses, but it still lets Elesa switch.',
  ],
  [
    'Johto · How do you balance a Gym you can visit first or last?',
    'After Morty, the cap depends on how many of the next five badges you hold. On Normal, the cap goes from 72 to 74, 76, 78 and 80 as you earn those badges. A team that works for Clair at 80 might be impossible to assemble at 72.',
    'We test the cap at every position in all 120 permutations. The travel budget follows the ten orders that preserve the sequence on each side of Johto. We check each Gym at its earliest visit so an optional reward from the other side cannot be essential.',
  ],
  [
    'The wallet test · Can you afford to start over?',
    'A shop can sell the right item far too early for you to afford it. Before Roxie the audit models ₽1,841. Even an item priced below the general ₽10,000 limit can fail that check. We charge two balls per new catch and carry purchases forward so the same money cannot be spent twice.',
    'We also tested a separate recovery scenario at 26 late milestones in each season. Could you raise three replacements with balls, equipment and Rare Candies if no trainer experience remained? Each scenario starts independently. Passing one does not mean you can lose three teammates before every fight.',
  ],
];

export const reviewNotes: [string, string, string][] = [
  [
    'How could a reasonable suggestion fail?',
    'Imagine a reviewer suggests Magnemite for Roxie because Steel types usually avoid poison. That is a useful lead. Salandit can still poison Magnemite with Corrosion and Toxic. Flame Charge also threatens it directly. We narrow the recommendation to the job it can do safely.',
    'Next we check the source, the ability, the level and the moves available that early. Then we try removing the recruit altogether. If every alternative lives in the same grass, a single unlucky first encounter can defeat the entire plan.',
  ],
  [
    'How do we catch a mistake in the checker?',
    'A clean report can mean the game passed or the test stopped looking. We deliberately give Roselia a fictional attack in a test copy. The checker has to flag it. We also bring Garchomp’s deadline forward to a point where the evolution is unavailable.',
    'These are regression tests. Once we fix a problem, we keep a small example that would bring it back. An error that slips past the test tells us to repair the check before trusting its result.',
  ],
  [
    'What does a clean report actually tell us?',
    'The audit covers 864 combinations of encounter method and season, 5,136 species and form entries, and 82 battle variants and phases. One milestone can include more than one fight. A warning can repeat across seasons, so 1,040 findings never meant 1,040 different bugs.',
    'We can verify that a move exists, a shop is open and a Pokémon can learn the move by the deadline. We cannot infer that you noticed the shop, survived the switch or enjoyed the rematch. A useful playtest report gives us the mode, season, team and turn where the plan broke.',
  ],
];

export const forecast = [
  ['Easy', 'Only moves you have already shown. A surprise Ice Beam stays a surprise until you use it.'],
  [
    'Normal',
    'Revealed moves plus moves that match your Pokémon’s type. Ice Beam on a Water-only Pokémon stays hidden until you show it.',
  ],
  [
    'Challenge',
    'All moves in your current set. An opponent can weigh Ice Beam before you reveal it, even on a Water-only Pokémon.',
  ],
];

export const answerCounts = [
  { answers: 3, battles: 39 },
  { answers: 4, battles: 19 },
  { answers: 5, battles: 1 },
  { answers: 6, battles: 3 },
];

export const virbankYards = [
  { name: 'Outer yard', chance: 65 },
  { name: 'Inner yard', chance: 60 },
] as const;

export const roxieAreas = [
  { name: 'Virbank Complex', chance: virbankYards[0].chance, options: 'Magnemite · Koffing · Growlithe · Timburr' },
  { name: 'Floccesy Ranch', chance: 15, options: 'Psyduck' },
  { name: 'Route 20', chance: 14, options: 'Lechonk' },
] as const;

export function firstEncounterChance(odds: number[]) {
  const miss = odds.reduce((product, chance) => product * (1 - chance / 100), 1);
  return Math.round((1 - miss) * 10_000) / 100;
}

export const guideCopy = {
  primer:
    'A milestone is a fight we build toward. The stretch before it is where you learn the trick and find tools to deal with it. An answer can be as small as buying one safe turn for a teammate.',
  vocabulary: 'A lead can slow a foe with a utility move. An ace can use a setup move to power up its next attack.',
  research: 'How we counted the teams',
  roster: 'Same Gym, different decisions',
  preview:
    'The Gym trainers give you a preview. Litleo can use Work Up, then attack with Ember or Tackle. Buneary can open with Fake Out. Compare the two versions of Cheren below to see which lessons carry over.',
  odds: 'Six suggestions, three places to look',
  story:
    'Roxie uses Toxic Spikes to set up Venoshock. Four of our six suggested Pokémon share one encounter at Virbank Complex. You may already have caught Psyduck at Floccesy Ranch or Lechonk on Route 20.',
  prompt: 'Select the areas where you still have a first encounter. Turn off Virbank Complex to try the toughest loss.',
  chance: 'Chance of meeting at least one recommended Pokémon',
  all: 'These odds count the species you encounter before checking its ability. For example, Koffing needs Neutralizing Gas to clear Toxic Spikes.',
  two: 'Multiply the chances of missing at each remaining location, then subtract that result from 100%. Each location gives you one independent roll.',
  one: 'With one area left, only that area’s odds count. Several eligible species in the same grass still share one encounter.',
  none: 'All three encounters are spent. Check your party and boxes for a catch that can help against Roxie.',
  limit:
    'This estimate assumes independent first rolls in ordinary grass. It leaves out failed catches, duplicate rerolls, gifts and earlier losses. It cannot predict your chance of beating Roxie.',
  cases: 'How the same test changes from Gym to Gym',
  coverage: 'How many answers did we find?',
  distribution: 'Each bar counts milestones with that many suggested builds. Some Pokémon appear in several fights.',
  unit: 'answers',
  meaning:
    'We wrote down 216 builds for 62 milestones. A build includes a Pokémon, a place to get it and moves it can use in time. Three entries on paper still need to work together without competing for the same limited item.',
  mode: 'What can a trainer predict?',
  distinction:
    'The models we consulted during development have no role in your battle. The game uses its own rules to rank attacks and switches. Here is what those rules can consider when estimating a threat.',
  prediction:
    'All three modes ignore moves with no uses left. The opponent cannot read the button you just pressed. Showing Ice Beam can change which teammate it considers safe to switch in next turn.',
  speed: 'Why a Speed boost can save a whole turn',
  slow: 'Turn one · 100 against 120',
  first: 'The faster opponent hits first. Aqua Step lands and raises its user’s Speed by half.',
  fast: 'Turn two · 150 against 120',
  second: 'Now the Aqua Step user moves first. If it can finish the fight, it takes only one hit across both turns.',
  priority:
    'Try the same forecast against Ice Shard. Its priority lets it move ahead of a regular attack even at 120 Speed. The faster Pokémon may still take a second hit.',
  review: 'Inside a review pass',
  example: 'In battle',
  check: 'What we checked',
  links: ['Milestone plans', 'Cheren’s teams', 'Battle AI', 'Evolution timing', 'Preparation checks', 'Audit code'],
};
