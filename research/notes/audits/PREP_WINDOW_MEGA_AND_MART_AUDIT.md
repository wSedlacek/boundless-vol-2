# Prep-window mega, mart & candidate-gate audit

Research date: 2026-12-15. Structural scan of `data/unwritten/base/` (curriculum, economy marts/items, encounters via curriculum sources). **Not** a blind playtest.

Machine export refreshed by [`research/scripts/generate_prep_windows.py`](../../scripts/generate_prep_windows.py) → [boundless_prep_windows.json](boundless_prep_windows.json).

Related: [PREP_WINDOW_LEARNINGS.md](../other_hacks/PREP_WINDOW_LEARNINGS.md), [BOUNDLESS_PREP_WINDOWS.md](BOUNDLESS_PREP_WINDOWS.md), [LEVEL_CAPS_AND_PREP.md](../../../docs/unwritten/reference/LEVEL_CAPS_AND_PREP.md).

---

## 1. Mega Ring unlock vs stone timing

| Fact | Source |
| --- | --- |
| **Player Mega Ring** | Awarded with **Scizorite** on **Burgh** victory — “defeat Burgh → earn Scizorite + Mega Ring” |
| **Burgh exam** | Burgh fields **Mega Scizor** *before* the player owns the Ring (intentional Mega exam) |
| **Symmetric Mega vs Mega** | From **Elesa (Split 3 / Badge 4)** onward |

Sources: [DIFFICULTY_ANATOMY.md](../../../docs/unwritten/reference/DIFFICULTY_ANATOMY.md) §5C, [DESIGN_PHILOSOPHY.md](../../../docs/unwritten/reference/DESIGN_PHILOSOPHY.md) Laws 8a and 8b, [story stone table](../../../tools/unwritten/base_lib.py) (`STORY_MEGA_STONES`).

### Story Mega Stones by unlock split (Law 8b)

Stone listed at split **N** must have its evolutionary line obtainable by that split (validator-enforced). Full table lives in the generator + JSON `story_mega_stones_by_split`.

| Unlock split | Badge band (approx.) | Example stones |
| ---: | --- | --- |
| **3** | Post-Burgh / Elesa window | Scizorite, Beedrillite, Manectite, Mawilite, … |
| **4** | Clay window | Eelektrossite, Skarmorite, starterites, … |
| **5** | Skyla window | Kangaskhanite, Absolite, Slowbronite, … |
| **6** | Drayden window | Altarianite, Pinsirite, Alakazite, … |
| **7** | Marlon window | Drampanite, Sharpedonite, Laprasite G |
| **8** | Late Unova | Dragoninite |

### Bag-before-power candidates

Heartfelt pattern: **Starly + Staraptite early**, power gated by **evo level + Mega Ring**. Unwritten base structural mirrors:

| Piece | Discover early | Activate later |
| --- | --- | --- |
| **Beedrillite** | Lostlorn Forest (`economy_items.json` mega_swap, Split 3) | Needs **Mega Ring** (post-Burgh) + Beedrill line under cap |
| **Pinsirite** | Route 12 gift (Split 6; swapped with Beedrillite for Law 8b) | Species co-located; Ring already owned |
| **Scizorite + Ring** | Burgh reward | First *player* Mega into Elesa (cap 30) |
| **Riolu** | Floccesy Ranch (Cheren T1) | Lucario at Lv 24. Lucarionite is League-band |
| **Magnemite line** | Virbank (Roxie/Skyla solutions) | Magnezone timing vs Driftveil–Mistralton caps |

**Windows where stone may sit idle:** any Split **3** stone obtained before the player finishes Burgh is blocked by **no Ring**; after Burgh, stones can still wait on **evo level / cap** (Starly-class). Per-milestone `evo_mega_pieces` in the JSON marks `player_mega_usable_this_window`.

---

## 2. Matching shop stock to a fight

Read each [milestone](BOUNDLESS_PREP_WINDOWS.md) against its **access split**. Some opponents appear before the rest of the split opens. For example, the first Route 4 encounter does not grant access to Nimbasa purchases.

The [mart inventory](../../../docs/unwritten/reference/ITEMS_AND_MARTS.md) distinguishes replacement stock from additions. Virbank offers Ability Capsules at split 1. The standard one-badge clerk offers Sitrus Berries. Castelia adds Lum Berries at split 2, after Roxie. Driftveil sells Power items at split 4.

## 3. Checking a proposed counter

The [curriculum](../../../data/unwritten/base/curriculum.json) names candidate species and their roles. The preparation export lists them for each fight. Check the encounter method and season, then compare the evolution requirement and relevant move level with the incoming cap. A species entry alone does not prove the full set is available.

## 4. Late recruits

A pre-Roxie Magnemite and a Magnezone used for Skyla require different checks. The Mistralton clerk lists a Thunderstone in split 5. Confirm access before the fight and budget for the stone and any required moves. The exported catch-up cost remains open for playtesting.

## 5. TM / tutor inventory

| What exists | Pointer |
| --- | --- |
| Mart TM clerks by split | `economy_marts.json` (Nimbasa Utility, Mistralton Weather/Flying, Setup, Mall Nine Power/Modern) |
| Compatibility / learnset changes | [MOVE_AND_LEARNSET_CHANGES.md](../../../docs/unwritten/reference/MOVE_AND_LEARNSET_CHANGES.md), `balance_learnsets.json` |
| Per-solution TM citations | `curriculum.json` `intended_solutions[].tm` (exported on each milestone) |
| **Missing** | No repo `machines.json` field-TM location table |

**Stub TODO:** ROM/script pass for overworld TM balls + Move Reminder / tutor NPCs per incoming cap. Until then, prep JSON `moves_tm_tutors.todo` documents the gap; do not invent locations.

---

## 6. Generator enrichment

[`research/scripts/generate_prep_windows.py`](../../scripts/generate_prep_windows.py) now fills (structural, not playtest):

- `held_items_marts` / `status_berry_answers`
- `evo_mega_pieces` (Ring gate + Law 8b stones + economy mega placements)
- `candidate_gate_coverage`
- `moves_tm_tutors` (curriculum TMs + clerk unlocks + doc pointers)
- `discover_early_activate_later` (shared candidate list)

Still **TODO**: `reachable_species_notes`, `catch_up_cost`, `ai_preferences`.
