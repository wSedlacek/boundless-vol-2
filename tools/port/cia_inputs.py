"""Validate stock game assets, title identities, and ROM-hack recipes before CIA packaging."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path, PurePosixPath

from builder.pack import ENTRY, HEADER, MAGIC, VERSION

REPO_ROOT = Path(__file__).resolve().parents[2]

ROM_SHA1 = {
    "black2": "e51e6dfb8678a3d19dcd2a10691b96a569ca0abb",
    "white2": "b5d7490be7b415b8f1e672a53e978a9cc667e56a",
}

HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
VARIANT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,47}$")
PRODUCT_CODE_RE = re.compile(r"^CTR-[A-Z0-9]-[A-Z0-9]{4}$")
TITLE_ID_RE = re.compile(r"^00040000([0-9A-Fa-f]{6})00$")

# Homebrew / custom application UniqueId range (avoids Nintendo system/retail ranges).
MIN_UNIQUE_ID = 0x00300
MAX_UNIQUE_ID = 0xF7FFF

# Maintained stock identity allocation registry (ARCHITECTURE §6.9–6.10.1).
STOCK_IDENTITIES = {
    "black2": {
        "game_id": "black2",
        "variant_id": "black2",
        "unique_id": "0xB2D51",
        "title_id": "000400000B2D5100",
        "product_code": "CTR-H-PBW3",
        "rsf_title": "Black and White 2 3DS",
        "title_short": "Pokemon Black 2",
        "title_long": "Black and White 2 3DS",
        "publisher": "pokebw-3ds",
        "save_dir": "sdmc:/3ds/pokebw-3ds/black2-dev",
        "save_schema": "bw2-raw-512k",
        "save_size_bytes": 524288,
        "pak_filename": "black2-nitrofs-1.pak",
        "build_id": "black2-nitrofs-1",
        "kyurem": "black",
        "cia_filename": "pokebw2.cia",
        "output_subdir": "cia",
    },
    "white2": {
        "game_id": "white2",
        "variant_id": "white2",
        "unique_id": "0xB2D52",
        "title_id": "000400000B2D5200",
        "product_code": "CTR-H-PW23",
        "rsf_title": "Pokemon White 2 3DS",
        "title_short": "Pokemon White 2",
        "title_long": "Pokemon White 2 3DS",
        "publisher": "pokebw-3ds",
        "save_dir": "sdmc:/3ds/pokebw-3ds/white2-dev",
        "save_schema": "bw2-raw-512k",
        "save_size_bytes": 524288,
        "pak_filename": "white2-nitrofs-1.pak",
        "build_id": "white2-nitrofs-1",
        "kyurem": "white",
        "cia_filename": "pokew2.cia",
        "output_subdir": "cia-white2",
    },
}

RESERVED_SAVE_DIRS = {
    "sdmc:/3ds/pokebw-3ds/black2-dev",
    "sdmc:/3ds/pokebw-3ds/white2-dev",
    "sdmc:/3ds/pokebw-3ds/black2",
    "sdmc:/3ds/pokebw-3ds/white2",
    "sdmc:/3ds/pokebw-3ds/000400000b2d5100",
    "sdmc:/3ds/pokebw-3ds/000400000b2d5200",
    "sdmc:/3ds/black-and-white-2-3ds",
}


class RecipeValidationError(ValueError):
    """Raised when a ROM-hack recipe or title identity violates safety rules."""


class RecipeStageError(ValueError):
    """Raised when a specific ordered patch stage fails validation or execution."""

    def __init__(self, stage_id: str, reason: str):
        self.stage_id = stage_id
        self.reason = reason
        super().__init__(f"stage {stage_id!r}: {reason}")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha1_bytes(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest()


def sha256_file(path: Path | str) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha1_file(path: Path | str) -> str:
    digest = hashlib.sha1()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_unique_id(value: str | int) -> int:
    if isinstance(value, bool):
        raise RecipeValidationError("UniqueId cannot be a boolean")
    if isinstance(value, int):
        uid = value
    elif isinstance(value, str):
        raw = value.strip()
        if not re.fullmatch(r"0[xX][0-9a-fA-F]{1,6}", raw):
            raise RecipeValidationError(f"UniqueId must be a hex string like '0xB2D60': {value!r}")
        uid = int(raw, 16)
    else:
        raise RecipeValidationError(f"invalid UniqueId: {value!r}")
    if not (MIN_UNIQUE_ID <= uid <= MAX_UNIQUE_ID):
        raise RecipeValidationError(
            f"UniqueId 0x{uid:X} outside allowed homebrew range 0x{MIN_UNIQUE_ID:X}..0x{MAX_UNIQUE_ID:X}"
        )
    return uid


def format_unique_id(uid: int) -> str:
    return f"0x{uid:05X}"


def format_title_id(uid: int) -> str:
    return f"00040000{uid:06X}00"


def parse_title_id(value: str) -> int:
    if not isinstance(value, str):
        raise RecipeValidationError(f"title_id must be a 16-hex-digit string: {value!r}")
    match = TITLE_ID_RE.fullmatch(value.strip())
    if not match:
        raise RecipeValidationError(
            f"title_id must match 00040000XXXXXX00 (3DS Application title): {value!r}"
        )
    return parse_unique_id(int(match.group(1), 16))


def validate_save_dir(save_dir: str, *, allow_stock: bool = False) -> str:
    if not isinstance(save_dir, str) or not save_dir:
        raise RecipeValidationError("save.dir must be a non-empty string")
    if "\\" in save_dir or "\x00" in save_dir:
        raise RecipeValidationError(f"save.dir contains forbidden characters: {save_dir!r}")
    normalized = save_dir.rstrip("/")
    prefix = "sdmc:/3ds/pokebw-3ds/"
    if not normalized.startswith(prefix):
        raise RecipeValidationError(f"save.dir must be isolated under {prefix!r}: {save_dir!r}")
    tail = normalized[len(prefix):]
    parts = tail.split("/")
    if not tail or any(part in ("", ".", "..") or part.strip() != part for part in parts):
        raise RecipeValidationError(f"save.dir has unsafe path segments: {save_dir!r}")
    if not allow_stock and normalized.lower() in RESERVED_SAVE_DIRS:
        raise RecipeValidationError(
            f"save.dir {save_dir!r} collides with a reserved stock save directory; "
            "ROM hacks must use an isolated save directory"
        )
    return normalized


def validate_identity_uniqueness(
    *,
    variant_id: str,
    unique_id: int,
    product_code: str,
    save_dir: str,
    allow_stock_game: str | None = None,
    registry: list[dict] | None = None,
) -> None:
    """Refuse Title ID, ProductCode, variant ID, or save directory collisions."""
    title_id = format_title_id(unique_id)
    for stock_game, stock in STOCK_IDENTITIES.items():
        if stock_game == allow_stock_game:
            continue
        stock_uid = parse_unique_id(stock["unique_id"])
        if variant_id.lower() == stock["variant_id"].lower():
            raise RecipeValidationError(
                f"variant_id {variant_id!r} collides with stock {stock_game}"
            )
        if unique_id == stock_uid or title_id == stock["title_id"]:
            raise RecipeValidationError(
                f"UniqueId {format_unique_id(unique_id)} / Title ID {title_id} "
                f"collides with stock {stock_game} ({stock['unique_id']})"
            )
        if product_code.upper() == stock["product_code"].upper():
            raise RecipeValidationError(
                f"product_code {product_code!r} collides with stock {stock_game}"
            )
        if save_dir.rstrip("/").lower() == stock["save_dir"].rstrip("/").lower():
            raise RecipeValidationError(
                f"save_dir {save_dir!r} collides with stock {stock_game} save directory"
            )

    for entry in registry or []:
        if not isinstance(entry, dict):
            continue
        other_variant = str(entry.get("variant_id", ""))
        if other_variant == variant_id:
            # Same variant updating in place: verify stable identity didn't drift!
            other_uid = parse_unique_id(entry["unique_id"]) if "unique_id" in entry else None
            if other_uid is not None and other_uid != unique_id:
                raise RecipeValidationError(
                    f"registry mismatch for variant {variant_id!r}: "
                    f"expected {format_unique_id(other_uid)}, got {format_unique_id(unique_id)}"
                )
            continue
        if "unique_id" in entry and parse_unique_id(entry["unique_id"]) == unique_id:
            raise RecipeValidationError(
                f"UniqueId {format_unique_id(unique_id)} collides with registered variant {other_variant!r}"
            )
        if "title_id" in entry and str(entry["title_id"]).upper() == title_id:
            raise RecipeValidationError(
                f"title_id {title_id} collides with registered variant {other_variant!r}"
            )
        if "product_code" in entry and str(entry["product_code"]).upper() == product_code.upper():
            raise RecipeValidationError(
                f"product_code {product_code!r} collides with registered variant {other_variant!r}"
            )
        if "save_dir" in entry and str(entry["save_dir"]).rstrip("/").lower() == save_dir.rstrip("/").lower():
            raise RecipeValidationError(
                f"save_dir {save_dir!r} collides with registered variant {other_variant!r}"
            )


def get_stock_identity(game: str = "black2") -> dict:
    if game not in STOCK_IDENTITIES:
        raise ValueError(f"unsupported stock game: {game!r} (expected 'black2' or 'white2')")
    return dict(STOCK_IDENTITIES[game])


# Telemetry-backed hot locality tiers for BW2PAK v2 physical layout:
# clusters hot audio/metadata/overworld archives contiguously at the front
# so SDMMC/RomFS read-ahead hits neighboring hot blocks, while pushing large
# one-shot FMV/cutscene archives to the tail.
VERSION_V2 = 2
HOT_LOCALITY_ORDER: dict[str, int] = {
    path: idx
    for idx, path in enumerate((
        "swan_sound_data.sdat",
        "a/0/0/2", "a/0/0/4", "a/0/0/6", "a/0/0/8", "a/0/0/9", "a/0/0/3",
        "a/0/1/3", "a/0/1/6", "a/0/1/8", "a/0/1/9",
        "a/0/4/8", "a/0/4/7", "a/0/1/4", "a/0/1/1", "a/1/7/4", "a/1/7/5",
        "a/2/2/5", "a/2/2/6", "a/0/7/4", "a/0/8/2", "a/0/2/7", "a/0/2/6",
        "a/0/2/3", "a/0/5/6", "a/0/6/0", "a/0/6/8", "a/0/7/7", "a/1/2/6",
        "a/0/2/5", "a/0/8/7", "a/0/6/5", "a/0/2/1",
    ))
}
COLD_LOCALITY_PATHS: frozenset[str] = frozenset(("a/1/5/8", "a/1/3/2", "a/2/0/2"))


def _locality_key(file_id: int, rel_path: str | None) -> tuple[int, int, int]:
    if rel_path is not None:
        norm = rel_path.lstrip("/")
        if norm in HOT_LOCALITY_ORDER:
            return (0, HOT_LOCALITY_ORDER[norm], file_id)
        if norm in COLD_LOCALITY_PATHS:
            return (2, 0, file_id)
    return (1, 0, file_id)


def write_pak_v2(handle, files, *, build_id: str, rom_sha1: str, path_by_id: dict[int, str], progress=None) -> int:
    """Write a locality-clustered BW2PAK v2 archive (index sorted by ascending ID;
    payloads ordered by hot-locality tiers, 4-byte aligned, zero gaps)."""
    files = sorted(files, key=lambda item: item[0])
    ids = [file_id for file_id, _ in files]
    if any(type(i) is not int or not 0 <= i <= 0xFFFFFFFF for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("NitroFS file IDs must be unique 32-bit integers")
    raw_bid = build_id.encode("utf-8")
    if not raw_bid or len(raw_bid) > 32 or b"\0" in raw_bid:
        raise ValueError(f"Invalid build ID: {build_id!r}")
    bid_bytes = raw_bid.ljust(32, b"\0")
    sha_bytes = bytes.fromhex(rom_sha1)
    if len(sha_bytes) != 20:
        raise ValueError("Source ROM SHA-1 must be 40 hex chars")
    physical_files = sorted(files, key=lambda item: _locality_key(item[0], path_by_id.get(item[0])))
    count = len(files)
    offset = (HEADER.size + ENTRY.size * count + 3) & ~3
    offset_by_id: dict[int, int] = {}
    for fid, data in physical_files:
        offset_by_id[fid] = offset
        offset = (offset + len(data) + 3) & ~3
    index = [(fid, offset_by_id[fid], len(data)) for fid, data in files]
    written = HEADER.size
    handle.write(HEADER.pack(MAGIC, VERSION_V2, bid_bytes, sha_bytes, count))
    for record in index:
        handle.write(ENTRY.pack(*record))
        written += ENTRY.size
    for n, (fid, data) in enumerate(physical_files):
        off = offset_by_id[fid]
        handle.write(b"\0" * (off - written))
        handle.write(data)
        written = off + len(data)
        aligned = (written + 3) & ~3
        handle.write(b"\0" * (aligned - written))
        written = aligned
        if progress is not None:
            progress(n + 1, count)
    return written


def inspect_pack(pack, manifest, game="black2", expected_rom_sha1=None):
    pack, manifest = Path(pack), Path(manifest)
    if game not in ROM_SHA1:
        raise ValueError(f"unsupported game: {game!r}")
    want_sha1 = (expected_rom_sha1 or ROM_SHA1[game]).lower()
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if (data.get("rom_sha1") or "").lower() != want_sha1:
        raise ValueError("manifest source ROM does not match the selected game")
    entries = data.get("files")
    if not isinstance(entries, list) or not entries:
        raise ValueError("manifest has no NitroFS files")
    sizes, paths = {}, set()
    for item in entries:
        index, size, path = item.get("id"), item.get("size"), item.get("path")
        if type(index) is not int or type(size) is not int or index < 0 or size < 0 or index in sizes:
            raise ValueError("manifest IDs/sizes must be unique nonnegative integers")
        if (
            not isinstance(path, str)
            or not path
            or "\\" in path
            or "\x00" in path
            or PurePosixPath(path).is_absolute()
            or ".." in PurePosixPath(path).parts
            or path in paths
        ):
            raise ValueError("manifest paths must be unique relative NitroFS paths")
        sizes[index] = size
        paths.add(path)
    total = pack.stat().st_size
    with pack.open("rb") as stream:
        raw = stream.read(HEADER.size)
        if len(raw) != HEADER.size:
            raise ValueError("truncated pack header")
        magic, version, build, rom, count = HEADER.unpack(raw)
        expected_build = f"{game}-nitrofs-1".encode().ljust(32, b"\0")
        if magic != MAGIC or version not in (VERSION, 2) or build != expected_build or rom.hex().lower() != want_sha1:
            raise ValueError("pack format/build/source ROM does not match the selected game")
        if count != len(sizes) or HEADER.size + count * ENTRY.size > total:
            raise ValueError("pack index does not match the manifest")
        data_start = (HEADER.size + count * ENTRY.size + 3) & ~3
        previous = -1
        records = []
        for _ in range(count):
            raw = stream.read(ENTRY.size)
            if len(raw) != ENTRY.size:
                raise ValueError("truncated pack index")
            index, offset, size = ENTRY.unpack(raw)
            if index <= previous or sizes.get(index) != size or (offset & 3) != 0 or offset < data_start or offset + size > total:
                raise ValueError("pack index has missing, overlapping, unsorted or mismatched files")
            records.append((index, offset, size))
            previous = index
        ordered = records if version == VERSION else sorted(records, key=lambda r: r[1])
        cursor = data_start
        for _, offset, size in ordered:
            if offset != cursor:
                raise ValueError("pack index has missing, overlapping, unsorted or mismatched files")
            cursor = (offset + size + 3) & ~3
        if cursor != total:
            raise ValueError("pack has truncated padding or unexpected trailing data")
    return {
        "game": game,
        "rom_sha1": rom.hex(),
        "build_id": build.rstrip(b"\0").decode(),
        "files": count,
        "bytes": total,
    }


# ---------------------------------------------------------------------------
# ROM-Hack Recipe Schema, Validation, Patching & Compatibility Analysis (§6.10)
# ---------------------------------------------------------------------------


def _require_hex(value: object, pattern: re.Pattern, label: str) -> str:
    if not isinstance(value, str) or not pattern.fullmatch(value.lower()):
        raise RecipeValidationError(f"{label} must be a valid lowercase hex digest")
    return value.lower()


def validate_recipe_data(
    raw: dict,
    *,
    recipe_dir: Path | None = None,
    enabled_optional: set[str] | None = None,
    registry: list[dict] | None = None,
) -> dict:
    """Validate and normalize a ROM-hack recipe dictionary (ARCHITECTURE §6.10.1)."""
    if not isinstance(raw, dict):
        raise RecipeValidationError("recipe root must be a JSON object")
    if raw.get("schema_version") != 1:
        raise RecipeValidationError(f"unsupported recipe schema_version: {raw.get('schema_version')!r}")

    game_id = raw.get("game_id")
    if game_id not in STOCK_IDENTITIES:
        raise RecipeValidationError(f"game_id must be 'black2' or 'white2', got {game_id!r}")

    variant_id = raw.get("variant_id")
    if not isinstance(variant_id, str) or not VARIANT_ID_RE.fullmatch(variant_id):
        raise RecipeValidationError(
            f"variant_id must match {VARIANT_ID_RE.pattern}: {variant_id!r}"
        )
    if variant_id in STOCK_IDENTITIES:
        raise RecipeValidationError(
            f"variant_id {variant_id!r} cannot reuse stock game identity"
        )

    content_version = raw.get("content_version")
    if not isinstance(content_version, str) or not content_version.strip():
        raise RecipeValidationError("content_version must be a non-empty string")

    has_uid = raw.get("unique_id") is not None
    has_tid = raw.get("title_id") is not None
    if not has_uid and not has_tid:
        raise RecipeValidationError("recipe must declare an explicit unique_id or title_id")
    uid_from_uid = parse_unique_id(raw["unique_id"]) if has_uid else None
    uid_from_tid = parse_title_id(raw["title_id"]) if has_tid else None
    if uid_from_uid is not None and uid_from_tid is not None and uid_from_uid != uid_from_tid:
        raise RecipeValidationError(
            f"unique_id {format_unique_id(uid_from_uid)} disagrees with title_id {raw['title_id']}"
        )
    uid = uid_from_uid if uid_from_uid is not None else uid_from_tid
    assert uid is not None
    unique_id_str = format_unique_id(uid)
    title_id_str = format_title_id(uid)

    product_code = raw.get("product_code")
    if not isinstance(product_code, str) or not PRODUCT_CODE_RE.fullmatch(product_code):
        raise RecipeValidationError(
            f"product_code must match CTR-X-YYYY (e.g. CTR-H-PBH1): {product_code!r}"
        )

    save_cfg = raw.get("save")
    if not isinstance(save_cfg, dict):
        raise RecipeValidationError("recipe must include a 'save' object with isolated 'dir'")
    save_dir = validate_save_dir(save_cfg.get("dir", ""), allow_stock=False)
    save_schema = save_cfg.get("schema", "bw2-raw-512k")
    save_size = save_cfg.get("size_bytes", 524288)
    if not isinstance(save_schema, str) or not save_schema.strip():
        raise RecipeValidationError("save.schema must be a non-empty string")
    if type(save_size) is not int or save_size <= 0:
        raise RecipeValidationError("save.size_bytes must be a positive integer")

    validate_identity_uniqueness(
        variant_id=variant_id,
        unique_id=uid,
        product_code=product_code,
        save_dir=save_dir,
        allow_stock_game=None,
        registry=registry,
    )

    pres = raw.get("presentation") or {}
    if not isinstance(pres, dict):
        raise RecipeValidationError("presentation must be an object")
    title_short = pres.get("title_short") or variant_id
    title_long = pres.get("title_long") or title_short
    publisher = pres.get("publisher") or "pokebw-3ds"
    banner_mode = pres.get("banner_mode", "3d")
    if banner_mode not in ("3d", "flat"):
        raise RecipeValidationError(f"presentation.banner_mode must be '3d' or 'flat', got {banner_mode!r}")
    kyurem = pres.get("kyurem") or STOCK_IDENTITIES[game_id]["kyurem"]
    if kyurem not in ("black", "white"):
        raise RecipeValidationError(f"presentation.kyurem must be 'black' or 'white', got {kyurem!r}")
    banner_title: str | None = None
    raw_banner_title = pres.get("banner_title")
    if raw_banner_title is not None:
        if not isinstance(raw_banner_title, str) or not raw_banner_title.strip() or "\x00" in raw_banner_title:
            raise RecipeValidationError("presentation.banner_title must be a non-empty string path")
        title_path = Path(raw_banner_title)
        if title_path.is_absolute():
            resolved_title = title_path
        elif recipe_dir is not None and (recipe_dir / title_path).is_file():
            resolved_title = (recipe_dir / title_path).resolve()
        elif (REPO_ROOT / title_path).is_file():
            resolved_title = (REPO_ROOT / title_path).resolve()
        else:
            base_dir = recipe_dir if recipe_dir is not None else REPO_ROOT
            resolved_title = (base_dir / title_path).resolve()
        banner_title = str(resolved_title)

    base_rom = raw.get("base_rom")
    if not isinstance(base_rom, dict):
        raise RecipeValidationError("recipe must include a 'base_rom' object")
    if base_rom.get("game", game_id) != game_id:
        raise RecipeValidationError(
            f"base_rom.game {base_rom.get('game')!r} != recipe game_id {game_id!r}"
        )
    base_sha256 = _require_hex(base_rom.get("sha256"), HEX64_RE, "base_rom.sha256")
    base_sha1 = (
        _require_hex(base_rom.get("sha1"), HEX40_RE, "base_rom.sha1")
        if base_rom.get("sha1") is not None
        else None
    )

    raw_patches = raw.get("patches")
    if not isinstance(raw_patches, list) or not raw_patches:
        raise RecipeValidationError("recipe 'patches' must be a non-empty ordered list")

    seen_ids: set[str] = set()
    normalized_patches: list[dict] = []
    for idx, stage in enumerate(raw_patches):
        if not isinstance(stage, dict):
            raise RecipeValidationError(f"patches[{idx}] must be an object")
        stage_id = stage.get("id")
        if not isinstance(stage_id, str) or not stage_id.strip() or stage_id in seen_ids:
            raise RecipeValidationError(f"patches[{idx}].id must be a unique non-empty string")
        seen_ids.add(stage_id)
        fmt = stage.get("format")
        if fmt not in ("xdelta", "bps"):
            raise RecipeValidationError(f"stage {stage_id!r}: format must be 'xdelta' or 'bps', got {fmt!r}")
        patch_path_raw = stage.get("path")
        if not isinstance(patch_path_raw, str) or not patch_path_raw.strip() or "\x00" in patch_path_raw:
            raise RecipeValidationError(f"stage {stage_id!r}: path must be a non-empty string")
        patch_path = Path(patch_path_raw)
        if not patch_path.is_absolute() and recipe_dir is not None:
            patch_path = (recipe_dir / patch_path).resolve()
        patch_sha256 = _require_hex(stage.get("patch_sha256"), HEX64_RE, f"stage {stage_id!r} patch_sha256")
        input_sha256 = _require_hex(stage.get("input_sha256"), HEX64_RE, f"stage {stage_id!r} input_sha256")
        output_sha256 = _require_hex(stage.get("output_sha256"), HEX64_RE, f"stage {stage_id!r} output_sha256")
        optional = bool(stage.get("optional", False))
        requires = stage.get("requires") or []
        conflicts = stage.get("conflicts") or []
        if not isinstance(requires, list) or not all(isinstance(r, str) for r in requires):
            raise RecipeValidationError(f"stage {stage_id!r}: requires must be a list of stage IDs")
        if not isinstance(conflicts, list) or not all(isinstance(c, str) for c in conflicts):
            raise RecipeValidationError(f"stage {stage_id!r}: conflicts must be a list of stage IDs")
        normalized_patches.append({
            "id": stage_id,
            "format": fmt,
            "path": str(patch_path),
            "raw_path": patch_path_raw,
            "patch_sha256": patch_sha256,
            "input_sha256": input_sha256,
            "output_sha256": output_sha256,
            "optional": optional,
            "requires": list(requires),
            "conflicts": list(conflicts),
        })

    enabled = set(enabled_optional or ())
    unknown_opt = enabled - {s["id"] for s in normalized_patches if s["optional"]}
    if unknown_opt:
        raise RecipeValidationError(f"unknown optional patch stage(s): {sorted(unknown_opt)}")

    active_stages = [s for s in normalized_patches if (not s["optional"]) or (s["id"] in enabled)]
    if not active_stages:
        raise RecipeValidationError("recipe has no active patch stages")

    active_ids_so_far: list[str] = []
    active_id_set = {s["id"] for s in active_stages}
    expected_input = base_sha256
    for stage in active_stages:
        for req in stage["requires"]:
            if req not in active_ids_so_far:
                raise RecipeValidationError(
                    f"stage {stage['id']!r} requires preceding active stage {req!r}"
                )
        for conf in stage["conflicts"]:
            if conf in active_id_set:
                raise RecipeValidationError(
                    f"stage {stage['id']!r} conflicts with active stage {conf!r}"
                )
        if stage["input_sha256"] != expected_input:
            raise RecipeStageError(
                stage["id"],
                f"declared input_sha256 {stage['input_sha256']} does not chain from previous hash {expected_input}",
            )
        expected_input = stage["output_sha256"]
        active_ids_so_far.append(stage["id"])

    expected_final = raw.get("expected_final_sha256")
    if expected_final is not None:
        expected_final = _require_hex(expected_final, HEX64_RE, "expected_final_sha256")
        if expected_final != expected_input:
            raise RecipeValidationError(
                f"expected_final_sha256 {expected_final} != final active stage output_sha256 {expected_input}"
            )
    else:
        expected_final = expected_input

    compat = raw.get("compatibility_package")
    if compat is None:
        compat = {"id": "data-only", "version": "1.0.0", "mode": "data-only"}
    if not isinstance(compat, dict):
        raise RecipeValidationError("compatibility_package must be an object")
    compat_mode = compat.get("mode", "data-only")
    if compat_mode not in ("data-only", "compat-package"):
        raise RecipeValidationError(
            f"compatibility_package.mode must be 'data-only' or 'compat-package', got {compat_mode!r}"
        )
    compat_id = compat.get("id")
    compat_version = compat.get("version")
    if not isinstance(compat_id, str) or not compat_id.strip():
        raise RecipeValidationError("compatibility_package.id must be a non-empty string")
    if not isinstance(compat_version, str) or not compat_version.strip():
        raise RecipeValidationError("compatibility_package.version must be a non-empty string")
    allow_exec = bool(compat.get("allow_executable_changes", compat_mode == "compat-package"))
    if compat_mode == "data-only" and allow_exec:
        raise RecipeValidationError("data-only compatibility mode cannot set allow_executable_changes=True")
    expected_exec = compat.get("expected_executable_sha256")
    if compat_mode == "compat-package":
        if not isinstance(expected_exec, dict) or not expected_exec:
            raise RecipeValidationError(
                "compat-package mode requires non-empty expected_executable_sha256 pinning changed components"
            )
        for comp_key, comp_hash in expected_exec.items():
            if not isinstance(comp_key, str) or not comp_key.strip():
                raise RecipeValidationError("expected_executable_sha256 keys must be non-empty strings")
            _require_hex(comp_hash, HEX64_RE, f"expected_executable_sha256[{comp_key!r}]")
        expected_exec = {k: v.lower() for k, v in expected_exec.items()}
    else:
        expected_exec = {}

    resource_limits = compat.get("resource_limits") or {}
    if not isinstance(resource_limits, dict):
        raise RecipeValidationError("compatibility_package.resource_limits must be an object")

    cia_filename = raw.get("cia_filename")
    if cia_filename is None:
        cia_filename = f"{variant_id}.cia"
    else:
        if (
            not isinstance(cia_filename, str)
            or not re.fullmatch(r"[A-Za-z0-9._-]+\.cia", cia_filename)
            or ".." in cia_filename
        ):
            raise RecipeValidationError(f"invalid cia_filename {cia_filename!r}")

    return {
        "schema_version": 1,
        "game_id": game_id,
        "variant_id": variant_id,
        "content_version": content_version,
        "unique_id": unique_id_str,
        "title_id": title_id_str,
        "product_code": product_code,
        "rsf_title": title_long,
        "title_short": title_short,
        "title_long": title_long,
        "publisher": publisher,
        "banner_mode": banner_mode,
        "banner_title": banner_title,
        "kyurem": kyurem,
        "backdrop_top": pres.get("backdrop_top"),
        "backdrop_bottom": pres.get("backdrop_bottom"),
        "save_dir": save_dir,
        "save_schema": save_schema,
        "save_size_bytes": save_size,
        "pak_filename": STOCK_IDENTITIES[game_id]["pak_filename"],
        "build_id": STOCK_IDENTITIES[game_id]["build_id"],
        "cia_filename": cia_filename,
        "output_subdir": f"cia-variants/{variant_id}",
        "base_rom": {
            "game": game_id,
            "sha256": base_sha256,
            "sha1": base_sha1,
        },
        "patches": normalized_patches,
        "active_stages": active_stages,
        "expected_final_sha256": expected_final,
        "compatibility_package": {
            "id": compat_id,
            "version": compat_version,
            "mode": compat_mode,
            "allow_executable_changes": allow_exec,
            "expected_executable_sha256": expected_exec,
            "resource_limits": dict(resource_limits),
        },
    }


def load_recipe(
    recipe_path: Path | str,
    *,
    enabled_optional: set[str] | None = None,
    registry_path: Path | str | None = None,
) -> dict:
    path = Path(recipe_path).resolve()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RecipeValidationError(f"cannot read recipe {path}: {exc}") from exc
    registry = None
    if registry_path is not None:
        reg_file = Path(registry_path)
        if reg_file.is_file():
            loaded = json.loads(reg_file.read_text(encoding="utf-8"))
            registry = loaded.get("entries", loaded) if isinstance(loaded, dict) else loaded
    recipe = validate_recipe_data(
        raw,
        recipe_dir=path.parent,
        enabled_optional=enabled_optional,
        registry=registry,
    )
    recipe["recipe_path"] = str(path)
    recipe["recipe_sha256"] = sha256_file(path)
    return recipe


# ---------------------------------------------------------------------------
# Pure-Python BPS Patch Applier & Encoder + XDelta3 Applier
# ---------------------------------------------------------------------------


def _bps_read_vlq(data: bytes, pos: int, limit: int) -> tuple[int, int]:
    value = 0
    shift = 1
    while True:
        if pos >= limit:
            raise ValueError("truncated BPS variable-length integer")
        byte = data[pos]
        pos += 1
        value += (byte & 0x7F) * shift
        if byte & 0x80:
            return value, pos
        shift <<= 7
        value += shift


def _bps_encode_vlq(value: int) -> bytes:
    if value < 0:
        raise ValueError("BPS VLQ value must be non-negative")
    out = bytearray()
    while True:
        x = value & 0x7F
        value >>= 7
        if value == 0:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        value -= 1


def apply_bps(source: bytes, patch: bytes) -> bytes:
    """Apply a BPS v1 patch in pure Python with full patch/source/target CRC32 checks."""
    if len(patch) < 16 or patch[:4] != b"BPS1":
        raise ValueError("not a valid BPS1 patch")
    patch_crc_expected = struct.unpack_from("<I", patch, len(patch) - 4)[0]
    patch_crc_actual = zlib.crc32(patch[:-4]) & 0xFFFFFFFF
    if patch_crc_actual != patch_crc_expected:
        raise ValueError(
            f"BPS patch CRC32 mismatch: expected {patch_crc_expected:08x}, got {patch_crc_actual:08x}"
        )
    source_crc_expected, target_crc_expected = struct.unpack_from("<II", patch, len(patch) - 12)
    source_crc_actual = zlib.crc32(source) & 0xFFFFFFFF
    if source_crc_actual != source_crc_expected:
        raise ValueError(
            f"BPS source CRC32 mismatch: expected {source_crc_expected:08x}, got {source_crc_actual:08x}"
        )

    body_end = len(patch) - 12
    pos = 4
    source_size, pos = _bps_read_vlq(patch, pos, body_end)
    target_size, pos = _bps_read_vlq(patch, pos, body_end)
    metadata_size, pos = _bps_read_vlq(patch, pos, body_end)
    if len(source) != source_size:
        raise ValueError(f"BPS source size mismatch: expected {source_size}, got {len(source)}")
    if pos + metadata_size > body_end:
        raise ValueError("BPS metadata exceeds patch length")
    pos += metadata_size

    target = bytearray()
    source_rel = 0
    target_rel = 0
    while pos < body_end:
        action, pos = _bps_read_vlq(patch, pos, body_end)
        cmd = action & 3
        length = (action >> 2) + 1
        if len(target) + length > target_size:
            raise ValueError("BPS target write overflows declared target_size")
        if cmd == 0:  # SourceRead
            start = len(target)
            if start + length > len(source):
                raise ValueError("BPS SourceRead out of source bounds")
            target.extend(source[start:start + length])
        elif cmd == 1:  # TargetRead
            if pos + length > body_end:
                raise ValueError("BPS TargetRead out of patch bounds")
            target.extend(patch[pos:pos + length])
            pos += length
        elif cmd == 2:  # SourceCopy
            raw_delta, pos = _bps_read_vlq(patch, pos, body_end)
            delta = -(raw_delta >> 1) if (raw_delta & 1) else (raw_delta >> 1)
            source_rel += delta
            if source_rel < 0 or source_rel + length > len(source):
                raise ValueError("BPS SourceCopy out of source bounds")
            target.extend(source[source_rel:source_rel + length])
            source_rel += length
        else:  # cmd == 3: TargetCopy
            raw_delta, pos = _bps_read_vlq(patch, pos, body_end)
            delta = -(raw_delta >> 1) if (raw_delta & 1) else (raw_delta >> 1)
            target_rel += delta
            if target_rel < 0 or target_rel >= len(target):
                raise ValueError("BPS TargetCopy out of target bounds")
            for _ in range(length):
                target.append(target[target_rel])
                target_rel += 1

    if len(target) != target_size:
        raise ValueError(f"BPS target size mismatch: expected {target_size}, got {len(target)}")
    target_bytes = bytes(target)
    target_crc_actual = zlib.crc32(target_bytes) & 0xFFFFFFFF
    if target_crc_actual != target_crc_expected:
        raise ValueError(
            f"BPS target CRC32 mismatch: expected {target_crc_expected:08x}, got {target_crc_actual:08x}"
        )
    return target_bytes


def create_bps_patch(source: bytes, target: bytes, metadata: bytes = b"") -> bytes:
    """Create a valid BPS1 patch transforming `source` into `target` (standard-library helper)."""
    body = bytearray(b"BPS1")
    body += _bps_encode_vlq(len(source))
    body += _bps_encode_vlq(len(target))
    body += _bps_encode_vlq(len(metadata))
    body += metadata

    i = 0
    n = len(target)
    while i < n:
        # Emit SourceRead run where bytes match source at the same offset.
        match_start = i
        while i < n and i < len(source) and target[i] == source[i]:
            i += 1
        if i > match_start:
            length = i - match_start
            body += _bps_encode_vlq(((length - 1) << 2) | 0)
        # Emit TargetRead run for differing bytes.
        diff_start = i
        while i < n and not (i < len(source) and target[i] == source[i]):
            i += 1
        if i > diff_start:
            length = i - diff_start
            body += _bps_encode_vlq(((length - 1) << 2) | 1)
            body += target[diff_start:i]

    source_crc = zlib.crc32(source) & 0xFFFFFFFF
    target_crc = zlib.crc32(target) & 0xFFFFFFFF
    body += struct.pack("<II", source_crc, target_crc)
    patch_crc = zlib.crc32(body) & 0xFFFFFFFF
    body += struct.pack("<I", patch_crc)
    return bytes(body)


def apply_xdelta(source_path: Path, patch_path: Path, output_path: Path) -> None:
    """Apply an XDelta3 patch in isolation using the host `xdelta3` binary."""
    exe = shutil.which("xdelta3")
    if not exe:
        raise ValueError("xdelta3 executable not found on PATH")
    completed = subprocess.run(
        [exe, "-f", "-d", "-s", str(source_path), str(patch_path), str(output_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0 or not output_path.is_file():
        detail = (completed.stderr or completed.stdout or "").strip()
        raise ValueError(f"xdelta3 decode failed (exit {completed.returncode}): {detail}")


def execute_patch_chain(
    recipe: dict,
    base_rom_path: Path | str,
    *,
    output_rom_path: Path | str | None = None,
) -> dict:
    """Validate base ROM, execute ordered XDelta/BPS stages in isolation, verify hashes.

    Never mutates `base_rom_path` or any supplied patch file. Raises RecipeStageError
    naming the exact offending stage on any mismatch.
    """
    base_path = Path(base_rom_path).resolve()
    if not base_path.is_file():
        raise RecipeStageError("base_rom", f"base ROM not found: {base_path}")

    pre_base_sha256 = sha256_file(base_path)
    if pre_base_sha256 != recipe["base_rom"]["sha256"]:
        raise RecipeStageError(
            "base_rom",
            f"base ROM SHA-256 mismatch: expected {recipe['base_rom']['sha256']}, got {pre_base_sha256}",
        )
    if recipe["base_rom"].get("sha1") is not None:
        actual_sha1 = sha1_file(base_path)
        if actual_sha1 != recipe["base_rom"]["sha1"]:
            raise RecipeStageError(
                "base_rom",
                f"base ROM SHA-1 mismatch: expected {recipe['base_rom']['sha1']}, got {actual_sha1}",
            )

    pre_patch_hashes: dict[Path, str] = {}
    for stage in recipe["active_stages"]:
        p = Path(stage["path"]).resolve()
        if not p.is_file():
            raise RecipeStageError(stage["id"], f"patch file not found: {p}")
        actual_patch_sha = sha256_file(p)
        if actual_patch_sha != stage["patch_sha256"]:
            raise RecipeStageError(
                stage["id"],
                f"patch SHA-256 mismatch: expected {stage['patch_sha256']}, got {actual_patch_sha}",
            )
        pre_patch_hashes[p] = actual_patch_sha

    stage_trace: list[dict] = []
    with tempfile.TemporaryDirectory(prefix="pokebw-patch-") as tmpdir:
        tmp = Path(tmpdir)
        current_path = tmp / "stage_00_base.nds"
        shutil.copy2(base_path, current_path)
        current_sha256 = sha256_file(current_path)

        for idx, stage in enumerate(recipe["active_stages"], start=1):
            sid = stage["id"]
            if current_sha256 != stage["input_sha256"]:
                raise RecipeStageError(
                    sid,
                    f"stage input SHA-256 mismatch: expected {stage['input_sha256']}, got {current_sha256}",
                )
            patch_src = Path(stage["path"]).resolve()
            patch_copy = tmp / f"stage_{idx:02d}_patch.{stage['format']}"
            shutil.copy2(patch_src, patch_copy)
            next_path = tmp / f"stage_{idx:02d}_out.nds"

            try:
                if stage["format"] == "bps":
                    patched_bytes = apply_bps(current_path.read_bytes(), patch_copy.read_bytes())
                    next_path.write_bytes(patched_bytes)
                elif stage["format"] == "xdelta":
                    apply_xdelta(current_path, patch_copy, next_path)
                else:
                    raise ValueError(f"unsupported patch format {stage['format']!r}")
            except Exception as exc:
                raise RecipeStageError(sid, str(exc)) from exc

            next_sha256 = sha256_file(next_path)
            if next_sha256 != stage["output_sha256"]:
                raise RecipeStageError(
                    sid,
                    f"stage output SHA-256 mismatch: expected {stage['output_sha256']}, got {next_sha256}",
                )

            stage_trace.append({
                "id": sid,
                "format": stage["format"],
                "patch_sha256": stage["patch_sha256"],
                "input_sha256": current_sha256,
                "output_sha256": next_sha256,
                "output_bytes": next_path.stat().st_size,
                "status": "ok",
            })
            current_path = next_path
            current_sha256 = next_sha256

        if current_sha256 != recipe["expected_final_sha256"]:
            raise RecipeStageError(
                "final",
                f"final ROM SHA-256 mismatch: expected {recipe['expected_final_sha256']}, got {current_sha256}",
            )

        final_bytes = current_path.read_bytes()
        if output_rom_path is not None:
            dest = Path(output_rom_path)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(final_bytes)

    # Post-check isolation invariant: inputs were never modified.
    if sha256_file(base_path) != pre_base_sha256:
        raise RuntimeError("isolation invariant violated: base ROM changed during patching")
    for p, expected_sha in pre_patch_hashes.items():
        if sha256_file(p) != expected_sha:
            raise RuntimeError(f"isolation invariant violated: patch {p} changed during patching")

    return {
        "base_rom_sha256": pre_base_sha256,
        "final_rom_sha256": current_sha256,
        "final_rom_sha1": sha1_bytes(final_bytes),
        "final_rom_bytes": len(final_bytes),
        "stages": stage_trace,
        "patched_bytes": final_bytes,
    }


# ---------------------------------------------------------------------------
# NDS Executable vs Data-Only Compatibility Analyzer (§6.10.1 steps 3-4)
# ---------------------------------------------------------------------------


def decompress_blz(data: bytes) -> bytes:
    """Decompress Nintendo DS backwards-LZ (BLZ) ARM9/overlay payload."""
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
        raise ValueError("BLZ decompressed size exceeds 64 MiB sanity cap")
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
                if src - 2 < prefix_len:
                    raise ValueError("truncated BLZ backreference")
                b1 = data[src - 1]
                b2 = data[src - 2]
                src -= 2
                length = ((b1 >> 4) & 0xF) + 3
                disp = (((b1 & 0xF) << 8) | b2) + 3
                if dst - length < prefix_len or dst + disp - 1 >= out_len:
                    raise ValueError("BLZ backreference out of bounds")
                for _ in range(length):
                    dst -= 1
                    out[dst] = out[dst + disp]
    if dst != prefix_len:
        raise ValueError(f"BLZ decompression ended at {dst}, expected {prefix_len}")
    return bytes(out)


def _normalize_arm9_bytes(raw: bytes) -> tuple[bytes, bool]:
    """Attempt BLZ normalization on ARM9 if it carries a valid BLZ footer."""
    if len(raw) >= 12:
        buffertop_and_bottom, extra_len = struct.unpack_from("<II", raw, len(raw) - 8)
        header_len = (buffertop_and_bottom >> 24) & 0xFF
        compressed_len = buffertop_and_bottom & 0xFFFFFF
        if extra_len > 0 and 8 <= header_len <= compressed_len <= len(raw):
            try:
                return decompress_blz(raw), True
            except ValueError:
                pass
    return raw, False


def _parse_nitrofs_files(rom: bytes, fnt_off: int, fnt_size: int, fat_off: int, fat_size: int) -> dict[str, dict]:
    """Extract {nitrofs_path: {id, offset, size, sha256}} from an NDS ROM."""
    if fnt_size == 0 or fat_size == 0:
        return {}
    fnt = rom[fnt_off:fnt_off + fnt_size]
    fat_count = fat_size // 8
    files: dict[str, dict] = {}

    def walk(dir_id: int, prefix: str) -> None:
        entry_off = (dir_id & 0xFFF) * 8
        if entry_off + 8 > len(fnt):
            return
        sub_off, first_id = struct.unpack_from("<IH", fnt, entry_off)
        p = sub_off
        fid = first_id
        while p < len(fnt):
            tag = fnt[p]
            p += 1
            if tag == 0:
                break
            length = tag & 0x7F
            name = fnt[p:p + length].decode("latin1")
            p += length
            full = f"{prefix}/{name}" if prefix else name
            if tag & 0x80:
                sub_dir = struct.unpack_from("<H", fnt, p)[0]
                p += 2
                walk(sub_dir, full)
            else:
                if fid < fat_count:
                    start, end = struct.unpack_from("<II", rom, fat_off + fid * 8)
                    if 0 <= start <= end <= len(rom):
                        payload = rom[start:end]
                        files[full] = {
                            "id": fid,
                            "offset": start,
                            "size": end - start,
                            "sha256": sha256_bytes(payload),
                        }
                fid += 1

    walk(0xF000, "")
    return files


def _parse_overlays(rom: bytes, ov_off: int, ov_size: int, fat_off: int, fat_size: int) -> dict[int, dict]:
    overlays: dict[int, dict] = {}
    if ov_size == 0:
        return overlays
    fat_count = fat_size // 8
    count = ov_size // 32
    for idx in range(count):
        base = ov_off + idx * 32
        ov_id, ram_addr, ram_size, bss_size, init_s, init_e, file_id, flags = struct.unpack_from(
            "<8I", rom, base
        )
        compressed = bool(flags & 0x01000000)
        comp_size = flags & 0x00FFFFFF
        raw_payload = b""
        if file_id < fat_count:
            start, end = struct.unpack_from("<II", rom, fat_off + file_id * 8)
            if 0 <= start <= end <= len(rom):
                raw_payload = rom[start:end]
        norm_payload = raw_payload
        decompressed = False
        if compressed and comp_size > 0 and comp_size <= len(raw_payload):
            try:
                norm_payload = decompress_blz(raw_payload[:comp_size]) + raw_payload[comp_size:]
                decompressed = True
            except ValueError:
                norm_payload = raw_payload
        overlays[ov_id] = {
            "overlay_id": ov_id,
            "ram_address": ram_addr,
            "ram_size": ram_size,
            "bss_size": bss_size,
            "static_init_start": init_s,
            "static_init_end": init_e,
            "compressed": compressed,
            "decompressed": decompressed,
            "raw_size": len(raw_payload),
            "normalized_size": len(norm_payload),
            "normalized_sha256": sha256_bytes(norm_payload),
        }
    return overlays


def parse_nds_structure(rom: bytes) -> dict:
    """Parse executable components and NitroFS files from an NDS ROM image."""
    if len(rom) < 0x200:
        raise ValueError("ROM image is smaller than 0x200-byte NDS header")
    arm9_off, arm9_entry, arm9_ram, arm9_size = struct.unpack_from("<4I", rom, 0x20)
    arm7_off, arm7_entry, arm7_ram, arm7_size = struct.unpack_from("<4I", rom, 0x30)
    fnt_off, fnt_size, fat_off, fat_size = struct.unpack_from("<4I", rom, 0x40)
    ov9_off, ov9_size, ov7_off, ov7_size = struct.unpack_from("<4I", rom, 0x50)

    def _slice(off: int, size: int, label: str) -> bytes:
        if size == 0:
            return b""
        if off + size > len(rom):
            raise ValueError(f"NDS {label} region (0x{off:x}+0x{size:x}) exceeds ROM size")
        return rom[off:off + size]

    arm9_raw = _slice(arm9_off, arm9_size, "ARM9")
    arm7_raw = _slice(arm7_off, arm7_size, "ARM7")
    arm9_norm, arm9_blz = _normalize_arm9_bytes(arm9_raw)

    return {
        "game_code": rom[0x0C:0x10].decode("latin1"),
        "header_exec": {
            "arm9_entry_address": arm9_entry,
            "arm9_ram_address": arm9_ram,
            "arm7_entry_address": arm7_entry,
            "arm7_ram_address": arm7_ram,
        },
        "arm9": {
            "raw_size": len(arm9_raw),
            "normalized_size": len(arm9_norm),
            "blz_decompressed": arm9_blz,
            "normalized_sha256": sha256_bytes(arm9_norm),
        },
        "arm7": {
            "raw_size": len(arm7_raw),
            "normalized_size": len(arm7_raw),
            "normalized_sha256": sha256_bytes(arm7_raw),
        },
        "arm9_overlays": _parse_overlays(rom, ov9_off, ov9_size, fat_off, fat_size),
        "arm7_overlays": _parse_overlays(rom, ov7_off, ov7_size, fat_off, fat_size),
        "nitrofs": _parse_nitrofs_files(rom, fnt_off, fnt_size, fat_off, fat_size),
    }


def _overlay_meta_tuple(info: dict) -> tuple:
    return (
        info["ram_address"],
        info["ram_size"],
        info["bss_size"],
        info["static_init_start"],
        info["static_init_end"],
    )


def analyze_nds_compatibility(
    base_rom: bytes,
    patched_rom: bytes,
    compat_package: dict | None = None,
) -> dict:
    """Compare patched NDS against base NDS and enforce compatibility policy (§6.10.1).

    Distinguishes data-only hacks from ARM9/ARM7/overlay executable modifications and
    refuses silent fallback when unrecognized executable changes are present.
    """
    compat = compat_package or {
        "id": "data-only",
        "version": "1.0.0",
        "mode": "data-only",
        "allow_executable_changes": False,
        "expected_executable_sha256": {},
        "resource_limits": {},
    }
    base = parse_nds_structure(base_rom)
    patched = parse_nds_structure(patched_rom)

    exec_diffs: dict[str, dict] = {}

    if base["header_exec"] != patched["header_exec"]:
        exec_diffs["header_exec"] = {
            "base": base["header_exec"],
            "patched": patched["header_exec"],
            "patched_sha256": sha256_bytes(json.dumps(patched["header_exec"], sort_keys=True).encode()),
        }

    if base["arm9"]["normalized_sha256"] != patched["arm9"]["normalized_sha256"]:
        exec_diffs["arm9"] = {
            "base_sha256": base["arm9"]["normalized_sha256"],
            "patched_sha256": patched["arm9"]["normalized_sha256"],
            "base_size": base["arm9"]["normalized_size"],
            "patched_size": patched["arm9"]["normalized_size"],
        }

    if base["arm7"]["normalized_sha256"] != patched["arm7"]["normalized_sha256"]:
        exec_diffs["arm7"] = {
            "base_sha256": base["arm7"]["normalized_sha256"],
            "patched_sha256": patched["arm7"]["normalized_sha256"],
            "base_size": base["arm7"]["normalized_size"],
            "patched_size": patched["arm7"]["normalized_size"],
        }

    for prefix, field in (("ov9", "arm9_overlays"), ("ov7", "arm7_overlays")):
        all_ids = sorted(set(base[field]) | set(patched[field]))
        for ov_id in all_ids:
            b_ov = base[field].get(ov_id)
            p_ov = patched[field].get(ov_id)
            key = f"{prefix}_{ov_id:04d}"
            if b_ov is None:
                exec_diffs[key] = {
                    "change": "added",
                    "patched_sha256": p_ov["normalized_sha256"],
                    "patched_size": p_ov["normalized_size"],
                }
            elif p_ov is None:
                exec_diffs[key] = {
                    "change": "removed",
                    "base_sha256": b_ov["normalized_sha256"],
                    "patched_sha256": None,
                }
            elif (
                b_ov["normalized_sha256"] != p_ov["normalized_sha256"]
                or _overlay_meta_tuple(b_ov) != _overlay_meta_tuple(p_ov)
            ):
                exec_diffs[key] = {
                    "change": "modified",
                    "base_sha256": b_ov["normalized_sha256"],
                    "patched_sha256": p_ov["normalized_sha256"],
                    "meta_changed": _overlay_meta_tuple(b_ov) != _overlay_meta_tuple(p_ov),
                }

    base_fs = base["nitrofs"]
    patched_fs = patched["nitrofs"]
    added_files = sorted(set(patched_fs) - set(base_fs))
    removed_files = sorted(set(base_fs) - set(patched_fs))
    modified_files: list[str] = []
    repacked_only_files: list[str] = []
    unchanged_files = 0
    for path in sorted(set(base_fs) & set(patched_fs)):
        if base_fs[path]["sha256"] != patched_fs[path]["sha256"]:
            modified_files.append(path)
        elif base_fs[path]["offset"] != patched_fs[path]["offset"]:
            repacked_only_files.append(path)
        else:
            unchanged_files += 1

    limit_errors: list[str] = []
    limits = compat.get("resource_limits") or {}
    max_files = limits.get("max_nitrofs_files")
    if isinstance(max_files, int) and len(patched_fs) > max_files:
        limit_errors.append(
            f"NitroFS file count {len(patched_fs)} exceeds declared limit {max_files}"
        )

    unrecognized_exec: list[str] = []
    expected_exec = compat.get("expected_executable_sha256") or {}
    mode = compat.get("mode", "data-only")

    if not exec_diffs:
        has_data_changes = bool(added_files or removed_files or modified_files)
        classification = "data-only" if has_data_changes else "unchanged"
        compatible = not limit_errors
        reason = None if compatible else "; ".join(limit_errors)
    else:
        if mode == "data-only" or not compat.get("allow_executable_changes", False):
            classification = "executable-modified"
            unrecognized_exec = sorted(exec_diffs)
            compatible = False
            reason = (
                "unrecognized executable modifications detected in "
                + ", ".join(unrecognized_exec)
                + "; data-only mode refuses silent fallback and requires a versioned compatibility package"
            )
        else:
            for key, diff in sorted(exec_diffs.items()):
                want = expected_exec.get(key)
                actual = diff.get("patched_sha256")
                if want is None or actual != want:
                    unrecognized_exec.append(key)
            if unrecognized_exec:
                classification = "executable-modified"
                compatible = False
                reason = (
                    "unrecognized or mismatched executable modifications not covered by "
                    f"compatibility package {compat.get('id')}@{compat.get('version')}: "
                    + ", ".join(unrecognized_exec)
                    + "; refusing silent fallback"
                )
            elif limit_errors:
                classification = "compat-package-verified"
                compatible = False
                reason = "; ".join(limit_errors)
            else:
                classification = "compat-package-verified"
                compatible = True
                reason = None

    return {
        "classification": classification,
        "compatible": compatible,
        "reason": reason,
        "base_rom_sha256": sha256_bytes(base_rom),
        "patched_rom_sha256": sha256_bytes(patched_rom),
        "compatibility_package": {
            "id": compat.get("id"),
            "version": compat.get("version"),
            "mode": mode,
        },
        "executable_changes": exec_diffs,
        "unrecognized_executable_changes": unrecognized_exec,
        "resource_limit_errors": limit_errors,
        "nitrofs_summary": {
            "base_file_count": len(base_fs),
            "patched_file_count": len(patched_fs),
            "added": added_files,
            "removed": removed_files,
            "modified": modified_files,
            "repacked_only_count": len(repacked_only_files),
            "unchanged_count": unchanged_files,
        },
    }
