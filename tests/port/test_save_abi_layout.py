"""V7 host gate: DS 4-byte save ABI vs GCC default, and the pokebw2 align patch."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / 'tests/port/save_abi_layout.c'
SDK_PATCH = ROOT / 'patches/pokebw2/0001-sdk-native-3ds-port.patch'
PATCH = ROOT / 'patches/pokebw2/0002-game-core-runtime-save-and-qol.patch'
PREPARE = ROOT / 'tools/port/prepare_project.py'


class SaveAbiLayoutTests(unittest.TestCase):
    def _compile_run(self, define, binary_name):
        with tempfile.TemporaryDirectory() as temporary:
            binary = Path(temporary) / binary_name
            cmd = ['cc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-O2',
                   *([f'-D{define}'] if define else []),
                   str(FIXTURE), '-o', str(binary)]
            subprocess.run(cmd, check=True)
            completed = subprocess.run([str(binary)], check=True, capture_output=True, text=True, timeout=5)
            return completed.stdout

    def test_gcc_default_breaks_timesig_layout(self):
        out = self._compile_run('', 'save_abi_gcc')
        self.assertIn('gcc-default timesig.seconds=0x628 size=0x660', out)

    def test_ds_aligned_types_match_architecture(self):
        out = self._compile_run('SAVE_ABI_DS', 'save_abi_ds')
        self.assertIn('ds-abi timesig.seconds=0x624 size=0x658 highlink.seconds=0x1ac', out)

    def test_patch_aligns_types_and_asserts_blocks(self):
        sdk = SDK_PATCH.read_text()
        text = PATCH.read_text()
        self.assertIn('typedef unsigned long long u64 __attribute__((aligned(4)));', sdk)
        self.assertIn('typedef signed long long s64 __attribute__((aligned(4)));', sdk)
        self.assertIn('offsetof(TimeSigSave, seconds) == 0x624', text)
        self.assertIn('sizeof(TimeSigSave) == 0x658', text)
        self.assertIn('offsetof(HighLinkSave, seconds) == 0x1ac', text)
        self.assertIn('sizeof(HighLinkSave) == 0x1b4', text)
        self.assertIn('offsetof(AdventureSave, time.startSeconds) == 0x34', text)
        self.assertIn('sizeof(AdventureSave) == 0x5c', text)
        self.assertIn('offsetof(TrainerGameInfoSave, surveySeconds) == 0x54', text)
        self.assertIn('sizeof(TrainerGameInfoSave) == 0xf0', text)

    def test_prepare_project_lists_save_abi_patch(self):
        text = PREPARE.read_text()
        self.assertIn("patches/pokebw2/0001-sdk-native-3ds-port.patch", text)
        self.assertIn("patches/pokebw2/0002-game-core-runtime-save-and-qol.patch", text)
        self.assertLess(text.index("patches/pokebw2/0001-sdk-native-3ds-port.patch"),
                        text.index("patches/pokebw2/0002-game-core-runtime-save-and-qol.patch"))
