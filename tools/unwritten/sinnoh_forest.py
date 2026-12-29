"""Cheryl's escort through Eterna Forest."""

import struct

from tools.story.cinematic_director import face_cmd, walk_cmd
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten.kanto import LOCAL_FLAG, WORK_LOCAL_SCENE, build_init
from tools.unwritten.sinnoh_actors import SCENE_ACTOR_BASE, ACTOR_BASE
from tools.unwritten.sinnoh_items import GARDENIA_LEFT
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_scripts import gift
from tools.unwritten.sinnoh_trainers import CHERYL
from tools.unwritten.sinnoh_twinleaf import OPENING, movement_group
from tools.unwritten.sinnoh_verity import FOLLOWER, end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    CMP_EQ,
    CMP_LT,
    CMP_NE,
    DIR_DOWN,
    DIR_LEFT,
    DIR_RIGHT,
    DIR_UP,
)

FOREST = 203
WAITING, RETURNING, ESCORT, CLEAR = 38, 39, 40, 41


def escort(
    body,
    table,
    uid,
    model,
    trainer,
    stage,
    *,
    work=OPENING,
    visible=None,
    on_enter=None,
):
    def talk(sb):
        sb.actors_pause()
        sb.say(2, FOLLOWER)
        end(sb)

    body, conversation, _ = append_script_entry(body, talk)

    def pair(sb):
        sb.emit(
            struct.pack("<8H", 0x250, uid, 0, 1, trainer, conversation, 0x22E, FOLLOWER)
        )

    def init(sb):
        if on_enter:
            on_enter(sb)
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        if visible is not None:
            sb.flag_set(LOCAL_FLAG)
            sb.work_cmp_const(work, visible)
            sb.jump_if(CMP_NE, "hidden")
            sb.flag_reset(LOCAL_FLAG)
            sb.label("hidden")
        sb.work_cmp_const(work, stage)
        sb.jump_if(CMP_NE, "done")
        sb.work_set_const(WORK_LOCAL_SCENE, 1)
        sb.label("done")
        sb.halt()

    def resume(sb):
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        # The native follow configuration lives in RAM. Rebuild it after a load.
        sb.emit(struct.pack("<2H", 0x252, 0x8010))
        sb.work_cmp_const(0x8010, trainer)
        sb.jump_if(CMP_EQ, "done")
        sb.emit(struct.pack("<3H", 0x251, 0, 0))
        sb.player_get_pos()
        sb.actor_new(0x8010, 0x8011, DIR_DOWN, uid, model)
        pair(sb)
        sb.label("done")
        sb.halt()

    body, script, _ = append_script_entry(body, resume)
    body, setup, _ = append_script_entry(body, init)
    table["trailer"] = build_init(
        [(2, setup), (4, setup)], [(WORK_LOCAL_SCENE, 1, script)]
    )
    return body, pair


def forest(archive, zone, events, body, text, table, *, trainers):
    raw, messages = scene_data(archive, zone, (*range(8), 11, 12, 13))
    messages[100] = "[HILBERT] obtained the Soothe Bell!"
    messages[101] = "There is no room in the Bag."
    cheryl = SCENE_ACTOR_BASE
    (obj,) = [o for o in events["objects"] if o[0] == 0]
    model = ACTOR_BASE + obj[1]
    trainer = trainers[CHERYL + 2999]

    gardenia = len(table["npcs"]) + 1

    def chateau(sb):
        sb.flag_set(LOCAL_FLAG)
        sb.work_cmp_const(OPENING, CLEAR + 1)
        sb.jump_if(CMP_LT, "away")
        sb.flag_get(GARDENIA_LEFT)
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "away")
        sb.flag_reset(LOCAL_FLAG)
        sb.label("away")

    def rumors(sb):
        start = entry_offset(raw, 6)
        sb.actors_pause()
        sb.face_player()
        sb.say(11, gardenia)
        movement_group(sb, raw, start + 13, {24: gardenia})
        sb.face_player()
        sb.say(12, gardenia)
        sb.say(13, gardenia)
        sb.player_get_dir()
        for direction, offset in enumerate((91, 109, 127, 145)):
            sb.work_cmp_const(0x8010, direction)
            sb.jump_if(CMP_NE, f"next{direction}")
            movement_group(sb, raw, start + offset, {24: gardenia})
            sb.jump("gone")
            sb.label(f"next{direction}")
        sb.label("gone")
        sb.actor_delete(gardenia)
        sb.flag_set(GARDENIA_LEFT)
        end(sb)

    body, script, _ = append_script_entry(body, rumors)
    actor(table, events, 24, script, 16, LOCAL_FLAG)
    body, pair = escort(body, table, cheryl, model, trainer, ESCORT, on_enter=chateau)

    def join(sb):
        sb.actors_pause()
        sb.actor_new(*obj[12:14], DIR_DOWN, cheryl, model)
        sb.player_get_pos()
        sb.work_cmp_const(0x8010, 28)
        sb.jump_if(CMP_NE, "east")
        sb.actor_move(cheryl, [walk_cmd(DIR_DOWN, 1)])
        sb.jump("arrived")
        sb.label("east")
        sb.actor_move(
            cheryl, [walk_cmd(DIR_DOWN, 1), walk_cmd(DIR_RIGHT, 1), face_cmd(DIR_DOWN)]
        )
        sb.label("arrived")
        sb.actor_move_wait()
        sb.actor_move(ACTOR_UID_PLAYER, [face_cmd(DIR_UP)])
        sb.actor_move_wait()
        sb.work_cmp_const(OPENING, WAITING)
        sb.jump_if(CMP_NE, "return")
        sb.say(0, cheryl)
        sb.jump("team")
        sb.label("return")
        sb.say(3, cheryl)
        sb.label("team")
        sb.narrate(1)
        sb.say(2, cheryl)
        sb.party_heal()
        pair(sb)
        sb.work_set_const(OPENING, ESCORT)
        end(sb)

    def leave(sb):
        sb.actors_pause()
        sb.emit(struct.pack("<3H", 0x251, 0, 0))
        sb.say(4, FOLLOWER)
        sb.actor_delete(FOLLOWER)
        sb.work_set_const(OPENING, RETURNING)
        end(sb)

    def exit_east(sb):
        sb.actors_pause()
        sb.say(5, FOLLOWER)
        sb.say(6, FOLLOWER)
        gift(sb, 218, 100, failure="full", alternate=(messages, 251, "a Silk Scarf"))
        sb.emit(struct.pack("<3H", 0x251, 0, 0))
        sb.player_get_pos()
        group = {0: FOLLOWER, 255: ACTOR_UID_PLAYER}
        start = entry_offset(raw, 2)
        for z in range(34, 40):
            sb.work_cmp_const(0x8011, z)
            sb.jump_if(CMP_NE, f"next{z}")
            movement_group(sb, raw, start + 163 + 24 * (z - 34), group)
            sb.jump("bye")
            sb.label(f"next{z}")
        sb.label("bye")
        movement_group(sb, raw, start + 307, group)
        sb.say(7, FOLLOWER)
        movement_group(sb, raw, start + 322, group)
        sb.actor_delete(FOLLOWER)
        sb.work_set_const(OPENING, CLEAR)
        sb.jump("done")
        sb.label("full")
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_LEFT, 1)])
        sb.actor_move_wait()
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, join)
    for stage in (WAITING, RETURNING):
        on_step(table, events, 1, stage, script)
    for entry, fn in ((2, leave), (3, exit_east)):
        body, script, _ = append_script_entry(body, fn)
        on_step(table, events, entry, ESCORT, script)
    return body, patch_gen5_dialogue_table(text, messages)
