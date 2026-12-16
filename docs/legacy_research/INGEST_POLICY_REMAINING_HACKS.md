# Ingest policy — Elite Redux, Emerald Imperium, Cascade W2

Research date: 2026-12-15. Decision for backlog **#46**. Schema pointer for **#54** links to [research/README.md](../../research/README.md#unbound-and-heartfelt-gold-imports).

---

## Decision: callouts-only (until public trainer dumps exist)

| Hack | Ingest status | Rationale |
| --- | --- | --- |
| **Pokémon Elite Redux** | **Callouts-only** | Creator thread + [elite_redux.md](../../research_notes/battle_ai_design/elite_redux.md); no stable open `trainers.json` / calc dump in repo lockfile |
| **Pokémon Emerald Imperium** | **Callouts-only** | PokéCommunity feature list + QoL notes in [CREATOR_AND_PLAYER_CALLOUTS.md](CREATOR_AND_PLAYER_CALLOUTS.md); no ingested sqlite cohort |
| **Cascade White 2** | **Callouts-only** (trainer tables) | AI/scripts partially mirrored via Boundless `src/ai_overhaul.c` + [cascade_white_boundless.md](../../research_notes/battle_ai_design/cascade_white_boundless.md); upstream `CascadeWhiteAI.md` gitignored — quantitative trainer ingest **optional #55** |

**When to upgrade to full ingest:**

1. Published, version-pinned **trainer export** (JSON/JS) with license compatible with `research/` pipeline.
2. Entry in `research/comparison_sources.lock.json` with SHA-256.
3. Row in [TRACKED_HACKS_FULL_REPORT.md](TRACKED_HACKS_FULL_REPORT.md) coverage matrix.

Until then, **do not** fabricate milestone stats in `tracked_hacks_stats.json` for these three — cite qualitative notes only.

---

## What callouts-only includes (allowed)

- Creator-primary difficulty/cap/QoL quotes ([CREATOR_AND_PLAYER_CALLOUTS.md](CREATOR_AND_PLAYER_CALLOUTS.md))
- Battle AI posture one-liners ([BATTLE_AI_DESIGN.md](BATTLE_AI_DESIGN.md))
- UX proposals borrowing patterns ([CAP_UX_PROPOSALS.md](../redux/CAP_UX_PROPOSALS.md)) — labeled **not shipped**

---

## What callouts-only excludes (deferred)

- `analyze_tracked_hacks.py` synergy %, BST milestone tables for ER/EI/CW
- Prep-window JSON rows keyed to their gym badges
- Automated HTML comparison charts for these hacks

---

## Unbound / Heartfelt schema pointer (#54)

Quantitative imports for **Unbound** and **Heartfelt** use four SQLite extensions documented in [research/README.md § Unbound and Heartfelt Gold imports](../../research/README.md#unbound-and-heartfelt-gold-imports):

| Table | Purpose |
| --- | --- |
| `research_import_sources` | URL, revision, version, authority, hash |
| `research_source_records` | Raw JSON/CSV fields |
| `item_availability` | Pickups, shops, wild-held, uncertainty flags |
| `progression_caps` | Documented post-victory cap updates (`badge_cap` style) |

Regenerate: `PYTHONPATH=. python3 research/ingest_unbound_heartfelt.py` then `analyze_unbound_heartfelt.py`.

**Note:** Backlog **#54** “UH tables documented” = this pointer + README section — not a duplicate schema dump in `docs/`.

---

## Related

- [research/README.md](../../research/README.md) — Yellow/Crystal/Emerald/Run & Bun ingested; ER/EI/CW explicitly callouts-only line 51
- [RESEARCH_ACTION_BACKLOG.md](RESEARCH_ACTION_BACKLOG.md) **#46**, **#54**, **#55**