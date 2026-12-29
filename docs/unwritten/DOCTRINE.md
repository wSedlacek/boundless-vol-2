# The Unwritten doctrine

Unwritten follows the same 23 laws as Vol. II. The [Vol. II doctrine](../unwritten/reference/DESIGN_PHILOSOPHY.md#8-the-enforceable-vol-ii-doctrine-23-non-negotiable-laws) states each law. This page says what each one means across three acts with three fresh starts, two protagonists and three level curves.

A law is either **inherited**, because Unwritten plays on Vol. II's Pokémon, moves and items, or **converted**, because Vol. II wrote it for one Unova journey followed by a Johto postgame. No law is waived. The limits themselves live in the checkers and in `data/unwritten/`, not here.

## I. Progression and difficulty

| Law | In Unwritten |
| --- | --- |
| 1. Build backward from bosses | Converted. Each act has its own exams. `level_curve.json` sets their caps and is matched to the C tables. |
| 2. Keep the curve on the badges | Converted. Wild tables and teams climb through each act's own badge order. Act III starts low again and runs mainland first, from Morty to Clair, so Vol. II's postgame Johto caps no longer apply. |
| 3. Three difficulties | Inherited engine, converted tiers. Every trainer gets IVs, EVs and a nature from Vol. II's rules, using the split whose level cap the act has reached. |
| 4. Distinct Challenge teams | Converted. Every Act I leader, Elite Four member, N and Ghetsis brings a different team on Challenge. A leader with fewer than six Pokémon gains one. A full team swaps one. |

## II. Pokémon, kits and Megas

| Law | In Unwritten |
| --- | --- |
| 5. Evolutions and learnsets | Inherited. |
| 6. Abilities and useful moves | Inherited. |
| 7. Signature moves and abilities | Inherited, and applied to every authored team in the three acts. |
| 8. Mega Evolution | Converted. Each act has its own stone rewards, and the player must be able to catch the partner in that act by the time the stone arrives. Wild Pokémon never appear as Megas. |

## III. Wild Pokémon and the economy

| Law | In Unwritten |
| --- | --- |
| 9. Wild strength | Converted. A table takes the base stat ceiling of the Vol. II split with the same level cap. The partner of a Mega Stone may exceed it in the split that awards the stone. |
| 10. Habitat | Converted. Vol. II's biome and climate rules cover the Black and Johto tables. Black's roads keep their older ecology, and special encounters stay distinct from ordinary grass. Act I holds other starters back until the player has two badges. |
| 11. Account for every species | Each National Dex entry needs an active encounter, gift, forward evolution path or explicit [Sinnoh reservation](../../data/unwritten/placements.json). A reserved species with an active source also fails. Check event access in play, since a script match alone cannot prove a player can reach it. |
| 12. Items and gifts | Inherited marts and pricing. Act I gifts, trades and statics have their own specs. |

## IV. Milestones and fair battles

| Law | In Unwritten |
| --- | --- |
| 13. Teach, then test | Converted. Every Act I leader names answers in `curriculum.json`. Each Act II and Act III leader needs three wild answers the player can own by then. Hints and guide text may only name what the team brings. |
| 14. No robbery by luck | Inherited, for every team. This includes the moves Black gave its route trainers. |
| 15. Legal, coherent sets | Inherited, for every team. Each team uses distinct species after scaling, including Challenge parties. Only Fisherman Mick on Route 13 in Act I may repeat a species, and only with six Magikarp. Replacement Pokémon learn moves suited to their level. |
| 16. The ace comes last | Inherited, measured against each act's caps. |
| 17. Brisk routes | Converted. Team size and held items are counted per region. |
| 18. Checkpoints and tactics | Converted. Each Challenge team has its own Unwritten plan in `route_tactics.json`, two answers, and no repeated tactic within a stretch of the campaign. |
| 19. Show the prize | Converted. The guide shows Unwritten's team, tactic and prize, not Vol. II's. |

## V. Encounter odds and AI

| Law | In Unwritten |
| --- | --- |
| 20. Early encounters | Converted. Every act opens with a new team, so each one has its own minimum of separate areas and needs a second source for every answer. |
| 21. Reliable counters | Converted. `progression_policy.json` holds reviewed odds of catching an answer, before and after losing the best area. |
| 22. Opening stress test | Converted in part. The odds must hold for every starter branch in Act I. Vol. II's battle simulation has not been ported, so it says nothing about how Act I or Act III openings play. Use the testbed for that. |
| 23. Sets the AI can play | Inherited. Partner moves are rejected in Singles. |

## Checking it

```sh
make validate-unwritten    # no ROM needed, also in CI
make doctrine-unwritten    # Vol. II's own validator over the three acts, needs the Vol. II ROM
```

- `validate_unwritten_trilogy.py` owns the converted laws. Wild tables are judged in [`wild_laws.py`](../../tools/unwritten/wild_laws.py) and teams, text and odds in [`team_laws.py`](../../tools/unwritten/team_laws.py).
- [`doctrine.py`](../../tools/unwritten/doctrine.py) runs Vol. II's validator over Act II, the postgame and each authored Act I and Act III team. Run it after changing teams or Vol. II balance.
- **Build the pak after changing wild tables** (`make 3ds-unwritten-pak`). Only the build checks Pokédex habitat pages, which hold 30 species and must keep their order because saves refer to them by position.
- **Refresh the guide before validating.** Act III's route teams are rescaled while the game is built. The doctrine check compares exported parties with the rebuilt teams and rejects stale exports.
- **Raise a reviewed floor when a table improves. Never lower one to clear a failure.**
- **Edit `data/unwritten/` directly, then run `tools/unwritten/build_dex_manifest.py`.** It recomputes the trilogy Pokédex counts and shared-route residents and keeps the hand-written succession notes. The validator fails when they are out of date.
