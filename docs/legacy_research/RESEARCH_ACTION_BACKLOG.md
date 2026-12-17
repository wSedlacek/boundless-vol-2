# Research action backlog (items 1–95)

Ranked implementation board derived from the **research TODO mega-list** (sections A–L, Dec 2025). **P0** = ship or unblock core research/product loops; **P1** = high leverage per starter pack / [REDUX_VS_LEGACY_COMPARISON.md](REDUX_VS_LEGACY_COMPARISON.md); **P2** = meaningful polish; **P3** = stretch / nice-to-have.

**Status:** `done` · `in_progress` · `blocked` · `todo`

| Delivered in repo (examples) | Pointer |
| --- | --- |
| Executable balance checks for habitat, preparation, team plans and economy | [BALANCE_AUDIT.md](BALANCE_AUDIT.md) · `make audit-redux` |
| Prep-window thesis + checklist template | [PREP_WINDOW_LEARNINGS.md](PREP_WINDOW_LEARNINGS.md) |
| Cross-hack stats + synthesis | [TRACKED_HACKS_FULL_REPORT.md](TRACKED_HACKS_FULL_REPORT.md), [tracked_hacks_stats.json](tracked_hacks_stats.json) |
| Creator/player callouts | [CREATOR_AND_PLAYER_CALLOUTS.md](CREATOR_AND_PLAYER_CALLOUTS.md) |
| Battle AI (XY first) | [BATTLE_AI_DESIGN.md](BATTLE_AI_DESIGN.md), `research_notes/battle_ai_design/` |
| Unbound + Heartfelt ingest | [UNBOUND_HEARTFELT_STATS.md](UNBOUND_HEARTFELT_STATS.md), `research/ingest_unbound_heartfelt.py` |
| Player cap + prep page | [LEVEL_CAPS_AND_PREP.md](../redux/LEVEL_CAPS_AND_PREP.md) |
| Will/won’t decisions | [DESIGN_DECISION_LOG.md](DESIGN_DECISION_LOG.md) |
| Prep-window JSON (Redux milestones) | [boundless_prep_windows.json](boundless_prep_windows.json) · [BOUNDLESS_PREP_WINDOWS.md](BOUNDLESS_PREP_WINDOWS.md) |
| Player AI FAQ | [BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md) |

---

## A. Prep-window audits (Boundless content)

| # | Item | P | Status | Notes |
| ---: | --- | :---: | :--- | --- |
| 1 | Build **prep-window spreadsheet/JSON** for every Unova + Johto milestone | P0 | done | [boundless_prep_windows.json](boundless_prep_windows.json) from `curriculum.json` + trainer specs |
| 2 | Heartfelt **discover early / power later** hunt (Starly / Staraptite pattern) | P1 | done | [PREP_WINDOW_MEGA_AND_MART_AUDIT.md](PREP_WINDOW_MEGA_AND_MART_AUDIT.md) |
| 3 | Audit **Marlon → late Unova** (57/62 vs remembered 74) for EXP + catch-up | P1 | done | [LATE_UNOVA_AND_JOHTO_EXP_AUDIT.md](LATE_UNOVA_AND_JOHTO_EXP_AUDIT.md) (structural; playtest still open) |
| 4 | Audit **New Bark / early Johto** wild vs trainer EXP vs Edge caps | P1 | done | Same late Unova/Johto EXP audit doc |
| 5 | Per-window **TM/tutor/learnset** inventory under incoming cap | P1 | done | mart/TM pointers in prep generator + mega/mart audit |
| 6 | Per-window **mart unlock** map vs boss needs | P2 | done | PREP_WINDOW_MEGA_AND_MART_AUDIT.md |
| 7 | Document windows where **Mega stone in bag** but Ring/evo/cap blocks use | P1 | done | Mega Ring after Burgh documented in mega/mart audit |
| 8 | **Replacement-team** loop: late recruit → evo item → kit → cap | P1 | done | Mid-evo loops in [PREP_WINDOW_MEGA_AND_MART_AUDIT.md](PREP_WINDOW_MEGA_AND_MART_AUDIT.md) and [Law 8ad](BALANCE_AUDIT.md) for EXP and candy cost estimates. Playthrough calibration remains open. |
| 9 | **Bonus/rematch** prep loops vs Boundless rematches | P3 | done | [REMATCH_AND_BONUS_PREP.md](REMATCH_AND_BONUS_PREP.md) — rematch tiers 64–66 documented |
| 10 | **Candidate-gate** coverage: boss hole → counter under cap | P1 | done | curriculum intended_solutions + mart map |

---

## B. Cap / EXP / mode design

| # | Item | P | Status | Notes |
| ---: | --- | :---: | :--- | --- |
| 11 | Publish **cap ladders in Strategy Guide** next to boss levels | P0 | done | [LEVEL_CAPS_AND_PREP.md](../redux/LEVEL_CAPS_AND_PREP.md), [redux/README.md](../redux/README.md) |
| 12 | Clarify Easy/Normal/Challenge copy (Legacy **rules-only Hard** vs RR retuned tiers) | P1 | done | [DIFFICULTY_MODE_COPY.md](../redux/DIFFICULTY_MODE_COPY.md) draft; in-ROM string swap still todo |
| 13 | Honest labeling for extreme Challenge (Unbound Insane / RR Hardcore language) | P1 | done | Covered in DIFFICULTY_MODE_COPY + decision log |
| 14 | Compare soft vs hard EXP at cap (RR vs Run & Bun) vs Edge EXP | P2 | done | [CAP_EXP_SOFT_VS_HARD.md](../redux/CAP_EXP_SOFT_VS_HARD.md) + DIFFICULTY_MODE_COPY |
| 15 | Visible **current cap** in Start/Key System (ER/EI pattern) | P2 | done | Proposal only: [CAP_UX_PROPOSALS.md](../redux/CAP_UX_PROPOSALS.md) (not shipped) |
| 16 | **Candy-to-cap** / nurse-set-to-cap QoL evaluation | P3 | done | Evaluated in CAP_UX_PROPOSALS (not shipped) |
| 17 | Cap-toggle safety: gyms must not re-enable caps accidentally | P2 | done | [CAP_TOGGLE_SAFETY.md](CAP_TOGGLE_SAFETY.md) — N/A today (Easy-only off) |
| 18 | Document expected **at-cap team strength** per badge | P2 | done | [AT_CAP_TEAM_STRENGTH.md](../redux/AT_CAP_TEAM_STRENGTH.md) |

---

## C. Items / economy / tools timing

| # | Item | P | Status | Notes |
| ---: | --- | :---: | :--- | --- |
| 19 | Audit **EV/breeding/IV tools** vs first EV-relevant boss | P0 | done | [EV_AND_COMPETITIVE_TOOLS_TIMING.md](EV_AND_COMPETITIVE_TOOLS_TIMING.md) |
| 20 | Cluster **Power Items** / competitive tooling unlocks | P2 | done | Same EV tools doc |
| 21 | **Status-answer berry** shops before status-heavy bosses | P1 | done | Structural mart scan: [ECONOMY_STATUS_AND_SETUP_AUDIT.md](ECONOMY_STATUS_AND_SETUP_AUDIT.md) (playtest affordability still open) |
| 22 | Map AI-preferred threats → **shop answers** | P1 | done | [BOSS_AI_CHECKLIST_EARLY_GYMS.md](BOSS_AI_CHECKLIST_EARLY_GYMS.md) |
| 23 | Script-grant honesty for broken pickup IDs | P2 | done | [ITEM_GUIDE_HONESTY.md](ITEM_GUIDE_HONESTY.md) |
| 24 | Mark outdated item guides; prefer live redux/guide data | P2 | done | ITEM_GUIDE_HONESTY.md |
| 25 | Economy items vs curriculum: **setup sponsors** (Power Herb) | P2 | done | Mart at Mistralton; **0** trainer Power Herbs — design gap logged in economy audit |

---

## D. Boss / team design (stats-driven)

| # | Item | P | Status | Notes |
| ---: | --- | :---: | :--- | --- |
| 26 | Raise **setup density** on selected gyms toward Heartfelt % without Kaizo | P1 | done | [BOSS_SETUP_AND_AI_PROPOSALS.md](BOSS_SETUP_AND_AI_PROPOSALS.md) (proposals only) |
| 27 | Keep **hazard + pivot** strength; add intentional setup sponsors | P1 | done | same boss setup proposals |
| 28 | Design bosses for **Cascade White AI** (BP, U-turn, Power Herb, Pursuit) | P1 | done | Concrete kits in [BOSS_SETUP_AND_AI_PROPOSALS.md](BOSS_SETUP_AND_AI_PROPOSALS.md) (not shipped) |
| 29 | Inverse/gimmick fights only if HUD + AI agree | P3 | done | [INVERSE_AND_GIMMICK_FIGHTS.md](INVERSE_AND_GIMMICK_FIGHTS.md) + decision log (Inverse deferred) |
| 30 | **Ace rules** pass (canonical ace, anti-KO twist, engine payoff) | P2 | done | [ACE_RULES_PASS.md](ACE_RULES_PASS.md) — Unova gyms pass identity |
| 31 | Challenge rosters: document vs Normal (no silent AI buff) | P1 | done | Challenge vs Normal in BOSS_SETUP_AND_AI_PROPOSALS.md |
| 32 | **Law 3** audit vs Legacy RNG spice exceptions | P2 | done | [LAW3_RNG_AUDIT.md](LAW3_RNG_AUDIT.md) — 0 violations in specs |
| 33 | Doubles **ally-synergy** bosses (Script 7) | P2 | done | Script 7 proposals in boss setup doc — no gym doubles conversion |
| 34 | Case-study ports: Heartfelt Morty Power Herb; Unbound Inverse; CW Roxie/Elesa | P2 | done | Ports checklist in boss proposals (Inverse deferred #29) |

---

## E. Battle AI research & product

| # | Item | P | Status | Notes |
| ---: | --- | :---: | :--- | --- |
| 35 | Decode XY **`behaviorLevel` → pk3DS AI flags** | P2 | done | Working hypothesis: [xy_behavior_level_decode.md](../../research_notes/battle_ai_design/xy_behavior_level_decode.md) (ROM confirm still open) |
| 36 | Confirm Y Nouveau **Battle vs Switch AI** pieces in XY Legacy | P2 | done | Credit + marketing confirmed; binary ship delta **unknown** — [xy_legacy_y_nouveau_ship_delta.md](../../research_notes/battle_ai_design/xy_legacy_y_nouveau_ship_delta.md) |
| 37 | AI notes: **Unbound Insane** switch anti-abuse | P1 | done | [unbound.md](../../research_notes/battle_ai_design/unbound.md) |
| 38 | AI notes: RR, Run & Bun, Elite Redux, Yellow KEP | P1 | done | Notes under `research_notes/battle_ai_design/` |
| 39 | Mirror safe **CascadeWhiteAI.md** excerpts into `research_notes/` | P2 | done | [cascade_white_boundless.md](../../research_notes/battle_ai_design/cascade_white_boundless.md) from in-repo sources (upstream md gitignored) |
| 40 | Player-facing **AI FAQ** (no input-read) | P0 | done | [BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md) |
| 41 | Per-boss AI checklist: preferences + shops + Hard rules-only? | P2 | done | [BOSS_AI_CHECKLIST_EARLY_GYMS.md](BOSS_AI_CHECKLIST_EARLY_GYMS.md) (Cheren/Roxie/Elesa/Skyla) |
| 42 | Status-heavy windows → **Lum/Pecha** placement pass | P1 | done | Covered in [ECONOMY_STATUS_AND_SETUP_AUDIT.md](ECONOMY_STATUS_AND_SETUP_AUDIT.md) |
| 43 | Validate Illusion / Choice / switch hooks vs CW scripts | P2 | done | [VALIDATION_AI_HOOKS.md](VALIDATION_AI_HOOKS.md) |

---

## F. Research pipeline completeness

| # | Item | P | Status | Notes |
| ---: | --- | :---: | :--- | --- |
| 44 | Ingest **Yellow / Crystal / Emerald Legacy** | P2 | done | Cloned cRz-Shadows repos into gitignored `research/sources/`; ingest OK |
| 45 | Ingest **Run & Bun** (`gen8_sets.js`) | P2 | done | Fetched dekzeh/calc `gen8.js` → `research/sources/run_and_bun/gen8_sets.js`; 365 trainers |
| 46 | Decide ingest vs callouts for **Elite Redux, Emerald Imperium, Cascade W2** | P2 | done | [INGEST_POLICY_REMAINING_HACKS.md](INGEST_POLICY_REMAINING_HACKS.md) |
| 47 | Re-run **`analyze_tracked_hacks.py`**; refresh JSON/report | P0 | done | This session; 17 DB hacks + Redux |
| 48 | Extend analyzer: **item_availability**, **progression_caps**, top-5 density rows | P0 | done | `datapoints` in [tracked_hacks_stats.json](tracked_hacks_stats.json) |
| 49 | Document **synergy classifier bias** when Dynamic-Calc lacks moves/items | P1 | done | Analyzer + full report caveats |
| 50 | Heartfelt/Unbound **vanilla BST diffs** if sources appear | P3 | done | [BST_DIFF_COVERAGE.md](BST_DIFF_COVERAGE.md) — UH/Legacy `bst_old` NULL in DB today |
| 51 | Automate HTML charts into CI / `make` target | P3 | done | `make research-charts` + `make research-stats` (needs local sqlite) |
| 52 | **Lockfile** coverage for every external cite URL | P2 | done | UH + dekzeh `gen8` + Legacy SHAs in `comparison_sources.lock.json` |
| 53 | Unit tests for `analyze_tracked_hacks` + XY behaviorLevel | P2 | done | `research/test_analyze_tracked_hacks.py` (XY decode still separate note) |
| 54 | Schema docs for new tables in research README | P2 | done | Extended UH + shared tables in [research/README.md](../../research/README.md) |
| 55 | Optional **Cascade W2** trainer ingest | P3 | done | Stay callouts-only — [PRODUCT_PROPOSALS_REMAINING.md](PRODUCT_PROPOSALS_REMAINING.md) #55 |

---

## G. Strategy Guide / PWA / docs product

| # | Item | P | Status | Notes |
| ---: | --- | :---: | :--- | --- |
| 56 | **Cap ladder pages** per badge with prep checklist | P0 | done | [LEVEL_CAPS_AND_PREP.md](../redux/LEVEL_CAPS_AND_PREP.md) |
| 57 | Boss dossiers: synergy tags + held engines + AI notes | P1 | done | [BOSS_DOSSIER_AI_NOTES.md](BOSS_DOSSIER_AI_NOTES.md) (guide template; PWA wiring open) |
| 58 | **Mission-log** discovery for side content | P3 | done | Proposal: guide checklist via LiveSync — [PRODUCT_PROPOSALS_REMAINING.md](PRODUCT_PROPOSALS_REMAINING.md) |
| 59 | In-guide **at-cap** planner / damage calc | P3 | done | Proposal: cap + ace + curriculum solutions in guide — PRODUCT_PROPOSALS |
| 60 | Dual-build NDS vs 3DS notes if they diverge | P3 | done | Shared Redux data; parity via `make test-parity` — PRODUCT_PROPOSALS #60 |
| 61 | Surface Easy/Normal/Challenge rules at mode pick | P1 | done | Linked [DIFFICULTY_MODE_COPY.md](../redux/DIFFICULTY_MODE_COPY.md) from redux README; PWA picker still open |
| 62 | Publish **AI trigger FAQ** (myth busting) | P0 | done | [BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md) |
| 63 | Link research HTML comparisons in guide “Design notes” | P3 | done | Linked from [LEVEL_CAPS_AND_PREP.md](../redux/LEVEL_CAPS_AND_PREP.md) + dossier notes |

---

## H. QoL / systems borrowed from peers

| # | Item | P | Status | Notes |
| ---: | --- | :---: | :--- | --- |
| 64 | Removable/forgettable field moves audit | P2 | done | [FIELD_MOVES_AUDIT.md](FIELD_MOVES_AUDIT.md) |
| 65 | Stat Scanner / IV–EV viewer **progression by mode** | P1 | done | [STAT_VIEWER_BY_MODE.md](../redux/STAT_VIEWER_BY_MODE.md) — L/R from start, all modes |
| 66 | DexNav-like search power timing | P3 | done | Native DexNav shipped; no Unbound early-power gate — PRODUCT_PROPOSALS #66 |
| 67 | Battle facility fairness (Subway/PWT) | P2 | done | [FACILITY_FAIRNESS_AUDIT.md](FACILITY_FAIRNESS_AUDIT.md) |
| 68 | Optional Center **cap override** NPC | P3 | done | **Will not** add while Easy lifts caps — decision log + PRODUCT_PROPOSALS #68 |
| 69 | Downgrade-only difficulty at Centers | P3 | done | Key System already covers — PRODUCT_PROPOSALS #69 |
| 70 | Fair facility if extreme mode exists | P3 | done | N/A until Insane tier; policy noted — PRODUCT_PROPOSALS #70 |

---

## I. Playtesting & validation

| # | Item | P | Status | Notes |
| ---: | --- | :---: | :--- | --- |
| 71 | Blind prep-window runs across 16 gyms | P0 | blocked | Deferred by request. No participant observations. |
| 72 | Record first-entry resources, predictions and outcomes | P2 | done | [Three-stage logger](../../research/prep_playtest.py) ready. [Protocol](P3_FOLLOW_UP.md#blind-run-protocol). |
| 73 | CharizardMT-style **intentionality** feedback pass | P1 | blocked | Human feedback |
| 74 | Nuzlocke Normal vs Challenge fairness runs | P2 | blocked | Human |
| 75 | NDS and 3DS cap and EXP boundaries | P1 | in_progress | [Compiled ARM checks](P3_FOLLOW_UP.md#cap-and-exp-checks) pass. In-game parity unobserved. |
| 76 | Keep **structural** vs **blind-feel** evidence separate in docs | P1 | done | PREP_WINDOW + decision log |

---

## J. Meta / process

| # | Item | P | Status | Notes |
| ---: | --- | :---: | :--- | --- |
| 77 | File **GitHub issues** from prioritized TODOs | P2 | blocked | **Repo has issues disabled** |
| 78 | Open/refresh PR from `t3/explain-gates-file` research commit | P2 | done | https://github.com/wSedlacek/bw2-boundless/pull/53 |
| 79 | Rank TODOs **P0–P3** vs Redux Laws | P0 | done | This document |
| 80 | Refresh CREATOR callouts quarterly | P3 | done | [CALLOUTS_REFRESH_CADENCE.md](CALLOUTS_REFRESH_CADENCE.md) |
| 81 | Expand `battle_ai_design` until all tracked hacks covered | P1 | done | Peer notes + XY decode + CW Boundless note shipped; more hacks can still be added later |
| 82 | De-aify / polish research prose for public | P3 | done | Checklist: [RESEARCH_PROSE_STYLE.md](RESEARCH_PROSE_STYLE.md) (full rewrite optional) |
| 83 | Keep sqlite/sources gitignored; **rebuild one-liner** | P2 | done | [research/README.md](../../research/README.md) |
| 84 | Decision log: what we **will not** copy | P0 | done | [DESIGN_DECISION_LOG.md](DESIGN_DECISION_LOG.md) |

---

## K. Species / encounters / learnsets

| # | Item | P | Status | Notes |
| ---: | --- | :---: | :--- | --- |
| 85 | **Learnsets-before-BST** on weak Unova/Johto lines | P1 | done | Covered in [LEARNSETS_EVO_TRADES_AUDIT.md](LEARNSETS_EVO_TRADES_AUDIT.md) (doctrine + prep checklist) |
| 86 | **Mid-evo timing** for prep windows | P1 | done | 32 smoothed lines tabulated in LEARNSETS_EVO_TRADES_AUDIT |
| 87 | **In-game trades** as type-drought tools before starved gyms | P2 | done | Split trade map in LEARNSETS_EVO_TRADES_AUDIT |
| 88 | **Signpost mechanics early** (Pinsirite pattern) | P1 | done | Notes in LEARNSETS_EVO_TRADES_AUDIT + Gym Guide proposal |
| 89 | Wild BST/encounter pacing vs boss windows (Splits 6–7) | P2 | done | [Spring grass audit](LEARNSETS_EVO_TRADES_AUDIT.md#wild-bst--encounter-pacing-89) and seasonal recruitment checks (#2, #8, #10). Measure Seaside Cave catch-up time in #71–72. |
| 90 | Signature abilities/moves audit for prep payoffs | P2 | done | 140 moves / 154 abilities counts in LEARNSETS_EVO_TRADES_AUDIT |

---

## L. Story / presentation / facilities

| # | Item | P | Status | Notes |
| ---: | --- | :---: | :--- | --- |
| 91 | Gym Guide and tips | P1 | in_progress | [Proposal](../redux/GYM_GUIDE_TIPS_PROPOSAL.md) and compiled text complete. In-game rendering and player understanding unobserved. |
| 92 | Mission-style collectible logging | P3 | done | Same family as #58 — PRODUCT_PROPOSALS |
| 93 | Postgame rematch tiers + Nat Dex upgrades | P3 | done | Rematch 64–66 + Cap 66 superbosses — [REMATCH_AND_BONUS_PREP.md](REMATCH_AND_BONUS_PREP.md) |
| 94 | Anti-RNG **Battle Subway / PWT** audit | P2 | done | [FACILITY_FAIRNESS_AUDIT.md](FACILITY_FAIRNESS_AUDIT.md) |
| 95 | Document player-facing **why fights feel fair** (CW presentation) | P2 | done | [FAIR_FIGHTS_PLAYER_NOTE.md](FAIR_FIGHTS_PLAYER_NOTE.md) |

---

## M. Highest-leverage starter pack (reference)

| Starter | Backlog # | Status |
| --- | ---: | --- |
| Prep-window JSON all milestones | 1 | done |
| Guide cap ladders | 11, 56 | done |
| EV/tool timing vs first hard boss | 19 | done |
| Setup-density + Power Herb bosses | 26–28 | done (proposals; JSON edits deferred) |
| Player AI FAQ | 40, 62 | done |
| Status-berry placement | 21 | done (structural) |
| Late Unova + early Johto EXP audits | 3, 4 | done |
| Finish research ingests | 44–47 | done (44–47) |
| Blind playtests | 71 | blocked |
| Rank + file issues | 77, 79 | 79 done; 77 blocked (issues disabled — use this backlog) |

---

## Summary counts (snapshot)

| Status | Count |
| --- | ---: |
| done | 89 |
| in_progress | 2 |
| blocked | 4 |
| todo | 0 |

*Regenerate stats:* `PYTHONPATH=. python3 research/analyze_tracked_hacks.py` (requires local `research/romhack_analysis.sqlite`).
