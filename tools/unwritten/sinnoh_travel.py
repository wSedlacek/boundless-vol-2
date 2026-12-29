"""Act III Sinjoh Ruins crossing and local PC terminals."""

import struct

from tools.story.cinematic_director import OP_FADE_OUT_BLACK_Q, OP_FADE_WAIT, face_cmd, walk_cmd
from tools.unwritten.kanto import (
    WORK_LOCAL_SCENE,
    LOCAL_FLAG,
    build_init,
    parse_init,
    BOX_MODE_MOVE_POKEMON,
    OP_CALL_PC,
    OP_PARTY_COUNT,
    SE_PC_ON,
    parse_entity_table,
    build_entity_table,
)
from tools.unwritten.sinnoh_actors import ACTOR_BASE, RETURN_RIFT, SCENE_ACTOR_BASE
from tools.unwritten.sinnoh_twinleaf import BEDROOM, OPENING, TWINLEAF
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry, wrap_script_entry
from tools.unwritten.story_scripts import (
    CMP_GE,
    CMP_LT,
    DIR_DOWN,
    DIR_LEFT,
    DIR_UP,
    ACTOR_UID_PLAYER,
    STAGE_ACT3_JOHTO,
    UNWRITTEN_WORK_CAMPAIGN_STAGE,
    UNWRITTEN_WORK_STORY_ACTION as ACTION,
    CMP_EQ,
    CMP_NE,
    _append_texts,
    make_npc_record,
    make_trigger_record,
)
from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_CHAMPION_STAGE, UNWRITTEN_SINNOH_PORTAL_STAGE

SINJOH = 1242
RUINS_X, RUINS_Z = 45, 42
PORTAL_X, PORTAL_Z = 44, 45
SE_GUST, SE_HURRICANE, SE_BODY_SLAM = 0x6A6, 0x77F, 0x6A9
REUNITE, PC_LOCKED = 0x2D9, 0x2DA


def sinjoh(rom, headers, base, pak):
    from tools.unwritten.sinnoh_coronet import PILLAR

    header = pak.ZONE_STRUCT.unpack_from(headers, SINJOH * pak.ZONE_STRUCT.size)
    script, text, entity = header[4], header[6], header[12]
    if (script, text, entity) != (1767, 915, 855):
        raise ValueError("Unexpected Sinjoh Ruins")
    scripts, texts, entities = (
        pak.load_narc(rom, path) for path in ("a/0/5/6", "a/0/0/3", "a/1/2/6")
    )
    table = parse_entity_table(entities[entity])
    if parse_init(table["trailer"]) != ([], []) or header[5] != 1768:
        raise ValueError("Unexpected Sinjoh snowfield initialization")
    texts[text], (full, offer, resume) = _append_texts(
        texts[text],
        (
            "Remove any held Mail and make room\nfor your team in the PC first.",
            "Through the opening you can see\nSpear Pillar. Step through?",
            "Return to Twinleaf Town?",
        ),
    )

    def init(sb):
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        sb.flag_set(LOCAL_FLAG + 1)
        sb.work_cmp_const(UNWRITTEN_WORK_CAMPAIGN_STAGE, STAGE_ACT3_JOHTO)
        sb.jump_if(CMP_LT, "done")
        sb.work_cmp_const(OPENING, UNWRITTEN_SINNOH_PORTAL_STAGE)
        sb.jump_if(CMP_GE, "portal")
        sb.work_set_const(WORK_LOCAL_SCENE, 1)
        sb.jump("done")
        sb.label("portal")
        sb.flag_reset(LOCAL_FLAG + 1)
        sb.label("done")
        sb.halt()

    def cross(sb):
        sb.actors_pause()
        sb.work_cmp_const(OPENING, UNWRITTEN_SINNOH_PORTAL_STAGE)
        sb.jump_if(CMP_GE, "summit")
        # An older save may have taken the flight home before choosing a starter.
        sb.work_cmp_const(OPENING, 0)
        sb.jump_if(CMP_NE, "resume")
        sb.work_set_const(ACTION, 0x156)
        sb.work_cmp_const(ACTION, 1)
        sb.jump_if(CMP_NE, "full")
        sb.follower_recall(wait_frames=0)
        sb.bgm_silence()
        sb.work_set_const(ACTION, 0x2DB)
        sb.se_play(SE_GUST)
        sb.actor_move(ACTOR_UID_PLAYER, [face_cmd(DIR_UP)])
        sb.camera_take_control()
        sb.camera_pan(RUINS_X, RUINS_Z - 1, y_fx=2 * 4096, distance=200 * 4096, frames=18, wait=False)
        sb.dim(0, 4)
        sb.camera_wait()
        sb.pokemon_cry(487, 1, wait=False)
        sb.sleep(41)
        sb.camera_pan(RUINS_X, RUINS_Z - 1, y_fx=6 * 4096, distance=165 * 4096, frames=36, wait=False)
        sb.dim(4, 0)
        sb.sleep(20)
        sb.se_play(SE_HURRICANE)
        sb.camera_wait()
        sb.camera_pan(RUINS_X, RUINS_Z + 0.25, y_fx=-4 * 4096, distance=75 * 4096, frames=10, wait=False)
        sb.sleep(5)
        sb.se_play(SE_BODY_SLAM)
        sb.camera_wait()
        sb.sleep(2)
        sb.emit(struct.pack("<2H", OP_FADE_OUT_BLACK_Q, OP_FADE_WAIT))
        sb.se_stop()
        sb.camera_release(1)
        sb.map_change_warp(base + BEDROOM, 9, 9, DIR_DOWN)
        end(sb)
        sb.label("resume")
        sb.confirm(resume, "back")
        sb.map_change_warp(base + BEDROOM, 4, 6, DIR_DOWN)
        end(sb)
        sb.label("summit")
        sb.confirm(offer, "done")
        sb.actors_unpause()
        sb.map_change_core(base + PILLAR, 31, 3, 35, DIR_LEFT)
        sb.halt()
        sb.label("full")
        sb.narrate(full)
        sb.label("back")
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_DOWN)])
        sb.actor_move_wait()
        sb.label("done")
        end(sb)

    scripts[script], setup, _ = append_script_entry(scripts[script], init)
    scripts[header[5]] = table["trailer"] = build_init([(2, setup)], [])
    scripts[script], entry, _ = append_script_entry(scripts[script], cross)
    table["triggers"].append(
        make_trigger_record(
            scr_id=entry,
            expected_val=1,
            work_id=WORK_LOCAL_SCENE,
            x=RUINS_X,
            z=RUINS_Z,
            y_px=(-16 & 0xFFFF),
        )
    )
    table["npcs"].append(
        make_npc_record(
            uid=41,
            obj_id=ACTOR_BASE + RETURN_RIFT,
            scr_id=entry,
            flag=LOCAL_FLAG + 1,
            x=PORTAL_X,
            z=PORTAL_Z,
            y_fx=-16 * 4096,
        )
    )
    entities[entity] = build_entity_table(table)
    pak.save_narc(rom, "a/0/5/6", scripts)
    pak.save_narc(rom, "a/0/0/3", texts)
    pak.save_narc(rom, "a/1/2/6", entities)


def summit(body, text, table):
    text, (offer, reunited) = _append_texts(
        text,
        (
            "Snow blows in from the Sinjoh Ruins.\nStep through the portal?",
            "Your two teams are together again!\nAnyone who couldn’t fit is in the PC.[PAGE]You can use your Boxes on either\nside of the portal.",
        ),
    )
    flag = LOCAL_FLAG + 7

    def init(sb):
        sb.flag_set(flag)
        sb.work_cmp_const(OPENING, UNWRITTEN_SINNOH_PORTAL_STAGE)
        sb.jump_if(CMP_LT, "done")
        sb.flag_reset(flag)
        sb.label("done")

    def cross(sb):
        sb.actors_pause()
        sb.confirm(offer, "done")
        sb.work_set_const(ACTION, REUNITE)
        sb.work_cmp_const(ACTION, 0)
        sb.jump_if(CMP_EQ, "done")
        sb.work_cmp_const(ACTION, 2)
        sb.jump_if(CMP_NE, "travel")
        sb.narrate(reunited)
        sb.label("travel")
        sb.flash_white()
        sb.map_change_warp(SINJOH, PORTAL_X + 1, PORTAL_Z, DIR_LEFT)
        sb.label("done")
        end(sb)

    rows, scenes = parse_init(table["trailer"])
    previous = [entry for kind, entry in rows if kind == 2]
    if previous:

        def wrap(sb, old):
            init(sb)
            sb.jump_abs(old)

        body, _ = wrap_script_entry(body, previous[0], wrap)
    else:

        def setup(sb):
            init(sb)
            sb.halt()

        body, entry, _ = append_script_entry(body, setup)
        table["trailer"] = build_init([*rows, (2, entry)], scenes)
    body, entry, _ = append_script_entry(body, cross)
    table["npcs"].append(
        make_npc_record(
            uid=SCENE_ACTOR_BASE - 1,
            obj_id=ACTOR_BASE + RETURN_RIFT,
            scr_id=entry,
            x=30,
            z=35,
            y_fx=48 * 4096,
            flag=flag,
        )
    )
    return body, text


def center_pc(body, text, table, position):
    text, (locked, offer, confirm, stored, full, item, last) = _append_texts(
        text,
        (
            "Your Boxes will open when you go\nhome through Spear Pillar.",
            "Your party is full. Send one Pokémon\nto storage until you go home?",
            "Store \uf000\u0100\u0001\u0000 until you\nreturn to the Sinjoh Ruins?",
            "Your Pokémon was sent to storage.",
            "There’s no room in storage.",
            "Please take the held item first.",
            "You need another Pokémon\nthat can battle.",
        ),
    )

    text, (boxes, records, cancel) = _append_texts(
        text, ("Pokémon Boxes", "Hall of Fame", "Cancel")
    )

    def access(sb):
        sb.actors_pause()
        sb.work_set_const(ACTION, PC_LOCKED)
        sb.work_cmp_const(ACTION, 0)
        sb.jump_if(CMP_EQ, "open")
        result, member = 0x8010, 0x8011
        sb.emit(struct.pack("<3H", OP_PARTY_COUNT, result, 0))
        sb.work_cmp_const(result, 6)
        sb.jump_if(CMP_NE, "locked")
        sb.confirm(offer, "done")
        sb.emit(struct.pack("<5H", 0x107, 0, result, member, 0))
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_EQ, "done")
        sb.emit(struct.pack("<HBH", 0x54, 0, member))
        sb.confirm(confirm, "done")
        for i in range(6):
            sb.work_cmp_const(member, i)
            sb.jump_if(CMP_NE, f"next{i}")
            sb.work_set_const(ACTION, 0x157 + i)
            sb.jump("status")
            sb.label(f"next{i}")
        sb.jump("done")
        sb.label("status")
        for code, line in enumerate((full, stored, item, last)):
            sb.work_cmp_const(ACTION, code)
            sb.jump_if(CMP_NE, f"status{code}")
            sb.narrate(line)
            sb.jump("done")
            sb.label(f"status{code}")
        sb.label("locked")
        sb.narrate(locked)
        sb.label("done")
        end(sb)
        sb.label("open")
        sb.se_play(SE_PC_ON)
        sb.work_cmp_const(OPENING, UNWRITTEN_SINNOH_CHAMPION_STAGE)
        sb.jump_if(CMP_LT, "boxes")
        sb.work_set_const(ACTION, 0x15E)
        sb.work_cmp_const(ACTION, 1)
        sb.jump_if(CMP_LT, "boxes")
        sb.list_menu_top_right(cancellable=1)
        for value, label in enumerate((boxes, records, cancel)):
            sb.list_menu_add(label, value)
        sb.list_menu_show()
        sb.work_cmp_const(0x8020, 0)
        sb.jump_if(CMP_EQ, "boxes")
        sb.work_cmp_const(0x8020, 1)
        sb.jump_if(CMP_NE, "done")
        sb.emit(struct.pack("<3H", 0x14D, 1, result))
        end(sb)
        sb.label("boxes")
        sb.emit(struct.pack("<3H", OP_CALL_PC, 0x8010, BOX_MODE_MOVE_POKEMON))
        end(sb)

    body, entry, _ = append_script_entry(body, access)
    table["bgs"].append(struct.pack("<4H3i", entry, 0, 0, 0, *position, 0))
    return body, text


# Persisted bit order in unwritten_sinnoh_discover.
DESTINATIONS = (
    411,
    418,
    3,
    45,
    426,
    65,
    86,
    433,
    132,
    120,
    442,
    33,
    165,
    150,
    172,
    188,
    450,
    457,
)


def field_moves(archive):
    from tools.unwritten import sinnoh_poffins
    from tools.unwritten.base_lib import patch_gen5_dialogue_table
    from tools.unwritten.kanto import _empty_text_bank

    from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_BADGE_STAGES

    labels = {
        20: "You need the Relic Badge to use Defog.",
        21: "The fog cleared away!",
    }

    def defog(sb):
        sb.actors_pause()
        sb.work_cmp_const(OPENING, UNWRITTEN_SINNOH_BADGE_STAGES[2])
        sb.jump_if(CMP_GE, "clear")
        sb.narrate(20)
        end(sb)
        sb.label("clear")
        sb.emit(struct.pack("<3H", 0x136, 0, 0))
        sb.narrate(21)
        end(sb)

    body, _, _ = append_script_entry(struct.pack("<H", 0xFD13), defog)
    labels.update(sinnoh_poffins.case_messages(archive))
    body, _, _ = append_script_entry(body, sinnoh_poffins.feed)
    from tools.unwritten import sinnoh_marsh

    labels[22] = "Ding-dong! The Safari Game is over!\nThank you for playing."
    body, _, _ = append_script_entry(body, sinnoh_marsh.timeout)
    return body, patch_gen5_dialogue_table(_empty_text_bank(), labels)


def landings(data, locations, lands, first):
    from tools.unwritten import hgss_to_bw2_map as maps
    from tools.unwritten.sinnoh import top_terrain

    points = {TWINLEAF: (112, 880)}
    for zone in data["zones"]:
        if zone["matrix"] != 116:
            continue
        _, _, town, door, _ = data["events"][zone["events"]]["warps"][0]
        outside = data["zones"][town]
        x, z, *_ = data["events"][outside["events"]]["warps"][door]
        points[town] = x, z + 1
    if points.keys() != set(DESTINATIONS):
        raise ValueError("Unexpected Sinnoh flight destinations")
    result = {}
    for town, (x, z) in points.items():
        zone = data["zones"][town]
        width, _, _, ids = locations[zone["matrix"]]
        grid = top_terrain(lands[ids[z // 32 * width + x // 32] - first])
        tile = maps.decode_bw2_sec1_tile(grid, x % 32, z % 32)
        if (
            not zone["fly"]
            or tile["blocked"]
            or tile["tile_flags"] & maps.BW2_FLAG_WATER
        ):
            raise ValueError(f"Invalid Fly landing for Sinnoh zone {town}")
        result[town] = (x, round(tile["y_world"] / 16), z)
    return result
