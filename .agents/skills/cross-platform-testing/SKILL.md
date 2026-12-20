---
name: cross-platform-testing
description: >-
  Run unified headless tests across BOTH Nintendo DS (bw2-boundless via
  libretro melonDS DS) and New Nintendo 3DS (bw2-3ds via hidden Azahar) using
  the shared 1 MiB Boundless save collection, ROM-SHA-cached NDS boot states,
  and side-by-side parity contact sheets. Use whenever verifying features, UI,
  battle mechanics, options, saves, or regressions across NDS and 3DS builds.
---

# Cross-Platform NDS + 3DS Testing (`bw2-boundless` ↔ `bw2-3ds`)

Both repositories share **one canonical 1 MiB Boundless save collection** (`bw2-3ds/build/save-collection/catalog.json`, auto-discovered by both repos and across linked git worktrees) and parallel headless testing harnesses with zero GUI windows, zero focus stealing, and zero host keyboard injection.

## Architecture at a Glance

| Platform | Repo | Runner | Backend | Typical Speed | Output |
|---|---|---|---|---|---|
| **NDS** | `bw2-boundless` | `tools/nds/nds_harness.py` (`tools/nds/headless_nds.py`) | In-process `melondsds_libretro.dylib` | ~12 s fresh / **~3 s cached boot** | `256×384` PNGs + `sheet.png` + RAM reads + `report.json` |
| **3DS** | `bw2-3ds` | `tools/port/replay_harness.py` | Hidden Azahar in isolated XDG sandbox | ~15–25 s (ZL 4× fast-forward) | `400×240` + `320×240` PNGs + `sheet.png` + FPS/overlay telemetry |
| **Both (Parity)** | `bw2-3ds` | `tools/parity_test.py` (`make test-parity`) | Runs NDS + 3DS on identical save | ~20–30 s combined | `build/parity/<ts>-<suite>/{nds_sheet.png,3ds_sheet.png,parity_report.json}` |

## 1. Quick Side-by-Side Parity Runs

From `bw2-3ds`:

```sh
# List paired NDS + 3DS parity suites
python3 tools/parity_test.py list

# Run one parity suite across BOTH NDS and 3DS
python3 tools/parity_test.py run route19-overworld
python3 tools/parity_test.py run castelia-double-battle

# Run all parity suites
make test-parity

# Run only one side while iterating
python3 tools/parity_test.py run route19-overworld --nds-only
python3 tools/parity_test.py run route19-overworld --3ds-only
```

Always inspect **both** `nds_sheet.png` and `3ds_sheet.png` directly with `read_file` to verify visual parity!

## 2. Fast Feature-Iteration Loop (NDS + 3DS Together)

When implementing or fixing a shared feature (e.g., Pokédex Strategy UI, DexNav, Battle Info HUD, Options Menu, Quick Menu, Themes):

1. **Build & test NDS first** in `bw2-boundless` (~15 s build + ~3 s cached NDS test):
   ```sh
   make dev
   make test-nds
   # Or targeted ad-hoc check:
   .venv/bin/python3 tools/nds/nds_harness.py adhoc \
     --save boundless-route19-starter --name check-ui \
     --keys "X,WAIT:60,shot:01_xmenu,SELECT,WAIT:60,shot:02_quick"
   ```
2. **Sync NDS handoff + incremental 3DS build** in `bw2-3ds` (~4–15 s):
   ```sh
   make boundless-sync SYNC_FLAGS="--also-debug"
   # Or from bw2-boundless: make boundless-sync SYNC_FLAGS="--rebuild-elf --also-debug"
   ```
3. **Verify 3DS & side-by-side parity**:
   ```sh
   make test-3ds
   python3 tools/parity_test.py run route19-overworld
   ```

## 3. Shared Save Fixtures & On-Demand Save Factory

Both harnesses resolve saves by slug from `bw2-3ds/build/save-collection/catalog.json` AND support **instant conditioned save creation** (`tools/save_factory.py`) for both `512 KiB` vanilla and `1 MiB` Boundless saves (auto-resealing all block CRC16s + `B2DEXEXT` SHA-256 footers):

```sh
# List cataloged saves, built-in condition presets, and ALL auto-discovered settings
python3 tools/port/replay_harness.py saves list
python3 tools/port/replay_harness.py saves presets
python3 tools/port/replay_harness.py saves settings

# Mint & register a reusable conditioned save + sidecar 3DS settings.bin (works from EITHER repo!)
# Universal `--set key=val` automatically routes to save.sav Config and/or CRC32 settings.bin
# (and automatically discovers ANY new NITRO_OPT_* added to port_options.c!).
python3 tools/port/replay_harness.py saves make test-lowhp-8b \
  --from boundless-route19-starter \
  --preset low-hp-battle --badges 8 --money 999999 \
  --set ui_theme=w2 --set instant_ui=on --set fps_counter=1 --set sprite_style=crisp

# Or apply ephemeral conditions & settings inline on ANY ad-hoc NDS or 3DS run (never mutates base save!):
python3 tools/port/replay_harness.py adhoc --save boundless-route19-starter \
  --preset rich-tester --badges 8 --set ui_theme=w2 --set accent_theme=red --keys "X,WAIT:45,shot:01_menu"

# Same flags work directly in bw2-boundless's NDS harness:
.venv/bin/python3 tools/nds/nds_harness.py adhoc --save boundless-route19-starter \
  --preset postgame-8badges --set ui_theme=w2 --set instant_ui=on --keys "X,WAIT:60,shot:01_menu"

# Pull a live save directly from a real 3DS over NSA
python3 tools/port/replay_harness.py saves pull-nsa <slug> --host <3ds-ip>:8080 --save-dir boundless-b2
```

Built-in presets: `fresh-overworld`, `low-hp-battle`, `rich-tester`, `postgame-8badges`, `white2-theme`, `classic-menu`. Universal `--set key=val` supports every DS/Boundless save setting (`tools/settings_registry.py`) and every 3DS `settings.bin` option auto-parsed from `patches/port/0002-nitro-platform-fs-os-options.patch`. Granular flags: `--zone`, `--tile X,Z`, `--badges`, `--money`, `--item [POCKET:]ID:QTY`, `--flag ID=0|1`, `--var 0x40XX=VAL`, `--full-heal`, `--party-hp SLOT:PCT`, `--party-status SLOT:STATUS`, and `--party-slot SLOT:species=ID:ability=ID:item=ID:moves=M1,M2,M3,M4:level=N:nature=N:ivs=31:max_hp=N:hp=N` (full Gen 5 `pk5` Block A/B/C/D crypto + checksum). Declarative scenarios also accept inline `"save_conditions": { ... }`, `"party_slots": { ... }`, and `"settings": { ... }`.

## 4. Parallel Battle Lab & Live RAM Telemetry (`make test-battles`)

For rapid move, ability, item, and damage testing across many battles in parallel, use `bw2-boundless/tools/nds/battle_lab.py` (also runnable via `make test-battles` from either repo):

```sh
# Run the declarative battle regression suite in parallel across CPU cores
make test-battles BATTLE_FLAGS="--workers 8"

# Run 8 parallel trials of any move/ability/item interaction with live BattleMon RAM telemetry
.venv/bin/python3 ../bw2-boundless/tools/nds/battle_lab.py quick \
  --move 409 --ability 89 --foe-hp 500 --repeat 8 --workers 8
```

Each worker restores a ROM-SHA-cached Turn-1 battle savestate (~10 ms), patches both client & server `BattlePokemonCon` `BattleMon` structs live in DS Main RAM, executes turns headlessly, and logs exact HP deltas, `BattleMonDamageRecord` hits, active conditions/status, stat stages (`-6..+6`), consumed items, and move PP into `build/battle-lab/<timestamp>/report.json`.

## 5. Platform-Specific Gotchas

- **NDS C-Gear Prompt:** Post-C-Gear saves MUST decline C-Gear (`"boot": "cgear_no"`, `DOWN -> A -> A`) in `melondsds_libretro` or Wi-Fi init hangs. Early-game pre-C-Gear saves use `"boot": "continue"`.
- **NDS Boot Savestate Cache:** Stored under `bw2-boundless/build/nds-state-cache/`, keyed by `(rom_sha256[:12], sav_sha256[:12], boot_mode)` with `.rom_sha256` verification — automatically invalidates on any ROM rebuild. Pass `--no-cache` to force a fresh boot.
- **3DS Debug Build Required:** `tools/port/replay_harness.py` requires `make boundless-debug` (or `make resident-debug` for vanilla) so `replay/input-script.txt` and `replay/shots.txt` are compiled in.
- **Never commit anything under `build/`** in either repository.
