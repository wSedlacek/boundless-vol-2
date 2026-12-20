from pathlib import Path
import unittest
ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / 'patches/pokebw2/0003-wide-layout-header-and-options-menu.patch'
class ConfigPanelWideTests(unittest.TestCase):
    def test_both_engines(self):
        p = PATCH.read_text()
        self.assertIn('sConfigWideMain', p)
        self.assertIn('sConfigWideSub', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_MAIN, sConfigWideMain)', p)
