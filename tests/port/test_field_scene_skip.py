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
            want_fn = source[source.index('static int want_skip_scene(void)'):
                             source.index('static void swap_queued(void)')]
            functions = source[source.index('int NitroPort_Gx3dOmittingScene(void)'):
                               source.index('int NitroPort_Gx3dEarlierSceneUnread(void)')]
            (tmp / 'main.c').write_text(r"""
#include <assert.h>
#include <stdint.h>
static int sThreaded, sSkipScene, sOmitScene, sLeaveOutWant, sSceneActive, sSkipSame;
static struct { int keep_every_scene; } sOps;
static uint32_t sSwapsQueued, sSwapsDone;
enum { NitroPort_Gx3dSkipBehind = 2 };
""" + want_fn + functions + r"""
static void end_scene(void) {
    sSceneActive = 0;
    sSkipScene = want_skip_scene();
    sOmitScene = (sSkipScene && sLeaveOutWant > 0 && !sOps.keep_every_scene) ? 1 : 0;
    if (!sSkipScene) sSkipSame = 0;
}

int main(void) {
    NitroPort_Gx3dLeaveOut(1);
    assert(!NitroPort_Gx3dOmittingScene());
    sThreaded = 1;
    NitroPort_Gx3dLeaveOut(1);
    assert(NitroPort_Gx3dOmittingScene());
    /* Regression: mid-scene leaveOut=-1 (e.g. GFL_SoundUpdate OS_Sleep between
     * FieldG3D_RenderPhase2 and G3_SwapBuffers) must keep sSkipScene/sOmitScene
     * latched at 1 until the scene ends so an omitted scene cannot submit an
     * empty non-skipped SWAP_BUFFERS (full-screen purple clear flash). */
    NitroPort_Gx3dLeaveOut(-1);
    assert(sSkipScene && NitroPort_Gx3dOmittingScene());
    end_scene();
    assert(!sSkipScene && !NitroPort_Gx3dOmittingScene());

    /* Reverse direction: a non-skipped scene already in progress stays non-skipped
     * even if fast-forward requests leaveOut=1 mid-scene. */
    NitroPort_Gx3dLeaveOut(1);
    assert(!sSkipScene && !NitroPort_Gx3dOmittingScene());
    end_scene();
    assert(sSkipScene && NitroPort_Gx3dOmittingScene());

    sOps.keep_every_scene = 1;
    assert(!NitroPort_Gx3dOmittingScene());
    sOps.keep_every_scene = 0;
    sSceneActive = 0;
    NitroPort_Gx3dLeaveOut(-1);  /* required swap, capture or field effect */
    assert(!sSkipScene && !NitroPort_Gx3dOmittingScene());

    sSceneActive = 0;
    sSwapsQueued = 3;
    NitroPort_Gx3dLeaveOut(0);   /* geometry thread behind at normal speed */
    assert(sSkipScene && !NitroPort_Gx3dOmittingScene());
    sSceneActive = 0;
    sSwapsDone = 3;
    NitroPort_Gx3dLeaveOut(0);
    assert(!sSkipScene && !NitroPort_Gx3dOmittingScene());
}
""")
            subprocess.run(['cc', '-std=c11', '-Wall', '-Werror', 'main.c', '-o', 'test'],
                           cwd=tmp, check=True)
            subprocess.run([str(tmp / 'test')], check=True)

    def test_fast_forward_gate_and_startup_thread_headroom(self):
        root = Path(__file__).resolve().parents[2]
        port08 = (root / 'patches/port/0008-resident-3ds-runtime-and-threading.patch').read_text()
        self.assertIn('NitroPort_Gx3dSwapsKept()', port08)
        self.assertIn('#define THREAD_TRIES 25', port08)
        self.assertIn('LogThreadBudget("startup")', port08)
        # GameThread must start before optional background workers (ResidentPak, LiveSync autostart)
        idx_game = port08.index('CreateThreadPatiently(GameThread')
        idx_pak = port08.index('StartResidentPak(priority);', idx_game)
        idx_ls = port08.index('if (sWantLiveSyncAutostart)', idx_game)
        self.assertLess(idx_game, idx_pak)
        self.assertLess(idx_pak, idx_ls)
