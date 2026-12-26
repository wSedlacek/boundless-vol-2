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
from banner3d.rom import file_from_pak
from cia_inputs import ROM_SHA1, inspect_pack, write_pak_v2
from prepare_project import apply_patch


class PackCacheBudgetTests(unittest.TestCase):
    def test_bw2pak_v2_locality_layout_python_and_c_reader(self):
        import json, struct
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            for relative in ('src/pak.c', 'include/pak.h', 'tests/test_pak.c'):
                target = source / 'port/pak' / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / '3ds_port/pak' / relative, target)
            apply_patch(source, ROOT / 'patches/port/0001-build-and-pak-system.patch',
                        include='port/pak/*')
            pack = source / 'locality.pak'
            manifest = source / 'manifest.json'
            files = [
                (1, b'cold-cutscene-' * 200),
                (2, b'mid-data-' * 100),
                (99, b'hot-sdat-' * 150),
                (100, b'hot-text-' * 120),
            ]
            path_by_id = {
                1: 'a/1/5/8',
                2: 'a/0/9/9',
                99: 'swan_sound_data.sdat',
                100: 'a/0/0/2',
            }
            with pack.open('wb') as out:
                write_pak_v2(out, files, build_id='black2-nitrofs-1',
                             rom_sha1=ROM_SHA1['black2'], path_by_id=path_by_id)
            manifest.write_text(json.dumps({
                'rom_sha1': ROM_SHA1['black2'],
                'files': [{'id': fid, 'path': path_by_id[fid], 'size': len(blob)} for fid, blob in files],
            }), encoding='utf-8')
            self.assertEqual(inspect_pack(pack, manifest, game='black2')['files'], 4)
            # Verify header version == 2 and hot SDAT (id=99) is physically placed before cold FMV (id=1)
            raw = pack.read_bytes()
            self.assertEqual(struct.unpack_from('<I', raw, 8)[0], 2)
            entries = dict(
                (fid, off)
                for fid, off, _ in (struct.unpack_from('<III', raw, 68 + i * 12) for i in range(4))
            )
            self.assertLess(entries[99], entries[100])
            self.assertLess(entries[100], entries[2])
            self.assertLess(entries[2], entries[1])
            # The banner builder has its own reader, which must accept what the writer emits.
            for fid, blob in files:
                self.assertEqual(file_from_pak(pack, manifest, path_by_id[fid]), ('black2', blob))
            # Verify C pak_open + pak_read reads v2 payloads bit-for-bit
            harness = source / 'v2_check.c'
            harness.write_text(
                '#include <assert.h>\n#include <string.h>\n#include "pak.h"\n'
                'int main(int argc, char **argv) {\n'
                '    Pak *p = NULL; unsigned char buf[4096]; uint32_t sz = 0;\n'
                '    assert(argc == 2);\n'
                '    assert(pak_open(argv[1], "black2-nitrofs-1", &p) == PAK_OK);\n'
                '    assert(pak_find(p, 99, &sz) == PAK_OK && sz == 1350);\n'
                '    assert(pak_read(p, 99, 0, buf, sz) == PAK_OK && memcmp(buf, "hot-sdat-", 9) == 0);\n'
                '    assert(pak_find(p, 1, &sz) == PAK_OK && sz == 2800);\n'
                '    assert(pak_read(p, 1, 0, buf, sz) == PAK_OK && memcmp(buf, "cold-cutscene-", 14) == 0);\n'
                '    pak_close(p); return 0;\n}\n',
                encoding='utf-8',
            )
            exe = source / 'v2_check'
            subprocess.run(['cc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                            '-I' + str(source / 'port/pak/include'),
                            str(source / 'port/pak/src/pak.c'), str(harness), '-o', str(exe)], check=True)
            subprocess.run([str(exe), str(pack)], check=True)

    def test_read_correctness_budget_pressure_and_recovery(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            for relative in ('src/pak.c', 'include/pak.h', 'tests/test_pak.c'):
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

    def test_warm_history_keeps_learning_after_capacity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            relative = 'port/nitro/src/port_fs.c'
            target = root / relative
            target.parent.mkdir(parents=True)
            shutil.copyfile(ROOT / '3ds_port/nitro/src/port_fs.c', target)
            apply_patch(root, ROOT / 'patches/port/0002-nitro-platform-fs-os-options.patch', include=relative)
            source = target.read_text()

            def section(start, end):
                pos = source.index(start)
                return source[pos:source.index(end, pos)]

            driver = root / 'warm.c'
            driver.write_text(
                '#include <assert.h>\n#include <stdint.h>\n'
                + section('#define WARM_BLOCK', '#define WARM_HEAP_LEFT')
                + section('typedef struct {\n    uint32_t id, blk, len;', 'uint32_t NitroPort_PakWarmHits;')
                + section('static int warm_find(', 'static uint32_t warm_tag(')
                + section('static uint32_t warm_merge(', 'static int warm_by_value(')
                + r'''
int main(void) {
    sWarmOn = 1;
    for (unsigned block = 0; block < 100000; ++block) {
        unsigned id = 1 + block % 318;
        warm_note(id, block * WARM_BLOCK, 16, 9000000);
        WarmKey *k = warm_candidate(id, block);
        assert(k->id == id && k->blk == block && k->seq == block + 1);
        warm_note(id, block * WARM_BLOCK, 16, 1000);
        assert(k->seq == block + 1 && k->value == (WARM_LONG | 9000u));
    }
    assert(sWarmSeq == 100000);
    return 0;
}
'''
            )
            exe = root / 'warm'
            subprocess.run(['cc', '-std=c11', '-O2', str(driver), '-o', str(exe)], check=True)
            subprocess.run([str(exe)], check=True, timeout=10)

    def test_res_extend_preserves_lru_cache_room_and_ff_skips_stale_flush(self):
        p0002 = (ROOT / 'patches/port/0002-nitro-platform-fs-os-options.patch').read_text()
        p0008 = (ROOT / 'patches/port/0008-resident-3ds-runtime-and-threading.patch').read_text()
        p0009 = (ROOT / 'patches/port/0009-resident-pica200-compositor-and-3d.patch').read_text()
        self.assertIn('#define RES_EXTEND_HEAP_LEFT (CACHE_HEAP_LEFT + 11ull * 1024u * 1024u)', p0002)
        self.assertIn('if (NitroPort_HeapFree() < (uint64_t)size + RES_EXTEND_HEAP_LEFT) break;', p0002)
        self.assertIn('if (info.arg != NULL) {\n+        NitroPort_NoteMachineStackBounds(info.arg, top, bottom);\n+    }', p0002)
        self.assertIn('if(scene && !sceneDone && SpeedHalves()<=2 && aOnTop', p0008)
        self.assertIn('if(scene && !sceneDone && SpeedHalves()<=2){', p0008)
        self.assertIn('if(SpeedHalves()<=2 || (r&bit) || (scene==NULL && (r&COMPOSE_DRAWN_UPPER)))', p0008)
        self.assertIn('if(sFps60 && SpeedHalves()<=2)mid=NitroPort_Gx3dMidOf(scene);', p0008)
        self.assertIn('fadesMid=sFps60 && SpeedHalves()<=2 && mid==NULL &&', p0008)
        self.assertIn('!forced && !flush && !fastFwd && !mid && newFrame3d && !paired_2d_ready(scene->stamp)', p0009)
        self.assertIn('!forced && !flush && !fastFwd && scene != NULL && newFrame3d && frame_note_due(scene->swap_seq)', p0009)
        self.assertIn('if (NitroPort_SpeedComposeEvery() > 1) {\n+        return 0;\n+    }', p0009)
