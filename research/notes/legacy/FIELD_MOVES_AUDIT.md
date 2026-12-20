# Field moves / HM audit (#64)

Research date: 2026-12-15. Grep of Boundless docs + FEATURE catalog vs Unbound / Legacy removable-HM patterns. **Not** a ROM script walk of every Cut tree.

## Peer patterns

| Hack | Pattern | Cite |
| --- | --- | --- |
| **Pokémon Unbound** | HM compatibility can work **without** occupying a moveslot; postgame ADM removes party HM dependence | [POKEMON_UNBOUND.md](POKEMON_UNBOUND.md) |
| **Emerald / XY Legacy** | Removable HMs; permanent Cut/Rock Smash props; expanded HM learnsets | [legacy_research README](README.md), [XY_LEGACY.md](XY_LEGACY.md) |
| **Crystal / Yellow** | Removable HMs as QoL staple | Cross-series matrix in README |

## Boundless today (documentary)

| Area | Status | Evidence |
| --- | --- | --- |
| **Badge / progression HMs** | Still progression-gated (Cut Split 1, Strength Split 3, Surf & Fly Split 5, Waterfall Split 8) | [redux/README.md](../redux/README.md) progression table |
| **HM Move Relearner** | Shipped via Boundless Extra Collection | [FEATURE_CATALOG.md](../FEATURE_CATALOG.md) Extra Collection row |
| **Unbound-style “use HM without slot”** | **Not** claimed in FEATURE / redux player docs | Unbound note: relearner alone ≠ equivalent |
| **Definitive EV/IV editor / stylist** | Explicitly **excluded** from Boundless | FEATURE “Explicitly Excluded” |
| **Bag sort for TM/HM pocket** | Shipped | `src/bag_autosort.c` |

## Audit questions (open)

1. Can players freely forget field moves via Move Deleter / Relearner without softlocking story obstacles?
2. Are any Redux learnset cuts removing the only early Cut/Surf teacher for a mon used as HM slave?
3. Should Boundless pursue Unbound “field use without slot,” or keep Gen 5 badge + moveslot identity with strong Relearner QoL?

## Recommendation

Treat **HM Move Relearner + published unlock table** as the current QoL bar. Any Unbound-compatible field-use change needs a dedicated script QA pass (every Cut/Strength/Surf/Waterfall/Fly lock) before adoption — same caution as [POKEMON_UNBOUND.md](POKEMON_UNBOUND.md).
