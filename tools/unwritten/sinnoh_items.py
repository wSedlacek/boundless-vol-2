"""Translate Reforged's global field pickups into local Unwritten events."""

import struct

from tools.unwritten.base_lib import decode_gen5_text, patch_gen5_dialogue_table
from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_HIDDEN_FLAG, UNWRITTEN_SINNOH_HIDDEN_COUNT
from tools.unwritten.field_events import entry_offset
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.sinnoh_actors import ACTOR_BASE
from tools.unwritten.sinnoh_scripts import dialogue
from tools.unwritten.sinnoh_defog import ITEM as HM08
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import CMP_EQ, CMP_NE, make_npc_record

# Use the existing RGNV flag bank. Copies of a room share the original
# script number, even when their native entity and script IDs differ.
PICKUP_FLAGS = 0x4400
HM_ITEMS = {424: HM08, 425: 619, 426: 424, 427: 1178}
SECRET_KEY = 467
SECRET_KEY_FLAG = PICKUP_FLAGS + 332
# Reserve unused Reforged pickup slots in the existing save bank.
SHADOW_FLAGS = (PICKUP_FLAGS + 25, PICKUP_FLAGS + 238)
GARDENIA_LEFT = PICKUP_FLAGS + 325
CYNTHIA_SPLIT = PICKUP_FLAGS + 326
SLAB_EXPLAINED = PICKUP_FLAGS + 327


def pickup(raw, index):
    pos = entry_offset(raw, index)
    if index == 332:
        if raw[pos : pos + 3] != b"\x63\x03\x03":
            raise ValueError("Unexpected special pickup")
        pos += 3
    op, var, item, set_count, count_var, quantity, jump, rel, end = struct.unpack_from(
        "<7HiH", raw, pos
    )
    if (op, var, set_count, count_var, quantity, jump, end) != (
        40,
        0x8008,
        40,
        0x8009,
        1,
        22,
        2,
    ) or pos + 18 + rel != entry_offset(raw, 327):
        raise ValueError(f"Unsupported Reforged pickup {index}")
    if index == 332 and item != SECRET_KEY:
        raise ValueError("Unexpected Old Chateau reward")
    return item


def field_items(archive, data, system):
    raw = archive.read("scripts/404.bin")
    names = archive.read("messages/392.bin")
    native = decode_gen5_text(system[64])
    with_article = decode_gen5_text(system[481])
    records = {}
    for event in data["events"]:
        for obj in event["objects"]:
            script = obj[5]
            if obj[1] != 87 or not 7000 <= script <= 7332:
                continue
            if script in records:
                if records[script][0] != obj[4]:
                    raise ValueError("Inconsistent Reforged pickup flags")
                continue
            index = script - 7000
            original = pickup(raw, index)
            item = HM_ITEMS.get(original, original)
            if (
                original == item
                and dialogue(message_words(names, original)) != native[item]
            ):
                raise ValueError(f"Reforged item {original} needs a native mapping")
            name = "HM08 Defog" if item == HM08 else with_article[item]
            records[script] = (obj[4], item, name)
    for reserved in (*SHADOW_FLAGS, GARDENIA_LEFT, CYNTHIA_SPLIT, SLAB_EXPLAINED):
        if 7000 + reserved - PICKUP_FLAGS in records:
            raise ValueError(f"Story flag {reserved:#x} overlaps a Reforged pickup")
    return records


def hidden_items(archive, system):
    names = archive.read("messages/392.bin")
    native = decode_gen5_text(system[64])
    articles = decode_gen5_text(system[481])
    records = {}
    for item, count, radius, pad, index in struct.iter_unpack(
        "<HBBHH", archive.read("hidden-items.bin")
    ):
        if (
            pad
            or radius > 2
            or index >= UNWRITTEN_SINNOH_HIDDEN_COUNT
            or 8000 + index in records
        ):
            raise ValueError(f"Invalid Reforged hidden item {index}")
        source = dialogue(message_words(names, item)).replace("’", "'")
        if source != native[item] or not (count == 1 or (item, count) == (94, 3)):
            raise ValueError(f"Unmapped hidden item {item} x{count}")
        name = articles[item] if count == 1 else "3 jars of Honey"
        records[8000 + index] = item, count, name
    return records


# Reforged common script 211 cycles eight inscriptions across all Plate sources.
PLATE_COUNT = 0x6015


def plate_text(archive, lines, first):
    bank = archive.read("messages/213.bin")
    for i in range(8):
        lines[first + i] = dialogue(message_words(bank, 110 + i))


def inscription(sb, first):
    for i in range(1, 8):
        sb.work_cmp_const(PLATE_COUNT, i)
        sb.jump_if(CMP_EQ, f"plate{i}")
    for i in range(8):
        sb.label(f"plate{i}")
        sb.work_set_const(PLATE_COUNT, i + 1)
        sb.narrate(first + i)
        sb.jump("engraved")
    sb.label("engraved")


def machine(item):
    return (
        328 <= item <= 425
        or 618 <= item <= 620
        or 1024 <= item <= 1127
        or item in (HM08, 1178)
    )


def pickup_lines(archive, lines, first, item, name):
    line = first + len(lines)
    lines[line] = f"[HILBERT] found {name}!"
    lines[line + 1] = "There is no room in the Bag."
    if machine(item):
        lines[line + 2] = "[HILBERT] found a PP Up!"
    if 298 <= item <= 313:
        plate_text(archive, lines, line + 2)
    return line


def place_hidden(archive, background, records, table, floor, body, text, out=None, zone_id=0, outdoors=False):
    first = struct.unpack_from("<H", text, 2)[0]
    lines = {}
    placed = 0
    for entry, kind, x, _, z, *_ in background:
        if kind != 2:
            continue
        item, count, name = records[entry]
        flag = UNWRITTEN_SINNOH_HIDDEN_FLAG + entry - 8000
        line = pickup_lines(archive, lines, first, item, name)
        body, script, _ = append_script_entry(
            body, lambda sb: collect(sb, None, flag, item, line, count)
        )
        heights = {
            round(y)
            for dx, dz in ((0, 1), (1, 0), (0, -1), (-1, 0))
            if (y := floor(x + dx, z + dz)) is not None
        }
        if not heights:
            raise ValueError(f"No approach to hidden item {entry} at {x},{z}")
        # Hidden items accept every facing. The dowsing search and pickup
        # predicate use the direction field to share the same saved flag.
        for y in sorted(heights):
            table["bgs"].append(struct.pack("<4H3i", script, 2, flag, 0, x, z, y))
        if out is not None:
            out.append(struct.pack("<HBBHHH", flag - 0xB04, int(outdoors), 0, zone_id, x, z))
        placed += 1
    if sum(row[2] == 2 for row in table["bgs"]) > 32:
        raise ValueError("Sinnoh dowsing search capacity exceeded")
    return body, patch_gen5_dialogue_table(text, lines) if lines else text, placed


def collect(sb, uid, flag, item, line, count=1):
    sb.actors_pause()
    sb.se_play()
    sb.flag_get(flag)
    sb.work_cmp_const(0x8010, 0)
    sb.jump_if(CMP_NE, "taken")
    if item == SECRET_KEY:
        # Eterna checks the Bag directly for access to the Rotom room.
        # Older saves may have received the key from the courier.
        sb.emit(struct.pack("<4H", 0xB8, item, 1, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "grant")
        sb.flag_set(flag)
        sb.jump("taken")
        sb.label("grant")
    if machine(item):
        sb.emit(struct.pack("<4H", 0xB8, item, 1, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "original")
        sb.emit(struct.pack("<4H", 0xB5, 51, 1, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "full")
        sb.narrate(line + 2)
        sb.jump("claim")
        sb.label("original")
    sb.emit(struct.pack("<4H", 0xB5, item, count, 0x8010))
    sb.work_cmp_const(0x8010, 0)
    sb.jump_if(CMP_EQ, "full")
    sb.narrate(line)
    sb.label("claim")
    sb.flag_set(flag)
    if 298 <= item <= 313:
        inscription(sb, line + 2)
    sb.label("taken")
    if uid is not None:
        sb.actor_delete(uid)
    sb.jump("done")
    sb.label("full")
    sb.narrate(line + 1)
    sb.label("done")
    sb.finish_all()
    sb.actors_unpause()
    sb.halt()


def place_berries(data, plots, table, floor, body, text):
    from tools.unwritten.sinnoh_actors import BERRY_TREE
    from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_PLOT_TAG
    from tools.unwritten.story_scripts import CMP_GE, UNWRITTEN_WORK_STORY_ACTION as action

    first = struct.unpack_from("<H", text, 2)[0]
    name = "\uf000\u0100\u0001\u0000"
    count = "\uf000\u0100\u0001\u0001"
    messages = [
        "The soil is soft and earthy.\nPlant a Berry?",
        f"Pick {count} {name}?",
        f"[HILBERT] picked {count} {name}!",
        "There is no room in the Bag.",
        f"Plant the {name}?",
        f"[HILBERT] planted the {name}!",
        f"The {name} is in the soil.",
        f"The {name} has sprouted!",
        f"The {name} plant is growing.",
        f"The {name} plant is blooming!",
        "The soil is moist.",
        "The soil is getting dry.\nWater the plant?",
        "The soil is parched!\nWater the plant?",
        "[HILBERT] watered the plant.",
        "Next page",
        "Cancel",
        "There are no Berries in the Bag.",
        "Pick the " + name + "?",
        f"[HILBERT] picked the {name}!",
        *data["gift_names"][95:99],
        "Plant without mulch",
        f"Spread {name} here?",
        f"[HILBERT] spread {name}!",
        f"The soil contains {name}.",
    ]
    labels = first + len(messages)
    messages.extend(data["gift_names"][149:213])

    def interact(sb):
        sb.actors_pause()
        sb.work_set_const(action, 0x200)
        for stage, target in [(0, "done"), (6, "plant"), (5, "pick")]:
            sb.work_cmp_const(action, stage)
            sb.jump_if(CMP_EQ, target)
        sb.emit(struct.pack("<HBH", 0x4D, 0, 0x8010))
        for stage in range(1, 5):
            sb.work_cmp_const(action, stage)
            sb.jump_if(CMP_NE, f"next{stage}")
            sb.narrate(first + 5 + stage)
            sb.jump("moisture")
            sb.label(f"next{stage}")
        sb.label("moisture")
        sb.work_cmp_const(0x8012, 100)
        sb.jump_if(CMP_NE, "dry")
        sb.narrate(first + 10)
        sb.jump("done")
        sb.label("dry")
        sb.work_cmp_const(0x8012, 0)
        sb.jump_if(CMP_EQ, "parched")
        sb.confirm(first + 11, "done")
        sb.jump("water")
        sb.label("parched")
        sb.confirm(first + 12, "done")
        sb.label("water")
        sb.work_set_const(action, 0x202)
        sb.narrate(first + 13)
        sb.jump("done")
        sb.label("pick")
        sb.emit(struct.pack("<HBHHB", 0x4E, 0, 0x8010, 0x8011, 0))
        sb.emit(struct.pack("<HBHH", 0x5C, 1, 0x8011, 2))
        sb.work_cmp_const(0x8011, 1)
        sb.jump_if(CMP_EQ, "single")
        sb.confirm(first + 1, "done")
        sb.jump("take")
        sb.label("single")
        sb.confirm(first + 17, "done")
        sb.label("take")
        sb.work_set_const(action, 0x203)
        sb.work_cmp_const(action, 0)
        sb.jump_if(CMP_EQ, "full")
        sb.work_cmp_const(0x8011, 1)
        sb.jump_if(CMP_EQ, "one")
        sb.narrate(first + 2)
        sb.jump("done")
        sb.label("one")
        sb.narrate(first + 18)
        sb.jump("done")
        sb.label("full")
        sb.narrate(first + 3)
        sb.jump("done")
        sb.label("plant")
        sb.work_cmp_const(0x8018, 0)
        sb.jump_if(CMP_NE, "fertilized")
        for item in range(95, 99):
            sb.emit(struct.pack("<4H", 0xB8, item, 1, 0x8017))
            sb.work_cmp_const(0x8017, 1)
            sb.jump_if(CMP_EQ, "mulch")
        sb.jump("plain")
        sb.label("mulch")
        sb.list_menu_top_right(res_var=0x8018, y=1, cancellable=1)
        sb.list_menu_add(first + 23, 0)
        for item in range(95, 99):
            sb.emit(struct.pack("<4H", 0xB8, item, 1, 0x8017))
            sb.work_cmp_const(0x8017, 0)
            sb.jump_if(CMP_EQ, f"missing{item}")
            sb.list_menu_add(first + 19 + item - 95, item)
            sb.label(f"missing{item}")
        sb.list_menu_show()
        sb.work_cmp_const(0x8018, 99)
        sb.jump_if(CMP_GE, "done")
        sb.work_cmp_const(0x8018, 0)
        sb.jump_if(CMP_EQ, "plain")
        sb.emit(struct.pack("<HBH", 0x4D, 0, 0x8018))
        sb.confirm(first + 24, "done")
        sb.work_set_const(action, 0x204)
        sb.work_cmp_const(action, 0)
        sb.jump_if(CMP_EQ, "done")
        sb.narrate(first + 25)
        sb.jump("plain")
        sb.label("fertilized")
        sb.emit(struct.pack("<HBH", 0x4D, 0, 0x8018))
        sb.narrate(first + 26)
        sb.label("plain")
        sb.confirm(first, "done")
        # The native list has 32 slots. Skip empty pages and show only owned fruit.
        sb.work_cmp_const(0x8015, 0)
        sb.jump_if(CMP_NE, "page0")
        sb.narrate(first + 16)
        sb.jump("done")
        for page in range(3):
            sb.label(f"page{page}")
            sb.emit(struct.pack("<6H", 0x29, 0x8016, 0x8015, 0x12, 0x8016, 1 << page))
            sb.work_cmp_const(0x8016, 0)
            sb.jump_if(CMP_EQ, f"page{page + 1}")
            sb.list_menu_top_right(res_var=0x8013, y=1, cancellable=1)
            for n in range(page * 24, min(64, page * 24 + 24)):
                sb.emit(struct.pack("<4H", 0xB8, 149 + n, 1, 0x8017))
                sb.work_cmp_const(0x8017, 0)
                sb.jump_if(CMP_EQ, f"skip{n}")
                sb.list_menu_add(labels + n, 149 + n)
                sb.label(f"skip{n}")
            sb.work_cmp_const(0x8015, 1 << page)
            sb.jump_if(CMP_EQ, f"cancel{page}")
            sb.list_menu_add(first + 14, 1)
            sb.label(f"cancel{page}")
            sb.list_menu_add(first + 15, 0)
            sb.list_menu_show()
            sb.work_cmp_const(0x8013, 1)
            sb.jump_if(CMP_EQ, f"page{page + 1}")
            sb.work_cmp_const(0x8013, 149)
            sb.jump_if(CMP_GE, "choose")
            sb.jump("done")
        sb.label("page3")
        sb.jump("page0")
        sb.label("choose")
        sb.work_cmp_const(0x8013, 213)
        sb.jump_if(CMP_GE, "done")
        sb.emit(struct.pack("<HBH", 0x4D, 0, 0x8013))
        sb.confirm(first + 4, "done")
        for n, growth in enumerate(data["growth"]):
            sb.work_cmp_const(0x8013, 149 + n)
            sb.jump_if(CMP_NE, f"pass{n}")
            sb.work_set_const(0x8014, growth)
            sb.jump("seed")
            sb.label(f"pass{n}")
        sb.jump("done")
        sb.label("seed")
        sb.work_set_const(action, 0x201)
        sb.work_cmp_const(action, 0)
        sb.jump_if(CMP_EQ, "done")
        sb.narrate(first + 5)
        sb.label("done")
        sb.finish_all()
        sb.actors_unpause()
        sb.halt()

    body, script, _ = append_script_entry(body, interact)
    for uid, plot in enumerate(plots, 180):
        index = plot[7]
        x, z = plot[12:14]
        y = floor(x, z + 1)
        if y is None:
            raise ValueError(f"Unreachable berry plot at {x},{z}")
        item, amount = data["berries"][index]
        npc = bytearray(
            make_npc_record(
                uid=uid,
                obj_id=ACTOR_BASE + BERRY_TREE + 3 * (item - 149) + 2,
                scr_id=script,
                x=x,
                z=z,
                y_fx=round(y) * 4096,
            )
        )
        struct.pack_into("<3H", npc, 14, UNWRITTEN_SINNOH_PLOT_TAG + index, item, amount)
        table["npcs"].append(bytes(npc))
    return body, patch_gen5_dialogue_table(text, dict(enumerate(messages, first)))


def place_items(archive, objects, records, table, floor, body, text, skipped):
    placed = 0
    lines = {}
    first = struct.unpack_from("<H", text, 2)[0]
    for obj in objects:
        x, z = obj[12:14]
        y = floor(x, z)
        if y is None:
            # On Route 212 the ball sits on a ledge reached from the east.
            sides = {
                round(h)
                for dx, dz in ((0, 1), (0, -1), (1, 0), (-1, 0))
                if (h := floor(x + dx, z + dz)) is not None
            }
            if len(sides) != 1:
                skipped["ambiguous pickup height"] += 1
                continue
            y = sides.pop()
        # Scenes spawn temporary actors after their last permanent NPC.
        # A ball sharing one of those IDs can be moved or deleted instead.
        uid = 128 + placed
        if uid >= 254 or any(
            struct.unpack_from("<H", npc)[0] == uid for npc in table["npcs"]
        ):
            raise ValueError("Sinnoh pickup actor ID collision")
        flag = PICKUP_FLAGS + obj[5] - 7000
        _, item, name = records[obj[5]]
        line = pickup_lines(archive, lines, first, item, name)
        body, script, _ = append_script_entry(
            body, lambda sb: collect(sb, uid, flag, item, line)
        )
        table["npcs"].append(
            make_npc_record(
                uid=uid,
                obj_id=ACTOR_BASE + 87,
                scr_id=script,
                x=x,
                z=z,
                flag=flag,
                y_fx=round(y) * 4096,
            )
        )
        placed += 1
    return body, patch_gen5_dialogue_table(text, lines), placed


# Zone -> donor, source item, persistent flag, introduction and repeat lines.
TM_GIFTS = {
    132: (22, 390, 0x4590, (50, 51)),
    378: (0, 419, 0x4591, (0, 1)),
    366: (17, 404, 0x4592, (0, 1, 2)),
    395: (25, 383, 0x4593, (0, 1)),
    455: (0, 369, 0x4594, (0, 1)),
    41: (1, 375, 0x4595, (0, 3)),
    77: (0, 394, 0x459D, (4, 1)),
    79: (0, 331, 0x459E, (0, 1)),
    346: (10, 405, 0x459F, (8, 9)),
    432: (1, 415, 0x458F, (1, 2, 3, 4)),
}


# Stackable gifts need their own receipt bits, independent of Bag contents.
GIFT_WORK = 0x509D
# Receipts occupy bits 0..12. The two service introductions use the next two.
MET_DELETER, MET_REMINDER = 1 << 13, 1 << 14
ITEM_GIFTS = {
    24: (3, 217, 0, (3, 4)),
    27: (0, 230, 1, (0, 1)),
    45: (16, 26, 2, (17, 18)),
    51: (2, 13, 3, (2, 3)),
    52: (1, 238, 4, (0, 1)),
    62: (0, 3, 5, (1, 2)),
    104: (0, 253, 6, (0, 1)),
    141: (2, 288, 7, (2, 3)),
    191: (1, 232, 8, (0, 1)),
    342: (1, 17, 9, (55, 56)),
    354: (22, 111, 10, (0, 1)),
    369: (1, 218, 11, (0, 1)),
    498: (0, 30, 12, (0, 1)),
}
GIFTS = TM_GIFTS | ITEM_GIFTS


def npc_gift(archive, zone, events, index, floor, table, body, text, names, articles):
    from tools.unwritten.sinnoh_verity import end

    obj, source, receipt, lines = GIFTS[index]
    # Recycle moved from the old TM04 slot to Boundless TM113.
    item = 1041 if index == 79 else source
    tm = index in TM_GIFTS
    (donor,) = [o for o in events["objects"] if o[0] == obj]
    raw = archive.read(f"scripts/{zone['script']}.bin")
    bank = archive.read(f"messages/{zone['text']}.bin")
    start = entry_offset(raw, donor[5] - 1)
    give = struct.pack("<9H", 40, 0x8004, source, 40, 0x8005, 1, 125, 0x8004, 0x8005)
    if give not in raw[start : start + 96] or donor[4]:
        raise ValueError(f"Unexpected gift script in map {index}")
    if (
        not tm
        and dialogue(message_words(archive.read("messages/392.bin"), source))
        != names[item]
    ):
        raise ValueError(f"Unmapped gift item {source}")
    # Scene scripts already use the next sequential UIDs. Balls start at 128.
    uid = 127
    first = struct.unpack_from("<H", text, 2)[0]
    received = first + len(lines)
    new = {
        first + n: dialogue(
            message_words(bank, line), names=("[HILBERT]",), item_name=names[item]
        )
        for n, line in enumerate(lines)
    }
    if index == 354:
        new[first + 1] = (
            "Take the Odd Keystone to the stone\ntower on Route 209.[PAGE]Battle Pokémon in Hidden Grottoes\n32 times, then listen to the tower!"
        )
    name = names[item] if tm else articles[item]
    new[received] = f"[HILBERT] obtained {name}!"
    new[received + 1] = "There is no room in the Bag."

    if tm:
        new[received + 2] = "[HILBERT] received a PP Up!"

    def offer(sb):
        sb.actors_pause()
        sb.face_player()
        if tm:
            sb.flag_get(receipt)
        else:
            sb.emit(
                struct.pack("<6H", 0x29, 0x8010, GIFT_WORK, 0x12, 0x8010, 1 << receipt)
            )
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_NE, "repeat")
        if index == 432:
            sb.actor_msg(first, uid)
            sb.yes_no()
            sb.actor_msg_close()
            sb.work_cmp_const(0x8020, 0)
            sb.jump_if(CMP_NE, "decline")
            sb.say(first + 1, uid)
        else:
            for n in range(first, received - 1):
                sb.say(n, uid)
        if tm:
            sb.emit(struct.pack("<4H", 0xB8, item, 1, 0x8010))
            sb.work_cmp_const(0x8010, 1)
            sb.jump_if(CMP_NE, "new_tm")
            sb.emit(struct.pack("<4H", 0xB5, 51, 1, 0x8010))
            sb.work_cmp_const(0x8010, 0)
            sb.jump_if(CMP_EQ, "full")
            sb.narrate(received + 2)
            sb.jump("owned")
            sb.label("new_tm")
        sb.emit(struct.pack("<4H", 0xB5, item, 1, 0x8010))
        sb.work_cmp_const(0x8010, 0)
        sb.jump_if(CMP_EQ, "full")
        sb.narrate(received)
        if tm:
            sb.label("owned")
            sb.flag_set(receipt)
        else:
            sb.emit(struct.pack("<3H", 0x13, GIFT_WORK, 1 << receipt))
        sb.jump("done")
        sb.label("repeat")
        sb.say(received - 1, uid)
        sb.jump("done")
        if index == 432:
            sb.label("decline")
            sb.say(first + 2, uid)
            sb.jump("done")
        sb.label("full")
        sb.narrate(received + 1)
        sb.label("done")
        end(sb)

    body, entry, _ = append_script_entry(body, offer)
    x, z = donor[12:14]
    height = floor(x, z)
    if height is None:
        # The Oreburgh Hard Stone donor stands against solid scenery.
        dx, dz = ((0, -1), (0, 1), (-1, 0), (1, 0))[donor[6]]
        height = floor(x + dx, z + dz)
    if height is None:
        raise ValueError(f"Unreachable gift in map {index}")
    table["npcs"].append(
        make_npc_record(
            uid=uid,
            obj_id=ACTOR_BASE + donor[1],
            scr_id=entry,
            x=x,
            z=z,
            direction=donor[6],
            y_fx=round(height) * 4096,
        )
    )
    return body, patch_gen5_dialogue_table(text, new)
