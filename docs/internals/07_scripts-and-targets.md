# Make targets & tool conventions

## Canonical `Makefile` surface

`make` prints the documented targets, taken from the `##` comments in the `Makefile`: give each new public target one, and no aliases.

Default targets always build the clean public configuration (base battle backgrounds, resident 3DS runtime, animated 3D banner, HD intro FMVs, pre-xBRZ `texcache.bin`). Pass `LOCAL_3D_BGS=1` **only** for local NDS/3DS dev & hardware install targets.

| Category | Targets | Notes |
| --- | --- | --- |
| Setup & health | `setup`, `bootstrap`, `doctor`, `import-check`, `check-patches`, `check-port-patches`, `base-roms`, `clean` | Run `make doctor` when a build fails unexpectedly. |
| NDS builds | `nds`, `rom`, `unwritten-base`, `verify`, `verify-unwritten-base`, `handoff`, `release` | `release` refuses `LOCAL_3D_BGS=1` and emits verified xdeltas. |
| Native 3DS builds | `3ds`, `3ds-elf`, `3ds-debug`, `3ds-cia`, `3ds-status`, `install-3ds`, `repackage` | `CLEAN=1` starts from a fresh workspace. Supports `LOCAL_3D_BGS=1` locally without touching tracked files. |
| Unwritten builds | `3ds-unwritten`, `3ds-unwritten-pak`, `3ds-unwritten-elf`, `3ds-unwritten-debug`, `3ds-unwritten-cia`, `install-3ds-unwritten` | Local packages need the Unwritten base ROM, clean Black, Heartfelt Gold and its maps, Platinum Reforged and the pinned Griseous Platinum story reference. Same `CLEAN=1` and `LOCAL_3D_BGS=1` flags. |
| Campaign validation | `validate-unwritten-base`, `validate-unwritten`, `doctrine-unwritten`, `audit-balance`, `audit-items`, `audit-design`, `audit-progression`, `refresh-progression` | Never weaken reviewed floors to clear a failure. |
| CI & testing | `check`, `lint`, `ci-nds`, `ci-3ds`, `test-3ds-host`, `test-fast`, `test-nds`, `test-3ds`, `test-parity`, `test-battles`, `test-web` | `test-nds`/`test-3ds`/`test-parity` all invoke `tools/testbed.py`. |
| Strategy Guide & Web | `guide`, `guide-pages`, `web-dev`, `serve-pages`, `release-web`, `release-web-local`, `release-pages` | Only `release-pages` prepares the bundled patches and source receipt required for Pages. |

## Python tool conventions (`tools/`)

- **Worktree-aware discovery:** Always resolve shared local assets (`roms/`, `build/upstream/`, `build/cia-tools/`, `build/save-collection/`, `patches/local/`) via `tools/workspace.py` — never hardcode absolute paths or legacy sibling-repo layouts.
- **Shared primitives over copies:** Testbed logic lives in `tools/testbed.py` (with NDS execution in `tools/nds/nds_harness.py` and 3DS execution in `tools/port/replay_harness.py`). Save inspection/conditioning lives in `tools/port/save_image.py`, `tools/port/save_factory.py`, and `tools/port/settings_registry.py`.
- **Fail closed:** Verify ROM/patch/ELF/banner SHA-256s, NARC counts, and save sizes before writing outputs. Write files atomically (temp file + `replace`) for manifests, catalogs, and staged artifacts.
- **Gates:** `make check` runs the CI checks, except the web app and the 3DS builds. Warnings are errors in every build. Fix the code rather than silence one: `tests/port/test_build_guardrails.py` rejects new suppressions.
