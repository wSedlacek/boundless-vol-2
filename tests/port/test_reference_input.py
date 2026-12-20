from pathlib import Path
import hashlib
import json
import os
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
BINARY = ROOT / 'build/melonref/melonref'
REPORT = ROOT / 'build/melonref/build-report.json'


@unittest.skipUnless(BINARY.is_file() and REPORT.is_file(), 'build the optional pinned reference with tools/port/build_melonref.py')
class ReferenceInputTests(unittest.TestCase):
    def test_exact_input_mode_refuses_a_matching_header_with_wrong_rom_bytes(self):
        report = json.loads(REPORT.read_text())
        self.assertEqual(report['driver_sha256'], hashlib.sha256((ROOT / 'tools/port/melonref/melonref.cpp').read_bytes()).hexdigest())
        self.assertEqual(report['binary_sha256'], hashlib.sha256(BINARY.read_bytes()).hexdigest())
        for key, source in (
                ('observer_patch_sha256', ROOT / 'tools/port/melonref/input-observer.patch'),
                ('display_observer_patch_sha256', ROOT / 'tools/port/melonref/display-observer.patch'),
                ('video_observer_patch_sha256', ROOT / 'tools/port/melonref/video-observer.patch'),
                ('arm_cpp_sha256', ROOT / 'build/refs/melonds/src/ARM.cpp'),
                ('nds_cpp_sha256', ROOT / 'build/refs/melonds/src/NDS.cpp')):
            self.assertEqual(report[key], hashlib.sha256(source.read_bytes()).hexdigest())
        self.assertFalse(report['guest_code_modified'])
        self.assertFalse(report['guest_cycle_accounting_modified'])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rom, save, script, output = (root / name for name in ('fake.nds', 'save.sav', 'script.txt', 'frames.raw'))
            data = bytearray(512)
            data[12:16] = b'IREO'
            rom.write_bytes(data)
            save.write_bytes(b'')
            script.write_text('1 -\n')
            env = {key: value for key, value in os.environ.items() if not key.startswith('MELONREF_')}
            run = subprocess.run([str(BINARY), str(rom), str(save), str(script), str(output), '0', '0'],
                                 env=env, capture_output=True, text=True, timeout=10)
            self.assertEqual(run.returncode, 2)
            self.assertIn('SHA-1 mismatch', run.stderr)
            self.assertFalse(output.exists())
            self.assertEqual(rom.read_bytes(), data)
