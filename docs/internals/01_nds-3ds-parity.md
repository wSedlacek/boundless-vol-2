# NDS ↔ 3DS parity

Boundless Black 2 is one game on both Nintendo DS and New Nintendo 3DS. The most common defect in this repo is a gameplay rule, battle/AI fix, overworld behavior, level cap, or save change that lands on NDS (`nds/`) and is missing on native 3DS (`compat/boundless-b2/`) — or vice versa. This page defines the parity contract enforced by `AGENTS.md` and code review.

## Why NDS and 3DS diverge if you are not careful

The native New 3DS port **reads** Boundless data assets from the patched NDS ROM (NitroFS NARCs, Vol. II data, `AL[4]`, `AL[6]`, `AL[8]`, OST audio), but it does **not** execute NDS ARM9 machine code (`AL[7]` or `nds/overlays/`). Every C gameplay, battle, AI, overworld, save, and UI hook in `nds/` runs on 3DS only through its native C implementation in `compat/boundless-b2/` or shared headers in `shared/`.

- **Data-only changes** (`data/vol2/*.json` compiled into Vol. II NARCs): flow to 3DS automatically when rebuilding NDS + `make 3ds`, **only if** no new engine hook or ID table in C is needed.
- **Any code change** (`nds/payload/*.c`, `nds/overlays/*.c`, `nds/include/*.h`, `tools/nds/patch_features.py`, or `compat/boundless-b2/`): MUST ship on **both** NDS and 3DS in the same PR.

## Mandatory same-PR parity

A new gameplay feature, rule adjustment, AI improvement, overworld interaction, save extension, or bug fix ships on **both NDS and 3DS in the same PR**.

A follow-up, "deferred", "later", "separate PR", or "3DS sync later" is **never** a valid reason to leave one platform out. If syncing both platforms makes a PR too large, split the feature vertically (both platforms per slice), never horizontally (NDS now, 3DS later).

## What may stay on one platform

Leaving a platform out requires an explicit reason in the PR's **Surfaces** section, and only these qualify:

- **NDS-only:** ARM5TE assembly trampolines, BLZ/overlay relocation, `tools/nds/build_patch.py` ROM injection mechanics, 35 KB Vol. I payload packing, or melonDS-specific testbed plumbing.
- **3DS-only:** Widescreen (`400×240` / `320×240`) layout, stereoscopic 3D, pre-xBRZ `texcache.bin`, 60 FPS HD intro FMVs, CIA packaging / 3D Kyurem banner, 3DS `settings.bin` hardware options, LiveSync networking, or Azahar/Core-0 threading & GPU capture fixes.
- **Missing feature:** A bug fix to a feature that the other platform genuinely does not have (name the feature and entry point). A *new* gameplay or player-facing feature never uses this reason.

A reason excuses only the platform-bound piece; the rest of the change still ships on both platforms.

## Shared logic goes in `shared/`

Pure rules that do not depend on NDS ARM5TE addresses or 3DS SDK structs belong in `shared/` (e.g., `shared/battle_ai_strategy.h`), compiled directly by both `nds/` and `compat/boundless-b2/`.

- Do not copy-paste new rule tables or helper logic into both `nds/payload/` and `compat/boundless-b2/src/`. Put them in `shared/` first.
- Before fixing a rule on one platform, search `nds/`, `compat/boundless-b2/`, and `shared/` for every copy of that rule. Fix every copy or extract it into `shared/`.

## Subsystem parity map

Use this map whenever editing either side to verify you touched its counterpart:

| Subsystem | NDS (`nds/`) | Native 3DS (`compat/boundless-b2/`) | Shared (`shared/`) |
| --- | --- | --- | --- |
| Level caps, EXP & PML tables | `nds/payload/level_cap.c`, `nds/payload/pml_ext.c` | `src/bb2_pml.c`, `src/bb2_battle.c`, `patches/0004-*` | — |
| Battle engine, moves & abilities | `nds/payload/battle_*.c`, `nds/overlays/vol2_abilities.c` | `src/bb2_battle.c`, `src/bb2_battle_moves.*`, `patches/0007-*` | — |
| Battle AI scoring & opcodes | `nds/payload/battle_ai.c`, `nds/payload/battle_info.c` | `src/bb2_battle_ai.c`, `patches/0007-*` | `shared/battle_ai_strategy.h` |
| Overworld encounters & temperament | `nds/payload/overworld_qol.c`, `nds/include/ow_temperament.h` | `src/bb2_ow_encounters.*`, `src/ow_temperament.h`, `patches/0006-*` | `shared/ow_interact.h` |
| Extended 1 MiB save & TM/HM pockets | `nds/payload/ext_save.c`, `nds/payload/bag_*.c` | `src/bb2_ext_save.*`, `tools/port/save_factory.py` | — |
| Field menus, SELECT menu & UI | `nds/payload/select_menu.c`, `nds/payload/dexnav*.c`, `nds/overlays/pokedex_ext.c` | `src/bb2_*.c`, `patches/0006-*`, `patches/0008-*` | — |
| Local 3D battle backgrounds (untracked) | `patches/local/battle_bg_3d_ext.py` | `patches/local/bb2_battle_bg_3d.c` | Never in tracked files |

## Verifying parity

1. Run ROM-free checks for both sides: `make ci-nds && make ci-3ds`.
2. When editing `compat/boundless-b2/` or `patches/`, compile the 3DS ELF (`make 3ds-elf`) and run `make test-3ds-host`.
3. For gameplay/UI changes, run the unified testbed across both platforms on the exact same save:
   ```sh
   python3 tools/testbed.py run <scenario> --platform both
   # or ad-hoc:
   python3 tools/testbed.py adhoc --platform both --save <slug> --keys "..."
   ```
   Inspect both `nds_sheet.png` and `3ds_sheet.png` before declaring parity done.

## The Surfaces section

Every PR that touches gameplay, engine code, data, save layout, or UI fills in a **Surfaces** section in the PR description with one line each:

- **NDS:** `done` (or why platform-bound exception applies)
- **3DS:** `done` (or why platform-bound exception applies)
- **Shared C (`shared/`):** what moved/changed, or why platform-specific adapters only
- **Save ABI (`boundless-1m`):** `unchanged` or exact synchronized update across NDS, 3DS, and `web/`
- **Web / Strategy Guide:** `done` / `unchanged` (with i18n/doc status)

"N/A", "deferred", or "follow-up PR" is not a valid parity reason.
