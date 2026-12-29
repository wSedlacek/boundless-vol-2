"""Check Sinnoh Gym routes against the packed collision grids, actors and scripts."""

from collections import defaultdict
import struct

from tools.unwritten import (
    build_unwritten_pak as pak,
    hgss_to_bw2_map as maps,
    sinnoh_canalave as canalave,
    sinnoh_hearthome as hearthome,
    sinnoh_oreburgh as oreburgh,
    sinnoh_pastoria as pastoria,
    sinnoh_snowpoint as snowpoint,
    sinnoh_sunyshore as sun,
    sinnoh_veilstone as veilstone,
)
from tools.unwritten.field_events import script_entries
from tools.unwritten.kanto import WORK_LOCAL_SCENE
from tools.unwritten.sinnoh import ZONE_BASE, top_terrain
from tools.unwritten.sinnoh_twinleaf import OPENING
from tools.unwritten.story_johto_siege import OP_MAP_CHANGE_CORE
from tools.unwritten.story_scripts import (
    CMP_GE,
    OP_FLAG_GET,
    OP_FLAG_RESET,
    OP_FLAG_SET,
    OP_JUMP_IF,
    OP_WORK_CMP_CONST,
    OP_WORK_SET_CONST,
    parse_entity_table,
)
from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_BADGE_STAGES, UNWRITTEN_SINNOH_TRAINER_BASE


def neighbors(x, z):
    return ((x - 1, z), (x + 1, z), (x, z - 1), (x, z + 1))


class Room:
    def __init__(self, zone, headers, entities, scripts, matrices, lands):
        self.zone = zone
        header = pak.ZONE_STRUCT.unpack_from(
            headers, (ZONE_BASE + zone) * pak.ZONE_STRUCT.size
        )
        self.table = parse_entity_table(entities[header[12]])
        self.body = scripts[header[4]]
        self.offsets = script_entries(self.body) + [len(self.body)]
        self.actors = {
            struct.unpack_from("<HH", row, 28): struct.unpack_from("<i", row, 32)[0]
            // 4096
            for row in self.table["npcs"]
        }
        self.warps = {}
        for i, row in enumerate(self.table["warps"]):
            x, _, z = struct.unpack_from("<3h", row, 8)
            self.warps[x // 16, z // 16] = i
        matrix = matrices[header[3]]
        width, height = struct.unpack_from("<2H", matrix, 4)
        self.floor = {}
        self.chunks = []
        for cell, mid in enumerate(
            struct.unpack_from(f"<{width * height}I", matrix, 8)
        ):
            chunk = lands[mid]
            self.chunks.append(chunk)
            grid = top_terrain(chunk)
            for z in range(32):
                for x in range(32):
                    point = x + 32 * (cell % width), z + 32 * (cell // width)
                    tile = maps.decode_bw2_sec1_tile(grid, x, z)
                    if not tile["blocked"] and point not in self.actors:
                        self.floor[point] = round(tile["y_world"])

    def script(self, entry):
        return self.body[self.offsets[entry - 1] : self.offsets[entry]]

    def switches(self):
        result = {}
        for row in self.table["triggers"]:
            entry, val, work, _, _, x, z, w, h, y, _ = struct.unpack("<11H", row)
            ground = self.floor.get((x, z))
            if self.zone in canalave.FLOORS:
                # WB quantizes the top deck to 479.38 world units.
                deck = canalave.FLOORS.index(self.zone) * 160
                if ground is None or abs(ground - deck) > 1:
                    raise ValueError(f"Missing platform at {self.zone}/{x},{z}")
                ground = deck
            if (val, work, w, h, y) != (
                0,
                WORK_LOCAL_SCENE,
                1,
                1,
                ground,
            ) or (x, z) in result:
                raise ValueError(f"Invalid switch at {self.zone}/{x},{z}")
            result[x, z] = self.script(entry)
        return result


def check_rooms(room):
    for zone, start, doors in (
        (oreburgh.GYM, (9, 28), {0}),
        (oreburgh.ETERNA_GYM, (16, 29), {0}),
        (hearthome.ENTRANCE, (4, 7), {1, 3, 4}),
        (89, (8, 9), set(range(4))),
        (90, (14, 21), set(range(6))),
        (hearthome.GYM, (16, 23), {3, 4}),
    ):
        r = room(zone)
        pending = [start]
        seen = set(pending)
        reached = set()
        exits = set()
        for point in pending:
            y = r.floor[point]
            for step in neighbors(*point):
                if step in r.actors and abs(r.actors[step] - y) <= 16:
                    reached.add(step)
                if step in seen or step not in r.floor or abs(r.floor[step] - y) > 16:
                    continue
                if step in r.warps:
                    exits.add(r.warps[step])
                else:
                    seen.add(step)
                    pending.append(step)
        if reached != r.actors.keys() or exits != doors:
            raise ValueError(
                f"Gym {zone} reaches doors {exits}, missing actors {r.actors.keys() - reached}"
            )
        if zone == oreburgh.ETERNA_GYM and (
            (16, 0) in r.floor
            or reached != {(6, 20), (12, 9), (20, 10), (16, 3), (17, 24)}
        ):
            raise ValueError("Unexpected Eterna Gym layout")
        if zone in hearthome.CLUE_ROOMS:
            _, count, x, z = hearthome.CLUE_ROOMS[zone]
            if (x, z) not in seen:
                raise ValueError(f"Unreachable Hearthome clue in {zone}")
            for door in range(1, count + 1):
                dest = struct.unpack_from("<HH", r.table["warps"][door])
                target = (90, 0) if zone == 89 else (hearthome.GYM, 3)
                if door > 1:
                    target = hearthome.ENTRANCE, 1
                if dest != (ZONE_BASE + target[0], target[1]):
                    raise ValueError(f"Wrong Hearthome exit {zone}/{door}")
        if zone in (hearthome.ENTRANCE, hearthome.GYM):
            check_shortcut(r)


def check_shortcut(r):
    trailer = r.table["trailer"]
    kind, entry = struct.unpack_from(
        "<HH", trailer, 6 if r.zone == hearthome.ENTRANCE else 0
    )
    lock = struct.pack("<5H", 0x1D8, hearthome.SHORTCUT, 2047, 0, 2047)
    gate = struct.pack(
        "<4HB", OP_WORK_CMP_CONST, OPENING, hearthome.RELIC, OP_JUMP_IF, CMP_GE
    )
    if kind != 2 or not r.script(entry).startswith(
        gate + struct.pack("<I", len(lock)) + lock
    ):
        raise ValueError(f"Hearthome shortcut bypass in {r.zone}")
    if r.zone == hearthome.GYM:
        unlock = struct.pack(
            "<8H",
            OP_WORK_SET_CONST,
            OPENING,
            hearthome.RELIC,
            0x1D8,
            hearthome.SHORTCUT,
            23,
            0,
            17,
        )
        if unlock not in r.body:
            raise ValueError("Fantina does not unlock the return panel on victory")


def check_lifts(archive, data, r, level):
    (chunk,) = r.chunks
    _, terrain, raw = maps.unpack_bw2_wb_chunk(chunk)
    props = maps.unpack_bw2_props(raw)
    ends = list(canalave.platforms(archive, level))
    triggers = r.switches()
    if len(triggers) != len(ends) or struct.unpack_from("<4sI", terrain, 8196) != (
        b"LIFT",
        len(ends),
    ):
        raise ValueError(f"Wrong lift count on Canalave floor {level + 1}")
    for j, (i, model, x, z, to, u, v, side) in enumerate(ends):
        flag = canalave.PLATFORM_FLAGS + i
        prop = props[j - len(ends)]
        point = r.zone, x, z
        dest = canalave.FLOORS[to], u, v
        if (
            struct.unpack_from("<HH", terrain, 8204 + j * 4)
            != (flag, z * 32 + x + (side << 15))
            or data["prop_models"][prop["resource_id"]] != model
            or (prop["x"], prop["y"], prop["z"])
            != ((x * 16 - 248) * 4096, level * 160 * 4096, (248 - z * 16) * 4096)
        ):
            raise ValueError(f"Misaligned Canalave platform {point}")
        code = triggers[x, z]
        load = struct.pack("<3H", OP_WORK_SET_CONST, 0x801E, flag)
        test = load + struct.pack(
            "<6H", OP_FLAG_GET, 0x801E, 0x8010, OP_WORK_CMP_CONST, 0x8010, side
        )
        toggle = load + struct.pack(
            "<2H", OP_FLAG_RESET if side else OP_FLAG_SET, 0x801E
        )
        ride = struct.pack(
            "<5H", OP_MAP_CHANGE_CORE, ZONE_BASE + dest[0], u, to * 10, v
        )
        if not code.startswith(test) or not 0 < code.find(toggle) < code.find(ride):
            raise ValueError(f"Invalid Canalave platform script at {point}")
        yield point, (dest, 1 << i, side)


def check_switches(r, rooms):
    for (x, z), code in r.switches().items():
        op, target, u, y, v = struct.unpack_from("<5H", code, 4)
        target -= ZONE_BASE
        if (
            op != OP_MAP_CHANGE_CORE
            or target not in rooms
            or target == r.zone
            or (x, z, r.floor[x, z]) != (u, v, y * 16)
            or rooms[target].floor.get((x, z)) != y * 16
        ):
            raise ValueError(f"Invalid switch landing at {r.zone}/{x},{z}")
        yield (r.zone, x, z), ((target, u, v), 0, 0)


def check_paths(rooms, moves, start, finish):
    # A lift's absent end is impassable. Arrival at its other end toggles
    # the flag, and the player must step off before riding back.
    initial = next(iter(rooms))
    pending = [((initial, *start), 0)]
    seen = set(pending)
    reverse = defaultdict(set)
    used = set()
    reached = set()
    for state in pending:
        (zone, x, z), flags = state
        r = rooms[zone]
        y = r.floor[x, z]
        for step in neighbors(x, z):
            if step in r.actors and abs(r.actors[step] - y) <= 16:
                reached.add(step)
            if step not in r.floor or abs(r.floor[step] - y) > 16:
                continue
            point = zone, *step
            dest, mask, side = moves.get(point, (point, 0, 0))
            if bool(flags & mask) != side:
                continue
            if mask:
                used.add(point)
            target = dest, flags ^ mask
            reverse[target].add(state)
            if target not in seen:
                seen.add(target)
                pending.append(target)
    if missing := set().union(*(r.actors for r in rooms.values())) - reached:
        raise ValueError(f"Gym {initial} unreachable actors {missing}")
    if initial == canalave.GYM and len(used) != 48:
        raise ValueError(f"Unreachable Canalave lifts {moves.keys() - used}")
    for goal in (start, finish):
        # Coordinates repeat on Canalave's vertically stacked floors.
        zones = rooms
        if initial == canalave.GYM:
            zones = (initial if goal == start else canalave.FLOORS[-1],)
        pending = [
            state for state in seen if state[0][0] in zones and state[0][1:] == goal
        ]
        can_reach = set(pending)
        for state in pending:
            for prior in reverse[state] - can_reach:
                pending.append(prior)
                can_reach.add(prior)
        if seen != can_reach:
            raise ValueError(
                f"Gym {initial} cannot reach {goal} from {next(iter(seen - can_reach))}"
            )
    return len(seen)


def check_victories(data, headers, scripts):
    # A badge retires every trainer in that Gym, including previous rooms.
    gyms = (
        ((oreburgh.GYM,), (oreburgh.GYM,)),
        ((oreburgh.ETERNA_GYM,), (oreburgh.ETERNA_GYM,)),
        (hearthome.CLUE_ROOMS, (hearthome.GYM,)),
        ((veilstone.GYM,), (veilstone.GYM,)),
        ((pastoria.GYM,), pastoria.LEVELS),
        ((canalave.GYM,), (canalave.FLOORS[-1],)),
        ((snowpoint.GYM,), (snowpoint.GYM,)),
        (tuple(row[0] for row in sun.ROOMS), sun.ROOMS[-1]),
    )
    for (floors, leaders), stage in zip(gyms, UNWRITTEN_SINNOH_BADGE_STAGES, strict=True):
        members = {
            obj[5] - 3000 + UNWRITTEN_SINNOH_TRAINER_BASE
            for floor in floors
            for obj in data["events"][data["zones"][floor]["events"]]["objects"]
            if 3000 <= obj[5] < 4000
        }
        award = struct.pack("<3H", OP_WORK_SET_CONST, OPENING, stage)
        for leader in leaders:
            header = pak.ZONE_STRUCT.unpack_from(
                headers, (ZONE_BASE + leader) * pak.ZONE_STRUCT.size
            )
            body = scripts[header[4]]
            result = body[: body.index(award)]
            for trainer in members:
                if struct.pack("<HH", 0x95, trainer) not in result:
                    raise ValueError(
                        f"Gym {leader} leaves trainer {trainer} undefeated"
                    )


def verify_gym_paths(archive, data, headers, entities, scripts, matrices, lands):
    def room(zone):
        return Room(zone, headers, entities, scripts, matrices, lands)

    check_victories(data, headers, scripts)
    check_rooms(room)
    rooms = {zone: room(zone) for zone in canalave.FLOORS}
    moves = {}
    for level, r in enumerate(rooms.values()):
        moves.update(check_lifts(archive, data, r, level))
    count = check_paths(rooms, moves, (16, 26), (16, 4))
    for zones, start, finish in (
        (pastoria.LEVELS, (13, 41), (13, 5)),
        (sun.ROOMS[0], (8, 14), (8, 2)),
        (sun.ROOMS[1], (9, 21), (9, 2)),
        (sun.ROOMS[2], (11, 25), (11, 4)),
    ):
        rooms = {zone: room(zone) for zone in zones}
        moves = {}
        for r in rooms.values():
            moves.update(check_switches(r, rooms))
        count += check_paths(rooms, moves, start, finish)
    return count
