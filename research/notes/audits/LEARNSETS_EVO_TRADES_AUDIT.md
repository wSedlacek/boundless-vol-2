# Species prep — learnsets, evos, trades, signatures

Research date: 2026-12-15. Structural scan of Unwritten base JSON (documentary depth, not per-species playtest).

## Signature governance

| Asset | Count | File |
| --- | ---: | --- |
| Signature moves | **146** (`sacred` 48 / `canonical` 28 / `archetype` 70) | `data/unwritten/base/signature_moves.json` |
| Signature abilities | **154** (`sacred` 59 / `canonical` 74 / `archetype` 21) | `data/unwritten/base/signature_abilities.json` |

Doctrine: Laws 7a and 7b in [DESIGN_PHILOSOPHY.md](../../../docs/unwritten/reference/DESIGN_PHILOSOPHY.md) — Fun Factory with rejection gates; validator blocks unauthorized leaks across learnsets & trainers.

**Prep payoff ask:** archetype signatures (Sticky Web, Shell Smash, Quiver Dance, …) should land **at or before** the gym that teaches the exam — verify via the prep-window TM/learnset inventory ([PREP_WINDOW_MEGA_AND_MART_AUDIT.md](PREP_WINDOW_MEGA_AND_MART_AUDIT.md)) when filling per-gym sheets.

## Evolution timing

`balance_species.json` → `evolutions` (**49** evolution adjustments). Examples:

| Line | Change (from notes) | Prep intent |
| --- | --- | --- |
| Larvesta → Volcarona | 59 → **44** | Usable before Drayden/Marlon |
| Zweilous → Hydreigon | 64 → **54** | Ready after Marlon 52 for Plasma/E4 |
| Pawniard → Bisharp | 52 → **38** | Usable for Skyla |
| Bisharp → Kingambit | 64 → **56** | Usable for E4 |
| Rufflet/Vullaby finals | 54 → **40** | Mid Unova flyers |
| Mienfoo → Mienshao | 50 → **38** | Fighting answers earlier |

Full list in `balance_species.json` `evolutions[]`. Player-facing: [POKEMON_CHANGES.md](../../../docs/unwritten/reference/POKEMON_CHANGES.md).

## Learnsets before BST

Unwritten base doctrine prioritizes **learnset / ability / evo timing** ahead of raw BST nudges (Legacy playbook echoed in [Legacy Series Catalog](../legacy/README.md) goals). The base checks cover the following decisions.

- Custom learnsets across the dex; Law 6b checks fully evolved species for viable moves and abilities ([FEATURE_CATALOG.md](../../../docs/nds/FEATURE_CATALOG.md)).
- Weak Unova/Johto lines should get **early STAB / coverage** under incoming caps — use [BOUNDLESS_PREP_WINDOWS.md](BOUNDLESS_PREP_WINDOWS.md) intended solutions as the checklist, not BST tables alone.

## In-game trades as type tools

`trades_gifts.json`: **35** trades + **11** gift patches + **122** static clamps.

| Split | Trades (count) | Example drought tools |
| ---: | ---: | --- |
| 3 | 2 | Route 4 Cottonee ↔ Petilil **+ Sun Stone** (Grass/Fairy after Burgh) |
| 5 | 1 | (see JSON — midgame specialty) |
| 7 | 1 | Late Unova |
| 9 | 31 | Postgame / Xtransceiver bulk |

**Read:** Early overworld trades are sparse but **intentional** (Sun Stone Petilil/Cottonee). Most volume is postgame Xtransceiver — fine for Nat Dex, weak as pre-gym drought patches. Opportunity: add 1–2 Split 0–2 trades if blind playtests show type holes.

## Signpost mechanics early

Curriculum already signposts engines (Cheren Work Up TM identity, Burgh Mega Scizor, Elesa Volt Switch). XY Pinsirite-in-Santalune pattern → Boundless Mega stones with Law 6d pre-obtainability. Gym Guides (`data/unwritten/base/dialogue_hints.json`) teach **mechanic names** without dumping verbatim roster spoilers.

## Wild BST / encounter pacing

For each Black 2 table with active ordinary grass or cave walking, take the first season, weight each of the 12 slots by its encounter rate, then average the resulting BSTs equally across tables. Use the compiled form's Unwritten base stats. The level gap below uses the highest available level in each table and the Normal badge cap. These are split assignments in [the encounter guide](../../../docs/unwritten/reference/WILD_ENCOUNTERS.md), not proof of access before a particular story event.

| Split | Normal cap | Tables | Mean BST | Peak BST / ceiling | Table maxima | Levels below cap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 6 · Drayden | 47 | 23 | 462.36 | 540 / 540 | 39–46 | 1–8 |
| 7 · Marlon | 52 | 7 | 506.25 | 555 / 555 | 42–49 | 3–10 |

Reversal Mountain tops out at 39–40, while Village Bridge and Abundant Shrine reach 46. Seaside Cave 1F tops out at 42, B1F and Route 9 at 43. Those three are the best places to time a late replacement in blind playtests. Giant Chasm's level 49 rolls should not be assumed available for Marlon. A level gap alone cannot tell us how many battles or candies a player needs.

## Seasonal habitats and boss preparation

[Unbound's Route 8 and Heartfelt Gold's early recruits](../other_hacks/UNBOUND_HEARTFELT_STATS.md#implications-for-boundless) informed two decisions. Keep alternatives alongside a seasonal group, and check when a recruit can actually evolve. The encounter rates here come from Unwritten base.

Running the climate check on the unchanged `de29740` data found **40 violations in 17 tables**. Each species/form counts once per active method and season, even when repeated slots increase its odds. To reproduce, run the current validator with that revision's `encounters.json` and filter for `[Law 10a Climate]`.

| Original tables | Findings | Change |
| --- | ---: | --- |
| Humilau and Whirl Islands (5, 214) | 2 | Move Eiscue to winter Surf in Undella Bay and on Route 44. |
| Dragonspiral exterior and Route 44 (27, 166) | 4 | Keep Vanilluxe and Glalie in winter. |
| Castelia Sewers and Mistralton Cave (40, 41, 108) | 3 | Snom moves to winter Route 20. Snorunt joins the Route 7 winter pool. |
| Routes 6 and 7 (107, 111) | 8 | Move both Alolan forms and the snow group to winter. Move Magmar to Reversal Mountain. |
| Celestial Tower (112, 113) | 2 | Yamask and Haunter replace Magmar. |
| Seaside Cave, Route 22, Route 10 and Dark Cave (94, 130, 145, 205) | 16 | Replace year-round snow specialists with cave, coastal and highland species. |
| Mt. Silver Chamber A and Route 45 (143, 182) | 5 | Move Torkoal and Camerupt to Burned Tower rotations, retaining Reversal Mountain. |

Route 6 keeps both Alolan forms at 5% each in winter grass, one split before Undella's Ice Stone. Winter Route 7 shimmering grass offers Snover and Cubchoo at 20% each and Snorunt at 10%. The other half stays available to non-specialists. Snorunt now arrives in Split 5 instead of 2, still ahead of Route 14's Dawn Stone in Split 6. Snom moves from Split 2 to Split 0 at 5% in winter, taking Fidough's slot for that season.

For Zinzolin, the [prep windows](BOUNDLESS_PREP_WINDOWS.md) now point to winter Cubchoo and Reversal Mountain's 10% Magmar in the Interior 1 phenomenon pool. Magby remains in Virbank Complex. Falkner's Froslass is a direct Giant Chasm catch. The validator checks active seasonal slots, method unlocks, forms, catch levels and evolution requirements. Players can select winter from the overworld SELECT menu.
