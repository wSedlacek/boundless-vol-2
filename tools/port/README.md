# tools/port

Native New 3DS port build, bootstrap, testing, replay, save-inspection, telemetry, deployment, and CIA packaging scripts.
Unwritten's pak and CIA builders live in [`tools/unwritten/`](../unwritten/) and reuse these modules. Shared cross-layer entrypoints (`workspace.py`, `doctor.py`, `testbed.py`, `release_cia.py`) live in [`tools/`](../README.md).

## Bootstrap, Preparation & Build

- `boundless_bridge.py {status,recipe,sync}`: Formal `build/handoff.json` consumer connecting the NDS build pipeline to
  the native 3DS CIA packager with zero manual hash editing (invoked via `make 3ds`, `make 3ds-cia`, and
  `make 3ds-status`; supports `--local-3d-bgs` / `LOCAL_3D_BGS=1` locally without modifying tracked files).
- `bootstrap.py`: Fetch the exact commits pinned in `upstream.lock` into ignored `build/upstream/`. `--shallow` fetches
  only the pinned commits. Refuses dirty
  checkouts or unexpected remotes.
- `import_ezequiel.py --component all --check`: Verify byte-for-byte provenance, file
  modes, and excluded files across all imported upstream components (worktree-aware).
- `prepare_project.py`: Export pinned `pokebw2` sources beneath ignored `build/`, reconstruct the `port/` tree from our
  verified imports, and apply ordered base + optional `--compat` patches (and optional `--local-3d-bgs` overlay inside
  `build/workspaces/`). Provides `sync_prepared_tree()` for byte-diff incremental workspace syncing.
- `build_sdk.py [--game black2|white2|both] [--compat <name>] [--debug] [--clean] [--local-3d-bgs] [--stage resident|core|sdk]`:
  Incremental compiler for the canonical resident PICA200 application (or `core`, `sdk`) using persistent workspaces
  under `build/workspaces/` (pass `--clean` for a fresh build). Automatically uses CPU count for `--jobs` and infers
  `--game` from the compat manifest when `--compat` is given. Records full provenance (including `git_commit` and
  `local_3d_bgs`) in `report.json`, verifies zero required undefined symbols, and requires a strong `NitroPort_HeapFree`
  override.
- `build_artifact.py`: Validate local resident build provenance before packaging or deploying.
- `toolchain.py`: The pinned devkitARM check and the undefined-symbol check shared by the ELF builders.
- `install_toolchain.py`: Move CI's devkitPro container to the library versions pinned in `upstream.lock`.
- `patch_stack.py {checkout,export,check}`: Edit the 3DS patch stacks as git commits and verify that they are canonical
  (`make check-port-patches`).
- `build_resident_test.py`: Build the resident PICA200 pixel-oracle test binary (`make resident-test`).

## Testing, Layout, Telemetry & Reference Verification

- `test_pack.py`: Compile both the imported and patched portable C pack reader with `-Werror` and cross-check against
  synthetic Python-generated `.pak` fixtures (`make test-3ds-host`).
- `check_wide_layout.py PREPARED_SOURCE`: Compile production `PartRuns` against all 109 widescreen layout tables and
  verify canonical column preservation across visible and scrolling rows.
- `check_boundless_animations.py`: Audit Boundless Vol. I/Vol. II move animation coverage directly from an NDS ROM or
  staged `.pak`.
- `run_azahar_test.py BINARY --log LOG --until 'MARKER' (--xdg-root DIR | --sandbox-profile REL) [--window-mode hidden|background|visible] [--window-scale N] [--screenshot PATH] [--cleanup]`: Launch a single isolated
  Azahar test session (default `hidden` with zero on-screen windows, prompt-free exit, and 3DS 5:6 dual-screen aspect ratio),
  capture native + sRGB window screenshots on macOS (even while hidden), and guarantee immediate PID-scoped process cleanup
  on exit. One of `--xdg-root` or `--sandbox-profile` is required (used automatically by `replay_harness.py` and `run_resident_replay.py`)
  to run inside a disposable per-run XDG Azahar sandbox with zero-copy APFS clones so multiple agents/worktrees can execute
  replays simultaneously without touching `~/Library/Application Support/Azahar/`.
- `run_resident_replay.py --save SAVE --script SCRIPT --output build/NEW [--window-mode hidden|background|visible]`: Run a Black 2 debug replay in a disposable per-run Azahar sandbox with an isolated
  save and controlled clock (`--clock`), never mutating the user's host Azahar config or live saves. Supports
  `--screenshot`, `--canonical`, and `--capture-from N --capture-count M` (1–300 frames + `capture.raw.trace.tsv`).
- `replay_harness.py {saves,scenarios,run,adhoc,report}`: Save-collection manager (`build/save-collection/catalog.json`,
  supporting 512 KiB retail, 1 MiB Boundless and 2 MiB Unwritten saves, `saves pull-nsa` from 3DS, `saves bootstrap`, and `saves derive`)
  plus hidden, zero-keyboard, parallel-safe Azahar scenario runner (`tests/replays/scenarios.json`) driven entirely via
  in-emulator `replay/input-script.txt` (with ZL fast-forward) and native `replay/shots.txt` 400×240/320×240 framebuffer
  dumps inside per-run isolated XDG sandboxes (`make test-3ds`).
- `replay_clock.h` / `replay_frames.h`: Shared C headers for controlled replay clock and frame-capture harnesses.
- `make_replay_scene.py --save SAVE --zone ZONE_NAME --tile-x X --tile-z Z --output build/NAME.sav`: Generate an
  isolated synthetic flat-ground UI fixture with matching map/gimmick state and valid cartridge CRCs.
- `save_factory.py`: Derive isolated, CRC- and SHA-256-verified BW2 test saves (512 KiB retail, 1 MiB Boundless and 2 MiB Unwritten)
  with targeted gameplay conditions for NDS and 3DS test harnesses.
- `settings_registry.py`: Data-driven registry for 3DS `settings.bin` (TLV + CRC32) and save-portable config options.
- `otel_tool.py`: OpenTelemetry (`OTLP/JSON v1`) inspector, live 3DS LiveSync telemetry debugger, and collector forwarder.
- `seed_calendar.py`: Validate and seed the Unova-Link Mystery Gift Calendar.
- `build_melonref.py` + `melonref/compare.py` + `melonref/compare_epochs.py`: Build the pinned `melonDS` reference
  runner under `build/refs/melonds/` with read-only input/register/display observers and compare raw captures by fixed
  offset or observed input-call epochs.

## Saves, Deployment & Standalone CIA Packaging

- `save_image.py INPUT [--output NEWFILE]`: Inspect both cartridge save copies and CRCs; optionally migrate legacy
  native padding differences into a new file without modifying the input.
- `audit_save_abi.py ROM ELF --symbols SYMBOLS`: Execute all 73 compiled save-size getters from the clean ROM and
  native ARM ELF to verify ABI equivalence (requires optional `ndspy`, `pyelftools`, `unicorn`).
- `deploy_resident.py --game <black2|white2>`: Validate the current release resident `.3dsx` and install it alongside a
  backed-up, verified save with journaled rollback. Refuses running Azahar instances or stale builds.
- `build_cia_tools.sh DEST`: Build pinned `makerom` and `bannertool` into `build/cia-tools/`.
- `cia_inputs.py`: Validate stock game assets, title identities, and ROM-hack recipes before CIA packaging.
- `build_texcache.py` + `gen_texcache.c`: Build and cache the RomFS pre-xBRZ / pre-swizzled PICA200 texture cache
  (`texcache.bin`).
- `remaster_intro_video.py`: Remaster BW2's 15 fps DS intro FMVs locally from the player's ROM into 400×240 @ 60 fps
  MPEG-1 elementary streams (`.m1v`) for 3DS playback.
- `home_menu_art.py ROM OUT_DIR`: Generate ROM-derived HOME Menu icon and flat banner assets locally under `build/`.
- `banner3d/`: Pure-Python animated 3D Kyurem banner generator (`Black Kyurem` / `White Kyurem` from the player's ROM;
  see [banner3d/README.md](banner3d/README.md)).
- `build_cia.py --rom ROM [--game black2|white2] [--recipe FILE]` / `build_cia.py --repackage [boundless|black2|white2|DIR]`:
  Validate ROM/pack/ELF provenance and package or fast-repackage a standalone HOME Menu `.cia` with animated 3D Kyurem
  banner (official ROM logo + crystalline backdrop + title music chime), 60 FPS HD intro FMVs, pre-xBRZ `texcache.bin`,
  and full SHA-256 `report.json` by default (`--repackage` auto-rebuilds stale `.bnr` files from staged RomFS).
