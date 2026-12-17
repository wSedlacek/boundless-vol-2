# Redux balance audit

Run `make audit-redux` from the repository root. A successful run writes
`build/redux_balance.json`. Check the command's exit status before reading the
file. A failed run leaves the last successful report in place. The ordinary
`make validate-redux` gate runs the same checks without writing a file.

The [Heartfelt Gold and Unbound comparison](UNBOUND_HEARTFELT_STATS.md)
and [preparation notes](PREP_WINDOW_LEARNINGS.md) motivate two questions.
When can a player actually use a discovery? When a team creates a threat,
what can the player bring to answer it? Heartfelt's early stone and delayed
evolution illustrate the first. Unbound's field effects illustrate how
a familiar type matchup can fail the second. The thresholds below are
Boundless design choices. The audit does not import either hack's teams.

## Enforcement

These 14 sublaws sit under the existing 13-law doctrine. The suffixes on
2d, 4f and 4g preserve existing identifiers. Objective climate violations,
unusable Power Herb or Light Clay sets, missing required configuration and
existing doctrine errors block validation. The other measurements produce
review notes. Each warning includes a law, location and reason. The validator can pass with open advisories. The regression suite requires
a clean baseline.

| Law | What the audit checks |
| --- | --- |
| 8z Habitat | Apply the existing hard climate rules per species and form to active seasons. Ponyta is unrestricted. Slugma needs a fire habitat. Alolan Vulpix needs outdoor winter or a frozen area. Report additional specialist preferences separately. |
| 8aa Local identity | Aim for 60% of ordinary grass odds and three families matching the habitat. Keep a locally distinct family, under 60% Jaccard overlap on surveyed edges and at least 60% of spring families in each other season. Leave unresolved habitat shares visible. |
| 8ab Diversity | Collapse relatives, measure type pairs, repeated family slots and physical, special, fast and bulky profiles. Review ordinary grass with fewer than three families, fewer than two roles or type pairs, or a family taking at least half the odds. |
| 8ac Recruitment | Sum duplicate species/form slots within each method and season. Report mean and 90th-percentile rolls and catch rate. Flag odds under 5% and 5% slots with catch rate at most 45. Phenomenon activation and ball success are separate. |
| 8ad Replacement | Use the recruit's growth curve from its best level roll to the cap. Flag ordinary pools without a recruit within ten levels and answers exceeding estimated segment EXP. |
| 2d-ii Preparation | Join each incoming cap and team ace to the designated wild source, method, season, evolution path, level moves, compatible available machines, pickups, prices and ability evidence from Law 2. Flag missing prerequisites. |
| 2e Discovery | Track first family, direct capture, structural evolution, first 60-power level attack and story Mega availability. Review gaps over three splits, stones without timely holders and delayed attacks. Support sets can justify a delay. |
| 2f Independent answers | Seek three simultaneous tier 1–2 families, two common families without scarce costs, a simple line costing at most ₽10,000 and a tactical alternative. Enumerate combinations against pickup quantities. Reusable machines do not consume copies. |
| 4f-ii Item purpose | Require an accelerated move for Power Herb and a screen for Light Clay. Review weather rocks, Terrain Extender and reactive White Herb use alongside existing Law 4d compatibility checks. |
| 4g-ii Team plan | Check each published variant against its declared primary plan, enabler, distinct teammate payoff, competing weather and AI scoring flags. A self-contained combo can merit an exception. |
| 4h Strategy mix | Count setup, hazards, weather, terrain, screens, pivots, status, speed control, acceleration, priority, recovery and ally support per team. Compare Unova gym setup slots by mode with the proposed 30–35% band. |
| 11d Threats | Match observed moves, abilities and held items against 15 threat policies. Look for a candidate, a verified reserve or a move substitution. Stock alone cannot pass. A missing match calls for research into other legal builds. |
| 11e Purchasing power | Compare item and two-ball costs with modeled prior income. Report a separate candy-to-cap scenario where stocked. No fight funds its own preparation. |
| 11f Exploration | Compare scripted trainer rewards and edited pickups with earlier cheap stock at ₽1,000 or less. Record location, peak opposing level or pickup purpose. Flag missing, unrecognized or potentially redundant rewards. |

## Outcome of the first review

The first report raised 1,040 advisories. The current report covers 864
method and season pools, 5,136 species and form entries, 62 milestones,
214 answers and 82 battle variants and phases. The ROM-backed baseline test requires
zero open advisories. It also checks that an earlier Garchomp deadline or a
fictional Roselia attack reopens the finding.

A finding can lead to a game change, a correction to the model or a
documented exception. The report keeps the evidence in `laws` and
`resolutions`. Counts below refer to the original findings. A seasonal
slot, a second method and a second battle mode each count separately.

| Original findings | Changes and evidence |
| --- | --- |
| 16 specialist, 48 local identity, 8 diversity | Revised water and land pools, preserved spring families through seasonal changes and checked cave and ruin classifications. The one-family exception at the Ruins of Alph requires a pure Unown puzzle pool. Route 6 keeps Alolan Vulpix and Alolan Sandshrew at 5% each in winter. |
| 498 recruitment | Raised 99 catch-rate entries to 60 and redistributed rare slots. A sub-5% slot needs a 5% alternative. A low-catch-rate 5% slot needs at least 10%. The audit records 299 alternatives with the same form, compatible season, accessible method split and a level within cap. The odds measure rolls within that method. |
| 216 training | Raised selected wild levels without crossing regional ceilings. For 24 answers the model carries earned levels across splits, stopping at each cap. The follow-up checks three common families in 118 pools and treats the Unown puzzle separately. |
| 6 preparation, 31 independent answers | Added Protector and Whipped Dream in Driftveil, Electirizer and Magmarizer in Undella and Dubious Disc in Opelucid. Two fights needed Electirizer. Earlier free pickups and repeatable stock reduce contention. Updated the documented builds to use available moves. |
| 79 development | Checked actual ancestors, optional grottos, support moves and earlier evolution items. The [development schedule](../../data/redux/development_windows.json) names each reviewed parent, attack, evolution condition and deadline. For example, Gabite can learn Dragon Claw while waiting for level 48 in split 7. Garchompite remains an early discovery. |
| 2 team plans, 2 setup shares, 92 threat matches | Ghetsis has a second status source for Hex. The Sewers pair uses physical and special attacks, with rain still tested independently. Gym setup shares are 32.4% Normal and 31.8% Challenge. The report separates the published kit, legal substitutions, available items and reserve catches. Rookidee learns Taunt by level 11. |
| 1 purchasing power, 41 exploration | The lowest-paying pair of Alder pupils contributes ₽360 before Cheren. Revised field rewards, classified non-shop rewards and retained Lt. Surge’s three free Pecha Berries for separate holders before Roxie. |

## Follow-up on the twelve design findings

The [original audit](REDUX_DESIGN_AUDIT.md) records the earlier build. Run `make audit-redux audit-items` and `make test-redux` after editing the data. The [preparation checks](../../tools/redux_preparation.py) and [balance audit](../../tools/redux_balance.py) use the simulated patched tables. Run `make audit-design` for the [compiled design cross-check](../../tools/audit_redux_design.py) after rebuilding to compare inventory and arrival moves with the ROM.

| Finding | Change and regression evidence |
| --- | --- |
| 1. Opponents | Three tag fights combine both opposing parties. Each of the two Hugh fights enumerates three mutually exclusive starter branches. Missing or swapped IDs fail validation. |
| 2. Shops | The guide and economy use the same clerk directory. The validator checks clerk IDs, opening splits and essential stock. Counter 24 contributes nothing. Mall Nine 3F carries TM158, TM177 and TM189. Both counts of affordable story machines are 140. The inventory check cannot establish that every clerk is reachable in live play. |
| 3. Cost | Each opening pair pays ₽360. Count one pair, reserve three shared Route 19 balls and charge two balls per new catch. The four seasonal ledgers carry trained recruits, machine purchases and consumed pickups through all 62 windows. Optional move swaps are validated separately. The ledger assumes no losses, no starting cash and 25% optional trainer income. |
| 4. Progression | The guide separates training targets from mode ceilings. The test enumerates all 120 Act II permutations and checks each badge position. Each leader's preparation must work at the first possible cap. No split-9 pickup funds a solution. Postgame cash remains a conservative snapshot of earlier income. These tests do not traverse story scripts or measure every scaled enemy in battle. |
| 5. Seasons | Each milestone needs three independent families in each fixed season. Clair uses the indoor Dragonspiral source. Zinzolin, Karen and Hilbert have additional year-round options. |
| 6. Advice | Validate typed roles against the actual form, reject five-move sets and flag ally-only moves in singles. Both core and optional machines must be compatible and available. |
| 7. Identity | All 270 ordinary grass pools outside the Unown puzzle have full classification, at least 60% aligned odds and three aligned families. The form-specific snow and heat rules remain independent. |
| 8. Arrival | Check the last four eligible level moves for every active wild level. Only Ditto, Magikarp and Smeargle may lack a powered move. This approximates native move assignment. |
| 9. Replacements | In each distant non-puzzle pool, price three different common families from their low rolls using the actual ball and candy prices. Rare Candy costs ₽1,200. Each recovery case has its own budget. It does not simulate repeated losses. |
| 10. First encounters | Group floors by ROM location name. For each season, take the best ordinary grass floor per area and calculate the chance of at least one recommended recruit assuming independent first rolls. Roxie has a 65% Virbank Complex roll and a 10% Floccesy Ranch roll for Psyduck. Together they give a 68.5% chance of at least one option. Seventeen concentrated windows require advice. This excludes failed captures, duplicate rerolls, gifts, statics and earlier deaths. |
| 11. Threats | All 288 matches require a candidate, reserve or move option. Boots protect their holder. A grounded Poison switch only clears Toxic Spikes. A match alone cannot prove a safe sequence against every setter. |
| 12. AI | The host test checks Aqua Step's Speed projection at 100 against 120. The [FAQ](BATTLE_AI_PLAYER_FAQ.md) describes information by mode, switching randomness and forecast assumptions. |

## How to reproduce a finding

```sh
make audit-redux
jq '.resolutions[] | select(.where == "Garchompite")' build/redux_balance.json
jq '.laws["2f"][] | select(.boss | contains("Clemont"))' build/redux_balance.json
jq '.laws["8ac"][] | select(.source == "enc_107/winter/grass")' build/redux_balance.json
```

Edit [policy](../../data/redux/balance_policy.json) for thresholds and
scenario assumptions. Extend [habitats](../../data/redux/habitats.json)
with surveyed neighbor pairs and [species profiles](../../data/redux/species_ecology.json)
with exact names and optional `:form` suffixes. Missing preferences stay
unclassified. Add primary plans by Normal trainer ID and threat rules in
[battle strategies](../../data/redux/battle_strategies.json). The
[implementation](../../tools/redux_balance.py) uses the validator's patched
tables. Run `make test-fast` and the ROM-backed gate tests after edits.

### Limits of the evidence

- The neighbor graph is partial. Every ordinary grass slot has a habitat profile. Stats approximate roles.
  Within-method rolls exclude walking time and phenomenon generation. A higher
  percentage in shaking grass may still take longer in real time.
- Evolution dates are earliest structural estimates. Friendship, location,
  trades, move ordering, seasonal access and within-split travel can delay
  them. The model uses Linking Cord for ordinary trades and tracks held
  trade items separately. Johto shares split 9 with stage estimates for wild
  levels. The [tutor and field TM inventory](PREP_WINDOW_MEGA_AND_MART_AUDIT.md)
  still needs script evidence. A missing source is an open question.
- The individual training estimate assumes one participant at equal levels receiving a quarter of
  the route trainer EXP pool. Cash uses the cheapest opening pupil pair for Cheren, then the configured Normal battles and
  25% of prior route payouts, less ₽2,000 per prior split. It excludes sales,
  starting money and purchases outside the reserve. The campaign ledger carries purchases forward within each season. A shared pickup can only serve as many simultaneous lines as
  there are copies. Capture and candy costs are scenarios.
- Plan tags and threat matches cannot establish AI turn order, damage or
  survival. A cheap repeat reward can still be valuable in quantity.
  The event inventory comes from documented trainer events and edited
  ground items. It does not cover every script.


## First contact and battle context

Run `make audit-design` after building Redux. The balance report in
`build/redux_balance.json` distinguishes a suggested level, the level used to
check the set, the opposing ace and each mode's incoming cap.

- **Dawn and Colress.** Test moves, evolutions, purchases and experience before the road opens. Dawn’s sets work by 18, with Lechonk ready at 16. Colress’s work by 24. Only the southern stretch of Route 4 is added to the pre-Colress sources. The seasonal ledger evaluates these encounters first within their respective splits.
- **Money and replacements.** Exclude unused parties, partner payouts and duplicated starter choices. The modeled budget before Roxie is ₽1,841. Each of 26 postgame milestones also has four separate seasonal checks that fund three fresh recruits with balls, equipment and Rare Candies, without trainer experience. These are independent recovery scenarios. The running campaign ledger tracks purchases separately.
- **Battle order.** Driftveil’s harbor fight uses caps 41 and 44. The later Frigate fights use 57 and 61. Both follow-up Shadow Triad battles and Lysandre’s second phase have independent threat checks. A solo phase can supply its own payoff. Mega abilities contribute weather and both forms contribute defensive types.
- **Teaching.** Each trainer preview names a move shared with the upcoming opponent. Diantha instead has a pre-battle dialogue reference. The validator checks trainer stage, level, named opponents and equipment. The packaged guide has an additional check for stale claims. A shared move cannot prove that a player will see it used.
- **Fallbacks.** The first-encounter calculation groups floors by location. Thin coverage requires a player tip. Hazard removal has separate family and area checks. Ghosts block Rapid Spin and Steel blocks Mortal Spin. Priority checks identify the user and move, combine both defending types and label conditional protection separately.
- **Pacing.** The report separates trainer roles by split and groups direct NPC references by ROM map name. Route 6 has eight such battles with 16 opponents, one setup user, two status users and no held items. Scripted battles and mutually exclusive paths can change what a player actually faces.

These checks model access and cost. They do not reconstruct every story flag,
measure actual AI choices or establish how difficult a blind run feels.

## Tactical review and regression coverage

The validator checks 82 actual battle variants and phases. Only tag
partners share a roster. A recommendation applies to every variant unless
it explicitly names the phases of a consecutive battle. All 214 solutions
explain a role. The data contains 207 super-effective attack and target
pairs, three neutral attack pairings and seven support sets. Each attack
must be in the proposed set and reach the named opponent in the expected
form. Each support move must be a listed status move discussed in the role.
A 4× incoming coverage
move disqualifies the pairing. Synchronoise needs a shared type. Fluffy
Bewear calls for a special attack. These tests describe offensive coverage.
They cannot establish a safe switch, a knockout or which move the AI will pick.

- **Koga.** Chimecho uses Extrasensory against Crobat and Mega Beedrill, and Flash Cannon against Glimmora. Physical Steel moves can trigger Toxic Debris.
- **Whitney.** Lucario uses Aura Sphere against Rocky Helmet Bewear and Meteor Mash against Clefable. Annihilape pressures Miltank and Primarina handles Mega Lopunny after safe entry. The checks require physical and special options.
- **Red.** Rampardos threatens Mega Charizard Y, Lanturn pressures Blastoise and Kommo-o targets Snorlax. The audit rejects Rhyperior against Blastoise because of Water Pulse.
- **Hugh.** The three opening rivals have Tackle, a defense drop and an ability with no effect on those two moves. Player starter stats and abilities still differ.
- **Rehearsal.** A trainer preview must use the shared move within 15 levels of the milestone, on an eligible team. Diantha uses her existing scripted briefing. This level window is a design threshold, not a measurement of elapsed play time.
- **Formats.** Seven of 62 milestones use multiple active Pokémon. Three are scripted tag encounters. Wattson, Nessa, Hilda and Hilbert use Doubles with a paired lead briefing. The gate requires 10–20% across primary encounters, Johto representation, correct header bytes and the multi-battle AI flag.
- **Guide.** The guide builder checks named Mega forms in boss profiles against the trainer’s equipment and the ROM Mega table. Explicit TM assignments in strategy material lists must match the ROM compatibility bits. Snapshot checks inspect published text as well as source data.

### Opening turns and independent answers

- **Hugh and Jasmine.** Breloom uses Superpower against Sap Sipper Bouffalant. Zebstrika uses Overheat to break Magnezone’s Air Balloon. Check the defender’s expected ability, including Mega changes, and the item separately. Mold Breaker can bypass an ability but leaves an Air Balloon intact.
- **Red.** The recommendation assumes Blastoise can act first. Explicit claims about outspeeding a target or acting before its named move fail the curriculum check. An uninvested Lanturn has no guaranteed Speed advantage.
- **Chuck and Korrina.** Three or more named attack assignments across separate answers must cover multiple targets and moves, with at least one base-100 or accuracy-bypassing option. Chuck requires a Belly Drum response for Poliwrath. Korrina requires coverage of all three foes across at least two attack types. The accuracy check also prompted Wave Crash against Karen’s Houndoom and Thunderbolt against Nessa’s Pelipper.
- **Iris.** No team may carry Dragon Dance on more than two members. Other audited setup moves may appear on at most half the team, rounded down, with two allowed on smaller teams. On Challenge, Kommo-o sets Stealth Rock and Dragonite uses Roost. Both rematch teams use Will-O-Wisp on Dragapult.
- **Roxie.** Every Gym needs primary answers in two independently named encounter areas in each season. The area check includes methods such as dark grass. The percentage estimate uses ordinary grass only.
- **Weather Ball.** The switch evaluator changes the type and applies the weather power multiplier once. A host test checks clear weather and all four weather types at 50 and 100 base power respectively. This tests bench scoring. It does not measure the AI’s actual choice.

### What a fresh catch can do

Press **SELECT on the Summary moves screen** to relearn level-up moves for
free from the beginning of the game. Earlier evolutionary stages count.
There is no Heart Scale cost or story gate for this service. The optional
NPC and shop price do not enter the campaign budget. The report separates
the four recent moves at the low catch level from eligible moves the player
can restore. Victory Road Lucario can restore Aura Sphere and ExtremeSpeed.
Drifblim can restore Hurricane and Ominous Wind. Future moves still need
their levels and machines still need a compatible user and accessible source.

Every core Johto Gym, League and Red strategy explains a status move on a
listed set. Optional substitutions alone cannot meet that rule.

### One party through each League

Shauntal and Will each introduce six recruits. The audit checks that the
same six can enter together, keep their moves and equipment and cover every
opposing slot with a super-effective attack. There are 56 slots across the
two Unova rosters and 30 on the shared Indigo roster. Attacks blocked by
an immunity or exposed to 4× coverage fail the check. A coverage check
cannot prove turn order, survival, available PP or a win.

Each seasonal plan carries earlier training and machine purchases forward.
It pays for new catches and renewable equipment, then reserves the cost of
rebuilding the most expensive member for another attempt. There is no
shopping or party swap between rooms. SELECT costs nothing. The remaining
cash buys candies in this model only. The independent three-answer stress
test below uses its own budget.

| League | Six trained before entry | Levels still earned in battle | Largest replacement reserve |
| --- | --- | ---: | ---: |
| Unova | Weavile, Kingambit, Mienshao, Togekiss, Chandelure, Clefable at 62 | 73–81 | ₽45,800 |
| Indigo | Tyranitar, Chimecho, Claydol, Drifblim, Lucario, Abomasnow at 90 | 86–94 | ₽65,000 |

These totals span the full team. They are regression limits, not estimates
of time spent training. Catching Lucario on Victory Road at level 56–58
avoids starting Karen’s preparation with a level 6 Riolu.

### Guide and calculator

Choose progress in the trainer dossier or load the corresponding stage
in the calculator. Act II adjusts the whole roster relative to the ace.
Tower opponents instead stop at the active Edge cap. At full HP, Sturdy
or Focus Sash can prevent a lethal single hit. The calculator keeps raw
rolls separate from knockout odds. Switch rankings are estimates based
on power and typing.

The audit rejects unsupported knockout guarantees and checks specific
Focus Sash holders, Masquerain’s Bug/Water weaknesses and Heavy-Duty Boots
on both champions’ Dragonite. The personal-data gate resolves aliases before
applying stat changes. Two rows cannot edit the same species and form.
Law 8p keeps the ordinary limits at 52 through split 7, 56 for split 8
and 58 for postgame encounters, rods and Hidden Grottos. Before Iris, Unova
Victory Road peaks at 62. Postgame fishing there reaches 65. Johto Victory
Road rises through 59–62, 60–64 and 62–65 across its three floors in every
season. Mt. Silver starts with level 61 adults in the foothills and reaches
70 near Red. Lower-level juvenile slots remain available. The validator
and compiled ROM verifier use the same encounter IDs and method limits.

### Cumulative readiness

The `readiness` ledger follows the three selected answers per milestone in
each season, including optional encounters. It carries levels forward for
the same species, source, recruit, required ability and consumables. It
uses the lowest listed catch level and charges only the additional levels
needed to use each set. It reserves all subsequent purchases and the three
losses below before spending spare cash on candy. The ledger records how
many levels still need to come from play. It never credits the same trainer
EXP pool to multiple recruits.

The campaign ledger now places Silver at Burned Tower before Morty, the
Radio Tower and Bell Tower before Victory Road, and the League before Red.
The ten interleavings of Falkner → Bugsy → Whitney and Pryce → Clair are
each replayed four times with optional opponents and four times without
them, once per season. Each branch uses its badge-dependent level caps.
This tests the selected checkpoints, without modeling every story flag.

When two parties have the same cash cost, the ledger favors the one
requiring fewer additional levels. At Red it reuses Lanturn from Lysandre,
Bastiodon from Falkner and Bugsy, and Annihilape from Whitney. They need
47–55 levels combined depending on the badge order. The original
fresh Rampardos, Lanturn and Kommo-o plan needs 142–149 levels. At ₽1,200
per candy, even the best fresh rolls would cost ₽170,400 for levels alone.

The individual battle limit is 155 combined levels for the selected three
recruits, with a stricter limit for Red. This is a regression ceiling.
The largest observed gap is 151 at AZ. Training a Victory Road Tyranitar
for Silver and keeping it for Will brings Will’s three-member gap down
from 164 to 107 levels. Koga takes 126 levels on the
west-first route by reusing Chuck’s Sigilyph and catching Chimecho ten
levels higher downstairs. A summer Jynx on Ice Path B2F is another option.

The policy limits the Red plan to 60 additional levels and the all-milestone
stress test to 20 earned levels per selected slot on average. The current
186 slots require 3,589–3,613 earned levels depending on season on the west-first route. That is a
deliberately expensive scenario where the player prepares every listed
team of three, even for optional fights. These limits guard against further
increases. They do not establish how much time training takes or imply a
player must recruit three new Pokémon for each battle.

### Recovery after losses

For each season, reserve all normal campaign spending first. Check a single
fresh replacement at each of the 26 postgame milestones. Then fund three
additional catches in sequence with the same remaining cash. Use the low
capture level, two balls per catch, no trainer EXP and ₽1,200 per Rare Candy.
Each replacement needs a renewable source for its consumables.

| Checkpoint | Fresh catch | Levels purchased | Cost including balls and machines |
| --- | --- | ---: | ---: |
| Whitney at the first Act II cap | Lucario | 16 | ₽19,400 |
| Koga | Sigilyph | 36 | ₽53,400 |
| Red | Kommo-o | 33 | ₽39,800 |

This scenario costs ₽112,600 including TM53 for the new Sigilyph. It models three extra losses at specified
checkpoints. It does not assume that every player can catch a given species
on their first encounter, or that any number of losses will be affordable.
The report records the separate one-slot alternatives and the cumulative
balance under `recovery`.

## Opening evolutions, ability odds and battle advice

### When early catches pay off

Law 2e checks each form’s base stat total after following the evolution
paths available under the story caps. A friendship route to 500 BST or
more before Castelia fails the audit. This is a design threshold for
friendship grinding. It leaves ordinary level milestones such as
Beautifly intact. The opening still offers Ranch Riolu and winter Route
20 Snom. Both evolve at level 24. Castelia Park is the first wild Eevee
source. In Pledge Grove, Cottonee takes the grass slot and Wurmple takes
the shaking grass slot. Both Toxtricity forms unlock from Toxel at level
30. The high byte of that evolution parameter selects a form.

### Reading the first encounter estimates

Law 2f keeps the best ordinary grass floor per named area for each
measure and combines one independent roll per area. It uses the sources
listed for the recommended builds. The model assumes equally likely
regular ability slots and follows the same slot through evolution.
A species with one regular ability gets full credit. Overlapping
recommendations for one encounter share the same roll.

- **Species** counts a listed recruit regardless of ability.
- **Exact** also requires the listed ability, when specified.
- **Functional** allows either slot where the core tactic still works.
  For instance, either Rookidee can use Taunt. Koffing needs Neutralizing
  Gas to absorb Toxic Spikes and Timburr needs Guts for the poison boost.
  A named ability counts as required unless the author marks it optional.
- **With a free Capsule** assumes one unused pickup for one eligible
  catch. The report lists pickup counts and the shop price separately.
  A paid correction never satisfies the fallback check.

In winter, Cheren’s listed recruits give 46% for a functional answer and
28.75% for the exact ability. Roxie’s listed recruits give 68.5% for the
species, 55% for the tactic and 39.25% for the exact ability. The hidden
Capsule in Virbank Complex can bring that last estimate to 68.5% if saved
for this fight. A purchased Capsule costs ₽5,000. These are encounter
estimates. Catch success, survival and previous use of a pickup can all
reduce the chance of actually fielding a build.

### Checking a battle plan

Law 4g-ii records the party slots that start and benefit from a plan.
For multi battles the opening includes the first slot of each partner.
The audit distinguishes entry abilities, opening actions, self setup
and team composition. A sequence that depends on a later setter coming
out first fails review. Red’s Venusaur can spend a turn on Sunny Day
before Mega Charizard Y appears. It gives up Earth Power for that option.
Clay’s Hippowdon sets sand on entry. Both Excadrill sets have Sand Rush
only before Mega Evolution. The report marks those slots as base-only
beneficiaries because the Mega table gives them Piercing Drill.

The curriculum checks each applicable trainer variant against the named
abilities, items and moves. The packaged guide also checks the warnings
about N’s Archeops, Jasmine’s Magnezone and Tinkaton, Surge’s Pikachu,
Roxie’s Salandit and Clay’s Excadrill. Native host tests cover the Air
Balloon exception and the HP scale used by Eruption and Water Spout.
No static check predicts an AI turn or proves the player saw a hint.
