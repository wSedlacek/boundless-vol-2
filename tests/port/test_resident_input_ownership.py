from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import PATCHES, apply_patch


class ResidentInputOwnershipTests(unittest.TestCase):
    def test_vblank_does_not_overwrite_the_last_script_frame(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            relative = 'port/game/resident/main_3ds.c'
            target = source / relative
            target.parent.mkdir(parents=True)
            target.write_bytes((ROOT / '3ds_port/game/resident/main_3ds.c').read_bytes())
            for name in PATCHES:
                patch = ROOT / name
                if f'--- a/{relative}\n' in patch.read_text():
                    apply_patch(source, patch, include=relative)
            text = target.read_text()
            functions = []
            for name in ('NitroPort_GameFrameInput', 'ReadPhysicalGameInput'):
                function = re.search(r'^(?:static )?void ' + name + r'\(void\)\n\{.*?^\}', text, re.M | re.S)
                self.assertIsNotNone(function, name)
                functions.append(function[0])
            (source / 'resident_input.inc').write_text('\n'.join(functions))
            binary = source / 'test'
            subprocess.run(['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror', '-DPORT_DEBUG=1',
                            '-I' + str(source), str(ROOT / 'tests/port/resident_input_ownership_fixture.c'),
                            '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True, timeout=5)
