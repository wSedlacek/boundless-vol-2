"""Resort Area Villa. The room model excludes the separately ordered furniture."""

import struct

from tools.unwritten.base_lib import patch_gen5_dialogue_table
from tools.unwritten.kanto import LOCAL_FLAG, build_init
from tools.unwritten.sinnoh_actors import ACTOR_BASE, BARRY, DAWN, ROWAN
from tools.unwritten.sinnoh_oreburgh import actor, scene_data
from tools.unwritten.sinnoh_verity import end, on_step
from tools.unwritten.story_johto_siege import append_script_entry
from tools.unwritten.story_scripts import (
    make_npc_record,
    CMP_EQ,
    CMP_NE,
    CMP_LT,
    CMP_GE,
    DIR_UP,
    DIR_RIGHT,
    DIR_LEFT,
    UNWRITTEN_WORK_STORY_ACTION as ACTION,
)

ROOM = 464
RESORT = 457
FIRST_MODEL = 559
OWNED = 0x515A  # Two ten-bit words. Higher literals can be decoded as work references.


VISITOR, CLUB_BATTLES, PLANTINGS, HATCHED = range(0x515C, 0x5160)
VISITS = {
    0: (BARRY, 9),
    1: (DAWN, 10),
    7: (ROWAN, 12),
    9: (ACTOR_BASE + 127, 13),
    14: (ACTOR_BASE + 138, 14),
}


def layout(field):
    row = struct.Struct("<HHiii4h")
    first = row.pack(0, 1, 200 << 12, 0, 112 << 12, 11, 5, 13, 8)
    models = struct.pack("<20I", *range(FIRST_MODEL, FIRST_MODEL + 20))
    if field.count(first) != 1 or field.count(models) != 1:
        raise ValueError("Unexpected Villa furniture tables")
    start = field.index(first)
    rows = list(row.iter_unpack(field[start : start + 23 * row.size]))
    if sorted(r[0] for r in rows) != sorted([*range(20), 9, 9, 9]):
        raise ValueError("Unexpected Villa furniture kinds")
    for _, solid, _, _, _, l, t, r, b in rows:
        if not (0 <= l <= r < 32 and 0 <= t <= b < 32 and solid == int(bool(l))):
            raise ValueError("Invalid Villa footprint")
    return rows


def furnish(data, lands, locations, first):
    from tools.unwritten import hgss_to_bw2_map as maps

    (idx,) = locations[data["zones"][ROOM]["matrix"]][3]
    model, terrain, raw = maps.unpack_bw2_wb_chunk(lands[idx - first])
    props = maps.unpack_bw2_props(raw)
    extra = bytearray(b"VILA")
    for kind, _, x, y, z, left, top, right, bottom in data["villa"]:
        props.append(
            dict(
                resource_id=data["prop_models"].index(FIRST_MODEL + kind),
                x=x - (256 << 12),
                y=y,
                z=(256 << 12) - z,
                rotation_y=0,
            )
        )
        extra.extend(
            struct.pack(
                "<H5Bx", OWNED + kind // 10, kind % 10, left, top, right, bottom
            )
        )
    lands[idx - first] = maps.pack_bw2_wb_chunk(
        model, terrain + extra, maps.pack_bw2_props(props), strip_embedded_tex=False
    )


NAMES = (
    "Table",
    "Big Sofa",
    "Small Sofa",
    "Bed",
    "Night Table",
    "TV",
    "Audio System",
    "Bookshelf",
    "Rack",
    "Houseplant",
    "PC Desk",
    "Music Box",
    "Pokémon Bust",
    "Silver Pokémon Bust",
    "Piano",
    "Guest Set",
    "Wall Clock",
    "Masterpiece",
    "Tea Set",
    "Chandelier",
)


def prices(raw):
    pos = raw.index(struct.pack("<HHIH", 0x71, 0x8003, 0, 0x1B))
    result = []
    for i in range(len(NAMES)):
        op, slot, price, ret = struct.unpack_from("<HHIH", raw, pos + i * 10)
        if (
            (op, slot, ret) != (0x71, 0x8003, 0x1B)
            or price % 100
            or price > 220000
            or bool(price) != bool(i)
        ):
            raise ValueError("Invalid Villa order form")
        result.append(price)
    return result


def check(sb, kind):
    sb.emit(
        struct.pack(
            "<6H", 0x29, 0x8010, OWNED + kind // 10, 0x12, 0x8010, 1 << (kind % 10)
        )
    )
    sb.work_cmp_const(0x8010, 0)


# Purchase visits use 1..15. A day without a guest is 99. Otherwise
# each visitor has five possible lines, with +100 once invited inside.
NO_GUEST = 99
DAILY = 100
INVITED = 100
INVITATIONS = {2: 14, 4: 17, 5: 15, 7: 18, 9: 16}
RESIDENTS = (1, 0, 2, 3, 4, 5, 6, 7, 9, 8, 10, 11, 12, 13)
PAIRS = {13: (11, 13), 14: (7, 10)}


def guest_start(guest, outside=False):
    accepted = guest in INVITATIONS and not outside
    return DAILY + guest * 5 + (INVITED if accepted else 0)


def guest_flags(sb, outside, first):
    if outside:
        sb.work_set_const(ACTION, 0x209)
    for guest in INVITATIONS if outside else range(15):
        flag = LOCAL_FLAG - guest - 1
        if guest != 14:
            sb.flag_set(flag)
        start = guest_start(guest, outside)
        sb.work_cmp_const(VISITOR, start)
        sb.jump_if(CMP_LT, f"hidden{guest}")
        sb.work_cmp_const(VISITOR, start + 5)
        sb.jump_if(CMP_GE, f"hidden{guest}")
        if outside or guest not in PAIRS:
            sb.flag_reset(flag)
        else:
            for side, obj in enumerate(PAIRS[guest]):
                slot = RESIDENTS.index(obj)
                sb.flag_reset(LOCAL_FLAG - slot - 1)
                if guest == 14:
                    sb.emit(
                        struct.pack(
                            "<6H",
                            0x1D9,
                            first + slot,
                            DIR_LEFT if side else DIR_RIGHT,
                            6 + side,
                            0,
                            8,
                        )
                    )
        sb.label(f"hidden{guest}")


def invitations(body, table, events, base):
    for index, (guest, obj) in enumerate(INVITATIONS.items()):
        uid = len(table["npcs"]) + 1
        line = 10 + 3 * index

        def invite(sb):
            sb.actors_pause()
            sb.face_player()
            sb.actor_msg(line, uid)
            sb.yes_no(0x8020)
            sb.actor_msg_close()
            sb.work_cmp_const(0x8020, 0)
            sb.jump_if(CMP_NE, "declined")
            sb.say(line + 1, uid)
            sb.emit(struct.pack("<3H", 0x26, VISITOR, INVITED))
            sb.map_change_warp(base + ROOM, 10, 10, DIR_UP)
            end(sb)
            sb.label("declined")
            sb.say(line + 2, uid)
            end(sb)

        body, entry, _ = append_script_entry(body, invite)
        actor(table, events, obj, entry, 48, LOCAL_FLAG - guest - 1)
    return body


def residents(archive, zone, body, table, events, messages):
    _, lines = scene_data(
        archive,
        zone,
        (*range(15, 25), *range(30, 97), 190),
        names=("Barry", "[HILBERT]"),
    )
    lines[40] = "Roark: I wonder what kind of rocks\nlie beneath the Resort Area."
    lines[41] = (
        "Roark: If it were me, I would display\nthe things I dig up at the mine."
    )
    lines[43] = "Roark: Is there a good spot here\nfor a piece of Oreburgh coal?"
    messages.update({i: t for i, t in lines.items() if i < 89 or i == 190})
    # Fourteen records fit in the field buffer. Reuse the solo actors for pairs.
    first = len(table["npcs"]) + 1
    exchanges = {}
    key = 220
    for line in range(89, 97):
        pair = 13 if line < 92 else 14
        speakers = ("Volkner", "Flint") if pair == 13 else ("Maylene", "Candice")
        speaker = None
        exchanges[line] = []
        for page in lines[line].split("[PAGE]"):
            for name, member in zip(speakers, PAIRS[pair], strict=True):
                if page.startswith(name + ":"):
                    speaker = first + RESIDENTS.index(member)
            if speaker is None:
                raise ValueError(f"Missing Villa speaker for {line}")
            messages[key] = page
            exchanges[line].append((key, speaker))
            key += 1
    for slot, obj in enumerate(RESIDENTS):
        uid = first + slot

        def chat(sb):
            sb.actors_pause()
            sb.face_player()

            def speak(line):
                for key, speaker in exchanges.get(line, [(line, uid)]):
                    sb.say(key, speaker)

            def conversation(guest, variants):
                for idx, line in enumerate(variants):
                    if idx != 4:
                        sb.work_cmp_const(VISITOR, guest_start(guest) + idx)
                        sb.jump_if(CMP_NE, f"next{guest}_{idx}")
                    if line == 96:
                        check(sb, 18)
                        sb.jump_if(CMP_EQ, "no_tea")
                    speak(line)
                    sb.jump("done")
                    sb.label(f"next{guest}_{idx}")
                if guest == 14:
                    sb.label("no_tea")
                    speak(95)

            if slot < 13:
                variants = (
                    (190, 21, 22, 23, 24)
                    if slot == 1
                    else range(15, 20)
                    if slot == 0
                    else range(20 + 5 * slot, 25 + 5 * slot)
                )
                if slot in (7, 10, 11):
                    sb.work_cmp_const(VISITOR, guest_start(13 if slot == 11 else 14))
                    sb.jump_if(CMP_LT, "solo")
                    sb.work_cmp_const(VISITOR, guest_start(14) + 5)
                    sb.jump_if(CMP_LT, "pair")
                    sb.label("solo")
                conversation(slot, variants)
            sb.label("pair")
            if obj in PAIRS[13]:
                conversation(
                    13, (86, 88, 89, 90, 91) if obj == 11 else (85, 87, 89, 90, 91)
                )
            elif obj in PAIRS[14]:
                conversation(14, range(92, 97))
            sb.label("done")
            end(sb)

        body, entry, _ = append_script_entry(body, chat)
        actor(
            table,
            events,
            obj,
            entry,
            0,
            LOCAL_FLAG - slot - 1,
            graphic=DAWN - ACTOR_BASE if slot == 1 else None,
        )
    return body


def owner_init(body, table, *, outside):
    first = len(table["npcs"]) + 1 + len(VISITS)

    def init(sb):
        guest_flags(sb, outside, first)
        if not outside:
            for slot, kind in enumerate(VISITS, 1):
                sb.flag_set(LOCAL_FLAG + slot)
                sb.work_cmp_const(VISITOR, kind + 1)
                sb.jump_if(CMP_NE, f"skip{slot}")
                sb.flag_reset(LOCAL_FLAG + slot)
                sb.label(f"skip{slot}")
        sb.flag_reset(LOCAL_FLAG)
        check(sb, 0)
        sb.jump_if(CMP_NE, "hide")
        if outside:
            sb.work_cmp_const(OWNED + 1, 0)
            sb.jump_if(CMP_NE, "hide")
        sb.halt()
        sb.label("hide")
        sb.flag_set(LOCAL_FLAG)
        sb.halt()

    body, entry, _ = append_script_entry(body, init)
    table["trailer"] = build_init([(2, entry)], [])
    return body


def resort(archive, zone, events, body, text, table, *, base):
    _, messages = scene_data(archive, zone, (6, 7, 8, *range(10, 25)))
    owner = len(table["npcs"]) + 1
    messages[90] = "Accept the Villa?"

    def offer(sb):
        sb.actors_pause()
        sb.say(6, owner)
        sb.confirm(90, "no")
        sb.say(7, owner)
        sb.work_set_const(OWNED + 1, 1024)
        sb.map_change_warp(base + ROOM, 9, 7, DIR_UP)
        end(sb)
        sb.label("no")
        sb.say(8, owner)
        end(sb)

    body = owner_init(body, table, outside=True)
    body, entry, _ = append_script_entry(body, offer)
    actor(table, events, 13, entry, 48, LOCAL_FLAG)
    on_step(table, events, 8, 0, entry, y=48, work=OWNED + 1)
    body = invitations(body, table, events, base)
    return body, patch_gen5_dialogue_table(text, messages)


def room(archive, zone, events, body, text, table, *, base, layout):
    raw, messages = scene_data(
        archive, zone, (0, 1, 3, 4, 7, *range(99, 119), 120, 122, 123)
    )
    costs = prices(raw)
    owner = len(table["npcs"]) + 1
    messages[160] = "Order the Table for free?"
    messages[161] = "Cancel"

    _, greetings = scene_data(
        archive,
        zone,
        [line for _, line in VISITS.values()],
        names=("Barry", "[HILBERT]"),
    )
    messages.update(greetings)

    def deliver(sb, kind):
        if kind in VISITS:
            sb.work_set_const(VISITOR, kind + 1)
        sb.map_change_warp(
            base + ROOM, 10, 7, DIR_LEFT if kind in VISITS else DIR_RIGHT
        )
        end(sb)

    def welcome(sb):
        sb.actors_pause()
        sb.face_player()
        sb.say(0, owner)
        sb.confirm(160, "later")
        sb.work_set_const(OWNED + 1, 1024)
        sb.work_set_const(OWNED, 1)
        sb.narrate(3)
        sb.say(4, owner)
        deliver(sb, 0)
        sb.label("later")
        sb.say(1, owner)
        end(sb)

    def order(sb):
        sb.actors_pause()
        check(sb, 0)
        sb.jump_if(CMP_EQ, "done")
        sb.system_msg(120)
        sb.list_menu_top_right(res_var=0x8018, y=1, cancellable=1)
        for i in range(1, len(NAMES)):
            if i == 14:
                sb.emit(struct.pack("<3H", 0x228, 0x47, 0x8010))
                sb.work_cmp_const(0x8010, 10)
                sb.jump_if(CMP_LT, "skip14")
            elif i in (15, 16, 17):
                work, count = {
                    15: (CLUB_BATTLES, 50),
                    16: (PLANTINGS, 50),
                    17: (HATCHED, 30),
                }[i]
                sb.work_cmp_const(work, count)
                sb.jump_if(CMP_LT, f"skip{i}")
            elif i == 19:
                sb.work_set_const(ACTION, 0x208)
                sb.work_cmp_const(ACTION, 0)
                sb.jump_if(CMP_EQ, "skip19")
            sb.list_menu_add(170 + i, i)
            sb.label(f"skip{i}")
        sb.list_menu_add(161, 0)
        sb.list_menu_show()
        sb.system_msg_close()
        for i in range(1, len(NAMES)):
            sb.work_cmp_const(0x8018, i)
            sb.jump_if(CMP_NE, f"next{i}")
            check(sb, i)
            sb.jump_if(CMP_NE, "owned")
            sb.confirm(200 + i, "done")
            sb.work_set_const(ACTION, 0x2000 + costs[i] // 100)
            sb.work_cmp_const(ACTION, 0)
            sb.jump_if(CMP_EQ, "poor")
            sb.emit(struct.pack("<3H", 0x13, OWNED + i // 10, 1 << (i % 10)))
            sb.narrate(7)
            deliver(sb, i)
            sb.label(f"next{i}")
        sb.jump("done")
        sb.label("poor")
        sb.narrate(123)
        sb.jump("done")
        sb.label("owned")
        sb.narrate(122)
        sb.label("done")
        end(sb)

    body = owner_init(body, table, outside=False)
    body, entry, _ = append_script_entry(body, welcome)
    actor(table, events, 14, entry, 0, LOCAL_FLAG)
    for slot, (kind, (graphic, line)) in enumerate(VISITS.items(), 1):
        uid = len(table["npcs"]) + 1

        def visit(sb):
            sb.actors_pause()
            sb.face_player()
            sb.say(line, uid)
            sb.work_set_const(VISITOR, NO_GUEST)
            sb.actor_delete(uid)
            sb.flag_set(LOCAL_FLAG + slot)
            end(sb)

        body, entry, _ = append_script_entry(body, visit)
        table["npcs"].append(
            make_npc_record(
                uid=uid,
                obj_id=graphic,
                scr_id=entry,
                x=9,
                z=7,
                direction=DIR_RIGHT,
                y_fx=0,
                flag=LOCAL_FLAG + slot,
            )
        )

    body = residents(archive, zone, body, table, events, messages)
    body, entry, _ = append_script_entry(body, order)
    form = {(row[2], row[4]) for row in events["background"] if row[0] == 44}
    for x, z in sorted(form):
        table["bgs"].append(struct.pack("<4H3i", entry, 0, 4, 0, x, z, 0))
    for i, name in enumerate(NAMES):
        messages[170 + i] = name
        messages[200 + i] = f"Order the {name}\nfor ${costs[i]:,}?"

        def inspect(sb):
            check(sb, i)
            sb.jump_if(CMP_EQ, "skip")
            sb.actors_pause()
            sb.narrate(99 + i)
            end(sb)
            sb.label("skip")
            sb.halt()

        body, entry, _ = append_script_entry(body, inspect)
        for kind, solid, _, _, _, left, top, right, bottom in layout:
            if kind != i or not solid:
                continue
            for x in range(left, right + 1):
                for z in range(top, bottom + 1):
                    if (x, z) in form or (left < x < right and top < z < bottom):
                        continue
                    table["bgs"].append(struct.pack("<4H3i", entry, 0, 4, 0, x, z, 0))
    return body, patch_gen5_dialogue_table(text, messages)
