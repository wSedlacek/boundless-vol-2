from pathlib import Path
import unittest
ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / 'patches/pokebw2/0004-wide-title-intro-and-hd-fmv.patch'
class StartMenuWideTests(unittest.TestCase):
    def test_both_engines(self):
        p = PATCH.read_text()
        self.assertIn('sStartMenuWideMain', p)
        self.assertIn('sStartMenuWideSub', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_MAIN, sStartMenuWideMain)', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_SUB, sStartMenuWideSub)', p)
