"""Pack Reforged's Hall rank board and selection rim for the Gen 5 field layer."""

import struct

from ndspy import lz10
from ndspy.narc import NARC


def _tiles(pixels, width, height):
    out = bytearray()
    for y in range(0, height, 8):
        for x in range(0, width, 8):
            for row in range(y, y + 8):
                start = row * width + x
                for i in range(start, start + 8, 2):
                    out.append(pixels[i] | pixels[i + 1] << 4)
    return out


def _cursor(files):
    chars, cells = (lz10.decompress(files[n]) for n in (12, 14))
    palette = files[38]
    if (
        chars[:4] != b"RGCN"
        or cells[:4] != b"RECN"
        or palette[:4] != b"RLCN"
        or struct.unpack_from("<HHII", cells, 24) != (4, 1, 24, 0)
        or struct.unpack_from("<HHI", cells, 48) != (7, 2058, 0)
    ):
        raise ValueError("Unexpected Battle Hall cursor")
    sizes = {
        (0, 0): (8, 8),
        (0, 1): (16, 16),
        (0, 2): (32, 32),
        (1, 0): (16, 8),
        (1, 1): (32, 8),
        (2, 1): (8, 32),
    }
    rim = bytearray(64 * 40)
    for i in reversed(range(7)):
        y, x, attr = struct.unpack_from("<HHH", cells, 48 + 4 * 16 + i * 6)
        w, h = sizes[y >> 14, x >> 14]
        left = 32 + (x + 256) % 512 - 256
        top = 16 + (y + 128) % 256 - 128
        if (
            left < 0
            or top < 0
            or left + w > 64
            or top + h > 40
            or x & 0x3000
            or attr >> 12
        ):
            raise ValueError("Unexpected Battle Hall cursor shape")
        for v in range(h):
            for u in range(w):
                tile = (attr & 1023) + v // 8 * (w // 8) + u // 8
                pair = chars[48 + 32 * tile + 4 * (v % 8) + u % 8 // 2]
                pixel = (pair >> (4 * (u % 2))) & 15
                if pixel == 9:
                    rim[64 * (top + v) + left + u] = 13
                elif pixel:
                    raise ValueError("Unexpected Battle Hall cursor palette")
    if rim.count(13) != 374:
        raise ValueError("Incomplete Battle Hall cursor")
    return struct.unpack_from("<H", palette, 40 + 9 * 2)[0], _tiles(rim, 64, 40)


def artwork(game):
    def files(name):
        return NARC(
            game.getFileByName(f"resource/eng/frontier_graphic/frontier_{name}.narc")
        ).files

    color, rim = _cursor(files("obj"))
    bg = files("bg")
    chars, screen = (lz10.decompress(bg[n]) for n in (23, 24))
    palette = bg[134]
    if (
        chars[:4] != b"RGCN"
        or screen[:4] != b"RCSN"
        or palette[:4] != b"RLCN"
        or struct.unpack_from("<HHI", chars, 24) != (32, 32, 3)
        or struct.unpack_from("<HH", screen, 24) != (256, 192)
        or len(screen) != 36 + 768 * 2
    ):
        raise ValueError("Unexpected Battle Hall board")

    # Slots 12, 13 and 15 also surround the native type icons when a rank
    # row starts halfway down a tile. Slots 6..11 hold the type stripes.
    src = struct.unpack_from("<48H", palette, 40)
    stripes = src[1 * 16 + 2 : 1 * 16 + 11] + src[2 * 16 + 2 : 2 * 16 + 10]
    banks = []
    for i in range(3):
        bank = [
            0,
            src[1],
            src[2],
            src[11],
            src[12],
            src[9],
            *stripes[6 * i : 6 * i + 6],
        ]
        bank.extend([0] * (12 - len(bank)))
        bank.extend([src[13], color, src[15], src[14]])
        banks.append(bank)
    pixels = bytearray(256 * 192)
    for tile, (entry,) in enumerate(struct.iter_unpack("<H", screen[36:])):
        for v in range(8):
            for u in range(8):
                x, y = tile % 32 * 8 + u, tile // 32 * 8 + v
                a, b = (7 - u if entry & 1024 else u), (7 - v if entry & 2048 else v)
                pair = chars[48 + 32 * (entry & 1023) + 4 * b + a // 2]
                value = src[(entry >> 12) * 16 + ((pair >> (4 * (a % 2))) & 15)]
                # The unused eighteenth slot is the Gen 5 Back button.
                if 197 <= x <= 213 and 152 <= y < 156:
                    value = src[13]
                slot = min(16, 4 * (y // 36) + x // 64)
                index = banks[slot // 6].index(value)
                if not index:
                    raise ValueError("Transparent Battle Hall board pixel")
                pixels[y * 256 + x] = index
    return (
        b"".join(struct.pack("<16H", *bank) for bank in banks)
        + _tiles(pixels, 256, 192)
        + rim
    )
