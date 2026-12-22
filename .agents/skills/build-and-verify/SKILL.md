---
name: build-and-verify
description: >-
  Build and verify boundless-vol-2 NDS ROMs
  (Vol. I incl. built-in Nuzlocke Challenge, Vol. II), emit the
  build/handoff.json build contract for the native 3DS port, sync updates directly into
  3DS CIAs, and run environment diagnostics (make doctor). Use whenever
  compiling ARM9 C payloads, rebuilding NDS ROMs/xdeltas, or syncing to 3DS.
---

# Building & Verifying `boundless-vol-2`

`boundless-vol-2` builds a modular ROM hack on top of Pokémon Black 2 (`v1.1.0`) — with the opt-in Nuzlocke Challenge built directly into Vol. I — and emits **`build/handoff.json`** — the formal build contract consumed by the native 3DS port for zero-manual-edit 3DS CIA packaging.

## Quick Health Check

```sh
# Check .venv, LLVM/clang, xdelta3, vanilla ROMs, libretro core, handoff.json & the native 3DS toolchain
make doctor
```

## Fast Dev Loop vs Full Release

### Fast Dev Iteration (`~13–18 seconds`, skips slow `-9` xdelta compression)

```sh
# Compile nds/payload/*.c -> build Vol. I -> build Vol. II -> verify -> emit build/handoff.json
make nds

# Full end-to-end 3DS build (NDS ROM + incremental 3DS resident ELF + 3DS CIA)
make 3ds

# Local-only 3D battle backgrounds (uses untracked patches/local/, never touches tracked files or public handoff.json)
make nds LOCAL_3D_BGS=1
make 3ds LOCAL_3D_BGS=1
make install-3ds LOCAL_3D_BGS=1
```

### Full Release & Website Delta Replace (ALWAYS Definitive Edition 3D backgrounds, never local settings)

```sh
# Full public Vol. I + Vol. II validation + round-trip .xdelta patches + handoff.json (refuses LOCAL_3D_BGS=1)
make release

# Prepare a Pages release from clean committed source. Commit the receipt and patcher bundle together.
make release-pages

# Rebuild Vol. I and II NDS and CIA patches. Vol. III needs clean Black and stays local.
make release-web BASE_URL=https://your-cdn.example.com
make release-web-local        # also replaces chunks in web/public/patcher/releases/ for `make serve-pages`
```

## Granular Targets

```sh
make setup             # Create .venv (ndspy, capstone, pillow) and verify LLVM/xdelta3
make base-roms         # Patch local vanilla Black 2 & White 2 -> roms/boundless_black2.nds
make payload           # Compile src/*.c + src/*.s -> build/{payload,ov140_ext,pokedex_ext,dexnav_app,dexnav_panel}.bin
make rom               # Build Vol. I ROM (roms/boundless_black2_vol1.nds)
make verify            # Exhaustive ARM9/overlay/NitroFS verification on Vol. I
make vol2              # Compile Vol. II ROM (build/bb2_vol2.nds)
make verify-vol2      # Verify all 27 Vol. II NARCs + Pokédex invariants
make validate-vol2    # Run 13-Law Doctrine validator against data/vol2/*.json
make test-vol2        # Run pytest/unittest Vol. II gate suite (tests/test_vol2_gates.py)
make handoff           # Emit/refresh build/handoff.json (<0.25s cached)
make check-patches     # Verify tracked upstream patches & submodules match patches/nds/manifest.json
make prune-stale       # Remove stale v1.0.x ROM/xdelta leftovers under build/ and output/
```

## Core Invariants

- **Never commit** `.nds` ROMs, `.sav` files, `output/*.xdelta`, `build/handoff.json`, or anything under `build/`, `roms/`, or `patches/local/`.
- Always run `make verify` (or `make dev` / `make verify-vol2`) after modifying ARM9 payloads (`src/*.c`, `src/*.s`), `tools/nds/patch_features.py`, or `tools/nds/build_patch.py`.
- Always rebuild ROMs (`make dev`) **before** running headless NDS tests so `build/bb2_vol2.nds` includes your latest payload changes.
