"""The Galactic pursuit from the Great Marsh to Valor Lakefront."""

import struct

from tools.story.cinematic_director import walk_cmd
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.kanto import LOCAL_FLAG, NO_BLACKOUT, build_init, WORK_LOCAL_SCENE
from tools.unwritten.sinnoh_actors import ACTOR_BASE, BARRY, SCENE_ACTOR_BASE
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_scripts import gift
from tools.unwritten.sinnoh_trainers import BOMB_GRUNT
from tools.unwritten.sinnoh_twinleaf import OPENING, show_during
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    CMP_EQ,
    CMP_GE,
    CMP_LT,
    CMP_NE,
    ACTOR_UID_PLAYER,
    DIR_LEFT,
    DIR_RIGHT,
    DIR_UP,
    DIR_DOWN,
    make_npc_record,
)

ROUTE, HOTEL, VALOR = 373, 376, 336
CHASE, GATE, BEACH, LAKE, BATTLE, POTION, DUCKS, CHARM = range(66, 74)
SECRET_POTION, OLD_CHARM = 464, 439


def visibility(body, table, intervals, scenes=(), *, setup=None):
    def init(sb):
        if setup is not None:
            setup(sb)
        for i, (start, stop) in enumerate(intervals):
            sb.flag_set(LOCAL_FLAG + i)
            sb.work_cmp_const(OPENING, start)
            sb.jump_if(CMP_LT, f"next{i}")
            sb.work_cmp_const(OPENING, stop)
            sb.jump_if(CMP_GE, f"next{i}")
            sb.flag_reset(LOCAL_FLAG + i)
            sb.label(f"next{i}")
        sb.halt()

    body, script, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, script)], list(scenes))
    return body


def runner(table, script, flag, x, z, height):
    table["npcs"].append(
        make_npc_record(
            uid=len(table["npcs"]) + 1,
            obj_id=ACTOR_BASE + 124,
            scr_id=script,
            x=x,
            z=z,
            direction=DIR_RIGHT,
            y_fx=height * 4096,
            flag=flag,
        )
    )


def run(sb, uid, direction, steps):
    sb.actor_move(uid, [walk_cmd(direction, steps, speed="jog")])
    sb.actor_move_wait()
    sb.actor_delete(uid)


def advance(sb, uid, stage):
    sb.work_set_const(OPENING, stage)
    sb.flag_reset(LOCAL_FLAG + 1)
    sb.actor_add(uid + 1)


def route(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, range(7))
    first = len(table["npcs"]) + 1
    second = first + 1

    def gate(sb):
        sb.actors_pause()
        sb.say(0, first)
        sb.face_player()
        sb.say(1, first)
        run(sb, first, DIR_RIGHT, 6)
        advance(sb, first, BEACH)
        end(sb)

    def beach(sb):
        sb.actors_pause()
        sb.say(2, second)
        sb.face_player()
        sb.say(3, second)
        run(sb, second, DIR_RIGHT, 7)
        looker = SCENE_ACTOR_BASE
        sb.actor_new(676, 833, DIR_RIGHT, looker, ACTOR_BASE + 213)
        sb.actor_set_gpos(looker, 676, 1, 833, DIR_RIGHT)
        sb.actor_move(looker, [walk_cmd(DIR_RIGHT, 5, speed="jog")])
        sb.actor_move_wait()
        for line in (4, 5, 6):
            sb.say(line, looker)
        run(sb, looker, DIR_RIGHT, 9)
        sb.work_set_const(OPENING, LAKE)
        end(sb)

    body, script, _ = append_script_entry(body, gate)
    runner(table, script, LOCAL_FLAG, 654, 812, 16)
    body, script, _ = append_script_entry(body, beach)
    actor(table, events, 30, script, 16, LOCAL_FLAG + 1)
    body = visibility(body, table, [(GATE, BEACH), (BEACH, LAKE)])
    return body, patch_gen5_dialogue_table(text, messages)


def hotel(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, (3, 4, 5))
    uid = len(table["npcs"]) + 1

    def search(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(3, uid)
        sb.say(4, uid)
        sb.say(5, uid)
        end(sb)

    body, script, _ = append_script_entry(body, search)
    actor(table, events, 2, script, 0, LOCAL_FLAG)
    body = show_during(body, table, LAKE, POTION)
    return body, patch_gen5_dialogue_table(text, messages)


def lake(archive, zone, events, body, text, table, *, trainers, unlocked, restored):
    _, messages = scene_data(archive, zone, range(19), names=("Barry", "[HILBERT]"))
    messages[100] = "[HILBERT] obtained the SecretPotion!"
    messages[101] = "There is no room in the Bag."
    first = len(table["npcs"]) + 1
    second = first + 1
    cynthia, barry = SCENE_ACTOR_BASE, SCENE_ACTOR_BASE + 1

    def flee(sb):
        sb.actors_pause()
        sb.say(0, first)
        sb.face_player()
        sb.say(1, first)
        run(sb, first, DIR_UP, 7)
        advance(sb, first, BATTLE)
        end(sb)

    def battle(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, POTION)
        sb.jump_if(CMP_EQ, "retry")
        sb.say(2, second)
        sb.trainer_battle(trainers[BOMB_GRUNT + 2999], 0, NO_BLACKOUT)
        sb.trainer_battle_end()
        sb.battle_is_victory()
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "lost")
        sb.say(3, second)
        run(sb, second, DIR_UP, 7)
        sb.work_set_const(OPENING, POTION)
        sb.actor_new(723, 760, DIR_DOWN, cynthia, ACTOR_BASE + 138)
        sb.actor_set_gpos(cynthia, 723, 1, 760, DIR_DOWN)
        sb.actor_move(cynthia, [walk_cmd(DIR_DOWN, 8)])
        sb.actor_move_wait()
        sb.say(4, cynthia)
        sb.actor_new(723, 777, DIR_UP, barry, BARRY)
        sb.actor_set_gpos(barry, 723, 1, 777, DIR_UP)
        sb.actor_move(barry, [walk_cmd(DIR_UP, 6, speed="jog")])
        sb.actor_move_wait()
        for line in (5, 6, 7):
            sb.say(line, barry)
        run(sb, barry, DIR_DOWN, 6)
        sb.say(8, cynthia)
        sb.confirm(9, "no")
        sb.say(10, cynthia)
        sb.jump("offer")
        sb.label("no")
        sb.say(11, cynthia)
        sb.label("offer")
        sb.say(12, cynthia)
        sb.actor_delete(cynthia)
        sb.flag_reset(LOCAL_FLAG + 2)
        sb.actor_add(second + 1)
        sb.label("retry")
        gift(sb, SECRET_POTION, 100, failure="done")
        sb.say(13, second + 1)
        sb.actor_delete(second + 1)
        sb.work_set_const(OPENING, DUCKS)
        sb.jump("done")
        sb.label("lost")
        sb.party_heal()
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, flee)
    actor(table, events, 5, script, 96, LOCAL_FLAG)
    body, script, _ = append_script_entry(body, battle)
    runner(table, script, LOCAL_FLAG + 1, 723, 769, 16)
    table["npcs"].append(
        make_npc_record(
            uid=second + 1,
            obj_id=ACTOR_BASE + 138,
            scr_id=script,
            x=723,
            z=768,
            y_fx=16 * 4096,
            flag=LOCAL_FLAG + 2,
        )
    )
    for obj, line in ((1, 15), (2, 14)):
        uid = len(table["npcs"]) + 1

        def guard(sb):
            sb.actors_pause()
            sb.face_player()
            sb.say(line, uid)
            end(sb)

        body, script, _ = append_script_entry(body, guard)
        actor(table, events, obj, script, 16, LOCAL_FLAG + 3)

    collector = len(table["npcs"]) + 1

    def outage(sb):
        sb.actors_pause()
        sb.say(16, collector)
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_LEFT, 1)])
        sb.actor_move_wait()
        end(sb)

    body, entry, _ = append_script_entry(body, outage)
    on_step(table, events, 9, 1, entry, y=64, work=WORK_LOCAL_SCENE)

    def talk(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(17, collector)
        end(sb)

    body, entry, _ = append_script_entry(body, talk)
    actor(table, events, 9, entry, 64, LOCAL_FLAG + 4)

    def shore(sb):
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        sb.work_cmp_const(OPENING, restored)
        sb.jump_if(CMP_LT, "dry")
        for door in (3, 4):
            sb.emit(struct.pack("<5H", 0x1D8, door, 2047, 0, 2047))
        sb.jump("ready")
        sb.label("dry")
        sb.work_set_const(WORK_LOCAL_SCENE, 1)
        for door in (5, 6):
            sb.emit(struct.pack("<5H", 0x1D8, door, 2047, 0, 2047))
        sb.label("ready")

    body = visibility(
        body,
        table,
        [
            (LAKE, BATTLE),
            (BATTLE, POTION),
            (POTION, DUCKS),
            (0, unlocked),
            (0, restored),
        ],
        setup=shore,
    )
    return body, patch_gen5_dialogue_table(text, messages)


RESTAURANT = 337
DINING_ROOMS = (0x508D, 0x508E)


def restaurant(archive, zone, events, body, text, table, *, trainers, zone_base):
    from tools.unwritten.field_events import entry_offset
    from tools.unwritten.kanto import COUNT_BATTLE_READY, OP_PARTY_COUNT
    from tools.unwritten.sinnoh_scripts import trainer_result
    from tools.unwritten.sinnoh_trainers import DINERS
    from tools.unwritten.story_scripts import UNWRITTEN_WORK_STORY_ACTION

    raw, messages = scene_data(archive, zone, range(236))
    guests = {o[5]: o for o in events["objects"] if o[3] == 1}
    teams = []
    for entry in range(4, 22, 2):
        start = entry_offset(raw, entry - 1)
        op, left, right = struct.unpack_from("<3H", raw, start + 184)
        if op != 0xE5 or guests[entry][4] != guests[entry + 1][4]:
            raise ValueError(f"Unexpected Seven Stars pair {entry}")
        teams.append((left, right))
    if sorted(team for pair in teams for team in pair) != list(DINERS):
        raise ValueError("Unexpected Seven Stars opponents")

    def read_table(sb, seat):
        work = DINING_ROOMS[seat // 5]
        sb.emit(
            struct.pack("<6H", 0x29, 0x8010, work, 0x12, 0x8010, 7 << (3 * (seat % 5)))
        )

    def init(sb):
        for seat in range(9):
            sb.flag_set(LOCAL_FLAG + seat)
        sb.work_set_const(WORK_LOCAL_SCENE, 1)
        sb.emit(struct.pack("<3H", 0xD1, 0x8010, 0x8011))
        sb.work_cmp_const(0x8010, 9)
        sb.jump_if(CMP_LT, "closed")
        sb.work_cmp_const(0x8010, 23)
        sb.jump_if(CMP_GE, "closed")
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        sb.work_set_const(UNWRITTEN_WORK_STORY_ACTION, 0x1E5)
        for seat in range(9):
            read_table(sb, seat)
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_EQ, f"empty{seat}")
            sb.flag_reset(LOCAL_FLAG + seat)
            sb.label(f"empty{seat}")
        sb.label("closed")
        sb.halt()

    def closed(sb):
        sb.actors_pause()
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        sb.say(1, host)
        sb.map_change_warp(zone_base + VALOR, 706, 791, DIR_DOWN)
        end(sb)

    host = next(
        struct.unpack_from("<H", r)[0]
        for r in table["npcs"]
        if struct.unpack_from("<HH", r, 28) == (10, 12)
    )
    body, setup, _ = append_script_entry(body, init)
    body, leave, _ = append_script_entry(body, closed)
    table["trailer"] = build_init([(2, setup)], [(WORK_LOCAL_SCENE, 1, leave)])

    def challenge(sb):
        sb.actors_pause()
        read_table(sb, seat)
        sb.work_cmp_const(0x8010, 4 * unit)
        sb.jump_if(CMP_GE, "won")
        sb.emit(struct.pack("<3H", OP_PARTY_COUNT, 0x8011, COUNT_BATTLE_READY))
        sb.work_cmp_const(0x8011, 2)
        sb.jump_if(CMP_LT, "short")
        for j in range(3):
            sb.work_cmp_const(0x8010, (j + 1) * unit)
            sb.jump_if(CMP_NE, f"next{j}")
            sb.say(first + 8 * j, uid)
            sb.face_player()
            sb.actor_msg(first + 8 * j + 1, uid)
            sb.jump("ask")
            sb.label(f"next{j}")
        sb.jump("done")
        sb.label("ask")
        sb.yes_no(0x8020)
        sb.actor_msg_close()
        sb.work_cmp_const(0x8020, 0)
        sb.jump_if(CMP_NE, "done")
        left, right = teams[seat]
        sb.trainer_battle(trainers[2999 + left], trainers[2999 + right])
        trainer_result(sb)
        sb.emit(struct.pack("<3H", 0x13, DINING_ROOMS[seat // 5], 4 * unit))
        read_table(sb, seat)
        sb.label("won")
        sb.face_player()
        for j in range(3):
            sb.work_cmp_const(0x8010, (5 + j) * unit)
            sb.jump_if(CMP_NE, f"after{j}")
            sb.say(first + 8 * j + 3, uid)
            sb.jump("done")
            sb.label(f"after{j}")
        sb.label("short")
        sb.face_player()
        sb.say(short, uid)
        sb.label("done")
        end(sb)
        sb.label("lost")
        sb.call_trainer_lose()
        sb.halt()

    for entry, obj in sorted(guests.items()):
        seat = (entry - 4) // 2
        unit = 1 << (3 * (seat % 5))
        start = entry_offset(raw, entry - 1)
        first, short = raw[start + 91], raw[start + 399]
        uid = len(table["npcs"]) + 1
        body, script, _ = append_script_entry(body, challenge)
        actor(table, events, obj[0], script, 0, LOCAL_FLAG + seat)
    return body, patch_gen5_dialogue_table(text, messages)
