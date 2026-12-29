"""Turnback Cave traversal, Giratina's second chance and the Griseous Orb."""

import struct
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.kanto import LOCAL_FLAG, WORK_LOCAL_SCENE, build_init
from tools.unwritten.sinnoh_actors import ACTOR_BASE
from tools.unwritten.sinnoh_events import encounter
from tools.unwritten.sinnoh_items import collect
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_scripts import gift
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    CMP_EQ,
    CMP_GE,
    CMP_NE,
    DIR_UP,
    DIR_LEFT,
    DIR_DOWN,
    DIR_RIGHT,
    make_trigger_record,
    make_npc_record,
)

ENTRANCE, PILLAR, SANCTUM = 268, 269, 270
MAZE = range(268, 274)
WORLD = 583
CAUGHT, PILLARS, COUNT, BACK = range(0x51EC, 0x51F0)
ORIGINAL = 2
ORB = 0x4580
LANDINGS = ((11, 19, DIR_UP), (3, 11, DIR_RIGHT), (11, 2, DIR_DOWN), (19, 11, DIR_LEFT))


def cave(archive, zone, events, body, text, table, *, room, base):
    messages = {}

    def init(sb):
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        for n in range(4):
            sb.emit(struct.pack("<5H", 0x1D8, n, 2047, 0, 2047))
        if room == ENTRANCE:
            for work in (PILLARS, COUNT, BACK):
                sb.work_set_const(work, 0)
            # Completing another maze earns a new prize, returning from the portal does not.
            sb.work_cmp_const(CAUGHT, 0)
            sb.jump_if(CMP_EQ, "uncaught")
            sb.work_set_const(CAUGHT, ORIGINAL)
            sb.label("uncaught")
        if room == SANCTUM:
            sb.flag_set(LOCAL_FLAG)
            sb.flag_set(LOCAL_FLAG + 1)
            sb.work_cmp_const(CAUGHT, ORIGINAL)
            sb.jump_if(CMP_EQ, "reward")
            sb.work_cmp_const(CAUGHT, 0)
            sb.jump_if(CMP_NE, "done")
            sb.flag_reset(LOCAL_FLAG)
            sb.jump("done")
            sb.label("reward")
            sb.flag_reset(LOCAL_FLAG + 1)
            sb.label("done")
        sb.halt()

    body, entry, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, entry)], [])

    def cross(sb):
        sb.actors_pause()
        if room != SANCTUM:
            sb.work_cmp_const(BACK, door + 1)
            sb.jump_if(CMP_EQ, "reset")
            sb.work_set_const(BACK, (door + 2) % 4 + 1)
            sb.work_cmp_const(PILLARS, 3)
            sb.jump_if(CMP_EQ, "sanctum")
            sb.work_cmp_const(COUNT, 30)
            sb.jump_if(CMP_GE, "reset")
            sb.emit(struct.pack("<3H", 0x26, COUNT, 1))
            sb.emit(struct.pack("<3H", 0xCB, 0x8010, 3))
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_EQ, "pillar")
            sb.emit(struct.pack("<3H", 0xCB, 0x8010, 3))
            for n in range(3):
                sb.work_cmp_const(0x8010, n)
                sb.jump_if(CMP_NE, f"skip{n}")
                sb.map_change_warp(base + 271 + n, *LANDINGS[door])
                end(sb)
                sb.label(f"skip{n}")
            sb.label("pillar")
            sb.emit(struct.pack("<3H", 0x26, PILLARS, 1))
            sb.map_change_warp(base + PILLAR, *LANDINGS[door])
            end(sb)
            sb.label("sanctum")
            sb.map_change_warp(base + SANCTUM, *LANDINGS[door])
            end(sb)
        sb.label("reset")
        sb.map_change_warp(base + ENTRANCE, 11, 15, DIR_DOWN)
        end(sb)

    # The source's four identical return warps are rewritten by Platinum at runtime.
    for door, (x, z, *_) in enumerate(events["warps"][:4]):
        body, entry, _ = append_script_entry(body, cross)
        table["triggers"].append(
            make_trigger_record(
                scr_id=entry,
                work_id=WORK_LOCAL_SCENE,
                expected_val=0,
                x=x,
                z=z,
                y_px=16 if room == PILLAR else 48,
            )
        )

    if room in (ENTRANCE, PILLAR):
        if room == ENTRANCE:
            _, messages = scene_data(archive, zone, [0, 1])
        else:
            messages = {i: f"Pillars passed: {i}" for i in range(1, 4)}

        def read(sb):
            sb.actors_pause()
            if room == PILLAR:
                for n in range(1, 4):
                    sb.work_cmp_const(PILLARS, n)
                    sb.jump_if(CMP_NE, f"skip{n}")
                    sb.narrate(n)
                    sb.label(f"skip{n}")
            else:
                sb.narrate(0)
            end(sb)

        body, entry, _ = append_script_entry(body, read)
        for x in (10, 11, 12):
            table["bgs"].append(struct.pack("<4H3i", entry, 0, 0, 0, x, 14, 16))
    if room == SANCTUM:
        _, messages = scene_data(archive, zone, range(5))
        messages.update(
            {
                100: "[HILBERT] found a Reaper Cloth!",
                101: "There is no room in the Bag.",
                102: "[HILBERT] found a Rare Bone!",
                103: "[HILBERT] found Stardust!",
            }
        )
        uid = len(table["npcs"]) + 1

        def fight(sb):
            sb.actors_pause()
            sb.say(0, uid)
            encounter(sb, 487, 47, CAUGHT, uid)

        body, entry, _ = append_script_entry(body, fight)
        actor(table, events, 0, entry, 32, LOCAL_FLAG)

        def reward(sb):
            sb.actors_pause()
            sb.work_cmp_const(COUNT, 3)
            sb.jump_if(CMP_EQ, "quick")
            sb.work_cmp_const(COUNT, 15)
            sb.jump_if(CMP_GE, "slow")
            gift(sb, 106, 102, failure="done", unique=False)
            sb.jump("taken")
            sb.label("quick")
            gift(sb, 325, 100, failure="done", unique=False)
            sb.jump("taken")
            sb.label("slow")
            gift(sb, 90, 103, failure="done", unique=False)
            sb.label("taken")
            sb.actor_delete(uid + 1)
            sb.work_set_const(CAUGHT, 3)
            sb.label("done")
            end(sb)

        body, entry, _ = append_script_entry(body, reward)
        actor(table, events, 1, entry, 32, LOCAL_FLAG + 1)

        def portal(sb):
            sb.actors_pause()
            sb.work_cmp_const(CAUGHT, 0)
            sb.jump_if(CMP_EQ, "done")
            sb.confirm(2, "done")
            sb.narrate(3)
            sb.map_change_warp(base + WORLD, 46, 46, DIR_UP)
            sb.label("done")
            end(sb)

        body, entry, _ = append_script_entry(body, portal)
        for x in (10, 11, 12):
            table["bgs"].append(struct.pack("<4H3i", entry, 0, 0, 0, x, 12, 32))
        table["bgs"].append(struct.pack("<4H3i", entry, 0, 4, 0, 11, 14, 32))
    return body, patch_gen5_dialogue_table(text, messages) if messages else text


def world(archive, zone, events, body, text, table, *, base):
    _, messages = scene_data(archive, zone, [0, 1])
    messages.update(
        {100: "[HILBERT] found the Griseous Orb!", 101: "There is no room in the Bag."}
    )
    uid = len(table["npcs"]) + 1

    def orb(sb):
        collect(sb, uid, ORB, 112, 100)

    body, entry, _ = append_script_entry(body, orb)
    table["npcs"].append(
        make_npc_record(
            uid=uid,
            obj_id=ACTOR_BASE + 87,
            scr_id=entry,
            x=19,
            z=25,
            y_fx=16 * 4096,
            direction=DIR_DOWN,
            flag=ORB,
        )
    )

    def leave(sb):
        sb.actors_pause()
        sb.confirm(0, "done")
        sb.narrate(1)
        sb.map_change_warp(base + SANCTUM, 11, 15, DIR_DOWN)
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, leave)
    for z in (44, 45):
        table["bgs"].append(struct.pack("<4H3i", entry, 0, 4, 0, 46, z, 16))
    return body, patch_gen5_dialogue_table(text, messages)
