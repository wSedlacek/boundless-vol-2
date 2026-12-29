"""Reforged field trainer parties and the corresponding Unwritten trainer banks."""

import json
from pathlib import Path
import struct

from tools.unwritten.base_lib import (
    BB2Lookup,
    classify_trainer_tier,
    compute_trainer_slot_spread,
    encode_trainer,
    norm_key,
    patch_gen5_dialogue_table,
)
from tools.unwritten import build_unwritten_pak as pak
from tools.unwritten.import_sinnoh_maps import (
    FIELD_PORTRAITS,
    FRONTIER_PORTRAITS,
    message_words,
)
from tools.unwritten.sinnoh_scripts import dialogue, TRAINER_TYPES, trainer_hours
from tools.unwritten.sinnoh_oreburgh import FANTINA, GARDENIA, MAYLENE, ROARK, WAKE
from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_TRAINER_BASE, UNWRITTEN_SINNOH_TRAINER_COUNT

# The Reforged extension occupies the second block of 928 records. Later
# blocks contain rematches and must not be selected by the first encounter.
BLOCK = UNWRITTEN_SINNOH_TRAINER_COUNT
CHOICES = ((977, "Rowlet"), (910, "Scorbunny"), (393, "Piplup"))
# Player choice order. Preserve the Reforged trainer IDs and their personalities.
BARRY_TEAMS = dict(zip((851, 852, 850), CHOICES[1:] + CHOICES[:1], strict=True))
ROUTE_203_TEAMS = dict(zip((248, 249, 247), BARRY_TEAMS.values(), strict=True))
HEARTHOME_TEAMS = {471: (911, "Raboot"), 472: (394, "Prinplup"), 470: (978, "Dartrix")}
PASTORIA_TEAMS = {
    474: (912, "Cinderace"),
    475: (395, "Empoleon"),
    473: (975, "Decidueye"),
}
CANALAVE_TEAMS = dict(zip((477, 478, 476), PASTORIA_TEAMS.values(), strict=True))
LEAGUE_TEAMS = dict(zip((480, 481, 479), PASTORIA_TEAMS.values(), strict=True))
PILLAR_TEAMS = dict(zip((619, 620, 607), PASTORIA_TEAMS.values(), strict=True))
FRONTIER_TEAMS = dict(zip((924, 925, 923), PASTORIA_TEAMS.values(), strict=True))
WEEKEND_TEAMS = dict(zip((838, 839, 837), PASTORIA_TEAMS.values(), strict=True))
WEEKEND_MASTER_TEAMS = dict(zip((872, 873, 871), PASTORIA_TEAMS.values(), strict=True))
RIVAL_TEAMS = (
    BARRY_TEAMS
    | ROUTE_203_TEAMS
    | HEARTHOME_TEAMS
    | PASTORIA_TEAMS
    | CANALAVE_TEAMS
    | LEAGUE_TEAMS
    | PILLAR_TEAMS
    | FRONTIER_TEAMS
    | WEEKEND_TEAMS
    | WEEKEND_MASTER_TEAMS
)
SCHOOL_TEAMS = (342, 345)
GALACTIC_TEAMS = (414, 415)
# Dawn keeps the starter left in the briefcase.
AIDE_TEAMS = dict(zip((618, 616, 617), CHOICES[-1:] + CHOICES[:-1], strict=True))
VEILSTONE_GRUNTS = (848, 849)
WAREHOUSE_TEAMS = {
    624: (394, "Prinplup"),
    625: (978, "Dartrix"),
    626: (911, "Raboot"),
}
CELESTIC_GRUNT, CYRUS = 416, 913
BYRON = 250
CANDICE = 319
VOLKNER = 320
SATURN, VERITY_MARS = 408, 405
BOMB_GRUNT = 847
JUPITER = 406
CHERYL, RILEY, MARLEY, BUCK, MIRA = range(608, 613)
ESCORTS = {CHERYL, RILEY, MARLEY, BUCK, MIRA}
MAIDS = range(897, 902)
MANSION_GUESTS = (892, 893)
DINERS = range(535, 553)
STORY_TEAMS = {
    *DINERS,
    *MAIDS,
    *MANSION_GUESTS,
    *range(853, 871),
    921,
    922,
    BOMB_GRUNT,
    BYRON,
    CANDICE,
    VOLKNER,
    261,
    262,
    263,
    264,
    267,
    SATURN,
    403,
    404,
    409,
    521,
    527,
    528,
    407,
    VERITY_MARS,
    CELESTIC_GRUNT,
    CYRUS,
    *ESCORTS,
    835,
    836,
    926,
    927,
    JUPITER,
    295,
    296,
    297,
    843,
    *RIVAL_TEAMS,
    *AIDE_TEAMS,
    *WAREHOUSE_TEAMS,
    *VEILSTONE_GRUNTS,
    *GALACTIC_TEAMS,
    ROARK,
    FANTINA,
    MAYLENE,
    WAKE,
    GARDENIA,
    *SCHOOL_TEAMS,
}
MEMBER = struct.Struct("<HH4H4B6s6s")

# Reforged class -> (unused native class, exclusive front sprite slot).
FIELD_SLOTS = {
    4: (241, 276),
    5: (242, 268),
    6: (245, 292),
    7: (246, 204),
    18: (247, 291),
    19: (225, 183),
    22: (248, 309),
    23: (222, 180),
    28: (226, 184),
    29: (249, 212),
    30: (250, 209),
    31: (223, 181),
    36: (251, 255),
    37: (252, 287),
    44: (253, 191),
    45: (254, 283),
    46: (216, 174),
    48: (217, 175),
    51: (218, 176),
    55: (219, 177),
    56: (220, 178),
    70: (224, 182),
    71: (221, 179),
    83: (95, 262),
    84: (232, 186),
}

# Facility classes have 16-bit IDs, unlike the ordinary party header.
FRONTIER_SLOTS = {
    85: (264, 300),
    97: (259, 302),
    99: (267, 267),
    100: (261, 312),
    101: (270, 274),
    102: (262, 195),
}

CLASSES = {
    **{source: cls for source, (cls, _) in FIELD_SLOTS.items()},
    2: 2,
    3: 3,
    8: 16,
    9: 74,
    10: 64,
    11: 29,
    12: 90,
    13: 91,
    14: 51,
    15: 33,
    16: 17,
    17: 18,
    20: 59,
    21: 60,
    24: 50,
    25: 49,
    26: 9,
    27: 70,
    32: 41,
    33: 42,
    34: 76,
    35: 75,
    38: 86,
    39: 24,
    40: 25,
    41: 52,
    42: 84,
    43: 85,
    49: 35,
    50: 36,
    52: 146,
    53: 50,
    54: 49,
    57: 57,
    58: 32,
    59: 26,
    60: 4,
    61: 5,
    72: 94,
    73: 93,
    74: 47,
    77: 208,
    78: 209,
    79: 210,
    65: 211,
    66: 212,
    67: 213,
    68: 214,
    69: 215,
    76: 206,
    75: 205,
    64: 203,
    86: 204,
    87: 56,
    88: 207,
    89: 82,
    98: 87,
    90: 98,
    91: 236,
    92: 237,
    93: 239,
    94: 240,
    96: 96,
    62: 99,  # Dedicated Leader title for Roark.
    63: 103,  # Barry uses a dedicated portrait instead of Hugh’s VS sequence.
    80: 65,
    81: 8,
}


def trainer_name(words):
    if words[0] != 0xF100:
        return dialogue(words)
    bits = available = 0
    chars = []
    for word in words[1:]:
        bits |= (word & 0x7FFF) << available
        available += 15
        while available >= 9:
            value = bits & 511
            if value == 511:
                return dialogue(chars + [0xFFFF])
            chars.append(value)
            bits >>= 9
            available -= 9
    raise ValueError("Unterminated compressed trainer name")


# Reforged trainer ID -> species, dropped move, replacement. Pastoria pivots
# back to injured teammates. Snowpoint punishes switches or bypasses the slow.
GYM_MOVES = {
    497: (226, 60, 812), 339: (279, 371, 369), 498: (456, 1, 812),
    483: (279, 371, 369), 293: (118, 64, 812), 401: (457, 1, 369),
    827: (471, 324, 46), 270: (478, 109, 196), 271: (229, 261, 389),
    269: (76, 216, 46), 828: (461, 97, 420), 268: (470, 216, 98),
}


def gym_moves(old, species, moves):
    change = GYM_MOVES.get(old)
    if change and species == change[0]:
        _, drop, new = change
        if drop not in moves or new in moves:
            raise ValueError(f"Check imported Gym moves for trainer {old}, species {species}")
        return tuple(new if move == drop else move for move in moves)
    return moves


def convert_party(header, party, old=None):
    if (
        len(header) != 20
        or header[0] != 4
        or not 1 <= header[3] <= 6
        or len(party) != header[3] * MEMBER.size
    ):
        raise ValueError("Invalid Reforged trainer record")
    data = bytearray(header)
    data[:3] = bytes((3, CLASSES[header[1]], int(header[16] == 2)))
    struct.pack_into("<I", data, 12, 7)
    data[16:] = bytes((0, 4, 0, 0))
    native = bytearray()
    profile = bytearray()
    for (
        packed,
        item,
        m1,
        m2,
        m3,
        m4,
        level,
        nature,
        traits,
        _,
        ivs,
        evs,
    ) in MEMBER.iter_unpack(party):
        species, form = packed & 1023, packed >> 10
        ability, gender = traits & 3, traits >> 2
        if not (
            1 <= species <= 493
            and 1 <= level <= 100
            and nature < 25
            and ability < 3
            and gender <= 2
            and max(ivs) <= 31
            and max(m1, m2, m3, m4) <= 559
        ):
            raise ValueError("Invalid Reforged party member")
        m1, m2, m3, m4 = gym_moves(old, species, (m1, m2, m3, m4))
        native.extend(
            struct.pack(
                "<BB8H",
                ivs[0] * 255 // 31,
                ((ability + 1) << 4) | gender,
                level,
                species,
                form,
                item,
                m1,
                m2,
                m3,
                m4,
            )
        )
        profile.extend(bytes((7, nature)) + ivs + evs + bytes(2))
    return bytes(data), bytes(native), bytes(profile).ljust(96, b"\0") * 3


def rival_party(team, member, learnsets):
    species, _ = RIVAL_TEAMS[team]
    if team in BARRY_TEAMS:
        size, level = 18, 5
    elif team in ROUTE_203_TEAMS:
        size, level = 6 * 18, 9
    elif team in HEARTHOME_TEAMS:
        size, level = 6 * 18, 27
    elif team in LEAGUE_TEAMS:
        size, level = 6 * 18, 51
        if struct.unpack_from("<H", member, -14)[0] != 389 + 3 * (team - 479):
            raise ValueError("Unexpected League starter")
    elif team in WEEKEND_TEAMS or team in WEEKEND_MASTER_TEAMS:
        first, level = (837, 65) if team in WEEKEND_TEAMS else (871, 85)
        size = 6 * 18
        if struct.unpack_from("<H", member, -14)[0] != 389 + 3 * (team - first):
            raise ValueError("Unexpected Survival Area starter")
    elif team in FRONTIER_TEAMS:
        size, level = 6 * 18, 56
        if struct.unpack_from("<H", member, -14)[0] != 389 + 3 * (team - 923):
            raise ValueError("Unexpected Battle Zone starter")
    elif team in PILLAR_TEAMS:
        size, level = 6 * 18, 44
    elif team in CANALAVE_TEAMS:
        size, level = 6 * 18, 38
    else:
        size, level = 6 * 18, 36
    if len(member) != size or struct.unpack_from("<H", member, size - 16)[0] != level:
        raise ValueError("Unexpected rival party")
    if team in ROUTE_203_TEAMS and struct.unpack_from("<H", member, -14)[
        0
    ] != 387 + 3 * (team - 247):
        raise ValueError("Unexpected Route 203 starter")
    if team in HEARTHOME_TEAMS and struct.unpack_from("<H", member, -14)[
        0
    ] != 388 + 3 * (team - 470):
        raise ValueError("Unexpected Hearthome starter")
    if team in PASTORIA_TEAMS and struct.unpack_from("<H", member, -14)[
        0
    ] != 389 + 3 * (team - 473):
        raise ValueError("Unexpected Pastoria starter")
    if team in CANALAVE_TEAMS and struct.unpack_from("<H", member, -14)[
        0
    ] != 389 + 3 * (team - 476):
        raise ValueError("Unexpected Canalave starter")
    return starter_member(member, species, level, learnsets)


def starter_member(member, species, level, learnsets):
    moves = [
        move
        for move, learned in struct.iter_unpack("<HH", learnsets[species])
        if learned <= level
    ][-4:]
    if not moves:
        raise ValueError("Missing Sinnoh starter moves")
    result = bytearray(member)
    struct.pack_into("<H", result, -14, species)
    struct.pack_into("<4H", result, -8, *moves, *([0] * (4 - len(moves))))
    return bytes(result)


def scan_portrait(picture):
    parts = bytearray(16384)
    # Griseous Platinum's static front layout uses the placeholder's single
    # 80x80 cell on a scanned 256x128 texture. Each byte holds two pixels.
    pos = 0
    for left, top, width, height in (
        (0, 0, 64, 64),
        (64, 0, 16, 64),
        (0, 64, 32, 16),
        (32, 64, 32, 16),
        (64, 64, 16, 16),
    ):
        for y in range(top, top + height, 8):
            for x in range(left, left + width, 8):
                for row in range(8):
                    offset = (y + row) * 128 + x // 2
                    parts[offset : offset + 4] = picture[pos : pos + 4]
                    pos += 4
    return parts


def portrait_files(template, picture):
    from tools.port.banner3d.bnr import lz11, unlz11

    result = list(template)
    still, parts = (bytearray(unlz11(f)) for f in template[:2])
    if (len(picture), len(still), len(parts), len(template[7])) != (
        3232,
        3248,
        16448,
        72,
    ):
        raise ValueError("Unexpected trainer sprite dimensions")
    still[48:] = picture[:3200]
    parts[48:16432] = scan_portrait(picture)
    result[0] = lz11(bytes(still))
    result[1] = lz11(bytes(parts))
    result[7] = template[7][:40] + picture[3200:]
    return result


def install_portraits(rom, archive, trdata, system):
    from tools.nds.build_patch import blz_decompress, extract_autoloads

    # Check the actual BB2 resource table before using the unused class.
    address = 0x0221C418
    _, _, segments = extract_autoloads(blz_decompress(bytes(rom.arm9)))
    (segment,) = [s for s in segments if s[0] <= address < s[0] + len(s[1])]
    slots = struct.unpack_from("<512H", segment[1], address - segment[0])
    fronts = pak.load_narc(rom, "a/0/7/1")
    titles = {}
    articles = {}
    portraits = FIELD_SLOTS | FRONTIER_SLOTS
    classes = CLASSES | {k: v[0] for k, v in FRONTIER_SLOTS.items()}
    if portraits.keys() != set(FIELD_PORTRAITS + FRONTIER_PORTRAITS) or len(
        set(portraits.values())
    ) != len(portraits):
        raise ValueError("Reforged field portraits and native slots disagree")
    names = archive.read("messages/619.bin")
    indefinite = archive.read("messages/620.bin")
    field = [
        (
            source,
            slot,
            dialogue(message_words(names, source)),
            dialogue(message_words(indefinite, source)),
        )
        for source, (_, slot) in portraits.items()
    ]
    for source, slot, title, article in (
        *field,
        (63, 188, "Pokémon Trainer", "a Pokémon Trainer"),
        (72, 253, "Commander", "a Commander"),
        (73, 314, "Galactic", "a Galactic"),
        (86, 162, "Galactic Boss", "Galactic Boss"),
        (87, 286, "Commander", "a Commander"),
        (88, 165, "Commander", "a Commander"),
        (89, 282, "Galactic", "a Galactic"),
        (90, 273, "Pokémon Trainer", "a Pokémon Trainer"),
        (91, 264, "Pokémon Trainer", "a Pokémon Trainer"),
        (92, 206, "Pokémon Trainer", "a Pokémon Trainer"),
        (93, 260, "Pokémon Trainer", "a Pokémon Trainer"),
        (94, 197, "Pokémon Trainer", "a Pokémon Trainer"),
        (96, 257, "Pokémon Trainer", "a Pokémon Trainer"),
        (74, 213, "Leader", "Leader"),
        (65, 169, "Elite Four", "Elite Four"),
        (66, 170, "Elite Four", "Elite Four"),
        (67, 171, "Elite Four", "Elite Four"),
        (68, 172, "Elite Four", "Elite Four"),
        (69, 173, "Champion", "Champion"),
        (79, 168, "Leader", "Leader"),
        (78, 167, "Leader", "Leader"),
        (77, 166, "Leader", "Leader"),
        (76, 164, "Leader", "Leader"),
        (64, 161, "Leader", "Leader"),
        (75, 163, "Leader", "Leader"),
        (62, 298, "Leader", "Leader"),
    ):
        cls = classes[source]
        if (
            cls in titles
            or slots[cls] != slot
            or slots.count(slot) != 1
            or any(
                len(t) > 16 and (t[1] | ((t[16] >> 1 & 3) << 8)) == cls for t in trdata
            )
        ):
            raise ValueError(f"Sinnoh would replace an existing trainer class {cls}")
        # Keep the tournament classes and their personal titles intact.
        native = {
            62: 167,
            74: 168,
            77: 169,
            76: 170,
            75: 171,
            64: 172,
            78: 173,
            79: 174,
        }.get(source)
        if native is not None:
            first = slots[native] * 8
            front = fronts[first : first + 8]
        else:
            front = portrait_files(
                fronts[160:168], archive.read(f"trainers/front-{source}.bin")
            )
        fronts[slot * 8 : (slot + 1) * 8] = front
        titles[cls] = title
        articles[cls] = article
    pak.save_narc(rom, "a/0/7/1", fronts)
    system[383] = patch_gen5_dialogue_table(system[383], titles)
    system[485] = patch_gen5_dialogue_table(system[485], articles)


def load_unwritten_sinnoh_overrides():
    path = Path(__file__).resolve().parents[2] / "data/unwritten/sinnoh_trainers.json"
    if not path.is_file():
        return {}
    doc = json.loads(path.read_text(encoding="utf-8"))
    out = {}
    for key in ("gym_leaders", "team_galactic", "league", "rematches"):
        for row in doc.get(key, ()):
            out[int(row["old_id"])] = row
    return out


def encode_unwritten_sinnoh_override(base_meta, spec, tid, lookup, personal, moves_narc):
    """Compile a handcrafted data/unwritten/sinnoh_trainers.json boss with full Gen 1-9 & TR3D support."""
    hdr, party = encode_trainer(
        base_meta,
        {
            "id": tid,
            "pokemon": spec["pokemon"],
            "format_flag": 3,
            "money": base_meta[17],
            "ai_flags": 7,
        },
        lookup,
        personal,
    )
    meta = bytearray(base_meta)
    meta[0], meta[3] = hdr[0], hdr[3]
    meta[12:16] = hdr[12:16]
    mons = spec["pokemon"]
    lv_ref = max(int(m["level"]) for m in mons)
    team_moves_nk = {norm_key(mv) for m in mons for mv in m.get("moves", ())}
    tier = classify_trainer_tier(tid, {"role": spec.get("role", "gym_leader")}, lv_ref)
    profile = bytearray()
    for diff in (0, 1, 2):
        for k in range(6):
            if k < len(mons):
                m = mons[k]
                sid = lookup.rom_species(m["species"])
                fm = int(m.get("form", 0))
                mv_ids = [lookup.move_id(mv) for mv in m.get("moves", ())]
                it_nk = norm_key(m.get("item") or "")
                ab_nk = norm_key(m.get("ability") or "")
                profile.extend(
                    compute_trainer_slot_spread(
                        rom_species=sid,
                        form=fm,
                        move_ids=mv_ids,
                        item_nk=it_nk,
                        team_moves_nk=team_moves_nk,
                        lut=lookup,
                        n016=personal,
                        n021=moves_narc,
                        tier=tier,
                        diff=diff,
                        lv_ref=lv_ref,
                        is_ace=(k == len(mons) - 1),
                        is_shiny=False,
                        slot_lv=int(m["level"]),
                        zone_off=0,
                        ability_nk=ab_nk,
                    )
                )
            else:
                profile.extend(bytes(16))
    return bytes(meta), party, bytes(profile)


def add_trainers(rom, archive, data):
    from ndspy.narc import NARC
    from tools.unwritten import sinnoh_backs

    sinnoh_backs.install(rom, archive, pak, CLASSES)
    unwritten_overrides = load_unwritten_sinnoh_overrides()
    lookup = BB2Lookup(rom) if unwritten_overrides else None
    personal = NARC(rom.getFileByName("a/0/1/6")) if unwritten_overrides else None
    moves_narc = NARC(rom.getFileByName("a/0/2/1")) if unwritten_overrides else None

    headers, parties = [
        NARC(archive.read(f"trainers/{name}.narc")).files
        for name in ("trdata", "trpoke")
    ]
    if len(headers) != 4 * BLOCK or len(parties) != 4 * BLOCK:
        raise ValueError("Unexpected Reforged trainer bank size")
    names = archive.read("messages/618.bin")
    ids = {
        o[5] - 2999
        for event in data["events"]
        for o in event["objects"]
        if o[3] in TRAINER_TYPES
        and (o[4] in (0, 421, 448, 509, 567, 655) or trainer_hours(o[4]))
        and 3000 <= o[5] < 3000 + BLOCK - 1
    }
    ids.update(STORY_TEAMS)
    learnsets = pak.load_narc(rom, "a/0/1/8")
    trdata = pak.load_narc(rom, "a/0/9/1")
    trpoke = pak.load_narc(rom, "a/0/9/2")
    footer = bytearray(trpoke.pop())
    count = len(trpoke)
    if (
        len(trdata) != count
        or count > UNWRITTEN_SINNOH_TRAINER_BASE
        or footer[:16] != struct.pack("<4sHHII", b"TR3D", 1, count, 288, 0)
        or len(footer) != 16 + count * 288
    ):
        raise ValueError("Invalid pre-Sinnoh trainer bank")
    system = pak.load_narc(rom, "a/0/0/2")
    install_portraits(rom, archive, trdata, system)
    index = bytearray(pak.load_narc(rom, "a/0/9/0")[0])
    table = bytearray(pak.load_narc(rom, "a/0/8/9")[0])
    if (
        len(table) != 4 * struct.unpack_from("<H", system[381], 2)[0]
        or len(index) != 2 * count
    ):
        raise ValueError("Trainer messages and offsets do not match")
    bank = archive.read("messages/617.bin")
    rows = {}
    for i, (tid, kind) in enumerate(
        struct.iter_unpack("<HH", archive.read("trainers/table.bin"))
    ):
        if kind <= 10:
            rows[tid, kind] = i
    speeches = {}
    labels = {}
    trainers = {}
    for old in sorted(ids):
        source = old + BLOCK
        header = headers[source]
        if not header or header[16] not in (0, 2) or header[1] not in CLASSES:
            continue
        # Preserve gaps so a newly supported trainer never shifts existing wins.
        tid = UNWRITTEN_SINNOH_TRAINER_BASE + old - 1
        gap = tid - len(trdata)
        trdata.extend([trdata[0]] * gap)
        trpoke.extend([trpoke[0]] * gap)
        footer.extend(bytes(gap * 288))
        index.extend(struct.pack("<H", len(table)) * gap)
        index.extend(struct.pack("<H", len(table)))
        kinds = (
            ()
            if old in PILLAR_TEAMS
            or old in FRONTIER_TEAMS
            or old in AIDE_TEAMS
            or old in WAREHOUSE_TEAMS
            or old in ESCORTS
            else (1,)
            if old in STORY_TEAMS
            else range(3, 11)
            if header[16] == 2
            else range(3)
        )
        for kind in kinds:
            speeches[len(table) // 4] = dialogue(message_words(bank, rows[old, kind]))
            table.extend(struct.pack("<HH", tid, kind))
        labels[tid] = (
            "Barry" if old in RIVAL_TEAMS else trainer_name(message_words(names, old))
        )
        if old in WAREHOUSE_TEAMS or old in AIDE_TEAMS:
            labels[tid] = "Dawn"
        trainers[old + 2999] = tid
        if header[16] == 2:
            trainers[old + 4999] = tid
        meta, party, profile = convert_party(header, parties[source], old)
        if old in unwritten_overrides:
            meta, party, profile = encode_unwritten_sinnoh_override(
                meta, unwritten_overrides[old], tid, lookup, personal, moves_narc
            )
        elif old in RIVAL_TEAMS:
            party = rival_party(old, party, learnsets)
        elif old in WAREHOUSE_TEAMS:
            if len(party) != 54 or struct.unpack_from("<HH", party, -16) != (
                27,
                (394, 388, 391)[(old - 621) % 3],
            ):
                raise ValueError("Unexpected Veilstone partner")
            party = starter_member(party, WAREHOUSE_TEAMS[old][0], 27, learnsets)
        elif old in AIDE_TEAMS:
            if len(party) != 18 or struct.unpack_from("<HH", party, 2) != (
                13,
                387 + (old - 613) % 3 * 3,
            ):
                raise ValueError("Unexpected Jubilife partner")
            party = starter_member(party, AIDE_TEAMS[old][0], 13, learnsets)
        trdata.append(meta)
        trpoke.append(party)
        footer.extend(profile)
    struct.pack_into("<H", footer, 6, len(trpoke))
    if len(table) > 0xFFFF or len(index) != 2 * len(trpoke):
        raise ValueError("Sinnoh trainer offsets exceed native bounds")
    pak.save_narc(rom, "a/0/8/9", [bytes(table)])
    system[381] = patch_gen5_dialogue_table(system[381], speeches)
    system[382] = patch_gen5_dialogue_table(system[382], labels)
    pak.save_narc(rom, "a/0/0/2", system)
    pak.save_narc(rom, "a/0/9/0", [bytes(index)])
    pak.save_narc(rom, "a/0/9/1", trdata)
    pak.save_narc(rom, "a/0/9/2", trpoke + [bytes(footer)])
    return trainers
