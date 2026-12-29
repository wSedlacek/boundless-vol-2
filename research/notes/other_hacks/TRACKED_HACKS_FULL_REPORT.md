# Cross-hack roster comparison

Generated 2026-12-29 from [the research database](../../README.md#rebuilding--running-analyses) and [Unwritten base specs](../../../data/unwritten/base/). The [JSON export](tracked_hacks_stats.json) also includes the vanilla, Definitive Edition and Champions reference datasets.

## Coverage matrix

Across 22 projects the import contains 17,163 trainer rows, 3,331 milestone rows, 52,790 party slots, 19,427 encounter slots. Counts include rematches and difficulty variants. Empty encounter columns reflect missing source data.

| Project | Version | Trainers | Milestones | Species rows | Encounter slots |
| --- | --- | ---: | ---: | ---: | ---: |
| Blaze Black 2 / Volt White 2 Redux 1.4 | 1.4.1 | 888 | 230 | 284 | — |
| Pokemon Blaze Black / Volt White | 3.1 | 615 | 123 | 162 | — |
| Pokemon Cascade White 2 | 0.1.82 (local label) | 813 | 57 | 645 | 4340 |
| Pokemon Crystal Legacy | 1.3.x | 567 | 70 | 251 | 2097 |
| Pokemon Emerald Kaizo | 1.0 | 460 | 138 | 392 | — |
| Pokemon Emerald Legacy | 1.1.x | 884 | 117 | 387 | 2947 |
| Pokemon Eternal X / Wilting Y (Insanity Rebalanced) | 2.1 | 784 | 66 | 377 | — |
| Pokemon FireRed Omega | DX | 674 | 140 | 17 | — |
| Pokemon Heartfelt Gold | 1.0.15 | 763 | 54 | 1494 | 3271 |
| Pokemon Inclement Emerald | 1.13 | 886 | 138 | 1212 | — |
| Pokemon Luminescent Platinum | 2.0 | 826 | 209 | 280 | — |
| Pokemon Photonic Sun / Prismatic Moon | 1.0 | 445 | 89 | 546 | — |
| Pokemon Unbound | 2.1.1.1 | 1962 | 286 | 1262 | 2229 |
| Pokemon Radical Red 4.1 | 4.1 | 928 | 166 | 379 | 2228 |
| Pokemon Renegade Platinum | 1.3.0 | 1059 | 154 | 167 | — |
| Pokemon Rising Ruby / Sinking Sapphire | 2.1 | 949 | 223 | 824 | — |
| Pokemon Run & Bun | 1.07 | 365 | 47 | 0 | — |
| Pokemon Sacred Gold / Storm Silver | 1.05 | 737 | 138 | 167 | — |
| Pokemon Sterling Silver 1.17 | 1.17 | 737 | 139 | 337 | — |
| Pokemon Vintage White Plus | Plus | 616 | 107 | 285 | — |
| Pokemon X & Y Legacy | 1.0 | 784 | 592 | 489 | 1685 |
| Pokemon Yellow Legacy | 1.0.x | 421 | 48 | 151 | 630 |
| Pokémon Unwritten base | Normal specs | 1121 | 73 | 1080 | 5512 |

## Milestone composition (synergy classifier)

The [classifier](../../scripts/synergy_and_story_study.py) checks nonempty milestone parties. Held, setup and pivot percentages count Pokémon. Six-member teams, hazards and synergy tags count parties. A tag identifies a possible combination. Missing moves or items reduce detection.

| Project | Teams | Avg size | Six % | Held % | Setup % | Pivot % | Hazard % | Tagged % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Blaze Black 2 / Volt White 2 Redux 1.4 | 230 | 4.12 | 33.5 | 73.8 | 23.3 | 7.5 | 12.2 | 54.8 |
| Pokemon Blaze Black / Volt White | 123 | 3.93 | 40.7 | 56.0 | 18.2 | 5.2 | 18.7 | 52.0 |
| Pokemon Cascade White 2 | 57 | 4.67 | 50.9 | 66.2 | 13.2 | 4.1 | 10.5 | 45.6 |
| Pokemon Crystal Legacy | 70 | 4.89 | 37.1 | 45.3 | 10.2 | 0.9 | 11.4 | 32.9 |
| Pokemon Emerald Kaizo | 138 | 5.25 | 64.5 | 93.9 | 6.6 | 1.0 | 0.7 | 26.8 |
| Pokemon Emerald Legacy | 117 | 4.39 | 37.6 | 59.7 | 18.9 | 3.1 | 1.7 | 57.3 |
| Pokemon Eternal X / Wilting Y (Insanity Rebalanced) | 66 | 3.14 | 25.8 | 51.2 | 19.3 | 3.4 | 3.0 | 28.8 |
| Pokemon FireRed Omega | 140 | 3.06 | 19.3 | 34.0 | 11.7 | 2.3 | 1.4 | 24.3 |
| Pokemon Heartfelt Gold | 54 | 6.0 | 100.0 | 81.8 | 55.9 | 4.9 | 14.8 | 79.6 |
| Pokemon Inclement Emerald | 138 | 4.56 | 57.2 | 86.2 | 18.9 | 11.0 | 21.7 | 61.6 |
| Pokemon Luminescent Platinum | 209 | 5.42 | 80.9 | 94.7 | 16.9 | 9.5 | 40.7 | 77.5 |
| Pokemon Photonic Sun / Prismatic Moon | 89 | 4.04 | 33.7 | 91.9 | 15.3 | 3.9 | 15.7 | 53.9 |
| Pokemon Unbound | 286 | 4.35 | 33.9 | 78.1 | 16.9 | 4.7 | 18.5 | 59.8 |
| Pokemon Radical Red 4.1 | 166 | 5.25 | 71.7 | 97.2 | 30.2 | 17.0 | 21.1 | 72.3 |
| Pokemon Renegade Platinum | 154 | 3.6 | 33.8 | 63.2 | 13.0 | 4.1 | 9.1 | 42.2 |
| Pokemon Rising Ruby / Sinking Sapphire | 223 | 3.66 | 34.5 | 72.5 | 10.3 | 3.4 | 7.6 | 42.2 |
| Pokemon Run & Bun | 47 | 5.4 | 78.7 | 100.0 | 22.8 | 2.8 | 27.7 | 76.6 |
| Pokemon Sacred Gold / Storm Silver | 138 | 4.29 | 48.6 | 22.1 | 12.2 | 3.5 | 5.8 | 40.6 |
| Pokemon Sterling Silver 1.17 | 139 | 4.69 | 49.6 | 64.4 | 8.9 | 12.9 | 15.1 | 66.9 |
| Pokemon Vintage White Plus | 107 | 3.93 | 28.0 | 69.6 | 16.9 | 1.7 | 0.0 | 46.7 |
| Pokemon X & Y Legacy | 592 | 3.02 | 9.8 | 35.9 | 9.9 | 3.2 | 3.5 | 27.0 |
| Pokemon Yellow Legacy | 48 | 4.94 | 41.7 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| Pokémon Unwritten base | 73 | 4.71 | 45.2 | 93.6 | 34.0 | 20.3 | 26.0 | 65.8 |

## Interpreting the results

- [Cascade White 2](../battle_ai_design/cascade_white.md) uses local White 2 party data. The milestone filter includes Leaders and named opponents and excludes ordinary Plasma grunts. Roster data cannot verify AI decisions, cap enforcement or reachability.
- Unbound expands regular battles across modes. See [source-level counts](UNBOUND_HEARTFELT_STATS.md).
- The Unwritten row covers Normal trainer specs before [campaign changes](../../../docs/unwritten/README.md). Its boss roles and the [62 preparation windows](../audits/BOUNDLESS_PREP_WINDOWS.md) select different sets of battles.
- [Creator notes](../creator_callouts/README.md) cover projects without imported teams, including Elite Redux and Emerald Imperium.
