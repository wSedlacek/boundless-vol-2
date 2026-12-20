from pathlib import Path
import unittest
ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / 'patches/pokebw2/0008-wide-party-bag-summary-and-box.patch'
class BoxWideTests(unittest.TestCase):
    def test_both_engines(self):
        p = PATCH.read_text()
        self.assertIn('sBoxWideMain', p)
        self.assertIn('sBoxWideSub', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_MAIN, sBoxWideMain)', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_SUB, sBoxWideSub)', p)
