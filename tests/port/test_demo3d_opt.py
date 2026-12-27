"""Verify Demo3D (ov293) performance optimizations and lock-free Gx3dSyncResults parity."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import apply_patch


class Demo3dOptTests(unittest.TestCase):
    def test_sync_results_shadow_parity_without_drain(self):
        """Threaded NitroPort_Gx3dSyncResults must match unthreaded bit-for-bit with zero drains."""
        with tempfile.TemporaryDirectory(prefix='gx3d-sync-') as temporary:
            src = Path(temporary)
            (src / 'port/nitro/include').mkdir(parents=True, exist_ok=True)
            (src / 'port/nitro/src').mkdir(parents=True, exist_ok=True)
            for hdr in (ROOT / '3ds_port/nitro/include').glob('*.h'):
                (src / 'port/nitro/include' / hdr.name).write_bytes(hdr.read_bytes())
            (src / 'port/nitro/include/nitro.h').write_text(
                '#ifndef NITRO_STUB_H\n#define NITRO_STUB_H\n'
                '#include <stdint.h>\n'
                'typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64;\n'
                'typedef int8_t s8; typedef int16_t s16; typedef int32_t s32; typedef int64_t s64;\n'
                '#endif\n'
            )
            (src / 'port/nitro/include/nitro_port.h').write_text(
                '#ifndef NITRO_PORT_STUB_H\n#define NITRO_PORT_STUB_H\n'
                '#include <stdint.h>\n'
                'extern uint8_t NitroPort_IoReg[0x1000];\n'
                'void NitroPort_Log(const char *fmt, ...);\n'
                'int NitroPort_FieldOverlayLoaded(void);\n'
                'int NitroPort_BattleOverlayLoaded(void);\n'
                'int NitroPort_FieldEffect(void);\n'
                'int NitroPort_SunShadows(void);\n'
                '__attribute__((weak)) int NitroPort_OverlayLoadedNamed(const char *name);\n'
                '#endif\n'
            )
            for name in ('port_platform.h', 'port_gx3d.c', 'port_gx3d_vertex.c', 'port_gx3d_mailbox.c'):
                (src / 'port/nitro/src' / name).write_bytes((ROOT / '3ds_port/nitro/src' / name).read_bytes())

            for inc in (
                'port/nitro/src/port_gx3d.c',
                'port/nitro/src/port_gx3d_vertex.c',
                'port/nitro/include/nitro_port_gx3d.h',
                'port/nitro/include/nitro_port_gx3d_vertex.h',
                'port/nitro/include/nitro_port_shadow.h',
            ):
                apply_patch(src, ROOT / 'patches/port/0004-nitro-3d-geometry-engine.patch', include=inc)

            harness = src / 'test_sync.c'
            harness.write_text(r"""
#include <assert.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "nitro_port_gx3d.h"

extern void NitroPort_Gx3dDrainStats(uint32_t *drains, uint64_t *micros);

uint8_t NitroPort_IoReg[0x1000];
volatile uint32_t NitroPort_VBlankSerial;
void NitroPort_Log(const char *fmt, ...) { (void)fmt; }
uint64_t NitroPortPlatform_Nanoseconds(void) { return 0; }
uint64_t NitroPortPlatform_Ticks(void) { return 0; }
double NitroPortPlatform_TicksToMs(uint64_t t) { (void)t; return 0.0; }
void NitroPortPlatform_Sleep(uint32_t us) { (void)us; }
int NitroPort_OverlayLoadedNamed(const char *name) { (void)name; return 0; }
int NitroPort_FieldOverlayLoaded(void) { return 0; }
int NitroPort_BattleOverlayLoaded(void) { return 0; }
int NitroPort_FieldEffect(void) { return 0; }
int NitroPort_SunShadows(void) { return 0; }
void NitroPort_Gx3dScenePublished(void) {}

static int sWaitProducerCalls;
static int sWakeWorkerCalls;
static void wake_worker(void *ctx) { (void)ctx; sWakeWorkerCalls++; }
static void wait_worker(void *ctx) { (void)ctx; }
static void wait_producer(void *ctx) { (void)ctx; sWaitProducerCalls++; assert(!"unexpected drain/wait_producer!"); }
static void wake_producer(void *ctx) { (void)ctx; }

static uint32_t rd32(unsigned off) {
    return (uint32_t)NitroPort_IoReg[off] |
           ((uint32_t)NitroPort_IoReg[off + 1] << 8) |
           ((uint32_t)NitroPort_IoReg[off + 2] << 16) |
           ((uint32_t)NitroPort_IoReg[off + 3] << 24);
}

static void run_sequence(uint32_t out_clip[3][16], uint32_t out_vec[3][9]) {
    /* Projection + camera load + stack push/store/restore + NODEMIX-like reads. */
    uint32_t proj[16] = {
        8192, 0, 0, 0,
        0, 10922, 0, 0,
        0, 0, (uint32_t)-4128, (uint32_t)-4096,
        0, 0, (uint32_t)-8256, 0
    };
    uint32_t cam[12] = {
        4096, 0, 0,
        0, 3547, (uint32_t)-2048,
        0, 2048, 3547,
        (uint32_t)-40960, 16384, (uint32_t)-122880
    };
    uint32_t joint[12] = {
        3800, 1500, 0,
        (uint32_t)-1500, 3800, 0,
        0, 0, 4096,
        4096, (uint32_t)-2048, 8192
    };
    uint32_t invN[9] = {
        3900, (uint32_t)-1200, 300,
        1200, 3900, (uint32_t)-200,
        (uint32_t)-300, 200, 4050
    };

    /* Packed FIFO stream: MTX_MODE(PROJ), MTX_LOAD_4x4 */
    uint32_t pkt1[1 + 1 + 16];
    pkt1[0] = 0x10u | (0x16u << 8);
    pkt1[1] = 0u;
    memcpy(&pkt1[2], proj, sizeof(proj));
    NitroPort_GxFifoWords(pkt1, sizeof(pkt1) / sizeof(pkt1[0]));

    /* MTX_MODE(POS_VEC), MTX_LOAD_4x3, MTX_STORE(3), MTX_MULT_4x3 */
    uint32_t pkt2[1 + 1 + 12 + 1 + 12];
    pkt2[0] = 0x10u | (0x17u << 8) | (0x13u << 16) | (0x19u << 24);
    pkt2[1] = 2u;
    memcpy(&pkt2[2], cam, sizeof(cam));
    pkt2[14] = 3u;
    memcpy(&pkt2[15], joint, sizeof(joint));
    NitroPort_GxFifoWords(pkt2, sizeof(pkt2) / sizeof(pkt2[0]));

    /* Readback #0 (like SBC_BB / NODEMIX G3X_GetClipMtx) */
    NitroPort_Gx3dSyncResults();
    for (unsigned i = 0; i < 16; i++) out_clip[0][i] = rd32(0x640u + i * 4u);
    for (unsigned i = 0; i < 9; i++) out_vec[0][i] = rd32(0x680u + i * 4u);

    /* Direct writes: NODEMIX style RESTORE, SCALE, TRANS, MULT_3x3, VIEWPORT */
    NitroPort_GxDirectWrite(0x10, 0); /* PROJ */
    NitroPort_GxDirectWrite(0x13, 1); /* STORE proj */
    NitroPort_GxDirectWrite(0x15, 0); /* IDENTITY proj */
    NitroPort_GxDirectWrite(0x10, 2); /* POS_VEC */
    NitroPort_GxDirectWrite(0x14, 3); /* RESTORE slot 3 */
    NitroPort_GxDirectWrite(0x10, 1); /* POS only */
    NitroPort_GxDirectWrite(0x1b, 6144);
    NitroPort_GxDirectWrite(0x1b, 4096);
    NitroPort_GxDirectWrite(0x1b, 2048);
    NitroPort_GxDirectWrite(0x1c, 1024);
    NitroPort_GxDirectWrite(0x1c, (uint32_t)-512);
    NitroPort_GxDirectWrite(0x1c, 256);

    NitroPort_Gx3dSyncResults();
    for (unsigned i = 0; i < 16; i++) out_clip[1][i] = rd32(0x640u + i * 4u);
    for (unsigned i = 0; i < 9; i++) out_vec[1][i] = rd32(0x680u + i * 4u);

    /* Restore proj, mult vector 3x3, set viewport */
    NitroPort_GxDirectWrite(0x10, 0);
    NitroPort_GxDirectWrite(0x14, 1);
    NitroPort_GxDirectWrite(0x10, 2);
    for (unsigned i = 0; i < 9; i++) NitroPort_GxDirectWrite(0x1a, invN[i]);
    NitroPort_GxDirectWrite(0x60, 0xBF00FF00u);

    NitroPort_Gx3dSyncResults();
    for (unsigned i = 0; i < 16; i++) out_clip[2][i] = rd32(0x640u + i * 4u);
    for (unsigned i = 0; i < 9; i++) out_vec[2][i] = rd32(0x680u + i * 4u);
}

int main(void) {
    uint32_t ref_clip[3][16], ref_vec[3][9];
    uint32_t thr_clip[3][16], thr_vec[3][9];
    uint32_t drains = 0;
    uint64_t micros = 0;

    NitroPort_Gx3dReset();
    NitroPort_Gx3dSetView(320, 192);
    run_sequence(ref_clip, ref_vec);

    NitroPort_Gx3dReset();
    NitroPort_Gx3dSetView(320, 192);
    NitroGx3dThreadOps ops;
    memset(&ops, 0, sizeof(ops));
    ops.wake_worker = wake_worker;
    ops.wait_worker = wait_worker;
    ops.wait_producer = wait_producer;
    ops.wake_producer = wake_producer;
    /* Note: worker thread is NEVER started; any drain() would trip wait_producer! */
    NitroPort_Gx3dStartThread(&ops);
    run_sequence(thr_clip, thr_vec);

    NitroPort_Gx3dDrainStats(&drains, &micros);
    assert(drains == 0);
    assert(sWaitProducerCalls == 0);
    assert(memcmp(ref_clip, thr_clip, sizeof(ref_clip)) == 0);
    assert(memcmp(ref_vec, thr_vec, sizeof(ref_vec)) == 0);
    return 0;
}
""")
            binary = src / 'test_sync'
            subprocess.run([
                'cc', '-std=c11', '-O2', '-fno-common', '-Wall',
                '-Wno-unused-function', '-Wno-unused-variable', '-Wno-unused-but-set-variable',
                '-I' + str(src / 'port/nitro/include'),
                '-I' + str(ROOT / '3ds_port/nitro/include'),
                '-I' + str(src / 'port/nitro/src'),
                str(harness),
                str(src / 'port/nitro/src/port_gx3d.c'),
                str(src / 'port/nitro/src/port_gx3d_vertex.c'),
                str(src / 'port/nitro/src/port_gx3d_mailbox.c'),
                '-lm', '-o', str(binary),
            ], check=True)
            subprocess.run([str(binary)], check=True, timeout=5)

    def test_demo3d_patch_contracts(self):
        p0004 = (ROOT / 'patches/port/0004-nitro-3d-geometry-engine.patch').read_text(encoding='utf-8')
        p0009 = (ROOT / 'patches/port/0009-resident-pica200-compositor-and-3d.patch').read_text(encoding='utf-8')
        p0011 = (ROOT / 'patches/pokebw2/0011-wide-facilities-demos-and-tournaments.patch').read_text(encoding='utf-8')
        self.assertIn('NitroPort_OverlayLoadedNamed("ov293")', p0004)
        self.assertIn('NitroPort_OverlayLoadedNamed("ov293")', p0009)
        self.assertIn('NitroPort_Gx3dOmittingScene()', p0011)
        self.assertIn('GFL_G3DCurveLoadFileAll', p0011)


if __name__ == '__main__':
    unittest.main()
