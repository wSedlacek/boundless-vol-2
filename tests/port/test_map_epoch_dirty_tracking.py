from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import PATCHES, apply_patch


class MapEpochDirtyTrackingTests(unittest.TestCase):
    def test_production_map_epoch_helpers_across_slots(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            target = tmp / 'port/nitro/src/port_render2d.c'
            target.parent.mkdir(parents=True)
            shutil.copy2(ROOT / '3ds_port/nitro/src/port_render2d.c', target)
            for patch in PATCHES:
                text = (ROOT / patch).read_text()
                if 'port/nitro/src/port_render2d.c' in text:
                    apply_patch(tmp, ROOT / patch, include='port/nitro/src/port_render2d.c')
            source = target.read_text()
            start = source.index("/* A snapshot slot's previous bytes")
            end = source.index('#define sStateAt(e)')
            helper = source[start:end]

            harness = tmp / 'test_map_epochs.c'
            harness.write_text('''#include <assert.h>
#include <stdint.h>
#include <string.h>

typedef uint32_t u32;
typedef uint8_t u8;
#define STATE_SLOTS 2
static u8 sMapShadowABuf[STATE_SLOTS][128];
static u32 sMapDirtyABuf[STATE_SLOTS][1];
''' + helper + '''
static void take(int slot, u32 block, int value)
{
    u8 vram[128] = {0};
    memset(vram + block * 32u, value, 32u);
    TakeMapBlockA(slot, block, vram);
}

int main(void)
{
    u32 d[1];
    sMapDirtyABuf[0][0] = 0;

    /* Initial capture and draw. */
    take(0, 0, 1);
    MapChangesSinceDrawA(0, d);
    assert(d[0] == 1u);
    MapDrawnFromA(0);
    MapChangesSinceDrawA(0, d);
    assert(d[0] == 0u);

    /* Identical bytes in the alternate slot stay on the same epoch. */
    take(1, 0, 1);
    MapChangesSinceDrawA(1, d);
    assert(d[0] == 0u);
    assert(sMapShadowABuf[1][0] == 1u);

    /* B is drawn from slot 1, then A returns in slot 0 (whose old bytes were A).
     * Even though slot 0's local bytes matched A, the drawn screen is B, so A
     * MUST be marked dirty. */
    take(1, 0, 2);
    MapChangesSinceDrawA(1, d);
    assert(d[0] == 1u);
    MapDrawnFromA(1);
    take(0, 0, 1);
    MapChangesSinceDrawA(0, d);
    assert(d[0] == 1u);
    assert(sMapShadowABuf[0][0] == 1u);
    MapDrawnFromA(0);

    /* Captures that are never drawn must not advance the drawn baseline. */
    take(1, 0, 2);
    take(1, 1, 3);
    take(1, 1, 4);
    MapChangesSinceDrawA(1, d);
    assert((d[0] & 3u) == 3u);
    MapDrawnFromA(0);
    MapChangesSinceDrawA(1, d);
    assert((d[0] & 3u) == 3u);
    MapDrawnFromA(1);
    MapChangesSinceDrawA(1, d);
    assert(d[0] == 0u);

    /* Catching up slot 0 to slot 1's unchanged content produces no dirty bits. */
    take(0, 0, 2);
    take(0, 1, 4);
    MapChangesSinceDrawA(0, d);
    assert(d[0] == 0u);

    /* Reverting back to all-zero bytes updates shadow and marks dirty. */
    take(1, 1, 0);
    MapChangesSinceDrawA(1, d);
    assert(d[0] == 2u);
    assert(sMapShadowABuf[1][32] == 0u);
    MapDrawnFromA(1);
    MapChangesSinceDrawA(1, d);
    assert(d[0] == 0u);

    /* A live (non-snapshot) draw invalidates the drawn baseline for all blocks. */
    MapDrawnLiveA();
    MapChangesSinceDrawA(1, d);
    assert((d[0] & 0xFu) == 0xFu);
    return 0;
}
''')
            binary = tmp / 'test_map_epochs'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror',
                            str(harness), '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True, timeout=5)
