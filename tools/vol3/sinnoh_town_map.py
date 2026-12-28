"""Reforged's field map for the native single-region Town Map viewer."""

import struct

from ndspy.narc import NARC
from tools.vol2.vol2_lib import patch_gen5_dialogue_table
from tools.vol3 import build_vol3_pak as pak
from tools.vol3.import_sinnoh_maps import message_words
from tools.vol3.sinnoh_scripts import dialogue
from tools.vol3.sinnoh_travel import DESTINATIONS

GRAPHICS = "a/0/8/4"
PLACES = "a/0/8/5"
TEXT = "a/0/0/2"
NONE = 0xFFFF


def cell(x, z):
    # The Reforged grid covers seven pixels per 32-tile field chunk.
    return 25 + 7 * x, 7 * z - 34


def picture(archive, towns, templates):
    art = NARC(archive.read("town/art.narc")).files
    palette = bytearray(templates[0])
    palette[42:106] = art[0][40:104]
    # The native map substitutes the grey swatch for each undiscovered town.
    ink = (1, 3, 4, 6, 7, 11, 12, 14)

    def swatch(index, source):
        for i, colour in enumerate(ink):
            offset = 40 + 2 * (16 * source + colour)
            start = 40 + 2 * (index + i)
            palette[start : start + 2] = art[2][offset : offset + 2]

    swatch(48, 5)
    image = bytearray(256 * 256)

    def draw(sheet, tile, x, y, colour, opaque=False):
        start = 48 + 32 * (tile & 1023)
        for i in range(64):
            value = art[sheet][start + i // 2] >> (4 * (i % 2)) & 15
            if value or opaque:
                px = x + ((i % 8) ^ (7 if tile & 1024 else 0))
                py = y + ((i // 8) ^ (7 if tile & 2048 else 0))
                image[py * 256 + px] = (
                    colour + ink.index(value)
                    if sheet == 16
                    else 1 + 16 * colour + value
                )

    for layer in (22, 24):
        for k, tile in enumerate(struct.unpack_from("<672H", art[layer], 36)):
            draw(19, tile, k % 32 * 8, k // 32 * 8, tile >> 12, layer == 22)
    if set(towns) != set(DESTINATIONS):
        raise ValueError("Reforged map markers and Sinnoh Fly destinations disagree")
    for slot, zone in enumerate(DESTINATIONS):
        shape, colour, x, y = towns[zone]
        start = 64 + slot * 8
        swatch(start, 6 + colour)
        for k in range(4):
            draw(16, 4 * shape + k, x - 8 + 8 * (k % 2), y - 8 + 8 * (k // 2), start)
    tiles = {bytes(64): 0}
    screen = bytearray(templates[16])
    for y in range(0, 168, 8):
        for x in range(0, 256, 8):
            tile = b"".join(
                image[i : i + 8] for i in range(y * 256 + x, (y + 8) * 256 + x, 256)
            )
            index = tiles.setdefault(tile, len(tiles))
            struct.pack_into("<H", screen, 36 + 2 * (y // 8 * 32 + x // 8), index)
    screen[36 + 672 * 2 :] = bytes(352 * 2)
    chars = bytearray(templates[7])
    if len(tiles) * 64 > struct.unpack_from("<I", chars, 40)[0]:
        raise ValueError("Reforged Town Map exceeds the tile bank")
    chars[48 : 48 + len(tiles) * 64] = b"".join(tiles)
    empty = bytearray(templates[5])
    empty[48:112] = bytes(64)
    return [palette, chars, screen, empty, templates[17][:36] + bytes(2048)]


# Some dungeon entrances share a surface cell with a route or town.
# Their descriptions are the second signpost lines in Platinum bank 615.
LANDMARKS = {
    198: 76,
    225: 60,
    244: 101,
    254: 7,
    258: 5,
    278: 98,
    284: 12,
    286: 30,
    287: 24,
    295: 117,
    357: 17,
    256: 56,
    504: 88,
}


def records(archive, base, bank):
    matrix = archive.read("matrix/0.bin")
    if struct.unpack_from("<4H", matrix) != (1, 0, 30, 30):
        raise ValueError("Unexpected Sinnoh surface grid")
    locations = [
        (zone, (i % 30, i // 30))
        for i, zone in enumerate(struct.unpack_from("<900I", matrix, 3608))
        if zone not in (0, 0xFFFFFFFF)
    ]
    dungeons = archive.read("town/area0.bin")
    for i, (zone,) in enumerate(
        struct.iter_unpack("<I", archive.read("town/area1.bin"))
    ):
        if i:
            locations.append((zone, struct.unpack_from("<BB", dungeons, 4 * i)))
    blocks = {
        r[:2]: r[4]
        for r in struct.iter_unpack("<12H", archive.read("town/blocks.bin")[4:])
    }
    messages = archive.read("messages/615.bin")
    first = struct.unpack_from("<H", bank, 2)[0]
    texts = {}
    rows = bytearray()
    for zone, point in locations:
        x, y = cell(*point)
        line = LANDMARKS.get(zone, blocks.get(point))
        if not 0 <= x < 256 or not 0 <= y < 168 or line is None:
            raise ValueError(f"Invalid Town Map location {zone} at {point}")
        desc = first + line
        texts[desc] = dialogue(message_words(messages, line)).replace("[PAGE]", "\n")
        # One hit target per Reforged cell, including turns in long routes.
        # Type 1 leaves the original town blocks visible below the cursor.
        rows.extend(
            struct.pack(
                "<27H",
                base + zone,
                5,
                x,
                y,
                x,
                y,
                x,
                y,
                x,
                y,
                5,
                1,
                DESTINATIONS.index(zone) + 1 if zone in DESTINATIONS else 0,
                0,
                0,
                NONE,
                NONE,
                desc,
                *([NONE] * 6),
                0,
                x,
                y,
            )
        )
    return rows, patch_gen5_dialogue_table(bank, texts)


def install(rom, archive, base, *, kanto):
    graphics = pak.load_narc(rom, GRAPHICS)
    places = pak.load_narc(rom, PLACES)
    text = pak.load_narc(rom, TEXT)
    if not kanto:
        # Keep Kanto's two graphic slots and place table reserved in both layouts.
        graphics.extend([b"", b""])
        places.append(b"")
    if (len(graphics), len(places), len(text)) != (54, 5, 504):
        raise ValueError("Unexpected Vol. III Town Map resource slots")
    towns = {
        zone: (shape, colour, x + 25, y - 34)
        for zone, _, shape, colour, special, x, y in struct.iter_unpack(
            "<IIBBHII", archive.read("town/towns.bin")
        )
        if special not in (1, 2)
    }
    graphics.extend(picture(archive, towns, graphics[25:46]))
    rows, bank = records(archive, base, text[377])
    places.append(rows)
    text.append(bank)
    for path, files in ((GRAPHICS, graphics), (PLACES, places), (TEXT, text)):
        pak.save_narc(rom, path, files)


def install_areas(rom, headers, base, garden, trees, honey):
    """Build the Pokédex Area page from the final field encounter records."""
    from tools.vol2.vol2_lib import build_area_files

    places = pak.load_narc(rom, PLACES)
    areas = pak.load_narc(rom, "a/1/7/6")
    if len(places) != 6 or len(areas) != 2 * pak.VOL3_BW1_AREA_FILE_BASE:
        raise ValueError("Unexpected Sinnoh Pokédex archive layout")

    # Surface and dungeon records coincide on Iron Island and Stark Mountain.
    # Turnback Cave and Maniac Tunnel use their map entrances.
    entrances = {289: 288, 263: 262, 271: 267, 513: 286}

    def place(zone):
        return (
            pak.ZONE_STRUCT.unpack_from(headers, zone * pak.ZONE_STRUCT.size)[14] & 1023
        )

    points = {}
    for row in struct.iter_unpack("<27H", places[5]):
        zone = row[0]
        if zone - base not in entrances:
            points.setdefault(zone, []).append(row)
    if len(points) != pak.TOWNMAP_PLACE_SLOTS:
        raise ValueError("Unexpected Sinnoh Pokédex area count")

    by_name = {place(z): z for z in points}
    by_name.update({place(base + src): base + dst for src, dst in entrances.items()})
    encounters = {zone: set() for zone in points}
    # Both Pokédex screens list the union of all three time periods as
    # ordinary grass, without enabling dark grass or shaking patches.
    wild_files = NARC()
    wild_files.files = pak.load_narc(rom, "a/1/2/7")
    variants = {}
    groups = {}
    for zone in range(base, len(headers) // pak.ZONE_STRUCT.size):
        wild = (
            pak.ZONE_STRUCT.unpack_from(headers, zone * pak.ZONE_STRUCT.size)[11]
            & 0x1FFF
        )
        if wild != 0x1FFF:
            if wild not in variants:
                record = wild_files.files[wild]
                raw = record[:232]
                wild_files.files[wild] = raw
                ids = [wild]
                for offset in (56, 104):
                    grass = raw[offset : offset + 48]
                    if grass != raw[8:56]:
                        ids.append(len(wild_files.files))
                        wild_files.files.append(raw[:8] + grass + raw[56:])
                if raw[180]:
                    swarm = bytearray(raw)
                    swarm[8:10], swarm[12:14] = raw[172:174], raw[176:178]
                    ids.append(len(wild_files.files))
                    wild_files.files.append(bytes(swarm))
                if zone - base == 287 or 504 <= zone - base <= 509:
                    # Include every possible daily visitor in habitat searches.
                    visitors = (
                        garden
                        if zone - base == 287
                        else sorted(set(struct.unpack("<64H", record[276:])))
                    )
                    for start in range(0, len(visitors), 12):
                        grass = bytearray(raw)
                        for slot, species in enumerate(visitors[start : start + 12]):
                            struct.pack_into("<H", grass, 8 + 4 * slot, species)
                        ids.append(len(wild_files.files))
                        wild_files.files.append(bytes(grass))
                rod_end = 298 if zone - base == 219 else 276
                for offset in range(232, min(len(record), rod_end), 22):
                    if record[offset]:
                        rod = bytearray(232)
                        rod[5] = record[offset]
                        rod[192:212] = record[offset + 2 : offset + 22]
                        ids.append(len(wild_files.files))
                        wild_files.files.append(bytes(rod))
                variants[wild] = ids
            groups.setdefault(place(zone), {})[zone] = variants[wild]
            target = zone if zone in points else by_name[place(zone)]
            encounters[target].update(variants[wild])

    # Append tree-only areas after the existing pages to preserve saved stamp indices.
    tree_grass = bytearray(232)
    tree_grass[0] = 1
    for slot, species in enumerate(sorted(set(honey))):
        struct.pack_into("<HBB", tree_grass, 8 + 4 * slot, species, 5, 15)
    tree_id = len(wild_files.files)
    wild_files.files.append(bytes(tree_grass))
    for tree in trees:
        zone = base + tree
        group = groups.setdefault(place(zone), {})
        group[zone] = [*group.get(zone, ()), tree_id]
        target = zone if zone in points else by_name[place(zone)]
        encounters[target].add(tree_id)

    markers = bytearray()
    fixed = {rows[0][2:4] for rows in points.values() if len(rows) == 1}
    for rows in points.values():
        # Keep dungeon entrances selectable when they share a long route.
        available = [row for row in rows if row[2:4] not in fixed] or rows
        row = available[len(available) // 2]
        # Southern Route 204 and Ravaged Path have only one shared cell.
        # Split its hit targets while preserving the original map centre.
        if row[0] - base in (345, 254):
            x = row[2] + (3 if row[0] - base == 345 else -3)
            row = (*row[:4], *(x, row[3]) * 3, *row[10:])
        # Area animation 0 uses the upper-left corner of a 16px sprite.
        markers.extend(struct.pack("<27H", *row[:25], row[2] - 8, row[3] - 8))
    places.append(markers)
    install_habitats(rom, base, groups, wild_files, points)
    areas.extend(
        build_area_files(
            list(encounters.values()),
            wild_files.files,
            pak.VOL3_BW1_AREA_FILE_BASE,
            pak.TOWNMAP_PLACE_SLOTS,
        )
    )
    pak.save_narc(rom, PLACES, places)
    pak.save_narc(rom, "a/1/7/6", areas)


def install_habitats(rom, base, groups, encounters, points):
    from tools.vol2.vol2_lib import build_habitat_file

    files = pak.load_narc(rom, "a/2/9/6")
    if len(files) != 173 or len(groups) != 64:
        raise ValueError("Unexpected Sinnoh Habitat List slots")
    files.append(b"")
    rows = bytearray()
    mapping = bytearray()
    for index, group in enumerate(groups.values()):
        rep = next((z for z in group if z in points), next(iter(group)))
        icon = (
            3
            if 198 <= rep - base <= 303
            and rep - base not in (200, 202, 203, 204, 256, 267, 287, 288)
            else 0
        )
        page = build_habitat_file(
            [eid for ids in group.values() for eid in ids], encounters, icon
        )
        if not 10 < len(page) <= 850:
            raise ValueError(f"Invalid Habitat List page for {rep}")
        rows.extend(struct.pack("<HBBB3x", rep, len(files), 255, 178 + index))
        files.append(page)
        for zone in group:
            mapping.extend(struct.pack("<HH", zone, rep))
    if len(mapping) > 256 * 4:
        raise ValueError("Too many Sinnoh Habitat List aliases")
    files[173] = (
        struct.pack("<4sHH", b"V3HB", len(groups), len(mapping) // 4) + rows + mapping
    )
    # One entry per species so common encounters do not dominate assignments.
    candidates = sorted(
        {sp for page in files[174:] for (sp,) in struct.iter_unpack("<H26x", page[10:])}
    )
    if not 0 < len(candidates) <= 256:
        raise ValueError("Invalid Solaceon assignment pool")
    files.append(struct.pack(f"<{len(candidates)}H", *candidates))
    pak.save_narc(rom, "a/2/9/6", files)
