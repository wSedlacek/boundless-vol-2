"""Stage Platinum Reforged field maps locally with source-relative IDs."""

from __future__ import annotations

import argparse
from functools import cache
import hashlib
import json
import struct
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo

from tools.unwritten.sinnoh_actors import stage_actors
from tools.unwritten import sinnoh_castle
from tools.unwritten import hgss_to_bw2_map as maps

ROOT = Path(__file__).resolve().parents[2]
UPSTREAM = json.loads((ROOT / "upstream.lock").read_text())["sources"][
    "platinum-reforged-anvil"
]
SOURCE_SHA256 = UPSTREAM["rom_sha256"]
OUTPUT = ROOT / "build/unwritten/maps.zip"
EMPTY = 0xFFFF
ZONE_COUNT = 593
SCHEMA = 102
SINJOH_EFFECTS = ((b"g_demo_gira_c", (32, 31, 33)), (b"g_demo_gira_e", (38, 37, 39)))
FRONTIER_PORTRAITS = (85, 97, 99, 100, 101, 102)
# Reforged classes without matching Unova battle art.
FIELD_PORTRAITS = (
    4,
    5,
    6,
    7,
    18,
    19,
    22,
    23,
    28,
    29,
    30,
    31,
    36,
    37,
    44,
    45,
    46,
    48,
    51,
    55,
    56,
    70,
    71,
    83,
    84,
)

# Overlay 9 effects use local tile x/z, model, height and depth offset.
# Place the exit quads in front of their pedestals for BW2's field camera.
# Giratina's portal uses the north pad above the interaction tile.
DW_SCENERY = {
    573: (34, 29, 148, 19, 13),
    579: (49, 44, 145, 168, -6),
    582: (15, 14, 148, 20, 0),
    583: (46, 44, 148, 19, 13),
}
DW_LANDINGS = {
    573: [
        (19, 44, 126),
        *((23, z, 124) for z in (24, 27, 30, 33)),
        (39, 33, 124),
        (39, 36, 124),
    ],
    574: [
        (40, 19, 126),
        (33, 10, 127),
        *((x, 12, 124) for x in (25, 28)),
        *((x, 22, 124) for x in (23, 26, 29, 32)),
        (32, 19, 124),
        (35, 19, 124),
    ],
    575: [
        (18, 45, 127),
        (50, 31, 128),
        *(
            (x, z, 129)
            for x, z in (
                (18, 38),
                (18, 23),
                (18, 8),
                (34, 8),
                (41, 8),
                (34, 31),
                (41, 52),
            )
        ),
        *(
            (x, z, 130)
            for x, z in (
                (18, 15),
                (34, 15),
                (50, 15),
                (50, 45),
                (50, 52),
                (26, 52),
                (34, 45),
                (11, 38),
                (34, 38),
            )
        ),
    ],
    576: [(27, 34, 124), (18, 10, 128), (32, 41, 133), (48, 49, 133), (49, 22, 132)],
    577: [(22, 28, 133), (38, 36, 133), (21, 43, 140)],
    579: [(21, 43, 140), (30, 33, 142), (39, 9, 132)],
    580: [(31, 29, 142), (29, 48, 143)],
    581: [(11, 54, 143)],
    582: [(15, z, 124) for z in (14, 17, 20)],
}


def platform_model(raw):
    # Overlay 9 renders the field effect at 1.25x. WB prop records have no scale.
    model = bytearray(maps.strip_bmd0_tex0(raw))
    block = struct.unpack_from("<I", model, 16)[0]
    if model[block : block + 4] != b"MDL0" or model[block + 9] != 1:
        raise ValueError("Unexpected Distortion World platform model")
    start = block + struct.unpack_from("<I", model, block + 28)[0]
    for offset in (28, 56):
        scale, inv = struct.unpack_from("<2i", model, start + offset)
        struct.pack_into(
            "<2i", model, start + offset, round(scale * 1.25), round(inv / 1.25)
        )
    return bytes(model)


def upper_platforms(terrain, permissions, mask):
    # Only B2F's raised islands are disjoint from the lower traversal layer.
    grid = bytearray(terrain)
    per = bytearray(permissions)
    if len(mask) != 2048:
        raise ValueError("Invalid Distortion World collision grid")
    for tile, (value,) in enumerate(struct.iter_unpack("<H", mask)):
        if value & 0x8000:
            continue
        x, z = tile % 32, tile // 32
        if not maps.decode_bw2_sec1_tile(terrain, x, z)["blocked"]:
            raise ValueError("Distortion World island overlaps lower floor")
        struct.pack_into("<H", per, 2 * tile, value)
        slope, height = maps.quantize_bw2_height_plane(x, z, 144)
        struct.pack_into(
            "<HHI",
            grid,
            4 + tile * 8,
            slope << 2,
            height,
            0x00810001 if value else 0x00800000,
        )
    return bytes(grid), bytes(per)


def read_zones(arm9: bytes) -> list[dict]:
    # Only valid for the pinned Reforged 0.8.2-beta ARM9. Keep event references
    # separate from the zone index, including shared maps and dummy headers.
    zones = []
    for i in range(ZONE_COUNT):
        area, matrix, script, init, text, bgm_day, bgm_night, wild, events = (
            struct.unpack_from("<Bx8H", arm9, 0xEAEB0 + i * 24)
        )
        if (
            area >= 76
            or matrix >= 299
            or max(script, init) >= 1124
            or text >= 1450
            or (wild != EMPTY and wild >= 183)
            or events >= 534
        ):
            raise ValueError(f"Zone {i} references an invalid source record")
        zones.append(
            dict(
                area=area,
                matrix=matrix,
                script=script,
                init=init,
                text=text,
                bgm_day=bgm_day,
                bgm_night=bgm_night,
                wild=wild,
                events=events,
                label=arm9[0xEAEB0 + i * 24 + 18],
                weather=arm9[0xEAEB0 + i * 24 + 20],
                battle_type=(
                    struct.unpack_from("<H", arm9, 0xEAEB0 + i * 24 + 22)[0] >> 7
                )
                & 31,
                kind=arm9[0xEAEB0 + i * 24 + 22] & 0x7F,
                escape=bool(arm9[0xEAEB0 + i * 24 + 23] & 0x40),
                fly=bool(arm9[0xEAEB0 + i * 24 + 23] & 0x80),
            )
        )
    # Reforged redirects six base headers before matrix lookup. The following
    # four entries use encoded variants of zone 335, not ordinary zone IDs.
    for i in range(6):
        zone, matrix = struct.unpack_from("<HH", arm9, 0xEAE04 + 4 * i)
        if zone >= ZONE_COUNT or matrix != 289 + i:
            raise ValueError("Invalid Reforged matrix override")
        zones[zone]["matrix"] = matrix
    return zones


def convert_matrix(raw: bytes, chunk_count: int) -> tuple[bytes, dict]:
    if len(raw) < 5:
        raise ValueError("Truncated matrix")
    w, h, headers, heights, length = raw[:5]
    if (
        not w
        or not h
        or headers > 1
        or heights > 1
        or len(raw) != 5 + length + w * h * (2 + 2 * headers + heights)
    ):
        raise ValueError("Invalid matrix dimensions or planes")
    matrix = maps.parse_gen4_matrix(raw)
    out = bytearray(struct.pack("<4H", headers, 0, w, h))
    for values, limit in (
        (matrix["map_ids"], chunk_count),
        (matrix["headers"] or [], ZONE_COUNT),
    ):
        for value in values:
            if value != EMPTY and value >= limit:
                raise ValueError(f"Invalid matrix reference {value}")
            out.extend(struct.pack("<I", 0xFFFFFFFF if value == EMPTY else value))
    return bytes(out), matrix


def platform_heights(grid, heights):
    # Platinum retains the walker's elevation on unplated Distortion World
    # platforms. BW2 needs an explicit height even where only a prop is drawn.
    plates = [
        (x, z, sample)
        for z, row in enumerate(heights)
        for x, sample in enumerate(row)
        if sample.found
    ]
    for z, row in enumerate(heights):
        for x, sample in enumerate(row):
            if sample.found or grid[z][x][1] & 0x80:
                continue
            nearest = min(plates, key=lambda p: (p[0] - x) ** 2 + (p[1] - z) ** 2)
            row[x] = nearest[2]


def is_sign(obj):
    return 91 <= obj[1] <= 96 and 0 < obj[5] < 1000


def convert_land(
    index: int, raw: bytes, resources: dict[int, int], *, platforms=False
) -> tuple[bytes, set[int]]:
    per, size, model_size, height_size = struct.unpack_from("<4I", raw)
    if per != maps.HGSS_PER_SIZE or 16 + per + size + model_size + height_size != len(
        raw
    ):
        raise ValueError(f"Land {index}: invalid section sizes")
    start = 16 + per
    buildings = raw[start : start + size]
    # This member alone has CRLF after its three placements, inside the declared size.
    if index == 506 and size == 146 and buildings.endswith(b"\r\n"):
        buildings = buildings[:-2]
    entries = []
    used = set()
    for record in maps.parse_hgss_bld(buildings):
        if (record.rx, record.rz, record.sx, record.sy, record.sz) != (0, 0, 1, 1, 1):
            raise ValueError(f"Land {index}: unsupported prop transform")
        mid = record.model_id
        used.add(mid)
        rid = resources.setdefault(mid, len(resources))
        entries.append(maps.hgss_bld_to_bw2_prop(record, rid))
    start += size
    model = maps.strip_bmd0_tex0(raw[start : start + model_size])
    grid = maps.parse_hgss_per(raw[16 : 16 + per])
    # Dawn's house prefixes its nine floor and stair plates with one
    # underground plate per tile. First-hit sampling buries every actor.
    height = maps.parse_hgss_bdhc(
        raw[start + model_size :], first_plate=1024 if index == 188 else 0
    )
    if not any(sample.found for row in height for sample in row):
        raise ValueError(f"Land {index}: no usable height plates")
    if platforms:
        platform_heights(grid, height)
    terrain = maps.translate_per_to_bw2_sec1(grid, height)
    props = maps.pack_bw2_props(entries)
    wb = maps.pack_bw2_wb_chunk(model, terrain, props, strip_embedded_tex=False)
    if maps.unpack_bw2_wb_chunk(wb) != (model, terrain, props):
        raise ValueError(f"Land {index}: WB round trip failed")
    return wb, used


def parse_events(raw: bytes) -> dict:
    offset = 0
    result = {}
    for name, size in (
        ("background", 20),
        ("objects", 32),
        ("warps", 12),
        ("triggers", 16),
    ):
        (count,) = struct.unpack_from("<I", raw, offset)
        offset += 4
        end = offset + count * size
        if end > len(raw):
            raise ValueError(f"Truncated Platinum {name}")
        if name == "warps":
            result[name] = list(struct.iter_unpack("<4HI", raw[offset:end]))
        else:
            result[name] = list(struct.iter_unpack(f"<{size // 2}H", raw[offset:end]))
        offset = end
    if offset != len(raw):
        raise ValueError("Trailing Platinum event data")
    return result


def message_words(bank: bytes, index: int) -> list[int]:
    count, seed = struct.unpack_from("<HH", bank)
    if not 0 <= index < count:
        raise ValueError(f"Invalid Platinum message {index}")
    mask = (seed * 765 * (index + 1) & 0xFFFF) * 0x10001
    offset, length = struct.unpack_from("<II", bank, 4 + index * 8)
    offset ^= mask
    length ^= mask
    if offset + length * 2 > len(bank):
        raise ValueError("Truncated Platinum message")
    words = struct.unpack_from(f"<{length}H", bank, offset)
    return [
        word ^ ((0x91BD3 * (index + 1) + i * 0x493D) & 0xFFFF)
        for i, word in enumerate(words)
    ]


def place_names(bank: bytes) -> list[str]:
    chars = dict(
        enumerate(
            "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz", 0x121
        )
    )
    chars.update({0x188: "é", 0x1AE: ".", 0x1B3: "’", 0x1DE: " "})
    names = []
    for i in range(struct.unpack_from("<H", bank)[0]):
        words = message_words(bank, i)
        if not words or words[-1] != EMPTY:
            raise ValueError(f"Invalid map label {i}")
        names.append("".join(chars[c] for c in words[:-1]))
    return names


def encounter_calendar(overlay):
    # Overlay 6 indexes signed rate changes by month, day and event type.
    base = overlay.ramAddress
    changes = struct.unpack_from("<5i", overlay.data, 0x22724D4 - base)
    calendar = bytearray(12 * 32)
    for month in range(12):
        count, address = struct.unpack_from(
            "<II", overlay.data, 0x22724E8 - base + month * 8
        )
        if count > 31 or not 0 <= address - base <= len(overlay.data) - count * 2:
            raise ValueError("Invalid Reforged encounter calendar")
        for k in range(count):
            effect, day = struct.unpack_from(
                "<BB", overlay.data, address - base + 2 * k
            )
            if not 1 <= day <= 31 or effect >= len(changes):
                raise ValueError("Invalid Reforged encounter date")
            struct.pack_into("<b", calendar, month * 32 + day, changes[effect])
    return bytes(calendar)


def coronet_fishing(species: bytes, lake: bytes) -> bytes:
    if struct.unpack("<I", species) != (349,) or struct.unpack_from("<3I", lake) != (
        2,
        228,
        300,
    ):
        raise ValueError("Unexpected Mt. Coronet fishing data")
    tiles = struct.unpack("<528H", lake[12:])
    if tuple(sorted(set(tiles))) != tiles or tiles[0] < 576 or tiles[-1] >= 1664:
        raise ValueError("Unexpected Mt. Coronet fishing tiles")
    # Keep the member shorter than two seasonal tables. The bit order
    # preserves Reforged's four groups of 132 tiles in matrix order.
    mask = bytearray(136)
    for tile in tiles:
        byte, bit = divmod(tile - 576, 8)
        mask[byte] |= 1 << bit
    return bytes([50, 0]) + struct.pack("<HBB", 349, 10, 20) * 5 + mask


def convert_encounters(raw: bytes) -> bytes:
    if len(raw) != 424:
        raise ValueError("Invalid Platinum wild table")
    result = bytearray(232)
    # The main block keeps the native Super Rod. Only Sinnoh casts with
    # the two earlier rods read the extra rate and five slots per rod.
    if raw[292] or raw[336]:
        result.extend(bytes(44))
    for method, source, target, count in (
        (0, 0, 8, 12),
        (3, 204, 152, 5),
        (5, 380, 192, 5),
        (232, 292, 234, 5),
        (254, 336, 256, 5),
    ):
        (rate,) = struct.unpack_from("<I", raw, source)
        if not rate:
            continue
        result[method] = rate
        for i in range(count):
            level, species = struct.unpack_from("<II", raw, source + 4 + 8 * i)
            low, high = (level, level) if not method else (level >> 8, level & 255)
            if not (1 <= low <= high <= 100 and 1 <= species <= 493):
                raise ValueError(f"Invalid Platinum encounter {species} {low}..{high}")
            struct.pack_into("<HBB", result, target + 4 * i, species, low, high)
    if result[0]:
        # Platinum replaces only species in slots 2 and 3. The other two
        # BW2 grass banks have zero encounter rate and retain all 12 levels.
        for source, target in ((108, 56), (116, 104)):
            result[target : target + 48] = result[8:56]
            for slot, species in enumerate(struct.unpack_from("<II", raw, source), 2):
                if not 1 <= species <= 493:
                    raise ValueError(f"Invalid timed encounter {species}")
                struct.pack_into("<H", result, target + slot * 4, species)
    return bytes(result)


def restore_bindings(banks, requests):
    """Fill only complete model dependencies with unambiguous source bytes."""
    original = [maps.read_nitro_tex_set(blob) for blob in banks]
    names = [tuple(map(set, maps.extract_btx0_resources(blob))) for blob in banks]

    @cache
    def find_source(kind, name):
        versions = {}
        for donor, available in enumerate(names):
            if name not in available[kind]:
                continue
            # Normalize offsets before comparing data from different banks.
            single = maps.NitroTexSet()
            maps.merge_nitro_tex_set(
                single,
                original[donor],
                req_textures=[name] if kind == 0 else [],
                req_palettes=[name] if kind == 1 else [],
            )
            versions.setdefault(maps.write_nitro_tex_set(single), (donor, single))
            if len(versions) > 1:
                return None
        return next(iter(versions.values()), None)

    targets = {}
    restored = []
    for index, record in requests:
        additions = [
            find_source(kind, name)
            for kind, key in enumerate(("textures", "palettes"))
            for name in record[key]
        ]
        if None in additions:
            continue
        if index not in targets:
            targets[index] = maps.read_nitro_tex_set(banks[index])
        for _, single in additions:
            maps.merge_nitro_tex_set(targets[index], single, allow_rename=False)
        restored.append(dict(record, donors=sorted({donor for donor, _ in additions})))
    for index, target in targets.items():
        banks[index] = maps.write_nitro_tex_set(target)
    return restored


def constant_light(raw: bytes) -> bytes:
    # Griseous Platinum's maplook.py documents the 44-byte lamp/material
    # payload between Black 2's seasonal clock and its fog/clear colours.
    blocks = raw.decode("ascii").strip().split("EOF")[0].strip().split("\r\n\r\n")
    rows = [[int(n) for n in block.replace(",", " ").split()] for block in blocks]
    if len(rows) != 15 or any(len(r) != 41 or r[1:] != rows[0][1:] for r in rows):
        raise ValueError("Expected a constant Platinum light table")

    def colour(rgb):
        r, g, b = rgb
        if not all(0 <= c <= 31 for c in rgb):
            raise ValueError("Invalid Platinum RGB555 colour")
        return r | g << 5 | b << 10

    row = rows[0]
    lamps = [row[i : i + 7] for i in range(1, 29, 7)]
    return struct.pack(
        "<4B4H12h4H",
        *(lamp[0] for lamp in lamps),
        *(colour(lamp[1:4]) for lamp in lamps),
        *(d for lamp in lamps for d in lamp[4:]),
        *(colour(row[i : i + 3]) for i in range(29, 41, 3)),
    )


def castle_portrait(chars, palette, objects):
    # Darach and Caitlin share a seven-object frame with two palettes.
    if objects != bytes.fromhex(
        "d880f8810000 f880f8810400 d88000c00810 184000801810 "
        "d880d8c11c00 1840d8812c00 1800f8413000"
    ):
        raise ValueError("Unexpected Castle Valet objects")
    colors = struct.unpack_from("<32H", palette, 40)
    selected = (0, 1, 3, 4, 5, 6, 10, 12, 13, 14, 15, 18, 22, 24, 25, 29)

    def distance(i, j):
        return sum(
            (((colors[i] >> shift) & 31) - ((colors[j] >> shift) & 31)) ** 2
            for shift in (0, 5, 10)
        )

    lookup = [
        min(range(1, 16), key=lambda j: distance(i, selected[j])) if i % 16 else 0
        for i in range(32)
    ]
    tiles = [bytes(32)] * 100
    for x, y, w, h, start, bank in (
        (4, 0, 2, 8, 0, 0),
        (5, 0, 4, 8, 16, 16),
        (5, 8, 4, 2, 48, 16),
        (0, 0, 4, 8, 56, 0),
        (0, 8, 4, 2, 88, 0),
        (4, 8, 2, 2, 96, 0),
    ):
        for i in range(w * h):
            pos = 48 + 32 * (start + i)
            tile = (y + i // w) * 10 + x + i % w
            combined = bytearray(tiles[tile])
            for k, b in enumerate(chars[pos : pos + 32]):
                for shift in (0, 4):
                    if not (combined[k] >> shift) & 15:
                        combined[k] |= lookup[bank + ((b >> shift) & 15)] << shift
            tiles[tile] = bytes(combined)
    frame = b"".join(
        tiles[(y + dy) * 10 + x + dx]
        for x, y, w, h in (
            (0, 0, 8, 8),
            (8, 0, 2, 8),
            (0, 8, 4, 2),
            (4, 8, 4, 2),
            (8, 8, 2, 2),
        )
        for dy in range(h)
        for dx in range(w)
    )
    return frame + struct.pack("<16H", *(colors[i] for i in selected))


def slot_guides(game):
    """Normal and shiny palettes, then Clefairy and Ditto's five 64×64 poses."""
    from ndspy.narc import NARC

    files = NARC(game.getFileByName("data/slot.narc")).files
    palettes, frames = [], []
    for start in (48, 52):
        chars, cells, _, colors = files[start : start + 4]
        if (
            chars[:4] != b"RGCN"
            or len(chars) != 48 + 5 * 2048
            or struct.unpack_from("<I", chars, 28)[0] != 3
            or cells[:4] != b"RECN"
            or struct.unpack_from("<HHI", cells, 24) != (5, 0, 24)
            or cells[88:118] != struct.pack("<3H", 0xE0, 0xC1E0, 0) * 5
            or colors[:4] != b"RLCN"
            or len(colors) < 72
            or struct.unpack_from("<I", colors, 24)[0] != 3
        ):
            raise ValueError("Unexpected Reforged slot guide artwork")
        palettes.append(colors[40:72])
        frames.append(chars[48:])
    return b"".join(palettes + frames)


def frontier_stock(game):
    """Extract the two Reforged exchange lists and overlay 7's BP prices."""
    prices = game.loadArm9Overlays({7})[7].data
    rows = list(struct.iter_unpack("<HH", prices[0x5ED0:0x5FA0]))
    arm = game.arm9
    moves = struct.unpack_from("<92H", arm, 0xF5D14)
    result = []
    for off, count in ((0xEFB14, 37), (0xEFAAC, 15)):
        ids = struct.unpack_from(f"<{count + 1}H", arm, off)
        if ids[-1] != 0xFFFF or list(ids[:-1]) != [i for i, _ in rows[:count]]:
            raise ValueError(
                "Reforged Frontier exchange inventory differs from its prices"
            )
        result.append(
            [
                (i, price, moves[i - 328] if 328 <= i <= 419 else 0)
                for i, price in rows[:count]
            ]
        )
        del rows[:count]
    return result


def mart_stock(game):
    """The pinned ROM's ARM9 contains fixed counters and badge-gated lists."""
    from ndspy.narc import NARC

    arm = game.arm9

    def thresholds(address, count):
        return [
            struct.unpack_from("<HH", arm, address - 0x2000000 + 4 * i)
            for i in range(count)
        ]

    shops = []
    for address in struct.unpack_from("<21I", arm, 0x106334):
        row = []
        for item in struct.unpack_from("<33H", arm, address - 0x2000000):
            if item == 0xFFFF:
                break
            row.append((item, 0))
        else:
            raise ValueError("Unterminated Reforged shop inventory")
        shops.append(row)
    for i in range(4):
        index, count, address = struct.unpack_from("<HHI", arm, 0xF0A90 + 8 * i)
        if index != len(shops) or not 1 <= count <= 32:
            raise ValueError("Invalid Reforged specialty counter")
        shops.append(thresholds(address, count))
    # The common inventory uses ranks 1..6 at 0, 1, 3, 5, 7 and 8 badges.
    ranks = (None, 0, 1, 3, 5, 7, 8)
    address = struct.unpack_from("<I", arm, 0x48634)[0]
    shops.append([(item, ranks[rank]) for item, rank in thresholds(address, 19)])
    prices = NARC(game.getFileByName("a/0/2/4")).files
    original = NARC(game.getFileByName("itemtool/itemdata/pl_item_data.narc")).files
    result = []
    for shop in shops:
        records = []
        for item, badges in shop:
            price = 10 * struct.unpack_from("<H", prices[item])[0]
            if not price and item < len(original):
                price = struct.unpack_from("<H", original[item])[0]
            if not price or not 0 <= badges <= 9:
                raise ValueError(f"Invalid Reforged shop item {item}")
            records.append((item, badges, price))
        result.append(records)
    return result


def stage(game, archive: ZipFile) -> dict:
    from ndspy.narc import NARC

    def read(path, count):
        data = game.getFileByName(f"fielddata/{path}.narc")
        files = NARC(data).files
        if len(files) != count:
            raise ValueError(f"{path}: expected {count} entries, got {len(files)}")
        return list(map(bytes, files))

    def write(name, data):
        archive.writestr(ZipInfo(name), data)

    for path in ("a/0/1/1", "a/1/5/1"):
        write(f"battle/{path}.narc", game.getFileByName(path))
    battle = game.loadArm9Overlays({122})[122]
    start = 0x220AE00 - battle.ramAddress
    write("battle/rooms.bin", battle.data[start : start + 56 * 6])
    write("town/art.narc", game.getFileByName("graphic/tmap_gra.narc"))
    write("trades.narc", game.getFileByName("fielddata/pokemon_trade/fld_trade.narc"))
    write("town/blocks.bin", game.getFileByName("data/tmap_block.dat"))
    overlay = game.loadArm9Overlays({80})[80].data
    towns = overlay[9444 : 9444 + 20 * 20]
    if len(towns) != 400 or struct.unpack_from("<I", towns)[0] != 411:
        raise ValueError("Unexpected Reforged Town Map overlay")
    write("town/towns.bin", towns)
    areas = NARC(
        game.getFileByName("application/zukanlist/zkn_data/zukan_enc_platinum.narc")
    ).files
    for i in range(4):
        write(f"town/area{i}.bin", areas[i])
    selector = NARC(game.getFileByName("graphic/ev_pokeselect.narc")).files
    for i, signature in enumerate((b"BCA0", b"BMD0") * 4 + (b"BMD0", b"BMD0")):
        if selector[i][:4] != signature:
            raise ValueError("Unexpected Platinum starter scene")
        write(f"selector/{i}.bin", selector[i])
    # Overlay 8 stores Platinum's paths separately from its four collision maps.
    overlay = game.files[8]
    paths = overlay[0x2BFC : 0x2BFC + 24 * 16]
    floors = overlay[0x34E9 : 0x34E9 + 4096]
    if len(paths) != 24 * 16 or len(floors) != 4096 or set(floors) != {0, 1}:
        raise ValueError("Unexpected Canalave collision maps")
    for model, x, y, z, u, v, w, first, last, start, _ in struct.iter_unpack(
        "<I8BHH", paths
    ):
        if (
            model not in (294, 295, 296, 297)
            or start > 1
            or max(first, last) >= 4
            or max(x, z, u, w) >= 32
            or y != 10 * first
            or v != 10 * last
            or floors[first * 1024 + z * 32 + x]
            or floors[last * 1024 + w * 32 + u]
        ):
            raise ValueError("Unexpected Canalave platform path")
    write("canalave/paths.bin", paths)
    write("canalave/floors.bin", floors)
    zones = read_zones(game.arm9)
    personal = NARC(game.getFileByName("poketool/personal/pl_personal.narc")).files
    if len(personal) != 508 or any(len(row) != 44 for row in personal):
        raise ValueError("Unexpected Reforged HM compatibility layout")
    # TM01-92 precede HM01-08. Defog is machine bit 96.
    write("defog.bin", bytes(row[40] & 1 for row in personal[:494]))
    write("wild/behavior.bin", game.arm9[0xF2954:0xF2A54])
    write("weather.bin", game.arm9[0xEE79C : 0xEE79C + 366 * 5])
    write("hidden-items.bin", game.arm9[0xEF1E4 : 0xEF1E4 + 274 * 8])
    events = [parse_events(raw) for raw in read("eventdata/zone_event", 534)]
    messages = NARC(game.getFileByName("msgdata/pl_msg.narc")).files
    if len(messages) != 1450:
        raise ValueError("Unexpected Platinum message archive")
    names = place_names(messages[433])
    extra = NARC(game.getFileByName("arc/encdata_ex.narc")).files
    special = coronet_fishing(extra[0], extra[1])
    garden = struct.unpack("<16I", extra[8])
    if len(set(garden)) != 16 or not all(1 <= sp <= 493 for sp in garden):
        raise ValueError("Unexpected Trophy Garden visitors")
    write("wild/garden.bin", extra[8])
    honey = b"".join(extra[2:5])
    if honey != b"".join(extra[5:8]) or not all(
        1 <= species <= 493 for species in struct.unpack("<18I", honey)
    ):
        raise ValueError("Unexpected Honey Tree pools")
    write("wild/honey.bin", honey)
    tree_info = NARC(game.getFileByName("arc/bm_anime_list.narc")).files[619]
    animations = NARC(game.getFileByName("arc/bm_anime.narc")).files
    for strength, index in enumerate(struct.unpack_from("<3I", tree_info, 4), 1):
        clip = animations[index]
        if clip[:4] != b"BCA0" or clip[52:61] != f"treeeff0{strength}".encode():
            raise ValueError(f"Unexpected Honey Tree animation {index}")
        write(f"wild/tree{strength}.nsbca", clip)
    marsh = extra[10] + extra[9]
    daily = struct.unpack("<64I", marsh)
    if not all(1 <= sp <= 493 for sp in daily) or [
        z["wild"] for z in zones[504:510]
    ] != list(range(23, 29)):
        raise ValueError("Unexpected Great Marsh encounter tables")
    write("wild/source/marsh.bin", marsh)
    # Platinum's personal rows have a Safari escape rate absent from Gen V.
    safari = bytes(v for row in personal[:494] for v in (row[8], row[24]))
    write("wild/source/safari.bin", safari)
    write("wild/source/coronet.bin", extra[1])
    overlays = game.loadArm9Overlays(idsToLoad={5, 6, 8})
    field6 = overlays[6]
    outbreaks = struct.unpack_from("<22I", field6.data, 0x2271F74 - field6.ramAddress)
    swarms = {zones[z]["wild"]: n for n, z in enumerate(outbreaks, 1)}
    if len(swarms) != 22 or max(swarms) >= 183:
        raise ValueError("Invalid Reforged outbreak locations")
    for i, raw in enumerate(read("encountdata/pl_enc_data", 183)):
        row = convert_encounters(raw)
        if i in swarms:
            first, second = struct.unpack_from("<II", raw, 100)
            if not row[0] or row[4] or not (1 <= first <= 493 and 1 <= second <= 493):
                raise ValueError(f"Invalid Reforged outbreak table {i}")
            # Disabled rippling water stores both species and the one-based
            # daily index. The three grass banks keep their ordinary levels.
            row = bytearray(row)
            struct.pack_into("<HxxHxxH", row, 172, first, second, swarms[i])
        if i == zones[219]["wild"]:
            if len(row) != 276:
                raise ValueError("Missing Mt. Coronet rods")
            row += special
        elif 23 <= i <= 28:
            if len(row) != 276:
                raise ValueError("Missing Great Marsh rods")
            row += struct.pack("<64H", *daily)
        write(f"wild/{i}.bin", row)
        write(f"wild/source/{i}.bin", raw)
    for i, raw in enumerate(read("script/scr_seq", 1124)):
        write(f"scripts/{i}.bin", raw)
    write(
        "trainers/table.bin",
        NARC(game.getFileByName("poketool/trmsg/trtbl.narc")).files[0],
    )
    backs = NARC(game.getFileByName("poketool/trgra/trbgra.narc")).files
    # Platinum's winter Dawn, Barry, then Cheryl, Riley, Marley, Buck and Mira.
    for slot, source in enumerate((9, 10, 3, 4, 5, 6, 7)):
        chars, palette = backs[source * 5 : source * 5 + 2]
        poses = (0, 1, 2, 3, 5) if source >= 9 else range(5)
        if (chars[:4], palette[:4], len(chars)) != (
            b"RGCN",
            b"RLCN",
            48 + 3200 * (8 if source >= 9 else 5),
        ):
            raise ValueError("Unexpected Reforged partner animation")
        frames = b"".join(chars[48 + i * 3200 : 48 + (i + 1) * 3200] for i in poses)
        write(f"trainers/back-{slot}.bin", frames + palette[40:72])
    fronts = NARC(game.getFileByName("poketool/trgra/trfgra.narc")).files
    # Platinum groups five records per class. The first frame uses six
    # objects at 64-byte tile boundaries in the same order as BW2's still.
    for cls in (
        *FIELD_PORTRAITS,
        *FRONTIER_PORTRAITS,
        63,
        65,
        66,
        67,
        68,
        69,
        72,
        73,
        86,
        87,
        88,
        89,
        90,
        91,
        92,
        93,
        94,
        95,
        96,
    ):
        chars, palette, cells = fronts[cls * 5 : cls * 5 + 3]
        objects = 48 + 16 * struct.unpack_from("<H", cells, 24)[0]
        layout = bytearray(cells[objects : objects + 36])
        if cls == 102:
            write(
                "trainers/front-102.bin",
                castle_portrait(chars, palette, cells[objects : objects + 42]),
            )
            continue
        if cls == 99:
            for i in range(2, 36, 6):
                layout[i] += 2
        if cls == 65:
            # Aaron's whole cell is eight pixels higher on the DS canvas.
            for i in range(0, 36, 6):
                layout[i] += 8
        if (
            chars[:4] != b"RGCN"
            or palette[:4] != b"RLCN"
            or cells[:4] != b"RECN"
            or layout
            != bytes.fromhex(
                "d800d8c10000 d88018802000 f88018802400 1840d8812800 1840f8812c00 180018403000"
            )
        ):
            raise ValueError(f"Unexpected Reforged trainer portrait layout for {cls}")
        write(f"trainers/front-{cls}.bin", chars[48:3248] + palette[40:72])
    for name in ("pl_btdtr", "pl_btdpm"):
        write(
            f"frontier/{name}.narc",
            game.getFileByName(f"battle/b_pl_tower/{name}.narc"),
        )
    # Factory trainer ranges, Open rentals, Level 50 sets, Open opponents.
    factory = game.loadArm9Overlays({104})[104].data
    write("frontier/factory.bin", factory[0x127B8:0x128E8])
    write("frontier/hall.narc", game.getFileByName("battle/b_pl_stage/pl_bsdpm.narc"))
    # Hall species and types belong to these sets, including both Wormadam forms.
    hall = bytearray(factory[0x128E8:0x128F8] + factory[0x12920:0x12948])
    hall.extend(factory[0x12018:0x1202B])
    hall.append(0)
    for i in range(477):
        species = struct.unpack_from("<H", factory, 0x12CD0 + i * 2)[0]
        types = struct.unpack_from("<HH", factory, 0x1308A + i * 4)
        hall.extend(struct.pack("<HBB", species, *types))
    write("frontier/hall.bin", hall)
    from tools.unwritten import sinnoh_arcade, sinnoh_arcade_art, sinnoh_factory, sinnoh_hall

    write("frontier/panels.bin", sinnoh_arcade_art.tiles(game))
    write("frontier/board.bin", sinnoh_arcade.backdrop(game))
    write("frontier/hall_ui.bin", sinnoh_hall.artwork(game))
    write("frontier/factory_ui.bin", sinnoh_factory.artwork(game))
    write("frontier/castle_ui.bin", sinnoh_castle.artwork(game))
    write("frontier/slot_guides.bin", slot_guides(game))
    write("frontier/castle.bin", sinnoh_castle.tables(game))
    write(
        "frontier/arcade.bin",
        factory[0x120C4:0x120D4]
        + factory[0x120F4:0x12176]
        + factory[0x12070:0x12079]
        + b"\0",
    )
    # Eight ordinary room ranges followed by eight seventh-opponent ranges.
    write("frontier/ranges.bin", game.arm9[0xF0DE0:0xF0E20])
    for name in ("trdata", "trpoke"):
        write(
            f"trainers/{name}.narc", game.getFileByName(f"poketool/trainer/{name}.narc")
        )
    for i in sorted(
        {21, 213, 370, 392, 614, 615, 617, 618, 619, 620}
        | {zone["text"] for zone in zones}
    ):
        write(f"messages/{i}.bin", messages[i])
    lights = NARC(game.getFileByName("data/arealight.narc")).files
    if len(lights) != 4:
        raise ValueError("Unexpected Platinum lighting archive")
    for i in range(1, 4):
        write(f"lights/{i}.bin", constant_light(lights[i]))
    areas = []
    for raw in read("areadata/area_data", 76):
        prop, texture, movement, light = struct.unpack("<4H", raw)
        if prop >= 72 or texture >= 77 or light >= len(lights):
            raise ValueError("Invalid area bank")
        areas.append(
            dict(prop_bank=prop, map_bank=texture, movement=movement, light=light)
        )

    terrain_blobs = read("areadata/area_map_tex/map_tex_set", 77)
    prop_blobs = read("areadata/area_build_model/areabm_texset", 74)
    terrain = [
        tuple(map(set, maps.extract_btx0_resources(raw))) for raw in terrain_blobs
    ]
    props = [tuple(map(set, maps.extract_btx0_resources(raw))) for raw in prop_blobs]
    models = read("build_model/build_model", 629)
    write("pastoria-water.nsbmd", maps.strip_bmd0_tex0(models[242]))
    land_files = read("land_data/land_data", 837)
    effects = NARC(game.getFileByName("data/mmodel/fldeff.narc")).files
    cinematic = NARC(game.getFileByName("arc/demo_tengan_gra.narc")).files
    for name, members in SINJOH_EFFECTS:
        for index, kind in zip(members, (b"BMD0", b"BCA0", b"BTA0"), strict=True):
            raw = cinematic[index]
            if raw[:4] != kind or name not in raw[:100]:
                raise ValueError("Unexpected Spear Pillar Giratina animation")
            write(f"sinjoh/{index}.bin", raw)
    landing_models = {}
    area = areas[zones[573]["area"]]
    bank = area["prop_bank"]
    target = maps.read_nitro_tex_set(prop_blobs[bank])
    source = maps.read_nitro_tex_set(terrain_blobs[area["map_bank"]])
    for effect in sorted({m for rows in DW_LANDINGS.values() for _, _, m in rows}):
        model = bytes(effects[effect])
        tex, pal = maps.extract_bmd0_material_bindings(model)
        maps.merge_nitro_tex_set(
            target,
            source,
            req_textures=sorted(set(tex) - {r[0] for r in target.textures}),
            req_palettes=sorted(set(pal) - {r[0] for r in target.palettes}),
            allow_rename=False,
        )
        landing_models[effect] = len(models)
        models.append(platform_model(model))
    for effect in (145, 148):
        model = bytes(effects[effect])
        rename = maps.merge_nitro_tex_set(
            target, maps.read_nitro_tex_set(model), rename_prefix=f"dw{effect}"
        )
        bare = platform_model(model) if effect == 145 else maps.strip_bmd0_tex0(model)
        landing_models[effect] = len(models)
        models.append(maps.rename_bmd0_material_bindings(bare, *rename))
    prop_blobs[bank] = maps.write_nitro_tex_set(target)
    props[bank] = tuple(map(set, maps.extract_btx0_resources(prop_blobs[bank])))
    clues = []
    bank = areas[zones[89]["area"]]["prop_bank"]
    target = maps.read_nitro_tex_set(prop_blobs[bank])
    for effect in range(116, 124):
        model = bytes(effects[effect])
        clue_names = maps.merge_nitro_tex_set(
            target, maps.read_nitro_tex_set(model), rename_prefix=f"h{effect}"
        )
        clues.append(len(models))
        models.append(
            maps.rename_bmd0_material_bindings(maps.strip_bmd0_tex0(model), *clue_names)
        )
    prop_blobs[bank] = maps.write_nitro_tex_set(target)
    props[bank] = tuple(map(set, maps.extract_btx0_resources(prop_blobs[bank])))
    # Stationary books use an effect model, not a walking actor. Exclude the
    # conditional book in the villa, which belongs to a furniture layout.
    books = {
        i: [o for o in events[z["events"]]["objects"] if o[1] == 183 and not o[4]]
        for i, z in enumerate(zones)
    }
    book = bytes(effects[79])
    landing_models[79] = len(models)
    models.append(maps.strip_bmd0_tex0(book))
    for bank in sorted(
        {areas[zones[i]["area"]]["prop_bank"] for i, rows in books.items() if rows}
    ):
        target = maps.read_nitro_tex_set(prop_blobs[bank])
        maps.merge_nitro_tex_set(
            target, maps.read_nitro_tex_set(book), allow_rename=False
        )
        prop_blobs[bank] = maps.write_nitro_tex_set(target)
        props[bank] = tuple(map(set, maps.extract_btx0_resources(prop_blobs[bank])))
    # Platinum uses six stationary 3D movement models for signs.
    movement = NARC(game.getFileByName("data/mmodel/mmodel.narc")).files
    signs = {
        i: [o for o in events[z["events"]]["objects"] if is_sign(o)]
        for i, z in enumerate(zones)
    }
    sign_models = {}
    for gfx in range(91, 97):
        model = movement[429 + gfx - 91]
        if not model[56:].startswith(b"board_" + bytes([ord("a") + gfx - 91])):
            raise ValueError(f"Unexpected sign model {gfx}")
        sign_models[gfx] = len(models)
        models.append(maps.strip_bmd0_tex0(model))
    landings = {}
    masks = read("tornworld/tw_arc_attr", 12)
    upper = {}
    distortion = set()
    matrices = []
    area_chunks = [set() for _ in areas]
    for i, raw in enumerate(read("mapmatrix/map_matrix", 299)):
        data, matrix = convert_matrix(raw, len(land_files))
        write(f"matrix/{i}.bin", data)
        owners = [j for j, z in enumerate(zones) if z["matrix"] == i]
        matrices.append(
            dict(name=matrix["name"], heights=matrix["heights"], zones=owners)
        )
        for owner in owners:
            if owner == 575:
                upper.update(
                    zip(
                        matrix["map_ids"], (masks[n] for n in (4, 6, 5, 7)), strict=True
                    )
                )
            objects = [
                (x, z, m, 124 if m == 130 else -4, -10)
                for x, z, m in DW_LANDINGS.get(owner, ())
            ]
            for row in signs[owner]:
                x, z = row[12:14]
                chunk = matrix["map_ids"][z // 32 * matrix["width"] + x // 32]
                landings.setdefault(chunk, []).append(
                    (x % 32, z % 32, sign_models[row[1]], None, 0)
                )
            for row in books[owner]:
                objects.append((*row[12:14], 79, 0, 0))
            if owner in DW_SCENERY:
                objects.append(DW_SCENERY[owner])
            for x, z, effect, height, dz in objects:
                chunk = matrix["map_ids"][z // 32 * matrix["width"] + x // 32]
                landings.setdefault(chunk, []).append(
                    (x % 32, z % 32, landing_models[effect], height, dz)
                )
        for cell, chunk in enumerate(matrix["map_ids"]):
            if chunk == EMPTY:
                continue
            if matrix["name"].startswith("m_dun34"):
                distortion.add(chunk)
            headers = matrix["headers"]
            for zid in [headers[cell]] if headers else owners:
                if zid in (0, EMPTY):
                    continue
                if zones[zid]["matrix"] != i:
                    raise ValueError(f"Matrix {i}: invalid zone {zid} at cell {cell}")
                area_chunks[zones[zid]["area"]].add(chunk)

    resources = {}
    placements = []
    materials = []
    count = 0
    for i, raw in enumerate(land_files):
        wb, used = convert_land(i, raw, resources, platforms=i in distortion)
        model, terrain_grid, entries = maps.unpack_bw2_wb_chunk(wb)
        permissions = raw[16 : 16 + maps.HGSS_PER_SIZE]
        if i in upper:
            terrain_grid, permissions = upper_platforms(
                terrain_grid, permissions, upper[i]
            )
        if i in landings:
            objects = maps.unpack_bw2_props(entries)
            for x, z, mid, y, dz in landings[i]:
                if mid in sign_models.values():
                    tile = maps.decode_bw2_sec1_tile(terrain_grid, x, z)
                    y = round(tile["y_world"])
                    # Gen 4 blocks these tiles with the object. Gen 5 uses terrain.
                    permissions = bytearray(permissions)
                    permissions[2 * (z * 32 + x) + 1] |= 0x80
                    grid = bytearray(terrain_grid)
                    struct.pack_into("<I", grid, 8 + 8 * (z * 32 + x), 0x00810001)
                    terrain_grid = bytes(grid)
                used.add(mid)
                rid = resources.setdefault(mid, len(resources))
                objects.append(
                    dict(
                        resource_id=rid,
                        x=(16 * x - 248) * 4096,
                        y=y * 4096,
                        z=-(16 * z - 248 + dz) * 4096,
                        rotation_y=0,
                    )
                )
            entries = maps.pack_bw2_props(objects)
            wb = maps.pack_bw2_wb_chunk(
                model, terrain_grid, entries, strip_embedded_tex=False
            )
        materials.append(maps.extract_bmd0_material_bindings(model))
        placements.append(used)
        count += len(maps.unpack_bw2_props(entries))
        if 0x71 in raw[16 : 16 + maps.HGSS_PER_SIZE : 2]:
            size = struct.unpack_from("<I", raw, 12)[0]
            lower = maps.parse_hgss_bdhc(raw[len(raw) - size :], lowest=True)
            underside = {}
            for tile, behavior in enumerate(raw[16 : 16 + maps.HGSS_PER_SIZE : 2]):
                if behavior != 0x71:
                    continue
                x, z = tile % 32, tile // 32
                sample = lower[z][x]
                top = maps.decode_bw2_sec1_tile(terrain_grid, x, z)["y_world"]
                if sample.found and top - sample.y_world >= 16:
                    underside[tile] = [sample.y_world, sample.nx, sample.ny, sample.nz]
            if underside:
                write(f"underpass/{i}.json", json.dumps(underside).encode())
        write(f"land/{i}.wb", wb)
        write(f"permissions/{i}.per", permissions)
    if any(mid >= len(models) for mid in resources):
        raise ValueError("Building model out of range")

    missing = []

    def check(kind, area, index, bindings, bank):
        textures, palettes = (
            sorted(set(names) - available)
            for names, available in zip(bindings, bank, strict=True)
        )
        if textures or palettes:
            missing.append(
                dict(
                    kind=kind,
                    area=area,
                    index=index,
                    textures=textures,
                    palettes=palettes,
                )
            )

    gym_models = (294, 295, 296, 297, 300, 301, 302)
    floor_frames = NARC(game.getFileByName("data/fldtanime.narc")).files
    for room, index in ((588, 46), (590, 48), (592, 50)):
        write(f"ruins/{room}.nsbtx", floor_frames[index])
    write("wild/calendar.bin", encounter_calendar(overlays[6]))
    field = overlays[5]
    trees = struct.unpack_from("<21I", field.data, 0x22224B0 - field.ramAddress)
    if len(set(trees)) != 21 or any(z >= len(zones) for z in trees):
        raise ValueError("Unexpected Honey Tree directory")
    # Overlay 5 stores the shared item pools followed by 21 grotto records.
    write("grotto.bin", overlays[5].data[264926:265930])
    from tools.unwritten import sinnoh_boxing, sinnoh_villa

    villa = sinnoh_villa.layout(field.data)
    furniture = range(sinnoh_villa.FIRST_MODEL, sinnoh_villa.FIRST_MODEL + 20)
    for mid in furniture:
        resources.setdefault(mid, len(resources))

    overlay = overlays[8].data
    write("veilstone.bin", sinnoh_boxing.layout(overlay))
    gears = []
    # Overlay 8 stores gear transforms, arm rectangles and four lists of blocked arms.
    for start, gear_count, arms, n, states, size in (
        (10364, 3, 10712, 12, (10180, 10164, 10172, 10188), 6),
        (10664, 6, 10816, 18, (17656, 17680, 17668, 17644), 11),
        (10888, 13, 11097, 40, (17692, 17708, 17724, 17740), 14),
    ):
        gears.append(
            dict(
                models=list(
                    struct.iter_unpack("<I4B", overlay[start : start + 8 * gear_count])
                ),
                arms=list(struct.iter_unpack("<4B", overlay[arms : arms + 4 * n])),
                blocked=[list(overlay[pos : pos + size]) for pos in states],
            )
        )
    gear_models = {model for room in gears for model, *_ in room["models"]}
    if gear_models != set(range(458, 465)):
        raise ValueError("Unexpected Sunyshore gear models")
    for mid in (*gym_models, *sorted(gear_models), *clues, 475):
        resources.setdefault(mid, len(resources))
    bank_signs = {}
    for area, chunks in zip(areas, area_chunks, strict=True):
        bank = area["prop_bank"]
        for chunk in chunks:
            for gfx, mid in sign_models.items():
                if mid in placements[chunk]:
                    bank_signs.setdefault(bank, set()).add(gfx)
    for bank, graphics in bank_signs.items():
        target = maps.read_nitro_tex_set(prop_blobs[bank])
        for gfx in sorted(graphics):
            source = maps.read_nitro_tex_set(movement[429 + gfx - 91])
            maps.merge_nitro_tex_set(target, source, allow_rename=False)
        prop_blobs[bank] = maps.write_nitro_tex_set(target)
        props[bank] = tuple(map(set, maps.extract_btx0_resources(prop_blobs[bank])))
    unbundled = set(resources)
    for i, area in enumerate(areas):
        used = set()
        for chunk in sorted(area_chunks[i]):
            check("land", i, chunk, materials[chunk], terrain[area["map_bank"]])
            used.update(placements[chunk])
        if i == zones[35]["area"]:
            used.update(gym_models)
        if i == zones[154]["area"]:
            used.update(gear_models)
        if i == zones[89]["area"]:
            used.update(clues)
        if i == zones[sinnoh_villa.ROOM]["area"]:
            used.update(furniture)
        if i == zones[504]["area"]:
            used.add(475)
            if maps.extract_bmd0_material_pairs(models[475]) != [
                ("quick_body", "quick_body_pl")
            ]:
                raise ValueError("Unexpected Great Marsh Quick Tram model")
        unbundled.difference_update(used)
        bundle = []
        for mid in sorted(used):
            model = models[mid]
            check(
                "prop",
                i,
                mid,
                maps.extract_bmd0_material_bindings(model),
                props[area["prop_bank"]],
            )
            bundle.append((resources[mid], model))
        write(f"areas/{i}.ab", maps.append_models_to_prop_bundle(b"AB\0\0", bundle))

    for mid in sorted(unbundled):
        write(f"unbound/{resources[mid]}.nsbmd", maps.strip_bmd0_tex0(models[mid]))
    unbound = sorted(set(range(len(placements))).difference(*area_chunks))
    restored = []
    for kind, folder, key, blobs in (
        ("land", "terrain", "map_bank", terrain_blobs),
        ("prop", "props", "prop_bank", prop_blobs),
    ):
        requests = [(areas[r["area"]][key], r) for r in missing if r["kind"] == kind]
        restored.extend(restore_bindings(blobs, requests))
        if kind == "land":
            # The flower field still names the original five opening textures.
            # The isolated test island uses the outdoor grass/tree pair.
            intro = NARC(game.getFileByName("demo/title/op_demo.narc")).files[45]
            for index, record in requests:
                chunk = record["index"]
                if chunk in (437, 438, 439, 440):
                    donor, provenance = intro, {"source": "op_demo/45"}
                elif chunk == 594:
                    donor, provenance = terrain_blobs[0], {"source": "terrain/0"}
                else:
                    paired = areas[record["area"]]["prop_bank"]
                    textures, palettes = props[paired]
                    if not (
                        textures.issuperset(record["textures"])
                        and palettes.issuperset(record["palettes"])
                    ):
                        continue
                    donor, provenance = prop_blobs[paired], {"prop_bank": paired}
                available = maps.extract_btx0_resources(blobs[index])
                needed = [
                    sorted(set(record[key]) - set(names))
                    for key, names in zip(
                        ("textures", "palettes"), available, strict=True
                    )
                ]
                if not any(needed):
                    continue
                target = maps.read_nitro_tex_set(blobs[index])
                maps.merge_nitro_tex_set(
                    target,
                    maps.read_nitro_tex_set(donor),
                    req_textures=needed[0],
                    req_palettes=needed[1],
                    allow_rename=False,
                )
                blobs[index] = maps.write_nitro_tex_set(target)
                restored.append(dict(record, **provenance))
        for i, blob in enumerate(blobs):
            write(f"{folder}/{i}.nsbtx", blob)
        for index, record in requests:
            tex, pal = maps.extract_btx0_resources(blobs[index])
            record["textures"] = sorted(set(record["textures"]) - set(tex))
            record["palettes"] = sorted(set(record["palettes"]) - set(pal))
    missing = [r for r in missing if r["textures"] or r["palettes"]]
    from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_BERRY_COUNT

    nuts = NARC(game.getFileByName("itemtool/itemdata/nuts_data.narc")).files
    if len(nuts) != 64 or any(
        len(row) != 12
        or not (1 <= row[3] <= 3 and 1 <= row[4] <= 24 and 1 <= row[5] <= 63)
        for row in nuts
    ):
        raise ValueError("Unexpected Reforged berry growth data")
    seed = game.loadArm9Overlays({57})[57].data
    berries = list(
        struct.iter_unpack("<HH", seed[0x7F8 : 0x7F8 + UNWRITTEN_SINNOH_BERRY_COUNT * 4])
    )
    plots = [
        o[7] for z in zones for o in events[z["events"]]["objects"] if o[5] == 2800
    ]
    if sorted(plots) != list(range(len(berries))) or not all(
        149 <= item <= 174 and 1 <= count <= 3 for item, count in berries
    ):
        raise ValueError("Unexpected Reforged berry patch table")
    write("sound/pl_sound_data.sdat", game.getFileByName("data/sound/pl_sound_data.sdat"))
    # Platinum Sinnoh 8 Badges (tc[33] RGCN + tc[16..23] polish RLCNs) for Sinnoh Badge Case
    tc_files = NARC(game.getFileByName("graphic/trainer_case.narc")).files
    badge_chunks = [bytes(tc_files[33])] + [bytes(tc_files[16 + i]) for i in range(8)]
    write(
        "badges/trainer_case.bin",
        b"".join(struct.pack("<I", len(c)) + c for c in badge_chunks),
    )
    # Platinum 8 Gym Leader VS battle-intro closeups in Platinum gym order
    # (Roark=55, Gardenia=59, Fantina=71, Maylene=67, Wake=63, Byron=79, Candice=75, Volkner=83)
    enc_files = NARC(game.getFileByName("graphic/field_encounteffect.narc")).files
    vs_chunks = []
    for base in (55, 59, 71, 67, 63, 79, 75, 83):
        vs_chunks.extend(bytes(enc_files[base + k]) for k in range(3))
    write(
        "badges/vs_closeups.bin",
        b"".join(struct.pack("<I", len(c)) + c for c in vs_chunks),
    )
    manifest = dict(
        schema=SCHEMA,
        villa=villa,
        berries=berries,
        growth=[row[4] | row[5] << 5 | row[3] << 11 for row in nuts],
        shops=mart_stock(game),
        frontier_stock=frontier_stock(game),
        honey_trees=trees,
        outbreaks=outbreaks,
        gears=gears,
        clues=[resources[mid] for mid in clues],
        dw_effects={
            "portal": resources[landing_models[148]],
            "waterfall": resources[landing_models[145]],
        },
        actors=stage_actors(game, write, effects[144]),
        restored_bindings=restored,
        events=events,
        names=names,
        source_sha256=SOURCE_SHA256,
        upstream_commit=UPSTREAM["commit"],
        staging_only=True,
        zones=zones,
        areas=areas,
        matrices=matrices,
        prop_models=list(resources),
        sign_resources={gfx: resources[mid] for gfx, mid in sign_models.items()},
        unbundled_resources=sorted(resources[mid] for mid in unbundled),
        placements=count,
        missing_bindings=missing,
        unbound_chunks=unbound,
    )
    write("manifest.json", json.dumps(manifest, indent=2).encode() + b"\n")
    return manifest


def import_maps(source: Path, output: Path) -> dict:
    from ndspy.rom import NintendoDSRom

    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError(
            f"Expected Platinum Reforged {UPSTREAM['tag']} (SHA-256 mismatch)"
        )
    game = NintendoDSRom(raw)
    del raw
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as directory:
        temp = Path(directory) / "maps.zip"
        with ZipFile(temp, "w") as archive:
            manifest = stage(game, archive)
        temp.replace(output)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    args = parser.parse_args()
    try:
        result = import_maps(args.rom, OUTPUT)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(
        f"Staged {len(result['matrices'])} matrices and {result['placements']} placements in {OUTPUT}"
    )
    print(
        f"{len(result['missing_bindings'])} unresolved area/model bindings, "
        f"{len(result['unbound_chunks'])} chunks without a zone. Not runtime-ready."
    )
