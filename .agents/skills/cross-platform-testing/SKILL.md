---
name: cross-platform-testing
description: >-
  Run unified headless tests across BOTH Nintendo DS (pokemon-unwritten via
  libretro melonDS DS) and New Nintendo 3DS (the native port via hidden Azahar) using
  the shared 1 MiB Boundless save collection, ROM-SHA-cached NDS boot states,
  and side-by-side parity contact sheets. Use whenever verifying features, UI,
  battle mechanics, options, saves, or regressions across NDS and 3DS builds.
---

# Cross-Platform NDS + 3DS Testing (`tools/testbed.py`)

NDS and 3DS share **one unified testbed** (`tools/testbed.py`), **one scenario catalog** (`tests/replays/scenarios.json`), **one step DSL** (`boot`, `wait`, `tap`, `hold`, `touch`, `shot`, `shot_range`, `repeat`), **one save collection & conditioning pipeline** (`build/save-collection/catalog.json` + `tools/port/save_factory.py`), and **one `report.json` + contact-sheet schema**, with zero GUI windows, zero focus stealing, and zero host keyboard injection.

## Architecture at a Glance

| Platform | Entrypoint | Backend | Typical Speed | Output |
|---|---|---|---|---|
| **NDS** | `tools/testbed.py --platform nds` (`make test-nds`) | `tools/nds/nds_harness.py` (in-process `melondsds_libretro.dylib`) | ~12 s fresh / **~3 s cached boot** | `build/replays/nds/<ts>-<name>/{sheet.png,report.json}` |
| **3DS** | `tools/testbed.py --platform 3ds` (`make test-3ds`) | `tools/port/replay_harness.py` (hidden Azahar sandbox) | ~15–25 s (ZL 4× fast-forward) | `build/replays/3ds/<ts>-<name>/{sheet.png,report.json}` |
| **Both (Parity)** | `tools/testbed.py --platform both` (`make test-parity`) | Runs NDS + 3DS on identical scenario & save | ~20–30 s combined | `build/parity/<ts>-<name>/{nds_sheet.png,3ds_sheet.png,parity_report.json}` |

## 1. Quick Side-by-Side Parity & Platform Runs

```sh
# List all scenarios (filter with --platform nds|3ds|both or --tag)
python3 tools/testbed.py scenarios list
python3 tools/testbed.py scenarios list --platform both

# Run one dual-platform scenario across BOTH NDS and 3DS
python3 tools/testbed.py run boundless-route19-overworld --platform both
python3 tools/testbed.py run boundless-target-select-info --platform both

# Run all parity / smoke suites via Make
make test-nds       # NDS smoke suite
make test-3ds       # 3DS smoke suite
make test-parity    # Side-by-side NDS + 3DS parity suite

# Run only one side while iterating (aliases like route19-overworld also work)
python3 tools/testbed.py run route19-overworld --platform nds
python3 tools/testbed.py run route19-overworld --platform 3ds
```

Always inspect **both** `nds_sheet.png` and `3ds_sheet.png` directly with `read_file` to verify visual parity!

## 2. Fast Feature-Iteration Loop (NDS + 3DS Together)

When implementing or fixing a shared feature (e.g., Pokédex Strategy UI, DexNav, Battle Info HUD, Options Menu, Quick Menu, Themes):

1. **Build & test NDS first** (~15 s build + ~3 s cached NDS test):
   ```sh
   make nds
   make test-nds
   # Or targeted ad-hoc check (identical macro syntax works on nds, 3ds, or both!):
   python3 tools/testbed.py adhoc --platform nds \
     --save boundless-route19-starter --name check-ui \
     --keys "X,wait:60,shot:01_xmenu,SELECT,wait:60,shot:02_quick"
   ```
2. **Sync NDS + incremental 3DS debug build** (~4–15 s):
   ```sh
   make 3ds-cia SYNC_FLAGS="--also-debug"
   ```
3. **Verify 3DS & side-by-side parity**:
   ```sh
   make test-3ds
   python3 tools/testbed.py run boundless-route19-overworld --platform both
   ```

## 3. Shared Save Fixtures & On-Demand Save Factory

All save management runs through `python3 tools/testbed.py saves ...` (backed by `tools/port/save_factory.py` for both `512 KiB` vanilla and `1 MiB` Boundless saves):

```sh
# List cataloged saves, built-in condition presets, and ALL auto-discovered settings
python3 tools/testbed.py saves list
python3 tools/testbed.py saves presets
python3 tools/testbed.py saves settings

# Mint & register a reusable conditioned save + sidecar 3DS settings.bin
python3 tools/testbed.py saves make test-lowhp-8b \
  --from boundless-route19-starter \
  --preset low-hp-battle --badges 8 --money 999999 \
  --set ui_theme=w2 --set instant_ui=on --set fps_counter=1 --set sprite_style=crisp

# Apply ephemeral conditions & settings inline on ANY ad-hoc NDS, 3DS, or parity run:
python3 tools/testbed.py adhoc --platform both --save boundless-route19-starter \
  --preset rich-tester --badges 8 --set ui_theme=w2 --keys "X,wait:45,shot:01_menu"

# Pull a live save directly from a real 3DS over NSA
python3 tools/testbed.py saves pull-nsa --id <slug> --host <3ds-ip>:8080 --save-dir boundless-b2   # or unwritten
```

Built-in presets: `fresh-overworld`, `low-hp-battle`, `rich-tester`, `postgame-8badges`, `white2-theme`, `classic-menu`. Universal `--set key=val` supports every DS/Boundless save setting (`tools/port/settings_registry.py`) and every 3DS `settings.bin` option auto-parsed from `patches/port/0002-nitro-platform-fs-os-options.patch`. Granular flags: `--zone`, `--tile X,Z`, `--badges`, `--money`, `--item [POCKET:]ID:QTY`, `--flag ID=0|1`, `--var 0x40XX=VAL`, `--full-heal`, `--party-hp SLOT:PCT`, `--party-status SLOT:STATUS`, and `--party-slot SLOT:species=ID:ability=ID:item=ID:moves=M1,M2,M3,M4:level=N:nature=N:ivs=31:max_hp=N:hp=N` (full Gen 5 `pk5` Block A/B/C/D crypto + checksum). Declarative scenarios also accept inline `"save_conditions": { ... }`, `"party_slots": { ... }`, and `"settings": { ... }`.

## 4. Parallel Battle Lab & Live RAM Telemetry (`make test-battles`)

For rapid move, ability, item, and damage testing across many battles in parallel, use `tools/nds/battle_lab.py` (or `make test-battles`):

```sh
# Run the declarative battle regression suite in parallel across CPU cores
make test-battles BATTLE_FLAGS="--workers 8"

# Run 8 parallel trials of any move/ability/item interaction with live BattleMon RAM telemetry
uv run --quiet --no-project --python "$(proto -r text bin python)" --with-requirements requirements.txt python tools/nds/battle_lab.py quick \
  --move 409 --ability 89 --foe-hp 500 --repeat 8 --workers 8
```

Each worker restores a ROM-SHA-cached Turn-1 battle savestate (~10 ms), patches both client & server `BattlePokemonCon` `BattleMon` structs live in DS Main RAM, executes turns headlessly, and logs exact HP deltas, `BattleMonDamageRecord` hits, active conditions/status, stat stages (`-6..+6`), consumed items, and move PP into `build/nds/battle-lab/<timestamp>/report.json`.

## 5. Platform-Specific Gotchas

- **Unwritten is 3DS only.** Use `--platform 3ds --target unwritten-debug` after `make 3ds-unwritten-debug 3ds-unwritten-cia`. It needs a save made in Unwritten ([details](../../../docs/internals/06_testing.md#unwritten)). When a shared change must hold in Unwritten, run parity on Vol. I first, then check Unwritten.
- **NDS C-Gear Prompt:** Post-C-Gear saves MUST decline C-Gear (`"boot": "cgear_no"`, `DOWN -> A -> A`) in `melondsds_libretro` or Wi-Fi init hangs. Early-game pre-C-Gear saves use `"boot": "continue"`.
- **NDS Boot Savestate Cache:** Stored under `build/nds/state-cache/`, keyed by `(rom_sha256[:12], sav_sha256[:12], boot_mode)` — automatically invalidates on any ROM rebuild. Pass `--no-cache` to force a fresh boot.
- **3DS Debug Build Required:** 3DS testbed runs require `make 3ds-debug` (or `make resident-debug` for vanilla) so `replay/input-script.txt` and `replay/shots.txt` are compiled in.
- **Never commit anything under `build/`.**
