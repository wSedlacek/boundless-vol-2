"""Reforged Defog occupies the spare HM slot immediately before Rock Climb."""

import struct
import zlib

ITEM = 1177
MOVE = 432
BIT = 253
ENTRY = struct.pack("<4H", ITEM, MOVE, 0x8008, BIT)


def stage_machine(path):
    data = path.read_bytes()
    magic, base, size, checksum = struct.unpack_from("<8sIII", data)
    payload = data[20:]
    if (
        magic != b"BB2AL8\0\0"
        or len(payload) != size
        or zlib.crc32(payload) != checksum
        or len(payload) != 0xEA0 + 106 * 8
        or payload[-8:] != bytes(8)
        or struct.pack("<4H", 1178, 431, 0x8007, 254) not in payload[0xEA0:]
        or any(
            row[0] == ITEM or row[3] == BIT
            for row in struct.iter_unpack("<4H", payload[0xEA0:])
        )
    ):
        raise ValueError("Unexpected extended machine table for Defog")
    payload = payload[:-8] + ENTRY + bytes(8)
    path.write_bytes(
        struct.pack("<8sIII", magic, base, len(payload), zlib.crc32(payload)) + payload
    )


def install(rom, archive, system, pak):
    from tools.unwritten.base_lib import decode_gen5_text, patch_gen5_dialogue_table

    items = pak.load_narc(rom, "a/0/2/4")
    if any(items[ITEM]) or decode_gen5_text(system[64])[ITEM] != "???":
        raise ValueError("HM08 item slot already in use")
    items[ITEM] = items[1178]
    pak.save_narc(rom, "a/0/2/4", items)
    for bank, label in (
        (
            63,
            "A strong wind clears away fog\nand blows away barriers such as\nReflect and Light Screen.",
        ),
        (64, "HM08"),
        (481, "an HM08"),
        (482, "HM08s"),
    ):
        system[bank] = patch_gen5_dialogue_table(system[bank], {ITEM: label})
    pak.save_narc(rom, "a/0/0/2", system)

    compat = archive.read("defog.bin")
    graphics = pak.load_narc(rom, "a/0/2/5")
    table = bytearray(graphics[-2])
    magic, count, stride = struct.unpack_from("<4sHH", table)
    start = 8 + (BIT - 101) * stride
    personal = pak.load_narc(rom, "a/0/1/6")
    levels = pak.load_narc(rom, "a/0/1/8")
    if (
        len(compat) != 494
        or magic != b"TML1"
        or len(table) != 8 + 154 * stride
        or len(personal) != count
        or any(table[start : start + stride])
    ):
        raise ValueError("Unexpected Defog compatibility table")
    for i, row in enumerate(personal):
        # For additions beyond the Platinum roster use Flying types and natural learners.
        if i < len(compat):
            allowed = compat[i]
        else:
            allowed = 2 in row[6:8] or (
                i < len(levels)
                and any(m == MOVE for m, _ in struct.iter_unpack("<HH", levels[i]))
            )
        if allowed:
            table[start + i // 8] |= 1 << (i % 8)
    graphics[-2] = bytes(table)
    pak.save_narc(rom, "a/0/2/5", graphics)
