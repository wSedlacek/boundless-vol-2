from pathlib import Path
import unittest
ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / 'patches/pokebw2/0011-wide-facilities-demos-and-tournaments.patch'
class JoinAvenueShopWideTests(unittest.TestCase):
    def test_main_engine(self):
        p = PATCH.read_text()
        self.assertIn('sJoinAvenueShopWideMain', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_MAIN, sJoinAvenueShopWideMain)', p)
        self.assertIn('WIDE_LAYOUT_NONE(WIDE_ENGINE_MAIN)', p)
