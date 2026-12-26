"""Host verification for the fast-forward indicator and rendering quality."""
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
P0009 = ROOT / 'patches/port/0009-resident-pica200-compositor-and-3d.patch'


def _extract_func(src: str, signature_prefix: str) -> str:
    idx = src.index(signature_prefix)
    brace = src.index('{', idx)
    depth = 0
    for pos in range(brace, len(src)):
        ch = src[pos]
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                return src[idx:pos + 1]
    raise AssertionError(f'Unclosed function: {signature_prefix}')


class SpeedupVisualTests(unittest.TestCase):
    def test_shadow_clock_and_billboard_geometry(self):
        patch = ROOT / 'patches/port/0004-nitro-3d-geometry-engine.patch'
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            for path in ('nitro/include/nitro_port_shadow.h', 'nitro/include/nitro_port_gx3d.h', 'nitro/src/port_shadow.c'):
                dst = tree / 'port' / path
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(PORT / path, dst)
                apply_patch(tree, patch, include='port/' + path)
            driver = tree / 'shadow.c'
            driver.write_text(r'''
#include <assert.h>
#include <math.h>
#include <nitro_port_shadow.h>
#include <nitro_port_gx3d_vertex.h>

int main(void) {
    NitroShadowSun sun, prev;
    float strength, old;
    NitroPort_ShadowSunAt(23, 59, &prev, &old);
    for (int m = 0; m < 1440; ++m) {
        NitroPort_ShadowSunAt(m / 60, m % 60, &sun, &strength);
        assert(fabsf(sun.elevation - prev.elevation) < 0.2f);
        assert(fabsf(sun.azimuth - prev.azimuth) < 1.0f);
        assert(strength > 0 && strength <= 1 && fabsf(strength - old) < 0.02f);
        if (m == 7*60 || m == 18*60) assert(sun.elevation < 40.0f);
        if (m == 12*60+30) assert(sun.elevation == 66.0f);
        assert(sun.elevation >= 35.0f);
        prev = sun;
        old = strength;
    }

    NitroShadowSetup setup = {0};
    setup.up[1] = 1;
    setup.groundEps = 0.15f;
    setup.light[0] = 0.6f;
    setup.light[1] = -0.8f;
    for (int i = 0; i < 3; ++i) setup.back[i][i] = 1;
    NitroGx3dGpuVertex v[6] = {0}, out[6];
    const float x[] = {-1, 1, -1, 1, 1, -1}, y[] = {0, 0, 1, 0, 1, 1};
    for (int i = 0; i < 6; ++i) {
        v[i].position[0] = x[i];
        v[i].position[1] = y[i];
        v[i].position[3] = 2;
        v[i].color[3] = NITRO_SHADOW_CAST_ONLY;
    }
    /* The two crossed sheets must cast one crown even if the camera clips
       one sheet. A repeated strip represents multiple independent roots. */
    NitroGx3dGpuVertex sheets[12] = {0}, trees[128];
    for (int i = 0; i < 12; ++i) {
        int k = i%6;
        sheets[i].position[0] = i < 6 ? x[k] : 0;
        sheets[i].position[1] = 3*y[k];
        sheets[i].position[3] = 5 + (i < 6 ? 0 : x[k]);
        sheets[i].uv[0] = (x[k]-1)*.5f;
        sheets[i].uv[1] = 1-y[k];
    }
    size_t one = NitroPort_ShadowTrees(sheets, 6, trees, 128, &setup, NULL);
    assert(one && one%3 == 0);
    assert(NitroPort_ShadowTrees(sheets, 12, trees, 128, &setup, NULL) == one);
    assert(NitroPort_ShadowTrees(sheets, 12, trees, one-1, &setup, NULL) == one/2);
    assert(!NitroPort_ShadowTrees(sheets, 12, trees, one/2-1, &setup, NULL));
    uint8_t covered[4];
    sheets[7].uv[0] = sheets[6].uv[0];
    assert(NitroPort_ShadowTrees(sheets, 12, trees, 128, &setup, covered) == one);
    assert(covered[0] && covered[1] && !covered[2] && covered[3]);
    sheets[7].uv[0] = 0;
    static NitroGx3dGpuVertex forest[129*3], compact[129*24+1];
    for (int i = 0; i < 129*3; i++) {
        forest[i] = sheets[i%3];
        forest[i].position[0] += 3*(i/3);
    }
    compact[129*24].position[0] = 123;
    assert(NitroPort_ShadowTrees(forest, 129*3, compact, 129*24, &setup, NULL) == 129*24);
    assert(compact[129*24].position[0] == 123);
    for (int sign = -1; sign <= 1; sign += 2) {
        setup.light[0] = sign*.6f;
        assert(NitroPort_ShadowTrees(sheets+6, 3, trees, 128, &setup, NULL) == one);
        float width = 0, reach = 0;
        int roots = 0;
        for (size_t i = 0; i < one; i++) {
            const float *q = trees[i].position;
            assert(trees[i].color[3] == NITRO_SHADOW_CAST_ONLY);
            if (q[1] == 0) {
                assert(fabsf(q[0]) < .001f && fabsf(q[3]-5) < .25f);
                roots++;
            }
            width = fmaxf(width, fabsf(q[3]-5));
            reach = fmaxf(reach, sign*q[0]+.75f*q[1]);
        }
        assert(roots >= 2 && width > .8f && width < 1 && reach > 2 && reach < 2.6f);
    }
    /* Sweep the field's sun arc. The tip should advance continuously
       without turning a row of crowns into one long streak at dusk. */
    float lastReach = 0;
    for (int degree = 66; degree >= 35; --degree) {
        float angle = degree * (3.14159265f/180);
        setup.light[0] = cosf(angle);
        setup.light[1] = -sinf(angle);
        assert(NitroPort_ShadowTrees(sheets, 6, trees, 128, &setup, NULL) == one);
        float reach = 0;
        for (size_t i = 0; i < one; i++) {
            const float *q = trees[i].position;
            reach = fmaxf(reach, q[0]-q[1]*setup.light[0]/setup.light[1]);
        }
        if (degree == 66) assert(reach > 1.75f && reach < 1.78f);
        else assert(reach > lastReach && reach-lastReach < .08f);
        lastReach = reach;
    }
    assert(lastReach > 2.9f && lastReach < 3.2f);
    setup.light[0] = .6f;
    setup.light[1] = -.8f;
    for (int i = 0; i < 6; ++i) {
        sheets[i].position[0] *= 2;
        sheets[i].uv[0] *= 2;
    }
    assert(NitroPort_ShadowTrees(sheets, 6, trees, 128, &setup, NULL) == 2*one);
    assert(NitroPort_ShadowTrees(sheets, 6, trees, one, &setup, NULL) == one);
    setup.caster[0][0] = 1;
    setup.caster[0][3] = 2.5f;
    assert(NitroPort_ShadowTrees(sheets, 6, trees, 128, &setup, NULL) == one);
    setup.caster[0][3] = 5;
    assert(!NitroPort_ShadowTrees(sheets, 6, trees, 128, &setup, NULL));
    setup.caster[0][0] = setup.caster[0][3] = 0;

    NitroGx3dBatch b = {.count = 3, .texture_param = 0x2fa053fe}, dst;
    size_t n;
    assert(NitroPort_ShadowCards(v, &b, 1, 6, out, 6, &dst, 1, &n, &setup) == 0 && n == 0);
    b.count = 6;
    b.texture_param |= 1u << 16;
    assert(NitroPort_ShadowCards(v, &b, 1, 6, out, 6, &dst, 1, &n, &setup) == 0 && n == 0);
    b.texture_param &= ~(1u << 16);
    assert(NitroPort_ShadowCards(v, &b, 1, 6, out, 5, &dst, 1, &n, &setup) == 0 && n == 0);
    for (int i = 0; i < 6; ++i) assert(v[i].color[3] == NITRO_SHADOW_CAST_ONLY);
    assert(NitroPort_ShadowCards(v, &b, 1, 6, out, 6, &dst, 1, &n, &setup) == 6 && n == 1);
    for (int i = 0; i < 6; ++i) {
        assert(v[i].color[3] == NITRO_SHADOW_NEITHER);
        assert(out[i].color[3] == NITRO_SHADOW_CAST_ONLY);
        assert(isfinite(out[i].position[3]));
    }

    /* A padded, off-centre sprite. The sole (10% up the quad) must
       project to the same pixel before and after orienting the caster. */
    setup.groundH = -1;
    for (int i = 0; i < 6; ++i) {
        v[i].position[0] += 0.5f;
        v[i].position[1] -= 1;
        v[i].color[3] = NITRO_SHADOW_CAST_ONLY;
    }
    assert(NitroPort_ShadowCards(v, &b, 1, 6, out, 6, &dst, 1, &n, &setup) == 6);
    float sole[4] = {0};
    for (int j = 0; j < 4; ++j) {
        sole[j] = 0.45f * (out[0].position[j] + out[1].position[j])
                + 0.05f * (out[2].position[j] + out[4].position[j]);
    }
    assert(fabsf(sole[1] - setup.groundH) < 1e-5f);
    assert(fabsf(sole[0] / sole[3] - 0.25f) < 1e-5f);
    assert(fabsf(sole[1] / sole[3] + 0.45f) < 1e-5f);

    b.polygon_attr = NITRO_GX3D_ATTR_ACTOR;
    assert(NitroPort_ShadowCards(v, &b, 1, 6, out, 6, &dst, 1, &n, &setup) == 0 && n == 0);
    for (int i = 0; i < 6; i++) assert(v[i].color[3] == NITRO_SHADOW_RECEIVE_ONLY);

    /* A merged batch contains independent footprints. The shared diagonal
       must stay closed, with Z and W still on the original tilted plane. */
    NitroGx3dGpuVertex foot[6] = {0};
    for (int i = 0; i < 6; i++) {
        foot[i].position[0] = x[i];
        foot[i].position[1] = -1;
        foot[i].position[3] = 4+2*y[i];
        foot[i].position[2] = -0.75f*foot[i].position[3]+0.25f*x[i];
        foot[i].color[3] = 156;
    }
    NitroPort_ShadowContact(foot, &setup, 0);
    assert(foot[0].position[0] == -1 && foot[0].color[3] == 156);
    NitroPort_ShadowContact(foot, &setup, 1);
    assert(foot[0].position[0] < 0 && foot[1].position[0] > 1);
    assert(foot[0].color[3] > foot[1].color[3]);
    for (int j = 0; j < 4; j++) {
        assert(foot[1].position[j] == foot[3].position[j]);
        assert(foot[2].position[j] == foot[5].position[j]);
    }
    for (int i = 0; i < 6; i++) {
        float *p = foot[i].position;
        assert(p[1] == -1 && fabsf(p[2]+0.75f*p[3]-0.25f*p[0]) < 1e-5f);
    }

    /* The oval follows the sole on a tilted plane. A low sun stretches
       the far edge in either direction without moving the entire oval. */
    const int corner[] = {2, 0, 1, 2, 1, 4};
    for (int sign = -1; sign <= 1; sign += 2) {
        float last = 0;
        for (int low = 0; low <= 1; ++low) {
            setup.light[0] = sign*(low ? 0.8f : 0.4f);
            setup.light[1] = -sqrtf(1-setup.light[0]*setup.light[0]);
            NitroGx3dGpuVertex actor[6] = {0};
            for (int i = 0; i < 6; ++i) {
                int k = corner[i];
                float *q = foot[i].position;
                q[0] = x[k]; q[1] = -1; q[3] = 4+2*y[k];
                q[2] = -0.75f*q[3]+0.25f*q[0];
                foot[i].color[3] = 156;
                actor[i].position[0] = x[k];
                actor[i].position[1] = y[k]-1.15f;
                actor[i].position[3] = 5.5f;
            }
            actor[3].position[0] += 1;
            NitroPort_ShadowAnchor(foot, actor);
            assert(foot[0].position[3] == 6);
            actor[3] = actor[0];
            NitroPort_ShadowAnchor(foot, actor);
            assert(fabsf(foot[0].position[3]+foot[2].position[3]-11) < 1e-5f);
            NitroPort_ShadowContact(foot, &setup, 1);
            float far = sign*foot[sign>0 ? 2 : 1].position[0];
            assert(far > last && foot[1].position[0] < 0 && foot[2].position[0] > 0);
            last = far;
            for (int i = 0; i < 6; ++i) {
                float *q = foot[i].position;
                assert(fabsf(q[2]+0.75f*q[3]-0.25f*q[0]) < 1e-5f);
            }
        }
    }

    /* Each displaced PCF sample must compare against the depth of the
       same tilted ground plane, including after offscreen casters extend it. */
    int32_t projection[16] = {[0]=4096, [5]=4096, [11]=-4096};
    float ground[][4] = {
        {-3,-1,0,4}, {3,-1,0,4}, {-3,-1,0,5},
        {3,-1,0,4}, {3,-1,0,5}, {-3,-1,0,5}
    };
    for (int size = 256; size <= 512; size *= 2) for (int hour = 0; hour < 24; ++hour) {
        NitroPort_ShadowSunAt(hour, 0, &sun, &strength);
        assert(NitroPort_ShadowSetup(ground[0], sizeof(ground[0]), 6, projection,
                                     256, 192, &sun, size, &setup));
        float crown[2][4];
        assert(NitroPort_ShadowCanopy(&setup, crown));
        for (int r = 0; r < 2; r++) {
            float root = setup.caster[r][3]-setup.caster[r][1];
            assert(fabsf(crown[r][3]-crown[r][1]-root) < 1e-5f);
            assert(fabsf(crown[r][1]-0.72f*setup.caster[r][1]) < 1e-5f);
        }
        for (int pass = 0; pass < 2; ++pass) {
            for (int axis = 0; axis <= 2; axis += 2) {
                float delta = setup.receiver[0][axis] * setup.depthStep[0]
                            + setup.receiver[1][axis] * setup.depthStep[1];
                assert(fabsf(delta * size - setup.receiver[3][axis]) < 1e-5f);
            }
            float overhead[][4] = {{-1,1,0,4}, {1,1,0,4}, {-1,1,0,5}};
            NitroPort_ShadowReach(overhead[0], sizeof(overhead[0]), 3, &setup);
        }
    }
    return 0;
}
''')
            exe = tree / 'shadow'
            subprocess.run([
                'cc', '-Wall', '-Wextra', '-Werror', '-I', str(tree / 'port/nitro/include'),
                '-I', str(PORT / 'nitro/include'), str(driver), str(tree / 'port/nitro/src/port_shadow.c'),
                '-lm', '-o', str(exe),
            ], check=True)
            subprocess.run([str(exe)], check=True)

    def test_leaf_layers_require_a_matching_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            rel = 'port/game/resident/port_gx3d_pica.c'
            dst = tree / rel
            dst.parent.mkdir(parents=True)
            shutil.copy2(PORT / 'game/resident/port_gx3d_pica.c', dst)
            apply_patch(tree, P0009, include=rel)
            src = dst.read_text()
            header = 'port/nitro/include/nitro_port_shadow.h'
            (tree / header).parent.mkdir(parents=True)
            shutil.copy2(PORT / 'nitro/include/nitro_port_shadow.h', tree / header)
            apply_patch(tree, ROOT / 'patches/port/0004-nitro-3d-geometry-engine.patch', include=header)
            driver = tree / 'leaves.c'
            driver.write_text(r'''
#include <assert.h>
#include <math.h>
#include <nitro_port_gx3d_vertex.h>
#include <nitro_port_gx3d_texture.h>
#include <nitro_port_shadow.h>
#define MAX_BATCHES 2
#define SHADOW_BATCH_CROWN 8u
static NitroGx3dBatch sBatches[3];
static unsigned char sBatchShadowMask[3];
''' + _extract_func(src, 'static int shadow_tri_flat(') + '\n' +
                _extract_func(src, 'static int copy_roles(') + '\n' +
                _extract_func(src, 'static float water_scale(') + '\n' +
                _extract_func(src[src.index('/* Large untextured backdrop'):], 'static int distant_panel(') + '\n' +
                _extract_func(src, 'static int outside_sun(') + '\n' +
                _extract_func(src, 'static int canopy_fill(') + r'''
int main(void) {
    NitroShadowSetup sky = {0};
    sky.groundEps = 1;
    sky.up[1] = 1;
    for (int i = 0; i < 3; ++i) sky.back[i][i] = 1;
    NitroGx3dGpuVertex v[3] = {0};
    for (int i = 0; i < 3; ++i) v[i].position[1] = 3;
    v[1].position[0] = v[2].position[3] = 1;
    NitroGx3dGpuVertex old[3] = {v[0], v[1], v[2]};
    for (int i = 0; i < 3; ++i) {
        old[i].color[3] = NITRO_SHADOW_CAST_ONLY;
        v[i].color[3] = 255;
    }
    old[2].position[3] += 1;
    assert(!copy_roles(v, old, 3));
    for (int i = 0; i < 3; ++i) assert(v[i].color[3] == 255);
    old[2].position[3] -= 1;
    v[1].uv[0] = 0.5f;
    assert(copy_roles(v, old, 3));
    assert(v[1].uv[0] == 0.5f && v[1].color[3] == NITRO_SHADOW_CAST_ONLY);
    /* Moving the camera or changing the shadow fit must not toggle a
       high backdrop. Short panels and walls touching terrain still cast. */
    NitroGx3dGpuVertex panel[3] = {0};
    for (int i = 0; i < 3; i++) {
        panel[i].position[1] = 106+i;
        panel[i].position[0] = 50*i;
        panel[i].position[3] = 4;
        panel[i].color[3] = NITRO_SHADOW_NEITHER;
    }
    assert(distant_panel(panel, &sky));
    NitroGx3dGpuVertex fresh[3] = {panel[0], panel[1], panel[2]};
    assert(copy_roles(fresh, panel, 3));
    for (int i = 0; i < 3; i++) assert(fresh[i].color[3] == NITRO_SHADOW_CAST_ONLY);
    panel[2].position[3] = 130;
    sky.groundEps = 20;
    assert(distant_panel(panel, &sky));
    panel[2].position[3] = 4;
    panel[2].position[0] = 52;
    assert(!distant_panel(panel, &sky));
    panel[2].position[0] = 100;
    panel[2].position[1] = 5;
    assert(!distant_panel(panel, &sky));
    panel[2].position[1] = 120;
    sky.groundEps = 0;
    assert(!distant_panel(panel, &sky));
    sky.groundEps = 1;
    NitroGx3dBatch bed = {.count=3, .texture_param=0x0db31dec};
    NitroGx3dBatch water = {.first=3, .count=3, .texture_param=0x0923181c,
                           .polygon_attr=12u<<16, .translucent=1};
    NitroGx3dGpuVertex pool[6] = {0};
    NitroShadowSetup pond = sky;
    pond.groundH = -188;
    for (int i = 0; i < 6; i++) {
        pool[i].position[3] = 1;
        pool[i].position[0] = i%3;
        pool[i].position[1] = (i%3)*.2f;
    }
    pond.back[1][1] = 0;
    pond.back[1][2] = -1;
    for (int i = 0; i < 6; i++) pool[i].position[3] = i<3 ? 238 : 198;
    assert(fabsf(water_scale(pool,&bed,&water,1,&pond)-198.f/238.f)<.001f);
    pond.groundH = -238;
    pond.upperGroundH = -188;
    assert(fabsf(water_scale(pool,&bed,&water,1,&pond)-198.f/238.f)<.001f);
    assert(pond.groundH == -188);
    pond.groundH = -238;
    pond.upperGroundH = -140;
    assert(water_scale(pool,&bed,&water,1,&pond)==1 && pond.groundH == -238);
    pond.groundH = -188;
    water.translucent = 0;
    assert(water_scale(pool,&bed,&water,1,&pond)==1);
    water.translucent = 1;
    for (int i = 3; i < 6; i++) pool[i].position[0] += 5;
    assert(water_scale(pool,&bed,&water,1,&pond)==1);
    float clip[2][4] = {{1,0,0,0},{0,1,0,0}};
    assert(outside_sun(v, 3, clip));
    clip[1][3] = -2.0f;
    assert(!outside_sun(v, 3, clip));
    clip[0][0] = 5.0f;
    clip[0][3] = -2.0f;
    assert(!outside_sun(v, 3, clip)); /* Opposite sides still span the view. */
    NitroGx3dBatch layer = {.count=3, .texture_param=0x2d230480};
    sBatches[MAX_BATCHES].texture_param = 0x2da10400;
    assert(!canopy_fill(v, &layer, &sky, 1, 1));
    sBatchShadowMask[MAX_BATCHES] = SHADOW_BATCH_CROWN;
    assert(canopy_fill(v, &layer, &sky, 1, 1));
    layer.texture_param += 64;
    assert(canopy_fill(v, &layer, &sky, 1, 1));
    layer.texture_param += 64;
    assert(!canopy_fill(v, &layer, &sky, 1, 1));
    layer.texture_param -= 64;
    sky.groundH = 3;
    assert(!canopy_fill(v, &layer, &sky, 1, 1));
    sky.groundH = 0;
    v[1].position[1] += 3;
    assert(!canopy_fill(v, &layer, &sky, 1, 1));
}
''')
            exe = tree / 'leaves'
            subprocess.run(['cc', '-Wall', '-Wextra', '-Werror', '-I', str(tree / 'port/nitro/include'),
                            '-I', str(PORT / 'nitro/include'), str(driver), '-lm', '-o', str(exe)], check=True)
            subprocess.run([str(exe)], check=True)

    def test_compositor_contracts_and_envelope_behavior(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            dst = tree / 'port/game/resident/port_compose_pica.c'
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(PORT / 'game/resident/port_compose_pica.c', dst)
            apply_patch(tree, P0009, include='port/game/resident/port_compose_pica.c')
            src = dst.read_text()

            # A 16-bit source expanded to RGB8/RGBA8 never signals the PPF interrupt on hardware.
            if '#define TOP_TRANSFER_FMT GX_TRANSFER_FMT_RGB565' in src:
                self.assertNotRegex(
                    src.replace('\\\n', ' '),
                    r'GX_TRANSFER_IN_FORMAT\((?:TOP_TRANSFER_FMT|GX_TRANSFER_FMT_RGB565)\)\s*\|\s*'
                    r'GX_TRANSFER_OUT_FORMAT\(GX_TRANSFER_FMT_RGBA?8\)',
                )
            self.assertIn('draw_speed_indicator(scr, stereo);', src)
            self.assertNotIn('speed_fx_push_tracking_band', src)
            self.assertIn('int spriteCrisp = __atomic_load_n(&sSpriteCrisp, __ATOMIC_ACQUIRE);', src)
            self.assertIn('edges = edgesBase;', src)
            self.assertIn('fps60_drawn(stereoNow, native60Now)', src)
            for func in ('int NitroPort_ComposeXbrzReady(', 'int NitroPort_ComposeXbrzStep('):
                self.assertNotIn('SpeedComposeEvery', _extract_func(src, func))
            self.assertIn('speed_fx_push_osd_ff(', src)
            self.assertIn('speed_fx_push_tri(', src)
            # Top-right VCR OSD clears both the 24 px Wi-Fi icon lane and the FPS badge.
            self.assertIn('scr->width - FPS_BADGE_W - 24 - 6', src)
            # No full-screen CRT scanline pass during fast-forward.
            self.assertNotIn('cScan', src)
            # Top-buffer reuse must be gated off while fast-forward visuals are visible.
            self.assertIn('(!stereoNow || sWide800Contig) && speedFxAlpha == 0 &&', src)
            # The top screen is redrawn while the effect is visible (arrows never freeze
            # on a still screen) and once more after it fades out (to clear it).
            self.assertIn('(s == 0 && (speedFxAlpha != 0 || sSpeedFxShownAlpha != 0) &&', src)
            self.assertIn('(fastFwd || !has3d || scr->npending == 0 || !NitroPort_FieldOverlayLoaded())) ||', src)
            self.assertIn('sSpeedFxShownAlpha = speedFxAlpha;', src)
            # Clean init reset on soft-reset / re-init.
            self.assertIn('sSpeedFxAlpha = 0;\n    sSpeedFxShownAlpha = 0;\n    sSpeedFxHasLastVBlank = 0;\n'
                          '    sSpeedFxHoldVBlanks = 0;\n    sSpeedFxDepthPx = 0.0f;', src)
            # Stereo pop-out only on the stereo top screen, reset every frame.
            self.assertIn('sSpeedFxDepthPx = 0.0f;   /* (set again below for a stereo top screen) */', src)
            self.assertIn('sSpeedFxDepthPx = 3.0f * clampedSlider;\n'
                          '            draw_screen(scr, 0, sets[s], sc, -shift, limit, edges, underCleared[s]);', src)

            # Extract & compile pure C envelope/color helpers on host with -Wall -Wextra -Werror.
            fn_rgba = _extract_func(src, 'static u32 speed_fx_rgba(')
            fn_step = _extract_func(src, 'static int speed_fx_step(')

            driver = tree / 'speed_fx_host.c'
            driver.write_text(
                '#include <assert.h>\n'
                '#include <stdint.h>\n'
                'typedef uint32_t u32;\n'
                'static int sSpeedFxAlpha;\n'
                'static u32 sSpeedFxLastVBlank;\n'
                'static int sSpeedFxHasLastVBlank;\n'
                'static u32 sSpeedFxPhaseVBlank;\n'
                'static u32 sSpeedFxHoldVBlanks;\n'
                + fn_rgba + '\n'
                + fn_step + '\n'
                + r'''
int main(void) {
    /* 1. Idle at 1x stays strictly at 0 alpha (zero GPU/redraw overhead). */
    for (u32 vb = 100; vb < 120; vb++) {
        assert(speed_fx_step(0, vb) == 0);
    }

    /* 2. Engaging ZL fast-forward immediately starts fading in, even on same VBlank. */
    int a0 = speed_fx_step(1, 119);
    assert(a0 == 48);
    assert(sSpeedFxPhaseVBlank == 119);

    /* 3. Smooth fade-in reaches full opacity within ~6 VBlanks (3 composed 30Hz frames). */
    int a1 = speed_fx_step(1, 121); /* dv=2 -> +96 = 144 */
    int a2 = speed_fx_step(1, 123); /* dv=2 -> +96 = 240 */
    int a3 = speed_fx_step(1, 125); /* dv=2 -> clamped 255 */
    assert(a1 == 144 && a2 == 240 && a3 == 255);
    assert(speed_fx_step(1, 127) == 255);
    for (u32 vb = 128; vb <= 131; vb++) {
        speed_fx_step(1, vb);
    }
    /* Hold timer advances across sustained fast-forward for OSD auto-dim, caps at 255. */
    assert(sSpeedFxHoldVBlanks > 0 && sSpeedFxHoldVBlanks < 255);
    for (u32 vb = 132; vb <= 400; vb += 2) {
        speed_fx_step(1, vb);
    }
    assert(sSpeedFxHoldVBlanks == 255);

    /* 4. Releasing ZL fades cleanly back to 0 within ~7 VBlanks without underflow. */
    int prev = 255;
    for (u32 vb = 402; vb <= 410; vb++) {
        int cur = speed_fx_step(0, vb);
        assert(cur <= prev);
        prev = cur;
    }
    assert(prev == 0);
    assert(sSpeedFxHoldVBlanks == 0);
    assert(speed_fx_step(0, 500) == 0);

    /* 4b. Re-pressing ZL mid fade-out continues the fade-in. */
    speed_fx_step(1, 300);
    for (u32 vb = 301; vb <= 316; vb++) {
        speed_fx_step(1, vb);
    }
    assert(sSpeedFxAlpha == 255);
    assert(speed_fx_step(0, 317) == 215);
    assert(speed_fx_step(1, 318) == 255);

    /* 5. RGBA packing & clamping check. */
    assert(speed_fx_rgba(0x30, 0xB8, 0xFF, -5) == 0x30B8FF00u);
    assert(speed_fx_rgba(0x30, 0xB8, 0xFF, 300) == 0x30B8FFFFu);
    assert(speed_fx_rgba(0x30, 0xB8, 0xFF, 0x80) == 0x30B8FF80u);

    return 0;
}
'''
            )
            exe = tree / 'speed_fx_host'
            subprocess.run(
                ['cc', '-Wall', '-Wextra', '-Werror', '-o', str(exe), str(driver)],
                check=True,
            )
            subprocess.run([str(exe)], check=True)


if __name__ == '__main__':
    unittest.main()
