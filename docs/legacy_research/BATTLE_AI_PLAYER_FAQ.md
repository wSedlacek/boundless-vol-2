# Boundless enemy battle AI — player FAQ

Short answers for anyone asking *“Does the AI cheat?”* or *“Does Hard mode give trainers a different brain?”* in **Boundless Black 2 Enhanced** (Layer 1) and **Redux** (Layer 2).

---

## What AI does Boundless use?

Boundless runs **Cascade White 2’s enemy battle AI** — ported from Cascade White `0.1.82` (`A2_AIChanges.cpp`) into `src/ai_overhaul.c` with remapped Gen 6–9 move/ability/item IDs and **Advanced Enemy Switch AI always on** (no hidden EventWork gate). The shipped feature is documented as **Enemy Battle AI Overhaul** in [FEATURE_CATALOG.md](../FEATURE_CATALOG.md): smarter damage evaluation, switch-in logic, Illusion tracking, and remapped `a/1/6/9` battle scripts.

This is a **deterministic evaluator**: the game scores moves and switches from battle state (HP, types, abilities, known threats). It is **not** generative AI and **does not read your button inputs** after you pick a move.

---

## What is it good at? (Things you can plan around)

Our design docs treat this AI as **fair chess**, not poker. [DIFFICULTY_ANATOMY.md](../DIFFICULTY_ANATOMY.md) (Lever 6) lists behaviors that show up reliably when teams are built for them:

- **KO thresholds** — finishes when damage math says it will.
- **Switch-in scoring** — can pivot when reserved Pokémon hit harder or tank better.
- **Status and setup** — will use disruptive options when they improve its position (pair with prep: berries, Clear Smog, pivot items).
- **Synergy engines** — Baton Pass sponsorship, intelligent `Volt Switch` / `U-turn`, Power Herb two-turn nukes when they secure KOs, `Pursuit` on fragile switches, Turn-1 priority when outsped, and **Doubles ally combos** (spread + immunity, Weakness Policy triggers, supportive `Skill Swap` / `Gastro Acid` on partners). See [TEAM_DESIGN_CASE_STUDIES.md](../TEAM_DESIGN_CASE_STUDIES.md) §8 for the full list tied to Cascade White script behavior.

**Battle Scan** (hold **L** or **R** on the battle summary) shows enemy stats, abilities, and moves so you are not guessing blind — same Lever 6 philosophy.

---

## Do Easy, Normal, and Challenge use different AI?

**No.** Difficulty modes change **rules and trainer data**, not a separate AI ROM:

| Mode | Caps | Battle style | Bag in trainer battles | Trainer stats |
| --- | --- | --- | --- | --- |
| **Easy** | Off | Shift or Set (your choice) | Allowed | Lower IV/EV tier via TR3D |
| **Normal** | On (Unova → Johto → Red ladder) | Forced **Set** | **Not allowed** | Mid tier |
| **Challenge** | On (+ native zone offsets) | Forced **Set** | **Not allowed** | Higher tier + Challenge rosters |

Same Cascade White brain in all three. Easy trainers are softer because of **levels, IVs/EVs, and rosters**, and because you may use items — not because enemies “dumb down.”

---

## How is this different from Pokémon Unbound Insane myths?

**Unbound Insane** is deliberately labeled **unfair** by its creator; community FAQs document **switch-pattern anti-abuse** on some boss fights, while mirrors of official Discord FAQs state the AI **does not read move inputs** ([CREATOR_AND_PLAYER_CALLOUTS.md](CREATOR_AND_PLAYER_CALLOUTS.md) → Unbound notes).

Boundless’s posture is the opposite corner of the design space:

- **Symmetric rules** in Normal/Challenge (Set + no bag for both sides; caps discipline *your* overleveling, not hidden boss cheats).
- **Transparent tools** — Battle Scan + deterministic Cascade AI you can learn from repeated fights.
- **No alternate “Insane brain”** tied to difficulty — if a fight feels impossible, the documented levers are team choice, caps, and item prep windows ([BOUNDLESS_PREP_WINDOWS.md](BOUNDLESS_PREP_WINDOWS.md)), not undisclosed input reading.

For deeper hack-comparison research (not required for play): [BATTLE_AI_DESIGN.md](BATTLE_AI_DESIGN.md).

---

## Related reading

- [FEATURE_CATALOG.md](../FEATURE_CATALOG.md) — Enemy Battle AI Overhaul row  
- [DIFFICULTY_ANATOMY.md](../DIFFICULTY_ANATOMY.md) — Lever 6 (deterministic AI + Battle Scan)  
- [TEAM_DESIGN_CASE_STUDIES.md](../TEAM_DESIGN_CASE_STUDIES.md) — §8 Designing FOR Our Actual Enemy AI  
- [BOUNDLESS_PREP_WINDOWS.md](BOUNDLESS_PREP_WINDOWS.md) — caps, items, and moves per milestone (audit in progress)