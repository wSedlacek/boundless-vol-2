# Stat viewer by mode (#65)

Research date: 2026-12-15. Documents **current** IV/EV inspection vs Unbound Stat Scanner progression. Cites [FEATURE_CATALOG.md](../FEATURE_CATALOG.md), [redux/README.md](README.md), root [README.md](../../README.md). Contrast: [REDUX_VS_LEGACY_COMPARISON.md](../legacy_research/REDUX_VS_LEGACY_COMPARISON.md) §2 (note: comparison text may predate BB2 `v1.1.0` Summary toggle — treat player README as authority).

## What ships today

| Tool | Input | Scope | Mode gate? |
| --- | --- | --- | --- |
| **Summary IV/EV inspection** | Press **L/R** on Summary | Own party IVs/EVs | **No** — available from game start on all difficulties (built into BB2 `v1.1.0`) |
| **Battle Scan** | Hold **L/R** opening Pokémon/Summary **in battle** | Enemy team typing/stats/moves/abilities/items | **No** — QoL for all modes (`src/battle_scan.c`) |
| **Battle Info HUD** | In battle | Type icons / effectiveness | All modes |
| **In-game Strategy Guide Pokédex** | OV 302 / 298 | Base stats, abilities, moves, evolutions | All modes |
| **EV/IV Editor** (Definitive) | — | Edit spreads | **Excluded** from Boundless |

## Vs Unbound Stat Scanner

Unbound gates richer scanners by story progress ([POKEMON_UNBOUND.md](../legacy_research/POKEMON_UNBOUND.md)). Boundless chooses **early transparency**: read-only IVs/EVs immediately, without Unbound’s staggered unlock curve and without shipping an editor.

## Mode interaction

| Mode | Viewer behavior | Enemy spreads you are comparing against |
| --- | --- | --- |
| Easy | Same L/R Summary + Battle Scan | Light `TR3D` Easy tier |
| Normal | Same | Mid organic → late high EVs |
| Challenge | Same | Competitive / 508 EV pinnacle aces |

**Product takeaway:** No need for mode-locked IV visibility; difficulty already changes **enemy** `TR3D` tiers. Optional future work: Hidden Power type on Summary (Legacy parity) — not required for #65 documentation.

## Related

- Tooling timing vs first EV-relevant boss: [EV_AND_COMPETITIVE_TOOLS_TIMING.md](../legacy_research/EV_AND_COMPETITIVE_TOOLS_TIMING.md)
