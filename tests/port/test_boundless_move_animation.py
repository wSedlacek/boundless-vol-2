"""Exercise the same route lookup and binary decoder used by the resident."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class BoundlessMoveAnimationTests(unittest.TestCase):
    def test_move_and_effect_namespaces(self):
        patch = next((ROOT / "compat/boundless-b2/patches").glob("0007-*")).read_text()
        self.assertIn("u16 animation = param->move | BB2_MOVE_TAG;", patch)
        self.assertIn("animation, &vmParam);", patch)
        self.assertIn("queued->effectNumber = animation;", patch)
        self.assertIn("if (move & BB2_MOVE_TAG)", patch)
        self.assertIn("ARCID_BTLV_EFFVM_MOVE_SCRIPTS, scriptId,", patch)
        self.assertIn("NELEMS(BOUNDLESS_COMMANDS), 0x100", patch)

    def test_full_screen_layers_cover_native_and_wide_viewports(self):
        player = (ROOT / "compat/boundless-b2/src/bb2_move_animation.c").read_text()
        start = player.index("static u16 rgb555(")
        end = player.index("void bb2_animation_draw(", start)
        source = r"""
#define BB2_ANIMATION_HOST
#include "bb2_move_animation.h"
#include <assert.h>
#include <stddef.h>
#include <string.h>
typedef uint8_t u8;
typedef uint16_t u16;
typedef int BOOL;
typedef struct { uint32_t format; } Sheet;
static struct Record { Bb2Animation a; Bb2Backdrop bg; } blob;
static struct { uint8_t *data; Sheet bg[3]; } anim;
static const Bb2Animation *header(void) { return &blob.a; }
static int extra, tx, ty, w, h;
static int NitroPort_WideScreenExtra(void) { return extra; }
#define FX32_ONE 4096
#define G3_Identity() ((void)0)
#define G3_Translate(dx,dy,dz) (tx=(dx), ty=(dy))
#define G3_Scale(sx,sy,sz) (w=(sx), h=(sy))
static int coverage[192][320];
static void quad(const Sheet *s, const Bb2Cell *c, int alpha, int id, u16 color) {
    for (int j = 0; j < 192; ++j) {
        int py = (95-j)*4096 + 2048;
        if (py < ty-h || py >= ty+h) continue;
        for (int i = 0; i < 256+extra*2; ++i) {
            int px = (i-128-extra)*4096 + 2048;
            if (px >= tx-w && px < tx+w) ++coverage[j][i];
        }
    }
}
""" + player[start:end] + r"""
int main(void) {
    anim.data = (uint8_t *)&blob;
    blob.a.layers = 1;
    blob.a.backgrounds = offsetof(struct Record, bg);
    blob.bg.width = 256;
    for (extra = 0; extra <= 32; extra += 32) {
        for (int test = 0; test < 5; ++test) {
            Bb2Layer layer = { .opacity = 255 };
            blob.bg.height = test == 1 ? 150 : 192;
            if (test == 2) { layer.x = -33; layer.y = 64; }
            if (test == 3) { layer.x = 437; layer.y = -141; }
            if (test == 4) layer.layer = 254;
            memset(coverage, 0, sizeof(coverage));
            draw_layer(&layer, test & 1);
            for (int y = 0; y < 192; ++y)
                for (int x = 0; x < 256+extra*2; ++x)
                    assert(coverage[y][x] == 1);
        }
    }
}
"""
        self.compile_and_run(source)

    def test_b2ma_sprite_scale_matches_nds_unit_convention(self):
        player = (ROOT / "compat/boundless-b2/src/bb2_move_animation.c").read_text()
        start = player.index("void bb2_animation_draw(")
        source = r"""
#define BB2_ANIMATION_HOST
#include "bb2_move_animation.h"
#include <assert.h>
#include <stddef.h>
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef int BOOL;
typedef struct { uint32_t format; } Sheet;
static struct Record {
    Bb2Animation a;
    Bb2Cell cell;
    Bb2Frame frames[1];
    Bb2Object obj[2];
    Bb2Layer layers[2];
} blob;
static struct { uint8_t *data; Sheet sheet; uint32_t side, frame; } anim;
static const Bb2Animation *header(void) { return &blob.a; }
static const Bb2Object *objects(unsigned *count) { *count = 2; return blob.obj; }
static void locate(int side) { (void)side; }
static void position(const Bb2Object *o, int *x, int *y) { *x = o->x / 2; *y = o->y / 2; }
static void draw_layer(const Bb2Layer *l, BOOL front) { (void)l; (void)front; }
#define FX32_ONE 4096
#define TRUE 1
#define FALSE 0
#define GX_MTXMODE_PROJECTION 0
#define GX_MTXMODE_TEXTURE 1
#define GX_MTXMODE_POSITION_VECTOR 2
#define NNS_G3dGeFlushBuffer() ((void)0)
#define G3_MtxMode(m) ((void)(m))
#define G3_PushMtx() ((void)0)
#define G3_PopMtx(n) ((void)(n))
#define G3i_OrthoW_(t,b,l,r,n,f,w,d,m) ((void)0)
#define G3_Identity() ((void)0)
#define G3_Translate(dx,dy,dz) ((void)(dx), (void)(dy), (void)(dz))
#define G3_RotZ(s,c) ((void)(s), (void)(c))
#define FX_SinIdx(a) ((int)(a) & 0)
#define FX_CosIdx(a) (((int)(a) & 0) + FX32_ONE)
static int drawn, last_sx[2], last_sy[2];
static void G3_Scale(int sx, int sy, int sz) {
    (void)sz;
    if (drawn < 2) { last_sx[drawn] = sx; last_sy[drawn] = sy; }
}
static void quad(const Sheet *s, const Bb2Cell *c, int alpha, int id, u16 color) {
    (void)s; (void)c; (void)alpha; (void)id; (void)color;
    ++drawn;
}
""" + player[start:] + r"""
int main(void) {
    /* Power-Up Punch (a/0/6/5[668]) cell 0: 24x20 texels, size=96, ltrb=(-555,597,469,-256). */
    anim.data = (uint8_t *)&blob;
    blob.a.size = 96;
    blob.a.cells = 1;
    blob.a.bytes = 976;
    blob.a.atlas = offsetof(struct Record, cell);
    blob.a.scene[0] = offsetof(struct Record, layers);
    blob.cell = (Bb2Cell){ 0, 41, 24, 20, -555, 597, 469, -256 };
    blob.obj[0] = (Bb2Object){ 384, 96, 0, 0, 255, 100, 100, 9, 0 };
    blob.obj[1] = (Bb2Object){ 384, 96, 0, 0, 255, 200, 200, 13, 1 }; /* sx=200 + hflip */
    bb2_animation_draw(TRUE);
    assert(drawn == 2);
    /* sx=100 -> 96 * FX32_ONE -> rendered width = 96 * (469 - -555) / 4096 = 24 DS px. */
    assert(last_sx[0] == 96 * FX32_ONE && last_sy[0] == 96 * FX32_ONE);
    assert((last_sx[0] / FX32_ONE) * (blob.cell.right - blob.cell.left) / FX32_ONE == 24);
    /* sx=200 + hflip -> -192 * FX32_ONE, sy -> 192 * FX32_ONE (48x40 DS px). */
    assert(last_sx[1] == -192 * FX32_ONE && last_sy[1] == 192 * FX32_ONE);
    return 0;
}
"""
        self.compile_and_run(source)

    def test_routes_and_malformed_tracks(self):
        source = r"""
#define BB2_ANIMATION_HOST
#include "bb2_move_animation.h"
#include <assert.h>
#include <stddef.h>

int main(void) {
    Bb2MoveRoute routes[BB2_ANIM_TABLE_ROWS] = {
        {560,340,0}, {561,469,0}, {604,580,581}, {678,0,0}, {681,500,717},
        {700,600,718}, {0,0,0}, {701,42,603}
    };
    uint16_t base, script;
    for (int i = 0; i <= 559; ++i) {
        bb2_resolve_route(routes, i, &base, &script);
        assert(base == i && script == i);
    }
    for (int i = 0; i < 5; ++i) {
        bb2_resolve_route(routes, routes[i].move, &base, &script);
        assert(base <= 559);
        assert(script == (routes[i].script ? routes[i].script : routes[i].base));
    }
    for (int i = 700; i <= 701; ++i) {
        bb2_resolve_route(routes, i, &base, &script);
        assert(base == 1 && script == 1);
    }
    assert(bb2_asset_id(718) && !bb2_asset_id(717) && !bb2_asset_id(1016));
    struct Record {
        Bb2Animation a;
        Bb2Frame frames[2];
        Bb2Layer layers[2];
        uint32_t cues;
    } r = {0};
    assert(sizeof(Bb2Animation) == 72 && sizeof(Bb2Object) == 12 && sizeof(Bb2Layer) == 12);
    r.a.magic = 0x414d3242;
    r.a.version = 4;
    r.a.ticks = 3;
    for (int i = 0; i < 2; ++i) {
        r.a.frames[i] = 1;
        r.a.track[i] = offsetof(struct Record, frames) + 4*i;
        r.a.scene[i] = offsetof(struct Record, layers);
        r.a.sound[i] = offsetof(struct Record, cues);
    }
    assert(bb2_animation_valid(&r, sizeof(r)));
    assert(!bb2_animation_valid(&r, sizeof(r)-1));
    r.frames[1].count = 65535;
    assert(!bb2_animation_valid(&r, sizeof(r)));
    r.frames[1].count = 0;
    r.cues = UINT32_MAX;
    assert(!bb2_animation_valid(&r, sizeof(r)));
    r.cues = 0;
    r.a.track[0] = UINT32_MAX;
    assert(!bb2_animation_valid(&r, sizeof(r)));
    return 0;
}
"""
        self.compile_and_run(source)

    def compile_and_run(self, source):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "check"
            subprocess.run(["cc", "-std=c11", "-Wall", "-Werror", "-I",
                            ROOT / "compat/boundless-b2/src", "-x", "c", "-", "-o", exe],
                           input=source, text=True, check=True)
            subprocess.run([exe], check=True)
