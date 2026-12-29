"""Assemble Kanto from local Heartfelt Gold maps after both Unova eras are packed."""

from __future__ import annotations

import collections
from bisect import bisect_left
import hashlib
import json
import struct
from itertools import groupby
from pathlib import Path
from typing import NamedTuple

import ndspy.narc
import ndspy.rom

from tools.vol3 import hgss_to_bw2_map as hg
from tools.vol3 import kanto as story
from tools.vol3.apply_heartfelt_maps import find_heartfelt_gold_rom
from tools.vol3.vol3_layout import VOL3_KANTO_ZONE_BASE, VOL3_KANTO_ZONE_COUNT

ROOT = Path(__file__).resolve().parents[2]
ROM_SHA256 = "9483b74b21d8771b0442cd2d3bb2cc176789c4902d42139b8763a796eb14f1a2"
TOWNS = {
    49: "Pallet Town",
    50: "Viridian City",
    51: "Pewter City",
    52: "Cerulean City",
    53: "Lavender Town",
    54: "Vermilion City",
    55: "Celadon City",
    56: "Fuchsia City",
    57: "Cinnabar Island",
    59: "Saffron City",
}
OUTDOORS = {
    **{i: f"Route {i - 8}" for i in range(9, 27)},
    27: "Route 22",
    28: "Route 24",
    29: "Route 25",
    **TOWNS,
    91: "Route 19",
    92: "Route 20",
    93: "Route 21",
    388: "Route 10",
    414: "Route 2",
    422: "Route 16",
}
COAST = {620: "Western Channel", 621: "Seafoam Islands"}
GYMS = dict(zip((473, 427, 365, 395, 480, 410, 457, 496), story.KANTO_GYMS, strict=True))
POSTGAME_DOORS = {
    **{i: "The Gym Leaders are helping\nat the shelter in Viridian." for i in GYMS if i != 496},
    145: "The League has closed Cerulean\nCave. The rescue team is still[SCROLL]searching for missing Trainers.",
    398: "The dojo is a first aid station\nuntil the League gives us the[SCROLL]all clear.",
    404: "The Magnet Train is reserved\nfor emergency crews.",
    471: "The museum staff are treating\ninjured Pokémon. No visitors.",
    479: "Pal Park is looking after\ndisplaced Pokémon. Please give[SCROLL]them some quiet.",
    307: "The port is closed. The S.S.\nAqua is carrying relief supplies.",
}
STORY_DOORS = {496, 467, 402}
LANDMARKS = {
    106: "Diglett's Cave",
    107: "Mt. Moon",
    108: "Rock Tunnel",
    145: "Cerulean Cave",
    146: "Seafoam Islands",
    147: "Viridian Forest",
    402: "Silph Co.",
    467: "Power Plant",
    532: "Underground Path",
    404: "Magnet Train",
    471: "Pewter Museum",
    505: "Oak's Lab",
}
SHIP = (307, 308, 309, 310, 311, 328, 329)
LIFTS = {
    442: (370, 371, 372, 373, 374, 375),
    443: (376, 378, 379),
    444: (377, 379),
    445: (402, 403),
}
def _load_kanto_encounters():
    path = ROOT / "data" / "vol3" / "kanto_encounters.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    by_map = {int(r["map_id"]): r for r in doc["routes"]}
    grottos = {int(k): v for k, v in doc["grottos"].items()}
    return by_map, grottos


_KANTO_ENC_BY_MAP, GROTTOS = _load_kanto_encounters()
LANDMARKS.update(
    {
        109: "Pal Park",
        479: "Pal Park",
        398: "Fighting Dojo",
        403: "Silph Co.",
        450: "Cerulean Cave",
        451: "Cerulean Cave",
        **dict.fromkeys(range(453, 457), "Seafoam Islands"),
        448: "Mt. Moon",
        449: "Mt. Moon Square",
        513: "Mt. Moon Square",
        452: "Rock Tunnel",
        **dict.fromkeys(SHIP, "S.S. Aqua"),
        **dict.fromkeys(range(370, 376), "Celadon Dept. Store"),
        **dict.fromkeys(range(376, 381), "Celadon Condos"),
        **dict.fromkeys(LIFTS, "Elevator"),
        **dict.fromkeys(GROTTOS, "Hidden Grotto"),
    }
)
PLACES = list(
    dict.fromkeys([*OUTDOORS.values(), *COAST.values(), *LANDMARKS.values(), "Poke Mart", "Pokemon Center"])
)
# Keep the save IDs independent of the order in which doors are discovered.
INTERIORS = (
    106,
    107,
    108,
    145,
    146,
    147,
    358,
    359,
    360,
    361,
    362,
    363,
    364,
    365,
    370,
    371,
    372,
    373,
    374,
    375,
    376,
    377,
    382,
    383,
    386,
    387,
    389,
    390,
    391,
    392,
    393,
    394,
    395,
    398,
    399,
    400,
    402,
    404,
    405,
    407,
    408,
    409,
    410,
    415,
    417,
    418,
    419,
    420,
    421,
    423,
    424,
    425,
    426,
    427,
    428,
    429,
    430,
    431,
    432,
    433,
    434,
    435,
    436,
    437,
    438,
    439,
    440,
    448,
    449,
    450,
    451,
    452,
    453,
    454,
    455,
    456,
    457,
    466,
    467,
    469,
    470,
    471,
    472,
    473,
    474,
    475,
    476,
    477,
    478,
    479,
    480,
    481,
    482,
    483,
    484,
    485,
    493,
    494,
    495,
    496,
    497,
    498,
    499,
    500,
    501,
    502,
    503,
    504,
    505,
    506,
    507,
    508,
    509,
    511,
    512,
    517,
    518,
    520,
    527,
    532,
    533,
    537,
    109,
    *SHIP,
    378,
    379,
    380,
    403,
    *LIFTS,
    513,
    *GROTTOS,
)
# The two extra coastal areas were added after the original interiors in the save layout.
ZONE = {i: VOL3_KANTO_ZONE_BASE + n for n, i in enumerate((*OUTDOORS, *INTERIORS, *COAST))}
if len(ZONE) != VOL3_KANTO_ZONE_COUNT:
    raise ValueError("Unexpected Kanto zone allocation")
OUTDOORS.update(COAST)
OPEN_MART = struct.pack("<3H", 0x149, 255, 0x8020)
DIRECTIONS = ((0, -1), (0, 1), (-1, 0), (1, 0))


def check_challenger(trainer):
    if trainer["trainer_class"] not in TRAINER_CLASSES:
        raise ValueError(f"Unknown trainer class for {trainer['name']}")
    story._validate_gen5_line_budget(trainer["prompt"], trainer["name"])


def interior_cast(trainers):
    rooms = json.loads((ROOT / "data/vol3/kanto_interiors.json").read_text())
    residents = {int(k): v for k, v in rooms.items()}
    occupied = set(GROTTOS) | set(LIFTS)
    for trainer in trainers:
        i = trainer["map"]
        if i not in ZONE:
            raise ValueError(f"Unknown Kanto map for {trainer['name']}")
        check_challenger(trainer)
        occupied.add(i)
    for i, actors in residents.items():
        if i not in INTERIORS or not actors:
            raise ValueError(f"Invalid Kanto interior {i}")
        for actor in actors:
            if actor.get("service") not in (None, "shop", "pc"):
                raise ValueError(f"Invalid Kanto service in {i}")
            story._validate_gen5_line_budget(actor["text"], f"Kanto interior {i}")
    if missing := set(INTERIORS) - residents.keys() - occupied:
        raise ValueError(f"Empty Kanto interiors: {sorted(missing)}")
    return residents


def sources():
    rom = find_heartfelt_gold_rom()
    if not rom:
        return None
    with rom.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != ROM_SHA256:
            raise ValueError("Kanto needs the verified Heartfelt Gold 1.0.15 reference")
    return rom


def archive(rom, key):
    return ndspy.narc.NARC(rom.getFileByName("a/" + "/".join(key))).files


class Chunk(NamedTuple):
    zone: int
    model: bytes
    tiles: bytes
    heights: bytes
    buildings: bytes


class Reference:
    def __init__(self, rom):
        self.rom = ndspy.rom.NintendoDSRom.fromFile(rom)
        self.events = archive(self.rom, "032")
        self.matrices = archive(self.rom, "041")
        self.models = archive(self.rom, "065")
        self.textures = archive(self.rom, "044")
        self.areas = archive(self.rom, "042")
        self.props = [archive(self.rom, key) for key in ("148", "040")]
        # Heartfelt Gold moved map headers out of ARM9 and added maps after 539.
        self.headers = archive(self.rom, "050")

    def header(self, i):
        return struct.unpack("<BBH7H6B", self.headers[i])

    def entities(self, i):
        raw = self.events[self.header(i)[9]]
        p = 4 + struct.unpack_from("<I", raw)[0] * 20
        count = struct.unpack_from("<I", raw, p)[0]
        actors = list(struct.iter_unpack("<14Hi", raw[p + 4 : p + 4 + count * 32]))
        p += 4 + count * 32
        count = struct.unpack_from("<I", raw, p)[0]
        doors = list(struct.iter_unpack("<4HI", raw[p + 4 : p + 4 + count * 12]))
        return actors, doors

    def chunks(self, matrix, zone=None, bank=None):
        raw = self.matrices[matrix]
        w, h, headers, heights, n = raw[:5]
        start = 5 + n + w * h * (headers * 2 + heights)
        result = {}
        for j, (idx,) in enumerate(struct.iter_unpack("<H", raw[start : start + w * h * 2])):
            if idx == 65535:
                continue
            i = zone
            if i is None:
                i = struct.unpack_from("<H", raw, 5 + n + 2 * j)[0]
                if i not in OUTDOORS or self.header(i)[1] != bank:
                    continue
            d = self.models[idx]
            p, b, t, k = struct.unpack_from("<4I", d)
            off = len(d) - k - t
            if d[off : off + 4] != b"BMD0" or p != 2048:
                raise ValueError(f"Invalid map chunk {idx}")
            result[j % w, j // w] = Chunk(
                i, d[off : off + t], d[off - b - p : off - b], d[off + t :], d[off - b : off]
            )
        return result

    def materials(self, result, area, donor):
        tex = self.textures[area]
        if donor is None:
            return tex
        target, src = hg.read_nitro_tex_set(tex), hg.read_nitro_tex_set(self.textures[donor])
        for c in result.values():
            missing = hg.verify_nsbmd_textures(c.model, tex)
            hg.merge_nitro_tex_set(
                target, src, req_textures=missing.missing_textures, req_palettes=missing.missing_palettes
            )
        return hg.write_nitro_tex_set(target)

    def outdoor(self, bank):
        chunks = self.chunks(0, bank=bank)
        return chunks, self.materials(chunks, bank, 18 if bank == 10 else None), 1

    def indoor(self, i):
        area, matrix = self.header(i)[1:4:2]
        result = self.chunks(matrix, zone=i)
        donor = 39 if i == 383 else 27 if i in (437, 479) or i in LIFTS else None
        tex = self.materials(result, area, donor)
        return result, tex, self.areas[area][6]


def props(models, ids):
    textures = hg.NitroTexSet()
    records = []
    for mid in sorted(ids):
        raw = bytes(models[mid])
        src = hg.read_nitro_tex_set(raw)
        tex, pal = hg.extract_bmd0_material_bindings(raw)
        renames = hg.merge_nitro_tex_set(
            textures,
            src,
            req_textures=tex,
            req_palettes=pal,
            pal_byte_sizes=hg.compute_bmd0_palette_sizes(raw, src),
            rename_prefix=f"b{mid}",
            allow_rename=True,
        )
        records.append((mid, hg.rename_bmd0_material_bindings(hg.strip_bmd0_tex0(raw), *renames)))
    return hg.append_models_to_prop_bundle(b"AB\0\0", records), hg.write_nitro_tex_set(textures)


def _load_kanto_legendaries():
    from tools.vol3 import placements

    by_map = collections.defaultdict(list)
    for site in placements.load().get("kanto_postgame", ()):
        by_map[int(site["map"])].append(site)
    return dict(by_map)


def follower_models(rom):
    """Match bb2_follower_get_sprite_index for base forms, including preceding alternate sprites."""
    from tools.nds.build_patch import blz_decompress, extract_autoloads
    from tools.vol3.placements import species

    _, _, segments = extract_autoloads(blz_decompress(rom.arm9))
    base = 0x021FD080
    data = next(blob for addr, blob, *_ in segments if addr == base)
    masks = struct.unpack_from("<34I", data, 0x0220FE74 - base)
    forms = struct.unpack_from("<238H", data, 0x0220FC98 - base)
    legend_names = [n for sites in _load_kanto_legendaries().values() for s in sites for n in s["captures"]]
    models = {}
    for name in (*GROTTOS.values(), "Clefairy", *legend_names):
        sid = species(name)
        word, bit = divmod(sid, 32)
        if not masks[word] & (1 << bit):
            raise ValueError(f"Missing overworld sprite for {name}")
        before = sum(m.bit_count() for m in masks[:word]) + (masks[word] & ((1 << bit) - 1)).bit_count()
        models[name] = 0xE000 | ((before + bisect_left(forms, sid << 5)) << 1)
    return models


class Region:
    def __init__(self, rom, source, places, bgm):
        self.rom = rom
        self.ref = source
        self.bgm = bgm
        self.places = places
        self.sprites = follower_models(rom)
        self.kanto_legendaries = _load_kanto_legendaries()
        self.map_ids = {}
        self.files = {
            key: list(archive(rom, key))
            for key in ("127", "008", "009", "012", "014", "056", "003", "126", "225", "174", "226", "175")
        }
        self.headers = bytearray(self.files["012"][0])
        self.areas = bytearray(rom.getFileByName("a/0/1/3"))
        self.links = {}
        self.grids = {}
        self.doors = {}
        self.actors = {}
        self.parents = {i: i for i in OUTDOORS}
        self.bundles = {}
        self.area_ids = {}
        self.slides = {}
        self.fly = {}
        self.blockers = set()
        self.rooms = {i: self.ref.indoor(i) for i in INTERIORS}
        self.resources = {}
        for chunks, tex, field in self.rooms.values():
            self.resources.setdefault((field, bytes(tex)), set()).update(
                r.model_id for c in chunks.values() for r in hg.parse_hgss_bld(c.buildings)
            )
        for i in ZONE:
            self.actors[i], self.doors[i] = self.ref.entities(i)
        # The SS Aqua has one gangway shared by both ports. Olivine uses its existing pier.
        self.doors[307][0] = self.doors[307].pop()
        self.doors[387][1] = (23, 17, 307, 0, 0)
        # The night event reuses the two normal ladders. Its source warps are off the floor.
        for j in range(2):
            self.doors[448][4 + j] = (*self.doors[448][1 + j][:2], 513, j, 0)
        self.doors[479].append((7, 4, 109, 0, 0))
        self.doors[109] = [(x, z, 479, 1, y) for x, z, _, _, y in self.doors[109]]
        for i, floors in LIFTS.items():
            x, z, *_ = self.doors[i][0]
            self.doors[i] = [
                (x, z, floor, next(j for j, door in enumerate(self.doors[floor]) if door[2] == i), 0)
                for floor in floors
            ]
        for i, doors in self.doors.items():
            for x, z, d, j, _ in doors:
                if d != 299 and (d not in ZONE or j >= len(self.doors[d])):
                    raise ValueError(f"Unmapped Kanto exit {i} at {x},{z} to {d}:{j}")
        for i in self.parents.copy():
            self.inherit(i, i)

    def inherit(self, i, parent):
        for _, _, d, _, _ in self.doors[i]:
            if d in INTERIORS and d not in self.parents:
                self.parents[d] = parent
                self.inherit(d, parent)

    def add(self, key, blob):
        self.files[key].append(blob)
        return len(self.files[key]) - 1

    def terrain(self, group, exterior):
        chunks, tex, field = group
        w = max(x for x, y in chunks) + 1
        h = max(y for x, y in chunks) + 1
        assert w * h <= 900
        maps, zones = [0xFFFFFFFF] * (w * h), [0xFFFFFFFF] * (w * h)
        objects = {pos: hg.parse_hgss_bld(c.buildings) for pos, c in chunks.items()}
        ids = (
            frozenset(r.model_id for rows in objects.values() for r in rows)
            if exterior
            else frozenset(self.resources[field, bytes(tex)])
        )
        if ids and (field, ids) not in self.bundles:
            models, images = props(self.ref.props[field], ids)
            bundle = self.add("225" if field else "226", models)
            if bundle != self.add("174" if field else "175", images):
                raise ValueError("Prop and texture banks out of sync")
            self.bundles[field, ids] = bundle
        pb = self.bundles.get((field, ids), 0)
        key = (field, pb, bytes(tex), exterior)
        if key not in self.area_ids:
            self.area_ids[key] = len(self.areas) // 10
            self.areas.extend(
                struct.pack(
                    "<HH6B", pb, self.add("014", tex), 255, 255, field, 140 if exterior else 132, 1 - field, 0
                )
            )
        aid = self.area_ids[key]
        if aid >= 1280:
            raise ValueError("Kanto exceeds the native AreaData limit")
        for (x, y), c in chunks.items():
            model = hg.strip_bmd0_tex0(c.model)
            # The portal stage mesh sits twelve tiles above its zero-height collision plane.
            if self.ref.header(c.zone)[3] == 301:
                model = hg.shift_bmd0_y(model, -192)
            if not hg.verify_nsbmd_textures(model, tex).ok:
                raise ValueError(f"Missing textures for {c.zone} ({x},{y})")
            heights = hg.parse_hgss_bdhc(c.heights)
            grid = bytearray(hg.translate_per_to_bw2_sec1(hg.parse_hgss_per(c.tiles), heights))
            for px, pz, d, _, _ in self.doors[c.zone]:
                if (px // 32, pz // 32) == (x, y) and (d in ZONE or d == 299):
                    struct.pack_into("<I", grid, 8 + 8 * (pz % 32 * 32 + px % 32), 0x00800000)
            self.grids[c.zone, x, y] = grid, heights, c.tiles
            data = hg.pack_bw2_props([hg.hgss_bld_to_bw2_prop(r, r.model_id) for r in objects[x, y]])
            # Multiple portals share the same cavern geometry but use separate zone events.
            chunk = hg.pack_bw2_wb_chunk(model, grid, props=data, strip_embedded_tex=False)
            digest = hashlib.sha256(chunk).digest()
            if digest not in self.map_ids:
                self.map_ids[digest] = self.add("008", chunk)
            maps[y * w + x] = self.map_ids[digest]
            zones[y * w + x] = ZONE[c.zone]
            self.links[c.zone] = aid, len(self.files["009"])
        self.add("009", struct.pack(f"<4H{2 * w * h}I", 1, 0, w, h, *maps, *zones))

    def tile(self, i, x, y):
        chunk = self.grids.get((i, x // 32, y // 32))
        if not chunk:
            return None
        grid, heights, raw = chunk
        j = y % 32 * 32 + x % 32
        flags = struct.unpack_from("<I", grid, 8 + 8 * j)[0]
        return flags, round(heights[y % 32][x % 32].y_world), raw[2 * j]

    def build(self, trainers):
        self.residents = interior_cast(trainers)
        self.trainers = collections.defaultdict(list)
        for trainer in trainers:
            self.trainers[trainer["map"]].append(trainer)
        if (ZONE[18], ZONE[27], ZONE[50], ZONE[59]) != (
            story.ZONE_ROUTE_10, story.ZONE_ROUTE_22, story.ZONE_VIRIDIAN, story.ZONE_SAFFRON_CITY
        ):
            raise ValueError("Kanto story landings changed")
        for bank in sorted({self.ref.header(i)[1] for i in OUTDOORS}):
            self.terrain(self.ref.outdoor(bank), True)
        for i in INTERIORS:
            self.terrain(self.rooms[i], False)
        for i in ZONE:
            self.zone(i)
        self.olivine()
        self.check_paths(during_story=True)
        self.check_paths()
        self.files["012"][0] = bytes(self.headers)
        for key, files in self.files.items():
            narc = ndspy.narc.NARC()
            narc.files = files
            self.rom.setFileByName("a/" + "/".join(key), narc.save())
        self.rom.setFileByName("a/0/1/3", bytes(self.areas))
        town_map(self)
        return {
            "zones": len(ZONE),
            "outdoors": len(OUTDOORS),
            "chunks": len(self.grids),
            "unique_chunks": len(self.map_ids),
            "interiors": len(INTERIORS),
            "door_links": sum(map(len, self.doors.values())),
            "trainers": len(trainers),
            "residents": sum(map(len, self.residents.values())),
        }

    def check_paths(self, *, during_story=False):
        """Check both the Act III path with Surf and the fully open region."""
        cells = {(self.links[i][1], x, z): i for i, x, z in self.grids}
        rev = {zone: i for i, zone in ZONE.items()}
        doors = collections.defaultdict(list)
        for i in ZONE:
            for x, z, d, j, _ in self.doors[i]:
                if d in ZONE:
                    doors[i, x, z].append((d, j))
        for target in {pair for choices in doors.values() for pair in choices}:
            zone, u, v, _ = self.landing(*target)
            if (rev[zone], u, v) in self.blockers:
                raise ValueError(f"Occupied door landing in Kanto zone {zone} at {u},{v}")
        closed = STORY_DOORS | POSTGAME_DOORS.keys() if during_story else set()
        seen = {(27, 937, 266)}
        queue = collections.deque(seen)
        while queue:
            i, x, z = queue.popleft()
            for dx, dz in DIRECTIONS:
                a, b = x + dx, z + dz
                neighbor = cells.get((self.links[i][1], a // 32, b // 32))
                pos = neighbor, a, b
                if neighbor is None or pos in seen or pos in self.blockers:
                    continue
                flags = self.tile(*pos)[0]
                if flags & 0x10000 and flags & 255 not in range(0x72, 0x76):
                    continue
                if pos in doors:
                    for target in doors[pos]:
                        if target[0] in closed:
                            continue
                        zone, u, v, _ = self.landing(*target)
                        arrival = rev[zone], u, v
                        if arrival not in seen:
                            seen.add(arrival)
                            queue.append(arrival)
                    continue
                pos = self.slides.get(pos, pos)
                if pos not in seen and pos not in self.blockers:
                    seen.add(pos)
                    queue.append(pos)
        # Adjacent trigger tiles can share a destination. At least one must be approachable.
        exits = {(i, d, j) for (i, x, z), targets in doors.items() for d, j in targets}
        for (i, x, z), targets in doors.items():
            if any((i, x + dx, z + dz) in seen for dx, dz in DIRECTIONS):
                exits.difference_update((i, d, j) for d, j in targets)
        if during_story:
            missed = {d for i, d, j in exits if i in OUTDOORS and d in STORY_DOORS}
            entrances = {d for (i, x, z), targets in doors.items() if i in OUTDOORS for d, _ in targets}
            if missed or STORY_DOORS - entrances:
                raise ValueError(f"Unreachable Act III destinations: {missed | (STORY_DOORS - entrances)}")
            return
        if exits:
            raise ValueError(f"Unreachable Kanto exits: {sorted(exits)}")
        missing = set(ZONE) - {i for i, _, _ in seen}
        missing.update(i for i, (x, z) in self.fly.items() if (i, x, z) not in seen)
        unreachable = []
        for i, x, z in sorted(self.blockers):
            if self.tile(i, x, z)[0] & 0x30000 or (i, x, z) in doors:
                unreachable.append((i, x, z, "floor"))
                continue
            for dx, dz in DIRECTIONS:
                u, v = x + dx, z + dz
                near = self.tile(i, u, v)
                if near and near[0] & 255 == 0xD4:
                    u, v = u + dx, v + dz
                if (i, u, v) in seen:
                    break
            else:
                unreachable.append((i, x, z, "isolated"))
        if unreachable or missing:
            raise ValueError(f"Disconnected from Route 22: characters {unreachable}, maps {sorted(missing)}")

    def leader(self, i):
        sprite = 368 + (365, 410, 427, 395, 480, 473, 457, 496).index(i)
        return next(a[-3:-1] for a in self.actors[i] if a[1] == sprite)

    def landing(self, i, j):
        x, z, *_ = self.doors[i][j]
        tile = self.tile(i, x, z)
        direction = {0x69: 1, 0x65: 0, 0x6E: 1, 0x6F: 0, 0x6D: 3, 0x6C: 2}.get(tile[2], 1)
        for face in dict.fromkeys([direction, 1, 0, 2, 3]):
            dx, dz = DIRECTIONS[face]
            ax, az = x + dx, z + dz
            t = self.tile(i, ax, az)
            if t and not t[0] & 0x30000 and not any((ax, az) == d[:2] for d in self.doors[i]):
                return ZONE[i], ax, az, face
        raise ValueError(f"Unreachable exit {i}/{j} ({x},{z})")

    def zone(self, i):
        if len(self.headers) != ZONE[i] * story.ZONE_STRUCT.size:
            raise ValueError(f"Unexpected zone offset for {i}")
        outside = i in OUTDOORS
        parent = self.parents[i]
        area = self.ref.header(i)[1]
        name = LANDMARKS.get(i, OUTDOORS[parent])
        keys = ()
        if i in GYMS:
            gym = GYMS[i]
            name = gym.place
            keys = tuple(
                k for k in story.STRINGS if k.startswith(f"SHELTER_{gym.leader}_MATCH") or k == "SHELTER_REST_TEXT"
            )
        elif area == 26:
            name = "Pokemon Center"
            keys = ("SHELTER_NURSE_TEXT", "SHELTER_PC_TEXT")
        elif area == 27 and i not in (432, 518):
            name = "Poke Mart"
        scr = self.add("056", struct.pack("<Hxx", 0xFD13))
        self.add("056", bytes(4))
        txt = self.add("003", story._empty_text_bank())
        ent = self.add("126", struct.pack("<I8x", 4))
        zone = story.ZonePatch(self.files["056"], self.files["003"], self.files["126"], (scr, txt, ent), keys)
        h = list(story.ZONE_STRUCT.unpack_from(self.headers, (1031 if outside else 1206) * 48))
        h[2:7] = *self.links[i], scr, scr + 1, txt
        day, night = self.ref.header(i)[7:9]
        if day != night:
            raise ValueError(f"Kanto map {i} needs a time-based music override")
        h[7:11] = [self.bgm[day]] * 4
        h[12:15] = ent, ZONE[parent], self.places[name] | (1024 if outside else 0)
        h[16] &= ~story.ZONE_ENABLE_ESCAPE_ROPE
        h[17] = 65535
        if i in TOWNS:
            index = next((j for j, (_, _, d, _, _) in enumerate(self.doors[i]) if self.ref.header(d)[1] == 26), 0)
            _, x, z, _ = self.landing(i, index)
            h[19:22] = x, self.tile(i, x, z)[1] // 16, z
            self.fly[i] = (x, z)

            def visit(sb):
                sb.flag_set(story.FLAG_KANTO_MAP)
                sb.flag_set(0x3EC0 + list(TOWNS).index(i))
                sb.halt()

            zone.on_enter(visit)
        if outside or i == 109 or area in (70, 73, 82, 83, 103, 104):
            h[11] = self.add("127", encounters(i, area))
        else:
            h[11] = 65535
        notices = {}
        for _, _, door, _, _ in self.doors[i]:
            if door in POSTGAME_DOORS and door not in notices:
                notices[door] = message(zone, POSTGAME_DOORS[door])
            elif door == 467:
                notices[door] = message(zone, "Rockets guard the entrance.\nMeet Blue at Viridian Gym first.")
                recovery = message(zone, "Heal your Pokémon before\nfacing Team Rocket.")
            elif door == 402 and i in OUTDOORS and door not in notices:
                notices[door] = message(zone, "Silph is locked down. The power\nis out. Check the Power Plant[SCROLL]on Route 10.")
        if i in LIFTS:
            self.elevator(zone, i)
        for n, (x, z, d, j, _) in enumerate(() if i in LIFTS else self.doors[i]):
            if d == 513:
                continue
            dest = (story.ZONE_GATE, 27, 17, 2) if d == 299 else self.landing(d, j)

            retreat = self.landing(i, n)[3] if d in notices else None
            dance = message(zone, "Visit the Clefairy dance?") if i == 448 and d == 449 else None

            def transfer(sb, target=dest, door=d, index=j, festival=dance):
                sb.actors_pause()
                if festival is not None:
                    sb.confirm(festival, "ordinary")
                    sb.warp(*self.landing(513, index))
                    sb.label("ordinary")
                if door in notices or door == 496:
                    story._if_postgame(sb, "open")
                    if door == 496:
                        sb.warp(story.ZONE_SHELTER, *story.SHELTER_DOOR, story.DIR_UP)
                    else:
                        if door == 467:
                            sb.if_chapter(story.CMP_GE, story.CHAPTER_SAFFRON, "open")
                            sb.if_chapter(story.CMP_NE, story.CHAPTER_KANTO, "closed")
                            sb.if_flag(story.FLAG_SHELTER_INTRO, "closed", is_set=False)
                            sb.need_battlers(1, "heal")
                            sb.warp(story.ZONE_PLANT, 12, 20, story.DIR_UP)
                            sb.label("heal")
                            sb.narrate(recovery)
                            sb.jump("back")
                        elif door == 402:
                            sb.if_chapter(story.CMP_GE, story.CHAPTER_SILPH_DONE, "open")
                            sb.if_chapter(story.CMP_NE, story.CHAPTER_SAFFRON, "closed")
                            sb.warp(story.ZONE_SILPH, 9, 13, story.DIR_UP)
                        sb.label("closed")
                        sb.narrate(notices[door])
                        sb.label("back")
                        sb.moves(story.ACTOR_UID_PLAYER, story.walk_cmd(retreat, 1))
                        sb.finish()
                    sb.label("open")
                sb.warp(*target)

            height = self.tile(i, x, z)[1]
            zone.trigger(zone.add(transfer), x, z, work=0, y_px=height & 65535)
        if i in GYMS:
            x, z = self.leader(i)
            zone.npc(1, gym.obj, x, z, scr=story.leader_match(zone, 1, gym), y=round(self.tile(i, x, z)[1] / 16))
        if area == 26 and any(d in OUTDOORS for x, z, d, j, _ in self.doors[i]):

            def heal(sb):
                sb.talk()
                story._emit_heal_sequence(sb)
                sb.line("SHELTER_NURSE_TEXT", 1)
                sb.ask("SHELTER_PC_TEXT", "done")
                sb.open_pc()
                sb.label("done")
                sb.finish()

            zone.npc(1, story.OBJ_NURSE, 8, 11, scr=zone.add(heal))
        if area == 27 and i not in (432, 518):

            def shop(sb):
                sb.talk()
                sb.emit(OPEN_MART)
                sb.finish()

            zone.npc(1, 77, 2, 6, story.DIR_RIGHT, scr=zone.add(shop))
        self.populate(zone, i)
        # LoadZoneEntities reads the whole record into initScriptOffset and cache[0x880].
        if len(self.files["126"][ent]) > 0x884:
            raise ValueError(f"Zone {ZONE[i]} exceeds EventData.cache")
        table = story.parse_entity_table(self.files["126"][ent])
        for actor in table["npcs"]:
            x, z = struct.unpack_from("<HH", actor, 28)
            if (i, x, z) in self.blockers:
                raise ValueError(f"Overlapping Kanto characters in {i} at {x},{z}")
            self.blockers.add((i, x, z))
        self.files["056"][scr + 1] = table["trailer"]
        self.headers += story.ZONE_STRUCT.pack(*h)

    def populate(self, zone, i):
        if i == 513:
            self.moon_dance(zone)
        if i in GROTTOS:
            self.grotto(zone, i)
        for idx, site in enumerate(self.kanto_legendaries.get(i, ())):
            self.kanto_legendary(zone, i, 90 + idx, site)
        if i == 307:
            self.sailing(zone, False)
        if i == 404:
            if ZONE[i] != story.ZONE_SAFFRON_STATION:
                raise ValueError("Saffron Station changed zones")
            story.train_service(zone, to_saffron=False)
        if i in GUIDES:
            x, z, line = GUIDES[i]
            tip = message(zone, line)

            def directions(sb):
                sb.talk()
                sb.say(tip, 2)
                sb.finish()

            zone.npc(2, story.OBJ_GYM_GUIDE, x, z, scr=zone.add(directions), y=round(self.tile(i, x, z)[1] / 16))
        for uid, resident in enumerate(self.residents.get(i, ()), 10):
            self.resident(zone, i, uid, resident)
        for uid, trainer in enumerate(self.trainers[i], 3):
            height = self.tile(i, trainer["x"], trainer["z"])[1]
            add_challenger(zone, uid, trainer, height=round(height / 16))
        if i == 365:
            self.switches(zone)
        if i == 496:
            self.arrows(zone)

    def moon_dance(self, zone):
        dancers = {n: a[-3:-1] for n, a in enumerate(self.actors[513], 1) if a[1] == 1003}
        dancers[1] = (8, 12)  # Leave the south gap into the stone circle open.

        def dance(sb):
            sb.talk()
            sb.pokemon_cry(35)
            for facing in (story.DIR_LEFT, story.DIR_RIGHT, story.DIR_DOWN):
                sb.choreograph({uid: (story.hop_in_place_cmd(facing),) for uid in dancers})
            sb.finish()

        entry = zone.add(dance)
        for uid, (x, z) in dancers.items():
            zone.npc(uid, self.sprites["Clefairy"], x, z, scr=entry, y=round(self.tile(513, x, z)[1] / 16))

    def elevator(self, zone, i):
        stops = []
        for _, _, d, j, _ in self.doors[i]:
            floor = d - 369 if i == 442 else {376: 1, 377: 2, 378: 3, 379: 4, 402: 1, 403: 2}[d]
            stops.append((message(zone, f"{floor}F"), self.landing(d, j)))

        def ride(sb):
            sb.actors_pause()
            sb.list_menu_top_right(0x8020, y=1, cancellable=1)
            for n, (line, _) in enumerate(stops):
                sb.list_menu_add(line, n)
            sb.list_menu_show()
            for n in range(len(stops)):
                sb.work_cmp_const(0x8020, n)
                sb.jump_if(story.CMP_EQ, f"stop{n}")
            sb.finish()
            for n, (_, target) in enumerate(stops):
                sb.label(f"stop{n}")
                sb.warp(*target)

        zone.trigger(zone.add(ride), 3, 6, work=0)

    def olivine(self):
        h = story.ZONE_STRUCT.unpack_from(self.headers, 1025 * 48)
        pier = story.ZonePatch(self.files["056"], self.files["003"], self.files["126"], (h[4], h[6], h[12]), ())
        self.sailing(pier, True)

    def sailing(self, zone, boarding):
        prompt = message(
            zone, "Board the S.S. Aqua for\nVermilion City?" if boarding else "Set sail for Olivine City?"
        )
        wait = message(zone, "The S.S. Aqua will sail once\nthe League reopens the port.")

        def sail(sb):
            sb.talk()
            story._if_postgame(sb, "ready")
            sb.say(wait, 40)
            sb.finish()
            sb.label("ready")
            sb.confirm(prompt, "done")
            if boarding:
                sb.warp(*self.landing(307, 0))
            else:
                sb.map_change_core(1025, 57, 1, 55, story.DIR_DOWN)
            sb.label("done")
            sb.finish()

        if boarding:
            zone.npc(40, 8643, 57, 54, scr=zone.add(sail), y=1)
        else:
            zone.npc(40, 8643, 23, 17, scr=zone.add(sail))

    def grotto(self, zone, i):
        from tools.vol3.placements import species

        name = GROTTOS[i]
        sid = species(name)
        prompt = message(zone, f"Challenge {name}?")

        def battle(sb):
            sb.talk()
            sb.need_battlers(1, "done")
            sb.confirm(prompt, "done")
            sb.pokemon_cry(sid)
            sb.op(story.OP_WILD_BATTLE, sid, 60, 1)
            sb.op(story.OP_WILD_IS_VICTORY, 0x8010)
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(story.CMP_NE, "lost")
            sb.actor_delete(1)
            sb.op(story.OP_WILD_BATTLE_END)
            sb.label("done")
            sb.finish()
            sb.label("lost")
            sb.op(story.OP_WILD_LOSE)
            sb.halt()

        x, z = self.actors[i][0][-3:-1]
        zone.npc(1, self.sprites[name], x, z, scr=zone.add(battle), y=round(self.tile(i, x, z)[1] / 16))

    def kanto_legendary(self, zone, i, uid, site):
        from tools.vol3.placements import species

        name, raw_flag = next(iter(site["captures"].items()))
        sid = species(name)
        flag = int(raw_flag, 16)
        level = int(site["level"])
        prompt = message(zone, f"Challenge {name}?")

        def battle(sb):
            sb.work_cmp_const(story.VOL3_WORK_CAMPAIGN_STAGE, story.STAGE_TRUE_ENDING)
            sb.jump_if(story.CMP_LT, "done")
            sb.if_flag(flag, "done")
            sb.talk()
            sb.need_battlers(1, "done")
            sb.confirm(prompt, "done")
            sb.pokemon_cry(sid)
            sb.op(story.OP_WILD_BATTLE, sid, level, 1)
            sb.op(story.OP_WILD_IS_VICTORY, 0x8010)
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(story.CMP_NE, "lost")
            sb.op(story.OP_WILD_RESULT, 0x8010)
            sb.work_cmp_const(0x8010, story.WILD_RESULT_CAUGHT)
            sb.jump_if(story.CMP_NE, "retry")
            sb.flag_set(flag)
            sb.actor_delete(uid)
            sb.label("retry")
            sb.op(story.OP_WILD_BATTLE_END)
            sb.label("done")
            sb.finish()
            sb.label("lost")
            sb.op(story.OP_WILD_LOSE)
            sb.halt()

        x, z = int(site["x"]), int(site["z"])
        zone.npc(
            uid,
            self.sprites[name],
            x,
            z,
            scr=zone.add(battle),
            flag=flag,
            y=round(self.tile(i, x, z)[1] / 16),
        )

    def resident(self, zone, i, uid, resident):
        x, z = resident["x"], resident["z"]
        if i == 378 and uid == 10:
            hint = message(zone, resident["text"])
            gift = message(zone, "You beat all eight! I made you\na little music player.")
            help_text = message(zone, "Use GB Sounds in Key Items to\nswitch between the old tunes[SCROLL]and the new ones.")

            def designer(sb):
                sb.talk()
                sb.if_flag(0x3ECC, "again")
                for flag in story.FLAG_LEADER_MATCHES:
                    sb.if_flag(flag, "wait", is_set=False)
                sb.say(gift, uid)
                sb.work_set_const(0x8000, 502)
                sb.work_set_const(0x8001, 1)
                sb.op(story.OP_CALL_GLOBAL, 0x0AF5)
                sb.flag_set(0x3ECC)
                sb.label("again")
                sb.say(help_text, uid)
                sb.finish()
                sb.label("wait")
                sb.say(hint, uid)
                sb.finish()

            zone.npc(uid, resident["model"], x, z, scr=zone.add(designer), y=round(self.tile(i, x, z)[1] / 16))
            return
        service = resident.get("service")
        line = message(zone, resident["text"])

        def talk(sb):
            sb.talk()
            if service:
                sb.confirm(line, "done")
                if service == "shop":
                    sb.emit(OPEN_MART)
                else:
                    sb.open_pc()
                sb.label("done")
            else:
                sb.say(line, uid)
            sb.finish()

        zone.npc(uid, resident["model"], x, z, scr=zone.add(talk), y=round(self.tile(i, x, z)[1] / 16))

    def switches(self, zone):
        first = 0x4011
        unlocked = 0x3ECB
        switch = message(zone, "Click! The second switch must\nbe in the next can over.")
        reset = message(zone, "Nothing here. The first lock\nclicked shut again.")
        empty = message(zone, "Just an empty can.")
        open_line = message(zone, "Both locks are open!")
        locked = message(zone, "Find the two switches hidden\nin the trash cans.")
        for z in (13, 15, 17):
            for x in (2, 4, 6, 8, 10):

                def search(sb, pos=(x, z)):
                    sb.actors_pause()
                    sb.if_flag(unlocked, "empty")
                    sb.work_cmp_const(first, 1)
                    sb.jump_if(story.CMP_EQ, "second")
                    if pos == (6, 15):
                        sb.work_set_const(first, 1)
                        sb.narrate(switch)
                        sb.finish()
                    sb.label("empty")
                    sb.narrate(empty)
                    sb.finish()
                    sb.label("second")
                    sb.work_set_const(first, 0)
                    if pos == (8, 15):
                        sb.flag_set(unlocked)
                        sb.work_set_const(0x4012, 0)
                        sb.narrate(open_line)
                    else:
                        sb.narrate(reset)
                    sb.finish()

                zone.inspect(zone.add(search), x, z)

        def barrier(sb):
            sb.actors_pause()
            sb.narrate(locked)
            sb.moves(story.ACTOR_UID_PLAYER, story.walk_cmd(story.DIR_DOWN, 1))
            sb.finish()

        def init(sb):
            sb.if_flag(unlocked, "off")
            sb.work_set_const(0x4012, 1)
            sb.label("off")
            sb.halt()

        zone.on_enter(init)
        zone.trigger(zone.add(barrier), 5, 10, 3, 1, work=0x4012, value=1)

    def arrows(self, zone):
        moves = {0x40: 3, 0x41: 2, 0x42: 0, 0x43: 1}
        for z in range(48):
            paths = {}
            for x in range(11):
                tile = self.tile(496, x, z)
                if tile[2] not in moves:
                    continue
                path = []
                px, pz = x, z
                while len(path) < 64:
                    t = self.tile(496, px, pz)
                    if t[2] == 0x4D:
                        break
                    direction = moves.get(t[2], path[-1] if path else 0)
                    dx, dz = DIRECTIONS[direction]
                    px, pz = px + dx, pz + dz
                    dest = self.tile(496, px, pz)
                    if not dest or dest[0] & 0x10000 or (px, pz) == (5, 4):
                        break
                    path.append(direction)
                if len(path) == 64:
                    raise ValueError(f"Arrow loop at {x},{z}")
                if path:
                    self.slides[496, x, z] = (
                        496,
                        x + sum(DIRECTIONS[k][0] for k in path),
                        z + sum(DIRECTIONS[k][1] for k in path),
                    )

                    paths[x] = tuple(story.walk_cmd(d, len(list(run)), speed="jog") for d, run in groupby(path))
            if not paths:
                continue

            # One trigger per row keeps all 139 arrows within the native event buffer.
            def spin(sb, row=paths):
                sb.player_get_pos(0x8010, 0x8011)
                for col in row:
                    sb.work_cmp_const(0x8010, col)
                    sb.jump_if(story.CMP_EQ, f"slide{col}")
                sb.halt()
                for col, steps in row.items():
                    sb.label(f"slide{col}")
                    sb.actors_pause()
                    sb.moves(story.ACTOR_UID_PLAYER, *steps)
                    sb.finish()

            start = min(paths)
            zone.trigger(
                zone.add(spin), start, z, max(paths) - start + 1, work=0, y_px=self.tile(496, start, z)[1]
            )


# Source header IDs, with separate banks for the two sides of Routes 2, 10 and 16.
ROUTE_SPECIES = {
    9: (16, 19, 17, 20, 161, 162, 43, 69, 18, 25, 133, 83),
    10: (16, 19, 10, 13, 17, 20, 25, 29, 32, 12, 15, 122),
    414: (11, 14, 12, 15, 17, 20, 25, 30, 33, 114, 123, 127),
    11: (21, 22, 27, 28, 29, 32, 39, 56, 57, 35, 40, 74),
    12: (21, 22, 23, 24, 27, 28, 46, 56, 57, 74, 75, 35),
    13: (16, 17, 43, 44, 52, 53, 63, 69, 70, 209, 210, 132),
    14: (17, 20, 43, 44, 52, 54, 69, 70, 81, 82, 83, 96),
    15: (17, 18, 37, 38, 52, 53, 58, 59, 63, 64, 198, 228),
    16: (20, 24, 37, 52, 53, 58, 63, 64, 88, 89, 93, 228),
    17: (19, 20, 21, 22, 23, 24, 27, 28, 29, 32, 56, 57),
    18: (21, 22, 33, 66, 67, 81, 82, 100, 101, 125, 239, 26),
    388: (20, 22, 24, 30, 66, 67, 74, 75, 81, 82, 100, 101),
    19: (19, 20, 21, 22, 23, 24, 81, 82, 96, 97, 125, 132),
    20: (43, 44, 48, 49, 69, 70, 79, 83, 96, 97, 114, 143),
    21: (17, 18, 43, 44, 48, 49, 69, 70, 83, 113, 114, 132),
    22: (17, 18, 44, 49, 70, 83, 84, 85, 113, 114, 128, 132),
    23: (20, 44, 49, 70, 84, 85, 108, 113, 114, 115, 128, 132),
    24: (19, 20, 21, 22, 84, 85, 88, 89, 109, 110, 143, 218),
    422: (19, 20, 22, 52, 53, 84, 85, 88, 89, 109, 110, 143),
    25: (20, 22, 77, 78, 84, 85, 88, 89, 109, 110, 218, 219),
    26: (20, 22, 77, 78, 84, 85, 88, 89, 109, 110, 114, 128),
    27: (19, 20, 21, 22, 29, 30, 32, 33, 56, 57, 77, 78),
    28: (16, 17, 43, 44, 48, 49, 63, 64, 69, 70, 102, 123),
    29: (17, 18, 43, 44, 48, 49, 63, 64, 69, 70, 102, 127),
}


def _pack_kanto_group(slots, count, fallback):
    out = bytearray()
    if slots and len(slots) == count:
        for s in slots:
            packed = int(s["species"]) | (int(s.get("form", 0)) << 11)
            out.extend(struct.pack("<HBB", packed, int(s["min_lv"]), int(s["max_lv"])))
        return bytes(out)
    for species, lo, hi in fallback:
        out.extend(struct.pack("<HBB", species, lo, hi))
    return bytes(out)


def encounters(i, area):
    # Data-driven Vol. III Kanto wild encounter tables (data/vol3/kanto_encounters.json).
    spec = _KANTO_ENC_BY_MAP.get(i)
    if spec is not None:
        gr = spec.get("grass_slots")
        dk = spec.get("dark_grass_slots") or gr
        rs = spec.get("rustling_slots") or gr
        sf = spec.get("surf_slots")
        rsf = spec.get("rippling_surf_slots") or sf
        rd = spec.get("super_rod_slots")
        rrd = spec.get("rippling_rod_slots") or rd
        rates = (
            16 if gr else 0,
            12 if dk else 0,
            8 if rs else 0,
            8 if sf else 0,
            5 if rsf else 0,
            40 if rd else 0,
            40 if rrd else 0,
            0,
        )
        zero12 = [(0, 1, 1)] * 12
        zero5 = [(0, 1, 1)] * 5
        table = bytearray(rates)
        table.extend(_pack_kanto_group(gr, 12, zero12))
        table.extend(_pack_kanto_group(dk, 12, zero12))
        table.extend(_pack_kanto_group(rs, 12, zero12))
        table.extend(_pack_kanto_group(sf, 5, zero5))
        table.extend(_pack_kanto_group(rsf, 5, zero5))
        table.extend(_pack_kanto_group(rd, 5, zero5))
        table.extend(_pack_kanto_group(rrd, 5, zero5))
        return bytes(table)
    # Fallback for any unlisted interior/connector map (keeps valid 232-byte Gen 5 table).
    sea = i in (91, 92, 93, 146, 54, 57, 620, 621, 453, 454, 455, 456)
    grass = (42, 75, 95, 105, 112, 51, 67, 47, 82, 111, 42, 95) if area in (70, 73, 82, 83, 104) else (
        17, 20, 22, 24, 28, 30, 33, 44, 70, 77, 83, 128
    )
    water = (72, 73, 120, 86, 131) if sea else (54, 60, 61, 79, 118)
    fish = (98, 99, 116, 117, 130) if sea else (129, 118, 119, 60, 130)
    table = bytearray((16, 12, 8, 8, 5, 40, 40, 0))
    for group in (grass, grass, grass, water, water, fish, fish):
        for slot in range(len(group)):
            species = group[(slot + i) % len(group)]
            table.extend(struct.pack("<HBB", species, 60 + i % 5, 64 + i % 5))
    return bytes(table)


def add_challenger(zone, uid, trainer, *, height=0):
    x, z = trainer["x"], trainer["z"]
    ask = message(zone, trainer["prompt"])

    def battle(sb):
        sb.talk()
        sb.need_battlers(1, "done")
        sb.confirm(ask, "done")
        sb.run_trainer_battle(trainer["id"], "lost")
        sb.label("done")
        sb.finish()
        sb.label("lost")
        sb.call_trainer_lose()
        sb.halt()

    sprite = story.OBJ_JANINE if trainer.get("map") == 480 else TRAINER_CLASSES[trainer["trainer_class"]][0]
    zone.npc(uid, sprite, x, z, scr=zone.add(battle), y=height)


def install_johto_challengers(scripts, texts, entities, headers, trainers):
    # Above 1999, global script 3000 + id would select a different bank. Local
    # talk scripts pass the full ID directly to the native battle command.
    for i, group in groupby(sorted(trainers, key=lambda t: t["zone"]), key=lambda t: t["zone"]):
        h = story.ZONE_STRUCT.unpack_from(headers, i * story.ZONE_STRUCT.size)
        zone = story.ZonePatch(scripts, texts, entities, (h[4], h[6], h[12]), ())
        table = story.parse_entity_table(entities[h[12]])
        occupied = {struct.unpack_from("<HH", actor, 28) for actor in table["npcs"]}
        occupied.update(
            (struct.unpack_from("<H", w, 8)[0] // 16, struct.unpack_from("<H", w, 12)[0] // 16)
            for w in table["warps"]
        )
        ids = {struct.unpack_from("<H", actor)[0] for actor in table["npcs"]}
        triggers = [struct.unpack_from("<4h", rec, 10) for rec in table["triggers"]]
        for uid, trainer in enumerate(group, 60):
            pos = trainer["x"], trainer["z"]
            on_trigger = any(x <= pos[0] < x + w and z <= pos[1] < z + h for x, z, w, h in triggers)
            if pos in occupied or uid in ids or on_trigger:
                raise ValueError(f"Johto trainer {trainer['name']} overlaps an event in zone {i} at {pos}")
            occupied.add(pos)
            add_challenger(zone, uid, trainer)
        if len(entities[h[12]]) > 0x884:
            raise ValueError(f"Johto trainers overflow the event cache in zone {i}")


def message(zone, text):
    story._validate_gen5_line_budget(text, "Kanto")
    zone.texts[zone.txt], (idx,) = story._append_texts(zone.texts[zone.txt], (text,))
    return idx


GUIDES = {
    49: (1040, 367, "Route 1 leads to Viridian.\nSurf south to Cinnabar."),
    50: (1008, 264, "West is the Reception Gate.\nHead north for Pewter City."),
    51: (1056, 89, "Follow Route 3 east to Mt. Moon.\nCerulean is on the other side."),
    52: (1297, 127, "Take Route 9 east and Surf down\nthe river to the Power Plant."),
    53: (1415, 252, "Rock Tunnel is north of town.\nRoute 12 follows the coast."),
    54: (1326, 309, "Diglett's Cave is on Route 11.\nIt goes all the way to Route 2!"),
    55: (1198, 242, "The Gym is south of the shop.\nSaffron is east of here."),
    56: (1213, 426, "Surf south, then west to reach\nthe Seafoam Islands."),
    57: (1041, 504, "Blaine moved his Gym to the\nSeafoam Islands. Surf east!"),
    59: (1293, 220, "The Magnet Train station is in\nthe northwest. Silph is downtown."),
}
TRAINER_CLASSES = {
    2: (8640, "Youngster"),
    29: (8665, "Fisherman"),
    49: (8642, "Ace Trainer"),
    52: (73, "Scientist"),
    400: (8641, "Bug Catcher"),
    401: (8654, "Psychic"),
    402: (8643, "Sailor"),
    405: (8647, "Ace Trainer"),
    407: (8644, "Beauty"),
    408: (8655, "Swimmer"),
    409: (8656, "Swimmer"),
    410: (8657, "Hiker"),
    412: (8662, "Bird Keeper"),
    413: (8663, "Lass"),
    414: (8669, "Black Belt"),
    416: (8646, "School Kid"),
    418: (8680, "Firebreather"),
    422: (8690, "Picnicker"),
    423: (8691, "Camper"),
    428: (8672, "Super Nerd"),
    435: (8730, "Veteran"),
}

# Kanto occupies the eastern page of the native two-page Town Map.
POINTS = {
    49: (48, 117),
    50: (48, 85),
    51: (48, 35),
    52: (155, 35),
    53: (217, 74),
    54: (155, 103),
    55: (104, 74),
    56: (122, 134),
    57: (48, 153),
    59: (155, 74),
    9: (48, 101),
    10: (48, 70),
    414: (48, 49),
    11: (74, 35),
    12: (123, 35),
    13: (155, 54),
    14: (155, 89),
    15: (130, 74),
    16: (186, 74),
    17: (187, 35),
    18: (217, 44),
    388: (217, 59),
    19: (185, 103),
    20: (217, 96),
    21: (211, 119),
    22: (188, 131),
    23: (155, 134),
    24: (84, 83),
    422: (94, 74),
    25: (84, 108),
    26: (102, 134),
    27: (25, 85),
    28: (155, 20),
    29: (185, 13),
    91: (122, 148),
    92: (87, 153),
    93: (48, 135),
    620: (24, 120),
    621: (87, 145),
}
BORDER = {1178: (5, 126), 1179: (15, 109), 1180: (15, 51), 1219: (15, 70), 1234: (5, 85), 1218: (5, 115)}
ROADS = (
    (27, 50, 9, 49, 93, 57, 92, 91, 56, 23, 22, 21, 20, 53, 388, 18, 17, 52, 12, 11, 51, 414, 10, 50),
    (28, 52, 13, 59, 14, 54, 19, 20),
    (57, 620),
    (92, 621),
    (53, 16, 59, 15, 55, 422, 24, 25, 26, 56),
)


def town_map(region):
    from PIL import Image, ImageDraw

    rom = region.rom
    graphics = list(archive(rom, "084"))
    tables = list(archive(rom, "085"))
    if (len(graphics), len(tables)) != (52, 4):
        raise ValueError("Unexpected Town Map archive")
    bitmap = bytearray(graphics[23])
    screen = bytearray(graphics[24])
    colors = [tuple((v >> shift) & 31 for shift in (0, 5, 10)) for (v,) in struct.iter_unpack("<H", bitmap[:448])]

    def color(r, g, b):
        return min(range(1, 224), key=lambda j: sum((x * 8 - y) ** 2 for x, y in zip(colors[j], (r, g, b))))

    sea = color(67, 151, 202)
    land = color(134, 196, 112)
    canvas = Image.new("P", (256, 256), sea)
    pen = ImageDraw.Draw(canvas)
    coast = [
        (0, 0),
        (179, 0),
        (210, 6),
        (226, 28),
        (225, 65),
        (236, 86),
        (230, 107),
        (220, 131),
        (194, 146),
        (130, 146),
        (107, 145),
        (73, 137),
        (71, 119),
        (96, 89),
        (133, 95),
        (151, 113),
        (166, 106),
        (163, 89),
        (116, 86),
        (73, 91),
        (55, 122),
        (33, 131),
        (0, 126),
    ]
    pen.polygon(coast, fill=land, outline=color(241, 221, 146), width=3)
    pen.polygon([(0, 0), (142, 0), (115, 25), (76, 24), (56, 12), (20, 67), (0, 73)], fill=color(91, 155, 99))
    pen.polygon([(52, 43), (136, 43), (104, 64), (62, 74)], fill=color(94, 165, 98))
    pen.ellipse((37, 146, 57, 161), fill=land)
    pen.ellipse((80, 147, 94, 159), fill=land)
    for w, c in ((5, color(93, 94, 105)), (3, color(250, 214, 117))):
        for road in ROADS:
            pen.line([POINTS[i] for i in road], fill=c, width=w, joint="curve")
        pen.line([BORDER[1180], BORDER[1179], (15, 126), BORDER[1178]], fill=c, width=w)
        pen.line([BORDER[1234], POINTS[27]], fill=c, width=w)
        pen.line([(155, 20), (155, 13), (204, 13)], fill=c, width=w)
    for i in TOWNS:
        x, y = POINTS[i]
        pen.rectangle((x - 4, y - 4, x + 4, y + 4), fill=color(233, 91, 75), outline=color(248, 240, 195))
    pixels = canvas.tobytes()
    for y in range(256):
        off = 512 + 512 * y + 256
        bitmap[off : off + 256] = pixels[256 * y : 256 * y + 256]
    if len(screen) != 0x2000 or len(bitmap) != 0x20200:
        raise ValueError("Unexpected Town Map bitmap or tile dimensions")
    for row in range(64):
        screen[row * 128 + 64 : row * 128 + 128] = bytes(64)
    rows = [r for r in struct.iter_unpack("<27H", tables[1]) if r[2] < 256]
    # Keep the shared western border selectable on both maps with its original Fly flags.
    for row in struct.iter_unpack("<27H", tables[1]):
        if row[0] in BORDER:
            x, y = BORDER[row[0]]
            rows.append((row[0], 9, *([x + 256, y] * 4), *row[10:25], x + 256, y))
    for i in OUTDOORS:
        x, y = POINTS[i]
        x += 256
        flag = 0x3EC0 + list(TOWNS).index(i) if i in TOWNS else 65535
        rows.append(
            (
                ZONE[i],
                9,
                x,
                y,
                x,
                y,
                x,
                y,
                x,
                y,
                5,
                int(i not in TOWNS),
                int(i in TOWNS),
                *region.fly.get(i, (0, 0)),
                flag,
                *([65535] * 8),
                0,
                x,
                y,
            )
        )
    pad = (65535, 0, *([1023] * 8), 0, 1, 0, 0, 0, *([65535] * 9), 0, 1023, 1023)
    rows.extend([pad] * (138 - len(rows)))
    if len(rows) != 138:
        raise ValueError("Kanto exceeds Town Map place slots")
    tables.append(b"".join(struct.pack("<27H", *r) for r in rows))
    graphics.extend([bitmap, screen])
    for key, files in (("084", graphics), ("085", tables)):
        narc = ndspy.narc.NARC()
        narc.files = files
        rom.setFileByName("a/" + "/".join(key), narc.save())
