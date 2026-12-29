"""The Eterna Galactic raid and Cycle Shop rescue."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten.kanto import LOCAL_FLAG, WORK_LOCAL_SCENE, build_init
from tools.unwritten import sinnoh_route207, sinnoh_rotom
from tools.unwritten.sinnoh_actors import ACTOR_BASE, SCENE_ACTOR_BASE
from tools.unwritten.sinnoh_floaroma import fight
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_scripts import gift
from tools.unwritten.sinnoh_trainers import JUPITER
from tools.unwritten.sinnoh_twinleaf import OPENING, movement_group, show_during
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    CMP_EQ,
    CMP_GE,
    CMP_LT,
    CMP_NE,
    DIR_LEFT,
    DIR_UP,
    DIR_DOWN,
)

SHOP, LOBBY, SECOND, THIRD, OFFICE = range(71, 76)
ARRIVAL, RAID, RESCUED, BIKING = range(43, 47)
CYCLING_PASS = 480  # Unused rail Pass in the native Key Items pocket.


def install_pass(system):
    from tools.unwritten.base_lib import decode_gen5_text

    if decode_gen5_text(system[64])[CYCLING_PASS] != "Pass":
        raise ValueError("Cycling Road Pass slot is already assigned")
    for bank, name in (
        (
            63,
            "A pass from Eterna's Cycle Shop.\nShow it at either gate to ride\non Cycling Road.",
        ),
        (64, "Cycling Road Pass"),
        (481, "a Cycling Road Pass"),
        (482, "Cycling Road Passes"),
    ):
        system[bank] = patch_gen5_dialogue_table(system[bank], {CYCLING_PASS: name})


def talk(sb, uid, line):
    sb.actors_pause()
    sb.face_player()
    sb.say(line, uid)
    end(sb)


def floor(archive, zone, events, body, text, table, *, level):
    lines = {LOBBY: (3, 4), SECOND: (0, 1), THIRD: (0,)}[level]
    raw, messages = scene_data(
        archive, zone, (*lines, 0, 1, 2) if level == LOBBY else lines
    )
    scenes = []
    for obj, line in enumerate(lines):
        uid = len(table["npcs"]) + 1
        body, script, _ = append_script_entry(body, lambda sb: talk(sb, uid, line))
        actor(table, events, obj, script, 0, LOCAL_FLAG)
    if level == LOBBY:
        disguise = len(table["npcs"]) + 1
        looker = SCENE_ACTOR_BASE
        body, conversation, _ = append_script_entry(
            body, lambda sb: talk(sb, disguise, 2)
        )
        actor(table, events, 4, conversation, 0, LOCAL_FLAG)

        def reveal(sb):
            sb.actors_pause()
            start = entry_offset(raw, 4)
            group = {4: disguise, 5: looker, 255: ACTOR_UID_PLAYER}
            movement_group(sb, raw, start + 2, group)
            sb.say(0, disguise)
            movement_group(sb, raw, start + 25, group)
            sb.actor_delete(disguise)
            sb.actor_new(12, 15, DIR_LEFT, looker, ACTOR_BASE + 213)
            sb.say(1, looker)
            movement_group(sb, raw, start + 86, group)
            sb.actor_delete(looker)
            sb.actor_add(disguise)
            sb.actor_set_gpos(disguise, 12, 0, 15, DIR_LEFT)
            sb.work_set_const(OPENING, RAID)
            end(sb)

        body, script, _ = append_script_entry(body, reveal)
        scenes.append((OPENING, ARRIVAL, script))
    body = show_during(
        body,
        table,
        ARRIVAL,
        RESCUED,
        scenes=scenes,
        on_enter=sinnoh_rotom.door if level == LOBBY else None,
    )
    return body, patch_gen5_dialogue_table(text, messages)


def office(archive, zone, events, body, text, table, *, trainers):
    raw, messages = scene_data(archive, zone, range(6))
    first = len(table["npcs"]) + 1
    commander, clefairy, owner, buneary = range(first, first + 4)

    def rescue(sb):
        sb.actors_pause()
        sb.face_player()
        start = entry_offset(raw, 1)
        group = {2: owner, 255: ACTOR_UID_PLAYER}
        movement_group(sb, raw, start + 8, group)
        sb.say(0, commander)
        fight(sb, trainers, JUPITER)
        sb.say(1, commander)
        sb.emit(struct.pack("<2H", 0x95, trainers[JUPITER + 2999]))
        sb.actor_delete(commander)
        sb.player_get_dir()
        sb.work_cmp_const(0x8010, DIR_UP)
        sb.jump_if(CMP_EQ, "south")
        sb.work_cmp_const(0x8010, DIR_LEFT)
        sb.jump_if(CMP_EQ, "east")
        movement_group(sb, raw, start + 174, group)
        sb.jump("thanks")
        sb.label("east")
        movement_group(sb, raw, start + 156, group)
        sb.jump("thanks")
        sb.label("south")
        movement_group(sb, raw, start + 130, group)
        sb.label("thanks")
        sb.say(4, owner)
        for uid in (owner, clefairy, buneary):
            sb.actor_delete(uid)
        sb.work_set_const(OPENING, RESCUED)
        sb.jump("done")
        sb.label("lost")
        sb.party_heal()
        sb.label("done")
        end(sb)

    body = show_during(body, table, RAID, RESCUED)
    body, script, _ = append_script_entry(body, rescue)
    actor(table, events, 0, script, 0, LOCAL_FLAG)
    for obj, line in [(1, 2), (2, 3), (3, 5)]:
        body, script, _ = append_script_entry(
            body, lambda sb: talk(sb, first + obj, line)
        )
        actor(table, events, obj, script, 0, LOCAL_FLAG)
    return body, patch_gen5_dialogue_table(text, messages)


def shop(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, range(5))
    messages[0] = (
        "Thanks for rescuing me![PAGE]This pass will get you through\neither gate on Cycling Road."
    )
    messages[1] = "Keep the pass in your Bag and ride\nyour Bicycle through the gate."
    messages[100] = "[HILBERT] obtained the Cycling Road Pass!"
    messages[101] = "There is no room in the Bag."
    owner = len(table["npcs"]) + 1

    def thanks(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, RESCUED)
        sb.jump_if(CMP_LT, "done")
        sb.emit(struct.pack("<4H", 0xB8, CYCLING_PASS, 1, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "issued")
        sb.say(0, owner)
        gift(sb, CYCLING_PASS, 100, unique=False, failure="done")
        sb.label("issued")
        # Returning players can collect the pass without rewinding their story.
        sb.work_cmp_const(OPENING, RESCUED)
        sb.jump_if(CMP_NE, "manual")
        sb.work_set_const(OPENING, BIKING)
        sb.label("manual")
        sb.say(1, owner)
        sb.label("done")
        end(sb)

    def customer(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, RESCUED)
        sb.jump_if(CMP_GE, "back")
        sb.say(3, owner + 1)
        sb.jump("done")
        sb.label("back")
        sb.say(4, owner + 1)
        sb.label("done")
        end(sb)

    body = show_during(body, table, RESCUED)
    for obj, fn in enumerate((thanks, customer, lambda sb: talk(sb, owner + 2, 2))):
        body, script, _ = append_script_entry(body, fn)
        actor(table, events, obj, script, 0, 0 if obj == 1 else LOCAL_FLAG)
    return body, patch_gen5_dialogue_table(text, messages)


NORTH_GATE, SOUTH_GATE = 80, 351
CYCLING = 0x4588


def cycling_gate(archive, zone, events, body, text, table, *, north):
    raw, messages = scene_data(archive, zone, (1,))
    messages[100] = (
        "You need a Cycling Road Pass.[PAGE]Ask the owner of the Cycle Shop\nin Eterna City."
    )
    obj = 1 if north else 0
    source = next(o for o in events["objects"] if o[0] == obj)
    (guard,) = [
        struct.unpack_from("<H", npc)[0]
        for npc in table["npcs"]
        if struct.unpack_from("<HH", npc, 28) == tuple(source[12:14])
    ]

    def init(sb):
        sb.work_set_const(WORK_LOCAL_SCENE, 2)
        sb.halt()

    def arriving(sb):
        sb.flag_reset(CYCLING)
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        sb.emit(struct.pack("<2H", 0x78, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "free")
        sb.player_get_pos()
        sb.work_cmp_const(0x8011, 8 if north else 7)
        sb.jump_if(CMP_LT if north else CMP_GE, "free")
        sb.flag_set(CYCLING)
        sb.work_set_const(WORK_LOCAL_SCENE, 1)
        sb.label("free")
        sb.halt()

    def release(sb):
        sb.flag_reset(CYCLING)
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        sb.halt()

    body, start, _ = append_script_entry(body, init)
    body, arrival, _ = append_script_entry(body, arriving)
    table["trailer"] = build_init([(2, start)], [(WORK_LOCAL_SCENE, 2, arrival)])
    body, entry, _ = append_script_entry(body, release)
    on_step(table, events, 4, 1, entry, y=0, work=WORK_LOCAL_SCENE)

    def check(sb):
        sb.player_get_dir()
        sb.work_cmp_const(0x8010, DIR_UP if north else DIR_DOWN)
        sb.jump_if(CMP_EQ, "leave")
        sb.work_cmp_const(OPENING, BIKING)
        sb.jump_if(CMP_LT, "no_pass")
        sb.emit(struct.pack("<4H", 0xB8, CYCLING_PASS, 1, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "no_pass")
        sb.emit(struct.pack("<2H", 0x78, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "riding")
        sb.work_set_const(0x8012, 1)
        sb.jump("stop")
        sb.label("no_pass")
        sb.work_set_const(0x8012, 0)
        sb.label("stop")
        sb.actors_pause()
        start = entry_offset(raw, 2)
        group = {obj: guard, 255: ACTOR_UID_PLAYER}
        movement_group(sb, raw, start + 19, group)
        sb.work_cmp_const(0x8012, 0)
        sb.jump_if(CMP_EQ, "pass_message")
        sb.say(1, guard)
        sb.jump("back")
        sb.label("pass_message")
        sb.say(100, guard)
        sb.label("back")
        movement_group(sb, raw, start + 34, group)
        end(sb)
        sb.label("riding")
        sb.flag_set(CYCLING)
        sb.work_set_const(WORK_LOCAL_SCENE, 1)
        sb.label("leave")
        sb.halt()

    body, script, _ = append_script_entry(body, check)
    on_step(table, events, 3, 0, script, y=0, work=WORK_LOCAL_SCENE)
    if north:
        body, text = sinnoh_route207.aide(archive, zone, events, body, text, table)
    return body, patch_gen5_dialogue_table(text, messages)
