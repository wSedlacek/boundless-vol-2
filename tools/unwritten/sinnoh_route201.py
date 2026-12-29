"""Route 201 opening, through the walk to Lake Verity."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.kanto import NO_BLACKOUT
from tools.unwritten.sinnoh_actors import BARRY, ROWAN, DAWN
from tools.unwritten.sinnoh_scripts import dialogue
from tools.unwritten.sinnoh_twinleaf import OPENING, movement, DOWNSTAIRS
from tools.unwritten.sinnoh_verity import road_to_lake
from tools.unwritten.sinnoh_trainers import BARRY_TEAMS, CHOICES
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    UNWRITTEN_WORK_STORY_ACTION,
    CMP_EQ,
    CMP_NE,
    DIR_LEFT,
    DIR_UP,
    DIR_RIGHT,
    make_trigger_record,
)

ROUTE_201 = 342
PARTNER = 0x51DB


def route201(archive, zone, events, body, text, table, *, trainers, zone_base):
    bank = archive.read(f"messages/{zone['text']}.bin")
    raw = archive.read(f"scripts/{zone['script']}.bin")
    entry, x, z, width, height, _, expected, work = events["triggers"][0]
    if (entry, x, z, width, height, expected, work) != (2, 110, 857, 4, 1, 0, 0x4086):
        raise ValueError("Unexpected Route 201 approach")
    start = entry_offset(raw, entry - 1)
    messages = {}
    for i in [
        *range(24),
        26,
        28,
        *range(30, 35),
        37,
        38,
        39,
        43,
        44,
        45,
        *range(47, 54),
    ]:
        words = message_words(bank, i)
        if i == 5:
            if words[:4] != [0xFFFE, 0xFF01, 1, 200] or words[-6:-2] != [
                0xFFFE,
                0xFF01,
                1,
                100,
            ]:
                raise ValueError("Unexpected Rowan entrance")
            words = words[4:-6] + [0xFFFF]
        messages[i] = dialogue(words, names=("Barry", "[HILBERT]"))
    for i, (_, name) in enumerate(CHOICES):
        messages[106 + i] = f"{name} joined your team!"
    rival = message_words(bank, 36)
    if rival[-8:-3] != [0xFFFE, 0x100, 2, 2, 0]:
        raise ValueError("Unexpected rival species placeholder")
    for i, (_, name) in enumerate(BARRY_TEAMS.values()):
        messages[110 + i] = (
            dialogue(rival[:-8] + [0xFFFF], names=("Barry",)) + name + "!"
        )
    messages[109] = (
        "Check for held Mail and make room\nin your PC Boxes. Then try again."
    )
    messages[113] = "Your team will wait in storage until\nyou cross back to the Sinjoh Ruins."

    barry, rowan, aide = range(len(table["npcs"]) + 1, len(table["npcs"]) + 4)
    actors = {2: barry, 5: rowan, 6: aide, 255: ACTOR_UID_PLAYER}

    def scene(sb):
        def moves(offset):
            at = start + offset
            while raw[at : at + 2] == b"\x5e\x00":
                who = struct.unpack_from("<H", raw, at + 2)[0]
                sb.actor_move(*movement(raw, at, who, actors[who]))
                at += 8
            if raw[at : at + 2] != b"\x5f\x00":
                raise ValueError("Missing Route 201 movement wait")
            sb.actor_move_wait()

        def say(number, who):
            sb.emit(struct.pack("<HB", 0x4C, 6))
            sb.say(number, who)

        def ask(number, who, no):
            sb.actor_msg(number, who)
            sb.yes_no()
            sb.actor_msg_close()
            sb.work_cmp_const(0x8020, 0)
            sb.jump_if(CMP_NE, no)

        sb.actors_pause()
        sb.work_set_const(UNWRITTEN_WORK_STORY_ACTION, 0x156)
        sb.work_cmp_const(UNWRITTEN_WORK_STORY_ACTION, 0)
        sb.jump_if(CMP_EQ, "retry")
        sb.player_get_pos()
        sb.actor_new(112, 855, DIR_LEFT, barry, BARRY)
        moves(2)
        say(0, barry)
        for lane in range(width):
            sb.work_cmp_const(0x8010, x + lane)
            sb.jump_if(CMP_NE, f"lane{lane}")
            moves(77 + 44 * lane)
            say(1, barry)
            moves(95 + 44 * lane)
            sb.jump("grass")
            sb.label(f"lane{lane}")
        sb.label("grass")
        say(2, barry)
        moves(261)
        say(3, barry)
        moves(284)
        say(4, barry)
        sb.sleep(15)
        moves(313)
        sb.narrate(5)
        moves(336)
        sb.actor_new(105, 853, DIR_RIGHT, rowan, ROWAN)
        moves(370)
        say(6, rowan)
        say(7, barry)
        say(8, rowan)
        moves(392)
        say(9, barry)
        moves(413)
        say(10, rowan)
        sb.sleep(20)
        moves(442)
        ask(11, rowan, "clarify")
        moves(550)
        say(14, barry)
        ask(15, rowan, "clarify")
        sb.jump("promise")
        sb.label("clarify")
        moves(487)
        say(12, barry)
        moves(505)
        ask(13, rowan, "clarify")
        sb.label("promise")
        moves(577)
        say(16, barry)
        moves(593)
        moves(603)
        sb.emit(struct.pack("<HB", 0x4C, 6))
        ask(17, barry, "joke")
        sb.jump("offer")
        sb.label("joke")
        say(18, barry)
        sb.jump("promise")
        sb.label("offer")
        say(19, rowan)
        moves(668)
        say(20, barry)
        say(21, rowan)
        moves(697)
        sb.actor_new(105, 853, DIR_RIGHT, aide, DAWN)
        moves(729)
        say(22, aide)
        moves(769)
        say(23, aide)
        say(26, rowan)
        moves(799)
        say(28, aide)
        say(30, rowan)
        moves(881)
        say(31, rowan)
        moves(900)
        say(33, barry)
        moves(916)
        say(34, barry)
        sb.narrate(113)
        sb.label("choose")
        say(32, rowan)
        # Mark this invocation of callPokemon3Select as the Platinum scene.
        sb.work_set_const(0x8020, 0x314E)
        sb.emit(
            struct.pack("<8H", 0x1A4, 0x1A7, 0x14B, 0x153, 0x8020, 0x14A, 0x1A5, 0x1A7)
        )
        for i, (species, _) in enumerate(CHOICES):
            sb.work_cmp_const(0x8020, i)
            sb.jump_if(CMP_NE, f"next{i}")
            sb.pokemon_party_add(species, 5, form=0x314E)
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_EQ, "full")
            sb.work_set_const(PARTNER, species)
            sb.work_set_const(OPENING, 8)
            sb.narrate(106 + i)
            say(110 + i, barry)
            sb.jump("sendoff")
            sb.label(f"next{i}")
        sb.jump("choose")
        sb.label("sendoff")
        say(37, rowan)
        say(38, rowan)
        say(39, aide)
        sb.actor_delete(aide)
        sb.actor_delete(rowan)
        say(43, barry)
        sb.label("challenge")
        ask(44, barry, "decline")
        say(47, barry)
        for (species, _), team in zip(CHOICES, BARRY_TEAMS, strict=True):
            sb.work_cmp_const(PARTNER, species)
            sb.jump_if(CMP_NE, f"skip{team}")
            sb.trainer_battle(trainers[team + 2999], 0, NO_BLACKOUT)
            sb.jump("result")
            sb.label(f"skip{team}")
        sb.label("result")
        sb.trainer_battle_end()
        sb.battle_is_victory()
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "lost")
        say(48, barry)
        sb.jump("home")
        sb.label("lost")
        say(49, barry)
        sb.label("home")
        sb.party_heal()
        sb.work_set_const(OPENING, 9)
        sb.map_change_warp(zone_base + DOWNSTAIRS, 7, 9, DIR_UP)
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()
        sb.label("decline")
        say(45, barry)
        sb.jump("challenge")
        sb.label("full")
        for uid in (aide, rowan, barry):
            sb.actor_delete(uid)
        sb.label("retry")
        sb.narrate(109)
        sb.map_change_warp(zone_base + ROUTE_201, x + 1, z + 1, DIR_UP)
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

    body, script, _ = append_script_entry(body, scene)
    for stage in (6, 7):
        table["triggers"].append(
            make_trigger_record(
                scr_id=script,
                expected_val=stage,
                work_id=OPENING,
                x=x,
                z=z,
                width=width,
                height=height,
                y_px=16,
            )
        )
    body = road_to_lake(raw, events, body, table, barry)
    return body, patch_gen5_dialogue_table(text, messages)
