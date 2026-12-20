"""Extract the official in-game title screen logo from ARCID_TITLE (a/0/2/6).

Reads the player's own ROM/pack title NARC (members 0=NCGR, 1=NSCR, 2=NCLR; see
src/ov162/title.c TitleBG_Init) at CIA/banner build time, crops the opaque logo,
fits it cleanly into a 256x128 RGBA texture with a subtle drop shadow and
transparent CLAMP_TO_EDGE border, and Floyd-Steinberg dithers it to 3DS RGBA4
levels.

Works automatically for Pokemon Black 2, Pokemon White 2, Pokemon Boundless
Black 2, and any other BW2 ROM hack that customizes a/0/2/6, with zero ROM
pixels stored in the repository.

Pure Python standard library only (no Pillow or numpy).
"""
from __future__ import annotations

import struct

import rom

TITLE_LOGO_ARCHIVE = "a/0/2/6"  # ARCID_TITLE (26): sub BG 3 logo = NCGR 0, NSCR 1, NCLR 2
LOGO_TEX_W = 256
LOGO_TEX_H = 128


def unlz_nds(data: bytes) -> bytes:
    """Decompress Nintendo DS LZ10 (0x10) or LZ11 (0x11) streams, or return raw bytes."""
    if not data:
        return data
    kind = data[0]
    if kind == 0x10 and len(data) >= 4:
        size = data[1] | (data[2] << 8) | (data[3] << 16)
        out = bytearray()
        pos = 4
        n = len(data)
        while len(out) < size and pos < n:
            flags = data[pos]
            pos += 1
            for bit in range(7, -1, -1):
                if len(out) >= size or pos >= n:
                    break
                if (flags >> bit) & 1:
                    if pos + 1 >= n:
                        break
                    b0, b1 = data[pos], data[pos + 1]
                    pos += 2
                    length = (b0 >> 4) + 3
                    disp = (((b0 & 0xF) << 8) | b1) + 1
                    for _ in range(length):
                        out.append(out[-disp])
                else:
                    out.append(data[pos])
                    pos += 1
        return bytes(out)
    if kind == 0x11 and len(data) >= 4:
        size = data[1] | (data[2] << 8) | (data[3] << 16)
        pos = 4
        if size == 0 and len(data) >= 8:
            size = struct.unpack_from("<I", data, 4)[0]
            pos = 8
        out = bytearray()
        n = len(data)
        while len(out) < size and pos < n:
            flags = data[pos]
            pos += 1
            for bit in range(7, -1, -1):
                if len(out) >= size or pos >= n:
                    break
                if (flags >> bit) & 1:
                    b0 = data[pos]
                    pos += 1
                    ind = b0 >> 4
                    if ind == 0:
                        b1, b2 = data[pos], data[pos + 1]
                        pos += 2
                        length = (((b0 & 0xF) << 4) | (b1 >> 4)) + 0x11
                        disp = (((b1 & 0xF) << 8) | b2) + 1
                    elif ind == 1:
                        b1, b2, b3 = data[pos], data[pos + 1], data[pos + 2]
                        pos += 3
                        length = (((b0 & 0xF) << 12) | (b1 << 4) | (b2 >> 4)) + 0x111
                        disp = (((b2 & 0xF) << 8) | b3) + 1
                    else:
                        b1 = data[pos]
                        pos += 1
                        length = ind + 1
                        disp = (((b0 & 0xF) << 8) | b1) + 1
                    for _ in range(length):
                        out.append(out[-disp])
                else:
                    out.append(data[pos])
                    pos += 1
        return bytes(out)
    return data


def _parse_nclr(raw: bytes) -> list[tuple[int, int, int]]:
    raw = unlz_nds(raw)
    if raw[:4] not in (b"RLCN", b"NCLR"):
        raise ValueError(f"expected NCLR palette, got {raw[:4]!r}")
    pos = struct.unpack_from("<H", raw, 0x0C)[0]
    while pos + 8 <= len(raw):
        magic, size = struct.unpack_from("<4sI", raw, pos)
        if magic in (b"TTLP", b"PLTT"):
            pal_len = struct.unpack_from("<I", raw, pos + 16)[0]
            data_off = struct.unpack_from("<I", raw, pos + 20)[0]
            start = pos + 8 + data_off
            pal_bytes = raw[start:start + pal_len]
            cols = []
            for i in range(0, len(pal_bytes) - 1, 2):
                c = struct.unpack_from("<H", pal_bytes, i)[0]
                r = ((c & 31) * 255 + 15) // 31
                g = (((c >> 5) & 31) * 255 + 15) // 31
                b = (((c >> 10) & 31) * 255 + 15) // 31
                cols.append((r, g, b))
            return cols
        if size == 0:
            break
        pos += size
    raise ValueError("NCLR missing TTLP section")


def _parse_ncgr(raw: bytes) -> tuple[int, bytes]:
    raw = unlz_nds(raw)
    if raw[:4] not in (b"RGCN", b"NCGR"):
        raise ValueError(f"expected NCGR tiles, got {raw[:4]!r}")
    pos = struct.unpack_from("<H", raw, 0x0C)[0]
    while pos + 8 <= len(raw):
        magic, size = struct.unpack_from("<4sI", raw, pos)
        if magic in (b"RAHC", b"CHAR"):
            fmt = struct.unpack_from("<I", raw, pos + 12)[0]
            char_size = struct.unpack_from("<I", raw, pos + 24)[0]
            data_off = struct.unpack_from("<I", raw, pos + 28)[0]
            start = pos + 8 + data_off
            bpp = 8 if fmt == 4 else 4
            return bpp, raw[start:start + char_size]
        if size == 0:
            break
        pos += size
    raise ValueError("NCGR missing RAHC section")


def _parse_nscr(raw: bytes) -> tuple[int, int, tuple[int, ...]]:
    raw = unlz_nds(raw)
    if raw[:4] not in (b"RCSN", b"NSCR"):
        raise ValueError(f"expected NSCR screen map, got {raw[:4]!r}")
    pos = struct.unpack_from("<H", raw, 0x0C)[0]
    while pos + 8 <= len(raw):
        magic, size = struct.unpack_from("<4sI", raw, pos)
        if magic in (b"NRCS", b"SCRN"):
            w, h = struct.unpack_from("<HH", raw, pos + 8)
            data_len = struct.unpack_from("<I", raw, pos + 16)[0]
            entries = struct.unpack_from(f"<{data_len // 2}H", raw, pos + 20)
            return w, h, entries
        if size == 0:
            break
        pos += size
    raise ValueError("NSCR missing NRCS section")


def decode_title_logo_rgba(title_narc: bytes) -> tuple[int, int, bytearray]:
    """Decode ARCID_TITLE (a/0/2/6) sub BG 3 logo into tight-cropped (w, h, rgba)."""
    ncgr_raw = rom.narc_member(title_narc, 0)
    nscr_raw = rom.narc_member(title_narc, 1)
    nclr_raw = rom.narc_member(title_narc, 2)

    palette = _parse_nclr(nclr_raw)
    bpp, tiles = _parse_ncgr(ncgr_raw)
    sw, sh, entries = _parse_nscr(nscr_raw)

    tile_sz = 64 if bpp == 8 else 32
    rgba = bytearray(sw * sh * 4)
    cols_x, cols_y = sw // 8, sh // 8
    min_x, min_y, max_x, max_y = sw, sh, -1, -1

    for ty in range(cols_y):
        for tx in range(cols_x):
            idx = ty * cols_x + tx
            if idx >= len(entries):
                continue
            ent = entries[idx]
            tile_id = ent & 0x3FF
            hflip = (ent >> 10) & 1
            vflip = (ent >> 11) & 1
            pal_id = (ent >> 12) & 0xF
            base = tile_id * tile_sz
            if base + tile_sz > len(tiles):
                continue
            for py in range(8):
                sy = 7 - py if vflip else py
                oy = ty * 8 + py
                for px in range(8):
                    sx = 7 - px if hflip else px
                    if bpp == 8:
                        ci = tiles[base + sy * 8 + sx]
                        if ci == 0 or ci >= len(palette):
                            continue
                        r, g, b = palette[ci]
                    else:
                        byte = tiles[base + sy * 4 + (sx >> 1)]
                        ci = (byte >> 4) if (sx & 1) else (byte & 0xF)
                        if ci == 0:
                            continue
                        fi = pal_id * 16 + ci
                        if fi >= len(palette):
                            continue
                        r, g, b = palette[fi]
                    ox = tx * 8 + px
                    o = (oy * sw + ox) * 4
                    rgba[o] = r
                    rgba[o + 1] = g
                    rgba[o + 2] = b
                    rgba[o + 3] = 255
                    if ox < min_x:
                        min_x = ox
                    if ox > max_x:
                        max_x = ox
                    if oy < min_y:
                        min_y = oy
                    if oy > max_y:
                        max_y = oy

    if max_x < min_x or max_y < min_y:
        raise ValueError("decoded title logo has no opaque pixels")

    cw = max_x - min_x + 1
    ch = max_y - min_y + 1
    cropped = bytearray(cw * ch * 4)
    for y in range(ch):
        src_o = ((min_y + y) * sw + min_x) * 4
        dst_o = y * cw * 4
        cropped[dst_o:dst_o + cw * 4] = rgba[src_o:src_o + cw * 4]
    return cw, ch, cropped


def _scale_area_rgba(sw: int, sh: int, src: bytearray, dw: int, dh: int) -> bytearray:
    """High-quality alpha-weighted area resampling (pure Python stdlib)."""
    if sw == dw and sh == dh:
        return bytearray(src)
    out = bytearray(dw * dh * 4)
    for oy in range(dh):
        y0 = oy * sh / dh
        y1 = (oy + 1) * sh / dh
        sy0 = int(y0)
        sy1 = min(sh, int(-(-y1 // 1)))
        for ox in range(dw):
            x0 = ox * sw / dw
            x1 = (ox + 1) * sw / dw
            sx0 = int(x0)
            sx1 = min(sw, int(-(-x1 // 1)))
            ar = ag = ab = aa = total = 0.0
            for sy in range(sy0, sy1):
                fy = min(y1, sy + 1.0) - max(y0, float(sy))
                if fy <= 0.0:
                    continue
                row_o = sy * sw * 4
                for sx in range(sx0, sx1):
                    fx = min(x1, sx + 1.0) - max(x0, float(sx))
                    f = fy * fx
                    if f <= 0.0:
                        continue
                    o = row_o + sx * 4
                    a = src[o + 3]
                    if a:
                        wa = f * (a / 255.0)
                        ar += src[o] * wa
                        ag += src[o + 1] * wa
                        ab += src[o + 2] * wa
                        aa += wa
                    total += f
            if aa > 0.0 and total > 0.0:
                o = (oy * dw + ox) * 4
                out[o] = max(0, min(255, round(ar / aa)))
                out[o + 1] = max(0, min(255, round(ag / aa)))
                out[o + 2] = max(0, min(255, round(ab / aa)))
                out[o + 3] = max(0, min(255, round(255.0 * aa / total)))
    return out


def _dither_rgba4(w: int, h: int, rgba: bytearray) -> bytearray:
    """Floyd-Steinberg dither to 3DS RGBA4 levels (multiples of 17) on premultiplied RGB."""
    n = w * h
    rgb = [
        [rgba[i * 4] * rgba[i * 4 + 3] / 255.0 for i in range(n)],
        [rgba[i * 4 + 1] * rgba[i * 4 + 3] / 255.0 for i in range(n)],
        [rgba[i * 4 + 2] * rgba[i * 4 + 3] / 255.0 for i in range(n)],
    ]
    alpha = [round(rgba[i * 4 + 3] / 17) * 17 for i in range(n)]
    for ch in rgb:
        for y in range(h):
            row = y * w
            for x in range(w):
                i = row + x
                old = ch[i]
                new = max(0, min(255, round(old / 17) * 17))
                ch[i] = new
                err = old - new
                if x + 1 < w:
                    ch[i + 1] += err * 7.0 / 16.0
                if y + 1 < h:
                    if x > 0:
                        ch[i + w - 1] += err * 3.0 / 16.0
                    ch[i + w] += err * 5.0 / 16.0
                    if x + 1 < w:
                        ch[i + w + 1] += err / 16.0
    out = bytearray(n * 4)
    for i in range(n):
        al = alpha[i]
        if al == 0:
            continue
        o = i * 4
        out[o] = max(0, min(255, int(round(rgb[0][i] * 255.0 / al))))
        out[o + 1] = max(0, min(255, int(round(rgb[1][i] * 255.0 / al))))
        out[o + 2] = max(0, min(255, int(round(rgb[2][i] * 255.0 / al))))
        out[o + 3] = al
    return out


def build_banner_logo_rgba(
    title_narc: bytes,
    *,
    width: int = LOGO_TEX_W,
    height: int = LOGO_TEX_H,
) -> tuple[int, int, bytearray]:
    """Extract ARCID_TITLE logo and prepare a 256x128 RGBA4-dithered banner texture."""
    cw, ch, cropped = decode_title_logo_rgba(title_narc)

    # Fit inside a safe margin (>=5px top/bottom, >=6px left/right) for drop shadow + CLAMP_TO_EDGE
    max_w = width - 12
    max_h = height - 10
    scale = min(1.0, max_w / cw, max_h / ch)
    if scale < 0.999:
        nw = max(1, round(cw * scale))
        nh = max(1, round(ch * scale))
        fitted = _scale_area_rgba(cw, ch, cropped, nw, nh)
    else:
        nw, nh = cw, ch
        fitted = cropped

    ox = (width - nw) // 2
    oy = (height - nh) // 2 - 1

    # Soft dark drop shadow (separable 3x3 tent blur on offset alpha mask)
    shad_a = [0.0] * (width * height)
    sdx, sdy = 2, 3
    for y in range(nh):
        dy = oy + y + sdy
        if dy < 1 or dy >= height - 1:
            continue
        for x in range(nw):
            dx = ox + x + sdx
            if dx < 1 or dx >= width - 1:
                continue
            a = fitted[(y * nw + x) * 4 + 3]
            if a:
                shad_a[dy * width + dx] = a * (145.0 / 255.0)

    # Horizontal + vertical [1, 2, 1] / 4 blur pass
    tmp = [0.0] * (width * height)
    for y in range(1, height - 1):
        row = y * width
        for x in range(1, width - 1):
            tmp[row + x] = (shad_a[row + x - 1] + 2.0 * shad_a[row + x] + shad_a[row + x + 1]) * 0.25
    blurred = [0.0] * (width * height)
    for y in range(1, height - 1):
        row = y * width
        for x in range(1, width - 1):
            blurred[row + x] = (tmp[row - width + x] + 2.0 * tmp[row + x] + tmp[row + width + x]) * 0.25

    canvas = bytearray(width * height * 4)
    for i, sa in enumerate(blurred):
        a_int = max(0, min(255, int(round(sa))))
        if a_int:
            canvas[i * 4 + 3] = a_int

    # Alpha-composite fitted logo over the shadow
    for y in range(nh):
        cy = oy + y
        if cy < 1 or cy >= height - 1:
            continue
        for x in range(nw):
            cx = ox + x
            if cx < 1 or cx >= width - 1:
                continue
            so = (y * nw + x) * 4
            sa = fitted[so + 3]
            if sa == 0:
                continue
            do = (cy * width + cx) * 4
            if sa == 255:
                canvas[do:do + 4] = fitted[so:so + 4]
            else:
                da = canvas[do + 3]
                sf = sa / 255.0
                df = (da / 255.0) * (1.0 - sf)
                out_a = sf + df
                if out_a > 0.0:
                    canvas[do] = round((fitted[so] * sf + canvas[do] * df) / out_a)
                    canvas[do + 1] = round((fitted[so + 1] * sf + canvas[do + 1] * df) / out_a)
                    canvas[do + 2] = round((fitted[so + 2] * sf + canvas[do + 2] * df) / out_a)
                    canvas[do + 3] = round(out_a * 255.0)

    # Strictly enforce 1px transparent border for CLAMP_TO_EDGE
    for x in range(width):
        canvas[x * 4:x * 4 + 4] = b"\0\0\0\0"
        o = ((height - 1) * width + x) * 4
        canvas[o:o + 4] = b"\0\0\0\0"
    for y in range(height):
        o0 = (y * width) * 4
        o1 = (y * width + width - 1) * 4
        canvas[o0:o0 + 4] = b"\0\0\0\0"
        canvas[o1:o1 + 4] = b"\0\0\0\0"

    return width, height, _dither_rgba4(width, height, canvas)
