"""Exercise the actual renderer's owned-sprite filter, including OBJ windows."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import PATCHES, apply_patch


class WideBannerObjectTests(unittest.TestCase):
    def test_banner_moves_its_mask_without_moving_weather(self):
        relative = 'port/nitro/src/port_render2d.c'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / relative
            target.parent.mkdir(parents=True)
            target.write_bytes((ROOT / '3ds_port/nitro/src/port_render2d.c').read_bytes())
            for name in PATCHES:
                patch = ROOT / name
                if f'--- a/{relative}\n' in patch.read_text():
                    apply_patch(root, patch, include=relative)
            text = target.read_text()
            start = text.index('static int ObjMoveMatches(')
            function = text[start:text.index('/* OAM entry i', start)]
            fixture = '#include <assert.h>\n#include <stdint.h>\ntypedef uint16_t u16;\n' + function + r'''
int main(void) {
    unsigned banks = (1u << 1) | (1u << 3) | (1u << 4);
    for (unsigned mode=0; mode<4; mode++) for (unsigned bank=0; bank<16; bank++) {
        unsigned a0=mode << 10, a2=bank << 12;
        int expected=((mode==0 || mode==2) && ((banks >> bank) & 1));
        assert(ObjMoveMatches(a0,a2,5,banks)==expected);
        // 8bpp weather does not become a banner through unused palette bits.
        assert(!ObjMoveMatches(a0 | 0x2000,a2,5,banks));
        // Original, unrestricted layout rows retain their behavior.
        assert(ObjMoveMatches(a0,a2,0,0));
        assert(ObjMoveMatches(a0 | 0x2000,a2,0,0));
    }
    assert(ObjMoveMatches(2 << 10, 1 << 12, 5, banks)); // OBJ-window mask
    assert(!ObjMoveMatches(0, 2 << 12, 5, banks)); // unrelated 4bpp sprite
    return 0;
}
'''
            source = root / 'test.c'; source.write_text(fixture)
            binary = root / 'test'
            subprocess.run(['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror',
                            str(source), '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True)

    def test_empty_resource_filters_cannot_move_unrelated_sprites(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative in ('port/nitro/src/port_wide.c', 'port/nitro/include/nitro_port_wide.h'):
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / '3ds_port' / Path(relative).relative_to('port')).read_bytes())
                for name in PATCHES:
                    patch = ROOT / name
                    if f'--- a/{relative}\n' in patch.read_text():
                        apply_patch(root, patch, include=relative)
            text = (root / 'port/nitro/src/port_wide.c').read_text()
            start = text.index('static NitroWidePart sParts[')
            code = text[start:text.index('static const char *const sPictureNames', start)]
            fixture = '''#include <assert.h>
#include <string.h>
#include "nitro_port_wide.h"
static unsigned sSerial;
static void lock(void) {}
static void unlock(void) {}
''' + code + r'''
int main(void) {
    short rows[][8] = {
        {NITRO_WIDE_OBJS_PALETTE,5,0,96,-128,384,-32,0},
        {NITRO_WIDE_OBJS_PALETTE,0,0,96,-128,384,-32,2},
        {NITRO_WIDE_OBJS_PALETTE,5,0,96,-128,384,-32,2},
        {NITRO_WIDE_OBJS,0,0,192,-128,384,0,0},
    };
    NitroPort_WideScreenParts(0,&rows[0][0],4);
    assert(sPartCount[0]==2 && sPartCount[1]==0);
    assert(sParts[0][0].kind==NITRO_WIDE_OBJS_PALETTE);
    assert(sParts[0][0].bgs==5 && sParts[0][0].col==2);
    assert(sParts[0][1].kind==NITRO_WIDE_OBJS);
    unsigned serial=sSerial;
    NitroPort_WideScreenParts(0,&rows[0][0],4);
    assert(sSerial==serial); // unchanged animations cannot churn metadata
    rows[2][7]=16;
    assert(sParts[0][0].col==2); // owns a snapshot, not the caller's stack table
    NitroPort_WideScreenParts(0,NULL,0);
    assert(sPartCount[0]==0 && sSerial==serial+1);
    return 0;
}
'''
            source = root / 'registry.c'; source.write_text(fixture)
            binary = root / 'registry'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror',
                            '-I'+str(root / 'port/nitro/include'), str(source), '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True)
