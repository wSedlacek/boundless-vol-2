#!/usr/bin/env python3
"""Stage and package the 3DS-exclusive Boundless Vol. 3 standalone CIA.

Reuses the Vol. 3 dual-ROM `.pak` (`build/vol3/black2-nitrofs-1.pak`), the
compiled Vol. 3 resident ELF (`build/project/black2-boundless-vol3/resident/`),
and the Boundless autoload tables (`boundless_al{4,6,8}.bin`, `boundless_ost_wild.bin`)
of the Vol. 2 ROM the pak was built from, to emit `build/cia-variants/boundless-vol3/bb2_vol3.cia`
with its own Title ID (`000400000F930000`) and save folder (`boundless-vol3`)
so Vol. 3 installs cleanly side-by-side with Vol. 2 on a New 3DS HOME Menu.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.vol3.vol3_layout import (  # noqa: E402
    VOL3_CIA_PRODUCT_CODE,
    VOL3_CIA_TITLE_ID,
    VOL3_COMPAT_ID,
    VOL3_COMPAT_VERSION,
    VOL3_PAK_BUILD_ID,
)
from tools.port import build_cia, build_texcache, build_title_hd, remaster_intro_video  # noqa: E402
from tools.workspace import find_vanilla_black1, find_vanilla_white2, sha1_file, sha256_file  # noqa: E402

# Matches SAVE_BYTES in compat/boundless-vol3/patches/0001-vol3-core-hooks.patch.
VOL3_SAVE_BYTES = 2 * 1024 * 1024


def _load_compat_stage_hook():
    hook = ROOT / "compat" / "boundless-b2" / "tools" / "stage_romfs.py"
    spec = importlib.util.spec_from_file_location("boundless_b2_stage_romfs", hook)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def stage_vol3_romfs(
    pak_path: Path,
    vol2_rom: Path,
    vol3_cia_dir: Path,
    *,
    bw1_rom: Path | None = None,
    white2_rom: Path | None = None,
) -> Path:
    romfs_dir = vol3_cia_dir / "romfs"
    if romfs_dir.exists():
        shutil.rmtree(romfs_dir)
    romfs_dir.mkdir(parents=True)
    manifest = pak_path.parent / "manifest.json"

    # 1. Link or copy Vol. 3 dual-era .pak
    dest_pak = romfs_dir / f"{VOL3_PAK_BUILD_ID}.pak"
    try:
        os.link(pak_path, dest_pak)
    except OSError:
        shutil.copy2(pak_path, dest_pak)

    # 2. Boundless autoload tables from the same Vol. 2 ROM the pak was built on
    _load_compat_stage_hook().stage_extra_romfs(vol2_rom.read_bytes(), romfs_dir)

    # 3. 60 FPS HD intro FMVs (Black 2, White 2, BW1 N's Coronation, and Game Freak logo) + pre-xBRZ texture cache
    for movie_key, spec in remaster_intro_video.MOVIES.items():
        narc_bytes = remaster_intro_video.read_narc_from_pak(pak_path, manifest, spec["narc_path"])
        remaster_intro_video.remaster_movie(movie_key, narc_bytes, romfs_dir / "fmv" / spec["out_name"])

    bw1_src = bw1_rom if (bw1_rom is not None and bw1_rom.is_file()) else find_vanilla_black1()
    if bw1_src is not None and bw1_src.is_file():
        spec_bw1 = remaster_intro_video.EXTRA_MOVIES["opening_bw1"]
        narc_bw1 = remaster_intro_video.read_narc_from_nds(bw1_src, spec_bw1["narc_path"])
        remaster_intro_video.remaster_movie("opening_bw1", narc_bw1, romfs_dir / "fmv" / spec_bw1["out_name"])
    else:
        print("[vol3-cia] Black 1 ROM not found; opening_bw1.m1v omitted (falls back to opening.m1v)")

    w2_src = white2_rom if (white2_rom is not None and white2_rom.is_file()) else find_vanilla_white2()
    if w2_src is not None and w2_src.is_file():
        spec_w2 = remaster_intro_video.EXTRA_MOVIES["opening_w2"]
        narc_w2 = remaster_intro_video.read_narc_from_nds(w2_src, spec_w2["narc_path"])
        remaster_intro_video.remaster_movie("opening_w2", narc_w2, romfs_dir / "fmv" / spec_w2["out_name"])
    else:
        print("[vol3-cia] White 2 ROM not found; opening_w2.m1v omitted (falls back to opening.m1v)")

    build_title_hd.stage_title_hd_assets(pak_path, manifest, romfs_dir / "title")
    build_texcache.build_or_stage_texcache(pak_path, manifest, romfs_dir / "texcache.bin")

    # 4. Copy Vol. 3's exact matching manifest.json, rom_sha1.txt, BW1 terrain heights & hidden items
    for name in ("manifest.json", "rom_sha1.txt", "vol3_bw1_heights.bin", "vol3_bw1_hidden_items.bin"):
        src_meta = pak_path.parent / name
        if not src_meta.is_file():
            raise FileNotFoundError(f"Missing Vol. 3 pack asset {src_meta} (re-run `make 3ds-vol3-pak`)")
        shutil.copy2(src_meta, romfs_dir / name)

    # 5. Stamp Vol. 3 compat version, build variant & isolated save directory
    (romfs_dir / "compat_version.txt").write_text(
        f"{VOL3_COMPAT_ID} {VOL3_COMPAT_VERSION}\n", encoding="utf-8"
    )
    (romfs_dir / "build_variant.txt").write_text("bb2_vol3\n", encoding="utf-8")
    (romfs_dir / "save_dir.txt").write_text(
        f"sdmc:/3ds/pokebw-3ds/{VOL3_COMPAT_ID}\n", encoding="utf-8"
    )
    return romfs_dir


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pak", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--sinnoh", action="store_true", help="Package the private Reforged build")
    parser.add_argument("--local-3d-bgs", action="store_true")
    parser.add_argument("--stage-only", action="store_true", help="Stage RomFS + recipe without invoking makerom")
    args = parser.parse_args()

    if args.sinnoh:
        from tools.vol3.import_sinnoh_maps import LOCAL_DIR
        if args.debug or args.pak or args.output_dir:
            parser.error("--sinnoh uses dedicated local pak and CIA paths with the release ELF")
        args.pak = LOCAL_DIR / "pak" / f"{VOL3_PAK_BUILD_ID}.pak"
        args.output_dir = LOCAL_DIR / "stage"
    else:
        args.pak = args.pak or ROOT / "build" / "vol3" / f"{VOL3_PAK_BUILD_ID}.pak"
        args.output_dir = args.output_dir or ROOT / "build" / "cia-variants" / VOL3_COMPAT_ID

    if not args.pak.is_file():
        raise FileNotFoundError(f"Missing Vol. 3 .pak: {args.pak} (run `make 3ds-vol3-pak` first)")

    stage_dir = "resident-debug" if args.debug else "resident"
    elf_path = ROOT / "build" / "project" / f"black2-{VOL3_COMPAT_ID}" / stage_dir / "black2-resident.elf"
    if not elf_path.is_file():
        raise FileNotFoundError(f"Missing Vol. 3 ELF: {elf_path} (run `make 3ds-vol3-elf` first)")

    # Vol. I owns the 3D battle backgrounds; the pak (via Vol. 2) and the ELF must agree on which set.
    want_mode = "local" if args.local_3d_bgs else "native"
    pak_meta = json.loads((args.pak.parent / "vol3_pak_manifest.json").read_text(encoding="utf-8"))
    sinnoh_debug = "sinnoh_debug" in pak_meta.get("narc_stats", {})
    if args.sinnoh != ("sinnoh" in pak_meta["narc_stats"]):
        raise ValueError("Sinnoh and standard Vol. III packages cannot be interchanged")
    if args.sinnoh:
        if sha256_file(args.pak) != pak_meta["narc_stats"]["sinnoh"]["pak_sha256"]:
            raise ValueError("Sinnoh pak does not match its build manifest")
        if sha1_file(Path(pak_meta["bw1_rom"])) != pak_meta["bw1_sha1"]:
            raise ValueError("Black ROM changed after packing Sinnoh")
    if sinnoh_debug:
        if not (args.debug and args.stage_only and args.output_dir.resolve() == ROOT / "build/sinnoh/region/stage"):
            raise ValueError("Sinnoh field tests require the isolated debug stage")
    elf_report = json.loads((elf_path.parent / "report.json").read_text(encoding="utf-8"))
    if pak_meta.get("battle_bg_mode") != want_mode or bool(elf_report.get("local_3d_bgs")) != args.local_3d_bgs:
        raise RuntimeError(
            f"3D battle background mismatch: want {want_mode}, pak has {pak_meta.get('battle_bg_mode')!r}, "
            f"ELF local_3d_bgs={elf_report.get('local_3d_bgs')!r}. Rebuild with one LOCAL_3D_BGS setting."
        )
    vol2_rom = Path(pak_meta["vol2_rom"])
    bw1_rom = Path(pak_meta["bw1_rom"]) if pak_meta.get("bw1_rom") else None
    if sha1_file(vol2_rom) != pak_meta["vol2_sha1"]:
        raise RuntimeError(f"{vol2_rom} changed since the Vol. 3 pak was built; run `make 3ds-vol3-pak` again")

    cia_dir = args.output_dir.resolve()
    cia_dir.mkdir(parents=True, exist_ok=True)
    romfs_dir = stage_vol3_romfs(args.pak.resolve(), vol2_rom, cia_dir, bw1_rom=bw1_rom)
    if sinnoh_debug or args.sinnoh:
        from tools.vol3.sinnoh_defog import stage_machine
        stage_machine(romfs_dir / "boundless_al8.bin")
    if args.sinnoh:
        from tools.vol3.sinnoh_flow import verify_package
        verify_package(args.pak.parent, romfs_dir, LOCAL_DIR / "maps.zip", "sinnoh")

    meta = {
        "schema": 1,
        "compat": VOL3_COMPAT_ID,
        "content_version": VOL3_COMPAT_VERSION,
        "title_id": VOL3_CIA_TITLE_ID,
        "product_code": VOL3_CIA_PRODUCT_CODE,
        "save_dir": VOL3_COMPAT_ID,
        "elf": str(elf_path),
        "elf_sha256": sha256_file(elf_path),
        "pak": str(args.pak.resolve()),
        "pak_size_bytes": args.pak.stat().st_size,
        "romfs_dir": str(romfs_dir),
    }
    if args.sinnoh:
        meta["sinnoh"] = pak_meta["narc_stats"]["sinnoh"]
    (cia_dir / "vol3_stage.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"[vol3-cia] Staged Vol. 3 RomFS at {romfs_dir} (ELF={elf_path.name})")

    # Build the HOME Menu identity fresh every time from tracked inputs; never copy a staged Vol. 2 build,
    # whose banner/icon may predate the current title art.
    build_cia.OUT = cia_dir
    build_cia.HOME_ART = cia_dir / "home-menu-art"
    # The isolated testbed uses a single stage name for both background sets.
    cia_stem = "bb2_vol3_3d" if args.local_3d_bgs and not sinnoh_debug else "bb2_vol3"
    identity = {
        "game_id": "black2",
        "variant_id": VOL3_COMPAT_ID,
        "kyurem": "black",
        "cia_filename": f"{cia_stem}.cia",
        "rsf_title": "Boundless Black Vol. III",
        "product_code": VOL3_CIA_PRODUCT_CODE,
        "unique_id": "0xF9300",
        "save_size_bytes": VOL3_SAVE_BYTES,
        "title_short": "Boundless Black Vol. III",
        "title_long": "Boundless Black Vol. III",
        "publisher": "Boundless Team",
    }
    rom = vol2_rom
    build_cia.write_working_rsf(romfs_dir, identity)
    build_cia.make_home_art(rom, identity)
    smdh = build_cia.make_smdh(build_cia.HOME_ART / "icon.png", identity)
    shutil.copy2(smdh, romfs_dir / "icon.smdh")
    _, banner = build_cia.make_banner(rom, "3d", None, identity=identity)
    if banner.get("title_source") != "emblem-boundless":
        raise RuntimeError(f"Vol. 3 banner used {banner.get('title_source')!r}, not the Boundless emblem")

    if args.stage_only:
        return 0

    cia_out = cia_dir / f"{cia_stem}.cia"
    # A failed or skipped package step must not leave an older CIA for install-3ds-vol3.
    cia_out.unlink(missing_ok=True)
    build_cia.build_cia_tools(skip=False)
    makerom = build_cia.find_tool("makerom")
    if makerom is None:
        raise FileNotFoundError("makerom not found; run `make cia-tools`, or pass --stage-only")
    subprocess.run(
        [
            str(makerom), "-f", "cia", "-o", str(cia_out.resolve()),
            "-target", "t", "-exefslogo",
            "-rsf", str((cia_dir / f"{cia_stem}.rsf").resolve()),
            "-elf", str(elf_path.resolve()),
            "-icon", str((cia_dir / f"{cia_stem}.smdh").resolve()),
            "-banner", str((cia_dir / f"{cia_stem}.bnr").resolve()),
        ],
        cwd=cia_dir,
        check=True,
    )
    print(f"[vol3-cia] Built standalone CIA: {cia_out} ({cia_out.stat().st_size / 1024 / 1024:.1f} MiB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
