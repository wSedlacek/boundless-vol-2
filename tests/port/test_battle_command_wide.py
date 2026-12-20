from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / 'patches/pokebw2/0007-wide-battle-hud-and-messages.patch'


class BattleCommandWideTests(unittest.TestCase):
    def test_command_move_screens_use_wide_parts(self):
        patch = PATCH.read_text()
        self.assertIn('sBattleInputWideLayout', patch)
        self.assertIn('BattleViewInput_SetWideLayout', patch)
        self.assertIn('BATTLE_VIEW_INPUT_SCREEN_COMMAND', patch)
        self.assertIn('BATTLE_VIEW_INPUT_SCREEN_MOVES', patch)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_SUB, sBattleInputWideLayout)', patch)
        self.assertIn('WIDE_LAYOUT_NONE(WIDE_ENGINE_SUB)', patch)
        self.assertIn('WIDE_MOVE(WIDE_BG(0) | WIDE_BG(1) | WIDE_BG(2) | WIDE_BG(3), 0, 192, 0, 128, -32)', patch)
