"""Build Sinnoh counter inventories in the native priced Mart archives."""

import struct

from tools.unwritten.base_lib import build_tm_move_map, decode_gen5_text
from tools.unwritten import build_unwritten_pak as pak
from tools.unwritten.import_sinnoh_maps import message_words
from tools.unwritten.unwritten_layout import (
    UNWRITTEN_SINNOH_BADGE_STAGES,
    UNWRITTEN_SINNOH_CHAMPION_STAGE,
    UNWRITTEN_SINNOH_STORY_WORK,
)
from tools.unwritten.story_scripts import CMP_LT

STOCK = "a/2/8/2"
COUNTS = "a/2/8/3"
COMMON = 25
GLOBAL_SHOP = 10110
BP_COUNTERS = (0xFE, 0xFD)
# Individual vendors that use field transactions in Platinum.
HONEY, MULCH, MILK, COOKIE = 256, 355, 492, 566
VENDORS = {
    HONEY: (2, (94,), 100),
    MULCH: (2, (95, 96, 97, 98), 200),
    MILK: (1, (33,), 500),
    COOKIE: (1, (42,), 200),
}
STAGES = (0, *UNWRITTEN_SINNOH_BADGE_STAGES, UNWRITTEN_SINNOH_CHAMPION_STAGE)


def install(rom, data, archive, system):
    from tools.unwritten.sinnoh_scripts import dialogue

    files = pak.load_narc(rom, STOCK)
    (counts,) = pak.load_narc(rom, COUNTS)
    if len(files) != len(counts) or len(files) <= 79:
        raise ValueError("Unexpected Boundless priced shop archive")
    counts = bytearray(counts)
    native = decode_gen5_text(system[64])
    item_data = pak.load_narc(rom, "a/0/2/4")
    source = archive.read("messages/392.bin")
    moves = build_tm_move_map(rom)
    if moves.get(1043) != 446:
        raise ValueError("Missing Stealth Rock TM")
    items = {}
    for row in data["shops"]:
        for item, _, _ in row:
            if item in items:
                continue
            name = dialogue(message_words(source, item))
            if item == 620:
                items[item] = 1043
            elif 137 <= item <= 146:
                # Mail designs differ between generations. Keep the native
                # stationery slots so letters remain usable outside Sinnoh.
                if "Mail" not in native[item]:
                    raise ValueError(f"Missing Mail slot {item}")
                items[item] = item
            else:
                items[item] = item if native[item] == name else native.index(name)

    counters = []
    for row in data["shops"]:
        tiers = []
        for required in sorted({rank for _, rank, _ in row}):
            stock = [
                (items[item], price) for item, rank, price in row if rank <= required
            ]
            # Native specialty lists start six files after their script ID.
            shop_id = len(files) - 6
            if shop_id >= 0xEF or len(stock) > 32:
                raise ValueError("Sinnoh counter exceeds native shop capacity")
            ids = [item for item, _ in stock] + [0xFFFF]
            if len(ids) % 2:
                ids.append(0)
            # The Bag pays half the native value even after leaving Sinnoh.
            # Veilstone's five ₽20 berries would otherwise sell for ₽300.
            prices = [
                10 * struct.unpack_from("<H", item_data[item])[0]
                if 159 <= item <= 163
                else price
                for item, price in stock
            ]
            files.append(struct.pack(f"<{len(ids)}H{len(prices)}I", *ids, *prices))
            counts.append(len(stock))
            tiers.append((STAGES[required], shop_id))
        counters.append(tiers)
    data["vendors"] = {}
    for room, (_, stock, price) in VENDORS.items():
        data["vendors"][room] = len(files) - 6
        ids = [*stock, 0xFFFF]
        if len(ids) % 2:
            ids.append(0)
        files.append(
            struct.pack(f"<{len(ids)}H{len(stock)}I", *ids, *([price] * len(stock)))
        )
        counts.append(len(stock))
    # The native Frontier shop resolves these two files from the end of the archive.
    if len(data["frontier_stock"]) != 2:
        raise ValueError("Expected BP items and TMs")
    for row in data["frontier_stock"]:
        if len(files) - 6 >= 0xEF or len(row) > 45:
            raise ValueError("Frontier exchange exceeds native BP shop capacity")
        ids = []
        for item, _, move in row:
            if move:
                if moves.get(item) != move:
                    item = next(key for key, value in moves.items() if value == move)
            else:
                name = dialogue(message_words(source, item))
                if native[item] != name:
                    item = native.index(name)
            ids.append(item)
        if len(set(ids)) != len(row):
            raise ValueError("Duplicate BP exchange reward")
        ids.append(0xFFFF)
        if len(ids) % 2:
            ids.append(0)
        files.append(
            struct.pack(
                f"<{len(ids)}H{len(row)}I", *ids, *(price for _, price, _ in row)
            )
        )
        counts.append(len(row))
    pak.save_narc(rom, STOCK, files)
    pak.save_narc(rom, COUNTS, [bytes(counts)])
    return counters


def identify(raw, pos, gfx):
    if gfx not in (17, 18, 24, 25):
        return None
    # Reforged's two late-game clerks have a six-badge stock check.
    gate = bytes.fromhex("5d010c8011000c8006001c000016000000")
    gated = raw.startswith(gate, pos)
    if gated:
        pos += len(gate)
    if not raw.startswith(struct.pack("<4H", 73, 1500, 96, 104), pos):
        return None
    pos += 8
    if raw.startswith(struct.pack("<2H", 20, 2019), pos):
        pos += 4
    elif raw.startswith(struct.pack("<HB", 44, 0), pos):
        pos += 3
    else:
        return None
    if pos + 10 > len(raw):
        return None
    close, command, key, release, end = struct.unpack_from("<5H", raw, pos)
    if (close, release, end) != (53, 97, 2):
        return None
    if command == 0x147 and key in (0, 1):
        return COMMON
    if command != 0x148 or key >= COMMON or gated != (key in (22, 24)):
        return None
    return key


def friendly_shop(sb, shop_id, *, tm=False):
    # Black 2's shared shop script owns greetings, Buy/Sell, Bag and return.
    sb.work_set_const(0x8000, shop_id)
    sb.work_set_const(0x8001, 2 if tm else 1)
    sb.emit(struct.pack("<2H", 0x1C, GLOBAL_SHOP))


def open_shop(sb, counter, tiers):
    if counter == 4:
        sb.parent_actor_msg(0)
        sb.last_key_wait()
        sb.actor_msg_close()
    if counter in (22, 24):
        sb.work_cmp_const(UNWRITTEN_SINNOH_STORY_WORK, tiers[0][0])
        sb.jump_if(CMP_LT, "closed")
    for stage, shop_id in reversed(tiers):
        if stage != tiers[0][0]:
            sb.work_cmp_const(UNWRITTEN_SINNOH_STORY_WORK, stage)
            sb.jump_if(CMP_LT, f"below{stage}")
        friendly_shop(sb, shop_id, tm=counter in (12, 13))
        sb.jump("done")
        if stage != tiers[0][0]:
            sb.label(f"below{stage}")
    if counter in (22, 24):
        sb.label("closed")
        sb.parent_actor_msg(7 if counter == 22 else 8)
        sb.last_key_wait()
        sb.actor_msg_close()
    sb.label("done")


def food_counter(archive, zone, events, body, text, table, *, room, shop):
    from tools.unwritten.sinnoh_oreburgh import actor
    from tools.unwritten.sinnoh_verity import end
    from tools.unwritten.story_johto_siege import append_script_entry

    obj, _, price = VENDORS[room]
    source = next(o for o in events["objects"] if o[0] == obj)
    raw = archive.read(f"scripts/{zone['script']}.bin")
    if struct.pack("<H", price) not in raw:
        raise ValueError(f"Missing food price in room {room}")

    def vendor(sb):
        sb.actors_pause()
        sb.se_play()
        sb.face_player()
        friendly_shop(sb, shop)
        end(sb)

    body, entry, _ = append_script_entry(body, vendor)
    actor(table, events, obj, entry, 0)
    x, z = source[12:14]
    dx, dz = ((0, -1), (0, 1), (-1, 0), (1, 0))[source[6]]
    table["bgs"].append(struct.pack("<4H3i", entry, 0, 4, 0, x + dx, z + dz, 0))
    return body, text
