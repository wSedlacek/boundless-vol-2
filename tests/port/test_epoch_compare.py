from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/port/melonref'))
from compare_epochs import epoch_map, compare_mapped


def entry(frame, bright=0):
    return {'frame': frame, 'display': 0x11f10, 'bright': bright}


def picture(value):
    return [[(value, value, value)], [(value, value, value)]]


class EpochComparisonTests(unittest.TestCase):
    def test_observed_loading_frame_changes_offset_without_pixel_search(self):
        native = {10: entry(100), 11: entry(101), 12: entry(102), 13: entry(103)}
        reference = {10: entry(200), 11: entry(201), 12: entry(203), 13: entry(204)}
        mapped, anchors, checked = epoch_map(native, reference, 100, 4)
        self.assertEqual(mapped, [200, 201, 203, 204])
        self.assertEqual([a['input_tick'] for a in anchors], [10, 12])
        self.assertEqual(checked, 4)

    def test_missing_native_image_is_not_excused_by_matching_input_clocks(self):
        native = {1: entry(10), 2: entry(11), 3: entry(12)}
        reference = {1: entry(20), 2: entry(21), 3: entry(22)}
        mapped, _, _ = epoch_map(native, reference, 10, 3)
        failures, skipped = compare_mapped([picture(0), picture(0), picture(10)],
                                           [picture(0), picture(5), picture(10)], mapped, 20, 1, 1)
        self.assertEqual([f['native_frame'] for f in failures], [1])
        self.assertEqual(skipped, [])

    def test_loading_interval_cannot_skip_a_distinct_reference_image(self):
        port = [picture(0), picture(10)]
        failures, skipped = compare_mapped(port, [picture(0), picture(5), picture(10)], [20, 22], 20, 1, 1)
        self.assertEqual(failures, [])
        self.assertEqual([s['reference_frame'] for s in skipped], [21])
        failures, skipped = compare_mapped(port, [picture(0), picture(0), picture(10)], [20, 22], 20, 1, 1)
        self.assertEqual((failures, skipped), ([], []))

    def test_disagreeing_registers_are_a_failure_before_pixel_comparison(self):
        with self.assertRaisesRegex(ValueError, 'differs in bright'):
            epoch_map({1: entry(10), 2: entry(11)}, {1: entry(20), 2: entry(21, 16)}, 10, 2)

    def test_missing_and_accelerated_clocks_are_not_extrapolated(self):
        native = {1: entry(10), 2: entry(11)}
        reference = {1: entry(20), 2: entry(21)}
        with self.assertRaisesRegex(ValueError, 'complete requested'):
            epoch_map(native, reference, 10, 3)
        with self.assertRaisesRegex(ValueError, 'advance'):
            epoch_map({1: entry(10), 2: entry(10)}, reference, 10, 1)
        with self.assertRaisesRegex(ValueError, 'consecutive'):
            epoch_map({1: entry(10), 3: entry(12)}, {1: entry(20), 3: entry(22)}, 10, 2)

    def test_ambiguous_multiframe_stalls_are_refused(self):
        with self.assertRaisesRegex(ValueError, 'finer observations'):
            epoch_map({1: entry(10), 2: entry(12)}, {1: entry(20), 2: entry(23)}, 10, 3)
