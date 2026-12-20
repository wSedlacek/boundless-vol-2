"""Check the field draw decision against the geometry producer's scene policy."""
from pathlib import Path
import subprocess
import tempfile
import unittest


class FieldSceneSkipTests(unittest.TestCase):
    def test_only_omit_deliberately_skipped_geometry(self):
        root = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            rel = 'port/nitro/src/port_gx3d.c'
            target = tmp / rel
            target.parent.mkdir(parents=True)
            target.write_bytes((root / '3ds_port/nitro/src/port_gx3d.c').read_bytes())
            patch = next((root / 'patches/port').glob('0004-*'))
            subprocess.run(['git', 'apply', '--include=' + rel, str(patch)], cwd=tmp, check=True)
            source = target.read_text()
            functions = source[source.index('int NitroPort_Gx3dOmittingScene(void)'):
                               source.index('int NitroPort_Gx3dEarlierSceneUnread(void)')]
            (tmp / 'main.c').write_text(r"""
#include <assert.h>
#include <stdint.h>
static int sThreaded, sSkipScene, sLeaveOutWant;
static struct { int keep_every_scene; } sOps;
static uint32_t sSwapsQueued, sSwapsDone;
enum { NitroPort_Gx3dSkipBehind = 2 };
""" + functions + r"""
int main(void) {
    NitroPort_Gx3dLeaveOut(1);
    assert(!NitroPort_Gx3dOmittingScene());
    sThreaded = 1;
    NitroPort_Gx3dLeaveOut(1);
    assert(NitroPort_Gx3dOmittingScene());
    sOps.keep_every_scene = 1;
    assert(!NitroPort_Gx3dOmittingScene());
    sOps.keep_every_scene = 0;
    NitroPort_Gx3dLeaveOut(-1);  /* required swap, capture or field effect */
    assert(!NitroPort_Gx3dOmittingScene());
    sSwapsQueued = 3;
    NitroPort_Gx3dLeaveOut(0);   /* geometry thread behind at normal speed */
    assert(sSkipScene && !NitroPort_Gx3dOmittingScene());
    sSwapsDone = 3;
    NitroPort_Gx3dLeaveOut(0);
    assert(!sSkipScene && !NitroPort_Gx3dOmittingScene());
}
""")
            subprocess.run(['cc', '-std=c11', '-Wall', '-Werror', 'main.c', '-o', 'test'],
                           cwd=tmp, check=True)
            subprocess.run([str(tmp / 'test')], check=True)
