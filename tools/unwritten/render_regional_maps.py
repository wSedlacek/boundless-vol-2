#!/usr/bin/env python3
"""Render authentic 3D Nitro overworld & interior maps for Kanto and Sinnoh
into `web/public/maps/kanto_<id>.webp` and `web/public/maps/sinnoh_<id>.webp`
using `build/nds/nds_map_render`, and emit exact camera projection bounds to
`data/unwritten/kanto_map_bounds.json` and `data/unwritten/sinnoh_map_bounds.json`.

Sources:
  - Kanto: `roms/heartfelt_gold_v1.0.15.nds` via `tools/unwritten/kanto_region.py`
  - Sinnoh: `build/sinnoh/maps.zip` (staged from Platinum Reforged via `import_sinnoh_maps.py`)
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import struct
import subprocess
import sys
import tempfile
import threading
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402

from tools.guide.export_web_data import DEFAULT_SNAPSHOT, _write_snapshot_zip  # noqa: E402
from tools.guide.render_all_maps import parse_ab_props  # noqa: E402
from tools.unwritten import hgss_to_bw2_map as hg  # noqa: E402
from tools.unwritten import kanto_region as kr
from tools.unwritten import sinnoh_canalave as canalave  # noqa: E402

RENDERER = ROOT / "build" / "nds" / "nds_map_render"
OUT_DIR = ROOT / "web" / "public" / "maps"
META_PATH = ROOT / "web" / "src" / "generated" / "meta.json"
KANTO_BOUNDS_OUT = ROOT / "data" / "unwritten" / "kanto_map_bounds.json"
SINNOH_BOUNDS_OUT = ROOT / "data" / "unwritten" / "sinnoh_map_bounds.json"
SINNOH_ZIP = ROOT / "build" / "sinnoh" / "maps.zip"

PROP_OFFSETS = {b"WB": (12, 16), b"GC": (16, 20), b"NG": (8, 12), b"RD": (12, 16)}

# Kanto interiors/dungeons/Gyms rendered alongside all 39 OUTDOORS maps.
KANTO_INTERIOR_MAPS: tuple[int, ...] = (
    # Dungeons & Sanctuaries
    147,  # Viridian Forest
    106,  # Diglett's Cave
    107,  # Mt. Moon 1F
    448,  # Mt. Moon B1F
    449,  # Mt. Moon Square
    513,  # Mt. Moon Square (Clefairy Clearing)
    108,  # Rock Tunnel 1F
    452,  # Rock Tunnel B1F
    146,  # Seafoam Islands 1F
    453,  # Seafoam Islands B1F
    454,  # Seafoam Islands B2F
    455,  # Seafoam Islands B3F
    456,  # Seafoam Islands B4F (Articuno)
    145,  # Cerulean Cave 1F
    450,  # Cerulean Cave 2F
    451,  # Cerulean Cave B1F (Mewtwo)
    109,  # Pal Park (Fuchsia Sanctuary)
    # Story & Key Landmarks
    467,  # Power Plant
    402,  # Silph Co. 1F
    398,  # Fighting Dojo
    505,  # Oak's Lab
    404,  # Magnet Train Station (Saffron)
    307,  # S.S. Aqua (Vermilion Pier)
    # All 8 Kanto Gyms
    473,  # Pewter Gym (Brock)
    427,  # Cerulean Gym (Misty)
    365,  # Vermilion Gym (Lt. Surge)
    395,  # Celadon Gym (Erika)
    480,  # Fuchsia Gym (Janine)
    410,  # Saffron Gym (Sabrina)
    457,  # Seafoam Gym (Blaine)
    496,  # Viridian Gym (Blue)
)

# Sinnoh zones to render (overworld towns/routes + dungeons/caves/Gyms/story interiors).
SINNOH_ZONES: tuple[int, ...] = (
    # Towns, Cities & Hubs (Matrix 0)
    411,  # Twinleaf Town
    418,  # Sandgem Town
    3,    # Jubilife City
    45,   # Oreburgh City
    426,  # Floaroma Town
    65,   # Eterna City
    86,   # Hearthome City
    433,  # Solaceon Town
    132,  # Veilstone City
    120,  # Pastoria City
    442,  # Celestic Town
    33,   # Canalave City
    165,  # Snowpoint City
    150,  # Sunyshore City
    172,  # Pokémon League
    188,  # Fight Area
    450,  # Survival Area
    457,  # Resort Area
    # Routes (Matrix 0)
    342,  # Route 201
    343,  # Route 202
    344,  # Route 203
    345,  # Route 204 (South)
    346,  # Route 204 (North)
    347,  # Route 205 (South)
    349,  # Route 205 (North)
    350,  # Route 206 (Cycling Road)
    353,  # Route 207
    354,  # Route 208
    356,  # Route 209
    362,  # Route 210 (South)
    363,  # Route 210 (North / Fog)
    365,  # Route 211 (West)
    366,  # Route 211 (East)
    367,  # Route 212 (North)
    371,  # Route 212 (South)
    373,  # Route 213
    380,  # Route 214
    382,  # Route 215
    383,  # Route 216
    385,  # Route 217
    388,  # Route 218
    391,  # Route 219
    467,  # Route 220
    392,  # Route 221
    395,  # Route 222
    468,  # Route 223
    399,  # Route 224
    400,  # Route 225
    469,  # Route 226
    403,  # Route 227
    406,  # Route 228
    407,  # Route 229
    471,  # Route 230
    # Lakefronts & Lakes
    334,  # Verity Lakefront
    311,  # Lake Verity
    336,  # Valor Lakefront
    315,  # Lake Valor
    340,  # Acuity Lakefront
    318,  # Lake Acuity
    # Early Dungeons & Landmarks
    29,   # Trainers' School
    258,  # Oreburgh Gate 1F
    259,  # Oreburgh Gate B1F
    198,  # Oreburgh Mine B1F
    199,  # Oreburgh Mine B2F
    254,  # Ravaged Path
    256,  # Floaroma Meadow
    200,  # Valley Windworks (Exterior)
    201,  # Valley Windworks (Interior)
    202,  # Eterna Forest (Exterior)
    203,  # Eterna Forest (Interior)
    295,  # Old Chateau 1F
    297,  # Old Chateau 2F
    72,   # T.G. Eterna Bldg 1F
    73,   # T.G. Eterna Bldg 2F
    74,   # T.G. Eterna Bldg 3F
    75,   # T.G. Eterna Bldg 4F
    284,  # Wayward Cave 1F
    285,  # Wayward Cave B1F (Secret Gible)
    253,  # Amity Square
    # Mid-Game Dungeons & Landmarks
    357,  # Lost Tower 1F
    358,  # Lost Tower 2F
    359,  # Lost Tower 3F
    360,  # Lost Tower 4F
    361,  # Lost Tower 5F
    225,  # Solaceon Ruins (Entrance)
    231,  # Solaceon Ruins (Treasure Room)
    286,  # Ruin Maniac Cave
    513,  # Maniac Tunnel
    504,  # Great Marsh (Area 1 / Full Marsh)
    287,  # Trophy Garden
    369,  # Pokémon Mansion (Hall)
    370,  # Pokémon Mansion (Office)
    492,  # Café (Route 210)
    204,  # Fuego Ironworks (Exterior)
    205,  # Fuego Ironworks (Interior)
    288,  # Iron Island (Exterior)
    289,  # Iron Island (1F)
    290,  # Iron Island (B1F Left)
    291,  # Iron Island (B1F Right)
    292,  # Iron Island (B2F Right)
    293,  # Iron Island (B2F Left / Riley)
    294,  # Iron Island (B3F)
    # Galactic HQ, Mt. Coronet, Spear Pillar & Distortion World
    305,  # Galactic HQ 1F
    306,  # Galactic HQ 2F
    307,  # Galactic HQ 3F
    308,  # Galactic HQ 4F
    310,  # Galactic HQ B2F
    497,  # Galactic Warehouse
    207,  # Mt. Coronet (South 1F)
    208,  # Mt. Coronet (2F)
    209,  # Mt. Coronet (3F)
    210,  # Mt. Coronet (Snow Slope South)
    211,  # Mt. Coronet (Snow Slope North)
    212,  # Mt. Coronet (4F)
    213,  # Mt. Coronet (5F)
    214,  # Mt. Coronet (6F)
    215,  # Mt. Coronet (7F)
    216,  # Mt. Coronet (Tunnel Room)
    217,  # Mt. Coronet (B1F)
    218,  # Mt. Coronet (North 1F)
    219,  # Mt. Coronet (Waterfall Cave)
    220,  # Spear Pillar
    570,  # Distortion World (Entry)
    573,  # Distortion World (Platforms 1)
    575,  # Distortion World (Platforms 2)
    579,  # Distortion World (Giratina Core)
    # Victory Road, Postgame & Legendary Sites
    244,  # Victory Road 1F
    245,  # Victory Road 2F
    246,  # Victory Road B1F
    247,  # Victory Road (Marley Escort)
    267,  # Sendoff Spring
    271,  # Turnback Cave (Entry)
    273,  # Turnback Cave (Giratina Chamber)
    322,  # Battle Park (Frontier)
    262,  # Stark Mountain (Exterior)
    263,  # Stark Mountain (Entrance)
    264,  # Stark Mountain (Main Cavern / Buck)
    278,  # Snowpoint Temple 1F
    279,  # Snowpoint Temple B1F
    280,  # Snowpoint Temple B2F
    281,  # Snowpoint Temple B3F
    282,  # Snowpoint Temple B4F
    283,  # Snowpoint Temple B5F (Regigigas)
    261,  # Fullmoon Island (Cresselia)
    321,  # Newmoon Island (Darkrai)
    274,  # Flower Paradise (Shaymin)
    510,  # Hall of Origin (Arceus)
    # All 8 Sinnoh Gyms
    47,   # Oreburgh Gym (Roark)
    67,   # Eterna Gym (Gardenia)
    88, 89, 90, 91,  # Hearthome entrance, clue rooms and Fantina
    133,  # Veilstone Gym (Maylene)
    122,  # Pastoria Gym (Crasher Wake)
    *canalave.FLOORS,
    167,  # Snowpoint Gym (Candice)
    154,  # Sunyshore Gym Room 1
    155,  # Sunyshore Gym Room 2
    156,  # Sunyshore Gym Room 3 (Volkner)
)


def _trim_image(
    im: Image.Image, bg: tuple[int, int, int], *, trim_white: bool = False
) -> tuple[Image.Image, int, int]:
    """Auto-trim solid dark/navy void margins cleanly, returning (cropped_im, crop_x0, crop_y0)."""
    pxs = im.load()
    w, h = im.size
    x0, y0, x1, y1 = w, h, 0, 0
    for yy in range(h):
        for xx in range(w):
            r, g, b = pxs[xx, yy]
            is_bg = abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) <= 10
            is_black = r <= 6 and g <= 6 and b <= 6
            is_navy_void = r <= 4 and g <= 6 and b <= 56
            is_white_void = trim_white and r >= 240 and g >= 240 and b >= 240
            if not is_bg and not is_black and not is_navy_void and not is_white_void:
                if xx < x0:
                    x0 = xx
                if yy < y0:
                    y0 = yy
                if xx > x1:
                    x1 = xx
                if yy > y1:
                    y1 = yy
    if x1 > x0 + 32 and y1 > y0 + 32:
        pad = 12
        cx0 = max(0, x0 - pad)
        cy0 = max(0, y0 - pad)
        return im.crop((cx0, cy0, min(w, x1 + pad), min(h, y1 + pad))), cx0, cy0
    return im, 0, 0


def render_kanto(workers: int, only: set[str]) -> dict[str, dict]:
    src = kr.sources()
    if src is None:
        raise FileNotFoundError("Heartfelt Gold 1.0.15 ROM not found in roms/")
    print(f"[kanto-maps] Loading Heartfelt Gold ROM {src}...", flush=True)
    ref = kr.Reference(src)

    # Preload matrix 0 outdoor chunks across all Kanto banks + immediate neighbors.
    raw_m0 = ref.matrices[0]
    m0_w, m0_h, m0_has_hdr, m0_has_hgt, m0_nlen = raw_m0[:5]
    m0_start = 5 + m0_nlen + m0_w * m0_h * (m0_has_hdr * 2 + m0_has_hgt)
    m0_cids = struct.unpack_from(f"<{m0_w * m0_h}H", raw_m0, m0_start)
    m0_hdrs = struct.unpack_from(f"<{m0_w * m0_h}H", raw_m0, 5 + m0_nlen) if m0_has_hdr else None

    outdoor_by_zone: dict[int, list[tuple[int, int]]] = defaultdict(list)
    for idx, cid in enumerate(m0_cids):
        if cid == 65535 or m0_hdrs is None:
            continue
        zi = m0_hdrs[idx]
        if zi in kr.OUTDOORS:
            outdoor_by_zone[zi].append((idx % m0_w, idx // m0_w))

    # Cache parsed HGSS chunks, textures, and prop bundles.
    bank_tex_cache: dict[int, bytes] = {}
    outdoor_banks = sorted({ref.header(i)[1] for i in kr.OUTDOORS})
    for bank in outdoor_banks:
        _, tex, _ = ref.outdoor(bank)
        bank_tex_cache[bank] = bytes(tex)

    prop_model_cache: dict[tuple[int, tuple[int, ...]], tuple[dict[int, bytes], bytes]] = {}
    prop_lock = threading.Lock()

    def get_prop_pack(field: int, mids: tuple[int, ...]) -> tuple[dict[int, bytes], bytes]:
        key = (field, mids)
        with prop_lock:
            cached = prop_model_cache.get(key)
        if cached is not None:
            return cached
        ab_blob, tex_blob = kr.props(ref.props[field], mids)
        val = (parse_ab_props(ab_blob), bytes(tex_blob))
        with prop_lock:
            prop_model_cache[key] = val
        return val

    def parse_hgss_chunk(cid: int, map_id: int) -> tuple[bytes, list]:
        d = bytes(ref.models[cid])
        p, b, t, k = struct.unpack_from("<4I", d)
        off = len(d) - k - t
        model = hg.strip_bmd0_tex0(d[off : off + t])
        if ref.header(map_id)[3] == 301:
            model = hg.shift_bmd0_y(model, -192)
        blds = hg.parse_hgss_bld(d[off - b : off])
        return model, blds

    jobs: list[dict] = []

    # 1. All 39 outdoor Kanto maps
    for map_id in sorted(kr.OUTDOORS):
        slug = f"kanto_{map_id}"
        if only and slug not in only:
            continue
        own = outdoor_by_zone.get(map_id, [])
        if not own:
            print(f"[kanto-maps] SKIP outdoor {slug}: no matrix 0 chunks")
            continue
        min_cx = min(x for x, _ in own)
        max_cx = max(x for x, _ in own)
        min_cz = min(z for _, z in own)
        max_cz = max(z for _, z in own)
        own_bank = ref.header(map_id)[1]

        # Collect own + 1-ring neighbors from matrix 0 (for lush connected edges)
        render_cells: list[tuple[int, int, int, int, int]] = []
        neighbor_banks: set[int] = {own_bank}
        for cz in range(max(0, min_cz - 1), min(m0_h - 1, max_cz + 1) + 1):
            for cx in range(max(0, min_cx - 1), min(m0_w - 1, max_cx + 1) + 1):
                idx = cz * m0_w + cx
                cid = m0_cids[idx]
                if cid == 65535:
                    continue
                nzi = m0_hdrs[idx] if m0_hdrs is not None else map_id
                nbank = ref.header(nzi)[1] if nzi < len(ref.headers) else own_bank
                if nbank not in bank_tex_cache and nbank < len(ref.textures):
                    bank_tex_cache[nbank] = bytes(ref.textures[nbank])
                if nbank in bank_tex_cache:
                    neighbor_banks.add(nbank)
                render_cells.append((cx, cz, cid, nzi, nbank))

        w_min_x = min_cx * 512.0 - 256.0
        w_max_x = (max_cx + 1) * 512.0 - 256.0
        w_min_z = min_cz * 512.0 - 256.0
        w_max_z = (max_cz + 1) * 512.0 - 256.0
        span_x = max(512.0, w_max_x - w_min_x)
        span_z = max(512.0, w_max_z - w_min_z)
        max_px = 860 if max(span_x, span_z) > 1024.0 else 720
        scale = max_px / max(span_x, span_z)
        img_w = max(280, int(round(span_x * scale)))
        img_h = max(280, int(round(span_z * scale)))
        jobs.append(
            {
                "slug": slug,
                "map_id": map_id,
                "outdoor": True,
                "field": 1,
                "w": img_w,
                "h": img_h,
                "w_min_x": w_min_x,
                "w_min_z": w_min_z,
                "scale": scale,
                "tilt": 0.35,
                "tex_blobs": [bank_tex_cache[own_bank]]
                + [bank_tex_cache[b] for b in sorted(neighbor_banks) if b != own_bank and b in bank_tex_cache],
                "cells": render_cells,
            }
        )

    # 2. All curated indoor/dungeon/Gym Kanto maps
    for map_id in KANTO_INTERIOR_MAPS:
        slug = f"kanto_{map_id}"
        if only and slug not in only:
            continue
        chunks, tex_blob, field = ref.indoor(map_id)
        if not chunks:
            print(f"[kanto-maps] SKIP indoor {slug}: no chunks")
            continue
        xs = [x for x, _ in chunks]
        zs = [z for _, z in chunks]
        min_cx, max_cx = min(xs), max(xs)
        min_cz, max_cz = min(zs), max(zs)
        w_min_x = min_cx * 512.0 - 256.0
        w_max_x = (max_cx + 1) * 512.0 - 256.0
        w_min_z = min_cz * 512.0 - 256.0
        w_max_z = (max_cz + 1) * 512.0 - 256.0
        span_x = max(512.0, w_max_x - w_min_x)
        span_z = max(512.0, w_max_z - w_min_z)
        max_px = 760 if max(span_x, span_z) > 1024.0 else 660
        scale = max_px / max(span_x, span_z)
        img_w = max(260, int(round(span_x * scale)))
        img_h = max(260, int(round(span_z * scale)))
        jobs.append(
            {
                "slug": slug,
                "map_id": map_id,
                "outdoor": False,
                "field": field,
                "w": img_w,
                "h": img_h,
                "w_min_x": w_min_x,
                "w_min_z": w_min_z,
                "scale": scale,
                "tilt": 0.35,
                "tex_blobs": [bytes(tex_blob)],
                "indoor_chunks": chunks,
            }
        )

    def run_kanto_job(job: dict) -> tuple[str, dict | None]:
        slug = job["slug"]
        bg = (12, 16, 22)
        with tempfile.TemporaryDirectory() as td:
            out_png = Path(td) / f"{slug}.png"
            cmd = [
                str(RENDERER),
                str(out_png),
                str(job["w"]),
                str(job["h"]),
                f"{job['w_min_x']:.2f}",
                f"{job['w_min_z']:.2f}",
                f"{job['scale']:.5f}",
                f"{job['tilt']:.4f}",
                "-bg",
                str(bg[0]),
                str(bg[1]),
                str(bg[2]),
            ]
            for ti, tb in enumerate(job["tex_blobs"]):
                if len(tb) >= 16:
                    tp = os.path.join(td, f"t_{ti}.btx")
                    Path(tp).write_bytes(tb)
                    cmd += ["-t", tp]

            prop_placements: list[tuple[int, float, float, float, float]] = []
            if job["outdoor"]:
                for idx, (cx, cz, cid, nzi, _nbank) in enumerate(job["cells"]):
                    model, blds = parse_hgss_chunk(cid, nzi)
                    if len(model) < 16 or model[:4] != b"BMD0":
                        continue
                    mf = os.path.join(td, f"c_{idx}.bmd")
                    Path(mf).write_bytes(model)
                    wx, wz = cx * 512.0, cz * 512.0
                    cmd += ["-m", mf, f"{wx:.1f}", "0.0", f"{wz:.1f}", "0"]
                    for r in blds:
                        p = hg.hgss_bld_to_bw2_prop(r, r.model_id)
                        prop_placements.append(
                            (
                                r.model_id,
                                wx + p["x"] / 4096.0,
                                p["y"] / 4096.0,
                                wz - p["z"] / 4096.0,
                                p["rotation_y"] * 360.0 / 65536.0,
                            )
                        )
            else:
                for idx, ((cx, cz), chunk) in enumerate(job["indoor_chunks"].items()):
                    model = hg.strip_bmd0_tex0(chunk.model)
                    if ref.header(job["map_id"])[3] == 301:
                        model = hg.shift_bmd0_y(model, -192)
                    if len(model) < 16 or model[:4] != b"BMD0":
                        continue
                    mf = os.path.join(td, f"c_{idx}.bmd")
                    Path(mf).write_bytes(model)
                    wx, wz = cx * 512.0, cz * 512.0
                    cmd += ["-m", mf, f"{wx:.1f}", "0.0", f"{wz:.1f}", "0"]
                    for r in hg.parse_hgss_bld(chunk.buildings):
                        p = hg.hgss_bld_to_bw2_prop(r, r.model_id)
                        prop_placements.append(
                            (
                                r.model_id,
                                wx + p["x"] / 4096.0,
                                p["y"] / 4096.0,
                                wz - p["z"] / 4096.0,
                                p["rotation_y"] * 360.0 / 65536.0,
                            )
                        )

            if prop_placements:
                mids = tuple(sorted({p[0] for p in prop_placements}))
                pmap, ptex = get_prop_pack(job["field"], mids)
                if len(ptex) >= 16:
                    ptp = os.path.join(td, "ptex.btx")
                    Path(ptp).write_bytes(ptex)
                    cmd += ["-b", ptp]
                pfiles = {}
                for mid, mbytes in pmap.items():
                    pf = os.path.join(td, f"p_{mid}.bmd")
                    Path(pf).write_bytes(mbytes)
                    pfiles[mid] = pf
                for mid, px, py, pz, deg in prop_placements:
                    if mid in pfiles:
                        cmd += ["-m", pfiles[mid], f"{px:.2f}", f"{py:.2f}", f"{pz:.2f}", f"{deg:.2f}"]

            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0 or not out_png.is_file():
                print(f"[kanto-maps] FAIL {slug}: rc={res.returncode} err={res.stderr[:200]}", flush=True)
                return slug, None

            im = Image.open(out_png).convert("RGB")
            crop_x0 = 0
            crop_y0 = 0
            if not job["outdoor"]:
                im, crop_x0, crop_y0 = _trim_image(im, bg, trim_white=(job["zid"] == 570))
            out_webp = OUT_DIR / f"{slug}.webp"
            im.save(out_webp, "WEBP", quality=82, method=5)
            return slug, {
                "mapId": job["map_id"],
                "w": im.size[0],
                "h": im.size[1],
                "wMinX": round(job["w_min_x"], 4),
                "wMinZ": round(job["w_min_z"], 4),
                "scale": round(job["scale"], 6),
                "tilt": job["tilt"],
                "cropX": crop_x0,
                "cropY": crop_y0,
            }

    bounds_out: dict[str, dict] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for slug, info in ex.map(run_kanto_job, jobs):
            if info is not None:
                bounds_out[slug] = info
    print(f"[kanto-maps] Rendered {len(bounds_out)}/{len(jobs)} Kanto 3D maps.", flush=True)
    return bounds_out


def _canalave_chunks(archive: zipfile.ZipFile) -> dict[int, bytes]:
    from tools.unwritten import sinnoh

    data = json.loads(archive.read("manifest.json"))
    data["tree_locations"] = sinnoh.sinnoh_honey.locations(archive, data)
    lands, matrices, locations = sinnoh.convert_field(archive, data, 0)
    sinnoh.bind_return_rooms(data)
    sinnoh.pastoria.water_maps(archive, data, lands, matrices, locations, 0)
    canalave.floor_maps(archive, data, lands, matrices, locations, 0)
    return {zone: lands[locations[data["zones"][zone]["matrix"]][3][0]] for zone in canalave.FLOORS}


def render_sinnoh(workers: int, only: set[str]) -> dict[str, dict]:
    if not SINNOH_ZIP.is_file():
        raise FileNotFoundError(
            f"Missing {SINNOH_ZIP}. Run `.venv/bin/python -m tools.unwritten.import_sinnoh_maps <rom>` first."
        )
    print(f"[sinnoh-maps] Loading {SINNOH_ZIP}...", flush=True)
    zf = zipfile.ZipFile(SINNOH_ZIP, "r")
    mf = json.loads(zf.read("manifest.json"))
    zones = mf["zones"]
    areas = mf["areas"]
    matrices_meta = mf["matrices"]
    names_set = set(zf.namelist())

    # Pre-read all matrices, terrain textures, and prop bundles into memory for lock-free workers.
    mat_parsed: dict[int, tuple[int, int, tuple[int, ...], tuple[int, ...] | None, list[int] | None]] = {}
    for mid, meta in enumerate(matrices_meta):
        raw = zf.read(f"matrix/{mid}.bin")
        has_z, _, w, h = struct.unpack_from("<4H", raw)
        n = w * h
        cids = struct.unpack_from(f"<{n}I", raw, 8)
        zids = struct.unpack_from(f"<{n}I", raw, 8 + 4 * n) if has_z else None
        mat_parsed[mid] = (w, h, cids, zids, meta.get("heights"))

    terrain_tex: dict[int, bytes] = {}
    prop_tex: dict[int, bytes] = {}
    area_prop_models: dict[int, dict[int, bytes]] = {}
    for aid, a in enumerate(areas):
        mb = int(a["map_bank"])
        pb = int(a["prop_bank"])
        if mb not in terrain_tex and f"terrain/{mb}.nsbtx" in names_set:
            terrain_tex[mb] = zf.read(f"terrain/{mb}.nsbtx")
        if pb not in prop_tex and f"props/{pb}.nsbtx" in names_set:
            prop_tex[pb] = zf.read(f"props/{pb}.nsbtx")
        if f"areas/{aid}.ab" in names_set:
            area_prop_models[aid] = parse_ab_props(zf.read(f"areas/{aid}.ab"))

    land_cache: dict[int, bytes] = {}

    def get_land(cid: int) -> bytes:
        if cid not in land_cache:
            land_cache[cid] = zf.read(f"land/{cid}.wb")
        return land_cache[cid]

    jobs: list[dict] = []
    floors = _canalave_chunks(zf) if not only or any(f"sinnoh_{z}" in only for z in canalave.FLOORS) else {}
    for zid in SINNOH_ZONES:
        slug = f"sinnoh_{zid}"
        if only and slug not in only:
            continue
        source = canalave.GYM if zid in floors else zid
        if source >= len(zones):
            print(f"[sinnoh-maps] SKIP {slug}: zone out of range")
            continue
        z = zones[source]
        mid = int(z["matrix"])
        area_id = int(z["area"])
        mw, mh, cids, zids, heights = mat_parsed[mid]

        # Great Marsh (z504..509 on matrix 240): render the entire 6-area marsh on z504
        is_full_marsh = zid == 504 and mid == 240
        own_cells: list[tuple[int, int, int, int, int]] = []
        for cz in range(mh):
            for cx in range(mw):
                idx = cz * mw + cx
                cid = cids[idx]
                if cid == 0xFFFFFFFF:
                    continue
                if zids is not None and not is_full_marsh:
                    if zids[idx] != zid:
                        continue
                elev = int(heights[idx]) * 8 if heights else 0
                c_area = int(zones[zids[idx]]["area"]) if (zids is not None and zids[idx] < len(zones)) else area_id
                own_cells.append((cx, cz, cid, c_area, elev))

        if not own_cells:
            print(f"[sinnoh-maps] SKIP {slug}: no chunks in matrix {mid}")
            continue

        xs = [c[0] for c in own_cells]
        zs = [c[1] for c in own_cells]
        min_cx, max_cx = min(xs), max(xs)
        min_cz, max_cz = min(zs), max(zs)

        render_cells: list[tuple[int, int, int, int, int]] = []
        neighbor_areas: set[int] = {area_id}
        is_outdoor = mid == 0
        if zids is not None and not is_full_marsh:
            for cz in range(max(0, min_cz - 1), min(mh - 1, max_cz + 1) + 1):
                for cx in range(max(0, min_cx - 1), min(mw - 1, max_cx + 1) + 1):
                    idx = cz * mw + cx
                    cid = cids[idx]
                    if cid == 0xFFFFFFFF:
                        continue
                    nz = zids[idx]
                    n_area = int(zones[nz]["area"]) if nz < len(zones) else area_id
                    if nz == 0:
                        n_area = area_id  # Scenery border uses the zone's own terrain/prop banks
                    neighbor_areas.add(n_area)
                    elev = int(heights[idx]) * 8 if heights else 0
                    render_cells.append((cx, cz, cid, n_area, elev))
        else:
            render_cells = own_cells
            for _cx, _cz, _cid, c_area, _elev in own_cells:
                neighbor_areas.add(c_area)

        # Pre-warm land blobs on main thread
        for _cx, _cz, cid, _ca, _ev in render_cells:
            get_land(cid)

        own_elevs = sorted(c[4] for c in own_cells)
        base_y = float(own_elevs[len(own_elevs) // 2])
        tilt = 0.35
        if zid in floors:
            base_y = 160.0 * canalave.FLOORS.index(zid)

        w_min_x = min_cx * 512.0 - 256.0
        w_max_x = (max_cx + 1) * 512.0 - 256.0
        # Shift Z window by -tilt * base_y so high-elevation zones (Mt. Coronet, Snowpoint, Stark) stay centered!
        w_min_z = min_cz * 512.0 - 256.0 - tilt * base_y
        w_max_z = (max_cz + 1) * 512.0 - 256.0 - tilt * base_y
        span_x = max(512.0, w_max_x - w_min_x)
        span_z = max(512.0, w_max_z - w_min_z)
        max_px = 860 if max(span_x, span_z) > 1024.0 else 720
        scale = max_px / max(span_x, span_z)
        img_w = max(260, int(round(span_x * scale)))
        img_h = max(260, int(round(span_z * scale)))

        jobs.append(
            {
                "slug": slug,
                "zid": zid,
                "outdoor": is_outdoor,
                "area_id": area_id,
                "neighbor_areas": sorted(neighbor_areas),
                "w": img_w,
                "h": img_h,
                "w_min_x": w_min_x,
                "w_min_z": w_min_z,
                "base_y": base_y,
                "scale": scale,
                "tilt": tilt,
                "cells": render_cells,
            }
        )

    def run_sinnoh_job(job: dict) -> tuple[str, dict | None]:
        slug = job["slug"]
        bg = (12, 16, 22)
        with tempfile.TemporaryDirectory() as td:
            out_png = Path(td) / f"{slug}.png"
            cmd = [
                str(RENDERER),
                str(out_png),
                str(job["w"]),
                str(job["h"]),
                f"{job['w_min_x']:.2f}",
                f"{job['w_min_z']:.2f}",
                f"{job['scale']:.5f}",
                f"{job['tilt']:.4f}",
                "-bg",
                str(bg[0]),
                str(bg[1]),
                str(bg[2]),
            ]
            used_mb: set[int] = set()
            ordered_areas = [job["area_id"]] + [a for a in job["neighbor_areas"] if a != job["area_id"]]
            for aid in ordered_areas:
                if aid >= len(areas):
                    continue
                mb = int(areas[aid]["map_bank"])
                if mb not in used_mb and mb in terrain_tex and len(terrain_tex[mb]) >= 16:
                    tp = os.path.join(td, f"t_{mb}.btx")
                    Path(tp).write_bytes(terrain_tex[mb])
                    cmd += ["-t", tp]
                    used_mb.add(mb)

            prop_jobs: list[tuple[int, int, float, float, float, float]] = []
            n_chunks = 0
            for cx, cz, cid, cell_area, elev in job["cells"]:
                ch = floors.get(job["zid"], land_cache[cid])
                magic = ch[:2]
                if magic not in PROP_OFFSETS or len(ch) < 16:
                    continue
                o0, o1 = struct.unpack_from("<II", ch, 4)
                bmd = ch[o0:o1]
                if len(bmd) < 16 or bmd[:4] != b"BMD0":
                    continue
                bf = os.path.join(td, f"c_{cx}_{cz}_{cid}_{n_chunks}.bmd")
                Path(bf).write_bytes(bmd)
                wx, wz = cx * 512.0, cz * 512.0
                cmd += ["-m", bf, f"{wx:.1f}", f"{float(elev):.1f}", f"{wz:.1f}", "0"]
                n_chunks += 1

                po0, po1 = PROP_OFFSETS[magic]
                if po0 + 4 <= len(ch):
                    p_start = struct.unpack_from("<I", ch, po0)[0]
                    p_end = (
                        struct.unpack_from("<I", ch, po1)[0]
                        if (magic != b"NG" and po1 + 4 <= len(ch))
                        else len(ch)
                    )
                    if p_start < p_end <= len(ch):
                        bld = ch[p_start:p_end]
                        if len(bld) >= 4:
                            pcnt = struct.unpack_from("<I", bld, 0)[0]
                            if pcnt < 500:
                                for pi in range(pcnt):
                                    if 4 + (pi + 1) * 16 > len(bld):
                                        break
                                    bx, by, bz, rot, hi, lo = struct.unpack_from("<iiiHBB", bld, 4 + pi * 16)
                                    rid = lo | (hi << 8)
                                    prop_jobs.append(
                                        (
                                            cell_area,
                                            rid,
                                            wx + bx / 4096.0,
                                            elev + by / 4096.0,
                                            wz - bz / 4096.0,
                                            rot * 360.0 / 65536.0,
                                        )
                                    )

            if n_chunks == 0:
                print(f"[sinnoh-maps] SKIP {slug}: 0 renderable chunks", flush=True)
                return slug, None

            by_area: dict[int, list[tuple[int, float, float, float, float]]] = defaultdict(list)
            for cell_area, rid, px, py, pz, deg in prop_jobs:
                if cell_area >= len(areas):
                    continue
                by_area[cell_area].append((rid, px, py, pz, deg))

            for cell_area, items in by_area.items():
                pmap = area_prop_models.get(cell_area)
                if not pmap:
                    continue
                pb = int(areas[cell_area]["prop_bank"])
                if pb in prop_tex and len(prop_tex[pb]) >= 16:
                    ptf = os.path.join(td, f"pt_{cell_area}_{pb}.btx")
                    Path(ptf).write_bytes(prop_tex[pb])
                    cmd += ["-b", ptf]
                pfiles = {}
                for rid, mbytes in pmap.items():
                    pf = os.path.join(td, f"pr_{cell_area}_{rid}.bmd")
                    Path(pf).write_bytes(mbytes)
                    pfiles[rid] = pf
                for rid, px, py, pz, deg in items:
                    if rid in pfiles:
                        cmd += ["-m", pfiles[rid], f"{px:.2f}", f"{py:.2f}", f"{pz:.2f}", f"{deg:.2f}"]

            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0 or not out_png.is_file():
                print(f"[sinnoh-maps] FAIL {slug}: rc={res.returncode} err={res.stderr[:200]}", flush=True)
                return slug, None

            im = Image.open(out_png).convert("RGB")
            crop_x0 = 0
            crop_y0 = 0
            if not job["outdoor"]:
                im, crop_x0, crop_y0 = _trim_image(im, bg, trim_white=(job["zid"] == 570))
            out_webp = OUT_DIR / f"{slug}.webp"
            im.save(out_webp, "WEBP", quality=82, method=5)
            return slug, {
                "zid": job["zid"],
                "w": im.size[0],
                "h": im.size[1],
                "wMinX": round(job["w_min_x"], 4),
                "wMinZ": round(job["w_min_z"], 4),
                "baseY": round(job["base_y"], 2),
                "scale": round(job["scale"], 6),
                "tilt": job["tilt"],
                "cropX": crop_x0,
                "cropY": crop_y0,
            }

    bounds_out: dict[str, dict] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for slug, info in ex.map(run_sinnoh_job, jobs):
            if info is not None:
                bounds_out[slug] = info
    zf.close()
    print(f"[sinnoh-maps] Rendered {len(bounds_out)}/{len(jobs)} Sinnoh 3D maps.", flush=True)
    return bounds_out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Render Kanto and Sinnoh 3D maps for the Unwritten Strategy Guide.")
    ap.add_argument("--region", choices=("all", "kanto", "sinnoh"), default="all")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 4))
    ap.add_argument("--only", type=str, default="", help="Comma-separated slugs to render (e.g. kanto_9,sinnoh_342)")
    ap.add_argument("--no-snapshot", action="store_true", help="Skip updating meta.json and guide_assets.zip")
    args = ap.parse_args(argv)

    if not RENDERER.is_file():
        raise FileNotFoundError(f"Missing renderer binary: {RENDERER}. Build with `make build/nds/nds_map_render`.")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    only = {s.strip() for s in args.only.split(",") if s.strip()}

    if args.region in ("all", "kanto"):
        kbounds = render_kanto(args.workers, only)
        if not only:
            KANTO_BOUNDS_OUT.write_text(json.dumps(kbounds, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            print(f"[kanto-maps] Wrote {KANTO_BOUNDS_OUT} ({len(kbounds)} maps)")

    if args.region in ("all", "sinnoh"):
        sbounds = render_sinnoh(args.workers, only)
        if not only:
            SINNOH_BOUNDS_OUT.write_text(json.dumps(sbounds, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            print(f"[sinnoh-maps] Wrote {SINNOH_BOUNDS_OUT} ({len(sbounds)} maps)")

    if not args.no_snapshot:
        meta = json.loads(META_PATH.read_text(encoding="utf-8"))
        existing = set(meta.get("mapKeys", []))
        for fp in sorted(OUT_DIR.glob("*.webp")):
            if fp.name.startswith(("kanto_", "sinnoh_")):
                existing.add(fp.stem)
        meta["mapKeys"] = sorted(existing)
        META_PATH.write_text(json.dumps(meta, separators=(",", ":")), encoding="utf-8")
        _write_snapshot_zip(ROOT / "web", DEFAULT_SNAPSHOT)
        snap_mb = DEFAULT_SNAPSHOT.stat().st_size / 1024 / 1024
        print(f"[regional-maps] Updated {META_PATH} & packed {DEFAULT_SNAPSHOT} ({snap_mb:.2f} MB)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
