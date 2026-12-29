"""Eterna's statue and HM01 scenes can occur either side of the Gym battle."""

import struct
from tools.unwritten.kanto import LOCAL_FLAG, WORK_LOCAL_SCENE, build_init
from tools.unwritten.sinnoh_galactic import BIKING
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten.sinnoh_actors import SCENE_ACTOR_BASE, ACTOR_BASE, BARRY
from tools.unwritten.sinnoh_oreburgh import actor, scene_data, fossil_names
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.sinnoh_scripts import gift, dialogue
from tools.unwritten.sinnoh_twinleaf import OPENING, movement, movement_group
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    CMP_NE,
    CMP_EQ,
    CMP_LT,
    DIR_DOWN,
    DIR_RIGHT,
    make_npc_record,
    DIR_UP,
    DIR_LEFT,
    make_trigger_record,
)

CITY = 65
STATUE = 0x51DC
CUT = 420
HOUSE = 84
EGG_OFFERED, EGG_TAKEN = 0x4586, 0x4587
EGG_REMINDER = 0x458A


def city(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, range(1, 6), names=("Barry", "[HILBERT]"))
    # The impact text switches font size twice in Platinum.
    impact = message_words(archive.read(f"messages/{zone['text']}.bin"), 0)
    if impact[:4] != [65534, 65281, 1, 200] or impact[-6:-2] != [65534, 65281, 1, 100]:
        raise ValueError("Unexpected Eterna impact text")
    messages[0] = dialogue(impact[4:-6] + [0xFFFF])
    _, cynthia_lines = scene_data(archive, zone, range(6, 9))
    messages.update(cynthia_lines)
    messages[100] = "[HILBERT] obtained HM01!"
    messages[101] = "There is no room in the Bag."
    barry = SCENE_ACTOR_BASE
    cyrus = barry + 1
    cynthia = barry
    actors = {33: barry, 32: cyrus, 255: ACTOR_UID_PLAYER}

    def statue(sb):
        start = entry_offset(raw, 24)
        sb.actors_pause()
        sb.actor_new(299, 533, DIR_UP, barry, BARRY)
        sb.actor_set_gpos(barry, 299, 7, 533, DIR_UP)
        sb.player_get_pos()
        for lane in range(3):
            sb.work_cmp_const(0x8011, 523 + lane)
            sb.jump_if(CMP_NE, f"next{lane}")
            movement_group(sb, raw, start + 91 + 56 * lane, actors)
            sb.narrate(0)
            sb.say(1, barry)
            for at in (320, 348):
                movement_group(sb, raw, start + at + 64 * lane, actors)
            sb.jump("arrive")
            sb.label(f"next{lane}")
        sb.label("arrive")
        sb.say(2, barry)
        sb.actor_new(327, 526, DIR_UP, cyrus, ACTOR_BASE + 120)
        sb.actor_set_gpos(cyrus, 327, 9, 526, DIR_UP)
        sb.say(3, cyrus)
        sb.actor_move(*movement(raw, start + 555, 32, cyrus))
        sb.actor_move_wait()
        sb.say(4, cyrus)
        movement_group(sb, raw, start + 592, actors)
        sb.actor_delete(cyrus)
        movement_group(sb, raw, start + 646, actors)
        sb.say(5, barry)
        movement_group(sb, raw, start + 682, actors)
        sb.actor_delete(barry)
        sb.work_set_const(STATUE, 1)
        end(sb)

    def meet(sb):
        sb.actors_pause()
        start = entry_offset(raw, 0)
        group = {12: cynthia, 255: ACTOR_UID_PLAYER}
        sb.player_get_pos()
        for i in range(6):
            north = i < 3
            sb.work_cmp_const(0x8011, 522 if north else 520 + i)
            sb.jump_if(CMP_NE, f"skip{i}")
            if north:
                sb.work_cmp_const(0x8010, 304 + i)
                sb.jump_if(CMP_NE, f"skip{i}")
            x, z = (313 + i, 524) if north else (313, 520 + i)
            sb.actor_new(x, z, DIR_LEFT, cynthia, ACTOR_BASE + 138)
            sb.actor_set_gpos(cynthia, x, 7, z, DIR_LEFT)
            for at in (396, 406, 440) if north else (418, 428, 452):
                if at in (440, 452):
                    sb.say(6, cynthia)
                movement_group(sb, raw, start + at, group)
            sb.jump("gift")
            sb.label(f"skip{i}")
        sb.label("gift")
        sb.say(7, cynthia)
        gift(sb, CUT, 100, failure="done", alternate=(messages, 239, "a Miracle Seed"))
        sb.say(8, cynthia)
        sb.player_get_pos()
        for i in range(6):
            north = i < 3
            sb.work_cmp_const(0x8011, 522 if north else 520 + i)
            sb.jump_if(CMP_NE, f"exit{i}")
            if north:
                sb.work_cmp_const(0x8010, 304 + i)
                sb.jump_if(CMP_NE, f"exit{i}")
            movement_group(sb, raw, start + 464 + i * 26, group)
            sb.jump("clear")
            sb.label(f"exit{i}")
        sb.label("clear")
        sb.work_set_const(STATUE, 2)
        sb.label("done")
        sb.actor_delete(cynthia)
        end(sb)

    for entry, stage, fn in [(25, 0, statue), (1, 1, meet)]:
        body, script, _ = append_script_entry(body, fn)
        for number, x, z, w, h, *_ in events["triggers"]:
            if number == entry:
                table["triggers"].append(
                    make_trigger_record(
                        scr_id=script,
                        expected_val=stage,
                        work_id=STATUE,
                        x=x,
                        z=z,
                        width=w,
                        height=h,
                        y_px=112,
                    )
                )
    _, extra = scene_data(archive, zone, (9, 10, 11, 12, 13, 14, 16))
    messages.update(extra)
    messages[102] = "[HILBERT] received a Pokémon Egg!"
    waiting = len(table["npcs"]) + 1

    def init(sb):
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        sb.flag_set(LOCAL_FLAG)
        sb.work_cmp_const(OPENING, BIKING)
        sb.jump_if(CMP_LT, "done")
        sb.flag_get(EGG_TAKEN)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "done")
        sb.flag_reset(LOCAL_FLAG)
        sb.label("done")
        sb.halt()

    body, entry, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, entry)], [])

    def egg(sb, *, approach=False):
        if approach:
            sb.work_cmp_const(OPENING, BIKING)
            sb.jump_if(CMP_LT, "skip")
            sb.flag_get(EGG_OFFERED)
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_EQ, "skip")
        sb.actors_pause()
        if not approach:
            sb.face_player()
        sb.flag_set(EGG_OFFERED)
        sb.confirm(9 if approach else 14, "decline")
        sb.emit(struct.pack("<4H", 0x10F, 0x8010, 175, 0))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "full")
        sb.say(10, waiting)
        sb.narrate(102)
        sb.say(16, waiting)
        sb.flag_set(EGG_TAKEN)
        sb.actor_delete(waiting)
        end(sb)
        sb.label("full")
        sb.say(11, waiting)
        end(sb)
        sb.label("decline")
        sb.say(12, waiting)
        end(sb)
        if approach:
            sb.label("skip")
            sb.halt()

    body, entry, _ = append_script_entry(body, egg)
    table["npcs"].append(
        make_npc_record(
            uid=waiting,
            obj_id=ACTOR_BASE + 138,
            scr_id=entry,
            x=308,
            z=540,
            y_fx=112 * 4096,
            direction=DIR_DOWN,
            flag=LOCAL_FLAG,
        )
    )
    body, entry, _ = append_script_entry(body, lambda sb: egg(sb, approach=True))
    on_step(table, events, 26, 0, entry, y=112, work=WORK_LOCAL_SCENE)

    def reminder(sb):
        sb.flag_get(EGG_OFFERED)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "skip")
        sb.flag_get(EGG_TAKEN)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "skip")
        sb.player_get_dir()
        sb.work_cmp_const(0x8010, DIR_RIGHT)
        sb.jump_if(CMP_NE, "skip")
        sb.flag_get(EGG_REMINDER)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "skip")
        sb.actors_pause()
        sb.flag_set(EGG_REMINDER)
        sb.say(13, waiting)
        end(sb)
        sb.label("skip")
        sb.halt()

    body, entry, _ = append_script_entry(body, reminder)
    on_step(table, events, 27, 0, entry, y=112, work=WORK_LOCAL_SCENE)

    return body, patch_gen5_dialogue_table(text, messages)


# Work formerly held the last surface zone. Only 1 denotes a claimed gift.
FOSSIL_GIVEN = 0x50B0
STAR_PIECE = 91


def collector(archive, zone, events, body, text, table):
    names = fossil_names(archive)
    messages = {
        0: "I collect Fossils from all over Sinnoh.[PAGE]Pick one for your team. It's yours!",
        1: "I'll trade you a Fossil for a Star Piece.[PAGE]Which one would you like?",
        2: "Bring me a Star Piece next time and\nI'll trade you another Fossil.",
        3: "The Oreburgh Mining Museum can\nbring that Fossil back to life!",
        4: "Cancel",
        101: "There is no room in the Bag.",
        **names,
    }
    uid = len(table["npcs"]) + 1

    def receive(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(FOSSIL_GIVEN, 1)
        sb.jump_if(CMP_NE, "free")
        sb.emit(struct.pack("<4H", 0xB8, STAR_PIECE, 1, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "empty")
        sb.say(1, uid)
        sb.jump("choose")
        sb.label("free")
        sb.say(0, uid)
        sb.label("choose")
        sb.list_menu_top_right(cancellable=1)
        for item in names:
            sb.list_menu_add(item, item)
        sb.list_menu_add(4, 0)
        sb.list_menu_show()
        for item, name in names.items():
            messages[100 + item] = f"[HILBERT] received {name}!"
            sb.work_cmp_const(0x8020, item)
            sb.jump_if(CMP_NE, f"skip{item}")
            gift(sb, item, 100 + item, unique=False, failure="done")
            sb.work_cmp_const(FOSSIL_GIVEN, 1)
            sb.jump_if(CMP_NE, "claim")
            sb.emit(struct.pack("<4H", 0xB6, STAR_PIECE, 1, 0x8010))
            sb.jump("claim")
            sb.label(f"skip{item}")
        sb.jump("done")
        sb.label("claim")
        sb.work_set_const(FOSSIL_GIVEN, 1)
        sb.say(3, uid)
        sb.jump("done")
        sb.label("empty")
        sb.say(2, uid)
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, receive)
    actor(table, events, 2, entry, 0)
    return body, patch_gen5_dialogue_table(text, messages)
