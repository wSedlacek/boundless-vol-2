"""Host unit tests for scene-adaptive stereoscopic 3D fitting, guard band, and shader parity."""

from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import PATCHES, apply_patch


def _prepare_patched_file(root: Path, src_rel: str, dst_rel: str) -> str:
    target = root / dst_rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes((ROOT / src_rel).read_bytes())
    for name in PATCHES:
        patch = ROOT / name
        if f'--- a/{dst_rel}\n' in patch.read_text():
            apply_patch(root, patch, include=dst_rel)
    return target.read_text()


class StereoFitTests(unittest.TestCase):
    def test_scene_adaptive_stereo_math_compiled(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = _prepare_patched_file(
                root,
                '3ds_port/game/resident/port_compose_pica.c',
                'port/game/resident/port_compose_pica.c',
            )
            match = re.search(
                r'^(#define CONV_BINS 512.*?^static void follow_stereo\(const NitroGx3dScene \*scene\)\n\{.*?^\})',
                source,
                re.M | re.S,
            )
            self.assertIsNotNone(match, 'Could not locate scene_stereo_depth / follow_stereo block')

            harness = r'''
#include <assert.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define NITRO_GX3D_ATTR_STEREO_FLAT (1u << 31)
#define NITRO_GX3D_STEREO_LIMIT (6.0f / 128.0f)

typedef struct {
    int32_t clip_w;
} TestVertex;

typedef struct {
    uint32_t polygon_attr;
    TestVertex v[3];
} TestTriangle;

typedef struct {
    uint32_t count;
    TestTriangle triangles[256];
} NitroGx3dScene;

static struct {
    float convergence;
} sConfig = { 0.0f };

static float sSceneConvergence = 1.0f;
static float sSceneStereo = 0.0f;
static float sLastStereoNear = 0.0f, sLastStereoFar = 0.0f;
'''
            harness += match.group(1)
            harness += r'''

static float disparity_px(float w, float conv, float shift, float slider, float view_w) {
    if (!(w > 1.0001f)) return 0.0f;
    float s = shift * slider;
    float limit = NITRO_GX3D_STEREO_LIMIT * slider;
    float ndc = s * (1.0f - conv / w);
    if (ndc > limit) ndc = limit;
    if (ndc < -limit) ndc = -limit;
    return view_w * ndc;
}

static void fill_linear_scene(NitroGx3dScene *sc, int n, float w0, float w1) {
    memset(sc, 0, sizeof(*sc));
    sc->count = (uint32_t)n;
    for (int i = 0; i < n; i++) {
        float t = n > 1 ? (float)i / (float)(n - 1) : 0.0f;
        int32_t cw = (int32_t)((w0 + (w1 - w0) * t) * 4096.0f + 0.5f);
        sc->triangles[i].polygon_attr = 0;
        sc->triangles[i].v[0].clip_w = cw;
        sc->triangles[i].v[1].clip_w = cw;
        sc->triangles[i].v[2].clip_w = cw;
    }
}

int main(void) {
    NitroGx3dScene sc;

    /* 1. Telephoto overworld camera (Route 19-like w=188..331):
     * Must produce ~17.6 px total disparity on 400 px screen using the recessed
     * diorama-window bias (~8% near pop-out, ~92% into the screen). */
    reset_stereo_follow();
    fill_linear_scene(&sc, 100, 188.0f, 331.0f);
    follow_stereo(&sc);
    assert(sLastStereoNear > 188.0f && sLastStereoNear < 200.0f);
    assert(sLastStereoFar > 315.0f && sLastStereoFar <= 331.5f);
    float dNear = disparity_px(sLastStereoNear, sSceneConvergence, sSceneStereo, 1.0f, 400.0f);
    float dFar = disparity_px(sLastStereoFar, sSceneConvergence, sSceneStereo, 1.0f, 400.0f);
    float span = dFar - dNear;
    assert(span > 16.5f && span < 18.8f);
    assert(dNear < -0.5f && dNear > -2.5f);
    assert(dFar > 14.5f && dFar < 17.5f);

    /* Slider proportionality at 50% and 0% (including extreme outlier vertices). */
    float dHalfNear = disparity_px(sLastStereoNear, sSceneConvergence, sSceneStereo, 0.5f, 400.0f);
    float dHalfFar = disparity_px(sLastStereoFar, sSceneConvergence, sSceneStereo, 0.5f, 400.0f);
    assert(fabsf(dHalfNear - dNear * 0.5f) < 0.05f);
    assert(fabsf(dHalfFar - dFar * 0.5f) < 0.05f);
    assert(disparity_px(sLastStereoNear, sSceneConvergence, sSceneStereo, 0.0f, 400.0f) == 0.0f);
    float dOut10 = disparity_px(2.0f, sSceneConvergence, sSceneStereo, 0.1f, 400.0f);
    float dOut100 = disparity_px(2.0f, sSceneConvergence, sSceneStereo, 1.0f, 400.0f);
    assert(fabsf(dOut10 - dOut100 * 0.1f) < 0.05f);

    /* 2. Camera-cut snap: jumping directly from overworld (188..331) to a battle
     * camera (28..148) must snap immediately instead of swimming over 15 frames. */
    fill_linear_scene(&sc, 100, 28.0f, 148.0f);
    follow_stereo(&sc);
    assert(sSceneConvergence > 28.0f && sSceneConvergence < 42.0f);
    dNear = disparity_px(sLastStereoNear, sSceneConvergence, sSceneStereo, 1.0f, 400.0f);
    dFar = disparity_px(sLastStereoFar, sSceneConvergence, sSceneStereo, 1.0f, 400.0f);
    span = dFar - dNear;
    assert(span > 16.5f && span < 18.8f);
    assert(dNear < -0.5f && dNear > -2.5f);
    assert(dFar > 14.5f && dFar < 17.5f);

    /* Smooth tracking for small camera motion (no sudden jump). */
    float prevConv = sSceneConvergence;
    fill_linear_scene(&sc, 100, 30.0f, 152.0f);
    follow_stereo(&sc);
    assert(sSceneConvergence > prevConv && sSceneConvergence < prevConv * 1.05f);

    /* 3. Flat / orthographic 3D scene (all w=1.0 or constant w=16.0): stays flat, finite. */
    reset_stereo_follow();
    fill_linear_scene(&sc, 20, 1.0f, 1.0f);
    follow_stereo(&sc);
    assert(sSceneStereo == 0.0f && sSceneConvergence == 1.0f);

    reset_stereo_follow();
    fill_linear_scene(&sc, 20, 16.0f, 16.0f);
    follow_stereo(&sc);
    assert(isfinite(sSceneConvergence) && sSceneStereo == 0.0f);

    /* 4. STEREO_FLAT triangles (e.g. speech-balloon tails) are excluded from depth histogram. */
    reset_stereo_follow();
    fill_linear_scene(&sc, 80, 18.0f, 25.0f);
    for (int i = 80; i < 160; i++) {
        sc.triangles[i].polygon_attr = NITRO_GX3D_ATTR_STEREO_FLAT;
        sc.triangles[i].v[0].clip_w = 2 * 4096;
        sc.triangles[i].v[1].clip_w = 2 * 4096;
        sc.triangles[i].v[2].clip_w = 2 * 4096;
    }
    sc.count = 160;
    follow_stereo(&sc);
    assert(sLastStereoNear > 17.5f);
    assert(sSceneConvergence > 17.5f && sSceneConvergence < 20.5f);

    return 0;
}
'''
            c_path = root / 'stereo_test.c'
            exe_path = root / 'stereo_test'
            c_path.write_text(harness)
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror', str(c_path), '-lm', '-o', str(exe_path)],
                           check=True)
            subprocess.run([str(exe_path)], check=True)

    def test_stereo_overscan_guard_band_compiled(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            gx3d_src = _prepare_patched_file(
                root, '3ds_port/nitro/src/port_gx3d.c', 'port/nitro/src/port_gx3d.c'
            )
            outcode_match = re.search(
                r'^(static inline unsigned outcode_with_guard\(const int32_t clip\[4\], int guard\)\n\{.*?^\})',
                gx3d_src,
                re.M | re.S,
            )
            self.assertIsNotNone(outcode_match, 'Could not locate outcode_with_guard in port_gx3d.c')
            harness = r'''
#include <assert.h>
#include <stdint.h>
'''
            harness += outcode_match.group(1)
            harness += r'''
int main(void) {
    int32_t w = 200 * 4096;
    /* Vertex 5% outside left edge (-1.05w): outside in mono (guard=0), inside with stereo guard (guard=1). */
    int32_t vLeft[4] = { -(w + w / 20), 0, 0, w };
    assert((outcode_with_guard(vLeft, 0) & 1u) == 1u);
    assert(outcode_with_guard(vLeft, 1) == 0u);

    /* Vertex 5% outside right edge (+1.05w): outside in mono, inside with stereo guard. */
    int32_t vRight[4] = { +(w + w / 20), 0, 0, w };
    assert((outcode_with_guard(vRight, 0) & 2u) == 2u);
    assert(outcode_with_guard(vRight, 1) == 0u);

    /* Vertex 8% outside right edge (+1.08w > 1.0625w): outside in both. */
    int32_t vFarRight[4] = { +(w + (w * 8) / 100), 0, 0, w };
    assert((outcode_with_guard(vFarRight, 1) & 2u) == 2u);

    /* Y and Z planes remain unchanged even with guard=1. */
    int32_t vTop[4] = { 0, +(w + w / 20), 0, w };
    assert((outcode_with_guard(vTop, 1) & 8u) == 8u);
    return 0;
}
'''
            c_path = root / 'guard_test.c'
            exe_path = root / 'guard_test'
            c_path.write_text(harness)
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror', str(c_path), '-o', str(exe_path)],
                           check=True)
            subprocess.run([str(exe_path)], check=True)

    def test_patch_contracts_for_auto_fit_guard_backdrop_and_reuse(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            main_src = _prepare_patched_file(
                root, '3ds_port/game/resident/main_3ds.c', 'port/game/resident/main_3ds.c'
            )
            compose_src = _prepare_patched_file(
                root, '3ds_port/game/resident/port_compose_pica.c', 'port/game/resident/port_compose_pica.c'
            )
            pica_src = _prepare_patched_file(
                root, '3ds_port/game/resident/port_gx3d_pica.c', 'port/game/resident/port_gx3d_pica.c'
            )
            recv_src = _prepare_patched_file(
                root, '3ds_port/game/resident/gx3d_shadow_recv.v.pica', 'port/game/resident/gx3d_shadow_recv.v.pica'
            )
            prune_src = _prepare_patched_file(
                root, '3ds_port/nitro/src/port_gx3d_prune.c', 'port/nitro/src/port_gx3d_prune.c'
            )
            vtx_src = _prepare_patched_file(
                root, '3ds_port/nitro/src/port_gx3d_vertex.c', 'port/nitro/src/port_gx3d_vertex.c'
            )

            # Default stereoStrength is 0.0f (auto-fit); remaster.txt numeric override preserved.
            self.assertIn('sCompose.stereoStrength = 0.0f;', main_src)
            self.assertIn('sCompose.stereoStrength = (float)atof(value);', main_src)

            # Guard band wired from compositor, preserved through vertex expansion, scissored in 4:3.
            self.assertIn('NitroPort_Gx3dSetStereoGuard(stereoNow);', compose_src)
            self.assertIn('if(sx[k]>=0.0f && sx[k]+dx[k]<0.0f)dx[k]=-sx[k];', vtx_src)
            self.assertIn('Keep stereo overscan guard-band geometry clipped cleanly', compose_src)

            # Stationary slider-up tracking, camera-cut snap, under backdrop far-plane shift, stereo DMA reuse.
            self.assertIn('if (!sStereoFitValid || sStereoFitSerial != sceneSerial)', compose_src)
            self.assertIn('float limit = NITRO_GX3D_STEREO_LIMIT * clampedSlider;', compose_src)
            self.assertIn('STEREO_CUT_RATIO', compose_src)
            self.assertIn('Push textured 2D backdrops behind the 3D scene', compose_src)
            self.assertIn('(sWide800Now || stereoNow) ? 2u : 1u', compose_src)

            # Shadow receiver shader and PICA200 uniform match passthrough stereo clamp and STEREO_FLAT.
            self.assertIn('mul r2.y, stereo.zzzz, r0.wwww', recv_src)
            self.assertIn('min r1.x, r1.xxxx, r2.yyyy', recv_src)
            self.assertIn('max r1.x, r1.xxxx, -r2.yyyy', recv_src)
            self.assertIn(
                'unif_set(sUnifRecvStereo,sViewStereo,sViewConvergence,sViewStereoLimit,0.0f);',
                pica_src,
            )

            # CPU edge-pruner clamps stereo shift identically to the vertex shader.
            self.assertIn('float limit = NITRO_GX3D_STEREO_LIMIT * w;', prune_src)


if __name__ == '__main__':
    unittest.main()
