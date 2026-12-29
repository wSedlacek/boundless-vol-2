# Reusing Reforged battle backgrounds in Unwritten

With Sinnoh installed, Unwritten reuses nine Reforged scenes across **157 zones**. The [regional selector](../../compat/unwritten/src/unwritten_battle_backgrounds.h) covers 30 Kanto zones, 46 Johto and Mt. Silver zones, 35 Act I Unova zones and 46 Black 2 Unova zones. Viridian Forest, Ilex Forest and inner Pinwheel Forest all use Eterna Forest (84) on grass.

The [renderer](../../compat/unwritten/patches/0010-bw1-zone-backdrops-and-beacons.patch) uses the existing [Sinnoh resources](../../tools/unwritten/sinnoh_backgrounds.py). Outside Sinnoh the selection applies to random encounters, visible wild encounters, Juniper’s Route 1 catching demonstration, fishing and local trainers without a background or pedestal override. Visible wild encounters use the Pokémon’s tile for scenery, so a player standing on the path can still see the meadow. Static encounters, bridges, catwalks, studio battles and builds without the Reforged table keep their existing selection.

Local trainers can challenge from paths outside the encounter tiles, as Bianca does on Route 2. On mapped routes, the scenery follows the surrounding landscape on ordinary paths, puddles and inland sand. Forest paths, cave floors, marsh banks outside winter and the Lake of Rage shore use their regional scene. Coastal shallows use the beach and rippling water uses the local water scene. The player’s actual terrain still controls battle mechanics. The tables below describe the base terrain choices.

## Scene key

Numbers are Reforged **scene rows**, before time-of-day adjustment. A slash separates land from water. Apply each choice only to the indicated terrain. Keep the current background for every unlisted surface.

| Scene | Sinnoh reference (local map ID) | Where it fits |
| --- | --- | --- |
| 74 / 90 | Route 203 (344), Lake Verity (311) | Early grass routes and calm freshwater |
| 71 / 87 | Route 209 (356) | Open country and rivers on longer routes |
| 84 | Eterna Forest (203) | Enclosed woodland, away from clearings and buildings |
| 80 | Standard cave override, including Celestic ruins (449) | Plain rock passages, including cave water with ground 6 |
| 105, 108 | Route 213 (373) | Coastal water and dry sand respectively |
| 147 | Great Marsh (504–509) | Mud and reeds, ground 9. Keep the current winter background |
| 81 / 93 | Lake Acuity (318) | Review snow-covered land and cold open water |
| 151 | Oreburgh Mine (199) | Review excavated tunnels with visible mining works |
| 150 | Stark Mountain (263–265) | Review volcanic interiors only |

For the outdoor rows above use the listed ID from 06:00 to 16:59, +1 from 17:00 to 19:59 and +2 overnight. Rows 80, 150 and 151 stay fixed. **Review** marks candidates left on the current backgrounds.

## Kanto

These are [Heartfelt source map IDs](../../tools/unwritten/kanto_region.py). Resolve them through `ZONE[i]`. The imported maps do not have a constant offset.

| Map IDs | Destination | Scene or review candidate |
| --- | --- | --- |
| 9–10, 13–16, 27–29, 414 | Routes 1–2, 5–8, 22, 24–25, both Route 2 sections | 74 / 90, excluding Nugget Bridge |
| 11–12, 17–19, 21–23, 388 | Routes 3–4, 9–11 and 13–15 | 71 / 87 on grass and water. Keep bare rock and sand |
| 20, 24–26, 422 | Route 12 and Cycling Road corridor | Review 71 for verges only. Keep piers, pavement and elevated road |
| 147 | Viridian Forest | 84 on grass, 90 on water |
| 106, 107, 108, 448, 452 | Diglett’s Cave, Mt. Moon, Rock Tunnel | 80 underground. Keep Mt. Moon Square (449, 513) outdoors |
| 145, 450–451 | Cerulean Cave | Review 80 for ordinary tunnels only, preserve special chambers |
| 91–93, 620–621 | Routes 19–21, Western Channel, Seafoam exterior | 105 on open sea, 108 on sand |
| 54, 57 | Vermilion, Cinnabar | Review 105 facing open sea. Preserve port and island landmarks |
| 109 | Pal Park | Review 74 on meadow tiles and 84 in woods if distinguishable |

## Johto and Unova

The next tables group locations by the [BB2 encounter catalog](../../data/unwritten/base/encounters.json) and [BW1 encounter catalog](../../data/unwritten/bw1_encounters.json). IDs identify content for review, **never runtime zones**. The gaps below account for the remaining catalog entries. A row can cover only part of a map.

### Johto

| BB2 IDs | Destination | Scene or review candidate |
| --- | --- | --- |
| 148–150, 152, 154–157, 159–160, 184 | Routes 29–32, 34–39 and 48 | 74 / 90 on rural sections |
| 141–142, 153, 161, 163–164, 166, 182–183, 207, 212 | Mt. Silver foothills and Routes 33, 46, 42–44, 45, 47, 27, 28 | 71 / 87 inland. Routes 27 and 47 use 105 on water and 108 on sand |
| 151, 158, 165, 167 | Violet, Ecruteak, Lake of Rage, Blackthorn | 90 on freshwater. Keep town land and scripted lake events |
| 147, 168–170, 206 | Olivine, Routes 40–41, Cianwood, Cherrygrove | 105 offshore, 108 on beaches. Keep harbor structures |
| 178 | Ilex Forest | 84 on grass, 90 on water |
| 175–177, 179–180, 198–205, 213 | Union Cave, Slowpoke Well, Victory Road, Mt. Mortar, Dark Cave, Cliff Cave | 80 on ordinary cave floors and pools |
| 138, 140, 143–144, 186–187, 214–217 | Mt. Silver caves, Cliff Edge Gate, Tohjo Falls, Whirl Islands | Review 80 outside boss rooms, waterfalls and whirlpools |
| 139, 181 | Mt. Silver slopes, National Park | Review 81 on snow away from the shrine and 74 on open lawns |

### Unova across both eras

| BB2 IDs | BW1 IDs | Destination | Scene or review candidate |
| --- | --- | --- | --- |
| 44–45, 99–101, 120, 128–129 | 77–79, 102 | Floccesy Ranch, Routes 1–3, 12, 19–20 | 74 / 90 on grass and ponds |
| 106–107, 111, 119, 122, 124–125, 130–131 | 83–84, 88, 99–101, 104, 106–107 | Routes 5–7, BW1 Route 10, 11, 14–16, 22–23 | 71 / 87 on grass and water. Keep bridges, pavement and snow |
| 8–9, 126, 135 | 5–6, 108 | Pinwheel, Lostlorn, Pledge Grove | 84 inside woods, 74 in outer grass, 90 on water |
| 2, 116–117 | 2, 93–94 | Icirrus, Route 8, Moor of Icirrus | 147 on mud and swamp tiles outside winter |
| 0, 3 | 0 | Striaton and Aspertia | 90 on ponds |
| 5, 43, 121, 127, 132–134 | 72–73, 76, 103, 109–111 | Humilau, Undella, Routes 13, 17–18 and 21 | 105 offshore, 108 on sand. Exclude P2 Lab (72), bridge (76) and boardwalks |
| 31, 71–80, 93–94, 102–103, 108–109 | 52–55, 80–81, 85–87, 96–98 | Victory Road, Seaside, Wellspring, Mistralton and Challenger’s caves | 80 in ordinary caverns only. Keep summit, terraces and legendary rooms. Skip BW1 entrance 52, chamber 87 and BB2 sectors 72–73, 76 and 79 |
| 23–26, 81–86 | 44–47 | Twist Mountain, Relic Passage, Clay Tunnel | Review 151 in worked mines, 80 in bare tunnels. Preserve outdoor quarry views |
| 48–60 | — | Reversal Mountain | Review 150 only where hot rock is visible. Keep cool or flooded variants |
| 95 | — | Nature Preserve | Review 84 in woodland, 74 / 90 in clearings and ponds |

## Gaps after mapping

Keep the existing backgrounds in these locations. A gap means no convincing reuse candidate yet, so it does not necessarily require new art.

| Region | Unmapped locations | Missing visual match |
| --- | --- | --- |
| Kanto | Seafoam interiors (146, 453–456), Mt. Moon Square, Hidden Grottos, remaining town maps and interiors | Ice caverns, moonlit plaza, grotto enclosures and recognizable streets. Preserve Silph, Power Plant, ship, Gyms and Dojo |
| Johto | BB2 137, 162, 171–174, 185, 188–197, 208–211, 218 | Mt. Silver summit, Ruins of Alph, Burned, Sprout and Bell Towers, Dragon’s Den and Ice Path need their own silhouettes or materials |
| Unova | BB2 1, 4, 6–7, 37–42, 46–47, 96–98, 118. BW1 1, 3–4, 40, 74–75, 95 | Urban park, ports, Dreamyard, sewers, labs, factories, Cold Storage, bridges and shopping highway |
| Unova | BB2 10–22, 27–30, 32–36, 61–70, 87–92, 104–105, 110, 112–115, 123. BW1 7–39, 41–43, 48–51, 68–71, 82, 89–92, 105 | Desert and construction, ancient ruins, charged crystals, towers, Giant Chasm, Strange House, special chambers and shrine. Beach sand would imply the wrong surroundings |
| Unova | BW1 56–67 | Victory Road terraces, upper cliffs and summit need exposed mountain views |
| Other locations | BB2 136, 145–146 | Flower Paradise, Eternatus shrine and Faraway Island need individual review. Do not inherit BW1 Route 10 by name |

**Across all regions**, retain unique Gym, League, villain, legendary and story scenes, studio battles, bridge decks and any unmatched interiors. The catalogs cover wild encounters. Trainer-only rooms and scripted overrides need a separate zone check.

## Verification

Check grass in Viridian Forest (zone 1749), Ilex Forest (1120) and Pinwheel Forest (155 or Act I zone 1435) at noon, dusk and night. Compare a riverbank with the adjacent bridge, and shore fishing with Surf. Fishing uses ground 6 while the standing tile selects the view. Repeat with Sinnoh omitted to verify fallback.
