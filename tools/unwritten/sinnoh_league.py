"""The League lobby, lifts and Sinnoh title challenge."""

import struct

from tools.story.cinematic_director import walk_cmd
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_CHAMPION_STAGE
from tools.unwritten.kanto import LOCAL_FLAG, build_init
from tools.unwritten.sinnoh_actors import BARRY, SCENE_ACTOR_BASE, ROWAN, ACTOR_BASE
from tools.unwritten.sinnoh_celestic import challenge
from tools.unwritten.sinnoh_hearthome import rival_battle
from tools.unwritten.sinnoh_lakes import reset_guardians
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_sunyshore import WATERFALL
from tools.unwritten.sinnoh_trainers import LEAGUE_TEAMS
from tools.unwritten.sinnoh_twinleaf import OPENING
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    CMP_EQ,
    CMP_NE,
    CMP_GE,
    CMP_LT,
    DIR_DOWN,
    DIR_LEFT,
    DIR_RIGHT,
    DIR_UP,
    UNWRITTEN_WORK_STORY_ACTION,
    make_trigger_record,
)

LOBBY, CHAMPION, CORRIDOR, HALL = 175, 185, 186, 187
MEMBERS = (177, 179, 181, 183)
LIFTS = (176, 178, 180, 182, 184)
GUARD = WATERFALL + 1
# Each member has a one-time entrance and a separate ready-to-battle stage.
AARON, BERTHA, FLINT, LUCIAN, CYNTHIA = range(GUARD + 1, GUARD + 10, 2)
RECORD, INDUCT, CHAMP = range(CYNTHIA + 1, CYNTHIA + 4)


# Rechallenging the League must preserve the National Dex and Battle Zone story stage.
REMATCH = 0x5093
RUNS = (OPENING, REMATCH)


def advance(sb, stage):
    sb.work_cmp_const(OPENING, CHAMP)
    sb.jump_if(CMP_GE, f"again{stage}")
    sb.work_set_const(OPENING, stage)
    sb.jump(f"advanced{stage}")
    sb.label(f"again{stage}")
    sb.work_set_const(REMATCH, 0 if stage in (GUARD, CHAMP) else stage)
    sb.label(f"advanced{stage}")


def fight_team(sb, trainers, index):
    sb.work_cmp_const(OPENING, CHAMP)
    sb.jump_if(CMP_GE, "rematch")
    challenge(sb, trainers[2999 + (261, 262, 263, 264, 267)[index]])
    sb.jump("won")
    sb.label("rematch")
    challenge(sb, trainers[2999 + 866 + index])
    sb.label("won")


def lobby(archive, zone, events, body, text, table, *, trainers):
    if CHAMP != UNWRITTEN_SINNOH_CHAMPION_STAGE:
        raise ValueError("Sinnoh PC unlock stage disagrees with League induction")
    _, messages = scene_data(archive, zone, range(5), names=("Barry", "[HILBERT]"))
    uid = len(table["npcs"]) + 1
    guest = SCENE_ACTOR_BASE

    def rival(sb):
        sb.actors_pause()
        sb.actor_new(11, 6, DIR_UP, guest, BARRY)
        sb.say(0, guest)
        rival_battle(sb, trainers, LEAGUE_TEAMS)
        sb.say(1, guest)
        sb.work_set_const(OPENING, GUARD)
        sb.label("lost")
        sb.party_heal()
        sb.actor_delete(guest)
        end(sb)

    def check(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(2, uid)
        sb.work_cmp_const(OPENING, GUARD)
        sb.jump_if(CMP_EQ, "admit")
        sb.work_cmp_const(OPENING, CHAMP)
        sb.jump_if(CMP_LT, "done")
        sb.label("admit")
        sb.say(3, uid)
        sb.actor_move(uid, [walk_cmd(DIR_RIGHT, 1)])
        sb.actor_move_wait()
        sb.say(4, uid)
        advance(sb, AARON)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, rival)
    on_step(table, events, 4, WATERFALL, script, y=0)
    body, script, _ = append_script_entry(body, check)
    actor(table, events, 0, script, 0, LOCAL_FLAG)

    def init(sb):
        sb.flag_reset(LOCAL_FLAG)
        sb.work_cmp_const(OPENING, AARON)
        sb.jump_if(CMP_LT, "done")
        sb.work_cmp_const(OPENING, CHAMP)
        sb.jump_if(CMP_LT, "hide")
        sb.work_cmp_const(REMATCH, CHAMP)
        sb.jump_if(CMP_EQ, "done")
        sb.work_cmp_const(REMATCH, 0)
        sb.jump_if(CMP_EQ, "done")
        sb.label("hide")
        sb.flag_set(LOCAL_FLAG)
        sb.label("done")
        sb.halt()

    # Save in the lobby so the stored position can never replay induction.
    # Consume the pending marker before the native dual save takes its snapshot.
    messages[100] = "Saving your Hall of Fame team...\nPlease don’t turn off the power."
    messages[101] = "Your team entered the Hall of Fame!\nYour progress was saved."
    messages[102] = (
        "The Hall of Fame record couldn’t be saved.\nPlease save your game manually."
    )

    def save_team(sb):
        sb.actors_pause()
        sb.work_set_const(REMATCH, 0)
        sb.system_msg(100)
        sb.work_set_const(UNWRITTEN_WORK_STORY_ACTION, 0x15D)
        sb.system_msg_close()
        sb.work_cmp_const(UNWRITTEN_WORK_STORY_ACTION, 1)
        sb.jump_if(CMP_EQ, "saved")
        sb.narrate(102)
        sb.jump("done")
        sb.label("saved")
        sb.narrate(101)
        sb.label("done")
        end(sb)

    body, scene, _ = append_script_entry(body, save_team)
    body, entry, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, entry)], [(REMATCH, CHAMP, scene)])
    return body, patch_gen5_dialogue_table(text, messages)


def lift(body, table, i, base):
    stage = AARON + 2 * LIFTS.index(i)
    z = 19 if i == LIFTS[-1] else 11
    height = 10 if i == LIFTS[0] else 5

    def rise(sb):
        sb.map_change_core(base + i, 4, height, z - 1, DIR_UP)
        sb.halt()

    body, script, _ = append_script_entry(body, rise)
    table["triggers"].extend(
        make_trigger_record(
            scr_id=script, expected_val=stage, work_id=work, x=4, z=z, y_px=0
        )
        for work in RUNS
    )
    return body


def lose(sb, base):
    sb.label("lost")
    advance(sb, GUARD)
    sb.party_heal()
    sb.map_change_core(base + LOBBY, 11, 0, 7, DIR_DOWN)
    end(sb)


def member(archive, zone, events, body, text, table, *, trainers, index, base):
    stage = AARON + 2 * index
    _, messages = scene_data(archive, zone, range(4 if stage == FLINT else 3))
    uid = len(table["npcs"]) + 1

    def enter(sb):
        sb.actors_pause()
        advance(sb, stage + 1)
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_UP, 2)])
        sb.actor_move_wait()
        end(sb)

    def fight(sb):
        sb.actors_pause()
        sb.face_player()
        for work in RUNS:
            sb.work_cmp_const(work, stage + 1)
            sb.jump_if(CMP_EQ, "start")
        sb.say(3 if stage == FLINT else 2, uid)
        sb.jump("done")
        sb.label("start")
        sb.say(0, uid)
        if stage == FLINT:
            sb.say(1, uid)
        fight_team(sb, trainers, index)
        sb.say(2 if stage == FLINT else 1, uid)
        advance(sb, stage + 2)
        sb.label("done")
        end(sb)
        lose(sb, base)

    body, script, _ = append_script_entry(body, fight)
    actor(table, events, 0, script, 0)
    body, scene, _ = append_script_entry(body, enter)

    def stop(sb):
        sb.actors_pause()
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_DOWN, 1)])
        sb.actor_move_wait()
        end(sb)

    body, block, _ = append_script_entry(body, stop)
    table["triggers"].extend(
        make_trigger_record(
            scr_id=block, expected_val=stage + 1, work_id=work, x=8, z=3, y_px=0
        )
        for work in RUNS
    )
    table["trailer"] = build_init([], [(work, stage, scene) for work in RUNS])
    return body, patch_gen5_dialogue_table(text, messages)


def champion(archive, zone, events, body, text, table, *, trainers, base):
    _, messages = scene_data(archive, zone, range(3))
    uid = len(table["npcs"]) + 1

    def battle(sb):
        sb.actors_pause()
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_UP, 5)])
        sb.actor_move_wait()
        sb.say(0, uid)
        fight_team(sb, trainers, 4)
        sb.say(1, uid)
        sb.say(2, uid)
        sb.actor_delete(uid)
        advance(sb, RECORD)
        sb.map_change_warp(base + CORRIDOR, 5, 22, DIR_UP)
        end(sb)
        lose(sb, base)

    body, script, _ = append_script_entry(body, battle)
    actor(table, events, 0, script, 0, LOCAL_FLAG)

    def init(sb):
        sb.flag_reset(LOCAL_FLAG)
        for work in RUNS:
            sb.work_cmp_const(work, CYNTHIA)
            sb.jump_if(CMP_EQ, "done")
        sb.flag_set(LOCAL_FLAG)
        sb.label("done")
        sb.halt()

    body, entry, _ = append_script_entry(body, init)
    table["trailer"] = build_init(
        [(2, entry)], [(work, CYNTHIA, script) for work in RUNS]
    )
    return body, patch_gen5_dialogue_table(text, messages)


def corridor(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, range(8))
    cynthia = SCENE_ACTOR_BASE
    rowan = cynthia + 1

    def meet(sb):
        sb.actors_pause()
        sb.actor_new(5, 20, DIR_DOWN, cynthia, ACTOR_BASE + 138)
        sb.say(0, cynthia)
        sb.actor_new(4, 21, DIR_RIGHT, rowan, ROWAN)
        for line in range(1, 5):
            sb.say(line, rowan if line % 2 else cynthia)
        sb.say(5, cynthia)
        sb.say(7, cynthia)
        sb.actor_delete(rowan)
        sb.actor_delete(cynthia)
        advance(sb, INDUCT)
        end(sb)

    body, script, _ = append_script_entry(body, meet)
    table["trailer"] = build_init([], [(work, RECORD, script) for work in RUNS])
    return body, patch_gen5_dialogue_table(text, messages)


def hall(archive, zone, events, body, text, table, *, base):
    _, messages = scene_data(archive, zone, range(7))
    cynthia = SCENE_ACTOR_BASE
    rowan = cynthia + 1

    def record(sb):
        sb.actors_pause()
        sb.actor_new(9, 6, DIR_LEFT, cynthia, ACTOR_BASE + 138)
        sb.actor_new(7, 6, DIR_RIGHT, rowan, ROWAN)
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_UP, 8)])
        sb.actor_move_wait()
        sb.work_cmp_const(OPENING, CHAMP)
        sb.jump_if(CMP_GE, "returning")
        sb.say(0, rowan)
        sb.say(2, cynthia)
        sb.jump("welcome")
        sb.label("returning")
        sb.say(1, rowan)
        sb.say(3, cynthia)
        sb.label("welcome")
        sb.say(4, cynthia)
        sb.narrate(6)
        sb.work_set_const(UNWRITTEN_WORK_STORY_ACTION, 0x220)
        sb.emit(struct.pack("<3H", 0x227, 0x47, 1))  # Hall of Fame entries
        sb.party_heal()
        reset_guardians(sb)
        from tools.unwritten.sinnoh_events import ORB_ROOMS

        for room, _, work in ORB_ROOMS:
            sb.work_cmp_const(work, 2)
            sb.jump_if(CMP_NE, f"keep{room}")
            sb.work_set_const(work, 0)
            sb.label(f"keep{room}")
        advance(sb, CHAMP)
        sb.work_set_const(REMATCH, CHAMP)
        sb.map_change_core(base + LOBBY, 11, 0, 7, DIR_DOWN)
        end(sb)

    body, script, _ = append_script_entry(body, record)
    table["trailer"] = build_init([], [(work, INDUCT, script) for work in RUNS])
    return body, patch_gen5_dialogue_table(text, messages)
