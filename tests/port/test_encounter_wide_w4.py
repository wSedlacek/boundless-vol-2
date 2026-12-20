from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
FIELD = ROOT / 'patches/pokebw2/0006-wide-encounters-transitions-and-cutins.patch'
EDGE = ROOT / 'patches/pokebw2/0006-wide-encounters-transitions-and-cutins.patch'
OVERLAYS = ROOT / 'patches/port/0005-widescreen-layout-and-wideart.patch'
OPENING = ROOT / 'patches/port/0005-widescreen-layout-and-wideart.patch'


class EncounterWideW4Tests(unittest.TestCase):
    def test_field_effect_marked(self):
        p = FIELD.read_text()
        self.assertIn('NitroPort_SetFieldEffect(TRUE)', p)
        self.assertIn('NitroPort_SetFieldEffect(FALSE)', p)

    def test_capture_grid_owns_the_entire_width(self):
        p = EDGE.read_text()
        self.assertEqual(p.count('BeginCaptureEffect();'), 2)
        self.assertIn('NitroPort_SetCaptureWide(NitroPort_WideScreenExtra() > 0);', p)
        self.assertNotIn('repeat the capture', p)

    def test_bw2_overlay_aliases(self):
        p = OVERLAYS.read_text()
        self.assertIn('NitroPort_FieldOverlayLoaded', p)
        self.assertIn('NitroPort_BattleOverlayLoaded', p)
        self.assertIn('ov036', p)
        self.assertIn('ov168', p)

    def test_opening_wide_pictures(self):
        p = OPENING.read_text()
        self.assertIn('ov264', p)
        self.assertIn('ov265', p)
