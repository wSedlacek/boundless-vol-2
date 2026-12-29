# Isolated ROM-Hack Research Suite (`research/`)

This directory contains the isolated SQLite database builder, cross-generation analysis scripts, and documentary research notes powering [DESIGN_PHILOSOPHY.md](../docs/unwritten/reference/DESIGN_PHILOSOPHY.md), [TEAM_DESIGN_CASE_STUDIES.md](../docs/unwritten/reference/TEAM_DESIGN_CASE_STUDIES.md), and [DIFFICULTY_ANATOMY.md](../docs/unwritten/reference/DIFFICULTY_ANATOMY.md).

Generated artifacts (`research/romhack_analysis.sqlite` and cached upstream downloads in `research/sources/`) are gitignored; all schema, ingestion, analysis scripts, snapshots, and documentary notes are version-controlled for reproducibility.

## Reading the results

Treat dated peer comparisons as records of the cited builds. An imported team shows which moves a trainer carries. It cannot establish a choice probability or prove that a player could obtain a counter before a fight.

The [preparation windows](notes/audits/BOUNDLESS_PREP_WINDOWS.md) and [encounter audit](notes/audits/CAMPAIGN_AUDIT.md) describe [base data](../data/unwritten/base/). For actual act progression use [the campaign](../docs/unwritten/README.md). See [regeneration and checks](../docs/README.md#maintaining-the-references) before changing a report.

## Directory Map

| Path | Contents |
| --- | --- |
| [`notes/legacy/`](notes/legacy/README.md) | Exhaustive creator-intent catalogs from official Pokémon Legacy release scripts (Crystal, Yellow/Stadium, Emerald, X & Y) plus the [Unwritten base vs. Legacy comparison](notes/legacy/UNWRITTEN_VS_LEGACY_COMPARISON.md) |
| [`notes/other_hacks/`](notes/other_hacks/TRACKED_HACKS_FULL_REPORT.md) | Documentary reviews, statistics, charts, and prep-window learnings for Pokémon Unbound, Heartfelt Gold, and the full comparison sample |
| [`notes/creator_callouts/`](notes/creator_callouts/README.md) | Creator-priority synthesis and source callout files across Unbound, Heartfelt Gold, Legacy, Radical Red, and peer difficulty hacks |
| [`notes/battle_ai_design/`](notes/battle_ai_design/README.md) | Cross-hack enemy battle & switch AI design synthesis and per-hack notes (X & Y Legacy, Cascade White, Unbound, Radical Red, Run & Bun, Elite Redux, Yellow Legacy) |
| [`notes/audits/`](notes/audits/BOUNDLESS_PREP_WINDOWS.md) | Structural Unwritten base audits (62-milestone prep windows, campaign first-encounter odds, Mega/mart timing, learnsets/evos/trades, late Unova & Johto EXP, EV tooling) |
| `scripts/` | SQLite DDL ([`schema.sql`](scripts/schema.sql)), pinned source lockfile ([`comparison_sources.lock.json`](scripts/comparison_sources.lock.json)), importers (`ingest_*.py`), and analyzers (`analyze*.py`, `generate_prep_windows.py`, etc.) |
| `snapshots/` | Versioned reference JSON baselines (`campaign_snapshot.json`, `methodology_*.json`, `vanilla_base_baseline.json`, `pokedex_entries_db.json`) |

## Coverage (Including Unbound and Heartfelt Gold)

The [generated comparison](notes/other_hacks/TRACKED_HACKS_FULL_REPORT.md) separates 22 peer projects from seven reference datasets. The reference datasets are Black 2, four PokeAPI generation groups (6–9), Definitive Edition and Pokémon Champions. Platinum is optional and was absent from this rebuild.

- **Sandbox baseline.** The historical SQLite key `bb2_v10_definitive` now identifies the hash-verified Boundless Black 2 v1.1.0 + Definitive Edition v1.1.0.5 comparison ROM. Use the version field for provenance.
- **Pokédex.** The rebuild imports the [published snapshot](snapshots/pokedex_entries_db.json), including separate Mega and regional sections. Its 17,964 records across 39 game keys include the Boundless source. The snapshot's original metadata predates form curation.
- **Pokémon Champions.** The current sample contains 428 species/forms, 25,905 learnset rows, 60 move changes, 451 competitive sets and 23 rental sets.
- **Legacy Series (4):** Yellow Legacy, Crystal Legacy, Emerald Legacy, X & Y Legacy.
- **Drayano (6):** FireRed Omega, Sacred Gold / Storm Silver, Blaze Black 1, Blaze Black 2 Redux 1.4, Renegade Platinum, Rising Ruby / Sinking Sapphire.
- **Buffel Saft (3):** Eternal X / Wilting Y, Photonic Sun / Prismatic Moon, Inclement Emerald.
- **Tactical / Modern / Difficulty (7):** Cascade White 2, Radical Red 4.1 (Normal + Hardcore), Pokémon Run & Bun (`dekzeh/calc`), Sterling Silver, Luminescent Platinum, Vintage White+, Emerald Kaizo.
- **Additional documented projects (2):** Pokémon Unbound 2.1.1.1 (community WIP battle/location workbooks + pinned DPE/CFRU definitions) and Heartfelt Gold 1.0.15 (primary project guide exports).

## Unbound and Heartfelt Gold Imports

```sh
PYTHONPATH=. python3 research/scripts/ingest_unbound_heartfelt.py
PYTHONPATH=. python3 research/scripts/analyze_unbound_heartfelt.py
PYTHONPATH=. python3 -m unittest tests/nds/test_unbound_heartfelt.py
```

The importer downloads only documentation/data exports, verifies the commit-pinned SHA-256 lock in [`scripts/comparison_sources.lock.json`](scripts/comparison_sources.lock.json), and caches them under `research/sources/`. It replaces only its two hack datasets, preserving other imports. If the SQLite file is absent, it initializes it with these two datasets; run the other ingestion scripts for the remaining catalog.

Shared species, learnset, evolution, encounter, trainer, and TM tables support existing cross-hack queries. Full DDL: [`scripts/schema.sql`](scripts/schema.sql).

### Schema — Unbound / Heartfelt evidence tables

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
| `species_changes` / `learnset_changes` / `pokemon_evolutions` / `pokemon_learnsets` | Kit diffs where imported (`species_changes.bst_old` is `NULL` for Unbound, Heartfelt Gold, and Legacy GBC/GBA documentary imports, which store configured corpora rather than paired vanilla diffs) |
| `tm_availability` | Documentary TM investment tiers (`tier 0` = unclassified, not “free”) |
| `milestone_curriculum` | Structured milestone rows when present |
| `design_notes` | Qualitative findings labeled `research_analysis` (not creator intent) |
| `item_availability` / `progression_caps` | See UH table above |

Unbound's eight documented Gym windows are retained as raw `badge_cap` records and applied to matching Gym rows in `trainers.level_cap`; capped EXP must be enabled for those values to constrain play. The shared `design_notes` table also contains the key trainer, route and reward findings, explicitly labeled `research_analysis` rather than creator intent.

[Comparison sources](scripts/comparison_sources.lock.json) pin Unbound and Heartfelt Gold. [Supplementary caches](scripts/source_caches.lock.json) cover Legacy, Run & Bun, Champions, PokeAPI, Boundless documentation, Radical Red and the normalized Dynamic-Calc exports. Some upstream URLs track moving branches. The checksums detect changes.

**Analyzer tests:** `PYTHONPATH=. python3 -m unittest tests/nds/test_analyze_tracked_hacks.py` (loads committed JSON; runs `main()` only if `romhack_analysis.sqlite` exists).

Unbound regular rosters expand to four difficulty modes; count distinct `trainer_key` values for unique source records. Regular levels are minimums; undocumented wild levels/rates remain NULL. Mainline fallback prices and baseline-only move definitions are not imported as Unbound facts. Heartfelt historical item lists remain raw references, separate from carried-forward release event evidence. Item opportunities are not necessarily unique physical placements. Tier `0` in documentary TM imports means unclassified investment, not free access.

The generated [statistics and case studies](notes/other_hacks/UNBOUND_HEARTFELT_STATS.md) include team-size/item coverage, cap windows, land encounter pools, specific trainer teams and item evidence. [JSON statistics](notes/other_hacks/unbound_heartfelt_stats.json) and a [cap chart](notes/other_hacks/unbound_heartfelt_caps.html) are generated alongside it. These are documentary analyses; they do not establish actual reachability or playtest quality.

## Rebuilding & Running Analyses

Run from the repository root in the project virtual environment. Provide clean Black 2 and White 2 inputs, the Boundless base and a local `roms/cascade_white.nds`. The [build instructions](../docs/operations/00_development.md) cover the base inputs. No ROMs are downloaded.

```sh
make rom
.venv/bin/python -m research.scripts.rebuild
.venv/bin/python -m research.scripts.analyze_tracked_hacks
.venv/bin/python -m research.scripts.analyze_unbound_heartfelt
.venv/bin/python tools/guide/methodology_data.py
.venv/bin/python -m unittest tests.nds.test_analyze_tracked_hacks tests.nds.test_unbound_heartfelt
```

[Rebuild](scripts/rebuild.py) fetches missing data, verifies pinned caches and runs the importers in dependency order. It stages SQLite in a temporary directory and replaces the local database after integrity, foreign key and dataset checks. The base-game importer also regenerates [the vanilla baseline](snapshots/vanilla_base_baseline.json). Review any change to that file. A checksum mismatch requires review of the upstream revision and the matching lock entry.

The [cross-hack analyzer](scripts/analyze_tracked_hacks.py) generates both [the comparison](notes/other_hacks/TRACKED_HACKS_FULL_REPORT.md) and [its JSON](notes/other_hacks/tracked_hacks_stats.json). It refuses to drop previously published projects when run against a partial database. The JSON retains the historical key `boundless_vol2` for the [Unwritten base](../data/unwritten/base/).

To inspect individual metrics, run the relevant module against the rebuilt database.

```sh
.venv/bin/python -m research.scripts.deep_analysis
.venv/bin/python -m research.scripts.analyze_difficulty
.venv/bin/python -m research.scripts.synergy_and_story_study
.venv/bin/python -m research.scripts.johto_routes_ecology_study
.venv/bin/python -m research.scripts.analyze_movepools
.venv/bin/python -m research.scripts.analyze_forms_and_megas
.venv/bin/python -m research.scripts.analyze_aces
.venv/bin/python -m research.scripts.audit_trainer_rng
.venv/bin/python -m research.scripts.analyze_champions
```
