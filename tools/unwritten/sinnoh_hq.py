"""Return to Veilstone after Lake Acuity and free the lake trio."""

import struct

from tools.story.cinematic_director import walk_cmd
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten.kanto import LOCAL_FLAG, build_init
from tools.unwritten.sinnoh_actors import ACTOR_BASE
from tools.unwritten.sinnoh_celestic import challenge
from tools.unwritten.sinnoh_chase import visibility
from tools.unwritten.sinnoh_lakes import HEADQUARTERS
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_scripts import gift
from tools.unwritten.sinnoh_twinleaf import OPENING, movement_group, show_during
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    CMP_NE,
    CMP_EQ,
    CMP_LT,
    CMP_GE,
    DIR_RIGHT,
    DIR_UP,
    DIR_DOWN,
    make_npc_record,
)

KEY, MEET, INFILTRATE, SPEECH, BALL, LAB, BUTTON, FREE = range(
    HEADQUARTERS + 1, HEADQUARTERS + 9
)
HALL, OFFICE, CHAMBER = 569, 308, 494
LOBBY = 305
DOORS = {LOBBY: 9, 307: 1, 308: 5, 310: 2}
GALACTIC_KEY = 440


def street(body, table, events, messages):
    grunt = len(table["npcs"]) + 1
    looker = grunt + 1

    def offer(sb):
        sb.actor_msg(38, looker)
        sb.yes_no()
        sb.actor_msg_close()
        sb.work_cmp_const(0x8020, 0)
        sb.jump_if(CMP_NE, "later")
        sb.say(39, looker)
        sb.actor_delete(looker)
        sb.work_set_const(OPENING, MEET)
        sb.jump("done")
        sb.label("later")
        sb.say(40, looker)
        sb.label("done")
        end(sb)

    def flee(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(36, grunt)
        sb.say(37, grunt)
        sb.actor_delete(grunt)
        sb.flag_reset(LOCAL_FLAG + 4)
        sb.actor_add(looker)
        sb.actor_set_gpos(looker, 721, 5, 593, DIR_DOWN)
        sb.work_set_const(OPENING, KEY)
        sb.say(41, looker)
        offer(sb)

    def retry(sb):
        sb.actors_pause()
        sb.face_player()
        offer(sb)

    body, script, _ = append_script_entry(body, flee)
    actor(table, events, 23, script, 80, LOCAL_FLAG + 3)
    body, script, _ = append_script_entry(body, retry)
    table["npcs"].append(
        make_npc_record(
            uid=looker,
            obj_id=ACTOR_BASE + 213,
            scr_id=script,
            x=721,
            z=593,
            y_fx=80 * 4096,
            flag=LOCAL_FLAG + 4,
        )
    )
    return body


def warehouse(body, table, events, raw, looker, door_flag):
    def enter(sb):
        sb.actors_pause()
        sb.say(4, looker)
        sb.say(5, looker)
        movement_group(
            sb, raw, entry_offset(raw, 4) + 94, {2: looker + 1, 3: looker + 2}
        )
        sb.actor_delete(looker + 1)
        sb.actor_delete(looker + 2)
        sb.flag_set(door_flag)
        sb.say(6, looker)
        sb.actor_delete(looker)
        sb.work_set_const(OPENING, INFILTRATE)
        end(sb)

    body, script, _ = append_script_entry(body, enter)
    on_step(table, events, 5, MEET, script, y=0)
    return body


def interior(archive, zone, events, body, text, table, *, index, trainers, restored):
    messages = {}
    if index in DOORS:
        line = DOORS[index]
        _, messages = scene_data(archive, zone, range(line, line + 3))
        doors = [o for o in events["objects"] if o[1] == 202]
        left = len(table["npcs"]) + 1
        flag = 0x4573 + doors[0][4] - 548

        def unlock(sb):
            sb.actors_pause()
            sb.emit(struct.pack("<4H", 0xB8, GALACTIC_KEY, 1, 0x8010))
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_NE, "locked")
            sb.confirm(line + 1, "done")
            sb.flag_set(flag)
            sb.actor_delete(left)
            sb.actor_delete(left + 1)
            sb.narrate(line + 2)
            sb.jump("done")
            sb.label("locked")
            sb.narrate(line)
            sb.label("done")
            end(sb)

        body, script, _ = append_script_entry(body, unlock)
        for obj in doors:
            actor(table, events, obj[0], script, 0, flag)
    intervals = [(INFILTRATE, FREE), (SPEECH, LAB)]
    if index == LOBBY:
        _, dialogue = scene_data(archive, zone, range(9))
        messages.update(dialogue)
        for obj, line in ((0, 0), (1, 2), (8, 4), (7, 6), (9, 8)):
            uid = len(table["npcs"]) + 1

            def talk(sb):
                sb.actors_pause()
                sb.face_player()
                if line != 8:
                    sb.work_cmp_const(OPENING, restored)
                    sb.jump_if(CMP_LT, "before")
                    sb.say(line + 1, uid)
                    sb.jump("done")
                    sb.label("before")
                sb.say(line, uid)
                sb.label("done")
                end(sb)

            body, script, _ = append_script_entry(body, talk)
            actor(table, events, obj, script, 0, LOCAL_FLAG + 2 if line == 8 else 0)
        intervals.append((restored, 0x7FFF))
    if index == OFFICE:
        _, dialogue = scene_data(archive, zone, range(5))
        messages.update(dialogue)
        messages[100] = "[HILBERT] obtained a Master Ball!"
        messages[101] = "There is no room in the Bag."
        uid = len(table["npcs"]) + 1

        def cyrus(sb):
            sb.actors_pause()
            sb.work_cmp_const(OPENING, BALL)
            sb.jump_if(CMP_EQ, "reward")
            sb.say(0, uid)
            sb.say(1, uid)
            challenge(sb, trainers[403 + 2999])
            sb.say(2, uid)
            sb.work_set_const(OPENING, BALL)
            sb.label("reward")
            gift(sb, 1, 100, failure="done", unique=False)
            sb.say(3, uid)
            sb.say(4, uid)
            sb.actor_delete(uid)
            sb.work_set_const(OPENING, LAB)
            sb.jump("done")
            sb.label("lost")
            sb.party_heal()
            sb.label("done")
            end(sb)

        body, script, _ = append_script_entry(body, cyrus)
        actor(table, events, 0, script, 0, LOCAL_FLAG + 1)
        on_step(table, events, 1, SPEECH, script, y=0)
    body = visibility(body, table, intervals)
    return body, patch_gen5_dialogue_table(text, messages) if messages else text


def hall(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, range(7))
    looker = len(table["npcs"]) + 1
    boss = looker + 1
    actor(table, events, 3, 0, 0, LOCAL_FLAG)
    actor(table, events, 2, 0, 64, LOCAL_FLAG)
    crowd = []
    seen = set()
    for obj in events["objects"]:
        if obj[1] not in (124, 125, 248, 249):
            continue
        x, z = obj[12:14]
        if (x, z) in seen:
            continue
        seen.add((x, z))
        uid = len(table["npcs"]) + 1
        crowd.append(uid)
        table["npcs"].append(
            make_npc_record(
                uid=uid,
                obj_id=ACTOR_BASE + 124 + (obj[1] & 1),
                scr_id=0,
                x=x,
                z=z,
                direction=DIR_UP,
                flag=LOCAL_FLAG,
            )
        )

    def speech(sb):
        sb.actors_pause()
        sb.say(0, looker)
        sb.camera_take_control()
        sb.camera_pan(17, 5, y_fx=64 * 4096, frames=48)
        for line in (1, 2, 3):
            sb.say(line, boss)
        sb.narrate(4)
        sb.narrate(5)
        sb.actor_delete(boss)
        sb.camera_release(40)
        for uid in crowd:
            sb.actor_delete(uid)
        sb.say(6, looker)
        sb.actor_delete(looker)
        sb.work_set_const(OPENING, SPEECH)
        end(sb)

    body, script, _ = append_script_entry(body, speech)
    on_step(table, events, 1, INFILTRATE, script, y=0)
    body = show_during(body, table, INFILTRATE, SPEECH)
    return body, patch_gen5_dialogue_table(text, messages)


def chamber(archive, zone, events, body, text, table, *, trainers):
    _, messages = scene_data(archive, zone, range(19))
    saturn = len(table["npcs"]) + 1
    charon = saturn + 1

    def fight(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, BUTTON)
        sb.jump_if(CMP_EQ, "repeat")
        sb.say(0, saturn)
        challenge(sb, trainers[409 + 2999])
        sb.say(1, saturn)
        sb.actor_move(saturn, [walk_cmd(DIR_RIGHT, 1)])
        sb.actor_move_wait()
        sb.work_set_const(OPENING, BUTTON)
        sb.label("repeat")
        sb.say(2, saturn)
        sb.jump("done")
        sb.label("lost")
        sb.party_heal()
        sb.label("done")
        end(sb)

    def scientist(sb):
        sb.actors_pause()
        sb.face_player()
        for line in range(5, 10):
            sb.say(line, charon if line % 2 else saturn)
        end(sb)

    body, script, _ = append_script_entry(body, fight)
    actor(table, events, 0, script, 0, LOCAL_FLAG)
    body, script, _ = append_script_entry(body, scientist)
    actor(table, events, 4, script, 0, LOCAL_FLAG)
    for obj in (1, 2, 3):

        def inspect(sb):
            sb.actors_pause()
            sb.work_cmp_const(OPENING, FREE)
            sb.jump_if(CMP_GE, "empty")
            sb.narrate(16 - obj)
            end(sb)
            sb.label("empty")
            sb.narrate(19 - obj)
            end(sb)

        body, entry, _ = append_script_entry(body, inspect)
        actor(table, events, obj, entry, 0, LOCAL_FLAG)
        _, _, x, _, z, *_ = next(
            row for row in events["background"] if row[0] == 7 - obj
        )
        table["bgs"].append(struct.pack("<4H3i", entry, 0, 0, 0, x, z, 0))

    def reminder(sb):
        sb.actors_pause()
        sb.say(4, saturn)
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_UP, 1)])
        sb.actor_move_wait()
        end(sb)

    body, entry, _ = append_script_entry(body, reminder)
    on_step(table, events, 14, BUTTON, entry, y=0)

    def release(sb):
        sb.actors_pause()
        sb.work_cmp_const(OPENING, BUTTON)
        sb.jump_if(CMP_NE, "used")
        sb.confirm(10, "done")
        sb.narrate(11)
        for uid in range(charon + 1, charon + 4):
            sb.actor_delete(uid)
        sb.say(3, saturn)
        sb.actor_delete(saturn)
        sb.actor_delete(charon)
        sb.work_set_const(OPENING, FREE)
        sb.jump("done")
        sb.label("used")
        sb.narrate(12)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, release)
    table["bgs"].append(struct.pack("<4H3i", script, 0, 0, 0, 8, 5, 0))

    def init(sb):
        sb.flag_set(LOCAL_FLAG)
        sb.work_cmp_const(OPENING, LAB)
        sb.jump_if(CMP_LT, "done")
        sb.work_cmp_const(OPENING, FREE)
        sb.jump_if(CMP_GE, "done")
        sb.flag_reset(LOCAL_FLAG)
        sb.work_cmp_const(OPENING, BUTTON)
        sb.jump_if(CMP_NE, "done")
        sb.emit(struct.pack("<6H", 0x1D9, saturn, DIR_DOWN, 9, 0, 6))
        sb.label("done")
        sb.halt()

    body, script, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, script)], [])
    return body, patch_gen5_dialogue_table(text, messages)
