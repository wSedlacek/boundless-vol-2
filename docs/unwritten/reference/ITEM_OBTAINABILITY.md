# Law 12a · Player item obtainability

Every named item ID needs at least one way for the player to acquire it in
the single-player base game, including postgame. One-time rewards qualify. Law 12 and
the progression checks still govern timing, price and repeatability.

Run `make audit-items` to write the inventory to `build/nds/unwritten_items.json`.
Both this command and `make validate-unwritten-base` fail if a named ID lacks a
source, including newly named records. The [exception list](../../../data/unwritten/base/item_obtainability.json)
requires an exact ID, matching name and reason. Remove the exception if
an item gains a source. There is no allowance for unresolved findings.

## What counts

The validator reads simulated Unwritten base marts from the guide's active shop
directory, the ARM9 BP inventory, field pickups referenced by map objects,
NPC, story and trainer victory rewards, common and rare held items on active wild forms,
grotto items, trades and scripted gifts. Selected prize menus and cutscenes
have additional checks for the item assignment and grant instructions.
A change to their byte layout requires review. An enemy trainer holding an
item, a price record, a compatibility bit or a guide mention alone cannot
satisfy this rule.

Coverage records static source evidence. It cannot prove that a player can
meet every event condition, obtain both sides of a choice on one save, or
reach a particular tile. A finding can mean either a missing placement or
an acquisition mechanism that the scanner cannot yet trace.

## Resolution of the first audit

All 841 in-scope IDs have a source. The first audit found 770 and left
71 unresolved. The revised scanner reads the final two bytes of each
active trainer header, confirming Veteran Murphy's Heracronite reward.
The other 70 items gained explicit sources in the [placement guide](ITEMS_AND_MARTS.md).

- Specialty shops gained 56 items. All 31 outstanding berries have a
  renewable source. Nimbasa sells TM87, Mistralton sells Flying Gem and
  Driftveil Market sells Lucky Punch. The four wings at Mall Nine and
  Premier Ball at its ball counter can be purchased directly without
  depending on random drops or purchase bonuses.
- Fourteen Johto pickups replace duplicate supplies or treasure. Sacred
  Ash is in Bell Tower and Odd Keystone is in Dark Cave. The other twelve
  are legacy key items marked as collectibles in their Bag descriptions. Collecting a souvenir does not add a new quest.
  The old Mt. Silver Pass is inside Mt. Silver and is unnecessary for entry.

The same 111 named exceptions remain. They cover old quest and accessory
records, multiplayer and transfer features, mail, contest scarves, mulch,
Pokéathlon data cards and alternate fusion states. The old Oak's Letter
at ID 452 is exempt. The active letter at ID 1002 has its own scripted
source. The other 227 records are unnamed placeholders and the empty slot.
