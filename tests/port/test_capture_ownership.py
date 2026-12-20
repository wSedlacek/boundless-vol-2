"""Host-side P2/V8 capture arithmetic and VRAM ownership (no 3DS hardware)."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
TESTS = ROOT / '3ds_port/game/tests'
BUILD_PATCH = ROOT / 'patches/port/0001-build-and-pak-system.patch'
PATCH = ROOT / 'patches/port/0007-resident-capture-and-lifecycle.patch'
RUNTIME_PATCH = ROOT / 'patches/port/0008-resident-3ds-runtime-and-threading.patch'
COMPOSITOR_PATCH = ROOT / 'patches/port/0009-resident-pica200-compositor-and-3d.patch'
PREPARE = ROOT / 'tools/port/prepare_project.py'


class CaptureOwnershipHostTests(unittest.TestCase):
    def _compile_run(self, sources, binary_name):
        with tempfile.TemporaryDirectory() as temporary:
            binary = Path(temporary) / binary_name
            cmd = ['cc', '-std=c99', '-Wall', '-Wextra', '-Werror', '-O2',
                   '-I' + str(TESTS), *[str(TESTS / s) for s in sources], '-o', str(binary)]
            subprocess.run(cmd, check=True)
            completed = subprocess.run([str(binary)], check=True, capture_output=True, text=True, timeout=60)
            return completed.stdout

    def test_vram_owner_oracle(self):
        out = self._compile_run(['vram_owner.c', 'test_vram_owner.c'], 'test_vram_owner')
        self.assertIn('20,000 mixed CPU/GPU', out)

    def test_capture_arithmetic(self):
        out = self._compile_run(['capture_arith.c', 'test_capture_arithmetic.c'], 'test_capture_arithmetic')
        self.assertIn('1000 feedback frames', out)

    def test_capture_contract_stubs(self):
        out = self._compile_run(
            ['vram_owner.c', 'capture_arith.c', 'capture_contract.c', 'test_capture_contract.c'],
            'test_capture_contract')
        self.assertIn('epoch submit/complete/wait', out)
        self.assertIn('publish marks dest GPU-owned', out)
        self.assertIn('game write reclaims', out)
        self.assertIn('barrier refuses pending jobs', out)

    def test_capture_reference_barrier(self):
        out = self._compile_run(
            ['vram_owner.c', 'capture_arith.c', 'capture_contract.c', 'test_capture_reference.c'],
            'test_capture_reference')
        self.assertIn('exact CPU-window halfwords after publish/barrier', out)
        self.assertIn('64 feedback epochs', out)

    def test_resident_patch_wires_tracker(self):
        lifecycle = PATCH.read_text()
        build = BUILD_PATCH.read_text()
        compositor = COMPOSITOR_PATCH.read_text()
        self.assertIn('vram_owner.c', lifecycle)
        self.assertIn('capture_contract.c', lifecycle)
        self.assertIn('vram_owner capture_contract capture_arith', build)
        self.assertIn('nitro_capture_contract_init', lifecycle)
        self.assertIn('NitroPort_ComposeInit', compositor)

    def test_capture_ownership_path_patch(self):
        text = PATCH.read_text() + '\n' + RUNTIME_PATCH.read_text() + '\n' + COMPOSITOR_PATCH.read_text()
        prepare = PREPARE.read_text()
        self.assertIn('0007-resident-capture-and-lifecycle.patch', prepare)
        self.assertIn('0008-resident-3ds-runtime-and-threading.patch', prepare)
        self.assertIn('nitro_capture_contract_install', text)
        self.assertIn('nitro_capture_contract_publish', text)
        self.assertIn('CapturePublishOwnership', text)
        self.assertIn('CaptureService', text)
        self.assertIn('nitro_capture_dest_offset', text)

    def test_capture_reference_barrier_patch(self):
        text = PATCH.read_text() + '\n' + RUNTIME_PATCH.read_text() + '\n' + COMPOSITOR_PATCH.read_text()
        self.assertIn('capture_arith', text)
        self.assertIn('nitro_capture_contract_barrier', text)
        self.assertIn('nitro_capture_contract_reference_frame', text)
        self.assertIn('nitro_capture_xfer_nop', text)
        self.assertIn('nitro_capture_contract_barrier(contract)', text)
        self.assertIn('static void CapturePublishOwnership(uint32_t cap, uint32_t epoch);', text)
