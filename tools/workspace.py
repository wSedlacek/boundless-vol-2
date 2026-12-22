#!/usr/bin/env python3
"""Unified workspace, ROM, cache, and worktree discovery helpers for boundless-vol-2.

Handles linked git worktrees sharing read-only caches (`build/upstream`,
`build/cia-tools`, `build/save-collection`, `build/fmv-cache`,
`build/texcache-cache`, `build/libretro`, and `roms/`) with the main checkout.
"""
from __future__ import annotations

import os
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CLEAN_B2_SHA256 = "2e6b2415354aa41471bc7617068dce059a59931bf5c4348a264f8043f297683a"
CLEAN_B2_SHA1 = "e51e6dfb8678a3d19dcd2a10691b96a569ca0abb"
CLEAN_B2_SIZE = 536870912

CLEAN_W2_SHA256 = "3e50aec3db401332175a5d2b5fe2a68ac1a05ec63995dba9d1506b1b51837446"
CLEAN_W2_SIZE = 536870912
CLEAN_B1_SHA256 = "b9979189d299a0231d01c8885c0d054b706976ffc75427ca59d84e0ce1493034"

BB2_PATCH_VERSION = "1.1.0"
BB2_PATCH_FILENAME = "boundless-black-2-v1.1.0.xdelta"
BB2_PATCH_SIZE = 76218083
BB2_PATCH_SHA256 = "f5114662588c1c8862e413168b35009b1ee5835ee36e0a6254e30b060523d516"
BB2_ROM_SIZE = 536870912
BB2_ROM_SHA256 = "de9de7d5d0bb6acd1e6fd7275b88ee84957cb1e9b2f87acb7f5b4c5813864949"
BB2_DOWNLOAD_URL = "https://magickappy.github.io/boundless-black-2/download/"

_B2_FILENAMES = (
    "Pokémon Black 2 (USA, Europe).nds",
    "Poke\u0301mon Black 2 (USA, Europe).nds",
    "black2.nds",
)
_W2_FILENAMES = (
    "Pokémon White 2 (USA, Europe).nds",
    "Poke\u0301mon White 2 (USA, Europe).nds",
    "white2.nds",
)
_B1_FILENAMES = (
    "Pokémon Black (USA, Europe).nds",
    "Poke\u0301mon Black (USA, Europe).nds",
    "Pokémon White (USA, Europe).nds",
    "Poke\u0301mon White (USA, Europe).nds",
    "black.nds",
    "black1.nds",
)


def main_repo_root(repo: Path = ROOT) -> Path | None:
    """Return the main checkout root when running inside a linked git worktree."""
    try:
        out = subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "--git-common-dir"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return None
    if not out:
        return None
    common = Path(out)
    common = (repo / common).resolve() if not common.is_absolute() else common.resolve()
    candidate = common.parent if common.name == ".git" else common
    return candidate if candidate != repo.resolve() and candidate.is_dir() else None


common_repo_root = main_repo_root


def search_roots(repo: Path = ROOT) -> list[Path]:
    """Return `[repo]` plus the main repo checkout when running in a linked worktree."""
    roots = [repo.resolve()]
    main = main_repo_root(repo)
    if main is not None and main not in roots:
        roots.append(main)
    return roots


def resolve_upstream_dir(name: str, repo: Path = ROOT) -> Path:
    """Resolve `build/upstream/<name>`, falling back to the main checkout in worktrees."""
    local = repo / "build" / "upstream" / name
    if local.exists():
        return local
    common = common_repo_root(repo)
    if common is not None:
        shared = common / "build" / "upstream" / name
        if shared.exists():
            return shared
    return local


def resolve_shared_dir(
    rel: str | Path,
    *,
    require_file: str | None = None,
    repo: Path = ROOT,
) -> Path:
    """Resolve a `build/...` cache directory, falling back to the main checkout."""
    local = repo / rel
    if local.is_dir() and (require_file is None or (local / require_file).is_file()):
        return local
    common = common_repo_root(repo)
    if common is not None:
        shared = common / rel
        if shared.is_dir() and (require_file is None or (shared / require_file).is_file()):
            return shared
    return local


def find_bw2_3ds(explicit: str | Path | None = None) -> Path | None:
    """Return the unified monorepo root (or an explicit override)."""
    if explicit:
        p = Path(explicit).expanduser().resolve()
        if (p / "tools" / "port" / "build_cia.py").is_file() or (p / "tools" / "build_cia.py").is_file():
            return p
        return None
    return ROOT


def require_bw2_3ds(explicit: str | Path | None = None) -> Path:
    found = find_bw2_3ds(explicit)
    if found is None:
        raise FileNotFoundError(f"Invalid 3DS repository override: {explicit!r}")
    return found


def find_boundless_repo(explicit: str | Path | None = None) -> Path | None:
    """Return the unified monorepo root (or an explicit override)."""
    if explicit:
        p = Path(explicit).expanduser().resolve()
        if (p / "tools" / "nds" / "build_patch.py").is_file() or (p / "tools" / "build_patch.py").is_file():
            return p
        return None
    return ROOT


def require_boundless_repo(explicit: str | Path | None = None) -> Path:
    found = find_boundless_repo(explicit)
    if found is None:
        raise FileNotFoundError(f"Invalid Boundless repository override: {explicit!r}")
    return found


def _find_vanilla_rom(
    explicit: str | Path | None,
    env_key: str,
    filenames: tuple[str, ...],
) -> Path | None:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    if os.environ.get(env_key):
        candidates.append(Path(os.environ[env_key]).expanduser())
    for base in search_roots():
        for fn in filenames:
            candidates.append(base / "roms" / fn)
    for rom_dir in (
        Path.home() / "ROMS" / "Pokémon" / "NDS",
        Path.home() / "ROMS" / "Poke\u0301mon" / "NDS",
        Path.home() / "ROMS" / "NDS",
        Path.home() / "ROMS",
    ):
        for fn in filenames:
            candidates.append(rom_dir / fn)

    for c in candidates:
        if c.is_file():
            return c.resolve()
    return None


def find_vanilla_black2(explicit: str | Path | None = None) -> Path | None:
    return _find_vanilla_rom(explicit, "BLACK2_ROM", _B2_FILENAMES)


def find_vanilla_white2(explicit: str | Path | None = None) -> Path | None:
    return _find_vanilla_rom(explicit, "WHITE2_ROM", _W2_FILENAMES)


def find_vanilla_black1(explicit: str | Path | None = None) -> Path | None:
    return _find_vanilla_rom(explicit, "BLACK1_ROM", _B1_FILENAMES)


def find_boundless_black2(explicit: str | Path | None = None) -> Path | None:
    """Locate base `roms/boundless_black2.nds` across worktree or main checkout."""
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    if os.environ.get("BB2_ROM"):
        candidates.append(Path(os.environ["BB2_ROM"]).expanduser())
    for base in search_roots():
        candidates.append(base / "roms" / "boundless_black2.nds")
    for c in candidates:
        if c.is_file():
            return c.resolve()
    return None


def find_local_patch_file(name: str) -> Path | None:
    """Locate an untracked file under gitignored `patches/local/` across worktree or main checkout."""
    for base in search_roots():
        cand = (base / "patches" / "local" / name)
        if cand.is_file():
            resolved = cand.resolve()
            if resolved.is_relative_to((base / "patches" / "local").resolve()):
                return resolved
    return None


def find_shared_save_collection(explicit: str | Path | None = None) -> Path | None:
    """Locate the shared save-collection directory (`build/save-collection`)."""
    if explicit:
        p = Path(explicit).expanduser()
        cand = p / "build" / "save-collection" if (p / "build" / "save-collection" / "catalog.json").is_file() else p
        if (cand / "catalog.json").is_file():
            return cand.resolve()

    val = os.environ.get("BW2_SAVE_COLLECTION")
    if val:
        p = Path(val).expanduser()
        if (p / "catalog.json").is_file():
            return p.resolve()

    for base in search_roots():
        cand = base / "build" / "save-collection"
        if (cand / "catalog.json").is_file():
            return cand.resolve()

    return None


def find_libretro_core() -> Path | None:
    """Locate `melondsds_libretro.dylib` across current worktree or main checkout."""
    env_core = os.environ.get("HEADLESS_NDS_CORE")
    if env_core:
        p = Path(env_core).expanduser()
        if p.is_file():
            return p.resolve()
    for base in search_roots():
        cand = base / "build" / "libretro" / "melondsds_libretro.dylib"
        if cand.is_file():
            return cand.resolve()
    return None


def vol2_rom(*, local_3d_bgs: bool) -> Path:
    """Vol. II ROM built on the Vol. I ROM that carries the same 3D battle backgrounds."""
    rel = "build/nds/bb2_vol2_3d.nds" if local_3d_bgs else "build/nds/bb2_vol2.nds"
    for root in search_roots(ROOT):
        if (root / rel).is_file():
            return root / rel
    make = "make vol2 LOCAL_3D_BGS=1" if local_3d_bgs else "make vol2"
    raise FileNotFoundError(f"Missing {rel}. Run `{make}` first.")


def battle_bg_mode(table_narc: bytes) -> str:
    """Classify a/1/5/1 as 'definitive' (Definitive Edition) or 'local' (local HQ set).

    Every Boundless ROM carries one of the two; anything else is a broken build.
    """
    if table_narc[:4] != b"NARC" or table_narc[0x10:0x14] != b"BTAF":
        raise ValueError("a/1/5/1 is not a NARC")
    count = struct.unpack_from("<H", table_narc, 0x18)[0]
    start, end = struct.unpack_from("<II", table_narc, 0x1C) if count else (0, 0)
    if count == 5 and end - start == 22 * 44:
        return "definitive"
    if end - start == 84 * 44:
        return "local"
    raise ValueError(
        f"a/1/5/1 has {count} files with a {end - start}-byte table; "
        "expected Definitive Edition (5 files, 968 B) or local HQ (3696 B) 3D battle backgrounds"
    )
