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
  { name: 'Unova', trainers: 740, slots: 1935, items: 132 },
  { name: 'Johto', trainers: 251, slots: 609, items: 68 },
];

export const vol3Regions = [
  { name: 'Unova', trainers: 740, slots: 1935, items: 565 },
  { name: 'Johto', trainers: 251, slots: 609, items: 289 },
];

export const laws = [
  // Domain I: Progression, pacing & difficulty (Laws 1-4)
  {
    domain: 'Progression & difficulty',
    title: 'What can you do before the next major battle?',
    summary:
      'We choose the opponent’s strategy first. We then check which towns, routes and shops you can visit before the fight and whether they give you a practical way to respond.',
    example:
      'Clay’s Excadrill is faster in sand until it Mega Evolves. Palpitoad can replace sand with rain, but that also makes Water attacks more tempting. Clay has a Seismitoad that heals when a Water attack hits it.',
    check:
      'For each of the 62 battles, we compare the team you actually face with the advice in the Guide. We repeat the check for different starters and for battles that involve partners or multiple phases.',
    tests: [
      'Each fight has a trainer ID that identifies the opponent and a point in the story that determines which routes you can reach.',
      'Your level limit, the recommended level, the level we test and the opposing ace’s level can all differ. We compare the game and the Guide across Unova (13–62) and Johto (66–95), including the section where badge order changes your limit (72–80).',
    ],
  },
  {
    domain: 'Progression & difficulty',
    title: 'How much training does the next badge require?',
    summary:
      'We compare players who follow the shortest route with those who fight optional trainers. The next Gym should be within reach even if you skip a few battles.',
    example:
      'Clearing a route gives you more experience than walking past its trainers. On Normal, the level limit prevents that advantage from growing until one Pokémon can outlevel the next Leader.',
    check:
      'We follow a growing party through ten stages of Unova with both experience sharing settings. Some species need more experience per level, so we include several growth rates.',
    tests: [
      'After a badge, the next opponents start one to three levels higher. Trainers inside a Gym stay one or two levels below their Leader.',
      'We compare players who take only required fights, players who explore and players who train extra. In Johto we also check the route through Olivine, the level 78 minimum for late trainers and the ₽1,200 cost of Rare Candies.',
    ],
  },
  {
    domain: 'Progression & difficulty',
    title: 'What changes when you switch difficulty?',
    summary:
      'Each mode changes what opponents can do and how much help you can use in battle. We check the teams and training values that the game actually loads for each setting.',
    example:
      'On Easy, you can use a Potion from your Bag. On Normal and Challenge, you need to give your Pokémon a healing item before the battle if you want it to recover that way.',
    check:
      'We compare each trainer on all three settings and look closely at the 18 major opponents with separate Challenge teams.',
    tests: [
      'The points that determine an opponent’s stats should rise with difficulty. On Normal, we reserve perfect values for the toughest trainers.',
      'At least ten of the 18 opponents bring more Pokémon on Challenge. Late in the story we also check that they use all 508 useful training points and have Natures suited to their attacks.',
    ],
  },
  {
    domain: 'Progression & difficulty',
    title: 'How does a Challenge team change your next move?',
    summary:
      'A different team should give you a reason to reconsider a familiar plan. Rearranging the same four moves does not count as a new strategy.',
    example:
      'Molly’s Cottonee can use Protect on Challenge to block an attack for a turn. We removed its Oran Berry so the damage you deal when Protect ends will last.',
    check: 'We compare all 60 alternate route teams with the teams you meet on the same maps on Easy and Normal.',
    tests: [
      'We check that the game selects the intended team for each difficulty and that adding a team does not replace another trainer.',
      'For trainer records 871–930 we compare moves and items, then verify that the Pokémon can learn those moves and use them with their abilities.',
    ],
  },

  // Domain II: Pokémon, movesets & Megas (Laws 5-8)
  {
    domain: 'Pokémon, movesets & Megas',
    title: 'When does a new type become useful?',
    summary:
      'Changing a Pokémon’s type also changes the attacks it resists and the moves that get a same-type damage bonus. We review its abilities, stats and moves together at each evolution.',
    example:
      'Charizard gains the Dragon type. A Dragon attack it learns before the League lets you take advantage of that change during the story.',
    check:
      'We trace 532 evolutions, including 102 that use stones or other items. We also check 128 Mega Evolutions and the other forms a species can take.',
    tests: [
      'We compare stats before and after evolution and check that moves still fit the new form. The DS can store only 25 entries in each level-up list.',
      'A Pokémon that evolves with an item must learn at least eight moves after level 1. Evolving it should never delay a move both forms learn. We also check that the names fit the DS text boxes.',
    ],
  },
  {
    domain: 'Pokémon, movesets & Megas',
    title: 'Which moves are worth learning?',
    summary:
      'A weaker move can be useful if you get it several badges before a stronger one. When a similar move comes later, we check whether it adds an effect or works with a different ability.',
    example:
      'Technician makes certain low-power moves stronger. A move that looks redundant on paper may be the better choice for a Pokémon with that ability.',
    check:
      'We compare what each form can learn with what its abilities actually do. A move that works only after Mega Evolution still counts when we assess that form.',
    tests: [
      'The usual minimum is 435 effective stat points and 12 moves. We require one attack of at least 75 power matching the user’s type and attacks of at least 65 power in three other types.',
      'We check that each move intended for players has a Pokémon that can learn it. Below 600 base stat points, a species with Truant, Slow Start or Defeatist also needs another ability to choose from.',
    ],
  },
  {
    domain: 'Pokémon, movesets & Megas',
    title: 'Which moves and abilities stay exclusive?',
    summary:
      'Some moves are closely tied to a particular species. We check every way another Pokémon might learn them, including breeding and TMs, before approving an exception.',
    example:
      'Dragon Ascent belongs to Rayquaza. Giving other Flying types better attacks should still leave Rayquaza with a reason to use its signature move.',
    check:
      'We keep a list of which Pokémon can have each of 140 signature moves and 154 signature abilities. Some belong to one species, while others belong to a group with a shared trait.',
    tests: [
      'We check 1,546 compiled move lists and 1,131 active trainer teams. Depending on the group, the intended user must learn its move by level 52 or 65. Damaging moves in the first two groups need at least 90% accuracy.',
      'We check abilities separately across 1,547 Pokémon records, 128 Mega Evolutions and all 1,131 active trainer teams.',
    ],
  },
  {
    domain: 'Pokémon, movesets & Megas',
    title: 'Can you use the Mega Stone you just earned?',
    summary:
      'When an opponent awards a Mega Stone, we check how early you can obtain a Pokémon in the matching evolutionary family and what it takes to reach the right form.',
    example:
      'Garchompite only works on Garchomp. The Guide needs to tell you where to find Gible and how to evolve it through Gabite, even if you earn the stone first.',
    check:
      'We compare the stone held in battle with the prize you receive from each of the 17 opponents. We also check when you can find a compatible Pokémon for all 45 story stones.',
    tests: [
      'We inspect the nine scripts that award stones, including the rewards from returning guest trainers.',
      'A catch, Hidden Grotto, trade or gift must offer a member of the right family by the time you earn the stone. You may still need to evolve it.',
    ],
  },

  // Domain III: Curated habitats & fair economy (Laws 9-12)
  {
    domain: 'Habitats & economy',
    title: 'How strong can a wild catch be?',
    summary:
      'We check the level and total base stats of wild Pokémon available between major battles. A low encounter level alone can disguise how powerful an early catch will become.',
    example:
      'Miltank has 490 total base stats. The limit before Cheren is 410, so even a low-level Miltank would give you more raw strength than we allow at that stage.',
    check:
      'We limit each location to 15 species. The highest permitted base stat total rises from 410 before the first badge to 555 before the eighth.',
    tests: [
      'We check levels separately. The usual story limit is 52, rising to 56 after eight badges. Other limits include 58 for Hidden Grottos, 65 for Victory Road and 70 for Mt. Silver.',
      'We combine repeated entries for the same form. The usual minimum chance is 5%. Only 16 exceptionally rare species can appear at 1%, and none appears at 2–4%.',
    ],
  },
  {
    domain: 'Habitats & economy',
    title: 'What changes with the seasons?',
    summary:
      'A change of season should give you new Pokémon to look for while leaving enough familiar options to prepare for the next Gym. We check every habitat in all four seasons.',
    example:
      'In winter, Alolan Vulpix and Alolan Sandshrew each have a 5% encounter rate on Route 6. Other Pokémon remain available throughout the year.',
    check:
      'We check 881 seasonal encounter tables, including the way you encounter each Pokémon. An appropriate climate alone would still leave a fish out of place in tall grass.',
    tests: [
      'We check land, fishing and Surf encounters separately. Neighboring floors of a dungeon should give you different Pokémon to look for.',
      'We review 324 special encounter tables, all 27 starters and 20 Hidden Grottos. We compare the results with the 58 Habitat List tables and 133 Area Map tables you use to find them.',
    ],
  },
  {
    domain: 'Habitats & economy',
    title: 'Can you finish the Pokédex on your own?',
    summary:
      'We trace each species back to a catch, gift, trade or evolution you can obtain in the game. You should never have to breed an evolved Pokémon just to register its first form.',
    example:
      'Finding several floors of the same cave in the Habitat List can make a species look widespread. We count that cave once when checking how many distinct locations offer a catch.',
    check:
      'We check that you can catch all 354 nonlegendary first stages in the wild. We group 212 encounter tables into 109 areas so that separate floors of one cave count together.',
    tests: [
      'We check that all 421 families, 418 base forms and 55 distinct alternate or regional forms remain available. We also check that the Pokédex shows all 438 earlier evolutions in each mode.',
      'Families covered by the backup rule must appear in at least two areas. To keep routes distinct, a single species can appear in at most eight.',
    ],
  },
  {
    domain: 'Habitats & economy',
    title: 'When can you afford to change your team?',
    summary:
      'We check shop stock, prices and field items together. If a battle plan depends on an expensive item, we look at how much money a player could have earned by then.',
    example:
      'Castelia sells Ability Capsules so you can change a regular ability without catching another Pokémon. Driftveil later sells Berries that let you redistribute training points.',
    check:
      'We trace each item in the review to a place you can obtain it. We compare trade offers with the Pokémon you receive and check the levels of gifts.',
    tests: [
      'We review 238 prices and check that 140 story TMs cost at most ₽10,000 each. Standard shops can add up to 12 products early on and 20 later.',
      'We check all 35 trades. Gifts that evolve by leveling up should arrive before that level. We also check 122 fixed encounters for excessive levels and moves that could make the Pokémon knock itself out.',
    ],
  },

  // Domain IV: Milestones, routes & fair battles (Laws 13-19)
  {
    domain: 'Milestones, routes & fairness',
    title: 'How do you recognize a Leader’s strategy?',
    summary:
      'Earlier battles or dialogue introduce a tactic you will face again. We also check that you can obtain several different responses before you need them.',
    example:
      'A trainer’s Litleo uses Work Up in the first Gym. By the time Cheren’s Lillipup uses the same move, you have seen why letting it raise its Attack can make the next hit dangerous.',
    check:
      'We look for an earlier opponent or a conversation that introduces the strategy in each of the 62 major fights. We then check your options separately in every season.',
    tests: [
      'A trainer demonstrating the tactic should use a relevant move within 15 levels of the main battle. At least three different families must offer a response with moves, items and evolutions available in time.',
      'We require at least two separate locations for each Unova Gym, check which Johto routes you can reach in each order and compare the Guide with the teams in the game.',
    ],
  },
  {
    domain: 'Milestones, routes & fairness',
    title: 'Which risks can you plan around?',
    summary:
      'We remove certain moves and items from opposing teams when their main effect is to overturn a good decision by chance. Players can still use the tools they find.',
    example:
      'A Berry that weakens a super effective attack works once. You can use a weaker attack to consume it before committing to a stronger one. Quick Claw can change who moves first without giving you a comparable way to prepare.',
    check:
      'We check the items and moves used by opposing trainers, including opponents in the Battle Subway and the Pokémon World Tournament. These restrictions apply to their teams. You can still use the items you find.',
    tests: [
      'We exclude moves such as Double Team, Minimize and one-hit knockout attacks. We also check combinations such as No Guard with Dynamic Punch, which removes the risk of missing a move that causes confusion.',
      'We search all six facility files for Bright Powder, Lax Incense, Quick Claw, King’s Rock and Razor Fang. These items can change the outcome through an unexpected miss, flinch or change in turn order.',
    ],
  },
  {
    domain: 'Milestones, routes & fairness',
    title: 'Do the opponent’s moves and items work together?',
    summary:
      'We look for combinations that waste an item or leave a Pokémon unable to carry out its intended role. We also check the earliest fights separately because a small stat difference matters more at low levels.',
    example:
      'Light Clay extends the duration of Reflect and Light Screen. If a Pokémon knows neither move, it needs a different item.',
    check:
      'We check every trainer team and 7,136 facility sets for repeated moves, incompatible abilities and items that would have no effect.',
    tests: [
      'Sturdy and Focus Sash both let a Pokémon at full health survive a single knockout blow with one hit point. Giving both to the same Pokémon wastes its item.',
      'The first level 5 battle limits attacks to 40 power on both sides. Early route trainers use attacks their Pokémon learn naturally, with limits rising from 45 to 85 power.',
    ],
  },
  {
    domain: 'Milestones, routes & fairness',
    title: 'What makes the Leader’s strongest Pokémon dangerous?',
    summary:
      'We compare the levels and roles of each team member. Earlier Pokémon can slow you down or wear you out, leaving the Leader’s strongest attacker in a better position.',
    example:
      'On Normal, Cheren has a level 11 Patrat, a level 12 Stufful and a level 14 Lillipup. Your limit is 13, so it helps to keep a healthy teammate ready for Lillipup.',
    check:
      'We compare the final Pokémon on each major opponent’s team with the rest of the party and with your current level limit.',
    tests: [
      'The usual target for the ace is one level above your limit and 15–30 more base stat points than its teammates. Its position also determines when the final Pokémon music plays.',
      'At each Unova Gym, the ace must at least tie for the highest level on the team. We check the earlier teammates separately so that they can support the ace without overshadowing it.',
    ],
  },
  {
    domain: 'Milestones, routes & fairness',
    title: 'How long does a route take to cross?',
    summary:
      'We check the number of opponents between places where you can heal, the size of their teams and how many carry items that might prolong a fight.',
    example:
      'The eight trainers on Route 6 have 16 Pokémon between them. None holds an item, so you can estimate how many attacks it will take to win without allowing for a surprise healing Berry.',
    check:
      'We measure Unova’s 740 trainers and Johto’s 251 separately. Otherwise a stretch of lengthy battles in one region could disappear in the average for both.',
    tests: [
      'In each region we aim for 2.2 to 2.8 Pokémon per regular team. At most 15% of those Pokémon may hold items. No ordinary route trainer brings six.',
      'We check the distance between chances to heal. Several opponents in a row that inflict status conditions or repeatedly restore health can make a short route take much longer.',
    ],
  },
  {
    domain: 'Milestones, routes & fairness',
    title: 'How do consecutive battles affect your team?',
    summary:
      'We examine tougher route trainers in the order you can meet them. Several battles that look reasonable in isolation can exhaust the same teammate before you reach a Pokémon Center.',
    example:
      'On Route 47, Altaria uses Tailwind to help Steelix move first. Steelix uses High Horsepower so it can target your Pokémon without also hitting its partner with Earthquake.',
    check:
      'We review the 60 alternate Challenge teams in the order you meet them. We allow at most two minibosses per stage and two tough teams in one area.',
    tests: [
      'We compare the opening Pokémon, the order of the team and its main tactic. We check that different starter choices lead to equal prizes and avoid repeating a strategy in the same stretch.',
      'We separate optional fights from required ones and account for damage carried into the second battle. We investigate pairs of battles where more than two thirds of the simulated teams lose even with healing.',
    ],
  },
  {
    domain: 'Milestones, routes & fairness',
    title: 'How do you learn to fight with a partner?',
    summary:
      'In Double, Triple and Rotation Battles, positioning changes which moves are safe. The Guide explains the opponent’s plan and lists the reward separately from the items you see in battle.',
    example:
      'The Route 4 twins can target one Pokémon together. Their Cleffa holds an Oran Berry, but the prize you take away is a Pecha Berry that cures poison.',
    check:
      'We compare the trainer you see on the map with the battle that starts when you approach. We check the prize in the game separately from the opponent’s held items.',
    tests: [
      'Each tough trainer should appear in the correct chapter of the Guide with the reward you actually receive.',
      'We check the format of each battle, the number of partners ready to fight and the place on the map where the battle starts.',
    ],
  },

  // Domain V: Encounter odds, simulation & AI proof (Laws 20-23)
  {
    domain: 'Odds, simulation & AI proof',
    title: 'How many chances do you have to find a counter?',
    summary:
      'Under first-encounter rules, you get one chance to catch a Pokémon in each named area. We count distinct locations so that a second patch of grass on the same route cannot inflate the odds.',
    example:
      'Virbank Complex has two yards. Catching a Pokémon in one uses your opportunity in both. Floccesy Ranch is a separate location, so an encounter there still counts.',
    check:
      'In every season, you need at least four named areas with grass before Cheren, five before Roxie and eight before Burgh.',
    tests: [
      'We count only areas you can reach within the level limit. A gift, Egg or fishing encounter cannot stand in for an area with grass.',
      'Before each miniboss we look for at least two areas with a Pokémon that can damage the opponent’s first choice. We remove one area to see what remains.',
    ],
  },
  {
    domain: 'Odds, simulation & AI proof',
    title: 'What if you miss the most useful encounter?',
    summary:
      'We calculate your chances in each season, then remove the most useful area and calculate them again. This shows how much a single missed encounter changes your options.',
    example:
      'Without Virbank Complex, you can still meet Psyduck at Floccesy Ranch or Lechonk on Route 20. Together those first encounters give you a 36.25% chance of meeting at least one of them.',
    check:
      'For each Unova Gym, we set separate minimum odds for players who can visit every area and players who have already lost their best opportunity.',
    tests: [
      'We use each species’ encounter rate and treat its regular abilities as equally likely. We repeat the calculation in all four seasons and flag any result below the required minimum.',
      'These percentages describe the Pokémon you might meet. We test how their moves and abilities work in battle separately.',
    ],
  },
  {
    domain: 'Odds, simulation & AI proof',
    title: 'Does your starter change the difficulty of the first Gym?',
    summary:
      'We replay the opening with the same encounter choices for each starter. Matching the runs helps us distinguish a change in difficulty from a lucky series of catches.',
    example:
      'Changing the levels at which Wooloo learns Double Kick and Purrloin learns Snarl changes which attacks you can bring to Cheren. We compare the number of teams that lose before and after the change.',
    check:
      'We simulate 30,000 runs through the opening battles. For each alternate Challenge route team we also repeat 96 comparisons using the same first encounters.',
    tests: [
      'We use the version of Shauna’s team that matches your starter. We investigate differences over ten percentage points between starters, losses in more than two thirds of runs or changes over 12.5 percentage points between versions.',
      'The simulation tracks how often a move hits, which attacks work only on the first turn and whether a Berry has already been eaten. Abilities such as Skill Link, Sturdy and Friend Guard can change those results.',
    ],
  },
  {
    domain: 'Odds, simulation & AI proof',
    title: 'Can the opponent use the strategy we gave it?',
    summary:
      'We test how opponents choose attacks and replacements. In Double Battles we also check whether an attack could knock out the user’s partner.',
    example:
      'Helping Hand strengthens a partner’s attack. A Pokémon fighting alone has no partner to help, so we flag that move on an opposing Singles team.',
    check:
      'We change one detail of a battle at a time and check whether the trainer reconsiders its move. We repeat these tests in Singles and Doubles.',
    tests: [
      'We test changes to weather, immunities and the health of teammates waiting to switch in. We also check that Fake Out becomes available again when its user returns to battle.',
      'We check that opponents in Doubles use the rules for two partners. We test abilities such as Friend Guard, which reduces the damage a partner takes, in the battle simulator.',
    ],
  },
];

export const projectGoals = [
  { art: 15, tint: '#e5a342', title: 'team', body: 'teamBody', section: 'pokemon' },
  { art: 'deerling', tint: '#65bd86', title: 'world', body: 'worldBody', section: 'habitats' },
  { art: 'excadrill', tint: '#7a9ef0', title: 'boss', body: 'bossBody', section: 'laws' },
  { art: 'lucario', tint: '#a18bff', title: 'fair', body: 'fairBody', section: 'campaign' },
  { art: 'cinccino', tint: '#f2bc40', title: 'time', body: 'timeBody', section: 'habitats' },
  { art: 'mew', tint: '#ef87ae', title: 'access', body: 'accessBody', section: 'testing' },
] as const;

export const nonGoals = [
  [
    'Choosing a different role',
    'When a familiar Pokémon gains a new type, check its resistances first. A teammate you used to send out only to attack may now be able to protect the rest of your party.',
  ],
  [
    'Time spent on the road',
    'Regular route trainers average 2.55 Pokémon per team. Fewer than 15% of their Pokémon hold items, and none of those trainers carries a full team of six.',
  ],
  [
    'How we compare raw strength',
    'Adding a Pokémon’s six base stats gives a rough measure of its strength. More species now fall between 520 and 559 points, while the number with at least 600 stays at 36.',
  ],
] as const;

export const pipelineStages = [
  {
    step: '01',
    title: 'Compare teams',
    detail: '21 hacks · 15,576 trainers',
  },
  {
    step: '02',
    title: 'Set the rules',
    detail: '23 Vol. II + 14 AI laws',
  },
  {
    step: '03',
    title: 'Build the game',
    detail: '1,080 forms',
  },
  {
    step: '04',
    title: 'Test battles',
    detail: '30,000 simulations',
  },
  {
    step: '05',
    title: 'Check the Guide',
    detail: 'Verify each plan',
  },
] as const;

export const aiMatrix = [
  {
    capability: 'Move knowledge',
    easy: 'Only moves you have already used',
    normal: 'Moves you have used and attacks that match your Pokémon’s type',
    challenge: 'All moves your active Pokémon knows',
  },
  {
    capability: 'Surviving a hit at full HP',
    easy: 'Checks whether entry damage will break Focus Sash or Sturdy',
    normal: 'Checks whether entry damage will break Focus Sash or Sturdy',
    challenge: 'Also checks attacks that go first and damage at the end of the turn',
  },
  {
    capability: 'When to raise stats or switch',
    easy: 'Checks whether a boost will work and who can switch in',
    normal: 'Estimates whether it can survive a hit before raising stats or switching',
    challenge: 'Also considers how Trick Room reverses the usual order of attacks',
  },
  {
    capability: 'Doubles coordination',
    easy: 'Avoids attacks that would knock out its partner',
    normal: 'Checks whether the partner’s ability protects it from the attack',
    challenge: 'Considers how each partner can help the other and who a move will hit',
  },
  {
    capability: 'Repeated-switch anticipation',
    easy: 'Focuses on the immediate board state',
    normal: 'Adapts after seeing repeated pivots into a resistance or immunity',
    challenge: 'Anticipates likely switches from revealed matchups and repeated pivots',
  },
  {
    capability: 'Can it see the move you just selected?',
    easy: 'Never',
    normal: 'Never',
    challenge: 'Never',
  },
] as const;

export const guideHonestyChecks = [
  [
    'Can you evolve in time?',
    'If a Pokémon evolves at level 30 and your limit is 28, the Guide cannot recommend the evolved form for that Gym unless there is another way to obtain it.',
  ],
  [
    'Where the numbers come from',
    'We read the finished game’s Pokémon stats, moves, shop prices, teams and encounter tables. If a move changes in Vol. II, the Guide should show the version you will use in battle.',
  ],
  [
    'Which damage rules apply?',
    'The calculator uses Vol. II’s changes to moves and abilities. For example, it treats Cut as a Grass attack when it checks whether your target is weak to the move.',
  ],
] as const;

// The roster entries deliberately omit levels. Challenge applies an additional offset in battle.
export const cheren = [
  {
    mode: 'Normal',
    id: 156,
    takeaway:
      'Patrat can raise its Attack with Work Up. Stufful’s Mach Punch usually goes first, so keep a weakened Pokémon out of its way. When Lillipup comes in, try to have a teammate ready to attack immediately. Otherwise Lillipup can use the turn you spend switching to raise its Attack.',
  },
  {
    mode: 'Challenge',
    id: 764,
    takeaway:
      'On Challenge, Aipom can use Fake Out on its first turn to make your Pokémon flinch. The bigger risk comes after you knock out Stufful. Lillipup’s Retaliate has twice its usual power on the turn after a teammate faints, so choose carefully who finishes that fight.',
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
    'A shop can sell the right item far too early for you to afford it. Before Roxie the audit models ₽1,617. Even an item priced below the general ₽10,000 limit can fail that check. We charge two balls per new catch and carry purchases forward so the same money cannot be spent twice.',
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
    'The audit covers 864 combinations of encounter method and season, 5,101 species and form entries, and 82 battle variants and phases. One milestone can include more than one fight. A warning can repeat across seasons, so 1,040 findings never meant 1,040 different bugs.',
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
  { name: 'Inner yard', chance: 40 },
] as const;

export const roxieAreas = [
  { name: 'Virbank Complex', chance: virbankYards[0].chance, options: 'Magnemite · Koffing · Growlithe · Timburr' },
  { name: 'Floccesy Ranch', chance: 25, options: 'Psyduck' },
  { name: 'Route 20', chance: 15, options: 'Lechonk' },
] as const;

export function firstEncounterChance(odds: number[]) {
  const miss = odds.reduce((product, chance) => product * (1 - chance / 100), 1);
  return Math.round((1 - miss) * 10_000) / 100;
}

export const guideCopy = {
  primer:
    'We call a battle a milestone when the preceding part of the adventure prepares you for it. Preparation might mean finding a Pokémon that can take the first hit, buying a Berry that cures poison or seeing a trainer use a move that the next Leader also knows.',
  vocabulary:
    'A trainer’s lead is the Pokémon they send out first. Their ace is the Pokémon the team is built around. For example, a lead can slow down your team so the ace can attack before you do.',
  research: 'Which battles are included in the comparison?',
  roster: 'How Cheren’s team changes on Challenge',
  preview:
    'Two trainers in the Gym give you a chance to see moves Cheren uses. Litleo can strengthen Ember and Tackle with Work Up. Buneary can interrupt your first move with Fake Out. Compare the teams below to see which of those moves to expect on each difficulty.',
  odds: 'Where you can find help against Roxie',
  story:
    'Roxie’s Toxic Spikes poison susceptible Pokémon when they enter battle. Her Venoshock then deals twice its usual damage to a poisoned target. Four of the six Pokémon we recommend share one chance to catch something at Virbank Complex. Psyduck at Floccesy Ranch and Lechonk on Route 20 give you two more chances.',
  prompt:
    'Leave an area selected if you can still catch your first Pokémon there. Deselect Virbank Complex to see how much your chances depend on that one location.',
  chance: 'Chance that at least one first encounter is a recommended species',
  all: 'This result counts species only. Koffing counts even if it has Levitate, although it needs to touch the ground to remove Toxic Spikes. The ability comparison below shows how that changes the odds.',
  two: 'To find the chance of missing both opportunities, multiply the chance of a miss in one area by the chance of a miss in the other. The remaining percentage is your chance of meeting at least one recommended species.',
  one: 'Only the selected area still gives you a chance to catch something. The calculator adds the encounter rates of the recommended species that appear there.',
  none: 'You have used your first encounter in all three areas. Check the Pokémon you already caught for a move or ability that can help against Roxie.',
  limit:
    'We assume one independent encounter in ordinary grass per named area. A failed catch, a gift, a duplicate you are allowed to skip or a Pokémon you lost earlier can change the team you actually bring to the Gym.',
  cases: 'How a different opponent changes your preparation',
  coverage: 'How many ways can you prepare for each major battle?',
  distribution:
    'Each bar groups battles by the number of different plans in the Guide. The same Pokémon can help with more than one battle.',
  unit: 'answers',
  meaning:
    'The Guide lists 216 ways to prepare for 62 major battles. Each recommendation names a Pokémon, where to obtain it and moves it can learn in time. When you combine recommendations, check that two teammates do not both need your only copy of an item.',
  mode: 'What does the opposing trainer know?',
  distinction:
    'The game ranks moves and possible replacements using the battle state. The difficulty setting determines which of your Pokémon’s attacks it considers when estimating the danger of a switch.',
  prediction:
    'Suppose your Normal-type Pokémon knows Ice Beam. On Normal, the opponent can start allowing for that attack after seeing it once. On Challenge, it can consider the move immediately. Neither mode lets it read your choice for the current turn, and a move with no uses left no longer counts.',
  speed: 'How Aqua Step can prevent a second hit',
  slow: 'First turn',
  first:
    'Your Pokémon has 100 Speed and its opponent has 120, so the opponent attacks first. Your Pokémon then uses Aqua Step, raising its Speed by half to 150.',
  fast: 'Second turn',
  second:
    'Your Pokémon now moves first. If its next attack knocks out the opponent, it has taken just one hit over those two turns.',
  priority:
    'An opponent with Ice Shard can still move first because that move has priority over ordinary attacks. When choosing whether to stay in, check the opponent’s moves as well as its Speed.',
  review: 'Inside a review pass',
  example: 'In battle',
  check: 'What we checked',
  links: ['Milestone plans', 'Cheren’s teams', 'Battle AI', 'Evolution timing', 'Preparation checks', 'Audit code'],
};
