"""The Old Chateau television and Eterna's five Rotom motors."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.kanto import LOCAL_FLAG, build_init
from tools.unwritten.sinnoh_actors import ACTOR_BASE, SCENE_ACTOR_BASE
from tools.unwritten.sinnoh_events import encounter
from tools.unwritten.sinnoh_items import SECRET_KEY
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import CMP_EQ, CMP_LT, CMP_NE, DIR_UP

TV, ROOM = 300, 571
CAUGHT, VISIT = 0x51E7, 0x51E8
FOUND, INDEX, FORM, SLOT = range(0x8010, 0x8014)
MOTORS = ((1, 315, 19), (4, 403, 28), (3, 59, 22), (2, 56, 25), (5, 437, 31))


def door(sb):
    sb.emit(struct.pack("<4H", 0xB8, SECRET_KEY, 1, FOUND))
    sb.work_cmp_const(FOUND, 1)
    sb.jump_if(CMP_EQ, "key")
    sb.emit(struct.pack("<5H", 0x1D8, 3, 2047, 0, 2047))
    sb.label("key")


def television(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, range(4))

    def inspect(sb):
        sb.actors_pause()
        sb.work_cmp_const(CAUGHT, 0)
        sb.jump_if(CMP_NE, "quiet")
        sb.emit(struct.pack("<3H", 0xD1, FOUND, INDEX))
        sb.work_cmp_const(FOUND, 4)
        sb.jump_if(CMP_LT, "night")
        sb.work_cmp_const(FOUND, 20)
        sb.jump_if(CMP_LT, "quiet")
        sb.label("night")
        sb.confirm(1, "done")
        sb.narrate(2)
        encounter(sb, 479, 20, CAUGHT)
        sb.label("quiet")
        sb.narrate(0)
        end(sb)

    body, entry, _ = append_script_entry(body, inspect)
    for obj in events["background"]:
        table["bgs"].append(struct.pack("<4H3i", entry, 0, 0, 0, obj[2], obj[4], 0))
    return body, patch_gen5_dialogue_table(text, messages)


def room(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, [13, *range(19, 38)])
    first = len(table["npcs"]) + 1

    def init(sb):
        for i in range(len(MOTORS)):
            sb.flag_reset(LOCAL_FLAG + i)
        sb.emit(struct.pack("<4H", 0x118, 479, FOUND, INDEX))
        sb.work_cmp_const(FOUND, 1)
        sb.jump_if(CMP_NE, "done")
        sb.emit(struct.pack("<3H", 0xFF, FORM, INDEX))
        for i, (old, _, _) in enumerate(MOTORS):
            sb.work_cmp_const(FORM, old)
            sb.jump_if(CMP_NE, f"next{i}")
            sb.flag_set(LOCAL_FLAG + i)
            sb.label(f"next{i}")
        sb.label("done")
        sb.halt()

    body, start, _ = append_script_entry(body, init)

    def visit(sb):
        sb.actors_pause()
        sb.actor_new(7, 9, DIR_UP, SCENE_ACTOR_BASE, ACTOR_BASE + 99)
        for msg in (35, 36, 37):
            sb.say(msg, SCENE_ACTOR_BASE)
        sb.actor_delete(SCENE_ACTOR_BASE)
        sb.work_set_const(VISIT, 2)
        end(sb)

    body, entry, _ = append_script_entry(body, visit)
    table["trailer"] = build_init([(2, start)], [(VISIT, 1, entry)])

    def motor(sb):
        sb.actors_pause()
        sb.emit(struct.pack("<4H", 0x118, 479, FOUND, INDEX))
        sb.work_cmp_const(FOUND, 1)
        sb.jump_if(CMP_NE, "empty")
        sb.emit(struct.pack("<3H", 0xFF, FORM, INDEX))
        sb.work_cmp_const(FORM, form)
        sb.jump_if(CMP_EQ, "recall")
        sb.confirm(line + 1, "cancel")
        sb.work_set_const(SLOT, 0)
        sb.emit(struct.pack("<3H", 0x108, FOUND, INDEX))
        sb.work_cmp_const(FOUND, 4)
        sb.jump_if(CMP_LT, "change")
        for _, special, _ in MOTORS:
            sb.emit(struct.pack("<4H", 0x115, FOUND, special, INDEX))
            sb.work_cmp_const(FOUND, 1)
            sb.jump_if(CMP_EQ, "change")
        sb.emit(struct.pack("<5H", 0x109, FOUND, SLOT, INDEX, move))
        sb.work_cmp_const(FOUND, 1)
        sb.jump_if(CMP_NE, "cancel")
        sb.label("change")
        # The native command passes its last operand to PML as the form.
        sb.emit(struct.pack("<4H", 0x11C, INDEX, SLOT, form))
        for i, (old, _, _) in enumerate(MOTORS):
            sb.work_cmp_const(FORM, old)
            sb.jump_if(CMP_NE, f"next{i}")
            sb.flag_reset(LOCAL_FLAG + i)
            sb.actor_add(first + i)
            sb.label(f"next{i}")
        sb.actor_delete(uid)
        sb.work_cmp_const(VISIT, 0)
        sb.jump_if(CMP_NE, "done")
        sb.work_set_const(VISIT, 1)
        sb.jump("done")
        sb.label("recall")
        sb.confirm(13, "done")
        sb.emit(struct.pack("<4H", 0x11C, INDEX, 0, 0))
        sb.flag_reset(LOCAL_FLAG + index)
        sb.actor_add(uid)
        sb.jump("done")
        sb.label("empty")
        sb.narrate(line)
        sb.jump("done")
        sb.label("cancel")
        sb.narrate(line + 2)
        sb.label("done")
        end(sb)

    for index, (form, move, line) in enumerate(MOTORS):
        uid = len(table["npcs"]) + 1
        body, entry, _ = append_script_entry(body, motor)
        actor(table, events, index, entry, 0, LOCAL_FLAG + index)
        x, z = events["objects"][index][12:14]
        table["bgs"].append(struct.pack("<4H3i", entry, 0, 4, 0, x, z, 0))
    return body, patch_gen5_dialogue_table(text, messages)
