from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
SEARCH = ROOT / 'patches/pokebw2/0009-wide-pokedex.patch'
REG = ROOT / 'patches/pokebw2/0009-wide-pokedex.patch'


class PokedexSearchRegistrationWideTests(unittest.TestCase):
    def test_search_both_engines(self):
        p = SEARCH.read_text()
        self.assertIn('sPokedexSearchWideMain', p)
        self.assertIn('sPokedexSearchWideSub', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_MAIN, sPokedexSearchWideMain)', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_SUB, sPokedexSearchWideSub)', p)
        self.assertIn('WIDE_LAYOUT_NONE(WIDE_ENGINE_MAIN)', p)
        self.assertIn('WIDE_LAYOUT_NONE(WIDE_ENGINE_SUB)', p)

    def test_registration_both_engines(self):
        p = REG.read_text()
        self.assertIn('sPokedexRegistrationWideMain', p)
        self.assertIn('sPokedexRegistrationWideSub', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_MAIN, sPokedexRegistrationWideMain)', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_SUB, sPokedexRegistrationWideSub)', p)
        self.assertIn('WIDE_LAYOUT_NONE(WIDE_ENGINE_MAIN)', p)
        self.assertIn('WIDE_LAYOUT_NONE(WIDE_ENGINE_SUB)', p)
