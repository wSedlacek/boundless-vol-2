# EV & competitive tooling timing (structural audit)

Research date: 2026-12-15. Scan of `data/unwritten/base/economy_items.json`, `economy_marts.json`, and Strategy Guide extras (`tools/guide/boundless_official_extras.json`). **Not** playtest-proved reachability.

Contrast references: [Creator & Player Callouts](../creator_callouts/README.md) (Unbound EV pain, RR cap culture).

---

## 1. What Vol. II actually stocks (summary)

| Tool class | In Vol. II economy JSON / marts? | First structural unlock (split / badge band) |
| --- | --- | --- |
| **Ability Capsule** | **Yes** — specialty marts + field replacements | **Split 1** Virbank/Castelia specialty (`₽5,000`) |
| **Ability Patch** | Guide / PWT Reminder Girl — **not** in `economy_marts.json` clerk lists | Post-PWT / facility (guide extras) |
| **Power items (Bracer/Belt/Lens/Band/Anklet/Weight)** | **Not** in `economy_items.json` / marts | **BP exchange** after **3 badges** per official extras (vanilla facility) |
| **Wings (stat)** | Not mart-listed; guide: Driftveil Drawbridge shadows | **Split ~4** (post-Elesa) per guide |
| **Vitamins (Protein, etc.)** | Standard marts — unchanged bulk policy | Early marts (vanilla) |
| **Macho Brace** | **Not** economy scan hit | Johto trade note removes Macho Brace from Machoke gift — uses **Flame Orb** instead (`trades_gifts.json`) |
| **Destiny Knot / Everstone** | Not in Vol. II mart scan | Unbound community pain point — compare §3 |
| **Breeding incenses** | Preserved Law 9 — Driftveil market stall | Midgame |

**Cluster:** Competitive **held** tooling clusters **Split 1** (Capsule), **Split 3+** (BP Power items), **Split 5** (Power Herb, Boots, shards — see [ITEMS_AND_MARTS.md](../../../docs/unwritten/reference/ITEMS_AND_MARTS.md)), **Split 7–8** (Focus Sash, Choice, Life Orb — Opelucid/League specialty).

---

## 2. Timeline vs gym splits (Unova)

| Split | Badges (approx.) | Competitive tools newly relevant | First bosses with meaningful enemy EVs (Normal `TR3D`) |
| ---: | --- | --- | --- |
| 0–1 | 0–1 | Pecha; early TMs; Capsule at specialty | Light EVs / IVs tier 0–1 |
| 2–3 | 2–3 | BP Power items **available** (facility); weather TMs ₽10k | Spreads thicken; Elesa/Clay windows |
| 4–5 | 4–5 | Wings (guide); Driftveil herbs; Mistralton **Power Herb** | Skyla+ — setup items matter |
| 6–8 | 6–8 | League Ether/Rare Candy; full tactical mart | E4/Iris — pinnacle aces may use tier-1 **508 EV** on ace slots (see [DIFFICULTY_ANATOMY.md](../../../docs/unwritten/reference/DIFFICULTY_ANATOMY.md)) |

**First EV-relevant boss — structural answer:**

- Enemy **custom EVs** land when `TR3D` tier applies to milestone trainers (Normal: organic **0–468 EV**, Challenge: **508 EV** on late splits).
- Player **Power-item grinding** is **optional** and **gated behind BP + 3 badges**, while bosses before Burgh cannot assume Power-item sweeps.
- **Ability rerolls** are affordable from **Gym 1 band** — stronger than Unbound’s late Destiny Knot complaint.

**Open:** Whether **3-badge BP** is early enough for intended Normal fairness in blind playtests.

---

## 3. Unbound contrast (documentary pain)

Community callouts (not creator-primary): EV training *“important”* by gyms 2–3 on Difficult; Power items *“NEED … way earlier”*; Destiny Knot ~5th badge vs early Everstone/Macho Brace feels odd ([unbound.md](../creator_callouts/unbound.md)).

**Boundless contrast (structural):**

| Pain (Unbound discourse) | Boundless Vol. II posture |
| --- | --- |
| Late Power items | Same vanilla **3-badge BP** gate — **not earlier** in JSON; mitigated by **lighter EV necessity** on early `TR3D` tiers |
| Late breeding kit | Capsule **Split 1**; no Vol. II mart Destiny Knot callout |

**Radical Red contrast:** Caps drive **full-party level sync**; EV training is community meta ([caps thread](https://www.reddit.com/r/PokemonROMhacks/comments/jgh1rc/radical_red_level_caps/)). Boundless: **hard Edge** + EVs remain — prep includes spreads at cap, not only levels.

---

## 4. `economy_items.json` ability capsule placements (sample)

Ability Capsule replaces/expands several field pickups (e.g. TinyMushroom slot, Entralink orb slots) — see `economy_items.json` entries with `"new_item": "Ability Capsule"`. Confirms **exploration + mart** dual path for ability tweaks before midgame bosses.

---

## 5. Follow-ups

1. Cross-check **PWT open flag** vs Split 3 in scripts (facility timing).
2. Add per-milestone **player_ev_tools** column to [boundless_prep_windows.json](boundless_prep_windows.json).
3. Playtest: first badge where **508 EV ace** appears vs player realistic EV investment.

---

## Related

- [ITEMS_AND_MARTS.md](../../../docs/unwritten/reference/ITEMS_AND_MARTS.md)
- [ITEM_OBTAINABILITY.md](../../../docs/unwritten/reference/ITEM_OBTAINABILITY.md)
- [PREP_WINDOW_MEGA_AND_MART_AUDIT.md](PREP_WINDOW_MEGA_AND_MART_AUDIT.md)