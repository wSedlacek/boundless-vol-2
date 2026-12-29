"""Reforged field conversations gated by local story milestones or player choices."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten import (
    sinnoh_canalave as canalave,
    sinnoh_chase as chase,
    sinnoh_distortion as distortion,
    sinnoh_galactic as galactic,
    sinnoh_league as league,
    sinnoh_npcs,
    sinnoh_pastoria as pastoria,
    sinnoh_ribbons as ribbons,
    sinnoh_stark as stark,
    sinnoh_sunyshore as sun,
    sinnoh_veilstone as veilstone,
)
from tools.unwritten.field_events import entry_offset
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.sinnoh_actors import ACTOR_BASE, SCENE_ACTOR_BASE
from tools.unwritten.sinnoh_scripts import CARRYOVER_RECEIPTS, dialogue
from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_HIDDEN_WORK, UNWRITTEN_SINNOH_HIDDEN_COUNT
from tools.unwritten.sinnoh_route201 import PARTNER
from tools.unwritten.sinnoh_trainers import CHOICES
from tools.unwritten.sinnoh_sandgem import OUTBREAK_NEWS
from tools.unwritten.sinnoh_twinleaf import OPENING
from tools.unwritten.sinnoh_verity import end
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    CMP_EQ,
    CMP_GE,
    CMP_LT,
    CMP_NE,
    UNWRITTEN_WORK_STORY_ACTION as ACTION,
    make_npc_record,
)

# Object, source script, initial line, then (story milestone, new line).
# Platinum flag IDs overlap unrelated Unova flags and must never be polled directly.
STORY = {
    3: ((6, 12, 29, (28, 30)),),
    33: (
        (0, 8, 14, (canalave.TREMOR, 15)),
        (1, 11, 21, (canalave.TREMOR, 22)),
        (2, 9, 16, (canalave.MINE, 18), (canalave.TREMOR, 17)),
        (3, 10, 19, (canalave.TREMOR, 20)),
        (10, 13, 25, (canalave.TREMOR, 26)),
    ),
    34: ((0, 3, 0), (1, 4, 1)),
    38: ((0, 1, 0, (canalave.TREMOR, 1)),),
    39: ((0, 1, 0, (canalave.TREMOR, 1)),),
    40: ((0, 3, 26, (canalave.TREMOR, 27)), (1, 4, 28, (canalave.TREMOR, 29))),
    45: ((1, 11, 11, (27, 12)),),
    48: ((4, 5, 8, (distortion.ROWAN, 9)),),
    53: ((2, 3, 2),),
    56: ((0, 2, 1),),
    65: (
        (10, 6, 21, (galactic.RESCUED, 22)),
        (24, 8, 23, (galactic.RESCUED, 24)),
        (28, 19, 31, (galactic.BIKING, 32)),
    ),
    69: ((0, 3, 1, (galactic.RESCUED, 2)),),
    120: ((10, 6, 33, (pastoria.FEN, 34)),),
    149: ((0, 1, 0, (chase.CHARM, 1)),),
    151: ((2, 3, 1, (sun.BADGE, 2)),),
    165: ((3, 8, 7, (league.CHAMP, 8)),),
    342: ((11, 12, 58, (15, 59)),),
    353: ((24, 4, 9, (galactic.BIKING, 10)),),
    411: ((0, 6, 8, (8, 9), (15, 10)),),
    416: ((0, 1, 0, (8, 1)),),
    417: ((0, 1, 0, (15, 1)), (1, 2, 2, (15, 3))),
    428: ((0, 4, 2, (37, 3)),),
    433: ((0, 2, 4, (veilstone.COBBLE, 5)),),
    450: ((5, 1, 7), (7, 4, 10, (stark.RETURN, 11))),
    452: ((1, 2, 0, (stark.HEATRAN, 1)),),
    457: ((11, 7, 5),),
    492: ((5, 4, 10, (chase.CHARM, 11)),),
}

# Object, script, first line, affirmative reply, negative reply.
QUESTIONS = {
    3: (4, 11, 88, 89, 90),
    83: (2, 3, 2, 3, 5),
    132: (29, 31, 52, 53, 54),
    348: (0, 1, 0, 1, 2),
    374: (1, 2, 1, 2, 3),
    500: (0, 1, 0, 1, 3),
    503: (0, 1, 0, 1, 2),
}


# Object, entry, first line, Reforged area, habitat mask, intro bit, reward stacks.
HABITATS = {
    346: (12, 4, 4, 7, 1, 1, ((3, 5),)),
    354: (24, 6, 6, 20, 1, 3, ((8, 10), (85, 1))),
    373: (34, 9, 13, 29, 2, 5, ((7, 10), (84, 1))),
    288: (2, 4, 6, 43, 1, 7, ((381, 1),)),
}
PRIZES = {
    3: "5 Great Balls",
    8: "10 Nest Balls and a Leaf Stone",
    7: "10 Dive Balls and a Water Stone",
    381: "TM54",
    51: "a PP Up",
}


def habitat(sb, uid, room, line, append):
    _, _, base, _, _, bit, items = HABITATS[room]
    # Bit zero belongs to Dawn's outbreak introduction.
    intro = 1 << bit
    paid = intro << 1

    def branch(bit, target):
        sb.emit(struct.pack("<6H", 0x29, 0x8010, OUTBREAK_NEWS, 0x12, 0x8010, bit))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, target)

    def bag(op, item, count, failure):
        sb.emit(struct.pack("<4H", op, item, count, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, failure)

    def award(stacks):
        for item, count in stacks:
            bag(0xB7, item, count, "full")
        for i, (item, count) in enumerate(stacks):
            bag(0xB5, item, count, "undo" if i else "full")
        sb.emit(struct.pack("<3H", 0x13, OUTBREAK_NEWS, paid))
        prize = PRIZES[stacks[0][0]]
        sb.narrate(append(f"[HILBERT] received {prize}!"))
        sb.jump("paid")

    branch(paid, "paid")
    branch(intro, "check")
    sb.say(line(base), uid)
    sb.emit(struct.pack("<3H", 0x13, OUTBREAK_NEWS, intro))
    sb.label("check")
    sb.work_set_const(ACTION, 0x2D1)
    sb.work_cmp_const(ACTION, 1)
    sb.jump_if(CMP_NE, "missing")
    sb.say(line(base + 2), uid)
    if room == 288:
        bag(0xB8, 381, 1, "tm")
        award(((51, 1),))
        sb.label("tm")
    award(items)
    if len(items) > 1:
        sb.label("undo")
        sb.emit(struct.pack("<4H", 0xB6, *items[0], 0x8010))
    sb.label("full")
    sb.narrate(append("There is no room in the Bag."))
    sb.jump("done")
    sb.label("missing")
    sb.say(line(base + 1), uid)
    sb.jump("done")
    sb.label("paid")
    sb.say(line(base + 3), uid)


# Object ID, source entry and the first receipt bit. The Celestic
# merchant has an independent receipt for each of his three time slots.
DONORS = {
    29: (2, 4, 9),
    55: (2, 3, 10),
    120: (9, 4, 11),
    145: (1, 2, 12),
    199: (7, 5, 13),
    407: (2, 1, 14),
    430: (2, 1, 15),
    446: (2, 4, 12),
}


def hidden_receipts():
    # Celestic's three gifts and Floaroma's mulch share the last hidden-item word.
    if UNWRITTEN_SINNOH_HIDDEN_COUNT != 284:
        raise ValueError("Recheck Celestic and Floaroma receipt bits")
    return UNWRITTEN_SINNOH_HIDDEN_WORK + UNWRITTEN_SINNOH_HIDDEN_COUNT // 16


def berry_exchange(sb, uid, line, append):
    offers = (
        (149, "Cheri", 154, "Leppa"),
        (150, "Chesto", 157, "Lum"),
        (151, "Pecha", 158, "Sitrus"),
    )
    result = 0x8010
    sb.actor_msg(append("Which Berry would you like to grow?"), uid)
    sb.list_menu_top_right(cancellable=1, y=8)
    for k, (_, _, _, name) in enumerate(offers):
        sb.list_menu_add(append(f"{name} Berry"), k)
    sb.list_menu_add(append("Cancel"), len(offers))
    sb.list_menu_show()
    sb.actor_msg_close()
    for k, (payment, cost, item, name) in enumerate(offers):
        sb.work_cmp_const(0x8020, k)
        sb.jump_if(CMP_NE, f"next{k}")
        ribbons.ask(
            sb, uid, append(f"Trade 3 {cost} Berries\nfor a {name} Berry?"), "exit"
        )
        for op, kind, count, failed in (
            (0xB8, payment, 3, "short"),
            (0xB7, item, 1, "full"),
            (0xB6, payment, 3, "short"),
            (0xB5, item, 1, f"refund{k}"),
        ):
            sb.emit(struct.pack("<4H", op, kind, count, result))
            sb.work_cmp_const(result, 0)
            sb.jump_if(CMP_EQ, failed)
        sb.narrate(append(f"[HILBERT] received a {name} Berry!"))
        sb.say(line(8), uid)
        sb.jump("done")
        sb.label(f"refund{k}")
        sb.emit(struct.pack("<4H", 0xB5, payment, 3, result))
        sb.jump("full")
        sb.label(f"next{k}")
    for target, reply in (("exit", 11), ("short", 9), ("full", 10)):
        sb.label(target)
        sb.say(line(reply), uid)
        sb.jump("done")


def donor(sb, uid, room, line, append, *, mulch=False):
    result = 0x8010
    bit = DONORS[room][2]

    def mask(index):
        # WorkAnd and WorkOr resolve 0x4000 and 0x8000 as variable addresses.
        if index < 14:
            return 1 << index
        sb.work_set_const(0x8011, 1 << index)
        return 0x8011

    def checked(work, index, target):
        sb.emit(struct.pack("<6H", 0x29, result, work, 0x12, result, mask(index)))
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_NE, target)

    def award(item, name, count=1, *, work=OUTBREAK_NEWS, index=bit):
        sb.emit(struct.pack("<4H", 0xB5, item, count, result))
        sb.work_cmp_const(result, 0)
        sb.jump_if(CMP_EQ, "full")
        sb.emit(struct.pack("<3H", 0x13, work, mask(index)))
        sb.narrate(append(f"[HILBERT] received {name}!"))

    if room == 430:
        if mulch:
            checked(hidden_receipts(), bit, "again")
            sb.say(append("Try this on your next Berry patch!"), uid)
            award(96, "3 Damp Mulches", 3, work=hidden_receipts())
            sb.label("again")
            sb.say(
                append(
                    "Damp Mulch keeps the soil moist.\nCheck your plants and water them\nwhen the soil gets dry."
                ),
                uid,
            )
        else:
            checked(OUTBREAK_NEWS, bit, "again")
            sb.say(line(0), uid)
            sb.emit(struct.pack("<6H", 0xCB, 0x8012, 5, 0x26, 0x8012, 149))
            sb.emit(struct.pack("<HBH", 0x4F, 0, 0x8012))
            award(0x8012, "\uf000\u0100\u0001\u0000")
            sb.label("again")
            sb.say(line(1), uid)
    elif room == 446:
        sb.say(line(1), uid)
        sb.emit(struct.pack("<3H", 0xD1, result, 0x8011))
        for hour, target in ((4, "night"), (10, "morning"), (20, "day")):
            sb.work_cmp_const(result, hour)
            sb.jump_if(CMP_LT, target)
        work = hidden_receipts()
        for target, index, item, name, reply in (
            ("night", bit + 2, 267, "Wise Glasses", 5),
            ("morning", bit, 297, "Choice Specs", 3),
            ("day", bit + 1, 240, "BlackGlasses", 4),
        ):
            sb.label(target)
            checked(work, index, "again")
            sb.say(line(2), uid)
            award(item, name, work=work, index=index)
            sb.say(line(reply), uid)
            sb.jump("done")
        sb.label("again")
        sb.say(line(6), uid)
    else:
        if room in (29, 120, 145, 199):
            sb.say(line({29: 6, 120: 31, 145: 6, 199: 5}[room]), uid)
        checked(OUTBREAK_NEWS, bit, "again")
        if room == 29:
            ribbons.ask(sb, uid, line(28), "wrong")
            ribbons.ask(sb, uid, line(29), "right")
            sb.label("wrong")
            sb.say(line(31), uid)
            sb.jump("done")
            sb.label("right")
            sb.say(line(30), uid)
            for (species, _), item, name in zip(
                CHOICES,
                (548, 549, 551),
                ("Fire Gem", "Water Gem", "Grass Gem"),
                strict=True,
            ):
                if item != 551:
                    sb.work_cmp_const(PARTNER, species)
                    sb.jump_if(CMP_NE, f"skip{item}")
                award(item, f"a {name}")
                sb.jump("again")
                sb.label(f"skip{item}")
        elif room == 55:
            sb.emit(struct.pack("<3H", 0x114, 74, result))
            sb.work_cmp_const(result, 0)
            sb.jump_if(CMP_NE, "geodude")
            sb.say(line(2), uid)
            sb.jump("done")
            sb.label("geodude")
            sb.say(line(3), uid)
            award(14, "a Heal Ball")
            sb.jump("done")
        elif room == 120:
            sb.emit(struct.pack("<3H", 0xDD, 0, result))
            sb.emit(struct.pack("<HBHH", 0x5C, 0, result, 4))
            sb.work_cmp_const(result, 40)
            sb.jump_if(CMP_GE, "enough")
            sb.say(line(45), uid)
            sb.jump("done")
            sb.label("enough")
            sb.say(line(46), uid)
            award(538, "an Eviolite")
        elif room == 145:
            ribbons.ask(sb, uid, line(7), "decline")
            sb.say(line(9), uid)
            award(543, "a Ring Target")
            sb.jump("again")
            sb.label("decline")
            sb.say(line(8), uid)
            sb.jump("done")
        elif room == 199:
            sb.work_cmp_const(OPENING, canalave.MINE)
            sb.jump_if(CMP_LT, "done")
            sb.say(line(6), uid)
            award(540, "a Rocky Helmet")
        elif room == 407:
            sb.say(line(0), uid)
            sb.say(line(1), uid)
            award(92, "2 Nuggets", 2)
        sb.label("again")
        sb.say(line({29: 32, 55: 4, 120: 47, 145: 10, 199: 7, 407: 2}[room]), uid)
    sb.jump("done")
    sb.label("full")
    sb.narrate(append("There is no room in the Bag."))


def install(archive, room, zone, objects, table, floor, script, text, data):
    if (
        room not in sinnoh_npcs.SERVICES
        and room not in STORY
        and room not in QUESTIONS
        and room not in DONORS
        and room not in HABITATS
        and room not in (38, 426, 457, 461, 465)
    ):
        return script, text
    raw = archive.read(f"scripts/{zone['script']}.bin")
    bank = archive.read(f"messages/{zone['text']}.bin")
    first = struct.unpack_from("<H", text, 2)[0]
    lines = {}
    slots = {}
    # Earlier scenes already allocated temporary IDs above the original NPC
    # count. Grow downward from the reserved scene range instead.
    next_uid = SCENE_ACTOR_BASE - 1

    script, flags = sinnoh_npcs.visibility(room, table, script)

    def append(message):
        key = first + len(lines)
        lines[key] = message
        return key

    def line(source):
        key = slots.setdefault(source, first + len(lines))
        if key not in lines:
            words = message_words(bank, source)
            names = ("Barry",) if room in (317, 416) else ("[HILBERT]",)
            if room == 422:
                names = ("Dawn",)
            if room == 120 and source in (45, 46):
                at = words.index(0xFFFE)
                if words[at : at + 5] != [0xFFFE, 0x134, 2, 0, 0]:
                    raise ValueError("Unexpected Pastoria seen count placeholder")
                words[at + 1] = 0x103
                names = ("\uf000\u0100\u0001\u0000",)
            lines[key] = {
                (
                    53,
                    2,
                ): "Thanks to the Gym Leader, we can\nvisit the mine and see the fossils.",
                (
                    65,
                    31,
                ): "The owner of the Cycle Shop issues\npasses for Cycling Road.",
                (65, 32): "Got your pass? Head south from here\nto reach Cycling Road!",
                (
                    353,
                    9,
                ): "You need a Cycling Road Pass here.\nTry the Cycle Shop in Eterna City.",
                (
                    353,
                    10,
                ): "Show your pass and ride your\nBicycle up that slippery slope!",
            }.get((room, source), dialogue(words, names=names))
        return key

    def add(obj, entry, talk):
        nonlocal script, next_uid
        (source,) = [o for o in objects if o[0] == obj and o[5] == entry]
        x, z = source[12:14]
        gfx, direction = source[1], source[6]
        if (
            source[4]
            != (sinnoh_npcs.CONDITIONS[room][obj].original if obj in flags else 0)
            or gfx not in data["actors"]
            or any(
                struct.unpack_from("<HH", row, 28) == (x, z) for row in table["npcs"]
            )
        ):
            raise ValueError(f"Unexpected field actor {room}/{obj}")
        height = floor(x, z)
        if height is None:
            # The Oreburgh miner and child stand on solid scenery.
            heights = {
                floor(x + dx, z + dz) for dx, dz in ((0, -1), (0, 1), (-1, 0), (1, 0))
            } - {None}
            if len(heights) == 1:
                height = heights.pop()
        if height is None:
            raise ValueError(f"No interaction tile for {room}/{obj}")
        uid = next_uid
        next_uid -= 1

        def interact(sb):
            sb.se_play()
            sb.actors_pause()
            sb.face_player()
            talk(sb, uid)
            sb.label("done")
            end(sb)

        script, index, _ = append_script_entry(script, interact)
        table["npcs"].append(
            make_npc_record(
                uid=uid,
                obj_id=ACTOR_BASE + gfx,
                scr_id=index,
                flag=flags.get(obj, 0),
                x=x,
                z=z,
                direction=direction if direction < 4 else 1,
                y_fx=round(height) * 4096,
            )
        )

    for obj, entry, initial, *changes in STORY.get(room, ()):

        def story(sb, uid, initial=initial, changes=changes):
            for milestone, reply in reversed(changes):
                sb.work_cmp_const(OPENING, milestone)
                sb.jump_if(CMP_GE, f"stage{milestone}")
            sb.say(line(initial), uid)
            for milestone, reply in changes:
                sb.jump("done")
                sb.label(f"stage{milestone}")
                sb.say(line(reply), uid)

        add(obj, entry, story)

    if room in DONORS:
        obj, entry, _ = DONORS[room]
        add(obj, entry, lambda sb, uid: donor(sb, uid, room, line, append))
    if room == 430:
        if struct.pack("<5H", 0x1B7, 0x8004, 5, 0x26, 0x8004) not in raw:
            raise ValueError("Unexpected Floaroma Berry selection")
        add(1, 2, lambda sb, uid: donor(sb, uid, room, line, append, mulch=True))
        add(0, 3, lambda sb, uid: berry_exchange(sb, uid, line, append))
    if room == 426:

        def flowers(sb, uid):
            sb.work_cmp_const(OPENING, 34)
            sb.jump_if(CMP_GE, "clear")
            sb.say(line(2), uid)
            sb.say(line(3), uid)
            sb.jump("done")
            sb.label("clear")
            sb.say(line(4), uid)

        add(2, 3, flowers)
    if room == 3:

        def favorite(sb, uid):
            sb.actor_msg(line(80), uid)
            sb.list_menu_top_right(cancellable=0, y=8)
            for k, name in enumerate(("Fire", "Water", "Grass")):
                sb.list_menu_add(append(name), k)
            sb.list_menu_show()
            sb.actor_msg_close()
            for k in range(3):
                sb.work_cmp_const(0x8020, k)
                sb.jump_if(CMP_NE, f"skip{k}")
                sb.say(line(81 + k), uid)
                sb.jump("done")
                sb.label(f"skip{k}")

        add(2, 6, favorite)
    if room in HABITATS:
        obj, entry, _, area, mask, _, items = HABITATS[room]
        offset = entry_offset(raw, entry - 1)
        code = raw[offset : offset + 240]
        if struct.pack("<5H", 0x359, area, mask, 0, 0x800C) not in code:
            raise ValueError(f"Missing habitat check in {room}")
        for item, count in items:
            if struct.pack("<6H", 40, 0x8004, item, 40, 0x8005, count) not in code:
                raise ValueError(f"Incorrect habitat reward in {room}")
        add(obj, entry, lambda sb, uid: habitat(sb, uid, room, line, append))
    if room in QUESTIONS:
        obj, entry, prompt, yes, no = QUESTIONS[room]
        offset = entry_offset(raw, entry - 1)
        if not raw.startswith(struct.pack("<HBHH", 44, prompt, 62, 0x800C), offset + 8):
            raise ValueError(f"Unexpected question in map {room}")

        def question(sb, uid):
            ribbons.ask(sb, uid, line(prompt), "no")
            if room in (348, 500):
                if room == 500:
                    sb.label("rest")
                    sb.say(line(yes), uid)
                sb.dim(0, 16)
                sb.party_heal()
                sb.dim(16, 0)
                if room == 500:
                    ribbons.ask(sb, uid, line(2), "no")
                    sb.jump("rest")
            if room == 83:
                ribbons.ask(sb, uid, line(yes), "no")
                sb.say(line(4), uid)
            elif room != 500:
                sb.say(line(yes), uid)
            sb.jump("done")
            sb.label("no")
            sb.say(line(no), uid)

        add(obj, entry, question)

    if room == 38:

        def reader(sb, uid):
            sb.work_cmp_const(OPENING, canalave.TREMOR)
            sb.jump_if(CMP_GE, "shaken")
            sb.say(line(2), uid)
            sb.say(line(3), uid)
            sb.jump("done")
            sb.label("shaken")
            sb.say(line(4), uid)

        add(1, 2, reader)
    if room == 457:

        def member(sb, uid):
            sb.emit(
                struct.pack(
                    "<6H",
                    0x29,
                    0x8010,
                    CARRYOVER_RECEIPTS,
                    0x12,
                    0x8010,
                    ribbons.MEMBER,
                )
            )
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_NE, "member")
            sb.say(line(2), uid)
            sb.jump("done")
            sb.label("member")
            sb.say(line(3), uid)

        add(6, 3, member)
    if room in (461, 465):

        def fashion(sb, uid):
            base = 16 if room == 461 else 3
            sb.emit(struct.pack("<2H", 0xE1, 0x8010))
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_NE, "female")
            sb.say(line(base), uid)
            sb.jump("done")
            sb.label("female")
            sb.say(line(base + 1), uid)

        obj, entry = (3, 4) if room == 461 else (2, 3)
        add(obj, entry, fashion)

    for obj, entry, service in sinnoh_npcs.SERVICES.get(room, ()):
        add(
            obj,
            entry,
            lambda sb, uid, service=service: service(
                sinnoh_npcs.Talk(sb, uid, data["gift_names"], bank, line, append)
            ),
        )
        if room in (136, 144) and obj == 0:
            row = table["npcs"][-1]
            number = struct.unpack_from("<H", row, 10)[0]
            x, z = struct.unpack_from("<HH", row, 28)
            table["bgs"].append(struct.pack("<4H3i", number, 0, 4, 0, x, z + 1, 0))
    if room == 136:
        script = sinnoh_npcs.corner.cabinets(
            script, table, data["events"][zone["events"]], raw, line
        )
    return script, patch_gen5_dialogue_table(text, lines)
