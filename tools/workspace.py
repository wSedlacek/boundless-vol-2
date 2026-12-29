#!/usr/bin/env python3
"""Unified workspace, ROM, cache, and worktree discovery helpers for pokemon-unwritten.

Handles linked git worktrees sharing read-only caches (`build/upstream`,
`build/cia-tools`, `build/save-collection`, `build/fmv-cache`,
`build/texcache-cache`, `build/libretro`, and `roms/`) with the main checkout.
"""
from __future__ import annotations

import ctypes
import hashlib
import os
import shutil
import struct
import subprocess
import sys
import tempfile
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
_W1_FILENAMES = (
    "Pokémon White (USA, Europe).nds",
    "Poke\u0301mon White (USA, Europe).nds",
    "white.nds",
    "white1.nds",
)


def sha256_file(path: str | Path) -> str:
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def sha1_file(path: str | Path) -> str:
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha1").hexdigest()


_CLONEFILE_FN = None
_CLONEFILE_CHECKED = False


def global_store_root() -> Path:
    """Return the cross-worktree content-addressed global cache root."""
    override = os.environ.get("BW2_CACHE_DIR")
    if override:
        return Path(override).expanduser().resolve()
    return (Path.home() / ".cache" / "pokemon-unwritten").resolve()


def global_store_dir(name: str, *, create: bool = True) -> Path:
    """Return a named subdirectory inside the cross-worktree global store."""
    rel = Path(name)
    if rel.is_absolute() or ".." in rel.parts or not rel.parts:
        raise ValueError(f"Invalid global store name: {name!r}")
    target = global_store_root() / rel
    if create:
        target.mkdir(parents=True, exist_ok=True)
    return target


def prune_lru(
    directory: Path,
    *,
    max_entries: int,
    pattern: str = "*",
    sidecar_suffixes: tuple[str, ...] = (),
) -> int:
    """Remove oldest entries in `directory` beyond `max_entries` (best-effort, concurrent-safe)."""
    if max_entries < 1 or not directory.is_dir():
        return 0
    entries: list[tuple[int, Path]] = []
    for entry in directory.glob(pattern):
        name = entry.name
        if name.startswith(".") or name.endswith((".tmp", ".lock")):
            continue
        if sidecar_suffixes and any(name.endswith(s) for s in sidecar_suffixes):
            continue
        try:
            entries.append((entry.stat().st_mtime_ns, entry))
        except OSError:
            continue
    if len(entries) <= max_entries:
        return 0
    entries.sort(key=lambda pair: pair[0], reverse=True)
    removed = 0
    for _, old in entries[max_entries:]:
        try:
            if old.is_dir() and not old.is_symlink():
                shutil.rmtree(old, ignore_errors=True)
            else:
                old.unlink(missing_ok=True)
            for sfx in sidecar_suffixes:
                sidecar = old.with_suffix(old.suffix + sfx)
                sidecar.unlink(missing_ok=True)
            removed += 1
        except OSError:
            continue
    return removed


def _get_clonefile_fn():
    global _CLONEFILE_FN, _CLONEFILE_CHECKED
    if not _CLONEFILE_CHECKED:
        _CLONEFILE_CHECKED = True
        if sys.platform == "darwin":
            try:
                lib = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
                fn = lib.clonefile
                fn.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint32]
                fn.restype = ctypes.c_int
                _CLONEFILE_FN = fn
            except (OSError, AttributeError):
                _CLONEFILE_FN = None
    return _CLONEFILE_FN


def try_apfs_clone(src: Path, dst: Path) -> bool:
    """Attempt a zero-copy APFS clonefile(2) of a file or directory on macOS."""
    fn = _get_clonefile_fn()
    if fn is None or dst.exists() or dst.is_symlink():
        return False
    target = src.resolve() if src.is_symlink() else src
    rc = fn(os.fsencode(target), os.fsencode(dst), 0)
    return rc == 0


def clone_or_copy(src: Path, dst: Path, *, allow_symlink: bool = False) -> str:
    """Populate `dst` from `src` using APFS COW clone when possible, falling back to symlink or copy."""
    if try_apfs_clone(src, dst):
        return "clone"
    target = src.resolve() if src.is_symlink() else src
    if allow_symlink:
        dst.symlink_to(target)
        return "symlink"
    if target.is_dir():
        shutil.copytree(target, dst, symlinks=True)
    else:
        shutil.copy2(target, dst)
    return "copy"


def stage_file(src: Path, dst: Path) -> str:
    """Atomically stage file `src` to `dst` using APFS zero-copy clone when available."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{dst.name}.", suffix=".tmp", dir=dst.parent)
    os.close(fd)
    tmp = Path(tmp_name)
    tmp.unlink(missing_ok=True)
    try:
        mode = clone_or_copy(src, tmp, allow_symlink=False)
        os.replace(tmp, dst)
        return mode
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def default_jobs(cap: int | None = None) -> int:
    """Return parallel job count honoring BW2_MAX_JOBS while leaving headroom for concurrent worktrees."""
    override = os.environ.get("BW2_MAX_JOBS", "").strip()
    if override.isdigit() and int(override) >= 1:
        jobs = int(override)
    else:
        cpus = os.cpu_count() or 4
        if cpus >= 6:
            jobs = cpus - 2
        elif cpus >= 3:
            jobs = cpus - 1
        else:
            jobs = 1
    if cap is not None:
        jobs = min(jobs, max(1, int(cap)))
    return max(1, jobs)


def ccache_env_for_build(
    base_dir: Path,
    *,
    compilers: tuple[str, ...] = (),
    env: dict[str, str] | None = None,
) -> dict[str, str]:
    """Return build env wired to the global ccache store if `ccache` is installed."""
    out = dict(os.environ if env is None else env)
    if out.get("NO_CCACHE") == "1":
        return out
    ccache = shutil.which("ccache", path=out.get("PATH"))
    if not ccache:
        return out
    out.setdefault("CCACHE_DIR", str(global_store_dir("ccache")))
    out["CCACHE_BASEDIR"] = str(Path(base_dir).resolve())
    out["CCACHE_NOHASHDIR"] = "1"
    if compilers:
        shim_dir = global_store_dir("ccache-bin")
        ccache_path = Path(ccache).resolve()
        for name in compilers:
            link = shim_dir / name
            try:
                if link.is_symlink() and link.resolve() == ccache_path:
                    continue
                tmp = shim_dir / f".{name}.{os.getpid()}.tmp"
                tmp.unlink(missing_ok=True)
                tmp.symlink_to(ccache_path)
                os.replace(tmp, link)
            except OSError:
                continue
        path_parts = [p for p in out.get("PATH", "").split(os.pathsep) if p and p != str(shim_dir)]
        out["PATH"] = os.pathsep.join([str(shim_dir), *path_parts])
    return out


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
    """Return `[repo]` plus the main repo checkout when running in a linked worktree."""
    roots = [repo.resolve()]
    main = main_repo_root(repo)
    if main is not None and main not in roots:
        roots.append(main)
    return roots


def shared_dirs(primary: Path, rel: str) -> list[Path]:
    """`primary`, then `rel` in this checkout and the main one."""
    return list(dict.fromkeys((primary, *(root / rel for root in search_roots()))))


def resolve_upstream_dir(name: str, repo: Path = ROOT) -> Path:
    """Resolve `build/upstream/<name>`, falling back to the main checkout in worktrees."""
    local = repo / "build" / "upstream" / name
    if local.exists():
        return local
    common = main_repo_root(repo)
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
    common = main_repo_root(repo)
    if common is not None:
        shared = common / rel
        if shared.is_dir() and (require_file is None or (shared / require_file).is_file()):
            return shared
    return local


def rom_directories(platform: str) -> list[Path]:
    roots = [base / "roms" for base in search_roots()]
    if library := os.environ.get("BW2_ROM_DIR"):
        roots.append(Path(library).expanduser())
    return [directory for root in roots for directory in (root, root / platform)]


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
    for rom_dir in rom_directories("NDS"):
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


_SINNOH_FILENAMES = (
    "Platinum Reforged (v0.8.2-beta).nds",
    "platinum_reforged_v0.8.2-beta.nds",
    "platinum_reforged.nds",
)


def find_vanilla_white1(explicit: str | Path | None = None) -> Path | None:
    return _find_vanilla_rom(explicit, "WHITE1_ROM", _W1_FILENAMES)


def find_sinnoh_rom(explicit: str | Path | None = None) -> Path | None:
    source = explicit or os.environ.get("SINNOH_ROM")
    if source:
        path = Path(source).expanduser()
        return path if path.is_file() else None
    return _find_vanilla_rom(None, "SINNOH_ROM", _SINNOH_FILENAMES)


REFORGED_REQUIRED = "Unwritten requires Platinum Reforged v0.8.2-beta. Place it in roms/ or set SINNOH_ROM to its path."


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


def unwritten_base_rom(*, local_3d_bgs: bool) -> Path:
    """Vol. II ROM built on the Vol. I ROM that carries the same 3D battle backgrounds."""
    rel = "build/nds/unwritten_base_3d.nds" if local_3d_bgs else "build/nds/unwritten_base.nds"
    for root in search_roots(ROOT):
        if (root / rel).is_file():
            return root / rel
    make = "make vol2 LOCAL_3D_BGS=1" if local_3d_bgs else "make vol2"
    raise FileNotFoundError(f"Missing {rel}. Run `{make}` first.")


def battle_bg_mode(table_narc: bytes) -> str:
    """Identify the base or local battle background table in a/1/5/1."""
    if table_narc[:4] != b"NARC" or table_narc[0x10:0x14] != b"BTAF":
        raise ValueError("a/1/5/1 is not a NARC")
    count = struct.unpack_from("<H", table_narc, 0x18)[0]
    start, end = struct.unpack_from("<II", table_narc, 0x1C) if count else (0, 0)
    if count == 3 and end - start in (22 * 44, 28 * 44):
        return "native"
    if end - start == 84 * 44:
        return "local"
    raise ValueError(
        f"a/1/5/1 has {count} files with a {end - start}-byte table; "
        "expected native (3 files, 968 or 1232 B) or local HQ (3696 B) battle backgrounds"
    )


def main() -> int:
    finders = {"black2": find_vanilla_black2, "white2": find_vanilla_white2, "black1": find_vanilla_black1,
               "boundless-black2": find_boundless_black2, "sinnoh": find_sinnoh_rom}
    if len(sys.argv) != 2 or sys.argv[1] not in finders:
        print(f"usage: workspace.py {{{','.join(finders)}}}", file=sys.stderr)
        return 2
    rom = finders[sys.argv[1]]()
    if rom:
        print(rom)
    elif sys.argv[1] == "sinnoh":
        print(REFORGED_REQUIRED, file=sys.stderr)
    return 0 if rom else 1


if __name__ == "__main__":
    raise SystemExit(main())
