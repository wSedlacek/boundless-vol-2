---
name: headless-nds-testing
description: >-
  Run 100% headless, worktree-isolated Nintendo DS emulator tests for
  bw2-boundless using the declarative NDS harness (tools/nds/nds_harness.py) or
  low-level libretro melonDS DS runner (tools/nds/headless_nds.py). Supports shared
  1 MiB saves from bw2-3ds, ROM-SHA-cached ~3s boot states, labeled contact
  sheets, exact DS touch input, and Main RAM inspection without opening GUI
  windows or stealing focus.
---

# Headless NDS Testing (`tools/nds/nds_harness.py` & `tools/nds/headless_nds.py`)

All automated NDS testing in `bw2-boundless` runs **100% in-process** via `melondsds_libretro.dylib` with zero GUI windows, zero focus stealing, per-PID private temp directories (`build/headless_tmp/`), and read-only `.sav` fixtures. **Never** launch GUI `melonDS.app` or inject macOS `CGEvent` keyboard/mouse events.

## 1. Declarative Scenario & Macro Harness (`tools/nds/nds_harness.py`)

`tools/nds/nds_harness.py` shares the exact same save collection as sibling `bw2-3ds` (`build/save-collection/catalog.json`), auto-bootstraps `melondsds_libretro.dylib` if missing, caches ROM-SHA+save-SHA-bound overworld boot states under `build/nds-state-cache/` (**~12 s fresh boot → ~3 s cached boot**), and generates labeled `sheet.png` contact sheets + `report.json`.

```sh
# List saves from the shared save collection (auto-discovered from bw2-3ds)
.venv/bin/python3 tools/nds/nds_harness.py saves list

# List declarative scenarios (tests/replays/nds_scenarios.json)
.venv/bin/python3 tools/nds/nds_harness.py scenarios list

# Run named scenarios or the smoke suite
make test-nds
.venv/bin/python3 tools/nds/nds_harness.py run nds-route19-overworld
.venv/bin/python3 tools/nds/nds_harness.py run nds-pokedex-strategy
.venv/bin/python3 tools/nds/nds_harness.py run all
.venv/bin/python3 tools/nds/nds_harness.py run --tag smoke --variant enhanced

# One-off ad-hoc macro (buttons, WAIT:frames, touch:x:y[:gap], shot:label)
# Supports inline Save Factory conditions (--preset, --badges, --money, --item, --party-hp, --ui-theme, etc.)!
.venv/bin/python3 tools/nds/nds_harness.py adhoc \
  --save boundless-route19-starter \
  --preset postgame-8badges --ui-theme w2 --set instant_ui=on \
  --name check-menu \
  --keys "X,WAIT:60,shot:01_xmenu,touch:64:48:90,shot:02_pokedex"

# Mint & register a reusable conditioned save in the shared collection (valid for BOTH NDS & 3DS!)
.venv/bin/python3 tools/nds/nds_harness.py saves presets
.venv/bin/python3 tools/nds/nds_harness.py saves settings
.venv/bin/python3 tools/nds/nds_harness.py saves make my-test-save \
  --from boundless-route19-starter --preset low-hp-battle --badges 4 --money 500000 \
  --set ui_theme=w2 --set instant_ui=on --set quick_save=on
```

## 1b. Parallel Battle Lab (`tools/nds/battle_lab.py`)

Run many headless battles simultaneously across CPU cores with live `BattleMon` RAM injection & turn-by-turn telemetry (exact HP deltas, `BattleMonDamageRecord`, status/conditions, stat stages `-6..+6`, ability/item effects, move PP):

```sh
# List and run declarative move/ability battle cases in parallel (tests/replays/battle_cases.json)
.venv/bin/python3 tools/nds/battle_lab.py list
make test-battles BATTLE_FLAGS="--workers 8"

# Run K rapid parallel trials for any move + ability + item interaction
.venv/bin/python3 tools/nds/battle_lab.py quick \
  --move 409 --ability 89 --foe-hp 500 --repeat 8 --workers 8
```

Outputs land under `build/nds-replays/<YYYYMMDD-HHMMSS>-<name>/`:
- `sheet.png` — labeled contact sheet of every captured frame (inspect directly with `read_file`)
- `<label>.png`, `<label>_top.png`, `<label>_bot.png` — native `256×384` dual-screen + `256×192` split PNGs
- `report.json` — ROM/save SHA-256, `boot_cached`, `nonblack_*_pct`, `ram_reads`, and pass/fail assertions

## 2. Low-Level Python Scripting (`tools/nds/headless_nds.py`)

For custom RAM assertions, memory dumps (`0x02000000..0x023FFFFF`), or branching UI logic:

```python
from tools.headless_nds import HeadlessNDS
from tools.nds_harness import boot_into_overworld, resolve_rom, resolve_save, sha256_file

rom = resolve_rom("redux")
_, sav = resolve_save("boundless-route19-starter")
with HeadlessNDS(rom_path=rom, sav_path=sav) as nds:
    boot_into_overworld(nds, rom_sha=sha256_file(rom), sav_sha=sha256_file(sav), mode="continue")
    nds.touch(232, 168, hold=6, gap=60)
    nds.save_screenshot("build/headless_out/01_touch.png")
    raw = nds.read_main_ram(0x02215644, 0x1A)
```

## 3. Critical Gotchas

- **Always rebuild ROM first:** Run `make dev` after editing `src/*.c` or `tools/nds/build_patch.py`. The boot savestate cache automatically invalidates whenever the ROM SHA-256 changes.
- **Boot Mode (`continue` vs `cgear_no`):**
  - Pre-C-Gear early-game saves (`boundless-route19-starter`): use `"boot": "continue"`.
  - Post-C-Gear saves (`boundless-castelia-double`, `boundless-castelia-gym`): MUST use `"boot": "cgear_no"` (`DOWN -> A -> A` to decline C-Gear), otherwise `melondsds_libretro` hangs waiting on Wi-Fi hardware.
- **Console Mode:** Keep `console_mode='ds'` (4 MB DS mode uses built-in FreeBIOS with zero external BIOS/NAND files).
- **Cross-Platform Parity:** To test NDS and 3DS side-by-side on the exact same save, see the `cross-platform-testing` skill.
