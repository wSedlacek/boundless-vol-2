#!/usr/bin/env python3
"""Workspace discovery helpers connecting bw2-boundless and bw2-3ds.

Supports both the canonical repository names (`bw2-boundless` / `bw2-3ds`) and
legacy folder names (`boundless-black2-enhanced` / `pokebw-3ds`), as well as
linked git worktrees (falling back to the main checkout's caches/ROMs).
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CLEAN_B2_SHA256 = "2e6b2415354aa41471bc7617068dce059a59931bf5c4348a264f8043f297683a"
CLEAN_B2_SHA1 = "e51e6dfb8678a3d19dcd2a10691b96a569ca0abb"
CLEAN_B2_SIZE = 536870912

CLEAN_W2_SHA256 = "3e50aec3db401332175a5d2b5fe2a68ac1a05ec63995dba9d1506b1b51837446"
CLEAN_W2_SIZE = 536870912
CLEAN_B1_SHA256 = "b9979189d299a0231d01c8885c0d054b706976ffc75427ca59d84e0ce1493034"

CASCADE_W2_VERSION = "0.1.82"
CASCADE_W2_PATCH_FILENAME = "CascadeWhitePatch_0.1.82.xdelta"
CASCADE_W2_PATCH_SHA256 = "56a595ccb05bc9f3885558727b20ef6a041ae3894612d124486f2c78c1e0bc23"
CASCADE_W2_SHA256 = "184b2f953768806bdc2dda79dc99aae8cea059d43e270ceeea19db7c5e88e819"
CASCADE_W2_SIZE = 319291392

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


def search_roots(repo: Path = ROOT) -> list[Path]:
    """Return `[repo]` plus the main repo checkout if running in a linked worktree."""
    roots = [repo.resolve()]
    main = main_repo_root(repo)
    if main is not None and main not in roots:
        roots.append(main)
    return roots


def find_bw2_3ds(explicit: str | Path | None = None) -> Path | None:
    """Locate the sibling `bw2-3ds` (or legacy `pokebw-3ds`) repository."""
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    for env_key in ("BW2_3DS_DIR", "POKEBW3DS_DIR"):
        val = os.environ.get(env_key)
        if val:
            candidates.append(Path(val).expanduser())
    for base in search_roots():
        for name in ("bw2-3ds", "pokebw-3ds"):
            candidates.append(base.parent / name)
    for home_code in (Path.home() / "Code", Path.home() / "code"):
        for name in ("bw2-3ds", "pokebw-3ds"):
            candidates.append(home_code / name)

    seen: set[Path] = set()
    for c in candidates:
        try:
            resolved = c.resolve()
        except OSError:
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        if (resolved / "tools" / "build_cia.py").is_file():
            return resolved
    return None


def require_bw2_3ds(explicit: str | Path | None = None) -> Path:
    found = find_bw2_3ds(explicit)
    if found is None:
        raise FileNotFoundError(
            "Could not locate bw2-3ds (or pokebw-3ds) repository. "
            "Pass --bw2-3ds /path/to/bw2-3ds or set BW2_3DS_DIR."
        )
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


def find_cascade_white_patch(explicit: str | Path | None = None) -> Path | None:
    """Locate the local (gitignored) Cascade White 2 .xdelta patch."""
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    env_patch = os.environ.get("CW_PATCH")
    if env_patch:
        candidates.append(Path(env_patch).expanduser())
    for base in search_roots():
        candidates.append(base / "patches" / "local" / CASCADE_W2_PATCH_FILENAME)
    for c in candidates:
        if c.is_file():
            return c.resolve()
    return None


def find_shared_save_collection(explicit_3ds: str | Path | None = None) -> Path | None:
    """Locate the shared save-collection directory (preferring bw2-3ds's collection)."""
    for env_key in ("BW2_SAVE_COLLECTION",):
        val = os.environ.get(env_key)
        if val:
            p = Path(val).expanduser()
            if (p / "catalog.json").is_file():
                return p.resolve()

    repo_3ds = find_bw2_3ds(explicit_3ds)
    if repo_3ds is not None:
        for base in search_roots(repo_3ds):
            cand = base / "build" / "save-collection"
            if (cand / "catalog.json").is_file():
                return cand.resolve()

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
