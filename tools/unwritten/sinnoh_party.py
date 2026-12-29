"""Reforged party services backed by Unwritten's native field menus."""

import struct

from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.story_scripts import CMP_EQ, CMP_NE, CMP_LT

DELETER, RATER, REMINDER = 46, 84, 133
# Source script bank, actor graphic and message bank.
SERVICES = {DELETER: (164, 62), RATER: (17, 97), REMINDER: (19, 140)}
HEART_SCALE = 93


def identify(zone, entry, gfx):
    key = zone["script"]
    return key if entry == 1 and SERVICES.get(key) == (gfx, zone["text"]) else None


def messages(key, bank):
    from tools.unwritten.sinnoh_scripts import dialogue

    result = {}
    for line in range(7 if key == REMINDER else 9):
        words = message_words(bank, line)
        for i, word in enumerate(words):
            if word == 0xFFFE:
                kind = 0x106 if key == DELETER else 0x101
                if words[i + 1 : i + 5] != [kind, 2, 0, 0]:
                    raise ValueError("Unexpected party service dialogue token")
                words[i + 1] = 0x103
        result[line] = dialogue(words, names=("\uf000\u0100\u0001\u0000",))
    if key == REMINDER:
        result[16] = "[HILBERT] handed over\na Heart Scale in exchange."
    return result


def serve(sb, key):
    result, member, slot, move = range(0x8010, 0x8014)

    def say(line):
        sb.parent_actor_msg(line)
        sb.last_key_wait()
        sb.actor_msg_close()

    def ask(line, no):
        sb.parent_actor_msg(line)
        sb.yes_no(result)
        sb.actor_msg_close()
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_NE, no)

    def check(command, fail):
        sb.emit(struct.pack("<3H", command, result, member))
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_EQ, fail)

    sb.actors_pause()
    sb.se_play()
    sb.face_player()
    if key in (REMINDER, DELETER):
        from tools.unwritten.sinnoh_items import GIFT_WORK, MET_DELETER, MET_REMINDER

        # ScriptReadAny treats a literal 0x4000 as a work ID.
        mask = 0x8014
        sb.work_set_const(mask, MET_REMINDER if key == REMINDER else MET_DELETER)
        sb.emit(struct.pack("<6H", 0x29, result, GIFT_WORK, 0x12, result, mask))
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_NE, "known")
        sb.emit(struct.pack("<3H", 0x13, GIFT_WORK, mask))
        say(0)
        sb.label("known")
    if key == REMINDER:
        sb.emit(struct.pack("<4H", 0xB8, HEART_SCALE, 1, result))
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_EQ, "cancel")
        say(1)
    elif key == DELETER:
        ask(1, "cancel")
    else:
        ask(0, "cancel")
    sb.label("party")
    say({REMINDER: 3, DELETER: 2, RATER: 1}[key])
    sb.emit(struct.pack("<5H", 0x107, 0, result, member, 0))
    sb.work_cmp_const(result, 0)
    sb.jump_if(CMP_EQ, "cancel")
    sb.emit(struct.pack("<3H", 0x102, result, member))
    sb.work_cmp_const(result, 0)
    sb.jump_if(CMP_NE, "egg")

    if key == REMINDER:
        check(0x1D5, "unavailable")
        say(4)
        # The move screen returns zero only when a move was learned.
        sb.emit(struct.pack("<3H", 0x1D6, result, member))
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_NE, "cancel")
        sb.emit(struct.pack("<4H", 0xB6, HEART_SCALE, 1, result))
        say(16)
    elif key == DELETER:
        sb.emit(struct.pack("<3H", 0x108, result, member))
        sb.work_cmp_const(result, 2)
        sb.jump_if(CMP_LT, "unavailable")
        say(6)
        sb.emit(struct.pack("<5H", 0x109, result, slot, member, 0))
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_EQ, "party")
        sb.emit(struct.pack("<4H", 0x10A, move, member, slot))
        sb.emit(struct.pack("<HBH", 0x51, 0, move))
        ask(7, "party")
        sb.emit(struct.pack("<4H", 0x10B, member, slot, 0))
        sb.emit(struct.pack("<HBH", 0x51, 0, move))
        say(8)
    else:
        sb.emit(struct.pack("<HBH", 0x54, 0, member))
        check(0x113, "unavailable")
        ask(2, "cancel")
        say(3)
        sb.emit(struct.pack("<4H", 0x105, result, member, 1))
        sb.emit(struct.pack("<HBH", 0x54, 0, member))
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_EQ, "unchanged")
        say(4)
        sb.jump("done")
        sb.label("unchanged")
        say(6)
    sb.jump("done")
    sb.label("egg")
    say({REMINDER: 6, DELETER: 5, RATER: 8}[key])
    sb.jump("party" if key == DELETER else "done")
    sb.label("unavailable")
    say({REMINDER: 5, DELETER: 4, RATER: 7}[key])
    sb.jump("party" if key == DELETER else "done")
    sb.label("cancel")
    say({REMINDER: 2, DELETER: 3, RATER: 5}[key])
    sb.label("done")
    sb.finish_all()
    sb.actors_unpause()
    sb.halt()


# Native shard menus use one currency per tutor. Keep the local specialists
# in the order described by the girl in the Route 212 cottage.
SHARD_TUTORS = {372: (1, 2284), 456: (0, 2283), 171: (1, 2285)}
FREE_TUTORS = {364: 0, 502: 1}


def tutors(archive, zone, events, body, text, table, *, room):
    from tools.unwritten.base_lib import patch_gen5_dialogue_table
    from tools.unwritten.sinnoh_oreburgh import actor, scene_data
    from tools.unwritten.sinnoh_verity import end
    from tools.unwritten.story_johto_siege import append_script_entry

    def notice(x, z, facing, line):
        nonlocal body

        def read(sb):
            sb.se_play()
            sb.actors_pause()
            sb.narrate(line)
            end(sb)

        body, entry, _ = append_script_entry(body, read)
        table["bgs"].append(struct.pack("<4H3i", entry, 0, facing, 0, x, z, 0))

    if room in SHARD_TUTORS:
        obj, entry = SHARD_TUTORS[room]
        actor(table, events, obj, entry, 0)
        color, first, second = {
            372: ("Blue", "Last Resort", "Iron Defense"),
            456: ("Red", "Covet", "Bug Bite"),
            171: ("Yellow", "Bind", "Snore"),
        }[room]
        lines = {
            30: f"{color} Shard lessons[PAGE]{first}   2 Shards\n{second}   2 Shards[PAGE]Ask the Move Tutor for the full list."
        }
        notice(4, 2, 0, 30)
        if room in (372, 456):
            line = 19 if room == 372 else 18
            _, side = scene_data(archive, zone, (line,))
            lines.update(side)
            notice(1, 4, 2, line)
        return body, patch_gen5_dialogue_table(text, lines)

    tutor = FREE_TUTORS[room]
    _, lines = scene_data(archive, zone, (0, 3, 4, 5, 6, 7, 8 if tutor else 2))
    cancel, unavailable, incompatible, egg, friendship = (
        (3, 2, 5, 6, 7) if tutor else (2, 3, 6, 7, 5)
    )
    if tutor:
        lines[2] = "None of your Pokémon can learn\nthese moves. Read the poster! Keh!"
    else:
        lines[8] = "That Pokémon already knows\nthat move!"
    result, member = 0x8010, 0x8011

    def teach(sb):
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        sb.parent_actor_msg(0)
        sb.yes_no(result)
        sb.actor_msg_close()
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_NE, "cancel")
        sb.emit(struct.pack("<3H", 0x1D1, tutor, result))
        sb.work_cmp_const(result, 2)
        sb.jump_if(CMP_EQ, "friendship")
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_NE, "unavailable")
        sb.say(4, uid)
        sb.emit(struct.pack("<4H", 0x1D4, tutor, result, member))
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_EQ, "cancel")
        sb.emit(struct.pack("<3H", 0x102, result, member))
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_NE, "egg")
        sb.emit(struct.pack("<4H", 0x1D2, tutor, member, result))
        for status, label in enumerate(("incompatible", "friendship", "known"), 1):
            sb.work_cmp_const(result, status)
            sb.jump_if(CMP_EQ, label)
        # The native move-learning script takes the party index and move in
        # 0x8000/1 and handles replacement, confirmation and cancellation.
        sb.emit(struct.pack("<4H", 0x1D3, tutor, member, 0x8001))
        sb.emit(struct.pack("<5H", 0x29, 0x8000, member, 0x1C, 2288))
        sb.jump("done")
        for label, line in (
            ("cancel", cancel),
            ("unavailable", unavailable),
            ("egg", egg),
            ("incompatible", incompatible),
            ("friendship", friendship),
            ("known", 8),
        ):
            sb.label(label)
            sb.say(line, uid)
            sb.jump("done")
        sb.label("done")
        end(sb)

    uid = len(table["npcs"]) + 1
    body, entry, _ = append_script_entry(body, teach)
    actor(table, events, 0, entry, 0)
    if tutor:
        lines[9] = (
            "Fully evolved first partners can learn[PAGE]Frenzy Plant, Blast Burn, or\nHydro Cannon with a strong bond."
        )

        notice(4, 2, 0, 9)
    return body, patch_gen5_dialogue_table(text, lines)
