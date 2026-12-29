"""Route 209, Solaceon Town and the approach to Veilstone."""

import struct
from functools import partial

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.field_events import entry_offset
from tools.unwritten.kanto import OP_WILD_BATTLE, OP_WILD_BATTLE_END, OP_WILD_IS_VICTORY
from tools.unwritten.sinnoh_defog import ITEM as DEFOG
from tools.unwritten.sinnoh_grotto import GROTTO_BATTLES, TOWER_TARGET
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.sinnoh_actors import ACTOR_BASE, BARRY, SCENE_ACTOR_BASE
from tools.unwritten import sinnoh_chase as chase
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_scripts import dialogue, gift
from tools.unwritten.sinnoh_twinleaf import OPENING, movement_group
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    ACTOR_UID_PLAYER,
    UNWRITTEN_WORK_STORY_ACTION,
    CMP_EQ,
    CMP_GE,
    CMP_LT,
    CMP_NE,
    DIR_DOWN,
    DIR_UP,
)

ROUTE_209, TOWN, ROUTE_210, ROUTE_215 = 356, 433, 362, 382
ARRIVAL = 54
PSYDUCK_GONE = 0x4556
OLD_ROD, GOOD_ROD = 445, 446
ROUTE_218_GATE = 389
KEYSTONE = 111
RESTORED = 0x454E


def rod_offer(archive, zone, events, body, messages, table, rod):
    bank = archive.read(f"messages/{zone['text']}.bin")
    early = rod == OLD_ROD
    name = "Old Rod" if early else "Good Rod"
    for line in (2,) if early else (10, 11):
        words = message_words(bank, line)
        at = words.index(0xFFFE)
        if words[at : at + 5] != [0xFFFE, 0x108, 2, 0, 0]:
            raise ValueError("Unexpected rod name")
        words[at + 1] = 0x103
        messages[line] = dialogue(words, names=("A Good Rod" if line == 10 else name,))
    messages.update(
        {
            100: f"[HILBERT] obtained {'an' if early else 'a'} {name}!",
            101: "There is no room in the Bag.",
        }
    )
    uid = len(table["npcs"]) + 1

    def offer(sb):
        sb.actors_pause()
        sb.face_player()
        sb.emit(struct.pack("<4H", 0xB8, rod, 1, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "reward")
        sb.confirm(1 if early else 10, "no")
        sb.say(2 if early else 11, uid)
        sb.label("reward")
        gift(
            sb,
            rod,
            100,
            failure="done",
            alternate=(messages, 6, "a Net Ball")
            if early
            else (messages, 7, "a Dive Ball"),
        )
        sb.label("help")
        sb.confirm(3 if early else 12, "tips")
        sb.say(5 if early else 14, uid)
        sb.jump("done")
        sb.label("tips")
        sb.say(6 if early else 15, uid)
        sb.jump("done")
        sb.label("no")
        sb.say(4 if early else 13, uid)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, offer)
    actor(table, events, 1 if early else 28, script, 0 if early else 32)
    return body


def route218_gate(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, (1, 3, 4, 5, 6))
    body = rod_offer(archive, zone, events, body, messages, table, OLD_ROD)
    return body, patch_gen5_dialogue_table(text, messages)


def route209(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, (*range(1, 10), *range(12, 16)))
    tower = raw[entry_offset(raw, 1) : entry_offset(raw, 2)]
    if struct.pack("<3H", 0x124, 442, 25) not in tower:
        raise ValueError("Unexpected Hallowed Tower encounter")

    def inspect(sb):
        sb.actors_pause()
        sb.flag_get(RESTORED)
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "restored")
        sb.emit(struct.pack("<4H", 0xB8, KEYSTONE, 1, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "empty")
        sb.confirm(2, "done")
        sb.emit(struct.pack("<4H", 0xB6, KEYSTONE, 1, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "empty")
        sb.flag_set(RESTORED)
        sb.narrate(3)
        sb.jump("done")
        sb.label("empty")
        sb.narrate(1)
        sb.jump("done")
        sb.label("restored")
        for line, threshold in enumerate((8, 15, 22, 29, TOWER_TARGET), 4):
            sb.work_cmp_const(GROTTO_BATTLES, threshold)
            sb.jump_if(CMP_LT, f"hint{line}")
        sb.narrate(9)
        sb.emit(struct.pack("<4H", OP_WILD_BATTLE, 442, 25, 1))
        sb.emit(struct.pack("<2H", OP_WILD_IS_VICTORY, 0x8010))
        sb.emit(struct.pack("<H", OP_WILD_BATTLE_END))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "lost")
        sb.flag_reset(RESTORED)
        sb.work_set_const(GROTTO_BATTLES, 0)
        sb.jump("done")
        sb.label("lost")
        sb.party_heal()
        sb.jump("done")
        for line in range(4, 9):
            sb.label(f"hint{line}")
            sb.narrate(line)
            sb.jump("done")
        sb.label("done")
        end(sb)

    body = rod_offer(archive, zone, events, body, messages, table, GOOD_ROD)
    body, entry, _ = append_script_entry(body, inspect)
    tiles = [(o[2], o[4]) for o in events["background"] if o[0] == 2]
    if len(tiles) != 4:
        raise ValueError("Unexpected Hallowed Tower footprint")
    for x, z in tiles:
        table["bgs"].append(struct.pack("<4H3i", entry, 0, 4, 0, x, z, 32))
    return body, patch_gen5_dialogue_table(text, messages)


DAY_CARE = 437


def fan_gift(body, table, events, obj, height, bit, item, line):
    from tools.unwritten.sinnoh_scripts import CARRYOVER_RECEIPTS

    uid = len(table["npcs"]) + 1

    def offer(sb):
        sb.actors_pause()
        sb.face_player()
        sb.emit(struct.pack("<6H", 0x29, 0x8010, CARRYOVER_RECEIPTS, 0x12, 0x8010, bit))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "repeat")
        sb.say(line, uid)
        sb.emit(struct.pack("<4H", 0xB5, item, 1, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "full")
        sb.emit(struct.pack("<3H", 0x13, CARRYOVER_RECEIPTS, bit))
        sb.narrate(line + 1)
        sb.jump("repeat")
        sb.label("full")
        sb.say(103, uid)
        sb.jump("done")
        sb.label("repeat")
        sb.say(line + 2, uid)
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, offer)
    actor(table, events, obj, entry, height)
    return body


def day_care(archive, zone, events, body, text, table):
    actor(table, events, 0, 2201, 0)
    body = fan_gift(body, table, events, 1, 0, 0x200, 229, 100)
    return body, patch_gen5_dialogue_table(
        text,
        {
            100: "I love raising Pokémon Eggs!\nHere, take this Everstone.",
            101: "[HILBERT] received an Everstone!",
            102: "A parent holding an Everstone can\npass its nature on to the baby.",
            103: "Make some room in your Bag first.",
        },
    )


def town(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, range(3), names=("Barry", "[HILBERT]"))
    start = entry_offset(raw, 11)
    uid = SCENE_ACTOR_BASE
    group = {255: ACTOR_UID_PLAYER, 18: uid}

    def arrive(sb):
        sb.actors_pause()
        movement_group(sb, raw, start + 2, group)
        sb.player_get_pos()
        sb.actor_new(0x8010, 661, DIR_DOWN, uid, BARRY)
        sb.actor_set_gpos(uid, 0x8010, 2, 661, DIR_DOWN)
        for line, at in enumerate((42, 65, 84)):
            movement_group(sb, raw, start + at, group)
            sb.say(line, uid)
        movement_group(sb, raw, start + 99, group)
        sb.actor_delete(uid)
        sb.work_set_const(OPENING, ARRIVAL + 1)
        end(sb)

    body, script, _ = append_script_entry(body, arrive)
    on_step(table, events, 12, ARRIVAL, script, y=32)
    actor(table, events, 3, 2200, 32)
    body = fan_gift(body, table, events, 8, 32, 0x400, 11, 100)
    messages.update(
        {
            100: "Every Pokémon has a story. Start\na new one with this Luxury Ball!",
            101: "[HILBERT] received a Luxury Ball!",
            102: scene_data(archive, zone, [11])[1][11],
            103: "Make some room in your Bag first.",
        }
    )
    return body, patch_gen5_dialogue_table(text, messages)


def road(archive, zone, events, body, text, table, *, north):
    line, obj, height, item, tm = (
        (7, 21, 48, 1035, "TM107") if north else (1, 23, 64, 393, "TM66")
    )
    _, messages = scene_data(archive, zone, (line, line + 1))
    messages.update(
        {100: f"[HILBERT] obtained {tm}!", 101: "There is no room in the Bag."}
    )
    uid = len(table["npcs"]) + 1

    def offer(sb):
        sb.actors_pause()
        sb.face_player()
        sb.emit(struct.pack("<4H", 0xB8, item, 1, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "reward")
        sb.say(line, uid)
        sb.label("reward")
        gift(sb, item, 100, failure="done", alternate=(messages, 51, "a PP Up"))
        sb.label("repeat")
        sb.say(line + 1, uid)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, offer)
    actor(table, events, obj, script, height)
    if north:
        raw, duck = scene_data(archive, zone, range(6))
        messages.update(duck)
        messages[102] = "[HILBERT] obtained the Old Charm!"
        start = entry_offset(raw, 0)
        first = len(table["npcs"]) + 1
        ducks = {obj: first + i for i, obj in enumerate((19, 26, 27, 28))}
        cynthia = SCENE_ACTOR_BASE

        def blocked(sb):
            sb.actors_pause()
            sb.work_cmp_const(OPENING, chase.DUCKS)
            sb.jump_if(CMP_NE, "blocked")
            sb.emit(struct.pack("<4H", 0xB8, chase.SECRET_POTION, 1, 0x8010))
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_NE, "blocked")
            sb.confirm(1, "done")
            sb.narrate(2)
            for offset in (102, 136):
                movement_group(sb, raw, start + offset, ducks)
            for uid in ducks.values():
                sb.actor_delete(uid)
            sb.player_get_pos()
            sb.work_cmp_const(0x8010, 560)
            sb.jump_if(CMP_NE, "right")
            for x in (560, 561):
                if x == 561:
                    sb.label("right")
                sb.actor_new(x, 596, DIR_UP, cynthia, ACTOR_BASE + 138)
                sb.actor_set_gpos(cynthia, x, 2, 596, DIR_UP)
                if x == 560:
                    sb.jump("arrive")
            sb.label("arrive")
            group = {20: cynthia, 255: ACTOR_UID_PLAYER}
            movement_group(sb, raw, start + 278, group)
            movement_group(sb, raw, start + 288, group)
            sb.confirm(3, "insist")
            sb.jump("accept")
            sb.label("insist")
            sb.confirm(5, "insist")
            sb.label("accept")
            gift(sb, chase.OLD_CHARM, 102, failure="retry")
            sb.emit(struct.pack("<4H", 0xB6, chase.SECRET_POTION, 1, 0x8010))
            sb.flag_set(PSYDUCK_GONE)
            sb.work_set_const(OPENING, chase.CHARM)
            sb.say(4, cynthia)
            movement_group(sb, raw, start + 423, group)
            sb.actor_delete(cynthia)
            sb.jump("done")
            sb.label("retry")
            sb.actor_delete(cynthia)
            for uid in ducks.values():
                sb.actor_add(uid)
            sb.jump("done")
            sb.label("blocked")
            sb.narrate(0)
            sb.label("done")
            end(sb)

        body, script, _ = append_script_entry(body, blocked)
        for obj in ducks:
            actor(table, events, obj, script, 32, PSYDUCK_GONE)
    return body, patch_gen5_dialogue_table(text, messages)


RUINS_HIKER, LOST_TOWER = 229, 361
SHARD, REFUSED, TOWER_SPELL_TAG, TOWER_CLEANSE_TAG = range(0x6019, 0x601D)


def hiker(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, range(6))
    messages[100] = "[HILBERT] received a Green Shard!"
    messages[101] = "There is no room in the Bag."
    uid = len(table["npcs"]) + 1

    def lend(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(SHARD, 1)
        sb.jump_if(CMP_EQ, "thanks")
        sb.work_cmp_const(REFUSED, 1)
        sb.jump_if(CMP_EQ, "ask")
        sb.emit(struct.pack("<4H", 0xB8, DEFOG, 1, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "found")
        sb.say(0, uid)
        sb.jump("done")
        sb.label("found")
        sb.say(1, uid)
        sb.label("ask")
        sb.confirm(2, "decline")
        sb.say(3, uid)
        gift(sb, 75, 100, failure="done", unique=False)
        sb.work_set_const(SHARD, 1)
        sb.jump("done")
        sb.label("decline")
        sb.work_set_const(REFUSED, 1)
        sb.say(4, uid)
        sb.jump("done")
        sb.label("thanks")
        sb.say(5, uid)
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, lend)
    actor(table, events, 0, entry, 16)
    return body, patch_gen5_dialogue_table(text, messages)


def tower_top(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, range(6))
    messages[101] = "There is no room in the Bag."
    for obj, (item, receipt, name) in enumerate(
        (
            (247, TOWER_SPELL_TAG, "Spell Tag"),
            (224, TOWER_CLEANSE_TAG, "Cleanse Tag"),
        )
    ):
        uid = len(table["npcs"]) + 1
        line = 3 * obj
        messages[102 + obj] = f"[HILBERT] received a {name}!"

        def talk(sb):
            sb.actors_pause()
            sb.face_player()
            sb.work_set_const(UNWRITTEN_WORK_STORY_ACTION, 0x160)
            sb.work_cmp_const(UNWRITTEN_WORK_STORY_ACTION, 1)
            sb.jump_if(CMP_NE, "fog")
            sb.work_cmp_const(receipt, 1)
            sb.jump_if(CMP_EQ, "thanks")
            sb.say(line, uid)
            gift(sb, item, 102 + obj, failure="done", unique=False)
            sb.work_set_const(receipt, 1)
            sb.label("thanks")
            sb.say(line + 1, uid)
            sb.jump("done")
            sb.label("fog")
            sb.say(line + 2, uid)
            sb.label("done")
            end(sb)

        body, entry, _ = append_script_entry(body, talk)
        actor(table, events, obj, entry, 0)
    return body, patch_gen5_dialogue_table(text, messages)


NEWS_OFFICE = 439
ASSIGNMENT = 0x508F
MISSED, READY, PAID, HELD, OVERDUE = 2000, 2001, 2002, 2100, 2200


def newspaper(archive, zone, events, body, text, table):
    raw, messages = scene_data(archive, zone, (0, 1, 3, 5, 6, 7, 9, 10, *range(12, 18)))
    bank = archive.read(f"messages/{zone['text']}.bin")
    name = "\uf000\u0100\u0001\u0000"
    for line in (2, 4, 8):
        messages[line] = dialogue(message_words(bank, line), species_name=name)
    for n, title in enumerate(
        ("Dusk Ball", "Heal Ball", "Quick Ball", "Dive Ball", "Quit")
    ):
        messages[18 + n] = title
    messages[23] = f"[HILBERT] received three {name}s\nand a Heart Scale!"
    messages[24] = "Come back with a Pokémon in your party!"
    # Reforged has twelve equal-weight prize subroutines in the editor's script.
    balls = [
        item
        for op, dest, item, ret in struct.iter_unpack("<4H", raw[393:489])
        if (op, dest, ret) == (40, 0x8004, 27)
    ]
    if balls != [2, 3, 4, 6, 7, 8, 9, 10, 11, 13, 14, 15]:
        raise ValueError("Unexpected News Press reward list")
    editor = len(table["npcs"]) + 1
    result, slot, count, ball = range(0x8010, 0x8014)

    def request(sb):
        sb.actors_pause()
        sb.face_player()
        for state, label in (
            (0, "welcome"),
            (MISSED, "late"),
            (READY, "new"),
            (PAID, "tomorrow"),
        ):
            sb.work_cmp_const(ASSIGNMENT, state)
            sb.jump_if(CMP_EQ, label)
        sb.work_cmp_const(ASSIGNMENT, HELD)
        sb.jump_if(CMP_GE, "collect")
        sb.say(3, editor)
        sb.emit(struct.pack("<3H", 0x103, count, 0))
        sb.work_set_const(slot, 0)
        sb.label("check")
        sb.emit(struct.pack("<3H", 0x1A, slot, count))
        sb.jump_if(CMP_GE, "missing")
        sb.emit(struct.pack("<3H", 0x102, result, slot))
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_NE, "next")
        sb.emit(struct.pack("<4H", 0x110, result, slot, 5))
        sb.emit(struct.pack("<3H", 0x1A, result, ASSIGNMENT))
        sb.jump_if(CMP_EQ, "show")
        sb.label("next")
        sb.emit(struct.pack("<3H", 0x26, slot, 1))
        sb.jump("check")
        sb.label("missing")
        sb.emit(struct.pack("<HBH", 0x57, 0, ASSIGNMENT))
        sb.say(8, editor)
        sb.jump("done")
        sb.label("late")
        sb.say(9, editor)
        sb.work_set_const(ASSIGNMENT, READY)
        sb.jump("done")
        sb.label("welcome")
        sb.say(0, editor)
        sb.jump("draw")
        sb.label("new")
        sb.say(1, editor)
        sb.label("draw")
        sb.work_set_const(UNWRITTEN_WORK_STORY_ACTION, 0x1E4)
        sb.work_cmp_const(UNWRITTEN_WORK_STORY_ACTION, 0)
        sb.jump_if(CMP_EQ, "empty")
        sb.emit(struct.pack("<3H", 0x29, ASSIGNMENT, UNWRITTEN_WORK_STORY_ACTION))
        sb.emit(struct.pack("<HBH", 0x57, 0, ASSIGNMENT))
        sb.say(2, editor)
        sb.jump("done")
        sb.label("show")
        sb.emit(struct.pack("<HBH", 0x57, 0, ASSIGNMENT))
        sb.say(4, editor)
        sb.emit(struct.pack("<3H", 0xCB, result, len(balls)))
        for n, item in enumerate(balls):
            sb.work_set_const(ASSIGNMENT, HELD + item)
            sb.work_cmp_const(result, n)
            sb.jump_if(CMP_EQ, "pay")
        sb.label("collect")
        sb.say(7, editor)
        sb.label("pay")
        sb.emit(struct.pack("<6H", 0x29, ball, ASSIGNMENT, 0x27, ball, HELD))
        sb.work_cmp_const(ASSIGNMENT, OVERDUE)
        sb.jump_if(CMP_LT, "scale")
        sb.emit(struct.pack("<3H", 0x27, ball, OVERDUE - HELD))
        sb.label("scale")
        sb.emit(struct.pack("<4H", 0xB5, 93, 1, result))
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_EQ, "full")
        sb.emit(struct.pack("<4H", 0xB5, ball, 3, result))
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_NE, "paid")
        # Both items can need the final free Bag slot. Undo the scale if the balls fail.
        sb.emit(struct.pack("<4H", 0xB6, 93, 1, result))
        sb.label("full")
        sb.say(6, editor)
        sb.jump("done")
        sb.label("paid")
        sb.emit(struct.pack("<HBH", 0x4D, 0, ball))
        sb.narrate(23)
        sb.work_cmp_const(ASSIGNMENT, OVERDUE)
        sb.jump_if(CMP_LT, "today")
        sb.work_set_const(ASSIGNMENT, READY)
        sb.jump("done")
        sb.label("today")
        sb.work_set_const(ASSIGNMENT, PAID)
        sb.say(5, editor)
        sb.jump("done")
        sb.label("empty")
        sb.say(24, editor)
        sb.jump("done")
        sb.label("tomorrow")
        sb.say(10, editor)
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, request)
    actor(table, events, 0, entry, 0)

    def roundup(sb):
        sb.actors_pause()
        sb.se_play()
        sb.narrate(12)
        sb.label("menu")
        sb.system_msg(13)
        sb.list_menu_top_right(res_var=result, y=1, cancellable=1)
        for n in range(5):
            sb.list_menu_add(18 + n, n)
        sb.list_menu_show()
        sb.system_msg_close()
        for n in range(4):
            sb.work_cmp_const(result, n)
            sb.jump_if(CMP_NE, f"skip{n}")
            sb.narrate(14 + n)
            sb.jump("menu")
            sb.label(f"skip{n}")
        end(sb)

    body, entry, _ = append_script_entry(body, roundup)
    (rack,) = events["background"]
    table["bgs"].append(struct.pack("<4H3i", entry, 0, rack[8], 0, rack[2], rack[4], 0))
    return body, patch_gen5_dialogue_table(text, messages)


SCENES = {
    NEWS_OFFICE: newspaper,
    DAY_CARE: day_care,
    RUINS_HIKER: hiker,
    LOST_TOWER: tower_top,
    ROUTE_209: route209,
    ROUTE_218_GATE: route218_gate,
    TOWN: town,
    ROUTE_210: partial(road, north=True),
    ROUTE_215: partial(road, north=False),
}
