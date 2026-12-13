# Boundless Black 2 Redux — Evidence-Backed Design Philosophy

> This document synthesizes empirical data from **`research/romhack_analysis.sqlite`** (**21 ROM hacks across Gens 1–8**: `15,576` trainers, `3,213` milestones, `47,204` trainer Pokémon, `19,439` encounter records, `301,472` full movepool rows across level-up/evo/TM/HM/tutor/egg, `2,299` evolution edges, `719` TM/HM/Tutor availability & investment records, `8,411` species diffs, `6,000` move diffs, and `32` creator design-intent notes) into concrete, enforceable design rules for our **Layer 2a Boundless Black 2 Redux**.
>
> Companion evidence handbooks:
> - **[TEAM_DESIGN_CASE_STUDIES.md](TEAM_DESIGN_CASE_STUDIES.md)** — Verbatim synergy engines, character arcs, Gym Trainer foreshadowing, Johto audit, Wild BST ceilings, and `CascadeWhiteAI.md` mechanics.
> - **[DIFFICULTY_ANATOMY.md](DIFFICULTY_ANATOMY.md)** — Quantitative dissection of what makes battles difficult across Legacy, Drayano, Cascade, Radical Red (Normal vs. Hardcore), Run & Bun, and Emerald Kaizo, plus our Easy/Normal/Challenge knobs.

---

## 1. Comparative Creator Schools (What the Data Shows)

We grouped the 20 ingested hacks into four creator schools and measured how they actually build milestone bosses and rebalance Pokémon (`research/deep_analysis.py`):

| Creator School | Studied Hacks | Milestones | Lead Utility % | Lead Item % | Ace Setup % | Ace Item % | Ace Lv vs Avg | Species Avg / Med BST Lift | Retype % | Ability Change % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Legacy Team** | Yellow, Crystal, Emerald, **X&Y Legacy** | 555 | `33.9%` | `34.4%` | `13.9%` | `50.1%` | `+0.64` | `+23.3 / +15` | `0.0%` | `50.5%` |
| **Drayano** | FRO, SGSS, BB1, BB2 Redux, RenPlat, RRSS | 712 | `34.4%` | `52.8%` | `18.5%` | `62.5%` | `+0.93` | `+21.1 / +10` | `54.4%` | *(varies)* |
| **Buffel Saft** | Eternal X/WY, Photonic Sun/PM, Inclement Em | 228 | `40.8%` | `81.1%` | `16.2%` | `81.1%` | `+0.11` | `+17.6 / +15` | `59.6%` | *(varies)* |
| **Tactical / Modern** | Cascade W2, Sterling Silver, Radical Red, LumiPlat, VW+ | 645 | `51.2%` | `81.2%` | `24.3%` | `83.3%` | `+0.46` | `+38.9 / +30` | `37.2%` | `38.6%` |

### Core Synthesis for Boundless Black 2 Redux
We deliberately combine the strongest proven techniques from each school rather than blindly copying any single one:
- **From Legacy Team (especially X&Y, Crystal, Emerald Legacy):** Disciplined team-size scaling (`3 → 5 → 6` mons), **clean route pacing**, **cohesive single-mechanic Gym identities**, **explicit town trades/gifts as counterplay anchors**, **pre-evolution buffs for late-evolving lines**, and **rebalancing the curve so Global EXP Share works intentionally**.
- **From Drayano (Renegade Platinum, BB2 Redux, SGSS, RRSS):** **Ace spotlight (`+1` level above team average)**, **signature Gym TM woven into the boss's identity** (e.g. Cheren Work Up, Korrina Power-Up Punch), **anti-weakness type-resist berries**, and **thoughtful, modest underdog lifts** so weak lines feel rewarding.
- **From Buffel Saft & Cascade White 2 (Eternal X, Inclement Emerald, Cascade W2):** **Dedicated utility/field leads**, **real coverage moves that punish mono-type sweeping**, **transparent tactical depth paired with Battle Scan**, and **smart Cascade White AI** that rewards defensive pivoting over glass-cannon spam.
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
   - Preserve Boundless Black 2's thematic Gen 1–9 ecology while reducing route bloat from BB2's current **21.05 species/location** toward a disciplined **10–15 curated species/location** across methods (grass, dark grass, water, fishing, DexNav, grottos), ensuring no early-route pseudo-legendary/stat-stick inflation while every split supplies real type & utility breadth.

---

## 3. Concrete Team-Building Techniques (Proven Across 3,166 Milestones)

### Slot Architecture Template (Milestone Bosses)
Derived directly from X&Y Legacy, Drayano, Buffel Saft, and Cascade White 2:
- **Slot 1 — The Setter / Tone-Setter Lead (`~40–50%` utility leads):** Establishes the fight's lesson on Turn 1. Proven patterns:
  - *Field/Screen setter:* `Carbink @ Smooth Rock` (Sandstorm + Reflect + Rock Tomb), `Gigalith @ Smooth Rock`, `Aromatisse` (Aroma Veil blocks Taunt + Trick Room), `Abomasnow` (Snow Warning).
  - *Momentum / Disruptor:* `Mienfoo` (Fake Out + Knock Off + Power-Up Punch + Baton Pass), `Jumpluff @ Occa Berry` (Sleep Powder + Leech Seed + U-turn), `Dedenne @ Sitrus Berry` (Nuzzle + Electric Terrain).
- **Middle Slots — Type-Hole Pluggers & Synergy Enablers:** Cover the gym's primary weaknesses through dual typings, immunity abilities (`Levitate`, `Dry Skin`, `Thick Fat`, `Water Absorb`, `Sap Sipper`, `Storm Drain`, `Flash Fire`), or **Type-Resist Berries** (`Occa`, `Rindo`, `Shuca`, `Yache`, `Chople`, `Colbur`, `Kebia`).
  - *Example (X&Y Legacy Clemont):* `Rotom` (Levitate + Blizzard) + `Heliolisk` (Dry Skin + Surf) both punish mindless Ground-type sweeps without breaking the Electric theme.
- **Final Slot — The Signature Ace (`+1` level over team avg, `Sitrus Berry` / `Life Orb` / `Mega Stone` / `White Herb` / `Focus Sash`):** Rewards the team's setup or demands an explicit answer (e.g. `Hawlucha @ Sitrus Berry` Unburden + Acrobatics, `Azumarill @ White Herb` Superpower, `Mega Mawile` under Trick Room, `Avalugg @ Custap Berry` Sturdy).
- **Battle Format Variety:** Use **Double Battles** selectively (`~10–20%` of milestones, like Cascade W2 `8.2%` and Emerald Legacy `35.9%`) where partner synergies (`Friend Guard` + `Tailwind`, `Fake Out` + `Trick Room`, `Surf` + `Water Absorb`/`Dry Skin`) shine.

### Approved Held-Item Escalation Curve & Ban List
Backed by frequency counts across 9 difficulty hacks (`research/analyze.py`):
- **Early Splits (Badges 1–2):** `Oran Berry`, `Berry Juice`, `Muscle Band` / `Wise Glasses`, occasional `Smooth Rock` / `Occa`–`Chople` resist berry on the lead/ace.
- **Mid Splits (Badges 3–5):** `Sitrus Berry` (234 uses), `Lum Berry` (367), `Expert Belt` (60), `White Herb` (97), `Air Balloon` (52), `Eviolite`, Type-Resist Berries, and early `Mega Stones`.
- **Late Splits & Johto (Badges 6–16):** `Leftovers` (427), `Life Orb` (392), `Focus Sash` (304), `Assault Vest` (75), `Choice Band/Scarf/Specs` (114+), `Custap Berry`, `Weakness Policy`, full `Mega Stones`.
- **Explicitly Banned Items for AI Trainers (Anti-Patterns):** `Bright Powder` (65 legacy uses), `Lax Incense`, `Quick Claw` (50), `King's Rock` flinch cheese, and OHKO moves (`Sheer Cold`/`Fissure`/`Horn Drill`/`Guillotine`) — enemy difficulty must come from strategy, never RNG robbery. *(Player-obtainable items remain untouched under Law 9.)*

---

## 4. Evidence-Backed Balance Rules (Moves, Abilities & Species Across Gens 1–9)

### Move Buff Rules (Consensus Across 6–9 Independent Hacks)
Our BB2 + Definitive Moves base already includes official Gen 7–9 buffs (`Leech Life` 80, `Knock Off` 65, `Rock Tomb` 60, `Pin Missile` 25) plus 142 modern moves. Our Redux move layer targets only proven dead slots:
1. **Dead HM / early utility moves:** `Cut` (50→60 BP Grass or Steel, 100% acc), `Rock Smash` (40→60 BP Fighting, 50% Def drop), `Strength` (80→85 BP or Rock coverage), `Fly` (90→100 BP, 95–100% acc).
2. **Starved physical/mid-game STAB gaps:** `Shadow Punch` (60→80 BP), `Poison Tail` / `Poison Fang` (50→65–75 BP), `Astonish` (30→50 BP), `Disarming Voice` (40→60 BP), `Parabolic Charge` (50→65 BP), `Mystical Fire` (65→80 BP), `Arm Thrust` (15→25 BP/hit).
3. **Accuracy QoL (no 75–85% frustration on staple bread-and-butter STAB):** Bring unreliable core moves (like `Rock Slide`/`Air Slash`/`Zen Headbutt`/early fangs) into clean 90–100% bands while keeping high-risk nukes (`Focus Blast`, `Hydro Pump`, `Fire Blast`, `Hurricane`) appropriately risky.

### Species & Ability Balance Rules (Full-Sandbox Holistic Rebalance Across Gens 1–9)
While **Layer 1 Base** preserves authentic vanilla Boundless Black 2 stats/typings for players relying on veteran muscle memory, **Layer 2a Redux** explicitly treats veteran knowledge as a non-goal and pursues a **Full-Sandbox Holistic Rebalance** where every playable Pokémon choice feels impactful and exciting:
1. **Zero Dud Slot 1/2 Abilities Across the Entire Dex:** Every playable non-legendary fully-evolved Pokémon rolls **two distinct, build-defining abilities** in Slots 1 & 2 — no `Keen Eye`, `Run Away`, `Cute Charm`, `Big Pecks`, `Pressure`, `Limber`, `Hyper Cutter`, `Shell Armor`, `Sand Veil`, `Snow Cloak`, `Moody`, `Own Tempo`, `Oblivious`, `Tangled Feet`, `Steadfast`, `Damp`, `Sticky Hold`, `Frisk`, `Gluttony`, `Healer`, `Unnerve`, or starter-pinch filler trapping wild catches in dead rolls.
2. **All 27 Starter Lines (Gens 1–9) Powerful From Level 5:** All 54 starter pre-evolutions mirror their final evolution's dual powerhouse abilities from Level 5, and all 27 final stages hit crisp `540–545` BST with distinct typings and learnsets.
3. **Full-Sandbox Stat Clarity & Holistic Kit Synergy (1,062 Species/Forms + 849 Learnsets):** Trim wasted mixed-stat bloat, elevate underperformers across Gens 1–9 to crisp `500–545` BST archetypes, pair 3-pillar audited retypings (`Meganium` Grass/Fairy, `Blastoise`/`Kingler` Water/Steel, `Hypno` Psychic/Dark, `Pinsir` Bug/Ground, `Florges` Fairy/Grass, `Lilligant` Grass/Fairy, `Dudunsparce` Normal/Ground, `Samurott` Water/Fighting, `Rapidash` Fire/Fairy, `Carnivine` Grass/Steel, `Heatmor` Fire/Steel, `Glalie` Ice/Rock, etc.) with native `a/0/1/8` level-up STABs & synergy moves, and keep every wild encounter compliant with Law 8 split BST ceilings.
4. **Fix Late-Evolving Pre-Evolutions (X&Y Legacy Lesson):** Smooth unreasonable Gen 5–9 evolution levels (`Larvesta`, `Deino`, `Pawniard`, `Rufflet`, `Vullaby`, `Mienfoo`, `Golett`, `Noibat`, `Dreepy`, etc.) in `a/0/1/9` so they evolve inside the split where they belong.
5. **Cascade White Deterministic Ability Modernization (Layer 1 `OV 167`):** Keep 11 clean battle-engine ability upgrades (`Iron Fist` 1.3x, `Regenerator` 1/4, `Overgrow/Blaze/Torrent/Swarm` 1.15x/1.5x, `Heatproof` Burn-immune, `Rivalry` shared-type, `Truant` Status-allowed, `Heavy/Light Metal` Def/Spe tradeoffs, `Pickup` battle-recycle, `Run Away` anti-trap, `Harvest` Herb-recycle) active across both Layer 1 and Layer 2a.

---

## 5. Full Movepools, TM Economy & Player Investment Rules (`research/analyze_movepools.py`)

A counterplay tool does not exist for a milestone unless a player can **actually obtain it at or before that split at reasonable investment**. Analyzing `301,472` movepool entries and `719` TM/HM/Tutor availability records across the Legacy games, Cascade White 2, Radical Red, and Boundless Black 2 reveals four concrete rules:

### 5.1 Investment Tier Standard (T1–T5)
Every TM, HM, and Move Tutor in our Redux is graded by player friction (`tm_availability.investment_tier`):
- **Tier 1 (Free / Main-path):** Story gifts, Gym rewards, main-route pickups. *Target: 35–45% of story TMs (matching X&Y Legacy's 42%).*
- **Tier 2 (Light detour / Affordable Mart `≤$10,000`):** Optional town NPCs, side dungeon pickups, affordable regional PokéMarts. *Target: 35–40% of story TMs.*
- **Tier 3 (Moderate investment):** Expensive Dept Store nukes (`$30k–$70k`), Surf/Strength backtracks, or modest shard tutors (`2–4` shards).
- **Tier 4 (High grind — minimize!):** PWT / Battle Subway BP shops (`6–48 BP`), Game Corner coin grinds, `8–12` Shard tutors, daily RNG lotteries. **Never lock a milestone's intended counterplay tool in Tier 4!**
- **Tier 5 (Postgame / Johto):** Reserved for endgame luxuries, Johto progression rewards, and post-Champion power spikes — never basic mid-game utility.

### 5.2 Concrete BB2 TM & Tutor Economy Fixes Required for Redux
Our SQLite audit (`research/analyze_movepools.py`) exposed four severe vanilla-BW2 economy bottlenecks currently inherited by Boundless Black 2:
1. **Unblock Core Counterplay TMs Trapped in Split 8 or BP Grind:**
   - Currently in BB2: `TM05 Roar` and `TM12 Taunt` do not appear until **Split 8 (Route 23)** (`0` easy TM phazers across Splits 0–4!), while `TM17 Protect` (6 BP), `TM31 Brick Break` (12 BP), `TM89 U-turn` (18 BP), `TM75 Swords Dance` (18 BP), and `TM10 Hidden Power` (18 BP) are trapped in **Tier 4 PWT BP grind**.
   - **Redux Rule (following X&Y Legacy & Yellow/Crystal Legacy):** Seed early/mid tactical counterplay TMs directly into the split *before* the milestone that tests them (`Protect`, `Taunt`, `Roar`, `U-turn`, `Brick Break`, `Reflect`/`Light Screen`, `Will-O-Wisp`, `Thunder Wave`) as **Tier 1–2** field pickups, NPC gifts, or `$5k–$10k` regional Marts — eliminating repetitive BP farming for core strategy moves.
2. **Re-Price Color Shard Tutors & Keep High-Value Coverage Accessible:**
   - Vanilla BW2 charges **8–10 Shards** at Driftveil / Lentimas / Humilau for `Ice/Fire/ThunderPunch`, `Earth Power`, `Knock Off`, `Drain Punch`, `Giga Drain`, `Roost`, `Tailwind`, and `Heal Bell` (Tier 4 dust-cloud grind).
   - **Redux Rule:** Cut Move Tutor shard costs to **1–4 Shards** (or affordable Pokédollars / guaranteed route shard pickups) so tutors function as genuine mid-game team-building tools rather than tedious grinds.
3. **Solve the Postgame Day Care / Egg Move Deadlock:**
   - Boundless Black 2 Definitive already expanded Egg Moves to `8,178` rows (`62%` new), including dozens of early-split counterplay tools (`Encore`, `Yawn`, `Haze`, `Clear Smog`, `Roar`, `Wish`, `Rapid Spin`). **However, Route 3 Day Care is inaccessible until after the Champion in BW2!**
   - **Redux Rule:** Either surface high-impact Egg Moves into species' **Level-Up / Move Tutor** pools during the main story, or add an accessible **early-game Egg Move Reminder / Mirror Herb NPC** (as Radical Red & Gen 9 do) so egg-move pools actually count toward Splits 1–8 counterplay.
4. **Preserve Cascade White's Lesson Without Anti-Fun Removals:**
   - Cascade White 2 replaced 48 of 95 TMs to eliminate filler (`Double Team`, `Attract`, `Round`, `Telekinesis`) and add real attacks (`Dazzling Gleam`, `Mystical Fire`, `Scorching Sands`, `Play Rough`, `Aura Sphere`, `Knock Off`, `Drain Punch`). In Boundless Black 2 we **already have TM96–TM125 + 124 unused TML1 slots**, so we can keep fair utility TMs (`Protect`, `Roar`, `Taunt`, `Trick Room`, `U-turn`) *and* make key modern/Johto TMs (`Stealth Rock`, `Drain Punch`, `Giga Drain`, `Roost`, `Dark Pulse`, `Dragon Pulse`, `Earthquake`, `Stone Edge`, `Sludge Bomb`, `Flash Cannon`) cleanly earnable during the Unova/Johto progression curve rather than dumping 37 TMs into Postgame!

### 5.3 Split Counterplay Verification Gate (Automated SQLite Check)
Before finalizing any milestone split `S` in Unova or Johto, we run a query against `encounters` ⋈ `pokemon_evolutions` (≤ split cap) ⋈ `pokemon_learnsets` (Level-Up ≤ cap ∪ TMs/Tutors at `split <= S, tier <= 2`) to verify:
- Every milestone gimmick has **≥3 distinct species lines** reachable at `tier <= 2` that counter it via **Level-Up or low-investment TM/Tutor** (not locked behind Tier 4 grind or Postgame Day Care).

---

## 6. Difficulty Mode Scaling (Easy / Normal / Challenge)

Informed directly by **Radical Red 4.1**, **BB2 Redux 1.4**, and **Pokémon Unbound**:

| Mode | Level Caps | Battle Style | Options Menu | Team & Engine Tuning |
|---|---|---|---|---|
| **Easy** | **Disabled** (`Hook_Difficulty_GetLevelCap` returns `0`) | Player choice (Shift / Set) | No Level Cap row; **Bag items allowed in battle** | B2W2 native `-1..-5` dynamic enemy level reduction + Normal boss rosters (`3→4→4→5→5→5→5→6` gyms, `5`-mon E4 R1, `0` EVs, selective held items) + brisk Law 11 routes |
| **Normal** | **Enabled (Edge EXP)** | Player choice (Shift / Set) | No Level Cap row; **Bag items allowed in battle** | Intended Legacy/Drayano core experience: `3→4→4→5→5→5→5→6` Gyms, `5`-mon E4 R1, `0` EVs across all 18 Normal counterparts (incl. Normal Iris R1 `22` / R2 `25` IVs), selective tactical items (`1–4`/gym), moderate IVs (`12–25` effective), brisk Law 11 routes (`2.53` avg mons & `9.2%` items overall — Unova `2.56`/`8.2%`, Johto `2.42`/`12.4%`, `0` 6-mon route teams) |
| **Challenge** | **Enabled (Edge EXP)** | **Forced Set** | No Level Cap row; **Set/Shift row hidden**; **Native No Bag Items in Trainer Battles** (`client->noItemFlag` on human player clients `clientType == 0`; Wild allows Poké Balls) | Full tactical exam: B2W2 `+1..+5` route scaling (all 18 boss headers share `aiFlags = 0x07` Basic+CheckBadMove+Expert + Cascade White AI), all **18/18 dedicated Challenge bosses (`tr_764..781`)** with `+1` synergy slot on 11 first-clear milestones (`4→5→5→6→6→6→6→6` Gyms, `6`-mon E4 R1), full competitive held items (`Leftovers`/`Sash`/`Life Orb`/`Choice`/Mega Stones), distinct Challenge-exclusive roster threats, and strictly escalated **31 IVs + 508 effective EVs** across all 18/18 Challenge bosses (**55/55 synced Nature/IV/EV overrides in `a/0/9/2[1272..1326]`**) |

---

## 7. Johto Post-Game Curve (Olivine-First Entry & Open Non-Linear Act II)
In Boundless Black 2, the player sails from Unova directly into **Olivine City** (`bank 698`), with Route 38 closed until Amphy is healed at the Glitter Lighthouse (`bank 719`). That makes Johto an **Olivine-first progression with an open multi-branch midgame**:
- **Act I (Linear Entry):** `Chuck (Cianwood, 64–66)` → `Jasmine (Olivine, 66–68)` → `Morty (Ecruteak, 68–70)`.
- **Act II (Open Non-Linear Branches — Tight Overlap Band):** After Morty, players can explore **West/South** (`Falkner 70–72 → Bugsy 72–74 → Whitney 74–76`) OR **East** (`Pryce 73–75 → Clair 76–78`) in either order without hitting a 10-level wall or stomp.
- **Act III (Linear Climax):** `Will (80–82)` → `Koga (82–84)` → `Bruno (84–86)` → `Karen (86–88)` → `Lance (88–90)` → `Red / Hilda / Hilbert (92–95)`.
- **No encounter stagnation:** Distribute late-blooming Gen 6–9 lines, Starters, Megas/G-Max forms, and regional variants across Johto's routes so Johto feels like a fresh second sandbox rather than a victory lap.

---

## 8. The Enforceable Redux Doctrine (12 Non-Negotiable Laws)

Every change compiled into **Layer 2a Boundless Black 2 Redux** must pass these 12 auditable laws:

1. **Backward-From-Milestones First:** Define the Milestone Exam (gimmick, story identity, signature Ace) *before* placing preceding Gym/route trainers, wild encounters, or TMs.
2. **Teach → Equip → Test:** Every milestone mechanic is previewed in miniature by preceding Gym/route trainers (with dialogue aligned where helpful) and has **≥3 distinct viable counterplay lines** reachable at `investment_tier <= 2` before the fight.
3. **AI Trainer Fairness — Zero RNG Robbery, Zero Asymmetric Player Bans:** Strictly governs **enemy trainers** (`0` AI trainers holding `Bright Powder`, `Lax Incense`, `Quick Claw`, `King's Rock`, or `Razor Fang`, or using `Double Team`, `Minimize`, OHKO moves, or input-reading AI). Never impose Hardcore player-only bans on `Protect`, weather, setup, or player-obtainable items.
4. **Survival & Coverage Over Stat Inflation:** Difficulty comes from survival/denial items (`Focus Sash`, `Type-Resist Berries`, `Lum`/`Sitrus`, `Eviolite`, `Leftovers`, `Air Balloon`, `Custap+Sturdy`), `2.8–3.2` attacking types/mon, pivots/hazards/priority, and in-team anti-cheese (`Defiant`, `Unaware`, `Clear Smog`, `Knock Off`) — never Box Legendaries dropped onto mid-game Gym Leaders.
5. **Elevate Canonical Signature Aces — Never Displace Them:** Preserve Unova & Johto's iconic aces (`Herdier`, `Whirlipede`, `Leavanny`, `Zebstrika`, `Excadrill`, `Swanna`, `Haxorus`, `Jellicent`, `Hydreigon`, `Miltank`, `Steelix`, `Kingdra`) with a `+1` level & `+15–30` BST spotlight, one fair anti-counter twist, and last-slot climax alignment with BW2's final-Pokémon music.
6. **Symmetric Mega & Canonical Mega-Boss → Mega-Stone Reward Loop:** Keep G-Max forms as balanced `+100 BST` Mega Evolutions (never 2×-HP Dynamax), remove BP locks on Mega Stones, debut Mega Evolution at **Badge 3 (Burgh)** on both Normal and Challenge, and enforce **100% Mega-Boss → Mega-Stone Reward Loop parity (`Law 6c`)** across all 17 participating bosses & 9 `a/0/5/6` reward scripts (`Burgh → Scizorite`, `Elesa → Eelektrossite`, `Clay → Excadrite`, `Skyla → Altarianite`, `Drayden → Drampanite`, `Marlon → Starminite`, `Colress → Metagrossite`, `Hugh → Scraftinite`, `Ghetsis → Malamarite` matching `a/0/0/3[294][76]`) so every boss showcases the exact Mega whose stone they award.
7. **Design FOR Our Actual Enemy AI (`CascadeWhiteAI.md`):** Build Singles (`Baton Pass` sponsoring, `Unaware`-aware setup, reserve-aware `Volt Switch`/`U-turn`, `Power Herb` +6 KO, `Pursuit` +7, Turn-1 `Fake Out`/`First Impression`) and Doubles (`Discharge`/`Surf`/`Lava Plume` + ally immunities, ally `Weakness Policy`/`Justified`, `Gastro Acid`/`Skill Swap`/`Entrainment` ally support) around what `a/1/6/9` genuinely plays cleanly.
8. **Wild Ecology Discipline — BST Envelopes, Route Curation, 100% Obtainability & `>=5%` Encounter Floor:**
   - **Law 8a (BST Ceilings & Route Density):** Keep wild routes at `<=15` curated species/location (`9.8` avg) and enforce strict split BST ceilings (`≤410` Split 0, `≤425` Split 1, `≤460` Split 2, `≤490` Split 3, `≤505` Split 4, `≤520` Split 5, `≤540` Split 6, `≤555` Split 7) — plugging BB2's current leaks (`Miltank 490` Split 0, `Excadrill 508`/`Mimikyu`/`Indeedee` Split 2, `Goodra 600` Split 6, `Metagross 600` Split 7).
   - **Law 8b (100% Pokédex Obtainability — Non-Negotiable):** Automated validation guarantees **100%** of Base BB2 wild evolutionary families (`421/421`), base forms (`418/418`), and non-cosmetic regional/alternate forms (`55/55`) remain wild-obtainable alongside untouched starters, gifts, trades, fossils, Hidden Grottos, and static Legendaries.
   - **Law 8c (`>=5%` Minimum Encounter Rate Floor — Zero 1% Grinds):** Every wild `(species, form)` in every active encounter method across all 219 tables must have a combined slot probability of **at least `5%`** (achieved cleanly in pure Gen 5 data by pairing each `4%` + `1%` slot into `5%` buckets: `20/20/10/10/10/10/5/5/5/5` for 12-slot grass/cave methods and `60/30/5/5` or `40/40/15/5` for 5-slot surf/rod methods — eliminating all `1%` and `4%` encounter grinds ROM-wide).
   - **Law 8d (Evolution Stat Non-Regression):** Across all `532` base and regional evolution edges (including packed target-form bits), evolving must NEVER reduce any individual stat (`hp`, `atk`, `def`, `spa`, `spd`, `spe`) or BST beyond vanilla game exceptions (or explicit allowlists like `Nincada → Shedinja`).
   - **Law 8e (Evolution Type Consistency):** Redux retypes must stay consistent across evolution stages unless the `(pre-evo, evo)` transition is explicitly declared intentional in `INTENTIONAL_EVO_TYPE_TRANSITIONS` (e.g., Stage 1 pure-type starters gaining Stage 2 dual-types, or canonical final-stage awakenings like `Ampharos`, `Coalossal`, `Yanmega`).
   - **Law 8f (Family Move & TM Inheritance + 25-Move ARM9 Cap):** Redux-added level-up moves and TMs propagate cleanly across evolution families (excluding dropped/gained evolution-only types, cocoon/gimmick pre-evos, and explicit final-stage signature capstones), while keeping every `a/0/1/8` learnset strictly `<= 25` moves (`<= 104 B` incl. `0xFFFF` terminator) to fit ARM9's `0x68` hardware buffer.
   - **Law 8l (All `102/102` Stone, Item & Regional-Item Evolution Learnsets):** Every stone, held-item, trade-item, and regional-item evolution edge (`a/0/1/9` methods `6, 8, 17, 18, 19, 20, 41, 44` across base and regional/color forms) must learn `>=8` moves above Lv 1 and learn zero shared moves slower than its pre-evolution (`evo_lv <= pre_lv` literally across all levels `>= 0` incl. Lv 0/1), while linear level-up pre-evolutions reward delayed evolution by learning shared moves earlier.
   - **Law 8m (Zero-Grind Hidden Grottos & Wild Starter Pacing):** All 20 Hidden Grottos (`a/2/7/3`) carry strict schema validation, zero junk items, and **100% direct `(species, form)` wild availability** in `a/1/2/7`; across all 4 compiled seasonal blocks, all `27/27` Starters intentionally spawn as Stage-1 base forms at `>=5%` in **all 4 seasons** (so players can fill Stage-1 Pokédex slots directly without postgame Day Care breeding), paced at **`0` wild starters in Splits 0–3**, **`1` starter family per split in Splits 4–8 (`5` total)**, and the remaining `22` in Postgame Unova & Johto so your chosen starter stays unique through the early game.
   - **Law 8n (Ecological & Biome Integrity):** Across all 219 encounter tables and all 4 compiled seasonal blocks (`881` active seasonal pools / `629` active zone-method pairs): `0` strict non-floating fish/marine creatures on land (`grass`/`dark_grass`/`shimmering_grass`), `0` grounded non-aquatic terrestrial mons in Surf (`surf`/`rippling_surf` — Flying/Levitate permitted on Land & Surf with Water/aquatic preferred on Surf), `0` birds or non-aquatic land dwellers on Fishing Rods (`super_rod`/`rippling_rod`), and `0` Ice-type specialists in volcanic/desert zones (`Desert Resort`, `Relic Castle`, `Reversal Mountain`, `Burned Tower`).
   - **Law 8o (Pokédex Visibility — No Unseen Pre-Evolutions):** Later-stage wild spawns may match their zone's level curve ONLY when every pre-evolution is **either directly wild-obtainable (`a/1/2/7` / `a/2/7/3`) OR fielded by an active trainer (`a/0/9/2`)** by end-of-game independently in **both Easy/Normal and Challenge modes** (`438/438` per mode, 100% pre-evo visibility without breeding).
   - **Law 8p (Wild Ecology Level Ceiling & Two-Region EXP-Calibrated Lore Balance — `<= Lv 58` Lore Cap):** Super-high levels (`Lv 60–100`) are reserved strictly for trained Pokémon and static Legendaries; wild encounters across all 219 zones (`a/1/2/7`) and all 20 Hidden Grottos (`a/2/7/3`) cap cleanly at **`Lv 58`** (Story Splits 0–8 `<= Lv 52`; all 16 Starter Johto countryside zones like Routes 29–33, Violet City, Sprout Tower, Union Cave, Ilex Forest, Slowpoke Well & Ruins of Alph `Lv 8–15` base-stage only so beginner towns never spawn Lv 50+ Pidgeys or Lv 8 Pidgeots; Mid-Johto seas & towers `Lv 26–44`; Apex sanctuaries & Mt. Silver Cave Apex `Lv 46–58`). Unova's EXP-calibrated level curve (`13 → 18 → 24 → 30 → 35 → 41 → 47 → 52 → E4 60 / Iris 62`, enforced automatically by `c_hook_get_difficulty_level_cap` when Redux `a/0/2/1` is loaded, with `Cut=65 BP` / `Rock Smash=60 BP` protected by both validator & ROM verifier) matches Gen 5's real scaled-EXP yield across mandatory + optional trainers, opening `33` full postgame levels (`Lv 62 → 95`) for Johto where beginner Youngsters (`Lv 10–18`, incl. iconic Youngster Joey's `Lv 12 Rattata`) and 26 everyday hobbyists (`Lv 34–46`) match their local wildlife while **`221` elite Ace/Boss/Gym/Story trainers (`Lv 64–88`)** provide a rich sparring circuit for Johto Gyms (`64–78`), Johto E4 (`80–90`), and Red (`92–95`).
9. **Player Item & Economy Preservation + Tier 1–2 Counterplay Progression:** Never delete obtainability of unique held items (`BrightPowder`, `Sticky Barb`, `Grip Claw`, `Smoke Ball`), breeding Incenses, X-Items, Evolution Items, Mega Stones, Key Items, or HMs—expand specialty marts via `add_items`, lower Poké Ball prices 50% across the board (`₽100` base), all Repels to `₽10` (removing BB2's `Infinite Repel` Xtransceiver cheat toggle in `a/0/5/6[1286]` while keeping `Auto Run`), and all 4 Weather TMs to `₽10,000` (`a/0/2/4`, 32 updates incl. fixing 3 `₽0→₽3,000` Mart 86 Gen 9 evo items), and replace only redundant consumables/dead items (`Pass Orb`, `Max Repel`, `Pearl`, `TinyMushroom`, duplicate late TMs, Mail clutter). Stock **`66` Split 0–8 Mart TMs (`<= ₽10,000`, incl. `51/95` TM01–TM95)** alongside free story pickups to eliminate PWT BP grind for core tactics.
10. **Cascade-White-2-Scale Holistic Gen 1–9 Species/Move/Ability/Learnset Overhaul (Veteran Muscle Memory Is a Non-Goal for Redux):** Layer 1 Base preserves vanilla BB2 stats/types for players wanting familiar knowledge; Layer 2a Redux intentionally re-engineers **stats + 3-pillar audited retypings + modern abilities + level-up learnsets + TM01–TM125 compatibility + moves** together as cohesive kits across **1,062 species/forms** (all playable FE mons, all 27 starter lines, 389 non-starter pre-evolutions, 24 regional pre-evolutions, 102 regional/alternate/mid-battle forms, 41 static Legendaries, **170** audited base retypes / `187` total w/ forms with 100% level-up STAB + matching TM coverage, and **13** surgical outlier trims; **282** rebalanced moves including 100% of Champions 2026 changes & measured `5–10 PP` setup/stall discipline; **849** bio/anatomy-audited custom level-up learnsets (0 protected/priority cap-trims, 100% canonical signature moves, **102/102** stone/item/regional-item evos accelerated with `0` literal slower shared moves incl. Lv 0/1 & `>=8` moves above Lv 1, **319/340** base / **338/359** total incl. regional forms (`100%` of non-cocoon lines) rewarding delayed level-evolution with earlier shared moves, and binary-verified 3-stage Move Relearner at `AL[4] @ 0x0221894C`) + **428** TM01–TM95 compatibility upgrades (`593` grants) + **108** extended TML1 TM96–TM125 compatibility upgrades (`114` grants in `a/0/2/5[1535]`) with anatomy-safe family inheritance across all `532` evolution edges; **28** smoothed late evolutions; **20/20** zero-grind Hidden Grottos (`a/2/7/3`) with 100% direct wild availability & **27/27** 4-season wild Starters (`0` in Splits 0–3, `1/split` Splits 4–8); **32** `a/0/2/4` price updates (Poké Balls `₽100` base, Repels `₽10`, Weather TMs `₽10,000`, Mart 86 Gen 9 evo items `₽3,000`) + **13** scarce early/mid-game Evolution Stone/Item exploration rewards transitioning to unlimited Split 8+ League Mart 5 stock (`66` Split 0–8 Mart TMs `<= ₽10,000`); `76/76` Rippling Surf, `76/76` Rippling Rod, `48/48` Dark Grass & `124/124` Shimmering/Dust Cloud distinct pools, Law 8n ecological integrity across all `881` active seasonal pools (`629` active zone-method pairs), Law 8o `438/438` 100% pre-evo wild-or-trainer Pokédex visibility, Law 8p `<= Lv 58` wild level lore cap, strictly monotonic Spring wild BST curves across Splits `0..9`, `0` identical multi-floor dungeons, and 100% synced Unova Pokédex Habitat List `a/2/9/6` (58/58 areas) & Unova Pokédex Area Map `a/1/7/6` (`133/133` Unova Town-Map tables across `57/57` slots; Johto's `84` zones documented in `WILD_ENCOUNTERS.md`)).
11. **Lean, In-Character Route Trainers:** Normal routes stay brisk (`2.2–2.8` mons, `≤15%` items); Challenge routes raise tactical density (`2.8–3.5` mons, `25–35%` thematic items); every trainer class (`Scientist`, `Doctor`, `Musician`, `Harlequin`, `Hiker`, `Roughneck`) expresses its identity through micro-themes.
12. **Clean Three-Layer Modularity & Mode Discipline:** Layer 1 Base holds engine/QoL/visual/audio/Definitive moves (zero EV/IV editor, zero Pokémon Center NPCs, zero overworld catching, zero Level Cap row in Options); Layer 2a Redux stacks cleanly on Base; Layer 2b Nuzlocke stays isolated to preserve Base RAM/ROM headroom.

---

## 9. Research Corpus & Reproducibility Index

All findings in this doctrine are backed by reproducible scripts in `research/` (rebuilding `research/romhack_analysis.sqlite` from scratch; see [research/README.md](../research/README.md)):

| Document / Script | Scope & Evidence |
|---|---|
| [TEAM_DESIGN_CASE_STUDIES.md](TEAM_DESIGN_CASE_STUDIES.md) | 8 verbatim synergy engines, character arcs, Gym Trainer foreshadowing, Unova Split 0–8 blueprint, Johto curve audit, route class fingerprints, wild BST ceilings, `CascadeWhiteAI.md` mechanics, and Signature Pokémon rules |
| [DIFFICULTY_ANATOMY.md](DIFFICULTY_ANATOMY.md) | Quantitative difficulty dissection (`Legacy` → `Drayano` → `Cascade` → `Radical Red Normal/Hardcore` → `Run & Bun` → `Emerald Kaizo`), Fair vs. Unfair matrix, Easy/Normal/Challenge knobs, and Mega/G-Max/Regional pacing |
| [FEATURE_CATALOG.md](FEATURE_CATALOG.md) | 3-layer patch architecture, complete feature/source matrix, hard user exclusions, and RAM/ROM budgets |
| [TODO.md](TODO.md) | Phased execution tracker (Phases 1–4) |
| `research/analyze.py` & `research/deep_analysis.py` | Cross-hack school comparisons, held-item rankings, BST/retype/ability consensus |
| `research/analyze_movepools.py` | Full movepool (301k rows), TM/Tutor investment tiers (719 rows), Split 0–4 counterplay SQL audit, late-evolving lines |
| `research/synergy_and_story_study.py` | Synergy prevalence across 3,213 milestones, character-arc progressions, Gym Trainer foreshadowing |
| `research/johto_routes_ecology_study.py` | Johto level curve audit, route class micro-themes, Unova/Kalos/Kanto wild BST envelopes |
| `research/analyze_difficulty.py` | Route tax, survival vs. offensive item rates, coverage index, Radical Red Normal vs. Hardcore diff, Run & Bun anatomy |
| `research/analyze_forms_and_megas.py` & `research/analyze_aces.py` | Mega/G-Max/Z-Move/Regional form pacing & Signature Pokémon spotlight metrics |

