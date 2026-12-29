"""Convert the Reforged partners' five throw poses to BW2 multi-cell sprites."""

import struct

from tools.port.banner3d.bnr import lz11, unlz11

# Dawn, Barry, Cheryl, Riley, Marley, Buck, Mira. Same order as unwritten_sinnoh_trainer_back.
PARTNERS = (96, 63, 90, 91, 92, 93, 94)
BASE = 36


def bank(magic, kind, payload):
    return (
        struct.pack(
            "<4sHHIHH4sI",
            magic,
            0xFEFF,
            0x100,
            24 + len(payload),
            16,
            1,
            kind,
            8 + len(payload),
        )
        + payload
    )


def animation(magic, sequences):
    entries = bytearray()
    frames = bytearray()
    poses = bytearray()
    cell = magic == b"RNAN"
    kind = 0x10001 if cell else 0x20000
    for mode, steps in sequences:
        entries.extend(struct.pack("<HHIII", len(steps), 0, kind, mode, len(frames)))
        for pose, ticks in steps:
            frames.extend(struct.pack("<IHH", len(poses), ticks, 0xBEEF))
            if cell:
                # Fit the DS 80px canvas to the native trainer scale (1.5 in FX32).
                poses.extend(struct.pack("<HHii2h", pose, 0, 6144, 6144, 0, 0))
            else:
                poses.extend(struct.pack("<HH", pose, 0xCCCC))
    header = struct.pack(
        "<HH5I",
        len(sequences),
        len(frames) // 8,
        24,
        24 + len(entries),
        24 + len(entries) + len(frames),
        0,
        0,
    )
    return bank(magic, b"KNBA", header + entries + frames + poses)


def partner_files(template, picture):
    from tools.unwritten.sinnoh_trainers import portrait_files, scan_portrait

    if len(picture) != 5 * 3200 + 32:
        raise ValueError("Expected five 80x80 partner frames and a palette")
    files = portrait_files(template, picture[:3200] + picture[-32:])
    texture = bytearray(unlz11(files[1]))
    texture[48:16432] = bytes(16384)
    quads = bytearray(struct.pack("<I4H", 5, 0, 0, 0, 0))
    # Each native cell has two quads. Trim transparent columns to fit ten
    # half-frames into three rows of the resident 256x128 4bpp texture.
    u = v = 0
    for pose in range(5):
        frame = picture[pose * 3200 : (pose + 1) * 3200]
        pixels = scan_portrait(frame)
        for top in (0, 40):
            rows = [pixels[y * 128 : y * 128 + 40] for y in range(top, top + 40)]
            left = min(len(row) - len(row.lstrip(b"\0")) for row in rows)
            right = max(len(row.rstrip(b"\0")) for row in rows)
            width = right - left
            if u + width > 128:
                u = 0
                v += 40
            if width <= 0 or v + 40 > 128:
                raise ValueError("Partner poses exceed native texture budget")
            for y, row in enumerate(rows):
                offset = 48 + (v + y) * 128 + u
                texture[offset : offset + width] = row[left:right]
            quads.extend(
                struct.pack(
                    "<6i",
                    (2 * left - 40) << 8,
                    (40 - top) << 8,
                    2 * width << 12,
                    40 << 12,
                    2 * u << 12,
                    v << 12,
                )
            )
            u += width
    files[1] = lz11(bytes(texture))
    # The renderer reads the geometry from the BIN. Nitro still needs a
    # valid cell for each pose when it advances the animation controller.
    cell = template[2]
    if cell[48:50] != b"\x04\0" or len(cell) < 80:
        raise ValueError("Unexpected trainer cell template")
    files[2] = bank(
        b"RECN",
        b"KBEC",
        struct.pack("<H", 5) + cell[26:48] + cell[48:56] * 5 + cell[56:80],
    )
    files[3] = lz11(animation(b"RNAN", [(2, [(i, 4)]) for i in range(5)]))
    records = b"".join(struct.pack("<HHI", 1, 1, i * 8) for i in range(5))
    nodes = b"".join(struct.pack("<HhhH", i, 8, -64, 0x21) for i in range(5))
    files[4] = bank(
        b"RCMN",
        b"KBCM",
        struct.pack("<HH4I", 5, 0xBEEF, 20, 60, 0, 0) + records + nodes,
    )
    # Match the ball release at frame 40 of the native throw sequence.
    files[5] = animation(
        b"RAMN", [(1, [(0, 4)]), (2, [(0, 20), (1, 12), (2, 8), (3, 14), (4, 46)])]
    )
    files[6] = bytes(quads)
    return files


def install(rom, archive, pak, classes):
    if tuple(classes[c] for c in PARTNERS) != (96, 103, 98, 236, 237, 239, 240):
        raise ValueError(
            "Sinnoh partner classes disagree with the native sprite mapping"
        )
    backs = pak.load_narc(rom, "a/0/7/2")
    if len(backs) != 284:
        raise ValueError("Unexpected native trainer back sprite bank")
    template = backs[19 * 8 : 20 * 8]
    backs.extend([b""] * (BASE * 8 - len(backs)))
    for i in range(len(PARTNERS)):
        backs.extend(partner_files(template, archive.read(f"trainers/back-{i}.bin")))
    pak.save_narc(rom, "a/0/7/2", backs)
