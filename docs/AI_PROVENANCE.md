# Battle AI provenance and preservation audit

Historical audit of the pre-purge AI and the Boundless policy that must survive.
Current tracked builds use Boundless AI policy hooks on native scripts
(`src/battle_ai*.c`) and Redux-only ability rules (`src/redux_abilities*.c`).

No Git history was rewritten. Pre-purge sources remain recoverable with
`git show` against the commits named below.

## Evidence and limits

The initial repository commit, `954e887`, already contains an AI module that
was adapted from a third-party B2W2 code-injection foundation. It therefore
cannot establish independent authorship for everything in that first snapshot.
Later diffs establish what was added or changed in this repository; they do not
by themselves prove that every added line has independent upstream provenance.

This audit does not name or link those third-party sources. Credits and optional
local research tooling record inspirations separately. A new filename, new
constants, or later commit date alone does not establish a separate
implementation.

## What the old AI consisted of

There were three connected parts: imported decision scripts in `a/1/6/9`, C hooks
that supplied damage/switch/threat calculations, and Boundless-specific policies
and fixes inside those hooks. Some later additions changed inherited functions;
they cannot simply be re-enabled without supplying replacement foundations.

| Area | Origin evidence | Gameplay effect | Preservation decision |
| --- | --- | --- | --- |
| Decision scripts `a/1/6/9[0,1,2,3,7]` | Build copied these from a third-party ROM and remapped IDs | Changed the rules that reward or penalize moves and tactical situations | Keep foreign scripts out. Express desired tactics in independently maintained rules using native Boundless IDs. |
| Damage simulation, replacement selection, mid-battle switching, Illusion setup, ability guessing, and the initial nine VM hooks | Already in the initial port; matching feature families exist in third-party research | Supplied the core tactical calculations used by the imported scripts | Replace the inherited implementations. Do not describe the native fallback as equivalent. |
| Boundless move/ability/item IDs and native engine integration | Already part of the initial adaptation | Allowed the port to work with Boundless's Fairy and modern mechanics | Retain the integration requirements; audit implementation separately from the imported algorithms. |
| Opponent-targeted immunity guard, the tenth VM hook (opcode 81) | Added in `8b7a956`, extended in `250d470` | Penalized wasted attacks and status moves into absorbers, powder immunities, Good as Gold, and priority blockers; accounted for Mold Breaker/suppression | Preserve this Boundless feature in a separate eligibility rule instead of retaining the entire inherited AI module. |
| Sap Sipper script fix | Added in `8b7a956` | Fixed an unreachable inherited powder-move penalty caused by contradictory ability checks | The bug fix is local, but the patched script is still foreign. Preserve the immunity behavior, not the foreign bytecode or its offsets. |
| Natural Gift berry-function correction | Changed in `63f6343` | Used the berry predicate rather than the incorrectly addressed mail predicate | Preserve correct native berry/type/power handling wherever the replacement predictor needs it. |
| Difficulty-based move knowledge and per-battle memory | Added in `250d470`; storage refactored in `6e35b8c` | Limited selected threat forecasts differently on Easy/Normal/Challenge; remembered observed move IDs through switches | Preserve as an explicit information-policy module. See the limits below. |
| Zero-PP filtering and usable-pivot checks | Added in `250d470` | Prevented exhausted moves from contributing to forecasts and prevented an unusable pivot from suppressing a hard switch | Preserve in move eligibility and switch policy. |
| Hazard-aware replacement ranking | Added in `250d470` | Ranked candidates that would faint to Stealth Rock/Spikes below survivors; considered Boots, Magic Guard, grounding, remaining HP, and defensive type matchups | Preserve as its own switch-entry evaluation rule. |
| Modern damage-estimation changes | Added in `250d470` | Added or adjusted variable-power estimates, Body Press/Foul Play scoring, modern multi-hit/critical moves, Disguise/Ice Face handling, and Eelevate | Preserve the supported mechanics and check the formulas; some old calculations were approximations. |
| Predictor argument and KO-direction fixes | Added in `250d470` | Honored the type-effectiveness argument and made opcode 96 check the AI attack against the intended target | Preserve correct API contracts and attacker/defender ordering in the replacement. |
| Deterministic forecast queries | Added in `250d470` | Avoided randomized charging-move/Pursuit adjustments for deterministic queries, reducing unstable tactical estimates | Preserve separation between deterministic evaluation and deliberate randomized choices. |
| Shared immunity helper used by Battle Info HUD | Extracted in `250d470` | Kept HUD effectiveness indicators aligned with move/ability blocking | Keep as shared battle-mechanics metadata, independent of enemy AI. The current purge retained a HUD implementation. |
| Linker-managed move-memory storage and battle-exit reset | Added/refactored in `250d470` and `6e35b8c` | Prevented prior-battle knowledge leaking into another battle and avoided fixed scratch-RAM ownership | Preserve lifetime/reset requirements and linker ownership when the memory module returns. |

## What losing the custom policy meant

Native Boundless/BW2 AI still chooses moves and switches. Immediately after the
purge, the fallback no longer executed our custom hazard-ranking,
information-policy, immunity-penalty, or modern prediction changes. It should
not have been assumed to make the same decisions, even with the same trainers
and difficulty settings.

Those custom calculations affected decisions: which move appears to KO, whether
setup looks safe, whether a pivot is usable, and which reserve is preferred.
They generally did not redefine actual move damage. The separate ability module
below did change real battle mechanics for both sides.

Trainer teams, moves, held items, EV/IV/nature specifications, native trainer
AI flags, level caps, forced Set rules, and the no-bag-items difficulty rules
remain separately implemented. Keeping them does not restore the deleted custom
AI policy. The scanner, HUD, and trainer AI are also separate features: giving the
player a summary screen does not itself determine what the enemy AI knows.

## Exact information policy before the purge

The filter introduced in `250d470` was called by specific opponent-threat and
attacker-category evaluations, not every path through the AI:

- **Easy:** considered remembered move IDs observed through the opponent's
  previous-used-move field.
- **Normal:** considered those moves plus unrevealed moves actually present in
  the opponent's moveset when their type matched the opponent's typing (STAB).
- **Challenge:** considered the opponent's full moveset.
- **All three:** filtered moves with zero current PP in those evaluations.

Two distinctions matter when preserving this behavior. Normal did not merely
estimate a generic same-type threat: it inspected actual hidden STAB moves.
Challenge's full-set knowledge was an intentional information advantage, distinct
from reading the player's currently selected command. This filter was not proof
that the entire AI was restricted to public information.

The replacement should make that information policy explicit and test it. It
should also test switching, battle reset, and move replacement such as Transform,
Mimic, and Sketch rather than treating a comment as a guarantee.

## Ability modernization is a separate, mixed-origin audit

`3fbb007` added `src/ability_modernization.c` as a later, research-inspired
native hook layer; `ac312fd` updated its trapping-function address for the new
base. That Layer 1 module is removed from the tree. The gameplay rules are
rebuilt as Redux-only Boundless-native handlers in `src/redux_abilities*.c`
(installed only by `tools/build_redux.py`, never by Layer 1). The historical
file was not a copied ability-data NARC, but third-party research had
corresponding ability ideas and handler structures, so the deleted
implementation could not be declared independent solely from its description or
commit date.

Our gameplay specification was:

| Ability | Boundless behavior before the purge |
| --- | --- |
| Iron Fist | 1.3x punching-move power |
| Regenerator | Restore 1/4 maximum HP on withdrawal |
| Overgrow / Blaze / Torrent / Swarm | 1.15x matching move power normally; 1.5x in the low-HP range |
| Heatproof | Fire mitigation plus burn immunity |
| Rivalry | 1.25x move power against a target sharing a type; no gender roll/penalty |
| Truant | Allow status moves during the restriction on consecutive damaging moves |
| Heavy Metal | Native doubled weight plus physical-defense and speed tradeoffs |
| Light Metal | Native halved weight plus speed and physical-defense tradeoffs |
| Pickup | Recover the user's consumed item on switch-out in addition to native end-of-turn behavior |
| Run Away | Allow switching through trapping |
| Harvest | Treat White Herb, Mental Herb, and Power Herb as recyclable alongside berries |

Concrete source differences show why "inspired" and "identical" must be separated:
our Rivalry hook used one offensive 1.25x effect; inspected third-party research
used offensive and defensive effects with different ratios. Our Heavy/Light
Metal handlers used 1.25x/0.8x adjustments; inspected third-party handlers used
different ratios. These are Boundless tuning choices to retain, even if handlers
must be independently implemented.

The current purge removed this module too. That removal reverted the extra hooks
and their matching description overrides to base behavior. Retaining Redux
inspiration does not recover these engine changes. Preserve the gameplay rules
above, then classify/rewrite individual handlers rather than treating the whole
module as disposable or automatically safe to restore.

## Scanner and other custom systems

The original scanner implementation was already present in `954e887` inside
`src/payload.c`; `6e35b8c` later split it into `src/battle_scan.c`. That file split
was organization, not evidence of independent authorship. The recent scanner
rewrite retains its requested read-only opponent-summary behavior and replaces
the imported text container with a locally authored message. It is not evidence
of a clean-room process; native ABI facts and implementation provenance still
need to be distinguished.

Later Battle Summary word wrapping, Battle Info HUD, Quick Throw, and the
other QoL/difficulty systems have their own history and modules. They should
not be removed merely because they interact with the scanner or once shared
an AI helper. The current purge retained those systems.

## Implementation direction

Preserve behavior requirements before changing more runtime code:

1. Keep foreign scripts, models, zone tables, and inherited implementations out
   of normal tracked builds.
2. Preserve our information policy, move eligibility/immunity rules, deterministic
   predictor contract, and hazard-aware switch evaluation as separate modules.
3. Supply independently maintained damage/threat/switch foundations and connect
   those modules to native scripts or a newly authored policy. A local addition
   inside an inherited function may need rewriting rather than direct extraction.
4. Preserve the selected ability mechanics through a per-handler provenance
   review and independent implementations where needed.
5. Replace implementation-address assertions with behavior tests. Required cases
   include exhausted pivots, lethal hazards versus surviving reserves, hidden
   move knowledge by difficulty, status moves into absorbers, correct KO direction,
   modern defensive abilities/multi-hit moves, and state reset between battles.

## Restoration status

Layer 1 now restores the Boundless AI policy hooks in `src/battle_ai.c` with
testable contracts in `src/battle_ai_policy.c`, while keeping native `a/1/6/9`
scripts. Redux-only ability rules remain in `src/redux_abilities*.c`.

Do not call the purge feature-complete until behavior tests cover exhausted
pivots, lethal hazards, difficulty knowledge, absorber status moves, KO
direction, modern defensive abilities/multi-hit moves, and battle reset.
