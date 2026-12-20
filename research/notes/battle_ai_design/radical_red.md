# Battle AI design notes — Pokémon Radical Red

Synthesized from [`research_notes/ROM hack creator player callouts/other_tracked_hacks.md`](../ROM%20hack%20creator%20player%20callouts/other_tracked_hacks.md) (Radical Red section) only.

---

## Creator-stated AI posture

- `[creator]` Feature list includes **Improved AI** alongside Set battles, no bag on major fights, and optimized boss moves/items/EVs — [PokéCommunity v4.1 thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-radical-red-version-4-1-released-gen-9-dlc-pokemon-character-customization-now-available.437688/).
- `[creator]` Difficulty meant **"hard and challenging in a reasonable way"** — not raw level inflation — same thread.
- `[creator]` **Hardcore** admits **"unfair obstacles and silly team compositions"**; **Restrict** blocks broken setups without full Hardcore constraint puzzle — mode ladder in same thread.

## Mode ladder vs AI

- **Normal / Restrict / Min Grinding / Easy:** shared curated teams; challenge from caps, IV/EV expectations, and Improved AI behavior — not separate ROM brains per creator FAQ tone.
- `[secondary]` **Hardcore** adds **rule changes** (permanent AI terrain/weather, item gates, banned tools, etc.) documented in community RR docs mirroring FAQ — [Pokemon Radical Red Documentation v4.1](https://www.emulatorhacks.com/2021/08/pokemon-radical-red-documentation.html). Treat as **player-contract + scenario flags**, not proof of input reading.

## Community expectations

- `[community]` Caps + **full-party leveling to each cap** + IV/EV building are core — [r/PokemonROMhacks caps thread](https://www.reddit.com/r/PokemonROMhacks/comments/jgh1rc/radical_red_level_caps/).

## Boundless-relevant takeaways

- **Soft cap + documented boss milestones** pair with smarter AI so fights are puzzles at known levels.
- **Split “fair hardness” (Normal/Restrict) from Hardcore rule soup** — Boundless Easy/Normal/Challenge maps more to the former (no Hardcore move bans in doctrine).

## Gaps

- No public RR battle-script source in this repo; “Improved AI” is **creator wording**, not opcode inventory.