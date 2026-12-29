"""Battle Arcade roulette icons in unwritten_arcade.c panel order."""

import struct

# The roulette uses only these DS object shapes and sizes.
_SHAPES = {
    (0, 0): (8, 8),
    (0, 2): (32, 32),
    (1, 1): (32, 8),
    (1, 2): (32, 16),
    (2, 1): (8, 32),
}


def _draw(image, chars, cells, colors, cell):
    count, _, offset = struct.unpack_from("<HHI", cells, 48 + cell * 16)
    # Lower OAM indices draw in front. The swap panel has two palette
    # banks, the cursor has four objects, and BP+2 covers a regular BP.
    for i in reversed(range(count)):
        y, x, attr = struct.unpack_from("<3H", cells, 48 + 74 * 16 + offset + i * 6)
        w, h = _SHAPES[y >> 14, x >> 14]
        left = 20 + ((x + 256) % 512 - 256)
        top = 20 + ((y + 128) % 256 - 128)
        if left < 0 or top < 0 or left + w > 40 or top + h > 40 or x & 0x3000:
            raise ValueError("Unexpected Battle Arcade sprite geometry")
        bank = struct.unpack_from("<16H", colors, 40 + 32 * (attr >> 12))
        start = 48 + 32 * (attr & 1023)
        for row in range(h):
            for col in range(w):
                tile = row // 8 * (w // 8) + col // 8
                byte = chars[start + tile * 32 + row % 8 * 4 + col % 8 // 2]
                pixel = (byte >> (4 * (col % 2))) & 15
                if pixel:
                    image[(top + row) * 40 + left + col] = bank[pixel]


def _pack(images):
    # All 13 panel colors and both cursor colors fit without approximation.
    opaque = sorted({c for img in images for c in img})
    if len(images) != 32 or len(opaque) > 15:
        raise ValueError("Unexpected Battle Arcade palette or panel count")
    indices = {color: n for n, color in enumerate(opaque, 1)}
    out = bytearray(struct.pack("<16H", 0, *opaque, *([0] * (15 - len(opaque)))))
    for image in images:
        for y in range(0, 40, 8):
            for x in range(0, 40, 8):
                for row in range(y, y + 8):
                    start = row * 40 + x
                    for i in range(start, start + 8, 2):
                        out.append(indices[image[i]] | (indices[image[i + 1]] << 4))
    return out


def tiles(game) -> bytes:
    """Three 4bpp states, each with one BGR555 palette and 32 tiled 40x40 images."""
    from ndspy import lz10
    from ndspy.narc import NARC

    files = NARC(
        game.getFileByName("resource/eng/frontier_graphic/frontier_obj.narc")
    ).files
    chars, anim, cells = (lz10.decompress(files[n]) for n in (18, 19, 20))
    colors = files[40]
    if (
        [raw[:4] for raw in (chars, anim, cells, colors)]
        != [b"RGCN", b"RNAN", b"RECN", b"RLCN"]
        or struct.unpack_from("<HHI", cells, 24) != (74, 1, 24)
        or struct.unpack_from("<HHI", anim, 24) != (36, 72, 24)
        or struct.unpack_from("<I", chars, 28)[0] != 3
    ):
        raise ValueError("Unexpected Battle Arcade sprite layout")

    # NANR labels identify the target of an effect. Keep the unused BP+2
    # panel at the end, after fog, outside the native game's active effects.
    effects = b"hp doku mahi yakedo nemuri koori kinomi dougu level".split()
    order = effects + [b"teki_" + name for name in effects]
    order += b"hare ame suna arare trickroom speedup speeddown random change bp through suka kiri bp2".split()
    labels = anim.index(b"LBAL") + 8
    names = anim[labels + 36 * 4 :].split(b"\0", 36)[:36]
    frames, contents = struct.unpack_from("<II", anim, 32)

    def find_cell(name, phase):
        seq = names.index(name)
        frame = struct.unpack_from("<I", anim, 48 + seq * 16 + 12)[0]
        index = struct.unpack_from("<I", anim, 24 + frames + frame + phase * 8)[0]
        return struct.unpack_from("<H", anim, 24 + contents + index)[0]

    out = bytearray()
    for phase, cursor in ((0, None), (1, 0), (1, 1)):
        images = []
        for name in order:
            image = [0] * (40 * 40)
            _draw(image, chars, cells, colors, find_cell(name, phase))
            if cursor is not None:
                _draw(image, chars, cells, colors, find_cell(b"cursor", cursor))
            images.append(image)
        out.extend(_pack(images))
    return bytes(out)
