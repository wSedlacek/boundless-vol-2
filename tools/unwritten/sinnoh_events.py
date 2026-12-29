"""Post-League deliveries and Spear Pillar encounters."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.kanto import (
    LOCAL_FLAG,
    WORK_LOCAL_SCENE,
    build_init,
    OP_WILD_BATTLE,
    OP_WILD_RESULT,
    OP_WILD_BATTLE_END,
    OP_WILD_IS_VICTORY,
    WILD_RESULT_CAUGHT,
    WILD_RESULT_FAINTED,
)
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.sinnoh_roamers import BIRDS, start_roamer
from tools.unwritten.sinnoh_items import SECRET_KEY, SECRET_KEY_FLAG
from tools.unwritten.sinnoh_scripts import dialogue, gift
from tools.unwritten.sinnoh_twinleaf import OPENING, show_during, movement_group
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    UNWRITTEN_WORK_STORY_ACTION,
    CMP_GE,
    CMP_LT,
    CMP_NE,
    CMP_EQ,
    DIR_UP,
    make_trigger_record,
)
from tools.unwritten.unwritten_layout import (
    UNWRITTEN_SINNOH_CHAMPION_STAGE as CHAMP,
    UNWRITTEN_SINNOH_GARDEN_CURRENT as GARDEN_CURRENT,
    UNWRITTEN_SINNOH_GARDEN_PREVIOUS as GARDEN_PREVIOUS,
    UNWRITTEN_SINNOH_GARDEN_TODAY as GARDEN_TODAY,
)

DIALGA, PALKIA, HALL = 584, 585, 510
DELIVERY, TIME, SPACE, ORIGIN = range(0x51E0, 0x51E4)
ORB_ROOMS = ((DIALGA, 135, TIME), (PALKIA, 136, SPACE))


ROUTE_221, PAL_PARK, OAK_HOUSE = 392, 393, 82
OAK_MET, UPGRADE_GIVEN = 0x458B, 0x458C


DEVELOPER, NATURE_PROGRESS = 163, 0x601E
NATURE_PRIZES = ((266, "a Muscle Band"), (267, "Wise Glasses"), (232, "a Scope Lens"))


def developer(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, (0, 1, 2, 3, 7))
    messages[0] = (
        "Do you study Pokémon natures?[PAGE]I'd love to meet a few of your Pokémon. I'll give you a prize for each one!"
    )
    messages[7] = (
        "Serious, Naive, Quirky... Even two Pokémon of the same species can be so different!"
    )
    messages[101] = "There is no room in the Bag."
    for index, (nature, (_, name)) in enumerate(zip((12, 14, 24), NATURE_PRIZES)):
        if struct.pack("<3H", 0x213, 0x8000, nature) not in raw:
            raise ValueError("Unexpected nature request")
        messages[4 + index] = f"[HILBERT] received {name}!"
    uid = len(table["npcs"]) + 1

    def talk(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(NATURE_PROGRESS, 0)
        sb.jump_if(CMP_NE, "requests")
        sb.say(0, uid)
        sb.work_set_const(NATURE_PROGRESS, 1)
        sb.jump("done")
        sb.label("requests")
        for level in (1, 2, 3):
            sb.work_cmp_const(NATURE_PROGRESS, level)
            sb.jump_if(CMP_NE, f"next{level}")
            sb.work_set_const(UNWRITTEN_WORK_STORY_ACTION, 0x161 + level)
            sb.work_cmp_const(UNWRITTEN_WORK_STORY_ACTION, 0)
            sb.jump_if(CMP_EQ, f"request{level}")
            gift(
                sb, NATURE_PRIZES[level - 1][0], level + 3, unique=False, failure="done"
            )
            sb.work_set_const(NATURE_PROGRESS, level + 1)
            sb.jump("done")
            sb.label(f"request{level}")
            sb.say(level, uid)
            sb.jump("done")
            sb.label(f"next{level}")
        sb.say(7, uid)
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, talk)
    actor(table, events, 0, entry, 0)
    return body, patch_gen5_dialogue_table(text, messages)


LEVEL_HOUSE = 394
TARGET_LEVEL, NEXT_PRIZE = 0x51F7, 0x51F8
CLAIMED, HELD = 101, 102
PRIZES = (241, 268, 275)  # Black Belt, Expert Belt, Focus Sash


MANSION, BEDROOMS, OFFICE = 368, 369, 370


def mansion_beds(archive, zone, events, body, text, table):
    from tools.unwritten.sinnoh_snowpoint import beds

    _, messages = scene_data(archive, zone, (3, 4, 5))
    return beds(events, body, table, 3), patch_gen5_dialogue_table(text, messages)


MAID_TURNS, MAID_TARGET = 0x508B, 0x508C


def mansion(archive, zone, events, body, text, table, *, trainers):
    from tools.story.cinematic_director import walk_cmd
    from tools.unwritten.sinnoh_actors import ACTOR_BASE, SCENE_ACTOR_BASE
    from tools.unwritten.sinnoh_scripts import trainer_result
    from tools.unwritten.sinnoh_trainers import MAIDS, MANSION_GUESTS
    from tools.unwritten.story_scripts import DIR_DOWN, DIR_RIGHT

    bank = archive.read(f"messages/{zone['text']}.bin")
    messages = {}
    for line in range(29):
        words = message_words(bank, line)
        for i, code in enumerate(words):
            if code == 0xFFFE:
                if words[i + 1 : i + 3] != [0x134, 2] or words[i + 3] > 1:
                    raise ValueError("Unexpected mansion turn counter")
                words[i + 1] = 0x103
        messages[line] = dialogue(
            words, names=("\uf000\u0100\u0001\u0000", "\uf000\u0100\u0001\u0001")
        )

    def guide(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(line, uid)
        end(sb)

    for obj, line in ((0, 0), (1, 1), (3, 14)):
        uid = len(table["npcs"]) + 1
        body, entry, _ = append_script_entry(body, guide)
        actor(table, events, obj, entry, 0)

    host = len(table["npcs"]) + 1
    guest = SCENE_ACTOR_BASE

    def report(sb, line):
        sb.emit(struct.pack("<HBHH", 0x5C, 0, MAID_TARGET, 2))
        sb.emit(struct.pack("<HBHH", 0x5C, 1, MAID_TURNS, 4))
        sb.say(line, host)

    def face_off(sb, team, gfx, line):
        sb.actor_new(1, 7, DIR_RIGHT, guest, ACTOR_BASE + gfx)
        sb.sleep(8)
        sb.say(line, guest)
        sb.trainer_battle(trainers[2999 + team])
        trainer_result(sb)
        sb.say(line + 1, guest)
        sb.actor_delete(guest)
        sb.sleep(8)

    def challenge(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(MAID_TARGET, 1)
        sb.jump_if(CMP_EQ, "tomorrow")
        sb.work_cmp_const(MAID_TARGET, 0)
        sb.jump_if(CMP_NE, "ask")
        # Reforged fields three Pokémon per maid. Keep the original
        # four-turn spread above the minimum for a clean sweep.
        sb.emit(struct.pack("<3H", 0xCB, MAID_TARGET, 5))
        sb.emit(struct.pack("<3H", 0x26, MAID_TARGET, 15))
        sb.say(2, host)
        sb.label("ask")
        sb.emit(struct.pack("<HBHH", 0x5C, 0, MAID_TARGET, 2))
        sb.actor_msg(3, host)
        sb.yes_no(0x8020)
        sb.actor_msg_close()
        sb.work_cmp_const(0x8020, 0)
        sb.jump_if(CMP_NE, "decline")
        sb.work_set_const(MAID_TURNS, 0)
        sb.say(5, host)
        sb.player_get_pos()
        sb.work_cmp_const(0x8011, 6)
        sb.jump_if(CMP_EQ, "south")
        sb.actor_move(host, [walk_cmd(DIR_UP)])
        sb.jump("wait")
        sb.label("south")
        sb.actor_move(host, [walk_cmd(DIR_DOWN)])
        sb.label("wait")
        sb.actor_move_wait()
        for i, team in enumerate(MAIDS):
            if i == 4:
                report(sb, 6)
            face_off(sb, team, 175, 15 + 2 * i)
        report(sb, 7)
        sb.emit(struct.pack("<3H", 0x1A, MAID_TURNS, MAID_TARGET))
        sb.jump_if(CMP_NE, "miss")
        sb.emit(struct.pack("<3H", 0xCB, 0x8010, 2))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "lady")
        sb.say(8, host)
        face_off(sb, MANSION_GUESTS[0], 62, 25)
        sb.say(10, host)
        sb.jump("finish")
        sb.label("lady")
        sb.say(9, host)
        face_off(sb, MANSION_GUESTS[1], 63, 27)
        sb.say(11, host)
        sb.jump("finish")
        sb.label("miss")
        sb.say(12, host)
        sb.label("finish")
        sb.work_set_const(MAID_TARGET, 1)
        sb.actor_set_gpos(host, 1, 0, 7, DIR_RIGHT)
        sb.label("tomorrow")
        sb.say(13, host)
        end(sb)
        sb.label("decline")
        sb.say(4, host)
        end(sb)
        sb.label("lost")
        sb.work_set_const(MAID_TARGET, 1)
        sb.call_trainer_lose()
        sb.halt()

    body, entry, _ = append_script_entry(body, challenge)
    actor(table, events, 2, entry, 0)
    return body, patch_gen5_dialogue_table(text, messages)


def backlot(archive, zone, events, body, text, table):
    raw, messages = scene_data(
        archive, zone, (0, 3, 4, 5, 7, 8, 9, 11, 15, *range(16, 23))
    )
    bank = archive.read(f"messages/{zone['text']}.bin")
    visitors = struct.unpack("<16I", archive.read("wild/garden.bin"))
    for line in (6, 10, 14):
        messages[line] = dialogue(
            message_words(bank, line), species_name="\uf000\u0100\u0001\u0000"
        )
    master = len(table["npcs"]) + 1
    butler = master + 1
    actors = {1: master, 2: butler}

    def announce(sb, line, uid):
        sb.emit(struct.pack("<HBH", 0x57, 0, GARDEN_CURRENT))
        sb.say(line, uid)

    def talk(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, CHAMP)
        sb.jump_if(CMP_LT, "welcome")
        sb.work_cmp_const(GARDEN_TODAY, 0)
        sb.jump_if(CMP_NE, "repeat")
        sb.confirm(3, "decline")
        sb.confirm(5, "decline")
        index, candidate = 0x8010, 0x8011
        sb.label("choose")
        sb.emit(struct.pack("<3H", 0xCB, index, len(visitors)))
        for n, species in enumerate(visitors):
            sb.work_set_const(candidate, species)
            sb.work_cmp_const(index, n)
            sb.jump_if(CMP_EQ, "check")
        sb.label("check")
        for visitor in (GARDEN_CURRENT, GARDEN_PREVIOUS):
            sb.emit(struct.pack("<3H", 0x1A, candidate, visitor))
            sb.jump_if(CMP_EQ, "choose")
        sb.emit(struct.pack("<3H", 0x29, GARDEN_PREVIOUS, GARDEN_CURRENT))
        sb.emit(struct.pack("<3H", 0x29, GARDEN_CURRENT, candidate))
        sb.work_set_const(GARDEN_TODAY, 1)
        announce(sb, 6, master)
        movement_group(sb, raw, 274, actors)
        sb.say(7, butler)
        movement_group(sb, raw, 287, actors)
        sb.say(8, master)
        sb.say(9, butler)
        movement_group(sb, raw, 305, actors)
        sb.actor_delete(butler)
        sb.face_player()
        sb.label("repeat")
        announce(sb, 10, master)
        sb.jump("done")
        sb.label("decline")
        sb.say(4, master)
        sb.jump("done")
        sb.label("welcome")
        sb.say(0, master)
        sb.label("done")
        end(sb)

    def assistant(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(GARDEN_CURRENT, 0)
        sb.jump_if(CMP_EQ, "welcome")
        sb.work_cmp_const(GARDEN_TODAY, 0)
        sb.jump_if(CMP_EQ, "previous")
        announce(sb, 14, butler)
        sb.jump("done")
        sb.label("previous")
        sb.say(15, butler)
        sb.jump("done")
        sb.label("welcome")
        sb.say(11, butler)
        sb.label("done")
        end(sb)

    for obj, callback in ((1, talk), (2, assistant)):
        body, script, _ = append_script_entry(body, callback)
        actor(table, events, obj, script, 0)

    guard = butler + 1
    actors.update({3: guard, 255: ACTOR_UID_PLAYER})

    def setup(sb):
        sb.flag_reset(LOCAL_FLAG)
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        sb.emit(struct.pack("<3H", 0xD1, 0x8010, 0x8011))
        sb.work_cmp_const(0x8010, 2)
        sb.jump_if(CMP_LT, "done")
        sb.work_cmp_const(0x8010, 6)
        sb.jump_if(CMP_GE, "done")
        sb.flag_set(LOCAL_FLAG)
        sb.work_set_const(WORK_LOCAL_SCENE, 1)
        sb.label("done")
        sb.halt()

    def watch(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(16, guard)
        movement_group(sb, raw, 820, actors)
        end(sb)

    def stop(sb):
        sb.actors_pause()
        movement_group(sb, raw, 854, actors)
        sb.say(17, guard)
        movement_group(sb, raw, 869, actors)
        end(sb)

    def statue(sb):
        sb.actors_pause()
        sb.narrate(18)
        end(sb)

    def book(sb):
        sb.actors_pause()
        sb.confirm(19, "close")
        sb.narrate(20)
        # Check seen before previewing. A sighting must never grant ownership.
        sb.emit(struct.pack("<4H", 0xDF, 0, 490, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "done")
        sb.emit(struct.pack("<5H", 0x214, 490, 0, 2, 0))
        sb.emit(struct.pack("<3H", 0xDE, 0, 490))
        sb.narrate(21)
        sb.jump("done")
        sb.label("close")
        sb.narrate(22)
        sb.label("done")
        end(sb)

    body, start, _ = append_script_entry(body, setup)
    table["trailer"] = build_init([(2, start)], [])
    body, entry, _ = append_script_entry(body, watch)
    actor(table, events, 3, entry, 0, LOCAL_FLAG)
    body, entry, _ = append_script_entry(body, stop)
    on_step(table, events, 5, 0, entry, y=0, work=WORK_LOCAL_SCENE)
    for source, callback in ((6, statue), (7, book)):
        (obj,) = [row for row in events["background"] if row[0] == source]
        body, entry, _ = append_script_entry(body, callback)
        table["bgs"].append(
            struct.pack("<4H3i", entry, 0, obj[8], 0, obj[2], obj[4], 0)
        )
    return body, patch_gen5_dialogue_table(text, messages)


def level_house(archive, zone, events, body, text, table):
    bank = archive.read(f"messages/{zone['text']}.bin")
    uid = len(table["npcs"]) + 1
    messages = {}
    slots = tuple("\uf000\u0100\u0001" + chr(i) for i in range(3))
    for line in range(5):
        words = message_words(bank, line)
        for i, code in enumerate(words):
            if code != 0xFFFE:
                continue
            kind, count, slot, arg = words[i + 1 : i + 5]
            if (count, arg) != (2, 0) or (kind, slot) not in (
                (0x133, 0),
                (0x100, 1),
                (0x108, 2),
            ):
                raise ValueError("Unexpected Route 221 level challenge placeholder")
            words[i + 1] = 0x103
        messages[line] = dialogue(words, names=slots)

    def talk(sb):
        size, index, value, item = range(0x8010, 0x8014)
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(TARGET_LEVEL, CLAIMED)
        sb.jump_if(CMP_EQ, "claimed")
        sb.work_cmp_const(TARGET_LEVEL, HELD)
        sb.jump_if(CMP_EQ, "reward")
        sb.work_cmp_const(TARGET_LEVEL, 0)
        sb.jump_if(CMP_NE, "scan")
        sb.emit(struct.pack("<3H", 0xCB, TARGET_LEVEL, 100))
        sb.emit(struct.pack("<3H", 0x26, TARGET_LEVEL, 1))
        sb.label("scan")
        sb.emit(struct.pack("<HBHH", 0x5C, 0, TARGET_LEVEL, 3))
        sb.emit(struct.pack("<3H", 0x103, size, 0))
        sb.work_set_const(index, 0)
        sb.label("member")
        sb.emit(struct.pack("<3H", 0x1A, index, size))
        sb.jump_if(CMP_GE, "missing")
        sb.emit(struct.pack("<3H", 0x102, value, index))
        sb.work_cmp_const(value, 0)
        sb.jump_if(CMP_NE, "next")
        sb.emit(struct.pack("<4H", 0x110, value, index, 0x9E))
        sb.emit(struct.pack("<3H", 0x1A, value, TARGET_LEVEL))
        sb.jump_if(CMP_EQ, "match")
        sb.label("next")
        sb.emit(struct.pack("<3H", 0x26, index, 1))
        sb.jump("member")
        sb.label("match")
        sb.emit(struct.pack("<HBH", 0x53, 1, index))
        sb.label("reward")
        for n, prize in enumerate(PRIZES):
            sb.work_set_const(item, prize)
            sb.work_cmp_const(NEXT_PRIZE, n)
            sb.jump_if(CMP_EQ, "offer")
        sb.label("offer")
        sb.emit(struct.pack("<HBH", 0x4D, 2, item))
        sb.work_cmp_const(TARGET_LEVEL, HELD)
        sb.jump_if(CMP_EQ, "collect")
        sb.say(1, uid)
        sb.jump("give")
        sb.label("collect")
        sb.say(3, uid)
        sb.label("give")
        sb.emit(struct.pack("<4H", 0xB5, item, 1, value))
        sb.work_cmp_const(value, 0)
        sb.jump_if(CMP_EQ, "full")
        sb.work_set_const(TARGET_LEVEL, CLAIMED)
        sb.emit(struct.pack("<3H", 0x26, NEXT_PRIZE, 1))
        sb.work_cmp_const(NEXT_PRIZE, len(PRIZES))
        sb.jump_if(CMP_LT, "done")
        sb.work_set_const(NEXT_PRIZE, 0)
        sb.jump("done")
        sb.label("full")
        sb.work_set_const(TARGET_LEVEL, HELD)
        sb.say(2, uid)
        sb.jump("done")
        sb.label("claimed")
        sb.say(4, uid)
        sb.jump("done")
        sb.label("missing")
        sb.say(0, uid)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, talk)
    actor(table, events, 0, script, 0)
    return body, patch_gen5_dialogue_table(text, messages)


def park_entrance(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, (0, 1))
    doors = [i for i, warp in enumerate(events["warps"]) if warp[2] == PAL_PARK]
    if len(doors) != 2:
        raise ValueError("Expected the two Pal Park entrance tiles")

    def setup(sb):
        sb.work_cmp_const(OPENING, CHAMP + 1)
        sb.jump_if(CMP_GE, "ready")
        for door in doors:
            sb.emit(struct.pack("<5H", 0x1D8, door, 2047, 0, 2047))
        sb.label("ready")

    for line, worker in enumerate((15, 16)):
        uid = len(table["npcs"]) + 1

        def talk(sb):
            sb.actors_pause()
            sb.face_player()
            sb.say(line, uid)
            end(sb)

        body, script, _ = append_script_entry(body, talk)
        actor(table, events, worker, script, 16, LOCAL_FLAG)
    body = show_during(body, table, 0, CHAMP + 1, on_enter=setup)
    return body, patch_gen5_dialogue_table(text, messages)


def oak(archive, zone, events, body, text, table, *, park):
    uid = len(table["npcs"]) + 1
    _, messages = scene_data(archive, zone, (0, 2, 4) if park else range(8))

    def init(sb):
        sb.flag_set(LOCAL_FLAG)
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        sb.work_cmp_const(OPENING, CHAMP + 1)
        sb.jump_if(CMP_LT, "done")
        sb.flag_get(OAK_MET)
        sb.work_cmp_const(0x8010, 0 if park else 1)
        sb.jump_if(CMP_NE, "done")
        sb.flag_reset(LOCAL_FLAG)
        if park:
            sb.work_set_const(WORK_LOCAL_SCENE, 1)
        sb.label("done")
        sb.halt()

    def welcome(sb):
        sb.actors_pause()
        for line in (0, 2, 4):
            sb.say(line, uid)
        sb.flag_set(OAK_MET)
        sb.work_set_const(WORK_LOCAL_SCENE, 0)
        sb.actor_delete(uid)
        end(sb)

    def upgrade(sb):
        sb.actors_pause()
        sb.face_player()
        sb.flag_get(UPGRADE_GIVEN)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "birds")
        sb.say(0, uid)
        sb.say(1, uid)
        gift(sb, 252, 100, failure="done", unique=False)
        sb.flag_set(UPGRADE_GIVEN)
        sb.say(2, uid)
        sb.label("birds")
        sb.work_cmp_const(BIRDS[0][0], 0)
        sb.jump_if(CMP_NE, "report")
        for work, route in BIRDS:
            start_roamer(sb, work, route)
        sb.say(3, uid)
        sb.jump("done")
        sb.label("report")
        for work, _ in BIRDS:
            sb.work_cmp_const(work, 3)
            sb.jump_if(CMP_NE, "sightings")
        sb.emit(struct.pack("<4H", 0xB8, 452, 1, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "caught")
        sb.say(6, uid)
        gift(sb, 452, 102, failure="done", unique=False)
        sb.say(7, uid)
        sb.jump("done")
        sb.label("caught")
        sb.say(5, uid)
        sb.jump("done")
        sb.label("sightings")
        sb.say(4, uid)
        sb.label("done")
        end(sb)

    body, start, _ = append_script_entry(body, init)
    body, entry, _ = append_script_entry(body, welcome if park else upgrade)
    actor(table, events, 1 if park else 0, entry, 0, LOCAL_FLAG)
    frames = [(WORK_LOCAL_SCENE, 1, entry)] if park else []
    table["trailer"] = build_init([(2, start)], frames)
    if park:
        from tools.unwritten.sinnoh_pal_park import reception

        body = reception(events, body, table, messages)
    else:
        messages[100] = "[HILBERT] obtained an Up-Grade!"
        messages[102] = "[HILBERT] received Oak’s Letter!"
        messages[101] = "There is no room in the Bag."
    return body, patch_gen5_dialogue_table(text, messages)


def deliveries(events, body, text, table):
    courier = next(
        (o for o in events["objects"] if o[1] == 193 and o[5] == 10201), None
    )
    if not courier:
        return body, text
    uid = len(table["npcs"]) + 1
    gifts = (
        (454, "the Member Card"),
        (452, "Oak’s Letter"),
        (455, "the Azure Flute"),
        (0, "a Manaphy Egg"),
        (0, "Regigigas"),
        (SECRET_KEY, "the Secret Key"),
    )
    messages = {
        100: "I have a delivery for you!",
        101: "There is no room in the Bag.",
        102: "Make room in your party and come\nback for your delivery.",
        103: "That’s everything. Enjoy your trip!",
    }

    def deliver(sb):
        sb.actors_pause()
        sb.face_player()
        for i, (item, name) in enumerate(gifts):
            sb.work_cmp_const(DELIVERY, i)
            sb.jump_if(CMP_NE, f"next{i}")
            if item == SECRET_KEY:
                sb.flag_get(SECRET_KEY_FLAG)
                sb.work_cmp_const(0x8010, 0)
                sb.jump_if(CMP_NE, f"next{i}")
            sb.say(100, uid)
            messages[110 + i] = f"[HILBERT] received {name}!"
            if item:
                gift(sb, item, 110 + i, failure="done")
                if item == SECRET_KEY:
                    sb.flag_set(SECRET_KEY_FLAG)
            else:
                if i == 3:
                    sb.emit(struct.pack("<4H", 0x10F, 0x8010, 490, 0))
                else:
                    sb.pokemon_party_add(486, 100, form=0x314F)
                sb.work_cmp_const(0x8010, 1)
                sb.jump_if(CMP_NE, "full")
                sb.narrate(110 + i)
            sb.work_set_const(DELIVERY, i + 1)
            sb.jump("done")
            sb.label(f"next{i}")
        sb.say(103, uid)
        sb.jump("done")
        sb.label("full")
        sb.say(102, uid)
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, deliver)
    actor(table, events, courier[0], entry, 0, LOCAL_FLAG)
    body = show_during(body, table, CHAMP)
    return body, patch_gen5_dialogue_table(text, messages)


def encounter(
    sb, species, level, work, uid=None, *, caught_flag=None, missed_message=None
):
    sb.emit(struct.pack("<4H", OP_WILD_BATTLE, species, level, 1))
    sb.emit(struct.pack("<2H", OP_WILD_IS_VICTORY, 0x8010))
    sb.work_cmp_const(0x8010, 1)
    sb.jump_if(CMP_NE, "lost")
    sb.emit(struct.pack("<2H", OP_WILD_RESULT, 0x8010))
    sb.emit(struct.pack("<H", OP_WILD_BATTLE_END))
    if work in (TIME, SPACE):
        sb.work_cmp_const(0x8010, WILD_RESULT_FAINTED)
        sb.jump_if(CMP_NE, "capture")
        sb.work_set_const(work, 2)
        sb.jump("done")
        sb.label("capture")
    sb.work_cmp_const(0x8010, WILD_RESULT_CAUGHT)
    if missed_message is not None:
        sb.jump_if(CMP_EQ, "capture")
        sb.work_set_const(work, 2)
        sb.narrate(missed_message)
        sb.jump("done")
        sb.label("capture")
    else:
        sb.jump_if(CMP_NE, "done")
    if caught_flag is not None:
        sb.flag_set(caught_flag)
    else:
        sb.work_set_const(work, 1)
    if uid is not None:
        sb.actor_delete(uid)
    sb.jump("done")
    sb.label("lost")
    sb.emit(struct.pack("<H", OP_WILD_BATTLE_END))
    sb.party_heal()
    sb.label("done")
    end(sb)


def rift(archive, zone, events, body, text, table, *, room):
    _, messages = scene_data(archive, zone, range(3))
    work, species = (TIME, 483) if room == DIALGA else (SPACE, 484)

    def inspect(sb):
        sb.actors_pause()
        sb.work_cmp_const(work, 0)
        sb.jump_if(CMP_EQ, "open")
        sb.narrate(2)
        end(sb)
        sb.label("open")
        sb.confirm(0, "done")
        sb.narrate(1)
        encounter(sb, species, 70, work)

    body, entry, _ = append_script_entry(body, inspect)
    for obj in events["background"]:
        table["bgs"].append(
            struct.pack("<4H3i", entry, 0, obj[8], 0, obj[2], obj[4], 48)
        )
    return body, patch_gen5_dialogue_table(text, messages)


def flute(body, text, table, base):
    def play(sb):
        sb.work_cmp_const(OPENING, CHAMP)
        sb.jump_if(CMP_LT, "done")
        sb.emit(struct.pack("<4H", 0xB8, 455, 1, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_NE, "done")
        sb.actors_pause()
        sb.confirm(117, "cancel")
        sb.map_change_warp(base + HALL, 31, 51, DIR_UP)
        sb.label("cancel")
        end(sb)
        sb.label("done")
        sb.halt()

    body, entry, _ = append_script_entry(body, play)
    table["triggers"].append(
        make_trigger_record(
            scr_id=entry, expected_val=0, work_id=ORIGIN, x=31, z=52, y_px=16
        )
    )
    return body, patch_gen5_dialogue_table(
        text, {117: "The Azure Flute is making a sound.\nWould you like to play it?"}
    )


def hall(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, (0, 1))
    uid = len(table["npcs"]) + 1

    def fight(sb):
        sb.actors_pause()
        sb.say(0, uid)
        encounter(sb, 493, 80, ORIGIN, uid)

    def init(sb):
        sb.flag_set(LOCAL_FLAG)
        sb.work_cmp_const(ORIGIN, 1)
        sb.jump_if(CMP_EQ, "done")
        sb.flag_reset(LOCAL_FLAG)
        sb.label("done")
        sb.halt()

    body, script, _ = append_script_entry(body, fight)
    actor(table, events, 0, script, 256, LOCAL_FLAG)

    def approach(sb):
        sb.player_get_dir()
        sb.work_cmp_const(0x8010, DIR_UP)
        sb.jump_if(CMP_NE, "leave")
        fight(sb)
        sb.label("leave")
        sb.halt()

    body, entry, _ = append_script_entry(body, approach)
    on_step(table, events, 2, 0, entry, y=256, work=ORIGIN)
    body, entry, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, entry)], [])
    return body, patch_gen5_dialogue_table(text, messages)


BERRY_HOUSE = 355


def berry_house(archive, zone, events, body, text, table, *, shop):
    from tools.unwritten.sinnoh_shops import friendly_shop
    from tools.unwritten.sinnoh_scripts import CARRYOVER_RECEIPTS

    raw, lines = scene_data(archive, zone, (0, 1, 2, 4, 6, 11, *range(13, 24)))
    if (
        raw.count(struct.pack("<HHI", 0x71, 0x800C, 200)) != 4
        or struct.pack("<5H", 0x1B7, 0x8004, 26, 0x26, 0x8004) not in raw
    ):
        raise ValueError("Unexpected Berry Master house rewards")
    lines.update(
        {
            3: "Try Growth Mulch on your next crop.\nYou won't have to wait as long!",
            5: "Growth Mulch speeds things up,\nbut keep an eye on the soil!",
            24: "[HILBERT] received \uf000\u0100\u0001\u0000!",
            25: "[HILBERT] received 3 Growth Mulches!",
        }
    )
    first = len(table["npcs"]) + 1
    result, choice = 0x8010, 0x8011

    def greeting(sb, bit):
        sb.actors_pause()
        sb.face_player()
        sb.emit(struct.pack("<6H", 0x29, result, CARRYOVER_RECEIPTS, 0x12, result, bit))
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_NE, "repeat")

    def receive(sb, item, quantity, bit, line):
        sb.emit(struct.pack("<4H", 0xB5, item, quantity, result))
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_EQ, "full")
        sb.emit(struct.pack("<3H", 0x13, CARRYOVER_RECEIPTS, bit))
        sb.narrate(line)
        sb.jump("done")

    def finish(sb, uid):
        sb.label("full")
        sb.say(11, uid)
        sb.label("done")
        end(sb)

    def master(sb):
        greeting(sb, 0x100)
        sb.say(0, first)
        sb.emit(struct.pack("<6H", 0xCB, choice, 26, 0x26, choice, 149))
        sb.emit(struct.pack("<HBH", 0x4F, 0, choice))
        receive(sb, choice, 1, 0x100, 24)
        sb.label("repeat")
        sb.say(1, first)
        sb.jump("done")
        finish(sb, first)

    def gardener(sb):
        greeting(sb, 0x80)
        sb.actor_msg(2, first + 1)
        sb.yes_no()
        sb.actor_msg_close()
        sb.work_cmp_const(0x8020, 0)
        sb.jump_if(CMP_NE, "no")
        sb.say(3, first + 1)
        receive(sb, 95, 3, 0x80, 25)
        sb.label("no")
        sb.say(4, first + 1)
        sb.jump("done")
        sb.label("repeat")
        sb.say(5, first + 1)
        sb.jump("done")
        finish(sb, first + 1)

    def select(sb):
        sb.list_menu_top_right(res_var=choice, y=1, cancellable=1)
        for n in range(5):
            sb.list_menu_add(19 + n, n)
        sb.list_menu_show()
        sb.work_cmp_const(choice, 4)
        sb.jump_if(CMP_GE, "exit")

    def vendor(sb):
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        friendly_shop(sb, shop)
        end(sb)

    def book(sb):
        sb.actors_pause()
        sb.narrate(13)
        sb.label("menu")
        sb.narrate(14)
        select(sb)
        for n in range(4):
            sb.work_cmp_const(choice, n)
            sb.jump_if(CMP_NE, f"skip{n}")
            sb.narrate(15 + n)
            sb.jump("menu")
            sb.label(f"skip{n}")
        sb.label("exit")
        end(sb)

    for obj, fn in enumerate((master, gardener, vendor)):
        body, entry, _ = append_script_entry(body, fn)
        actor(table, events, obj, entry, 0)
    body, entry, _ = append_script_entry(body, book)
    x, z = events["objects"][3][12:14]
    table["bgs"].append(struct.pack("<4H3i", entry, 0, 4, 0, x, z, 0))
    return body, patch_gen5_dialogue_table(text, lines)


def signposts(archive, zone, objects, body, text, table, height):
    from tools.unwritten.base_lib import decode_gen5_text
    from tools.unwritten.field_events import entry_offset
    from tools.unwritten.import_sinnoh_maps import is_sign
    from tools.unwritten import sinnoh_moon as moon

    signs = [o for o in objects if is_sign(o)]
    if not signs:
        return body, text
    raw = archive.read(f"scripts/{zone['script']}.bin")
    bank = archive.read(f"messages/{zone['text']}.bin")
    first = len(decode_gen5_text(text))
    lines = {}
    scripts = {}
    for obj in signs:
        x, z = obj[12:14]
        source = obj[5]
        if source not in scripts:
            pos = entry_offset(raw, source - 1)
            op = struct.unpack_from("<H", raw, pos)[0]
            name = {205: "[HILBERT]", 206: "Barry", 207: "Dawn"}.get(op)
            if name:
                pos += 3
            elif op == 0x35C:
                pos += 8
            harbor = False
            if raw[pos : pos + 2] == b"\x36\x00":
                index = raw[pos + 2]
            elif (
                raw[pos : pos + 2] == b"\x37\x00"
                and raw[pos + 10 : pos + 12] == b"\x3a\x00"
            ):
                index = raw[pos + 12]
            elif op == 0x1A and raw[pos + 29 : pos + 32] == b"\x3a\x00\x2a":
                harbor = True
                index = 41
            else:
                raise ValueError(f"Unknown sign script {zone['script']}/{source}")

            line = first + len(lines)
            words = dialogue(message_words(bank, index), names=(name,) if name else ())
            if words.startswith("The Pokétch Company"):
                words = "Jubilife Quiz Club\nThree clowns, three questions!"
            elif words.startswith("Underground Man"):
                words = "Fossil Collector’s House\nTrade Star Pieces for Fossils!"
            lines[line] = words.replace("with your Sprayduck.", "to keep it moist.")
            if harbor:
                lines[line + 1] = dialogue(message_words(bank, 42))

            def read(sb):
                sb.se_play()
                sb.actors_pause()
                if harbor:
                    sb.work_cmp_const(moon.QUEST, moon.HEALED)
                    sb.jump_if(CMP_NE, "faded")
                    sb.emit(struct.pack("<4H", 0xB8, 454, 1, 0x8010))
                    sb.work_cmp_const(0x8010, 1)
                    sb.jump_if(CMP_NE, "faded")
                    sb.narrate(line + 1)
                    sb.jump("done")
                    sb.label("faded")
                sb.narrate(line)
                sb.label("done")
                end(sb)

            body, scripts[source], _ = append_script_entry(body, read)
        table["bgs"].append(
            struct.pack("<4H3i", scripts[source], 0, 4, 0, x, z, height(x, z))
        )
    return body, patch_gen5_dialogue_table(text, lines)


def notebooks(archive, zone, objects, body, text, table, *, room):
    bank = archive.read(f"messages/{zone['text']}.bin")
    lines = {}
    for obj in objects:
        if obj[1] != 183:
            continue
        start, last = {
            (29, 12): (27, 27),
            (306, 6): (3, 6),
            (571, 6): (34, 34),
            (571, 10): (38, 47),
        }[room, obj[5]]
        for line in range(start, last + 1):
            words = message_words(bank, line)
            if room == 306 and line in (5, 6):
                # The stolen plates use Platinum's red ink command.
                for j in reversed([k for k, w in enumerate(words) if w == 0xFFFE]):
                    if words[j + 1 : j + 3] != [0xFF00, 1]:
                        raise ValueError("Unexpected inscription control")
                    del words[j : j + 4]
            lines[line] = dialogue(words, names=("[HILBERT]",))

        def read(sb):
            sb.actors_pause()
            for line in range(start, last):
                if room == 306 and line == 4:
                    continue
                sb.confirm(line, "close")
            sb.narrate(last)
            sb.label("close")
            if room == 306:
                sb.narrate(4)
            end(sb)

        body, entry, _ = append_script_entry(body, read)
        table["bgs"].append(struct.pack("<4H3i", entry, 0, 4, 0, *obj[12:14], 0))
    return body, patch_gen5_dialogue_table(text, lines)
