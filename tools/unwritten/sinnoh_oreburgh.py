"""Oreburgh Gate, the Gym escort, Roark's mine visit and the Coal Badge."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.kanto import LOCAL_FLAG
from tools.unwritten.sinnoh_actors import ACTOR_BASE, BARRY
from tools.unwritten.sinnoh_scripts import dialogue, gift, trainer_result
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
    make_npc_record,
)

GATE, CITY, MINE, GYM = 258, 45, 199, 47
ROARK = 246
FANTINA = 318
MAYLENE = 317
WAKE = 316
ETERNA_GYM, GARDENIA = 67, 315
ROCK_SMASH, STEALTH_ROCK = 619, 1043


def actor(table, events, obj, script, height, flag=0, *, graphic=None):
    (source,) = [o for o in events["objects"] if o[0] == obj and o[5] != 0xFFFF]
    uid = len(table["npcs"]) + 1
    table["npcs"].append(
        make_npc_record(
            uid=uid,
            obj_id=ACTOR_BASE + (source[1] if graphic is None else graphic),
            scr_id=script,
            x=source[12],
            z=source[13],
            direction=source[6],
            y_fx=height * 4096,
            flag=flag,
        )
    )


def scene_data(archive, zone, lines, names=("[HILBERT]",)):
    bank = archive.read(f"messages/{zone['text']}.bin")
    return archive.read(f"scripts/{zone['script']}.bin"), {
        i: dialogue(message_words(bank, i), names=names) for i in lines
    }


def gate(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, range(3))
    messages[0] = messages[0].replace("Hidden\nMachine", "TM")
    messages[1] = messages[1].replace(
        "Hidden Machine, or HM for short,", "Technical Machine"
    )
    messages[100] = "[HILBERT] obtained TM94!"
    messages[101] = "There is no room in the Bag."
    uid = len(table["npcs"]) + 1

    def offer(sb, approach):
        sb.actors_pause()
        if approach:
            movement_group(
                sb, raw, entry_offset(raw, 2) + 2, {10: uid, 255: ACTOR_UID_PLAYER}
            )
        else:
            sb.face_player()
        sb.work_cmp_const(OPENING, 28)
        sb.jump_if(CMP_GE, "badge")
        sb.work_cmp_const(OPENING, 23)
        sb.jump_if(CMP_NE, "repeat")
        sb.say(0, uid)
        gift(
            sb,
            ROCK_SMASH,
            100,
            failure="done",
            alternate=(messages, 238, "a Hard Stone"),
        )
        sb.work_set_const(OPENING, 24)
        sb.label("repeat")
        sb.say(1, uid)
        sb.jump("done")
        sb.label("badge")
        sb.say(2, uid)
        sb.label("done")
        end(sb)

    body, talk, _ = append_script_entry(body, lambda sb: offer(sb, False))
    actor(table, events, 10, talk, 16)
    body, step, _ = append_script_entry(body, lambda sb: offer(sb, True))
    on_step(table, events, 3, 23, step)
    return body, patch_gen5_dialogue_table(text, messages)


MUSEUM = 59
FOSSIL, EXTRACTING = 0x5091, 0x5092
FOSSILS = {
    103: (142, "Aerodactyl"),
    101: (138, "Omanyte"),
    102: (140, "Kabuto"),
    99: (345, "Lileep"),
    100: (347, "Anorith"),
    104: (410, "Shieldon"),
    105: (408, "Cranidos"),
}


def fossil_names(archive):
    bank = archive.read("messages/392.bin")
    return {item: dialogue(message_words(bank, item)) for item in FOSSILS}


def museum(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, (1, 2, 3, 4, 5, 6, 10, 11))
    if struct.pack("<5H", 0x96, 0x40B4, 20, 0, 0x800C) not in raw or any(
        struct.pack("<4H", 0x7E, item, 1, 0x800C) not in raw for item in FOSSILS
    ):
        raise ValueError("Unexpected Oreburgh fossil exchange")
    bank = archive.read(f"messages/{zone['text']}.bin")
    messages.update(fossil_names(archive))
    messages[106] = "Cancel"
    for item, (_, name) in FOSSILS.items():
        for msg in (7, 8, 9):
            messages[3 * item + msg] = dialogue(
                message_words(bank, msg), names=("[HILBERT]",), species_name=name
            )
    uid = len(table["npcs"]) + 1

    def talk(sb):
        def bag(op, item, fail):
            sb.emit(struct.pack("<4H", op, item, 1, 0x8010))
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_EQ, fail)

        def ask(line, no):
            sb.actor_msg(line, uid)
            sb.yes_no()
            sb.actor_msg_close()
            sb.work_cmp_const(0x8020, 0)
            sb.jump_if(CMP_NE, no)

        sb.actors_pause()
        sb.say(1, uid)
        sb.work_cmp_const(EXTRACTING, 1)
        sb.jump_if(CMP_EQ, "wait")
        for item in FOSSILS:
            sb.work_cmp_const(FOSSIL, item)
            sb.jump_if(CMP_EQ, f"give{item}")
        sb.work_set_const(0x8011, 0)
        for item in FOSSILS:
            bag(0xB8, item, f"skip{item}")
            sb.work_cmp_const(0x8011, 0)
            sb.jump_if(CMP_NE, "many")
            sb.work_set_const(0x8011, item)
            sb.label(f"skip{item}")
        sb.work_cmp_const(0x8011, 0)
        sb.jump_if(CMP_EQ, "empty")
        ask(2, "no")
        sb.jump("take")
        sb.label("many")
        ask(2, "no")
        sb.say(3, uid)
        sb.list_menu_top_right(cancellable=1)
        for item in FOSSILS:
            bag(0xB8, item, f"omit{item}")
            sb.list_menu_add(item, item)
            sb.label(f"omit{item}")
        sb.list_menu_add(106, 0)
        sb.list_menu_show()
        for item in FOSSILS:
            sb.work_cmp_const(0x8020, item)
            sb.jump_if(CMP_EQ, f"take{item}")
        sb.jump("no")
        sb.label("take")
        for item in FOSSILS:
            sb.work_cmp_const(0x8011, item)
            sb.jump_if(CMP_EQ, f"take{item}")
        sb.jump("empty")
        for item, (species, _) in FOSSILS.items():
            sb.label(f"take{item}")
            bag(0xB6, item, "empty")
            sb.work_set_const(FOSSIL, item)
            sb.work_set_const(EXTRACTING, 1)
            sb.jump("accepted")
            sb.label(f"give{item}")
            sb.say(3 * item + 7, uid)
            # The new slot is the pre-gift count, even with duplicate species.
            sb.emit(struct.pack("<3H", 0x103, 0x8011, 0))
            sb.work_cmp_const(0x8011, 6)
            sb.jump_if(CMP_GE, "full")
            sb.pokemon_party_add(species, 20)
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_NE, "full")
            sb.work_set_const(FOSSIL, 0)
            sb.narrate(3 * item + 8)
            ask(3 * item + 9, "done")
            sb.emit(struct.pack("<4H", 0x105, 0x8010, 0x8011, 1))
            sb.jump("done")
        for label, line in (
            ("empty", 11),
            ("accepted", 4),
            ("wait", 6),
            ("full", 10),
            ("no", 5),
        ):
            sb.label(label)
            sb.say(line, uid)
            sb.jump("done")
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, talk)
    actor(table, events, 3, entry, 0)
    table["bgs"].append(struct.pack("<4H3i", entry, 0, 0, 0, 6, 4, 0))
    return body, patch_gen5_dialogue_table(text, messages)


def city(archive, zone, events, body, text, table):
    raw, messages = scene_data(
        archive, zone, (0, 1, 3, 4, 5, 6, 7, 8, 9, 10), ("Barry", "[HILBERT]")
    )
    collision = message_words(archive.read(f"messages/{zone['text']}.bin"), 2)
    messages[2] = dialogue(collision[4:10] + collision[14:])
    start = entry_offset(raw, 2)
    guide = len(table["npcs"]) + 1
    barry = guide + 1

    def escort(sb):
        sb.actors_pause()
        sb.player_get_pos()
        for lane in range(4):
            sb.work_cmp_const(0x8011, 748 + lane)
            sb.jump_if(CMP_NE, f"skip{lane}")
            for offset in (55, 228):
                movement_group(
                    sb,
                    raw,
                    start + offset + lane * 26,
                    {4: guide, 255: ACTOR_UID_PLAYER},
                )
                if offset == 55:
                    sb.say(6, guide)
            sb.jump("gym")
            sb.label(f"skip{lane}")
        sb.label("gym")
        sb.say(7, guide)
        sb.work_set_const(OPENING, 25)
        end(sb)

    def depart(sb):
        offset = entry_offset(raw, 3)
        other = barry + 1
        actors = {3: other, 255: ACTOR_UID_PLAYER}
        sb.actors_pause()
        sb.player_get_pos()
        for lane in range(4):
            sb.work_cmp_const(0x8011, 748 + lane)
            sb.jump_if(CMP_NE, f"skip{lane}")
            sb.actor_new(271, 748 + lane, DIR_LEFT, other, BARRY)
            movement_group(sb, raw, offset + 101 + lane * 68, actors)
            sb.jump("bump")
            sb.label(f"skip{lane}")
        sb.label("bump")
        sb.narrate(2)
        sb.say(3, other)
        movement_group(sb, raw, offset + 367, actors)
        sb.say(4, other)
        movement_group(sb, raw, offset + 380, actors)
        sb.say(5, other)
        sb.player_get_pos()
        for lane in range(4):
            sb.work_cmp_const(0x8011, 748 + lane)
            sb.jump_if(CMP_NE, f"leave{lane}")
            movement_group(sb, raw, offset + 456 + lane * 36, actors)
            sb.jump("gone")
            sb.label(f"leave{lane}")
        sb.label("gone")
        sb.actor_delete(other)
        sb.work_set_const(OPENING, 30)
        end(sb)

    def direct(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, 28)
        sb.jump_if(CMP_GE, "badge")
        sb.work_cmp_const(OPENING, 27)
        sb.jump_if(CMP_GE, "ready")
        sb.say(8, guide)
        sb.jump("done")
        sb.label("ready")
        sb.say(9, guide)
        sb.jump("done")
        sb.label("badge")
        sb.say(10, guide)
        sb.label("done")
        end(sb)

    def rival(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, 26)
        sb.jump_if(CMP_EQ, "repeat")
        sb.say(0, barry)
        sb.work_set_const(OPENING, 26)
        sb.jump("done")
        sb.label("repeat")
        sb.say(1, barry)
        sb.label("done")
        end(sb)

    body = show_during(
        body, table, 24, 27, on_enter=lambda sb: sb.work_set_const(EXTRACTING, 0)
    )
    body, script, _ = append_script_entry(body, direct)
    actor(table, events, 4, script, 32)
    body, script, _ = append_script_entry(body, rival)
    actor(table, events, 3, script, 32, LOCAL_FLAG)
    body, script, _ = append_script_entry(body, escort)
    on_step(table, events, 3, 24, script, y=32)
    body, script, _ = append_script_entry(body, depart)
    on_step(table, events, 4, 29, script, y=64)
    return body, patch_gen5_dialogue_table(text, messages)


def mine(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, (0, 1))
    uid = len(table["npcs"]) + 1
    start = entry_offset(raw, 0)

    def demo(sb):
        sb.actors_pause()
        movement_group(sb, raw, start + 30, {0: uid})
        sb.say(0, uid)
        sb.actor_delete(uid + 1)
        sb.sleep(10)
        sb.face_player()
        sb.say(1, uid)
        movement_group(sb, raw, start + 123, {0: uid})
        sb.actor_delete(uid)
        sb.work_set_const(OPENING, 27)
        end(sb)

    body = show_during(body, table, 24, 27)
    body, script, _ = append_script_entry(body, demo)
    actor(table, events, 0, script, 16, LOCAL_FLAG)
    actor(table, events, 1, 0, 16, LOCAL_FLAG)
    return body, patch_gen5_dialogue_table(text, messages)


def gym(archive, zone, events, body, text, table, *, trainers):
    return gym_battle(
        archive,
        zone,
        events,
        body,
        text,
        table,
        trainers,
        leader_id=ROARK,
        members=(244, 245),
        stage=27,
        leader_obj=0,
        height=32,
        advice_line=6,
        reward_line=10,
        item=STEALTH_ROCK,
        names=("TM115",),
    )


def eterna_gym(archive, zone, events, body, text, table, *, trainers):
    return gym_battle(
        archive,
        zone,
        events,
        body,
        text,
        table,
        trainers,
        leader_id=GARDENIA,
        members=(259, 260, 324),
        stage=41,
        leader_obj=1,
        height=24,
        advice_line=13,
        reward_line=4,
        item=413,
        names=("TM86", "Grass Knot"),
    )


def gym_plaques(
    archive, zone, events, body, text, table, floor, stage, line, *, rival_stage
):
    # The first seven Gyms already list Barry. Sunyshore adds him only
    # after his challenge at the League entrance (Platinum variable 0x40EF).
    before, after = line, line + 1
    _, messages = scene_data(archive, zone, (before,), names=("Barry", "Barry"))
    _, won = scene_data(
        archive,
        zone,
        (after, after + 1) if rival_stage else (after,),
        names=("[HILBERT]", "Barry"),
    )
    messages.update(won)

    def read(sb):
        sb.se_play()
        sb.actors_pause()
        sb.work_cmp_const(OPENING, stage)
        sb.jump_if(CMP_LT, "before")
        if rival_stage:
            sb.work_cmp_const(OPENING, rival_stage)
            sb.jump_if(CMP_LT, "won")
            sb.narrate(after + 1)
            sb.jump("done")
            sb.label("won")
        sb.narrate(after)
        sb.jump("done")
        sb.label("before")
        sb.narrate(before)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, read)
    left, right = events["background"][:2]
    if left[0] != right[0] or left[4] != right[4]:
        raise ValueError("Unexpected Gym plaque pair")
    for _, _, x, _, z, _, _, _, direction, _ in (left, right):
        y = floor(x, z + 1)
        if y is None:
            # Reforged moved Eterna's approach to the sides of its statues.
            direction = 4
            y = floor(x + (1 if x == left[2] else -1), z)
        table["bgs"].append(
            struct.pack("<4H3i", script, 0, direction, 0, x, z, round(y))
        )
    return body, patch_gen5_dialogue_table(text, messages)


def gym_battle(
    archive,
    zone,
    events,
    body,
    text,
    table,
    trainers,
    *,
    leader_id,
    members,
    stage,
    leader_obj,
    height,
    advice_line,
    reward_line,
    item,
    names,
    advice_height=0,
    on_enter=None,
    on_badge=None,
):
    advice_lines = () if advice_line is None else (advice_line, advice_line + 1)
    _, messages = scene_data(
        archive, zone, (0, 1, 2, 3, 5, *advice_lines), names=("[HILBERT]", "Barry")
    )
    words = message_words(archive.read(f"messages/{zone['text']}.bin"), reward_line)
    slots = [i for i, word in enumerate(words) if word == 0xFFFE]
    placeholders = [
        [0xFFFE, code, 2, idx, 0]
        for idx, code in enumerate((0x108, 0x106)[: len(names)])
    ]
    if [words[i : i + 5] for i in slots] != placeholders:
        raise ValueError("Unexpected Gym TM placeholders")
    for offset in slots:
        words[offset + 1] = 0x103
    messages[reward_line] = dialogue(words, names=names)
    messages[100] = f"[HILBERT] obtained {names[0]}!"
    messages[101] = "There is no room in the Bag."
    uid = len(table["npcs"]) + 1

    def leader(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, stage + 2)
        sb.jump_if(CMP_GE, "repeat")
        sb.work_cmp_const(OPENING, stage + 1)
        sb.jump_if(CMP_EQ, "reward")
        sb.say(0, uid)
        sb.trainer_battle(trainers[leader_id + 2999])
        trainer_result(sb)
        sb.say(1, uid)
        sb.narrate(2)
        for tid in (*members, leader_id):
            sb.emit(struct.pack("<2H", 0x95, trainers[tid + 2999]))
        sb.work_set_const(OPENING, stage + 1)
        if on_badge:
            on_badge(sb)
        sb.say(3, uid)
        sb.label("reward")
        gift(sb, item, 100, failure="done", alternate=(messages, 51, "a PP Up"))
        sb.work_set_const(OPENING, stage + 2)
        sb.say(reward_line, uid)
        sb.jump("done")
        sb.label("lost")
        sb.call_trainer_lose()
        sb.label("repeat")
        sb.say(5, uid)
        sb.label("done")
        end(sb)

    def advice(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, stage + 1)
        sb.jump_if(CMP_GE, "won")
        sb.say(advice_line, uid + 1)
        sb.jump("done")
        sb.label("won")
        sb.say(advice_line + 1, uid + 1)
        sb.label("done")
        end(sb)

    body = show_during(body, table, stage, on_enter=on_enter)
    body, script, _ = append_script_entry(body, leader)
    actor(table, events, leader_obj, script, height, LOCAL_FLAG)
    if advice_line is not None:
        body, script, _ = append_script_entry(body, advice)
        actor(table, events, 1 - leader_obj, script, advice_height)
    return body, patch_gen5_dialogue_table(text, messages)


def field_obstacles(events, floor, table, body, text, *, trees):
    gfx, entry, stage, move, name = (
        (86, 10000, 42, 15, "Cut") if trees else (85, 10001, 28, 249, "Rock Smash")
    )
    objects = [o for o in events["objects"] if o[1] == gfx and o[5] == entry]
    if not objects:
        return body, text
    first = struct.unpack_from("<H", text, 2)[0]

    def clear(sb, uid):
        sb.actors_pause()
        sb.work_cmp_const(OPENING, stage)
        sb.jump_if(CMP_LT, "blocked")
        sb.emit(struct.pack("<3H", 0x116, 0x8010, move))
        sb.work_cmp_const(0x8010, 6)
        sb.jump_if(CMP_EQ, "blocked")
        sb.confirm(first + 1, "done")
        sb.actor_delete(uid)
        sb.jump("done")
        sb.label("blocked")
        sb.narrate(first)
        sb.label("done")
        end(sb)

    for obj in objects:
        uid = len(table["npcs"]) + 1
        body, script, _ = append_script_entry(body, lambda sb: clear(sb, uid))
        actor(table, events, obj[0], script, round(floor(*obj[12:14])))
    return body, patch_gen5_dialogue_table(
        text,
        {
            first: "This tree looks like it can be cut down."
            if trees
            else "A Pokémon may be able to break\nthis rock with Rock Smash.",
            first + 1: f"Would you like to use {name}?",
        },
    )


def strength_rocks(events, floor, table, body, text, badge):
    rocks = [obj for obj in events["objects"] if (obj[1], obj[5]) == (84, 10002)]
    if not rocks:
        return body, text
    first = struct.unpack_from("<H", text, 2)[0]

    def use(sb):
        sb.actors_pause()
        sb.work_cmp_const(OPENING, badge)
        sb.jump_if(CMP_LT, "blocked")
        sb.emit(struct.pack("<4H", 0xB8, 423, 1, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "blocked")
        sb.confirm(first + 1, "done")
        sb.flag_set(0x964)  # EVENT_FLAG_STRENGTH_ACTIVE drives the native push event.
        sb.narrate(first + 2)
        sb.jump("done")
        sb.label("blocked")
        sb.narrate(first)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, use)
    for obj in rocks:
        actor(table, events, obj[0], script, round(floor(*obj[12:14])))
    return body, patch_gen5_dialogue_table(
        text,
        {
            first: "A Pokémon could move this boulder\nwith Strength.",
            first + 1: "Would you like to use Strength?",
            first + 2: "You can now push boulders!",
        },
    )
