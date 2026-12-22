---
name: patch-authoring
description: >-
  Author, edit, rebase, and verify clean zero-overlap feature patches across
  patches/port/, patches/pokebw2/, and compat/*/patches/ (Vol. I/II and Vol. III), or add new
  3DS options to settings.bin and the in-game Options menu. Use when changing
  game or port C code in the native 3DS port.
---

# Patch Authoring & Adding 3DS Options

All game and 3DS-port source modifications live in ordered, feature-scoped patch stacks applied by `tools/port/prepare_project.py`:

1. `patches/pokebw2/0001..0018` — **explicitly registered** in `PATCHES` inside `tools/port/prepare_project.py` (see `patches/pokebw2/README.md`).
2. `patches/port/0001..0010` — **zero-overlap** feature patches for `3ds_port/` (every modified `port/` file belongs to exactly one patch; see `patches/port/README.md`).
3. `compat/<name>/patches/` (e.g. `compat/boundless-b2/patches/0001..0009`) — optional ROM-hack compatibility patches applied **after** the base stacks, paired with modular `compat/boundless-b2/src/bb2_*.c/h` sources. `compat/boundless-vol3/` extends that package for Vol. III; its README explains when each of its patches applies.

## Fast Incremental Compile Loop

`tools/port/build_sdk.py` keeps a persistent incremental workspace under `build/workspaces/<target>/`. Editing a `compat/boundless-b2/src/*.c` file or regenerating a single patch syncs **only** changed bytes (preserving untouched `.o`/`.d` files), so `make 3ds-elf` / `make 3ds-debug` typically finishes in **~3–6 seconds** instead of a full clean rebuild. Pass `CLEAN=1` (`make 3ds-elf CLEAN=1`) if you need a fresh workspace.

## Patch Editing Workflow

Never hand-edit a `.patch` file. `tools/port/patch_stack.py` builds a git repository with one commit per patch and exports the commits in the canonical diff format:

```sh
export PYTHONPATH=.:tools/port
python3 tools/port/patch_stack.py checkout            # build/patch-stack: upstream, pokebw2, port, boundless-b2, boundless-vol3
cd build/patch-stack
# edit the C files, then fold each edit into the patch that owns the lines
git log --oneline base..HEAD -- <file>
git commit -a --fixup=<sha>
GIT_SEQUENCE_EDITOR=: git rebase -i --autosquash base # resolve conflicts here; downstream patches follow
cd ../..
python3 tools/port/patch_stack.py export              # prints each patch it rewrote
make check-port-patches                               # rebuilds the stack from the tracked files
```

- `checkout` needs a tree path that does not exist yet; pass `--tree` for a second one.
- For a new patch, commit with a `Patch: patches/<stack>/<NNNN-name>.patch` trailer line, export, then register the file (`PATCHES` or the compat manifest) and document it in the stack's README.
- `Project files` and `Compatibility sources` commits hold files copied from `3ds_port/` and `compat/*/src/`. Edit those in the repository, not in the stack.
- Both compat packages share the stack, so also build plain Black 2 / White 2: a line that a compat patch replaces is only compiled there.

## Zero Warnings

The 3DS target builds with `-Werror` and NDS payloads with `-Wall -Wextra -Werror`. Fix a new warning in the patch that adds the line. If the line is upstream's, use `patches/pokebw2/0016` (`lib/`), `0018` (`src/`, `include/`) or the `patches/port/` patch that owns the file. Do not add a `-Wno-*` flag.

## Avoiding Conflicts with `compat/boundless-b2/`

- **Avoid line 1–10 `#include` collisions:** Several Boundless compat patches insert `#include "bb2_*.h"` at the top of game `.c` files (`select_bag_main.c`, `select_party_list_main.c`, `view_input.c`, `report.c`, `intro_command.c`). When adding a 3DS header in a base `patches/pokebw2/` patch to a shared file, place `#if defined(SDK_PORT_3DS) / #include "..." / #endif` right above the usage site or after an untouched anchor further down.
- **Always register new base patches** in `PATCHES` in `tools/port/prepare_project.py` and document them in `patches/pokebw2/README.md` or `patches/port/README.md`.
- **Keep upstream imports pristine:** Never edit files inside `3ds_port/` or `tools/upstream/` directly; verify with `make import-check`.

## Adding a New 3DS Option (`settings.bin` + In-Game Options Menu)

1. **Port option & persistence (`patches/port/0002-nitro-platform-fs-os-options.patch`):**
   - Add `NITRO_OPT_<NAME>` before `NITRO_OPT_COUNT` in `port/nitro/include/nitro_port_options.h` (and any helper getter if needed).
   - Assign a new stable `TAG_<NAME>` and add `{ "key_name", TAG_<NAME>, num_values, default_value }` to `sDefs[]` in `port/nitro/src/port_options.c`. Use `#if defined(WHITE2)` / `#else` if the default depends on ROM version (`port/common.mk` defines `-DBLACK2` or `-DWHITE2`).
2. **Runtime listener (if needed, `patches/port/0008-resident-3ds-runtime-and-threading.patch`):**
   - Wire `OnOptionChanged` and startup init in `port/game/resident/main_3ds.c` if the resident display/compositor must react immediately.
3. **In-game Options menu (`src/app/config/config_panel.c`):**
   - Update **both** `patches/pokebw2/0003-wide-layout-header-and-options-menu.patch` (base B2/W2, 9 rows) **and** `compat/boundless-b2/patches/0009-ui-bag-menus-intro-and-facilities.patch` (appends 5 Boundless rows for 14 rows total / 13 when Battle Style is locked, well within the 20-row `BGRES_256x512` 64-tile BG height cap).
4. **Host unit test (`tests/port/test_options_preference.py`):**
   - Compile `port_options.c` on the host with `-Werror` to test default values, clamping, binary `settings.bin` CRC round-trip persistence, and patch contract assertions.
5. **Verification:** Run `make import-check`, `make test`, build debug & release resident ELFs (`--compat boundless-b2`), and visually verify the Options menu via the `headless-replays` skill.
