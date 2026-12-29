"""Canalave, Byron’s Gym, the Iron Island ferry and the library briefing."""

import struct
from tools.story.cinematic_director import walk_cmd
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten import hgss_to_bw2_map as maps, sinnoh_moon as moon
from tools.unwritten.field_events import entry_offset
from tools.unwritten.kanto import LOCAL_FLAG, WORK_LOCAL_SCENE, build_init
from tools.unwritten.sinnoh_actors import BARRY, ROWAN, ACTOR_BASE, SCENE_ACTOR_BASE
from tools.unwritten.sinnoh_celestic import LIBRARY
from tools.unwritten.sinnoh_hearthome import rival_battle
from tools.unwritten.sinnoh_oreburgh import actor, gym_battle, scene_data
from tools.unwritten.sinnoh_scripts import dialogue, gift
from tools.unwritten.sinnoh_sandgem import assistant
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.sinnoh_trainers import CANALAVE_TEAMS, BYRON
from tools.unwritten.sinnoh_twinleaf import OPENING, movement, movement_group, show_during
from tools.unwritten.sinnoh_verity import on_step, end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    CMP_LT,
    CMP_NE,
    DIR_UP,
    DIR_DOWN,
    DIR_LEFT,
    DIR_RIGHT,
    make_trigger_record,
)

GATE, CITY, GYM = 390, 33, 35
BRIDGE, CHALLENGE, MINE, REWARD, INVITED = range(LIBRARY + 1, LIBRARY + 6)
FLOORS = (GYM, 614, 615, 616)
PLATFORM_FLAGS = 0x4558
STRENGTH_GIVEN = PLATFORM_FLAGS + 24
IRON_ISLAND, READING_ROOM = 288, 40
MEETING, TREMOR, VALOR = range(INVITED + 1, INVITED + 4)


def gate(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, (4,))
    bank = archive.read(f"messages/{zone['text']}.bin")
    messages[2] = dialogue(message_words(bank, 2), names=("[HILBERT]", "Dawn"))
    uid = len(table["npcs"]) + 1

    def visit(sb):
        sb.actors_pause()
        sb.say(2, uid)
        sb.say(4, uid)
        sb.actor_move(uid, [walk_cmd(DIR_LEFT, 4)])
        sb.actor_move_wait()
        sb.actor_delete(uid)
        sb.work_set_const(OPENING, BRIDGE)
        end(sb)

    body, script, _ = append_script_entry(body, visit)
    actor(table, events, 1, script, 0, LOCAL_FLAG)
    on_step(table, events, 2, LIBRARY, script, y=0)
    body = show_during(body, table, LIBRARY, BRIDGE)
    return body, patch_gen5_dialogue_table(text, messages)


def ferry(events, body, table, messages, zone_base, *, outward):
    uid = len(table["npcs"]) + 1
    ask = 27 if outward else 3
    messages[100] = "Sail to Iron Island?" if outward else "Sail to Canalave City?"
    landing = (
        (IRON_ISLAND, 100, 502, DIR_RIGHT) if outward else (CITY, 44, 750, DIR_LEFT)
    )

    def sail(sb):
        sb.actors_pause()
        sb.face_player()
        if outward:
            moon.passage(sb, uid, zone_base)
        sb.say(ask, uid)
        sb.confirm(100, "stay")
        sb.say(ask + 1, uid)
        target, x, z, direction = landing
        sb.actors_unpause()
        sb.map_change_core(zone_base + target, x, 1, z, direction)
        sb.halt()
        sb.label("stay")
        sb.say(ask + 2, uid)
        end(sb)

    body, script, _ = append_script_entry(body, sail)
    actor(table, events, 16 if outward else 0, script, 16)
    return body


def island(archive, zone, events, body, text, table, *, zone_base):
    _, messages = scene_data(archive, zone, range(6))
    body = ferry(events, body, table, messages, zone_base, outward=False)
    uid = len(table["npcs"]) + 1
    messages[101] = "There is no room in the Bag."
    messages[102] = "[HILBERT] obtained HM04 Strength!"

    def riley(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(0, uid)
        gift(sb, 423, 102, failure="done", alternate=(messages, 266, "a Muscle Band"))
        sb.work_cmp_const(OPENING, MINE)
        sb.jump_if(CMP_LT, "early")
        sb.say(1, uid)
        sb.jump("leave")
        sb.label("early")
        sb.say(2, uid)
        sb.label("leave")
        sb.actor_move(uid, [walk_cmd(DIR_UP, 1)])
        sb.actor_move_wait()
        sb.actor_delete(uid)
        sb.flag_set(STRENGTH_GIVEN)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, riley)
    actor(table, events, 1, script, 160, STRENGTH_GIVEN)
    return body, patch_gen5_dialogue_table(text, messages)


def city(archive, zone, events, body, text, table, *, trainers, zone_base):
    raw, messages = scene_data(
        archive,
        zone,
        (*range(10), 27, 28, 29, 31, 32, 34, 35),
        names=("Barry", "[HILBERT]"),
    )
    uid = SCENE_ACTOR_BASE
    actors = {11: uid, 255: ACTOR_UID_PLAYER}

    def bridge(sb):
        start = entry_offset(raw, 1)
        sb.actors_pause()
        sb.player_get_pos()
        for z in range(723, 727):
            sb.work_cmp_const(0x8011, z)
            sb.jump_if(CMP_NE, f"next{z}")
            sb.actor_new(38, z, DIR_RIGHT, uid, BARRY)
            sb.actor_set_gpos(uid, 38, 1, z, DIR_RIGHT)
            sb.jump("approach")
            sb.label(f"next{z}")
        sb.label("approach")
        for offset in (159, 173):
            movement_group(sb, raw, start + offset, actors)
        sb.say(0, uid)
        rival_battle(sb, trainers, CANALAVE_TEAMS)
        sb.say(1, uid)
        movement_group(sb, raw, start + 291, actors)
        sb.work_set_const(OPENING, CHALLENGE)
        sb.jump("leave")
        sb.label("lost")
        sb.party_heal()
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_RIGHT, 1)])
        sb.actor_move_wait()
        sb.label("leave")
        sb.actor_delete(uid)
        end(sb)

    messages[102] = "Sail to Fullmoon Island?"
    body = ferry(events, body, table, messages, zone_base, outward=True)
    waiting = len(table["npcs"]) + 1

    def invite(sb):
        sb.actors_pause()
        sb.actor_new(40, 732, DIR_LEFT, uid, BARRY)
        sb.actor_set_gpos(uid, 40, 1, 732, DIR_LEFT)
        sb.say(2, uid)
        movement_group(sb, raw, entry_offset(raw, 3) + 13, actors)
        sb.actor_delete(uid)
        sb.work_set_const(OPENING, INVITED)
        sb.flag_reset(LOCAL_FLAG)
        sb.actor_add(waiting)
        end(sb)

    body, script, _ = append_script_entry(body, bridge)
    on_step(table, events, 2, BRIDGE, script)
    body, script, _ = append_script_entry(body, invite)

    messages[101] = "Go inside with Barry?"

    def enter(sb):
        sb.actors_pause()
        sb.face_player()
        sb.flag_get(STRENGTH_GIVEN)
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "ready")
        sb.say(3, waiting)
        sb.jump("done")
        sb.label("ready")
        sb.say(4, waiting)
        sb.confirm(101, "done")
        sb.actor_delete(waiting)
        sb.flag_set(LOCAL_FLAG)
        sb.work_set_const(OPENING, MEETING)
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, enter)
    actor(table, events, 18, entry, 16, LOCAL_FLAG)

    def outside(sb):
        start = entry_offset(raw, 4)
        aide, prof, sailor = uid + 1, uid + 2, uid + 3
        people = {11: uid, 12: aide, 13: prof, 14: sailor}
        sb.actors_pause()
        assistant(sb, aide, 39, 720, DIR_DOWN)
        for who, x, z, model, direction in (
            (uid, 37, 723, BARRY, DIR_UP),
            (prof, 38, 720, ROWAN, DIR_DOWN),
            (sailor, 43, 725, ACTOR_BASE + 56, DIR_UP),
        ):
            sb.actor_new(x, z, direction, who, model)
            sb.actor_set_gpos(who, x, 1, z, direction)
        sb.actor_set_gpos(aide, 39, 1, 720, DIR_DOWN)
        for offset, line, who in (
            (2, 5, prof),
            (29, 6, sailor),
            (58, 7, uid),
            (90, 8, prof),
        ):
            movement_group(sb, raw, start + offset, people)
            sb.say(line, who)
            if who == sailor or who == uid:
                movement_group(sb, raw, start + (44 if who == sailor else 76), people)
                sb.actor_delete(who)
        movement_group(sb, raw, start + 111, people)
        sb.say(9, aide)
        sb.actor_delete(aide)
        sb.actor_delete(prof)
        sb.work_set_const(OPENING, VALOR)
        end(sb)

    body, aftermath, _ = append_script_entry(body, outside)

    def enter_city(sb):
        moon.door(sb)
        sb.flag_set(LOCAL_FLAG)
        sb.work_cmp_const(OPENING, INVITED)
        sb.jump_if(CMP_NE, "reset")
        sb.flag_reset(LOCAL_FLAG)
        sb.label("reset")
        for number in range(24):
            sb.flag_reset(PLATFORM_FLAGS + number)
        sb.halt()

    body, night, _ = append_script_entry(body, moon.farewell)
    body, reset, _ = append_script_entry(body, enter_city)
    table["trailer"] = build_init(
        [(2, reset)],
        [
            (OPENING, REWARD, script),
            (OPENING, TREMOR, aftermath),
            (moon.DREAM, moon.AWAKE, night),
        ],
    )
    return body, patch_gen5_dialogue_table(text, messages)


def library(archive, zone, events, body, text, table):
    raw, messages = scene_data(
        archive,
        zone,
        (*range(10), 11, 12, 13, *range(16, 26)),
        names=("Barry", "[HILBERT]"),
    )
    bank = archive.read(f"messages/{zone['text']}.bin")
    for line in (9, 18):
        messages[line] = dialogue(message_words(bank, line), names=("[HILBERT]",))
    start = entry_offset(raw, 1)
    barry, prof, aide = range(SCENE_ACTOR_BASE, SCENE_ACTOR_BASE + 3)
    actors = {2: prof, 3: aide, 4: barry, 255: ACTOR_UID_PLAYER}

    def briefing(sb):
        def move(offset):
            movement_group(sb, raw, start + offset, actors)

        sb.actors_pause()
        sb.actor_new(2, 3, DIR_RIGHT, barry, BARRY)
        sb.actor_new(8, 10, DIR_UP, prof, ROWAN)
        assistant(sb, aide, 7, 10, DIR_UP)
        sb.say(0, barry)
        move(13)
        sb.say(1, barry)
        move(70)
        sb.say(2, prof)
        sb.say(3, barry)
        move(94)
        sb.say(4, prof)
        move(118)
        sb.say(5, prof)
        move(133)
        sb.say(6, prof)
        sb.say(7, barry)
        sb.say(8, prof)
        sb.say(9, aide)
        sb.say(11, prof)
        move(213)
        sb.say(12, prof)
        sb.say(13, aide)
        move(292)
        sb.say(16, prof)
        move(318)
        sb.say(17, barry)
        move(333)
        sb.say(18, prof)
        sb.se_play()
        sb.camera_shake(
            amp_y=4, period=2, steps=6, decay_y=1, decay_start=2, decay_interval=1
        )
        sb.narrate(19)
        sb.say(20, prof)
        sb.say(21, barry)
        move(371)
        sb.narrate(22)
        move(452)
        sb.say(23, barry)
        move(468)
        sb.say(24, prof)
        # The fourth movement in this group targets Platinum's virtual camera.
        for offset, source in ((483, 3), (491, 4), (499, 2)):
            sb.actor_move(*movement(raw, start + offset, source, actors[source]))
        sb.actor_move_wait()
        sb.actor_delete(aide)
        sb.actor_delete(barry)
        move(527)
        sb.say(25, prof)
        move(546)
        sb.actor_delete(prof)
        sb.work_set_const(OPENING, TREMOR)
        end(sb)

    body, script, _ = append_script_entry(body, briefing)
    table["trailer"] = build_init([], [(OPENING, MEETING, script)])
    return body, patch_gen5_dialogue_table(text, messages)


def platforms(archive, level):
    for number, (model, x, _, z, u, _, w, first, last, start, _) in enumerate(
        struct.iter_unpack("<I8BHH", archive.read("canalave/paths.bin"))
    ):
        if first == level:
            yield number, model, x, z, last, u, w, start
        if last == level:
            yield number, model, u, w, first, x, z, 1 - start


def floor_maps(archive, data, lands, matrices, locations, base):
    zones = data["zones"]
    matrix = zones[GYM]["matrix"]
    w, h, chunks, ids = locations[matrix]
    if (w, h, len(zones)) != (1, 1, FLOORS[1]) or matrices[matrix][:2] != bytes(2):
        raise ValueError("Unexpected Canalave Gym layout")
    model, terrain, props = maps.unpack_bw2_wb_chunk(lands[ids[0] - base])
    collision = archive.read("canalave/floors.bin")
    events = data["events"]
    original = events[zones[GYM]["events"]]
    for level, target in enumerate(FLOORS):
        index = matrix
        if level:
            index = len(matrices)
            matrices.append(matrices[matrix])
            locations.append(None)
            zones.append(dict(zones[GYM], matrix=index))
        zones[target]["events"] = len(events)
        events.append(
            dict(
                original,
                objects=[o for o in original["objects"] if o[15] == 10 * level],
                warps=[] if level else original["warps"],
            )
        )
        grid = bytearray(terrain)
        height = level * 160
        slope, offset = maps.quantize_bw2_height_plane(0, 0, height)
        for i, blocked in enumerate(collision[level * 1024 : (level + 1) * 1024]):
            if level == 0 and i == 27 * 32 + 16:
                continue
            struct.pack_into(
                "<HHI",
                grid,
                4 + 8 * i,
                slope << 2,
                offset,
                0x00810001 if blocked else 0x00800000,
            )
        objects = maps.unpack_bw2_props(props)

        def add(mid, x, y, z):
            objects.append(
                dict(
                    resource_id=data["prop_models"].index(mid),
                    x=x * 4096,
                    y=y * 4096,
                    z=-z * 4096,
                    rotation_y=0,
                )
            )

        for floor in range(1, level + 1):
            add(299 + floor, 0, floor * 160, 0)
        # The WB loader drops the absent ends before instantiating props.
        lifts = list(platforms(archive, level))
        grid.extend(struct.pack("<4sI", b"LIFT", len(lifts)))
        for n, mid, x, z, _, _, _, reverse in lifts:
            grid.extend(
                struct.pack("<HH", PLATFORM_FLAGS + n, (z * 32 + x) | reverse << 15)
            )
            add(mid, 16 * x - 248, height, 16 * z - 248)
        new = base + len(lands)
        lands.append(
            maps.pack_bw2_wb_chunk(
                model, grid, maps.pack_bw2_props(objects), strip_embedded_tex=False
            )
        )
        locations[index] = (w, h, chunks, [new])
        matrices[index] = matrices[matrix][:8] + struct.pack("<I", new)


def gym(archive, zone, events, body, text, table, *, trainers, level, zone_base):
    for n, _, x, z, to, u, w, reverse in platforms(archive, level):
        flag = PLATFORM_FLAGS + n

        def ride(sb):
            sb.flag_get(flag)
            sb.work_cmp_const(0x8010, reverse)
            sb.jump_if(CMP_NE, "away")
            if reverse:
                sb.flag_reset(flag)
            else:
                sb.flag_set(flag)
            sb.se_play()
            sb.map_change_core(zone_base + FLOORS[to], u, to * 10, w, DIR_DOWN)
            sb.label("away")
            sb.halt()

        body, script, _ = append_script_entry(body, ride)
        table["triggers"].append(
            make_trigger_record(
                scr_id=script,
                work_id=WORK_LOCAL_SCENE,
                expected_val=0,
                x=x,
                z=z,
                y_px=level * 160,
            )
        )
    if level == 3:
        return gym_battle(
            archive,
            zone,
            events,
            body,
            text,
            table,
            trainers,
            leader_id=BYRON,
            members=(232, 256, 257, 314, 279, 367, 283),
            stage=CHALLENGE,
            leader_obj=4,
            height=480,
            advice_line=None,
            reward_line=4,
            item=418,
            names=("TM91", "Flash Cannon"),
        )
    if level == 0:
        _, messages = scene_data(archive, zone, (6, 7))
        uid = len(table["npcs"]) + 1

        def advice(sb):
            sb.actors_pause()
            sb.face_player()
            sb.work_cmp_const(OPENING, MINE)
            sb.jump_if(CMP_LT, "before")
            sb.say(7, uid)
            sb.jump("done")
            sb.label("before")
            sb.say(6, uid)
            sb.label("done")
            end(sb)

        body, script, _ = append_script_entry(body, advice)
        actor(table, events, 1, script, 0)
        text = patch_gen5_dialogue_table(text, messages)
    return body, text
