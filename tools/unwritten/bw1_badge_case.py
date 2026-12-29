"""Act I's Gym Badge case: BW1's badges and leaders, drawn the way Black 2's case draws its own.

Black 2's case (trainer card graphics a/0/3/9) has a background with eight leader portraits and eight badge
wells. Each portrait is a 1:1 crop of the leader's battle-intro close-up inside a banner frame, using its own
background palette (grey until the badge is earned, then colour). Each well is the badge sprite's silhouette
with a one-pixel bevel. BW1 has no such screen, so this rebuilds it from BW1's close-ups (a/1/8/0) and badge
sprites (a/0/4/0), keeping everything else of Black 2's art.

The Striaton portrait is the brother the player fought, which follows the BW1 starter, so the background
comes as one character file with a screen and palette pair per starter.
"""
from __future__ import annotations

import struct

from tools.unwritten.unwritten_layout import UNWRITTEN_BW1_BADGE_CASE_BASE

# Black 2's case files (a/0/3/9)
B2_PALETTE_COLOR = 0
B2_PALETTE_GREY = 1
B2_BG_CHARS = 28
B2_BG_SCREEN = 38
B2_BADGE_CHARS = 31
B2_BADGE_CELLS = 52
B2_BADGE_ANIMS = 54
# BW1's badge sprites (a/0/4/0) and battle-intro close-ups (a/1/8/0, chars k with palette 22 + k)
BW1_BADGE_CHARS = 27
BW1_BADGE_PALETTE = 2
BW1_BADGE_CELLS = 45
BW1_BADGE_ANIMS = 47
BW1_CLOSEUP_PALETTE_BASE = 22
BW1_CLOSEUP_COUNT = 22

# Appended files, after Black 2's own
CASE_BASE = UNWRITTEN_BW1_BADGE_CASE_BASE
CASE_CHARS = CASE_BASE
CASE_SCREEN = CASE_BASE + 1      # + starter (0 Snivy -> Chili, 1 Tepig -> Cress, 2 Oshawott -> Cilan)
CASE_COLOR = CASE_BASE + 4       # + starter
CASE_GREY = CASE_BASE + 7        # + starter
CASE_BADGE_CHARS = CASE_BASE + 10
CASE_BADGE_PALETTE = CASE_BASE + 11
CASE_BADGE_CELLS = CASE_BASE + 12
CASE_BADGE_ANIMS = CASE_BASE + 13
CASE_FILE_COUNT = 14

# Close-up index and left edge of the 32-pixel crop, per badge slot; slot 0 per starter.
STRIATON_CLOSEUPS = ((4, 38), (5, 80), (6, 45))  # Chili, Cress, Cilan
LEADER_CLOSEUPS = (None, (7, 46), (8, 37), (9, 54), (10, 44), (11, 48), (12, 82), (14, 38))

PORTRAIT_TOP = 8      # screen row of the portraits' first pixel
PORTRAIT_W, PORTRAIT_H = 32, 80
CLOSEUP_ROW = 7       # portrait row of the close-up's first row
WELL_CENTER_Y = 128   # badge actors sit at (16 + 32 * i, 128)
WELL_CLEAR = (2, 93, 32, 159)  # x0, y0, x1, y1 inside each well with nothing but the plain fill
WELL_FILL, WELL_SHADOW, WELL_LIGHT, WELL_RIM, WELL_SHAPE = 0xC, 0xE, 0xB, 0xD, 0xF

BANNER_BG, BANNER_DARK = (48, 48, 48), (16, 16, 16)


def _section(d: bytes, magic: bytes) -> int:
    i = d.find(magic)
    if i < 0:
        raise ValueError(f"missing {magic!r} section")
    return i


def _palette(d: bytes) -> list[int]:
    i = _section(d, b"TTLP")
    size = struct.unpack_from("<I", d, i + 16)[0]
    off = i + 8 + struct.unpack_from("<I", d, i + 20)[0]
    return list(struct.unpack_from(f"<{size // 2}H", d, off))


def _with_palette(template: bytes, colors: list[int]) -> bytes:
    i = _section(template, b"TTLP")
    off = i + 8 + struct.unpack_from("<I", template, i + 20)[0]
    out = bytearray(template)
    struct.pack_into(f"<{len(colors)}H", out, off, *colors)
    return bytes(out)


def _tiles(d: bytes) -> list[list[int]]:
    i = _section(d, b"RAHC")
    if struct.unpack_from("<I", d, i + 12)[0] != 3:
        raise ValueError("expected 4bpp characters")
    size = struct.unpack_from("<I", d, i + 24)[0]
    off = i + 8 + struct.unpack_from("<I", d, i + 28)[0]
    raw = d[off:off + size]
    return [[v for b in raw[t:t + 32] for v in (b & 15, b >> 4)] for t in range(0, len(raw), 32)]


def _screen(d: bytes) -> tuple[int, int, list[int]]:
    i = _section(d, b"NRCS")
    w, h = struct.unpack_from("<HH", d, i + 8)
    size = struct.unpack_from("<I", d, i + 16)[0]
    return w, h, list(struct.unpack_from(f"<{size // 2}H", d, i + 20))


def _decompress_lz10(data: bytes) -> bytes:
    if data[0] != 0x10:
        raise ValueError("expected LZ10 data")
    size = int.from_bytes(data[1:4], "little")
    out = bytearray()
    pos = 4
    while len(out) < size:
        flags = data[pos]
        pos += 1
        for bit in range(8):
            if len(out) >= size:
                break
            if flags & (0x80 >> bit):
                b1, b2 = data[pos], data[pos + 1]
                pos += 2
                length = (b1 >> 4) + 3
                disp = ((b1 & 15) << 8 | b2) + 1
                for _ in range(length):
                    out.append(out[-disp])
            else:
                out.append(data[pos])
                pos += 1
    return bytes(out)


def _rgb(c: int) -> tuple[int, int, int]:
    return ((c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8)


def _bgr555(rgb: tuple[int, int, int]) -> int:
    return (rgb[0] >> 3) | (rgb[1] >> 3) << 5 | (rgb[2] >> 3) << 10


def _grey(rgb: tuple[int, int, int]) -> tuple[int, int, int]:
    # Black 2's unearned portraits: luminance squeezed into the 16..80 greys of its own grey palettes
    lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
    g = max(16, min(80, int(round(lum * 80 / 248 / 8)) * 8))
    return (g, g, g)


def _cell_masks(chars: bytes, cells_file: bytes, anims_file: bytes) -> list[set[tuple[int, int]]]:
    """Opaque pixels of badge sequences 0..7, relative to the actor position."""
    shapes = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64), (1, 0): (16, 8),
              (1, 1): (32, 8), (1, 2): (32, 16), (1, 3): (64, 32), (2, 0): (8, 16), (2, 1): (8, 32),
              (2, 2): (16, 32), (2, 3): (32, 64)}
    tiles = _tiles(chars)
    i = _section(cells_file, b"KBEC")
    count, ext = struct.unpack_from("<HH", cells_file, i + 8)
    base = i + 8 + struct.unpack_from("<I", cells_file, i + 12)[0]
    entry = 16 if ext == 1 else 8
    oam_base = base + count * entry
    a = _section(anims_file, b"KNBA")
    seq_off, frame_off, data_off = struct.unpack_from("<III", anims_file, a + 12)
    masks = []
    for badge in range(8):
        frame = struct.unpack_from("<I", anims_file, a + 8 + seq_off + badge * 16 + 12)[0]
        ptr = struct.unpack_from("<I", anims_file, a + 8 + frame_off + frame)[0]
        cell = struct.unpack_from("<H", anims_file, a + 8 + data_off + ptr)[0]
        n, _, oam_off = struct.unpack_from("<HHI", cells_file, base + cell * entry)
        mask = set()
        for k in range(n):
            a0, a1, a2 = struct.unpack_from("<HHH", cells_file, oam_base + oam_off + k * 6)
            y = (a0 & 0xFF) - (256 if a0 & 0x80 else 0)
            x = (a1 & 0x1FF) - (512 if a1 & 0x100 else 0)
            w, h = shapes[(a0 >> 14, a1 >> 14)]
            for ty in range(h // 8):
                for tx in range(w // 8):
                    tile = tiles[(a2 & 0x3FF) + ty * (w // 8) + tx]
                    for p, v in enumerate(tile):
                        if v:
                            px, py = tx * 8 + p % 8, ty * 8 + p // 8
                            if a1 & 0x1000:
                                px = w - 1 - px
                            if a1 & 0x2000:
                                py = h - 1 - py
                            mask.add((x + px, y + py))
        masks.append(mask)
    return masks


def _decode_bg(chars: bytes, screen: bytes) -> list[list[tuple[int, int]]]:
    tiles = _tiles(chars)
    w, h, entries = _screen(screen)
    img = [[(0, 0)] * w for _ in range(h)]
    for k, e in enumerate(entries):
        tx, ty = k % (w // 8) * 8, k // (w // 8) * 8
        tile = tiles[e & 0x3FF]
        for p in range(64):
            x, y = p % 8, p // 8
            sx = 7 - x if e & 0x400 else x
            sy = 7 - y if e & 0x800 else y
            img[ty + y][tx + x] = (e >> 12, tile[sy * 8 + sx])
    return img


def _encode_bg(img: list[list[tuple[int, int]]], chars_template: bytes, screen_template: bytes,
               tile_ids: dict[bytes, int], tile_data: list[bytes]) -> bytes:
    """Adds img's tiles to the shared character list and returns its screen file."""
    h, w = len(img), len(img[0])
    entries = []
    for ty in range(0, h, 8):
        for tx in range(0, w, 8):
            pal = img[ty][tx][0]
            px = [img[ty + p // 8][tx + p % 8] for p in range(64)]
            if any(q[0] != pal for q in px):
                raise ValueError(f"tile at {tx},{ty} mixes palettes")
            raw = bytes(px[p][1] | px[p + 1][1] << 4 for p in range(0, 64, 2))
            if raw not in tile_ids:
                tile_ids[raw] = len(tile_data)
                tile_data.append(raw)
            entries.append(tile_ids[raw] | pal << 12)
    if len(tile_data) > 1024:
        raise ValueError(f"badge case needs {len(tile_data)} tiles; a 4bpp screen addresses 1024")
    i = _section(screen_template, b"NRCS")
    out = bytearray(screen_template)
    struct.pack_into(f"<{len(entries)}H", out, i + 20, *entries)
    return bytes(out)


def _chars_file(template: bytes, tile_data: list[bytes]) -> bytes:
    i = _section(template, b"RAHC")
    off = struct.unpack_from("<I", template, i + 28)[0]
    tile_data = tile_data + [bytes(32)] * (-len(tile_data) % 32)
    data = b"".join(tile_data)
    head = bytearray(template[:i + 8 + off])
    struct.pack_into("<H", head, 14, 1)  # just the character section
    struct.pack_into("<HH", head, i + 8, len(tile_data) // 32, 32)
    struct.pack_into("<I", head, i + 24, len(data))
    struct.pack_into("<I", head, i + 4, 8 + off + len(data))
    struct.pack_into("<I", head, 8, len(head) + len(data))
    return bytes(head) + data


def _portrait_inside(img: list[list[tuple[int, int]]], grey: list[int]) -> list[list[bool]]:
    """Inside the banner frame: the pixels Black 2's eight portraits don't all share."""
    return [[len({grey[img[PORTRAIT_TOP + y][s * 32 + x][0] * 16 + img[PORTRAIT_TOP + y][s * 32 + x][1]]
                  for s in range(8)}) > 1 for x in range(PORTRAIT_W)] for y in range(PORTRAIT_H)]


def _closeup(files: list[bytes], k: int, left: int) -> tuple[list[list[int]], list[int]]:
    tiles = _tiles(_decompress_lz10(bytes(files[k])))
    colors = _palette(bytes(files[BW1_CLOSEUP_PALETTE_BASE + k]))
    if len(tiles) < 128:
        raise ValueError(f"BW1 close-up {k} is not 128x64")
    rows = []
    for y in range(64):
        rows.append([tiles[(y // 8) * 16 + (left + x) // 8][(y % 8) * 8 + (left + x) % 8] for x in range(PORTRAIT_W)])
    return rows, colors


def _portrait(files: list[bytes], spec: tuple[int, int], inside: list[list[bool]],
              template: list[list[int]]) -> tuple[list[list[int]], list[int], list[int]]:
    """A slot's 32x80 pixels (palette indices) and its colour and grey palettes."""
    rows, colors = _closeup(files, *spec)
    used: dict[int, int] = {}
    for y in range(PORTRAIT_H):
        for x in range(PORTRAIT_W):
            if inside[y][x]:
                v = rows[min(63, max(0, y - CLOSEUP_ROW))][x]
                if v:
                    used[v] = used.get(v, 0) + 1
    keep = sorted(used, key=lambda v: -used[v])[:14]

    def nearest(v: int) -> int:
        r, g, b = _rgb(colors[v])
        return min(keep, key=lambda q: sum((p - o) ** 2 for p, o in zip(_rgb(colors[q]), (r, g, b))))

    remap = {v: 2 + keep.index(v) for v in keep}
    pixels = []
    for y in range(PORTRAIT_H):
        row = []
        for x in range(PORTRAIT_W):
            if not inside[y][x]:
                row.append(template[y][x])
                continue
            v = rows[min(63, max(0, y - CLOSEUP_ROW))][x]
            row.append(remap[v] if v in remap else remap[nearest(v)] if v else 0)
        pixels.append(row)
    color = [_bgr555(BANNER_BG), _bgr555(BANNER_DARK)] + [colors[v] for v in keep]
    grey = [_bgr555(BANNER_BG), _bgr555(BANNER_DARK)] + [_bgr555(_grey(_rgb(colors[v]))) for v in keep]
    pad = 16 - len(color)
    return pixels, color + [color[0]] * pad, grey + [grey[0]] * pad


def build_badge_case(b2_card: list[bytes], bw1_card: list[bytes], bw1_closeups: list[bytes]) -> list[bytes]:
    """The files appended to a/0/3/9 for Act I's case, in CASE_* order."""
    if len(b2_card) != CASE_BASE:
        raise ValueError(f"a/0/3/9 has {len(b2_card)} files; Act I's case expects to start at {CASE_BASE}")
    if len(bw1_closeups) != 2 * BW1_CLOSEUP_COUNT:
        raise ValueError(f"BW1 a/1/8/0 has {len(bw1_closeups)} files; expected {2 * BW1_CLOSEUP_COUNT}")
    b2 = [bytes(f) for f in b2_card]
    img = _decode_bg(b2[B2_BG_CHARS], b2[B2_BG_SCREEN])
    grey_b2, color_b2 = _palette(b2[B2_PALETTE_GREY]), _palette(b2[B2_PALETTE_COLOR])
    inside = _portrait_inside(img, grey_b2)

    # The frame template: slot 0's frame pixels as banner grey (0) or its darkest edge (1)
    s0 = [[img[PORTRAIT_TOP + y][x] for x in range(PORTRAIT_W)] for y in range(PORTRAIT_H)]
    template = [[0 if grey_b2[p * 16 + c] == grey_b2[0] else 1 for (p, c) in row] for row in s0]

    # Wells: clear Black 2's silhouettes, then draw BW1's
    masks = _cell_masks(bytes(bw1_card[BW1_BADGE_CHARS]), bytes(bw1_card[BW1_BADGE_CELLS]),
                        bytes(bw1_card[BW1_BADGE_ANIMS]))
    for slot, mask in enumerate(masks):
        x0, y0, x1, y1 = WELL_CLEAR
        pal = img[y0][slot * 32 + x0][0]
        for y in range(y0, y1):
            for x in range(x0, x1):
                img[y][slot * 32 + x] = (pal, WELL_FILL)
        shape = {(16 + x, WELL_CENTER_Y + y) for x, y in mask}
        ring = {(x + dx, y + dy) for x, y in shape for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - shape
        light = {q for x, y in shape | ring for q in ((x + 1, y), (x, y + 1), (x + 1, y + 1))} - shape - ring
        for x, y in shape:
            edge = any(n not in shape for n in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))
            img[y][slot * 32 + x] = (pal, WELL_RIM if edge else WELL_SHAPE)
        for pts, v in ((ring, WELL_SHADOW), (light, WELL_LIGHT)):
            for x, y in pts:
                if x0 <= x < x1 and y0 <= y < y1:
                    img[y][slot * 32 + x] = (pal, v)

    tile_ids: dict[bytes, int] = {}
    tile_data: list[bytes] = []
    screens, colors, greys = [], [], []
    for striaton in STRIATON_CLOSEUPS:
        color, grey = list(color_b2), list(grey_b2)
        for slot, spec in enumerate((striaton,) + LEADER_CLOSEUPS[1:]):
            pixels, c16, g16 = _portrait(bw1_closeups, spec, inside, template)
            for y in range(PORTRAIT_H):
                for x in range(PORTRAIT_W):
                    img[PORTRAIT_TOP + y][slot * 32 + x] = (slot, pixels[y][x])
            color[slot * 16:slot * 16 + 16] = c16
            grey[slot * 16:slot * 16 + 16] = g16
        screens.append(_encode_bg(img, b2[B2_BG_CHARS], b2[B2_BG_SCREEN], tile_ids, tile_data))
        colors.append(_with_palette(b2[B2_PALETTE_COLOR], color))
        greys.append(_with_palette(b2[B2_PALETTE_GREY], grey))

    files = [_chars_file(b2[B2_BG_CHARS], tile_data), *screens, *colors, *greys]
    files += [bytes(bw1_card[i]) for i in (BW1_BADGE_CHARS, BW1_BADGE_PALETTE, BW1_BADGE_CELLS, BW1_BADGE_ANIMS)]
    if len(files) != CASE_FILE_COUNT:
        raise AssertionError(len(files))
    return files
