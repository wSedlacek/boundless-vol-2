#!/usr/bin/env python3
"""Remaster BW2's 15 fps DS intro FMVs (Opening & Game Freak logo) into native
400x240 @ 60 fps MPEG-1 elementary streams (.m1v) for 3DS playback.

Pipeline per movie (only reads user-provided local ROM or .pak; never commits
ROM-derived media):
  1. Extract NARC frames (a/2/2/2 Opening = 626 frames; a/2/2/0 GF Logo = 151
     frames), LZ11-decompress 256x192 RGB555, expand 5-bit -> 8-bit RGB.
  2. Detect hard scene cuts (normalized L1 + 3D color histogram distance) so
     frame interpolation never morphs across editorial cuts.
  3. Upscale key frames 2x via realesrgan-ncnn-vulkan (realesr-animevideov3-x2)
     to remove DS 5-bit banding and sharpen line art, or Lanczos fallback if
     Real-ESRGAN is unavailable.
  4. Interpolate each continuous scene segment 4x (15 fps -> 60 fps) using
     rife-ncnn-vulkan (rife-v4.6), holding cut boundary frames cleanly.
  5. Crop/pad cleanly to native 3DS top screen 400x240 (1:1 aspect cinema crop
     for Opening; centered 320x240 inside 400x240 for Game Freak logo) and
     encode high-quality I/P-only MPEG-1 (.m1v, -bf 0, BT.601 TV range) for
     pl_mpeg + hardware y2r:u playback on 3DS.

Outputs are cached by source NARC SHA-256 + pipeline version under
build/fmv-cache/ so repeated CIA builds are instant.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools.workspace import global_store_dir, shared_dirs, stage_file  # noqa: E402

TOOLS_DIR = ROOT / "build" / "fmv-tools"
CACHE_DIR = ROOT / "build" / "fmv-cache"
PIPELINE_VERSION = "v1-rife46-esrgan2x-400x240-60fps-m1v-q2"
PIPELINE_FALLBACK_VERSION = "v1-lanczos4x-400x240-60fps-m1v-q2"

MOVIES = {
    "opening": {
        "narc_path": "a/2/2/2",
        "frame_count": 626,
        # Active cinema band inside 256x192 (16px top/bottom bars)
        "crop_box": (0, 16, 256, 176),
        "mode": "cinema",  # uniform 1:1 aspect fill to 400x240
        "out_name": "opening.m1v",
        "qscale": 2,
    },
    "gflogo": {
        "narc_path": "a/2/2/0",
        "frame_count": 151,
        "crop_box": (0, 0, 256, 192),
        "mode": "cinema",  # uniform 1:1 5:3 center crop (256x154 -> 400x240)
        "out_name": "gflogo.m1v",
        "qscale": 2,
    },
}

EXTRA_MOVIES = {
    "opening_w2": {
        "narc_path": "a/2/2/2",
        "frame_count": 626,
        "crop_box": (0, 16, 256, 176),
        "mode": "cinema",
        "out_name": "opening_w2.m1v",
        "qscale": 2,
    },
    "opening_bw1": {
        "narc_path": "a/1/3/4",
        "frame_count": 670,
        # BW1 N's Coronation renders active art in rows 0..169 (rows 170..191 repeat row 169).
        "crop_box": (0, 0, 256, 168),
        "mode": "cinema",
        "out_name": "opening_bw1.m1v",
        "qscale": 2,
    },
}

ALL_MOVIES = {**MOVIES, **EXTRA_MOVIES}


def decompress_lz(data: bytes) -> bytes:
    """Decompress Nintendo DS LZ10 (0x10) or LZ11 (0x11) stream."""
    if len(data) < 4:
        raise ValueError("Truncated LZ stream")
    tag = data[0]
    size = data[1] | (data[2] << 8) | (data[3] << 16)
    out = bytearray()
    pos = 4
    n = len(data)
    if tag == 0x10:
        while len(out) < size and pos < n:
            flags = data[pos]
            pos += 1
            for bit in range(7, -1, -1):
                if len(out) >= size or pos >= n:
                    break
                if flags & (1 << bit):
                    b1, b2 = data[pos], data[pos + 1]
                    pos += 2
                    length = ((b1 >> 4) & 0xF) + 3
                    disp = (((b1 & 0xF) << 8) | b2) + 1
                    start = len(out) - disp
                    for i in range(length):
                        out.append(out[start + i])
                else:
                    out.append(data[pos])
                    pos += 1
    elif tag == 0x11:
        while len(out) < size and pos < n:
            flags = data[pos]
            pos += 1
            for bit in range(7, -1, -1):
                if len(out) >= size or pos >= n:
                    break
                if flags & (1 << bit):
                    b1 = data[pos]
                    pos += 1
                    ind = b1 >> 4
                    if ind == 0:
                        b2, b3 = data[pos], data[pos + 1]
                        pos += 2
                        length = (((b1 & 0xF) << 4) | (b2 >> 4)) + 0x11
                        disp = (((b2 & 0xF) << 8) | b3) + 1
                    elif ind == 1:
                        b2, b3, b4 = data[pos], data[pos + 1], data[pos + 2]
                        pos += 3
                        length = (((b1 & 0xF) << 12) | (b2 << 4) | (b3 >> 4)) + 0x111
                        disp = (((b3 & 0xF) << 8) | b4) + 1
                    else:
                        b2 = data[pos]
                        pos += 1
                        length = ind + 1
                        disp = (((b1 & 0xF) << 8) | b2) + 1
                    start = len(out) - disp
                    for i in range(length):
                        out.append(out[start + i])
                else:
                    out.append(data[pos])
                    pos += 1
    else:
        raise ValueError(f"Unsupported LZ compression tag: {tag:#x}")
    return bytes(out)


def read_narc_from_pak(pak_path: Path, manifest_path: Path, rel_path: str) -> bytes:
    """Read a NitroFS member by path from a BW2PAK file + manifest.json."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    fid = None
    for entry in manifest["files"]:
        if entry["path"] == rel_path:
            fid = entry["id"]
            break
    if fid is None:
        raise KeyError(f"{rel_path!r} not found in {manifest_path}")
    with pak_path.open("rb") as f:
        magic, _ver, _bid, _sha1, count = struct.unpack("<8sI32s20sI", f.read(68))
        if magic != b"BW2PAK\0\0":
            raise ValueError(f"Invalid pack magic in {pak_path}")
        for _ in range(count):
            entry_id, offset, size = struct.unpack("<III", f.read(12))
            if entry_id == fid:
                f.seek(offset)
                return f.read(size)
    raise KeyError(f"File ID {fid} ({rel_path}) missing from {pak_path}")


def read_narc_from_nds(rom_path: Path, rel_path: str) -> bytes:
    """Read a NitroFS member directly from a Nintendo DS .nds ROM."""
    sys.path.insert(0, str(ROOT))
    from builder.extract_rom import parse_nitrofs

    data = rom_path.read_bytes()
    for entry in parse_nitrofs(data):
        if entry["path"] == rel_path:
            return data[entry["offset"] : entry["offset"] + entry["size"]]
    raise KeyError(f"{rel_path!r} not found in {rom_path}")


def extract_narc_frames(narc: bytes, frame_count: int, crop_box: tuple[int, int, int, int]) -> list[Image.Image]:
    """Decode `frame_count` LZ11-compressed 256x192 RGB555 frames from a NARC."""
    if narc[:4] != b"NARC":
        raise ValueError("Expected NARC header")
    btaf_off = 16
    btaf_magic, btaf_sz, nfiles = struct.unpack_from("<4sII", narc, btaf_off)
    if btaf_magic != b"BTAF":
        raise ValueError("Expected BTAF chunk")
    if nfiles < frame_count:
        raise ValueError(f"NARC has {nfiles} entries, expected >= {frame_count}")
    btnf_off = btaf_off + btaf_sz
    btnf_sz = struct.unpack_from("<I", narc, btnf_off + 4)[0]
    data_base = btnf_off + btnf_sz + 8

    # Precompute RGB555 -> RGB888 lookup table (full-range bit replication)
    lut_r = bytes(((i & 0x1F) << 3) | ((i & 0x1F) >> 2) for i in range(32))
    lut = [None] * 32768
    for c in range(32768):
        lut[c] = bytes((lut_r[c & 31], lut_r[(c >> 5) & 31], lut_r[(c >> 10) & 31]))

    frames: list[Image.Image] = []
    for idx in range(frame_count):
        s, e = struct.unpack_from("<II", narc, btaf_off + 12 + idx * 8)
        raw = decompress_lz(narc[data_base + s : data_base + e])
        # First 256*192*2 = 0x18000 bytes are the visible screen
        pixels = struct.unpack_from("<49152H", raw, 0)
        rgb = b"".join(lut[p & 0x7FFF] for p in pixels)
        img = Image.frombytes("RGB", (256, 192), rgb)
        if crop_box != (0, 0, 256, 192):
            img = img.crop(crop_box)
        frames.append(img)
    return frames


def detect_scene_cuts(frames: list[Image.Image], mad_thresh: float = 42.0, hist_thresh: float = 0.48) -> set[int]:
    """Return set of indices i where (i -> i+1) is a hard scene cut.

    Uses both downscaled spatial MAD and coarse 4x4x4 RGB histogram L1 distance
    so sudden scene transitions never get interpolated/morphed by RIFE, while
    fast smooth pans/zooms or flashes remain smoothly interpolated.
    """
    cuts: set[int] = set()
    thumbs = [f.resize((64, 40), Image.Resampling.BILINEAR).tobytes() for f in frames]
    hists: list[list[float]] = []
    for tb in thumbs:
        h = [0] * 64
        n = len(tb) // 3
        for j in range(0, len(tb), 3):
            b = ((tb[j] >> 6) << 4) | ((tb[j + 1] >> 6) << 2) | (tb[j + 2] >> 6)
            h[b] += 1
        inv = 1.0 / n
        hists.append([x * inv for x in h])

    for i in range(len(frames) - 1):
        a, b = thumbs[i], thumbs[i + 1]
        mad = sum(abs(x - y) for x, y in zip(a, b)) / len(a)
        hd = 0.5 * sum(abs(x - y) for x, y in zip(hists[i], hists[i + 1]))
        # Detect hard editorial cuts (large spatial jump AND large palette shift,
        # or extreme spatial jump). Avoid falsely flagging smooth fade-to-black.
        if (mad >= mad_thresh and hd >= hist_thresh) or mad >= 72.0:
            cuts.add(i)
    return cuts


def find_tool(binary_name: str, subdir: str) -> Path | None:
    for tools_dir in shared_dirs(TOOLS_DIR, "build/fmv-tools"):
        local = tools_dir / subdir / binary_name
        if local.is_file() and os.access(local, os.X_OK):
            return local
    found = shutil.which(binary_name)
    return Path(found) if found else None


def run_realesrgan_2x(in_dir: Path, out_dir: Path, exe: Path) -> None:
    models_dir = exe.parent / "models"
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(exe),
        "-i", str(in_dir),
        "-o", str(out_dir),
        "-n", "realesr-animevideov3",
        "-s", "2",
        "-m", str(models_dir),
        "-f", "png",
        "-j", "2:2:2",
    ]
    subprocess.run(cmd, check=True)


def run_rife_segment(seg_in: Path, seg_out: Path, count: int, exe: Path, model_name: str = "rife-v4.6") -> None:
    model_dir = exe.parent / model_name
    if not model_dir.is_dir():
        model_dir = exe.parent / "rife-v4"
    seg_out.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(exe),
        "-i", str(seg_in),
        "-o", str(seg_out),
        "-n", str(count),
        "-m", str(model_dir),
        "-j", "2:2:2",
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def encode_m1v(frames_dir: Path, out_path: Path, mode: str, qscale: int) -> None:
    """Crop/pad to exact 400x240 and encode high-quality I/P MPEG-1 (.m1v)."""
    if mode == "cinema":
        # Input is 512x320 (2x of 256x160). Exact 400:240 (5:3) center crop:
        # 512 * 240 / 400 = 307.2 -> crop 512x308 centered, then Lanczos -> 400x240.
        vf = "crop=iw:round(iw*240/400):0:(ih-round(iw*240/400))/2,scale=400:240:flags=lanczos+accurate_rnd"
    else:
        # Input is 512x384 (2x of 256x192, 4:3). Scale to 320x240 and center in 400x240 black.
        vf = "scale=320:240:flags=lanczos+accurate_rnd,pad=400:240:40:0:black"

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_out = out_path.with_suffix(f".{os.getpid()}.tmp.m1v")
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-framerate", "60",
        "-i", str(frames_dir / "%06d.png"),
        "-vf", vf,
        "-c:v", "mpeg1video",
        "-pix_fmt", "yuv420p",
        "-q:v", str(qscale),
        "-qmin", "1",
        "-qmax", str(max(qscale + 1, 3)),
        "-g", "30",
        "-bf", "0",
        "-mbd", "2",
        "-trellis", "2",
        "-cmp", "2",
        "-subcmp", "2",
        "-color_range", "tv",
        "-colorspace", "bt470bg",
        "-f", "mpeg1video",
        str(tmp_out),
    ]
    subprocess.run(cmd, check=True)
    tmp_out.replace(out_path)


def remaster_movie(
    movie_key: str,
    narc_bytes: bytes,
    out_path: Path,
    *,
    force: bool = False,
    use_esrgan: bool = True,
    rife_model: str = "rife-v4.6",
    inspect_dir: Path | None = None,
    replacements: dict[int, Image.Image] | None = None,
) -> Path:
    spec = ALL_MOVIES[movie_key]
    source = hashlib.sha256(narc_bytes)
    left, top, right, bottom = spec["crop_box"]
    edits = sorted((replacements or {}).items())
    for index, image in edits:
        if not 0 <= index < spec["frame_count"] or image.mode != "RGB" or image.size != (right - left, bottom - top):
            raise ValueError(f"Invalid replacement for {movie_key} frame {index}")
        source.update(struct.pack("<I", index))
        source.update(image.tobytes())
    narc_sha = source.hexdigest()
    rife_cache_key = hashlib.sha256(
        f"{PIPELINE_VERSION}:{movie_key}:{narc_sha}:mode={spec['mode']}:esrgan={use_esrgan}:model={rife_model}:q={spec['qscale']}".encode()
    ).hexdigest()[:16]
    rife_cache_name = f"{movie_key}-{rife_cache_key}.m1v"
    fallback_cache_key = hashlib.sha256(
        f"{PIPELINE_FALLBACK_VERSION}:{movie_key}:{narc_sha}:mode={spec['mode']}:q={spec['qscale']}".encode()
    ).hexdigest()[:16]
    fallback_cache_name = f"{movie_key}-{fallback_cache_key}.m1v"
    store_dir = global_store_dir("fmv")

    rife_exe = find_tool("rife-ncnn-vulkan", "rife")
    if not force and inspect_dir is None:
        # Always prefer a pre-rendered RIFE+ESRGAN cache hit when available.
        for cache_dir in (store_dir, *shared_dirs(CACHE_DIR, "build/fmv-cache")):
            hit = cache_dir / rife_cache_name
            if hit.is_file():
                stage_file(hit, out_path)
                print(f"[fmv] {movie_key}: cache hit ({hit.stat().st_size / 1024:.0f} KB) -> {out_path}")
                return out_path
        if rife_exe is None:
            for cache_dir in (store_dir, *shared_dirs(CACHE_DIR, "build/fmv-cache")):
                hit = cache_dir / fallback_cache_name
                if hit.is_file():
                    stage_file(hit, out_path)
                    print(f"[fmv] {movie_key}: cache hit ({hit.stat().st_size / 1024:.0f} KB) -> {out_path}")
                    return out_path

    cached = store_dir / (rife_cache_name if rife_exe is not None else fallback_cache_name)
    esrgan_exe = find_tool("realesrgan-ncnn-vulkan", "realesrgan") if use_esrgan else None

    print(f"[fmv] {movie_key}: extracting {spec['frame_count']} DS RGB555 frames from {spec['narc_path']}...")
    frames = extract_narc_frames(narc_bytes, spec["frame_count"], spec["crop_box"])
    for index, image in edits:
        frames[index] = image
    cuts = detect_scene_cuts(frames) if rife_exe is not None else set()
    if rife_exe is not None:
        print(f"[fmv] {movie_key}: detected {len(cuts)} scene cuts: {sorted(cuts)}")

    with tempfile.TemporaryDirectory(prefix=f"fmv-{movie_key}-") as tmp:
        tmp_dir = Path(tmp)
        raw_dir = tmp_dir / "raw"
        up_dir = tmp_dir / "up"
        out60_dir = tmp_dir / "out60"
        raw_dir.mkdir()
        out60_dir.mkdir()

        for idx, img in enumerate(frames):
            img.save(raw_dir / f"{idx:06d}.png")

        if esrgan_exe is not None:
            print(f"[fmv] {movie_key}: upscaling {len(frames)} keyframes 2x with realesr-animevideov3...")
            run_realesrgan_2x(raw_dir, up_dir, esrgan_exe)
            key_dir = up_dir
        else:
            print(f"[fmv] {movie_key}: Real-ESRGAN not found; using Lanczos 2x...")
            up_dir.mkdir()
            for idx, img in enumerate(frames):
                img.resize((img.width * 2, img.height * 2), Image.Resampling.LANCZOS).save(up_dir / f"{idx:06d}.png")
            key_dir = up_dir

        if rife_exe is None:
            # Clean 4x frame cadence fallback (exact 15 -> 60 fps audio sync) when RIFE is absent.
            print(f"[fmv] {movie_key}: RIFE not found; using clean 4x Lanczos 60 fps cadence...")
            out_idx = 0
            for idx in range(len(frames)):
                src = key_dir / f"{idx:06d}.png"
                for _ in range(4):
                    os.link(src, out60_dir / f"{out_idx:06d}.png")
                    out_idx += 1
        else:
            # Split frames into continuous segments [seg_start .. seg_end] separated by cuts.
            segments: list[tuple[int, int]] = []
            seg_start = 0
            for cut_idx in sorted(cuts):
                segments.append((seg_start, cut_idx))
                seg_start = cut_idx + 1
            segments.append((seg_start, len(frames) - 1))

            out_idx = 0
            print(f"[fmv] {movie_key}: interpolating {len(segments)} scene segments 4x (15->60 fps) with {rife_model}...")
            for seg_no, (a, b) in enumerate(segments):
                k = b - a + 1
                if k == 1:
                    src = key_dir / f"{a:06d}.png"
                    for _ in range(4):
                        os.link(src, out60_dir / f"{out_idx:06d}.png")
                        out_idx += 1
                    continue

                seg_in = tmp_dir / f"seg_{seg_no}_in"
                seg_out = tmp_dir / f"seg_{seg_no}_out"
                seg_in.mkdir()
                for local_i, orig_i in enumerate(range(a, b + 1)):
                    os.link(key_dir / f"{orig_i:06d}.png", seg_in / f"{local_i + 1:06d}.png")

                n_rife = 4 * k
                run_rife_segment(seg_in, seg_out, n_rife, rife_exe, model_name=rife_model)
                rife_files = sorted(seg_out.glob("*.png"))
                if len(rife_files) != n_rife:
                    raise RuntimeError(f"RIFE produced {len(rife_files)} frames for segment {seg_no}, expected {n_rife}")
                for rf in rife_files:
                    os.link(rf, out60_dir / f"{out_idx:06d}.png")
                    out_idx += 1

        expected_total = len(frames) * 4
        if out_idx != expected_total:
            raise RuntimeError(f"Frame count mismatch: got {out_idx}, expected {expected_total}")

        if inspect_dir is not None:
            inspect_dir.mkdir(parents=True, exist_ok=True)
            # Save sample raw vs remastered frames (including around a scene cut)
            sample_keys = [100, 220, 350, 480]
            if cuts:
                c0 = sorted(cuts)[len(cuts) // 2]
                sample_keys.append(c0)
            for sk in sample_keys:
                if sk < len(frames):
                    frames[sk].save(inspect_dir / f"{movie_key}_raw_{sk:04d}.png")
                    for sub in range(4):
                        shutil.copy2(
                            out60_dir / f"{sk * 4 + sub:06d}.png",
                            inspect_dir / f"{movie_key}_60fps_{sk:04d}_sub{sub}.png",
                        )

        print(f"[fmv] {movie_key}: encoding {out_idx} frames ({out_idx / 60.0:.2f}s @ 60 fps, 400x240 MPEG-1 q={spec['qscale']})...")
        store_dir.mkdir(parents=True, exist_ok=True)
        encode_m1v(out60_dir, cached, spec["mode"], spec["qscale"])

    stage_file(cached, out_path)
    sz_mb = out_path.stat().st_size / (1024 * 1024)
    print(f"[fmv] {movie_key}: wrote {out_path} ({sz_mb:.2f} MB)")
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--pak", type=Path, help="Input BW2PAK file (requires --manifest or sibling manifest.json)")
    src.add_argument("--rom", type=Path, help="Input Nintendo DS .nds ROM")
    parser.add_argument("--manifest", type=Path, default=None, help="manifest.json matching --pak")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for opening.m1v / gflogo.m1v")
    parser.add_argument("--movies", nargs="+", choices=list(ALL_MOVIES.keys()), default=["opening", "gflogo"])
    parser.add_argument("--force", action="store_true", help="Ignore build/fmv-cache and regenerate")
    parser.add_argument("--no-esrgan", action="store_true", help="Skip Real-ESRGAN 2x and use Lanczos")
    parser.add_argument("--rife-model", default="rife-v4.6", help="RIFE model folder name (default: rife-v4.6)")
    parser.add_argument("--inspect-dir", type=Path, default=None, help="Save sample before/after PNGs here")
    args = parser.parse_args()

    manifest = args.manifest
    if args.pak is not None and manifest is None:
        manifest = args.pak.parent / "manifest.json"
        if not manifest.is_file():
            parser.error(f"Missing manifest.json next to {args.pak}; pass --manifest")

    for movie_key in args.movies:
        narc_path = ALL_MOVIES[movie_key]["narc_path"]
        if args.pak is not None:
            narc_bytes = read_narc_from_pak(args.pak, manifest, narc_path)
        else:
            narc_bytes = read_narc_from_nds(args.rom, narc_path)
        out_path = args.out_dir / ALL_MOVIES[movie_key]["out_name"]
        remaster_movie(
            movie_key,
            narc_bytes,
            out_path,
            force=args.force,
            use_esrgan=not args.no_esrgan,
            rife_model=args.rife_model,
            inspect_dir=args.inspect_dir,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
