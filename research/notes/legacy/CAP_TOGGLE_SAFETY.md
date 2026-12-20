# Cap-toggle safety (#17)

Research date: 2026-12-15. Code scan of Edge EXP / level-cap **enable paths** under `src/`. Product checklist context: [CAP_UX_PROPOSALS.md](../redux/CAP_UX_PROPOSALS.md) Proposal C; peer bug: Heartfelt Issue #23 (disable caps → beat gym → caps re-enabled).

## Boundless model today

| Mode | Caps |
| --- | --- |
| Easy (`difficulty == 0`) | **OFF** — `c_hook_get_difficulty_level_cap` returns `0` |
| Normal / Challenge | **ON** — badge / flag ladder in `src/difficulty_rules.c` |

There is **no** player “disable caps while staying on Normal/Challenge” NPC or Options row. The only soft toggle is **difficulty = Easy**. Stepping down to Easy **immediately** lifts caps ([LEVEL_CAPS_AND_PREP.md](../redux/LEVEL_CAPS_AND_PREP.md)).

## Enable / clamp call sites (`src/`)

| Symbol | Role |
| --- | --- |
| `c_hook_get_difficulty_level_cap` | Sole authority for “what is the live cap?” |
| `c_hook_clamp_battle_exp_edge` | Battle EXP gain → edge |
| `c_hook_clamp_exp_at_level_edge` | Non-battle EXP ceiling |
| `c_hook_dexnav_clamp_level` | DexNav wild levels vs cap |
| `Hook_Difficulty_GetLevelCap` / `Hook_EdgeEXP_*` (`linker.ld`, `trampolines.s`) | ROM entry points |

Cap integers themselves come from **`B2_GetActiveLevelCap`** (BW2 badge table) plus Boundless post-Unova / Johto / Red flag extensions in `difficulty_rules.c` (e.g. HoF `0x0960` keeps caps through Johto; Ghetsis / VR / Red flags documented in [LATE_UNOVA_AND_JOHTO_EXP_AUDIT.md](LATE_UNOVA_AND_JOHTO_EXP_AUDIT.md)).

**Not found:** separate “caps enabled” save flag written on gym victory scripts; enablement is **derived from difficulty + progression flags**, not a sticky toggle var.

## Heartfelt failure mode vs Boundless

| Risk | Heartfelt | Boundless today |
| --- | --- | --- |
| Optional disable + gym clear re-enables | Fixed in v1.0.7 | **N/A** — no optional disable |
| Script writes cap-on after badge | Possible if NPC added carelessly | Must not introduce a work var that gym scripts force ON |
| Raise difficulty mid-run with overcap mons | Boundless already pauses EXP above new cap until next badge | Keep this contract if adding NPC |

## Checklist before shipping any “cap NPC”

1. Grep event scripts / ARM9 hooks on **gym victory**, **`0x0375`**, HoF **`0x0960` / `0x352B`**, Johto badge awards for writes that force caps ON independent of player choice.
2. Ensure **raising** difficulty never grants retroactive EXP above the new cap.
3. Document player reset: Easy → Normal if a Heartfelt-style disable is ever added.
4. Headless regression for cap edge cases (backlog **#75**).

## Verdict

**Safe today** relative to Heartfelt #23: no dual enable path. Future optional override must treat Easy/difficulty as the single source of truth or add an explicit regression suite.
