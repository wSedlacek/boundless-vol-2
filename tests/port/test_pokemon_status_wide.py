from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
STATUS = ROOT / 'patches/pokebw2/0008-wide-party-bag-summary-and-box.patch'


class PokemonStatusWideTests(unittest.TestCase):
    def test_status_layouts_both_engines_and_3d(self):
        patch = STATUS.read_text()
        self.assertIn('sStatusWideLower', patch)
        self.assertIn('sStatusWideUpper', patch)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_MAIN, sStatusWideLower)', patch)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_SUB, sStatusWideUpper)', patch)
        self.assertIn('WIDE_LAYOUT_NONE(WIDE_ENGINE_MAIN)', patch)
        self.assertIn('WIDE_LAYOUT_NONE(WIDE_ENGINE_SUB)', patch)
        self.assertIn('WIDE_SHIFT3D(0)', patch)
        self.assertIn('WIDE_MOVE(WIDE_BG(0) | WIDE_BG(1) | WIDE_BG(2) | WIDE_BG(3)', patch)
