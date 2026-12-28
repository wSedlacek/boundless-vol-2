"""Postgame flights in the private Sinnoh package and local PC terminals."""

import struct

from tools.vol3.kanto import (
    BOX_MODE_MOVE_POKEMON,
    OP_CALL_PC,
    OP_PARTY_COUNT,
    SE_PC_ON,
    parse_entity_table,
    build_entity_table,
)
from tools.vol3.sinnoh_twinleaf import BEDROOM, OPENING, TWINLEAF
from tools.vol3.sinnoh_verity import end
from tools.vol3.story_johto_siege import append_script_entry
from tools.vol3.story_scripts import (
    CMP_GE,
    CMP_LT,
    DIR_DOWN,
    STAGE_TRUE_ENDING,
    VOL3_WORK_CAMPAIGN_STAGE,
    VOL3_WORK_STORY_ACTION as ACTION,
    CMP_EQ,
    CMP_NE,
    _append_texts,
    make_npc_record,
)
from tools.vol3.vol3_layout import VOL3_SINNOH_CHAMPION_STAGE

TERMINAL = 111
PILOT = 71


def check_in(sb):
    sb.actors_pause()
    sb.se_play()
    sb.face_player()
    sb.work_cmp_const(VOL3_WORK_CAMPAIGN_STAGE, STAGE_TRUE_ENDING)
    sb.jump_if(CMP_LT, "closed")


def airport(rom, headers, base, pak):
    header = pak.ZONE_STRUCT.unpack_from(headers, TERMINAL * pak.ZONE_STRUCT.size)
    script, text, entity = header[4], header[6], header[12]
    if (script, text, entity) != (222, 130, 124):
        raise ValueError("Unexpected Mistralton terminal")
    scripts, texts, entities = (
        pak.load_narc(rom, path) for path in ("a/0/5/6", "a/0/0/3", "a/1/2/6")
    )
    table = parse_entity_table(entities[entity])
    texts[text], (closed, offer, warning) = _append_texts(
        texts[text],
        (
            "Flights to Sinnoh haven't started yet.",
            "Fly to Twinleaf Town in Sinnoh?",
            "Choosing a Sinnoh starter sends\nyour current team to storage.[PAGE]Your Boxes and return flights reopen\nwhen you win the Sinnoh League.",
        ),
    )

    def fly(sb):
        check_in(sb)
        sb.work_cmp_const(OPENING, 8)
        sb.jump_if(CMP_GE, "offer")
        sb.narrate(warning)
        sb.label("offer")
        sb.confirm(offer, "done")
        sb.work_cmp_const(OPENING, 1)
        sb.jump_if(CMP_GE, "return")
        sb.map_change_warp(base + BEDROOM, 4, 6, DIR_DOWN)
        end(sb)
        sb.label("return")
        sb.map_change_warp(base + TWINLEAF, 112, 880, DIR_DOWN)
        end(sb)
        sb.label("closed")
        sb.narrate(closed)
        sb.label("done")
        end(sb)

    scripts[script], entry, _ = append_script_entry(scripts[script], fly)
    table["npcs"].append(
        make_npc_record(uid=40, obj_id=PILOT, scr_id=entry, x=15, z=20)
    )
    entities[entity] = build_entity_table(table)
    pak.save_narc(rom, "a/0/5/6", scripts)
    pak.save_narc(rom, "a/0/0/3", texts)
    pak.save_narc(rom, "a/1/2/6", entities)


def twinleaf(body, text, table):
    text, (closed, offer) = _append_texts(
        text,
        (
            "Return flights resume once you win\nthe Sinnoh League.",
            "Fly back to Mistralton City?",
        ),
    )

    def fly(sb):
        check_in(sb)
        sb.work_cmp_const(OPENING, 8)
        sb.jump_if(CMP_LT, "offer")
        sb.work_cmp_const(OPENING, VOL3_SINNOH_CHAMPION_STAGE)
        sb.jump_if(CMP_LT, "closed")
        sb.label("offer")
        sb.confirm(offer, "done")
        sb.map_change_warp(TERMINAL, 15, 21, DIR_DOWN)
        end(sb)
        sb.label("closed")
        sb.narrate(closed)
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, fly)
    table["npcs"].append(
        make_npc_record(
            uid=len(table["npcs"]) + 1,
            obj_id=PILOT,
            scr_id=entry,
            x=110,
            z=879,
            y_fx=16 * 4096,
        )
    )
    return body, text


def center_pc(body, text, table, position):
    text, (locked, offer, confirm, stored, full, item, last) = _append_texts(
        text,
        (
            "Your PC Boxes will unlock when you\nbecome Sinnoh Champion.",
            "Your party is full. Send one Pokémon\nto storage until you win the League?",
            "Store \uf000\u0100\u0001\u0000 until you\nbecome Sinnoh Champion?",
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
        sb.work_cmp_const(OPENING, 8)
        sb.jump_if(CMP_LT, "open")
        sb.work_cmp_const(OPENING, VOL3_SINNOH_CHAMPION_STAGE)
        sb.jump_if(CMP_GE, "open")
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
        sb.work_cmp_const(OPENING, VOL3_SINNOH_CHAMPION_STAGE)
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


# Persisted bit order in vol3_sinnoh_discover.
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
    from tools.vol3 import sinnoh_poffins
    from tools.vol2.vol2_lib import patch_gen5_dialogue_table
    from tools.vol3.kanto import _empty_text_bank

    from tools.vol3.vol3_layout import VOL3_SINNOH_BADGE_STAGES

    labels = {
        20: "You need the Relic Badge to use Defog.",
        21: "The fog cleared away!",
    }

    def defog(sb):
        sb.actors_pause()
        sb.work_cmp_const(OPENING, VOL3_SINNOH_BADGE_STAGES[2])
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
    from tools.vol3 import sinnoh_marsh

    labels[22] = "Ding-dong! The Safari Game is over!\nThank you for playing."
    body, _, _ = append_script_entry(body, sinnoh_marsh.timeout)
    return body, patch_gen5_dialogue_table(_empty_text_bank(), labels)


def landings(data, locations, lands, first):
    from tools.vol3 import hgss_to_bw2_map as maps
    from tools.vol3.sinnoh import top_terrain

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
