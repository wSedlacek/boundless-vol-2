#!/usr/bin/env python3
"""End-to-end multi-level Boundless Black 2 Enhanced + Redux -> NDS & New 3DS CIA -> Browser VCDIFF release pipeline.

Multi-level release structure (avoiding redistribution of Cascade White 2's 3D battle backgrounds):
  Level 1 — Main Redux Build (Classic 2D Backgrounds, No 3D BGs):
    • Source ROM: Clean Pokémon Black 2 (USA, Europe).nds (IREO)
    • Target:     Boundless Black 2 Enhanced + Redux without Cascade White 3D BGs (.nds & .cia)
  Level 2 — Full Build + 3D Backgrounds:
    • Source ROM: Cascade White 2 v0.1.82 (.nds, IRDO — user-supplied)
    • Target:     Full Boundless Black 2 Enhanced + Redux with all 84 3D battle backgrounds (.nds & .cia)
    • All 28 MB of Cascade White 3D background assets are copied directly from the user's Cascade White 2 ROM
      via VCDIFF COPY instructions (zero 3D background asset redistribution).

Workflow:
  1. Build (or reuse) both No-3D and Full-3D Enhanced + Redux .nds ROMs (and optional .xdelta chains).
  2. Unless --nds-only, generate verified bw2-3ds recipes and build both No-3D and Full-3D New 3DS .cia packages.
  3. Diff each target against its level's base ROM using `xdelta3 -S none -B 536870912` + gzip
     (browser-native DecompressionStream('gzip')), and round-trip verify every reconstructed output SHA-256 bit-for-bit.
  4. Split into CDN/Pages-friendly chunks (default 80 MB, or single file with --chunk-mb 0)
     and update `web/public/patcher/manifest.json` for the Strategy Guide website.
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from workspace import (  # noqa: E402
    BB2_DOWNLOAD_URL,
    BB2_PATCH_FILENAME,
    BB2_PATCH_SHA256,
    BB2_PATCH_SIZE,
    BB2_PATCH_VERSION,
    BB2_ROM_SHA256,
    BB2_ROM_SIZE,
    CASCADE_W2_SHA256,
    CASCADE_W2_SIZE,
    CASCADE_W2_VERSION,
    CLEAN_B2_SHA1,
    CLEAN_B2_SHA256,
    CLEAN_B2_SIZE,
    find_bw2_3ds as _ws_find_bw2_3ds,
    find_vanilla_black2 as _ws_find_vanilla_black2,
    main_repo_root as detect_main_repo_root,
)

XDELTA_SOURCE_WINDOW = "536870912"

LEVEL1_COMPANION_PATCH = {
    "mode": "chain",
    "id": f"boundless-black-2-v{BB2_PATCH_VERSION}",
    "title": f"Boundless Black 2 v{BB2_PATCH_VERSION} Patch",
    "filename": BB2_PATCH_FILENAME,
    "size": BB2_PATCH_SIZE,
    "sha256": BB2_PATCH_SHA256,
    "stage1OutputSize": BB2_ROM_SIZE,
    "stage1OutputSha256": BB2_ROM_SHA256,
    "stage1OutputLabel": f"Boundless Black 2 v{BB2_PATCH_VERSION}",
    "downloadUrl": BB2_DOWNLOAD_URL,
    "downloadLabel": "Boundless Black 2 Download",
    "description": (
        f"Stage 1 applies your {BB2_PATCH_FILENAME} onto clean Black 2 locally, then Stage 2 layers our "
        "lightweight Enhanced + Redux delta on top — zero Boundless Black 2 v1.1.0 or 3D BG assets redistributed."
    ),
}

LEVEL2_COMPANION_PATCH = {
    "mode": "composite",
    "id": f"boundless-black-2-v{BB2_PATCH_VERSION}",
    "title": f"Boundless Black 2 v{BB2_PATCH_VERSION} Patch",
    "filename": BB2_PATCH_FILENAME,
    "size": BB2_PATCH_SIZE,
    "sha256": BB2_PATCH_SHA256,
    "downloadUrl": BB2_DOWNLOAD_URL,
    "downloadLabel": "Boundless Black 2 Download",
    "description": (
        f"3-way merged directly alongside your Cascade White 2 v{CASCADE_W2_VERSION} ROM in a single pass — "
        "copies 3D battle backgrounds from Cascade White 2 and Boundless assets from your BB2 patch without redistributing either."
    ),
}

LEVEL2_INPUT_HINT = (
    f"Supply both your Cascade White 2 v{CASCADE_W2_VERSION} .nds ROM and {BB2_PATCH_FILENAME}. "
    "The browser performs a 1-pass 3-way merge across both files — zero 3D background or Boundless Black 2 base assets are redistributed."
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(2 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def run_cmd(cmd: list[str], *, cwd: Path | None = None, env: dict[str, str] | None = None) -> None:
    print(f"+ {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=cwd, env=env, check=True)


def find_pokebw3ds(explicit: str | None) -> Path:
    found = _ws_find_bw2_3ds(explicit)
    if found is None:
        raise FileNotFoundError(
            "Could not locate bw2-3ds (or pokebw-3ds) repo. Pass --bw2-3ds /path/to/bw2-3ds or set BW2_3DS_DIR."
        )
    return found


def find_vanilla_black2(explicit: str | None) -> Path:
    found = _ws_find_vanilla_black2(explicit)
    if found is None:
        raise FileNotFoundError(
            "Could not locate clean Pokémon Black 2 (USA, Europe).nds. Pass --vanilla-rom or set BLACK2_ROM."
        )
    return found


def find_cascade_white2(explicit: str | None, search_roots: list[Path]) -> Path | None:
    if explicit:
        p = Path(explicit).expanduser()
        if p.is_file():
            return p.resolve()
    for base in search_roots:
        cand = base / "roms" / "cascade_white.nds"
        if cand.is_file():
            return cand.resolve()
    return None


def find_boundless_black2_rom(explicit: str | None, search_roots: list[Path]) -> Path | None:
    if explicit:
        p = Path(explicit).expanduser()
        if p.is_file():
            return p.resolve()
    for base in search_roots:
        cand = base / "roms" / "boundless_black2.nds"
        if cand.is_file():
            return cand.resolve()
    return None


def find_boundless_black2_patch(explicit: str | None, search_roots: list[Path]) -> Path | None:
    if explicit:
        p = Path(explicit).expanduser()
        if p.is_file():
            return p.resolve()
    for base in search_roots:
        cand = base / "patches" / "upstream" / BB2_PATCH_FILENAME
        if cand.is_file():
            return cand.resolve()
    return None


def find_latest_xdelta(pattern: str, fallback_roots: list[Path]) -> Path | None:
    for base in fallback_roots:
        out_dir = base / "output"
        if not out_dir.is_dir():
            continue
        matches = sorted(out_dir.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
        if matches:
            return matches[0].resolve()
    return None


def find_built_rom(rel_path: str, search_roots: list[Path]) -> Path | None:
    for base in search_roots:
        cand = base / rel_path
        if cand.is_file():
            return cand.resolve()
    return None


def detect_base_version() -> str:
    manifest = ROOT / "patches" / "manifest.json"
    if manifest.is_file():
        m = re.search(r"boundless-black-2-v(\d+\.\d+\.\d+)\.xdelta", manifest.read_text(encoding="utf-8"))
        if m:
            return m.group(1)
    return "1.1.0"


def detect_version_from_patch_name(patch_path: Path | None, redux: bool) -> str:
    ver = detect_base_version()
    if patch_path is not None:
        m = re.search(r"v(\d+\.\d+\.\d+)", patch_path.name)
        if m:
            ver = m.group(1)
    return f"{ver}-enhanced-redux" if redux else f"{ver}-enhanced"


def generate_recipe(
    *,
    pokebw3ds: Path,
    vanilla_rom: Path,
    base_xdelta: Path,
    redux_xdelta: Path | None,
    recipe_out: Path,
    content_version: str,
    banner_mode: str,
    variant_id: str = "boundless-b2-cascade",
    has_3d_bgs: bool = True,
) -> Path:
    """Build a verified pokebw-3ds compat recipe JSON pointing at our latest patches."""
    sys.path.insert(0, str(pokebw3ds / "tools"))
    import cia_inputs  # type: ignore

    print(f"Applying patch chain into temporary workspace for {variant_id}...", flush=True)
    with tempfile.TemporaryDirectory(prefix="bb2_recipe_") as td:
        td_path = Path(td)
        base_out = td_path / "stage0_base.nds"
        cia_inputs.apply_xdelta(vanilla_rom, base_xdelta, base_out)
        base_out_sha = sha256_file(base_out)

        patches = [
            {
                "id": f"boundless-b2-{content_version}-base",
                "format": "xdelta",
                "path": str(base_xdelta.resolve()),
                "patch_sha256": sha256_file(base_xdelta),
                "input_sha256": CLEAN_B2_SHA256,
                "output_sha256": base_out_sha,
            }
        ]
        final_rom_path = base_out
        final_sha = base_out_sha

        if redux_xdelta is not None:
            redux_out = td_path / "stage1_redux.nds"
            cia_inputs.apply_xdelta(base_out, redux_xdelta, redux_out)
            final_rom_path = redux_out
            final_sha = sha256_file(redux_out)
            patches.append(
                {
                    "id": "boundless-b2-redux" if has_3d_bgs else "boundless-b2-redux-no3d",
                    "format": "xdelta",
                    "path": str(redux_xdelta.resolve()),
                    "patch_sha256": sha256_file(redux_xdelta),
                    "input_sha256": base_out_sha,
                    "output_sha256": final_sha,
                }
            )

        base_bytes = vanilla_rom.read_bytes()
        patched_bytes = final_rom_path.read_bytes()
        analysis = cia_inputs.analyze_nds_compatibility(base_bytes, patched_bytes)
        exec_hashes: dict[str, str] = {}
        for comp_key, info in sorted(analysis["executable_changes"].items()):
            h = info.get("patched_sha256")
            if h:
                exec_hashes[comp_key] = h

    title_long = (
        "Pokemon Boundless Black 2 Enhanced Redux"
        if redux_xdelta
        else "Pokemon Boundless Black 2 Enhanced"
    )
    if has_3d_bgs:
        title_long = f"{title_long} (3D BGs)"

    recipe = {
        "schema_version": 1,
        "game_id": "black2",
        "variant_id": variant_id,
        "content_version": content_version,
        "save": {
            "dir": "sdmc:/3ds/pokebw-3ds/boundless-b2",
            "schema": "bw2-boundless-1m",
            "size_bytes": 1048576,
        },
        "presentation": {
            "title_short": "Boundless Black 2",
            "title_long": title_long,
            "publisher": "pokebw-3ds",
            "banner_mode": banner_mode,
            "kyurem": "black",
        },
        "base_rom": {
            "game": "black2",
            "sha256": CLEAN_B2_SHA256,
            "sha1": CLEAN_B2_SHA1,
        },
        "patches": patches,
        "expected_final_sha256": final_sha,
        "compatibility_package": {
            "id": "boundless-b2",
            "version": content_version,
            "mode": "compat-package",
            "allow_executable_changes": True,
            "expected_executable_sha256": exec_hashes,
            "resource_limits": {"max_nitrofs_files": 512},
        },
        "unique_id": "0xB2D61",
        "title_id": "000400000B2D6100",
        "product_code": "CTR-H-BB2C",
    }

    recipe_out.parent.mkdir(parents=True, exist_ok=True)
    recipe_out.write_text(json.dumps(recipe, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote verified recipe: {recipe_out} ({len(exec_hashes)} pinned exec components)", flush=True)
    return recipe_out


def build_vcdiff_gz(
    *,
    xdelta3_bin: str,
    source_path: Path,
    target_path: Path,
    out_gz_path: Path,
    gzip_level: int = 6,
    also_desktop_xdelta: Path | None = None,
) -> tuple[int, int, str]:
    """Generate browser-compatible `xdelta3 -S none -B 512M` + gzip, and round-trip verify."""
    out_gz_path.parent.mkdir(parents=True, exist_ok=True)
    raw_vcdiff = out_gz_path.with_suffix("")  # strip .gz
    target_sha = sha256_file(target_path)

    print(f"Generating browser VCDIFF (-9 -S none): {source_path.name} -> {target_path.name} ...", flush=True)
    run_cmd([
        xdelta3_bin,
        "-f",
        "-e",
        "-9",
        "-S",
        "none",
        "-B",
        XDELTA_SOURCE_WINDOW,
        "-s",
        str(source_path),
        str(target_path),
        str(raw_vcdiff),
    ])
    raw_size = raw_vcdiff.stat().st_size

    print(f"Compressing VCDIFF with gzip -{gzip_level} ...", flush=True)
    with raw_vcdiff.open("rb") as fin, out_gz_path.open("wb") as fout:
        with gzip.GzipFile(filename="", mode="wb", compresslevel=gzip_level, mtime=0, fileobj=fout) as gz:
            shutil.copyfileobj(fin, gz, length=2 * 1024 * 1024)

    gz_size = out_gz_path.stat().st_size
    gz_sha = sha256_file(out_gz_path)

    # Round-trip verify through gunzip + xdelta3 decode!
    print(f"Round-trip verifying {out_gz_path.name} against {source_path.name} ...", flush=True)
    with tempfile.TemporaryDirectory(prefix="bb2_verify_") as td:
        verify_vcdiff = Path(td) / "verify.vcdiff"
        verify_out = Path(td) / "verify.out"
        with gzip.open(out_gz_path, "rb") as gz_in, verify_vcdiff.open("wb") as v_out:
            shutil.copyfileobj(gz_in, v_out, length=2 * 1024 * 1024)
        run_cmd([
            xdelta3_bin,
            "-f",
            "-d",
            "-B",
            XDELTA_SOURCE_WINDOW,
            "-s",
            str(source_path),
            str(verify_vcdiff),
            str(verify_out),
        ])
        actual_sha = sha256_file(verify_out)
        if actual_sha != target_sha:
            raise RuntimeError(
                f"Round-trip SHA-256 mismatch! Expected {target_sha}, got {actual_sha}"
            )
    print(f"  ✓ Verified bit-for-bit identical ({target_sha[:16]}…): {gz_size / 1048576:.2f} MB gz ({raw_size / 1048576:.2f} MB raw)", flush=True)

    raw_vcdiff.unlink(missing_ok=True)

    if also_desktop_xdelta is not None:
        print(f"Generating desktop LZMA xdelta: {also_desktop_xdelta.name} ...", flush=True)
        run_cmd([
            xdelta3_bin,
            "-f",
            "-e",
            "-B",
            XDELTA_SOURCE_WINDOW,
            "-s",
            str(source_path),
            str(target_path),
            str(also_desktop_xdelta),
        ])

    return gz_size, raw_size, gz_sha


def split_into_parts(
    gz_path: Path,
    dest_dir: Path,
    url_prefix: str,
    chunk_mb: int,
) -> list[dict]:
    """Split a .vcdiff.gz into <=chunk_mb parts (or copy whole if chunk_mb <= 0)."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    total = gz_path.stat().st_size
    chunk_bytes = chunk_mb * 1024 * 1024 if chunk_mb > 0 else total
    parts: list[dict] = []

    if chunk_mb <= 0 or total <= chunk_bytes:
        out_file = dest_dir / gz_path.name
        if out_file.resolve() != gz_path.resolve():
            shutil.copy2(gz_path, out_file)
        parts.append({
            "url": f"{url_prefix.rstrip('/')}/{out_file.name}",
            "size": total,
            "sha256": sha256_file(out_file),
        })
        return parts

    idx = 0
    with gz_path.open("rb") as fin:
        while True:
            part_name = f"{gz_path.name}.part{idx:02d}"
            part_path = dest_dir / part_name
            written = 0
            h = hashlib.sha256()
            with part_path.open("wb") as fout:
                while written < chunk_bytes:
                    buf = fin.read(min(2 * 1024 * 1024, chunk_bytes - written))
                    if not buf:
                        break
                    fout.write(buf)
                    h.update(buf)
                    written += len(buf)
            if written == 0:
                part_path.unlink(missing_ok=True)
                break
            parts.append({
                "url": f"{url_prefix.rstrip('/')}/{part_name}",
                "size": written,
                "sha256": h.hexdigest(),
            })
            idx += 1
    return parts


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bw2-3ds", "--pokebw3ds", dest="pokebw3ds", default=None, help="Path to local bw2-3ds repository")
    p.add_argument("--vanilla-rom", default=None, help="Path to clean Pokémon Black 2 (USA, Europe).nds")
    p.add_argument("--bb2-rom", default=None, help="Path to Boundless Black 2 v1.1.0 .nds ROM (default: roms/boundless_black2.nds)")
    p.add_argument("--bb2-patch", default=None, help=f"Path to {BB2_PATCH_FILENAME} (default: patches/upstream/{BB2_PATCH_FILENAME})")
    p.add_argument("--cascade-rom", default=None, help="Path to Cascade White 2 v0.1.82 .nds ROM (default: roms/cascade_white.nds)")
    p.add_argument("--xdelta3", default="xdelta3", help="Path to xdelta3 binary")
    p.add_argument("--nds-only", action="store_true", help="Emit multi-level NDS ROM web patches only (skip 3DS CIA builds)")
    p.add_argument("--skip-nds-build", action="store_true", help="Reuse existing ROMs/xdeltas instead of running `make`")
    p.add_argument("--skip-cia-build", action="store_true", help="Reuse existing CIAs in bw2-3ds instead of invoking build_cia.py")
    p.add_argument("--existing-cia", "--existing-cia-3d", dest="existing_cia_3d", default=None, help="Diff an already-built Full-3D .cia directly against Cascade White 2")
    p.add_argument("--existing-cia-no3d", default=None, help="Diff an already-built No-3D .cia directly against clean Black 2")
    p.add_argument("--rebuild-elf", action="store_true", help="Rebuild bw2-3ds native resident ELF before packaging CIA")
    p.add_argument("--no-redux", action="store_true", help="Build Layer 1 Base Enhanced without Redux layer")
    p.add_argument("--no-texcache", action="store_true", help="Pass --no-texcache to bw2-3ds/tools/build_cia.py (~16 MB smaller delta)")
    p.add_argument("--no-hd-intro", action="store_true", help="Pass --no-hd-intro to bw2-3ds/tools/build_cia.py (~10 MB smaller delta)")
    p.add_argument("--banner", choices=("3d", "flat"), default="3d", help="3DS HOME Menu banner mode (default: 3d)")
    p.add_argument("--include-vanilla-cia", action="store_true", help="Also emit delta for stock vanilla pokebw2.cia if present")
    p.add_argument("--include-nds", action="store_true", help="Also emit browser deltas for Level 1 (No-3D) & Level 2 (Full 3D) .nds ROMs")
    p.add_argument("--also-desktop-xdelta", action="store_true", help="Also write standard LZMA .xdelta alongside .vcdiff.gz")
    p.add_argument("--chunk-mb", type=int, default=80, help="Split .vcdiff.gz into N-MB chunks (0 = single file for R2/S3; default: 80)")
    p.add_argument("--gzip-level", type=int, default=6, help="Gzip level 1..9 (default: 6)")
    p.add_argument("--base-url", default="", help="Optional CDN/R2 base URL written into web/public/patcher/manifest.json")
    p.add_argument("--stage-web-public", action="store_true", help="Also copy chunks into web/public/patcher/releases/<ver>/ for local preview")
    p.add_argument("--version", default=None, help="Override release version label (default: auto-detected)")
    return p.parse_args()


def _build_single_cia(
    *,
    pokebw3ds: Path,
    vanilla_rom: Path,
    base_xdelta: Path,
    redux_xdelta: Path | None,
    recipe_path: Path,
    content_version: str,
    banner_mode: str,
    variant_id: str,
    has_3d_bgs: bool,
    rebuild_elf: bool,
    no_texcache: bool,
    no_hd_intro: bool,
) -> Path:
    generate_recipe(
        pokebw3ds=pokebw3ds,
        vanilla_rom=vanilla_rom,
        base_xdelta=base_xdelta,
        redux_xdelta=redux_xdelta,
        recipe_out=recipe_path,
        content_version=content_version,
        banner_mode=banner_mode,
        variant_id=variant_id,
        has_3d_bgs=has_3d_bgs,
    )
    elf_path = pokebw3ds / "build" / "project" / "black2-boundless-b2" / "resident" / "black2-resident.elf"
    if rebuild_elf or not elf_path.is_file():
        print("Building native 3DS resident ELF in bw2-3ds...", flush=True)
        run_cmd(
            [sys.executable, "tools/build_sdk.py", "--game", "black2", "--stage", "resident", "--compat", "boundless-b2"],
            cwd=pokebw3ds,
        )

    cia_cmd = [
        sys.executable,
        "tools/build_cia.py",
        "--recipe",
        str(recipe_path),
        "--rom",
        str(vanilla_rom),
        "--banner",
        banner_mode,
    ]
    if no_texcache:
        cia_cmd.append("--no-texcache")
    if no_hd_intro:
        cia_cmd.append("--no-hd-intro")
    run_cmd(cia_cmd, cwd=pokebw3ds)

    built_cia = pokebw3ds / "build" / "cia-variants" / variant_id / f"{variant_id}.cia"
    if not built_cia.is_file():
        raise FileNotFoundError(f"Expected built CIA not found at {built_cia}")
    return built_cia


def main() -> int:
    args = parse_args()
    vanilla_rom = find_vanilla_black2(args.vanilla_rom)
    vanilla_sha = sha256_file(vanilla_rom)
    if vanilla_sha != CLEAN_B2_SHA256:
        raise RuntimeError(
            f"Vanilla Black 2 ROM SHA-256 mismatch!\n"
            f"  File:     {vanilla_rom}\n"
            f"  Actual:   {vanilla_sha}\n"
            f"  Expected: {CLEAN_B2_SHA256} (Clean Pokémon Black 2 USA/Europe)"
        )
    print(f"Verified Level 1 base ROM (Black 2): {vanilla_rom} ({vanilla_sha[:16]}…)", flush=True)

    main_root = detect_main_repo_root()
    search_roots = [ROOT] + ([main_root] if main_root and main_root != ROOT else [])

    bb2_patch = find_boundless_black2_patch(args.bb2_patch, search_roots)
    if bb2_patch is None:
        raise FileNotFoundError(
            f"Could not locate {BB2_PATCH_FILENAME} in patches/upstream/. Pass --bb2-patch."
        )
    bb2_patch_sha = sha256_file(bb2_patch)
    if bb2_patch_sha != BB2_PATCH_SHA256:
        raise RuntimeError(
            f"Boundless Black 2 patch SHA-256 mismatch!\n"
            f"  File:     {bb2_patch}\n"
            f"  Actual:   {bb2_patch_sha}\n"
            f"  Expected: {BB2_PATCH_SHA256} ({BB2_PATCH_FILENAME})"
        )
    print(f"Verified companion patch ({BB2_PATCH_FILENAME}): {bb2_patch} ({bb2_patch_sha[:16]}…)", flush=True)

    bb2_rom = find_boundless_black2_rom(args.bb2_rom, search_roots)
    if bb2_rom is None:
        raise FileNotFoundError(
            "Missing roms/boundless_black2.nds. Run `make base-roms` or pass --bb2-rom."
        )
    bb2_rom_sha = sha256_file(bb2_rom)
    if bb2_rom_sha != BB2_ROM_SHA256:
        raise RuntimeError(
            f"Boundless Black 2 v{BB2_PATCH_VERSION} ROM SHA-256 mismatch!\n"
            f"  File:     {bb2_rom}\n"
            f"  Actual:   {bb2_rom_sha}\n"
            f"  Expected: {BB2_ROM_SHA256}"
        )
    print(f"Verified Level 1 Stage-1 base ROM (Boundless Black 2 v{BB2_PATCH_VERSION}): {bb2_rom} ({bb2_rom_sha[:16]}…)", flush=True)

    cascade_rom = find_cascade_white2(args.cascade_rom, search_roots)
    if cascade_rom is not None:
        cw_sha = sha256_file(cascade_rom)
        if cw_sha != CASCADE_W2_SHA256:
            raise RuntimeError(
                f"Cascade White 2 ROM SHA-256 mismatch!\n"
                f"  File:     {cascade_rom}\n"
                f"  Actual:   {cw_sha}\n"
                f"  Expected: {CASCADE_W2_SHA256} (Cascade White 2 v{CASCADE_W2_VERSION})"
            )
        print(f"Verified Level 2 base ROM (Cascade White 2 v{CASCADE_W2_VERSION}): {cascade_rom} ({cw_sha[:16]}…)", flush=True)
    else:
        print(
            f"WARNING: Cascade White 2 ROM not found (roms/cascade_white.nds). "
            f"Run `make base-roms` or pass --cascade-rom to emit Level 2 (+3D BGs) patches.",
            flush=True,
        )

    use_existing_cias = bool(args.existing_cia_no3d or args.existing_cia_3d)
    emit_nds = args.nds_only or args.include_nds
    emit_cia = not args.nds_only

    # Step 1: Build latest No-3D and Full-3D ROMs (and xdeltas when building CIAs)
    if not use_existing_cias and not args.skip_nds_build:
        if args.nds_only:
            targets = (
                ["payload", "rom-no3d", "verify-no3d", "rom", "verify"]
                if args.no_redux
                else ["payload", "rom-no3d", "redux-no3d", "verify-redux-no3d", "rom", "redux", "verify-redux"]
            )
        else:
            targets = (
                ["all", "rom-no3d", "verify-no3d"]
                if args.no_redux
                else ["all", "redux-xdelta", "rom-no3d", "redux-no3d-xdelta"]
            )
        print(f"Building latest multi-level ROMs in {ROOT}: make {' '.join(targets)} ...", flush=True)
        run_cmd(["make", *targets], cwd=ROOT)

    content_version = args.version or detect_version_from_patch_name(None, redux=not args.no_redux)
    now_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    release_dir = ROOT / "output" / "cia-release" / content_version
    release_dir.mkdir(parents=True, exist_ok=True)
    parts_dir = release_dir / "web-chunks"
    rel_url_prefix = f"./patcher/releases/{content_version}"

    releases_manifest: list[dict] = []
    is_redux = not args.no_redux
    label_core = "Boundless Black 2 Enhanced + Redux" if is_redux else "Boundless Black 2 Enhanced"
    fname_core = "boundless-black2-enhanced-redux" if is_redux else "boundless-black2-enhanced"

    # Build temporary concatenated 3-way merge source [CascadeWhite2.nds || boundless-black-2-v1.1.0.xdelta]
    # whenever Cascade White 2 is available (total ~377.2 MB <= 512 MB xdelta3 window).
    with tempfile.TemporaryDirectory(prefix="bb2_composite_") as composite_td:
        composite_src: Path | None = None
        if cascade_rom is not None:
            composite_src = Path(composite_td) / "cw2_plus_bb2patch.bin"
            print(
                f"Preparing 3-way merge source [{cascade_rom.name} || {bb2_patch.name}] "
                f"({(cascade_rom.stat().st_size + bb2_patch.stat().st_size) / 1048576:.1f} MB)...",
                flush=True,
            )
            with composite_src.open("wb") as fout:
                for src_part in (cascade_rom, bb2_patch):
                    with src_part.open("rb") as fin:
                        shutil.copyfileobj(fin, fout, length=4 * 1024 * 1024)

        # ------------------------------------------------------------------
        # NDS ROM Multi-Level Releases
        #   Level 1: Chained (Black 2 + BB2 v1.1.0 patch -> Stage 1 -> our No-3D delta)
        #   Level 2: 3-Way Merge ([Cascade White 2 || BB2 v1.1.0 patch] -> our Full 3D delta)
        # ------------------------------------------------------------------
        if emit_nds:
            no3d_rel = "build/bb2_enhanced_redux_no3d.nds" if is_redux else "roms/boundless_black2_enhanced_no3d.nds"
            full3d_rel = "build/bb2_enhanced_redux.nds" if is_redux else "roms/boundless_black2_enhanced.nds"

            no3d_nds = find_built_rom(no3d_rel, search_roots)
            if no3d_nds is None:
                raise FileNotFoundError(f"Missing No-3D NDS ROM ({no3d_rel}). Run `make rom-no3d redux-no3d` first.")

            no3d_nds_name = f"{fname_core}.nds"
            no3d_gz = release_dir / f"{no3d_nds_name}.vcdiff.gz"
            no3d_desktop = (release_dir / f"{no3d_nds_name}.xdelta") if args.also_desktop_xdelta else None
            n1_gz, n1_raw, n1_sha = build_vcdiff_gz(
                xdelta3_bin=args.xdelta3,
                source_path=bb2_rom,
                target_path=no3d_nds,
                out_gz_path=no3d_gz,
                gzip_level=args.gzip_level,
                also_desktop_xdelta=no3d_desktop,
            )
            n1_parts = split_into_parts(no3d_gz, parts_dir, rel_url_prefix, args.chunk_mb)
            releases_manifest.append({
                "id": "boundless-b2-redux-no3d-nds",
                "title": f"{label_core} (DS ROM)",
                "subtitle": f"Main Redux build with classic 2D battle backgrounds — chains your {BB2_PATCH_FILENAME} onto clean Pokémon Black 2, then applies our lightweight delta.",
                "badge": "NDS .ROM",
                "version": content_version,
                "platform": "nds-rom",
                "featured": args.nds_only,
                "level": 1,
                "levelLabel": "Level 1 · No 3D BGs",
                "has3dBackgrounds": False,
                "companionPatch": LEVEL1_COMPANION_PATCH,
                "builtAt": now_iso,
                "outputFilename": no3d_nds_name,
                "outputSize": no3d_nds.stat().st_size,
                "outputSha256": sha256_file(no3d_nds),
                "expectedInputTitle": "Pokémon Black 2 (USA, Europe).nds",
                "expectedInputGameCode": "IREO",
                "expectedInputSize": CLEAN_B2_SIZE,
                "expectedInputSha256": CLEAN_B2_SHA256,
                "patchSize": n1_gz,
                "patchUncompressedSize": n1_raw,
                "patchSha256": n1_sha,
                "parts": n1_parts,
                "highlights": [
                    "Main Redux build — classic 2D battle backgrounds (zero BB2 v1.1.0 or 3D BG redistribution)",
                    "All 18 Layer 1 engine features, Battle Scan, Enemy AI, DexNav, OST & 27 Redux NARCs",
                    f"Tiny Stage 2 delta over Boundless Black 2 v{BB2_PATCH_VERSION} ({n1_gz / 1048576:.1f} MB → {no3d_nds.stat().st_size / 1048576:.1f} MB .nds)",
                ],
            })

            full3d_nds = find_built_rom(full3d_rel, search_roots)
            if full3d_nds is not None and composite_src is not None:
                full3d_nds_name = f"{fname_core}-3d.nds"
                full3d_gz = release_dir / f"{full3d_nds_name}.vcdiff.gz"
                full3d_desktop = (release_dir / f"{full3d_nds_name}.xdelta") if args.also_desktop_xdelta else None
                n2_gz, n2_raw, n2_sha = build_vcdiff_gz(
                    xdelta3_bin=args.xdelta3,
                    source_path=composite_src,
                    target_path=full3d_nds,
                    out_gz_path=full3d_gz,
                    gzip_level=args.gzip_level,
                    also_desktop_xdelta=full3d_desktop,
                )
                n2_parts = split_into_parts(full3d_gz, parts_dir, rel_url_prefix, args.chunk_mb)
                releases_manifest.append({
                    "id": "boundless-b2-redux-3d-nds",
                    "title": f"{label_core} + 3D Backgrounds (DS ROM)",
                    "subtitle": f"Full build with all 84 animated 3D battle backgrounds — 3-way merges your Cascade White 2 v{CASCADE_W2_VERSION} ROM + {BB2_PATCH_FILENAME} + our delta in one pass.",
                    "badge": "NDS .ROM",
                    "version": content_version,
                    "platform": "nds-rom",
                    "featured": False,
                    "level": 2,
                    "levelLabel": "Level 2 · +3D BGs",
                    "has3dBackgrounds": True,
                    "inputHint": LEVEL2_INPUT_HINT,
                    "companionPatch": LEVEL2_COMPANION_PATCH,
                    "builtAt": now_iso,
                    "outputFilename": full3d_nds_name,
                    "outputSize": full3d_nds.stat().st_size,
                    "outputSha256": sha256_file(full3d_nds),
                    "expectedInputTitle": f"Cascade White 2 v{CASCADE_W2_VERSION} (.nds)",
                    "expectedInputGameCode": "IRDO",
                    "expectedInputSize": CASCADE_W2_SIZE,
                    "expectedInputSha256": CASCADE_W2_SHA256,
                    "patchSize": n2_gz,
                    "patchUncompressedSize": n2_raw,
                    "patchSha256": n2_sha,
                    "parts": n2_parts,
                    "highlights": [
                        f"True 3-way merge: copies 84 3D battle backgrounds from Cascade White 2 & Boundless assets from {BB2_PATCH_FILENAME}",
                        "Identical 1 MiB save compatibility with Level 1 (toggle 3D Backdrops anytime in Options)",
                        f"3-way merge delta ({n2_gz / 1048576:.1f} MB → {full3d_nds.stat().st_size / 1048576:.1f} MB .nds)",
                    ],
                })

        # ------------------------------------------------------------------
        # New 3DS CIA Multi-Level Releases
        # ------------------------------------------------------------------
        if emit_cia:
            pokebw3ds = find_pokebw3ds(args.pokebw3ds)
            print(f"Using bw2-3ds repo: {pokebw3ds}", flush=True)
            cia_title_id = "000400000B2D6100"
            cia_save_dir = "sdmc:/3ds/pokebw-3ds/boundless-b2"

            built_cia_no3d: Path | None = None
            built_cia_3d: Path | None = None

            if args.existing_cia_no3d:
                built_cia_no3d = Path(args.existing_cia_no3d).expanduser().resolve()
                if not built_cia_no3d.is_file():
                    raise FileNotFoundError(f"Existing No-3D CIA not found: {built_cia_no3d}")
            if args.existing_cia_3d:
                built_cia_3d = Path(args.existing_cia_3d).expanduser().resolve()
                if not built_cia_3d.is_file():
                    raise FileNotFoundError(f"Existing Full-3D CIA not found: {built_cia_3d}")

            if not use_existing_cias:
                base_no3d_xdelta = find_latest_xdelta("boundless-black-2-*-enhanced-no3d-from-black2.xdelta", search_roots)
                redux_no3d_xdelta = None if args.no_redux else find_latest_xdelta("boundless-black2-redux-no3d.xdelta", search_roots)
                base_3d_xdelta = find_latest_xdelta("boundless-black-2-*-with-cascade-features-from-black2.xdelta", search_roots)
                redux_3d_xdelta = None if args.no_redux else find_latest_xdelta("boundless-black2-redux.xdelta", search_roots)

                if args.skip_cia_build:
                    cand_no3d = pokebw3ds / "build" / "cia-variants" / "boundless-b2-no3d" / "boundless-b2-no3d.cia"
                    cand_3d = pokebw3ds / "build" / "cia-variants" / "boundless-b2-cascade" / "boundless-b2-cascade.cia"
                    if cand_no3d.is_file():
                        built_cia_no3d = cand_no3d
                    if cand_3d.is_file():
                        built_cia_3d = cand_3d
                else:
                    elf_rebuilt = False
                    if base_no3d_xdelta is not None:
                        built_cia_no3d = _build_single_cia(
                            pokebw3ds=pokebw3ds,
                            vanilla_rom=vanilla_rom,
                            base_xdelta=base_no3d_xdelta,
                            redux_xdelta=redux_no3d_xdelta,
                            recipe_path=ROOT / "build" / "release-cia" / "recipe-boundless-b2-no3d.json",
                            content_version=content_version,
                            banner_mode=args.banner,
                            variant_id="boundless-b2-no3d",
                            has_3d_bgs=False,
                            rebuild_elf=args.rebuild_elf,
                            no_texcache=args.no_texcache,
                            no_hd_intro=args.no_hd_intro,
                        )
                        elf_rebuilt = True
                    if base_3d_xdelta is not None and composite_src is not None:
                        built_cia_3d = _build_single_cia(
                            pokebw3ds=pokebw3ds,
                            vanilla_rom=vanilla_rom,
                            base_xdelta=base_3d_xdelta,
                            redux_xdelta=redux_3d_xdelta,
                            recipe_path=ROOT / "build" / "release-cia" / "recipe-boundless-b2.json",
                            content_version=content_version,
                            banner_mode=args.banner,
                            variant_id="boundless-b2-cascade",
                            has_3d_bgs=True,
                            rebuild_elf=args.rebuild_elf and not elf_rebuilt,
                            no_texcache=args.no_texcache,
                            no_hd_intro=args.no_hd_intro,
                        )

            # Emit Level 1 No-3D CIA (Stage 1: Black 2 + BB2 patch -> Stage 2: our delta)
            if built_cia_no3d is not None:
                cia1_name = f"{fname_core}.cia"
                cia1_gz = release_dir / f"{cia1_name}.vcdiff.gz"
                cia1_desktop = (release_dir / f"{cia1_name}.xdelta") if args.also_desktop_xdelta else None
                c1_gz, c1_raw, c1_sha = build_vcdiff_gz(
                    xdelta3_bin=args.xdelta3,
                    source_path=bb2_rom,
                    target_path=built_cia_no3d,
                    out_gz_path=cia1_gz,
                    gzip_level=args.gzip_level,
                    also_desktop_xdelta=cia1_desktop,
                )
                c1_parts = split_into_parts(cia1_gz, parts_dir, rel_url_prefix, args.chunk_mb)
                releases_manifest.insert(0, {
                    "id": "boundless-b2-redux-no3d-cia",
                    "title": f"{label_core} (New 3DS)",
                    "subtitle": f"Main native New 3DS widescreen build with classic 2D battle backgrounds — chains your {BB2_PATCH_FILENAME} onto clean Pokémon Black 2, then applies our delta.",
                    "badge": "New 3DS .CIA",
                    "version": content_version,
                    "platform": "3ds-cia",
                    "featured": True,
                    "level": 1,
                    "levelLabel": "Level 1 · No 3D BGs",
                    "has3dBackgrounds": False,
                    "companionPatch": LEVEL1_COMPANION_PATCH,
                    "builtAt": now_iso,
                    "outputFilename": cia1_name,
                    "outputSize": built_cia_no3d.stat().st_size,
                    "outputSha256": sha256_file(built_cia_no3d),
                    "expectedInputTitle": "Pokémon Black 2 (USA, Europe).nds",
                    "expectedInputGameCode": "IREO",
                    "expectedInputSize": CLEAN_B2_SIZE,
                    "expectedInputSha256": CLEAN_B2_SHA256,
                    "patchSize": c1_gz,
                    "patchUncompressedSize": c1_raw,
                    "patchSha256": c1_sha,
                    "parts": c1_parts,
                    "highlights": [
                        f"Main Redux build ({content_version}) — classic 2D battle backgrounds, zero BB2 v1.1.0 or 3D BG redistribution",
                        "400×240 widescreen, stereoscopic 3D, 1×–4× speed-up & LiveSync",
                        f"Streamed in {len(c1_parts)} chunk(s) ({c1_gz / 1048576:.1f} MB → {built_cia_no3d.stat().st_size / 1048576:.1f} MB .cia)",
                    ],
                    "savePath": f"{cia_save_dir.rstrip('/')}/save.sav",
                    "titleId": cia_title_id,
                })

            # Emit Level 2 Full + 3D Backgrounds CIA (3-way merge: [Cascade White 2 || BB2 patch] -> Full 3D CIA)
            if built_cia_3d is not None and composite_src is not None:
                cia2_name = f"{fname_core}-3d.cia"
                cia2_gz = release_dir / f"{cia2_name}.vcdiff.gz"
                cia2_desktop = (release_dir / f"{cia2_name}.xdelta") if args.also_desktop_xdelta else None
                c2_gz, c2_raw, c2_sha = build_vcdiff_gz(
                    xdelta3_bin=args.xdelta3,
                    source_path=composite_src,
                    target_path=built_cia_3d,
                    out_gz_path=cia2_gz,
                    gzip_level=args.gzip_level,
                    also_desktop_xdelta=cia2_desktop,
                )
                c2_parts = split_into_parts(cia2_gz, parts_dir, rel_url_prefix, args.chunk_mb)
                releases_manifest.append({
                    "id": "boundless-b2-redux-3d-cia",
                    "title": f"{label_core} + 3D Backgrounds (New 3DS)",
                    "subtitle": f"Full native New 3DS widescreen build with all 84 animated 3D battle backgrounds — 3-way merges your Cascade White 2 v{CASCADE_W2_VERSION} ROM + {BB2_PATCH_FILENAME} + our delta.",
                    "badge": "New 3DS .CIA",
                    "version": content_version,
                    "platform": "3ds-cia",
                    "featured": False,
                    "level": 2,
                    "levelLabel": "Level 2 · +3D BGs",
                    "has3dBackgrounds": True,
                    "inputHint": LEVEL2_INPUT_HINT,
                    "companionPatch": LEVEL2_COMPANION_PATCH,
                    "builtAt": now_iso,
                    "outputFilename": cia2_name,
                    "outputSize": built_cia_3d.stat().st_size,
                    "outputSha256": sha256_file(built_cia_3d),
                    "expectedInputTitle": f"Cascade White 2 v{CASCADE_W2_VERSION} (.nds)",
                    "expectedInputGameCode": "IRDO",
                    "expectedInputSize": CASCADE_W2_SIZE,
                    "expectedInputSha256": CASCADE_W2_SHA256,
                    "patchSize": c2_gz,
                    "patchUncompressedSize": c2_raw,
                    "patchSha256": c2_sha,
                    "parts": c2_parts,
                    "highlights": [
                        f"True 3-way merge: copies 84 3D battle backgrounds from Cascade White 2 & Boundless assets from {BB2_PATCH_FILENAME}",
                        "400×240 widescreen, stereoscopic 3D, 1×–4× speed-up & exact 1 MiB DS save parity",
                        f"Streamed in {len(c2_parts)} chunk(s) ({c2_gz / 1048576:.1f} MB → {built_cia_3d.stat().st_size / 1048576:.1f} MB .cia)",
                    ],
                    "savePath": f"{cia_save_dir.rstrip('/')}/save.sav",
                    "titleId": cia_title_id,
                })

            # Optional: Stock Vanilla Black 2 -> pokebw2.cia
            if args.include_vanilla_cia:
                stock_cia = pokebw3ds / "build" / "cia" / "pokebw2.cia"
                if stock_cia.is_file():
                    stock_gz = release_dir / "pokebw2.cia.vcdiff.gz"
                    s_gz, s_raw, s_sha = build_vcdiff_gz(
                        xdelta3_bin=args.xdelta3,
                        source_path=vanilla_rom,
                        target_path=stock_cia,
                        out_gz_path=stock_gz,
                        gzip_level=args.gzip_level,
                    )
                    s_parts = split_into_parts(stock_gz, parts_dir, rel_url_prefix, args.chunk_mb)
                    releases_manifest.append({
                        "id": "vanilla-b2-cia",
                        "title": "Vanilla Pokémon Black 2 (New 3DS)",
                        "subtitle": "Stock Pokémon Black 2 running natively on New 3DS via bw2-3ds with widescreen & HD filtering.",
                        "badge": "Vanilla .CIA",
                        "version": "stock-b2",
                        "platform": "3ds-cia",
                        "featured": False,
                        "has3dBackgrounds": False,
                        "builtAt": now_iso,
                        "outputFilename": "pokebw2.cia",
                        "outputSize": stock_cia.stat().st_size,
                        "outputSha256": sha256_file(stock_cia),
                        "expectedInputTitle": "Pokémon Black 2 (USA, Europe).nds",
                        "expectedInputGameCode": "IREO",
                        "expectedInputSize": CLEAN_B2_SIZE,
                        "expectedInputSha256": CLEAN_B2_SHA256,
                        "patchSize": s_gz,
                        "patchUncompressedSize": s_raw,
                        "patchSha256": s_sha,
                        "parts": s_parts,
                        "highlights": [
                            "Tiny ~6.2 MB download — 100% of NitroFS copied directly from your Black 2 ROM",
                            "Original game rules, cartridge-exact 512 KiB save parity",
                        ],
                        "savePath": "sdmc:/3ds/pokebw-3ds/black2-dev/save.sav",
                        "titleId": "000400000B2D5100",
                    })

    if not releases_manifest:
        raise RuntimeError("No releases were generated. Check your flags and built artifacts.")

    # Step 4: Write web/public/patcher/manifest.json & optionally stage local chunks
    manifest = {
        "schemaVersion": 1,
        "updatedAt": now_iso,
        "baseUrl": args.base_url.rstrip("/") if args.base_url else "",
        "releases": releases_manifest,
    }
    manifest_out = release_dir / "manifest.json"
    manifest_out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    web_manifest = ROOT / "web" / "public" / "patcher" / "manifest.json"
    web_manifest.parent.mkdir(parents=True, exist_ok=True)
    web_manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    if args.stage_web_public:
        web_chunks_dest = ROOT / "web" / "public" / "patcher" / "releases" / content_version
        if web_chunks_dest.exists():
            shutil.rmtree(web_chunks_dest)
        shutil.copytree(parts_dir, web_chunks_dest)
        print(f"Staged local web preview chunks at: {web_chunks_dest}", flush=True)

    print("\n" + "=" * 76)
    print(f"Multi-Level Release Ready: {content_version}")
    print(f"  Manifest:    {web_manifest}")
    print(f"  Chunks dir:  {parts_dir}")
    for r in releases_manifest:
        lvl = f"L{r['level']}" if r.get("level") else "  "
        print(
            f"  • [{lvl}] {r['outputFilename']:40s} | patch {r['patchSize']/1048576:6.1f} MB ({len(r['parts'])} part(s)) "
            f"-> {r['outputSize']/1048576:6.1f} MB | input={r['expectedInputGameCode']} | SHA-256 {r['outputSha256'][:16]}…"
        )
    print("\nNext steps:")
    if args.stage_web_public:
        print("  • Preview locally:  make serve-pages   (then open #vol-patcher)")
    else:
        print("  • Preview locally:  re-run with --stage-web-public, then `make serve-pages`")
    print(f"  • Upload to R2/CDN: upload `{parts_dir}/*` to `<CDN>/patcher/releases/{content_version}/`")
    print("                      and pass `--base-url https://your-cdn.example.com`")
    print("=" * 76)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
