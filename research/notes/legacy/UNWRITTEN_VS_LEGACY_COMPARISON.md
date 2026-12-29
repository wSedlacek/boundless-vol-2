# Boundless Black 2 Vol. II vs. The Pokémon Legacy Series — Design Comparison & Takeaways

> Compares **Boundless Black 2 Vol. I + Layer 2 Vol. II** ([DESIGN_PHILOSOPHY.md](../../../docs/unwritten/reference/DESIGN_PHILOSOPHY.md), [FEATURE_CATALOG.md](../../../docs/nds/FEATURE_CATALOG.md), [DIFFICULTY_ANATOMY.md](../../../docs/unwritten/reference/DIFFICULTY_ANATOMY.md), `nds/payload/`, [docs/unwritten/reference/](../../../docs/unwritten/reference/README.md)) directly against the qualitative creator catalog of **Pokémon Crystal, Yellow/Stadium, Emerald, and X & Y Legacy** ([research/notes/legacy/](README.md)).

---

## 1. Fundamental Mission Comparison

| Dimension | **Pokémon Legacy Series** *(Crystal / Yellow / Emerald / X&Y)* | **Boundless Black 2 Vol. I + Vol. II** |
|---|---|---|
| **Core Thesis** | **"The game your nostalgia remembers"** — vanilla-plus preservationist refinement within each game's native era. | **"Full-sandbox tactical strategy overhaul"** — Gens 1–9 + 128 Megas/G-Max + Unova & Johto engineered around auditable Vol. II doctrine laws. |
| **Species & Type Edits** | **0.0% retypes**, zero future-gen mons/moves/Megas; learnsets first, modest stat nudges, occasional larger underdog/pre-evo lifts. | **201 base retypes (`216` w/ forms)**, **1,080 species/forms**, **301 moves**, **916 custom learnsets**, zero dud Slot 1/2 abilities (`Law 8w`), 0 broken kits across FE National Dex (`Law 8x`). |
| **Verification Model** | Human-driven iterative playtesting (100+ saves in Yellow; veteran + blind tester waves; Crystal v1.1–v1.3 post-launch balance patches). | Automated validator & ROM verification (`tools/unwritten/validate_base.py`, `make test-nds`, `make audit-progression`) across 1,139 trainers, 219 encounter tables, 532 evo edges, 128 Megas, and 29 NARCs. |
| **Difficulty Architecture** | **Normal** = classic rules (Shift/Set, bag items, no caps) + better teams; **Hard** = Set + No Items + Caps on *identical* teams; **Hardcore** = Hard + Permadeath. | **Easy** = Caps OFF, Shift/Set, Bag Items ON, `0 IV / 0 EV / Neutral`; **Normal** = Full-game Edge EXP Caps ON, **Forced Set**, **No Bag Items**, organic mid-tier IVs/EVs; **Challenge** = Same shared player caps, Forced Set, No Bag Items, native `+1..+4` enemy levels above cap, dedicated Challenge boss rosters + `508` effective EVs. Built-in opt-in **Nuzlocke Challenge** in Layer 1. |
| **Nonlinear Progression** | Dynamic badge-count scaling across Crystal Badges 5–7, Yellow Badges 4–6, and Emerald Brawly. | Dynamic badge-count level scaling across nonlinear **Johto Act II Gyms** (`72→74→76→78→80`) via `nds/payload/difficulty_rules.c` (`kAct2Gyms` synced to `kJohtoBaseCaps[jb]`). |
| **Combat Fairness & RNG** | Keeps select iconic RNG spice (Sheer Cold Walrein, Double Team + Octazooka Kingdra, BrightPowder Crobat, Quick Claw Aggron/Blissey). | **Strict Zero RNG Robbery (`Law 3`)** — 0 BrightPowder, Quick Claw, King's Rock, Double Team, Minimize, or OHKO moves on AI trainers, including all 6 Battle Subway & PWT NARCs (`7,136` sets sanitized). |
| **Information Transparency** | **Self-contained in-game Pokédex** (stats, learnsets, TMs, evos, encounter %) + **in-game Summary IV/EV/HP viewer**; minimal external docs needed. | **In-battle HUD** (`Battle Scan` + `Battle Info HUD` dual-type badges/effectiveness/capture `%` pills) + **native in-game Strategy Guide Pokédex** (`OV 302`/`OV 298`: live base stats, abilities, type chart, interactive evolutions, 4-tab `MOVES` inspector, curated Mega/Regional entries) + **native-BW2 DexNav** + **Svelte 5 Strategy Guide & Client-Side VCDIFF Patcher PWA (`web/`)**. |
| **Economy & QoL** | Thematic regional TM/Berry shops, `$10` Repels, Bag Auto-Sort (Yellow), removable HMs, fast healing/saving, default-unlocked Friend Safari (XY). | Lean Standard PokéMarts (`mart_0..4 <= 8` added items) + thematic Specialty/TM clerks, `₽10` Repels, **Bag Auto-Sort**, Fast Pokémon Center, Always-On Quick Save, Reusable Battle Held Items, `SELECT` Quick Menu (Portable PC, Season, Fake RTC), and 20/20 zero-grind Hidden Grottos (100% 256-step respawn). |
| **Story & World Polish** | **Flagship strength** — Giovanni Radio Tower payoff, 2-part Oak→Mew arc, Maxie/Mt. Pyre/May/Wally/Wallace rewrites, full XY character/Team Flare/Diantha/*Legends: Z-A* overhaul. | Light narrative touch — **34** de-spoilered Law 2 Gym Guide/League briefings, Johto Unova-Champion recognition lines, and Cameo Mega nods (`a/0/0/3`); main Unova/Johto story scripts largely untouched. |
| **Postgame Facilities** | Dedicated overhauls of **Battle Tower** (themed Lv 10–100 floors), **Trainer Hill**, **Battle Frontier** (Doubles Symbols, less RNG), **Battle Chateau**, and **Super Maison**. | Massive **Johto second region + 12 Multiverse Superbosses + Red**, **Law 3-sanitized Battle Subway & PWT (`7,136` sets)**, and dynamically cap-clamped Black Tower / White Treehollow boss trainers. |

---

## 2. Where Boundless Black 2 Vol. II Leads or Matches Legacy

Preserve these clear advantages — do not dilute them when borrowing Legacy lessons:

1. **Automated Structural & Ecological Guarantees:** `Law 8a–8y`, `Law 6c–6d`, and `Law 12` eliminate entire classes of human oversight (0 broken kits, 0 signature leaks, 0 1%-only grinds, 100% ecology/pre-evo visibility, 100% Mega-Boss → Mega-Stone parity, and C-vs-JSON cap sync under `Law 1c`).
2. **True Zero RNG Robbery (`Law 3`):** Refusing Quick Claw, BrightPowder, Double Team, and OHKO cheese across every story trainer, postgame boss, and all 6 Battle Subway / PWT NARCs creates cleaner tactical puzzles than Emerald's Octazooka+Double Team Kingdra or Crystal's BrightPowder Crobat.
3. **In-Battle Tactical Clarity & Companion Tooling:** `Battle Scan` + `Battle Info HUD` + Boundless enemy AI policy ([AI.md](../../../docs/nds/AI.md)) + in-game Strategy Guide Pokédex + Svelte 5 PWA (`web/`) with client-side VCDIFF patching make Vol. II's complex Gen 1–9 + 201-retype sandbox genuinely readable without command-line patching friction.
4. **3-Tier Challenge Architecture + Nonlinear Johto Scaling:** Dedicated Challenge boss rosters, monotonic `Easy < Normal < Challenge` IV/EV/Nature separation, and dynamic badge-count scaling for Johto Act II Gyms give Challenge Mode and open-order Johto structural depth beyond simple item bans.
5. **No 1% Encounter Grinds (`Law 8c`):** The `>= 5%` standard / `4%` curated ultra-rare floor beats Legacy's remaining 1% grinds (Granite Cave Beldum, Power Plant Raichu, unchanged Feebas).
6. **Lean Marts & De-Spoilered Tactical Briefings:** Standard PokéMarts stay uncluttered while specialty/TM clerks preserve counterplay access, and Gym Guides foreshadow boss mechanics rather than dumping verbatim 6-mon spoilers.

---

## 3. Remaining Open Comparisons & Evaluation Areas

These are the remaining genuine design differences or open evaluation areas where Legacy offers a useful contrast to current shipped Vol. II:

### 1. Show Hidden Power Type on the Summary Screen
- **Legacy Precedent:** Crystal v1.2, Yellow, Emerald, and X & Y Legacy expose Hidden Power type in-game.
- **Current State:** Pokédex Strategy UI is shipped, while displaying a Pokémon's Hidden Power type directly on the Summary Stats/Move page remains an open Layer 1 QoL candidate.

### 2. Normal Mode Accessibility Cliff (Deliberate Design Contrast)
- **Legacy Precedent:** All four Legacy games keep **Normal Mode** on classic Pokémon rules (Shift/Set choice, bag items allowed, no forced cap) and reserve Forced Set + No Items + Level Caps for **Hard Mode**.
- **Current State in Vol. II (`nds/payload/difficulty_rules.c`):** **Normal Mode** enforces **Forced Set**, **No Battle Bag Items**, and **Edge EXP Caps**. Players who want Shift mode or emergency Potions step down to **Easy Mode**, which lowers enemy teams to `0 IV / 0 EV / Neutral Nature` and removes caps.
- **Open Product Question:** Keep Easy/Normal/Challenge boundaries as currently defined (tracked in [DESIGN_DECISION_LOG.md](../../../docs/unwritten/reference/DESIGN_DECISION_LOG.md)), or consider either restoring Shift/Set choice in Normal or softening Easy's stat drop so relaxed-rule players have a closer middle ground.

### 3. Early-Game Mega Timing (Burgh Lv 24 `Mega Scizor` Exam vs. Mega Ring Unlock)
- **Legacy Precedent:** X & Y Legacy keeps **Gym 3 (Korrina, Lv 30)** Mega-free right before the player earns the Mega Ring, debuts enemy Megas at **Gym 4 (Ramos)** with an attrition Mega (`Mega Venusaur`), and places **Pinsirite in Santalune Forest (pre-Gym 1)** purely to teach blind players that Mega Stones are scattered in the overworld.
- **Current State in Vol. II:** Normal and Challenge Burgh field **Lv 24 `Mega Scizor`** as an intentional first Mega exam whose victory awards **`Scizorite` + Mega Ring**, opening symmetric Mega vs. Mega from Elesa (Badge 4) onward (see [PREP_WINDOW_MEGA_AND_MART_AUDIT.md](../audits/PREP_WINDOW_MEGA_AND_MART_AUDIT.md)).
- **Evaluation Focus:** Validate Split 0–3 wipe rates in blind Normal playtests to confirm whether Lv 24 `Mega Scizor` plays cleanly as an exam or creates an early wall.

### 4. BW2 Early Pacing Traps (Inspired by Emerald & XY Legacy)
- **Legacy Precedent:** Emerald Legacy's optional fast-travel prompts (Meteor Falls, Flannery, Norman) and XY Legacy's **optional Parfum Palace + Glittering Cave fast travel** (~60 minutes saved) were major pacing wins.
- **BW2 Equivalent Targets to Evaluate:** Making the mandatory **Pokéstar Studios movie tutorial** (between Roxie and Castelia) skippable/optional, or streamlining **Join Avenue** / **Plasma Frigate** password tedium (e.g., a quick-heal NPC on the Frigate deck).

### 5. Deeper Narrative Tissue & Postgame Facility Modes
- **Legacy Precedent:** Yellow's post-Champion NPC recognition, Emerald's Maxie/Archie/May/Wally/Wallace rewrites, XY's Scientist/Diantha arcs, and custom postgame facilities (Crystal's themed Battle Tower, Emerald's Doubles Frontier, XY's Battle Chateau & Super Maison).
- **Current State in Vol. II:** All 34 `a/0/0/3` briefings/intros (Gym Guides, Johto Unova-Champion recognition, Cameo Mega nods) and Law 3 sanitation of all 6 Battle Subway / PWT NARCs are shipped. Deeper story rewrites (e.g., Hugh/Colress/Ghetsis Mega dialogue, multiverse superboss pre-battle intros) and bespoke new PWT/Subway formats remain optional future polish.

### 6. Structured Blind-Playtest Waves (Crystal v1.1–v1.3 Playbook)
- **Legacy Precedent:** Automated validation proves mathematical consistency; **blind playtesting** proves *felt pacing, money flow, early-game difficulty spikes, and unexpected centralizing picks* (like Crystal v1.0 Heracross pre-Whitney or XY's Korrina Lucario).
- **Evaluation Focus:** Track five telemetry checkpoints on blind Normal + Challenge runs: (1) early Pokédollar balance with `₽100` Balls and `≤ ₽10,000` TMs, (2) Split 0–3 wipe rate (especially **Burgh Lv 24 Mega Scizor**), (3) whether any early gift/trade centralizes teams, (4) Johto Act II dynamic-scaling branch feel, and (5) how often blind players need the external PWA despite Battle Scan and the Strategy Pokédex.

---

## 4. Quick Summary Table — Open Evaluation Items vs. Legacy

| # | Evaluation Item | Layer | Effort | Impact | Legacy Precedent |
|---|---|---|---:|---:|---|
| 1 | **Hidden Power type on Summary screen** | Layer 1 | Medium | **High** | Crystal v1.2, Yellow, Emerald, XY |
| 2 | **Re-evaluate Normal Mode Forced Set / No-Items cliff** | Layer 1 | Low | **High** | All 4 Legacy games |
| 3 | **Blind-test Burgh Lv 24 `Mega Scizor` exam vs. Mega Ring timing** | Layer 2 | Low | **High** | XY Korrina (Lv 30, no Mega) → Ramos (Gym 4) |
| 4 | **Optional Pokéstar Studios skip & Plasma Frigate pacing QoL** | Layer 1 / 2 | Med-High | **Medium-High** | Emerald fast-travel, XY Parfum Palace |
| 5 | **Expanded `a/0/0/3` boss intros & optional custom PWT/Subway formats** | Layer 2 | Med-High | **Medium** | Yellow/Emerald/XY dialogue & facilities |
| 6 | **Blind-playtest telemetry pass (Splits 0–3, Johto Act II, economy)** | Playtest | Medium | **High** | Crystal v1.1–v1.3 iterative patches |
