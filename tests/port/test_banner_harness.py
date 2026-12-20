"""Tests for tools/port/banner3d/harness.py HOME Menu banner hardware-rule checks."""

from __future__ import annotations

import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "port" / "banner3d"))

import harness  # noqa: E402


class BannerHarnessTests(unittest.TestCase):
    def test_validate_rejects_non_cgfx(self):
        report = harness.validate_cgfx(b"NOPE", source="x")
        self.assertFalse(report.ok)
        self.assertTrue(any(f.code == "magic" for f in report.findings))

    def test_depth_flag_zero_is_error(self):
        # Minimal fake CGFX with one MTOB whose depth flags dword is 0.
        # Layout: CGFX hdr + DATA + one MTOB-sized blob + IMAG.
        data_payload = bytearray(512)
        # Plant an MTOB at offset 64 inside DATA-ish region; harness scans for magic.
        mtob_at = 64
        # type, 'MTOB', rev, name_rel -> name at +12+name_rel
        name = b"bad\0"
        name_rel = 36  # after 36-byte header start of name at mtob+48? easier: put name right after header
        # Header is 36 bytes (i4siiiiiii). Put name at offset 36 (name_rel=24 from field at +12).
        # name field is at m+12, so name_rel = (m+36) - (m+12) = 24
        struct.pack_into(
            "<i4siiiiiii",
            data_payload,
            mtob_at,
            0,
            b"MTOB",
            0,
            24,  # name_rel
            0,
            0,
            0,
            0,
            1,  # tkind
        )
        data_payload[mtob_at + 36 : mtob_at + 36 + len(name)] = name
        # Depth flags at m+36+224+20 = m+280
        struct.pack_into("<i", data_payload, mtob_at + 280, 0)

        # Build a plausible CGFX shell: hdr 0x14, DATA size covering payload, IMAG after.
        data_size = len(data_payload)
        imag = b"IMAG" + struct.pack("<I", 8) + b"\0" * 8
        cgfx = bytearray(0x14 + data_size + len(imag))
        cgfx[0:4] = b"CGFX"
        struct.pack_into("<HHIII", cgfx, 4, 0xFEFF, 0x14, 0x05000000, len(cgfx), 2)
        cgfx[0x14:0x18] = b"DATA"
        struct.pack_into("<I", cgfx, 0x18, data_size)
        cgfx[0x1C : 0x1C + data_size - 8] = data_payload[8:]  # rough — copy full payload after DATA hdr
        # Simpler: place DATA content starting at 0x1C
        cgfx = bytearray()
        hdr = bytearray(0x14)
        hdr[0:4] = b"CGFX"
        # We'll set sizes at the end
        data_body = bytearray(400)
        data_body[0:4] = b"DATA"
        # data size field at +4 of DATA = total DATA block size including magic/size
        mtob_at = 32
        struct.pack_into(
            "<i4siiiiiii",
            data_body,
            mtob_at,
            0,
            b"MTOB",
            0,
            24,
            0,
            0,
            0,
            0,
            1,
        )
        data_body[mtob_at + 36 : mtob_at + 40] = b"bad\0"
        struct.pack_into("<i", data_body, mtob_at + 280, 0)
        data_size = len(data_body)
        struct.pack_into("<I", data_body, 4, data_size)
        imag = b"IMAG" + struct.pack("<I", 8) + (b"\0" * 8)
        total = 0x14 + data_size + len(imag)
        struct.pack_into("<HHIII", hdr, 4, 0xFEFF, 0x14, 0x05000000, total, 2)
        cgfx = bytes(hdr) + bytes(data_body) + imag

        report = harness.validate_cgfx(cgfx, source="synthetic", expect_bw2_counts=False)
        self.assertFalse(report.ok)
        self.assertTrue(any(f.code == "depth_flag_zero" for f in report.findings))

    def test_titledepth_name_is_error(self):
        hdr = bytearray(0x14)
        hdr[0:4] = b"CGFX"
        data_body = bytearray(400)
        data_body[0:4] = b"DATA"
        mtob_at = 32
        name = b"titledepth\0"
        struct.pack_into(
            "<i4siiiiiii",
            data_body,
            mtob_at,
            0,
            b"MTOB",
            0,
            24,
            0,
            0,
            0,
            0,
            1,
        )
        data_body[mtob_at + 36 : mtob_at + 36 + len(name)] = name
        struct.pack_into("<i", data_body, mtob_at + 280, 1)  # valid depth flags
        data_size = len(data_body)
        struct.pack_into("<I", data_body, 4, data_size)
        imag = b"IMAG" + struct.pack("<I", 8) + (b"\0" * 8)
        total = 0x14 + data_size + len(imag)
        struct.pack_into("<HHIII", hdr, 4, 0xFEFF, 0x14, 0x05000000, total, 2)
        cgfx = bytes(hdr) + bytes(data_body) + imag
        report = harness.validate_cgfx(cgfx, source="synthetic", expect_bw2_counts=False)
        self.assertFalse(report.ok)
        self.assertTrue(any(f.code == "titledepth" for f in report.findings))

    def test_azahar_probe_reports_missing_home_menu(self):
        finding = harness.azahar_probe_note()
        self.assertIn(finding.severity, ("warn", "info"))
        self.assertEqual(finding.code, "azahar_probe")

    def test_cli_bnr_from_fixture_build(self):
        # Build a tiny scene via make_banner path if pack exists; otherwise skip.
        pack = Path.home() / "Code/pokebw-3ds/build/cia-variants/boundless-b2-cascade/romfs/black2-nitrofs-1.pak"
        man = Path.home() / "Code/pokebw-3ds/build/cia-variants/boundless-b2-cascade/romfs/manifest.json"
        if not (pack.is_file() and man.is_file()):
            self.skipTest("staged Boundless pack not available")
        cgfx, meta = harness.build_cgfx_from_pack(pack, man, kyurem="black")
        self.assertGreater(meta["cgfx_bytes"], 1000)
        report = harness.validate_cgfx(cgfx, source="built", expect_bw2_counts=True)
        self.assertTrue(report.ok, harness.format_report(report))
        self.assertEqual(report.meshes, harness.EXPECTED_MESHES_BW2)
        self.assertEqual(report.materials, harness.EXPECTED_MATERIALS_BW2)
        self.assertNotIn("titledepth", report.material_names)

    def test_cli_main_help(self):
        import io
        from contextlib import redirect_stdout

        buf = io.StringIO()
        with redirect_stdout(buf), self.assertRaises(SystemExit) as ctx:
            harness.main(["--help"])
        self.assertEqual(ctx.exception.code, 0)
        self.assertIn("hardware-rule", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
