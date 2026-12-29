"""Barry's trip from Route 201 to Lake Verity after the first battle."""

import struct

from tools.story.cinematic_director import face_cmd, walk_cmd
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.kanto import build_init
from tools.unwritten.sinnoh_actors import ACTOR_BASE, BARRY
from tools.unwritten.sinnoh_scripts import dialogue
from tools.unwritten.sinnoh_twinleaf import OPENING, movement
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    CMP_NE,
    DIR_DOWN,
    DIR_LEFT,
    DIR_UP,
    make_trigger_record,
)

LAKEFRONT = 334
LAKE_VERITY = 311
FOLLOWER = 0xFE
FOLLOW_FLAG = 0x966


def end(sb):
    sb.finish_all()
    sb.actors_unpause()
    sb.halt()


def on_step(table, events, entry, stage, script, *, y=16, work=OPENING):
    (trigger,) = [row for row in events["triggers"] if row[0] == entry]
    _, x, z, w, h, *_ = trigger
    table["triggers"].append(
        make_trigger_record(
            scr_id=script,
            expected_val=stage,
            work_id=work,
            x=x,
            z=z,
            width=w,
            height=h,
            y_px=y,
        )
    )


def road_to_lake(raw, events, body, table, barry):
    start = entry_offset(raw, 15)

    def join(sb):
        sb.actors_pause()
        sb.actor_new(112, 855, DIR_DOWN, barry, BARRY)
        sb.actor_move(*movement(raw, start + 2, 2, barry))
        sb.actor_move_wait()
        sb.say(50, barry)
        sb.player_get_pos()
        for lane in range(110, 114):
            sb.work_cmp_const(0x8010, lane)
            sb.jump_if(CMP_NE, f"next{lane}")
            sb.actor_move(*movement(raw, start + 83 + (lane - 110) * 18, 2, barry))
            sb.jump("ready")
            sb.label(f"next{lane}")
        sb.actor_move(
            barry, [walk_cmd(DIR_DOWN, 1), walk_cmd(DIR_LEFT, 3), face_cmd(DIR_DOWN)]
        )
        sb.label("ready")
        sb.actor_move_wait()
        sb.say(51, barry)
        # PairSet renames the NPC to 0xfe. Keep him across the lakefront
        # boundary without enabling a partner trainer in wild encounters.
        sb.emit(struct.pack("<8H", 0x250, barry, 0, 1, 0, 0, 0x22E, FOLLOWER))
        sb.work_set_const(OPENING, 11)
        end(sb)

    def redirect(sb, number, direction):
        sb.actors_pause()
        sb.flag_get(FOLLOW_FLAG)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "alone")
        sb.say(number, FOLLOWER)
        sb.jump("turn")
        sb.label("alone")
        sb.narrate(number)
        sb.label("turn")
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(direction, 1)])
        sb.actor_move_wait()
        end(sb)

    body, script, _ = append_script_entry(body, join)
    on_step(table, events, 16, 10, script)
    for entry, number, direction in ((3, 52, DIR_UP), (14, 53, DIR_LEFT)):
        body, script, _ = append_script_entry(
            body, lambda sb: redirect(sb, number, direction)
        )
        on_step(table, events, entry, 11, script)
    return body


def lakefront(archive, zone, events, body, text, table, *, zone_base):
    bank = archive.read(f"messages/{zone['text']}.bin")

    def enter(sb):
        sb.actors_pause()
        sb.flag_get(FOLLOW_FLAG)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "alone")
        sb.actor_move(ACTOR_UID_PLAYER, [face_cmd(DIR_DOWN)])
        sb.actor_move_wait()
        sb.say(0, FOLLOWER)
        sb.emit(struct.pack("<3H", 0x251, 0, 0))
        sb.actor_delete(FOLLOWER)
        sb.jump("warp")
        sb.label("alone")
        sb.narrate(0)
        sb.label("warp")
        sb.work_set_const(OPENING, 12)
        sb.map_change_warp(zone_base + LAKE_VERITY, 46, 54, DIR_UP)
        end(sb)

    body, script, _ = append_script_entry(body, enter)
    on_step(table, events, 3, 11, script)
    return body, patch_gen5_dialogue_table(
        text, {0: dialogue(message_words(bank, 0), names=("Barry",))}
    )


def lake_verity(archive, zone, events, body, text, table, *, setup):
    raw = archive.read(f"scripts/{zone['script']}.bin")
    bank = archive.read(f"messages/{zone['text']}.bin")
    messages = {
        i: dialogue(message_words(bank, i), names=("Barry", "[HILBERT]"))
        for i in range(8)
    }
    start = entry_offset(raw, 2)
    cyrus, barry = len(table["npcs"]) + 1, len(table["npcs"]) + 2
    people = {o[0]: o for o in events["objects"]}

    def encounter(sb):
        def move(offset, *actors):
            for index, (source, uid) in enumerate(actors):
                sb.actor_move(*movement(raw, start + offset + 8 * index, source, uid))
            sb.actor_move_wait()

        rival = (5, barry)
        player = (255, ACTOR_UID_PLAYER)
        sb.actors_pause()
        for source, uid in ((4, cyrus), rival):
            obj = people[source]
            sb.actor_new(*obj[12:14], DIR_UP, uid, ACTOR_BASE + obj[1])
        move(4, rival, player)
        sb.say(0, barry)
        sb.camera_take_control()
        sb.camera_pan(48, 43, y_fx=16 * 4096, frames=60)
        sb.say(1, cyrus)
        sb.camera_release(60)
        move(63, (4, cyrus))
        sb.say(2, cyrus)
        move(88, rival, player)
        move(106, (4, cyrus))
        sb.actor_delete(cyrus)
        move(130, player, rival)
        sb.say(3, barry)
        move(156, rival, player)
        sb.say(4, barry)
        sb.narrate(5)
        move(199, rival, player)
        move(223, rival)
        sb.say(6, barry)
        move(244, rival)
        sb.say(7, barry)
        move(268, rival, player)
        sb.actor_delete(barry)
        sb.work_set_const(OPENING, 13)
        end(sb)

    body, script, _ = append_script_entry(body, encounter)
    table["trailer"] = build_init([(2, setup)], [(OPENING, 12, script)])
    return body, patch_gen5_dialogue_table(text, messages)
