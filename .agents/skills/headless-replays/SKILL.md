---
name: headless-replays
description: >-
  Run hidden, zero-keyboard Azahar 3DS replays, manage the shared save collection,
  capture pixel-exact 3DS framebuffer screenshots, and inspect FPS/capture
  telemetry for the native 3DS port. Use whenever verifying 3DS gameplay, UI, widescreen
  layouts, battle effects, options, or performance in emulator without touching
  host keyboard or window focus. (For side-by-side NDS + 3DS verification, see
  the cross-platform-testing skill.)
---

# Headless Azahar Replays & Visual Verification

All automated 3DS emulator verification runs through **`tools/testbed.py --platform 3ds`** / **`tools/port/replay_harness.py`** (or `tools/port/run_resident_replay.py` for raw multi-frame / `melonref` captures). Azahar runs hidden with zero host keyboard injection: button inputs come from in-emulator `replay/input-script.txt` and screenshots are dumped natively by the debug build via `replay/shots.txt` into `shot_*.raw` (400×240 top + 320×240 bottom RGB565), then decoded into PNGs and a `sheet.png` contact sheet.

## Strict Rules

- **NEVER** drive Azahar with `osascript` keyboard events or macOS `screencapture`.
- **NEVER** bypass macOS Gatekeeper if Azahar triggers a malware/verification prompt — stop and ask the user to allow Azahar in **System Settings → Privacy & Security → Open Anyway**.
- **NEVER** commit `.sav` files, ROMs, or anything under `build/`.
- Debug builds are required for `replay/` controls (`shots.txt`, `input-script.txt`, `options.txt`, `remaster.txt`):
  ```sh
  make 3ds-debug        # Vol. I/II
  make 3ds-unwritten-debug   # Unwritten (also needs the staged pak: make 3ds-unwritten-cia)
  # or: python3 tools/port/build_sdk.py --compat boundless-b2 --debug
  # or vanilla:
  python3 tools/port/build_sdk.py --game black2 --debug
  ```

## Save Collection Management

Saves live under ignored `build/save-collection/` indexed by `catalog.json` (automatically shared across linked git worktrees and auto-discovered by the NDS harness for NDS testing). Vanilla saves are `512 KiB`, Boundless Vol. I/II saves are `1 MiB` and Unwritten saves are `2 MiB`. Unwritten only loads a save made in Unwritten.

```sh
# List cataloged saves
python3 tools/port/replay_harness.py saves list

# Import well-known local backup saves (idempotent)
python3 tools/port/replay_harness.py saves bootstrap

# Pull the live save directly from a 3DS running NSA
python3 tools/port/replay_harness.py saves pull-nsa <slug> --host <3ds-ip>:8080 --save-dir boundless-b2

# Add a local save file
python3 tools/port/replay_harness.py saves add <slug> /path/to/save.sav --variant boundless-b2-debug --tags battle,smoke

# Derive a synthetic flat-ground UI fixture at any zone/tile (via make_replay_scene.py)
python3 tools/port/replay_harness.py saves derive <new-slug> --from <base-slug> --zone <ZONE_NAME> --tile-x <X> --tile-z <Z>
```

## Running Named Scenarios

Scenarios are defined in `tests/replays/scenarios.json`.

```sh
# List scenarios
python3 tools/port/replay_harness.py scenarios list

# Run one scenario (hidden, zero-keyboard by default)
python3 tools/port/replay_harness.py run boundless-target-select-info --target boundless-b2-debug
python3 tools/port/replay_harness.py run boundless-route19-overworld --target boundless-b2-debug
python3 tools/port/replay_harness.py run boundless-plasma-dialogue-zl --target boundless-b2-debug

# Run all scenarios, filter by tag, or use the Makefile shortcut
make test-3ds
python3 tools/port/replay_harness.py run all
python3 tools/port/replay_harness.py run --tag smoke

# Print summary from a completed replay directory
python3 tools/port/replay_harness.py report build/replays/<timestamp>-<name>
```

Available `--target` values: `boundless-b2-debug`, `unwritten-debug`, `black2-debug`, `white2-debug`. Window modes default to `--window-mode hidden` (no visible window on screen, zero focus stealing, prompt-free exit via `confirmClose=false` + immediate PID-scoped teardown, and 3DS 5:6 stacked dual-screen geometry). Every replay automatically runs inside its own disposable XDG Azahar sandbox (`XDG_DATA_HOME`, `XDG_CONFIG_HOME`, `XDG_CACHE_HOME` under `build/replays/.sandboxes/`, populated via instant APFS copy-on-write clones), so multiple parallel agents or worktrees can run demos simultaneously without contending on `~/Library/Application Support/Azahar/`, live saves, `qt-config.ini`, or sibling Azahar processes. Set `POKEBW_KEEP_SANDBOX=1` only if you need to inspect a sandbox directory after a run. Pass `--background` (or `--window-mode background`) for an unfocused background window, `--visible` only if the user explicitly asks to watch Azahar on screen, and optional `--window-scale <N>` to scale the 3DS `400×480` dual-screen window.

## Running One-Off Ad-Hoc Replays

### Quick CLI macro (`adhoc`)

```sh
python3 tools/port/replay_harness.py adhoc \
  --save boundless-route19-starter \
  --target boundless-b2-debug \
  --name check-menu \
  --keys "X,WAIT:45,shot:xmenu,DOWN:6,WAIT:15,A,WAIT:90,shot:submenu"
```

Valid script buttons: `A`, `B`, `SELECT`, `START`, `RIGHT`, `LEFT`, `UP`, `DOWN`, `R`, `L`, `X`, `Y`, `ZL`. Use `--zl` to hold `ZL` (4× fast-forward) during `--keys`, or `--no-boot-continue` to skip the automatic FMV → Title → Continue boot sequence.

### Custom Python scenario (with debug `options.txt` / `remaster.txt` overrides)

When you need to test specific debug `options.txt` settings (e.g. `ui_theme 1`, `sprite_style 1`, `fps_counter 1`) or `remaster.txt` flags, call `run_script_scenario` directly:

```python
import sys
sys.path.insert(0, "tools")
import replay_harness as rh

boot = [
    {"wait": 300, "zl": True},
    {"tap": "A", "frames": 8, "gap": 150, "repeat": 8, "zl": True},
    {"wait": 120, "zl": False},
]
scenario = {
    "save": "boundless-route19-starter",
    "target": "boundless-b2-debug",
    "options_text": "fps60 1\nsmooth3d 2\nsprite_style 0\nui_theme 1\n",
    "steps": boot + [
        {"tap": "X", "frames": 8, "gap": 45},
        {"shot": "01_xmenu"},
        {"shot_done": True},
    ],
    "crop": "both",
    "sheet": True,
    "assert": {"no_fatal": True, "min_shots": 1},
}
rep = rh.run_script_scenario("my-check", scenario, hidden=True)
rh.print_report_summary(rep)
```

## Outputs & Visual Verification

Every run writes to `build/replays/<YYYYMMDD-HHMMSS>-<name>/`:
- `sheet.png` — labeled contact sheet of all captured frames (always inspect this image directly!)
- `<label>.png`, `<label>_top.png`, `<label>_bot.png` — full-resolution decoded captures
- `log.txt` — complete `[perf]`, `[gx3d]`, `[capture]`, and overlay telemetry
- `report.json` — parsed metrics and assertion results

## Practical Replay Gotchas

- **Skipping battle intro / Intimidate text safely:** Tap `B` (not `A`) to advance battle intro text boxes. `B` advances text but is a no-op once the first Pokémon's Command Menu (`FIGHT / BAG / POKéMON / RUN`) appears, so it will never accidentally trigger a move.
- **Navigating the X-Menu with D-pad:** The X-Menu opens in touch mode, so the **first** `DOWN` tap activates the cursor at `(0,0)` (`POKéMON`) before subsequent `DOWN`/`RIGHT` taps move it.
- **Interpreting `display FPS p50` when ZL boot is used:** ZL fast-forward intentionally caps display presentation at ~30 FPS so the game thread can run at 180–240+ FPS. If most log windows occurred during boot fast-forward, overall `display p50` can read `29.9` even when steady-state gameplay is locked at `59.9 FPS` (`p50=16.71 ms`). Always inspect the post-boot `[perf] display:` and `[perf] LCD upper intervals` lines in `log.txt`.
- **Avoiding back-to-back Azahar teardown races:** If a replay exits immediately with `captured 0 shots`, check whether a previous Azahar process was still shutting down or whether macOS Gatekeeper blocked launch.

## Multi-Frame Raw Capture & melonDS Reference Diffing

For frame-accurate 2D/3D comparisons against DS reference hardware:

```sh
# Capture N consecutive frames + trace TSV (runs hidden with no window by default; pass --background or --visible to show)
python3 tools/port/run_resident_replay.py --save <path.sav> --script <script.txt> \
  --capture-from 100 --capture-count 60 --output build/replays/raw-check

# Build pinned melonDS reference runner and compare captures
python3 tools/port/build_melonref.py
python3 tools/port/melonref/compare.py <capture_a> <capture_b>
```
