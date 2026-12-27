"""60 FPS mid-scene interpolation contracts for frustum/near-plane polygons:
1. clipped_screen_area() clips !screenOk polygons to the [-128, 128] x [-96, 96]
   DS viewport so off-screen / near-plane vertices cannot inflate vanished_area()
   to millions of pixels and drop curving rail areas like Castelia City to 30 FPS,
   while preserving exact area detection for on-screen 3D speech bubbles.
2. clip_poly_close() provides singularity-free clip-space matching and jump
   checking for !screenOk / !onScreen polygons crossing w = 0.
"""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import apply_patch

PORT = ROOT / '3ds_port'
P0004 = ROOT / 'patches/port/0004-nitro-3d-geometry-engine.patch'


def _extract_func(src: str, signature: str) -> str:
    start = src.index(signature)
    brace = src.index('{', start)
    depth = 0
    for i in range(brace, len(src)):
        ch = src[i]
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                return src[start:i + 1]
    raise AssertionError(f'unterminated function: {signature}')


def _extract_struct(src: str, header: str) -> str:
    start = src.index(header)
    end = src.index('} PolyRecord;', start) + len('} PolyRecord;')
    return src[start:end]


class MidSceneFrustumTests(unittest.TestCase):
    def test_clip_poly_close_and_clipped_screen_area(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            dst = tree / 'port/nitro/src/port_gx3d.c'
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(PORT / 'nitro/src/port_gx3d.c', dst)
            apply_patch(tree, P0004, include='port/nitro/src/port_gx3d.c')
            src = dst.read_text()

            self.assertNotIn('[mid-diag]', src)
            self.assertIn('if(best<0 && !CR[j].screenOk)', src)

            poly_struct = _extract_struct(src, 'typedef struct PolyRecord {')
            clip_fn = _extract_func(src, 'static float clip_poly_close(')
            area_fn = _extract_func(src, 'static float clipped_screen_area(')

            vanish_fn = _extract_func(src, 'static __attribute__((noinline)) float vanished_area(')
            limit = next(line for line in src.splitlines() if line.startswith('#define MID_VANISHED_MAX '))

            driver = tree / 'test_mid_frustum.c'
            driver.write_text(
                '#include <assert.h>\n'
                '#include <math.h>\n'
                '#include <stdint.h>\n'
                '#include <stdio.h>\n'
                '#include <string.h>\n'
                + poly_struct + '\n'
                + clip_fn + '\n'
                + area_fn + '\n'
                + r'''
static unsigned char used[20], *sPUsed = used;
static int sMatch[20], sMotionValid, sClipMotionValid, sClipMotion[4];
static unsigned sMidMatched = 19;
static float sMotionX, sMotionY;
static int battle, effect;
static int NitroPort_FieldOverlayLoaded(void) { return 1; }
static int NitroPort_BattleOverlayLoaded(void) { return battle; }
static int NitroPort_FieldEffect(void) { return effect; }
static int floor_int(float x) { return (int)floorf(x); }
static unsigned outcode(const int32_t *v) { (void)v; return 0; }
'''
                + limit + '\n' + vanish_fn + '\n'
                + r'''
static void set_proj(PolyRecord *p) {
    unsigned k;
    p->onScreen = 1;
    for (k = 0; k < p->count; k++) {
        if (p->clip[k][3] <= 0) {
            p->onScreen = 0;
            p->screenOk = 0;
            return;
        }
        p->px[k] = (float)p->clip[k][0] * 128.0f / (float)p->clip[k][3];
        p->py[k] = (float)p->clip[k][1] * 96.0f / (float)p->clip[k][3];
    }
}

int main(void) {
    PolyRecord field[20] = {0};
    for (int j=0; j<19; ++j) sMatch[j]=j;
    sMatch[19]=-1;
    PolyRecord *sprite=&field[19];
    sprite->count=4;
    sprite->onScreen=sprite->screenOk=sprite->ntri=1;
    sprite->px[1]=sprite->px[2]=40;
    sprite->py[2]=sprite->py[3]=44;
    sprite->attr=0xc0;
    sprite->texparam=(3u<<26)|(1u<<29);
    assert(vanished_area(field,20,20)<=MID_VANISHED_MAX);
    battle=1;
    assert(vanished_area(field,20,20)>MID_VANISHED_MAX);
    battle=0; effect=1;
    assert(vanished_area(field,20,20)>MID_VANISHED_MAX);
    effect=0; sMidMatched=15;
    assert(vanished_area(field,20,20)>MID_VANISHED_MAX);
    sMidMatched=19;
    sprite->py[2]=sprite->py[3]=80;
    assert(vanished_area(field,20,20)>MID_VANISHED_MAX);
    sprite->py[2]=sprite->py[3]=44;
    sprite->texparam=0;
    assert(vanished_area(field,20,20)>MID_VANISHED_MAX);
    sprite->ntri=0;
    assert(vanished_area(field,20,20)==0);
    PolyRecord p, c;

    /* 1. Wholly on-screen 3D speech bubble (~16% of 256x192 = 7864 px):
     * must still exceed MID_VANISHED_MAX so the 1-frame vanish guard holds. */
    memset(&p, 0, sizeof(p));
    p.count = 4;
    p.onScreen = 1;
    p.screenOk = 1;
    p.px[0] = -60.0f; p.py[0] = -32.0f;
    p.px[1] =  60.0f; p.py[1] = -32.0f;
    p.px[2] =  60.0f; p.py[2] =  34.0f;
    p.px[3] = -60.0f; p.py[3] =  34.0f;
    {
        float a = clipped_screen_area(&p);
        assert(fabsf(a - 120.0f * 66.0f) < 0.5f);
        assert(a > MID_VANISHED_MAX);
    }

    /* 2. Completely off-screen !screenOk quad (e.g. Castelia building edge
     * outside x = +128): clipped area must be 0. */
    memset(&p, 0, sizeof(p));
    p.count = 4;
    p.onScreen = 1;
    p.screenOk = 0;
    p.px[0] = 149.5f; p.py[0] = -46.0f;
    p.px[1] = 280.0f; p.py[1] = -46.0f;
    p.px[2] = 280.0f; p.py[2] =   9.3f;
    p.px[3] = 160.3f; p.py[3] =   9.3f;
    assert(clipped_screen_area(&p) == 0.0f);

    /* 3. Near-plane Castelia foreground quad with a vertex at tiny w > 0
     * blowing up to (-15279, -12153): clipped area stays exact & tiny on-screen,
     * instead of inflating to >17,000,000 DS pixels. */
    memset(&p, 0, sizeof(p));
    p.count = 4;
    p.onScreen = 1;
    p.screenOk = 0;
    p.px[0] = -15279.0f; p.py[0] = -12153.0f;
    p.px[1] =   -140.0f; p.py[1] =   -120.0f;
    p.px[2] =   -118.0f; p.py[2] =    -90.0f;
    p.px[3] =   -135.0f; p.py[3] =    -92.0f;
    {
        float a = clipped_screen_area(&p);
        assert(a >= 0.0f && a < 200.0f);
    }

    /* 4. Large !screenOk quad covering the left half of the viewport
     * ([-400, 0] x [-200, 200]) must clip to 128 * 192 = 24576 px. */
    memset(&p, 0, sizeof(p));
    p.count = 4;
    p.onScreen = 1;
    p.screenOk = 0;
    p.px[0] = -400.0f; p.py[0] = -200.0f;
    p.px[1] =    0.0f; p.py[1] = -200.0f;
    p.px[2] =    0.0f; p.py[2] =  200.0f;
    p.px[3] = -400.0f; p.py[3] =  200.0f;
    assert(fabsf(clipped_screen_area(&p) - 128.0f * 192.0f) < 1.0f);

    /* 5. clip_poly_close: Castelia waterfront quad crossing w = 0 (+20 -> -15)
     * on a small camera step stays matched in clip space. */
    memset(&p, 0, sizeof(p));
    memset(&c, 0, sizeof(c));
    p.count = c.count = 4;
    p.screenOk = c.screenOk = 0;
    p.clip[0][0] = -12000; p.clip[0][1] = -9000; p.clip[0][3] = 20;
    p.clip[1][0] =  12000; p.clip[1][1] = -9000; p.clip[1][3] = 20000;
    p.clip[2][0] =  12000; p.clip[2][1] =  4000; p.clip[2][3] = 28000;
    p.clip[3][0] = -12000; p.clip[3][1] =  4000; p.clip[3][3] = 18000;
    memcpy(c.clip, p.clip, sizeof(c.clip));
    c.clip[0][0] -= 400; c.clip[0][3] = -15;
    c.clip[1][0] -= 400; c.clip[1][3] -= 300;
    c.clip[2][0] -= 400; c.clip[2][3] -= 300;
    c.clip[3][0] -= 400; c.clip[3][3] -= 300;
    set_proj(&p);
    set_proj(&c);
    assert(p.onScreen == 1 && c.onScreen == 0);
    {
        float d = clip_poly_close(&p, &c);
        assert(d >= 0.0f && d < 0.05f);
    }

    /* 6. clip_poly_close: tiny w -> tinier w (px jumps by >30,000 px!) still
     * matches cleanly because clip coordinates barely moved. */
    c.clip[0][3] = 5;
    set_proj(&c);
    assert(p.onScreen == 1 && c.onScreen == 1);
    assert(fabsf(c.px[0] - p.px[0]) > 30000.0f);
    {
        float d = clip_poly_close(&p, &c);
        assert(d >= 0.0f && d < 0.05f);
    }

    /* 7. clip_poly_close: unrelated quad / camera cut must be rejected (-1). */
    c.clip[2][0] = -15000;
    set_proj(&c);
    assert(clip_poly_close(&p, &c) < 0.0f);

    /* 8. clip_poly_close: on-screen vertex jumping >48 px must be rejected (-1). */
    memcpy(&c, &p, sizeof(c));
    p.clip[2][0] =  2000; p.clip[2][1] = 2000; p.clip[2][3] = 20000;
    c.clip[2][0] = 11000; c.clip[2][1] = 2000; c.clip[2][3] = 20000;
    set_proj(&p);
    set_proj(&c);
    assert(clip_poly_close(&p, &c) < 0.0f);

    return 0;
}
'''
            )
            exe = tree / 'test_mid_frustum'
            subprocess.run(['cc', '-Wall', '-Wextra', '-Werror', str(driver), '-lm', '-o', str(exe)], check=True)
            subprocess.run([str(exe)], check=True)


if __name__ == '__main__':
    unittest.main()
