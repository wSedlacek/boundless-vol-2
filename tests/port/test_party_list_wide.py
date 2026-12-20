from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
HEADER = ROOT / 'patches/pokebw2/0003-wide-layout-header-and-options-menu.patch'
PARTY = ROOT / 'patches/pokebw2/0008-wide-party-bag-summary-and-box.patch'


class PartyListWideTests(unittest.TestCase):
    def test_wide_layout_helpers_expose_move_fill_objs(self):
        header = HEADER.read_text()
        self.assertIn('WIDE_MOVE', header)
        self.assertIn('WIDE_FILL', header)
        self.assertIn('WIDE_OBJS', header)
        self.assertIn('WIDE_LAYOUT', header)
        self.assertIn('NitroPort_WideScreenParts', header)

    def test_party_list_anchors_panels_to_wide_edges(self):
        patch = PARTY.read_text()
        self.assertIn('sPartyListWideLayout', patch)
        self.assertIn('WIDE_FILL(WIDE_BG(3)', patch)
        self.assertIn('WIDE_MOVE(WIDE_BG(1) | WIDE_BG(2)', patch)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_MAIN, sPartyListWideLayout)', patch)
        self.assertIn('WIDE_LAYOUT_NONE(WIDE_ENGINE_MAIN)', patch)
        self.assertIn('sPartyListWideSub', patch)
        self.assertIn('WIDE_SHOW(WIDE_BG(3), 0, 256, 0, 256, 0)', patch)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_SUB, sPartyListWideSub)', patch)
        self.assertIn('WIDE_LAYOUT_NONE(WIDE_ENGINE_SUB)', patch)

    def test_pokemon_select_sub_screen_fills_wide_margins(self):
        patch = PARTY.read_text()
        self.assertIn('sPokemonSelectWideSub', patch)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_SUB, sPokemonSelectWideSub)', patch)
        self.assertIn('WIDE_LAYOUT_NONE(WIDE_ENGINE_SUB)', patch)
