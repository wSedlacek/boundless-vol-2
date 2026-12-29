# Level caps, difficulty modes & prep windows

The [trilogy](../README.md) has [act-specific caps](../../../data/unwritten/level_curve.json). This page covers **Pokémon Unwritten base** Edge EXP caps, how they interact with **Easy / Normal / Challenge**, and a **prep-window** checklist informed by cross-hack research. Designer detail lives in [DIFFICULTY_ANATOMY.md](DIFFICULTY_ANATOMY.md) and [DESIGN_PHILOSOPHY.md](DESIGN_PHILOSOPHY.md).

---

## How caps work (Edge EXP)

On **Normal** and **Challenge**, the Unwritten base replaces the Vol. I caps with a shared full-game **Edge EXP** ladder (`nds/payload/difficulty_rules.c`). Both modes use the exact same player level cap (`13→62` Unova, `66→80→87→90→95` Johto/Red) so Challenge's native `+1..+4` enemy bonus levels stay active above your cap. **Easy** turns caps **off** and restores classic Shift/Set choice plus in-battle bag items.

| Mode | Player Cap | Battle style | Bag in trainer fights | Enemy scaling |
| --- | --- | --- | --- | --- |
| **Easy** | **OFF** | Shift or Set | **ON** | `-1..-5` levels, light organic IVs (`1–20`) & EVs (`0–240`) |
| **Normal** | **ON** (Shared Edge EXP Cap) | **Forced Set** | **OFF** | Major boss Aces sit `+1` above cap; balanced `TR3D` spreads; smart AI |
| **Challenge** | **ON** (Same Edge EXP Cap as Normal) | **Forced Set** | **OFF** | Native `+1..+4` enemy bonus levels above cap; 18 bespoke Unova boss pairs + 19 inline Challenge boss rosters (`tr_931..949`) + 60 Challenge route sets (`tr_871..930`); competitive spreads & full-moveset AI |

### Edge EXP vs. soft/hard caps

Unlike a Radical Red–style soft cap (which drips 1 EXP per KO past the limit) or a flat hard wall that stops at exact `Lv N` with zero progress toward `N + 1`, **Edge EXP** lets every Pokémon below the ceiling earn full battle and Rare Candy EXP right up to `exp(cap + 1) - 1` (1 EXP shy of the next level) and clamps DexNav spawns to `cap - 1`, so beating the milestone unlocks the next level cleanly without wasting catch-up EXP. **Difficulty is chosen when starting a New Game** and stays locked to that save file (starting a New Game without saving never modifies an existing save's difficulty): pick **Easy** at New Game if you want caps off (`0`), Shift/Set choice, and Bag items in Trainer battles.

---

## Cap ladder (Shared Player Cap vs. Boss Aces)

Normal and Challenge share the exact same player Edge EXP cap. Normal major boss Aces sit `+1` above your cap; Challenge applies B2W2's native `+1..+4` zone level offsets on top of opponents.

### Unova

| Stage | Shared Player Cap | Normal Ace | Challenge Ace | Notes |
| --- | ---: | ---: | ---: | --- |
| Gyms 1–8 | `13 → 52` | `14 → 53` | `14 → 56` | Cheren … Marlon (`13, 18, 24, 30, 35, 41, 47, 52`) |
| Giant Chasm | `57` | `58` | `61` | Colress & Ghetsis |
| Unova League | `62` | `63` | `66` | Elite Four (`Ace 61 / 64`, training target Lv 60) + Champion Iris (`Ace 63 / 66`) |

### Johto postgame

| Stage | Shared Player Cap | Normal Ace | Challenge Ace | Notes |
| --- | ---: | ---: | ---: | --- |
| Opening | `66 → 70` | `67 → 71` | `70 → 74` | Chuck (`66`), Jasmine (`68`), Morty (`70`) |
| Open order | `72 → 80` | `73 → 81` | `76 → 84` | Falkner, Bugsy, Pryce, Whitney, Clair scale dynamically to Johto badge count (`72, 74, 76, 78, 80`) |
| Victory Road | `87` | `88` | `91` | Kimono Girls, Bell Tower, AZ, Silver #3 |
| Indigo Plateau | `90` | `91` | `94` | Johto E4 (`Ace 89–90 / 92–93`) + Champion Lance (`Ace 91 / 94`) |
| Mt. Silver & Post-Red | `95 → 100` | `96` | `99` | Trainer Red (`Ace 96` Normal / `99` Challenge vs Cap `95`); beating Red lifts cap to `100` |

Full milestone boss levels and unlocks: [README.md](README.md) and [MILESTONES_AND_BOSSES.md](MILESTONES_AND_BOSSES.md).

---

## Prep-window checklist (per badge or boss)

A cap only feels fair when **species, evolutions/Megas, items, and moves** line up inside the same window—not when the number on the screen is correct but the kit is not.

Before each major fight, check:

1. **Incoming cap** — train your active roster toward the incoming Edge cap (see [AT_CAP_TEAM_STRENGTH.md](AT_CAP_TEAM_STRENGTH.md) for boss Ace expectations).
2. **Recruitment** — wild encounters, gifts, and trades reachable **before** the fight at legal levels.
3. **Evolution / Mega** — stones and Mega items you hold versus **level/evolution requirements** and **Mega Ring** timing (see [PREP_WINDOW_LEARNINGS.md](../../../research/notes/other_hacks/PREP_WINDOW_LEARNINGS.md)).
4. **Held items & marts** — berries, utility items, and mart stock that answer the boss’s engines (status, hazards, setup).
5. **Moves** — TMs, tutors, SELECT move recall, and level-up thresholds usable under the cap.
6. **Catch-up** — if you recruited late, use Edge-capped Rare Candies (`₽1,200` from Castelia/Driftveil/League Marts), League Ethers, or rematch routes instead of brute grinding.

Research synthesis: [PREP_WINDOW_LEARNINGS.md](../../../research/notes/other_hacks/PREP_WINDOW_LEARNINGS.md) · [TRACKED_HACKS_FULL_REPORT.md](../../../research/notes/other_hacks/TRACKED_HACKS_FULL_REPORT.md). Unwritten base milestone export: [boundless_prep_windows.json](../../../research/notes/audits/boundless_prep_windows.json).

---

## What we adopted from other hacks (and what we rejected)

See [DESIGN_DECISION_LOG.md](DESIGN_DECISION_LOG.md) for explicit **adopted / rejected** decisions (fixed damage forecasts, published cap ladders, no input-reading AI, no Kaizo healing spam on major trainers, etc.).

---

## In-game tools that pair with caps

- **Difficulty (chosen on New Game)** — Easy, Normal, or Challenge is selected when starting a New Game and locked to that save; see [AT_CAP_TEAM_STRENGTH.md](AT_CAP_TEAM_STRENGTH.md) for milestone cap-vs-ace expectations.
- **Battle Scan / Battle Info HUD** — read enemy kits under Set + no-bag rules; see [BATTLE_AI_PLAYER_FAQ.md](BATTLE_AI_PLAYER_FAQ.md) for exact AI knowledge rules by mode.
- **Strategy Guide Pokédex** (in ROM) and [unwritten.pokebw.dev](https://unwritten.pokebw.dev/) — boss dossiers, encounters, and items.
- **Optional research charts** (documentary): [unbound_heartfelt_caps.html](../../../research/notes/other_hacks/unbound_heartfelt_caps.html), [unbound_heartfelt_bb2_comparison.html](../../../research/notes/other_hacks/unbound_heartfelt_bb2_comparison.html), [unbound_heartfelt_team_synergy.html](../../../research/notes/other_hacks/unbound_heartfelt_team_synergy.html).
