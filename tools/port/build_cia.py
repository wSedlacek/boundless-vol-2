#!/usr/bin/env python3
"""Build standalone HOME Menu CIA packages for pokebw-3ds (Black 2, White 2, and ROM-hack recipes).

Stages packaging under ignored ``build/``:

* makerom + bannertool (via ``tools/port/build_cia_tools.sh``)
* HOME Menu icon/flat-banner art from the player's ROM (``tools/port/home_menu_art.py``)
* Animated 3D Kyurem HOME Menu banner (``tools/port/banner3d/make_banner.py``: Black
  Kyurem for Black 2, White Kyurem for White 2) or flat icon banner
* RomFS tree embedding the verified builder pack + manifest
* ``.smdh`` / ``.bnr`` / ``.cia`` + ``report.json`` provenance manifest

ROM-derived art, packs, patched ROMs, and ``.cia`` packages stay under ``build/``
and are never committed. Hardware install/update remains a separate acceptance gate.

Examples::

    python3 tools/port/build_cia.py --validate-only
    python3 tools/port/build_cia.py --game white2 --validate-only
    python3 tools/port/build_cia.py --game black2 --rom /path/to/black2.nds
    python3 tools/port/build_cia.py --game white2 --rom /path/to/white2.nds
    python3 tools/port/build_cia.py --recipe hack.json --rom /path/to/black2.nds --analyze-only
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path[:0] = [str(ROOT), str(ROOT / "tools" / "port")]
from build_artifact import verify_resident_build
from prepare_project import load_compat_manifest
from builder.extract_rom import manifest_text, parse_nitrofs
from builder.verify_rom import sha1_of
from tools.workspace import main_repo_root, sha256_file
from cia_inputs import (
    ROM_SHA1,
    STOCK_IDENTITIES,
    RecipeStageError,
    RecipeValidationError,
    analyze_nds_compatibility,
    execute_patch_chain,
    get_stock_identity,
    inspect_pack,
    load_recipe,
    parse_unique_id,
    validate_identity_uniqueness,
    write_pak_v2,
)
from tools.workspace import prune_lru, stage_file

CIA_DIR = ROOT / "3ds_port" / "game" / "cia"
RSF_PATH = CIA_DIR / "pokebw2.rsf"
OUT = ROOT / "build" / "cia"
CIA_TOOLS = ROOT / "build" / "cia-tools"
HOME_ART = OUT / "home-menu-art"
ROMFS = OUT / "romfs"

# Locked stock Black 2 homebrew title identity (matches 3ds_port/game/cia/pokebw2.rsf).
EXPECTED_UNIQUE_ID = STOCK_IDENTITIES["black2"]["unique_id"]
EXPECTED_TITLE = STOCK_IDENTITIES["black2"]["rsf_title"]
EXPECTED_PRODUCT_CODE = STOCK_IDENTITIES["black2"]["product_code"]
TITLE_SHORT = STOCK_IDENTITIES["black2"]["title_short"]
TITLE_LONG = STOCK_IDENTITIES["black2"]["title_long"]
TITLE_PUBLISHER = STOCK_IDENTITIES["black2"]["publisher"]
PROGRAM_CIA = OUT / "pokebw2.cia"


def die(message: str, code: int = 1) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(code)


def verify_compat_recipe_version(recipe: dict) -> str | None:
    """Verify a compat-package recipe matches compat/<id>/manifest.json version."""
    compat = recipe.get("compatibility_package")
    if not isinstance(compat, dict) or compat.get("mode") != "compat-package":
        return None
    compat_id = compat.get("id")
    recipe_version = compat.get("version")
    manifest = load_compat_manifest(compat_id)
    expected_version = manifest.get("version")
    if not expected_version:
        raise ValueError(f"compat/{compat_id}/manifest.json is missing 'version'")
    if recipe_version != expected_version:
        raise ValueError(
            f"compat package version mismatch for {compat_id!r}: "
            f"recipe declares {recipe_version!r}, but compat/{compat_id}/manifest.json requires {expected_version!r}; "
            f"update the recipe and rebuild the full CIA RomFS"
        )
    content_version = recipe.get("content_version")
    if content_version and content_version not in manifest["content_versions"]:
        raise ValueError(
            f"recipe content_version {content_version!r} is unsupported by compat/{compat_id} {expected_version!r}"
        )
    return expected_version


def verify_staged_compat_romfs(cia_dir: Path, compat_id: str | None) -> str | None:
    """Verify an already-staged CIA directory's RomFS matches compat/<id>/manifest.json.

    Prevents ELF-only CIA repackaging or debug-CXI builds from silently pairing a
    newer compat ELF (e.g. Boundless Black 2 v1.1.0) with a stale RomFS (e.g. v1.0.10).
    """
    if not compat_id:
        return None
    manifest = load_compat_manifest(compat_id)
    expected_version = manifest.get("version")
    if not expected_version:
        raise ValueError(f"compat/{compat_id}/manifest.json is missing 'version'")

    romfs_dir = cia_dir / "romfs"
    if not romfs_dir.is_dir():
        raise ValueError(f"staged RomFS directory missing: {romfs_dir}")

    stamp_path = romfs_dir / "compat_version.txt"
    expected_stamp = f"{compat_id} {expected_version}"
    if stamp_path.is_file():
        actual_stamp = stamp_path.read_text(encoding="utf-8").strip()
        if actual_stamp != expected_stamp:
            raise ValueError(
                f"staged RomFS compat mismatch in {cia_dir}: "
                f"compat_version.txt has {actual_stamp!r}, expected {expected_stamp!r}; "
                f"rebuild the full CIA with an updated --recipe"
            )

    report_path = cia_dir / "report.json"
    if report_path.is_file():
        try:
            rep = json.loads(report_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ValueError(f"unreadable staged CIA report {report_path}: {exc}") from exc
        rep_compat = rep.get("compat_version")
        if rep_compat is not None and rep_compat != expected_version:
            raise ValueError(
                f"staged CIA {cia_dir} has compat_version {rep_compat!r}, "
                f"expected {expected_version!r}; rebuild the full CIA with an updated --recipe"
            )
        recipe_info = rep.get("recipe")
        if isinstance(recipe_info, dict):
            staged_ver = recipe_info.get("content_version")
            if staged_ver and staged_ver not in manifest["content_versions"]:
                raise ValueError(
                    f"staged CIA {cia_dir} was built for content_version {staged_ver!r}, "
                    f"unsupported by compat/{compat_id} {expected_version!r}; "
                    f"rebuild the full CIA with an updated --recipe"
                )

    if compat_id == "boundless-b2":
        al4_path = romfs_dir / "boundless_al4.bin"
        if not al4_path.is_file():
            raise ValueError(f"staged Boundless RomFS is missing {al4_path.name} in {romfs_dir}")
        al4_raw = al4_path.read_bytes()
        if len(al4_raw) < 20 or al4_raw[:8] != b"BB2AL4\0\0":
            raise ValueError(f"invalid header in {al4_path}")
        _al4_base, al4_payload_size = struct.unpack_from("<II", al4_raw, 8)
        if expected_version.startswith("1.1.") and al4_payload_size < 150000:
            raise ValueError(
                f"staged RomFS in {cia_dir} contains pre-v1.1.0 boundless_al4.bin "
                f"(payload {al4_payload_size} bytes < 150000), incompatible with {expected_version!r}; "
                f"rebuild the full CIA with a v1.1.0 --recipe"
            )
        al6_path = romfs_dir / "boundless_al6.bin"
        if not al6_path.is_file():
            raise ValueError(f"staged Boundless RomFS is missing {al6_path.name} in {romfs_dir}")

    return expected_version


def compute_rsf_savedata_size(save_size_bytes: int | None) -> str:
    """Compute 3DS Title SaveDataSize (DISA/DPFS/IVFC container) for Checkpoint support.

    3DS ARCHIVE_SAVEDATA stores files inside a DISA/DPFS/IVFC FAT container whose
    overhead exceeds 2x the raw save size when duplicateData=true. Allocate 4x
    rounded up to whole MiB (minimum 2MB):
      - Vanilla Black 2 / White 2 (512 KiB) -> 2MB
      - Boundless Black 2 (1 MiB)           -> 4MB
    """
    size = max(int(save_size_bytes or 0), 512 * 1024)
    mib = max(2, (size * 4 + (1024 * 1024 - 1)) // (1024 * 1024))
    return f"{mib}MB"


def read_rsf_field(text: str, key: str) -> str | None:
    prefix = f"{key}"
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if ":" not in line:
            continue
        name, value = line.split(":", 1)
        if name.strip() == prefix:
            return value.strip().strip('"')
    return None


def _replace_rsf_field(text: str, key: str, new_value: str, *, quoted: bool) -> str:
    formatted = f'"{new_value}"' if quoted else new_value
    pattern = re.compile(rf"^(\s*{re.escape(key)}\s*:\s*)(.+?)(\s*(?:#.*)?)$", re.M)
    updated, count = pattern.subn(lambda m: f"{m.group(1)}{formatted}{m.group(3)}", text, count=1)
    if count != 1:
        die(f"could not update RSF field {key!r} cleanly (matched {count} lines)")
    return updated


def validate_recipe(
    game: str = "black2",
    recipe: dict | None = None,
    registry: list[dict] | None = None,
) -> dict[str, str]:
    if not RSF_PATH.is_file():
        die(f"missing CIA RSF: {RSF_PATH}")
    text = RSF_PATH.read_text(encoding="utf-8")
    unique_id = read_rsf_field(text, "UniqueId")
    title = read_rsf_field(text, "Title")
    product = read_rsf_field(text, "ProductCode")
    missing = [
        name
        for name, value in (
            ("UniqueId", unique_id),
            ("Title", title),
            ("ProductCode", product),
        )
        if not value
    ]
    if missing:
        die(f"{RSF_PATH}: missing fields: {', '.join(missing)}")
    if unique_id != EXPECTED_UNIQUE_ID:
        die(f"{RSF_PATH}: UniqueId {unique_id!r} != {EXPECTED_UNIQUE_ID!r}")
    if title != EXPECTED_TITLE:
        die(f"{RSF_PATH}: Title {title!r} != {EXPECTED_TITLE!r}")
    if product != EXPECTED_PRODUCT_CODE:
        die(f"{RSF_PATH}: ProductCode {product!r} != {EXPECTED_PRODUCT_CODE!r}")
    required_tools = [
        ROOT / "tools" / "port" / "build_cia_tools.sh",
        ROOT / "tools" / "port" / "home_menu_art.py",
        ROOT / "tools" / "port" / "build_cia.py",
        ROOT / "tools" / "port" / "banner3d" / "make_banner.py",
        ROOT / "tools" / "port" / "banner3d" / "scene.py",
        ROOT / "tools" / "port" / "banner3d" / "title_audio.py",
        ROOT / "tools" / "port" / "banner3d" / "title_logo.py",
        ROOT / "tools" / "port" / "banner3d" / "to_cgfx.py",
        ROOT / "tools" / "port" / "banner3d" / "bnr.py",
        ROOT / "tools" / "port" / "banner3d" / "art" / "backdrop_black.png",
        ROOT / "tools" / "port" / "banner3d" / "art" / "backdrop_white.png",
        ROOT / "tools" / "port" / "banner3d" / "art" / "vortex.png",
        ROOT / "tools" / "port" / "banner3d" / "art" / "title.png",
    ]
    for path in required_tools:
        if not path.is_file():
            die(f"missing CIA tool/asset: {path}")

    if recipe is not None:
        identity = recipe
        allow_stock = None
    else:
        identity = get_stock_identity(game)
        allow_stock = game

    try:
        validate_identity_uniqueness(
            variant_id=identity["variant_id"],
            unique_id=parse_unique_id(identity["unique_id"]),
            product_code=identity["product_code"],
            save_dir=identity["save_dir"],
            allow_stock_game=allow_stock,
            registry=registry,
        )
        if recipe is not None:
            verify_compat_recipe_version(recipe)
    except (RecipeValidationError, ValueError) as exc:
        die(f"identity/compat validation failed: {exc}")

    banner_title_art = resolve_banner_title_art(None, identity if recipe is not None else None)
    result = {
        "GameId": identity["game_id"],
        "VariantId": identity["variant_id"],
        "UniqueId": identity["unique_id"],
        "TitleId": identity["title_id"],
        "Title": identity["rsf_title"],
        "ProductCode": identity["product_code"],
        "SaveDir": identity["save_dir"],
        "SaveDataSize": compute_rsf_savedata_size(identity.get("save_size_bytes")),
    }
    if banner_title_art is not None:
        result["BannerTitle"] = str(banner_title_art)
    return result


def resolve_banner_title_art(cli_override: Path | None, identity: dict | None) -> Path | None:
    """Resolve optional custom 3D banner title art override.

    Precedence:
      1. Explicit CLI ``--title-art`` override
      2. Explicit recipe ``presentation.banner_title``
      3. ``None`` (extract the official in-game title logo from ROM ``a/0/2/6``)
    """
    if cli_override is not None:
        resolved = cli_override.resolve()
        if not resolved.is_file():
            die(f"custom banner title art not found: {resolved}")
        return resolved
    if identity is not None:
        recipe_title = identity.get("banner_title")
        if recipe_title:
            resolved = Path(recipe_title).resolve()
            if not resolved.is_file():
                die(f"recipe presentation.banner_title not found: {resolved}")
            return resolved
    return None


def boundless_scene(variant_id: str) -> Path | None:
    """The Pokémon Y HOME Menu scene for Boundless's banner backdrop, only when asked for.

    Boundless keeps the ice backdrop (the user's choice, 2026-12-18): the Y scene's backdrop is used only with
    BOUNDLESS_BANNER_Y_BACKDROP=1. Kyurem's Legacy Y motion doesn't depend on it (tools/port/banner3d/legacy_motion.py).
    """
    if os.environ.get("BOUNDLESS_BANNER_Y_BACKDROP") != "1":
        return None
    path = ROOT / "build/banner3d/pokemon-y.cgfx"
    if not path.is_file():
        # (ROM-derived, never committed: a worktree uses the main checkout's, tools/port/banner3d/private_inputs.py)
        common = main_repo_root(ROOT)
        if common is not None and (common / "build/banner3d/pokemon-y.cgfx").is_file():
            path = common / "build/banner3d/pokemon-y.cgfx"
    return path if variant_id.startswith("boundless-b2") and path.is_file() else None


def banner_generator_fingerprint() -> str:
    """Return deterministic SHA-256 over tools/port/banner3d generator code and art."""
    banner3d_dir = str(ROOT / "tools" / "port" / "banner3d")
    if banner3d_dir not in sys.path:
        sys.path.insert(0, banner3d_dir)
    import make_banner as _make_banner

    return _make_banner.banner_generator_fingerprint()


REPACKAGE_ALIASES: dict[str, Path] = {
    "black2": Path("build/cia"),
    "white2": Path("build/cia-white2"),
    "boundless": Path("build/cia-variants/boundless-b2"),
    "boundless-b2": Path("build/cia-variants/boundless-b2"),
    "boundless-3d": Path("build/cia-variants/boundless-b2-3d"),
    "boundless-b2-3d": Path("build/cia-variants/boundless-b2-3d"),
}


def banner_staleness_reason(
    report: dict | None,
    bnr_path: Path,
    *,
    force: bool = False,
    explicit_overrides: bool = False,
    requested_mode: str = "3d",
) -> str | None:
    """Return a human-readable reason if a staged `.bnr` is stale and should be rebuilt."""
    if force:
        return "forced via --force-banner"
    if explicit_overrides:
        return "explicit banner override flags supplied"
    if not bnr_path.is_file():
        return f"missing banner file ({bnr_path.name})"
    if not isinstance(report, dict):
        return "missing report.json provenance"
    banner = report.get("banner")
    if not isinstance(banner, dict):
        return "missing banner metadata in report.json"
    mode = banner.get("banner_mode")
    if requested_mode and mode != requested_mode:
        return f"banner mode is {mode!r} (expected {requested_mode!r})"
    if mode != "3d":
        return None
    actual_sha = sha256_file(bnr_path)
    if report.get("banner_sha256") != actual_sha or banner.get("bnr_sha256") != actual_sha:
        return "banner file SHA-256 does not match report.json"
    if not banner.get("title_source") or not banner.get("chime_source"):
        return "legacy 3D banner missing ROM title logo / title chime metadata"
    expected_fp = banner_generator_fingerprint()
    if banner.get("generator_sha256") != expected_fp:
        return "tools/port/banner3d generator or art changed since banner was built"
    return None


def find_tool(name: str) -> Path | None:
    candidates = [
        CIA_TOOLS / "bin" / name,
        CIA_TOOLS / "bin" / f"{name}.exe",
    ]
    common = main_repo_root(ROOT)
    if common is not None:
        candidates.extend(
            [
                common / "build" / "cia-tools" / "bin" / name,
                common / "build" / "cia-tools" / "bin" / f"{name}.exe",
            ]
        )
    which = shutil.which(name)
    if which:
        candidates.append(Path(which))
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate
    return None


def find_smdhtool() -> Path | None:
    env = os.environ.get("DEVKITPRO", "/opt/devkitpro")
    candidate = Path(env) / "tools" / "bin" / "smdhtool"
    if candidate.is_file() and os.access(candidate, os.X_OK):
        return candidate
    which = shutil.which("smdhtool")
    return Path(which) if which else None


def build_cia_tools(skip: bool) -> None:
    if skip:
        return
    makerom = find_tool("makerom")
    bannertool = find_tool("bannertool")
    script = ROOT / "tools" / "port" / "build_cia_tools.sh"
    if makerom and bannertool:
        wanted = subprocess.check_output(["bash", str(script), "--versions"], text=True)
        stamp = makerom.parents[1] / "versions"
        # A makerom without this stamp takes a minute longer per CIA.
        if stamp.is_file() and stamp.read_text() == wanted:
            print(f"makerom/bannertool already available ({makerom.parent})")
            return
    print(f"Building makerom/bannertool into {CIA_TOOLS}")
    subprocess.run(["bash", str(script), str(CIA_TOOLS)], check=True)


def resolve_build_variant(
    *,
    content_version: str | None = None,
    compat_id: str | None = None,
    variant_id: str | None = None,
    game: str | None = None,
) -> str:
    """Return canonical telemetry build.variant:
    'black-2', 'white-2', 'bb2_vol1', 'bb2_vol1', or 'unwritten'.
    """
    tokens = " ".join(s.lower() for s in (content_version, compat_id, variant_id) if s)
    if "unwritten" in tokens:
        return "unwritten"
    if "vol1" in tokens:
        return "bb2_vol1"
    if "vol2" in tokens:
        return "bb2_vol1"
    if compat_id is None and "boundless" not in tokens and "bb2" not in tokens:
        game_tokens = " ".join(s.lower() for s in (game, variant_id) if s)
        return "white-2" if "white" in game_tokens else "black-2"
    return "bb2_vol1"


def stage_romfs(
    pack: Path | None,
    manifest: Path | None,
    game: str = "black2",
    expected_rom_sha1: str | None = None,
    save_dir: str | None = None,
    compat_id: str | None = None,
    compat_version: str | None = None,
    build_variant: str | None = None,
) -> Path | None:
    if pack is None:
        die("a standalone CIA requires a pack and manifest")
    if not pack.is_file():
        die(f"pack not found: {pack}")
    manifest = manifest or default_manifest(pack)
    inspect_pack(pack, manifest, game=game, expected_rom_sha1=expected_rom_sha1)
    if ROMFS.exists():
        shutil.rmtree(ROMFS)
    ROMFS.mkdir(parents=True)
    pak_dest = ROMFS / 'black2-nitrofs-1.pak' if game == "black2" else ROMFS / f"{game}-nitrofs-1.pak"
    stage_file(pack, pak_dest)
    stage_file(manifest, ROMFS / "manifest.json")
    if save_dir:
        (ROMFS / "save_dir.txt").write_text(save_dir.rstrip("/") + "\n", encoding="utf-8")
    if compat_id and compat_version:
        (ROMFS / "compat_version.txt").write_text(f"{compat_id} {compat_version}\n", encoding="utf-8")
    if build_variant:
        (ROMFS / "build_variant.txt").write_text(build_variant.strip() + "\n", encoding="utf-8")
    pinned_sha1 = (expected_rom_sha1 or ROM_SHA1[game]).lower()
    (ROMFS / "rom_sha1.txt").write_text(pinned_sha1 + "\n", encoding="utf-8")
    (ROMFS / "README.txt").write_text(
        f"RomFS pack staged for standalone CIA packaging ({game}).\n"
        "Runtime opens romfs:/<pack> first, then falls back to the SD DATA_DIR pack.\n"
        "ROM-derived; do not share or commit.\n",
        encoding="utf-8",
    )
    print(f"Staged RomFS at {ROMFS} ({pack.name} -> {pak_dest.name})")
    return ROMFS


def pack_rom_bytes(
    rom_bytes: bytes,
    out_dir: Path,
    *,
    build_id: str,
    pak_filename: str,
    rom_sha1: str,
) -> tuple[Path, Path]:
    """Build a locality-ordered BW2PAK v2 .pak and manifest.json directly from patched ROM bytes."""
    entries = parse_nitrofs(rom_bytes)
    view = memoryview(rom_bytes)
    files = [
        (entry["id"], view[entry["offset"]:entry["offset"] + entry["size"]])
        for entry in entries
    ]
    path_by_id = {entry["id"]: entry["path"] for entry in entries}
    out_dir.mkdir(parents=True, exist_ok=True)
    pack_path = out_dir / pak_filename
    manifest_path = out_dir / "manifest.json"
    with pack_path.open("wb") as handle:
        write_pak_v2(handle, files, build_id=build_id, rom_sha1=rom_sha1, path_by_id=path_by_id)
    manifest_path.write_text(manifest_text(rom_sha1, entries), encoding="utf-8")
    return pack_path, manifest_path


def write_working_rsf(romfs: Path | None, identity: dict | None = None) -> Path:
    ident = identity or get_stock_identity("black2")
    save_data_size = compute_rsf_savedata_size(ident.get("save_size_bytes"))
    text = RSF_PATH.read_text(encoding="utf-8")
    if ident["rsf_title"] != EXPECTED_TITLE:
        text = _replace_rsf_field(text, "Title", ident["rsf_title"], quoted=True)
    if ident["product_code"] != EXPECTED_PRODUCT_CODE:
        text = _replace_rsf_field(text, "ProductCode", ident["product_code"], quoted=True)
    if ident["unique_id"] != EXPECTED_UNIQUE_ID:
        text = _replace_rsf_field(text, "UniqueId", ident["unique_id"], quoted=False)
    text = _replace_rsf_field(text, "UseExtSaveData", "true", quoted=False)
    text = _replace_rsf_field(text, "SaveDataSize", save_data_size, quoted=False)

    # Confirm the generated RSF carries the exact target variant identity, SaveDataSize, and ExtSaveData.
    if (
        read_rsf_field(text, "Title") != ident["rsf_title"]
        or read_rsf_field(text, "ProductCode") != ident["product_code"]
        or read_rsf_field(text, "UniqueId") != ident["unique_id"]
        or read_rsf_field(text, "UseExtSaveData") != "true"
        or read_rsf_field(text, "SaveDataSize") != save_data_size
    ):
        die("working RSF identity verification failed")

    if romfs is not None:
        block = (
            "\n# Generated for this build: embed the staged pack tree.\n"
            "RomFs:\n"
            '  RootPath                 : "romfs"\n'
        )
        if "\nRomFs:" not in text:
            text = text.rstrip() + "\n" + block
    OUT.mkdir(parents=True, exist_ok=True)
    stem = Path(ident.get("cia_filename") or ("pokebw2.cia" if ident["variant_id"] == "black2" else f"{ident['variant_id']}.cia")).stem
    dest = OUT / f"{stem}.rsf"
    dest.write_text(text, encoding="utf-8")
    return dest


def make_home_art(rom: Path | None, identity: dict | None = None) -> Path:
    ident = identity or get_stock_identity("black2")
    HOME_ART.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable,
        str(ROOT / "tools" / "port" / "home_menu_art.py"),
        "--game",
        ident["game_id"],
    ]
    if ident.get("backdrop_top"):
        cmd += ["--backdrop-top", ident["backdrop_top"]]
    if ident.get("backdrop_bottom"):
        cmd += ["--backdrop-bottom", ident["backdrop_bottom"]]
    if rom is None:
        cmd += ["--blank", str(HOME_ART)]
    else:
        if not rom.is_file():
            die(f"ROM not found: {rom}")
        cmd += [str(rom), str(HOME_ART)]
    subprocess.run(cmd, check=True, cwd=OUT)
    return HOME_ART


def make_banner(
    rom: Path | None,
    banner_mode: str,
    chime: Path | None,
    *,
    identity: dict | None = None,
    kyurem_override: str | None = None,
    title_art: Path | None = None,
    no_chime: bool = False,
    pack: Path | None = None,
    manifest: Path | None = None,
) -> tuple[Path, dict]:
    ident = identity or get_stock_identity("black2")
    stem = Path(ident.get("cia_filename") or ("pokebw2.cia" if ident["variant_id"] == "black2" else f"{ident['variant_id']}.cia")).stem
    out_bnr = OUT / f"{stem}.bnr"
    out_bnr.parent.mkdir(parents=True, exist_ok=True)

    if banner_mode == "3d":
        kyurem = kyurem_override or ident.get("kyurem") or ("white" if ident["game_id"] == "white2" else "black")
        banner3d = HOME_ART / "banner3d.bnr"
        meta_json = HOME_ART / "banner3d-meta.json"
        cmd = [
            sys.executable,
            str(ROOT / "tools" / "port" / "banner3d" / "make_banner.py"),
            "--kyurem",
            kyurem,
            "-o",
            str(banner3d),
            "--meta-out",
            str(meta_json),
        ]
        scene = boundless_scene(ident["variant_id"])
        if title_art is not None:
            cmd += ["--title-art", str(title_art)]
        elif ident["variant_id"].startswith("boundless-"):
            cmd += ["--emblem", "boundless"]
            if scene is not None:
                cmd += ["--y-scene", str(scene)]
        elif ident["variant_id"] in ("black2", "white2"):
            cmd += ["--emblem", ident["variant_id"]]
        if rom is not None:
            cmd += ["--rom", str(rom)]
        elif pack is not None:
            cmd += ["--pack", str(pack)]
            if manifest is not None:
                cmd += ["--manifest", str(manifest)]
        else:
            die("3D banner requires --rom or --pack")
        if no_chime:
            cmd += ["--no-chime"]
        elif chime is not None and chime.is_file():
            cmd += ["--chime", str(chime)]
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.stdout:
            print(result.stdout.rstrip())
        if result.returncode != 0 or not banner3d.is_file() or not meta_json.is_file():
            detail = (result.stderr or result.stdout or "").strip()
            die(f"3D banner generation failed (exit {result.returncode}): {detail}")
        shutil.copy2(banner3d, out_bnr)
        provenance = json.loads(meta_json.read_text(encoding="utf-8"))
        title_note = (
            f", title={title_art.name}"
            if title_art is not None
            else f", title={provenance.get('title_source', 'rom-archive')}"
        )
        chime_note = f", chime={provenance.get('chime_source', 'silent')}"
        print(
            f"Using 3D Kyurem banner {out_bnr} "
            f"({provenance['kyurem']} Kyurem{title_note}{chime_note}, CGFX {provenance['cgfx_bytes']} bytes)"
        )
        return out_bnr, provenance

    bannertool = find_tool("bannertool")
    if bannertool is None:
        die("bannertool not found (run without --skip-tools, or install it)")
    icon = HOME_ART / "banner.png"
    wav = chime if chime is not None and chime.is_file() else HOME_ART / "banner.wav"
    if not icon.is_file() or not wav.is_file():
        die("flat banner inputs missing; run home_menu_art first")
    subprocess.run(
        [str(bannertool), "makebanner", "-i", str(icon), "-a", str(wav), "-o", str(out_bnr)],
        check=True,
    )
    provenance = {
        "banner_mode": "flat",
        "banner_png_sha256": sha256_file(icon),
        "chime_sha256": sha256_file(wav),
        "bnr_bytes": out_bnr.stat().st_size,
        "bnr_sha256": sha256_file(out_bnr),
    }
    print(f"Using flat banner {out_bnr}")
    return out_bnr, provenance


SMDH_SIZE = 0x36C0
SMDH_FLAGS_OFFSET = 0x2028
SMDH_FLAG_NEW3DS_EXCLUSIVE = 0x1000


def ensure_smdh_new3ds_flag(smdh_path: Path, dest: Path | None = None) -> tuple[Path, bool]:
    """Ensure the SMDH New 3DS exclusive flag (0x1000 at 0x2028) is set."""
    raw = smdh_path.read_bytes()
    if len(raw) < SMDH_SIZE or raw[:4] != b"SMDH":
        return smdh_path, False
    flags = struct.unpack_from("<I", raw, SMDH_FLAGS_OFFSET)[0]
    if flags & SMDH_FLAG_NEW3DS_EXCLUSIVE:
        return smdh_path, False
    updated = bytearray(raw)
    struct.pack_into("<I", updated, SMDH_FLAGS_OFFSET, flags | SMDH_FLAG_NEW3DS_EXCLUSIVE)
    target = dest if dest is not None else smdh_path
    target.parent.mkdir(parents=True, exist_ok=True)
    _unlink_if_symlink(target)
    target.write_bytes(bytes(updated))
    return target, True


def make_smdh(icon: Path, identity: dict | None = None) -> Path:
    ident = identity or get_stock_identity("black2")
    smdhtool = find_smdhtool()
    if smdhtool is None:
        die("smdhtool not found (install devkitPro 3ds-dev or set DEVKITPRO)")
    stem = Path(ident.get("cia_filename") or ("pokebw2.cia" if ident["variant_id"] == "black2" else f"{ident['variant_id']}.cia")).stem
    out = OUT / f"{stem}.smdh"
    subprocess.run(
        [
            str(smdhtool),
            "--create",
            ident["title_short"],
            ident["title_long"],
            ident["publisher"],
            str(icon),
            str(out),
        ],
        check=True,
    )
    ensure_smdh_new3ds_flag(out)
    return out


def make_cia(elf: Path, rsf: Path, smdh: Path, banner: Path, romfs: Path | None) -> Path:
    makerom = find_tool("makerom")
    if makerom is None:
        die("makerom not found (run without --skip-tools, or install it)")
    if not elf.is_file():
        die(f"ELF not found: {elf}")
    cmd = [
        str(makerom),
        "-f",
        "cia",
        "-o",
        str(PROGRAM_CIA),
        "-target",
        "t",
        "-exefslogo",
        "-rsf",
        str(rsf),
        "-elf",
        str(elf),
        "-icon",
        str(smdh),
        "-banner",
        str(banner),
    ]
    # RomFS is declared in the generated RSF RootPath when staged.
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True, cwd=OUT)
    print(
        f"Built {PROGRAM_CIA} "
        f"(contains game code"
        f"{' + RomFS pack' if romfs is not None else ''}: for your own use, never share it)"
    )
    return PROGRAM_CIA


def default_elf(game: str = "black2", compat: str | None = None) -> Path | None:
    out_dir = f"{game}-{compat}" if compat else game
    candidate = ROOT / "build" / "project" / out_dir / "resident" / f"{game}-resident.elf"
    return candidate if candidate.is_file() else None


def default_pack(game: str = "black2") -> Path | None:
    candidate = ROOT / "build" / "data" / game / f"{game}-nitrofs-1.pak"
    return candidate if candidate.is_file() else None


def default_manifest(pack: Path) -> Path:
    direct = pack.parent / "manifest.json"
    if direct.is_file():
        return direct
    extracted = pack.parent / "extracted" / "manifest.json"
    if extracted.is_file():
        return extracted
    return direct


def publish_directory(staged, destination, *, max_backups: int = 1):
    """Publish only a finished package; retain at most `max_backups` preceding outputs."""
    if destination.is_symlink():
        raise ValueError("CIA output directory must not be a symlink")
    backup = None
    parent = ROOT / "build/cia-backups"
    if destination.exists():
        parent.mkdir(parents=True, exist_ok=True)
        backup = Path(tempfile.mkdtemp(prefix="cia.", dir=parent))
        backup.rmdir()
        destination.rename(backup)
    try:
        staged.rename(destination)
    except BaseException:
        if backup is not None:
            backup.rename(destination)
        raise
    if backup is not None and max_backups >= 0:
        if max_backups == 0:
            shutil.rmtree(backup, ignore_errors=True)
            backup = None
        else:
            prune_lru(parent, max_entries=max_backups, pattern="cia.*")
    return backup


def verify_embedded_file(container, asset):
    """Verify the complete unchanged asset occurs in the unencrypted CIA."""
    size = asset.stat().st_size
    if size == 0:
        raise ValueError("cannot verify an empty embedded asset")
    with asset.open("rb") as stream:
        prefix = stream.read(80)
    expected = sha256_file(asset)
    overlap, offset = b"", 0
    with container.open("rb") as stream:
        while True:
            chunk = stream.read(1024 * 1024)
            if not chunk:
                break
            window = overlap + chunk
            at = window.find(prefix)
            while at >= 0:
                candidate = offset - len(overlap) + at
                digest, remaining = hashlib.sha256(), size
                with container.open("rb") as check:
                    check.seek(candidate)
                    while remaining:
                        part = check.read(min(1024 * 1024, remaining))
                        if not part:
                            break
                        digest.update(part)
                        remaining -= len(part)
                if remaining == 0 and digest.hexdigest() == expected:
                    return candidate
                at = window.find(prefix, at + 1)
            overlap = window[-(len(prefix) - 1):] if len(prefix) > 1 else b""
            offset += len(chunk)
    raise ValueError(f"CIA does not contain the unchanged asset: {asset.name}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--game",
        choices=("black2", "white2"),
        default="black2",
        help="Stock game variant to package (default: black2; overridden by --recipe)",
    )
    parser.add_argument(
        "--recipe",
        type=Path,
        help="ROM-hack recipe JSON (ARCHITECTURE §6.10.1 ordered XDelta/BPS pipeline)",
    )
    parser.add_argument(
        "--enable-optional",
        action="append",
        default=[],
        help="Enable an optional patch stage ID in --recipe (repeatable)",
    )
    parser.add_argument(
        "--registry",
        type=Path,
        help="Optional local Title ID allocation registry JSON for collision checks",
    )
    parser.add_argument(
        "--analyze-only",
        action="store_true",
        help="With --recipe and --rom: validate, patch in isolation, run compatibility analysis, and exit",
    )
    parser.add_argument(
        "--compat-report",
        type=Path,
        help="Write the ROM-hack compatibility report JSON here",
    )
    parser.add_argument(
        "--compat",
        default=None,
        help="Shorthand to repackage a staged compat variant (e.g. boundless-b2) with current ELF and fresh 3D banner",
    )
    parser.add_argument(
        "--repackage",
        nargs="?",
        const="auto",
        default=None,
        metavar="TARGET",
        help="Fast repackage a staged CIA (boundless, black2, white2, or path) with current ELF and auto-refreshed 3D banner",
    )
    parser.add_argument(
        "--force-banner",
        action="store_true",
        help="With --repackage: force regenerating the 3D banner even if its fingerprint matches",
    )
    parser.add_argument("--rom", type=Path, help="Player's clean .nds (icon/banner/base source)")
    parser.add_argument(
        "--patched-rom",
        type=Path,
        default=None,
        help="Pre-built patched .nds matching --recipe expected_final_sha256 (skips xdelta re-decode)",
    )
    parser.add_argument("--pack", type=Path, help="Builder .pak to embed in RomFS")
    parser.add_argument("--manifest", type=Path, help="Optional manifest.json beside the pack")
    parser.add_argument("--elf", type=Path, help="Game ELF to wrap (default: verified resident ELF)")
    parser.add_argument("--output-dir", type=Path, help="Override published CIA output directory")
    parser.add_argument(
        "--banner",
        choices=("3d", "flat"),
        default=None,
        help="Override banner mode (default: 3d animated Kyurem + ROM logo + title chime)",
    )
    parser.add_argument(
        "--kyurem",
        choices=("black", "white"),
        help="Override Kyurem form for 3D banner (default: black for Black 2, white for White 2)",
    )
    parser.add_argument(
        "--title-art",
        type=Path,
        help="Override RGBA PNG for the 3D banner title card (default: official in-game logo from ROM a/0/2/6)",
    )
    parser.add_argument(
        "--chime",
        type=Path,
        default=None,
        help="Override banner WAV audio (default: 2.95s title screen music from ROM swan_sound_data.sdat)",
    )
    parser.add_argument(
        "--no-chime",
        action="store_true",
        help="Disable ROM title screen music chime on the 3D HOME Menu banner (emit silent audio)",
    )
    parser.add_argument("--skip-tools", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument(
        "--no-hd-intro",
        action="store_true",
        help="Opt out of 60 fps 400x240 remastered intro FMVs in RomFS",
    )
    parser.add_argument(
        "--no-texcache",
        action="store_true",
        help="Opt out of pre-xBRZ / pre-swizzled 3D texture cache (romfs:/texcache.bin)",
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Only check RSF/recipe/identity structure (host CI safe)",
    )
    parser.add_argument("--allow-missing", action="store_true", help=argparse.SUPPRESS)
    return parser.parse_args()


def _load_registry(path: Path | None) -> list[dict] | None:
    if path is None or not path.is_file():
        return None
    loaded = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(loaded, dict):
        return loaded.get("entries", [])
    if isinstance(loaded, list):
        return loaded
    die(f"invalid registry JSON format: {path}")


def resolve_repackage_target(
    repackage_arg: str | Path | None,
    *,
    game: str = "black2",
    compat: str | None = None,
) -> Path:
    """Expand a shorthand target name ('boundless', 'black2', 'white2', 'auto') or path."""
    if repackage_arg is None or str(repackage_arg) == "auto":
        key = compat or game
        if key in REPACKAGE_ALIASES:
            return REPACKAGE_ALIASES[key]
        if compat:
            return Path("build") / "cia-variants" / compat
        return Path("build") / get_stock_identity(game)["output_subdir"]
    raw = str(repackage_arg)
    if raw in REPACKAGE_ALIASES:
        return REPACKAGE_ALIASES[raw]
    return Path(repackage_arg)


def _resolve_repackage_dirs(
    repackage_arg: str | Path,
    output_dir_arg: Path | None,
    *,
    game: str = "black2",
    compat: str | None = None,
) -> tuple[Path, Path]:
    """Resolve (staged_dir, out_dir) for --repackage, supporting aliases and worktree fallback."""
    target = resolve_repackage_target(repackage_arg, game=game, compat=compat)
    if (
        target.is_dir()
        and (target / "report.json").is_file()
        and (target / "romfs").is_dir()
    ):
        staged = target.resolve()
        out_dir = output_dir_arg.resolve() if output_dir_arg is not None else staged
        return staged, out_dir

    if not target.is_absolute():
        common = main_repo_root(ROOT)
        if common is not None:
            fallback = (common / target).resolve()
            if (
                fallback.is_dir()
                and (fallback / "report.json").is_file()
                and (fallback / "romfs").is_dir()
            ):
                out_dir = (
                    output_dir_arg.resolve()
                    if output_dir_arg is not None
                    else (ROOT / target).resolve()
                )
                return fallback, out_dir

    die(f"repackage source directory missing staged report.json + romfs/: {target}")
    raise AssertionError("unreachable")


def _unlink_if_symlink(path: Path) -> None:
    if path.is_symlink():
        path.unlink()


def ensure_fresh_banner(
    staged_dir: Path,
    out_dir: Path,
    *,
    stem: str,
    game: str,
    variant_id: str,
    report: dict | None,
    banner_mode: str | None = None,
    kyurem_override: str | None = None,
    title_art: Path | None = None,
    chime: Path | None = None,
    no_chime: bool = False,
    force: bool = False,
) -> tuple[Path, dict | None]:
    """Ensure `out_dir/<stem>.bnr` exists and matches the current 3D banner generator.

    Shared by `repackage_cia` and debug `.cxi` packaging so every build path gets
    the updated ROM title logo, crystalline backdrop, and title music chime.
    """
    global OUT, HOME_ART, ROMFS, PROGRAM_CIA
    out_dir.mkdir(parents=True, exist_ok=True)
    bnr_name = f"{stem}.bnr"
    staged_bnr = staged_dir / bnr_name
    out_bnr = out_dir / bnr_name

    effective_report = report
    if out_dir != staged_dir and (out_dir / "report.json").is_file() and not (out_dir / "report.json").is_symlink():
        try:
            effective_report = json.loads((out_dir / "report.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            effective_report = report
    elif out_dir != staged_dir and (out_dir / f"{stem}.bnr.json").is_file():
        try:
            cached_meta = json.loads((out_dir / f"{stem}.bnr.json").read_text(encoding="utf-8"))
            effective_report = {
                "banner_sha256": cached_meta.get("bnr_sha256"),
                "banner": cached_meta,
            }
        except (OSError, ValueError):
            pass

    check_bnr = out_bnr if out_bnr.is_file() else staged_bnr
    explicit_overrides = bool(kyurem_override or title_art or no_chime or chime is not None)
    requested_mode = banner_mode or "3d"
    stale_reason = banner_staleness_reason(
        effective_report,
        check_bnr,
        force=force,
        explicit_overrides=explicit_overrides,
        requested_mode=requested_mode,
    )

    banner_provenance = effective_report.get("banner") if isinstance(effective_report, dict) else None
    if not stale_reason and requested_mode == "3d":
        scene = boundless_scene(variant_id)
        if banner_provenance.get("y_scene_sha256") != (sha256_file(scene) if scene else None):
            stale_reason = "local Pokémon Y scene changed"
    if stale_reason:
        if requested_mode != "3d":
            die(f"--repackage banner refresh only supports 3d banners (got {requested_mode!r}); run full build_cia.py")

        staged_romfs = staged_dir / "romfs"
        pak_name = f"{game}-nitrofs-1.pak"
        staged_pak = staged_romfs / pak_name
        staged_manifest = staged_romfs / "manifest.json"
        if not staged_pak.is_file() or not staged_manifest.is_file():
            die(f"cannot rebuild 3D banner: missing {pak_name} or manifest.json in {staged_romfs}")

        kyurem = kyurem_override or (
            banner_provenance.get("kyurem") if isinstance(banner_provenance, dict) else None
        ) or ("white" if game == "white2" else "black")
        resolved_title_art = resolve_banner_title_art(title_art, None)
        print(f"Rebuilding 3D banner ({stale_reason}) from {staged_pak.name}...")

        original_paths = OUT, HOME_ART, ROMFS, PROGRAM_CIA
        try:
            with tempfile.TemporaryDirectory(prefix="bnr-rebuild-", dir=out_dir) as tmpdir:
                OUT = Path(tmpdir)
                HOME_ART = OUT / "home-menu-art"
                HOME_ART.mkdir(parents=True, exist_ok=True)
                rebuilt_bnr, banner_provenance = make_banner(
                    None,
                    "3d",
                    chime,
                    identity={"game_id": game, "variant_id": variant_id, "kyurem": kyurem, "cia_filename": f"{stem}.cia"},
                    kyurem_override=kyurem,
                    title_art=resolved_title_art,
                    no_chime=no_chime,
                    pack=staged_pak,
                    manifest=staged_manifest,
                )
                _unlink_if_symlink(out_bnr)
                tmp_dest = out_dir / f".{bnr_name}.tmp"
                shutil.copy2(rebuilt_bnr, tmp_dest)
                tmp_dest.replace(out_bnr)
                home_art_dir = out_dir / "home-menu-art"
                if home_art_dir.is_dir() and not home_art_dir.is_symlink():
                    shutil.copy2(out_bnr, home_art_dir / "banner3d.bnr")
                    (home_art_dir / "banner3d-meta.json").write_text(
                        json.dumps(banner_provenance, indent=2) + "\n", encoding="utf-8"
                    )
                if out_dir != staged_dir:
                    sidecar = out_dir / f"{stem}.bnr.json"
                    _unlink_if_symlink(sidecar)
                    sidecar.write_text(
                        json.dumps(banner_provenance, indent=2) + "\n", encoding="utf-8"
                    )
        finally:
            OUT, HOME_ART, ROMFS, PROGRAM_CIA = original_paths
        return out_bnr, banner_provenance

    if not check_bnr.is_file():
        die(f"staged banner not found: {check_bnr}")
    if out_bnr != check_bnr:
        _unlink_if_symlink(out_bnr)
        shutil.copy2(check_bnr, out_bnr)
    print(f"3D banner up-to-date ({out_bnr.name}, sha256={sha256_file(out_bnr)[:12]})")
    return out_bnr, banner_provenance


def repackage_cia(args: argparse.Namespace) -> Path:
    """Fast-repackage an already-staged CIA with a new ELF and auto-refreshed 3D banner."""
    staged_dir, out_dir = _resolve_repackage_dirs(
        args.repackage,
        args.output_dir,
        game=args.game,
        compat=getattr(args, "compat", None),
    )
    report_path = staged_dir / "report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))

    game = report.get("game_id") or args.game
    variant_id = report.get("variant_id") or game
    cia_filename = report.get("cia_filename") or ("pokebw2.cia" if variant_id == "black2" else f"{variant_id}.cia")
    stem = Path(cia_filename).stem

    compat_id: str | None = report.get("compat_id")
    if compat_id is None:
        compat_pkg = (
            report.get("recipe", {})
            .get("compatibility", {})
            .get("compatibility_package", {})
        )
        if isinstance(compat_pkg, dict) and compat_pkg.get("mode") == "compat-package":
            compat_id = compat_pkg.get("id")
        elif (staged_dir / "romfs" / "boundless_al4.bin").is_file() or variant_id.startswith("boundless-b2"):
            compat_id = "boundless-b2"

    try:
        compat_version = verify_staged_compat_romfs(staged_dir, compat_id)
    except ValueError as exc:
        die(f"refusing CIA repackage: {exc}")

    rsf_path = staged_dir / f"{stem}.rsf"
    if not rsf_path.is_file():
        rsf_matches = sorted(staged_dir.glob("*.rsf"))
        if len(rsf_matches) == 1:
            rsf_path = rsf_matches[0]
        else:
            die(f"staged RSF not found in {staged_dir} (expected {stem}.rsf)")

    save_size_bytes = report.get("save_size_bytes")
    if not isinstance(save_size_bytes, int) or save_size_bytes <= 0:
        save_size_bytes = 1048576 if compat_id == "boundless-b2" else 524288
    expected_save_data_size = compute_rsf_savedata_size(save_size_bytes)
    rsf_text = rsf_path.read_text(encoding="utf-8")
    updated_rsf_text = rsf_text
    rsf_changes: list[str] = []
    current_save_data_size = read_rsf_field(updated_rsf_text, "SaveDataSize")
    if current_save_data_size is not None and current_save_data_size != expected_save_data_size:
        updated_rsf_text = _replace_rsf_field(
            updated_rsf_text, "SaveDataSize", expected_save_data_size, quoted=False
        )
        rsf_changes.append(f"SaveDataSize {current_save_data_size} -> {expected_save_data_size}")
    current_ext_save = read_rsf_field(updated_rsf_text, "UseExtSaveData")
    if current_ext_save is not None and current_ext_save != "true":
        updated_rsf_text = _replace_rsf_field(
            updated_rsf_text, "UseExtSaveData", "true", quoted=False
        )
        rsf_changes.append(f"UseExtSaveData {current_ext_save} -> true")
    if rsf_changes:
        out_dir.mkdir(parents=True, exist_ok=True)
        out_rsf = out_dir / rsf_path.name
        _unlink_if_symlink(out_rsf)
        out_rsf.write_text(updated_rsf_text, encoding="utf-8")
        rsf_path = out_rsf
        print(f"Updated RSF ({', '.join(rsf_changes)}) in {out_rsf}")

    smdh_path = staged_dir / f"{stem}.smdh"
    if not smdh_path.is_file():
        smdh_matches = sorted(staged_dir.glob("*.smdh"))
        if len(smdh_matches) == 1:
            smdh_path = smdh_matches[0]
        else:
            die(f"staged SMDH not found in {staged_dir} (expected {stem}.smdh)")
    smdh_path, smdh_updated = ensure_smdh_new3ds_flag(smdh_path, dest=out_dir / smdh_path.name)
    if smdh_updated:
        print(f"Updated SMDH (set New 3DS exclusive flag 0x1000) in {smdh_path}")

    staged_romfs = staged_dir / "romfs"
    if not staged_romfs.is_dir():
        die(f"staged RomFS directory not found: {staged_romfs}")

    elf = args.elf if args.elf is not None else default_elf(game, compat=compat_id)
    if elf is None or not elf.is_file():
        hint = f"python3 tools/port/build_sdk.py --compat {compat_id}" if compat_id else f"python3 tools/port/build_sdk.py --game {game}"
        die(
            f"resident ELF not found for {game}"
            f"{f' ({compat_id})' if compat_id else ''}; build it with: {hint}"
        )
    elf = elf.resolve()
    verify_resident_build(elf.parent / "report.json", game=game, compat=compat_id)
    expected_elf = (elf.parent / f"{game}-resident.elf").resolve()
    if elf != expected_elf:
        die(f"ELF path must be the verified {game} resident executable ({expected_elf.name})")

    build_cia_tools(skip=args.skip_tools)
    makerom = find_tool("makerom")
    if makerom is None:
        die("makerom not found (run `make cia-tools` or install it)")

    out_bnr, banner_provenance = ensure_fresh_banner(
        staged_dir,
        out_dir,
        stem=stem,
        game=game,
        variant_id=variant_id,
        report=report,
        banner_mode=args.banner,
        kyurem_override=args.kyurem,
        title_art=args.title_art,
        chime=args.chime,
        no_chime=args.no_chime,
        force=args.force_banner,
    )

    elf_sha_before = sha256_file(elf)
    build_rep_sha_before = sha256_file(elf.parent / "report.json")

    out_cia = out_dir / cia_filename
    _unlink_if_symlink(out_cia)
    tmp_cia = out_dir / f".{cia_filename}.tmp"
    cmd = [
        str(makerom),
        "-f",
        "cia",
        "-o",
        str(tmp_cia),
        "-target",
        "t",
        "-exefslogo",
        "-rsf",
        str(rsf_path),
        "-elf",
        str(elf),
        "-icon",
        str(smdh_path),
        "-banner",
        str(out_bnr),
    ]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True, cwd=staged_dir)
    tmp_cia.replace(out_cia)

    if sha256_file(elf) != elf_sha_before or sha256_file(elf.parent / "report.json") != build_rep_sha_before:
        die("the resident build changed during packaging")

    updated = dict(report)
    updated["build_report_sha256"] = build_rep_sha_before
    updated["elf_sha256"] = elf_sha_before
    updated["rsf_sha256"] = sha256_file(rsf_path)
    updated["smdh_sha256"] = sha256_file(smdh_path)
    updated["save_size_bytes"] = save_size_bytes
    updated["rsf_savedata_size"] = expected_save_data_size
    updated["rsf_use_ext_savedata"] = True
    updated["banner_sha256"] = sha256_file(out_bnr)
    if isinstance(banner_provenance, dict):
        updated["banner"] = banner_provenance
    updated["cia_filename"] = cia_filename
    updated["cia_size"] = out_cia.stat().st_size
    updated["cia_sha256"] = sha256_file(out_cia)
    if compat_id and compat_version:
        updated["compat_id"] = compat_id
        updated["compat_version"] = compat_version
    if isinstance(updated.get("outputs"), dict):
        updated["outputs"]["cia_sha256"] = updated["cia_sha256"]
        updated["outputs"]["cia_bytes"] = updated["cia_size"]

    out_report = out_dir / "report.json"
    _unlink_if_symlink(out_report)
    out_report.write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8")

    bmeta = updated.get("banner") if isinstance(updated.get("banner"), dict) else {}
    print(
        f"Repackaged {out_cia} ({updated['cia_size']:,} bytes, sha256={updated['cia_sha256'][:12]}, "
        f"elf={updated['elf_sha256'][:12]}, banner={updated['banner_sha256'][:12]} "
        f"title={bmeta.get('title_source', 'unknown')} chime={bmeta.get('chime_source', 'unknown')})"
    )
    return out_cia


def main() -> None:
    global OUT, HOME_ART, ROMFS, PROGRAM_CIA
    args = parse_args()
    if args.allow_missing:
        die("--allow-missing is no longer a release mode; use --validate-only")

    if args.repackage is not None or (
        args.compat is not None and args.recipe is None and not args.validate_only
    ):
        repackage_cia(args)
        return

    registry = _load_registry(args.registry)
    recipe: dict | None = None
    if args.recipe is not None:
        try:
            recipe = load_recipe(
                args.recipe,
                enabled_optional=set(args.enable_optional),
                registry_path=args.registry,
            )
        except (RecipeValidationError, RecipeStageError) as exc:
            die(f"invalid ROM-hack recipe: {exc}")
        game = recipe["game_id"]
        identity = recipe
    else:
        game = args.game
        identity = get_stock_identity(game)

    meta = validate_recipe(game=game, recipe=recipe, registry=registry)
    title_art = resolve_banner_title_art(args.title_art, identity)
    banner_title_msg = f" BannerTitle={title_art}" if title_art is not None else ""
    print(
        f"CIA recipe OK: Title={meta['Title']!r} "
        f"UniqueId={meta['UniqueId']} TitleId={meta['TitleId']} "
        f"ProductCode={meta['ProductCode']} SaveDir={meta['SaveDir']} "
        f"SaveDataSize={meta['SaveDataSize']}{banner_title_msg}"
    )
    if args.validate_only:
        return

    banner_mode = args.banner or (recipe["banner_mode"] if recipe is not None else "3d")
    rom = args.rom.resolve() if args.rom is not None else None

    if args.analyze_only and recipe is None:
        die("--analyze-only requires --recipe and --rom")

    patch_result: dict | None = None
    compat_report: dict | None = None
    if recipe is not None:
        if rom is None:
            die("ROM-hack recipe execution requires --rom <clean-base.nds>")
        if args.patched_rom is not None:
            patched_path = args.patched_rom.resolve()
            if not patched_path.is_file():
                die(f"--patched-rom not found: {patched_path}")
            patched_bytes = patched_path.read_bytes()
            patched_sha256 = hashlib.sha256(patched_bytes).hexdigest()
            expected_sha256 = recipe.get("expected_final_sha256")
            if expected_sha256 and patched_sha256 != expected_sha256:
                die(
                    f"--patched-rom SHA-256 mismatch: got {patched_sha256}, "
                    f"expected {expected_sha256} (from recipe)"
                )
            base_sha256 = sha256_file(rom)
            if base_sha256 != recipe["base_rom"]["sha256"]:
                die(
                    f"base ROM SHA-256 mismatch: got {base_sha256}, "
                    f"expected {recipe['base_rom']['sha256']}"
                )
            patch_result = {
                "base_rom_sha256": base_sha256,
                "final_rom_sha256": patched_sha256,
                "final_rom_sha1": hashlib.sha1(patched_bytes).hexdigest(),
                "final_rom_bytes": len(patched_bytes),
                "stages": [
                    {
                        "id": "direct-patched-rom",
                        "format": "nds",
                        "path": str(patched_path),
                        "output_sha256": patched_sha256,
                        "output_bytes": len(patched_bytes),
                        "status": "ok",
                    }
                ],
                "patched_bytes": patched_bytes,
            }
            print(
                f"Using pre-built verified patched ROM: {patched_path.name} "
                f"(sha256={patched_sha256[:12]}, skipping xdelta decode)"
            )
        else:
            try:
                patch_result = execute_patch_chain(recipe, rom)
            except RecipeStageError as exc:
                die(f"ROM-hack patch chain failed at {exc}")
        compat_report = analyze_nds_compatibility(
            rom.read_bytes(),
            patch_result["patched_bytes"],
            recipe["compatibility_package"],
        )
        compat_payload = {
            "recipe_path": recipe.get("recipe_path"),
            "recipe_sha256": recipe.get("recipe_sha256"),
            "game_id": recipe["game_id"],
            "variant_id": recipe["variant_id"],
            "content_version": recipe["content_version"],
            "title_id": recipe["title_id"],
            "unique_id": recipe["unique_id"],
            "product_code": recipe["product_code"],
            "save_dir": recipe["save_dir"],
            "save_schema": recipe["save_schema"],
            "stages": patch_result["stages"],
            **compat_report,
        }
        if args.compat_report is not None:
            args.compat_report.parent.mkdir(parents=True, exist_ok=True)
            args.compat_report.write_text(json.dumps(compat_payload, indent=2) + "\n", encoding="utf-8")
            print(f"Wrote compatibility report to {args.compat_report}")
        if not compat_report["compatible"]:
            die(
                f"ROM-hack compatibility check FAILED ({compat_report['classification']}): "
                f"{compat_report['reason']}"
            )
        print(
            f"ROM-hack compatibility OK: variant={recipe['variant_id']} "
            f"classification={compat_report['classification']} "
            f"final_sha256={patch_result['final_rom_sha256'][:12]}"
        )
        if args.analyze_only:
            return

    compat_id: str | None = None
    compat_version: str | None = None
    if recipe is not None and recipe["compatibility_package"]["mode"] == "compat-package":
        compat_id = recipe["compatibility_package"]["id"]
        compat_version = recipe["compatibility_package"]["version"]

    elf = args.elf if args.elf is not None else default_elf(game, compat=compat_id)
    auto_pack_dir: tempfile.TemporaryDirectory | None = None
    try:
        if recipe is not None and args.pack is None:
            assert patch_result is not None
            auto_pack_dir = tempfile.TemporaryDirectory(prefix="pokebw-recipe-pak-")
            pack, auto_manifest = pack_rom_bytes(
                patch_result["patched_bytes"],
                Path(auto_pack_dir.name),
                build_id=identity["build_id"],
                pak_filename=identity["pak_filename"],
                rom_sha1=patch_result["final_rom_sha1"],
            )
            manifest = (args.manifest or auto_manifest).resolve()
            print(
                f"Auto-packed patched ROM NitroFS for {identity['variant_id']}: "
                f"{pack.stat().st_size} bytes"
            )
        else:
            pack = args.pack if args.pack is not None else default_pack(game)
            if pack is None:
                die("standalone packaging requires --rom, a pack, a manifest and a verified resident ELF")
            pack = pack.resolve()
            manifest = (args.manifest or default_manifest(pack)).resolve()

        if elf is None or rom is None:
            die("standalone packaging requires --rom, a pack, a manifest and a verified resident ELF")
        elf = elf.resolve()
        if not manifest.is_file():
            die(f"manifest not found: {manifest}")

        verify_resident_build(elf.parent / "report.json", game=game, compat=compat_id)
        expected_elf = (elf.parent / f"{game}-resident.elf").resolve()
        if elf.resolve() != expected_elf:
            die(f"ELF path must be the verified {game} resident executable ({expected_elf.name})")

        expected_pack_sha1 = patch_result["final_rom_sha1"] if patch_result is not None else ROM_SHA1[game]
        pack_info = inspect_pack(pack, manifest, game=game, expected_rom_sha1=expected_pack_sha1)
        if recipe is None and sha1_of(rom) != ROM_SHA1[game]:
            die(f"banner ROM must be the supported clean {game} source used by this pack")

        final = args.output_dir.resolve() if args.output_dir is not None else (ROOT / "build" / identity["output_subdir"])
        final.parent.mkdir(parents=True, exist_ok=True)
        cia_filename = identity["cia_filename"]

        inputs: dict = {
            "game_id": identity["game_id"],
            "variant_id": identity["variant_id"],
            "title_unique_id": identity["unique_id"],
            "title_id": identity["title_id"],
            "product_code": identity["product_code"],
            "save_dir": identity["save_dir"],
            "save_schema": identity["save_schema"],
            "save_size_bytes": identity.get("save_size_bytes", 524288),
            "rsf_savedata_size": compute_rsf_savedata_size(identity.get("save_size_bytes")),
            "rsf_use_ext_savedata": True,
            "build_report_sha256": sha256_file(elf.parent / "report.json"),
            "elf_sha256": sha256_file(elf),
            "pack_sha256": sha256_file(pack),
            "manifest_sha256": sha256_file(manifest),
            "rom_sha1": pack_info["rom_sha1"],
            "pack": pack_info,
        }
        if compat_id is not None and compat_version is not None:
            inputs["compat_id"] = compat_id
            inputs["compat_version"] = compat_version
        if recipe is not None and patch_result is not None and compat_report is not None:
            inputs["recipe"] = {
                "path": recipe.get("recipe_path"),
                "sha256": recipe.get("recipe_sha256"),
                "content_version": recipe["content_version"],
                "base_rom_sha256": patch_result["base_rom_sha256"],
                "final_rom_sha256": patch_result["final_rom_sha256"],
                "stages": patch_result["stages"],
                "compatibility": compat_report,
            }

        original_paths = OUT, HOME_ART, ROMFS, PROGRAM_CIA
        try:
            with tempfile.TemporaryDirectory(prefix="cia-stage-", dir=final.parent) as directory:
                OUT = Path(directory)
                HOME_ART = OUT / "home-menu-art"
                ROMFS = OUT / "romfs"
                PROGRAM_CIA = OUT / cia_filename

                banner_source_rom = rom
                if args.patched_rom is not None and patch_result is not None:
                    banner_source_rom = args.patched_rom.resolve()
                elif patch_result is not None:
                    banner_source_rom = OUT / "patched-source.nds"
                    banner_source_rom.write_bytes(patch_result["patched_bytes"])

                build_variant = resolve_build_variant(
                    content_version=recipe.get("content_version") if recipe is not None else None,
                    compat_id=compat_id,
                    variant_id=identity.get("variant_id"),
                    game=game,
                )
                inputs["build_variant"] = build_variant
                romfs = stage_romfs(
                    pack,
                    manifest,
                    game=game,
                    expected_rom_sha1=expected_pack_sha1,
                    save_dir=identity["save_dir"],
                    compat_id=compat_id,
                    compat_version=compat_version,
                    build_variant=build_variant,
                )
                if not args.no_hd_intro:
                    import remaster_intro_video
                    fmv_staged: dict[str, str] = {}
                    fmv_dir = romfs / "fmv"
                    for movie_key, spec in remaster_intro_video.MOVIES.items():
                        try:
                            narc_bytes = remaster_intro_video.read_narc_from_pak(
                                pack, manifest, spec["narc_path"]
                            )
                            out_m1v = remaster_intro_video.remaster_movie(
                                movie_key, narc_bytes, fmv_dir / spec["out_name"]
                            )
                            fmv_staged[spec["out_name"]] = sha256_file(out_m1v)
                        except FileNotFoundError as exc:
                            print(
                                f"[fmv] WARNING: skipping {movie_key} ({exc}); "
                                "opening cinematic will fall back to 15 fps DS playback!"
                            )
                            break
                    if fmv_staged:
                        inputs["hd_intro_fmvs"] = fmv_staged
                if not args.no_texcache:
                    import build_texcache
                    texcache_out = build_texcache.build_or_stage_texcache(
                        pack,
                        manifest,
                        romfs / "texcache.bin",
                        pack_sha256=inputs["pack_sha256"],
                        manifest_sha256=inputs["manifest_sha256"],
                    )
                    inputs["texcache_sha256"] = sha256_file(texcache_out)
                    inputs["texcache_builder"] = build_texcache.builder_key()
                if compat_id is not None and patch_result is not None:
                    stage_hook = ROOT / "compat" / compat_id / "tools" / "stage_romfs.py"
                    if stage_hook.is_file():
                        import importlib.util
                        spec = importlib.util.spec_from_file_location("compat_stage_romfs", stage_hook)
                        assert spec is not None and spec.loader is not None
                        mod = importlib.util.module_from_spec(spec)
                        spec.loader.exec_module(mod)
                        extra_staged = mod.stage_extra_romfs(patch_result["patched_bytes"], romfs)
                        inputs["compat_romfs_extras"] = extra_staged
                staged_pak = romfs / identity["pak_filename"]
                if sha256_file(staged_pak) != inputs["pack_sha256"] or sha256_file(romfs / "manifest.json") != inputs["manifest_sha256"]:
                    die("game assets changed while staging")
                rsf = write_working_rsf(romfs, identity=identity)
                build_cia_tools(skip=args.skip_tools)
                make_home_art(banner_source_rom, identity=identity)
                smdh = make_smdh(HOME_ART / "icon.png", identity=identity)
                if romfs is not None and smdh.is_file():
                    shutil.copy2(smdh, romfs / "icon.smdh")
                banner, banner_provenance = make_banner(
                    banner_source_rom,
                    banner_mode,
                    args.chime,
                    identity=identity,
                    kyurem_override=args.kyurem,
                    title_art=title_art,
                    no_chime=args.no_chime,
                    pack=pack,
                    manifest=manifest,
                )
                result = make_cia(elf, rsf, smdh, banner, romfs)
                (OUT / "patched-source.nds").unlink(missing_ok=True)

                if sha256_file(elf) != inputs["elf_sha256"] or sha256_file(elf.parent / "report.json") != inputs["build_report_sha256"]:
                    die("the resident build changed during packaging")

                bannertool = find_tool("bannertool")
                inputs.update(
                    result="built",
                    cia_filename=cia_filename,
                    cia_sha256=sha256_file(result),
                    rsf_sha256=sha256_file(rsf),
                    smdh_sha256=sha256_file(smdh),
                    banner_sha256=sha256_file(banner),
                    banner=banner_provenance,
                    makerom_sha256=sha256_file(find_tool("makerom")),
                    bannertool_sha256=sha256_file(bannertool) if bannertool else None,
                    embedded_pack_offset=verify_embedded_file(result, pack),
                    embedded_manifest_offset=verify_embedded_file(result, manifest),
                    embedded_save_dir_offset=verify_embedded_file(result, romfs / "save_dir.txt"),
                    embedded_rom_sha1_offset=verify_embedded_file(result, romfs / "rom_sha1.txt"),
                    physical_hardware_tested=False,
                )
                (OUT / "report.json").write_text(json.dumps(inputs, indent=2) + "\n", encoding="utf-8")
                backup = publish_directory(OUT, final)
                print(f"Published {final / cia_filename}; previous output preserved at {backup}")
        finally:
            OUT, HOME_ART, ROMFS, PROGRAM_CIA = original_paths
    finally:
        if auto_pack_dir is not None:
            auto_pack_dir.cleanup()


if __name__ == "__main__":
    main()
