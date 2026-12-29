# Native 3DS port & patch stacks

The New Nintendo 3DS port compiles natively to ARM11 (`resident` is the sole canonical runtime; the legacy `app`/classic stage is removed).

## Upstream provenance & patch layering

`upstream.lock` pins exact commits for `ezequiel`, `pokebw2`, and `platinum` (cloned into ignored `build/upstream/` by `make bootstrap`). `tools/port/prepare_project.py` builds a clean workspace under `build/workspaces/` by layering these patch stacks in strict order:

1. `patches/pokebw2/*.patch` — Generic Black 2 / White 2 game decomp fixes and widescreen UI adaptations.
2. `patches/port/*.patch` — 3DS platform, rendering, widescreen, audio, options (`settings.bin`), threading, and resident runtime.
3. `compat/boundless-b2/` — Boundless-specific native C (`src/`) and patch stack (`patches/`), applied when building `--compat boundless-b2`.
4. `compat/unwritten/` — Unwritten on top of `boundless-b2`: `patches` apply before the native sources are copied in, `post_patches` after, because those also edit `bb2_*.c`.

## Non-negotiable invariants

- **Never edit imported upstream files directly.** Always author changes in the owning patch stack and verify `make import-check` stays clean.
- **Clear patch ownership.** In `patches/port/` each file belongs to exactly one patch. Keep `patches/port/`, `patches/pokebw2/`, and `compat/boundless-b2/patches/` cleanly separated so upstream syncs (`upstream-sync` skill) rebase without conflict. Put Boundless-only gameplay/AI/overworld logic in `compat/boundless-b2/src/`, not in generic `patches/pokebw2/`.
- **Zero warnings, enforced.** The 3DS target compiles with `-Werror`. Original-game bugs that corrupt or read stray memory are fixed under `SDK_PORT_3DS` in `patches/pokebw2/0017`; the decompilation's other `BUGFIX` branches change what players see, so turning one on is a gameplay change that needs the NDS side too.
- **Patches are generated.** `tools/port/patch_stack.py` owns their format; `make check-port-patches` rejects a hand edit.
- **Vol. I determines the battle backgrounds.** Public builds keep the base archives. The 3D BACKDROPS setting stays visible and defaults off. It only changes battles with compatible enhanced backgrounds installed. Local HQ builds (`LOCAL_3D_BGS=1`) default it on. The Unwritten base ROM builds on that Vol. I ROM and Unwritten's pak builds on that base ROM (`tools/workspace.py:unwritten_base_rom`), so one `LOCAL_3D_BGS` value flows through all builds. The local mode also overlays gitignored `patches/local/bb2_battle_bg_3d.c` inside `build/workspaces/` and records `"local_3d_bgs": true` in the resident `report.json`; the Unwritten CIA build refuses a pak (`battle_bg_mode`) and ELF that disagree.
- **Black 2 ids mean something else in Unwritten's Act I.** BW1 zones are relocated (raw + 1280), while BW1 scripts keep BW1's script, flag and work numbers. So Boundless native code that keys a table by zone, starts a global script by id, or reads a fixed flag silently misses or misfires in Act I. Map zones through `unwritten_bb2_equivalent_zone`, exempt (or translate) natively started scripts in `unwritten_bw1_runs_script`/`unwritten_bw1_resolve_scrid`, and keep Act I state in the BW1 flag window (`unwritten_bw1_offsets.h`).
- **Single-source options.** Every new 3DS `NITRO_OPT_*` option in `patches/port/0002-nitro-platform-fs-os-options.patch` is auto-discovered by `tools/port/settings_registry.py` and testable via `save_factory.py` (`--set key=val`).
- **CIA packaging always uses `build_cia.py` or, for Unwritten, `build_unwritten_cia.py`.** Never invoke raw `makerom`; `tools/port/build_cia.py` verifies `report.json`, compat RomFS version, animated 3D Kyurem banner fingerprint, 60 FPS HD intro FMVs, and `texcache.bin`.

`compat/boundless-b2/` serves Vol. I and is inherited by Unwritten. Its `version` must match the ELF and RomFS. The recipe identifies the game volume separately through `content_version`, which must appear in the manifest’s `content_versions` list. Unwritten has a separate package, version, title ID and save folder. `tools/unwritten/build_unwritten_cia.py` packages it from its own pak and ELF.

## Deep references

- 3DS port architecture & threading: [`docs/3ds/ARCHITECTURE.md`](../3ds/ARCHITECTURE.md)
- Engine features & widescreen UI: [`docs/3ds/ENGINE_FEATURES.md`](../3ds/ENGINE_FEATURES.md), [`docs/3ds/WIDESCREEN_UI.md`](../3ds/WIDESCREEN_UI.md)
- Patch authoring & upstream sync runbooks: [`.agents/skills/patch-authoring/SKILL.md`](../../.agents/skills/patch-authoring/SKILL.md), [`.agents/skills/upstream-sync/SKILL.md`](../../.agents/skills/upstream-sync/SKILL.md)
