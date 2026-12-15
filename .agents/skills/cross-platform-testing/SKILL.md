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

`bw2-boundless` and sibling `bw2-3ds` share **one canonical 1 MiB Boundless save collection** (`bw2-3ds/build/save-collection/catalog.json`, auto-discovered from both repos) and run 100% headless, focus-free tests on both platforms.

## 1. End-to-End Iteration Loop (NDS → Handoff → 3DS → Parity)

```sh
# 1. Fast NDS build + verification + output/handoff.json (~15s)
make dev

# 2. Fast headless NDS verification (~3s cached boot)
make test-nds

# 3. Sync output/handoff.json straight into sibling bw2-3ds (rebuilds CIA/debug ELF as needed)
make 3ds-sync SYNC_FLAGS="--rebuild-elf --also-debug"

# 4. Run side-by-side NDS + 3DS parity suite from sibling bw2-3ds
python3 ../bw2-3ds/tools/parity_test.py run route19-overworld
# (or if folder is still named pokebw-3ds: python3 ../pokebw-3ds/tools/parity_test.py run route19-overworld)
```

## 2. Inspecting Parity Outputs

`parity_test.py` writes to `<bw2-3ds>/build/parity/<timestamp>-<suite>/`:
- `nds_sheet.png` — native `256×384` libretro melonDS DS captures
- `3ds_sheet.png` — native `400×240` + `320×240` hidden Azahar 3DS captures
- `parity_report.json` — combined pass/fail status, elapsed times, and links to both detailed reports

Always open both `nds_sheet.png` and `3ds_sheet.png` with `read_file` to confirm UI layout, colors, text wrapping, and gameplay parity.

## 3. On-Demand Conditioned Save & Settings Factory (NDS & 3DS)

Both harnesses integrate `bw2-3ds/tools/save_factory.py` + `bw2-3ds/tools/settings_registry.py` (auto-resealing all block CRC16s + 1 MiB `B2DEXEXT` SHA-256 footers + auto-discovering all 3DS `settings.bin` options from `port_options.c`):

```sh
# List presets and ALL save.sav + auto-discovered 3DS settings.bin keys
.venv/bin/python3 tools/nds_harness.py saves presets
.venv/bin/python3 tools/nds_harness.py saves settings

# Mint a reusable save (+ sidecar 3DS settings.bin) in the shared collection
.venv/bin/python3 tools/nds_harness.py saves make test-8b-lowhp \
  --from boundless-route19-starter --preset low-hp-battle --badges 8 --money 999999 \
  --set ui_theme=w2 --set quick_menu=off --set fps_counter=1

# Or pass conditions/settings inline on any adhoc run (ephemeral, never mutates base save!)
.venv/bin/python3 tools/nds_harness.py adhoc --save boundless-route19-starter \
  --preset rich-tester --set ui_theme=w2 --set quick_menu=off --keys "X,WAIT:60,shot:01_menu"
```

## 4. Parallel Battle Lab & Live RAM Telemetry (`make test-battles`)

Test moves, abilities, items, status, and stat stages rapidly across many parallel NDS battles (`tools/battle_lab.py`):

```sh
# Run all declarative battle cases in parallel (tests/replays/battle_cases.json)
make test-battles BATTLE_FLAGS="--workers 8"

# Run K parallel trials of any move/ability/item interaction on the fly
.venv/bin/python3 tools/battle_lab.py quick \
  --move 409 --ability 89 --foe-hp 500 --repeat 8 --workers 8
```

## 5. Targeted Single-Platform Runs

- **NDS only:** `make test-nds` or `.venv/bin/python3 tools/nds_harness.py adhoc --save <slug> --keys "..."` (see `headless-nds-testing` skill)
- **3DS only:** `make -C <bw2-3ds> test-3ds` or `python3 <bw2-3ds>/tools/replay_harness.py adhoc ...`
- **All parity suites:** `make -C <bw2-3ds> test-parity`
