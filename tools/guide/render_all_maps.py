#!/usr/bin/env python3
"""Batch-render all Unova & Johto route, city, and major dungeon 3D maps
directly from build/nds/unwritten_base.nds using scratch/nds_map_render,
and extract exact pixel-aligned a/1/2/6 POI pins (Trainers, Item Balls,
Hidden Items, Hidden Grottos, and Route/Dungeon Exits).

Writes:
  scratch/guide_assets/maps/z_<zone_id>.png
  scratch/guide_assets/maps/maps_manifest.json
"""
from __future__ import annotations

import concurrent.futures
import json
import math
import os
import re
import struct
import subprocess
import sys
import tempfile
from collections import defaultdict, deque
from pathlib import Path

GUIDE_DIR = Path(__file__).resolve().parent
REPO = GUIDE_DIR.parent.parent
RENDERER = REPO / 'build' / 'nds' / 'nds_map_render'
MAPS_DIR = REPO / 'build' / 'guide_assets' / 'maps'
ROM_PATH = REPO / 'build' / 'nds' / 'unwritten_base.nds'

if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import ndspy.narc
import ndspy.rom
from tools.unwritten.base_lib import (
    BB2Lookup,
    TR3D_CHALLENGE_BOSS_TIDS,
    ZoneHMAnalyzer,
    _parse_chunk_flags,
    _hm_bfs,
    _WATER_BEHS,
)
from tools.guide import guide_content as _guide_content

# Story dossiers + scripted mini-bosses belong on Event pins / walkthrough cards — never Route Trainer T-pins.
_STORY_SCRIPT_TIDS: frozenset[int] = frozenset(
    int(_t)
    for _scl in list(_guide_content.SCRIPTED_ENCOUNTERS.values()) + list(_guide_content.CHAPTER_STORY_DOSSIERS.values())
    for _sc in _scl
    for _t in (_sc.get('tids') or _sc.get('trainer_ids') or [])
)
_SKIP_TRAINER_PIN_TIDS: frozenset[int] = TR3D_CHALLENGE_BOSS_TIDS | _STORY_SCRIPT_TIDS

CH_FIRST_SPLIT: dict[str, int] = {
    'ch-1': 0, 'ch-2': 1, 'ch-3': 2, 'ch-4': 3, 'ch-5': 4,
    'ch-6': 5, 'ch-7': 6, 'ch-8': 7, 'ch-9': 8,
    'ch-10': 9, 'ch-11': 9, 'ch-12': 9, 'ch-13': 9,
}
HM_UNLOCK_CH: dict[int, str] = {
    1: 'Ch. 2 (Virbank)',
    3: 'Ch. 4 (Nimbasa)',
    5: 'Ch. 6 (Route 6)',
    8: 'Ch. 9 (Victory Road)',
}
# Route 20 south-bank Autumn leaf-pile pickups lie across the Surf river (not reachable on Ch. 1 foot visit)
SEASONAL_HM_OVERRIDES: dict[int, tuple[str, int]] = {
    7007: ('Surf + Autumn', 5),
    7008: ('Surf + Autumn', 5),
    7010: ('Surf + Autumn', 5),
}
# Zones with genuine compiled multi-variant map matrices (Season / Story state):
# Index 0 is the primary/default PNG (z_{zid}.png), index 1+ renders z_{zid}_{suffix}.png
# with identical framing/bounds so every map pin stays 100% pixel-aligned when toggling!
ZONE_VARIANT_SPECS: dict[int, list[tuple[str, str, int, int]]] = {
    495: [
        ('',   '🍂❄️ Autumn / Winter (Drained · Dry Canals)',   292, 0),
        ('v1', '🌸☀️ Spring / Summer (Flooded · Surf Canals)', 293, 0),
    ],
    232: [
        ('',   '🌿 Normal Meteor Crater',                      250, 0),
        ('v1', '❄️ Frozen Crater (Kyurem Climax)',             251, 0),
    ],
    206: [
        ('',   '🌸☀️🍂 Spring / Summer / Autumn',               208, 0),
        ('v1', '❄️ Winter (Snow)',                              207, 3),
    ],
    614: [
        ('',   '🌸☀️🍂 Spring / Summer / Autumn',               414, 0),
        ('v1', '❄️ Winter (Frozen Pond & Snow)',                415, 3),
    ],
}

# Johto (and a few Unova) zone headers sometimes point at stub entity files.
# These overrides restore the real a/1/2/6 entity that owns trainers/items/warps
# (matched by trainer TID + warp graph against the orphaned entity NARC entries).
ZONE_ENTITY_OVERRIDES: dict[int, int] = {
    1222: 835,  # Mt. Mortar (Center) — stub ent 618; real ent has Route 42 cave exits
    1123: 736,  # Slowpoke Well (1F) — stub ent 522; real ent has Azalea / B2F links
}

# Unrendered connector / mouth zones → the rendered map players actually land on.
# Used so cave exits that warp through a shell room still get a guide tack.
CONNECTOR_WARP_REDIRECT: dict[int, tuple[int, str]] = {
    1204: (1050, 'Route 42'),       # Mt. Mortar south mouths → Route 42
    1122: (1038, 'Azalea Town'),    # Slowpoke Well exit shell → Azalea
    214: (137, 'Pokémon League'),   # Victory Road Upper Exit rail shell → League plaza
}

PROP_OFFSETS = {b'WB': (12, 16), b'GC': (16, 20), b'NG': (8, 12), b'RD': (12, 16)}
BG_STRUCT = struct.Struct('<HHHH12s')
NPC_STRUCT = struct.Struct('<12HI8s')
WARP_STRUCT = struct.Struct('<HHBBH12s')
TRIG_STRUCT = struct.Struct('<HHHHHHHHHhH')
DIR_ARROWS = {0: '↑', 1: '↓', 2: '←', 3: '→'}
FMT_NAMES = {0: 'SINGLE', 1: 'DOUBLE', 2: 'TRIPLE', 3: 'ROTATION'}
FC_PATH = GUIDE_DIR / 'field_commands.json'

# Curated Chapter -> list of (zone_id, display_title, subtitle) covering EVERY
# Unova & Johto route, city/town, and major dungeon across Chapters 1-13!
CHAPTER_MAP_SPECS: list[tuple[str, list[tuple[int, str, str]]]] = [
    ('ch-1', [
        (427, 'Aspertia City', 'Starting City · Gym #1 (Cheren)'),
        (437, 'Route 19', 'Early Grass & Berries'),
        (439, 'Floccesy Town', 'Alder’s House & Soothe Bell'),
        (446, 'Route 20', 'Path to Floccesy Ranch & Virbank'),
        (445, 'Floccesy Ranch', 'Rival & Wild Riolu / Mareep'),
        (614, 'Pledge Grove', 'After training at Alder’s house · Wild Grass & Seasonal Pond'),
    ]),
    ('ch-2', [
        (448, 'Virbank City', 'Port City · Gym #2 (Roxie)'),
        (566, 'Pokéstar Studios', 'Film Lot & Studio Plaza'),
        (456, 'Virbank Complex (Outer)', 'Harbor Yard'),
        (457, 'Virbank Complex (Inner)', 'Steel / Poison / Fighting Counters'),
    ]),
    ('ch-3', [
        (495, 'Castelia Sewers', 'Autumn/Winter Drained (Dry Canals) ↔ Spring/Summer Flooded (Surf) · Safety Goggles & Fire Stone'),
        (500, 'Castelia Park', 'Reached ONLY via Castelia Sewers · Opens right after Sewers Plasma Battle (Pidgeotite unlocks after Burgh)'),
        (503, 'Relic Passage (Castelia)', 'Underground Ruin Tunnel'),
    ]),
    ('ch-4', [
        (326, 'Route 4', 'Desert Highway · Colress Battle'),
        (157, 'Desert Resort — Entrance', 'Outer approach from Route 4 to the desert gate'),
        (158, 'Desert Resort', 'Deep Sand Basin · Ground & Rock Wilds'),
        (160, 'Relic Castle (1F)', 'Ancient Buried Tower Entrance'),
        (161, 'Relic Castle (B1F)', 'Sinking Sand Chamber'),
        (383, 'Route 16', 'East Gate to Lostlorn Forest'),
        (490, 'Join Avenue', 'Player-Run Shopping & Training Arcade'),
        (62,  'Nimbasa City', 'Theme Park Hub · Gear Station, Musical Theater & Sports Domes'),
        (66,  'Gear Station', 'Battle Subway Terminal'),
        (77,  'Musical Theater', 'Nimbasa Stage & Prop Case'),
        (64,  'Nimbasa Amusement Park', 'Gym #4 (Elesa’s Neon Runway), Old Gym & Rondez-View Ferris Wheel'),
        (585, 'Old Nimbasa Gym', 'Original Coaster Arena'),
    ]),
    ('ch-5', [
        (329, 'Route 5', 'First Wild Starter (Bulbasaur) & Hidden Grotto'),
        (385, 'Lostlorn Forest', 'Shaded Woods & Hidden Grotto'),
        (253, 'Driftveil Drawbridge', 'Crossing to Driftveil'),
        (96,  'Driftveil City', 'Market Hub · Gym #5 (Clay)'),
        (191, 'PWT', 'Pokémon World Tournament Plaza'),
        (504, 'Relic Passage (Driftveil)', 'North Cavern Entrance'),
        (505, 'Relic Passage (Center)', 'Central Underground Crossing'),
    ]),
    ('ch-6', [
        (331, 'Route 6', 'Seasonal River Road & Hidden Grottos'),
        (517, 'Cave of Being', 'Lake Trio Sanctuary (via Route 20 Surf)'),
        (195, 'Chargestone Cave (1F)', 'Floating Magnetic Stones · Magnezone Evolution'),
        (196, 'Chargestone Cave (B1F)', 'Middle Magnetic Cavern'),
        (197, 'Chargestone Cave (B2F)', 'Deep Magnetic Floor'),
        (107, 'Mistralton City', 'Runway Hub · Gym #6 (Skyla)'),
        (337, 'Route 7', 'Elevated Walkways & Hidden Grotto'),
        (333, 'Mistralton Cave (1F)', 'Surf Cavern to Cobalion'),
        (334, 'Mistralton Cave (2F)', 'Upper Cavern & Flash Path'),
        (335, 'Guidance Chamber', 'Innermost Sanctuary'),
        (338, 'Celestial Tower (1F)', 'Entrance Lobby & Nurse'),
        (339, 'Celestial Tower (2F)', 'Ghost-Type Training Spire'),
    ]),
    ('ch-7', [
        (458, 'Lentimas Town', 'Volcanic Outpost'),
        (461, 'Reversal Mountain (Outer)', 'Scorched Crater Rim'),
        (533, 'Reversal Mountain (Inner)', 'Water & Steam Cavern Network (Black 2)'),
        (531, 'Reversal Mountain (Cave N)', 'Northern Volcanic Chamber'),
        (532, 'Reversal Mountain (Cave E)', 'Eastern Volcanic Chamber'),
        (534, 'Reversal Mountain (Cave S)', 'Southern Volcanic Chamber'),
        (535, 'Reversal Mountain (Cave W)', 'Western Volcanic Chamber'),
        (536, 'Reversal Mountain (Heatran Room)', 'Inner Magma Sanctuary'),
        (462, 'Strange House (1F)', 'Haunted Manor'),
        (412, 'Undella Town', 'Coastal Resort'),
        (240, 'Undella Bay', 'East Sea Waters'),
        (370, 'Route 13', 'Cliffside Trail & Hidden Grotto'),
        (406, 'Lacunosa Town', 'Walled Crater Town'),
        (374, 'Route 14', 'Waterfalls & Mist'),
        (368, 'Route 12', 'Rolling Meadows'),
        (255, 'Village Bridge', 'Historic River Span'),
        (365, 'Route 11', 'River Crossing to Opelucid'),
        (120, 'Opelucid City', 'Dragon Capital · Gym #7 (Drayden)'),
    ]),
    ('ch-8', [
        (348, 'Route 9', 'Shopping Mall 9 & Hidden Grotto'),
        (350, 'Shopping Mall Nine', 'Competitive Gear & TM Emporium'),
        (463, 'Route 21', 'Sea Channel to Humilau'),
        (465, 'Humilau City', 'Stilt Resort · Gym #8 (Marlon)'),
        (515, 'Seaside Cave (1F)', 'Coastal Cavern'),
        (516, 'Seaside Cave (B1F)', 'Lower Tidal Chamber'),
        (474, 'Route 22', 'Highland Path & Hidden Grotto'),
    ]),
    ('ch-9', [
        (231, 'Giant Chasm (Cave)', 'Entrance Tunnel'),
        (232, 'Giant Chasm (Crater)', 'Meteor Forest · Plasma Frigate & Ghetsis'),
        (234, 'Giant Chasm (Kyurem’s Cave)', 'Frozen Dragon Sanctuary'),
        (475, 'Route 23', 'Final Gauntlet & Hidden Grotto'),
        (573, 'Victory Road (Gate)', 'Badge Check Entrance'),
        (587, 'Victory Road (Outer Cliffs)', 'Approaching the Ruins'),
        (588, 'Victory Road (Badge Gate)', 'Lower Cliff Connector'),
        (589, 'Victory Road (Grove)', 'Overgrown Ruin Courtyard'),
        (590, 'Victory Road (Ruins)', 'Ancient Pillar Chamber'),
        (591, 'Victory Road (N’s Castle Path)', 'Hidden Ruin Passage'),
        (592, 'Victory Road (Main Cavern)', 'Central Mountain Chambers'),
        (593, 'Victory Road (Upper Cave)', 'Highland Cavern'),
        (596, 'Victory Road (Side Cave)', 'Northern Side Tunnel'),
        (228, 'Victory Road (Upper Exit)', 'Cavern Ascent Exit'),
        (595, 'Victory Road (Grove Trail)', 'Upper Overgrown Path'),
        (594, 'Victory Road (Summit Trail)', 'Final Ascent to League'),
        (137, 'Pokémon League', 'Plaza Statue, Tier 5 Mart & Elite Four'),
    ]),
    ('ch-10', [
        (389, 'Nuvema Town', 'Southeastern Coastal Town'),
        (317, 'Route 1', 'Postgame Shore Trail'),
        (397, 'Accumula Town', 'Hillside Town'),
        (319, 'Route 2', 'Northern Meadow Path'),
        (6,   'Striaton City', 'Elemental Garden City'),
        (152, 'Dreamyard', 'Ruined Factory Grounds'),
        (321, 'Route 3', 'Day-Care & Pond Road'),
        (324, 'Wellspring Cave', 'Subterranean Pool'),
        (16,  'Nacrene City', 'Museum District'),
        (154, 'Pinwheel Forest (Outer)', 'Training Clearing & Hidden Grotto'),
        (155, 'Pinwheel Forest (Inner)', 'Deep Canopy Maze & Hidden Grotto'),
        (156, 'Rumination Field', 'Virizion Forest Sanctuary'),
        (378, 'Route 15', 'Eastern Highlands'),
        (381, 'Poké Transfer Lab', 'Route 15 Research Facility'),
        (263, 'Marvelous Bridge', 'Cresselia Shrine Span'),
        (376, 'Abundant Shrine', 'Sacred Postgame Grove'),
        (199, 'Twist Mountain', 'Seasonal Mining Basin'),
        (113, 'Icirrus City', 'Wetland Basin'),
        (206, 'Dragonspiral Tower', 'Ancient Pillar Courtyard'),
        (345, 'Route 8', 'Marshland Crossing'),
        (346, 'Moor of Icirrus', 'Flooded Sanctuary'),
        (423, 'Route 17', 'Western Sea Currents'),
        (387, 'Route 18', 'Island Cliffs & Hidden Grotto'),
        (238, 'P2 Laboratory', 'Plasma Research Outpost'),
        (552, 'Plasma Frigate', 'Colress Postgame Rematch Deck'),
        (508, 'Clay Tunnel', 'Underground Mineshaft'),
        (565, 'Underground Ruins', 'Ancient Regi Chamber'),
        (584, 'Nature Preserve', 'Completionist Sanctuary'),
        (635, 'Route 10', 'Eternatus Shrine Road'),
        (616, 'Flower Paradise', 'Shaymin Sanctuary'),
        (636, 'Faraway Island', 'Mew Sanctuary'),
    ]),
    ('ch-11', [
        (1024, 'Olivine City', 'Johto Landing Harbor · Gym #10 (Jasmine)'),
        (1062, 'Olivine Lighthouse (1F)', 'Coastal Beacon Entrance'),
        (1061, 'Route 40', 'West Sea Approach'),
        (1080, 'Route 41', 'Whirl Islands Strait'),
        (1079, 'Cianwood City', 'Cliffside Beach · Gym #9 (Chuck)'),
        (1046, 'Route 39', 'Moomoo Farm Road'),
        (1045, 'Route 38', 'Pasture Trail to Ecruteak'),
        (1044, 'Ecruteak City', 'Historic Capital · Gym #11 (Morty)'),
        (1092, 'Burned Tower (1F)', 'Legendary Beasts’ Ruin'),
        (1093, 'Burned Tower (B1F)', 'Awakening Chamber'),
        (1028, 'New Bark Town', 'Professor Elm’s Home Town'),
        (1027, 'Route 29', 'Starter Countryside (Lv 8–15)'),
        (1031, 'Cherrygrove City', 'Seaside Starter Town'),
        (1032, 'Route 30', 'Youngster Joey’s Road (Lv 8–15)'),
        (1033, 'Route 31', 'Dark Cave Approach'),
        (1049, 'Ruins of Alph', 'Ancient Unown Complex'),
    ]),
    ('ch-12', [
        (1034, 'Violet City', 'Ancient Town · Gym #12 (Falkner)'),
        (1107, 'Sprout Tower (1F)', 'Pagoda Entrance Hall'),
        (1108, 'Sprout Tower (2F)', 'Swaying Pillar Spire'),
        (1109, 'Sprout Tower (3F)', 'Elder Li’s Summit Chamber'),
        (1036, 'Route 32', 'Long Coastal Bridge'),
        (1113, 'Union Cave (1F)', 'Subterranean Passage'),
        (1114, 'Union Cave (B1F)', 'Lower Waterway Floor'),
        (1115, 'Union Cave (B2F)', 'Lapras Sea Chamber'),
        (1037, 'Route 33', 'Rainy Approach to Azalea'),
        (1038, 'Azalea Town', 'Charcoal Town · Gym #13 (Bugsy)'),
        (1123, 'Slowpoke Well (1F)', 'Underground Wellspring'),
        (1120, 'Ilex Forest', 'Sacred Woodland Shrine'),
        (1039, 'Route 34', 'Day-Care Highway'),
        (1040, 'Goldenrod City', 'Johto Metropolis · Gym #14 (Whitney)'),
        (1041, 'Route 35', 'Road to National Park'),
        (1129, 'National Park', 'Bug-Catching Courtyard'),
        (1042, 'Route 36', 'Sudowoodo Crossroads'),
        (1043, 'Route 37', 'Apricorn Grove'),
        (1050, 'Route 42', 'Mt. Mortar Lakeshore'),
        (1222, 'Mt. Mortar (Center)', 'Deep Waterfall Cavern'),
        (1051, 'Mahogany Town', 'Mountain Village · Gym #15 (Pryce)'),
        (1052, 'Route 43', 'Road to Lake of Rage'),
        (1053, 'Lake of Rage', 'Northern Crater Lake'),
        (1054, 'Route 44', 'Icy Pond Approach'),
        (1238, 'Ice Path (1F)', 'Frozen Sliding Cavern'),
        (1239, 'Ice Path (B1F)', 'Lower Ice Puzzle Cavern'),
        (1055, 'Blackthorn City', 'Dragon Valley · Gym #16 (Clair)'),
        (1168, 'Route 45', 'Mountain Ledge Descent'),
        (1048, 'Route 46', 'Southern Mountain Base'),
        (1246, 'Route 47', 'Cliffside Bridges & Waterfalls'),
        (1248, 'Embedded Tower', 'Weather Trio Sanctuary (Kyogre / Groudon / Rayquaza)'),
        (1247, 'Cliff Cave', 'Route 47 Cliffside Tunnel'),
        (1228, 'Route 48', 'Safari Zone Approach'),
        (1229, 'Safari Zone Gate', 'Johto Safari Plaza'),
        (1225, 'Dark Cave (South)', 'Pitch-Black Cavern'),
    ]),
    ('ch-13', [
        (1207, 'Bell Tower (1F)', 'Ho-Oh’s Sacred Pagoda'),
        (1208, 'Bell Tower (2F)', 'Lower Pagoda Ascent'),
        (1182, 'Dragon’s Den', 'Ancient Dragon Shrine'),
        (1250, 'Whirl Islands (Main)', 'Lugia’s Sea Cavern'),
        (1178, 'Route 27', 'Eastern Sea Crossing'),
        (1218, 'Tohjo Falls', 'Border Waterfall Cave'),
        (1179, 'Route 26', 'Road to Victory Road'),
        (1219, 'Johto Victory Road (1F)', 'First Chamber'),
        (1220, 'Johto Victory Road (2F)', 'Middle Chamber'),
        (1221, 'Johto Victory Road (3F)', 'Final Ascent'),
        (1180, 'Indigo Plateau', 'Johto Elite Four & Champion Lance'),
        (1234, 'Route 28', 'Mt. Silver Approach'),
        (617,  'Mt. Silver (Exterior)', 'Base Camp & Healing Point'),
        (622,  'Mt. Silver (1F)', 'Lower Mountain Cavern'),
        (623,  'Mt. Silver Foothills', 'Lower Outer Ledges & Waterfall Basin'),
        (624,  'Mt. Silver Chamber A', 'Western Side Chamber'),
        (625,  'Mt. Silver Chamber B', 'Eastern Side Chamber'),
        (621,  'Mt. Silver (3F)', 'Upper Cavern Ascent'),
        (620,  'Mt. Silver Slopes', 'Snowy Exterior Ridge · Chien-Pao Shrine'),
        (619,  'Mt. Silver Cave (Apex)', 'Upper Alpine Cavern'),
        (618,  'Mt. Silver Summit', 'Ultimate Battle vs. Trainer Red (Lv 95)'),
    ]),
]


# Gear Station (zid 66) is an NG RailSystem hall: every warp stores line/front,
# not 32×32 tile pixels. Platform dests 67–74 share the Gear Station place name,
# so the generic warp labeller would drop them as same-place doors.
_GEAR_STATION_WARP_LABELS: dict[int, str] = {
    67: '→ Single Line',
    68: '→ Super Single Line',
    69: '→ Double Line',
    70: '→ Super Double Line',
    71: '→ Wi-Fi Line',
    72: '→ Super Multi Line',
    73: '→ Multi Line',
    74: '→ Anville Town',
}
_RAIL_FILE_HEADER = struct.Struct('<4s6I')
_RAIL_POINT = struct.Struct('<4I4I4i3iI48s')
_RAIL_LINE = struct.Struct('<6I48s')
_RAIL_CURVE = struct.Struct('<I3i20B')


def _rail_vsub(a: list[float], b: list[float]) -> list[float]:
    return [a[i] - b[i] for i in range(3)]


def _rail_vadd(a: list[float], b: list[float]) -> list[float]:
    return [a[i] + b[i] for i in range(3)]


def _rail_vmul(a: list[float], s: float) -> list[float]:
    return [a[i] * s for i in range(3)]


def _rail_vdot(a: list[float], b: list[float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _rail_vlen(a: list[float]) -> float:
    return math.sqrt(max(0.0, _rail_vdot(a, a)))


def _rail_vnorm(a: list[float]) -> list[float]:
    length = _rail_vlen(a)
    return [0.0, 0.0, 0.0] if length == 0.0 else [x / length for x in a]


def _rail_vcross(a: list[float], b: list[float]) -> list[float]:
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _rail_slerp(dp1: list[float], dp2: list[float], y_weight: float) -> list[float]:
    len1, len2 = _rail_vlen(dp1), _rail_vlen(dp2)
    a, b = _rail_vnorm(dp1), _rail_vnorm(dp2)
    ang = math.acos(max(-1.0, min(1.0, _rail_vdot(a, b))))
    s = math.sin(ang)
    if s == 0.0:
        slerp = b
    else:
        slerp = _rail_vnorm([
            (a[i] * math.sin(ang * (1.0 - y_weight)) + b[i] * math.sin(ang * y_weight)) / s
            for i in range(3)
        ])
    return _rail_vmul(slerp, len1 + (len2 - len1) * y_weight)


def _parse_rail_file(data: bytes, attributes: bytes) -> dict | None:
    """Parse a BW2 RL5 rail file plus its paired tilemap archive entry."""
    if len(data) < _RAIL_FILE_HEADER.size + 4 or len(attributes) < 4:
        return None
    tag, width_off, pt_off, ln_off, cam_off, cv_off, end_off = _RAIL_FILE_HEADER.unpack_from(data)
    if tag != b'RL\x05\x00' or end_off > len(data) or width_off + 4 > len(data):
        return None
    tile_dim = struct.unpack_from('<i', data, width_off)[0] / 4096.0
    points = []
    for off in range(pt_off, ln_off, _RAIL_POINT.size):
        if off + _RAIL_POINT.size > len(data):
            return None
        vals = _RAIL_POINT.unpack_from(data, off)
        points.append({
            'lines': vals[0:4],
            'widths': vals[8:12],
            'pos': [p / 4096.0 for p in vals[12:15]],
        })
    lines = []
    for off in range(ln_off, cam_off, _RAIL_LINE.size):
        if off + _RAIL_LINE.size > len(data):
            return None
        p1, p2, _dir, curve, _cam, length, _name = _RAIL_LINE.unpack_from(data, off)
        lines.append({'p1': p1, 'p2': p2, 'curve': curve, 'len': max(1, length)})
    curves = []
    for off in range(cv_off, end_off, _RAIL_CURVE.size):
        if off + _RAIL_CURVE.size > len(data):
            return None
        kind, x, y, z = _RAIL_CURVE.unpack_from(data, off)[:4]
        curves.append({'kind': kind, 'pos': [x / 4096.0, y / 4096.0, z / 4096.0]})
    tilemaps: list[tuple[int, int]] = []
    n_tm = struct.unpack_from('<I', attributes, 0)[0]
    off = 4
    for _ in range(n_tm):
        if off + 4 > len(attributes):
            return None
        w, h = struct.unpack_from('<HH', attributes, off)
        off += 4 + 4 * w * h
        tilemaps.append((w, h))
    if len(tilemaps) != len(lines) or not points or not curves:
        return None
    return {'tile_dim': tile_dim, 'points': points, 'lines': lines, 'curves': curves, 'tilemaps': tilemaps}


def _rail_world_pos(rail: dict, line_id: int, front: float, side: float) -> list[float] | None:
    """Convert RailSystem line/front/side into rail-world XYZ (0–512 map space)."""
    if line_id < 0 or line_id >= len(rail['lines']):
        return None
    line = rail['lines'][line_id]
    if line['p1'] >= len(rail['points']) or line['p2'] >= len(rail['points']) or line['curve'] >= len(rail['curves']):
        return None
    p1 = rail['points'][line['p1']]
    p2 = rail['points'][line['p2']]
    curve = rail['curves'][line['curve']]
    tm_w = rail['tilemaps'][line_id][0]
    x = float(side) - tm_w / 2.0
    y_weight = float(front) / float(line['len'])
    x_pos = x * rail['tile_dim'] * 16.0
    origin, dest = p1['pos'], p2['pos']
    if curve['kind'] == 1:  # SLERP_XZ around the curve centre
        centre = curve['pos'][:]
        centre[1] = origin[1] + (dest[1] - origin[1]) * y_weight
        dp1 = _rail_vsub(origin, centre)
        dp2 = _rail_vsub(dest, centre)
        dp1[1] = dp2[1] = 0.0
        slerp = _rail_slerp(dp1, dp2, y_weight)
        result = _rail_vadd(slerp, centre)
        sn = _rail_vnorm(slerp)
        cross = _rail_vcross(sn, _rail_vnorm(_rail_vsub(dp1, dp2)))
        return _rail_vadd(result, _rail_vmul(sn, -x_pos if cross[1] >= 0.0 else x_pos))
    pos_diff = _rail_vsub(dest, origin)
    pos = _rail_vadd(origin, _rail_vmul(pos_diff, y_weight))
    perp = _rail_vnorm(_rail_vcross(pos_diff, [0.0, 1.0, 0.0]))
    return _rail_vadd(pos, _rail_vmul(perp, x_pos))


def decode_text_file(data: bytes) -> list[str]:
    if len(data) < 16:
        return []
    _n_sec, n_str = struct.unpack_from('<HH', data, 0)
    sec_off = struct.unpack_from('<I', data, 12)[0]
    res: list[str] = []
    for i in range(n_str):
        str_off, str_len, _flag = struct.unpack_from('<IHH', data, sec_off + 4 + i * 8)
        chars = list(struct.unpack_from(f'<{str_len}H', data, sec_off + str_off))
        k = chars[-1] ^ 0xFFFF if chars else 0
        out = []
        for c in reversed(chars):
            out.append(c ^ k)
            k = ((k >> 3) | (k << 13)) & 0xFFFF
        out.reverse()
        s = []
        j = 0
        while j < len(out):
            c = out[j]
            if c == 0xFFFF:
                break
            elif c == 0xF000:
                j += 2 + (out[j + 1] if j + 1 < len(out) else 0)
                continue
            elif c == 0xFFFE:
                s.append(' ')
            else:
                s.append(chr(c))
            j += 1
        res.append(''.join(s))
    return res


def parse_ab_props(ab_data: bytes) -> dict[int, bytes]:
    if len(ab_data) < 4 or ab_data[:2] != b'AB':
        return {}
    cnt = struct.unpack_from('<H', ab_data, 2)[0]
    half = cnt >> 1
    offs = [struct.unpack_from('<I', ab_data, 4 + i * 4)[0] for i in range(cnt + 1)]
    res: dict[int, bytes] = {}
    for i in range(half):
        info = ab_data[offs[i]:offs[i + 1]]
        model = ab_data[offs[half + i]:offs[half + i + 1]]
        if len(info) >= 2 and len(model) >= 16 and model[:4] == b'BMD0':
            rid = struct.unpack_from('<H', info, 0)[0]
            res[rid] = bytes(model)
    return res


def decode_script_item(scr_bytes: bytes, script_1based: int, is_hidden: bool = False) -> tuple[int, int] | None:
    """Decode item_id and qty from a B2W2 item-ball (28 00 0c 80) or hidden-item (2a 00 00 80) script."""
    idx = script_1based - 1 if not is_hidden else script_1based
    if idx < 0 or (idx + 1) * 4 > len(scr_bytes):
        return None
    rel = struct.unpack_from('<i', scr_bytes, idx * 4)[0]
    off = idx * 4 + 4 + rel
    if off < 0 or off + 14 > len(scr_bytes):
        return None
    chunk = scr_bytes[off:off + 96]
    # Look for SetVar 0x800C <item> / SetVar 0x800D <qty> (item ball)
    p1 = chunk.find(b'\x28\x00\x0c\x80')
    if p1 != -1 and p1 + 6 <= len(chunk):
        iid = struct.unpack_from('<H', chunk, p1 + 4)[0]
        p2 = chunk.find(b'\x28\x00\x0d\x80')
        qty = struct.unpack_from('<H', chunk, p2 + 4)[0] if (p2 != -1 and p2 + 6 <= len(chunk)) else 1
        return (iid, qty)
    # Look for SetVar 0x8000 <item> / SetVar 0x8001 <qty> (hidden item / gift ball)
    h1 = chunk.find(b'\x2a\x00\x00\x80')
    if h1 != -1 and h1 + 6 <= len(chunk):
        iid = struct.unpack_from('<H', chunk, h1 + 4)[0]
        h2 = chunk.find(b'\x2a\x00\x01\x80')
        qty = struct.unpack_from('<H', chunk, h2 + 4)[0] if (h2 != -1 and h2 + 6 <= len(chunk)) else 1
        return (iid, qty)
    return None


def load_op_fmts() -> dict[int, tuple[str, int]]:
    fc = json.loads(FC_PATH.read_text())
    return command_formats(fc['commands'])


def command_formats(commands):
    af = {'u8': 'B', 's8': 'b', 'u16': 'H', 's16': 'h', 'var': 'H', 'any': 'H', 'u32': 'I', 's32': 'i', 'fx32': 'i'}
    out: dict[int, tuple[str, int]] = {}
    for k, info in commands.items():
        fmt = '<' + ''.join(af.get(a, 'H') for a in info.get('args', []))
        out[int(k)] = (fmt, struct.calcsize(fmt))
    return out


def analyze_script_entry(blob: bytes, entry_1based: int, op_fmts: dict[int, tuple[str, int]], max_sp: int, max_it: int) -> dict:
    idx = entry_1based - 1
    if idx < 0 or (idx + 1) * 4 > len(blob):
        return {}
    rel = struct.unpack_from('<i', blob, idx * 4)[0]
    start = idx * 4 + 4 + rel
    if not (0 <= start < len(blob)):
        return {}
    visited = set()
    q = [(start, {})]
    var_vals: dict[int, set[int]] = defaultdict(set)
    out = {'statics': [], 'gifts': [], 'eggs': [], 'items': [], 'trainers': [], 'heals': False, 'msgs': [], 'warps': []}
    steps = 0
    while q and steps < 1200:
        ip, cur_vars = q.pop(0)
        cur_vars = dict(cur_vars)
        while 0 <= ip + 2 <= len(blob) and steps < 1200:
            state = ip, frozenset(cur_vars.items())
            if state in visited:
                break
            visited.add(state)
            steps += 1
            op = struct.unpack_from('<H', blob, ip)[0]
            if op not in op_fmts:
                break
            fmt, sz = op_fmts[op]
            if ip + 2 + sz > len(blob):
                break
            vals = struct.unpack_from(fmt, blob, ip + 2) if sz else ()
            nip = ip + 2 + sz
            if op in (0x0028, 0x002A):
                var_vals[vals[0]].add(vals[1])
                cur_vars[vals[0]] = vals[1]
            elif op == 0x0029:
                if vals[1] in cur_vars:
                    cur_vars[vals[0]] = cur_vars[vals[1]]
                else:
                    cur_vars.pop(vals[0], None)
            elif op == 0x001C:
                g = vals[0]
                if g in (2801, 2802, 2805, 2806, 2807, 2811):
                    iid = cur_vars.get(0x8000, 0)
                    qty = cur_vars.get(0x8001, 1)
                    if 0 < iid < max_it:
                        out['items'].append((iid, min(max(1, qty), 99)))
                elif g == 7400:
                    iid = cur_vars.get(0x800C, 0)
                    qty = cur_vars.get(0x800D, 1)
                    if 0 < iid < max_it:
                        out['items'].append((iid, min(max(1, qty), 99)))
            elif op == 0x00B5:
                c_it = var_vals[vals[0]] if vals[0] >= 0x4000 else {vals[0]}
                c_qt = var_vals[vals[1]] if vals[1] >= 0x4000 else {vals[1]}
                for iid in sorted(c_it):
                    if 0 < iid < max_it:
                        out['items'].append((iid, min(max(1, max(c_qt) if c_qt else 1), 99)))
            elif op == 0x0174:
                fl_vals = var_vals[vals[2]] if vals[2] >= 0x4000 else {vals[2]}
                if not (fl_vals and all(f & 0x0800 for f in fl_vals)):
                    c_sp = var_vals[vals[0]] if vals[0] >= 0x4000 else {vals[0]}
                    c_lv = var_vals[vals[1]] if vals[1] >= 0x4000 else {vals[1]}
                    for sp in sorted(c_sp):
                        for lv in sorted(c_lv):
                            if 0 < sp < max_sp and 1 <= lv <= 100:
                                out['statics'].append((sp, 0, lv))
            elif op == 0x0297:
                fl_vals = var_vals[vals[3]] if vals[3] >= 0x4000 else {vals[3]}
                if not (fl_vals and all(f & 0x0800 for f in fl_vals)):
                    c_sp = var_vals[vals[0]] if vals[0] >= 0x4000 else {vals[0]}
                    c_lv = var_vals[vals[1]] if vals[1] >= 0x4000 else {vals[1]}
                    c_fm = var_vals[vals[2]] if vals[2] >= 0x4000 else {vals[2]}
                    for sp in sorted(c_sp):
                        for fm in sorted(c_fm):
                            for lv in sorted(c_lv):
                                if 0 < sp < max_sp and 1 <= lv <= 100:
                                    out['statics'].append((sp, fm, lv))
            elif op in (0x010C, 0x010E):
                c_sp = var_vals[vals[1]] if vals[1] >= 0x4000 else {vals[1]}
                c_fm = var_vals[vals[2]] if vals[2] >= 0x4000 else {vals[2]}
                c_lv = var_vals[vals[3]] if vals[3] >= 0x4000 else {vals[3]}
                for sp in sorted(c_sp):
                    for fm in sorted(c_fm):
                        for lv in sorted(c_lv):
                            if 0 < sp < max_sp and 1 <= lv <= 100:
                                out['gifts'].append((sp, fm, lv))
            elif op == 0x010F:
                c_sp = var_vals[vals[1]] if vals[1] >= 0x4000 else {vals[1]}
                for sp in sorted(c_sp):
                    if 0 < sp < max_sp:
                        out['eggs'].append(sp)
            elif op in (0x0085, 0x0086):
                # Tag battles put the player’s ally before the two opponents.
                for tid in (vals[:2] if op == 0x0085 else vals[1:3]):
                    opponent = cur_vars.get(tid, 0) if tid >= 0x4000 else tid
                    if 0 < opponent < 1300 and opponent not in out['trainers']:
                        out['trainers'].append(opponent)
            elif op == 0x0104:
                out['heals'] = True
            elif op in (0x00BE, 0x00BF, 0x00C0, 0x00C1) and vals:
                dzn_w = vals[0]
                if 0 < dzn_w < 2000:
                    out['warps'].append((op, dzn_w))
            elif op in (0x003C, 0x003D):
                if vals[1] < 2000:
                    out['msgs'].append(vals[1])
            elif op in (0x0034, 0x0038):
                if vals[0] < 2000:
                    out['msgs'].append(vals[0])
            if op in (0x001E, 0x0004):
                t = nip + struct.unpack('<i', struct.pack('<I', vals[0]))[0]
                if 0 <= t < len(blob):
                    q.append((t, cur_vars.copy()))
                if op == 0x001E:
                    break
            elif op in (0x001F, 0x0020):
                t = nip + struct.unpack('<i', struct.pack('<I', vals[1]))[0]
                if 0 <= t < len(blob):
                    q.append((t, cur_vars.copy()))
            elif op in (0x0002, 0x0005, 0x001D):
                break
            ip = nip
    return out


# NDS GX display-list command parameter counts (used to lift baked darkness vertex colors in dark gyms like Driftveil 97).
_GX_DL_PARAM_CNT: dict[int, int] = {
    0x00: 0, 0x10: 1, 0x11: 0, 0x12: 1, 0x13: 1, 0x14: 1, 0x15: 0, 0x16: 16,
    0x17: 12, 0x18: 16, 0x19: 12, 0x1A: 9, 0x1B: 3, 0x1C: 3, 0x20: 1, 0x21: 1,
    0x22: 1, 0x23: 2, 0x24: 1, 0x25: 1, 0x26: 1, 0x27: 1, 0x28: 1, 0x29: 1,
    0x2A: 1, 0x2B: 1, 0x30: 1, 0x31: 1, 0x32: 1, 0x33: 1, 0x34: 32, 0x40: 1,
    0x41: 0, 0x50: 1, 0x60: 1, 0x70: 3, 0x71: 2, 0x72: 1,
}

# Exact 3D top-rim parapet polyline (wx, wz) at Y=144.0 extracted from ROM cid=548 (m_dun0809_00_01).
# Game Freak modeled Dragonspiral Tower's exterior as a hollow, roofless south-facing curtain wall
# in front of an open lake chunk (cid=547); capping the interior strictly north of this rim prevents
# lake water from visually slicing through the top of the tower in top-down orthographic renders.
_DRAGONSPIRAL_RIM_WORLD: tuple[tuple[float, float], ...] = (
    (-112.9, 161.0), (-93.1, 163.2), (-72.7, 159.1), (-65.1, 154.0),
    (-69.9, 171.3), (-67.0, 192.3), (-53.9, 217.2), (-31.9, 234.5),
    (-4.7, 241.4), (16.4, 239.2), (18.5, 248.8), (23.6, 264.6),
    (31.9, 278.9), (43.0, 291.2), (56.4, 301.0), (71.5, 307.7),
    (87.7, 311.2), (104.3, 311.2), (120.5, 307.2), (135.6, 301.0),
    (149.0, 291.2), (160.1, 278.9), (168.4, 264.6), (173.5, 248.8),
    (175.2, 232.4), (173.5, 215.9), (169.5, 204.3), (182.3, 195.8),
    (197.6, 176.8), (208.6, 155.1), (214.8, 131.6), (215.3, 113.8),
    (219.1, 118.7), (232.2, 117.8), (243.7, 113.9), (244.8, 103.9),
    (249.8, 116.1), (261.4, 129.1), (277.3, 136.2), (294.8, 136.2),
    (310.7, 129.1), (322.4, 116.1), (327.3, 103.9), (327.8, 90.8),
    (324.6, 78.0),
)


def _lift_bmd_vtx_colors(bmd: bytes, min_rgb: tuple[int, int, int] = (15, 14, 13)) -> bytes:
    """Remap baked 0..31 vertex colors (GX cmd 0x20) to min_rgb..31 so dark gyms stay legible."""
    if len(bmd) < 24 or bmd[:4] != b'BMD0':
        return bmd
    buf = bytearray(bmd)
    bo = struct.unpack_from('<I', buf, 16)[0]
    if bo + 16 > len(buf) or buf[bo:bo + 4] != b'MDL0':
        return bytes(buf)
    off = bo + 8
    eh = struct.unpack_from('<H', buf, off + 6)[0]
    dh = off + eh
    if dh + 8 > len(buf):
        return bytes(buf)
    moff = bo + struct.unpack_from('<I', buf, dh + 4)[0]
    if moff + 16 > len(buf):
        return bytes(buf)
    shp_off = moff + struct.unpack_from('<I', buf, moff + 12)[0]
    if shp_off + 8 > len(buf):
        return bytes(buf)
    scnt = buf[shp_off + 1]
    seh = struct.unpack_from('<H', buf, shp_off + 6)[0]
    sdh = shp_off + seh
    if sdh + 4 > len(buf):
        return bytes(buf)
    sesz = struct.unpack_from('<H', buf, sdh)[0]
    mr, mg, mb = min_rgb
    for si in range(scnt):
        eoff = sdh + 4 + si * sesz
        if eoff + 4 > len(buf):
            break
        so = shp_off + struct.unpack_from('<I', buf, eoff)[0]
        if so + 16 > len(buf):
            continue
        dl_rel, dl_sz = struct.unpack_from('<II', buf, so + 8)
        dl_start = so + dl_rel
        if dl_start + dl_sz > len(buf):
            continue
        p = 0
        while p + 4 <= dl_sz:
            cmds = buf[dl_start + p:dl_start + p + 4]
            p += 4
            for cmd in cmds:
                np = _GX_DL_PARAM_CNT.get(cmd, 0)
                if p + np * 4 > dl_sz:
                    p = dl_sz
                    break
                if cmd == 0x20:
                    c = struct.unpack_from('<I', buf, dl_start + p)[0]
                    r, g, b = c & 31, (c >> 5) & 31, (c >> 10) & 31
                    nr = int(round(mr + (31 - mr) * (r / 31.0)))
                    ng = int(round(mg + (31 - mg) * (g / 31.0)))
                    nb = int(round(mb + (31 - mb) * (b / 31.0)))
                    nc = (nr & 31) | ((ng & 31) << 5) | ((nb & 31) << 10)
                    struct.pack_into('<I', buf, dl_start + p, nc)
                p += np * 4
    return bytes(buf)


_OPELUCID_HERO_HIDE_NODES: frozenset[str] = frozenset({
    'pPlane9', 'pPlane10', 'pPlane11', 'pPlane12', 'pPlane13',
    'sakebi', 'sakebi1', 'shutter',
})
_OPELUCID_EMY_HIDE_NODES: frozenset[str] = frozenset({
    'kakera01', 'kakera02', 'kakera03', 'kakera04', 'kakera05', 'kakera06',
    'kakera07', 'kakera08', 'kakera09', 'kakera010', 'kakera011',
})


def _mask_bmd_nodes(bmd: bytes, hide_nodes: set[str] | frozenset[str]) -> bytes:
    """Set SBC NODE (0x02) visibility to 0 for named VFX/debris nodes in a BMD0 model."""
    if len(bmd) < 24 or bmd[:4] != b'BMD0' or not hide_nodes:
        return bmd
    buf = bytearray(bmd)
    bo = struct.unpack_from('<I', buf, 16)[0]
    if bo + 16 > len(buf) or buf[bo:bo + 4] != b'MDL0':
        return bytes(buf)
    off = bo + 8
    eh = struct.unpack_from('<H', buf, off + 6)[0]
    dh = off + eh
    if dh + 8 > len(buf):
        return bytes(buf)
    moff = bo + struct.unpack_from('<I', buf, dh + 4)[0]
    if moff + 72 > len(buf):
        return bytes(buf)
    sbc_rel, mat_rel = struct.unpack_from('<II', buf, moff + 4)
    nd_off = moff + 64
    cnt = buf[nd_off + 1]
    neh = struct.unpack_from('<H', buf, nd_off + 6)[0]
    ndh = nd_off + neh
    if ndh + 4 > len(buf):
        return bytes(buf)
    nesz = struct.unpack_from('<H', buf, ndh)[0]
    noff = ndh + 4 + cnt * nesz
    if noff + cnt * 16 > len(buf):
        return bytes(buf)
    hide_ids: set[int] = set()
    for i in range(cnt):
        nm = buf[noff + i * 16:noff + (i + 1) * 16].split(b'\x00', 1)[0].decode('latin1')
        if nm in hide_nodes:
            hide_ids.add(i)
    if not hide_ids:
        return bytes(buf)
    sp = moff + sbc_rel
    sbc_end = min(len(buf), moff + mat_rel)
    while sp < sbc_end:
        cmd = buf[sp]
        sp += 1
        op = cmd & 0x1F
        opt = cmd >> 5
        if op == 0x00:
            continue
        if op == 0x01:
            break
        if op == 0x02:
            if sp + 2 > sbc_end:
                break
            if buf[sp] in hide_ids:
                buf[sp + 1] = 0
            sp += 2
        elif op in (0x03, 0x04, 0x05):
            sp += 1
        elif op == 0x06:
            sp += 3 + (1 if (opt & 1) else 0) + (1 if (opt & 2) else 0)
        elif op in (0x07, 0x08):
            sp += 1 + (1 if (opt & 1) else 0) + (1 if (opt & 2) else 0)
        elif op == 0x09:
            if sp + 2 > sbc_end:
                break
            sp += 2 + buf[sp + 1] * 3
        elif op in (0x0C, 0x0D):
            sp += 2
    return bytes(buf)


def _cap_dragonspiral_tower(out_png: Path, job: dict, is_winter: bool = False) -> None:
    """Cap the roofless Dragonspiral Tower facade (zid 206) strictly inside its exact 3D top rim."""
    from PIL import Image, ImageDraw

    im = Image.open(out_png).convert('RGBA')
    w, h = im.size
    w_min_x = float(job['w_min_x'])
    w_min_z = float(job['w_min_z'])
    scale = float(job['scale'])
    tilt = float(job['tilt'])

    def proj(wx: float, wz: float, wy: float = 144.0) -> tuple[float, float]:
        return ((wx - w_min_x) * scale, (wz - w_min_z - tilt * wy) * scale)

    rim_px = [proj(wx, wz, 144.0) for wx, wz in _DRAGONSPIRAL_RIM_WORLD]
    poly_px = [(-24.0, -24.0)] + rim_px + [(rim_px[-1][0], -24.0)]

    mask = Image.new('L', (w, h), 0)
    ImageDraw.Draw(mask).polygon(poly_px, fill=255)

    # Seal any 1-2px water sliver leaking through the backface-culled wall inflection around wx=166..178.
    slit_poly = [
        proj(166.0, 268.0, 144.0),
        proj(178.0, 232.4, 144.0),
        proj(178.0, 198.0, 144.0),
        proj(166.0, 198.0, 144.0),
        proj(166.0, 198.0, -10.0),
        proj(178.0, 232.4, -10.0),
        proj(166.0, 268.0, -10.0),
    ]
    slit_mask = Image.new('L', (w, h), 0)
    ImageDraw.Draw(slit_mask).polygon(slit_poly, fill=255)

    parapet_outer = Image.new('L', (w, h), 0)
    ImageDraw.Draw(parapet_outer).line(rim_px, fill=255, width=10, joint='curve')
    parapet_inner = Image.new('L', (w, h), 0)
    ImageDraw.Draw(parapet_inner).line([(x, y - 5.0) for x, y in rim_px], fill=255, width=3, joint='curve')
    parapet_shadow = Image.new('L', (w, h), 0)
    ImageDraw.Draw(parapet_shadow).line([(x, y - 9.0) for x, y in rim_px], fill=255, width=8, joint='curve')

    cx, cy = proj(96.0, 165.0, 144.0)
    ex, ey = proj(286.0, 96.0, 144.0)
    px_orig = im.load()
    mpx = mask.load()
    sm = slit_mask.load()
    popx = parapet_outer.load()
    pipx = parapet_inner.load()
    pspx = parapet_shadow.load()
    out = im.copy()
    opx = out.load()

    base_r, base_g, base_b = (186.0, 194.0, 200.0) if is_winter else (166.0, 152.0, 131.0)
    slit_col = (158, 166, 174, 255) if is_winter else (146, 134, 114, 255)

    for y in range(h):
        for x in range(w):
            if sm[x, y] > 0 and mpx[x, y] == 0:
                r0, _g0, b0, _a0 = px_orig[x, y]
                if b0 > r0 + 24:
                    opx[x, y] = slit_col
                continue
            if mpx[x, y] == 0:
                continue

            tx, ty = x // 2, y // 2
            dx = x - cx
            dy = (y - cy) * 1.04
            dist = math.hypot(dx, dy)
            ang = math.atan2(dy, dx)
            edist = math.hypot(x - ex, (y - ey) * 1.04)

            ring_mod = dist % 28.0
            if dist < 56.0:
                shade = 1.08 if is_winter else 1.06
                if 52.0 <= dist <= 56.0:
                    shade = 0.72
                elif 48.0 <= dist < 52.0:
                    shade = 1.13
            elif dist < 104.0:
                shade = 0.96
                if 100.0 <= dist <= 104.0:
                    shade = 0.76
                elif 96.0 <= dist < 100.0:
                    shade = 1.08
            else:
                shade = 0.89

            if edist < 34.0:
                shade = 1.02
                if 30.0 <= edist <= 34.0:
                    shade = 0.74
                elif 27.0 <= edist < 30.0:
                    shade = 1.10

            n_sectors = 16 if dist < 56.0 else (24 if dist < 104.0 else 32)
            sec_phase = ((ang + math.pi) / (2.0 * math.pi) * n_sectors) % 1.0
            if dist > 14.0 and (ring_mod < 2.0 or (sec_phase < 0.045 and dist > 20.0)):
                shade *= 0.88

            light = max(0.86, min(1.10, 1.0 + (-dx * 0.00055 - dy * 0.00065)))
            shade *= light

            if popx[x, y] > 0:
                shade = 0.68 if pipx[x, y] > 0 else (1.14 if is_winter else 1.12)
            elif pspx[x, y] > 0:
                shade *= 0.84

            n = (tx * 374761393 + ty * 668265263) ^ (tx * ty * 1274126177)
            n = (n ^ (n >> 13)) * 1274126177
            g_val = (((n ^ (n >> 16)) & 255) / 255.0 - 0.5) * 14.0

            r = int(max(0, min(255, base_r * shade + g_val)))
            g = int(max(0, min(255, base_g * shade + g_val * 0.95)))
            b = int(max(0, min(255, base_b * shade + g_val * 0.85)))
            opx[x, y] = (r, g, b, 255)

    out.convert('RGB').save(out_png)


def clean_dialogue_snippet(raw: str) -> str:
    s = ' '.join(raw.replace('\n', ' ').split()).strip()
    if s.startswith(':'):
        s = s[1:].strip()
    if s.startswith('! '):
        s = s[2:].strip()
    if len(s) > 105:
        s = s[:102].rstrip() + '…'
    return s


def main() -> None:
    rom_path = ROM_PATH
    pins_dump_path: Path | None = None
    only_zids: set[int] | None = None
    argv = sys.argv[1:]
    for ai, arg in enumerate(argv):
        if arg == '--rom' and ai + 1 < len(argv):
            rom_path = Path(argv[ai + 1])
        elif arg == '--pins-dump' and ai + 1 < len(argv):
            pins_dump_path = Path(argv[ai + 1])
        elif arg == '--only-zids' and ai + 1 < len(argv):
            only_zids = {int(x) for x in argv[ai + 1].split(',') if x.strip()}
    MAPS_DIR.mkdir(parents=True, exist_ok=True)
    print(f'[maps] Loading ROM {rom_path}...')
    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
    lut = BB2Lookup(rom)

    zdata = bytes(ndspy.narc.NARC(rom.getFileByName('a/0/1/2')).files[0])
    n_zones = len(zdata) // 48
    area_raw = bytes(rom.getFileByName('a/0/1/3'))
    mat_narc = ndspy.narc.NARC(rom.getFileByName('a/0/0/9'))
    map_narc = ndspy.narc.NARC(rom.getFileByName('a/0/0/8'))
    tex_narc = ndspy.narc.NARC(rom.getFileByName('a/0/1/4'))
    ext_prop_narc = ndspy.narc.NARC(rom.getFileByName('a/2/2/5'))
    ext_ptex_narc = ndspy.narc.NARC(rom.getFileByName('a/1/7/4'))
    int_prop_narc = ndspy.narc.NARC(rom.getFileByName('a/2/2/6'))
    int_ptex_narc = ndspy.narc.NARC(rom.getFileByName('a/1/7/5'))
    ent_narc = ndspy.narc.NARC(rom.getFileByName('a/1/2/6'))
    scr_narc = ndspy.narc.NARC(rom.getFileByName('a/0/5/6'))
    msg_narc = ndspy.narc.NARC(rom.getFileByName('a/0/0/2'))
    t3_narc = ndspy.narc.NARC(rom.getFileByName('a/0/0/3'))
    n091 = ndspy.narc.NARC(rom.getFileByName('a/0/9/1'))
    n092 = ndspy.narc.NARC(rom.getFileByName('a/0/9/2'))
    rail_narc = ndspy.narc.NARC(rom.getFileByName('a/0/7/8'))
    nogrid_narc = ndspy.narc.NARC(rom.getFileByName('a/1/1/0'))
    opelucid_narc = ndspy.narc.NARC(rom.getFileByName('a/1/6/0'))
    n_rail_files = len(rail_narc.files) // 2
    _rail_cache: dict[int, dict | None] = {}
    op_fmts = load_op_fmts()
    pins_only = '--pins-only' in sys.argv

    places = decode_text_file(bytes(msg_narc.files[109]))
    item_names = decode_text_file(bytes(msg_narc.files[64]))
    tr_names_rom = decode_text_file(bytes(msg_narc.files[382])) if 382 < len(msg_narc.files) else []
    tr_classes_rom = decode_text_file(bytes(msg_narc.files[383])) if 383 < len(msg_narc.files) else []

    f1240 = bytes(scr_narc.files[1240])
    f1241 = bytes(scr_narc.files[1241])

    # Load Vol. II trainer JSONs for rich trainer metadata (name, format, moves, items, abilities)
    tr_json_by_id: dict[int, dict] = {}
    for fname in ('trainers_unova.json', 'trainers_johto.json', 'trainers_routes.json'):
        p = REPO / 'data' / 'unwritten' / 'base' / fname
        if p.exists():
            d = json.load(open(p))
            for t in d.get('trainers', []):
                tr_json_by_id[int(t['id'])] = t

    # Load encounters JSON to attach enc_id metadata if present
    enc_data = json.load(open(REPO / 'data' / 'unwritten' / 'base' / 'encounters.json'))
    enc_ids_valid = {int(e['enc_id']) for e in enc_data['locations']}

    # Pre-parse AB prop bundles cache
    ab_cache: dict[tuple[int, int], dict[int, bytes]] = {}

    def get_props(is_ext: int, pb: int) -> dict[int, bytes]:
        key = (is_ext, pb)
        if key not in ab_cache:
            pnarc = ext_prop_narc if is_ext else int_prop_narc
            ab_cache[key] = parse_ab_props(bytes(pnarc.files[pb])) if pb < len(pnarc.files) else {}
        return ab_cache[key]

    def trainer_summary(tid: int) -> dict:
        if tid in tr_json_by_id:
            t = tr_json_by_id[tid]
            bf = t.get('battle_format', 0)
            if isinstance(bf, str):
                bf_lbl = bf.upper()
            else:
                bf_lbl = FMT_NAMES.get(int(bf or 0), 'SINGLE')
            mons = []
            for p in t.get('pokemon', []):
                it = f' @ {p["item"]}' if p.get('item') else ''
                mons.append(f'{p["species"]} Lv{p["level"]}{it}')
            return {
                'id': tid,
                'name': t.get('name') or f'Trainer #{tid}',
                'fmt': bf_lbl,
                'team': ', '.join(mons),
                'ace': max((int(p['level']) for p in t.get('pokemon', [])), default=0),
            }
        # Fallback: decode directly from compiled ROM a/0/9/1 + a/0/9/2
        if tid < len(n091.files) and tid < len(n092.files):
            h = bytes(n091.files[tid])
            p = bytes(n092.files[tid])
            if len(h) >= 4:
                flags, tcls, bfmt, nmon = h[0], h[1], h[2], h[3]
                has_mv = bool(flags & 1)
                has_it = bool(flags & 2)
                esz = 8 + (2 if has_it else 0) + (8 if has_mv else 0)
                mons = []
                ace = 0
                for mi in range(nmon):
                    if (mi + 1) * esz > len(p):
                        break
                    lv = struct.unpack_from('<H', p, mi * esz + 2)[0]
                    sp = struct.unpack_from('<H', p, mi * esz + 4)[0]
                    spn = lut.species_names[sp] if sp < len(lut.species_names) else f'#{sp}'
                    ace = max(ace, lv)
                    mons.append(f'{spn} Lv{lv}')
                tcls_ext = tcls + (256 if len(h) > 16 and (h[16] & 2) else 0)
                cls_nm = tr_classes_rom[tcls_ext] if tcls_ext < len(tr_classes_rom) else (tr_classes_rom[tcls] if tcls < len(tr_classes_rom) else '')
                tr_nm = tr_names_rom[tid] if tid < len(tr_names_rom) else f'#{tid}'
                full_nm = (f'{cls_nm} {tr_nm}'.strip() or f'Trainer #{tid}').replace('⒆⒇', 'Pokémon')
                return {
                    'id': tid,
                    'name': full_nm,
                    'fmt': FMT_NAMES.get(bfmt, 'SINGLE'),
                    'team': ', '.join(mons),
                    'ace': ace,
                }
        return {'id': tid, 'name': f'Trainer #{tid}', 'fmt': 'SINGLE', 'team': '', 'ace': 0}

    hm_analyzer = ZoneHMAnalyzer(rom)

    def _classify_item_pin(ch_id: str, zid: int, gx: float, gz: float, scr: int, orig_kind: str) -> tuple[str, dict]:
        # Castelia Park Pidgeotite (scr 7393) is guarded by 3 Pidgey until Badge #3 (Burgh / Insect Badge)
        if zid == 500 and scr == 7393:
            return 'postgame', {
                'unlock': 'After defeating Burgh (Badge #3 — Insect Badge); 3 Pidgey clear the Poké Ball',
                'sub': 'Guarded by 3 Pidgey until you win Burgh’s Insect Badge!',
            }
        ch_sp = CH_FIRST_SPLIT.get(ch_id, 9)
        if scr in SEASONAL_HM_OVERRIDES:
            hm_req, hm_sp = SEASONAL_HM_OVERRIDES[scr]
        else:
            hm_req, hm_sp = hm_analyzer.required_hm(zid, int(round(gx)), int(round(gz)))
        if hm_req != 'OTHER' and hm_sp > ch_sp:
            # Castelia Sewers lower-canal items are reachable on foot in Autumn/Winter (Drained) OR via Surf in Spring/Summer!
            if zid == 495 and 'Surf' in hm_req:
                return 'later', {
                    'orig_k': orig_kind,
                    'hm': 'Autumn/Winter (Dry) or Surf',
                    'hm_ch': 'Switch Season (SELECT) or Ch. 6 Surf',
                }
            return 'later', {
                'orig_k': orig_kind,
                'hm': hm_req,
                'hm_ch': HM_UNLOCK_CH.get(hm_sp, f'Split {hm_sp}'),
            }
        extra: dict = {}
        if scr == 7004:
            extra['sub'] = 'Autumn only (use SELECT → Season)'
        elif hm_req not in ('NONE', 'OTHER'):
            extra['sub'] = f'Requires {hm_req}'
        return orig_kind, extra

    # Map every rendered zone ID to its guide title & short floor label for intra-dungeon ladders/stairs/holes!
    rendered_zid_to_title: dict[int, str] = {}
    for _ch_id, _specs in CHAPTER_MAP_SPECS:
        for _zid, _title, _sub in _specs:
            rendered_zid_to_title[_zid] = _title

    INTRA_FLOOR_NAMES: dict[int, str] = {
        194: 'Route 6 Entrance',
        200: 'Twist Mountain (Lower Cavern)',
        201: 'Twist Mountain (Middle Cavern)',
        202: 'Twist Mountain (Upper Cavern)',
        204: 'Twist Mountain (Ice Rock Room)',
        205: 'Dragonspiral Tower (1F)',
        207: 'Dragonspiral Tower (1F)',
        228: 'Victory Road (Upper Exit)',
        230: 'Giant Chasm (Entrance)',
        233: 'Giant Chasm (Crater)',
        234: 'Kyurem’s Cave',
        325: 'Wellspring Cave (B1F)',
        334: 'Mistralton Cave (2F)',
        338: 'Celestial Tower (1F)',
        340: 'Celestial Tower (3F)',
        496: 'Sewers Side Room (SW)',
        497: 'Sewers Side Room (SE)',
        498: 'Sewers Side Room (N)',
        499: 'Sewers Side Room (S)',
        507: 'Clay Tunnel (West)',
        531: 'Reversal Mtn (Cave N)',
        532: 'Reversal Mtn (Cave E)',
        534: 'Reversal Mtn (Cave S)',
        535: 'Reversal Mtn (Cave W)',
        536: 'Reversal Mtn (Heatran Room)',
        537: 'Reversal Mtn (Cave N)',
        541: 'Reversal Mtn (Cave W)',
        573: 'Victory Road (Gate)',
        588: 'Victory Road (Badge Gate)',
        590: 'Victory Road (Ruins)',
        591: 'Victory Road (N’s Castle Path)',
        593: 'Victory Road (Upper Cave)',
        595: 'Victory Road (Grove)',
        596: 'Victory Road (Side Cave)',
        621: 'Mt. Silver (3F)',
        1093: 'Burned Tower (B1F)',
        1099: 'Bell Tower (Exterior)',
        1107: 'Sprout Tower (1F)',
        1109: 'Sprout Tower (3F)',
        1114: 'Union Cave (B1F)',
        1115: 'Union Cave (B2F)',
        1208: 'Bell Tower (2F)',
        1239: 'Ice Path (B1F)',
    }

    # Curated building interior titles & floor names (Gyms, landmarks, multi-floor buildings)
    INTERIOR_CURATED_NAMES: dict[int, tuple[str, str]] = {
        # zid: (full_title, short_floor_tab_label) — ONLY ROM-verified names (Gym trainers, place names, text banks)
        436:  ("Aspertia Gym (Lobby)", "Lobby"),
        489:  ("Aspertia Gym (Cheren)", "Arena"),
        455:  ("Virbank Gym (Lobby)", "Lobby"),
        502:  ("Virbank Gym (Roxie)", "Stage"),
        29:   ("Castelia Gym (Burgh)", "Gym"),
        41:   ("Castelia Pokémon Center", "Lobby"),
        43:   ("Studio Castelia", "Gallery"),
        47:   ("GAME FREAK HQ (Lobby)", "Lobby"),
        49:   ("Name Rater & Mr. Lock", "Lobby"),
        50:   ("Name Rater & Mr. Lock (11F)", "11F"),
        51:   ("Route 4 Gate", "Gate"),
        52:   ("Royal Unova", "Deck"),
        53:   ("Café Sonata", "Café"),
        56:   ("Medal Office (Lobby)", "1F"),
        58:   ("Pokémon Fanatic (1F)", "1F"),
        59:   ("Badge Expert (47F)", "47F"),
        252:  ("Skyarrow Bridge Gate", "Gate"),
        42:   ("Passerby Analytics HQ", "HQ"),
        44:   ("Battle Company (Lobby)", "Lobby"),
        45:   ("Battle Company (47F)", "47F"),
        46:   ("Battle Company (Upper Floor)", "Upper"),
        48:   ("GAME FREAK HQ (22F)", "22F"),
        57:   ("Medal Office (2F)", "2F"),
        63:   ("Nimbasa Gym (Elesa)", "Gym"),
        97:   ("Driftveil Gym (Clay)", "Underground"),
        98:   ("Driftveil Gym (Lobby)", "Lobby"),
        108:  ("Mistralton Gym (Skyla)", "Gym"),
        121:  ("Opelucid Gym (Drayden)", "Gym"),
        207:  ("Dragonspiral Tower (1F)", "1F"),
        208:  ("Dragonspiral Tower (2F)", "2F"),
        209:  ("Dragonspiral Tower (3F)", "3F"),
        210:  ("Dragonspiral Tower (4F)", "4F"),
        211:  ("Dragonspiral Tower (5F)", "5F"),
        212:  ("Dragonspiral Tower (6F)", "6F"),
        213:  ("Dragonspiral Tower (7F)", "7F"),
        473:  ("Humilau Gym (Marlon)", "Gym"),
        1076: ("Olivine Gym (Jasmine)", "Gym"),
        1087: ("Cianwood Gym (Chuck)", "Gym"),
        1098: ("Ecruteak Gym (Morty)", "Gym"),
        1100: ("Kimono Dance Theater", "Theater"),
        1110: ("Violet Gym (1F Lift)", "1F Lift"),
        1111: ("Violet Gym (Falkner)", "2F Sky-Walk"),
        1125: ("Azalea Gym (Lobby)", "Lobby"),
        1126: ("Azalea Gym (Bugsy)", "Arena"),
        1138: ("Goldenrod Dept. Store (1F)", "1F"),
        1139: ("Goldenrod Dept. Store (2F)", "2F"),
        1140: ("Goldenrod Dept. Store (3F)", "3F"),
        1141: ("Goldenrod Dept. Store (4F)", "4F"),
        1142: ("Goldenrod Dept. Store (5F)", "5F"),
        1143: ("Goldenrod Dept. Store (Rooftop)", "Roof"),
        1146: ("Goldenrod Gym (Whitney)", "Gym"),
        1162: ("Mahogany Gym (Lobby)", "Lobby"),
        1163: ("Mahogany Gym (2F)", "2F"),
        1164: ("Mahogany Gym (Pryce)", "Arena"),
        1172: ("Blackthorn Gym (Clair)", "Gym"),
        1198: ("Indigo Plateau (Lobby)", "Lobby"),
        1199: ("Indigo Plateau \u2014 Will's Room", "Will"),
        1200: ("Indigo Plateau \u2014 Koga's Room", "Koga"),
        1201: ("Indigo Plateau \u2014 Bruno's Room", "Bruno"),
        1202: ("Indigo Plateau \u2014 Karen's Room", "Karen"),
    }

    # Doors absent from the outgoing warp table and script-only elevator floors.
    EXTRA_INTERIOR_EDGES: dict[int, list[int]] = {
        # Castelia's waterfront has no outbound warp table. Its buildings
        # link back to zone 28, and the cruise and elevators use scripts.
        28: [41, 42, 44, 52, 252],
        47: [48],
        49: [50],
        56: [57],
        58: [59],
        44: [45, 46],   # Battle Company lobby -> elevator floors (text bank: "Battle Company")
        45: [44, 46],
        46: [44, 45],
        98: [97],       # Driftveil Gym lobby elevator -> underground conveyor arena
        97: [98],
        209: [208, 210],  # Dragonspiral Tower 3F rail warps -> 2F & 4F
        211: [210, 212],  # Dragonspiral Tower 5F rail warps -> 4F & 6F
        1110: [1111],   # Violet Gym 1F lift -> 2F sky-walk arena
        1111: [1110],
    }

    GYM_BOSS_ANCHORS: dict[int, str] = {
        436: 'boss-cheren', 489: 'boss-cheren',
        455: 'boss-roxie',  502: 'boss-roxie',
        29:  'boss-burgh',
        63:  'boss-elesa',
        97:  'boss-clay',   98:  'boss-clay',
        108: 'boss-skyla',
        121: 'boss-drayden',
        473: 'boss-marlon',
        1087: 'boss-chuck',
        1076: 'boss-jasmine',
        1098: 'boss-morty',
        1110: 'boss-falkner', 1111: 'boss-falkner',
        1125: 'boss-bugsy', 1126: 'boss-bugsy',
        1146: 'boss-whitney',
        1162: 'boss-pryce', 1163: 'boss-pryce',
        1172: 'boss-clair',
    }

    # Discover all meaningful building interior zones reachable from rendered cities/routes/dungeons!
    _castelia_roots: dict[int, tuple[str, str]] = {}
    for _cz in range(28, 41):
        _ca = struct.unpack_from('<H', zdata, _cz * 48 + 2)[0]
        if _ca * 10 + 10 <= len(area_raw) and struct.unpack_from('<HHHB', area_raw, _ca * 10)[3]:
            _castelia_roots[_cz] = ('ch-3', 'Castelia City')
    _ext_root_meta: dict[int, tuple[str, str]] = {}
    for _ch_i, _specs_i in CHAPTER_MAP_SPECS:
        for _zi, _ti, _si in _specs_i:
            _ext_root_meta[_zi] = (_ch_i, _ti)
    for _cz, _cm in _castelia_roots.items():
        _ext_root_meta.setdefault(_cz, _cm)

    def _zone_entity_id(z: int) -> int:
        """Return the a/1/2/6 entity file id for a zone, applying known stub overrides."""
        if z in ZONE_ENTITY_OVERRIDES:
            return ZONE_ENTITY_OVERRIDES[z]
        if z >= n_zones:
            return 0xFFFF
        return struct.unpack_from('<H', zdata, z * 48 + 22)[0]

    ZONE_RAIL_OVERRIDES: dict[int, int] = {
        209: 13,  # Dragonspiral Tower 3F
        211: 14,  # Dragonspiral Tower 5F
    }

    def _zone_rail(z: int) -> dict | None:
        """Return the parsed RailSystem file for a nogrid zone, if it has one."""
        if z >= n_zones:
            return None
        if z in ZONE_RAIL_OVERRIDES:
            rail_id = ZONE_RAIL_OVERRIDES[z]
        else:
            nogrid_id = struct.unpack_from('<H', zdata, z * 48 + 44)[0]
            if nogrid_id >= len(nogrid_narc.files):
                return None
            rail_id = struct.unpack_from('<H', bytes(nogrid_narc.files[nogrid_id]), 0)[0]
        if rail_id == 0xFFFF or rail_id >= n_rail_files:
            return None
        if rail_id not in _rail_cache:
            tm_id = n_rail_files + rail_id
            if tm_id >= len(rail_narc.files):
                _rail_cache[rail_id] = None
            else:
                _rail_cache[rail_id] = _parse_rail_file(bytes(rail_narc.files[rail_id]), bytes(rail_narc.files[tm_id]))
        return _rail_cache[rail_id]

    def _rail_tile(z: int, line_id: int, front: float, side: float) -> tuple[float, float, float] | None:
        """Convert a nogrid rail entity/warp into guide tile coords (gx, gz, gy)."""
        rail = _zone_rail(z)
        if not rail:
            return None
        world = _rail_world_pos(rail, int(line_id), float(front), float(side))
        if world is None:
            return None
        # Rail world is 0–512; guide tiles use gx = world/16 - 0.5.
        return (world[0] / 16.0 - 0.5, world[2] / 16.0 - 0.5, float(world[1]))

    def _gear_station_rail_tile(line_id: int, front: float, side: float) -> tuple[float, float, float] | None:
        """Convert a Gear Station rail warp into guide tile coords (gx, gz, gy)."""
        return _rail_tile(66, line_id, front, side)

    def _quick_scan_zone(z: int) -> dict:
        out = {'tr': 0, 'tr_names': [], 'it': [], 'hi': [], 'gf': 0, 'st': 0, 'heal': False, 'center': False, 'gate': False, 'warps': [], 'is_ext': False, 'pname': '', 'renderable': False}
        if z >= n_zones:
            return out
        rec_z = zdata[z * 48:(z + 1) * 48]
        a_id, m_id, s_id = struct.unpack_from('<HHH', rec_z, 2)
        e_id = _zone_entity_id(z)
        p_id = struct.unpack_from('<H', rec_z, 26)[0] & 0x3FF
        out['pname'] = places[p_id] if p_id < len(places) else ''
        # Standard gate tileset, named gates, and the Driftveil and Route 35 checkpoints.
        out['gate'] = a_id == 316 or out['pname'].endswith(' Gate') or z in (106, 1130)
        if a_id * 10 + 10 <= len(area_raw):
            _, _, _, ext_b = struct.unpack_from('<HHHB', area_raw, a_id * 10)
            out['is_ext'] = bool(ext_b)
        if m_id < len(mat_narc.files):
            md_z = bytes(mat_narc.files[m_id])
            if len(md_z) >= 8:
                hh_z, mw_z, mh_z = struct.unpack_from('<IHH', md_z, 0)
                nc_z = mw_z * mh_z
                cids_z = struct.unpack_from(f'<{nc_z}I', md_z, 8)
                zids_z = struct.unpack_from(f'<{nc_z}I', md_z, 8 + nc_z * 4) if hh_z else [z] * nc_z
                for ci_z, cid_z in enumerate(cids_z):
                    if cid_z != 0xFFFFFFFF and cid_z < len(map_narc.files) and (not hh_z or zids_z[ci_z] == z):
                        out['renderable'] = True
                        break
        if e_id >= len(ent_narc.files):
            return out
        ed_z = bytes(ent_narc.files[e_id])
        if len(ed_z) < 8:
            return out
        nb_z, nn_z, nw_z, _nt_z = ed_z[4], ed_z[5], ed_z[6], ed_z[7]
        zscr_z = bytes(scr_narc.files[s_id]) if s_id < len(scr_narc.files) else b''
        p_z = 8
        for _ in range(nb_z):
            if p_z + 20 > len(ed_z):
                break
            b_scr, b_cond, _, b_isr, _ = BG_STRUCT.unpack_from(ed_z, p_z)
            p_z += 20
            if not b_isr and b_cond == 2 and b_scr >= 8000:
                dec_b = decode_script_item(f1241, b_scr - 8000, is_hidden=True)
                if dec_b:
                    out['hi'].append(item_names[dec_b[0]] if dec_b[0] < len(item_names) else f'Item #{dec_b[0]}')
        seen_t_z = set()
        for _ in range(nn_z):
            if p_z + 36 > len(ed_z):
                break
            _, n_mod, _, _, _, n_scr, _, _, _, _, _, _, n_isr, _ = NPC_STRUCT.unpack_from(ed_z, p_z)
            p_z += 36
            if n_isr:
                continue
            # Both regions use the shared nurse script, outside the local script table.
            if n_scr == 2100:
                out['center'] = True
            if 3000 <= n_scr < 7000:
                tid_z = n_scr - (5000 if n_scr >= 5000 else 3000)
                if tid_z not in seen_t_z:
                    seen_t_z.add(tid_z)
                    out['tr'] += 1
                    out['tr_names'].append(trainer_summary(tid_z)['name'])
            elif n_mod == 110:
                dec_n = decode_script_item(f1240, n_scr - 7000 + 1, is_hidden=False) if 7000 <= n_scr < 8000 else (
                    decode_script_item(zscr_z, n_scr, is_hidden=False) if 1 <= n_scr < 2000 and zscr_z else None
                )
                if dec_n:
                    out['it'].append(item_names[dec_n[0]] if dec_n[0] < len(item_names) else f'Item #{dec_n[0]}')
            elif 1 <= n_scr < 2000 and zscr_z:
                inf_n = analyze_script_entry(zscr_z, n_scr, op_fmts, len(lut.species_names), len(item_names))
                if inf_n:
                    for tid_n in sorted(set(inf_n['trainers'])):
                        if tid_n not in seen_t_z:
                            seen_t_z.add(tid_n)
                            out['tr'] += 1
                            out['tr_names'].append(trainer_summary(tid_n)['name'])
                    for iid_n, _ in inf_n['items']:
                        if iid_n:
                            out['it'].append(item_names[iid_n] if iid_n < len(item_names) else f'Item #{iid_n}')
                    if inf_n['gifts'] or inf_n['eggs']:
                        out['gf'] += 1
                    if inf_n['statics']:
                        out['st'] += 1
                    if inf_n['heals']:
                        out['heal'] = True
        for _ in range(nw_z):
            if p_z + 20 > len(ed_z):
                break
            dzn_z, _, _, _, w_isr, w_u = WARP_STRUCT.unpack_from(ed_z, p_z)
            p_z += 20
            if w_isr or dzn_z == 0xFFFF or dzn_z >= n_zones or dzn_z == z:
                continue
            wxp_z, _, wzp_z = struct.unpack_from('<3H', w_u, 0)
            if wxp_z == 0 and wzp_z >= 60000:
                continue
            out['warps'].append(dzn_z)
        for ex_dzn in EXTRA_INTERIOR_EDGES.get(z, ()):
            if ex_dzn not in out['warps']:
                out['warps'].append(ex_dzn)
        return out

    def _is_named_gate(sc: dict) -> bool:
        """Route/city Gate buildings players walk through — open as interior modals, not far-side warps."""
        # Word-boundary match so "Plasma Frigate" never counts as a Gate.
        return bool(re.search(r'\bgate\b', str(sc.get('pname') or ''), re.I))

    def _is_connector(sc: dict) -> bool:
        # Pass-through tunnels linking two outdoor maps stay regular route warps (never modals).
        # Named Gate buildings are exempt — they get full interior maps (clerks, items, exits).
        if _is_named_gate(sc):
            return False
        _tg = set()
        for _w in sc['warps']:
            if _w in _ext_root_meta:
                _tg.add(32 if _w in _castelia_roots else _w)
        return len(_tg) >= 2

    _int_parent: dict[int, tuple[int, int, int]] = {}  # zid -> (immediate_parent, root_ext_zid, depth)
    _int_entry_root: dict[int, int] = {}  # zid -> top-level depth-1 building entry zid
    _int_scans: dict[int, dict] = {}
    _int_q: deque[tuple[int, int, int, int]] = deque()
    for _rz in sorted(_ext_root_meta):
        _rsc = _quick_scan_zone(_rz)
        for _dzn in dict.fromkeys(_rsc['warps']):
            if _dzn in _ext_root_meta or _dzn in _int_parent:
                continue
            _dsc = _quick_scan_zone(_dzn)
            if not _dsc['renderable']:
                continue
            if _dsc['is_ext'] and _dzn not in INTERIOR_CURATED_NAMES:
                continue
            if _dzn not in INTERIOR_CURATED_NAMES and _is_connector(_dsc):
                continue
            _int_scans[_dzn] = _dsc
            _canon_root = 32 if _rz in _castelia_roots else _rz
            _int_parent[_dzn] = (_canon_root, _canon_root, 1)
            _int_entry_root[_dzn] = _dzn
            _int_q.append((_dzn, _canon_root, _dzn, 1))

    while _int_q:
        _cz, _root_z, _entry_z, _dep = _int_q.popleft()
        if _dep >= 7:
            continue
        _csc = _int_scans[_cz]
        for _dzn in dict.fromkeys(_csc['warps']):
            if _dzn in _ext_root_meta or _dzn in _int_parent:
                continue
            _dsc = _quick_scan_zone(_dzn)
            if not _dsc['renderable']:
                continue
            if _dsc['is_ext'] and _dzn not in INTERIOR_CURATED_NAMES:
                continue
            if _dzn not in INTERIOR_CURATED_NAMES and _is_connector(_dsc):
                continue
            _int_scans[_dzn] = _dsc
            _int_parent[_dzn] = (_cz, _root_z, _dep + 1)
            _int_entry_root[_dzn] = _entry_z
            _int_q.append((_dzn, _root_z, _entry_z, _dep + 1))

    # Even rooms without collectible pins (homes, Centers, gates) are explorable.
    _building_groups: dict[int, list[int]] = defaultdict(list)
    for _iz in sorted(_int_scans, key=lambda z: (_int_parent[z][2], z)):
        _building_groups[_int_entry_root[_iz]].append(_iz)

    interior_meta_by_zid: dict[int, dict] = {}
    _used_lbls_by_root: dict[int, set[str]] = defaultdict(set)

    def _summarize_pois(zids_list: list[int]) -> str:
        t_tot = sum(_int_scans[z]['tr'] for z in zids_list if z in _int_scans)
        i_tot = sum(len(_int_scans[z]['it']) + len(_int_scans[z]['hi']) for z in zids_list if z in _int_scans)
        g_tot = sum(_int_scans[z]['gf'] + _int_scans[z]['st'] for z in zids_list if z in _int_scans)
        parts = []
        if t_tot:
            parts.append(f'{t_tot} Trainer{"s" if t_tot != 1 else ""}')
        if i_tot:
            parts.append(f'{i_tot} Item{"s" if i_tot != 1 else ""}')
        if g_tot:
            parts.append(f'{g_tot} Special')
        if len(zids_list) > 1:
            parts.append(f'{len(zids_list)} Floors')
        return ' · '.join(parts)

    for _entry_z, _grp_zids in sorted(_building_groups.items()):
        _par0, _root_z, _ = _int_parent[_entry_z]
        _rch, _rtitle = _ext_root_meta.get(_root_z, ('ch-1', 'Unova'))
        _rbase = _rtitle.split('(', 1)[0].split('—', 1)[0].strip()
        # Pick clean base name for the building
        if _entry_z in INTERIOR_CURATED_NAMES:
            _b_base = INTERIOR_CURATED_NAMES[_entry_z][0].split('(', 1)[0].strip()
        elif _entry_z in INTRA_FLOOR_NAMES:
            _b_base = INTRA_FLOOR_NAMES[_entry_z]
            _used_lbls_by_root[_root_z].add(_b_base.lower())
        else:
            _esc = _int_scans[_entry_z]
            _epn = _esc['pname']
            _all_tr = sum(_int_scans[z]['tr'] for z in _grp_zids)
            _all_it = [it for z in _grp_zids for it in (_int_scans[z]['it'] + _int_scans[z]['hi'])]
            _all_gf = sum(_int_scans[z]['gf'] + _int_scans[z]['st'] for z in _grp_zids)
            _is_settlement = any(k in _rtitle.lower() for k in (
                'city', 'town', 'village', 'plateau', 'route', 'resort', 'mall', 'bay', 'ranch',
                'studios', 'avenue', 'park', 'pwt', 'laboratory', 'lab', 'house',
            ))
            # Dominant trainer class across all floors (e.g. 'Team Flare Grunt' -> hideout)
            _cls_cnt: dict[str, int] = defaultdict(int)
            for _gz in _grp_zids:
                for _tn in _int_scans[_gz]['tr_names']:
                    _parts_tn = str(_tn).split()
                    if len(_parts_tn) >= 2:
                        _cls_cnt[' '.join(_parts_tn[:-1])] += 1
            _top_cls = max(_cls_cnt.items(), key=lambda kv: kv[1]) if _cls_cnt else ('', 0)
            if _esc['center']:
                _b_base = 'Pokémon Center'
            elif _esc['gate']:
                _b_base = _epn if _epn.endswith(' Gate') else 'Route Gate'
            elif _esc['heal'] and not _all_tr:
                _b_base = 'Rest House'
            elif _epn and _epn.lower() != _rbase.lower() and not _epn.startswith('－'):
                _b_base = _epn
            elif not _is_settlement:
                _b_base = f'{_rbase} — Inner Area'
            elif _top_cls[1] >= 3 and 'grunt' in _top_cls[0].lower():
                _b_base = f'{_top_cls[0].rsplit(" ", 1)[0]} Hideout'
            elif _all_tr > 0:
                _b_base = 'Battle House'
            elif _all_gf > 0:
                _b_base = 'Gift House'
            elif _all_it:
                _first_it = _all_it[0]
                if len(_first_it) <= 15:
                    _b_base = f'House ({_first_it})'
                else:
                    _b_base = 'Item House'
            else:
                _b_base = 'Building'
            # Disambiguate duplicate generic names in the same city/route
            _cand = _b_base
            _suf_n = 2
            while _cand.lower() in _used_lbls_by_root[_root_z]:
                _cand = f'{_b_base} #{_suf_n}'
                _suf_n += 1
            _b_base = _cand
            _used_lbls_by_root[_root_z].add(_b_base.lower())

        # Assign per-floor titles & tab labels
        _floors_meta: list[dict] = []
        _seen_fl_lbls: dict[str, int] = defaultdict(int)
        for _fi, _fz in enumerate(_grp_zids):
            if _fz in INTERIOR_CURATED_NAMES:
                _ftitle, _flbl = INTERIOR_CURATED_NAMES[_fz]
            elif _fz in INTRA_FLOOR_NAMES and len(_grp_zids) > 1:
                _ftitle = INTRA_FLOOR_NAMES[_fz]
                _m_fl = re.search(r'\(([^)]+)\)\s*$', _ftitle)
                _flbl = (_m_fl.group(1) if _m_fl else _ftitle).replace(' Cavern', '')
            else:
                _fdep = _int_parent[_fz][2]
                _flbl = f'{_fdep}F' if len(_grp_zids) > 1 else 'Interior'
                _seen_fl_lbls[_flbl] += 1
                if _seen_fl_lbls[_flbl] > 1:
                    _flbl = f'{_flbl}-{chr(64 + _seen_fl_lbls[_flbl])}'
                _ftitle = f'{_b_base} ({_flbl})' if len(_grp_zids) > 1 else _b_base
            _floors_meta.append({'z': _fz, 'l': _flbl, 't': _ftitle})

        _grp_poi_sub = _summarize_pois(_grp_zids)
        if _int_scans[_entry_z]['gate']:
            sides = dict.fromkeys(_ext_root_meta[z][1] for z in _int_scans[_entry_z]['warps'] if z in _ext_root_meta)
            _grp_poi_sub = ' · '.join(filter(None, (' ↔ '.join(sides), _grp_poi_sub)))
        for _fm in _floors_meta:
            _fz = _fm['z']
            _is_gym = _fz in GYM_BOSS_ANCHORS or _entry_z in GYM_BOSS_ANCHORS
            _is_gate_bldg = bool(re.search(r'\bgate\b', _b_base, re.I))
            _is_cave_area = not any(k in _rtitle.lower() for k in (
                'city', 'town', 'village', 'plateau', 'route', 'resort', 'mall', 'bay', 'ranch',
                'studios', 'avenue', 'park', 'pwt', 'laboratory', 'lab', 'house',
            ))
            _door_ico = (
                '🏛' if _is_gym else
                ('🚪' if _is_gate_bldg else
                 ('🪜' if _is_cave_area else '🏠'))
            )
            _door_lbl = f'{_door_ico} {_b_base}'
            interior_meta_by_zid[_fz] = {
                'ch': _rch,
                'title': _fm['t'],
                'base_name': _b_base,
                'door_label': _door_lbl,
                'floor_label': _fm['l'],
                'parent_zid': _root_z,
                'parent_title': _rtitle,
                'entry_zid': _entry_z,
                'floors': [{'z': x['z'], 'l': x['l']} for x in _floors_meta] if len(_floors_meta) > 1 else [],
                'boss_anchor': GYM_BOSS_ANCHORS.get(_fz) or GYM_BOSS_ANCHORS.get(_entry_z) or '',
                'group_sub': _grp_poi_sub,
                'self_sub': _summarize_pois([_fz]),
                'is_gym': _is_gym,
            }

    print(f'[maps] Discovered {len(interior_meta_by_zid)} building interior zones across {len(_building_groups)} buildings')

    def _short_floor_label(src_title: str, dst_zid: int, fallback_dpname: str) -> str:
        dst_full = rendered_zid_to_title.get(dst_zid) or INTRA_FLOOR_NAMES.get(dst_zid) or fallback_dpname
        # If both share the same dungeon prefix (e.g. "Johto Victory Road (3F)" -> "Johto Victory Road (2F)"),
        # keep the crisp parenthesized floor tag ("2F", "B1F", "Inner") so ladder badges stay compact & readable!
        if '(' in src_title and '(' in dst_full:
            spfx = src_title.split('(', 1)[0].strip()
            dpfx, dtag = dst_full.split('(', 1)
            if spfx.lower() == dpfx.strip().lower():
                return dtag.rstrip(')').strip()
        return dst_full

    # Pre-scan reciprocal warp pairs between rendered dungeon floors so multiple ladders between
    # the exact same two floors (e.g. Johto Victory Road 2F <-> 3F, Chargestone 1F <-> B1F) get
    # matching pair letters (A), (B), (C), (D) on BOTH floors!
    def _entity_warp_dests(z: int) -> list[int]:
        """Return active warp destination zone ids for a zone (honoring entity overrides)."""
        _eid = _zone_entity_id(z)
        if _eid >= len(ent_narc.files):
            return []
        _ed = bytes(ent_narc.files[_eid])
        if len(_ed) < 8:
            return []
        _nb, _nn, _nw, _nt = _ed[4], _ed[5], _ed[6], _ed[7]
        _pos = 8 + _nb * 20 + _nn * 36
        dests: list[int] = []
        for _ in range(_nw):
            if _pos + 20 > len(_ed):
                break
            _dzn, _dwp, _u4, _tr, _isr, _u = WARP_STRUCT.unpack_from(_ed, _pos)
            _pos += 20
            if _dzn == 0xFFFF or _dzn >= n_zones or _dzn == z:
                continue
            # Marine Tube is a rail-only connector between the Undella and Humilau gates.
            if _isr and z != 464:
                continue
            dests.append(_dzn)
        return dests

    def _resolve_warp_destination(src_zid: int, dzn: int) -> tuple[int, str] | None:
        """Map a raw warp dest to a rendered guide target (1–2 hops through connectors)."""
        if dzn in rendered_zid_to_title:
            return dzn, rendered_zid_to_title[dzn]
        if dzn in CONNECTOR_WARP_REDIRECT:
            rd_z, rd_lbl = CONNECTOR_WARP_REDIRECT[dzn]
            if rd_z != src_zid and rd_z in rendered_zid_to_title:
                return rd_z, rendered_zid_to_title.get(rd_z, rd_lbl)
            if rd_z != src_zid:
                return rd_z, rd_lbl
        # 2-hop through unrendered connectors (cave mouth shells, gates, etc.)
        for d2 in _entity_warp_dests(dzn):
            if d2 == src_zid:
                continue
            if d2 in rendered_zid_to_title:
                return d2, rendered_zid_to_title[d2]
            if d2 in CONNECTOR_WARP_REDIRECT:
                rd_z, rd_lbl = CONNECTOR_WARP_REDIRECT[d2]
                if rd_z != src_zid and rd_z in rendered_zid_to_title:
                    return rd_z, rendered_zid_to_title.get(rd_z, rd_lbl)
        return None

    _raw_warps_by_zid: dict[int, list[tuple[int, int, int, float, float]]] = {}
    for _rzid in rendered_zid_to_title:
        if _rzid >= n_zones:
            continue
        _ent_id = _zone_entity_id(_rzid)
        if _ent_id >= len(ent_narc.files):
            continue
        _ed = bytes(ent_narc.files[_ent_id])
        if len(_ed) < 8:
            continue
        _nb, _nn, _nw, _nt = _ed[4], _ed[5], _ed[6], _ed[7]
        _pos = 8 + _nb * 20 + _nn * 36
        _wlist = []
        for _wi in range(_nw):
            if _pos + 20 > len(_ed):
                break
            _dzn, _dwp, _u4, _tr, _isr, _u = WARP_STRUCT.unpack_from(_ed, _pos)
            _pos += 20
            if _isr or _dzn == 0xFFFF or _dzn >= n_zones:
                continue
            _wxp, _wyp, _wzp = struct.unpack_from('<3H', _u, 0)
            _wlist.append((_wi, _dzn, _dwp, _wxp / 16.0 - 0.5, _wzp / 16.0 - 0.5))
        _raw_warps_by_zid[_rzid] = _wlist

    # Map (src_zid, warp_idx) -> pair letter ('A', 'B', ...) when two zones have >= 2 distinct connections
    warp_pair_letter: dict[tuple[int, int], str] = {}
    _pair_groups: dict[tuple[int, int], list[tuple[int, int, int, int]]] = defaultdict(list)
    for _sz, _wlist in _raw_warps_by_zid.items():
        for _wi, _dz, _dwp, _wx, _wz in _wlist:
            if _dz == _sz or _dz not in rendered_zid_to_title:
                continue
            _spid = struct.unpack_from('<H', zdata, _sz * 48 + 26)[0] & 0x3FF
            _dpid = struct.unpack_from('<H', zdata, _dz * 48 + 26)[0] & 0x3FF
            if _spid != _dpid:
                continue
            _lo, _hi = min(_sz, _dz), max(_sz, _dz)
            # Identify canonical warp index on the _lo side!
            if _sz == _lo:
                _pair_groups[(_lo, _hi)].append((_wi, _sz, _wi, _dwp))
            else:
                _pair_groups[(_lo, _hi)].append((_dwp, _sz, _wi, _dwp))
    for (_lo, _hi), _items in _pair_groups.items():
        # Cluster _lo warp indices that sit within 3 tiles of each other on _lo (double-tile ladders!)
        _lo_coords = {wi: (wx, wz) for wi, dz, _dw, wx, wz in _raw_warps_by_zid.get(_lo, []) if dz == _hi}
        _lo_clusters: list[set[int]] = []
        for _lwi in sorted(_lo_coords):
            _lx, _lz = _lo_coords[_lwi]
            _placed = False
            for _cl in _lo_clusters:
                _rwi = next(iter(_cl))
                _rx, _rz = _lo_coords[_rwi]
                if abs(_lx - _rx) <= 3.0 and abs(_lz - _rz) <= 3.0:
                    _cl.add(_lwi)
                    _placed = True
                    break
            if not _placed:
                _lo_clusters.append({_lwi})
        if len(_lo_clusters) >= 2:
            _lwi_to_letter: dict[int, str] = {}
            for _ci, _cl in enumerate(_lo_clusters):
                _ltr = chr(ord('A') + _ci)
                for _lwi in _cl:
                    _lwi_to_letter[_lwi] = _ltr
            for _lwi_ref, _sz, _wi, _dwp in _items:
                if _lwi_ref in _lwi_to_letter:
                    warp_pair_letter[(_sz, _wi)] = _lwi_to_letter[_lwi_ref]

    def prepare_zone_job(ch_id: str, zid: int, title: str, subtitle: str, is_interior_modal: bool = False) -> dict | None:
        if zid >= n_zones:
            return None
        rec = zdata[zid * 48:(zid + 1) * 48]
        area_id, mat_id, scr_id = struct.unpack_from('<HHH', rec, 2)
        vspecs = ZONE_VARIANT_SPECS.get(zid)
        if vspecs:
            # Use variant 0 as primary matrix/area (e.g. Castelia Sewers mat 292 Drained!)
            mat_id = vspecs[0][2]
            area_id = area_id + vspecs[0][3]
        txt_id = struct.unpack_from('<H', rec, 10)[0]
        enc_raw = struct.unpack_from('<H', rec, 20)[0]
        ent_id = _zone_entity_id(zid)
        zone_txt = decode_text_file(bytes(t3_narc.files[txt_id])) if txt_id < len(t3_narc.files) else []
        enc_id = enc_raw & 0x1FFF
        has_enc = enc_id in enc_ids_valid
        pname_id = struct.unpack_from('<H', rec, 26)[0] & 0x3FF
        pname = places[pname_id] if pname_id < len(places) else title

        if area_id * 10 + 10 > len(area_raw) or mat_id >= len(mat_narc.files):
            return None
        _prop_b, tex_id, _, is_ext = struct.unpack_from('<HHHB', area_raw, area_id * 10)
        md = bytes(mat_narc.files[mat_id])
        if len(md) < 8:
            return None
        hh, mw, mh = struct.unpack_from('<IHH', md, 0)
        nc = mw * mh
        cids = struct.unpack_from(f'<{nc}I', md, 8)
        zids = struct.unpack_from(f'<{nc}I', md, 8 + nc * 4) if hh else [zid] * nc

        target_cells = []
        cell_set: set[tuple[int, int]] = set()
        own_grid: dict[tuple[int, int], int] = {}
        land_xs, land_zs = [], []
        water_xs, water_zs = [], []
        ch_x_min, ch_x_max, ch_z_min, ch_z_max = 10**9, -10**9, 10**9, -10**9

        for z in range(mh):
            for x in range(mw):
                idx = z * mw + x
                cid = cids[idx]
                if cid == 0xFFFFFFFF or cid >= len(map_narc.files):
                    continue
                if hh and zids[idx] != zid:
                    continue
                target_cells.append((x, z, cid))
                cell_set.add((x, z))
                ch_x_min = min(ch_x_min, x * 32)
                ch_x_max = max(ch_x_max, x * 32 + 31)
                ch_z_min = min(ch_z_min, z * 32)
                ch_z_max = max(ch_z_max, z * 32 + 31)
                _parse_chunk_flags(bytes(map_narc.files[cid]), x, z, own_grid)

        if not target_cells:
            return None

        for (gx, gz), flags in own_grid.items():
            if (flags & 0x00010000) == 0:
                if (flags & 0xFF) in _WATER_BEHS:
                    water_xs.append(gx); water_zs.append(gz)
                else:
                    land_xs.append(gx); land_zs.append(gz)

        # Fallback bounds from all walkable tiles (overridden below by exact player-reachable BFS!)
        tot_walk = len(land_xs) + len(water_xs)
        if land_xs and (len(water_xs) < tot_walk * 0.45):
            px_min, px_max = min(land_xs), max(land_xs)
            pz_min, pz_max = min(land_zs), max(land_zs)
        elif tot_walk > 0:
            all_x = land_xs + water_xs
            all_z = land_zs + water_zs
            px_min, px_max = min(all_x), max(all_x)
            pz_min, pz_max = min(all_z), max(all_z)
        else:
            px_min, px_max, pz_min, pz_max = ch_x_min, ch_x_max, ch_z_min, ch_z_max

        # Parse a/1/2/6 entities & collect exact in-zone reachability seeds + warp doorway coords
        raw_pins: list[dict] = []
        bfs_seeds: list[tuple[int, int]] = []
        warp_tile_pts: list[tuple[int, int]] = []
        grotto_pts: dict[int, list[tuple[int, int, int]]] = defaultdict(list)
        warp_groups: dict[str, list[tuple[float, float, float]]] = defaultdict(list)

        if ent_id < len(ent_narc.files):
            ed = bytes(ent_narc.files[ent_id])
            if len(ed) >= 8:
                nb, nn, nw, _nt = ed[4:8]
                # Pre-scan all active a/1/2/6 BGs, NPCs, Warps & Triggers for exact BFS reachability seeds
                _p = 8
                for _ in range(nb):
                    if _p + 20 > len(ed):
                        break
                    _, _, _, _ir, _u = BG_STRUCT.unpack_from(ed, _p); _p += 20
                    if not _ir:
                        _gx, _gz, _ = struct.unpack_from('<iii', _u)
                        if ch_x_min - 2 <= _gx <= ch_x_max + 2 and ch_z_min - 2 <= _gz <= ch_z_max + 2:
                            bfs_seeds.append((_gx, _gz))
                for _ in range(nn):
                    if _p + 36 > len(ed):
                        break
                    _nv = NPC_STRUCT.unpack_from(ed, _p); _p += 36
                    if not _nv[12]:
                        _gx, _gz, _ = struct.unpack_from('<HHi', _nv[13])
                        if ch_x_min - 2 <= _gx <= ch_x_max + 2 and ch_z_min - 2 <= _gz <= ch_z_max + 2:
                            bfs_seeds.append((_gx, _gz))
                for _ in range(nw):
                    if _p + 20 > len(ed):
                        break
                    _, _, _, _, _ir, _u = WARP_STRUCT.unpack_from(ed, _p); _p += 20
                    if not _ir:
                        _wx, _wy, _wz, _ww, _wh, _ = struct.unpack_from('<6H', _u)
                        if not (_wx == 0 and _wz >= 60000):
                            _gx, _gz = int(round(_wx / 16.0)), int(round(_wz / 16.0))
                            if ch_x_min - 2 <= _gx <= ch_x_max + 2 and ch_z_min - 2 <= _gz <= ch_z_max + 2:
                                bfs_seeds.append((_gx, _gz))
                                warp_tile_pts.append((_gx, _gz))
                for _ in range(_nt):
                    if _p + 22 > len(ed):
                        break
                    _tv = TRIG_STRUCT.unpack_from(ed, _p); _p += 22
                    _gx, _gz = _tv[2], _tv[3]
                    if ch_x_min - 2 <= _gx <= ch_x_max + 2 and ch_z_min - 2 <= _gz <= ch_z_max + 2:
                        bfs_seeds.append((_gx, _gz))
                pos = 8
                # BG events: Hidden Items & Hidden Grottos
                for _ in range(nb):
                    if pos + 20 > len(ed):
                        break
                    scr, cond, _d, is_r, u = BG_STRUCT.unpack_from(ed, pos)
                    pos += 20
                    if is_r:
                        continue
                    gx, gz, gy = struct.unpack_from('<iii', u)
                    if cond == 2 and scr >= 8000:
                        dec = decode_script_item(f1241, scr - 8000, is_hidden=True)
                        if dec:
                            iid, qty = dec
                            iname = item_names[iid] if iid < len(item_names) else f'Item #{iid}'
                            lbl = f'{qty}× {iname}' if qty > 1 else iname
                            pk, pex = _classify_item_pin(ch_id, zid, gx, gz, scr, 'hidden')
                            raw_pins.append({'kind': pk, 'gx': gx, 'gz': gz, 'gy': float(gy), 'label': lbl, 'item': iname, **pex})
                    elif 10790 <= scr <= 10820:
                        grotto_pts[scr].append((gx, gz, gy))

                # Deduplicate 2-tile Hidden Grotto entrances
                for gscr, pts in grotto_pts.items():
                    agx = sum(p[0] for p in pts) / len(pts)
                    agz = sum(p[1] for p in pts) / len(pts)
                    agy = sum(p[2] for p in pts) / len(pts)
                    raw_pins.append({'kind': 'grotto', 'gx': agx, 'gz': agz, 'gy': float(agy), 'label': 'Hidden Grotto'})

                # NPC events: Trainers, Item Balls, Static Encounters, Gift NPCs, Key Item NPCs, & Healers
                zone_scr = bytes(scr_narc.files[scr_id]) if scr_id < len(scr_narc.files) else b''
                seen_tr = set()
                seen_npc_ev = set()
                for _ in range(nn):
                    if pos + 36 > len(ed):
                        break
                    _uid, model, _mv, _kind, _flag, scr, dr, p0, _p1, _p2, _w, _h, is_r, u = NPC_STRUCT.unpack_from(ed, pos)
                    pos += 36
                    if is_r:
                        if zid in ZONE_RAIL_OVERRIDES:
                            r_line, r_front, r_side = struct.unpack_from('<HHh', u)
                            rpt = _rail_tile(zid, r_line, float(r_front), float(r_side))
                            if rpt is None:
                                continue
                            gx, gz, gy = rpt
                        else:
                            continue
                    else:
                        gx, gz, gy_fx = struct.unpack_from('<HHi', u)
                        gy = gy_fx / 4096.0
                    if 3000 <= scr < 7000:
                        tid = scr - (5000 if scr >= 5000 else 3000)
                        if tid in seen_tr:
                            continue
                        seen_tr.add(tid)
                        # Challenge Mode boss TIDs + story/scripted battles are not Route Trainer pins.
                        if tid in _SKIP_TRAINER_PIN_TIDS:
                            continue
                        ts = trainer_summary(tid)
                        raw_pins.append({
                            'kind': 'trainer',
                            'gx': float(gx), 'gz': float(gz), 'gy': gy,
                            'dir': DIR_ARROWS.get(dr, '•'),
                            'sight': p0,
                            'label': ts['name'],
                            'fmt': ts['fmt'],
                            'team': ts['team'],
                            'ace': ts['ace'],
                            'tid': tid,
                        })
                    elif model == 110:
                        if scr == 10520:
                            raw_pins.append({'kind': 'static', 'gx': float(gx), 'gz': float(gz), 'gy': gy, 'label': 'Foongus / Amoonguss Ambush', 'sub': 'Fake Poké Ball encounter'})
                            continue
                        dec = None
                        if 7000 <= scr < 8000:
                            dec = decode_script_item(f1240, scr - 7000 + 1, is_hidden=False)
                        elif 1 <= scr < 2000 and zone_scr:
                            dec = decode_script_item(zone_scr, scr, is_hidden=False)
                        if dec:
                            iid, qty = dec
                            iname = item_names[iid] if iid < len(item_names) else f'Item #{iid}'
                            lbl = f'{qty}× {iname}' if qty > 1 else iname
                            pk, pex = _classify_item_pin(ch_id, zid, float(gx), float(gz), scr, 'item')
                            raw_pins.append({'kind': pk, 'gx': float(gx), 'gz': float(gz), 'gy': gy, 'label': lbl, 'item': iname, **pex})
                        elif 1 <= scr < 2000 and zone_scr:
                            info = analyze_script_entry(zone_scr, scr, op_fmts, len(lut.species_names), len(item_names))
                            if info.get('items'):
                                iid, qty = info['items'][0]
                                iname = item_names[iid] if iid < len(item_names) else f'Item #{iid}'
                                lbl = f'{qty}× {iname}' if qty > 1 else iname
                                pk, pex = _classify_item_pin(ch_id, zid, float(gx), float(gz), scr, 'item')
                                raw_pins.append({'kind': pk, 'gx': float(gx), 'gz': float(gz), 'gy': gy, 'label': lbl, 'item': iname, **pex})
                            else:
                                m0 = clean_dialogue_snippet(zone_txt[info['msgs'][0]]) if info.get('msgs') and info['msgs'][0] < len(zone_txt) else 'Decoy Poké Ball'
                                raw_pins.append({'kind': 'event', 'gx': float(gx), 'gz': float(gz), 'gy': gy, 'label': 'Decoy Poké Ball', 'sub': m0})
                    elif 1 <= scr < 2000 and zone_scr:
                        info = analyze_script_entry(zone_scr, scr, op_fmts, len(lut.species_names), len(item_names))
                        if not info:
                            continue
                        m0 = clean_dialogue_snippet(zone_txt[info['msgs'][0]]) if info.get('msgs') and info['msgs'][0] < len(zone_txt) else ''
                        if info['statics']:
                            sp_labels = []
                            for sp_i, fm_i, lv_i in sorted(set(info['statics'])):
                                spn = lut.species_names[sp_i]
                                if fm_i and sp_i in (144, 145, 146):
                                    spn = f'Galarian {spn}'
                                sp_labels.append(f'{spn} (Lv {lv_i})')
                            lbl = ' / '.join(sp_labels[:2])
                            evk = ('static', scr, lbl)
                            if evk not in seen_npc_ev:
                                seen_npc_ev.add(evk)
                                raw_pins.append({'kind': 'static', 'gx': float(gx), 'gz': float(gz), 'gy': gy, 'label': f'Static: {lbl}', 'sub': m0 or 'Overworld static encounter'})
                        elif info['gifts'] or info['eggs']:
                            g_labels = []
                            for sp_i, fm_i, lv_i in sorted(set(info['gifts'])):
                                spn = lut.species_names[sp_i]
                                if sp_i == 717 and fm_i == 5:
                                    spn = 'Eternal Flower Floette'
                                g_labels.append(f'{spn} (Lv {lv_i})')
                            for sp_i in sorted(set(info['eggs'])):
                                g_labels.append(f'{lut.species_names[sp_i]} Egg')
                            if zid == 427 and scr == 7:
                                lbl = 'Starter: Snivy / Tepig / Oshawott (Lv 5)'
                            else:
                                lbl = ' / '.join(g_labels[:3])
                            evk = ('gift', scr, lbl)
                            if evk not in seen_npc_ev:
                                seen_npc_ev.add(evk)
                                raw_pins.append({'kind': 'gift', 'gx': float(gx), 'gz': float(gz), 'gy': gy, 'label': f'Gift: {lbl}', 'sub': m0 or 'Talk to claim Gift Pokémon'})
                        elif info['trainers'] or info['items']:
                            if info['trainers']:
                                tids = sorted(set(info['trainers']))
                                for tid_s in tids:
                                    if tid_s in seen_tr:
                                        continue
                                    seen_tr.add(tid_s)
                                    if tid_s in _SKIP_TRAINER_PIN_TIDS:
                                        continue
                                    ts_s = trainer_summary(tid_s)
                                    raw_pins.append({
                                        'kind': 'trainer',
                                        'gx': float(gx), 'gz': float(gz), 'gy': gy,
                                        'dir': DIR_ARROWS.get(dr, '•'),
                                        'sight': p0,
                                        'label': ts_s['name'],
                                        'fmt': ts_s['fmt'],
                                        'team': ts_s['team'],
                                        'ace': ts_s['ace'],
                                        'tid': tid_s,
                                    })
                            if info['items']:
                                seen_it = set()
                                for iid, qty in info['items']:
                                    if iid in seen_it or iid == 0:
                                        continue
                                    seen_it.add(iid)
                                    iname = item_names[iid] if iid < len(item_names) else f'Item #{iid}'
                                    lbl = f'{qty}× {iname} (NPC)' if qty > 1 else f'{iname} (NPC)'
                                    evk = ('npc_item', scr, iid)
                                    if evk not in seen_npc_ev:
                                        seen_npc_ev.add(evk)
                                        raw_pins.append({'kind': 'item', 'gx': float(gx), 'gz': float(gz), 'gy': gy, 'label': lbl, 'item': iname})
                        elif info['heals']:
                            evk = ('heal', scr)
                            if evk not in seen_npc_ev:
                                seen_npc_ev.add(evk)
                                raw_pins.append({'kind': 'event', 'gx': float(gx), 'gz': float(gz), 'gy': gy, 'label': 'Full Party Healer', 'sub': m0 or 'Talk to fully heal your party'})

                # Warps: Route / Dungeon / Gate exits + Building Interior Door Warps + Intra-Building Floors!
                warp_groups: dict[tuple[str, int], list[tuple[float, float, float, float, float]]] = defaultdict(list)
                interior_warp_groups: dict[tuple[str, int], list[tuple[float, float, float, float, float]]] = defaultdict(list)
                _is_dungeon_zone = (not is_ext) or any(
                    k in title.lower() for k in (
                        'cave', 'tunnel', 'sewer', 'passage', 'tower', 'victory road',
                        'chasm', 'mountain', 'complex', 'pinwheel', 'mt. silver', 'ice path', 'whirl',
                    )
                )
                # Explicit same-city Gym Door & Landmark Warps (Gyms now open their interior map modal!)
                _SPECIAL_CITY_WARPS: dict[tuple[int, int], tuple[str, str | None, int | None]] = {
                    # (src_zid, dest_zid): (label, anchor_th, target_zid)
                    (427, 436):  ('🏛 Gym #1 (Cheren)',         'boss-cheren',  None),
                    (448, 455):  ('🏛 Gym #2 (Roxie)',          'boss-roxie',   None),
                    (62,  64):   ('🎡 Amusement Park (Gym #4)', None,           64),
                    (64,  63):   ('🏛 Gym #4 (Elesa)',          'boss-elesa',   None),
                    (64,  585):  ('🎢 Old Nimbasa Gym',         None,           585),
                    (64,  62):   ('← Nimbasa City',             None,           62),
                    (96,  98):   ('🏛 Gym #5 (Clay)',           'boss-clay',    None),
                    (107, 108):  ('🏛 Gym #6 (Skyla)',          'boss-skyla',   None),
                    (120, 121):  ('🏛 Gym #7 (Drayden)',        'boss-drayden', None),
                    (465, 473):  ('🏛 Gym #8 (Marlon)',         'boss-marlon',  None),
                    (1079, 1087):('🏛 Johto Gym #1 (Chuck)',    'boss-chuck',   None),
                    (1024, 1076):('🏛 Johto Gym #2 (Jasmine)',  'boss-jasmine', None),
                    (1044, 1098):('🏛 Johto Gym #3 (Morty)',    'boss-morty',   None),
                    (1034, 1110):('🏛 Johto Gym #4 (Falkner)',  'boss-falkner', None),
                    (1038, 1125):('🏛 Johto Gym #5 (Bugsy)',    'boss-bugsy',   None),
                    (1040, 1146):('🏛 Johto Gym #6 (Whitney)',  'boss-whitney', None),
                    (1051, 1162):('🏛 Johto Gym #7 (Pryce)',    'boss-pryce',   None),
                    (1055, 1172):('🏛 Johto Gym #8 (Clair)',    'boss-clair',   None),
                }
                _special_warp_th: dict[tuple[str, int], str] = {}
                # Pass-through entrance/connector sub-zones -> redirect directly to their rendered 3D destination map
                _GATE_TARGET_REDIRECT: dict[int, tuple[int, str]] = {
                    194:  (331,  'Route 6'),
                    230:  (370,  'Route 13'),
                    233:  (232,  'Giant Chasm (Crater)'),
                    551:  (326,  'Route 4'),
                    106:  (96,   'Driftveil City'),
                    1099: (1044, 'Ecruteak City'),
                    453:  (448,  'Virbank City'),
                    **CONNECTOR_WARP_REDIRECT,
                }
                for wi_idx in range(nw):
                    if pos + 20 > len(ed):
                        break
                    dzn, _dwp, _u4, _tr, is_r, u = WARP_STRUCT.unpack_from(ed, pos)
                    pos += 20
                    if is_r:
                        if zid == 66:
                            line_id, front, _side_raw, warp_w, warp_h, _cs = struct.unpack_from('<6H', u)
                            # Pin the warp centre. Platform warps are 3 tiles wide on the outer ring.
                            side = max(0.0, (warp_w - 1) * 0.5)
                            front_c = float(front) + max(0.0, (warp_h - 1) * 0.5)
                            if dzn == 0xFFFF:
                                # South Nimbasa stairs run past the framed canvas; pin the visible flight.
                                line_id, front_c, side = 4, 3.0, 0.5
                                dzn = 62
                            wpt_raw = _gear_station_rail_tile(line_id, front_c, side)
                            if wpt_raw is None:
                                continue
                            wpt = (wpt_raw[0], wpt_raw[1], wpt_raw[2], 1.0, 1.0)
                            if dzn == 62:
                                warp_groups[('→ Nimbasa City', 62)].append(wpt)
                            elif dzn in _GEAR_STATION_WARP_LABELS:
                                warp_groups[(_GEAR_STATION_WARP_LABELS[dzn], dzn)].append(wpt)
                        elif zid in ZONE_RAIL_OVERRIDES and dzn != 0xFFFF and dzn < n_zones and dzn != zid:
                            line_id, front, side_raw, warp_w, warp_h, _cs = struct.unpack_from('<6H', u)
                            side_signed = side_raw - 0x10000 if side_raw >= 0x8000 else side_raw
                            side = max(0.0, (warp_w - 1) * 0.5) if side_signed < -2 else float(side_signed)
                            front_c = float(front) + max(0.0, (warp_h - 1) * 0.5)
                            wpt_raw = _rail_tile(zid, line_id, front_c, side)
                            if wpt_raw is None:
                                continue
                            wpt = (
                                wpt_raw[0],
                                wpt_raw[1],
                                wpt_raw[2],
                                max(1.0, float(warp_w)),
                                max(1.0, float(warp_h)),
                            )
                            if dzn in interior_meta_by_zid:
                                im_dst = interior_meta_by_zid[dzn]
                                _fl_lbl = (
                                    im_dst['floor_label']
                                    if is_interior_modal and im_dst['entry_zid'] == interior_meta_by_zid[zid]['entry_zid']
                                    else im_dst['title']
                                )
                                interior_warp_groups[(f'→ {_fl_lbl}', dzn)].append(wpt)
                        continue
                    if dzn == 0xFFFF or dzn >= n_zones or dzn == zid:
                        continue
                    wx_px, wy_px, wz_px, _ww, _wh, _u0a = struct.unpack_from('<6H', u)
                    if wx_px == 0 and wz_px >= 60000:
                        continue  # skip invalid/unused dummy warp coordinates (e.g. Celestial Tower 0xFFFF)
                    _tw = max(1, int(_ww))
                    _th = max(1, int(_wh))
                    wpt = (
                        wx_px / 16.0 - 0.5 + (_tw - 1) * 0.5,
                        wz_px / 16.0 - 0.5 + (_th - 1) * 0.5,
                        float(wy_px - 0x10000 if wy_px >= 0x8000 else wy_px),
                        float(_tw),
                        float(_th),
                    )  # warp Y is signed int16; centered across the full (_ww x _wh) tile span
                    if (zid, dzn) in _SPECIAL_CITY_WARPS:
                        _slbl, _sth, _stz = _SPECIAL_CITY_WARPS[(zid, dzn)]
                        if dzn in interior_meta_by_zid and _stz is None:
                            interior_warp_groups[(_slbl, dzn)].append(wpt)
                        else:
                            _key_dzn = _stz if _stz is not None else dzn
                            warp_groups[(_slbl, _key_dzn)].append(wpt)
                            if _sth:
                                _special_warp_th[(_slbl, _key_dzn)] = _sth
                        continue
                    # Building / Gate interior modal (prefer opening the gate map over far-side city/route shortcuts)
                    if dzn in interior_meta_by_zid:
                        im_dst = interior_meta_by_zid[dzn]
                        if is_interior_modal:
                            _fl_lbl = im_dst['floor_label'] if im_dst['entry_zid'] == interior_meta_by_zid[zid]['entry_zid'] else im_dst['title']
                            interior_warp_groups[(f'→ {_fl_lbl}', dzn)].append(wpt)
                        else:
                            interior_warp_groups[(im_dst['door_label'], dzn)].append(wpt)
                        continue
                    if not is_interior_modal and dzn in _GATE_TARGET_REDIRECT and _GATE_TARGET_REDIRECT[dzn][0] != zid:
                        rd_z, rd_lbl = _GATE_TARGET_REDIRECT[dzn]
                        warp_groups[(f'→ {rd_lbl}', rd_z)].append(wpt)
                        continue
                    dpid = struct.unpack_from('<H', zdata, dzn * 48 + 26)[0] & 0x3FF
                    dpname = places[dpid] if dpid < len(places) else ''
                    # Johto place IDs often sit past the base places bank — fall back to rendered titles.
                    if not dpname:
                        dpname = rendered_zid_to_title.get(dzn, '')
                    # Interior exit door back to exterior city/route!
                    if is_interior_modal:
                        if dzn in _castelia_roots:
                            dzn = 32
                        elif zid == 51 and dzn == 551:
                            dzn = 326  # Alternate Route 4 layout
                        _ex_lbl = rendered_zid_to_title.get(dzn) or dpname or 'Exit'
                        warp_groups[(f'← Exit ({_ex_lbl})', dzn)].append(wpt)
                        continue
                    # Disambiguate Castelia Sewers warps so Castelia Park & Back Alley are clearly labeled!
                    if zid == 495:
                        if dzn == 500:
                            dpname = 'Castelia Park'
                        elif dzn == 501:
                            dpname = 'Castelia Back Alley'
                        elif dzn == 40:
                            dpname = 'Castelia City (Pier)'
                    # Cave mouths / gate shells: resolve through connector redirects or a 2-hop warp graph
                    # so glowing dungeon exits still get guide tacks even when the immediate dest is unrendered.
                    if (not dpname or dpname.startswith('－') or dzn not in rendered_zid_to_title) and dzn not in interior_meta_by_zid:
                        resolved = _resolve_warp_destination(zid, dzn)
                        if resolved:
                            rd_z, rd_lbl = resolved
                            if (
                                rd_z in rendered_zid_to_title
                                and _is_dungeon_zone
                                and rendered_zid_to_title[rd_z].split('(', 1)[0].strip().lower()
                                == title.split('(', 1)[0].strip().lower()
                            ):
                                fl_lbl = _short_floor_label(title, rd_z, rd_lbl)
                                pair_ltr = warp_pair_letter.get((zid, wi_idx))
                                wlbl = f'→ {fl_lbl} ({pair_ltr})' if pair_ltr else f'→ {fl_lbl}'
                            else:
                                wlbl = f'→ {rd_lbl}'
                            warp_groups[(wlbl, rd_z)].append(wpt)
                            continue
                    if not dpname or dpname.startswith('－'):
                        continue
                    if dpname == pname or (
                        dzn in rendered_zid_to_title
                        and rendered_zid_to_title[dzn].split('(', 1)[0].strip().lower()
                        == title.split('(', 1)[0].strip().lower()
                    ):
                        # Skip non-POI empty town doors; keep all rendered intra-dungeon ladders/stairs/sub-floors!
                        if not _is_dungeon_zone:
                            continue
                        if dzn not in rendered_zid_to_title:
                            # Try connector resolution before dropping same-name unrendered shells
                            resolved = _resolve_warp_destination(zid, dzn)
                            if resolved:
                                rd_z, rd_lbl = resolved
                                warp_groups[(f'→ {rd_lbl}', rd_z)].append(wpt)
                            continue
                        # Skip Castelia Sewers tiny empty side rooms (496-499) unless needed
                        if zid == 495 and dzn in (496, 497, 498, 499):
                            continue
                        fl_lbl = _short_floor_label(title, dzn, dpname)
                        pair_ltr = warp_pair_letter.get((zid, wi_idx))
                        wlbl = f'→ {fl_lbl} ({pair_ltr})' if pair_ltr else f'→ {fl_lbl}'
                        warp_groups[(wlbl, dzn)].append(wpt)
                    else:
                        if dzn in rendered_zid_to_title:
                            wlbl = f'→ {rendered_zid_to_title[dzn]}'
                        else:
                            wlbl = f'→ {dpname}'
                        warp_groups[(wlbl, dzn)].append(wpt)

                # Trigger / Coord Events (Story Cutscenes, Rival Ambushes, Key Encounters)
                trig_groups: dict[tuple[int, int], list[tuple[float, float, float, float, float]]] = defaultdict(list)
                for _ in range(_nt):
                    if pos + 22 > len(ed):
                        break
                    t_scr, _t_val, t_var, _u6, _u8, t_gx, t_gz, t_w, t_h, t_gy, _u20 = TRIG_STRUCT.unpack_from(ed, pos)
                    pos += 22
                    if not (1 <= t_scr < 2000) or not zone_scr:
                        continue
                    tw_t = max(1, int(t_w))
                    th_t = max(1, int(t_h))
                    cx = t_gx + (tw_t - 1) * 0.5
                    cz = t_gz + (th_t - 1) * 0.5
                    trig_groups[(t_scr, t_var)].append((cx, cz, float(t_gy), float(tw_t), float(th_t)))

                for (t_scr, _t_var), pts in sorted(trig_groups.items()):
                    info = analyze_script_entry(zone_scr, t_scr, op_fmts, len(lut.species_names), len(item_names))
                    if not info:
                        continue
                    m0 = clean_dialogue_snippet(zone_txt[info['msgs'][0]]) if info.get('msgs') and info['msgs'][0] < len(zone_txt) else ''
                    if 'face board' in m0.lower():
                        continue
                    agx = sum(p[0] for p in pts) / len(pts)
                    agz = sum(p[1] for p in pts) / len(pts)
                    agy = sum(p[2] for p in pts) / len(pts)
                    if info['trainers']:
                        tids = sorted(set(info['trainers']))
                        tnames = sorted(set(trainer_summary(t)['name'] for t in tids))
                        sub_t = trainer_summary(tids[0])['team']
                        raw_pins.append({'kind': 'event', 'gx': agx, 'gz': agz, 'gy': agy, 'label': f'Event Battle: {" / ".join(tnames[:2])}', 'sub': sub_t or m0})
                    elif info['items']:
                        iid, qty = info['items'][0]
                        iname = item_names[iid] if iid < len(item_names) else f'Item #{iid}'
                        if zid == 495 and iid == 423:
                            raw_pins.append({'kind': 'event', 'gx': agx, 'gz': agz, 'gy': agy, 'label': 'Story Event: Team Plasma Double Battle (HM04 Strength)', 'sub': 'Partner with Hugh to defeat Neo Team Plasma! Burgh & Colress appear, and the Castelia Park blocker at E2 clears.'})
                        else:
                            raw_pins.append({'kind': 'event', 'gx': agx, 'gz': agz, 'gy': agy, 'label': f'Story Event ({iname})', 'sub': m0 or f'Receive {iname}'})
                    elif info.get('warps') and _is_dungeon_zone:
                        w_op, w_dzn = info['warps'][0]
                        if w_dzn != zid and w_dzn in rendered_zid_to_title:
                            fl_lbl = _short_floor_label(title, w_dzn, '')
                            pfx = '↓ Drop to' if w_op == 0x00C1 else '→'
                            for pt in pts:
                                w_pin = {
                                    'kind': 'warp',
                                    'gx': pt[0],
                                    'gz': pt[1],
                                    'gy': pt[2],
                                    'tw': pt[3],
                                    'th_tiles': pt[4],
                                    'label': f'{pfx} {fl_lbl}',
                                    'tz': w_dzn,
                                }
                                raw_pins.append(w_pin)
                    elif m0 and len(m0) >= 12:
                        if zid == 495 and 'waitasecond' in m0.lower():
                            raw_pins.append({'kind': 'event', 'gx': agx, 'gz': agz, 'gy': agy, 'label': 'Blocker NPC: Castelia Park Stairs', 'sub': 'Blocks Castelia Park while paired with Hugh — disappears immediately after beating Team Plasma at E1!'})
                        else:
                            raw_pins.append({'kind': 'event', 'gx': agx, 'gz': agz, 'gy': agy, 'label': 'Story Event', 'sub': m0})

                # Cluster building interior warps (doorways on exterior maps + stairs/floors inside buildings)
                for (ilbl, i_dzn), pts in interior_warp_groups.items():
                    clusters_i: list[list[tuple[float, float, float, float, float]]] = []
                    for pt in pts:
                        placed = False
                        for cl in clusters_i:
                            if abs(pt[0] - cl[0][0]) <= 3.0 and abs(pt[1] - cl[0][1]) <= 3.0:
                                cl.append(pt)
                                placed = True
                                break
                        if not placed:
                            clusters_i.append([pt])
                    im_i = interior_meta_by_zid.get(i_dzn, {})
                    sub_i = im_i.get('self_sub' if is_interior_modal else 'group_sub', '')
                    for cl in clusters_i:
                        x_lo = min(p[0] - p[3] * 0.5 for p in cl)
                        x_hi = max(p[0] + p[3] * 0.5 for p in cl)
                        z_lo = min(p[1] - p[4] * 0.5 for p in cl)
                        z_hi = max(p[1] + p[4] * 0.5 for p in cl)
                        agx = (x_lo + x_hi) * 0.5
                        agz = (z_lo + z_hi) * 0.5
                        agy = sum(p[2] for p in cl) / len(cl)
                        span_tw = max(1.0, x_hi - x_lo)
                        span_th = max(1.0, z_hi - z_lo)
                        i_pin = {
                            'kind': 'interior',
                            'gx': agx, 'gz': agz, 'gy': agy,
                            'tw': span_tw,
                            'th_tiles': span_th,
                            'label': ilbl,
                            'iz': i_dzn,
                        }
                        if sub_i:
                            i_pin['sub'] = sub_i
                        raw_pins.append(i_pin)

                # Cluster nearby warps to the same destination (within 3 tiles so distinct ladders/stairs stay separate!)
                for (wlbl, w_dzn), pts in warp_groups.items():
                    clusters: list[list[tuple[float, float, float, float, float]]] = []
                    for pt in pts:
                        placed = False
                        for cl in clusters:
                            if abs(pt[0] - cl[0][0]) <= 3.0 and abs(pt[1] - cl[0][1]) <= 3.0:
                                cl.append(pt)
                                placed = True
                                break
                        if not placed:
                            clusters.append([pt])
                    for cl in clusters:
                        x_lo = min(p[0] - p[3] * 0.5 for p in cl)
                        x_hi = max(p[0] + p[3] * 0.5 for p in cl)
                        z_lo = min(p[1] - p[4] * 0.5 for p in cl)
                        z_hi = max(p[1] + p[4] * 0.5 for p in cl)
                        agx = (x_lo + x_hi) * 0.5
                        agz = (z_lo + z_hi) * 0.5
                        agy = sum(p[2] for p in cl) / len(cl)
                        span_tw = max(1.0, x_hi - x_lo)
                        span_th = max(1.0, z_hi - z_lo)
                        w_pin = {'kind': 'warp', 'gx': agx, 'gz': agz, 'gy': agy, 'label': wlbl}
                        if span_tw > 1.01:
                            w_pin['tw'] = span_tw
                        if span_th > 1.01:
                            w_pin['th_tiles'] = span_th
                        if (wlbl, w_dzn) in _special_warp_th:
                            w_pin['th'] = _special_warp_th[(wlbl, w_dzn)]
                        elif is_interior_modal and w_dzn == 32:
                            w_pin['tz'] = 32  # Castelia uses a schematic instead of a rendered map.
                        elif w_dzn in rendered_zid_to_title:
                            w_pin['tz'] = w_dzn
                        else:
                            _clean_wl = wlbl.lstrip('→←↑↓ ').split(' (')[0].strip().lower()
                            for _rz, _rt in rendered_zid_to_title.items():
                                if _rt.lower() == _clean_wl or _rt.lower().startswith(_clean_wl + ' ('):
                                    w_pin['tz'] = _rz
                                    break
                        raw_pins.append(w_pin)

        # Compute exact player-reachable tile bounds via full-HM BFS (Walk + Cut + Strength + Surf + Waterfall + Ledges)
        # seeded from all in-zone entities (BGs, NPCs, Warps, Triggers) + adjacent-zone land road seams.
        # This automatically trims unreachable outer ocean, solid tree walls, and cliff voids on ALL Unova & Johto maps!
        _FULL_ISLAND_SILHOUETTE_ZIDS = {616, 636}  # Flower Paradise & Faraway Island: preserve full decorative island outline
        _border_seams: dict[tuple[int, int, int], list[tuple[int, int]]] = defaultdict(list)
        if own_grid and zid not in _FULL_ISLAND_SILHOUETTE_ZIDS:
            if hh and is_ext:
                for (cx, cz) in cell_set:
                    for dcx, dcz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, nz = cx + dcx, cz + dcz
                        if not (0 <= nx < mw and 0 <= nz < mh):
                            continue
                        nidx = nz * mw + nx
                        ncid = cids[nidx]
                        nz_id = int(zids[nidx])
                        if ncid == 0xFFFFFFFF or ncid >= len(map_narc.files) or nz_id == zid:
                            continue
                        ng: dict[tuple[int, int], int] = {}
                        _parse_chunk_flags(bytes(map_narc.files[ncid]), nx, nz, ng)
                        for k in range(32):
                            if dcx == 1:    a, b = (cx * 32 + 31, cz * 32 + k), (nx * 32,      nz * 32 + k)
                            elif dcx == -1: a, b = (cx * 32,      cz * 32 + k), (nx * 32 + 31, nz * 32 + k)
                            elif dcz == 1:  a, b = (cx * 32 + k,  cz * 32 + 31), (nx * 32 + k, nz * 32)
                            else:           a, b = (cx * 32 + k,  cz * 32),      (nx * 32 + k, nz * 32 + 31)
                            af = own_grid.get(a, 0x00010000)
                            bf = ng.get(b, 0x00010000)
                            a_pass = (af & 0x00010000) == 0
                            b_pass = (bf & 0x00010000) == 0
                            if a_pass and b_pass:
                                a_wat = (af & 0xFF) in _WATER_BEHS
                                b_wat = (bf & 0xFF) in _WATER_BEHS
                                if not a_wat and not b_wat:
                                    bfs_seeds.append(a)
                                    _border_seams[(nz_id, dcx, dcz)].append(a)
                                elif a_wat and b_wat:
                                    _border_seams[(nz_id, dcx, dcz)].append(a)
            vis_reach = _hm_bfs(own_grid, set(), set(), bfs_seeds, True, True, True, True)
            # Also flood from any entity sitting directly on passable water (e.g., Swimmer trainers on open sea routes)
            w_seeds = [p for p in bfs_seeds if p in own_grid and p not in vis_reach and (own_grid[p] & 0x00010000) == 0 and (own_grid[p] & 0xFF) in _WATER_BEHS]
            if w_seeds:
                wq = deque(w_seeds)
                for p in w_seeds:
                    vis_reach.add(p)
                while wq:
                    cx, cz = wq.popleft()
                    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        np = (cx + dx, cz + dz)
                        if np in own_grid and np not in vis_reach and (own_grid[np] & 0x00010000) == 0:
                            vis_reach.add(np)
                            wq.append(np)
            if vis_reach:
                px_min = min(p[0] for p in vis_reach)
                px_max = max(p[0] for p in vis_reach)
                pz_min = min(p[1] for p in vis_reach)
                pz_max = max(p[1] for p in vis_reach)

            # Emit seamless matrix-adjacent border exit pins (roads & sea lanes that have no a/1/2/6 door warp!)
            if _border_seams and vis_reach and not is_interior_modal:
                _EDGE_ARROWS = {(1, 0): '→', (-1, 0): '←', (0, 1): '↓', (0, -1): '↑'}
                _existing_warps = [rp for rp in raw_pins if rp.get('kind') == 'warp']
                for (nz_id, dcx, dcz), seam_pts in sorted(_border_seams.items()):
                    if nz_id >= n_zones or nz_id == zid:
                        continue
                    # Keep only seam tiles actually reachable by the player (filters decorative scenery gaps)
                    reach_pts = [p for p in seam_pts if p in vis_reach]
                    if not reach_pts:
                        continue
                    nb_title = rendered_zid_to_title.get(nz_id, '')
                    if not nb_title:
                        npid = struct.unpack_from('<H', zdata, nz_id * 48 + 26)[0] & 0x3FF
                        nb_title = places[npid] if npid < len(places) else ''
                    if not nb_title or nb_title.startswith('－') or nb_title == pname:
                        continue
                    # Group contiguous seam tiles along the border axis (gap <= 3 tiles) into distinct openings
                    reach_pts.sort(key=(lambda p: p[1]) if dcx != 0 else (lambda p: p[0]))
                    spans: list[list[tuple[int, int]]] = []
                    for pt in reach_pts:
                        if not spans:
                            spans.append([pt])
                        else:
                            prev = spans[-1][-1]
                            gap = abs(pt[1] - prev[1]) if dcx != 0 else abs(pt[0] - prev[0])
                            same_line = (pt[0] == prev[0]) if dcx != 0 else (pt[1] == prev[1])
                            if same_line and gap <= 3:
                                spans[-1].append(pt)
                            else:
                                spans.append([pt])
                    # Prefer land road openings over pure water openings if both exist to the same neighbor on the same edge
                    land_spans = [sp for sp in spans if any((own_grid.get(p, 0) & 0xFF) not in _WATER_BEHS for p in sp)]
                    chosen_spans = land_spans if land_spans else spans
                    # Keep the widest opening per (neighbor, edge) to avoid noisy multi-label spam along wide coastlines
                    chosen_spans.sort(key=len, reverse=True)
                    for sp in chosen_spans[:1]:
                        x_lo = min(p[0] for p in sp) - 0.5
                        x_hi = max(p[0] for p in sp) + 0.5
                        z_lo = min(p[1] for p in sp) - 0.5
                        z_hi = max(p[1] for p in sp) + 0.5
                        agx = (x_lo + x_hi) * 0.5
                        agz = (z_lo + z_hi) * 0.5
                        span_tw = max(1.0, x_hi - x_lo)
                        span_th = max(1.0, z_hi - z_lo)
                        # Skip if an explicit gate/door warp already points to this same neighbor nearby
                        if any(
                            (ew.get('tz') == nz_id or nb_title.lower() in ew.get('label', '').lower())
                            and abs(ew['gx'] - agx) <= 14.0 and abs(ew['gz'] - agz) <= 14.0
                            for ew in _existing_warps
                        ):
                            continue
                        arr = _EDGE_ARROWS[(dcx, dcz)]
                        w_pin = {
                            'kind': 'warp',
                            'gx': agx,
                            'gz': agz,
                            'gy': 0.0,
                            'tw': span_tw,
                            'th_tiles': span_th,
                            'label': f'{arr} {nb_title}',
                        }
                        if nz_id in rendered_zid_to_title:
                            w_pin['tz'] = nz_id
                        else:
                            _nb_l = nb_title.strip().lower()
                            for _rz, _rt in rendered_zid_to_title.items():
                                if _rt.lower() == _nb_l or _rt.lower().startswith(_nb_l + ' ('):
                                    w_pin['tz'] = _rz
                                    break
                        raw_pins.append(w_pin)
                        _existing_warps.append(w_pin)

        # Fallback if PER had no walkable tiles (e.g., NG / special zones)
        if px_min > px_max:
            px_min, px_max, pz_min, pz_max = ch_x_min, ch_x_max, ch_z_min, ch_z_max

        # Include all in-chunk pin coords inside bounding box.
        # Gear Station's NG hall already frames the full 32×32 tile square; the south
        # Nimbasa stair pin sits just past tile 31 and must not reframe the atlas card.
        if zid != 66:
            for rp in raw_pins:
                if ch_x_min - 2 <= rp['gx'] <= ch_x_max + 2 and ch_z_min - 2 <= rp['gz'] <= ch_z_max + 2:
                    px_min = min(px_min, int(math.floor(rp['gx'])))
                    px_max = max(px_max, int(math.ceil(rp['gx'])))
                    pz_min = min(pz_min, int(math.floor(rp['gz'])))
                    pz_max = max(pz_max, int(math.ceil(rp['gz'])))

        low_t = title.lower()
        is_dark_interior = (
            (not is_ext)
            or any(k in low_t for k in (
                'cave', 'tunnel', 'sewer', 'passage', 'tower', 'castle', 'house', 'well',
                'path', 'whirl', 'mortar', 'den', 'cavern', 'chasm', 'apex', '1f', '2f', '3f', 'b1f', 'b2f', 'inner',
            ))
        )
        bg_rgb = (0, 0, 0) if is_dark_interior else (12, 20, 16)
        if zid == 121:
            # Opelucid Gym: subtle slate-blue chasm backdrop so lit walls & twin dragon statues read clearly
            bg_rgb = (22, 28, 40)

        # Aesthetic framing overrides ONLY where 3D camera geometry needs extra scenery beyond walkable tiles
        ZONE_CAM_OVERRIDES = {
            97: (0, 62, 1, 92, 0, 0, 0, 0),    # Driftveil Gym Underground: exact 425x620 alignment with conveyor overlay
            618: (22, 38, 7, 37, 2, 2, 2, 2),  # Mt. Silver Summit: centered symmetric snowy ridge around Red (x=30)
            585: (4, 51, 3, 45, 7, 7, 8, 5),   # Old Nimbasa Gym: include disconnected east coaster platform & full symmetric arena frame
        }
        if zid in ZONE_CAM_OVERRIDES:
            px_min, px_max, pz_min, pz_max, pad_l, pad_r, pad_t, pad_b = ZONE_CAM_OVERRIDES[zid]
        elif is_dark_interior:
            # Caves & interiors sit inside seamless black void: clean breathing room around walls & cave archways
            span_t = max(px_max - px_min + 1, pz_max - pz_min + 1)
            cpad = max(4, min(7, int(round(span_t * 0.14))))
            pad_l = pad_r = pad_b = cpad
            pad_t = cpad + 2
        else:
            # Tight strategy-guide frame around exact BFS-reachable terrain, with automatic 3D building/gate clearance
            # whenever a doorway warp sits right on an edge of the playable area!
            pad_l, pad_r, pad_t, pad_b = 2, 2, 3, 2
            if any(wz <= pz_min + 3 for _wx, wz in warp_tile_pts):
                pad_t = max(pad_t, 5)
            if any(wx >= px_max - 2 for wx, _wz in warp_tile_pts):
                pad_r = max(pad_r, 6)
            if any(wx <= px_min + 2 for wx, _wz in warp_tile_pts):
                pad_l = max(pad_l, 5)
            if any(wz >= pz_max - 2 for _wx, wz in warp_tile_pts):
                pad_b = max(pad_b, 5)
            if zid == 1180:
                # Indigo Plateau: frame the full Pokémon League building facade & twin ceremonial gates cleanly
                pad_l, pad_r, pad_t, pad_b = 5, 5, 9, 2
            elif zid == 1042:
                # Route 36: trim National Park's brick courtyard to the left of the park gate
                px_min = max(px_min, 47)
                pad_l = 1
            elif zid == 326:
                # Route 4: keep Castelia Gate seam aligned with Part 1/Part 2 split
                pz_max = min(pz_max, 599)
            elif zid == 1246:
                # Route 47: tight coastal/cliff framing around the playable bridges, waterfalls & buoy cove
                pad_l, pad_r, pad_t, pad_b = 2, 3, 2, 2
            elif zid == 263:
                # Marvelous Bridge: generous symmetric vertical framing so upper cables, towers, road deck & lower arches are completely unclipped!
                pad_l, pad_r, pad_t, pad_b = 2, 2, 13, 13
            elif zid == 253:
                # Driftveil Drawbridge: generous symmetric vertical framing so tall red suspension towers, upper deck & river piers are completely unclipped!
                pad_l, pad_r, pad_t, pad_b = 2, 2, 16, 16
        w_min_x = (px_min - pad_l) * 16.0 - 256.0
        w_max_x = (px_max + 1 + pad_r) * 16.0 - 256.0
        w_min_z = (pz_min - pad_t) * 16.0 - 256.0
        w_max_z = (pz_max + 1 + pad_b) * 16.0 - 256.0

        # Check valid matrix chunk extents around exterior zones; if no neighbor chunk exists on a side, clamp tightly.
        # Skip hard chunk-edge clamping on dark caves/interiors so their black void padding breathes cleanly around walls!
        z_xs = [x for x, _z, _c in target_cells]
        z_zs = [z for _x, z, _c in target_cells]
        if z_xs and z_zs and not is_dark_interior:
            min_cx, max_cx = min(z_xs), max(z_xs)
            min_cz, max_cz = min(z_zs), max(z_zs)
            def _has_row(rz: int) -> bool:
                return 0 <= rz < mh and all(cids[rz * mw + cx] != 0xFFFFFFFF for cx in range(min_cx, max_cx + 1))
            def _has_col(rx: int) -> bool:
                return 0 <= rx < mw and all(cids[cz * mw + rx] != 0xFFFFFFFF for cz in range(min_cz, max_cz + 1))
            if not _has_col(min_cx - 1):
                w_min_x = max(w_min_x, min_cx * 512.0 - 256.0)
            if not _has_col(max_cx + 1):
                w_max_x = min(w_max_x, (max_cx + 1) * 512.0 - 256.0)
            if not _has_row(min_cz - 1):
                w_min_z = max(w_min_z, min_cz * 512.0 - 256.0)
            if not _has_row(max_cz + 1):
                w_max_z = min(w_max_z, (max_cz + 1) * 512.0 - 256.0)

        span_x = max(128.0, w_max_x - w_min_x)
        span_z = max(128.0, w_max_z - w_min_z)
        # High-res native 3D renders for multi-part split routes (tall & wide), panoramas & small shrines!
        _HI_RES_SPLIT_ZIDS = {
            326: 1800.0, 446: 1440.0, 374: 1360.0,
            475: 1600.0, 370: 1500.0, 331: 1500.0, 337: 1500.0, 155: 1600.0,
            1036: 1700.0, 1168: 1900.0, 1179: 1550.0, 1032: 1440.0, 1039: 1400.0,
            1178: 2200.0, 263: 2000.0, 253: 2000.0, 1050: 1800.0, 589: 1800.0,
        }
        aspect = span_x / span_z
        if zid == 97:
            scale = 620.0 / span_z
        elif zid in _HI_RES_SPLIT_ZIDS:
            _max_dim = _HI_RES_SPLIT_ZIDS[zid]
            scale = min(2.0, _max_dim / max(span_x, span_z))
        elif aspect >= 3.2:
            # Ultra-wide panoramic crossings & bridges (Route 27 5.8:1, Marvelous Bridge 5:1, Driftveil Drawbridge 4.5:1):
            # render at crisp ~300px vertical height (up to 1800px wide) so tiles & pins stay generously readable!
            scale = min(1.25, max(300.0 / span_z, 1400.0 / span_x), 1800.0 / span_x)
        elif aspect >= 2.2:
            # Wide panoramic routes (Route 42, Route 29, Route 44, Route 10, Route 36, Victory Road Grove):
            scale = min(1.10, max(340.0 / span_z, 1140.0 / span_x), 1320.0 / span_x)
        elif aspect >= 1.15:
            # Landscape routes & cities (Route 19, Virbank, Nimbasa, Driftveil, Opelucid, etc.):
            # render crisp native 820px-wide maps so filling 100% of the map column is razor-sharp 1:1!
            scale = min(1.15, 820.0 / span_x)
        elif aspect <= 0.48:
            # Tall narrow routes (Route 32, Route 45, Route 26, etc.): ensure readable horizontal width!
            scale = min(0.90, max(240.0 / span_x, 620.0 / span_z), 1100.0 / span_z)
        else:
            # Square & standard portrait routes, towns & compact shrines: crisp 600px framing!
            scale = min(1.15, 600.0 / max(span_x, span_z))
        img_w = max(80, int(round(span_x * scale)))
        img_h = max(80, int(round(span_z * scale)))
        # If either dimension ever clamped up, expand world bounds symmetrically so the map stays 100% centered!
        if img_w / scale > span_x + 0.5:
            extra_x = (img_w / scale - span_x) * 0.5
            w_min_x -= extra_x
            w_max_x += extra_x
            span_x = w_max_x - w_min_x
        if img_h / scale > span_z + 0.5:
            extra_z = (img_h / scale - span_z) * 0.5
            w_min_z -= extra_z
            w_max_z += extra_z
            span_z = w_max_z - w_min_z
        tilt = 0.30

        # Seamless canvas background: pitch black (0,0,0) for caves/dungeons/interiors, deep earth for outdoor routes
        # bg_rgb & is_dark_interior already computed above for cave/interior framing padding

        # Project pins to exact image percentages [0..100] & assign Official Guide Callout Codes
        pins_out = []
        code_cnt: dict[str, int] = defaultdict(int)
        for rp in raw_pins:
            wx = (rp['gx'] + 0.5) * 16.0 - 256.0
            wz = (rp['gz'] + 0.5) * 16.0 - 256.0
            sx = (wx - w_min_x) * scale
            sy = (wz - w_min_z - tilt * rp['gy']) * scale
            xp = round(sx * 100.0 / img_w, 2)
            yp = round(sy * 100.0 / img_h, 2)
            if -1.0 <= xp <= 101.0 and -1.0 <= yp <= 101.0:
                kd = rp['kind']
                code_cnt[kd] += 1
                n = code_cnt[kd]
                if kd == 'item':
                    code = str(n)
                elif kd == 'hidden':
                    code = f'H{n}'
                elif kd == 'later':
                    hm_lbl = rp.get('hm', 'Surf')
                    hm_ic = '💧' if 'Waterfall' in hm_lbl else ('🌊' if 'Surf' in hm_lbl else ('💪' if 'Strength' in hm_lbl else '✂'))
                    ok = rp.get('orig_k', 'item')
                    sub_key = f'later_{hm_ic}_{ok}'
                    code_cnt[sub_key] += 1
                    code = f'{hm_ic}H{code_cnt[sub_key]}' if ok == 'hidden' else f'{hm_ic}{code_cnt[sub_key]}'
                elif kd == 'postgame':
                    code = f'🔒{n}'
                elif kd == 'event':
                    code = f'E{n}'
                elif kd in ('static', 'gift'):
                    code = f'★{code_cnt["static"] + code_cnt["gift"]}'
                elif kd == 'trainer':
                    code = f'T{n}'
                elif kd == 'grotto':
                    code = f'G{n}'
                elif kd == 'interior':
                    code = f'B{n}'
                else:
                    code = '→'
                pin = {
                    'k': kd,
                    'c': code,
                    'x': max(1.5, min(98.5, xp)),
                    'y': max(2.0, min(98.0, yp)),
                    'l': rp['label'],
                }
                if rp.get('sub'):
                    pin['s'] = rp['sub']
                if rp.get('iz'):
                    pin['iz'] = rp['iz']
                if rp.get('tz'):
                    pin['tz'] = rp['tz']
                if rp.get('th'):
                    pin['th'] = rp['th']
                if kd in ('warp', 'interior'):
                    _tw_span = float(rp.get('tw', 1.0))
                    _th_span = float(rp.get('th_tiles', 1.0))
                    pin['w'] = round(min(70.0, (_tw_span * 16.0 * scale) * 100.0 / img_w), 2)
                    pin['h'] = round(min(70.0, (_th_span * 16.0 * scale) * 100.0 / img_h), 2)
                if kd == 'trainer':
                    pin['d'] = rp['dir']
                    pin['f'] = rp['fmt']
                    pin['t'] = rp['team']
                    pin['a'] = rp['ace']
                    pin['id'] = rp['tid']
                elif kd in ('item', 'hidden', 'later', 'postgame'):
                    if rp.get('item'):
                        pin['it'] = rp['item']
                    if kd == 'later':
                        pin['hm'] = rp.get('hm', 'Surf')
                        pin['hc'] = rp.get('hm_ch', '')
                        pin['ok'] = rp.get('orig_k', 'item')
                    elif kd == 'postgame' and rp.get('unlock'):
                        pin['unlock'] = rp['unlock']
                pins_out.append(pin)

        # Gather all overlapping chunks (+ 1-ring neighbors on multi-zone matrices for zero dark borders!)
        cx_lo = max(0, int((w_min_x + 256.0) // 512.0) - 1)
        cx_hi = min(mw - 1, int((w_max_x + 256.0) // 512.0) + 1)
        cz_lo = max(0, int((w_min_z + 256.0) // 512.0) - 1)
        cz_hi = min(mh - 1, int((w_max_z + 256.0) // 512.0) + 1)
        render_cells = []
        neighbor_areas = set()
        for z in range(cz_lo, cz_hi + 1):
            for x in range(cx_lo, cx_hi + 1):
                idx = z * mw + x
                cid = cids[idx]
                _UNOVA_SEA_ZONES = (463, 465, 421, 423, 387, 238)
                if cid == 0xFFFFFFFF or cid >= len(map_narc.files):
                    # In-game Unova land overworld (mat 0) fills empty L-corner cells with dense forest border chunk 104!
                    if mat_id == 0 and is_ext and zid not in _UNOVA_SEA_ZONES:
                        render_cells.append((x, z, 104, area_id, 0.0))
                    continue
                nzid = zids[idx] if hh else zid
                narea = struct.unpack_from('<H', zdata, nzid * 48 + 2)[0] if nzid < n_zones else area_id
                if narea != area_id:
                    neighbor_areas.add(narea)
                render_cells.append((x, z, cid, narea, 0.0))
                # Half-modeled Unova border chunks (e.g. Route 23 southern cliffs cid 383/384):
                # lay dense forest chunk 104 slightly underneath (y = -1.0) so unmodeled back halves never expose void!
                if mat_id == 0 and is_ext and hh and nzid == 0xFFFFFFFF and cid != 104 and zid not in _UNOVA_SEA_ZONES:
                    render_cells.append((x, z, 104, area_id, -1.0))

        # Build extra variant render specs (identical viewport bounds so pins stay 100% aligned!)
        alt_variants = []
        if vspecs:
            base_area_id = struct.unpack_from('<H', rec, 2)[0]
            for vsuf, vlbl, vmat, vaoff in vspecs:
                if not vsuf:
                    continue
                v_area = base_area_id + vaoff
                if v_area * 10 + 10 > len(area_raw) or vmat >= len(mat_narc.files):
                    continue
                _, v_tex, _, _ = struct.unpack_from('<HHHB', area_raw, v_area * 10)
                vmd = bytes(mat_narc.files[vmat])
                _vhh, vmw, vmh = struct.unpack_from('<IHH', vmd, 0)
                vcids = struct.unpack_from(f'<{vmw * vmh}I', vmd, 8)
                vcells = []
                for vz in range(cz_lo, min(vmh - 1, cz_hi) + 1):
                    for vx in range(cx_lo, min(vmw - 1, cx_hi) + 1):
                        vcid = vcids[vz * vmw + vx]
                        if vcid != 0xFFFFFFFF and vcid < len(map_narc.files):
                            vcells.append((vx, vz, vcid, v_area))
                if vcells:
                    alt_variants.append({
                        'suffix': vsuf,
                        'label': vlbl,
                        'tex_id': v_tex,
                        'render_cells': vcells,
                    })

        return {
            'ch': ch_id,
            'zid': zid,
            'title': title,
            'subtitle': subtitle,
            'enc_id': enc_id if has_enc else -1,
            'region': 'Johto' if ch_id in ('ch-11', 'ch-12', 'ch-13') else 'Unova',
            'w': img_w,
            'h': img_h,
            'w_min_x': w_min_x,
            'w_min_z': w_min_z,
            'scale': scale,
            'tilt': tilt,
            'tex_id': tex_id,
            'bg_rgb': bg_rgb,
            'neighbor_areas': sorted(neighbor_areas),
            'render_cells': render_cells,
            'pins': pins_out,
            'primary_variant_label': vspecs[0][1] if vspecs else '',
            'alt_variants': alt_variants,
        }

    def _run_render_png(out_png: Path, job: dict, tex_id: int, render_cells: list) -> bool:
        with tempfile.TemporaryDirectory() as td:
            bg_r, bg_g, bg_b = job.get('bg_rgb', (12, 20, 16))
            cmd = [
                str(RENDERER), str(out_png),
                str(job['w']), str(job['h']),
                f"{job['w_min_x']:.2f}", f"{job['w_min_z']:.2f}",
                f"{job['scale']:.5f}", f"{job['tilt']:.4f}",
                '-bg', str(bg_r), str(bg_g), str(bg_b),
            ]
            if 'height_range' in job:
                cmd += ['-height', *map(str, job['height_range'])]
            used_tex = set()
            if tex_id < len(tex_narc.files) and len(tex_narc.files[tex_id]) >= 16:
                p = os.path.join(td, f'tex_{tex_id}.btx')
                open(p, 'wb').write(tex_narc.files[tex_id])
                cmd += ['-t', p]
                used_tex.add(tex_id)
            for na in job['neighbor_areas']:
                if na * 10 + 10 <= len(area_raw):
                    ntex = struct.unpack_from('<H', area_raw, na * 10 + 2)[0]
                    if ntex not in used_tex and ntex < len(tex_narc.files) and len(tex_narc.files[ntex]) >= 16:
                        p = os.path.join(td, f'ntex_{ntex}.btx')
                        open(p, 'wb').write(tex_narc.files[ntex])
                        cmd += ['-t', p]
                        used_tex.add(ntex)

            prop_jobs = []
            n_chunks = 0
            for cell_tup in render_cells:
                cx, cz, cid, cell_area = cell_tup[:4]
                cy_off = cell_tup[4] if len(cell_tup) > 4 else 0.0
                ch = bytes(map_narc.files[cid])
                magic = ch[:2]
                if magic not in PROP_OFFSETS or len(ch) < 16:
                    continue
                o0, o1 = struct.unpack_from('<II', ch, 4)
                bmd = ch[o0:o1]
                if len(bmd) < 16 or bmd[:4] != b'BMD0':
                    continue
                if job['zid'] == 97:
                    bmd = _lift_bmd_vtx_colors(bmd, min_rgb=(15, 14, 13))
                elif job['zid'] == 121:
                    bmd = _lift_bmd_vtx_colors(bmd, min_rgb=(19, 19, 21))
                bf = os.path.join(td, f'c_{cx}_{cz}_{cid}_{n_chunks}.bmd')
                open(bf, 'wb').write(bmd)
                wx, wz = cx * 512.0, cz * 512.0
                cmd += ['-m', bf, f'{wx:.1f}', f'{cy_off:.1f}', f'{wz:.1f}', '0']
                n_chunks += 1
                if cy_off < 0.0:
                    continue
                po0, po1 = PROP_OFFSETS[magic]
                if po0 + 4 <= len(ch):
                    p_start = struct.unpack_from('<I', ch, po0)[0]
                    p_end = struct.unpack_from('<I', ch, po1)[0] if (magic != b'NG' and po1 + 4 <= len(ch)) else len(ch)
                    if p_start < p_end <= len(ch):
                        bld = ch[p_start:p_end]
                        if len(bld) >= 4:
                            pcnt = struct.unpack_from('<I', bld, 0)[0]
                            if pcnt < 500:
                                for pi in range(pcnt):
                                    if 4 + (pi + 1) * 16 > len(bld):
                                        break
                                    bx, by, bz, rot, hi, lo = struct.unpack_from('<iiiHBB', bld, 4 + pi * 16)
                                    rid = lo | (hi << 8)
                                    prop_jobs.append((cell_area, rid, wx + bx / 4096.0, by / 4096.0, wz - bz / 4096.0, rot * 360.0 / 65536.0))

            if n_chunks == 0:
                return False

            by_bundle: dict[tuple[int, int], list] = defaultdict(list)
            for cell_area, rid, px, py, pz, deg in prop_jobs:
                if cell_area * 10 + 10 > len(area_raw):
                    continue
                pb, _, _, ext_f = struct.unpack_from('<HHHB', area_raw, cell_area * 10)
                by_bundle[(ext_f, pb)].append((rid, px, py, pz, deg))

            for (ext_f, pb), items in by_bundle.items():
                pmap = get_props(ext_f, pb)
                if not pmap:
                    continue
                ptex_narc = ext_ptex_narc if ext_f else int_ptex_narc
                if pb < len(ptex_narc.files) and len(ptex_narc.files[pb]) >= 16:
                    ptf = os.path.join(td, f'pt_{ext_f}_{pb}.btx')
                    open(ptf, 'wb').write(ptex_narc.files[pb])
                    cmd += ['-b', ptf]
                pfiles = {}
                for rid, mbytes in pmap.items():
                    pf = os.path.join(td, f'pr_{ext_f}_{pb}_{rid}.bmd')
                    open(pf, 'wb').write(mbytes)
                    pfiles[rid] = pf
                for rid, px, py, pz, deg in items:
                    if rid in pfiles:
                        cmd += ['-m', pfiles[rid], f'{px:.2f}', f'{py:.2f}', f'{pz:.2f}', f'{deg:.2f}']

            if job['zid'] == 121 and len(opelucid_narc.files) >= 15:
                # Opelucid Gym twin mechanical dragon statues (exact Overlay 99 world positions):
                #   a/1/6/0[0..3] (emy_dra_body01..04) at (256, 0, 256) -> renderer (0, 0, 0)
                #   a/1/6/0[14]   (hero_dra_move)      at (256, 0, 768) -> renderer (0, 0, 512)
                for di in range(4):
                    eb = _mask_bmd_nodes(bytes(opelucid_narc.files[di]), _OPELUCID_EMY_HIDE_NODES)
                    ef = os.path.join(td, f'op_emy_{di}.bmd')
                    open(ef, 'wb').write(eb)
                    cmd += ['-m', ef, '0.0', '0.0', '0.0', '0']
                hb = _lift_bmd_vtx_colors(
                    _mask_bmd_nodes(bytes(opelucid_narc.files[14]), _OPELUCID_HERO_HIDE_NODES),
                    min_rgb=(10, 10, 12),
                )
                hf = os.path.join(td, 'op_hero.bmd')
                open(hf, 'wb').write(hb)
                cmd += ['-m', hf, '0.0', '0.0', '512.0', '0']

            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode != 0 or not out_png.exists():
                print(f'  [WARN] Zone {job["zid"]} ({out_png.name}) failed: rc={r.returncode} {r.stderr.strip()}')
                return False
            if job['zid'] == 206:
                _cap_dragonspiral_tower(out_png, job, is_winter=('_v1' in out_png.stem))
            return True

    # Refresh the three walkthrough diagrams independently of the flat atlas export.
    if '--castelia-floors' in sys.argv:
        from PIL import Image

        gym = prepare_zone_job('ch-3', 29, 'Castelia Gym', 'Castelia City', is_interior_modal=True)
        if not gym:
            raise RuntimeError('Missing Castelia Gym model')
        dest = REPO / 'web' / 'src' / 'assets' / 'castelia'
        dest.mkdir(parents=True, exist_ok=True)
        # Prop origins in map cell 857 are 160 world units apart. Keep the same
        # projection on every level so the guide can place its arrows in map space.
        with tempfile.TemporaryDirectory() as tmp:
            for floor, y in enumerate((0, 160, 320), 1):
                deck = dict(gym, w=1024, h=800, scale=2, tilt=0.45, w_min_x=-256,
                            w_min_z=-284 - 0.45 * y, height_range=(y - 12, y + 75),
                            bg_rgb=(13, 17, 26))
                png = Path(tmp) / f'gym-{floor}.png'
                if not _run_render_png(png, deck, gym['tex_id'], gym['render_cells']):
                    raise RuntimeError(f'Could not render Castelia Gym {floor}F')
                with Image.open(png) as frame:
                    frame.save(dest / f'gym-{floor}.webp', quality=90)
        return

    def execute_render(job: dict) -> dict | None:
        zid = job['zid']
        out_png = MAPS_DIR / f'z_{zid}.png'
        _FORCE_REROLL_ZIDS: set[int] = set()
        def _png_dims_match(p: Path, tw: int, th: int) -> bool:
            if not p.exists():
                return False
            try:
                hdr = p.read_bytes()[:24]
                dw, dh = struct.unpack('>II', hdr[16:24])
                return dw == tw and dh == th
            except Exception:
                return False

        force_render = (zid in ZONE_VARIANT_SPECS) or (zid in _FORCE_REROLL_ZIDS) or not _png_dims_match(out_png, job['w'], job['h'])
        if not (pins_only and not force_render and out_png.exists()):
            if not _run_render_png(out_png, job, job['tex_id'], job['render_cells']):
                return None

        variants_out = []
        if job.get('alt_variants'):
            variants_out.append({'k': str(zid), 'l': job['primary_variant_label'], 'file': f'z_{zid}.png'})
            for av in job['alt_variants']:
                v_png = MAPS_DIR / f'z_{zid}_{av["suffix"]}.png'
                if _run_render_png(v_png, job, av['tex_id'], av['render_cells']):
                    variants_out.append({'k': f'{zid}_{av["suffix"]}', 'l': av['label'], 'file': v_png.name})

        res = {
            'ch': job['ch'],
            'zid': zid,
            'title': job['title'],
            'subtitle': job['subtitle'],
            'enc_id': job['enc_id'],
            'region': job['region'],
            'file': f'z_{zid}.png',
            'w': job['w'],
            'h': job['h'],
            'w_min_x': round(float(job['w_min_x']), 3),
            'w_min_z': round(float(job['w_min_z']), 3),
            'scale': round(float(job['scale']), 6),
            'tilt': round(float(job['tilt']), 4),
            'bytes': out_png.stat().st_size,
            'pins': job['pins'],
        }
        if job.get('interior'):
            res['interior'] = True
            res['parent_zid'] = job['parent_zid']
            res['parent_title'] = job['parent_title']
            if job.get('floors'):
                res['floors'] = job['floors']
            if job.get('boss_anchor'):
                res['boss_anchor'] = job['boss_anchor']
        if len(variants_out) > 1:
            res['variants'] = variants_out
        return res

    jobs = []
    seen_zids = set()
    for ch_id, specs in CHAPTER_MAP_SPECS:
        for zid, title, sub in specs:
            if zid in seen_zids:
                continue
            seen_zids.add(zid)
            j = prepare_zone_job(ch_id, zid, title, sub, is_interior_modal=False)
            if j:
                jobs.append(j)
            else:
                print(f'  [SKIP] Zone {zid} ({title}) has no renderable chunks!')

    # Queue all discovered building interior maps (modal-only!)
    for izid, imeta in sorted(interior_meta_by_zid.items()):
        if izid in seen_zids:
            continue
        seen_zids.add(izid)
        j = prepare_zone_job(
            imeta['ch'],
            izid,
            imeta['title'],
            imeta['parent_title'],
            is_interior_modal=True,
        )
        if j:
            j['interior'] = True
            j['parent_zid'] = imeta['parent_zid']
            j['parent_title'] = imeta['parent_title']
            j['floors'] = imeta['floors']
            j['boss_anchor'] = imeta['boss_anchor']
            jobs.append(j)
        else:
            print(f'  [SKIP-INT] Interior zone {izid} ({imeta["title"]}) has no renderable chunks!')

    if pins_dump_path is not None:
        dump_out = [
            {
                'zid': j['zid'],
                'title': j['title'],
                'subtitle': j['subtitle'],
                'w': j['w'],
                'h': j['h'],
                'w_min_x': round(float(j['w_min_x']), 3),
                'w_min_z': round(float(j['w_min_z']), 3),
                'scale': round(float(j['scale']), 6),
                'tilt': round(float(j['tilt']), 4),
                'interior': bool(j.get('interior')),
                'parent_zid': j.get('parent_zid'),
                'parent_title': j.get('parent_title'),
                'floors': j.get('floors'),
                'pins': j['pins'],
            }
            for j in jobs
        ]
        pins_dump_path.parent.mkdir(parents=True, exist_ok=True)
        pins_dump_path.write_text(json.dumps(dump_out, separators=(',', ':')), encoding='utf-8')
        print(f'[maps] Dumped pin geometry for {len(dump_out)} maps to {pins_dump_path}')
        if only_zids is None:
            return

    if only_zids is not None:
        jobs = [j for j in jobs if j['zid'] in only_zids]

    print(f'[maps] Prepared {len(jobs)} maps (incl. {sum(1 for j in jobs if j.get("interior"))} building interiors) across 13 chapters; rendering with 8 threads...')
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for res in ex.map(execute_render, jobs):
            if res:
                results.append(res)

    manifest_path = MAPS_DIR / 'maps_manifest.json'
    with open(manifest_path, 'w') as f:
        json.dump(results, f, separators=(',', ':'))

    total_kb = sum(r['bytes'] for r in results) / 1024.0
    n_tr = sum(sum(1 for p in r['pins'] if p['k'] == 'trainer') for r in results)
    n_it = sum(sum(1 for p in r['pins'] if p['k'] == 'item') for r in results)
    n_hi = sum(sum(1 for p in r['pins'] if p['k'] == 'hidden') for r in results)
    n_lt = sum(sum(1 for p in r['pins'] if p['k'] == 'later') for r in results)
    n_gr = sum(sum(1 for p in r['pins'] if p['k'] == 'grotto') for r in results)
    n_wp = sum(sum(1 for p in r['pins'] if p['k'] == 'warp') for r in results)
    n_ev = sum(sum(1 for p in r['pins'] if p['k'] == 'event') for r in results)
    n_st = sum(sum(1 for p in r['pins'] if p['k'] == 'static') for r in results)
    n_gf = sum(sum(1 for p in r['pins'] if p['k'] == 'gift') for r in results)
    print(f'[maps] DONE! Rendered {len(results)}/{len(jobs)} maps ({total_kb/1024.0:.2f} MB total PNGs, avg {total_kb/max(1,len(results)):.1f} KB/map)')
    print(f'[maps] POIs pinned: {n_ev} Story Events · {n_st} Static Mons · {n_gf} Gift NPCs · {n_it} Items · {n_hi} Hidden · {n_lt} Later-HM · {n_tr} Trainers · {n_gr} Grottos · {n_wp} Exits')


if __name__ == '__main__':
    main()
