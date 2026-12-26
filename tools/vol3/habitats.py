"""Vol. III native habitat pages and checks on the final encounter bank."""
import struct
from collections import defaultdict

from tools.vol2.vol2_lib import HABITAT_ENC_MAP, _EXTRA_ENC_LOGICAL_AREAS, build_habitat_file
from tools.vol3.vol3_layout import VOL3_BW1_ENCOUNTER_BASE as BASE

JOHTO = set(range(137, 145)) | set(range(147, 219))
UNOVA = set(range(219)) - JOHTO
SPECIAL = {31: 228, 135: 614, 136: 616, 145: 635, 146: 636}
# These orders address permanent save flags. A change needs a migration.
PAGE_ORDER = {
    62: [1280 + z for z in (6, 96, 113, 317, 319, 321, 326, 329, 331, 337, 345, 348, 355, 365, 368,
         370, 374, 378, 383, 423, 387, 152, 154, 155, 157, 160, 191, 195, 200, 205, 214, 226, 412,
         324, 333, 339, 346, 352, 354, 230, 232, 238, 253, 255, 263, 376, 240, 385, 229, 335)],
    63: [617, 622, 624, 1024, 1027, 1032, 1033, 1034, 1036, 1037, 1039, 1041, 1042, 1043, 1044,
         1045, 1046, 1048, 1049, 1050, 1052, 1053, 1054, 1055, 1061, 1079, 1080, 1092, 1108,
         1113, 1115, 1120, 1123, 1129, 1168, 1178, 1179, 1182, 1184, 1204, 1207, 1214, 1218,
         1219, 1222, 1224, 1225, 1228, 1234, 1238, 1246, 1247, 1249, 1252],
}
METHODS = ('grass', 'dark_grass', 'rustling', 'surf', 'rippling_surf', 'super_rod', 'rippling_rod')


def check_ecology(files, routes):
    authored = {r['bw1_encounter_id'] + BASE: r for r in routes}
    past = set(range(BASE, BASE + 112))
    if set(authored) != past or len(routes) != 112:
        raise ValueError('Act I must author all 112 encounter tables exactly once')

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
                        result.update(sp & 2047 for sp, _, _ in slots if sp)
                    off += count * 4
        return result

    a, b, c = map(species, (past, UNOVA, JOHTO))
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
        for pos, (rep, file, _, slot) in enumerate(rows):
            entry = files[file]
            sources = [ids[z] for z, target in links.items() if target == rep]
            if slot != (70 if table == 62 else 121) + pos or entry != page(sources, struct.unpack_from('<H', entry, 6)[0]):
                raise ValueError(f'Invalid habitat at zone {rep}')
    if any(not 1 <= count(f) <= 30 for f in files[64:]):
        raise ValueError('Habitat page outside native species limits')
    return result
