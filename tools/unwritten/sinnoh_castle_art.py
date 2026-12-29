"""Flatten Reforged's three-entry Castle service board for Gen 5 BG1."""

import struct


def artwork(game):
    from ndspy import lz10
    from ndspy.narc import NARC

    files = NARC(
        game.getFileByName("resource/eng/frontier_graphic/frontier_bg.narc")
    ).files

    def read(index, kind):
        raw = files[index]
        data = lz10.decompress(raw) if raw[0] == 16 else raw
        if data[:4] != kind:
            raise ValueError(f"Unexpected Castle graphics member {index}")
        return data

    tiles = read(34, b"RGCN")
    chars = tiles[48 : 48 + struct.unpack_from("<I", tiles, 40)[0]]
    maps = [read(i, b"RCSN")[36:] for i in (35, 38)]
    colors = read(138, b"RLCN")[40:]
    if (
        len(chars) != 512 * 32
        or any(len(m) != 768 * 2 for m in maps)
        or len(colors) != 512
    ):
        raise ValueError("Unexpected Castle service board size")

    base = list(struct.unpack_from("<16H", colors))
    card = struct.unpack_from("<16H", colors, 3 * 32)
    # Keep the extra color of the HP cards in the text bank. A single 32x32
    # Pokémon icon can cross from the gold background onto the card beneath.
    text = base.copy()
    text[2], text[5] = card[2], card[5]
    selected = text.copy()
    selected[8] = selected[15] = base[3]
    selected[5], selected[14] = base[7], base[5]
    out = bytearray(struct.pack("<48H", *base, *text, *selected))

    def pixel(entry, x, y):
        tile = entry & 1023
        bank = entry >> 12
        if bank not in (0, 3) or tile >= 512:
            raise ValueError("Invalid Castle background tile")
        if entry & 1024:
            x = 7 - x
        if entry & 2048:
            y = 7 - y
        byte = chars[32 * tile + 4 * y + x // 2]
        index = (byte >> (4 * (x & 1))) & 15
        return (base if not bank else card)[index] if index else None

    for i, (under, over) in enumerate(zip(*(struct.unpack("<768H", m) for m in maps))):
        tx, ty = i % 32, i // 32
        panel = (5 <= tx < 27 and 1 <= ty < 9) or (4 <= tx < 28 and 11 <= ty < 23)
        palette = text if panel else base
        for y in range(8):
            for x in range(0, 8, 2):
                pair = 0
                for dx in range(2):
                    color = pixel(over, x + dx, y) or pixel(under, x + dx, y)
                    if color not in palette[1:]:
                        raise ValueError("Unrepresentable Castle service board color")
                    pair |= palette.index(color, 1) << (4 * dx)
                out.append(pair)
    return bytes(out)
