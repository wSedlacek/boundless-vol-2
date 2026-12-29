"""Mt. Coronet ascent and Spear Pillar battles."""

import struct
from tools.story.cinematic_director import face_cmd, walk_cmd
from tools.unwritten.sinnoh_items import CYNTHIA_SPLIT, SLAB_EXPLAINED
from tools.unwritten.sinnoh_actors import (
    ACTOR_BASE,
    SHADOW_RIGHT,
    SHADOW_DOWN,
    SCENE_ACTOR_BASE,
)
from tools.unwritten import hgss_to_bw2_map as maps
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.kanto import LOCAL_FLAG, NO_BLACKOUT, build_init
from tools.unwritten.sinnoh_chase import visibility
from tools.unwritten.sinnoh_hq import FREE
from tools.unwritten.sinnoh_jubilife import tag_battle
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_scripts import gift
from tools.unwritten.sinnoh_trainers import PILLAR_TEAMS
from tools.unwritten.field_events import entry_offset
from tools.unwritten.sinnoh_twinleaf import OPENING, movement_group
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    CMP_EQ,
    CMP_NE,
    CMP_LT,
    DIR_UP,
    DIR_LEFT,
    DIR_RIGHT,
    DIR_DOWN,
    make_npc_record,
    make_trigger_record,
)

MURAL, PILLAR = 208, 220
TUNNEL, NORTH = 216, 218
ASCENT = (209, 212, 214, 215, TUNNEL)
FLUTE, COMMANDERS, RITUAL = range(FREE + 1, FREE + 4)


def north(archive, zone, events, body, text, table, *, cleared, restored):
    raw, messages = scene_data(archive, zone, range(3))
    first = len(table["npcs"]) + 1
    pair = {16: first + 1, 17: first + 2}
    start = entry_offset(raw, 1)

    def peak(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(0, first)
        end(sb)

    def fog(sb):
        sb.actors_pause()
        movement_group(sb, raw, start + 6, pair)
        sb.say(1, pair[16])
        movement_group(sb, raw, start + 19, pair)
        sb.say(2, pair[17])
        movement_group(sb, raw, start + 34, pair)
        end(sb)

    body, script, _ = append_script_entry(body, peak)
    actor(table, events, 15, script, 32, LOCAL_FLAG)
    body, script, _ = append_script_entry(body, fog)
    for obj in pair:
        actor(table, events, obj, script, 16, LOCAL_FLAG + 1)
    body = visibility(body, table, [(FREE, restored), (0, cleared)])
    return body, patch_gen5_dialogue_table(text, messages)


def tunnel(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, (0,))
    uid = len(table["npcs"]) + 1

    def lost(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(0, uid)
        movement_group(sb, raw, entry_offset(raw, 0) + 15, {16: uid})
        end(sb)

    body, script, _ = append_script_entry(body, lost)
    actor(table, events, 16, script, 16, LOCAL_FLAG)
    return body, patch_gen5_dialogue_table(text, messages)


def mural(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, range(8))
    messages[100] = "[HILBERT] obtained the Black Flute!"
    messages[101] = messages[4]
    looker = len(table["npcs"]) + 2

    def painting(sb):
        sb.actors_pause()
        sb.narrate(6)
        end(sb)

    def warning(sb):
        sb.actors_pause()
        for n in range(3):
            sb.say(n, looker)
        gift(sb, 68, 100, failure="done", alternate=(messages, 228, "a Smoke Ball"))
        sb.say(3, looker)
        sb.work_set_const(OPENING, FLUTE)
        sb.actor_delete(looker)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, painting)
    actor(table, events, 4, script, 32, LOCAL_FLAG)
    body, script, _ = append_script_entry(body, warning)
    actor(table, events, 5, script, 32, LOCAL_FLAG + 1)
    on_step(table, events, 2, FREE, script, y=32)

    def shards(sb):
        sb.actors_pause()
        sb.narrate(7)
        end(sb)

    body, script, _ = append_script_entry(body, shards)
    for obj in (6, 7):
        actor(table, events, obj, script, 32, LOCAL_FLAG + 2)
    body = visibility(body, table, [(0, FREE), (FREE, FLUTE), (FREE, 0x7FFF)])
    return body, patch_gen5_dialogue_table(text, messages)


def pillar(archive, zone, events, body, text, table, *, trainers, zone_base):
    _, messages = scene_data(
        archive, zone, (*range(6), *range(7, 13)), names=("Barry", "[HILBERT]")
    )
    _, speech = scene_data(archive, zone, (13, 14, 16, *range(18, 27)))
    messages.update(speech)
    messages[100] = "You need two Pokémon that can battle\nto take on both grunts."
    first = len(table["npcs"]) + 1
    mars, jupiter, barry = first + 2, first + 3, first + 4

    cyrus = barry + 1

    def guards(sb):
        sb.actors_pause()
        sb.emit(struct.pack("<3H", 0x103, 0x8010, 2))
        sb.work_cmp_const(0x8010, 2)
        sb.jump_if(CMP_LT, "alone")
        sb.say(0, first)
        sb.say(1, first + 1)
        sb.trainer_battle(trainers[521 + 2999], trainers[527 + 2999], NO_BLACKOUT)
        sb.trainer_battle_end()
        sb.battle_is_victory()
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "retry")
        sb.say(2, first)
        sb.actor_delete(first)
        sb.actor_delete(first + 1)
        sb.actor_add(mars)
        sb.actor_add(jupiter)
        sb.work_set_const(OPENING, COMMANDERS)
        sb.jump("done")
        sb.label("alone")
        sb.narrate(100)
        sb.jump("back")
        sb.label("retry")
        sb.party_heal()
        sb.label("back")
        transfer(sb, zone_base + PILLAR, 31, 50, 2, DIR_UP)
        sb.label("done")
        end(sb)

    def showdown(sb):
        sb.actors_pause()
        sb.say(3, mars)
        sb.say(4, jupiter)
        sb.actor_add(barry)
        for line in (5, 7, 8, 9):
            sb.say(line, barry if line in (5, 8) else jupiter)
        tag_battle(sb, trainers, tuple(PILLAR_TEAMS), (528, 407))
        sb.say(10, barry)
        sb.party_heal()
        sb.narrate(11)
        sb.say(12, barry)
        sb.actor_delete(barry)
        sb.camera_take_control()
        sb.camera_pan(31, 28, y_fx=48 * 4096, frames=36)
        for line in speech:
            if line == 20:
                for j, x in enumerate((28, 31, 34)):
                    sb.actor_new(x, 26, DIR_DOWN, cyrus + j + 1, ACTOR_BASE + 151 + j)
            sb.say(line, cyrus)
        sb.actor_delete(cyrus)
        sb.camera_release(36)
        sb.work_set_const(OPENING, RITUAL)
        transfer(sb, zone_base + RIFT, 31, 31, 3, DIR_UP)
        sb.label("retry")
        sb.party_heal()
        sb.actor_delete(barry)
        end(sb)

    body, script, _ = append_script_entry(body, guards)
    for obj in (0, 3):
        actor(table, events, obj, script, 48, LOCAL_FLAG)
    on_step(table, events, 3, FLUTE, script, y=48)
    body, script, _ = append_script_entry(body, showdown)
    for obj in (2, 4):
        actor(table, events, obj, script, 48, LOCAL_FLAG + 1)
    actor(table, events, 5, 0, 48, LOCAL_FLAG + 2)

    def waiting(sb):
        sb.actors_pause()
        sb.say(13, cyrus)
        end(sb)

    body, cyrus_script, _ = append_script_entry(body, waiting)
    actor(table, events, 1, cyrus_script, 48, LOCAL_FLAG + 3)
    on_step(table, events, 5, COMMANDERS, script, y=48)
    body = visibility(
        body,
        table,
        [(FLUTE, COMMANDERS), (COMMANDERS, RITUAL), (0, 0), (FLUTE, RITUAL)],
    )
    return body, patch_gen5_dialogue_table(text, messages)


RIFT, WORLD = 221, 573
PORTAL, ARRIVAL, PLATFORM = range(RITUAL + 1, RITUAL + 4)


def transfer(sb, zone, x, z, y, direction):
    sb.actors_unpause()
    sb.map_change_core(zone, x, y, z, direction)
    sb.halt()


def stairs(body, table, events):
    from tools.unwritten.sinnoh_celestic import RESEARCH
    from tools.unwritten.sinnoh_events import ORB_ROOMS, CHAMP

    doors = [(j, d[2]) for j, d in enumerate(events["warps"]) if d[:2] == [7, 5]]
    if [dest for _, dest in doors] != [
        PILLAR,
        RIFT,
        *[room for room, _, _ in ORB_ROOMS],
    ]:
        raise ValueError("Unexpected Spear Pillar stair destinations")

    def select(sb):
        sb.flag_set(LOCAL_FLAG)
        sb.work_cmp_const(OPENING, FLUTE)
        sb.jump_if(CMP_LT, "choose0")
        sb.work_cmp_const(OPENING, RITUAL)
        sb.jump_if(CMP_LT, "normal")
        sb.work_cmp_const(OPENING, CHAMP)
        sb.jump_if(CMP_LT, f"choose{RIFT}")
        sb.work_cmp_const(RESEARCH, 1)
        sb.jump_if(CMP_NE, f"choose{PILLAR}")
        for room, item, work in ORB_ROOMS:
            sb.work_cmp_const(work, 0)
            sb.jump_if(CMP_NE, f"skip{room}")
            sb.emit(struct.pack("<4H", 0xB8, item, 1, 0x8010))
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_EQ, f"choose{room}")
            for slot in range(6):
                sb.emit(struct.pack("<4H", 0x110, 0x8010, slot, 6))
                sb.work_cmp_const(0x8010, item)
                sb.jump_if(CMP_EQ, f"choose{room}")
            sb.label(f"skip{room}")
        sb.jump(f"choose{PILLAR}")
        sb.label("normal")
        sb.flag_reset(LOCAL_FLAG)
        for dest in [v for _, v in doors] + [0]:
            sb.label(f"choose{dest}")
            for j, target in doors:
                if target != dest:
                    sb.emit(struct.pack("<5H", 0x1D8, j, 2047, 0, 2047))
            sb.halt()

    body, script, _ = append_script_entry(body, select)
    table["trailer"] = build_init([(2, script)], [])
    return body


def rift(archive, zone, events, body, text, table, *, zone_base):
    _, messages = scene_data(archive, zone, (0, *range(4, 12)))
    cynthia = len(table["npcs"]) + 1

    def arrival(sb):
        sb.actors_pause()
        for line in (0, 4, 5):
            sb.say(line, cynthia)
        sb.work_set_const(OPENING, PORTAL)
        end(sb)

    def enter(sb):
        sb.actors_pause()
        sb.confirm(6, "wait")
        sb.say(7, cynthia)
        sb.work_cmp_const(OPENING, PORTAL)
        sb.jump_if(CMP_NE, "resume")
        sb.work_set_const(OPENING, ARRIVAL)
        sb.label("resume")
        transfer(sb, zone_base + WORLD, 34, 30, 1, DIR_DOWN)
        sb.label("wait")
        sb.say(8, cynthia)
        end(sb)

    body, script, _ = append_script_entry(body, enter)
    actor(table, events, 0, script, 48)
    for obj, line in ((2, 10), (3, 9), (4, 11), (5, 11)):
        uid = len(table["npcs"]) + 1

        def panic(sb):
            sb.actors_pause()
            sb.face_player()
            sb.say(line, uid)
            end(sb)

        body, script, _ = append_script_entry(body, panic)
        actor(table, events, obj, script, 48)
    body, script, _ = append_script_entry(body, arrival)
    table["trailer"] = build_init([], [(OPENING, RITUAL, script)])
    return body, patch_gen5_dialogue_table(text, messages)


def flyby(sb, x, z, direction):
    gfx = {DIR_DOWN: SHADOW_DOWN, DIR_RIGHT: SHADOW_RIGHT}[direction]
    sb.actor_new(x, z, direction, SCENE_ACTOR_BASE, ACTOR_BASE + gfx)
    sb.actor_set_gpos(SCENE_ACTOR_BASE, x, 1, z, direction)
    sb.actor_move(SCENE_ACTOR_BASE, [walk_cmd(direction, 16, speed="dash")])


def world(archive, zone, events, body, text, table, *, zone_base):
    raw, messages = scene_data(archive, zone, range(9))
    uid = len(table["npcs"]) + 1

    def arrive(sb):
        sb.actors_pause()
        start = entry_offset(raw, 2)
        cast = {128: uid + 1, 255: ACTOR_UID_PLAYER}

        def move(offset):
            movement_group(sb, raw, start + offset, cast)

        move(2)
        move(12)
        sb.actor_set_gpos(uid + 1, 34, 1, 30, DIR_DOWN)
        for line, offset in enumerate((26, 41, 56)):
            move(offset)
            sb.say(line, uid + 1)
        move(71)
        flyby(sb, 25, 33, DIR_RIGHT)
        move(93)
        sb.actor_delete(SCENE_ACTOR_BASE)
        sb.say(3, uid + 1)
        move(126)
        sb.say(4, uid + 1)
        move(149)
        sb.actor_delete(uid + 1)
        sb.work_set_const(OPENING, PLATFORM)
        end(sb)

    def leave(sb):
        sb.actors_pause()
        sb.confirm(7, "wait")
        sb.narrate(8)
        transfer(sb, zone_base + RIFT, 31, 31, 3, DIR_UP)
        sb.label("wait")
        end(sb)

    def hint(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(6, uid)
        end(sb)

    def slab(sb):
        sb.flag_get(SLAB_EXPLAINED)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "known")
        sb.actors_pause()
        sb.say(5, uid)
        sb.flag_set(SLAB_EXPLAINED)
        end(sb)
        sb.label("known")
        sb.halt()

    body, script, _ = append_script_entry(body, hint)
    table["npcs"].append(
        make_npc_record(
            uid=uid,
            obj_id=ACTOR_BASE + 138,
            scr_id=script,
            x=18,
            z=42,
            y_fx=16 * 4096,
            direction=DIR_RIGHT,
        )
    )
    body, script, _ = append_script_entry(body, leave)
    table["bgs"].append(struct.pack("<4H3i", script, 0, 0, 0, 34, 29, 16))

    body, script, _ = append_script_entry(body, slab)
    table["triggers"].append(
        make_trigger_record(
            scr_id=script, expected_val=PLATFORM, work_id=OPENING, x=19, z=42, y_px=16
        )
    )
    body = lift(body, table, PLATFORM, 19, 43, LOWER, zone_base + WORLD + 1, 40, 19)
    body, script, _ = append_script_entry(body, arrive)
    table["npcs"].append(
        make_npc_record(
            uid=uid + 1,
            obj_id=ACTOR_BASE + 138,
            scr_id=script,
            x=35,
            z=30,
            y_fx=16 * 4096,
            direction=DIR_DOWN,
            flag=LOCAL_FLAG,
        )
    )
    body = visibility(body, table, [(ARRIVAL, PLATFORM)], [(OPENING, ARRIVAL, script)])
    return body, patch_gen5_dialogue_table(text, messages)


LOWER, ISLANDS, MESPRIT, WALL = range(PLATFORM + 1, PLATFORM + 5)


def islands(archive, zone, events, body, text, table, *, zone_base):
    raw, messages = scene_data(archive, zone, range(2))
    uid = len(table["npcs"]) + 1

    def greet(sb):
        sb.actors_pause()
        movement_group(
            sb, raw, entry_offset(raw, 1) + 2, {128: uid, 255: ACTOR_UID_PLAYER}
        )
        sb.say(0, uid)
        sb.actor_move(
            uid, [walk_cmd(DIR_LEFT, 2), walk_cmd(DIR_DOWN, 2), face_cmd(DIR_LEFT)]
        )
        sb.actor_move(ACTOR_UID_PLAYER, [face_cmd(DIR_LEFT)])
        sb.actor_move_wait()
        sb.actor_delete(uid)
        sb.work_set_const(OPENING, ISLANDS)
        end(sb)

    def mesprit(sb):
        sb.actors_pause()
        sb.actor_new(12, 22, DIR_DOWN, uid + 1, ACTOR_BASE + 152)
        sb.say(1, uid + 1)
        movement_group(
            sb, raw, entry_offset(raw, 2) + 19, {129: uid + 1, 255: ACTOR_UID_PLAYER}
        )
        sb.actor_delete(uid + 1)
        sb.work_set_const(OPENING, MESPRIT)
        end(sb)

    body, script, _ = append_script_entry(body, mesprit)
    table["triggers"].append(
        make_trigger_record(
            scr_id=script, expected_val=ISLANDS, work_id=OPENING, x=15, z=23, y_px=16
        )
    )
    for z in (14, 23):
        for x, dx, direction, side in ((12, -1, 2, 2), (10, 1, 3, 1)):

            def cross(sb):
                sb.map_change_core(zone_base + WORLD + 1, x + 2 * dx, 1, z, direction)
                sb.halt()

            body, script, _ = append_script_entry(body, cross)
            table["bgs"].append(struct.pack("<4H3i", script, 0, side, 0, 11, z, 16))
    body = lift(body, table, ISLANDS, 40, 19, PLATFORM, zone_base + WORLD, 19, 44)
    body = lift(body, table, MESPRIT, 33, 10, WALL, zone_base + WORLD + 2, 18, 45)
    body, script, _ = append_script_entry(body, greet)
    table["npcs"].append(
        make_npc_record(
            uid=uid,
            obj_id=ACTOR_BASE + 138,
            scr_id=script,
            x=41,
            z=19,
            y_fx=16 * 4096,
            direction=DIR_DOWN,
            flag=LOCAL_FLAG,
        )
    )
    body = visibility(body, table, [(LOWER, ISLANDS)], [(OPENING, LOWER, script)])
    return body, patch_gen5_dialogue_table(text, messages)


def lift(body, table, stage, x, z, next_stage, destination, u, v):
    def travel(sb):
        sb.work_set_const(OPENING, next_stage)
        sb.map_change_warp(destination, u, v, DIR_UP)
        end(sb)

    body, script, _ = append_script_entry(body, travel)
    table["triggers"].append(
        make_trigger_record(
            scr_id=script, expected_val=stage, work_id=OPENING, x=x, z=z, y_px=16
        )
    )
    return body


def gaps(archive, layout, body, table, floor, zone):
    # Overlay 9 pairs the two impassable tiles between floating islands.
    w, _, chunks, _ = layout
    tiles = {}
    for j, k in enumerate(chunks):
        if k == 0xFFFFFFFF:
            continue
        for n, b in enumerate(archive.read(f"permissions/{k}.per")[::2]):
            if 0x5A <= b <= 0x5D:
                tiles[j % w * 32 + n % 32, j // w * 32 + n // 32] = b
    for (x, z), behavior in tiles.items():
        dx, dz = ((0, -1), (0, 1), (-1, 0), (1, 0))[behavior - 0x5A]
        if tiles.get((x + dx, z + dz)) != (behavior ^ 1):
            continue
        u, v = x + 2 * dx, z + 2 * dz
        height = floor(x - dx, z - dz)
        if height is None or floor(u, v) is None:
            continue

        def jump(sb):
            sb.map_change_core(zone, u, round(floor(u, v) / 16), v, behavior - 0x5A)
            sb.halt()

        body, script, _ = append_script_entry(body, jump)
        table["bgs"].append(
            struct.pack(
                "<4H3i",
                script,
                0,
                (0, 3, 2, 1)[behavior - 0x5A],
                0,
                x,
                z,
                round(height),
            )
        )
    return body


# Opposite pads for each Overlay 9 moving platform, including the two
# platforms which connect the upper islands to the original map.
RIDES = (
    ((18, 36), (18, 25)),
    ((18, 21), (18, 10)),
    ((20, 8), (32, 8)),
    ((41, 10), (41, 50)),
    ((36, 31), (48, 31)),
    ((20, 15), (32, 15)),
    ((36, 15), (48, 15)),
    ((50, 17), (50, 43)),
    ((48, 45), (36, 45)),
    ((48, 52), (28, 52)),
    ((34, 36), (34, 33)),
    ((13, 38), (16, 38)),
)
ABYSS = WALL + 1


HIGH_ISLANDS = 617


def split_islands(data, lands, matrices, locations, first):
    # B2F's upper layer sits between the native camera and the lower player.
    # Keep the same collision data and omit overhead props on the lower map.
    if len(data["zones"]) != HIGH_ISLANDS:
        raise ValueError("Unexpected Distortion World zone allocation")
    source = data["zones"][WORLD + 2]
    mid = source["matrix"]
    width, height, chunks, ids = locations[mid]
    lower = []
    for idx in ids:
        model, grid, props = maps.unpack_bw2_wb_chunk(lands[idx - first])
        objects = maps.unpack_bw2_props(props)
        visible = [o for o in objects if o["y"] != 124 * 4096]
        if len(visible) == len(objects):
            lower.append(idx)
            continue
        lower.append(first + len(lands))
        lands.append(
            maps.pack_bw2_wb_chunk(
                model, grid, maps.pack_bw2_props(visible), strip_embedded_tex=False
            )
        )
    data["zones"].append(source.copy())
    source["matrix"] = len(matrices)
    matrices.append(matrices[mid][:8] + struct.pack("<4I", *lower))
    locations.append((width, height, chunks, lower))


def upper(archive, zone, body, text, table, *, zone_base, floor, high):
    _, messages = scene_data(archive, zone, range(2))
    current = zone_base + WORLD + 2
    if not high:
        body = lift(body, table, WALL, 18, 45, MESPRIT, current - 1, 33, 10)
        body = lift(body, table, WALL, 50, 31, ABYSS, current + 1, 18, 10)

    for a, b in RIDES:
        for (x, z), (u, v) in ((a, b), (b, a)):
            height, landing = floor(x, z), floor(u, v)
            if any(y is None or round(y) not in (16, 144) for y in (height, landing)):
                raise ValueError(f"Missing platform on B2F at {(x, z)} or {(u, v)}")
            direction = (
                (DIR_RIGHT if u > x else DIR_LEFT)
                if u != x
                else (DIR_DOWN if v > z else DIR_UP)
            )

            if (round(height) == 144) != high:
                continue

            def ride(sb):
                sb.map_change_core(
                    zone_base + HIGH_ISLANDS if round(landing) == 144 else current,
                    u,
                    round(landing / 16),
                    v,
                    direction,
                )
                sb.halt()

            body, script, _ = append_script_entry(body, ride)
            table["triggers"].append(
                make_trigger_record(
                    scr_id=script,
                    expected_val=WALL,
                    work_id=OPENING,
                    x=x,
                    z=z,
                    y_px=round(height),
                )
            )

    # Overlay 9 rotates the wall. On the two native layers its ends are
    # separate landings, so keep the guide beside the crossing on each.
    start, finish = (15, 23) if high else (23, 15)
    uid = len(table["npcs"]) + 1
    z = 16 if high else 22
    direction = DIR_UP if high else DIR_DOWN

    def split(sb):
        sb.say(0, uid)
        sb.actor_move(uid, [walk_cmd(DIR_UP, 1), face_cmd(DIR_LEFT)])
        sb.actor_move_wait()
        sb.flag_set(CYNTHIA_SPLIT)

    def guide(sb):
        sb.actors_pause()
        sb.face_player()
        if not high:
            sb.flag_get(CYNTHIA_SPLIT)
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_EQ, "repeat")
            split(sb)
            sb.jump("done")
            sb.label("repeat")
        sb.say(1, uid)
        sb.label("done")
        end(sb)

    def wall(sb):
        if not high:
            sb.flag_get(CYNTHIA_SPLIT)
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_EQ, "cross")
            sb.actors_pause()
            split(sb)
            sb.actors_unpause()
            sb.label("cross")
        sb.map_change_core(
            current if high else zone_base + HIGH_ISLANDS,
            16,
            round(floor(16, finish) / 16),
            finish,
            DIR_RIGHT,
        )
        sb.halt()

    body, script, _ = append_script_entry(body, guide)
    table["npcs"].append(
        make_npc_record(
            uid=uid,
            obj_id=ACTOR_BASE + 138,
            scr_id=script,
            x=16,
            z=z,
            y_fx=round(floor(16, z)) * 4096,
            direction=direction,
        )
    )
    body, script, _ = append_script_entry(body, wall)
    table["bgs"].append(
        struct.pack("<4H3i", script, 0, 2, 0, 15, start, round(floor(16, start)))
    )
    return body, patch_gen5_dialogue_table(text, messages)


GENES = ABYSS + 1


def abyss(archive, zone, events, body, text, table, *, zone_base):
    raw, messages = scene_data(archive, zone, range(5))
    current = zone_base + WORLD + 3
    cyrus = len(table["npcs"]) + 1

    def explain(sb):
        sb.actors_pause()
        start = entry_offset(raw, 1)
        sb.player_get_pos()
        sb.work_cmp_const(0x8011, 20)
        sb.jump_if(CMP_NE, "near")
        movement_group(sb, raw, start + 6, {128: cyrus})
        sb.label("near")
        sb.actor_msg(0, cyrus)
        sb.yes_no(0x8020)
        sb.actor_msg_close()
        sb.work_cmp_const(0x8020, 0)
        sb.jump_if(CMP_NE, "no")
        sb.say(1, cyrus)
        sb.jump("genes")
        sb.label("no")
        sb.say(2, cyrus)
        sb.label("genes")
        sb.say(3, cyrus)
        sb.say(4, cyrus)
        sb.player_get_pos()
        sb.work_cmp_const(0x8011, 20)
        sb.jump_if(CMP_NE, "leave")
        movement_group(sb, raw, start + 56, {128: cyrus})
        sb.label("leave")
        sb.actor_delete(cyrus)
        sb.work_set_const(OPENING, GENES)
        end(sb)

    body, script, _ = append_script_entry(body, explain)
    table["npcs"].append(
        make_npc_record(
            uid=cyrus,
            obj_id=ACTOR_BASE + 120,
            scr_id=script,
            x=18,
            z=28,
            y_fx=16 * 4096,
            direction=DIR_UP,
            flag=LOCAL_FLAG,
        )
    )
    table["triggers"].append(
        make_trigger_record(
            scr_id=script, expected_val=ABYSS, work_id=OPENING, x=18, z=20, y_px=16
        )
    )
    body = visibility(body, table, [(ABYSS, GENES)])
    body = lift(body, table, ABYSS, 18, 10, WALL, current - 1, 50, 31)
    for z in (28, 39):
        for target, direction, side in ((8, DIR_LEFT, 2), (10, DIR_RIGHT, 1)):

            def cross(sb):
                sb.map_change_core(current, target, 1, z, direction)
                sb.halt()

            body, script, _ = append_script_entry(body, cross)
            table["bgs"].append(struct.pack("<4H3i", script, 0, side, 0, 9, z, 16))
    return body, patch_gen5_dialogue_table(text, messages)
