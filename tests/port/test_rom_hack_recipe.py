"""Host unit tests for the ROM-hack recipe pipeline (ARCHITECTURE §6.10.1–6.10.2)."""

from __future__ import annotations

import json
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path[:0] = [str(ROOT), str(ROOT / "tools" / "port")]

from cia_inputs import (
    RecipeStageError,
    RecipeValidationError,
    _bps_encode_vlq,
    analyze_nds_compatibility,
    apply_bps,
    create_bps_patch,
    decompress_blz,
    execute_patch_chain,
    load_recipe,
    sha256_bytes,
    sha256_file,
    validate_recipe_data,
)


def _align(value: int, step: int = 16) -> int:
    return (value + step - 1) // step * step


def _make_blz_compressed(uncompressed: bytes) -> bytes:
    """Create a valid Nintendo DS BLZ payload for synthetic test bytes (all literals + backrefs)."""
    # Simple valid BLZ stream: encode `uncompressed` backwards in groups of 8 literals
    # (plus a backreference when a repeating 4-byte run appears) with a valid 8-byte footer.
    # For testing decompression normalization cleanly, encode all bytes backwards as 0-flag literal chunks
    # except emit one real backreference if the last 8 bytes repeat.
    n = len(uncompressed)
    # Build compressed stream in reverse order (appended backwards, then reversed).
    rev_stream = bytearray()
    pos = n
    # Emit a real backreference if there is a 6-byte repeat near the end.
    while pos > 0:
        flag = 0
        chunk = bytearray()
        for bit in range(8):
            if pos <= 0:
                break
            # Try a simple 4-byte backreference at disp=4 (length=4 => nib=1, disp-3=1).
            if pos >= 4 and pos + 4 <= n and uncompressed[pos - 4:pos] == uncompressed[pos:pos + 4]:
                flag |= 0x80 >> bit
                length = 4
                disp = 4
                b1 = ((length - 3) << 4) | (((disp - 3) >> 8) & 0xF)
                b2 = (disp - 3) & 0xFF
                chunk.append(b1)
                chunk.append(b2)
                pos -= 4
            else:
                pos -= 1
                chunk.append(uncompressed[pos])
        rev_stream.append(flag)
        rev_stream.extend(chunk)
    stream_bytes = bytes(reversed(rev_stream))
    # Pad stream to 4-byte alignment using 0xFF bytes between stream and footer (header_len = 8 + pad).
    pad = (-len(stream_bytes)) % 4
    header_len = 8 + pad
    total_compressed = len(stream_bytes) + header_len
    extra_len = n - total_compressed
    if extra_len <= 0:
        raise ValueError("synthetic payload too small to compress smaller than uncompressed")
    footer = struct.pack("<II", (header_len << 24) | total_compressed, extra_len)
    return stream_bytes + (b"\xff" * pad) + footer


def _build_synthetic_nds(
    *,
    game_code: bytes = b"IREO",
    arm9: bytes = b"ARM9_BASE_CODE_" * 16,
    arm7: bytes = b"ARM7_BASE_CODE_" * 8,
    arm9_entry: int = 0x02000800,
    arm9_ram: int = 0x02000000,
    arm7_entry: int = 0x02380000,
    arm7_ram: int = 0x02380000,
    overlays9: list[tuple[int, bytes, int, bool]] | None = None,
    overlays7: list[tuple[int, bytes, int, bool]] | None = None,
    nitrofs: dict[str, bytes] | None = None,
    extra_padding_before_fs: int = 0,
) -> bytes:
    """Build a minimal, structurally valid synthetic NDS ROM (zero Nintendo data)."""
    overlays9 = overlays9 if overlays9 is not None else [(0, b"OV9_ZERO_CODE_" * 8, 0x02180000, False)]
    overlays7 = overlays7 if overlays7 is not None else []
    nitrofs = nitrofs if nitrofs is not None else {
        "a/0/1": b"ENCOUNTER_TABLE_V1",
        "a/1/5": b"TRAINER_DATA_V1",
    }

    # Build directory tree for FNT (supports flat or nested paths like a/0/1).
    first_fs_fid = len(overlays9) + len(overlays7)
    root_dir: dict = {"dirs": {}, "files": []}
    for path in sorted(nitrofs):
        parts = path.split("/")
        node = root_dir
        for folder in parts[:-1]:
            node = node["dirs"].setdefault(folder, {"dirs": {}, "files": []})
        node["files"].append((parts[-1], path))

    # Assign directory IDs breadth-first starting at 0xF000.
    dir_nodes: list[dict] = []
    dir_ids: dict[int, int] = {}

    def register_dirs(node: dict) -> int:
        did = 0xF000 + len(dir_nodes)
        dir_nodes.append(node)
        dir_ids[id(node)] = did
        for name in sorted(node["dirs"]):
            register_dirs(node["dirs"][name])
        return did

    register_dirs(root_dir)
    dir_count = len(dir_nodes)

    # Assign file IDs in directory order and encode FNT subtables.
    fnt_table = bytearray(dir_count * 8)
    fnt_subtables = bytearray()
    fat_payloads: list[bytes] = []

    # Reserve FAT slots for overlays first.
    ov9_entries = bytearray()
    for ov_id, payload, ram_addr, is_blz in overlays9:
        fid = len(fat_payloads)
        fat_payloads.append(payload)
        ram_size = len(decompress_blz(payload)) if is_blz else len(payload)
        flags = (0x01000000 | len(payload)) if is_blz else 0
        ov9_entries += struct.pack("<8I", ov_id, ram_addr, ram_size, 0x100, 0, 0, fid, flags)

    ov7_entries = bytearray()
    for ov_id, payload, ram_addr, is_blz in overlays7:
        fid = len(fat_payloads)
        fat_payloads.append(payload)
        ram_size = len(decompress_blz(payload)) if is_blz else len(payload)
        flags = (0x01000000 | len(payload)) if is_blz else 0
        ov7_entries += struct.pack("<8I", ov_id, ram_addr, ram_size, 0x40, 0, 0, fid, flags)

    assert len(fat_payloads) == first_fs_fid

    for idx, node in enumerate(dir_nodes):
        sub_off = dir_count * 8 + len(fnt_subtables)
        first_id = len(fat_payloads)
        struct.pack_into("<IHH", fnt_table, idx * 8, sub_off, first_id, dir_count if idx == 0 else 0xF000)
        for fname, full_path in sorted(node["files"]):
            raw_name = fname.encode("latin1")
            fnt_subtables.append(len(raw_name))
            fnt_subtables.extend(raw_name)
            fat_payloads.append(nitrofs[full_path])
        for dname in sorted(node["dirs"]):
            raw_name = dname.encode("latin1")
            fnt_subtables.append(0x80 | len(raw_name))
            fnt_subtables.extend(raw_name)
            fnt_subtables.extend(struct.pack("<H", dir_ids[id(node["dirs"][dname])]))
        fnt_subtables.append(0)

    fnt = bytes(fnt_table + fnt_subtables)
    fat_size = len(fat_payloads) * 8

    # Layout sections inside the ROM.
    rom = bytearray(0x200)
    rom[0x00:0x0C] = b"SYNTHETICBW2"
    rom[0x0C:0x10] = game_code

    def place(data: bytes) -> tuple[int, int]:
        while len(rom) % 16:
            rom.append(0)
        off = len(rom)
        rom.extend(data)
        return off, len(data)

    arm9_off, arm9_size = place(arm9)
    ov9_off, ov9_size = place(bytes(ov9_entries)) if ov9_entries else (0, 0)
    arm7_off, arm7_size = place(arm7)
    ov7_off, ov7_size = place(bytes(ov7_entries)) if ov7_entries else (0, 0)
    fnt_off, fnt_size = place(fnt)
    fat_off, _ = place(bytes(fat_size))

    if extra_padding_before_fs > 0:
        rom.extend(b"\xAA" * extra_padding_before_fs)

    fat = bytearray()
    for payload in fat_payloads:
        start, size = place(payload)
        fat.extend(struct.pack("<II", start, start + size))
    rom[fat_off:fat_off + len(fat)] = fat

    struct.pack_into("<4I", rom, 0x20, arm9_off, arm9_entry, arm9_ram, arm9_size)
    struct.pack_into("<4I", rom, 0x30, arm7_off, arm7_entry, arm7_ram, arm7_size)
    struct.pack_into("<4I", rom, 0x40, fnt_off, fnt_size, fat_off, fat_size)
    struct.pack_into("<4I", rom, 0x50, ov9_off, ov9_size, ov7_off, ov7_size)
    return bytes(rom)


def _sample_recipe_dict(base_sha: str, patch_path: str, patch_sha: str, out_sha: str, fmt: str = "bps") -> dict:
    return {
        "schema_version": 1,
        "game_id": "black2",
        "variant_id": "test-data-hack-v1",
        "content_version": "1.0.0",
        "unique_id": "0xB2D60",
        "title_id": "000400000B2D6000",
        "product_code": "CTR-H-PBH1",
        "presentation": {
            "title_short": "Test Data Hack",
            "title_long": "Test Data Hack 3DS",
            "publisher": "pokebw-3ds",
            "banner_mode": "3d",
            "kyurem": "black",
        },
        "save": {
            "dir": "sdmc:/3ds/pokebw-3ds/test-data-hack-v1",
            "schema": "bw2-raw-512k",
            "size_bytes": 524288,
        },
        "base_rom": {
            "game": "black2",
            "sha256": base_sha,
        },
        "patches": [
            {
                "id": "stage-1-data",
                "format": fmt,
                "path": patch_path,
                "patch_sha256": patch_sha,
                "input_sha256": base_sha,
                "output_sha256": out_sha,
                "optional": False,
            }
        ],
        "expected_final_sha256": out_sha,
        "compatibility_package": {
            "id": "data-only",
            "version": "1.0.0",
            "mode": "data-only",
            "allow_executable_changes": False,
        },
    }


class RomHackRecipeTests(unittest.TestCase):
    def test_refuses_stock_title_id_product_code_variant_and_save_dir_collisions(self):
        h = "a" * 64
        base = _sample_recipe_dict(h, "p.bps", h, h)
        # Valid recipe passes
        validated = validate_recipe_data(base)
        self.assertEqual(validated["unique_id"], "0xB2D60")
        self.assertEqual(validated["title_id"], "000400000B2D6000")

        # Stock Black 2 UniqueId / Title ID collision
        bad = json.loads(json.dumps(base))
        bad["unique_id"] = "0xB2D51"
        bad["title_id"] = "000400000B2D5100"
        with self.assertRaisesRegex(RecipeValidationError, "collides with stock black2"):
            validate_recipe_data(bad)

        # Stock White 2 UniqueId / Title ID collision
        bad = json.loads(json.dumps(base))
        bad["unique_id"] = "0xB2D52"
        bad["title_id"] = "000400000B2D5200"
        with self.assertRaisesRegex(RecipeValidationError, "collides with stock white2"):
            validate_recipe_data(bad)

        # Stock ProductCode collision
        for code in ("CTR-H-PBW3", "CTR-H-PW23"):
            bad = json.loads(json.dumps(base))
            bad["product_code"] = code
            with self.assertRaisesRegex(RecipeValidationError, "collides with stock"):
                validate_recipe_data(bad)

        # Stock variant_id reuse
        for vid in ("black2", "white2"):
            bad = json.loads(json.dumps(base))
            bad["variant_id"] = vid
            with self.assertRaisesRegex(RecipeValidationError, "cannot reuse stock"):
                validate_recipe_data(bad)

        # Stock / reserved save directory collisions
        for sdir in (
            "sdmc:/3ds/pokebw-3ds/black2-dev",
            "sdmc:/3ds/pokebw-3ds/white2-dev",
            "sdmc:/3ds/pokebw-3ds/000400000B2D5100",
            "sdmc:/3ds/pokebw-3ds/000400000B2D5200",
            "sdmc:/3ds/Black-And-White-2-3DS",
            "sdmc:/3ds/pokebw-3ds/../escape",
        ):
            bad = json.loads(json.dumps(base))
            bad["save"]["dir"] = sdir
            with self.assertRaises(RecipeValidationError):
                validate_recipe_data(bad)

        # Local allocation registry collision
        registry = [{
            "variant_id": "other-hack",
            "unique_id": "0xB2D60",
            "product_code": "CTR-H-POTH",
            "save_dir": "sdmc:/3ds/pokebw-3ds/other-hack",
        }]
        with self.assertRaisesRegex(RecipeValidationError, "other-hack"):
            validate_recipe_data(base, registry=registry)

    def test_bps_all_opcodes_and_integrity_checks(self):
        # Construct a BPS patch exercising SourceRead (0), TargetRead (1), SourceCopy (2), TargetCopy RLE (3).
        source = b"HELLO_WORLD_0123456789"
        # Expected target:
        # 1) SourceRead 6 -> "HELLO_"
        # 2) TargetRead 4 -> "BW2!"
        # 3) SourceCopy from offset 12 len 4 -> "0123"
        # 4) TargetCopy from offset 6 len 8 (overlapping RLE of "BW2!" repeated twice -> "BW2!BW2!")
        expected = b"HELLO_BW2!0123BW2!BW2!"
        body = bytearray(b"BPS1")
        body += _bps_encode_vlq(len(source))
        body += _bps_encode_vlq(len(expected))
        body += _bps_encode_vlq(0)  # metadata size
        body += _bps_encode_vlq(((6 - 1) << 2) | 0)  # SourceRead 6
        body += _bps_encode_vlq(((4 - 1) << 2) | 1) + b"BW2!"  # TargetRead 4
        body += _bps_encode_vlq(((4 - 1) << 2) | 2) + _bps_encode_vlq(12 << 1)  # SourceCopy +12, len 4
        body += _bps_encode_vlq(((4 - 1) << 2) | 3) + _bps_encode_vlq(6 << 1)   # TargetCopy +6, len 4 -> "BW2!"
        # Overlapping RLE: target_rel is now 10; move delta -4 (encoded as (4<<1)|1 = 9) and copy 4 -> "BW2!"
        body += _bps_encode_vlq(((4 - 1) << 2) | 3) + _bps_encode_vlq((4 << 1) | 1)
        body += struct.pack("<II", zlib.crc32(source) & 0xFFFFFFFF, zlib.crc32(expected) & 0xFFFFFFFF)
        body += struct.pack("<I", zlib.crc32(body) & 0xFFFFFFFF)
        patch = bytes(body)

        self.assertEqual(apply_bps(source, patch), expected)

        # Wrong source CRC32 rejected
        with self.assertRaisesRegex(ValueError, "source CRC32 mismatch"):
            apply_bps(b"WRONG_WORLD_0123456789", patch)

        # Corrupt patch byte rejected
        corrupt = bytearray(patch)
        corrupt[10] ^= 0xFF
        with self.assertRaisesRegex(ValueError, "patch CRC32 mismatch"):
            apply_bps(source, bytes(corrupt))

    def test_ordered_multistage_chain_isolation_and_stage_error_reporting(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base_rom = _build_synthetic_nds(nitrofs={"a/0/1": b"DATA_BASE_V0", "a/1/5": b"SCRIPT_V0"})
            mid_rom = _build_synthetic_nds(nitrofs={"a/0/1": b"DATA_HACK_V1", "a/1/5": b"SCRIPT_V0"})
            final_rom = _build_synthetic_nds(nitrofs={"a/0/1": b"DATA_HACK_V1", "a/1/5": b"SCRIPT_V2"})

            base_path = root / "base.nds"
            base_path.write_bytes(base_rom)

            # Use real xdelta3 for stage 1 if installed (mirrors Boundless XDelta -> BPS chain!), else BPS.
            xdelta_bin = shutil.which("xdelta3")
            if xdelta_bin:
                mid_tmp = root / "mid.tmp"
                mid_tmp.write_bytes(mid_rom)
                p1_path = root / "stage1.xdelta"
                subprocess.run(
                    [xdelta_bin, "-e", "-s", str(base_path), str(mid_tmp), str(p1_path)],
                    check=True,
                )
                mid_tmp.unlink()
                p1_fmt = "xdelta"
            else:
                p1_path = root / "stage1.bps"
                p1_path.write_bytes(create_bps_patch(base_rom, mid_rom))
                p1_fmt = "bps"

            p2_path = root / "stage2.bps"
            p2_path.write_bytes(create_bps_patch(mid_rom, final_rom))

            base_sha = sha256_bytes(base_rom)
            mid_sha = sha256_bytes(mid_rom)
            final_sha = sha256_bytes(final_rom)
            p1_sha = sha256_file(p1_path)
            p2_sha = sha256_file(p2_path)

            recipe_dict = _sample_recipe_dict(base_sha, p1_path.name, p1_sha, mid_sha, fmt=p1_fmt)
            recipe_dict["patches"].append({
                "id": "stage-2-optional-encounters",
                "format": "bps",
                "path": p2_path.name,
                "patch_sha256": p2_sha,
                "input_sha256": mid_sha,
                "output_sha256": final_sha,
                "optional": True,
                "requires": ["stage-1-data"],
                "conflicts": [],
            })
            recipe_dict["expected_final_sha256"] = final_sha
            recipe_path = root / "recipe.json"
            recipe_path.write_text(json.dumps(recipe_dict), encoding="utf-8")

            # Happy path with both stages enabled
            recipe = load_recipe(recipe_path, enabled_optional={"stage-2-optional-encounters"})
            result = execute_patch_chain(recipe, base_path)
            self.assertEqual(result["final_rom_sha256"], final_sha)
            self.assertEqual(len(result["stages"]), 2)
            self.assertEqual([s["id"] for s in result["stages"]], ["stage-1-data", "stage-2-optional-encounters"])
            # Inputs remain untouched
            self.assertEqual(sha256_file(base_path), base_sha)
            self.assertEqual(sha256_file(p1_path), p1_sha)
            self.assertEqual(sha256_file(p2_path), p2_sha)

            # Wrong base ROM fails cleanly at stage 'base_rom'
            wrong_base = root / "wrong.nds"
            wrong_base.write_bytes(b"NOT_THE_BASE_ROM" * 64)
            with self.assertRaises(RecipeStageError) as ctx:
                execute_patch_chain(recipe, wrong_base)
            self.assertEqual(ctx.exception.stage_id, "base_rom")

            # Tampered stage 2 patch fails cleanly naming 'stage-2-optional-encounters'
            bad_recipe = json.loads(json.dumps(recipe))
            bad_recipe["active_stages"][1]["patch_sha256"] = "0" * 64
            with self.assertRaises(RecipeStageError) as ctx:
                execute_patch_chain(bad_recipe, base_path)
            self.assertEqual(ctx.exception.stage_id, "stage-2-optional-encounters")

            # Wrong intermediate output hash on stage 1 fails naming 'stage-1-data'
            bad_out_recipe = json.loads(json.dumps(recipe))
            bad_out_recipe["active_stages"][0]["output_sha256"] = "f" * 64
            with self.assertRaises(RecipeStageError) as ctx:
                execute_patch_chain(bad_out_recipe, base_path)
            self.assertEqual(ctx.exception.stage_id, "stage-1-data")
            # Inputs STILL untouched after failure
            self.assertEqual(sha256_file(base_path), base_sha)
            self.assertEqual(sha256_file(p1_path), p1_sha)
            self.assertEqual(sha256_file(p2_path), p2_sha)

    def test_compatibility_analyzer_data_only_repack_blz_and_executable_refusal(self):
        # 1) Base ROM vs data-only NitroFS modification -> compatible
        base_rom = _build_synthetic_nds(nitrofs={"a/0/1": b"ENCOUNTER_V1", "a/1/5": b"TRAINER_V1"})
        data_hack = _build_synthetic_nds(nitrofs={"a/0/1": b"ENCOUNTER_V2_EXPANDED", "a/1/5": b"TRAINER_V1"})
        report = analyze_nds_compatibility(base_rom, data_hack)
        self.assertEqual(report["classification"], "data-only")
        self.assertTrue(report["compatible"])
        self.assertEqual(report["executable_changes"], {})
        self.assertEqual(report["nitrofs_summary"]["modified"], ["a/0/1"])

        # 2) Repacked ROM (different NitroFS file offsets, identical payloads) -> zero executable diff
        repacked = _build_synthetic_nds(
            nitrofs={"a/0/1": b"ENCOUNTER_V1", "a/1/5": b"TRAINER_V1"},
            extra_padding_before_fs=256,
        )
        repack_report = analyze_nds_compatibility(base_rom, repacked)
        self.assertEqual(repack_report["classification"], "unchanged")
        self.assertTrue(repack_report["compatible"])
        self.assertEqual(repack_report["executable_changes"], {})
        self.assertEqual(repack_report["nitrofs_summary"]["repacked_only_count"], 2)

        # 3) BLZ-compressed overlay vs uncompressed overlay with identical decompressed bytes -> zero exec diff
        ov_plain = b"ABCD" * 32  # 128 bytes with repeats so BLZ compresses cleanly
        ov_blz = _make_blz_compressed(ov_plain)
        self.assertEqual(decompress_blz(ov_blz), ov_plain)
        rom_ov_plain = _build_synthetic_nds(overlays9=[(7, ov_plain, 0x02180000, False)])
        rom_ov_blz = _build_synthetic_nds(overlays9=[(7, ov_blz, 0x02180000, True)])
        blz_report = analyze_nds_compatibility(rom_ov_plain, rom_ov_blz)
        self.assertTrue(blz_report["compatible"])
        self.assertEqual(blz_report["executable_changes"], {})

        # 4) ARM9 code change under data-only -> REFUSED (no silent fallback)
        arm9_mod = _build_synthetic_nds(arm9=b"ARM9_HACK_CODE_" * 16)
        arm9_report = analyze_nds_compatibility(base_rom, arm9_mod)
        self.assertEqual(arm9_report["classification"], "executable-modified")
        self.assertFalse(arm9_report["compatible"])
        self.assertEqual(arm9_report["unrecognized_executable_changes"], ["arm9"])

        # 5) ARM7 code change under data-only -> REFUSED
        arm7_mod = _build_synthetic_nds(arm7=b"ARM7_HACK_CODE_" * 8)
        arm7_report = analyze_nds_compatibility(base_rom, arm7_mod)
        self.assertFalse(arm7_report["compatible"])
        self.assertEqual(arm7_report["unrecognized_executable_changes"], ["arm7"])

        # 6) ARM9 overlay modification under data-only -> REFUSED
        ov_mod = _build_synthetic_nds(overlays9=[(0, b"OV9_MODIFIED__" * 8, 0x02180000, False)])
        ov_report = analyze_nds_compatibility(base_rom, ov_mod)
        self.assertFalse(ov_report["compatible"])
        self.assertEqual(ov_report["unrecognized_executable_changes"], ["ov9_0000"])

        # 7) Recognized ARM9 modification with pinned compat-package -> ACCEPTED;
        #    adding an extra unrecognized overlay change STILL REFUSED!
        pinned_pkg = {
            "id": "boundless-compat",
            "version": "0.1.0",
            "mode": "compat-package",
            "allow_executable_changes": True,
            "expected_executable_sha256": {
                "arm9": sha256_bytes(b"ARM9_HACK_CODE_" * 16),
            },
        }
        verified = analyze_nds_compatibility(base_rom, arm9_mod, pinned_pkg)
        self.assertEqual(verified["classification"], "compat-package-verified")
        self.assertTrue(verified["compatible"])

        arm9_plus_unrecognized_ov = _build_synthetic_nds(
            arm9=b"ARM9_HACK_CODE_" * 16,
            overlays9=[(0, b"OV9_SNEAKY____" * 8, 0x02180000, False)],
        )
        partial = analyze_nds_compatibility(base_rom, arm9_plus_unrecognized_ov, pinned_pkg)
        self.assertFalse(partial["compatible"])
        self.assertEqual(partial["unrecognized_executable_changes"], ["ov9_0000"])

    def test_build_cia_cli_recipe_validate_and_analyze_only(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base_rom = _build_synthetic_nds(nitrofs={"a/0/1": b"BASE_TABLE"})
            data_rom = _build_synthetic_nds(nitrofs={"a/0/1": b"HACK_TABLE"})
            code_rom = _build_synthetic_nds(arm9=b"MODIFIED_ARM9__" * 16, nitrofs={"a/0/1": b"HACK_TABLE"})

            base_path = root / "base.nds"
            base_path.write_bytes(base_rom)

            # Data-only recipe succeeds --validate-only and --analyze-only
            data_patch = root / "data.bps"
            data_patch.write_bytes(create_bps_patch(base_rom, data_rom))
            data_recipe = root / "data-recipe.json"
            data_recipe.write_text(
                json.dumps(_sample_recipe_dict(
                    sha256_bytes(base_rom),
                    data_patch.name,
                    sha256_file(data_patch),
                    sha256_bytes(data_rom),
                )),
                encoding="utf-8",
            )
            compat_out = root / "compat-ok.json"

            val_run = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "port" / "build_cia.py"),
                 "--recipe", str(data_recipe), "--validate-only"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(val_run.returncode, 0, val_run.stderr or val_run.stdout)
            self.assertIn("0xB2D60", val_run.stdout)

            an_run = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "port" / "build_cia.py"),
                 "--recipe", str(data_recipe), "--rom", str(base_path),
                 "--analyze-only", "--compat-report", str(compat_out)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(an_run.returncode, 0, an_run.stderr or an_run.stdout)
            self.assertIn("classification=data-only", an_run.stdout)
            report_json = json.loads(compat_out.read_text(encoding="utf-8"))
            self.assertTrue(report_json["compatible"])
            self.assertEqual(report_json["classification"], "data-only")

            # Executable-modifying recipe under data-only FAILS CLOSED and writes diagnostic report
            code_patch = root / "code.bps"
            code_patch.write_bytes(create_bps_patch(base_rom, code_rom))
            code_recipe = root / "code-recipe.json"
            code_recipe.write_text(
                json.dumps(_sample_recipe_dict(
                    sha256_bytes(base_rom),
                    code_patch.name,
                    sha256_file(code_patch),
                    sha256_bytes(code_rom),
                )),
                encoding="utf-8",
            )
            compat_fail = root / "compat-fail.json"
            fail_run = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "port" / "build_cia.py"),
                 "--recipe", str(code_recipe), "--rom", str(base_path),
                 "--analyze-only", "--compat-report", str(compat_fail)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(fail_run.returncode, 0)
            self.assertIn("FAILED (executable-modified)", fail_run.stderr)
            fail_json = json.loads(compat_fail.read_text(encoding="utf-8"))
            self.assertFalse(fail_json["compatible"])
            self.assertEqual(fail_json["unrecognized_executable_changes"], ["arm9"])

    def test_auto_pack_rom_bytes_and_variant_save_dir_wiring(self):
        import build_cia
        from cia_inputs import inspect_pack, sha1_bytes

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            hack_rom = _build_synthetic_nds(
                nitrofs={"a/0/0/2": b"HACKED_TEXT_BANK", "a/0/1/6": b"HACKED_PERSONAL"}
            )
            hack_sha1 = sha1_bytes(hack_rom)
            pak, manifest = build_cia.pack_rom_bytes(
                hack_rom,
                root / "auto",
                build_id="black2-nitrofs-1",
                pak_filename="black2-nitrofs-1.pak",
                rom_sha1=hack_sha1,
            )
            info = inspect_pack(pak, manifest, game="black2", expected_rom_sha1=hack_sha1)
            self.assertEqual(info["files"], 2)
            self.assertEqual(info["rom_sha1"], hack_sha1)

            # Verify save_dir.txt staging and runtime patch support.
            orig_romfs = build_cia.ROMFS
            try:
                build_cia.ROMFS = root / "romfs"
                staged = build_cia.stage_romfs(
                    pak,
                    manifest,
                    game="black2",
                    expected_rom_sha1=hack_sha1,
                    save_dir="sdmc:/3ds/pokebw-3ds/test-hack-v1",
                )
                self.assertEqual(
                    (staged / "save_dir.txt").read_text(encoding="utf-8"),
                    "sdmc:/3ds/pokebw-3ds/test-hack-v1\n",
                )
                self.assertEqual(
                    (staged / "rom_sha1.txt").read_text(encoding="utf-8"),
                    hack_sha1 + "\n",
                )
            finally:
                build_cia.ROMFS = orig_romfs

        pak_patch = (ROOT / "patches/port/0001-build-and-pak-system.patch").read_text(encoding="utf-8")
        fs_patch = (ROOT / "patches/port/0002-nitro-platform-fs-os-options.patch").read_text(encoding="utf-8")
        rt_patch = (ROOT / "patches/port/0008-resident-3ds-runtime-and-threading.patch").read_text(encoding="utf-8")
        self.assertIn('ROMFS_SAVE_DIR_PATH "romfs:/save_dir.txt"', rt_patch)
        self.assertIn('ROMFS_ROM_SHA1_PATH "romfs:/rom_sha1.txt"', rt_patch)
        self.assertIn("ValidVariantSaveDir", rt_patch)
        self.assertIn("NitroPort_SetPakWarmPath", fs_patch)
        self.assertIn("pak_allow_rom_sha1", pak_patch)

    def test_home_menu_art_handles_banner_past_256mib(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sparse_rom = root / "sparse512m.nds"
            banner_off = 0x10000400  # Past 256 MiB boundary
            with sparse_rom.open("wb") as handle:
                hdr = bytearray(0x200)
                struct.pack_into("<I", hdr, 0x68, banner_off)
                handle.write(hdr)
                handle.seek(banner_off)
                banner = bytearray(0x240)
                banner[0x20:0x220] = bytes([0x11] * 0x200)
                struct.pack_into("<16H", banner, 0x220, 0x0000, 0x7FFF, *([0] * 14))
                handle.write(banner)

            out_dir = root / "art"
            run = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "port" / "home_menu_art.py"), str(sparse_rom), str(out_dir)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(run.returncode, 0, run.stderr or run.stdout)
            self.assertTrue((out_dir / "icon.png").is_file())
            self.assertTrue((out_dir / "banner.png").is_file())


if __name__ == "__main__":
    unittest.main()
