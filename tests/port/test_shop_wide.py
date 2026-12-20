from pathlib import Path
import unittest
ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / 'patches/pokebw2/0005-wide-field-menus-dialogue-and-banners.patch'
class ShopWideTests(unittest.TestCase):
    def test_main_engine(self):
        p = PATCH.read_text()
        self.assertIn('sShopWideMain', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_MAIN, sShopWideMain)', p)
        self.assertIn('WIDE_LAYOUT_NONE(WIDE_ENGINE_MAIN)', p)
