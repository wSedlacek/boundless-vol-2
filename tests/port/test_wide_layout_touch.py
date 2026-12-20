from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
RUNTIME_PATCH = ROOT / 'patches/port/0008-resident-3ds-runtime-and-threading.patch'
WIDE_PATCH = ROOT / 'patches/port/0005-widescreen-layout-and-wideart.patch'


class WideLayoutTouchTests(unittest.TestCase):
    def test_canvas_touch_maps_through_move_parts(self):
        rt = RUNTIME_PATCH.read_text()
        wide = WIDE_PATCH.read_text()
        self.assertIn('NitroPort_WideTouchToDs', wide)
        self.assertIn('NITRO_WIDE_MOVE', wide)
        self.assertIn('NitroPort_EngineAOnTop()', rt)
        self.assertIn('touch.px * 4 / 5', rt)
