# Validate Illusion / Choice / switch hooks (#43)

Research date: 2026-12-15. Grep / read of [`src/ai_overhaul.c`](../../src/ai_overhaul.c) against Cascade White AI expectations. Companion design notes: [BATTLE_AI_DESIGN.md](BATTLE_AI_DESIGN.md), [cascade_white_boundless.md](../../research_notes/battle_ai_design/cascade_white_boundless.md).

## Hook inventory

| Hook | Approx. role | CW parity intent |
| --- | --- | --- |
| `Hook_AI_CalcDamage` | Damage queries; **Illusion** resolves to disguise mon when enabled | Damage math sees real typing/stats of disguise target |
| `Hook_AI_PickBestMonToSwitchInto` | Switch-in scoring; tracks `g_IllusionDisguiseIdx` | Best switch + secondary disguise candidate |
| `Hook_AI_InitIllusionDisguise` | Applies disguise via `B2_SetIllusionDisguise` | Smart Illusion presentation |
| `Hook_AI_ShouldSwitchIfChoiced` | Choice / Encore / Torment / Disable / 0 PP / status lock | Upgrade over vanilla choiced-only check |
| `should_switch_non_choiced` (static) | Non-Choice hard switch when locked into useless moves | Pivot-aware (skips if usable U-turn-style move) |
| `adjust_switch_move_power` (static) | Bench switch scoring with adjusted BP | Pursuit / switch damage edge cases |
| Script ops `Hook_AI_Op*` | Type efficacy, speed/KO checks, ally targeting, etc. | Scripted AI instructions use overhauled damage |

## Illusion path (checklist)

1. `B2_IsIllusionEnabled(def)` in `Hook_AI_CalcDamage` → substitute defender with `B2_GetIllusionDisguise`.
2. Switch picker records best + second-best indices into `g_IllusionDisguiseIdx` (`.data` section for flat payload).
3. `Hook_AI_InitIllusionDisguise` sets disguise from party slot when index valid; clears inconsistent state via `B2_ClearIllusion`.

**Validation ask (play / harness):** Zoroark-line Illusion trainers — Battle Scan / observed typing should match AI damage choices (no “hits the disguised typing the AI ignored”).

## Choice / lock / switch path (checklist)

1. Choiced (or Encore-locked) into **0 BP / status / 0 PP / Torment / Disable** → prefer switch (`Hook_AI_ShouldSwitchIfChoiced`).
2. Non-choiced path: switch if all damaging moves are ineffective **unless** a pivot move with PP remains.
3. Pursuit queries may factor switch-out damage on live randomized queries (see comments in `Hook_AI_CalcDamage`).

**Validation ask:** Choice Scarf / Specs / Band mons locked into resisted STAB should switch rather than click repeatedly; U-turn available should reduce panic switches.

## Move-knowledge modes

`Hook_AI_*` revelation state documents Easy vs Normal/Challenge knowledge tiers (comments near `S_AI_REV`): Easy tracks only moves revealed this battle; higher difficulties use fuller knowledge — **same Cascade evaluator**, not a silent dumb AI on Easy ([BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md)).

## Gaps / follow-ups

- Headless harness cases for Illusion + Choice (backlog **#75**) not yet enumerated here.
- Per-boss “does this engine need Illusion/Choice?” → [BOSS_DOSSIER_AI_NOTES.md](BOSS_DOSSIER_AI_NOTES.md) + early-gym checklist below.
