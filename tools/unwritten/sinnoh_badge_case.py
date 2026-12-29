"""Build Sinnoh's full-fidelity Gym Badge Case (a/0/3/9[126..131]) from Platinum Reforged."""

from __future__ import annotations

import struct

from ndspy.lz10 import decompress as _lz10
from tools.unwritten.bw1_badge_case import (
    B2_BADGE_CHARS,
    B2_BG_CHARS,
    B2_BG_SCREEN,
    B2_PALETTE_COLOR,
    B2_PALETTE_GREY,
    BANNER_BG,
    BANNER_DARK,
    CLOSEUP_ROW,
    PORTRAIT_H,
    PORTRAIT_TOP,
    PORTRAIT_W,
    WELL_CENTER_Y,
    WELL_CLEAR,
    WELL_FILL,
    WELL_LIGHT,
    WELL_RIM,
    WELL_SHADOW,
    WELL_SHAPE,
    _bgr555,
    _chars_file,
    _decode_bg,
    _encode_bg,
    _grey,
    _palette,
    _portrait_inside,
    _rgb,
    _section,
    _with_palette,
)
from tools.unwritten.unwritten_layout import UNWRITTEN_SINNOH_BADGE_CASE_BASE

# Platinum gym progression order into Platinum's DP-ordered trainer_case[33] / tc[16..23]:
# 0=Coal (Roark), 1=Forest (Gardenia), 2=Relic (Fantina), 3=Cobble (Maylene),
# 4=Fen (Wake), 5=Mine (Byron), 6=Icicle (Candice), 7=Beacon (Volkner)
PLATINUM_BADGE_ORDER = (0, 1, 4, 2, 3, 5, 6, 7)

# Black 2 RECN [52] cell[0..7] palette bank assignment for each of the 8 badge slots
B2_CELL_PAL_BANKS = (1, 6, 2, 3, 4, 5, 7, 0)
B2_BADGE_PALETTE = 4

# Left x-offset (in OAM-centered coordinates, [-48..+47]) of the 32px 1:1 face crop
# for each Platinum Gym Leader VS battle-intro closeup in badges/vs_closeups.bin:
# Roark, Gardenia, Fantina, Maylene, Crasher Wake, Byron, Candice, Volkner
VS_CROP_LEFT = (6, 8, 2, 11, -16, -24, -26, 8)

_OAM_SHAPES = {
    (0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64),
    (1, 0): (16, 8), (1, 1): (32, 8), (1, 2): (32, 16), (1, 3): (64, 32),
    (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64),
}


def _dec(blob: bytes) -> bytes:
    return _lz10(blob) if blob and blob[0] == 0x10 else blob


def _decode_vs_closeups(archive) -> list[dict[tuple[int, int], int]]:
    """Decode all 8 Platinum Gym Leader VS battle-intro closeups from badges/vs_closeups.bin."""
    vs_raw = archive.read("badges/vs_closeups.bin")
    pos = 0
    out: list[dict[tuple[int, int], int]] = []
    for _ in range(8):
        tri: list[bytes] = []
        for _ in range(3):
            (ln,) = struct.unpack_from("<I", vs_raw, pos)
            pos += 4
            tri.append(_dec(vs_raw[pos : pos + ln]))
            pos += ln
        pl, ch, ce = tri
        cnt, attr, _ = struct.unpack_from("<HHI", ce, 24)
        stride = 16 if attr & 1 else 8
        map_mode = struct.unpack_from("<I", ce, 32)[0]
        step = 1 << map_mode if map_mode < 4 else 1
        oc, _, oo = struct.unpack_from("<HHI", ce, 48)
        raw = ch[48:]
        pix: dict[tuple[int, int], int] = {}
        for j in reversed(range(oc)):
            y, x, a = struct.unpack_from("<3H", ce, 48 + cnt * stride + oo + j * 6)
            w, h = _OAM_SHAPES.get((y >> 14, x >> 14), (8, 8))
            lx = (x + 256) % 512 - 256
            ty = (y + 128) % 256 - 128
            tbase = (a & 1023) * step
            pbank = struct.unpack_from("<16H", pl, 40 + 32 * (a >> 12))
            for r in range(h):
                for c in range(w):
                    ti = tbase + (r // 8) * (w // 8) + (c // 8)
                    idx = ti * 32 + (r % 8) * 4 + (c % 8) // 2
                    if idx < len(raw):
                        v = (raw[idx] >> (4 * (c & 1))) & 15
                        if v:
                            px = lx + (w - 1 - c if x & 4096 else c)
                            py = ty + (h - 1 - r if x & 8192 else r)
                            pix[(px, py)] = pbank[v]
        out.append(pix)
    return out


def _leader_portrait(
    vs_pix: dict[tuple[int, int], int],
    crop_left: int,
    inside: list[list[bool]],
    template: list[list[int]],
) -> tuple[list[list[int]], list[int], list[int]]:
    """1:1 crop of Platinum's 96x64 Gym Leader VS battle-intro closeup into Black 2's 32x80 banner."""
    # Place the 64px-tall closeup starting at CLOSEUP_ROW (row 7), matching Black 2's & BW1's Badge Cases.
    # OAM y coordinates span [-32..+31], so py = -32 maps to banner y = CLOSEUP_ROW.
    used: dict[int, int] = {}
    for y in range(PORTRAIT_H):
        py = y - CLOSEUP_ROW - 32
        for x in range(PORTRAIT_W):
            if inside[y][x]:
                col = vs_pix.get((crop_left + x, py))
                if col is not None:
                    used[col] = used.get(col, 0) + 1
    keep = sorted(used, key=lambda c: -used[c])[:14]

    def nearest(col: int) -> int:
        r, g, b = _rgb(col)
        return min(
            keep,
            key=lambda q: sum((p - o) ** 2 for p, o in zip(_rgb(q), (r, g, b))),
        )

    remap = {c: 2 + i for i, c in enumerate(keep)}
    pixels = []
    for y in range(PORTRAIT_H):
        py = y - CLOSEUP_ROW - 32
        row = []
        for x in range(PORTRAIT_W):
            if not inside[y][x]:
                row.append(template[y][x])
                continue
            col = vs_pix.get((crop_left + x, py))
            if col is None:
                row.append(0)
            else:
                row.append(remap[col] if col in remap else remap[nearest(col)])
        pixels.append(row)
    color = [_bgr555(BANNER_BG), _bgr555(BANNER_DARK)] + list(keep)
    grey = [_bgr555(BANNER_BG), _bgr555(BANNER_DARK)] + [
        _bgr555(_grey(_rgb(c))) for c in keep
    ]
    pad = 16 - len(color)
    return pixels, color + [color[0]] * pad, grey + [grey[0]] * pad


def _extract_platinum_badges(
    archive,
) -> tuple[list[list[list[int]]], list[list[int]], list[set[tuple[int, int]]]]:
    """Extract all 8 gleaming Platinum Sinnoh Badges scaled cleanly into 32x64 Black 2 cells."""
    packed = archive.read("badges/trainer_case.bin")
    chunks: list[bytes] = []
    pos = 0
    for _ in range(9):
        (length,) = struct.unpack_from("<I", packed, pos)
        pos += 4
        chunks.append(_dec(packed[pos : pos + length]))
        pos += length
    tc33 = chunks[0]
    pals_raw = chunks[1:]
    if tc33[:4] != b"RGCN":
        raise ValueError("Unexpected Platinum trainer_case[33] badge sprite header")
    raw = tc33[48:]

    badge_grids: list[list[list[int]]] = []
    badge_pals: list[list[int]] = []
    badge_masks: list[set[tuple[int, int]]] = []

    for pt_idx in PLATINUM_BADGE_ORDER:
        # Polish level 1 (bank 1) is the crisp gleaming un-tarnished Platinum badge palette
        pal = list(struct.unpack_from("<16H", pals_raw[pt_idx], 40 + 32))
        t0 = pt_idx * 64
        src = [[0] * 64 for _ in range(64)]
        xs, ys = [], []
        for ty in range(8):
            for tx in range(8):
                tile = raw[(t0 + ty * 8 + tx) * 32 : (t0 + ty * 8 + tx + 1) * 32]
                for py in range(8):
                    for px in range(0, 8, 2):
                        byte = tile[py * 4 + px // 2]
                        for dx, v in ((0, byte & 15), (1, byte >> 4)):
                            if v:
                                x = tx * 8 + px + dx
                                y = ty * 8 + py
                                src[y][x] = v
                                xs.append(x)
                                ys.append(y)
        x0, x1 = min(xs), max(xs)
        y0, y1 = min(ys), max(ys)
        bw, bh = x1 - x0 + 1, y1 - y0 + 1
        # Fit cleanly into 28x28 centered inside the 32x64 cell at y=18..46 (matches BW2 well center)
        target = 28
        scale = max(bw, bh)
        dw = max(1, (bw * target + scale // 2) // scale)
        dh = max(1, (bh * target + scale // 2) // scale)
        ox = (32 - dw) // 2
        oy = 32 - dh // 2  # actor sits at (-16, -32) -> center y=32 aligns with WELL_CENTER_Y

        cell = [[0] * 32 for _ in range(64)]
        mask: set[tuple[int, int]] = set()
        for y in range(dh):
            sy = y0 + (y * bh) // dh
            for x in range(dw):
                sx = x0 + (x * bw) // dw
                v = src[sy][sx]
                if v:
                    cx, cy = ox + x, oy + y
                    cell[cy][cx] = v
                    mask.add((cx - 16, cy - 32))
        badge_grids.append(cell)
        badge_pals.append(pal)
        badge_masks.append(mask)

    return badge_grids, badge_pals, badge_masks


def build_sinnoh_badge_case(
    b2_card: list[bytes], tr_files: list[bytes], archive
) -> list[bytes]:
    """Return the 6 Sinnoh Badge Case files appended to a/0/3/9 at UNWRITTEN_SINNOH_BADGE_CASE_BASE."""
    if len(b2_card) != UNWRITTEN_SINNOH_BADGE_CASE_BASE:
        raise ValueError(
            f"a/0/3/9 has {len(b2_card)} files; Sinnoh badge case expects {UNWRITTEN_SINNOH_BADGE_CASE_BASE}"
        )
    b2 = [bytes(f) for f in b2_card]
    img = _decode_bg(b2[B2_BG_CHARS], b2[B2_BG_SCREEN])
    grey_b2 = _palette(b2[B2_PALETTE_GREY])
    color_b2 = _palette(b2[B2_PALETTE_COLOR])
    inside = _portrait_inside(img, grey_b2)

    s0 = [[img[PORTRAIT_TOP + y][x] for x in range(PORTRAIT_W)] for y in range(PORTRAIT_H)]
    template = [[0 if grey_b2[p * 16 + c] == grey_b2[0] else 1 for (p, c) in row] for row in s0]

    badge_grids, badge_pals, masks = _extract_platinum_badges(archive)

    # 1. Carve recessed Sinnoh Badge wells into the background (clearing all interior
    #    Unova well pixels while preserving the outer frame and center case divider)
    for slot, mask in enumerate(masks):
        x0, y0, x1, y1 = WELL_CLEAR
        clear_x0 = 2 if slot in (0, 4) else 0
        clear_x1 = 30 if slot in (3, 7) else 32
        pal = img[y0][slot * 32 + x0][0]
        for y in range(y0, y1):
            for x in range(clear_x0, clear_x1):
                img[y][slot * 32 + x] = (pal, WELL_FILL)
        shape = {(16 + x, WELL_CENTER_Y + y) for x, y in mask}
        ring = {
            (x + dx, y + dy)
            for x, y in shape
            for dx in (-1, 0, 1)
            for dy in (-1, 0, 1)
        } - shape
        light = {
            q
            for x, y in shape | ring
            for q in ((x + 1, y), (x, y + 1), (x + 1, y + 1))
        } - shape - ring
        for x, y in shape:
            if y0 <= y < y1 and x0 <= x < x1:
                img[y][slot * 32 + x] = (pal, WELL_SHAPE)
        for x, y in ring:
            if y0 <= y < y1 and x0 <= x < x1:
                img[y][slot * 32 + x] = (pal, WELL_SHADOW)
        for x, y in light:
            if y0 <= y < y1 and x0 <= x < x1:
                img[y][slot * 32 + x] = (pal, WELL_LIGHT)
        for x, y in shape:
            if (x - 1, y) not in shape and (x, y - 1) not in shape:
                if y0 <= y < y1 and x0 <= x < x1:
                    img[y][slot * 32 + x] = (pal, WELL_RIM)

    # 2. Paint all 8 Sinnoh Gym Leader VS battle-intro closeups & build color + grey palettes
    vs_closeups = _decode_vs_closeups(archive)
    color_all = list(color_b2)
    grey_all = list(grey_b2)
    for slot, (vs_pix, crop_left) in enumerate(zip(vs_closeups, VS_CROP_LEFT)):
        px, cp, gp = _leader_portrait(vs_pix, crop_left, inside, template)
        pal_bank = img[PORTRAIT_TOP][slot * 32][0]
        color_all[pal_bank * 16 : pal_bank * 16 + 16] = cp
        grey_all[pal_bank * 16 : pal_bank * 16 + 16] = gp
        for y in range(PORTRAIT_H):
            for x in range(PORTRAIT_W):
                img[PORTRAIT_TOP + y][slot * 32 + x] = (pal_bank, px[y][x])

    tile_ids: dict[bytes, int] = {}
    tile_data: list[bytes] = []
    bg_screen = _encode_bg(img, b2[B2_BG_CHARS], b2[B2_BG_SCREEN], tile_ids, tile_data)
    bg_chars = _chars_file(b2[B2_BG_CHARS], tile_data)
    bg_color = _with_palette(b2[B2_PALETTE_COLOR], color_all)
    bg_grey = _with_palette(b2[B2_PALETTE_GREY], grey_all)

    # 3. Build OBJ NCGR (32x64 badge sprites at tiles 0,32,...,224 + keep Black 2 sparkles 256..276)
    obj_chars = bytearray(b2[B2_BADGE_CHARS])
    i_rahc = _section(obj_chars, b"RAHC")
    char_off = i_rahc + 8 + struct.unpack_from("<I", obj_chars, i_rahc + 28)[0]
    for slot, grid in enumerate(badge_grids):
        t_base = slot * 32  # 4x8 tiles = 32 tiles per 32x64 badge cell
        for ty in range(8):
            for tx in range(4):
                dst = char_off + (t_base + ty * 4 + tx) * 32
                for y in range(8):
                    row = grid[ty * 8 + y]
                    for x in range(0, 8, 2):
                        obj_chars[dst + y * 4 + (x >> 1)] = (
                            (row[tx * 8 + x] & 15) | ((row[tx * 8 + x + 1] & 15) << 4)
                        )

    # 4. Build OBJ NCLR (map the 8 gleaming Platinum palettes into Black 2 RECN[52] banks 1,6,2,3,4,5,7,0)
    obj_pal_colors = list(_palette(b2[B2_BADGE_PALETTE]))
    for slot, pal in enumerate(badge_pals):
        bank = B2_CELL_PAL_BANKS[slot]
        obj_pal_colors[bank * 16 : bank * 16 + 16] = pal
    obj_pal = _with_palette(b2[B2_BADGE_PALETTE], obj_pal_colors)

    return [bg_chars, bg_screen, bg_color, bg_grey, bytes(obj_chars), obj_pal]
