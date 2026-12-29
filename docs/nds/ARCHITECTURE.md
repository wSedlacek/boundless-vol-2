# Architecture & Memory Map

Vol. I runs on the DS. The internal Unwritten base adds data for the [New 3DS campaign](../unwritten/README.md). [Native 3DS hooks](../internals/01_nds-3ds-parity.md) implement the shared rules on ARM11.

## 1. ARM9 memory ownership

The [feature registry](../../tools/nds/patch_features.py) defines the autoload ranges and heap sizes. [The patcher](../../tools/nds/build_patch.py) installs them. In the 4 MiB DS memory map a larger allocation in one section can overwrite the next section or starve a field heap.

| Segment | Owner and lifetime |
| --- | --- |
| AL[0]–AL[3] | Original startup sections |
| AL[4]–AL[5] | Boundless code and ITCM extension. The patcher merges the Collection and OST changes and installs entry hooks. |
| AL[6] | Collection. Its zeroed tail holds the permanent payload’s BSS. |
| AL[7] | [Permanent payload](../../nds/payload/linker.ld), then a reserved [ability slot](../../nds/overlays/unwritten_abilities.ld), relocated overworld code and its BSS. |
| AL[8] | Reserved by Vol. I for the [Unwritten base move handlers](../../tools/unwritten/base_definitive_moves.py). |
| AL[9] | [Jukebox](../../nds/jukebox/jukebox_linker.ld) and remaining space before ArenaLo. |

The permanent payload starts at `0x02236C80` and must end by `0x0223F880` (35 KiB). The next 1 KiB belongs to Unwritten abilities. The [AI VM](AI.md#memory-and-lifetime) runs from overlay 170 with a different lifetime. Permanent code cannot retain references into that overlay.

## 2. Hook ownership and verification

The registry lists ARM9 and overlay entry jumps, calls, pointer replacements and byte edits by feature. Use `make rom verify` to inspect the resolved sites for the current build. Run `make unwritten-base verify-unwritten-base` to check the additional layer. [The verifier](../../tools/nds/verify_rom.py) compares the result with the pinned inputs, including unchanged overlay bytes.

The wild encounter gate in overlay 36 must chain through the Collection hook before starting a battle. Skipping that step bypasses the Collection’s tracking. When rebasing, check the relocated call as well as the entry branch.

## 3. NitroFS File Ownership Matrix

All modified NitroFS files are strictly disjoint between suites:

| NitroFS Path | Owner | Purpose |
|---|---|---|
| `a/0/8/6`, `a/2/9/6` | **Boundless Collection `r31` + Native DexNav** | Speed, Battle Info UI, Static Re-roll, Fly to Landmarks, Poké Ball Changer, built-in Nuzlocke; `a/2/9/6[58..59]` replaced by compiled native-BW2 `DXNV` & `DXNP` binaries |
| `a/0/0/2` (entry `2`) | **Battle Scan** | Adds message `0x6C` (`"That's not your Pokémon!"`) |
| `a/0/0/2` (entries `17, 19, 63, 64, 402, 403`) | **Definitive Moves (`v1.1.0.5`)** | Battle message `[264]`, TM names/descriptions (`TM195–TM199`), 63 extra unique move names/descriptions (`64` filled slots over Base `v1.1.0`) |
| `a/0/0/3[479,173]`, `a/0/5/6[1244,856]` | **`SELECT` Quick Menu & Wii Infinite Repel Unlock** | Appends script `10091` & menu text (Portable PC, persistent Change Season, Fake RTC `Day Cycle: 1h / Real`, Auto Run, optional Infinite Repel `0x5011` gated by `0x5017`) and patches the Aspertia home Wii menu (`a/0/5/6[856]`, `a/0/0/3[173]`) with an `Infinite Repel: OFF/ON` unlock toggle (`0x5017`) |
| `a/0/5/6[1231]` | **Fast Pokémon Center** | Five in-place jump/call detours in the shared Nurse script (script 1, length unchanged): talking to the Nurse heals immediately — skips the greeting variants, Yes/No, Poké Ball hand-off animations, "Thank you for waiting" and the farewell bow; keeps the healing-machine jingle, `PokePartyRecoverAll` (Nuzlocke dead-skip intact), the one-time Pokérus notice and a single "We hope to see you again!" line |
| `a/0/1/6`, `a/0/1/8`, `a/0/2/1`, `a/1/2/4` | **Definitive Moves (`v1.1.0.5`)** | TM compatibility (bytes 40..51 only), retained learnset/egg-move expansions, 64 move records beyond Base `v1.1.0` |
| `a/0/2/4` (`1123..1127`), `a/0/2/5` (`1687`), `a/0/6/5` (`1016, 1018`), `a/2/8/2` (`26, 103`), `a/2/8/3` (`0`) | **Definitive Moves (`v1.1.0.5`)** | TM195–TM199 item data, extended TM96–TM199 table (`TML1`), move animation tables (`SCN1`), Shopping Mall Nine TM marts |
| `a/0/9/1`, `a/0/9/2` | **Clean BB2 `v1.1.0` + `TR3D` Stub** | Restored from clean BB2 `v1.1.0` + appended empty `TR3D` stub at `a/0/9/2[1329]` (populated by Unwritten base for all 1,272 trainers × 3 difficulty tiers) |
| `a/1/5/1` (entries `0, 1, 2`) | **3D Backgrounds** | Expands `bgIDs` `22 -> 84`, `modelSets` `48 -> 118`, `pedestalSets` `36 -> 45` |
| `a/1/5/7` (entries `13, 28, 45`) | **Pokédex 5-Tab Bar** | Appends native `32×24` `MOVES` button (`tiles 216..227`, `cell 41/42`, `anim 31/32`) matching `INFO`/`AREA`/`CRY`/`FORMS` |
| `a/1/1/6` (`310..434`), `OV 36`, `OV 146` | **Battle Transitions `V28` (teezgo)** | 125 deduplicated 3D legendary battle intro cut-in assets (35 legendaries: 30 Dragon-slot + 5 Kanto) with `OV 36` dispatcher/timing hooks and `OV 146` pre-flash skip |
| `a/0/0/2` (`54`), `a/0/3/0` (`26..29`), `a/0/3/9` (`98..111`), `a/1/1/6` (`435..438`), `a/1/3/2` (`201..214`), `a/1/6/8` (`35..38`) | **BW1 Protagonists (Hilbert & Hilda)** | Intro BW1/BW2 trainer prompt strings (`[49, 50]`), mini walking sprites, Trainer Card RGCN + 13 rank palettes, Fly 3D BMD0s (shifted past Transitions V28), Xtransceiver portraits + eyes/mouth, and Black 2 / White 2 intro style picker BMD0s |
| `a/1/6/8` (entries `33, 34`) | **White 2 Intro Skin Picker** | Appends White 2 3D UI BMD0 models (`[33]=Boy`, `[34]=Girl`) for the intro trainer skin picker |
| `a/1/6/9` | **Native Enemy AI scripts** | Kept byte-for-byte from the Boundless Collection base; Boundless policy hooks in `nds/payload/battle_ai.c` and `shared/battle_ai_policy.c` supply damage/switch/threat/eligibility on those scripts |
| `a/2/4/7` (fid `594`) | **OST `V26`** | PWT custom music table |
| `swan_sound_data.sdat` (fid `346`) | **OST `V26`** | Rebuilt & deduplicated SDAT sound archive |
| `a/0/0/2`, `a/0/0/3`, `a/0/1/2`, `a/0/1/6`, `a/0/1/8`, `a/0/1/9`, `a/0/2/1`, `a/0/2/4`, `a/0/2/5`, `a/0/5/6`, `a/0/6/5`, `a/0/8/9`, `a/0/9/0`, `a/0/9/1`, `a/0/9/2`, `a/1/2/4`, `a/1/2/6`, `a/1/2/7`, `a/1/6/3`, `a/1/7/6`, `a/2/1/1`, `a/2/5/0`, `a/2/5/3`, `a/2/5/6`, `a/2/5/7`, `a/2/6/1`, `a/2/7/3`, `a/2/8/2`, `a/2/8/3`, `a/2/9/6` | **Unwritten base (Optional — 30 NARCs)** | Data-NARC overhaul plus Unwritten-only ability rules (`nds/overlays/unwritten_abilities*.c` in the [reserved slot](../../nds/overlays/unwritten_abilities.ld) with `OV 167` hooks; Vol. I retains native abilities): curated Mega & Regional Pokédex entries (`a/0/0/2[442, 444, 450, 451, 471]`), Gym/League briefings, Challenge offset normalization (`a/0/1/2`), species/forms, learnsets, evolutions, moves, item prices, `TML1` TM96–TM199, ground items/gifts/Mega-Stone scripts, 128 synced Megas (`a/0/6/5[1017]`), trainers + `TR3D` (`a/0/9/2[1329]`), retyped egg moves (`a/1/2/4`), wild encounters, 35 in-game trades, Unova Pokédex Area Map, 6 sanitized Battle Subway/PWT facility NARCs (`7,136` sets), 20 Hidden Grottos, PokéMarts, and Pokédex Habitat List |

---

## 4. ROM Size & TWL Region Relocation

The patcher reserves space for the NTR filesystem by moving the TWL region to an aligned offset. The actual filesystem size depends on the build.

- Relocated `arm9iOff` (`header[0x1C0]`): `0x1DB83000` → **`0x1F803000`** (`TWL_SHIFT_DELTA = +0x01C80000`)
- Final ROM size (`header[0x210]`): `0x1DBEC400` → **`0x1F86C400`** (`504.42 MB < 512 MB` NDS cartridge limit)
- NDS Header CRC16 (`header[0x15E]`): recomputed via Modbus CRC-16 and asserted by `tools/nds/verify_rom.py`.

---

## 5. In-Game Strategy Pokédex Integration (`OV 302` / `OV 298` / `OV 299` / `OV 304` / `OV 296`)

All in-game Strategy Pokédex code, read-only tables, and BSS scratch buffers live strictly inside **Overlay 302** (appended at `0x021AE5E0` with linker-derived `ramSize` and `bssSize`), consuming **0 bytes of permanent Main RAM** and verified disjoint at build & verify time from all co-resident Pokédex overlays (`OV 296`, `297`, `298`, `299`, `304`, `305`):

- **Habitat-First Navigation (`OV 302`, `OV 299`, `OV 304`)**: Removes the Unova Dex mode completely and defaults Pokédex entry to the **Habitat List** (`mode 2`), leaving only `HABITAT` and `NATIONAL` (with `SELECT` toggling cleanly between them).
- **Widened Description Box & Curated Mega/Regional Entries (`OV 296`, `AL[4]`, `a/0/0/2`)**: Widens `OV 296`'s INFO description `BmpWin[3]` (`0x0219FAF8`) from `224px` to **`240px`** (`x=1, w=30`, symmetric `10px` margins) wrapped using exact Gen 5 font glyph widths; self-gated `AL[4]` hooks (`Hook_Dex_GetFormCount`, `Hook_Dex_RegisterForm`, `Hook_Dex_FormMsgId`) surface curated Mega, Primal, Ultra, Gigantamax, and Regional Pokédex entries (`1,308` ROM entries across `a/0/0/2[442, 444, 450, 451, 471]` in Unwritten base).
- **Unified Bottom NavBar (`OV 298`, `a/1/5/7`)**: Repurposes shortcut button `btn[2]` into a native `32×24` **`MOVES`** tab (`INFO | AREA | MOVES | CRY | FORMS`), dynamically centered for 3-, 4-, and 5-tab configurations (`nav_recenter_visible_tabs`) with clean tab-fade OAM icon handling. Expands `OV 298`'s `GFL_CLGRP` limits at `0x021ABFEC` (`32/32/16 -> 64/48/32` CGR/PLTT/CELLANIM) so native BW2 Type/Category sprites and double-buffered `OV 296` card updates never exhaust VRAM slots.
- **Live Data-Driven `INFO` (2 Pages via `SELECT`) & `MOVES` (4 Tabs) (`nds/overlays/pokedex_strategy.c`)**:
  - Reads live ROM NARCs (`a/0/1/6` Personal with `B2 01` 16-bit extended abilities, all 67 Special + Driftveil/Lentimas/Humilau/Nacrene Move Tutor bits at `0x38..0x4B`, EV Yield, Wild Held Items, Gender Ratio, Egg Groups, Growth Rate & Base EXP; `a/0/1/8` level-up learnsets; `a/0/1/9` evolutions + Eevee's Water Stone → Vaporeon injection; `a/0/2/1` raw move data preserving `acc == 101` always-hit moves; `a/0/2/5[1687]` `TML1` TM01–TM199 + HM01–HM07; `a/0/6/5[1017]` `SCN1` Mega/Primal/Ultra/G-Max records streamed in 540 B chunks; and `a/1/2/4` form-aware Egg moves via a 50-entry `kEggFormTable` verified against `a/2/9/6[58]`).
  - **`INFO` Page 1 / Page 2 (`SELECT` toggle)**: Page 1 shows Base Stats, Catch Rate, Abilities (`[HA]` micro-tag), Weaknesses (`4x`/`2x` with official BW2 `32×12` Type OAM sprites), and Interactive Evolution Line; Page 2 shows `0x` Immunities and all `¼x`/`½x` Resistances (up to 3 rows for 11-resistance types like Steel/Electric) plus Training & Breeding details (`EV Yield`, `Wild Item`, `Gender`, `Egg Group`, `Growth` & `Base EXP`). Pressing `START` toggles alternate/regional forms live on both pages.
  - **`MOVES` 4-Tab Master–Detail Inspector (`LVL | TM | EGG | TUT`)**: Lists Level-Up, TM/HM, Egg, and Move Tutor moves with official BW2 Category (`a/0/8/2[56..58]`) and Type (`a/0/8/2[34..51]`) OAM sprites, live move descriptions, and exact Tutor city names (`Special Tutor`, `Driftveil`, `Lentimas`, `Humilau`, `Nacrene`) in the top banner.
- **Interactive Evolution Lines, Multi-Branch Browser & Unseen-Tab Safety (`kDexPreEvoTable`, `Hook_Dex_ParamGetSpecies`, `Hook_Dex_GetDisplayInfo`)**:
  - `tools/nds/build_patch.py` builds a 1,600-entry reverse pre-evolution table (`kDexPreEvoTable`) directly from live `a/0/1/6` + `a/0/1/9` and injects it into `OV 302` `.rodata`.
  - On `INFO`, pressing **`A`** jumps directly to the next evolution, Mega/G-Max/Primal form, or pre-evolution — displaying the full native `OV 296` Pokédex entry and Footprint while redrawing the authentic **unlit red hexagon** (`DEX_OV296_DrawBall @ 0x0219EA01`) when uncaught.
  - `Hook_Dex_GetDisplayInfo` wraps all 5 `OV 298` calls to `ZukanSave_GetDisplayInfo` (`INFO`, `AREA`, `CRY` sprite/audio, `FORMS`) so switching to `CRY`, `FORMS`, or `AREA` on an unseen jumped evolution always uses valid `(sex, rare, form)` defaults with zero crashes.
  - For 2-target entries, **`Y`** toggles inline; for multi-branch lines with 3+ targets (e.g., Eevee's 8 Eeveelutions + G-Max, Tyrogue, Applin, Charizard), **`Y`** opens a native scrollable Top-Screen **`EVOLUTIONS`** browser (`D-Pad` scrolls, `A` jumps, `B`/`Y` closes while locking `OV 298` nav buttons `0/7/8`).

---

## 6. Build Contract, Native 3DS Sync & Headless Testing Infrastructure

- **Workspace & Handoff Contract (`tools/workspace.py`, `tools/nds/emit_handoff.py`):** `make nds`, `make release`, and `make handoff` emit `build/handoff.json` containing verified ROM/xdelta paths, SHA-256 hashes, and build metadata consumed directly by the native New 3DS port via `make 3ds-cia` and `make 3ds` (and end-to-end 3DS CIA + browser VCDIFF patcher builds via `make release-web` / `tools/release_cia.py`). Run `make doctor` (`tools/doctor.py`) to check toolchain, vanilla ROMs, libretro core, handoff status, and 3DS build readiness.
- **Declarative Headless NDS Harness (`tools/nds/nds_harness.py`, `tools/nds/headless_nds.py`, `tests/replays/scenarios.json`):** Runs `melondsds_libretro.dylib` strictly in-process in 4 MB DS mode with per-PID temp directories under `build/headless_tmp/`, zero GUI windows, zero host input injection, shared 1 MiB Boundless saves, ROM-SHA-cached boot savestates (~12 s fresh → ~3 s cached), Save Factory / Settings Registry conditioning, and labeled `sheet.png` contact sheets (`make test-nds`).
- **Parallel Battle Lab (`tools/nds/battle_lab.py`, `tests/replays/battle_cases.json`):** Runs parallel headless battle regressions across CPU cores (`ProcessPoolExecutor`) using ROM-SHA-cached Turn-1 battle savestates, live `BattleMon` Main RAM patching, dynamic `OV 167` `BattleEventItem` ability & held-item handler hot-swapping, and structured turn-by-turn damage/status/stage/PP telemetry (`make test-battles`).

---

## 7. Two-Layer Modularity & Mode Discipline

- **Vol. I (`build/nds/bb2_vol1.nds`)** owns all engine, QoL, visual, audio, and built-in opt-in Nuzlocke Challenge changes while preserving Base BB2 `v1.1.0` moves, TMs, learnsets, egg moves, TM compatibility, level caps (no Edge EXP), and abilities verbatim (with zero EV/IV editor, zero Pokémon Center NPCs, zero overworld catching, zero Level Cap row in Options).
- **Unwritten base (`build/nds/unwritten_base.nds`)** stacks cleanly on top of Vol. I via Definitive Edition `v1.1.0.5` moves/TM195–199 (populating the reserved `AL[8]` slot + `AL[4]`/`AL[5]`/`OV 167` hooks), 30 data NARCs, and the reserved Unwritten-only ability payload slot with `OV 167` hooks, keeping all gameplay/move/balance rules cleanly decoupled from Vol. I engine hooks.
- **Unwritten** adds no NDS layer. It packs the Unwritten base ROM for New 3DS ([docs/unwritten](../unwritten/README.md)), so NitroFS changes here reach it while ARM9 and overlay changes need their native port.
