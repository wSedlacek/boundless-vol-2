"""Oak's Letter, the Seabreak Path crossing and Flower Paradise."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.kanto import LOCAL_FLAG, WORK_LOCAL_SCENE, build_init
from tools.unwritten.sinnoh_actors import ACTOR_BASE, SCENE_ACTOR_BASE
from tools.unwritten.sinnoh_events import encounter
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_scripts import dialogue, gift
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    CMP_EQ,
    CMP_NE,
    DIR_DOWN,
    DIR_UP,
    UNWRITTEN_WORK_STORY_ACTION as ACTION,
)

ROUTE, PARADISE = 399, 274
MARLEY, PATH, CAUGHT = 0x4581, 0x4582, 0x4583


def field(archive, zone, events, body, text, table, *, base):
    _, messages = scene_data(archive, zone, (0, 2, 4, 7, 9, 10, 11, 12))
    messages[6] = "Oak: Take your time. I'll be here\nwhen you're ready."
    bank = archive.read(f"messages/{zone['text']}.bin")
    for line in (3, 8):
        words = message_words(bank, line)
        pos = words.index(0xFFFE)
        if words[pos + 1 : pos + 5] != [0x11C, 2, 1, 0]:
            raise ValueError("Unexpected gratitude name slot")
        words[pos + 1] = 0x103
        messages[line] = dialogue(words, names=("", "\uf000\u0100\u0001\u0000"))
    messages[100] = messages[8].replace("\uf000\u0100\u0001\u0000", "My Pokémon")
    oak = len(table["npcs"]) + 1
    marley = oak + 1

    def init(sb):
        sb.flag_set(LOCAL_FLAG)
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        sb.flag_get(PATH)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "done")
        sb.emit(struct.pack("<4H", 0xB8, 452, 1, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "done")
        sb.flag_reset(LOCAL_FLAG)
        sb.flag_get(MARLEY)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "done")
        sb.work_set_const(WORK_LOCAL_SCENE, 1)
        sb.label("done")
        sb.halt()

    body, entry, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, entry)], [])

    def greet(sb):
        sb.actors_pause()
        sb.say(9, marley)
        sb.flag_set(MARLEY)
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        end(sb)

    body, entry, _ = append_script_entry(body, greet)
    on_step(table, events, 5, 1, entry, y=64, work=WORK_LOCAL_SCENE)

    def tablet(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(0, oak)
        sb.say(2, oak)
        sb.label("enter")
        sb.work_set_const(ACTION, 0x205)
        sb.work_cmp_const(ACTION, 1)
        sb.jump_if(CMP_EQ, "confirm")
        sb.say(6, oak)
        sb.jump("done")
        sb.label("confirm")
        sb.actor_msg(3, oak)
        sb.yes_no()
        sb.actor_msg_close()
        sb.work_cmp_const(0x8020, 0)
        sb.jump_if(CMP_NE, "enter")
        sb.work_set_const(ACTION, 0x207)
        sb.work_cmp_const(ACTION, 1)
        sb.jump_if(CMP_NE, "done")
        sb.actor_new(911, 491, DIR_DOWN, SCENE_ACTOR_BASE, ACTOR_BASE + 158)
        sb.say(4, oak)
        sb.actor_delete(SCENE_ACTOR_BASE)
        sb.say(11, marley)
        sb.say(12, marley)
        sb.actor_delete(marley)
        sb.actor_delete(oak)
        sb.flag_set(PATH)
        sb.finish_all()
        sb.map_change_warp(base + ROUTE, 911, 492, DIR_UP)
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, tablet)
    actor(table, events, 3, entry, 64, LOCAL_FLAG)

    def talk(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(10, marley)
        end(sb)

    body, entry, _ = append_script_entry(body, talk)
    actor(table, events, 21, entry, 64, LOCAL_FLAG)

    def read(sb):
        sb.actors_pause()
        sb.se_play()
        sb.flag_get(PATH)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "blank")
        sb.work_set_const(ACTION, 0x206)
        sb.work_cmp_const(ACTION, 1)
        sb.jump_if(CMP_NE, "legacy")
        sb.narrate(8)
        sb.jump("done")
        sb.label("legacy")
        sb.narrate(100)
        sb.jump("done")
        sb.label("blank")
        sb.narrate(7)
        sb.label("done")
        end(sb)

    (stone,) = [row for row in events["background"] if row[0] == 3]
    body, entry, _ = append_script_entry(body, read)
    table["bgs"].append(
        struct.pack("<4H3i", entry, 0, stone[8], 0, stone[2], stone[4], 64)
    )
    return body, patch_gen5_dialogue_table(text, messages)


def paradise(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, [0, 1])
    uid = len(table["npcs"]) + 1

    def fight(sb):
        sb.actors_pause()
        sb.say(0, uid)
        encounter(sb, 492, 30, None, uid, caught_flag=CAUGHT)

    body, entry, _ = append_script_entry(body, fight)
    actor(table, events, 0, entry, 80, CAUGHT)
    return body, patch_gen5_dialogue_table(text, messages)


def beauty(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, (9, 10, 11))
    messages.update(
        {100: "[HILBERT] obtained the Gracidea!", 101: "There is no room in the Bag."}
    )
    uid = len(table["npcs"]) + 1

    def flowers(sb):
        sb.actors_pause()
        sb.face_player()
        sb.emit(struct.pack("<4H", 0xB8, 466, 1, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "owned")
        for slot in range(6):
            sb.emit(struct.pack("<4H", 0x110, 0x8010, slot, 5))
            sb.work_cmp_const(0x8010, 492)
            sb.jump_if(CMP_NE, f"next{slot}")
            sb.emit(struct.pack("<4H", 0x110, 0x8010, slot, 0x6D))
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_EQ, "found")
            sb.label(f"next{slot}")
        sb.say(11, uid)
        sb.jump("done")
        sb.label("found")
        sb.say(9, uid)
        gift(sb, 466, 100, failure="done")
        sb.jump("done")
        sb.label("owned")
        sb.say(10, uid)
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, flowers)
    actor(table, events, 3, entry, 80)
    return body, patch_gen5_dialogue_table(text, messages)
