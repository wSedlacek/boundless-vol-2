#!/usr/bin/env python3
"""Export the eastern half of Boundless's dual-region Town Map (a/0/8/4)."""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

import ndspy.narc
import ndspy.rom
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools.guide.build_town_map_hit import EXTRAS, H, W, build, stamp_world_map  # noqa: E402

MARKERS = {
    "new-bark": [(182, 129, "city")],
    "cherrygrove": [(145, 129, "city")],
    "violet": [(119, 89, "city")],
    "azalea": [(101, 149, "city")],
    "goldenrod": [(92, 114, "city")],
    "olivine": [(65, 89, "city")],
    "cianwood": [(38, 119, "city")],
    "ecruteak": [(101, 59, "city")],
    "mahogany": [(137, 59, "city")],
    "blackthorn": [(173, 59, "city")],
    "lake-rage": [(137, 24, "small")],
    "safari-gate": [(20, 94, "small")],
    "national-park": [(92, 89, "small")],
    "indigo": [(245, 69, "small")],
    "j-victory-road": [(245, 89, "small")],
    "mt-silver": [(217, 89, "small")],
    "ruins-alph": [(110, 99, "square")],
    "sprout-tower": [(131, 79, "square")],
    "slowpoke-well": [(110, 149, "square")],
    "lighthouse": [(77, 89, "square")],
    "burned-tower": [(92, 47, "square")],
    "bell-tower": [(102, 47, "square")],
    "dragons-den": [(185, 49, "square")],
    "dark-cave": [(146, 89, "square"), (164, 109, "square")],
    "dark-cave-north": [(173, 72, "square")],
    "union-cave": [(119, 139, "square")],
    "ilex": [(92, 149, "square")],
    "whirl-islands": [(56, 119, "square")],
    "mt-mortar": [(119, 59, "square")],
    "tohjo-falls": [(200, 129, "square")],
    "j-r38": [(56, 74, "small")],
}

ROUTES = {
    "j-r29": [[(145, 129), (182, 129)]],
    "j-r30": [[(145, 89), (145, 129)]],
    "j-r31": [[(119, 89), (145, 89)]],
    "j-r32": [[(119, 89), (119, 139)]],
    "j-r33": [[(119, 139), (119, 149), (101, 149)]],
    "j-r34": [[(92, 114), (92, 149)]],
    "j-r35": [[(92, 89), (92, 114)]],
    "j-r36": [[(92, 89), (119, 89)], [(101, 59), (101, 89)]],
    "j-r38": [[(101, 59), (65, 59), (65, 89)]],
    "j-r40": [[(56, 82), (56, 119), (38, 119)]],
    "j-r42": [[(101, 59), (137, 59)]],
    "j-r43": [[(137, 24), (137, 59)]],
    "j-r44": [[(137, 59), (173, 59)]],
    "j-r45": [[(173, 59), (173, 109), (164, 109), (164, 129)]],
    "j-r27": [[(182, 129), (245, 129)]],
    "j-r26": [[(245, 89), (245, 129)]],
    "j-r28": [[(217, 89), (245, 89)]],
    "cianwood": [[(20, 94), (20, 119), (38, 119)]],
    "ruins-alph": [[(110, 99), (119, 99)]],
}

JOHTO_PINS = {key: marks[0][:2] for key, marks in MARKERS.items()}
for key, lines in ROUTES.items():
    (x1, y1), (x2, y2) = lines[0][:2]
    JOHTO_PINS.setdefault(key, ((x1 + x2) // 2, (y1 + y2) // 2))
JOHTO_PINS.update({"j-r42": (110, 59), "j-r38": (82, 59), "j-r33": (119, 147)})


def pin_region(region: dict) -> None:
    region["width"], region["height"] = 1000, round(1000 * H / W)
    for node in region["nodes"]:
        x, y = JOHTO_PINS[node["id"]]
        node["x"] = round((x + 0.5) / W * region["width"])
        node["y"] = round((y + 0.5) / H * region["height"])


def palette(raw: bytes) -> list[int]:
    channels = ((color >> shift) & 31 for color, in struct.iter_unpack("<H", raw) for shift in (0, 5, 10))
    return [(v << 3) | (v >> 2) for v in channels]


def export_johto(rom: ndspy.rom.NintendoDSRom, extras: Path, region: dict) -> None:
    colors, graphics, bitmap, screen = ndspy.narc.NARC(rom.getFileByName("a/0/8/4")).files[21:25]
    # BG3 is a raw indexed bitmap. BG2 uses a 64-tile-wide extended screen, not DS screen blocks.
    terrain = Image.frombytes("P", (512, 256), bytes(bitmap[512:]))
    terrain.putpalette(palette(bitmap[:512]))
    terrain.crop((W, 0, 2 * W, H)).save(extras / "johto_town_map.png", optimize=True)

    tiles = graphics[graphics.index(b"RAHC") + 32:]
    overlay = Image.new("P", (W, H))
    start = colors.index(b"TTLP") + 24
    overlay.putpalette(palette(colors[start:start + 512]))
    for y in range(H // 8):
        for x in range(W // 8):
            entry, = struct.unpack_from("<H", screen, 2 * (64 * y + 32 + x))
            if entry >> 12:
                raise ValueError("Unexpected Johto overlay palette bank")
            offset = (entry & 1023) * 64
            tile = Image.frombytes("P", (8, 8), bytes(tiles[offset:offset + 64]))
            if entry & 1024:
                tile = tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            if entry & 2048:
                tile = tile.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            overlay.paste(tile, (8 * x, 8 * y))
    path = extras / "johto_town_map_overlay.png"
    overlay.save(path, transparency=0, optimize=True)
    ids = [node["id"] for node in region["nodes"]]
    grid = build(path, ids, markers=MARKERS, routes=ROUTES, solo=set(), bw1=True)
    (extras / "johto_town_map_hit.json").write_text(json.dumps(grid, separators=(",", ":")), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", type=Path, default=REPO / "build/nds/unwritten_base.nds")
    parser.add_argument("--extras", type=Path, default=EXTRAS)
    args = parser.parse_args()
    path = args.extras / "world_map.json"
    world = json.loads(path.read_text(encoding="utf-8"))
    region = world["regions"]["johto"]
    pin_region(region)
    export_johto(ndspy.rom.NintendoDSRom.fromFile(str(args.rom)), args.extras, region)
    path.write_text(json.dumps(world, separators=(",", ":")), encoding="utf-8")
    stamp_world_map(args.extras)


if __name__ == "__main__":
    main()
