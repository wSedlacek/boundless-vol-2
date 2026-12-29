"""Celestic Town, the Old Charm and the cave painting."""

import struct

from tools.story.cinematic_director import walk_cmd
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.unwritten_layout import (
    UNWRITTEN_SINNOH_SURF_STAGE as SURF,
    UNWRITTEN_SINNOH_CHAMPION_STAGE as CHAMP,
)
from tools.unwritten.kanto import LOCAL_FLAG, NO_BLACKOUT
from tools.unwritten.sinnoh_actors import ACTOR_BASE, SCENE_ACTOR_BASE
from tools.unwritten.sinnoh_chase import CHARM, OLD_CHARM, visibility
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_scripts import dialogue, gift
from tools.unwritten.sinnoh_trainers import CELESTIC_GRUNT, CYRUS
from tools.unwritten.sinnoh_twinleaf import OPENING, show_during
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    CMP_NE,
    CMP_EQ,
    CMP_GE,
    CMP_LT,
    DIR_UP,
    DIR_LEFT,
    DIR_RIGHT,
    DIR_DOWN,
    make_npc_record,
)

TOWN, GRANDPARENTS, RUINS = 442, 445, 449
# First unused persistent work after the four Sinnoh roaming records.
RESEARCH = 0x6014
GRUNT, PAINTING, REWARD = range(CHARM + 1, SURF)
LIBRARY = SURF + 1
HM03 = 422


def challenge(sb, trainer):
    sb.trainer_battle(trainer, 0, NO_BLACKOUT)
    sb.trainer_battle_end()
    sb.battle_is_victory()
    sb.work_cmp_const(0x8010, 1)
    sb.jump_if(CMP_NE, "lost")


def grandparents(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, (*range(6), 11))
    if struct.pack("<HHHB", 0x1E, 0x145, 0x2C, 5) not in raw:
        raise ValueError("Unexpected Celestic research flag")
    grandfather = len(table["npcs"]) + 1
    elder = grandfather + 1

    def legend(sb):
        sb.actors_pause()
        sb.face_player()
        sb.confirm(0, "no")
        sb.say(1, grandfather)
        sb.jump("done")
        sb.label("no")
        sb.say(2, grandfather)
        sb.label("done")
        end(sb)

    def research(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, CHAMP)
        sb.jump_if(CMP_LT, "local")
        sb.say(5, elder)
        sb.work_set_const(RESEARCH, 1)
        sb.jump("done")
        sb.label("local")
        # Canalave is bit 11 of the saved Fly destinations.
        sb.emit(struct.pack("<6H", 0x29, 0x8010, 0x5099, 0x12, 0x8010, 1 << 11))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "history")
        sb.say(3, elder)
        sb.jump("done")
        sb.label("history")
        sb.say(4, elder)
        sb.label("done")
        end(sb)

    def read(sb):
        sb.actors_pause()
        sb.narrate(11)
        end(sb)

    body, entry, _ = append_script_entry(body, legend)
    actor(table, events, 0, entry, 0)
    body, entry, _ = append_script_entry(body, research)
    actor(table, events, 1, entry, 0, LOCAL_FLAG)
    body, entry, _ = append_script_entry(body, read)
    # The book is a stationary interaction on the table, without an mmodel.
    (book,) = [o for o in events["objects"] if o[1] == 183]
    table["bgs"].append(struct.pack("<4H3i", entry, 0, 4, 0, *book[12:14], 0))
    body = show_during(body, table, SURF)
    return body, patch_gen5_dialogue_table(text, messages)


ROUTE_218 = 388


def rehearsal(archive, zone, events, body, text, table):
    from tools.unwritten.sinnoh_scripts import conversation, emit

    # The elder clears Reforged's Route 218 roadblock upon accepting the charm.
    raw, messages = scene_data(archive, zone, range(5))
    body = show_during(body, table, 0, PAINTING)
    for obj in events["objects"]:
        if obj[4] != 665:
            continue
        ops = conversation(raw, obj[5])
        body, entry, _ = append_script_entry(body, lambda sb: emit(sb, ops))
        actor(table, events, obj[0], entry, 16, LOCAL_FLAG)
    return body, patch_gen5_dialogue_table(text, messages)


def town(archive, zone, events, body, text, table, *, trainers):
    _, messages = scene_data(archive, zone, (*range(6), *range(7, 12)))
    words = message_words(archive.read(f"messages/{zone['text']}.bin"), 6)
    item = words.index(0x108)
    if words[item - 1 : item + 4] != [0xFFFE, 0x108, 2, 1, 0]:
        raise ValueError("Unexpected Celestic Old Charm message")
    words[item] = 0x103
    messages[6] = dialogue(words, names=("[HILBERT]", "Old Charm"))
    elder = len(table["npcs"]) + 1
    grunt, guide, cynthia = elder + 1, elder + 2, elder + 3

    def warn(sb):
        sb.actors_pause()
        sb.say(0, elder)
        sb.work_cmp_const(OPENING, CHARM)
        sb.jump_if(CMP_NE, "done")
        sb.work_set_const(OPENING, GRUNT)
        sb.label("done")
        end(sb)

    def fight(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, CHARM)
        sb.jump_if(CMP_LT, "decline")
        sb.emit(struct.pack("<4H", 0xB8, OLD_CHARM, 1, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "decline")
        sb.confirm(1, "decline")
        sb.say(2, grunt)
        challenge(sb, trainers[CELESTIC_GRUNT + 2999])
        sb.say(4, grunt)
        sb.actor_delete(grunt)
        sb.actor_delete(elder)
        sb.flag_reset(LOCAL_FLAG + 1)
        sb.actor_add(guide)
        sb.say(5, guide)
        sb.emit(struct.pack("<4H", 0xB6, OLD_CHARM, 1, 0x8010))
        sb.narrate(6)
        sb.say(7, guide)
        sb.work_set_const(OPENING, PAINTING)
        sb.jump("done")
        sb.label("decline")
        sb.say(3, grunt)
        sb.jump("done")
        sb.label("lost")
        sb.party_heal()
        sb.label("done")
        end(sb)

    def advice(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(8, guide)
        end(sb)

    def leave(sb):
        sb.actors_pause()
        sb.work_cmp_const(OPENING, SURF)
        sb.jump_if(CMP_NE, "repeat")
        sb.say(9, cynthia)
        sb.say(10, cynthia)
        sb.work_set_const(OPENING, LIBRARY)
        sb.label("repeat")
        sb.say(11, cynthia)
        end(sb)

    body, script, _ = append_script_entry(body, warn)
    actor(table, events, 3, script, 112, LOCAL_FLAG)
    on_step(table, events, 3, CHARM, script, y=112)
    body, script, _ = append_script_entry(body, fight)
    actor(table, events, 2, script, 80, LOCAL_FLAG)
    body, script, _ = append_script_entry(body, advice)
    table["npcs"].append(
        make_npc_record(
            uid=guide,
            obj_id=ACTOR_BASE + 18,
            scr_id=script,
            x=465,
            z=523,
            direction=DIR_LEFT,
            y_fx=80 * 4096,
            flag=LOCAL_FLAG + 1,
        )
    )
    body, script, _ = append_script_entry(body, leave)
    actor(table, events, 4, script, 80, LOCAL_FLAG + 2)
    body = visibility(
        body,
        table,
        [(0, PAINTING), (PAINTING, SURF), (SURF, LIBRARY + 1)],
        [(OPENING, SURF, script)],
    )
    return body, patch_gen5_dialogue_table(text, messages)


def ruins(archive, zone, events, body, text, table, *, trainers):
    _, messages = scene_data(archive, zone, range(16))
    messages[100] = "[HILBERT] obtained HM03!"
    messages[101] = "There is no room in the Bag."
    elder, boss = SCENE_ACTOR_BASE, SCENE_ACTOR_BASE + 1

    def inspect(sb):
        sb.actors_pause()
        sb.work_cmp_const(OPENING, SURF)
        sb.jump_if(CMP_GE, "repeat")
        sb.work_cmp_const(OPENING, PAINTING)
        sb.jump_if(CMP_LT, "repeat")
        sb.player_get_pos()
        sb.work_cmp_const(0x8010, 9)
        sb.jump_if(CMP_NE, "right")
        sb.actor_new(10, 3, DIR_LEFT, elder, ACTOR_BASE + 18)
        sb.actor_set_gpos(elder, 10, 2, 3, DIR_LEFT)
        sb.jump("start")
        sb.label("right")
        sb.actor_new(9, 3, DIR_RIGHT, elder, ACTOR_BASE + 18)
        sb.actor_set_gpos(elder, 9, 2, 3, DIR_RIGHT)
        sb.label("start")
        sb.work_cmp_const(OPENING, REWARD)
        sb.jump_if(CMP_EQ, "reward")
        sb.narrate(0)
        sb.say(1, elder)
        sb.actor_new(10, 9, DIR_UP, boss, ACTOR_BASE + 120)
        sb.actor_set_gpos(boss, 10, 1, 9, DIR_UP)
        sb.say(2, boss)
        sb.actor_move(boss, [walk_cmd(DIR_UP, 5)])
        sb.actor_move_wait()
        for line in (3, 4, 5, 6):
            sb.say(line, elder if line in (3, 5) else boss)
        sb.confirm(7, "decline")
        sb.say(8, boss)
        challenge(sb, trainers[CYRUS + 2999])
        sb.say(11, boss)
        sb.actor_move(boss, [walk_cmd(DIR_DOWN, 5)])
        sb.actor_move_wait()
        sb.actor_delete(boss)
        sb.say(13, elder)
        sb.work_set_const(OPENING, REWARD)
        sb.label("reward")
        gift(sb, HM03, 100, failure="leave", alternate=(messages, 84, "a Water Stone"))
        sb.say(14, elder)
        sb.work_set_const(OPENING, SURF)
        sb.jump("leave")
        sb.label("decline")
        sb.say(10, boss)
        sb.jump("retreat")
        sb.label("lost")
        sb.party_heal()
        sb.label("retreat")
        sb.actor_delete(boss)
        sb.label("leave")
        sb.actor_delete(elder)
        sb.jump("done")
        sb.label("repeat")
        sb.narrate(15)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, inspect)
    for entry, _, x, _, z, *_ in events["background"]:
        if entry == 1:
            table["bgs"].append(struct.pack("<4H3i", script, 0, 0, 0, x, z, 32))
    return body, patch_gen5_dialogue_table(text, messages)
