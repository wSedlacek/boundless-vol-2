# Item guide honesty policy

Research date: 2026-12-15. Addresses backlog **#23** (script-grant lesson), **#24** (outdated external guides).

---

## Policy (canonical sources)

When documenting **where items come from** or **what players should buy before boss X**:

1. **Prefer live Redux data** — `data/redux/economy_marts.json`, `economy_items.json`, `hidden_grottos.json`, `trades_gifts.json`.
2. **Prefer the Strategy Guide / PWA** generated from those specs (`docs/redux/ITEMS_AND_MARTS.md`, [boundless.pokebw.dev](https://boundless.pokebw.dev/)).
3. **Label uncertainty** — “structural scan” vs “playtest verified” (same split as [DESIGN_DECISION_LOG.md](DESIGN_DECISION_LOG.md) structural vs feel).

**Do not** treat the following as current Boundless truth without cross-check:

| Source | Why outdated / risky |
| --- | --- |
| Vanilla BW2 wikis | Marts, TMs, and items differ under Redux Law 9 |
| Pre-Redux BB2 Layer 1 guides | Caps, rosters, and economy changed |
| Third-party ROM hack item dumps | Wrong game / wrong version |
| Heartfelt **Item-Locations.md** (historical) | Author-marked **Retiled / not audited** ([HEARTFELT_GOLD.md](HEARTFELT_GOLD.md)) |
| Heartfelt v22 pickup CSV alone | May not match live event scripts after engine retile |

---

## Script-grant lesson — Heartfelt v1.0.8 (#23)

**Creator fact:** hg-engine expanded items broke DSPRE event numbering; v1.0.8 used **explicit script grants** for affected pickups and swapped some rewards ([v1.0.8 release](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/RELEASE-NOTES-HEARTFELT-v1.0.8.md), [HEARTFELT_GOLD.md](HEARTFELT_GOLD.md)).

**Boundless takeaway:**

| Lesson | Application |
| --- | --- |
| Pickup tables ≠ player obtainability | Document **scripted gifts** and **mart clerks** separately in economy audits |
| Historical Markdown guides drift | Regenerate player docs from JSON; mark static wikis **stale** |
| Transparency when automation breaks | If a field item is moved to NPC dialogue, **say so** in patch notes / guide changelog |

**Heartfelt parallel for Boundless:** Redux `economy_items.json` records **reason** strings per replacement — use those as the honesty trail when guide text disagrees with memory.

---

## External guide handling (#24)

| Action | When |
| --- | --- |
| **Link with version + date** | Citing peer hacks (Unbound, RR) for design, not item routes |
| **“Outdated — see boundless.pokebw.dev”** | YouTube walkthroughs, Reddit pin threads pre-Redux 1.4 |
| **No silent merge** | Do not import foreign hack item routes into Boundless docs without JSON proof |

---

## Maintainer checklist

1. After economy JSON edits, run / refresh [ITEMS_AND_MARTS.md](../redux/ITEMS_AND_MARTS.md) pipeline if applicable.
2. Spot-check 3 high-traffic items (Ability Capsule, Power Herb, Lum Berry) against marts + guide.
3. Note script-granted items in `economy_items.json` **reason** field in player-facing changelog when relevant.

---

## Related

- [EV_AND_COMPETITIVE_TOOLS_TIMING.md](EV_AND_COMPETITIVE_TOOLS_TIMING.md)
- [ECONOMY_STATUS_AND_SETUP_AUDIT.md](ECONOMY_STATUS_AND_SETUP_AUDIT.md)
- [RESEARCH_ACTION_BACKLOG.md](RESEARCH_ACTION_BACKLOG.md) **#23**, **#24**