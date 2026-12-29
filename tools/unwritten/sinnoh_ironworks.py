"""Fuego Ironworks spinners and Mr. Fuego's Star Piece exchange."""

import struct

from tools.story.cinematic_director import DIR_VECTORS
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    CMP_EQ,
    CMP_NE,
    DIR_RIGHT,
    DIR_LEFT,
    DIR_UP,
    DIR_DOWN,
    make_trigger_record,
)

IRONWORKS = 205
FUEGO = 4
TRADE_STAGE = 0x509C
STAR_PIECE = 91
SHARDS = (72, 73, 74, 75)
DIRECTIONS = (DIR_RIGHT, DIR_LEFT, DIR_UP, DIR_DOWN)
CLOCKWISE = (DIR_UP, DIR_RIGHT, DIR_DOWN, DIR_LEFT)


def arrows(archive, location):
    width, _, chunks, _ = location
    result = {}
    for cell, chunk in enumerate(chunks):
        raw = archive.read(f"permissions/{chunk}.per")
        for index, code in enumerate(raw[::2]):
            if 0x40 <= code <= 0x43:
                x = cell % width * 32 + index % 32
                z = cell // width * 32 + index // 32
                result[x, z] = DIRECTIONS[code - 0x40]
    return result


def slide(panels, start, blocked):
    pos = start
    direction = panels[start]
    seen = set()
    steps = []
    facing = CLOCKWISE.index(direction)
    while True:
        if pos in seen:
            raise ValueError(f"Looping Ironworks arrow at {pos}")
        seen.add(pos)
        direction = panels.get(pos, direction)
        dx, dz = DIR_VECTORS[direction]
        target = pos[0] + dx, pos[1] + dz
        if blocked(target):
            if pos in panels:
                raise ValueError(f"Blocked Ironworks arrow at {pos}")
            return steps
        # Sideways step commands also change elevation. Lock facing for
        # one ordinary four-frame walk, then release it before the next turn.
        facing = (facing + 1) % 4
        steps.extend(
            ((CLOCKWISE[facing], 1), (0x47, 1), (0x10 + direction, 1), (0x48, 1))
        )
        pos = target


def install(archive, zone, events, body, text, table, floor, location):
    raw, messages = scene_data(archive, zone, range(9))
    (donor,) = [v for v in events["objects"] if v[0] == FUEGO]
    script = raw[entry_offset(raw, donor[5] - 1) :]
    trade = b"".join(struct.pack("<4H", 123, item, 1, 0x800C) for item in SHARDS)
    if (
        script.count(trade) != 2
        or struct.pack("<4H", 124, STAR_PIECE, 1, 0x800C) not in script
    ):
        raise ValueError("Unexpected Mr. Fuego exchange")
    messages.update(
        {
            100: "[HILBERT] obtained a Star Piece!",
            101: "There is no room in the Bag.",
            102: "Trade ten",
            103: "Trade one",
            104: "Cancel",
        }
    )
    uid = len(table["npcs"]) + 1

    def talk(sb):
        def bag(op, item, count, failure):
            sb.emit(struct.pack("<4H", op, item, count, 0x8010))
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_NE, failure)

        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(TRADE_STAGE, 0)
        sb.jump_if(CMP_NE, "return")
        sb.say(0, uid)
        bag(0xB5, STAR_PIECE, 1, "full")
        sb.work_set_const(TRADE_STAGE, 1)
        sb.narrate(100)
        sb.jump("done")
        sb.label("return")
        sb.work_cmp_const(TRADE_STAGE, 1)
        sb.jump_if(CMP_NE, "regular")
        bag(0xB8, STAR_PIECE, 1, "explain")
        sb.work_set_const(TRADE_STAGE, 2)
        sb.actor_msg(2, uid)
        sb.jump("ask")
        sb.label("regular")
        bag(0xB8, STAR_PIECE, 1, "empty")
        sb.actor_msg(4, uid)
        sb.label("ask")
        sb.yes_no()
        sb.actor_msg_close()
        sb.work_cmp_const(0x8020, 0)
        sb.jump_if(CMP_NE, "decline")
        sb.work_set_const(0x8011, 1)
        bag(0xB8, STAR_PIECE, 10, "exchange")
        sb.say(5, uid)
        sb.list_menu_top_right(cancellable=1)
        for line, value in ((102, 10), (103, 1), (104, 0)):
            sb.list_menu_add(line, value)
        sb.list_menu_show()
        sb.work_cmp_const(0x8020, 1)
        sb.jump_if(CMP_EQ, "exchange")
        sb.work_cmp_const(0x8020, 10)
        sb.jump_if(CMP_NE, "decline")
        sb.work_set_const(0x8011, 10)
        sb.label("exchange")
        # Several colors can compete for the last free slot. Undo any
        # partial deposit before reporting a full Bag.
        for n, item in enumerate(SHARDS):
            bag(0xB5, item, 0x8011, f"undo{n}")
        bag(0xB6, STAR_PIECE, 0x8011, "undo4")
        sb.say(6, uid)
        sb.say(8, uid)
        sb.jump("done")
        for n in reversed(range(len(SHARDS))):
            sb.label(f"undo{n + 1}")
            sb.emit(struct.pack("<4H", 0xB6, SHARDS[n], 0x8011, 0x8010))
        sb.label("undo0")
        sb.label("full")
        sb.narrate(101)
        sb.jump("done")
        for label, line in (("empty", 3), ("explain", 1), ("decline", 7)):
            sb.label(label)
            sb.say(line, uid)
            sb.jump("done")
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, talk)
    actor(table, events, FUEGO, entry, round(floor(*donor[12:14])))
    panels = arrows(archive, location)
    solids = {tuple(v[12:14]) for v in events["objects"] if v[1] != 87}

    def blocked(pos):
        return pos in solids or floor(*pos) is None

    for x, z in panels:
        steps = slide(panels, (x, z), blocked)

        def spin(sb):
            sb.actors_pause()
            sb.actor_move(ACTOR_UID_PLAYER, steps)
            sb.actor_move_wait()
            end(sb)

        body, entry, _ = append_script_entry(body, spin)
        table["triggers"].append(
            make_trigger_record(
                scr_id=entry,
                expected_val=0,
                work_id=0,
                x=x,
                z=z,
                y_px=round(floor(x, z)),
            )
        )
    return body, patch_gen5_dialogue_table(text, messages)
