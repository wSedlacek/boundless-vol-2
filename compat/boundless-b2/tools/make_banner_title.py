#!/usr/bin/env python3
"""Generate the 3DS HOME Menu 3D banner title for Pokemon Boundless Black 2.

Renders a stacked 3D-extruded metallic emblem ("BOUNDLESS" over "BLACK" beside
a full-height electric-blue "2") at 4x supersampling, downscales to 256x64
(drawn at 1 texel per screen pixel in tools/port/banner3d/scene.py), and applies
Floyd-Steinberg dithering to the 3DS PICA200's 4-bit RGBA4 levels.

Uses the repo's vendored SIL OFL BlackOpsOne-Regular.ttf font and Pillow only
(Pillow is only needed to regenerate the PNG; CIA builds use the committed
compat/boundless-b2/art/title.png with Python stdlib only).

Usage:
    python3 compat/boundless-b2/tools/make_banner_title.py
    python3 compat/boundless-b2/tools/make_banner_title.py --preview preview.png
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_FONT = ROOT / "tools" / "port" / "banner3d" / "dev" / "fonts" / "BlackOpsOne-Regular.ttf"
DEFAULT_OUT = ROOT / "compat" / "boundless-b2" / "art" / "title.png"

S = 4
TW, TH = 256, 64
W, H = TW * S, TH * S

# Palettes tuned for RGBA4 clarity and Black Kyurem / Boundless Black 2 identity
CHROME_ICE = [
    (0.0, (255, 255, 255)),
    (0.38, (220, 242, 255)),
    (0.49, (118, 174, 224)),
    (0.54, (148, 204, 248)),
    (0.76, (230, 248, 255)),
    (1.0, (152, 202, 242)),
]
DARK_OBSIDIAN = [
    (0.0, (98, 108, 134)),
    (0.40, (42, 46, 62)),
    (0.48, (8, 10, 18)),
    (0.68, (20, 24, 38)),
    (1.0, (52, 58, 80)),
]
BLUE_VOLT = [
    (0.0, (235, 252, 255)),
    (0.32, (78, 202, 255)),
    (0.50, (14, 98, 232)),
    (0.76, (56, 182, 255)),
    (1.0, (145, 235, 255)),
]


def gradient_image(w: int, h: int, stops: list[tuple[float, tuple[int, int, int]]], diag: float = 0.0) -> Image.Image:
    g = Image.new("RGBA", (w, h))
    px = g.load()
    for y in range(h):
        ty = y / max(1, h - 1)
        for x in range(w):
            tx = x / max(1, w - 1)
            t = max(0.0, min(1.0, ty + diag * (tx - 0.5)))
            c = stops[-1][1]
            for k in range(len(stops) - 1):
                t0, c0 = stops[k]
                t1, c1 = stops[k + 1]
                if t <= t1:
                    u = (t - t0) / (t1 - t0) if t1 > t0 else 0.0
                    c = tuple(int(c0[i] + (c1[i] - c0[i]) * u) for i in range(3))
                    break
            px[x, y] = c + (255,)
    return g


def draw_3d_text(
    canvas: Image.Image,
    pos: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    stops: list[tuple[float, tuple[int, int, int]]],
    *,
    outer_edge: tuple[int, int, int],
    inner_rim: tuple[int, int, int],
    extrude_top: tuple[int, int, int],
    extrude_bot: tuple[int, int, int],
    stroke_outer: int,
    stroke_inner: int,
    extrude_steps: int,
    dx: float = 0.45,
    dy: float = 1.0,
    shadow_alpha: int = 155,
    diag: float = 0.14,
) -> Image.Image:
    x, y = pos
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    # Crisp drop shadow beneath the 3D extrusion
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.text(
        (x + int(extrude_steps * dx) + 5, y + int(extrude_steps * dy) + 5),
        text,
        font=font,
        fill=(0, 0, 0, shadow_alpha),
        stroke_width=stroke_outer + 3,
        stroke_fill=(0, 0, 0, shadow_alpha),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=3))
    layer = Image.alpha_composite(layer, shadow)
    draw = ImageDraw.Draw(layer)

    # Stepped 3D extrusion block shaded from top to bottom
    for step in range(extrude_steps, 0, -1):
        frac = step / extrude_steps
        ec = tuple(int(extrude_top[i] * (1.0 - frac) + extrude_bot[i] * frac) for i in range(3)) + (255,)
        ox = x + int(round(step * dx))
        oy = y + int(round(step * dy))
        draw.text((ox, oy), text, font=font, fill=ec, stroke_width=stroke_outer, stroke_fill=ec)

    # Outer outline
    draw.text(
        (x, y),
        text,
        font=font,
        fill=outer_edge + (255,),
        stroke_width=stroke_outer,
        stroke_fill=outer_edge + (255,),
    )

    # Inner bevel rim
    if stroke_inner > 0:
        inner = Image.new("L", (W, H), 0)
        ImageDraw.Draw(inner).text((x, y), text, font=font, fill=255, stroke_width=stroke_inner, stroke_fill=255)
        rim = Image.new("RGBA", (W, H), inner_rim + (255,))
        layer.paste(rim, (0, 0), inner)

    # Metallic face gradient clipped to glyph mask
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).text((x, y), text, font=font, fill=255)
    mb = probe.textbbox((0, 0), text, font=font)
    mw, mh = max(1, mb[2] - mb[0]), max(1, mb[3] - mb[1])
    grad = gradient_image(mw, mh, stops, diag=diag)
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gl.paste(grad, (x + mb[0], y + mb[1]))
    layer.paste(gl, (0, 0), mask)

    return Image.alpha_composite(canvas, layer)


def dither_rgba4(small: Image.Image) -> Image.Image:
    """Floyd-Steinberg dither to 3DS RGBA4 levels (multiples of 17) on premultiplied RGB."""
    getter = getattr(small, "get_flattened_data", small.getdata)
    px = list(getter())
    rgb = [
        [p[0] * p[3] / 255.0 for p in px],
        [p[1] * p[3] / 255.0 for p in px],
        [p[2] * p[3] / 255.0 for p in px],
    ]
    alpha = [round(p[3] / 17) * 17 for p in px]
    for ch in rgb:
        for y in range(TH):
            for xx in range(TW):
                i = y * TW + xx
                old = ch[i]
                new = max(0, min(255, round(old / 17) * 17))
                ch[i] = new
                err = old - new
                if xx + 1 < TW:
                    ch[i + 1] += err * 7 / 16
                if y + 1 < TH:
                    if xx > 0:
                        ch[i + TW - 1] += err * 3 / 16
                    ch[i + TW] += err * 5 / 16
                    if xx + 1 < TW:
                        ch[i + TW + 1] += err / 16
    outpx = []
    for i in range(TW * TH):
        al = alpha[i]
        if al == 0:
            outpx.append((0, 0, 0, 0))
            continue
        outpx.append(tuple(max(0, min(255, int(round(rgb[c][i] * 255 / al)))) for c in range(3)) + (al,))
    res = Image.new("RGBA", (TW, TH))
    res.putdata(outpx)
    return res


def render_title(font_path: Path) -> Image.Image:
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    f_top = ImageFont.truetype(str(font_path), 114)
    f_bot = ImageFont.truetype(str(font_path), 162)
    f_two = ImageFont.truetype(str(font_path), 248)

    b_top = probe.textbbox((0, 0), "BOUNDLESS", font=f_top, stroke_width=8)
    b_bot = probe.textbbox((0, 0), "BLACK", font=f_bot, stroke_width=10)
    b_two = probe.textbbox((0, 0), "2", font=f_two, stroke_width=11)

    w_top = b_top[2] - b_top[0]
    w_bot = b_bot[2] - b_bot[0]
    w_left = max(w_top, w_bot)
    w_two = b_two[2] - b_two[0]
    gap = 12
    total_w = w_left + gap + w_two

    x_left = (W - total_w) // 2
    x_top = x_left + (w_left - w_top) // 2 - b_top[0]
    x_bot = x_left + (w_left - w_bot) // 2 - b_bot[0]
    x_two = x_left + w_left + gap - b_two[0]

    # Positioned inside y=8..244 (keeps >=2px transparent border at 256x64 for CLAMP_TO_EDGE)
    y_top = 14 - b_top[1]
    y_bot = 100 - b_bot[1]
    h_two = b_two[3] - b_two[1]
    y_two = (H - h_two) // 2 - b_two[1] - 6

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    img = draw_3d_text(
        img,
        (x_top, y_top),
        "BOUNDLESS",
        f_top,
        CHROME_ICE,
        outer_edge=(12, 22, 52),
        inner_rim=(42, 74, 132),
        extrude_top=(32, 72, 148),
        extrude_bot=(10, 22, 58),
        stroke_outer=8,
        stroke_inner=3,
        extrude_steps=9,
        dx=0.45,
        dy=1.0,
        diag=0.14,
    )
    img = draw_3d_text(
        img,
        (x_bot, y_bot),
        "BLACK",
        f_bot,
        DARK_OBSIDIAN,
        outer_edge=(255, 255, 255),
        inner_rim=(225, 238, 255),
        extrude_top=(76, 156, 235),
        extrude_bot=(20, 52, 118),
        stroke_outer=10,
        stroke_inner=4,
        extrude_steps=11,
        dx=0.45,
        dy=1.0,
        diag=0.14,
    )
    img = draw_3d_text(
        img,
        (x_two, y_two),
        "2",
        f_two,
        BLUE_VOLT,
        outer_edge=(12, 22, 50),
        inner_rim=(210, 246, 255),
        extrude_top=(28, 108, 220),
        extrude_bot=(8, 28, 82),
        stroke_outer=11,
        stroke_inner=4,
        extrude_steps=13,
        dx=0.5,
        dy=1.0,
        diag=0.14,
    )

    return img.resize((TW, TH), Image.LANCZOS)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--font", type=Path, default=DEFAULT_FONT, help="TTF font path")
    parser.add_argument("-o", "--output", type=Path, default=DEFAULT_OUT, help="Output 256x64 RGBA PNG")
    parser.add_argument("--preview", type=Path, help="Optional 3x preview PNG on neutral backdrop")
    args = parser.parse_args()

    small = render_title(args.font)
    result = dither_rgba4(small)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.save(args.output)
    print(f"wrote {args.output} ({result.size[0]}x{result.size[1]}, bbox={result.getbbox()})")

    if args.preview:
        bg = Image.new("RGBA", (TW, TH), (64, 70, 88, 255))
        comp = Image.alpha_composite(bg, result).resize((TW * 3, TH * 3), Image.NEAREST)
        args.preview.parent.mkdir(parents=True, exist_ok=True)
        comp.save(args.preview)
        print(f"wrote preview {args.preview}")


if __name__ == "__main__":
    main()
