"""Check the color sent to the GPU when a gate wipe reuses a blue backdrop."""
from pathlib import Path
import subprocess
import tempfile
import unittest


class GateWipeTests(unittest.TestCase):
    def test_field_side_wipes_and_interpolated_columns(self):
        root = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            rel = 'port/game/resident/port_compose_pica.c'
            target = tmp / rel
            target.parent.mkdir(parents=True)
            target.write_bytes((root / '3ds_port/game/resident/port_compose_pica.c').read_bytes())
            patch = next((root / 'patches/port').glob('0009-*'))
            subprocess.run(['git', 'apply', '--include=' + rel, str(patch)], cwd=tmp, check=True)
            src = target.read_text()
            band = src[src.index('static void band_columns('):src.index('/* A band still opening')]
            driver = r"""
#include <assert.h>
typedef unsigned u32;
typedef struct { float x0,y0,x1,y1; } PicaRect;
static struct { int flipV; } sConfig;
static int field, battle, sQuadVertices;
static u32 color;
#define MAX_QUAD_VERTICES 1024
#define NitroPort_FieldOverlayLoaded() field
#define NitroPort_BattleOverlayLoaded() battle
#define NitroPort_PicaProfileMark(...) ((void)0)
#define C3D_AlphaBlend(...) ((void)0)
#define quad_combiner(...) ((void)0)
#define rgba_of(c,a) (((c)<<8)|(a))
#define quad(x0,y0,x1,y1,z,a,b,c,d,rgba) do { (void)(x0); (void)(y0); (void)(x1); (void)(y1); color=(rgba); } while (0)
""" + band + r"""
static void check(int columns, int y, int r, u32 expected) {
    PicaRect pic = {0,0,400,240};
    color = 0;
    draw_band(&pic, 1.25f, 1.25f, y, r, columns, 0x0000ffff);
    assert(color == expected);
}
int main(void) {
    const u32 blue = 0x0000ffff, black = 0xff;
    int fromRight = 52 << 16, fromLeft = 268 | (320 << 16);
    field = 1;
    for(int flip=0; flip<2; flip++) {
        sConfig.flipV = flip;
        check(fromRight, 0, 192, black);
        check(fromLeft, 0, 192, black);
        check(band_columns_halfway(fromRight,0,0,1,320), 0, 192, black);
        check(band_columns_halfway(0,0,fromLeft,0,320), 0, 192, black);
        check(32 | (280 << 16), 0, 192, blue);
        check(fromLeft, 16, 170, blue);
        check(0, 16, 170, blue);
    }
    battle = 1;
    check(fromLeft, 0, 192, blue);
    battle = field = 0;
    check(fromRight, 0, 192, blue);
}
"""
            exe = tmp / 'band'
            subprocess.run(['cc', '-std=c11', '-Wall', '-Werror', '-x', 'c', '-', '-o', str(exe)],
                           input=driver, text=True, check=True)
            subprocess.run([str(exe)], check=True)
