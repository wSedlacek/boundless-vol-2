---
name: redux-and-guide
description: >-
  Author, validate, and test Layer 2a Redux data specs (data/redux/*.json,
  12-Law Doctrine validator, test_redux_gates.py) and build/preview the Svelte 5
  Interactive Strategy Guide & Client-Side CIA/ROM Patcher PWA (web/). Use when
  modifying Pokémon stats/learnsets/encounters/trainers/marts or editing the web
  companion app.
---

# Layer 2a Redux Authoring & Strategy Guide PWA (`bw2-boundless`)

## 1. Layer 2a Redux Validation & Build

All Redux balance, species, learnsets, evolutions, encounters, grottos, marts, items, trainers, and briefings are pure data specs under `data/redux/*.json` compiled into 19 NARCs with zero ARM9/overlay changes:

```sh
# Validate all 12 Redux Doctrine Laws against data/redux/*.json
make validate-redux

# Run the Redux unit/gate test suite
make test-redux

# Compile Layer 2a Redux ROM + verify all 19 NARCs + refresh handoff.json
make redux verify-redux handoff

# Regenerate player-facing Markdown guides in docs/redux/ and verify docs
PYTHONPATH=. .venv/bin/python3 tools/generate_redux_docs.py
make verify-docs
```

## 2. Interactive Strategy Guide & Patcher PWA (`web/`)

The Svelte 5 + Vite + Bun offline PWA lives in `web/` and deploys automatically to GitHub Pages (`https://wsedlacek.github.io/bw2-boundless/`) via `.github/workflows/pages.yml` on pushes to `main`.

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
cd web && bun run check && bun test
```

## 3. Client-Side 3DS CIA / NDS ROM Patcher Releases

```sh
# Full release: build ROMs/xdeltas -> build CIA in bw2-3ds -> generate gzipped VCDIFF chunks
make release-cia CIA_BASE_URL=https://your-cdn.example.com

# Local browser preview (stages chunks into gitignored web/public/patcher/releases/)
make release-cia-local && make serve-pages
```
