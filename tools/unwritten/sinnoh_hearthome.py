"""Hearthome's west entrance, Contest Hall and Relic Badge."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.sinnoh_scripts import dialogue, gift
from tools.unwritten.kanto import LOCAL_FLAG, build_init, NO_BLACKOUT
from tools.story.cinematic_director import walk_cmd
from tools.unwritten.sinnoh_route201 import PARTNER
from tools.unwritten.sinnoh_trainers import CHOICES, HEARTHOME_TEAMS
from tools.unwritten.sinnoh_actors import ACTOR_BASE, SCENE_ACTOR_BASE, BARRY
from tools.unwritten.sinnoh_oreburgh import actor, scene_data, gym_battle, FANTINA
from tools.unwritten.sinnoh_twinleaf import OPENING, movement_group
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    CMP_GE,
    CMP_LT,
    CMP_EQ,
    CMP_NE,
    DIR_LEFT,
    DIR_RIGHT,
    make_trigger_record,
)

CITY, HALL, GYM, GATE = 86, 117, 91, 110
ARRIVAL, CONTEST, INVITATION, CHALLENGE, RELIC, EXIT = range(48, 54)
GLITTER_POWDER, TUXEDO, DRESS = 0x4553, 0x4554, 0x4555


FAN_CLUB, POFFIN_CASE = 106, 449


def fan_club(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, (*range(3), *range(4, 11)))
    bank = archive.read(f"messages/{zone['text']}.bin")
    messages[3] = dialogue(
        message_words(bank, 3), species_name="\uf000\u0100\u0001\u0000"
    )
    messages[100] = "[HILBERT] obtained the Poffin Case!"
    messages[101] = "There is no room in the Bag."
    chairman = len(table["npcs"]) + 1
    judge = chairman + 1

    def present(sb):
        sb.actors_pause()
        sb.face_player()
        sb.emit(struct.pack("<4H", 0xB8, POFFIN_CASE, 1, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "repeat")
        sb.say(0, chairman)
        gift(sb, POFFIN_CASE, 100, unique=False, failure="done")
        sb.say(1, chairman)
        sb.jump("done")
        sb.label("repeat")
        sb.say(2, chairman)
        sb.label("done")
        end(sb)

    thresholds = (255, 200, 150, 100, 50, 1)
    check = raw[entry_offset(raw, 1) : entry_offset(raw, 2)]
    if any(struct.pack("<3H", 17, 0x800C, limit) not in check for limit in thresholds):
        raise ValueError("Unexpected Hearthome friendship thresholds")

    def evaluate(sb):
        size, member, value = range(0x8010, 0x8013)
        sb.actors_pause()
        sb.face_player()
        sb.emit(struct.pack("<3H", 0x103, size, 0))
        sb.work_set_const(member, 0)
        sb.label("scan")
        sb.emit(struct.pack("<3H", 0x1A, member, size))
        sb.jump_if(CMP_GE, "done")
        sb.emit(struct.pack("<3H", 0x102, value, member))
        sb.work_cmp_const(value, 0)
        sb.jump_if(CMP_EQ, "found")
        sb.emit(struct.pack("<3H", 0x26, member, 1))
        sb.jump("scan")
        sb.label("found")
        sb.emit(struct.pack("<HBH", 0x54, 0, member))
        sb.say(3, judge)
        sb.emit(struct.pack("<3H", 0xFC, value, member))
        for line, limit in enumerate(thresholds, 4):
            sb.work_cmp_const(value, limit)
            sb.jump_if(CMP_GE, f"rating{line}")
        for line in range(10, 3, -1):
            sb.label(f"rating{line}")
            sb.say(line, judge)
            sb.jump("done")
        sb.label("done")
        end(sb)

    for obj, talk in enumerate((present, evaluate)):
        body, script, _ = append_script_entry(body, talk)
        actor(table, events, obj, script, 0)
    return body, patch_gen5_dialogue_table(text, messages)


BEBE = 115
MET_BEBE, EEVEE = 0x458D, 0x458E


def bebe(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, (0, 1, 2, 3, 5, 6, 7))
    if struct.pack("<5H", 0x96, 133, 20, 0, 0x800C) not in raw:
        raise ValueError("Unexpected Hearthome Eevee gift")
    uid = len(table["npcs"]) + 1

    def offer(sb):
        sb.actors_pause()
        sb.face_player()
        sb.flag_get(EEVEE)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "boxes")
        sb.flag_get(MET_BEBE)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "again")
        sb.flag_set(MET_BEBE)
        sb.confirm(0, "decline")
        sb.jump("give")
        sb.label("again")
        sb.confirm(1, "decline")
        sb.label("give")
        sb.pokemon_party_add(133, 20)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "full")
        sb.flag_set(EEVEE)
        sb.say(2, uid)
        sb.narrate(3)
        end(sb)
        for branch, line in (("full", 5), ("decline", 6), ("boxes", 7)):
            sb.label(branch)
            sb.say(line, uid)
            end(sb)

    body, entry, _ = append_script_entry(body, offer)
    actor(table, events, 0, entry, 0)
    return body, patch_gen5_dialogue_table(text, messages)


def visibility(body, table, stages, scenes=()):
    def init(sb):
        for index, stop in enumerate(stages):
            sb.flag_reset(LOCAL_FLAG + index)
            sb.work_cmp_const(OPENING, stop)
            sb.jump_if(CMP_LT, f"visible{index}")
            sb.flag_set(LOCAL_FLAG + index)
            sb.label(f"visible{index}")
        sb.halt()

    body, script, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, script)], list(scenes))
    return body


def city(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, (0, 1, 2, 3, 6, 7))
    start = entry_offset(raw, 20)
    bunny, keira = SCENE_ACTOR_BASE, SCENE_ACTOR_BASE + 1
    group = {31: bunny, 32: keira, 255: ACTOR_UID_PLAYER}

    def rescue(sb):
        sb.actors_pause()
        movement_group(sb, raw, start + 2, group)
        sb.player_get_pos()
        for uid, gfx, at in ((bunny, 206, 221), (keira, 35, 239)):
            sb.actor_new(471, 0x8011, DIR_LEFT, uid, ACTOR_BASE + gfx)
            sb.actor_set_gpos(uid, 471, 2, 0x8011, DIR_LEFT)
            movement_group(sb, raw, start + at, group)
        sb.say(0, keira)
        sb.say(1, keira)
        sb.actor_delete(bunny)
        sb.say(2, keira)
        movement_group(sb, raw, start + 272, group)
        sb.actor_delete(keira)
        sb.work_set_const(OPENING, CONTEST)
        end(sb)

    body, script, _ = append_script_entry(body, rescue)
    on_step(table, events, 21, ARRIVAL, script, y=32)
    for obj, line, flag in (
        (33, 3, LOCAL_FLAG),
        (19, 6, LOCAL_FLAG + 1),
        (20, 7, LOCAL_FLAG + 1),
    ):
        uid = len(table["npcs"]) + 1

        def talk(sb):
            sb.actors_pause()
            sb.face_player()
            sb.say(line, uid)
            end(sb)

        body, script, _ = append_script_entry(body, talk)
        actor(table, events, obj, script, 32, flag)
    body = visibility(body, table, (CHALLENGE, EXIT))
    return body, patch_gen5_dialogue_table(text, messages)


def hall(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, range(12))
    mom = len(table["npcs"]) + 1
    keira, leader = mom + 1, mom + 2
    group = {5: mom, 6: keira, 10: leader, 255: ACTOR_UID_PLAYER}

    def first_visit(sb):
        start = entry_offset(raw, 0)
        sb.actors_pause()

        def move(offset):
            movement_group(sb, raw, start + offset, group)

        move(2)
        sb.say(0, keira)
        move(17)
        sb.say(1, mom)
        move(35)
        move(45)
        sb.say(2, keira)
        sb.say(3, mom)
        sb.say(4, keira)
        sb.flag_set(GLITTER_POWDER)
        sb.say(5, keira)
        move(86)
        sb.say(6, keira)
        move(109)
        sb.actor_delete(keira)
        move(137)
        sb.say(7, mom)
        sb.emit(struct.pack("<HH", 0xE1, 0x8012))
        sb.work_cmp_const(0x8012, 0)
        sb.jump_if(CMP_NE, "dress")
        sb.flag_set(TUXEDO)
        sb.say(8, mom)
        sb.jump("outfit")
        sb.label("dress")
        sb.flag_set(DRESS)
        sb.say(9, mom)
        sb.label("outfit")
        sb.say(10, mom)
        move(227)
        sb.actor_delete(mom)
        sb.work_set_const(OPENING, INVITATION)
        end(sb)

    def invite(sb):
        start = entry_offset(raw, 10)
        sb.actors_pause()
        sb.face_player()
        sb.say(11, leader)
        sb.player_get_dir()
        for direction, at in ((DIR_LEFT, 259), (DIR_RIGHT, 277)):
            sb.work_cmp_const(0x8010, direction)
            sb.jump_if(CMP_EQ, f"move{at}")
        for at in (207, 259, 277):
            sb.label(f"move{at}")
            movement_group(sb, raw, start + at, group)
            sb.jump("exit")
        sb.label("exit")
        sb.actor_delete(leader)
        sb.work_set_const(OPENING, CHALLENGE)
        end(sb)

    body, visit, _ = append_script_entry(body, first_visit)
    actor(table, events, 5, 0, 0, LOCAL_FLAG)
    actor(table, events, 6, 0, 0, LOCAL_FLAG)
    body, script, _ = append_script_entry(body, invite)
    actor(table, events, 10, script, 0, LOCAL_FLAG + 1)
    messages[50] = (
        "I’m sorry, Super Contests are\nsuspended for the season."
        "[PAGE]The stage lighting and sound rigs\nhaven’t passed inspection since\nthe tremors from Mt. Coronet."
        "[PAGE]The committee is overhauling the\nauditorium. Until we reopen, folks\nhave been visiting Unova’s Musical!"
    )
    messages[51] = (
        "Practice stages are closed while\ncrews rebuild the main hall."
        "[PAGE]Fantina still drops by between\nGym matches to check on the rigs,\nso we hope to reopen next season!"
    )
    messages[52] = (
        "Wireless Contest booths are offline\nduring the hall renovations."
        "[PAGE]You’re welcome to look around the\nlobby, though!"
    )

    for obj in (0, 1, 2):
        uid = len(table["npcs"]) + 1
        msg_id = 50 + obj

        def reception(sb, actor_uid=uid, message_id=msg_id):
            sb.actors_pause()
            sb.face_player()
            sb.say(message_id, actor_uid)
            end(sb)

        body, entry, _ = append_script_entry(body, reception)
        actor(table, events, obj, entry, 0)
        source = next(o for o in events["objects"] if o[0] == obj)
        table["bgs"].append(
            struct.pack("<4H3i", entry, 0, 0, 0, source[12], source[13] + 1, 0)
        )

    body = visibility(body, table, (INVITATION, CHALLENGE), [(OPENING, CONTEST, visit)])
    return body, patch_gen5_dialogue_table(text, messages)


SHORTCUT = 4


def lock_shortcut(sb):
    # The original barrier objects have no Gen 5 actors. Disable the panel
    # itself at both ends until the player has earned the Relic Badge.
    sb.work_cmp_const(OPENING, RELIC)
    sb.jump_if(CMP_GE, "unlocked")
    sb.emit(struct.pack("<5H", 0x1D8, SHORTCUT, 2047, 0, 2047))
    sb.label("unlocked")


def shortcut_notice(events, body, text, table):
    x, z, _, _, _ = events["warps"][SHORTCUT]

    def locked(sb):
        sb.actors_pause()
        sb.narrate(102)
        end(sb)

    body, entry, _ = append_script_entry(body, locked)
    table["triggers"].append(
        make_trigger_record(
            scr_id=entry, work_id=OPENING, expected_val=CHALLENGE, x=x, z=z
        )
    )
    return body, patch_gen5_dialogue_table(
        text, {102: "The warp panel is off.\nIt needs the Relic Badge."}
    )


def gym(archive, zone, events, body, text, table, *, trainers):
    def unlock(sb):
        x, z, _, _, _ = events["warps"][SHORTCUT]
        sb.emit(struct.pack("<5H", 0x1D8, SHORTCUT, x, 0, z))

    body, text = shortcut_notice(events, body, text, table)
    return gym_battle(
        archive,
        zone,
        events,
        body,
        text,
        table,
        trainers,
        leader_id=FANTINA,
        members=(357, 325, 343, 280, 340, 284),
        stage=CHALLENGE,
        leader_obj=0,
        height=0,
        advice_line=None,
        reward_line=4,
        item=392,
        names=("TM65", "Shadow Claw"),
        on_enter=lock_shortcut,
        on_badge=unlock,
    )


def rival_battle(sb, trainers, teams):
    result = f"result{next(iter(teams))}"
    for (species, _), team in zip(CHOICES, teams, strict=True):
        sb.work_cmp_const(PARTNER, species)
        sb.jump_if(CMP_NE, f"skip{team}")
        sb.trainer_battle(trainers[team + 2999], 0, NO_BLACKOUT)
        sb.jump(result)
        sb.label(f"skip{team}")
    sb.jump("lost")
    sb.label(result)
    sb.trainer_battle_end()
    sb.battle_is_victory()
    sb.work_cmp_const(0x8010, 1)
    sb.jump_if(CMP_NE, "lost")


def gate(archive, zone, events, body, text, table, *, trainers):
    raw, messages = scene_data(archive, zone, (1, 2), names=("Barry", "[HILBERT]"))
    start = entry_offset(raw, 1)
    uid = SCENE_ACTOR_BASE

    def encounter(sb):
        def move(offset):
            movement_group(sb, raw, start + offset, {1: uid})

        def by_lane(offset):
            sb.player_get_pos()
            for lane in range(5):
                sb.work_cmp_const(0x8011, 5 + lane)
                sb.jump_if(CMP_NE, f"next{offset}_{lane}")
                move(offset + 12 * lane)
                sb.jump(f"arrived{offset}")
                sb.label(f"next{offset}_{lane}")
            sb.label(f"arrived{offset}")

        sb.actors_pause()
        sb.actor_new(8, 7, DIR_LEFT, uid, BARRY)
        move(2)
        by_lane(305)
        sb.say(1, uid)
        rival_battle(sb, trainers, HEARTHOME_TEAMS)
        sb.say(2, uid)
        by_lane(365)
        sb.work_set_const(OPENING, EXIT + 1)
        sb.jump("leave")
        sb.label("lost")
        sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_LEFT, 1)])
        sb.actor_move_wait()
        sb.party_heal()
        sb.label("leave")
        sb.actor_delete(uid)
        end(sb)

    body, script, _ = append_script_entry(body, encounter)
    on_step(table, events, 2, EXIT, script, y=0)
    return body, patch_gen5_dialogue_table(text, messages)


ENTRANCE = 88
BRIEFED = 0x51E4


def entrance(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, (1, 3, 4))
    words = message_words(archive.read(f"messages/{zone['text']}.bin"), 0)
    for i in reversed([i for i, v in enumerate(words) if v == 0xFFFE]):
        if words[i + 1 : i + 3] != [0xFF00, 1]:
            raise ValueError("Unexpected Gym Guide text control")
        del words[i : i + 4]
    pages = dialogue(words).split("[PAGE]")
    if not pages[6].startswith("OK, now this is really important"):
        raise ValueError("Missing Hearthome floor instructions")
    messages[0] = "[PAGE]".join([*pages[:4], *pages[6:]])
    messages[2] = "Hear the instructions again?"
    uid = len(table["npcs"]) + 1

    def intro(sb):
        sb.actors_pause()
        sb.say(0, uid)
        sb.work_set_const(BRIEFED, 1)
        end(sb)

    def talk(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, RELIC)
        sb.jump_if(CMP_LT, "ask")
        sb.say(4, uid)
        end(sb)
        sb.label("ask")
        sb.say(1, uid)
        sb.confirm(2, "done")
        sb.say(0, uid)
        sb.label("done")
        sb.say(3, uid)
        end(sb)

    def init(sb):
        lock_shortcut(sb)
        sb.halt()

    body, text = shortcut_notice(events, body, text, table)
    body, script, _ = append_script_entry(body, talk)
    actor(table, events, 0, script, 0)
    body, scene, _ = append_script_entry(body, intro)
    body, setup, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, setup)], [(BRIEFED, 0, scene)])
    return body, patch_gen5_dialogue_table(text, messages)


# The original three and five door symbols are baked into the room models.
CLUE_ROOMS = {89: (0, 3, 5, 6), 90: (3, 5, 13, 14)}
# The tiny cave mask clips the player when the camera stops at the doorway.
# Start with the lit Gen 5 mask to represent the guide's flashlight.
GYM_FLASH = 2


def add_clues(data, lands, locations, first):
    from tools.unwritten import hgss_to_bw2_map as maps

    for room, (start, _, x, z) in CLUE_ROOMS.items():
        matrix = data["zones"][room]["matrix"]
        (idx,) = locations[matrix][3]
        model, terrain, raw = maps.unpack_bw2_wb_chunk(lands[idx - first])
        # A wall immediately south hides the clue at the 3DS camera angle.
        if any(
            maps.decode_bw2_sec1_tile(terrain, x, row)["blocked"] for row in (z, z + 1)
        ):
            raise ValueError(f"Obstructed Hearthome floor clue in room {room}")
        props = maps.unpack_bw2_props(raw)
        props.append(
            dict(
                resource_id=data["clues"][start],
                x=(16 * x - 248) * 4096,
                y=2048,
                z=(248 - 16 * z) * 4096,
                rotation_y=0,
            )
        )
        lands[idx - first] = maps.pack_bw2_wb_chunk(
            model, terrain, maps.pack_bw2_props(props), strip_embedded_tex=False
        )


def puzzle(body, table, room, clues):
    from tools.unwritten.kanto import WORK_LOCAL_SCENE

    start, count, x, z = CLUE_ROOMS[room]

    def init(sb):
        sb.work_set_const(WORK_LOCAL_SCENE, 1)
        sb.halt()

    def select(sb):
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        sb.emit(struct.pack("<3H", 0xCB, 0x8010, count))
        for j in range(1, count):
            sb.work_cmp_const(0x8010, j)
            sb.jump_if(CMP_NE, f"other{j}")
            sb.emit(struct.pack("<5H", 0x126, 0, x, z, clues[start + j]))
            # Warp 1 advances. Exchange its location with the matching door.
            for index, source in ((1, 1 + j), (1 + j, 1)):
                px, py, pz = struct.unpack_from("<3h", table["warps"][source], 8)
                sb.emit(struct.pack("<5H", 0x1D8, index, px // 16, py // 16, pz // 16))
            sb.halt()
            sb.label(f"other{j}")
        sb.halt()

    body, setup, _ = append_script_entry(body, init)
    body, scene, _ = append_script_entry(body, select)
    table["trailer"] = build_init([(2, setup)], [(WORK_LOCAL_SCENE, 1, scene)])
    return body
