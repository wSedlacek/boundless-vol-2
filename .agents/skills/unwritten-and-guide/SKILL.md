---
name: unwritten-and-guide
description: >-
  Author, validate, and test Pokémon Unwritten data specs (data/unwritten/base/*.json, data/unwritten/*.json,
  23-Law Doctrine validator, test_unwritten_gates.py) and build/preview the Svelte 5
  Interactive Strategy Guide & Client-Side CIA/ROM Patcher PWA (web/). Use when
  modifying Pokémon stats/learnsets/encounters/trainers/marts or editing the web
  companion app.
---

# Pokémon Unwritten Authoring & Strategy Guide PWA (`pokemon-unwritten`)

## 1. Unwritten Validation & Build

All Unwritten balance, species, learnsets, evolutions, encounters, grottos, marts, items, trainers, and briefings are pure data specs under `data/unwritten/base/*.json` compiled into 30 NARCs (plus the Unwritten-only `OV 167` ability hooks):

```sh
# Validate data/unwritten/base/*.json against the Unwritten doctrine
make validate-unwritten-base

# After an intentional planner change, regenerate and review the snapshot and audit.
# Keep the reviewed floors independent of generation. See docs/unwritten/reference/DESIGN_PHILOSOPHY.md.
make refresh-progression

# Run the Unwritten unit/gate test suite
make test-unwritten

# Compile Unwritten ROM + verify every NARC + refresh handoff.json
make unwritten-base verify-unwritten-base handoff

# Regenerate player-facing Markdown guides in docs/unwritten/reference/ and verify docs
PYTHONPATH=. uv run --quiet --no-project --python "$(proto -r text bin python)" --with-requirements requirements.txt python tools/unwritten/generate_base_docs.py
# After rebuilding the ROM and guide, verify all forms and milestone windows.
make verify-docs audit-progression
```

### Unwritten trilogy (`data/unwritten/`)

Act I has its own specs. Acts II and III overlay Unwritten, so check Unwritten after a Unwritten balance change too. See [docs/unwritten](../../../docs/unwritten/README.md) and its [doctrine](../../../docs/unwritten/DOCTRINE.md).

```sh
# ROM-free rules, also compared with the tables in compat/unwritten/src/
make validate-unwritten

# Unwritten's validator over all three acts. Needs the Unwritten ROM.
make doctrine-unwritten

# Refresh the guide's trilogy data in web/src/lib/
PYTHONPATH=. uv run --quiet --no-project --python "$(proto -r text bin python)" --with-requirements requirements.txt python tools/unwritten/export_teams.py
PYTHONPATH=. uv run --quiet --no-project --python "$(proto -r text bin python)" --with-requirements requirements.txt python tools/unwritten/export_unwritten_guide_data.py

# Rebuild the game
make 3ds-unwritten
```

## 2. Interactive Strategy Guide & Patcher PWA (`web/`)

The Svelte 5 + Vite + Bun offline PWA lives in `web/`. Only a verified `make release-pages` bundle merged to `main` deploys the guide and browser patches to GitHub Pages together. See the [release procedure](../../../docs/operations/00_development.md#publish-the-guide-and-browser-patches-together).

```sh
# Rebuild ROM-derived assets (data/guide/guide_assets.zip + rom_ani.bin) & build PWA
make guide

# Unpack committed ROM snapshot & build PWA (no .nds ROM required — mirrors CI)
make guide-pages

# Live Vite HMR dev server (http://localhost:5173)
make web-dev

# Build & preview production PWA locally (http://127.0.0.1:4173)
make serve-pages

# Run affected tests locally, for example
(cd web && bun run test tests/patcher-manifest.test.ts)

# Optional local reproduction of CI checks, tests and builds
make test-web
```

## 3. Client-Side 3DS CIA / NDS ROM Patcher Releases

Public website deltas ALWAYS build public NDS + New 3DS CIA artifacts (refusing and stripping `LOCAL_3D_BGS=1` and all local extensions):

```sh
# Rebuild Vol. I and II NDS and CIA patches. Unwritten needs clean Black and stays local.
make release-web BASE_URL=https://your-cdn.example.com

# Local browser preview (cleanly replaces chunks in gitignored web/public/patcher/releases/)
make release-web-local && make serve-pages
```
