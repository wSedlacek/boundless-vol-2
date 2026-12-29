#!/usr/bin/env python3
"""Generate Gen 5 (BW2 Unova / Johto) style 256x168 Town Maps, overlays, and hit grids
for Connected Kanto and Sinnoh (Platinum Reforged) in the Web Strategy Guide.

Shares the exact Gen 5 renderer and in-game coordinates from `tools/unwritten/gen5_town_maps.py`
so the Web Strategy Guide and the 3DS in-game Town Map / Fly screen stay 1:1 pixel-aligned.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import ndspy.rom
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools.guide.build_town_map_hit import (  # noqa: E402
    EXTRAS,
    H,
    HIT_RADIUS,
    ROUTE_DIST,
    SQUARE_ZONE,
    W,
    _rle,
    _seg_dist,
    chebyshev_zone,
    layered_hit,
    versioned,
)
from tools.unwritten.gen5_town_maps import (  # noqa: E402
    KANTO_PLACES,
    SINNOH_PLACES,
    extract_gen5_markers,
    extract_gen5_stamps,
    render_kanto_gen5,
    render_sinnoh_gen5,
)
from tools.workspace import find_sinnoh_rom  # noqa: E402


def _build_custom_hit(overlay_path: Path, places: list[dict]) -> dict:
    """Build a World Map hit/selection grid directly from marker boxes and road polylines."""
    im = Image.open(overlay_path).convert("RGBA")
    assert im.size == (W, H), im.size
    px = im.load()

    node_ids = [p["id"] for p in places]
    parts: list[dict] = []
    marker_px: list[tuple[int, set[tuple[int, int]]]] = []
    route_parts: list[tuple[int, list[tuple[int, int]]]] = []
    zones: list[tuple[int, set[tuple[int, int]]]] = []
    n_groups = 0

    for node_idx, place in enumerate(places):
        g = n_groups
        n_groups += 1
        kind = place["kind"]
        mx, my = place["pt"]
        if kind in ("city", "small", "square"):
            rx = 6 if kind == "city" else (4 if kind == "small" else 3)
            ry_top = rx
            ry_bot = rx + 1
            pix: set[tuple[int, int]] = set()
            for y in range(max(0, my - ry_top), min(H, my + ry_bot + 1)):
                for x in range(max(0, mx - rx), min(W, mx + rx + 1)):
                    if px[x, y][3] > 0:
                        pix.add((x, y))
            if not pix:
                pix.add((mx, my))
            parts.append({"n": node_idx, "g": g, "x": mx, "y": my})
            pi = len(parts) - 1
            marker_px.append((pi, pix))
            zones.append((pi, chebyshev_zone(pix, SQUARE_ZONE, W, H)))
        lines = list(place.get("roads", []))
        if "road" in place:
            lines.append(place["road"])
        for line in lines:
            parts.append({"n": node_idx, "g": g, "x": mx, "y": my})
            route_parts.append((len(parts) - 1, line))

    feat = [0] * (W * H)
    for pi, pix in marker_px:
        for x, y in pix:
            feat[y * W + x] = pi * 2 + 2
    for y in range(H):
        for x in range(W):
            i = y * W + x
            if feat[i] or px[x, y][3] == 0:
                continue
            best, owner = ROUTE_DIST + 1.0, None
            for pi, line in route_parts:
                for (ax, ay), (bx, by) in zip(line, line[1:]):
                    d = _seg_dist(x, y, ax, ay, bx, by)
                    if d <= best:
                        best, owner = d, pi
            if owner is not None:
                feat[i] = owner * 2 + 1

    # Verify 100% of overlay pixels and 100% of nodes are connected to clickable features
    unowned = [(x, y) for y in range(H) for x in range(W) if px[x, y][3] > 0 and feat[y * W + x] == 0]
    if unowned:
        raise ValueError(f"{overlay_path.name}: {len(unowned)} unowned overlay pixels (first: {unowned[:5]})")
    owned_nodes = {parts[(v - 1) // 2]["n"] for v in feat if v}
    missing_nodes = [node_ids[i] for i in range(len(node_ids)) if i not in owned_nodes]
    if missing_nodes:
        raise ValueError(f"{overlay_path.name}: nodes without owned pixels: {missing_nodes}")

    hit = layered_hit(feat, W, H, HIT_RADIUS, zones)
    return {"w": W, "h": H, "ids": node_ids, "parts": parts, "feat": _rle(feat), "hit": _rle(hit)}


def _export_region(
    extras: Path,
    slug: str,
    bg: Image.Image,
    ov: Image.Image,
    places: list[dict],
) -> dict:
    bg_path = extras / f"{slug}_town_map.png"
    bg.convert("RGB").save(bg_path, optimize=True)

    ov_path = extras / f"{slug}_town_map_overlay.png"
    ov.save(ov_path, optimize=True)

    hit = _build_custom_hit(ov_path, places)
    hit_path = extras / f"{slug}_town_map_hit.json"
    hit_path.write_text(json.dumps(hit, separators=(",", ":")), encoding="utf-8")

    return {
        "bg": versioned(extras, f"extras/{slug}_town_map.png"),
        "overlay": versioned(extras, f"extras/{slug}_town_map_overlay.png"),
        "hit": versioned(extras, f"extras/{slug}_town_map_hit.json"),
        "nodes": [
            {
                "id": p["id"],
                "name": p["name"],
                "kind": "city" if p["kind"] in ("city", "small") else p["kind"],
                "chapter": p["chapter"],
                "x": p["pt"][0],
                "y": p["pt"][1],
                "areas": p["areas"],
            }
            for p in places
        ],
    }


def main() -> None:
    stamps = extract_gen5_stamps(EXTRAS)
    markers = extract_gen5_markers(EXTRAS)

    kanto_bg, kanto_ov = render_kanto_gen5(extras=EXTRAS, stamps=stamps, markers=markers)
    kanto = _export_region(EXTRAS, "kanto", kanto_bg, kanto_ov, KANTO_PLACES)

    plat_path = find_sinnoh_rom()
    if not plat_path:
        raise FileNotFoundError("Platinum Reforged ROM not found")
    plat = ndspy.rom.NintendoDSRom.fromFile(str(plat_path))
    sinnoh_bg, sinnoh_ov = render_sinnoh_gen5(
        plat.getFileByName("graphic/tmap_gra.narc"),
        extras=EXTRAS,
        stamps=stamps,
        markers=markers,
    )
    sinnoh = _export_region(EXTRAS, "sinnoh", sinnoh_bg, sinnoh_ov, SINNOH_PLACES)

    out_path = REPO / "web" / "src" / "lib" / "unwritten-regional-maps.json"
    out_path.write_text(
        json.dumps({"kanto": kanto, "sinnoh": sinnoh}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote Gen 5 Kanto ({len(kanto['nodes'])} nodes) and Sinnoh ({len(sinnoh['nodes'])} nodes) Town Maps!")


if __name__ == "__main__":
    main()
