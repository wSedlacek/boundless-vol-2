#!/usr/bin/env python3
"""Stage and package the 3DS-exclusive Boundless Vol. 3 standalone CIA.

Reuses the Vol. 3 dual-ROM `.pak` (`build/vol3/black2-nitrofs-1.pak`), the
compiled Vol. 3 resident ELF (`build/project/black2-boundless-vol3/resident/`),
and Vol. 2's Boundless autoload tables (`boundless_al{4,6,8}.bin`,
`boundless_ost_wild.bin`) to emit `build/cia-variants/boundless-vol3/boundless-vol3.cia`
with its own Title ID (`000400000F930000`) and save folder (`boundless-vol3`)
so Vol. 3 installs cleanly side-by-side with Vol. 2 on a New 3DS HOME Menu.
"""
from __future__ import annotations

import argparse
import hashlib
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
from tools.workspace import common_repo_root  # noqa: E402


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fp:
        while chunk := fp.read(4 * 1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _find_vol2_romfs() -> Path | None:
    roots = [ROOT]
    common = common_repo_root()
    if common is not None:
        roots.append(common)
    for base in roots:
        for variant in ("boundless-b2", "boundless-b2-cascade"):
            cand = base / "build" / "cia-variants" / variant / "romfs"
            if (cand / "boundless_al4.bin").is_file():
                return cand
    return None


def stage_vol3_romfs(pak_path: Path, vol3_cia_dir: Path) -> Path:
    romfs_dir = vol3_cia_dir / "romfs"
    romfs_dir.mkdir(parents=True, exist_ok=True)

    # 1. Link or copy Vol. 3 dual-era .pak
    dest_pak = romfs_dir / f"{VOL3_PAK_BUILD_ID}.pak"
    if dest_pak.exists() or dest_pak.is_symlink():
        dest_pak.unlink()
    try:
        os.link(pak_path, dest_pak)
    except OSError:
        shutil.copy2(pak_path, dest_pak)

    # 2. Copy Boundless autoload binaries, FMVs & texcache from Vol. 2 staged RomFS
    vol2_romfs = _find_vol2_romfs()
    if vol2_romfs is None:
        raise FileNotFoundError(
            "Missing staged Vol. 2 RomFS (boundless_al4.bin). Run `make 3ds-cia` once first "
            "so Vol. 3 can reuse boundless_al{4,6,8}.bin and 60 FPS HD intro FMVs."
        )
    for item in vol2_romfs.iterdir():
        if item.name in (f"{VOL3_PAK_BUILD_ID}.pak", "compat_version.txt", "save_dir.txt", "manifest.json", "rom_sha1.txt"):
            continue
        dst = romfs_dir / item.name
        if dst.exists() or dst.is_symlink():
            if dst.is_dir() and not dst.is_symlink():
                shutil.rmtree(dst)
            else:
                dst.unlink()
        if item.is_dir():
            shutil.copytree(item, dst)
        else:
            try:
                os.link(item, dst)
            except OSError:
                shutil.copy2(item, dst)

    # 3. Copy Vol. 3's exact matching manifest.json, rom_sha1.txt & BW1 terrain height tables
    for name in ("manifest.json", "rom_sha1.txt", "vol3_bw1_heights.bin"):
        src_meta = pak_path.parent / name
        if not src_meta.is_file():
            raise FileNotFoundError(f"Missing Vol. 3 pack asset {src_meta} (re-run `make 3ds-vol3-pak`)")
        shutil.copy2(src_meta, romfs_dir / name)

    # 4. Stamp Vol. 3 compat version & isolated save directory
    (romfs_dir / "compat_version.txt").write_text(
        f"{VOL3_COMPAT_ID} {VOL3_COMPAT_VERSION}\n", encoding="utf-8"
    )
    (romfs_dir / "save_dir.txt").write_text(
        f"sdmc:/3ds/pokebw-3ds/{VOL3_COMPAT_ID}\n", encoding="utf-8"
    )
    return romfs_dir


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pak", type=Path, default=ROOT / "build" / "vol3" / f"{VOL3_PAK_BUILD_ID}.pak")
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--local-3d-bgs", action="store_true")
    parser.add_argument("--stage-only", action="store_true", help="Stage RomFS + recipe without invoking makerom")
    args = parser.parse_args()

    if not args.pak.is_file():
        raise FileNotFoundError(f"Missing Vol. 3 .pak: {args.pak} (run `make 3ds-vol3-pak` first)")

    stage_dir = "resident-debug" if args.debug else "resident"
    elf_path = ROOT / "build" / "project" / f"black2-{VOL3_COMPAT_ID}" / stage_dir / "black2-resident.elf"
    if not elf_path.is_file():
        raise FileNotFoundError(f"Missing Vol. 3 ELF: {elf_path} (run `make 3ds-vol3-elf` first)")

    cia_dir = ROOT / "build" / "cia-variants" / VOL3_COMPAT_ID
    cia_dir.mkdir(parents=True, exist_ok=True)
    romfs_dir = stage_vol3_romfs(args.pak.resolve(), cia_dir)

    meta = {
        "schema": 1,
        "compat": VOL3_COMPAT_ID,
        "content_version": VOL3_COMPAT_VERSION,
        "title_id": VOL3_CIA_TITLE_ID,
        "product_code": VOL3_CIA_PRODUCT_CODE,
        "save_dir": VOL3_COMPAT_ID,
        "elf": str(elf_path),
        "elf_sha256": _sha256(elf_path),
        "pak": str(args.pak.resolve()),
        "pak_size_bytes": args.pak.stat().st_size,
        "romfs_dir": str(romfs_dir),
    }
    (cia_dir / "vol3_stage.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"[vol3-cia] Staged Vol. 3 RomFS at {romfs_dir} (ELF={elf_path.name})")

    # Copy/adapt Vol. 2 RSF, SMDH, and 3D banner into build/cia-variants/boundless-vol3/
    vol2_cia_dir = _find_vol2_romfs().parent
    src_rsf = next(vol2_cia_dir.glob("*.rsf"), None)
    src_smdh = next(vol2_cia_dir.glob("*.smdh"), None)
    src_bnr = next(vol2_cia_dir.glob("*.bnr"), None)
    if src_rsf is not None:
        rsf_txt = src_rsf.read_text(encoding="utf-8")
        import re
        rsf_txt = re.sub(r'(Title\s*:\s*)"[^"]*"', r'\1"Pokemon Boundless Vol 3"', rsf_txt)
        rsf_txt = re.sub(r'(ProductCode\s*:\s*)"[^"]*"', f'\\1"{VOL3_CIA_PRODUCT_CODE}"', rsf_txt)
        rsf_txt = re.sub(r'(UniqueId\s*:\s*)0x[0-9A-Fa-f]+', r'\g<1>0xF9300', rsf_txt)
        (cia_dir / f"{VOL3_COMPAT_ID}.rsf").write_text(rsf_txt, encoding="utf-8")
    if src_smdh is not None:
        smdh = bytearray(src_smdh.read_bytes())
        # Give Vol. 3 its own distinct 3DS HOME Menu identity across all 16 SMDH language slots.
        if len(smdh) >= 0x2008 and smdh[:4] == b"SMDH":
            short_b = "Boundless Vol. 3".encode("utf-16-le").ljust(0x80, b"\x00")[:0x80]
            long_b = "Pokemon Boundless Vol. 3\nBW1 + BW2 + Johto Trilogy".encode("utf-16-le").ljust(0x100, b"\x00")[:0x100]
            pub_b = "Boundless Team".encode("utf-16-le").ljust(0x80, b"\x00")[:0x80]
            for lang_idx in range(16):
                base = 0x0008 + lang_idx * 0x200
                smdh[base : base + 0x80] = short_b
                smdh[base + 0x80 : base + 0x180] = long_b
                smdh[base + 0x180 : base + 0x200] = pub_b
        (cia_dir / f"{VOL3_COMPAT_ID}.smdh").write_bytes(smdh)
    if src_bnr is not None:
        shutil.copy2(src_bnr, cia_dir / f"{VOL3_COMPAT_ID}.bnr")

    if args.stage_only:
        return 0

    # Package standalone .cia via makerom if present
    makerom_cands = [ROOT / "build/cia-tools/bin/makerom"]
    common = common_repo_root()
    if common is not None:
        makerom_cands.append(common / "build/cia-tools/bin/makerom")
    makerom = next((p for p in makerom_cands if p.is_file()), None)
    if makerom is not None and (cia_dir / f"{VOL3_COMPAT_ID}.rsf").is_file():
        cia_out = cia_dir / f"{VOL3_COMPAT_ID}.cia"
        subprocess.run(
            [
                str(makerom), "-f", "cia", "-o", str(cia_out.resolve()),
                "-target", "t", "-exefslogo",
                "-rsf", str((cia_dir / f"{VOL3_COMPAT_ID}.rsf").resolve()),
                "-elf", str(elf_path.resolve()),
                "-icon", str((cia_dir / f"{VOL3_COMPAT_ID}.smdh").resolve()),
                "-banner", str((cia_dir / f"{VOL3_COMPAT_ID}.bnr").resolve()),
            ],
            cwd=cia_dir,
            check=True,
        )
        print(f"[vol3-cia] Built standalone CIA: {cia_out} ({cia_out.stat().st_size / 1024 / 1024:.1f} MiB)")
    else:
        print(
            f"[vol3-cia] Staged ready (makerom not found); ELF={elf_path} RomFS={romfs_dir}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
