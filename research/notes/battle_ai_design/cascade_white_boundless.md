# Battle AI design notes — Cascade White 2 → Boundless Black 2

In-repo implementation sources plus callouts in [`other_tracked_hacks.md`](../creator_callouts/other_tracked_hacks.md) (Cascade White 2 section). Not a full `CascadeWhiteAI.md` opcode dump.

---

## What shipped in Boundless

The [current architecture](../../../docs/nds/AI.md) keeps native BW2 scripts in
`a/1/6/9`. [Runtime hooks](../../../nds/payload/battle_ai.c) forecast damage, rank
switches and answer script queries. [Policy helpers](../../../shared/battle_ai_policy.c)
apply information limits, hazard costs and switch thresholds (covered by host unit tests in
[`tests/nds/test_battle_ai_policy.py`](../../../tests/nds/test_battle_ai_policy.py)). Earlier notes
about a replacement script bank and `ai_overhaul.c` describe a different
implementation.

Related player tool: **Battle Scan** (hold L/R) — [FEATURE_CATALOG.md](../../../docs/nds/FEATURE_CATALOG.md) Battle Scan row.

## Documented behaviors (design FOR the brain)

[TEAM_DESIGN_CASE_STUDIES.md](../../../docs/unwritten/reference/TEAM_DESIGN_CASE_STUDIES.md) §8 — synergies Vol. II teams should expect:

1. Baton Pass sponsoring + **Unaware** respect.
2. Smart **Volt Switch / U-turn** via reserve power checks.
3. **Power Herb** two-turn KO bonuses.
4. **Pursuit**, Turn-1 **Fake Out** / priority when outsped.
5. **Doubles** spread+immunity, ally **Weakness Policy** / **Justified**, supportive **Gastro Acid / Skill Swap / Entrainment / Swagger** on partners.

These are team design hypotheses. The native script's final choice needs
separate evidence. Damage forecasts are deterministic, while switch decisions
and Illusion ranking can consume random rolls.

## Difficulty modes

The [move filter](../../../shared/battle_ai_policy.c) skips exhausted moves. Easy
uses revealed moves. Normal also considers unrevealed same-type attacks.
Challenge can consider all moves with PP. No mode needs the player's pending
command. See the [player FAQ](../../../docs/unwritten/reference/BATTLE_AI_PLAYER_FAQ.md).

## Upstream Cascade White 2 (thin public doctrine)

From callouts only:

- `[creator]` TrustyPeaches / AphexCubed: upcoming **White 2 difficulty hack**; expressive backgrounds shared with BB2 — [r/PokemonROMhacks Mar 2026](https://www.reddit.com/r/PokemonROMhacks/comments/1rodagv/unova_has_never_looked_so_good_introducing/).
- **No** crawlable creator cap/AI philosophy doc as of Dec 2026 in callouts; Boundless treats **code injection + FEATURE_CATALOG** as source of truth.

## Gaps

- `CascadeWhiteAI.md` lives in upstream gitignored patches; this note does not reproduce script opcodes.
- Diff between CW `0.1.82` and Boundless remaps is **not** line-diffed in-repo here.