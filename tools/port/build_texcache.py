#!/usr/bin/env python3
"""Build and cache RomFS pre-xBRZ / pre-swizzled PICA200 texture cache (texcache.bin).

Compiles tools/port/gen_texcache.c against the patched port_gx3d_texture.c and
port_xbrz.c from 3ds_port/ + patches/port/{0003,0004} into build/host/gen_texcache,
runs it multi-threaded over a BW2PAK + manifest.json, and caches the resulting
texcache.bin under build/texcache-cache/ keyed by source + pack hashes.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HOST_DIR = ROOT / "build" / "host"
CACHE_DIR = ROOT / "build" / "texcache-cache"

PATCHES = (
    ROOT / "patches" / "port" / "0003-nitro-2d-renderer-and-upscaling.patch",
    ROOT / "patches" / "port" / "0004-nitro-3d-geometry-engine.patch",
)
GEN_SRC = ROOT / "tools" / "port" / "gen_texcache.c"


def _common_repo_root() -> Path | None:
    """Return the main checkout root when running inside a linked git worktree."""
    try:
        out = subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", "--git-common-dir"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return None
    if not out:
        return None
    common_git = Path(out)
    common_git = (ROOT / common_git).resolve() if not common_git.is_absolute() else common_git.resolve()
    candidate = common_git.parent
    return candidate if candidate != ROOT and candidate.is_dir() else None


def _search_dirs(primary: Path, rel: tuple[str, ...]) -> list[Path]:
    dirs = [primary]
    common = _common_repo_root()
    if common is not None:
        fallback = common.joinpath(*rel)
        if fallback != primary:
            dirs.append(fallback)
    return dirs


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _builder_key() -> str:
    h = hashlib.sha256()
    for p in (
        GEN_SRC,
        ROOT / "3ds_port" / "nitro" / "include" / "nitro_port_gx3d_texture.h",
        ROOT / "3ds_port" / "nitro" / "src" / "port_gx3d_texture.c",
        *PATCHES,
    ):
        if p.is_file():
            h.update(p.name.encode())
            h.update(_sha256_file(p).encode())
    return h.hexdigest()[:16]


def ensure_gen_texcache() -> Path:
    key = _builder_key()
    bin_name = f"gen_texcache-{key}"
    for host_dir in _search_dirs(HOST_DIR, ("build", "host")):
        candidate = host_dir / bin_name
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate
    HOST_DIR.mkdir(parents=True, exist_ok=True)
    bin_path = HOST_DIR / bin_name

    cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
    if not cc:
        raise RuntimeError("No C compiler found on PATH to build gen_texcache")

    with tempfile.TemporaryDirectory(prefix="texcache-cc-") as tmp:
        stage = Path(tmp)
        port_dir = stage / "port"
        shutil.copytree(ROOT / "3ds_port" / "nitro", port_dir / "nitro")
        for patch in PATCHES:
            r = subprocess.run(
                ["git", "apply", str(patch)],
                cwd=stage,
                capture_output=True,
                text=True,
            )
            if r.returncode != 0:
                raise RuntimeError(f"Failed applying {patch.name}: {r.stderr.strip()}")

        tmp_out = bin_path.with_suffix(".tmp")
        cmd = [
            cc,
            "-std=c99",
            "-O3",
            "-Wall",
            "-Wextra",
            "-Wno-unused-function",
            "-pthread",
            f"-I{port_dir / 'nitro' / 'include'}",
            str(GEN_SRC),
            str(port_dir / "nitro" / "src" / "port_gx3d_texture.c"),
            str(port_dir / "nitro" / "src" / "port_xbrz.c"),
            "-o",
            str(tmp_out),
        ]
        subprocess.run(cmd, check=True)
        os.replace(tmp_out, bin_path)

    # Clean up stale older gen_texcache-* binaries
    for old in HOST_DIR.glob("gen_texcache-*"):
        if old != bin_path and not old.name.endswith(".tmp"):
            old.unlink(missing_ok=True)
    return bin_path


def build_or_stage_texcache(
    pack: Path,
    manifest: Path,
    dest: Path,
    *,
    pack_sha256: str | None = None,
    manifest_sha256: str | None = None,
    threads: int | None = None,
    verify: bool = False,
) -> Path:
    gen_bin = ensure_gen_texcache()
    p_sha = pack_sha256 or _sha256_file(pack)
    m_sha = manifest_sha256 or _sha256_file(manifest)
    cache_key = hashlib.sha256(f"{gen_bin.name}:{p_sha}:{m_sha}".encode()).hexdigest()[:16]

    cache_name = f"texcache-{cache_key}.bin"
    dest.parent.mkdir(parents=True, exist_ok=True)
    for cache_dir in _search_dirs(CACHE_DIR, ("build", "texcache-cache")):
        hit = cache_dir / cache_name
        if hit.is_file() and hit.stat().st_size > 40:
            shutil.copy2(hit, dest)
            print(f"[texcache] cache hit ({hit.stat().st_size // 1024} KB) -> {dest}")
            return dest

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cached = CACHE_DIR / cache_name

    n_threads = threads or min(max(os.cpu_count() or 4, 1), 16)
    tmp_cache = cached.with_suffix(".tmp")
    cmd = [
        str(gen_bin),
        "--pak",
        str(pack),
        "--manifest",
        str(manifest),
        "--out",
        str(tmp_cache),
        "--threads",
        str(n_threads),
    ]
    if verify:
        cmd.append("--verify")
    subprocess.run(cmd, check=True)
    os.replace(tmp_cache, cached)
    shutil.copy2(cached, dest)
    return dest


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Build RomFS pre-xBRZ / pre-swizzled texture cache")
    ap.add_argument("--pak", type=Path, required=True)
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--threads", type=int, default=None)
    ap.add_argument("--verify", action="store_true")
    ns = ap.parse_args()
    build_or_stage_texcache(ns.pak, ns.manifest, ns.out, threads=ns.threads, verify=ns.verify)
