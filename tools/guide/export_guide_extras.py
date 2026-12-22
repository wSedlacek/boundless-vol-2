#!/usr/bin/env python3
"""Extract Vol. II-exact Move Tutors, Battle Facilities, Wild Held Items & World Map datasets.

Reads directly from the compiled Layer 2 Vol. II ROM (`build/nds/bb2_vol2.nds`) and
the unpacked guide data in `web/public/data/`, writing compact JSON files into
`web/public/extras/` (which is preserved across `make guide-pages` and `make guide`).
"""
from __future__ import annotations

import argparse
import glob
import json
import re
import struct
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import ndspy.codeCompression
import ndspy.narc
import ndspy.rom
from tools.species_ids import SpeciesIds
from tools.vol2.vol2_lib import BB2Lookup, decode_gen5_text, norm_key

# Exact BW2 60 Shard Tutor bit positions, move IDs, shard colors, and costs (verified vs a/0/1/6)
SHARD_TUTORS = [
    # Driftveil City — Red Shards (offset 0x3C)
    ("red", "Driftveil City", 0x3C, [
        (1, 343, 2), (0, 450, 2), (7, 529, 4), (8, 340, 4), (4, 324, 4),
        (5, 442, 4), (2, 162, 6), (11, 253, 6), (6, 402, 6), (3, 530, 6),
        (9, 67, 8), (10, 441, 8), (13, 7, 10), (12, 9, 10), (14, 8, 10),
    ]),
    # Lentimas Town — Blue Shards (offset 0x40)
    ("blue", "Lentimas Town", 0x40, [
        (7, 387, 2), (6, 334, 2), (5, 393, 4), (0, 277, 4), (1, 335, 6),
        (15, 304, 6), (9, 527, 6), (10, 196, 6), (16, 231, 6), (11, 401, 8),
        (2, 414, 8), (13, 428, 8), (3, 492, 8), (8, 276, 10), (4, 356, 10),
        (14, 406, 10), (12, 399, 10),
    ]),
    # Humilau City — Yellow Shards (offset 0x44)
    ("yellow", "Humilau City", 0x44, [
        (0, 20, 2), (1, 173, 2), (6, 215, 4), (2, 282, 4), (3, 235, 6),
        (12, 355, 6), (8, 143, 8), (5, 272, 8), (4, 257, 10), (10, 202, 10),
        (11, 409, 10), (9, 220, 10), (7, 366, 10),
    ]),
    # Nacrene City — Green Shards (offset 0x48)
    ("green", "Nacrene City", 0x48, [
        (1, 388, 6), (0, 380, 6), (4, 270, 8), (3, 495, 8), (6, 478, 8),
        (7, 472, 8), (2, 180, 8), (10, 278, 10), (5, 271, 10), (12, 446, 10),
        (9, 200, 10), (8, 283, 12), (13, 214, 12), (14, 285, 12), (11, 289, 12),
    ]),
]

# 7 Special Tutor bitmasks at offset 0x38 + 2 scripted tutors
SPECIAL_TUTORS = [
    (0, 520, "PWT Move Tutor", "Grass Starter Pledge (high friendship)"),
    (1, 519, "PWT Move Tutor", "Fire Starter Pledge (high friendship)"),
    (2, 518, "PWT Move Tutor", "Water Starter Pledge (high friendship)"),
    (3, 338, "PWT Move Tutor", "Fully-evolved Grass Starter (high friendship)"),
    (4, 307, "PWT Move Tutor", "Fully-evolved Fire Starter (high friendship)"),
    (5, 308, "PWT Move Tutor", "Fully-evolved Water Starter (high friendship)"),
    (6, 434, "Opelucid City (Drayden's House)", "Dragon-types (high friendship)"),
    (None, 547, "Castelia City (Café Sonata)", "Meloetta — unlocks Pirouette Form"),
    (None, 548, "Pledge Grove (Floccesy Town)", "Keldeo — unlocks Resolute Form"),
]

SHARD_SOURCES = [
    {"shard": "All Shards", "method": "Wii Cheat Menu (v1.0.10+ · Shards ×999)", "detail": "Interact with the Wii in your room in Aspertia City after obtaining your first Pokémon and select Shards for up to 999 Red, Blue, Yellow, and Green Shards anytime."},
    {"shard": "All Shards", "method": "Cave Dust Clouds", "detail": "Relic Passage, Chargestone Cave, Mistralton Cave, Clay Tunnel, Twist Mountain, Reversal Mountain, Seaside Cave, Victory Road (high spawn rate in every swirling dust cloud)."},
    {"shard": "All Shards", "method": "Pokémon World Tournament (PWT)", "detail": "Earn BP or lose early rounds in PWT tournaments for guaranteed Shard consolation prizes; Driftveil Market stalls also rotate Shards."},
    {"shard": "All Shards", "method": "Hidden Grottos & Funfest / Join Avenue", "detail": "All 20 Unova Hidden Grottos frequently drop hidden Shards; Antique Shop in Join Avenue sells Hard/Dusty/Rough Stones that appraise into Shards."},
    {"shard": "All Shards", "method": "Vol. II Specialty Marts & Overworld Pickups", "detail": "Check Driftveil, Lentimas, Humilau, and Nacrene exploration spots and Dowsing Machine tiles for free Shard stashes."},
]

REFERENCE_NOTES = {
    "schema": 1,
    "keyItems": [
        {"name": "Super Rod", "category": "Key Item", "req": "After Unova League", "where": "Nuvema Town: speak to Cedric Juniper, Prof. Juniper's father, in her laboratory."},
        {"name": "Oval Charm", "category": "Key Item", "req": "297 Unova Regional Dex Caught", "where": "Nuvema Town: received from Prof. Juniper in her lab (excludes Victini, Keldeo, Meloetta, and Genesect)."},
        {"name": "Shiny Charm", "category": "Key Item", "req": "636 National Dex Caught", "where": "Nuvema Town: received from Prof. Juniper in her lab (excludes Mew, Celebi, Jirachi, Deoxys, Phione, Manaphy, Darkrai, Shaymin, Arceus, Victini, Keldeo, Meloetta, and Genesect)."},
        {"name": "Amulet Coin", "category": "Held Item", "req": "2 Locations", "where": "Castelia City: old man on the ground floor of the left building on the street leading to Route 4. Also Goldenrod City: Department Store basement warehouse (via Underground room where the Radio Tower Director is held)."},
        {"name": "Scroll of Darkness", "category": "Evolution Item", "req": "Max-Friendship Kubfu in Party", "where": "Floccesy Town: speak to Alder in his house with max-friendship Kubfu in your party to choose the Scroll of Darkness (evolves Kubfu into Urshifu Single Strike, Fighting/Dark)."},
        {"name": "Scroll of Waters", "category": "Evolution Item", "req": "Max-Friendship Kubfu in Party", "where": "Floccesy Town: speak to Alder in his house with max-friendship Kubfu in your party to choose the Scroll of Waters (evolves Kubfu into Urshifu Rapid Strike, Fighting/Water)."},
        {"name": "Iono (v1.1.0 Cameo Boss) & TM184", "category": "v1.1.0 Boss & TM", "req": "Flag 12468", "where": "Defeating Paldea Gym Leader Iono unlocks flag 12468 and awards TM184 (auto-tracked on save import)."},
    ],
    "mechanicsNotes": [
        {"title": "Egg Move Relearner (Wii Cheat · v1.1.0)", "detail": "Interact with the Wii in your Aspertia City bedroom and toggle Egg Move Relearner ON so the Move Relearner offers all Egg Moves of a Pokémon and its earlier stages without breeding (toggle again to disable)."},
        {"title": "Shards ×999 (Wii Cheat · v1.0.10+)", "detail": "Interact with the Wii in your Aspertia City bedroom after receiving your starter to add up to 999 of each Shard color (Red, Blue, Yellow, Green) for Move Tutors."},
        {"title": "New-Generation Breeding Rule (v1.0.10+)", "detail": "Since BB2 v1.0.10, eggs bred from Gen 6–9 Pokémon hatch properly into their first evolutionary stage (including regional forms when holding an Everstone)."},
        {"title": "Icirrus Shadow Triad 3-Fight Validation", "detail": "All 3 seasonal Shadow Triad battles in Icirrus City are tracked via consecutive save Game Records, or marked 3/3 on a fresh save once you collect the PP Up behind the trio (flag 0x052B)."},
        {"title": "Unova Elite Four Rematch & Hall of Fame", "detail": "Unova and Johto share the Hall of Fame counter (0x74000/0x75800). The Profile auto-distinguishes Unova Rematches from Johto clears using HoF count, the 4 Unova E4 room flags (0x967–0x96A), and Lance's flag (0x352B)."},
    ],
}

NATURES = [
    "Hardy", "Lonely", "Brave", "Adamant", "Naughty",
    "Bold", "Docile", "Relaxed", "Impish", "Lax",
    "Timid", "Hasty", "Serious", "Jolly", "Naive",
    "Modest", "Mild", "Quiet", "Bashful", "Rash",
    "Calm", "Gentle", "Sassy", "Careful", "Quirky",
]

# Unova & Johto interactive Town Map definitions.
# Unova coordinates are the in-game marker pixel (x/256, y/168) as a percent.
# Coordinates are percent-of-map × viewBox (1000 × 656 = 256:168 in-game town map ratio).
# Unova positions track the real ROM town-map geography (same pin system as UNOVA_MAP_PINS).
def _map_xy(xpct: float, ypct: float) -> dict[str, int]:
    return {"x": int(round(xpct * 10.0)), "y": int(round(ypct * 6.56))}


def _node(
    id_: str,
    name: str,
    xpct: float,
    ypct: float,
    type_: str,
    zids: list[int],
    match: list[str],
    *,
    guide_anchor: str = "",
) -> dict:
    node = {"id": id_, "name": name, **_map_xy(xpct, ypct), "type": type_, "zids": zids, "match": match}
    if guide_anchor:
        node["guide_anchor"] = guide_anchor
    return node


UNOVA_NODES = [
    _node("aspertia", "Aspertia City", 5.47, 91.07, "city", [427, 489], ["Aspertia City"]),
    _node("r19", "Route 19", 5.47, 83.33, "route", [437], ["Route 19"]),
    _node("floccesy", "Floccesy Town", 12.89, 75.6, "city", [439], ["Floccesy Town", "Pledge Grove"]),
    _node("r20", "Route 20", 19.92, 75.6, "route", [446], ["Route 20"]),
    _node("floccesy-ranch", "Floccesy Ranch", 16.02, 70.24, "dungeon", [445], ["Floccesy Ranch"]),
    _node("virbank", "Virbank City", 26.95, 75.6, "city", [448, 502], ["Virbank City"]),
    _node("virbank-complex", "Virbank Complex", 28.91, 86.31, "dungeon", [456, 457], ["Virbank Complex"]),
    _node("castelia", "Castelia City", 51.56, 77.38, "city", [500, 29], ["Castelia City", "Castelia Park", "Castelia Gym", "Battle Company"]),
    _node("castelia-sewers", "Castelia Sewers", 45.7, 72.62, "dungeon", [495], ["Castelia Sewers", "Relic Passage"]),
    _node("r4", "Route 4", 51.56, 69.64, "route", [32601, 326], ["Route 4"]),
    _node("desert-resort", "Desert Resort & Relic Castle", 44.92, 61.9, "dungeon", [157], ["Desert Resort", "Relic Castle"]),
    _node("join-avenue", "Join Avenue", 51.56, 61.9, "landmark", [490], ["Join Avenue"]),
    _node("nimbasa", "Nimbasa City", 51.56, 54.17, "city", [62, 64, 66, 77, 63], ["Nimbasa City", "Anville Town"]),
    _node("r16", "Route 16 & Lostlorn Forest", 57.03, 50.0, "route", [383, 385], ["Route 16", "Lostlorn Forest"]),
    _node("r5", "Route 5", 34.38, 54.17, "route", [329], ["Route 5"]),
    _node("driftveil-bridge", "Driftveil Drawbridge", 40.62, 53.57, "route", [253], ["Driftveil Drawbridge"]),
    _node("driftveil", "Driftveil City & PWT", 28.91, 54.17, "city", [96, 191, 97], ["Driftveil City", "World Tournament", "Clay Tunnel"]),
    _node("r6", "Route 6 & Mistralton Cave", 25.0, 42.26, "route", [331], ["Route 6", "Mistralton Cave"]),
    _node("chargestone", "Chargestone Cave", 16.41, 47.62, "dungeon", [195], ["Chargestone Cave"]),
    _node("mistralton", "Mistralton City", 15.62, 39.88, "city", [107, 108], ["Mistralton City"]),
    _node("r7", "Route 7 & Celestial Tower", 21.09, 29.76, "route", [337], ["Route 7", "Celestial Tower"]),
    _node("twist-mountain", "Twist Mountain", 28.12, 32.14, "dungeon", [199], ["Twist Mountain"]),
    _node("icirrus", "Icirrus City & Dragonspiral", 28.91, 25.6, "city", [113], ["Icirrus City", "Dragonspiral Tower"]),
    _node("r8", "Route 8 & Moor of Icirrus", 34.38, 21.43, "route", [345, 346], ["Route 8", "Moor of Icirrus"]),
    # No Tubeline Bridge route card — Opelucid is the east end of the crossing.
    _node(
        "tubeline",
        "Tubeline Bridge",
        40.62,
        25.0,
        "route",
        [],
        ["Tubeline Bridge"],
        guide_anchor="zone-120",
    ),
    _node("r9", "Route 9", 46.88, 25.6, "route", [348, 350], ["Route 9"]),
    _node("opelucid", "Opelucid City", 51.56, 25.6, "city", [120, 121], ["Opelucid City"]),
    _node("r11", "Route 11", 57.03, 25.6, "route", [365], ["Route 11"]),
    _node("village-bridge", "Village Bridge", 62.5, 25.0, "route", [255], ["Village Bridge"]),
    _node("r12", "Route 12", 68.75, 25.6, "route", [368], ["Route 12"]),
    _node("lacunosa", "Lacunosa Town", 74.22, 25.6, "city", [406], ["Lacunosa Town"]),
    _node("r13", "Route 13 & Giant Chasm", 80.86, 32.74, "dungeon", [370, 231], ["Route 13", "Giant Chasm"]),
    _node("lentimas", "Lentimas Town & Strange House", 73.05, 39.88, "city", [458, 462], ["Lentimas Town", "Strange House"]),
    _node("reversal-mtn", "Reversal Mountain", 80.47, 39.88, "dungeon", [461], ["Reversal Mountain"]),
    _node("undella", "Undella Town & Bay", 87.5, 39.88, "city", [412, 240], ["Undella Town", "Undella Bay", "Abyssal Ruins"]),
    _node("r14", "Route 14 & Abundant Shrine", 76.95, 45.83, "route", [374, 376], ["Route 14", "Abundant Shrine"]),
    # Black City / Tower maps are not in MAPS_META; Benga’s dossier covers the climb.
    _node(
        "black-city",
        "Black City / White Forest",
        74.22,
        54.17,
        "city",
        [],
        ["Black City", "White Forest", "Black Tower", "White Treehollow"],
        guide_anchor="sd-tr-201",
    ),
    _node("r15", "Route 15 & Marvelous Bridge", 64.45, 54.17, "route", [378, 263], ["Route 15", "Marvelous Bridge"]),
    _node("r21", "Route 21 & Seaside Cave", 91.8, 31.55, "dungeon", [463, 515], ["Route 21", "Seaside Cave"]),
    _node("humilau", "Humilau City", 91.8, 21.43, "city", [465, 473], ["Humilau City"]),
    _node("r22", "Route 22", 81.25, 21.43, "route", [474], ["Route 22"]),
    _node("r23", "Route 23", 76.56, 15.48, "route", [475], ["Route 23"]),
    _node("victory-road", "Victory Road & Pokémon League", 66.41, 8.93, "landmark", [573, 137], ["Victory Road", "Pokémon League"]),
    _node("striaton", "Striaton / Nacrene / Nuvema (East Unova)", 89.06, 70.24, "city", [6, 16, 389, 397], ["Striaton City", "Nacrene City", "Nuvema Town", "Accumula", "Pinwheel Forest", "Dreamyard", "Route 1", "Route 2", "Route 3", "Route 17", "Route 18", "P2 Laboratory"]),
]

# Which in-game Town Map marker each Unova node sits on (sizes the selection cursor).
UNOVA_MARKS = {
    "aspertia": "city",
    "r19": "route",
    "floccesy": "city",
    "r20": "route",
    "floccesy-ranch": "square",
    "virbank": "city",
    "virbank-complex": "square",
    "castelia": "city",
    "castelia-sewers": "route",
    "r4": "route",
    "desert-resort": "square",
    "join-avenue": "small",
    "nimbasa": "city",
    "r16": "square",
    "r5": "route",
    "driftveil-bridge": "route",
    "driftveil": "city",
    "r6": "square",
    "chargestone": "square",
    "mistralton": "city",
    "r7": "square",
    "twist-mountain": "square",
    "icirrus": "city",
    "r8": "square",
    "tubeline": "route",
    "r9": "route",
    "opelucid": "city",
    "r11": "route",
    "village-bridge": "route",
    "r12": "route",
    "lacunosa": "city",
    "r13": "route",
    "lentimas": "city",
    "reversal-mtn": "square",
    "undella": "city",
    "r14": "square",
    "black-city": "city",
    "r15": "route",
    "r21": "square",
    "humilau": "city",
    "r22": "square",
    "r23": "route",
    "victory-road": "city",
    "striaton": "city",
}

# Edges rebuilt from MAPS_META warp pins (tz/th) + gate 1-hops. Manual only where the guide
# has no rendered zone (Tubeline Bridge, Black City / White Forest) or an unresolved gate tz
# (Humilau → Route 22). See derive_world_map_edges() for the regenerator.
UNOVA_EDGES = [
    ("aspertia", "r19"),
    ("r19", "floccesy"),
    ("floccesy", "r20"),
    ("floccesy-ranch", "r20"),  # Ranch sits on Route 20 West, not a direct town door
    ("r20", "virbank"),
    ("virbank", "virbank-complex"),
    ("virbank", "castelia"),  # Ferry after Roxie
    ("castelia", "castelia-sewers"),
    ("castelia", "r4"),
    ("castelia", "striaton"),  # Skyarrow Bridge / Pinwheel Forest
    ("castelia-sewers", "desert-resort"),  # Relic Passage → Relic Castle
    ("castelia-sewers", "driftveil"),  # Relic Passage → Driftveil / PWT
    ("r4", "desert-resort"),
    ("r4", "join-avenue"),
    ("join-avenue", "nimbasa"),
    ("nimbasa", "r5"),
    ("nimbasa", "r16"),
    ("r5", "driftveil-bridge"),
    ("driftveil-bridge", "driftveil"),
    ("driftveil", "r6"),
    ("driftveil", "twist-mountain"),  # Clay Tunnel
    ("r6", "chargestone"),
    ("chargestone", "mistralton"),
    ("mistralton", "r7"),
    ("mistralton", "lentimas"),  # Mistralton Airport charter
    ("r7", "twist-mountain"),
    ("twist-mountain", "icirrus"),
    ("icirrus", "r8"),
    ("r8", "tubeline"),  # Bridge Gate (Tubeline not in MAPS_META)
    ("tubeline", "r9"),
    ("r9", "opelucid"),
    ("opelucid", "r11"),
    ("opelucid", "victory-road"),  # Route 10
    ("r11", "village-bridge"),
    ("village-bridge", "r12"),
    ("r12", "lacunosa"),
    ("lacunosa", "r13"),
    ("r13", "undella"),
    ("r13", "r22"),  # Giant Chasm cave mouths
    ("r13", "r23"),
    ("lentimas", "reversal-mtn"),
    ("reversal-mtn", "undella"),
    ("undella", "r14"),
    ("undella", "r21"),
    ("r14", "black-city"),  # Black Gate (Black City maps not in MAPS_META)
    ("black-city", "r15"),
    ("r15", "r16"),
    ("r21", "humilau"),
    ("humilau", "r22"),  # Humilau Bridge Gate (tz missing in MAPS_META)
    ("r23", "victory-road"),
]

JOHTO_NODES = [
    # Johto has no Black 2 town map; final pins come from build_johto_town_map.JOHTO_PINS (HG/SS Pokégear map).
    _node("new-bark", "New Bark Town", 88, 62, "city", [1028], ["New Bark"]),
    _node("j-r29", "Route 29", 78, 62, "route", [1027], ["Route 29"]),
    _node("cherrygrove", "Cherrygrove City", 68, 64, "city", [1031], ["Cherrygrove"]),
    _node("j-r30", "Route 30", 0, 0, "route", [1032, 103202], ["Route 30"]),
    _node("j-r31", "Route 31", 60, 42, "route", [1033], ["Route 31"]),
    _node("violet", "Violet City", 0, 0, "city", [1034], ["Violet City"]),
    _node("ruins-alph", "Ruins of Alph", 48, 50, "dungeon", [1049], ["Ruins of Alph"]),
    _node("j-r32", "Route 32", 0, 0, "route", [1036, 103602], ["Route 32"]),
    _node("j-r33", "Route 33", 46, 72, "route", [1037], ["Route 33"]),
    _node("azalea", "Azalea Town", 0, 0, "city", [1038], ["Azalea"]),
    _node("ilex", "Ilex Forest", 0, 0, "dungeon", [1120], ["Ilex Forest"]),
    _node("goldenrod", "Goldenrod City", 30, 54, "city", [1040], ["Goldenrod"]),
    _node("j-r35", "Route 35", 0, 0, "route", [1041], ["Route 35"]),
    _node("j-r36", "Route 36 & Route 37", 40, 36, "route", [1042, 1043], ["Route 36", "Route 37"]),
    _node("ecruteak", "Ecruteak City", 0, 0, "city", [1044], ["Ecruteak City"]),
    _node("j-r38", "Route 38 & Route 39", 28, 26, "route", [1045, 1046], ["Route 38", "Route 39"]),
    _node("olivine", "Olivine City", 0, 0, "city", [1024], ["Olivine City"]),
    _node("j-r40", "Route 40 & Route 41", 0, 0, "route", [1061, 1080], ["Route 40", "Route 41"]),
    _node("cianwood", "Cianwood City & Route 47 & Route 48", 8, 58, "city", [1079, 1246, 1228], ["Cianwood", "Route 47", "Route 48"]),
    _node("j-r42", "Route 42", 0, 0, "route", [1050, 105002], ["Route 42"]),
    _node("mahogany", "Mahogany Town", 64, 26, "city", [1051], ["Mahogany"]),
    _node("j-r43", "Route 43", 0, 0, "route", [1052], ["Route 43"]),
    _node("safari-gate", "Safari Zone Gate", 0, 0, "landmark", [1229], ["Safari Zone"]),
    _node("lake-rage", "Lake of Rage", 64, 14, "landmark", [1053], ["Lake of Rage"]),
    _node("j-r44", "Route 44 & Ice Path", 74, 26, "dungeon", [1054, 1238, 1239], ["Route 44", "Ice Path"]),
    _node("blackthorn", "Blackthorn City", 0, 0, "city", [1055], ["Blackthorn City"]),
    _node("j-r45", "Route 45 & Route 46", 82, 44, "route", [1168, 116802, 1048], ["Route 45", "Route 46"]),
    _node("j-r27", "Route 27", 0, 0, "route", [1178, 117802], ["Route 27"]),
    _node("indigo", "Indigo Plateau", 0, 0, "landmark", [1180], ["Indigo Plateau"]),
    _node("mt-silver", "Mt. Silver", 0, 0, "dungeon", [617, 622, 623, 624, 625, 621, 620, 619, 618], ["Mt. Silver", "Mount Silver"]),
    _node("j-r34", "Route 34", 0, 0, "route", [1039, 103902], ["Route 34"]),
    _node("j-r26", "Route 26", 0, 0, "route", [1179, 117902], ["Route 26"]),
    _node("j-r28", "Route 28", 0, 0, "route", [1234], ["Route 28"]),
    _node("j-victory-road", "Johto Victory Road", 0, 0, "dungeon", [1219, 1220, 1221], ["Johto Victory Road"]),
    _node("national-park", "National Park", 0, 0, "landmark", [1129], ["National Park"]),
    _node("sprout-tower", "Sprout Tower", 0, 0, "dungeon", [1107, 1108, 1109], ["Sprout Tower"]),
    _node("slowpoke-well", "Slowpoke Well", 0, 0, "dungeon", [1123], ["Slowpoke Well"]),
    _node("lighthouse", "Olivine Lighthouse", 0, 0, "dungeon", [1062], ["Olivine Lighthouse"]),
    _node("burned-tower", "Burned Tower", 0, 0, "dungeon", [1092, 1093], ["Burned Tower"]),
    _node("bell-tower", "Bell Tower", 0, 0, "dungeon", [1207, 1208], ["Bell Tower", "Tin Tower"]),
    _node("dragons-den", "Dragon's Den", 0, 0, "dungeon", [1182], ["Dragon's Den", "Dragon’s Den"]),
    _node("dark-cave", "Dark Cave (South)", 0, 0, "dungeon", [1225], ["Dark Cave (South)"]),
    _node("dark-cave-north", "Dark Cave (North)", 0, 0, "dungeon", [], ["Dark Cave (North)"]),
    _node("union-cave", "Union Cave", 0, 0, "dungeon", [1113, 1114, 1115], ["Union Cave"]),
    _node("whirl-islands", "Whirl Islands", 0, 0, "dungeon", [1250], ["Whirl Islands"]),
    _node("mt-mortar", "Mt. Mortar", 0, 0, "dungeon", [1222], ["Mt. Mortar", "Mount Mortar"]),
    _node("tohjo-falls", "Tohjo Falls", 0, 0, "dungeon", [1218], ["Tohjo Falls"]),
]

JOHTO_EDGES = [
    ("new-bark", "j-r29"),
    ("j-r29", "cherrygrove"),
    ("cherrygrove", "j-r30"),
    ("j-r30", "j-r31"),
    ("j-r31", "violet"),
    ("violet", "j-r32"),
    ("j-r32", "j-r33"),
    ("j-r32", "ruins-alph"),  # Ruins sit off Route 32 / Union Cave, not Violet
    ("j-r33", "azalea"),
    ("azalea", "ilex"),
    ("ilex", "j-r34"), ("j-r34", "goldenrod"),
    ("goldenrod", "j-r35"),
    ("j-r35", "j-r36"),
    ("j-r36", "violet"),
    ("j-r36", "ecruteak"),
    ("j-r36", "ruins-alph"),
    ("ecruteak", "j-r38"),
    ("j-r38", "olivine"),
    ("olivine", "j-r40"),
    ("j-r40", "cianwood"),
    ("ecruteak", "j-r42"),
    ("j-r42", "mahogany"),
    ("mahogany", "j-r43"), ("j-r43", "lake-rage"), ("cianwood", "safari-gate"),
    ("mahogany", "j-r44"),
    ("j-r44", "blackthorn"),
    ("blackthorn", "j-r45"),
    ("j-r45", "j-r29"),
    ("j-r31", "dark-cave"), ("j-r45", "dark-cave"), ("j-r45", "dark-cave-north"),
    ("violet", "sprout-tower"), ("azalea", "slowpoke-well"), ("olivine", "lighthouse"),
    ("ecruteak", "burned-tower"), ("ecruteak", "bell-tower"), ("blackthorn", "dragons-den"),
    ("j-r32", "union-cave"), ("union-cave", "j-r33"), ("j-r35", "national-park"),
    ("j-r40", "whirl-islands"), ("j-r42", "mt-mortar"),
    ("new-bark", "j-r27"), ("j-r27", "tohjo-falls"), ("j-r27", "j-r26"),
    ("j-r26", "j-victory-road"), ("j-victory-road", "indigo"),
    ("j-r26", "j-r28"), ("j-r28", "mt-silver"),
]

# Evolution items lookup (normalized key -> display name & source summary)
EVO_ITEM_HINTS = {
    "firestone": ("Fire Stone", "Castelia Pier / Driftveil / Specialty Marts / Dust Clouds"),
    "waterstone": ("Water Stone", "Castelia Pier / Driftveil / Specialty Marts / Dust Clouds"),
    "thunderstone": ("Thunder Stone", "Nimbasa / Chargestone Cave / Specialty Marts / Dust Clouds"),
    "leafstone": ("Leaf Stone", "Castelia Pier / Lostlorn Forest / Specialty Marts / Dust Clouds"),
    "moonstone": ("Moon Stone", "Pinwheel Forest / Dust Clouds / Specialty Marts"),
    "sunstone": ("Sun Stone", "Nimbasa / Relic Castle / Dust Clouds / Specialty Marts"),
    "shinystone": ("Shiny Stone", "Route 6 / Dust Clouds / Specialty Marts"),
    "duskstone": ("Dusk Stone", "Strange House / Dust Clouds / Specialty Marts"),
    "dawnstone": ("Dawn Stone", "White Forest / Lentimas / Dust Clouds / Specialty Marts"),
    "icestone": ("Ice Stone", "Twist Mountain / Giant Chasm / Specialty Marts"),
    "ovalstone": ("Oval Stone", "Floccesy Ranch / Specialty Marts"),
    "kingsrock": ("King's Rock", "Route 13 / Wild Poliwhirl & Slowpoke / Specialty Marts"),
    "metalcoat": ("Metal Coat", "Chargestone Cave / Wild Magnemite & Bronzor / Specialty Marts"),
    "dragonscale": ("Dragon Scale", "Route 18 / Wild Horsea & Dratini / Specialty Marts"),
    "upgrade": ("Up-Grade", "P2 Laboratory / Specialty Marts"),
    "dubiousdisc": ("Dubious Disc", "P2 Laboratory / Plasma Frigate / Specialty Marts"),
    "protector": ("Protector", "Route 11 / Reversal Mountain / Specialty Marts"),
    "electirizer": ("Electirizer", "Plasma Frigate / Wild Elekid / Specialty Marts"),
    "magmarizer": ("Magmarizer", "Reversal Mountain / Wild Magby / Specialty Marts"),
    "reapercloth": ("Reaper Cloth", "Strange House / Celestial Tower / Specialty Marts"),
    "prismscale": ("Prism Scale", "Route 13 / Undella Bay / Specialty Marts"),
    "deepseatooth": ("Deep Sea Tooth", "Undella Bay / Abyssal Ruins / Specialty Marts"),
    "deepseascale": ("Deep Sea Scale", "Undella Bay / Abyssal Ruins / Specialty Marts"),
    "razorclaw": ("Razor Claw", "Victory Road / Wild Sneasel / Specialty Marts"),
    "razorfang": ("Razor Fang", "Route 11 / Victory Road / Specialty Marts"),
    "sachet": ("Sachet", "Castelia / Nimbasa Specialty Marts"),
    "whippeddream": ("Whipped Dream", "Castelia / Nimbasa Specialty Marts"),
    "tartapple": ("Tart Apple", "Floccesy / Driftveil Specialty Marts"),
    "sweetapple": ("Sweet Apple", "Floccesy / Driftveil Specialty Marts"),
    "syrupyapple": ("Syrupy Apple", "Lentimas / Specialty Marts"),
    "crackedpot": ("Cracked Pot", "Strange House / Specialty Marts"),
    "chippedpot": ("Chipped Pot", "Strange House / Specialty Marts"),
    "unremarkableteacup": ("Unremarkable Teacup", "Abundant Shrine / Specialty Marts"),
    "masterpieceteacup": ("Masterpiece Teacup", "Abundant Shrine / Specialty Marts"),
    "galaricacuff": ("Galarica Cuff", "Driftveil Market / Goldenrod Dept. 5F"),
    "galaricawreath": ("Galarica Wreath", "Driftveil Market / Goldenrod Dept. 5F"),
    "blackaugurite": ("Black Augurite", "Twist Mountain / Dust Clouds / Driftveil Market"),
    "peatblock": ("Peat Block", "Humilau City Mart / Moor of Icirrus / Driftveil Market"),
    "auspiciousarmor": ("Auspicious Armor", "Humilau City Mart / Driftveil Market"),
    "maliciousarmor": ("Malicious Armor", "Humilau City Mart / Driftveil Market"),
    "metalalloy": ("Metal Alloy", "Driftveil Market / Goldenrod Dept. 5F"),
    "linkingcord": ("Linking Cord", "Trade-evolution item · Specialty Marts (all trade evos also work via Linking Cord!)"),
    "scrollofdarkness": ("Scroll of Darkness", "Postgame / Tower of Darkness reward / Specialty Marts"),
    "scrollofwaters": ("Scroll of Waters", "Postgame / Tower of Waters reward / Specialty Marts"),
    "strawberrysweet": ("Strawberry Sweet", "Castelia / Nimbasa Specialty Marts"),
    "leaderscrest": ("Leader's Crest", "Wild Bisharp / Specialty Marts"),
}


def load_latest_json(pattern: str) -> dict | list:
    matches = sorted(glob.glob(str(REPO / pattern)))
    if not matches:
        raise FileNotFoundError(f"No file matching {pattern}")
    with open(matches[-1], encoding="utf-8") as f:
        return json.load(f)


def build_tutors_json(rom: ndspy.rom.NintendoDSRom, lut: BB2Lookup, dex: list[dict], moves_db: dict) -> dict:
    n016 = ndspy.narc.NARC(rom.files[rom.filenames.idOf("a/0/1/6")])
    dex_by_personal_index = {int(d["i"]): d for d in dex}
    # Map rom_species -> list of non-mega personal_index for scripted tutors (Meloetta 648, Keldeo 647)
    by_dexnum: dict[int, list[int]] = defaultdict(list)
    for d in dex:
        if not d.get("m"):
            by_dexnum[int(d["d"])].append(int(d["i"]))

    tutors_list: list[dict] = []
    by_mon: dict[str, list[int]] = defaultdict(list)

    # 1. 60 Shard Tutors from a/0/1/6
    for color, location, offset, entries in SHARD_TUTORS:
        for bit_idx, move_id, cost in entries:
            compat: list[int] = []
            for personal_index in sorted(dex_by_personal_index.keys()):
                if personal_index >= len(n016.files):
                    continue
                raw = bytes(n016.files[personal_index])
                if len(raw) < offset + 4:
                    continue
                mask = struct.unpack_from("<I", raw, offset)[0]
                if mask & (1 << bit_idx):
                    compat.append(personal_index)
                    by_mon[str(personal_index)].append(move_id)
            mv = moves_db.get(str(move_id))
            mname = mv[0] if mv else (lut.move_names[move_id] if move_id < len(lut.move_names) else f"Move #{move_id}")
            tutors_list.append({
                "id": move_id,
                "name": mname,
                "type": mv[1] if mv else 0,
                "cat": mv[2] if mv else 0,
                "bp": mv[3] if mv else 0,
                "acc": mv[4] if mv else 0,
                "pp": mv[5] if mv else 0,
                "color": color,
                "location": location,
                "cost": cost,
                "compat": compat,
            })

    # 2. 9 Special Tutors
    for bit_idx, move_id, location, note in SPECIAL_TUTORS:
        compat = []
        if bit_idx is not None:
            for personal_index in sorted(dex_by_personal_index.keys()):
                if personal_index >= len(n016.files):
                    continue
                raw = bytes(n016.files[personal_index])
                if len(raw) < 0x3C:
                    continue
                mask = struct.unpack_from("<I", raw, 0x38)[0]
                if mask & (1 << bit_idx):
                    compat.append(personal_index)
                    by_mon[str(personal_index)].append(move_id)
        elif move_id == 547:  # Relic Song -> Meloetta
            compat = sorted(by_dexnum.get(648, []))
            for personal_index in compat:
                by_mon[str(personal_index)].append(move_id)
        elif move_id == 548:  # Secret Sword -> Keldeo
            compat = sorted(by_dexnum.get(647, []))
            for personal_index in compat:
                by_mon[str(personal_index)].append(move_id)
        mv = moves_db.get(str(move_id))
        mname = mv[0] if mv else (lut.move_names[move_id] if move_id < len(lut.move_names) else f"Move #{move_id}")
        tutors_list.append({
            "id": move_id,
            "name": mname,
            "type": mv[1] if mv else 0,
            "cat": mv[2] if mv else 0,
            "bp": mv[3] if mv else 0,
            "acc": mv[4] if mv else 0,
            "pp": mv[5] if mv else 0,
            "color": "special",
            "location": location,
            "cost": 0,
            "note": note,
            "compat": compat,
        })

    # Deduplicate per-mon lists
    by_mon_clean = {k: list(dict.fromkeys(v)) for k, v in by_mon.items()}
    return {
        "schema": 1,
        "count": len(tutors_list),
        "speciesCount": len(dex),
        "tutors": tutors_list,
        "byMon": by_mon_clean,
        "shardSources": SHARD_SOURCES,
    }


def decode_facility_mon_16(raw: bytes, lut: BB2Lookup, species_ids: SpeciesIds, personal_index_by_national_form: dict[tuple[int, int], int]) -> dict | None:
    if len(raw) < 16:
        return None
    sp_raw, m1, m2, m3, m4, ev_flags, nat_id, item_id, form_byte = struct.unpack_from("<HHHHHBBHB", raw, 0)
    if sp_raw <= 0:
        return None
    sp = species_ids.to_national_dex(sp_raw)
    fm = form_byte & 0x1F
    personal_index = personal_index_by_national_form.get((sp, fm), personal_index_by_national_form.get((sp, 0), sp))
    evs = [0, 0, 0, 0, 0, 0]
    bits = [i for i in range(6) if ev_flags & (1 << i)]
    if bits:
        per = 252 if len(bits) <= 2 else (170 if len(bits) == 3 else 128)
        for bi in bits:
            evs[bi] = per
    item_nm = lut.item_names[item_id] if 0 < item_id < len(lut.item_names) else ""
    if item_nm in ("-----", "???", "-"):
        item_nm = ""
    return {
        "i": personal_index,
        "sp": sp,
        "fm": fm,
        "lv": 50,
        "it": item_nm,
        "nat": NATURES[nat_id] if 0 <= nat_id < len(NATURES) else "Hardy",
        "ev": evs,
        "mvs": [m for m in (m1, m2, m3, m4) if m > 0],
    }


def decode_std_trainer_party(hdr: bytes, pty: bytes, lut: BB2Lookup, species_ids: SpeciesIds, personal_index_by_national_form: dict[tuple[int, int], int]) -> list[dict]:
    if len(hdr) < 4 or not pty:
        return []
    flags = hdr[0]
    count = hdr[3]
    has_moves = bool(flags & 1)
    has_item = bool(flags & 2)
    stride = 8 + (2 if has_item else 0) + (8 if has_moves else 0)
    mons = []
    for k in range(count):
        off = k * stride
        if off + stride > len(pty):
            break
        iv_raw = pty[off]
        lv = struct.unpack_from("<H", pty, off + 2)[0]
        sp_raw = struct.unpack_from("<H", pty, off + 4)[0]
        fm = struct.unpack_from("<H", pty, off + 6)[0] & 0x1F
        cur = off + 8
        item_id = 0
        if has_item:
            item_id = struct.unpack_from("<H", pty, cur)[0]
            cur += 2
        mvs = []
        if has_moves:
            mvs = [m for m in struct.unpack_from("<4H", pty, cur) if m > 0]
        sp = species_ids.to_national_dex(sp_raw)
        personal_index = personal_index_by_national_form.get((sp, fm), personal_index_by_national_form.get((sp, 0), sp))
        item_nm = lut.item_names[item_id] if 0 < item_id < len(lut.item_names) else ""
        if item_nm in ("-----", "???", "-"):
            item_nm = ""
        iv_est = min(31, round(iv_raw * 31 / 255))
        mons.append({
            "i": personal_index,
            "sp": sp,
            "fm": fm,
            "lv": lv,
            "it": item_nm,
            "nat": "Hardy",
            "iv": iv_est,
            "ev": [0, 0, 0, 0, 0, 0],
            "mvs": mvs,
        })
    return mons


def profile_table(rows):
    entries = (f'  "{key}": {json.dumps(value)}' for key, value in sorted(rows.items()))
    return "{\n" + ",\n".join(entries) + "\n}\n"


def breeding_forms(rom, pf_data):
    from tools.nds.build_patch import extract_autoloads

    # AL[4] tables used by bb2_breed_find_regional and bb2_breed_find_ext_baby.
    arm9 = ndspy.codeCompression.decompress(rom.arm9)
    base, data, *_ = next(x for x in extract_autoloads(arm9) if isinstance(x, list))[4]
    dex = SpeciesIds.load().to_national_dex

    rows = {}
    for i in range(50):
        parent, form, child, inherited = struct.unpack_from("<4H", data, 0x0220717C - base + 16 * i)
        rows[f"{dex(parent)}-{form}"] = [dex(child), inherited]
    for i in range(164):
        parent, child, check, fixed = struct.unpack_from("<4H", data, 0x02206C5C - base + 8 * i)
        rows[f"{dex(parent)}-*"] = [dex(child), fixed, dex(check) if check else 0]
    if len(rows) != 214 or rows.get("19-1") != [19, 1]:
        raise ValueError("Unexpected Boundless Day Care tables")
    return rows


def setup_masks():
    source = (REPO / "shared/battle_ai_strategy.h").read_text(encoding="utf-8")
    body = source.split("unsigned bai_setup_mask(unsigned move) {", 1)[1].split("default:", 1)[0]
    rows = {}
    for cases, mask in re.findall(r"((?:case\s+\d+:\s*)+)return\s+(\d+);", body):
        for move in re.findall(r"case\s+(\d+):", cases):
            rows[int(move)] = int(mask)
    if not rows or len(rows) != body.count("case "):
        raise ValueError("Unable to read the complete shared setup policy")
    return rows


def spread_moves(rom):
    moves = ndspy.narc.NARC(rom.getFileByName("a/0/2/1")).files
    return {i: raw[20] for i, raw in enumerate(moves) if len(raw) > 20 and raw[20] in (4, 5, 8)}


def unpinned_pickups(rom, pf_data):
    from tools.guide.guide_profile_suite import scan_pickups

    def archive(path):
        return ndspy.narc.NARC(rom.getFileByName(path))

    pickups, _ = scan_pickups(archive("a/0/1/2").files[0], archive("a/1/2/6"), archive("a/0/5/6"))
    linked = pf_data["sync"]["flagToTrk"]
    result = {}
    for zone, item, flag, hidden in pickups:
        if zone < 1024 or any(key.startswith("mp:") for key, _ in linked.get(str(flag), [])):
            continue
        name, _ = pf_data["itemsById"][str(item)]
        if name == "Pass Orb":
            continue
        if flag in result and result[flag][1] != item:
            raise ValueError(f"Conflicting pickup flag {flag}")
        result[flag] = [zone, item, int(hidden)]
    return result


def tower_candidates(rom, classes, species_ids, personal_index_by_national_form):
    from tools.workspace import resolve_upstream_dir

    rooms = resolve_upstream_dir("pokebw2") / "src/field/gimmick/gimmick_infinity_dungeon_rooms.c"
    source = rooms.read_text(encoding="utf-8")
    def table(name):
        return source.split(name + " = {", 1)[1].split("};", 1)[0]

    ranks = re.findall(r"\{ (\d+), (\d+), VERSION_(WHITE2|BLACK2), (\d+) \}", table("sTrainers[640]"))
    shares = {}
    for city in ("White2", "Black2"):
        rows = table(f"sTrainerClassShares{city}[INFINITY_DUNGEON_AREA_COUNT][30]")
        shares[city.upper()] = [list(map(int, re.findall(r"\d+", row))) for row in rows.splitlines() if "{" in row]
    if len(ranks) != 640 or any(len(rows) != 10 for rows in shares.values()):
        raise ValueError("Unexpected Infinity Dungeon trainer tables")

    def archive(path):
        return ndspy.narc.NARC(rom.getFileByName(path)).files

    names = decode_gen5_text(archive("a/0/0/2")[0x35])
    teams = archive("a/2/6/1")
    trainers = archive("a/2/6/2")
    result = []
    for tid, (low, high, city, group) in enumerate(ranks):
        areas = sum(1 << i for i in range(int(low), int(high) + 1) if shares[city][i][int(group)])
        if not areas:
            continue
        # Only the trainer archive has a leading dummy record.
        raw = trainers[tid + 1]
        cls, count = struct.unpack_from("<HH", raw)
        pool = set()
        for slot in struct.unpack_from(f"<{count}H", raw, 4):
            species = struct.unpack_from("<H", teams[slot])[0]
            dex = species_ids.to_national_dex(species)
            form = teams[slot][14] & 31
            pool.add(personal_index_by_national_form.get((dex, form)) or personal_index_by_national_form[dex, 0])
        result.append([tid, int(city == "WHITE2"), areas, f"{classes[cls]} {names[tid]}", sorted(pool)])
    return result


def build_facilities_json(rom: ndspy.rom.NintendoDSRom, lut: BB2Lookup, dex: list[dict], pf_data: dict) -> dict:
    species_ids = SpeciesIds.load()
    personal_index_by_national_form: dict[tuple[int, int], int] = {}
    for d in dex:
        personal_index_by_national_form[(int(d["d"]), int(d.get("f", 0)))] = int(d["i"])

    n002 = ndspy.narc.NARC(rom.files[rom.filenames.idOf("a/0/0/2")])
    tr_names = decode_gen5_text(n002.files[382])
    tr_classes = decode_gen5_text(n002.files[383])
    n091 = ndspy.narc.NARC(rom.files[rom.filenames.idOf("a/0/9/1")])
    n092 = ndspy.narc.NARC(rom.files[rom.filenames.idOf("a/0/9/2")])
    np_sub = ndspy.narc.NARC(rom.files[rom.filenames.idOf("a/2/1/1")])
    nt_sub = ndspy.narc.NARC(rom.files[rom.filenames.idOf("a/2/1/2")])

    # Decode all 1,658 Battle Subway sets once
    sub_sets: dict[int, dict] = {}
    for idx, raw in enumerate(np_sub.files):
        m = decode_facility_mon_16(bytes(raw), lut, species_ids, personal_index_by_national_form)
        if m:
            sub_sets[idx] = m

    # Curate representative & Boss rosters across all 7 facilities directly from ROM!
    venues: list[dict] = []

    # 1. Battle Subway (Bosses Ingo & Emmet + Super Lines pools)
    subway_trainers = []
    # Include Subway Bosses & elite pools (indices 300..329 + notable classes)
    seen_sub_lbl = set()
    for tid in list(range(len(nt_sub.files) - 1, -1, -1)):
        raw = bytes(nt_sub.files[tid])
        if len(raw) < 6:
            continue
        cls_id, cnt = struct.unpack_from("<HH", raw, 0)
        ids = struct.unpack_from(f"<{min(cnt, (len(raw) - 4) // 2)}H", raw, 4)
        mons = [sub_sets[i] for i in ids if i in sub_sets]
        if not mons:
            continue
        cnm = (tr_classes[cls_id] if cls_id < len(tr_classes) else f"Subway Class #{cls_id}").replace("⒆⒇ ", "")
        is_boss = tid >= 324 or "Subway" in cnm
        tier = "Subway Boss" if is_boss else ("Super Line" if tid >= 200 else "Normal Line")
        lbl = f"{tier} · {cnm} #{tid}"
        if not is_boss:
            key = (tier, cnm)
            if key in seen_sub_lbl or len(subway_trainers) >= 48:
                continue
            seen_sub_lbl.add(key)
        subway_trainers.append({
            "id": f"sub-{tid}",
            "name": lbl,
            "sub": f"{len(mons)} possible Lv 50 sets in pool (showing top {min(len(mons), 6)})",
            "mons": mons[:6],
        })
    subway_trainers.reverse()
    venues.append({
        "id": "subway",
        "name": "Battle Subway (Gear Station)",
        "location": "Nimbasa City",
        "schedule": "Always open · Single, Double, Multi & Super Lines (Lv 50 flat). "
                    "Rematch challenge · Win a Double Battle using Earthquake beside a Flying partner or Protect. Keep both leads standing.",
        "trainers": subway_trainers,
    })

    # Scan a/0/9/1 + a/0/9/2 for venue trainers by class/name heuristics
    pwt_trs, stadium_trs, court_trs, royal_trs, ferris_trs, tower_trs = [], [], [], [], [], []

    for tid in range(1, min(len(n091.files), len(n092.files))):
        hdr = bytes(n091.files[tid])
        pty = bytes(n092.files[tid])
        if len(hdr) < 4 or hdr[3] == 0:
            continue
        cls_id = hdr[1]
        cnm = (tr_classes[cls_id] if cls_id < len(tr_classes) else "").replace("⒆⒇ ", "").strip()
        tnm = (tr_names[tid] if tid < len(tr_names) else "").strip()
        if not tnm or tnm == "--":
            continue
        mons = decode_std_trainer_party(hdr, pty, lut, species_ids, personal_index_by_national_form)
        if not mons:
            continue
        max_lv = max(m["lv"] for m in mons)
        entry = {
            "id": f"tr-{tid}",
            "name": f"{cnm} {tnm}".strip(),
            "sub": f"TID #{tid} · Lv {min(m['lv'] for m in mons)}–{max_lv}",
            "mons": mons,
        }
        if cnm in ("Infielder", "Linebacker", "Striker"):
            stadium_trs.append(entry)
        elif cnm in ("Smasher", "Hoopster"):
            court_trs.append(entry)
        elif "Boss Trainer" in cnm or (tnm == "Benga") or (790 <= tid <= 815 and max_lv >= 60):
            tower_trs.append(entry)
        elif ("Leader" in cnm or "Champion" in cnm or "Subway Boss" in cnm) and max_lv == 50:
            pwt_trs.append(entry)
        elif ("Gentleman" in cnm or "Socialite" in cnm or "Waiter" in cnm or "Waitress" in cnm) and 38 <= max_lv <= 72:
            if len(royal_trs) < 28:
                royal_trs.append(entry)
        elif any(nm in tnm for nm in ("N", "Curtis", "Yancy", "Elesa", "Skyla", "Cheren", "Bianca", "Hugh")) and 20 <= max_lv <= 68:
            if len(ferris_trs) < 16:
                ferris_trs.append(entry)

    # Also include high-level PWT / Champion rematches (all Leaders & Champions in ROM)
    if len(pwt_trs) < 20:
        for tid in range(1, min(len(n091.files), len(n092.files))):
            hdr = bytes(n091.files[tid])
            pty = bytes(n092.files[tid])
            if len(hdr) < 4 or hdr[3] == 0:
                continue
            cls_id = hdr[1]
            cnm = (tr_classes[cls_id] if cls_id < len(tr_classes) else "").replace("⒆⒇ ", "").strip()
            tnm = (tr_names[tid] if tid < len(tr_names) else "").strip()
            if any(k in cnm for k in ("Leader", "Champion", "Elite Four", "Subway Boss")):
                mons = decode_std_trainer_party(hdr, pty, lut, species_ids, personal_index_by_national_form)
                if mons:
                    key_id = f"tr-{tid}"
                    if not any(x["id"] == key_id for x in pwt_trs):
                        pwt_trs.append({
                            "id": key_id,
                            "name": f"{cnm} {tnm}".strip(),
                            "sub": f"TID #{tid} · Lv {min(m['lv'] for m in mons)}–{max(m['lv'] for m in mons)}",
                            "mons": mons,
                        })

    venues.extend([
        {
            "id": "pwt",
            "name": "Pokémon World Tournament & Masters",
            "location": "South of Driftveil City",
            "schedule": "Driftveil, Unova, Regional Leaders & World Champions (Lv 50 flat / Challenge rematches). "
                        "Rematch challenge · Win a second bracket with no returning species. Use a different answer to the last finalist’s lead.",
            "trainers": pwt_trs[:60],
        },
        {
            "id": "tower",
            "name": "Black Tower & White Treehollow",
            "location": "Black City / White Forest",
            "schedule": "Areas 1–10 · Defeat Area 10 Boss Benga for Shiny Gible / Dratini",
            "trainers": tower_trs[:30],
        },
        {
            "id": "big_stadium",
            "name": "Nimbasa Big Stadium",
            "location": "Nimbasa City (North)",
            "schedule": "Daily · Baseball (Sun/Mon/Thu, closed 2–5 PM) · Soccer (Tue/Fri, closed 2–4 PM) · Football (Wed/Sat, closed 2–4 PM)",
            "trainers": stadium_trs[:40],
        },
        {
            "id": "small_court",
            "name": "Nimbasa Small Court",
            "location": "Nimbasa City (North)",
            "schedule": "Daily · Tennis (Sun/Mon/Wed/Fri, closed 10–11 AM) · Basketball (Tue/Thu/Sat, closed 10 AM–noon)",
            "trainers": court_trs[:40],
        },
        {
            "id": "royal_unova",
            "name": "MS Royal Unova",
            "location": "Castelia City — Unity Pier",
            "schedule": "Evenings (5–8 PM Spring/Summer · 4–7 PM Autumn · 5–7 PM Winter) · Timed trainer run",
            "trainers": royal_trs[:28],
        },
        {
            "id": "ferris_wheel",
            "name": "Nimbasa Ferris Wheel",
            "location": "Nimbasa City — Amusement Park",
            "schedule": "Daily seasonal trainer battles (Spring / Summer / Autumn / Winter) + N (Fridays post-League)",
            "trainers": ferris_trs[:16],
        },
    ])

    return {
        "schema": 1,
        "venues": venues,
        "towerPool": tower_candidates(rom, tr_classes, species_ids, personal_index_by_national_form),
        "totalTrainers": sum(len(v["trainers"]) for v in venues),
    }


def evolution_item_hints():
    """Prefer documented Vol. II pickups and stock over the legacy location hints."""
    data = REPO / "data" / "vol2"
    sources = defaultdict(list)
    for item in json.loads((data / "economy_items.json").read_text())["items"]:
        if item.get("split") is not None and item.get("zone"):
            sources[norm_key(item["new_item"])].append((item["split"], "pickup", item["zone"]))
    for mart in json.loads((data / "economy_marts.json").read_text())["marts"]:
        if mart.get("split") is None:
            continue
        for name in mart.get("add_items", []) + mart.get("replace_items", []):
            sources[norm_key(name)].append((mart["split"], "shop", mart["location"]))
    hints = EVO_ITEM_HINTS.copy()
    for key, (label, _) in hints.items():
        earliest = {}
        for split, kind, zone in sorted(sources[key]):
            earliest.setdefault(kind, f"{zone} ({kind}, split {split})")
        if earliest:
            hints[key] = (label, " / ".join(earliest.values()))
    return hints


def build_wild_held_json(rom: ndspy.rom.NintendoDSRom, lut: BB2Lookup, dex: list[dict]) -> dict:
    n016 = ndspy.narc.NARC(rom.files[rom.filenames.idOf("a/0/1/6")])
    by_personal_index: dict[str, list] = {}
    for d in dex:
        if d.get("m"):
            continue
        personal_index = int(d["i"])
        if personal_index >= len(n016.files):
            continue
        raw = bytes(n016.files[personal_index])
        if len(raw) < 18:
            continue
        i1, i2, i3 = struct.unpack_from("<HHH", raw, 12)
        slots: dict[int, int] = {}
        if i1 > 0 and i1 == i2:
            slots[i1] = 100
        else:
            if i1 > 0:
                slots[i1] = max(slots.get(i1, 0), 50)
            if i2 > 0:
                slots[i2] = max(slots.get(i2, 0), 5)
            if i3 > 0:
                slots[i3] = max(slots.get(i3, 0), 1)
        items_out = []
        for iid, pct in sorted(slots.items(), key=lambda x: -x[1]):
            inm = (lut.item_names[iid] if iid < len(lut.item_names) else "").strip()
            if inm and inm not in ("???", "-----", "-"):
                items_out.append([iid, inm, norm_key(inm), pct])
        if items_out:
            by_personal_index[str(personal_index)] = items_out

    return {
        "schema": 1,
        "byPidx": by_personal_index,
        "evoItems": evolution_item_hints(),
    }


# Title→node patterns used when deriving edges from MAPS_META warp pins.
# Route N patterns must not match Route N0/N1… (handled in _title_to_node).
_UNOVA_ZONE_PATTERNS: dict[str, list[str]] = {
    "aspertia": ["Aspertia City", "Aspertia Gym"],
    "r19": ["Route 19"],
    "floccesy": ["Floccesy Town", "Pledge Grove"],
    "floccesy-ranch": ["Floccesy Ranch"],
    "r20": ["Route 20", "Cave of Being"],
    "virbank": ["Virbank City", "Virbank Gym", "Pokéstar Studios"],
    "virbank-complex": ["Virbank Complex"],
    "castelia": ["Castelia City", "Castelia Gym", "Castelia Park"],
    "castelia-sewers": ["Castelia Sewers", "Sewers Side", "Relic Passage"],
    "r4": ["Route 4"],
    "desert-resort": ["Desert Resort", "Relic Castle"],
    "join-avenue": ["Join Avenue"],
    "nimbasa": ["Nimbasa City", "Nimbasa Gym", "Nimbasa Amusement", "Gear Station", "Musical Theater", "Old Nimbasa", "Anville"],
    "r16": ["Route 16", "Lostlorn Forest"],
    "r5": ["Route 5"],
    "driftveil-bridge": ["Driftveil Drawbridge"],
    "driftveil": ["Driftveil City", "Driftveil Gym", "PWT", "Clay Tunnel"],
    "r6": ["Route 6", "Mistralton Cave", "Guidance Chamber"],
    "chargestone": ["Chargestone Cave"],
    "mistralton": ["Mistralton City", "Mistralton Gym"],
    "r7": ["Route 7", "Celestial Tower"],
    "twist-mountain": ["Twist Mountain"],
    "icirrus": ["Icirrus City", "Dragonspiral"],
    "r8": ["Route 8", "Moor of Icirrus"],
    "tubeline": ["Tubeline Bridge"],
    "r9": ["Route 9", "Shopping Mall"],
    "opelucid": ["Opelucid City", "Opelucid Gym"],
    "r11": ["Route 11"],
    "village-bridge": ["Village Bridge"],
    "r12": ["Route 12"],
    "lacunosa": ["Lacunosa Town"],
    "r13": ["Route 13", "Giant Chasm"],
    "lentimas": ["Lentimas Town", "Strange House"],
    "reversal-mtn": ["Reversal Mountain", "Reversal Mtn"],
    "undella": ["Undella Town", "Undella Bay", "Abyssal"],
    "r14": ["Route 14", "Abundant Shrine"],
    "black-city": ["Black City", "White Forest", "Black Tower", "White Treehollow"],
    "r15": ["Route 15", "Marvelous Bridge", "Poké Transfer Lab"],
    "r21": ["Route 21", "Seaside Cave"],
    "humilau": ["Humilau City", "Humilau Gym"],
    "r22": ["Route 22"],
    "r23": ["Route 23"],
    "victory-road": ["Victory Road", "Pokémon League", "N's Castle", "Route 10"],
    "striaton": [
        "Striaton", "Nacrene", "Nuvema", "Accumula", "Pinwheel Forest", "Dreamyard", "Rumination",
        "Wellspring Cave", "Route 1", "Route 2", "Route 3", "Route 17", "Route 18", "P2 Laboratory",
        "Nature Preserve", "Faraway Island", "Flower Paradise",
    ],
}

_JOHTO_ZONE_PATTERNS = {node["id"]: list(node["match"]) for node in JOHTO_NODES}
_JOHTO_ZONE_PATTERNS["cianwood"] += ["Cliff Cave", "Embedded Tower"]
_JOHTO_ZONE_PATTERNS["violet"] += ["Violet Gym"]
_JOHTO_ZONE_PATTERNS["ecruteak"] += ["Kimono"]

# Zones missing from MAPS_META titles but referenced by warps / geography.
_HARD_ZONE_NODES: dict[int, str] = {
    32: "castelia",  # Castelia City outdoor (schematic; warps use zone-32)
}

# Edges that cannot be recovered from MAPS_META alone (missing maps or unresolved gate tz).
_UNOVA_MANUAL_EDGES: list[tuple[str, str]] = [
    ("r8", "tubeline"),
    ("tubeline", "r9"),
    ("r14", "black-city"),
    ("black-city", "r15"),
    ("humilau", "r22"),
]

_PASSTHROUGH_OK = re.compile(r"\b(gate|entrance|rest house)\b", re.I)
_PASSTHROUGH_BLOCK = re.compile(
    r"\b(frigate|ferry|ship|boat|plane|airport|studio|house \(|pokémon center|gift house|battle house|plasma)\b",
    re.I,
)


def _compile_title_pattern(pat: str) -> re.Pattern[str]:
    pl = pat.lower().replace("’", "'")
    m = re.match(r"^(route\s+)(\d+)$", pl)
    if m:
        return re.compile(rf"^{re.escape(m.group(1))}{m.group(2)}(?!\d)([\s—\-\(/]|$)", re.I)
    return re.compile(rf"^{re.escape(pl)}([\s—\-\(/]|$)", re.I)


def _title_to_node(title: str, patterns: dict[str, list[str]]) -> str | None:
    best: str | None = None
    best_len = -1
    for nid, pats in patterns.items():
        for pat in pats:
            if _compile_title_pattern(pat).match(title):
                if len(pat) > best_len:
                    best, best_len = nid, len(pat)
    return best


def derive_world_map_edges(
    maps_meta: dict,
    patterns: dict[str, list[str]],
    node_ids: set[str],
    *,
    hard_zones: dict[int, str] | None = None,
    manual_edges: list[tuple[str, str]] | None = None,
    drop_edges: set[tuple[str, str]] | None = None,
) -> list[list[str]]:
    """Build undirected world-map edges from MAPS_META warp pins (tz / zone-N th).

    Includes direct node↔node warps and 1-hop through small Gate / Entrance connectors.
    Ships, Plasma Frigate, houses, etc. are never treated as passthrough.
    """
    hard_zones = hard_zones or {}
    manual_edges = manual_edges or []
    drop_edges = drop_edges or set()

    z2n: dict[int, str] = dict(hard_zones)
    titles: dict[int, str] = {zid: "Castelia City" for zid, nid in hard_zones.items() if nid == "castelia"}
    for mk, meta in maps_meta.items():
        if not str(mk).isdigit():
            continue
        zid = int(mk)
        if zid >= 90000:
            continue
        title = str(meta.get("t") or "")
        if not title:
            continue
        titles[zid] = title
        nid = _title_to_node(title, patterns)
        if nid and nid in node_ids:
            z2n[zid] = nid

    links: dict[int, set[int]] = defaultdict(set)
    for mk, meta in maps_meta.items():
        if not str(mk).isdigit() or int(mk) >= 90000:
            continue
        src = int(mk)
        for pin in meta.get("p", []):
            if pin.get("k") != "warp":
                continue
            tz = pin.get("tz")
            if tz is None:
                th = str(pin.get("th") or "")
                if th.startswith("zone-"):
                    try:
                        tz = int(th.split("-", 1)[1])
                    except ValueError:
                        tz = None
            if tz is None:
                continue
            tz = int(tz)
            if tz == src:
                continue
            links[src].add(tz)
            tl = pin.get("tl")
            if tl and tz not in titles:
                titles[tz] = str(tl)

    edges: set[tuple[str, str]] = set()

    def _add(a: str, b: str) -> None:
        if a == b or a not in node_ids or b not in node_ids:
            return
        e = tuple(sorted((a, b)))
        if e in drop_edges or (e[1], e[0]) in drop_edges:
            return
        edges.add(e)  # type: ignore[arg-type]

    for src, dests in links.items():
        sn = z2n.get(src)
        if not sn:
            continue
        for dest in dests:
            dn = z2n.get(dest)
            if dn:
                _add(sn, dn)

    for src, dests in links.items():
        sn = z2n.get(src)
        if not sn:
            continue
        for mid in dests:
            if mid in z2n:
                continue
            mid_title = titles.get(mid, "")
            if _PASSTHROUGH_BLOCK.search(mid_title):
                continue
            if not _PASSTHROUGH_OK.search(mid_title):
                continue
            for dest in links.get(mid, ()):
                dn = z2n.get(dest)
                if dn:
                    _add(sn, dn)

    for a, b in manual_edges:
        _add(a, b)

    # Prefer Tubeline / Black City as the visual bridge; drop redundant direct spans.
    edges.discard(("r8", "r9"))
    edges.discard(("r14", "r15"))

    return [[a, b] for a, b in sorted(edges)]


def build_world_map_json(pf_data: dict, core: dict) -> dict:
    zone_dex = pf_data.get("zoneDex", [])
    anchors = load_latest_json("web/public/data/id_map.*.json")
    maps_meta = core.get("MAPS_META", {})
    trainers = core.get("trainers", {})
    tm_std = core.get("TM_STD", {})
    tm_ext = core.get("TM_EXT", {})

    def enrich_nodes(raw_nodes: list[dict], region: str) -> list[dict]:
        out = []
        for nd in raw_nodes:
            pats = [p.lower() for p in nd.get("match", [nd["name"]])]
            # A Route 4 search must not collect Johto Routes 40 through 49.
            pattern = re.compile("|".join(re.escape(p) + (r"(?!\d)" if p[-1:].isdigit() else "") for p in pats))
            zids = list(nd.get("zids", []))
            enc_ids = []
            wild_species: set[int] = set()
            # Johto encounter names and walkthrough zone numbers can disagree.
            # Route pins follow the actual guide articles, never a neighbouring encounter.
            explicit = region == "johto" and bool(zids)
            # Prefer a curated walkthrough id when the ROM map has no guide card.
            anchor = str(nd.get("guide_anchor") or "")
            if not anchor and zids:
                anchor = f"zone-{zids[0]}"
            # Match zoneDex entries
            for zd in zone_dex:
                eid, znm, zanc, seasons = zd[0], str(zd[1]), str(zd[2]), zd[3]
                zl = znm.lower()
                if nd["id"] == "bell-tower" and zanc == "zone-1218":
                    continue  # This article is Tohjo Falls, not a Bell Tower floor.
                if pattern.search(zl) and not (region == "unova" and "johto" in zl):
                    enc_ids.append(eid)
                    if not anchor and (zanc.startswith("zone-") or region == "johto"):
                        anchor = zanc
                    for sl in seasons:
                        wild_species.update(sl)
            # Match MAPS_META for anchor, pins, items, trainers
            map_keys = []
            item_keys = []
            tr_keys = []
            rendered_zids = {int(mk) for mk in maps_meta if mk.isdigit()}
            for mk, mm in maps_meta.items():
                mt = str(mm.get("t", "")).lower().split(" — ")[0]
                if region == "unova" and ("johto" in mt or f"zone-{mk}" not in anchors):
                    continue
                if (mk.isdigit() and int(mk) in zids) or (not explicit and pattern.search(mt)):
                    map_keys.append(mk)
                    if not anchor and mk.isdigit() and int(mk) < 10000:
                        anchor = f"zone-{mk}"
                    for pin in mm.get("p", []):
                        pk = pin.get("k")
                        ok = pin.get("ok")
                        if ok:
                            item_keys.append(ok)
                        if pk == "tr" and pin.get("id"):
                            tr_keys.append(str(pin["id"]))
            # Match trainers by location string
            tr_ids = set(tr_keys)
            for tid, tr in trainers.items():
                loc = str(tr.get("loc", "")).lower()
                if loc and pattern.search(loc):
                    tr_ids.add(str(tid))
                    if not anchor and tr.get("a"):
                        anchor = str(tr["a"])
            # Match TMs by location string
            tms = []
            for tbl in (tm_std, tm_ext):
                for tk, tv in tbl.items():
                    if isinstance(tv, list) and len(tv) >= 3:
                        tloc = str(tv[2]).lower()
                        if pattern.search(tloc):
                            tms.append(f"{tv[0]} {tv[1]}")

            # Only invent zone-{zid} when that map actually has a walkthrough card.
            if not anchor:
                for zid in zids:
                    if zid in rendered_zids:
                        anchor = f"zone-{zid}"
                        break

            out.append({
                "id": nd["id"],
                "name": nd["name"],
                "region": region,
                "x": nd["x"],
                "y": nd["y"],
                "type": nd["type"],
                "mark": UNOVA_MARKS.get(nd["id"], "city") if region == "unova" else "johto",
                "anchor": anchor,
                "encIds": sorted(set(enc_ids)),
                "wildIds": sorted(wild_species),
                "trIds": sorted(tr_ids, key=lambda s: int(s) if s.isdigit() else 999999),
                "itemKeys": sorted(set(item_keys)),
                "tms": sorted(set(tms))[:12],
                "mapKeys": list(map(str, zids)) if explicit else list(dict.fromkeys([*map(str, zids), *map_keys])),
            })
        return out

    unova_nodes = enrich_nodes(UNOVA_NODES, "unova")
    johto_nodes = enrich_nodes(JOHTO_NODES, "johto")
    # Johto sits on the HG/SS Pokégear map (240×160) — pins live with its builder
    from tools.guide.build_johto_town_map import JOHTO_PINS, W as JOHTO_W, H as JOHTO_H
    johto_h = round(1000 * JOHTO_H / JOHTO_W)
    for n in johto_nodes:
        if n["id"] in JOHTO_PINS:
            jx, jy = JOHTO_PINS[n["id"]]
            n["x"] = round((jx + 0.5) / JOHTO_W * 1000)
            n["y"] = round((jy + 0.5) / JOHTO_H * johto_h)
    unova_ids = {n["id"] for n in unova_nodes}
    johto_ids = {n["id"] for n in johto_nodes}

    # Prefer live MAPS_META warp graph; fall back to curated constants if derivation is sparse.
    unova_edges = derive_world_map_edges(
        maps_meta,
        _UNOVA_ZONE_PATTERNS,
        unova_ids,
        hard_zones=_HARD_ZONE_NODES,
        manual_edges=_UNOVA_MANUAL_EDGES,
    )
    if len(unova_edges) < 40:
        unova_edges = [list(e) for e in UNOVA_EDGES]

    johto_edges = derive_world_map_edges(
        maps_meta,
        _JOHTO_ZONE_PATTERNS,
        johto_ids,
        manual_edges=JOHTO_EDGES,
    )
    if len(johto_edges) < 25:
        johto_edges = [list(e) for e in JOHTO_EDGES]

    return {
        "schema": 2,
        "regions": {
            "unova": {
                "name": "Unova",
                # 1000×656 matches the in-game 256×168 town-map aspect ratio.
                "width": 1000,
                "height": 656,
                "bg": "extras/unova_town_map.png",
                # Route lines + location markers as drawn on the in-game Town Map screen.
                "overlay": "extras/unova_town_map_overlay.png",
                # Per-pixel node ownership for clicks + red selection (tools/guide/build_town_map_hit.py).
                "hit": "extras/unova_town_map_hit.json",
                "nodes": unova_nodes,
                "edges": unova_edges,
            },
            "johto": {
                "name": "Johto",
                "width": 1000,
                "height": johto_h,
                # HG/SS Pokégear Johto map (tools/guide/build_johto_town_map.py renders it from pret/pokeheartgold)
                "bg": "extras/johto_town_map.png",
                "overlay": "extras/johto_town_map_overlay.png",
                "hit": "extras/johto_town_map_hit.json",
                "nodes": johto_nodes,
                "edges": johto_edges,
            },
        },
    }


# Exact split-route crop rectangles matching tools/guide/build_full_guide.py so
# world-to-image projection stays pixel-aligned on every split walkthrough map.
_SPLIT_MAP_CROPS: dict[int, list[tuple[int, tuple[float, float, float, float]]]] = {
    326: [(32601, (0.0, 79.0, 100.0, 100.0)), (326, (0.0, 0.0, 100.0, 87.0))],
    446: [(446, (0.0, 0.0, 54.0, 48.0)), (44602, (42.0, 0.0, 100.0, 56.0)), (44603, (0.0, 42.0, 100.0, 100.0))],
    374: [(374, (34.0, 0.0, 100.0, 100.0)), (37402, (0.0, 26.0, 58.0, 92.0))],
    475: [(475, (68.0, 0.0, 100.0, 100.0)), (47502, (0.0, 0.0, 75.0, 46.0))],
    370: [(370, (22.0, 48.0, 100.0, 100.0)), (37002, (0.0, 0.0, 56.0, 62.0))],
    331: [(331, (45.0, 0.0, 100.0, 100.0)), (33102, (0.0, 0.0, 70.0, 46.0))],
    337: [(337, (0.0, 0.0, 50.0, 100.0)), (33702, (36.0, 0.0, 100.0, 44.0))],
    155: [(155, (50.0, 4.0, 100.0, 88.0)), (15502, (4.0, 6.0, 60.0, 96.0))],
}

_LONG_ROUTE_SPLIT_SPECS: dict[int, tuple[str, str, float]] = {
    1036: ("v", "N", 50.5),
    1168: ("v", "N", 50.0),
    1179: ("v", "S", 50.0),
    1032: ("v", "S", 50.0),
    1039: ("v", "S", 50.0),
    1178: ("h", "W", 50.0),
    263: ("h", "W", 50.0),
    1050: ("h", "W", 50.0),
    253: ("h", "E", 50.0),
    589: ("h", "W", 50.0),
}


def _split_crops_for_zone(zid: int) -> list[tuple[int, tuple[float, float, float, float]]] | None:
    if zid in _SPLIT_MAP_CROPS:
        return _SPLIT_MAP_CROPS[zid]
    if zid not in _LONG_ROUTE_SPLIT_SPECS:
        return None
    axis, first_side, sp_t = _LONG_ROUTE_SPLIT_SPECS[zid]
    ov = 1.5
    p2_zid = zid * 100 + 2
    if axis == "v":
        box_n = (0.0, 0.0, 100.0, min(100.0, sp_t + ov))
        box_s = (0.0, max(0.0, sp_t - ov), 100.0, 100.0)
        b1, b2 = (box_n, box_s) if first_side == "N" else (box_s, box_n)
    else:
        box_w = (0.0, 0.0, min(100.0, sp_t + ov), 100.0)
        box_e = (max(0.0, sp_t - ov), 0.0, 100.0, 100.0)
        b1, b2 = (box_w, box_e) if first_side == "W" else (box_e, box_w)
    return [(zid, b1), (p2_zid, b2)]


def _crop_bounds(
    w: int, h: int, w_min_x: float, w_min_z: float, scale: float, tilt: float,
    box: tuple[float, float, float, float],
) -> list[float]:
    x0_pct, y0_pct, x1_pct, y1_pct = box
    px0 = max(0, min(w - 1, int(round(w * x0_pct / 100.0))))
    px1 = max(px0 + 1, min(w, int(round(w * x1_pct / 100.0))))
    py0 = max(0, min(h - 1, int(round(h * y0_pct / 100.0))))
    py1 = max(py0 + 1, min(h, int(round(h * y1_pct / 100.0))))
    return [
        round(w_min_x + px0 / scale, 3),
        round(w_min_z + py0 / scale, 3),
        round((px1 - px0) / scale, 3),
        round((py1 - py0) / scale, 3),
        round(tilt, 4),
    ]


def build_map_bounds_json(rom_path: Path, core: dict) -> dict:
    """Export exact [minX, minZ, spanX, spanZ, tilt] projection bounds for every rendered map."""
    import subprocess
    import tempfile

    maps_meta = core.get("MAPS_META", {})
    manifest_path = REPO / "build" / "guide_assets" / "maps" / "maps_manifest.json"
    entries: list[dict] = []
    if manifest_path.exists():
        raw = json.loads(manifest_path.read_text(encoding="utf-8"))
        if raw and all("w_min_x" in item for item in raw):
            entries = raw
    if not entries:
        with tempfile.TemporaryDirectory() as td:
            dump_path = Path(td) / "pins_dump.json"
            subprocess.run(
                [sys.executable, str(REPO / "tools" / "guide" / "render_all_maps.py"),
                 "--rom", str(rom_path), "--pins-dump", str(dump_path)],
                cwd=str(REPO),
                check=True,
            )
            entries = json.loads(dump_path.read_text(encoding="utf-8"))

    maps_out: dict[str, list[float]] = {}
    by_zone: dict[str, list[str]] = {}

    def _register(map_key: str, rom_zid: int, bounds: list[float]) -> None:
        maps_out[map_key] = bounds
        zk = str(rom_zid)
        lst = by_zone.setdefault(zk, [])
        if map_key not in lst:
            lst.append(map_key)

    for item in entries:
        zid = int(item["zid"])
        w = int(item["w"])
        h = int(item["h"])
        w_min_x = float(item["w_min_x"])
        w_min_z = float(item["w_min_z"])
        scale = float(item["scale"])
        tilt = float(item["tilt"])
        crops = _split_crops_for_zone(zid)
        if crops:
            for split_zid, box in crops:
                sk = str(split_zid)
                if sk in maps_meta:
                    _register(sk, zid, _crop_bounds(w, h, w_min_x, w_min_z, scale, tilt, box))
        elif str(zid) in maps_meta:
            _register(
                str(zid),
                zid,
                [
                    round(w_min_x, 3),
                    round(w_min_z, 3),
                    round(w / scale, 3),
                    round(h / scale, 3),
                    round(tilt, 4),
                ],
            )

    # Mirror postgame revisit aliases (90xxx with ik pointing to base map key)
    for mk, mm in maps_meta.items():
        if mk in maps_out:
            continue
        ik = str(mm.get("ik") or "")
        if ik and ik in maps_out and ik.isdigit():
            _register(mk, int(ik), maps_out[ik])

    return {
        "schema": 1,
        "maps": maps_out,
        "byZone": by_zone,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default=str(REPO / "build" / "nds" / "bb2_vol2.nds"))
    ap.add_argument("--out", default=str(REPO / "web" / "public" / "extras"))
    ap.add_argument("--only-map-bounds", action="store_true")
    args = ap.parse_args()

    rom_path = Path(args.rom)
    if not rom_path.exists():
        alt = REPO / "build" / "nds" / "bb2_vol2.nds"
        if alt.exists():
            rom_path = alt
        else:
            raise SystemExit(f"Vol. II ROM not found at {rom_path}")

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    core = load_latest_json("web/public/data/core.*.json")
    if args.only_map_bounds:
        map_bounds = build_map_bounds_json(rom_path, core)
        (out_dir / "map_bounds.json").write_text(json.dumps(map_bounds, separators=(",", ":")), encoding="utf-8")
        print(f"Wrote map_bounds.json ({len(map_bounds['maps'])} maps across {len(map_bounds['byZone'])} ROM zones)")
        return

    print(f"Loading Vol. II ROM: {rom_path}")
    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
    lut = BB2Lookup(rom)

    dex = load_latest_json("web/public/data/dex.*.json")
    pf_data = load_latest_json("web/public/data/pf.*.json")

    tutors = build_tutors_json(rom, lut, dex, core.get("MOVES", {}))
    (out_dir / "tutors.json").write_text(json.dumps(tutors, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote tutors.json ({tutors['count']} moves, {len(tutors['byMon'])} mons)")

    (REPO / "web/src/lib/profile/breeding-forms.json").write_text(
        profile_table(breeding_forms(rom, pf_data)), encoding="utf-8")
    (REPO / "web/src/lib/profile/setup-moves.json").write_text(profile_table(setup_masks()), encoding="utf-8")
    (REPO / "web/src/lib/profile/spread-moves.json").write_text(
        profile_table(spread_moves(rom)), encoding="utf-8")
    pickups = unpinned_pickups(rom, pf_data)
    (REPO / "web/src/lib/profile/johto-pickups.json").write_text(
        profile_table(pickups), encoding="utf-8")
    facilities = build_facilities_json(rom, lut, dex, pf_data)
    (out_dir / "facilities.json").write_text(json.dumps(facilities, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote facilities.json ({len(facilities['venues'])} venues, {facilities['totalTrainers']} trainers)")

    wild_held = build_wild_held_json(rom, lut, dex)
    (out_dir / "wild_held.json").write_text(json.dumps(wild_held, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote wild_held.json ({len(wild_held['byPidx'])} mons with wild held items, {len(wild_held['evoItems'])} evo items)")

    world_map = build_world_map_json(pf_data, core)
    (out_dir / "world_map.json").write_text(json.dumps(world_map, separators=(",", ":")), encoding="utf-8")
    # Content-hash the map asset URLs so browsers / the service worker never mix stale art with new pins
    from tools.guide.build_town_map_hit import stamp_world_map
    stamp_world_map(out_dir)
    u_cnt = len(world_map["regions"]["unova"]["nodes"])
    j_cnt = len(world_map["regions"]["johto"]["nodes"])
    print(f"Wrote world_map.json ({u_cnt} Unova nodes, {j_cnt} Johto nodes)")

    (out_dir / "reference_notes.json").write_text(json.dumps(REFERENCE_NOTES, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote reference_notes.json ({len(REFERENCE_NOTES['keyItems'])} items, {len(REFERENCE_NOTES['mechanicsNotes'])} mechanics notes)")

    map_bounds = build_map_bounds_json(rom_path, core)
    (out_dir / "map_bounds.json").write_text(json.dumps(map_bounds, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote map_bounds.json ({len(map_bounds['maps'])} maps across {len(map_bounds['byZone'])} ROM zones)")


if __name__ == "__main__":
    main()
