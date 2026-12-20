/* Boundless v1.1 Vol. I move scripts and B2MA v4 animation tracks.
 * Read the data in the supplied NARC, never execute the NDS overlay code. */
#include "bb2_move_animation.h"
#include "battle/view/view_multi_cell_sprite.h"
#include "constants/arc.h"
#include "constants/moves.h"
#include "gfl/archive/archive_arc_tool.h"
#include "move_effect/move_effect_battle_view_effect.h"
#include "nitro_port_wide.h"
#include "nnsys/g3d.h"
#include "nnsys/gfd.h"
#include "system/sound/sound_system.h"
#include <stdlib.h>
#include <string.h>

#define ARC ARCID_BTLV_EFFVM_MOVE_SCRIPTS

void bb2_animation_route(u16 id, u16 *base, u16 *script) {
    static Bb2MoveRoute routes[BB2_ANIM_TABLE_ROWS];
    static BOOL loaded;
    if (!loaded && id > MOVE_FUSION_BOLT) {
        u32 len = GFL_ArcSystemGetDataLength(ARC, BB2_ANIM_TABLE_FILE);
        /* The original Boundless module has a shorter, terminated table.
         * Vol. I retains it but redirects the NDS hook to a larger table. */
        u32 offset = len >= BB2_ANIM_TABLE_OFFSET + sizeof(routes) ? BB2_ANIM_TABLE_OFFSET : 15312;
        if (len >= offset + sizeof(routes)) {
            GFL_ArcSystemReadRange(routes, ARC, BB2_ANIM_TABLE_FILE, offset, sizeof(routes));
            if (routes[0].move != 562 || routes[0].script != 601)
                memset(routes, 0, sizeof(routes));
        }
        loaded = TRUE;
    }
    bb2_resolve_route(routes, id, base, script);
}

typedef struct {
    NNSGfdTexKey tex;
    NNSGfdPlttKey pal;
    u32 format;
} Sheet;

typedef struct {
    VecFx32 offset, scale, rotation;
    int x, y;
    u8 alpha;
    BOOL saved, hidden;
} Actor;

static struct {
    u8 *data;
    Sheet sheet, bg[3];
    Actor actor[2];
    u32 side, frame, tick, pos[2];
} anim;

static const Bb2Animation *header(void) { return (const Bb2Animation *)anim.data; }

static void release(Sheet *s) {
    if (s->tex) NNS_GfdFreeTexVram(s->tex);
    if (s->pal) NNS_GfdFreePlttVram(s->pal);
}

void bb2_animation_stop(void) {
    if (!anim.data) return;
    for (int i = 2; i >= 0; --i) release(&anim.bg[i]);
    release(&anim.sheet);
    free(anim.data);
    memset(&anim, 0, sizeof(anim));
}

static BOOL upload(Sheet *s, u32 format, u32 pixels, u32 bytes, u32 palette, u32 colors) {
    if (!bytes) return TRUE;
    s->format = format;
    s->tex = NNS_GfdAllocTexVram(bytes, FALSE, 0);
    s->pal = NNS_GfdAllocPlttVram(colors, FALSE, 0);
    if (!s->tex || !s->pal) return FALSE;
    GX_BeginLoadTex();
    GX_LoadTex(anim.data + pixels, NNS_GfdGetTexKeyAddr(s->tex), bytes);
    GX_EndLoadTex();
    GX_BeginLoadTexPltt();
    GX_LoadTexPltt(anim.data + palette, NNS_GfdGetPlttKeyAddr(s->pal), colors);
    GX_EndLoadTexPltt();
    return TRUE;
}

static void play_cues(void) {
    const u8 *p = anim.data + header()->sound[anim.side];
    const Bb2Cue *cue = (const Bb2Cue *)(p + 4);
    for (u32 i = 0; i < *(const u32 *)p; ++i, ++cue) {
        if (cue->frame != anim.frame) continue;
        if (cue->sequence == 0xffff) {
            if (anim.pos[0] < 8)
                BattleViewMultiCellSprite_PlayCry(BattleViewEffect_GetMultiCellSprite(), anim.pos[0],
                                                  cue->pitch * 0x51ec / 64, 0, 0, 0, 1);
        } else {
            GFL_SoundSEPlay(cue->sequence);
        }
    }
}

static BOOL advance(VM *vm, void *env) {
    (void)vm; (void)env;
    if (!anim.data) return TRUE;
    if (++anim.tick < header()->ticks) return FALSE;
    anim.tick = 0;
    if (++anim.frame == header()->frames[anim.side]) {
        bb2_animation_stop();
        return TRUE;
    }
    play_cues();
    return FALSE;
}

BOOL bb2_animation_start(VM *vm, u32 attacker, u32 defender) {
    u32 id = VM_Read32(vm);
    bb2_animation_stop();
    if (!bb2_asset_id(id)) return FALSE;
    u32 len = GFL_ArcSystemGetDataLength(ARC, id);
    if (len < sizeof(Bb2Animation) || len > 256 * 1024) return FALSE;
    anim.data = malloc(len);
    if (!anim.data) return FALSE;
    GFL_ArcSystemRead(anim.data, ARC, id);
    const Bb2Animation *a = header();
    if (!bb2_animation_valid(a, len)) goto fail;
    anim.pos[0] = attacker;
    anim.pos[1] = defender;
    anim.side = (attacker & 1) && a->frames[1];
    if (!upload(&anim.sheet, a->format, a->pixels, a->bytes, a->palette, a->colors)) goto fail;
    const Bb2Backdrop *bg = (const Bb2Backdrop *)(anim.data + a->backgrounds);
    for (unsigned i = 0; i < a->layers; ++i)
        if (!upload(&anim.bg[i], bg[i].format, bg[i].pixels, bg[i].bytes, bg[i].palette,
                    bg[i].colors & 0xffff)) goto fail;
    play_cues();
    VM_SetNativeCallback(vm, advance);
    return TRUE;
fail:
    bb2_animation_stop();
    return FALSE;
}

static const Bb2Object *objects(unsigned *count) {
    const Bb2Animation *a = header();
    const Bb2Frame *frames = (const Bb2Frame *)(anim.data + a->track[anim.side]);
    *count = frames[anim.frame].count;
    return (const Bb2Object *)(frames + a->frames[anim.side]) + frames[anim.frame].first;
}

/* Project the actual battlers so double and triple battles follow their
 * camera. The authoring canvas is 512x384, with two fixed actor origins. */
static void locate(int side) {
    Actor *actor = &anim.actor[side];
    int pos = anim.pos[side];
    if (pos >= 8) pos = anim.pos[0] ^ 1;
    actor->x = (pos & 1) ? 192 : 64;
    actor->y = (pos & 1) ? 64 : 128;
    if (pos < 8) {
        VecFx32 world;
        BattleViewMultiCellSprite_GetDefaultPosition(BattleViewEffect_GetMultiCellSprite(), &world, pos);
        int x, y;
        NNS_G3dWorldPosToScrPos(&world, &x, &y);
        if (x >= -64 && x <= 320 && y >= -64 && y <= 256) {
            actor->x = x;
            actor->y = y - ((pos & 1) ? 24 : 40);
        }
    }
}

static void position(const Bb2Object *o, int *x, int *y) {
    Actor *a = &anim.actor[0], *b = &anim.actor[1];
    switch (o->flags & 3) {
    case 1: *x = b->x + (o->x-384)/2; *y = b->y + (o->y-96)/2; break;
    case 2: *x = a->x + (o->x-128)/2; *y = a->y + (o->y-224)/2; break;
    case 3:
        *x = a->x + (o->x-128)*(b->x-a->x)/256;
        *y = a->y + (o->y-224)/2 + (o->x-128)*(b->y-a->y+64)/256;
        break;
    default: *x = o->x/2; *y = o->y/2; break;
    }
}

void bb2_animation_pose(MultiCellSprite *sprite, int pos, BOOL restore) {
    if (!anim.data || !sprite || pos < 0 || pos >= 8) return;
    int side = pos == anim.pos[0] ? 0 : pos == anim.pos[1] ? 1 : -1;
    if (side < 0) return;
    Actor *actor = &anim.actor[side];
    if (restore) {
        if (!actor->saved) return;
        MultiCellSprite_SetPositionOffset(sprite, &actor->offset);
        MultiCellSprite_SetScaleOffset(sprite, &actor->scale);
        MultiCellSprite_SetRotation(sprite, &actor->rotation);
        MultiCellSprite_SetAlpha(sprite, actor->alpha);
        if (!actor->hidden) MultiCellSprite_Show(sprite);
        actor->saved = FALSE;
        return;
    }
    unsigned count;
    const Bb2Object *o = objects(&count);
    for (unsigned j = 0; j < count; ++j, ++o) {
        if (o->cell != 255-side) continue;
        MultiCellSprite_GetPositionOffset(sprite, &actor->offset);
        MultiCellSprite_GetScaleOffset(sprite, &actor->scale);
        MultiCellSprite_GetRotation(sprite, &actor->rotation);
        actor->alpha = MultiCellSprite_GetAlpha(sprite);
        actor->hidden = MultiCellSprite_IsHidden(sprite);
        actor->saved = TRUE;
        if (o->opacity < 8 || !o->sx || !o->sy) {
            MultiCellSprite_Hide(sprite);
            break;
        }
        VecFx32 scale = actor->scale, rot = actor->rotation, off = actor->offset;
        int x,y;
        position(o, &x, &y);
        off.x += (x-actor->x)*FX32_ONE/16;
        off.y -= (y-actor->y)*FX32_ONE/16;
        scale.x = scale.x * o->sx / 100 * ((o->flags & 4) ? -1 : 1);
        scale.y = scale.y * o->sy / 100;
        rot.z += (int)(o->angle * 65536u / 360) * FX32_ONE;
        MultiCellSprite_SetPositionOffset(sprite, &off);
        MultiCellSprite_SetScaleOffset(sprite, &scale);
        MultiCellSprite_SetRotation(sprite, &rot);
        MultiCellSprite_SetAlpha(sprite, actor->alpha * o->opacity / 255);
        break;
    }
}

static void vertex(int u, int v, int x, int y) {
    G3_TexCoord(u*FX32_ONE, v*FX32_ONE);
    G3_Vtx(x,y,0);
}

static void quad(const Sheet *s, const Bb2Cell *c, int alpha, int id, u16 color) {
    if (alpha < 8) return;
    u32 f = s->format;
    if (f) {
        G3_TexImageParam((f>>26)&7, GX_TEXGEN_TEXCOORD, (f>>20)&7, (f>>23)&7,
                         GX_TEXREPEAT_NONE, GX_TEXFLIP_NONE, (f>>29)&1, NNS_GfdGetTexKeyAddr(s->tex));
        G3_TexPlttBase(NNS_GfdGetPlttKeyAddr(s->pal), (f>>26)&7);
    } else {
        G3_TexImageParam(0,0,0,0,0,0,0,0);
    }
    G3_PolygonAttr(GX_LIGHTMASK_NONE, GX_POLYGONMODE_MODULATE, GX_CULL_NONE, id,
                   alpha >= 248 ? 30 : alpha>>3, 0);
    G3_Begin(GX_BEGIN_QUADS);
    G3_Color(color);
    vertex(c->x,c->y,c->left,c->top);
    vertex(c->x,c->y+c->h,c->left,c->bottom);
    vertex(c->x+c->w,c->y+c->h,c->right,c->bottom);
    vertex(c->x+c->w,c->y,c->right,c->top);
    G3_End();
}

static u16 rgb555(const u8 *rgb) {
    return (rgb[0] >> 3) | ((rgb[1] >> 3) << 5) | ((rgb[2] >> 3) << 10);
}

/* The two scene tracks are tiled separately behind and over the battlers.
 * Layer 254 encodes a solid RGB wash directly in the frame record. */
static void draw_layer(const Bb2Layer *layer, BOOL front) {
    static const Sheet solid = {0};
    const Sheet *sheet = &solid;
    int width = 256, height = 192, x = 0, y = 0;
    u16 color = 0x7fff;
    if (layer->opacity < 8 || layer->layer == 255) return;
    if (layer->layer == 254) {
        color = rgb555((const u8 *)layer + 4);
    } else {
        if (layer->layer >= header()->layers) return;
        const Bb2Backdrop *bg = (const Bb2Backdrop *)(anim.data + header()->backgrounds) + layer->layer;
        sheet = &anim.bg[layer->layer];
        width = bg->width;
        height = bg->height;
        if (width < 8 || height < 8) return;
        x = (layer->x >> 1) % width;
        y = (layer->y >> 1) % height;
        if (x > 0) x -= width;
        if (y > 0) y -= height;
        if (!bg->format) color = bg->colors >> 16;
    }
    Bb2Cell rect = {0, 0, width, height, -4096, 4096, 4096, -4096};
    /* Expand only the backdrop. Sprites retain their DS aspect ratio and
     * continue to follow the projected battlers in widescreen. */
    int pixelWidth = FX32_ONE * (128 + NitroPort_WideScreenExtra()) / 128;
    for (int top = y; top < 192; top += height) {
        for (int left = x; left < 256; left += width) {
            G3_Identity();
            G3_Translate((left + width/2 - 128)*pixelWidth, (96 - top - height/2)*FX32_ONE,
                         (front ? -3 : -64)*FX32_ONE);
            G3_Scale(width*pixelWidth/2, height*FX32_ONE/2, FX32_ONE);
            quad(sheet, &rect, layer->opacity, 38+front, color);
            if (sheet->format && layer->tint[3]) {
                G3_Translate(0, 0, FX32_ONE/2);
                quad(&solid, &rect, layer->opacity * layer->tint[3] / 255, 36+front, rgb555(layer->tint));
            }
        }
    }
}

void bb2_animation_draw(BOOL front) {
    if (!anim.data) return;
    const Bb2Animation *a = header();
    if (!front) {
        locate(0);
        locate(1);
    }
    NNS_G3dGeFlushBuffer();
    G3_MtxMode(GX_MTXMODE_PROJECTION);
    G3_PushMtx();
    G3i_OrthoW_(96*FX32_ONE,-96*FX32_ONE,-128*FX32_ONE,128*FX32_ONE,FX32_ONE,512*FX32_ONE,FX32_ONE,TRUE,NULL);
    G3_MtxMode(GX_MTXMODE_TEXTURE);
    G3_Identity();
    G3_MtxMode(GX_MTXMODE_POSITION_VECTOR);
    G3_PushMtx();
    const Bb2Layer *layer = (const Bb2Layer *)(anim.data + a->scene[anim.side]) + 2*anim.frame + front;
    draw_layer(layer, front);
    const Bb2Cell *atlas = (const Bb2Cell *)(anim.data + a->atlas);
    unsigned count;
    const Bb2Object *o = objects(&count);
    for (unsigned j = 0; j < count; ++j, ++o) {
        if (o->cell >= a->cells || !a->bytes || !!(o->flags & 8) != front || !o->opacity) continue;
        int x, y;
        position(o,&x,&y);
        G3_Identity();
        G3_Translate((x-128)*FX32_ONE,(96-y)*FX32_ONE,(front ? -2 : -60)*FX32_ONE);
        u16 angle = o->angle * 65536u / 360;
        G3_RotZ(FX_SinIdx(angle), FX_CosIdx(angle));
        /* Atlas cell ltrb is normalized to [-2048, 2048] (span 1.0 = a->size DS px),
         * matching NDS a/0/6/5[1016]'s FX_Div(a->size * o->sx, 100) scale. */
        int unit = a->size * FX32_ONE;
        G3_Scale(unit*o->sx/100*((o->flags & 4) ? -1 : 1),unit*o->sy/100,FX32_ONE);
        quad(&anim.sheet, atlas+o->cell, o->opacity, 40+(o->order & 15), 0x7fff);
    }
    G3_PopMtx(1);
    G3_MtxMode(GX_MTXMODE_PROJECTION);
    G3_PopMtx(1);
    G3_MtxMode(GX_MTXMODE_POSITION_VECTOR);
}
