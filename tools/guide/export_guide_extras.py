#!/usr/bin/env python3
"""Extract Redux-exact Move Tutors, Battle Facilities, Wild Held Items & World Map datasets.

Reads directly from the compiled Layer 2a Redux ROM (`build/bb2_enhanced_redux.nds`) and
the unpacked guide data in `web/public/data/`, writing compact JSON files into
`web/public/extras/` (which is preserved across `make guide-pages` and `make guide`).
"""
from __future__ import annotations

import argparse
import glob
import json
import struct
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO))

import ndspy.narc
import ndspy.rom
from tools.redux_lib import BB2Lookup, decode_gen5_text, norm_key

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
    {"shard": "All Shards", "method": "Redux Specialty Marts & Overworld Pickups", "detail": "Check Driftveil, Lentimas, Humilau, and Nacrene exploration spots and Dowsing Machine tiles for free Shard stashes."},
]

REFERENCE_NOTES = {
    "schema": 1,
    "keyItems": [
        {"name": "Super Rod", "category": "Key Item", "req": "After Unova League", "where": "Nuvema Town — speak to Cedric Juniper, Prof. Juniper's father, in her laboratory."},
        {"name": "Oval Charm", "category": "Key Item", "req": "297 Unova Regional Dex Caught", "where": "Nuvema Town — received from Prof. Juniper in her lab (excludes Victini, Keldeo, Meloetta, and Genesect)."},
        {"name": "Shiny Charm", "category": "Key Item", "req": "636 National Dex Caught", "where": "Nuvema Town — received from Prof. Juniper in her lab (excludes Mew, Celebi, Jirachi, Deoxys, Phione, Manaphy, Darkrai, Shaymin, Arceus, Victini, Keldeo, Meloetta, and Genesect)."},
        {"name": "Amulet Coin", "category": "Held Item", "req": "2 Locations", "where": "Castelia City: old man on the ground floor of the left building on the street leading to Route 4. Also Goldenrod City: Department Store basement warehouse (via Underground room where the Radio Tower Director is held)."},
        {"name": "Scroll of Darkness", "category": "Evolution Item", "req": "Max-Friendship Kubfu in Party", "where": "Floccesy Town — speak to Alder in his house with max-friendship Kubfu in your party to choose the Scroll of Darkness (evolves Kubfu into Urshifu Single Strike, Fighting/Dark)."},
        {"name": "Scroll of Waters", "category": "Evolution Item", "req": "Max-Friendship Kubfu in Party", "where": "Floccesy Town — speak to Alder in his house with max-friendship Kubfu in your party to choose the Scroll of Waters (evolves Kubfu into Urshifu Rapid Strike, Fighting/Water)."},
        {"name": "Iono (v1.1.0 Cameo Boss) & TM184", "category": "v1.1.0 Boss & TM", "req": "Flag 12468", "where": "Defeating Paldea Gym Leader Iono unlocks flag 12468 and awards TM184 (auto-tracked on save import)."},
    ],
    "mechanicsNotes": [
        {"title": "Egg Move Relearner (Wii Cheat · v1.1.0)", "detail": "Interact with the Wii in your Aspertia City bedroom and toggle Egg Move Relearner ON so the Move Relearner offers all Egg Moves of a Pokémon and its earlier stages without breeding (toggle again to disable)."},
        {"title": "Shards ×999 (Wii Cheat · v1.0.10+)", "detail": "Interact with the Wii in your Aspertia City bedroom after receiving your starter to add up to 999 of each Shard color (Red, Blue, Yellow, Green) for Move Tutors."},
        {"title": "New-Generation Breeding Rule (v1.0.10+)", "detail": "Since BB2 v1.0.10, eggs bred from Gen 6–9 Pokémon hatch properly into their first evolutionary stage (including regional forms when holding an Everstone)."},
        {"title": "Icirrus Shadow Triad 3-Fight Validation", "detail": "All 3 seasonal Shadow Triad battles in Icirrus City are tracked live via consecutive save Game Records — or immediately validated 3/3 on a fresh save once you collect the PP Up behind the trio (flag 0x052B)."},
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

# Unova & Johto interactive Town Map definitions (1000 x 640 normalized coordinates)
# Each node links directly to Redux guide zone IDs, encounter tables, and region geography.
UNOVA_NODES = [
    {"id": "aspertia", "name": "Aspertia City", "x": 118, "y": 540, "type": "city", "zids": [427], "match": ["Aspertia City"]},
    {"id": "r19", "name": "Route 19", "x": 156, "y": 496, "type": "route", "zids": [437], "match": ["Route 19"]},
    {"id": "floccesy", "name": "Floccesy Town", "x": 198, "y": 462, "type": "city", "zids": [439], "match": ["Floccesy Town", "Pledge Grove"]},
    {"id": "r20", "name": "Route 20", "x": 248, "y": 476, "type": "route", "zids": [445], "match": ["Route 20"]},
    {"id": "floccesy-ranch", "name": "Floccesy Ranch", "x": 226, "y": 414, "type": "dungeon", "zids": [446], "match": ["Floccesy Ranch"]},
    {"id": "virbank", "name": "Virbank City", "x": 298, "y": 518, "type": "city", "zids": [448], "match": ["Virbank City"]},
    {"id": "virbank-complex", "name": "Virbank Complex", "x": 312, "y": 572, "type": "dungeon", "zids": [456, 457], "match": ["Virbank Complex"]},
    {"id": "castelia", "name": "Castelia City", "x": 468, "y": 498, "type": "city", "zids": [62, 64, 66, 77], "match": ["Castelia City"]},
    {"id": "castelia-sewers", "name": "Castelia Sewers", "x": 424, "y": 532, "type": "dungeon", "zids": [461, 462, 463], "match": ["Castelia Sewers", "Relic Passage"]},
    {"id": "r4", "name": "Route 4", "x": 468, "y": 432, "type": "route", "zids": [345], "match": ["Route 4"]},
    {"id": "desert-resort", "name": "Desert Resort & Relic Castle", "x": 408, "y": 392, "type": "dungeon", "zids": [346, 348, 350], "match": ["Desert Resort", "Relic Castle"]},
    {"id": "join-avenue", "name": "Join Avenue", "x": 468, "y": 374, "type": "landmark", "zids": [508], "match": ["Join Avenue"]},
    {"id": "nimbasa", "name": "Nimbasa City", "x": 468, "y": 318, "type": "city", "zids": [96], "match": ["Nimbasa City", "Anville Town"]},
    {"id": "r16", "name": "Route 16 & Lostlorn Forest", "x": 546, "y": 318, "type": "route", "zids": [387, 389], "match": ["Route 16", "Lostlorn Forest"]},
    {"id": "r5", "name": "Route 5", "x": 392, "y": 318, "type": "route", "zids": [350], "match": ["Route 5"]},
    {"id": "driftveil-bridge", "name": "Driftveil Drawbridge", "x": 334, "y": 318, "type": "route", "zids": [243], "match": ["Driftveil Drawbridge"]},
    {"id": "driftveil", "name": "Driftveil City & PWT", "x": 274, "y": 318, "type": "city", "zids": [123, 500], "match": ["Driftveil City", "World Tournament", "Clay Tunnel"]},
    {"id": "r6", "name": "Route 6 & Mistralton Cave", "x": 236, "y": 266, "type": "route", "zids": [357, 358], "match": ["Route 6", "Mistralton Cave"]},
    {"id": "chargestone", "name": "Chargestone Cave", "x": 208, "y": 218, "type": "dungeon", "zids": [209], "match": ["Chargestone Cave"]},
    {"id": "mistralton", "name": "Mistralton City", "x": 208, "y": 162, "type": "city", "zids": [146], "match": ["Mistralton City"]},
    {"id": "r7", "name": "Route 7 & Celestial Tower", "x": 278, "y": 134, "type": "route", "zids": [365, 368], "match": ["Route 7", "Celestial Tower"]},
    {"id": "twist-mountain", "name": "Twist Mountain", "x": 344, "y": 114, "type": "dungeon", "zids": [218], "match": ["Twist Mountain"]},
    {"id": "icirrus", "name": "Icirrus City & Dragonspiral", "x": 344, "y": 64, "type": "city", "zids": [163, 224], "match": ["Icirrus City", "Dragonspiral Tower"]},
    {"id": "r8", "name": "Route 8 & Moor of Icirrus", "x": 420, "y": 90, "type": "route", "zids": [370], "match": ["Route 8", "Moor of Icirrus"]},
    {"id": "tubeline", "name": "Tubeline Bridge", "x": 490, "y": 90, "type": "route", "zids": [250], "match": ["Tubeline Bridge"]},
    {"id": "r9", "name": "Route 9", "x": 552, "y": 90, "type": "route", "zids": [374], "match": ["Route 9"]},
    {"id": "opelucid", "name": "Opelucid City", "x": 612, "y": 90, "type": "city", "zids": [174], "match": ["Opelucid City"]},
    {"id": "r11", "name": "Route 11", "x": 686, "y": 90, "type": "route", "zids": [376], "match": ["Route 11"]},
    {"id": "village-bridge", "name": "Village Bridge", "x": 746, "y": 106, "type": "route", "zids": [253], "match": ["Village Bridge"]},
    {"id": "r12", "name": "Route 12", "x": 798, "y": 124, "type": "route", "zids": [378], "match": ["Route 12"]},
    {"id": "lacunosa", "name": "Lacunosa Town", "x": 850, "y": 134, "type": "city", "zids": [266], "match": ["Lacunosa Town"]},
    {"id": "r13", "name": "Route 13 & Giant Chasm", "x": 886, "y": 190, "type": "dungeon", "zids": [381, 256], "match": ["Route 13", "Giant Chasm"]},
    {"id": "lentimas", "name": "Lentimas Town & Strange House", "x": 674, "y": 212, "type": "city", "zids": [474, 475], "match": ["Lentimas Town", "Strange House"]},
    {"id": "reversal-mtn", "name": "Reversal Mountain", "x": 756, "y": 236, "type": "dungeon", "zids": [465], "match": ["Reversal Mountain"]},
    {"id": "undella", "name": "Undella Town & Bay", "x": 844, "y": 258, "type": "city", "zids": [275, 278], "match": ["Undella Town", "Undella Bay", "Abyssal Ruins"]},
    {"id": "r14", "name": "Route 14 & Abundant Shrine", "x": 818, "y": 328, "type": "route", "zids": [383, 261], "match": ["Route 14", "Abundant Shrine"]},
    {"id": "black-city", "name": "Black City / White Forest", "x": 768, "y": 374, "type": "city", "zids": [283, 284], "match": ["Black City", "White Forest", "Black Tower", "White Treehollow"]},
    {"id": "r15", "name": "Route 15 & Marvelous Bridge", "x": 668, "y": 344, "type": "route", "zids": [385], "match": ["Route 15", "Marvelous Bridge"]},
    {"id": "r21", "name": "Route 21 & Seaside Cave", "x": 918, "y": 244, "type": "dungeon", "zids": [495], "match": ["Route 21", "Seaside Cave"]},
    {"id": "humilau", "name": "Humilau City", "x": 932, "y": 152, "type": "city", "zids": [503], "match": ["Humilau City"]},
    {"id": "r22", "name": "Route 22", "x": 872, "y": 82, "type": "route", "zids": [504], "match": ["Route 22"]},
    {"id": "r23", "name": "Route 23", "x": 738, "y": 54, "type": "route", "zids": [505], "match": ["Route 23"]},
    {"id": "victory-road", "name": "Victory Road & Pokémon League", "x": 656, "y": 40, "type": "landmark", "zids": [515, 516, 517], "match": ["Victory Road", "Pokémon League"]},
    {"id": "striaton", "name": "Striaton / Nacrene / Nuvema (East Unova)", "x": 644, "y": 490, "type": "city", "zids": [6, 20, 32, 46], "match": ["Striaton City", "Nacrene City", "Nuvema Town", "Accumula", "Pinwheel Forest", "Dreamyard", "Route 1", "Route 2", "Route 3", "Route 17", "Route 18", "P2 Laboratory"]},
]

UNOVA_EDGES = [
    ("aspertia", "r19"), ("r19", "floccesy"), ("floccesy", "floccesy-ranch"), ("floccesy", "r20"),
    ("r20", "virbank"), ("virbank", "virbank-complex"), ("virbank", "castelia"),
    ("castelia", "castelia-sewers"), ("castelia", "r4"), ("r4", "desert-resort"), ("r4", "join-avenue"),
    ("join-avenue", "nimbasa"), ("nimbasa", "r16"), ("nimbasa", "r5"), ("r5", "driftveil-bridge"),
    ("driftveil-bridge", "driftveil"), ("driftveil", "r6"), ("r6", "chargestone"), ("chargestone", "mistralton"),
    ("mistralton", "r7"), ("r7", "twist-mountain"), ("twist-mountain", "icirrus"), ("icirrus", "r8"),
    ("r8", "tubeline"), ("tubeline", "r9"), ("r9", "opelucid"), ("opelucid", "r11"), ("r11", "village-bridge"),
    ("village-bridge", "r12"), ("r12", "lacunosa"), ("lacunosa", "r13"), ("r13", "undella"),
    ("mistralton", "lentimas"), ("lentimas", "reversal-mtn"), ("reversal-mtn", "undella"),
    ("undella", "r21"), ("r21", "humilau"), ("humilau", "r22"), ("r22", "r13"), ("r22", "r23"),
    ("r23", "victory-road"), ("undella", "r14"), ("r14", "black-city"), ("black-city", "r15"),
    ("r15", "r16"), ("castelia", "striaton"),
]

JOHTO_NODES = [
    {"id": "new-bark", "name": "New Bark Town", "x": 850, "y": 468, "type": "city", "zids": [], "match": ["New Bark"]},
    {"id": "j-r29", "name": "Route 29", "x": 768, "y": 468, "type": "route", "zids": [], "match": ["Route 29"]},
    {"id": "cherrygrove", "name": "Cherrygrove City", "x": 690, "y": 468, "type": "city", "zids": [], "match": ["Cherrygrove"]},
    {"id": "j-r30", "name": "Route 30 & Dark Cave", "x": 690, "y": 388, "type": "route", "zids": [], "match": ["Route 30", "Dark Cave"]},
    {"id": "j-r31", "name": "Route 31", "x": 632, "y": 330, "type": "route", "zids": [], "match": ["Route 31"]},
    {"id": "violet", "name": "Violet City & Sprout Tower", "x": 556, "y": 330, "type": "city", "zids": [], "match": ["Violet City", "Sprout Tower"]},
    {"id": "ruins-alph", "name": "Ruins of Alph", "x": 510, "y": 382, "type": "dungeon", "zids": [], "match": ["Ruins of Alph"]},
    {"id": "j-r32", "name": "Route 32 & Union Cave", "x": 556, "y": 456, "type": "route", "zids": [], "match": ["Route 32", "Union Cave"]},
    {"id": "j-r33", "name": "Route 33", "x": 516, "y": 546, "type": "route", "zids": [], "match": ["Route 33"]},
    {"id": "azalea", "name": "Azalea Town & Slowpoke Well", "x": 456, "y": 546, "type": "city", "zids": [], "match": ["Azalea", "Slowpoke Well"]},
    {"id": "ilex", "name": "Ilex Forest & Route 34", "x": 384, "y": 510, "type": "dungeon", "zids": [], "match": ["Ilex Forest", "Route 34"]},
    {"id": "goldenrod", "name": "Goldenrod City", "x": 356, "y": 424, "type": "city", "zids": [], "match": ["Goldenrod"]},
    {"id": "j-r35", "name": "Route 35 & National Park", "x": 356, "y": 344, "type": "route", "zids": [], "match": ["Route 35", "National Park"]},
    {"id": "j-r36", "name": "Route 36 & Route 37", "x": 428, "y": 292, "type": "route", "zids": [], "match": ["Route 36", "Route 37"]},
    {"id": "ecruteak", "name": "Ecruteak City & Bell / Burned Tower", "x": 442, "y": 218, "type": "city", "zids": [], "match": ["Ecruteak", "Burned Tower", "Bell Tower", "Tin Tower"]},
    {"id": "j-r38", "name": "Route 38 & Route 39", "x": 324, "y": 218, "type": "route", "zids": [], "match": ["Route 38", "Route 39"]},
    {"id": "olivine", "name": "Olivine City & Lighthouse", "x": 236, "y": 286, "type": "city", "zids": [], "match": ["Olivine"]},
    {"id": "j-r40", "name": "Route 40 & Route 41 (Whirl Islands)", "x": 168, "y": 368, "type": "route", "zids": [], "match": ["Route 40", "Route 41", "Whirl Islands"]},
    {"id": "cianwood", "name": "Cianwood City & Safari Zone", "x": 116, "y": 438, "type": "city", "zids": [], "match": ["Cianwood", "Safari Zone", "Route 47", "Route 48"]},
    {"id": "j-r42", "name": "Route 42 & Mt. Mortar", "x": 546, "y": 218, "type": "dungeon", "zids": [], "match": ["Route 42", "Mt. Mortar", "Mount Mortar"]},
    {"id": "mahogany", "name": "Mahogany Town", "x": 644, "y": 218, "type": "city", "zids": [], "match": ["Mahogany"]},
    {"id": "lake-rage", "name": "Route 43 & Lake of Rage", "x": 644, "y": 134, "type": "landmark", "zids": [], "match": ["Route 43", "Lake of Rage"]},
    {"id": "j-r44", "name": "Route 44 & Ice Path", "x": 738, "y": 218, "type": "dungeon", "zids": [], "match": ["Route 44", "Ice Path"]},
    {"id": "blackthorn", "name": "Blackthorn City & Dragon's Den", "x": 818, "y": 218, "type": "city", "zids": [], "match": ["Blackthorn", "Dragon's Den"]},
    {"id": "j-r45", "name": "Route 45 & Route 46", "x": 818, "y": 344, "type": "route", "zids": [], "match": ["Route 45", "Route 46"]},
    {"id": "j-r27", "name": "Route 27 & Tohjo Falls", "x": 918, "y": 456, "type": "route", "zids": [], "match": ["Route 27", "Tohjo", "Route 26"]},
    {"id": "indigo", "name": "Victory Road & Indigo Plateau", "x": 930, "y": 270, "type": "landmark", "zids": [], "match": ["Indigo Plateau", "Johto Victory"]},
    {"id": "mt-silver", "name": "Route 28 & Mt. Silver", "x": 896, "y": 118, "type": "landmark", "zids": [], "match": ["Mt. Silver", "Mount Silver", "Route 28"]},
]

JOHTO_EDGES = [
    ("new-bark", "j-r29"), ("j-r29", "cherrygrove"), ("cherrygrove", "j-r30"), ("j-r30", "j-r31"),
    ("j-r31", "violet"), ("violet", "ruins-alph"), ("violet", "j-r32"), ("j-r32", "j-r33"),
    ("j-r33", "azalea"), ("azalea", "ilex"), ("ilex", "goldenrod"), ("goldenrod", "j-r35"),
    ("j-r35", "j-r36"), ("j-r36", "violet"), ("j-r36", "ecruteak"), ("ecruteak", "j-r38"),
    ("j-r38", "olivine"), ("olivine", "j-r40"), ("j-r40", "cianwood"), ("ecruteak", "j-r42"),
    ("j-r42", "mahogany"), ("mahogany", "lake-rage"), ("mahogany", "j-r44"), ("j-r44", "blackthorn"),
    ("blackthorn", "j-r45"), ("j-r45", "j-r29"), ("new-bark", "j-r27"), ("j-r27", "indigo"),
    ("indigo", "mt-silver"),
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
    "galaricacuff": ("Galarica Cuff", "Undella / Humilau Specialty Marts"),
    "galaricawreath": ("Galarica Wreath", "Undella / Humilau Specialty Marts"),
    "blackaugurite": ("Black Augurite", "Twist Mountain / Dust Clouds / Specialty Marts"),
    "peatblock": ("Peat Block", "Moor of Icirrus / Dust Clouds / Specialty Marts"),
    "auspiciousarmor": ("Auspicious Armor", "Reversal Mountain / Lentimas Specialty Marts"),
    "maliciousarmor": ("Malicious Armor", "Strange House / Lentimas Specialty Marts"),
    "metalalloy": ("Metal Alloy", "Chargestone Cave / Opelucid Specialty Marts"),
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
    valid_pidx = {int(d["i"]): d for d in dex}
    # Map speciesId -> list of non-mega pidx for scripted tutors (Meloetta 648, Keldeo 647)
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
            for pidx in sorted(valid_pidx.keys()):
                if pidx >= len(n016.files):
                    continue
                raw = bytes(n016.files[pidx])
                if len(raw) < offset + 4:
                    continue
                mask = struct.unpack_from("<I", raw, offset)[0]
                if mask & (1 << bit_idx):
                    compat.append(pidx)
                    by_mon[str(pidx)].append(move_id)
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
            for pidx in sorted(valid_pidx.keys()):
                if pidx >= len(n016.files):
                    continue
                raw = bytes(n016.files[pidx])
                if len(raw) < 0x3C:
                    continue
                mask = struct.unpack_from("<I", raw, 0x38)[0]
                if mask & (1 << bit_idx):
                    compat.append(pidx)
                    by_mon[str(pidx)].append(move_id)
        elif move_id == 547:  # Relic Song -> Meloetta
            compat = sorted(by_dexnum.get(648, []))
            for pidx in compat:
                by_mon[str(pidx)].append(move_id)
        elif move_id == 548:  # Secret Sword -> Keldeo
            compat = sorted(by_dexnum.get(647, []))
            for pidx in compat:
                by_mon[str(pidx)].append(move_id)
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
        "tutors": tutors_list,
        "byMon": by_mon_clean,
        "shardSources": SHARD_SOURCES,
    }


def decode_facility_mon_16(raw: bytes, lut: BB2Lookup, sid_to_nat: dict[int, int], pidx_by_sp_fm: dict[tuple[int, int], int]) -> dict | None:
    if len(raw) < 16:
        return None
    sp_raw, m1, m2, m3, m4, ev_flags, nat_id, item_id, form_byte = struct.unpack_from("<HHHHHBBHB", raw, 0)
    if sp_raw <= 0:
        return None
    sp = sid_to_nat.get(sp_raw, sp_raw)
    fm = form_byte & 0x1F
    pidx = pidx_by_sp_fm.get((sp, fm), pidx_by_sp_fm.get((sp, 0), sp))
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
        "i": pidx,
        "sp": sp,
        "fm": fm,
        "lv": 50,
        "it": item_nm,
        "nat": NATURES[nat_id] if 0 <= nat_id < len(NATURES) else "Hardy",
        "ev": evs,
        "mvs": [m for m in (m1, m2, m3, m4) if m > 0],
    }


def decode_std_trainer_party(hdr: bytes, pty: bytes, lut: BB2Lookup, sid_to_nat: dict[int, int], pidx_by_sp_fm: dict[tuple[int, int], int]) -> list[dict]:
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
        sp = sid_to_nat.get(sp_raw, sp_raw)
        pidx = pidx_by_sp_fm.get((sp, fm), pidx_by_sp_fm.get((sp, 0), sp))
        item_nm = lut.item_names[item_id] if 0 < item_id < len(lut.item_names) else ""
        if item_nm in ("-----", "???", "-"):
            item_nm = ""
        iv_est = min(31, round(iv_raw * 31 / 255))
        mons.append({
            "i": pidx,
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


def build_facilities_json(rom: ndspy.rom.NintendoDSRom, lut: BB2Lookup, dex: list[dict], pf_data: dict) -> dict:
    sid_to_nat: dict[int, int] = {i: i for i in range(1, 650)}
    for pair in pf_data.get("sidToNat", []):
        if isinstance(pair, list) and len(pair) == 2:
            sid_to_nat[int(pair[0])] = int(pair[1])
    pidx_by_sp_fm: dict[tuple[int, int], int] = {}
    for d in dex:
        pidx_by_sp_fm[(int(d["d"]), int(d.get("f", 0)))] = int(d["i"])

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
        m = decode_facility_mon_16(bytes(raw), lut, sid_to_nat, pidx_by_sp_fm)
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
        "schedule": "Always open · Single, Double, Multi & Super Lines (Lv 50 flat)",
        "trainers": subway_trainers,
    })

    # Scan a/0/9/1 + a/0/9/2 for venue trainers by class/name heuristics
    pwt_trs, stadium_trs, court_trs, royal_trs, ferris_trs, tower_trs = [], [], [], [], [], []
    STADIUM_CLASSES = {"Infielder", "Linebacker", "Striker", "Backer", "Clerk", "Veteran"}
    COURT_CLASSES = {"Smasher", "Hoopster", "Tennis", "Basketball"}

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
        mons = decode_std_trainer_party(hdr, pty, lut, sid_to_nat, pidx_by_sp_fm)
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
                mons = decode_std_trainer_party(hdr, pty, lut, sid_to_nat, pidx_by_sp_fm)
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
            "schedule": "Driftveil, Unova, Regional Leaders & World Champions (Lv 50 flat / Challenge rematches)",
            "trainers": pwt_trs[:60],
        },
        {
            "id": "tower",
            "name": "Black Tower & White Treehollow",
            "location": "Black City / White Forest",
            "schedule": "Areas 1–10 gauntlet · Defeat Area 10 Boss Benga for Shiny Gible / Dratini",
            "trainers": tower_trs[:30],
        },
        {
            "id": "big_stadium",
            "name": "Nimbasa Big Stadium",
            "location": "Nimbasa City (North)",
            "schedule": "Daily! Baseball (Sun/Mon/Thu, closed 2–5 PM) · Soccer (Tue/Fri, closed 2–4 PM) · Football (Wed/Sat, closed 2–4 PM)",
            "trainers": stadium_trs[:40],
        },
        {
            "id": "small_court",
            "name": "Nimbasa Small Court",
            "location": "Nimbasa City (North)",
            "schedule": "Daily! Tennis (Sun/Mon/Wed/Fri, closed 10–11 AM) · Basketball (Tue/Thu/Sat, closed 10 AM–noon)",
            "trainers": court_trs[:40],
        },
        {
            "id": "royal_unova",
            "name": "MS Royal Unova",
            "location": "Castelia City — Unity Pier",
            "schedule": "Evenings (5–8 PM Spring/Summer · 4–7 PM Autumn · 5–7 PM Winter) · Timed trainer gauntlet",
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
        "totalTrainers": sum(len(v["trainers"]) for v in venues),
    }


def build_wild_held_json(rom: ndspy.rom.NintendoDSRom, lut: BB2Lookup, dex: list[dict]) -> dict:
    n016 = ndspy.narc.NARC(rom.files[rom.filenames.idOf("a/0/1/6")])
    by_pidx: dict[str, list] = {}
    for d in dex:
        if d.get("m"):
            continue
        pidx = int(d["i"])
        if pidx >= len(n016.files):
            continue
        raw = bytes(n016.files[pidx])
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
            by_pidx[str(pidx)] = items_out

    return {
        "schema": 1,
        "byPidx": by_pidx,
        "evoItems": EVO_ITEM_HINTS,
    }


def build_world_map_json(pf_data: dict, core: dict) -> dict:
    zone_dex = pf_data.get("zoneDex", [])
    maps_meta = core.get("MAPS_META", {})
    trainers = core.get("trainers", {})
    tm_std = core.get("TM_STD", {})
    tm_ext = core.get("TM_EXT", {})

    def enrich_nodes(raw_nodes: list[dict], region: str) -> list[dict]:
        out = []
        for nd in raw_nodes:
            pats = [p.lower() for p in nd.get("match", [nd["name"]])]
            zids = list(nd.get("zids", []))
            enc_ids = []
            wild_species: set[int] = set()
            anchor = ""
            # Match zoneDex entries
            for zd in zone_dex:
                eid, znm, zanc, seasons = zd[0], str(zd[1]), str(zd[2]), zd[3]
                zl = znm.lower()
                if any(p in zl for p in pats):
                    enc_ids.append(eid)
                    if not anchor and zanc.startswith("zone-"):
                        anchor = zanc
                    for sl in seasons:
                        wild_species.update(sl)
            # Match MAPS_META for anchor, pins, items, trainers
            map_keys = []
            item_keys = []
            tr_keys = []
            for mk, mm in maps_meta.items():
                mt = str(mm.get("t", "")).lower()
                if (mk.isdigit() and int(mk) in zids) or any(p in mt for p in pats):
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
                if loc and any(p in loc for p in pats):
                    tr_ids.add(str(tid))
                    if not anchor and tr.get("a"):
                        anchor = str(tr["a"])
            # Match TMs by location string
            tms = []
            for tbl in (tm_std, tm_ext):
                for tk, tv in tbl.items():
                    if isinstance(tv, list) and len(tv) >= 3:
                        tloc = str(tv[2]).lower()
                        if any(p in tloc for p in pats):
                            tms.append(f"{tv[0]} {tv[1]}")

            if not anchor and zids:
                anchor = f"zone-{zids[0]}"

            out.append({
                "id": nd["id"],
                "name": nd["name"],
                "region": region,
                "x": nd["x"],
                "y": nd["y"],
                "type": nd["type"],
                "anchor": anchor,
                "encIds": sorted(set(enc_ids)),
                "wildIds": sorted(wild_species),
                "trIds": sorted(tr_ids, key=lambda s: int(s) if s.isdigit() else 999999),
                "itemKeys": sorted(set(item_keys)),
                "tms": sorted(set(tms))[:12],
                "mapKeys": sorted(set(map_keys))[:4],
            })
        return out

    return {
        "schema": 1,
        "regions": {
            "unova": {
                "name": "Unova",
                "width": 1000,
                "height": 640,
                "nodes": enrich_nodes(UNOVA_NODES, "unova"),
                "edges": UNOVA_EDGES,
            },
            "johto": {
                "name": "Johto",
                "width": 1000,
                "height": 640,
                "nodes": enrich_nodes(JOHTO_NODES, "johto"),
                "edges": JOHTO_EDGES,
            },
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default="/Users/wsedlacek/Code/boundless-black2-enhanced/build/bb2_enhanced_redux.nds")
    ap.add_argument("--out", default=str(REPO / "web" / "public" / "extras"))
    args = ap.parse_args()

    rom_path = Path(args.rom)
    if not rom_path.exists():
        alt = REPO / "build" / "bb2_enhanced_redux.nds"
        if alt.exists():
            rom_path = alt
        else:
            raise SystemExit(f"Redux ROM not found at {rom_path}")

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Loading Redux ROM: {rom_path}")
    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
    lut = BB2Lookup(rom)

    dex = load_latest_json("web/public/data/dex.*.json")
    core = load_latest_json("web/public/data/core.*.json")
    pf_data = load_latest_json("web/public/data/pf.*.json")

    tutors = build_tutors_json(rom, lut, dex, core.get("MOVES", {}))
    (out_dir / "tutors.json").write_text(json.dumps(tutors, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote tutors.json ({tutors['count']} moves, {len(tutors['byMon'])} mons)")

    facilities = build_facilities_json(rom, lut, dex, pf_data)
    (out_dir / "facilities.json").write_text(json.dumps(facilities, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote facilities.json ({len(facilities['venues'])} venues, {facilities['totalTrainers']} trainers)")

    wild_held = build_wild_held_json(rom, lut, dex)
    (out_dir / "wild_held.json").write_text(json.dumps(wild_held, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote wild_held.json ({len(wild_held['byPidx'])} mons with wild held items, {len(wild_held['evoItems'])} evo items)")

    world_map = build_world_map_json(pf_data, core)
    (out_dir / "world_map.json").write_text(json.dumps(world_map, separators=(",", ":")), encoding="utf-8")
    u_cnt = len(world_map["regions"]["unova"]["nodes"])
    j_cnt = len(world_map["regions"]["johto"]["nodes"])
    print(f"Wrote world_map.json ({u_cnt} Unova nodes, {j_cnt} Johto nodes)")

    (out_dir / "reference_notes.json").write_text(json.dumps(REFERENCE_NOTES, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote reference_notes.json ({len(REFERENCE_NOTES['keyItems'])} items, {len(REFERENCE_NOTES['mechanicsNotes'])} mechanics notes)")


if __name__ == "__main__":
    main()
