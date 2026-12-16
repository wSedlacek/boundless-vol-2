# Species prep — learnsets, evos, trades, signatures (#85–#90)

Research date: 2026-12-15. Structural scan of Redux JSON. Addresses backlog **#85–#90** at documentary depth (not per-species playtest).

## Signature governance (#90)

| Asset | Count | File |
| --- | ---: | --- |
| Signature moves | **140** (`sacred` 45 / `canonical` 24 / `archetype` 71) | `data/redux/signature_moves.json` |
| Signature abilities | **154** (`sacred` 59 / `canonical` 74 / `archetype` 21) | `data/redux/signature_abilities.json` |

Doctrine: Law 8u / 8v in [REDUX_PHILOSOPHY.md](../REDUX_PHILOSOPHY.md) — Fun Factory with rejection gates; validator blocks unauthorized leaks across learnsets & trainers.

**Prep payoff ask:** archetype signatures (Sticky Web, Shell Smash, Quiver Dance, …) should land **at or before** the gym that teaches the exam — verify via prep-window TM/learnset inventory (#5) when filling per-gym sheets.

## Evolution timing (#86)

`balance_species.json` → `evolutions` (**32** smoothed lines). Examples:

| Line | Change (from notes) | Prep intent |
| --- | --- | --- |
| Larvesta → Volcarona | 59 → **44** | Usable before Drayden/Marlon |
| Zweilous → Hydreigon | 64 → **54** | Ready after Marlon 52 for Plasma/E4 |
| Pawniard → Bisharp | 52 → **38** | Usable for Skyla |
| Bisharp → Kingambit | 64 → **56** | Usable for E4 |
| Rufflet/Vullaby finals | 54 → **40** | Mid Unova flyers |
| Mienfoo → Mienshao | 50 → **38** | Fighting answers earlier |

Full list in `balance_species.json` `evolutions[]`. Player-facing: [POKEMON_CHANGES.md](../redux/POKEMON_CHANGES.md).

## Learnsets before BST (#85)

Redux doctrine prioritizes **learnset / ability / evo timing** ahead of raw BST nudges (Legacy playbook echoed in [README.md](README.md) goals). Evidence of shipment:

- **883** custom learnsets; Law 8x “0 broken kits” on FE National Dex species ([FEATURE_CATALOG.md](../FEATURE_CATALOG.md)).
- Weak Unova/Johto lines should get **early STAB / coverage** under incoming caps — use [BOUNDLESS_PREP_WINDOWS.md](BOUNDLESS_PREP_WINDOWS.md) intended solutions as the checklist, not BST tables alone.

## In-game trades as type tools (#87)

`trades_gifts.json`: **35** trades + **11** gift patches + **122** static clamps.

| Split | Trades (count) | Example drought tools |
| ---: | ---: | --- |
| 3 | 2 | Route 4 Cottonee ↔ Petilil **+ Sun Stone** (Grass/Fairy into Burgh/Elesa band) |
| 5 | 1 | (see JSON — midgame specialty) |
| 7 | 1 | Late Unova |
| 9 | 31 | Postgame / Xtransceiver bulk |

**Read:** Early overworld trades are sparse but **intentional** (Sun Stone Petilil/Cottonee). Most volume is postgame Xtransceiver — fine for Nat Dex, weak as pre-gym drought patches. Opportunity: add 1–2 Split 0–2 trades if blind tests show type holes (#71).

## Signpost mechanics early (#88)

Curriculum already signposts engines (Cheren Work Up TM identity, Burgh Mega Scizor, Elesa Volt Switch). XY Pinsirite-in-Santalune pattern → Boundless Mega stones with Law 6d pre-obtainability. Guide should teach **mechanic name** before dumping Mega spoilers ([GYM_GUIDE_TIPS_PROPOSAL.md](GYM_GUIDE_TIPS_PROPOSAL.md)).

## Wild BST / encounter pacing (#89)

Cross-check Splits 6–7 wild curves vs Drayden/Marlon caps using [WILD_ENCOUNTERS.md](../redux/WILD_ENCOUNTERS.md) + Law 8n monotonic Spring BST claims — detailed route math deferred; flag if wild max levels sit far under Edge caps (catch-up candy dependence).
