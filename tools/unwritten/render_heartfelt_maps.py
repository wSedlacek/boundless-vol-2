#!/usr/bin/env python3
"""Render upgraded Heartfelt-Gold retiled Johto 3D maps for the Unwritten Strategy Guide.

Loads the clean Vol. II ROM into memory, applies `apply_heartfelt_johto_maps(rom)`
from `roms/heartfelt-gold/` + `roms/heartfelt_gold_v1.0.15.nds`,
and renders every guide map in `web/public/extras/map_bounds.json` whose zone is
updated by `data/unwritten/heartfelt_johto_maps.json` using the EXACT same `(minX, minZ,
scale, tilt, width, height)` camera framing as Vol. II so every map pin, trainer,
item, warp, event, and LiveSync trail stays 100% pixel-aligned.

Writes:
  - `web/public/maps/v3_<key>.webp` (leaves Vol. II's `<key>.webp` untouched)
  - `web/src/lib/unwritten-retiled-maps.ts` (compact set of retiled map keys)
  - Updates `web/src/generated/meta.json` (`mapKeys`) and `data/guide/guide_assets.zip`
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
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import ndspy.narc  # noqa: E402
import ndspy.rom  # noqa: E402
from PIL import Image  # noqa: E402

from tools.guide.export_web_data import DEFAULT_SNAPSHOT, _write_snapshot_zip  # noqa: E402
from tools.guide.render_all_maps import parse_ab_props  # noqa: E402
from tools.unwritten.apply_heartfelt_maps import DEFAULT_MANIFEST_PATH, apply_heartfelt_johto_maps  # noqa: E402
from tools.workspace import unwritten_base_rom  # noqa: E402

RENDERER = ROOT / "build" / "nds" / "nds_map_render"
MAPS_OUT_DIR = ROOT / "web" / "public" / "maps"
BOUNDS_PATH = ROOT / "web" / "public" / "extras" / "map_bounds.json"
META_PATH = ROOT / "web" / "src" / "generated" / "meta.json"
TS_KEYS_PATH = ROOT / "web" / "src" / "lib" / "unwritten-retiled-maps.ts"
PROP_OFFSETS = {b"WB": (12, 16), b"GC": (16, 20), b"NG": (8, 12), b"RD": (12, 16)}


def resolve_base_zone_id(key: str, n_zones: int) -> int | None:
    if not key.isdigit():
        return None
    if len(key) >= 5 and key.endswith(("02", "03", "04")):
        base = int(key[:-2])
        if 0 <= base < n_zones:
            return base
    zid = int(key)
    return zid if 0 <= zid < n_zones else None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Render Unwritten Heartfelt-Gold retiled Johto guide maps.")
    ap.add_argument("--rom", type=Path, default=None, help="Vol. II ROM path (default: auto-detected via workspace.py)")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 4), help="Parallel render workers")
    ap.add_argument("--no-snapshot", action="store_true", help="Skip repacking data/guide/guide_assets.zip")
    ap.add_argument("--only", type=str, default="", help="Comma-separated subset of map keys (e.g. 1024,1028)")
    args = ap.parse_args(argv)

    if not RENDERER.is_file():
        raise FileNotFoundError(
            f"Missing renderer binary: {RENDERER}. Build it with `make build/nds/nds_map_render`."
        )

    rom_path = args.rom or unwritten_base_rom(local_3d_bgs=False)
    print(f"[unwritten-maps] Loading Vol. II ROM {rom_path}...", flush=True)
    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))

    print("[unwritten-maps] Applying Heartfelt-Gold retiled Johto maps...", flush=True)
    report = apply_heartfelt_johto_maps(rom)
    if report.get("skipped") or not report.get("applied"):
        raise RuntimeError(
            f"Heartfelt-Gold maps were NOT applied ({report.get('reason', 'unknown')}). "
            "Ensure roms/heartfelt-gold and roms/heartfelt_gold_v1.0.15.nds exist."
        )
    print(
        f"[unwritten-maps] Applied {report['applied']} chunks, "
        f"{report.get('buildings_injected', 0)} buildings, "
        f"{len(report.get('prop_bundles_cloned', []))} cloned prop bundles.",
        flush=True,
    )

    zdata = bytes(ndspy.narc.NARC(rom.getFileByName("a/0/1/2")).files[0])
    n_zones = len(zdata) // 48
    area_raw = bytes(rom.getFileByName("a/0/1/3"))
    mat_narc = ndspy.narc.NARC(rom.getFileByName("a/0/0/9"))
    map_narc = ndspy.narc.NARC(rom.getFileByName("a/0/0/8"))
    tex_narc = ndspy.narc.NARC(rom.getFileByName("a/0/1/4"))
    ext_prop_narc = ndspy.narc.NARC(rom.getFileByName("a/2/2/5"))
    ext_ptex_narc = ndspy.narc.NARC(rom.getFileByName("a/1/7/4"))
    int_prop_narc = ndspy.narc.NARC(rom.getFileByName("a/2/2/6"))
    int_ptex_narc = ndspy.narc.NARC(rom.getFileByName("a/1/7/5"))

    mf = json.loads(DEFAULT_MANIFEST_PATH.read_text(encoding="utf-8"))
    hf_zones = {int(c["bb2_zone_id"]) for c in mf["chunks"]}
    bounds_map: dict[str, list[float]] = json.loads(BOUNDS_PATH.read_text(encoding="utf-8"))["maps"]
    only_filter = {k.strip() for k in args.only.split(",") if k.strip()}

    prop_cache: dict[tuple[int, int], dict[int, bytes]] = {}

    def get_props(ext_f: int, pb: int) -> dict[int, bytes]:
        key = (ext_f, pb)
        if key not in prop_cache:
            pn = ext_prop_narc if ext_f else int_prop_narc
            prop_cache[key] = parse_ab_props(bytes(pn.files[pb])) if pb < len(pn.files) else {}
        return prop_cache[key]

    jobs: list[dict] = []
    for map_key, bvals in sorted(bounds_map.items()):
        if only_filter and map_key not in only_filter:
            continue
        zid = resolve_base_zone_id(map_key, n_zones)
        if zid is None or zid not in hf_zones:
            continue
        base_webp = MAPS_OUT_DIR / f"{map_key}.webp"
        if not base_webp.is_file():
            print(f"[unwritten-maps] SKIP {map_key}: missing base {base_webp}")
            continue
        with Image.open(base_webp) as base_im:
            img_w, img_h = base_im.size
            # Sample corner pixel of the existing base render to preserve identical dark/earth void color
            bg_rgb = base_im.convert("RGB").getpixel((0, 0))

        w_min_x, w_min_z, span_x, span_z, tilt = (float(v) for v in bvals)
        scale = img_w / span_x
        w_max_x = w_min_x + span_x
        w_max_z = w_min_z + span_z

        rec = zdata[zid * 48 : (zid + 1) * 48]
        area_id = struct.unpack_from("<H", rec, 2)[0]
        mat_id = struct.unpack_from("<H", rec, 4)[0]
        if mat_id >= len(mat_narc.files) or area_id * 10 + 10 > len(area_raw):
            print(f"[unwritten-maps] SKIP {map_key}: invalid mat={mat_id} area={area_id}")
            continue
        _pb, tex_id, _unk, is_ext = struct.unpack_from("<HHHB", area_raw, area_id * 10)
        if not is_ext:
            bg_rgb = (0, 0, 0)

        md = bytes(mat_narc.files[mat_id])
        hh, mw, mh = struct.unpack_from("<IHH", md, 0)
        ncell = mw * mh
        cids = struct.unpack_from(f"<{ncell}I", md, 8)
        zids = struct.unpack_from(f"<{ncell}I", md, 8 + ncell * 4) if hh else None

        cx_lo = max(0, int((w_min_x + 256.0) // 512.0) - 1)
        cx_hi = min(mw - 1, int((w_max_x + 256.0) // 512.0) + 1)
        cz_lo = max(0, int((w_min_z + 256.0) // 512.0) - 1)
        cz_hi = min(mh - 1, int((w_max_z + 256.0) // 512.0) + 1)

        render_cells: list[tuple[int, int, int, int]] = []
        neighbor_areas: set[int] = set()
        for cz in range(cz_lo, cz_hi + 1):
            for cx in range(cx_lo, cx_hi + 1):
                idx = cz * mw + cx
                cid = cids[idx]
                if cid == 0xFFFFFFFF or cid >= len(map_narc.files):
                    continue
                cell_zid = zids[idx] if zids is not None else zid
                cell_area = (
                    struct.unpack_from("<H", zdata, cell_zid * 48 + 2)[0]
                    if cell_zid < n_zones
                    else area_id
                )
                if cell_area != area_id:
                    neighbor_areas.add(cell_area)
                render_cells.append((cx, cz, cid, cell_area))

        if not render_cells:
            print(f"[unwritten-maps] SKIP {map_key}: no render cells")
            continue

        # Pre-warm prop bundles on the main thread so worker threads are lock-free
        for _cx, _cz, _cid, cell_area in render_cells:
            if cell_area * 10 + 10 <= len(area_raw):
                pb, _, _, ext_f = struct.unpack_from("<HHHB", area_raw, cell_area * 10)
                get_props(ext_f, pb)

        jobs.append(
            {
                "key": map_key,
                "zid": zid,
                "w": img_w,
                "h": img_h,
                "w_min_x": w_min_x,
                "w_min_z": w_min_z,
                "scale": scale,
                "tilt": tilt,
                "tex_id": tex_id,
                "bg_rgb": bg_rgb,
                "neighbor_areas": sorted(neighbor_areas),
                "render_cells": render_cells,
            }
        )

    def render_one(job: dict) -> tuple[str, int, int, int]:
        map_key = job["key"]
        bg_r, bg_g, bg_b = job["bg_rgb"]
        with tempfile.TemporaryDirectory() as td:
            out_png = Path(td) / f"v3_{map_key}.png"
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
                str(bg_r),
                str(bg_g),
                str(bg_b),
            ]
            used_tex: set[int] = set()
            tex_id = job["tex_id"]
            if tex_id < len(tex_narc.files) and len(tex_narc.files[tex_id]) >= 16:
                p = os.path.join(td, f"tex_{tex_id}.btx")
                Path(p).write_bytes(tex_narc.files[tex_id])
                cmd += ["-t", p]
                used_tex.add(tex_id)
            for na in job["neighbor_areas"]:
                if na * 10 + 10 <= len(area_raw):
                    ntex = struct.unpack_from("<H", area_raw, na * 10 + 2)[0]
                    if ntex not in used_tex and ntex < len(tex_narc.files) and len(tex_narc.files[ntex]) >= 16:
                        p = os.path.join(td, f"ntex_{ntex}.btx")
                        Path(p).write_bytes(tex_narc.files[ntex])
                        cmd += ["-t", p]
                        used_tex.add(ntex)

            prop_jobs: list[tuple[int, int, float, float, float, float]] = []
            n_chunks = 0
            for cx, cz, cid, cell_area in job["render_cells"]:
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
                                            by / 4096.0,
                                            wz - bz / 4096.0,
                                            rot * 360.0 / 65536.0,
                                        )
                                    )

            if n_chunks == 0:
                raise RuntimeError(f"Map {map_key} produced 0 renderable chunks")

            by_bundle: dict[tuple[int, int], list[tuple[int, float, float, float, float]]] = defaultdict(list)
            for cell_area, rid, px, py, pz, deg in prop_jobs:
                if cell_area * 10 + 10 > len(area_raw):
                    continue
                pb, _, _, ext_f = struct.unpack_from("<HHHB", area_raw, cell_area * 10)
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
                pfiles: dict[int, str] = {}
                for rid, mbytes in pmap.items():
                    pf = os.path.join(td, f"pr_{ext_f}_{pb}_{rid}.bmd")
                    Path(pf).write_bytes(mbytes)
                    pfiles[rid] = pf
                for rid, px, py, pz, deg in items:
                    if rid in pfiles:
                        cmd += ["-m", pfiles[rid], f"{px:.2f}", f"{py:.2f}", f"{pz:.2f}", f"{deg:.2f}"]

            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0 or not out_png.is_file():
                raise RuntimeError(f"nds_map_render failed for {map_key}: rc={res.returncode} {res.stderr[:240]}")

            out_webp = MAPS_OUT_DIR / f"v3_{map_key}.webp"
            with Image.open(out_png) as im:
                im.save(out_webp, "WEBP", quality=86, method=5)
            return map_key, job["w"], job["h"], out_webp.stat().st_size

    print(f"[unwritten-maps] Rendering {len(jobs)} Heartfelt-Gold retiled Johto maps ({args.workers} workers)...", flush=True)
    rendered_keys: list[str] = []
    total_bytes = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        for map_key, w, h, nbytes in pool.map(render_one, jobs):
            rendered_keys.append(map_key)
            total_bytes += nbytes
            print(f"  OK v3_{map_key}.webp ({w}x{h}, {nbytes / 1024:.1f} KiB)", flush=True)

    rendered_keys.sort()
    print(
        f"[unwritten-maps] Rendered {len(rendered_keys)}/{len(jobs)} retiled maps "
        f"({total_bytes / 1024 / 1024:.2f} MiB total).",
        flush=True,
    )

    if not only_filter:
        # Emit compact tracked TS set of retiled map keys
        lines = [
            "// Generated by tools/unwritten/render_heartfelt_maps.py from data/unwritten/heartfelt_johto_maps.json.",
            "export const UNWRITTEN_RETILED_MAP_KEYS: ReadonlySet<string> = new Set([",
            *[f"  '{k}'," for k in rendered_keys],
            "]);",
            "",
        ]
        TS_KEYS_PATH.write_text("\n".join(lines), encoding="utf-8")
        print(f"[unwritten-maps] Wrote {TS_KEYS_PATH.relative_to(ROOT)} ({len(rendered_keys)} keys).", flush=True)

        # Register v3_<key> entries in web/src/generated/meta.json mapKeys
        meta = json.loads(META_PATH.read_text(encoding="utf-8"))
        existing_keys = set(meta.get("mapKeys", []))
        for k in rendered_keys:
            existing_keys.add(f"v3_{k}")
        meta["mapKeys"] = sorted(existing_keys)
        META_PATH.write_text(json.dumps(meta, separators=(",", ":")), encoding="utf-8")
        print(f"[unwritten-maps] Updated {META_PATH.relative_to(ROOT)} mapKeys ({len(meta['mapKeys'])} total).", flush=True)

        if not args.no_snapshot:
            _write_snapshot_zip(ROOT / "web", DEFAULT_SNAPSHOT)
            print(
                f"[unwritten-maps] Repacked {DEFAULT_SNAPSHOT.relative_to(ROOT)} "
                f"({DEFAULT_SNAPSHOT.stat().st_size / 1024 / 1024:.2f} MiB).",
                flush=True,
            )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
