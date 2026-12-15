---
name: headless-nds-testing
description: >-
  Run 100% headless, worktree-isolated Nintendo DS emulator tests for Boundless Black 2 Enhanced
  using libretro melonDS DS (tools/headless_nds.py). Use this skill whenever visually verifying
  NDS ROM builds, UI screens, button/touch inputs, overworld/battle behavior, or RAM state in the
  background without opening GUI windows or stealing keyboard/mouse focus.
---

# Headless NDS Testing (Worktree-Isolated)

Always use `tools/headless_nds.py` (driving `melondsds_libretro.dylib` in-process via `ctypes`)
to test NDS ROMs in the background. **Never** launch GUI `melonDS.app`, activate emulator windows,
or inject macOS `CGEvent` keyboard/mouse events via `tools/melon_helper.swift` during automated testing.

## Isolation Guarantees

- **Zero GUI / Zero Focus Stealing:** Pure in-process libretro execution (`melonds_render_mode=software`, video-only).
- **Per-Worktree & Per-PID Isolation:** Every `HeadlessNDS` instance creates a private temp directory under `<worktree>/build/headless_tmp/run_<pid>_<rand>/` for `sys/` and `save/`. Never touches `~/Library/Preferences/melonDS`, `~/Library/Application Support/melonDS`, or shared `/tmp`.
- **Read-Only `.sav` Fixtures:** Source `.sav` files are copied into the private run directory; original fixtures are never mutated.
- **ROM-Hash-Verified Savestates:** `save_state()` writes a `.rom_sha256` sidecar and `load_state()` refuses stale states from earlier ROM builds (preventing old overlay/FAT offsets from running).

## Step 1: Ensure the Libretro Core Exists

The core lives at `build/libretro/melondsds_libretro.dylib` (ignored by git). Bootstrap it atomically if absent:

```bash
.venv/bin/python3 tools/headless_nds.py --ensure-core
```

You can also override the core path with `--core /path/to/melondsds_libretro.dylib` or `HEADLESS_NDS_CORE=...`.

## Step 2: Run Headless CLI Captures

Drive buttons (`A`, `B`, `X`, `Y`, `L`, `R`, `UP`, `DOWN`, `LEFT`, `RIGHT`, `START`, `SELECT`),
exact DS bottom-screen pixel touches (`touch <x:0..255> <y:0..191>`), frame waits (`wait <frames>`),
PNG screenshots (`shot <file.png>`), and ROM-bound savestates (`save_state` / `load_state`):

```bash
.venv/bin/python3 tools/headless_nds.py \
  --rom roms/boundless_black2_enhanced.nds \
  --sav /path/to/fixture.sav \
  --out-dir build/headless_out/my_run \
  wait 320 tap START 1 wait 120 tap A 1 wait 120 tap A 1 wait 240 \
  shot 01_field.png save_state field.state
```

> **Note:** Outputs default to `<worktree>/build/headless_out/pid_<pid>/` if `--out-dir` is omitted. Always keep outputs inside `build/` (never commit PNGs or states).

## Step 3: Script Complex Multi-Screen Flows in Python

For multi-step UI checks, touch interactions, or Main RAM inspection (`0x02000000..0x023FFFFF`),
import `HeadlessNDS` directly:

```python
from tools.headless_nds import HeadlessNDS

with HeadlessNDS(
    rom_path="roms/boundless_black2_enhanced.nds",
    sav_path="/path/to/fixture.sav",
) as nds:
    # Boot from title screen into save
    nds.run_frames(320)
    nds.tap("START")
    nds.run_frames(120)
    nds.tap("A")
    nds.run_frames(120)
    nds.tap("A")          # Continue
    nds.run_frames(240)   # Overworld settled
    nds.save_screenshot("build/headless_out/01_field.png")

    # Example: DS bottom-screen touch at (x=232, y=168)
    nds.touch(232, 168)
    nds.run_frames(60)
    nds.save_screenshot("build/headless_out/02_after_touch.png")

    # Optional: inspect DS Main RAM (e.g. Bb2DexNavState @ 0x02215644)
    raw = nds.read_main_ram(0x02215644, 0x1A)
```

## Step 4: Practical Tips & Gotchas

- **Rebuild = Fresh Boot:** After rebuilding `roms/boundless_black2_enhanced.nds`, always boot fresh from `.sav` (or regenerate `field.state`) so cached FAT/overlay pointers match the new ROM.
- **256×384 Framebuffer:** Screenshots are native 256×384 RGB PNGs (top screen `y=0..191`, bottom touch screen `y=192..383`). Inspect them directly with `read_file`.
- **Non-Black Check:** Use `nds.nonblack_pct('top' | 'bot' | 'both')` to detect accidental black screens or hang states automatically.
- **C-Gear Prompt (MUST choose NO):** In `melondsds_libretro`, answering **YES** to `"Launch C-Gear communications?"` hangs waiting on Wi-Fi hardware. Always choose **NO** and confirm (`DOWN -> A -> A`), then wait ~560 frames for the overworld to finish fading in:

```python
emu.run_frames(700)
emu.tap("A", 6, 150)       # Skip intro
emu.tap("A", 6, 220)       # Title -> Press Start
emu.tap("START", 6, 130)   # Main Menu
emu.tap("A", 6, 140)       # Continue
emu.tap("DOWN", 6, 25)     # C-Gear -> NO
emu.tap("A", 6, 90)        # Confirm NO
emu.tap("A", 6, 560)       # "Some functions restricted -> YES" -> Overworld
```
- **Console Mode (`ds` default):** Keep `console_mode='ds'` (4 MB DS mode uses melonDS DS's built-in FreeBIOS with zero external BIOS/NAND files). `console_mode='dsi'` requires an external DSi NAND image and will fail without one.
