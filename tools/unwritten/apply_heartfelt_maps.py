#!/usr/bin/env python3
"""Clean-room, opt-in Heartfelt-Gold Johto map overlay applier for Pokémon Unwritten.

Applies the verified Johto chunks listed in `data/unwritten/heartfelt_johto_maps.json`
from `roms/heartfelt-gold/` into an in-memory `ndspy.rom.NintendoDSRom`:
  1. Gracefully skips (returning `{"applied": 0, "skipped": True}`) if the
     local untracked Heartfelt-Gold upstream checkout is absent, so ROM-free CI
     and clean checkouts never fail.
  2. Builds per-matrix (or per-zone) unified `BTX0` terrain texture banks in
     `a/0/1/4` from Heartfelt-Gold `Area_*.nsbtx` banks — merging secondary
     area textures (with collision-aware `MDL0` rebinding) and any missing
     textures required by unmodified Base BB2 border/GC chunks on the same
     matrix so seamless zone crossings have 0 missing textures.
  3. Updates each target zone's 10-byte `AreaData` records in `a/0/1/3` across
     all 4 seasonal slots (`+0..+3` when `byte 9 == 1`), automatically cloning
     all 4 slots (and repointing `a/0/1/2`) whenever an area ID is shared with
     any unmodified zone.
  4. When `roms/heartfelt_gold_v1.0.15.nds` (or explicit
     `hg_building_models`) is present, injects all non-duplicate HGSS `.bld`
     static town buildings (houses, Pokémon Centers, Marts, Labs, Gyms, Towers,
     Gates, Signs) into cloned per-matrix BW2 `a/2/2/5` (`AB` prop bundles) +
     `a/1/7/4` (prop `BTX0` banks) and appends their 16-byte
     `FieldPropSourceInfo` placements alongside Base BB2's preserved animated
     `sec2` props (doors, windmills, lighthouses, lanterns). Degrades
     gracefully to `preserve_bb2_props` if the HGSS reference ROM is absent.
  5. Converts every manifest chunk via `convert_hgss_chunk()` (with both
     `shift_bmd0_y()` on the 3D `MDL0` and `y_shift_world` on `sec1`), applies
     any audited `preserve_base_tiles` collision overrides, verifies 100%
     texture/palette coverage, and runs `audit_entity_walkability()` failing
     closed on any unacknowledged critical warp/NPC/trigger drift.
  6. Writes updated `a/0/0/8`, `a/0/1/3`, `a/0/1/4` (plus `a/2/2/5`, `a/1/7/4`,
     and `a/0/1/2` when updated) back into `unwritten_base_rom`.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Sequence

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.unwritten.hgss_to_bw2_map import (  # noqa: E402
    BW2_PROP_CAPACITY_PER_CHUNK,
    CHUNK_TILES,
    align_wall_warp_heights,
    allocate_prop_resource_ids,
    append_models_to_prop_bundle,
    apply_base_tile_overrides_to_sec1,
    audit_entity_walkability,
    compute_bmd0_palette_sizes,
    convert_hgss_chunk,
    extract_bmd0_material_bindings,
    extract_btx0_resources,
    filter_new_hgss_blds,
    hgss_bld_to_bw2_prop,
    merge_nitro_tex_set,
    pack_bw2_props,
    pack_bw2_wb_chunk,
    parse_bw2_prop_bundle,
    parse_hgss_bld,
    read_nitro_tex_set,
    rename_bmd0_material_bindings,
    strip_bmd0_tex0,
    unpack_bw2_props,
    unpack_bw2_wb_chunk,
    verify_nsbmd_textures,
    write_nitro_tex_set,
)
from tools.workspace import find_boundless_black2, search_roots  # noqa: E402

DEFAULT_MANIFEST_PATH = ROOT / "data" / "unwritten" / "heartfelt_johto_maps.json"
HG_ROM_NAME = "heartfelt_gold_v1.0.15.nds"
HG_ROM_PATHS = (
    Path("roms") / HG_ROM_NAME,
    Path("build/kanto_reference/heartfelt.nds"),
    Path("build/johto_reference") / HG_ROM_NAME,
)
ZONE_RECORD_SIZE = 48
AREA_RECORD_SIZE = 10
VALID_BUILDING_STRATEGIES = frozenset(
    {"preserve_bb2_props", "inject_hgss_props", "baked"}
)
VALID_ROLES = frozenset({"playable", "border"})


def find_heartfelt_maps() -> Path | None:
    """Use the local checkout first, then the main checkout's shared maps."""
    for root in search_roots(ROOT):
        for rel in ("roms/heartfelt-gold", "build/upstream/heartfelt-gold"):
            path = root / rel
            if (path / "Maps").is_dir():
                return path
    return None


def find_heartfelt_gold_rom(explicit: Path | None = None) -> Path | None:
    """Locate local untracked Heartfelt-Gold v1.0.15 NDS ROM (worktree-aware)."""
    if explicit is not None:
        return explicit if explicit.is_file() else None
    for root in search_roots(ROOT):
        for rel in HG_ROM_PATHS:
            path = root / rel
            if path.is_file():
                return path
    return None


def validate_manifest(manifest: dict[str, Any]) -> list[str]:
    """Validate `data/unwritten/heartfelt_johto_maps.json` schema and return a list of errors."""
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return ["manifest root must be a JSON object"]
    if manifest.get("schema") != 1:
        errors.append(f"expected schema=1, got {manifest.get('schema')!r}")
    chunks = manifest.get("chunks")
    if not isinstance(chunks, list) or not chunks:
        errors.append("manifest.chunks must be a non-empty list")
        return errors

    required_fields = (
        "id",
        "label",
        "bb2_chunk_id",
        "bb2_zone_id",
        "bb2_area_id",
        "bb2_entities_id",
        "chunk_origin",
        "hg_stem",
        "area_nsbtx",
        "y_shift_world",
        "building_strategy",
    )
    seen_chunk_ids: set[int] = set()
    seen_ids: set[str] = set()
    zone_nsbtx_no_matrix: dict[int, str] = {}

    for idx, entry in enumerate(chunks):
        prefix = f"chunks[{idx}]"
        if not isinstance(entry, dict):
            errors.append(f"{prefix}: entry must be an object")
            continue
        for key in required_fields:
            if key not in entry:
                errors.append(f"{prefix}: missing required field {key!r}")
        if any(key not in entry for key in required_fields):
            continue

        slug = entry["id"]
        if not isinstance(slug, str) or not slug:
            errors.append(f"{prefix}: id must be a non-empty string")
        elif slug in seen_ids:
            errors.append(f"{prefix}: duplicate id {slug!r}")
        else:
            seen_ids.add(slug)

        for int_key in ("bb2_chunk_id", "bb2_zone_id", "bb2_area_id", "bb2_entities_id"):
            val = entry[int_key]
            if not isinstance(val, int) or isinstance(val, bool) or val < 0:
                errors.append(f"{prefix}: {int_key} must be a non-negative integer")

        if "bb2_matrix_id" in entry:
            mid = entry["bb2_matrix_id"]
            if not isinstance(mid, int) or isinstance(mid, bool) or mid < 0:
                errors.append(f"{prefix}: bb2_matrix_id must be a non-negative integer")

        if "matrix_cell" in entry:
            cell = entry["matrix_cell"]
            if (
                not isinstance(cell, list)
                or len(cell) != 2
                or not all(isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in cell)
            ):
                errors.append(f"{prefix}: matrix_cell must be [cx, cy] non-negative integers")

        cid = entry["bb2_chunk_id"]
        if isinstance(cid, int):
            if cid in seen_chunk_ids:
                errors.append(f"{prefix}: duplicate bb2_chunk_id {cid}")
            seen_chunk_ids.add(cid)

        origin = entry["chunk_origin"]
        if (
            not isinstance(origin, list)
            or len(origin) != 2
            or not all(isinstance(v, int) and not isinstance(v, bool) for v in origin)
        ):
            errors.append(f"{prefix}: chunk_origin must be [origin_x, origin_z] integers")

        strategy = entry["building_strategy"]
        if strategy not in VALID_BUILDING_STRATEGIES:
            errors.append(
                f"{prefix}: invalid building_strategy {strategy!r} "
                f"(expected one of {sorted(VALID_BUILDING_STRATEGIES)})"
            )

        role = entry.get("role", "playable")
        if role not in VALID_ROLES:
            errors.append(f"{prefix}: invalid role {role!r}")

        if not isinstance(entry["y_shift_world"], (int, float)) or isinstance(
            entry["y_shift_world"], bool
        ):
            errors.append(f"{prefix}: y_shift_world must be numeric")

        for rel_key in ("hg_stem", "area_nsbtx"):
            rel = entry[rel_key]
            if not isinstance(rel, str) or not rel or Path(rel).is_absolute():
                errors.append(f"{prefix}: {rel_key} must be a non-empty relative path")

        # For non-matrix entries, chunks in the same zone share one texture bank directly.
        if "bb2_matrix_id" not in entry:
            zid = entry["bb2_zone_id"]
            nsbtx = entry["area_nsbtx"]
            if isinstance(zid, int) and isinstance(nsbtx, str):
                prev = zone_nsbtx_no_matrix.get(zid)
                if prev is not None and prev != nsbtx:
                    errors.append(
                        f"{prefix}: zone {zid} maps to conflicting area_nsbtx {prev!r} vs {nsbtx!r}"
                    )
                zone_nsbtx_no_matrix[zid] = nsbtx

        ack = entry.get("acknowledged_critical_drifts", [])
        if not isinstance(ack, list):
            errors.append(f"{prefix}: acknowledged_critical_drifts must be a list")

        overrides = entry.get("entity_overrides", {})
        if not isinstance(overrides, dict):
            errors.append(f"{prefix}: entity_overrides must be an object")

        pbt = entry.get("preserve_base_tiles", [])
        if not isinstance(pbt, list) or any(
            not isinstance(pt, list)
            or len(pt) != 2
            or not all(isinstance(v, int) and not isinstance(v, bool) and 0 <= v < CHUNK_TILES for v in pt)
            for pt in pbt
        ):
            errors.append(
                f"{prefix}: preserve_base_tiles must be a list of [local_x, local_z] pairs in 0..31"
            )

    return errors


def _has_rom_file(rom: Any, path: str) -> bool:
    try:
        if hasattr(rom, "getFileByName"):
            rom.getFileByName(path)
            return True
        return rom.filenames.idOf(path) is not None
    except Exception:
        return False


def _read_rom_file(rom: Any, path: str) -> bytes:
    if hasattr(rom, "getFileByName"):
        return bytes(rom.getFileByName(path))
    fid = rom.filenames.idOf(path)
    return bytes(rom.files[fid])


def _write_rom_file(rom: Any, path: str, blob: bytes) -> None:
    if hasattr(rom, "setFileByName"):
        rom.setFileByName(path, blob)
        return
    fid = rom.filenames.idOf(path)
    rom.files[fid] = blob


def _ack_key(item: dict[str, Any]) -> tuple[str, int, int, int]:
    return (
        str(item["kind"]),
        int(item["index"]),
        int(item["local_x"]),
        int(item["local_z"]),
    )


def _extract_any_chunk_bmd0(raw_chunk: bytes) -> bytes | None:
    """Extract section-0 `BMD0` from a BW2 `"WB"`, `"GC"`, `"NG"`, or `"RD"` chunk."""
    if len(raw_chunk) < 16 or raw_chunk[:2] not in (b"WB", b"GC", b"NG", b"RD"):
        return None
    o0, o1 = struct.unpack_from("<II", raw_chunk, 4)
    if 16 <= o0 < o1 <= len(raw_chunk) and raw_chunk[o0 : o0 + 4] == b"BMD0":
        return raw_chunk[o0:o1]
    return None


def _parse_bw2_matrix(raw_matrix: bytes) -> tuple[int, int, list[int], list[int]]:
    has_headers = struct.unpack_from("<I", raw_matrix, 0)[0]
    w, h = struct.unpack_from("<HH", raw_matrix, 4)
    ncell = w * h
    cids = list(struct.unpack_from(f"<{ncell}I", raw_matrix, 8))
    hdrs = (
        list(struct.unpack_from(f"<{ncell}I", raw_matrix, 8 + 4 * ncell))
        if has_headers
        else [0] * ncell
    )
    return w, h, cids, hdrs


def _area_is_seasonal(
    areas: bytes | bytearray,
    aid: int,
    area_to_zones: dict[int, set[int]],
) -> bool:
    """Return True iff `aid` is the spring slot of a 4-slot seasonal AreaData group.

    In BW2 (`AreaData_HasSeasons` / `AL4_AREA_SEASONS_TABLE`), seasonal outdoor
    areas occupy 4 consecutive 10-byte slots (`+0..+3`) with `byte 8 == 0`
    (exterior prop/lighting bank) and `byte 9 == 1`, and slots `+1..+3` are never
    directly referenced as primary area IDs by another zone. Non-seasonal caves
    and interiors either have `byte 8 != 0` (Base BB2 caves: `b8=1, b9=1`, packed
    1 slot apart) or `byte 9 == 0`.
    """
    if (aid + 4) * AREA_RECORD_SIZE > len(areas):
        return False
    off = aid * AREA_RECORD_SIZE
    if areas[off + 8] != 0 or areas[off + 9] != 1:
        return False
    return not any(area_to_zones.get(aid + s) for s in (1, 2, 3))


def apply_heartfelt_johto_maps(
    unwritten_base_rom: Any,
    *,
    heartfelt_dir: Path | None = None,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    hg_rom_path: Path | None = None,
    hg_building_models: Sequence[bytes] | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Overlay verified Heartfelt-Gold Johto chunks and static buildings onto `unwritten_base_rom`.

    Returns a structured telemetry dict. When `heartfelt_dir` is absent, returns
    `{"applied": 0, "skipped": True, ...}` cleanly without touching `unwritten_base_rom`.
    When `heartfelt_gold_v1.0.15.nds` is absent (and `hg_building_models` is not
    provided), degrades gracefully by preserving Base BB2 `sec2` props without
    injecting static `.bld` shells.
    """
    hg_dir = Path(heartfelt_dir) if heartfelt_dir is not None else find_heartfelt_maps()
    if hg_dir is None or not (hg_dir / "Maps").is_dir():
        return {
            "applied": 0,
            "skipped": True,
            "reason": f"Heartfelt Gold maps missing from {hg_dir or 'roms/heartfelt-gold and build/upstream/heartfelt-gold'}",
            "heartfelt_dir": str(hg_dir) if hg_dir else None,
            "manifest": str(manifest_path),
        }

    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    schema_errors = validate_manifest(manifest)
    if schema_errors:
        raise ValueError(
            f"Invalid Heartfelt-Gold manifest {manifest_path}: "
            + "; ".join(schema_errors)
        )

    import ndspy.narc  # type: ignore[import-untyped]

    chunks: list[dict[str, Any]] = manifest["chunks"]

    # Pre-validate all required upstream asset files exist before mutating state.
    for entry in chunks:
        stem = hg_dir / entry["hg_stem"]
        for ext in (".nsbmd", ".per"):
            if not stem.with_suffix(ext).is_file():
                raise FileNotFoundError(
                    f"Missing Heartfelt-Gold asset for {entry['id']}: {stem.with_suffix(ext)}"
                )
        btx_path = hg_dir / entry["area_nsbtx"]
        if not btx_path.is_file():
            raise FileNotFoundError(
                f"Missing Heartfelt-Gold texture bank for {entry['id']}: {btx_path}"
            )

    # Optionally load HGSS exterior building models (`a/0/4/0`) for static town buildings.
    resolved_hg_rom: Path | None = None
    hg_blds_archive: Sequence[bytes] | None = hg_building_models
    if hg_blds_archive is None and any(
        entry["building_strategy"] == "inject_hgss_props" for entry in chunks
    ):
        resolved_hg_rom = find_heartfelt_gold_rom(hg_rom_path)
        if resolved_hg_rom is not None:
            import ndspy.rom  # type: ignore[import-untyped]

            hg_rom = ndspy.rom.NintendoDSRom.fromFile(str(resolved_hg_rom))
            hg_blds_archive = list(ndspy.narc.NARC(hg_rom.getFileByName("a/0/4/0")).files)

    has_matrices_narc = _has_rom_file(unwritten_base_rom, "a/0/0/9")
    has_ext_prop_narcs = _has_rom_file(unwritten_base_rom, "a/2/2/5") and _has_rom_file(unwritten_base_rom, "a/1/7/4")
    has_int_prop_narcs = _has_rom_file(unwritten_base_rom, "a/2/2/6") and _has_rom_file(unwritten_base_rom, "a/1/7/5")

    maps = list(ndspy.narc.NARC(_read_rom_file(unwritten_base_rom, "a/0/0/8")).files)
    mats = (
        list(ndspy.narc.NARC(_read_rom_file(unwritten_base_rom, "a/0/0/9")).files)
        if has_matrices_narc
        else []
    )
    zdata_files = list(ndspy.narc.NARC(_read_rom_file(unwritten_base_rom, "a/0/1/2")).files)
    zdata = bytearray(zdata_files[0])
    areas = bytearray(_read_rom_file(unwritten_base_rom, "a/0/1/3"))
    texs = list(ndspy.narc.NARC(_read_rom_file(unwritten_base_rom, "a/0/1/4")).files)
    ents = list(ndspy.narc.NARC(_read_rom_file(unwritten_base_rom, "a/1/2/6")).files)
    bmdata_ext = (
        list(ndspy.narc.NARC(_read_rom_file(unwritten_base_rom, "a/2/2/5")).files)
        if has_ext_prop_narcs
        else []
    )
    bmtex_ext = (
        list(ndspy.narc.NARC(_read_rom_file(unwritten_base_rom, "a/1/7/4")).files)
        if has_ext_prop_narcs
        else []
    )
    bmdata_int = (
        list(ndspy.narc.NARC(_read_rom_file(unwritten_base_rom, "a/2/2/6")).files)
        if has_int_prop_narcs
        else []
    )
    bmtex_int = (
        list(ndspy.narc.NARC(_read_rom_file(unwritten_base_rom, "a/1/7/5")).files)
        if has_int_prop_narcs
        else []
    )

    zone_count = len(zdata) // ZONE_RECORD_SIZE
    area_to_zones: dict[int, set[int]] = {}
    matrix_to_zones: dict[int, set[int]] = {}
    for zid in range(zone_count):
        aid, mid = struct.unpack_from("<HH", zdata, zid * ZONE_RECORD_SIZE + 2)
        area_to_zones.setdefault(aid, set()).add(zid)
        matrix_to_zones.setdefault(mid, set()).add(zid)

    # Validate manifest zone/area consistency upfront.
    for entry in chunks:
        zid = int(entry["bb2_zone_id"])
        expected_aid = int(entry["bb2_area_id"])
        if zid >= zone_count:
            raise ValueError(f"Zone ID {zid} out of range (zone_count={zone_count})")
        actual_aid = struct.unpack_from("<H", zdata, zid * ZONE_RECORD_SIZE + 2)[0]
        if actual_aid != expected_aid:
            raise ValueError(
                f"Zone {zid} ({entry['id']}) has area_id={actual_aid} in ROM, "
                f"manifest expects {expected_aid}"
            )

    # Group chunks by matrix (when bb2_matrix_id is provided) or by zone (legacy).
    groups: dict[tuple[str, int], list[dict[str, Any]]] = {}
    for entry in chunks:
        if "bb2_matrix_id" in entry:
            gkey = ("matrix", int(entry["bb2_matrix_id"]))
        else:
            gkey = ("zone", int(entry["bb2_zone_id"]))
        groups.setdefault(gkey, []).append(entry)

    # 1. Build per-group BTX0 terrain texture banks and append to a/0/1/4.
    #    Records any collision-renamed (tex_renames, pal_renames) per chunk id.
    appended_textures: dict[str, int] = {}
    raw_btx_cache: dict[str, int] = {}
    zone_target_tex: dict[int, tuple[int, str, int]] = {}
    chunk_tex_renames: dict[int, tuple[dict[str, str], dict[str, str]]] = {}

    for gkey, g_entries in sorted(groups.items()):
        area_counts = Counter(e["area_nsbtx"] for e in g_entries)
        dom_rel = sorted(area_counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        dom_bytes = (hg_dir / dom_rel).read_bytes()
        extract_btx0_resources(dom_bytes)

        manifest_cids = {int(e["bb2_chunk_id"]) for e in g_entries}
        has_secondary_areas = any(e["area_nsbtx"] != dom_rel for e in g_entries)

        # Collect any unmodified chunks on the same matrix that need texture compatibility.
        unmod_chunks: list[tuple[int, int]] = []  # (cid, zid)
        all_matrix_zones: set[int] = {int(e["bb2_zone_id"]) for e in g_entries}
        if gkey[0] == "matrix" and has_matrices_narc and gkey[1] < len(mats):
            _, _, m_cids, m_hdrs = _parse_bw2_matrix(bytes(mats[gkey[1]]))
            seen_u: set[int] = set()
            for cid, hdr_z in zip(m_cids, m_hdrs):
                if cid == 0xFFFFFFFF or cid in manifest_cids or cid in seen_u:
                    continue
                seen_u.add(cid)
                unmod_chunks.append((cid, hdr_z))
            all_matrix_zones.update(matrix_to_zones.get(gkey[1], set()))

        need_unmod_merge = False
        if unmod_chunks:
            for ucid, _ in unmod_chunks:
                ubmd = _extract_any_chunk_bmd0(bytes(maps[ucid]))
                if ubmd is not None and not verify_nsbmd_textures(ubmd, dom_bytes).ok:
                    need_unmod_merge = True
                    break

        if not has_secondary_areas and not need_unmod_merge:
            # Fast path: pure single-area bank, deduplicated by relative path.
            if dom_rel in raw_btx_cache:
                bank_id = raw_btx_cache[dom_rel]
            else:
                bank_id = len(texs)
                texs.append(dom_bytes)
                raw_btx_cache[dom_rel] = bank_id
            bank_label = dom_rel
            appended_textures[bank_label] = bank_id
        else:
            # Merge path: start from dominant Area_*.nsbtx, merge secondary HG chunks
            # (renaming colliding names in their MDL0) + missing unmodified BB2 border textures.
            merged_ts = read_nitro_tex_set(dom_bytes)
            src_ts_cache: dict[str, Any] = {dom_rel: read_nitro_tex_set(dom_bytes)}

            for entry in g_entries:
                rel = entry["area_nsbtx"]
                if rel == dom_rel:
                    continue
                if rel not in src_ts_cache:
                    src_ts_cache[rel] = read_nitro_tex_set((hg_dir / rel).read_bytes())
                src_ts = src_ts_cache[rel]
                raw_bmd = (hg_dir / entry["hg_stem"]).with_suffix(".nsbmd").read_bytes()
                req_t, req_p = extract_bmd0_material_bindings(raw_bmd)
                pal_sizes = compute_bmd0_palette_sizes(raw_bmd, src_ts)
                stem_tag = Path(rel).stem.replace("Area_", "a")
                t_ren, p_ren = merge_nitro_tex_set(
                    merged_ts,
                    src_ts,
                    req_textures=req_t,
                    req_palettes=req_p,
                    pal_byte_sizes=pal_sizes,
                    rename_prefix=stem_tag,
                    allow_rename=True,
                )
                if t_ren or p_ren:
                    chunk_tex_renames[int(entry["bb2_chunk_id"])] = (t_ren, p_ren)

            bb2_ts_cache: dict[int, Any] = {}
            for ucid, uzid in unmod_chunks:
                ubmd = _extract_any_chunk_bmd0(bytes(maps[ucid]))
                if ubmd is None:
                    continue
                if uzid >= zone_count:
                    continue
                uaid = struct.unpack_from("<H", zdata, uzid * ZONE_RECORD_SIZE + 2)[0]
                if uaid * AREA_RECORD_SIZE + AREA_RECORD_SIZE > len(areas):
                    continue
                utex_id = struct.unpack_from("<H", areas, uaid * AREA_RECORD_SIZE + 2)[0]
                if utex_id >= len(texs):
                    continue
                if utex_id not in bb2_ts_cache:
                    bb2_ts_cache[utex_id] = read_nitro_tex_set(bytes(texs[utex_id]))
                u_src_ts = bb2_ts_cache[utex_id]
                req_t, req_p = extract_bmd0_material_bindings(ubmd)
                avail_t = {t[0] for t in merged_ts.textures}
                avail_p = {p[0] for p in merged_ts.palettes}
                miss_t = [t for t in req_t if t not in avail_t]
                miss_p = [p for p in req_p if p not in avail_p]
                if miss_t or miss_p:
                    pal_sizes = compute_bmd0_palette_sizes(ubmd, u_src_ts)
                    merge_nitro_tex_set(
                        merged_ts,
                        u_src_ts,
                        req_textures=miss_t,
                        req_palettes=miss_p,
                        pal_byte_sizes=pal_sizes,
                        allow_rename=False,
                    )

            merged_blob = write_nitro_tex_set(merged_ts)
            bank_id = len(texs)
            texs.append(merged_blob)
            bank_label = (
                f"matrix_{gkey[1]}_merged({Path(dom_rel).stem})"
                if gkey[0] == "matrix"
                else f"zone_{gkey[1]}_merged({Path(dom_rel).stem})"
            )
            appended_textures[bank_label] = bank_id

        # Bind all zones in this matrix/group to the new terrain texture bank.
        for zid in sorted(all_matrix_zones):
            actual_aid = struct.unpack_from("<H", zdata, zid * ZONE_RECORD_SIZE + 2)[0]
            zone_target_tex[zid] = (actual_aid, bank_label, bank_id)

    # 2. Update a/0/1/3 AreaData records (all 4 seasonal slots when byte 9 == 1),
    #    cloning whenever an area is shared with any unmodified zone (or another
    #    modified zone needing a different texture bank).
    area_updates: list[dict[str, Any]] = []
    cloned_areas: list[dict[str, Any]] = []
    clone_cache: dict[tuple[int, int], int] = {}
    zone_final_area: dict[int, tuple[int, int]] = {}  # zid -> (final_aid, season_span)
    zdata_modified = False

    for zid, (orig_aid, bank_label, new_tex_id) in sorted(zone_target_tex.items()):
        season_span = 4 if _area_is_seasonal(areas, orig_aid, area_to_zones) else 1
        users: set[int] = set()
        for s in range(season_span):
            users.update(area_to_zones.get(orig_aid + s, set()))
        shared_with_other = any(
            (other_z not in zone_target_tex)
            or (zone_target_tex[other_z][2] != new_tex_id)
            for other_z in users
        )
        if shared_with_other:
            cache_key = (orig_aid, new_tex_id)
            if cache_key in clone_cache:
                target_aid = clone_cache[cache_key]
            else:
                target_aid = len(areas) // AREA_RECORD_SIZE
                for s in range(season_span):
                    src_aid = orig_aid + s
                    cloned_rec = bytearray(
                        areas[src_aid * AREA_RECORD_SIZE : (src_aid + 1) * AREA_RECORD_SIZE]
                    )
                    struct.pack_into("<H", cloned_rec, 2, new_tex_id)
                    areas.extend(cloned_rec)
                clone_cache[cache_key] = target_aid
                cloned_areas.append(
                    {
                        "source_area_id": orig_aid,
                        "cloned_area_id": target_aid,
                        "season_span": season_span,
                        "zone_id": zid,
                        "texture_bank_id": new_tex_id,
                        "area_nsbtx": bank_label,
                    }
                )
            struct.pack_into("<H", zdata, zid * ZONE_RECORD_SIZE + 2, target_aid)
            zdata_modified = True
            zone_final_area[zid] = (target_aid, season_span)
            area_updates.append(
                {
                    "zone_id": zid,
                    "area_id": target_aid,
                    "season_span": season_span,
                    "cloned_from": orig_aid,
                    "texture_bank_id": new_tex_id,
                    "area_nsbtx": bank_label,
                }
            )
        else:
            for s in range(season_span):
                struct.pack_into("<H", areas, (orig_aid + s) * AREA_RECORD_SIZE + 2, new_tex_id)
            zone_final_area[zid] = (orig_aid, season_span)
            area_updates.append(
                {
                    "zone_id": zid,
                    "area_id": orig_aid,
                    "season_span": season_span,
                    "cloned_from": None,
                    "texture_bank_id": new_tex_id,
                    "area_nsbtx": bank_label,
                }
            )

    # 3. Build per-matrix cloned prop bundles (a/2/2/5 + a/1/7/4 for exterior b8==0;
    #    a/2/2/6 + a/1/7/5 for interior/cave b8!=0) for static HGSS buildings & cave props
    #    when HGSS building models and BW2 prop NARCs are available.
    prop_bundles_cloned: list[dict[str, Any]] = []
    prop_bundle_cache: dict[tuple[bool, int, tuple[int, ...]], tuple[int, dict[int, int], int]] = {}
    chunk_injected_props: dict[int, list[dict[str, Any]]] = {}
    ext_props_modified = False
    int_props_modified = False
    total_buildings_injected = 0

    if hg_blds_archive is not None and (has_ext_prop_narcs or has_int_prop_narcs):
        for gkey, g_entries in sorted(groups.items()):
            inject_entries = [
                e for e in g_entries if e["building_strategy"] == "inject_hgss_props"
            ]
            if not inject_entries:
                continue

            # Collect matrix-global Base BB2 sec2 prop (x, z) coordinates for exact
            # border-straddling deduplication against animated Base BB2 doors/props.
            bb2_global_xz: list[tuple[float, float]] = []
            if gkey[0] == "matrix" and has_matrices_narc and gkey[1] < len(mats):
                mw, mh, m_cids, _ = _parse_bw2_matrix(bytes(mats[gkey[1]]))
                for cy in range(mh):
                    for cx in range(mw):
                        mcid = m_cids[cy * mw + cx]
                        if mcid == 0xFFFFFFFF or bytes(maps[mcid])[:2] != b"WB":
                            continue
                        _, _, bp = unpack_bw2_wb_chunk(bytes(maps[mcid]))
                        for prop in unpack_bw2_props(bp):
                            bb2_global_xz.append(
                                (cx * CHUNK_TILES + prop["x"] / 65536.0, cy * CHUNK_TILES - prop["z"] / 65536.0)
                            )
            else:
                for e in inject_entries:
                    cid = int(e["bb2_chunk_id"])
                    cx, cy = (
                        (int(e["matrix_cell"][0]), int(e["matrix_cell"][1]))
                        if "matrix_cell" in e
                        else (int(e["chunk_origin"][0]) // CHUNK_TILES, int(e["chunk_origin"][1]) // CHUNK_TILES)
                    )
                    _, _, bp = unpack_bw2_wb_chunk(bytes(maps[cid]))
                    for prop in unpack_bw2_props(bp):
                        bb2_global_xz.append(
                            (cx * CHUNK_TILES + prop["x"] / 65536.0, cy * CHUNK_TILES - prop["z"] / 65536.0)
                        )

            # Filter .bld placements per chunk and collect unique HGSS model_ids for this matrix.
            per_chunk_blds: dict[int, list[Any]] = {}
            unique_mids: set[int] = set()
            for e in inject_entries:
                cid = int(e["bb2_chunk_id"])
                bld_path = (hg_dir / e["hg_stem"]).with_suffix(".bld")
                if not bld_path.is_file():
                    continue
                cx, cy = (
                    (int(e["matrix_cell"][0]), int(e["matrix_cell"][1]))
                    if "matrix_cell" in e
                    else (int(e["chunk_origin"][0]) // CHUNK_TILES, int(e["chunk_origin"][1]) // CHUNK_TILES)
                )
                raw_recs = parse_hgss_bld(bld_path.read_bytes())
                filtered = filter_new_hgss_blds(raw_recs, cx, cy, bb2_global_xz)
                if filtered:
                    per_chunk_blds[cid] = filtered
                    for r in filtered:
                        unique_mids.add(r.model_id)

            if not unique_mids:
                continue

            # Determine the original propBundleId & exterior/interior bank for zones in this group.
            group_zones = (
                sorted(matrix_to_zones.get(gkey[1], set()))
                if gkey[0] == "matrix"
                else sorted({int(e["bb2_zone_id"]) for e in g_entries})
            )
            first_aid = zone_final_area[int(inject_entries[0]["bb2_zone_id"])][0]
            is_interior = areas[first_aid * AREA_RECORD_SIZE + 8] != 0
            if is_interior:
                if not has_int_prop_narcs:
                    continue
                bmdata, bmtex = bmdata_int, bmtex_int
                bundle_arc, tex_arc = "a/2/2/6", "a/1/7/5"
            else:
                if not has_ext_prop_narcs:
                    continue
                bmdata, bmtex = bmdata_ext, bmtex_ext
                bundle_arc, tex_arc = "a/2/2/5", "a/1/7/4"

            orig_pb_id = struct.unpack_from("<H", areas, first_aid * AREA_RECORD_SIZE)[0]
            if orig_pb_id >= len(bmdata) or orig_pb_id >= len(bmtex):
                raise ValueError(
                    f"orig propBundleId {orig_pb_id} out of range "
                    f"({bundle_arc}={len(bmdata)}, {tex_arc}={len(bmtex)})"
                )

            sorted_mids = sorted(unique_mids)
            pb_cache_key = (is_interior, orig_pb_id, tuple(sorted_mids))
            cached_pb = prop_bundle_cache.get(pb_cache_key)
            if cached_pb is not None:
                new_pb_id, mid_to_res_id, cloned_report_idx = cached_pb
            else:
                base_bundle = bytes(bmdata[orig_pb_id])
                parsed_bundle = parse_bw2_prop_bundle(base_bundle)
                prop_tex_set = read_nitro_tex_set(bytes(bmtex[orig_pb_id]))

                alloc_ids = allocate_prop_resource_ids(
                    set(parsed_bundle["resource_ids"]), len(sorted_mids)
                )
                mid_to_res_id = dict(zip(sorted_mids, alloc_ids))

                appended_models: list[tuple[int, bytes]] = []
                for hmid, res_id in zip(sorted_mids, alloc_ids):
                    if hmid >= len(hg_blds_archive):
                        raise ValueError(
                            f"HGSS building model_id {hmid} out of range (a/0/4/0 has {len(hg_blds_archive)})"
                        )
                    raw_hg_bmd = bytes(hg_blds_archive[hmid])
                    src_ts = read_nitro_tex_set(raw_hg_bmd)
                    req_t, req_p = extract_bmd0_material_bindings(raw_hg_bmd)
                    pal_sizes = compute_bmd0_palette_sizes(raw_hg_bmd, src_ts)
                    t_ren, p_ren = merge_nitro_tex_set(
                        prop_tex_set,
                        src_ts,
                        req_textures=req_t,
                        req_palettes=req_p,
                        pal_byte_sizes=pal_sizes,
                        rename_prefix=f"b{hmid}",
                        allow_rename=True,
                    )
                    clean_mdl = rename_bmd0_material_bindings(
                        strip_bmd0_tex0(raw_hg_bmd), t_ren, p_ren
                    )
                    appended_models.append((res_id, clean_mdl))

                new_bundle = append_models_to_prop_bundle(base_bundle, appended_models)
                new_prop_tex = write_nitro_tex_set(prop_tex_set)

                # Verify every appended building model has 100% texture/palette coverage.
                for res_id, clean_mdl in appended_models:
                    tv = verify_nsbmd_textures(clean_mdl, new_prop_tex)
                    if not tv.ok:
                        raise ValueError(
                            f"Prop bundle texture verification failed for res_id={res_id} in {gkey}: "
                            f"missing_textures={tv.missing_textures}, missing_palettes={tv.missing_palettes}"
                        )

                if len(bmdata) != len(bmtex):
                    raise ValueError(
                        f"{bundle_arc} ({len(bmdata)}) and {tex_arc} ({len(bmtex)}) lengths diverged"
                    )
                new_pb_id = len(bmdata)
                bmdata.append(new_bundle)
                bmtex.append(new_prop_tex)
                if is_interior:
                    int_props_modified = True
                else:
                    ext_props_modified = True

                cloned_report_idx = len(prop_bundles_cloned)
                prop_bundles_cloned.append(
                    {
                        "group": f"{gkey[0]}_{gkey[1]}",
                        "groups": [f"{gkey[0]}_{gkey[1]}"],
                        "archive": bundle_arc,
                        "tex_archive": tex_arc,
                        "is_interior": is_interior,
                        "source_bundle_id": orig_pb_id,
                        "cloned_bundle_id": new_pb_id,
                        "base_models": parsed_bundle["count"],
                        "added_models": len(sorted_mids),
                        "total_models": parsed_bundle["count"] + len(sorted_mids),
                        "placements_injected": 0,
                        "prop_tex_bytes": len(new_prop_tex),
                        "prop_bundle_bytes": len(new_bundle),
                    }
                )
                prop_bundle_cache[pb_cache_key] = (new_pb_id, mid_to_res_id, cloned_report_idx)

            # Point every zone on this matrix to the cloned propBundleId across all seasonal slots.
            for zid in group_zones:
                if zid in zone_final_area:
                    taid, span = zone_final_area[zid]
                else:
                    taid = struct.unpack_from("<H", zdata, zid * ZONE_RECORD_SIZE + 2)[0]
                    span = 4 if _area_is_seasonal(areas, taid, area_to_zones) else 1
                for s in range(span):
                    struct.pack_into("<H", areas, (taid + s) * AREA_RECORD_SIZE, new_pb_id)

            # Record per-chunk FieldPropSourceInfo placements to append to sec2.
            group_placements = 0
            for e in inject_entries:
                cid = int(e["bb2_chunk_id"])
                recs = per_chunk_blds.get(cid, [])
                if not recs:
                    continue
                y_shift = float(e["y_shift_world"])
                chunk_injected_props[cid] = [
                    hgss_bld_to_bw2_prop(r, mid_to_res_id[r.model_id], y_shift_world=y_shift)
                    for r in recs
                ]
                group_placements += len(recs)
                total_buildings_injected += len(recs)

            pb_rep = prop_bundles_cloned[cloned_report_idx]
            pb_rep["placements_injected"] += group_placements
            gname = f"{gkey[0]}_{gkey[1]}"
            if gname not in pb_rep["groups"]:
                pb_rep["groups"].append(gname)

    # 4. Convert, Y-shift, rebind renamed textures, apply tile overrides, attach
    #    injected building props, verify textures, and audit every manifest chunk.
    chunk_reports: list[dict[str, Any]] = []
    total_critical = 0
    total_warnings = 0

    for entry in chunks:
        cid = int(entry["bb2_chunk_id"])
        zid = int(entry["bb2_zone_id"])
        ent_id = int(entry["bb2_entities_id"])
        if cid >= len(maps):
            raise ValueError(f"Chunk ID {cid} out of range (chunks={len(maps)})")
        if ent_id >= len(ents):
            raise ValueError(f"Entities ID {ent_id} out of range (entities={len(ents)})")

        _, base_sec1, base_props = unpack_bw2_wb_chunk(bytes(maps[cid]))
        strategy = entry["building_strategy"]
        injected_list = chunk_injected_props.get(cid, [])

        if strategy == "baked":
            props_blob = b"\x00\x00\x00\x00"
        elif strategy == "inject_hgss_props" and injected_list:
            combined_props = unpack_bw2_props(base_props) + injected_list
            if len(combined_props) > BW2_PROP_CAPACITY_PER_CHUNK:
                raise ValueError(
                    f"Chunk {entry['id']} (cid={cid}) exceeds BW2 propCapacity1 "
                    f"({len(combined_props)} > {BW2_PROP_CAPACITY_PER_CHUNK})"
                )
            props_blob = pack_bw2_props(combined_props)
        else:
            props_blob = base_props

        stem_path = hg_dir / entry["hg_stem"]
        y_shift = float(entry["y_shift_world"])

        converted = convert_hgss_chunk(
            stem_path,
            nsbtx_path=None,
            y_shift_world=y_shift,
            props=props_blob,
            strip_embedded_tex=True,
            shift_model_y=True,
        )

        model_bmd = converted["nsbmd"]
        if cid in chunk_tex_renames:
            t_ren, p_ren = chunk_tex_renames[cid]
            model_bmd = rename_bmd0_material_bindings(model_bmd, t_ren, p_ren)

        sec1 = converted["sec1"]
        preserve_tiles = [
            (int(pt[0]), int(pt[1])) for pt in entry.get("preserve_base_tiles", [])
        ]
        if preserve_tiles:
            sec1 = apply_base_tile_overrides_to_sec1(sec1, base_sec1, preserve_tiles)

        origin_x, origin_z = int(entry["chunk_origin"][0]), int(entry["chunk_origin"][1])
        sec1 = align_wall_warp_heights(sec1, bytes(ents[ent_id]), origin_x, origin_z)

        wb_chunk = pack_bw2_wb_chunk(
            model_bmd, sec1, props=props_blob, strip_embedded_tex=False
        )

        # Verify 100% texture/palette coverage against the final bound bank in a/0/1/4!
        bound_tex_id = zone_target_tex[zid][2]
        tv = verify_nsbmd_textures(model_bmd, bytes(texs[bound_tex_id]))
        if not tv.ok:
            raise ValueError(
                f"Texture verification failed for {entry['id']} (cid={cid}) against "
                f"a/0/1/4[{bound_tex_id}]: missing_textures={tv.missing_textures}, "
                f"missing_palettes={tv.missing_palettes}"
            )

        audit = audit_entity_walkability(
            sec1,
            base_sec1,
            bytes(ents[ent_id]),
            origin_x,
            origin_z,
        )

        acknowledged = {
            _ack_key(item) for item in entry.get("acknowledged_critical_drifts", [])
        }
        unack_critical = [
            d
            for d in audit.drifts
            if d.severity == "critical"
            and (d.kind, d.index, d.local_x, d.local_z) not in acknowledged
        ]
        if unack_critical:
            details = "; ".join(
                f"{d.kind}[{d.index}]@({d.local_x},{d.local_z}): {d.reason}"
                for d in unack_critical
            )
            raise ValueError(
                f"Unacknowledged critical entity/warp drift on {entry['id']} "
                f"(cid={cid}, zone={zid}): {details}"
            )

        maps[cid] = wb_chunk
        total_critical += len(unack_critical)
        total_warnings += audit.warning_count

        base_prop_cnt = struct.unpack_from("<I", base_props, 0)[0]
        final_prop_cnt = struct.unpack_from("<I", props_blob, 0)[0]
        chunk_reports.append(
            {
                "id": entry["id"],
                "label": entry["label"],
                "role": entry.get("role", "playable"),
                "bb2_chunk_id": cid,
                "bb2_zone_id": zid,
                "bb2_matrix_id": entry.get("bb2_matrix_id"),
                "texture_bank_id": bound_tex_id,
                "y_shift_world": y_shift,
                "building_strategy": strategy,
                "preserved_bb2_props": base_prop_cnt,
                "injected_hgss_blds": len(injected_list),
                "total_props": final_prop_cnt,
                "hg_bld_records": converted["bld_record_count"],
                "wb_chunk_bytes": len(wb_chunk),
                "collision_match_pct": audit.collision_match_pct,
                "median_y_delta": audit.median_y_delta,
                "checked_warps": audit.checked_warps,
                "checked_npcs": audit.checked_npcs,
                "checked_triggers": audit.checked_triggers,
                "checked_bg": audit.checked_bg,
                "critical_drifts": audit.critical_count,
                "warning_drifts": audit.warning_count,
                "textures_ok": True,
            }
        )

    # 5. Write updated archives back into unwritten_base_rom unless dry_run=True.
    if not dry_run:
        def _save_narc(path: str, files: list[bytes]) -> None:
            n = ndspy.narc.NARC()
            n.files = files
            _write_rom_file(unwritten_base_rom, path, n.save())

        _save_narc("a/0/0/8", maps)
        _write_rom_file(unwritten_base_rom, "a/0/1/3", bytes(areas))
        _save_narc("a/0/1/4", texs)
        if zdata_modified:
            _save_narc("a/0/1/2", [bytes(zdata)])
        if ext_props_modified:
            _save_narc("a/2/2/5", bmdata_ext)
            _save_narc("a/1/7/4", bmtex_ext)
        if int_props_modified:
            _save_narc("a/2/2/6", bmdata_int)
            _save_narc("a/1/7/5", bmtex_int)

    return {
        "applied": len(chunk_reports),
        "skipped": False,
        "dry_run": dry_run,
        "heartfelt_dir": str(hg_dir),
        "hg_rom_present": hg_blds_archive is not None,
        "hg_rom_path": str(resolved_hg_rom) if resolved_hg_rom is not None else None,
        "manifest": str(manifest_path),
        "appended_textures": appended_textures,
        "area_updates": area_updates,
        "cloned_areas": cloned_areas,
        "prop_bundles_cloned": prop_bundles_cloned,
        "buildings_injected": total_buildings_injected,
        "total_critical_drifts": total_critical,
        "total_warning_drifts": total_warnings,
        "chunks": chunk_reports,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run full in-memory conversion & audit against Base BB2 ROM with zero on-disk mutation.",
    )
    parser.add_argument("--rom", type=Path, default=None, help="Path to Base BB2 / Vol. 2 ROM.")
    parser.add_argument(
        "--heartfelt-dir",
        type=Path,
        default=None,
        help="Heartfelt Gold directory containing Maps (default: roms/heartfelt-gold).",
    )
    parser.add_argument(
        "--hg-rom",
        type=Path,
        default=None,
        help="Path to Heartfelt-Gold v1.0.15 NDS ROM for static building injection.",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=DEFAULT_MANIFEST_PATH,
        help="Path to heartfelt_johto_maps.json manifest.",
    )
    parser.add_argument("--json", action="store_true", help="Emit full JSON report.")
    args = parser.parse_args(argv)

    if not args.dry_run:
        parser.error(
            "Standalone CLI only supports --dry-run (for live builds, invoke "
            "apply_heartfelt_johto_maps() from build_unwritten_pak.py)."
        )

    rom_path = args.rom or find_boundless_black2()
    if rom_path is None or not rom_path.is_file():
        raise FileNotFoundError("Could not locate boundless_black2.nds (pass --rom PATH)")

    import ndspy.rom  # type: ignore[import-untyped]

    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
    report = apply_heartfelt_johto_maps(
        rom,
        heartfelt_dir=args.heartfelt_dir,
        manifest_path=args.manifest,
        hg_rom_path=args.hg_rom,
        dry_run=True,
    )

    if args.json:
        print(json.dumps(report, indent=2))
        return 0

    if report.get("skipped"):
        print(f"[heartfelt-maps] SKIPPED: {report['reason']}")
        return 0

    print(
        f"[heartfelt-maps] DRY-RUN OK against {rom_path.name}: "
        f"{report['applied']} chunks converted, "
        f"{len(report['appended_textures'])} texture bank(s) appended, "
        f"{len(report['area_updates'])} area record(s) updated "
        f"({len(report['cloned_areas'])} cloned), "
        f"{len(report['prop_bundles_cloned'])} prop bundle(s) cloned, "
        f"{report['buildings_injected']} static buildings injected, "
        f"{report['total_critical_drifts']} critical drifts, "
        f"{report['total_warning_drifts']} warning drifts"
    )
    for rel, bank_id in report["appended_textures"].items():
        print(f"  + a/0/1/4[{bank_id}] <- {rel}")
    for pb in report["prop_bundles_cloned"]:
        grp_lbl = ",".join(pb.get("groups", [pb["group"]]))
        b_arc = pb.get("archive", "a/2/2/5")
        t_arc = pb.get("tex_archive", "a/1/7/4")
        print(
            f"  + {b_arc}[{pb['cloned_bundle_id']}] + {t_arc}[{pb['cloned_bundle_id']}] "
            f"({grp_lbl}, from pb={pb['source_bundle_id']}): "
            f"+{pb['added_models']} models ({pb['total_models']}/127), "
            f"+{pb['placements_injected']} placements, "
            f"tex={pb['prop_tex_bytes']:,}B"
        )
    for au in report["area_updates"]:
        clone_note = (
            f" (cloned from {au['cloned_from']}, span={au['season_span']})"
            if au["cloned_from"] is not None
            else f" (in-place, span={au['season_span']})"
        )
        print(
            f"  * zone {au['zone_id']:4d} -> area {au['area_id']:4d}{clone_note} -> tex {au['texture_bank_id']}"
        )
    for ch in report["chunks"]:
        print(
            f"  - cid={ch['bb2_chunk_id']:4d} [{ch['role']:8s}] {ch['label']:38s} "
            f"y={ch['y_shift_world']:+5.1f} col={ch['collision_match_pct']:5.1f}% "
            f"props={ch['preserved_bb2_props']:2d}+{ch['injected_hgss_blds']:2d}={ch['total_props']:2d} "
            f"warps={ch['checked_warps']} crit={ch['critical_drifts']} warn={ch['warning_drifts']} "
            f"size={ch['wb_chunk_bytes']:,}B"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
