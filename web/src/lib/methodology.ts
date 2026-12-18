// Historical snapshots from docs/REDUX_PHILOSOPHY.md §1 and
// docs/legacy_research/BALANCE_AUDIT.md, “Outcome of the first review”.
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
  { name: 'Unova', trainers: 740, slots: 1923, items: 202 },
  { name: 'Johto', trainers: 253, slots: 613, items: 83 },
];

export const laws = [
  [
    'Start with the milestone',
    'Give the boss a plan and an ace. Work backward to the last town, the routes and the trainers who can introduce that plan.',
  ],
  [
    'Teach, equip, test',
    'Show a tactic, offer at least three ways to answer it, then put it to work in the major fight. Check the answers against what you can reach before entering.',
  ],
  [
    'Keep losses understandable',
    'Keep one-hit knockout moves, evasion tricks and luck-based items such as Quick Claw off opposing teams, including facility sets. You can still use your own finds.',
  ],
  [
    'Give every slot a job',
    'A resist Berry can buy one turn to strike back. Check that moves, abilities and items work together. Light Clay needs a screen to extend.',
  ],
  [
    'Save the spotlight for the ace',
    'Keep the signature Pokémon in the final slot and give it a level advantage within the cap. Clay should still be the fight where you remember Excadrill.',
  ],
  [
    'Let players earn Mega power',
    'Connect a boss’s Mega Evolution to the stone reward. Check when the stone becomes available so the reward still means something.',
  ],
  [
    'Build for the battle AI',
    'Check what the opponent can actually do with a set. A pivot needs a teammate to switch to. In Doubles, pair Discharge with an ally that can safely take it.',
  ],
  [
    'Give each habitat an identity',
    'Limit early wild power and crowded encounter tables. Check seasons, forms and catch odds. A rare discovery can be exciting until it becomes the only way forward.',
  ],
  [
    'Protect access to items',
    'Preserve unique finds and keep everyday shops easy to browse. Price a solution against money you could earn before the fight, excluding the prize for winning it.',
  ],
  [
    'Balance the whole evolution line',
    'Look at stats, types, abilities, moves and evolution timing together. A useful attack during the middle stage can do more for a late bloomer than extra power at its final evolution.',
  ],
  [
    'Keep the journey brisk',
    'Check each region separately. Average 2.2 to 2.8 Pokémon per regular trainer, limit held items to 15% of slots and save full teams of six for bigger occasions.',
  ],
  [
    'Tune each difficulty',
    'Adjust individual strengths (IVs), training (EVs) and natures by mode. Easy leaves more room for mistakes. Challenge can concentrate training in the stats a particular strategy needs.',
  ],
  [
    'Keep Redux separate',
    'The base game supplies engine changes, quality-of-life options and the optional Nuzlocke rules. Redux changes the data those systems read, so the base edition can keep its own balance.',
  ],
];
