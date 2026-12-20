from pathlib import Path
import unittest
ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / 'patches/pokebw2/0009-wide-pokedex.patch'
class PokedexListWideTests(unittest.TestCase):
    def test_both_engines(self):
        p = PATCH.read_text()
        self.assertIn('sPokedexListWideMain', p)
        self.assertIn('sPokedexListWideSub', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_MAIN, sPokedexListWideMain)', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_SUB, sPokedexListWideSub)', p)
