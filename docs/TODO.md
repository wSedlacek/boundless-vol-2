# Boundless Black 2 Enhanced — Master Roadmap & TODO

See [FEATURE_CATALOG.md](FEATURE_CATALOG.md) for the complete source/feature matrix and 3-layer patch architecture, and [REDUX_PHILOSOPHY.md](REDUX_PHILOSOPHY.md) for the backward-from-milestones design manifesto.

---

## Phase 1: Layer 1 Base Patch + Layer 2b Nuzlocke Isolation ✅ COMPLETE

- [x] **Pull pending OST Patch update (`67b109ac` → `465daa8c`)**
  - Pulled `patches/upstream/bb2-ost-patch`, relaxed `n >= 6222` in `build_ost_sdat()` for the 5 new tracks (`n=6227`), verified 0 conflicts and `ALL VERIFICATION CHECKS PASSED!` — packed NTR dropped from `501.84 MB` to **`484.37 MB`** (`19.63 MB` headroom!).
- [x] **Isolate Nuzlocke Challenge into Optional Layer 2b Patch (`boundless-black2-nuzlocke.xdelta`)**
  - Stripped Collection r26's Nuzlocke ARM9 static/AL[4]/AL[6]/9-overlay hooks from Layer 1 Base, placed relocated Definitive moves inside Nuzlocke's freed `AL[6]` rodata hole (`0x02235080..0x02235F20`), reclaimed `+4 KB` Main RAM (`ArenaLo 0x0223A800 -> 0x02239900`, `Heap1 0x19CE00 -> 0x19DE00`, 9 autoloads), and emitted round-trip-verified `output/boundless-black2-nuzlocke.xdelta` (`9.7 KB`).
- [x] **Add 3D Battle Background Toggle**
  - Repurposed Collection's Options row 15 (`bit 11`, save-persisted, default `ON`) to **`3D BACKDROPS`** (`OPT_STR_3D_TITLE` / `OPT_STR_3D_DESC` in `src/payload.c`), gating `c_hook_save_btl_field_status` and `c_hook_set_trainer_local` so `OFF` cleanly falls back to classic 2D BB2 battle backgrounds.
- [x] **Add Portable PC on SELECT Button**
  - Hooked `OV 36 @ 0x02181840` (`Hook_PortablePC_CheckSelect`) to launch BW2's native PC System script (`10090 = 0x276A`) when pressing `SELECT` while standing idle in the overworld (indoors & outdoors) with `Field_CanOpenMenu()` and `partyCount > 0` guards — zero Pokémon Center NPC edits and zero NARC edits.
- [x] **Difficulty-Driven Level Caps (Edge EXP) & Options Menu Cleanup**
  - Hooked `AL[4] @ 0x022148A0` & `0x02214904` for **Edge EXP** (`GetExpForLevel(species, form, cap + 1) - 1`) and `AL[6] @ 0x0223309C` & `0x022330B4` (decoupling DexNav & level caps from Options bit 11).
  - Wired difficulty modes via `KeySystem_GetDifficulty` (`0x020104A5` / `0x02010529`):
    - **Easy Mode (`0`):** disables level caps everywhere; Shift/Set option available.
    - **Normal Mode (`1`):** Edge EXP level caps enabled; Shift/Set option available.
    - **Challenge Mode (`2`):** Edge EXP level caps enabled, **forces Set battle style** (`OV 167 @ 0x02199AD0` / `0x0219BDCE`), and **hides the Battle Style (Shift/Set) row** seamlessly in `OV 140` Options (collapsing 17→16 rows, 36→34 buttons, 53→50 windows, max scroll `0xE8`).
  - **All modes:** removed the **Level Cap** row from the Options menu (replaced by `3D BACKDROPS`).
- [x] **Deterministic Ability Modernization (`src/ability_modernization.c`, `OV 167`, `a/0/0/2[375]`)**
  - Added 11 clean `OV 167` ability hooks/patches (zero slot overwrites) inspired by Cascade White 2: `Iron Fist` (`1.2x→1.3x`), `Regenerator` (`1/3→1/4` HP), `Overgrow`/`Blaze`/`Torrent`/`Swarm` (`1.15x` always-on / `1.5x` pinch), `Heatproof` (Fire reduction + Burn immunity), `Rivalry` (`1.25x` shared-type, zero gender RNG), `Truant` (allows Status moves on loafing turns), `Heavy/Light Metal` (`±25%`/`∓20%` physical Def & Speed tradeoff), `Pickup` (restores own consumed item on switch-out), `Run Away` (anti-trap), and `Harvest` (recycles White/Mental/Power Herb) — with all 14 in-game ability descriptions updated in `a/0/0/2[375]`.
- [x] **Verify & Ship Layer 1 Base + Layer 2b Nuzlocke**
  - Full `make all` passed 100% of `tools/verify_rom.py` checks (17 BL hooks, 7 Entry hooks, 9 OV170 opcode hooks, 4 ARM9 autoload Entry hooks, 0 unintended diffs across all 344 overlays, all 84 battle backgrounds, all 14 AI scripts, NitroFS integrity) + round-trip verified all three `.xdelta` patches (`boundless-black-2-v1.0.10-cascade-features.xdelta`, `boundless-black-2-v1.0.10-with-cascade-features-from-black2.xdelta`, and `boundless-black2-nuzlocke.xdelta`).

---

## Phase 2: Isolated SQLite ROM-Hack Database & Design-Intent Research ✅ COMPLETE

*Runs completely isolated in `research/` (does not touch the ROM build pipeline).*

- [x] **Initialize SQLite Schema (`research/schema.sql`, `research/init_db.py`)**
  - 14 normalized tables (`hacks`, `design_notes`, `species_changes`, `move_changes`, `ability_changes`, `learnset_changes`, `pokemon_learnsets`, `pokemon_evolutions`, `tm_availability`, `locations`, `encounters`, `trainers`, `trainer_pokemon`, `milestone_curriculum`) + 3 views.
- [x] **Ingest Sandbox Baseline (`bb2_v10_definitive`) & Cascade White 2 (`cascade_white_2`)**
  - Full ROM binary ingestion including `a/0/1/6`, `a/0/1/8`, `a/0/1/9`, `a/1/2/4`, `a/0/2/5[1535]` (`TML1` TM96–TM125), ARM9 TM tables, and `CascadeWhite2CodeInjection` C++ / `CascadeWhiteAI.md` audit.
- [x] **Ingest the Legacy Series (Yellow Legacy, Crystal Legacy, Emerald Legacy, X & Y Legacy)**
  - Parsed from pret disassemblies + official `pokemonlegacy.com/data/*/game-data.json` (including full movepools & TM mart/pickup investment).
- [x] **Ingest Premier Difficulty / Balance Hacks (21 Hacks Total Across Gens 1–8)**
  - Ingested Radical Red 4.1 (Normal + Hardcore), Pokémon Run & Bun (`dekzeh/calc`), BB2 Redux 1.4, Renegade Platinum, Sacred Gold / Storm Silver, FireRed Omega, Blaze Black 1, Rising Ruby / Sinking Sapphire, Eternal X / Wilting Y, Photonic Sun / Prismatic Moon, Inclement Emerald, Sterling Silver, Luminescent Platinum, Vintage White+, and Emerald Kaizo.
- [x] **Online Research on Creator Design Intentions**
  - Cataloged 33 curated design-intent records in `design_notes` covering Legacy Team, Drayano, Buffel Saft, Cascade White 2, Radical Red, Skeli (Unbound), and dekzeh (Run & Bun).

---

## Phase 3: Mass Analysis & Redux Design Philosophy ✅ COMPLETE

- [x] **Run Cross-Hack Quantitative & Contextual Analysis (`research/analyze*.py`)**
  - Completed school comparisons (`deep_analysis.py`), full movepool + TM/Tutor investment audit (`analyze_movepools.py`), synergy/character-arc/foreshadowing study (`synergy_and_story_study.py`), Johto/route/ecology BST audit (`johto_routes_ecology_study.py`), Radical Red + Run & Bun difficulty dissection (`analyze_difficulty.py`), Mega/G-Max/Regional pacing (`analyze_forms_and_megas.py`), and Signature Pokémon metrics (`analyze_aces.py`).
- [x] **Author Redux Philosophy, Doctrine & Evidence Handbooks**
  - Published [REDUX_PHILOSOPHY.md](REDUX_PHILOSOPHY.md) (12 Enforceable Doctrine Laws), [TEAM_DESIGN_CASE_STUDIES.md](TEAM_DESIGN_CASE_STUDIES.md), and [DIFFICULTY_ANATOMY.md](DIFFICULTY_ANATOMY.md).

---

## Phase 4: Layer 2a — Optional Boundless Black 2 Redux Patch ✅ COMPLETE (v2 ROM-Wide Certified)

- [x] **Data-Driven Redux Compiler, Binary Codecs & ROM-Wide 12-Law Doctrine Validator (`tools/redux_lib.py`, `tools/validate_redux.py`, `tools/build_redux.py`)**
  - Built full BB2 binary codecs (including BB2's 16-bit `B2\x01` extended ability format in `a/0/1/6`), automated ROM-wide 12-Law Doctrine Validator auditing **all 1,272 trainers** and **all 217 encounter tables** (`make validate-redux`), and a data-NARC-only compiler touching zero ARM9/overlay bytes.
- [x] **Full-Sandbox Move, Species, Typing, Learnset, Evolution & Complete Item Economy Overhaul (`data/redux/balance_moves.json`, `balance_species.json`, `balance_learnsets.json`, `economy_marts.json`, `economy_items.json`)**
  - Rebalanced **77 moves** (including **21 official Pokémon Champions 2026 balance changes**: `Anchor Shot`/`Apple Acid`/`Grav Apple`/`Fire Lash`/`Spirit Shackle` 90 BP, `First Impression`/`Dragon Hammer`/`Revelation Dance` 100 BP, `Gear Grind` 60 BP/90% Acc, `Snipe Shot`/`Trop Kick` 85 BP, `Crabhammer` 95% Acc, `Frost Breath`/`Steel Wing` 100% Acc, `Bolt Beak`/`Fishious Rend` 80 BP) and executed a **Full-Sandbox Holistic Rebalance across 531 species/forms spanning ALL 9 Generations**:
    - **Zero Dud Slot 1/2 Abilities:** Eliminated filler abilities across every playable non-legendary fully-evolved Pokémon AND upgraded **37 catchable static Legendaries/Mythicals** (`Articuno` `Snow Warning`/`Competitive`, `Zapdos` `Static`/`Volt Absorb`, `Moltres` `Flame Body`/`Solar Power`, `Mewtwo` `Psychic Surge`/`Pressure`, `Lugia` `Multiscale`, `Ho-Oh` `Regenerator`, Swords of Justice `Justified`/`Sharpness`, Regis `Solid Rock`/`Ice Scales`/`Filter`, etc.).
    - **All 27 Starter Lines (Gens 1–9) Powerhouse From Lv 5:** All 54 starter pre-evolutions and 27 final stages (`540–545` BST) carry dual build-defining abilities from Level 5.
    - **123 Holistic Level-Up Learnsets (`a/0/1/8`):** Merged **41 Pokémon Champions 2026 competitive staple kits** (`Close Combat`, `Weather Ball`, `Nasty Plot`, `Flip Turn`, `Poltergeist`, `Scale Shot`, `Knock Off`, `Psychic Fangs`, `Wave Crash`, `Grassy Glide`, `Earth Power`, `Dual Wingbeat`, `High Horsepower`, `Body Press`, `Ice Spinner`, `Leech Life`) alongside all ~45 thematic retypings, and smoothed **27 late evolutions** (`a/0/1/9`).
    - **Complete Item & Mart Economy (`a/2/8/2`, `a/2/8/3`, `a/0/5/6`):** Overhauled **22 PokéMarts** (stripping all Mail clutter & banned `Lax Incense`, seeding Tier 1–2 counterplay TMs `TM05–TM125`, Type-Resist Berries, and competitive held items progressively by split) and rebalanced **131 overworld ground itemballs, hidden items, and Johto route items** via 100% byte-length-preserving in-place `u16` script patching (eliminating all **31 dead Entralink `Pass Orb`s** and banned Route 4 `BrightPowder`, placing `Heavy-Duty Boots`, `Soothe Bell`, `Air Balloon`, `Safety Goggles`, `Choice` items, `Life Orb`, `Focus Sash`, `Assault Vest`, `Weakness Policy`, `Ability Capsule`/`Patch`, and `TM100`/`TM107`/`TM110`/`TM111`/`TM115`/`TM117`/`TM122` right ahead of the splits that test them, with zero Key Items, HMs, or Mega Stones overwritten).
- [x] **Backward-From-Milestones Curriculum & ROM-Wide Curated Encounter Tables (`data/redux/curriculum.json`, `encounters.json`)**
  - Defined **13 Unova & Johto Milestone Curricula** (each with `>=3` reachable Tier `<=2` counterplay lines) and curated **96 wild encounter locations** across Unova & Johto (`a/1/2/7`) — including **24 major Legendary Shrines** (`Relic Castle`, `Chargestone Cave`, `Mistralton Cave`, `Celestial Tower`, `Strange House`, `Dreamyard`, `Pinwheel Forest`, `Twist Mountain`, `Dragonspiral Tower`, `Underground Ruins`, `Flower Paradise`, `Burned Tower`, `Bell Tower`, `Whirl Islands`, `Ice Path`, `Dragon's Den`, `Mt. Silver Cave & Slopes`) respecting all 89 static Legendary placements, Law 8 wild BST ceilings, and `<=15` distinct species across **all 217 encounter tables in the ROM**.
- [x] **ROM-Wide Clean Trainers, Champions-Grade Bosses & Johto Ascending Curve (`data/redux/trainers_unova.json`, `trainers_johto.json`, `trainer_polish.json`)**
  - Compiled **134 curated trainers** (all Unova Normal/Challenge Gyms, Rivals, Plasma climax, Unova E4/Iris First Clear & Rematches, 12 curated late-Unova route Aces/Rangers/foreshadowing trainers, and all 22 Johto Gyms/Silver/Cynthia/Johto E4/Lance/Red/Hilda/Hilbert) + **234 rescaled Johto route & gym trainers** upgraded with Pokémon Champions 2026 movesets and explicit Full-Sandbox abilities, with **0** banned items, **0** banned OHKO/evasion moves, and **0** `> Lv 100` Pokémon across all **1,272 trainers** in the ROM.
- [x] **Verify & Emit Optional Layer 2a Redux `.xdelta`**
  - Passed ROM-wide 12-Law Doctrine validation with **0 violations**, passed `tools/verify_rom.py --with-redux`, emitted & round-trip verified `output/boundless-black2-redux.xdelta` (`37 KB`), and confirmed zero-conflict compilation on top of Layer 1 + Layer 2b Optional Nuzlocke.

---

## Backlog (Candidate Patches to Evaluate Later)

- [ ] **60 FPS Unlock (Overworld / Menus)** — Scoped outside battle so Collection's 2x/3x/5x battle speed stays intact.
- [ ] **No-Outlines (3D Graphics)** — Optional visual polish for upscaled melonDS.
- [ ] **Hidden Grotto QoL** — Faster/guaranteed respawn rates.
- [ ] **Cascade White Field Effects (`A1_FieldEffects.cpp`)** — Optional arena modifiers for Redux gyms.
- [ ] **Bag Auto-Sort / Button Script (`01_ButtonScript.dll`)** — Extra field/UI QoL.
- [ ] **Single-Screen Handheld Converter (`rob-nrv/1screen-convert`)** — Optional post-build output.
