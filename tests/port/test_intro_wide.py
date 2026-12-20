from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / 'patches/pokebw2/0004-wide-title-intro-and-hd-fmv.patch'
PREPARE = ROOT / 'tools/port/prepare_project.py'


class IntroWideTests(unittest.TestCase):
    def test_main_midcolumn_fill_both_margins(self):
        p = PATCH.read_text()
        self.assertIn('sIntroWideMain', p)
        self.assertIn('WIDE_SHOW(WIDE_BG(2), 0, 256, 0, 256, 0)', p)
        self.assertIn('WIDE_FILL(WIDE_BG(3), 0, 192, -32, 0, 128)', p)
        self.assertIn('WIDE_FILL(WIDE_BG(3), 0, 192, 256, 288, 128)', p)
        self.assertIn('WIDE_MOVE(WIDE_BG(3), 0, 192, 0, 256, 0)', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_MAIN, sIntroWideMain)', p)
        self.assertIn('WIDE_LAYOUT_NONE(WIDE_ENGINE_SUB)', p)
        self.assertNotIn('sIntroWideSub', p)

    def test_init_free_and_named_paths(self):
        p = PATCH.read_text()
        self.assertEqual(p.count('WIDE_LAYOUT(WIDE_ENGINE_MAIN, sIntroWideMain)'), 2)
        self.assertIn('IntroBG_Free', p)

    def test_wired_in_prepare(self):
        text = PREPARE.read_text()
        self.assertIn("patches/pokebw2/0004-wide-title-intro-and-hd-fmv.patch", text)
        self.assertLess(text.index("patches/pokebw2/0002-game-core-runtime-save-and-qol.patch"),
                        text.index("patches/pokebw2/0004-wide-title-intro-and-hd-fmv.patch"))
