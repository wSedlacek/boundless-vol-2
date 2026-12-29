"""Eldritch's son, the Lunar Wing and the Harbor Inn dream."""

import struct
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.kanto import (
    LOCAL_FLAG,
    build_init,
    OP_WILD_BATTLE,
    OP_WILD_RESULT,
    OP_WILD_BATTLE_END,
    OP_WILD_IS_VICTORY,
    WILD_RESULT_CAUGHT,
)
from tools.unwritten.sinnoh_actors import ACTOR_BASE, SCENE_ACTOR_BASE
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_scripts import gift
from tools.unwritten.sinnoh_twinleaf import OPENING
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    CMP_EQ,
    CMP_LT,
    CMP_NE,
    DIR_DOWN,
    DIR_UP,
    DIR_RIGHT,
    DIR_LEFT,
)
from tools.unwritten.sinnoh_roamers import start_roamer
from tools.unwritten.unwritten_layout import (
    UNWRITTEN_CRESSELIA_STATE,
    UNWRITTEN_LUNAR_QUEST,
    UNWRITTEN_SINNOH_CHAMPION_STAGE as CHAMP,
)

CITY, INN, HOUSE, FULLMOON, CLEARING, NEWMOON, DARKRAI = 33, 43, 44, 260, 261, 320, 321
QUEST, DREAM = UNWRITTEN_LUNAR_QUEST, 0x51E6
SICK, WING, HEALED = 1, 2, 3
READY, ASLEEP, WAKING, AWAKE, FINISHED = 1, 2, 3, 4, 5


def house(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, range(11))
    son = len(table["npcs"]) + 1

    def boy(sb):
        sb.actors_pause()
        sb.work_cmp_const(OPENING, CHAMP)
        sb.jump_if(CMP_LT, "normal")
        sb.work_cmp_const(QUEST, HEALED)
        sb.jump_if(CMP_EQ, "healthy")
        sb.work_cmp_const(QUEST, WING)
        sb.jump_if(CMP_EQ, "restore")
        sb.narrate(1)
        sb.work_set_const(QUEST, SICK)
        sb.jump("done")
        sb.label("restore")
        sb.narrate(2)
        sb.narrate(3)
        sb.say(4, son)
        sb.say(5, son + 1)
        sb.actor_new(4, 7, DIR_UP, SCENE_ACTOR_BASE, ACTOR_BASE + 56)
        sb.say(6, SCENE_ACTOR_BASE)
        sb.say(7, SCENE_ACTOR_BASE)
        sb.actor_delete(SCENE_ACTOR_BASE)
        sb.work_set_const(QUEST, HEALED)
        sb.jump("done")
        sb.label("healthy")
        sb.say(4, son)
        sb.jump("done")
        sb.label("normal")
        sb.say(0, son)
        sb.label("done")
        end(sb)

    def mother(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, CHAMP)
        sb.jump_if(CMP_LT, "normal")
        sb.work_cmp_const(QUEST, HEALED)
        sb.jump_if(CMP_EQ, "healthy")
        sb.say(9, son + 1)
        sb.work_cmp_const(QUEST, 0)
        sb.jump_if(CMP_NE, "done")
        sb.work_set_const(QUEST, SICK)
        sb.jump("done")
        sb.label("healthy")
        sb.say(10, son + 1)
        sb.jump("done")
        sb.label("normal")
        sb.say(8, son + 1)
        sb.label("done")
        end(sb)

    for index, fn in enumerate((boy, mother)):
        body, entry, _ = append_script_entry(body, fn)
        actor(table, events, index, entry, 0)
    return body, patch_gen5_dialogue_table(text, messages)


def passage(sb, uid, base):
    sb.work_cmp_const(QUEST, WING)
    sb.jump_if(CMP_NE, "island")
    sb.say(34, uid)
    sb.label("island")
    sb.work_cmp_const(QUEST, SICK)
    sb.jump_if(CMP_NE, "iron")
    sb.say(31, uid)
    sb.confirm(102, "iron")
    sb.say(32, uid)
    sb.map_change_warp(base + FULLMOON, 41, 277, DIR_RIGHT)
    end(sb)
    sb.label("iron")


def door(sb):
    sb.work_cmp_const(DREAM, AWAKE)
    sb.jump_if(CMP_EQ, "ready")
    sb.work_cmp_const(QUEST, HEALED)
    sb.jump_if(CMP_NE, "lock")
    sb.emit(struct.pack("<4H", 0xB8, 454, 1, 0x8010))
    sb.work_cmp_const(0x8010, 1)
    sb.jump_if(CMP_NE, "lock")
    sb.work_cmp_const(DREAM, FINISHED)
    sb.jump_if(CMP_EQ, "lock")
    sb.work_set_const(DREAM, READY)
    sb.jump("ready")
    sb.label("lock")
    sb.emit(struct.pack("<5H", 0x1D8, 5, 2047, 0, 2047))
    sb.label("ready")


def farewell(sb):
    sb.actors_pause()
    sb.actor_new(57, 714, DIR_RIGHT, SCENE_ACTOR_BASE, ACTOR_BASE + 56)
    sb.say(35, SCENE_ACTOR_BASE)
    sb.actor_delete(SCENE_ACTOR_BASE)
    sb.work_set_const(DREAM, FINISHED)
    end(sb)


def shore(archive, zone, events, body, text, table, *, base, dream):
    ask = 0 if dream else 1
    _, messages = scene_data(archive, zone, range(ask, ask + 3))
    uid = len(table["npcs"]) + 1

    def back(sb):
        sb.actors_pause()
        sb.face_player()
        sb.confirm(ask, "stay")
        sb.say(ask + 1, uid)
        if dream:
            sb.work_set_const(DREAM, READY)
        sb.map_change_warp(base + CITY, 44, 750, DIR_LEFT)
        end(sb)
        sb.label("stay")
        sb.say(ask + 2, uid)
        end(sb)

    body, entry, _ = append_script_entry(body, back)
    actor(table, events, 0, entry, 24)
    return body, patch_gen5_dialogue_table(text, messages)


def clearing(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, [0])
    messages.update(
        {100: "[HILBERT] obtained the Lunar Wing!", 101: "There is no room in the Bag."}
    )
    uid = len(table["npcs"]) + 1

    wing_flag = LOCAL_FLAG + 1

    def fly(sb):
        sb.actors_pause()
        sb.actor_delete(uid)
        start_roamer(sb, UNWRITTEN_CRESSELIA_STATE, 388)
        sb.flag_reset(wing_flag)
        sb.actor_add(uid + 1)
        sb.narrate(0)
        end(sb)

    def collect(sb):
        sb.actors_pause()
        gift(sb, 453, 100, failure="done")
        sb.actor_delete(uid + 1)
        sb.work_set_const(QUEST, WING)
        sb.label("done")
        end(sb)

    def init(sb):
        sb.flag_set(LOCAL_FLAG)
        sb.flag_set(wing_flag)
        sb.work_cmp_const(QUEST, SICK)
        sb.jump_if(CMP_NE, "done")
        sb.work_cmp_const(UNWRITTEN_CRESSELIA_STATE, 0)
        sb.jump_if(CMP_NE, "dropped")
        sb.flag_reset(LOCAL_FLAG)
        sb.jump("done")
        sb.label("dropped")
        sb.flag_reset(wing_flag)
        sb.label("done")
        sb.halt()

    body, entry, _ = append_script_entry(body, fly)
    actor(table, events, 0, entry, 0, LOCAL_FLAG)
    body, entry, _ = append_script_entry(body, collect)
    actor(table, events, 1, entry, 0, wing_flag)
    body, entry, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, entry)], [])
    return body, patch_gen5_dialogue_table(text, messages)


def inn(archive, zone, events, body, text, table, *, base):
    _, messages = scene_data(archive, zone, (0, 1, 2, 4))

    def sleep(sb):
        sb.actors_pause()
        sb.actor_new(5, 6, DIR_LEFT, SCENE_ACTOR_BASE, ACTOR_BASE + 168)
        sb.say(0, SCENE_ACTOR_BASE)
        sb.narrate(1)
        sb.work_set_const(DREAM, ASLEEP)
        sb.map_change_warp(base + NEWMOON, 150, 277, DIR_LEFT)
        end(sb)

    def wake(sb):
        sb.actors_pause()
        sb.narrate(4)
        sb.narrate(2)
        sb.work_set_const(DREAM, AWAKE)
        end(sb)

    body, first, _ = append_script_entry(body, sleep)
    body, second, _ = append_script_entry(body, wake)
    table["trailer"] = build_init([], [(DREAM, READY, first), (DREAM, WAKING, second)])
    return body, patch_gen5_dialogue_table(text, messages)


def darkrai(archive, zone, events, body, text, table, *, base):
    _, messages = scene_data(archive, zone, range(4))
    uid = len(table["npcs"]) + 1

    def battle(sb):
        sb.actors_pause()
        sb.say(0, uid)
        sb.emit(struct.pack("<4H", OP_WILD_BATTLE, 491, 50, 1))
        sb.emit(struct.pack("<2H", OP_WILD_IS_VICTORY, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "lost")
        sb.emit(struct.pack("<2H", OP_WILD_RESULT, 0x8010))
        sb.emit(struct.pack("<H", OP_WILD_BATTLE_END))
        sb.work_cmp_const(0x8010, WILD_RESULT_CAUGHT)
        sb.jump_if(CMP_NE, "gone")
        sb.actor_delete(uid)
        sb.work_set_const(DREAM, WAKING)
        sb.map_change_warp(base + INN, 4, 7, DIR_DOWN)
        end(sb)
        sb.label("gone")
        sb.narrate(1)
        sb.jump("return")
        sb.label("lost")
        sb.emit(struct.pack("<H", OP_WILD_BATTLE_END))
        sb.party_heal()
        sb.label("return")
        sb.work_set_const(DREAM, READY)
        sb.map_change_warp(base + CITY, 58, 714, DIR_DOWN)
        end(sb)

    body, entry, _ = append_script_entry(body, battle)
    actor(table, events, 0, entry, -32)
    return body, patch_gen5_dialogue_table(text, messages)
