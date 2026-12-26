#!/usr/bin/env python3
"""Build, verify, and stage clean public website deltas (NDS .nds + New 3DS .cia).

Public website releases ALWAYS build fresh standard 3D artifacts and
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
import time
from collections.abc import Mapping
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))
if str(ROOT / "tools" / "port") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools" / "port"))

from tools import pages_release  # noqa: E402
from tools.release_notices import write_notices  # noqa: E402
from workspace import (  # noqa: E402
    sha256_file,
    BB2_DOWNLOAD_URL,
    BB2_PATCH_FILENAME,
    BB2_PATCH_SHA256,
    BB2_PATCH_SIZE,
    BB2_PATCH_VERSION,
    BB2_ROM_SHA256,
    BB2_ROM_SIZE,
    CLEAN_B2_SHA256,
    CLEAN_B2_SIZE,
    find_boundless_black2 as _ws_find_boundless_black2,
    find_vanilla_black2 as _ws_find_vanilla_black2,
    main_repo_root as detect_main_repo_root,
)

XDELTA_SOURCE_WINDOW = "536870912"
# Level 9 indexes every other source byte, which takes 2.8 GB per patch. Every 16th gives the same size
# in a third of the memory. Keep in step with XDELTA_ENCODE in the Makefile.
XDELTA_ENCODE = ("-9", "-C", "16,16,4,16,4,36,70")
# More steps than this at once run out of memory and then slow each other down.
PARALLEL_STEPS = 3

# Local-only build toggles that must NEVER affect public website deltas.
LOCAL_BUILD_ENV_VARS = (
    "LOCAL_3D_BGS",
    "BOUNDLESS_LOCAL_EXTENSION",
    "BOUNDLESS_LOCAL_3D_BGS",
    "LOCAL_FEATURES_MK",
)
_TRUTHY_ENV_VALUES = frozenset({"1", "true", "yes", "on"})

# Canonical battle background NitroFS invariants for public releases:
# - Public Definitive Edition 3D BGs (OFF by default): a/0/1/1 has 2221 files,
#   a/1/5/1 has 5 files ([3]=3D, [4]=Classic 2D) with a/1/5/1[0] still 968 bytes.
# - Local private 3D BGs (MUST be rejected): a/0/1/1 has 890 files and
#   a/1/5/1[0] is 84*44 = 3696 bytes.
NATIVE_BATTLE_BG_ARC = "a/0/1/1"
DEFINITIVE_BATTLE_BG_FILE_COUNT = 2221
NATIVE_BATTLE_BG_TABLE_ARC = "a/1/5/1"
NATIVE_BATTLE_BG_TABLE_MEMBER0_BYTES = 22 * 44  # 968 bytes (22 native bgIDs * 44 bytes)

COMPANION_PATCH = {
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
}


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
    env["PUBLIC_RELEASE"] = "1"
    return env


def run_cmd(cmd: list[str], *, cwd: Path | None = None, env: dict[str, str] | None = None) -> None:
    """Run one step and print its output in one piece, since steps overlap."""
    line = " ".join(cmd)
    print(f"+ {line}", flush=True)
    started = time.monotonic()
    done = subprocess.run(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    print(f"{done.stdout}[{time.monotonic() - started:.1f}s] {line}", flush=True)
    done.check_returncode()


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


def _assert_standard_battle_bg_narcs(bg_arc_bytes: bytes, table_arc_bytes: bytes, source_label: str) -> None:
    """Assert that a/0/1/1 and a/1/5/1 contain only public battle backgrounds (zero local private 3D BG assets)."""
    bg_count, _ = _inspect_narc_bytes(bg_arc_bytes, f"{source_label}:{NATIVE_BATTLE_BG_ARC}")
    if bg_count != DEFINITIVE_BATTLE_BG_FILE_COUNT:
        raise RuntimeError(
            f"Refusing public release: {source_label} {NATIVE_BATTLE_BG_ARC} has {bg_count} files "
            f"(expected public count {DEFINITIVE_BATTLE_BG_FILE_COUNT} for standard 3D backgrounds)"
        )
    tbl_count, tbl_entries = _inspect_narc_bytes(table_arc_bytes, f"{source_label}:{NATIVE_BATTLE_BG_TABLE_ARC}")
    if tbl_count < 1:
        raise RuntimeError(f"Refusing public release: {source_label} {NATIVE_BATTLE_BG_TABLE_ARC} is empty")
    if tbl_count != 5:
        raise RuntimeError(
            f"Refusing public release: {source_label} {NATIVE_BATTLE_BG_TABLE_ARC} has {tbl_count} files "
            f"(expected 5 for public Definitive 3D backgrounds)"
        )
    m0_start, m0_end = tbl_entries[0]
    m0_size = m0_end - m0_start
    if m0_size != NATIVE_BATTLE_BG_TABLE_MEMBER0_BYTES:
        raise RuntimeError(
            f"Refusing public release: {source_label} {NATIVE_BATTLE_BG_TABLE_ARC}[0] is {m0_size} bytes "
            f"(expected Definitive size {NATIVE_BATTLE_BG_TABLE_MEMBER0_BYTES}; local 3D battle backgrounds detected?)"
        )


def verify_clean_nds_rom(rom_path: Path) -> None:
    """Verify an NDS ROM contains standard 3D battle backgrounds (never local 3D BGs)."""
    if not rom_path.is_file():
        raise FileNotFoundError(f"NDS ROM not found: {rom_path}")
    files = _read_nds_nitrofs_files(rom_path, {NATIVE_BATTLE_BG_ARC, NATIVE_BATTLE_BG_TABLE_ARC})
    _assert_standard_battle_bg_narcs(
        files[NATIVE_BATTLE_BG_ARC],
        files[NATIVE_BATTLE_BG_TABLE_ARC],
        source_label=rom_path.name,
    )


def verify_clean_elf_report(report_path: Path, compat: str = "boundless-b2") -> dict:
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
    if report.get("livesync_autostart_default", False) is not False:
        raise RuntimeError(
            f"Refusing public release: 3DS resident ELF has LiveSync autostart enabled by default "
            f"(livesync_autostart_default={report.get('livesync_autostart_default')!r} in {report_path}); "
            f"rebuild with --public-release"
        )
    from build_artifact import verify_resident_build  # type: ignore

    verify_resident_build(report_path, game="black2", compat=compat)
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

    verify_staged_backgrounds(stage_dir)


def verify_staged_backgrounds(stage_dir: Path) -> None:
    pak_path = stage_dir / "romfs" / "black2-nitrofs-1.pak"
    manifest_path = stage_dir / "romfs" / "manifest.json"
    if not pak_path.is_file() or not manifest_path.is_file():
        raise FileNotFoundError(f"Missing staged RomFS pak/manifest under {stage_dir / 'romfs'}")
    pak_files = _read_pak_files_by_manifest(pak_path, manifest_path, {NATIVE_BATTLE_BG_ARC, NATIVE_BATTLE_BG_TABLE_ARC})
    _assert_standard_battle_bg_narcs(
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


def verify_patch(xdelta3_bin: str, source: Path, patch: Path, target_sha: str, source_window: str) -> None:
    """Decode a patch, gzipped or not, and check the result without writing it to disk."""
    opener = gzip.open if patch.suffix == ".gz" else open
    decode = [xdelta3_bin, "-d", "-c", "-B", source_window, "-s", str(source)]
    with tempfile.TemporaryFile() as raw:
        with opener(patch, "rb") as packed:
            shutil.copyfileobj(packed, raw, length=2 * 1024 * 1024)
        raw.seek(0)
        with subprocess.Popen(decode, stdin=raw, stdout=subprocess.PIPE) as process:
            assert process.stdout is not None
            actual_sha = hashlib.file_digest(process.stdout, "sha256").hexdigest()
    if process.returncode or actual_sha != target_sha:
        raise RuntimeError(f"Round-trip SHA-256 mismatch for {patch.name}! Expected {target_sha}, got {actual_sha}")


def build_vcdiff_gz(
    *,
    xdelta3_bin: str,
    source_path: Path,
    target_path: Path,
    out_gz_path: Path,
    gzip_level: int = 6,
    also_desktop_xdelta: Path | None = None,
    source_window: str = XDELTA_SOURCE_WINDOW,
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
        *XDELTA_ENCODE,
        "-S",
        "none",
        "-B",
        source_window,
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
    verify_patch(xdelta3_bin, source_path, out_gz_path, target_sha, source_window)
    print(
        f"  ✓ Verified bit-for-bit identical ({target_sha[:16]}…): "
        f"{gz_size / 1048576:.2f} MB gz ({raw_size / 1048576:.2f} MB raw)",
        flush=True,
    )

    if also_desktop_xdelta is not None:
        also_desktop_xdelta.parent.mkdir(parents=True, exist_ok=True)
        # The same patch with LZMA inside, without searching for matches again.
        run_cmd([xdelta3_bin, "recode", "-f", "-S", "lzma", str(raw_vcdiff), str(also_desktop_xdelta)])
        verify_patch(xdelta3_bin, source_path, also_desktop_xdelta, target_sha, source_window)
    raw_vcdiff.unlink(missing_ok=True)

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


def build_public_elfs(clean_env: dict[str, str]) -> None:
    from tools.vol3.vol3_layout import VOL3_COMPAT_ID

    for compat in ("boundless-b2", VOL3_COMPAT_ID):
        run_cmd(
            [sys.executable, "tools/port/build_sdk.py", "--game", "black2", "--compat", compat, "--public-release"],
            cwd=ROOT, env=clean_env,
        )


def build_public_cia(vanilla_rom: Path, clean_env: dict[str, str], volume: int) -> Path:
    from boundless_bridge import build_recipe_from_handoff, load_handoff

    handoff = load_handoff()
    key = f"vol{volume}"
    rom = ROOT / "build/nds" / f"bb2_{key}.nds"
    variant = handoff["variants"][key]
    if not variant["patches_complete"] or variant["rom_sha256"] != sha256_file(rom):
        raise RuntimeError(f"Incomplete or stale {key} xdelta handoff")
    return _build_clean_public_cia(vanilla_rom, rom, build_recipe_from_handoff(handoff, variant), clean_env)


def _build_clean_public_cia(vanilla_rom: Path, patched_rom: Path, recipe: dict, clean_env: dict[str, str]) -> Path:
    stage_dir = ROOT / "build/release/cia-stage" / Path(recipe["cia_filename"]).stem
    shutil.rmtree(stage_dir, ignore_errors=True)
    stage_dir.parent.mkdir(parents=True, exist_ok=True)
    recipe_path = stage_dir.with_suffix(".json")
    pages_release.write_json(recipe_path, recipe)
    elf_report_path = ROOT / "build/project/black2-boundless-b2/resident/report.json"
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
            "--patched-rom",
            str(patched_rom),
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
        expected_nds_sha256=recipe["expected_final_sha256"],
        expected_elf_report_path=elf_report_path,
    )

    built_cia = stage_dir / recipe["cia_filename"]
    if not built_cia.is_file():
        raise FileNotFoundError(f"Expected built public CIA not found at {built_cia}")
    return built_cia


def build_vol3_delta(bb2_rom: Path, clean_env: dict[str, str], args: argparse.Namespace, elfs: Future[None]) -> str:
    from tools.port.build_cia import verify_embedded_file
    from tools.vol3.vol3_layout import VOL3_COMPAT_ID, VOL3_PAK_BUILD_ID

    private = ROOT / "build/release/vol3"
    pak = private / "pack" / f"{VOL3_PAK_BUILD_ID}.pak"
    stage = private / "cia-stage"
    cia = stage / "bb2_vol3.cia"
    run_cmd([sys.executable, "tools/vol3/build_vol3_pak.py", "--out-dir", str(pak.parent)], cwd=ROOT, env=clean_env)
    elfs.result()
    report = ROOT / "build/project" / f"black2-{VOL3_COMPAT_ID}/resident/report.json"
    elf = verify_clean_elf_report(report, VOL3_COMPAT_ID)
    cia.unlink(missing_ok=True)
    run_cmd([sys.executable, "tools/vol3/build_vol3_cia.py", "--pak", str(pak), "--output-dir", str(stage)],
            cwd=ROOT, env=clean_env)
    metadata = json.loads((stage / "vol3_stage.json").read_bytes())
    if not cia.is_file() or not cia.stat().st_size or metadata["elf_sha256"] != elf["elf_sha256"]:
        raise RuntimeError("Missing Vol. III CIA or mismatched resident build")
    verify_embedded_file(cia, pak)
    verify_staged_backgrounds(stage)
    pack = json.loads((pak.parent / "vol3_pak_manifest.json").read_bytes())
    if Path(pack["vol2_rom"]).resolve() != (ROOT / "build/nds/bb2_vol2.nds").resolve():
        raise RuntimeError("Vol. III did not use the release Vol. II ROM")
    # The dual-era patch needs both games. Keep it and its composite source out of the public bundle.
    with tempfile.TemporaryDirectory(dir=private) as tmp:
        source = Path(tmp) / "bb2-and-black.nds"
        with source.open("wb") as out:
            for path in (bb2_rom, Path(pack["bw1_rom"])):
                with path.open("rb") as part:
                    shutil.copyfileobj(part, out, 2 * 1024 * 1024)
        _, _, digest = build_vcdiff_gz(
            xdelta3_bin=args.xdelta3, source_path=source, target_path=cia,
            out_gz_path=private / "bb2_vol3.cia.vcdiff.gz", gzip_level=args.gzip_level,
            source_window=str(1 << 30),
        )
    return digest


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
    p.add_argument("--pages", action="store_true", help="Prepare a source-bound GitHub Pages release")
    p.add_argument("--alpha", action="store_true", help="Label the release and downloaded files as Alpha")
    p.add_argument("--version", default=None, help="Override release version label (default: auto-detected)")
    return p.parse_args()


def main() -> int:
    assert_no_local_build_env()
    clean_env = sanitized_public_env()

    args = parse_args()
    if args.pages:
        if args.nds_only or args.base_url or args.stage_web_public:
            raise ValueError("Pages requires both platforms and bundled chunks")
        source = pages_release.clean_source()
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

    base_ver = detect_base_version()
    content_version = args.version or f"{base_ver}-vol2"
    now_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    release_dir = ROOT / "build" / "release" / "web-deltas" / content_version
    parts_dir = release_dir / "chunks"
    if parts_dir.exists():
        shutil.rmtree(parts_dir)
    parts_dir.mkdir(parents=True, exist_ok=True)
    rel_url_prefix = f"./patcher/releases/{content_version}"

    def make(*goals: str) -> None:
        run_cmd(["make", *goals, "LOCAL_3D_BGS=0"], cwd=ROOT, env=clean_env)

    def web_release(volume: int, ext: str, target: Path, desktop: Path | None = None) -> dict:
        filename = f"bb2_vol{volume}.{ext}"
        if desktop is None and args.also_desktop_xdelta:
            desktop = release_dir / f"{filename}.xdelta"
        gz = release_dir / f"{filename}.vcdiff.gz"
        size, raw_size, digest = build_vcdiff_gz(
            xdelta3_bin=args.xdelta3,
            source_path=bb2_rom,
            target_path=target,
            out_gz_path=gz,
            gzip_level=args.gzip_level,
            also_desktop_xdelta=desktop,
        )
        entry = {
            "id": f"boundless-b2-vol{volume}-{ext}",
            "volume": volume,
            "title": "Boundless Black 2 Vol. " + "I" * volume,
            "subtitle": "Standard 3D",
            "version": args.version or f"{base_ver}-vol{volume}",
            "platform": "nds-rom" if ext == "nds" else "3ds-cia",
            "featured": volume == 2 and ext == "cia",
            "has3dBackgrounds": True,
            "companionPatch": COMPANION_PATCH,
            "builtAt": now_iso,
            "outputFilename": filename,
            "outputSize": target.stat().st_size,
            "outputSha256": sha256_file(target),
            "expectedInputTitle": "Pokémon Black 2 (USA, Europe).nds",
            "expectedInputGameCode": "IREO",
            "expectedInputSize": CLEAN_B2_SIZE,
            "expectedInputSha256": CLEAN_B2_SHA256,
            "patchSize": size,
            "patchUncompressedSize": raw_size,
            "patchSha256": digest,
            "parts": split_into_parts(gz, parts_dir, rel_url_prefix, args.chunk_mb),
        }
        if args.alpha:
            entry["badge"] = "Alpha"
            entry["outputFilename"] = f"bb2_vol{volume}-alpha.{ext}"
        if ext == "cia":
            entry.update(savePath="sdmc:/3ds/pokebw-3ds/boundless-b2/save.sav", titleId="000400000B2D6100")
        return entry

    def nds_release(volume: int) -> dict:
        rom = ROOT / "build/nds" / f"bb2_vol{volume}.nds"
        verify_clean_nds_rom(rom)
        desktop = ROOT / f"build/release/boundless-black-2-v{BB2_PATCH_VERSION}-vol1.xdelta" if volume == 1 else None
        return web_release(volume, "nds", rom, desktop)

    def cia_release(volume: int) -> dict:
        return web_release(volume, "cia", build_public_cia(vanilla_rom, clean_env, volume))

    # The payload targets share build/nds objects, so only one make that links them runs at a time.
    print(f"Building clean standard 3D artifacts in {ROOT} ...", flush=True)
    with ThreadPoolExecutor(max_workers=PARALLEL_STEPS) as pool:
        try:
            if args.nds_only:
                make("nds")
                jobs = [pool.submit(nds_release, volume) for volume in (2, 1)]
            else:
                from tools.port.build_cia import build_cia_tools

                build_cia_tools(skip=False)
                elfs = pool.submit(build_public_elfs, clean_env)
                make("rom", "verify")
                from_black2 = pool.submit(make, "vol1-from-black2-xdelta")
                nds1 = pool.submit(nds_release, 1)
                make("vol2-xdelta")
                vol3 = pool.submit(build_vol3_delta, bb2_rom, clean_env, args, elfs)
                nds2 = pool.submit(nds_release, 2)
                from_black2.result()
                elfs.result()
                make("handoff")
                write_notices(ROOT / "build/release")
                jobs = [nds2, pool.submit(cia_release, 2), nds1, pool.submit(cia_release, 1)]
                vol3_digest = vol3.result()
            releases_manifest = [job.result() for job in jobs]
        except BaseException:
            pool.shutdown(wait=False, cancel_futures=True)
            raise

    web_manifest = ROOT / "web/public/patcher/manifest.json"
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

    if args.pages:
        pages_release.stage(manifest, parts_dir, source, vol3_digest)
        print("Review and commit .github/pages-release.json and web/public/patcher together.")
        return 0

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
