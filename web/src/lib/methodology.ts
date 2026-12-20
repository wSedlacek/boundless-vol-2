// Historical snapshots from docs/nds/REDUX_PHILOSOPHY.md §1 and
// research/notes/legacy/BALANCE_AUDIT.md, “Outcome of the first review”.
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

// Match Law 11 in tools/validate_redux.py. Keep the full trainer file out of the browser.
export const regions = [
  { name: 'Unova', trainers: 740, slots: 1927, items: 125 },
  { name: 'Johto', trainers: 251, slots: 609, items: 65 },
];

export const laws = [
  {
    tests: [
      'We give each checkpoint a trainer ID and a place in the story. We check every starter branch, partner, opponent and phase against the actual party. A doubles plan has to work with the partner who turns up.',
      'We record four levels separately. The cap limits what you can bring. The suggested level tells you when to try. The verification level is where we check your moves and evolution. The ace’s level belongs to the opponent.',
    ],
    title: 'Start with the milestone',
    summary:
      'Give the boss a plan and an ace. Work backward to the last town, the routes and the trainers who can introduce that plan.',
    example:
      'Clay’s sand team is a good place to start. Suppose Excadrill gets the first move and knocks out your fastest attacker. Raising everyone’s level would make the rematch longer. Changing the weather gives you a decision to make before Excadrill even appears.',
    check:
      'We traced Rain Dance back to Palpitoad and checked for a second route through the fight. Azumarill can use Aqua Jet to move first. Roselia can save its Grass attack for Seismitoad. Each has a different reason to be on the team.',
  },
  {
    tests: [
      'A preview trainer must share a relevant move within 15 levels of the lesson’s target, or the script must teach the lesson through Diantha’s dialogue. We check the order of those events.',
      'For each season, assemble three different families from the two most accessible tiers. Check all four moves, the ability, the item and the evolution at the proposed level. The free Move Reminder on SELECT can recover an earlier move. It cannot teach a future one.',
      'For Gyms, keep at least two independent named areas in every season. If there are fewer than three areas or the first-encounter chance falls below 15%, the guide needs a tip.',
    ],
    title: 'Teach, equip, test',
    summary:
      'Show a tactic, offer at least three ways to answer it, then put it to work in the major fight. Check the answers against what you can reach before entering.',
    example:
      'Before Cheren, a Gym trainer’s Litleo knows Work Up. Its Ember and Tackle show why raising both attacking stats matters. Another trainer’s Buneary has Fake Out. Those two clues come from different battles.',
    check:
      'We compare the preview trainer’s actual moves with the upcoming fight and check when you meet them. That catches a lesson placed on the wrong side of a badge. A trainer can still faint before using the move, so the team sheet alone cannot tell us who saw the clue.',
  },
  {
    tests: [
      'The opposing move list excludes Double Team, Minimize, Acupressure, Sheer Cold, Fissure, Horn Drill and Guillotine.',
      'The item check covers BrightPowder, Lax Incense, Quick Claw, King’s Rock and Razor Fang. We include Battle Subway and World Tournament sets so a banned combination cannot slip back in through a facility.',
    ],
    title: 'Keep losses understandable',
    summary:
      'Keep one-hit knockout moves, evasion tricks and luck-based items such as Quick Claw off opposing teams, including facility sets. You can still use your own finds.',
    example:
      'After a loss, what could you do differently? If a Berry saved the ace, you could trigger it with a weaker hit next time. A surprise Quick Claw activation can overturn the same careful Speed calculation on a different attempt.',
    check:
      'We screen opposing sets for one-hit knockout moves, evasion boosts and items that decide turn order by chance. Ordinary accuracy, damage rolls and critical hits remain part of battle. Leave room in your plan for a miss.',
  },
  {
    tests: [
      'For all three versions of Hugh’s opening fight, check natural moves at level 5 and a power ceiling of 40. Ordinary route trainers through level 15 can only use moves already learned by leveling. At levels 16–23 the allowance is two levels ahead. When a weaker attack of the right category exists, the power ceilings are 45, 55, 65, 70 and 85 through levels 5, 8, 12, 16 and 24 respectively.',
      'In the first three stretches, boss attack limits are 65, 75 and 85 on Normal and 75, 80 and 95 on Challenge. Naturally learned moves have five points of leeway. Check TM compatibility and egg moves separately. Other level moves may come at most six levels early.',
      'Reject duplicate moves, unavailable ability slots and equipment the set cannot use. Count repeated boosts across the party too. Even a legal Dragon Dance set becomes predictable if more than two teammates run it.',
    ],
    title: 'Give every slot a job',
    summary:
      'A resist Berry can buy one turn to strike back. Check that moves, abilities and items work together. Light Clay needs a screen to extend.',
    example:
      'Imagine a support Pokémon holding Light Clay with four attacks. Even if every move is legal, the item will never extend a screen. We look for a move like Reflect or Light Screen on that same Pokémon.',
    check:
      'A second check asks whether the plan can survive losing a teammate. Hex deals extra damage to a target with a status condition. Giving Ghetsis a second way to inflict status kept that plan alive if you knocked out his first setter.',
  },
  {
    tests: [
      'We aim to give the ace a one-level lead, a 15–30 point advantage in total base stats and one way to surprise its obvious counter. For Unova Gym teams we check that the last slot is at least tied for the highest level and stays within the allowed limit.',
      'Check the party in battle order. Then ask what the earlier members do for the finisher. A clean level check alone says little about whether you had a chance to break that plan.',
    ],
    title: 'Save the spotlight for the ace',
    summary:
      'Keep the signature Pokémon in the final slot and give it an active +1 level edge above the player cap. Clay should still be the fight where you remember Excadrill.',
    example:
      'Look at Cheren’s Normal team. Patrat, Stufful and Lillipup are levels 11, 12 and 14 under a player cap of 13. Lillipup gets an active +1 Ace bonus and an Oran Berry so you cannot outlevel the climax.',
    check:
      'The last slot tells us how the team was written. A switch or an early knockout can change when you actually face the ace. Save a healthy answer if you still see its portrait in reserve.',
  },
  {
    tests: [
      'Compare the 18 paired battles across modes. Burgh shows off Mega Scizor before the Route 4 Key Stone unlock. From Elesa onward you can bring a Mega of your own. For each Mega, match the species to its stone and check the item actually held in battle.',
      'Follow the victory script to the reward, read the dialogue and trace the matching family back to a source available by then. A stone with no reachable holder leaves the player waiting for the payoff.',
    ],
    title: 'Let players earn Mega power',
    summary:
      'Connect a boss’s Mega Evolution to the stone reward. Check when the stone becomes available so the reward still means something.',
    example:
      'Finding a Mega Stone starts a timeline. When can you catch the family? When can it evolve? When can you use Mega Evolution? The last requirement you meet determines the first battle where that stone can help.',
    check:
      'Garchompite makes the gap easy to see. Gabite can learn Dragon Claw while you wait for level 48. We check that middle stretch separately. Otherwise a reward for the future can cost you a useful team slot today.',
  },
  {
    tests: [
      'Give the AI a battle state with a known good choice and compare how it scores legal moves. Change one fact at a time, such as a target’s immunity, the weather or a reserve’s health.',
      'Check whether a second setup turn risks a knockout, whether switching preserves an answer and whether an attack also hits an ally. Run the tactical tests again when a move or ability changes. Human play still tells us whether the decision was readable.',
    ],
    title: 'Build for the battle AI',
    summary:
      'Check what the opponent can actually do with a set. A pivot needs a teammate to switch to. In Doubles, pair Discharge with an ally that can safely take it.',
    example:
      'U-turn can bring a teammate in safely while dealing damage. If its user is the last Pokémon standing, you get the damage and lose the switch. That changes what the move is worth in the final turns.',
    check:
      'We also check temporary conditions. Fake Out works again when its user comes back in. A fourth layer of Spikes wastes a turn. The opponent scores those situations differently, and a score still leaves room for more than one choice.',
  },
  {
    tests: [
      'We cap a wild location at 15 curated species. Across the first eight Unova stretches, the maximum sum of a wild Pokémon’s six base stats rises through 410, 425, 460, 490, 505, 520, 540 and 555. Level checks also account for late fishing access and the two Victory Roads.',
      'Combine duplicate slots by species and form. Standard encounters start at 5%. A curated 1% find needs another way to obtain it. Rates from 2% through 4% fail. Count named areas once even if a cave has several floors. Governed families need two areas unless exempt, and each species can appear in at most eight.',
      'Compare the original wild families, forms and base stages with the edited game. Check that you can catch the youngest stages without breeding and find every Hidden Grotto species and form outside the 20 grottos. Check trades, gifts, field moves and seasonal access too.',
      'All 27 starters need a source in every season. Ordinary wild starter families stay out of stretches 0–3. Stretches 4–8 admit at most one per stretch. Gifts follow their own schedule.',
      'Trace every evolution, including regional forms. A stat cannot shrink on evolution. Check deliberate type changes, inherited attacks and TMs, stone evolutions, alternate forms and Mega forms. The engine can hold 25 level-up entries. Check signature moves and abilities against their permitted owners.',
      'For conventional fully evolved Pokémon, check the 435 effective base-stat floor, 12 distinct moves, a matching-type attack of at least 75 power and attacks of at least 65 power in three types. We account for boosts such as Huge Power when calculating effective stats. Below 600 base stats, a fully evolved Pokémon cannot be stuck with only Truant, Slow Start or Defeatist. Special mechanics and documented exceptions get individual treatment.',
    ],
    title: 'Give each habitat an identity',
    summary:
      'Limit early wild power and crowded encounter tables. Check seasons, forms and catch odds. A rare discovery can be exciting until it becomes the only way forward.',
    example:
      'A species can be common in spring and absent in winter. We check the form, season, encounter method and level together. Surfing to a second location only helps if you already have permission to Surf.',
    check:
      'On Route 6, Alolan Vulpix and Alolan Sandshrew each have a 5% winter slot. Keeping both gives winter its own discoveries. For a rare recruit we also look for a practical alternative before any battle that depends on it.',
  },
  {
    tests: [
      'Trace every named item to a real source, including held items, pickups, gifts and shops. A missing source needs a documented reason. When access returns, a leftover exception fails the check.',
      'Check the first five ordinary marts against a limit of 12 additions each and the last against 20. Then ask when the item first helps. A low price in the next city cannot rescue a plan for this Gym.',
    ],
    title: 'Protect access to items',
    summary:
      'Preserve unique finds and keep everyday shops easy to browse. Price a solution against money you could earn before the fight, excluding the prize for winning it.',
    example:
      'A price tag only makes sense alongside your wallet. We count the cheapest valid pair of Alder’s pupils for the opening budget. Together they contribute ₽360. Counting every possible opponent would give you money you could never earn on one trip.',
    check:
      'Then we check quantities. Three teammates can hold the three free Pecha Berries from Lt. Surge before Roxie. A single Berry listed in three suggested builds would leave two teammates unprotected.',
  },
  {
    tests: [
      'Read the final types, stats, abilities and training rewards for each stage. Compare physical and special attacks with the stats that power them. Check level moves, machines and egg moves together so a family can still use its intended strategy after evolving.',
      'When a move changes, follow it to the other species that learn it. Check the in-game description against the effect and measure the text using the DS font so the explanation fits the box.',
    ],
    title: 'Balance the whole evolution line',
    summary:
      'Look at stats, types, abilities, moves and evolution timing together. A useful attack during the middle stage can do more for a late bloomer than extra power at its final evolution.',
    example:
      'A new type changes which attacks a Pokémon resists, which hits it fears and which of its own moves get a damage bonus. We check all three. A new typing feels empty if the first useful matching attack arrives after the League.',
    check:
      'We follow level-up moves and machine compatibility through evolution. Stone evolutions get extra attention because an early evolution can close a learning window. A player who evolves a favorite right away should still have a workable set.',
  },
  {
    tests: [
      'Count active regular trainers by region and across the game, excluding unused records. The average team must stay between 2.2 and 2.8 members. At most 15% of slots may carry items. No regular trainer gets six members. Check that the team still fits the trainer’s profession. Challenge can change levels and training here, while expanded rosters belong to the 18 paired boss fights.',
      'Map the teams back to the walk between heals. Look for repeated sleep, setup or recovery on neighboring trainers. A region can hit its averages and still have one exhausting road.',
    ],
    title: 'Keep the journey brisk',
    summary:
      'Check each region separately. Average 2.2 to 2.8 Pokémon per regular trainer, limit held items to 15% of slots and save full teams of six for bigger occasions.',
    example:
      'A route can wear you down even when every trainer is easy. Six short battles with recovery items can take longer than a single Gym. We count party sizes and held items separately, then look for clusters of disruptive moves.',
    check:
      'Route 6 has eight directly mapped trainer battles with 16 Pokémon between them. One carries a boosting move, two carry status moves and none carry items. Scripted encounters and which trainers you walk past can change your own total.',
  },
  {
    tests: [
      'Compare the same opponent across Easy, Normal and Challenge. Check that IV and EV budgets increase in that order and that the nature fits the job. On Normal, perfect IVs are reserved for six pinnacle aces.',
      'Easy allows switching after a knockout, Bag use and uncapped leveling. Normal and Challenge use Set rules, restrict the Bag and enforce caps. We check preparation against the limits in force before the reward.',
    ],
    title: 'Tune each difficulty',
    summary:
      'Adjust individual strengths (IVs), training (EVs) and natures by mode. Easy leaves more room for mistakes. Challenge can concentrate training in the stats a particular strategy needs.',
    example:
      'Individual values, or IVs, set each stat’s starting potential. Effort values, or EVs, represent training. A nature can favor one stat over another. Concentrating the same training in Speed can decide who moves first.',
    check:
      'Sometimes the best Speed is zero extra Speed. Trick Room lets slower Pokémon move first within a priority group. Giving every Challenge opponent maximum Speed would weaken that strategy. We check how the numbers serve the moves.',
  },
  {
    tests: [
      'Apply the proposed data to the base game in memory. After building, read the game back and compare the stored moves, evolutions, trainer teams and shops with those expectations.',
      'Check the published guide against the compiled game. If a test fails, trace the mismatch back to the source data, the writer or the guide before changing the expected result.',
    ],
    title: 'Keep Redux separate',
    summary:
      'The base game supplies engine changes, quality-of-life options and the optional Nuzlocke rules. Redux changes the data those systems read, so the base edition can keep its own balance.',
    example:
      'The base edition supplies the battle engine. Redux supplies a different set of teams, encounters, moves and shop inventories. A rule about how an attack works belongs to the engine. Choosing which trainer carries it belongs to the team data.',
    check:
      'We apply the edits to copies of the base tables for the audit. We can then compare the built game with those expectations. This catches cases where a carefully planned item exists in a design file but never reaches the shop.',
  },
  {
    title: 'Give route battles a purpose',
    summary: 'Teach one tactic at a time. Keep optional fights short and give players a reason to try them.',
    example:
      'On Route 4, Cleffa’s Friend Guard reduces damage to Petilil while Mega Drain restores its HP. Target Cleffa first to take away that protection. Winning earns a Pecha Berry.',
    check:
      'We marked seven checkpoints from Floccesy Ranch to Route 7. The plan records which fights are required. We still need to walk each route to verify what players can skip.',
    tests: [
      'Check all 60 teams against their published tactics. Daya’s Abra needs both Reflect and Light Screen. Search covers both sets, even when the advice leaves a move unnamed.',
      'Allow at most two designated route minibosses per stretch. Check the party, moves, battle format and prizes, including all three Shauna teams.',
      'In a controlled Double Battle we changed only the partner’s ability. Friend Guard cut the first Flamethrower hit by about a quarter compared with Run Away. This tests the ability separately from the Route 4 trainers’ decisions.',
    ],
  },
  {
    title: 'Count independent catches',
    summary: 'Count a starter once, then one ordinary grass encounter per named location in each season.',
    example:
      'The two yards of Virbank Complex share a location. Moving between them gives you different grass to search, but a Nuzlocke player still has only one first encounter there.',
    check:
      'We require at least four distinct grass locations before Cheren, five before Roxie and eight before Burgh. Those counts exclude the starter.',
    tests: [
      'Check that the grass is available by that point in the story and that even the highest level in each slot fits the cap.',
      'Reject duplicate locations. Leave gifts, Eggs and fishing out of this estimate until their availability and encounter rules are verified.',
    ],
  },
  {
    title: 'Plan for a loss',
    summary:
      'Keep each catch and its ability as you progress. Then remove one area at a time to find the loss that hurts most.',
    example:
      'Without Virbank Complex, Psyduck at the Ranch and Lechonk on Route 20 still give you a 26.9% chance of a listed answer to Roxie. Lechonk’s Mud Shot hits Glimmet without triggering Toxic Debris.',
    check:
      'With all areas available, 25.17% of modeled runs find a listed answer at every Gym through Burgh. You can evolve Zubat or catch Golbat directly in Relic Passage. Both can learn the moves in Burgh’s plan by the cap.',
    tests: [
      'Use the grass slot weights and two equally likely regular ability slots. Assume successful catches and enough training. Exclude duplicate rerolls and Ability Capsules.',
      'In each season, check the chance of a usable answer at the current Gym, after the worst single loss and across all Gyms so far. A drop below any minimum stops the build.',
    ],
  },
  {
    title: 'Keep the tactic intact',
    summary: 'The guide marks 38 tough teams and 22 minibosses. Another 70 specialists demonstrate one mechanic each.',
    example:
      'On Route 47, Altaria can set Tailwind for Steelix. Stop Altaria early or use Wide Guard against Rock Slide.',
    check:
      'Steelix originally carried Earthquake. Altaria is Fairy/Dragon in Redux and would take the hit, so Steelix now uses High Horsepower for single targets.',
    tests: [
      'Check each key move in its intended party slot.',
      'Each Gym stretch needs a tough team. We allow at most two minibosses per stretch and two tough teams per area. Every team member needs a damaging move.',
    ],
  },
  {
    title: 'Budget for consecutive fights',
    summary: 'Separate optional detours from story milestones and record battles that run together.',
    example: 'A team that handles Trevor at full health may reach Shauna with too little HP to survive another hit.',
    check:
      'The school script calls Trevor and Tierno in order. Your starter determines which Shauna team you face. Our trials carry HP through all three fights.',
    tests: [
      'Check the map, chapter and NPC scripts for each marked team. The guide lists a preparation stop. Sight lines and story flags can change which battles you can avoid.',
      'Keep tag partners separate from consecutive opponents.',
      'Check every starter branch and the order of scripted follow-ups.',
    ],
  },
  {
    title: 'Give Challenge its own teams',
    summary: 'Change moves and held items without changing which trainer you meet.',
    example:
      'Molly’s Cottonee can stall for another turn with Protect in Challenge. We removed its Oran Berry so a successful hit sticks.',
    check:
      'All 60 alternate parties keep the original species, levels and abilities. Easy and Normal still select the ordinary parties.',
    tests: [
      'Read the party selection bytes for all three modes.',
      'Check records 871–930. Compare actual moves and held items, ignoring move order, training and record layout.',
    ],
  },
  {
    title: 'Find a second source',
    summary: 'Check how many different places supply a recommended answer in each season.',
    example: 'Two counters from Virbank Complex still share a first encounter. Look for a backup on Route 20.',
    check:
      'All three original Surge answers came from Route 20. Budew in Pledge Grove resists Pikachu’s Grass Knot and Brick Break, giving players a second area to try.',
    tests: [
      'Group verified answers by named area and list their roles.',
      'Report how many sources remain after losing one location. This measures options, not the chance of winning.',
    ],
  },
  {
    title: 'Show the prize',
    summary: 'Let players weigh the reward before taking on a detour.',
    example: 'The Route 4 twins give you a Pecha Berry. You can save it for a teammate vulnerable to poison.',
    check:
      'Cleffa holds an Oran Berry in Challenge. Winning still earns a Pecha Berry even if Cleffa uses its own berry.',
    tests: [
      'Match each trainer to an overworld map.',
      'Read the reward from the trainer header separately from held items.',
    ],
  },
  {
    title: 'Teach battle formats',
    summary: 'Introduce a format with a team that can use its extra positions.',
    example: 'Route 4 rewards coordinated targeting. Route 7 offers Triple and Rotation battles.',
    check:
      'A Triple or Rotation battle needs three team members. A Doubles team needs a partner and the AI setting that handles both targets.',
    tests: [
      'Read the battle format from the compiled trainer header.',
      'Count ready partners and keep the original map trigger.',
    ],
  },
  {
    title: 'Measure the opening stretch',
    summary: 'Compare the same first catches across starters and difficulties before changing a team.',
    example:
      'We run 1,000 trials per starter and mode through Cheren. A fainted recruit stays out for the rest of the run.',
    check:
      'Using each starter’s own Shauna battle, moving Double Kick to Lv 13 for Wooloo and adding Snarl at Lv 11 for Purrloin reduced modeled Challenge wipes from 554 to 528 for Snivy, 599 to 568 for Tepig and 606 to 584 for Oshawott in 1,000 runs each.',
    tests: [
      'Review changes of more than 12 wipes in either direction, drops of more than 48 knockouts, fewer than 5 knockouts or more than 64 wipes in 96 trials.',
      'Track losses by opponent and the average loss in the hardest quarter of runs. For each of 60 route fights, replay 96 draws with both sets at Challenge training. Score Doubles as separate duels.',
      'The starter gap is 5.6 percentage points. Rotating all three Shauna teams for comparison gives 3.4 points. Only playable branches count toward the ten-point limit.',
      'Track held items and entry turns. Poltergeist fails against an itemless target. First Impression expires even when the opponent faints.',
      'Count each hit separately and check abilities such as Skill Link, Sturdy and Friend Guard. Most setup and switching costs are outside the model. These trials cannot predict player win rates.',
    ],
  },
  {
    title: 'Check what the AI can use',
    summary: 'Check the battle settings before relying on a partner move.',
    example:
      'Cleffa can use Protect while Friend Guard helps Petilil survive. The effect can work even if Cleffa never attacks.',
    check:
      'A teammate can benefit from Helping Hand. A lone opponent spends the turn without a target, so we check the battle format when reviewing that move.',
    tests: [
      'Reject partner-only moves in Singles and check the Doubles AI flag.',
      'Battle Lab compares damage with and without Friend Guard. Flags alone cannot tell us how often an opponent picks the right move.',
    ],
  },
];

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
    'Which ideas made it into Redux?',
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
