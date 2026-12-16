# EV & competitive tooling timing (structural audit)

Research date: 2026-12-15. Scan of `data/redux/economy_items.json`, `economy_marts.json`, and Strategy Guide extras (`tools/guide/boundless_official_extras.json`). **Not** playtest-proved reachability. Addresses backlog **#19**, **#20**.

Contrast references: [CREATOR_AND_PLAYER_CALLOUTS.md](CREATOR_AND_PLAYER_CALLOUTS.md) (Unbound EV pain, RR cap culture).

---

## 1. What Redux actually stocks (summary)

| Tool class | In Redux economy JSON / marts? | First structural unlock (split / badge band) |
| --- | --- | --- |
| **Ability Capsule** | **Yes** — specialty marts + field replacements | **Split 1** Virbank/Castelia specialty (`₽5,000`) |
| **Ability Patch** | Guide / PWT Reminder Girl — **not** in `economy_marts.json` clerk lists | Post-PWT / facility (guide extras) |
| **Power items (Bracer/Belt/Lens/Band/Anklet/Weight)** | **Not** in `economy_items.json` / marts | **BP exchange** after **3 badges** per official extras (vanilla facility) |
| **Wings (stat)** | Not mart-listed; guide: Driftveil Drawbridge shadows | **Split ~4** (post-Elesa) per guide |
| **Vitamins (Protein, etc.)** | Standard marts — unchanged bulk policy | Early marts (vanilla) |
| **Macho Brace** | **Not** economy scan hit | Johto trade note removes Macho Brace from Machoke gift — uses **Flame Orb** instead (`trades_gifts.json`) |
| **Destiny Knot / Everstone** | Not in redux mart scan | Unbound community pain point — compare §3 |
| **IV view** | **Shipped QoL** — L/R on Summary ([redux/README.md](../redux/README.md)) | From game start |
| **Breeding incenses** | Preserved Law 9 — Driftveil market stall | Midgame |

**Cluster (#20):** Competitive **held** tooling clusters **Split 1** (Capsule), **Split 3+** (BP Power items), **Split 5** (Power Herb, Boots, shards — [ECONOMY_STATUS_AND_SETUP_AUDIT.md](ECONOMY_STATUS_AND_SETUP_AUDIT.md)), **Split 7–8** (Focus Sash, Choice, Life Orb — Opelucid/League specialty).

---

## 2. Timeline vs gym splits (Unova)

| Split | Badges (approx.) | Competitive tools newly relevant | First bosses with meaningful enemy EVs (Normal `TR3D`) |
| ---: | --- | --- | --- |
| 0–1 | 0–1 | Pecha; early TMs; Capsule at specialty | Light EVs / IVs tier 0–1 |
| 2–3 | 2–3 | BP Power items **available** (facility); weather TMs ₽10k | Spreads thicken; Elesa/Clay windows |
| 4–5 | 4–5 | Wings (guide); Driftveil herbs; Mistralton **Power Herb** | Skyla+ — setup items matter |
| 6–8 | 6–8 | League Ether/Rare Candy; full tactical mart | E4/Iris — pinnacle aces may use tier-1 **508 EV** on ace slots (see [DIFFICULTY_ANATOMY.md](../DIFFICULTY_ANATOMY.md)) |

**First EV-relevant boss (#19) — structural answer:**

- Enemy **custom EVs** land when `TR3D` tier applies to milestone trainers (Normal: organic **0–468 EV**, Challenge: **508 EV** on late splits).
- Player **Power-item grinding** is **optional** and **gated behind BP + 3 badges**, while bosses before Burgh cannot assume Power-item sweeps.
- **IV inspection** is immediate; **ability rerolls** are affordable from **Gym 1 band** — stronger than Unbound’s late Destiny Knot complaint.

**Open:** Whether **3-badge BP** is early enough for intended Normal fairness — human playtest **#71**.

---

## 3. Unbound contrast (documentary pain, #19)

Community callouts (not creator-primary): EV training *“important”* by gyms 2–3 on Difficult; Power items *“NEED … way earlier”*; Destiny Knot ~5th badge vs early Everstone/Macho Brace feels odd ([unbound.md](../../research_notes/ROM%20hack%20creator%20player%20callouts/unbound.md)).

**Boundless contrast (structural):**

| Pain (Unbound discourse) | Boundless Redux posture |
| --- | --- |
| Late Power items | Same vanilla **3-badge BP** gate — **not earlier** in JSON; mitigated by **lighter EV necessity** on early `TR3D` tiers |
| Late breeding kit | Capsule **Split 1**; no Redux mart Destiny Knot callout |
| IV/EV opacity | **Summary IV/EV toggle shipped** |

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

- [ITEM_GUIDE_HONESTY.md](ITEM_GUIDE_HONESTY.md)
- [ITEMS_AND_MARTS.md](../redux/ITEMS_AND_MARTS.md)
- [ECONOMY_STATUS_AND_SETUP_AUDIT.md](ECONOMY_STATUS_AND_SETUP_AUDIT.md)