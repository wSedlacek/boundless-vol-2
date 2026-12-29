#!/usr/bin/env python3
"""Shared Gen 5 (BW2 Unova / Johto) style 256x168 Town Map synthesizer for Kanto and Sinnoh.

Used by BOTH:
  - The Web Strategy Guide (`tools/guide/build_kanto_sinnoh_town_maps.py`)
  - The 3DS in-game Town Map / Fly screen / Pokédex Area Map
    (`tools/unwritten/kanto_region.py` and `tools/unwritten/sinnoh_town_map.py`)

All Kanto and Sinnoh coordinates are aligned 1:1 with the in-game Town Map tables:
  - Kanto: `tools/unwritten/kanto_region.py` (`POINTS` and `BORDER`)
  - Sinnoh: Platinum's `cell(x, z) = (25 + 7*x, 7*z - 34)` and `town/towns.bin`
"""
from __future__ import annotations

import math
import struct
from collections import deque
from pathlib import Path

import ndspy.narc
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[2]
EXTRAS_DIR = REPO / "web" / "public" / "extras"

W, H = 256, 168

ROUTE_GOLD = (255, 189, 49, 255)
ROUTE_SHADOW = (41, 41, 41, 255)

# Exact 8-color Gen 5 city/town marker swatch (ordered to match extracted BW2 rings).
GEN5_TOWN_SWATCH: tuple[tuple[int, int, int], ...] = (
    (33, 132, 165),   # 0: teal town center
    (148, 148, 90),   # 1: inner teal/gold corner highlight
    (255, 189, 49),   # 2: bright gold outer ring
    (214, 165, 57),   # 3: mid gold ring
    (173, 140, 66),   # 4: dark gold ring
    (148, 115, 41),   # 5: gold bevel shadow
    (57, 82, 57),     # 6: outer dark border
    (41, 41, 41),     # 7: charcoal drop shadow
)

# Matching Gen 5 undiscovered town swatch (grey fill + muted silver ring for unvisited Fly towns).
GEN5_UNVISITED_SWATCH: tuple[tuple[int, int, int], ...] = (
    (90, 90, 90),     # 0: Gen 5 unvisited grey center (matches Johto/Act I)
    (118, 118, 112),  # 1: inner grey corner
    (196, 196, 188),  # 2: muted silver ring
    (164, 164, 156),  # 3: mid muted ring
    (132, 132, 126),  # 4: dark muted ring
    (106, 106, 100),  # 5: muted bevel shadow
    (57, 66, 66),     # 6: outer border
    (41, 41, 41),     # 7: charcoal drop shadow
)

# Fixed overlay palette entries (roads + green landmark square) kept exact during quantization.
GEN5_OVERLAY_FIXED_COLORS: tuple[tuple[int, int, int], ...] = (
    (255, 189, 49),
    (41, 41, 41),
    (0, 132, 66),
    (74, 165, 49),
    (148, 198, 33),
)


def _hash_noise(x: int, y: int) -> float:
    n = (x * 374761393 + y * 668265263) ^ (x * y * 1274126177)
    n = (n ^ (n >> 13)) * 1274126177
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def rgb_to_bgr555(r: int, g: int, b: int) -> int:
    return ((r >> 3) & 31) | (((g >> 3) & 31) << 5) | (((b >> 3) & 31) << 10)


# ── Gen 5 Sprite & Texture Extraction from Unova + Johto Town Maps ───────────


def extract_gen5_markers(extras: Path = EXTRAS_DIR) -> dict[str, tuple[Image.Image, tuple[int, int]]]:
    """Extract the exact pixel-perfect Gen 5 city ring, small ring, and green landmark square
    directly from unova_town_map_overlay.png."""
    ov = Image.open(extras / "unova_town_map_overlay.png").convert("RGBA")
    px = ov.load()

    def crop_clean(
        cx: int,
        cy: int,
        rx: int,
        ry_top: int,
        ry_bot: int,
        circle_r: float | None = None,
    ) -> tuple[Image.Image, tuple[int, int]]:
        w = rx * 2 + 1
        h = ry_top + ry_bot + 1
        out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        opx = out.load()
        for dy in range(-ry_top, ry_bot + 1):
            for dx in range(-rx, rx + 1):
                if circle_r is not None and (dx * dx + (dy - 0.5) * (dy - 0.5)) > circle_r * circle_r:
                    continue
                sx, sy = cx + dx, cy + dy
                if 0 <= sx < W and 0 <= sy < H:
                    opx[dx + rx, dy + ry_top] = px[sx, sy]
        return out, (rx, ry_top)

    city_img, city_anchor = crop_clean(14, 153, 6, 6, 7, circle_r=7.0)
    small_img, small_anchor = crop_clean(98, 156, 4, 4, 5, circle_r=5.2)
    sq_img, sq_anchor = crop_clean(7, 30, 3, 3, 4)
    return {
        "city": (city_img, city_anchor),
        "small": (small_img, small_anchor),
        "square": (sq_img, sq_anchor),
    }


def extract_gen5_stamps(extras: Path = EXTRAS_DIR) -> dict[str, Image.Image]:
    """Extract Gen 5 forest texture, mountain ranges, crater, desert, ochre marsh, and cityscape
    directly from unova_town_map.png and johto_town_map.png."""
    unova = Image.open(extras / "unova_town_map.png").convert("RGBA")
    johto = Image.open(extras / "johto_town_map.png").convert("RGBA")

    def matte_green(img: Image.Image, *, keep_dark_urban: bool = False) -> Image.Image:
        out = img.copy()
        w, h = out.size
        px = out.load()
        cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
        for y in range(h):
            for x in range(w):
                r, g, b, _ = px[x, y]
                nx = (x - cx) / max(1.0, w * 0.5)
                ny = (y - cy) / max(1.0, h * 0.5)
                edge_r = math.hypot(nx, ny)
                if edge_r > 1.0:
                    px[x, y] = (0, 0, 0, 0)
                    continue
                is_forest = (g > r + 14 and g > b + 12) and not (keep_dark_urban and r < 52 and g < 62 and b < 58)
                if is_forest:
                    px[x, y] = (0, 0, 0, 0)
                else:
                    alpha = 255 if edge_r < 0.78 else int(255 * max(0.0, (1.0 - edge_r) / 0.22))
                    px[x, y] = (r, g, b, alpha)
        return out

    pure_patches = [
        johto.crop((118, 56, 186, 104)),   # 68x48 pure Johto central forest
        johto.crop((136, 98, 192, 134)),   # 56x36 pure Johto south-east forest
        unova.crop((0, 0, 84, 34)),        # 84x34 pure Unova north-west forest
        unova.crop((0, 100, 44, 146)),     # 44x46 pure Unova south-west forest
        unova.crop((196, 102, 246, 142)),  # 50x40 pure Unova south-east forest
    ]
    forest = Image.new("RGBA", (W, H), (34, 82, 44, 255))
    base_tile = pure_patches[0]
    for ty in range(0, H, base_tile.height):
        for tx in range(0, W, base_tile.width):
            forest.paste(base_tile, (tx, ty))
    for step_i in range(210):
        src = pure_patches[step_i % len(pure_patches)]
        sw_p, sh_p = src.size
        tw, th = min(28, sw_p), min(24, sh_p)
        sx = int(_hash_noise(step_i * 7 + 3, 19) * max(1, sw_p - tw))
        sy = int(_hash_noise(step_i * 11 + 5, 37) * max(1, sh_p - th))
        tuft = src.crop((sx, sy, sx + tw, sy + th)).copy()
        if step_i % 3 == 1:
            tuft = tuft.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        tpx = tuft.load()
        tcx, tcy = (tw - 1) / 2.0, (th - 1) / 2.0
        for yy in range(th):
            for xx in range(tw):
                r, g, b, _ = tpx[xx, yy]
                rad = math.hypot((xx - tcx) / (tw * 0.52), (yy - tcy) / (th * 0.52))
                a = 0 if rad >= 1.0 else (255 if rad < 0.55 else int(255 * (1.0 - rad) / 0.45))
                tpx[xx, yy] = (r, g, b, a)
        dx = int(_hash_noise(step_i * 13 + 1, 71) * (W + tw)) - tw // 2
        dy = int(_hash_noise(step_i * 17 + 9, 97) * (H + th)) - th // 2
        forest.alpha_composite(tuft, (max(-tw, min(W, dx)), max(-th, min(H, dy))))

    s_raw = unova.crop((114, 98, 162, 124))  # 48x26
    sand = Image.new("RGB", (96, 52))
    sand.paste(s_raw, (0, 0))
    sand.paste(s_raw.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (48, 0))
    sand.paste(s_raw.transpose(Image.Transpose.FLIP_TOP_BOTTOM), (0, 26))
    sand.paste(
        s_raw.transpose(Image.Transpose.FLIP_LEFT_RIGHT).transpose(Image.Transpose.FLIP_TOP_BOTTOM),
        (48, 26),
    )

    return {
        "forest": forest.convert("RGB"),
        "sand": sand,
        "mtn_tall": matte_green(johto.crop((196, 62, 238, 99))),
        "mtn_ridge": matte_green(johto.crop((160, 24, 212, 54))),
        "mtn_twin": matte_green(johto.crop((24, 6, 76, 46))),
        "crater": matte_green(unova.crop((156, 0, 192, 30))),
        "ochre": matte_green(johto.crop((72, 8, 118, 46))),
        "city_dark": matte_green(johto.crop((82, 102, 114, 126)), keep_dark_urban=True),
        "city_metro": matte_green(unova.crop((112, 125, 160, 151)), keep_dark_urban=True),
    }


def _distance_to_mask(mask: list[list[bool]], target: bool) -> list[list[float]]:
    dist = [[999.0] * W for _ in range(H)]
    q: deque[tuple[int, int]] = deque()
    for y in range(H):
        for x in range(W):
            if mask[y][x] == target:
                dist[y][x] = 0.0
                q.append((x, y))
    while q:
        x, y = q.popleft()
        d0 = dist[y][x]
        for dx, dy, step in (
            (1, 0, 1.0),
            (-1, 0, 1.0),
            (0, 1, 1.0),
            (0, -1, 1.0),
            (1, 1, 1.414),
            (-1, 1, 1.414),
            (1, -1, 1.414),
            (-1, -1, 1.414),
        ):
            nx, ny = x + dx, y + dy
            if 0 <= nx < W and 0 <= ny < H:
                nd = d0 + step
                if nd < dist[ny][nx]:
                    dist[ny][nx] = nd
                    q.append((nx, ny))
    return dist


def _render_gen5_terrain(
    land_mask: list[list[bool]],
    lake_mask: list[list[bool]],
    stamps: dict[str, Image.Image],
    *,
    snow_fn=None,
    sand_fn=None,
    forest_offset: tuple[int, int] = (0, 0),
) -> Image.Image:
    solid_land = [[land_mask[y][x] and not lake_mask[y][x] for x in range(W)] for y in range(H)]
    d_to_land = _distance_to_mask(solid_land, True)
    d_to_water = _distance_to_mask(solid_land, False)

    forest = stamps["forest"]
    fpx = forest.load()
    fw, fh = forest.size
    sand = stamps["sand"]
    spx = sand.load()
    sw, sh = sand.size
    ox, oy = forest_offset

    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    px = img.load()

    for y in range(H):
        for x in range(W):
            n1 = _hash_noise(x // 2, y // 2)
            n2 = _hash_noise(x, y)
            if solid_land[y][x]:
                r, g, b = fpx[(x + ox) % fw, (y + oy) % fh]
                dw = d_to_water[y][x]
                if dw <= 2.4:
                    r = min(255, int(r * 1.12 + 6))
                    g = min(255, int(g * 1.12 + 8))
                    b = min(255, int(b * 1.05 + 3))
                south_water = (y + 1 < H and not solid_land[y + 1][x]) or (y + 2 < H and not solid_land[y + 2][x])
                side_water = (x + 1 < W and not solid_land[y][x + 1]) or (x - 1 >= 0 and not solid_land[y][x - 1])
                if south_water and dw <= 1.5:
                    px[x, y] = (72, 46, 22, 255) if y + 1 < H and not solid_land[y + 1][x] else (106, 70, 34, 255)
                    continue
                if side_water and dw <= 1.05 and n2 > 0.35:
                    px[x, y] = (54, 44, 26, 255)
                    continue

                if sand_fn is not None:
                    sb = sand_fn(x, y)
                    if sb > 0.0:
                        sr, sg, sb_c = spx[x % sw, y % sh]
                        r = int(r * (1.0 - sb) + sr * sb)
                        g = int(g * (1.0 - sb) + sg * sb)
                        b = int(b * (1.0 - sb) + sb_c * sb)

                if snow_fn is not None:
                    sn = snow_fn(x, y, n1)
                    if sn > 0.0:
                        lum = (r * 0.3 + g * 0.59 + b * 0.11) / 255.0
                        if lum > 0.33:
                            tr, tg, tb = (218, 232, 240)
                        elif lum > 0.23:
                            tr, tg, tb = (138, 174, 184)
                        else:
                            tr, tg, tb = (46, 80, 74)
                        r = int(r * (1.0 - sn) + tr * sn)
                        g = int(g * (1.0 - sn) + tg * sn)
                        b = int(b * (1.0 - sn) + tb * sn)

                px[x, y] = (r, g, b, 255)
            else:
                dl = d_to_land[y][x]
                wave = (
                    math.sin(x * 0.17 + y * 0.11) * 1.4
                    + math.cos(x * 0.09 - y * 0.21) * 1.1
                    + math.sin((x + y) * 0.33) * 0.5
                )
                d_eff = max(0.0, dl + wave + (n1 - 0.5) * 1.6)
                if lake_mask[y][x]:
                    t = min(1.0, d_eff / 7.0)
                    col = (
                        int(114 * (1 - t) + 52 * t),
                        int(204 * (1 - t) + 144 * t),
                        int(238 * (1 - t) + 212 * t),
                    )
                else:
                    stops = (
                        (0.0, (132, 214, 244)),
                        (3.2, (90, 188, 234)),
                        (7.5, (56, 154, 216)),
                        (14.0, (36, 118, 192)),
                        (24.0, (24, 88, 166)),
                        (42.0, (18, 72, 148)),
                    )
                    col = stops[-1][1]
                    for (d0, c0), (d1, c1) in zip(stops, stops[1:]):
                        if d_eff <= d1:
                            t = max(0.0, min(1.0, (d_eff - d0) / (d1 - d0)))
                            col = (
                                int(c0[0] + (c1[0] - c0[0]) * t),
                                int(c0[1] + (c1[1] - c0[1]) * t),
                                int(c0[2] + (c1[2] - c0[2]) * t),
                            )
                            break
                jitter = int((n2 - 0.5) * 14)
                px[x, y] = (
                    max(0, min(255, col[0] + jitter)),
                    max(0, min(255, col[1] + jitter)),
                    max(0, min(255, col[2] + jitter)),
                    255,
                )

    return img


def _paste_stamp(
    canvas: Image.Image,
    stamp: Image.Image,
    cx: int,
    cy: int,
    *,
    scale: float = 1.0,
    flip_x: bool = False,
    land_mask: list[list[bool]] | None = None,
) -> None:
    s = stamp
    if flip_x:
        s = s.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if scale != 1.0:
        nw = max(4, round(s.width * scale))
        nh = max(4, round(s.height * scale))
        s = s.resize((nw, nh), Image.Resampling.NEAREST)
    x0 = cx - s.width // 2
    y0 = cy - s.height // 2
    cpx = canvas.load()
    spx = s.load()
    for dy in range(s.height):
        py = y0 + dy
        if not (0 <= py < H):
            continue
        for dx in range(s.width):
            px_x = x0 + dx
            if not (0 <= px_x < W):
                continue
            if land_mask is not None and not land_mask[py][px_x]:
                continue
            sr, sg, sb, sa = spx[dx, dy]
            if sa == 0:
                continue
            if sa >= 250:
                cpx[px_x, py] = (sr, sg, sb, 255)
            else:
                br, bg, bb, _ = cpx[px_x, py]
                a = sa / 255.0
                cpx[px_x, py] = (
                    int(br * (1.0 - a) + sr * a),
                    int(bg * (1.0 - a) + sg * a),
                    int(bb * (1.0 - a) + sb * a),
                    255,
                )


def draw_gen5_road(
    ov: Image.Image,
    pts: list[tuple[int, int]],
    *,
    dotted: bool = False,
) -> None:
    """Draw a crisp Gen 5 2px golden route line with a 2px dark charcoal drop shadow below it."""
    px = ov.load()

    def plot(x: int, y: int, col: tuple[int, int, int, int]) -> None:
        if 0 <= x < W and 0 <= y < H:
            px[x, y] = col

    coords: list[tuple[int, int]] = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(steps + 1):
            x = round(x0 + (x1 - x0) * i / steps)
            y = round(y0 + (y1 - y0) * i / steps)
            if not coords or coords[-1] != (x, y):
                coords.append((x, y))

    for pass_idx in (0, 1):
        for idx, (x, y) in enumerate(coords):
            if dotted and (idx // 3) % 2 == 1:
                continue
            if pass_idx == 0:
                for ox in (0, 1):
                    for oy in (2, 3):
                        plot(x + ox, y + oy - 1, ROUTE_SHADOW)
            else:
                for ox in (0, 1):
                    for oy in (0, 1):
                        plot(x + ox, y + oy - 1, ROUTE_GOLD)


def stamp_gen5_marker(
    ov: Image.Image,
    markers: dict[str, tuple[Image.Image, tuple[int, int]]],
    kind: str,
    cx: int,
    cy: int,
) -> None:
    img, (ax, ay) = markers[kind]
    ov.alpha_composite(img, (cx - ax, cy - ay))


# ── 1. Connected Kanto (Aligned 1:1 with kanto_region.py POINTS & BORDER) ────

KANTO_PLACES: list[dict] = [
    {"id": "k-reception", "name": "Indigo Gate & Route 22", "kind": "small", "chapter": "v3-kanto-1", "pt": (14, 85), "areas": ["Route 22"]},
    {"id": "k-pallet", "name": "Pallet Town", "kind": "small", "chapter": "v3-kanto-1", "pt": (48, 117), "areas": ["Pallet Town (Waters)"]},
    {"id": "k-viridian", "name": "Viridian City", "kind": "city", "chapter": "v3-kanto-4", "pt": (48, 85), "areas": ["Viridian City (Pond)"]},
    {"id": "k-pewter", "name": "Pewter City", "kind": "city", "chapter": "v3-kanto-1", "pt": (48, 35), "areas": ["Pewter City"]},
    {"id": "k-cerulean", "name": "Cerulean City", "kind": "city", "chapter": "v3-kanto-1", "pt": (155, 35), "areas": ["Cerulean City (Waters)"]},
    {"id": "k-lavender", "name": "Lavender Town", "kind": "small", "chapter": "v3-kanto-2", "pt": (217, 74), "areas": ["Lavender Town"]},
    {"id": "k-vermilion", "name": "Vermilion City", "kind": "city", "chapter": "v3-kanto-2", "pt": (155, 103), "areas": ["Vermilion City (Harbor)"]},
    {"id": "k-celadon", "name": "Celadon City", "kind": "city", "chapter": "v3-kanto-2", "pt": (104, 74), "areas": ["Celadon City (Pond)"]},
    {"id": "k-fuchsia", "name": "Fuchsia City", "kind": "city", "chapter": "v3-kanto-3", "pt": (122, 134), "areas": ["Fuchsia City (Pond)", "Pal Park (Fuchsia Sanctuary)"]},
    {"id": "k-cinnabar", "name": "Cinnabar Island", "kind": "small", "chapter": "v3-kanto-4", "pt": (48, 153), "areas": ["Cinnabar Island (Waters)"]},
    {"id": "k-saffron", "name": "Saffron City", "kind": "city", "chapter": "v3-kanto-3", "pt": (155, 74), "areas": ["Saffron City"]},
    {"id": "k-viridian-forest", "name": "Viridian Forest", "kind": "square", "chapter": "v3-kanto-1", "pt": (48, 49), "areas": ["Viridian Forest"]},
    {"id": "k-mt-moon", "name": "Mt. Moon", "kind": "square", "chapter": "v3-kanto-1", "pt": (99, 35), "areas": ["Mt. Moon (1F)", "Mt. Moon (B1F)", "Mt. Moon Square", "Mt. Moon Square (Clearing)"]},
    {"id": "k-cerulean-cave", "name": "Cerulean Cave", "kind": "square", "chapter": "v3-kanto-4", "pt": (140, 23), "road": [(140, 35), (140, 23)], "dotted": True, "areas": ["Cerulean Cave (1F)", "Cerulean Cave (2F)", "Cerulean Cave (B1F / Mewtwo Sanctum)"]},
    {"id": "k-power-plant", "name": "Power Plant", "kind": "square", "chapter": "v3-kanto-2", "pt": (217, 44), "areas": ["Route 10 (North / Power Plant)"]},
    {"id": "k-rock-tunnel", "name": "Rock Tunnel", "kind": "square", "chapter": "v3-kanto-2", "pt": (217, 59), "areas": ["Route 10 (South / Rock Tunnel)", "Rock Tunnel (1F)", "Rock Tunnel (B1F)"]},
    {"id": "k-diglett-cave", "name": "Diglett’s Cave", "kind": "square", "chapter": "v3-kanto-2", "pt": (172, 103), "areas": ["Diglett's Cave"]},
    {"id": "k-seafoam", "name": "Seafoam Islands", "kind": "square", "chapter": "v3-kanto-4", "pt": (87, 153), "areas": ["Seafoam Islands (Shore)", "Seafoam Islands (1F)", "Seafoam Islands (B1F)", "Seafoam Islands (B2F)", "Seafoam Islands (B3F)", "Seafoam Islands (B4F / Articuno Cavern)"]},
    {"id": "k-r22", "name": "Route 22", "kind": "route", "chapter": "v3-kanto-1", "pt": (31, 85), "road": [(14, 85), (48, 85)], "areas": ["Route 22"]},
    {"id": "k-r1", "name": "Route 1", "kind": "route", "chapter": "v3-kanto-1", "pt": (48, 101), "road": [(48, 85), (48, 117)], "areas": ["Route 1"]},
    {"id": "k-r2", "name": "Route 2", "kind": "route", "chapter": "v3-kanto-1", "pt": (48, 70), "road": [(48, 35), (48, 85)], "areas": ["Route 2 (North)", "Route 2 (South / Diglett Exit)"]},
    {"id": "k-r3-4", "name": "Routes 3 & 4", "kind": "route", "chapter": "v3-kanto-1", "pt": (74, 35), "road": [(48, 35), (155, 35)], "areas": ["Route 3", "Route 4"]},
    {"id": "k-r24-25", "name": "Routes 24 & 25", "kind": "route", "chapter": "v3-kanto-1", "pt": (176, 13), "road": [(155, 35), (155, 13), (204, 13)], "areas": ["Route 24 (Nugget Bridge)", "Route 25 (Cerulean Cape)"]},
    {"id": "k-r5-6", "name": "Routes 5 & 6", "kind": "route", "chapter": "v3-kanto-2", "pt": (155, 54), "road": [(155, 35), (155, 103)], "areas": ["Route 5", "Route 6"]},
    {"id": "k-r9", "name": "Route 9 & Route 10", "kind": "route", "chapter": "v3-kanto-2", "pt": (187, 35), "road": [(155, 35), (217, 35), (217, 74)], "areas": ["Route 9", "Route 10 (North / Power Plant)", "Route 10 (South / Rock Tunnel)"]},
    {"id": "k-r7-8", "name": "Routes 7 & 8", "kind": "route", "chapter": "v3-kanto-2", "pt": (186, 74), "road": [(104, 74), (217, 74)], "areas": ["Route 7", "Route 8"]},
    {"id": "k-r11", "name": "Route 11", "kind": "route", "chapter": "v3-kanto-2", "pt": (192, 103), "road": [(155, 103), (217, 103)], "areas": ["Route 11"]},
    {"id": "k-r12-15", "name": "Silence Bridge (Routes 12–15)", "kind": "route", "chapter": "v3-kanto-3", "pt": (205, 119), "road": [(217, 74), (217, 119), (188, 134), (122, 134)], "areas": ["Route 12 (Silence Bridge)", "Route 13", "Route 14", "Route 15"]},
    {"id": "k-r16-18", "name": "Cycling Road (Routes 16–18)", "kind": "route", "chapter": "v3-kanto-3", "pt": (84, 108), "road": [(104, 74), (84, 83), (84, 134), (122, 134)], "areas": ["Route 16 (West)", "Route 16 (East / Celadon)", "Route 17 (Cycling Road)", "Route 18"]},
    {"id": "k-r19-21", "name": "Kanto Sea Routes (19–21)", "kind": "route", "chapter": "v3-kanto-4", "pt": (48, 135), "road": [(122, 134), (122, 153), (48, 153), (48, 117)], "dotted": True, "areas": ["Route 19 (Sea)", "Route 20 (Sea)", "Route 21 (Sea)", "Western Channel"]},
]


def render_kanto_gen5(
    *,
    extras: Path = EXTRAS_DIR,
    stamps: dict[str, Image.Image] | None = None,
    markers: dict[str, tuple[Image.Image, tuple[int, int]]] | None = None,
    include_johto_border: bool = False,
) -> tuple[Image.Image, Image.Image]:
    """Render Kanto's 256x168 Gen 5 terrain RGB image and transparent RGBA overlay."""
    stamps = stamps or extract_gen5_stamps(extras)
    markers = markers or extract_gen5_markers(extras)

    mask_im = Image.new("L", (W, H), 0)
    mpen = ImageDraw.Draw(mask_im)
    coast = [
        (0, 0), (186, 0), (206, 5), (218, 14), (226, 28), (231, 46), (229, 64),
        (237, 82), (239, 95), (232, 112), (222, 128), (208, 140), (188, 146),
        (160, 147), (132, 146), (108, 144), (86, 139), (74, 132), (71, 120),
        (78, 108), (91, 97), (105, 92), (122, 93), (138, 100), (149, 112),
        (164, 114), (176, 108), (172, 94), (156, 88), (130, 86), (102, 86),
        (80, 91), (67, 104), (58, 122), (46, 129), (26, 132), (0, 126),
    ]
    mpen.polygon(coast, fill=255)
    mpen.ellipse((36, 144, 60, 162), fill=255)
    mpen.ellipse((76, 143, 98, 160), fill=255)

    mpx = mask_im.load()
    raw_land = [[mpx[x, y] > 127 for x in range(W)] for y in range(H)]
    land_mask = [[raw_land[y][x] for x in range(W)] for y in range(H)]
    for y in range(2, H - 2):
        for x in range(2, W - 2):
            if raw_land[y][x]:
                nbrs = sum(raw_land[y + dy][x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1))
                if nbrs < 8 and math.sin(x * 0.45 + y * 0.35) + (_hash_noise(x, y) - 0.5) > 0.72:
                    land_mask[y][x] = False
            else:
                nbrs = sum(raw_land[y + dy][x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1))
                if nbrs >= 4 and math.cos(x * 0.38 - y * 0.41) + (_hash_noise(x, y) - 0.5) > 0.62:
                    land_mask[y][x] = True
    lake_mask = [[False] * W for _ in range(H)]

    bg = _render_gen5_terrain(land_mask, lake_mask, stamps, forest_offset=(36, 18))

    _paste_stamp(bg, stamps["mtn_twin"], 22, 22, scale=1.0, land_mask=land_mask)
    _paste_stamp(bg, stamps["mtn_ridge"], 62, 14, scale=0.95, land_mask=land_mask)
    _paste_stamp(bg, stamps["mtn_tall"], 99, 32, scale=0.9, land_mask=land_mask)
    _paste_stamp(bg, stamps["mtn_ridge"], 204, 52, scale=0.82, flip_x=True, land_mask=land_mask)
    _paste_stamp(bg, stamps["ochre"], 124, 122, scale=0.72, land_mask=land_mask)
    _paste_stamp(bg, stamps["city_metro"], 155, 74, scale=0.68, land_mask=land_mask)
    _paste_stamp(bg, stamps["city_dark"], 104, 74, scale=0.82, land_mask=land_mask)
    _paste_stamp(bg, stamps["city_dark"], 155, 103, scale=0.75, flip_x=True, land_mask=land_mask)
    _paste_stamp(bg, stamps["crater"], 48, 153, scale=0.65, land_mask=land_mask)
    _paste_stamp(bg, stamps["mtn_tall"], 87, 151, scale=0.52, land_mask=land_mask)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if include_johto_border:
        # In-game dual-region Kanto connects to Johto along the western edge (BORDER in kanto_region.py).
        draw_gen5_road(ov, [(15, 51), (15, 126), (5, 126), (5, 115)])
        draw_gen5_road(ov, [(5, 85), (14, 85)])
        draw_gen5_road(ov, [(48, 153), (24, 120), (15, 126)], dotted=True)
        draw_gen5_road(ov, [(87, 153), (87, 145)], dotted=True)
    for place in KANTO_PLACES:
        if "road" in place:
            draw_gen5_road(ov, place["road"], dotted=bool(place.get("dotted")))
        for line in place.get("roads", []):
            draw_gen5_road(ov, line, dotted=bool(place.get("dotted")))
    if include_johto_border:
        stamp_gen5_marker(ov, markers, "city", 15, 51)     # Indigo Plateau
        stamp_gen5_marker(ov, markers, "square", 15, 70)   # Victory Road
        stamp_gen5_marker(ov, markers, "square", 5, 115)   # Tohjo Falls
    for place in KANTO_PLACES:
        if place["kind"] in ("city", "small", "square"):
            stamp_gen5_marker(ov, markers, place["kind"], *place["pt"])

    return bg.convert("RGB"), ov


def render_kanto_gen5_indexed(palette_bgr555: bytes, *, extras: Path = EXTRAS_DIR) -> bytes:
    """Render Kanto's 256x256 8bpp indexed bitmap for the right half of a/0/8/4[52],
    quantized cleanly into Johto's native 224-color BGR555 Town Map palette."""
    bg, ov = render_kanto_gen5(extras=extras, include_johto_border=True)
    comp = Image.alpha_composite(bg.convert("RGBA"), ov).convert("RGB")

    # Build RGB555 -> nearest palette index (1..223) lookup cache for instant mapping
    pal_rgb = [
        (((v & 31) << 3) | ((v & 31) >> 2), (((v >> 5) & 31) << 3) | (((v >> 5) & 31) >> 2), (((v >> 10) & 31) << 3) | (((v >> 10) & 31) >> 2))
        for (v,) in struct.iter_unpack("<H", palette_bgr555[:448])
    ]
    cache: dict[tuple[int, int, int], int] = {}

    def nearest(r: int, g: int, b: int) -> int:
        key = (r >> 3, g >> 3, b >> 3)
        hit = cache.get(key)
        if hit is not None:
            return hit
        best_i = 1
        best_d = 1 << 30
        for j in range(1, 224):
            pr, pg, pb = pal_rgb[j]
            dr, dg, db = pr - r, pg - g, pb - b
            d = dr * dr + dg * dg + db * db
            if d < best_d:
                best_d = d
                best_i = j
        cache[key] = best_i
        return best_i

    cpx = comp.load()
    out = bytearray(256 * 256)
    for y in range(H):
        row_off = y * 256
        for x in range(W):
            out[row_off + x] = nearest(*cpx[x, y])
    # Fill off-screen rows y=168..255 with the bottom-right deep ocean tone
    deep_sea = out[(H - 1) * 256 + (W - 1)]
    out[H * 256 :] = bytes([deep_sea]) * ((256 - H) * 256)
    return bytes(out)


# ── 2. Sinnoh (Aligned 1:1 with Platinum cell(x, z) & towns.bin) ─────────────

# Exact Platinum Fly destination zone IDs in persisted bit order (matches sinnoh_travel.DESTINATIONS).
SINNOH_FLY_ZONES: dict[str, int] = {
    "sn-twinleaf": 411,
    "sn-sandgem": 418,
    "sn-jubilife": 3,
    "sn-oreburgh": 45,
    "sn-floaroma": 426,
    "sn-eterna": 65,
    "sn-hearthome": 86,
    "sn-solaceon": 433,
    "sn-veilstone": 132,
    "sn-pastoria": 120,
    "sn-celestic": 442,
    "sn-canalave": 33,
    "sn-snowpoint": 165,
    "sn-sunyshore": 150,
    "sn-league": 172,
    "sn-fight-area": 188,
    "sn-survival": 450,
    "sn-resort": 457,
}

SINNOH_PLACES: list[dict] = [
    # All 18 Platinum Fly Cities & Towns at exact towns.bin coordinates (x+25, y-34)
    {"id": "sn-twinleaf", "name": "Twinleaf Town", "kind": "small", "chapter": "v3-sinnoh-1", "pt": (46, 155), "areas": ["Route 201", "Lake Verity"]},
    {"id": "sn-lake-verity", "name": "Lake Verity", "kind": "square", "chapter": "v3-sinnoh-1", "pt": (39, 148), "road": [(46, 148), (39, 148)], "areas": ["Lake Verity"]},
    {"id": "sn-sandgem", "name": "Sandgem Town", "kind": "small", "chapter": "v3-sinnoh-1", "pt": (60, 148), "areas": ["Route 202"]},
    {"id": "sn-jubilife", "name": "Jubilife City", "kind": "city", "chapter": "v3-sinnoh-1", "pt": (56, 130), "areas": ["Route 203", "Route 204", "Ravaged Path"]},
    {"id": "sn-oreburgh", "name": "Oreburgh City", "kind": "city", "chapter": "v3-sinnoh-1", "pt": (85, 130), "areas": ["Oreburgh Gate", "Oreburgh Mine"]},
    {"id": "sn-floaroma", "name": "Floaroma Town", "kind": "small", "chapter": "v3-sinnoh-2", "pt": (60, 102), "areas": ["Route 205 (South)", "Valley Windworks"]},
    {"id": "sn-eterna", "name": "Eterna City", "kind": "city", "chapter": "v3-sinnoh-2", "pt": (91, 81), "areas": ["Eterna Forest", "Old Chateau", "Route 205 (North)", "Route 211 (West)"]},
    {"id": "sn-hearthome", "name": "Hearthome City", "kind": "city", "chapter": "v3-sinnoh-3", "pt": (126, 116), "areas": ["Route 206", "Wayward Cave", "Route 207", "Mt. Coronet (South 1F)", "Route 208"]},
    {"id": "sn-solaceon", "name": "Solaceon Town", "kind": "small", "chapter": "v3-sinnoh-4", "pt": (147, 106), "areas": ["Route 209", "Lost Tower", "Solaceon Ruins", "Route 210 (South)"]},
    {"id": "sn-veilstone", "name": "Veilstone City", "kind": "city", "chapter": "v3-sinnoh-4", "pt": (175, 95), "areas": ["Route 215"]},
    {"id": "sn-pastoria", "name": "Pastoria City", "kind": "city", "chapter": "v3-sinnoh-5", "pt": (154, 144), "areas": ["Great Marsh", "Route 213", "Route 212 (South)"]},
    {"id": "sn-celestic", "name": "Celestic Town", "kind": "small", "chapter": "v3-sinnoh-6", "pt": (123, 78), "areas": ["Route 210 (North / Fog)", "Route 211 (East)"]},
    {"id": "sn-canalave", "name": "Canalave City", "kind": "city", "chapter": "v3-sinnoh-6", "pt": (32, 123), "areas": ["Route 218", "Canalave City", "Fuego Ironworks"]},
    {"id": "sn-iron-island", "name": "Iron Island", "kind": "square", "chapter": "v3-sinnoh-6", "pt": (46, 71), "road": [(32, 123), (32, 71), (46, 71)], "dotted": True, "areas": ["Iron Island"]},
    {"id": "sn-snowpoint", "name": "Snowpoint City", "kind": "city", "chapter": "v3-sinnoh-7", "pt": (102, 11), "areas": ["Acuity Lakefront", "Lake Acuity", "Snowpoint Temple"]},
    {"id": "sn-spear-pillar", "name": "Mt. Coronet & Spear Pillar", "kind": "square", "chapter": "v3-sinnoh-8", "pt": (109, 85), "road": [(109, 78), (109, 85)], "areas": ["Mt. Coronet (North / Peak)", "Mt. Coronet (South 1F)"]},
    {"id": "sn-turnback", "name": "Sendoff Spring & Turnback Cave", "kind": "square", "chapter": "v3-sinnoh-9", "pt": (193, 113), "road": [(175, 113), (193, 113)], "areas": ["Sendoff Spring", "Turnback Cave"]},
    {"id": "sn-sunyshore", "name": "Sunyshore City", "kind": "city", "chapter": "v3-sinnoh-9", "pt": (210, 130), "areas": ["Route 222", "Sunyshore City"]},
    {"id": "sn-league", "name": "Sinnoh Pokémon League", "kind": "city", "chapter": "v3-sinnoh-9", "pt": (207, 85), "areas": ["Victory Road", "Pokemon League", "Route 224"]},
    {"id": "sn-fight-area", "name": "Fight Area & Battle Frontier", "kind": "city", "chapter": "v3-sinnoh-10", "pt": (162, 57), "areas": ["Route 225", "Route 230"]},
    {"id": "sn-survival", "name": "Survival Area", "kind": "small", "chapter": "v3-sinnoh-10", "pt": (165, 36), "areas": ["Route 225", "Route 226"]},
    {"id": "sn-stark", "name": "Stark Mountain", "kind": "square", "chapter": "v3-sinnoh-10", "pt": (186, 15), "areas": ["Route 227", "Stark Mountain"]},
    {"id": "sn-resort", "name": "Resort Area", "kind": "small", "chapter": "v3-sinnoh-10", "pt": (200, 64), "areas": ["Route 228", "Route 229", "Resort Area", "Route 230"]},
    # Clickable Sinnoh Route Highways & Sea Lanes following exact Platinum matrix cells
    {"id": "sn-r201-202", "name": "Routes 201 & 202", "kind": "route", "chapter": "v3-sinnoh-1", "pt": (53, 148), "road": [(46, 155), (46, 148), (60, 148), (60, 130)], "areas": ["Route 201", "Route 202"]},
    {"id": "sn-r203", "name": "Route 203 & Oreburgh Gate", "kind": "route", "chapter": "v3-sinnoh-1", "pt": (71, 130), "road": [(56, 130), (85, 130)], "areas": ["Route 203", "Oreburgh Gate", "Oreburgh Mine"]},
    {"id": "sn-r204-205", "name": "Routes 204–205 & Eterna Forest", "kind": "route", "chapter": "v3-sinnoh-2", "pt": (67, 85), "roads": [[(60, 130), (60, 92), (67, 92), (67, 78), (91, 78)], [(60, 106), (74, 106)]], "areas": ["Route 204", "Ravaged Path", "Route 205 (South)", "Valley Windworks", "Eterna Forest", "Old Chateau", "Route 205 (North)"]},
    {"id": "sn-r206-208", "name": "Cycling Road & Mt. Coronet South (206–208)", "kind": "route", "chapter": "v3-sinnoh-3", "pt": (88, 102), "roads": [[(88, 81), (88, 130)], [(88, 118), (126, 118)]], "areas": ["Route 206", "Wayward Cave", "Route 207", "Mt. Coronet (South 1F)", "Route 208"]},
    {"id": "sn-r209-210", "name": "Routes 209 & 210", "kind": "route", "chapter": "v3-sinnoh-4", "pt": (147, 90), "road": [(126, 116), (147, 116), (147, 78), (123, 78)], "areas": ["Route 209", "Lost Tower", "Solaceon Ruins", "Route 210 (South)", "Route 210 (North / Fog)"]},
    {"id": "sn-r215", "name": "Route 215", "kind": "route", "chapter": "v3-sinnoh-4", "pt": (161, 92), "road": [(147, 92), (175, 92)], "areas": ["Route 215"]},
    {"id": "sn-r214-213", "name": "Route 214, Valor Lakefront & Route 213", "kind": "route", "chapter": "v3-sinnoh-5", "pt": (175, 122), "road": [(175, 95), (175, 141), (154, 141)], "areas": ["Route 214", "Ruin Maniac Cave", "Lake Valor", "Valor Lakefront", "Route 213"]},
    {"id": "sn-r212", "name": "Route 212 & Trophy Garden", "kind": "route", "chapter": "v3-sinnoh-5", "pt": (123, 138), "road": [(126, 116), (123, 120), (123, 148), (154, 148)], "areas": ["Route 212 (North)", "Route 212 (South)", "Trophy Garden"]},
    {"id": "sn-r211", "name": "Route 211 (Mt. Coronet Pass)", "kind": "route", "chapter": "v3-sinnoh-6", "pt": (104, 78), "road": [(91, 78), (123, 78)], "areas": ["Route 211 (West)", "Route 211 (East)"]},
    {"id": "sn-r218", "name": "Route 218", "kind": "route", "chapter": "v3-sinnoh-6", "pt": (44, 127), "road": [(32, 123), (32, 127), (56, 127)], "areas": ["Route 218", "Fuego Ironworks"]},
    {"id": "sn-r219-221", "name": "Routes 219–221 (Southern Sea)", "kind": "route", "chapter": "v3-sinnoh-6", "pt": (74, 162), "road": [(60, 148), (60, 162), (88, 162)], "dotted": True, "areas": ["Route 219", "Route 220", "Route 221"]},
    {"id": "sn-r216-217", "name": "Routes 216–217 (Snowpoint Highway)", "kind": "route", "chapter": "v3-sinnoh-7", "pt": (88, 32), "road": [(109, 78), (109, 50), (88, 50), (88, 11), (102, 11)], "areas": ["Route 216", "Route 217", "Acuity Lakefront", "Lake Acuity"]},
    {"id": "sn-r222", "name": "Route 222", "kind": "route", "chapter": "v3-sinnoh-9", "pt": (193, 134), "road": [(175, 134), (210, 134), (210, 130)], "areas": ["Route 222"]},
    {"id": "sn-r223", "name": "Routes 223–224 & Victory Road", "kind": "route", "chapter": "v3-sinnoh-9", "pt": (207, 106), "roads": [[(210, 130), (207, 127), (207, 85)], [(207, 85), (221, 78), (221, 71)]], "dotted": True, "areas": ["Route 223", "Victory Road", "Route 224"]},
    {"id": "sn-bz-land", "name": "Battle Zone (Routes 225–229)", "kind": "route", "chapter": "v3-sinnoh-10", "pt": (176, 36), "roads": [[(162, 57), (158, 36), (165, 36), (186, 36), (186, 15)], [(186, 36), (193, 36), (193, 57), (200, 64)]], "areas": ["Route 225", "Route 226", "Route 227", "Route 228", "Route 229"]},
    {"id": "sn-bz-sea", "name": "Battle Zone Ferry & Route 230", "kind": "route", "chapter": "v3-sinnoh-10", "pt": (144, 42), "roads": [[(102, 11), (136, 11), (150, 57), (162, 57)], [(162, 57), (193, 57), (200, 64)]], "dotted": True, "areas": ["Route 230", "Route 224"]},
]


def render_sinnoh_gen5(
    tmap_gra_bytes: bytes,
    *,
    extras: Path = EXTRAS_DIR,
    stamps: dict[str, Image.Image] | None = None,
    markers: dict[str, tuple[Image.Image, tuple[int, int]]] | None = None,
    draw_fly_markers: bool = True,
) -> tuple[Image.Image, Image.Image]:
    """Render Sinnoh's 256x168 Gen 5 terrain RGB image and transparent RGBA overlay
    from Platinum's `graphic/tmap_gra.narc` landmass mask."""
    stamps = stamps or extract_gen5_stamps(extras)
    markers = markers or extract_gen5_markers(extras)

    art = ndspy.narc.NARC(tmap_gra_bytes).files
    tiles = art[19]

    land_mask = [[False] * W for _ in range(H)]
    lake_mask = [[False] * W for _ in range(H)]
    for k, tile in enumerate(struct.unpack_from("<672H", art[22], 36)):
        tx, ty = (k % 32) * 8, (k // 32) * 8
        bank = (tile >> 12) & 1
        start = 48 + 32 * (tile & 1023)
        for i in range(64):
            val = (tiles[start + i // 2] >> (4 * (i % 2))) & 15
            x = tx + ((i % 8) ^ (7 if tile & 1024 else 0))
            y = ty + ((i // 8) ^ (7 if tile & 2048 else 0))
            if x < 20 or x >= 236:
                continue
            cidx = bank * 16 + val
            if cidx in (1, 7, 8):
                lake_mask[y][x] = True
                land_mask[y][x] = True
            elif cidx in (4, 5, 12, 13, 14, 15):
                land_mask[y][x] = True

    def sinnoh_snow(x: int, y: int, n1: float) -> float:
        if x > 142:
            return 0.0
        cutoff = 48.0 + (n1 - 0.5) * 8.0
        if y >= cutoff:
            return 0.0
        return min(0.92, (cutoff - y) / 16.0)

    def sinnoh_sand(x: int, y: int) -> float:
        d = math.hypot((x - 193) / 14.0, (y - 46) / 14.0)
        if d < 1.0:
            return max(0.0, 0.85 * (1.0 - d))
        return 0.0

    bg = _render_gen5_terrain(
        land_mask,
        lake_mask,
        stamps,
        snow_fn=sinnoh_snow,
        sand_fn=sinnoh_sand,
        forest_offset=(12, 6),
    )

    _paste_stamp(bg, stamps["mtn_twin"], 106, 62, scale=0.92, land_mask=land_mask)
    _paste_stamp(bg, stamps["mtn_tall"], 112, 84, scale=0.96, land_mask=land_mask)
    _paste_stamp(bg, stamps["mtn_ridge"], 108, 106, scale=0.88, land_mask=land_mask)
    _paste_stamp(bg, stamps["mtn_twin"], 105, 126, scale=0.80, flip_x=True, land_mask=land_mask)
    _paste_stamp(bg, stamps["crater"], 186, 18, scale=0.78, land_mask=land_mask)
    _paste_stamp(bg, stamps["mtn_ridge"], 172, 16, scale=0.65, land_mask=land_mask)
    _paste_stamp(bg, stamps["ochre"], 156, 142, scale=0.75, land_mask=land_mask)
    _paste_stamp(bg, stamps["city_metro"], 56, 130, scale=0.58, land_mask=land_mask)
    _paste_stamp(bg, stamps["city_dark"], 126, 116, scale=0.78, land_mask=land_mask)
    _paste_stamp(bg, stamps["city_dark"], 175, 95, scale=0.78, flip_x=True, land_mask=land_mask)
    _paste_stamp(bg, stamps["city_dark"], 210, 130, scale=0.68, land_mask=land_mask)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for place in SINNOH_PLACES:
        if "road" in place:
            draw_gen5_road(ov, place["road"], dotted=bool(place.get("dotted")))
        for line in place.get("roads", []):
            draw_gen5_road(ov, line, dotted=bool(place.get("dotted")))
    for place in SINNOH_PLACES:
        kind = place["kind"]
        if kind == "square":
            stamp_gen5_marker(ov, markers, kind, *place["pt"])
        elif draw_fly_markers and kind in ("city", "small"):
            stamp_gen5_marker(ov, markers, kind, *place["pt"])

    return bg.convert("RGB"), ov


def render_sinnoh_gen5_ingame(
    tmap_gra_bytes: bytes,
    destinations: tuple[int, ...],
    towns: dict[int, tuple[int, int, int, int]],
    *,
    extras: Path = EXTRAS_DIR,
) -> tuple[list[int], bytearray]:
    """Render Sinnoh's 256x168 Gen 5 Town Map into an indexed 256x256 pixel buffer and
    256-entry BGR555 palette compatible with Unwritten's native Sinnoh Town Map viewer:

      - Slot 0: transparent
      - Slots 1..47, 56..63, 208..255 (103 slots): Gen 5 terrain + roads + landmark squares
      - Slots 48..55: Gen 5 unvisited town grey swatch (copied by C code onto unvisited towns)
      - Slots 64 + slot*8 .. 64 + slot*8 + 7 (for slot 0..17): Gen 5 discovered town swatch
    """
    markers = extract_gen5_markers(extras)
    # Render terrain + roads + green landmark squares (Fly towns are stamped per-slot below)
    bg, ov = render_sinnoh_gen5(tmap_gra_bytes, extras=extras, markers=markers, draw_fly_markers=False)

    # Free palette slots: 1..47 (47) + 56..63 (8) + 208..255 (48) = 103 slots total.
    free_slots = list(range(1, 48)) + list(range(56, 64)) + list(range(208, 256))
    fixed_slots = free_slots[: len(GEN5_OVERLAY_FIXED_COLORS)]
    terrain_slots = free_slots[len(GEN5_OVERLAY_FIXED_COLORS) :]

    # Quantize terrain cleanly into 98 median-cut colors
    q_bg = bg.quantize(colors=len(terrain_slots), method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    raw_pal = q_bg.getpalette() or []

    pal555 = [0] * 256
    for i, rgb in enumerate(GEN5_OVERLAY_FIXED_COLORS):
        pal555[fixed_slots[i]] = rgb_to_bgr555(*rgb)
    for i, slot_idx in enumerate(terrain_slots):
        if i * 3 + 3 > len(raw_pal):
            break
        r, g, b = raw_pal[i * 3 : i * 3 + 3]
        pal555[slot_idx] = rgb_to_bgr555(r, g, b)

    # Slot 48..55: unvisited grey swatch; Slots 64+slot*8..+7: discovered Gen 5 teal/gold swatch
    for k, rgb in enumerate(GEN5_UNVISITED_SWATCH):
        pal555[48 + k] = rgb_to_bgr555(*rgb)
    for slot in range(len(destinations)):
        for k, rgb in enumerate(GEN5_TOWN_SWATCH):
            pal555[64 + slot * 8 + k] = rgb_to_bgr555(*rgb)

    fixed_map = {rgb: fixed_slots[i] for i, rgb in enumerate(GEN5_OVERLAY_FIXED_COLORS)}
    swatch_map = {rgb: k for k, rgb in enumerate(GEN5_TOWN_SWATCH)}
    # Small town ring uses (33, 41, 41) for 2 shadow pixels; map to charcoal index 7
    swatch_map[(33, 41, 41)] = 7

    q_px = q_bg.load()
    ov_px = ov.load()
    image = bytearray(256 * 256)
    for y in range(H):
        row = y * 256
        for x in range(W):
            r, g, b, a = ov_px[x, y]
            if a >= 128:
                col_idx = fixed_map.get((r, g, b))
                if col_idx is None:
                    col_idx = fixed_slots[
                        min(
                            range(len(GEN5_OVERLAY_FIXED_COLORS)),
                            key=lambda j: sum((c1 - c2) ** 2 for c1, c2 in zip(GEN5_OVERLAY_FIXED_COLORS[j], (r, g, b))),
                        )
                    ]
                image[row + x] = col_idx
            else:
                image[row + x] = terrain_slots[q_px[x, y]]

    # Stamp all 18 discoverable Sinnoh Fly towns using each town's dedicated 8-color palette bank
    place_kind_by_zone = {
        SINNOH_FLY_ZONES[p["id"]]: p["kind"]
        for p in SINNOH_PLACES
        if p["id"] in SINNOH_FLY_ZONES
    }
    for slot, zone in enumerate(destinations):
        _, colour, tx, ty = towns[zone]
        kind = place_kind_by_zone.get(zone, "city" if colour == 1 else "small")
        m_img, (ax, ay) = markers[kind]
        m_px = m_img.load()
        base_col = 64 + slot * 8
        for dy in range(m_img.height):
            py = ty - ay + dy
            if not (0 <= py < H):
                continue
            for dx in range(m_img.width):
                px_x = tx - ax + dx
                if not (0 <= px_x < W):
                    continue
                r, g, b, a = m_px[dx, dy]
                if a >= 128:
                    k = swatch_map.get((r, g, b))
                    if k is None:
                        k = min(
                            range(len(GEN5_TOWN_SWATCH)),
                            key=lambda j: sum((c1 - c2) ** 2 for c1, c2 in zip(GEN5_TOWN_SWATCH[j], (r, g, b))),
                        )
                    image[py * 256 + px_x] = base_col + k

    return pal555, image


# ── 3. Native 5-File 256×168 NCLR/NCGR/NSCR Packing for Pokédex Maps ────────


def pack_256x168_town_map_narc(rgb_img: Image.Image, templates: list[bytes]) -> list[bytes]:
    """Pack any 256x168 RGB Town Map into the native 5-file BW1/Sinnoh NARC bundle:
    [palette(NCLR), chars(NCGR), screen(NSCR), empty_chars, empty_screen].

    Uses <= 673 tiles (out of 704 max in templates[7]) and fits cleanly in both
    PokedexHabitat BG6 (48 KiB) and PokedexDetailMap BG3 (48 KiB).
    """
    if rgb_img.size != (W, H):
        raise ValueError(f"Expected {W}x{H} image, got {rgb_img.size}")
    q_im = rgb_img.convert("RGB").quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    raw_pal = q_im.getpalette() or []
    pal555 = [0] * 256
    for i in range(min(255, len(raw_pal) // 3)):
        r, g, b = raw_pal[i * 3 : i * 3 + 3]
        pal555[1 + i] = rgb_to_bgr555(r, g, b)

    q_px = q_im.load()
    image = bytearray(256 * 256)
    for y in range(H):
        row = y * 256
        for x in range(W):
            image[row + x] = 1 + q_px[x, y]

    palette = bytearray(templates[0])
    struct.pack_into("<256H", palette, 40, *pal555)
    tiles = {bytes(64): 0}
    screen = bytearray(templates[16])
    for y in range(0, H, 8):
        for x in range(0, W, 8):
            tile = b"".join(image[i : i + 8] for i in range(y * 256 + x, (y + 8) * 256 + x, 256))
            index = tiles.setdefault(tile, len(tiles))
            struct.pack_into("<H", screen, 36 + 2 * (y // 8 * 32 + x // 8), index)
    screen[36 + 672 * 2 :] = bytes(352 * 2)
    chars = bytearray(templates[7])
    if len(tiles) * 64 > struct.unpack_from("<I", chars, 40)[0]:
        raise ValueError("Packed Town Map exceeds tile bank")
    chars[48 : 48 + len(tiles) * 64] = b"".join(tiles)
    empty = bytearray(templates[5])
    empty[48:112] = bytes(64)
    return [bytes(palette), bytes(chars), bytes(screen), bytes(empty), templates[17][:36] + bytes(2048)]


def render_kanto_gen5_narc(templates: list[bytes], *, extras: Path = EXTRAS_DIR) -> list[bytes]:
    """Build Kanto's 5-file Gen 5 NCLR/NCGR/NSCR bundle for Pokédex Habitat & Area Maps."""
    bg, ov = render_kanto_gen5(extras=extras, include_johto_border=False)
    comp = Image.alpha_composite(bg.convert("RGBA"), ov).convert("RGB")
    return pack_256x168_town_map_narc(comp, templates)


def render_johto_narc_from_dual(graphics: list[bytes], templates: list[bytes]) -> list[bytes]:
    """Composite Johto's right-half dual-region bitmap (a/0/8/4[23]) + route overlay (a/0/8/4[21,22,24])
    into the same 5-file NCLR/NCGR/NSCR bundle for Johto's Pokédex Species Area Map."""
    ov_nclr, ov_ncgr, bitmap, screen = graphics[21], graphics[22], graphics[23], graphics[24]
    if len(bitmap) != 512 + 512 * 256 or len(screen) != 8192:
        raise ValueError("Expected Boundless's 512x256 Johto Town Map")

    def bgr555_rgb(v: int) -> tuple[int, int, int]:
        return (
            ((v & 31) << 3) | ((v & 31) >> 2),
            (((v >> 5) & 31) << 3) | (((v >> 5) & 31) >> 2),
            (((v >> 10) & 31) << 3) | (((v >> 10) & 31) >> 2),
        )

    bg_pal = [bgr555_rgb(v) for (v,) in struct.iter_unpack("<H", bitmap[:512])]
    nclr_off = ov_nclr.index(b"TTLP") + 24
    ov_pal = [bgr555_rgb(v) for v in struct.unpack_from("<256H", ov_nclr, nclr_off)]
    ncgr_off = ov_ncgr.index(b"RAHC") + 32

    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        row_off = 512 + y * 512 + 256
        for x in range(W):
            px[x, y] = bg_pal[bitmap[row_off + x]]

    # Composite BG2 Johto routes & markers (right 32 columns of 64-column 512px screen)
    for ty in range(21):
        for tx in range(32):
            entry, = struct.unpack_from("<H", screen, 2 * (64 * ty + 32 + tx))
            tid = entry & 1023
            hflip = bool(entry & 0x400)
            vflip = bool(entry & 0x800)
            t_off = ncgr_off + tid * 64
            if t_off + 64 > len(ov_ncgr):
                continue
            for py in range(8):
                sy = 7 - py if vflip else py
                for px_i in range(8):
                    sx = 7 - px_i if hflip else px_i
                    ci = ov_ncgr[t_off + sy * 8 + sx]
                    if ci:
                        px[tx * 8 + px_i, ty * 8 + py] = ov_pal[ci]

    return pack_256x168_town_map_narc(img, templates)
