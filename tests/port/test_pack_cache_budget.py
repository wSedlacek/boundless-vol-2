from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from builder.pack import write_pak
from prepare_project import apply_patch


class PackCacheBudgetTests(unittest.TestCase):
    def test_read_correctness_budget_pressure_and_recovery(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            for relative in ('src/pak.c', 'include/pak.h'):
                target = source / 'port/pak' / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / '3ds_port/pak' / relative, target)
            apply_patch(source, ROOT / 'patches/port/0001-build-and-pak-system.patch',
                        include='port/pak/*')
            binary = source / 'test'
            subprocess.run(['cc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                            '-I' + str(source / 'port/pak/include'),
                            '-I' + str(source / 'port/pak/src'),
                            str(ROOT / 'tests/port/pack_cache_budget_fixture.c'), '-o', str(binary)], check=True)
            pack = source / 'fixture.pak'
            data = bytes((i * 137 + i // 8192 * 17) % 256 for i in range(2 * 1024 * 1024))
            with pack.open('wb') as output:
                write_pak(output, [(7, data)], build_id='budget-test',
                          rom_sha1='e51e6dfb8678a3d19dcd2a10691b96a569ca0abb')
            subprocess.run([str(binary), str(pack)], check=True, timeout=10)

    def test_res_extend_preserves_lru_cache_room_and_ff_skips_stale_flush(self):
        p0002 = (ROOT / 'patches/port/0002-nitro-platform-fs-os-options.patch').read_text()
        p0008 = (ROOT / 'patches/port/0008-resident-3ds-runtime-and-threading.patch').read_text()
        p0009 = (ROOT / 'patches/port/0009-resident-pica200-compositor-and-3d.patch').read_text()
        self.assertIn('#define RES_EXTEND_HEAP_LEFT (CACHE_HEAP_LEFT + 11ull * 1024u * 1024u)', p0002)
        self.assertIn('if (NitroPort_HeapFree() < (uint64_t)size + RES_EXTEND_HEAP_LEFT) break;', p0002)
        self.assertIn('if(scene && !sceneDone && SpeedHalves()<=2 && aOnTop', p0008)
        self.assertIn('if(scene && !sceneDone && SpeedHalves()<=2){', p0008)
        self.assertIn('if(SpeedHalves()<=2 || (r&bit) || (scene==NULL && (r&COMPOSE_DRAWN_UPPER)))', p0008)
        self.assertIn('if(sFps60 && SpeedHalves()<=2)mid=NitroPort_Gx3dMidOf(scene);', p0008)
        self.assertIn('fadesMid=sFps60 && SpeedHalves()<=2 && mid==NULL &&', p0008)
        self.assertIn('!forced && !flush && !fastFwd && !mid && newFrame3d && !paired_2d_ready(scene->stamp)', p0009)
        self.assertIn('!forced && !flush && !fastFwd && scene != NULL && newFrame3d && frame_note_due(scene->swap_seq)', p0009)
        self.assertIn('if (NitroPort_SpeedComposeEvery() > 1) {\n+        return 0;\n+    }', p0009)
