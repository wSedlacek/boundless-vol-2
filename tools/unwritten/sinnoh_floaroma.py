"""The missing father, Meadow grunts and Works Key."""

import struct

from tools.story.cinematic_director import OP_VM_SLEEP, walk_cmd
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten.kanto import (
    LOCAL_FLAG,
    NO_BLACKOUT,
    build_init,
    OP_WILD_BATTLE,
    OP_WILD_BATTLE_END,
    OP_WILD_IS_VICTORY,
)
from tools.unwritten.sinnoh_actors import ACTOR_BASE, SCENE_ACTOR_BASE
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_scripts import gift
from tools.unwritten.sinnoh_twinleaf import OPENING, movement_group, show_during
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    CMP_EQ,
    CMP_LT,
    CMP_NE,
    DIR_DOWN,
    DIR_RIGHT,
    DIR_LEFT,
    DIR_UP,
    make_trigger_record,
)

TOWN, ROUTE, MEADOW, WINDWORKS, FACTORY = 426, 347, 256, 200, 201
WORKS_KEY = 438
GUARD_GONE = 0x4551
DRIFLOON_TODAY = 0x454F


def town(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, (0, 1))
    uid = len(table["npcs"]) + 1

    def guards(sb):
        sb.actors_pause()
        for offset, line in ((6, 0), (21, 1)):
            movement_group(sb, raw, entry_offset(raw, 1) + offset, {7: uid, 8: uid + 1})
            sb.say(line, uid + line)
        end(sb)

    body = show_during(body, table, 32, 33)
    body, script, _ = append_script_entry(body, guards)
    for obj in (7, 8):
        actor(table, events, obj, script, 80, LOCAL_FLAG)
    return body, patch_gen5_dialogue_table(text, messages)


def route(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, range(5))
    child = len(table["npcs"]) + 1

    def ask(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, 32)
        sb.jump_if(CMP_NE, "repeat")
        sb.say(0, child)
        sb.work_set_const(OPENING, 33)
        sb.jump("done")
        sb.label("repeat")
        sb.say(1, child)
        sb.label("done")
        end(sb)

    def plead(sb):
        sb.actors_pause()
        sb.player_get_pos()
        start = entry_offset(raw, 5)
        for lane, offset in ((659, 75), (660, 101), (662, 133), (663, 159)):
            sb.work_cmp_const(0x8011, lane)
            sb.jump_if(CMP_NE, f"next{lane}")
            for at in (offset, offset + 10):
                movement_group(sb, raw, start + at, {18: child, 255: ACTOR_UID_PLAYER})
            sb.jump("help")
            sb.label(f"next{lane}")
        sb.label("help")
        sb.say(0, child)
        sb.work_set_const(OPENING, 33)
        end(sb)

    def bridge(sb, approach):
        sb.actors_pause()
        start = entry_offset(raw, 6 if approach else 3)
        guards = {12: child + 1, 13: child + 2}
        movement_group(sb, raw, start + (2 if approach else 8), guards)
        sb.say(2, guards[13])
        movement_group(sb, raw, start + (17 if approach else 23), guards)
        sb.say(3 if approach else 4, guards[12])
        if approach:
            movement_group(sb, raw, start + 50, {255: ACTOR_UID_PLAYER})
        end(sb)

    body = show_during(body, table, 32, 37)
    body, script, _ = append_script_entry(body, ask)
    actor(table, events, 18, script, 80, LOCAL_FLAG)
    body, script, _ = append_script_entry(body, plead)
    on_step(table, events, 6, 32, script, y=80)
    body, script, _ = append_script_entry(body, lambda sb: bridge(sb, False))
    for obj in (12, 13):
        actor(table, events, obj, script, 80, LOCAL_FLAG)
    body, script, _ = append_script_entry(body, lambda sb: bridge(sb, True))
    for stage in range(32, 37):
        on_step(table, events, 7, stage, script, y=80)
    return body, patch_gen5_dialogue_table(text, messages)


def fight(sb, trainers, source):
    sb.trainer_battle(trainers[source + 2999], 0, NO_BLACKOUT)
    sb.trainer_battle_end()
    sb.battle_is_victory()
    sb.work_cmp_const(0x8010, 1)
    sb.jump_if(CMP_NE, "lost")


def meadow(archive, zone, events, body, text, table, *, trainers, shop):
    from tools.unwritten.sinnoh_shops import friendly_shop

    raw, messages = scene_data(archive, zone, (*range(10), 12))
    messages.update(
        {
            100: "[HILBERT] obtained the Works Key!",
            101: messages[12],
            102: "[HILBERT] obtained 10 jars of Honey!",
        }
    )
    first = len(table["npcs"]) + 1
    second, keeper = first + 1, first + 2

    def rescue(sb):
        sb.actors_pause()
        sb.say(0, first)
        sb.say(1, second)
        movement_group(sb, raw, entry_offset(raw, 1) + 174, {0: first, 1: second})
        sb.say(2, first)
        sb.say(3, second)
        fight(sb, trainers, 296)
        sb.say(4, first)
        sb.say(5, second)
        fight(sb, trainers, 297)
        sb.say(6, first)
        sb.say(7, keeper)
        gift(sb, WORKS_KEY, 100, failure="done")
        sb.actor_delete(first)
        sb.actor_delete(second)
        sb.work_set_const(OPENING, 34)
        sb.say(8, keeper)
        sb.emit(struct.pack("<4H", 0xB5, 94, 10, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "full")
        sb.narrate(102)
        sb.say(9, keeper)
        sb.jump("done")
        sb.label("full")
        sb.say(12, keeper)
        sb.jump("done")
        sb.label("lost")
        sb.party_heal()
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_DOWN, 1)])
        sb.actor_move_wait()
        sb.label("done")
        end(sb)

    def explain(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, 34)
        sb.jump_if(CMP_LT, "waiting")
        friendly_shop(sb, shop)
        sb.jump("done")
        sb.label("waiting")
        sb.say(9, keeper)
        sb.label("done")
        end(sb)

    body = show_during(body, table, 33, 34)
    body, script, _ = append_script_entry(body, rescue)
    for obj in (0, 1):
        actor(table, events, obj, script, 32, LOCAL_FLAG)
    on_step(table, events, 2, 33, script, y=32)
    body, script, _ = append_script_entry(body, explain)
    actor(table, events, 2, script, 32)
    return body, patch_gen5_dialogue_table(text, messages)


def windworks(archive, zone, events, body, text, table, *, trainers):
    raw, messages = scene_data(archive, zone, range(9))
    uid = len(table["npcs"]) + 1
    balloon = uid + 1
    if struct.unpack_from("<3H", raw, entry_offset(raw, 5) + 25) != (0x2BD, 425, 15):
        raise ValueError("Unexpected Windworks encounter")

    def guard(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(0, uid)
        fight(sb, trainers, 843)
        sb.say(1, uid)
        movement_group(sb, raw, entry_offset(raw, 2) + 41, {0: uid})
        movement_group(sb, raw, entry_offset(raw, 2) + 68, {0: uid})
        sb.actor_delete(uid)
        sb.flag_set(GUARD_GONE)
        sb.narrate(4)
        sb.jump("done")
        sb.label("lost")
        sb.party_heal()
        sb.label("done")
        end(sb)

    def looker(sb):
        sb.actors_pause()
        start = entry_offset(raw, 7)
        visitor = SCENE_ACTOR_BASE
        group = {6: visitor, 255: ACTOR_UID_PLAYER}
        sb.actor_new(242, 659, DIR_UP, visitor, ACTOR_BASE + 213)
        movement_group(sb, raw, start + 2, group)
        sb.say(2, visitor)
        movement_group(sb, raw, start + 25, group)
        movement_group(sb, raw, start + 60, group)
        sb.actor_delete(visitor)
        sb.emit(struct.pack("<HH", OP_VM_SLEEP, 120))
        sb.actor_new(243, 654, DIR_DOWN, visitor + 1, ACTOR_BASE + 213)
        group[6] = visitor + 1
        sb.actor_move(visitor + 1, [walk_cmd(DIR_DOWN, 1, speed="jog")])
        sb.actor_move_wait()
        movement_group(sb, raw, start + 121, group)
        sb.say(3, visitor + 1)
        movement_group(sb, raw, start + 136, group)
        sb.actor_delete(visitor + 1)
        sb.work_set_const(OPENING, 38)
        end(sb)

    def init(sb):
        sb.flag_set(LOCAL_FLAG)
        sb.work_cmp_const(OPENING, 38)
        sb.jump_if(CMP_LT, "done")
        sb.emit(struct.pack("<2H", 0xCF, 0x8010))
        sb.work_cmp_const(0x8010, 5)
        sb.jump_if(CMP_NE, "done")
        sb.flag_get(DRIFLOON_TODAY)
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "done")
        sb.flag_reset(LOCAL_FLAG)
        sb.label("done")
        sb.halt()

    def drifloon(sb):
        sb.actors_pause()
        sb.say(8, balloon)
        sb.emit(struct.pack("<4H", OP_WILD_BATTLE, 425, 15, 1))
        sb.emit(struct.pack("<2H", OP_WILD_IS_VICTORY, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "lost")
        sb.flag_set(DRIFLOON_TODAY)
        sb.actor_delete(balloon)
        sb.jump("done")
        sb.label("lost")
        sb.party_heal()
        sb.label("done")
        sb.emit(struct.pack("<H", OP_WILD_BATTLE_END))
        end(sb)

    body, script, _ = append_script_entry(body, looker)
    body, setup, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, setup)], [(OPENING, 37, script)])

    def door(sb):
        sb.actors_pause()
        sb.emit(struct.pack("<4H", 0xB8, WORKS_KEY, 1, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "locked")
        sb.confirm(6, "back")
        sb.narrate(7)
        sb.work_set_const(OPENING, 35)
        sb.jump("done")
        sb.label("locked")
        sb.narrate(5)
        sb.label("back")
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_DOWN, 1)])
        sb.actor_move_wait()
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, guard)
    actor(table, events, 0, script, 80, GUARD_GONE)
    body, script, _ = append_script_entry(body, drifloon)
    actor(table, events, 4, script, 80, LOCAL_FLAG)
    body, script, _ = append_script_entry(body, door)
    for stage in (32, 33, 34):
        table["triggers"].append(
            make_trigger_record(
                scr_id=script,
                expected_val=stage,
                work_id=OPENING,
                x=243,
                z=655,
                y_px=80,
            )
        )
    return body, patch_gen5_dialogue_table(text, messages)


def factory(archive, zone, events, body, text, table, *, trainers):
    raw, messages = scene_data(archive, zone, range(12))
    ids = {
        o[5]: struct.unpack_from("<H", rec)[0]
        for o in events["objects"]
        if o[3] == 1
        for rec in table["npcs"]
        if struct.unpack_from("<H", rec, 16)[0] == trainers[o[5]]
    }
    base = len(table["npcs"]) + 1
    mars, father, grunt, charon = range(base, base + 4)
    child, guard = base + 4, base + 5
    group = {0: guard, 1: mars, 2: father, 5: child, 7: charon, 255: ACTOR_UID_PLAYER}

    def enter(sb):
        sb.actors_pause()
        sb.actor_new(12, 14, DIR_DOWN, guard, ACTOR_BASE + 124)
        start = entry_offset(raw, 1)
        movement_group(sb, raw, start + 2, group)
        sb.say(0, guard)
        movement_group(sb, raw, start + 17, group)
        sb.actor_delete(guard)
        sb.work_set_const(OPENING, 36)
        end(sb)

    def commander(sb):
        sb.actors_pause()
        start = entry_offset(raw, 3)

        def move(at):
            movement_group(sb, raw, start + at, group)

        def lane(six, seven):
            sb.player_get_pos()
            sb.work_cmp_const(0x8011, 6)
            sb.jump_if(CMP_NE, f"south{six}")
            move(six)
            sb.jump(f"join{six}")
            sb.label(f"south{six}")
            move(seven)
            sb.label(f"join{six}")

        lane(36, 54)
        sb.say(2, mars)
        fight(sb, trainers, 295)
        sb.say(3, mars)
        move(105)
        sb.say(4, charon)
        move(124)
        sb.say(5, mars)
        move(137)
        sb.say(6, mars)
        for uid in (mars, charon, grunt, ids[3297], ids[3298]):
            sb.actor_delete(uid)
        sb.flag_set(LOCAL_FLAG)
        lane(248, 266)
        sb.say(7, father)
        sb.actor_new(10, 8, DIR_RIGHT, child, ACTOR_BASE + 2)
        lane(345, 371)
        sb.say(8, child)
        lane(436, 454)
        sb.say(9, father)
        sb.say(10, child)
        # Clearing the factory on Friday delays the first visit until next Friday.
        sb.flag_set(DRIFLOON_TODAY)
        sb.work_set_const(OPENING, 37)
        sb.jump("done")
        sb.label("lost")
        sb.party_heal()
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_LEFT, 1)])
        sb.actor_move_wait()
        sb.label("done")
        end(sb)

    def talk(sb, uid, line):
        sb.actors_pause()
        sb.face_player()
        sb.say(line, uid)
        end(sb)

    body, script, _ = append_script_entry(body, enter)
    body = show_during(body, table, 35, 37, scenes=[(OPENING, 35, script)])
    body, script, _ = append_script_entry(body, commander)
    on_step(table, events, 4, 36, script, y=0)
    actor(table, events, 1, script, 0, LOCAL_FLAG)
    body, script, _ = append_script_entry(body, lambda sb: talk(sb, father, 11))
    actor(table, events, 2, script, 0)
    body, script, _ = append_script_entry(body, lambda sb: talk(sb, grunt, 1))
    actor(table, events, 6, script, 0, LOCAL_FLAG)
    actor(table, events, 7, 0, 0, LOCAL_FLAG)
    return body, patch_gen5_dialogue_table(text, messages)
