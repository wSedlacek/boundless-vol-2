from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import apply_patch


class TextureBankSnapshotTests(unittest.TestCase):
    def test_upload_start_during_bank_snapshot(self):
        with tempfile.TemporaryDirectory(prefix='texture-banks-') as temporary:
            stage = Path(temporary)
            relative = Path('port/nitro/src/port_gx3d_texture.c')
            source = stage / relative
            source.parent.mkdir(parents=True)
            source.write_bytes((ROOT / '3ds_port/nitro/src/port_gx3d_texture.c').read_bytes())
            apply_patch(stage, ROOT / 'patches/port/0004-nitro-3d-geometry-engine.patch',
                        include=str(relative))
            text = source.read_text()
            # Force an upload to start immediately after the active-mask read.
            marker = '__atomic_load_n(&sTexLoadActive, __ATOMIC_ACQUIRE);'
            start = text.index('void NitroPort_Gx3dMapTextureBanks(')
            position = text.index(marker, start) + len(marker)
            text = text[:position] + '\n    snapshot_test_interleave();' + text[position:]
            source.write_text('void snapshot_test_interleave(void);\n' + text)
            (source.parent / 'port_platform.h').write_text(
                '#include <stdint.h>\n'
                'void NitroPortPlatform_Lock(int32_t *lock);\n'
                'void NitroPortPlatform_Unlock(int32_t *lock);\n')
            binary = stage / 'test_banks'
            subprocess.run(['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror',
                            '-Wno-unused-function', '-fno-common', '-pthread', '-D__3DS__',
                            '-I' + str(ROOT / '3ds_port/nitro/include'),
                            str(source), str(ROOT / 'tests/port/texture_bank_snapshot_fixture.c'),
                            '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True, timeout=5)
