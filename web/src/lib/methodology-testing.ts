// Counts describe rows in the December 2026 balance report. Ordered strictly by the 23 design laws.
export const audits: { title: string; rows: [string, string, number, string][] }[] = [
  {
    title: 'Difficulty & mode integrity',
    rows: [
      [
        '4',
        'Distinct Challenge teams',
        60,
        'A Challenge trainer still occupies the same spot on the map. We check that at least one move or held item changes. Higher stats or a different order for the same moves would leave you facing the same choices.',
      ],
    ],
  },
  {
    title: 'Wild ecology & habitat quality',
    rows: [
      [
        '9d',
        'Encounter recruitment cost',
        5101,
        'If a Pokémon appears more than once in an encounter table, we add those chances together. We estimate how many encounters give you a 90% chance of seeing it. We review rates below 5% and catches at 5% with a catch rate of 45 or less.',
      ],
      [
        '9e',
        'Replacement training gap',
        271,
        'We estimate how much experience a new teammate needs from its highest available catch level. We flag areas where every ordinary catch is more than ten levels below your current limit.',
      ],
      [
        '10a',
        'Climate & habitat placement',
        864,
        'We check where each form appears in each season. For example, Alolan Vulpix needs winter weather outdoors or a frozen habitat. Placing it somewhere too warm stops the build.',
      ],
      [
        '10e',
        'Local habitat identity',
        420,
        'We look for at least three local families and a 60% chance of finding a Pokémon suited to the habitat in ordinary grass. At least 60% of spring families should remain each season. We also review neighboring routes that share 60% or more of their families.',
      ],
      [
        '10f',
        'Species & role diversity',
        864,
        'We group Pokémon with their evolutions. We review areas that offer fewer than three families, two type combinations or two battle roles. One family should account for less than half of all encounters.',
      ],
    ],
  },
  {
    title: 'Economy & milestone preparation',
    rows: [
      [
        '12d',
        'Pre-boss purchasing power',
        10,
        'We price the equipment in a recommendation plus two Poké Balls. Our estimate includes a quarter of optional earnings, sets aside ₽2,000 for the journey and tracks Rare Candy costs separately.',
      ],
      [
        '12e',
        'Exploration reward value',
        187,
        'We compare each trainer prize and field item with what you could already buy for ₽1,000 or less. A long detour for something cheap and readily available deserves another look.',
      ],
      [
        '13d',
        'Milestone team preparation',
        62,
        'We check where and how to catch each recommended Pokémon in every season. We then verify that it can evolve, learn the moves and obtain the item in time to face the Leader’s strongest Pokémon.',
      ],
      [
        '13e',
        'Line & Mega discovery timing',
        1123,
        'We record when you first see, catch and evolve a Pokémon and when it learns an attack with at least 60 power. We review delays longer than three stages and Mega Stones you get before you can catch a compatible Pokémon.',
      ],
      [
        '13f',
        'Independent answer parties',
        62,
        'For each major battle we look for three different Pokémon families you can afford, including two common options and a simple plan costing at most ₽10,000. A reusable TM can teach several teammates. A consumed item has to be replaced.',
      ],
    ],
  },
  {
    title: 'Opponent plans, routes & battle formats',
    rows: [
      [
        '15b-ii',
        'Held-item purpose',
        693,
        'A Power Herb is useful only if the holder knows a move that would otherwise take a turn to charge. We check for similar mismatches with Light Clay, weather rocks, Terrain Extender and White Herb.',
      ],
      [
        '15d',
        'Team synergy plan',
        82,
        'If a team starts a sandstorm, we check which teammate benefits from it. We also look for moves that replace the weather or a Mega Evolution that removes the ability the plan depends on.',
      ],
      [
        '15e',
        'Strategy mix & setup band',
        82,
        'We count the jobs each move performs, from healing a teammate to changing who attacks first. At Unova Gyms the target for moves that prepare a stronger attack is 30–35%. We measured 29.7% on Normal and 34.1% on Challenge.',
      ],
      [
        '15f',
        'Threat-response coverage',
        288,
        'We group the risks posed by opposing moves, abilities and items into 15 categories. For each one we look for a Pokémon you can obtain or a move you can teach before the battle.',
      ],
      [
        '18a',
        'Route checkpoints & lessons',
        7,
        'We compare the teams and prizes you actually encounter on Routes 4 and 7 with the Guide’s advice for Double, Triple and Rotation Battles.',
      ],
      [
        '18b',
        'Intact Challenge tactics',
        60,
        'A Challenge trainer should still have a recognizable strategy. We look for two ways you can respond and check that every opposing Pokémon can deal damage directly.',
      ],
      [
        '18c',
        'Consecutive fight budgets',
        62,
        'We distinguish opponents who fight together from trainers who battle you one after another. In consecutive fights we carry forward any damage your team has taken.',
      ],
      [
        '19a',
        'Upfront prize visibility',
        60,
        'We match each tough opponent to a location and a chapter in the Guide. We read the prize separately from the items their Pokémon hold so you know what you will earn by taking a detour.',
      ],
      [
        '19b',
        'Multi-battle format lessons',
        12,
        'For each introductory Double, Triple or Rotation Battle, we check where it begins, which format the game starts and whether you can bring enough Pokémon to take part.',
      ],
    ],
  },
  {
    title: 'Encounter odds, simulation & AI proof',
    rows: [
      [
        '20a',
        'Independent early locations',
        12,
        'In each season we require four named areas with grass before Cheren, five before Roxie and eight before Burgh. Your starter counts toward the size of your party but adds no extra encounter.',
      ],
      [
        '20b',
        'Backup counter sources',
        248,
        'We find Pokémon that can damage each miniboss’s opening Pokémon. Then we remove one location and count how many other areas still offer a suitable catch in each season.',
      ],
      [
        '21',
        'Post-loss Gym reliability',
        12,
        'Losing the most useful area reduces your chance of finding a recommended counter from 67.00% to 40.00% before Cheren, 68.12% to 36.25% before Roxie and 62.81% to 48.70% before Burgh.',
      ],
      [
        '22',
        'Opening-stretch stress tests',
        6,
        'We give each starter the same sequence of wild encounters and use the team Shauna would bring against it. We include all 60 revised Challenge teams and look for large differences in how often players lose.',
      ],
      [
        '23b',
        'AI flags & partner safety',
        60,
        'We check that moves requiring a partner appear in battles where a partner is present. In Doubles we also test whether the trainer avoids attacks that would knock out its own teammate.',
      ],
    ],
  },
];

export const trials: [string, string, string][] = [
  [
    'Does the attack work on this particular opponent?',
    'Across 62 milestones we check 216 proposed builds. The opponent side expands to 82 variants and phases once we account for different teams and battle conditions. We check starter branches, partners and both sides of multi battles.',
    'Name the attacker, move and target. Apply the target’s form, ability and held item, then consider priority and the reply. Mold Breaker can let Earthquake hit through Levitate. An Air Balloon still keeps the target off the ground. A type chart alone would miss the difference.',
  ],
  [
    'Can you afford the journey in every season?',
    'Carry the wallet, used pickups, reusable machines and levels already earned from fight to fight. Run the two Johto paths together, keeping Falkner, Bugsy, Whitney and Pryce, Clair in order. There are ten ways to interleave them. Include or skip optional fights and repeat in four seasons for 80 campaign runs.',
    'We allow an average of 20 levels earned in battle per planned team slot over the journey. We also check for spikes. Add the extra levels across the team at one stop. The ceiling is 155, with tighter regression limits of 110 for Will and 60 for Red. These are totals across teammates, never an individual level cap.',
  ],
  [
    'What if three teammates faint permanently?',
    'At 26 postgame checkpoints per season we start a separate recovery test. Replace three members without earning any more experience from trainers. Pay for balls, equipment and the missing levels at ₽1,200 per Rare Candy.',
    'Then try consecutive losses. Keep enough money at the end of the route to rebuild Lucario, Sigilyph and Kommo-o in succession. The first test asks whether one setback is recoverable. The second catches plans that spend the same savings three times.',
  ],
  [
    'Can the same six finish a League?',
    'Lock six Pokémon, their moves and their equipment before entering. Allow no shopping between rooms. Check for a super-effective answer to each of 56 opposing slots across the two Unova lineups and 30 at Indigo. Account for immunities and flag incoming attacks that hit a fourfold weakness.',
    'Repeat in every season and budget for the costliest single replacement. Across the whole team the regression limits are 82 earned levels for Unova and 95 for Indigo. A coverage check can show you have a move for every target. It cannot guarantee that its user survives until the final room.',
  ],
  [
    'How do we know the tests catch mistakes?',
    'We deliberately break a copy of the data. Move a required evolution beyond its deadline, remove an item’s last source or give a proposed answer a move it cannot learn. The test must catch the intended mistake. We also alter copies of the built game, including a TM compatibility bit and a trainer party, to test the reader.',
    'After a fix we repeat the affected case and the clean run. Then we check the guide against the game. For playtesting, the questions are different. Could you spot the threat, find the alternative without a spreadsheet and explain what you would try after a loss?',
  ],
  [
    'How can I reproduce the checks?',
    'With the project and the Vol. I Boundless Black 2 ROM set up, run make validate-unwritten-base for the proposed edits. Run make audit-unwritten-base and make audit-items to inspect the balance and inventory reports. Check that each command succeeded before reading its output. An older report can survive a failed run.',
    'Build with make 3ds-unwritten. Run make test-unwritten-base for the regression cases, make verify-unwritten-base to read back the game, make audit-design to compare the design with the result and make verify-docs to check the guide. Follow the evidence links below for the rules and test cases.',
  ],
];

export const doctrine = {
  heading: 'How we test balance',
  intro:
    'Suppose a reviewer says a fight is fair because you can catch a counter nearby. We try to disprove that claim. Can you reach the grass in winter? Can the catch learn the move before the cap? If it needs your only stone, what happens to the rest of the team?',
  outcomes: [
    [
      'Stop the build',
      'An impossible move, a broken evolution or a climate violation fails validation. Fix the data before building.',
    ],
    [
      'Investigate a warning',
      'A warning names the rule, location and reason. Validation can finish. The clean regression test requires zero outstanding warnings and zero open item findings.',
    ],
    [
      'Record a decision',
      'Change the game, correct the calculation or document why an exception fits this case. Keep the evidence with the finding so the next change can challenge it.',
    ],
  ],
  chart: 'Roxie · How much does the ability matter?',
  caption:
    'We assume you encounter one Pokémon in ordinary grass in each named area and have an equal chance of getting either regular ability. Each bar uses the outer yard of Virbank Complex, Floccesy Ranch and Route 20. The only change is what counts as a usable catch.',
  odds: [
    ['Any suggested species', 77.69],
    ['Exact ability in the plan', 53.17],
    ['Any ability that still works', 68.12],
    ['With the free Ability Capsule', 77.69],
  ] as const,
  takeaway:
    'Insisting on the exact ability rules out some perfectly usable catches. For the others, the free Capsule can switch the normal ability. We count it only once and only after you can pick it up.',
  audit: 'The 25 balance checks',
  scope:
    'We use 25 automated checks to test the 23 design rules. The numbers count records examined in the December 2026 audit. One fight can appear in several checks. Open a group to see what we measure and when we investigate.',
  scenarios: 'Putting a whole run to the test',
  links: [
    ['Opening checkpoints', 'data/unwritten/base/checkpoints.json'],
    ['Trainer tactics by party slot', 'data/unwritten/base/route_tactics.json'],
    ['Multi-hit move rules', 'data/unwritten/base/move_hits.json'],
    ['Encounter and loss tests', 'tools/unwritten/base_checkpoints.py'],
    ['Balance thresholds', 'data/unwritten/base/balance_policy.json'],
    ['Matchup checks', 'tools/unwritten/base_matchups.py'],
    ['Item sources', 'docs/unwritten/reference/ITEM_OBTAINABILITY.md'],
    ['Campaign tests', 'tests/nds/test_unwritten_balance.py'],
    ['Regression tests', 'tests/nds/test_unwritten_gates.py'],
    ['Team design audit', 'tools/unwritten/team_design.py'],
    ['Unwritten trilogy curriculum', 'data/unwritten/curriculum.json'],
    ['Unwritten 3-Act level curve', 'data/unwritten/level_curve.json'],
    ['Unwritten trilogy validator', 'tools/unwritten/validate_unwritten_trilogy.py'],
    ['Game verification', 'tools/nds/verify_rom.py'],
  ],
};
