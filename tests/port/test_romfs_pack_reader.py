"""Host checks for Feature 13 / Architecture D7 RomFS pack reader wiring."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "patches" / "port" / "0008-resident-3ds-runtime-and-threading.patch"
PREPARE = ROOT / "tools" / "port" / "prepare_project.py"
BUILD_CIA = ROOT / "tools" / "port" / "build_cia.py"


class RomfsPackReaderTests(unittest.TestCase):
    def test_patch_prefers_romfs_then_sd(self):
        text = PATCH.read_text(encoding="utf-8")
        self.assertIn('ROMFS_PAK_PATH      "romfs:/" PAK_FILENAME', text)
        self.assertIn('ROMFS_MANIFEST_PATH "romfs:/manifest.json"', text)
        self.assertIn("romfsInit()", text)
        self.assertIn("static bool ResolvePack(void)", text)
        self.assertIn("fopen(ROMFS_PAK_PATH, \"rb\")", text)
        self.assertIn("fopen(PAK_PATH, \"rb\")", text)
        self.assertIn("NitroPort_Start(sPakPath, sManifestPath, sSavePath)", text)
        self.assertIn("using RomFS data pack", text)
        self.assertIn("using SD data pack", text)
        self.assertIn("in RomFS or in \" DATA_DIR", text)
        # SD remains the development fallback; do not drop DATA_DIR packs.
        self.assertIn("#define PAK_PATH      DATA_DIR \"/\" PAK_FILENAME", text)

    def test_prepare_project_registers_patch(self):
        text = PREPARE.read_text(encoding="utf-8")
        self.assertIn("'patches/port/0008-resident-3ds-runtime-and-threading.patch'", text)
        self.assertLess(
            text.index("'patches/port/0002-nitro-platform-fs-os-options.patch'"),
            text.index("'patches/port/0008-resident-3ds-runtime-and-threading.patch'"),
        )

    def test_build_cia_stages_matching_romfs_names(self):
        text = BUILD_CIA.read_text(encoding="utf-8")
        self.assertIn("ROMFS / 'black2-nitrofs-1.pak'", text)
        self.assertIn('ROMFS / "manifest.json"', text)
        self.assertIn("black2-nitrofs-1.pak", text)


if __name__ == "__main__":
    unittest.main()
