# Battle AI follow-up for Redux

Source review and host-side policy examples only. No emulator runs. The native
scripts still choose moves. A forecast defect can change a score without
changing the final action.

## Implementation status

The four changes below are implemented in the shared NDS battle hooks.
[Policy and switch tests](../../tests/test_battle_ai_policy.py) cover the
original failures. The switch estimate uses type effectiveness after
checking known moves. It does not claim an exact knockout against a
reserve. See [the implementation guide](../../docs/AI.md) for the current
rules. The examples below describe the original findings and test design.

## Original setup finding

Make setup risk respect turn order. A Pokémon with 75 HP considers Dragon
Dance. After the boost its Speed is 120 against 100. A revealed Ice Shard
does 40 damage. If the user follows up with a normal-priority attack, it can
take 80 damage before it attacks. The original helper returned 40. Quick Attack
has the same problem. An ordinary attack should still return 40 here.

[Opcode 105](../../src/battle_ai.c) filters moves through
`ai_opp_move_is_known`. Keep that filter. The
[policy helper](../../src/battle_ai_policy.c) then compares only Speed.
Use the effective priority bracket first and apply Trick Room within equal
brackets. Distinguish the setup turn from the follow-up turn. Keep ties
uncertain. Do not assume conditional priority such as Sucker Punch can hit
a setup move. Check whether the native Speed API already accounts for field
effects before adding any inversion.

Test the same case with zero PP, an unrevealed coverage move on Easy and
Normal, an active priority blocker, a Speed tie, and Trick Room on its last
turn. Whitney’s Farigiraf and Will’s Bronzong provide real Trick Room sets.
The [Run & Bun notes](run_and_bun.md) make avoiding obvious mistakes the
goal. There is no need to raise enemy stats or expose more information.

## Other original findings

1. **Verify the pivot can execute.** The non-Choice switch hook treats Parting
   Shot with PP as a way out even when the user is Taunted. That vetoes a
   hard switch before the wall check runs. Share move legality with the
   scoring path. A blocked pivot should allow the existing switch evaluation
   to continue, never force a switch. Test Grimsley’s Liepard with and without
   Taunt, a legal pivot at zero PP, and Volt Switch into a Ground type.
2. **Rank safe switch-ins using known attacks.** The bench scorer estimates
   incoming danger from the opponent’s types. Compare two candidates with
   equal offensive scores after Stealth Rock. Give one a weakness to revealed
   Ice coverage. Prefer the survivor when the hit would KO the other one.
   Repeat with the coverage hidden and require identical Easy rankings.
   Retain the lethal-entry floor, avoid double-counting hazards, and keep the
   existing type estimate when no damage evidence is available. Verify
   off-field damage simulation is safe before calling native functions.
3. **Align grounding across displays and forecasts.** The shared Balloon
   helper sees type, move and item. It has no Gravity input. The Spikes
   estimate also treats Balloon as airborne unconditionally. Compare Earthquake,
   Thousand Arrows and Spikes against Balloon with Gravity on and off in the
   calculator, Battle Scan and both AI paths. Confirm actual engine behavior
   first. No authored trainer in the three files below runs Gravity.

## Scope and evaluation

The three Redux trainer files contain 3,125 party slots across 1,139 rows,
including rematches and difficulty variants. Six sets run Parting Shot, four
run Trick Room and four hold Air Balloon. Count each Pokémon once per row in
`data/redux/trainers_{unova,johto,routes}.json`, using exact move and item
names. These counts describe fixtures, not how often a player encounters a
failure.

Keep [Unbound’s documented switch-pattern concerns](unbound.md) and
[Elite Redux’s fairness goal](elite_redux.md) separate from engine evidence.
For each test, vary only the player's pending command while keeping all prior
observations and random rolls fixed. The forecast must stay identical. Record
the permitted moves, predicted hit count, candidate scores and rejection
reason. Test the pure helpers first, then the hook inputs. A passing host test
does not show which move the native script ultimately picks.

## Follow-up on wasted turns

[Yellow Legacy](yellow_legacy.md) records a status targeting bug. The
[X and Y Legacy notes](xy_legacy.md) call out deliberate status use. The
Boundless regression pair is Thunder Wave and Glare against Ground. Only
Thunder Wave gets a type penalty. A second pair checks that an existing burn
blocks sleep while leaving confusion available.

The [Cascade White comparison](cascade_white_boundless.md) and the
[optional Power Herb fight](../../docs/legacy_research/P3_FOLLOW_UP.md)
suggest testing the conditions that make a tactic work. Host fixtures compare
a fresh opening turn with a spent one, Meteor Beam with and without its Herb,
and the last legal hazard layer with one extra attempt. These checks exercise
forecasts and scoring rules. The optional trainer's actual move choice remains
unobserved.

## Survival and team decisions

The [team case studies](../../docs/TEAM_DESIGN_CASE_STUDIES.md) suggest a
test for Iris's Focus Sash Haxorus. Hold HP and Speed fixed and change a
single strike into a multi-hit move. Add a priority follow-up, remove its
last PP, then add residual damage. Each change can alter the setup decision.

[Heartfelt Joey and Unbound Mirskle](../../docs/legacy_research/UNBOUND_HEARTFELT_STATS.md)
motivate testing a pivot's destination and a partner's useful response.
The [Cascade White notes](cascade_white_boundless.md) also suggest checking
allied immunity. The implementation tests Motor Drive, a dangerous spread
attack and an earlier AI partner choosing Protect. The [Unbound discussion](unbound.md)
informed a separate constraint. The cycle check tracks the trainer's own
position and the foe's HP. It never counts the player's switches.

The [fourteen rules](../../docs/AI.md#fourteen-battle-ai-laws) describe the
implemented scope. The host cases and ROM checks provide no evidence about
how often native scripts select the intended tactic or how long a turn takes.
