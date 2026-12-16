# At-cap team strength expectations (#18)

Research date: 2026-12-15. Structural table from `data/redux/curriculum.json` **incoming caps** + [boundless_prep_windows.json](../legacy_research/boundless_prep_windows.json) **ace levels/species**. Not a blind playtest (backlog **#71**).

UX sketch: [CAP_UX_PROPOSALS.md](CAP_UX_PROPOSALS.md) Proposal D. Mode copy: [DIFFICULTY_MODE_COPY.md](DIFFICULTY_MODE_COPY.md).

## How to read the table

| Column | Meaning |
| --- | --- |
| Cap (N) | Curriculum `cap` — Normal Edge EXP ceiling entering the fight |
| Cap (C) | Approximate Challenge ceiling = Normal + Unova zone offset `1+(gymIndex>>1)` for Gyms 1–8 (`13→14` … `52→56`); Johto Challenge uses `+4` on shared IDs ([FEATURE_CATALOG.md](../FEATURE_CATALOG.md)) |
| Ace Lv | Prep-window `ace_levels.Normal` (Challenge ace Lv often matches Normal on early gyms; roster/IVs differ) |
| Player expectation | Documentary guide text — Edge design assumes **player ace ≈ cap** |

## Unova gyms & League

| Milestone | Cap (N) | Cap (C) ≈ | Ace Lv (N) | Ace species (N) | Player expectation |
| --- | ---: | ---: | ---: | --- | --- |
| Cheren | 13 | 14 | 13 | Lillipup | 3–4 mons; first STAB; Set / no bag |
| Roxie | 18 | 19 | 18 | Whirlipede | Poison answers; Lum line arrives Castelia specialty band |
| Burgh | 24 | 26 | 24 | Leavanny | Sticky Web / Mega Scizor awareness; mid-evo carries OK |
| Elesa | 30 | 32 | 30 | Zebstrika | Pivot answers; Ground / thick skins |
| Clay | 35 | 38 | 35 | Excadrill | Sand answers; fuller team of 5–6 |
| Skyla | 41 | 44 | 41 | Swanna | Tailwind HO answers; evolved Electric/Rock/Steel |
| Drayden | 47 | 51 | 47 | Haxorus | Ice / Fairy / Dragon checks at full evo |
| Marlon | 52 | 56 | 52 | Jellicent | Rain / Water pressure; team of 6 |
| Colress / Ghetsis | 57 | 61 | — | — | Post-Gym 8 Plasma climax |
| Unova E4 | 60 | 64 | — | — | League mart catch-up band |
| Champion Iris | 62 | 66 | 62 | Haxorus | Full coverage; Rare Candy available |

## Johto Act I anchors

| Milestone | Cap (N) | Ace Lv (N) | Ace species (N) | Player expectation |
| --- | ---: | ---: | --- | --- |
| Chuck | 66 | 66 | Poliwrath | Postgame Fighting answers; team already at Unova League strength |
| Jasmine | 68 | 68 | Steelix | Steel / Ground / Fire plan |
| Morty | 70 | 70 | Gengar | Ghost / status answers; setup sponsors if engines require |

Full export (all 62 milestones): [BOUNDLESS_PREP_WINDOWS.md](../legacy_research/BOUNDLESS_PREP_WINDOWS.md).

## IV / EV band at cap

| Mode | Typical player-facing enemy band | Source |
| --- | --- | --- |
| Easy | Light organic IVs / low EVs | Law 12 / [DIFFICULTY_ANATOMY.md](../DIFFICULTY_ANATOMY.md) |
| Normal | Mid-tier `TR3D` (ramps to high EVs late) | [MILESTONES_AND_BOSSES.md](MILESTONES_AND_BOSSES.md) |
| Challenge | Competitive spreads; late **508 EV** on pinnacle aces | Same |

**Guide one-liner:** *“If your ace is under the listed cap by more than a couple of levels on Normal/Challenge, Edge EXP will not let wild grinding close the gap — use candies, trainers in-band, or swap in underleveled catches.”*
