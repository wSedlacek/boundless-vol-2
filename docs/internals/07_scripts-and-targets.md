# Make targets & tool conventions

## Canonical `Makefile` surface

Default targets always build the clean public configuration (standard 3D backgrounds off by default, resident 3DS runtime, animated 3D banner, HD intro FMVs, pre-xBRZ `texcache.bin`). Pass `LOCAL_3D_BGS=1` **only** for local NDS/3DS dev & hardware install targets.

| Category | Targets | Notes |
| --- | --- | --- |
| Setup & health | `setup`, `bootstrap`, `doctor`, `import-check`, `check-patches`, `base-roms`, `clean` | Run `make doctor` when a build fails unexpectedly. |
| NDS builds | `nds` (`dev`), `rom`, `vol2`, `verify`, `verify-vol2`, `handoff`, `release` | `release` refuses `LOCAL_3D_BGS=1` and emits verified xdeltas. |
| Native 3DS builds | `3ds`, `3ds-elf`, `3ds-debug`, `3ds-cia`, `install-3ds`, `boundless-clean`, `repackage` | Supports `LOCAL_3D_BGS=1` locally without touching tracked files. |
| Vol. II validation | `validate-vol2`, `audit-vol2`, `audit-items`, `audit-design`, `audit-progression`, `refresh-progression` | Never weaken reviewed floors to clear a failure. |
| CI & testing | `ci-nds`, `ci-3ds`, `test-3ds-host`, `test-fast`, `test-nds`, `test-3ds`, `test-parity`, `test-battles`, `test-web` | `test-nds`/`test-3ds`/`test-parity` all invoke `tools/testbed.py`. |
| Strategy Guide & Web | `guide`, `guide-pages`, `web-dev`, `serve-pages`, `release-web`, `release-web-local`, `release-pages` | Only `release-pages` prepares the bundled patches and source receipt required for Pages. |

## Python tool conventions (`tools/`)

- **Worktree-aware discovery:** Always resolve shared local assets (`roms/`, `build/upstream/`, `build/cia-tools/`, `build/save-collection/`, `patches/local/`) via `tools/workspace.py` — never hardcode absolute paths or legacy sibling-repo layouts.
- **Shared primitives over copies:** Testbed logic lives in `tools/testbed.py` (with NDS execution in `tools/nds/nds_harness.py` and 3DS execution in `tools/port/replay_harness.py`). Save inspection/conditioning lives in `tools/port/save_image.py`, `tools/port/save_factory.py`, and `tools/port/settings_registry.py`.
- **Fail closed:** Verify ROM/patch/ELF/banner SHA-256s, NARC counts, and save sizes before writing outputs. Write files atomically (temp file + `replace`) for manifests, catalogs, and staged artifacts.
- **Linting:** CI runs `ruff check --select E9,F63,F7,F82` across `tools/` and `tests/` — keep imports and symbols clean.
