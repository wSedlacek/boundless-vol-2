# Isolated ROM-Hack Research Suite (`research/`)

This directory contains the completely isolated SQLite database builder and cross-generation analysis scripts powering [docs/REDUX_PHILOSOPHY.md](../docs/REDUX_PHILOSOPHY.md), [docs/TEAM_DESIGN_CASE_STUDIES.md](../docs/TEAM_DESIGN_CASE_STUDIES.md), and [docs/DIFFICULTY_ANATOMY.md](../docs/DIFFICULTY_ANATOMY.md). Qualitative creator-intent documentation synthesized from all official Pokémon Legacy release scripts lives in [docs/legacy_research/README.md](../docs/legacy_research/README.md).

Generated artifacts (`research/romhack_analysis.sqlite` and cached upstream downloads in `research/sources/`) are gitignored; all schema, ingestion, and analysis scripts are version-controlled for reproducibility.

## Coverage (Including Unbound and Heartfelt Gold)
- **Vanilla Base Games (6):** Vanilla Pokémon Black 2 (full NDS ROM extraction: 673 species/forms, 559 moves, 9,949 learnsets, 3,980 encounter slots, 813 trainers), Vanilla Platinum (NDS ROM), plus Official Gen 6 (X/Y/ORAS), Gen 7 (Sun/Moon/USUM), Gen 8 (Sword/Shield/PLA), and Gen 9 (Scarlet/Violet) species/forms/move baselines — plus `pokedex_entries` (17,108 official entries across 38 games from GB Red through Scarlet/Violet).
- **Sandbox Baseline:** Historical SQLite snapshot `bb2_v10_definitive` (Boundless Black 2 `v1.0.10` + Definitive Moves; the active ROM pipeline targets Boundless Black 2 `v1.1.0` + Definitive `v1.1.0.5`)
- **Official Pokédex Entries Corpus:** `research/extract_pokedex_entries.py` & `research/pokedex_entries_db.json` — multi-gen official Pokédex entries (Sun/Moon through Legends: Z-A) powering `tools/curate_pokedex_entries.py` and the `1,308` curated ROM / `1,372` Strategy Guide entries in `data/redux/pokedex_entries.json`
- **Official Modern Competitive Reference (1):** Pokémon Champions (2026) (`pokemon_champions` — 428 species/Megas, 25,905 movepools, 60 move changes, 443 Smogon + 23 official WCS 2026 rental sets)
- **Legacy Series (4):** Yellow Legacy, Crystal Legacy, Emerald Legacy, X & Y Legacy
- **Drayano (6):** FireRed Omega, Sacred Gold / Storm Silver, Blaze Black 1, Blaze Black 2 Redux 1.4, Renegade Platinum, Rising Ruby / Sinking Sapphire
- **Buffel Saft (3):** Eternal X / Wilting Y, Photonic Sun / Prismatic Moon, Inclement Emerald
- **Tactical / Modern / Difficulty (7):** Cascade White 2, Radical Red 4.1 (Normal + Hardcore), Pokémon Run & Bun (`dekzeh/calc`), Sterling Silver, Luminescent Platinum, Vintage White+, Emerald Kaizo
- **Additional documented projects (2):** Pokémon Unbound 2.1.1.1 (community WIP battle/location workbooks + pinned DPE/CFRU definitions) and Heartfelt Gold 1.0.15 (primary project guide exports).

## Unbound and Heartfelt Gold Imports

```sh
PYTHONPATH=. python3 research/ingest_unbound_heartfelt.py
PYTHONPATH=. python3 research/analyze_unbound_heartfelt.py
# or: make research-charts   (UH HTML/JSON/MD) · make research-stats (tracked_hacks_stats.json)
PYTHONPATH=. python3 -m unittest research.test_unbound_heartfelt
```

The importer downloads only documentation/data exports, verifies the commit-pinned SHA-256 lock in [comparison_sources.lock.json](comparison_sources.lock.json), and caches them under `research/sources/`. It replaces only its two hack datasets, preserving other imports. If the SQLite file is absent, it initializes it with these two datasets; run the other ingestion scripts for the remaining catalog.

Shared species, learnset, evolution, encounter, trainer, and TM tables support existing cross-hack queries. Full DDL: [`schema.sql`](schema.sql).

### Schema — Unbound / Heartfelt evidence tables (#54)

| Table | Purpose | Key columns |
| --- | --- | --- |
| `research_import_sources` | Lockfile-aligned provenance for each cached file | `dataset_slug`, `source_path`, `source_url`, `revision`, `sha256`, `version`, `authority` |
| `research_source_records` | Raw JSON/CSV rows that do not fit shared analysis tables | `source_id`, `record_kind`, `record_key`, `payload` |
| `item_availability` | Pickups, shops, wild-held, raid drops (uncertainty retained) | `hack_id`, `item_name`, `location`, `obtain_method`, `cost_*`, `badge_requirement`, `condition_note`, `evidence_status` |
| `progression_caps` | **Post-victory** documented caps (not inferred pre-battle) | `hack_id`, `trainer_id`, `event_key`, `event_name`, `cap_after_victory`, `condition_note` |

These four tables are UH-specific evidence stores. Cross-hack queries still use the shared catalog:

| Table | Role |
| --- | --- |
| `hacks` | One row per dataset (`pokemon_unbound`, `heartfelt_gold`, Legacy, RR, …) — includes `level_cap_style`, `ai_tier` |
| `trainers` / `trainer_pokemon` | Battles & sets; Unbound may encode mode-specific held items in `notes` JSON |
| `encounters` / `locations` | Wild pools (Unbound land levels/rates often NULL when undocumented) |
| `species_changes` / `learnset_changes` / `pokemon_evolutions` / `pokemon_learnsets` | Kit diffs where imported |
| `tm_availability` | Documentary TM investment tiers (`tier 0` = unclassified, not “free”) |
| `milestone_curriculum` | Structured milestone rows when present |
| `design_notes` | Qualitative findings labeled `research_analysis` (not creator intent) |
| `item_availability` / `progression_caps` | See UH table above |

Unbound's eight documented Gym windows are retained as raw `badge_cap` records and applied to matching Gym rows in `trainers.level_cap`; capped EXP must be enabled for those values to constrain play. The shared `design_notes` table also contains the key trainer, route and reward findings, explicitly labeled `research_analysis` rather than creator intent.

Lockfile coverage (#52): [`comparison_sources.lock.json`](comparison_sources.lock.json) pins UH downloads, **dekzeh/calc** `gen8.js` → `sources/run_and_bun/gen8_sets.js`, and Legacy clone SHAs under `sources/Pokemon_*_Legacy/` when present.

Analyzer tests (#53): `PYTHONPATH=. python3 -m unittest research.test_analyze_tracked_hacks` (loads committed JSON; runs `main()` only if `romhack_analysis.sqlite` exists).

Unbound regular rosters expand to four difficulty modes; count distinct `trainer_key` values for unique source records. Regular levels are minimums; undocumented wild levels/rates remain NULL. Mainline fallback prices and baseline-only move definitions are not imported as Unbound facts. Heartfelt historical item lists remain raw references, separate from carried-forward release event evidence. Item opportunities are not necessarily unique physical placements. Tier `0` in documentary TM imports means unclassified investment, not free access.

The generated [statistics and case studies](../docs/legacy_research/UNBOUND_HEARTFELT_STATS.md) include team-size/item coverage, cap windows, land encounter pools, specific trainer teams and item evidence. [JSON statistics](../docs/legacy_research/unbound_heartfelt_stats.json) and a [cap chart](../docs/legacy_research/unbound_heartfelt_caps.html) are generated alongside it. These are documentary analyses; they do not establish actual reachability or playtest quality.

## Cross-hack tracked statistics

After Unbound/Heartfelt (and ideally Radical Red + Dynamic-Calc + XY Legacy) are ingested:

```sh
PYTHONPATH=. python3 research/analyze_tracked_hacks.py
```

This writes [tracked_hacks_stats.json](../docs/legacy_research/tracked_hacks_stats.json) and feeds the [full synthesis report](../docs/legacy_research/TRACKED_HACKS_FULL_REPORT.md) (coverage matrix, milestone synergy %, BST summaries, Boundless Redux from `data/redux/`). Qualitative prep-window notes with citations: [PREP_WINDOW_LEARNINGS.md](../docs/legacy_research/PREP_WINDOW_LEARNINGS.md). Battle AI design (XY Legacy first): [BATTLE_AI_DESIGN.md](../docs/legacy_research/BATTLE_AI_DESIGN.md). Creator/player callouts: [CREATOR_AND_PLAYER_CALLOUTS.md](../docs/legacy_research/CREATOR_AND_PLAYER_CALLOUTS.md).

Yellow/Crystal/Emerald Legacy and Run & Bun need local source caches not present in every worktree; Elite Redux / Emerald Imperium / Cascade White 2 remain callouts-only until ingest paths exist.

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
PYTHONPATH=. python3 research/ingest_unbound_heartfelt.py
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
PYTHONPATH=. python3 research/analyze_unbound_heartfelt.py
PYTHONPATH=. python3 research/analyze_tracked_hacks.py

# 4. (Optional) Re-download all official Pokémon Legacy release video scripts into research/sources/
PYTHONPATH=. python3 research/fetch_legacy_release_scripts.py
```
