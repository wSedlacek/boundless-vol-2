from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
MAIN = ROOT / '3ds_port/game/resident/main_3ds.c'


class StereoRemasterTests(unittest.TestCase):
    def test_remaster_stereo_option_surface(self):
        p = MAIN.read_text()
        self.assertIn('stereo on/off', p)
        self.assertIn('sCompose.stereo', p)
        self.assertIn('strcmp(name, "stereo")', p)
