"""Relocate the Reforged field, animation and ground resources into Unwritten."""

import json
import struct

from tools.unwritten import build_unwritten_pak as pak
from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_ZONE_COUNT

GRAPHICS = "a/0/1/1"
TABLES = "a/1/5/1"
# Reforged v0.8.2, overlay 122. The extra return rooms reuse their source gym.
ROOMS = {
    47: 152,
    67: 153,
    133: 157,
    122: 56,
    89: 155,
    90: 156,
    91: 154,
    35: 57,
    167: 58,
    154: 59,
    155: 59,
    156: 60,
    29: 27,
    201: 28,
    72: 29,
    73: 30,
    74: 30,
    75: 31,
    295: 35,
    296: 32,
    297: 37,
    298: 35,
    299: 37,
    300: 34,
    301: 33,
    302: 36,
    303: 38,
    110: 39,
    357: 40,
    358: 40,
    359: 40,
    360: 40,
    361: 40,
    492: 41,
    368: 42,
    337: 43,
    449: 80,
    205: 44,
    305: 45,
    306: 46,
    307: 46,
    308: 47,
    310: 48,
    494: 49,
    396: 50,
    175: 61,
    177: 62,
    179: 63,
    181: 64,
    183: 65,
    185: 66,
    454: 67,
    330: 68,
    466: 69,
    332: 70,
    333: 70,
    612: 56,
    613: 56,
    614: 57,
    615: 57,
    616: 57,
}

# The map label alone can't distinguish the forest entrance, island woods,
# lakes, or the two halves of a route. Keys here are the daytime scene IDs.
LAND = {
    71: (
        251,
        253,
        267,
        314,
        315,
        336,
        341,
        354,
        356,
        362,
        363,
        366,
        367,
        371,
        373,
        380,
        382,
        395,
        399,
    ),
    74: (
        200,
        202,
        204,
        311,
        312,
        334,
        342,
        343,
        344,
        345,
        346,
        347,
        349,
        350,
        353,
        388,
        392,
    ),
    77: (288, 365),
    81: (317, 318, 340, 383, 385),
    84: (203, 261, 321),
    99: (403, 406, 450, 457, 469, 471),
    111: (256, 274),
    114: (210, 211),
    117: (400, 407),
    123: (132,),
    126: (3, 33),
    129: (120, 442),
    135: (188,),
    141: (287,),
    144: (262,),
    147: tuple(range(504, 510)),
}
WATER = {
    87: (267, 315, 336, 354, 356, 363, 367, 371, 380, 442),
    90: (65, 200, 204, 311, 312, 334, 344, 345, 347, 349, 350, 411),
    93: (317, 318, 340),
    102: (150, 251, 288, 391, 467, 468, 469, 471, 472),
    105: (33, 120, 165, 172, 188, 260, 320, 373, 388, 392, 395, 399, 407, 450, 457),
    138: (400, 403, 406),
}


# Overlay 122 translates the five-bit Platinum battle type independently of
# the map kind. The last byte supplies the terrain for unmarked floor tiles.
SCENE_STRIDE = 12
BASE_SCENE = (1, 8, 2, 6, 7, 1, 9, 14, 9, 5, 5, 5, 22, 23, 24, 25, 26, 21)
BASE_GROUND = (1, 6, 4, 5, 1, 7)


def terrain_scenes(index, battle_type):
    base = BASE_SCENE[battle_type]
    ground = BASE_GROUND[battle_type] if battle_type < len(BASE_GROUND) else 4
    if index in ROOMS:
        base = ROOMS[index]
    elif base == 5 and index != 510:
        base = 150 if 263 <= index <= 265 else 151 if index in (198, 199) else 80
    if base in (80, 150, 151):
        ground = 10
    if index in (391, 406):
        ground = 8
    land = next((r for r, zones in LAND.items() if index in zones), base)
    water = next((r for r, zones in WATER.items() if index in zones), None)
    if land in (77, 144, 147) and index != 288:
        base = land
    elif land in (123, 126, 129, 135):
        water = water or base
        base = land
    elif battle_type == 4 and index in (314, 347, 353, 354, 363, 366, 380):
        base = 77
    elif index in (400, 403, 469):
        base = 132
    rows = bytearray([base] * 11)
    rows[0] = land
    if index not in (353, 366):
        rows[2] = land
    if base not in (7, 77, 132) or index == 288:
        rows[1] = land
    if base != 77 or index == 288:
        rows[5] = land
    if land == 71 and index != 366:
        rows[8] = land
        if base != 77:
            rows[9] = land
    if land in (81, 114):
        rows[7] = land
    if land == 111:
        rows[6] = rows[8] = land
    if water is not None:
        rows[6] = water
    if (water in (102, 105) and index not in (33, 120, 188)) or index == 336:
        rows[8] = 108
    if index == 406:
        rows[8] = 120
    rows.append(ground)
    return rows


def scene_directory(data):
    out = bytearray()
    for i, zone in enumerate(data["zones"]):
        out.extend(terrain_scenes(zone.get("battle_room", i), zone["battle_type"]))
    return out


def install(rom, archive, data):
    from ndspy.narc import NARC

    graphics = pak.load_narc(rom, GRAPHICS)
    tables = pak.load_narc(rom, TABLES)
    source = NARC(archive.read(f"battle/{GRAPHICS}.narc")).files
    rows, fields, grounds = NARC(archive.read(f"battle/{TABLES}.narc")).files
    if (len(source), len(rows), len(fields), len(grounds)) != (
        1463,
        163 * 44,
        188 * 64,
        77 * 66 + 2,
    ):
        raise ValueError("Unexpected Reforged battle resource layout")
    if (
        len(tables) not in (3, 5)
        or len(tables[1]) % 64
        or len(tables[2]) % 66 not in (0, 2)
    ):
        raise ValueError("Unexpected Unwritten battle resource layout")
    ground_base = len(tables[2]) // 66
    if ground_base + 77 > 256:
        raise ValueError("Battle background IDs exceed one byte")
    reloc = {}

    def relocate(records, stride):
        out = bytearray(records)
        for start in range(0, len(out), stride):
            for at in range(start + stride - 64, start + stride, 2):
                old = struct.unpack_from("<H", out, at)[0]
                if old == 65535:
                    continue
                if old not in reloc:
                    if source[old][:4] not in (
                        b"BMD0",
                        b"BCA0",
                        b"BTA0",
                        b"BTP0",
                        b"BMA0",
                        b"BVA0",
                    ):
                        raise ValueError(f"Unknown battle resource {old}")
                    reloc[old] = len(graphics)
                    graphics.append(source[old])
                struct.pack_into("<H", out, at, reloc[old])
        return out

    # Even the BW2 fallback rooms have Reforged-specific animation references.
    tables[1] = tables[1] + relocate(fields, 64)
    # The native 36-record table is already word-aligned. Reforged adds
    # 77 records, so write the padding after the last complete record.
    stages = tables[2][: ground_base * 66] + relocate(grounds[:-2], 66)
    tables[2] = stages + bytes(-len(stages) % 4)
    custom = bytearray(rows)
    for start in range(0, len(rows), 44):
        for at in range(start + 22, start + 42):
            custom[at] += ground_base
    custom.extend(scene_directory(data))
    if len(data["zones"]) != UNWRITTEN_SINNOH_ZONE_COUNT:
        raise ValueError("Unexpected Reforged zone directory")
    tables.append(custom)
    pak.save_narc(rom, GRAPHICS, graphics)
    pak.save_narc(rom, TABLES, tables)
    return len(reloc)


def verify(archive, narc, zone_count):
    """Check the final package using the native renderer's index calculations."""
    from ndspy.narc import NARC

    source = NARC(archive.read(f"battle/{GRAPHICS}.narc")).files
    rows, fields, grounds = NARC(archive.read(f"battle/{TABLES}.narc")).files
    graphics = narc(GRAPHICS)
    tables = narc(TABLES)
    custom = tables[-1]
    directory = custom[len(rows) :]
    if (
        len(tables) not in (4, 6)
        or len(directory) != zone_count * SCENE_STRIDE
        or any(v >= 163 for v in directory)
        or any(v > 10 for v in directory[11::SCENE_STRIDE])
    ):
        raise ValueError("Invalid Reforged scene directory")
    # Compare with overlay 122 independently of the Python scene selector.
    rooms = archive.read("battle/rooms.bin")
    if len(rooms) != 56 * 6:
        raise ValueError("Invalid Reforged battle room table")
    for zone, scene, ground, _, _ in struct.iter_unpack("<H4B", rooms):
        # Reforged converts the Celestic ruins cave to scene 80 after lookup.
        if scene == 5 and zone == 449:
            scene = 80
        start = zone * SCENE_STRIDE
        if directory[start : start + SCENE_STRIDE] != bytes(
            [scene] * 11 + [ground]
        ) or ground != (10 if scene == 80 else 4):
            raise ValueError(f"Reforged battle room mismatch in zone {zone}")
    # The native stage appends return rooms and puzzle states after the ROM maps.
    from tools.unwritten.sinnoh import bind_return_rooms, canalave, mountain, pastoria, sun

    data = json.loads(archive.read("manifest.json"))
    bind_return_rooms(data)
    expected = scene_directory(data)
    for group in (
        tuple(pastoria.LEVELS),
        canalave.FLOORS,
        (mountain.WORLD + 2, mountain.HIGH_ISLANDS),
        *sun.ROOMS,
    ):
        source_map = group[0] * SCENE_STRIDE
        for zone in group[1:]:
            if zone * SCENE_STRIDE != len(expected):
                raise ValueError(f"Unexpected battle map variant {zone}")
            expected.extend(expected[source_map : source_map + SCENE_STRIDE])
    if directory != expected:
        raise ValueError(
            "Staged Reforged scene directory does not match the imported maps"
        )
    for row in range(163):
        offset = row * 44
        if (
            custom[offset : offset + 2] != rows[offset : offset + 2]
            or custom[offset + 42 : offset + 44] != rows[offset + 42 : offset + 44]
        ):
            raise ValueError(f"Reforged scene {row} metadata mismatch")
    for slot, original, stride in ((1, fields, 64), (2, grounds, 66)):
        target = tables[slot]
        base = len(target) // stride - len(original) // stride
        if base < 0 or len(target) % 4 or len(target) % stride not in (0, 2):
            raise ValueError(f"Invalid Reforged table {slot} record count")
        # Check every record, including rooms that have no playable encounter yet.
        for old in range(len(original) // stride):
            new = old + base
            if (
                stride == 66
                and original[old * stride : old * stride + 2]
                != target[new * stride : new * stride + 2]
            ):
                raise ValueError(f"Reforged ground {old} metadata mismatch")
            before = struct.unpack_from("<32H", original, (old + 1) * stride - 64)
            after = struct.unpack_from("<32H", target, (new + 1) * stride - 64)
            for a, b in zip(before, after, strict=True):
                if a == b == 65535:
                    continue
                if a >= len(source) or b >= len(graphics) or source[a] != graphics[b]:
                    raise ValueError(
                        f"Reforged table {slot} record {old} resource mismatch at {a} -> {b}"
                    )
        for row in range(163):
            start = row * 44 + 2 + 20 * (slot - 1)
            for at in range(start, start + 20):
                expected = rows[at] + (base if slot == 2 else 0)
                if custom[at] != expected:
                    raise ValueError(
                        f"Reforged scene {row} table {slot} index mismatch"
                    )
    return len({v for i, v in enumerate(directory) if i % SCENE_STRIDE != 11})
