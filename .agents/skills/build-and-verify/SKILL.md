---
name: build-and-verify
description: >-
  Build and verify pokemon-unwritten NDS ROMs
  (Boundless Black 2 Vol. I incl. built-in Nuzlocke Challenge, Unwritten base ROM) and the 3DS-only Pokémon Unwritten, emit the
  build/handoff.json build contract for the native 3DS port, sync updates directly into
  3DS CIAs, and run environment diagnostics (make doctor). Use whenever
  compiling ARM9 C payloads, rebuilding NDS ROMs/xdeltas, or syncing to 3DS.
---

# Building & Verifying `pokemon-unwritten`

`pokemon-unwritten` builds a modular ROM hack on top of Pokémon Black 2 (`v1.1.0`) — with the opt-in Nuzlocke Challenge built directly into Vol. I — and emits **`build/handoff.json`** — the formal build contract consumed by the native 3DS port for zero-manual-edit 3DS CIA packaging. Pokémon Unwritten is New 3DS only. Local packages require the Unwritten base ROM, clean Pokémon Black, Heartfelt Gold and its maps, the Griseous Platinum story reference and Platinum Reforged v0.8.2-beta (in `roms/` or via `SINNOH_ROM`) including its battle backgrounds.

## Quick Health Check

```sh
# Check proto/uv + CPython, LLVM/clang, xdelta3, vanilla ROMs, libretro core, handoff.json & the native 3DS toolchain
make doctor
```

## Fast Dev Loop vs Full Release

### Fast Dev Iteration (`~13–18 seconds`, skips slow `-9` xdelta compression)

```sh
# Compile nds/payload/*.c -> build Vol. I -> build Unwritten base ROM -> verify -> emit build/handoff.json
make nds

# Full end-to-end 3DS build (NDS ROM + incremental 3DS resident ELF + 3DS CIA)
make 3ds

# Unwritten end to end (NDS ROMs + dual-era pak + ELF + CIA), or from the current Unwritten base ROM
make 3ds-unwritten
make 3ds-unwritten-cia

# Local-only 3D battle backgrounds (uses untracked patches/local/, never touches tracked files or public handoff.json)
make nds LOCAL_3D_BGS=1
make 3ds LOCAL_3D_BGS=1
make install-3ds LOCAL_3D_BGS=1
```

### Full Release & Website Delta Replace (ALWAYS base battle backgrounds, never local settings)

```sh
# Full public validation + round-trip .xdelta patches + handoff.json (refuses LOCAL_3D_BGS=1)
make release

# Prepare a Pages release from clean committed source. Commit the receipt and patcher bundle together.
make release-pages

# Rebuild Vol. I and II NDS and CIA patches. Unwritten needs clean Black and stays local.
make release-web BASE_URL=https://your-cdn.example.com
make release-web-local        # also replaces chunks in web/public/patcher/releases/ for `make serve-pages`
```

## Granular Targets

```sh
make setup             # Create/refresh .venv with uv + pinned CPython dependencies
make base-roms         # Patch local vanilla Black 2 -> roms/boundless_black2.nds
make payload           # Compile nds/payload + nds/overlays + shared -> build/nds/*.bin
make rom               # Build Vol. I ROM (build/nds/bb2_vol1.nds)
make verify            # Exhaustive ARM9/overlay/NitroFS verification on Vol. I
make unwritten-base              # Compile Unwritten base ROM (build/nds/unwritten_base.nds)
make verify-unwritten-base       # Verify every Unwritten base NARC + Pokédex invariants
make validate-unwritten-base     # Run the doctrine validator against data/unwritten/base/*.json
make validate-unwritten     # Check data/unwritten/*.json and Unwritten's C tables (ROM-free)
make test-unwritten         # Run the Unwritten gate suite (tests/nds/test_unwritten_gates.py)
make handoff           # Emit/refresh build/handoff.json (<0.25s cached)
make check-patches     # Verify tracked upstream patches & submodules match patches/nds/manifest.json
```

## Core Invariants

- **Never commit** `.nds` ROMs, `.sav` files, `output/*.xdelta`, `build/handoff.json`, or anything under `build/`, `roms/`, or `patches/local/`.
- Always run `make verify` (or `make nds` / `make verify-unwritten-base`) after modifying ARM9 payloads (`nds/`, `shared/`), `tools/nds/patch_features.py`, or `tools/nds/build_patch.py`.
- Always rebuild ROMs (`make nds`) **before** running headless NDS tests so `build/nds/unwritten_base.nds` includes your latest payload changes, and before `make 3ds-unwritten-cia` so Unwritten's pak does.
