# Boundless Black 2 Redux — Player Reference Hub

**Layer 2 — Boundless Black 2 Redux** (`output/boundless-black2-redux.xdelta`) is a full-sandbox balance and progression overhaul that stacks cleanly onto **Layer 1 Base Enhanced** (which already includes the built-in opt-in Nuzlocke Challenge at New Game).

> **Starting a New Save (Required for Redux):** Always start a **fresh save file** for Redux. Gen 5 saves store each caught Pokémon's ability ID directly, so loading a pre-Redux save leaves older party Pokémon with outdated abilities and movesets.

## Difficulty Modes & Built-In QoL
Switch difficulty anytime under **`Unova Link → Key System → Difficulty`**:

| Mode | Level Caps | Battle Rules | Enemy Scaling |
|---|---|---|---|
| **Easy (Classic Rules)** | **OFF** | Shift/Set + Bag items **ON** | `-1..-5` levels, light organic IVs (`1–20`) & EVs (`0–240`) |
| **Normal** | **ON** (Edge EXP) | **Forced Set**, **No Bag Items** in Trainer battles | Ace matches cap, balanced IV/EV spreads, smart AI |
| **Challenge** | **ON** (Edge EXP) | **Forced Set**, **No Bag Items** in Trainer battles | `+1..+4` levels, 18 bespoke Unova Gym/E4/Champion rosters, full competitive spreads & full move-knowledge AI |

Player-facing mode prose (Easy/Normal/Challenge + EXP-at-cap peers): **[DIFFICULTY_MODE_COPY.md](DIFFICULTY_MODE_COPY.md)** · soft vs hard EXP: [CAP_EXP_SOFT_VS_HARD.md](CAP_EXP_SOFT_VS_HARD.md). AI FAQ: [BATTLE_AI_PLAYER_FAQ.md](../legacy_research/BATTLE_AI_PLAYER_FAQ.md) · fair-fight note: [FAIR_FIGHTS_PLAYER_NOTE.md](../legacy_research/FAIR_FIGHTS_PLAYER_NOTE.md). How dossiers should show AI: [BOSS_DOSSIER_AI_NOTES.md](../legacy_research/BOSS_DOSSIER_AI_NOTES.md).

- **Mid-Run Switching:** Stepping up from Easy safely pauses EXP on over-capped Pokémon until your next badge; stepping down to Easy immediately lifts caps and unlocks Shift/Bag.
- **Built-In QoL Controls:** Press **L/R** on the Summary screen to inspect IVs/EVs, hold **L/R** in battle for **Battle Scan**, and press **SELECT** in the overworld for **Portable PC / Change Season / Auto Run**. IV/EV viewer by mode: [STAT_VIEWER_BY_MODE.md](STAT_VIEWER_BY_MODE.md).

## Progression, Level Caps & Field Unlocks

| Stage | Normal Cap | Challenge Cap | Key Unlocks & Notes |
|---|---:|---:|---|
| **Unova Gyms 1–8** | `13 → 52` | `14 → 56` | **Cut** (Split 1), **Strength** (Split 3), **Surf & Fly** (Split 5, Route 6), **Waterfall** (Split 8, Victory Road) |
| **Giant Chasm Climax** | `57` | `61` | Colress & Ghetsis (`Lv 57` Normal) |
| **Unova League** | `62` | `66` | Elite Four, Champion Iris & Tier 5 League Mart (unlimited Evo Stones, `₽1,200 Ether`, `₽2,400 Rare Candy`) |
| **Unova Postgame & Johto Act I** | `66 → 70` | `70 → 74` | **Super Rod** from Looker in Nuvema Town (`Lv 50–58` Unova fishing revisits); Chuck (`66`), Jasmine (`68`), Morty (`70`) |
| **Johto Act II (Open Order) & Black Tower** | `72 → 80` | `76 → 84` | Tackle **Falkner, Bugsy, Pryce, Whitney & Clair** in any order—Gyms, Route 44 & Silver #2 scale dynamically to your Johto Badge count (`72→80`). Optional **Black Tower Areas 4–10 (`Lv 67–80`) & Benga (`80`)** clamp cleanly to your live Johto cap, while Crasher Wake awaits on Route 18 at fixed `Lv 70–72`. |
| **Johto Act III & Victory Road** | `87` | `91` | Kimono Girls, Bell Tower, AZ, Act III legendaries (`Lv 87`), and Johto Victory Road |
| **Indigo Plateau** | `90` | `94` | Unlocks after defeating Silver #3 at the Victory Road exit; Johto E4 (`87–89`) & Champion Lance (`90`) |
| **Mt. Silver & Post-Red** | `95 → 100` | `99 → 100` | Trainer Red (`95` Normal / `99` Challenge); beating Red lifts the cap to `100` |

## What's Inside Redux
- **Pokémon & Evolutions:** **1073** rebalanced species and forms (**201** audited base retypes, **14** outlier trims, smoothed catch rates including `Beldum` `3 → 45`, **32** earlier late-game evolutions, and **1,308** curated Mega & Regional Pokédex entries in `a/0/0/2`).
- **Moves, Learnsets & TMs:** **301** updated moves (including **Pokémon Champions 2026** changes, raised staple accuracy floors, and `5–10 PP` tactical setup/stall limits), **883** custom learnsets, **429** TM01–TM95 upgrades (600 grants), **187** TM96–TM199 upgrades (403 grants), and **164** retyped egg-move lines.
- **Wild Encounters & Grottos:** All **219** locations curated across 4 seasons with **100% Pokédex obtainability** (including all 27 wild Starters, 55 regional forms, distinct Surfing/Fishing/Dark Grass/Phenomenon pools, zero 1%-only grinds, synced Unova Pokédex Habitat & Area Maps, and 20 upgraded Hidden Grottos).
- **Trainers & Battle Facilities:** All **1,139** active trainers rebuilt—**138** Unova & Johto boss milestones, **993** brisk route trainers (`2.55` avg Pokémon), **+20% boosted prize-money payouts** to match the modernized economy, **62** boss counterplay plans, **34** in-game Gym Guide/Cameo/League briefings, and **7,136** Battle Subway & PWT sets cleared of evasion/OHKO/flinch RNG cheese.
- **Marts, Items & Trades:** **25** decluttered PokéMarts (**139** affordable Story TMs `<= ₽10,000`, `₽1,000` Heart Scale, `₽5,000` Ability Capsule, `₽1,200` League Ether, `₽2,400` Rare Candy, 50%-off Poké Balls, `₽10` Repels), **133** upgraded field items, and **35** upgraded in-game trades.

## Detailed Player Guides
- **[Interactive Official Strategy Guide, National Pokédex & Client-Side Patcher (boundless.pokebw.dev)](https://boundless.pokebw.dev/)** — Unified Svelte 5 + Vite offline PWA with lossless WebP 3D maps/sprites, genuine in-game B2ST pixel-art animations, lazy chapter chunks, National Pokédex, Trainer Profile LiveSync suite & client-side 3DS CIA / NDS ROM VCDIFF patcher
- **[Features page (`#vol-features`)](https://boundless.pokebw.dev/#vol-features)** — Player-facing catalog: Enhanced, Redux-specific, and New 3DS presentation (widescreen, 60 FPS, stereo 3D, CIA)
- [POKEMON_CHANGES.md](POKEMON_CHANGES.md) — Retypes, outlier trims, smoothed evolutions, and all 1073 species/forms
- [MOVE_AND_LEARNSET_CHANGES.md](MOVE_AND_LEARNSET_CHANGES.md) — All 301 move changes, 883 learnsets, TM01–TM199 & 164 retyped egg-move lines
- [WILD_ENCOUNTERS.md](WILD_ENCOUNTERS.md) — All 219 locations with exact rates, seasonal ecology, and distinct phenomenon pools
- [ITEMS_AND_MARTS.md](ITEMS_AND_MARTS.md) — All 25 PokéMarts, item prices, and 133 field item upgrades
- [MILESTONES_AND_BOSSES.md](MILESTONES_AND_BOSSES.md) — Difficulty scaling, 34 in-game briefings, 62 counterplay plans, and all 138 boss rosters
- [LEVEL_CAPS_AND_PREP.md](LEVEL_CAPS_AND_PREP.md) — Edge EXP cap ladder, Easy/Normal/Challenge rules, and prep-window checklist
- [DIFFICULTY_MODE_COPY.md](DIFFICULTY_MODE_COPY.md) — Draft player-facing Easy/Normal/Challenge wording (Legacy-style vs RR)
- [CAP_EXP_SOFT_VS_HARD.md](CAP_EXP_SOFT_VS_HARD.md) — Edge vs RR soft vs Run & Bun hard EXP
- [AT_CAP_TEAM_STRENGTH.md](AT_CAP_TEAM_STRENGTH.md) — Cap vs boss ace expectations
- [CAP_UX_PROPOSALS.md](CAP_UX_PROPOSALS.md) — Visible cap / candy-to-cap / toggle-safety proposals (**not shipped**)
- [STAT_VIEWER_BY_MODE.md](STAT_VIEWER_BY_MODE.md) — Summary IV/EV + Battle Scan by mode
- [GYM_GUIDE_TIPS_PROPOSAL.md](GYM_GUIDE_TIPS_PROPOSAL.md) — De-spoiler Gym Guide template
- Battle AI FAQ (player): [BATTLE_AI_PLAYER_FAQ.md](../legacy_research/BATTLE_AI_PLAYER_FAQ.md)
- Boss dossier AI notes: [BOSS_DOSSIER_AI_NOTES.md](../legacy_research/BOSS_DOSSIER_AI_NOTES.md)
- Fair fights note: [FAIR_FIGHTS_PLAYER_NOTE.md](../legacy_research/FAIR_FIGHTS_PLAYER_NOTE.md)

*Looking for developer internals, NARC tables, or automated 13-Law doctrine gates? See [REDUX_PHILOSOPHY.md](../REDUX_PHILOSOPHY.md) and [FEATURE_CATALOG.md](../FEATURE_CATALOG.md).*
