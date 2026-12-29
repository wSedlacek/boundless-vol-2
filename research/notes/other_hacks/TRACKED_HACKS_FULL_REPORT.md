# Tracked ROM hacks — full statistics & synthesis report

Generated 2026-12-15 from `research/romhack_analysis.sqlite` (rebuilt via ingest scripts in this worktree), Boundless Vol. II `data/unwritten/base/` specs, and documentary notes. Machine-readable twin: [tracked_hacks_stats.json](tracked_hacks_stats.json). Re-run: `PYTHONPATH=. python3 research/scripts/analyze_tracked_hacks.py`.

## Executive summary

1. **Prep-window thesis** (Heartfelt / CharizardMT leads): caps work when coordinated with species, evo/Mega pieces, items, and moves—see [PREP_WINDOW_LEARNINGS.md](PREP_WINDOW_LEARNINGS.md).
2. **Database coverage this run:** **21** ingested hacks + **Boundless Vol. II** from source specs. Elite Redux / Emerald Imperium / Cascade White 2 remain callouts-only.
3. **Milestone synergy density** (classifier % leaders): Pokemon Heartfelt Gold **79.6%**, Pokemon Luminescent Platinum **77.5%**, Pokemon Run & Bun **76.6%**, Pokemon Radical Red 4.1 **72.3%**, Boundless Black 2 Layer 2 Vol. II **69.0%**, Pokemon Sterling Silver 1.17 **66.9%**, Pokemon Inclement Emerald **61.6%**. Lower figures often mean sparser move/item documentation, not necessarily worse design.
4. **Creator philosophies** are catalogued separately in [Creator & Player Callouts](../creator_callouts/README.md).

## Coverage matrix

| Slug | Name | Version | Trainers | Milestones | Species rows | Encounters | Cap style |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| `bb2_redux_1_4` | Blaze Black 2 / Volt White 2 Redux 1.4 | 1.4.1 | 888 | 230 | 284 | 0 | mode_dependent |
| `blaze_black_1` | Pokemon Blaze Black / Volt White | 3.1 | 615 | 123 | 162 | 0 | none |
| `crystal_legacy` | Pokemon Crystal Legacy | 1.3.x | 567 | 70 | 251 | 2097 | mode_dependent |
| `emerald_kaizo` | Pokemon Emerald Kaizo | 1.0 | 460 | 138 | 392 | 0 | hard_cap |
| `emerald_legacy` | Pokemon Emerald Legacy | 1.1.x | 884 | 117 | 387 | 2947 | mode_dependent |
| `eternal_x_wilting_y` | Pokemon Eternal X / Wilting Y (Insanity Rebalanced) | 2.1 | 784 | 66 | 377 | 0 | none |
| `firered_omega` | Pokemon FireRed Omega | DX | 674 | 140 | 17 | 0 | none |
| `heartfelt_gold` | Pokemon Heartfelt Gold | 1.0.15 | 763 | 54 | 1494 | 3271 | mode_dependent |
| `inclement_emerald` | Pokemon Inclement Emerald | 1.13 | 886 | 138 | 1212 | 0 | hard_cap |
| `luminescent_platinum` | Pokemon Luminescent Platinum | 2.0 | 826 | 209 | 280 | 0 | hard_cap |
| `photonic_sun_prismatic_moon` | Pokemon Photonic Sun / Prismatic Moon | 1.0 | 445 | 89 | 546 | 0 | none |
| `pokemon_unbound` | Pokemon Unbound | 2.1.1.1 | 1962 | 286 | 1262 | 2229 | mode_dependent |
| `radical_red_4_1` | Pokemon Radical Red 4.1 | 4.1 | 928 | 166 | 1026 | 2228 | hard_cap |
| `renegade_platinum` | Pokemon Renegade Platinum | 1.3.0 | 1059 | 154 | 167 | 0 | none |
| `rising_ruby_sinking_sapphire` | Pokemon Rising Ruby / Sinking Sapphire | 2.1 | 949 | 223 | 824 | 0 | none |
| `run_and_bun` | Pokemon Run & Bun | 1.07 | 365 | 47 | 0 | 0 | hard_cap |
| `sacred_gold_storm_silver` | Pokemon Sacred Gold / Storm Silver | 1.05 | 737 | 138 | 167 | 0 | none |
| `sterling_silver` | Pokemon Sterling Silver 1.17 | 1.17 | 737 | 139 | 337 | 0 | hard_cap |
| `vintage_white_plus` | Pokemon Vintage White Plus | Plus | 616 | 107 | 285 | 0 | hard_cap |
| `xy_legacy` | Pokemon X & Y Legacy | 1.0 | 784 | 592 | 489 | 1685 | none |
| `yellow_legacy` | Pokemon Yellow Legacy | 1.0.x | 421 | 48 | 151 | 630 | mode_dependent |
| `boundless_vol2` | Boundless Black 2 Layer 2 Vol. II | specs | 1121 | 71 | 1073 | 5512 slots | full_game_edge_exp |

### Not ingested in this worktree

- **`elite_redux`** — Creator callouts only — see [Creator & Player Callouts](../creator_callouts/README.md)
- **`emerald_imperium`** — Creator callouts only — see [Creator & Player Callouts](../creator_callouts/README.md)
- **`cascade_white_2`** — Thin public creator docs — see [Creator & Player Callouts](../creator_callouts/README.md)

## Milestone composition (synergy classifier)

Metrics use `research/scripts/synergy_and_story_study.py` on `is_milestone=1` trainers (Vol. II: gym/E4/champ/rival/evil/postgame roles, Normal mode).

| Hack | n | Avg team | 6-mon % | Held % | Setup mon % | Pivot % | Hazard % | Synergy % | Top synergies |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Pokemon Heartfelt Gold (`heartfelt_gold`) | 54 | 6.0 | 100.0 | 81.8 | 55.9 | 4.9 | 14.8 | **79.6** | weather_setter 22.2%, weather_engine 18.5%, hazards 14.8% |
| Pokemon Luminescent Platinum (`luminescent_platinum`) | 209 | 5.42 | 80.9 | 94.7 | 16.9 | 9.5 | 40.7 | **77.5** | hazards 40.7%, sash_lead_or_setup 23.0%, orb_status_combo 18.2% |
| Pokemon Run & Bun (`run_and_bun`) | 47 | 5.4 | 78.7 | 100.0 | 22.8 | 2.8 | 27.7 | **76.6** | sash_lead_or_setup 31.9%, hazards 27.7%, weather_engine 14.9% |
| Pokemon Radical Red 4.1 (`radical_red_4_1`) | 166 | 5.25 | 71.7 | 97.2 | 30.2 | 17.0 | 21.1 | **72.3** | sash_lead_or_setup 22.3%, pivot_chain 21.7%, hazards 21.1% |
| Boundless Black 2 Layer 2 Vol. II (`boundless_vol2`) | 71 | 4.79 | 46.5 | 85.6 | 32.9 | 18.5 | 26.8 | **69.0** | hazards 26.8%, sash_lead_or_setup 25.4%, pivot_chain 21.1% |
| Pokemon Sterling Silver 1.17 (`sterling_silver`) | 139 | 4.69 | 49.6 | 64.4 | 8.9 | 12.9 | 15.1 | **66.9** | anti_weakness_core 36.7%, hazards 15.1%, pivot_chain 13.7% |
| Pokemon Inclement Emerald (`inclement_emerald`) | 138 | 4.56 | 57.2 | 86.2 | 18.9 | 11.0 | 21.7 | **61.6** | weather_engine 27.5%, hazards 21.7%, orb_status_combo 14.5% |
| Pokemon Unbound (`pokemon_unbound`) | 286 | 4.35 | 33.9 | 78.1 | 16.9 | 4.7 | 18.5 | **59.8** | hazards 18.5%, sash_lead_or_setup 15.0%, anti_weakness_core 11.2% |
| Pokemon Emerald Legacy (`emerald_legacy`) | 117 | 4.39 | 37.6 | 59.7 | 18.9 | 3.1 | 1.7 | **57.3** | weather_engine 22.2%, white_herb_combo 14.5%, screens_plus_setup 12.0% |
| Blaze Black 2 / Volt White 2 Redux 1.4 (`bb2_redux_1_4`) | 230 | 4.12 | 33.5 | 73.8 | 23.3 | 7.5 | 12.2 | **54.8** | anti_weakness_core 20.9%, sash_lead_or_setup 17.8%, hazards 11.3% |
| Pokemon Photonic Sun / Prismatic Moon (`photonic_sun_prismatic_moon`) | 89 | 4.04 | 33.7 | 91.9 | 15.3 | 3.9 | 15.7 | **53.9** | anti_weakness_core 16.9%, hazards 15.7%, weather_engine 9.0% |
| Pokemon Blaze Black / Volt White (`blaze_black_1`) | 123 | 3.93 | 40.7 | 56.0 | 18.2 | 5.2 | 18.7 | **52.0** | hazards 18.7%, screens_plus_setup 9.8%, weather_engine 9.8% |
| Pokemon Vintage White Plus (`vintage_white_plus`) | 107 | 3.93 | 28.0 | 69.6 | 16.9 | 1.7 | 0.0 | **46.7** | anti_weakness_core 25.2%, weather_engine 16.8%, orb_status_combo 10.3% |
| Pokemon Renegade Platinum (`renegade_platinum`) | 154 | 3.6 | 33.8 | 63.2 | 13.0 | 4.1 | 9.1 | **42.2** | weather_engine 9.7%, hazards 9.1%, screens_plus_setup 9.1% |
| Pokemon Rising Ruby / Sinking Sapphire (`rising_ruby_sinking_sapphire`) | 223 | 3.66 | 34.5 | 72.5 | 10.3 | 3.4 | 7.6 | **42.2** | orb_status_combo 10.8%, screens 9.4%, weather_engine 8.1% |
| Pokemon Sacred Gold / Storm Silver (`sacred_gold_storm_silver`) | 138 | 4.29 | 48.6 | 22.1 | 12.2 | 3.5 | 5.8 | **40.6** | weather_engine 10.1%, screens_plus_setup 8.7%, white_herb_combo 8.0% |
| Pokemon Crystal Legacy (`crystal_legacy`) | 70 | 4.89 | 37.1 | 45.3 | 10.2 | 0.9 | 11.4 | **32.9** | weather_engine 17.1%, screens 12.9%, hazards 11.4% |
| Pokemon Eternal X / Wilting Y (Insanity Rebalanced) (`eternal_x_wilting_y`) | 66 | 3.14 | 25.8 | 51.2 | 19.3 | 3.4 | 3.0 | **28.8** | anti_weakness_core 13.6%, weather_engine 7.6%, sash_lead_or_setup 4.5% |
| Pokemon X & Y Legacy (`xy_legacy`) | 592 | 3.02 | 9.8 | 35.9 | 9.9 | 3.2 | 3.5 | **27.0** | weather_engine 6.2%, screens_plus_setup 4.4%, doubles_synergy 3.5% |
| Pokemon Emerald Kaizo (`emerald_kaizo`) | 138 | 5.25 | 64.5 | 93.9 | 6.6 | 1.0 | 0.7 | **26.8** | weather_engine 12.3%, screens 6.5%, screens_plus_setup 3.6% |
| Pokemon FireRed Omega (`firered_omega`) | 140 | 3.06 | 19.3 | 34.0 | 11.7 | 2.3 | 1.4 | **24.3** | weather_engine 10.0%, screens_plus_setup 5.0%, screens 4.3% |
| Pokemon Yellow Legacy (`yellow_legacy`) | 48 | 4.94 | 41.7 | 0.0 | 0.0 | 0.0 | 0.0 | **0.0** | — |

See also [PREP_WINDOW_LEARNINGS.md](PREP_WINDOW_LEARNINGS.md), [Creator & Player Callouts](../creator_callouts/README.md), and [Battle AI Design Synthesis](../battle_ai_design/README.md).

## Reproduce

```bash
PYTHONPATH=. python3 research/scripts/ingest_unbound_heartfelt.py
PYTHONPATH=. python3 research/scripts/ingest_radical_red.py
PYTHONPATH=. python3 research/scripts/ingest_dynamic_calc.py
PYTHONPATH=. python3 research/scripts/ingest_xy_legacy.py
PYTHONPATH=. python3 research/scripts/ingest_legacy.py
PYTHONPATH=. python3 research/scripts/ingest_run_and_bun.py
PYTHONPATH=. python3 research/scripts/analyze_tracked_hacks.py
```
