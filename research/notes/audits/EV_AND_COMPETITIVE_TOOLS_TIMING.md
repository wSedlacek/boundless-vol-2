# EV & competitive tooling timing (structural audit)

The [base mart edits](../../../data/unwritten/base/economy_marts.json) specify when each clerk changes stock. They cannot by themselves establish the earliest possible pickup, BP exchange or story access. The [campaign](../../../docs/unwritten/README.md) can override these windows.

## 1. Where the base marts offer training tools

| Split | Clerk | Examples |
| --- | --- | --- |
| 1 | Virbank City, 28 | Ability Capsule |
| 2 | Castelia City, 9 | Lum Berry, Ability Capsule, Rare Candy |
| 4 | Driftveil Incense & Gear, 22 | All six Power items, Eviolite, Leftovers and mints |
| 4 | Driftveil Herb Shop, 21 | Protein and other vitamins |
| 6 | Opelucid City, 14 | Ability Patch, Ability Capsule and Linking Cord |

## 2. What these windows establish

Power items have a shop route in Driftveil. A BP exchange is therefore optional for obtaining them. For a particular boss, compare the [access split](BOUNDLESS_PREP_WINDOWS.md) and [item sources](../../../docs/unwritten/reference/ITEM_OBTAINABILITY.md). The cost of training a late recruit still needs a playtest.

## 3. Unbound contrast (documentary pain)

Community callouts (not creator-primary): EV training *“important”* by gyms 2–3 on Difficult; Power items *“NEED … way earlier”*; Destiny Knot ~5th badge vs early Everstone/Macho Brace feels odd ([unbound.md](../creator_callouts/unbound.md)).

**Boundless contrast (structural):**

| Pain (Unbound discourse) | Unwritten base posture |
| --- | --- |
| Late Power items | Driftveil offers the full set at split 4 |
| Late breeding kit | Capsule **Split 1**; no Unwritten base mart Destiny Knot callout |

**Radical Red contrast:** Caps drive **full-party level sync**; EV training is community meta ([caps thread](https://www.reddit.com/r/PokemonROMhacks/comments/jgh1rc/radical_red_level_caps/)). Boundless: **hard Edge** + EVs remain — prep includes spreads at cap, not only levels.

---

## 4. `economy_items.json` ability capsule placements (sample)

Ability Capsule replaces/expands several field pickups (e.g. TinyMushroom slot, Entralink orb slots) — see `economy_items.json` entries with `"new_item": "Ability Capsule"`. Confirms **exploration + mart** dual path for ability tweaks before midgame bosses.

---

## 5. Follow-ups

1. Check when the BP exchange opens relative to the Driftveil shops.
2. Add per-milestone **player_ev_tools** column to [boundless_prep_windows.json](boundless_prep_windows.json).
3. Playtest: first badge where **508 EV ace** appears vs player realistic EV investment.

---

## Related

- [ITEMS_AND_MARTS.md](../../../docs/unwritten/reference/ITEMS_AND_MARTS.md)
- [ITEM_OBTAINABILITY.md](../../../docs/unwritten/reference/ITEM_OBTAINABILITY.md)
- [PREP_WINDOW_MEGA_AND_MART_AUDIT.md](PREP_WINDOW_MEGA_AND_MART_AUDIT.md)