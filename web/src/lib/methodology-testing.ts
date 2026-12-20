// Counts describe rows in the December 2026 balance report. Each check counts a different unit.
export const audits: { title: string; rows: [string, string, number, string][] }[] = [
  {
    title: 'Can you find and train a replacement?',
    rows: [
      [
        '8z',
        'Habitat',
        864,
        'Check each form against the climate in every active season. Alolan Vulpix needs outdoor winter or a frozen habitat. A climate violation blocks validation. We review softer habitat preferences separately.',
      ],
      [
        '8aa',
        'Local identity',
        420,
        'Aim for three local families and 60% of ordinary grass odds matching the habitat. Keep at least 60% of spring families in each season. For neighboring areas, divide shared families by all distinct families across both. Review overlap of 60% or more and look for a local discovery. Record any unclassified share.',
      ],
      [
        '8ab',
        'Diversity',
        864,
        'Count relatives together. Review ordinary grass with fewer than three families, two type combinations or two battle roles. Flag one family taking half the odds. A fast physical attacker and a bulky special attacker give a new team different options.',
      ],
      [
        '8ac',
        'Recruitment',
        5136,
        'For each method and season, combine repeated slots for the same form. Report the average rolls and the rolls needed for a 90% chance of seeing it. Review odds below 5%, plus 5% finds with a catch rate of 45 or less. Waiting for shaking grass and successfully throwing a ball are separate costs.',
      ],
      [
        '8ad',
        'Replacement',
        271,
        'Start at the best catch level and use the species’ own growth curve. Flag ordinary pools with nothing within ten levels of the cap. Compare the experience needed by a proposed answer with what the next stretch offers. Even this optimistic starting point can expose a grind.',
      ],
    ],
  },
  {
    title: 'Can you put the team together in time?',
    rows: [
      [
        '2d-ii',
        'Preparation',
        62,
        'For each boss, join the incoming cap and opposing ace to the exact recruiting area, season, method, evolution, ability, moves and equipment. Check when the TM arrives and whether this form can use it. Riolu cannot recall Lucario’s Aura Sphere before evolving.',
      ],
      [
        '2e',
        'Discovery',
        1110,
        'Track the first family sighting, direct capture, possible evolution, first 60-power level-up attack and story Mega. Review delays over three stretches, stones that arrive before a holder and attacks that arrive too late. A support Pokémon can earn its place before it deals much damage.',
      ],
      [
        '2f',
        'Independent answers',
        62,
        'Try combinations of three different accessible families. Seek two common choices without scarce costs, a simple plan for ₽10,000 or less and a tactical alternative. Charge for each consumable, count each pickup once and let compatible teammates share a reusable TM. Apply the actual wallet limit too.',
      ],
    ],
  },
  {
    title: 'Does the opponent have a working plan?',
    rows: [
      [
        '4f-ii',
        'Item purpose',
        745,
        'Power Herb needs a move it can accelerate. Light Clay needs a screen. Either mismatch fails validation. For weather rocks and Terrain Extender, check who starts the effect. For White Herb, ask which stat drop it repairs.',
      ],
      [
        '4g-ii',
        'Team plan',
        82,
        'For every variant or phase, find the move or ability that starts the plan and the teammate who benefits. Check AI settings, competing weather and whether a key ability disappears on Mega Evolution. Document cases where one member does both jobs.',
      ],
      [
        '4h',
        'Strategy mix',
        82,
        'Count setup, hazards, weather, terrain, screens, pivots, status, speed control, acceleration, priority, recovery and ally support. Our target for boosting moves is 30–35% of Unova Gym team slots. The audit measured 32.4% on Normal and 31.8% on Challenge.',
      ],
    ],
  },
  {
    title: 'Can you respond with what you have?',
    rows: [
      [
        '11d',
        'Threats',
        288,
        'Scan moves, abilities and held items against 15 kinds of threat. For each one, name a counter, verify a reserve or show a legal move swap. A TM on a shelf helps only if a reachable teammate can learn it.',
      ],
      [
        '11e',
        'Purchasing power',
        10,
        'Price the equipment and two balls using money earned before the fight. The model includes a quarter of optional income and reserves ₽2,000 per stretch. Run a separate calculation for buying enough Rare Candies to reach the cap where shops sell them.',
      ],
      [
        '11f',
        'Exploration',
        186,
        'Trace each scripted trainer reward and edited pickup to its location. Compare it with earlier stock costing ₽1,000 or less. A long detour for a cheap item deserves a second look. Record missing or unidentified rewards so they cannot disappear from the comparison.',
      ],
    ],
  },
  {
    title: 'What happens if you lose a catch before a Gym?',
    rows: [
      [
        '14',
        'Route checkpoints',
        7,
        'Compare the planned lessons with the trainer data. Route 4 uses Doubles, while Route 7 introduces Triple and Rotation battles. Check that the teams fit their formats and that optional prizes reach the game.',
      ],
      [
        '15',
        'Distinct locations',
        12,
        'Check three Gyms in four seasons. Count each named area just once, even when it has several encounter tables. The starter counts toward party size only.',
      ],
      [
        '16',
        'Answers after a loss',
        12,
        'The chance of a usable answer drops from 65.24% to 36.80% without the Ranch before Cheren, from 63.45% to 26.90% without Virbank Complex before Roxie, and from 61.53% to 38.44% without Relic Passage before Burgh. Each test removes just one location.',
      ],
    ],
  },
  {
    title: 'How do Challenge teams change a run?',
    rows: [
      [
        '17',
        'Keep the tactic intact',
        60,
        'Each Challenge team needs a recognizable plan and two ways to respond. Check the species, moves, abilities and held items that support the advice in each party slot.',
      ],
      [
        '18',
        'Budget for consecutive fights',
        62,
        'Separate optional detours from story milestones and record battles that run together. Keep tag partners separate from consecutive opponents.',
      ],
      [
        '19',
        'Give Challenge its own teams',
        60,
        'Change moves and held items without changing which trainer you meet. Check selection in all modes. Reject identical moves and items even if the move order differs.',
      ],
      [
        '20',
        'Find a second source',
        248,
        'Check how many different places supply a recommended answer in each season. Group verified answers by named area and list their roles.',
      ],
      [
        '21',
        'Show the prize',
        60,
        'Let players weigh the reward before taking on a detour. Check each NPC script on its expected map and match the trainer to a guide chapter.',
      ],
      [
        '22',
        'Teach battle formats',
        12,
        'Introduce a format with a team that can use its extra positions. Read the battle format from the compiled trainer header.',
      ],
      [
        '23',
        'Measure the opening stretch',
        6,
        'Compare the same first catches across starters and difficulties before changing a team. Use the starter’s own Shauna team. Keep mixed endings separate. Track losses by opponent. Replay the 60 marked teams with matched catches and check for difficulty changes in both directions.',
      ],
      [
        '24',
        'Check what the AI can use',
        60,
        'Check the battle settings before relying on a partner move. Reject partner-only moves in Singles and check the Doubles AI flag.',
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
    'With the project and the Layer 1 Boundless Black 2 ROM set up, run make validate-redux for the proposed edits. Run make audit-redux and make audit-items to inspect the balance and inventory reports. Check that each command succeeded before reading its output. An older report can survive a failed run.',
    'Build with make redux. Run make test-redux for the regression cases, make verify-redux to read back the game, make audit-design to compare the design with the result and make verify-docs to check the guide. Follow the evidence links below for the rules and test cases.',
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
    'One ordinary grass encounter per named area, with both normal ability slots equally likely. Each bar uses the outer yard of Virbank Complex, Floccesy Ranch and Route 20. The only change is what counts as a usable catch.',
  odds: [
    ['Any suggested species', 74.42],
    ['Exact ability in the plan', 46.64],
    ['Any ability that still works', 63.45],
    ['With the free Ability Capsule', 74.42],
  ] as const,
  takeaway:
    'Insisting on the exact ability rules out some perfectly usable catches. For the others, the free Capsule can switch the normal ability. We count it only once and only after you can pick it up.',
  audit: 'The 25 balance checks',
  scope:
    'These checks sit under the 24 laws. The numbers count records examined in the December 2026 audit. One fight can appear in several checks. Open a group to see what we measure and when we investigate.',
  scenarios: 'Putting a whole run to the test',
  links: [
    ['Opening checkpoints', 'data/redux/checkpoints.json'],
    ['Trainer tactics by party slot', 'data/redux/route_tactics.json'],
    ['Multi-hit move rules', 'data/redux/move_hits.json'],
    ['Encounter and loss tests', 'tools/redux/redux_checkpoints.py'],
    ['Balance thresholds', 'data/redux/balance_policy.json'],
    ['Matchup checks', 'tools/redux/redux_matchups.py'],
    ['Item sources', 'research/notes/legacy/ITEM_OBTAINABILITY.md'],
    ['Campaign tests', 'tests/nds/test_redux_balance.py'],
    ['Regression tests', 'tests/nds/test_redux_gates.py'],
    ['Game verification', 'tools/nds/verify_rom.py'],
  ],
};
