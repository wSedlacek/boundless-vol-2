# Isolated ROM-Hack Research Suite (`research/`)

This directory contains the completely isolated SQLite database builder and cross-generation analysis scripts powering [docs/REDUX_PHILOSOPHY.md](../docs/REDUX_PHILOSOPHY.md), [docs/TEAM_DESIGN_CASE_STUDIES.md](../docs/TEAM_DESIGN_CASE_STUDIES.md), and [docs/DIFFICULTY_ANATOMY.md](../docs/DIFFICULTY_ANATOMY.md). Qualitative creator-intent documentation synthesized from all official Pokémon Legacy release scripts lives in [docs/legacy_research/README.md](../docs/legacy_research/README.md).

Generated artifacts (`research/romhack_analysis.sqlite` and cached upstream downloads in `research/sources/`) are gitignored; all schema, ingestion, and analysis scripts are version-controlled for reproducibility.

## Coverage (28 Datasets Across Gens 1–9 + Vanilla Base Games + Champions 2026)
- **Vanilla Base Games (6):** Vanilla Pokémon Black 2 (full NDS ROM extraction: 673 species/forms, 559 moves, 9,949 learnsets, 3,980 encounter slots, 813 trainers), Vanilla Platinum (NDS ROM), plus Official Gen 6 (X/Y/ORAS), Gen 7 (Sun/Moon/USUM), Gen 8 (Sword/Shield/PLA), and Gen 9 (Scarlet/Violet) species/forms/move baselines — plus `pokedex_entries` (17,108 official entries across 38 games from GB Red through Scarlet/Violet).
- **Sandbox Baseline:** Historical SQLite snapshot `bb2_v10_definitive` (Boundless Black 2 `v1.0.10` + Definitive Moves; the active ROM pipeline targets Boundless Black 2 `v1.1.0` + Definitive `v1.1.0.5`)
- **Official Pokédex Entries Corpus:** `research/extract_pokedex_entries.py` & `research/pokedex_entries_db.json` — multi-gen official Pokédex entries (Sun/Moon through Legends: Z-A) powering `tools/curate_pokedex_entries.py` and the `1,308` curated ROM / `1,372` Strategy Guide entries in `data/redux/pokedex_entries.json`
- **Official Modern Competitive Reference (1):** Pokémon Champions (2026) (`pokemon_champions` — 428 species/Megas, 25,905 movepools, 60 move changes, 443 Smogon + 23 official WCS 2026 rental sets)
- **Legacy Series (4):** Yellow Legacy, Crystal Legacy, Emerald Legacy, X & Y Legacy
- **Drayano (6):** FireRed Omega, Sacred Gold / Storm Silver, Blaze Black 1, Blaze Black 2 Redux 1.4, Renegade Platinum, Rising Ruby / Sinking Sapphire
- **Buffel Saft (3):** Eternal X / Wilting Y, Photonic Sun / Prismatic Moon, Inclement Emerald
- **Tactical / Modern / Difficulty (7):** Cascade White 2, Radical Red 4.1 (Normal + Hardcore), Pokémon Run & Bun (`dekzeh/calc`), Sterling Silver, Luminescent Platinum, Vintage White+, Emerald Kaizo

## Rebuilding & Running Analyses
```bash
# 1. Initialize schema (14 tables, 3 views)
PYTHONPATH=. python3 research/init_db.py

# 2. Ingest datasets (NDS ROM scripts require the repo venv with ndspy)
PYTHONPATH=. .venv/bin/python3 research/ingest_base_games.py
PYTHONPATH=. .venv/bin/python3 research/ingest_nds_roms.py
PYTHONPATH=. python3 research/ingest_legacy.py
PYTHONPATH=. python3 research/ingest_xy_legacy.py
PYTHONPATH=. python3 research/ingest_dynamic_calc.py
PYTHONPATH=. python3 research/ingest_radical_red.py
PYTHONPATH=. python3 research/ingest_run_and_bun.py
PYTHONPATH=. .venv/bin/python3 research/ingest_movepools.py
PYTHONPATH=. .venv/bin/python3 research/ingest_tm_availability.py
PYTHONPATH=. python3 research/ingest_design_notes.py
PYTHONPATH=. .venv/bin/python3 research/ingest_champions.py

# 3. Run analytical reports
PYTHONPATH=. python3 research/analyze.py
PYTHONPATH=. python3 research/deep_analysis.py
PYTHONPATH=. python3 research/analyze_movepools.py
PYTHONPATH=. python3 research/synergy_and_story_study.py
PYTHONPATH=. python3 research/johto_routes_ecology_study.py
PYTHONPATH=. python3 research/analyze_difficulty.py
PYTHONPATH=. python3 research/analyze_forms_and_megas.py
PYTHONPATH=. python3 research/analyze_aces.py
PYTHONPATH=. python3 research/analyze_champions.py

# 4. (Optional) Re-download all official Pokémon Legacy release video scripts into research/sources/
PYTHONPATH=. python3 research/fetch_legacy_release_scripts.py
```
