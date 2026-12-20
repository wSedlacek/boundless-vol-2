---
name: build-and-verify
description: >-
  Build and verify bw2-boundless (formerly boundless-black2-enhanced) NDS ROMs
  (Layer 1 Base Enhanced incl. built-in Nuzlocke Challenge, Layer 2 Redux), emit the
  build/handoff.json build contract for bw2-3ds, sync updates directly into
  bw2-3ds CIAs, and run environment diagnostics (make doctor). Use whenever
  compiling ARM9 C payloads, rebuilding NDS ROMs/xdeltas, or syncing to 3DS.
---

# Building & Verifying `bw2-boundless`

`bw2-boundless` builds a 2-layer modular ROM hack on top of Pokémon Black 2 (`v1.1.0`) — with the opt-in Nuzlocke Challenge built directly into Layer 1 — and emits **`build/handoff.json`** — the formal build contract consumed by sibling `bw2-3ds` for zero-manual-edit 3DS CIA packaging.

## Quick Health Check

```sh
# Check .venv, LLVM/clang, xdelta3, vanilla ROMs, libretro core, handoff.json & sibling bw2-3ds
make doctor
```

## Fast Dev Loop vs Full Release

### Fast Dev Iteration (`~13–18 seconds`, skips slow `-9` xdelta compression)

```sh
# Compile nds/payload/*.c -> build Layer 1 Enhanced -> build Layer 2 Redux -> verify -> emit build/handoff.json
make nds

# Full end-to-end 3DS build (NDS ROM + incremental 3DS resident ELF + 3DS CIA)
make 3ds

# Local-only 3D battle backgrounds (uses untracked patches/local/, never touches tracked files or public handoff.json)
make nds LOCAL_3D_BGS=1
make 3ds LOCAL_3D_BGS=1
make install-3ds LOCAL_3D_BGS=1
```

### Full Release & Website Delta Replace (ALWAYS clean native 2D backgrounds, never local settings)

```sh
# Full public Layer 1 + Redux validation + round-trip .xdelta patches + handoff.json (refuses LOCAL_3D_BGS=1)
make release

# Rebuild & replace BOTH clean public NDS + New 3DS CIA browser VCDIFF deltas + web/public/patcher/manifest.json
make release-web BASE_URL=https://your-cdn.example.com
make release-web-local        # also replaces chunks in web/public/patcher/releases/ for `make serve-pages`
```

## Granular Targets

```sh
make setup             # Create .venv (ndspy, capstone, pillow) and verify LLVM/xdelta3
make base-roms         # Patch local vanilla Black 2 & White 2 -> roms/boundless_black2.nds
make payload           # Compile src/*.c + src/*.s -> build/{payload,ov140_ext,pokedex_ext,dexnav_app,dexnav_panel}.bin
make rom               # Build Layer 1 Base Enhanced ROM (roms/boundless_black2_enhanced.nds)
make verify            # Exhaustive ARM9/overlay/NitroFS verification on Layer 1
make redux             # Compile Layer 2 Redux ROM (build/bb2_enhanced_redux.nds)
make verify-redux      # Verify all 27 Redux NARCs + Pokédex invariants
make validate-redux    # Run 13-Law Doctrine validator against data/redux/*.json
make test-redux        # Run pytest/unittest Redux gate suite (tests/test_redux_gates.py)
make handoff           # Emit/refresh build/handoff.json (<0.25s cached)
make check-patches     # Verify tracked upstream patches & submodules match patches/nds/manifest.json
make prune-stale       # Remove stale v1.0.x ROM/xdelta leftovers under build/ and output/
```

## Core Invariants

- **Never commit** `.nds` ROMs, `.sav` files, `output/*.xdelta`, `build/handoff.json`, or anything under `build/`, `roms/`, or `patches/local/`.
- Always run `make verify` (or `make dev` / `make verify-redux`) after modifying ARM9 payloads (`src/*.c`, `src/*.s`), `tools/nds/patch_features.py`, or `tools/nds/build_patch.py`.
- Always rebuild ROMs (`make dev`) **before** running headless NDS tests so `build/bb2_enhanced_redux.nds` includes your latest payload changes.
