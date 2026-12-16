# Battle AI design notes — Pokémon Yellow Legacy

Synthesized from [`research_notes/ROM hack creator player callouts/legacy_series.md`](../ROM%20hack%20creator%20player%20callouts/legacy_series.md) and [`docs/legacy_research/YELLOW_AND_STADIUM_LEGACY.md`](../../docs/legacy_research/YELLOW_AND_STADIUM_LEGACY.md) catalog bullets only.

---

## What changed vs vanilla Gen 1

- `[corpus]` Yellow Legacy fixes **AI status-move type checking** via **Kanto Expansion Project** integration and a **Bird** type so status moves are not evaluated like Normal attacks — see exhaustive catalog [YELLOW_AND_STADIUM_LEGACY.md](../../docs/legacy_research/YELLOW_AND_STADIUM_LEGACY.md) (AI / KEP bullet).
- `[creator]` Design is **not Kaizo**; bosses counter single-Pokémon sweeps while expanding early roster choice — [Yellow Legacy README](https://github.com/cRz-Shadows/Pokemon_Yellow_Legacy/blob/main/README.md) (mirrored in legacy_series callouts).

## Hard Mode vs AI

- `[community-team]` **Hard Mode does not alter enemy AI or teams** — only caps, Set, and no trainer-battle items — [r/PokemonLegacy hard mode rules](https://www.reddit.com/r/PokemonLegacy/comments/1sbn9m4/quick_question_on_hard_mode_rules/) (EternityTheory, 2026).
- Same **series doctrine** as Crystal “AI untouched” for Hard flags — XY Legacy later **breaks** this by importing Y Nouveau AI ([xy_legacy.md](xy_legacy.md)).

## Community calibration

- `[community]` u/drygnfyre: harder than vanilla but **not Kaizo**; **level caps make the game very fair**; leaders lack **"Battle Tower-like AI"** — [r/PokemonLegacy thread](https://www.reddit.com/r/PokemonLegacy/comments/1mkhb2i/is_crystalemerald_legacy_worth_it/) (applies to Legacy series tone; Yellow-specific AI detail remains KEP fix + vanilla-ish brains).

## Boundless contrast

- Gen 1 fix = **correctness + light smarts** on a primitive engine.
- Boundless = full **Cascade White** replacement stack (`a/1/6/9`, `src/ai_overhaul.c`) with documented synergies ([TEAM_DESIGN_CASE_STUDIES.md](../../docs/TEAM_DESIGN_CASE_STUDIES.md) §8).

## Gaps

- No KEP bytecode in this repo; Bird-type AI fix is **catalog-level**, not disassembly proof here.