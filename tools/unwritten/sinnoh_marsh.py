"""Pastoria Great Marsh observatory and Quick Tram stations."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.sinnoh_oreburgh import scene_data
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import CMP_EQ, UNWRITTEN_WORK_STORY_ACTION as ACTION

OBSERVATORY = 126
FIRST = 504
SIGHTING = 0x1DD
PRICE = 100


def observatory(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, (0, 1))
    scopes = [(x, z) for entry, _, x, _, z, *_ in events["background"] if entry == 1]
    if (
        scopes != [(2, 3), (6, 3), (10, 3)]
        or struct.pack("<HI", 0x70, PRICE) not in raw
    ):
        raise ValueError("Unexpected Great Marsh binoculars")
    for station, (x, z) in enumerate(scopes):
        line = 6 + station
        area = station * 2
        messages[line] = (
            f"Area {area + 1}: \uf000\u0100\u0001\u0000\nArea {area + 2}: \uf000\u0100\u0001\u0001"
        )

        def look(sb):
            sb.se_play()
            sb.actors_pause()
            sb.confirm(0, "done")
            sb.emit(struct.pack("<3H", 0xFB, 0x8010, PRICE))
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_EQ, "poor")
            for slot in (0, 1):
                sb.work_set_const(ACTION, SIGHTING + area + slot)
                sb.work_cmp_const(ACTION, 0)
                sb.jump_if(CMP_EQ, "done")
                sb.emit(struct.pack("<HBH", 0x57, slot, ACTION))
            sb.emit(struct.pack("<2H", 0xFA, PRICE))
            sb.narrate(line)
            sb.jump("done")
            sb.label("poor")
            sb.narrate(1)
            sb.label("done")
            end(sb)

        body, entry, _ = append_script_entry(body, look)
        table["bgs"].append(struct.pack("<4H3i", entry, 0, 0, 0, x, z, 0))
    return body, patch_gen5_dialogue_table(text, messages)


def stations(data):
    stops = []
    for area in range(6):
        zone = data["zones"][FIRST + area]
        events = data["events"][zone["events"]]
        (sign,) = [row for row in events["background"] if row[0] == 8803 + area]
        stops.append((sign[2], sign[4]))
    return stops


def tram(body, text, table, zone_base, stops, area):
    from tools.unwritten.sinnoh_coronet import transfer
    from tools.unwritten.story_scripts import CMP_NE, DIR_DOWN

    first = struct.unpack_from("<H", text, 2)[0]
    lines = {first + i: f"Area {i + 1}" for i in range(6)}
    lines[first + 6] = "Cancel"
    lines[first + 7] = f"Quick Tram    Area {area + 1}\nWhere would you like to go?"

    def travel(sb):
        sb.se_play()
        sb.actors_pause()
        sb.system_msg(first + 7)
        sb.list_menu_top_right(y=1, cancellable=1)
        for dest in range(7):
            if dest != area:
                sb.list_menu_add(first + dest, dest + 1)
        sb.list_menu_show()
        sb.system_msg_close()
        for dest, (x, z) in enumerate(stops):
            if dest == area:
                continue
            sb.work_cmp_const(0x8020, dest + 1)
            sb.jump_if(CMP_NE, f"next{dest}")
            sb.work_set_const(0x50B3, 2 - dest // 2)
            transfer(sb, zone_base + FIRST + dest, x, z + 1, 2, DIR_DOWN)
            sb.label(f"next{dest}")
        end(sb)

    body, entry, _ = append_script_entry(body, travel)
    x, z = stops[area]
    table["bgs"].append(struct.pack("<4H3i", entry, 0, 0, 0, x, z, 32))
    return body, patch_gen5_dialogue_table(text, lines)


def park_tram(data, locations, lands, base):
    from tools.unwritten import hgss_to_bw2_map as maps

    stops = stations(data)
    matrix = data["zones"][FIRST]["matrix"]
    w, _, _, cells = locations[matrix]
    for pair in range(3):
        x, z = stops[pair * 2 + 1]
        cell = cells[(z // 32) * w + x // 32] - base
        model, grid, raw = maps.unpack_bw2_wb_chunk(lands[cell])
        props = maps.unpack_bw2_props(raw)
        if len(grid) != 8196 or not any(
            data["prop_models"][p["resource_id"]] == 474 for p in props
        ):
            raise ValueError("Missing Quick Tram station")
        # The car sits between the two raised platforms. Its bed is one tile below the switches.
        props.append(
            dict(
                resource_id=data["prop_models"].index(475),
                x=-224 * 4096,
                y=16 * 4096,
                z=(248 - 16 * (z % 32)) * 4096,
                rotation_y=0,
            )
        )
        grid += struct.pack("<4sI", b"TRAM", 2 - pair)
        lands[cell] = maps.pack_bw2_wb_chunk(
            model, grid, maps.pack_bw2_props(props), strip_embedded_tex=False
        )


def station_lighting(raw, ids):
    from tools.unwritten import hgss_to_bw2_map as maps

    bundle = maps.parse_bw2_prop_bundle(raw)
    models = bundle["model_blobs"]
    pos = bundle["resource_ids"].index(ids.index(474))
    switch = bytearray(models[pos])
    # Reforged's switch relies on a directional light missing in the native field.
    # Match the tram's ambient color while preserving the original texture and normals.
    if struct.unpack_from("<3H", switch, 0x15E) != (44, 0xE739, 0):
        raise ValueError("Unexpected Quick Tram switch material")
    struct.pack_into("<H", switch, 0x162, 0x6739)
    models[pos] = bytes(switch)
    return maps.pack_bw2_prop_bundle(
        bundle["info_blobs"], models, bundle["reserved_byte"]
    )


ENTRANCE = 125
SESSION = 0x50B1
IDLE = 0xFFFF
ADMISSION = 500
START = 0x1E3


def safari_messages(system):
    system[106] = patch_gen5_dialogue_table(
        system[106],
        {
            5: "A wild Pokémon appeared!",
            6: "A  Safari Ball (\uf000\u0201\u0001\u0000)    B  Run\nX  Bait                       Y  Mud",
            7: "Oh no! It broke free!",
            8: "The Pokémon is eating the bait.",
            9: "The mud made it angry!",
            10: "The wild Pokémon fled!",
            11: "That was your last Safari Ball!",
            12: "Gotcha! The Pokémon was caught!",
            13: "The Pokémon is busy eating!",
            14: "The Pokémon is furious!",
        },
    )


def entrance(archive, zone, events, body, text, table, *, zone_base):
    from tools.unwritten.kanto import WORK_LOCAL_SCENE, build_init
    from tools.unwritten.sinnoh_oreburgh import actor
    from tools.unwritten.sinnoh_verity import on_step
    from tools.unwritten.sinnoh_coronet import transfer
    from tools.unwritten.story_scripts import (
        ACTOR_UID_PLAYER,
        DIR_UP,
        MOV_WALK_DOWN_8F,
        CMP_NE,
    )

    _, messages = scene_data(archive, zone, range(15))

    def init(sb):
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        sb.halt()

    def info(sb):
        sb.se_play()
        sb.actors_pause()
        sb.confirm(12, "skip")
        sb.narrate(13)
        sb.jump("done")
        sb.label("skip")
        sb.narrate(14)
        sb.label("done")
        end(sb)

    def desk(sb):
        sb.actors_pause()
        sb.work_cmp_const(SESSION, IDLE)
        sb.jump_if(CMP_NE, "return")
        sb.player_get_dir()
        sb.work_cmp_const(0x8010, DIR_UP)
        sb.jump_if(CMP_NE, "done")
        sb.confirm(0, "decline")
        sb.emit(struct.pack("<3H", 0xFB, 0x8010, ADMISSION))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "poor")
        sb.work_set_const(ACTION, START)
        sb.work_cmp_const(ACTION, 1)
        sb.jump_if(CMP_NE, "full")
        sb.narrate(1)
        sb.emit(struct.pack("<2H", 0xFA, ADMISSION))
        for line in (2, 3, 4):
            sb.narrate(line)
        sb.jump("enter")
        sb.label("return")
        sb.confirm(9, "continue")
        sb.work_set_const(SESSION, IDLE)
        sb.narrate(10)
        sb.jump("back")
        sb.label("continue")
        sb.narrate(11)
        sb.label("enter")
        transfer(sb, zone_base + FIRST + 5, 68, 116, 1, DIR_UP)
        for label, line in (("decline", 5), ("poor", 6), ("full", 7)):
            sb.label(label)
            sb.narrate(line)
            sb.jump("back")
        sb.label("back")
        sb.actor_move(ACTOR_UID_PLAYER, [(MOV_WALK_DOWN_8F, 1)])
        sb.actor_move_wait()
        sb.label("done")
        end(sb)

    body, start, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, start)], [])
    body, entry, _ = append_script_entry(body, info)
    actor(table, events, 0, entry, 0)
    body, entry, _ = append_script_entry(body, desk)
    actor(table, events, 1, entry, 0)
    on_step(table, events, 2, 0, entry, y=0, work=WORK_LOCAL_SCENE)
    return body, patch_gen5_dialogue_table(text, messages)


def timeout(sb):
    from tools.unwritten.sinnoh import ZONE_BASE
    from tools.unwritten.sinnoh_coronet import transfer
    from tools.unwritten.story_scripts import DIR_DOWN

    sb.actors_pause()
    sb.work_set_const(SESSION, IDLE)
    sb.narrate(22)
    transfer(sb, ZONE_BASE + ENTRANCE, 5, 7, 0, DIR_DOWN)
