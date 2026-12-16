# Battle AI design notes — Pokémon Elite Redux

Synthesized from [`research_notes/ROM hack creator player callouts/other_tracked_hacks.md`](../ROM%20hack%20creator%20player%20callouts/other_tracked_hacks.md) (Elite Redux section) only.

---

## Creator fairness language

- `[creator]` Goal: **maximum challenge without unfair AI advantages**; **"Most strategies the AI uses, you can too"** — [PokéCommunity v2.65](https://www.pokecommunity.com/threads/pok%C3%A9mon-elite-redux-v2-65-beta-complete-%E2%80%94-unique-multi-ability-difficulty-hack.499227/); [Elite Redux Wiki intro](https://elite-redux.github.io/EliteReduxWiki/).
- `[creator]` **Set** always; **Elite** mode can **"slap first trainer"** if unprepared — same sources.
- Built on **Inclement Emerald / Yda** with permission; **open source** ethos cited in thread.

## Modes (rules + data, not separate AI ROM cited)

- **Easy** — trainers no EVs, player may EV.
- **Ace** — trainer EVs + **sleep clause**.
- **Elite** — harder major-fight teams + **innate abilities gated** until after first 2 Gyms.
- **Lower difficulty anytime** at Pokémon Center, never raise — PokéCommunity.

## Caps & tooling

- Three cap settings; over cap = **1 EXP/KO**; **cap shown in Start Menu**; **Candy Box** (infinite Rare Candy to cap or +4) — features list in thread.

## Boundless-relevant takeaways

- **Symmetric tools** language matches Boundless Lever 6 / fair matrix ([DIFFICULTY_ANATOMY.md](../../docs/DIFFICULTY_ANATOMY.md)).
- **Transparent cap UI** + candy-to-cap is a UX pattern ER players praise — analog to documenting caps in [BOUNDLESS_PREP_WINDOWS.md](../../docs/legacy_research/BOUNDLESS_PREP_WINDOWS.md).

## Gaps

- No Elite Redux battle-AI source walkthrough in callouts; fairness claims are **creator-primary**, not opcode-verified here.