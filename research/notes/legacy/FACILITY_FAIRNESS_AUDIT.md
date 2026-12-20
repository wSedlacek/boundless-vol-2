# Battle facility fairness — Subway / PWT (#67, #94)

[Compiled facility review](P3_FOLLOW_UP.md#facility-review) includes the six archives, partner samples, repairs and guide rematch goals.

Research date: 2026-12-15. Documentary audit citing [REDUX_VS_LEGACY_COMPARISON.md](REDUX_VS_LEGACY_COMPARISON.md) priorities **#9–#10** and FEATURE / redux claims. Not a full binary dump of every facility NARC row in this note.

## Legacy bar

Every Legacy game overhauled its signature facility (Crystal Tower floors, Emerald Frontier anti-RNG, XY Chateau / Maison). Boundless invested postgame into **Johto + Multiverse superbosses**, while native **Battle Subway / PWT / Black Tower** were historically “largely untouched” in the comparison essay — then Redux added a **Law 3 sanitization pass** on facility set NARCs.

## Boundless Redux claims (shipped data)

| Claim | Source |
| --- | --- |
| **7,136** Battle Subway & PWT sets cleared of evasion / OHKO / flinch RNG cheese | [redux/README.md](../redux/README.md), [FEATURE_CATALOG.md](../FEATURE_CATALOG.md) |
| Law 3 story-trainer ban list (BrightPowder, Quick Claw, King’s Rock, Double Team, Minimize, OHKO) | REDUX_VS_LEGACY + doctrine |
| Ingo/Emmet curated cameo exists in curriculum | [boundless_prep_windows.json](boundless_prep_windows.json) |
| Full vanilla archive tables may still be incomplete vs JSON | [LAW3_RNG_AUDIT.md](LAW3_RNG_AUDIT.md) if present |

## Fairness checklist

| Check | Status |
| --- | --- |
| Story / milestone trainers Law 3 clean | Enforced in Redux validation culture |
| Subway/PWT set NARCs sanitized (7136) | **Documented shipped** |
| Facility AI uses Cascade overhaul | Engine-wide OV 167 hooks; facility-specific QA open |
| Extreme-mode facility fairness (Unbound Frontier Demo pattern) | Backlog **#70** P3 — N/A until extreme mode exists |
| Themed reward ladders like Legacy Tower | **Not** a Redux goal today — Johto/superbosss absorb postgame fantasy |

## Open work

1. Spot-check remaining BrightPowder / OHKO / Sheer Cold / Double Team in facility dumps if any legacy archive tables sit outside the 7,136 sanitized sets ([LAW3_RNG_AUDIT.md](LAW3_RNG_AUDIT.md)).
2. Confirm PWT open timing vs Split 3 for EV/Power Item culture ([EV_AND_COMPETITIVE_TOOLS_TIMING.md](EV_AND_COMPETITIVE_TOOLS_TIMING.md)).
3. Player FAQ line: facilities should feel like **set skill checks**, not RNG robbery — same Law 3 spirit as gyms.
