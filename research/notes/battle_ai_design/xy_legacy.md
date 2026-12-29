# Battle AI design notes — Pokémon X & Y Legacy

Research date: 2026-12-15. Labels: `[creator]`, `[upstream-author]`, `[community]`, `[secondary]`, `[corpus]`, `[boundless-context]`.

This note is **battle / trainer AI design**, not generative-AI tooling. XY Legacy also has a separate anti-goal about **zero generative AI reverse-engineering** (see §7).

---

## 1. Executive claim (XY Legacy)

XY Legacy **does change trainer AI** relative to vanilla Kalos, unlike Crystal Legacy’s explicit “Trainer AI untouched” stance. The shipped path is credited as **Axyn’s Y Nouveau Trainer AI**, and Smith’s release video calls out that the **updated trainer AI prioritizes status moves**—enough that berry mart placement is framed as a player counter.

Hard Mode still follows Legacy doctrine: **player contracts** (Set, no bag, caps, Amie/O-Power locks) rather than a second AI profile.

---

## 2. Creator-primary evidence

### 2.1 Release video — status-priority AI (SmithPlays)

- `[creator]` SmithPlays release (`2026-11-26`, [I Made the PERFECT Pokémon X Romhack](https://www.youtube.com/watch?v=tRPvlP5pdD0)): after describing Coumarine/Snowbelle berry shops, states that the **updated trainer AI loves to prioritize status moves**, so players should stock Lum/Sitrus when they reach Snowbelle.
- Mirrored in the exhaustive catalog: [XY_LEGACY.md](../legacy/XY_LEGACY.md) §2 QoL bullet (`[6:25–7:02]`).

**Design reading:** AI aggressiveness on status is treated as a **known, teachable** difficulty lever, paired with **item availability** (prep-window sibling to Heartfelt caps+items), not as opaque cheese.

### 2.2 Official credits — Y Nouveau Trainer AI

- `[creator]` [Pokemon_XY_Legacy README](https://github.com/cRz-Shadows/Pokemon_XY_Legacy/blob/main/README.md) **Code Credits**:
  - *Axyn — Ancestral X and Y Nouveau*
  - *Y Nouveau Trainer AI*
  - *(also: TM type color in the bag)*

**Design reading:** Legacy did **not** invent a from-scratch Gen 6 AI stack for XY; they **imported an existing Gen 6 difficulty-hack AI** from a peer project whose author already specialized in deterministic battle/switch AI.

### 2.3 Hard Mode vs AI

- `[creator]` Release video / catalog: Hard Mode = Set + no battle bag + next-Gym-ace caps + Amie off + O-Powers gated — **no claim that Hard swaps AI bytecode**.
- `[community-team]` Legacy series FAQ pattern (Crystal/Emerald): Hard does **not** alter enemy AI or teams — [hard mode rules Q](https://www.reddit.com/r/PokemonLegacy/comments/1sbn9m4/quick_question_on_hard_mode_rules/) (EternityTheory). Treat as series doctrine unless XY-specific contradiction appears.
- `[secondary]` [pokemonxylegacy.com/hard-mode](https://pokemonxylegacy.com/hard-mode/): frames XY as hardest Legacy so far with **boss AI built to punish strong player options**; Normal still allows brute-force (e.g. Calm Mind stacks). Useful as play experience paraphrase, not as a primary technical spec.

---

## 3. Upstream AI author (Axyn / Will Tingley) — what “Y Nouveau Trainer AI” means

These are **upstream creator** claims about the AI XY Legacy credits. They describe Y Nouveau / Ancestral X, **not** a line-by-line diff of what Legacy shipped. Prefer them for **philosophy** (deterministic battle + switch); do not assume every Y Nouveau battle-mechanic rewrite is in XY Legacy.

### 3.1 Y Nouveau marketing ([ynouveau.com](https://ynouveau.com/))

- `[upstream-author]` **Fully Custom AI:** Expanding on Ancestral X, Y Nouveau offers a **fully deterministic AI for both Battle AI and Switch AI**.
- Context: difficulty / Hardcore Nuzlocke-oriented Gen 6 hack with handcrafted trainers, level caps, ability/move reworks.

### 3.2 Author portfolio

- `[upstream-author]` [willtingley.com/YNouveau](https://www.willtingley.com/YNouveau): “truly fully custom AI (Both Battle and Switch)”; Battle AI implemented in **Pawn** (C-like scripting), other work mostly hex/byte tools.
- `[upstream-author]` [willtingley.com/AncestralX](https://www.willtingley.com/AncestralX): Ancestral X **v2.0** shipped **custom, entirely deterministic Battle AI**; same Pawn note. Switch AI called out as the Y Nouveau expansion.

**Ship-delta caveat:** Without a binary diff of the 3DS patches against a pinned Y Nouveau release, three specifics remain unverified: the exact Pawn script revision imported into XY Legacy, whether Y Nouveau's Switch AI is fully active alongside Battle AI, and whether Legacy tracks post-v1.1.1 Y Nouveau sleep/switch scoring patches 1:1. Treat XY Legacy as proof that Legacy adopted a peer deterministic Gen 6 AI stack and surfaced its status-move priority to players, not as a verbatim mirror of later Y Nouveau changelogs.

**Design reading for Boundless:** XY Legacy’s Gen 6 peer lineage values **determinism** (chess-like evaluation) over input-reading. That aligns with Boundless battle-AI doctrine in [DIFFICULTY_ANATOMY.md](../../../docs/unwritten/reference/DIFFICULTY_ANATOMY.md) Lever 6 — even though Boundless runs native BW2 scripts plus Boundless C hooks ([AI.md](../../../docs/nds/AI.md)), not Pawn Gen 6 scripts.

---

## 4. Contrast inside Legacy series

| Project | AI stance (cited) | Source |
| --- | --- | --- |
| Crystal Legacy | **Trainer AI untouched** | `[creator]` [Romhacking.net #8134](https://www.romhacking.net/hacks/8134/) |
| Yellow Legacy | Kanto Expansion Project AI + Bird-type status fix (status moves not type-checked as attacks) | `[creator]` release catalog [YELLOW_AND_STADIUM_LEGACY.md](../legacy/YELLOW_AND_STADIUM_LEGACY.md) |
| Emerald Legacy | Battle Factory: cut RNG cheese; **ramping smart AI** early rounds | `[creator]` [EMERALD_LEGACY.md](../legacy/EMERALD_LEGACY.md) |
| **X & Y Legacy** | **Y Nouveau Trainer AI**; status-priority called out in release video | README credit + release video |

**Learning:** Legacy is **not** one AI policy. Early GBC titles preserve vanilla AI; Gen 6 finally adopts an external smart-AI stack because vanilla Kalos AI was a known soft point (see community asks below).

---

## 5. Community / playtester signal (pre- and post-announce)

- `[community]` Pre-announce wishlist threads asked for **smarter AI / less braindead Gen 6 trainers** without Radical-Red-level numbers — e.g. [What would you like to see… Part 1?](https://www.reddit.com/r/PokemonLegacy/comments/1punpu1/what_would_you_like_to_see_in_pokemon_x_y_legacy/) (comments on better AI choosing; full moveslots so AI isn’t artificially constrained).
- `[community]` Crystal players still note leaders lack “Battle Tower-like AI” even when praising fair caps — [drygnfyre](https://www.reddit.com/r/PokemonLegacy/comments/1mkhb2i/is_crystalemerald_legacy_worth_it/). Underscores why XY’s AI import is a **series inflection**, not business as usual.

---

## 6. Documentary corpus datapoint (`behaviorLevel`)

- `[corpus]` Ingested `research/sources/xy_legacy_game_data.json` (`xy_legacy` hack): each battle row exposes `behaviorLevel`.
- Snapshot (2026-12-15 worktree): Gym Leaders, E4, and Diantha all export **`behaviorLevel = 1`**; many route/Chateau rows use **`7`**, Flare grunts often **`135`**, multi-battles **`128+`**.
- **Caution:** Do **not** treat higher numeric `behaviorLevel` as “smarter” without a pk3DS/flag map. Values look like **flag/enum encodings**, not a linear IQ scale. See working hypothesis in [xy_behavior_level_decode.md](xy_behavior_level_decode.md); useful for clustering trainer classes once decoded.

---

## 7. Disambiguation — “AI” in XY Legacy discourse

| Phrase | Meaning | Citation |
| --- | --- | --- |
| **Trainer / battle AI** | Opponent decision scripts (status priority; Y Nouveau import) | Release video; README credits |
| **Zero generative AI RE** | Anti-goal: no LLM-assisted reverse engineering of 3DS binaries; Craig brute-force RE | Release video `[3:40–4:10]`, `[1:23:14–1:24:48]`; [XY_LEGACY.md](../legacy/XY_LEGACY.md) table row |
| **Hard Mode** | Player rules, not a separate AI brain | Series Hard Mode doctrine + XY Hard Mode page |

---

## 8. Boundless takeaways (grounded)

1. Compare specific decisions with [the Boundless hooks](../../../docs/nds/AI.md). A shared design goal does not establish a shared implementation.
2. **Telegraph AI habits with economy:** status-heavy AI → Lum/Sitrus placement before League (XY); Boundless AI → design teams that *use* Baton Pass / pivot / Power Herb synergies ([TEAM_DESIGN_CASE_STUDIES.md](../../../docs/unwritten/reference/TEAM_DESIGN_CASE_STUDIES.md) §8).
3. **Keep Hard tiers as player contracts** when possible; sell difficulty via **teams + AI baseline**, not silent AI upgrades on Hard only.
4. **Document AI triggers** publicly (Unbound Insane switch anti-abuse debates show the cost of opacity — [unbound callouts](../creator_callouts/unbound.md)). XY’s status-priority line in the release video is the minimum viable transparency.
5. **Series lesson:** “Legacy” does not mean “never touch AI”—it means **era-faithful presentation**. Gen 6’s soft vanilla AI was fair game once a deterministic Gen 6 stack existed.

---

## 9. Open questions (do not invent answers)

- Exact bytecode delta: vanilla XY vs shipped Legacy vs full Y Nouveau (Pawn scripts / which trainers inherit which scripts).
- Whether Switch AI from Y Nouveau is fully active in Legacy or only Battle AI portions.
- Mapping of `behaviorLevel` integers → pk3DS AI flag bits.
- Blind-tester notes specifically attributing losses to AI decisions vs roster construction.

---

## Sources (quick list)

1. [SmithPlays XY Legacy release video](https://www.youtube.com/watch?v=tRPvlP5pdD0)
2. [cRz-Shadows/Pokemon_XY_Legacy README](https://github.com/cRz-Shadows/Pokemon_XY_Legacy/blob/main/README.md)
3. [ynouveau.com](https://ynouveau.com/) · [willtingley.com/YNouveau](https://www.willtingley.com/YNouveau) · [willtingley.com/AncestralX](https://www.willtingley.com/AncestralX)
4. [pokemonxylegacy.com/hard-mode](https://pokemonxylegacy.com/hard-mode/) (secondary)
5. In-repo: [XY_LEGACY.md](../legacy/XY_LEGACY.md), Crystal Romhacking.net listing via callouts, Boundless [`nds/payload/battle_ai.c`](../../../nds/payload/battle_ai.c) / [AI.md](../../../docs/nds/AI.md)
