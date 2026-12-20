"""Feature 12: soft-reset shutdown order, relaunch gate, and slot hygiene."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
TESTS = ROOT / '3ds_port/game/tests'
BUILD_PATCH = ROOT / 'patches/port/0001-build-and-pak-system.patch'
PATCH = ROOT / 'patches/port/0007-resident-capture-and-lifecycle.patch'
RUNTIME_PATCH = ROOT / 'patches/port/0008-resident-3ds-runtime-and-threading.patch'
PREPARE = ROOT / 'tools/port/prepare_project.py'


class SoftResetFeatureTests(unittest.TestCase):
    def _compile_run(self):
        with tempfile.TemporaryDirectory() as temporary:
            binary = Path(temporary) / 'test_soft_reset_shutdown'
            cmd = [
                'cc', '-std=c99', '-Wall', '-Wextra', '-Werror', '-O2',
                '-I' + str(TESTS),
                str(TESTS / 'soft_reset_shutdown.c'),
                str(TESTS / 'test_soft_reset_shutdown.c'),
                '-o', str(binary),
            ]
            subprocess.run(cmd, check=True)
            completed = subprocess.run([str(binary)], check=True, capture_output=True, text=True, timeout=30)
            return completed.stdout

    def test_host_shutdown_contract(self):
        out = self._compile_run()
        self.assertIn('ordered stops, relaunch gate, 32-slot budget, and 20 clean cycles pass', out)

    def test_patch_wires_contract(self):
        text = PATCH.read_text()
        build = BUILD_PATCH.read_text()
        rt = RUNTIME_PATCH.read_text()
        self.assertIn('soft_reset_shutdown', text)
        self.assertIn('soft_reset_shutdown', build)
        self.assertIn('NITRO_SOFT_RESET_KEYS', text)
        self.assertIn('nitro_soft_reset_step_name', rt)
        self.assertIn('nitro_soft_reset_allow_relaunch', rt)
        self.assertIn('QUIT_STEP(NITRO_SOFT_RESET_STEP_DRAWERS, StopDrawers());', rt)
        self.assertIn('QUIT_STEP(NITRO_SOFT_RESET_STEP_SOUND, StopSound());', rt)
        self.assertIn('QUIT_STEP(NITRO_SOFT_RESET_STEP_PACK, StopResidentPak());', rt)
        self.assertIn('QUIT_STEP(NITRO_SOFT_RESET_STEP_CARD, NitroPort_CardFlush());', rt)
        self.assertIn('Soft reset must not chainload', rt)

    def test_prepare_lists_patch(self):
        self.assertIn('patches/port/0007-resident-capture-and-lifecycle.patch', PREPARE.read_text())

    def test_keyboard_driver_is_separate_from_the_replay_runner(self):
        """Replay runner and real reset-chord driver keep separate responsibilities."""
        runner = (ROOT / 'tools/port/run_azahar_test.py').read_text()
        self.assertNotIn('SOFT_RESET', runner)
        self.assertNotIn('inject', runner.lower())
        self.assertNotIn('hidKeys', runner)


if __name__ == '__main__':
    unittest.main()
