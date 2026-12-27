"""Verify front-to-back Early-Z opaque sorting, outlines-off polygon ID coalescing,
3-output 3D shader wiring, GPU_LOGICOP_COPY opaque passes, and VRAM promotion."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PORT = ROOT / "3ds_port"
P0001 = ROOT / "patches/port/0001-build-and-pak-system.patch"
P0004 = ROOT / "patches/port/0004-nitro-3d-geometry-engine.patch"
P0007 = ROOT / "patches/port/0007-resident-capture-and-lifecycle.patch"
P0009 = ROOT / "patches/port/0009-resident-pica200-compositor-and-3d.patch"


def apply_patch(cwd: Path, patch: Path, include: str | None = None) -> None:
    cmd = ["git", "apply"]
    if include is not None:
        cmd.append(f"--include={include}")
    cmd.append(str(patch))
    subprocess.run(cmd, cwd=cwd, check=True)


class OpaqueEarlyZTests(unittest.TestCase):
    def test_front_to_back_and_opaque_pid_coalescing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            inc = tree / "port/nitro/include"
            src = tree / "port/nitro/src"
            inc.mkdir(parents=True)
            src.mkdir(parents=True)
            for h in (PORT / "nitro/include").glob("*.h"):
                shutil.copy2(h, inc / h.name)
            shutil.copy2(PORT / "nitro/src/port_gx3d_vertex.c", src / "port_gx3d_vertex.c")
            apply_patch(tree, P0004, include="port/nitro/include/nitro_port_gx3d.h")
            apply_patch(tree, P0004, include="port/nitro/include/nitro_port_gx3d_vertex.h")
            apply_patch(tree, P0004, include="port/nitro/include/nitro_port_shadow.h")
            apply_patch(tree, P0004, include="port/nitro/src/port_gx3d_vertex.c")

            shutil.copy2(PORT / "nitro/src/port_gx3d.c", src / "port_gx3d.c")
            apply_patch(tree, P0004, include="port/nitro/src/port_gx3d.c")
            gx = (src / "port_gx3d.c").read_text()
            scenery = gx[gx.index("static const NitroGx3dTriangle *next_scenery("):gx.index("int NitroPort_Gx3dSameScenery(")]
            driver = tree / "test_earlyz.c"
            driver.write_text(
                r"""
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include "nitro_port_gx3d.h"
#include "nitro_port_gx3d_vertex.h"
#include "nitro_port_shadow.h"
""" + scenery + r"""

static NitroGx3dTriangle make_tri(uint32_t tex, uint32_t pal, uint32_t attr,
                                  uint32_t depth, int32_t clip_w, uint32_t key)
{
    NitroGx3dTriangle t;
    memset(&t, 0, sizeof(t));
    t.texture_param = tex;
    t.palette_base = pal;
    t.polygon_attr = attr;
    t.sort_key = key;
    for (int k = 0; k < 3; k++) {
        t.v[k].clip_w = clip_w;
        t.v[k].depth = depth;
        t.v[k].inv_w = clip_w > 0 ? 4096.0f / (float)clip_w : 1.0f;
        t.v[k].x = (int32_t)(k * 16);
        t.v[k].y = (int32_t)(k * 16);
        t.v[k].color = 0x7FFF;
    }
    return t;
}

int main(void)
{
    static NitroGx3dScene scene;
    static NitroGx3dBatch batches[32];
    {
        static NitroGx3dScene next;
        NitroShadowTriangle outside[2] = {0};
        scene.shadow_triangles = outside;
        scene.shadow_count = 1;
        scene.count = 1;
        next = scene;
        next.shadow_triangles = outside+1;
        next.count = 3;
        next.triangles[0].polygon_attr = NITRO_GX3D_ATTR_ACTOR;
        next.triangles[2].polygon_attr = NITRO_GX3D_ATTR_CONTACT;
        next.triangles[0].v[1].x = 37;
        assert(same_scenery(&scene,&next));
        outside[1].v[2].w = 1;
        assert(!same_scenery(&scene,&next));
        outside[1].v[2].w = 0;
        next.triangles[1].v[0].s = 1;
        assert(same_scenery(&scene,&next));
        scene.triangles[0].polygon_attr = next.triangles[1].polygon_attr = 31u<<16;
        scene.triangles[0].texture_param = next.triangles[1].texture_param = 0x4db31af4;
        outside[0].texture_param = outside[1].texture_param = 0x4db31af4;
        outside[0].v[0].t = 1;
        assert(same_scenery(&scene,&next));
        outside[0].texture_param = outside[1].texture_param = 0x2da116cc;
        assert(!same_scenery(&scene,&next));
        outside[0].v[0].t = 0;
        scene.triangles[0].texture_param = next.triangles[1].texture_param = 0x2da116cc;
        assert(!same_scenery(&scene,&next));
        next.triangles[1].v[0].s = 0;
        next.triangles[1].v[2].x = 1;
        assert(!same_scenery(&scene,&next));
        memset(&scene,0,sizeof(scene));
    }
    static uint16_t order[32], scratch[32];
    static int32_t at[32];
    size_t nb = 0, nt = 0;
    unsigned dropped = 0;
    {
        NitroShadowTriangle src[4] = {0};
        NitroShadowWindow win = {.sx=1, .left=-1, .right=1, .nearW=1, .farW=4, .valid=1};
        NitroGx3dGpuVertex dst[9];
        uint16_t indices[3];
        size_t runs;
        scene.shadow_triangles = src;
        scene.shadow_count = 4;
        scene.shadow_delta[0] = .5f;
        for (int i=0; i<4; ++i) for (int k=0; k<3; ++k)
            src[i].v[k] = (NitroShadowVertex){.x=8, .w=2};
        /* Offscreen wall, crossing triangle, aligned sun ray, expanded tree. */
        src[1].v[0].x = -8;
        src[2].v[1].y = 8;
        src[3].texture_param = 0x2da116cc;
        assert(NitroPort_Gx3dBuildShadowBatches(&scene, 6, dst, 9, batches, 32,
                                                &runs, &win, indices) == 9);
        assert(indices[0]==1 && indices[1]==2 && indices[2]==3);
        assert(dst[0].position[0]==-7.5f && dst[4].position[1]==8);
        assert(runs==2 && batches[0].first==6 && batches[1].first==12);
        memset(&scene, 0, sizeof(scene));
    }

    const uint32_t OPAQ = (31u << 16);
    const uint32_t DECAL = (31u << 16) | (1u << 14);
    const uint32_t TRANS = (15u << 16);
    const uint32_t TEX_FAR = (3u << 26) | 0x0100u;
    const uint32_t TEX_NEAR = (3u << 26) | 0x0200u;

    /* 1. Front-to-back batch and within-batch triangle ordering (Z-buffer). */
    memset(&scene, 0, sizeof(scene));
    scene.screen_width = 256;
    scene.screen_height = 192;
    scene.projection[11] = -4096;
    scene.count = 8;
    /* Far batch submitted first, near batch submitted second; within near batch,
     * far triangle submitted before near triangle; two coplanar triangles at
     * identical depth must stay in submission order; decal must remain last. */
    scene.triangles[0] = make_tri(TEX_FAR,  1, OPAQ,  0xF00000u, 4096, 0);
    scene.triangles[1] = make_tri(TEX_NEAR, 2, OPAQ,  0x800000u, 4096, 1);
    scene.triangles[2] = make_tri(TEX_NEAR, 2, OPAQ,  0x200000u, 4096, 2);
    scene.triangles[3] = make_tri(TEX_NEAR, 2, OPAQ,  0x200000u, 4096, 3);
    scene.triangles[4] = make_tri(TEX_FAR,  1, OPAQ,  0xD00000u, 4096, 4);
    scene.triangles[5] = make_tri(TEX_FAR,  1, DECAL, 0x100000u, 4096, 5);
    scene.triangles[6] = make_tri(TEX_NEAR, 2, TRANS | (1u << 24), 0x100000u, 4096, 6);
    scene.triangles[7] = make_tri(TEX_NEAR, 2, TRANS | (2u << 24), 0x100000u, 4096, 7);

    NitroPort_Gx3dOpaqueEdges = 0;
    NitroPort_Gx3dBuildPlan(&scene, 64, batches, 32, &nb, &dropped, order, scratch, at, &nt);
    assert(dropped == 0 && nt == 8);
    /* Near batch first (tris 2, 3 coplanar in order, then 1), then Far batch (4 before 0),
     * then DECAL (5), then 2 translucent batches keeping distinct polygon IDs (6, 7). */
    assert(nb == 5);
    assert(batches[0].texture_param == TEX_NEAR && batches[0].count == 9);
    assert(batches[1].texture_param == TEX_FAR  && batches[1].count == 6);
    assert(batches[2].texture_param == TEX_FAR  && (batches[2].polygon_attr & (1u << 14)));
    assert(batches[3].translucent == 1 && batches[4].translucent == 1);
    assert(order[0] == 2 && order[1] == 3 && order[2] == 1);
    assert(order[3] == 4 && order[4] == 0);
    assert(order[5] == 5);
    assert(order[6] == 6 && order[7] == 7);

    /* 2. Opaque polygon ID coalescing when outlines are off vs on. */
    memset(&scene, 0, sizeof(scene));
    scene.screen_width = 256;
    scene.screen_height = 192;
    scene.projection[11] = -4096;
    scene.disp3dcnt = 0x20u;   /* DS edge marking bit set */
    scene.count = 4;
    scene.triangles[0] = make_tri(TEX_NEAR, 1, OPAQ | (1u << 24), 0x400000u, 4096, 0);
    scene.triangles[1] = make_tri(TEX_NEAR, 1, OPAQ | (2u << 24), 0x400000u, 4096, 1);
    scene.triangles[2] = make_tri(TEX_NEAR, 1, OPAQ | (3u << 24), 0x400000u, 4096, 2);
    scene.triangles[3] = make_tri(TEX_NEAR, 1, OPAQ | (4u << 24), 0x400000u, 4096, 3);

    NitroPort_Gx3dOpaqueEdges = 0;
    NitroPort_Gx3dBuildPlan(&scene, 64, batches, 32, &nb, &dropped, order, scratch, at, &nt);
    assert(nb == 1 && batches[0].count == 12);

    NitroPort_Gx3dOpaqueEdges = 1;
    NitroPort_Gx3dBuildPlan(&scene, 64, batches, 32, &nb, &dropped, order, scratch, at, &nt);
    assert(nb == 4);

    /* 3. W-buffer front-to-back ordering uses clip_w. */
    memset(&scene, 0, sizeof(scene));
    scene.screen_width = 256;
    scene.screen_height = 192;
    scene.projection[11] = -4096;
    scene.swap_param = 2u;
    scene.count = 4;
    scene.triangles[0] = make_tri(TEX_FAR,  1, OPAQ, 0, 80000, 0);
    scene.triangles[1] = make_tri(TEX_NEAR, 2, OPAQ, 0, 20000, 1);
    scene.triangles[2] = make_tri(TEX_NEAR, 2, OPAQ, 0,  8000, 2);
    scene.triangles[3] = make_tri(TEX_FAR,  1, OPAQ, 0, 40000, 3);

    NitroPort_Gx3dOpaqueEdges = 0;
    NitroPort_Gx3dBuildPlan(&scene, 64, batches, 32, &nb, &dropped, order, scratch, at, &nt);
    assert(nb == 2);
    assert(batches[0].texture_param == TEX_NEAR);
    assert(order[0] == 2 && order[1] == 1 && order[2] == 3 && order[3] == 0);

    /* 4. Texcoord-generation bits (30-31) coalesce into one texture/batch. */
    memset(&scene, 0, sizeof(scene));
    scene.screen_width = 256;
    scene.screen_height = 192;
    scene.projection[11] = -4096;
    scene.count = 3;
    scene.triangles[0] = make_tri(TEX_NEAR | (0u << 30), 1, OPAQ, 0x400000u, 4096, 0);
    scene.triangles[1] = make_tri(TEX_NEAR | (1u << 30), 1, OPAQ, 0x400000u, 4096, 1);
    scene.triangles[2] = make_tri(TEX_NEAR | (2u << 30), 1, OPAQ, 0x400000u, 4096, 2);
    NitroPort_Gx3dBuildPlan(&scene, 64, batches, 32, &nb, &dropped, order, scratch, at, &nt);
    assert(nb == 1 && batches[0].count == 9 && batches[0].texture_param == TEX_NEAR);

    /* A near-edge bank can be shallower than one LCD pixel. Each copy
       of a shared corner must project identically across the diagonal. */
    scene.count = 2;
    scene.screen_width = 320;
    const int x[] = {36900, 34100, 34200, 36900, 34200, 37000};
    const int y[] = {6810, 6810, 6930, 6810, 6930, 6930};
    for (unsigned i = 0; i < 2; ++i) {
        NitroGx3dTriangle *t = &scene.triangles[i];
        *t = make_tri(TEX_NEAR | (1u << 16) | (1u << 20), 1,
                      OPAQ | (1u << 15), 0x400000u, 4096, i);
        for (unsigned j = 0; j < 3; ++j) {
            unsigned k = i*3 + j;
            t->v[j].x = x[k];
            t->v[j].y = y[k];
            t->v[j].clip_w = y[k] == 6810 ? 1275289 : 1221837;
            t->v[j].inv_w = 4096.0f / t->v[j].clip_w;
        }
    }
    for (unsigned w = 0; w <= 2; w += 2) {
        NitroGx3dGpuVertex out[6];
        float lo, hi;
        scene.swap_param = w;
        assert(NitroPort_Gx3dBuildBatchesDepthRangeCap(&scene, out, 6, batches, 32,
               &nb, &dropped, NULL, &lo, &hi, 0, NULL) == 6);
        assert(!memcmp(out[0].position, out[3].position, sizeof(out[0].position)));
        assert(!memcmp(out[2].position, out[4].position, sizeof(out[2].position)));
    }
    /* Same palette, distinct field owners. Preserve identity without changing texture keys. */
    scene.count = 3;
    scene.triangles[0] = make_tri(TEX_NEAR, (33u<<16)|2, OPAQ|NITRO_GX3D_ATTR_ACTOR, 0x200000, 4096, 0);
    scene.triangles[1] = make_tri(TEX_NEAR, (34u<<16)|2, OPAQ|NITRO_GX3D_ATTR_ACTOR, 0x200000, 4096, 1);
    scene.triangles[2] = make_tri(TEX_NEAR, (33u<<16)|2, TRANS|NITRO_GX3D_ATTR_CONTACT, 0x200000, 4096, 2);
    NitroPort_Gx3dBuildPlan(&scene, 64, batches, 32, &nb, &dropped, order, scratch, at, &nt);
    assert(nb == 3 && nt == 3);
    for (unsigned i=0;i<3;i++) assert(batches[i].palette_base == 2);
    assert((batches[0].polygon_attr & 0x3cf) == 129);
    assert((batches[1].polygon_attr & 0x3cf) == 130);
    assert((batches[2].polygon_attr & 0x3cf) == 129);
    return 0;
}
"""
            )
            exe = tree / "test_earlyz"
            subprocess.run(
                [
                    "cc", "-O2", "-Wall", "-Wextra", "-Werror",
                    f"-I{inc}", str(driver), str(src / "port_gx3d_vertex.c"), "-lm", "-o", str(exe),
                ],
                check=True,
            )
            subprocess.run([str(exe)], check=True)

    def test_pica_opaque_render_contracts(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            for rel, patch in [
                ("port/game/Makefile", P0001),
                ("port/game/resident/port_gx3d_pica.c", P0009),
                ("port/game/resident/port_compose_pica.c", P0009),
            ]:
                dst = tree / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(PORT / rel.removeprefix("port/"), dst)
                apply_patch(tree, patch, include=rel)
            apply_patch(tree, P0007, include="port/game/resident/gx3d_passthrough_3d.v.pica")

            mk = (tree / "port/game/Makefile").read_text()
            self.assertIn("gx3d_passthrough_3d.v.pica", mk)

            sh = (tree / "port/game/resident/gx3d_passthrough_3d.v.pica").read_text()
            self.assertIn(".out outtc0 texcoord0", sh)
            self.assertNotIn("outtc1", sh)

            pica = (tree / "port/game/resident/port_gx3d_pica.c").read_text()
            self.assertIn("C3D_ColorLogicOp(GPU_LOGICOP_COPY);", pica)
            self.assertIn("maybe_promote_vram(", pica)
            self.assertIn("NitroPort_Gx3dOpaqueEdges=sEdgesActive;", pica)
            self.assertIn("sProgram3dReady", pica)
            self.assertIn("build_mips_5551(", pica)
            self.assertIn("C3D_TexSetFilterMipmap(&e->tex,GPU_LINEAR);", pica)
            self.assertIn("TEX_MIP_VRAM_FLOOR", pica)
            self.assertIn("(void)texcache_ensure();", pica)
            self.assertNotIn("sFieldSamplers", pica)

            comp = (tree / "port/game/resident/port_compose_pica.c").read_text()
            self.assertIn("C3D_ColorLogicOp(GPU_LOGICOP_COPY);", comp)
            self.assertIn("u32 depthBank = (u32)sScreens[0].target[0]->frameBuf.depthBuf", comp)
            self.assertIn("skip 450 KB clear", comp)
            self.assertIn("sUpperPresentDropped", comp)
            self.assertIn("sSsaaDropScore", comp)
            self.assertIn("if (mid && aOnTop && need[0] && need[1] && has3dOf[0]", comp)

    def test_build_mips_5551(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            dst = tree / "port/game/resident/port_gx3d_pica.c"
            dst.parent.mkdir(parents=True)
            shutil.copy2(PORT / "game/resident/port_gx3d_pica.c", dst)
            apply_patch(tree, P0009, include="port/game/resident/port_gx3d_pica.c")
            pica = dst.read_text()
            start = pica.index("static void build_mips_5551(")
            end = pica.index("static void tex_commit(", start)
            fn_src = pica[start:end]

            driver = tree / "test_mips.c"
            driver.write_text(
                "#include <assert.h>\n"
                "#include <stdint.h>\n"
                "#include <stdlib.h>\n"
                "#include <string.h>\n"
                "typedef uint32_t u32;\n"
                "typedef struct { unsigned param, packed; struct { unsigned width, height; } tex; } TexEntry;\n"
                + fn_src
                + r"""
static inline uint16_t rgba5551(unsigned r, unsigned g, unsigned b, unsigned a)
{
    return (uint16_t)(((r & 31u) << 11) | ((g & 31u) << 6) | ((b & 31u) << 1) | (a & 1u));
}

int main(void)
{
    /* 1. Rectangular 64x128 (two mip levels -> 32x64, 16x32) + guard sentinel. */
    const unsigned w = 64, h = 128;
    const size_t l0 = w * h, l1 = l0 >> 2, l2 = l0 >> 4;
    const size_t tot = l0 + l1 + l2;
    uint16_t *buf = malloc((tot + 4) * sizeof(uint16_t));
    assert(buf != NULL);
    for (size_t i = 0; i < l0; i++) buf[i] = rgba5551(20, 10, 4, 1);
    buf[tot] = 0xA55Au;
    build_mips_5551(buf, w, h, 2);
    assert(buf[tot] == 0xA55Au);
    for (size_t i = l0; i < tot; i++) assert(buf[i] == rgba5551(20, 10, 4, 1));

    /* 2. Mixed cutout block: 2 opaque green + 2 transparent black -> opaque green
     * (no dark fringe); 1 opaque green + 3 transparent black -> transparent green. */
    for (size_t i = 0; i < l0; i++) buf[i] = 0u;
    buf[0] = rgba5551(0, 30, 0, 1);
    buf[1] = rgba5551(0, 30, 0, 1);
    buf[2] = rgba5551(0, 0, 0, 0);
    buf[3] = rgba5551(0, 0, 0, 0);
    buf[4] = rgba5551(0, 28, 0, 1);
    buf[5] = 0u; buf[6] = 0u; buf[7] = 0u;
    build_mips_5551(buf, w, h, 2);
    assert(buf[l0] == rgba5551(0, 30, 0, 1));
    assert(buf[l0 + 1] == rgba5551(0, 28, 0, 0));
    assert(buf[tot] == 0xA55Au);
    uint32_t *rgba = calloc(tot + 1, sizeof(*rgba));
    assert(rgba);
    rgba[tot] = 0xdeadbeefu;
    rgba[0] = 0x00ff00ffu;
    rgba[1] = rgba[2] = rgba[3] = 0xff000000u;
    rgba[4] = rgba[5] = 0x00ff0080u;
    for (size_t i = 64; i < 128; ++i) rgba[i] = 0x123456ffu;
    build_mips_rgba8(rgba, w, h, 2);
    /* Quarter coverage gets a six-step lift, then 35/255 gets four.
       Fully transparent and fully opaque pixels must stay at the endpoints. */
    assert(rgba[l0] == 0x00ff0046u);
    assert(rgba[l0 + 1] == 0x00ff0046u);
    assert((rgba[l0 + 2] & 255u) == 0u);
    assert(rgba[l0 + 16] == 0x123456ffu);
    assert(rgba[l0 + l1] == 0x00ff0027u);
    TexEntry e = {.param=1u<<16, .tex={8,8}};
    for (int i=0; i<64; ++i) rgba[i] = 0x2070eeffu;
    assert(sky_fill(&e,rgba) == 2);
    e.param = 0;
    assert(sky_fill(&e,rgba) == 0);
    e.param = 1u<<16;
    e.packed = 1;
    for (int i=0; i<64; ++i) buf[i] = rgba5551(26,27,30,1);
    assert(sky_fill(&e,buf) == 1);
    for (int i=0; i<64; ++i) buf[i] = rgba5551(26,27,30,0);
    assert(sky_fill(&e,buf) == 0);
    assert(rgba[tot] == 0xdeadbeefu);
    free(rgba);
    free(buf);
    return 0;
}
"""
            )
            exe = tree / "test_mips"
            subprocess.run(["cc", "-O2", "-Wall", "-Wextra", "-Werror", str(driver), "-o", str(exe)], check=True)
            subprocess.run([str(exe)], check=True)

    def test_sig_index_and_fast_rcpf_geo(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            dst = tree / "port/nitro/src/port_gx3d.c"
            dst.parent.mkdir(parents=True)
            shutil.copy2(PORT / "nitro/src/port_gx3d.c", dst)
            apply_patch(tree, P0004, include="port/nitro/src/port_gx3d.c")
            gx3d = dst.read_text()
            rcp_start = gx3d.index("static inline float fast_rcpf_geo(")
            rcp_end = gx3d.index("static void replay_blended(", rcp_start)
            sig_start = gx3d.index("#define MATCH_SIG_BUCKETS 256u")
            sig_end = gx3d.index("static unsigned motion_support(", sig_start)

            driver = tree / "test_match_idx.c"
            driver.write_text(
                "#include <assert.h>\n"
                "#include <math.h>\n"
                "#include <stdint.h>\n"
                "#include <string.h>\n"
                "#define MAX_RECORDS 2048\n"
                "typedef struct { uint32_t sig; } RecTag;\n"
                + gx3d[rcp_start:rcp_end]
                + gx3d[sig_start:sig_end]
                + r"""
int main(void)
{
    /* 1. fast_rcpf_geo accuracy across DS clip-space w0+w1 range. */
    float vals[] = { 1.0f, 4096.0f, 8192.0f, 65536.0f, 1e6f, 5e7f, 0.25f };
    for (size_t i = 0; i < sizeof(vals) / sizeof(vals[0]); i++) {
        float got = fast_rcpf_geo(vals[i]);
        float ref = 1.0f / vals[i];
        float rel = fabsf(got - ref) / ref;
        assert(rel < 5e-5f);
    }

    /* 2. build_sig_index visits identical matching indices in exact ascending order. */
    static RecTag P[1024];
    uint32_t rng = 0x12345678u;
    for (unsigned i = 0; i < 1024u; i++) {
        rng = rng * 1664525u + 1013904223u;
        P[i].sig = (rng & 31u) * 0x9E3779B9u;
    }
    build_sig_index(P, 1024u);
    assert(sig_start(P[1023].sig, 1024) == -1);
    for (unsigned i = 0; i < 1024; ++i) {
        int head = sig_start(P[i].sig, i);
        assert(head >= (int)(i & ~63u) && head <= (int)i);
    }
    for (unsigned t = 0; t < 64u; t++) {
        int lo = (int)((t * 17u) % 900u);
        int hi = lo + 128;
        if (hi > 1023) hi = 1023;
        uint32_t target = (t & 31u) * 0x9E3779B9u;
        int refList[256], gotList[256];
        int nr = 0, ng = 0;
        for (int q = lo; q <= hi; q++) {
            if (P[q].sig == target) refList[nr++] = q;
        }
        for (int q = sig_start(target, lo); q >= 0; q = sSigNext[q]) {
            if (q < lo) continue;
            if (q > hi) break;
            if (P[q].sig == target) gotList[ng++] = q;
        }
        assert(nr == ng);
        for (int k = 0; k < nr; k++) assert(refList[k] == gotList[k]);
    }
    return 0;
}
"""
            )
            exe = tree / "test_match_idx"
            subprocess.run(["cc", "-O2", "-Wall", "-Wextra", "-Werror", str(driver), "-lm", "-o", str(exe)], check=True)
            subprocess.run([str(exe)], check=True)

    def test_est_gpu_vblanks_and_ff_cadence(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            dst = tree / "port/game/resident/port_compose_pica.c"
            dst.parent.mkdir(parents=True)
            shutil.copy2(PORT / "game/resident/port_compose_pica.c", dst)
            apply_patch(tree, P0009, include="port/game/resident/port_compose_pica.c")
            src = dst.read_text()
            start = src.index("static u32 est_gpu_vblanks(")
            end = src.index("/* Drain the sample window", start)
            fn_src = src[start:end]

            driver = tree / "test_pacing.c"
            driver.write_text(
                "#include <assert.h>\n"
                "#include <stdint.h>\n"
                "typedef uint32_t u32;\n"
                "typedef uint64_t u64;\n"
                "#define SYSCLOCK_ARM11 268111856ULL\n"
                "static u64 sLastGpuTicks;\n"
                + fn_src
                + r"""
static u64 ms_ticks(double ms) { return (u64)(ms * ((double)SYSCLOCK_ARM11 / 1000.0)); }
int main(void)
{
    u64 vb = 1000000000ULL;
    /* Fast frame submitted 4 ms into V-blank with 5 ms GPU (+1 ms margin = 10 ms < 16.7 ms): 0 VBs */
    sLastGpuTicks = ms_ticks(5.0);
    assert(est_gpu_vblanks(vb + ms_ticks(4.0), vb) == 0u);
    /* Stairs mid frame submitted 9.5 ms into V-blank with 7.3 ms GPU (+1 ms margin = 17.8 ms > 16.7 ms): 1 VB */
    sLastGpuTicks = ms_ticks(7.3);
    assert(est_gpu_vblanks(vb + ms_ticks(9.5), vb) == 1u);
    /* Same GPU time right after V-blank (1 ms in + 7.3 + 1 = 9.3 ms < 16.7 ms): 0 VBs */
    assert(est_gpu_vblanks(vb + ms_ticks(1.0), vb) == 0u);
    /* Missing/earlier V-blank tick (runTick < vbTick after V-blank raced ahead): sinceVb = 0 */
    assert(est_gpu_vblanks(vb - ms_ticks(0.5), vb) == 0u);
    /* Uninitialized vbTick == 0 falls back safely to GPU-only estimate */
    assert(est_gpu_vblanks(vb + ms_ticks(12.0), 0u) == 0u);
    sLastGpuTicks = ms_ticks(18.0);
    assert(est_gpu_vblanks(vb + ms_ticks(1.0), 0u) == 1u);
    return 0;
}
"""
            )
            exe = tree / "test_pacing"
            subprocess.run(["cc", "-O2", "-Wall", "-Wextra", "-Werror", str(driver), "-o", str(exe)], check=True)
            subprocess.run([str(exe)], check=True)



if __name__ == "__main__":
    unittest.main()
