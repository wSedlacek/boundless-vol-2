from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
# Outlines are wired through remaster.txt in the resident shell (imported via
# pipeline patches that keep ReadRemasterConfig). Assert the option surface
# still exists in the ezequiel baseline resident entry that patches edit.
MAIN = ROOT / '3ds_port/game/resident/main_3ds.c'


class OutlinesRemasterTests(unittest.TestCase):
    def test_remaster_edges_option_surface(self):
        p = MAIN.read_text()
        self.assertIn('edges on/off/pruned/drawn', p)
        self.assertIn('sCompose.edges', p)
        self.assertIn('strcmp(name, "edges")', p)
        self.assertIn('edges3d', p)
