# Tracked ROM hacks — full statistics & synthesis report

Generated 2026-12-15 from `research/romhack_analysis.sqlite` (rebuilt via ingest scripts in this worktree), Boundless Redux `data/redux/` specs, and documentary notes. Machine-readable twin: [tracked_hacks_stats.json](tracked_hacks_stats.json). Re-run: `PYTHONPATH=. python3 research/analyze_tracked_hacks.py`.

## Executive summary

1. **Prep-window thesis** (Heartfelt / CharizardMT leads): caps work when coordinated with species, evo/Mega pieces, items, and moves—see [PREP_WINDOW_LEARNINGS.md](PREP_WINDOW_LEARNINGS.md).
2. **Database coverage this run:** **17** ingested hacks + **Boundless Redux** from source specs. Yellow/Crystal/Emerald Legacy and Run & Bun need local source caches; Elite Redux / Emerald Imperium / Cascade White 2 remain callouts-only.
3. **Milestone synergy density** (classifier %): Heartfelt **79.6%**, Luminescent Platinum **77.5%**, Radical Red **72.3%**, Boundless Redux **69.0%**, Sterling Silver **66.9%**, Inclement Emerald **61.6%**, Unbound milestones **59.8%**. Lower figures often mean sparser move/item documentation in Dynamic-Calc imports, not necessarily “worse design.”
4. **Creator philosophies** are catalogued separately in [CREATOR_AND_PLAYER_CALLOUTS.md](CREATOR_AND_PLAYER_CALLOUTS.md).

## Coverage matrix

| Slug | Name | Version | Trainers | Milestones | Species rows | Encounters | Cap style |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| `bb2_redux_1_4` | Blaze Black 2 / Volt White 2 Redux 1.4 | 1.4.1 | 888 | 230 | 284 | 0 | mode_dependent |
| `blaze_black_1` | Pokemon Blaze Black / Volt White | 3.1 | 615 | 123 | 162 | 0 | none |
| `emerald_kaizo` | Pokemon Emerald Kaizo | 1.0 | 460 | 138 | 392 | 0 | hard_cap |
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
| `sacred_gold_storm_silver` | Pokemon Sacred Gold / Storm Silver | 1.05 | 737 | 138 | 167 | 0 | none |
| `sterling_silver` | Pokemon Sterling Silver 1.17 | 1.17 | 737 | 139 | 337 | 0 | hard_cap |
| `vintage_white_plus` | Pokemon Vintage White Plus | Plus | 616 | 107 | 285 | 0 | hard_cap |
| `xy_legacy` | Pokemon X & Y Legacy | 1.0 | 784 | 592 | 489 | 1685 | none |
| `boundless_redux` | Boundless Black 2 Layer 2 Redux | specs | 1121 | 71 | 1073 | 5512 slots | full_game_edge_exp |

### Not ingested in this worktree

- **`yellow_legacy`** — Ingest requires local Pokemon_Yellow_Legacy sources (not cached here)
- **`crystal_legacy`** — Ingest requires local Crystal Legacy sources
- **`emerald_legacy`** — Ingest requires local Emerald Legacy sources
- **`run_and_bun`** — Ingest requires research/sources/run_and_bun/gen8_sets.js
- **`elite_redux`** — Creator callouts only — see CREATOR_AND_PLAYER_CALLOUTS.md
- **`emerald_imperium`** — Creator callouts only — see CREATOR_AND_PLAYER_CALLOUTS.md
- **`cascade_white_2`** — Thin public creator docs — see CREATOR_AND_PLAYER_CALLOUTS.md

## Milestone composition (synergy classifier)

Metrics use `research/synergy_and_story_study.py` on `is_milestone=1` trainers (Redux: gym/E4/champ/rival/evil/postgame roles, Normal mode).

| Hack | n | Avg team | 6-mon % | Held % | Setup mon % | Pivot % | Hazard % | Synergy % | Top synergies |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Pokemon Heartfelt Gold (`heartfelt_gold`) | 54 | 6.0 | 100.0 | 81.8 | 55.9 | 4.9 | 14.8 | **79.6** | weather_setter 22.2%, weather_engine 18.5%, hazards 14.8% |
| Pokemon Luminescent Platinum (`luminescent_platinum`) | 209 | 5.42 | 80.9 | 94.7 | 16.9 | 9.5 | 40.7 | **77.5** | hazards 40.7%, sash_lead_or_setup 23.0%, orb_status_combo 18.2% |
| Pokemon Radical Red 4.1 (`radical_red_4_1`) | 166 | 5.25 | 71.7 | 97.2 | 30.2 | 17.0 | 21.1 | **72.3** | sash_lead_or_setup 22.3%, pivot_chain 21.7%, hazards 21.1% |
| Boundless Black 2 Layer 2 Redux (`boundless_redux`) | 71 | 4.79 | 46.5 | 85.6 | 32.9 | 18.5 | 26.8 | **69.0** | hazards 26.8%, sash_lead_or_setup 25.4%, pivot_chain 21.1% |
| Pokemon Sterling Silver 1.17 (`sterling_silver`) | 139 | 4.69 | 49.6 | 64.4 | 8.9 | 12.9 | 15.1 | **66.9** | anti_weakness_core 36.7%, hazards 15.1%, pivot_chain 13.7% |
| Pokemon Inclement Emerald (`inclement_emerald`) | 138 | 4.56 | 57.2 | 86.2 | 18.9 | 11.0 | 21.7 | **61.6** | weather_engine 27.5%, hazards 21.7%, orb_status_combo 14.5% |
| Pokemon Unbound (`pokemon_unbound`) | 286 | 4.35 | 33.9 | 78.1 | 16.9 | 4.7 | 18.5 | **59.8** | hazards 18.5%, sash_lead_or_setup 15.0%, anti_weakness_core 11.2% |
| Blaze Black 2 / Volt White 2 Redux 1.4 (`bb2_redux_1_4`) | 230 | 4.12 | 33.5 | 73.8 | 23.3 | 7.5 | 12.2 | **54.8** | anti_weakness_core 20.9%, sash_lead_or_setup 17.8%, hazards 11.3% |
| Pokemon Photonic Sun / Prismatic Moon (`photonic_sun_prismatic_moon`) | 89 | 4.04 | 33.7 | 91.9 | 15.3 | 3.9 | 15.7 | **53.9** | anti_weakness_core 16.9%, hazards 15.7%, weather_engine 9.0% |
| Pokemon Blaze Black / Volt White (`blaze_black_1`) | 123 | 3.93 | 40.7 | 56.0 | 18.2 | 5.2 | 18.7 | **52.0** | hazards 18.7%, screens_plus_setup 9.8%, weather_engine 9.8% |
| Pokemon Vintage White Plus (`vintage_white_plus`) | 107 | 3.93 | 28.0 | 69.6 | 16.9 | 1.7 | 0.0 | **46.7** | anti_weakness_core 25.2%, weather_engine 16.8%, orb_status_combo 10.3% |
| Pokemon Renegade Platinum (`renegade_platinum`) | 154 | 3.6 | 33.8 | 63.2 | 13.0 | 4.1 | 9.1 | **42.2** | weather_engine 9.7%, hazards 9.1%, screens_plus_setup 9.1% |
| Pokemon Rising Ruby / Sinking Sapphire (`rising_ruby_sinking_sapphire`) | 223 | 3.66 | 34.5 | 72.5 | 10.3 | 3.4 | 7.6 | **42.2** | orb_status_combo 10.8%, screens 9.4%, weather_engine 8.1% |
| Pokemon Sacred Gold / Storm Silver (`sacred_gold_storm_silver`) | 138 | 4.29 | 48.6 | 22.1 | 12.2 | 3.5 | 5.8 | **40.6** | weather_engine 10.1%, screens_plus_setup 8.7%, white_herb_combo 8.0% |
| Pokemon Eternal X / Wilting Y (Insanity Rebalanced) (`eternal_x_wilting_y`) | 66 | 3.14 | 25.8 | 51.2 | 19.3 | 3.4 | 3.0 | **28.8** | anti_weakness_core 13.6%, weather_engine 7.6%, sash_lead_or_setup 4.5% |
| Pokemon X & Y Legacy (`xy_legacy`) | 592 | 3.02 | 9.8 | 35.9 | 9.9 | 3.2 | 3.5 | **27.0** | weather_engine 6.2%, screens_plus_setup 4.4%, doubles_synergy 3.5% |
| Pokemon Emerald Kaizo (`emerald_kaizo`) | 138 | 5.25 | 64.5 | 93.9 | 6.6 | 1.0 | 0.7 | **26.8** | weather_engine 12.3%, screens 6.5%, screens_plus_setup 3.6% |
| Pokemon FireRed Omega (`firered_omega`) | 140 | 3.06 | 19.3 | 34.0 | 11.7 | 2.3 | 1.4 | **24.3** | weather_engine 10.0%, screens_plus_setup 5.0%, screens 4.3% |

### Interpretation notes

- **Heartfelt** milestones are almost all full 6-mon parties with very high setup density—matches the “intentional prep” player read.
- **Boundless Redux** leads Dynamic-Calc peers on **pivot chains** and matches Radical Red-ish synergy rates while using dual-region Edge caps.
- **Unbound** milestone % mixes Expert/other mode boss rows; regular trainers are minimum-level documented and expand across modes—see [UNBOUND_HEARTFELT_STATS.md](UNBOUND_HEARTFELT_STATS.md).
- Dynamic-Calc packs (**Renegade, BB2 Redux 1.4, etc.**) often have **encounters=0** because those backups are trainer/species/move oriented.

## Species / BST datapoints

| Hack | Species rows | Median BST | Mean BST | Diff pairs (old→new) | Mean ΔBST |
| --- | ---: | ---: | ---: | ---: | ---: |
| `bb2_redux_1_4` | 284 | 480 | 455.2 | 284 | 18.8 |
| `blaze_black_1` | 162 | 480 | 476.4 | 162 | 28.3 |
| `emerald_kaizo` | 392 | 420 | 413.1 | 392 | 5.9 |
| `eternal_x_wilting_y` | 377 | 493 | 474.1 | 377 | 13.7 |
| `firered_omega` | 17 | 450 | 446.4 | 17 | 74.7 |
| `heartfelt_gold` | 1494 | 475 | 454.0 | 0 | — |
| `inclement_emerald` | 1212 | 472 | 448.5 | 1212 | 3.3 |
| `luminescent_platinum` | 280 | 465 | 446.2 | 280 | 16.8 |
| `photonic_sun_prismatic_moon` | 546 | 495 | 481.7 | 546 | 9.6 |
| `pokemon_unbound` | 1262 | 465 | 444.5 | 0 | — |
| `radical_red_4_1` | 1026 | 460 | 430.9 | 1026 | 0.0 |
| `renegade_platinum` | 167 | 462 | 438.6 | 167 | 25.6 |
| `rising_ruby_sinking_sapphire` | 824 | 460 | 439.4 | 824 | 4.0 |
| `sacred_gold_storm_silver` | 167 | 460 | 436.2 | 167 | 16.4 |
| `sterling_silver` | 337 | 500 | 467.7 | 337 | 28.9 |
| `vintage_white_plus` | 285 | 500 | 476.8 | 285 | 36.3 |
| `xy_legacy` | 489 | 460 | 438.6 | 489 | 14.9 |
| `boundless_redux` | 1073 | — | — | 55 note buffs | 68.2 |

Heartfelt/Unbound `*_old` fields are often NULL (configured corpus, not vanilla diffs). Redux BST deltas come from `balance_species.json` notes.

## Cap systems (selected)

| Project | Documented style | Key numbers / notes |
| --- | --- | --- |
| Heartfelt Gold | Post-victory EXP caps + optional Center NPC | Johto 24→65 then League/Kanto; Staraptor Lv34 aligns with post-Whitney 34 ([PREP_WINDOW_LEARNINGS.md](PREP_WINDOW_LEARNINGS.md)) |
| Unbound | Optional Capped Share; mode-dependent fairness | Gym windows Vanilla/higher-diff from community guide config; Insane framed unfair by creator |
| Boundless Redux | Full-game Edge EXP | Unova 13–52, late 57/62; Johto 66–80→90 ([difficulty_rules.c](../../src/difficulty_rules.c)) |
| Boundless L1 | Vanilla hook + Johto ladder | Late Unova can surface as **74**; Johto 76+2×badge |
| Radical Red | Soft anti-overlevel + modes | See creator callouts |
| Legacy Hard | Caps without changing trainers | Creator doctrine in callouts |
| Renegade Platinum | No enforced caps (creator framing) | Enhancement model |

## Boundless Redux extras

- Signature abilities **154**, signature moves **140
- Curriculum milestones **62**, economy items **133**, marts **24
- Caps: Unova `[13, 18, 24, 30, 35, 41, 47, 52]` late `[57, 62]`; Johto `[66, 68, 70, 72, 74, 76, 78, 80, 90]`

## Learnings to carry into design

From [PREP_WINDOW_LEARNINGS.md](PREP_WINDOW_LEARNINGS.md) and stats above:

1. Audit each gym window as **cap + species + evo/Mega + items + moves**, not cap alone.
2. Prefer **discover early / activate later** (Starly + Staraptite before Whitney; Staraptor at 34).
3. Redux already shows strong **hazard + pivot** gym fingerprints; Heartfelt still leads **setup** density—hunt Power Herb–style item/move enablement.
4. Label extreme modes honestly (Unbound Insane / RR Hardcore) or keep Legacy-style “same trainers, harder rules.”
5. Publish cap ladders where players plan (Heartfelt guide pattern; Boundless strategy guide).

## Related docs

- [PREP_WINDOW_LEARNINGS.md](PREP_WINDOW_LEARNINGS.md)
- [BATTLE_AI_DESIGN.md](BATTLE_AI_DESIGN.md) (XY Legacy first)
- [CREATOR_AND_PLAYER_CALLOUTS.md](CREATOR_AND_PLAYER_CALLOUTS.md)
- [UNBOUND_HEARTFELT_STATS.md](UNBOUND_HEARTFELT_STATS.md)
- [HEARTFELT_GOLD.md](HEARTFELT_GOLD.md) · [POKEMON_UNBOUND.md](POKEMON_UNBOUND.md)
- [REDUX_VS_LEGACY_COMPARISON.md](REDUX_VS_LEGACY_COMPARISON.md)
- Charts: [unbound_heartfelt_bb2_comparison.html](unbound_heartfelt_bb2_comparison.html), [unbound_heartfelt_team_synergy.html](unbound_heartfelt_team_synergy.html)
- Research suite: [research/README.md](../../research/README.md)

## Reproduce

```bash
PYTHONPATH=. python3 research/ingest_unbound_heartfelt.py
PYTHONPATH=. python3 research/ingest_radical_red.py
PYTHONPATH=. python3 research/ingest_dynamic_calc.py
PYTHONPATH=. python3 research/ingest_xy_legacy.py
PYTHONPATH=. python3 research/analyze_tracked_hacks.py
PYTHONPATH=. python3 -m unittest research.test_unbound_heartfelt
```

SQLite and `research/sources/` caches are gitignored; scripts + lockfiles + generated docs/JSON under `docs/legacy_research/` are what belong in git.
