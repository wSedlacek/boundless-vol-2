# Battle AI Design — Synthesis & Per-Hack Research Notes

Documentary synthesis and per-hack notes on **enemy battle / switch AI** philosophies across ROM hacks tracked by Boundless (deterministic evaluators, status priority, switch rules, and Hard-mode interaction). This is **not** generative-AI tooling research; where creators discuss "no generative-AI reverse engineering," that is flagged separately.

- **Boundless AI architecture:** [docs/nds/AI.md](../../../docs/nds/AI.md) (`nds/payload/battle_ai.c` + `shared/battle_ai_policy.c`)
- **Player-facing FAQ for Boundless:** [docs/unwritten/reference/BATTLE_AI_PLAYER_FAQ.md](../../../docs/unwritten/reference/BATTLE_AI_PLAYER_FAQ.md)

---

## Working Thesis

Fair modern difficulty hacks treat enemy AI as a **deterministic evaluator** (KO thresholds, status, pivots, switch-in scoring) that players can learn, then **design rosters and item economies around what that AI actually does**. Opaque input-reading or undocumented anti-switch rules burn trust even when teams are well built.

Boundless commits to this pattern via native BW2 scripts augmented with Boundless forecast/switching hooks, difficulty-gated move knowledge, and Battle Scan ([DIFFICULTY_ANATOMY.md](../../../docs/unwritten/reference/DIFFICULTY_ANATOMY.md) Lever 6; [TEAM_DESIGN_CASE_STUDIES.md](../../../docs/unwritten/reference/TEAM_DESIGN_CASE_STUDIES.md) §8). Peer research here harvests creator framing and economy alignment rather than porting foreign script VMs into NDS.

---

## Per-Hack Notes & Coverage

| Note | Hack | One-Line AI Posture |
| --- | --- | --- |
| [xy_legacy.md](xy_legacy.md) | **Pokémon X & Y Legacy** (+ Y Nouveau / Ancestral X upstream) | Imports **Y Nouveau Trainer AI** (deterministic battle/switch lineage); release video calls out **status-move priority**; Hard Mode = player rules, not a second brain |
| [xy_behavior_level_decode.md](xy_behavior_level_decode.md) | **XY Legacy `behaviorLevel` decode** | Working hypothesis for exported Gen 6 AI flag bits (`1` on League vs `7` on routes, `128+` on multi/grunts) |
| [cascade_white_boundless.md](cascade_white_boundless.md) | **Cascade White 2 & Boundless hooks** | Native `a/1/6/9` scripts with Boundless C damage/switch forecasts; difficulty gates move knowledge ([player FAQ](../../../docs/unwritten/reference/BATTLE_AI_PLAYER_FAQ.md)) |
| [unbound.md](unbound.md) | **Pokémon Unbound** | Insane **switch anti-abuse** documented in FAQ mirrors; creator denies input reading; Battle Frontier Demo = fair outlet |
| [radical_red.md](radical_red.md) | **Pokémon Radical Red** | **Improved AI** + caps; Hardcore adds scenario/rule flags per secondary docs |
| [run_and_bun.md](run_and_bun.md) | **Pokémon Run & Bun** | Creator goal: avoid "feel bad" wins from stupid AI; hard caps + ~500 hand-built fights |
| [elite_redux.md](elite_redux.md) | **Pokémon Elite Redux** | **No unfair AI advantages**; symmetric strategies; caps shown in Start Menu |
| [yellow_legacy.md](yellow_legacy.md) | **Pokémon Yellow Legacy** | Kanto Expansion Project AI + Bird-type status fix; Hard Mode does **not** swap AI |
| *(callout only)* | **Crystal Legacy** | **Trainer AI untouched** ([Romhacking.net #8134](https://www.romhacking.net/hacks/8134/)) |
| *(catalog)* | **Emerald Legacy** | Battle Factory early-round smart AI; cut RNG cheese ([EMERALD_LEGACY.md](../legacy/EMERALD_LEGACY.md)) |

---

## Spotlight: Pokémon X & Y Legacy

1. **AI stack credit:** Credits Axyn (Ancestral X / Y Nouveau) — **Y Nouveau Trainer AI** ([Pokemon_XY_Legacy README](https://github.com/cRz-Shadows/Pokemon_XY_Legacy/blob/main/README.md)).
2. **Player-facing behavior:** Smith's release video notes the **updated trainer AI prioritizes status moves**, pairing that behavior with Coumarine/Snowbelle Lum & Sitrus berry marts ([release video](https://www.youtube.com/watch?v=tRPvlP5pdD0); [XY_LEGACY.md](../legacy/XY_LEGACY.md)).
3. **Upstream philosophy (Axyn):** Y Nouveau advertises **fully deterministic Battle AI and Switch AI** in Pawn, expanding Ancestral X v2.0's deterministic Battle AI ([ynouveau.com](https://ynouveau.com/), [willtingley.com/YNouveau](https://www.willtingley.com/YNouveau)).
4. **Hard Mode:** Set / no bag / caps / Amie off / O-Powers gated — follows Legacy series doctrine of not silently swapping AI on Hard.

**Takeaway for Boundless:** XY is the Legacy entry that breaks Crystal's "AI untouched" rule because vanilla Gen 6 AI was a known soft spot. The transferable pattern is **communication + economy alignment**: adopt a learnable AI baseline, tell players what it prioritizes, and stock the counter-items before spikes.

---

## Cross-Hack AI Design Checklist

When auditing a hack or a Boundless boss window:

1. **Deterministic?** Creator avoids input-reading and documents switch rules.
2. **What does it prioritize?** Status, setup, pivot, Pursuit, or Doubles ally synergies — cite creator or code docs.
3. **Can the player buy the answer?** Berries, hazard removal, and status-immunity items placed before the spike.
4. **Hard mode posture:** Clean player-rule contracts and documented roster changes rather than silent AI swaps.
5. **Team design for the real brain:** Build engines the AI actually executes well.

---

## Related Docs

- Source callouts corpus: [creator_callouts/README.md](../creator_callouts/README.md)
- Prep-window research & Boundless audit: [PREP_WINDOW_LEARNINGS.md](../other_hacks/PREP_WINDOW_LEARNINGS.md) · [BOUNDLESS_PREP_WINDOWS.md](../audits/BOUNDLESS_PREP_WINDOWS.md) (regenerate via `python3 research/scripts/generate_prep_windows.py`)
- Boundless references: [AI.md](../../../docs/nds/AI.md) · [FEATURE_CATALOG.md](../../../docs/nds/FEATURE_CATALOG.md) · [DIFFICULTY_ANATOMY.md](../../../docs/unwritten/reference/DIFFICULTY_ANATOMY.md) · [TEAM_DESIGN_CASE_STUDIES.md](../../../docs/unwritten/reference/TEAM_DESIGN_CASE_STUDIES.md)
