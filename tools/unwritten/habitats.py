"""Unwritten native habitat pages and checks on the final encounter bank."""
import struct
from collections import defaultdict

from tools.unwritten.base_lib import HABITAT_ENC_MAP, W2_ONLY_ENC_IDS, _EXTRA_ENC_LOGICAL_AREAS, build_habitat_file
from tools.unwritten.unwritten_layout import UNWRITTEN_BW1_ENCOUNTER_BASE as BASE

JOHTO = set(range(137, 145)) | set(range(147, 219))
UNOVA = set(range(219)) - JOHTO
SPECIAL = {31: 228, 135: 614, 136: 616, 145: 635, 146: 636}
# These orders address permanent save flags. A change needs a migration.
PAGE_ORDER = {
    62: [1280 + z for z in (6, 96, 113, 317, 319, 321, 326, 329, 331, 337, 345, 348, 355, 365, 368,
         370, 374, 378, 383, 423, 387, 152, 154, 155, 157, 160, 191, 195, 200, 205, 214, 226, 412,
         324, 333, 339, 346, 352, 354, 230, 232, 238, 253, 255, 263, 376, 240, 385, 229, 335,
         166, 184, 218, 220)],
    63: [617, 622, 624, 1024, 1027, 1032, 1033, 1034, 1036, 1037, 1039, 1041, 1042, 1043, 1044,
         1045, 1046, 1048, 1049, 1050, 1052, 1053, 1054, 1055, 1061, 1079, 1080, 1092, 1108,
         1113, 1115, 1120, 1123, 1129, 1168, 1178, 1179, 1182, 1184, 1204, 1207, 1214, 1218,
         1219, 1222, 1224, 1225, 1228, 1234, 1238, 1246, 1247, 1249, 1252],
}
# The original 50 Act I pages and 54 Johto pages keep their stamp slots.
PAST_STAMPS = [*range(70, 121), 175, 176, 177]
# Overflow pages share the original dungeon's visit and Nuzlocke flags.
EXTRA_PAGES = {166: range(166, 184), 184: range(184, 191),
               218: (218, 219, 221, 222, 225), 220: (220, 223, 224)}
METHODS = ('grass', 'dark_grass', 'rustling', 'surf', 'rippling_surf', 'super_rod', 'rippling_rod')


def check_ecology(files, routes):
    authored = {r['bw1_encounter_id'] + BASE: r for r in routes}
    past = set(range(BASE, BASE + 112))
    if set(authored) != past or len(routes) != 112:
        raise ValueError('Act I must author all 112 encounter tables exactly once')

    packed = set()

    def species(ids, land=False):
        result = set()
        for i in ids:
            raw = files[i]
            if len(raw) not in (232, 928):
                raise ValueError(f'Bad encounter table {i}')
            for season in range(0, len(raw), 232):
                off = season + 8
                for method, name in enumerate(METHODS):
                    count = 12 if method < 3 else 5
                    if raw[season + method] and (not land or method < 3):
                        slots = list(struct.iter_unpack('<HBB', raw[off:off + count * 4]))
                        if i in past:
                            rows = sorted(authored[i].get(name + '_slots', []), key=lambda r: r['slot'])
                            if ([r['slot'] for r in rows] != list(range(count)) or
                                    [(r['species'] | r.get('form', 0) << 11, r['min_lv'], r['max_lv'])
                                     for r in rows] != slots):
                                raise ValueError(f'Uncurated encounter {i - BASE} {name} season {season // 232}')
                        packed.update(sp for sp, _, _ in slots if sp)
                        result.update(sp & 2047 for sp, _, _ in slots if sp)
                    off += count * 4
        return result

    a, b, c = map(species, (past, UNOVA - W2_ONLY_ENC_IDS, JOHTO))
    from tools.unwritten import placements, wild_laws
    placements.check_packed_wild({
        wild_laws.facts({'name': wild_laws.name_of(sp & 2047), 'form': sp >> 11})['i'] for sp in packed
    })
    east = species([BASE + i for i in (77, 78, 3, 4)], True)
    west = species([128, 129], True)
    if east & west:
        raise ValueError(f'Opening land pools overlap: {sorted(east & west)}')
    if len(a - b - c) < 80 or len(b - a - c) < 130 or len(c - a - b) < 110:
        raise ValueError('Regional wild exclusivity floor failed')
    if len(a & b) * 100 > 48 * len(a | b):
        raise ValueError('Excessive Unova overlap')
    if len(east - b - c) < 20:
        raise ValueError('Too few eastern opening species unique to Act I')
    if not {427, 428}.isdisjoint(b) or 427 not in species([BASE + 77], True):
        raise ValueError('Buneary must remain an Act I Unova recruit (and may pair with Whitney Lopunnite in Act III Johto)')
    return dict(wild=[len(a), len(b), len(c)], exclusive=[len(a-b-c), len(b-a-c), len(c-a-b)],
                union=len(a | b | c), shared=len(a & b & c))


def compile_habitats(files, future, past, encounters, zone_struct, compile_past):
    def page(ids, icon):
        return build_habitat_file(ids, encounters, icon)

    def count(data):
        return struct.unpack_from('<H', data, 8)[0]

    covered = set()
    for i, (_, name, ids) in HABITAT_ENC_MAP.items():
        files[i] = page(ids, struct.unpack_from('<H', files[i], 6)[0])
        if count(files[i]) > 30:
            raise ValueError(f'Oversized Unova habitat {name}')
        covered.update(ids)
    if covered | SPECIAL.keys() != UNOVA:
        raise ValueError('Incomplete Act II habitats')
    result = compile_past(files, past, encounters.files)
    files = result['files']
    zones = {i: row[11] & 8191 for i, row in enumerate(zone_struct.iter_unpack(future))}
    for eid, zone in SPECIAL.items():
        if zones[zone] != eid:
            raise ValueError(f'Unexpected Act II zone {zone}')
        files[64 + list(SPECIAL).index(eid)] = page([eid], 3 if eid == 31 else 0)
    groups = defaultdict(list)
    for zone, eid in zones.items():
        if eid in JOHTO:
            groups[_EXTRA_ENC_LOGICAL_AREAS[eid]].append((zone, eid))
    if {e for group in groups.values() for _, e in group} != JOHTO:
        raise ValueError('Missing Johto habitat zones')
    records, mapping = bytearray(), bytearray()
    for name, group in groups.items():
        icon = 3 if any(x in name for x in ('Cave', 'Tower', 'Mt.', 'Path', 'Islands', 'Well')) else 0
        pages = [[]]
        for pair in group:
            # Keep a page break even when a rebalanced area would now fit on fewer pages.
            if pages[-1] and pair[0] in PAGE_ORDER[63]:
                pages.append([])
            pages[-1].append(pair)
            if count(page([e for _, e in pages[-1]], icon)) > 30:
                raise ValueError(f'Oversized Johto habitat {name}')
        for area in pages:
            rep = area[0][0]
            records.extend(struct.pack('<HBBB3x', rep, len(files), 255, 121 + len(records) // 8))
            files.append(page([e for _, e in area], icon))
            for zone, _ in area:
                mapping.extend(struct.pack('<HH', zone, rep))
    result['johto'] = len(records) // 8
    files[63] = struct.pack('<4sHH', b'UWHB', result['johto'], len(mapping) // 4) + records + mapping
    if result['johto'] > 57 or len(mapping) > 256 * 4 or len(files) > 256:
        raise ValueError('Johto habitat bank exceeds native limits')
    for table, reps in PAGE_ORDER.items():
        data = files[table]
        _, n, size = struct.unpack_from('<4sHH', data)
        rows = list(struct.iter_unpack('<HBBB3x', data[8:8+n*8]))
        links = dict(struct.iter_unpack('<HH', data[8+n*8:]))
        if [row[0] for row in rows] != reps or len(links) != size:
            raise ValueError(f'Habitat save order changed in bank {table}')
        if table == 62:
            ids = {1280+i: BASE+(r[11] & 8191) for i, r in enumerate(zone_struct.iter_unpack(past))
                   if r[11] & 8191 != 8191}
            if set(ids.values()) != set(range(BASE, BASE+112)):
                raise ValueError('Incomplete past Unova encounters')
        else:
            ids = {z: eid for z, eid in zones.items() if eid in JOHTO}
        if links.keys() != ids.keys() or set(links.values()) != set(reps):
            raise ValueError(f'Incomplete habitat zone mapping in bank {table}')
        for pos, (rep, file, visit, slot) in enumerate(rows):
            if table == 62:
                # Old saves use Relic Castle and Victory Road's original flags on every floor.
                owner = {166: 160, 184: 160, 218: 214, 220: 214}.get(rep - 1280, rep - 1280)
                if visit != reps.index(1280 + owner):
                    raise ValueError(f'Act I habitat flag changed for zone {rep}')
            entry = files[file]
            sources = [ids[z] for z, target in links.items() if target == rep]
            if slot != (PAST_STAMPS[pos] if table == 62 else 121 + pos) or entry != page(sources, struct.unpack_from('<H', entry, 6)[0]):
                raise ValueError(f'Invalid habitat at zone {rep}')
    if any(not 1 <= count(f) <= 30 for f in files[64:]):
        raise ValueError('Habitat page outside native species limits')
    return result


def habitat_maps(graphics: list[bytes], places: list[bytes], pad: bytes, slots: int) -> None:
    """Convert the dual-region bitmap to sub-engine text layers for the upper Habitat List."""
    from tools.unwritten.unwritten_layout import UNWRITTEN_BW1_TOWNMAP_GRA_BASE, UNWRITTEN_HABITAT_MAP_BASE, UNWRITTEN_JOHTO_PLACES

    if len(graphics) != UNWRITTEN_HABITAT_MAP_BASE or len(places) != UNWRITTEN_JOHTO_PLACES:
        raise ValueError("Unexpected habitat map archive layout")
    chars, bitmap, screen = graphics[22:25]
    if len(bitmap) != 512 + 512 * 256 or len(screen) != 8192:
        raise ValueError("Expected Boundless's 512×256 Town Map")

    # DS 512-wide text maps store two 32×32 screen blocks. The viewport starts at
    # column 0, with four additional columns on each side (60..63 and 32..35).
    def wide_screen(center: bytes, west: bool) -> bytes:
        tiles = list(struct.unpack("<1024H", center)) + [0] * 1024
        for y in range(21):
            row = 32 * y
            for x in range(4):
                tiles[1024 + row + x] = tiles[row + 31 - x] ^ 0x400
                tiles[1024 + row + 31 - x] = 672 + y * 4 + 3 - x if west else tiles[row + x] ^ 0x400
        return struct.pack("<2048H", *tiles)

    terrain = bytearray()
    for first, last in ((32, 64), (28, 32)):
        for y in range(21):
            for x in range(first, last):
                for line in range(8):
                    start = 512 + (y * 8 + line) * 512 + x * 8
                    terrain.extend(bitmap[start:start + 8])
    # Compact the extended map's tiles into BG7's 16 KiB, preserving both flip bits.
    overlay = bytearray(2048)
    used = {0: 0}
    for y in range(21):
        for x in range(32):
            entry, = struct.unpack_from("<H", screen, 2 * (64 * y + 32 + x))
            tile = used.setdefault(entry & 1023, len(used))
            struct.pack_into("<H", overlay, 2 * (32 * y + x), (entry & 0xfc00) | tile)
    if len(used) > 256 or len(terrain) > 0xC000:
        raise ValueError("Johto habitat tiles exceed sub BG VRAM")
    start = chars.index(b"RAHC") + 32
    trails = b"".join(chars[start + i * 64:start + (i + 1) * 64] for i in used)
    if len(trails) != len(used) * 64:
        raise ValueError("Truncated Johto route tile data")
    center = struct.pack("<672H", *range(672)).ljust(2048, b"\0")
    past = graphics[UNWRITTEN_BW1_TOWNMAP_GRA_BASE + 16]
    graphics.extend([wide_screen(past[past.index(b"NRCS") + 20:], False),
                     wide_screen(center, True), bytes(terrain), bytes(overlay), trails, bitmap[:512]])

    # TownMapData scans 85 records. Localize the Johto suffix and leave unused slots inert.
    rows = []
    for record in struct.iter_unpack("<27H", places[1]):
        if record[2] < 256:
            continue
        row = list(record)
        row[2] -= 256
        row[25] -= 256
        rows.append(struct.pack("<27H", *row))
    # National Park, Whirl Islands and Union Cave have no matching place ID in the dual-region table.
    for zone, x, y in ((1129, 92, 89), (1249, 56, 119), (1113, 119, 139)):
        row = list(struct.unpack("<27H", pad))
        row[0], row[2], row[3], row[25], row[26] = zone, x, y, x, y
        rows.append(struct.pack("<27H", *row))
    if not 3 < len(rows) <= slots:
        raise ValueError("Unexpected Johto habitat place count")
    places.append(b"".join(rows) + pad * (slots - len(rows)))


# Kanto indoor dungeon map IDs -> (representative map_id, (x, y) on 256x168 Gen 5 Kanto map)
KANTO_DUNGEON_POINTS: dict[int, tuple[int, int]] = {
    147: (48, 49),   # Viridian Forest
    107: (99, 35),   # Mt. Moon
    449: (99, 30),   # Mt. Moon Square
    106: (172, 103), # Diglett's Cave
    108: (217, 59),  # Rock Tunnel
    145: (140, 23),  # Cerulean Cave
    109: (122, 128), # Pal Park
}

# Non-overlapping cursor overrides when an outdoor route shares a point with a dungeon
KANTO_ROUTE_POINT_OVERRIDES: dict[int, tuple[int, int]] = {
    414: (48, 56),   # Route 2 North (below Viridian Forest at 48, 49)
    388: (217, 66),  # Route 10 South (below Rock Tunnel at 217, 59)
}

# Johto habitat rep zone -> Town Map place zone (mirrors unwritten_habitat_map_zone in C)
JOHTO_PLACE_ALIASES: dict[int, int] = {
    1108: 1107,  # Sprout Tower
    1115: 1113,  # Union Cave
    1123: 1122,  # Slowpoke Well
    1182: 1238,  # Dragon's Den
    1207: 1099,  # Bell Tower
    1214: 1099,  # Bell Tower
}


def install_regional_pokedex_maps(rom, *, has_kanto: bool) -> dict:
    """Append native Pokédex Habitat List & Species Area Map data for Kanto and Johto
    after Sinnoh's slots so all 5 Unwritten regions work in both Pokédex screens and Fly.

    Appends cleanly without moving any existing Act I / Act II / Johto / Sinnoh slot:
      - a/0/8/4[59..63]: Kanto Gen 5 256x168 NCLR/NCGR/NSCR/empty/empty
      - a/0/8/4[64..68]: Johto 256x168 NCLR/NCGR/NSCR/empty/empty (for PokedexDetailMap)
      - a/0/8/5[7]:      Kanto 85-slot places (Habitat + Area Map)
      - a/0/8/5[8]:      Johto 85-slot area places (localized cursor boxes + centered markers)
      - a/1/7/6[3*1247]: Johto Pokédex Species Area Maps
      - a/1/7/6[4*1247]: Kanto Pokédex Species Area Maps
      - a/2/9/6[240]:    Kanto UWHB habitat table + [241..] Kanto habitat pages
    """
    from tools.unwritten import build_unwritten_pak as pak
    from tools.unwritten import kanto_region
    from tools.unwritten.base_lib import build_area_files
    from tools.unwritten.gen5_town_maps import render_johto_narc_from_dual, render_kanto_gen5_narc
    from tools.unwritten.unwritten_layout import (
        UNWRITTEN_BW1_AREA_FILE_BASE,
        UNWRITTEN_BW1_TOWNMAP_GRA_BASE,
        UNWRITTEN_JOHTO_AREA_PLACES,
        UNWRITTEN_JOHTO_PLACES,
        UNWRITTEN_JOHTO_TOWNMAP_GRA_BASE,
        UNWRITTEN_KANTO_HABITAT_TABLE_FILE,
        UNWRITTEN_KANTO_PLACES,
        UNWRITTEN_KANTO_TOWNMAP_GRA_BASE,
    )

    graphics = pak.load_narc(rom, "a/0/8/4")
    places = pak.load_narc(rom, "a/0/8/5")
    areas = pak.load_narc(rom, "a/1/7/6")
    habitats = pak.load_narc(rom, "a/2/9/6")
    headers = pak.load_narc(rom, "a/0/1/2")[0]
    from ndspy.narc import NARC
    wild_files = pak.load_narc(rom, "a/1/2/7")
    wild_narc = NARC()
    wild_narc.files = wild_files
    templates = graphics[UNWRITTEN_BW1_TOWNMAP_GRA_BASE : UNWRITTEN_BW1_TOWNMAP_GRA_BASE + 21]
    slots = pak.TOWNMAP_PLACE_SLOTS
    pad = struct.pack("<27H", 65535, 0, *([1023] * 8), 0, 1, 0, 0, 0, *([65535] * 9), 0, 1023, 1023)

    # 1. Pad Sinnoh slots if built without Sinnoh, then append Kanto [59..63] & Johto [64..68] maps
    if len(graphics) < UNWRITTEN_KANTO_TOWNMAP_GRA_BASE:
        graphics.extend([b""] * (UNWRITTEN_KANTO_TOWNMAP_GRA_BASE - len(graphics)))
    if len(graphics) != UNWRITTEN_KANTO_TOWNMAP_GRA_BASE:
        raise ValueError(f"Expected {UNWRITTEN_KANTO_TOWNMAP_GRA_BASE} graphics files before Kanto Pokédex map, got {len(graphics)}")
    graphics.extend(render_kanto_gen5_narc(templates) if has_kanto else [b""] * 5)
    if len(graphics) != UNWRITTEN_JOHTO_TOWNMAP_GRA_BASE:
        raise ValueError(f"Expected {UNWRITTEN_JOHTO_TOWNMAP_GRA_BASE} graphics files before Johto Pokédex map, got {len(graphics)}")
    graphics.extend(render_johto_narc_from_dual(graphics, templates))

    # 2. Build Johto 85-slot area places [8] & Johto Species Area Maps a/1/7/6[3*1247..4*1247-1]
    johto_rows: list[bytes] = []
    johto_slot_by_zone: dict[int, int] = {}
    for rec in struct.iter_unpack("<27H", places[UNWRITTEN_JOHTO_PLACES]):
        if rec[0] == 65535:
            continue
        row = list(rec)
        # Localize cursor hit boxes to 0..255, clear discovery flag, and center 16x16 area box
        for k in (4, 6, 8):
            if row[k] >= 256 and row[k] != 1023:
                row[k] -= 256
        row[15] = 65535
        row[24] = 0
        row[25] = max(0, row[2] - 8)
        row[26] = max(0, row[3] - 8)
        johto_slot_by_zone[row[0]] = len(johto_rows)
        johto_rows.append(struct.pack("<27H", *row))
    # Ensure Johto habitat zones 617/622/624 (Mt. Silver / Tohjo / Ruins) have slots if absent
    johto_extra_coords = {617: (186, 59), 622: (14, 129), 624: (119, 89)}
    for z_id, (jx, jy) in johto_extra_coords.items():
        if z_id not in johto_slot_by_zone and len(johto_rows) < slots:
            johto_slot_by_zone[z_id] = len(johto_rows)
            johto_rows.append(
                struct.pack(
                    "<27H",
                    z_id, 9, jx, jy, jx, jy, jx, jy, jx, jy,
                    5, 1, 0, 0, 0, 65535, *([65535] * 8), 0, max(0, jx - 8), max(0, jy - 8),
                )
            )
    johto_area_places = b"".join(johto_rows) + pad * (slots - len(johto_rows))

    # Map every Johto habitat encounter table onto its johto_area_places slot
    j_slot_encs: list[set[int]] = [set() for _ in range(slots)]
    j_dir = habitats[63]
    _, j_n, _ = struct.unpack_from("<4sHH", j_dir)
    j_links = dict(struct.iter_unpack("<HH", j_dir[8 + j_n * 8 :]))
    zones_all = list(pak.ZONE_STRUCT.iter_unpack(headers))
    for zone_id, rep_zone in j_links.items():
        if zone_id >= len(zones_all):
            continue
        eid = zones_all[zone_id][11] & 8191
        if eid == 8191:
            continue
        place_zone = JOHTO_PLACE_ALIASES.get(rep_zone, rep_zone)
        slot_i = johto_slot_by_zone.get(place_zone)
        if slot_i is not None:
            j_slot_encs[slot_i].add(eid)
    johto_area_files = build_area_files(j_slot_encs, wild_files, UNWRITTEN_BW1_AREA_FILE_BASE, slots)

    # 3. Build Kanto 85-slot places [7], Kanto Habitat List [240..], and Kanto Species Area Maps [4*1247..]
    kanto_places_rows: list[bytes] = []
    kanto_slot_by_zone: dict[int, int] = {}
    kanto_habitat_count = 0
    kanto_area_files = [b"\x01" + (b"\x01" + bytes(slots)) * 4] * UNWRITTEN_BW1_AREA_FILE_BASE
    kanto_uwhb = b""
    kanto_pages: list[bytes] = []

    if has_kanto:
        # Place entries for all Kanto outdoors + 7 indoor dungeon landmarks
        for map_id in kanto_region.OUTDOORS:
            x, y = KANTO_ROUTE_POINT_OVERRIDES.get(map_id, kanto_region.POINTS[map_id])
            z = kanto_region.ZONE[map_id]
            kanto_slot_by_zone[z] = len(kanto_places_rows)
            kanto_places_rows.append(
                struct.pack(
                    "<27H",
                    z, 9, x, y, x, y, x, y, x, y,
                    5, int(map_id not in kanto_region.TOWNS), 0, 0, 0, 65535,
                    *([65535] * 8), 0, max(0, x - 8), max(0, y - 8),
                )
            )
        for map_id, (x, y) in KANTO_DUNGEON_POINTS.items():
            z = kanto_region.ZONE[map_id]
            kanto_slot_by_zone[z] = len(kanto_places_rows)
            kanto_places_rows.append(
                struct.pack(
                    "<27H",
                    z, 9, x, y, x, y, x, y, x, y,
                    5, 1, 0, 0, 0, 65535,
                    *([65535] * 8), 0, max(0, x - 8), max(0, y - 8),
                )
            )
        if len(kanto_places_rows) > slots:
            raise ValueError(f"Kanto places ({len(kanto_places_rows)}) exceed {slots} slots")

        # Group all Kanto wild encounter zones by logical area name (matches kanto_region)
        k_groups: dict[str, list[tuple[int, int, int]]] = defaultdict(list)
        for map_id, z in kanto_region.ZONE.items():
            if z >= len(zones_all):
                continue
            eid = zones_all[z][11] & 8191
            if eid == 8191:
                continue
            if map_id in kanto_region.OUTDOORS:
                name = kanto_region.OUTDOORS[map_id]
            elif map_id in kanto_region.LANDMARKS:
                name = kanto_region.LANDMARKS[map_id]
            else:
                raise ValueError(f"Unmapped Kanto wild map_id {map_id}")
            k_groups[name].append((map_id, z, eid))

        k_slot_encs: list[set[int]] = [set() for _ in range(slots)]
        records = bytearray()
        mapping = bytearray()
        first_page_file = UNWRITTEN_KANTO_HABITAT_TABLE_FILE + 1
        for name, members in k_groups.items():
            # Pick representative zone that exists in kanto_slot_by_zone
            rep_zone = next((z for _, z, _ in members if z in kanto_slot_by_zone), None)
            if rep_zone is None:
                raise ValueError(f"Kanto habitat group {name!r} has no Town Map place slot")
            icon = 3 if any(w in name for w in ("Cave", "Tunnel", "Moon", "Islands")) else 0
            eids = [eid for _, _, eid in members]
            page_blob = build_habitat_file(eids, wild_narc, icon)
            sp_count = struct.unpack_from("<H", page_blob, 8)[0]
            if not 1 <= sp_count <= 30:
                raise ValueError(f"Kanto habitat {name!r} has {sp_count} species (must be 1..30)")
            slot_idx = len(kanto_pages)
            file_idx = first_page_file + slot_idx
            # Encode 16-bit file_idx as (file_idx & 0xFF) in rec.file and (file_idx >> 8) in rec.padding[0]
            records.extend(struct.pack("<HBBBB2x", rep_zone, file_idx & 0xFF, 255, slot_idx, file_idx >> 8))
            kanto_pages.append(page_blob)
            map_slot = kanto_slot_by_zone[rep_zone]
            for _, z, eid in members:
                mapping.extend(struct.pack("<HH", z, rep_zone))
                k_slot_encs[map_slot].add(eid)
        if len(kanto_pages) > 48 or len(mapping) > 256 * 4:
            raise ValueError(f"Kanto habitats exceed save/table limits ({len(kanto_pages)} areas)")
        kanto_habitat_count = len(kanto_pages)
        kanto_uwhb = struct.pack("<4sHH", b"UWHB", kanto_habitat_count, len(mapping) // 4) + bytes(records) + bytes(mapping)
        kanto_area_files = build_area_files(k_slot_encs, wild_files, UNWRITTEN_BW1_AREA_FILE_BASE, slots)

    kanto_places_blob = b"".join(kanto_places_rows) + pad * (slots - len(kanto_places_rows))

    # 4. Append places [7] (Kanto) and [8] (Johto area), a/1/7/6 [3*1247..] (Johto) & [4*1247..] (Kanto), a/2/9/6 [240..] (Kanto)
    if len(places) < UNWRITTEN_KANTO_PLACES:
        places.extend([b""] * (UNWRITTEN_KANTO_PLACES - len(places)))
    if len(places) != UNWRITTEN_KANTO_PLACES:
        raise ValueError(f"Expected {UNWRITTEN_KANTO_PLACES} place tables before Kanto, got {len(places)}")
    places.append(kanto_places_blob)
    if len(places) != UNWRITTEN_JOHTO_AREA_PLACES:
        raise ValueError(f"Expected {UNWRITTEN_JOHTO_AREA_PLACES} place tables before Johto areas, got {len(places)}")
    places.append(johto_area_places)

    sinnoh_end = 3 * UNWRITTEN_BW1_AREA_FILE_BASE
    if len(areas) < sinnoh_end:
        areas.extend([b""] * (sinnoh_end - len(areas)))
    if len(areas) != sinnoh_end:
        raise ValueError(f"Expected {sinnoh_end} area files before Johto/Kanto, got {len(areas)}")
    areas.extend(johto_area_files)
    areas.extend(kanto_area_files)

    if len(habitats) < UNWRITTEN_KANTO_HABITAT_TABLE_FILE:
        habitats.extend([b""] * (UNWRITTEN_KANTO_HABITAT_TABLE_FILE - len(habitats)))
    if len(habitats) != UNWRITTEN_KANTO_HABITAT_TABLE_FILE:
        raise ValueError(f"Expected {UNWRITTEN_KANTO_HABITAT_TABLE_FILE} habitat files before Kanto, got {len(habitats)}")
    habitats.append(kanto_uwhb)
    habitats.extend(kanto_pages)

    pak.save_narc(rom, "a/0/8/4", graphics)
    pak.save_narc(rom, "a/0/8/5", places)
    pak.save_narc(rom, "a/1/7/6", areas)
    pak.save_narc(rom, "a/2/9/6", habitats)
    return {
        "johto_area_places": len(johto_rows),
        "kanto_places": len(kanto_places_rows),
        "kanto_habitats": kanto_habitat_count,
        "a084_count": len(graphics),
        "a085_count": len(places),
        "a176_count": len(areas),
        "a296_count": len(habitats),
    }
