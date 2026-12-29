# Boundless Enemy AI

Vol. I and Pokémon Unwritten share move and switch policy. The [3DS implementation](../../compat/boundless-b2/src/bb2_battle_ai.c) executes native C and uses the [shared strategy rules](../../shared/battle_ai_strategy.h). The overlay addresses below apply to NDS only.
Sources: `nds/payload/battle_ai.c`, `shared/battle_ai_policy.c`, native scripts `a/1/6/9`,
feature registry in `tools/nds/patch_features.py` (`battle_ai`).

## Big picture

```text
Trainer AI flags + native scripts a/1/6/9
        │
        ▼
OV 170 AI VM  ──opcode table ptrs──► Boundless opcode hooks
        │                              (KO / threat / immunity / category)
        ▼
OV 167 battle helpers ──entry hooks──► Boundless C
        │                              CalcDamage, PickSwitch, ShouldSwitch,
        │                              Illusion, GuessAbility
        ▼
Native B2 damage / speed / type / party APIs
```

The scripts still score moves and branch. Boundless C supplies **forecasts**
(damage, KO risk, switch ranks) and **policy** (what the AI is allowed to “know,”
when a move is wasted, which bench mon looks best after hazards). Tracked builds
keep `a/1/6/9` native; they do not ship foreign AI bytecode.

**Not this system:** Battle Scan (player UI), trainer team data / TR3D, bag and
Set-mode difficulty rules, or Unwritten base ability modernization.

## Fourteen battle AI laws

These rules apply to the shared Vol. I and Unwritten base hooks. They are separate
from the Unwritten base content laws. The [host scenarios](../../tests/native/battle_ai_strategy.c)
exercise the same C decisions as the ROM with controlled engine responses.
[Policy tests](../../tests/nds/test_battle_ai_policy.py) run under `make ci-nds`.
`make nds` verifies Vol. I. Run `make unwritten-base verify-unwritten-base` afterward for the internal base.

| Law | Contract | Regression example or check |
| --- | --- | --- |
| AI-01 | Never read a pending player command. | The only captured choice comes from the trainer VM. Reject opposing, stale and mismatched partner records. |
| AI-02 | Apply difficulty knowledge and remaining PP before forecasting a foe's move. | Hide off-type damage until revealed on Easy and Normal. |
| AI-03 | Give known impossible attacks zero value. | Exclude spent openers, awake Dream Eater targets and immunities. |
| AI-04 | Respect single-hit survival at full HP. | Test chip, multiple hits, disabled items and Mold Breaker. |
| AI-05 | Check entry damage and live reserves. | Reject lethal Spikes entries and check Boots and poison absorption. |
| AI-06 | Evaluate what a pivot achieves. | Prefer a safe replacement for wounded Regenerator users and preserve immediate KOs. |
| AI-07 | Check whether healing helps before rewarding it. | Compare faster and slower attacks, residual damage and Roost. |
| AI-08 | Check what setup can still change. | Test maximum stages, Contrary, Simple and White Herb. |
| AI-09 | Respect available counterplay. | Compare Unaware with Mold Breaker and revealed with hidden Haze. |
| AI-10 | Discourage a return switch without progress. | Repeat the same query, then alternate A–B–A with and without damage. |
| AI-11 | Account for allies and combined threats. | Test an endangered partner, Motor Drive, Protect, targeting and attack range. |
| AI-12 | Keep fixed forecasts repeatable. | Repeat identical states and keep random rolls out of strategy calculations. |
| AI-13 | Verify the compiled engine assumptions. | Check both overlays, the VM getter, the Basic script entry, the hook bytes and memory boundaries. |
| AI-14 | Keep a regression example for each corrected decision. | Maintain the cases above in the host suite and check the law inventory in CI. |

## Source layout

| File | Role |
| --- | --- |
| `a/1/6/9` | Native Boundless/BW2 AI scripts (Basic + advanced script banks) |
| `nds/payload/battle_ai.c` | Runtime hooks: damage sim, switching, Illusion, ability guess, OV 170 opcodes |
| `shared/battle_ai_policy.c` / `.h` | Pure policy helpers (info filter, hazards, eligibility) — unit-tested |
| `shared/battle_ai_strategy.h` | Pure survival, setup, recovery, partner, pivot and hazard scoring rules |
| `nds/payload/battle_info.c` | Calls `ai_reset_revealed_moves()` when a battle ends |
| `tests/nds/test_battle_ai_policy.py` | Compiles and runs the policy contracts host-side |

## Hook inventory

Installed as the Vol. I `battle_ai` feature (`tools/nds/patch_features.py`).

### Overlay 167 (battle main) — entry hooks

| Hook | Address | Job |
| --- | --- | --- |
| `Hook_AI_InitIllusionDisguise` | `0x0219D604` | Apply Illusion disguise using the switch picker’s preferred party index |
| `Hook_AI_CalcDamage` | `0x021AB954` | Core damage forecast used by scripts and other AI hooks |
| `Hook_AI_ShouldSwitchIfChoiced` | `0x021B51AC` | Choice/Encore lock switches **and** advanced non-locked hard-switch logic |
| `Hook_AI_PickBestMonToSwitchInto` | `0x021B5C4C` | Rank party candidates for the next switch-in |

### Overlay 170 (AI VM) — entry + opcode table

| Hook | Site | Job |
| --- | --- | --- |
| `Hook_AI_RecordChoice` | `0x0217F836` | Observe a trainer's finalized slot and target for its AI partner |
| `Hook_AI_GuessAbility` | `0x02181920` | Return real ability unless Gastro Acid–suppressed |
| `Hook_AI_Op44_IfTypeEff` | opcode 44 | Type effectiveness jump (with temporary item event attach) |
| `Hook_AI_Op81_IfTargetIsAlly` | opcode 81 | Ally check, Basic AI strategy scoring, and setup-danger guard |
| `Hook_AI_Op94_TargetAttackerCat` | opcode 94 | Classify target as Phys (1) / Spec (2) from **known** moves |
| `Hook_AI_Op117..119_Atk*SpA` | opcodes 117–119 | Fix vanilla `CompareOffensiveStats` (`Atk` vs `SpA`, not `pos` vs `SpA`) |

### Memory and lifetime

The linker places the enemy AI in `.ai_vm`. The patcher appends it at
`0x02181EE0`, after the original 32 bytes of zero-initialized overlay data.
The extension must end by overlay 29 at `0x021922C0`. The ROM verifier
compares the entire extension and checks the original trainer getters.
`NOCROSSREFS_TO` prevents permanent code and data from referencing this
temporary section.

OV 170 loads and unloads with the battle view, in every battle except WiFi
ones. Creating an AI client already calls into OV 170, so the switch hooks
(reached only from AI client command handlers) and the damage forecast (reached
only from OV 170 opcodes) can live there. `Hook_AI_InitIllusionDisguise` cannot:
the battle server calls it in WiFi battles too. It stays resident with the battle
memory that `battle_info.c` resets. Put new AI code in `.ai_vm`; it does not
count against the `AL[7]` payload slot. ArenaLo and Heap 1 keep their addresses. Unwritten base ability handlers
have a separate [1 KiB slot](../../nds/overlays/unwritten_abilities.ld) immediately after the permanent payload.

## Damage forecasting (`Hook_AI_CalcDamage`)

Primary forecast entry. Scripts and KO/threat opcodes call this instead of a
naive base-power guess.

Flow:

1. Reject move ID 0; resolve fixed-damage moves (Night Shade / Seismic Toss /
   Psywave / Super Fang) and Nature Power → terrain move.
2. Non-damaging moves return 0.
3. Bump the server-flow simulation counter, resolve Illusion disguise on the
   defender if needed.
4. Type effectiveness via Boundless `GetMoveTypeEff` when `applyTypeEff` is set
   (Fairy, Freeze-Dry, Scrappy, etc.).
5. Build a power scale (`get_move_power_scale`) and move param buffer; handle
   Struggle, Weather Ball, Natural Gift (berry type/power), Techno Blast drives.
6. Zero power into ability immunities unless Mold Breaker / Teravolt / Turboblaze.
7. Mark guaranteed-crit moves unless Battle/Shell Armor or Lucky Chant blocks.
8. Multi-hit into intact Disguise/Ice Face: reduce scale so the first hit is
   treated as absorbed.
9. Call native `ServerEvent_CalcDamage`. When `useRandomRoll == 0`, force a
   **deterministic** roll for stable AI queries.
10. Pursuit may randomly count as 2× on live randomized queries if the double
    would KO; deterministic queries skip that jitter.

### Power-scale highlights (`get_move_power_scale`)

Q12 scale (`0x1000` = 1.0×), including:

- Flail and Reversal use HP bands. Eruption and Water Spout scale linearly
  with the attacker’s remaining HP in both move forecasts and switch scoring.
  A quarter of the user’s HP gives a quarter of full power, with a minimum
  of one base power while the user is conscious.
- The forecast, switch evaluator and battle display all check the target’s
  Air Balloon. Ground moves fail against it even with Mold Breaker.
  Gravity and Thousand Arrows bypass the Balloon. Earth Eater still blocks Ground attacks unless the attacker bypasses the ability.
- Fake Out checks its opening flag. First Impression checks turns on the field.
  Active damage and incoming coverage skip spent openers. Bench attackers get
  a fresh opening turn. Dream Eater needs sleep and uses normal power.
- Conditional 2×: Venoshock, Hex, Facade (poison, burn or paralysis), Wake-Up Slap, Brine,
  Acrobatics, Retaliate, Weather Ball (in weather), Payback / Avalanche /
  Revenge (if slower), Stomping Tantrum / Temper Flare (prior fail)
- Knock Off 1.5× if the target’s item is removable
- Power Herb gives all six modeled charge moves full immediate value.
  Without it, Solar Beam and Solar Blade need sun and Electro Shot needs rain
  for immediate damage. Chlorophyll alone cannot skip a charge turn.
  Deterministic forecasts give Skull Bash, Sky Attack and Meteor Beam half
  value without the Herb. Randomized forecasts retain their existing roll.
- Multi-hit: 2-hit → 2×, triple → 3×, 2–5 hit → 3× (Skill Link → 5×)
- Stored Power / Power Trip from positive stages; Hyper Beam / Giga Impact
  recharge penalty

Bench switch scoring uses a lighter `resolve_variable_bp` path for Electro Ball,
Gyro Ball, Rage Fist, Body Press, Foul Play, and similar when full calc is not
run for every candidate move.

## Information policy (what forecasts may see)

Threat and category logic does **not** always use the foe’s full moveset.
`ai_opp_move_is_known` → `bai_move_is_known(difficulty, pp, revealed, hidden_stab)`:

| Difficulty | Known moves (PP > 0 only) |
| --- | --- |
| **Easy** | Revealed / remembered move IDs |
| **Normal** | Revealed, plus unrevealed moves that are actually present **and** STAB |
| **Challenge** | Full moveset |

Revealed IDs are stored per battle in payload BSS (`AiRevState`: up to 4 move IDs
per mon bucket). Observing `GetPreviousMoveUsed` fills the row. Exact IDs are
stored so Transform / Mimic / Sketch do not invent new knowledge from slot
churn alone. `ai_reset_revealed_moves()` (from battle exit in `battle_info.c`)
clears the ServerFlow pointer, position history and trainer plans so the next battle starts clean.

Opcodes that walk the opponent’s moves (**46, 66, 81, 94, 100, 105**) all go through
this filter. The bench ranking uses the same filter. The AI’s **own** selected move (e.g. opcode 96 KO check) does not.

## Hazard-aware switch ranking

`Hook_AI_PickBestMonToSwitchInto` scores each candidate, sorts descending, and
returns the reordered list.

Per candidate (`score_candidate_mon`):

1. Compute Stealth Rock / Spikes damage via `bai_hazard_damage` (Boots / Magic
   Guard skip; Spikes need grounding — not Flying / Levitate / Eelevate / Air
   Balloon).
2. If hazards ≥ current HP → rank **1** (lethal entry; worst useful tier).
3. Else score best damaging move (skip 0 PP, Selfdestruct/Explosion, immunities):
   type / STAB / Technician / -ate / Normalize / Weather Ball / Natural Gift /
   Techno Blast / Body Press / Foul Play / Tinted Lens / Heatproof / Thick Fat /
   etc.
4. Estimate incoming risk using the worst effectiveness among known damaging
   moves. Include visible weather, type conversions and immunities. If no
   attack is known, use the foe’s types. A known attack that deals zero
   counts as evidence. This is a type estimate. Bench Pokémon have no active
   battler slot for a full damage simulation.
5. Combine offense, HP after hazards and incoming risk with
   `bai_rank_after_hazards`. Gravity grounds airborne entrants for Spikes.
   Boots and Magic Guard still prevent hazard damage. The Illusion pass
   reuses these scores.

Illusion: track the second-best index as disguise when the top mon has Illusion;
a second pass may randomly nudge Illusion scores without demoting a survivor
into the lethal-hazard tier.

## When the AI hard-switches

`Hook_AI_ShouldSwitchIfChoiced` covers two regimes.

### Choice / Encore locked

Switch if locked move is Tormented, Disabled, 0 PP, status-only, or deals 0
damage into the foe (and a better mon exists). Stay in if the locked move 2HKOs.
Weak damage vs max HP raises switch probability when a suitable replacement
exists (thresholds at ~10%, ~20%, ~33% of max HP with random rolls).

### Not locked (advanced switch)

`should_switch_non_choiced`:

1. A pivot with PP must pass the native client selection check, including
   Taunt, Disable and Torment. Damaging pivots must deal damage. Parting Shot
   also checks Soundproof and Good as Gold. A pivot can veto a hard switch
   if a reserve resists known coverage or the user can regain HP via Regenerator.
2. If a selectable attack can 2HKO any foe, stay in.
3. Otherwise, if max damage is a small fraction of foe max HP, chance to switch
   rises with turns on field (stricter thresholds for slightly better damage).
4. Only switch if `CheckIfMonToSwitchToWithSE` finds a worthwhile replacement.

On a voluntary switch the AI checks for a reserve that survives entry.
An A–B–A sequence on successive turns against the same foe without reducing
its HP discourages another switch. A disabled or ineffective locked move
can still justify leaving. Meaningful offensive boosts favor staying in.
A wounded Regenerator user gains an incentive to leave for a resistant ally.

## Illusion setup

`Hook_AI_InitIllusionDisguise` walks the party after switch selection and sets
Illusion’s disguise from `g_IllusionDisguiseIdx` (chosen during pick-best),
falling back to the last alive party member when the preferred index is invalid.

## Ability guessing

`Hook_AI_GuessAbility` returns the battle mon’s real ability, or 0 if Gastro
Acid / suppression condition `0x10` is active. Scripts that branch on ability
therefore see truth unless suppressed — not a random species ability table.

## Avoiding wasted moves (opcode 81)

Basic AI applies one 20-point penalty per evaluation, even if several checks
agree. The native scripts still choose the move.

- Pure, single-target condition moves check existing major status, duplicate
  Yawn, confusion and Leech Seed, plus relevant type and ability immunities.
  Glare works against Ground. Thunder Wave normally fails there. Corrosion
  permits poisoning Steel and Poison targets. These checks leave damaging
  moves with secondary effects and spread moves alone.
- Reflect, Light Screen, Safeguard and Tailwind check the user's side.
  Opposing hazards reach capacity at three layers of Spikes, two layers of
  Toxic Spikes or one Stealth Rock. Earlier layers remain eligible.
- Spent opening attacks and Dream Eater against an awake target also take
  the penalty. These checks use current state and cannot anticipate a partner
  putting the target to sleep later in the turn.

## Immunity / absorber eligibility (opcode 81)

Basic AI (`ai[0x45] == 0`) evaluating an **opponent-targeting** move runs
`bai_status_or_damage_blocked` and subtracts **20** from that move’s score when
blocked (floored at 0). Covers damaging and status:

- Type absorbers (Sap Sipper, Volt/Water Absorb, Lightning Rod, Motor Drive,
  Flash Fire, Well-Baked Body, Storm Drain, Dry Skin, Earth Eater, Levitate /
  Eelevate, …)
- Powder into Grass / Overcoat / Safety Goggles
- Good as Gold vs status
- Priority into Queenly Majesty / Dazzling / Armor Tail
- Soundproof / Bulletproof / Wind Rider via `ai_is_sound_or_bulletproof_blocked`
- Mold Breaker / Gastro Acid bypass where applicable

If Basic AI evaluates an **ally** target (`atkSide == defSide`) on a trainer
whose `aiFlags` omit Double/Multi Battle AI (`0x80`, script `a/1/6/9[7]`),
opponent-targeting moves also take the −20 penalty (dropping score 100 → 80 so
OV 170's `< 100` ally gate rejects attacking a partner). Trainers with `0x80`
leave ally scoring to native `a/1/6/9[7]`.

Then the original “target is ally?” conditional jump still runs.

## Setup-aware KO risk (opcode 105)

The first hit can land during setup. A second can land before the AI’s
projected normal-priority follow-up. The forecast applies the boost to raw
Speed, then compares the native move priority and the next turn’s Trick Room
state. Trick Room can expire, start or be cancelled during setup. A Speed
tie alone does not guarantee a second hit. Opcode 46 uses current move
priority and the engine’s already adjusted Speed for the current turn.

Each foe gets its own two-hit estimate. A move with one PP can contribute
once. The strongest legal pair can mix attacks. Sucker Punch cannot hit a
status setup on the first turn. Fake Out and First Impression cannot repeat
on the second. The forecast sums the best pair per reachable opponent.
Each foe can focus
on the user, so this is a conservative estimate in doubles and triples.

A full-HP Focus Sash or Sturdy can stop one hit. Damage from hazards, a second
attack, multi-hit moves and estimated end-of-turn chip can break that protection.
Mold Breaker bypasses Sturdy. The item check respects Klutz, Embargo and Magic
Room. Speed and damage projections use the current stage and its cap, Simple,
Contrary and common defensive boosts. Shell Smash checks White Herb before
applying a defensive drop. These are estimates. They do not replay every
ability event, changing weather, damage roll or intervening action.

### Strategy scoring in Basic AI

- Penalize redundant boosts, revealed resets or phazing and setup when a
  selectable accurate attack already forecasts a KO. Preserve useful Speed
  gains against Unaware.
- For half-HP recovery, compare incoming damage before and after healing.
  Roost changes Flying typing only for later hits. Residual estimates use a
  conservative poison tick and include burn, Leech Seed, weather and common
  recovery items.
- Avoid hazards on a final opposing team or into active Magic Bounce. Give
  Rapid Spin and Mortal Spin extra value when clearing hazards helps the bench.
  Prefer grounded Poison entrants into Toxic Spikes.
- Penalize spread attacks that harm a partner. Reward useful Discharge or Surf
  absorption and Tailwind that changes a partner's turn order. A partner that
  chooses later can consider an earlier trainer choice, including Protect
  and redundant targeting. An earlier trainer cannot know a later choice.
  Repeated Protect and Detect lose value. A projected KO can still miss.

These are changes to native move scores. The scripts retain their own
priorities and tie-breaking rules.

Opcode 68 reads the packed sleep condition and the elapsed counter separately.
The ROM verifier checks the overlay functions and field offsets these forecasts
use in both builds.

## Policy contracts (pure helpers)

| Function | Meaning |
| --- | --- |
| `bai_move_is_known` | Difficulty × PP × revealed × hidden-STAB gate |
| `bai_hazard_damage` | Entry HP lost to Rocks/Spikes under Boots/grounding rules |
| `bai_rank_after_hazards` | Map offensive score → switch rank after hazards / bulk |
| `bai_status_or_damage_blocked` | Absorber / immunity / priority / powder waste |
| `ai_is_sound_or_bulletproof_blocked` | Shared sound/bullet/wind block helper |
| `ai_reset_revealed_moves` | Clear per-battle revealed-move state |

## Deterministic vs randomized queries

| Path | Behavior |
| --- | --- |
| `Hook_AI_CalcDamage(..., useRandomRoll=0)` | Fixed damage roll; charge moves use amortized scales; no Pursuit KO jitter |
| `useRandomRoll≠0` | Live roll; some charge moves may randomly count as full power; Pursuit may 2× |
| Switch Illusion pass / choiced switch odds | Deliberate `BattleRandom` / `BattleRandRange` |

Forecast opcodes used for script branching generally call CalcDamage with
deterministic rolls so KO / 2HKO / “deals 1/3 HP” answers stay stable within a
turn’s evaluation.

## Tests

`tests/nds/test_battle_ai_policy.py` compiles `shared/battle_ai_policy.c` host-side and
covers:

- Difficulty info filter (Easy / Normal / Challenge + 0 PP)
- Hazard math (SR tiers, spike layers, Boots, min chip) and rank ordering
  (lethal < support survivor < offensive survivor; low-HP down-rank)
- Absorber / immunity eligibility (Sap Sipper, powder, Overcoat, Levitate vs
  Earth Eater, Good as Gold, priority blockers, Mold Breaker / Gastro Acid) and
  the −20 score floor
- Exhausted vs usable pivots blocking hard switches
- Walled and Choice-locked switch desire tiers / rolls
- Opcode 96 KO direction (`atk → def`) and opcode 105 two-turn attack pairs
- Setup-move speed adjust kinds
- Multi-hit scale vs intact Disguise/Ice Face
- Revealed-move memory by exact ID (Transform/Mimic/Sketch-safe) and full reset
  across battle keys (including address-reuse)

`tools/nds/battle_lab.py` asserts for live enemy choices (`foe_previous_move*`,
`player_hp_dropped` / `player_fainted`, `min_damage_taken`) and
`tests/replays/battle_cases.json` cases tagged `ai` cover Volt Absorb /
Good as Gold avoidance and low-HP KO selection once a Turn-1 battle savestate
is available (`boundless-castelia-double` bootstrap). Run with:

```sh
make payload && make rom && make unwritten-base
PYTHONPATH=. .venv/bin/python3 tools/nds/battle_lab.py run --tag ai --workers 3
```
