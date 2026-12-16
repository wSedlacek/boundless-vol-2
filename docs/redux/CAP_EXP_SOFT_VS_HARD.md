# Soft vs hard EXP at level cap (#14)

Research date: 2026-12-15. Documentary comparison of **at-cap EXP** behavior. Player-facing short copy lives in [DIFFICULTY_MODE_COPY.md](DIFFICULTY_MODE_COPY.md); this note expands the peer contrast.

## Quick matrix

| System | Style | What happens at / above cap | Player prep culture (cited) |
| --- | --- | --- | --- |
| **Boundless Edge EXP** (Normal / Challenge) | **Hard edge** | Battle/wild EXP clamps so total EXP never exceeds `EXP(cap+1)−1`; at edge, **gain = 0** | Cap ladder published in guide; Rare Candy catch-up post-League |
| **Radical Red** | **Soft** | *“Almost no experience”* at milestone — drip, not a hard wall | Community: level **whole party** to each published cap |
| **Run & Bun** (`dekzeh/calc`) | **Hard** | No EXP at cap; Endless Candy **stops** at cap; Rare Candies can bypass | Zero-EV + hard cap → sharp species/set math |
| **Inclement Emerald** (v1.3+) | **Soft-hard hybrid** | **1 EXP / KO** over cap; EVs still apply | Softer overlevel feel; Exp. All load-bearing |

Sources: [DIFFICULTY_ANATOMY.md](../DIFFICULTY_ANATOMY.md) §3, [DIFFICULTY_MODE_COPY.md](DIFFICULTY_MODE_COPY.md), [CREATOR_AND_PLAYER_CALLOUTS.md](../legacy_research/CREATOR_AND_PLAYER_CALLOUTS.md), [LEVEL_CAPS_AND_PREP.md](LEVEL_CAPS_AND_PREP.md).

## Boundless implementation (code)

| Hook | File | Behavior |
| --- | --- | --- |
| Cap lookup | `src/difficulty_rules.c` `c_hook_get_difficulty_level_cap` | Easy (`diff==0`) → `0` (caps off); else badge / HoF / Johto / Red ladder |
| Battle EXP clamp | `c_hook_clamp_battle_exp_edge` | Caps gain against `edgeExp` |
| Level-edge clamp | `c_hook_clamp_exp_at_level_edge` | Prevents crossing edge via non-battle paths |
| Linker names | `src/linker.ld` | `Hook_Difficulty_GetLevelCap`, `Hook_EdgeEXP_*` |

Edge formula: `edgeExp = PML_UtilGetPkmLvExp(species, form, cap + 1) − 1`.

## Design position

- **Severity:** Aligns with **Run & Bun hard** on overleveling (no soft drip).
- **Not Run & Bun otherwise:** Boundless keeps **full EV training**; prep is spreads + coverage under the published cap, not zero-EV puzzles.
- **Not Radical Red soft:** No intentional EXP trickle above cap; guide culture is **at-cap teams**, not “almost capped.”
- **Catch-up:** League / postgame **Rare Candy** (priced) for underleveled slots — education that candy cannot push past Edge (clamp still applies).

## Related backlog

| # | Note |
| ---: | --- |
| 12–13 | Mode labeling — [DIFFICULTY_MODE_COPY.md](DIFFICULTY_MODE_COPY.md) |
| 17 | Cap-toggle safety — [CAP_TOGGLE_SAFETY.md](../legacy_research/CAP_TOGGLE_SAFETY.md) |
| 18 | At-cap strength table — [AT_CAP_TEAM_STRENGTH.md](AT_CAP_TEAM_STRENGTH.md) |
