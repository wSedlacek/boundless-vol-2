# XY Legacy `behaviorLevel` decode (working hypothesis)

Research date: 2026-12-15. **Not** confirmed against pk3DS source for the exact XY Legacy export schema — treat as a measurement plan.

## Observation (corpus)

From `research/sources/xy_legacy_game_data.json` battles:

| behaviorLevel | Approx count | Examples |
| ---: | ---: | --- |
| 0 | 10 | Oliver |
| 1 | 168 | All Gym Leaders, E4, Diantha in export |
| 2–6 | mixed | Various named trainers |
| **7** | 261 | Common route / Chateau rows |
| 128–135 | multi / grunt clusters | Doubles pairs, Flare grunts |

Gym/E4/Champion exporting **`1`** while many regulars export **`7`** means the field is **not** a linear “smarter = higher” IQ scale.

## Hypothesis (Gen 6 AI flag bits)

Community pk3DS-style trainer AI flags are often a bitfield:

| Bit | Name (common) | Value |
| ---: | --- | ---: |
| 0 | Basic | 1 |
| 1 | Strong / EvalAttack | 2 |
| 2 | Expert | 4 |
| … | Setup, Risky, DamagePriority, etc. | 8+ |

So **`7 = Basic|Strong|Expert`** is a frequent “full smart” pack on random trainers, while **`1 = Basic` only** on exported league rows would be surprising if those fights feel hard — implying either:

1. League difficulty is mostly **roster construction**, not AI flags; or  
2. The export’s `behaviorLevel` is **remapped / not raw AI flags** (e.g. behavior enum, double-battle packing, or post-Y-Nouveau script IDs); or  
3. Y Nouveau AI **replaces** flag semantics so the numeric field no longer matches vanilla pk3DS.

Values **≥128** strongly suggest **high bits used for multi battle / special classes** rather than IQ.

## Follow-ups (blocked without deeper RE)

1. Diff vanilla XY trainer AI bytes vs Legacy for Viola/Diantha.  
2. Ask whether Y Nouveau Pawn AI ignores classic flag bits.  
3. Map export schema field → ROM offset in the Legacy website data pipeline.

Until then: use `behaviorLevel` only for **clustering**, not ranking intelligence.
