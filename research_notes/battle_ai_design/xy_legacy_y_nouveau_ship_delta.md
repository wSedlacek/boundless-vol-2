# XY Legacy ↔ Y Nouveau AI ship delta (#36)

Research date: 2026-12-15. **Cannot binary-diff 3DS patches in this worktree.** Conclusions are credit + creator/upstream statements only.

## Confirmed (creator-primary)

1. XY Legacy **credits** “Axyn — Ancestral X and Y Nouveau / **Y Nouveau Trainer AI**” ([Pokemon_XY_Legacy README](https://github.com/cRz-Shadows/Pokemon_XY_Legacy/blob/main/README.md)).
2. Smith release video: updated AI **prioritizes status moves** ([PREP_WINDOW / BATTLE_AI notes](../../docs/legacy_research/BATTLE_AI_DESIGN.md)).
3. Upstream Y Nouveau advertises **fully deterministic Battle AI and Switch AI** (Pawn), expanding Ancestral X v2.0’s deterministic Battle AI ([ynouveau.com](https://ynouveau.com/), [willtingley.com/YNouveau](https://www.willtingley.com/YNouveau)).

## What we cannot prove without a ROM/patch byte diff

| Question | Status |
| --- | --- |
| Exact Pawn script revision imported into Legacy | **Unknown** — credit does not pin a Y Nouveau version |
| Whether **Switch AI** is fully active vs Battle-only subset | **Unknown** — Y Nouveau marketing includes both; Legacy never lists “Switch AI” separately |
| Parity with post-v1.1.1 Y Nouveau sleep/switch scoring patches | **Unknown** — those notes describe *Y Nouveau*, not Legacy |

## Practical Boundless reading

Treat XY Legacy as proof that **Legacy will import a peer deterministic Gen 6 AI stack** (battle + likely switch) and will **tell players about status priority**. Do **not** assume Legacy tracks Y Nouveau patch notes 1:1 after ship.

**Follow-up (blocked):** dump XY Legacy trainer AI scripts vs a pinned Y Nouveau release and diff.
