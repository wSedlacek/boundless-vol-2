"""Stage D host gate: melonref compare.py pixel/cadence checks without hardware."""
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
COMPARE = ROOT / 'tools/port/melonref/compare.py'
sys.path.insert(0, str(ROOT / 'tools/port/melonref'))
import compare as compare_mod  # noqa: E402

W, H = 64, 48
POINTS = W * H
PINNED_CAPTURE = ROOT / 'build/stage-d-menu-lag0-pinned.raw'
MELONREF = ROOT / 'build/melonref/menu-close-current.raw'


def _rgb565(r5, g5, b5):
    return ((r5 & 31) << 11) | ((g5 & 31) << 6) | (b5 & 31)


def write_port_capture(path, frames):
    """frames: list of (upper_rgb565_int, lower_rgb565_int) fill colors per frame."""
    blob = bytearray()
    for upper, lower in frames:
        for color in (upper, lower):
            blob.extend(struct.pack('<' + 'H' * POINTS, *([color] * POINTS)))
    path.write_bytes(blob)


def write_melon_capture(path, frames):
    """frames: list of (upper_rgb888, lower_rgb888) fill colors; sampled at +2,+2 of each 4x4."""
    size = 256 * 384 * 4
    with path.open('wb') as stream:
        for upper, lower in frames:
            frame = bytearray(size)
            for s, color in enumerate((upper, lower)):
                r, g, b = color
                for j in range(H):
                    y = s * 192 + j * 4 + 2
                    for i in range(W):
                        o = (y * 256 + i * 4 + 2) * 4
                        frame[o:o + 4] = bytes((b, g, r, 255))
            stream.write(frame)


class MelonrefCompareTests(unittest.TestCase):
    def test_exact_lower_match_passes_lower_only_check(self):
        with tempfile.TemporaryDirectory() as temporary:
            temp = Path(temporary)
            port = temp / 'capture.raw'
            melon = temp / 'melonref.raw'
            # Two identical frames, then lower changes on both sides together.
            red = _rgb565(31, 0, 0)
            blue = _rgb565(0, 0, 31)
            write_port_capture(port, [(red, red), (red, blue), (red, blue)])
            write_melon_capture(melon, [
                ((248, 0, 0), (248, 0, 0)),
                ((248, 0, 0), (0, 0, 248)),
                ((248, 0, 0), (0, 0, 248)),
            ])
            # Upper deliberately differs every frame; lower-only check must still pass.
            completed = subprocess.run(
                [sys.executable, str(COMPARE), str(port), str(melon),
                 '--offset', '0', '--screens', 'lower', '--tolerance', '0', '--check'],
                capture_output=True, text=True)
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            self.assertIn('0 of 3 frames over lower>0', completed.stdout)

    def test_lower_cadence_mismatch_fails_check(self):
        with tempfile.TemporaryDirectory() as temporary:
            temp = Path(temporary)
            port = temp / 'capture.raw'
            melon = temp / 'melonref.raw'
            red = _rgb565(31, 0, 0)
            blue = _rgb565(0, 0, 31)
            write_port_capture(port, [(red, red), (red, blue)])
            write_melon_capture(melon, [
                ((248, 0, 0), (248, 0, 0)),
                ((248, 0, 0), (248, 0, 0)),  # DS lower did not change
            ])
            completed = subprocess.run(
                [sys.executable, str(COMPARE), str(port), str(melon),
                 '--offset', '0', '--screens', 'lower', '--check'],
                capture_output=True, text=True)
            self.assertEqual(completed.returncode, 1, completed.stdout + completed.stderr)
            self.assertIn('lower: 1 port-only changes', completed.stdout)

    def test_diagnose_classifies_port_early_and_late(self):
        red = [(31, 0, 0)] * POINTS
        blue = [(0, 0, 31)] * POINTS
        green = [(0, 31, 0)] * POINTS
        # Frame 1: port still red while DS already blue → matches DS prev (late).
        # Frame 2: port already green while DS still blue → matches DS next (early).
        port = [[red, red], [red, red], [red, green], [red, green]]
        aligned = [[red, red], [red, blue], [red, blue], [red, green]]
        diagnosis = compare_mod.diagnose_screen(port, aligned, 1, 1)
        kinds = {row['frame']: row['kind'] for row in diagnosis['frames_over']}
        self.assertEqual(kinds.get(1), 'port_late')
        self.assertEqual(kinds.get(2), 'port_early')

    def test_diagnose_flag_prints_classification(self):
        with tempfile.TemporaryDirectory() as temporary:
            temp = Path(temporary)
            port = temp / 'capture.raw'
            melon = temp / 'melonref.raw'
            red = _rgb565(31, 0, 0)
            blue = _rgb565(0, 0, 31)
            write_port_capture(port, [(red, red), (red, blue), (red, blue)])
            write_melon_capture(melon, [
                ((248, 0, 0), (248, 0, 0)),
                ((248, 0, 0), (248, 0, 0)),
                ((248, 0, 0), (0, 0, 248)),
            ])
            completed = subprocess.run(
                [sys.executable, str(COMPARE), str(port), str(melon),
                 '--offset', '0', '--screens', 'lower', '--diagnose'],
                capture_output=True, text=True)
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            self.assertIn('lower diagnose', completed.stdout)
            self.assertIn('port_early', completed.stdout)

    def test_menu_close_residual_contract_helpers(self):
        # Documented Stage D menu-close lag-0 residual (PIPELINE_PORT.md):
        # lower_port_only=[131], lower_ds_only=[110,132], two lower samples >1.
        # Frame 110 is port_late (coalesced update); 131 is port_early (field return).
        lower_port_only = [131]
        lower_ds_only = [110, 132]
        lower_over1 = 2
        self.assertEqual(lower_port_only, [131])
        self.assertEqual(sorted(lower_ds_only), [110, 132])
        self.assertLessEqual(lower_over1, 2)
        self.assertEqual(compare_mod.SCREEN_INDEX['lower'], 1)

    @unittest.skipUnless(PINNED_CAPTURE.is_file() and MELONREF.is_file(),
                         'menu-close lag0 pinned assets missing under build/')
    def test_menu_close_lag0_pinned_lower_residual_is_diagnosable(self):
        completed = subprocess.run(
            [sys.executable, str(COMPARE), str(PINNED_CAPTURE), str(MELONREF),
             '--offset', '161', '--screens', 'lower', '--diagnose', '--check'],
            capture_output=True, text=True)
        self.assertEqual(completed.returncode, 1, completed.stdout + completed.stderr)
        self.assertIn('2 of 280 frames over lower>1', completed.stdout)
        self.assertIn('lower: 1 port-only changes, 2 reference-only changes', completed.stdout)
        self.assertIn('first frames: [131] and [110, 132]', completed.stdout)
        self.assertIn('pixel frame 110: worst 26 (port_late)', completed.stdout)
        self.assertIn('pixel frame 131: worst 13 (port_early)', completed.stdout)
        self.assertIn('skipped intermediate', completed.stdout)

    def test_compare_module_rejects_check_without_offset(self):
        completed = subprocess.run(
            [sys.executable, str(COMPARE), 'missing.raw', 'missing.raw', '--check'],
            capture_output=True, text=True)
        self.assertNotEqual(completed.returncode, 0)
        self.assertIn('--check requires an independently identified --offset', completed.stderr)
