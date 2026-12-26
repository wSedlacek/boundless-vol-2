---
name: vol2-and-guide
description: >-
  Author, validate, and test Vol. II and Vol. III data specs (data/vol2/*.json, data/vol3/*.json,
  23-Law Doctrine validator, test_vol2_gates.py) and build/preview the Svelte 5
  Interactive Strategy Guide & Client-Side CIA/ROM Patcher PWA (web/). Use when
  modifying Pokémon stats/learnsets/encounters/trainers/marts or editing the web
  companion app.
---

# Vol. II & III Authoring & Strategy Guide PWA (`boundless-vol-2`)

## 1. Vol. II Validation & Build

All Vol. II balance, species, learnsets, evolutions, encounters, grottos, marts, items, trainers, and briefings are pure data specs under `data/vol2/*.json` compiled into 30 NARCs (plus the Vol. II-only `OV 167` ability hooks):

```sh
# Validate data/vol2/*.json against the Vol. II doctrine
make validate-vol2

# After an intentional planner change, regenerate and review the snapshot and audit.
# Keep the reviewed floors independent of generation. See docs/vol2/VOL2_PHILOSOPHY.md.
make refresh-progression

# Run the Vol. II unit/gate test suite
make test-vol2

# Compile Vol. II ROM + verify every NARC + refresh handoff.json
make vol2 verify-vol2 handoff

# Regenerate player-facing Markdown guides in docs/vol2/ and verify docs
PYTHONPATH=. uv run --quiet --no-project --python "$(proto -r text bin python)" --with-requirements requirements.txt python tools/vol2/generate_vol2_docs.py
# After rebuilding the ROM and guide, verify all forms and milestone windows.
make verify-docs audit-progression
```

### Vol. III trilogy (`data/vol3/`)

Act I has its own specs. Acts II and III overlay Vol. II, so check Vol. III after a Vol. II balance change too. See [docs/vol3](../../../docs/vol3/README.md) and its [doctrine](../../../docs/vol3/DOCTRINE.md).

```sh
# ROM-free rules, also compared with the tables in compat/boundless-vol3/src/
make validate-vol3

# Vol. II's validator over all three acts. Needs the Vol. II ROM.
make doctrine-vol3

# Refresh the guide's trilogy data in web/src/lib/
PYTHONPATH=. uv run --quiet --no-project --python "$(proto -r text bin python)" --with-requirements requirements.txt python tools/vol3/export_teams.py
PYTHONPATH=. uv run --quiet --no-project --python "$(proto -r text bin python)" --with-requirements requirements.txt python tools/vol3/export_vol3_guide_data.py

# Rebuild the game
make 3ds-vol3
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

Public website deltas ALWAYS build clean standard 3D NDS + New 3DS CIA artifacts (refusing and stripping `LOCAL_3D_BGS=1` and all local extensions):

```sh
# Rebuild Vol. I and II NDS and CIA patches. Vol. III needs clean Black and stays local.
make release-web BASE_URL=https://your-cdn.example.com

# Local browser preview (cleanly replaces chunks in gitignored web/public/patcher/releases/)
make release-web-local && make serve-pages
```
