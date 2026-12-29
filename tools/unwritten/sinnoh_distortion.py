"""Lower Distortion World elevators and the two-floor lake guardian puzzle."""

import struct

from tools.story.cinematic_director import walk_cmd, face_cmd
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten import sinnoh_turnback
from tools.unwritten.kanto import (
    LOCAL_FLAG,
    MOV_JUMP_2_DOWN,
    WORK_LOCAL_SCENE,
    build_init,
    OP_WILD_BATTLE_END,
    OP_WILD_IS_VICTORY,
    OP_WILD_RESULT,
    WILD_RESULT_CAUGHT,
    WILD_RESULT_FAINTED,
)
from tools.unwritten.sinnoh_celestic import challenge
from tools.unwritten.sinnoh_chase import visibility
from tools.unwritten.sinnoh_actors import ACTOR_BASE, SCENE_ACTOR_BASE
from tools.unwritten.sinnoh_coronet import GENES, lift, flyby
from tools.unwritten.sinnoh_items import SHADOW_FLAGS
from tools.unwritten.sinnoh_oreburgh import scene_data, actor
from tools.unwritten.sinnoh_twinleaf import OPENING, movement_group
from tools.unwritten.field_events import entry_offset
from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_PORTAL_STAGE
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    CMP_EQ,
    CMP_NE,
    DIR_UP,
    DIR_DOWN,
    DIR_LEFT,
    DIR_RIGHT,
    make_npc_record,
    make_trigger_record,
)

BOULDERS, PITS, DEPTHS = 579, 580, 581
MOV_JUMP_2_UP = 0x38
WATERFALL_LANDING = (47, 42)
RELEASED = GENES + 1
GUIDED = 0x4589
FALLEN = 0x4577
SOLVED = FALLEN + 3
# Left, right and north. Each rock falls into a different B6F lane.
ROCKS = (
    (18, 34, DIR_RIGHT, 19, 30, 12, 29, 152, 0),
    (41, 33, DIR_LEFT, 42, 29, 40, 30, 153, 2),
    (29, 22, DIR_DOWN, 30, 18, 29, 22, 151, 1),
)
ELEVATORS = (
    ((576, 32, 41), (577, 22, 28)),
    ((576, 48, 49), (577, 38, 36)),
    ((576, 49, 22), (579, 39, 9)),
    ((577, 21, 43), (579, 21, 43)),
    ((579, 30, 33), (580, 31, 29)),
)


def connect(index, body, table, zone_base):
    for a, b in ELEVATORS:
        for (origin, x, z), (dest, u, v) in ((a, b), (b, a)):
            if origin == index:
                body = lift(body, table, GENES, x, z, GENES, zone_base + dest, u, v)
    if index == 577:
        for flag, x, z, height, direction in (
            (SHADOW_FLAGS[0], 8, 23, 1, DIR_DOWN),
            (SHADOW_FLAGS[1], 41, 22, 2, DIR_RIGHT),
        ):

            def shadow(sb):
                sb.flag_get(flag)
                sb.work_cmp_const(0x8010, 1)
                sb.jump_if(CMP_EQ, "seen")
                sb.actors_pause()
                flyby(
                    sb,
                    x - 8 if direction == DIR_RIGHT else x,
                    z - 8 if direction == DIR_DOWN else z,
                    direction,
                )
                sb.actor_move_wait()
                sb.actor_delete(SCENE_ACTOR_BASE)
                sb.flag_set(flag)
                sb.actors_unpause()
                sb.label("seen")
                sb.halt()

            body, script, _ = append_script_entry(body, shadow)
            table["triggers"].append(
                make_trigger_record(
                    scr_id=script,
                    expected_val=GENES,
                    work_id=OPENING,
                    x=x,
                    z=z,
                    height=height,
                    y_px=16,
                )
            )

        def waterfall(sb):
            x, z = WATERFALL_LANDING
            sb.map_change_warp(zone_base + BOULDERS, x, z, DIR_UP)
            sb.halt()

        body, script, _ = append_script_entry(body, waterfall)
        for z in (22, 23):
            table["bgs"].append(struct.pack("<4H3i", script, 0, 1, 0, 49, z, 16))
    return body


def sprite(table, gfx, x, z, script, flag, *, direction=DIR_DOWN):
    table["npcs"].append(
        make_npc_record(
            uid=len(table["npcs"]) + 1,
            obj_id=ACTOR_BASE + gfx,
            scr_id=script,
            x=x,
            z=z,
            y_fx=16 * 4096,
            direction=direction,
            flag=flag,
        )
    )


def strength(sb):
    sb.actors_pause()
    sb.emit(struct.pack("<4H", 0xB8, 423, 1, 0x8010))
    sb.work_cmp_const(0x8010, 1)
    sb.jump_if(CMP_EQ, "push")
    sb.narrate(100)
    sb.jump("done")
    sb.label("push")
    sb.player_get_dir()


def boulders(archive, zone, events, body, text, table):
    messages = {
        100: "A Pokémon could move this boulder\nwith Strength.",
        101: "Push the boulder toward the pit.",
        102: "The boulder fell to the floor below!",
    }
    for n, (x, z, direction, *_) in enumerate(ROCKS):
        uid = len(table["npcs"]) + 1

        def push(sb):
            strength(sb)
            sb.work_cmp_const(0x8010, direction)
            sb.jump_if(CMP_NE, "wrong")
            sb.actor_delete(uid)
            sb.flag_set(FALLEN + n)
            sb.narrate(102)
            sb.jump("done")
            sb.label("wrong")
            sb.narrate(101)
            sb.label("done")
            end(sb)

        body, script, _ = append_script_entry(body, push)
        sprite(table, 84, x, z, script, FALLEN + n)

    return body, patch_gen5_dialogue_table(text, messages)


def pits(archive, zone, events, body, text, table, *, zone_base):
    _, messages = scene_data(archive, zone, range(7))
    messages[100] = "A Pokémon could move this boulder\nwith Strength."
    messages[101] = "The boulder won't move that way."
    messages[102] = "The boulder settled into the pit."
    for n, (_, _, _, x, z, u, v, gfx, line) in enumerate(ROCKS):
        uid = len(table["npcs"]) + 1
        # Uxie's rock travels south before turning west. The other
        # two travel west before turning toward the pit.
        vertical = DIR_UP if v < z else DIR_DOWN
        horizontal_steps = [DIR_LEFT] * (x - u)
        vertical_steps = [vertical] * abs(v - z)
        steps = (
            vertical_steps + horizontal_steps
            if n == 2
            else horizontal_steps + vertical_steps
        )

        def push(sb):
            strength(sb)
            sb.player_get_dir(0x8012)
            sb.player_get_pos()
            bx, bz = x, z
            for i, direction in enumerate(steps):
                dx, dz = {DIR_LEFT: (-1, 0), DIR_UP: (0, -1), DIR_DOWN: (0, 1)}[
                    direction
                ]
                for var, value in (
                    (0x8012, direction),
                    (0x8010, bx - dx),
                    (0x8011, bz - dz),
                ):
                    sb.work_cmp_const(var, value)
                    sb.jump_if(CMP_NE, f"next{i}")
                if i == len(steps) - 1:
                    sb.jump("filled")
                else:
                    sb.actor_move(uid, [walk_cmd(direction, 1)])
                    sb.actor_move_wait()
                    sb.jump("done")
                sb.label(f"next{i}")
                bx += dx
                bz += dz
            sb.jump("wrong")
            sb.label("filled")
            sb.actor_delete(uid)
            sb.flag_set(SOLVED + n)
            sb.narrate(102)
            sb.say(line, uid + 1)
            sb.actor_delete(uid + 1)
            sb.jump("done")
            sb.label("wrong")
            sb.narrate(101)
            sb.label("done")
            end(sb)

        body, script, _ = append_script_entry(body, push)
        sprite(table, 84, x, z, script, LOCAL_FLAG + n)

        def cry(sb):
            sb.actors_pause()
            sb.say(line, uid + 1)
            end(sb)

        body, script, _ = append_script_entry(body, cry)
        sprite(table, gfx, *((12, 26), (40, 33), (26, 22))[n], script, SOLVED + n)
    cynthia = len(table["npcs"]) + 1

    def guide(sb):
        sb.actors_pause()
        sb.face_player()
        for n in range(3):
            sb.flag_get(SOLVED + n)
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_EQ, "hint")
        sb.say(4, cynthia)
        sb.actor_move(
            cynthia,
            [
                walk_cmd(DIR_DOWN, 1),
                (MOV_JUMP_2_DOWN, 1),
                walk_cmd(DIR_DOWN, 1),
                walk_cmd(DIR_LEFT, 1),
                face_cmd(DIR_RIGHT),
            ],
        )
        sb.actor_move_wait()
        sb.work_set_const(OPENING, RELEASED)
        sb.actor_delete(cynthia)
        sb.flag_reset(LOCAL_FLAG + 4)
        sb.actor_add(cynthia + 1)
        sb.jump("done")
        sb.label("hint")
        sb.say(3, cynthia)
        sb.label("done")
        end(sb)

    def intuition(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(5, cynthia + 1)
        end(sb)

    body, script, _ = append_script_entry(body, guide)
    sprite(table, 138, 29, 42, script, LOCAL_FLAG + 3)
    body, script, _ = append_script_entry(body, intuition)
    sprite(table, 138, 28, 46, script, LOCAL_FLAG + 4, direction=DIR_RIGHT)
    for z, direction, jump in (
        (43, DIR_DOWN, MOV_JUMP_2_DOWN),
        (45, DIR_UP, MOV_JUMP_2_UP),
    ):

        def cross(sb):
            sb.player_get_dir()
            sb.work_cmp_const(0x8010, direction)
            sb.jump_if(CMP_NE, "landed")
            sb.actors_pause()
            sb.actor_move(ACTOR_UID_PLAYER, [(jump, 1)])
            sb.actor_move_wait()
            sb.actors_unpause()
            sb.label("landed")
            sb.halt()

        body, script, _ = append_script_entry(body, cross)
        table["triggers"].append(
            make_trigger_record(
                scr_id=script,
                expected_val=RELEASED,
                work_id=OPENING,
                x=29,
                z=z,
                y_px=16,
            )
        )
    body = lift(body, table, RELEASED, 29, 48, RELEASED, zone_base + DEPTHS, 11, 54)

    def init(sb):
        sb.flag_set(LOCAL_FLAG + 3)
        sb.flag_set(LOCAL_FLAG + 4)
        sb.work_cmp_const(OPENING, GENES)
        sb.jump_if(CMP_NE, "moved")
        sb.flag_reset(LOCAL_FLAG + 3)
        sb.jump("rocks")
        sb.label("moved")
        sb.flag_reset(LOCAL_FLAG + 4)
        sb.label("rocks")
        for n in range(3):
            sb.flag_set(LOCAL_FLAG + n)
            sb.flag_get(FALLEN + n)
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_EQ, f"skip{n}")
            sb.flag_get(SOLVED + n)
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_NE, f"skip{n}")
            sb.flag_reset(LOCAL_FLAG + n)
            sb.label(f"skip{n}")
        sb.halt()

    body, script, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, script)], [])
    return body, patch_gen5_dialogue_table(text, messages)


GIRATINA, SPRING = 582, 267
DEFEATED, PORTAL, RETURN, ROWAN = range(RELEASED + 1, RELEASED + 5)


def depths(archive, zone, events, body, text, table, *, zone_base, trainers):
    _, messages = scene_data(archive, zone, range(12))
    cynthia = len(table["npcs"]) + 1
    cyrus = cynthia + 1

    def setup(sb):
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        sb.work_cmp_const(OPENING, RELEASED)
        sb.jump_if(CMP_NE, "ready")
        sb.flag_get(GUIDED)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "ready")
        sb.work_set_const(WORK_LOCAL_SCENE, 1)
        sb.label("ready")

    def ahead(sb):
        sb.actors_pause()
        sb.player_get_pos()
        sb.work_cmp_const(0x8011, 54)
        sb.jump_if(CMP_NE, "skip")
        sb.actor_set_gpos(cynthia, 11, 1, 53, DIR_DOWN)
        sb.say(0, cynthia)
        sb.actor_move(
            cynthia, [walk_cmd(DIR_UP, 10), walk_cmd(DIR_LEFT, 1), walk_cmd(DIR_UP, 1)]
        )
        sb.actor_move_wait()
        sb.label("skip")
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        sb.flag_set(GUIDED)
        end(sb)

    def confront(sb):
        sb.actors_pause()
        sb.say(1, cynthia)
        sb.actor_move(cyrus, [walk_cmd(DIR_DOWN, 4), face_cmd(DIR_LEFT)])
        sb.actor_move_wait()
        sb.say(4, cyrus)
        sb.say(2, cynthia)
        sb.say(3, cynthia)
        sb.say(5, cyrus)
        challenge(sb, trainers[404 + 2999])
        sb.say(6, cyrus)
        sb.actor_delete(cyrus)
        sb.say(7, cynthia)
        sb.party_heal()
        sb.narrate(8)
        sb.say(9, cynthia)
        sb.actor_move(
            cynthia,
            [
                walk_cmd(DIR_RIGHT, 1),
                walk_cmd(DIR_UP, 6),
                walk_cmd(DIR_RIGHT, 4),
                walk_cmd(DIR_DOWN, 1),
                face_cmd(DIR_UP),
            ],
        )
        sb.actor_move_wait()
        sb.player_get_pos()
        for x, direction in ((10, DIR_RIGHT), (12, DIR_LEFT)):
            sb.work_cmp_const(0x8010, x)
            sb.jump_if(CMP_NE, f"skip{x}")
            sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(direction, 1)])
            sb.actor_move_wait()
            sb.label(f"skip{x}")
        for z in range(39, 45):
            sb.work_cmp_const(0x8011, z)
            sb.jump_if(CMP_NE, f"skip{z}")
            sb.actor_move(
                ACTOR_UID_PLAYER,
                [walk_cmd(DIR_UP, z - 36), walk_cmd(DIR_RIGHT, 4), face_cmd(DIR_DOWN)],
            )
            sb.actor_move_wait()
            sb.jump("explain")
            sb.label(f"skip{z}")
        sb.label("explain")
        sb.say(10, cynthia)
        sb.work_set_const(OPENING, DEFEATED)
        sb.actor_delete(cynthia)
        sb.flag_reset(LOCAL_FLAG + 2)
        sb.actor_add(cynthia + 2)
        sb.jump("done")
        sb.label("lost")
        sb.actor_set_gpos(cyrus, 11, 1, 38, DIR_DOWN)
        sb.party_heal()
        sb.label("done")
        end(sb)

    def guide(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(3, cynthia)
        end(sb)

    def bond(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(11, cynthia + 2)
        end(sb)

    def enter(sb):
        sb.map_change_core(zone_base + GIRATINA, 15, 1, 25, DIR_UP)
        sb.halt()

    body, script, _ = append_script_entry(body, guide)
    sprite(table, 138, 10, 42, script, LOCAL_FLAG + 1)
    body, script, _ = append_script_entry(body, confront)
    sprite(table, 120, 11, 38, script, LOCAL_FLAG)
    confrontation = script
    body, script, _ = append_script_entry(body, bond)
    sprite(table, 138, 15, 37, script, LOCAL_FLAG + 2, direction=DIR_UP)
    table["triggers"].append(
        make_trigger_record(
            scr_id=confrontation,
            expected_val=RELEASED,
            work_id=OPENING,
            x=10,
            z=44,
            width=3,
            y_px=16,
        )
    )
    body, script, _ = append_script_entry(body, enter)
    table["triggers"].append(
        make_trigger_record(
            scr_id=script, expected_val=DEFEATED, work_id=OPENING, x=15, z=25, y_px=16
        )
    )
    body, entry, _ = append_script_entry(body, ahead)
    body = visibility(
        body,
        table,
        [(RELEASED, DEFEATED), (RELEASED, DEFEATED), (DEFEATED, PORTAL)],
        scenes=[(WORK_LOCAL_SCENE, 1, entry)],
        setup=setup,
    )
    return body, patch_gen5_dialogue_table(text, messages)


def giratina(archive, zone, events, body, text, table, *, zone_base):
    if PORTAL != UNWRITTEN_SINNOH_PORTAL_STAGE:
        raise ValueError("Giratina exit and native map replacement disagree")
    raw, messages = scene_data(archive, zone, range(15))
    messages[15] = "High above Mt. Coronet, a second\nportal opens at Spear Pillar.[PAGE]Through it you see the snowy floor\nof the Sinjoh Ruins."
    uid = len(table["npcs"]) + 1
    cynthia, cyrus = SCENE_ACTOR_BASE, SCENE_ACTOR_BASE + 1
    start = entry_offset(raw, 4)
    cast = {129: cynthia, 130: cyrus, 255: ACTOR_UID_PLAYER}
    result = 0x8015

    def cry(sb):
        sb.actors_pause()
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        sb.say(0, uid)
        end(sb)

    def arrival(sb):
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        sb.work_cmp_const(OPENING, DEFEATED)
        sb.jump_if(CMP_NE, "skip")
        sb.work_set_const(WORK_LOCAL_SCENE, 1)
        sb.label("skip")

    def encounter(sb):
        sb.actors_pause()
        sb.narrate(1)
        sb.say(2, uid)
        sb.emit(struct.pack("<5H", 0x297, 487, 47, 1, 1))
        sb.emit(struct.pack("<2H", OP_WILD_IS_VICTORY, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "lost")
        sb.emit(struct.pack("<2H", OP_WILD_RESULT, result))
        sb.work_cmp_const(result, WILD_RESULT_CAUGHT)
        sb.jump_if(CMP_EQ, "won")
        sb.work_cmp_const(result, WILD_RESULT_FAINTED)
        sb.jump_if(CMP_NE, "lost")
        sb.label("won")
        sb.actor_delete(uid)
        sb.emit(struct.pack("<H", OP_WILD_BATTLE_END))
        sb.work_set_const(OPENING, PORTAL)
        # Overlay 9 jumps between pads. Keep the cast on the native walkway.
        sb.actor_new(15, 23, DIR_UP, cynthia, ACTOR_BASE + 138)
        sb.actor_move(cynthia, [walk_cmd(DIR_UP, 1), (MOV_JUMP_2_UP, 1)])
        sb.actor_move_wait()
        sb.say(3, cynthia)
        sb.actor_new(15, 23, DIR_UP, cyrus, ACTOR_BASE + 120)
        sb.work_cmp_const(result, WILD_RESULT_CAUGHT)
        sb.jump_if(CMP_EQ, "caught")
        sb.say(4, cyrus)
        sb.jump("return")
        sb.label("caught")
        sb.work_set_const(sinnoh_turnback.CAUGHT, sinnoh_turnback.ORIGINAL)
        sb.say(5, cyrus)
        sb.label("return")
        sb.camera_take_control()
        sb.camera_pan(15, 21, y_fx=16 * 4096, frames=30, wait=False)
        movement_group(sb, raw, start + 238, cast)
        for line, speaker in ((7, cyrus), (8, cynthia), (9, cyrus), (10, cyrus)):
            sb.say(line, speaker)
        sb.actor_move(cyrus, [(MOV_JUMP_2_DOWN, 1), walk_cmd(DIR_DOWN, 3)])
        sb.actor_move_wait()
        sb.actor_delete(cyrus)
        sb.camera_release(30)
        sb.say(11, cynthia)
        movement_group(sb, raw, start + 299, cast)
        sb.say(12, cynthia)
        sb.narrate(15)
        sb.finish_all()
        sb.map_change_warp(zone_base + GIRATINA, 15, 17, DIR_UP)
        sb.jump("done")
        sb.label("lost")
        sb.emit(struct.pack("<H", OP_WILD_BATTLE_END))
        sb.party_heal()
        sb.label("done")
        end(sb)

    def home(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(12, uid + 1)
        end(sb)

    def portal(sb):
        sb.actors_pause()
        sb.work_cmp_const(OPENING, PORTAL)
        sb.jump_if(CMP_NE, "wait")
        sb.confirm(13, "wait")
        sb.narrate(14)
        sb.work_set_const(OPENING, RETURN)
        sb.finish_all()
        sb.map_change_warp(zone_base + SPRING, 32, 17, DIR_LEFT)
        end(sb)
        sb.label("wait")
        end(sb)

    body, script, _ = append_script_entry(body, encounter)
    sprite(table, 230, 15, 16, script, LOCAL_FLAG)
    table["triggers"].append(
        make_trigger_record(
            scr_id=script, expected_val=DEFEATED, work_id=OPENING, x=15, z=18, y_px=16
        )
    )
    body, script, _ = append_script_entry(body, cry)
    table["triggers"].append(
        make_trigger_record(
            scr_id=script, expected_val=1, work_id=WORK_LOCAL_SCENE, x=15, z=21, y_px=16
        )
    )
    body, script, _ = append_script_entry(body, home)
    sprite(table, 138, 15, 18, script, LOCAL_FLAG + 1, direction=DIR_UP)
    body, script, _ = append_script_entry(body, portal)
    table["bgs"].append(struct.pack("<4H3i", script, 0, 0, 0, 15, 16, 16))
    body = visibility(
        body, table, [(DEFEATED, PORTAL), (PORTAL, RETURN)], setup=arrival
    )
    return body, patch_gen5_dialogue_table(text, messages)


def spring(archive, zone, events, body, text, table):
    from tools.unwritten.sinnoh_actors import ACTOR_BASE
    from tools.unwritten.sinnoh_events import encounter as wild_encounter
    from tools.unwritten.story_scripts import CMP_LT, make_npc_record
    from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_CHAMPION_STAGE, UNWRITTEN_SINNOH_ENAMORUS_WORK

    _, messages = scene_data(archive, zone, range(4))
    uid = len(table["npcs"]) + 1

    def home(sb):
        sb.work_cmp_const(OPENING, ROWAN)
        sb.jump_if(CMP_EQ, "again")
        for line in range(3):
            sb.say(line, uid)
        sb.work_set_const(OPENING, ROWAN)
        sb.jump("done")
        sb.label("again")
        sb.say(3, uid)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, home)
    actor(table, events, 0, script, 32, LOCAL_FLAG)

    shrine_uid = len(table["npcs"]) + 1
    first = max(10, struct.unpack_from("<H", text, 2)[0])
    messages[first] = "A warm spring breeze swirls over the\nmire. Challenge Enamorus?"
    messages[first + 1] = "Enamorus descended on the spring wind!"
    messages[first + 2] = "A gentle breeze lingers by the spring.\nReturn as Sinnoh Champion."

    def enamorus(sb):
        sb.actors_pause()
        sb.work_cmp_const(OPENING, UNWRITTEN_SINNOH_CHAMPION_STAGE)
        sb.jump_if(CMP_LT, "locked")
        sb.confirm(first, "cancel")
        sb.narrate(first + 1)
        wild_encounter(sb, 1030, 70, UNWRITTEN_SINNOH_ENAMORUS_WORK, shrine_uid)
        sb.label("locked")
        sb.narrate(first + 2)
        sb.label("cancel")
        end(sb)

    def setup_enamorus(sb):
        sb.flag_reset(LOCAL_FLAG + 1)
        sb.work_cmp_const(UNWRITTEN_SINNOH_ENAMORUS_WORK, 1)
        sb.jump_if(CMP_NE, "keep_enamorus")
        sb.flag_set(LOCAL_FLAG + 1)
        sb.label("keep_enamorus")

    body, shrine_scr, _ = append_script_entry(body, enamorus)
    table["npcs"].append(
        make_npc_record(
            uid=shrine_uid,
            obj_id=ACTOR_BASE + 87,
            scr_id=shrine_scr,
            x=33,
            z=18,
            direction=DIR_DOWN,
            y_fx=32 * 4096,
            flag=LOCAL_FLAG + 1,
        )
    )
    body = visibility(
        body, table, [(RETURN, ROWAN + 1)], [(OPENING, RETURN, script)], setup=setup_enamorus
    )
    return body, patch_gen5_dialogue_table(text, messages)
