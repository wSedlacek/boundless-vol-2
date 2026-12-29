"""Pal Park sanctuary closure dialogue, upstairs gallery access, and safe grounds return."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.sinnoh_oreburgh import actor
from tools.unwritten.sinnoh_ribbons import ask
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import CMP_LT, DIR_DOWN, make_trigger_record


GROUNDS = 251


def to_lobby(sb):
    from tools.unwritten.sinnoh import ZONE_BASE
    from tools.unwritten.sinnoh_events import PAL_PARK

    sb.map_change_warp(ZONE_BASE + PAL_PARK, 7, 13, DIR_DOWN)
    sb.halt()


def reception(events, body, table, messages):
    uid = len(table["npcs"]) + 1
    messages[2] = (
        "Oak: With ships and transfers running\nfreely between Kanto, Johto, Unova,"
        "\nand Sinnoh, Pal Park’s old Catching\nShow isn’t needed anymore!"
        "[PAGE]We’ve turned the enclosures into a\nquiet sanctuary so the Pokémon here"
        "\ncan live undisturbed."
    )
    messages[56] = (
        "I’ve watched so many Catching Shows\nfrom this spot over the years."
        "[PAGE]Now that the grounds are a sanctuary,\nI just enjoy the quiet—and the"
        "\ngallery upstairs is still open!"
    )
    messages[65] = (
        "With the Catching Show retired,\nI’m heading back to Route 221."
        "[PAGE]A man there still gives out prizes\nfor Pokémon at just the right level."
    )
    messages[21] = (
        "Welcome to Pal Park! Our Catching\nShow has been permanently retired."
        "[PAGE]Now that Trainers can travel freely\nbetween regions, the grounds serve"
        "\nas a protected Pokémon sanctuary."
        "[PAGE]Feel free to visit the gallery up\nthe stairs on the right!"
    )
    messages[22] = (
        "The sanctuary grounds are closed to\nvisitors right now. Let me show you"
        "\nback to the lobby."
    )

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
    from tools.unwritten.sinnoh import ZONE_BASE
    from tools.unwritten.sinnoh_events import PAL_PARK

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
        0: (
            "The Pal Park sanctuary is closed to\nvisitors now that the Catching Show"
            "\nis retired. Head back to the lobby?"
        ),
    }
    return body, patch_gen5_dialogue_table(text, messages)
