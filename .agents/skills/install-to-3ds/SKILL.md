---
name: install-to-3ds
description: >-
  Package standalone 3DS HOME Menu .cia files (Boundless Vol. I/II from
  build/handoff.json, Unwritten, or vanilla ROMs), fast-repackage existing
  CIAs after ELF changes, install CIAs wirelessly to a real 3DS via NSA
  (Network SD Access), pull hardware logs or saves over NSA, and deploy .3dsx
  builds to local Azahar SDMC. Use when the user asks to install to 3DS, pull
  3DS logs/saves, sync a Boundless ROM update into a CIA, or build/repackage a CIA.
---

# Installing to 3DS, Packaging CIAs, & Pulling NSA Logs

This skill covers packaging `.cia` builds (for **Pokémon Unwritten & Boundless Black 2 Vol. I–II** and vanilla Black 2 / White 2), installing wirelessly onto a real 3DS running **NSA (Network SD Access)**, pulling hardware logs/saves over NSA, and deploying `.3dsx` builds into local Azahar SDMC.

A zero-dependency CLI helper is bundled at [`scripts/nsa_tool.py`](./scripts/nsa_tool.py) for NSA queries, log/save downloads, and wireless CIA installs.

## 1. Building or Repackaging a `.cia`

Animated 3D Kyurem banner (official in-game logo from `a/0/2/6`, crystalline backdrop, and 2.95 s ROM title music chime), 60 FPS HD intro FMVs, and pre-xBRZ `texcache.bin` are all enabled and cached by default.

### Boundless Black 2 CIA (Streamlined Monorepo Defaults)

No manual recipe JSON editing or overlay hash copying is needed:

```sh
# Full end-to-end: rebuild NDS Vol. I + Unwritten base + incremental 3DS resident ELF + 3DS CIA
make 3ds

# Build & install wirelessly to your 3DS via NSA in one command
make install-3ds

# Local-only 3D battle backgrounds (overlays untracked patches/local/bb2_battle_bg_3d.c & battle_bg_3d_ext.py)
make 3ds LOCAL_3D_BGS=1
make install-3ds LOCAL_3D_BGS=1

# Fast CIA sync / repackage when NDS ROM is already built
make 3ds-cia                   # incremental ELF + smart CIA update (~4s repackage if RomFS unchanged)
make 3ds-elf                   # incremental resident ELF only
make 3ds-debug                 # debug resident ELF
make 3ds-status                # check NDS <-> staged 3DS CIA sync status

# Release build pinning cryptographic .xdelta patch stages (always base battle backgrounds)
python3 tools/port/boundless_bridge.py sync --rebuild-elf --xdelta
```

### Pokémon Unwritten CIA

Unwritten is a separate title with its own save, so installing it leaves Vol. I/II in place. It needs clean Pokémon Black in `roms/`.

```sh
make 3ds-unwritten                  # NDS ROMs + pak + ELF + CIA
make install-3ds-unwritten          # the same, then install via NSA
make 3ds-unwritten-cia              # reuse the current Unwritten base ROM
```

### Vanilla Black 2 / White 2 Standalone CIA

```sh
python3 tools/port/build_cia.py --rom /path/to/black2.nds
python3 tools/port/build_cia.py --game white2 --rom /path/to/white2.nds

# Fast ELF/banner repackage after 3DS code edits
python3 tools/port/build_cia.py --repackage black2
python3 tools/port/build_cia.py --repackage white2

# Force-rebuild the 3D banner even if its generator fingerprint matches
python3 tools/port/build_cia.py --repackage boundless --force-banner
```

`--repackage`:
- Automatically resolves the staged RomFS from the main checkout when run inside a linked git worktree (writing the fresh `.bnr`, `.cia`, and `report.json` locally under your worktree's `build/` without mutating symlink targets).
- Verifies that the staged RomFS compat version (via `romfs/compat_version.txt`, `report.json`, and v1.1.0 `boundless_al4.bin` / `boundless_al6.bin`) matches `compat/<id>/manifest.json` — refusing stale RomFS/ELF pairings (e.g. `1.0.10` RomFS with a `1.1.0` ELF) instead of silently packaging corrupted data.
- Checks `banner.generator_sha256`, `title_source`, and `chime_source` against `tools/port/banner3d/` and **automatically regenerates the 3D banner (official ROM logo + crystalline backdrop + title music chime)** from the staged `romfs/*.pak` whenever `tools/port/banner3d/` or art changed (and upgrades legacy flat banners to 3D by default).
- Verifies the resident ELF against `build/project/<target>/resident/report.json` and keeps all `report.json` provenance hashes (`elf_sha256`, `banner_sha256`, `banner`, `cia_sha256`, `cia_size`, `compat_version`) in sync.

Never run raw `makerom` directly, or you risk silently embedding a stale pre-upgrade `.bnr` or a mismatched compat RomFS. `nsa_tool.py install` also verifies the adjacent `report.json` banner fingerprint before uploading and refuses stale 3D banners unless `--allow-stale-banner` is passed.

## 2. Wireless 3DS Install & Log/Save Pull via NSA

When the user opens **NSA (Network SD Access)** on their 3DS (default port `8080`; if a PIN is needed, ask via `request_secret` or let the user provide it):

### Check connection, battery, and free SD space

```sh
python3 .agents/skills/install-to-3ds/scripts/nsa_tool.py info --host <3ds-ip>:8080
```

### Pull 3DS hardware logs, settings, or saves

Game data directories on the 3DS SD card (kept at `/3ds/pokebw-3ds/` for save compatibility):
- Pokémon Unwritten: `/3ds/pokebw-3ds/unwritten/` (same files, 2 MiB `save.sav`)
- Boundless Vol. I/II: `/3ds/pokebw-3ds/boundless-b2/` (`log.txt`, `log_prev.txt`, `settings.bin`, `remaster.txt`, `save.sav`)
- Vanilla Black 2: `/3ds/pokebw-3ds/black2-dev/`
- Vanilla White 2: `/3ds/pokebw-3ds/white2-dev/`

```sh
# List files in the save/log directory
python3 .agents/skills/install-to-3ds/scripts/nsa_tool.py list /3ds/pokebw-3ds/boundless-b2 --host <3ds-ip>:8080

# Pull hardware logs into ignored build/logs/
python3 .agents/skills/install-to-3ds/scripts/nsa_tool.py pull \
  /3ds/pokebw-3ds/boundless-b2/log.txt build/logs/3ds-log.txt --host <3ds-ip>:8080

# Pull a live save directly into the shared replay save collection
python3 tools/port/replay_harness.py saves pull-nsa <slug> --host <3ds-ip>:8080 --save-dir boundless-b2
```

### Install a `.cia` wirelessly onto the 3DS

`nsa_tool.py install` starts a local HTTP server bound to the Mac's LAN IP, enqueues the CIA URL via `POST /api/queue/add`, and polls `GET /api/queue` until installation completes (~4–6 minutes for ~550 MB CIAs over 3DS Wi-Fi; keep running until finished):

```sh
python3 .agents/skills/install-to-3ds/scripts/nsa_tool.py install \
  build/cia-variants/boundless-b2/bb2_vol1.cia \
  --host <3ds-ip>:8080
```

**Important notes:**
- The 3DS must remain on NSA with the screen awake during transfer/install.
- If the HOME Menu banner art/3D model changed and the 3DS still shows a cached banner, delete the title in **System Settings → Data Management** (saves on `sdmc:/3ds/pokebw-3ds/` are never touched) and reinstall.
- Never share or commit generated `.cia`, `.bnr`, `.pak`, `.sav`, or personal console ID0/ID1 paths.

## 3. Deploying `.3dsx` to Local Azahar SDMC

```sh
python3 tools/port/deploy_resident.py --game black2
python3 tools/port/deploy_resident.py --game black2 --source-save /path/to/save.sav
```

## End-to-End Boundless & Unwritten Integration

For a full NDS → 3DS update in the unified monorepo, follow [build-and-verify](../build-and-verify/SKILL.md) and run `make 3ds` (which rebuilds the NDS ROMs, emits `build/handoff.json`, updates the 3DS ELF, and builds the direct-ROM CIA), or `make 3ds-cia` when the NDS ROM is already built.
