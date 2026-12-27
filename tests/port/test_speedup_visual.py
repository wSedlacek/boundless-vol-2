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
#include <string.h>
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
    /* Moving up a step must not lift a stationary tree's root. */
    NitroGx3dGpuVertex fixed[128];
    memcpy(fixed, trees, one*sizeof(*fixed));
    float floorBefore = setup.groundH;
    setup.groundH = .25f;
    assert(NitroPort_ShadowTrees(sheets, 6, trees, 128, &setup, NULL) == one);
    for (size_t i = 0; i < one; ++i)
        assert(!memcmp(fixed[i].position, trees[i].position, sizeof(fixed[i].position)));
    setup.groundH = floorBefore;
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

    int32_t projection[16] = {[0]=4096, [5]=4096, [11]=-4096};
    float ground[][4] = {
        {-3,-1,0,4}, {3,-1,0,4}, {-3,-1,0,5},
        {3,-1,0,4}, {3,-1,0,5}, {-3,-1,0,5}
    };
    /* Stair flight, vertical wall, narrow side rail. Both the fresh
       geometry pass and midpoint classification must agree. */
    float steps[][4] = {
        {-16,-8,0,32}, {16,-8,0,32}, {16,8,0,40},
        {-16,-8,0,32}, {16,-8,0,32}, {16,8,0,32},
        {-1,-8,0,32}, {1,-8,0,32}, {1,8,0,40}
    };
    int32_t camera[5] = {0,4096,0,-4096,0};
    NitroShadowFace stepFaces[3];
    assert(NitroPort_ShadowSetupFaces(steps[0], sizeof(steps[0]), 9, projection,
                                     256, 192, &sun, 256, &setup, stepFaces, camera));
    uint8_t stepRoles[9][sizeof(steps[0])];
    for (int i=0; i<9; i++) stepRoles[i][0]=255;
    NitroPort_ShadowRoles(steps[0],stepRoles[0],sizeof(steps[0]),9,&setup);
    for (int i=0; i<3; i++) {
        int expected = i ? NITRO_SHADOW_CAST_ONLY : NITRO_SHADOW_CAST_RECEIVE;
        assert(stepFaces[i].role == expected);
        for (int j=0; j<3; j++) assert(stepRoles[3*i+j][0] == expected);
    }
    /* A shortened riser still has the original flight's pitch. */
    steps[2][1] = -2;
    steps[2][3] = 35;
    for (int i=0; i<3; i++) stepRoles[i][0]=255;
    NitroPort_ShadowRoles(steps[0],stepRoles[0],sizeof(steps[0]),3,&setup);
    for (int i=0; i<3; i++) assert(stepRoles[i][0] == NITRO_SHADOW_CAST_RECEIVE);
    for (int size = 128; size <= 512; size *= 2) for (int hour = 0; hour < 24; ++hour) {
        NitroPort_ShadowSunAt(hour, 0, &sun, &strength);
        assert(NitroPort_ShadowSetup(ground[0], sizeof(ground[0]), 6, projection,
                                     256, 192, &sun, size, &setup));
        NitroShadowFace faces[2];
        assert(NitroPort_ShadowSetupFaces(ground[0], sizeof(ground[0]), 6, projection,
                                          256, 192, &sun, size, &setup, faces, NULL));
        assert(setup.groundEps > 0);
        for (int bank = 0; bank < 2; ++bank) {
            NitroShadowSetup adjusted = setup;
            if (bank) adjusted.groundH -= 2 * setup.groundEps;
            uint8_t alpha[6][sizeof(ground[0])] = {{0}};
            for (int i = 0; i < 6; ++i) alpha[i][0] = 255;
            NitroPort_ShadowRoles(ground[0], alpha[0], sizeof(ground[0]), 6, &adjusted);
            for (int i = 0; i < 2; ++i) {
                assert(!faces[i].role);
                uint8_t role = faces[i].height > adjusted.groundH + adjusted.groundEps
                    ? NITRO_SHADOW_CAST_RECEIVE : NITRO_SHADOW_RECEIVE_ONLY;
                assert(role == alpha[3*i][0]);
            }
        }
        float crown[2][4];
        assert(NitroPort_ShadowCanopy(&setup, crown));
        for (int r = 0; r < 2; r++) {
            float root = setup.caster[r][3]-setup.caster[r][1];
            assert(fabsf(crown[r][3]-crown[r][1]-root) < 1e-5f);
            assert(fabsf(crown[r][1]-0.72f*setup.caster[r][1]) < 1e-5f);
        }
        /* A different floor entering view must not redirect the sun or
           change which side of the roof threshold a fixed surface lies on. */
        int32_t plane[5] = {0,4096,0,-4096,0};
        float mixed[][4] = {
            {-3,-1,0,4}, {3,-1,0,4}, {-3,-1,0,5},
            {-8,15,0,20}, {8,15,0,20}, {-8,15,0,40}
        };
        for (int n = 3; n <= 6; n += 3) {
            assert(NitroPort_ShadowSetupFaces(mixed[0], sizeof(mixed[0]), n, projection,
                                              256, 192, &sun, size, &setup, faces, plane));
            assert(setup.groundH == -1 && setup.up[1] == 1);
            assert(faces[0].height < setup.groundH + setup.groundEps);
            if (n == 6) assert(faces[1].height > setup.groundH + setup.groundEps);
            float overhead[][4] = {{-1,1,0,4}, {1,1,0,4}, {-1,1,0,5}};
            NitroPort_ShadowReach(overhead[0], sizeof(overhead[0]), 3, &setup);
            assert(isfinite(setup.bias) && setup.bias > 0);
            for (int axis = 0; axis <= 2; axis += 2) {
                float delta = setup.receiver[0][axis] * setup.depthStep[0]
                            + setup.receiver[1][axis] * setup.depthStep[1];
                assert(fabsf(delta * size - setup.receiver[3][axis]) < 1e-5f);
            }
        }
        /* Follow a stair climb with the eye three tiles above the target.
           A stationary landing keeps its height even as the grid recentres. */
        for (int y = -16; y <= 16; ++y) {
            plane[3] = -48*4096;
            plane[4] = y*4096;
            assert(NitroPort_ShadowSetupFaces(mixed[0], sizeof(mixed[0]), 6, projection,
                                              256, 192, &sun, size, &setup, faces, plane));
            float landing = -(48.0f + y);
            float layer = roundf((landing-setup.gridH)/8);
            assert(fabsf(layer) <= 2 && setup.gridH + layer*8 == landing);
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
            shutil.copy2(PORT / 'nitro/include/nitro_port_gx3d_vertex.h', tree / 'port/nitro/include')
            header = 'port/nitro/include/nitro_port_gx3d.h'
            shutil.copy2(PORT / 'nitro/include/nitro_port_gx3d.h', tree / header)
            apply_patch(tree, ROOT / 'patches/port/0004-nitro-3d-geometry-engine.patch', include=header)
            driver = tree / 'leaves.c'
            driver.write_text(r'''
#include <string.h>
#include <assert.h>
#include <math.h>
#include <nitro_port_gx3d_vertex.h>
#include <nitro_port_gx3d_texture.h>
#include <nitro_port_shadow.h>
#define SHADE_SIZE (NITRO_SHADOW_MAP_SIZE/4)
static NitroShadowSetup sShadow;
static NitroShadowSun sSun;
static unsigned sPreparedSerial;
#define MAX_BATCHES 2
#define SHADOW_BATCH_CROWN 8u
static NitroGx3dBatch sBatches[3];
static unsigned char sBatchShadowMask[3];
typedef uint32_t u32;
static unsigned sCapHold,sDrawInTransition,upload,mockGen=1,reads,race;
static struct {
    unsigned count,generation,conversion[2],hash[2];
    NitroGx3dBatch batch[2];
} sMap;
#define NitroPort_TexVramGen() mockGen
#define NitroPort_TexLoadActive() upload
void NitroPort_Gx3dMapTextureBanks(NitroGx3dTexBanks *b){(void)b;}
uint32_t NitroPort_Gx3dTextureHash(const NitroGx3dTexBanks *b,uint32_t p,uint32_t pal){
    (void)b;
    assert(p==0x2da116cc && pal==3);
    reads++;
    mockGen+=race;
    return 17;
}
''' + _extract_func(src, 'static int shadow_tri_flat(') + '\n' +
                _extract_func(src, 'static int copy_roles(') + '\n' +
                _extract_func(src, 'static float cover_scale(') + '\n' +
                'static size_t sFloorHint[64];\n' +
                _extract_func(src, 'static int ramp_plane(') + '\n' +
                _extract_func(src, 'static void anchor_sun(') + '\n' +
                _extract_func(src, 'static int matching_decal(') + '\n' +
                _extract_func(src, 'static size_t split_terraces(') + '\n' +
                _extract_func(src, 'static float terrace_cover(') + '\n' +
                _extract_func(src, 'static float water_scale(') + '\n' +
                _extract_func(src[src.index('/* Large untextured backdrop'):], 'static int distant_panel(') + '\n' +
                _extract_func(src, 'static int outside_sun(') + '\n' +
                _extract_func(src, 'static int same_shadow_textures(') + '\n' +
                _extract_func(src, 'static int reproject_sun(') + '\n' +
                _extract_func(src, 'static int rooted_crown(') + '\n' +
                _extract_func(src, 'static int canopy_fill(') + r'''
int main(void) {
    NitroShadowSetup incline = {0};
    incline.receiver[0][0]=incline.receiver[1][2]=incline.receiver[3][1]=1;
    NitroGx3dGpuVertex flight[3] = {0};
    flight[0].position[1]=flight[1].position[1]=.25f;
    flight[1].position[0]=1;
    flight[2].position[3]=.25f;
    flight[2].position[1]=.75f;
    float fit[3];
    assert(ramp_plane(flight,&incline,fit));
    assert(fit[0]==0 && fit[1]==2 && fit[2]==.25f);
    flight[2].position[3]=0;
    assert(!ramp_plane(flight,&incline,fit));
    /* Missing midpoints, a skipped swap and a reversal must all sample
       one phase even when a tighter fit would change the texel size. */
    static NitroGx3dScene scene;
    const int positions[]={0,1,2,5,3,0,-1,0};
    for(unsigned i=0;i<sizeof(positions)/sizeof(*positions);i++){
        scene.serial+=i==3?2:1;
        scene.field_camera[0]=(10000+positions[i])*4096;
        scene.shadow_delta[0]=i==1?-.5f:0;
        float rate=i%2?0.006f:0.004f;
        sShadow.back[0][0]=sShadow.back[1][1]=sShadow.back[2][2]=1;
        sShadow.receiver[0][0]=rate;
        sShadow.receiver[0][3]=.45f;
        sShadow.receiver[1][1]=.01f;
        sShadow.bias=1/rate;
        sPreparedSerial++;
        anchor_sun(&scene,0);
        float u=sShadow.receiver[0][0]*(positions[i]+scene.shadow_delta[0])+sShadow.receiver[0][3];
        assert(fabsf(remainderf(SHADE_SIZE*u,1))<.001f);
        assert(fabsf(sShadow.bias-250)<.001f);
    }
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
    sMap.count=2;
    sMap.generation=1;
    sMap.batch[0].texture_param=3u<<26;
    sMap.batch[1].texture_param=0xeda116cc;
    sMap.batch[1].palette_base=3;
    assert(same_shadow_textures() && !reads);
    mockGen++;
    assert(!same_shadow_textures() && reads==1);
    sMap.hash[1]=17;
    assert(same_shadow_textures() && reads==2);
    upload=1;
    assert(!same_shadow_textures() && reads==2);
    upload=0;
    assert(same_shadow_textures() && reads==2);
    mockGen++;
    race=1;
    assert(!same_shadow_textures() && reads==3);
    NitroShadowSetup moved = sky;
    moved.receiver[0][0] = .001f;
    moved.receiver[1][1] = -.002f;
    moved.receiver[3][2] = .003f;
    moved.receiver[3][3] = .2f;
    assert(!reproject_sun(&moved, (float[]){1,2,50}));
    assert(!moved.receiver[0][3] && !moved.back[0][3]);
    assert(reproject_sun(&moved, (float[]){1,2,-3}));
    assert(moved.back[0][3]==1 && moved.back[1][3]==2 && moved.back[2][3]==-3);
    assert(moved.receiver[0][3]==.001f && moved.receiver[1][3]==-.004f);
    assert(fabsf(moved.receiver[3][3]-.191f)<1e-6f);
    /* The upper landing is 16 units above the road. The grass is
       three units above that landing, not a roof 19 units above the road. */
    NitroShadowSetup steps = sky;
    steps.groundH = -189;
    steps.groundEps = 9;
    NitroGx3dBatch grass = {.first=3,.count=3,.texture_param=0x28921e6c};
    NitroGx3dGpuVertex terrace[6] = {0};
    for(int i=0;i<6;i++){
        terrace[i].position[0]=i%3==0?-10:i%3==1?10:0;
        terrace[i].position[1]=i<3?-173:-170;
        terrace[i].position[3]=i%3==2?110:90;
    }
    assert(fabsf(terrace_cover(terrace,6,&grass,&steps)-173.f/170.f)<1e-6f);
    /* Panning right at the stairs appends grass from the lower road
       to the same texture run. Both levels must remain receive-only. */
    NitroGx3dGpuVertex levels[12];
    for(int i=0;i<3;i++){
        levels[i]=terrace[i];
        levels[i+3]=terrace[i];
        levels[i+3].position[1]-=16;
        levels[i+6]=terrace[i+3];
        levels[i+9]=terrace[i+3];
        levels[i+9].position[1]-=16;
    }
    NitroGx3dBatch runs[3]={grass,{.first=12,.count=3,.translucent=1}};
    runs[0].first=6;
    runs[0].count=6;
    assert(split_terraces(levels,runs,2,2,&steps)==2 && runs[0].count==6);
    assert(split_terraces(levels,runs,2,3,&steps)==3);
    assert(runs[0].count==3 && runs[1].first==9 && runs[1].count==3);
    assert(runs[2].translucent && runs[2].first==12);
    assert(fabsf(terrace_cover(levels,12,runs,&steps)-173.f/170.f)<1e-6f);
    assert(fabsf(terrace_cover(levels,12,runs+1,&steps)-189.f/186.f)<1e-6f);
    float verified[2]={1.017f,1.016f};
    assert(matching_decal(levels,runs+1,runs,2,verified,&steps));
    assert(!matching_decal(levels,runs+1,runs,1,verified,&steps));
    terrace[0].position[1]-=2;
    assert(terrace_cover(terrace,6,&grass,&steps)==1);
    terrace[0].position[1]=-173;
    for(int i=0;i<3;i++)terrace[i].position[0]+=30;
    assert(terrace_cover(terrace,6,&grass,&steps)==1);
    /* The same texture survives a batch reorder, then its former
       supporting triangle falls beyond the clipped vertex list. */
    NitroGx3dGpuVertex reordered[9] = {0};
    memcpy(reordered,terrace,3*sizeof(*terrace));
    memcpy(reordered+3,terrace,6*sizeof(*terrace));
    grass.first=6;
    for(int i=3;i<6;i++)reordered[i].position[0]-=30;
    assert(fabsf(terrace_cover(reordered,9,&grass,&steps)-173.f/170.f)<1e-6f);
    assert(terrace_cover(reordered,3,&grass,&steps)==1);
    for(int i=0;i<3;i++){
        reordered[i].position[0]-=30;
        reordered[i].position[1]=-172;
        reordered[i+3].position[0]+=30;
    }
    assert(fabsf(terrace_cover(reordered,9,&grass,&steps)-172.f/170.f)<1e-6f);
    /* The fountain path is seven units above the fitted plane by the
       water, but shares its lighting with the neighbouring lawn. */
    NitroGx3dBatch paving = {.first=0,.count=3,.texture_param=0x2d321f64};
    NitroShadowSetup garden = sky;
    garden.groundH=-197;
    garden.groundEps=10.4f;
    for(int i=0;i<3;i++)terrace[i].position[1]=-190;
    assert(cover_scale(terrace,&paving,&garden)==1);
    assert(fabsf(cover_scale(terrace,&grass,&garden)-197.f/190.f)<1e-6f);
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
    NitroGx3dBatch facade = {.count=3, .texture_param=0x2e110088};
    v[0].position[1] = 0;
    assert(!rooted_crown(v, &facade, &sky));
    facade.texture_param = 0x2da116cc;
    assert(rooted_crown(v, &facade, &sky));
    v[0].position[1] = 3;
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
