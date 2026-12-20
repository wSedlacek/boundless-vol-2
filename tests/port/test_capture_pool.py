"""Exercise the resident capture allocator with deterministic allocation failures."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.port.test_xbrz_screen_cache import function, patched_source


class CapturePoolTests(unittest.TestCase):
    def test_exhaustion_reuse_and_partial_allocation(self):
        source = patched_source()
        pool = source[source.index('#define CAP_POOL_SLOTS'):source.index('static void *cap_pool_alloc(')]
        code = r"""
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define CAP_2D_TEX_W 8
#define CAP_2D_TEX_H 8
static uint16_t *sGpuCap2dTex[2];
static int calls, fail, live;
static void *linearAlloc(size_t n) {
    if (++calls == fail) return NULL;
    live++;
    return malloc(n);
}
static void linearFree(void *p) { live--; free(p); }
""" + pool + '\n'.join(function(source, signature) + '}' for signature in (
            'static void *cap_take_color(', 'static void cap_free_surf(',
            'static int cap_gpu_ensure_2d(void)')) + r"""
int main(void) {
    int buffers[6], vram[6], flag;
    void *p[6];
    assert(CAP_POOL_SLOTS == 6);
    for (int i = 0; i < 6; i++) {
        sCapPool[i].color = &buffers[i];
        sCapPool[i].inVram = i < CAP_POOL_VRAM_SLOTS;
        p[i] = cap_take_color(&vram[i]);
        assert(p[i] == &buffers[i] && vram[i] == sCapPool[i].inVram);
    }
    assert(!cap_take_color(&flag));
    cap_free_surf(&p[1], &vram[1]);
    assert(!p[1] && !vram[1]);
    assert(cap_take_color(&flag) == &buffers[1] && flag);
    assert(!cap_take_color(&flag) && !calls);
    for (int i = 1; i <= 2; i++) {
        calls = 0;
        fail = i;
        assert(!cap_gpu_ensure_2d());
        assert(!live && !sGpuCap2dTex[0] && !sGpuCap2dTex[1]);
    }
    fail = calls = 0;
    assert(cap_gpu_ensure_2d() && cap_gpu_ensure_2d());
    assert(live == 2 && calls == 2);
    linearFree(sGpuCap2dTex[0]);
    linearFree(sGpuCap2dTex[1]);
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / 'capture'
            subprocess.run(['cc', '-std=c11', '-x', 'c', '-', '-o', str(exe)],
                           input=code, text=True, check=True)
            subprocess.run([str(exe)], check=True)
