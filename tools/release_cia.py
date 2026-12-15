#!/usr/bin/env python3
"""End-to-end Boundless Black 2 Enhanced -> New 3DS CIA -> Browser VCDIFF release pipeline.

Workflow:
  1. Build (or verify) the latest Enhanced + Redux .nds and .xdelta patches in this repo.
  2. Generate a fresh pokebw-3ds compatibility recipe pinning exact SHA-256 hashes
     (including ARM9 / overlay executable hashes via pokebw-3ds's cia_inputs analyzer).
  3. Build the native New 3DS .cia in the sibling pokebw-3ds repo (optionally rebuilding ELF).
  4. Diff clean vanilla Pokémon Black 2 (USA, Europe).nds -> built .cia using
     `xdelta3 -S none -B 536870912` + gzip (browser-native DecompressionStream('gzip')),
     and round-trip verify the reconstructed .cia SHA-256 bit-for-bit.
  5. Split into CDN/Pages-friendly chunks (default 80 MB, or single file with --chunk-mb 0)
     and update `web/public/patcher/manifest.json` for the Strategy Guide website.
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLEAN_B2_SHA256 = "2e6b2415354aa41471bc7617068dce059a59931bf5c4348a264f8043f297683a"
CLEAN_B2_SHA1 = "e51e6dfb8678a3d19dcd2a10691b96a569ca0abb"
CLEAN_B2_SIZE = 536870912
XDELTA_SOURCE_WINDOW = "536870912"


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
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    if os.environ.get("POKEBW3DS_DIR"):
        candidates.append(Path(os.environ["POKEBW3DS_DIR"]).expanduser())
    candidates.extend([
        ROOT.parent / "pokebw-3ds",
        Path.home() / "Code" / "pokebw-3ds",
        Path.home() / "code" / "pokebw-3ds",
    ])
    for c in candidates:
        if (c / "tools" / "build_cia.py").is_file():
            return c.resolve()
    raise FileNotFoundError(
        "Could not locate pokebw-3ds repo. Pass --pokebw3ds /path/to/pokebw-3ds or set POKEBW3DS_DIR."
    )


def find_vanilla_black2(explicit: str | None) -> Path:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    if os.environ.get("BLACK2_ROM"):
        candidates.append(Path(os.environ["BLACK2_ROM"]).expanduser())
    candidates.extend([
        ROOT / "roms" / "black2.nds",
        Path.home() / "ROMS" / "Pokémon" / "NDS" / "Pokémon Black 2 (USA, Europe).nds",
        Path.home() / "ROMS" / "Poke\u0301mon" / "NDS" / "Poke\u0301mon Black 2 (USA, Europe).nds",
    ])
    for c in candidates:
        if c.is_file():
            return c.resolve()
    raise FileNotFoundError(
        "Could not locate clean Pokémon Black 2 (USA, Europe).nds. Pass --vanilla-rom or set BLACK2_ROM."
    )


def find_latest_xdelta(pattern: str, fallback_roots: list[Path]) -> Path | None:
    for base in fallback_roots:
        out_dir = base / "output"
        if not out_dir.is_dir():
            continue
        matches = sorted(out_dir.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
        if matches:
            return matches[0].resolve()
    return None


def detect_main_repo_root() -> Path | None:
    """If running inside a git worktree, also locate the main repo checkout as fallback."""
    try:
        common = subprocess.check_output(
            ["git", "rev-parse", "--git-common-dir"], cwd=ROOT, text=True
        ).strip()
        p = (ROOT / common).resolve()
        if p.name == ".git":
            return p.parent
    except Exception:
        pass
    return None


def detect_version_from_patch_name(patch_path: Path, redux: bool) -> str:
    name = patch_path.name
    # e.g. boundless-black-2-v1.1.0-with-cascade-features-from-black2.xdelta
    import re
    m = re.search(r"v(\d+\.\d+\.\d+)", name)
    ver = m.group(1) if m else "1.1.0"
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
) -> Path:
    """Build a verified pokebw-3ds compat recipe JSON pointing at our latest patches."""
    sys.path.insert(0, str(pokebw3ds / "tools"))
    import cia_inputs  # type: ignore

    print("Applying patch chain into temporary workspace to pin exact recipe hashes...", flush=True)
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
                    "id": "boundless-b2-redux",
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

    recipe = {
        "schema_version": 1,
        "game_id": "black2",
        "variant_id": "boundless-b2-cascade",
        "content_version": content_version,
        "save": {
            "dir": "sdmc:/3ds/pokebw-3ds/boundless-b2",
            "schema": "bw2-boundless-1m",
            "size_bytes": 1048576,
        },
        "presentation": {
            "title_short": "Boundless Black 2",
            "title_long": "Pokemon Boundless Black 2 Enhanced Redux"
            if redux_xdelta
            else "Pokemon Boundless Black 2 Enhanced",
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

    print(f"Generating browser VCDIFF: {source_path.name} -> {target_path.name} ...", flush=True)
    run_cmd([
        xdelta3_bin,
        "-f",
        "-e",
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
    p.add_argument("--pokebw3ds", default=None, help="Path to local pokebw-3ds repository")
    p.add_argument("--vanilla-rom", default=None, help="Path to clean Pokémon Black 2 (USA, Europe).nds")
    p.add_argument("--xdelta3", default="xdelta3", help="Path to xdelta3 binary")
    p.add_argument("--skip-nds-build", action="store_true", help="Reuse existing output/*.xdelta instead of running `make all redux-xdelta`")
    p.add_argument("--skip-cia-build", action="store_true", help="Reuse existing CIA in pokebw-3ds instead of invoking build_cia.py")
    p.add_argument("--existing-cia", default=None, help="Diff an already-built .cia directly (implies --skip-nds-build --skip-cia-build)")
    p.add_argument("--rebuild-elf", action="store_true", help="Rebuild pokebw-3ds native resident ELF before packaging CIA")
    p.add_argument("--no-redux", action="store_true", help="Build Base Enhanced without Redux layer")
    p.add_argument("--no-texcache", action="store_true", help="Pass --no-texcache to pokebw-3ds/tools/build_cia.py (~16 MB smaller delta)")
    p.add_argument("--no-hd-intro", action="store_true", help="Pass --no-hd-intro to pokebw-3ds/tools/build_cia.py (~10 MB smaller delta)")
    p.add_argument("--banner", choices=("3d", "flat"), default="3d", help="3DS HOME Menu banner mode (default: 3d)")
    p.add_argument("--include-vanilla-cia", action="store_true", help="Also emit delta for stock vanilla pokebw2.cia if present")
    p.add_argument("--include-nds", action="store_true", help="Also emit browser delta for Enhanced Redux .nds ROM")
    p.add_argument("--also-desktop-xdelta", action="store_true", help="Also write standard LZMA .xdelta alongside .vcdiff.gz")
    p.add_argument("--chunk-mb", type=int, default=80, help="Split .vcdiff.gz into N-MB chunks (0 = single file for R2/S3; default: 80)")
    p.add_argument("--gzip-level", type=int, default=6, help="Gzip level 1..9 (default: 6)")
    p.add_argument("--base-url", default="", help="Optional CDN/R2 base URL written into web/public/patcher/manifest.json")
    p.add_argument("--stage-web-public", action="store_true", help="Also copy chunks into web/public/patcher/releases/<ver>/ for local preview")
    p.add_argument("--version", default=None, help="Override release version label (default: auto-detected from xdelta)")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    vanilla_rom = find_vanilla_black2(args.vanilla_rom)
    vanilla_sha = sha256_file(vanilla_rom)
    if vanilla_sha != CLEAN_B2_SHA256:
        raise RuntimeError(
            f"Vanilla ROM SHA-256 mismatch!\n"
            f"  File:     {vanilla_rom}\n"
            f"  Actual:   {vanilla_sha}\n"
            f"  Expected: {CLEAN_B2_SHA256} (Clean Pokémon Black 2 USA/Europe)"
        )
    print(f"Verified vanilla ROM: {vanilla_rom} ({vanilla_sha[:16]}…)", flush=True)

    pokebw3ds = find_pokebw3ds(args.pokebw3ds)
    print(f"Using pokebw-3ds repo: {pokebw3ds}", flush=True)

    main_root = detect_main_repo_root()
    search_roots = [ROOT] + ([main_root] if main_root and main_root != ROOT else [])

    # Step 1: Build latest .nds & .xdelta patches in this repo
    if not args.existing_cia and not args.skip_nds_build:
        targets = ["all"] if args.no_redux else ["all", "redux-xdelta"]
        print(f"Building latest patches in {ROOT}: make {' '.join(targets)} ...", flush=True)
        run_cmd(["make", *targets], cwd=ROOT)

    # Locate built patches & CIA
    if args.existing_cia:
        built_cia = Path(args.existing_cia).expanduser().resolve()
        if not built_cia.is_file():
            raise FileNotFoundError(f"Existing CIA not found: {built_cia}")
        content_version = args.version or "1.1.0-enhanced-redux"
        cia_title_id = "000400000B2D6100"
        cia_save_dir = "sdmc:/3ds/pokebw-3ds/boundless-b2"
        report_json = built_cia.parent / "report.json"
        if report_json.is_file():
            rep = json.loads(report_json.read_text(encoding="utf-8"))
            content_version = args.version or rep.get("recipe", {}).get("content_version") or content_version
            cia_title_id = rep.get("title_id") or cia_title_id
            cia_save_dir = rep.get("save_dir") or cia_save_dir
    else:
        base_xdelta = find_latest_xdelta("boundless-black-2-*-with-cascade-features-from-black2.xdelta", search_roots)
        if base_xdelta is None:
            raise FileNotFoundError(
                "Missing clean-Black-2 all-in-one xdelta in output/. Run without --skip-nds-build (with BLACK2_ROM set)."
            )
        redux_xdelta = None if args.no_redux else find_latest_xdelta("boundless-black2-redux.xdelta", search_roots)
        if not args.no_redux and redux_xdelta is None:
            raise FileNotFoundError("Missing output/boundless-black2-redux.xdelta. Run `make redux-xdelta` first.")

        content_version = args.version or detect_version_from_patch_name(base_xdelta, redux=redux_xdelta is not None)
        cia_out_dir = pokebw3ds / "build" / "cia-variants" / "boundless-b2-cascade"
        built_cia = cia_out_dir / "boundless-b2-cascade.cia"
        cia_title_id = "000400000B2D6100"
        cia_save_dir = "sdmc:/3ds/pokebw-3ds/boundless-b2"

        if not args.skip_cia_build:
            # Step 2: Generate verified recipe and invoke pokebw-3ds build_cia.py
            recipe_path = ROOT / "build" / "release-cia" / "recipe-boundless-b2.json"
            generate_recipe(
                pokebw3ds=pokebw3ds,
                vanilla_rom=vanilla_rom,
                base_xdelta=base_xdelta,
                redux_xdelta=redux_xdelta,
                recipe_out=recipe_path,
                content_version=content_version,
                banner_mode=args.banner,
            )

            elf_path = pokebw3ds / "build" / "project" / "black2-boundless-b2" / "resident" / "black2-resident.elf"
            if args.rebuild_elf or not elf_path.is_file():
                print("Building native 3DS resident ELF in pokebw-3ds...", flush=True)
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
                args.banner,
            ]
            if args.no_texcache:
                cia_cmd.append("--no-texcache")
            if args.no_hd_intro:
                cia_cmd.append("--no-hd-intro")
            run_cmd(cia_cmd, cwd=pokebw3ds)

        if not built_cia.is_file():
            raise FileNotFoundError(f"Expected built CIA not found at {built_cia}")

    # Step 3: Diff vanilla Black 2 -> built CIA (+ optional targets)
    release_dir = ROOT / "output" / "cia-release" / content_version
    release_dir.mkdir(parents=True, exist_ok=True)
    rel_url_prefix = f"./patcher/releases/{content_version}"

    releases_manifest: list[dict] = []

    bb2_cia_name = (
        "boundless-black2-enhanced-redux.cia"
        if "redux" in content_version
        else "boundless-black2-enhanced.cia"
    )
    bb2_gz = release_dir / f"{bb2_cia_name}.vcdiff.gz"
    bb2_desktop = (release_dir / f"{bb2_cia_name}.xdelta") if args.also_desktop_xdelta else None
    gz_size, raw_size, gz_sha = build_vcdiff_gz(
        xdelta3_bin=args.xdelta3,
        source_path=vanilla_rom,
        target_path=built_cia,
        out_gz_path=bb2_gz,
        gzip_level=args.gzip_level,
        also_desktop_xdelta=bb2_desktop,
    )
    bb2_parts_dir = release_dir / "web-chunks"
    bb2_parts = split_into_parts(bb2_gz, bb2_parts_dir, rel_url_prefix, args.chunk_mb)

    releases_manifest.append({
        "id": "boundless-b2-enhanced-redux-cia",
        "title": "Boundless Black 2 Enhanced + Redux (New 3DS)"
        if "redux" in content_version
        else "Boundless Black 2 Enhanced (New 3DS)",
        "subtitle": "Native New 3DS widescreen port with HD 2D/3D filtering, 3D Black Kyurem banner, 60 fps FMVs, and exact 1 MiB DS save parity.",
        "badge": "New 3DS .CIA",
        "version": content_version,
        "platform": "3ds-cia",
        "featured": True,
        "builtAt": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "outputFilename": bb2_cia_name,
        "outputSize": built_cia.stat().st_size,
        "outputSha256": sha256_file(built_cia),
        "expectedInputTitle": "Pokémon Black 2 (USA, Europe).nds",
        "expectedInputGameCode": "IREO",
        "expectedInputSize": CLEAN_B2_SIZE,
        "expectedInputSha256": CLEAN_B2_SHA256,
        "patchSize": gz_size,
        "patchUncompressedSize": raw_size,
        "patchSha256": gz_sha,
        "parts": bb2_parts,
        "highlights": [
            f"Built from Boundless Black 2 {content_version} + pokebw-3ds native New 3DS engine",
            "400x240 widescreen upper screen, stereoscopic 3D, 1x–4x speed-up & C-Gear LiveSync",
            f"Streamed in {len(bb2_parts)} verified chunk(s) ({gz_size / 1048576:.1f} MB download → {built_cia.stat().st_size / 1048576:.1f} MB .cia)",
        ],
        "savePath": f"{cia_save_dir.rstrip('/')}/save.sav",
        "titleId": cia_title_id,
    })

    # Optional: Stock Vanilla Black 2 -> pokebw2.cia (tiny 6.2 MB patch!)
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
            s_parts = split_into_parts(stock_gz, bb2_parts_dir, rel_url_prefix, args.chunk_mb)
            releases_manifest.append({
                "id": "vanilla-b2-cia",
                "title": "Vanilla Pokémon Black 2 (New 3DS)",
                "subtitle": "Stock Pokémon Black 2 running natively on New 3DS via pokebw-3ds with widescreen & HD filtering.",
                "badge": "Vanilla .CIA",
                "version": "stock-b2",
                "platform": "3ds-cia",
                "featured": False,
                "builtAt": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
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

    # Optional: Vanilla Black 2 -> Enhanced Redux .nds ROM
    if args.include_nds:
        redux_nds = next((r / "build" / "bb2_enhanced_redux.nds" for r in search_roots if (r / "build" / "bb2_enhanced_redux.nds").is_file()), None)
        if redux_nds is not None:
            nds_gz = release_dir / "boundless-black2-enhanced-redux.nds.vcdiff.gz"
            n_gz, n_raw, n_sha = build_vcdiff_gz(
                xdelta3_bin=args.xdelta3,
                source_path=vanilla_rom,
                target_path=redux_nds,
                out_gz_path=nds_gz,
                gzip_level=args.gzip_level,
            )
            n_parts = split_into_parts(nds_gz, bb2_parts_dir, rel_url_prefix, args.chunk_mb)
            releases_manifest.append({
                "id": "boundless-b2-enhanced-redux-nds",
                "title": "Boundless Black 2 Enhanced + Redux (DS ROM)",
                "subtitle": "Patched Nintendo DS .nds ROM for melonDS, TWiLight Menu++, or flashcarts.",
                "badge": "NDS .ROM",
                "version": content_version,
                "platform": "nds-rom",
                "featured": False,
                "builtAt": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "outputFilename": "boundless-black2-enhanced-redux.nds",
                "outputSize": redux_nds.stat().st_size,
                "outputSha256": sha256_file(redux_nds),
                "expectedInputTitle": "Pokémon Black 2 (USA, Europe).nds",
                "expectedInputGameCode": "IREO",
                "expectedInputSize": CLEAN_B2_SIZE,
                "expectedInputSha256": CLEAN_B2_SHA256,
                "patchSize": n_gz,
                "patchUncompressedSize": n_raw,
                "patchSha256": n_sha,
                "parts": n_parts,
                "highlights": [
                    "Direct one-step patch from clean Pokémon Black 2 to Enhanced + Redux .nds",
                    "Exact 1 MiB save parity with the New 3DS .cia version",
                ],
            })

    # Step 4: Write web/public/patcher/manifest.json & optionally stage local chunks
    manifest = {
        "schemaVersion": 1,
        "updatedAt": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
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
        shutil.copytree(bb2_parts_dir, web_chunks_dest)
        print(f"Staged local web preview chunks at: {web_chunks_dest}", flush=True)

    print("\n" + "=" * 72)
    print(f"CIA Release Ready: {content_version}")
    print(f"  Manifest:    {web_manifest}")
    print(f"  Chunks dir:  {bb2_parts_dir}")
    for r in releases_manifest:
        print(
            f"  • {r['outputFilename']:38s} | patch {r['patchSize']/1048576:6.1f} MB ({len(r['parts'])} part(s)) "
            f"-> {r['outputSize']/1048576:6.1f} MB | SHA-256 {r['outputSha256'][:16]}…"
        )
    print("\nNext steps:")
    if args.stage_web_public:
        print("  • Preview locally:  make serve-pages   (then open #vol-patcher)")
    else:
        print("  • Preview locally:  re-run with --stage-web-public, then `make serve-pages`")
    print(f"  • Upload to R2/CDN: upload `{bb2_parts_dir}/*` to `<CDN>/patcher/releases/{content_version}/`")
    print("                      and pass `--base-url https://your-cdn.example.com`")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
