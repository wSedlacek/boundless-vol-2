"""Reforged's Contest Hall gift, Veilstone counter and Hearthome Poffin Case."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.sinnoh_hearthome import POFFIN_CASE, HALL
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    CMP_EQ,
    CMP_NE,
    CMP_GE,
    UNWRITTEN_WORK_STORY_ACTION as ACTION,
)

HOUSE, SHOP = 116, 566
PRICE = 6400
RESULT, MEMBER, CHOICE = 0x8010, 0x8011, 0x8012


def check_case(sb):
    sb.emit(struct.pack("<4H", 0xB8, POFFIN_CASE, 1, RESULT))
    sb.work_cmp_const(RESULT, 0)
    sb.jump_if(CMP_EQ, "missing")


def install(archive, zone, events, body, text, table, *, room):
    uid = len(table["npcs"]) + 1
    if room == HALL:
        raw, messages = scene_data(archive, zone, range(12, 21))
        if struct.pack("<8H", 0x289, 0x800C, 60, 30, 30, 30, 30, 40) not in raw:
            raise ValueError("Unexpected Mild Poffin")
        obj = 9

        def talk(sb):
            sb.actors_pause()
            sb.face_player()
            check_case(sb)
            sb.work_set_const(ACTION, 0x166)
            sb.jump("outcome")
            sb.label("missing")
            sb.work_set_const(ACTION, 0x165)
            sb.label("outcome")
            for line in (12, 18):
                sb.work_cmp_const(ACTION, line)
                sb.jump_if(CMP_EQ, f"line{line}")
            sb.say(13, uid)
            for line in (19, 20):
                sb.work_cmp_const(ACTION, line)
                sb.jump_if(CMP_EQ, f"line{line}")
            sb.narrate(14)
            sb.narrate(15)
            sb.work_cmp_const(ACTION, 17)
            sb.jump_if(CMP_EQ, "line17")
            for line in (16, 17, 12, 18, 19, 20):
                sb.label(f"line{line}")
                sb.say(line, uid)
                sb.jump("done")
            sb.label("done")
            end(sb)

    elif room == SHOP:
        raw, messages = scene_data(archive, zone, (17, 18, *range(20, 35)))
        obj = 2
        for n in range(10):
            name = messages[25 + n]
            messages[25 + n] = name.removesuffix(" Poffin")
            messages[40 + n] = name + "\nLv. 32    Smoothness 20"
            messages[50 + n] = f"Buy a {name}\nfor ${PRICE:,}?"

        def talk(sb):
            sb.actors_pause()
            sb.face_player()
            sb.confirm(17, "cancel")
            check_case(sb)
            sb.say(18, uid)
            sb.label("browse")
            sb.emit(struct.pack("<3H", 0x149, 0xFC, CHOICE))
            for n in range(10):
                sb.work_cmp_const(CHOICE, n)
                sb.jump_if(CMP_NE, f"other{n}")
                sb.confirm(50 + n, "browse")
                sb.jump("pay")
                sb.label(f"other{n}")
            sb.jump("cancel")
            sb.label("pay")
            sb.emit(struct.pack("<3H", 0xFB, RESULT, PRICE))
            sb.work_cmp_const(RESULT, 0)
            sb.jump_if(CMP_EQ, "poor")
            sb.emit(struct.pack("<6H", 0x26, CHOICE, 0x170, 0x2A, ACTION, CHOICE))
            sb.work_cmp_const(ACTION, 1)
            sb.jump_if(CMP_NE, "full")
            sb.emit(struct.pack("<2H", 0xFA, PRICE))
            for name, line in (
                ("sold", 20),
                ("poor", 21),
                ("full", 22),
                ("cancel", 23),
                ("missing", 24),
            ):
                sb.label(name)
                sb.say(line, uid)
                sb.jump("done")
            sb.label("done")
            end(sb)

    else:
        obj = 3
        messages = case_messages(archive)

        def talk(sb):
            feed(sb, uid)

    body, script, _ = append_script_entry(body, talk)
    actor(table, events, obj, script, 0)
    return body, patch_gen5_dialogue_table(text, messages)


def case_messages(archive):
    _, messages = scene_data(archive, {"text": 154, "script": 148}, range(25, 35))
    messages.update(
        {
            35: "Mild Poffin",
            36: "Cancel",
            37: "Your Poffin Case is empty.",
            38: "You need a Poffin Case.\nTry the Pokémon Fan Club.",
            39: "Which Pokémon will you feed?",
            40: "An Egg can’t eat a Poffin.",
            41: "This Pokémon is too full\nto eat another Poffin.",
            42: "Your Pokémon ate the Poffin!",
            43: "Feed this Poffin to your Pokémon?",
            44: "Feed",
            45: "Toss",
            46: "Throw away one of these Poffins?",
            47: "You tossed one Poffin.",
        }
    )
    for line in range(25, 36):
        messages[line] += "  x\uf000\u0100\u0001\u0000"
    return messages


def feed(sb, uid=None):
    def show(line):
        if uid is None:
            sb.narrate(line)
        else:
            sb.say(line, uid)

    sb.actors_pause()
    if uid is not None:
        sb.face_player()
    check_case(sb)
    sb.work_set_const(ACTION, 0x167)
    sb.work_cmp_const(ACTION, 0)
    sb.jump_if(CMP_EQ, "empty")
    sb.list_menu_top_right(res_var=CHOICE, y=1, cancellable=1)
    for n in range(11):
        sb.work_set_const(ACTION, 0x180 + n)
        sb.work_cmp_const(ACTION, 0)
        sb.jump_if(CMP_EQ, f"skip{n}")
        sb.emit(struct.pack("<HBHH", 0x5C, 0, ACTION, 3))
        sb.list_menu_add(25 + n, n)
        sb.label(f"skip{n}")
    sb.list_menu_add(36, 11)
    sb.list_menu_show()
    sb.work_cmp_const(CHOICE, 11)
    sb.jump_if(CMP_GE, "done")
    sb.list_menu_top_right(res_var=RESULT, cancellable=1)
    for value, line in enumerate((44, 45, 36)):
        sb.list_menu_add(line, value)
    sb.list_menu_show()
    sb.work_cmp_const(RESULT, 1)
    sb.jump_if(CMP_EQ, "discard")
    sb.work_cmp_const(RESULT, 0)
    sb.jump_if(CMP_NE, "done")
    show(39)
    sb.emit(struct.pack("<5H", 0x107, 0, RESULT, MEMBER, 0))
    sb.work_cmp_const(RESULT, 0)
    sb.jump_if(CMP_EQ, "done")
    sb.confirm(43, "done")
    sb.emit(struct.pack("<6H", 0x2B, CHOICE, 6, 0x26, CHOICE, 0x190))
    sb.emit(struct.pack("<6H", 0x26, CHOICE, MEMBER, 0x2A, ACTION, CHOICE))
    for result, label in ((1, "success"), (2, "egg"), (3, "full")):
        sb.work_cmp_const(ACTION, result)
        sb.jump_if(CMP_EQ, label)
    sb.jump("empty")
    sb.label("discard")
    sb.confirm(46, "done")
    sb.emit(struct.pack("<6H", 0x26, CHOICE, 0x1D2, 0x2A, ACTION, CHOICE))
    sb.work_cmp_const(ACTION, 1)
    sb.jump_if(CMP_NE, "empty")
    for name, line in (
        ("tossed", 47),
        ("empty", 37),
        ("missing", 38),
        ("egg", 40),
        ("full", 41),
        ("success", 42),
    ):
        sb.label(name)
        show(line)
        sb.jump("done")
    sb.label("done")
    end(sb)
