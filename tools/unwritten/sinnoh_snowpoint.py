"""Snowpoint Gym's native ice course and Icicle Badge battle."""

import struct
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten.kanto import build_init, LOCAL_FLAG
from tools.unwritten.sinnoh_actors import ACTOR_BASE, SCENE_ACTOR_BASE, BARRY
from tools.unwritten.sinnoh_twinleaf import OPENING, movement_group, movement, show_during
from tools.unwritten.sinnoh_verity import on_step, end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.sinnoh_items import HM_ITEMS, inscription, plate_text
from tools.unwritten.sinnoh_scripts import gift
from tools.unwritten.sinnoh_lakes import ACUITY, ICICLE, REWARD, HEADQUARTERS
from tools.unwritten.sinnoh_oreburgh import gym_battle, actor, scene_data
from tools.unwritten.sinnoh_trainers import CANDICE
from tools.unwritten.story_scripts import (
    make_npc_record,
    CMP_EQ,
    CMP_LT,
    CMP_NE,
    DIR_UP,
    DIR_DOWN,
    ACTOR_UID_PLAYER,
)

GYM = 167


LODGE, SOUTH_HOUSE, NORTH_HOUSE = 384, 386, 387
FLOAT_STONE, ICICLE_PLATE, SPELL_TAG = 0x6016, 0x6017, 0x6018


def beds(events, body, table, prompt):
    def rest(sb):
        sb.actors_pause()
        sb.confirm(prompt, "done")
        sb.narrate(prompt + 1)
        sb.dim(0, 16)
        sb.party_heal()
        sb.dim(16, 0)
        sb.narrate(prompt + 2)
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, rest)
    for obj in events["background"]:
        if obj[0] == 3:
            table["bgs"].append(struct.pack("<4H3i", entry, 0, 4, 0, obj[2], obj[4], 0))
    return body


def lodge(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, range(9))
    messages[100] = "[HILBERT] received a Float Stone!"
    messages[101] = "There is no room in the Bag."
    hiker = len(table["npcs"]) + 1

    def rest(sb):
        sb.actors_pause()
        sb.face_player()
        sb.confirm(0, "decline")
        sb.dim(0, 16)
        sb.party_heal()
        sb.dim(16, 0)
        sb.say(1, hiker)
        sb.jump("done")
        sb.label("decline")
        sb.say(2, hiker)
        sb.label("done")
        end(sb)

    def bundled(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(3, hiker + 1)
        sb.work_cmp_const(FLOAT_STONE, 1)
        sb.jump_if(CMP_EQ, "explain")
        sb.say(7, hiker + 1)
        gift(sb, 539, 100, failure="done", unique=False)
        sb.work_set_const(FLOAT_STONE, 1)
        sb.label("explain")
        sb.say(8, hiker + 1)
        sb.label("done")
        end(sb)

    for obj, talk in enumerate((rest, bundled)):
        body, entry, _ = append_script_entry(body, talk)
        actor(table, events, obj, entry, 0)
    body = beds(events, body, table, 4)
    return body, patch_gen5_dialogue_table(text, messages)


def cabin(archive, zone, events, body, text, table, *, north):
    _, messages = scene_data(archive, zone, range(2 if north else 3))
    messages[100] = "[HILBERT] received " + (
        "a Spell Tag!" if north else "an Icicle Plate!"
    )
    messages[101] = "There is no room in the Bag."
    if not north:
        plate_text(archive, messages, 102)
    uid = len(table["npcs"]) + 1
    receipt = SPELL_TAG if north else ICICLE_PLATE

    def talk(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(receipt, 1)
        sb.jump_if(CMP_EQ, "repeat")
        if not north:
            sb.emit(struct.pack("<4H", 0xB8, HM_ITEMS[427], 1, 0x8010))
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_EQ, "found")
            sb.say(0, uid)
            sb.jump("done")
            sb.label("found")
        sb.say(0 if north else 1, uid)
        gift(sb, 247 if north else 302, 100, failure="done", unique=False)
        sb.work_set_const(receipt, 1)
        if north:
            sb.jump("done")
        else:
            inscription(sb, 102)
        sb.label("repeat")
        sb.say(1 if north else 2, uid)
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, talk)
    actor(table, events, 0, entry, 0, LOCAL_FLAG if north else 0)
    if north:

        def init(sb):
            sb.flag_set(LOCAL_FLAG)
            sb.work_cmp_const(SPELL_TAG, 1)
            sb.jump_if(CMP_EQ, "done")
            sb.flag_reset(LOCAL_FLAG)
            sb.label("done")
            sb.halt()

        body, entry, _ = append_script_entry(body, init)
        table["trailer"] = build_init([(2, entry)], [])
    return body, patch_gen5_dialogue_table(text, messages)


def gym(archive, zone, events, body, text, table, *, trainers, floor):
    body, text = gym_battle(
        archive,
        zone,
        events,
        body,
        text,
        table,
        trainers,
        leader_id=CANDICE,
        members=(827, 270, 271, 269, 828, 268),
        stage=ACUITY,
        leader_obj=0,
        height=64,
        advice_line=6,
        advice_height=48,
        reward_line=4,
        item=1042,
        names=("TM114", "Avalanche"),
    )
    # FieldPlayerGrid checks this UID range only when sliding in this room.
    balls = [obj for obj in events["objects"] if obj[1] == 118]
    if len(balls) != 19 or len(table["npcs"]) >= 128:
        raise ValueError("Unexpected Snowpoint snowball layout")
    for uid, ball in enumerate(balls, 128):
        x, z = ball[12:14]
        table["npcs"].append(
            make_npc_record(
                uid=uid,
                obj_id=ACTOR_BASE + 118,
                scr_id=0,
                x=x,
                z=z,
                y_fx=round(floor(x, z) * 4096),
            )
        )
    return body, text


ROUTE, FRONT, LAKE, CENTER = 385, 340, 318, 168
MAYLENE_SEEN, BARRY_SEEN = 0x4571, 0x4572


def route(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, (0, 1))
    uid = SCENE_ACTOR_BASE
    start = entry_offset(raw, 3)

    def visit(sb):
        sb.flag_get(MAYLENE_SEEN)
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "skip")
        sb.actors_pause()
        sb.player_get_pos()
        sb.work_cmp_const(0x8010, 302)
        sb.jump_if(CMP_NE, "east")
        sb.actor_new(302, 378, DIR_UP, uid, ACTOR_BASE + 129)
        sb.actor_set_gpos(uid, 302, 2, 378, DIR_UP)
        sb.jump("talk")
        sb.label("east")
        sb.actor_new(303, 378, DIR_UP, uid, ACTOR_BASE + 129)
        sb.actor_set_gpos(uid, 303, 2, 378, DIR_UP)
        sb.label("talk")
        sb.say(0, uid)
        actors = {15: uid, 255: ACTOR_UID_PLAYER}
        movement_group(sb, raw, start + 50, actors)
        movement_group(sb, raw, start + 60, actors)
        sb.say(1, uid)
        sb.player_get_pos()
        sb.work_cmp_const(0x8010, 302)
        sb.jump_if(CMP_NE, "left")
        movement_group(sb, raw, start + 149, actors)
        sb.jump("done")
        sb.label("left")
        movement_group(sb, raw, start + 169, actors)
        sb.label("done")
        sb.actor_delete(uid)
        sb.flag_set(MAYLENE_SEEN)
        end(sb)
        sb.label("skip")
        sb.halt()

    body, script, _ = append_script_entry(body, visit)
    on_step(table, events, 4, ACUITY, script, y=32)
    return body, patch_gen5_dialogue_table(text, messages)


def center(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, (0, 1))
    uid = len(table["npcs"]) + 1

    def talk(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, ICICLE)
        sb.jump_if(CMP_LT, "before")
        sb.say(1, uid)
        sb.jump("done")
        sb.label("before")
        sb.say(0, uid)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, talk)
    actor(table, events, 4, script, 0, LOCAL_FLAG)
    body = show_during(body, table, ACUITY, HEADQUARTERS)
    return body, patch_gen5_dialogue_table(text, messages)


def front(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, (0,), names=("Barry", "[HILBERT]"))
    uid = SCENE_ACTOR_BASE

    def barry(sb):
        sb.flag_get(BARRY_SEEN)
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "skip")
        sb.actors_pause()
        sb.actor_new(310, 237, DIR_DOWN, uid, BARRY)
        sb.actor_set_gpos(uid, 310, 6, 237, DIR_DOWN)
        sb.camera_take_control()
        sb.camera_pan(310, 237, y_fx=96 * 4096, frames=35)
        sb.say(0, uid)
        movement_group(sb, raw, entry_offset(raw, 3) + 41, {2: uid})
        sb.actor_delete(uid)
        sb.camera_release(35)
        sb.flag_set(BARRY_SEEN)
        end(sb)
        sb.label("skip")
        sb.halt()

    body, script, _ = append_script_entry(body, barry)
    on_step(table, events, 4, ACUITY, script, y=32)

    def select(sb):
        sb.work_cmp_const(OPENING, ICICLE)
        sb.jump_if(CMP_LT, "done")
        for i, door in enumerate(events["warps"]):
            if door[2] == 317:
                sb.emit(struct.pack("<5H", 0x1D8, i, 2047, 0, 2047))
        sb.label("done")
        sb.halt()

    body, script, _ = append_script_entry(body, select)
    table["trailer"] = build_init([(2, script)], [])
    return body, patch_gen5_dialogue_table(text, messages)


def lake(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, range(6), names=("Barry",))
    start = entry_offset(raw, 0)
    jupiter, barry = SCENE_ACTOR_BASE, SCENE_ACTOR_BASE + 1

    def defeat(sb):
        sb.actors_pause()
        sb.actor_new(17, 44, DIR_DOWN, jupiter, ACTOR_BASE + 123)
        sb.actor_new(17, 45, DIR_UP, barry, BARRY)
        sb.actor_set_gpos(jupiter, 17, 1, 44, DIR_DOWN)
        sb.actor_set_gpos(barry, 17, 1, 45, DIR_UP)
        sb.camera_take_control()
        sb.camera_pan(17, 45, y_fx=16 * 4096, frames=40)
        sb.say(0, barry)
        sb.say(1, jupiter)
        sb.say(2, jupiter)
        sb.actor_delete(jupiter)
        for offset, line in ((178, 3), (196, 4), (217, 5)):
            sb.actor_move(*movement(raw, start + offset, 2, barry))
            sb.actor_move_wait()
            sb.say(line, barry)
        movement_group(sb, raw, start + 232, {2: barry, 255: ACTOR_UID_PLAYER})
        sb.actor_delete(barry)
        sb.camera_release(35)
        sb.work_set_const(OPENING, HEADQUARTERS)
        end(sb)

    body, script, _ = append_script_entry(body, defeat)
    table["trailer"] = build_init([], [(OPENING, REWARD, script)])
    return body, patch_gen5_dialogue_table(text, messages)
