# Anatomy of Battle Difficulty: Radical Red, Run & Bun, and the Full ROM-Hack Spectrum

> The tables use selected difficulty modes from `analyze_difficulty.py`. “Route” includes all non-milestone trainer rows. Coverage counts recognized attacking types on Pokémon with listed moves. BST and move types use the shared Definitive and Radical Red lookups. See the [current sample and methods](../../../research/notes/other_hacks/TRACKED_HACKS_FULL_REPORT.md).

---

## 1. The Quantitative Difficulty Spectrum (Hard Data)

### A. "Route Tax" — Regular (Non-Milestone) Trainer Lethality
| Hack (Mode) | Route Trainers | Avg Mons | Held Item % | 4-Move % | Priority % | Pivot % | Hazard % |
|---|---:|---:|---:|---:|---:|---:|---:|
| **X & Y Legacy** (Norm) | 192 | `1.91` | `12.0%` | `18.8%` | `2.2%` | `2.5%` | `0.0%` |
| **Renegade Platinum** (Norm) | 905 | `2.45` | `18.1%` | `91.2%` | `14.5%` | `2.9%` | `0.8%` |
| **BB2 Redux 1.4** (Norm) | 658 | `3.03` | `18.9%` | `69.8%` | `14.4%` | `2.5%` | `1.0%` |
| **Sterling Silver** (Norm) | 598 | `2.61` | `12.0%` | `97.2%` | `18.9%` | `6.0%` | `1.1%` |
| **Cascade White 2** (Norm) | 756 | `2.69` | `37.3%` | `56.0%` | `8.3%` | `3.6%` | `1.0%` |
| **Radical Red 4.1** (Norm) | 381 | `2.91` | `39.5%` | `91.4%` | `15.6%` | `8.7%` | `3.3%` |
| **Radical Red 4.1** (Hard) | 381 | `3.11` | `47.3%` | `92.2%` | `16.4%` | `10.4%` | `3.8%` |
| **Emerald Kaizo** (Norm) | 322 | `3.16` | `82.0%` | `86.1%` | `21.4%` | `2.2%` | `1.3%` |
| **Run & Bun** (Hard) | 318 | **`4.31`** | **`99.6%`** | `93.1%` | `20.3%` | `2.1%` | **`6.2%`** |

### B. Milestone Action Economy, Survival Denial & Power Density
| Hack (Mode) | Avg Mons | Item % | Offensive Item % | **Survival/Denial Item %** | Priority % | Pivot % | Speed Ctrl % | Attacking Types / Mon | Early BST (Lv1–25) | Mid BST (26–45) | Late BST (46–65) | End BST (66+) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **X & Y Legacy** | `3.0` | `35.9%` | `5.1%` | `12.3%` | `15.7%` | `3.2%` | `8.5%` | `2.74` | `335` | `443` | `486` | `504` |
| **Renegade Platinum** | `3.6` | `63.2%` | `28.1%` | `23.2%` | `22.0%` | `4.1%` | `7.6%` | `2.77` | `326` | `439` | `467` | `511` |
| **BB2 Redux 1.4** | `4.1` | `73.8%` | `16.2%` | **`38.5%`** | `23.2%` | `7.5%` | `12.4%` | `2.98` | `353` | `469` | `493` | `519` |
| **Cascade White 2** | `4.7` | `66.2%` | `16.5%` | `27.4%` | `13.5%` | `4.1%` | `5.3%` | **`3.21`** | `334` | `476` | `502` | `515` |
| **Sterling Silver** | `4.7` | `64.4%` | `11.8%` | `29.6%` | `21.3%` | `12.9%` | `11.3%` | `2.92` | `383` | `472` | `500` | `534` |
| **Radical Red** (Norm) | `5.1` | `96.2%` | `11.4%` | **`37.8%`** | **`25.4%`** | **`18.3%`** | `8.1%` | `2.81` | `326` | `470` | `506` | `523` |
| **Radical Red** (Hard) | `5.4` | `98.2%` | `12.4%` | `32.8%` | `20.2%` | `15.7%` | `8.4%` | `2.85` | `347` | `477` | `521` | `532` |
| **Run & Bun** (Hard) | `5.4` | **`100.0%`** | `11.0%` | **`38.6%`** | `19.3%` | `2.8%` | `11.8%` | `2.83` | **`457`** | **`495`** | `517` | **`554`** |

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
Cascade White 2 has the highest observed average in the table at **3.21 recognized attacking types** per milestone Pokémon with recorded moves.
- **How it works:** Instead of 4 same-type moves, a Water boss carries `Scald + Ice Beam + Hidden Power Grass + Focus Blast`; an Electric boss (`Run & Bun Wattson`) carries `Magnezone (HP Grass)` + `Lanturn (Scald + Ice Beam)` + `Rotom-Fan (Levitate + Air Slash + Will-O-Wisp)` + `Zeraora @ Shuca Berry (Close Combat + Grass Knot)` + `Eelektross (Levitate + Aqua Tail + Drain Punch)`!
- **Result:** Switching a Ground-type into an Electric gym is no longer an automatic win — every switch-in has to be earned by scouting the specific slot's coverage!

### Lever 4: Power Density Compression (BST & Evolution Stage vs. Player Box)
Notice **Table B's Early BST column**: `X&Y Legacy` (`335`), `RenPlat` (`326`), `Radical Red Normal` (`326`) vs. **`Run & Bun` (`457` avg BST at Lv 19–25!)**.
- In `Run & Bun`, Gym 1 Roxanne (Lv 23–25) already fields `Bisharp @ Focus Sash [Defiant]`, `Zygarde-10% (Thousand Arrows + Extreme Speed)`, `Aurorus`, `Carracosta`, `Lunatone @ Weakness Policy`, and `Solrock`, while the player is drafting from early evolutions.
- **Design takeaway:** Tuning **evolution stage, BST density, survival items, and TR3D IV/EV/Nature tiers** per split is the primary difficulty dial across Easy, Normal, and Challenge; Normal and Challenge share the exact same Edge EXP player cap (`13→62` Unova, `66→80→87→90→95` Johto/Red) so Challenge's native `+1..+4` bonus levels stay active above the cap without resorting to arbitrary over-leveled stat walls.

### Lever 5: Rule Constraints & Anti-Cheese Mechanics (Symmetrical vs. Asymmetrical)
Compare **Run & Bun + Radical Red Normal** against **Radical Red Hardcore**:
- **Symmetrical Guardrails (Universally Praised):**
  - **Forced Set Mode** (biggest fair difficulty multiplier in Pokémon — eliminates free post-KO revenge switching).
  - **Strict Level Caps** (prevents brute-force over-leveling).
  - **Zero-EV Flat Math (Run & Bun):** Removing EVs entirely eliminates tedious EV grinding and makes base stats, Natures, items, and damage rolls razor-sharp and predictable.
  - **In-Team Anti-Cheese Counters (Run & Bun):** Instead of *banning* the player from using `Intimidate`, status, or setup, dekzeh puts **`Defiant`** (`Bisharp`, route `Primeape`), **`Lum Berry`** (even on route trainers!), **`Knock Off`** (strips player `Eviolite`/`Leftovers`), **`Clear Smog`/`Haze`/`Encore`**, and **`Focus Sash`** on opponents — so player tools still work, *you just have to sequence them intelligently*.
- **Asymmetrical Rule Bans (Radical Red Hardcore — Polarizing!):**
  - Hardcore jumps Brock (`4 → 6` mons, `Sand Stream + Sand Rush` at Badge 1), Misty (`4 → 6`, `Drizzle + Swift Swim` at Badge 2), Sabrina (`Tapu Fini + Glastrier + Magearna @ Z-Move + Iron Hands`), Blaine (`Sandy Shocks + Great Tusk + Walking Wake + Ho-Oh @ Flyinium Z`, `avgBST 577`), **bans** player setup moves, `Protect`, weather/terrain abilities, `Light Clay`, `Weakness Policy`, and `Air Balloon`, and gives bosses **permanent un-removable weather/terrain/Tailwind/Trick Room**.
  - **Verdict for our Unwritten base:** Adopt the **chess-puzzle rigor** of `Radical Red Normal` & `Run & Bun`, and **REJECT** asymmetric Hardcore bans and legendary spam on standard Gym Leaders. Both sides should obey the exact same rules of Pokémon!

### Lever 6. Readable battle decisions

Battle Scan exposes the opposing moves and abilities. Easy predictions use revealed moves, Normal also considers hidden same-type moves and Challenge considers the full set. Moves with no PP are excluded. Switch and scoring rolls can vary. The [player FAQ](BATTLE_AI_PLAYER_FAQ.md) explains these limits.

### Lever 7: Route Attrition & Resource Economy ("Route Tax")
- `Run & Bun` (`4.31` mons/route, `99.6%` items, `6.2%` hazards) turns every route into a mini-gauntlet where losing HP or an item to a route trainer creates real attrition.
- However, for a **playable, enjoyable adventure** (not strictly a hardcore Nuzlocke gauntlet), `Emerald Kaizo` (`82%` route items) and `Run & Bun` (`99.6%`) can feel exhausting for casual/Normal players.
- **Our Sweet Spot:** Keep **route trainers** clean, brisk, and tactical across all splits (`1.6–3.0` mons scaling organically from Split 0 to Split 9, `0%` items through Split 3 rising to `~19%` late game, zero banned cheese, explicit Full-Sandbox abilities, and legal player-recreatable movesets). Easy, Normal, and Challenge differentiate route trainers via B2W2's native zone level modifiers (`-1..-5` Easy / `+1..+4` Challenge), our `TR3D` (`a/0/9/2[1329]`) 3-tier IV/EV/Nature engine, and 60 curated Challenge route sets (`tr_871..930`).

---

## 3. Fair vs. Unfair Difficulty Matrix (Enforceable Policy for the Unwritten base)

| Dimension | **ADOPT (Fair Chess Difficulty)** | **REJECT (Artificial / Unfun Difficulty)** |
|---|---|---|
| **Battle Rules** | Forced Set & No Bag Items in Normal/Challenge; full-game Edge EXP caps ON in Normal/Challenge (OFF in Easy); symmetric rules for player & AI | Asymmetric bans forbidding player `Protect`/Weather/Setup while bosses get permanent un-clearable fields |
| **Enemy Items** | `Focus Sash`, `Type-Resist Berries`, `Lum`/`Sitrus`, `Eviolite`, `Leftovers`, `Air Balloon`, `White/Power Herb`, `Assault Vest`, `Choice`/`Life Orb`, `Custap + Sturdy` | `Bright Powder`, `Lax Incense`, `Quick Claw`, `King's Rock` flinch cheese |
| **Enemy Moves** | `2.8–3.2` coverage types/mon, pivots, hazards, priority, weather/terrain/TR, `Defiant`/`Unaware`/`Clear Smog` anti-cheese | OHKO moves (`Sheer Cold`/`Fissure`/`Horn Drill`), `Double Team`/`Minimize`, `Swagger` confusion RNG |
| **AI & Information** | Boundless AI policy (difficulty-gated knowledge, hazard-aware switching) + visible `Battle Scan`; Doubles ally-synergy combos | Input-reading AI that peeks at the player's chosen action after selection |
| **Boss Scaling** | Escalate via **team size, BST/evolution stage, synergy tightness, survival items, and IVs** across Easy → Normal → Challenge | Random Box Legendaries (`Ho-Oh`, `Magearna`, `Zeraora`) dropped onto mid-game Gym Leaders |
| **Player Tools** | Curated encounters (`10–15`/loc), Tier 1–2 tactical TMs before the milestone that tests them, affordable tutors, accessible Egg Moves | Locking core counterplay (`Protect`, `Taunt`, `Roar`, `U-turn`) behind BP/Shard grind or Postgame |

---

## 4. Exact Easy / Normal / Challenge Difficulty Knobs for Pokémon Unwritten base

Using the 7 levers above, every milestone & split in our Unwritten base scales along **five clean, measurable knobs** (no unfair hacks or asymmetric bans):

| Knob | **Easy Mode** *(Classic Rules)* | **Normal Mode** *(Legacy + Drayano + Cascade Core)* | **Challenge Mode** *(Run & Bun / RR-Normal Chess)* |
|---|---|---|---|
| **Level Caps** | **OFF** | **ON** (Shared Edge EXP Cap: `13→62` Unova, `66→80→87→90→95` Johto/Red; major boss Aces sit `+1` above cap) | **ON** (Same shared Edge EXP Cap as Normal: `13→62` Unova, `66→80→87→90→95` Johto/Red so native `+1..+4` bonus levels stay active above you — `+1..+4` on boss Aces, up to Lv `99` Red) |
| **Battle Style** | Shift / Set (player choice) | **Forced Set** (Set/Shift hidden in Options) | **Forced Set** (Set/Shift hidden in Options) |
| **Trainer Bag Items** | **Allowed** | **Disabled** (Native `noItemFlag`) | **Disabled** (Native `noItemFlag`) |
| **Milestone Rosters** | Shares Normal Mode rosters (`3 → 5 → 6` Unova, `6` Johto) at native Easy zone offsets (`-1..-5` Lv) | `3 → 5 → 6` mons Unova (`tr_153..160`, `38..41`, `341`); `6` mons Johto | Dedicated harder Challenge rosters: 18 Unova boss pairs (`tr_764..781`) + 19 inline Challenge boss rosters (`tr_931..949` covering Unova climax/postgame & Johto) + `TR3D` + native `+1..+4` zone offsets |
| **Survival/Tactical Items** | Shares Normal Mode items; softened by Easy levels, Shift mode, Bag items, and light `TR3D` spreads | `~63%` (Ace/Lead tactical items, Megas incl. Burgh Mega Scizor, & select Resist Berries) | `~90–100%` (Full Sash, Resist Berries, Lum, Eviolite, Leftovers, LO, Megas) |
| **Enemy Coverage & IVs/EVs (`TR3D`)** | Light organic `1–20` IVs & `0–240` EVs, Neutral Natures (Pinnacle Aces carry signature Nature) | `2.8` attack types/mon, organic `4–30` IVs & `0–468` EVs (Pinnacle Ace-only `31 IV / 508 EV`), clear single gimmick | `3.0–3.2` attack types/mon, `20–31` IVs (`31 IV / 508 EV` Split 7+) + optimal Natures, anti-cheese slots (`Defiant`/`Lum`/`Priority`/`Pivots`), selective Doubles/Trick Room/Weather layers |
| **Route Trainers** | Shared route IDs (`1.6–3.0` avg mons by split, `0%→19%` held items) scaled via Easy zone levels & `TR3D` Tier 0 | Shared route IDs (`1.6–3.0` avg mons by split, `0%→19%` held items) scaled via Normal zone levels & `TR3D` Tier 1 | Route IDs + 60 curated Challenge route sets (`tr_871..930`, `1.6–3.0` avg mons by split) scaled via Challenge zone levels (`+1..+4`) & `TR3D` Tier 2 |

---

## 5. Mega Evolutions, G-Max-as-Mega, Z-Moves & Regional Forms (`research/scripts/analyze_forms_and_megas.py`)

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
| **Boundless Black 2** (Base) | 57 | **Lv 27** (Burgh, Gym 3 — `Mega Scizor`!) | `2%` | **`74%`** | `1` |

### B. Boundless Black 2's Built-In Form Sandbox (Already In-Engine!)
The [Boundless reference](https://magickappy.github.io/boundless-black-2/docs/) lists these forms.
- **`98` Mega & Primal Forms** — including **37 Legends Z-A / Gen 6–9 custom Megas** (`Mega Excadrill` [`Piercing Drill`], `Mega Eelektross` [`Eelevate`], `Mega Chandelure`, `Mega Emboar`, `Mega Scolipede`, `Mega Scrafty`, `Mega Dragalge`, `Mega Drampa`, `Mega Starmie` [`Huge Power`], `Mega Froslass` [`Snow Warning`], `Mega Malamar` [`Contrary`], `Mega Meganium` [`Mega Sol`], `Mega Feraligatr` [`Dragonize`], `Mega Dragonite`, `Mega Clefable` [`Magic Bounce`], `Mega Raichu X/Y`, `Mega Chesnaught/Delphox/Greninja`, etc.).
- **`31` Gigantamax-as-Mega Forms** — converting Dynamax's broken 3-turn 2× HP mechanic into permanent, balanced `+100 BST` Mega Evolutions with bespoke abilities (`G-Max Blastoise` [`Drizzle`], `G-Max Venusaur` [`Canopy`], `G-Max Orbeetle` [`Psychic Surge`], `G-Max Hatterene` [`Misty Surge`], `G-Max Sandaconda` [`Quicksand`], `G-Max Coalossal` [`Boiler`], `G-Max Toxtricity` [`Stun Shock`], `G-Max Garbodor` [`Toxic Chain`], `G-Max Corviknight` [`Stamina`], `G-Max Grimmsnarl` [`Fur Coat`], `G-Max Alcremie` [`Regenerator`], `G-Max Kingler` [`Tough Claws`], `G-Max Lapras` [`Liquid Voice`], `G-Max Duraludon` [`Dragon's Maw`], `G-Max Pikachu` [`Electric Surge`]).
- **`58` Regional Forms** (`18` Alolan, `20` Galarian, `16` Hisuian, `4` Paldean).

### C. Design Rules for Megas, G-Max-as-Mega & Regional Forms in the Unwritten base
1. **Iconic Mega Exam at Burgh (`tr_154` / `tr_766`) → Symmetric Mega Play from Badge 3 Onward:**
   - **Locked Design Invariant:** **Burgh (`tr_154` Normal/Easy & `tr_766` Challenge) ALWAYS fields his signature `Mega Scizor` (`Scizor @ Scizorite`)** as Castelia City's iconic Mid-Early Mega Exam — directly honoring Boundless Black 2's flagship "defeat Burgh → earn `Scizorite` + Mega Ring" payoff!
   - **Teach → Equip → Test Support Around Mega Scizor:** Rather than weakening Burgh's identity, Unwritten base builds a complete 6-line counterplay curriculum before Castelia Gym (`Growlithe` + Castelia Sewers `Fire Stone`, `Fletchinder`, `Golbat`, `Boldore`/`Drilbur` Rapid Spin, Poison/Fire Neutralizing Gas `Koffing`, plus Castelia `Heavy-Duty Boots`, Sewers `Safety Goggles`, and Castelia Gym Harlequin Anders's `Scyther` priority preview) alongside a detailed Gym Guide briefing (`a/0/0/3` bank `35:6`).
   - **Symmetric Mega Escalation (Badge 4+):** Right after earning the Mega Ring & `Scizorite` from Burgh, **Elesa (Gym 4, `Mega Eelektross`, 620 BST)** kicks off full symmetric Mega vs. Mega battles through Clay (`Mega Excadrill`), Skyla (`Mega Altaria`), Drayden (`Mega Drampa`), Marlon (`Mega Starmie`), the Elite Four, Champion Iris (`Mega Salamence`), and Johto!
2. **Canonical "Defeat Boss → Earn Their Mega Stone" Loop & Unblocked Progression (`Law 8a` / `Law 8b`):**
   - Unwritten base enforces 100% Mega-Boss → Mega-Stone reward parity (`Burgh → Scizorite`, `Valerie → Mawilite`, `Elesa → Eelektrossite`, `Clay → Excadrite`, `Skyla → Altarianite`, `Drayden → Drampanite`, `Marlon → Starminite`, `Colress → Metagrossite`, `Hugh → Scraftinite`, `Ghetsis → Malamarite`), removes PWT BP locks on Mega Stones via exploration and story progression, and ensures every story-accessible Mega Stone (`45/45` across Splits 0–8) has its evolutionary line obtainable at or before that split while distributing early underdog Mega/G-Max stones across Splits 3–5.
3. **Ace Closer by Default (`~75%`), Field-Setter Lead Strategically (`~15–20%`):**
   - Place Megas in the **Ace slot** for dramatic boss climaxes (`Mega Eelektross`, `Mega Excadrill`, `Mega Altaria`, `Mega Drampa`, `Mega Starmie`, `Mega Chandelure`).
   - Place Megas in the **Lead slot** strictly when the Mega sets the fight's core field/weather/terrain (`Mega Charizard Y` Drought, `Mega Abomasnow` / `Mega Froslass` Snow Warning, `G-Max Blastoise` Drizzle, `G-Max Orbeetle` Psychic Surge, `G-Max Sandaconda` Quicksand, `G-Max Pikachu` / `Mega Raichu X` Electric Surge).
4. **Use G-Max-as-Mega & Regional Forms to Spotlight Underdogs and Plug Type Holes:**
   - Follow `Radical Red` & `Inclement Emerald`: give mid/weak species (`Butterfree`, `Kingler`, `Garbodor`, `Orbeetle`, `Sandaconda`, `Coalossal`, `Centiskorch`, `Alcremie`, `Copperajah`) their G-Max-as-Mega stones early enough in the story to matter!
   - Place **Regional Forms** (`Alolan`, `Galarian`, `Hisuian`, `Paldean`) both in ecologically fitting routes (e.g., `Galarian Weezing` in Virbank Complex, `Hisuian Zoroark` in Strange House, `Alolan Sandshrew/Vulpix` in Giant Chasm/Ice Path) and as thematic Gym hole-pluggers (`Alolan Muk`, `Alolan Marowak`, `Galarian Slowking`, `Hisuian Goodra`, `Hisuian Avalugg`).
5. **Avoid Z-Move One-Shot Spam:** Keep our Unwritten base centered on **Mega + G-Max-as-Mega + Regional Forms** (like `X&Y Legacy`, `Inclement Emerald`, and `Run & Bun`) rather than Radical Red Hardcore's 39 Z-Move bosses, keeping damage ranges readable and fair.

