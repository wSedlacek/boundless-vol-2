---
name: headless-nds-testing
description: >-
  Run 100% headless, worktree-isolated Nintendo DS emulator tests for
  pokemon-unwritten using the declarative NDS harness (tools/nds/nds_harness.py) or
  low-level libretro melonDS DS runner (tools/nds/headless_nds.py). Supports shared
  1 MiB saves from the native 3DS port, ROM-SHA-cached ~3s boot states, labeled contact
  sheets, exact DS touch input, and Main RAM inspection without opening GUI
  windows or stealing focus.
---

# Headless NDS Testing (`tools/nds/nds_harness.py` & `tools/nds/headless_nds.py`)

All automated NDS testing in `pokemon-unwritten` runs **100% in-process** via `melondsds_libretro.dylib` with zero GUI windows, zero focus stealing, per-PID private temp directories (`build/headless_tmp/`), and read-only `.sav` fixtures. **Never** launch GUI `melonDS.app` or inject macOS `CGEvent` keyboard/mouse events.

## 1. Declarative Scenario & Macro Harness (`tools/testbed.py` / `tools/nds/nds_harness.py`)

`tools/nds/nds_harness.py` is the NDS backend of the unified testbed (`tools/testbed.py`), sharing `tests/replays/scenarios.json`, the shared save collection (`build/save-collection/catalog.json`), `tools/port/save_factory.py`, ROM-SHA+save-SHA-bound overworld boot states under `build/nds/state-cache/` (**~12 s fresh boot → ~3 s cached boot**), and uniform `sheet.png` + `report.json` outputs under `build/replays/nds/`.

```sh
# List saves from the shared save collection
python3 tools/testbed.py saves list

# List declarative NDS scenarios (tests/replays/scenarios.json)
python3 tools/testbed.py scenarios list --platform nds

# Run named scenarios or the smoke suite
make test-nds
python3 tools/testbed.py run boundless-route19-overworld --platform nds
python3 tools/testbed.py run boundless-pokedex-strategy --platform nds
python3 tools/testbed.py run all --platform nds
python3 tools/testbed.py run --platform nds --tag smoke --variant vol1

# One-off ad-hoc macro (buttons, wait:frames, touch:x:y[:gap] or T<x>_<y>, shot:label)
# Supports inline Save Factory conditions (--preset, --badges, --money, --item, --party-hp, --set, etc.)!
python3 tools/testbed.py adhoc --platform nds \
  --save boundless-route19-starter \
  --preset postgame-8badges --set ui_theme=w2 --set instant_ui=on \
  --name check-menu \
  --keys "X,wait:60,shot:01_xmenu,touch:64:48:90,shot:02_pokedex"

# Mint & register a reusable conditioned save in the shared collection (valid for BOTH NDS & 3DS!)
python3 tools/testbed.py saves presets
python3 tools/testbed.py saves settings
python3 tools/testbed.py saves make my-test-save \
  --from boundless-route19-starter --preset low-hp-battle --badges 4 --money 500000 \
  --set ui_theme=w2 --set instant_ui=on --set quick_save=on
```

## 1b. Parallel Battle Lab (`tools/nds/battle_lab.py`)

Run many headless battles simultaneously across CPU cores with live `BattleMon` RAM injection & turn-by-turn telemetry (exact HP deltas, `BattleMonDamageRecord`, status/conditions, stat stages `-6..+6`, ability/item effects, move PP):

```sh
# List and run declarative move/ability battle cases in parallel (tests/replays/battle_cases.json)
uv run --quiet --no-project --python "$(proto -r text bin python)" --with-requirements requirements.txt python tools/nds/battle_lab.py list
make test-battles BATTLE_FLAGS="--workers 8"

# Run K rapid parallel trials for any move + ability + item interaction
uv run --quiet --no-project --python "$(proto -r text bin python)" --with-requirements requirements.txt python tools/nds/battle_lab.py quick \
  --move 409 --ability 89 --foe-hp 500 --repeat 8 --workers 8
```

Outputs land under `build/replays/nds/<YYYYMMDD-HHMMSS>-<name>/`:
- `sheet.png` — labeled contact sheet of every captured frame (inspect directly with `read_file`)
- `<label>.png`, `<label>_top.png`, `<label>_bot.png` — native `256×384` dual-screen + `256×192` split PNGs
- `report.json` — ROM/save SHA-256, `boot_cached`, `nonblack_*_pct`, `ram_reads`, and pass/fail assertions

## 2. Low-Level Python Scripting (`tools/nds/headless_nds.py`)

For custom RAM assertions, memory dumps (`0x02000000..0x023FFFFF`), or branching UI logic:

```python
from tools.nds.headless_nds import HeadlessNDS
from tools.nds.nds_harness import boot_into_overworld, resolve_rom, resolve_save, sha256_file

rom = resolve_rom("unwritten-base")
_, sav = resolve_save("boundless-route19-starter")
with HeadlessNDS(rom_path=rom, sav_path=sav) as nds:
    boot_into_overworld(nds, rom_sha=sha256_file(rom), sav_sha=sha256_file(sav), mode="continue")
    nds.touch(232, 168, hold=6, gap=60)
    nds.save_screenshot("build/headless_out/01_touch.png")
    raw = nds.read_main_ram(0x02215644, 0x1A)
```

## 3. Critical Gotchas

- **Always rebuild ROM first:** Run `make nds` after editing `nds/payload/*.c` or `tools/nds/build_patch.py`. The boot savestate cache automatically invalidates whenever the ROM SHA-256 changes.
- **Boot Mode (`continue` vs `cgear_no`):**
  - Pre-C-Gear early-game saves (`boundless-route19-starter`): use `"boot": "continue"`.
  - Post-C-Gear saves (`boundless-castelia-double`, `boundless-castelia-gym`): MUST use `"boot": "cgear_no"` (`DOWN -> A -> A` to decline C-Gear), otherwise `melondsds_libretro` hangs waiting on Wi-Fi hardware.
- **Console Mode:** Keep `console_mode='ds'` (4 MB DS mode uses built-in FreeBIOS with zero external BIOS/NAND files).
- **Cross-Platform Parity:** To test NDS and 3DS side-by-side on the exact same save, see the `cross-platform-testing` skill.
