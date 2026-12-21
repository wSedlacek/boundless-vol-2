#!/usr/bin/env python3
"""Build, verify, and stage clean public website deltas (NDS .nds + New 3DS .cia).

Public website releases ALWAYS build fresh native-2D-background artifacts and
refuse/strip every local-only build setting (LOCAL_3D_BGS, BOUNDLESS_LOCAL_EXTENSION,
BOUNDLESS_LOCAL_3D_BGS, LOCAL_FEATURES_MK). Every generated NDS ROM, 3DS ELF,
staged CIA RomFS pack, and compressed browser VCDIFF delta is verified before
updating `web/public/patcher/manifest.json`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from collections.abc import Mapping
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))
if str(ROOT / "tools" / "port") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools" / "port"))

from tools.release_notices import write_notices  # noqa: E402
from workspace import (  # noqa: E402
    BB2_DOWNLOAD_URL,
    BB2_PATCH_FILENAME,
    BB2_PATCH_SHA256,
    BB2_PATCH_SIZE,
    BB2_PATCH_VERSION,
    BB2_ROM_SHA256,
    BB2_ROM_SIZE,
    CLEAN_B2_SHA1,
    CLEAN_B2_SHA256,
    CLEAN_B2_SIZE,
    find_boundless_black2 as _ws_find_boundless_black2,
    find_vanilla_black2 as _ws_find_vanilla_black2,
    main_repo_root as detect_main_repo_root,
)

XDELTA_SOURCE_WINDOW = "536870912"

# Local-only build toggles that must NEVER affect public website deltas.
LOCAL_BUILD_ENV_VARS = (
    "LOCAL_3D_BGS",
    "BOUNDLESS_LOCAL_EXTENSION",
    "BOUNDLESS_LOCAL_3D_BGS",
    "LOCAL_FEATURES_MK",
)
_TRUTHY_ENV_VALUES = frozenset({"1", "true", "yes", "on"})

# Canonical battle background NitroFS invariants for public releases:
# - Native 2D (no-3d): a/0/1/1 has 593 files, a/1/5/1[0] is 22*44 = 968 bytes.
# - Public Definitive Edition 3D BGs (OFF by default): a/0/1/1 has 2221 files,
#   a/1/5/1 has 5 files ([3]=3D, [4]=Classic 2D) with a/1/5/1[0] still 968 bytes.
# - Local private 3D BGs (MUST be rejected): a/0/1/1 has 890 files and
#   a/1/5/1[0] is 84*44 = 3696 bytes.
NATIVE_BATTLE_BG_ARC = "a/0/1/1"
NATIVE_BATTLE_BG_FILE_COUNT = 593
DEFINITIVE_BATTLE_BG_FILE_COUNT = 2221
PUBLIC_BATTLE_BG_FILE_COUNTS = frozenset({NATIVE_BATTLE_BG_FILE_COUNT, DEFINITIVE_BATTLE_BG_FILE_COUNT})
NATIVE_BATTLE_BG_TABLE_ARC = "a/1/5/1"
NATIVE_BATTLE_BG_TABLE_MEMBER0_BYTES = 22 * 44  # 968 bytes (22 native bgIDs * 44 bytes)

CLASSIC_2D_COMPANION_PATCH = {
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
        "lightweight Vol. I + Vol. II delta on top — zero Boundless Black 2 v1.1.0 or 3D BG assets redistributed."
    ),
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(2 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def assert_no_local_build_env(env: Mapping[str, str] | None = None) -> None:
    """Refuse to build public website deltas when any local build toggle is active."""
    source = os.environ if env is None else env
    active: list[str] = []
    for key in ("LOCAL_3D_BGS", "BOUNDLESS_LOCAL_3D_BGS"):
        val = source.get(key, "").strip().lower()
        if val in _TRUTHY_ENV_VALUES:
            active.append(f"{key}={source.get(key)}")
    for key in ("BOUNDLESS_LOCAL_EXTENSION", "LOCAL_FEATURES_MK"):
        val = source.get(key, "").strip()
        if val:
            active.append(f"{key}={val}")
    if active:
        raise RuntimeError(
            "Public website delta releases must NEVER use local build settings: "
            + ", ".join(active)
        )


def sanitized_public_env(base_env: Mapping[str, str] | None = None) -> dict[str, str]:
    """Return a clean subprocess environment with all local-only build settings stripped."""
    env = dict(os.environ if base_env is None else base_env)
    for key in LOCAL_BUILD_ENV_VARS:
        env.pop(key, None)
    env["LOCAL_3D_BGS"] = "0"
    return env


def run_cmd(cmd: list[str], *, cwd: Path | None = None, env: dict[str, str] | None = None) -> None:
    print(f"+ {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=cwd, env=env, check=True)


# ---------------------------------------------------------------------------
# Pure-Python NARC / NDS NitroFS / PAK provenance inspectors
# ---------------------------------------------------------------------------

def _inspect_narc_bytes(data: bytes, label: str) -> tuple[int, list[tuple[int, int]]]:
    """Return (file_count, [(start, end), ...]) from a NARC binary."""
    if len(data) < 28 or data[:4] != b"NARC":
        raise RuntimeError(f"Invalid NARC header for {label}")
    header_size = struct.unpack_from("<H", data, 12)[0]
    pos = header_size
    if pos + 12 > len(data) or data[pos : pos + 4] != b"BTAF":
        raise RuntimeError(f"Missing BTAF section in NARC {label}")
    _btaf_size, count = struct.unpack_from("<II", data, pos + 4)
    entries: list[tuple[int, int]] = []
    off = pos + 12
    for _ in range(count):
        if off + 8 > len(data):
            raise RuntimeError(f"Truncated BTAF table in NARC {label}")
        entries.append(struct.unpack_from("<II", data, off))
        off += 8
    return count, entries


def _read_nds_nitrofs_files(rom_path: Path, wanted_paths: set[str]) -> dict[str, bytes]:
    """Extract specific NitroFS files by path from an NDS ROM without external deps."""
    with rom_path.open("rb") as f:
        header = f.read(0x60)
        if len(header) < 0x50:
            raise RuntimeError(f"NDS ROM too small: {rom_path}")
        fnt_off, fnt_size, fat_off, fat_size = struct.unpack_from("<4I", header, 0x40)
        f.seek(fnt_off)
        fnt = f.read(fnt_size)
        f.seek(fat_off)
        fat = f.read(fat_size)

        fat_count = len(fat) // 8
        found_ids: dict[str, int] = {}

        def walk_dir(dir_id: int, prefix: str) -> None:
            idx = dir_id - 0xF000
            entry_off = idx * 8
            if entry_off + 8 > len(fnt):
                return
            sub_off, first_file_id, _parent = struct.unpack_from("<IHH", fnt, entry_off)
            pos = sub_off
            fid = first_file_id
            while pos < len(fnt):
                type_len = fnt[pos]
                pos += 1
                if type_len == 0:
                    break
                is_dir = bool(type_len & 0x80)
                name_len = type_len & 0x7F
                name = fnt[pos : pos + name_len].decode("ascii", errors="replace")
                pos += name_len
                full = f"{prefix}/{name}" if prefix else name
                if is_dir:
                    sub_dir_id = struct.unpack_from("<H", fnt, pos)[0]
                    pos += 2
                    walk_dir(sub_dir_id, full)
                else:
                    if full in wanted_paths:
                        found_ids[full] = fid
                    fid += 1

        walk_dir(0xF000, "")

        result: dict[str, bytes] = {}
        for rel_path in wanted_paths:
            if rel_path not in found_ids:
                raise RuntimeError(f"Missing NitroFS file '{rel_path}' in {rom_path}")
            fid = found_ids[rel_path]
            if fid >= fat_count:
                raise RuntimeError(f"Invalid FAT ID {fid} for '{rel_path}' in {rom_path}")
            start, end = struct.unpack_from("<II", fat, fid * 8)
            f.seek(start)
            result[rel_path] = f.read(end - start)
        return result


def _assert_native_battle_bg_narcs(bg_arc_bytes: bytes, table_arc_bytes: bytes, source_label: str) -> None:
    """Assert that a/0/1/1 and a/1/5/1 contain only public battle backgrounds (zero local private 3D BG assets)."""
    bg_count, _ = _inspect_narc_bytes(bg_arc_bytes, f"{source_label}:{NATIVE_BATTLE_BG_ARC}")
    if bg_count not in PUBLIC_BATTLE_BG_FILE_COUNTS:
        raise RuntimeError(
            f"Refusing public release: {source_label} {NATIVE_BATTLE_BG_ARC} has {bg_count} files "
            f"(expected public count {sorted(PUBLIC_BATTLE_BG_FILE_COUNTS)}; local 3D battle backgrounds detected?)"
        )
    tbl_count, tbl_entries = _inspect_narc_bytes(table_arc_bytes, f"{source_label}:{NATIVE_BATTLE_BG_TABLE_ARC}")
    if tbl_count < 1:
        raise RuntimeError(f"Refusing public release: {source_label} {NATIVE_BATTLE_BG_TABLE_ARC} is empty")
    if bg_count == DEFINITIVE_BATTLE_BG_FILE_COUNT and tbl_count != 5:
        raise RuntimeError(
            f"Refusing public release: {source_label} {NATIVE_BATTLE_BG_TABLE_ARC} has {tbl_count} files "
            f"(expected 5 for public Definitive 3D backgrounds)"
        )
    m0_start, m0_end = tbl_entries[0]
    m0_size = m0_end - m0_start
    if m0_size != NATIVE_BATTLE_BG_TABLE_MEMBER0_BYTES:
        raise RuntimeError(
            f"Refusing public release: {source_label} {NATIVE_BATTLE_BG_TABLE_ARC}[0] is {m0_size} bytes "
            f"(expected native 2D size {NATIVE_BATTLE_BG_TABLE_MEMBER0_BYTES}; local 3D battle backgrounds detected?)"
        )


def verify_clean_nds_rom(rom_path: Path) -> None:
    """Verify an NDS ROM contains strictly native 2D battle backgrounds (never local 3D BGs)."""
    if not rom_path.is_file():
        raise FileNotFoundError(f"NDS ROM not found: {rom_path}")
    files = _read_nds_nitrofs_files(rom_path, {NATIVE_BATTLE_BG_ARC, NATIVE_BATTLE_BG_TABLE_ARC})
    _assert_native_battle_bg_narcs(
        files[NATIVE_BATTLE_BG_ARC],
        files[NATIVE_BATTLE_BG_TABLE_ARC],
        source_label=rom_path.name,
    )


def verify_clean_elf_report(report_path: Path) -> dict:
    """Verify the resident 3DS ELF was built cleanly without debug or local 3D backgrounds."""
    if not report_path.is_file():
        raise FileNotFoundError(f"3DS resident build report not found: {report_path}")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if report.get("build") != "pass" or report.get("exit_code") != 0:
        raise RuntimeError(f"Refusing public release: 3DS resident build did not pass ({report_path})")
    if report.get("debug") is not False:
        raise RuntimeError(f"Refusing public release: 3DS resident ELF is a debug build ({report_path})")
    if report.get("local_3d_bgs") is not False:
        raise RuntimeError(
            f"Refusing public release: 3DS resident ELF was built with local 3D backgrounds "
            f"(local_3d_bgs={report.get('local_3d_bgs')!r} in {report_path})"
        )
    from build_artifact import verify_resident_build  # type: ignore

    verify_resident_build(report_path, game="black2", compat="boundless-b2")
    return report


def _read_pak_files_by_manifest(pak_path: Path, manifest_path: Path, wanted_paths: set[str]) -> dict[str, bytes]:
    """Read specific NitroFS paths out of a staged `black2-nitrofs-1.pak` + `manifest.json`."""
    from builder.pack import ENTRY as PAK_ENTRY, HEADER as PAK_HEADER, MAGIC as PAK_MAGIC  # type: ignore

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    id_by_path: dict[str, int] = {}
    for item in manifest.get("files", []):
        p = item.get("path")
        if p in wanted_paths:
            id_by_path[p] = int(item["id"])
    missing = wanted_paths - set(id_by_path)
    if missing:
        raise RuntimeError(f"Missing manifest entries {sorted(missing)} in {manifest_path}")

    wanted_ids = {fid: path for path, fid in id_by_path.items()}
    result: dict[str, bytes] = {}
    with pak_path.open("rb") as f:
        hdr = f.read(PAK_HEADER.size)
        if len(hdr) < PAK_HEADER.size:
            raise RuntimeError(f"Truncated BW2PAK header in {pak_path}")
        magic, _ver, _build_id, _rom_sha1, entry_count = PAK_HEADER.unpack(hdr)
        if magic != PAK_MAGIC:
            raise RuntimeError(f"Invalid BW2PAK header in {pak_path}")
        table = f.read(entry_count * PAK_ENTRY.size)
        for i in range(entry_count):
            fid, offset, size = PAK_ENTRY.unpack_from(table, i * PAK_ENTRY.size)
            if fid in wanted_ids:
                f.seek(offset)
                result[wanted_ids[fid]] = f.read(size)
    if len(result) != len(wanted_paths):
        raise RuntimeError(f"Could not read all requested entries from {pak_path}")
    return result


def verify_clean_cia_stage(
    stage_dir: Path,
    *,
    expected_nds_sha256: str,
    expected_elf_report_path: Path,
) -> None:
    """Verify staged CIA report, ELF provenance, and packed NitroFS contain zero local 3D BGs."""
    cia_report_path = stage_dir / "report.json"
    if not cia_report_path.is_file():
        raise FileNotFoundError(f"Missing staged CIA report: {cia_report_path}")
    cia_report = json.loads(cia_report_path.read_text(encoding="utf-8"))
    elf_report = verify_clean_elf_report(expected_elf_report_path)

    expected_rep_sha = sha256_file(expected_elf_report_path)
    if cia_report.get("build_report_sha256") != expected_rep_sha:
        raise RuntimeError(
            "Refusing public release: staged CIA build_report_sha256 does not match clean ELF report"
        )
    if cia_report.get("elf_sha256") != elf_report.get("elf_sha256"):
        raise RuntimeError(
            "Refusing public release: staged CIA elf_sha256 does not match clean resident ELF"
        )
    actual_rom_sha = cia_report.get("recipe", {}).get("final_rom_sha256")
    if actual_rom_sha != expected_nds_sha256:
        raise RuntimeError(
            f"Refusing public release: staged CIA final_rom_sha256 ({actual_rom_sha}) "
            f"does not match verified clean NDS ROM ({expected_nds_sha256})"
        )

    pak_path = stage_dir / "romfs" / "black2-nitrofs-1.pak"
    manifest_path = stage_dir / "romfs" / "manifest.json"
    if not pak_path.is_file() or not manifest_path.is_file():
        raise FileNotFoundError(f"Missing staged RomFS pak/manifest under {stage_dir / 'romfs'}")
    pak_files = _read_pak_files_by_manifest(pak_path, manifest_path, {NATIVE_BATTLE_BG_ARC, NATIVE_BATTLE_BG_TABLE_ARC})
    _assert_native_battle_bg_narcs(
        pak_files[NATIVE_BATTLE_BG_ARC],
        pak_files[NATIVE_BATTLE_BG_TABLE_ARC],
        source_label=pak_path.name,
    )


# ---------------------------------------------------------------------------
# Input discovery & recipe / VCDIFF helpers
# ---------------------------------------------------------------------------

def find_vanilla_black2(explicit: str | None) -> Path:
    found = _ws_find_vanilla_black2(explicit)
    if found is None:
        raise FileNotFoundError(
            "Could not locate clean Pokémon Black 2 (USA, Europe).nds. Pass --vanilla-rom or set BLACK2_ROM."
        )
    return found


def find_boundless_black2_rom(explicit: str | None) -> Path:
    found = _ws_find_boundless_black2(explicit)
    if found is None:
        raise FileNotFoundError("Missing roms/boundless_black2.nds. Run `make base-roms` or pass --bb2-rom.")
    return found


def find_boundless_black2_patch(explicit: str | None, search_roots: list[Path]) -> Path:
    if explicit:
        p = Path(explicit).expanduser()
        if p.is_file():
            return p.resolve()
    for base in search_roots:
        for rel in (
            Path("patches") / "nds" / "upstream" / BB2_PATCH_FILENAME,
            Path("patches") / "upstream" / BB2_PATCH_FILENAME,
        ):
            cand = base / rel
            if cand.is_file():
                return cand.resolve()
    raise FileNotFoundError(
        f"Could not locate {BB2_PATCH_FILENAME} in patches/nds/upstream/. Pass --bb2-patch."
    )


def detect_base_version() -> str:
    for rel in (Path("patches") / "nds" / "manifest.json", Path("Makefile")):
        cand = ROOT / rel
        if cand.is_file():
            m = re.search(r"boundless-black-2-v(\d+\.\d+\.\d+)", cand.read_text(encoding="utf-8"))
            if m:
                return m.group(1)
    return BB2_PATCH_VERSION


def generate_recipe(
    *,
    vanilla_rom: Path,
    base_xdelta: Path,
    vol2_xdelta: Path,
    recipe_out: Path,
    content_version: str,
    variant_id: str = "boundless-b2",
) -> Path:
    """Build a verified compat recipe JSON pointing at the freshly built clean public xdeltas."""
    import cia_inputs  # type: ignore

    print(f"Applying clean public patch chain into temporary workspace for {variant_id}...", flush=True)
    with tempfile.TemporaryDirectory(prefix="bb2_recipe_") as td:
        td_path = Path(td)
        base_out = td_path / "stage0_base.nds"
        cia_inputs.apply_xdelta(vanilla_rom, base_xdelta, base_out)
        base_out_sha = sha256_file(base_out)

        vol2_out = td_path / "stage1_vol2.nds"
        cia_inputs.apply_xdelta(base_out, vol2_xdelta, vol2_out)
        final_sha = sha256_file(vol2_out)

        verify_clean_nds_rom(vol2_out)

        patches = [
            {
                "id": f"boundless-b2-{content_version}-base",
                "format": "xdelta",
                "path": str(base_xdelta.resolve()),
                "patch_sha256": sha256_file(base_xdelta),
                "input_sha256": CLEAN_B2_SHA256,
                "output_sha256": base_out_sha,
            },
            {
                "id": "boundless-b2-vol2",
                "format": "xdelta",
                "path": str(vol2_xdelta.resolve()),
                "patch_sha256": sha256_file(vol2_xdelta),
                "input_sha256": base_out_sha,
                "output_sha256": final_sha,
            },
        ]

        base_bytes = vanilla_rom.read_bytes()
        patched_bytes = vol2_out.read_bytes()
        analysis = cia_inputs.analyze_nds_compatibility(base_bytes, patched_bytes)
        exec_hashes: dict[str, str] = {}
        for comp_key, info in sorted(analysis["executable_changes"].items()):
            h = info.get("patched_sha256")
            if h:
                exec_hashes[comp_key] = h

    recipe = {
        "schema_version": 1,
        "game_id": "black2",
        "variant_id": variant_id,
        "content_version": content_version,
        "save": {
            "dir": "sdmc:/3ds/pokebw-3ds/boundless-b2",
            "schema": "boundless-1m",
            "size_bytes": 1048576,
        },
        "presentation": {
            "title_short": "Boundless Black 2",
            "title_long": "Pokemon Boundless Black 2 Vol. I Vol. II",
            "publisher": "boundless-vol-2",
            "banner_mode": "3d",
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
    print(f"Wrote verified public recipe: {recipe_out} ({len(exec_hashes)} pinned exec components)", flush=True)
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
    print(
        f"  ✓ Verified bit-for-bit identical ({target_sha[:16]}…): "
        f"{gz_size / 1048576:.2f} MB gz ({raw_size / 1048576:.2f} MB raw)",
        flush=True,
    )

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


def _build_clean_public_cia(
    *,
    vanilla_rom: Path,
    base_xdelta: Path,
    vol2_xdelta: Path,
    expected_nds_sha256: str,
    content_version: str,
    clean_env: dict[str, str],
) -> Path:
    """Build and verify a clean native-2D 3DS CIA inside an isolated public staging directory."""
    stage_dir = ROOT / "build" / "release" / "cia-stage" / "boundless-b2"
    recipe_path = ROOT / "build" / "release" / "cia-stage" / "recipe-boundless-b2.json"

    generate_recipe(
        vanilla_rom=vanilla_rom,
        base_xdelta=base_xdelta,
        vol2_xdelta=vol2_xdelta,
        recipe_out=recipe_path,
        content_version=content_version,
        variant_id="boundless-b2",
    )

    print("Building/verifying clean native-2D 3DS resident ELF (--compat boundless-b2)...", flush=True)
    run_cmd(
        [sys.executable, "tools/port/build_sdk.py", "--game", "black2", "--compat", "boundless-b2"],
        cwd=ROOT,
        env=clean_env,
    )
    elf_report_path = ROOT / "build" / "project" / "black2-boundless-b2" / "resident" / "report.json"
    verify_clean_elf_report(elf_report_path)

    print(f"Packaging isolated public 3DS CIA -> {stage_dir} ...", flush=True)
    run_cmd(
        [
            sys.executable,
            "tools/port/build_cia.py",
            "--recipe",
            str(recipe_path),
            "--rom",
            str(vanilla_rom),
            "--banner",
            "3d",
            "--output-dir",
            str(stage_dir),
        ],
        cwd=ROOT,
        env=clean_env,
    )

    verify_clean_cia_stage(
        stage_dir,
        expected_nds_sha256=expected_nds_sha256,
        expected_elf_report_path=elf_report_path,
    )

    report_path = stage_dir / "report.json"
    cia_name = "bb2_vol2.cia"
    if report_path.is_file():
        cia_name = json.loads(report_path.read_text(encoding="utf-8")).get("cia_filename") or cia_name
    built_cia = stage_dir / cia_name
    if not built_cia.is_file():
        raise FileNotFoundError(f"Expected built public CIA not found at {built_cia}")
    return built_cia


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--vanilla-rom", default=None, help="Path to clean Pokémon Black 2 (USA, Europe).nds")
    p.add_argument("--bb2-rom", default=None, help="Path to Boundless Black 2 v1.1.0 .nds ROM")
    p.add_argument("--bb2-patch", default=None, help=f"Path to {BB2_PATCH_FILENAME}")
    p.add_argument("--xdelta3", default="xdelta3", help="Path to xdelta3 binary")
    p.add_argument("--nds-only", action="store_true", help="Emit NDS ROM web delta only (skip 3DS CIA)")
    p.add_argument("--also-desktop-xdelta", action="store_true", help="Also write standard LZMA .xdelta alongside .vcdiff.gz")
    p.add_argument("--chunk-mb", type=int, default=80, help="Split .vcdiff.gz into N-MB chunks (0 = single file; default: 80)")
    p.add_argument("--gzip-level", type=int, default=6, help="Gzip level 1..9 (default: 6)")
    p.add_argument("--base-url", default="", help="Optional CDN/R2 base URL written into web/public/patcher/manifest.json")
    p.add_argument("--stage-web-public", action="store_true", help="Cleanly replace web/public/patcher/releases/<ver>/ for local preview")
    p.add_argument("--version", default=None, help="Override release version label (default: auto-detected)")
    return p.parse_args()


def main() -> int:
    # 1. Hard-refuse any active local build settings before touching anything.
    assert_no_local_build_env()
    clean_env = sanitized_public_env()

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
    print(f"Verified base ROM (Black 2): {vanilla_rom} ({vanilla_sha[:16]}…)", flush=True)

    main_root = detect_main_repo_root()
    search_roots = [ROOT] + ([main_root] if main_root and main_root != ROOT else [])

    bb2_patch = find_boundless_black2_patch(args.bb2_patch, search_roots)
    bb2_patch_sha = sha256_file(bb2_patch)
    if bb2_patch_sha != BB2_PATCH_SHA256:
        raise RuntimeError(
            f"Boundless Black 2 patch SHA-256 mismatch!\n"
            f"  File:     {bb2_patch}\n"
            f"  Actual:   {bb2_patch_sha}\n"
            f"  Expected: {BB2_PATCH_SHA256} ({BB2_PATCH_FILENAME})"
        )
    print(f"Verified companion patch ({BB2_PATCH_FILENAME}): {bb2_patch} ({bb2_patch_sha[:16]}…)", flush=True)

    bb2_rom = find_boundless_black2_rom(args.bb2_rom)
    bb2_rom_sha = sha256_file(bb2_rom)
    if bb2_rom_sha != BB2_ROM_SHA256:
        raise RuntimeError(
            f"Boundless Black 2 v{BB2_PATCH_VERSION} ROM SHA-256 mismatch!\n"
            f"  File:     {bb2_rom}\n"
            f"  Actual:   {bb2_rom_sha}\n"
            f"  Expected: {BB2_ROM_SHA256}"
        )
    print(f"Verified Stage-1 ROM (Boundless Black 2 v{BB2_PATCH_VERSION}): {bb2_rom} ({bb2_rom_sha[:16]}…)", flush=True)

    # 2. Always build fresh clean native-2D NDS ROM + verified xdelta chain in ROOT.
    make_targets = ["nds"] if args.nds_only else ["release"]
    print(f"Building clean native-2D NDS artifacts in {ROOT}: make {' '.join(make_targets)} LOCAL_3D_BGS=0 ...", flush=True)
    run_cmd(["make", *make_targets, "LOCAL_3D_BGS=0"], cwd=ROOT, env=clean_env)

    clean_nds_rom = ROOT / "build" / "nds" / "bb2_vol2.nds"
    verify_clean_nds_rom(clean_nds_rom)
    clean_nds_sha = sha256_file(clean_nds_rom)
    print(f"Verified clean native-2D NDS ROM: {clean_nds_rom} ({clean_nds_sha[:16]}…)", flush=True)

    base_ver = detect_base_version()
    content_version = args.version or f"{base_ver}-vol2"
    now_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    release_dir = ROOT / "build" / "release" / "web-deltas" / content_version
    parts_dir = release_dir / "chunks"
    if parts_dir.exists():
        shutil.rmtree(parts_dir)
    parts_dir.mkdir(parents=True, exist_ok=True)
    rel_url_prefix = f"./patcher/releases/{content_version}"

    releases_manifest: list[dict] = []
    label_core = "Boundless Black 2 Vol. I + Vol. II"
    fname_core = "boundless-black2-vol2"

    # 3. Emit clean public NDS ROM browser delta.
    nds_name = f"{fname_core}.nds"
    nds_gz = release_dir / f"{nds_name}.vcdiff.gz"
    nds_desktop = (release_dir / f"{nds_name}.xdelta") if args.also_desktop_xdelta else None
    n_gz, n_raw, n_sha = build_vcdiff_gz(
        xdelta3_bin=args.xdelta3,
        source_path=bb2_rom,
        target_path=clean_nds_rom,
        out_gz_path=nds_gz,
        gzip_level=args.gzip_level,
        also_desktop_xdelta=nds_desktop,
    )
    n_parts = split_into_parts(nds_gz, parts_dir, rel_url_prefix, args.chunk_mb)
    releases_manifest.append({
        "id": "boundless-b2-vol2-nds",
        "title": f"{label_core} (DS ROM)",
        "subtitle": (
            f"Official Vol. II build with native battle backgrounds — chains your {BB2_PATCH_FILENAME} "
            "onto clean Pokémon Black 2, then applies our lightweight delta."
        ),
        "badge": "NDS .ROM",
        "version": content_version,
        "platform": "nds-rom",
        "featured": args.nds_only,
        "has3dBackgrounds": False,
        "companionPatch": CLASSIC_2D_COMPANION_PATCH,
        "builtAt": now_iso,
        "outputFilename": nds_name,
        "outputSize": clean_nds_rom.stat().st_size,
        "outputSha256": clean_nds_sha,
        "expectedInputTitle": "Pokémon Black 2 (USA, Europe).nds",
        "expectedInputGameCode": "IREO",
        "expectedInputSize": CLEAN_B2_SIZE,
        "expectedInputSha256": CLEAN_B2_SHA256,
        "patchSize": n_gz,
        "patchUncompressedSize": n_raw,
        "patchSha256": n_sha,
        "parts": n_parts,
        "highlights": [
            "Official public Vol. II build — native 2D battle backgrounds (zero BB2 v1.1.0 or 3D BG redistribution)",
            "All Layer 1 engine features, Battle Scan, Native AI, DexNav, OST & 29 Vol. II NARCs",
            f"Tiny Stage 2 delta over Boundless Black 2 v{BB2_PATCH_VERSION} ({n_gz / 1048576:.1f} MB → {clean_nds_rom.stat().st_size / 1048576:.1f} MB .nds)",
        ],
    })

    # 4. Build and emit clean public New 3DS CIA browser delta (default unless --nds-only).
    if not args.nds_only:
        base_xdelta = ROOT / "build" / "release" / f"boundless-black-2-v{base_ver}-enhanced-from-black2.xdelta"
        vol2_xdelta = ROOT / "build" / "release" / "boundless-black2-vol2.xdelta"
        for p in (base_xdelta, vol2_xdelta):
            if not p.is_file():
                raise FileNotFoundError(f"Expected freshly built xdelta not found: {p}")

        built_cia = _build_clean_public_cia(
            vanilla_rom=vanilla_rom,
            base_xdelta=base_xdelta,
            vol2_xdelta=vol2_xdelta,
            expected_nds_sha256=clean_nds_sha,
            content_version=content_version,
            clean_env=clean_env,
        )

        cia_name = f"{fname_core}.cia"
        cia_gz = release_dir / f"{cia_name}.vcdiff.gz"
        cia_desktop = (release_dir / f"{cia_name}.xdelta") if args.also_desktop_xdelta else None
        c_gz, c_raw, c_sha = build_vcdiff_gz(
            xdelta3_bin=args.xdelta3,
            source_path=bb2_rom,
            target_path=built_cia,
            out_gz_path=cia_gz,
            gzip_level=args.gzip_level,
            also_desktop_xdelta=cia_desktop,
        )
        c_parts = split_into_parts(cia_gz, parts_dir, rel_url_prefix, args.chunk_mb)
        releases_manifest.insert(0, {
            "id": "boundless-b2-vol2-cia",
            "title": f"{label_core} (New 3DS)",
            "subtitle": (
                f"Official native New 3DS widescreen build with native battle backgrounds — chains your "
                f"{BB2_PATCH_FILENAME} onto clean Pokémon Black 2, then applies our delta."
            ),
            "badge": "New 3DS .CIA",
            "version": content_version,
            "platform": "3ds-cia",
            "featured": True,
            "has3dBackgrounds": False,
            "companionPatch": CLASSIC_2D_COMPANION_PATCH,
            "builtAt": now_iso,
            "outputFilename": cia_name,
            "outputSize": built_cia.stat().st_size,
            "outputSha256": sha256_file(built_cia),
            "expectedInputTitle": "Pokémon Black 2 (USA, Europe).nds",
            "expectedInputGameCode": "IREO",
            "expectedInputSize": CLEAN_B2_SIZE,
            "expectedInputSha256": CLEAN_B2_SHA256,
            "patchSize": c_gz,
            "patchUncompressedSize": c_raw,
            "patchSha256": c_sha,
            "parts": c_parts,
            "highlights": [
                f"Official public Vol. II build ({content_version}) — native 2D battle backgrounds, zero local extensions",
                "400×240 widescreen, stereoscopic 3D, 1×–4× speed-up & LiveSync",
                f"Streamed in {len(c_parts)} chunk(s) ({c_gz / 1048576:.1f} MB → {built_cia.stat().st_size / 1048576:.1f} MB .cia)",
            ],
            "savePath": "sdmc:/3ds/pokebw-3ds/boundless-b2/save.sav",
            "titleId": "000400000B2D6100",
        })

    # 5. Replace web/public/patcher/manifest.json and optionally replace staged local preview chunks.
    manifest = {
        "schemaVersion": 1,
        "updatedAt": now_iso,
        "baseUrl": args.base_url.rstrip("/") if args.base_url else "",
        "releases": releases_manifest,
    }
    write_notices(release_dir)
    shutil.copyfile(release_dir / "licenses.txt", parts_dir / "licenses.txt")
    manifest_text = json.dumps(manifest, indent=2) + "\n"
    (release_dir / "manifest.json").write_text(manifest_text, encoding="utf-8")

    web_manifest = ROOT / "web" / "public" / "patcher" / "manifest.json"
    web_manifest.parent.mkdir(parents=True, exist_ok=True)
    web_manifest.write_text(manifest_text, encoding="utf-8")

    if args.stage_web_public:
        web_releases_root = ROOT / "web" / "public" / "patcher" / "releases"
        if web_releases_root.exists():
            shutil.rmtree(web_releases_root)
        web_chunks_dest = web_releases_root / content_version
        shutil.copytree(parts_dir, web_chunks_dest)
        print(f"Replaced local web preview chunks at: {web_chunks_dest}", flush=True)

    print("\n" + "=" * 76)
    print(f"Clean Public Website Deltas Ready: {content_version}")
    print(f"  Manifest:   {web_manifest}")
    print(f"  Chunks dir: {parts_dir}")
    for r in releases_manifest:
        print(
            f"  • {r['outputFilename']:42s} | patch {r['patchSize'] / 1048576:6.1f} MB "
            f"({len(r['parts'])} part(s)) -> {r['outputSize'] / 1048576:6.1f} MB "
            f"| SHA-256 {r['outputSha256'][:16]}…"
        )
    print("\nNext steps:")
    if args.stage_web_public:
        print("  • Preview locally:  make serve-pages   (then open #vol-patcher)")
    else:
        print("  • Preview locally:  make release-web-local && make serve-pages")
    print(f"  • Upload to R2/CDN: sync `{parts_dir}/*` -> `<CDN>/patcher/releases/{content_version}/`")
    print("                      and run `make release-web BASE_URL=https://your-cdn.example.com`")
    print("=" * 76)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
