# Battle AI design notes — Pokémon Unbound

Synthesized from [`research_notes/ROM hack creator player callouts/unbound.md`](../ROM%20hack%20creator%20player%20callouts/unbound.md) only. Not a playtest log.

---

## Creator framing

- `[creator]` Main game is **story/puzzle-first**; **Battle Frontier Demo** is the recommended **fair battling** outlet vs **Insane** as *"designed around unfair challenges"* / *"inherently unfun for most players"* — [PokéCommunity thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-unbound-completed.382178/).
- `[creator]` Insane intro (in-game, via wiki): fights may feel **unfair or tedious** — *"This was the intent!"* — [Difficulty wiki](https://pokemonunbound.miraheze.org/wiki/Difficulty).

## AI & fairness (documented community FAQ mirrors)

- `[community]` Discord FAQ mirror (via Reddit): **Insane boss anti-abuse** can trigger after specific **switch patterns** (e.g. Intimidate lead + immediate switch, three switches in a row). Question *"Does the AI read my move inputs at all?"* answered **"Nope. That's a line never crossed."* — [Reddit switch/AI thread](https://www.reddit.com/r/PokemonUnbound/comments/16eyc1i/insane_mode_just_reads_your_inputs_before/).
- `[community]` Debate continues on whether **pivot punishment** (e.g. Magic Bounce + hazards) *feels* like input reading even when documented — see callouts file § player criticism.

## Difficulty vs AI brain

- Modes gate **IV visibility, caps (Capped Share), items, and boss EV spreads** — not a separate public “AI profile” per mode in Skeli FAQ.
- **Expert** expects a trained team; **Insane** expects competitive sets — difficulty is largely **data + rules**, with Insane-specific **documented** switch rules on top.

## Boundless contrast (in-repo context)

- Boundless targets **symmetric Set + no bag** and **Cascade deterministic AI** with **Battle Scan** ([BATTLE_AI_PLAYER_FAQ.md](../../docs/legacy_research/BATTLE_AI_PLAYER_FAQ.md)).
- Unbound lesson: **label unfair tiers honestly** and **publish AI trigger rules** to reduce myth-spread — relevant if Redux ever documents boss-specific AI quirks.

## Gaps

- No primary Discord log in repo; Insane switch rules are **mirror-sourced**.
- CFRU / engine README describes features (scaling, DexNav) but not battle-switch bytecode.