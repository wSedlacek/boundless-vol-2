# Pokémon Unwritten

<video src="web/public/media/pokemon-unwritten-trailer.mp4" poster="web/public/media/pokemon-unwritten-trailer-poster.jpg" controls playsinline></video>

**Pokémon Unwritten** is a native New Nintendo 3DS trilogy that joins *Pokémon Black*, *Pokémon Black 2*, and Johto into one continuous 24-badge campaign — built in a unified monorepo alongside the **Boundless Black 2 Vol. I** Nintendo DS foundation, the **native New 3DS C port**, and the offline **Strategy Guide & Client-Side Patcher PWA** ([unwritten.pokebw.dev](https://unwritten.pokebw.dev/)).

- **Pokémon Unwritten (`compat/unwritten/`, `data/unwritten/`, `tools/unwritten/`):** A New 3DS exclusive trilogy with its own HOME Menu title and 2 MiB save. Start with Hilbert in Nuvema Town or Rosa in Aspertia City, finish both Unova stories two years apart, and bring both teams together for Johto and Red. [Read about Pokémon Unwritten and how to build it](docs/unwritten/README.md).
- **Native New 3DS Port (`3ds_port/`, `compat/boundless-b2/`, `builder/`, `patches/{pokebw2,port}/`, `tools/port/`, `wideart/`, `relay/`):** Standalone 60 FPS widescreen New 3DS builds and animated 3D-banner CIAs for Pokémon Unwritten, Boundless Black 2 Vol. I, Black 2, and White 2, sharing pure C AI policy logic in `shared/`.
- **NDS Vol. I Foundation (`nds/`, `patches/nds/`, `tools/nds/`):** Reproducible modular ARM9/overlay build pipeline on top of **Pokémon Boundless Black 2 `v1.1.0`** with zero memory, overlay, or NitroFS conflicts, emitting round-trip-verified `.xdelta` patches under `build/release/` and `build/handoff.json`.
- **Interactive Strategy Guide & Client-Side Patcher PWA (`web/`, `data/guide/`, `tools/guide/`):** Offline-first Svelte 5 + Vite + Bun guide for Pokémon Unwritten, National Pokédex, 3DS LiveSync companion, and browser VCDIFF patcher (Vol. I + Unwritten).

## Licensing & Legal Notice

> [!IMPORTANT]
> This repository does **not** contain Nintendo DS or Nintendo 3DS ROMs, CIA packages, extracted game images, save files, or private extensions. You must supply your own legally obtained, unmodified copies of the compatible games and are responsible for complying with applicable law. Do not attach ROMs, CIAs, saves, or extracted game data to issues or pull requests.

Pokémon Unwritten and Boundless Black 2 are unofficial, non-commercial fan projects. They are not affiliated with, endorsed by, or sponsored by Nintendo, Game Freak, Creatures Inc., or The Pokémon Company. **Please support the official releases.**

Original project software is licensed under [GNU GPL version 3](LICENSE). See
[notices and exceptions](NOTICE.md) and the [creator permissions register](PERMISSIONS.md)
before reusing third-party patches, game content or Guide assets. See
[CONTRIBUTING.md](CONTRIBUTING.md) for contributor rights and content rules, and
[SECURITY.md](SECURITY.md) to privately report accidentally exposed game data or secrets.

This checkout includes community patches, extracted patch code and pre-exported
Guide assets. All rights in third-party material remain with their respective
owners; keep ROMs, CIAs, save files and private extensions out of Git.

---

## How Pokémon Unwritten Builds on the Stack

> [!WARNING]
> **Do not apply other Boundless Black 2 (BB2) patches before or after this overhaul.** They can overwrite changes to the same game files. Use only the patches shown below. The [web patcher](https://unwritten.pokebw.dev/) takes a clean Pokémon Black 2 ROM and the BB2 v1.1.0 base patch.

```text
Clean Pokémon Black 2 (USA, Europe)
  └── Boundless Black 2 v1.1.0 (base hack)
        └── Vol. I Patch  (core engine, opt-in Nuzlocke Challenge, QoL, OST, Boundless AI policy)
              └── Pokémon Unwritten (New 3DS only)  (30-NARC overhaul + Definitive moves/TM195–199 + clean Pokémon Black + native 24-badge trilogy)
```

- **Vol. I** (`build/release/boundless-black-2-v1.1.0-vol1.xdelta`, `~21 MB` on BB2 `v1.1.0`; or `~74 MB` all-in-one from clean Black 2) — All engine, QoL, visual, audio, AI, and **built-in opt-in Nuzlocke Challenge** (chosen at New Game after appearance selection: first encounter per area, fainted=dead with no healing/reviving/PC-heal, forced nicknames, whiteout game-over menu, plus optional Dupes Clause, Shiny Clause, and Gifts/Statics/DexNav count — with Set battle style left to Difficulty Mode; stays completely off on NO) features while preserving Base BB2 `v1.1.0` moves (`758`), TMs (`TM01–TM194`), learnsets, TM compatibility, level caps (no Edge EXP), and progression/species balance untouched.
- **Pokémon Unwritten (New 3DS only, alpha)** joins Pokémon Black, Pokémon Black 2, and Johto into a single 24-badge campaign across Easy, Normal, and Challenge modes (chosen when starting a New Game). Start with Hilbert in Nuvema Town or Rosa in Aspertia City, finish both Unova stories two years apart, and bring both teams together for Johto and Red. In Driftveil Gym, you can clear Clay’s sandstorm with Rain Dance or let it rage and use Aqua Jet to strike first. Win and you’ll take home Excadrite for your own Excadrill. It installs beside Boundless Black 2 and keeps its own 2 MiB save. The [web patcher](https://unwritten.pokebw.dev/) lists it as coming soon. [Read about Pokémon Unwritten and how to build it](docs/unwritten/README.md) or [plan your run](docs/unwritten/reference/README.md).
  - **Overhaul contents** (`data/unwritten/base/*.json` + `data/unwritten/*.json`) — Full-sandbox overhaul across **30 NARCs** plus **Definitive Edition `v1.1.0.5` Moves (`+63` extra unique moves / `64` slots `758 → 822`, `TM195–TM199`)** and Unwritten ability rules (reserved ARM9 `AL[8]` + ability slot + `OV 167` hooks; Vol. I keeps native Base moves, compatibility, and abilities). Includes `a/0/0/2` curated Mega/Regional Pokédex entries & trainer reward dialogue (`a/0/8/9`, `a/0/9/0`), `a/0/1/2` Challenge offset normalization, `a/1/2/4` Egg Moves, and all 6 Battle Subway/PWT facility NARCs. **Starting a New Save (Required):** always start a fresh 2 MiB save file (Gen 5 saves store caught ability IDs per Pokémon); choose your difficulty when starting a New Game under **Choosing Difficulty (New Game)** (Memory Link is always active; Key System / Unova Link is removed). See the **[Player Reference Hub](docs/unwritten/reference/README.md)**:
  - **Species, Retypes & Kits:** `1,080` species/forms (`46` Legendaries/Mythicals), `187` 3-pillar audited base retypes (`210` total w/ forms), `14` surgical outlier trims, smoothed wild catch rates (`Beldum`/`Metang`/`Meltan`/`Type: Null` `3 → 45`, `Metagross`/endgame wilds `>= 30`), EV-yield coherence, **Law 5f** `128/128` Mega Evolution parity (`a/0/6/5[1017]`), **Law 5g** non-Mega Alternate Form parity, **Law 6a** Zero-Dead-Ability-Pair parity (`359/359` FE `<540` BST), **Law 6b** Universal Kit Viability (`570/570` non-gimmick FE National Dex species, `0` broken kits), and **1,308 curated Mega & Regional Pokédex entries (`a/0/0/2[442, 444, 450, 451, 471]`, `1,372` synced to the Strategy Guide)**.
  - **Moves, Learnsets, TMs & Egg Moves:** `301` rebalanced moves (100% Champions 2026, anti-RNG accuracy wave, consensus retypes, `5–10 PP` tactical setup/stall discipline), `920` bio/anatomy-audited custom level-up learnsets (`102/102` stone/item evos accelerated, `338/359` delayed-evo rewards, `49` evolution adjustments), `435` TM01–TM95 upgrades with `648` grants + `200` TML1 TM96–TM199 upgrades with `434` grants (`a/0/2/5[1687]`), **`171` retyped breedable egg-move lines (`a/1/2/4`)**, **Law 7a** (`146` governed signature moves, `0` leaks), and **Law 7b** (`154` governed signature abilities, `0` leaks).
  - **Wild Ecology & Pokédex Sync:** All `219/219` encounter tables (`881` active seasonal pools / `629` active zone-method pairs, `532` audited evolution edges), **100% Pokédex obtainability**, **Law 11b** (`354/354` zero-breeding base stages wild, `371/371` families in `>= 2` logical areas, `<= 8` areas/species across `109` areas), **Law 11c** (`438/438` 100% pre-evo visibility in both modes), **Law 9c** (ordinary zones and Hidden Grottos `<= Lv 58`, Victory Road `<= Lv 65`, Mt. Silver `<= Lv 70`, 16 Starter Johto zones `Lv 8–15`), **Law 10a / 10b** (ecological purity + distinct multi-floor dungeon land pools), **18/18 Monotype early viability (`>= 4` land lines by Burgh)**, Split 5 `Ditto` (Chargestone Cave B2F), `27/27` 4-season wild Starters (`0` Splits 0–3, `1/split` Splits 4–8), `20/20` zero-grind Hidden Grottos (`a/2/7/3`), `>= 5%` standard floor (`0` 1%-only grinds), `29/29` 4-season tables, `76/76` Rippling Surf/Rod, `48/48` Dark Grass, `124/124` Shimmering pools, and 100% synced Habitat List (`a/2/9/6`, 58/58 areas) & Unova Area Map (`a/1/7/6`, `133/133` Unova Town-Map tables).
  - **Trainers, Difficulty Tiers & Battle Facilities:** All `1,139/1,139` active trainers (`18/18` differentiated Normal vs Challenge Unova boss pairs + `19` inline Challenge boss rosters `tr_931..949` covering Unova climax/postgame & Johto + `60` curated Challenge route sets `tr_871..930`, all with `508` effective endgame Challenge EVs, `17/17` Mega-Boss → Mega-Stone reward loops + all 6 Cameo Mega Showcases holding their Mega Stones under `Law 8a-ii`, true Olivine-first Johto with **dynamically scaled Act II Gyms `72→74→76→78→80`** synced with `nds/payload/difficulty_rules.c` via `Law 1a`, `57/57` synced boss overrides & `1,272×3` `TR3D` tiers incl. **Easy Mode "Classic Rules"** `1–20` IV / `0–240` EV, **Normal & Challenge** Edge EXP Caps + Forced Set + Native No Bag Items via `noItemFlag`, `0` Unova postgame `+5` Challenge leaks in `a/0/1/2`), all **6 Battle Subway & PWT NARCs (`7,136` sets)** sanitized of RNG cheese, brisk Law 17 routes (`2.55` avg mons & `11.2%` items — Unova `2.60`/`10.5%`, Johto `2.42`/`13.5%`), `62` granular Law 13 curriculum milestones (order-aware Johto stages via `Law 13b`), and `34` Law 13 Gym Guide, Cameo Mega & League briefings (`a/0/0/3`).
  - **Economy, Marts, Trades & Gifts:** `33` PokéMarts with lean Standard Clerks (`mart_0..4 <= 8` added items; **`140` Split 0–8 Mart TMs `<= ₽10,000`** incl. `53/95` TM01–TM95, `₽1,000 Heart Scale`, `₽5,000 Ability Capsule`, `₽1,200 Ether` at League Mart 5 & Mart 14, `₽1,200 Rare Candy`, `₽200` Shards & unlimited Split 8+ Evo Stones/Items), **`238` `a/0/2/4` price updates** (Poké Balls 50% off from `₽100`, Repels `₽10`, Nature Mints `₽5,000`, Vitamins `₽2,500`, EV Berries `₽200`, Power Items `₽3,000`, zero placeholder held-item prices under **Law 12a**), `148` ground/hidden/Johto items, and **Law 12b / 12c** `35/35` In-Game Trades (`a/1/6/3`), `11` scaled Scripted Gifts & `122` act-capped Static Encounter clamps (`a/0/5/6`).

---

## Core Engine Feature Suites

| # | Suite | Upstream / Source | Highlights |
|---|---|---|---|
| 1 | **Boundless Black 2 Base** | `v1.1.0` (`patches/nds/upstream/boundless-black-2-v1.1.0.xdelta`) | Gens 1–9 Pokémon (`1,025`) + Megas, Johto second region, `758` moves (`+199` over vanilla Black 2), `TM01–TM194`, DexNav, Following Pokémon, modern items/abilities, Global EXP Share |
| 2 | **Boundless Extra Collection** | `v1.1.0 r30.1` (submodule: `patches/nds/upstream/bb2-patch-collection`) | Instant text & HP/EXP bars, 2x/3x/5x battle speed, Shiny Sparkle, DexNav Touch/ORAS/Cap/Hunt, Battle Info (type icons, effectiveness, catch odds), Shiny Escape prompt, **Static Re-roll** (save-scum-free shiny hunting on static encounters), **Fly to 15 Landmarks**, **Mom’s Poké Ball Changer**, and **built-in opt-in Nuzlocke Challenge** (New Game setup, 122-area first-encounter enforcement, permadeath, no revives, forced nicknames, whiteout prompt, optional Dupes/Shiny/Gifts+Statics+DexNav clauses; Set style left to Difficulty Mode) |
| 3 | **Definitive Edition — Moves Only (Unwritten)** | `v1.1.0.5` (submodule: `patches/nds/upstream/bb2-definitive-edition`) | Integrated into **Pokémon Unwritten** (`AL[8]` stays zero-filled in Vol. I): **63 extra unique moves** (`64` filled move slots over Base `v1.1.0`, bringing `758 → 822`) with battle handlers & animations (`a/0/6/5[1016, 1018]`), learnset/egg-move expansions, and **`TM195–TM199` / `TML1` (`a/0/2/5[1687]`)** *(strictly excluding EV/IV editor, Pokémon Center stylist, and overworld catching)* |
| 4 | **Complete OST Patch** | `V26` (`3d741147`, submodule: `patches/nds/upstream/bb2-ost-patch`) | Custom trainer & legendary themes (incl. Gladion + Johto + `-9` STRM) via compacted `swan_sound_data.sdat`, PWT music table (`a/2/4/7`), `AL[4]`, and `OV 36` selector |
| 5 | **Battle Transitions V32.3 (84 Legendary, Mythical & Ultra Beast Cut-Ins)** | `V32.3` by teezgo (`patches/nds/upstream/bb2-transitions-patch`, `shared/transitions.h`, `compat/boundless-b2/src/bb2_transitions.c`) | 84 custom 3D legendary, mythical, and Ultra Beast battle intro cut-ins (`a/1/1/6[310..633]`, `OV 36`, `OV 146` pre-flash skip) covering Gen 1–9 Legendaries, Mythicals, all 6 Regis, and all 11 Ultra Beasts — with native New 3DS parity & 400×240 widescreen support |
| 6 | **Battle Scan** | Native party inspection (`nds/payload/battle_scan.c`) | Hold **L** or **R** when opening **Pokémon / Summary** in battle to inspect the enemy team's typing, stats, moves, items, and abilities |
| 7 | **Enemy Battle AI Policy** | Boundless hooks on native scripts (`nds/payload/battle_ai.c`, `shared/battle_ai_policy.c`) | Difficulty-based move knowledge, hazard-aware switching, immunity eligibility, and damage and Speed prediction on native Boundless/BW2 `a/1/6/9` scripts |
| 8 | **Overworld Encounters & Temperaments** | Ported from `v1.0.9` BPS + `nds/payload/overworld_qol.c` | Roaming wild Pokémon sprites in tall grass chained cleanly into Collection `r30.1`'s wild-battle/Nuzlocke hook, expanded with 7-tier chase/flee/Repel temperaments |
| 9 | **In-Game Jukebox & Custom QoL** | Modular C modules (`nds/payload/`, `nds/overlays/`, `nds/jukebox/`, `shared/`) & `tools/nds/patch_features.py` | **In-Game Jukebox (`242` tracks across `11` categories, catalog originated from BB2 Deluxe Edition by CharizardMT, audited against OST V26)**; **In-Game Strategy Guide Pokédex (`OV 302/298/299/304/296`)**: Habitat-first navigation (drops Unova Dex), unified 5-tab bar (`INFO \| AREA \| MOVES \| CRY \| FORMS`), 2-page live `INFO` (`SELECT` toggles Stats/Abilities/Weaknesses/Interactive Evolutions ↔ Immunities/Resistances/Training & Breeding; `START` cycles forms; `A`/`Y` jump evolutions & multi-branch browser), 4-tab `MOVES` inspector (`LVL \| TM \| EGG \| TUT`), widened `240px` description box with exact font widths & clean tab-fade OAM icons, and self-gated Mega/Regional Pokédex hooks; **Native-BW2 DexNav App & Radar Panel (`a/2/9/6[58..59]`)** searching unseen/uncaught species directly with 0 B permanent Main RAM; **Consolidated Options Menu (`OV 140`)** splitting speed-ups into **`INSTANT UI`** & **`FAST BATTLES`**, hard-locking **Shiny Sparkle, ORAS DexNav Shiny & Shiny Odds** ON (`0x1700`), defaulting **Battle Info HUD** ON, and adding **`OVERWORLD ENC.`**, **`BAG AUTO-SORT`**, **`UI THEME`** (runtime Black 2 / White 2 switcher incl. White 2 3D intro trainer skin picker `a/1/6/8[33..34]`), and **`COLOR THEME`** (8-color BGR555 accent recoloring); **Reusable Battle Held Items**; **Always-On Quick Save (`nds/payload/quick_save.c`)**; **Default QWERTY Name Input Keyboard (`ARM9`/`OV 280`)**; **Post-Capture Full-Party Swap (`nds/payload/capture_swap.c`)**; **Battle Info HUD Redesign & Quick Throw Poké Ball** (9×9 rounded dual-type badges, caught wild foe `[Ball] [Type] Name`, rounded Gen 5 move-select & Double/Triple target-select effectiveness pills, native 4-tier color-coded Battle Bag Capture `%` pills on list cards & detail screen, and Wild Battle Root Menu **Quick Throw Last Used Poké Ball** integrated natively into the top `Infowin` status bar as `(X) <BALL> ×NN  XX%` via `X` or touch); **Hilbert & Hilda Playable Protagonists**; **Battle Party Summary word-wrapping (`OV 287`)**, **Move Relearner 4-move Summary heap fix (`OV 258`)**, **New Game / Save Erase `B2DEXEXT`/`B2DEXNAV` RAM reset**, **Overworld `0xE000` actor save/load exclusion**, **6 vanilla BW2 stability fixes**, **Field Bag (`54→60`) & Town Map (`128→192`) actor fixes**, **`SELECT` Quick Menu** (Portable PC, persistent **Change Season** override, **Fake RTC `Day Cycle: 1h / Real`** [1 real hour = full 24h in-game cycle], **Auto Run**, plus optional **Infinite Repel** unlocked via the Aspertia home Wii), **Difficulty-driven full-game Edge EXP level caps, dynamic Johto Act II Gym scaling, Hidden Grotto 100% respawn & native no-items-in-trainer-battles** (Easy: Level Caps OFF, Switch/Set choice, battle items ON; Normal & Challenge: Full-game Edge EXP Level Caps ON through Unova, Johto & Red + Forced Set + hidden Battle Style row + BW2 native `client->noItemFlag` on human player clients in Trainer battles; `Hook_HiddenGrotto_RespawnChance` guarantees 100% respawn every 256 steps across all 20 Hidden Grottos) |

---

## Prerequisites

- **macOS / Linux** with:
  - `python3` (3.10+)
  - `xdelta3` (`brew install xdelta`)
  - `clang` with `armv5te-none-eabi` target support
  - LLVM binutils: `ld.lld`, `llvm-objcopy`, `llvm-nm`
- **Clean vanilla ROMs** (place locally in gitignored `roms/` and `patches/local/`; never commit):
  - `roms/Pokémon Black 2 (USA, Europe).nds` (`512 MB`, SHA-256 `2e6b2415354aa41471bc7617068dce059a59931bf5c4348a264f8043f297683a`)
  - `roms/Pokémon White 2 (USA, Europe).nds` (`512 MB`, SHA-256 `3e50aec3db401332175a5d2b5fe2a68ac1a05ec63995dba9d1506b1b51837446`)
  - `roms/Pokémon Black (USA, Europe).nds` (`256 MB`, SHA-256 `b9979189d299a0231d01c8885c0d054b706976ffc75427ca59d84e0ce1493034`, for the Hilbert/Hilda assets and all of Pokémon Unwritten’s Act I)

---

## Quick Start

```bash
# 1. Clone the repo, then limit the fetch of each pinned patch to one commit
git clone --filter=blob:none git@github.com:wSedlacek/pokemon-unwritten.git
cd pokemon-unwritten
git submodule update --init --jobs 3 --depth 1 --filter=blob:none

# 2. Set up Python venv (.venv), bootstrap pinned 3DS upstreams, and check environment
make setup
make bootstrap        # optional: only needed for native 3DS builds
make doctor

# 3. Verify all tracked NDS base patches, submodules & 3DS upstream imports
make check-patches
make import-check

# 4. Build untracked intermediate base ROMs from your local vanilla ROMs in roms/
make base-roms

# 5. Fast dev loop (Vol. I + verify + build/handoff.json)
make nds

# 6. Native New 3DS builds, CIA packaging & wireless NSA install
make 3ds-unwritten         # Pokémon Unwritten end to end: NDS -> dual-era pak -> ELF -> CIA
make install-3ds-unwritten # build + install Pokémon Unwritten wirelessly to 3DS via NSA
make 3ds-elf               # incremental Boundless Black 2 3DS resident ELF
make 3ds-cia               # build ELF + fast repackage animated 3D-banner CIA
make 3ds                   # end-to-end NDS -> 3DS ELF -> direct-ROM CIA
make install-3ds           # build + install Boundless Black 2 wirelessly via NSA

# 7. Automated tests & headless parity suites
make ci-nds           # ROM-free ARM5TE syntax check + NDS & Unwritten base unit tests
make ci-3ds           # ROM-free 3DS host tests, Unwritten data checks + CIA recipe validation
make test-nds         # headless libretro melonDS DS smoke suite
make test-3ds         # hidden Azahar 3DS smoke replay suite
make test-parity      # side-by-side NDS <-> 3DS parity tests
make test-web         # Strategy Guide typecheck, lint, unit tests, and build

# 8. Clean public release & website delta replace (always base battle backgrounds)
make release
make release-pages  # prepare a local candidate from clean main
PYTHONPATH=. .venv/bin/python3 tools/unwritten/generate_base_docs.py
```

Follow the [release procedure](docs/operations/00_development.md#publish-the-guide-and-browser-patches-together) to publish a GitHub Release with merged PR notes and trigger Pages.

---

## Emulator, Save & Difficulty Notes

- **Pokémon Unwritten has its own save.** It uses a 2 MiB file in `sdmc:/3ds/pokebw-3ds/unwritten/`. Vol. I saves do not carry over, and DS hardware and melonDS cannot open it.
- Run NDS Vol. I in **Nintendo DS mode** (e.g., melonDS DS mode), **not DSi/TWL mode**. *(Vol. I saves stay forward-compatible across Base updates.)*
- **Choosing Difficulty (New Game):** Difficulty is selected when starting a New Game and tied to the save file (changing difficulty requires starting a New Game; starting a New Game without saving never alters an existing save's difficulty; Memory Link is always enabled and Key System / Unova Link is removed). Easy (Classic Rules: Caps OFF, Shift/Set & Bag items ON), Normal (Shared Edge EXP Caps `13→62 / 66→80→87→90 / 95` with major boss Aces `+1` above cap, Forced Set, No Bag Items in Trainer battles), Challenge (Same shared Edge EXP Caps `13→62 / 66→80→87→90 / 95` so native `+1..+4` bonus levels stay active above your cap [`+1..+4` on boss Aces, up to Lv 99 Red], Forced Set, No Bag Items, 18 bespoke boss rosters).
- **Rename a Pokémon** by opening **Party → Summary** and tapping its nickname on the lower screen. Leave the keyboard blank and tap **OK** to keep the current name.
- **Battle Scan:** Hold **L** or **R** when opening **Pokémon** or **Summary** in battle to inspect an opponent.
- **`SELECT` Quick Menu (Portable PC, Season, Day Cycle, Auto Run & Optional Infinite Repel):** Press **SELECT** while standing idle in the overworld (indoors or outdoors) to access **Portable PC**, **Change Season** (`Auto (DS Clock)` / `Spring` / `Summer` / `Autumn` / `Winter`, saved in your save file and applied on your next area change), **Day Cycle** (`1h` accelerated 24h day/night cycle by default, or `Real` DS clock, without affecting daily events or save timestamps), and **Auto Run**. Toggling **Infinite Repel: ON** at the **Wii console** in your Aspertia City home unlocks the **Infinite Repel** toggle inside the `SELECT` menu (and toggling it back OFF at the Wii hides and disables it).
- **Battle backgrounds:** Native Boundless/BW2 battle backgrounds.

---

## Documentation

- **Documentation Index:** [docs/README.md](docs/README.md)
- **Pokémon Unwritten Trilogy Guide & Architecture:** [docs/unwritten/README.md](docs/unwritten/README.md)
- **Interactive Strategy Guide, National Pokédex & Client-Side Patcher (GitHub Pages PWA):** [unwritten.pokebw.dev](https://unwritten.pokebw.dev/) *(Unified Svelte 5 + Vite + Bun offline PWA in `web/` with 3DS LiveSync LAN/Cloud support and client-side VCDIFF 3DS CIA / NDS ROM patching, fed by ROM assets in `data/guide/guide_assets.zip` + `data/guide/rom_ani.bin`; run `make guide` to rebuild from the ROM, `make web-dev` for live HMR, or `make serve-pages` to preview the production PWA locally)*
- **Player Reference Guides:** [docs/unwritten/reference/README.md](docs/unwritten/reference/README.md) ([Pokémon](docs/unwritten/reference/POKEMON_CHANGES.md), [Moves & Learnsets](docs/unwritten/reference/MOVE_AND_LEARNSET_CHANGES.md), [Wild Encounters](docs/unwritten/reference/WILD_ENCOUNTERS.md), [Items & Marts](docs/unwritten/reference/ITEMS_AND_MARTS.md), [Milestones & Bosses](docs/unwritten/reference/MILESTONES_AND_BOSSES.md), [Level Caps & Prep](docs/unwritten/reference/LEVEL_CAPS_AND_PREP.md), [Battle AI FAQ](docs/unwritten/reference/BATTLE_AI_PLAYER_FAQ.md))
- **NDS Architecture & Patch Matrix:** [docs/nds/ARCHITECTURE.md](docs/nds/ARCHITECTURE.md), [docs/nds/FEATURE_CATALOG.md](docs/nds/FEATURE_CATALOG.md), [docs/nds/AI.md](docs/nds/AI.md), [docs/nds/UPDATING.md](docs/nds/UPDATING.md)
- **Native New 3DS Port Docs:** [docs/3ds/ARCHITECTURE.md](docs/3ds/ARCHITECTURE.md), [docs/3ds/PIPELINE_PORT.md](docs/3ds/PIPELINE_PORT.md), [docs/3ds/ENGINE_FEATURES.md](docs/3ds/ENGINE_FEATURES.md), [docs/3ds/WIDESCREEN_UI.md](docs/3ds/WIDESCREEN_UI.md), [docs/3ds/FEATURE_STATUS.md](docs/3ds/FEATURE_STATUS.md)
- **Design Philosophy, Audits & Research:** [docs/unwritten/reference/DESIGN_PHILOSOPHY.md](docs/unwritten/reference/DESIGN_PHILOSOPHY.md), [docs/unwritten/reference/TEAM_DESIGN_CASE_STUDIES.md](docs/unwritten/reference/TEAM_DESIGN_CASE_STUDIES.md), [docs/unwritten/reference/DIFFICULTY_ANATOMY.md](docs/unwritten/reference/DIFFICULTY_ANATOMY.md), [docs/unwritten/reference/BALANCE_AUDIT.md](docs/unwritten/reference/BALANCE_AUDIT.md), [docs/guide/DESIGN_PRINCIPLES.md](docs/guide/DESIGN_PRINCIPLES.md), [research/README.md](research/README.md) ([Pokémon Legacy Series](research/notes/legacy/README.md), [Unwritten vs. Legacy Comparison](research/notes/legacy/UNWRITTEN_VS_LEGACY_COMPARISON.md))

---

## Credits

- **Story by William Sedlacek and CharizardMT** — Many of the ideas came from CharizardMT. The two writers developed them together over many conversations.
- **magickappy** — *Pokémon Boundless Black 2*
- **B4Ya** — [Community Guide](https://b4yaa.github.io/boundless-black-2/), [Trainer Profile documentation](https://b4yaa.github.io/boundless-black-2/docs/profile/) and [BB2-LiveSync](https://github.com/B4Yaa/BB2-LiveSync). See the [feature catalog](docs/nds/FEATURE_CATALOG.md#strategy-guide-live-sync--companion-inspiration) for the features they inspired.
- **mymicrowaveisdry-web** — *Boundless Black 2 Extra Patch Collection*
- **Background_Border_33 & rep0mancer** — *Boundless Black 2 Definitive Edition* (63 extra moves over Base `v1.1.0`, learnsets & TM195–TM199)
- **teezgo** — *Boundless Black 2 Complete OST Patch (Trainers & Legendaries)* (`2026-12-28`, VIR8) and *Boundless Black 2 Battle Transitions* (`V32.3`, 84 legendary, mythical & Ultra Beast cut-ins)
- **Millennium005** — [*Boundless Black 2 Native PC*](https://github.com/Millennium005/Boundless-Black-2-Native-PC) (`v1.0.27–v1.0.30`). Supplied the six handmade 3D battle stages (Aspertia Lookout, Virbank Gym, Nimbasa Roller Coaster, Plasma Frigate, Giant Chasm / Ghetsis's cave, and Mt. Silver) for DS and New 3DS, the updated layered Mega Evolution animation & roar ported to the 3DS PICA200 renderer, and overworld lighting/atmosphere polish (night glowing lamps/windows, indoor snow suppression, grounded indoor shadows).
- **mnghhub** — [*bb2-hardcore*](https://github.com/mnghhub/bb2-hardcore). Inspired Talk-to-Rematch for beaten generic field trainers (clean-room NDS + 3DS implementation keeping story, gym, healer, and reward NPCs intact without re-enabling line-of-sight ambushes).
- **smoldice** — [*Platinum Reforged*](https://github.com/smoldice/platinum-reforged-anvil). Supplies Sinnoh maps, music, and battle backgrounds reused across Pokémon Unwritten (Sinnoh, Kanto, Johto, and Unova) when built with a local Platinum Reforged ROM.
- **CharizardMT** — *Boundless Black 2 Deluxe Edition* patch. We adapted his [242-track jukebox catalog](shared/jukebox_catalog.h) and its 11 categories for DS and New 3DS. His patch also supplied [130 dialogue and tournament text edits](data/nds/deluxe_dialogue_polish.json) and fixes for truncated Pokédex entries.
- **KarasKoa** — *Boundless Black 2 Hardcore* ([Alpha 1.6 documentation](https://docs.google.com/spreadsheets/d/1uHE3KfQQvRcA8Cb6KaOfgcs6k1xuo2aiUbBLWfw-1fY/edit?gid=18193042#gid=18193042)). Inspired Pokémon Unwritten's symmetric Gym & Elite Four Field Effects (beginning from Virbank's Live Amplifiers, Castelia's Silk Canopy, and Opelucid's Counterweight), stone-based Eeveelutions, and targeted evolution, learnset, and accuracy refinements.
- **Overworld Encounters** ([shared by Background_Border_33](https://www.reddit.com/r/PkmnBoundlessBlack2/comments/1y8s7gt/romhack_author_gave_me_the_ok_to_share_the/)) — *Boundless Black 2 Overworld Encounters*

See the full recursive attribution list (base-hack artists, native 3DS engine upstreams, research sources, tooling, and AI disclosures) on the [Strategy Guide Credits page](https://unwritten.pokebw.dev/credits).
