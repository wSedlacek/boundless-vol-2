"""Factory rental and swap graphics from the supplied Reforged ROM."""

import struct

from ndspy import lz10
from ndspy.narc import NARC


def _object(chars, cells, palette, cell):
    count, _, offset = struct.unpack_from("<HHI", cells, 48 + 16 * cell)
    pixels = {}
    sizes = (
        ((8, 8), (16, 16), (32, 32), (64, 64)),
        ((16, 8), (32, 8), (32, 16), (64, 32)),
        ((8, 16), (8, 32), (16, 32), (32, 64)),
    )
    for j in reversed(range(count)):
        y, x, attr = struct.unpack_from("<3H", cells, 48 + 36 * 16 + offset + 6 * j)
        w, h = sizes[y >> 14][x >> 14]
        left = (x + 256) % 512 - 256
        top = (y + 128) % 256 - 128
        bank = struct.unpack_from("<16H", palette, 40 + 32 * (attr >> 12))
        start = 48 + 32 * (attr & 1023)
        for row in range(h):
            for col in range(w):
                tile = row // 8 * (w // 8) + col // 8
                byte = chars[start + tile * 32 + row % 8 * 4 + col % 8 // 2]
                index = (byte >> (4 * (col % 2))) & 15
                if index:
                    px = left + (w - 1 - col if x & 4096 else col)
                    py = top + (h - 1 - row if x & 8192 else row)
                    pixels[px, py] = bank[index]
    return pixels


def _screen(chars, screen, palette, ball):
    pixels = []
    for t in struct.unpack_from("<768H", screen, 36):
        bank = struct.unpack_from("<16H", palette, 40 + 32 * (t >> 12))
        start = 48 + 32 * (t & 1023)
        tile = [bank[p] for b in chars[start : start + 32] for p in (b & 15, b >> 4)]
        pixels.append(
            [
                tile[(7 - y if t & 2048 else y) * 8 + (7 - x if t & 1024 else x)]
                for y in range(8)
                for x in range(8)
            ]
        )
    for (x, y), color in ball.items():
        x += 36
        y += 28
        pixels[y // 8 * 32 + x // 8][y % 8 * 8 + x % 8] = color
    return pixels


def _bank(i):
    y, x = divmod(i, 32)
    if 1 <= y < 5 and 3 <= x < 7:
        return 4
    if y < 11:
        return int(x >= 21)
    if y in (11, 19):
        return 2
    return 3 if y < 19 else 0


def _pack(pixels, palette):
    indices = {color: i for i, color in enumerate(palette) if i}
    values = [indices[c] if c is not None else 0 for c in pixels]
    return bytes(a | b << 4 for a, b in zip(values[::2], values[1::2], strict=True))


def artwork(game) -> bytes:
    root = "resource/eng/frontier_graphic/"
    bg = NARC(game.getFileByName(root + "frontier_bg.narc")).files
    obj = NARC(game.getFileByName(root + "frontier_obj.narc")).files
    chars, cells = (lz10.decompress(obj[n]) for n in (0, 2))
    if struct.unpack_from("<HHI", cells, 24) != (36, 1, 24):
        raise ValueError("Unexpected Factory object layout")
    ball = _object(chars, cells, obj[36], 22)
    frame = _object(chars, cells, obj[36], 28)
    # The middle 32x32 uses a separate Gen 5 party icon palette per rental.
    cursor = []
    for ty in range(5):
        for tx in range(5):
            for y in range(ty * 8, ty * 8 + 8):
                for x in range(tx * 8, tx * 8 + 8):
                    cursor.append(
                        None
                        if 4 <= x < 36 and 4 <= y < 36
                        else frame.get((x - 16, y - 24))
                    )
    out = bytearray()
    for member in (11, 12):
        pixels = _screen(
            lz10.decompress(bg[4]), lz10.decompress(bg[member]), bg[130], ball
        )
        banks = [set() for _ in range(5)]
        for i, tile in enumerate(pixels):
            banks[_bank(i)].update(tile)
        banks[3].update(frame.values())
        palettes = []
        for i, colors in enumerate(banks):
            # The top and footer share dark lettering with a pale shadow.
            ink = [0x18A6, 0x7FFF] if i < 2 else []
            pad = 15 - len(colors) - len(ink)
            if pad < 0:
                raise ValueError("Factory artwork exceeds a 4bpp palette")
            pal = [0, *sorted(colors), *([0] * pad), *ink]
            palettes.append(pal)
            out.extend(struct.pack("<16H", *pal))
        for i, tile in enumerate(pixels):
            out.extend(_pack(tile, palettes[_bank(i)]))
        out.extend(_pack(cursor, palettes[3]))
    return bytes(out)
