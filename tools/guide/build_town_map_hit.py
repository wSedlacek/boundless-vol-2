#!/usr/bin/env python3
"""Build the Unova Town Map hit/selection grid for the interactive World Map.

Reads the route/marker overlay (``unova_town_map_overlay.png``, 256×168 native town-map
pixels) and assigns every overlay pixel to a World Map node:

* markers (town rings, small rings, green squares) by their pixel box,
* route lines by distance to a hand-traced polyline per route.

Output ``unova_town_map_hit.json``:

    {"w": 256, "h": 168, "ids": [...node ids...],
     "parts": [{"n": nodeIdx, "g": groupIdx, "x": px, "y": px}, ...],
     "feat": [value, runLength, ...],   # per overlay pixel: 0 = none, else part*2+1 (+1 if marker)
     "hit":  [value, runLength, ...]}   # per map pixel: 0 = none, else part+1 (dilated for touch)

A *part* is one marker or one route polyline. Parts in the same *group* light up together:
a node's primary marker + its route lines form one group; secondary markers (PWT, Dragonspiral,
Strange House, Nacrene/Accumula/Nuvema …) and the legs of SOLO_ROUTE_NODES are their own groups,
so a click only highlights what was actually clicked.
"""
from __future__ import annotations

import argparse
import json
from collections import deque
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[2]
EXTRAS = REPO / "web" / "public" / "extras"

W, H = 256, 168

# (x, y, kind) marker pixels → node. kind: city (r≈6), small (r≈4), square (box 6×6 + shadow).
MARKERS: dict[str, list[tuple[int, int, str]]] = {
    "aspertia": [(14, 153, "city")],
    "floccesy": [(33, 127, "city")],
    "floccesy-ranch": [(41, 118, "square")],
    "virbank": [(69, 127, "city"), (63, 114, "small"), (64, 138, "square")],  # + Pokéstar Studios, south landmark
    "virbank-complex": [(74, 145, "square")],
    "castelia": [(132, 130, "city"), (98, 156, "small")],  # + Liberty Garden (ferry from Castelia)
    "desert-resort": [(115, 104, "square")],
    "join-avenue": [(132, 104, "small")],
    "nimbasa": [(132, 91, "city"), (132, 67, "square")],  # + north landmark square
    "r16": [(146, 84, "square")],
    "driftveil": [(74, 91, "city"), (77, 103, "small"), (72, 77, "square")],  # + PWT, Clay Tunnel
    "r6": [(64, 71, "square")],
    "chargestone": [(42, 80, "square")],
    "mistralton": [(40, 67, "city"), (7, 30, "square")],  # + Nature Preserve (fly from Mistralton)
    "r7": [(54, 50, "square")],
    "twist-mountain": [(72, 54, "square")],
    "icirrus": [(74, 43, "city"), (66, 31, "square")],  # + Dragonspiral Tower
    "r8": [(88, 36, "square")],
    "opelucid": [(132, 43, "city")],
    "lacunosa": [(190, 43, "city")],
    "lentimas": [(187, 67, "city"), (198, 59, "square")],  # + Strange House
    "reversal-mtn": [(206, 67, "square")],
    "undella": [(224, 67, "city"), (242, 63, "square")],  # + Undella Bay / Abyssal Ruins
    "r14": [(197, 77, "square")],
    "black-city": [(190, 91, "city")],
    "r21": [(235, 53, "square")],
    "humilau": [(235, 36, "city")],
    "r22": [(208, 36, "square")],
    "r20": [(41, 138, "square")],
    "r9": [(117, 49, "square")],  # Shopping Mall Nine
    "r15": [(177, 84, "square")],  # Poké Transfer Lab
    "castelia-sewers": [(104, 117, "square"), (156, 143, "square")],  # Relic Passage + Castelia Sewers
    "victory-road": [(170, 15, "city"), (163, 24, "small"), (184, 16, "small"), (182, 6, "square")],
    "striaton": [
        (228, 118, "city"), (203, 118, "city"), (232, 138, "city"), (232, 158, "city"),
        (215, 110, "square"), (239, 118, "square"), (194, 125, "square"),
        (214, 151, "square"), (222, 151, "square"),
    ],
}

# Route lines traced from the in-game Town Map (native pixels).
ROUTES: dict[str, list[list[tuple[int, int]]]] = {
    "r19": [[(14, 153), (14, 132), (30, 128)]],
    "r20": [[(33, 127), (69, 127)]],
    "r6": [[(40, 67), (74, 91)]],
    "r7": [[(40, 67), (74, 43)]],
    "r8": [[(74, 43), (96, 42)]],
    "tubeline": [[(96, 41), (113, 41)]],
    "r9": [[(113, 42), (132, 43)]],
    "r5": [[(74, 91), (95, 91)]],
    "driftveil-bridge": [[(96, 90), (121, 90)]],
    "r4": [[(132, 91), (132, 130)]],
    "desert-resort": [[(115, 104), (132, 104)]],
    "castelia-sewers": [[(77, 103), (105, 118), (126, 128)]],  # Relic Passage (dotted)
    "twist-mountain": [[(72, 55), (72, 86)]],  # Clay Tunnel ↔ Twist Mountain (dotted)
    "r11": [[(132, 43), (150, 43)]],
    "village-bridge": [[(150, 41), (168, 41)]],
    "r12": [[(168, 43), (190, 43)]],
    "r13": [[(190, 43), (224, 67)]],
    "reversal-mtn": [[(187, 67), (224, 67)]],
    "r14": [[(190, 91), (224, 67)]],
    "r16": [[(132, 91), (150, 91)]],
    "r15": [[(150, 91), (190, 91)]],
    "r22": [[(196, 36), (235, 36)]],
    "r23": [[(184, 16), (196, 16), (196, 36)]],
    "r21": [[(235, 36), (235, 55), (224, 67)], [(235, 36), (251, 37), (252, 69), (224, 68)]],
    "victory-road": [[(132, 43), (135, 31), (158, 31), (163, 24), (170, 15), (184, 16)]],
    "striaton": [
        [(132, 130), (140, 128), (148, 125), (172, 120), (188, 118), (203, 118)],  # Skyarrow Bridge
        [(203, 118), (228, 118)],  # Route 3
        [(228, 118), (232, 138)],  # Route 2
        [(232, 138), (232, 158)],  # Route 1
        [(232, 158), (202, 158)],  # Route 17/18
    ],
}

# Legs of these nodes highlight one at a time (they span several real places)
SOLO_ROUTE_NODES = {"striaton", "victory-road"}

# Marker fill colors: flood-filled from the pin, then grown to the ring/frame (exact art, no guessing)
FILL_COLORS = {
    "city": {(33, 132, 165), (148, 148, 90)},
    "small": {(33, 132, 165), (148, 148, 90)},
    "square": {(0, 132, 66)},
}
RING_R = {"city": 6.4, "small": 4.4}  # outer ring radius from the fill centroid (measured)
SQUARE_FRAME = {(148, 198, 33), (74, 165, 49)}
ROUTE_DIST = 3.2  # px from the traced polyline that still belongs to the route
HIT_RADIUS = 5  # touch-friendly dilation around every feature (native px)
SQUARE_ZONE = 2  # landmark squares / small circles win taps this far beyond their art, even over a route


def versioned(extras: Path, rel: str) -> str:
    """`extras/<file>?v=<sha8>` so a rebuilt asset never reuses a stale browser / SW cache entry."""
    import hashlib

    name = rel.split("?", 1)[0]
    f = extras.parent / name if name.startswith("extras/") else extras / name
    if not f.exists():
        return name
    return f"{name}?v={hashlib.sha1(f.read_bytes()).hexdigest()[:8]}"


def stamp_world_map(extras: Path) -> None:
    """Re-stamp every region's bg / overlay / hit URL in world_map.json with its content hash."""
    wm_path = extras / "world_map.json"
    wm = json.loads(wm_path.read_text(encoding="utf-8"))
    for reg in wm.get("regions", {}).values():
        for key in ("bg", "overlay", "hit"):
            if reg.get(key):
                reg[key] = versioned(extras, reg[key])
    wm_path.write_text(json.dumps(wm, separators=(",", ":")), encoding="utf-8")


def _seg_dist(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    cx, cy = ax + t * dx, ay + t * dy
    return ((px - cx) ** 2 + (py - cy) ** 2) ** 0.5


def _marker_pixels(px, mx: int, my: int, kind: str, *, bw1: bool = False) -> set[tuple[int, int]]:
    """Exact pixels of one marker: flood its fill from the pin, then add the ring / square frame."""
    fill_cols = {(90, 90, 90)} if bw1 and kind != "square" else FILL_COLORS[kind]
    seed = None
    for r in range(0, 4):  # pins are hand-placed; find the nearest fill pixel
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                x, y = mx + dx, my + dy
                if 0 <= x < W and 0 <= y < H and px[x, y][3] and px[x, y][:3] in fill_cols:
                    seed = (x, y)
                    break
            if seed:
                break
        if seed:
            break
    if seed is None:
        raise SystemExit(f"no {kind} fill near ({mx},{my})")
    fill: set[tuple[int, int]] = set()
    stack = [seed]
    while stack:
        x, y = stack.pop()
        if (x, y) in fill or not (0 <= x < W and 0 <= y < H):
            continue
        if not px[x, y][3] or px[x, y][:3] not in fill_cols:
            continue
        fill.add((x, y))
        stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    out = set(fill)
    if kind == "square":
        x0 = min(x for x, _ in fill) - 1
        x1 = max(x for x, _ in fill) + 1
        y0 = min(y for _, y in fill) - 1
        y1 = max(y for _, y in fill) + 1
        for y in range(y0, y1 + 3):  # frame + 2px drop shadow
            for x in range(x0, x1 + 1):
                if 0 <= x < W and 0 <= y < H and px[x, y][3]:
                    out.add((x, y))
    else:
        cx = sum(x for x, _ in fill) / len(fill)
        cy = sum(y for _, y in fill) / len(fill)
        r = RING_R[kind]
        for y in range(int(cy - r) - 1, int(cy + r) + 3):
            for x in range(int(cx - r) - 1, int(cx + r) + 2):
                if 0 <= x < W and 0 <= y < H and px[x, y][3] and (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    out.add((x, y))
    return out


def _rle(grid: list[int]) -> list[int]:
    out: list[int] = []
    prev, n = grid[0], 0
    for v in grid:
        if v == prev:
            n += 1
        else:
            out += [prev, n]
            prev, n = v, 1
    out += [prev, n]
    return out


def dilate_hit(feat: list[int], w: int, h: int, radius: int) -> list[int]:
    """Multi-source BFS: every map pixel within `radius` of a feature resolves to its nearest part (part+1)."""
    hit = [0] * (w * h)
    dist = [-1] * (w * h)
    q: deque[int] = deque()
    for i, v in enumerate(feat):
        if v:
            hit[i] = (v - 1) // 2 + 1
            dist[i] = 0
            q.append(i)
    while q:
        i = q.popleft()
        if dist[i] >= radius:
            continue
        x, y = i % w, i // w
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h:
                j = ny * w + nx
                if dist[j] < 0:
                    dist[j] = dist[i] + 1
                    hit[j] = hit[i]
                    q.append(j)
    return hit


def chebyshev_zone(pix: set, r: int, w: int, h: int) -> set:
    """Square margin of `r` px around a pixel set (matches the square/pip shape of landmark markers)."""
    out = set()
    for x, y in pix:
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h:
                    out.add((nx, ny))
    return out


def layered_hit(feat: list[int], w: int, h: int, radius: int, zones: list[tuple[int, set]]) -> list[int]:
    """Overlapping click zones, most specific wins:
    1. a landmark marker's own zone (pip/square + margin), even on top of a route or town under it;
    2. a feature's own pixels;
    3. the nearest feature within `radius` (forgiving taps between features)."""
    hit = dilate_hit(feat, w, h, radius)
    for i, v in enumerate(feat):
        if v:
            hit[i] = (v - 1) // 2 + 1
    # Larger zones first so a smaller neighbour's zone stays on top where they meet
    for pi, zone in sorted(zones, key=lambda t: -len(t[1])):
        for x, y in zone:
            hit[y * w + x] = pi + 1
    return hit


def build(overlay: Path, node_ids: list[str], *, markers=MARKERS, routes=ROUTES,
          solo=SOLO_ROUTE_NODES, bw1: bool = False) -> dict:
    im = Image.open(overlay).convert("RGBA")
    assert im.size == (W, H), im.size
    px = im.load()
    idx = {nid: i for i, nid in enumerate(node_ids)}
    for nid in list(markers) + list(routes):
        if nid not in idx:
            raise SystemExit(f"unknown node id in town-map tables: {nid}")

    # Parts + groups. Primary group per node = first marker + all (non-solo) route lines.
    parts: list[dict] = []
    marker_px: list[tuple[int, set[tuple[int, int]]]] = []
    route_parts: list[tuple[int, list[tuple[int, int]]]] = []
    zones: list[tuple[int, set]] = []
    group_of: dict[str, int] = {}
    n_groups = 0

    def new_group() -> int:
        nonlocal n_groups
        n_groups += 1
        return n_groups - 1

    for nid in node_ids:
        marks = markers.get(nid, [])
        lines = routes.get(nid, [])
        primary = None
        for mx, my, kind in marks:
            g = new_group()
            # Landmark squares are their own, more specific highlight; the place's route lines share
            # its first town marker (or form their own group when the place is only routes + squares)
            if primary is None and (kind != "square" or not lines):
                primary = g
            pix = _marker_pixels(px, mx, my, kind, bw1=bw1)
            cx = round(sum(x for x, _ in pix) / len(pix))
            cy = round(sum(y for _, y in pix) / len(pix))
            parts.append({"n": idx[nid], "g": g, "x": cx, "y": cy})
            marker_px.append((len(parts) - 1, pix))
            if not bw1 and kind in ("square", "small"):
                zones.append((len(parts) - 1, chebyshev_zone(pix, SQUARE_ZONE, W, H)))
        for line in lines:
            if nid in solo or primary is None:
                g = new_group()
                if primary is None:
                    primary = g
            else:
                g = primary
            mid = line[len(line) // 2] if len(line) > 2 else (
                (line[0][0] + line[-1][0]) // 2, (line[0][1] + line[-1][1]) // 2)
            parts.append({"n": idx[nid], "g": g, "x": mid[0], "y": mid[1]})
            route_parts.append((len(parts) - 1, line))
        if primary is not None:
            group_of[nid] = primary

    feat = [0] * (W * H)
    for pi, pix in marker_px:
        for x, y in pix:
            feat[y * W + x] = pi * 2 + 2
    for y in range(H):
        for x in range(W):
            i = y * W + x
            if feat[i] or px[x, y][3] == 0:
                continue
            best, owner = ROUTE_DIST, None
            for pi, line in route_parts:
                for (ax, ay), (bx, by) in zip(line, line[1:]):
                    d = _seg_dist(x, y, ax, ay, bx, by)
                    if d <= best:
                        best, owner = d, pi
            if owner is not None:
                feat[i] = owner * 2 + 1

    hit = layered_hit(feat, W, H, HIT_RADIUS, zones)
    return {"w": W, "h": H, "ids": node_ids, "parts": parts, "feat": _rle(feat), "hit": _rle(hit)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--extras", default=str(EXTRAS))
    args = ap.parse_args()
    extras = Path(args.extras)
    wm = json.loads((extras / "world_map.json").read_text(encoding="utf-8"))
    ids = [n["id"] for n in wm["regions"]["unova"]["nodes"]]
    data = build(extras / "unova_town_map_overlay.png", ids)
    out = extras / "unova_town_map_hit.json"
    out.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    stamp_world_map(extras)
    owned = {data["parts"][(v - 1) // 2]["n"] for v in data["feat"][0::2] if v}
    missing = [i for k, i in enumerate(ids) if k not in owned]
    print(f"wrote {out} ({out.stat().st_size} bytes); nodes without art: {missing}")


if __name__ == "__main__":
    main()
