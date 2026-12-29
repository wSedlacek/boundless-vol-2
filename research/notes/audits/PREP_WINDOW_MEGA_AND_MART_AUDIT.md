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

Sources: [DIFFICULTY_ANATOMY.md](../../../docs/unwritten/reference/DIFFICULTY_ANATOMY.md) §5C, [DESIGN_PHILOSOPHY.md](../../../docs/unwritten/reference/DESIGN_PHILOSOPHY.md) Law 6c/6d, `tools/unwritten/validate_base.py` `_STORY_MEGA_STONES_6D`.

### Story Mega Stones by unlock split (Law 6d)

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

Heartfelt pattern: **Starly + Staraptite early**, power gated by **evo level + Mega Ring**. Vol. II structural mirrors:

| Piece | Discover early | Activate later |
| --- | --- | --- |
| **Beedrillite** | Lostlorn Forest (`economy_items.json` mega_swap, Split 3) | Needs **Mega Ring** (post-Burgh) + Beedrill line under cap |
| **Pinsirite** | Route 12 gift (Split 6; swapped with Beedrillite for Law 6d) | Species co-located; Ring already owned |
| **Scizorite + Ring** | Burgh reward | First *player* Mega into Elesa (cap 30) |
| **Riolu** | Floccesy Ranch (Cheren T1) | Lucario at Lv 24. Lucarionite is League-band |
| **Magnemite line** | Virbank (Roxie/Skyla solutions) | Magnezone timing vs Driftveil–Mistralton caps |

**Windows where stone may sit idle:** any Split **3** stone obtained before the player finishes Burgh is blocked by **no Ring**; after Burgh, stones can still wait on **evo level / cap** (Starly-class). Per-milestone `evo_mega_pieces` in the JSON marks `player_mega_usable_this_window`.

---

## 2. Specialty marts mapped onto gym windows

Specialty clerks use `replace_items` (full curated stock). Cumulative unlock = all specialty / market / battle clerks with `split ≤ gym split`.

| Gym (incoming cap) | Split | Specialty / market newly relevant | Setup / status highlights |
| --- | ---: | --- | --- |
| Cheren (13) | 0 | Early Town Specialty | Pecha/Chesto/Cheri, Chople, Soothe Bell |
| Roxie (18) | 1 | **Virbank / Castelia Specialty** | **Lum**, Sitrus, Ability Capsule, early Gen 9 TMs |
| Burgh (24) | 2 | + Poké Ball Specialty (Castelia) | Balls only — Lum already from Split 1 |
| Elesa (30) | 3 | **Nimbasa Specialty** + Utility TM Clerk | Wacan/Occa/Shuca, Air Balloon, Terrain tools, weather TMs |
| Clay (35) | 4 | **Driftveil Specialty** + Market Stall | White/Mental Herb, Smooth/Damp Rock, Eviolite, Leftovers |
| Skyla (41) | 5 | **Mistralton Specialty** + Weather/Flying TM Clerk | **Power Herb**, Boots, Goggles, stones/shards |
| Drayden (47) | 6 | Undella + Lacunosa Specialty; Setup TM Clerk | Yache/Haban, Heat/Icy Rock; Calm Mind / Bulk Up TMs |
| Marlon (52) | 7 | **Opelucid / League Specialty** + Mall Nine Battle/TM | Focus Sash, Choice, Life Orb, Assault Vest |

Full item lists: `data/unwritten/base/economy_marts.json`. Player-facing summary: [ITEMS_AND_MARTS.md](../../../docs/unwritten/reference/ITEMS_AND_MARTS.md).

---

## 3. Unova gym candidate-gate coverage

Curriculum `intended_solutions` = designer-authored **candidate gates** (boss hole → counter under cap). Counts below from `curriculum.json` (2026-12-15).

| Gym | Cap | Gimmick (short) | # solutions | Mart split available | Sample T1 counters |
| --- | ---: | --- | ---: | ---: | --- |
| Cheren | 13 | Work Up / Normal burst | 4 | 0 | Riolu, Machop, Rookidee, Mareep |
| Roxie | 18 | Toxic Spikes → Venoshock | 4 | 1 | Magnemite, Koffing, Growlithe, Timburr |
| Burgh | 24 | Sticky Web + Mega Scizor → Leavanny | 6 | 2 | Fletchinder, Growlithe, Golbat, Roggenrola, Drilbur, Koffing |
| Elesa | 30 | Volt Switch + Electric Terrain → Zebstrika | 4 | 3 | Krokorok, Vibrava, Gligar, Lilligant (T2) |
| Clay | 35 | Sand Stream → Sand Rush Excadrill | 4 | 4 | Azumarill, Ferroseed, Roselia, Palpitoad |
| Skyla | 41 | Tailwind → Mega Altaria / Swanna | 4 | 5 | Magnezone, Galvantula, Ferrothorn, Gigalith |
| Drayden | 47 | DD / Dragons → Mold Breaker Haxorus | 4 | 6 | Clefable, Weavile, Skarmory, Jellicent |
| Marlon | 52 | Drizzle / Swift Swim → Jellicent | 4 | 7 | Gastrodon, Amoonguss, Torkoal, Eelektross |

JSON field: `candidate_gate_coverage` per milestone. Roles/moves/TMs stay on each solution object.

---

## 4. Replacement-team / mid-evo loops

Structural “late recruit → evo item → kit → cap” loops called out by curriculum sources (not playtested):

| Loop | Recruit window | Finish under | Kit / mart |
| --- | --- | --- | --- |
| Riolu → Lucario | Pre-Cheren | Lv 24 at Castelia. Mega much later | Early Chople Berry |
| Magnemite → Magnezone | Pre-Roxie | Clay–Skyla caps | Thunderstone at Mistralton specialty (Split 5) |
| Ferroseed → Ferrothorn | Pre-Clay | Skyla answers | Leftovers / Eviolite at Driftveil market |
| Frillish → Jellicent | Early Virbank catch | Drayden Fairy/Ice answers | Undella Ice/Dragon berries (Split 6) |
| Trapinch → Vibrava → Flygon | Desert / Relic (Elesa) | Drayden pivot slot | Standard evo levels vs cap 30→47 |

**Honest TODO:** quantify EXP catch-up cost per loop under Edge EXP (`catch_up_cost` still open in prep JSON).

---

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
- `evo_mega_pieces` (Ring gate + Law 6d stones + economy mega placements)
- `candidate_gate_coverage`
- `moves_tm_tutors` (curriculum TMs + clerk unlocks + doc pointers)
- `discover_early_activate_later` (shared candidate list)

Still **TODO**: `reachable_species_notes`, `catch_up_cost`, `ai_preferences`.
