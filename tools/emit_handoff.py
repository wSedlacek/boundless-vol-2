#!/usr/bin/env python3
"""Emit `output/handoff.json` — the formal build contract between bw2-boundless and bw2-3ds.

Records every built NDS ROM variant (`enhanced`, `redux`, `nuzlocke`, `redux-nuzlocke`),
its SHA-256/SHA-1, any generated `.xdelta` patch chain, and exact ARM9 + modified
overlay executable hashes (matching `bw2-3ds/tools/cia_inputs.py` byte-for-byte).

Uses a stat-keyed cache (`build/.handoff-cache.json`) so re-running after unchanged
files finishes in milliseconds.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from workspace import (  # noqa: E402
    CLEAN_B2_SHA1,
    CLEAN_B2_SHA256,
    find_vanilla_black2,
    search_roots,
)

HANDOFF_SCHEMA = 1
CACHE_PATH = ROOT / "build" / ".handoff-cache.json"
DEFAULT_OUT = ROOT / "output" / "handoff.json"


# ---------------------------------------------------------------------------
# Fast stat-keyed hashing & NDS executable component analyzer
# ---------------------------------------------------------------------------

def _load_cache() -> dict:
    if CACHE_PATH.is_file():
        try:
            data = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except (OSError, ValueError):
            pass
    return {}


def _save_cache(cache: dict) -> None:
    try:
        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        CACHE_PATH.write_text(json.dumps(cache, indent=2) + "\n", encoding="utf-8")
    except OSError:
        pass


def _file_sig(path: Path) -> str:
    st = path.stat()
    return f"{path.resolve()}|{st.st_size}|{st.st_mtime_ns}"


def cached_hashes(path: Path, cache: dict) -> dict[str, object]:
    sig = _file_sig(path)
    entry = cache.get(f"hash:{sig}")
    if isinstance(entry, dict) and "sha256" in entry and "sha1" in entry:
        return entry
    h256 = hashlib.sha256()
    h1 = hashlib.sha1()
    size = 0
    with path.open("rb") as f:
        while True:
            chunk = f.read(4 * 1024 * 1024)
            if not chunk:
                break
            h256.update(chunk)
            h1.update(chunk)
            size += len(chunk)
    entry = {"size": size, "sha256": h256.hexdigest(), "sha1": h1.hexdigest()}
    cache[f"hash:{sig}"] = entry
    return entry


def _decompress_blz(data: bytes) -> bytes:
    if len(data) < 8:
        raise ValueError("BLZ payload too short")
    buffertop_and_bottom, extra_len = struct.unpack_from("<II", data, len(data) - 8)
    header_len = (buffertop_and_bottom >> 24) & 0xFF
    compressed_len = buffertop_and_bottom & 0xFFFFFF
    if compressed_len == 0 or compressed_len > len(data) or header_len < 8 or header_len > compressed_len:
        raise ValueError("invalid BLZ footer bounds")
    prefix_len = len(data) - compressed_len
    out_len = len(data) + extra_len
    if out_len > 64 * 1024 * 1024:
        raise ValueError("BLZ decompressed size exceeds 64 MiB")
    out = bytearray(out_len)
    out[:prefix_len] = data[:prefix_len]
    src = len(data) - header_len
    dst = out_len
    while src > prefix_len and dst > prefix_len:
        src -= 1
        flags = data[src]
        for bit in range(8):
            if src <= prefix_len or dst <= prefix_len:
                break
            if not (flags & (0x80 >> bit)):
                src -= 1
                dst -= 1
                out[dst] = data[src]
            else:
                b1 = data[src - 1]
                b2 = data[src - 2]
                src -= 2
                length = ((b1 >> 4) & 0xF) + 3
                disp = (((b1 & 0xF) << 8) | b2) + 3
                for _ in range(length):
                    dst -= 1
                    out[dst] = out[dst + disp]
    if dst != prefix_len:
        raise ValueError("BLZ decompression mismatch")
    return bytes(out)


def _normalize_arm9(raw: bytes) -> bytes:
    if len(raw) >= 12:
        buffertop_and_bottom, extra_len = struct.unpack_from("<II", raw, len(raw) - 8)
        header_len = (buffertop_and_bottom >> 24) & 0xFF
        compressed_len = buffertop_and_bottom & 0xFFFFFF
        if extra_len > 0 and 8 <= header_len <= compressed_len <= len(raw):
            try:
                return _decompress_blz(raw)
            except ValueError:
                pass
    return raw


def _extract_exec_hashes(rom_path: Path, cache: dict) -> dict[str, str]:
    """Extract normalized SHA-256 for arm9, arm7, and all ARM9/ARM7 overlays."""
    sig = _file_sig(rom_path)
    cached = cache.get(f"exec:{sig}")
    if isinstance(cached, dict):
        return cached

    rom = rom_path.read_bytes()
    arm9_off, _arm9_entry, _arm9_ram, arm9_size = struct.unpack_from("<4I", rom, 0x20)
    arm7_off, _arm7_entry, _arm7_ram, arm7_size = struct.unpack_from("<4I", rom, 0x30)
    fat_off, fat_size = struct.unpack_from("<2I", rom, 0x48)
    y9_off, y9_size = struct.unpack_from("<2I", rom, 0x50)
    y7_off, y7_size = struct.unpack_from("<2I", rom, 0x58)

    result: dict[str, str] = {}
    arm9_norm = _normalize_arm9(rom[arm9_off : arm9_off + arm9_size])
    result["arm9"] = hashlib.sha256(arm9_norm).hexdigest()
    result["arm7"] = hashlib.sha256(rom[arm7_off : arm7_off + arm7_size]).hexdigest()

    fat_count = fat_size // 8
    for prefix, ov_off, ov_size in (("ov9", y9_off, y9_size), ("ov7", y7_off, y7_size)):
        for idx in range(ov_size // 32):
            base = ov_off + idx * 32
            ov_id, _ram, _rsize, _bss, _is, _ie, file_id, flags = struct.unpack_from("<8I", rom, base)
            compressed = bool(flags & 0x01000000)
            comp_size = flags & 0x00FFFFFF
            raw = b""
            if file_id < fat_count:
                start, end = struct.unpack_from("<2I", rom, fat_off + file_id * 8)
                if 0 <= start <= end <= len(rom):
                    raw = rom[start:end]
            norm = raw
            if compressed and 0 < comp_size <= len(raw):
                try:
                    norm = _decompress_blz(raw[:comp_size]) + raw[comp_size:]
                except ValueError:
                    norm = raw
            result[f"{prefix}_{ov_id:04d}"] = hashlib.sha256(norm).hexdigest()

    cache[f"exec:{sig}"] = result
    return result


def diff_exec_hashes(base_rom: Path | None, patched_rom: Path, cache: dict) -> dict[str, str]:
    """Return `{component: patched_sha256}` for every executable component changed vs base ROM."""
    patched = _extract_exec_hashes(patched_rom, cache)
    if base_rom is None or not base_rom.is_file():
        return {}
    base = _extract_exec_hashes(base_rom, cache)
    changed: dict[str, str] = {}
    for key in sorted(set(base) | set(patched)):
        if base.get(key) != patched.get(key) and key in patched:
            changed[key] = patched[key]
    return changed


# ---------------------------------------------------------------------------
# Git & version detection
# ---------------------------------------------------------------------------

def _git_info() -> dict[str, object]:
    def _run(args: list[str]) -> str:
        try:
            return subprocess.check_output(
                ["git", "-C", str(ROOT), *args],
                stderr=subprocess.DEVNULL,
                text=True,
            ).strip()
        except (OSError, subprocess.SubprocessError):
            return ""

    return {
        "commit": _run(["rev-parse", "HEAD"]),
        "branch": _run(["rev-parse", "--abbrev-ref", "HEAD"]),
        "dirty": bool(_run(["status", "--porcelain"])),
    }


def _detect_base_version() -> str:
    manifest = ROOT / "patches" / "manifest.json"
    if manifest.is_file():
        try:
            text = manifest.read_text(encoding="utf-8")
            m = re.search(r"boundless-black-2-v(\d+\.\d+\.\d+)\.xdelta", text)
            if m:
                return m.group(1)
        except OSError:
            pass
    makefile = ROOT / "Makefile"
    if makefile.is_file():
        m = re.search(r"boundless-black-2-v(\d+\.\d+\.\d+)", makefile.read_text(encoding="utf-8"))
        if m:
            return m.group(1)
    return "1.1.0"


def _find_first(rel_paths: tuple[str, ...]) -> Path | None:
    for base in search_roots():
        for rel in rel_paths:
            cand = base / rel
            if cand.is_file():
                return cand.resolve()
    return None


def _rel_str(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT.resolve()))
    except ValueError:
        return str(path.resolve())


def build_handoff(vanilla_rom: Path | None = None) -> dict:
    cache = _load_cache()
    base_ver = _detect_base_version()
    b2_rom = vanilla_rom if (vanilla_rom and vanilla_rom.is_file()) else find_vanilla_black2()

    # Locate built ROMs
    enh_rom = _find_first(("roms/boundless_black2_enhanced.nds",))
    redux_rom = _find_first(("build/bb2_enhanced_redux.nds",))
    nuz_rom = _find_first(("build/bb2_enhanced_nuzlocke.nds",))
    redux_nuz_rom = _find_first(("build/bb2_enhanced_redux_nuzlocke.nds",))

    def _fresh_patch(patch_path: Path | None, *roms: Path | None) -> Path | None:
        if patch_path is None:
            return None
        pm = patch_path.stat().st_mtime
        for r in roms:
            if r is not None and r.stat().st_mtime > pm + 1.0:
                return None
        return patch_path

    xdelta_base_from_b2 = _fresh_patch(
        _find_first((f"output/boundless-black-2-v{base_ver}-with-cascade-features-from-black2.xdelta",)),
        enh_rom,
    )
    xdelta_redux = _fresh_patch(_find_first(("output/boundless-black2-redux.xdelta",)), enh_rom, redux_rom)
    xdelta_nuz = _fresh_patch(_find_first(("output/boundless-black2-nuzlocke.xdelta",)), enh_rom, nuz_rom)
    xdelta_redux_with_nuz = _fresh_patch(
        _find_first(("output/boundless-black2-redux-with-nuzlocke.xdelta",)),
        enh_rom,
        redux_nuz_rom,
    )

    enh_info = cached_hashes(enh_rom, cache) if enh_rom else None
    redux_info = cached_hashes(redux_rom, cache) if redux_rom else None
    nuz_info = cached_hashes(nuz_rom, cache) if nuz_rom else None
    redux_nuz_info = cached_hashes(redux_nuz_rom, cache) if redux_nuz_rom else None

    def _stage(stage_id: str, patch_path: Path, in_sha: str, out_sha: str) -> dict:
        pinfo = cached_hashes(patch_path, cache)
        return {
            "id": stage_id,
            "format": "xdelta",
            "path": str(patch_path),
            "rel_path": _rel_str(patch_path),
            "patch_size": pinfo["size"],
            "patch_sha256": pinfo["sha256"],
            "input_sha256": in_sha,
            "output_sha256": out_sha,
        }

    def _variant_entry(
        *,
        variant_key: str,
        content_version: str,
        title_long: str,
        rom_path: Path,
        rom_info: dict,
        patches: list[dict],
        patches_complete: bool,
    ) -> dict:
        exec_changes = diff_exec_hashes(b2_rom, rom_path, cache)
        return {
            "key": variant_key,
            "content_version": content_version,
            "title_long": title_long,
            "rom_path": str(rom_path),
            "rom_rel_path": _rel_str(rom_path),
            "rom_size": rom_info["size"],
            "rom_sha256": rom_info["sha256"],
            "rom_sha1": rom_info["sha1"],
            "rom_mtime": int(rom_path.stat().st_mtime),
            "patches": patches,
            "patches_complete": patches_complete,
            "executable_sha256": exec_changes,
            "executable_count": len(exec_changes),
        }

    variants: dict[str, dict] = {}

    if enh_rom and enh_info:
        patches = []
        if xdelta_base_from_b2:
            patches.append(_stage(
                f"boundless-b2-v{base_ver}-enhanced-base",
                xdelta_base_from_b2,
                CLEAN_B2_SHA256,
                str(enh_info["sha256"]),
            ))
        variants["enhanced"] = _variant_entry(
            variant_key="enhanced",
            content_version=f"{base_ver}-enhanced",
            title_long="Pokemon Boundless Black 2 Enhanced",
            rom_path=enh_rom,
            rom_info=enh_info,
            patches=patches,
            patches_complete=bool(patches),
        )

    if redux_rom and redux_info:
        patches = []
        complete = False
        if xdelta_base_from_b2 and xdelta_redux and enh_info:
            patches = [
                _stage(
                    f"boundless-b2-v{base_ver}-enhanced-base",
                    xdelta_base_from_b2,
                    CLEAN_B2_SHA256,
                    str(enh_info["sha256"]),
                ),
                _stage(
                    "boundless-b2-redux",
                    xdelta_redux,
                    str(enh_info["sha256"]),
                    str(redux_info["sha256"]),
                ),
            ]
            complete = True
        variants["redux"] = _variant_entry(
            variant_key="redux",
            content_version=f"{base_ver}-enhanced-redux",
            title_long="Pokemon Boundless Black 2 Enhanced Redux",
            rom_path=redux_rom,
            rom_info=redux_info,
            patches=patches,
            patches_complete=complete,
        )

    if nuz_rom and nuz_info:
        patches = []
        complete = False
        if xdelta_base_from_b2 and xdelta_nuz and enh_info:
            patches = [
                _stage(
                    f"boundless-b2-v{base_ver}-enhanced-base",
                    xdelta_base_from_b2,
                    CLEAN_B2_SHA256,
                    str(enh_info["sha256"]),
                ),
                _stage(
                    "boundless-b2-nuzlocke",
                    xdelta_nuz,
                    str(enh_info["sha256"]),
                    str(nuz_info["sha256"]),
                ),
            ]
            complete = True
        variants["nuzlocke"] = _variant_entry(
            variant_key="nuzlocke",
            content_version=f"{base_ver}-enhanced-nuzlocke",
            title_long="Pokemon Boundless Black 2 Enhanced Nuzlocke",
            rom_path=nuz_rom,
            rom_info=nuz_info,
            patches=patches,
            patches_complete=complete,
        )

    if redux_nuz_rom and redux_nuz_info:
        patches = []
        complete = False
        if xdelta_base_from_b2 and xdelta_redux_with_nuz and enh_info:
            patches = [
                _stage(
                    f"boundless-b2-v{base_ver}-enhanced-base",
                    xdelta_base_from_b2,
                    CLEAN_B2_SHA256,
                    str(enh_info["sha256"]),
                ),
                _stage(
                    "boundless-b2-redux-with-nuzlocke",
                    xdelta_redux_with_nuz,
                    str(enh_info["sha256"]),
                    str(redux_nuz_info["sha256"]),
                ),
            ]
            complete = True
        variants["redux-nuzlocke"] = _variant_entry(
            variant_key="redux-nuzlocke",
            content_version=f"{base_ver}-enhanced-redux-nuzlocke",
            title_long="Pokemon Boundless Black 2 Enhanced Redux Nuzlocke",
            rom_path=redux_nuz_rom,
            rom_info=redux_nuz_info,
            patches=patches,
            patches_complete=complete,
        )

    _save_cache(cache)

    default_variant = "redux" if "redux" in variants else ("enhanced" if "enhanced" in variants else None)
    return {
        "schema_version": HANDOFF_SCHEMA,
        "producer": "bw2-boundless",
        "repo_root": str(ROOT.resolve()),
        "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git": _git_info(),
        "base_version": base_ver,
        "base_rom": {
            "game": "black2",
            "sha256": CLEAN_B2_SHA256,
            "sha1": CLEAN_B2_SHA1,
            "local_path": str(b2_rom) if b2_rom else None,
        },
        "compat_package": {
            "id": "boundless-b2",
            "variant_id": "boundless-b2-cascade",
            "unique_id": "0xB2D61",
            "title_id": "000400000B2D6100",
            "product_code": "CTR-H-BB2C",
            "save_dir": "sdmc:/3ds/pokebw-3ds/boundless-b2",
            "save_schema": "bw2-boundless-1m",
            "save_size_bytes": 1048576,
            "max_nitrofs_files": 512,
        },
        "default_variant": default_variant,
        "variants": variants,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output handoff JSON path")
    parser.add_argument("--vanilla-rom", type=Path, default=None, help="Path to clean Pokémon Black 2 .nds")
    parser.add_argument("--quiet", action="store_true", help="Suppress summary output")
    args = parser.parse_args()

    handoff = build_handoff(vanilla_rom=args.vanilla_rom)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(handoff, indent=2) + "\n", encoding="utf-8")

    if not args.quiet:
        variants = handoff["variants"]
        print(f"Wrote handoff contract: {args.out} ({len(variants)} variant(s), default={handoff['default_variant']})")
        for key, v in variants.items():
            patch_tag = f"{len(v['patches'])} xdelta" if v["patches_complete"] else "direct-rom only"
            print(
                f"  • {key:14s} | {v['content_version']:24s} | rom={v['rom_sha256'][:12]} "
                f"| exec={v['executable_count']:2d} | {patch_tag}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
