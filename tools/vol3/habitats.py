"""Vol. III native habitat pages and checks on the final encounter bank."""
import struct
from collections import defaultdict

from tools.vol2.vol2_lib import HABITAT_ENC_MAP, W2_ONLY_ENC_IDS, _EXTRA_ENC_LOGICAL_AREAS, build_habitat_file
from tools.vol3.vol3_layout import VOL3_BW1_ENCOUNTER_BASE as BASE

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
    from tools.vol3 import placements, wild_laws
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
    files[63] = struct.pack('<4sHH', b'V3HB', result['johto'], len(mapping) // 4) + records + mapping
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
    from tools.vol3.vol3_layout import VOL3_BW1_TOWNMAP_GRA_BASE, VOL3_HABITAT_MAP_BASE, VOL3_JOHTO_PLACES

    if len(graphics) != VOL3_HABITAT_MAP_BASE or len(places) != VOL3_JOHTO_PLACES:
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
    past = graphics[VOL3_BW1_TOWNMAP_GRA_BASE + 16]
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
