# Prep-window learnings (caps · items · evolutions · moves)

Research date: 2026-12-15. Documentary notes from Heartfelt Gold / Unbound imports, Unwritten base source specs, and user-supplied CharizardMT / Will Sedlacek Discord feedback. **Not** a controlled playtest; player quotes are experience leads unless marked creator-primary.

## Thesis

A “good” level-cap curve is incomplete by itself. The hacks that felt intentional in this thread treat each cap as a **preparation window**: species, evolution/Mega pieces, held items, and moves/TMs become discoverable and usable in a coordinated order so the next boss is answerable without being trivialized.

## Discord leads (user-supplied)

| Time | Speaker | Claim | How we treat it |
| --- | --- | --- | --- |
| 21:05 | CharizardMT | Heartfelt has strong item placement; **best use of level caps** seen; everything feels intentional | Player-experience lead → investigate caps + placement jointly |
| 21:15–21:16 | CharizardMT / Will | Boundless felt like ~50s → **74** after Marlon; Johto “had no caps”; New Bark wilds vs trainer EXP tension | Experience of an unspecified build/layer; compare to current [`nds/payload/difficulty_rules.c`](../../../nds/payload/difficulty_rules.c) rather than assuming current Unwritten base matches memory |
| 21:43–21:44 | CharizardMT | Can get **Starly and its stone before the 3rd gym**, but the **cap blocks evolving it until after** | Concrete prep-window example; verified against Heartfelt guide exports |
| 21:44 | Will | “How does it know which cap a stone evolution should go in?” | Design question → answer is **manual content placement**, not an automatic stone→cap engine map |
| 21:47–21:49 | (thread) | Mega-stone-in-bag vs delayed power; **moves placed well**; caps+items+moves → balanced feel | Synthesis lead for Boundless audits |

## What the data says (with citations)

### 1. Caps are post-victory windows, not just “max level”

Heartfelt Gold v1.0.15 documents **post-gym / post-League** EXP cap updates (only while current cap &lt; 100): after Falkner→Clair the ladder is **24, 29, 34, 38, 42, 45, 50, 65**, then League/Kanto steps through higher values. Source: [HG-Engine-Features.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/HG-Engine-Features.md).

Trainer tables show regular aces sitting **~2 below** the incoming window, with optional bonus aces often **matching** that cap (Bugsy 22/24 under cap 24; Whitney 27/29 under 29; Morty 32/34 under 34). Source: [Trainer-Guide.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/Trainer-Guide.md); case study export in [UNBOUND_HEARTFELT_STATS.md](UNBOUND_HEARTFELT_STATS.md).

**Learning:** evaluate `incoming_cap`, regular boss, victory update, optional bonus, and next-route tools as one sequence ([Scripted-Trainer-Audit.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Player-Guide/site/Scripted-Trainer-Audit.md)).

### 2. Early pieces, later power (Starly / Staraptite / Staraptor)

Guide/export cross-check:

| Piece | Timing / rule | Citation |
| --- | --- | --- |
| Starly wild | Route 32 grass (~Lv 10) | [Wild-Encounter-Guide.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/Wild-Encounter-Guide.md) |
| Starly → Staravia | **Lv 14** (`EVO_LEVEL`) | [Evolution-Guide.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/Evolution-Guide.md) |
| Staravia → Staraptor | **Lv 34** (`EVO_LEVEL`) | same |
| “Stone” in early data | **Staraptite** (Mega Stone: wild held / dept stock)—not an evolution stone | Player-guide item / mart exports under `Docs/Player-Guide/site/`; historical [Item-Locations.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/Item-Locations.md) |
| Mega Ring | Oak / Pokédex scene (separate unlock) | Item-Locations historical entry |
| Cap vs Staraptor | After Bugsy **29** &lt; 34; after Whitney **34** = evo level | Cap table in HG-Engine-Features |

**Precision:** the EXP cap does **not** special-case Mega Stones. It blocks **reaching Lv 34**, so Staraptor (and thus Mega Staraptor) cannot come online until the post-Whitney window. The stone can sit in the bag earlier as a discovery payoff.

**Answer to Will’s question:** Heartfelt sources show **no automatic mapping** from stones onto caps. Designers co-place encounters, items, evo levels, and post-gym cap numbers. True `EVO_STONE` lines evolve at the Pokémon’s current level; they are not themselves indexed by cap.

### 3. Moves are part of the same window

CharizardMT’s “moves are placed really well” claim is a player lead. Documentary support for studying it: early-route TM pickups sit beside species/item prep (e.g. Route 32 ground **TM009** in the v22 pickup export cached under `research/sources/heartfelt/`). Heartfelt also documents reusable TMs and large free Blackthorn tutors (158 moves, compatibility-filtered). Source: [HG-Engine-Features.md](https://github.com/Trinsic64/Heartfelt-Gold/blob/main/Docs/Guides/HG-Engine-Features.md).

**Learning:** for each boss window, audit **learnset milestones + TMs/tutors** inside the incoming cap, not only which species exist.

### 4. Boundless / Unwritten base context for the “50s → 74” memory

Current Unwritten base Normal Unova badge caps remap Layer‑1’s `kUnovaBase` **15–58** ladder to **13–52**, then split the late vanilla-hook **74** into **57 → 62** (Ghetsis flag), with Johto `kJohtoBaseCaps` **66→80** then VR/League/Red steps. Source: [`nds/payload/difficulty_rules.c`](../../../nds/payload/difficulty_rules.c) (`kUnovaVol2`, `kJohtoBaseCaps`, late-story branch). Curriculum gym aces track those caps (Cheren 13 … Marlon 52; Chuck 66 … Clair 80). Source: `data/unwritten/base/curriculum.json`, `data/unwritten/base/trainers_*.json`.

**Learning:** remembered jumps may be Layer‑1 / older builds; still audit **EXP + recruitment + catch-up**, not only whether Johto caps exist on paper.

### 5. Unbound contrast (creator-primary)

Skeli’s FAQ frames the main game as story/puzzle-first; **Insane** as deliberately unfair / “inherently unfun”; fair battling redirected to the **Battle Frontier Demo**; optional **Capped Share** badge caps. Source synthesis: [Creator & Player Callouts](../creator_callouts/README.md) → [PokéCommunity Unbound thread](https://www.pokecommunity.com/threads/pok%C3%A9mon-unbound-completed.382178/). Community praise often cites caps + scaling; criticism cites late EV/breeding tools vs Radical Red.

### 6. Cross-hack creator philosophies (short)

Documented in [Creator & Player Callouts](../creator_callouts/README.md):

- **Legacy (Smith / cRz-Shadows):** Hard Mode = Set + bag ban + caps **without** changing trainer teams—“not Kaizo.”
- **Radical Red (soupercell):** soft anti-overlevel caps + mode ladder; Hardcore admits unfair obstacles.
- **Renegade Platinum (Drayano):** enhancement model, **no** enforced caps (per creator framing in callouts notes).
- **Inclement Emerald / Run & Bun / Elite Redux / Emerald Imperium:** varying cap + Challenge philosophies—see callouts file for citations.

## Prep-window audit checklist (Boundless)

For each milestone window, record:

1. **Incoming cap** and boss ace / optional ace levels  
2. **Reachable species** (wild, gift, trade) legal under that cap  
3. **Evolution / Mega pieces** obtainable now vs usable only after the next cap  
4. **Held items / mart unlocks** that enable those kits  
5. **Moves:** level-up thresholds, TM/HM pickups, tutors inside the window  
6. **Catch-up cost** if the player recruits late (EXP share rules, rare candies, rematches)

Keep structural “pieces exist” checks separate from blind-play feel.

## Related artifacts

- [HEARTFELT_GOLD.md](HEARTFELT_GOLD.md) — feature notes + Starly follow-up  
- [UNBOUND_HEARTFELT_STATS.md](UNBOUND_HEARTFELT_STATS.md) — trainer/route/item case studies  
- [unbound_heartfelt_team_synergy.html](unbound_heartfelt_team_synergy.html) — composition / synergy charts  
- [Creator & Player Callouts](../creator_callouts/README.md) — creator-priority public commentary  
- [TRACKED_HACKS_FULL_REPORT.md](TRACKED_HACKS_FULL_REPORT.md) — cross-hack statistics report  
- [BOUNDLESS_PREP_WINDOWS.md](../audits/BOUNDLESS_PREP_WINDOWS.md) — 62-milestone Unwritten base prep-window audit
