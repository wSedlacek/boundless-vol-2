# Battle AI design research — tracked ROM hacks

Documentary synthesis of **enemy battle / switch AI** philosophies across hacks Boundless tracks. Starts with **Pokémon X & Y Legacy** (2026-12-15). Expand per-hack as notes land under [`research_notes/battle_ai_design/`](../../research_notes/battle_ai_design/).

This is **not** generative-AI tooling research. Where creators say “no AI reverse engineering,” that is flagged as a separate topic.

---

## Working thesis

Fair modern difficulty hacks treat AI as a **deterministic evaluator** (KO thresholds, status, pivots, switch-in scoring) that players can learn, then **design rosters and item economies for what that AI actually does**. Opaque input-reading or undocumented anti-switch rules burn trust even when teams are well built.

Boundless already commits to this pattern via **Cascade White AI** + Battle Scan ([DIFFICULTY_ANATOMY.md](../DIFFICULTY_ANATOMY.md) Lever 6; [TEAM_DESIGN_CASE_STUDIES.md](../TEAM_DESIGN_CASE_STUDIES.md) §8). Peer research here is to harvest **creator language and placement patterns**, not to re-port Gen 6 Pawn scripts into NDS.

---

## Coverage

| Hack | Note status | One-line AI posture |
| --- | --- | --- |
| **X & Y Legacy** | [Detailed notes](../../research_notes/battle_ai_design/xy_legacy.md) | Imports **Y Nouveau Trainer AI** (deterministic battle/switch lineage); release video: **status-move priority**; Hard Mode = player rules, not a second brain |
| **Cascade White 2 / Boundless** | [cascade_white_boundless.md](../../research_notes/battle_ai_design/cascade_white_boundless.md) | Native scripts with [Boundless forecast hooks](../../research_notes/battle_ai_design/redux_forecasts.md). Difficulty limits which moves the hooks consider — [player FAQ](BATTLE_AI_PLAYER_FAQ.md) |
| **Unbound** | [unbound.md](../../research_notes/battle_ai_design/unbound.md) | Insane **switch anti-abuse** in FAQ mirrors; creator denies input reading; Frontier Demo = fair outlet |
| **Radical Red** | [radical_red.md](../../research_notes/battle_ai_design/radical_red.md) | **Improved AI** + caps; Hardcore adds rule flags per secondary docs |
| **Run & Bun** | [run_and_bun.md](../../research_notes/battle_ai_design/run_and_bun.md) | Creator goal: avoid “stupid AI” wins; hard caps + hand-built 500 fights |
| **Elite Redux** | [elite_redux.md](../../research_notes/battle_ai_design/elite_redux.md) | **No unfair AI advantages**; symmetric strategies; caps in Start Menu |
| **Yellow Legacy** | [yellow_legacy.md](../../research_notes/battle_ai_design/yellow_legacy.md) | KEP AI + Bird-type status fix; Hard Mode does **not** swap AI |
| Crystal Legacy | Callout only | **Trainer AI untouched** ([Romhacking.net #8134](https://www.romhacking.net/hacks/8134/)) |
| Emerald Legacy | Catalog | Battle Factory early-round smart AI; cut RNG cheese |

---

## Spotlight: Pokémon X & Y Legacy

### What changed

1. **AI stack credit:** Axyn (Ancestral X / Y Nouveau) — **Y Nouveau Trainer AI** on the official README ([Pokemon_XY_Legacy](https://github.com/cRz-Shadows/Pokemon_XY_Legacy/blob/main/README.md)).
2. **Player-facing behavior:** Smith’s release video states the **updated trainer AI loves to prioritize status moves**; Coumarine/Snowbelle berry marts are the counter-economy ([release video](https://www.youtube.com/watch?v=tRPvlP5pdD0); [XY_LEGACY.md](XY_LEGACY.md)).
3. **Upstream philosophy (Axyn):** Y Nouveau advertises **fully deterministic Battle AI and Switch AI**, expanding Ancestral X v2.0’s deterministic Battle AI; scripts in **Pawn** ([ynouveau.com](https://ynouveau.com/); [willtingley.com/YNouveau](https://www.willtingley.com/YNouveau)).
4. **Hard Mode:** Set / no bag / caps / Amie / O-Powers — **series pattern does not retune AI on Hard** ([secondary Hard Mode page](https://pokemonxylegacy.com/hard-mode/); Legacy Hard Mode FAQs).

### Why it matters for Boundless

- XY is the Legacy title that **breaks** Crystal’s “AI untouched” precedent because vanilla Gen 6 AI was a soft point the community asked to fix.
- Pattern match: **borrow a proven deterministic AI**, **say what it does** (status spam), **sell the answer in shops** (Lum/Sitrus).
- Boundless analogue already exists (Cascade White). The XY lesson is **communication + economy alignment**, and treating AI upgrades as **baseline content**, not Hard-only punishment.

### Open measurement

Exported `behaviorLevel` on `xy_legacy` battles is present but **not yet decoded** to flag bits (gym/E4/champ all show `1` while many route trainers show `7`). See notes §6 — do not rank “IQ” from the raw integer.

Full citations and open questions: [`research_notes/battle_ai_design/xy_legacy.md`](../../research_notes/battle_ai_design/xy_legacy.md).

---

## Cross-hack design checklist (AI)

When auditing a hack or a Boundless boss window:

1. **Deterministic?** Creator claims no input-read / documents switch triggers.
2. **What does it prefer?** Status, setup, pivot, Pursuit, Doubles ally hits — cite creator or script docs.
3. **Can the player buy the answer?** Berries, hazards removal, status immunity items placed before the spike.
4. **Hard mode:** rules-only vs silent AI buff.
5. **Team design for the real brain:** build engines the AI executes (Boundless: CascadeWhiteAI synergies).

---

## Related docs

- Player FAQ: [BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md)
- Notes folder: [`research_notes/battle_ai_design/`](../../research_notes/battle_ai_design/)
- [XY_LEGACY.md](XY_LEGACY.md) · [CREATOR_AND_PLAYER_CALLOUTS.md](CREATOR_AND_PLAYER_CALLOUTS.md)
- Boundless: [FEATURE_CATALOG.md](../FEATURE_CATALOG.md) (Enemy Battle AI Overhaul), [DIFFICULTY_ANATOMY.md](../DIFFICULTY_ANATOMY.md), [TEAM_DESIGN_CASE_STUDIES.md](../TEAM_DESIGN_CASE_STUDIES.md) §8
- Prep windows (item side of status AI): [PREP_WINDOW_LEARNINGS.md](PREP_WINDOW_LEARNINGS.md)
