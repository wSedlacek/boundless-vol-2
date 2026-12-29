"""Scrolling 128-pixel repeats for the late-game title scenes."""

import math
import struct
from pathlib import Path

import ndspy.lz10
from PIL import Image


def _ramp(stops, y):
    for (a, first), (b, last) in zip(stops, stops[1:]):
        if y <= b:
            return tuple(round(x + (z - x) * (y - a) / (b - a)) for x, z in zip(first, last))
    return stops[-1][1]


def _color(chapter, x, y):
    phase = math.tau * x / 128
    wave = math.sin(phase + y / 28) + 0.48 * math.sin(3 * phase - y / 17)
    if chapter == "gold":
        # Carry the horizon from the Ho-Oh scene up through the bezel.
        h = y + wave * 3 + 1.5 * math.sin(phase * 5 + y / 4)
        return _ramp(
            [
                (0, (22, 24, 65)),
                (90, (58, 70, 122)),
                (131, (121, 102, 143)),
                (158, (208, 111, 95)),
                (174, (255, 190, 121)),
                (192, (255, 236, 194)),
            ],
            max(0, h),
        )
    if chapter == "platinum":
        ridge = y + 16 * abs(math.sin(phase + y / 57)) + 7 * wave
        return _ramp(
            [
                (0, (13, 9, 20)),
                (98, (39, 14, 30)),
                (133, (92, 10, 31)),
                (148, (191, 29, 40)),
                (151, (255, 197, 62)),
                (154, (181, 72, 65)),
                (181, (70, 21, 47)),
            ],
            max(0, ridge),
        )
    glow = 0.5 + 0.5 * math.sin(phase * 2 + y / 43 + wave * 0.5)
    light = glow**4 * (1 - y / 220)
    return (round(10 + 41 * light), round(44 + 72 * light + y / 6), round(46 + 36 * light))


def chapter_banks(base):
    out = []
    for chapter in ("gold", "platinum", "celebi"):
        image = Image.new("RGB", (128, 192))
        image.putdata([_color(chapter, x, y) for y in range(192) for x in range(128)])
        indexed = image.quantize(224)
        bank = list(base[:15])
        tiles = bytearray(ndspy.lz10.decompress(bank[0]))
        screen = bytearray(ndspy.lz10.decompress(bank[3]))
        palette = bytearray(bank[2])
        colors = indexed.getpalette()
        for i in range(len(colors) // 3):
            r, g, b = colors[i * 3 : i * 3 + 3]
            struct.pack_into("<H", palette, 40 + 2 * (i + 1), r // 8 | (g // 8) << 5 | (b // 8) << 10)
        for y in range(192):
            for x in range(128):
                tile = 1 + y // 8 * 16 + x // 8
                tiles[48 + tile * 64 + y % 8 * 8 + x % 8] = indexed.getpixel((x, y)) + 1
        for i in range(32 * 24):
            struct.pack_into("<H", screen, 36 + i * 2, 1 + i // 32 * 16 + i % 16)
        bank[0], bank[2], bank[3] = ndspy.lz10.compress(tiles), bytes(palette), ndspy.lz10.compress(screen)
        if chapter != "gold":
            _lower_scene(bank, "clearing" if chapter == "celebi" else "distortion")
        out.extend(bank)
    return out


def _lower_scene(bank, name):
    art = Path(__file__).resolve().parents[2] / "compat/boundless-vol3/art"
    image = Image.open(art / f"{name}.png").convert("RGB")
    if image.size != (256, 192):
        raise ValueError(f"Invalid lower title image size for {name}")
    # Use independent 4bpp palettes for bands of similar luminance.
    source = ndspy.lz10.decompress(bank[9])
    screen = bytearray(ndspy.lz10.decompress(bank[10]))
    palette = bytearray(bank[8])
    tiles = bytearray(768 * 32)
    groups = [[] for _ in range(16)]
    for i in range(768):
        x, y = (i % 32) * 8, (i // 32) * 8
        block = image.crop((x, y, x + 8, y + 8))
        group = block.convert("L").resize((1, 1), Image.Resampling.BOX).getpixel((0, 0)) // 16
        groups[group].append((i, block))
    for group, blocks in enumerate(groups):
        if not blocks:
            continue
        strip = Image.new("RGB", (8, len(blocks) * 8))
        for j, (_, block) in enumerate(blocks):
            strip.paste(block, (0, j * 8))
        indexed = strip.quantize(13)
        colors = indexed.getpalette()
        for k in range(len(colors) // 3):
            r, g, b = colors[3 * k : 3 * k + 3]
            struct.pack_into("<H", palette, 40 + 32 * group + 2 * (k + 1), r // 8 | (g // 8) << 5 | (b // 8) << 10)
        struct.pack_into("<HH", palette, 40 + 32 * group + 28, 0x7FFF, 0)
        indices = indexed.tobytes()
        for j, (i, _) in enumerate(blocks):
            # Preserve the native developer credit over the new scenery.
            old = struct.unpack_from("<H", screen, 36 + i * 2)[0] & 1023
            for k in range(64):
                ink = (source[48 + old * 32 + k // 2] >> (4 * (k % 2))) & 15
                value = (15 if ink == 4 else 14) if ink else indices[64 * j + k] + 1
                tiles[32 * i + k // 2] |= value << (4 * (k % 2))
            struct.pack_into("<H", screen, 36 + i * 2, (group << 12) | (256 + i))
    chars = bytearray(source[:48]) + tiles + source[-16:]
    struct.pack_into("<I", chars, 8, len(chars))
    struct.pack_into("<IHH", chars, 20, len(tiles) + 32, 24, 32)
    struct.pack_into("<I", chars, 40, len(tiles))
    struct.pack_into("<HH", chars, len(chars) - 4, 32, 24)
    bank[8], bank[9], bank[10] = bytes(palette), ndspy.lz10.compress(chars), ndspy.lz10.compress(screen)
