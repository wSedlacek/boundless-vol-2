"""Route 227, Buck's expedition and the Magma Stone."""

import struct

from tools.story.cinematic_director import OP_VM_SLEEP, walk_cmd
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten.kanto import build_init, LOCAL_FLAG, WORK_LOCAL_SCENE
from tools.unwritten.sinnoh_actors import ACTOR_BASE, SCENE_ACTOR_BASE
from tools.unwritten.sinnoh_celestic import challenge
from tools.unwritten.sinnoh_frontier import FRONTIER
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_trainers import BUCK
from tools.unwritten.sinnoh_twinleaf import OPENING, movement_group, show_during
from tools.unwritten.sinnoh_verity import end, FOLLOWER, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    UNWRITTEN_WORK_STORY_ACTION,
    DIR_UP,
    DIR_DOWN,
    CMP_NE,
    CMP_LT,
    CMP_GE,
    CMP_EQ,
)

ROUTE, OUTSIDE, FOYER, CAVE, CHAMBER, CLUB = 403, 262, 263, 264, 265, 454
WAKE, PATROL, RAID, JOIN, ESCORT, STONE, ARREST, RETURN, VISIT, HEATRAN, CAUGHT = range(
    FRONTIER + 1, FRONTIER + 12
)


def cast(sb, events, *indices):
    for index in indices:
        obj = next(o for o in events["objects"] if o[0] == index)
        sb.actor_new(*obj[12:14], obj[6], SCENE_ACTOR_BASE + index, ACTOR_BASE + obj[1])


def speak(sb, *pairs):
    for line, index in pairs:
        sb.say(line, SCENE_ACTOR_BASE + index)


def finish(sb, stage, *indices):
    for index in indices:
        sb.actor_delete(SCENE_ACTOR_BASE + index)
    sb.work_set_const(OPENING, stage)
    end(sb)


def route(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, range(12), names=("[HILBERT]", "Barry"))
    messages[100] = "Patrol Stark Mountain?"
    barry = len(table["npcs"]) + 1
    wake, buck = barry + 1, barry + 2
    actors = {3: barry, 4: wake, 11: buck, 255: ACTOR_UID_PLAYER}
    meeting = entry_offset(raw, 0)
    request = entry_offset(raw, 2)

    def training(sb):
        def move(offset):
            movement_group(sb, raw, meeting + offset, actors)

        sb.actors_pause()
        sb.player_get_pos()
        sb.work_cmp_const(0x8010, 739)
        sb.jump_if(CMP_NE, "ready")
        move(213)
        sb.label("ready")
        move(21)
        sb.say(5, wake)
        move(55)
        sb.emit(struct.pack("<HH", OP_VM_SLEEP, 15))
        sb.say(6, barry)
        move(79)
        sb.say(7, wake)
        sb.say(8, barry)
        move(98)
        sb.say(9, wake)
        move(116)
        sb.actor_delete(wake)
        move(146)
        sb.emit(struct.pack("<HH", OP_VM_SLEEP, 5))
        sb.say(10, barry)
        sb.say(11, barry)
        move(181)
        sb.actor_delete(barry)
        sb.flag_set(LOCAL_FLAG)
        sb.work_set_const(OPENING, WAKE)
        end(sb)

    def patrol(sb):
        sb.actors_pause()
        movement_group(sb, raw, request + 2, actors)
        sb.label("ask")
        sb.say(0, buck)
        sb.confirm(100, "again")
        movement_group(sb, raw, request + 77, actors)
        sb.say(1, buck)
        movement_group(sb, raw, request + 90, actors)
        sb.say(2, buck)
        sb.work_set_const(OPENING, PATROL)
        end(sb)
        sb.label("again")
        sb.say(3, buck)
        sb.jump("ask")

    def reminder(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(4, buck)
        end(sb)

    def show_buck(sb):
        sb.flag_set(LOCAL_FLAG + 1)
        sb.work_cmp_const(OPENING, FRONTIER)
        sb.jump_if(CMP_LT, "hidden")
        sb.work_cmp_const(OPENING, RAID)
        sb.jump_if(CMP_GE, "hidden")
        sb.flag_reset(LOCAL_FLAG + 1)
        sb.label("hidden")

    actor(table, events, 3, 0, 16, LOCAL_FLAG)
    actor(table, events, 4, 0, 16, LOCAL_FLAG)
    body, script, _ = append_script_entry(body, reminder)
    actor(table, events, 11, script, 80, LOCAL_FLAG + 1)
    for entry, stage, fn, y in ((1, FRONTIER, training, 16), (3, WAKE, patrol, 80)):
        body, script, _ = append_script_entry(body, fn)
        on_step(table, events, entry, stage, script, y=y)
    body = show_during(body, table, FRONTIER, WAKE, on_enter=show_buck)
    return body, patch_gen5_dialogue_table(text, messages)


def exterior(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, range(9))
    arrival = entry_offset(raw, 2)
    departure = entry_offset(raw, 3)
    actors = {i: SCENE_ACTOR_BASE + i for i in (4, 5, 6, 7)}
    actors[255] = ACTOR_UID_PLAYER

    def grunts(sb):
        sb.actors_pause()
        cast(sb, events, 6, 7)
        movement_group(sb, raw, arrival + 2, actors)
        speak(sb, (0, 6))
        movement_group(sb, raw, arrival + 25, actors)
        movement_group(sb, raw, arrival + 43, actors)
        speak(sb, (1, 7))
        movement_group(sb, raw, arrival + 58, actors)
        speak(sb, (2, 6))
        movement_group(sb, raw, arrival + 73, actors)
        finish(sb, RAID, 6, 7)

    def farewell(sb):
        sb.actors_pause()
        cast(sb, events, 4, 5)
        speak(sb, (3, 4))
        sb.emit(struct.pack("<HH", OP_VM_SLEEP, 15))
        speak(sb, (4, 4))
        movement_group(sb, raw, departure + 16, actors)
        speak(sb, (5, 5))
        movement_group(sb, raw, departure + 31, actors)
        sb.actor_delete(actors[5])
        movement_group(sb, raw, departure + 41, actors)
        speak(sb, (6, 4))
        sb.emit(struct.pack("<HH", OP_VM_SLEEP, 15))
        buck = next(o for o in events["objects"] if o[0] == 5)
        sb.actor_new(*events["warps"][0][:2], DIR_DOWN, actors[5], ACTOR_BASE + buck[1])
        movement_group(sb, raw, departure + 65, actors)
        speak(sb, (7, 5))
        movement_group(sb, raw, departure + 91, actors)
        sb.actor_delete(actors[5])
        movement_group(sb, raw, departure + 113, actors)
        speak(sb, (8, 4))
        sb.dim(0, 16)
        sb.actor_delete(actors[4])
        sb.dim(16, 0)
        sb.work_set_const(OPENING, RETURN)
        end(sb)

    body, script, _ = append_script_entry(body, grunts)
    on_step(table, events, 3, PATROL, script, y=96)
    body, script, _ = append_script_entry(body, farewell)
    table["trailer"] = build_init([], [(OPENING, ARREST, script)])
    return body, patch_gen5_dialogue_table(text, messages)


def foyer(archive, zone, events, body, text, table, *, trainers, base):
    raw, messages = scene_data(archive, zone, range(10))
    start = entry_offset(raw, 1)
    actors = {i: SCENE_ACTOR_BASE + i for i in (0, 4, 14, 15, 16)}
    actors[255] = ACTOR_UID_PLAYER

    def raid(sb):
        def move(offset):
            movement_group(sb, raw, start + offset, actors)

        sb.actors_pause()
        cast(sb, events, 0, 4, 14, 15, 16)
        move(2)
        speak(sb, (0, 0))
        move(17)
        challenge(sb, trainers[2999 + 926])
        speak(sb, (1, 0))
        move(55)
        move(65)
        speak(sb, (2, 4))
        move(80)
        challenge(sb, trainers[2999 + 927])
        speak(sb, (3, 4))
        sb.emit(struct.pack("<HH", OP_VM_SLEEP, 15))
        move(124)
        speak(sb, (4, 0))
        move(145)
        speak(sb, (5, 4))
        move(160)
        speak(sb, (6, 0))
        move(175)
        sb.actor_delete(actors[0])
        move(201)
        speak(sb, (7, 4))
        move(216)
        sb.actor_delete(actors[4])
        move(234)
        speak(sb, (8, 14), (9, 14))
        move(260)
        finish(sb, JOIN, 14, 15, 16)
        sb.label("lost")
        sb.party_heal()
        sb.map_change_warp(base + OUTSIDE, 750, 232, DIR_DOWN)
        end(sb)

    body, script, _ = append_script_entry(body, raid)
    table["trailer"] = build_init([], [(OPENING, RAID, script)])
    return body, patch_gen5_dialogue_table(text, messages)


def cave(archive, zone, events, body, text, table, *, trainers):
    from tools.unwritten.sinnoh_forest import escort

    raw, messages = scene_data(archive, zone, range(6))
    uid = SCENE_ACTOR_BASE + 14
    body, pair = escort(
        body, table, uid, ACTOR_BASE + 144, trainers[2999 + BUCK], ESCORT
    )
    start = entry_offset(raw, 0)
    actors = {14: uid, 255: ACTOR_UID_PLAYER}

    def join(sb):
        sb.actors_pause()
        sb.work_cmp_const(WORK_LOCAL_SCENE, 2)
        sb.jump_if(CMP_EQ, "rejoin")
        sb.actor_new(42, 78, DIR_UP, uid, ACTOR_BASE + 144)
        movement_group(sb, raw, start + 104, actors)
        movement_group(sb, raw, start + 114, actors)
        sb.say(0, uid)
        sb.jump("pair")
        sb.label("rejoin")
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        movement_group(sb, raw, start + 154, actors)
        sb.say(3, uid)
        sb.label("pair")
        sb.narrate(1)
        sb.say(2, uid)
        sb.party_heal()
        pair(sb)
        sb.work_set_const(OPENING, ESCORT)
        end(sb)

    def leave(sb, forward):
        sb.actors_pause()
        sb.emit(struct.pack("<3H", 0x251, 0, 0))
        sb.say(5 if forward else 4, FOLLOWER)
        sb.actor_delete(FOLLOWER)
        if not forward:
            cast(sb, events, 14)
            sb.work_set_const(WORK_LOCAL_SCENE, 2)
        sb.work_set_const(OPENING, STONE if forward else JOIN)
        end(sb)

    body, script, _ = append_script_entry(body, join)
    on_step(table, events, 1, JOIN, script, y=176)
    for entry, y in ((2, 184), (3, 176)):
        body, script, _ = append_script_entry(body, lambda sb: leave(sb, entry == 3))
        on_step(table, events, entry, ESCORT, script, y=y)
    return body, patch_gen5_dialogue_table(text, messages)


def chamber(archive, zone, events, body, text, table, *, base):
    from tools.unwritten.kanto import (
        OP_WILD_BATTLE,
        OP_WILD_RESULT,
        OP_WILD_BATTLE_END,
        OP_WILD_IS_VICTORY,
        WILD_RESULT_CAUGHT,
    )
    from tools.unwritten.story_scripts import CMP_NE

    raw, messages = scene_data(archive, zone, range(17), names=("[HILBERT]", "Buck"))
    uid = len(table["npcs"]) + 1

    start = entry_offset(raw, 4)
    actors = {i: SCENE_ACTOR_BASE + i for i in range(11)}
    actors[255] = ACTOR_UID_PLAYER

    def arrest(sb):
        def move(offset):
            movement_group(sb, raw, start + offset, actors)

        sb.actors_pause()
        cast(sb, events, 2, 3, 5, 6, 9, 10)
        speak(sb, (0, 5))
        move(23)
        move(41)
        speak(sb, (1, 2))
        move(56)
        sb.actor_delete(actors[3])
        speak(sb, (2, 5))
        sb.narrate(3)
        cast(sb, events, 0)
        move(94)
        move(104)
        speak(sb, (4, 5))
        sb.emit(struct.pack("<HH", OP_VM_SLEEP, 15))
        sb.narrate(5)
        sb.actor_delete(actors[0])
        sb.actor_delete(actors[6])
        cast(sb, events, 4)
        speak(sb, (6, 4))
        move(171)
        speak(sb, (7, 4))
        move(202)
        speak(sb, (8, 9))
        move(215)
        speak(sb, (9, 10))
        sb.emit(struct.pack("<HH", OP_VM_SLEEP, 15))
        move(236)
        speak(sb, (10, 9))
        move(259)
        sb.actor_delete(actors[9])
        sb.actor_delete(actors[10])
        move(285)
        speak(sb, (11, 5), (12, 4))
        cast(sb, events, 7)
        move(311)
        cast(sb, events, 8)
        move(325)
        speak(sb, (13, 4))
        move(340)
        move(358)
        for obj in (5, 7, 8):
            sb.actor_delete(actors[obj])
        speak(sb, (14, 4))
        sb.work_set_const(OPENING, ARREST)
        sb.map_change_warp(base + OUTSIDE, 751, 233, DIR_UP)
        end(sb)

    def heatran(sb):
        sb.actors_pause()
        sb.say(15, uid)
        sb.emit(struct.pack("<4H", OP_WILD_BATTLE, 485, 50, 1))
        sb.emit(struct.pack("<2H", OP_WILD_IS_VICTORY, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "lost")
        sb.emit(struct.pack("<2H", OP_WILD_RESULT, 0x8010))
        sb.emit(struct.pack("<H", OP_WILD_BATTLE_END))
        sb.work_cmp_const(0x8010, WILD_RESULT_CAUGHT)
        sb.jump_if(CMP_NE, "gone")
        sb.work_set_const(OPENING, CAUGHT)
        sb.jump("hide")
        sb.label("gone")
        sb.narrate(16)
        sb.label("hide")
        sb.actor_delete(uid)
        end(sb)
        sb.label("lost")
        sb.emit(struct.pack("<H", OP_WILD_BATTLE_END))
        sb.party_heal()
        end(sb)

    body, script, _ = append_script_entry(body, heatran)
    actor(table, events, 1, script, 16, LOCAL_FLAG)
    body, scene, _ = append_script_entry(body, arrest)
    body = show_during(body, table, HEATRAN, CAUGHT, scenes=[(OPENING, STONE, scene)])
    return body, patch_gen5_dialogue_table(text, messages)


# Reforged team, overworld sprite and first message of each dialogue set.
CLUB_LEADERS = (
    (858, 126, 12, 17),
    (857, 127, 23, 28),
    (859, 128, 53, 58),
    (854, 129, 43, 48),
    (860, 130, 33, 38),
    (853, 131, 74, 79),
    (856, 132, 63, 68),
    (855, 133, 84, 89),
)
CLUB_PARTNERS = (
    (865, 141, 94, 99),
    (861, 142, 114, 119),
    (863, 143, 124, 129),
    (862, 144, 134, 139),
    (864, 145, 104, 109),
)
CLUB_SEATS = (CLUB_LEADERS,) * 3 + (CLUB_PARTNERS,)
DAILY_WIN = 0x4598


def club(archive, zone, events, body, text, table, *, trainers):
    from tools.unwritten import sinnoh_escorts as escorts

    raw, messages = scene_data(archive, zone, (0, 1, 2, 5, *range(12, 144)))
    variant = WORK_LOCAL_SCENE + 4
    choices = WORK_LOCAL_SCENE + 5
    host = len(table["npcs"]) + 1
    uid = host + 1
    actors = {0: host, 1: uid, 255: ACTOR_UID_PLAYER}
    greeting = entry_offset(raw, 2)
    departure = entry_offset(raw, 1)

    def welcome(sb):
        sb.actors_pause()
        movement_group(sb, raw, greeting + 8, actors)
        movement_group(sb, raw, greeting + 18, actors)
        sb.say(0, host)
        sb.work_set_const(OPENING, VISIT)
        end(sb)

    def history(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, CAUGHT)
        sb.jump_if(CMP_LT, "legend")
        sb.say(2, host)
        end(sb)
        sb.label("legend")
        sb.say(1, host)
        end(sb)

    def buck(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(5, uid)
        sb.player_get_pos()
        for row, offset in ((7, 82), (8, 102), (9, 122)):
            sb.work_cmp_const(0x8011, row)
            sb.jump_if(CMP_NE, f"skip{row}")
            movement_group(sb, raw, departure + offset, actors)
            sb.jump("exit")
            sb.label(f"skip{row}")
        sb.label("exit")
        sb.actor_delete(uid)
        sb.flag_set(LOCAL_FLAG)
        sb.work_set_const(OPENING, HEATRAN)
        end(sb)

    body, script, _ = append_script_entry(body, history)
    actor(table, events, 0, script, 0)
    body, script, _ = append_script_entry(body, buck)
    actor(table, events, 1, script, 0, LOCAL_FLAG)
    body, scene, _ = append_script_entry(body, welcome)

    def rematch(sb):
        def line(index):
            display = sb.actor_msg if index in (0, 3) else sb.say
            sb.work_cmp_const(variant, 0)
            sb.jump_if(CMP_NE, f"alternate{index}")
            display(first + index, guest)
            sb.jump(f"end{index}")
            sb.label(f"alternate{index}")
            display(second + index, guest)
            sb.label(f"end{index}")

        asked = WORK_LOCAL_SCENE + seat
        sb.actors_pause()
        sb.face_player()
        sb.flag_get(DAILY_WIN + seat)
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "done")
        sb.work_cmp_const(asked, 0)
        sb.jump_if(CMP_NE, "again")
        line(0)
        sb.jump("ask")
        sb.label("again")
        line(3)
        sb.label("ask")
        sb.yes_no(0x8020)
        sb.actor_msg_close()
        sb.work_cmp_const(0x8020, 0)
        sb.jump_if(CMP_NE, "declined")
        line(1)
        from tools.unwritten.sinnoh_villa import CLUB_BATTLES

        sb.work_cmp_const(CLUB_BATTLES, 50)
        sb.jump_if(CMP_GE, "battle")
        sb.emit(struct.pack("<3H", 0x26, CLUB_BATTLES, 1))
        sb.label("battle")
        challenge(sb, trainers[2999 + team])
        sb.flag_set(DAILY_WIN + seat)
        sb.label("done")
        line(4)
        if team in (858, 856):
            for other in range(3):
                if other != seat:
                    sb.work_cmp_const(choices + other, 6 if team == 858 else 0)
                    sb.jump_if(CMP_EQ, "family")
            sb.jump("finished")
            sb.label("family")
            sb.say(22 if team == 858 else 73, guest)
            sb.label("finished")
        end(sb)
        sb.label("lost")
        sb.party_heal()
        end(sb)
        sb.label("declined")
        sb.work_set_const(asked, 1)
        line(2)
        end(sb)

    flags = []
    # The 29 possible visitors use map-local flags 51..79 below Buck.
    hide = LOCAL_FLAG - sum(map(len, CLUB_SEATS))
    for roster in CLUB_SEATS:
        flags.append(range(hide, hide + len(roster)))
        hide += len(roster)
    for seat, roster in enumerate(CLUB_SEATS):
        for (team, graphic, first, second), hide in zip(
            roster, flags[seat], strict=True
        ):
            guest = len(table["npcs"]) + 1
            body, entry, _ = append_script_entry(body, rematch)
            actor(table, events, seat + 2, entry, 0, hide, graphic=graphic)

    def init(sb):
        sb.flag_set(LOCAL_FLAG)
        for seat, group in enumerate(flags):
            sb.work_set_const(WORK_LOCAL_SCENE + seat, 0)
            for flag in group:
                sb.flag_set(flag)
        sb.work_cmp_const(OPENING, RETURN)
        sb.jump_if(CMP_LT, "done")
        sb.work_cmp_const(OPENING, HEATRAN)
        sb.jump_if(CMP_LT, "buck")
        sb.jump("draw")
        sb.label("buck")
        sb.flag_reset(LOCAL_FLAG)
        sb.label("draw")
        sb.work_set_const(UNWRITTEN_WORK_STORY_ACTION, 0x15F)
        sb.emit(struct.pack("<3H", 0x29, variant, UNWRITTEN_WORK_STORY_ACTION))
        for seat, group in enumerate(flags):
            for pick, flag in enumerate(group):
                skip = f"skip{flag}"
                sb.work_cmp_const(choices + seat, pick)
                sb.jump_if(CMP_NE, skip)
                if seat == 3:
                    # Cheryl is mandatory on the badge route. Ineligible guests
                    # leave a vacant seat instead of drawing a replacement.
                    room = {
                        1: escorts.IRON,
                        2: escorts.VICTORY,
                        4: escorts.WAYWARD,
                    }.get(pick)
                    if room is not None:
                        sb.work_cmp_const(escorts.PARTNERS[room][2], escorts.FINISHED)
                        sb.jump_if(CMP_NE, "done")
                    elif pick == 3:
                        sb.work_cmp_const(OPENING, HEATRAN)
                        sb.jump_if(CMP_LT, "done")
                sb.flag_reset(flag)
                sb.label(skip)
        sb.label("done")
        sb.halt()

    body, start, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, start)], [(OPENING, RETURN, scene)])
    return body, patch_gen5_dialogue_table(text, messages)


SURVIVAL = 450
INVITED, BARRY_WON = 0x4596, 0x4597


def survival(archive, zone, events, body, text, table, *, trainers):
    from tools.unwritten.sinnoh_hearthome import rival_battle
    from tools.unwritten.sinnoh_trainers import WEEKEND_TEAMS, WEEKEND_MASTER_TEAMS

    _, messages = scene_data(archive, zone, (0, 1))
    _, rival = scene_data(archive, zone, range(2, 7), names=("Barry", "[HILBERT]"))
    messages.update(rival)
    buck = len(table["npcs"]) + 1
    barry = buck + 1
    x, z, target, *_ = events["warps"][0]
    if (x, z, target) != (652, 338, CLUB):
        raise ValueError("Unexpected Battleground door")

    def init(sb):
        sb.flag_set(LOCAL_FLAG)
        sb.flag_set(LOCAL_FLAG + 1)
        sb.work_cmp_const(OPENING, RETURN)
        sb.jump_if(CMP_LT, "locked")
        sb.flag_reset(LOCAL_FLAG + 1)
        sb.work_cmp_const(OPENING, RETURN)
        sb.jump_if(CMP_NE, "done")
        sb.flag_get(INVITED)
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "done")
        sb.flag_reset(LOCAL_FLAG)
        sb.label("done")
        sb.halt()
        sb.label("locked")
        sb.emit(struct.pack("<5H", 0x1D8, 0, 2047, 0, 2047))
        sb.halt()

    def door(sb):
        sb.work_cmp_const(OPENING, RETURN)
        sb.jump_if(CMP_LT, "locked")
        sb.halt()
        sb.label("locked")
        sb.actors_pause()
        sb.narrate(1)
        end(sb)

    def invitation(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(0, buck)
        sb.actor_move(buck, [walk_cmd(DIR_UP, 1)])
        sb.actor_move_wait()
        sb.actor_delete(buck)
        sb.flag_set(INVITED)
        end(sb)

    def weekend(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, HEATRAN)
        sb.jump_if(CMP_LT, "waiting")
        sb.emit(struct.pack("<2H", 0xCF, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "battle")
        sb.work_cmp_const(0x8010, 6)
        sb.jump_if(CMP_NE, "weekday")
        sb.label("battle")
        sb.flag_get(BARRY_WON)
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "done")
        sb.say(2, barry)
        sb.work_set_const(UNWRITTEN_WORK_STORY_ACTION, 0x15E)
        sb.work_cmp_const(UNWRITTEN_WORK_STORY_ACTION, 20)
        sb.jump_if(CMP_LT, "regular")
        rival_battle(sb, trainers, tuple(WEEKEND_MASTER_TEAMS))
        sb.jump("won")
        sb.label("regular")
        rival_battle(sb, trainers, tuple(WEEKEND_TEAMS))
        sb.label("won")
        sb.flag_set(BARRY_WON)
        sb.say(3, barry)
        end(sb)
        sb.label("lost")
        sb.party_heal()
        end(sb)
        for label, message in (("waiting", 5), ("weekday", 4), ("done", 6)):
            sb.label(label)
            sb.say(message, barry)
            end(sb)

    body, entry, _ = append_script_entry(body, invitation)
    actor(table, events, 8, entry, 16, LOCAL_FLAG)
    body, entry, _ = append_script_entry(body, weekend)
    actor(table, events, 11, entry, 16, LOCAL_FLAG + 1)
    body, entry, _ = append_script_entry(body, door)
    table["bgs"].append(struct.pack("<4H3i", entry, 0, 0, 0, x, z, 16))
    body, start, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, start)], [])
    return body, patch_gen5_dialogue_table(text, messages)
