from pathlib import Path
import unittest
ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / 'patches/pokebw2/0010-wide-trainer-card-map-and-offline-apps.patch'
class TrainerCardWideTests(unittest.TestCase):
    def test_both_engines(self):
        p = PATCH.read_text()
        self.assertIn('sTrainerCardWideUpper', p)
        self.assertIn('sTrainerCardWideLower', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_MAIN, sTrainerCardWideUpper)', p)
        self.assertIn('WIDE_LAYOUT(WIDE_ENGINE_SUB, sTrainerCardWideLower)', p)
