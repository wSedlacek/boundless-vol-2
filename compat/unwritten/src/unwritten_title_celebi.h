#ifndef UNWRITTEN_TITLE_CELEBI_H
#define UNWRITTEN_TITLE_CELEBI_H

#include "nnsys/gfd.h"
#include <stdlib.h>

typedef struct {
    u32 first, offset, width, height;
} CelebiMaterial;

typedef struct {
    u32 vertices, indices, pixels, frames;
    CelebiMaterial material[4];
    u16 texture[33792];
    u16 index[10674];
    s16 uv[2879][2];
    s16 pose[38][2879][3];
} CelebiIdle;

static CelebiIdle *sIdle;
static NNSGfdTexKey sIdleTexture;

static void Celebi_Free(void)
{
    if (sIdleTexture) NNS_GfdFreeTexVram(sIdleTexture);
    sIdleTexture = 0;
    free(sIdle);
    sIdle = NULL;
}

static void Celebi_Load(void)
{
    if (GFL_ArcSystemGetDataLength(ARCID_DEMO3D_RESOURCE, 620) != sizeof(*sIdle)) return;
    sIdle = malloc(sizeof(*sIdle));
    if (!sIdle) return;
    GFL_ArcSystemReadRange(sIdle, ARCID_DEMO3D_RESOURCE, 620, 0, sizeof(*sIdle));
    if (sIdle->vertices != 2879 || sIdle->indices != 10674 ||
        sIdle->pixels != 33792 || sIdle->frames != 38) {
        Celebi_Free();
        return;
    }
    sIdleTexture = NNS_GfdAllocTexVram(sizeof(sIdle->texture), FALSE, 0);
    if (!sIdleTexture) {
        Celebi_Free();
        return;
    }
    GX_BeginLoadTex();
    GX_LoadTex(sIdle->texture, NNS_GfdGetTexKeyAddr(sIdleTexture), sizeof(sIdle->texture));
    GX_EndLoadTex();
}

static void Unwritten_DrawCelebi(u32 tick)
{
    if (!sIdle) return;
    /* Every other 30 Hz source pose, interpolated at display rate. */
    unsigned frame = (tick / 4) % sIdle->frames;
    unsigned next = (frame + 1) % sIdle->frames;
    unsigned t = tick % 4;
    for (unsigned m = 0; m < 4; m++) {
        const CelebiMaterial *mat = &sIdle->material[m];
        unsigned end = m == 3 ? sIdle->indices : mat[1].first;
        G3_TexImageParam(GX_TEXFMT_DIRECT, GX_TEXGEN_TEXCOORD, __builtin_ctz(mat->width) - 3,
                         __builtin_ctz(mat->height) - 3, GX_TEXREPEAT_ST, m == 3 ? GX_TEXFLIP_NONE : GX_TEXFLIP_S, 0,
                         NNS_GfdGetTexKeyAddr(sIdleTexture) + mat->offset * 2);
        G3_PolygonAttr(GX_LIGHTMASK_NONE, GX_POLYGONMODE_MODULATE, GX_CULL_BACK, 1, 31, 0);
        G3_Begin(GX_BEGIN_TRIANGLES);
        G3_Color(GX_RGB(31,31,31));
        for (unsigned i = mat->first; i < end; i++) {
            unsigned id = sIdle->index[i];
            const s16 *a = sIdle->pose[frame][id], *b = sIdle->pose[next][id];
            G3_TexCoord(sIdle->uv[id][0] * 256, sIdle->uv[id][1] * 256);
            G3_Vtx(a[0] + (b[0]-a[0]) * (int)t / 4, a[1] + (b[1]-a[1]) * (int)t / 4,
                   a[2] + (b[2]-a[2]) * (int)t / 4);
        }
        G3_End();
    }
}
#endif
