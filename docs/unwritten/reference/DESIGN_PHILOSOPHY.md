# Boundless Black 2 Vol. II — Evidence-Backed Design Philosophy

> This document synthesizes empirical data from **`research/romhack_analysis.sqlite`** (**21 ROM hacks across Gens 1–8**: `15,576` trainers, `3,213` milestones, `47,204` trainer Pokémon, `19,439` encounter records, `301,472` full movepool rows across level-up/evo/TM/HM/tutor/egg, `2,299` evolution edges, `719` TM/HM/Tutor availability & investment records, `8,411` species diffs, `6,000` move diffs, and `32` creator design-intent notes) into concrete, enforceable design rules for **Boundless Black 2 Vol. II**.
>
> Companion evidence handbooks:
> - [Vol. II balance audit](BALANCE_AUDIT.md) covers the 25 audit sections, enforcement levels and reproducible findings from `make audit-balance`.
> - **[TEAM_DESIGN_CASE_STUDIES.md](TEAM_DESIGN_CASE_STUDIES.md)** — Verbatim synergy engines, character arcs, Gym Trainer foreshadowing, Johto audit, Wild BST ceilings, and Boundless AI policy design notes.
> - **[DIFFICULTY_ANATOMY.md](DIFFICULTY_ANATOMY.md)** — Quantitative dissection of what makes battles difficult across Legacy, Drayano, Cascade, Radical Red (Normal vs. Hardcore), Run & Bun, and Emerald Kaizo, plus our Easy/Normal/Challenge knobs.
> - **[research/notes/legacy/README.md](../../../research/notes/legacy/README.md)** — Complete creator-intent catalog across all Pokémon Legacy release scripts (Crystal, Yellow/Stadium, Emerald, X & Y) and **[UNWRITTEN_VS_LEGACY_COMPARISON.md](../../../research/notes/legacy/UNWRITTEN_VS_LEGACY_COMPARISON.md)** actionable design audit.

---

## 1. Comparative Creator Schools (What the Data Shows)

We grouped the 21 ingested hacks into four creator schools and measured how they actually build milestone bosses and rebalance Pokémon (`research/scripts/deep_analysis.py`):

| Creator School | Studied Hacks | Milestones | Lead Utility % | Lead Item % | Ace Setup % | Ace Item % | Ace Lv vs Avg | Species Avg / Med BST Lift | Retype % | Ability Change % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Legacy Team** | Yellow, Crystal, Emerald, **X&Y Legacy** | 555 | `33.9%` | `34.4%` | `13.9%` | `50.1%` | `+0.64` | `+23.3 / +15` | `0.0%` | `50.5%` |
| **Drayano** | FRO, SGSS, BB1, BB2 Redux, RenPlat, RRSS | 712 | `34.4%` | `52.8%` | `18.5%` | `62.5%` | `+0.93` | `+21.1 / +10` | `54.4%` | *(varies)* |
| **Buffel Saft** | Eternal X/WY, Photonic Sun/PM, Inclement Em | 228 | `40.8%` | `81.1%` | `16.2%` | `81.1%` | `+0.11` | `+17.6 / +15` | `59.6%` | *(varies)* |
| **Tactical / Modern** | Cascade W2, Sterling Silver, Radical Red, LumiPlat, VW+ | 645 | `51.2%` | `81.2%` | `24.3%` | `83.3%` | `+0.46` | `+38.9 / +30` | `37.2%` | `38.6%` |

### Core Synthesis for Boundless Black 2 Vol. II
We deliberately combine the strongest proven techniques from each school rather than blindly copying any single one:
- **From Legacy Team (especially X&Y, Crystal, Emerald Legacy):** Disciplined team-size scaling (`3 → 5 → 6` mons), **clean route pacing**, **cohesive single-mechanic Gym identities**, **explicit town trades/gifts as counterplay anchors**, **pre-evolution buffs for late-evolving lines**, and **rebalancing the curve so Global EXP Share works intentionally**.
- **From Drayano (Renegade Platinum, BB2 Redux, SGSS, RRSS):** **Ace spotlight (`+1` level above team average)**, **signature Gym TM woven into the boss's identity** (e.g. Cheren Work Up, Korrina Power-Up Punch), **anti-weakness type-resist berries**, and **thoughtful, modest underdog lifts** so weak lines feel rewarding.
- **From Buffel Saft & Cascade White 2 (Eternal X, Inclement Emerald, Cascade W2):** **Dedicated utility/field leads**, **real coverage moves that punish mono-type sweeping**, **transparent tactical depth paired with Battle Scan**, and **hazard-/immunity-aware enemy AI policy** that rewards defensive pivoting over glass-cannon spam.
- **From Run & Bun / Dekzeh & Unbound / Skeli:** **Curated encounter economy over Dex bloat** (every route slot earns its keep) and **mechanically distinct boss puzzles** with multiple discoverable answers.

---

## 2. Backward-From-Milestones Curriculum (The 5-Step Loop)

Every split in Unova and Johto is engineered in strict backward order:

1. **Define the Milestone Exam First:** Every Gym Leader, Rival, Evil Team Admin/Boss, Elite Four, Champion, and Johto/Mt. Silver boss owns one crisp mechanical identity (e.g., Weather + Screens, Baton Pass / Setup Chain, Trick Room, Terrain + Pivot, Hazard + Status/Hex, Priority/Unburden, Double-Battle Synergy) plus a memorable signature Ace.
2. **Work Backward to Leading Trainers (Signposting & Teaching):** Preceding route/gym trainers introduce the upcoming milestone's mechanic in miniature (e.g., a 2-mon gym trainer running a mini Baton Pass or Weather pair before the Leader runs the full strategy), with battle dialogue tuned where helpful so early lessons feed directly into the next milestone.
3. **Place Multiple Intended Solutions Along the Route:** Every milestone must have **at least 3 distinct viable counterplay paths** seeded across the split's wild encounters, DexNav/grottos, town trades, gifts, and TMs (e.g., X&Y Legacy placing a `Bergmite` trade in Santalune before Viola and `Rotom` in Snowbelle before Wulfric; seeding `Roar`/`Whirlwind`/`Haze`/`Clear Smog`/`Taunt`/`Unaware` ahead of a setup/Baton Pass boss).
   - **Discovery gradient:** Splits 1–2 signpost solutions clearly; Splits 3–5 expect active reading of trainer cues + Battle Scan; Splits 6–8 and Johto expect full mastery of pivoting, items, and counter-building.
4. **Keep Route Trainers Lean & Self-Consistent:**
   - **Empirical rule:** Regular trainers average **2.2–2.9 mons** with **≤15% held items** (matching BB2 Redux `13.6%`, RenPlat `8.6%`, Sterling Silver `7.8%`, Legacy `5–7%` — explicitly rejecting Emerald Kaizo's `75.8%` route-item exhaustion).
   - Every regular trainer's team reflects their trainer class and local ecology, with zero random OHKO/evasion cheese.
5. **Thematic, Curated Wild Encounters Within Split Power Bounds:**
   - Preserve Boundless Black 2's thematic Gen 1–9 ecology while reducing route bloat from Base BB2's **21.05 species/location** down to a disciplined **≤15 curated species/location** (`11.3` avg) across methods (grass, dark grass, water, fishing, DexNav, grottos), ensuring no early-route pseudo-legendary/stat-stick inflation while every split supplies real type & utility breadth.

---

## 3. Concrete Team-Building Techniques (Proven Across 3,213 Milestones)

### Slot Architecture Template (Milestone Bosses)
Derived directly from X&Y Legacy, Drayano, Buffel Saft, and Cascade White 2:
- **Slot 1 — The Setter / Tone-Setter Lead (`~40–50%` utility leads):** Establishes the fight's lesson on Turn 1. Proven patterns:
  - *Field/Screen setter:* `Carbink @ Smooth Rock` (Sandstorm + Reflect + Rock Tomb), `Gigalith @ Smooth Rock`, `Aromatisse` (Aroma Veil blocks Taunt + Trick Room), `Abomasnow` (Snow Warning).
  - *Momentum / Disruptor:* `Mienfoo` (Fake Out + Knock Off + Power-Up Punch + Baton Pass), `Jumpluff @ Occa Berry` (Sleep Powder + Leech Seed + U-turn), `Dedenne @ Sitrus Berry` (Nuzzle + Electric Terrain).
- **Middle Slots — Type-Hole Pluggers & Synergy Enablers:** Cover the gym's primary weaknesses through dual typings, immunity abilities (`Levitate`, `Dry Skin`, `Thick Fat`, `Water Absorb`, `Sap Sipper`, `Storm Drain`, `Flash Fire`), or **Type-Resist Berries** (`Occa`, `Rindo`, `Shuca`, `Yache`, `Chople`, `Colbur`, `Kebia`).
  - *Example (X&Y Legacy Clemont):* `Rotom` (Levitate + Blizzard) + `Heliolisk` (Dry Skin + Surf) both punish mindless Ground-type sweeps without breaking the Electric theme.
- **Final Slot — The Signature Ace (`+1` level over team avg, `Sitrus Berry` / `Life Orb` / `Mega Stone` / `White Herb` / `Focus Sash`):** Rewards the team's setup or demands an explicit answer (e.g. `Hawlucha @ Sitrus Berry` Unburden + Acrobatics, `Azumarill @ White Herb` Superpower, `Mega Mawile` under Trick Room, `Avalugg @ Custap Berry` Sturdy).
- **Battle Format Variety:** Use **Double Battles** selectively (`~10–20%` of milestones, like Cascade W2 `8.2%` and Emerald Legacy `35.9%`) where partner synergies (`Friend Guard` + `Tailwind`, `Fake Out` + `Trick Room`, `Surf` + `Water Absorb`/`Dry Skin`) shine.

The [tactical audit](BALANCE_AUDIT.md#tactical-review-and-regression-coverage) counts one primary battle per milestone. The two Unova cameos with paired leads are Wattson and Nessa. Hilda and Hilbert use Doubles on Mt. Silver. Together with the three scripted tag encounters, that gives seven of 62 milestones (11.3%).

### Approved Held-Item Escalation Curve & Ban List
Backed by frequency counts across 9 difficulty hacks (`research/scripts/analyze.py`):
- **Early Splits (Badges 1–2):** `Oran Berry`, `Berry Juice`, `Muscle Band` / `Wise Glasses`, occasional `Smooth Rock` / `Occa`–`Chople` resist berry on the lead/ace.
- **Mid Splits (Badges 3–5):** `Sitrus Berry` (234 uses), `Lum Berry` (367), `Expert Belt` (60), `White Herb` (97), `Air Balloon` (52), `Eviolite`, Type-Resist Berries, and early `Mega Stones`.
- **Late Splits & Johto (Badges 6–16):** `Leftovers` (427), `Life Orb` (392), `Focus Sash` (304), `Assault Vest` (75), `Choice Band/Scarf/Specs` (114+), `Custap Berry`, `Weakness Policy`, full `Mega Stones`.
- **Explicitly Banned Items for AI Trainers (Anti-Patterns):** `Bright Powder` (65 legacy uses), `Lax Incense`, `Quick Claw` (50), `King's Rock` flinch cheese, and OHKO moves (`Sheer Cold`/`Fissure`/`Horn Drill`/`Guillotine`) — enemy difficulty must come from strategy, never RNG robbery. *(Player-obtainable items remain untouched under Law 12a.)*

---

## 4. Evidence-Backed Balance Rules (Moves, Abilities & Species Across Gens 1–9)

### Move Buff Rules (Consensus Across 6–9 Independent Hacks)
Our BB2 `v1.1.0` + Definitive Moves base already includes `758` moves from Base `v1.1.0` (including official Gen 7–9 buffs like `Leech Life` 80, `Knock Off` 65, `Rock Tomb` 60, `Pin Missile` 25) plus `63` extra unique moves (`64` slots, bringing the total to `822`). Vol. II ships **301** rebalanced moves (including Pokémon Champions 2026 adjustments) targeting proven dead slots and accuracy frustration:
1. **Dead HM / early utility moves:** `Cut` (50→65 BP Grass, 100% acc), `Rock Smash` (40→60 BP Fighting, 50% Def drop), `Strength` (80→85 BP Rock, 100% acc), `Fly` (90→95 BP Flying, 100% acc).
2. **Starved physical/mid-game STAB gaps:** `Shadow Punch` (60→75 BP), `Poison Tail` (50→85 BP) / `Poison Fang` (50→65 BP), `Astonish` (30→45 BP), `Disarming Voice` (40→55 BP), `Parabolic Charge` (65→75 BP, 15 PP), `Mystical Fire` (75→80 BP), `Arm Thrust` (15→20 BP/hit).
3. **Accuracy QoL (no 75–85% frustration on staple bread-and-butter STAB):** Unreliable staples (`Rock Slide` 95%, `Air Slash` 85 BP / 100%, `Zen Headbutt` 90 BP / 100%, elemental fangs 100%) are lifted into clean 95–100% bands while high-risk nukes (`Focus Blast`, `Hydro Pump`, `Fire Blast`, `Hurricane`) stay appropriately risky.

### Species & Ability Balance Rules (Full-Sandbox Holistic Rebalance Across Gens 1–9)
While **Vol. I** preserves authentic vanilla Boundless Black 2 stats/typings for players relying on veteran muscle memory, **Vol. II** explicitly treats veteran knowledge as a non-goal and pursues a **Full-Sandbox Holistic Rebalance** where every playable Pokémon choice feels impactful and exciting:
1. **Zero Dud Slot 1/2 Abilities Across the Entire Dex:** Every playable non-legendary fully-evolved Pokémon rolls **two distinct, build-defining abilities** in Slots 1 & 2 — no `Keen Eye`, `Run Away`, `Cute Charm`, `Big Pecks`, `Pressure`, `Limber`, `Hyper Cutter`, `Shell Armor`, `Sand Veil`, `Snow Cloak`, `Moody`, `Own Tempo`, `Oblivious`, `Tangled Feet`, `Steadfast`, `Damp`, `Sticky Hold`, `Frisk`, `Gluttony`, `Healer`, `Unnerve`, or starter-pinch filler trapping wild catches in dead rolls.
2. **All 27 Starter Lines (Gens 1–9) Powerful From Level 5:** All 54 starter pre-evolutions mirror their final evolution's dual powerhouse abilities from Level 5, and all 27 final stages hit crisp `540–545` BST with distinct typings and learnsets.
3. **Full-Sandbox Stat Clarity & Holistic Kit Synergy (1,080 Species/Forms + 920 Learnsets + 128 Synced Megas):** Trim wasted mixed-stat bloat, elevate underperformers across Gens 1–9 to crisp `500–545` BST archetypes, pair 3-pillar audited retypings (`Meganium` Grass/Fairy, `Blastoise`/`Kingler` Water/Steel, `Hypno` Psychic/Dark, `Pinsir` Bug/Ground, `Florges` Fairy/Grass, `Lilligant` Grass/Fairy, `Dudunsparce` Normal/Ground, `Samurott` Water/Fighting, `Rapidash` Fire/Fairy, `Carnivine` Grass/Steel, `Heatmor` Fire/Steel, `Glalie` Ice/Rock, etc.) with native `a/0/1/8` level-up STABs & synergy moves, and keep every wild encounter compliant with Law 9a split BST ceilings.
4. **Fix Late-Evolving Pre-Evolutions (X&Y Legacy Lesson):** Smooth unreasonable Gen 5–9 evolution levels (`Larvesta`, `Deino`, `Pawniard`, `Rufflet`, `Vullaby`, `Mienfoo`, `Golett`, `Noibat`, `Dreepy`, etc.) in `a/0/1/9` so they evolve inside the split where they belong.

---

## 5. Full Movepools, TM Economy & Player Investment Rules (`research/scripts/analyze_movepools.py`)

A counterplay tool does not exist for a milestone unless a player can **actually obtain it at or before that split at reasonable investment**. Analyzing `301,472` movepool entries and `719` TM/HM/Tutor availability records across the Legacy games, Cascade White 2, Radical Red, and Boundless Black 2 reveals four concrete rules:

### Campaign progression checks

Every Vol. II build checks the following rules against the patched game data. They apply to both graphics variants.

- **Preparation.** Use the earliest incoming cap for each difficulty and legal badge order. Easy has no cap. Recommended training levels never unlock a route or make an optional trainer mandatory. Preserve the shared Pokémon Center script and existing paid tutors. The counterplay model accepts level moves and verified TMs. SELECT recall can recover a learned move. It cannot grant a tutor move.
- **Moves and forms.** Every declared addition must survive merging and trimming by its promised level. Record specific battle commitments in [progression_policy.json](../../../data/unwritten/base/progression_policy.json). Each move entry gives the gym trainer ID, species, move and exact first level. The move must still fit in the four most recent moves at both caps. An evolved form’s learnset does not establish access to that form. Evolution entries specify the applicable mode and deadline separately. Setter entries count distinct party members.
- **First encounters.** For every gym and season, protect the reviewed probability of finding a listed counter and the probability after losing the strongest area. The two values in each floor pair use that order. Use one roll per displayed area. Keep alternate grass, fishing, gifts and seasonal detours separate. The [campaign audit](../../../research/notes/audits/CAMPAIGN_AUDIT.md) describes the sample and its limits. A lower result calls for reviewing access and the counter list before changing an encounter table. An intentional change to a floor requires a documented balance rationale.
- **Prizes.** Preserve inherited prizes. Declare a location and item together for new rewards. Keep alternate starter rosters tied to one reward and distinguish repeat opponents. A reward in a trainer header alone does not prove access.

Run `make validate-unwritten-base` for the build checks. For intentional changes to the planner, run `make refresh-progression` and review both generated files. This leaves the policy untouched. After rebuilding Vol. II and the guide, run `make verify-docs audit-progression`. Review the move windows in `build/level_windows.csv` for moves displaced by the four-slot limit, late attacks and tradeoffs from early evolution. These review flags alone do not establish a balance defect.

### 5.1 Investment Tier Standard (T1–T5)
Every TM, HM, and Move Tutor in our Vol. II is graded by player friction (`tm_availability.investment_tier`):
- **Tier 1 (Free / Main-path):** Story gifts, Gym rewards, main-route pickups. *Target: 35–45% of story TMs (matching X&Y Legacy's 42%).*
- **Tier 2 (Light detour / Affordable Mart `≤$10,000`):** Optional town NPCs, side dungeon pickups, affordable regional PokéMarts. *Target: 35–40% of story TMs.*
- **Tier 3 (Moderate investment):** Expensive Dept Store nukes (`$30k–$70k`), Surf/Strength backtracks, or modest shard tutors (`2–4` shards).
- **Tier 4 (High grind — minimize!):** PWT / Battle Subway BP shops (`6–48 BP`), Game Corner coin grinds, `8–12` Shard tutors, daily RNG lotteries. **Never lock a milestone's intended counterplay tool in Tier 4!**
- **Tier 5 (Postgame / Johto):** Reserved for endgame luxuries, Johto progression rewards, and post-Champion power spikes — never basic mid-game utility.

### 5.2 Shipped TM & Tutor Economy Fixes in Vol. II
Our SQLite audit (`research/scripts/analyze_movepools.py`) exposed four vanilla-BW2 economy bottlenecks inherited by Base Boundless Black 2, all addressed in Vol. II:
1. **Unblocked Core Counterplay TMs Formerly Trapped in Split 8 or BP Grind:**
   - In Base BB2, `TM05 Roar` and `TM12 Taunt` waited until Split 8 (Route 23) while `TM17 Protect`, `TM31 Brick Break`, `TM89 U-turn`, `TM75 Swords Dance`, and `TM10 Hidden Power` were locked behind Tier 4 PWT BP grind.
   - **Shipped in Vol. II:** Early and mid-game tactical counterplay TMs (`Protect`, `Taunt`, `Roar`, `U-turn`, `Brick Break`, `Reflect`/`Light Screen`, `Will-O-Wisp`, `Thunder Wave`, Weather TMs) are placed ahead of the milestones that test them as Tier 1–2 field pickups, NPC gifts, or affordable regional Mart stock (**`140` Split 0–8 Mart TMs `<= ₽10,000`**), eliminating repetitive BP farming for core strategy moves.
2. **Accessible Shard & Coverage Economy:**
   - Vanilla BW2 gated key Move Tutor coverage (`Ice/Fire/ThunderPunch`, `Earth Power`, `Knock Off`, `Drain Punch`, `Giga Drain`, `Roost`, `Tailwind`, `Heal Bell`) behind heavy shard dust-cloud grinds.
   - **Shipped in Vol. II:** Core coverage and utility moves are made directly reachable through custom level-up learnsets, affordable TMs, and stocked regional marts/shards (Driftveil/League Marts), so mid-game team building never depends on dust-cloud farming.
3. **Solved the Postgame Day Care / Egg Move Deadlock:**
   - Route 3 Day Care remains postgame in BW2, so Egg Moves alone cannot serve Splits 1–8 counterplay.
   - **Shipped in Vol. II:** High-impact counterplay moves (`Encore`, `Yawn`, `Haze`, `Clear Smog`, `Roar`, `Wish`, `Rapid Spin`) are surfaced directly into species' **`a/0/1/8` level-up learnsets** and story TMs, while `a/1/2/4` adds **`171` retyped breedable egg-move lines** paired with Split 5 `Ditto` (`5%` in Chargestone Cave B2F) for postgame breeding.
4. **Full TM96–TM199 Progression Without Anti-Fun Removals:**
   - Unlike Cascade White 2's replacement of 48 base TMs, Boundless Black 2 already provides TM96–TM199 via `TML1` (`a/0/2/5[1687]`). Vol. II keeps fair utility TMs (`Protect`, `Roar`, `Taunt`, `Trick Room`, `U-turn`) intact and distributes modern/Johto staples (`Stealth Rock`, `Drain Punch`, `Giga Drain`, `Roost`, `Dark Pulse`, `Dragon Pulse`, `Earthquake`, `Stone Edge`, `Sludge Bomb`, `Flash Cannon`) across the Unova and Johto progression curve rather than dumping them into postgame.

### 5.3 Split Counterplay Verification Gate (Automated SQLite Check)
Before finalizing any milestone split `S` in Unova or Johto, we run a query against `encounters` ⋈ `pokemon_evolutions` (≤ split cap) ⋈ `pokemon_learnsets` (Level-Up ≤ cap ∪ TMs/Tutors at `split <= S, tier <= 2`) to verify:
- Every milestone gimmick has **≥3 distinct species lines** reachable at `tier <= 2` that counter it via **Level-Up or low-investment TM/Tutor** (not locked behind Tier 4 grind or Postgame Day Care).

---

## 6. Difficulty Mode Scaling (Easy / Normal / Challenge)

Informed directly by **Radical Red 4.1**, **BB2 Redux 1.4**, and **Pokémon Unbound**:

| Mode | Level Caps | Battle Style | Options Menu | Team, IV/EV/Nature & Engine Tuning (`TR3D` Law 3) |
|---|---|---|---|---|
| **Easy (Classic Rules)** | **OFF** (`Hook_Difficulty_GetLevelCap` returns `0`) | Player choice (Shift / Set) | No Level Cap row; **Bag items allowed in battle** | **Classic-rules light organic tier (`1–20` IVs · `0–240` light EVs · Neutral Natures except Pinnacle Aces)** strictly below Normal on every trainer via `Hook_TrainerParty_Difficulty` (`a/0/9/2[1329]`) + B2W2 native `-1..-5` dynamic level scaling + Normal rosters & brisk Law 17 routes (early game `Lv <= 14` starts at `1–7` IVs / `0` EVs; **Bianca** stays `<= 6` IV / `<= 16` scattered EVs); AI threat-forecasting opcodes only consider **actually revealed player moves** (never unrevealed slots or 0-PP moves) |
| **Normal** | **ON** (Shared Edge EXP Cap: Unova `13→62`, Johto/Red `66→80→87→90→95`; major boss Aces sit `+1` above cap) | **Forced Set** | No Level Cap row; **Set/Shift row hidden**; **Native No Bag Items in Trainer Battles** (`client->noItemFlag` on human player clients `clientType == 0`; Wild allows Poké Balls) | **Middle-tier organic progression** strictly between Easy and Challenge (`Easy < Normal < Challenge` on every trainer): early game starts gently (`4–12` IVs, `0–80` EVs); story-incompetent trainers (**Bianca**) remain modest/unfocused (`<=12` IV, `<=40` scattered EVs, Neutral) even late-game; late challenging route trainers (`180–272` EVs) and iconic bosses (`200–292` EVs) climb smoothly without turning Normal into Challenge; **perfect `31 IV / 508 EV` is strictly reserved for AT MOST ONE Pokémon (the Ace)** on the `6` Pinnacle apex trainers (**Iris, Cynthia, Lance, Hilda, Hilbert, Red** — even Red's other 5 Pokémon stay `< 31` avg IV and `<= 312` EVs); AI threat-forecasting opcodes only consider **revealed moves + visible STAB threats** (hidden non-STAB coverage stays hidden until revealed, and 0-PP moves are excluded) |
| **Challenge** | **ON** (Same shared Edge EXP Cap as Normal: Unova `13→62`, Johto/Red `66→80→87→90→95` so native `+1..+4` bonus levels stay active above you) | **Forced Set** | No Level Cap row; **Set/Shift row hidden**; **Native No Bag Items in Trainer Battles** (`client->noItemFlag` on human player clients `clientType == 0`; Wild allows Poké Balls) | **Full competitive tactical exam** strictly above Normal on all `1,272` trainers: B2W2 `+1..+4` native zone level scaling active above your cap (`+1..+4` on Challenge boss Aces up to **Lv 99** Mt. Silver Red; zero Unova postgame `+5` leaks in `a/0/1/2`; all 18 boss headers share `aiFlags = 0x07` Basic+CheckBadMove+Expert + native BW2 AI), `18/18` dedicated Challenge Gyms/E4/Champions (`tr_764..781`) with `+1` synergy slots, full competitive held items & distinct roster threats + **doctrine-enforced optimal competitive Natures, IVs & EV spreads** (`0 Spe IV` on slow Trick Room/Gyro Ball users, zero anti-stat natures, ramping smoothly from `128–192` EVs early to full `31 IV` + **508 effective EVs** competitive teams from Split 6+ (`Lv >= 44`) through Mt. Silver Red once players have Castelia/Driftveil Mints, Power Items & Vitamins) |

---

## 7. Johto Post-Game Curve (Olivine-First Entry & Open Non-Linear Act II)
In Boundless Black 2, the player sails from Unova directly into **Olivine City** (`bank 698`), with Route 38 closed until Amphy is healed at the Glitter Lighthouse (`bank 719`). That makes Johto an **Olivine-first progression with an open multi-branch midgame**:
- **Act I (Linear Entry):** `Chuck (Cianwood, 64–66)` → `Jasmine (Olivine, 66–68)` → `Morty (Ecruteak, 68–70)`.
- **Act II (Open Non-Linear Branches — Dynamic Badge Scaling):** After Morty, players can explore **West/South** (`Falkner → Bugsy → Whitney`) OR **East** (`Pryce → Clair`) in **any order** — `Hook_TrainerParty_Difficulty` (`nds/payload/difficulty_rules.c`) dynamically scales all 5 Act II Johto Gym Leaders (`tr_1086, 1108, 1153, 1141, 1213`), all 19 Act II Gym Trainers, Route 44 Elites (`tr_1023..1027`), and Silver #2 (`tr_1244`) to match `kJohtoBaseCaps[jb]` (`72 → 74 → 76 → 78 → 80` across Badges 3–7, preserving Easy `-4` / Challenge `+4` offsets; verified automatically by `Law 1a` C-vs-JSON sync) alongside `122` act-capped static wild encounters (`Law 12c` in `a/0/5/6`) so neither branch ever becomes a wall or a stomp! Optional **Black Tower Areas 1–10 (`Lv 62–80`; Areas 4–10 `Lv 67–80` scale in parallel with Johto Badges 1–8 `Cap 66→80`)** remain available throughout.
- **Act III (Linear Climax):** `Kimono Girls (83–87) / AZ (85–87) / Silver #3 (85–87)` under Act III Victory Road Cap `87` → `Will (87–88)` → `Koga (87–88)` → `Bruno (88–89)` → `Karen (88–89)` → `Lance (89–90)` under Indigo Plateau Cap `90` → `Red / Hilda / Hilbert (93–95)` under Mt. Silver Cap `95`.
- **No encounter stagnation:** Distribute late-blooming Gen 6–9 lines, Starters, Megas/G-Max forms, and regional variants across Johto's routes so Johto feels like a fresh second sandbox rather than a victory lap.

---

## 8. The Enforceable Vol. II Doctrine (23 Non-Negotiable Laws)

Every change compiled into **Boundless Black 2 Vol. II** must pass these **23 auditable gameplay design laws**, organized into five domains from campaign pacing down to AI verification. *(Vol. I / Vol. II binary modularity and hard architectural exclusions live separately in [ARCHITECTURE.md](../../nds/ARCHITECTURE.md#7-two-layer-modularity--mode-discipline).)*

### Domain I — Progression, Pacing & Difficulty (Laws 1–4)

1. **Build Backward from Every Milestone:** Define the Milestone Exam (gimmick, story identity, signature Ace) *before* placing preceding Gym/route trainers, wild encounters, or TMs.
   - **Law 1a (C/TS-vs-JSON Level-Cap Sync):** `nds/payload/difficulty_rules.c`, `web/src/lib/level-caps-data.ts`, and `data/unwritten/base/*.json` share one synchronized source of truth for all Unova (`13→62`), Johto Act I/III (`66→80→87→90→95`), and dynamic Act II (`72 → 74 → 76 → 78 → 80`) caps.
2. **Keep the Campaign Curve on the Badge Ladder:** Across all 10 Unova campaign windows (`0..7`, `8a` Colress/Ghetsis cap 57, and `8b` Victory Road/League cap 62—matching `nds/payload/difficulty_rules.c`), every newly reachable trainer must be at least the previous window's Normal cap, and trainer JSON `split` tags must match actual reachability (no hidden split loopholes). Post-badge openers in every window `1..8b` sit strictly `1–3` levels above the previous cap (`opener_band = 3`), then routes ramp smoothly toward the next boss. Gym trainers stay `1–2` levels below the player cap (never outleveling their Gym Leader). `data/unwritten/base/level_curve.json` and `tools/unwritten/base_level_curve.py` model a growing 6-Pokémon mixed-growth-curve party (`Fast`, `Medium-Fast`, `Medium-Slow`, `Slow`) with Gen 5 scaled EXP, Vol. II personal data, interleaved wild encounters, and Edge caps across three profiles (**Weak**, **On-Par**, **Strong**) evaluated consistently within both `classic` and `Global EXP Share`.
   - **Law 2a (Johto Ascending Curve & Stage Caps):** Unova's EXP-calibrated curve opens `33` full postgame levels (`Lv 62 → 95`) for Johto with zero Act III cliffs (`>= Lv 78`), zero levels `> 100`, and strict Olivine-first DAG ordering (`Chuck → Jasmine → Morty → Open Act II 72–80 → Kimono/AZ/Silver 87 → E4/Lance 90 → Red 95`).
   - **Law 2b (Johto Band & Sparring Supply):** At least `25` Act III Johto trainers at `Lv >= 81` and Mt. Silver summit wilds (`Lv >= 85` in sparring bands / `<= Lv 70` standard caps) prevent dead grinding cliffs before Red.
3. **Separate Easy, Normal, and Challenge Strictly (Three-Tier Difficulty IV, EV & Nature Architecture via `TR3D` at `a/0/9/2[1329]`):** Every active trainer (`0..1,271`) MUST have strictly separated IV, EV, and Nature spreads across Easy, Normal, and Challenge:
   - **Law 3a (Strict 3-Tier Monotonicity):** Every trainer satisfies `Easy < Normal < Challenge` on effective team IVs and EVs (and every non-pinnacle-ace slot strictly escalates from Easy → Normal → Challenge).
   - **Law 3b (Easy Mode — Classic Rules Light Organic Curve):** Level Caps OFF, Shift/Set unlocked, Bag items allowed, B2W2 `-1..-5` levels, light organic stat progression (`1–7` IV / `0` EV early up to `12–20` IV / `120–240` EV late strictly below Normal), Bianca `<= 6` IV / `<= 16` EV, and Neutral natures except the 6 Pinnacle apex Aces.
   - **Law 3c (Normal Mode — Organic Middle Curve & Pinnacle Ace-Only Perfect Cap):** Early casual routes stay light (`4–9` IV / `0–20` EV) while milestones (`14–22` IV / `96–184` EV) and late bosses (`396–476` EV) climb smoothly; story-incompetent Bianca stays `<= 12` IV / `<= 40` EV / Neutral; zero non-pinnacle perfects (`31 IV / >= 500 EV`), with `31 IV / 508 EV` strictly reserved for at most one last-slot Ace on the `6` Pinnacle trainers (`Iris`, `Cynthia`, `Lance`, `Hilda`, `Hilbert`, `Red`).
   - **Law 3d (Challenge Mode — Enforced Competitive Spreads):** Every Pokémon enforces a role-matched optimal competitive Nature (never neutral or anti-stat; `0 Spe IV` on slow Trick Room/Gyro Ball users), legal EVs (`0..252`, multiples of 4, `sum <= 508`), ramping from disciplined early spreads (`192–320` EVs) to full `31 IV / 508 EV` competitive rosters from Split 7 (`Lv >= 44`) through Mt. Silver Red.
   - **Law 3e (Normal vs. Challenge Boss Differentiation):** All 18 paired boss encounters (`tr_764..781`) escalate strictly in items, effective IVs/EVs, and roster identity, with at least `10/18` fielding strictly larger parties on Challenge.
4. **Give Challenge Mode Distinct Teams:** Change moves, held items, or roster threats without changing which trainer you meet. Read party selection bytes across all three modes, reject occupied archive slots, and verify that decoded moves/items genuinely differ (reordering moves or changing IVs alone cannot create a distinct Challenge team) with full player learnability and ability synergy on both sets.

### Domain II — Pokémon, Movesets & Megas (Laws 5–8)

5. **Overhaul Every Evolution Line as a Cohesive Kit (Veteran Muscle Memory Is a Non-Goal for Vol. II):** Re-engineer stats, 3-pillar audited retypings, modern abilities, level-up learnsets, egg moves (`a/1/2/4`), TM01–TM199 compatibility, and moves together across **1,080 species/forms**, **301** rebalanced moves, **920** bio/anatomy-audited custom level-up learnsets, **435** TM01–TM95 compatibility upgrades (`648` grants), **200** extended TML1 TM96–TM199 compatibility upgrades (`434` grants in `a/0/2/5[1687]`), **49** evolution adjustments, and `171` retyped breedable egg-move lines across all `532` evolution edges:
   - **Law 5a (Evolution Stat Non-Regression):** Across all `532` base and regional evolution edges, evolving must NEVER reduce any individual stat or BST beyond vanilla exceptions (or explicit allowlists like `Nincada → Shedinja`).
   - **Law 5b (Evolution Type Consistency):** Vol. II retypes stay consistent across evolution stages unless explicitly declared in `INTENTIONAL_EVO_TYPE_TRANSITIONS`.
   - **Law 5c (Family Move & TM Inheritance + 25-Move ARM9 Cap):** Vol. II-added level-up moves and TMs propagate cleanly across evolution families with zero protected/priority cap-trims while keeping every `a/0/1/8` learnset strictly `<= 25` moves (`<= 104 B` incl. `0xFFFF` terminator).
   - **Law 5d (Retyped STAB & Morphological Anatomy Guard):** Every Vol. II-retyped species learns `>= 1` damaging STAB move of its new type, and zero anatomically impossible moves/TMs enter any learnset.
   - **Law 5e (All `102/102` Stone, Item & Regional-Item Evolution Learnsets):** Every stone, held-item, trade-item, and regional-item evolution edge learns `>= 8` moves above Lv 1 and zero shared moves slower than its pre-evolution (`evo_lv <= pre_lv` across all levels `>= 0`), while linear level-up pre-evolutions reward delayed evolution by learning shared moves earlier.
   - **Law 5f (Mega Evolution Parity — `128/128` Megas):** Every Mega / Primal / Ultra form in `a/0/6/5[1017]` syncs its canonical Mega ability, per-stat vanilla Mega deltas onto Vol. II Form 0 (`mega.hp == base.hp`), 16 propagated base retypes, full `a/0/1/8` learnsets, and full TM01–TM199 compatibility.
   - **Law 5g (Non-Mega Alternate Form Learnset & TM Parity):** Every non-Mega cosmetic, cap, mid-battle, Origin, Therian, Plate, Memory, and Crowned alternate form automatically inherits Form 0 Vol. II level-up moves, TM01–TM95, and TML1 TM96–TM199 while preserving form signatures and the 25-move cap (unless regional or listed in `INTENTIONAL_DISTINCT_FORMS`).
   - **Law 5h (Pokédex Formatting, DS Font Glyph & Textbox Width Safety):** Zero broken hyphen-wrap artifacts, zero unsafe Unicode dashes (`U+2014`, `U+2013`, `U+2212`), and every injected DS textbox line stays `<= 40` visible characters with clean `[PAGE]`/`[SCROLL]` pagination.
6. **Guarantee a Viable Kit Floor and Purposeful Level-Up Moves:**
   - **Law 6a (Zero-Dead-Ability-Pair Parity — FE Species `<540` BST):** Every non-gimmick fully-evolved Pokémon under `540` BST carries fewer than `2` unbuffed filler/RNG-banned abilities (excluding custom-buffed `Run Away`, `Pickup`, `Rivalry`, `Heavy Metal`, `Light Metal` in `nds/overlays/unwritten_abilities.c`).
   - **Law 6b (Universal Kit Viability Floor — `570/570` Non-Gimmick FE National Dex Species):** Enforces 5 invariants so zero conventional Pokémon are unplayable or Taunt-locked: (`6b-i`) direct damaging STAB `>= 75 BP`, (`6b-ii`) `>= 3` distinct damaging move types `>= 65 BP`, (`6b-iii`) no sole `Truant`/`Slow Start`/`Defeatist` lock `< 600` BST, (`6b-iv`) effective BST floor `>= 435`, and (`6b-v`) `>= 12` distinct moves across level-up + `TM01–TM199`.
   - **Law 6c (Level-Up Move Purpose):** Every compiled `a/0/1/8` level-up move must still have a job at the level it is learned across every legal `(form, ability_slot)` scenario—including Mega Evolutions and in-battle forms—preserving earlier power-curve STABs, Lv 0/1 Move Reminder slots, hidden-partner combos, and ability synergies (`Iron Fist`, `Strong Jaw`, `Mega Launcher`, `Sharpness`, `Tough Claws`, etc.) while removing redundant duplicates and kit-untriggered conditional filler.
   - **Law 6d (Complete Move Learnability Coverage):** Every non-placeholder move in `a/0/2/1` MUST be learnable across `a/0/1/8` level-up, `TM01–TM199`/`HM01–HM06`, Gen 5 Special Move Tutors (`0x38`), or `a/1/2/4` egg moves unless explicitly listed in `EXEMPT_UNUSED_MOVES`.
7. **Guard Signature Moves and Abilities with Clear Tiers ("Fun Factory with Hard Guardrails"):**
   - **Law 7a (Signature Move Exclusivity, Owner Timing & Viability — `146` Governed Moves in `data/unwritten/base/signature_moves.json`):** Governs Tier 1 `sacred` (`48` moves, `<= Lv 65`), Tier 2 `canonical` (`28` moves, `<= Lv 52`), and Tier 3 `archetype` (`70` moves) with `0` unauthorized leaks across all `1,547` learnsets and `1,139` curated trainers, `100%` owner timing, and `>= 90%` accuracy floor on every damaging Tier 1–2 signature move.
   - **Law 7b (Signature Ability Exclusivity — `154` Governed Abilities in `data/unwritten/base/signature_abilities.json`):** Governs Tier 1 `sacred` (`59`), Tier 2 `canonical` (`74`), and Tier 3 `archetype` (`21`) with `0` unauthorized leaks across all `1,547` `a/0/1/6` personal entries, all `128` Mega entries, and all `1,139` curated trainers.
8. **Connect Mega Bosses to Reachable Mega Stone Rewards:** Keep G-Max forms as balanced `+100 BST` Mega Evolutions (never 2×-HP Dynamax), remove BP locks on Mega Stones, and showcase Burgh's **`Mega Scizor` on both Normal and Challenge** before Route 4's Key Stone unlocks symmetric Mega battles from Elesa onward:
   - **Law 8a (Mega-Boss → Mega-Stone Reward Loop):** `100%` parity across all **17/17** Mega-evolving reward bosses & 9 `a/0/5/6` reward scripts (`Burgh → Scizorite`, `Elesa → Eelektrossite`, `Clay → Excadrite`, `Skyla → Altarianite`, `Drayden → Drampanite`, `Marlon → Starminite`, `Colress → Metagrossite`, `Hugh → Scraftinite`, `Ghetsis → Malamarite`), plus verified held Mega Stones on restored Cameo bosses (`Law 8a-ii`).
   - **Law 8b (Mega Stone Pre-Obtainability):** Every story-accessible non-legendary Mega Stone (`Splits 0–8`, `45/45` verified) MUST have its evolutionary line obtainable at or before that split.
   - **Law 8c (No Wild Megas):** A Mega is a battle form. No wild table may hold one in any season.

### Domain III — Curated Habitats & Fair Economy (Laws 9–12)

9. **Cap Wild Power, Levels, and Encounter Odds by Split:**
   - **Law 9a (BST Ceilings & Route Density):** Keep wild routes at `<= 15` curated species/location (`11.4` avg) and enforce strict split BST ceilings (`≤410` Split 0, `≤425` Split 1, `≤460` Split 2, `≤490` Split 3, `≤505` Split 4, `≤520` Split 5, `≤540` Split 6, `≤555` Split 7), plugging early Base BB2 leaks (`Miltank 490`, `Excadrill 508`, `Goodra 600`, `Metagross 600`).
   - **Law 9b (`>= 5%` Standard Floor & `< 2%` Dex Curated `1%` Ultra-Rare Tier):** Every standard wild `(species, form)` across all 219 tables has combined slot odds `>= 5%`; Gen 5's native `1%` slot is reserved strictly for `16` curated ultra-rares (`1.51%` of Dex) with `>= 5%` phenomenon rescue and zero `2%–4%` twilight band ROM-wide.
   - **Law 9c (Wild Ecology Level Ceiling):** Wild encounters stop at `<= Lv 52` in Splits 0–7, `<= Lv 56` in Split 8, `<= Lv 58` in postgame zones/fishing/Hidden Grottos, Victory Road `<= Lv 65` (Unova Victory Road stops at Normal cap `62` before Iris), and Mt. Silver `<= Lv 70` at the summit/apex, with clean wild evolution levels (`9c-ii`) and bounded level spreads (`9c-iii`).
10. **Match Species to Real Biomes, Climates, and Seasons:**
    - **Law 10a (Ecological & Biome Integrity) — Climate Specialists:** Across all 219 encounter tables (`881` active seasonal pools / `629` active zone-method pairs): zero non-floating fish on land, zero grounded mammals on Surf, zero birds on Fishing Rods, zero Ice specialists in volcanic/desert zones, snow-dependent lines only in winter outdoors or frozen zones, heat specialists in volcanic zones, and zero identical multi-floor dungeon land pools (`Law 10a-ii`). See the [placement audit](../../../research/notes/audits/LEARNSETS_EVO_TRADES_AUDIT.md#seasonal-habitats-and-boss-preparation).
    - **Law 10b (Distinct Phenomenon Methods & Monotonic Spring BST Curve):** `76/76` Rippling Surf, `76/76` Rippling Rod, `48/48` Dark Grass, and `124/124` Shimmering/Dust Cloud tables carry exclusive species outside base grass/water, and Spring mean wild BST rises monotonically across Splits `0..9`.
    - **Law 10c (Zero-Grind Hidden Grottos & Wild Starter Pacing):** All 20 Hidden Grottos (`a/2/7/3`) carry strict schema validation, zero junk items, and `100%` direct wild availability; all `27/27` Starters spawn as Stage-1 base forms at `>= 5%` across all 4 seasons (`0` in Splits 0–3, `1/split` Splits 4–8, `22` Postgame/Johto).
    - **Law 10d (Pokédex Habitat List & Area Map Sync):** `100%` synced Unova Pokédex Habitat List `a/2/9/6` (`58/58` areas) and Unova Pokédex Area Detail Map `a/1/7/6` (`133/133` Unova Town-Map tables across `57/57` slots).
11. **Keep the Full Pokédex Catchable Without Breeding:**
    - **Law 11a (100% Pokédex Wild Obtainability):** Guarantees `100%` of Base BB2 wild evolutionary families (`421/421`), base forms (`418/418`), and non-cosmetic regional/alternate forms (`55/55`) remain wild-obtainable alongside starters, gifts, trades, fossils, grottos, and static Legendaries.
    - **Law 11b (Zero-Breeding Base Catchability, Multi-Route Floor & Anti-Monoculture — `109` Logical Areas):** (`11b-i`) `354/354` non-legendary evolving base stages + `22` regional base forms are directly wild-catchable without breeding; (`11b-ii`) `371/371` governed wild families spawn in `>= 2` distinct logical areas; (`11b-iii`) zero species exceed `8` distinct logical areas ROM-wide.
    - **Law 11c (Pokédex Visibility — No Unseen Pre-Evolutions):** `438/438` (`100%`) of pre-evolutions are either directly wild-obtainable or fielded by an active trainer by end-of-game independently in both Easy/Normal and Challenge modes.
12. **Preserve Item Access, Lean Marts, and Fair Trades and Gifts:**
    - **[Law 12a (Player Item Obtainability, Lean Marts & Fair Pricing)](ITEM_OBTAINABILITY.md):** Never delete obtainability of unique held items, Incenses, X-Items, Evolution Items, Mega Stones, Key Items, or HMs (`make audit-items` enforces a real source for every named item ID unless explicitly exempt); keep Standard PokéMarts lean (`mart_0..4 <= 12` additions, `mart_5 <= 20`), unlock Mints/Ability Capsule/Rare Candy in Castelia (Split 2) and Power Items/Vitamins/EV Berries in Driftveil (Split 4), apply **238** `a/0/2/4` price updates with zero placeholder pricing or arbitrage, and stock `140` Split 0–8 Mart TMs `<= ₽10,000` (incl. `53/95` TM01–TM95).
    - **Law 12b (High-Value In-Game Trades & Evolution-Safe Scripted Gifts):** All `35/35` in-game trades (`a/1/6/3`) preserve NPC dialogue species parity with beneficial natures, high IVs, top abilities, split-matched levels, and milestone held items; all scripted gifts (`11` gift patches in `a/0/5/6`) stay strictly below level-up evolution thresholds (`evo_lv - 1` max).
    - **Law 12c (Act-Capped Static Encounters & HM Reachability):** All `122` static encounters are act-capped with zero Self-KO traps and verified HM/zone-split reachability.

### Domain IV — Milestones, Routes & Fair Battles (Laws 13–19)

13. **Teach, Equip, Then Test Every Major Fight (`62` Mandatory Important-Trainer Strategies):** Every major milestone and important trainer — `29` core Gyms/Villains/League/Red bosses, `11` Story Rivals & Plasma Admins, `10` Boundless Cameo & Mega-Stone Bosses, and `12` Postgame & Multiverse Superbosses — is pinned by `(trainer_id, split, cap)` in `data/unwritten/base/curriculum.json` with a concrete tactical gimmick, preceding Gym/route mechanic previews, and `>= 3` distinct viable counterplay lines reachable at `investment_tier <= 2` before entering.
    - **Law 13a (Gym Guide & League Tactical Briefings):** All `a/0/0/3` tactical briefings stay synced to exact mode/roster facts.
    - **Law 13b (Johto Curriculum Access Order):** Johto counterplay citations respect real Olivine-first / Act II branch access order.
    - **Law 13c (Strategy Guide Claim Honesty):** Every boss note and curriculum claim matches compiled ROM move, item, and ability data.
14. **Eliminate RNG Robbery Without Banning Player Tools:** Strictly governs enemy trainers AND all 6 Battle Subway / PWT NARCs (`7,136` sets): zero `Bright Powder`, `Lax Incense`, `Quick Claw`, `King's Rock`, or `Razor Fang`, and zero `Double Team`, `Minimize`, `Swagger`, `Acupressure`, `Metronome`, OHKO moves, `No Guard + DynamicPunch`, or `Serene Grace` flinch locks. Never impose Hardcore player-only bans on `Protect`, weather, setup, or obtainable items.
15. **Win Through Survival, Coverage, and Legal Early Power:**
    - **Law 15a (Survival, Coverage & Combat Hygiene):** Difficulty comes from survival/denial items, `2.8–3.2` attacking types/mon, pivots/hazards/priority, and anti-cheese (never Box Legendaries on mid-game Gyms), with clean item-type matching and zero unusable combat moves (e.g., Singles `Helping Hand`, terrainless `Steel Roller`, recoil-less `Reckless`).
    - **Law 15b (Cohesive Sets & Zero Contradictory Combos):** Each campaign trainer uses distinct species, including across forms and on Challenge. Reject duplicate moves, unavailable ability slots, contradictory ability/item combos (`Sturdy + Focus Sash`, `Levitate + Air Balloon`, `No Guard + Wide Lens`, unused `Light Clay`, `15b-ii` item purpose, `15b-iii` dead abilities/choice conflicts) across all trainers and all `7,136` Battle Subway/PWT sets.
    - **Law 15c (Early-Game Move Legality & Stepped Power-Curve Fairness, `Lv <= 24`):** (`15c-i`) Opening Duel symmetry (`Lv <= 5`, `BP <= 40`); (`15c-ii`) route trainers at `Lv <= 15` use only natural level-up moves (`Lv 16–23` `+2` grace) under stepped BP ceilings (`45 → 55 → 65 → 70 → 85`); (`15c-iii`) early bosses may showcase legal TMs/Egg moves within `learn_lv <= lv + 6` and split BP ceilings (`65/75`, `75/80`, `85/95`); (`15c-iv..vi`) all-level move legality, evolution legality, explicit abilities, and at least one damaging move per slot.
16. **Save the Climax for the Signature Ace:** Keep canonical Unova and Johto signature aces in the final slot with an active `+1` level edge above the player cap, `+15–30` BST spotlight, and one fair anti-counter twist aligned with BW2's final-Pokémon music.
17. **Keep Regular Routes Brisk and In-Character:** All 1,001 regular route trainers stay brisk (`2.2–2.8` Pokémon/team, `<= 15%` held items, zero 6-mon route grinds, enforced independently in Unova and Johto) while expressing trainer-class micro-themes.
18. **Hold Route Checkpoints, Tactics, and Consecutive Fights to Budget:**
    - **Design the turn sequence.** Name the opening play, the teammate that benefits and a response the player can use at this point in the campaign. Give a route trainer one clear interaction. For Challenge, check what happens if the player stops the opener. In doubles, put the support user beside its intended partner. Check each edition and alternate party separately.
    - Run `make audit-teams` to review both volumes without a ROM. Register defining interactions in [team_design.py](../../../tools/unwritten/team_design.py) when a roster edit could silently break them. Counts describe possibilities in party order. They are neither quotas nor proof that the AI chooses the play. Use the balance audit and a replay to assess difficulty.
    - **Law 18a (Route Checkpoints & Fair Rewards):** Name each checkpoint's tactic, response, and mandatory status; cap designated minibosses at `<= 2` per split; keep opening checkpoints `<= 3` Pokémon; equalize starter-branch prizes; test forced multi-battle scripts and only advertise enforced no-healing streaks.
    - **Law 18b (Keep Challenge Tactics Intact):** Every Challenge route variant (`tr_871..930`) has a recognizable reviewed tactic ([route_tactics.json](../../../data/unwritten/base/route_tactics.json)), two responses, a damaging move per slot, `50–90` visible specialists, and zero repeated central tactics within a single progression window.
    - **Law 18c (Budget for Consecutive Fights):** Separate optional detours from story milestones, keep tag partners distinct from consecutive opponents, count Johto by destination, cap each area at `2` tough teams, and flag paired fights wiping `> 2/3` of samples after healing.
19. **Show the Prize and Teach Multi-Battle Formats Cleanly:**
    - **Law 19a (Show the Prize):** Mark every tough team in the guide with its tactic, responses, and victory prize matched to overworld maps, reading header prizes separately from held items.
    - **Law 19b (Teach Battle Formats):** Introduce Doubles, Triples, and Rotation formats with teams built to use their extra positions, verifying format fidelity against compiled trainer headers and map triggers. Give the opposing side of every Double Battle an even number of Pokémon in every mode, so its last one never fights alone. Two Trainers fighting together count as one side.

### Domain V — Encounter Odds, Simulation & AI Proof (Laws 20–23)

20. **Guarantee Independent Early Encounters and Backup Sources:**
    - **Law 20a (Independent Encounter Opportunities):** Count a starter once and one ordinary grass roll per displayed location; require `>= 4` named areas before Cheren, `>= 5` before Roxie, and `>= 8` before Burgh in every season, keeping multi-floor areas grouped and verifying gifts/fishing/Nuzlocke boundaries.
    - **Law 20b (Find a Second Source):** Require favorable direct-damage answers against every miniboss lead from `>= 2` distinct named areas per season, reporting how many sources survive losing any single location.
21. **Verify Campaign-Wide Counter Reliability Across Seasons:** Carry first-encounter rolls forward across all Gyms, verify exact full and after-loss probabilities per season against `data/unwritten/base/progression_policy.json`, keep encounter odds separate from battle outcomes, and test unfamiliar mechanics in Battle Lab before relying on them for mandatory progression.
22. **Stress-Test the Opening Stretch Before Changing Teams:** Compare matched first-catch draws across all 3 starters and difficulties (`30,000`-run opening sim + `96`-draw variant replays), tracking per-opponent losses and worst-quartile severity while flagging wipes `> 2/3`, `> 12.5pp` shifts, or abnormal knockout drops as stress tests (never player win rates).
23. **Design Every Set Around What the Battle AI Actually Plays:**
    - **Law 23a (Build for the Boundless Enemy AI Policy):** Build Singles (`Baton Pass`, `Unaware`-aware setup, reserve-aware `Volt Switch`/`U-turn`, `Power Herb`, `Pursuit`, Turn-1 `Fake Out`/`First Impression`) and Doubles (`Discharge`/`Surf`/`Lava Plume` + ally immunities, ally `Weakness Policy`/`Justified`, `Gastro Acid`/`Skill Swap`/`Entrainment`) around what Vol. I Boundless AI policy actually plays.
    - **Law 23b (Verify Battle Flags & Partner Safety):** Reject partner-only moves in Singles, require Doubles AI flags on Doubles teams, reject unsafe spread moves that hit unprotected partners, and verify partner effects in Battle Lab.

The opening pilot lives in [checkpoints.json](../../../data/unwritten/base/checkpoints.json). Run `make audit-balance` to check a proposed team against the patched ROM. The report under `build/base_balance.json` lists the checkpoints, independent areas and losses by season under Laws 18a, 20a, and 21. The route classifications are authored. The validator checks ordinary NPC map references and trainer headers, but cannot infer walkable paths, story flags or healing restrictions from them. [Audit assumptions](BALANCE_AUDIT.md#opening-campaign) explain the first three gyms.

---

## 9. Research Corpus & Reproducibility Index

All findings in this doctrine are backed by reproducible scripts in `research/scripts/` (rebuilding `research/romhack_analysis.sqlite` from scratch; see [research/README.md](../../../research/README.md)):

| Document / Script | Scope & Evidence |
|---|---|
| [TEAM_DESIGN_CASE_STUDIES.md](TEAM_DESIGN_CASE_STUDIES.md) | 8 verbatim synergy engines, character arcs, Gym Trainer foreshadowing, Unova Split 0–8 blueprint, Johto curve audit, route class fingerprints, wild BST ceilings, Boundless AI policy design notes, and Signature Pokémon rules |
| [DIFFICULTY_ANATOMY.md](DIFFICULTY_ANATOMY.md) | Quantitative difficulty dissection (`Legacy` → `Drayano` → `Cascade` → `Radical Red Normal/Hardcore` → `Run & Bun` → `Emerald Kaizo`), Fair vs. Unfair matrix, Easy/Normal/Challenge knobs, and Mega/G-Max/Regional pacing |
| [FEATURE_CATALOG.md](../../nds/FEATURE_CATALOG.md) | 2-layer patch architecture, complete feature/source matrix, hard user exclusions, and RAM/ROM budgets |
| [ARCHITECTURE.md](../../nds/ARCHITECTURE.md) | ARM9 9-segment autoload memory map, overlay hook table, NitroFS ownership, Pokédex Strategy UI & testing harnesses |
| `research/scripts/analyze.py` & `research/scripts/deep_analysis.py` | Cross-hack school comparisons, held-item rankings, BST/retype/ability consensus |
| `research/scripts/analyze_movepools.py` | Full movepool (301k rows), TM/Tutor investment tiers (719 rows), Split 0–4 counterplay SQL audit, late-evolving lines |
| `research/scripts/synergy_and_story_study.py` | Synergy prevalence across 3,213 milestones, character-arc progressions, Gym Trainer foreshadowing |
| `research/scripts/johto_routes_ecology_study.py` | Johto level curve audit, route class micro-themes, Unova/Kalos/Kanto wild BST envelopes |
| `research/scripts/analyze_difficulty.py` | Route tax, survival vs. offensive item rates, coverage index, Radical Red Normal vs. Hardcore diff, Run & Bun anatomy |
| `research/scripts/analyze_forms_and_megas.py` & `research/scripts/analyze_aces.py` | Mega/G-Max/Z-Move/Regional form pacing & Signature Pokémon spotlight metrics |

