# `boundless-b2` Compatibility Package

Isolated native 3DS compatibility package for **Pokémon Boundless Black 2 v1.1.0 Vol. I + Unwritten base** (Vol. I: Boundless AI & Battle Scan, Collection r31, OST 2026-12-22 + In-Game Jukebox, SELECT Quick Menu + Season Override, Hidden Grotto 100% 256-Step Respawn, Quick Save, Bag Auto-Sort, Post-Capture Full-Party Swap, White 2 Intro Trainer Skin Picker, Hilbert & Hilda, Mega Pokédex, Base `v1.1.0` moves/TMs/compatibility & Base level caps without Edge EXP + 3-tier Set/No-Items + Optional Unwritten base with Definitive Edition `v1.1.0.5` Moves/TM195–TM199, Unwritten base ability rules, full-game Edge EXP level caps, `TR3D` 3-tier trainers, Act II Johto dynamic scaling, and Black Tower boss cap clamp).

[Unwritten](../unwritten/README.md) extends this package, so a change here reaches the trilogy as well. Its own title, save and campaign code live in `compat/unwritten/`.

The compatibility package keeps its native code and patches inside `compat/boundless-b2/` so stock Black 2 and White 2 builds stay unchanged. The game reads its data from the supplied patched ROM through NitroFS and the extracted runtime files `boundless_al4.bin`, `boundless_al6.bin`, `boundless_al8.bin`, and `boundless_ost_wild.bin`.

## Supported Features

- **Extended Data & Saves:** 1,547 species, 40 PC boxes, extended Bag/Pokédex/EventWork, TM96–TM199 + HM07 (206 total TMs/HMs via dynamic `bb2_al8_base() + 0x0EA0` / `AL[4] 0x0221417A` 8-byte table & `TML1` `a/0/2/5[1687]`), native HM forgetting, and exact 1 MiB Boundless Black 2 save layout with SHA-256 footer (`boundless-1m`).
- **Overworld & Exploration:** Wild overworld encounters (excluding transient `0xE000` actors from saved field state), same-frame billboard-synced Following Pokémon (`bb2_follower.c`), **Hidden Grotto 100% 256-step respawn**, **`SELECT` Quick Menu** (common script `10091`: Portable PC, persistent **Change Season** override via `EventWork 0x5014` in `Season_GetRealTime`, and Auto Run), and always-on **Quick Save** (skips save animation automatically on 3DS).
- **Battle Engine, AI & Abilities:** Gen 6–9 mechanics, Fairy type, native Boundless battle backgrounds, Boundless battle AI (`bb2_battle_ai.c` + shared `shared/battle_ai_policy.c`, incl. OV 170 op 81 Sap Sipper / sound & bulletproof guards, variable-BP Electro Ball / Gyro Ball / Rage Fist / Body Press / Foul Play, Stealth Rock & Spikes entry-hazard survivability, Eelevate `#312`, Surging Strikes `#818`), **11 deterministic ability upgrades**, Law 12 `TR3D` 3-tier trainer overrides + **Act II Johto dynamic gym scaling** (`tr_1023..1244`) + **Black Tower/White Treehollow Boss cap clamp**, and 3-tier difficulty rules (Easy: Switch + Items + Level Cap OFF; Normal & Challenge: Forced Set + hidden `BATTLE STYLE` row + No Trainer Battle Bag; Vol. I preserves Base BB2 `v1.1.0` level caps without Edge EXP while Unwritten base enables full-game Edge EXP caps through Unova `[13,18,24,30,35,41,47,52,57/62]` and Johto `[66,68,70,72,74,76,78,80,87/90,95,100]` with Flag `0x352B` Johto HoF check and Unwritten base Challenge offsets).
- **UI & Quality of Life:** **Post-Capture Full-Party Swap** (`bb2_capture_swap.c`, native Party Screen mode 18 + Summary + Egg swap support), **Bag Auto-Sort** across Field Bag & Battle Bag (`bb2_bag_autosort.c`, `EventWork 0x50BF` per-pocket preference), **Mega/Primal/Ultra/G-Max Pokédex** (`bb2_mega_pokedex.c`, 130 entries + widened 240px description box), **White 2 Intro Trainer Skin Picker** 3D UI, Party Move Relearner (with HM forgetting + r24 4-move freeze fix), native SCN1 Module 4 Summary screen (`L`/`R` toggles Stats+IV grades vs `BS | EV | IV`), and consolidated scrollable Options menu with bit-exact `pokemon-unwritten` `Config[0]` / `Config[1]` save parity (`UI THEME` bit 11, `BAG AUTO-SORT` bit 14 inv, `OVERWORLD ENC.` bit 15 inv, plus `INSTANT UI`, `BATTLE INFO`, `COLOR THEME`; DS `QUICK SAVE` bit 13 is preserved untouched while 3DS always quick-saves).
- **OST 2026-12-28 Custom Music & In-Game Jukebox:** Expanded trainer & secondary trainer BGM tables (`AL[4]` `0x02222114` + `0x022170A8`), wild legendary/mythical/totem species BGM table (`romfs:/boundless_ost_wild.bin`), native 3DS `VIR8` stereo audio decoder (`src/bb2_vir8_audio.c`) + streamed BGM (`AL[4] 0x02219260`), PWT music (`a/2/4/7`, 89 edits), and persistent Jukebox override (`shared/jukebox_catalog.h`).
- **Boundless Collection r31 Features:** **Organize Boxes** (one-press PC box + party side-by-side, `SELECT` cycles Single → Groups → Held Items → Pokémon Menu, `B` exits immediately), Always-on Battle Info UI (defaults ON; 9×9 rounded `/` diagonal-split type icons, Rotation Battle support, Freeze-Dry/Thousand Arrows/Flying Press/Ring Target/Iron Ball/Air Balloon/Wonder Guard/Mold Breaker/Eelevate immunity math, caught wild `[Ball] [Type] Name` layout, rounded Gen 5 move & target-select effectiveness pills, Gen 5 Poké Ball catch % in battle bag), **Static Re-roll** (`"Meet the Pokémon again?"` → return to field & press `A` for fresh shiny roll), **Fly to 15 Landmarks**, **Mom’s Poké Ball Changer**, Instant Text / HP / EXP bars, Shiny Sparkle + Wild Shiny escape confirmation, DexNav search without catching + ORAS shiny/odds/cap helpers, and opt-in **Nuzlocke Challenge** (dynamic r27/r29.1/r30.1/r31 `AL[6]` layout resolution; skips Set battle style question since Difficulty Mode governs Battle Style).

## Battle move animations

The staged NitroFS pack contains the NDS animation archives. No separate sprite export is needed.

| Archive | Contents |
| --- | --- |
| `a/0/6/5` | Move scripts, B2MA v4 sprite sheets and tracks, and the move routing table in member 1016 |
| `a/0/6/6` | Non-move battle effects, including trainer and ball sequences |
| `a/0/9/4` | Native move backgrounds, with 77 sets of tilemaps, graphics and palettes |
| `a/0/2/1` | Move definitions used to check coverage |

The Vol. I and Unwritten base builds use 263 extended move routes. Of these, 194 select a B2MA wrapper and 69 use existing scripts. There are 205 B2MA resources in the archive, including 11 outside the active move table. Power Trip (681) selects native base 500, script 717 and B2MA member 718. The game reads the table from the ROM at runtime. The original Boundless release has a shorter table at a different offset.

Patch 0007 tags move requests before the battle effect queue and registers VM command `0x100`. The player in `src/bb2_move_animation.c` uses both battle sides, projected battler positions and the NDS frame timing. Widescreen expands the scrolling background layers across the viewport and keeps sprite proportions unchanged. Original move scripts use the shared native battle background layouts in `patches/pokebw2/0007-wide-battle-hud-and-messages.patch`.

Run the following from the project root to check the NDS files and compare them with the staged pack. Each input can also be checked individually. This checks script entry points, asset references, both frame tracks and background resources. Visual verification still requires a replay.

```sh
python3 tools/port/check_boundless_animations.py \
  build/nds/bb2_vol1.nds \
  build/nds/unwritten_base.nds \
  build/cia-variants/boundless-b2/romfs/black2-nitrofs-1.pak
```

## Building a Standalone CIA (Synced via `build/handoff.json`)

The 3DS packaging bridge (`tools/port/boundless_bridge.py`) consumes the NDS layer's `build/handoff.json` build contract directly — **no manual recipe editing or hash copying required**:

```sh
# Check sync status vs build/handoff.json
make 3ds-status

# Pull latest NDS ROM/handoff, compile incremental 3DS ELF, and build the CIA (a fast repackage when only 3DS code changed)
make 3ds-cia

# Full end-to-end: rebuild NDS Vol. I (`make nds`) + incremental 3DS ELF + CIA
make 3ds

# Release provenance mode (decode full .xdelta chain instead of direct verified ROM)
PYTHONPATH=.:tools/port python3 tools/port/boundless_bridge.py sync --rebuild-elf --xdelta
```

Manual recipe builds remain supported via `compat/boundless-b2/recipe.example.json` + `PYTHONPATH=.:tools/port python3 tools/port/build_cia.py --recipe <file> --rom /path/to/Black2.nds`. Unique Title ID `000400000B2D6100` and isolated 1 MiB save directory `sdmc:/3ds/pokebw-3ds/boundless-b2` are preserved for full save compatibility.

## Save Parity

Saves use the exact 1 MiB Boundless Black 2 layout with SHA-256 footer (`boundless-1m`), stored at `sdmc:/3ds/pokebw-3ds/boundless-b2/save.sav` for direct portability with DS and emulator saves.
