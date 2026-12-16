# Level caps, difficulty modes & prep windows

Player-facing reference for **Boundless Black 2 Layer 2 Redux** Edge EXP caps, how they interact with **Easy / Normal / Challenge**, and a short **prep-window** checklist borrowed from cross-hack research (Heartfelt Gold, Pokémon Legacy, tracked ROM hacks). Designer detail lives in [DIFFICULTY_ANATOMY.md](../DIFFICULTY_ANATOMY.md) and [REDUX_PHILOSOPHY.md](../REDUX_PHILOSOPHY.md).

---

## How caps work (Edge EXP)

On **Normal** and **Challenge**, Redux replaces vanilla BW2 badge caps with a full-game **Edge EXP** ladder (`src/difficulty_rules.c`). Pokémon above the active cap earn **no battle EXP** until you beat the next milestone (badges, story flags, Johto progression). **Easy** turns caps **off** and restores classic Shift/Set choice plus in-battle bag items.

| Mode | Caps | Battle style | Bag in trainer fights | Enemy scaling |
| --- | --- | --- | --- | --- |
| **Easy** | OFF | Shift or Set | ON | Softer levels, light IVs/EVs |
| **Normal** | ON | Forced Set | OFF | Ace matches cap; smart AI |
| **Challenge** | ON (+1…+4 vs Normal on bosses) | Forced Set | OFF | Dedicated Challenge rosters, full spreads |

**Mid-run switching:** Raising difficulty pauses EXP on over-capped party members until the next badge; lowering to Easy lifts caps immediately.

---

## Cap ladder (Normal → Challenge offset)

Challenge adds native BW2 zone offsets on top of Normal (+1 early gyms, up to +4 late Unova / Johto / Red). Summary tables:

### Unova

| Stage | Normal cap | Challenge cap | Notes |
| --- | ---: | ---: | --- |
| Gyms 1–8 | 13 → 52 | 14 → 56 | Cheren … Marlon |
| Giant Chasm | 57 | 61 | Colress / Ghetsis |
| League | 62 | 66 | E4 + Iris |

### Johto postgame

| Stage | Normal cap | Challenge cap | Notes |
| --- | ---: | ---: | --- |
| Act I | 66 → 70 | 70 → 74 | Chuck, Jasmine, Morty |
| Act II (open order) | 72 → 80 | 76 → 84 | Falkner, Bugsy, Pryce, Whitney, Clair scale with badge count |
| Act III / VR | 87 | 91 | Kimono Girls, Bell Tower, Silver #3 |
| Indigo | 90 | 94 | Johto E4 + Lance |
| Mt. Silver / Red | 95 → 100 | 99 → 100 | Beat Red → cap 100 |

Full milestone boss levels and unlocks: [README.md](README.md) and [MILESTONES_AND_BOSSES.md](MILESTONES_AND_BOSSES.md).

---

## Prep-window checklist (per badge or boss)

A cap only feels fair when **species, evolutions/Megas, items, and moves** line up inside the same window—not when the number on the screen is correct but the kit is not.

Before each major fight, check:

1. **Incoming cap** — your highest level mon should be at or below the cap unless you are deliberately sandbagging EXP.
2. **Recruitment** — wild, gifts, and trades reachable **before** the fight at legal levels.
3. **Evolution / Mega** — stones and Mega items you hold versus **level/evolution requirements** and **Mega Ring** timing (see Heartfelt Starly / Staraptor case in [PREP_WINDOW_LEARNINGS.md](../legacy_research/PREP_WINDOW_LEARNINGS.md)).
4. **Held items & marts** — berries, utility items, and mart stock that answer the boss’s engines (status, hazards, setup).
5. **Moves** — TMs, tutors, and level-up thresholds usable under the cap.
6. **Catch-up** — if you recruited late, plan Rare Candy / league ethers / rematch routes instead of brute grinding over-cap mons.

Research synthesis: [PREP_WINDOW_LEARNINGS.md](../legacy_research/PREP_WINDOW_LEARNINGS.md) · [TRACKED_HACKS_FULL_REPORT.md](../legacy_research/TRACKED_HACKS_FULL_REPORT.md). Redux milestone export: [boundless_prep_windows.json](../legacy_research/boundless_prep_windows.json).

---

## What we borrowed from other hacks (and what we did not)

See [DESIGN_DECISION_LOG.md](../legacy_research/DESIGN_DECISION_LOG.md) for explicit **will copy / will not copy** decisions (deterministic AI, published cap ladders, no input-reading AI, no Kaizo healing spam on major trainers, etc.).

---

## In-game tools that pair with caps

- **Key System → Difficulty** — change mode anytime. Player-facing mode prose: [DIFFICULTY_MODE_COPY.md](DIFFICULTY_MODE_COPY.md). Soft vs hard EXP peers: [CAP_EXP_SOFT_VS_HARD.md](CAP_EXP_SOFT_VS_HARD.md). At-cap expectations: [AT_CAP_TEAM_STRENGTH.md](AT_CAP_TEAM_STRENGTH.md).
- **Battle Scan / Battle Info HUD** — read enemy kits under Set + no-bag rules. Fair-fight framing: [FAIR_FIGHTS_PLAYER_NOTE.md](../legacy_research/FAIR_FIGHTS_PLAYER_NOTE.md).
- **Strategy Guide Pokédex** (in ROM) and [boundless.pokebw.dev](https://boundless.pokebw.dev/) — boss dossiers, encounters, items. AI dossier guidance: [BOSS_DOSSIER_AI_NOTES.md](../legacy_research/BOSS_DOSSIER_AI_NOTES.md).
- **Optional research charts** (documentary, not playtest): [unbound_heartfelt_caps.html](../legacy_research/unbound_heartfelt_caps.html), [unbound_heartfelt_bb2_comparison.html](../legacy_research/unbound_heartfelt_bb2_comparison.html), [unbound_heartfelt_team_synergy.html](../legacy_research/unbound_heartfelt_team_synergy.html).