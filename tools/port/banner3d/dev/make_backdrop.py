#!/usr/bin/env python3
"""Generate version-specific crystalline 3DS HOME Menu 3D banner backdrops.

Creates project-authored procedural faceted ice/flame crystal stage backdrops
inspired by the Pokemon Black 2 (electric-blue ice crystals & cyan floor glow)
and Pokemon White 2 (blazing crimson/gold flame crystals & molten floor glow)
in-game title screens.

Rendered at 4x (1024x512, 2:1 stage aspect), downscaled to 256x64 RGBA
(giving 2x horizontal sharpness for crystal facets within the 3DS HOME Menu's
430 KB CGFX size budget), and Floyd-Steinberg dithered to 4-bit RGBA4 levels
with a strictly transparent outer border for CLAMP_TO_EDGE.

Pillow is only needed to regenerate the PNGs; CIA builds use the committed
tools/port/banner3d/art/backdrop_black.png and backdrop_white.png with stdlib only.

Usage:
    python3 tools/port/banner3d/dev/make_backdrop.py
    python3 tools/port/banner3d/dev/make_backdrop.py --out-dir tools/port/banner3d/art
"""

from __future__ import annotations

import argparse
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT_DIR = ROOT / "art"


def lerp3(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
        int(a[2] + (b[2] - a[2]) * t),
    )


def dither_rgba4(img: Image.Image) -> Image.Image:
    """Floyd-Steinberg dither to 3DS RGBA4 levels (multiples of 17) on premultiplied RGB."""
    w, h = img.size
    getter = getattr(img, "get_flattened_data", img.getdata)
    px = list(getter())
    rgb = [
        [p[0] * p[3] / 255.0 for p in px],
        [p[1] * p[3] / 255.0 for p in px],
        [p[2] * p[3] / 255.0 for p in px],
    ]
    alpha = [round(p[3] / 17) * 17 for p in px]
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
                    ch[i + 1] += err * 7 / 16
                if y + 1 < h:
                    if x > 0:
                        ch[i + w - 1] += err * 3 / 16
                    ch[i + w] += err * 5 / 16
                    if x + 1 < w:
                        ch[i + w + 1] += err / 16
    out = []
    for i in range(w * h):
        al = alpha[i]
        if al == 0:
            out.append((0, 0, 0, 0))
        else:
            out.append(tuple(max(0, min(255, int(round(rgb[c][i] * 255 / al)))) for c in range(3)) + (al,))
    res = Image.new("RGBA", (w, h))
    res.putdata(out)
    return res


def make_faceted_backdrop(theme: str, out_w: int = 256, out_h: int = 64) -> Image.Image:
    """Render a faceted ice ('black') or flame ('white') crystal cavern backdrop."""
    W, H = 1024, 512
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()

    if theme == "black":
        void_top = (3, 7, 22)
        void_mid = (6, 20, 56)
        void_bot = (14, 78, 212)
        c_deep = (8, 34, 140)
        c_mid = (18, 102, 244)
        c_bright = (68, 192, 255)
        c_hot = (192, 248, 255)
        floor_hi = (204, 254, 255)
        floor_mid = (46, 194, 255)
        aura_col = (44, 152, 255)
        aura_strength = 0.56  # bright electric-blue rim glow behind Black Kyurem's dark wings
        seed = 20120623
    else:
        void_top = (16, 4, 8)
        void_mid = (46, 10, 18)
        void_bot = (182, 38, 22)
        c_deep = (108, 14, 26)
        c_mid = (212, 46, 24)
        c_bright = (255, 126, 42)
        c_hot = (255, 236, 152)
        floor_hi = (255, 242, 178)
        floor_mid = (255, 118, 38)
        aura_col = (255, 82, 32)
        aura_strength = 0.36  # keep upper crimson-obsidian core rich so White Kyurem pops
        seed = 20121007

    rng = random.Random(seed)

    # 1. Atmospheric gradient from dark cavern void to glowing crystal base
    for y in range(H):
        ty = y / (H - 1)
        if ty < 0.62:
            c = lerp3(void_top, void_mid, ty / 0.62)
        else:
            c = lerp3(void_mid, void_bot, (ty - 0.62) / 0.38)
        for x in range(W):
            px[x, y] = c + (255,)

    # 2. Faceted triangulated crystal formations (bottom stage wall + subtle top frieze)
    def draw_crystal_band(layer: Image.Image, profile_fn, *, top_down: bool, alpha_scale: float, cols: int, rows: int):
        draw = ImageDraw.Draw(layer)
        pts = []
        for r in range(rows + 1):
            row_pts = []
            frac_r = r / rows
            for c_i in range(cols + 1):
                base_x = c_i * (W / cols)
                jx = rng.uniform(-W / cols * 0.36, W / cols * 0.36) if 0 < c_i < cols else 0.0
                x = base_x + jx
                max_h = profile_fn(x / W)
                jy = rng.uniform(-0.07, 0.09) * max_h if 0 < r < rows else 0.0
                dist = max_h * (frac_r ** 0.92) + jy
                y = (-12 + dist) if top_down else (H + 12 - dist)
                row_pts.append((x, y, frac_r))
            pts.append(row_pts)

        for r in range(rows):
            for c_i in range(cols):
                p00 = pts[r][c_i]
                p10 = pts[r][c_i + 1]
                p01 = pts[r + 1][c_i]
                p11 = pts[r + 1][c_i + 1]
                tris = [(p00, p10, p11), (p00, p11, p01)] if (r + c_i) % 2 == 0 else [(p00, p10, p01), (p10, p11, p01)]
                for a, b, c in tris:
                    avg_r = (a[2] + b[2] + c[2]) / 3.0
                    facet_var = rng.uniform(-0.28, 0.34)
                    ang = math.atan2(b[1] - a[1], b[0] - a[0])
                    shimmer = 0.18 * math.sin(ang * 2.0 + 0.7)
                    lum = max(0.0, min(1.0, (1.0 - avg_r * 0.72) + facet_var + shimmer))
                    if lum < 0.35:
                        col = lerp3(c_deep, c_mid, lum / 0.35)
                    elif lum < 0.75:
                        col = lerp3(c_mid, c_bright, (lum - 0.35) / 0.40)
                    else:
                        col = lerp3(c_bright, c_hot, (lum - 0.75) / 0.25)
                    tip_fade = 1.0 - max(0.0, (avg_r - 0.58) / 0.42) ** 1.35
                    if r == rows - 1 and rng.random() < 0.35:
                        continue
                    al = int(255 * alpha_scale * tip_fade * rng.uniform(0.78, 1.0))
                    if al <= 4:
                        continue
                    draw.polygon([(a[0], a[1]), (b[0], b[1]), (c[0], c[1])], fill=col + (al,))

    def bottom_profile_back(tx: float) -> float:
        w1 = 0.50 + 0.24 * math.sin(tx * math.pi * 2.3 + 0.4)
        w2 = 0.16 * math.cos(tx * math.pi * 5.2 - 0.5)
        right_boost = 0.26 * math.exp(-((tx - 0.68) / 0.28) ** 2)
        flank_boost = 0.14 * ((tx - 0.5) * 2.0) ** 2
        return H * min(0.88, max(0.30, w1 + w2 + right_boost + flank_boost))

    def bottom_profile_front(tx: float) -> float:
        w1 = 0.34 + 0.16 * math.cos(tx * math.pi * 3.1 - 0.8)
        right_boost = 0.18 * math.exp(-((tx - 0.66) / 0.26) ** 2)
        return H * min(0.66, max(0.20, w1 + right_boost))

    def top_profile(tx: float) -> float:
        return H * (0.17 + 0.06 * math.sin(tx * math.pi * 6.0))

    back_crystals = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_crystal_band(back_crystals, bottom_profile_back, top_down=False, alpha_scale=0.86, cols=22, rows=6)
    front_crystals = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_crystal_band(front_crystals, bottom_profile_front, top_down=False, alpha_scale=0.95, cols=26, rows=5)
    top_crystals = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_crystal_band(top_crystals, top_profile, top_down=True, alpha_scale=0.82, cols=24, rows=3)

    img = Image.alpha_composite(img, back_crystals.filter(ImageFilter.GaussianBlur(radius=14)))
    img = Image.alpha_composite(img, back_crystals)
    img = Image.alpha_composite(img, front_crystals.filter(ImageFilter.GaussianBlur(radius=8)))
    img = Image.alpha_composite(img, front_crystals)
    img = Image.alpha_composite(img, top_crystals.filter(ImageFilter.GaussianBlur(radius=8)))
    img = Image.alpha_composite(img, top_crystals)

    # 3. Luminous horizon floor glow + radiant energy backlight behind Kyurem (right-center)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gpx = glow.load()
    for y in range(H):
        ty = y / (H - 1)
        floor_band = math.exp(-((ty - 0.875) / 0.085) ** 2)
        floor_core = math.exp(-((ty - 0.885) / 0.028) ** 2)
        for x in range(W):
            tx = x / (W - 1)
            horiz = max(0.0, 1.0 - ((tx - 0.5) / 0.49) ** 2) ** 0.6
            dx = (tx - 0.67) / 0.24
            dy = (ty - 0.46) / 0.34
            aura = math.exp(-(dx * dx + dy * dy)) * aura_strength
            fb = floor_band * horiz
            fc = floor_core * horiz
            a_val = min(1.0, fb * 0.88 + aura)
            if a_val < 0.004:
                continue
            c = lerp3(aura_col, floor_mid, min(1.0, fb / max(1e-5, fb + aura)))
            c = lerp3(c, floor_hi, min(1.0, fc * 1.25))
            gpx[x, y] = c + (int(255 * a_val),)
    img = Image.alpha_composite(img, glow)

    # 4. Soft widescreen vignette alpha mask (clean fade into any HOME Menu theme)
    px = img.load()
    for y in range(H):
        ny = (y - H * 0.5) / (H * 0.475)
        for x in range(W):
            nx = (x - W * 0.5) / (W * 0.485)
            d = (abs(nx) ** 3.2 + abs(ny) ** 2.6) ** (1.0 / 2.9)
            if d >= 1.0:
                px[x, y] = (0, 0, 0, 0)
            elif d > 0.68:
                u = (1.0 - d) / (1.0 - 0.68)
                mask = u * u * (3.0 - 2.0 * u)
                r, g, b, a = px[x, y]
                px[x, y] = (r, g, b, int(a * mask))

    small = img.resize((out_w, out_h), Image.LANCZOS)
    spx = small.load()
    for x in range(out_w):
        spx[x, 0] = (0, 0, 0, 0)
        spx[x, out_h - 1] = (0, 0, 0, 0)
    for y in range(out_h):
        spx[0, y] = (0, 0, 0, 0)
        spx[out_w - 1, y] = (0, 0, 0, 0)
    return dither_rgba4(small)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output directory")
    parser.add_argument("--width", type=int, default=256, help="Output width (power of two)")
    parser.add_argument("--height", type=int, default=64, help="Output height (power of two)")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for theme in ("black", "white"):
        out_path = args.out_dir / f"backdrop_{theme}.png"
        im = make_faceted_backdrop(theme, args.width, args.height)
        im.save(out_path)
        print(f"wrote {out_path} ({im.size[0]}x{im.size[1]})")


if __name__ == "__main__":
    main()
