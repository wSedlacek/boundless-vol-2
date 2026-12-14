# Feature & Upstream Source Catalog

This catalog documents every feature, upstream source, patch layer, explicit exclusion, and research reference for **Boundless Black 2 Enhanced**.

---

## 1. Three-Layer Modular Patch Architecture

All distributable output patches are structured into **three cleanly isolated layers** so players can choose their exact experience and the base ROM preserves maximum ARM9 / Main RAM headroom:

```text
Clean Pokémon Black 2 (USA, Europe)
  └── Boundless Black 2 v1.1.0 (base hack)
        └── [Layer 1] Base Enhanced Patch  (all core engine, QoL, OST, moves & visual features)
              ├── [Layer 2a — Optional] Redux Patch     (curated balance, encounters, trainers & difficulty modes)
              └── [Layer 2b — Optional] Nuzlocke Patch  (isolated Nuzlocke Challenge mode to save Base RAM/ROM space)
```

| Layer | Patch Target | Purpose | Status |
|---|---|---|---|
| **Layer 1: Base Enhanced** | Clean BB2 `v1.1.0` | All rock-solid engine, QoL, visual, audio, AI, and move-engine features without altering vanilla progression balance or burning RAM on Nuzlocke | **Complete & Verified** (`make all`) |
| **Layer 2a: Optional Redux** | Layer 1 Base | Cascade-White-2-scale full-sandbox overhaul: **301** moves (incl. 100% Champions 2026, 100%-accuracy anti-RNG wave, consensus move retypes, Law 8u `>=90%` damaging signature accuracy floor & tactical PP trims), **1,068** species/forms (**170** 3-pillar audited base retypes / `187` total w/ forms, **13** surgical outlier trims, **Law 8w** 0 dead-ability pairs across `358` FE species, **Law 8x** 0 broken kits across `570` non-gimmick FE National Dex species, all 27 starters, 389 pre-evos, 24 regional pre-evos, 102 alt/mid-battle forms, 46 Legendaries/Mythicals), **868** bio/anatomy-audited custom learnsets (0 protected/priority trims, **Law 8u** `139` governed signature moves with 0 leaks & `<= Lv 52/65` owner timing, **Law 8v** `154` governed signature abilities with 0 leaks across personal/Mega/trainers, `102/102` stone/item/regional-item evos accelerated with `0` literal slower shared moves incl. Lv 0/1 & `>=8` moves >Lv1, `319/340` base / `338/359` total incl. regional forms — `100%` of non-cocoon lines rewarding delayed evolution), **430** TM01–TM95 compatibility upgrades (`599` grants) + **182** TML1 TM96–TM199 upgrades (`396` grants in `a/0/2/5[1687]`), **28** smoothed evolutions, **23** PokéMarts (**`138`** Split 0–8 Mart TMs `<= ₽10,000` incl. `51/95` TM01–TM95, `₽100 Heart Scale`, `₽10,000 Ability Capsule`, `₽200` Color Shards & unlimited Split 8+ Evo Stones/Items), **32** `a/0/2/4` price updates (all Poké Balls 50% off from `₽100` base, all Repels `₽10` & Infinite Repel cheat removed in `a/0/5/6[1286]`, 4 Weather TMs `₽10,000`, 3 Mart 86 Gen 9 evo items fixed `₽0→₽3,000`), **133** overworld/hidden/Johto items (incl. `13` scarce early/mid Evo Stone/Item exploration rewards), **20/20** zero-grind Hidden Grottos (`a/2/7/3`) with 100% direct wild availability, all **219/219** encounter tables (`881` active seasonal pools / `629` active zone-method pairs, `100%` obtainability `421/421` families + `57/57` regional forms + `27/27` 4-season wild starters paced `0` Splits 0–3 / `1/split` Splits 4–8, Law 8n Ecological Integrity across all 4 seasons, Law 8o `438/438` 100% pre-evo wild-or-trainer Pokédex visibility, Law 8p `<= Lv 58` wild level lore cap, `>=5%` encounter floor, `29/29` 4-season tables restored, `76/76` Rippling Surf, `76/76` Rippling Rod, `48/48` Dark Grass & `124/124` Shimmering/Dust Cloud distinct pools, monotonic Spring wild BST curves, `0` identical dungeon floors) + **100% synced Pokédex Habitat List (`a/2/9/6`, 58/58 areas) & Unova Pokédex Area Map (`a/1/7/6`, `133/133` Unova Town-Map tables across `57/57` slots; Johto's `84` zones documented in `WILD_ENCOUNTERS.md`)**, automated evolution stat/type/move/TM consistency (`532` edges incl. packed target forms), all **1,139/1,139** active trainers (`18/18` differentiated Normal vs Challenge pairs with 18/18 escalated effective IVs & `508` effective Challenge EVs, `17/17` Mega-Boss → Mega-Stone reward loops & `9/9` reward scripts synced incl. Normal Burgh Mega Scizor & Ghetsis Mega Malamar, true Olivine-first Johto DAG, `57/57` synced boss Nature/IV/EV overrides in `a/0/9/2[1272..1326]`, Law 11 routes at `2.53` avg mons & `9.2%` items — Unova `2.56`/`8.2%`, Johto `2.42`/`12.4%`, all `64/64` non-Single formats preserved with `>=3` mons & `0x80` AI on Doubles/Triples, `0` duplicate moves or AI/item anti-synergies), **62** granular Law 2 curriculum milestones, and **19** Law 2 Gym Guide & League briefings (`a/0/0/3`) | **Complete & ROM-Wide Certified** (`output/boundless-black2-redux*.xdelta`) |
| **Layer 2b: Optional Nuzlocke** | Layer 1 Base *(to combine with Redux, apply `Base → Nuzlocke → boundless-black2-redux-on-nuzlocke.xdelta`, or single-step `boundless-black2-redux-with-nuzlocke.xdelta`)* | Isolated Nuzlocke Challenge ruleset (from Collection r27's Nuzlocke hooks), kept out of Base to reclaim `AL[6]` Main RAM | **Complete & Verified** (`output/boundless-black2-nuzlocke.xdelta`, `9.7 KB`) |

---

## 2. Layer 1 — Base Feature & Source Matrix

### Currently Integrated
| Feature Suite | Upstream Source | Tracking | What We Take | What We Exclude |
|---|---|---|---|---|
| **Boundless Black 2 Base (`v1.1.0`)** | [`magickappy/boundless-black-2`](https://github.com/magickappy/boundless-black-2) ([download](https://magickappy.github.io/boundless-black-2/download/)) | Vendored `.xdelta` + automated GitHub HEAD/blob check (`update_patches.py`) | Full Gens 1–9 Pokédex + Megas, Johto second region, DexNav, Following Pokémon, Global EXP Share, Fairy type, modern mechanics | — |
| **Boundless Extra Collection (`r27`)** | [`mymicrowaveisdry-web/boundless-black2-patch-collection`](https://github.com/mymicrowaveisdry-web/boundless-black2-patch-collection) | Git submodule (`patches/upstream/bb2-patch-collection`) | Instant text/HP/EXP bars, 2x/3x/5x battle speed, Shiny Sparkle, DexNav Touch/ORAS/Cap/Hunt, Battle Info (type icons, effectiveness, catch odds), HM Move Relearner, Shiny Escape | `modern-moves` Showdown stopgap (replaced by Definitive Moves); **Nuzlocke** (queued for Layer 2b isolation); **Options Level Cap row** (queued to be governed by Difficulty Mode) |
| **Definitive Edition — Moves Only (`v1.1.0.6`)** | [`rep0mancer/boundless-black-2-graf-keks-definitive-edition`](https://github.com/rep0mancer/boundless-black-2-graf-keks-definitive-edition) | Git submodule (`patches/upstream/bb2-definitive-edition`) | 142 added moves + battle handlers (`OV 167`, `AL[4]`, `AL[5]`, relocated `AL[9]`), move animations (`a/0/6/5[844]`), 1,193 level-up learnsets, 729 egg-move lists, TM120–TM125 | 3D backdrops & Options toggle (`OV 140`/`OV 168`), in-game EV/IV editor (`OV 165`/`OV 287`), Pokémon Center Trainer Stylist (`OV 12`/`OV 36`/`a/1/2/6`), Overworld Catching |
| **Complete OST Patch (`V24+`, `465daa8c`)** | [`teezgo/Boundless-Black-2-OST-Patch-Trainers-Legendary`](https://github.com/teezgo/Boundless-Black-2-OST-Patch-Trainers-Legendary) | Git submodule (`patches/upstream/bb2-ost-patch`) | Compacted/deduplicated `swan_sound_data.sdat` (`n=6227`), PWT music table (`a/2/4/7`), `AL[4]` tail, `OV 36` track selector | — |
| **Battle Scan** | Cascade White 2 `0.1.82` + [`GabrielGroenendaal/CascadeWhite2CodeInjection`](https://github.com/GabrielGroenendaal/CascadeWhite2CodeInjection) | Vendored `.xdelta` + GitHub code-injection commit check | Hold L/R on Pokémon/Summary in battle to inspect enemy team (`src/payload.c`, `OV 167`, `OV 287`, `a/0/0/2[2]`) | Non-selected Cascade White hacks |
| **3D Animated Battle Backgrounds** | Cascade White 2 `0.1.82` (`A1_Backgrounds.dll`) | Vendored `.xdelta` + `src/payload.c` + `src/zone_bg_table.h` | Unova 3D battle backgrounds through Clay split + `OV 166` Heap `0x52` expansion (`4 KB → 8 KB`) | Late Unova/Johto gracefully fall back to native BB2 backgrounds |
| **Enemy Battle AI Overhaul** | Cascade White 2 `0.1.82` (`A2_AIChanges.cpp`) | Vendored `.xdelta` + `src/ai_overhaul.c` | Smarter damage calc, switch-in logic, Illusion tracking, 9 `OV 170` opcode hooks, remapped `a/1/6/9` scripts | Unmapped CW-custom moves/items/abilities cleanly nulled (`0xFFFF`) |
| **Overworld Encounters (`v1.0.9` ported)** | Community `.bps` (`r/PkmnBoundlessBlack2`) | Vendored `.bps` + `patches/ow_encounters_al{6,7}.bin` | Bump-to-battle roaming wild Pokémon in tall grass, relocated into `AL[7]`/`AL[8]` and chained into Collection's wild-battle hook | Overworld catching (explicitly excluded) |

### Completed Layer 1 Custom Hooks & Layer 2 Optional Patches
| Feature | Source / Reference | Technical Design |
|---|---|---|
| **OST Patch Update** | `bb2-ost-patch` (`67b109ac` → `465daa8c`) | Updated submodule (`n=6227`, packed NTR `484.37 MB`, `19.63 MB` headroom) |
| **3D Battle Background Toggle** | Custom hook in `src/payload.c` | Repurposed Options row 15 (`bit 11`, default `ON`) to `3D BACKDROPS`, gating `c_hook_save_btl_field_status` / `c_hook_set_trainer_local` |
| **`SELECT` Quick Menu (Portable PC, Season & Auto Run)** | Custom hooks in `OV 36 @ 0x02181840` & `ARM9 @ 0x02034F6C` (`src/payload.c`) + `a/0/5/6[1244]` / `a/0/0/3[479]` | Pressing `SELECT` while idle (`Field_CanOpenMenu()` & `partyCount > 0`) launches script `10091` (`Portable PC` → native PC script `10090`, **Change Season** `Auto (DS Clock)` / `Spring` / `Summer` / `Autumn` / `Winter` persisted in EventWork `0x5014` and read by `Hook_Season_GetRTC` at `0x02034F6C`, **Auto Run** `0x500F`, and `Close`) |
| **Edge EXP Level Cap** | Custom hooks in `AL[4] @ 0x022148A0` / `0x02214904` | Caps EXP at `GetExpForLevel(species, form, cap + 1) - 1` instead of zeroing early |
| **Difficulty-Driven Caps, Native No-Items & Consolidated Options** | Custom hooks in `AL[4]`, `AL[6]`, `OV 140`, `OV 167` | **Easy (`0`):** Level Caps OFF, Shift/Set choice, battle items allowed. **Normal (`1`) & Challenge (`2`):** Full-game Edge EXP Level Caps ON (Unova `13→62`, Johto Gyms `66→78`, Johto League `90`, Red `95`, Lv `100` after Red; Layer 1 Base uses `[15..74]` + `[76..95]`), **Forced Set** mode (hides Battle Style row in Options: `13→12` rows), and BW2's native `client->noItemFlag` (`client + 0x1B2`) strictly on human player clients (`client->clientType @ +0x1AF == 0`, leaving AI clients untouched) in Trainer battles (`Hook_Challenge_NoBattleItems` at `OV 167 @ 0x021B17C6`; Wild battles still allow Poké Balls). **All modes:** removed Level Cap & `SPEED LEVEL` rows, combined all 6 speed/UI toggles into one **`INSTANT UI`** toggle, removed `SHINY SPARKLE`, `DEXNAV SHINY` & `SHINY ODDS` and hard-locked all three ON everywhere (`Hook_Collection_GetOptionFlags` @ `AL[6] 0x02232088 -> 0x1700`), and added **`OVERWORLD ENC.`**, **`QUICK MENU`**, **`QUICK SAVE`**, **`UI THEME`**, and **`COLOR THEME`** rows |
| **Quick Field Menu & Quick Save** | Backported from 3DS port (`src/qol_themes.c`, `OV 12`, `OV 35`, `OV 36`, `OV 140`) | **`QUICK MENU`** keeps the field X-Menu open on the touch screen permanently while D-Pad / A / B control movement normally (toggling OFF restores classic press-X behavior); **`QUICK SAVE`** bypasses the slow save animation in `EventSave_Update` (`OV 12 @ 0x0215C54E`) and invokes `GameData_StartSave`/`UpdateSave` directly with instant confirmation |
| **Runtime UI Theme & 8-Color Accent Theme** | Backported from 3DS port (`src/qol_themes.c`, `ARM9`, `OV 36/79/140/142/145/162/186/187/294`) | **`UI THEME`** switches between **Black 2** and **White 2** UI palettes/graphics at runtime across Summary, Save Report, Battle Bag/Party/VS/HP Gauges/Input BG, Field X-Menu, PlaceName banner, Medal Box/Info, Start Menu, Trainer Card, and Intro 3D cutscene without altering SaveData; **`COLOR THEME`** (`Default` / `Blue` / `Pink` / `Red` / `Green` / `Purple` / `Gold` / `Teal` / `Black`, cycled via D-Pad or touch) recolors gender-accent BG & OBJ palettes in integer BGR555 across X-Menu, Bag, C-Gear, Start Menu, and NCLR/CLACT loads |
| **Stability & Engine Backports** | Backported from 3DS port (`src/ai_overhaul.c`, `src/payload.c`, `ARM9`, `OV 36/197/287`) | Fixes Cascade AI `Natural Gift` check (`PML_ItemIsMail → PML_ItemIsBerry`); pixel-measured word-wrapping for long ability & move descriptions in Battle Party Summary (`OV 287`); zeroes `B2DEXEXT` / `B2DEXNAV` & extended RAM on New Game / Save Erase (`ARM9 @ 0x020074A8/4B0`); fixes 6 vanilla BW2 bugs (`GetFieldPokemonActorLUTIndex` unsigned `0xFFFF` clamp, `NetState_End` NULL guard, `FieldPropAnimController_Dynamic_Update` NULL `framePtr` zero-frame guard, `DeleteAllSubMessageWindow` premature clear, `FindScriptActor(SCRIPT_ACTOR_SELF)`, and `MysteryAlbum_LoadIcon` palette pointer) |
| **Deterministic Ability Modernization** | Custom `OV 167` hooks (`src/ability_modernization.c`) + `a/0/0/2[375]` | Cascade White 2-inspired deterministic ability upgrades with zero slot overwrites: `Iron Fist` `1.3x`, `Regenerator` `1/4` HP, starter pinch `1.15x/1.5x`, `Heatproof` Burn immunity, `Rivalry` shared-type `1.25x`, `Truant` allows Status on loaf turns, `Heavy/Light Metal` Def/Spe tradeoff, `Pickup` switch-out item recovery, `Run Away` anti-trap, `Harvest` Herbs |
| **Battle Info HUD Redesign** | Backported from 3DS port (`src/battle_info.c`, `AL[6]`, `OV 167`, `OV 168`) | Defaults to **ON** on fresh saves (`Hook_Collection_GetOptionFlags` @ `AL[6] 0x02232088 -> 0x1700`); replaces Collection `r27`'s clunky type sprites & flat effectiveness tags with **always-on** compact 9×9 rounded dual-type badges (5×5 Pokémon HOME-style emblems, diagonal `/` split, 3 dynamic 16-color palettes in unused VRAM rows 13–15 `0x1A0..0x1FF`), caught wild foe `[Ball] [Type] Name` zero-gauge-shift layout, polished rounded Gen 5 move-select & Double/Triple **target-select** effectiveness pills (`4x`/`2x`/`1/2`/`1/4`/`0x` in `PALFADE_BUFFER_SUB_BG` Palette 13 slots `11..15`, with ally panel nickname `-4px` shift & move-name right-clamping), while preserving Collection's Battle Bag live Catch `%` (`0x02233674`) |
| **DexNav Search Without Catching & OW Save Hygiene** | Backported from 3DS port (`a/2/9/6[58]`, `ARM9 @ 0x0200FB70/BB8`) | Allows pressing A / tapping to search any species listed in the current area's native DexNav grid without catching or seeing it first; excludes transient `0xE000..0xEFFF` Overworld Encounter actors from `ActorSave_Save` and `ActorSave_Load` |
| **Bag & Town Map Actor Capacity Fixes** | Backported from 3DS port (`OV 142`, `OV 144`) | Bumps Field Bag `CellActorUnit_Create` (`54 → 60`, fixing Fairy type icon actor overflow crash) and Town Map `CellActorUnit_Create` (`128 → 192`); also verified BB2 `v1.1.0` native Move Relearner (`AL[4] @ 0x0221894C`) already walks 3 pre-evo stages with `0x9C` dedup buffer, and enforced a hard `<= 25 moves (<= 104 B)` `a/0/1/8` binary cap in Redux to prevent ARM9 `0x68` buffer overflows |
| **Layer 2b Optional Nuzlocke** | `output/boundless-black2-nuzlocke.xdelta` (`9.7 KB`) | Isolated Collection r27's Nuzlocke hooks out of Base to reclaim `AL[6]` Main RAM (`ArenaLo 0x0223F900` Base / `0x02240800` Nuzlocke) |
| **Layer 2a Optional Redux** | `output/boundless-black2-redux.xdelta` (plus `-on-nuzlocke` & `-with-nuzlocke` stacking patches) | Data-NARC-only patch (18 NARCs: `a/0/0/3`, `a/0/1/6`, `a/0/1/8`, `a/0/1/9`, `a/0/2/1`, `a/0/2/4`, `a/0/2/5`, `a/0/5/6`, `a/0/6/5`, `a/0/9/1`, `a/0/9/2`, `a/1/2/7`, `a/1/6/3`, `a/1/7/6`, `a/2/7/3`, `a/2/8/2`, `a/2/8/3`, `a/2/9/6`) verified byte-for-byte & container-intact against all 12 Doctrine Laws + Law 8d–8r Evolution, Item-Evo Timing (`102/102` literal Lv 0/1), Hidden Grottos (`100%` direct-wild), Ecology (`881` active seasonal pools / `629` active zone-method pairs), Pre-Evo Pokédex Visibility (`438/438`), Wild Level Lore Cap (`<= Lv 58`), Mega Evolution Parity (`128/128` Megas synced across `a/0/6/5[1017]`, `a/0/1/6`, `a/0/1/8` & `TML1`), In-Game Trades & Gifts Parity (`35/35` `a/1/6/3` trades + `9` `a/0/5/6` gift patches), Unova Pokédex Habitat/Area (`133/133` Unova Town-Map tables) & Bio Gates (`0` violations across all 1,138 active trainers, 219 encounter tables, 20 Hidden Grottos, 58 Pokédex Habitats, 133 Unova Area Map tables, 532 evolution edges, 852 learnsets, 428 TM01–TM95 upgrades, 108 TML1 TM96–TM125 upgrades, and 32 `a/0/2/4` price updates) with verified sequential & combined Nuzlocke stacking. Player docs in [docs/redux/README.md](redux/README.md) |

### Explicitly Excluded (Never Include)
- **In-game EV/IV Editor** (Definitive Edition `OV 165` / `OV 287`)
- **Pokémon Center NPC Additions / Trainer Stylist** (Definitive Edition `OV 12` / `OV 36` / `a/1/2/6`)
- **Overworld Catching** (Definitive Edition `AL[8]` / `OV 36`)
- **Options Menu Level Cap Toggle** (replaced by Difficulty Mode behavior)

---

## 3. Candidate BW2 Patches (Backlog for Evaluation)

| Patch / Mod | Source | Summary | Notes |
|---|---|---|---|
| **60 FPS Unlock (Overworld/Menus)** | Classic B2W2 ARM9 patch | Halves 30 FPS VBlank wait outside battle | Must stay scoped to overworld/menus to avoid clashing with Collection 2x/3x/5x battle speed |
| **No-Outlines (3D Visuals)** | Classic B2W2 graphics patch | Removes heavy black 3D outlines | Optional visual polish for upscaled melonDS |
| **Hidden Grotto QoL** | B2W2 script/chance patch | Boosts or guarantees Hidden Grotto regeneration | Eliminates RNG wall for Hidden Abilities |
| **Cascade White Field Effects** | `CascadeWhite2CodeInjection/A1_FieldEffects.cpp` | Gym/arena environmental battle rules | Optional flavor for Layer 2a Redux |
| **Bag Auto-Sort / Button Script** | `01_ButtonScript.dll` / `ds-pokemon-hacking/PMC` | Utility field hotkeys & bag management | Low RAM footprint |
| **Single-Screen Layout** | [`rob-nrv/1screen-convert`](https://github.com/rob-nrv/1screen-convert) | Post-processing converter for single-screen handhelds | External post-build tool |

---

## 4. ROM-Hack Research Sources (for SQLite Analysis & Layer 2a Redux)

These hacks & documentation repositories form the isolated **SQLite ROM-Hack Analysis Database** (`research/romhack_analysis.sqlite`):

### Sandbox Baseline (Our Target Game)
| Dataset | Source | Scope |
|---|---|---|
| **Boundless Black 2 `v1.1.0` + Definitive Moves** | Local ROM (`roms/boundless_black2.nds` + `build/bb2_v10_definitive.nds`) | All 1,025 species (Gens 1–9), 920 moves (incl. 142 Definitive additions), abilities, Unova + Johto routes/encounters, and baseline trainers |

### Legacy Series (Open-Source pret Decompilations)
| Hack | Source Repo | Why Study It |
|---|---|---|
| **Pokémon Yellow Legacy** | [`cRz-Shadows/Pokemon_Yellow_Legacy`](https://github.com/cRz-Shadows/Pokemon_Yellow_Legacy) | Masterclass in faithful-yet-curated early-game encounter variety, move curve fixes, and milestone gym pacing |
| **Pokémon Crystal Legacy** | [`cRz-Shadows/Pokemon_Crystal_Legacy`](https://github.com/cRz-Shadows/Pokemon_Crystal_Legacy) | Directly relevant to **Johto's level curve, encounter pacing, and post-game balance** (BB2 includes Johto!) |
| **Pokémon Emerald Legacy** | [`cRz-Shadows/Pokemon_Emerald_Legacy`](https://github.com/cRz-Shadows/Pokemon_Emerald_Legacy) | Polished double-battle gyms, route encounter diversity, and conservative move/species buff philosophy |

### Premier Difficulty & Team-Built ROM Hacks
| Hack | Primary Data Sources | Why Study It |
|---|---|---|
| **Cascade White 2** | Local `roms/cascade_white.nds` + [`GabrielGroenendaal/CascadeWhite2CodeInjection`](https://github.com/GabrielGroenendaal/CascadeWhite2CodeInjection) | Same engine (B2W2!), same Battle AI we ported; gold standard for curated synergistic teams, held items, and tactical boss encounters |
| **Blaze Black 2 / Volt White 2 Redux** | Drayano & AphexCubed public documentation + showdown calc exports | Direct B2W2 encounter/trainer/balance benchmark across Easy / Normal / Challenge modes |
| **Radical Red (4.1)** | [`JwowSquared/Radical-Red-Pokedex`](https://github.com/JwowSquared/Radical-Red-Pokedex) + official docs | Comprehensive Gen 1–9 species/ability/move buffing philosophy and boss team synergy |
| **Inclement Emerald** | [`BuffelSaft/pokeemerald`](https://github.com/BuffelSaft/pokeemerald) | Full C source for systematic Gen 1–7 balance buffs, move/ability upgrades, and encounter progression |
| **Emerald Imperium** | [`emeraldimperium/eidex`](https://github.com/emeraldimperium/eidex) + official docs | Modern Gen 1–9 difficulty-hack team building & learnset pacing |
| **Pokémon Unbound** | [`Skeli789/Dynamic-Pokemon-Expansion`](https://github.com/Skeli789/Dynamic-Pokemon-Expansion) + official docs | Best-in-class multi-difficulty scaling (Vanilla / Difficult / Expert / Insane) and balanced encounter design |
| **Elite Redux** | [`ForwardFeed/ER-nextdex`](https://github.com/ForwardFeed/ER-nextdex) | Extreme reference point for ability/move synergy mechanics (useful for studying what works vs what causes power creep) |
| **Run & Bun** | Public docs & calc exports | Peak tactical Nuzlocke/Challenge trainer composition, pivot/bait engineering, and encounter-box-vs-boss balance |
| **Renegade Platinum** | Drayano public docs & calc exports | Benchmark for making weak lines viable via clean stat/type/ability adjustments and smooth early-to-late encounter curves |
| **Vintage White** | Public docs & calc exports | Tightly tuned Gen 5 (BW1) encounter distribution and boss pacing |
| **Pokémon Champions (2026)** | `projectpokemon/champout` + Showdown `mods/champions` + `data.pkmn.cc` | Official 2026 competitive balance baseline (428 species/Megas, 60 move changes, 443 Smogon + 23 official WCS 2026 rental sets) |
