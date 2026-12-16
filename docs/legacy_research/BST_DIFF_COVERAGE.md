# Vanilla BST diff coverage in research DB (#50)

Research date: 2026-12-15. Query against `research/romhack_analysis.sqlite` → `species_changes`.

| Hack | Species rows | Rows with `bst_old` | Mean ΔBST |
| --- | ---: | ---: | ---: |
| `heartfelt_gold` | 1494 | **0** | — |
| `pokemon_unbound` | 1262 | **0** | — |
| `yellow_legacy` | 151 | **0** | — |
| `crystal_legacy` | 251 | **0** | — |
| `emerald_legacy` | 387 | **0** | — |
| `radical_red_4_1` | 1026 | 1026 | 0.0 (packed as absolute new, old=new in this ingest) |

## Finding

Heartfelt / Unbound / Legacy GBC–GBA imports store **configured corpora**, not paired vanilla diffs (`bst_old` NULL). Cross-hack “mean ΔBST” in [tracked_hacks_stats.json](tracked_hacks_stats.json) remains meaningful mainly for Dynamic-Calc / Redux note-based buffs.

**To get real UH/Legacy ΔBST:** join against vanilla baselines already in DB (`bb2` / Gen baselines) in a future `analyze_*` pass — not available from UH source tables alone today.
