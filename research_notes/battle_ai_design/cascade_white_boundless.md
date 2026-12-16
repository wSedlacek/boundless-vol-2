# Battle AI design notes — Cascade White 2 → Boundless Black 2

In-repo implementation sources plus callouts in [`other_tracked_hacks.md`](../ROM%20hack%20creator%20player%20callouts/other_tracked_hacks.md) (Cascade White 2 section). Not a full `CascadeWhiteAI.md` opcode dump.

---

## What shipped in Boundless

From `src/ai_overhaul.c` header and [FEATURE_CATALOG.md](../../docs/FEATURE_CATALOG.md):

- Port of Cascade White `0.1.82` **`A2_AIChanges.cpp`** → **`src/ai_overhaul.c`**.
- **Gen 6–9 ID remapping**; CW-only custom quirks nulled (`0xFFFF`).
- Damage/type work delegated to BB2’s Fairy / modern engine hooks.
- **Advanced Enemy Switch AI enabled unconditionally** (no CW EventWork gate).
- **`a/1/6/9`** battle AI scripts remapped; **10 `OV 170` opcode hooks**.

Related player tool: **Battle Scan** (hold L/R) — [FEATURE_CATALOG.md](../../docs/FEATURE_CATALOG.md) Battle Scan row.

## Documented behaviors (design FOR the brain)

[TEAM_DESIGN_CASE_STUDIES.md](../../docs/TEAM_DESIGN_CASE_STUDIES.md) §8 — synergies Redux teams should expect:

1. Baton Pass sponsoring + **Unaware** respect.
2. Smart **Volt Switch / U-turn** via reserve power checks.
3. **Power Herb** two-turn KO bonuses.
4. **Pursuit**, Turn-1 **Fake Out** / priority when outsped.
5. **Doubles** spread+immunity, ally **Weakness Policy** / **Justified**, supportive **Gastro Acid / Skill Swap / Entrainment / Swagger** on partners.

[DIFFICULTY_ANATOMY.md](../../docs/DIFFICULTY_ANATOMY.md) Lever 6 — **deterministic** KO/switch/status/doubles logic **without input reading**; paired with Battle Scan.

## Difficulty modes

- **Easy / Normal / Challenge** change caps, Set/bag rules, and TR3D trainer stats — **not** a separate AI ROM ([BATTLE_AI_PLAYER_FAQ.md](../../docs/legacy_research/BATTLE_AI_PLAYER_FAQ.md); `src/difficulty_rules.c` has no AI branch).
- Easy mode AI opcodes only consider **revealed** player moves ([REDUX_PHILOSOPHY.md](../../docs/REDUX_PHILOSOPHY.md)) — information fairness tweak, same brain.

## Upstream Cascade White 2 (thin public doctrine)

From callouts only:

- `[creator]` TrustyPeaches / AphexCubed: upcoming **White 2 difficulty hack**; expressive backgrounds shared with BB2 — [r/PokemonROMhacks Mar 2026](https://www.reddit.com/r/PokemonROMhacks/comments/1rodagv/unova_has_never_looked_so_good_introducing/).
- **No** crawlable creator cap/AI philosophy doc as of Dec 2026 in callouts; Boundless treats **code injection + FEATURE_CATALOG** as source of truth.

## Gaps

- `CascadeWhiteAI.md` lives in upstream gitignored patches; this note does not reproduce script opcodes.
- Diff between CW `0.1.82` and Boundless remaps is **not** line-diffed in-repo here.