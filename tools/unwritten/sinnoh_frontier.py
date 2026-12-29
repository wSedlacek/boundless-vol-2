"""Snowpoint ferry and the Fight Area team battle."""

import struct
from tools.story.cinematic_director import walk_cmd
from tools.unwritten.field_events import entry_offset
from tools.unwritten.sinnoh_scripts import CARRYOVER_RECEIPTS, gift
from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.kanto import build_init, LOCAL_FLAG, WORK_LOCAL_SCENE
from tools.unwritten.sinnoh_actors import ACTOR_BASE, BARRY, SCENE_ACTOR_BASE
from tools.unwritten.sinnoh_jubilife import tag_battle
from tools.unwritten.sinnoh_league import CHAMP
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_trainers import FRONTIER_TEAMS
from tools.unwritten.sinnoh_twinleaf import OPENING, movement_group, show_during
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    CMP_LT,
    CMP_EQ,
    CMP_NE,
    DIR_DOWN,
    DIR_UP,
    DIR_LEFT,
    DIR_RIGHT,
    ACTOR_UID_PLAYER,
    make_npc_record,
    UNWRITTEN_WORK_STORY_ACTION as ACTION,
)


TRAINER_BASE = 329
SET_BASE = 1658
TRAINERS = "a/2/1/2"
SETS = "a/2/1/1"


# Native archive 211, files 3090 through 3095, in load order.
ARTWORK = (
    ("panels", 3 * (32 + 32 * 800)),
    ("board", 32 + 768 * 32),
    ("hall_ui", 25952),
    ("factory_ui", 51072),
    ("castle_ui", 24672),
    ("slot_guides", 2 * (32 + 5 * 2048)),
)


def install_rosters(rom, archive, pak):
    from ndspy.narc import NARC
    from tools.unwritten.sinnoh_trainers import (
        CLASSES,
        FRONTIER_SLOTS,
        trainer_name,
        message_words,
    )

    trainers = pak.load_narc(rom, TRAINERS)
    sets = pak.load_narc(rom, SETS)
    system = pak.load_narc(rom, "a/0/0/2")
    pools = NARC(archive.read("frontier/pl_btdtr.narc")).files
    parties = NARC(archive.read("frontier/pl_btdpm.narc")).files
    if (len(trainers), len(sets), len(pools), len(parties)) != (
        TRAINER_BASE + 1,
        SET_BASE,
        315,
        951,
    ) or parties[0] != bytes(16):
        raise ValueError("Unexpected Battle Subway or Frontier bank sizes")

    # BSubwayPokemonData is byte-compatible. Set zero is a sentinel.
    for row in parties[1:]:
        species, *moves, ev, nature, item, form = struct.unpack("<5HBBHH", row)
        if not (
            1 <= species <= 493
            and all(1 <= m <= 467 for m in moves)
            and 0 < ev < 64
            and nature < 25
            and item <= 327
            and not form
        ):
            raise ValueError("Invalid Reforged Frontier Pokémon")
        sets.append(row)
    ranges = archive.read("frontier/ranges.bin")
    if len(ranges) != 64 or any(
        not 0 <= low < high < 300 for low, high in struct.iter_unpack("<HH", ranges)
    ):
        raise ValueError("Invalid Battle Tower room ranges")
    sets.append(ranges)
    factory = archive.read("frontier/factory.bin")
    if len(factory) != 304 or any(
        not 0 <= lo < hi < 300 for lo, hi in struct.iter_unpack("<HH", factory[:64])
    ):
        raise ValueError("Invalid Factory trainer ranges")
    for index, (limit, lo, hi, iv, lift) in enumerate(
        struct.iter_unpack("<HHHBB", factory[64:])
    ):
        if not (
            limit == (100, 120, 140, 160, 180, 200, 220, 300, 310, 311)[index % 10]
            and 1 <= lo < hi <= 950
            and iv <= 31
            and lift <= 1
        ):
            raise ValueError(f"Invalid Factory set range {index}")
    sets.append(factory)
    hall = archive.read("frontier/hall.bin")
    entries = NARC(archive.read("frontier/hall.narc")).files
    if len(hall) != 1984 or len(entries) != 478 or entries[0] != bytes(16):
        raise ValueError("Unexpected Battle Hall table size")
    types = list(struct.iter_unpack("<HBB", hall[76:]))
    for (species, first, second), row in zip(types, entries[1:], strict=True):
        if (
            len(row) != 16
            or struct.unpack_from("<H", row)[0] != species
            or max(first, second) > 17
        ):
            raise ValueError(f"Invalid Hall set for species {species}")
    for low, high in struct.iter_unpack("<HH", hall[:56]):
        if not 1 <= low <= high <= 477:
            raise ValueError("Invalid Hall opponent range")
    sets.append(hall)
    sets.extend(entries[1:])
    from tools.unwritten.sinnoh_castle import validate_tables

    castle = archive.read("frontier/castle.bin")
    validate_tables(castle)
    sets.append(castle)
    arcade = archive.read("frontier/arcade.bin")
    if len(arcade) != 156 or arcade[-1]:
        raise ValueError("Unexpected Battle Arcade table size")
    sets.append(arcade)
    for name, length in ARTWORK:
        raw = archive.read(f"frontier/{name}.bin")
        if len(raw) != length:
            raise ValueError(f"Invalid Battle Frontier artwork for {name}")
        sets.append(raw)
    classes = CLASSES | {k: v[0] for k, v in FRONTIER_SLOTS.items()}
    for i, row in enumerate(pools):
        cls, n = struct.unpack_from("<HH", row)
        ids = struct.unpack_from(f"<{n}H", row, 4)
        if (
            # Argenta and Thorton draw from their facility pools.
            (n == 0) != (307 <= i <= 310)
            or row[4 + n * 2 :] != bytes(2 * (n % 2))
            or not all(0 < k < len(parties) for k in ids)
        ):
            raise ValueError(f"Invalid Frontier pool {i}")
        trainers.append(
            struct.pack(f"<{2 + n}H", classes[cls], n, *(SET_BASE + k - 1 for k in ids))
        )
    for src, dst, mult in ((21, 15, 1), (614, 376, 3)):
        bank = archive.read(f"messages/{src}.bin")
        base = TRAINER_BASE * mult
        if (
            struct.unpack_from("<H", system[dst], 2)[0] != base
            or struct.unpack_from("<H", bank)[0] != len(pools) * mult
        ):
            raise ValueError("Frontier trainer text is out of sync")
        system[dst] = patch_gen5_dialogue_table(
            system[dst],
            {
                base + i: trainer_name(message_words(bank, i))
                for i in range(len(pools) * mult)
            },
        )
    pak.save_narc(rom, SETS, sets)
    pak.save_narc(rom, TRAINERS, trainers)
    pak.save_narc(rom, "a/0/0/2", system)


VICTORY_ROAD = 244
ADMITTED = 0x4584
SNOWPOINT, FIGHT_AREA = 165, 188
NATIONAL, ARRIVAL, FRONTIER = range(CHAMP + 1, CHAMP + 4)


def collector(archive, zone, events, body, text, table):
    _, messages = scene_data(archive, zone, (0, 1))
    uid = len(table["npcs"]) + 1

    def talk(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_cmp_const(OPENING, CHAMP)
        sb.jump_if(CMP_LT, "league")
        sb.say(1, uid)
        sb.jump("done")
        sb.label("league")
        sb.say(0, uid)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, talk)
    actor(table, events, 11, script, -16, LOCAL_FLAG)
    body = show_during(body, table, 0, NATIONAL)
    return body, patch_gen5_dialogue_table(text, messages)


def port(archive, zone, events, body, text, table, *, base, trainers, outward):
    sailor = len(table["npcs"]) + 1
    ask = 10 if outward else 38
    lines = [ask, ask + 1, ask + 2]
    if outward:
        lines.extend((*range(5), 13, 15, 16, 17))
    else:
        lines.extend([*range(29), 42, 44, 45, 46])
    raw, messages = scene_data(archive, zone, lines, names=("Barry", "[HILBERT]"))
    messages[100] = "Board the ship?"
    messages[101] = "Visit Professor Rowan in Sandgem\nTown before you sail."

    def farewell(sb):
        start = entry_offset(raw, 11)
        cynthia = SCENE_ACTOR_BASE
        cast = {10: cynthia, 255: ACTOR_UID_PLAYER}
        sb.actor_new(366, 241, DIR_DOWN, cynthia, ACTOR_BASE + 138)
        movement_group(sb, raw, start + 132, cast)
        sb.say(15, cynthia)
        movement_group(sb, raw, start + 145, cast)
        movement_group(sb, raw, start + 157, cast)
        sb.say(16, cynthia)
        movement_group(sb, raw, start + 178, cast)
        sb.say(17, cynthia)
        movement_group(sb, raw, start + 193, cast)
        sb.actor_delete(cynthia)
        movement_group(sb, raw, start + 207, cast)

    def sail(sb):
        sb.actors_pause()
        sb.face_player()
        if outward:
            sb.work_cmp_const(OPENING, CHAMP)
            sb.jump_if(CMP_LT, "early")
            sb.jump_if(CMP_EQ, "lab")
        sb.say(ask, sailor)
        sb.confirm(100, "stay")
        if outward:
            sb.work_cmp_const(OPENING, NATIONAL)
            sb.jump_if(CMP_NE, "board")
            farewell(sb)
            sb.label("board")
            sb.say(ask + 1, sailor)
            sb.map_change_warp(base + FIGHT_AREA, 623, 434, DIR_RIGHT)
            end(sb)
            sb.label("early")
            sb.say(13, sailor)
            end(sb)
            sb.label("lab")
            sb.say(101, sailor)
            end(sb)
        else:
            sb.say(ask + 1, sailor)
            sb.map_change_warp(base + SNOWPOINT, 356, 246, DIR_UP)
            end(sb)
        sb.label("stay")
        sb.say(ask + 2, sailor)
        end(sb)

    body, script, _ = append_script_entry(body, sail)
    actor(table, events, 8 if outward else 18, script, 16)
    if outward:
        guard = len(table["npcs"]) + 1

        def gate(sb):
            sb.actors_pause()
            sb.work_cmp_const(OPENING, NATIONAL)
            sb.jump_if(CMP_LT, "closed")
            sb.say(1, guard)
            sb.actor_new(366, 200, DIR_UP, SCENE_ACTOR_BASE, ACTOR_BASE + 131)
            sb.say(3, SCENE_ACTOR_BASE)
            sb.say(4, SCENE_ACTOR_BASE)
            sb.actor_delete(SCENE_ACTOR_BASE)
            sb.flag_set(ADMITTED)
            sb.work_set_const(WORK_LOCAL_SCENE, 1)
            end(sb)
            sb.label("closed")
            sb.say(0, guard)
            sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(DIR_DOWN, 1)])
            sb.actor_move_wait()
            end(sb)

        def greet(sb):
            sb.actors_pause()
            sb.face_player()
            sb.say(2, guard)
            end(sb)

        def enter(sb):
            sb.flag_get(ADMITTED)
            sb.work_set_const(WORK_LOCAL_SCENE, 0)
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_EQ, "ready")
            sb.work_set_const(WORK_LOCAL_SCENE, 1)
            sb.label("ready")
            sb.halt()

        body, entry, _ = append_script_entry(body, greet)
        actor(table, events, 6, entry, 32)
        body, entry, _ = append_script_entry(body, gate)
        on_step(table, events, 3, 0, entry, y=32, work=WORK_LOCAL_SCENE)
        body, entry, _ = append_script_entry(body, enter)
        table["trailer"] = build_init([(2, entry)], [])
        return body, patch_gen5_dialogue_table(text, messages)
    fisherman = len(table["npcs"]) + 1
    messages.update(
        {
            101: "There is no room in the Bag.",
            102: "Would you like the Super Rod?",
            103: "[HILBERT] received the Super Rod!",
        }
    )

    def fish(sb):
        sb.actors_pause()
        sb.face_player()
        sb.work_set_const(0x8012, 1)
        sb.emit(struct.pack("<4H", 0xB8, 447, 1, 0x8010))
        sb.work_cmp_const(0x8010, 1)
        sb.jump_if(CMP_EQ, "reward")
        sb.work_set_const(0x8012, 0)
        sb.say(42, fisherman)
        sb.confirm(102, "decline")
        sb.label("reward")
        gift(sb, 447, 103, failure="done", alternate=(messages, 243, "Mystic Water"))
        sb.work_cmp_const(0x8012, 1)
        sb.jump_if(CMP_EQ, "advice")
        sb.say(44, fisherman)
        sb.jump("done")
        sb.label("decline")
        sb.say(45, fisherman)
        sb.jump("done")
        sb.label("advice")
        sb.say(46, fisherman)
        sb.label("done")
        end(sb)

    body, script, _ = append_script_entry(body, fish)
    actor(table, events, 6, script, 16)
    messages[104] = "Team up with Barry?"
    start = entry_offset(raw, 0)
    barry = len(table["npcs"]) + 1
    cast = {7: barry, 26: SCENE_ACTOR_BASE, 255: ACTOR_UID_PLAYER}
    objects = {o[0]: o for o in events["objects"]}

    def move(sb, offset):
        movement_group(sb, raw, start + offset, cast)

    def meet(sb):
        sb.actors_pause()
        sb.work_cmp_const(OPENING, NATIONAL)
        sb.jump_if(CMP_EQ, "dock")
        sb.face_player()
        sb.say(4, barry)
        sb.jump("ask")
        sb.label("dock")
        sb.actor_set_gpos(barry, 628, 1, 434, DIR_LEFT)
        move(sb, 4)
        move(sb, 14)
        sb.say(0, barry)
        move(sb, 39)
        sb.say(1, barry)
        sb.label("ask")
        sb.confirm(104, "decline")
        sb.say(2, barry)
        # Barry can be approached from any side after declining.
        sb.work_cmp_const(OPENING, NATIONAL)
        sb.jump_if(CMP_EQ, "ready")
        sb.player_get_dir()
        for direction, path in (
            (DIR_UP, (DIR_LEFT, DIR_UP)),
            (DIR_DOWN, (DIR_LEFT, DIR_DOWN)),
            (DIR_LEFT, (DIR_DOWN, DIR_LEFT, DIR_LEFT, DIR_UP)),
        ):
            sb.work_cmp_const(0x8010, direction)
            sb.jump_if(CMP_NE, f"skipApproach{direction}")
            sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(d) for d in path])
            sb.actor_move_wait()
            sb.jump("ready")
            sb.label(f"skipApproach{direction}")
        sb.label("ready")
        move(sb, 126)
        move(sb, 144)
        sb.say(7, cast[25])
        move(sb, 157)
        sb.say(8, cast[24])
        tag_battle(sb, trainers, tuple(FRONTIER_TEAMS), (921, 922))
        move(sb, 192)
        sb.say(9, cast[25])
        sb.say(10, cast[24])
        move(sb, 208)
        sb.say(11, cast[24])
        sb.dim(0, 16)
        for obj in waiting:
            if obj != 8:
                sb.actor_delete(cast[obj])
        sb.dim(16, 0)
        move(sb, 275)
        sb.say(12, barry)
        palmer = cast[26]
        obj = objects[26]
        sb.actor_new(*obj[12:14], DIR_DOWN, palmer, ACTOR_BASE + obj[1])
        sb.narrate(13)
        move(sb, 318)
        move(sb, 344)
        sb.say(14, palmer)
        sb.say(15, barry)
        move(sb, 367)
        sb.say(16, palmer)
        sb.say(17, palmer)
        move(sb, 391)
        sb.actor_delete(palmer)
        for line in (18, 19, 20):
            sb.say(line, barry)
        move(sb, 427)
        sb.actor_delete(barry)
        move(sb, 449)
        sb.say(22, cast[8])
        move(sb, 472)
        sb.actor_delete(cast[8])
        sb.flag_set(LOCAL_FLAG)
        sb.work_set_const(OPENING, FRONTIER)
        end(sb)
        sb.label("decline")
        sb.work_set_const(OPENING, ARRIVAL)
        sb.say(3, barry)
        end(sb)
        sb.label("retry")
        sb.work_set_const(OPENING, ARRIVAL)
        sb.party_heal()
        sb.map_change_warp(base + SNOWPOINT, 356, 246, DIR_UP)
        end(sb)

    def talk(line, uid):
        def speak(sb):
            sb.actors_pause()
            sb.face_player()
            sb.say(line, uid)
            end(sb)

        return speak

    waiting = {8: 21, 24: 6, 25: 5, 27: 26, 28: 25, 29: 24, 30: 27, 31: 28}
    for index, obj in enumerate(waiting, 1):
        cast[obj] = barry + index
    body, scene, _ = append_script_entry(body, meet)
    table["npcs"].append(
        make_npc_record(
            uid=barry,
            obj_id=BARRY,
            scr_id=scene,
            x=655,
            z=426,
            direction=DIR_LEFT,
            y_fx=16 * 4096,
            flag=LOCAL_FLAG,
        )
    )
    for obj, line in waiting.items():
        body, script, _ = append_script_entry(body, talk(line, cast[obj]))
        actor(table, events, obj, script, 16, LOCAL_FLAG)

    def init(sb):
        sb.flag_reset(LOCAL_FLAG)
        sb.work_cmp_const(OPENING, FRONTIER)
        sb.jump_if(CMP_LT, "waiting")
        sb.flag_set(LOCAL_FLAG)
        sb.label("waiting")
        sb.halt()

    body, entry, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, entry)], [(OPENING, NATIONAL, scene)])
    return body, patch_gen5_dialogue_table(text, messages)


GATE, PLAZA = 560, 559
REGISTERED = 0x1000


def counter(table, events, obj, script, height):
    source = next(o for o in events["objects"] if o[0] == obj)
    x, z = source[12:14]
    actor(table, events, obj, script, height)
    # These desks are two tiles deep. The player faces the counter, not the attendant's tile.
    x += 1 if source[6] == DIR_RIGHT else -1
    table["bgs"].append(struct.pack("<4H3i", script, 0, 4, 0, x, z, height))


def gate(archive, zone, events, body, text, table):
    _, lines = scene_data(archive, zone, range(3, 32))
    lines[60] = (
        "Welcome to the Battle Frontier![PAGE]You can use your Battle Points\nfrom Unova here in Sinnoh."
    )
    lines[61] = "Your current balance is \uf000\u0100\u0001\u0000 BP."

    def balance(sb):
        sb.work_set_const(ACTION, 0x212)
        sb.emit(struct.pack("<HBHH", 0x5C, 0, ACTION, 4))
        sb.narrate(61)

    def init(sb):
        sb.emit(
            struct.pack(
                "<6H",
                0x29,
                WORK_LOCAL_SCENE,
                CARRYOVER_RECEIPTS,
                0x12,
                WORK_LOCAL_SCENE,
                REGISTERED,
            )
        )
        sb.halt()

    def welcome(sb):
        sb.actors_pause()
        sb.work_set_const(WORK_LOCAL_SCENE, REGISTERED)
        sb.emit(struct.pack("<3H", 0x13, CARRYOVER_RECEIPTS, REGISTERED))
        sb.narrate(60)
        balance(sb)
        sb.narrate(3)
        end(sb)

    body, load, _ = append_script_entry(body, init)
    body, scene, _ = append_script_entry(body, welcome)
    table["trailer"] = build_init([(2, load)], [(WORK_LOCAL_SCENE, 0, scene)])

    lines[7] = (
        "Battle Points are usually called BP.[PAGE]You can spend BP earned in Unova\nat the Exchange Service Corner, too."
    )
    for obj in range(3, 9):
        source = next(o for o in events["objects"] if o[0] == obj)
        uid = len(table["npcs"]) + 1
        topic = source[5]

        def guide(sb):
            sb.actors_pause()
            sb.face_player()
            if topic == 2:
                sb.label("topics")
                sb.actor_msg(4, uid)
                sb.list_menu_top_right(cancellable=1)
                for line, value in zip(
                    (11, 16, 12, 13, 14, 15), range(5, 11), strict=True
                ):
                    sb.list_menu_add(line, value)
                sb.list_menu_show()
                sb.actor_msg_close()
                for answer in range(5, 10):
                    sb.work_cmp_const(0x8020, answer)
                    sb.jump_if(CMP_NE, f"next{answer}")
                    sb.say(answer, uid)
                    if answer == 7:
                        balance(sb)
                    sb.jump("topics")
                    sb.label(f"next{answer}")
                sb.say(10, uid)
            else:
                first = 17 + (topic - 3) * 3
                sb.actor_msg(first, uid)
                sb.yes_no()
                sb.actor_msg_close()
                sb.work_cmp_const(0x8020, 0)
                sb.jump_if(CMP_NE, "no")
                sb.say(first + 1, uid)
                sb.jump("done")
                sb.label("no")
                sb.say(first + 2, uid)
                sb.label("done")
            end(sb)

        body, entry, _ = append_script_entry(body, guide)
        counter(table, events, obj, entry, 0)
    return body, patch_gen5_dialogue_table(text, lines)


def side_doors(raw, events):
    for trigger, x, z, *_ in events["triggers"]:
        start = entry_offset(raw, trigger - 1)
        pause, move, player, delta = struct.unpack_from("<3Hi", raw, start)
        cmd, steps, stop = struct.unpack_from("<3H", raw, start + 10 + delta)
        warp, zone, unused, u, v, direction = struct.unpack_from("<6H", raw, start + 28)
        if (
            (pause, move, player, stop, warp, unused) != (96, 94, 255, 254, 190, 0)
            or cmd != 16 + direction
            or direction not in (DIR_LEFT, DIR_RIGHT)
        ):
            raise ValueError(f"Bad Frontier approach {trigger}")
        yield trigger, zone, u, v, direction, steps


def plaza(archive, zone, events, body, text, table, *, base):
    from tools.unwritten.sinnoh_shops import friendly_shop, BP_COUNTERS

    raw = archive.read(f"scripts/{zone['script']}.bin")
    for obj, shop in zip((11, 13), BP_COUNTERS, strict=True):

        def trade(sb):
            sb.actors_pause()
            sb.se_play()
            sb.face_player()
            friendly_shop(sb, shop)
            end(sb)

        body, entry, _ = append_script_entry(body, trade)
        counter(table, events, obj, entry, 16)
    for trigger, target, x, z, direction, steps in side_doors(raw, events):

        def enter(sb):
            sb.player_get_dir()
            sb.work_cmp_const(0x8010, direction)
            sb.jump_if(CMP_NE, "skip")
            sb.actors_pause()
            sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(direction, steps)])
            sb.actor_move_wait()
            sb.map_change_core(
                base + target, x, 10 if target == 565 else 6, z, direction
            )
            sb.actor_move(ACTOR_UID_PLAYER, [walk_cmd(direction)])
            sb.actor_move_wait()
            end(sb)
            sb.label("skip")
            sb.halt()

        body, entry, _ = append_script_entry(body, enter)
        on_step(table, events, trigger, 0, entry, y=96, work=0)
    return body, text


TOWER = 326
# The four trade flags and Meister occupy bits 0..4 of this work.
PRINTS, SILVER, GOLD = 0x50B8, 1 << 5, 1 << 6


def tower(archive, zone, events, body, text, table):
    _, lines = scene_data(archive, zone, (2, 4, 8, 12, 73, 84, 85, 86, 87))
    uid = len(table["npcs"]) + 1
    number = "\uf000\u0100\u0001\u0000"
    best = "\uf000\u0100\u0001\u0001"
    lines.update(
        {
            50: "Single Battle",
            51: "Double Battle",
            52: "Rules",
            53: "Records",
            61: "Quit",
            54: "Choose three Pokémon for Singles\nor four for Doubles.[PAGE]They must be different species and\ncarry different held items.[PAGE]Everyone battles at Lv. 50. Your team\nrecovers after each battle.[PAGE]Beat seven Trainers in a row to earn\nBP. Losing or retiring ends your streak.",
            55: f"Current win streak: {number}",
            56: f"Battle {number} of 7",
            57: "Would you like to continue?",
            58: "Retiring will end your streak.\nAre you sure?",
            59: "Your winning streak has ended.\nPlease challenge us again!",
            60: f"You earned {number} BP!",
            62: f"Single Battle streak: {number}\nPersonal best: {best}",
            63: f"Double Battle streak: {number}\nPersonal best: {best}",
            64: "Tower Tycoon: No Print",
            65: "Tower Tycoon: Silver Print",
            66: "Tower Tycoon: Gold Print",
            67: "You earned 20 BP!",
        }
    )

    from tools.unwritten import sinnoh_rest

    def message(line):
        index = max(lines) + 1
        lines[index] = line
        return index

    def challenge(sb):
        sb.actors_pause()
        sb.face_player()
        sinnoh_rest.entry(sb, 1, uid, message, "next", "cleanup", "bye")
        sb.label("menu")
        sb.actor_msg(4, uid)
        sb.list_menu_top_right(cancellable=1)
        for i, line in enumerate((50, 51, 52, 53, 61)):
            sb.list_menu_add(line, i)
        sb.list_menu_show()
        sb.actor_msg_close()
        for i in range(4):
            sb.work_cmp_const(0x8020, i)
            sb.jump_if(CMP_EQ, f"choice{i}")
        sb.jump("bye")
        sb.label("choice3")
        for mode in range(2):
            sb.work_set_const(ACTION, 0x224 + mode)
            sb.emit(struct.pack("<HBHH", 0x5C, 0, ACTION, 4))
            sb.work_set_const(ACTION, 0x226 + mode)
            sb.emit(struct.pack("<HBHH", 0x5C, 1, ACTION, 4))
            sb.narrate(62 + mode)
        for bit, line in ((GOLD, 66), (SILVER, 65)):
            sb.emit(struct.pack("<6H", 0x29, 0x8010, PRINTS, 0x12, 0x8010, bit))
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_EQ, f"missing{bit}")
            sb.narrate(line)
            sb.jump("menu")
            sb.label(f"missing{bit}")
        sb.narrate(64)
        sb.jump("menu")
        sb.label("choice2")
        sb.say(54, uid)
        sb.jump("menu")
        for mode in range(2):
            sb.label(f"choice{mode}")
            sb.say(8, uid)
            # Trial House owns the temporary team, never open the Battle Box.
            sb.emit(struct.pack("<7H", 0x1E6, 0x1E8, mode, 0x1E9, 20 + mode, 0, 0x8010))
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_EQ, "cleanup")
            sb.jump("begin")
        sb.label("begin")
        sb.work_set_const(ACTION, 0x213)
        sb.emit(struct.pack("<HBHH", 0x5C, 0, ACTION, 4))
        sb.narrate(55)
        sb.label("next")
        sb.work_set_const(ACTION, 0x214)
        sb.work_cmp_const(ACTION, 0)
        sb.jump_if(CMP_EQ, "cleanup")
        sb.emit(struct.pack("<HBHH", 0x5C, 0, ACTION, 1))
        sb.narrate(56)
        sb.emit(struct.pack("<4H", 0x1EB, 0, uid, 0x1EC))
        sb.work_set_const(ACTION, 0x215)
        for milestone in (21, 49, 50):
            sb.work_cmp_const(ACTION, milestone)
            sb.jump_if(CMP_EQ, f"wins{milestone}")
        sb.work_cmp_const(ACTION, 0)
        sb.jump_if(CMP_EQ, "lost")
        sb.work_cmp_const(ACTION, 1)
        sb.jump_if(CMP_NE, "won")
        sb.jump("continue")
        sb.label("wins50")
        sb.say(73, uid)
        sb.label("continue")
        sb.actor_msg(57, uid)
        sb.yes_no()
        sb.actor_msg_close()
        sb.work_cmp_const(0x8020, 0)
        sb.jump_if(CMP_NE, "retire")
        sinnoh_rest.offer(sb, uid, message, "next", "cleanup")
        sb.label("retire")
        sb.actor_msg(58, uid)
        sb.yes_no()
        sb.actor_msg_close()
        sb.work_cmp_const(0x8020, 0)
        sb.jump_if(CMP_NE, "continue")
        sb.work_set_const(ACTION, 0x216)
        sb.label("lost")
        sb.say(59, uid)
        sb.jump("cleanup")
        for wins, bit, line in ((21, SILVER, 87), (49, GOLD, 86)):
            sb.label(f"wins{wins}")
            sb.say(84, uid)
            sb.emit(struct.pack("<6H", 0x29, 0x8010, PRINTS, 0x12, 0x8010, bit))
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_NE, "palmer")
            sb.emit(struct.pack("<3H", 0x13, PRINTS, bit))
            sb.say(85, uid)
            sb.narrate(line)
            sb.jump("palmer")
        sb.label("palmer")
        sb.narrate(67)
        sb.jump("cleanup")
        sb.label("won")
        sb.say(12, uid)
        sb.emit(struct.pack("<HBHH", 0x5C, 0, ACTION, 2))
        sb.narrate(60)
        sb.label("cleanup")
        sb.emit(struct.pack("<H", 0x1E7))
        sb.label("bye")
        sb.say(2, uid)
        end(sb)

    body, script, _ = append_script_entry(body, challenge)
    actor(table, events, 0, script, 0)
    return body, patch_gen5_dialogue_table(text, lines)
