from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
BAG = ROOT / 'patches/pokebw2/0008-wide-party-bag-summary-and-box.patch'


class BagWideTests(unittest.TestCase):
    def test_bag_layouts_both_engines(self):
        patch = BAG.read_text()
        self.assertIn('sBagWideLower', patch)
        self.assertIn('sBagWideUpper', patch)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_MAIN, sBagWideLower)', patch)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_SUB, sBagWideUpper)', patch)
        self.assertIn('WIDE_LAYOUT_NONE(WIDE_ENGINE_MAIN)', patch)
        self.assertIn('WIDE_LAYOUT_NONE(WIDE_ENGINE_SUB)', patch)
        self.assertIn('WIDE_FILL(WIDE_BG(0) | WIDE_BG(1) | WIDE_BG(2) | WIDE_BG(3)', patch)
        self.assertIn('WIDE_OBJS(0, 192, -128, 384, 0)', patch)
