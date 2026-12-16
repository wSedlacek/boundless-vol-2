# Why fights feel fair — player note (#95)

Research date: 2026-12-15. Short player-facing framing for the Strategy Guide (Cascade White presentation). Pairs with [BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md) and [DESIGN_DECISION_LOG.md](DESIGN_DECISION_LOG.md).

## The contract

1. **Published caps** — On Normal/Challenge, Edge EXP stops overleveling; boss aces sit on the **same ladder** the guide shows ([LEVEL_CAPS_AND_PREP.md](../redux/LEVEL_CAPS_AND_PREP.md)).
2. **Same rules both ways** — Forced Set and no bag items on Normal/Challenge apply to **you**, not “AI gets items you don’t.” Wild battles still allow balls.
3. **Deterministic AI** — Cascade White scores moves from battle state; it does **not** read your inputs or secretly swap brains between Normal and Challenge ([BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md)).
4. **Information tools** — Battle Scan (hold L/R in battle) and Battle Info HUD exist so puzzles are **readable**, not fog-of-war difficulty.
5. **Anti-RNG robbery on story trainers** — Law 3 strips BrightPowder / Quick Claw / King’s Rock / Double Team / Minimize / OHKO cheese from curated AI trainers ([REDUX_VS_LEGACY_COMPARISON.md](REDUX_VS_LEGACY_COMPARISON.md)). Facilities: see [FACILITY_FAIRNESS_AUDIT.md](FACILITY_FAIRNESS_AUDIT.md).
6. **Challenge honesty** — Harder **teams and levels**, labeled as such — not Unbound-Insane “unfair by design,” not Radical Red Hardcore asymmetric bans ([DIFFICULTY_MODE_COPY.md](../redux/DIFFICULTY_MODE_COPY.md)).

## One-liner for the guide

*“Bosses play optimal Cascade AI under the same Set / no-bag / cap rules you do. Use Battle Scan, prep under the published cap, and expect Challenge to mean stronger teams — not cheating.”*
