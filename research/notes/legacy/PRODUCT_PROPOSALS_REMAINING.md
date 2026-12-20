# Remaining product proposals (P3 backlog stubs)

Research date: 2026-12-15. Documentary proposals for backlog **#55, #58–#60, #66, #68–#70, #92–#93**. **Not shipped.**

## #55 Cascade W2 trainer ingest

Stay **callouts-only** until a license-clean trainer export exists ([INGEST_POLICY_REMAINING_HACKS.md](INGEST_POLICY_REMAINING_HACKS.md)). Boundless already runs CW AI via `src/ai_overhaul.c`.

## #58 / #92 Mission-log discovery

Unbound Mission Log pattern: log collectibles when found. Boundless analogue: Strategy Guide **sidequest / item checklist** synced to live save (Trainer Profile LiveSync already exists) — productize a “found / not found” mission list rather than new overworld UI first.

## #59 In-guide at-cap planner

Ship as guide feature: per-badge **cap**, **boss ace level**, **intended solutions** from curriculum JSON (already in prep-window export). Damage calc remains optional third-party; Boundless guide can deep-link species pages.

## #60 Dual-build NDS vs 3DS notes

Cross-platform parity is a first-class skill ([`.agents/skills/cross-platform-testing/SKILL.md`](../../.agents/skills/cross-platform-testing/SKILL.md)): shared 1 MiB saves, `make test-parity` from `bw2-3ds`. Player-facing: document that **Redux balance data is shared**; UI themes / CIA packaging may differ — point to FEATURE_CATALOG 3DS backports.

## #66 DexNav timing

Already shipped: native-BW2 DexNav UI ([FEATURE_CATALOG.md](../FEATURE_CATALOG.md)). Unbound lesson was “not too early.” Audit whether Boundless DexNav unlock is story-gated; if always-on, accept as intentional QoL vs Unbound’s pre-Gym-3 compromise.

## #68 Center cap-override NPC

Heartfelt optional Center NPC. Boundless already allows **mid-run difficulty switch** (Easy lifts caps). Proposal: **do not** add a second cap NPC unless Easy mode is insufficient — avoids two sources of truth ([CAP_TOGGLE_SAFETY.md](CAP_TOGGLE_SAFETY.md)).

## #69 Downgrade-only difficulty at Centers

Elite Redux pattern. Boundless Key System already allows stepping down to Easy freely and stepping up with EXP pause. Closer to ER than to locked ladders — **no change required**; document in [DIFFICULTY_MODE_COPY.md](../redux/DIFFICULTY_MODE_COPY.md).

## #70 Fair facility if extreme mode exists

Unbound Frontier Demo for Insane. Boundless Challenge is **retuned but fair** (decision log). Battle Subway/PWT already Law-3 sanitized. Only if a future “Insane” tier appears should a **fair facility** be mandatory.

## #93 Postgame rematch + Nat Dex

Unova rematches at 64–66 already exist ([REMATCH_AND_BONUS_PREP.md](REMATCH_AND_BONUS_PREP.md)). Nat Dex / postgame encounter unlocks are Redux complete; keep rematch briefings updated in Gym Guide proposals.
