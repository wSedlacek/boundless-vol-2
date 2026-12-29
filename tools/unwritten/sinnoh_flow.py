"""Locate Griseous Platinum story checkpoints in the staged Unwritten field.

This checks wiring only. Conditions, outcomes and actual play require replays.
"""

from collections import Counter
import json
import re
import struct
import subprocess
from zipfile import ZipFile

from ndspy.narc import NARC

from tools.port.banner3d.rom import file_from_pak
from tools.unwritten.field_events import entry_offset, script_entries
from tools.unwritten.import_sinnoh_maps import ROOT, SCHEMA, SOURCE_SHA256, UPSTREAM
from tools.unwritten import (
    sinnoh_backgrounds,
    sinnoh_grotto as grotto,
    sinnoh_events as special,
    sinnoh_shaymin as shaymin,
    sinnoh_rotom as rotom,
    sinnoh_coronet as mountain,
    sinnoh_distortion as distortion,
    sinnoh_sunyshore as sun,
    sinnoh_league as league,
    sinnoh_frontier as frontier,
    sinnoh_moon as moon,
    sinnoh_stark as stark,
    sinnoh_lakes as lakes,
    sinnoh_snowpoint as snowpoint,
    sinnoh_canalave as canalave,
    sinnoh_galactic as galactic,
    sinnoh_hearthome as hearthome,
    sinnoh_celestic as celestic,
    sinnoh_veilstone as veilstone,
    sinnoh_pastoria as pastoria,
)
from tools.unwritten.sinnoh import WARP, ZONE_BASE
from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_HABITAT_TABLE_FILE as TABLE, UNWRITTEN_SINNOH_NEWS_FILE
from tools.unwritten import build_unwritten_pak as pak
from tools.unwritten.sinnoh_sandgem import SANDGEM, LAB
from tools.unwritten.sinnoh_verity import LAKE_VERITY
from tools.unwritten.sinnoh_floaroma import FACTORY, WINDWORKS
from tools.unwritten.sinnoh_actors import ACTOR_BASE, ACTOR_COUNT, DAWN
from tools.unwritten.sinnoh_twinleaf import (
    BEDROOM,
    DOWNSTAIRS,
    OPENING,
    RIVAL_ROOM,
    TWINLEAF,
)
from tools.unwritten.story_scripts import OP_ACTOR_NEW, parse_entity_table
from tools.unwritten.story_johto_siege import OP_MAP_CHANGE_CORE
from tools.workspace import resolve_upstream_dir

# Source frame script -> Unwritten opening stage. Local script numbers change
# when the compiler adds conversations and trainer sight lines.
FRAMES = {
    (special.PAL_PARK, 10): (special.WORK_LOCAL_SCENE, 1),
    (rotom.ROOM, 11): (rotom.VISIT, 1),
    (distortion.DEPTHS, 3): (distortion.WORK_LOCAL_SCENE, 1),
    (galactic.SOUTH_GATE, 6): (galactic.WORK_LOCAL_SCENE, 2),
    (moon.INN, 2): (moon.DREAM, moon.READY),
    (moon.INN, 3): (moon.DREAM, moon.WAKING),
    (moon.CITY, 23): (moon.DREAM, moon.AWAKE),
    (stark.FOYER, 2): stark.RAID,
    (stark.CHAMBER, 5): stark.STONE,
    (stark.OUTSIDE, 4): stark.ARREST,
    (stark.CLUB, 3): stark.RETURN,
    (celestic.TOWN, 5): celestic.SURF,
    (hearthome.ENTRANCE, 3): (hearthome.BRIEFED, 0),
    (frontier.FIGHT_AREA, 1): frontier.NATIONAL,
    (mountain.WORLD + 1, 2): mountain.LOWER,
    (mountain.RIFT, 1): mountain.RITUAL,
    (mountain.WORLD, 3): mountain.ARRIVAL,
    (BEDROOM, 3): 0,
    (DOWNSTAIRS, 2): 2,
    (RIVAL_ROOM, 1): 5,
    (DOWNSTAIRS, 3): 9,
    (LAKE_VERITY, 3): 12,
    (LAB, 2): 14,
    **{(room, 2): league.AARON + 2 * i for i, room in enumerate(league.MEMBERS)},
    (league.CHAMPION, 2): league.CYNTHIA,
    (league.CORRIDOR, 1): league.RECORD,
    (league.HALL, 1): league.INDUCT,
    (sun.CITY, 1): sun.ARRIVAL,
    (LAB, 15): distortion.ROWAN,
    (distortion.SPRING, 1): distortion.RETURN,
    (SANDGEM, 3): 15,
    (FACTORY, 2): 35,
    (WINDWORKS, 8): 37,
    (galactic.LOBBY, 5): galactic.ARRIVAL,
    (hearthome.HALL, 1): hearthome.CONTEST,
    (veilstone.CITY, 29): veilstone.REWARD,
    (veilstone.WAREHOUSE, 2): veilstone.INSIDE,
    (pastoria.CITY, 19): pastoria.REWARD,
    (canalave.READING_ROOM, 2): canalave.MEETING,
    (canalave.CITY, 5): canalave.TREMOR,
    (lakes.RAID, 5): lakes.RESCUE,
    (snowpoint.LAKE, 1): snowpoint.REWARD,
    (canalave.CITY, 4): canalave.REWARD,
}


def locate(beat, zone, zones, source, table, overlay_objects=()):
    if "warp" in beat:
        dest = ZONE_BASE + zones[beat["to"]]
        targets = []
        for door, record in zip(source["warps"], table["warps"], strict=True):
            target, _, direction, transition, _, x, _, z, *_ = WARP.unpack(record)
            tile = [x // 16, z // 16]
            # The reference uses both the landing and the flight for stairs.
            if transition == 2:
                landing = [tile[0] + (-1 if direction == 3 else 1), tile[1]]
                if landing != door[:2]:
                    raise ValueError(f"Stairs displaced in zone {zone}")
                if landing == beat["warp"]:
                    tile = landing
            elif transition == 1 and direction == 2:
                tile[1] -= 1
            if tile == beat["warp"]:
                targets.append(target)
        if len(targets) > 1 or beat.get("expect") == "off":
            return "requires state", None
        return ("warp target" if targets == [dest] else "missing warp"), None
    if "frame" in beat:
        stage = FRAMES.get((zone, beat["frame"]))
        if stage is None:
            return "unmapped scene", None
        init = table["trailer"]
        if init[:2] == b"\x01\0":
            pos = 6 + struct.unpack_from("<I", init, 2)[0]
            while struct.unpack_from("<H", init, pos)[0]:
                var, value, script = struct.unpack_from("<3H", init, pos)
                expected = stage if isinstance(stage, tuple) else (OPENING, stage)
                if (var, value) == expected:
                    return "scene hook", script
                pos += 6
        return "missing scene", None
    if "talk" in beat:
        if zone == stark.CLUB and 2 <= beat["talk"] <= 5:
            position = next(o[12:14] for o in source["objects"] if o[0] == beat["talk"])
            for team, graphic, _, _ in stark.CLUB_SEATS[beat["talk"] - 2]:
                if f"T:PTRAINER_{team}" not in beat.get("must", []):
                    continue
                for npc in table["npcs"]:
                    if struct.unpack_from("<H24xHH", npc, 2) == (
                        ACTOR_BASE + graphic,
                        *position,
                    ):
                        return "Battleground roster", struct.unpack_from("<H", npc, 10)[
                            0
                        ]
        actors = {
            (
                DAWN
                if zone in (LAKE_VERITY, lakes.RAID) and obj[1] == 101
                else ACTOR_BASE + obj[1],
                *obj[12:14],
            )
            for obj in source["objects"]
            if obj[0] == beat["talk"]
        }
        for npc in table["npcs"]:
            if struct.unpack_from("<H24xHH", npc, 2) in actors:
                return "actor position", struct.unpack_from("<H", npc, 10)[0]
        # Overlay 9 spawns these actors outside the normal map event bank.
        for obj in overlay_objects:
            if obj["local_id"] != beat["talk"]:
                continue
            x, z = obj["x_local"], obj["z_local"]
            if "at" in beat and abs(beat["at"][0] - x) + abs(beat["at"][1] - z) != 1:
                continue
            for row in table["npcs"]:
                if struct.unpack_from("<H24xHH", row, 2) == (
                    ACTOR_BASE + obj["gfx"],
                    x,
                    z,
                ):
                    return "overlay actor position", struct.unpack_from("<H", row, 10)[
                        0
                    ]
        return "no static actor", None
    if "trigger" in beat:
        rects = [row[1:5] for row in source["triggers"] if row[0] == beat["trigger"]]
        if zone == TWINLEAF and beat["trigger"] == 4:
            # Each lane has its own return movement before Barry leaves home.
            ((left, north, width, height),) = rects
            lanes = {}
            for record in table["triggers"]:
                script, stage, work, _, _, x, z, w, h, y, _ = struct.unpack(
                    "<11H", record
                )
                if (
                    x < left + width
                    and left < x + w
                    and z < north + height
                    and north < z + h
                ):
                    if (
                        (w, h, y, work) != (1, 1, 16, OPENING)
                        or not script
                        or (x, stage) in lanes
                    ):
                        raise ValueError("Unexpected Twinleaf exit trigger")
                    lanes[x, stage] = script
            if set(lanes) != {
                (x, stage) for x in range(left, left + width) for stage in (4, 5)
            }:
                raise ValueError(
                    "Twinleaf north exit must open in all lanes after Barry leaves"
                )
            return "lane triggers", None
        for record in table["triggers"]:
            x, z, w, h = struct.unpack_from("<4H", record, 10)
            if [x, z, w, h] in rects and (
                "at" not in beat
                or x <= beat["at"][0] < x + w
                and z <= beat["at"][1] < z + h
            ):
                return "trigger bounds", struct.unpack_from("<H", record)[0]
        return "no matching bounds", None
    return "script or special event", None


def verify_defog(archive, narc, headers, scripts, romfs):
    from tools.unwritten.base_lib import decode_gen5_text
    from tools.unwritten import sinnoh_defog as hm
    from tools.unwritten.story_scripts import OP_WORK_CMP_CONST
    from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_BADGE_STAGES

    table = (romfs / "boundless_al8.bin").read_bytes()
    if not table.endswith(hm.ENTRY + bytes(8)):
        raise ValueError("Missing HM08 in the staged machine table")
    items = narc("a/0/2/4")
    if (
        items[hm.ITEM] != items[1178]
        or decode_gen5_text(narc("a/0/0/2")[64])[hm.ITEM] != "HM08"
    ):
        raise ValueError("Missing Defog item definition")
    compat = narc("a/0/2/5")[-2]
    stride = struct.unpack_from("<H", compat, 6)[0]
    start = 8 + (hm.BIT - 101) * stride
    for species, flag in enumerate(archive.read("defog.bin")):
        if (compat[start + species // 8] >> (species % 8)) & 1 != flag:
            raise ValueError(f"Wrong Defog compatibility for {species}")
    header = pak.ZONE_STRUCT.unpack_from(headers, ZONE_BASE * pak.ZONE_STRUCT.size)
    bank = scripts[header[4] - 1]
    body = bank[entry_offset(bank, 0) :]
    badge = struct.pack("<3H", OP_WORK_CMP_CONST, OPENING, UNWRITTEN_SINNOH_BADGE_STAGES[2])
    if not 0 <= body.find(badge) < body.find(struct.pack("<3H", 0x136, 0, 0)):
        raise ValueError("Missing Defog Relic Badge check")


def verify_weather(archive, data, headers, narc):
    from tools.unwritten.sinnoh import FIELD_WEATHER

    (flash,) = narc("a/1/4/9")
    dark = [
        (zone - ZONE_BASE, flags)
        for zone, flags in struct.iter_unpack("<HH", flash)
        if zone >= ZONE_BASE
    ]
    if dark != [
        (i, 2 if i in (89, 90) else 1)
        for i, z in enumerate(data["zones"])
        if z["weather"] == 16 or i in (89, 90)
    ]:
        raise ValueError("Wrong Sinnoh Flash permissions")
    days, records, chances = narc("a/0/9/6")
    if len(chances) != 384 or chances != archive.read("wild/calendar.bin"):
        raise ValueError("Wrong Sinnoh daily encounter modifiers")
    (count,) = struct.unpack_from("<H", records)
    rows = list(struct.iter_unpack("<HH", records[2:]))
    if count != 29 or len(rows) != count or len(dict(rows)) != count:
        raise ValueError("Invalid Unwritten weather calendar")
    if any(zone >= ZONE_BASE for zone, _ in rows[:24]):
        raise ValueError("Sinnoh weather overwrites an existing calendar entry")
    offsets = dict(rows[24:])
    daily = archive.read("weather.bin")
    for i, zone in enumerate(data["zones"]):
        weather = zone["weather"]
        zid = ZONE_BASE + i
        header = pak.ZONE_STRUCT.unpack_from(headers, zid * pak.ZONE_STRUCT.size)
        if (header[15] & 63) != FIELD_WEATHER.get(weather, 0):
            raise ValueError(f"Weather mismatch in Sinnoh zone {i}")
        if 32 <= weather <= 36:
            start = offsets.pop(zid)
            expected = bytes(FIELD_WEATHER[w] for w in daily[weather - 32 :: 5])
            if len(expected) != 366 or days[start : start + 366] != expected:
                raise ValueError(f"Wrong daily weather in Sinnoh zone {i}")
    if offsets:
        raise ValueError("Unreferenced Sinnoh calendar entries")


def verify_outbreaks(archive, data, headers, entities, scripts, matrices, lands):
    from tools.unwritten import hgss_to_bw2_map as maps
    from tools.unwritten.sinnoh_extra_actors import HABITATS
    from tools.unwritten.sinnoh import top_terrain
    from tools.unwritten.sinnoh_sandgem import DAWN_HOUSE, OUTBREAK_NEWS
    from tools.unwritten.story_scripts import OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION

    header = pak.ZONE_STRUCT.unpack_from(
        headers, (ZONE_BASE + DAWN_HOUSE) * pak.ZONE_STRUCT.size
    )
    chunk = struct.unpack_from("<I", matrices[header[3]], 8)[0]
    floor = top_terrain(lands[chunk])
    actors = parse_entity_table(entities[header[12]])["npcs"]
    expected = data["events"][data["zones"][DAWN_HOUSE]["events"]]["objects"]
    if len(actors) != len(expected):
        raise ValueError("Missing family in Dawn's house")
    for obj in expected:
        x, z = obj[12:14]
        tile = maps.decode_bw2_sec1_tile(floor, x, z)
        if (
            tile["blocked"]
            or abs(tile["y_world"]) > 0.1
            or not any(struct.unpack_from("<HH", row, 28) == (x, z) for row in actors)
        ):
            raise ValueError(f"Incorrect placement in Dawn's house at {(x, z)}")
    script = scripts[header[4]]
    # Outbreak news and the four Habitat List patrons share one saved word.
    bits = 0
    for room, masks in [(DAWN_HOUSE, (1,))] + [
        (room, (1 << bit, 2 << bit)) for room, (*_, bit, items) in HABITATS.items()
    ]:
        row = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + room) * pak.ZONE_STRUCT.size
        )
        body = scripts[row[4]]
        if struct.pack("<HH", OP_WORK_SET_CONST, OUTBREAK_NEWS) in body:
            raise ValueError(f"Destructive Habitat List receipt write in {room}")
        if (
            room != DAWN_HOUSE
            and struct.pack("<3H", OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION, 0x2D1)
            not in body
        ):
            raise ValueError(f"Missing Habitat List check in {room}")
        for mask in masks:
            if (
                bits & mask
                or struct.pack("<6H", 0x29, 0x8010, OUTBREAK_NEWS, 0x12, 0x8010, mask)
                not in body
                or struct.pack("<3H", 0x13, OUTBREAK_NEWS, mask) not in body
            ):
                raise ValueError(f"Invalid Habitat List receipt {mask:#x} in {room}")
            bits |= mask
    if bits != 0x1FF:
        raise ValueError("Missing outbreak or Habitat List receipt")
    for location in data["outbreaks"]:
        wild = data["zones"][location]["wild"]
        species = struct.unpack_from(
            "<I", archive.read(f"wild/source/{wild}.bin"), 100
        )[0]
        if struct.pack("<HBH", 0x57, 0, species) not in script:
            raise ValueError(f"Missing Sandgem outbreak report for zone {location}")


def verify_field_bindings(archive, data, stats, headers, matrices, lands):
    from tools.unwritten.sinnoh import VOID, top_terrain

    # Reforged seals Eterna's former north exit. All other doors must work.
    if stats["disabled_warps"] != [[67, 1, 68, 0]]:
        raise ValueError(f"Unexpected disabled Sinnoh warps: {stats['disabled_warps']}")
    missing = {(r["area"], r["index"]) for r in data["missing_bindings"]}
    if any(r["kind"] != "land" for r in data["missing_bindings"]):
        raise ValueError("A Sinnoh prop is missing textures")
    unowned = set(data["unbound_chunks"])
    scenery = set()
    for mid, meta in enumerate(data["matrices"]):
        if not meta["zones"]:
            continue
        source = archive.read(f"matrix/{mid}.bin")
        _, _, w, h = struct.unpack_from("<4H", source)
        chunks = struct.unpack_from(f"<{w * h}I", source, 8)
        for room in meta["zones"]:
            zone = data["zones"][room]
            for chunk in chunks:
                if (zone["area"], chunk) in missing:
                    # Legacy Eterna, three unused Mystery Zones and an unused
                    # Distortion World room have no playable events in Reforged.
                    if (
                        room not in (68, 250, 324, 325, 578)
                        or data["events"][zone["events"]]["objects"]
                    ):
                        raise ValueError(
                            f"Missing terrain binding in Sinnoh room {room}, chunk {chunk}"
                        )
        header = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + meta["zones"][0]) * pak.ZONE_STRUCT.size
        )
        matrix = matrices[header[3]]
        for cell, chunk in enumerate(chunks):
            if chunk not in unowned:
                continue
            index = struct.unpack_from("<I", matrix, 8 + cell * 4)[0]
            if (
                not matrix[0]
                or struct.unpack_from("<I", matrix, 8 + (w * h + cell) * 4)[0] != VOID
            ):
                raise ValueError(f"Unbound Sinnoh land {chunk} has a playable zone")
            grid = top_terrain(lands[index])
            if any(not grid[10 + tile * 8] & 1 for tile in range(1024)):
                raise ValueError(
                    f"Walkable scenery in Sinnoh matrix {mid}, chunk {chunk}"
                )
            scenery.add(chunk)
    print(
        f"Verified {len(scenery)} unowned scenery chunks and all disabled warp destinations."
    )


def verify_encounter_tiles(archive, zones, headers, matrices, lands):
    from tools.unwritten.sinnoh import top_terrain

    flags = archive.read("wild/behavior.bin")
    checked = 0
    for zone, meta in enumerate(zones):
        if meta["wild"] == 0xFFFF:
            continue
        zid = ZONE_BASE + zone
        header = pak.ZONE_STRUCT.unpack_from(headers, zid * pak.ZONE_STRUCT.size)
        matrix = matrices[header[3]]
        source = archive.read(f"matrix/{meta['matrix']}.bin")
        owners, _, width, height = struct.unpack_from("<4H", matrix)
        cells = width * height
        for cell in range(cells):
            if (
                owners
                and struct.unpack_from("<I", matrix, 8 + 4 * (cells + cell))[0] != zid
            ):
                continue
            index = struct.unpack_from("<I", matrix, 8 + 4 * cell)[0]
            if index == 0xFFFFFFFF:
                continue
            original = struct.unpack_from("<I", source, 8 + 4 * cell)[0]
            permissions = archive.read(f"permissions/{original}.per")
            grid = top_terrain(lands[index])
            for k, (behavior, surface) in enumerate(
                struct.iter_unpack("<BB", permissions)
            ):
                if surface & 0x80:
                    continue
                # Reforged overlay 6 checks marsh ground before the ARM9 behavior flags.
                kind = 2 if (surface & 0x3F) in (0x33, 0x34) else flags[behavior] & 3
                expected = ("none", "none", "land", "surf")[kind]
                tile_flags = grid[10 + 8 * k]
                actual = "none"
                if tile_flags & 4 and not tile_flags & 1:
                    actual = "surf" if tile_flags & 2 else "land"
                if actual != expected:
                    raise ValueError(
                        f"Zone {zone}, cell {cell}, tile {k}: expected {expected} encounters, got {actual}"
                    )
                checked += 1
    return checked


def verify_timed_encounters(archive, wild):
    rates = wild[-184]
    if (
        len(rates) != 988
        or rates != archive.read("wild/source/safari.bin")
        or any(
            rates[2 * species : 2 * species + 2] != bytes(pair)
            for species, pair in ((193, (75, 120)), (194, (255, 120)), (455, (200, 60)))
        )
    ):
        raise ValueError("Incorrect Great Marsh Safari rates")
    changed = 0
    for i in range(183):
        source = archive.read(f"wild/source/{i}.bin")
        row = wild[-183 + i]
        length = 276 if source[292] or source[336] else 232
        if i == 22:
            length += 158
            tiles = struct.unpack_from(
                "<528H", archive.read("wild/source/coronet.bin"), 12
            )
            active = tuple(
                576 + j for j in range(1088) if row[298 + j // 8] & (1 << (j % 8))
            )
            if (
                active != tiles
                or row[276:298] != bytes([50, 0]) + struct.pack("<HBB", 349, 10, 20) * 5
            ):
                raise ValueError("Incorrect Mt. Coronet Feebas tiles or slots")
        if 23 <= i <= 28:
            length += 128
            daily = struct.unpack("<64I", archive.read("wild/source/marsh.bin"))
            if row[276:] != struct.pack("<64H", *daily):
                raise ValueError(f"Incorrect Great Marsh daily species {i}")
        if len(row) != length:
            raise ValueError(f"Wrong fishing table length {i}")
        for original, rate, offset in ((292, 232, 234), (336, 254, 256), (380, 5, 192)):
            if (row[rate] if rate < len(row) else 0) != source[original]:
                raise ValueError(f"Wrong fishing rate {i}/{original}")
            if source[original]:
                for k in range(5):
                    hi, lo, species = struct.unpack_from(
                        "<BB2xI", source, original + 4 + 8 * k
                    )
                    if struct.unpack_from("<HBB", row, offset + 4 * k) != (
                        species,
                        lo,
                        hi,
                    ):
                        raise ValueError(f"Wrong fishing slot {i}/{original}/{k}")
        if row[:3] != bytes((source[0], 0, 0)):
            raise ValueError(f"Wrong grass rates for Sinnoh table {i}")
        if not source[0]:
            continue
        morning = list(struct.iter_unpack("<II", source[4:100]))
        for period, offset in enumerate((8, 56, 104)):
            slots = morning.copy()
            if period:
                pair = struct.unpack_from("<II", source, 100 + 8 * period)
                slots[2:4] = [(morning[k][0], pair[k - 2]) for k in (2, 3)]
            actual = list(struct.iter_unpack("<HBB", row[offset : offset + 48]))
            if actual != [(sp, level, level) for level, sp in slots]:
                raise ValueError(
                    f"Wrong grass slots for Sinnoh table {i}, period {period}"
                )
        changed += row[8:56] != row[56:104] or row[8:56] != row[104:152]
    print(f"Verified all 183 Reforged wild tables, {changed} with timed replacements.")


def verify_areas(archive, narc, headers):
    markers = list(struct.iter_unpack("<27H", narc("a/0/8/5")[6]))
    table = narc("a/1/7/6")[2494 : 2494 + 1247]
    if len(markers) != 85 or len(table) != 1247:
        raise ValueError("Unexpected Sinnoh Pokédex table dimensions")
    cells = set(struct.iter_unpack("<27H", narc("a/0/8/5")[5]))
    if len({r[4:6] for r in markers}) != 85:
        raise ValueError("Overlapping Sinnoh Pokédex cursor targets")
    if any(
        (*r[:4], *r[2:4] * 3, *r[10:25], r[25] + 8, r[26] + 8) not in cells
        or r[4:6] != r[6:8]
        or r[4:6] != r[8:10]
        or abs(r[4] - r[2]) + abs(r[5] - r[3]) > 3
        for r in markers
    ):
        raise ValueError("Pokédex marker outside the Sinnoh Town Map")
    slots = {r[0] - ZONE_BASE: i for i, r in enumerate(markers)}
    expected = [bytearray(85) for _ in table]
    pages = {}
    visited = set()
    manifest = json.loads(archive.read("manifest.json"))
    zones = manifest["zones"]
    wild = narc("a/1/2/7")
    verify_timed_encounters(archive, wild)
    outbreaks = manifest["outbreaks"]
    if len(set(outbreaks)) != 22:
        raise ValueError("Missing Reforged outbreak routes")
    for zone, data in enumerate(zones):
        if data["wild"] == 0xFFFF:
            continue
        record = pak.ZONE_STRUCT.unpack_from(
            headers, (zone + ZONE_BASE) * pak.ZONE_STRUCT.size
        )
        wild_id = record[11] & 8191
        raw = wild[wild_id]
        if 504 <= zone <= 509 and (
            wild_id - (zone - 504) - 24 != len(wild) - 184 or len(raw) // 232 != 1
        ):
            raise ValueError(f"Invalid native Safari record layout for map {zone}")
        if raw != archive.read(f"wild/{data['wild']}.bin"):
            raise ValueError(f"Wrong wild encounters for Sinnoh map {zone}")
        visited.add(zone + ZONE_BASE)
        page = pages.setdefault(data["label"], {})
        target = zone
        if zone not in slots:
            if 271 <= zone <= 273 or 518 <= zone <= 531:
                target = 267
            elif zone == 513:
                target = 286
            elif 358 <= zone <= 361:
                target = 357
            else:
                (target,) = (z for z in slots if zones[z]["label"] == data["label"])
        for method, offset, count in (
            (0, 8, 12),
            (0, 56, 12),
            (0, 104, 12),
            (3, 152, 5),
            (5, 192, 5),
            (5, 234, 5),
            (5, 256, 5),
            (5, 278, 5),
        ):
            rate = method if offset < 232 else offset - 2
            if offset == 278 and zone != 219:
                continue
            if rate < len(raw) and raw[rate]:
                for i in range(count):
                    species = struct.unpack_from("<H", raw, offset + 4 * i)[0]
                    page.setdefault(species, bytearray(3))[(0, 3, 5).index(method)] = 1
                    expected[species - 1][slots[target]] |= 1 << method
        if zone in outbreaks:
            species_pair = struct.unpack_from(
                "<II", archive.read(f"wild/source/{data['wild']}.bin"), 100
            )
            if raw[4] or struct.unpack_from("<HxxHxxH", raw, 172) != (
                *species_pair,
                outbreaks.index(zone) + 1,
            ):
                raise ValueError(f"Incorrect outbreak assignment for zone {zone}")
            for species in species_pair:
                page.setdefault(species, bytearray(3))[0] = 1
                expected[species - 1][slots[target]] |= 1
        elif raw[180]:
            raise ValueError(f"Unexpected outbreak in zone {zone}")
        if zone == 287 or 504 <= zone <= 509:
            pool = "wild/garden.bin" if zone == 287 else "wild/source/marsh.bin"
            for (species,) in struct.iter_unpack("<I", archive.read(pool)):
                page.setdefault(species, bytearray(3))[0] = 1
                expected[species - 1][slots[target]] |= 1
    honey = struct.unpack("<18I", archive.read("wild/honey.bin"))
    for zone in json.loads(archive.read("manifest.json"))["honey_trees"]:
        visited.add(zone + ZONE_BASE)
        label = zones[zone]["label"]
        page = pages.setdefault(label, {})
        target = zone
        if zone not in slots:
            (target,) = (z for z in slots if zones[z]["label"] == label)
        for species in honey:
            page.setdefault(species, bytearray(3))[0] = 1
            expected[species - 1][slots[target]] |= 1
    files = narc("a/2/9/6")
    magic, count, alias_count = struct.unpack_from("<4sHH", files[TABLE])
    if (magic, count, alias_count) != (b"UWHB", 64, len(visited)):
        raise ValueError("Unexpected Sinnoh habitat directory")
    split = 8 + count * 8
    aliases = dict(struct.iter_unpack("<HH", files[TABLE][split:]))
    if aliases.keys() != visited:
        raise ValueError("Missing Sinnoh Habitat List zones")
    reps = set()
    for i, (zone, file, _, stamp) in enumerate(
        struct.iter_unpack("<HBBB3x", files[TABLE][8:split])
    ):
        if file != TABLE + 1 + i or stamp != 178 + i or zone not in visited:
            raise ValueError("Invalid Sinnoh habitat file or stamp")
        reps.add(zone)
        page = files[file]
        species_count = struct.unpack_from("<H", page, 8)[0]
        actual = {
            sp: presence for sp, presence in struct.iter_unpack("<H12s14x", page[10:])
        }
        entries = pages[zones[zone - ZONE_BASE]["label"]]
        if (
            not 0 < species_count <= 30
            or len(actual) != species_count
            or actual != {sp: bytes(bits) * 4 for sp, bits in entries.items()}
        ):
            raise ValueError(f"Wrong Habitat List species or methods at {zone}")
    for zone, rep in aliases.items():
        if (
            rep not in reps
            or zones[zone - ZONE_BASE]["label"] != zones[rep - ZONE_BASE]["label"]
        ):
            raise ValueError(f"Wrong Habitat List alias for {zone}")
    pool = sorted({species for page in pages.values() for species in page})
    if not 0 < len(pool) <= 256 or files[UNWRITTEN_SINNOH_NEWS_FILE] != struct.pack(f"<{len(pool)}H", *pool):
        raise ValueError("News Press assignment pool differs from wild habitats")
    print(f"Verified {len(pool)} unique Solaceon News Press assignment species.")
    print(f"Verified {count} Sinnoh Habitat List pages covering {len(visited)} maps.")
    for species, (row, bits) in enumerate(zip(table, expected), 1):
        if row != b"\x01" + (bytes([not any(bits)]) + bits) * 4:
            raise ValueError(f"Wrong Sinnoh Pokédex locations for species {species}")
    print(
        f"Verified {len(table)} Sinnoh Pokédex entries, {sum(map(any, expected))} with wild locations."
    )


def verify_town_map(archive, narc, headers):
    from tools.unwritten.base_lib import decode_gen5_text
    from tools.unwritten import sinnoh_town_map as town

    graphics = narc(town.GRAPHICS)
    table = narc(town.PLACES)[5]
    text = narc(town.TEXT)
    descriptions = decode_gen5_text(text[504])
    names = decode_gen5_text(text[109])
    zones = json.loads(archive.read("manifest.json"))
    matrix = struct.unpack_from("<900I", archive.read("matrix/0.bin"), 3608)
    surface = {
        (z, 25 + 7 * (i % 30), 7 * (i // 30) - 34)
        for i, z in enumerate(matrix)
        if z not in (0, 0xFFFFFFFF)
    }
    locations = set()
    for row in struct.iter_unpack("<27H", table):
        zone = row[0] - ZONE_BASE
        header = pak.ZONE_STRUCT.unpack_from(headers, row[0] * pak.ZONE_STRUCT.size)
        name = names[header[14] & 1023]
        if (
            name != zones["names"][zones["zones"][zone]["label"]]
            or not descriptions[row[17]]
        ):
            raise ValueError(f"Wrong Town Map label or description for {zone}")
        locations.add((zone, *row[2:4]))
    points = archive.read("town/area0.bin")
    dungeons = {
        (zone, 25 + 7 * points[i * 4], 7 * points[i * 4 + 1] - 34)
        for i, (zone,) in enumerate(
            struct.iter_unpack("<I", archive.read("town/area1.bin"))
        )
        if i
    }
    expected = surface | dungeons
    if locations != expected or len(table) != len(expected) * 54:
        raise ValueError(f"Unexpected Sinnoh Town Map cells: {expected ^ locations}")
    if (
        max(struct.unpack_from("<1024H", graphics[56], 36)) * 64
        >= struct.unpack_from("<I", graphics[55], 40)[0]
    ):
        raise ValueError("Sinnoh Town Map references a missing tile")
    return len(surface), len(dungeons)


def verify_field_menu(headers, scripts):
    def header(i):
        return pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + i) * pak.ZONE_STRUCT.size
        )

    menu = scripts[header(0)[4] - 1]
    _, case, timeout = script_entries(menu)
    from tools.unwritten.story_scripts import (
        OP_WORK_SET_CONST,
        UNWRITTEN_WORK_STORY_ACTION as action,
    )
    from tools.unwritten.sinnoh_marsh import SESSION, IDLE

    if struct.pack("<3H", OP_WORK_SET_CONST, SESSION, IDLE) not in menu[timeout:]:
        raise ValueError("Safari timeout must reset the session")
    from tools.unwritten.sinnoh_hearthome import POFFIN_CASE

    for op in (
        (0xB8, POFFIN_CASE, 1, 0x8010),
        (OP_WORK_SET_CONST, action, 0x167),
        (0x107, 0, 0x8010, 0x8011, 0),
        (0x2A, action, 0x8012),
    ):
        if struct.pack(f"<{len(op)}H", *op) not in menu[case:timeout]:
            raise ValueError("Missing Poffin Case field command")


def verify_flights(data, headers, narc, matrices, lands):
    from tools.unwritten import hgss_to_bw2_map as maps
    from tools.unwritten.sinnoh import top_terrain
    from tools.unwritten.sinnoh_travel import DESTINATIONS
    from tools.unwritten import sinnoh_town_map as town

    def header(i):
        return pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + i) * pak.ZONE_STRUCT.size
        )

    graphics = narc(town.GRAPHICS)
    tiles = graphics[55]
    marked = set()
    for row in struct.iter_unpack("<27H", narc(town.PLACES)[5]):
        zone = row[0] - ZONE_BASE
        slot = DESTINATIONS.index(zone) + 1 if zone in DESTINATIONS else 0
        if row[12] != slot:
            raise ValueError(f"Wrong Fly discovery slot for Sinnoh zone {zone}")
        if slot:
            x, y = row[2:4]
            tile = struct.unpack_from(
                "<H", graphics[56], 36 + 2 * (y // 8 * 32 + x // 8)
            )[0]
            colour = tiles[48 + 64 * tile + y % 8 * 8 + x % 8]
            # The League's southern cell is the Victory Road entrance. Only
            # the northern cell has the League's coloured town block.
            if (zone, x, y) != (172, 207, 92) and (colour - 64) // 8 != slot - 1:
                raise ValueError(f"Wrong Fly marker palette for {zone} at {x},{y}")
            marked.add(zone)
    for i, zone in enumerate(data["zones"]):
        h = header(i)
        if (bool(h[16] & 0x1000), bool(h[16] & 0x2000)) != (
            zone["escape"],
            zone["fly"],
        ):
            raise ValueError(f"Wrong escape or flight permissions for Sinnoh zone {i}")
        if i not in DESTINATIONS:
            if any(h[19:]):
                raise ValueError(f"Unexpected Sinnoh landing point {i}")
            continue
        if i not in marked:
            raise ValueError(f"Missing Fly connection to Sinnoh zone {i}")
        x, y, z = h[19:]
        matrix = matrices[h[3]]
        width = struct.unpack_from("<H", matrix, 4)[0]
        cell = struct.unpack_from("<I", matrix, 8 + 4 * (z // 32 * width + x // 32))[0]
        tile = maps.decode_bw2_sec1_tile(top_terrain(lands[cell]), x % 32, z % 32)
        if (
            tile["blocked"]
            or tile["tile_flags"] & maps.BW2_FLAG_WATER
            or abs(tile["y_world"] - 16 * y) > 8.1
            or any(
                o[12:14] == [x, z] for o in data["events"][zone["events"]]["objects"]
            )
        ):
            raise ValueError(f"Obstructed Fly landing in {i} at {x}, {z}")
    return len(DESTINATIONS)


def verify_shops(archive, data, headers, entities, scripts, narc):
    from tools.unwritten import sinnoh_shops as shops
    from tools.unwritten.field_events import entry_offset
    from tools.unwritten.story_scripts import OP_WORK_CMP_CONST, OP_JUMP_IF, CMP_LT

    files = narc(shops.STOCK)
    (counts,) = narc(shops.COUNTS)
    if len(counts) != len(files):
        raise ValueError("Mismatched shop archive sizes")
    seen = set()
    counters = 0
    remap = {
        113: 731,
        620: 1043,
        639: 770,
        640: 811,
        **{i: i + 107 for i in range(642, 663)},
    }
    for i, zone in enumerate(data["zones"]):
        original = archive.read(f"scripts/{zone['script']}.bin")
        for obj in data["events"][zone["events"]]["objects"]:
            if obj[1] not in (17, 18, 24, 25) or not 0 < obj[5] < 1000:
                continue
            counter = shops.identify(
                original, entry_offset(original, obj[5] - 1), obj[1]
            )
            if counter is None:
                continue
            header = pak.ZONE_STRUCT.unpack_from(
                headers, (ZONE_BASE + i) * pak.ZONE_STRUCT.size
            )
            npcs = parse_entity_table(entities[header[12]])["npcs"]
            (entry,) = [
                struct.unpack_from("<H", row, 10)[0]
                for row in npcs
                if struct.unpack_from("<HH", row, 28) == tuple(obj[12:14])
            ]
            bank = scripts[header[4]]
            bounds = script_entries(bank) + [len(bank)]
            body = bank[bounds[entry - 1] : bounds[entry]]
            call = struct.pack("<2H", 0x1C, 10110)
            if call not in body:
                raise ValueError(f"Missing Gen 5 shop in zone {i}")
            if counter in (22, 24):
                gate = struct.pack(
                    "<4HB",
                    OP_WORK_CMP_CONST,
                    shops.UNWRITTEN_SINNOH_STORY_WORK,
                    shops.STAGES[6],
                    OP_JUMP_IF,
                    CMP_LT,
                )
                offset = body.index(gate) + len(gate)
                target = offset + 4 + struct.unpack_from("<i", body, offset)[0]
                if not body.rindex(call) < target < len(body):
                    raise ValueError(f"Invalid six-badge gate in zone {i}")
            stock = data["shops"][counter]
            pos = 0
            for rank in sorted({v[1] for v in stock}, reverse=True):
                if rank != min(v[1] for v in stock):
                    check = struct.pack(
                        "<4HB",
                        OP_WORK_CMP_CONST,
                        shops.UNWRITTEN_SINNOH_STORY_WORK,
                        shops.STAGES[rank],
                        OP_JUMP_IF,
                        CMP_LT,
                    )
                    pos = body.index(check, pos) + len(check) + 4
                else:
                    pos = body.index(struct.pack("<2H", 0x28, 0x8000), pos)
                op, var, key, opt, arg, mode, cmd, target = struct.unpack_from(
                    "<8H", body, pos
                )
                if (op, var, opt, arg, mode, cmd, target) != (
                    0x28,
                    0x8000,
                    0x28,
                    0x8001,
                    2 if counter in (12, 13) else 1,
                    0x1C,
                    10110,
                ):
                    raise ValueError(f"Missing shop command in zone {i}")
                file = key + 6
                seen.add(file)
                row = files[file]
                n = counts[file]
                ids = struct.unpack_from(f"<{n}H", row)
                prices = struct.unpack_from(f"<{n}I", row, 4 * (n // 2 + 1))
                if row[2 * n : 2 * n + 2] != b"\xff\xff" or list(zip(ids, prices)) != [
                    (remap.get(item, item), 600 if 159 <= item <= 163 else price)
                    for item, threshold, price in stock
                    if threshold <= rank
                ]:
                    raise ValueError(
                        f"Incorrect inventory for shop {counter}, tier {rank}"
                    )
                pos += 6
            counters += 1
    header = pak.ZONE_STRUCT.unpack_from(
        headers, (ZONE_BASE + frontier.PLAZA) * pak.ZONE_STRUCT.size
    )
    plaza = parse_entity_table(entities[header[12]])
    bank = scripts[header[4]]
    bounds = script_entries(bank) + [len(bank)]
    for x, row, size in zip((45, 52), data["frontier_stock"], (37, 15), strict=True):
        (entry,) = [
            struct.unpack_from("<H", npc, 10)[0]
            for npc in plaza["npcs"]
            if struct.unpack_from("<2H", npc, 28) == (x, 43)
        ]
        script = bank[bounds[entry - 1] : bounds[entry]]
        offset = 0 if x == 45 else 1
        if (
            struct.pack(
                "<8H", 0x28, 0x8000, 0xFE - offset, 0x28, 0x8001, 1, 0x1C, 10110
            )
            not in script
        ):
            raise ValueError("Missing native BP menu")
        file = len(files) - 2 + offset
        if file in seen or counts[file] != size:
            raise ValueError("Incorrect Frontier BP exchange counter")
        ids = struct.unpack_from(f"<{size}H", files[file])
        prices = struct.unpack_from(f"<{size}I", files[file], 4 * (size // 2 + 1))
        if list(zip(ids, prices)) != [
            (remap.get(item, item), bp) for item, bp, _ in row
        ]:
            raise ValueError("Incorrect Frontier BP prizes or prices")
    from tools.unwritten.story_johto_siege import OP_MAP_CHANGE_CORE

    src = data["zones"][frontier.PLAZA]
    events = data["events"][src["events"]]
    doors = frontier.side_doors(archive.read(f"scripts/{src['script']}.bin"), events)
    visited = set()
    for step, target, x, z, direction, _ in doors:
        (expected,) = [tuple(t[1:5]) for t in events["triggers"] if t[0] == step]
        (entry,) = [
            struct.unpack_from("<H", rec)[0]
            for rec in plaza["triggers"]
            if struct.unpack_from("<5H", rec, 10) == (*expected, 96)
        ]
        script = bank[bounds[entry - 1] : bounds[entry]]
        transfer = struct.pack(
            "<6H",
            OP_MAP_CHANGE_CORE,
            ZONE_BASE + target,
            x,
            10 if target == 565 else 6,
            z,
            direction,
        )
        if transfer not in script:
            raise ValueError(f"Missing Battle Frontier entrance {step}")
        h = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + target) * pak.ZONE_STRUCT.size
        )
        exits = parse_entity_table(entities[h[12]])["warps"]
        if len(exits) != 3 or any(
            struct.unpack_from("<H", r)[0] != ZONE_BASE + frontier.PLAZA for r in exits
        ):
            raise ValueError(f"Broken Battle Frontier exit from zone {target}")
        visited.add(target)
    if visited != {562, 563, 564, 565}:
        raise ValueError("Missing Battle Frontier side facilities")
    h = pak.ZONE_STRUCT.unpack_from(
        headers, (ZONE_BASE + frontier.GATE) * pak.ZONE_STRUCT.size
    )
    gate = parse_entity_table(entities[h[12]])
    desks = {struct.unpack_from("<ii", r, 8) for r in gate["bgs"]}
    if desks != {(x, z) for x in (6, 8) for z in (13, 15, 17)}:
        raise ValueError("Missing Frontier information desk")
    print(
        "Verified all four Frontier side entrances, six information desks, 37 BP items and 15 TMs."
    )
    for room, (obj, stock, price) in shops.VENDORS.items():
        h = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + room) * pak.ZONE_STRUCT.size
        )
        table = parse_entity_table(entities[h[12]])
        source = next(
            o
            for o in data["events"][data["zones"][room]["events"]]["objects"]
            if o[0] == obj
        )
        x, z = source[12:14]
        (entry,) = [
            struct.unpack_from("<H", r, 10)[0]
            for r in table["npcs"]
            if struct.unpack_from("<2H", r, 28) == (x, z)
        ]
        bank = scripts[h[4]]
        bounds = script_entries(bank) + [len(bank)]
        script = bank[bounds[entry - 1] : bounds[entry]]
        pos = script.index(struct.pack("<5H", 0x28, 0x8001, 1, 0x1C, 10110))
        file = struct.unpack_from("<H", script, pos - 2)[0] + 6
        n = len(stock)
        if (
            file in seen
            or file >= len(files) - 2
            or counts[file] != n
            or struct.unpack_from(f"<{n + 1}H", files[file]) != (*stock, 0xFFFF)
            or struct.unpack_from(f"<{n}I", files[file], 4 * (n // 2 + 1))
            != (price,) * n
        ):
            raise ValueError(f"Incorrect specialty shop in {room}")
        if room in (shops.MILK, shops.COOKIE) and not any(
            struct.unpack_from("<H", r)[0] == entry for r in table["bgs"]
        ):
            raise ValueError("Missing food counter interaction")
        seen.add(file)
        counters += 1
    from tools.unwritten import sinnoh_poffins as poffins

    h = pak.ZONE_STRUCT.unpack_from(
        headers, (ZONE_BASE + poffins.SHOP) * pak.ZONE_STRUCT.size
    )
    (entry,) = [
        struct.unpack_from("<H", r, 10)[0]
        for r in parse_entity_table(entities[h[12]])["npcs"]
        if struct.unpack_from("<2H", r, 28) == (15, 11)
    ]
    bank = scripts[h[4]]
    bounds = script_entries(bank) + [len(bank)]
    script = bank[bounds[entry - 1] : bounds[entry]]
    pos = 0
    for op in (
        (0xB8, poffins.POFFIN_CASE, 1, poffins.RESULT),
        (0x149, 0xFC, poffins.CHOICE),
        (0xFB, poffins.RESULT, poffins.PRICE),
        (0x26, poffins.CHOICE, 0x170, 0x2A, poffins.ACTION, poffins.CHOICE),
        (OP_WORK_CMP_CONST, poffins.ACTION, 1),
        (0xFA, poffins.PRICE),
    ):
        command = struct.pack(f"<{len(op)}H", *op)
        pos = script.index(command, pos) + len(command)
    # All ordinary stores call the same Buy/Sell script as Unova.
    if not all(
        command in scripts[1247]
        for command in (struct.pack("<2H", 0x149, 0x8021), struct.pack("<2H", 0x14E, 0))
    ):
        raise ValueError("Missing native Gen 5 Buy/Sell commands")
    if counters != 44 or len(seen) != 46:
        raise ValueError(
            f"Incomplete Sinnoh shops: {counters} counters, {len(seen)} inventories"
        )


def verify_villa(archive, data, headers, entities, scripts, matrices, lands):
    from tools.unwritten import hgss_to_bw2_map as maps, sinnoh_villa as villa
    from tools.unwritten.story_scripts import OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION

    h = pak.ZONE_STRUCT.unpack_from(
        headers, (ZONE_BASE + villa.ROOM) * pak.ZONE_STRUCT.size
    )
    index = struct.unpack_from("<I", matrices[h[3]], 8)[0]
    _, grid, raw = maps.unpack_bw2_wb_chunk(lands[index])
    if grid[8196:8200] != b"VILA" or len(grid) != 8200 + 23 * 8:
        raise ValueError("Missing Villa furniture records")
    records = struct.iter_unpack("<H5Bx", grid[8200:])
    props = maps.unpack_bw2_props(raw)[-23:]
    for row, prop, expected in zip(records, props, data["villa"], strict=True):
        kind, _, x, y, z, *bounds = expected
        if (
            row != (villa.OWNED + kind // 10, kind % 10, *bounds)
            or data["prop_models"][prop["resource_id"]] != villa.FIRST_MODEL + kind
            or (prop["x"], prop["y"], prop["z"])
            != (x - (256 << 12), y, (256 << 12) - z)
        ):
            raise ValueError(f"Misplaced Villa furniture {kind}")
    table = parse_entity_table(entities[h[12]])
    source = data["zones"][villa.ROOM]
    forms = {
        (b[2], b[4])
        for b in data["events"][source["events"]]["background"]
        if b[0] == 44
    }
    entries = [
        b[0]
        for b in map(struct.Struct("<4H3i").unpack, table["bgs"])
        if b[4:6] in forms
    ]
    if len(entries) != 3 or len(set(entries)) != 1:
        raise ValueError("Missing Villa order form")
    script = scripts[h[4]]
    from tools.unwritten.kanto import LOCAL_FLAG

    for slot, (graphic, _) in enumerate(villa.VISITS.values(), 1):
        visitor = [
            npc
            for npc in table["npcs"]
            if struct.unpack_from("<H", npc, 8)[0] == LOCAL_FLAG + slot
        ]
        if len(visitor) != 1 or struct.unpack_from("<H", visitor[0], 2)[0] != graphic:
            raise ValueError(f"Missing guest in Villa slot {slot}")
        entry = struct.unpack_from("<H", visitor[0], 10)[0]
        start = entry_offset(script, entry - 1)
        stop = entry_offset(script, entry)
        if (
            struct.pack("<3H", OP_WORK_SET_CONST, villa.VISITOR, villa.NO_GUEST)
            not in script[start:stop]
        ):
            raise ValueError(f"Villa visit {slot} never clears")
    from tools.unwritten.story_scripts import OP_WORK_CMP_CONST, OP_FLAG_RESET
    from tools.unwritten.story_johto_siege import OP_MAP_CHANGE_WARP

    for outside, zone in [(False, villa.ROOM), (True, villa.RESORT)]:
        header = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + zone) * pak.ZONE_STRUCT.size
        )
        actors = parse_entity_table(entities[header[12]])["npcs"]
        body = scripts[header[4]]

        def cmp(value):
            return struct.pack("<3H", OP_WORK_CMP_CONST, villa.VISITOR, value)

        for guest in villa.INVITATIONS if outside else range(15):
            start = villa.guest_start(guest, outside)
            lo = body.index(cmp(start))
            hi = body.index(cmp(start + 5), lo)
            slots = {13: (11, 13), 14: (7, 10)}.get(guest, (guest,))
            for slot in slots:
                flag = LOCAL_FLAG - 1 - slot
                (npc,) = [
                    r for r in actors if struct.unpack_from("<H", r, 8)[0] == flag
                ]
                graphic = struct.unpack_from("<H", npc, 2)[0]
                expected = (
                    148,
                    97,
                    99,
                    140,
                    126,
                    127,
                    130,
                    129,
                    128,
                    132,
                    131,
                    133,
                    138,
                    136,
                )[slot]
                if (
                    graphic != villa.ACTOR_BASE + expected
                    or struct.pack("<2H", OP_FLAG_RESET, flag) not in body[hi : hi + 56]
                ):
                    raise ValueError(f"Incorrect Villa guest {guest} in zone {zone}")
                entry = struct.unpack_from("<H", npc, 10)[0]
                talk = body[entry_offset(body, entry - 1) : entry_offset(body, entry)]
                if outside:
                    accept = struct.pack(
                        "<8H",
                        0x26,
                        villa.VISITOR,
                        villa.INVITED,
                        OP_MAP_CHANGE_WARP,
                        ZONE_BASE + villa.ROOM,
                        10,
                        10,
                        villa.DIR_UP,
                    )
                    if accept not in talk:
                        raise ValueError(f"Missing Villa invitation {guest}")
                elif any(cmp(start + i) not in talk for i in range(4)):
                    raise ValueError(f"Incomplete Villa dialogue for guest {guest}")
    print("Verified 15 daily Villa visits and 5 invitations.")
    cursor = entry_offset(script, entries[0] - 1)
    for i, price in enumerate(
        villa.prices(archive.read(f"scripts/{source['script']}.bin"))
    ):
        if i:
            charge = struct.pack(
                "<3H", OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION, 0x2000 + price // 100
            )
            cursor = script.index(charge, cursor) + len(charge)
            bit = struct.pack("<3H", 0x13, villa.OWNED + i // 10, 1 << (i % 10))
            cursor = script.index(bit, cursor) + len(bit)
        if (
            i in villa.VISITS
            and struct.pack("<3H", OP_WORK_SET_CONST, villa.VISITOR, i + 1)
            not in script
        ):
            raise ValueError(f"Missing Villa visit for item {i}")


def verify_boxing(archive, data, headers, matrices, lands):
    from tools.unwritten import hgss_to_bw2_map as maps, sinnoh_boxing as boxing

    h = pak.ZONE_STRUCT.unpack_from(
        headers, (ZONE_BASE + boxing.ZONE) * pak.ZONE_STRUCT.size
    )
    index = struct.unpack_from("<I", matrices[h[3]], 8)[0]
    _, terrain, raw = maps.unpack_bw2_wb_chunk(lands[index])
    rails = archive.read("veilstone.bin")
    if terrain[8196:] != b"BAGS" + rails:
        raise ValueError("Missing Veilstone rail grid")
    props = maps.unpack_bw2_props(raw)
    for i, (x, z) in enumerate(boxing.BAGS + boxing.TIRES):
        (prop,) = [p for p in props if p["rotation_y"] == boxing.TAG + i]
        kind = prop["resource_id"] - len(data["prop_models"])
        if (
            prop["x"] != (x * 16 - 248) * 4096
            or prop["z"] != (248 - z * 16) * 4096
            or kind not in ((0, 1) if i < 5 else (2,))
            or maps.decode_bw2_sec1_tile(terrain, x, z)["blocked"]
        ):
            raise ValueError(f"Invalid Veilstone gym obstacle {i}")
    for z in range(32):
        for x in range(32):
            blocked = maps.decode_bw2_sec1_tile(terrain, x, z)["blocked"]
            if blocked != (rails[z * 32 + x] == ord("#")):
                raise ValueError(f"Veilstone floor differs from Reforged at {x},{z}")


def verify_centers(data, headers, entities, scripts, matrices, lands):
    from tools.story.cinematic_director import OP_PARTY_RECOVER_ALL
    from tools.unwritten import hgss_to_bw2_map as maps
    from tools.unwritten.sinnoh import top_terrain
    from tools.unwritten.kanto import BOX_MODE_MOVE_POKEMON, OP_CALL_PC, OP_PARTY_COUNT
    from tools.unwritten.story_scripts import (
        CMP_EQ,
        OP_JUMP_IF,
        OP_WORK_CMP_CONST,
        OP_WORK_SET_CONST,
        UNWRITTEN_WORK_STORY_ACTION,
    )
    from tools.unwritten.sinnoh_travel import PC_LOCKED

    def header(i):
        return pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + i) * pak.ZONE_STRUCT.size
        )

    # Native recovery recognizes Centers by Sandgem's matrix and places
    # the player on the north-facing interaction tile in front of the nurse.
    center_matrix = header(420)[3]
    first = struct.unpack_from("<I", matrices[center_matrix], 8)[0]
    tile = maps.decode_bw2_sec1_tile(top_terrain(lands[first]), 8, 6)
    if tile["blocked"] or tile["y_world"] != 0:
        raise ValueError("Blocked Sinnoh blackout destination")
    count = 0
    for i, zone in enumerate(data["zones"]):
        h = header(i)
        if (zone["matrix"] == 116) != (h[3] == center_matrix):
            raise ValueError(f"Wrong recovery matrix in Sinnoh zone {i}")
        if h[3] != center_matrix and i != league.LOBBY:
            continue
        nurse_tile, pc_tile = (
            ((4, 1), (8, 0)) if i == league.LOBBY else ((8, 4), (12, 3))
        )
        chunk = struct.unpack_from("<I", matrices[h[3]], 8)[0]
        floor = top_terrain(lands[chunk])
        table = parse_entity_table(entities[h[12]])
        actors = {
            struct.unpack_from("<HH", row, 28): struct.unpack_from("<H", row, 10)[0]
            for row in table["npcs"]
        }
        for x, z in ((nurse_tile[0], nurse_tile[1] + 2), (pc_tile[0], pc_tile[1] + 1)):
            landing = maps.decode_bw2_sec1_tile(floor, x, z)
            if landing["blocked"] or landing["y_world"] != 0 or (x, z) in actors:
                raise ValueError(f"Occupied service tile in Center {i} at {x}, {z}")
        body = scripts[h[4]]
        entries = script_entries(body) + [len(body)]
        nurse = actors[nurse_tile]
        if (
            struct.pack("<H", OP_PARTY_RECOVER_ALL)
            not in body[entries[nurse - 1] : entries[nurse]]
        ):
            raise ValueError(f"Nurse cannot heal in Center {i}")
        (pc,) = [
            struct.unpack_from("<H", row)[0]
            for row in table["bgs"]
            if struct.unpack_from("<ii", row, 8) == pc_tile
        ]
        access = body[entries[pc - 1] : entries[pc]]
        gate = struct.pack(
            "<7HB", OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION, PC_LOCKED,
            OP_WORK_CMP_CONST, UNWRITTEN_WORK_STORY_ACTION, 0, OP_JUMP_IF, CMP_EQ,
        )
        at = access.find(gate)
        if at < 0:
            raise ValueError(f"Missing Sinnoh PC reunion check in Center {i}")
        rel = at + len(gate)
        unlock = rel + 4 + struct.unpack_from("<i", access, rel)[0]
        call = struct.pack("<3H", OP_CALL_PC, 0x8010, BOX_MODE_MOVE_POKEMON)
        if (
            not rel < unlock < len(access)
            or access.count(call) != 1
            or call not in access[unlock:]
            or struct.pack("<3H", 0x14D, 1, 0x8010) not in access[unlock:]
            or struct.pack("<3H", OP_PARTY_COUNT, 0x8010, 0) not in access[:unlock]
            or any(
                struct.pack(
                    "<3H", OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION, 0x157 + slot
                )
                not in access[:unlock]
                for slot in range(6)
            )
        ):
            raise ValueError(f"Broken Sinnoh PC gate in Center {i}")
        count += 1
    return count


def verify_amity(archive, data, headers, entities, scripts, matrices, lands):
    from tools.unwritten import sinnoh_amity as park, hgss_to_bw2_map as maps
    from tools.unwritten.sinnoh import top_terrain
    from tools.unwritten.story_johto_siege import OP_MAP_CHANGE_CORE
    from tools.unwritten.story_scripts import DIR_DOWN

    source = data["zones"][park.ZONE]
    events = data["events"][source["events"]]
    raw = archive.read(f"scripts/{source['script']}.bin")
    zone = ZONE_BASE + park.ZONE
    header = pak.ZONE_STRUCT.unpack_from(headers, zone * pak.ZONE_STRUCT.size)
    grids = [
        top_terrain(lands[i]) for i in struct.unpack_from("<4I", matrices[header[3]], 8)
    ]
    body = scripts[header[4]]
    table = parse_entity_table(entities[header[12]])

    def height(x, z):
        tile = maps.decode_bw2_sec1_tile(grids[2 * (z // 32) + x // 32], x % 32, z % 32)
        if tile["blocked"] or tile["tile_flags"] & maps.BW2_FLAG_WATER:
            raise ValueError(f"Blocked Amity Square route at {x},{z}")
        return round(tile["y_world"])

    triggers = {}
    for row in table["triggers"]:
        entry, stage, work, _, _, x, z, w, h, y, _ = struct.unpack("<11H", row)
        if (stage, work, w, h, y) == (0, 0, 1, 1, height(x, z)):
            triggers[x, z] = entry

    def interaction(entry):
        return body[entry_offset(body, entry - 1) : entry_offset(body, entry)]

    for step in (2, 3, 4, 5):
        (point,) = [tuple(t[1:3]) for t in events["triggers"] if t[0] == step]
        gate = interaction(triggers.pop(point))
        if step in (2, 4):
            if any(
                struct.pack("<3H", 0x13, park.WALK, (slot + 1) * 1024) not in gate
                for slot in range(6)
            ):
                raise ValueError(f"Incomplete Amity Square party check at {point}")
        elif struct.pack("<3H", 0x12, park.WALK, 3) not in gate:
            raise ValueError(f"Amity Square exit loses the Quick Tram stop at {point}")
    talk = interaction(park.TALK)
    give = struct.pack("<4H", 0xB5, 0x8011, 1, 0x8010)
    reset = struct.pack("<3H", 0x12, park.WALK, 0x1C03)
    if (
        not 0
        <= talk.find(struct.pack("<3H", 0x19, 0x8010, 800))
        < talk.find(give)
        < talk.find(reset)
    ):
        raise ValueError("Invalid Amity Square 200-step find or counter reset")
    targets = set()
    for step, x, y, z in park.connections(raw, events):
        (point,) = [tuple(t[1:3]) for t in events["triggers"] if t[0] == step]
        pos = entry_offset(body, triggers[point] - 1)
        if (
            struct.unpack_from("<6H", body, pos + 2)
            != (OP_MAP_CHANGE_CORE, zone, x, y, z, DIR_DOWN)
            or (x, z) in triggers
            or (x, z + 1) in triggers
            or height(x, z) != y * 16
            or height(x, z + 1) != y * 16
        ):
            raise ValueError(f"Incorrect Amity Square transfer at {point}")
        targets.add((x, z))
    if len(targets) != 9 or len(triggers) != 27:
        raise ValueError("Incomplete Amity Square network")
    print(
        "Verified both Amity Square gates, 200-step finds, 27 transfers and nine walkable exits."
    )


def verify_ironworks(archive, data, headers, entities, scripts, matrices, lands):
    from tools.story.cinematic_director import DIR_VECTORS
    from tools.unwritten import hgss_to_bw2_map as maps
    from tools.unwritten.sinnoh import top_terrain
    from tools.unwritten.sinnoh_ironworks import IRONWORKS
    from tools.unwritten.story_scripts import ACTOR_UID_PLAYER, OP_ACTOR_CMD_EXEC

    zone = data["zones"][IRONWORKS]
    source = archive.read(f"matrix/{zone['matrix']}.bin")
    arrows = {}
    vectors = {0x40: (1, 0), 0x41: (-1, 0), 0x42: (0, -1), 0x43: (0, 1)}
    for cell, chunk in enumerate(struct.unpack_from("<2I", source, 8)):
        for tile, code in enumerate(archive.read(f"permissions/{chunk}.per")[::2]):
            if code in vectors:
                arrows[cell * 32 + tile % 32, tile // 32] = vectors[code]
    header = pak.ZONE_STRUCT.unpack_from(
        headers, (ZONE_BASE + IRONWORKS) * pak.ZONE_STRUCT.size
    )
    matrix = matrices[header[3]]
    grids = [top_terrain(lands[i]) for i in struct.unpack_from("<2I", matrix, 8)]
    table = parse_entity_table(entities[header[12]])
    body = scripts[header[4]]
    actors = {struct.unpack_from("<HH", row, 28) for row in table["npcs"]}
    moves = {}
    for record in table["triggers"]:
        entry, _, _, _, _, x, z, *_ = struct.unpack("<11H", record)
        pc = entry_offset(body, entry - 1) + 2
        op, uid, offset = struct.unpack_from("<HHi", body, pc)
        if (op, uid) != (OP_ACTOR_CMD_EXEC, ACTOR_UID_PLAYER):
            raise ValueError(f"Missing Ironworks movement at {x}, {z}")
        pc += 8 + offset
        path = []
        while True:
            command, count = struct.unpack_from("<HH", body, pc)
            if command == 0xFE:
                break
            lock, one, walk, two, unlock, three = struct.unpack_from(
                "<6H", body, pc + 4
            )
            if (
                command not in DIR_VECTORS
                or not 16 <= walk <= 19
                or (lock, unlock, count, one, two, three) != (0x47, 0x48, 1, 1, 1, 1)
            ):
                raise ValueError(f"Bad spinner step at {x}, {z}")
            path.append(DIR_VECTORS[walk - 16])
            pc += 16
        moves[x, z] = path

    def open_tile(pos):
        x, z = pos
        return (
            pos not in actors
            and 0 <= x < 64
            and 0 <= z < 32
            and not maps.decode_bw2_sec1_tile(grids[x // 32], x % 32, z)["blocked"]
        )

    if moves.keys() != arrows.keys() or len(table["triggers"]) != len(arrows):
        raise ValueError("Ironworks triggers differ from Reforged arrows")
    stops = {}
    for start, path in moves.items():
        x, z = start
        direction = arrows[start]
        for dx, dz in path:
            direction = arrows.get((x, z), direction)
            if (dx, dz) != direction:
                raise ValueError(f"Wrong Ironworks turn at {x}, {z}")
            x, z = x + dx, z + dz
            if not open_tile((x, z)):
                raise ValueError(f"Ironworks slide crosses obstacle at {x}, {z}")
        if not path or (x, z) in moves or open_tile((x + dx, z + dz)):
            raise ValueError(f"Invalid Ironworks stop at {x}, {z}")
        stops[start] = (x, z)
    pending = [(26, 26)]
    reached = set(pending)
    targets = set(actors)
    while pending:
        x, z = pending.pop()
        for dx, dz in DIR_VECTORS.values():
            tile = x + dx, z + dz
            targets.discard(tile)
            stop = stops.get(tile, tile)
            if stop not in reached and open_tile(tile):
                reached.add(stop)
                pending.append(stop)
    if len(stops) != 58 or len(actors) != 12 or targets:
        raise ValueError(f"Incomplete Ironworks puzzle, unreachable actors {targets}")
    return len(stops)


def verify_waterfall(headers, entities, scripts, matrices, lands):
    from tools.unwritten import hgss_to_bw2_map as maps
    from tools.unwritten.sinnoh import top_terrain
    from tools.unwritten.story_johto_siege import OP_MAP_CHANGE_WARP

    def header(zone):
        return pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + zone) * pak.ZONE_STRUCT.size
        )

    origin = header(577)
    body = scripts[origin[4]]
    dest = ZONE_BASE + distortion.BOULDERS
    x, z = distortion.WATERFALL_LANDING
    # A height-forced map change bypasses the automatic Surf mount on arrival.
    expected = (OP_MAP_CHANGE_WARP, dest, x, z, distortion.DIR_UP)
    triggers = set()
    for row in parse_entity_table(entities[origin[12]])["bgs"]:
        entry, _, _, _, u, v, _ = struct.unpack("<4H3i", row)
        if u == 49 and v in (22, 23):
            if (
                struct.unpack_from("<5H", body, entry_offset(body, entry - 1))
                != expected
            ):
                raise ValueError(f"Broken waterfall transfer at {u}, {v}")
            triggers.add(v)
    if triggers != {22, 23}:
        raise ValueError("Missing Distortion World waterfall trigger")

    matrix = matrices[header(distortion.BOULDERS)[3]]
    width = struct.unpack_from("<H", matrix, 4)[0]
    # Follow the pool north and west to the first dry tile.
    route = [(x, v) for v in range(z, 33, -1)] + [(u, 34) for u in range(x - 1, 43, -1)]
    for u, v in route:
        cell = (v // 32) * width + u // 32
        index = struct.unpack_from("<I", matrix, 8 + cell * 4)[0]
        tile = maps.decode_bw2_sec1_tile(top_terrain(lands[index]), u % 32, v % 32)
        if tile["blocked"] or bool(tile["tile_flags"] & maps.BW2_FLAG_WATER) != (
            (u, v) != (44, 34)
        ):
            raise ValueError(f"Broken Surf route at {u}, {v}")


def verify_island_rides(story, headers, entities, scripts):
    # In the reference, each pair of events invokes opposite ends of the
    # same moving platform. Check the actual native destination and height.
    events = story["floors"]["B2F"]["events"]
    pads = {}
    for event in events:
        commands = story["commands"][event["commands"]]
        platform = next(
            cmd["params"]["platform"]
            for cmd in commands
            if cmd["cmd"] == "move_platform"
        )
        pads.setdefault(platform, []).append(
            (event["x_local"], event["y_local"], event["z_local"])
        )
    expected = {}
    for a, b in pads.values():
        expected[a] = b
        expected[b] = a
    actual = {}
    for index, y in ((mountain.WORLD + 2, 1), (mountain.HIGH_ISLANDS, 9)):
        header = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + index) * pak.ZONE_STRUCT.size
        )
        body = scripts[header[4]]
        for record in parse_entity_table(entities[header[12]])["triggers"]:
            entry, stage, work, _, _, x, z, w, h, level, _ = struct.unpack(
                "<11H", record
            )
            start = (x, y, z)
            if start not in expected:
                continue
            if start in actual or (stage, work, w, h, level) != (
                mountain.WALL,
                OPENING,
                1,
                1,
                16 * y,
            ):
                raise ValueError(f"Invalid B2F platform trigger at {start}")
            op, zone, u, v, t, _ = struct.unpack_from(
                "<6H", body, entry_offset(body, entry - 1)
            )
            target = mountain.HIGH_ISLANDS if v == 9 else mountain.WORLD + 2
            if op != OP_MAP_CHANGE_CORE or zone != ZONE_BASE + target:
                raise ValueError(f"Invalid B2F destination map at {start}")
            actual[start] = (u, v, t)
    if not expected or actual != expected:
        raise ValueError(f"B2F platform mismatch: {expected.items() - actual.items()}")
    return len(actual)


def verify_field_items(archive, data, headers, entities, scripts):
    from tools.unwritten.sinnoh_items import PICKUP_FLAGS, HM_ITEMS, pickup
    from tools.unwritten.story_scripts import OP_FLAG_SET, OP_WORK_SET_CONST

    raw = archive.read("scripts/404.bin")
    total = 0
    for zone, source in enumerate(data["zones"]):
        expected = {}
        for obj in data["events"][source["events"]]["objects"]:
            if obj[1] != 87 or not 7000 <= obj[5] <= 7332:
                continue
            if zone == moon.CLEARING and obj[5] == 7092:
                continue  # Cresselia drops the Lunar Wing in a separate event.
            index = obj[5] - 7000
            item = pickup(raw, index)
            expected[PICKUP_FLAGS + index, *obj[12:14]] = HM_ITEMS.get(item, item)
        header = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + zone) * pak.ZONE_STRUCT.size
        )
        body = scripts[header[4]]
        for row in parse_entity_table(entities[header[12]])["npcs"]:
            _, gfx, _, _, flag, script = struct.unpack_from("<6H", row)
            if gfx != ACTOR_BASE + 87 or not PICKUP_FLAGS <= flag <= PICKUP_FLAGS + 332:
                continue
            x, z = struct.unpack_from("<HH", row, 28)
            item = expected.pop((flag, x, z), None)
            if item is None:
                raise ValueError(f"Unexpected pickup at {zone}/{x},{z}")
            start = entry_offset(body, script - 1)
            ops = body[start : start + 150]
            give = ops.find(struct.pack("<4H", 0xB5, item, 1, 0x8010))
            mark = struct.pack(
                "<5H", OP_WORK_SET_CONST, 0x801E, flag, OP_FLAG_SET, 0x801E
            )
            if give < 0 or mark not in ops[give:]:
                raise ValueError(f"Wrong pickup script at {zone}/{x},{z}")
            total += 1
        if expected:
            raise ValueError(f"Missing pickup in {zone}: {expected}")
    return total


def verify_honey(
    archive, data, headers, entities, scripts, matrices, lands, areas, bundles
):
    from tools.unwritten import hgss_to_bw2_map as maps
    from tools.unwritten import sinnoh_honey as honey
    from tools.unwritten.story_scripts import OP_WORK_SET_CONST
    from tools.unwritten.unwritten_layout import UNWRITTEN_BW1_SCRIPT_FILE_BASE

    # These saved words belong to Act I's translated work bank. Fail closed
    # if an imported script ever starts using the tree records.
    for i, script in enumerate(
        scripts[UNWRITTEN_BW1_SCRIPT_FILE_BASE : UNWRITTEN_BW1_SCRIPT_FILE_BASE + 899]
    ):
        if re.search(rb"[\xa0-\xdf]\x41", script):
            raise ValueError(f"BW1 script {i} overlaps Honey Tree state")
    trees = honey.locations(archive, data)
    slots = struct.unpack("<18I", archive.read("wild/honey.bin"))
    for zone, (index, x, z, height) in trees.items():
        header = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + zone) * pak.ZONE_STRUCT.size
        )
        bank = pak.AREA_STRUCT.unpack_from(areas, header[2] * pak.AREA_STRUCT.size)[0]
        bundle = maps.parse_bw2_prop_bundle(bundles[bank])
        rid = honey.tree_resource(index)
        info = bundle["info_blobs"][bundle["resource_ids"].index(rid)]
        if info[16:18] != bytes((4, index)):
            raise ValueError(f"Wrong Honey Tree controller in {zone}")
        for clip, offset in enumerate(struct.unpack_from("<3I", info, 20), 1):
            source = archive.read(f"wild/tree{clip}.nsbca")
            if info[16 + offset : 16 + offset + len(source)] != source:
                raise ValueError(f"Wrong Honey Tree animation {clip} in {zone}")
        matrix = matrices[header[3]]
        width = struct.unpack_from("<H", matrix, 4)[0]
        cell = z // 32 * width + x // 32
        chunk = lands[struct.unpack_from("<I", matrix, 8 + 4 * cell)[0]]
        # The last section holds props in both single and double height maps.
        prop_offset = struct.unpack_from("<I", chunk, 4 * chunk[2])[0]
        props = maps.unpack_bw2_props(chunk[prop_offset:])
        if [
            p["resource_id"]
            for p in props
            if p["x"] == (x % 32 - 16) * 65536 and p["z"] == (16 - z % 32) * 65536
        ] != [rid]:
            raise ValueError(f"Wrong Honey Tree placement in {zone}")
        rows = parse_entity_table(entities[header[12]])["bgs"]
        entries = [
            entry
            for entry, kind, side, _, u, v, y in map(
                lambda row: struct.unpack("<4H3i", row), rows
            )
            if (kind, side, y) == (0, 4, height) and x - 1 <= u <= x and z - 1 <= v <= z
        ]
        if len(entries) != 4 or len(set(entries)) != 1:
            raise ValueError(f"Invalid Honey Tree interaction in {zone}")
        body = scripts[header[4]]
        offsets = script_entries(body)
        start = offsets[entries[0] - 1]
        code = body[start : min((o for o in offsets if o > start), default=len(body))]
        for action in (0x100, 0x120, 0x140):
            if (
                struct.pack("<3H", OP_WORK_SET_CONST, honey.ACTION, action + index)
                not in code
            ):
                raise ValueError(f"Wrong Honey Tree action in {zone}")
        pattern = (
            re.escape(struct.pack("<2H", OP_WORK_SET_CONST, honey.SPECIES)) + rb"(..)"
        )
        if (
            tuple(struct.unpack("<H", m)[0] for m in re.findall(pattern, code, re.S))
            != slots
        ):
            raise ValueError(f"Wrong Honey Tree species in {zone}")
    return len(trees)


def verify_books(data, headers, entities, scripts, matrices, lands, areas, bundles):
    from tools.unwritten import hgss_to_bw2_map as maps

    total = 0
    for zone, source in enumerate(data["zones"]):
        books = [
            o
            for o in data["events"][source["events"]]["objects"]
            if o[1] == 183 and not o[4]
        ]
        if not books:
            continue
        header = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + zone) * pak.ZONE_STRUCT.size
        )
        bank = pak.AREA_STRUCT.unpack_from(areas, header[2] * pak.AREA_STRUCT.size)[0]
        bundle = maps.parse_bw2_prop_bundle(bundles[bank])
        (book_id,) = [
            rid
            for rid, model in zip(
                bundle["resource_ids"], bundle["model_blobs"], strict=True
            )
            if model[52:57] == b"book\0" and b"book02" in model
        ]
        rows = parse_entity_table(entities[header[12]])["bgs"]
        matrix = matrices[header[3]]
        width = struct.unpack_from("<H", matrix, 4)[0]
        for obj in books:
            x, z = obj[12:14]
            cell = z // 32 * width + x // 32
            chunk = lands[struct.unpack_from("<I", matrix, 8 + 4 * cell)[0]]
            props = maps.unpack_bw2_props(
                chunk[struct.unpack_from("<I", chunk, 4 * chunk[2])[0] :]
            )
            if not any(
                prop["resource_id"] == book_id
                and prop["x"] == (16 * (x % 32) - 248) * 4096
                and prop["z"] == (248 - 16 * (z % 32)) * 4096
                for prop in props
            ):
                raise ValueError(f"Displaced book in zone {zone} at {x},{z}")
            (entry,) = [
                struct.unpack_from("<H", row)[0]
                for row in rows
                if struct.unpack_from("<ii", row, 8) == (x, z)
            ]
            if not 1 <= entry <= len(script_entries(scripts[header[4]])):
                raise ValueError(f"Missing book script in zone {zone} at {x},{z}")
            total += 1
    return total


def verify_berries(data, headers, entities, scripts):
    from tools.unwritten.sinnoh_actors import BERRY_TREE
    from tools.unwritten.unwritten_layout import (
        UNWRITTEN_SINNOH_PLOT_TAG as base,
        UNWRITTEN_SINNOH_BERRY_COUNT,
    )
    from tools.unwritten.story_scripts import UNWRITTEN_WORK_STORY_ACTION, OP_WORK_SET_CONST

    seen = set()
    for zone, source in enumerate(data["zones"]):
        expected = {
            base + o[7]: tuple(o[12:14])
            for o in data["events"][source["events"]]["objects"]
            if o[5] == 2800
        }
        header = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + zone) * pak.ZONE_STRUCT.size
        )
        body = scripts[header[4]]
        for row in parse_entity_table(entities[header[12]])["npcs"]:
            _, sprite, _, _, hidden, script = struct.unpack_from("<6H", row)
            if not BERRY_TREE <= sprite - ACTOR_BASE < ACTOR_COUNT:
                continue
            tag, fruit, amount = struct.unpack_from("<3H", row, 14)
            if (
                hidden
                or tag in seen
                or expected.pop(tag, None) != struct.unpack_from("<2H", row, 28)
            ):
                raise ValueError(
                    f"Unexpected berry plot in zone {zone} with tag {tag:#x}"
                )
            seen.add(tag)
            item, count = data["berries"][tag - base]
            offsets = script_entries(body)
            start = offsets[script - 1]
            ops = body[
                start : min((n for n in offsets if n > start), default=len(body))
            ]
            if (
                sprite != ACTOR_BASE + BERRY_TREE + 3 * (item - 149) + 2
                or (fruit, amount) != (item, count)
                or any(
                    struct.pack("<3H", OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION, n)
                    not in ops
                    for n in range(0x200, 0x205)
                )
                or any(
                    struct.pack("<3H", OP_WORK_SET_CONST, 0x8014, g) not in ops
                    for g in set(data["growth"])
                )
            ):
                raise ValueError(f"Wrong fruit or harvest script for plot {tag - base}")
        if expected:
            raise ValueError(f"Missing berry plots in zone {zone}: {expected}")
    if len(seen) != UNWRITTEN_SINNOH_BERRY_COUNT:
        raise ValueError("Missing berry patch tags")
    return len(seen)


def verify_hidden_items(archive, data, headers, entities, scripts):
    from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_HIDDEN_FLAG as HIDDEN_FLAGS
    from tools.unwritten.story_scripts import OP_FLAG_GET, OP_FLAG_SET, OP_WORK_SET_CONST

    rewards = {
        HIDDEN_FLAGS + index: (item, count)
        for item, count, _, _, index in struct.iter_unpack(
            "<HBBHH", archive.read("hidden-items.bin")
        )
    }
    total = 0
    flags = set()
    for zone, source in enumerate(data["zones"]):
        expected = {
            (HIDDEN_FLAGS + row[0] - 8000, row[2], row[4])
            for row in data["events"][source["events"]]["background"]
            if row[1] == 2
        }
        header = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + zone) * pak.ZONE_STRUCT.size
        )
        rows = parse_entity_table(entities[header[12]])["bgs"]
        body = scripts[header[4]]
        actual = set()
        for row in rows:
            script, kind, flag, _, x, z, _ = struct.unpack("<4H3i", row)
            if kind != 2 or flag not in rewards:
                continue
            actual.add((flag, x, z))
            flags.add(flag)
            start = entry_offset(body, script - 1)
            ops = body[start : start + 100]
            load = struct.pack("<3H", OP_WORK_SET_CONST, 0x801E, flag)
            check = ops.find(load + struct.pack("<2H", OP_FLAG_GET, 0x801E))
            give = ops.find(struct.pack("<4H", 0xB5, *rewards[flag], 0x8010))
            mark = ops.find(load + struct.pack("<2H", OP_FLAG_SET, 0x801E))
            if not 0 <= check < give < mark:
                raise ValueError(f"Wrong hidden item script at {zone}/{x},{z}")
        if expected != actual:
            raise ValueError(
                f"Missing or displaced Sinnoh hidden item in {zone}: {expected ^ actual}"
            )
        total += len(actual)
    return total, len(flags)


def verify_grottoes(data, headers, entities, scripts, matrices, lands):
    from tools.unwritten import hgss_to_bw2_map as maps
    from tools.unwritten.sinnoh import top_terrain
    from tools.unwritten.story_johto_siege import OP_MAP_CHANGE_WARP
    from tools.unwritten.story_scripts import OP_WORK_CMP_CONST, OP_WORK_SET_CONST

    def field(zone):
        header = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + zone) * pak.ZONE_STRUCT.size
        )
        return (
            matrices[header[3]],
            parse_entity_table(entities[header[12]]),
            scripts[header[4]],
        )

    _, clearing, exits = field(grotto.CLEARING)
    # The engine only permits HiddenHollowCreateEvents at feature level 1.
    init = clearing["trailer"]
    for offset, phase in ((0, 3), (6, 4)):
        kind, script = struct.unpack_from("<HI", init, offset)
        if kind != phase or not exits.startswith(
            struct.pack("<H", 0x2E6), entry_offset(exits, script - 1)
        ):
            raise ValueError(f"Grotto occupants missing in spawn phase {phase}")
    rows = [struct.unpack("<11H", r) for r in clearing["triggers"]]
    (entry,) = [r[0] for r in rows if r[5:9] == (15, 27, 1, 1)]
    leave = exits[entry_offset(exits, entry - 1) :]
    keys = set()
    for zone, header in enumerate(data["zones"]):
        for event, _, x, _, z, *_ in data["events"][header["events"]]["background"]:
            index = event - grotto.FIRST
            if not 0 <= index < grotto.COUNT:
                continue
            matrix, table, body = field(zone)
            width = struct.unpack_from("<H", matrix, 4)[0]
            cell = (z + 1) // 32 * width + x // 32
            land = struct.unpack_from("<I", matrix, 8 + 4 * cell)[0]
            tile = maps.decode_bw2_sec1_tile(
                top_terrain(lands[land]), x % 32, (z + 1) % 32
            )
            if tile["blocked"]:
                continue
            key = 1 + index * 2 + x % 2
            enter = struct.pack(
                "<8H",
                OP_WORK_SET_CONST,
                grotto.ORIGIN,
                key,
                OP_MAP_CHANGE_WARP,
                ZONE_BASE + grotto.CLEARING,
                15,
                26,
                0,
            )
            candidates = [
                r
                for r in map(struct.Struct("<4H3i").unpack, table["bgs"])
                if r[2] == 0 and r[4:] == (x, z, round(tile["y_world"]))
            ]
            if len(candidates) != 1 or key in keys:
                raise ValueError(f"Ambiguous grotto door at {zone}/{x},{z}")
            start = entry_offset(body, candidates[0][0] - 1)
            check = struct.pack("<3H", OP_WORK_CMP_CONST, grotto.ORIGIN, key)
            dest = struct.pack("<5H", OP_MAP_CHANGE_WARP, ZONE_BASE + zone, x, z + 1, 1)
            pos = leave.find(check)
            if (
                enter not in body[start : start + 48]
                or pos < 0
                or not leave.startswith(dest, pos + 13)
            ):
                raise ValueError(f"Broken grotto round trip at {zone}/{x},{z}")
            keys.add(key)
    if {(key - 1) // 2 for key in keys} != set(range(grotto.COUNT)):
        raise ValueError("Missing grotto route")
    return len(keys)


def verify_world_effects(story, data, headers, matrices, lands, replacements):
    from tools.unwritten import hgss_to_bw2_map as maps

    swaps = {
        (m, old): new
        for m, kind, cond, old, new, *_ in struct.iter_unpack("<HBB6H", replacements)
        if (kind, cond) == (0, 14)
    }
    if len(swaps) != 1:
        raise ValueError("Expected one conditional Giratina exit")
    verified = 0
    for floor in story["floors"].values():
        zone = floor["map"]
        for obj in floor["simple_props"]:
            mid = pak.ZONE_STRUCT.unpack_from(
                headers, (ZONE_BASE + zone) * pak.ZONE_STRUCT.size
            )[3]
            matrix = matrices[mid]
            width = struct.unpack_from("<H", matrix, 4)[0]
            x, z = obj["x_local"], obj["z_local"]
            cell = (z // 32) * width + x // 32
            primary = struct.unpack_from("<I", matrix, 8 + 4 * cell)[0]
            kind = story["prop_kinds"][obj["kind_id"]]
            if obj["kind"] != kind["kind"]:
                raise ValueError("Unknown Distortion World effect")
            target = data["dw_effects"][obj["kind"]]

            def count(index):
                props = maps.unpack_bw2_wb_chunk(lands[index])[2]
                return sum(
                    o["resource_id"] == target for o in maps.unpack_bw2_props(props)
                )

            if obj["cond"] == "progress_geq":
                if count(primary) or (mid, primary) not in swaps:
                    raise ValueError("Giratina exit visible before encounter")
                primary = swaps[mid, primary]
            if count(primary) != 1:
                raise ValueError(f"Missing or duplicate {obj['kind']} in map {zone}")
            verified += 1
    return verified


def verify_seabreak(headers, matrices, lands, replacements):
    from tools.unwritten import hgss_to_bw2_map as maps
    from tools.unwritten.sinnoh import top_terrain

    mid = pak.ZONE_STRUCT.unpack_from(
        headers, (ZONE_BASE + shaymin.ROUTE) * pak.ZONE_STRUCT.size
    )[3]
    matrix = matrices[mid]
    width = struct.unpack_from("<H", matrix, 4)[0]
    swaps = {
        old: new
        for m, kind, cond, old, new, *_ in struct.iter_unpack("<HBB6H", replacements)
        if (m, kind, cond) == (mid, 0, 13)
    }
    if len(swaps) != 5:
        raise ValueError(
            "Expected the four Route 224 replacements and the Seabreak shoreline"
        )

    def cell(x, z):
        return struct.unpack_from("<I", matrix, 8 + 4 * (z * width + x))[0]

    # The camera sees the end of the next map at the tablet. Collision alone
    # cannot detect a visible fragment of the path over the closed shoreline.
    sea, adjacent = cell(28, 14), cell(29, 14)
    if sea not in swaps or adjacent in swaps or lands[sea] != lands[adjacent]:
        raise ValueError(
            "Seabreak shoreline exposes a path fragment before Oak's Letter"
        )

    def tile(z, opened):
        chunk = cell(28, z // 32)
        grid = top_terrain(lands[swaps.get(chunk, chunk) if opened else chunk])
        return maps.decode_bw2_sec1_tile(grid, 15, z % 32)

    if not all(tile(z, False)["blocked"] for z in (479, 487, 488, 489)):
        raise ValueError("Seabreak Path open before Oak's Letter")
    previous = 32
    for z in range(477, 493):
        point = tile(z, True)
        if point["blocked"] or abs(point["y_world"] - previous) > 16:
            raise ValueError(f"Seabreak Path disconnected at (911, {z})")
        previous = point["y_world"]


def verify_league(archive, headers, entities, scripts, parties, base_rom):
    from tools.unwritten.kanto import NO_BLACKOUT
    from ndspy.rom import NintendoDSRom
    from tools.unwritten.sinnoh_trainers import BLOCK, convert_party, load_unwritten_sinnoh_overrides, encode_unwritten_sinnoh_override
    from tools.unwritten.base_lib import BB2Lookup
    from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_TRAINER_BASE
    from tools.unwritten.story_johto_siege import OP_TRAINER_BATTLE

    from tools.unwritten.story_scripts import OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION

    def room_header(room):
        return pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + room) * pak.ZONE_STRUCT.size
        )

    hall = scripts[room_header(league.HALL)[4]]
    lobby = room_header(league.LOBBY)
    init = parse_entity_table(entities[lobby[12]])["trailer"]
    if init[:2] != bytes((1, 0)):
        raise ValueError("Missing League lobby entry script")
    pos = 6 + struct.unpack_from("<I", init, 2)[0]
    work, stage, entry = struct.unpack_from("<3H", init, pos)
    pending = struct.pack("<3H", OP_WORK_SET_CONST, league.REMATCH, league.CHAMP)
    if (
        (work, stage) != (league.REMATCH, league.CHAMP)
        or pending not in hall
        or not entry
    ):
        raise ValueError("Hall of Fame induction does not schedule registration")
    body = scripts[lobby[4]]
    offsets = script_entries(body) + [len(body)]
    registration = body[offsets[entry - 1] : offsets[entry]]
    clear = struct.pack("<3H", OP_WORK_SET_CONST, league.REMATCH, 0)
    save = struct.pack("<3H", OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION, 0x15D)
    if registration.count(save) != 1 or clear not in registration.split(save)[0]:
        raise ValueError(
            "Hall of Fame registration must clear its trigger before saving"
        )

    rom = NintendoDSRom.fromFile(base_rom)
    lookup = BB2Lookup(rom)
    personal = NARC(rom.getFileByName("a/0/1/6"))
    moves = NARC(rom.getFileByName("a/0/2/1"))
    overrides = load_unwritten_sinnoh_overrides()
    officials = (*league.MEMBERS, league.CHAMPION)
    metadata, roster = [
        NARC(archive.read(f"trainers/{name}.narc")).files
        for name in ("trdata", "trpoke")
    ]
    for i, room in enumerate(officials):
        lift = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + league.LIFTS[i]) * pak.ZONE_STRUCT.size
        )
        triggers = parse_entity_table(entities[lift[12]])["triggers"]
        works = {
            work
            for _, stage, work in (struct.unpack_from("<3H", t) for t in triggers)
            if stage == league.AARON + 2 * i
        }
        if not {OPENING, league.REMATCH} <= works:
            raise ValueError(f"Missing League lift condition for room {room}")
        header = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + room) * pak.ZONE_STRUCT.size
        )
        for team in ((261, 262, 263, 264, 267)[i], 866 + i):
            trainer = UNWRITTEN_SINNOH_TRAINER_BASE + team - 1
            battle = struct.pack("<4H", OP_TRAINER_BATTLE, trainer, 0, NO_BLACKOUT)
            source = BLOCK + team
            meta, expected, _ = convert_party(metadata[source], roster[source])
            if team in overrides:
                _, expected, _ = encode_unwritten_sinnoh_override(
                    meta, overrides[team], trainer, lookup, personal, moves
                )
            if battle not in scripts[header[4]] or parties[trainer] != expected:
                raise ValueError(f"Wrong Reforged League team {team} in room {room}")


def verify_fight_area(headers, entities, scripts):
    from tools.unwritten.kanto import NO_BLACKOUT
    from tools.unwritten.story_scripts import OP_WORK_SET_CONST
    from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_TRAINER_BASE

    header = pak.ZONE_STRUCT.unpack_from(
        headers, (ZONE_BASE + frontier.FIGHT_AREA) * pak.ZONE_STRUCT.size
    )
    table = parse_entity_table(entities[header[12]])
    body = scripts[header[4]]
    init = table["trailer"]
    pos = 6 + struct.unpack_from("<I", init, 2)[0]
    work, stage, entry = struct.unpack_from("<3H", init, pos)
    if (work, stage) != (OPENING, frontier.NATIONAL) or not entry:
        raise ValueError("Missing Fight Area arrival after the National Dex")
    if not any(
        struct.unpack_from("<H6xH", npc, 2) == (frontier.BARRY, entry)
        for npc in table["npcs"]
    ):
        raise ValueError("Barry cannot restart the Fight Area invitation")
    start = entry_offset(body, entry - 1)
    stop = min((off for off in script_entries(body) if off > start), default=len(body))
    scene = body[start:stop]
    base = UNWRITTEN_SINNOH_TRAINER_BASE - 1
    for team in (923, 924, 925):
        battle = struct.pack(
            "<5H", 0x86, base + team, base + 921, base + 922, NO_BLACKOUT
        )
        if battle not in scene:
            raise ValueError(f"Missing Fight Area partner team {team}")
    for stage, count in ((frontier.ARRIVAL, 2), (frontier.FRONTIER, 1)):
        if scene.count(struct.pack("<3H", OP_WORK_SET_CONST, OPENING, stage)) != count:
            raise ValueError("Invalid Fight Area refusal, loss or victory state")


def verify_battleground(data, headers, entities, scripts, parties):
    from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_TRAINER_BASE
    from tools.unwritten.kanto import NO_BLACKOUT
    from tools.unwritten.story_scripts import OP_FLAG_RESET, OP_FLAG_SET, OP_WORK_CMP_CONST

    header = pak.ZONE_STRUCT.unpack_from(
        headers, (ZONE_BASE + stark.CLUB) * pak.ZONE_STRUCT.size
    )
    source = data["events"][data["zones"][stark.CLUB]["events"]]
    table = parse_entity_table(entities[header[12]])
    body = scripts[header[4]]
    offsets = sorted(script_entries(body)) + [len(body)]
    found = set()
    visibility = set()
    init_entry = struct.unpack_from("<H", table["trailer"], 8)[0]
    init = body[entry_offset(body, init_entry - 1) :]
    for seat, roster in enumerate(stark.CLUB_SEATS):
        (position,) = [o[12:14] for o in source["objects"] if o[0] == seat + 2]
        for pick, (team, graphic, _, _) in enumerate(roster):
            if graphic != (141 if seat == 3 else 126) + pick:
                raise ValueError("Battleground draw differs from Reforged sprite order")
            (npc,) = [
                n
                for n in table["npcs"]
                if struct.unpack_from("<H24xHH", n, 2)
                == (ACTOR_BASE + graphic, *position)
            ]
            flag, entry = struct.unpack_from("<HH", npc, 8)
            compare = struct.pack("<3H", OP_WORK_CMP_CONST, 0x4015 + seat, pick)
            show = struct.pack("<HH", OP_FLAG_RESET, flag)
            if (
                flag in visibility
                or not 0 < flag < 100
                or struct.pack("<HH", OP_FLAG_SET, flag) not in init
                or compare not in init
                or show not in init.split(compare, 1)[1]
            ):
                raise ValueError(f"Invalid visibility for seat {seat}, visitor {pick}")
            visibility.add(flag)
            start = entry_offset(body, entry - 1)
            script = body[start : next(off for off in offsets if off > start)]
            if (
                struct.pack(
                    "<4H", 0x85, UNWRITTEN_SINNOH_TRAINER_BASE + team - 1, 0, NO_BLACKOUT
                )
                not in script
            ):
                raise ValueError(
                    f"Wrong Battleground opponent for Reforged team {team}"
                )
            found.add(team)
    if len(visibility) != 29 or found != set(range(853, 866)):
        raise ValueError("Incomplete Battleground roster")

    outside = pak.ZONE_STRUCT.unpack_from(
        headers, (ZONE_BASE + stark.SURVIVAL) * pak.ZONE_STRUCT.size
    )
    weekend = scripts[outside[4]]
    for first, level in ((837, 65), (871, 85)):
        for index, species in enumerate((975, 912, 395)):
            trainer = UNWRITTEN_SINNOH_TRAINER_BASE + first + index - 1
            party = parties[trainer]
            if (
                struct.pack("<4H", 0x85, trainer, 0, NO_BLACKOUT) not in weekend
                or len(party) != 6 * 18
                or struct.unpack_from("<HH", party, -16) != (level, species)
            ):
                raise ValueError(f"Wrong Survival Area team {first + index}")


def verify_trade_offers(archive, narc):
    from tools.unwritten.base_lib import decode_gen5_text
    from tools.unwritten.import_sinnoh_maps import message_words
    from tools.unwritten.sinnoh_scripts import dialogue

    bank = archive.read("messages/370.bin")
    names = decode_gen5_text(narc("a/0/0/2")[37])
    offers = narc("a/1/6/3")[48:]
    source = NARC(archive.read("trades.narc")).files
    for i, (row, native) in enumerate(zip(source, offers, strict=True)):
        old = struct.unpack("<20I", row)
        new = struct.unpack("<27I", native)
        if (
            new[:4] != (48 + i, old[0], 0, 0)
            or new[4:11] != old[1:8]
            or new[11] != old[14] % 25
            or new[13:19] != old[8:14]
            or new[19:22] != (old[15], old[16], old[14])
            or new[22:25] != (old[18], old[19], 2)
            or max(new[25:]) >= len(names)
            or names[new[25]] != dialogue(message_words(bank, i))
            or names[new[26]] != dialogue(message_words(bank, 4 + i))
        ):
            raise ValueError(f"Mismatch in Sinnoh trade offer {i}")


def verify_game_corner(code):
    from tools.unwritten.story_scripts import (
        CMP_EQ,
        OP_JUMP_IF,
        OP_WORK_CMP_CONST,
        OP_WORK_SET_CONST,
        UNWRITTEN_WORK_STORY_ACTION as action,
    )

    def command(value):
        return struct.pack("<3H", OP_WORK_SET_CONST, action, value)

    def branch(prefix, var, expected):
        test = prefix + struct.pack(
            "<4HB", OP_WORK_CMP_CONST, var, expected, OP_JUMP_IF, CMP_EQ
        )
        if code.count(test) != 1:
            raise ValueError("Missing or duplicated Veilstone teller check")
        pos = code.index(test) + len(test)
        return pos + 4, pos + 4 + struct.unpack_from("<i", code, pos)[0]

    # NPC1 bit 19 is earned at the cabinet. Only a successful grant may set bit 20.
    pending, sales = branch(command(0x414), action, 1)
    unearned, reward = branch(command(0x413), action, 1)
    owned = struct.pack("<4H", 0xB8, 391, 1, 0x8010)
    replacement, original = branch(owned, 0x8010, 0)
    if not (
        pending == code.index(command(0x413))
        and unearned == sales < reward
        and code.startswith(struct.pack("<3H", 0x16C, 1, 9), sales)
        and code.startswith(owned, reward)
        and command(0x4D3) not in code
        and code.count(command(0x4D4)) == 2
    ):
        raise ValueError("Invalid Veilstone streak or claim check")
    failures = set()
    for item, start, end in ((53, replacement, original), (391, original, len(code))):
        grant = struct.pack("<4H", 0xB5, item, 1, 0x8010)
        mark, failure = branch(grant, 0x8010, 0)
        failures.add(failure)
        if not start <= code.index(grant) < mark < end or not code.startswith(
            command(0x4D4), mark
        ):
            raise ValueError(f"Incorrect Veilstone prize receipt for item {item}")
    if len(failures) != 1 or not code.rindex(command(0x4D4)) < failures.pop() < len(
        code
    ):
        raise ValueError("Missing Veilstone full Bag retry")


def verify_interactions(data, headers, entities, scripts):
    from tools.unwritten.sinnoh_elevators import BUILDINGS, LIGHTHOUSE
    from tools.unwritten.sinnoh_items import (
        GIFTS,
        TM_GIFTS,
        GIFT_WORK,
        MET_REMINDER,
        MET_DELETER,
    )
    from tools.unwritten.story_scripts import OP_JUMP_IF, CMP_NE
    from tools.unwritten.story_johto_siege import OP_MAP_CHANGE_WARP
    from tools.unwritten.story_scripts import (
        OP_FLAG_GET,
        OP_FLAG_SET,
        OP_WORK_SET_CONST,
        DIR_DOWN,
    )

    def field(zone):
        hdr = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + zone) * pak.ZONE_STRUCT.size
        )
        return parse_entity_table(entities[hdr[12]]), scripts[hdr[4]]

    def interaction(body, entry):
        offsets = script_entries(body)
        if not 1 <= entry <= len(offsets):
            raise ValueError(f"Invalid interaction {entry}")
        start = offsets[entry - 1]
        return body[start : min((o for o in offsets if o > start), default=len(body))]

    from tools.unwritten import sinnoh_turnback as turnback
    from tools.unwritten.story_scripts import OP_FLAG_RESET, OP_WORK_CMP_CONST
    from tools.unwritten.unwritten_layout import UNWRITTEN_MESPRIT_STATE, UNWRITTEN_MESPRIT_ZONE

    from tools.unwritten import sinnoh_oreburgh as oreburgh
    from tools.unwritten.story_scripts import OP_POKEMON_PARTY_ADD

    corner, bank = field(136)
    (teller,) = [
        row for row in corner["npcs"] if struct.unpack_from("<HH", row, 28) == (2, 4)
    ]
    verify_game_corner(interaction(bank, struct.unpack_from("<H", teller, 10)[0]))

    def counter(zone, x, z):
        entities, scripts = field(zone)
        (entry,) = [
            struct.unpack_from("<H", row)[0]
            for row in entities["bgs"]
            if struct.unpack_from("<ii", row, 8) == (x, z)
        ]
        return interaction(scripts, entry)

    from tools.story.cinematic_director import OP_PARTY_RECOVER_ALL
    from tools.unwritten.story_johto_siege import OP_FADE_SET_WAIT, OP_FADE_SET
    from tools.unwritten.sinnoh_items import HM_ITEMS, PLATE_COUNT

    def actor_by_graphic(zone, graphic):
        actors, body = field(zone)
        (row,) = [
            actor
            for actor in actors["npcs"]
            if struct.unpack_from("<H", actor, 2)[0] == ACTOR_BASE + graphic
        ]
        return interaction(body, struct.unpack_from("<H", row, 10)[0])

    from tools.unwritten.sinnoh_events import BERRY_HOUSE, PAL_PARK
    from tools.unwritten.sinnoh_pal_park import GROUNDS
    from tools.unwritten.sinnoh_scripts import CARRYOVER_RECEIPTS

    # Old saves may start on either side of the closed show counter.
    exits = field(GROUNDS)[0]["warps"]
    if len(exits) != 2 or any(
        struct.unpack_from("<HHB", row) != (ZONE_BASE + PAL_PARK, 0, 1) for row in exits
    ):
        raise ValueError("Pal Park grounds must exit south into the public lobby")
    return_warp = struct.pack(
        "<5H", OP_MAP_CHANGE_WARP, ZONE_BASE + PAL_PARK, 7, 13, DIR_DOWN
    )
    for room, tile in ((PAL_PARK, (7, 11)), (GROUNDS, (28, 48))):
        actors, body = field(room)
        (entry,) = [
            struct.unpack_from("<H", row, 10)[0]
            for row in actors["npcs"]
            if struct.unpack_from("<HH", row, 28) == tile
        ]
        if return_warp not in interaction(body, entry):
            raise ValueError(f"Pal Park attendant in {room} cannot return visitors")
    print("Verified both Pal Park exits and both attendant returns.")

    vendor = actor_by_graphic(BERRY_HOUSE, 12)
    if struct.pack("<2H", 0x1C, 10110) not in vendor or not counter(BERRY_HOUSE, 4, 6):
        raise ValueError("Missing Route 208 mulch shop or book")
    for graphic, item, qty, bit in ((164, 0x8011, 1, 0x100), (2, 95, 3, 0x80)):
        donor = actor_by_graphic(BERRY_HOUSE, graphic)
        give = donor.find(struct.pack("<4H", 0xB5, item, qty, 0x8010))
        mark = donor.find(struct.pack("<3H", 0x13, CARRYOVER_RECEIPTS, bit))
        if not 0 <= give < mark:
            raise ValueError("Missing Route 208 reward or receipt")

    from tools.unwritten import sinnoh_ruins as ruins
    from tools.unwritten.kanto import OP_WILD_BATTLE, LOCAL_FLAG
    from tools.unwritten.sinnoh_twinleaf import OPENING
    from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_CHAMPION_STAGE

    for room, (species, work) in ruins.CHAMBERS.items():
        chamber, code = field(room)
        dots = sorted(data["events"][data["zones"][room]["events"]]["triggers"])
        switches = [struct.unpack("<11H", trigger) for trigger in chamber["triggers"]]
        if len(switches) != 7:
            raise ValueError(f"Missing floor switches in room {room}")
        for i, (switch, dot) in enumerate(zip(switches, dots, strict=True)):
            op = struct.pack("<HH", OP_FLAG_SET, LOCAL_FLAG + i)
            if (
                switch[1:3] != (0, work)
                or switch[5:7] != tuple(dot[1:3])
                or op not in interaction(code, switch[0])
            ):
                raise ValueError(f"Wrong floor switch {room}/{i}")
        statue = counter(room, 7, 1)

        checks = [
            (OP_WORK_CMP_CONST, OPENING, UNWRITTEN_SINNOH_CHAMPION_STAGE),
            *((0xFE, 0x8010, slot) for slot in range(6)),
            *((0x110, 0x8010, slot, 0x6D) for slot in range(6)),
            *((OP_FLAG_GET, LOCAL_FLAG + i, 0x8010) for i in range(7)),
            (OP_WILD_BATTLE, species, 30, 1),
            (OP_WORK_SET_CONST, work, 2),
            (OP_WORK_SET_CONST, work, 1),
        ]
        for op in checks:
            if struct.pack(f"<{len(op)}H", *op) not in statue:
                raise ValueError(f"Missing ruins statue command {room}/{op}")

    from tools.unwritten import sinnoh_marsh as marsh
    from tools.unwritten.story_scripts import CMP_EQ, UNWRITTEN_WORK_STORY_ACTION

    admission = actor_by_graphic(marsh.ENTRANCE, 24)
    check = struct.pack("<3H", 0xFB, 0x8010, marsh.ADMISSION)
    begin = struct.pack("<3H", OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION, marsh.START)
    charge = struct.pack("<2H", 0xFA, marsh.ADMISSION)
    clear = struct.pack("<3H", OP_WORK_SET_CONST, marsh.SESSION, marsh.IDLE)
    if (
        admission.count(charge) != 1
        or not 0
        <= admission.find(check)
        < admission.find(begin)
        < admission.find(charge)
        or clear not in admission
    ):
        raise ValueError("Incorrect Great Marsh admission or exit")
    for pair, x in enumerate((2, 6, 10)):
        ops = counter(marsh.OBSERVATORY, x, 3)
        check = struct.pack("<3H", 0xFB, 0x8010, marsh.PRICE)
        charge = struct.pack("<2H", 0xFA, marsh.PRICE)
        if ops.count(charge) != 1 or not 0 <= ops.find(check) < ops.find(charge):
            raise ValueError(f"Incorrect binocular fee at {x}")
        for slot in range(2):
            visitor = struct.pack(
                "<3H",
                OP_WORK_SET_CONST,
                UNWRITTEN_WORK_STORY_ACTION,
                marsh.SIGHTING + 2 * pair + slot,
            )
            display = struct.pack("<HBH", 0x57, slot, UNWRITTEN_WORK_STORY_ACTION)
            if (
                not ops.index(check)
                < ops.find(visitor)
                < ops.find(display)
                < ops.index(charge)
            ):
                raise ValueError(f"Incorrect Great Marsh sighting at {x}, slot {slot}")
    stops = marsh.stations(data)
    for origin, (x, z) in enumerate(stops):
        ops = counter(marsh.FIRST + origin, x, z)
        for dest, (u, v) in enumerate(stops):
            travel = struct.pack(
                "<6H",
                OP_MAP_CHANGE_CORE,
                ZONE_BASE + marsh.FIRST + dest,
                u,
                2,
                v + 1,
                DIR_DOWN,
            )
            if ops.count(travel) != int(origin != dest):
                raise ValueError(
                    f"Incorrect Quick Tram route {origin + 1} to {dest + 1}"
                )
    print("Verified three binocular stations and 30 Quick Tram transfers.")

    for rest in (
        actor_by_graphic(snowpoint.LODGE, 20),
        counter(snowpoint.LODGE, 8, 6),
        counter(snowpoint.LODGE, 8, 7),
        *(counter(special.BEDROOMS, x, z) for x in (6, 14, 22) for z in (4, 5)),
    ):
        if (
            rest.count(
                struct.pack("<3H", OP_FADE_SET_WAIT, OP_PARTY_RECOVER_ALL, OP_FADE_SET)
            )
            != 1
        ):
            raise ValueError("Missing Lodge or Mansion recovery")
    for zone, graphic, item, receipt in (
        (snowpoint.LODGE, 65, 539, snowpoint.FLOAT_STONE),
        (snowpoint.NORTH_HOUSE, 12, 247, snowpoint.SPELL_TAG),
        (snowpoint.SOUTH_HOUSE, 20, 302, snowpoint.ICICLE_PLATE),
    ):
        talk = actor_by_graphic(zone, graphic)
        check = talk.find(struct.pack("<3H", OP_WORK_CMP_CONST, receipt, 1))
        give = talk.find(struct.pack("<4H", 0xB5, item, 1, 0x8010))
        mark = talk.find(struct.pack("<3H", OP_WORK_SET_CONST, receipt, 1))
        if not 0 <= check < give < mark:
            raise ValueError(f"Incorrect one-time item {item} in cabin {zone}")
        if item == 302:
            hm = struct.pack("<4H", 0xB8, HM_ITEMS[427], 1, 0x8010)
            if hm not in talk[check:give] or not all(
                struct.pack("<3H", OP_WORK_SET_CONST, PLATE_COUNT, n) in talk[mark:]
                for n in range(1, 9)
            ):
                raise ValueError("Missing Rock Climb check or Icicle Plate inscription")
    print("Verified Snowbound Lodge healing and three northern route gifts.")

    from tools.unwritten import sinnoh_solaceon as solaceon

    from tools.unwritten import sinnoh_hq as hq
    from tools.unwritten import sinnoh_forest as forest
    from tools.unwritten.story_scripts import (
        OP_ACTOR_DELETE,
        OP_ACTOR_NEW,
        DIR_RIGHT,
        DIR_UP,
    )
    from tools.unwritten.kanto import LOCAL_FLAG
    from tools.unwritten.story_scripts import CMP_LT, CMP_GE

    for port, tile, dest, landing in (
        (frontier.SNOWPOINT, (356, 247), frontier.FIGHT_AREA, (623, 434, DIR_RIGHT)),
        (frontier.FIGHT_AREA, (619, 435), frontier.SNOWPOINT, (356, 246, DIR_UP)),
    ):
        table, body = field(port)
        (sailor,) = [
            row for row in table["npcs"] if struct.unpack_from("<2H", row, 28) == tile
        ]
        sail = interaction(body, struct.unpack_from("<H", sailor, 10)[0])
        warp = struct.pack("<5H", OP_MAP_CHANGE_WARP, ZONE_BASE + dest, *landing)
        if (
            struct.unpack_from("<H", sailor, 2)[0] != ACTOR_BASE + 56
            or warp not in sail
        ):
            raise ValueError(f"Incorrect Battle Zone ferry at {port}")
        if port == frontier.SNOWPOINT:
            first = struct.pack("<3H", OP_WORK_CMP_CONST, OPENING, frontier.NATIONAL)
            enter = struct.pack(
                "<6H",
                OP_ACTOR_NEW,
                366,
                241,
                DIR_DOWN,
                frontier.SCENE_ACTOR_BASE,
                ACTOR_BASE + 138,
            )
            leave = struct.pack("<2H", OP_ACTOR_DELETE, frontier.SCENE_ACTOR_BASE)
            if (
                not 0
                <= sail.find(first)
                < sail.find(enter)
                < sail.find(leave)
                < sail.find(warp)
            ):
                raise ValueError("Missing Cynthia farewell before sailing")

    table, body = field(forest.FOREST)
    setup = interaction(body, struct.unpack_from("<H", table["trailer"], 8)[0])
    badge = struct.pack("<3H", OP_WORK_CMP_CONST, OPENING, forest.CLEAR + 1)
    if (
        badge not in setup
        or struct.pack(
            "<5H", OP_WORK_SET_CONST, 0x801E, forest.GARDENIA_LEFT, OP_FLAG_GET, 0x801E
        )
        not in setup
        or struct.pack(
            "<5H", OP_WORK_SET_CONST, 0x801E, forest.GARDENIA_LEFT, OP_FLAG_SET, 0x801E
        )
        not in actor_by_graphic(forest.FOREST, 127)
    ):
        raise ValueError("Missing Gardenia encounter or departure at the Old Chateau")

    from tools.unwritten.story_scripts import OP_ACTOR_MSG, MSGFILE_SCRIPT

    for zone, z, height, dest, landing, layer in (
        (mountain.WORLD + 2, 23, 16, mountain.HIGH_ISLANDS, 15, 9),
        (mountain.HIGH_ISLANDS, 15, 144, mountain.WORLD + 2, 23, 1),
    ):
        table, body = field(zone)
        (guide,) = [
            row
            for row in table["npcs"]
            if struct.unpack_from("<H", row, 2)[0] == ACTOR_BASE + 138
        ]
        uid = struct.unpack_from("<H", guide)[0]
        repeat = struct.pack("<4H", OP_ACTOR_MSG, MSGFILE_SCRIPT, 1, uid)
        if repeat not in actor_by_graphic(zone, 138):
            raise ValueError(f"Missing west wall follow-up in {zone}")
        (entry,) = [
            struct.unpack_from("<H", row)[0]
            for row in table["bgs"]
            if struct.unpack_from("<3i", row, 8) == (15, z, height)
        ]
        cross = interaction(body, entry)
        transfer = struct.pack(
            "<5H", OP_MAP_CHANGE_CORE, ZONE_BASE + dest, 16, layer, landing
        )
        if transfer not in cross:
            raise ValueError(f"Disconnected west wall in {zone}")
        if layer == 9:
            first = struct.pack("<4H", OP_ACTOR_MSG, MSGFILE_SCRIPT, 0, uid)
            mark = struct.pack(
                "<5H",
                OP_WORK_SET_CONST,
                0x801E,
                mountain.CYNTHIA_SPLIT,
                OP_FLAG_SET,
                0x801E,
            )
            if not 0 <= cross.find(first) < cross.find(mark) < cross.find(transfer):
                raise ValueError("Missing Cynthia split before the west wall crossing")

    arena = actor_by_graphic(distortion.GIRATINA, 230)

    unlock = arena.index(struct.pack("<3H", OP_WORK_SET_CONST, OPENING, distortion.PORTAL))
    for result, cond in ((distortion.WILD_RESULT_CAUGHT, CMP_EQ), (distortion.WILD_RESULT_FAINTED, CMP_NE)):
        gate = struct.pack("<4HB", OP_WORK_CMP_CONST, 0x8015, result, OP_JUMP_IF, cond)
        at = arena.index(gate, 0, unlock) + len(gate)
        target = at + 4 + struct.unpack_from("<i", arena, at)[0]
        if (target < unlock) != (cond == CMP_EQ):
            raise ValueError("Giratina must be caught or defeated to open the portal")
    for graphic, speaker, lines in (
        (138, distortion.SCENE_ACTOR_BASE, (3, 8, 11, 12)),
        (120, distortion.SCENE_ACTOR_BASE + 1, (4, 5, 7, 9, 10)),
    ):
        spawn = struct.pack(
            "<6H", OP_ACTOR_NEW, 15, 23, DIR_UP, speaker, ACTOR_BASE + graphic
        )
        if spawn not in arena or any(
            struct.pack("<4H", OP_ACTOR_MSG, MSGFILE_SCRIPT, line, speaker)
            not in arena[arena.index(spawn) :]
            for line in lines
        ):
            raise ValueError(f"Missing Giratina resolution speaker {graphic}")
    for zone, before, after, stage in (
        (distortion.PITS, (29, 42), (28, 46), distortion.RELEASED),
        (distortion.DEPTHS, (10, 42), (15, 37), distortion.DEFEATED),
    ):
        table, body = field(zone)
        positions = {
            struct.unpack_from("<2H", row, 28)
            for row in table["npcs"]
            if struct.unpack_from("<H", row, 2)[0] == ACTOR_BASE + 138
        }
        if (
            positions != {before, after}
            or struct.pack("<3H", OP_WORK_SET_CONST, OPENING, stage) not in body
        ):
            raise ValueError(f"Missing Cynthia transfer in Distortion World {zone}")

    for zone, flag, first, stop, positions in (
        (frontier.VICTORY_ROAD, LOCAL_FLAG, 0, frontier.NATIONAL, ((45, 33),)),
        (
            distortion.GIRATINA,
            LOCAL_FLAG,
            distortion.DEFEATED,
            distortion.PORTAL,
            ((15, 16),),
        ),
        (
            distortion.GIRATINA,
            LOCAL_FLAG + 1,
            distortion.PORTAL,
            distortion.RETURN,
            ((15, 18),),
        ),
        (mountain.NORTH, LOCAL_FLAG + 1, 0, lakes.ACUITY, ((14, 10), (14, 11))),
        (mountain.NORTH, LOCAL_FLAG, hq.FREE, distortion.RETURN, ((19, 41),)),
        (mountain.TUNNEL, LOCAL_FLAG, hq.FREE, distortion.RETURN, ((16, 14),)),
        (mountain.MURAL, LOCAL_FLAG, 0, hq.FREE, ((7, 23),)),
        (mountain.MURAL, LOCAL_FLAG + 2, hq.FREE, 0x7FFF, ((6, 24), (8, 24))),
        (hq.LOBBY, LOCAL_FLAG + 2, distortion.RETURN, 0x7FFF, ((33, 19),)),
    ):
        table, body = field(zone)
        kind, entry = struct.unpack_from("<HH", table["trailer"])
        init = interaction(body, entry)
        expected = (
            struct.pack("<HH", OP_FLAG_SET, flag)
            + struct.pack(
                "<4HBi", OP_WORK_CMP_CONST, OPENING, first, OP_JUMP_IF, CMP_LT, 17
            )
            + struct.pack(
                "<4HBi", OP_WORK_CMP_CONST, OPENING, stop, OP_JUMP_IF, CMP_GE, 4
            )
            + struct.pack("<HH", OP_FLAG_RESET, flag)
        )
        if kind != 2 or expected not in init:
            raise ValueError(f"Incorrect story visibility in zone {zone}, flag {flag}")
        for pos in positions:
            (row,) = [
                r for r in table["npcs"] if struct.unpack_from("<2H", r, 28) == pos
            ]
            hide, talk = struct.unpack_from("<2H", row, 8)
            if hide != flag or not interaction(body, talk):
                raise ValueError(f"Missing story interaction in zone {zone} at {pos}")

    for zone, pos in ((LAKE_VERITY, (49, 43)), (lakes.RAID, (54, 38))):
        table, body = field(zone)
        (row,) = [r for r in table["npcs"] if struct.unpack_from("<2H", r, 28) == pos]
        if struct.unpack_from("<H", row, 2)[0] != DAWN or not interaction(
            body, struct.unpack_from("<H", row, 10)[0]
        ):
            raise ValueError(f"Missing Dawn interaction at Lake Verity in zone {zone}")
    print(
        "Verified Galactic HQ, Coronet visibility and Dawn at both Lake Verity stages."
    )

    requests = actor_by_graphic(special.DEVELOPER, 29)
    for level in range(1, 4):
        request = struct.pack("<3H", OP_WORK_CMP_CONST, special.NATURE_PROGRESS, level)
        inspect = struct.pack(
            "<3H", OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION, 0x161 + level
        )
        failed = struct.pack(
            "<4HB", OP_WORK_CMP_CONST, UNWRITTEN_WORK_STORY_ACTION, 0, OP_JUMP_IF, CMP_EQ
        )
        award = struct.pack(
            "<3H", OP_WORK_SET_CONST, special.NATURE_PROGRESS, level + 1
        )
        if not (
            0
            <= requests.find(request)
            < requests.find(inspect)
            < requests.find(failed, requests.find(inspect))
            < requests.find(
                struct.pack("<4H", 0xB5, special.NATURE_PRIZES[level - 1][0], 1, 0x8010)
            )
            < requests.find(award)
        ):
            raise ValueError(f"Incorrect nature prize at step {level}")

    boy = actor_by_graphic(pastoria.COMBEE_HOUSE, 5)
    request = pastoria.COMBEE_REQUEST
    if not (
        0
        <= boy.find(struct.pack("<3H", OP_WORK_CMP_CONST, request, 2))
        < boy.find(struct.pack("<3H", OP_WORK_SET_CONST, request, 1))
        < boy.find(struct.pack("<3H", OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION, 0x161))
        < boy.find(
            struct.pack(
                "<4HB", OP_WORK_CMP_CONST, UNWRITTEN_WORK_STORY_ACTION, 3, OP_JUMP_IF, CMP_NE
            )
        )
        < boy.find(struct.pack("<4H", 0xB5, 215, 1, 0x8010))
        < boy.find(struct.pack("<3H", OP_WORK_SET_CONST, request, 2))
    ):
        raise ValueError("Pastoria must require both Combee sexes for one Macho Brace")

    hiker = actor_by_graphic(solaceon.RUINS_HIKER, 20)
    loan = struct.pack("<4H", 0xB8, solaceon.DEFOG, 1, 0x8010)
    reward = struct.pack("<4H", 0xB5, 75, 1, 0x8010)
    if (
        not 0 <= hiker.find(loan) < hiker.find(reward)
        or struct.pack("<4H", 0xB6, solaceon.DEFOG, 1, 0x8010) in hiker
    ):
        raise ValueError("Solaceon Ruins must lend Defog without consuming it")
    tower, body = field(solaceon.LOST_TOWER)
    for x, item, receipt in (
        (7, 247, solaceon.TOWER_SPELL_TAG),
        (8, 224, solaceon.TOWER_CLEANSE_TAG),
    ):
        (row,) = [
            r for r in tower["npcs"] if struct.unpack_from("<HH", r, 28) == (x, 9)
        ]
        talk = interaction(body, struct.unpack_from("<H", row, 10)[0])
        weather = struct.pack(
            "<7HB",
            OP_WORK_SET_CONST,
            UNWRITTEN_WORK_STORY_ACTION,
            0x160,
            OP_WORK_CMP_CONST,
            UNWRITTEN_WORK_STORY_ACTION,
            1,
            OP_JUMP_IF,
            CMP_NE,
        )
        seen = struct.pack("<3H", OP_WORK_CMP_CONST, receipt, 1)
        give = struct.pack("<4H", 0xB5, item, 1, 0x8010)
        mark = struct.pack("<3H", OP_WORK_SET_CONST, receipt, 1)
        if (
            not 0
            <= talk.find(weather)
            < talk.find(seen)
            < talk.find(give)
            < talk.find(mark)
        ):
            raise ValueError(f"Incorrect Lost Tower gift {item}")
    print("Verified the Solaceon Ruins loan and both Lost Tower fog checks.")

    exchange = counter(oreburgh.MUSEUM, 6, 4)
    from tools.unwritten import sinnoh_eterna as eterna, sinnoh_galactic as galactic

    excavation = actor_by_graphic(eterna.HOUSE, 17)
    for zone in (eterna.HOUSE, eterna.CITY, oreburgh.MUSEUM):
        if any(
            struct.pack("<4H", op, 428, 1, 0x8010) in field(zone)[1]
            for op in (0xB5, 0xB8)
        ):
            raise ValueError(f"Retired Kit dependency in zone {zone}")
    shop = actor_by_graphic(galactic.SHOP, 15)
    owns_pass = struct.pack("<4H", 0xB8, galactic.CYCLING_PASS, 1, 0x8010)
    grant = struct.pack("<4H", 0xB5, galactic.CYCLING_PASS, 1, 0x8010)
    advance = struct.pack("<3H", OP_WORK_SET_CONST, galactic.OPENING, galactic.BIKING)
    if not 0 <= shop.find(owns_pass) < shop.find(grant) < shop.find(advance) or any(
        struct.pack("<4H", 0xB5, item, 1, 0x8010) in shop for item in (287, 450)
    ):
        raise ValueError("Cycle Shop must issue the pass before advancing the story")
    stage = struct.pack("<3H", OP_WORK_CMP_CONST, galactic.OPENING, galactic.BIKING)
    for gate in (galactic.NORTH_GATE, galactic.SOUTH_GATE):
        actors, body = field(gate)
        original = data["events"][data["zones"][gate]["events"]]
        (bounds,) = [t[1:5] for t in original["triggers"] if t[0] == 3]
        (entry,) = [
            struct.unpack_from("<H", row)[0]
            for row in actors["triggers"]
            if struct.unpack_from("<2H", row, 2) == (0, galactic.WORK_LOCAL_SCENE)
            and struct.unpack_from("<5H", row, 10) == (*bounds, 0)
        ]
        check = interaction(body, entry)
        riding = struct.pack("<2H", 0x78, 0x8010)
        admit = struct.pack("<3H", OP_WORK_SET_CONST, galactic.WORK_LOCAL_SCENE, 1)
        if (
            not 0
            <= check.find(stage)
            < check.find(owns_pass)
            < check.find(riding)
            < check.find(admit)
        ):
            raise ValueError(f"Missing Cycling Road Pass check in gate {gate}")
    print("Verified Eterna's pass reward and both Cycling Road entry triggers.")
    for item, (species, _) in oreburgh.FOSSILS.items():
        take = struct.pack("<4H", 0xB6, item, 1, 0x8010)
        record = struct.pack("<3H", OP_WORK_SET_CONST, oreburgh.FOSSIL, item)
        award = struct.pack("<5H", OP_POKEMON_PARTY_ADD, 0x8010, species, 0, 20)
        if struct.pack(
            "<4H", 0xB5, item, 1, 0x8010
        ) not in excavation or not 0 <= exchange.find(take) < exchange.find(
            record
        ) < exchange.find(award):
            raise ValueError(f"Missing Oreburgh fossil exchange for item {item}")
    _, city = field(oreburgh.CITY)
    clear = struct.pack("<3H", OP_WORK_SET_CONST, oreburgh.EXTRACTING, 0)
    if clear not in city or clear in exchange:
        raise ValueError(
            "Oreburgh Museum must finish extraction when the player leaves"
        )

    table, cavern = field(lakes.VERITY_CAVERN)
    (mesprit,) = [
        row
        for row in table["npcs"]
        if struct.unpack_from("<H", row, 2)[0] == ACTOR_BASE + 152
    ]
    release = interaction(cavern, struct.unpack_from("<H", mesprit, 10)[0])
    for work, value in ((UNWRITTEN_MESPRIT_STATE, 1), (UNWRITTEN_MESPRIT_ZONE, ZONE_BASE + 342)):
        if struct.pack("<3H", OP_WORK_SET_CONST, work, value) not in release:
            raise ValueError("Verity Cavern does not release Mesprit on Route 201")
    _, hall = field(league.HALL)

    family, house = field(celestic.GRANDPARENTS)
    (elder,) = [
        row
        for row in family["npcs"]
        if struct.unpack_from("<H24xHH", row, 2) == (ACTOR_BASE + 18, 2, 6)
    ]
    research = interaction(house, struct.unpack_from("<H", elder, 10)[0])
    if struct.pack("<3H", OP_WORK_SET_CONST, celestic.RESEARCH, 1) not in research:
        raise ValueError("Celestic elder does not unlock the Spear Pillar rifts")
    summit, stairs = field(215)
    entry = struct.unpack_from("<H", summit["trailer"], 2)[0]
    select = interaction(stairs, entry)
    gate = struct.pack(
        "<4HB", OP_WORK_CMP_CONST, celestic.RESEARCH, 1, OP_JUMP_IF, CMP_NE
    )
    if gate not in select:
        raise ValueError("Spear Pillar ignores the elder's research")
    for room, item, state in special.ORB_ROOMS:
        _, rift = field(room)
        bag = struct.pack("<4H", 0xB8, item, 1, 0x8010)
        if bag not in select or select.index(bag) < select.index(gate):
            raise ValueError(f"Missing bag check for orb {item}")
        for slot in range(6):
            held = struct.pack(
                "<7H", 0x110, 0x8010, slot, 6, OP_WORK_CMP_CONST, 0x8010, item
            )
            if held not in select:
                raise ValueError(f"Missing held orb {item} check for party slot {slot}")
        for result in (1, 2):
            if struct.pack("<3H", OP_WORK_SET_CONST, state, result) not in rift:
                raise ValueError(f"Missing rift outcome {result} in room {room}")
        reset = struct.pack(
            "<4HBi3H",
            OP_WORK_CMP_CONST,
            state,
            2,
            OP_JUMP_IF,
            CMP_NE,
            6,
            OP_WORK_SET_CONST,
            state,
            0,
        )
        if reset not in hall:
            raise ValueError(f"League must reopen defeated rift {room} only")
    print("Verified Celestic research, both orb checks and League rift resets.")

    from tools.unwritten.unwritten_layout import UNWRITTEN_CRESSELIA_STATE
    from tools.unwritten.sinnoh_roamers import BIRDS

    clearing_table, clearing = field(moon.CLEARING)

    def clearing_script(graphic):
        (row,) = [
            npc
            for npc in clearing_table["npcs"]
            if struct.unpack_from("<H24xHH", npc, 2) == (ACTOR_BASE + graphic, 16, 15)
        ]
        return interaction(clearing, struct.unpack_from("<H", row, 10)[0])

    departure = clearing_script(159)
    pickup = clearing_script(87)
    award = struct.pack("<4H", 0xB5, 453, 1, 0x8010)
    if (
        award in departure
        or award not in pickup
        or struct.pack("<3H", OP_WORK_SET_CONST, moon.QUEST, moon.WING) not in pickup
        or struct.pack("<3H", OP_WORK_CMP_CONST, UNWRITTEN_CRESSELIA_STATE, 0)
        not in clearing
    ):
        raise ValueError("Fullmoon Island must leave a separate Lunar Wing pickup")
    _, oak = field(special.OAK_HOUSE)
    records = set(range(UNWRITTEN_MESPRIT_STATE, UNWRITTEN_MESPRIT_STATE + 5))
    for work, route in ((UNWRITTEN_CRESSELIA_STATE, 388), *BIRDS):
        if not 0x6000 <= work <= 0x601B or records.intersection(range(work, work + 5)):
            raise ValueError(f"Overlapping Sinnoh roaming record {work:#x}")
        records.update(range(work, work + 5))
        start = struct.pack(
            "<15H",
            OP_WORK_SET_CONST,
            work,
            1,
            OP_WORK_SET_CONST,
            work + 1,
            ZONE_BASE + route,
            0xCB,
            work + 2,
            0x3FFF,
            OP_WORK_SET_CONST,
            work + 3,
            0,
            OP_WORK_SET_CONST,
            work + 4,
            0,
        )
        source = departure if work == UNWRITTEN_CRESSELIA_STATE else oak
        reset = struct.pack(
            "<4HBi", OP_WORK_CMP_CONST, work, 2, OP_JUMP_IF, CMP_NE, len(start)
        )
        if source.count(start) != 1 or hall.count(reset + start) != 1:
            raise ValueError(f"Missing roamer release or League reset at {work:#x}")
        if source is oak and struct.pack("<3H", OP_WORK_CMP_CONST, work, 3) not in oak:
            raise ValueError("Oak must check all three captures")
    print("Verified five roaming releases and their League reset conditions.")
    _, acuity = field(lakes.ACUITY_CAVERN)
    if (
        struct.pack(
            "<5H", OP_WORK_SET_CONST, 0x801E, lakes.UXIE_GONE, OP_FLAG_SET, 0x801E
        )
        not in acuity
        or struct.pack(
            "<5H", OP_WORK_SET_CONST, 0x801E, lakes.UXIE_GONE, OP_FLAG_RESET, 0x801E
        )
        not in hall
        or struct.pack("<3H", OP_WORK_CMP_CONST, UNWRITTEN_MESPRIT_STATE, 2) not in hall
        or struct.pack(
            "<5H", OP_WORK_SET_CONST, 0x801E, turnback.ORB, OP_FLAG_RESET, 0x801E
        )
        in hall
        or struct.pack(
            "<5H", OP_WORK_SET_CONST, 0x801E, turnback.ORB, OP_FLAG_SET, 0x801E
        )
        in acuity
    ):
        raise ValueError("Lake guardian resets must leave the Griseous Orb alone")

    def donor_entry(zone, uid):
        events = data["events"][data["zones"][zone]["events"]]
        (donor,) = [obj for obj in events["objects"] if obj[0] == uid]
        table, body = field(zone)
        (actor,) = [
            row
            for row in table["npcs"]
            if struct.unpack_from("<HH", row, 28) == tuple(donor[12:14])
        ]
        return body, struct.unpack_from("<H", actor, 10)[0]

    def donor_script(zone, uid):
        return interaction(*donor_entry(zone, uid))

    from tools.unwritten import sinnoh_chase as chase
    from tools.unwritten.story_johto_siege import OP_TRAINER_BATTLE
    from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_TRAINER_BASE

    mansion = donor_script(special.MANSION, 2)
    cursor = 0
    for tid in (897, 898, 899, 900, 901, 892, 893):
        battle = struct.pack(
            "<4H", OP_TRAINER_BATTLE, UNWRITTEN_SINNOH_TRAINER_BASE + tid - 1, 0, 0
        )
        verify_trainer_result(
            mansion,
            battle,
            ("Mansion", tid),
            before_blackout=struct.pack(
                "<3H", OP_WORK_SET_CONST, special.MAID_TARGET, 1
            ),
        )
        cursor = mansion.index(battle, cursor) + len(battle)
        if tid == 901:
            check = struct.pack("<3H", 0x1A, special.MAID_TURNS, special.MAID_TARGET)
            cursor = mansion.index(check, cursor) + len(check)
    if (
        mansion.count(struct.pack("<3H", OP_WORK_SET_CONST, special.MAID_TARGET, 1))
        != 2
    ):
        raise ValueError("Missing daily Mansion win or blackout state")
    from tools.unwritten import sinnoh_celestic as charm
    from tools.unwritten.kanto import LOCAL_FLAG as rehearsal_flag

    table, body = field(charm.ROUTE_218)
    if struct.pack("<3H", OP_WORK_CMP_CONST, OPENING, charm.PAINTING) not in body:
        raise ValueError("Missing Old Charm check on Route 218")
    for obj in range(14, 20):
        _, entry = donor_entry(charm.ROUTE_218, obj)
        if not any(
            struct.unpack_from("<HH", row, 8) == (rehearsal_flag, entry)
            for row in table["npcs"]
        ):
            raise ValueError(f"Missing Route 218 group member {obj}")
    print(
        "Verified all six Route 218 performers, Mansion beds and seven challenge battles."
    )

    diners = data["events"][data["zones"][chase.RESTAURANT]["events"]]["objects"]
    for seat, pair in enumerate(
        (
            (536, 551),
            (545, 546),
            (542, 543),
            (539, 535),
            (548, 540),
            (552, 544),
            (538, 547),
            (541, 550),
            (549, 537),
        )
    ):
        battle = struct.pack(
            "<4H",
            OP_TRAINER_BATTLE,
            *(UNWRITTEN_SINNOH_TRAINER_BASE + i - 1 for i in pair),
            0,
        )
        mark = struct.pack(
            "<3H", 0x13, chase.DINING_ROOMS[seat // 5], 4 << (3 * (seat % 5))
        )
        for entry in (4 + 2 * seat, 5 + 2 * seat):
            (uid,) = [o[0] for o in diners if o[5] == entry]
            script = donor_script(chase.RESTAURANT, uid)
            verify_trainer_result(script, battle, ("Seven Stars", seat, uid))
            if script.find(mark) < script.index(battle):
                raise ValueError(f"Missing shared Seven Stars victory at table {seat}")

    from tools.unwritten import sinnoh_solaceon as news

    for zone, attendant, script, fan, item in (
        (news.TOWN, 3, 2200, 8, 11),
        (news.DAY_CARE, 0, 2201, 1, 229),
    ):
        if donor_entry(zone, attendant)[1] != script:
            raise ValueError(f"Missing Day Care attendant in {zone}")
        if struct.pack("<4H", 0xB5, item, 1, 0x8010) not in donor_script(zone, fan):
            raise ValueError(f"Missing Solaceon gift in {zone}")

    editor = donor_script(news.NEWS_OFFICE, 0)
    for ball in (2, 3, 4, 6, 7, 8, 9, 10, 11, 13, 14, 15):
        if (
            editor.count(
                struct.pack("<3H", OP_WORK_SET_CONST, news.ASSIGNMENT, news.HELD + ball)
            )
            != 1
        ):
            raise ValueError(f"Missing News Press reward {ball}")
    pos = 0
    for args in (
        (0x102, 0x8010, 0x8011),
        (0x110, 0x8010, 0x8011, 5),
        (0x1A, 0x8010, news.ASSIGNMENT),
        (0xB5, 93, 1, 0x8010),
        (0xB5, 0x8013, 3, 0x8010),
        (0xB6, 93, 1, 0x8010),
        (OP_WORK_SET_CONST, news.ASSIGNMENT, news.PAID),
    ):
        cmd = struct.pack(f"<{len(args)}H", *args)
        pos = editor.index(cmd, pos) + len(cmd)

    shore, route_script = field(shaymin.ROUTE)
    (tablet,) = [
        row
        for row in shore["bgs"]
        if struct.unpack_from("<3i", row, 8) == (908, 491, 64)
    ]
    inscription = interaction(route_script, struct.unpack_from("<H", tablet)[0])
    oak = donor_script(shaymin.ROUTE, 3)
    path = struct.pack("<3H", OP_WORK_SET_CONST, 0x801E, shaymin.PATH)
    prompt, read, commit = (
        struct.pack("<3H", OP_WORK_SET_CONST, shaymin.ACTION, action)
        for action in (0x205, 0x206, 0x207)
    )
    if not (
        inscription.index(path + struct.pack("<2H", OP_FLAG_GET, 0x801E))
        < inscription.index(read)
        and oak.index(prompt)
        < oak.index(commit)
        < oak.index(path + struct.pack("<2H", OP_FLAG_SET, 0x801E))
    ):
        raise ValueError("Invalid Route 224 inscription sequence")

    for zone, obj, script in ((372, 1, 2284), (456, 0, 2283), (171, 1, 2285)):
        if donor_entry(zone, obj)[1] != script:
            raise ValueError(f"Wrong shard tutor in zone {zone}")
    for zone, tutor in ((364, 0), (502, 1)):
        body = donor_script(zone, 0)
        pos = 0
        for args in (
            (0x1D1, tutor, 0x8010),
            (0x1D4, tutor, 0x8010, 0x8011),
            (0x102, 0x8010, 0x8011),
            (0x1D2, tutor, 0x8011, 0x8010),
            (0x1D3, tutor, 0x8011, 0x8001),
            (0x29, 0x8000, 0x8011, 0x1C, 2288),
        ):
            command = struct.pack(f"<{len(args)}H", *args)
            pos = body.index(command, pos) + len(command)

    for zone, uid, actions in (
        (
            42,
            0,
            (
                (0x108, 0x8010, 0x8011),
                (0x109, 0x8010, 0x8012, 0x8011, 0),
                (0x10A, 0x8013, 0x8011, 0x8012),
                (0x10B, 0x8011, 0x8012, 0),
            ),
        ),
        (76, 2, ((0x113, 0x8010, 0x8011), (0x105, 0x8010, 0x8011, 1))),
        (
            129,
            0,
            ((0x1D5, 0x8010, 0x8011), (0x1D6, 0x8010, 0x8011), (0xB6, 93, 1, 0x8010)),
        ),
    ):
        ops = donor_script(zone, uid)
        pos = 0
        if zone == 129:
            pos = ops.index(struct.pack("<4H", 0xB8, 93, 1, 0x8010)) + 8
        for args in ((0x107, 0, 0x8010, 0x8011, 0), (0x102, 0x8010, 0x8011), *actions):
            cmd = struct.pack(f"<{len(args)}H", *args)
            if ops.count(cmd) != 1 or ops.find(cmd) < pos:
                raise ValueError(
                    f"Invalid party service command {args[0]:#x} in zone {zone}"
                )
            pos = ops.index(cmd) + len(cmd)

        if zone == 129:
            learn = ops.index(struct.pack("<3H", 0x1D6, 0x8010, 0x8011)) + 6
            branch = struct.pack(
                "<4HB", OP_WORK_CMP_CONST, 0x8010, 0, OP_JUMP_IF, CMP_NE
            )
            target = learn + len(branch)
            cancel = target + 4 + struct.unpack_from("<i", ops, target)[0]
            if not ops.startswith(branch, learn) or not pos <= cancel < len(ops):
                raise ValueError(
                    "Cancelling a move lesson must bypass Heart Scale payment"
                )

    for i, (zone, uid) in enumerate(((54, 1), (76, 0), (170, 1), (499, 0))):
        ops = donor_script(zone, uid)
        test = struct.pack("<6H", 0x29, 0x8010, 0x50B8, 0x12, 0x8010, 1 << i)
        check = struct.pack("<4H", 0x1B5, 0x8010, 48 + i, 0x8011)
        trade = struct.pack("<3H", 0x1B4, 48 + i, 0x8011)
        mark = struct.pack("<3H", 0x13, 0x50B8, 1 << i)
        if not 0 <= ops.find(test) < ops.find(check) < ops.find(trade + mark):
            raise ValueError(f"Invalid local trade in zone {zone}")

    rods = ((389, 1, 445), (356, 28, 446), (188, 6, 447))
    for zone, uid, rod in rods:
        ops = donor_script(zone, uid)
        check = struct.pack("<4H", 0xB8, rod, 1, 0x8010)
        give = struct.pack("<4H", 0xB5, rod, 1, 0x8010)
        if ops.count(give) != 1 or not 0 <= ops.find(check) < ops.find(give):
            raise ValueError(f"Wrong fishing rod gift or ownership check in {zone}")

    receipts = set()
    for zone, (uid, source, bit, _) in GIFTS.items():
        if zone not in TM_GIFTS and (1 << bit) & (MET_REMINDER | MET_DELETER):
            raise ValueError(f"Gift receipt overlaps a party service in map {zone}")
        ops = donor_script(zone, uid)
        item = 1041 if zone == 79 else source
        give = struct.pack("<4H", 0xB5, item, 1, 0x8010)
        receipt = (
            struct.pack("<5H", OP_WORK_SET_CONST, 0x801E, bit, OP_FLAG_SET, 0x801E)
            if zone in TM_GIFTS
            else struct.pack("<3H", 0x13, GIFT_WORK, 1 << bit)
        )
        check = (
            struct.pack(
                "<6H", OP_WORK_SET_CONST, 0x801E, bit, OP_FLAG_GET, 0x801E, 0x8010
            )
            if zone in TM_GIFTS
            else struct.pack("<6H", 0x29, 0x8010, GIFT_WORK, 0x12, 0x8010, 1 << bit)
        )
        if (
            receipt in receipts
            or check not in ops
            or ops.index(check) > ops.find(give)
            or ops.count(give) != 1
            or ops.find(receipt) < ops.index(give)
        ):
            raise ValueError(f"Broken gift or shared receipt on map {zone}")
        receipts.add(receipt)

    rides = 0
    for building, floors in BUILDINGS.items():
        stops = []
        for zone in floors:
            events = data["events"][data["zones"][zone]["events"]]
            (door,) = [i for i, row in enumerate(events["warps"]) if row[2] == building]
            room, slot = struct.unpack_from("<HH", field(zone)[0]["warps"][door])
            if slot or room < ZONE_BASE:
                raise ValueError(f"Missing elevator in map {zone}")
            stops.append((room - ZONE_BASE, zone, door))
        for i, (room, zone, door) in enumerate(stops):
            table, body = field(room)
            if building == LIGHTHOUSE:
                _, zone, door = stops[1 - i]
                rides += 1
            if struct.unpack_from("<HH", table["warps"][0]) != (ZONE_BASE + zone, door):
                raise ValueError(f"Wrong elevator exit in map {room}")
            if building == LIGHTHOUSE:
                continue
            entries = {struct.unpack_from("<H", b)[0] for b in table["bgs"]}
            entries.update(struct.unpack_from("<H", a, 10)[0] for a in table["npcs"])
            (entry,) = entries
            if building in (105, 114):
                panels = {struct.unpack("<4H3i", b) for b in table["bgs"]}
                if (entry, 0, 0, 0, 1, 5, 0) not in panels or (
                    entry,
                    0,
                    0,
                    0,
                    3,
                    5,
                    0,
                ) not in panels:
                    raise ValueError(
                        f"Apartment panel inaccessible from entrance in {room}"
                    )
                (step,) = table["triggers"]
                if struct.unpack_from("<7H", step) != (entry, 0, 0, 0, 0, 3, 5):
                    raise ValueError(f"Missing elevator step in {room}")
            ops = interaction(body, entry)
            for dest, _, _ in stops:
                if dest == room:
                    continue
                if (
                    struct.pack(
                        "<5H", OP_MAP_CHANGE_WARP, ZONE_BASE + dest, 3, 5, DIR_DOWN
                    )
                    not in ops
                ):
                    raise ValueError(f"Missing elevator ride from {room} to {dest}")
                rides += 1
    return len(receipts) + len(rods), rides


def verify_trainer_result(code, battle, key, *, before_blackout=b""):
    from tools.unwritten.story_johto_siege import (
        OP_BATTLE_IS_VICTORY,
        OP_CALL_TRAINER_LOSE,
        OP_TRAINER_BATTLE_END,
    )
    from tools.unwritten.story_scripts import OP_WORK_CMP_CONST, OP_JUMP_IF, CMP_NE

    branch = struct.pack(
        "<6HB",
        OP_BATTLE_IS_VICTORY,
        0x8010,
        OP_WORK_CMP_CONST,
        0x8010,
        1,
        OP_JUMP_IF,
        CMP_NE,
    )
    pos = code.find(battle + branch)
    if pos < 0:
        raise ValueError(f"Missing trainer result check for {key}")
    pc = pos + len(battle) + len(branch)
    delta, win = struct.unpack_from("<iH", code, pc)
    lost = pc + 4 + delta
    if (
        win != OP_TRAINER_BATTLE_END
        or delta <= 0
        or not code.startswith(
            before_blackout + struct.pack("<H", OP_CALL_TRAINER_LOSE), lost
        )
    ):
        raise ValueError(f"Invalid blackout branch for {key}")


def verify_signs(data, headers, entities, scripts, matrices, lands, texts):
    from tools.unwritten.base_lib import decode_gen5_text
    from tools.unwritten import hgss_to_bw2_map as maps
    from tools.unwritten.import_sinnoh_maps import is_sign
    from tools.unwritten.sinnoh import top_terrain
    from tools.unwritten.story_scripts import OP_SYSTEM_MSG

    count = 0
    for i, zone in enumerate(data["zones"]):
        signs = [o for o in data["events"][zone["events"]]["objects"] if is_sign(o)]
        if not signs:
            continue
        header = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + i) * pak.ZONE_STRUCT.size
        )
        matrix = matrices[header[3]]
        width = struct.unpack_from("<H", matrix, 4)[0]
        rows = parse_entity_table(entities[header[12]])["bgs"]
        body = scripts[header[4]]
        lines = decode_gen5_text(bytes(texts[header[6]]))

        def chunk(x, z):
            return lands[
                struct.unpack_from("<I", matrix, 8 + 4 * (z // 32 * width + x // 32))[0]
            ]

        def tile(x, z):
            return maps.decode_bw2_sec1_tile(top_terrain(chunk(x, z)), x % 32, z % 32)

        for obj in signs:
            x, z = obj[12:14]
            (entry,) = [
                struct.unpack("<4H3i", r)
                for r in rows
                if struct.unpack_from("<ii", r, 8) == (x, z)
            ]
            start = entry_offset(body, entry[0] - 1)
            stop = min(
                (p for p in script_entries(body) if p > start), default=len(body)
            )
            messages = re.findall(
                struct.pack("<H", OP_SYSTEM_MSG) + rb"(..)\x02\x00",
                body[start:stop],
                re.DOTALL,
            )
            if len(messages) != (2 if (i, x, z) == (33, 56, 714) else 1) or not all(
                lines[int.from_bytes(msg, "little")] for msg in messages
            ):
                raise ValueError(f"Missing sign text {i}/{x}/{z}")
            if not tile(x, z)["blocked"] or not any(
                not t["blocked"] and round(t["y_world"]) == entry[6]
                for t in (
                    tile(x + dx, z + dz)
                    for dx, dz in ((0, 1), (0, -1), (1, 0), (-1, 0))
                )
            ):
                raise ValueError(f"Bad sign collision {i}/{x}/{z}")
            land = chunk(x, z)
            props = maps.unpack_bw2_props(
                land[struct.unpack_from("<I", land, 16)[0] :]
                if land[:2] == b"GC"
                else maps.unpack_bw2_wb_chunk(land)[2]
            )
            if not any(
                p["resource_id"] == data["sign_resources"][str(obj[1])]
                and p["x"] == (x % 32 * 16 - 248) * 4096
                and p["z"] == (248 - z % 32 * 16) * 4096
                and p["y"] == entry[6] * 4096
                for p in props
            ):
                raise ValueError(f"Missing sign model {i}/{x}/{z}")
            count += 1
    if count != 177:
        raise ValueError(f"Expected 177 Sinnoh signs, got {count}")
    return count


def verify_gym_plaques(data, headers, entities, scripts, matrices, lands):
    from tools.unwritten import sinnoh_oreburgh as oreburgh, hgss_to_bw2_map as maps
    from tools.unwritten.sinnoh import top_terrain
    from tools.unwritten.story_scripts import OP_WORK_CMP_CONST
    from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_BADGE_STAGES

    entrances = (
        oreburgh.GYM,
        oreburgh.ETERNA_GYM,
        hearthome.ENTRANCE,
        veilstone.GYM,
        pastoria.GYM,
        canalave.GYM,
        snowpoint.GYM,
        sun.GYM,
    )
    count = 0
    for entrance, stage in zip(entrances, UNWRITTEN_SINNOH_BADGE_STAGES, strict=True):
        source = data["events"][data["zones"][entrance]["events"]]["background"]
        variants = {pastoria.GYM: pastoria.LEVELS, sun.GYM: sun.ROOMS[0]}
        for room in variants.get(entrance, (entrance,)):
            header = pak.ZONE_STRUCT.unpack_from(
                headers, (ZONE_BASE + room) * pak.ZONE_STRUCT.size
            )
            matrix = matrices[header[3]]
            width = struct.unpack_from("<H", matrix, 4)[0]
            body = scripts[header[4]]
            rows = parse_entity_table(entities[header[12]])["bgs"]
            for _, _, x, _, z, *_ in source[:2]:
                matches = [
                    struct.unpack("<4H3i", row)
                    for row in rows
                    if struct.unpack_from("<ii", row, 8) == (x, z)
                ]
                if len(matches) != 1:
                    raise ValueError(
                        f"Missing or overlapping Gym plaque {room}/{x}/{z}"
                    )
                script, _, direction, _, _, _, y = matches[0]
                start = entry_offset(body, script - 1)
                for value in (stage, league.GUARD) if entrance == sun.GYM else (stage,):
                    if (
                        struct.pack("<3H", OP_WORK_CMP_CONST, OPENING, value)
                        not in body[start : start + 40]
                    ):
                        raise ValueError(f"Missing Gym plaque condition {room}/{value}")
                sides = (
                    [(0, 1)] if direction == 0 else [(0, 1), (0, -1), (1, 0), (-1, 0)]
                )
                for dx, dz in sides:
                    u, v = x + dx, z + dz
                    chunk = struct.unpack_from(
                        "<I", matrix, 8 + 4 * (v // 32 * width + u // 32)
                    )[0]
                    tile = maps.decode_bw2_sec1_tile(
                        top_terrain(lands[chunk]), u % 32, v % 32
                    )
                    if not tile["blocked"] and round(tile["y_world"]) == y:
                        break
                else:
                    raise ValueError(f"No approach for Gym plaque {room}/{x}/{z}")
                count += 1
    return count


def verify_leader_results(headers, scripts):
    from tools.unwritten import sinnoh_oreburgh as oreburgh, sinnoh_trainers as teams
    from tools.unwritten.story_johto_siege import OP_TRAINER_BATTLE

    from tools.unwritten.story_scripts import OP_WORK_SET_CONST
    from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_BADGE_STAGES

    gyms = {
        oreburgh.GYM: teams.ROARK,
        oreburgh.ETERNA_GYM: teams.GARDENIA,
        hearthome.GYM: teams.FANTINA,
        veilstone.GYM: teams.MAYLENE,
        **dict.fromkeys(pastoria.LEVELS, teams.WAKE),
        canalave.FLOORS[-1]: teams.BYRON,
        snowpoint.GYM: teams.CANDICE,
        **dict.fromkeys(sun.ROOMS[-1], teams.VOLKNER),
    }
    stages = dict(
        zip(dict.fromkeys(gyms.values()), UNWRITTEN_SINNOH_BADGE_STAGES, strict=True)
    )
    for room, trainer in gyms.items():
        header = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + room) * pak.ZONE_STRUCT.size
        )
        battle = struct.pack(
            "<4H", OP_TRAINER_BATTLE, teams.UNWRITTEN_SINNOH_TRAINER_BASE + trainer - 1, 0, 0
        )
        body = scripts[header[4]]
        verify_trainer_result(body, battle, (room, trainer))
        award = struct.pack("<3H", OP_WORK_SET_CONST, OPENING, stages[trainer])
        reward = struct.pack("<3H", OP_WORK_SET_CONST, OPENING, stages[trainer] + 1)
        start = body.index(battle)
        if not start < body.find(award, start) < body.find(reward, start):
            raise ValueError(f"Sinnoh badge progression mismatch for {room}/{trainer}")
    return len(gyms)


def verify_trainers(data, headers, entities, scripts, trainers):
    from tools.unwritten.sinnoh_trainers import BLOCK, UNWRITTEN_SINNOH_TRAINER_BASE
    from tools.unwritten.sinnoh_scripts import trainer_hours
    from tools.unwritten.story_johto_siege import OP_TRAINER_BATTLE

    staged = {}
    teams = Counter()
    for zone in range(len(headers) // pak.ZONE_STRUCT.size - ZONE_BASE):
        hdr = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + zone) * pak.ZONE_STRUCT.size
        )
        for actor in parse_entity_table(entities[hdr[12]])["npcs"]:
            tid = struct.unpack_from("<H", actor, 16)[0]
            if UNWRITTEN_SINNOH_TRAINER_BASE <= tid < UNWRITTEN_SINNOH_TRAINER_BASE + BLOCK:
                x, z = struct.unpack_from("<HH", actor, 28)
                staged[zone, tid, x, z] = actor, scripts[hdr[4]]
    for zone, header in enumerate(data["zones"]):
        # The old quiz rooms coexist in the ROM with Platinum's symbol gym.
        if 92 <= zone <= 100:
            continue
        for obj in data["events"][header["events"]]["objects"]:
            event = obj[5]
            if not (3000 <= event < 3000 + BLOCK or 5000 <= event < 5000 + BLOCK):
                continue
            tid = UNWRITTEN_SINNOH_TRAINER_BASE + event % 1000
            target = canalave.FLOORS[obj[15] // 10] if zone == canalave.GYM else zone
            key = target, tid, *obj[12:14]
            if key not in staged:
                raise ValueError(f"Missing Sinnoh trainer {key}")
            actor, body = staged[key]
            teams[target, tid] += 1
            move, kind, _, talk, _, radius, _, sight = struct.unpack_from(
                "<8H", actor, 4
            )
            hours = trainer_hours(obj[4]) or (0, 0)
            if (radius & 63, (radius >> 6) & 31, radius >> 11) != (obj[7], *hours):
                raise ValueError(f"Wrong sight or hours for {key}")
            if obj[3] == 2 and (move, kind) != (obj[2], 2):
                raise ValueError(f"Missing trainer disguise for {key}")
            for script in (talk, sight):
                start = entry_offset(body, script - 1)
                stop = (
                    entry_offset(body, script)
                    if script < len(script_entries(body))
                    else len(body)
                )
                ops = body[start:stop]
                verify_trainer_result(
                    ops, struct.pack("<4H", OP_TRAINER_BATTLE, tid, 0, 0), key
                )
                if script == sight and trainers[tid][2] == 0:
                    verify_trainer_result(
                        ops, struct.pack("<5H", 0x86, 0x8013, tid, 0x8011, 0), key
                    )
                if struct.pack("<2H", 0x95, tid) not in ops:
                    raise ValueError(f"Broken battle or defeat flag for {key}")
    for (zone, tid), count in teams.items():
        if count not in (1, 2) or trainers[tid][2] != count - 1:
            raise ValueError(f"Wrong trainer battle style for {zone}/{tid}")
    return sum(teams.values()), sum(n == 2 for n in teams.values())


def verify_ribbons(headers, entities, scripts):
    from tools.unwritten import sinnoh_ribbons as ribbons
    from tools.unwritten.story_scripts import OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION

    for zone, position, actions in (
        (ribbons.MARKET, (2, 9), (0x221, 0x21D)),
        (ribbons.JULIA, (3, 5), (0x221, 0x223, *([0x21F] * 7))),
        (ribbons.FOOTSTEP, (5, 6), (0x221, 0x222, 0x21E)),
        (ribbons.SPA, (12, 5), (0x221, 0x223, 0x21C)),
        (ribbons.CLUB, (15, 4), (0x221, 0x218, 0x219, 0x21A, 0x21B)),
        (league.HALL, None, (0x220,)),
    ):
        h = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + zone) * pak.ZONE_STRUCT.size
        )
        bank = scripts[h[4]]
        code = bank
        if position:
            table = parse_entity_table(entities[h[12]])
            (npc,) = [
                r for r in table["npcs"] if struct.unpack_from("<HH", r, 28) == position
            ]
            entry = struct.unpack_from("<H", npc, 10)[0]
            offsets = script_entries(bank) + [len(bank)]
            code = bank[offsets[entry - 1] : offsets[entry]]
        if zone == ribbons.CLUB:
            if (
                struct.pack("<3H", OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION, 0x217)
                not in bank
            ):
                raise ValueError("Missing Ribbon Syndicate admission check")
            if code.count(struct.pack("<3H", 0x40, 10, 10)) != 3:
                raise ValueError("Missing Ribbon Syndicate money window")
        pos = 0
        for action in actions:
            command = struct.pack(
                "<3H", OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION, action
            )
            pos = code.index(command, pos) + len(command)
    print(
        "Verified Ribbon Syndicate admission, three offers, spa and four ribbon sources."
    )


def verify_contest_reception(headers, entities, scripts):
    h = pak.ZONE_STRUCT.unpack_from(
        headers, (ZONE_BASE + hearthome.HALL) * pak.ZONE_STRUCT.size
    )
    table = parse_entity_table(entities[h[12]])
    bank = scripts[h[4]]
    offsets = script_entries(bank) + [len(bank)]
    for x in (5, 16, 27):
        (npc,) = [
            row for row in table["npcs"] if struct.unpack_from("<HH", row, 28) == (x, 4)
        ]
        (desk,) = [
            row for row in table["bgs"] if struct.unpack_from("<ii", row, 8) == (x, 5)
        ]
        entry = struct.unpack_from("<H", desk)[0]
        if (
            not 0 < entry < len(offsets)
            or entry != struct.unpack_from("<H", npc, 10)[0]
        ):
            raise ValueError(f"Incorrect Contest Hall reception script at {x}")


def verify_tower_desk(headers, entities, scripts):
    from tools.unwritten.story_scripts import (
        OP_WORK_CMP_CONST,
        OP_WORK_SET_CONST,
        UNWRITTEN_WORK_STORY_ACTION,
    )
    from tools.unwritten.sinnoh_trades import MEISTER_MET, TRADERS, TRADE_STATE

    uid, code = frontier_clerk(headers, entities, scripts, frontier.TOWER, (15, 5), 1)
    for mode in (0, 1):
        if (
            struct.pack("<7H", 0x1E6, 0x1E8, mode, 0x1E9, 20 + mode, 0, 0x8010)
            not in code
        ):
            raise ValueError("Tower must use the current party for Singles and Doubles")

    def action(value):
        return struct.pack("<3H", OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION, value)

    reserved = (1 << len(TRADERS)) - 1 | MEISTER_MET
    if frontier.PRINTS == TRADE_STATE and reserved & (frontier.SILVER | frontier.GOLD):
        raise ValueError("Frontier prints overlap local trades")
    pos = 0
    for command in (
        action(0x224),
        action(0x226),
        action(0x225),
        action(0x227),
        action(0x213),
        action(0x214),
        struct.pack("<4H", 0x1EB, 0, uid, 0x1EC),
        action(0x215),
        *(
            struct.pack("<3H", OP_WORK_CMP_CONST, UNWRITTEN_WORK_STORY_ACTION, n)
            for n in (21, 49, 50)
        ),
        action(0x216),
        struct.pack("<3H", 0x13, frontier.PRINTS, frontier.SILVER),
        struct.pack("<3H", 0x13, frontier.PRINTS, frontier.GOLD),
        struct.pack("<H", 0x1E7),
    ):
        pos = code.index(command, pos) + len(command)


def verify_frontier_rest(code, facility):
    from tools.unwritten.story_scripts import (
        CMP_EQ,
        CMP_NE,
        OP_JUMP_IF,
        OP_WORK_CMP_CONST,
        OP_WORK_SET_CONST,
        UNWRITTEN_WORK_STORY_ACTION as action,
    )

    def command(n):
        return struct.pack("<3H", OP_WORK_SET_CONST, action, n)

    probe, capture, resume, cancel, rollback, retire = map(command, range(0x2D2, 0x2D8))
    own = struct.pack("<3H", OP_WORK_CMP_CONST, action, facility)
    write = struct.pack("<2H", 0x137, 0x801A)
    checked = write + struct.pack(
        "<4HB", OP_WORK_CMP_CONST, 0x801A, 1, OP_JUMP_IF, CMP_EQ
    )
    if code.count(write) != 2:
        raise ValueError(f"Expected two Frontier save calls in facility {facility}")
    pos = 0
    for op in (probe, own, resume, checked, rollback, retire, capture, checked, cancel):
        offset = code.find(op, pos)
        if offset < 0:
            raise ValueError(
                f"Incorrect Frontier save flow in facility {facility} at {op.hex()}"
            )
        pos = offset + len(op)

    # Resume and declining a break must both reach the same next-round preparation.
    target = {1: 0x214, 2: 0x23B, 3: 0x28E, 4: 0x306, 5: 0x392}[facility]
    resume_jump = code.index(checked) + len(checked)
    decline_jump = code.index(capture) - 4
    if code[decline_jump - 3 : decline_jump] != struct.pack("<HB", OP_JUMP_IF, CMP_NE):
        raise ValueError(f"Missing Frontier break choice in facility {facility}")
    for jump in (resume_jump, decline_jump):
        dest = jump + 4 + struct.unpack_from("<i", code, jump)[0]
        if dest < 0 or not code.startswith(command(target), dest):
            raise ValueError(
                f"Wrong Frontier resume destination in facility {facility}"
            )


def frontier_clerk(headers, entities, scripts, room, tile, facility):
    h = pak.ZONE_STRUCT.unpack_from(headers, (ZONE_BASE + room) * pak.ZONE_STRUCT.size)
    table = parse_entity_table(entities[h[12]])
    (npc,) = [
        row for row in table["npcs"] if struct.unpack_from("<HH", row, 28) == tile
    ]
    uid = struct.unpack_from("<H", npc)[0]
    entry = struct.unpack_from("<H", npc, 10)[0]
    bank = scripts[h[4]]
    offsets = script_entries(bank) + [len(bank)]
    if not 1 <= entry < len(offsets):
        raise ValueError(f"Missing Frontier clerk script in {room}")
    code = bank[offsets[entry - 1] : offsets[entry]]
    verify_frontier_rest(code, facility)
    return uid, code


def verify_castle_arcade(headers, entities, scripts):
    from tools.unwritten import sinnoh_castle as castle, sinnoh_arcade as arcade
    from tools.unwritten.story_scripts import OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION

    def action(n):
        return struct.pack("<3H", OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION, n)

    uid, code = frontier_clerk(headers, entities, scripts, castle.CASTLE, (5, 9), 4)
    if code.count(struct.pack("<7H", 0x1E6, 0x1E8, 0, 0x1E9, 20, 0, 0x8010)) != 2:
        raise ValueError("Castle must select three entrants in both formats")
    for n in (*range(0x300, 0x31A), *range(0x31C, 0x380)):
        if action(n) not in code:
            raise ValueError(f"Missing Castle service {n:#x}")
    pos = 0
    for command in (
        action(0x306),
        action(0x307),
        struct.pack("<4H", 0x1EB, 0, uid, 0x1EC),
        action(0x30B),
        action(0x308),
        struct.pack("<3H", 0x13, frontier.PRINTS, castle.SILVER),
        struct.pack("<3H", 0x13, frontier.PRINTS, castle.GOLD),
        struct.pack("<H", 0x1E7),
    ):
        pos = code.index(command, pos) + len(command)
    uid, code = frontier_clerk(headers, entities, scripts, arcade.ARCADE, (14, 5), 5)
    for n in range(0x380, 0x393):
        if action(n) not in code:
            raise ValueError(f"Missing Arcade action {n:#x}")
    pos = 0
    for command in (
        struct.pack("<H", 0x1E6),
        action(0x38E),
        action(0x38F),
        struct.pack("<4H", 0x1EB, 0, uid, 0x1EC),
        action(0x390),
        struct.pack("<H", 0x1E7),
    ):
        pos = code.index(command, pos) + len(command)
    print(
        "Verified Castle services, 59 rental choices, both prints and Arcade board-to-battle commands."
    )


def verify_hall_desk(headers, entities, scripts):
    from tools.unwritten import sinnoh_hall as hall
    from tools.unwritten.story_scripts import OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION

    uid, code = frontier_clerk(headers, entities, scripts, hall.HALL, (6, 9), 3)

    def action(n):
        return struct.pack("<3H", OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION, n)

    pos = 0
    for command in (
        struct.pack("<H", 0x1E6),
        action(0x280),
        action(0x281),
        struct.pack("<5H", 0x107, 0, 0x8010, 0x8011, 0),
        *(action(n) for n in range(0x282, 0x28A)),
        action(0x28E),
        action(0x28F),
        *(action(0x2B0 + i) for i in range(17)),
        struct.pack("<4H", 0x1EB, 0, uid, 0x1EC),
        action(0x28C),
        action(0x28D),
        struct.pack("<H", 0x1E7),
    ):
        pos = code.index(command, pos) + len(command)
    print("Verified both Hall formats, six party slots and all 17 type challenges.")


def verify_factory_desk(headers, entities, scripts):
    from tools.unwritten import sinnoh_factory as factory
    from tools.unwritten.story_scripts import OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION

    uid, code = frontier_clerk(headers, entities, scripts, factory.FACTORY, (21, 6), 2)

    def action(n):
        return struct.pack("<3H", OP_WORK_SET_CONST, UNWRITTEN_WORK_STORY_ACTION, n)

    for n in (
        *range(0x230, 0x24A),
        *range(0x250, 0x25C),
        *range(0x260, 0x265),
        *range(0x270, 0x279),
    ):
        if action(n) not in code:
            raise ValueError(f"Missing Factory action {n:#x}")
    if (factory.SILVER | factory.GOLD) & (frontier.SILVER | frontier.GOLD | 0x1F):
        raise ValueError("Factory prints overlap Tower or local trades")
    pos = 0
    for command in (
        struct.pack("<H", 0x1E6),
        action(0x234),
        struct.pack("<4H", 0x1EB, 0, uid, 0x1EC),
        action(0x235),
        struct.pack("<3H", 0x13, factory.PRINTS, factory.SILVER),
        struct.pack("<3H", 0x13, factory.PRINTS, factory.GOLD),
        action(0x270),
        action(0x278),
        action(0x236),
        struct.pack("<H", 0x1E7),
    ):
        pos = code.index(command, pos) + len(command)
    print(
        "Verified four Factory formats, six rentals, nine swap choices and both print flags."
    )


def verify_frontier_rosters(archive, narc):
    from tools.unwritten.base_lib import (
        _decrypt_gen5_entry_codes,
        encode_gen5_dialogue_codes,
    )
    from tools.unwritten.sinnoh_trainers import (
        CLASSES,
        FRONTIER_SLOTS,
        trainer_name,
        message_words,
    )

    system = narc("a/0/0/2")
    trainers = narc(frontier.TRAINERS)[frontier.TRAINER_BASE + 1 :]
    sets = narc(frontier.SETS)[frontier.SET_BASE :]
    source = NARC(archive.read("frontier/pl_btdpm.narc")).files
    pools = NARC(archive.read("frontier/pl_btdtr.narc")).files
    if (
        sets[:950] != source[1:]
        or sets[950] != archive.read("frontier/ranges.bin")
        or sets[951] != archive.read("frontier/factory.bin")
        or sets[952] != archive.read("frontier/hall.bin")
        or sets[953:1430] != NARC(archive.read("frontier/hall.narc")).files[1:]
        or sets[1430:1432]
        != [archive.read("frontier/castle.bin"), archive.read("frontier/arcade.bin")]
        or sets[1432:]
        != [archive.read(f"frontier/{name}.bin") for name, _ in frontier.ARTWORK]
        or len(trainers) != 315
    ):
        raise ValueError("Frontier sets or Tower room tables do not match Reforged")
    for i, (row, original) in enumerate(zip(trainers, pools, strict=True)):
        cls, n = struct.unpack_from("<HH", original)
        dst, count, *ids = struct.unpack(f"<{len(row) // 2}H", row)
        if (
            dst != (FRONTIER_SLOTS[cls][0] if cls in FRONTIER_SLOTS else CLASSES[cls])
            or count != n
            or [k - frontier.SET_BASE + 1 for k in ids]
            != list(struct.unpack_from(f"<{n}H", original, 4))
        ):
            raise ValueError(f"Incorrect Frontier pool or class for trainer {i}")
        if i < 300 and len({sets[k - frontier.SET_BASE][:2] for k in ids}) < 4:
            raise ValueError(f"Cannot assemble a doubles team for trainer {i}")
    for src, dst, mult in ((21, 15, 1), (614, 376, 3)):
        bank = archive.read(f"messages/{src}.bin")
        base = frontier.TRAINER_BASE * mult
        if struct.unpack_from("<H", system[dst], 2)[0] != base + 315 * mult:
            raise ValueError("Missing Frontier dialogue or names")
        for i in range(315 * mult):
            line = _decrypt_gen5_entry_codes(system[dst], 16, base + i)
            if line != encode_gen5_dialogue_codes(trainer_name(message_words(bank, i))):
                raise ValueError(f"Frontier text mismatch {src}/{i}")


def verify_field_portraits(archive, narc):
    from tools.unwritten.base_lib import decode_gen5_text
    from tools.unwritten.sinnoh_trainers import (
        BLOCK,
        FIELD_SLOTS,
        FRONTIER_SLOTS,
        UNWRITTEN_SINNOH_TRAINER_BASE,
        dialogue,
        message_words,
        portrait_files,
    )

    system = narc("a/0/0/2")
    if decode_gen5_text(system[23])[4:] != ["Dawn used a Poké Ball!"]:
        raise ValueError("Route 202 must use Dawn for both active trainers")
    fronts = narc("a/0/7/1")
    for src, dst in ((619, 383), (620, 485)):
        names = archive.read(f"messages/{src}.bin")
        titles = decode_gen5_text(bytes(system[dst]))
        for source, (cls, _) in (FIELD_SLOTS | FRONTIER_SLOTS).items():
            if titles[cls] != dialogue(message_words(names, source)):
                raise ValueError(
                    f"Wrong title for Reforged class {source} in bank {dst}"
                )
    for source, (_, slot) in (FIELD_SLOTS | FRONTIER_SLOTS).items():
        expected = portrait_files(
            fronts[160:168], archive.read(f"trainers/front-{source}.bin")
        )
        if fronts[8 * slot : 8 * slot + 8] != expected:
            raise ValueError(f"Wrong battle portrait for Reforged class {source}")

    original = NARC(archive.read("trainers/trdata.narc")).files
    staged = narc("a/0/9/1")
    counts = Counter()
    for i, row in enumerate(staged[UNWRITTEN_SINNOH_TRAINER_BASE:], 1):
        if row == staged[0]:
            continue
        source = original[BLOCK + i][1]
        if source in FIELD_SLOTS:
            if row[1] != FIELD_SLOTS[source][0]:
                raise ValueError(f"Wrong class for Reforged trainer {i}")
            counts[source] += 1
    if counts.keys() != FIELD_SLOTS.keys():
        raise ValueError("Missing Reforged field trainer class")
    return sum(counts.values())


def verify_partner_backs(archive, narc):
    from tools.port.banner3d.bnr import unlz11
    from tools.unwritten.sinnoh_backs import BASE, PARTNERS
    from tools.unwritten.sinnoh_trainers import scan_portrait

    backs = narc("a/0/7/2")
    for slot, partner in enumerate(PARTNERS):
        start = (BASE + slot) * 8
        files = backs[start : start + 8]
        source = archive.read(f"trainers/back-{slot}.bin")
        if len(files) != 8 or files[7][40:] != source[-32:]:
            raise ValueError(
                f"Missing back sprite or wrong palette for class {partner}"
            )
        pixels = unlz11(files[1])[48:16432]
        if len(files[6]) != 12 + 5 * 48 or len(pixels) != 16384:
            raise ValueError(
                f"Invalid partner animation dimensions for class {partner}"
            )
        for pose in range(5):
            frame = bytearray(16384)
            for half in range(2):
                x, y, w, h, u, v = struct.unpack_from(
                    "<6i", files[6], 12 + pose * 48 + half * 24
                )
                left, top = 20 + (x >> 9), 40 - (y >> 8)
                width, height, col, row = w >> 13, h >> 12, u >> 13, v >> 12
                if not (
                    0 <= left < left + width <= 40
                    and 0 <= top < top + height <= 80
                    and 0 <= col < col + width <= 128
                    and 0 <= row < row + height <= 128
                ):
                    raise ValueError(
                        f"Partner {partner} pose {pose} exceeds its texture"
                    )
                for j in range(height):
                    dst, src = (top + j) * 128 + left, (row + j) * 128 + col
                    frame[dst : dst + width] = pixels[src : src + width]
            if frame != scan_portrait(source[pose * 3200 : (pose + 1) * 3200]):
                raise ValueError(f"Partner {partner} pose {pose} differs from Reforged")
    return len(PARTNERS) * 5


def verify_carryovers(headers, scripts):
    from tools.unwritten.sinnoh_items import machine

    equipment = {431, 433, 435, 442, 443, 445, 446, 447, 450, 465, 471}
    give = re.compile(rb"\xb5\x00(..)\x01\x00\x10\x80", re.DOTALL)
    checked = 0
    for zone in range(ZONE_BASE, len(headers) // pak.ZONE_STRUCT.size):
        header = pak.ZONE_STRUCT.unpack_from(headers, zone * pak.ZONE_STRUCT.size)
        body = scripts[header[4]]
        offsets = sorted(set(script_entries(body)))
        for start, end in zip(offsets, offsets[1:] + [len(body)]):
            for grant in give.finditer(body, start, end):
                item = int.from_bytes(grant[1], "little")
                if not machine(item) and item not in equipment:
                    continue
                check = body.rfind(
                    struct.pack("<4H", 0xB8, item, 1, 0x8010), start, grant.start()
                )
                if check < 0 or not give.search(body, check, grant.start()):
                    raise ValueError(
                        f"No alternate reward for item {item} on Sinnoh map {zone - ZONE_BASE}"
                    )
                checked += 1
    return checked


def verify_actor_messages(headers, scripts, texts):
    from tools.unwritten.base_lib import decode_gen5_text
    from tools.unwritten.story_scripts import MSGFILE_SCRIPT, OP_ACTOR_MSG

    marker = struct.pack("<HH", OP_ACTOR_MSG, MSGFILE_SCRIPT)
    checked = 0
    for zone in range(ZONE_BASE, len(headers) // pak.ZONE_STRUCT.size):
        header = pak.ZONE_STRUCT.unpack_from(headers, zone * pak.ZONE_STRUCT.size)
        lines = decode_gen5_text(bytes(texts[header[6]]))
        if any(
            word in line
            for line in lines
            for word in ("Pokétch", "Explorer Kit", "Underground")
        ):
            raise ValueError(f"Retired Sinnoh feature in map {zone - ZONE_BASE}")
        if any("Lucas" in line for line in lines):
            raise ValueError(f"Sinnoh map {zone - ZONE_BASE} still references Lucas")
        body = scripts[header[4]]
        pos = body.find(marker)
        while 0 <= pos <= len(body) - 12:
            msg, uid, placement, frame = struct.unpack_from("<4H", body, pos + 4)
            if uid <= 255 and not placement and not frame:
                if msg >= len(lines) or not lines[msg].strip():
                    raise ValueError(
                        f"Missing actor message {msg} on Sinnoh map {zone - ZONE_BASE}"
                    )
                checked += 1
            pos = body.find(marker, pos + 1)
    return checked


def verify_actors(headers, entities, scripts, graphics):
    # Script entries can begin on either byte boundary. Match the entire
    # ActorNew signature against the imported sprite bank before checking UIDs.
    create = struct.Struct("<7H")
    marker = struct.pack("<H", OP_ACTOR_NEW)
    spawns = 0
    for zone in range(ZONE_BASE, len(headers) // pak.ZONE_STRUCT.size):
        header = pak.ZONE_STRUCT.unpack_from(headers, zone * pak.ZONE_STRUCT.size)
        table = parse_entity_table(entities[header[12]])
        uids = {struct.unpack_from("<H", row)[0] for row in table["npcs"]}
        for row in table["npcs"]:
            uid, sprite = struct.unpack_from("<HH", row)
            if sprite == ACTOR_BASE:
                raise ValueError(
                    f"Lucas is still present on Sinnoh map {zone - ZONE_BASE}"
                )
            if (
                ACTOR_BASE <= sprite < ACTOR_BASE + ACTOR_COUNT
                and sprite not in graphics
            ):
                raise ValueError(
                    f"Missing sprite {sprite - ACTOR_BASE} for actor {uid} in Sinnoh map {zone - ZONE_BASE}"
                )
        if len(uids) != len(table["npcs"]):
            raise ValueError(f"Duplicate field actor in Sinnoh map {zone - ZONE_BASE}")
        body = scripts[header[4]]
        pos = body.find(marker)
        while 0 <= pos <= len(body) - create.size:
            _, _, _, direction, uid, sprite, _ = create.unpack_from(body, pos)
            if direction <= 3 and sprite in graphics:
                if sprite == ACTOR_BASE:
                    raise ValueError(
                        f"Lucas still spawns on Sinnoh map {zone - ZONE_BASE}"
                    )
                if uid in uids:
                    raise ValueError(
                        f"Scene actor {uid} replaces a field actor in Sinnoh map {zone - ZONE_BASE}"
                    )
                spawns += 1
            pos = body.find(marker, pos + 1)
    return spawns


def verify_package(folder, romfs):
    archive_path = folder / "maps.zip"
    name = "griseous-platinum"
    repo = resolve_upstream_dir(name)
    pin = json.loads((ROOT / "upstream.lock").read_text())["sources"][name]["commit"]

    def read(key):
        return json.loads(
            subprocess.check_output(
                ["git", "-C", repo, "show", f"{pin}:data/platinum/{key}.json"]
            )
        )

    world = read("sinnoh_world")
    zones = {
        v["name"].removeprefix("MAP_"): int(k)
        for k, v in (world["zones"] | world["rooms"]["zones"]).items()
    }
    with ZipFile(archive_path) as archive:
        data = json.loads(archive.read("manifest.json"))
    manifest = json.loads((folder / "unwritten_pak_manifest.json").read_text())
    stats = manifest["narc_stats"]["sinnoh"]
    if (
        data["schema"] != SCHEMA
        or data["source_sha256"] != SOURCE_SHA256
        or data.get("upstream_commit") != UPSTREAM["commit"]
        or stats.get("upstream_commit") != UPSTREAM["commit"]
        or stats["source"] != SOURCE_SHA256
        or stats["zone_base"] != ZONE_BASE
    ):
        raise ValueError("Reimport and stage the pinned Reforged field before auditing")

    def narc(path):
        return NARC(
            file_from_pak(
                romfs / "black2-nitrofs-1.pak", romfs / "manifest.json", path
            )[1]
        ).files

    with ZipFile(archive_path) as archive:
        graphics = narc("a/2/0/2")
        if len(graphics) != 58:
            raise ValueError("Unexpected selector archive size")
        if any(
            graphics[48 + i] != archive.read(f"selector/{i}.bin") for i in range(10)
        ):
            raise ValueError("Unexpected Reforged briefcase graphics")
        verify_areas(archive, narc, narc("a/0/1/2")[0])
        cells, dungeons = verify_town_map(archive, narc, narc("a/0/1/2")[0])
        print(
            f"Verified {cells} Sinnoh surface cells and {dungeons} dungeon entrances on the Town Map."
        )
        scenes = sinnoh_backgrounds.verify(archive, narc, stats["entities"])
        verify_frontier_rosters(archive, narc)
        print(
            "Verified 315 Frontier trainers, 950 sets, 945 lines and all Tower room ranges."
        )
        trainers = verify_field_portraits(archive, narc)
        poses = verify_partner_backs(archive, narc)
        verify_trade_offers(archive, narc)
        print("Verified all four Reforged local trade offers and names.")
    print(f"Verified {poses} Reforged partner poses and their palettes.")
    print(f"Verified Reforged class titles and portraits for {trainers} trainers.")
    print(f"Verified Reforged battle resources. {scenes} scenes assigned.")
    headers = narc("a/0/1/2")[0]
    entities = narc("a/1/2/6")
    scripts = narc("a/0/5/6")
    first = pak.ZONE_STRUCT.unpack_from(headers, ZONE_BASE * pak.ZONE_STRUCT.size)[4]
    # The last bank before the map scripts belongs to Sinnoh's shared field commands.
    from tools.unwritten.sinnoh_marsh import SESSION, IDLE
    from tools.unwritten.story_scripts import OP_WORK_SET_CONST

    for index, script in enumerate(scripts[:first]):
        if index == first - 1:
            script = script.replace(
                struct.pack("<3H", OP_WORK_SET_CONST, SESSION, IDLE), bytes(6), 1
            )
        if re.search(rb"[\x10-\x13\x19\x1a\x26-\x2a]\0[\x8b-\xbe]\x50", script):
            raise ValueError(f"Script {index} overlaps Sinnoh progress works")
        if re.search(rb"[\x10-\x13\x19\x1a\x26-\x2a]\0[\x5a-\x5f]\x51", script):
            raise ValueError(f"Script {index} overlaps Villa progress works")
    items = narc("a/0/2/4")
    from tools.unwritten.sinnoh_galactic import CYCLING_PASS
    from tools.unwritten.base_lib import decode_gen5_text

    if decode_gen5_text(narc("a/0/0/2")[64])[CYCLING_PASS] != "Cycling Road Pass":
        raise ValueError("Missing Cycling Road Pass name")
    for item in (445, 446, 447, hearthome.POFFIN_CASE, CYCLING_PASS):
        flags = struct.unpack_from("<H", items[item], 8)[0]
        if not flags & 0x20 or (flags >> 7) & 15 != 4:
            raise ValueError(f"Unprotected Sinnoh key item {item}")
        if items[item][12] == 0 and items[item][16] == 1:
            raise ValueError(
                f"Bag would treat Sinnoh key item {item} as an evolution item"
            )
    gifts, rides = verify_interactions(data, headers, entities, scripts)
    print(f"Verified {gifts} gift scripts and {rides} elevator routes.")
    verify_contest_reception(headers, entities, scripts)
    verify_tower_desk(headers, entities, scripts)
    verify_factory_desk(headers, entities, scripts)
    verify_hall_desk(headers, entities, scripts)
    verify_castle_arcade(headers, entities, scripts)
    print("Verified suspend, resume and save failure paths at all five Frontier desks.")
    print("Verified Tower selection, records, milestone branches and both print flags.")
    verify_ribbons(headers, entities, scripts)
    actors, pairs = verify_trainers(data, headers, entities, scripts, narc("a/0/9/1"))
    print(f"Verified {actors} Sinnoh trainer actors including {pairs} doubles teams.")
    rooms = verify_leader_results(headers, scripts)
    print(f"Verified blackout branches in {rooms} Gym leader room states.")
    with ZipFile(archive_path) as archive:
        verify_league(archive, headers, entities, scripts, narc("a/0/9/2"), manifest["unwritten_base_rom"])
    print("Verified all five League lifts and ten first and repeat challenge parties.")
    verify_fight_area(headers, entities, scripts)
    print("Verified the Fight Area invitation and all three partner teams.")
    verify_battleground(data, headers, entities, scripts, narc("a/0/9/2"))
    print("Verified 13 Battleground rematches and six Survival Area teams.")
    print(
        f"Verified {verify_carryovers(headers, scripts)} Sinnoh carryover reward branches."
    )
    messages = verify_actor_messages(headers, scripts, narc("a/0/0/3"))
    print(f"Verified {messages} Sinnoh actor message references.")
    spawns = verify_actors(
        headers, entities, scripts, {ACTOR_BASE + int(i) for i in data["actors"]}
    )
    print(f"Verified {spawns} scene actor IDs against field actors.")
    matrices, lands = narc("a/0/0/9"), narc("a/0/0/8")
    signs = verify_signs(
        data, headers, entities, scripts, matrices, lands, narc("a/0/0/3")
    )
    print(f"Verified {signs} signs, models, collision and text.")
    plaques = verify_gym_plaques(data, headers, entities, scripts, matrices, lands)
    print(f"Verified {plaques} Gym plaque placements and progress checks.")
    verify_seabreak(headers, matrices, lands, narc("a/0/1/0")[0])
    print("Verified closed shoreline and opened Seabreak Path.")
    with ZipFile(archive_path) as archive:
        verify_villa(archive, data, headers, entities, scripts, matrices, lands)
        print(
            "Verified 23 Villa placements, 19 purchase prices and five visitor triggers."
        )
        from tools.unwritten.sinnoh_gym_flow import verify_gym_paths

        states = verify_gym_paths(
            archive, data, headers, entities, scripts, matrices, lands
        )
        print(
            f"Verified Oreburgh, Eterna and Hearthome routes and {states} reachable Pastoria, Canalave and Sunyshore puzzle states."
        )
        verify_boxing(archive, data, headers, matrices, lands)
        print("Verified Veilstone rails, five punching bags and six tire barriers.")
        verify_shops(archive, data, headers, entities, scripts, narc)
        print("Verified 44 Gen 5 shop counters and 46 priced inventories.")
        verify_outbreaks(archive, data, headers, entities, scripts, matrices, lands)
        print("Verified Dawn's house floor and 22 outbreak reports.")
        verify_field_bindings(archive, data, stats, headers, matrices, lands)
        checked = verify_encounter_tiles(
            archive, data["zones"], headers, matrices, lands
        )
        print(f"Verified encounter terrain on {checked} walkable Sinnoh tiles.")
        verify_defog(archive, narc, headers, scripts, romfs)
        print("Verified HM08, Defog compatibility and the Relic Badge check.")
        verify_weather(archive, data, headers, narc)
        print("Verified Sinnoh field weather and five 366-day calendars.")
        plots = verify_berries(data, headers, entities, scripts)
        print(f"Verified {plots} berry trees, yields and growing conditions.")
        balls = verify_field_items(archive, data, headers, entities, scripts)
        print(f"Verified {balls} field item placements and rewards.")
        areas = file_from_pak(
            folder / "black2-nitrofs-1.pak", folder / "manifest.json", "a/0/1/3"
        )[1]
        books = verify_books(
            data, headers, entities, scripts, matrices, lands, areas, narc("a/2/2/6")
        )
        print(f"Verified {books} stationary books and their reading scripts.")
        trees = verify_honey(
            archive,
            data,
            headers,
            entities,
            scripts,
            matrices,
            lands,
            areas,
            narc("a/2/2/5"),
        )
        print(f"Verified {trees} Honey Trees and all three encounter pools.")
        placements, rewards = verify_hidden_items(
            archive, data, headers, entities, scripts
        )
        print(
            f"Verified {placements} hidden item placements with {rewards} saved flags."
        )
        if narc("a/2/7/3")[20:] != list(grotto.rewards(archive.read("grotto.bin"))):
            raise ValueError("Staged grotto rewards differ from Reforged")
    doors = verify_grottoes(data, headers, entities, scripts, matrices, lands)
    print(
        f"Verified {doors} Hidden Grotto round trips and {grotto.COUNT} reward tables."
    )
    verify_field_menu(headers, scripts)
    flights = verify_flights(data, headers, narc, matrices, lands)
    print(f"Verified {flights} Fly landings and Reforged field travel permissions.")
    centers = verify_centers(data, headers, entities, scripts, matrices, lands)
    print(f"Verified {centers} Sinnoh nurses and PC gates including the League lobby.")
    world = read("distortion_world_story")
    overlay_objects = {
        floor["map"]: floor["objects"] for floor in world["floors"].values()
    }
    count = verify_world_effects(
        world, data, headers, matrices, lands, narc("a/0/1/0")[0]
    )
    print(f"Verified {count} Distortion World scene models and Giratina exit states.")
    with ZipFile(archive_path) as archive:
        verify_amity(archive, data, headers, entities, scripts, matrices, lands)
        panels = verify_ironworks(
            archive, data, headers, entities, scripts, matrices, lands
        )
    print(f"Verified {panels} Ironworks spinners and access to all trainers and items.")
    verify_waterfall(headers, entities, scripts, matrices, lands)
    print("Verified both waterfall transfers and the Surf route to shore.")
    rides = verify_island_rides(world, headers, entities, scripts)
    print(f"Verified {rides} B2F platform directions.")
    rows = []
    for chapter, flow in read("story_flow").items():
        if chapter.startswith("_"):
            continue
        for number, beat in enumerate(flow["beats"], 1):
            zone = zones[beat["zone"]] if "zone" in beat else None
            match, script = "chapter transition", None
            if zone is not None:
                target = zone
                if zone == canalave.GYM and "talk" in beat:
                    objects = data["events"][data["zones"][zone]["events"]]["objects"]
                    obj = next(o for o in objects if o[0] == beat["talk"])
                    target = canalave.FLOORS[obj[15] // 10]
                header = pak.ZONE_STRUCT.unpack_from(
                    headers, (ZONE_BASE + target) * pak.ZONE_STRUCT.size
                )
                table = parse_entity_table(entities[header[12]])
                source = data["events"][data["zones"][zone]["events"]]
                match, script = locate(
                    beat, zone, zones, source, table, overlay_objects.get(zone, ())
                )
                if script is not None:
                    if not script:
                        raise ValueError(f"Empty script at {chapter}.{number}")
                    entry_offset(scripts[header[4]], script - 1)
            rows.append(
                dict(
                    chapter=chapter,
                    number=number,
                    zone=zone,
                    event=beat["what"],
                    match=match,
                    script=script,
                )
            )
    out = folder / "story-checkpoints.json"
    out.write_text(json.dumps(dict(upstream=pin, checkpoints=rows), indent=2) + "\n")
    counts = Counter(r["match"] for r in rows)
    print(out, len(rows), counts)
    if counts["missing warp"] or counts["missing scene"]:
        raise SystemExit("Missing static warp or mapped scene in the Sinnoh package")
    return pin


if __name__ == "__main__":
    verify_package(ROOT / "build/unwritten", ROOT / "build/cia-variants/unwritten/romfs")
