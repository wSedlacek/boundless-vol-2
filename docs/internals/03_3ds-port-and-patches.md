# Native 3DS port & patch stacks

The New Nintendo 3DS port compiles natively to ARM11 (`resident` is the sole canonical runtime; the legacy `app`/classic stage is removed).

## Upstream provenance & patch layering

`upstream.lock` pins exact commits for `ezequiel`, `pokebw2`, and `platinum` (cloned into ignored `build/upstream/` by `make bootstrap`). `tools/port/prepare_project.py` builds a clean workspace under `build/workspaces/` by layering three zero-overlap patch stacks in strict order:

1. `patches/port/*.patch` — 3DS platform, rendering, widescreen, audio, options (`settings.bin`), threading, and resident runtime.
2. `patches/pokebw2/*.patch` — Generic Black 2 / White 2 game decomp fixes and widescreen UI adaptations.
3. `compat/boundless-b2/` — Boundless-specific native C (`src/`) and patch stack (`patches/`), applied only when building `--compat boundless-b2`.

## Non-negotiable invariants

- **Never edit imported upstream files directly.** Always author changes in the owning patch stack and verify `make import-check` stays clean.
- **Zero patch overlap.** Keep `patches/port/`, `patches/pokebw2/`, and `compat/boundless-b2/patches/` cleanly separated so upstream syncs (`upstream-sync` skill) rebase without conflict. Put Boundless-only gameplay/AI/overworld logic in `compat/boundless-b2/src/`, not in generic `patches/pokebw2/`.
- **Enhanced backgrounds stay untracked.** Standard 3D backgrounds ship in both volumes and default to off. Passing `--local-3d-bgs` (`LOCAL_3D_BGS=1`) overlays gitignored `patches/local/bb2_battle_bg_3d.c` strictly inside `build/workspaces/` and records `"local_3d_bgs": true` in `build/project/black2-boundless-b2/resident/report.json`.
- **Single-source options.** Every new 3DS `NITRO_OPT_*` option in `patches/port/0002-nitro-platform-fs-os-options.patch` is auto-discovered by `tools/port/settings_registry.py` and testable via `save_factory.py` (`--set key=val`).
- **CIA packaging always uses `build_cia.py`.** Never invoke raw `makerom`; `tools/port/build_cia.py` verifies `report.json`, compat RomFS version, animated 3D Kyurem banner fingerprint, 60 FPS HD intro FMVs, and `texcache.bin`.

The native compatibility package serves both volumes. Its `version` must match the ELF and RomFS. The recipe identifies the game volume separately through `content_version`, which must appear in the manifest’s `content_versions` list.

## Deep references

- 3DS port architecture & threading: [`docs/3ds/ARCHITECTURE.md`](../3ds/ARCHITECTURE.md)
- Engine features & widescreen UI: [`docs/3ds/ENGINE_FEATURES.md`](../3ds/ENGINE_FEATURES.md), [`docs/3ds/WIDESCREEN_UI.md`](../3ds/WIDESCREEN_UI.md)
- Patch authoring & upstream sync runbooks: [`.agents/skills/patch-authoring/SKILL.md`](../../.agents/skills/patch-authoring/SKILL.md), [`.agents/skills/upstream-sync/SKILL.md`](../../.agents/skills/upstream-sync/SKILL.md)
