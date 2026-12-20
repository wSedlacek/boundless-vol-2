// Counts describe rows in the December 2026 balance report. Ordered strictly by the 23 design laws.
export const audits: { title: string; rows: [string, string, number, string][] }[] = [
  {
    title: 'Difficulty & mode integrity',
    rows: [
      [
        '4',
        'Distinct Challenge teams',
        60,
        'Verify every Challenge route variant changes actual moves or held items without swapping which trainer you meet on the map, rejecting identical loadouts even when move order or IVs differ.',
      ],
    ],
  },
  {
    title: 'Wild ecology & habitat quality',
    rows: [
      [
        '9d',
        'Encounter recruitment cost',
        5136,
        'Combine repeated slots per species and form across every method and season. Report average and 90%-confidence rolls, and review odds below 5% or 5% finds with a catch rate of 45 or less.',
      ],
      [
        '9e',
        'Replacement training gap',
        271,
        'Start from each species’ best catch level and growth curve. Flag ordinary pools with nothing within ten levels of the cap and compare replacement experience needs against the next stretch.',
      ],
      [
        '10a',
        'Climate & habitat placement',
        864,
        'Check each form against its climate in every active season. Alolan Vulpix needs outdoor winter or a frozen habitat; climate violations fail validation while softer preferences are reviewed separately.',
      ],
      [
        '10e',
        'Local habitat identity',
        420,
        'Aim for three local families and 60% habitat-aligned ordinary grass odds, keep at least 60% of spring families across seasons and review neighboring routes with 60% or more family overlap.',
      ],
      [
        '10f',
        'Species & role diversity',
        864,
        'Count evolutionary relatives together. Review ordinary grass with fewer than three families, two type pairs or two battle roles, and stop any single family from taking half the encounter odds.',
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
        'Price recommended equipment and two Poké Balls using money earned before the fight (including a quarter of optional income and a ₽2,000 stretch reserve), plus a separate Rare Candy cap budget.',
      ],
      [
        '12e',
        'Exploration reward value',
        186,
        'Trace every scripted trainer reward and edited pickup to its map location and compare it against earlier shop stock costing ₽1,000 or less so long detours always pay off.',
      ],
      [
        '13d',
        'Milestone team preparation',
        62,
        'Join every boss’s incoming cap and ace to the exact recruiting area, season, method, evolution, ability, moves and equipment. Verify TM timing and compatibility before entering the fight.',
      ],
      [
        '13e',
        'Line & Mega discovery timing',
        1110,
        'Track first family sightings, captures, evolutions, first 60-power level-up attacks and story Mega Stones. Review delays over three stretches or stones arriving before their holder.',
      ],
      [
        '13f',
        'Independent answer parties',
        62,
        'Assemble three distinct accessible families per boss within the actual wallet, seeking two common low-cost lines and a simple plan for ₽10,000 or less while charging consumables once and sharing reusable TMs.',
      ],
    ],
  },
  {
    title: 'Opponent plans, routes & battle formats',
    rows: [
      [
        '15b-ii',
        'Held-item purpose',
        745,
        'Power Herb needs a charge move it accelerates and Light Clay needs a screen; mismatches fail validation. Also verify weather rocks, Terrain Extender setters and White Herb stat drops.',
      ],
      [
        '15d',
        'Team synergy plan',
        82,
        'Verify every boss variant and phase has a clear starter move or ability and a teammate that benefits, checking AI settings, competing weather and abilities lost on Mega Evolution.',
      ],
      [
        '15e',
        'Strategy mix & setup band',
        82,
        'Count setup, hazards, weather, terrain, screens, pivots, status, speed control, priority, recovery and ally support. Target 30–35% setup slots on Unova Gyms (measured 32.4% Normal, 31.8% Challenge).',
      ],
      [
        '15f',
        'Threat-response coverage',
        288,
        'Scan opposing moves, abilities and items against 15 threat classes and verify each has a reachable counter, reserve or legal move swap.',
      ],
      [
        '18a',
        'Route checkpoints & lessons',
        7,
        'Compare planned route lessons (Route 4 Doubles, Route 7 Triples and Rotation) against compiled trainer teams, battle formats and optional prizes.',
      ],
      [
        '18b',
        'Intact Challenge tactics',
        60,
        'Verify every marked Challenge route team keeps its recognizable plan, two counterplay responses, key move slots and a damaging move on every member.',
      ],
      [
        '18c',
        'Consecutive fight budgets',
        62,
        'Separate optional detours from story milestones, keep tag partners distinct from consecutive opponents and carry health across back-to-back scripted fights.',
      ],
      [
        '19a',
        'Upfront prize visibility',
        60,
        'Match every tough trainer to its overworld map and guide chapter and read trainer-header victory prizes separately so players can weigh each detour beforehand.',
      ],
      [
        '19b',
        'Multi-battle format lessons',
        12,
        'Verify every Double, Triple and Rotation teaching battle against its compiled trainer header, ready partner count and original map trigger.',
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
        'Check Cheren, Roxie and Burgh across all four seasons (requiring 4, 5 and 8 distinct named areas respectively), counting each named location once and counting the starter toward party size only.',
      ],
      [
        '20b',
        'Backup counter sources',
        248,
        'Group verified direct-damage answers against each miniboss lead by named area in every season and report how many independent sources remain after losing one location.',
      ],
      [
        '21',
        'Post-loss Gym reliability',
        12,
        'Measure seasonal counter odds with full access versus removing the strongest area: 65.24% to 36.80% before Cheren, 63.45% to 26.90% before Roxie and 61.53% to 38.44% before Burgh.',
      ],
      [
        '22',
        'Opening-stretch stress tests',
        6,
        'Compare matched first-catch draws across all three starters, their own Shauna teams and all 60 marked Challenge teams, flagging abnormal wipe swings or starter gaps.',
      ],
      [
        '23b',
        'AI flags & partner safety',
        60,
        'Check compiled battle settings before relying on partner moves, rejecting partner-only moves in Singles, verifying Doubles AI flags and blocking unsafe spread moves.',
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
    'These 25 automated audit checks sit under the 23 design laws. The numbers count records examined in the December 2026 audit. One fight can appear in several checks. Open a group to see what we measure and when we investigate.',
  scenarios: 'Putting a whole run to the test',
  links: [
    ['Opening checkpoints', 'data/redux/checkpoints.json'],
    ['Trainer tactics by party slot', 'data/redux/route_tactics.json'],
    ['Multi-hit move rules', 'data/redux/move_hits.json'],
    ['Encounter and loss tests', 'tools/redux/redux_checkpoints.py'],
    ['Balance thresholds', 'data/redux/balance_policy.json'],
    ['Matchup checks', 'tools/redux/redux_matchups.py'],
    ['Item sources', 'docs/redux/ITEM_OBTAINABILITY.md'],
    ['Campaign tests', 'tests/nds/test_redux_balance.py'],
    ['Regression tests', 'tests/nds/test_redux_gates.py'],
    ['Game verification', 'tools/nds/verify_rom.py'],
  ],
};
