"""Connect the per-floor copies of Reforged's shared elevator cabins."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import CMP_EQ, DIR_DOWN, make_trigger_record

# Building cabin -> floors from bottom to top, including the store basement.
LIGHTHOUSE = 516
BUILDINGS = {
    18: (11, 12, 13, 14),
    105: (103, 104),
    114: (112, 113),
    142: (566, 137, 138, 139, 140, 141),
    463: (461, 462),
    LIGHTHOUSE: (150, 164),
}


def cabins(zones, warps):
    result = {}
    for building, floors in BUILDINGS.items():
        rooms = []
        for floor in floors:
            (room,) = [
                dest
                for _, _, dest, _, _ in warps[floor]
                if zones[dest]["matrix"] == 207
            ]
            (door,) = warps[room]
            if door[2] != floor or warps[floor][door[3]][2:4] != [room, 0]:
                raise ValueError(f"Broken elevator return for map {floor}")
            rooms.append(room)
        for current, room in enumerate(rooms):
            result[room] = building, rooms, current
    return result


def controls(archive, zone, events, body, text, table, base, building, rooms, current):
    # The lighthouse automatically travels to the opposite end.
    if building == LIGHTHOUSE:
        return body, text
    staffed = building in (18, 142, 463)
    if staffed:
        _, lines = scene_data(archive, zone, range(5 if building == 463 else 6))
        up, down, same = (1, 2, 3) if building == 463 else (2, 3, 4)
        uid = len(table["npcs"]) + 1
    else:
        lines = {
            0: "Which floor would you like to go to?",
            1: "You’re already on this floor.",
        }
        same = 1
    for n in range(len(rooms)):
        level = n if building == 142 else n + 1
        lines[10 + n] = f"{level}F" if level else "B1F"
    lines[20] = "Cancel"

    def select(sb):
        sb.actors_pause()
        if staffed:
            sb.face_player()
            sb.say(0, uid)
        else:
            sb.narrate(0)
        sb.list_menu_top_right(cursor=len(rooms) - 1 - current, cancellable=1)
        for n in reversed(range(len(rooms))):
            sb.list_menu_add(10 + n, n)
        sb.list_menu_add(20, 255)
        sb.list_menu_show()
        for n in range(len(rooms)):
            sb.work_cmp_const(0x8020, n)
            sb.jump_if(CMP_EQ, f"floor{n}")
        if staffed and building != 463:
            sb.say(1, uid)
        sb.jump("done")
        for n, room in enumerate(rooms):
            sb.label(f"floor{n}")
            if n == current:
                if staffed:
                    sb.say(same, uid)
                else:
                    sb.narrate(same)
                sb.jump("done")
                continue
            if staffed:
                sb.say(up if n > current else down, uid)
            sb.map_change_warp(base + room, 3, 5, DIR_DOWN)
            sb.halt()
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, select)
    if staffed:
        actor(table, events, 0, entry, 0)
    else:
        # The unstaffed cabins have no visible switch. Keep the original panel
        # and offer the same menu when walking forward from the entrance.
        table["triggers"].append(
            make_trigger_record(scr_id=entry, expected_val=0, work_id=0, x=3, z=5)
        )
        table["bgs"].append(struct.pack("<4H3i", entry, 0, 0, 0, 3, 5, 0))
    for _, _, x, _, z, _, _, _, direction, _ in events["background"]:
        table["bgs"].append(struct.pack("<4H3i", entry, 0, direction, 0, x, z, 0))
    return body, patch_gen5_dialogue_table(text, lines)
