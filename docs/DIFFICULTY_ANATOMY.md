# Anatomy of Battle Difficulty: Radical Red, Run & Bun, and the Full ROM-Hack Spectrum

> Quantitative & mechanical dissection of **what actually makes Pokémon battles difficult**, backed by `research/analyze_difficulty.py` across **21 ROM hacks** (`15,576` trainers, `3,213` milestones, `47,204` Pokémon) in **`research/romhack_analysis.sqlite`**, including newly ingested **Pokémon Run & Bun** (`dekzeh/calc`: `365` trainers, `1,624` Pokémon) and **Radical Red 4.1 Normal vs. Hardcore**.

---

## 1. The Quantitative Difficulty Spectrum (Hard Data)

### A. "Route Tax" — Regular (Non-Milestone) Trainer Lethality
| Hack (Mode) | Route Trainers | Avg Mons | Held Item % | 4-Move % | Priority % | Pivot % | Hazard % |
|---|---:|---:|---:|---:|---:|---:|---:|
| **X & Y Legacy** (Norm) | 192 | `1.91` | `12.0%` | `18.8%` | `2.2%` | `2.5%` | `0.0%` |
| **Renegade Platinum** (Norm) | 905 | `2.45` | `18.1%` | `91.2%` | `14.5%` | `2.9%` | `0.8%` |
| **BB2 Redux 1.4** (Norm) | 658 | `3.03` | `18.9%` | `69.8%` | `14.4%` | `2.5%` | `1.0%` |
| **Sterling Silver** (Norm) | 598 | `2.61` | `12.0%` | `97.2%` | `18.9%` | `6.0%` | `1.1%` |
| **Cascade White 2** (Norm) | 691 | `2.72` | `38.3%` | `57.0%` | `8.0%` | `3.8%` | `1.1%` |
| **Radical Red 4.1** (Norm) | 381 | `2.91` | `39.5%` | `91.4%` | `15.6%` | `8.7%` | `3.3%` |
| **Radical Red 4.1** (Hard) | 381 | `3.11` | `47.3%` | `92.2%` | `16.4%` | `10.4%` | `3.8%` |
| **Emerald Kaizo** (Norm) | 322 | `3.16` | `82.0%` | `86.1%` | `21.4%` | `2.2%` | `1.3%` |
| **Run & Bun** (Hard) | 318 | **`4.31`** | **`99.6%`** | `93.1%` | `20.3%` | `2.1%` | **`6.2%`** |

### B. Milestone Action Economy, Survival Denial & Power Density
| Hack (Mode) | Avg Mons | Item % | Offensive Item % | **Survival/Denial Item %** | Priority % | Pivot % | Speed Ctrl % | Attacking Types / Mon | Early BST (Lv1–25) | Mid BST (26–45) | Late BST (46–65) | End BST (66+) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **X & Y Legacy** | `3.0` | `35.9%` | `5.1%` | `12.3%` | `15.7%` | `3.2%` | `8.5%` | `2.75` | `335` | `443` | `486` | `504` |
| **Renegade Platinum** | `3.6` | `63.2%` | `28.1%` | `23.2%` | `22.0%` | `4.1%` | `7.6%` | `2.77` | `326` | `439` | `467` | `511` |
| **BB2 Redux 1.4** | `4.1` | `73.8%` | `16.2%` | **`38.5%`** | `23.2%` | `7.5%` | `12.4%` | `2.98` | `353` | `469` | `493` | `519` |
| **Cascade White 2** | `3.4` | `51.7%` | `11.4%` | `20.0%` | `12.8%` | `3.1%` | `4.3%` | **`3.17`** | `364` | `441` | `470` | `514` |
| **Sterling Silver** | `4.7` | `64.4%` | `11.8%` | `29.6%` | `21.3%` | `12.9%` | `11.3%` | `2.92` | `383` | `472` | `500` | `534` |
| **Radical Red** (Norm) | `5.1` | `96.2%` | `11.4%` | **`37.8%`** | **`25.4%`** | **`18.3%`** | `8.1%` | `2.83` | `326` | `470` | `506` | `523` |
| **Radical Red** (Hard) | `5.4` | `98.2%` | `12.4%` | `32.8%` | `20.2%` | `15.7%` | `8.4%` | `2.86` | `347` | `477` | `521` | `532` |
| **Run & Bun** (Hard) | `5.4` | **`100.0%`** | `11.0%` | **`38.6%`** | `19.3%` | `2.8%` | `11.8%` | `2.84` | **`457`** | **`495`** | `517` | **`554`** |

---

## 2. The Seven Mechanical Levers That Actually Create Difficulty

### Lever 1: Survival & Denial Items Beat Raw Offense (`Surv%` > `OffIt%`)
The single most surprising empirical finding: **`Run & Bun` (`11.0%`) and `Radical Red` (`11.4%`) use FEWER pure offensive items (`Choice`/`Life Orb`) than `Renegade Platinum` (`28.1%`) — yet pack `~38%` survival/denial items (`Focus Sash`, `Type-Resist Berries`, `Lum Berry`, `Sitrus/Iapapa Berry`, `Eviolite`, `Leftovers`, `Assault Vest`, `Air Balloon`, `Weakness Policy`)!**
- **Why:** A glass cannon holding `Choice Band` still gets OHKO'd for zero damage taken. A Pokémon holding **`Focus Sash`**, **`Rindo Berry`** (e.g., Run & Bun Roxanne's `Carracosta [Solid Rock] @ Rindo Berry`), **`Sturdy + Custap Berry`** (Run & Bun Wattson's `Magnezone` surviving at 1 HP to Custap-`Explosion`!), **`Lum Berry`** (shrugging off sleep/burn cheese), or **`Eviolite`** *guarantees surviving an exchange and forcing damage onto the player* — turning OHKO sweeps into real multi-turn HP budgeting.

### Lever 2: Action Economy & Tempo Denial
Hard hacks prevent the player from trading 1-for-1 on their own terms:
- **Guaranteed Tempo Leads:** `Focus Sash`/`Sturdy` leads (`Stealth Rock`, `Sticky Web`, `Toxic Spikes`, `Spikes`, `Taunt`, `Explosion`, `Endeavor` — e.g., Run & Bun Flannery's `Salazzle @ Focus Sash` with `Fake Out + Endeavor`).
- **Pivot Chains:** `Radical Red` puts pivot moves (`Flip Turn`, `Volt Switch`, `U-turn`, `Teleport`, `Parting Shot`) on **`18.3%`** of all boss Pokémon (`Misty`'s `Frogadier` + `Floatzel` both run `Flip Turn`; `Surge`'s `Pincurchin` + `Vikavolt` + `Mega Manectric` run `Volt Switch`), denying the player clean matchups.
- **Speed Control & Priority Traps:** `20–25%` of boss mons carry priority (`Fake Out`, `First Impression`, `Sucker Punch`, `Ice Shard`, `Aqua Jet`, `Mach Punch`, `Extreme Speed`) or speed disruption (`Icy Wind`, `Electroweb`, `Rock Tomb`, `Tailwind`, `Trick Room`, `Unburden`, `Weather Rush`). You cannot outspeed your way out of every fight.

### Lever 3: Anti-Switch-In Coverage ("No Free Safe Switch-Ins")
Every elite difficulty hack averages **`2.83–3.17` distinct attacking types per boss Pokémon** (with `Cascade White 2` highest at `3.17`!).
- **How it works:** Instead of 4 same-type moves, a Water boss carries `Scald + Ice Beam + Hidden Power Grass + Focus Blast`; an Electric boss (`Run & Bun Wattson`) carries `Magnezone (HP Grass)` + `Lanturn (Scald + Ice Beam)` + `Rotom-Fan (Levitate + Air Slash + Will-O-Wisp)` + `Zeraora @ Shuca Berry (Close Combat + Grass Knot)` + `Eelektross (Levitate + Aqua Tail + Drain Punch)`!
- **Result:** Switching a Ground-type into an Electric gym is no longer an automatic win — every switch-in has to be earned by scouting the specific slot's coverage!

### Lever 4: Power Density Compression (BST & Evolution Stage vs. Player Box)
Notice **Table B's Early BST column**: `X&Y Legacy` (`335`), `RenPlat` (`326`), `Radical Red Normal` (`326`) vs. **`Run & Bun` (`457` avg BST at Lv 19–25!)**.
- In `Run & Bun`, Gym 1 Roxanne (Lv 23–25) already fields `Bisharp @ Focus Sash [Defiant]`, `Zygarde-10% (Thousand Arrows + Extreme Speed)`, `Aurorus`, `Carracosta`, `Lunatone @ Weakness Policy`, and `Solrock`, while the player is drafting from early evolutions.
- **Design takeaway:** Tuning **evolution stage, BST density, survival items, and TR3D IV/EV/Nature tiers** per split is a far cleaner difficulty dial between Easy / Normal / Challenge than forcing players to fight bosses with an unfair level disadvantage — which is why Redux calibrates Challenge Mode's Edge EXP Level Cap (`+1/+1/+2/+2/+3/+3/+4/+4` across Unova Gyms, `+4` late Unova / Johto / Red) to match B2W2's native `a/0/1/2` Challenge zone level offsets to the exact integer!

### Lever 5: Rule Constraints & Anti-Cheese Mechanics (Symmetrical vs. Asymmetrical)
Compare **Run & Bun + Radical Red Normal** against **Radical Red Hardcore**:
- **Symmetrical Guardrails (Universally Praised):**
  - **Forced Set Mode** (biggest fair difficulty multiplier in Pokémon — eliminates free post-KO revenge switching).
  - **Strict Level Caps** (prevents brute-force over-leveling).
  - **Zero-EV Flat Math (Run & Bun):** Removing EVs entirely eliminates tedious EV grinding and makes base stats, Natures, items, and damage rolls razor-sharp and predictable.
  - **In-Team Anti-Cheese Counters (Run & Bun):** Instead of *banning* the player from using `Intimidate`, status, or setup, dekzeh puts **`Defiant`** (`Bisharp`, route `Primeape`), **`Lum Berry`** (even on route trainers!), **`Knock Off`** (strips player `Eviolite`/`Leftovers`), **`Clear Smog`/`Haze`/`Encore`**, and **`Focus Sash`** on opponents — so player tools still work, *you just have to sequence them intelligently*.
- **Asymmetrical Rule Bans (Radical Red Hardcore — Polarizing!):**
  - Hardcore jumps Brock (`4 → 6` mons, `Sand Stream + Sand Rush` at Badge 1), Misty (`4 → 6`, `Drizzle + Swift Swim` at Badge 2), Sabrina (`Tapu Fini + Glastrier + Magearna @ Z-Move + Iron Hands`), Blaine (`Sandy Shocks + Great Tusk + Walking Wake + Ho-Oh @ Flyinium Z`, `avgBST 577`), **bans** player setup moves, `Protect`, weather/terrain abilities, `Light Clay`, `Weakness Policy`, and `Air Balloon`, and gives bosses **permanent un-removable weather/terrain/Tailwind/Trick Room**.
  - **Verdict for our Redux:** Adopt the **chess-puzzle rigor** of `Radical Red Normal` & `Run & Bun`, and **REJECT** asymmetric Hardcore bans and legendary spam on standard Gym Leaders. Both sides should obey the exact same rules of Pokémon!

### Lever 6: Transparent, Deterministic AI (Chess vs. Input-Reading)
- **`Run & Bun` (Croven/dekzeh AI)** & **`Cascade White 2`** both succeed in research because their AI is **smart AND deterministic**:
  - Evaluates exact KO thresholds, switch-in matchups, immunity abilities, `Unaware`, reserve stronger moves (`Volt Switch`/`U-turn`), priority necessity, and Doubles ally synergy — **without cheating by reading the player's button input after selection**.
  - Paired with **`Battle Scan`** (already built into BB2 Enhanced!), the player can inspect enemy stats/abilities/moves in-battle and make informed chess decisions rather than blind guesses.

### Lever 7: Route Attrition & Resource Economy ("Route Tax")
- `Run & Bun` (`4.31` mons/route, `99.6%` items, `6.2%` hazards) turns every route into a mini-gauntlet where losing HP or an item to a route trainer creates real attrition.
- However, for a **playable, enjoyable adventure** (not strictly a hardcore Nuzlocke gauntlet), `Emerald Kaizo` (`82%` route items) and `Run & Bun` (`99.6%`) can feel exhausting for casual/Normal players.
- **Our Sweet Spot:** Keep **route trainers** clean, brisk, and tactical across all splits (`1.6–3.0` mons scaling organically from Split 0 to Split 9, `0%` items through Split 3 rising to `~19%` late game, zero banned cheese, explicit Full-Sandbox abilities, and legal player-recreatable movesets). Because B2W2 shares route trainer IDs across modes, Easy/Normal/Challenge differentiate route trainers cleanly via B2W2's native zone level modifiers (`-1..-5` Easy / `+1..+4` Challenge) and our `TR3D` (`a/0/9/2[1329]`) 3-tier IV/EV/Nature engine!

---

## 3. Fair vs. Unfair Difficulty Matrix (Enforceable Policy for BB2 Redux)

| Dimension | **ADOPT (Fair Chess Difficulty)** | **REJECT (Artificial / Unfun Difficulty)** |
|---|---|---|
| **Battle Rules** | Forced Set & No Bag Items in Normal/Challenge; full-game Edge EXP caps ON in Normal/Challenge (OFF in Easy); symmetric rules for player & AI | Asymmetric bans forbidding player `Protect`/Weather/Setup while bosses get permanent un-clearable fields |
| **Enemy Items** | `Focus Sash`, `Type-Resist Berries`, `Lum`/`Sitrus`, `Eviolite`, `Leftovers`, `Air Balloon`, `White/Power Herb`, `Assault Vest`, `Choice`/`Life Orb`, `Custap + Sturdy` | `Bright Powder`, `Lax Incense`, `Quick Claw`, `King's Rock` flinch cheese |
| **Enemy Moves** | `2.8–3.2` coverage types/mon, pivots, hazards, priority, weather/terrain/TR, `Defiant`/`Unaware`/`Clear Smog` anti-cheese | OHKO moves (`Sheer Cold`/`Fissure`/`Horn Drill`), `Double Team`/`Minimize`, `Swagger` confusion RNG |
| **AI & Information** | Boundless AI policy (difficulty-gated knowledge, hazard-aware switching) + visible `Battle Scan`; Doubles ally-synergy combos | Input-reading AI that peeks at the player's chosen action after selection |
| **Boss Scaling** | Escalate via **team size, BST/evolution stage, synergy tightness, survival items, and IVs** across Easy → Normal → Challenge | Random Box Legendaries (`Ho-Oh`, `Magearna`, `Zeraora`) dropped onto mid-game Gym Leaders |
| **Player Tools** | Curated encounters (`10–15`/loc), Tier 1–2 tactical TMs before the milestone that tests them, affordable tutors, accessible Egg Moves | Locking core counterplay (`Protect`, `Taunt`, `Roar`, `U-turn`) behind BP/Shard grind or Postgame |

---

## 4. Exact Easy / Normal / Challenge Difficulty Knobs for Boundless Black 2 Redux

Using the 7 levers above, every milestone & split in our Redux scales along **five clean, measurable knobs** (no unfair hacks or asymmetric bans):

| Knob | **Easy Mode** *(Classic Rules)* | **Normal Mode** *(Legacy + Drayano + Cascade Core)* | **Challenge Mode** *(Run & Bun / RR-Normal Chess)* |
|---|---|---|---|
| **Level Caps** | **OFF** | **ON** (Full-game Edge EXP: `13→62` Unova, `66→80→87→90→95` Johto/Red) | **ON** (Full-game Edge EXP calibrated to native B2W2 zone offsets: `14→66` Unova, `70→84→91→94→99` Johto/Red) |
| **Battle Style** | Shift / Set (player choice) | **Forced Set** (Set/Shift hidden in Options) | **Forced Set** (Set/Shift hidden in Options) |
| **Trainer Bag Items** | **Allowed** | **Disabled** (Native `noItemFlag`) | **Disabled** (Native `noItemFlag`) |
| **Milestone Rosters** | Shares Normal Mode rosters (`3 → 5 → 6` Unova, `6` Johto) at native Easy zone offsets (`-1..-5` Lv) | `3 → 5 → 6` mons Unova (`tr_153..160`, `38..41`, `341`); `6` mons Johto | Dedicated harder Challenge rosters (`4 → 6 → 6` Unova `tr_764..781`) + native `+1..+4` zone offsets; Johto/postgame bosses share IDs (B2W2 engine constraint) and differentiate via `TR3D` + `+4` zone offsets |
| **Survival/Tactical Items** | Shares Normal Mode items; softened by Easy levels, Shift mode, Bag items, and light `TR3D` spreads | `~63%` (Ace/Lead tactical items, Megas incl. Burgh Mega Scizor, & select Resist Berries) | `~90–100%` (Full Sash, Resist Berries, Lum, Eviolite, Leftovers, LO, Megas) |
| **Enemy Coverage & IVs/EVs (`TR3D`)** | Light organic `1–20` IVs & `0–240` EVs, Neutral Natures (Pinnacle Aces carry signature Nature) | `2.8` attack types/mon, organic `4–30` IVs & `0–468` EVs (Pinnacle Ace-only `31 IV / 508 EV`), clear single gimmick | `3.0–3.2` attack types/mon, `20–31` IVs (`31 IV / 508 EV` Split 7+) + optimal Natures, anti-cheese slots (`Defiant`/`Lum`/`Priority`/`Pivots`), selective Doubles/Trick Room/Weather layers |
| **Route Trainers** | Shared route IDs (`1.6–3.0` avg mons by split, `0%→19%` held items) scaled via Easy zone levels & `TR3D` Tier 0 | Shared route IDs (`1.6–3.0` avg mons by split, `0%→19%` held items) scaled via Normal zone levels & `TR3D` Tier 1 | Shared route IDs (`1.6–3.0` avg mons by split, `0%→19%` held items) scaled via Challenge zone levels (`+1..+4`) & `TR3D` Tier 2 |

---

## 5. Mega Evolutions, G-Max-as-Mega, Z-Moves & Regional Forms (`research/analyze_forms_and_megas.py`)

### A. Cross-Hack Mega & Z-Move Pacing Data
| Hack (Mode) | Bosses w/ Mega | Earliest Boss Mega (Lv) | Mega as Lead % | Mega as Ace % | Bosses w/ Z-Moves |
|---|---:|---|---:|---:|---:|
| **X & Y Legacy** (Norm) | 84 | **Lv 30** (Korrina; then Gym 4+ every Leader) | `9%` | **`77%`** | `0` |
| **Eternal X / Wilting Y** | 13 | **Lv 37** (Korrina) | `0%` | **`77%`** | `0` |
| **Rising Ruby / Sinking S.** | 73 | **Lv 50** (Winona) | `4%` | **`92%`** | `0` |
| **Photonic Sun / Prismatic M.** | 23 | **Lv 66** (Plumeria) | `12%` | `32%` | `25` |
| **Radical Red 4.1** (Norm) | 61 | **Lv 34** (Lt. Surge, Gym 3) | `4%` | `56%` | `9` |
| **Radical Red 4.1** (Hard) | 61 | **Lv 36** (Lt. Surge, Gym 3) | `11%` | `60%` | `39` |
| **Run & Bun** (Hard) | 39 | **Lv 35** (Wattson, Gym 3) | `17%` | **`68%`** | `0` |
| **Boundless Black 2** (Current) | 57 | **Lv 27** (Burgh, Gym 3 — `Mega Scizor`!) | `2%` | **`74%`** | `1` |

### B. Boundless Black 2's Built-In Form Sandbox (Already In-Engine!)
Audited directly from `bb2_official_docs.html`:
- **`98` Mega & Primal Forms** — including **37 Legends Z-A / Gen 6–9 custom Megas** (`Mega Excadrill` [`Piercing Drill`], `Mega Eelektross` [`Eelevate`], `Mega Chandelure`, `Mega Emboar`, `Mega Scolipede`, `Mega Scrafty`, `Mega Dragalge`, `Mega Drampa`, `Mega Starmie` [`Huge Power`], `Mega Froslass` [`Snow Warning`], `Mega Malamar` [`Contrary`], `Mega Meganium` [`Mega Sol`], `Mega Feraligatr` [`Dragonize`], `Mega Dragonite`, `Mega Clefable` [`Magic Bounce`], `Mega Raichu X/Y`, `Mega Chesnaught/Delphox/Greninja`, etc.).
- **`31` Gigantamax-as-Mega Forms** (`119` Mega Stones total!) — converting Dynamax's broken 3-turn 2× HP mechanic into permanent, balanced `+100 BST` Mega Evolutions with bespoke abilities (`G-Max Blastoise` [`Drizzle`], `G-Max Venusaur` [`Canopy`], `G-Max Orbeetle` [`Psychic Surge`], `G-Max Hatterene` [`Misty Surge`], `G-Max Sandaconda` [`Quicksand`], `G-Max Coalossal` [`Boiler`], `G-Max Toxtricity` [`Stun Shock`], `G-Max Garbodor` [`Toxic Chain`], `G-Max Corviknight` [`Stamina`], `G-Max Grimmsnarl` [`Fur Coat`], `G-Max Alcremie` [`Regenerator`], `G-Max Kingler` [`Tough Claws`], `G-Max Lapras` [`Liquid Voice`], `G-Max Duraludon` [`Dragon's Maw`], `G-Max Pikachu` [`Electric Surge`]).
- **`58` Regional Forms** (`18` Alolan, `20` Galarian, `16` Hisuian, `4` Paldean).

### C. Design Rules for Megas, G-Max-as-Mega & Regional Forms in BB2 Redux
1. **Iconic Mega Exam at Burgh (`tr_154` / `tr_766`) → Symmetric Mega Play from Badge 3 Onward:**
   - **Locked Design Invariant:** **Burgh (`tr_154` Normal/Easy & `tr_766` Challenge) ALWAYS fields his signature `Mega Scizor` (`Scizor @ Scizorite`)** as Castelia City's iconic Mid-Early Mega Exam — directly honoring Boundless Black 2's flagship "defeat Burgh → earn `Scizorite` + Mega Ring" payoff!
   - **Teach → Equip → Test Support Around Mega Scizor:** Rather than weakening Burgh's identity, Redux builds a complete 6-line counterplay curriculum before Castelia Gym (`Growlithe` + Castelia Sewers `Fire Stone`, `Fletchinder`, `Golbat`, `Boldore`/`Drilbur` Rapid Spin, Poison/Fire Neutralizing Gas `Koffing`, plus Castelia `Heavy-Duty Boots`, Sewers `Safety Goggles`, and Castelia Gym Harlequin Anders's `Scyther` priority preview) alongside a detailed Gym Guide briefing (`a/0/0/3` bank `35:6`).
   - **Symmetric Mega Escalation (Badge 4+):** Right after earning the Mega Ring & `Scizorite` from Burgh, **Elesa (Gym 4, `Mega Eelektross`, 620 BST)** kicks off full symmetric Mega vs. Mega battles through Clay (`Mega Excadrill`), Skyla (`Mega Altaria`), Drayden (`Mega Drampa`), Marlon (`Mega Starmie`), the Elite Four, Champion Iris (`Mega Salamence`), and Johto!
2. **Preserve BB2's Brilliant "Defeat Boss → Earn Their Mega Stone" Loop (And Fix BP-Locked Stones):**
   - BB2 already rewards `Scizorite` (Burgh), `Mawilite` (Valerie), `Eelektrossite` (Elesa), `Excadrite` (Clay), `Altarianite` (Skyla), `Drampanite` (Drayden), `Starminite` (Marlon), `Metagrossite` (Colress), `Malamarite` (Shadow Triad) — **keep this exact loop**, and **unlock BB2's 3 BP-locked stones (`Gengarite` 64 BP, etc.)** via exploration/side-trainers instead of PWT grind! Also smooth out the `46`-stone dump after Skyla by spreading underdog Mega/G-Max Stones (`Beedrillite`, `Butterfreeite`, `Audinite`, `Pidgeotite`, `Kinglerite`, `Garbodorite`, `Orbeetlite`, `Drednawite`) into Splits 3–5 so players can build around early Megas just like `Inclement Emerald` & `X&Y Legacy`.
3. **Ace Closer by Default (`~75%`), Field-Setter Lead Strategically (`~15–20%`):**
   - Place Megas in the **Ace slot** for dramatic boss climaxes (`Mega Eelektross`, `Mega Excadrill`, `Mega Altaria`, `Mega Drampa`, `Mega Starmie`, `Mega Chandelure`).
   - Place Megas in the **Lead slot** strictly when the Mega sets the fight's core field/weather/terrain (`Mega Charizard Y` Drought, `Mega Abomasnow` / `Mega Froslass` Snow Warning, `G-Max Blastoise` Drizzle, `G-Max Orbeetle` Psychic Surge, `G-Max Sandaconda` Quicksand, `G-Max Pikachu` / `Mega Raichu X` Electric Surge).
4. **Use G-Max-as-Mega & Regional Forms to Spotlight Underdogs and Plug Type Holes:**
   - Follow `Radical Red` & `Inclement Emerald`: give mid/weak species (`Butterfree`, `Kingler`, `Garbodor`, `Orbeetle`, `Sandaconda`, `Coalossal`, `Centiskorch`, `Alcremie`, `Copperajah`) their G-Max-as-Mega stones early enough in the story to matter!
   - Place **Regional Forms** (`Alolan`, `Galarian`, `Hisuian`, `Paldean`) both in ecologically fitting routes (e.g., `Galarian Weezing` in Virbank Complex, `Hisuian Zoroark` in Strange House, `Alolan Sandshrew/Vulpix` in Giant Chasm/Ice Path) and as thematic Gym hole-pluggers (`Alolan Muk`, `Alolan Marowak`, `Galarian Slowking`, `Hisuian Goodra`, `Hisuian Avalugg`).
5. **Avoid Z-Move One-Shot Spam:** Keep our Redux centered on **Mega + G-Max-as-Mega + Regional Forms** (like `X&Y Legacy`, `Inclement Emerald`, and `Run & Bun`) rather than Radical Red Hardcore's 39 Z-Move bosses, keeping damage ranges readable and fair.

