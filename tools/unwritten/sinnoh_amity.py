"""Amity Square ruins and daily caretaker."""

import struct

from tools.story.cinematic_director import walk_cmd
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.kanto import build_init
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_scripts import CARRYOVER_RECEIPTS, dialogue
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    CMP_EQ,
    CMP_LT,
    DIR_UP,
    CMP_NE,
    DIR_DOWN,
    UNWRITTEN_WORK_STORY_ACTION as ACTION,
)

ZONE = 253
CLAIMED = 0x800
# Keep the nine five-Berry offers. The seven Contest accessories become
# corresponding Bag finds, since the Musical prop collection uses different IDs.
GIFTS = (176, 175, 177, 178, 179, 180, 181, 182, 183, 229, 91, 238, 93, 85, 87, 296)


def connections(raw, events):
    steps = {t[0]: t[1:3] for t in events["triggers"]}
    centers = {tuple(steps[i]) for i in range(18, 45, 3)}
    for entry in range(18, 45):
        start = entry_offset(raw, entry - 1)
        op, var, choice, jump, delta = struct.unpack_from("<4Hi", raw, start)
        if (op, var, choice, jump) != (0x28, 0x8003, entry - 17, 0x16):
            raise ValueError(f"Unexpected Amity Square entrance {entry}")
        switch = start + 12 + delta
        branch = raw.index(struct.pack("<4HB", 0x11, var, choice, 0x1D, 1), switch)
        pos = branch + 13 + struct.unpack_from("<i", raw, branch + 9)[0]
        move, player, offset = struct.unpack_from("<HHi", raw, pos)
        x, z = steps[entry]
        path = pos + 8 + offset
        for _ in range(3):
            action, count = struct.unpack_from("<HH", raw, path)
            path += 4
            if action == 0xFE:
                break
            dx, dz = {20: (0, -1), 21: (0, 1), 22: (-1, 0), 23: (1, 0)}[action]
            x += dx * count
            z += dz * count
        else:
            raise ValueError("Unterminated Amity Square movement")
        # The follower stands one tile north of the player during the fade.
        place, npc, u, y, v, direction = struct.unpack_from("<6H", raw, pos + 23)
        if (
            (move, player, place, npc, direction) != (0x5E, 255, 0x187, 5, 1)
            or (x, z) != (u, v + 2)
            or (x, z - 1) not in centers
        ):
            raise ValueError(f"Invalid Amity Square destination {entry}")
        yield entry, x, y, z


WALK = 0x50B3  # Preserve the Quick Tram stop in bits 0..1.
TALK = 8


def stroll(archive, zone, events, body, table, lines):
    bank = archive.read(f"messages/{zone['text']}.bin")
    for i in (2, 4, *range(13, 28)):
        words = message_words(bank, i)
        index = words.index(0xFFFE)
        if words[index : index + 5] != [0xFFFE, 0x101, 2, 0, 0]:
            raise ValueError("Unexpected Amity Square party name")
        words[index + 1] = 0x100
        lines[i] = dialogue(words, species_name="\uf000\u0100\u0001\u0000")
    lines[44] = (
        "Bring a cute Pokémon for a stroll!\nSinnoh starters are welcome.[PAGE]Rowlet, Scorbunny and their\nevolutions can come along, too."
    )
    lines[45] = "[HILBERT] received \uf000\u0100\u0001\u0000!"

    def companion(sb):
        sb.actors_pause()
        for slot in range(6):
            sb.work_cmp_const(WALK, (slot + 2) * 1024)
            sb.jump_if(CMP_LT, f"name{slot}")
        sb.jump("done")
        for slot in range(6):
            sb.label(f"name{slot}")
            sb.emit(struct.pack("<HBH", 0x53, 0, slot))
            sb.jump("check")
        sb.label("check")
        sb.emit(struct.pack("<6H", 0x29, 0x8010, WALK, 0x12, 0x8010, 0x3FC))
        sb.work_cmp_const(0x8010, 800)
        sb.jump_if(CMP_LT, "mood")
        sb.narrate(22)
        sb.emit(struct.pack("<3H", 0xCB, 0x8010, 5))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "berry")
        sb.emit(struct.pack("<3H", 0xCB, 0x8010, 7))
        for i, item in enumerate(GIFTS[9:]):
            sb.work_cmp_const(0x8010, i)
            sb.jump_if(CMP_NE, f"skip{i}")
            sb.work_set_const(0x8011, item)
            sb.jump("receive")
            sb.label(f"skip{i}")
        sb.label("berry")
        sb.emit(struct.pack("<3H", 0xCB, 0x8010, 100))
        for limit, item in zip(
            (20, 35, 50, 65, 72, 79, 86, 93, 100), GIFTS[:9], strict=True
        ):
            sb.work_set_const(0x8011, item)
            sb.work_cmp_const(0x8010, limit)
            sb.jump_if(CMP_LT, "receive")
        sb.label("receive")
        sb.emit(struct.pack("<4H", 0xB5, 0x8011, 1, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "full")
        sb.emit(struct.pack("<3H", 0x12, WALK, 0x1C03))
        sb.emit(struct.pack("<HBH", 0x4F, 0, 0x8011))
        sb.narrate(45)
        sb.jump("done")
        sb.label("full")
        sb.narrate(41)
        sb.jump("done")
        sb.label("mood")
        sb.emit(struct.pack("<3H", 0xCB, 0x8010, 14))
        for i, line in enumerate((*range(13, 22), *range(23, 28))):
            sb.work_cmp_const(0x8010, i)
            sb.jump_if(CMP_NE, f"next{i}")
            sb.narrate(line)
            sb.jump("done")
            sb.label(f"next{i}")
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, companion)
    if entry != TALK:
        raise ValueError("Amity Square native talk script ID changed")

    def start(sb):
        sb.player_get_dir()
        sb.work_cmp_const(0x8010, DIR_UP)
        sb.jump_if(CMP_NE, "skip")
        sb.actors_pause()
        sb.work_set_const(0x8011, 0)
        for slot in range(6):
            sb.work_set_const(ACTION, 0x20C + slot)
            sb.work_cmp_const(ACTION, 1)
            sb.jump_if(CMP_NE, f"next{slot}")
            sb.emit(struct.pack("<HBH", 0x53, 0, slot))
            sb.work_cmp_const(0x8011, 0)
            sb.jump_if(CMP_NE, f"another{slot}")
            sb.work_set_const(0x8011, 1)
            sb.system_msg(2)
            sb.jump(f"ask{slot}")
            sb.label(f"another{slot}")
            sb.system_msg(4)
            sb.label(f"ask{slot}")
            sb.yes_no()
            sb.system_msg_close()
            sb.work_cmp_const(0x8020, 0)
            sb.jump_if(CMP_NE, f"next{slot}")
            sb.party_heal()
            sb.emit(struct.pack("<3H", 0x13, WALK, (slot + 1) * 1024))
            sb.narrate(3)
            sb.jump("done")
            sb.label(f"next{slot}")
        sb.work_cmp_const(0x8011, 0)
        sb.jump_if(CMP_NE, "declined")
        sb.narrate(44)
        sb.jump("back")
        sb.label("declined")
        sb.narrate(5)
        sb.label("back")
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_DOWN)])
        sb.actor_move_wait()
        sb.label("done")
        end(sb)
        sb.label("skip")
        sb.halt()

    def finish(sb):
        sb.work_cmp_const(WALK, 1024)
        sb.jump_if(CMP_LT, "skip")
        sb.player_get_dir()
        sb.work_cmp_const(0x8010, DIR_DOWN)
        sb.jump_if(CMP_NE, "skip")
        sb.actors_pause()
        sb.emit(struct.pack("<3H", 0x12, WALK, 3))
        sb.narrate(6)
        end(sb)
        sb.label("skip")
        sb.halt()

    for fn, points in ((start, (2, 4)), (finish, (3, 5))):
        body, entry, _ = append_script_entry(body, fn)
        for point in points:
            on_step(table, events, point, 0, entry, work=0)
    return body


def install(archive, zone, events, body, text, table, floor, base):
    raw, lines = scene_data(archive, zone, (3, 5, 6, 8, 12, 31, 36, 38, 39))
    body = stroll(archive, zone, events, body, table, lines)
    for entry, x, y, z in connections(raw, events):
        if any(
            height is None or round(height) != 16 * y
            for height in (floor(x, z), floor(x, z + 1))
        ):
            raise ValueError(f"Unwalkable Amity Square exit {entry}")

        def travel(sb):
            sb.actors_pause()
            sb.map_change_core(base + ZONE, x, y, z, DIR_DOWN)
            sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_DOWN)])
            sb.actor_move_wait()
            end(sb)

        body, script, _ = append_script_entry(body, travel)
        (step,) = [t for t in events["triggers"] if t[0] == entry]
        on_step(table, events, entry, 0, script, y=round(floor(*step[1:3])), work=0)

    for obj, line in [(0, 8), (1, 12), (8, 31)]:
        uid = len(table["npcs"]) + 1

        def talk(sb):
            sb.actors_pause()
            sb.face_player()
            sb.say(line, uid)
            end(sb)

        body, script, _ = append_script_entry(body, talk)
        source = next(o for o in events["objects"] if o[0] == obj)
        actor(table, events, obj, script, round(floor(*source[12:14])))

    init_raw = raw[entry_offset(raw, 0) : entry_offset(raw, 1)]
    sites = [
        struct.unpack_from("<HH", init_raw, i + 4)
        for i in range(0, len(init_raw) - 7, 2)
        if init_raw[i : i + 4] == struct.pack("<HH", 0x186, 15)
    ]
    if len(sites) != 4:
        raise ValueError("Expected four Amity Square caretaker locations")
    uid = len(table["npcs"]) + 1

    def init(sb):
        sb.work_set_const(ACTION, 0x20A)
        for i, (x, z) in enumerate(sites):
            sb.work_cmp_const(ACTION, i)
            sb.jump_if(CMP_NE, f"skip{i}")
            sb.emit(
                struct.pack(
                    "<6H", 0x1D9, uid - 1, DIR_DOWN, x, round(floor(x, z) / 16), z
                )
            )
            sb.halt()
            sb.label(f"skip{i}")
        sb.halt()

    body, script, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, script)], [])

    item = "\uf000\u0100\u0001\u0000"
    lines[37] = f"See this {item}?\nI have five to spare. Want them?"
    lines[40] = f"[HILBERT] received {item}!"
    lines[41] = "There is no room in the Bag."
    lines[42] = f"I found {item}!\nWould you like it?"
    lines[43] = f"[HILBERT] received five Berries!\n{item} ×5"

    def offer(sb):
        result, choice, qty = 0x8010, 0x8011, 0x8012
        sb.actors_pause()
        sb.face_player()
        sb.emit(
            struct.pack("<6H", 0x29, result, CARRYOVER_RECEIPTS, 0x12, result, CLAIMED)
        )
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_NE, "repeat")
        sb.say(36, uid)
        sb.work_set_const(ACTION, 0x20B)
        for i, gift in enumerate(GIFTS):
            sb.work_cmp_const(ACTION, i)
            sb.jump_if(CMP_NE, f"next{i}")
            sb.work_set_const(choice, gift)
            sb.work_set_const(qty, 5 if i < 9 else 1)
            sb.jump("ask")
            sb.label(f"next{i}")
        sb.jump("done")
        sb.label("ask")
        sb.work_cmp_const(qty, 1)
        sb.jump_if(CMP_EQ, "single")
        sb.emit(struct.pack("<HBH", 0x4D, 0, choice))
        sb.actor_msg(37, uid)
        sb.jump("prompt")
        sb.label("single")
        sb.emit(struct.pack("<HBH", 0x4F, 0, choice))
        sb.actor_msg(42, uid)
        sb.label("prompt")
        sb.yes_no()
        sb.actor_msg_close()
        sb.work_cmp_const(0x8020, 0)
        sb.jump_if(CMP_NE, "decline")
        sb.emit(struct.pack("<4H", 0xB5, choice, qty, result))
        sb.work_cmp_const(result, 1)
        sb.jump_if(CMP_NE, "full")
        sb.emit(struct.pack("<3H", 0x13, CARRYOVER_RECEIPTS, CLAIMED))
        sb.work_cmp_const(qty, 1)
        sb.jump_if(CMP_NE, "berries")
        sb.emit(struct.pack("<HBH", 0x4F, 0, choice))
        sb.narrate(40)
        sb.jump("done")
        sb.label("berries")
        sb.emit(struct.pack("<HBH", 0x4D, 0, choice))
        sb.narrate(43)
        sb.jump("done")
        sb.label("full")
        sb.narrate(41)
        sb.jump("done")
        sb.label("decline")
        sb.say(38, uid)
        sb.jump("done")
        sb.label("repeat")
        sb.say(39, uid)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, offer)
    actor(table, events, 15, script, round(floor(20, 13)))
    return body, patch_gen5_dialogue_table(text, lines)
