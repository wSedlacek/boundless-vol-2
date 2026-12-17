#!/usr/bin/env python3
"""Build the Johto Town Map for the interactive World Map from the real HeartGold/SoulSilver art.

Black 2 (and BB2 Redux) ship no Johto town map, so the Johto background is the HG/SS Pokégear
map (Johto half), rendered from the pret/pokeheartgold decompilation at a pinned commit:

    files/application/pokegear/map/pgmap_gra/pgmap_gra_00000010.png  (8bpp tile sheet)
    files/application/pokegear/map/pgmap_gra/pgmap_gra_00000011.NSCR (512×512 screen)

Outputs (web/public/extras/):
  johto_town_map.png          240×160 Johto background (native DS pixels)
  johto_town_map_overlay.png  just the road/town/landmark pixels (recolor source for selection)
  johto_town_map_hit.json     parts/groups + feature + hit grids (same format as Unova) and the
                              HG/SS selected-state recolor (yellow fill, red outline — the game's
                              highlighted map pieces in the same tile sheet)

Then `world_map.json` Johto nodes are re-pinned to JOHTO_PINS (exporter does the same).
"""
from __future__ import annotations

import argparse
from collections import deque
import io
import json
import struct
import sys
import urllib.request
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_town_map_hit import _rle, _seg_dist, chebyshev_zone, layered_hit, stamp_world_map  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
EXTRAS = REPO / "web" / "public" / "extras"

PRET_COMMIT = "cc6319b4efcdd98a80d9e13f38849f9e1150dacb"
PRET_DIR = "files/application/pokegear/map/pgmap_gra"
RAW = f"https://raw.githubusercontent.com/pret/pokeheartgold/{PRET_COMMIT}/{PRET_DIR}/"

W, H = 240, 160  # Johto half of the Pokégear map (Kanto starts at x≈240)

OUTLINE = (82, 82, 82)
WHITE = (255, 255, 255)
LANE = (98, 180, 255)
TOWN = {(255, 82, 98), (205, 57, 74), (164, 49, 74)}
AREA = (115, 205, 148)  # landmark blocks (Lake of Rage, Ruins, Safari…) + route dots

# Selected state = HG/SS highlighted map pieces (pgmap tile sheet): yellow fill, orange shade, red rim
SEL_FILL = (255, 189, 49)
SEL_SHADE = (238, 123, 32)
SEL_RIM = (230, 24, 65)
RECOLOR = {
    "marker": {
        "255,82,98": SEL_FILL, "205,57,74": SEL_SHADE, "164,49,74": SEL_SHADE,
        "115,205,148": SEL_FILL, "255,255,255": SEL_FILL, "82,82,82": SEL_RIM,
    },
    "route": {"255,255,255": SEL_FILL, "98,180,255": SEL_FILL, "82,82,82": SEL_RIM},
}

# Node label/scroll anchor (native px) — also the exporter's Johto pins.
JOHTO_PINS: dict[str, tuple[int, int]] = {
    "new-bark": (171, 115), "j-r29": (155, 115), "cherrygrove": (135, 115), "j-r30": (139, 100),
    "j-r31": (133, 83), "violet": (119, 79), "ruins-alph": (108, 88), "j-r32": (115, 104),
    "j-r33": (115, 129), "azalea": (101, 131), "ilex": (91, 120), "goldenrod": (83, 103),
    "j-r35": (92, 86), "j-r36": (104, 75), "ecruteak": (95, 58), "j-r38": (72, 59),
    "olivine": (71, 79), "j-r40": (60, 95), "cianwood": (43, 103), "j-r42": (115, 59),
    "mahogany": (131, 59), "lake-rage": (132, 30), "j-r44": (148, 59), "blackthorn": (167, 55),
    "j-r45": (163, 82), "j-r27": (200, 115), "indigo": (228, 74), "mt-silver": (212, 83),
}

# Marker seeds: flood-fill the block from (x, y), then add its dark outline ring.
MARKERS: dict[str, list[tuple[int, int]]] = {
    "new-bark": [(171, 115)], "cherrygrove": [(135, 115)],
    "violet": [(119, 79), (123, 75)],  # + Sprout Tower dot
    "azalea": [(101, 131), (107, 131)],  # + Slowpoke Well dot
    "goldenrod": [(83, 103)],
    "olivine": [(71, 79), (56, 72), (75, 83)],  # + Lighthouse, town dot
    "cianwood": [(43, 103), (25, 88), (25, 105)],  # + Safari Zone gate & Routes 47/48
    "ecruteak": [(95, 58), (91, 51), (99, 51)],  # + Burned Tower / Bell Tower dots
    "mahogany": [(131, 59)],
    "blackthorn": [(167, 55), (171, 51)],  # + Dragon's Den dot
    "lake-rage": [(132, 30)], "ruins-alph": [(108, 88)], "j-r35": [(88, 72)],  # National Park
    "indigo": [(228, 74), (227, 67)],  # Victory Road + Indigo Plateau dot
    "mt-silver": [(204, 83)],  # Mt. Silver entrance dot
    # Green landmark dots on the roads (caves, falls, islands…) belong to their route's place
    "j-r30": [(139, 83)],  # Dark Cave (Route 31 entrance)
    "j-r32": [(115, 123)],  # Union Cave
    "ilex": [(91, 131)],  # Ilex Forest gate
    "j-r40": [(59, 107)],  # Whirl Islands
    "j-r42": [(115, 59)],  # Mt. Mortar
    "j-r45": [(163, 67), (155, 99)],  # Dark Cave (Blackthorn side) + Route 46
    "j-r27": [(187, 115)],  # Tohjo Falls
}

# Nodes whose extra markers are distinct places (Safari Zone / Routes 47–48) and highlight on their own
SOLO_MARKER_NODES = {"cianwood"}

# Road centerlines (native px) traced from the art.
ROUTES: dict[str, list[list[tuple[float, float]]]] = {
    "j-r29": [[(143, 115.5), (168, 115.5)]],
    "j-r30": [[(139.5, 87), (139.5, 112)]],
    "j-r31": [[(126, 83.5), (139.5, 83.5)]],
    "j-r32": [[(115.5, 86), (115.5, 125)]],
    "j-r33": [[(115.5, 126), (115.5, 134)]],
    "ilex": [[(91.5, 112), (91.5, 133)]],
    "j-r35": [[(91.5, 77), (91.5, 96)]],
    "j-r36": [[(92, 75.5), (112, 75.5)], [(99.5, 64), (99.5, 75)]],  # + Route 37
    "j-r38": [[(86, 59.5), (67.5, 59.5), (67.5, 72)]],
    "j-r40": [[(59.5, 84), (59.5, 100.5), (48, 100.5)]],
    "j-r42": [[(103, 59.5), (128, 59.5)]],
    "lake-rage": [[(131.5, 42), (131.5, 55)]],  # Route 43 (Mahogany → Lake of Rage)
    "j-r44": [[(136, 59.5), (160, 59.5)]],
    "j-r45": [[(163.5, 63), (163.5, 99.5), (155.5, 99.5), (155.5, 114)]],
    "j-r27": [[(175, 115.5), (227.5, 115.5)]],
    "indigo": [[(227.5, 86), (227.5, 114)], [(229, 83.5), (240, 83.5)]],  # Route 26 + Route 22 stub (→ Kanto)
    "mt-silver": [[(205, 83.5), (226, 83.5)]],  # Route 28
}
ROUTE_COLORS = {WHITE, LANE, OUTLINE}
ROUTE_DIST = 3.3
HIT_RADIUS = 5


def _fetch(name: str) -> bytes:
    with urllib.request.urlopen(RAW + name, timeout=60) as r:  # noqa: S310 (pinned GitHub raw URL)
        return r.read()


def render_pokegear_map() -> Image.Image:
    tiles = Image.open(io.BytesIO(_fetch("pgmap_gra_00000010.png"))).convert("RGBA")
    nscr = _fetch("pgmap_gra_00000011.NSCR")
    p = nscr.find(b"NRCS")
    sw, sh = struct.unpack_from("<HH", nscr, p + 8)
    raw = nscr[p + 0x14:]
    tw = tiles.width // 8
    out = Image.new("RGBA", (sw, sh))
    for ty in range(sh // 8):
        for tx in range(sw // 8):
            e = struct.unpack_from("<H", raw, (ty * (sw // 8) + tx) * 2)[0]
            ti = e & 0x3FF
            tile = tiles.crop(((ti % tw) * 8, (ti // tw) * 8, (ti % tw) * 8 + 8, (ti // tw) * 8 + 8))
            if e & 0x400:
                tile = tile.transpose(Image.FLIP_LEFT_RIGHT)
            if e & 0x800:
                tile = tile.transpose(Image.FLIP_TOP_BOTTOM)
            out.paste(tile, (tx * 8, ty * 8))
    return out.crop((0, 0, W, H))


def _marker_pixels(px, sx: int, sy: int, ring: int = 2) -> set[tuple[int, int]]:
    seed_col = px[sx, sy][:3]
    cols = TOWN if seed_col in TOWN else {seed_col}
    fill: set[tuple[int, int]] = set()
    stack = [(sx, sy)]
    while stack:
        x, y = stack.pop()
        if (x, y) in fill or not (0 <= x < W and 0 <= y < H) or px[x, y][:3] not in cols:
            continue
        fill.add((x, y))
        stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    out = set(fill)
    for x, y in fill:  # outline ring (2px around blocks; 1px around dots so a pip never claims road edges)
        for dy in range(-ring, ring + 1):
            for dx in range(-ring, ring + 1):
                nx, ny = x + dx, y + dy
                if 0 <= nx < W and 0 <= ny < H and px[nx, ny][:3] == OUTLINE:
                    out.add((nx, ny))
    return out


DOT_MAX_FILL = 16  # a landmark "dot" is a 4×4 green pip; anything bigger is a block
DOT_RADIUS_IN_BLOCK = 2  # Chebyshev px around a dot's green pip inside a town block
DOT_RADIUS = 3  # … and around a pip on a road / open ground
EDGE_RADIUS = HIT_RADIUS  # forgiving margin around routes and blocks


def _is_dot(px, fill_cols: set, pix: set) -> bool:
    return sum(1 for x, y in pix if px[x, y][:3] in fill_cols) <= DOT_MAX_FILL


def _grow_roads(px, feat: list[int], route_vals: set[int]) -> None:
    """Road pixels no centerline reached (stubs into towns, map-edge spurs, lane bends) join the
    route they connect to, so a selected route never stops short of where its road is drawn."""
    road = {WHITE, LANE}
    q = deque(i for i, v in enumerate(feat) if v in route_vals)
    while q:
        i = q.popleft()
        x, y = i % W, i // W
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < W and 0 <= ny < H:
                j = ny * W + nx
                if not feat[j] and px[nx, ny][:3] in road:
                    feat[j] = feat[i]
                    q.append(j)
    # Their dark outline comes along (only where it hugs a route pixel)
    for i, v in enumerate(list(feat)):
        if v not in route_vals:
            continue
        x, y = i % W, i // W
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                nx, ny = x + dx, y + dy
                if 0 <= nx < W and 0 <= ny < H:
                    j = ny * W + nx
                    if not feat[j] and px[nx, ny][:3] == OUTLINE:
                        feat[j] = v


def build(bg: Image.Image, node_ids: list[str]) -> tuple[dict, Image.Image]:
    px = bg.load()
    idx = {nid: i for i, nid in enumerate(node_ids)}
    for nid in list(MARKERS) + list(ROUTES):
        if nid not in idx:
            raise SystemExit(f"unknown Johto node id: {nid}")

    parts: list[dict] = []
    marker_px: list[tuple[int, set]] = []
    dot_zones: list[tuple[int, set]] = []
    route_parts: list[tuple[int, list]] = []
    n_groups = 0
    for nid in node_ids:
        primary = None
        for k, (sx, sy) in enumerate(MARKERS.get(nid, [])):
            seed_col = px[sx, sy][:3]
            fill_cols = TOWN if seed_col in TOWN else {seed_col}
            pix = _marker_pixels(px, sx, sy)
            dot = _is_dot(px, fill_cols, pix)
            if dot:
                pix = _marker_pixels(px, sx, sy, ring=1)
                pip = {(x, y) for x, y in pix if px[x, y][:3] in fill_cols}
            # Dots are their own, more specific highlight (Sprout Tower blinks alone, not all of Violet);
            # other extra markers light up with the place unless they're separate places
            if dot or primary is None or nid in SOLO_MARKER_NODES:
                g = n_groups
                n_groups += 1
                if not dot and primary is None:
                    primary = g
            else:
                g = primary
            cx = round(sum(x for x, _ in pix) / len(pix))
            cy = round(sum(y for _, y in pix) / len(pix))
            parts.append({"n": idx[nid], "g": g, "x": cx, "y": cy})
            marker_px.append((len(parts) - 1, pix))
            if dot:
                in_block = any(
                    px[x, y][:3] in TOWN
                    for x in range(min(p[0] for p in pip) - 3, max(p[0] for p in pip) + 4)
                    for y in range(min(p[1] for p in pip) - 3, max(p[1] for p in pip) + 4)
                    if 0 <= x < W and 0 <= y < H
                )
                dot_zones.append((len(parts) - 1, chebyshev_zone(pip, DOT_RADIUS_IN_BLOCK if in_block else DOT_RADIUS, W, H)))
        for line in ROUTES.get(nid, []):
            if primary is None:
                primary = n_groups
                n_groups += 1
            mx, my = JOHTO_PINS.get(nid, line[0])
            parts.append({"n": idx[nid], "g": primary, "x": mx, "y": my})
            route_parts.append((len(parts) - 1, line))

    feat = [0] * (W * H)
    # Blocks first, then dots on top (a dot inside a town owns its own pixels)
    dot_part_ids = {pi for pi, _ in dot_zones}
    for pi, pix in sorted(marker_px, key=lambda t: t[0] in dot_part_ids):
        for x, y in pix:
            feat[y * W + x] = pi * 2 + 2
    for y in range(H):
        for x in range(W):
            i = y * W + x
            if feat[i] or px[x, y][:3] not in ROUTE_COLORS:
                continue
            best, owner = ROUTE_DIST, None
            for pi, line in route_parts:
                for (ax, ay), (bx, by) in zip(line, line[1:]):
                    d = _seg_dist(x, y, ax, ay, bx, by)
                    if d <= best:
                        best, owner = d, pi
            if owner is not None:
                feat[i] = owner * 2 + 1
    _grow_roads(px, feat, {pi * 2 + 1 for pi, _ in route_parts})

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    op = overlay.load()
    for i, v in enumerate(feat):
        if v:
            op[i % W, i // W] = px[i % W, i // W]

    data = {
        "w": W, "h": H, "ids": node_ids, "parts": parts,
        "feat": _rle(feat), "hit": _rle(layered_hit(feat, W, H, EDGE_RADIUS, dot_zones)),
        "recolor": RECOLOR,
    }
    return data, overlay


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--extras", default=str(EXTRAS))
    args = ap.parse_args()
    extras = Path(args.extras)

    bg = render_pokegear_map()
    bg.save(extras / "johto_town_map.png", optimize=True)

    wm_path = extras / "world_map.json"
    wm = json.loads(wm_path.read_text(encoding="utf-8"))
    jo = wm["regions"]["johto"]
    ids = [n["id"] for n in jo["nodes"]]
    data, overlay = build(bg, ids)
    overlay.save(extras / "johto_town_map_overlay.png", optimize=True)
    (extras / "johto_town_map_hit.json").write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")

    # Re-pin nodes + region geometry (exporter mirrors this via JOHTO_PINS)
    jo["width"], jo["height"] = 1000, round(1000 * H / W)
    jo["bg"] = "extras/johto_town_map.png"
    jo["overlay"] = "extras/johto_town_map_overlay.png"
    jo["hit"] = "extras/johto_town_map_hit.json"
    for n in jo["nodes"]:
        x, y = JOHTO_PINS[n["id"]]
        n["x"], n["y"] = round((x + 0.5) / W * jo["width"]), round((y + 0.5) / H * jo["height"])
        n["mark"] = "johto"
    wm_path.write_text(json.dumps(wm, separators=(",", ":")), encoding="utf-8")
    stamp_world_map(extras)

    owned = {data["parts"][(v - 1) // 2]["n"] for v in data["feat"][0::2] if v}
    missing = [i for k, i in enumerate(ids) if k not in owned]
    print(f"Johto town map {W}×{H}; parts={len(data['parts'])}; nodes without art: {missing}")


if __name__ == "__main__":
    main()
