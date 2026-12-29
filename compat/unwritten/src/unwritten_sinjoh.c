#include "unwritten_fracture.h"
#include "field/actor/actor.h"
#include "field/actor/actor_internal.h"
#include "field/effect/effect.h"
#include "field/map/map.h"
#include "field/player/player.h"
#include "gfl/g3d/g3d_system.h"
#include "nitro/fx.h"
#include "nnsys/g3d.h"

typedef struct {
    G3DResource *resources[3];
    G3DModel *model;
    G3DAnimation *animations[2];
    G3DActor *actor;
} ShadowPose;

typedef struct {
    ShadowPose poses[2];
    unsigned tick;
} SinjohShadow;

_Static_assert(sizeof(SinjohShadow) <= sizeof(((FieldEffectTask *)0)->work), "Sinjoh effect exceeds task storage");

static void load_pose(ShadowPose *s, ArcTool *arc, unsigned first)
{
    for (unsigned i = 0; i < 3; i++) {
        s->resources[i] = GFL_G3DSystemReadArcToolResource(arc, first + i);
        if (!s->resources[i]) return;
        if (i == 0) GFL_G3DResourceUploadTexData(s->resources[i]);
    }
    s->model = GFL_G3DMdlCreate(s->resources[0], 0, s->resources[0]);
    if (!s->model) return;
    NNS_G3dMdlSetMdlFogEnableFlagAll(GFL_G3DMdlGetEngineModel(s->model)->resMdl, FALSE);
    for (unsigned i = 0; i < 2; i++) {
        s->animations[i] = GFL_G3DAnimCreate(s->model, s->resources[i + 1], 0);
        if (!s->animations[i]) return;
    }
    s->actor = GFL_G3DActorCreate(s->model, s->animations, 2);
    if (s->actor) {
        GFL_G3DActorBindAnim(s->actor, 0);
        GFL_G3DActorBindAnim(s->actor, 1);
    }
}

static void shadow_init(FieldEffectTask *task, void *work)
{
    SinjohShadow *shadow = work;
    ArcTool *arc = FieldEffects_GetArc(FieldEffects_GetObjectParam(task));
    if (!arc) return;
    load_pose(&shadow->poses[0], arc, 195);
    load_pose(&shadow->poses[1], arc, 198);
}

static void free_pose(ShadowPose *s)
{
    if (s->actor) GFL_G3DActorFree(s->actor);
    if (s->model) GFL_G3DMdlFree(s->model);
    for (unsigned i = 0; i < 2; i++)
        if (s->animations[i]) GFL_G3DAnimFree(s->animations[i]);
    if (s->resources[0]) GFL_G3DResourceFreeTexData(s->resources[0]);
    for (unsigned i = 0; i < 3; i++)
        if (s->resources[i]) GFL_G3DResourceFree(s->resources[i]);
}

static void shadow_delete(FieldEffectTask *task, void *work)
{
    SinjohShadow *shadow = work;
    (void)task;
    free_pose(&shadow->poses[1]);
    free_pose(&shadow->poses[0]);
}

enum { SPREAD_TICKS = 64, WINDUP_TICKS = 30, LUNGE_TICKS = 12 };

static void shadow_update(FieldEffectTask *task, void *work)
{
    SinjohShadow *shadow = work;
    unsigned tick = ++shadow->tick;
    if (tick > SPREAD_TICKS + WINDUP_TICKS + LUNGE_TICKS + 30) {
        FieldEffects_DeleteObject(task);
        return;
    }
    bool strike = tick > SPREAD_TICKS;
    G3DActor *actor = shadow->poses[strike].actor;
    if (!actor) return;
    unsigned pose;
    if (!strike) {
        pose = tick * 120 / SPREAD_TICKS;
    } else {
        // The final twelve frames of the Spear Pillar animation carry the whole lunge.
        tick -= SPREAD_TICKS;
        pose = tick <= WINDUP_TICKS ? tick * 228 / WINDUP_TICKS : 228 + tick - WINDUP_TICKS;
        if (pose > 240) pose = 240;
    }
    fx32 frame = pose * FX32_ONE;
    GFL_G3DActorSetAnimFrame(actor, 0, &frame);
    GFL_G3DActorSetAnimFrame(actor, 1, &frame);
}

static void shadow_draw(FieldEffectTask *task, void *work)
{
    SinjohShadow *shadow = work;
    unsigned tick = shadow->tick;
    G3DActor *actor = shadow->poses[tick > SPREAD_TICKS].actor;
    if (!actor) return;
    SRTMatrix transform = {0};
    MTX_Identity33_(&transform.rotation);
    FieldEffects_GetObjectPosition(task, &transform.translation);
    int dive = (int)tick - SPREAD_TICKS - WINDUP_TICKS;
    if (dive < 0) dive = 0;
    if (dive > LUNGE_TICKS) dive = LUNGE_TICKS;
    transform.translation.z -= (25 - dive) * FX32_ONE;
    transform.translation.y += (14 - dive) * FX32_ONE;
    transform.scale.x = transform.scale.y = transform.scale.z = FX32_ONE / 2;
    if (tick < 16) {
        transform.translation.y -= (16 - tick) * FX32_ONE;
        transform.scale.y = (tick + 1) * FX32_ONE / 32;
    }
    GFL_G3DSystemDrawObj(actor, &transform);
}

static const FieldEffectTaskVTable shadow_effect = {
    sizeof(SinjohShadow), shadow_init, shadow_delete, shadow_update, shadow_draw,
};

u16 unwritten_sinjoh_lunge(Field *field)
{
    FieldPlayer *player = Field_GetPlayer(field);
    FieldActor *actor = player ? FieldPlayer_GetActor(player) : NULL;
    if (!actor) return 0;
    FieldEffects *effects = Field_GetFieldEffects(field);
    return effects && FieldEffects_TCBCreate(effects, &shadow_effect, &actor->wPosition,
                                            0, effects, 0);
}
