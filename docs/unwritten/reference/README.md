# Boundless Black 2 Vol. II — Player Reference Hub

**Since when is Drilbur that fast?** In Driftveil Gym, Worker Pasqual’s Baltoy whips up a sandstorm. Suddenly his Drilbur has twice the Speed. When Clay sends out Hippowdon and the sand starts blowing again, you’ve got a decision to make. Clear the weather with Rain Dance, save Aqua Jet for Excadrill or predict a switch to Seismitoad and go for Giga Drain? [Explore other ways to beat each Leader](MILESTONES_AND_BOSSES.md).

**Vol. II** (`build/release/boundless-black-2-v1.1.0-vol1.xdelta`) builds on **Vol. I**, including its optional Nuzlocke rules. Across 16 badges, look for hints in the teams you face, check [shops and field rewards](ITEMS_AND_MARTS.md) and build a plan around your favorite catches. On Normal and Challenge, the level cap rises from 62 at Iris to 95 at Red. Five Johto Gyms scale with your badges so you can choose their order. Easy leaves you free to level up without a cap.

On New 3DS, [Unwritten](../README.md) places this story in a 24-badge trilogy that begins with the events of Pokémon Black.

> **Starting a New Save (Required):** Always start a **fresh save file** for Vol. II. Gen 5 saves store each caught Pokémon's ability ID directly, so loading a pre-Vol. II save leaves older party Pokémon with outdated abilities and movesets.

## Difficulty Modes & Built-In QoL
Choose your difficulty when starting a **New Game** (locked to that save; Memory Link is always active on all volumes):

| Mode | Level Caps | Battle Rules | Enemy Scaling |
|---|---|---|---|
| **Easy (Classic Rules)** | **OFF** | Shift/Set + Bag items **ON** | `-1..-5` levels, light organic IVs (`1–20`) & EVs (`0–240`) |
| **Normal** | **ON** (Shared Edge EXP Cap) | **Forced Set**, **No Bag Items** in Trainer battles | Major boss Aces sit `+1` above cap, balanced IV/EV spreads, smart AI |
| **Challenge** | **ON** (Same Edge EXP Cap as Normal) | **Forced Set**, **No Bag Items** in Trainer battles | `+1..+4` bonus levels active above cap (`+1..+4` on boss Aces, up to Lv 99 Red), 18 bespoke Unova boss pairs + 19 inline Challenge boss rosters (`tr_931..949`) + 60 Challenge route sets (`tr_871..930`), competitive spreads & full move-knowledge AI |

Detailed mode rules, Edge EXP vs. soft/hard caps & prep checklist: **[LEVEL_CAPS_AND_PREP.md](LEVEL_CAPS_AND_PREP.md)** · at-cap expectations: [AT_CAP_TEAM_STRENGTH.md](AT_CAP_TEAM_STRENGTH.md) · Battle AI FAQ: [BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md).

- **Save-Tied Difficulty:** Difficulty is set on New Game and tied to the save file—changing difficulty requires starting a New Game, and starting a New Game without saving never alters an existing saved game's difficulty.
- **Built-In QoL Controls:** Hold **L/R** in battle for **Battle Scan**, and press **SELECT** in the overworld for **Portable PC / Change Season / Auto Run**.

## Progression, Level Caps & Field Unlocks

| Stage | Shared Player Cap | Normal Ace | Challenge Ace | Key Unlocks & Notes |
|---|---:|---:|---:|---|
| **Unova Gyms 1–8** | `13 → 52` | `14 → 53` | `14 → 56` | **Cut** (Split 1), **Strength** (Split 3), **Surf & Fly** (Split 5, Route 6), **Waterfall** (Split 8, Victory Road); Castelia/Driftveil Mints, Power Items, EV Berries, Vitamins & Rare Candy |
| **Giant Chasm Climax** | `57` | `58` | `62` | Colress & Ghetsis (`Ace Lv 58` Normal / `Lv 62` Challenge) |
| **Unova League** | `62` | `63` | `66` | Elite Four (`Ace 61 / 64`), Champion Iris (`Ace 63 / 66`) & Tier 5 League Mart (unlimited Evo Stones, `₽1,200 Ether`, `₽1,200 Rare Candy`) |
| **Unova Postgame & Johto Act I** | `66 → 70` | `67 → 71` | `71 → 75` | **Super Rod** from Looker in Nuvema Town (`Lv 50–58` Unova fishing revisits); Chuck (`67`), Jasmine (`69`), Morty (`71`) |
| **Johto Act II (Open Order) & Black Tower** | `72 → 80` | `73 → 81` | `77 → 85` | Tackle **Falkner, Bugsy, Pryce, Whitney & Clair** in any order—Gyms, Route 44 & Silver #2 scale dynamically to your Johto Badge count (`72→80`, preserving `+1` Ace bonus). Optional **Black Tower Areas 4–10 (`Lv 67–80`) & Benga (`80`)** clamp cleanly to your live Johto cap, while Crasher Wake awaits on Route 18 at fixed `Lv 70–72`. |
| **Johto Act III & Victory Road** | `87` | `88` | `92` | Kimono Girls, Bell Tower, AZ, Act III legendaries (`Lv 87`), and Johto Victory Road (`Silver #3 Ace 88 / 92`) |
| **Indigo Plateau** | `90` | `91` | `95` | Unlocks after defeating Silver #3 at the Victory Road exit; Johto E4 (`Ace 89–90 / 93–94`) & Champion Lance (`Ace 91 / 95`) |
| **Mt. Silver & Post-Red** | `95 → 100` | `96` | `100` | Trainer Red (`Ace 96` Normal / `100` Challenge vs Cap `95`); beating Red lifts the cap to `100` |

## What's Inside Pokémon Unwritten (Base Balance & Data)
- **Pokémon & Evolutions:** **1080** rebalanced species and forms (**208** audited base retypes, **15** outlier trims, smoothed catch rates including `Beldum` `3 → 45`, **49** evolution adjustments, and **1,308** curated Mega & Regional Pokédex entries in `a/0/0/2`).
- **Moves, Learnsets & TMs:** **301** updated moves (including **Pokémon Champions 2026** changes, raised staple accuracy floors, and `5–10 PP` tactical setup/stall limits), **920** custom learnsets, **435** TM01–TM95 upgrades (648 grants), **200** TM96–TM199 upgrades (434 grants), and **171** retyped egg-move lines.
- **Wild Encounters & Grottos:** All **219** locations curated across 4 seasons with **100% Pokédex obtainability** (including all 27 wild Starters, 55 regional forms, distinct Surfing/Fishing/Dark Grass/Phenomenon pools, zero 1%-only grinds, synced Unova Pokédex Habitat & Area Maps, and 20 upgraded Hidden Grottos).
- **Trainers & Battle Facilities:** All **1,139** active trainers rebuilt—**140** Unova & Johto boss milestones, **991** brisk route trainers (`2.59` avg Pokémon), **+20% boosted prize-money payouts** to match the modernized economy, **62** boss counterplay plans, **34** in-game Gym Guide/Cameo/League briefings, and **7,136** Battle Subway & PWT sets cleared of evasion/OHKO/flinch RNG cheese.
- **Marts, Items & Trades:** **33** decluttered PokéMarts (**140** affordable Story TMs `<= ₽10,000`, `₽1,000` Heart Scale, `₽5,000` Ability Capsule, `₽1,200` League Ether, `₽1,200` Rare Candy, 50%-off Poké Balls, `₽10` Repels), **148** upgraded field items, and **35** upgraded in-game trades.

## Detailed Player Guides
- **[Interactive Official Strategy Guide, National Pokédex & Client-Side Patcher (unwritten.pokebw.dev)](https://unwritten.pokebw.dev/)** — Unified Svelte 5 + Vite offline PWA with lossless WebP 3D maps/sprites, genuine in-game B2ST pixel-art animations, lazy chapter chunks, National Pokédex, Trainer Profile LiveSync suite & client-side 3DS CIA / NDS ROM VCDIFF patcher
- **[Features page (`/features`)](https://unwritten.pokebw.dev/features)** — Player-facing catalog comparing Base Boundless Black 2 `v1.1.0`, Vol. I, Pokémon Unwritten, and New 3DS presentation (widescreen, 60 FPS, stereo 3D, CIA)
- [POKEMON_CHANGES.md](POKEMON_CHANGES.md) — Retypes, outlier trims, smoothed evolutions, and all 1080 species/forms
- [MOVE_AND_LEARNSET_CHANGES.md](MOVE_AND_LEARNSET_CHANGES.md) — All 301 move changes, 920 learnsets, TM01–TM199 & 171 retyped egg-move lines
- [WILD_ENCOUNTERS.md](WILD_ENCOUNTERS.md) — All 219 locations with exact rates, seasonal ecology, and distinct phenomenon pools
- [ITEMS_AND_MARTS.md](ITEMS_AND_MARTS.md) — All 33 PokéMarts, item prices, and 148 field item upgrades
- [MILESTONES_AND_BOSSES.md](MILESTONES_AND_BOSSES.md) — Difficulty scaling, 34 in-game briefings, 62 counterplay plans, and all 140 boss rosters
- [LEVEL_CAPS_AND_PREP.md](LEVEL_CAPS_AND_PREP.md) — Edge EXP cap ladder, Easy/Normal/Challenge rules, and prep-window checklist
- [AT_CAP_TEAM_STRENGTH.md](AT_CAP_TEAM_STRENGTH.md) — Cap vs boss ace expectations
- [BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md) — What the battle AI knows by difficulty mode, speed forecasts, and switching rules
- [DIFFICULTY_ANATOMY.md](DIFFICULTY_ANATOMY.md) — Quantitative difficulty breakdown, Easy/Normal/Challenge knobs, and Mega/regional pacing
- [TEAM_DESIGN_CASE_STUDIES.md](TEAM_DESIGN_CASE_STUDIES.md) — Boss synergy patterns, character arcs, Johto curve, and wild BST ceilings
- [BALANCE_AUDIT.md](BALANCE_AUDIT.md) — 25 balance checks across the 23 Doctrine Laws, opening trials, and reproducible checks
- [ITEM_OBTAINABILITY.md](ITEM_OBTAINABILITY.md) — Law 12a player item obtainability audit
- [DESIGN_DECISION_LOG.md](DESIGN_DECISION_LOG.md) — Cross-hack adopted, rejected, and deferred design decisions

*Looking for developer internals, NARC tables, or automated 23-Law doctrine gates? See [DESIGN_PHILOSOPHY.md](DESIGN_PHILOSOPHY.md) and [FEATURE_CATALOG.md](../../nds/FEATURE_CATALOG.md).*
