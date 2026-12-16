# Level-cap UX proposals

Research date: 2026-12-15. **Product / design proposals only** unless marked **shipped**. Addresses backlog **#15–#18**.

Peers cited: Heartfelt Level Cap NPC ([CREATOR_AND_PLAYER_CALLOUTS.md](../legacy_research/CREATOR_AND_PLAYER_CALLOUTS.md)), Elite Redux Start Menu cap ([elite_redux.md](../../research_notes/battle_ai_design/elite_redux.md)), Emerald Imperium nurse-to-cap ([CREATOR_AND_PLAYER_CALLOUTS.md](../legacy_research/CREATOR_AND_PLAYER_CALLOUTS.md)).

---

## What exists in ROM today (code search)

| Feature | Status | Evidence |
| --- | --- | --- |
| Edge EXP cap computation | **Shipped** | `c_hook_get_difficulty_level_cap` in [`src/difficulty_rules.c`](../../src/difficulty_rules.c); hooked as `Hook_Difficulty_GetLevelCap` in `src/linker.ld` |
| Battle/wild EXP clamp at cap | **Shipped** | `c_hook_clamp_battle_exp_edge`, `c_hook_clamp_exp_at_level_edge` |
| DexNav level clamp | **Shipped** | `c_hook_dexnav_clamp_level` |
| **Visible “current cap” in Start / Key System** | **Not found** | No UI string or menu handler references `c_hook_get_difficulty_level_cap` outside difficulty hooks |
| **Nurse / candy “set to cap”** | **Not found** | No C payload hook for nurse level-set; League **Rare Candy** sold for catch-up only (`economy_marts.json`) |
| **Player cap disable / Center NPC** | **Not found** | Redux caps tied to Easy=OFF only via `difficulty == 0` |
| Published cap ladder (external) | **Shipped (docs/PWA)** | [LEVEL_CAPS_AND_PREP.md](LEVEL_CAPS_AND_PREP.md), [README.md](README.md), Strategy Guide |

---

## Proposal A — Show current cap (#15)

**Goal:** Match Elite Redux / Heartfelt “caps where players plan” without wiki dependency.

| Option | Pros | Cons |
| --- | --- | --- |
| **Key System → Difficulty** sub-line: `Current cap: 41` | Always one menu away; mode picker context | Key System already crowded |
| **Battle Scan footer** during trainer fights | Ties cap to imminent boss | Only in battle |
| **Summary / party HUD badge** | Persistent | NDS screen space |

**Recommendation (proposal):** Key System line + Strategy Guide milestone header sync (**same integer** as `c_hook_get_difficulty_level_cap`).

**Acceptance:** Integer matches ROM hook for badge 0/1/…/8, Ghetsis `0x0375`, Johto badges, VR `0x5182`, Red flags — see [LATE_UNOVA_AND_JOHTO_EXP_AUDIT.md](../legacy_research/LATE_UNOVA_AND_JOHTO_EXP_AUDIT.md).

---

## Proposal B — Candy-to-cap / nurse QoL (#16)

**Goal:** Reduce tedious micro-grind at cap without defeating Edge EXP.

| Peer | Pattern |
| --- | --- |
| Emerald Imperium | Nurse **set mon to level cap** + infinite candy ([callouts](../legacy_research/CREATOR_AND_PLAYER_CALLOUTS.md)) |
| Elite Redux | **Candy Box** — infinite Rare Candy to cap or +4 |
| Boundless today | **₽2,400 Rare Candy** League/postgame mart; Edge still clamps |

**Proposals (not implemented):**

1. **“Fill to cap” nurse dialogue** — set selected party mon EXP to `edgeExp(cap)` once per badge (anti-abuse: only if `level < cap`).
2. **Rare Candy QoL** — confirm in UI that candy cannot push above cap (already clamped in code; player education).
3. **Reject:** Imperium-style **infinite** candy on Normal/Challenge without cap story — undermines prep windows.

---

## Proposal C — Cap-toggle safety checklist (#17)

Full code scan: **[CAP_TOGGLE_SAFETY.md](../legacy_research/CAP_TOGGLE_SAFETY.md)**.

Heartfelt **Issue #23**: disabling caps, then beating a gym, **re-enabled** caps ([v1.0.7 fix](https://github.com/Trinsic64/Heartfelt-Gold/releases/tag/heartfelt-v1.0.7)).

**Boundless today:** No player cap-disable on Normal/Challenge — only **Easy = caps off**. Lowering difficulty to Easy **immediately** lifts caps ([LEVEL_CAPS_AND_PREP.md](LEVEL_CAPS_AND_PREP.md)). Enablement is derived from difficulty + progression flags (no sticky “caps ON” gym-victory write found under `src/`).

**Checklist for any future “optional cap NPC” or script touch:**

1. Grep event scripts on **gym victory**, **flag `0x0375`**, **HoF `0x0960` / `0x352B`** for writes to cap-enable work vars.
2. Ensure **raising** difficulty does not grant retroactive EXP above cap without badge progress.
3. Document player-facing reset: *switch to Easy → back to Normal* if we ever add Heartfelt-style disable.
4. Regression harness: headless cap edge cases (backlog **#75**).

---

## Proposal D — At-cap team strength expectations (#18)

Full gym/League table: **[AT_CAP_TEAM_STRENGTH.md](AT_CAP_TEAM_STRENGTH.md)**.

**Goal:** Set honest guide text — “at cap **N**, your ace should look like **X**.”

**Structural template (per milestone):**

| Field | Source |
| --- | --- |
| Incoming cap | `curriculum.json` `cap` |
| Boss ace level | `trainers_*.json` / prep JSON |
| Expected player ace | **~at cap** (Edge design); Heartfelt pattern **boss ~2 below optional ace** — Redux often **ace at cap** on Challenge |
| IV/EV band (Normal) | `TR3D` tier 1 — organic spreads; Challenge tier 2 **508 EV** on late splits per [DIFFICULTY_ANATOMY.md](../DIFFICULTY_ANATOMY.md) |
| Team size at milestone | Unova `3→5→6`; Johto `6` |

**Example rows (Normal, documentary):**

| Milestone | Cap | Ace (indic.) | Player expectation |
| --- | ---: | ---: | --- |
| Cheren | 13 | 13 | 3–4 mons, first STAB, no bag in trainer fights |
| Skyla | 41 | ~41 | Mid-evo or fully evolved carry; Lum line available since Castelia specialty |
| Marlon | 52 | ~52 | Full team of 6; types for Water/Ground/Ice pressure |
| Iris (post-Ghetsis) | 62 | ~62 | League-ready coverage; League mart Rare Candy band |
| Chuck (Johto 1) | 66 | ~65–66 | Postgame team at cap; Fighting answers per `curriculum.json` |

Full machine export: [boundless_prep_windows.json](../legacy_research/boundless_prep_windows.json). **Blind “feels fair”** validation: backlog **#71** (blocked).

---

## Summary

| # | Proposal | Implement? |
| ---: | --- | --- |
| 15 | Visible current cap | **Open** — docs/PWA first; ROM UI optional |
| 16 | Candy-to-cap / nurse | **Open** — education + clamp verify; nurse automation **not** in tree |
| 17 | Cap-toggle safety | **Documented** — [CAP_TOGGLE_SAFETY.md](../legacy_research/CAP_TOGGLE_SAFETY.md); N/A today (no toggle) |
| 18 | At-cap strength copy | **Documented** — [AT_CAP_TEAM_STRENGTH.md](AT_CAP_TEAM_STRENGTH.md) + prep JSON |