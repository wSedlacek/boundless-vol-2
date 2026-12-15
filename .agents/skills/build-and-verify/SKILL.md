---
name: build-and-verify
description: >-
  Build and verify bw2-boundless (formerly boundless-black2-enhanced) NDS ROMs
  (Layer 1 Base Enhanced incl. built-in Nuzlocke Challenge, Layer 2 Redux), emit the
  output/handoff.json build contract for bw2-3ds, sync updates directly into
  bw2-3ds CIAs, and run environment diagnostics (make doctor). Use whenever
  compiling ARM9 C payloads, rebuilding NDS ROMs/xdeltas, or syncing to 3DS.
---

# Building & Verifying `bw2-boundless`

`bw2-boundless` builds a 2-layer modular ROM hack on top of Pokémon Black 2 (`v1.1.0`) — with the opt-in Nuzlocke Challenge built directly into Layer 1 — and emits **`output/handoff.json`** — the formal build contract consumed by sibling `bw2-3ds` for zero-manual-edit 3DS CIA packaging.

## Quick Health Check

```sh
# Check .venv, LLVM/clang, xdelta3, vanilla ROMs, libretro core, handoff.json & sibling bw2-3ds
make doctor
```

## Fast Dev Loop vs Full Release

### Fast Dev Iteration (`~13–18 seconds`, skips slow `-9` xdelta compression)

```sh
# Compile src/*.c payloads -> build Layer 1 Enhanced -> build Layer 2 Redux -> verify -> emit output/handoff.json
make dev

# Push the fresh ROM directly into sibling bw2-3ds (direct verified ROM path, zero manual hashes!)
make 3ds-sync
# Or also rebuild the 3DS ELF + debug ELF:
make 3ds-sync SYNC_FLAGS="--rebuild-elf --also-debug"
```

### Full Release Build (with round-trip-verified `.xdelta` patches)

```sh
# Full Layer 1 (incl. built-in Nuzlocke) + Redux validation + round-trip .xdelta patches + handoff.json
make release

# End-to-end 3DS CIA + browser VCDIFF patcher chunks for the Strategy Guide PWA
make release-cia              # writes output/cia-release/<ver>/ + web/public/patcher/manifest.json
make release-cia-local        # also stages chunks in web/public/patcher/releases/ for `make serve-pages`
```

## Granular Targets

```sh
make setup             # Create .venv (ndspy, capstone, pillow) and verify LLVM/xdelta3
make base-roms         # Patch local vanilla Black 2 & White 2 -> roms/boundless_black2.nds & cascade_white.nds
make payload           # Compile src/*.c + src/*.s -> build/{payload,ov140_ext,pokedex_ext,dexnav_app,dexnav_panel}.bin
make rom               # Build Layer 1 Base Enhanced ROM (roms/boundless_black2_enhanced.nds)
make verify            # Exhaustive ARM9/overlay/NitroFS verification on Layer 1
make redux             # Compile Layer 2 Redux ROM (build/bb2_enhanced_redux.nds)
make verify-redux      # Verify all 27 Redux NARCs + Pokédex invariants
make validate-redux    # Run 13-Law Doctrine validator against data/redux/*.json
make test-redux        # Run pytest/unittest Redux gate suite (tests/test_redux_gates.py)
make handoff           # Emit/refresh output/handoff.json (<0.25s cached)
make check-patches     # Verify tracked upstream patches & submodules match patches/manifest.json
make prune-stale       # Remove stale v1.0.x ROM/xdelta leftovers under build/ and output/
```

## Core Invariants

- **Never commit** `.nds` ROMs, `.sav` files, `output/*.xdelta`, `output/handoff.json`, or anything under `build/`, `roms/`, or `patches/local/`.
- Always run `make verify` (or `make dev` / `make verify-redux`) after modifying ARM9 payloads (`src/*.c`, `src/*.s`), `tools/patch_features.py`, or `tools/build_patch.py`.
- Always rebuild ROMs (`make dev`) **before** running headless NDS tests so `build/bb2_enhanced_redux.nds` includes your latest payload changes.
