"""The assistant's introduction, Rowan's lab and the Sandgem tour."""

import struct

from tools.story.cinematic_director import walk_cmd

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.kanto import build_init, LOCAL_FLAG
from tools.unwritten.sinnoh_oreburgh import actor
from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_CHAMPION_STAGE
from tools.unwritten.sinnoh_actors import ACTOR_BASE, BARRY, DAWN, ROWAN
from tools.unwritten.sinnoh_route201 import PARTNER
from tools.unwritten.sinnoh_scripts import dialogue, gift
from tools.unwritten.sinnoh_trainers import CHOICES
from tools.unwritten.sinnoh_twinleaf import OPENING, movement_group, show_during
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    UNWRITTEN_WORK_STORY_ACTION as ACTION,
    CMP_NE,
    CMP_EQ,
    CMP_LT,
    DIR_DOWN,
    DIR_RIGHT,
    DIR_LEFT,
    DIR_UP,
)

SANDGEM = 418
LAB = 422
OAK_VISITED = 0x459C


def assistant(sb, uid, x, z, direction):
    sb.actor_new(x, z, direction, uid, DAWN)


def sandgem(archive, zone, events, body, text, table, *, zone_base):
    raw = archive.read(f"scripts/{zone['script']}.bin")
    bank = archive.read(f"messages/{zone['text']}.bin")
    messages = {}
    for i in [0, 1, 4, 5, 6, *range(8, 12), *range(13, 17), 30]:
        words = message_words(bank, i)
        if i in (4, 8):
            words = words[4:-6] + [0xFFFF]
        names = ("Barry", "[HILBERT]") if i in (5, 13) else ("[HILBERT]",)
        messages[i] = dialogue(words, names=names)
    messages[100] = "[HILBERT] obtained TM27!"
    messages[101] = "There is no room in the Bag."
    aide = len(table["npcs"]) + 1
    other = aide + 1
    actors = {255: ACTOR_UID_PLAYER, 4: aide, 3: other, 14: other}

    def approach(sb):
        start = entry_offset(raw, 1)
        sb.actors_pause()
        assistant(sb, aide, 168, 845, DIR_LEFT)
        movement_group(sb, raw, start + 2, actors)
        sb.player_get_pos()
        for lane, offset in enumerate((98, 122, 138, 154, 178, 202), 843):
            sb.work_cmp_const(0x8011, lane)
            sb.jump_if(CMP_NE, f"lane{lane}")
            movement_group(sb, raw, start + offset, actors)
            sb.say(0, aide)
            movement_group(sb, raw, start + 366 + 24 * (lane - 843), actors)
            sb.jump("lab")
            sb.label(f"lane{lane}")
        sb.actor_delete(aide)
        end(sb)
        sb.label("lab")
        sb.say(1, aide)
        sb.actor_new(168, 842, DIR_DOWN, other, BARRY)
        for offset in (585, 595):
            movement_group(sb, raw, start + offset, actors)
        sb.narrate(4)
        movement_group(sb, raw, start + 612, actors)
        sb.say(5, other)
        movement_group(sb, raw, start + 637, actors)
        sb.actor_delete(other)
        sb.say(6, aide)
        sb.actor_delete(aide)
        sb.work_set_const(OPENING, 14)
        sb.map_change_warp(zone_base + LAB, 7, 15, DIR_UP)
        end(sb)

    def tour(sb):
        start = entry_offset(raw, 2)
        sb.actors_pause()
        assistant(sb, aide, 167, 845, DIR_UP)
        sb.actor_new(168, 842, DIR_DOWN, other, ROWAN)
        movement_group(sb, raw, start + 27, actors)
        sb.say(8, other)
        movement_group(sb, raw, start + 45, actors)
        sb.say(9, other)
        gift(sb, 354, 100, alternate=(messages, 51, "a PP Up"))
        sb.say(30, other)
        sb.actor_delete(other)
        sb.say(11, aide)
        movement_group(sb, raw, start + 174, actors)
        sb.say(13, aide)
        for offset, msg in [(260, 14), (342, 15)]:
            movement_group(sb, raw, start + offset, actors)
            sb.say(msg, aide)
        for offset in (418, 436):
            movement_group(sb, raw, start + offset, actors)
        sb.say(16, aide)
        movement_group(sb, raw, start + 504, actors)
        sb.actor_delete(aide)
        sb.work_set_const(OPENING, 16)
        end(sb)

    body, meet, _ = append_script_entry(body, approach)
    body, guide, _ = append_script_entry(body, tour)
    on_step(table, events, 2, 13, meet)
    table["trailer"] = build_init([], [(OPENING, 15, guide)])
    return body, patch_gen5_dialogue_table(text, messages)


def lab(archive, zone, events, body, text, table, *, return_stage):
    raw = archive.read(f"scripts/{zone['script']}.bin")
    bank = archive.read(f"messages/{zone['text']}.bin")
    start = entry_offset(raw, 1)
    messages = {
        100: "[HILBERT] obtained an Exp. Share!",
        101: "There is no room in the Bag.",
    }
    for i in [*range(8), *range(9, 16), 17, 18, 19, 61, 62]:
        words = message_words(bank, i)
        if i == 13:
            words = words[:19] + words[23:30] + words[34:]
        if i in (3, 6, 19):
            for index, (_, name) in enumerate(CHOICES):
                names = ("[HILBERT]", CHOICES[index - 1][1]) if i == 19 else (name,)
                formatted = words.copy()
                for pos, c in enumerate(words):
                    if c == 0xFFFE and words[pos + 1] == 0x100:
                        formatted[pos + 1] = 0x103
                messages[110 + 3 * index + (3, 6, 19).index(i)] = dialogue(
                    formatted, names=names
                )
        else:
            messages[i] = dialogue(words, names=("[HILBERT]",))
    rowan = len(table["npcs"]) + 1
    aide = rowan + 1
    actors = {0: rowan, 3: aide, 255: ACTOR_UID_PLAYER}

    def explain(sb):
        def move(offset):
            movement_group(sb, raw, start + offset, actors)

        def by_partner(slot, speaker):
            for i, (species, _) in enumerate(CHOICES):
                if i < 2:
                    sb.work_cmp_const(PARTNER, species)
                    sb.jump_if(CMP_NE, f"next{slot}_{i}")
                sb.say(110 + 3 * i + slot, speaker)
                sb.jump(f"said_partner{slot}")
                sb.label(f"next{slot}_{i}")
            sb.label(f"said_partner{slot}")

        def ask(number, no):
            sb.actor_msg(number, rowan)
            sb.yes_no()
            sb.actor_msg_close()
            sb.work_cmp_const(0x8020, 0)
            sb.jump_if(CMP_NE, no)

        sb.actors_pause()
        assistant(sb, aide, 7, 14, DIR_UP)
        move(4)
        sb.say(0, rowan)
        sb.say(1, rowan)
        by_partner(0, rowan)
        # The debug party can still contain an older starter. Only open
        # the naming screen when there is one unambiguous candidate.
        sb.emit(struct.pack("<3H", 0x114, PARTNER, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "continue")
        ask(4, "continue")
        sb.emit(struct.pack("<4H", 0x118, PARTNER, 0x8010, 0x8011))
        sb.label("name")
        sb.emit(struct.pack("<4H", 0x105, 0x8010, 0x8011, 1))
        ask(5, "name")
        sb.label("continue")
        by_partner(1, rowan)
        move(287)
        move(297)
        sb.say(7, aide)
        move(396)
        sb.say(9, rowan)
        ask(10, "repeat")
        sb.jump("accept")
        sb.label("repeat")
        ask(11, "repeat")
        sb.label("accept")
        sb.say(12, rowan)
        sb.emit(struct.pack("<H", 0x1C8))
        sb.narrate(13)
        sb.say(14, rowan)
        move(519)
        sb.say(15, aide)
        sb.say(61, rowan)
        gift(sb, 216, 100, alternate=(messages, 231, "a Lucky Egg"))
        sb.say(62, rowan)
        sb.say(17, rowan)
        move(622)
        by_partner(2, aide)
        move(703)
        sb.actor_delete(aide)
        sb.work_set_const(OPENING, 15)
        end(sb)

    body, scene, _ = append_script_entry(body, explain)
    for line in (51, 52, 55):
        messages[line] = dialogue(
            message_words(bank, line), names=("[HILBERT]", "[HILBERT]")
        )
    words = message_words(bank, 54)
    words[words.index(0xFFFE) + 1] = 0x103
    messages[54] = dialogue(words, names=("", "many Pokémon")).replace(
        "Hm! A total of many Pokémon!", "Hm! You’ve seen so many Pokémon!"
    )

    def welcome(sb):
        sb.actors_pause()
        assistant(sb, aide, 8, 6, DIR_LEFT)
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_UP, 9)])
        sb.actor_move_wait()
        sb.say(51, rowan)
        sb.say(52, aide)
        sb.say(54, rowan)
        sb.work_set_const(OPENING, return_stage + 1)
        end(sb)

    for line in [27, 30, *range(31, 46)]:
        messages[line] = dialogue(message_words(bank, line), names=("[HILBERT]",))

    messages.update(
        {
            31: "Rowan: Ah, [HILBERT]!\nOur new Champion![PAGE]The records of your journey will\nhelp my research immensely.",
            34: "Professor Oak, let me introduce you\nto my young assistant.[PAGE]This Trainer has just conquered\nthe Sinnoh League!",
            39: (
                "Oak: I’m on my way to Pal Park,\nat the end of Route 221."
                "[PAGE]Pokémon from all over the world\nseem to like it there."
                "[PAGE]The Catching Show is closed, but\nI have a meeting with the staff."
            ),
            43: "Rowan: Now, [HILBERT]...[PAGE]I have a gift for you to celebrate\nyour victory at the League.",
            44: "Rowan: With the National Pokédex,\nyou can explore even further.[PAGE]A ship in Snowpoint City will take\nyou to the Battle Zone.",
            102: "[HILBERT] received the DexNav!",
        }
    )

    def consult(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, return_stage + 1)
        sb.jump_if(CMP_EQ, "regards")
        sb.work_cmp_const(OPENING, UNWRITTEN_SINNOH_CHAMPION_STAGE)
        sb.jump_if(CMP_LT, "progress")
        sb.jump_if(CMP_NE, "check_gift")
        sb.flag_get(OAK_VISITED)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "unlock")
        sb.say(31, rowan)
        sb.actor_new(7, 14, DIR_UP, aide, ACTOR_BASE + 166)
        sb.actor_move(aide, [walk_cmd(DIR_UP, 7)])
        sb.actor_move_wait()
        for line in (32, 33, 34, 35):
            sb.say(line, aide if line in (32, 35) else rowan)
        sb.emit(struct.pack("<H", 0x1C6))
        sb.narrate(36)
        sb.say(37, aide)
        sb.say(38, rowan)
        sb.say(39, aide)
        sb.say(40, aide)
        sb.actor_move(aide, [walk_cmd(DIR_DOWN, 7)])
        sb.actor_move_wait()
        sb.actor_delete(aide)
        sb.say(42, rowan)
        # Legacy saves can have Oak's visit recorded while still waiting for the gift.
        sb.label("unlock")
        sb.work_set_const(OPENING, UNWRITTEN_SINNOH_CHAMPION_STAGE + 1)
        sb.flag_reset(OAK_VISITED)
        sb.label("check_gift")
        sb.flag_get(OAK_VISITED)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "complete")
        sb.say(43, rowan)
        gift(sb, 431, 102, failure="full", alternate=(messages, 232, "a Scope Lens"))
        sb.flag_set(OAK_VISITED)
        sb.say(44, rowan)
        sb.label("complete")
        sb.say(45, rowan)
        sb.label("full")
        end(sb)

        sb.label("regards")
        sb.say(55, rowan)
        end(sb)
        sb.label("progress")
        sb.say(27, rowan)
        sb.say(30, rowan)
        end(sb)

    body, talk, _ = append_script_entry(body, consult)
    actor(table, events, 0, talk, 0, LOCAL_FLAG)
    body, welcome_scene, _ = append_script_entry(body, welcome)
    body = show_during(
        body,
        table,
        14,
        scenes=[(OPENING, 14, scene), (OPENING, return_stage, welcome_scene)],
    )
    return body, patch_gen5_dialogue_table(text, messages)


DAWN_HOUSE = 423
OUTBREAK_NEWS = 0x50B7  # 0 news, 1..8 Habitat List, 9..14 prizes, 15 daily Berry.


def dawn_house(archive, zone, events, body, text, table, *, data):
    bank = archive.read(f"messages/{zone['text']}.bin")
    messages = {
        i: dialogue(message_words(bank, i), names=("[HILBERT]",)) for i in (0, 1, 2, 4)
    }
    reports = {}
    for index, location in enumerate(data["outbreaks"], 1):
        area = data["zones"][location]
        species = struct.unpack_from(
            "<I", archive.read(f"wild/source/{area['wild']}.bin"), 100
        )[0]
        reports[index] = species
        messages[6 + index] = dialogue(
            message_words(bank, 5),
            names=("[HILBERT]",),
            place_name=data["names"][area["label"]],
            species_name="\uf000\u0100\u0001\u0000",
        )

    sister = len(table["npcs"]) + 1

    def news(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_set_const(ACTION, 0x155)
        sb.work_cmp_const(ACTION, 0)
        sb.jump_if(CMP_EQ, "early")
        sb.emit(struct.pack("<6H", 0x29, 0x8010, OUTBREAK_NEWS, 0x12, 0x8010, 1))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "report")
        sb.say(4, sister)
        sb.emit(struct.pack("<3H", 0x13, OUTBREAK_NEWS, 1))
        sb.label("report")
        for index, species in reports.items():
            sb.work_cmp_const(ACTION, index)
            sb.jump_if(CMP_NE, f"next{index}")
            sb.emit(struct.pack("<HBH", 0x57, 0, species))
            sb.say(6 + index, sister)
            sb.jump("done")
            sb.label(f"next{index}")
        sb.label("early")
        sb.say(2, sister)
        sb.label("done")
        end(sb)

    body, talk, _ = append_script_entry(body, news)
    actor(table, events, 1, talk, 0)
    grandpa = sister + 1

    def family(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, UNWRITTEN_SINNOH_CHAMPION_STAGE + 1)
        sb.jump_if(CMP_LT, "before")
        sb.say(1, grandpa)
        sb.jump("done")
        sb.label("before")
        sb.say(0, grandpa)
        sb.label("done")
        end(sb)

    body, talk, _ = append_script_entry(body, family)
    actor(table, events, 0, talk, 0)
    return body, patch_gen5_dialogue_table(text, messages)


ROUTE_202 = 343


def catching_lesson(archive, zone, events, body, text, table):
    bank = archive.read(f"messages/{zone['text']}.bin")
    messages = {
        i: dialogue(message_words(bank, i), names=("[HILBERT]", "[HILBERT]"))
        for i in range(5)
    }
    messages[100] = "[HILBERT] received five Poké Balls!"
    messages[101] = "There is no room for five Poké Balls."
    aide = len(table["npcs"]) + 1

    def lesson(sb):
        sb.actors_pause()
        assistant(sb, aide, 174, 827, DIR_RIGHT)
        sb.actor_move(aide, [(DIR_RIGHT, 1), (75, 1), (65, 1)])
        sb.actor_move(ACTOR_UID_PLAYER, [(65, 1), (DIR_LEFT, 1)])
        sb.actor_move_wait()
        sb.player_get_pos()
        for z in range(825, 830):
            sb.work_cmp_const(0x8011, z)
            sb.jump_if(CMP_NE, f"skip{z}")
            steps = [walk_cmd(DIR_RIGHT, 4)]
            if z != 827:
                steps.append(walk_cmd(DIR_UP if z < 827 else DIR_DOWN, abs(z - 827)))
            steps.append(walk_cmd(DIR_RIGHT, 1))
            sb.actor_move(aide, steps)
            sb.actor_move_wait()
            sb.jump("meet")
            sb.label(f"skip{z}")
        sb.label("meet")
        sb.work_cmp_const(OPENING, 17)
        sb.jump_if(CMP_NE, "home")
        sb.say(2, aide)
        sb.actor_move(aide, [walk_cmd(DIR_LEFT, 2)])
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_LEFT, 2)])
        sb.actor_move_wait()
        sb.emit(struct.pack("<2H", 0x179, 0x175))
        sb.actor_move(aide, [(DIR_RIGHT, 1)])
        sb.actor_move_wait()
        sb.say(3, aide)
        sb.emit(struct.pack("<4H", 0xB5, 4, 5, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "gift")
        sb.narrate(101)
        sb.jump("done")
        sb.label("gift")
        sb.narrate(100)
        sb.say(4, aide)
        sb.actor_move(aide, [walk_cmd(DIR_LEFT, 12)])
        sb.actor_move_wait()
        sb.work_set_const(OPENING, 18)
        sb.jump("done")
        sb.label("home")
        sb.say(0, aide)
        sb.say(1, aide)
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_RIGHT, 1)])
        sb.actor_move_wait()
        sb.label("done")
        sb.actor_delete(aide)
        end(sb)

    body, entry, _ = append_script_entry(body, lesson)
    for stage in (16, 17):
        on_step(table, events, 6, stage, entry)
    return body, patch_gen5_dialogue_table(text, messages)
