"""Pastoria's rival challenge and Wake's Fen Badge battle."""

import struct
from tools.unwritten import hgss_to_bw2_map as maps, sinnoh_chase as chase
from tools.story.cinematic_director import walk_cmd
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten.kanto import LOCAL_FLAG, WORK_LOCAL_SCENE
from tools.unwritten.sinnoh_actors import ACTOR_BASE, BARRY, SCENE_ACTOR_BASE
from tools.unwritten.sinnoh_hearthome import rival_battle
from tools.unwritten.sinnoh_oreburgh import actor, scene_data, gym_battle, WAKE
from tools.unwritten.sinnoh_trainers import PASTORIA_TEAMS
from tools.unwritten.sinnoh_twinleaf import OPENING, movement_group
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    CMP_EQ,
    CMP_NE,
    UNWRITTEN_WORK_STORY_ACTION,
    DIR_DOWN,
    DIR_LEFT,
    DIR_RIGHT,
    make_trigger_record,
)

CITY, GYM = 120, 122
ARRIVAL, CHALLENGE, FEN, REWARD, MARSH = range(61, 66)


COMBEE_HOUSE = 128
COMBEE_REQUEST = 0x601D


def combee_house(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, range(7))
    if struct.pack("<3H", 0x28, 0x8004, 215) not in raw[entry_offset(raw, 1) :]:
        raise ValueError("Unexpected Combee reward")
    messages[100] = "[HILBERT] received a Macho Brace!"

    def father(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(0, 1)
        end(sb)

    def boy(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(COMBEE_REQUEST, 2)
        sb.jump_if(CMP_EQ, "thanks")
        sb.work_cmp_const(COMBEE_REQUEST, 0)
        sb.jump_if(CMP_NE, "inspect")
        sb.work_set_const(COMBEE_REQUEST, 1)
        sb.say(1, 2)
        sb.jump("done")
        sb.label("inspect")
        sb.work_set_const(UNWRITTEN_WORK_STORY_ACTION, 0x161)
        sb.work_cmp_const(UNWRITTEN_WORK_STORY_ACTION, 0)
        sb.jump_if(CMP_EQ, "none")
        sb.work_cmp_const(UNWRITTEN_WORK_STORY_ACTION, 3)
        sb.jump_if(CMP_NE, "missing")
        sb.say(4, 2)
        sb.emit(struct.pack("<4H", 0xB5, 215, 1, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "full")
        sb.work_set_const(COMBEE_REQUEST, 2)
        sb.narrate(100)
        sb.jump("done")
        for label, line in (("none", 2), ("missing", 3), ("full", 5), ("thanks", 6)):
            sb.label(label)
            sb.say(line, 2)
            sb.jump("done")
        sb.label("done")
        end(sb)

    for obj, talk in enumerate((father, boy)):
        body, entry, _ = append_script_entry(body, talk)
        actor(table, events, obj, entry, 0)
    return body, patch_gen5_dialogue_table(text, messages)


def city(archive, zone, events, body, text, table, *, trainers):
    raw, messages = scene_data(
        archive,
        zone,
        (0, *range(5, 15), *range(17, 27), 28),
        names=("Barry", "[HILBERT]"),
    )
    start = entry_offset(raw, 17)
    uid = SCENE_ACTOR_BASE
    group = {255: ACTOR_UID_PLAYER, 26: uid}

    def meet(sb):
        sb.actors_pause()
        sb.actor_new(595, 819, DIR_DOWN, uid, BARRY)
        sb.actor_set_gpos(uid, 595, 1, 819, DIR_DOWN)
        for offset in (30, 44):
            movement_group(sb, raw, start + offset, group)
        sb.say(5, uid)
        movement_group(sb, raw, start + 73, group)
        rival_battle(sb, trainers, PASTORIA_TEAMS)
        sb.say(6, uid)
        movement_group(sb, raw, start + 183, group)
        sb.work_set_const(OPENING, CHALLENGE)
        sb.jump("leave")
        sb.label("lost")
        sb.party_heal()
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_DOWN, 1)])
        sb.actor_move_wait()
        sb.label("leave")
        sb.actor_delete(uid)
        end(sb)

    def warning(sb):
        start = entry_offset(raw, 18)
        wake = uid + 1
        actors = {26: uid, 27: wake, 255: ACTOR_UID_PLAYER}

        def move(offset):
            movement_group(sb, raw, start + offset, actors)

        sb.actors_pause()
        sb.actor_new(595, 819, DIR_DOWN, uid, BARRY)
        sb.actor_set_gpos(uid, 595, 1, 819, DIR_DOWN)
        move(34)
        sb.say(7, uid)
        move(80)
        sb.actor_new(589, 827, DIR_DOWN, wake, ACTOR_BASE + 128)
        sb.actor_set_gpos(wake, 589, 1, 827, DIR_DOWN)
        move(122)
        for offset, line, speaker in (
            (145, 8, wake),
            (160, 9, uid),
            (176, 10, wake),
            (189, 11, wake),
        ):
            move(offset)
            sb.say(line, speaker)
        sb.say(12, uid)
        move(208)
        sb.say(13, wake)
        move(223)
        sb.actor_delete(wake)
        sb.say(14, uid)
        move(257)
        sb.actor_delete(uid)
        sb.work_set_const(OPENING, MARSH)
        end(sb)

    def explosion(sb, lane):
        start = entry_offset(raw, 20)
        wake, runner = uid + 1, uid + 2
        actors = {26: uid, 27: wake, 21: runner, 255: ACTOR_UID_PLAYER}

        def move(offset):
            movement_group(sb, raw, start + offset, actors)

        sb.actors_pause()
        if lane == 611:
            sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_LEFT, 1)])
            sb.actor_move_wait()
        sb.actor_new(611, 810, DIR_DOWN, wake, ACTOR_BASE + 128)
        sb.actor_set_gpos(wake, 611, 1, 810, DIR_DOWN)
        sb.actor_new(608, 814, DIR_DOWN, uid, BARRY)
        sb.actor_set_gpos(uid, 608, 1, 814, DIR_DOWN)
        move(119)
        sb.say(17, uid)
        move(137)
        sb.say(18, wake)
        move(158)
        sb.narrate(19)
        sb.actor_new(610, 808, DIR_RIGHT, runner, ACTOR_BASE + 124)
        sb.actor_set_gpos(runner, 610, 1, 808, DIR_RIGHT)
        move(8)
        sb.say(20, runner)
        move(228)
        sb.say(21, wake)
        move(241)
        sb.say(22, runner)
        move(48)
        sb.actor_delete(runner)
        sb.say(23, wake)
        move(91)
        sb.say(24, wake)
        move(297)
        sb.actor_delete(wake)
        sb.say(25, uid)
        sb.actor_delete(uid)
        chase.advance(sb, grunt, chase.CHASE)
        end(sb)

    def hold(sb):
        sb.actors_pause()
        sb.actor_new(610, 809, DIR_DOWN, uid, BARRY)
        sb.actor_set_gpos(uid, 610, 1, 809, DIR_DOWN)
        sb.say(26, uid)
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_DOWN, 1)])
        sb.actor_move_wait()
        sb.actor_delete(uid)
        end(sb)

    grunt = len(table["npcs"]) + 1
    for lane in (610, 611):
        body, script, _ = append_script_entry(body, lambda sb: explosion(sb, lane))
        table["triggers"].append(
            make_trigger_record(
                scr_id=script,
                work_id=OPENING,
                expected_val=MARSH,
                x=lane,
                z=810,
                y_px=16,
            )
        )
    body, script, _ = append_script_entry(body, hold)
    for stage in range(chase.CHASE, chase.POTION):
        table["triggers"].append(
            make_trigger_record(
                scr_id=script,
                work_id=OPENING,
                expected_val=stage,
                x=610,
                z=810,
                width=2,
                y_px=16,
            )
        )

    def east(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(28, grunt + 1)
        chase.run(sb, grunt + 1, DIR_RIGHT, 2)
        sb.work_set_const(OPENING, chase.GATE)
        end(sb)

    def guard(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(0, grunt)
        end(sb)

    body, script, _ = append_script_entry(body, meet)
    on_step(table, events, 18, ARRIVAL, script)
    body, script, _ = append_script_entry(body, guard)
    actor(table, events, 21, script, 16, LOCAL_FLAG)
    body, script, _ = append_script_entry(body, east)
    chase.runner(table, script, LOCAL_FLAG + 1, 637, 812, 16)
    body, script, _ = append_script_entry(body, warning)
    body = chase.visibility(
        body,
        table,
        [(ARRIVAL, REWARD), (chase.CHASE, chase.GATE)],
        scenes=[(OPENING, REWARD, script)],
    )
    return body, patch_gen5_dialogue_table(text, messages)


# Each water level has its own map so the native loader restores collision,
# trainer positions and the water model together, including after a reload.
LOW, HIGH = 612, 613
LEVELS = {GYM: 32, LOW: 0, HIGH: 64}
BUTTONS = {2: HIGH, 3: GYM, 4: LOW}


def water_chunk(raw, permissions, row, level, resource):
    model, terrain, props = maps.unpack_bw2_wb_chunk(raw)
    grid = bytearray(terrain)
    for z in range(32):
        if not 2 <= z + row * 32 <= 39:
            continue
        for x in range(1, 26):
            tile = maps.decode_bw2_sec1_tile(terrain, x, z)
            if tile["blocked"] or round(tile["y_world"]) >= level:
                continue
            pos = z * 32 + x
            slope, height = maps.quantize_bw2_height_plane(x, z, level, 0, 1, 0)
            # Only gaps between walkways float. The pool itself stays solid.
            kind = 0x00810001 if permissions[2 * pos] == 0x59 else 0x00800000
            struct.pack_into("<HHI", grid, 4 + 8 * pos, slope << 2, height, kind)
    if row == 0:
        placements = maps.unpack_bw2_props(props)
        placements.append(
            dict(resource_id=resource, x=0, z=0, y=level * 4096, rotation_y=0)
        )
        props = maps.pack_bw2_props(placements)
    return maps.pack_bw2_wb_chunk(model, grid, props, strip_embedded_tex=False)


def water_maps(archive, data, lands, matrices, locations, first):
    zones = data["zones"]
    matrix = zones[GYM]["matrix"]
    w, h, chunks, ids = locations[matrix]
    if (w, h, len(zones)) != (1, 2, LOW) or matrices[matrix][:2] != bytes(2):
        raise ValueError("Unexpected Pastoria Gym layout")
    original = [lands[n - first] for n in ids]
    for target, level in LEVELS.items():
        if target == GYM:
            index = matrix
        else:
            index = len(matrices)
            zones.append(dict(zones[GYM], matrix=index))
            matrices.append(matrices[matrix])
            locations.append(None)
        new_ids = []
        for row, chunk in enumerate(chunks):
            new_ids.append(first + len(lands))
            lands.append(
                water_chunk(
                    original[row],
                    archive.read(f"permissions/{chunk}.per"),
                    row,
                    level,
                    len(data["prop_models"]),
                )
            )
        locations[index] = (w, h, chunks, new_ids)
        matrices[index] = matrices[matrix][:8] + struct.pack("<2I", *new_ids)


def switches(body, table, events, floor, current, zone_base):
    for entry, x, z, *_ in events["triggers"]:
        target = BUTTONS[entry]
        surface = floor(x, z)
        if target == current or surface is None:
            continue
        y = round(surface)

        def press(sb):
            sb.se_play()
            sb.map_change_core(zone_base + target, x, y // 16, z, DIR_DOWN)
            sb.halt()

        body, script, _ = append_script_entry(body, press)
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
        leader_id=WAKE,
        members=(497, 339, 498, 483, 293, 401),
        stage=CHALLENGE,
        leader_obj=0,
        height=64,
        advice_line=6,
        advice_height=64,
        reward_line=4,
        item=1036,
        names=("TM108", "Brine"),
    )
