from pathlib import Path
import unittest
ROOT = Path(__file__).resolve().parents[2]
DETAIL = ROOT / 'patches/pokebw2/0009-wide-pokedex.patch'
HABITAT = ROOT / 'patches/pokebw2/0009-wide-pokedex.patch'
class PokedexDetailWideTests(unittest.TestCase):
    def test_detail_both_engines_and_3d(self):
        p = DETAIL.read_text()
        self.assertIn('sPokedexDetailWideMain', p)
        self.assertIn('sPokedexDetailWideSub', p)
        self.assertIn('WIDE_SHIFT3D(0)', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_MAIN, sPokedexDetailWideMain)', p)
    def test_habitat_both_engines(self):
        p = HABITAT.read_text()
        self.assertIn('sPokedexHabitatWideMain', p)
        self.assertIn('sPokedexHabitatWideSub', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_SUB, sPokedexHabitatWideSub)', p)
