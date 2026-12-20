---
name: redux-and-guide
description: >-
  Author, validate, and test Layer 2 Redux data specs (data/redux/*.json,
  24-Law Doctrine validator, test_redux_gates.py) and build/preview the Svelte 5
  Interactive Strategy Guide & Client-Side CIA/ROM Patcher PWA (web/). Use when
  modifying Pokémon stats/learnsets/encounters/trainers/marts or editing the web
  companion app.
---

# Layer 2 Redux Authoring & Strategy Guide PWA (`bw2-boundless`)

## 1. Layer 2 Redux Validation & Build

All Redux balance, species, learnsets, evolutions, encounters, grottos, marts, items, trainers, and briefings are pure data specs under `data/redux/*.json` compiled into 29 NARCs (plus the Redux-only `OV 167` ability hooks):

```sh
# Validate all 25 Redux Doctrine Laws against data/redux/*.json
make validate-redux

# After an intentional planner change, regenerate and review the snapshot and audit.
# Keep the reviewed floors independent of generation. See docs/redux/REDUX_PHILOSOPHY.md.
make refresh-progression

# Run the Redux unit/gate test suite
make test-redux

# Compile Layer 2 Redux ROM + verify all 29 NARCs + refresh handoff.json
make redux verify-redux handoff

# Regenerate player-facing Markdown guides in docs/redux/ and verify docs
PYTHONPATH=. .venv/bin/python3 tools/redux/generate_redux_docs.py
# After rebuilding the ROM and guide, verify all forms and milestone windows.
make verify-docs audit-progression
```

## 2. Interactive Strategy Guide & Patcher PWA (`web/`)

The Svelte 5 + Vite + Bun offline PWA lives in `web/` and deploys automatically to GitHub Pages (`https://boundless.pokebw.dev/`) via `.github/workflows/pages.yml` on pushes to `main`.

```sh
# Rebuild ROM-derived assets (docs/redux/guide_assets.zip + rom_ani.bin) & build PWA
make guide

# Unpack committed ROM snapshot & build PWA (no .nds ROM required — mirrors CI)
make guide-pages

# Live Vite HMR dev server (http://localhost:5173)
make web-dev

# Build & preview production PWA locally (http://127.0.0.1:4173)
make serve-pages

# Run Svelte/TS typecheck and Bun unit tests (incl. VCDIFF patcher & LiveSync URL tests)
make test-web
```

## 3. Client-Side 3DS CIA / NDS ROM Patcher Releases

Public website deltas ALWAYS build clean native-2D-background NDS + New 3DS CIA artifacts (refusing and stripping `LOCAL_3D_BGS=1` and all local extensions):

```sh
# Rebuild & replace BOTH NDS + New 3DS CIA web deltas + web/public/patcher/manifest.json
make release-web BASE_URL=https://your-cdn.example.com

# Local browser preview (cleanly replaces chunks in gitignored web/public/patcher/releases/)
make release-web-local && make serve-pages
```
