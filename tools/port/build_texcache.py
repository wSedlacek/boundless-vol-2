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
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools.workspace import default_jobs, global_store_dir, prune_lru, sha256_file, shared_dirs, stage_file  # noqa: E402

HOST_DIR = ROOT / "build" / "host"
CACHE_DIR = ROOT / "build" / "texcache-cache"

PATCHES = (
    ROOT / "patches" / "port" / "0003-nitro-2d-renderer-and-upscaling.patch",
    ROOT / "patches" / "port" / "0004-nitro-3d-geometry-engine.patch",
)
GEN_SRC = ROOT / "tools" / "port" / "gen_texcache.c"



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
            h.update(sha256_file(p).encode())
    return h.hexdigest()[:16]


def ensure_gen_texcache() -> Path:
    key = _builder_key()
    bin_name = f"gen_texcache-{key}"
    for host_dir in shared_dirs(HOST_DIR, "build/host"):
        candidate = host_dir / bin_name
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate
    HOST_DIR.mkdir(parents=True, exist_ok=True)
    bin_path = HOST_DIR / bin_name

    cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
    if not cc:
        raise RuntimeError("No C compiler found on PATH to build gen_texcache")

    with tempfile.TemporaryDirectory(prefix="texcache-cc-") as tmp, tempfile.TemporaryDirectory(dir=HOST_DIR) as out:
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

        tmp_out = Path(out) / bin_name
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
    p_sha = pack_sha256 or sha256_file(pack)
    m_sha = manifest_sha256 or sha256_file(manifest)
    cache_key = hashlib.sha256(f"{gen_bin.name}:{p_sha}:{m_sha}".encode()).hexdigest()[:16]

    cache_name = f"texcache-{cache_key}.bin"
    dest.parent.mkdir(parents=True, exist_ok=True)
    store_dir = global_store_dir("texcache")
    for cache_dir in (store_dir, *shared_dirs(CACHE_DIR, "build/texcache-cache")):
        hit = cache_dir / cache_name
        if hit.is_file() and hit.stat().st_size > 40:
            try:
                os.utime(hit, None)
            except OSError:
                pass
            stage_file(hit, dest)
            print(f"[texcache] cache hit ({hit.stat().st_size // 1024} KB) -> {dest}")
            return dest

    cached = store_dir / cache_name

    n_threads = threads or default_jobs(cap=16)
    with tempfile.TemporaryDirectory(dir=store_dir) as tmp:
        tmp_cache = Path(tmp) / cache_name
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
    prune_lru(store_dir, max_entries=6, pattern="texcache-*.bin")
    stage_file(cached, dest)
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
