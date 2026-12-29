"""Rowan's aide at Cycling Road and the Route 207 hand-off."""

import struct

from tools.story.cinematic_director import walk_cmd
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.sinnoh_actors import ACTOR_BASE, SCENE_ACTOR_BASE
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_sandgem import assistant
from tools.unwritten.sinnoh_scripts import VS_SEEKER, dialogue, gift
from tools.unwritten.sinnoh_twinleaf import OPENING, LOCAL_FLAG, show_during, movement_group
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    UNWRITTEN_WORK_STORY_ACTION,
    CMP_LT,
    CMP_NE,
    DIR_RIGHT,
    DIR_UP,
    DIR_DOWN,
    make_npc_record,
    make_trigger_record,
)

ROUTE = 353
CORONET = 207
HANDOFF = 47
CORD_GIVEN = 0x4552
LINKING_CORD = 731
DOWSING = 471


def substitution(bank, line, code, name):
    words = message_words(bank, line)
    at = words.index(0xFFFE)
    if words[at : at + 5] != [0xFFFE, code, 2, 1, 0]:
        raise ValueError("Unexpected Route 207 message placeholder")
    words[at + 1] = 0x103
    return dialogue(words, names=("[HILBERT]", name))


def aide(archive, zone, events, body, text, table):
    bank = archive.read(f"messages/{zone['text']}.bin")
    messages = {
        3: dialogue(message_words(bank, 3), names=("[HILBERT]", "Dawn")),
        8: dialogue(message_words(bank, 8)),
        6: "[HILBERT] obtained a Linking Cord!",
        101: "There is no room in the Bag.",
    }
    for line in (5, 7):
        messages[line] = substitution(bank, line, 0x134, "\uf000\u0100\u0001\u0001")
    uid = len(table["npcs"]) + 1

    def reward(sb):
        sb.actors_pause()
        sb.face_player()
        sb.flag_get(CORD_GIVEN)
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "advice")
        sb.say(3, uid)
        sb.emit(struct.pack("<HHH", 0xDD, 0, 0x8010))
        sb.emit(struct.pack("<HBHH", 0x5C, 1, 0x8010, 4))
        sb.work_cmp_const(0x8010, 35)
        sb.jump_if(CMP_LT, "few")
        sb.say(5, uid)
        gift(sb, LINKING_CORD, 6, failure="done", unique=False)
        sb.flag_set(CORD_GIVEN)
        sb.jump("done")
        sb.label("few")
        sb.say(7, uid)
        sb.jump("done")
        sb.label("advice")
        sb.say(8, uid)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, reward)
    actor(table, events, 2, script, 0)
    return body, patch_gen5_dialogue_table(text, messages)


def route(archive, zone, events, body, text, table):
    from tools.unwritten.sinnoh_galactic import BIKING

    raw, messages = scene_data(archive, zone, (0, 1, 2))
    messages[2] = (
        "Dawn: The Vs. Seeker helps you find Trainers who want a rematch.[PAGE]Here, take this, too!"
    )
    messages[3] = "Dawn: Good luck on your way to Mt. Coronet!"
    messages.update(
        {
            100: "[HILBERT] obtained the Vs. Seeker!",
            101: "There is no room in the Bag.",
            102: "[HILBERT] obtained the Dowsing MCHN!",
            103: "Left hand",
            104: "Right hand",
        }
    )
    uid = SCENE_ACTOR_BASE
    start = entry_offset(raw, 1)
    group = {18: uid, 255: ACTOR_UID_PLAYER}

    def meet(sb):
        sb.actors_pause()
        sb.player_get_pos()
        assistant(sb, uid, 331, 0x8011, DIR_RIGHT)
        sb.actor_set_gpos(uid, 331, 5, 0x8011, DIR_RIGHT)
        for at in (22, 36, 46):
            movement_group(sb, raw, start + at, group)
        sb.say(0, uid)
        # Both choices lead to the same two gifts in Reforged.
        sb.list_menu_top_right()
        sb.list_menu_add(103, 0)
        sb.list_menu_add(104, 1)
        sb.list_menu_show()
        sb.say(1, uid)
        gift(
            sb,
            VS_SEEKER,
            100,
            failure="leave",
            alternate=(messages, 265, "a Wide Lens"),
        )
        sb.say(2, uid)
        gift(
            sb, DOWSING, 102, failure="leave", alternate=(messages, 277, "a Metronome")
        )
        sb.say(3, uid)
        sb.work_set_const(OPENING, HANDOFF)
        sb.label("leave")
        movement_group(sb, raw, start + 266, group)
        sb.actor_delete(uid)
        end(sb)

    body, script, _ = append_script_entry(body, meet)
    on_step(table, events, 2, BIKING, script, y=80)

    cyclist = len(table["npcs"]) + 1

    def step_aside(sb):
        # A player returning from Coronet before collecting the pass can descend.
        sb.actors_pause()
        sb.player_get_pos()
        sb.work_cmp_const(0x8010, 306)
        sb.jump_if(CMP_NE, "done")
        sb.actor_move(cyclist, [walk_cmd(DIR_RIGHT, 1)])
        sb.actor_move_wait()
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, step_aside)
    table["npcs"].append(
        make_npc_record(
            uid=cyclist,
            obj_id=ACTOR_BASE + 38,
            scr_id=entry,
            flag=LOCAL_FLAG,
            x=306,
            z=717,
            y_fx=80 * 4096,
            direction=DIR_DOWN,
        )
    )
    body = show_during(body, table, 0, BIKING)

    return body, patch_gen5_dialogue_table(text, messages)


# Upper D9/DA tiles. The lower half is one step south, 16 pixels down.
MUD_SLOPES = {
    285: ((7, 8, 40), (7, 26, 40), (7, 37, 40)),
    ROUTE: ((306, 718, 72),),
    356: ((553, 679, 24), (562, 691, 24)),
    362: ((557, 617, 56), (562, 625, 56)),
    406: (
        (785, 325, 8),
        (792, 325, 72),
        (796, 333, 40),
        (780, 337, 8),
        (791, 339, 8),
        (776, 348, 40),
        (794, 370, 72),
        (786, 384, 40),
        (788, 394, 40),
    ),
}


def slopes(room, body, table):
    from tools.unwritten.sinnoh_galactic import BIKING, CYCLING_PASS

    def slope(sb):
        sb.player_get_dir()
        sb.work_cmp_const(0x8010, DIR_UP)
        sb.jump_if(CMP_NE, "free")
        if room == ROUTE:
            sb.work_cmp_const(OPENING, BIKING)
            sb.jump_if(CMP_LT, "slide")
            sb.emit(struct.pack("<4H", 0xB8, CYCLING_PASS, 1, 0x8010))
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_NE, "slide")
        sb.emit(struct.pack("<2H", 0x78, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "slide")
        if offset:
            sb.work_set_const(UNWRITTEN_WORK_STORY_ACTION, 0x2D8)
            sb.work_cmp_const(UNWRITTEN_WORK_STORY_ACTION, 1)
            sb.jump_if(CMP_NE, "slide")
        sb.label("free")
        sb.halt()
        sb.label("slide")
        sb.actors_pause()
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_DOWN, 2 - offset)])
        sb.actor_move_wait()
        end(sb)

    for offset in (0, 1):
        body, entry, _ = append_script_entry(body, slope)
        for x, z, y in MUD_SLOPES[room]:
            table["triggers"].append(
                make_trigger_record(
                    scr_id=entry,
                    expected_val=0,
                    work_id=0,
                    x=x,
                    z=z + offset,
                    y_px=(y - 16 * offset) & 0xFFFF,
                )
            )
    return body


def coronet(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, range(3))
    uid = len(table["npcs"]) + 1
    actor(table, events, 6, 0, 48, LOCAL_FLAG)
    start = entry_offset(raw, 0)
    group = {6: uid, 255: ACTOR_UID_PLAYER}

    def encounter(sb):
        sb.actors_pause()
        for line, offset in enumerate((10, 33, 54)):
            movement_group(sb, raw, start + offset, group)
            sb.say(line, uid)
        movement_group(sb, raw, start + 87, group)
        sb.actor_delete(uid)
        sb.work_set_const(OPENING, HANDOFF + 1)
        end(sb)

    body, script, _ = append_script_entry(body, encounter)
    on_step(table, events, 1, HANDOFF, script)
    body = show_during(body, table, HANDOFF, HANDOFF + 1)
    return body, patch_gen5_dialogue_table(text, messages)
