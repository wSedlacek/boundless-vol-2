from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / 'patches/pokebw2/0007-wide-battle-hud-and-messages.patch'


class BattleHealthBoxesWideTests(unittest.TestCase):
    def test_gauges_move_by_widescreen_extra(self):
        patch = PATCH.read_text()
        self.assertIn('NitroPort_WideScreenExtra', patch)
        self.assertIn('nitro_port_wide.h', patch)
        self.assertIn("x += (index & 1) ? -extra : extra", patch)
        self.assertIn('BattleViewGauge_SetPosition', patch)
        self.assertIn('SDK_PORT_3DS', patch)
