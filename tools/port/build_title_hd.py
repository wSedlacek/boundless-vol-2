#!/usr/bin/env python3
"""Generate native 400x240 PICA200 GPU_RGBA8 HD title overlays from a/0/2/6.

Reads authentic title logo (Sub BG3: NCGR+0, NSCR+1, NCLR+2) and PRESS START
(Sub OBJ: NCLR+4, NCGR+5, NCER+6 cell 1) tiles from the player's ROM or .pak
at CIA build time — zero copyrighted pixels stored in the repository.

Pipeline per title variant (`logo_b2.bin`, `logo_w2.bin`, `logo_b1.bin`, `logo_w1.bin`):
  1. Decode the 256x192 transparent Sub BG3 logo and 88x16 PRESS START sprite.
  2. Run 2-stage 4x xBRZ (`3ds_port/nitro/src/port_xbrz.c`, 256x192 -> 512x384 -> 1024x768
     and 88x16 -> 176x32 -> 352x64) to reconstruct razor-sharp vector curves.
  3. Premultiplied-alpha Lanczos supersample to exact native 3DS 400x240 display
     pixels (320x240 centered at x=40 preserving 1:1 aspect ratio, plus 110x20
     PRESS START packed into the unused x=400..509, y=0..19 strip of the same
     512x256 texture atlas).
  4. Morton-swizzle into a 512x256 PICA200 GPU_RGBA8 texture prefixed with a
     16-byte `TLHD` header, content-cached by SHA-256 in `build/title-hd-cache/`.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
BANNER3D_DIR = REPO_ROOT / "tools" / "port" / "banner3d"
if str(BANNER3D_DIR) not in sys.path:
    sys.path.insert(0, str(BANNER3D_DIR))
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import rom  # noqa: E402
import title_logo  # noqa: E402

TITLE_ARCHIVE_PATH = "a/0/2/6"
BANK_STRIDE = 15

TEX_W = 512
TEX_H = 256
TOP_W = 400
TOP_H = 240

# Exact DS PRESS START canvas: setup=(128,96), OAMs span x=[-44..+43] y=[68..83] -> (84,164)..(171,179)
PS_DS_X = 84
PS_DS_Y = 164
PS_DS_W = 88
PS_DS_H = 16
# Native 400x240 screen placement (1.25x exact scale, centered with x_off=40)
PS_SCREEN_X = 40 + (PS_DS_X * 5) // 4  # 145
PS_SCREEN_Y = (PS_DS_Y * 5) // 4       # 205
PS_NATIVE_W = (PS_DS_W * 5) // 4       # 110
PS_NATIVE_H = (PS_DS_H * 5) // 4       # 20
# Packed inside the unused right strip of the same 512x256 texture atlas
PS_ATLAS_X = 400
PS_ATLAS_Y = 0

HEADER_MAGIC = b"TLHD"
HEADER_VERSION = 1
HEADER_STRUCT = struct.Struct("<4sHHHHHH")  # 16 bytes: magic, ver, psX, psY, psW, psH, flags

VARIANTS: tuple[tuple[int, str], ...] = (
    (0, "logo_b2.bin"),
    (1, "logo_w2.bin"),
    (2, "logo_b1.bin"),
    (3, "logo_w1.bin"),
)

# Bump whenever the upscale/packing algorithm changes so cache auto-invalidates.
CACHE_ALGO_REV = "tlhd-v1-xbrz4x-premul-lanczos"

_OAM_DIMS: dict[tuple[int, int], tuple[int, int]] = {
    (0, 0): (8, 8),
    (0, 1): (16, 16),
    (0, 2): (32, 32),
    (0, 3): (64, 64),
    (1, 0): (16, 8),
    (1, 1): (32, 8),
    (1, 2): (32, 16),
    (1, 3): (64, 32),
    (2, 0): (8, 16),
    (2, 1): (8, 32),
    (2, 2): (16, 32),
    (2, 3): (32, 64),
}

_XBRZ_DRIVER_C = r"""
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <nitro_port_xbrz.h>

/* Reads raw RGBA8 (r,g,b,a byte order) from argv[1] (w x h), runs two 2x xBRZ
 * passes (total 4x), and writes raw RGBA8 (r,g,b,a byte order) to argv[2]. */
int main(int argc, char **argv)
{
    if (argc != 5) {
        fprintf(stderr, "usage: xbrz4x <in.rgba> <out.rgba> <w> <h>\n");
        return 2;
    }
    unsigned w = (unsigned)atoi(argv[3]);
    unsigned h = (unsigned)atoi(argv[4]);
    size_t n0 = (size_t)w * h;
    size_t n1 = n0 * 4u;
    size_t n2 = n1 * 4u;

    uint8_t *raw = (uint8_t *)malloc(n0 * 4u);
    uint32_t *p0 = (uint32_t *)malloc(n0 * sizeof(uint32_t));
    uint32_t *p1 = (uint32_t *)malloc(n1 * sizeof(uint32_t));
    uint32_t *p2 = (uint32_t *)malloc(n2 * sizeof(uint32_t));
    uint8_t *info = (uint8_t *)calloc(n1, 1u);
    uint8_t *outRaw = (uint8_t *)malloc(n2 * 4u);
    if (!raw || !p0 || !p1 || !p2 || !info || !outRaw) {
        fprintf(stderr, "oom\n");
        return 1;
    }

    FILE *fi = fopen(argv[1], "rb");
    if (!fi || fread(raw, 1, n0 * 4u, fi) != n0 * 4u) {
        fprintf(stderr, "read failed\n");
        return 1;
    }
    fclose(fi);

    for (size_t i = 0; i < n0; i++) {
        p0[i] = ((uint32_t)raw[i * 4u + 0u] << 24)
              | ((uint32_t)raw[i * 4u + 1u] << 16)
              | ((uint32_t)raw[i * 4u + 2u] << 8)
              | (uint32_t)raw[i * 4u + 3u];
    }

    NitroPort_Xbrz2x(p0, w, h, NITRO_XBRZ_CLAMP, NITRO_XBRZ_CLAMP, 0, info, p1);
    memset(info, 0, n1);
    NitroPort_Xbrz2x(p1, w * 2u, h * 2u, NITRO_XBRZ_CLAMP, NITRO_XBRZ_CLAMP, 0, info, p2);

    for (size_t i = 0; i < n2; i++) {
        uint32_t c = p2[i];
        outRaw[i * 4u + 0u] = (uint8_t)(c >> 24);
        outRaw[i * 4u + 1u] = (uint8_t)((c >> 16) & 0xFFu);
        outRaw[i * 4u + 2u] = (uint8_t)((c >> 8) & 0xFFu);
        outRaw[i * 4u + 3u] = (uint8_t)(c & 0xFFu);
    }

    FILE *fo = fopen(argv[2], "wb");
    if (!fo || fwrite(outRaw, 1, n2 * 4u, fo) != n2 * 4u) {
        fprintf(stderr, "write failed\n");
        return 1;
    }
    fclose(fo);
    return 0;
}
"""


def _cache_dir() -> Path:
    d = REPO_ROOT / "build" / "title-hd-cache"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _ensure_xbrz_host_tool() -> Path:
    cache = _cache_dir()
    xbrz_c = REPO_ROOT / "3ds_port" / "nitro" / "src" / "port_xbrz.c"
    xbrz_h = REPO_ROOT / "3ds_port" / "nitro" / "include" / "nitro_port_xbrz.h"
    h = hashlib.sha256()
    h.update(xbrz_c.read_bytes())
    h.update(xbrz_h.read_bytes())
    h.update(_XBRZ_DRIVER_C.encode("utf-8"))
    bin_path = cache / f"xbrz4x_host_{h.hexdigest()[:12]}"
    if bin_path.is_file():
        return bin_path

    cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
    if not cc:
        raise RuntimeError("No host C compiler (cc/clang/gcc) found to build xBRZ title upscaler")

    with tempfile.TemporaryDirectory(prefix="xbrz4x_") as td:
        drv = Path(td) / "driver.c"
        drv.write_text(_XBRZ_DRIVER_C, encoding="utf-8")
        tmp_out = cache / f".tmp_{os.getpid()}_{bin_path.name}"
        subprocess.run(
            [
                cc,
                "-O3",
                f"-I{REPO_ROOT / '3ds_port' / 'nitro' / 'include'}",
                str(drv),
                str(xbrz_c),
                "-lm",
                "-o",
                str(tmp_out),
            ],
            check=True,
        )
        tmp_out.replace(bin_path)
    return bin_path


def _xbrz_4x_image(img: Image.Image) -> Image.Image:
    """Upscale an RGBA PIL image 4x using two passes of NitroPort_Xbrz2x."""
    tool = _ensure_xbrz_host_tool()
    rgba = img.convert("RGBA")
    w, h = rgba.size
    with tempfile.TemporaryDirectory(prefix="tlhd_xbrz_") as td:
        in_p = Path(td) / "in.rgba"
        out_p = Path(td) / "out.rgba"
        in_p.write_bytes(rgba.tobytes())
        subprocess.run([str(tool), str(in_p), str(out_p), str(w), str(h)], check=True)
        out_bytes = out_p.read_bytes()
    return Image.frombytes("RGBA", (w * 4, h * 4), out_bytes)


def _premul_lanczos_resize(img: Image.Image, target_size: tuple[int, int]) -> Image.Image:
    """Premultiplied-alpha Lanczos resize to prevent dark/color fringing on transparent edges."""
    rgba = img.convert("RGBA")
    src = rgba.tobytes()
    w, h = rgba.size
    premul = bytearray(len(src))
    for i in range(0, len(src), 4):
        a = src[i + 3]
        if a == 0:
            continue
        if a == 255:
            premul[i] = src[i]
            premul[i + 1] = src[i + 1]
            premul[i + 2] = src[i + 2]
            premul[i + 3] = 255
        else:
            premul[i] = (src[i] * a + 127) // 255
            premul[i + 1] = (src[i + 1] * a + 127) // 255
            premul[i + 2] = (src[i + 2] * a + 127) // 255
            premul[i + 3] = a

    resized = Image.frombytes("RGBA", (w, h), bytes(premul)).resize(target_size, Image.Resampling.LANCZOS)
    rb = resized.tobytes()
    out = bytearray(len(rb))
    for i in range(0, len(rb), 4):
        a = rb[i + 3]
        if a < 4:
            continue
        if a == 255:
            out[i] = rb[i]
            out[i + 1] = rb[i + 1]
            out[i + 2] = rb[i + 2]
            out[i + 3] = 255
        else:
            out[i] = min(255, (rb[i] * 255 + (a >> 1)) // a)
            out[i + 1] = min(255, (rb[i + 1] * 255 + (a >> 1)) // a)
            out[i + 2] = min(255, (rb[i + 2] * 255 + (a >> 1)) // a)
            out[i + 3] = a
    return Image.frombytes("RGBA", target_size, bytes(out))


def decode_logo_canvas(narc: bytes, bank_base: int) -> Image.Image:
    """Decode Sub BG3 title logo (`bank+0..2`) onto its exact 256x192 DS screen canvas."""
    palette = title_logo._parse_nclr(rom.narc_member(narc, bank_base + 2))
    bpp, tiles = title_logo._parse_ncgr(rom.narc_member(narc, bank_base + 0))
    sw, sh, entries = title_logo._parse_nscr(rom.narc_member(narc, bank_base + 1))

    tile_sz = 64 if bpp == 8 else 32
    cols_x = sw // 8
    cols_y = min(sh // 8, 192 // 8)
    rgba = bytearray(256 * 192 * 4)

    for ty in range(cols_y):
        for tx in range(min(cols_x, 256 // 8)):
            idx = ty * cols_x + tx
            if idx >= len(entries):
                continue
            ent = entries[idx]
            tile_id = ent & 0x3FF
            hflip = (ent >> 10) & 1
            vflip = (ent >> 11) & 1
            pal_id = (ent >> 12) & 0xF
            base = tile_id * tile_sz
            if base + tile_sz > len(tiles):
                continue
            for py in range(8):
                sy = 7 - py if vflip else py
                oy = ty * 8 + py
                for px in range(8):
                    sx = 7 - px if hflip else px
                    if bpp == 8:
                        ci = tiles[base + sy * 8 + sx]
                        if ci == 0 or ci >= len(palette):
                            continue
                        r, g, b = palette[ci]
                    else:
                        byte = tiles[base + sy * 4 + (sx >> 1)]
                        ci = (byte >> 4) if (sx & 1) else (byte & 0xF)
                        if ci == 0:
                            continue
                        fi = pal_id * 16 + ci
                        if fi >= len(palette):
                            continue
                        r, g, b = palette[fi]
                    ox = tx * 8 + px
                    o = (oy * 256 + ox) * 4
                    rgba[o] = r
                    rgba[o + 1] = g
                    rgba[o + 2] = b
                    rgba[o + 3] = 255
    return Image.frombytes("RGBA", (256, 192), bytes(rgba))


def decode_press_start_canvas(narc: bytes, bank_base: int) -> Image.Image:
    """Decode Sub OBJ PRESS START (`bank+4..6`, cell 1) onto an exact 88x16 canvas."""
    palette = title_logo._parse_nclr(rom.narc_member(narc, bank_base + 4))
    bpp, tiles = title_logo._parse_ncgr(rom.narc_member(narc, bank_base + 5))
    ncer = title_logo.unlz_nds(rom.narc_member(narc, bank_base + 6))

    tile_sz = 64 if bpp == 8 else 32
    rgba = bytearray(PS_DS_W * PS_DS_H * 4)

    pos = struct.unpack_from("<H", ncer, 0x0C)[0]
    oams: list[tuple[int, int, int, int, int, int, int, int]] = []
    while pos + 8 <= len(ncer):
        mag, sz = struct.unpack_from("<4sI", ncer, pos)
        if mag == b"KBEC":
            ncells, cell_type = struct.unpack_from("<HH", ncer, pos + 8)
            bank_off = struct.unpack_from("<I", ncer, pos + 12)[0]
            cell_start = pos + 8 + bank_off
            rec_sz = 16 if cell_type == 1 else 8
            oam_table = cell_start + ncells * rec_sz
            if ncells >= 2:
                n_oam, _ro_attr, oam_off = struct.unpack_from("<HHI", ncer, cell_start + 1 * rec_sz)
                # Draw back-to-front (higher OAM index first so lower index wins on overlap, matching DS OAM)
                for oi in range(n_oam - 1, -1, -1):
                    a0, a1, a2 = struct.unpack_from("<HHH", ncer, oam_table + oam_off + oi * 6)
                    oy = a0 & 0xFF
                    if oy >= 128:
                        oy -= 256
                    ox = a1 & 0x1FF
                    if ox >= 256:
                        ox -= 512
                    shape = (a0 >> 14) & 3
                    size = (a1 >> 14) & 3
                    hflip = (a1 >> 12) & 1
                    vflip = (a1 >> 13) & 1
                    tid = a2 & 0x3FF
                    pid = (a2 >> 12) & 0xF
                    oams.append((ox, oy, shape, size, hflip, vflip, tid, pid))
            break
        if sz == 0:
            break
        pos += sz

    for ox, oy, shape, size, hflip, vflip, tid, pid in oams:
        ow, oh = _OAM_DIMS.get((shape, size), (8, 8))
        # Screen coords = (128 + ox, 96 + oy); canvas origin = (PS_DS_X, PS_DS_Y)
        cx0 = 128 + ox - PS_DS_X
        cy0 = 96 + oy - PS_DS_Y
        tiles_x = ow // 8
        tiles_y = oh // 8
        for ty in range(tiles_y):
            for tx in range(tiles_x):
                t_idx = tid + ty * tiles_x + tx
                base = t_idx * tile_sz
                if base + tile_sz > len(tiles):
                    continue
                for py in range(8):
                    for px in range(8):
                        lx = tx * 8 + px
                        ly = ty * 8 + py
                        sx = (ow - 1 - lx) if hflip else lx
                        sy = (oh - 1 - ly) if vflip else ly
                        dx = cx0 + sx
                        dy = cy0 + sy
                        if not (0 <= dx < PS_DS_W and 0 <= dy < PS_DS_H):
                            continue
                        if bpp == 8:
                            ci = tiles[base + py * 8 + px]
                            if ci == 0 or ci >= len(palette):
                                continue
                            r, g, b = palette[ci]
                        else:
                            byte = tiles[base + py * 4 + (px >> 1)]
                            ci = (byte >> 4) if (px & 1) else (byte & 0xF)
                            if ci == 0:
                                continue
                            fi = pid * 16 + ci
                            if fi >= len(palette):
                                continue
                            r, g, b = palette[fi]
                        o = (dy * PS_DS_W + dx) * 4
                        rgba[o] = r
                        rgba[o + 1] = g
                        rgba[o + 2] = b
                        rgba[o + 3] = 255
    return Image.frombytes("RGBA", (PS_DS_W, PS_DS_H), bytes(rgba))


def _morton8(lx: int, ly: int) -> int:
    return (
        (lx & 1)
        | ((ly & 1) << 1)
        | ((lx & 2) << 1)
        | ((ly & 2) << 2)
        | ((lx & 4) << 2)
        | ((ly & 4) << 3)
    )


_MORTON8_LUT = tuple(_morton8(x, y) for y in range(8) for x in range(8))


def pack_morton_gpu_rgba8(atlas: Image.Image) -> bytes:
    """Morton-swizzle a 512x256 RGBA image into PICA200 GPU_RGBA8 little-endian bytes.

    Matches `port_compose_pica.c` (`(r<<24)|(g<<16)|(b<<8)|a` -> memory bytes `[a, b, g, r]`)
    with tile row `ty = 0` at image top (`y = 0`, sampled at `v = 1.0`).
    """
    rgba = atlas.convert("RGBA")
    if rgba.size != (TEX_W, TEX_H):
        raise ValueError(f"Expected {TEX_W}x{TEX_H} atlas, got {rgba.size}")
    src = rgba.tobytes()
    out = bytearray(TEX_W * TEX_H * 4)
    tiles_x = TEX_W >> 3
    tiles_y = TEX_H >> 3
    lut = _MORTON8_LUT

    for ty in range(tiles_y):
        y_base = ty << 3
        row_tile_base = ty * tiles_x * 64
        for tx in range(tiles_x):
            x_base = tx << 3
            tile_dst_px = row_tile_base + tx * 64
            for ly in range(8):
                src_row = ((y_base + ly) * TEX_W + x_base) * 4
                lut_row = ly * 8
                for lx in range(8):
                    si = src_row + lx * 4
                    a = src[si + 3]
                    if a == 0:
                        continue
                    di = (tile_dst_px + lut[lut_row + lx]) * 4
                    out[di] = a
                    out[di + 1] = src[si + 2]
                    out[di + 2] = src[si + 1]
                    out[di + 3] = src[si]
    return bytes(out)


def build_variant_blob(
    narc: bytes,
    bank_index: int,
    *,
    preview_path: Path | None = None,
) -> bytes:
    """Build (or load from content cache) one native 400x240 HD title texture blob."""
    bank_base = bank_index * BANK_STRIDE
    h = hashlib.sha256()
    h.update(CACHE_ALGO_REV.encode("utf-8"))
    for k in (0, 1, 2, 4, 5, 6):
        h.update(rom.narc_member(narc, bank_base + k))
    cache_file = _cache_dir() / f"title_b{bank_index}_{h.hexdigest()[:16]}.bin"

    if cache_file.is_file() and preview_path is None:
        return cache_file.read_bytes()

    logo_ds = decode_logo_canvas(narc, bank_base)
    ps_ds = decode_press_start_canvas(narc, bank_base)

    # 4x xBRZ -> premultiplied-alpha Lanczos downsample to exact native 3DS display pixels
    logo_4x = _xbrz_4x_image(logo_ds)
    logo_320 = _premul_lanczos_resize(logo_4x, (320, 240))

    ps_4x = _xbrz_4x_image(ps_ds)
    ps_native = _premul_lanczos_resize(ps_4x, (PS_NATIVE_W, PS_NATIVE_H))

    logo = Image.new("RGBA", (TOP_W, TOP_H))
    logo.paste(logo_320, (40, 0))
    blob = pack_title_overlay(logo, ps_native, preview_path, light=bank_index in (1, 3))
    tmp = cache_file.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_bytes(blob)
    tmp.replace(cache_file)
    return blob


def pack_title_overlay(
    logo: Image.Image, prompt: Image.Image, preview_path: Path | None = None, *, light: bool = False
) -> bytes:
    """Keep the blinking prompt separate from the transparent upper-screen logo."""
    if logo.size != (TOP_W, TOP_H) or prompt.size != (PS_NATIVE_W, PS_NATIVE_H):
        raise ValueError("Invalid native title overlay dimensions")
    atlas = Image.new("RGBA", (TEX_W, TEX_H), (0, 0, 0, 0))
    atlas.paste(logo, (0, 0))
    atlas.paste(prompt, (PS_ATLAS_X, PS_ATLAS_Y))

    if preview_path is not None:
        preview_path.parent.mkdir(parents=True, exist_ok=True)
        bg_col = (245, 245, 245, 255) if light else (12, 14, 20, 255)
        comp = Image.new("RGBA", (TOP_W, TOP_H), bg_col)
        comp.alpha_composite(logo, (0, 0))
        comp.alpha_composite(prompt, (PS_SCREEN_X, PS_SCREEN_Y))
        comp.save(preview_path)

    header = HEADER_STRUCT.pack(
        HEADER_MAGIC,
        HEADER_VERSION,
        PS_SCREEN_X,
        PS_SCREEN_Y,
        PS_NATIVE_W,
        PS_NATIVE_H,
        0,
    )
    return header + pack_morton_gpu_rgba8(atlas)


def stage_title_hd_assets(
    pak_path: Path,
    manifest_path: Path,
    out_dir: Path,
    *,
    preview_dir: Path | None = None,
) -> list[Path]:
    """Generate and stage all available native-res title overlays into `out_dir` (`romfs:/title/`)."""
    _, narc = rom.file_from_pak(pak_path, manifest_path, TITLE_ARCHIVE_PATH)
    n_members = struct.unpack_from("<I", narc, 16 + 8)[0]
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    for bank_idx, fname in VARIANTS:
        if (bank_idx + 1) * BANK_STRIDE > n_members:
            continue
        prev = (preview_dir / fname.replace(".bin", ".png")) if preview_dir else None
        blob = build_variant_blob(narc, bank_idx, preview_path=prev)
        dst = out_dir / fname
        dst.write_bytes(blob)
        written.append(dst)
    print(f"[title-hd] Staged {len(written)} native 400x240 title texture(s) -> {out_dir}")
    return written


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pak", type=Path, required=True, help="Path to black2-nitrofs-1.pak")
    ap.add_argument("--manifest", type=Path, required=True, help="Path to manifest.json")
    ap.add_argument("--out-dir", type=Path, required=True, help="Output directory (e.g. romfs/title)")
    ap.add_argument("--preview-dir", type=Path, default=None, help="Optional PNG preview directory")
    args = ap.parse_args(argv)
    stage_title_hd_assets(args.pak, args.manifest, args.out_dir, preview_dir=args.preview_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
