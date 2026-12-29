#!/usr/bin/env python3
"""Stage and package the 3DS-exclusive Pokémon Unwritten standalone CIA.

Reuses the Unwritten multi-region `.pak` (`build/unwritten/`), the
compiled Unwritten resident ELF (`build/project/black2-unwritten/resident/`),
and the Boundless autoload tables (`boundless_al{4,6,8}.bin`, `boundless_ost_wild.bin`)
of the Vol. 2 ROM the pak was built from, to emit `build/cia-variants/unwritten/unwritten.cia`
with its own Title ID (`000400000F930000`) and save folder (`unwritten`)
so Unwritten installs cleanly side-by-side with Vol. 2 on a New 3DS HOME Menu.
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

from tools.unwritten.unwritten_layout import (  # noqa: E402
    UNWRITTEN_CIA_PRODUCT_CODE,
    UNWRITTEN_CIA_TITLE_ID,
    UNWRITTEN_COMPAT_ID,
    UNWRITTEN_COMPAT_VERSION,
    UNWRITTEN_PAK_BUILD_ID,
)
from tools.port import build_cia, build_texcache, remaster_intro_video  # noqa: E402
from tools.unwritten import home_menu  # noqa: E402
from tools.unwritten.title_art import opening_frames, stage_title_art  # noqa: E402
from tools.workspace import find_vanilla_black1, find_vanilla_white2, sha1_file, sha256_file  # noqa: E402

# Matches SAVE_BYTES in compat/unwritten/patches/0001-unwritten-core-hooks.patch.
UNWRITTEN_SAVE_BYTES = 2 * 1024 * 1024


def _load_compat_stage_hook():
    hook = ROOT / "compat" / "boundless-b2" / "tools" / "stage_romfs.py"
    spec = importlib.util.spec_from_file_location("boundless_b2_stage_romfs", hook)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def stage_unwritten_romfs(
    pak_path: Path,
    unwritten_base_rom: Path,
    unwritten_cia_dir: Path,
    *,
    bw1_rom: Path | None = None,
    white2_rom: Path | None = None,
) -> Path:
    romfs_dir = unwritten_cia_dir / "romfs"
    if romfs_dir.exists():
        shutil.rmtree(romfs_dir)
    romfs_dir.mkdir(parents=True)
    manifest = pak_path.parent / "manifest.json"

    # 1. Link or copy Unwritten dual-era .pak
    dest_pak = romfs_dir / f"{UNWRITTEN_PAK_BUILD_ID}.pak"
    try:
        os.link(pak_path, dest_pak)
    except OSError:
        shutil.copy2(pak_path, dest_pak)

    # 2. Boundless autoload tables from the same Vol. 2 ROM the pak was built on
    _load_compat_stage_hook().stage_extra_romfs(unwritten_base_rom.read_bytes(), romfs_dir)

    # 3. 60 FPS HD intro FMVs (Black 2, White 2, BW1 N's Coronation, and Game Freak logo) + pre-xBRZ texture cache
    logo = home_menu.title_logo(pak_path)
    for movie_key, spec in remaster_intro_video.MOVIES.items():
        narc_bytes = remaster_intro_video.read_narc_from_pak(pak_path, manifest, spec["narc_path"])
        remaster_intro_video.remaster_movie(
            movie_key, narc_bytes, romfs_dir / "fmv" / spec["out_name"],
            replacements=opening_frames(logo) if movie_key == "opening" else None,
        )

    bw1_src = bw1_rom if (bw1_rom is not None and bw1_rom.is_file()) else find_vanilla_black1()
    if bw1_src is not None and bw1_src.is_file():
        spec_bw1 = remaster_intro_video.EXTRA_MOVIES["opening_bw1"]
        narc_bw1 = remaster_intro_video.read_narc_from_nds(bw1_src, spec_bw1["narc_path"])
        remaster_intro_video.remaster_movie("opening_bw1", narc_bw1, romfs_dir / "fmv" / spec_bw1["out_name"])
    else:
        print("[unwritten-cia] Black 1 ROM not found; opening_bw1.m1v omitted (falls back to opening.m1v)")

    w2_src = white2_rom if (white2_rom is not None and white2_rom.is_file()) else find_vanilla_white2()
    if w2_src is not None and w2_src.is_file():
        spec_w2 = remaster_intro_video.EXTRA_MOVIES["opening_w2"]
        narc_w2 = remaster_intro_video.read_narc_from_nds(w2_src, spec_w2["narc_path"])
        remaster_intro_video.remaster_movie(
            "opening_w2", narc_w2, romfs_dir / "fmv" / spec_w2["out_name"],
            replacements=opening_frames(logo, light=True),
        )
    else:
        print("[unwritten-cia] White 2 ROM not found; opening_w2.m1v omitted (falls back to opening.m1v)")

    stage_title_art(pak_path, manifest, romfs_dir / "title")
    build_texcache.build_or_stage_texcache(pak_path, manifest, romfs_dir / "texcache.bin")

    # 4. Copy Unwritten's exact matching manifest.json, rom_sha1.txt, BW1 terrain heights & hidden items
    for name in ("manifest.json", "rom_sha1.txt", "unwritten_bw1_heights.bin", "unwritten_bw1_hidden_items.bin"):
        src_meta = pak_path.parent / name
        if not src_meta.is_file():
            raise FileNotFoundError(f"Missing Unwritten pack asset {src_meta} (re-run `make 3ds-unwritten-pak`)")
        shutil.copy2(src_meta, romfs_dir / name)

    # 5. Stamp Unwritten compat version, build variant & isolated save directory
    (romfs_dir / "compat_version.txt").write_text(
        f"{UNWRITTEN_COMPAT_ID} {UNWRITTEN_COMPAT_VERSION}\n", encoding="utf-8"
    )
    (romfs_dir / "build_variant.txt").write_text("unwritten\n", encoding="utf-8")
    (romfs_dir / "save_dir.txt").write_text(
        f"sdmc:/3ds/pokebw-3ds/{UNWRITTEN_COMPAT_ID}\n", encoding="utf-8"
    )
    return romfs_dir


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pak", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--local-3d-bgs", action="store_true")
    parser.add_argument("--stage-only", action="store_true", help="Stage RomFS + recipe without invoking makerom")
    args = parser.parse_args()

    public = os.environ.get("PUBLIC_RELEASE") == "1"
    if public and (not args.pak or not args.output_dir or args.debug or args.local_3d_bgs):
        parser.error("Public packaging requires clean release inputs and explicit output paths")
    args.pak = args.pak or ROOT / "build/unwritten" / f"{UNWRITTEN_PAK_BUILD_ID}.pak"
    args.output_dir = args.output_dir or ROOT / "build/cia-variants" / UNWRITTEN_COMPAT_ID

    if not args.pak.is_file():
        raise FileNotFoundError(f"Missing Unwritten .pak: {args.pak} (run `make 3ds-unwritten-pak` first)")

    stage_dir = "resident-debug" if args.debug else "resident"
    elf_path = ROOT / "build" / "project" / f"black2-{UNWRITTEN_COMPAT_ID}" / stage_dir / "black2-resident.elf"
    if not elf_path.is_file():
        raise FileNotFoundError(f"Missing Unwritten ELF: {elf_path} (run `make 3ds-unwritten-elf` first)")

    # Vol. I owns the 3D battle backgrounds; the pak (via Vol. 2) and the ELF must agree on which set.
    want_mode = "local" if args.local_3d_bgs else "native"
    pak_meta = json.loads((args.pak.parent / "unwritten_pak_manifest.json").read_text(encoding="utf-8"))
    if sha256_file(args.pak) != pak_meta["pak_sha256"]:
        raise ValueError("Unwritten pak does not match its build manifest")
    stats = pak_meta["narc_stats"]
    if public:
        if "sinnoh" in stats:
            raise ValueError("Public release inputs cannot include local Reforged resources")
    else:
        if not (stats.get("sinnoh") and stats.get("kanto_region") and stats.get("heartfelt_johto_maps", {}).get("applied")):
            raise ValueError("Incomplete Unwritten regions. Rebuild with make 3ds-unwritten-pak")
    elf_report = json.loads((elf_path.parent / "report.json").read_text(encoding="utf-8"))
    if pak_meta.get("battle_bg_mode") != want_mode or bool(elf_report.get("local_3d_bgs")) != args.local_3d_bgs:
        raise RuntimeError(
            f"3D battle background mismatch: want {want_mode}, pak has {pak_meta.get('battle_bg_mode')!r}, "
            f"ELF local_3d_bgs={elf_report.get('local_3d_bgs')!r}. Rebuild with one LOCAL_3D_BGS setting."
        )
    unwritten_base_rom = Path(pak_meta["unwritten_base_rom"])
    bw1_rom = Path(pak_meta["bw1_rom"]) if pak_meta.get("bw1_rom") else None
    if sha1_file(unwritten_base_rom) != pak_meta["base_sha1"]:
        raise RuntimeError(f"{unwritten_base_rom} changed since the Unwritten pak was built; run `make 3ds-unwritten-pak` again")

    cia_dir = args.output_dir.resolve()
    cia_dir.mkdir(parents=True, exist_ok=True)
    if bw1_rom is None or sha1_file(bw1_rom) != pak_meta["bw1_sha1"]:
        raise ValueError("The original Black ROM is required for the Unwritten banner")
    romfs_dir = stage_unwritten_romfs(args.pak.resolve(), unwritten_base_rom, cia_dir, bw1_rom=bw1_rom)
    if not public:
        from tools.unwritten.sinnoh_defog import stage_machine
        from tools.unwritten.sinnoh_flow import verify_package

        stage_machine(romfs_dir / "boundless_al8.bin")
        griseous_commit = verify_package(args.pak.parent, romfs_dir)

    meta = {
        "schema": 1,
        "compat": UNWRITTEN_COMPAT_ID,
        "content_version": UNWRITTEN_COMPAT_VERSION,
        "title_id": UNWRITTEN_CIA_TITLE_ID,
        "product_code": UNWRITTEN_CIA_PRODUCT_CODE,
        "save_dir": UNWRITTEN_COMPAT_ID,
        "elf": str(elf_path),
        "elf_sha256": sha256_file(elf_path),
        "pak": str(args.pak.resolve()),
        "pak_size_bytes": args.pak.stat().st_size,
        "pak_sha256": pak_meta["pak_sha256"],
        "battle_bg_mode": want_mode,
        "romfs_dir": str(romfs_dir),
    }
    if not public:
        meta["sinnoh"] = {**pak_meta["narc_stats"]["sinnoh"], "griseous_commit": griseous_commit}
    (cia_dir / "unwritten_stage.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"[unwritten-cia] Staged Unwritten RomFS at {romfs_dir} (ELF={elf_path.name})")

    # Build the HOME Menu identity fresh every time from tracked inputs; never copy a staged Vol. 2 build,
    # whose banner/icon may predate the current title art.
    build_cia.OUT = cia_dir
    build_cia.HOME_ART = cia_dir / "home-menu-art"
    cia_stem = "unwritten_3d" if args.local_3d_bgs else "unwritten"
    identity = {
        "game_id": "black2",
        "variant_id": UNWRITTEN_COMPAT_ID,
        "cia_filename": f"{cia_stem}.cia",
        "rsf_title": "Unwritten",
        "product_code": UNWRITTEN_CIA_PRODUCT_CODE,
        "unique_id": "0xF9300",
        "save_size_bytes": UNWRITTEN_SAVE_BYTES,
        "title_short": "Pokémon Unwritten",
        "title_long": "Pokémon Unwritten",
        "publisher": "Boundless Team",
    }
    build_cia.write_working_rsf(romfs_dir, identity)
    home_menu.build(args.pak.resolve(), cia_dir / f"{cia_stem}.bnr", build_cia.HOME_ART, bw1_rom)
    smdh = build_cia.make_smdh(build_cia.HOME_ART / "icon.png", identity)
    shutil.copy2(smdh, romfs_dir / "icon.smdh")

    if args.stage_only:
        return 0

    cia_out = cia_dir / f"{cia_stem}.cia"
    # A failed or skipped package step must not leave an older CIA for install-3ds-unwritten.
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
    build_cia.verify_embedded_file(cia_out, args.pak)
    print(f"[unwritten-cia] Built standalone CIA: {cia_out} ({cia_out.stat().st_size / 1024 / 1024:.1f} MiB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
