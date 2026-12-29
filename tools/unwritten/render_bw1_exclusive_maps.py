#!/usr/bin/env python3
"""Render authentic 3D Nitro maps for all Act I layers and interiors directly from
the local Pokemon Black (USA, Europe) ROM into `web/public/maps/bw1_*.webp`
using `build/nds/nds_map_render`.
"""
from __future__ import annotations

import json
import os
import struct
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools" / "unwritten") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools" / "unwritten"))

import ndspy.narc  # noqa: E402
import ndspy.rom  # noqa: E402
from PIL import Image  # noqa: E402
import build_unwritten_pak  # noqa: E402
from tools.guide.render_all_maps import parse_ab_props  # noqa: E402
from guide_maps import BW1_GYMS, NEW_FLOORS  # noqa: E402

RENDERER = ROOT / "build" / "nds" / "nds_map_render"
OUT_DIR = ROOT / "web" / "public" / "maps"
BOUNDS_OUT = ROOT / "data" / "unwritten" / "bw1_map_bounds.json"
PROP_OFFSETS = {b"WB": (12, 16), b"GC": (16, 20), b"NG": (8, 12), b"RD": (12, 16)}

# (slug, bw1_zone_id, target_max_px, tilt)
BW1_MAP_SPECS: list[tuple[str, int, int, float]] = [
    *((f"bw1_{city}_gym", zone, 720, 0.35) for city, zone in BW1_GYMS.items()),
    ("bw1_nimbasa_park", 64, 960, 0.35),
    ("bw1_striaton_gym", 7, 640, 0.35),
    ("bw1_nacrene_gym", 18, 640, 0.35),
    ("bw1_liberty_garden", 235, 640, 0.35),
    ("bw1_cold_storage", 191, 680, 0.35),
    ("bw1_cold_storage_freezer", 193, 600, 0.35),
    ("bw1_icirrus_gym", 114, 640, 0.35),
    ("bw1_tubeline_bridge", 254, 720, 0.35),
    ("bw1_victory_road", 214, 720, 0.35),
    ("bw1_ns_castle", 264, 640, 0.35),
    ("bw1_challengers_cave", 353, 680, 0.35),
    ("bw1_black_city", 0, 720, 0.35),
    *((f"bw1_zone_{zone}", zone, 640, 0.35) for zone in NEW_FLOORS),
]


def render_town_map(rom: ndspy.rom.NintendoDSRom) -> None:
    from tools.guide.build_full_guide import decode_town_layer
    from tools.unwritten.bw1_town_map import build_bw1_hit
    extras = OUT_DIR.parent / "extras"
    for trails, suffix in ((False, ""), (True, "_overlay")):
        (extras / f"bw1_town_map{suffix}.png").write_bytes(decode_town_layer(rom, "a/0/8/5", trails=trails))
    build_bw1_hit(extras)


def atlas_sources():
    data = json.loads((ROOT / "data/unwritten/bw1_world_pickups.json").read_text())
    worlds = [*data["areas"].values(), *data["landmarks"].values()]
    layers = {layer for world in worlds for layer in world["layers"] if layer.isdigit()}
    rooms = {pin["iz"] for world in worlds for pin in world["pins"] if pin.get("iz") and not pin.get("th")}
    return sorted(layers | {"137"}), sorted(rooms)


def main() -> int:
    if not RENDERER.is_file():
        raise FileNotFoundError(f"Missing renderer binary: {RENDERER}")

    rom = ndspy.rom.NintendoDSRom.fromFile(str(build_unwritten_pak.find_bw1_rom()))

    render_town_map(rom)

    def load_narc(path: str) -> ndspy.narc.NARC:
        return ndspy.narc.NARC(rom.files[rom.filenames.idOf(path)])

    map_narc = load_narc("a/0/0/8")
    mat_narc = load_narc("a/0/0/9")
    zdata = load_narc("a/0/1/2").files[0]
    area_raw = rom.files[rom.filenames.idOf("a/0/1/3")]
    tex_narc = load_narc("a/0/1/4")
    ext_prop_narc = load_narc("a/2/2/9")
    int_prop_narc = load_narc("a/2/3/0")
    ext_ptex_narc = load_narc("a/1/7/6")
    int_ptex_narc = load_narc("a/1/7/7")

    prop_cache: dict[tuple[int, int], dict[int, bytes]] = {}

    def get_props(ext_f: int, pb: int) -> dict[int, bytes]:
        key = (ext_f, pb)
        if key in prop_cache:
            return prop_cache[key]
        pn = ext_prop_narc if ext_f else int_prop_narc
        res = parse_ab_props(bytes(pn.files[pb])) if pb < len(pn.files) else {}
        prop_cache[key] = res
        return res

    n_zones = len(zdata) // 48
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ok_count = 0
    bounds_out: dict[str, dict[str, float | int]] = {}

    # Keep split atlas coordinates stable while sourcing every model and texture from Black.
    bounds = json.loads((ROOT / "web/public/extras/map_bounds.json").read_text())["maps"]
    atlas_specs = []
    layers, rooms = atlas_sources()
    for key in layers:
        zone = int(key[:3] if len(key) == 5 else key)
        atlas_specs.append((f"bw1_map_{key}", zone, 960, bounds[key][4]))

    specs = atlas_specs + [(f"bw1_room_{zone}", zone, 640, 0.35) for zone in rooms] + BW1_MAP_SPECS
    for slug, zid, max_px, tilt in specs:
        if zid >= n_zones:
            print(f"SKIP {slug}: zone {zid} out of range")
            continue
        rec = zdata[zid * 48 : (zid + 1) * 48]
        area_id = struct.unpack_from("<H", rec, 2)[0]
        mat_id = struct.unpack_from("<H", rec, 4)[0]
        if mat_id >= len(mat_narc.files) or area_id * 10 + 10 > len(area_raw):
            print(f"SKIP {slug}: bad mat={mat_id} area={area_id}")
            continue
        _pb, tex_id, _unk, is_ext = struct.unpack_from("<HHHB", area_raw, area_id * 10)
        md = bytes(mat_narc.files[mat_id])
        hh, mw, mh = struct.unpack_from("<IHH", md, 0)
        ncell = mw * mh
        cids = struct.unpack_from(f"<{ncell}I", md, 8)
        zids = struct.unpack_from(f"<{ncell}I", md, 8 + ncell * 4) if hh else None

        # Determine active cells belonging to this zone (or all valid cells on dedicated matrices)
        own_cells = []
        for z in range(mh):
            for x in range(mw):
                idx = z * mw + x
                cid = cids[idx]
                if cid == 0xFFFFFFFF or cid >= len(map_narc.files):
                    continue
                if zids is not None:
                    if zids[idx] == zid:
                        own_cells.append((x, z, cid, area_id))
                else:
                    own_cells.append((x, z, cid, area_id))
        if not own_cells:
            for z in range(mh):
                for x in range(mw):
                    idx = z * mw + x
                    cid = cids[idx]
                    if cid != 0xFFFFFFFF and cid < len(map_narc.files):
                        own_cells.append((x, z, cid, area_id))
        if not own_cells:
            print(f"SKIP {slug}: no cells in mat={mat_id}")
            continue

        xs = [c[0] for c in own_cells]
        zs = [c[1] for c in own_cells]
        min_cx, max_cx = min(xs), max(xs)
        min_cz, max_cz = min(zs), max(zs)

        # Include 1-ring neighbor chunks if multi-zone matrix
        render_cells = []
        neighbor_areas = set()
        if zids is not None:
            for z in range(max(0, min_cz - 1), min(mh - 1, max_cz + 1) + 1):
                for x in range(max(0, min_cx - 1), min(mw - 1, max_cx + 1) + 1):
                    idx = z * mw + x
                    cid = cids[idx]
                    if cid == 0xFFFFFFFF or cid >= len(map_narc.files):
                        continue
                    nz = zids[idx]
                    narea = struct.unpack_from("<H", zdata, nz * 48 + 2)[0] if nz < n_zones else area_id
                    if narea != area_id:
                        neighbor_areas.add(narea)
                    render_cells.append((x, z, cid, narea))
        else:
            render_cells = own_cells

        w_min_x = min_cx * 512.0 - 256.0
        w_max_x = (max_cx + 1) * 512.0 - 256.0
        w_min_z = min_cz * 512.0 - 256.0
        w_max_z = (max_cz + 1) * 512.0 - 256.0
        span_x = max(512.0, w_max_x - w_min_x)
        span_z = max(512.0, w_max_z - w_min_z)
        scale = max_px / max(span_x, span_z)
        img_w = max(240, int(round(span_x * scale)))
        img_h = max(240, int(round(span_z * scale)))

        if slug.startswith("bw1_map_"):
            w_min_x, w_min_z, span_x, span_z, tilt = bounds[slug.removeprefix("bw1_map_")]
            scale = max_px / max(span_x, span_z)
            img_w, img_h = round(span_x * scale), round(span_z * scale)

        # Center the playable bridge deck, which occupies the west half of its matrix.
        if zid == 254:
            w_min_x = min_cx * 512.0 - img_w / (2 * scale)
        with tempfile.TemporaryDirectory() as td:
            out_png = Path(td) / f"{slug}.png"
            cmd = [
                str(RENDERER),
                str(out_png),
                str(img_w),
                str(img_h),
                f"{w_min_x:.2f}",
                f"{w_min_z:.2f}",
                f"{scale:.5f}",
                f"{tilt:.4f}",
                "-bg",
                "12",
                "16",
                "22",
            ]
            used_tex = set()
            if tex_id < len(tex_narc.files) and len(tex_narc.files[tex_id]) >= 16:
                p = os.path.join(td, f"tex_{tex_id}.btx")
                Path(p).write_bytes(tex_narc.files[tex_id])
                cmd += ["-t", p]
                used_tex.add(tex_id)
            for na in sorted(neighbor_areas):
                if na * 10 + 10 <= len(area_raw):
                    ntex = struct.unpack_from("<H", area_raw, na * 10 + 2)[0]
                    if ntex not in used_tex and ntex < len(tex_narc.files) and len(tex_narc.files[ntex]) >= 16:
                        p = os.path.join(td, f"ntex_{ntex}.btx")
                        Path(p).write_bytes(tex_narc.files[ntex])
                        cmd += ["-t", p]
                        used_tex.add(ntex)

            prop_jobs = []
            n_chunks = 0
            for cx, cz, cid, cell_area in render_cells:
                ch = bytes(map_narc.files[cid])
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
                cmd += ["-m", bf, f"{wx:.1f}", "0.0", f"{wz:.1f}", "0"]
                n_chunks += 1
                po0, po1 = PROP_OFFSETS[magic]
                if po0 + 4 <= len(ch):
                    p_start = struct.unpack_from("<I", ch, po0)[0]
                    p_end = struct.unpack_from("<I", ch, po1)[0] if (magic != b"NG" and po1 + 4 <= len(ch)) else len(ch)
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
                                        (cell_area, rid, wx + bx / 4096.0, by / 4096.0, wz - bz / 4096.0, rot * 360.0 / 65536.0)
                                    )

            by_bundle: dict[tuple[int, int], list] = defaultdict(list)
            for cell_area, rid, px, py, pz, deg in prop_jobs:
                if cell_area * 10 + 10 > len(area_raw):
                    continue
                ext_f = area_raw[cell_area * 10 + 6]
                pb = build_unwritten_pak.bw1_prop_bundle(cell_area, ext_f)
                by_bundle[(ext_f, pb)].append((rid, px, py, pz, deg))

            for (ext_f, pb), items in by_bundle.items():
                pmap = get_props(ext_f, pb)
                if not pmap:
                    continue
                ptex_narc = ext_ptex_narc if ext_f else int_ptex_narc
                if pb < len(ptex_narc.files) and len(ptex_narc.files[pb]) >= 16:
                    ptf = os.path.join(td, f"pt_{ext_f}_{pb}.btx")
                    Path(ptf).write_bytes(ptex_narc.files[pb])
                    cmd += ["-b", ptf]
                pfiles = {}
                for rid, mbytes in pmap.items():
                    pf = os.path.join(td, f"pr_{ext_f}_{pb}_{rid}.bmd")
                    Path(pf).write_bytes(mbytes)
                    pfiles[rid] = pf
                for rid, px, py, pz, deg in items:
                    if rid in pfiles:
                        cmd += ["-m", pfiles[rid], f"{px:.2f}", f"{py:.2f}", f"{pz:.2f}", f"{deg:.2f}"]

            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0 or not out_png.is_file():
                print(f"FAIL {slug}: rc={res.returncode} err={res.stderr[:200]}")
                continue

            if slug.startswith("bw1_map_"):
                with Image.open(out_png) as image:
                    image.save(OUT_DIR / f"{slug}.webp", "WEBP", quality=86, method=4)
                print(f"OK {slug} {img_w}x{img_h}", flush=True)
                ok_count += 1
                continue

            # Auto-trim solid dark void margins cleanly & save compressed WebP
            im = Image.open(out_png).convert("RGB")
            pxs = im.load()
            w, h = im.size
            bg = (12, 16, 22)
            x0, y0, x1, y1 = w, h, 0, 0
            for yy in range(h):
                for xx in range(w):
                    r, g, b = pxs[xx, yy]
                    is_bg = abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) <= 10
                    is_black = r <= 6 and g <= 6 and b <= 6
                    if not is_bg and not is_black:
                        if xx < x0:
                            x0 = xx
                        if yy < y0:
                            y0 = yy
                        if xx > x1:
                            x1 = xx
                        if yy > y1:
                            y1 = yy
            crop_x0 = 0
            crop_y0 = 0
            if x1 > x0 + 32 and y1 > y0 + 32:
                pad = 12
                crop_x0 = max(0, x0 - pad)
                crop_y0 = max(0, y0 - pad)
                im = im.crop((crop_x0, crop_y0, min(w, x1 + pad), min(h, y1 + pad)))

            out_webp = OUT_DIR / f"{slug}.webp"
            im.save(out_webp, "WEBP", quality=84, method=6)
            if slug.startswith("bw1_room_"):
                ok_count += 1
                continue
            bounds_out[slug] = {
                "zid": zid,
                "w": im.size[0],
                "h": im.size[1],
                "wMinX": round(w_min_x, 4),
                "wMinZ": round(w_min_z, 4),
                "scale": round(scale, 6),
                "tilt": tilt,
                "cropX": crop_x0,
                "cropY": crop_y0,
            }
            ok_count += 1
            print(f"OK {slug:28s} -> {im.size[0]}x{im.size[1]} ({out_webp.stat().st_size / 1024:.1f} KiB)")

    if ok_count != len(specs):
        raise ValueError("Incomplete Act I atlas")
    BOUNDS_OUT.write_text(json.dumps(bounds_out, indent=2) + "\n", encoding="utf-8")
    print(f"\nRendered {ok_count}/{len(specs)} BW1-exclusive 3D maps to {OUT_DIR} and wrote {BOUNDS_OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
