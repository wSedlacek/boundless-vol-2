"""Reforged's paired tree gaps all warp to the same Hidden Grotto."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.kanto import (
    WORK_LOCAL_SCENE,
    build_init,
    OP_WILD_BATTLE,
    OP_WILD_BATTLE_END,
    OP_WILD_IS_VICTORY,
)
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    CMP_EQ,
    CMP_GE,
    CMP_NE,
    DIR_DOWN,
    DIR_UP,
    make_trigger_record,
)

CLEARING = 335
ORIGIN = 0x51F9
FIRST = 2062
COUNT = 21
GROTTO_BATTLES = 0x5090
TOWER_TARGET = 32


def entrances(archive, data, height):
    common = archive.read("scripts/211.bin")
    result = {}
    for zone, header in enumerate(data["zones"]):
        for record in data["events"][header["events"]]["background"]:
            event, _, x, _, z, *_ = record
            if not FIRST <= event < FIRST + COUNT:
                continue
            offset = (event - 2000) * 4
            pos = offset + 4 + struct.unpack_from("<I", common, offset)[0]
            op, work, index = struct.unpack_from("<3H", common, pos)
            if (op, work, index) != (0x28, 0x8004, event - FIRST):
                raise ValueError(f"Unexpected grotto script {event}")
            y = height(header, x, z + 1)
            if y is not None:
                result.setdefault(zone, []).append((index, x, z, round(y)))
    if {r[0] for rows in result.values() for r in rows} != set(range(COUNT)):
        raise ValueError("Missing walkable Reforged grotto entrance")
    return result


def install(zone, routes, body, text, table, base, names):
    if zone == CLEARING:
        body, text = clearing(table, text, names)

        def leave(sb):
            sb.actors_pause()
            for origin, rows in routes.items():
                for index, x, z, _ in rows:
                    key = 1 + 2 * index + x % 2
                    sb.work_cmp_const(ORIGIN, key)
                    sb.jump_if(CMP_NE, f"next{key}")
                    sb.map_change_warp(base + origin, x, z + 1, DIR_DOWN)
                    end(sb)
                    sb.label(f"next{key}")
            # An isolated debug spawn has no entry history.
            origin = next(iter(routes))
            _, x, z, _ = routes[origin][0]
            sb.map_change_warp(base + origin, x, z + 1, DIR_DOWN)
            end(sb)

        body, entry, _ = append_script_entry(body, leave)
        table["triggers"].append(
            make_trigger_record(
                scr_id=entry,
                work_id=WORK_LOCAL_SCENE,
                expected_val=0,
                x=15,
                z=27,
                y_px=0,
            )
        )
    elif zone in routes:
        msg = struct.unpack_from("<H", text, 2)[0]
        text = patch_gen5_dialogue_table(
            text, {msg: "Look! You’ve found a narrow path!\nWill you follow it?"}
        )
        for index, x, z, y in routes[zone]:

            def enter(sb):
                sb.actors_pause()
                sb.confirm(msg, "done")
                sb.work_set_const(ORIGIN, 1 + 2 * index + x % 2)
                sb.map_change_warp(base + CLEARING, 15, 26, DIR_UP)
                sb.label("done")
                end(sb)

            body, entry, _ = append_script_entry(body, enter)
            table["bgs"].append(struct.pack("<4H3i", entry, 0, 0, 0, x, z, y))
    return body, text


def rewards(raw):
    if len(raw) != 80 + COUNT * 44:
        raise ValueError("Unexpected Reforged grotto data size")
    for index in range(COUNT):
        offset = 80 + index * 44
        record = raw[offset : offset + 44]
        for slot in range(3):
            # The saved variant holds a level and sex. All four versions
            # of each Reforged slot must describe the same encounter.
            row = struct.unpack_from("<4H6B", record, slot * 14)
            species, low, limit = row[:4], row[4], row[5]
            if len(set(species)) != 1 or len(set(row[6:])) != 1 or limit - low > 7:
                raise ValueError(f"Unsupported grotto variation {index}/{slot}")
            if not (0 < low < limit <= 101) or any(
                (sid == 0) != (index == COUNT - 1 and slot < 2) for sid in species
            ):
                raise ValueError(f"Invalid grotto encounter {index}/{slot}")
        stones = 24 + 8 * record[42]
        if stones > 40 or record[43] != (index == COUNT - 1):
            raise ValueError(f"Invalid grotto item pool {index}")
        yield record + raw[stones : stones + 8] + raw[0:24] + raw[48:80]


def clearing(table, text, names):
    # Native HiddenHollowCreateEvents uses entries 1/2 and actor 224.
    body = b"\x13\xfd"
    messages = {0: "There is no room in the Bag."}

    # BW2 allows HiddenHollowCreateEvents only in the map spawn phase.
    def create(sb):
        sb.emit(struct.pack("<H", 0x2E6))
        sb.halt()

    def battle(sb):
        sb.actors_pause()
        sb.emit(struct.pack("<4H", OP_WILD_BATTLE, 0x4001, 0x4002, 0x4003))
        sb.work_cmp_const(GROTTO_BATTLES, TOWER_TARGET)
        sb.jump_if(CMP_GE, "counted")
        sb.emit(struct.pack("<3H", 0x26, GROTTO_BATTLES, 1))
        sb.label("counted")
        sb.emit(struct.pack("<2H", OP_WILD_IS_VICTORY, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "lost")
        sb.emit(struct.pack("<H", 0x295))
        sb.actor_delete(224)
        sb.jump("done")
        sb.label("lost")
        sb.party_heal()
        sb.label("done")
        sb.emit(struct.pack("<H", OP_WILD_BATTLE_END))
        end(sb)

    def pickup(sb):
        sb.actors_pause()
        sb.work_cmp_const(0x4004, 0)
        sb.jump_if(CMP_EQ, "done")
        sb.se_play()
        sb.emit(struct.pack("<4H", 0xB5, 0x4004, 1, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "full")
        for item, name in names.items():
            messages[item] = f"[HILBERT] found {name}!"
            sb.work_cmp_const(0x4004, item)
            sb.jump_if(CMP_NE, f"next{item}")
            sb.narrate(item)
            sb.jump("collect")
            sb.label(f"next{item}")
        sb.label("collect")
        sb.emit(struct.pack("<H", 0x295))
        sb.work_cmp_const(0x4005, 0)
        sb.jump_if(CMP_EQ, "done")
        sb.actor_delete(224)
        sb.jump("done")
        sb.label("full")
        sb.narrate(0)
        sb.label("done")
        end(sb)

    body, _, _ = append_script_entry(body, battle)
    body, entry, _ = append_script_entry(body, pickup)
    table["bgs"].append(struct.pack("<4H3i", entry, 0, 4, 0, 15, 12, 0))
    body, scene, _ = append_script_entry(body, create)
    table["trailer"] = build_init([(3, scene), (4, scene)], [])
    return body, patch_gen5_dialogue_table(text, messages)
