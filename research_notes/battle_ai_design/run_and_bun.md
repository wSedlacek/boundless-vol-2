# Battle AI design notes — Pokémon Run & Bun

Synthesized from [`research_notes/ROM hack creator player callouts/other_tracked_hacks.md`](../ROM%20hack%20creator%20callouts/other_tracked_hacks.md) (Run & Bun section) only.

---

## Creator-stated AI goal

- `[creator]` **dekzeh** (PokéCommunity v1.07): large effort so AI avoids **"feel bad" wins from stupid AI"** — claims better than other hacks tried — [thread reply Mar 20, 2023](https://www.pokecommunity.com/threads/pok%C3%A9mon-run-bun-v1-07.493223/).
- `[creator]` ~**500 battles** with **custom synergistic parties**; player should feel like **"another trainer in the world"** — same thread.
- Design lineage: **Emerald Kaizo + Radical Red**, but **hand-built** fights at **known cap levels**.

## Battle rules context (affects how AI is experienced)

- `[secondary]` **Set** + **no bag** in trainer battles; **gym heals to full**; **hard level cap** (no EXP at cap; Endless Candy stops; Rare Candies bypass) — [Nuzlocke Atlas rules](https://nuzlockeatlas.com/run-and-bun/).
- **EVs removed entirely** — AI quality is felt through **move choice and synergy**, not stat grind arms race.

## Boundless parallel

- [DIFFICULTY_ANATOMY.md](../../docs/DIFFICULTY_ANATOMY.md) explicitly pairs **Run & Bun (Croven/dekzeh AI)** with **Cascade White 2** as **smart AND deterministic** — Boundless adopted the Cascade side via `src/ai_overhaul.c`.

## Gaps

- No dekzeh AI script doc mirrored in-repo; only creator qualitative claim + secondary rules pages.