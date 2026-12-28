"""Pal Park reception and return to the public lobby."""

import struct

from tools.vol2.vol2_lib import patch_gen5_dialogue_table
from tools.vol3.sinnoh_oreburgh import actor
from tools.vol3.sinnoh_ribbons import ask
from tools.vol3.sinnoh_verity import end
from tools.vol3.story_johto_siege import append_script_entry
from tools.vol3.story_scripts import CMP_LT, DIR_DOWN, make_trigger_record


GROUNDS = 251


def to_lobby(sb):
    from tools.vol3.sinnoh import ZONE_BASE
    from tools.vol3.sinnoh_events import PAL_PARK

    sb.map_change_warp(ZONE_BASE + PAL_PARK, 7, 13, DIR_DOWN)
    sb.halt()


def reception(events, body, table, messages):
    uid = len(table["npcs"]) + 1
    messages[2] = (
        "Oak: Even Pokémon from Kanto and\nHoenn feel right at home here!"
        "[PAGE]The Catching Show is closed, but\nthe gallery is open to visitors."
    )
    messages[56] = (
        "I’ve watched so many Catching Shows\nfrom this very spot!"
        "[PAGE]It’s quiet up here now that\nthe show’s closed."
    )
    messages[65] = (
        "The Catching Show is closed.\nI’m heading back to Route 221."
        "[PAGE]A man there gives out prizes for\nPokémon at just the right level."
    )
    messages[21] = (
        "Welcome to Pal Park!\nThe Catching Show is unavailable."
        "[PAGE]You can still visit the gallery\nup the stairs on the right."
    )
    messages[22] = "The Catching Show is unavailable.\nI’ll show you back to the lobby."

    def return_to_lobby(sb):
        sb.say(22, uid)
        to_lobby(sb)

    def talk(sb):
        sb.actors_pause()
        sb.face_player()
        sb.player_get_pos()
        sb.work_cmp_const(0x8011, 11)
        sb.jump_if(CMP_LT, "inside")
        sb.say(21, uid)
        end(sb)
        sb.label("inside")
        return_to_lobby(sb)

    body, entry, _ = append_script_entry(body, talk)
    actor(table, events, 7, entry, 0)

    # Old saves returning from the show grounds land behind the solid counter.
    def returning(sb):
        sb.actors_pause()
        return_to_lobby(sb)

    body, entry, _ = append_script_entry(body, returning)
    table["triggers"].append(
        make_trigger_record(scr_id=entry, expected_val=0, work_id=0, x=7, z=8)
    )
    return body


def grounds(archive, zone, events, body, text, table):
    from tools.vol3.sinnoh import ZONE_BASE
    from tools.vol3.sinnoh_events import PAL_PARK

    # The two south-facing exits need UP as their arrival direction. Exit
    # through the public lobby slot, not the inaccessible show-side gate.
    if len(table["warps"]) != 2:
        raise ValueError("Unexpected Pal Park grounds exits")
    for index, row in enumerate(table["warps"]):
        if struct.unpack_from("<HH", row) != (ZONE_BASE + PAL_PARK, 1):
            raise ValueError("Unexpected Pal Park grounds destination")
        table["warps"][index] = (
            struct.pack("<HHB", ZONE_BASE + PAL_PARK, 0, 1) + row[5:]
        )

    uid = len(table["npcs"]) + 1

    def attendant(sb):
        sb.actors_pause()
        sb.face_player()
        ask(sb, uid, 0, "stay")
        to_lobby(sb)
        sb.label("stay")
        end(sb)

    body, entry, _ = append_script_entry(body, attendant)
    actor(table, events, 0, entry, 16)
    messages = {
        0: "The Catching Show is unavailable.\nShall I take you back to the lobby?"
    }
    return body, patch_gen5_dialogue_table(text, messages)
