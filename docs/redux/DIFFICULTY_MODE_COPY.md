# Difficulty modes — player-facing copy (draft)

Research date: 2026-12-15. **Documentation for Strategy Guide / Key System text** — not yet audited as in-ROM strings. Addresses backlog **#12**, **#13**, **#14**.

Mechanical reference: [LEVEL_CAPS_AND_PREP.md](LEVEL_CAPS_AND_PREP.md), [DIFFICULTY_ANATOMY.md](../DIFFICULTY_ANATOMY.md), [DESIGN_DECISION_LOG.md](../legacy_research/DESIGN_DECISION_LOG.md).

---

## Easy — Classic Rules

**Short:** Play with **no level caps**, your choice of **Shift or Set**, and **bag items in trainer battles**. Enemies are slightly softer; IVs and EVs stay light.

**Long:** Easy is for players who want Boundless’s Pokémon, encounters, and story without Edge EXP or forced Set. You can outlevel bosses if you accept the easier curve. Switching to Normal or Challenge later is always allowed; stepping **up** pauses EXP on Pokémon above the new cap until the next badge.

---

## Normal — Tactical default

**Short:** **Level caps on** for the full game (Unova → Johto → Red). **Set battles only.** **No bag items** in trainer fights. **Same boss teams** as the Redux campaign — caps and rules add difficulty, not a hidden “hard mode roster.”

**Long:** Normal follows the **Legacy-style contract**: one curated set of milestone teams, with **fair constraints** layered on top (Set, no battle items, Edge EXP caps documented in the guide). Enemy aces are tuned to the **published cap ladder**. AI uses the same Cascade White evaluator as Challenge — it does **not** secretly dumb down on Normal.

**Versus Pokémon Legacy Hard Mode:** Legacy Hard/Hardcore **never changes trainer levels or teams** — only rules ([CREATOR_AND_PLAYER_CALLOUTS.md](../legacy_research/CREATOR_AND_PLAYER_CALLOUTS.md)). Boundless **Normal** also keeps **one Normal roster** on milestones; caps replace “grind past the boss” rather than spawning a second unfair party.

**Versus Radical Red “Restrict” tiers:** RR separates **soft anti-overlevel caps** and mode ladders; Boundless Normal is closer to **RR Normal + caps published in guide** than to RR Hardcore’s asymmetric bans ([DIFFICULTY_ANATOMY.md](../DIFFICULTY_ANATOMY.md) §3).

---

## Challenge — Hard rosters, fair rules

**Short:** Everything in **Normal**, plus **tougher boss teams** on key Unova milestones, **higher zone levels (+1…+4)**, and **full competitive spreads** on Challenge tiers. Still **Set**, still **no bag**, still **symmetric rules** — not “the AI cheats.”

**Long:**

- **Honest labeling:** Challenge is **deliberately harder** — extra Pokémon on several Unova gyms, heavier items, optimal Natures/IVs/EVs on `TR3D` tier 2. It is **not** marketed as **Unbound Insane** (creator-primary: *“designed around unfair challenges”* / *“inherently unfun for most”* — [CREATOR_AND_PLAYER_CALLOUTS.md](../legacy_research/CREATOR_AND_PLAYER_CALLOUTS.md)). Boundless does **not** adopt undocumented switch locks or input-reading as difficulty.
- **Not RR Hardcore:** We **reject** asymmetric player move bans and boss-only permanent weather while the player is forbidden the same tools ([DIFFICULTY_ANATOMY.md](../DIFFICULTY_ANATOMY.md) §3 Lever 5).
- **Roster transparency:** Challenge uses **documented alternate trainer IDs** on Unova gyms/E4 where shipped (see `curriculum.json` `trainer_ids.Challenge`); Johto shares IDs and differentiates via **+4 level offsets** and `TR3D` tier 2 — same engine constraint, called out in [redux/README.md](README.md).

**Suggested one-liner for mode picker:** *“Challenge: stronger teams and levels. Same rules as Normal. Read the guide before you turn it on.”*

---

## EXP at cap — how Edge compares (**#14**)

Expanded peer matrix + code table: **[CAP_EXP_SOFT_VS_HARD.md](CAP_EXP_SOFT_VS_HARD.md)**.

| Hack / mode | At-cap EXP behavior | Player grind feel (documentary) |
| --- | --- | --- |
| **Boundless Edge EXP** (Normal/Challenge) | **No EXP** above cap (`max = EXP(cap+1)−1`) | Hard stop; Rare Candy / trainer battles within band |
| **Radical Red** | **Soft** cap — *“almost no experience”* at milestone ([RR thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-radical-red-version-4-1-released-gen-9-dlc-pokemon-character-customization-now-available.437688/)) | Community norm: **level whole party to each cap** |
| **Run & Bun** | **Hard** cap — no EXP at cap; Endless Candy **stops** at cap; Rare Candies bypass ([Nuzlocke Atlas](https://nuzlockeatlas.com/run-and-bun/)) | Zero-EV + hard cap = sharp stat math |
| **Inclement Emerald** (v1.3+) | **1 EXP/KO** over cap, EVs still apply ([IE thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-inclement-emerald-a-decomp-difficulty-hack-version-1-13.457039/)) | Softer than RR/B2 Edge; Exp-all load-bearing |

**Boundless position:** Edge EXP aligns with **Run & Bun hard** severity on overleveling, but **with full EVs** and **no** Run & Bun’s EV removal — preparation includes **spreads**, not just species. Softer than “1 EXP” only in the sense that we sell **catch-up Rare Candy** post-League; we do **not** use RR-style soft drip.

Implementation: [`src/difficulty_rules.c`](../../src/difficulty_rules.c) `c_hook_clamp_battle_exp_edge`.

---

## Where to surface this copy

| Surface | Status |
| --- | --- |
| [redux/README.md](README.md) | Partial table — link here for prose |
| Strategy Guide PWA mode picker | Backlog **#61** |
| Key System difficulty description | ROM strings — verify separately |