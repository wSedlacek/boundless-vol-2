from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / 'patches/pokebw2/0004-wide-title-intro-and-hd-fmv.patch'
EXPAND = ROOT / 'patches/pokebw2/0004-wide-title-intro-and-hd-fmv.patch'
PERIOD = ROOT / 'patches/pokebw2/0004-wide-title-intro-and-hd-fmv.patch'
REPAIR = ROOT / 'patches/port/0008-resident-3ds-runtime-and-threading.patch'
PREPARE = ROOT / 'tools/port/prepare_project.py'
HEADER = ROOT / 'patches/pokebw2/0003-wide-layout-header-and-options-menu.patch'


class TitleWideTests(unittest.TestCase):
    def test_both_engines(self):
        p = PATCH.read_text()
        self.assertIn('sTitleWideMain', p)
        self.assertIn('sTitleWideSub', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_MAIN, sTitleWideMain)', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_SUB, sTitleWideSub)', p)

    def test_main_fills_all_bgs(self):
        p = EXPAND.read_text()
        self.assertIn('WIDE_BG(0) | WIDE_BG(1) | WIDE_BG(2) | WIDE_BG(3)', p)

    def test_logo_period_uses_wide_show(self):
        p = PERIOD.read_text()
        h = HEADER.read_text()
        self.assertIn('+    WIDE_SHOW(WIDE_BG(2), 0, 192, 0, 256, 0),', p)
        self.assertIn('+    WIDE_FILL(WIDE_BG(1) | WIDE_BG(3), 0, 192, -32, 0, 0),', p)
        self.assertIn('+    WIDE_MOVE(WIDE_BG(1) | WIDE_BG(3), 0, 192, 0, 256, 0),', p)
        self.assertIn('#define WIDE_SHOW', h)
        self.assertIn('NITRO_WIDE_SHOW', h)
        # Do not reintroduce smear-causing WidePictures / VRAM-display row extend.
        self.assertNotIn('WidePictures', p)
        self.assertNotIn('edge-extend', p)

    def test_prepare_wires_period_and_presentation_contract(self):
        prep = PREPARE.read_text()
        self.assertIn("patches/pokebw2/0004-wide-title-intro-and-hd-fmv.patch", prep)
        self.assertIn("patches/port/0008-resident-3ds-runtime-and-threading.patch", prep)
        self.assertTrue(REPAIR.is_file())
        self.assertLess(
            prep.index("patches/pokebw2/0003-wide-layout-header-and-options-menu.patch"),
            prep.index("patches/pokebw2/0004-wide-title-intro-and-hd-fmv.patch"),
        )
        self.assertLess(
            prep.index("patches/pokebw2/0004-wide-title-intro-and-hd-fmv.patch"),
            prep.index("patches/port/0005-widescreen-layout-and-wideart.patch"),
        )

    def test_wide_show_defined_in_layout_header(self):
        self.assertIn('#define WIDE_SHOW', HEADER.read_text())
