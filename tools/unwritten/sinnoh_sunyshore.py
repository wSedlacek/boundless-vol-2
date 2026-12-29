"""Sunyshore's rotating bridges and the Beacon Badge."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten import hgss_to_bw2_map as maps
from tools.unwritten.unwritten_layout import (
    UNWRITTEN_SINNOH_WATERFALL_STAGE,
    UNWRITTEN_SINNOH_STRENGTH_STAGE,
)
from tools.unwritten.sinnoh_canalave import MINE
from tools.unwritten.kanto import LOCAL_FLAG, WORK_LOCAL_SCENE
from tools.unwritten.sinnoh_actors import ACTOR_BASE, BARRY, SCENE_ACTOR_BASE
from tools.unwritten.sinnoh_chase import visibility
from tools.unwritten.sinnoh_distortion import ROWAN
from tools.unwritten.sinnoh_oreburgh import actor, gym_battle, scene_data
from tools.unwritten.sinnoh_scripts import gift
from tools.unwritten.sinnoh_trainers import VOLKNER
from tools.unwritten.sinnoh_twinleaf import OPENING
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    CMP_EQ,
    CMP_GE,
    DIR_DOWN,
    DIR_LEFT,
    DIR_UP,
    make_trigger_record,
)

CITY, GYM, DECK = 150, 154, 164
ARRIVAL, LIGHTHOUSE, RETURN, CHALLENGE, BADGE, BEACON, WATERFALL = range(
    ROWAN + 1, ROWAN + 8
)
ROOMS = ((154, 618, 619, 620), (155, 621, 622, 623), (156, 624, 625, 626))
STATES = {
    zone: (r, state) for r, row in enumerate(ROOMS) for state, zone in enumerate(row)
}


def vertical_gears(bundle, ids):
    # A WB prop only rotates around Y. Bake the blocked axle's X quarter-turn
    # into the root node of the two upright models.
    parsed = maps.parse_bw2_prop_bundle(bundle)
    extra = []
    for mid in (463, 464):
        idx = parsed["resource_ids"].index(ids.index(mid))
        model = bytearray(maps.strip_bmd0_tex0(parsed["model_blobs"][idx]))
        block = struct.unpack_from("<I", model, 16)[0]
        base = block + struct.unpack_from("<I", model, block + 28)[0]
        if (
            struct.unpack_from("<I", model, base + 4)[0] != 108
            or struct.unpack_from("<H", model, base + 104)[0] != 0xF807
        ):
            raise ValueError("Unexpected Sunyshore axle node")
        for offset in (8, block + 4, base, base + 4, base + 8, base + 12, base + 16):
            struct.pack_into(
                "<I", model, offset, struct.unpack_from("<I", model, offset)[0] + 16
            )
        struct.pack_into("<H", model, base + 104, 0xF805)
        model[base + 108 : base + 108] = struct.pack(
            "<8h", 0, 0, 0, 0, 4096, 0, -4096, 0
        )
        extra.append((len(ids) + mid - 463, bytes(model)))
    return maps.append_models_to_prop_bundle(bundle, extra)


def gear_maps(data, lands, matrices, locations, first):
    if (MINE, WATERFALL) != (UNWRITTEN_SINNOH_STRENGTH_STAGE, UNWRITTEN_SINNOH_WATERFALL_STAGE):
        raise ValueError("Sinnoh field move stages differ from the native gates")
    zones = data["zones"]
    for r, row in enumerate(ROOMS):
        gear = data["gears"][r]
        source = zones[row[0]]
        matrix = source["matrix"]
        w, h, chunks, (land,) = locations[matrix]
        model, terrain, props = maps.unpack_bw2_wb_chunk(lands[land - first])
        for state, zone in enumerate(row):
            idx = matrix
            if state:
                if zone != len(zones):
                    raise ValueError("Unexpected Sunyshore zone allocation")
                idx = len(matrices)
                zones.append(dict(source, matrix=idx, battle_room=row[0]))
                matrices.append(matrices[matrix])
                locations.append(None)
            grid = bytearray(terrain)
            for n in gear["blocked"][state]:
                x, z, width, height = gear["arms"][n]
                for a in range(x, x + width):
                    for b in range(z, z + height):
                        offset = 8 + (b * 32 + a) * 8
                        flags = struct.unpack_from("<I", grid, offset)[0]
                        struct.pack_into(
                            "<I", grid, offset, flags | (maps.BW2_FLAG_COLLISION << 16)
                        )
            objects = maps.unpack_bw2_props(props)
            for mid, x, y, z, flags in gear["models"]:
                rotation = (flags - (state if flags & 4 else -state)) % 4
                objects.append(
                    dict(
                        resource_id=data["prop_models"].index(mid)
                        if not (flags & 8 and rotation % 2)
                        else len(data["prop_models"]) + mid - 463,
                        x=(16 * x - 248) * 4096,
                        y=y * 16 * 4096,
                        z=(248 - 16 * z) * 4096,
                        rotation_y=0 if flags & 8 else rotation * 16384,
                    )
                )
            new = first + len(lands)
            lands.append(
                maps.pack_bw2_wb_chunk(
                    model,
                    bytes(grid),
                    maps.pack_bw2_props(objects),
                    strip_embedded_tex=False,
                )
            )
            matrices[idx] = matrices[matrix][:8] + struct.pack("<I", new)
            locations[idx] = (w, h, chunks, [new])


def switches(body, table, events, floor, current, base):
    room, state = STATES[current]
    for _, x, z, *_ in events["triggers"]:
        rotation = (
            1
            if room == 0 or (x, z) == (11, 8) or (room == 2 and z == 8)
            else 2
            if z == 18
            else -1
        )
        target = ROOMS[room][(state + rotation) % 4]
        y = round(floor(x, z))

        def turn(sb):
            sb.se_play()
            sb.map_change_core(base + target, x, y // 16, z, DIR_DOWN)
            sb.halt()

        body, script, _ = append_script_entry(body, turn)
        table["triggers"].append(
            make_trigger_record(
                scr_id=script,
                work_id=WORK_LOCAL_SCENE,
                expected_val=0,
                x=x,
                z=z,
                y_px=y,
            )
        )
    return body


def gym(archive, zone, events, body, text, table, *, trainers):
    return gym_battle(
        archive,
        zone,
        events,
        body,
        text,
        table,
        trainers,
        leader_id=VOLKNER,
        members=(344, 341, 301, 331, 285, 302, 303, 281),
        stage=CHALLENGE,
        leader_obj=0,
        height=112,
        advice_line=None,
        reward_line=4,
        item=384,
        names=("TM57", "Charge Beam"),
    )


def city(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, range(14), names=("Barry", "[HILBERT]"))
    messages[100] = "[HILBERT] obtained HM05!"
    messages[101] = "There is no room in the Bag."
    flint = len(table["npcs"]) + 1
    jasmine = flint + 1
    guest = SCENE_ACTOR_BASE

    def arrival(sb):
        sb.actors_pause()
        sb.actor_new(834, 790, DIR_LEFT, guest, ACTOR_BASE + 136)
        sb.say(0, guest)
        sb.say(1, guest)
        sb.actor_delete(guest)
        sb.work_set_const(OPENING, LIGHTHOUSE)
        end(sb)

    def door(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, RETURN)
        sb.jump_if(CMP_EQ, "ready")
        sb.say(2, flint)
        sb.jump("done")
        sb.label("ready")
        sb.say(3, flint)
        sb.actor_delete(flint)
        sb.work_set_const(OPENING, CHALLENGE)
        sb.label("done")
        end(sb)

    def shore(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, WATERFALL)
        sb.jump_if(CMP_GE, "again")
        sb.say(4, jasmine)
        sb.say(5, jasmine)
        sb.jump("done")
        sb.label("again")
        sb.say(9, jasmine)
        sb.label("done")
        end(sb)

    def farewell(sb):
        sb.actors_pause()
        sb.actor_new(855, 744, DIR_UP, guest, BARRY)
        for line in (10, 11, 12):
            sb.say(line, guest)
        sb.actor_delete(guest)
        sb.say(13, jasmine)
        sb.say(6, jasmine)
        gift(sb, 424, 100, failure="done", alternate=(messages, 268, "an Expert Belt"))
        sb.say(7, jasmine)
        sb.work_set_const(OPENING, WATERFALL)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, door)
    actor(table, events, 18, script, 80, LOCAL_FLAG)
    body, script, _ = append_script_entry(body, shore)
    actor(table, events, 9, script, 16)
    body, script, _ = append_script_entry(body, farewell)
    on_step(table, events, 8, BEACON, script)
    body, scene, _ = append_script_entry(body, arrival)
    body = visibility(body, table, [(ARRIVAL, CHALLENGE)], [(OPENING, ARRIVAL, scene)])
    return body, patch_gen5_dialogue_table(text, messages)


def deck(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, range(3))
    uid = len(table["npcs"]) + 1

    def invite(sb):
        sb.actors_pause()
        sb.face_player()
        for line in range(3):
            sb.say(line, uid)
        sb.actor_delete(uid)
        sb.work_set_const(OPENING, RETURN)
        end(sb)

    body, script, _ = append_script_entry(body, invite)
    actor(table, events, 2, script, 0, LOCAL_FLAG)
    body = visibility(body, table, [(LIGHTHOUSE, RETURN)])
    return body, patch_gen5_dialogue_table(text, messages)


def lobby(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, (0, 1))
    uid = len(table["npcs"]) + 1

    def advice(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, BADGE)
        sb.jump_if(CMP_GE, "won")
        sb.say(0, uid)
        sb.jump("done")
        sb.label("won")
        sb.say(1, uid)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, advice)
    actor(table, events, 0, script, 16)
    return body, patch_gen5_dialogue_table(text, messages)
