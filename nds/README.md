# NDS ARM9 & Overlay C/ASM Sources (`nds/`)

- **[`nds/Makefile`](Makefile):** Included by the root `Makefile`; compiles `nds/payload/*.c`, `shared/battle_ai_policy.c`, and `nds/overlays/*.c` into `build/nds/*.bin` via `clang -target armv5te-none-eabi` + `ld.lld`.
- **[`nds/payload/`](payload/):** Autoload `AL[7]` C/ASM modules (`battle_scan`, `difficulty_rules`, `overworld_qol`, `quick_save`, `bag_autosort`, `ui_themes`, `mega_pokedex`, `stability_fixes`, `battle_ai`, `battle_info`, `capture_swap`, `bw1_trainers`, `item_restore`, `party_rename`, `trampolines.s`, `linker.ld`).
- **[`nds/overlays/`](overlays/):** Zero-permanent-RAM overlay extensions (`ov140_options`, `pokedex_strategy`, `dexnav_app`, `dexnav_panel`, Layer 2 `unwritten_abilities`).
- **[`nds/include/`](include/):** Shared NDS headers (`bw2_addrs.h`, `dexnav_common.h`, `dexnav_egg_table.h`, `mega_dex_table.h`, `ow_temperament.h`).

These sources build Vol. I for Nintendo DS. The New 3DS campaign also packs an internal ROM built with `make rom unwritten-base`.

For the full memory map and hook table, see [`docs/nds/ARCHITECTURE.md`](../docs/nds/ARCHITECTURE.md).
