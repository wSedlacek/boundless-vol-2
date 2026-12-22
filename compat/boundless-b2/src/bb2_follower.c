/*
 * Boundless Black 2 — Native Following Pokémon Subsystem (AL4_0x0220BE20..0x0220FA00)
 *
 * Ports the full Boundless Black 2 follower engine cleanly in native 3DS C:
 *  - Zone allowlist, EventWork 0x5004/0x5005/0x5006 & talk script 0x2A63
 *  - Lead party Pokémon tracking, 32x32 (0x200B) / 64x64 (0x200C) template
 *    selection, live sprite refresh & billboard material cache eviction
 *  - Grid queue, smooth mid-frame interpolation, 2-tile ledge jump trail replay,
 *    large-sprite pushback, rail following, cutscene obstacle sidestepping
 *  - Custom 2-frame follower billboard renderer with camera depth/stair bias
 *  - Pokéball recall/release 3D VFX (FieldEffects files 187..189)
 *  - Interactive reaction/emote rule engine & 2-frame 3D emote bubbles (files 159..194)
 */

#include "bb2_follower.h"
#include "bb2_compat.h"
#include "bb2_ext_save.h"
#include "bb2_overworld.h"

#include "types.h"
#include "constants/directions.h"
#include "constants/pokemon.h"
#include "field/actor/actor.h"
#include "field/actor/actor_internal.h"
#include "field/actor/actor_pair_system.h"
#include "field/camera/camera.h"
#include "field/effect/effect.h"
#include "field/field_internal.h"
#include "field/map/map.h"
#include "field/map/map_attribute.h"
#include "field/player/player.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/g3d/g3d_billboard.h"
#include "gfl/g3d/g3d_system.h"
#include "gfl/gfl_gf_standard.h"
#include "gfl/gfl_random.h"
#include "gfl/gfl_rtc_cache.h"
#include "gfl/heap/heap.h"
#include "nitro/fx.h"
#include "nitro/mi.h"
#include "nnsys/g3d.h"
#include "pml/pml_pokemon_party.h"
#include "system/game/game_data.h"
#include "system/game/game_event.h"
#include "system/game/game_event_work.h"
#include "system/game/game_system.h"
#include "system/sound/sound_system.h"

#include <string.h>

/* Exposed stock helpers (made non-static in patch 0011) */
extern void BillboardActorSystem_TransferFace(BillboardActorSystem *sys, BillboardActorTexMat *texMat, u16 face);
extern BOOL FieldBillboardActor_FindCachedObjMat(FieldBillboardActor *billboardActor, u16 objCode, u16 *mat,
                                                 u16 *flags);
extern void FieldBillboardActor_UnloadCachedMaterial(FieldBillboardActor *billboardActor, u16 objCode);
extern void RailActorAnim_AddHeightOffset(FieldActor *actor, VecFx32 *pos);
extern void RailActor_UpdateVisibilityAndAnimation(FieldActor *actor, BillboardActorSystem *sys, u16 index,
                                                   BOOL changed, BOOL flag);
extern void FieldEffectEmotionBubble_UpdateHeldTask(FieldEffectTask *task, void *work);
extern void FieldEffectEmotionBubble_DrawTask(FieldEffectTask *task, void *work);
extern GameEventReturnCode EventMapChangeQuicksand_Callback(GameEvent *event, u32 *state, void *data);
extern BOOL GameEvent_HasCallbackInChain(GameEvent *event, GameEventCallback callback, u32 maxDepth);

/* Exposed stock actor.c helper (from patch 0007) */
extern BOOL bb2_actor_has_free_slot(MMSystem *system);

#define BB2_FOLLOWER_UID              0x00F0u
#define BB2_FOLLOWER_OBJ_NORMAL       0x200Bu
#define BB2_FOLLOWER_OBJ_LARGE        0x200Cu
#define BB2_FOLLOWER_GFX_BASE         0x03CFu
#define BB2_FOLLOWER_TALK_SCRIPT      0x2A63u

#define BB2_WORK_FOLLOWER_TOGGLE      0x5004u
#define BB2_WORK_FOLLOWER_REL_DIR     0x5005u
#define BB2_WORK_FOLLOWER_EMOTE_CMD   0x5006u

#define BB2_AL4_MOOD_RANGES           0x0220F650u
#define BB2_AL4_FRIEND_RANGES         0x0220F664u
#define BB2_AL4_SPECIES_GROUP_RANGES  0x0220F678u
#define BB2_AL4_EMOTE_FILES           0x0220F682u
#define BB2_AL4_NATURE_GROUPS         0x0220F708u
#define BB2_AL4_TERRAIN_CATS          0x0220F721u
#define BB2_AL4_FACE_CATS             0x0220F744u
#define BB2_AL4_ZONE_ALLOWLIST        0x0220FEFCu

static const s8 kCardDx[4] = { 0, 0, -1, 1 };
static const s8 kCardDz[4] = { -1, 1, 0, 0 };

typedef struct {
    s16 x;
    s16 z;
} Bb2GridXZ;

typedef struct {
    u8 action; /* 0=idle, 1=spawn, 2=step, 3=reset */
    s16 targetX;
    s16 targetZ;
} Bb2QueueStepResult;

typedef struct {
    s16 lastPlayerX;
    s16 lastPlayerZ;
    Bb2GridXZ ring[8];
    u32 gen;
    u16 species;
    u16 form;
    u8 initialized;
    u8 spawned;
    u8 head;
    u8 count;
} Bb2FollowerGridQueue;

typedef struct {
    fx32 worldX;
    fx32 worldY;
    fx32 worldZ;
    fx32 jumpOffsetY;
    s16 gridX;
    s16 gridZ;
    u16 drawStatus;
    u8 faceDir;
    u8 isJumping;
} Bb2PlayerTrailSample;

typedef struct {
    fx32 x;
    fx32 y;
    fx32 z;
    u32 dir;
} Bb2RailTrailSample;

typedef struct {
    u16 animId;
    u16 msgId;
    u16 cryFlag;
    u8 emoteId;
    u8 pad;
} Bb2ReactionStep;

typedef struct {
    Bb2ReactionStep steps[5];
    u32 hasBranch;
    u16 yesNextId;
    u16 noNextId;
    s8 friendshipDelta;
    s8 moodDelta;
    u16 pad;
} Bb2ReactionSeq;

typedef struct {
    u8 dirCmd;
    u8 duration;
    s8 dx;
    s8 dy;
    s8 dz;
    u8 playCry;
    u16 pad;
} Bb2ReactionKeyframe;

typedef struct {
    u8 hasItem;        /* +0x00 */
    u8 itemKind;       /* +0x01 (8=none, 4=item, 6=berry 149..212) */
    u8 hpBracket;      /* +0x02 (1..5) */
    u8 statusKind;     /* +0x03 (1=ok, 2=brn, 3=frz, 4=par, 5=psn/tox, 8=slp) */
    u8 type1;          /* +0x04 (type+1) */
    u8 type2;          /* +0x05 (type+1) */
    u8 happiness;      /* +0x06 */
    u8 natureGroup;    /* +0x07 */
    u8 genderCat;      /* +0x08 (1=male/genderless? 1+(gender!=0)) */
    u8 speciesGroup;   /* +0x09 */
    u8 nearbyNpcs;     /* +0x0A (0..5) */
    u8 weatherCat;     /* +0x0B */
    u8 terrainCat;     /* +0x0C */
    u8 isWaterTile;    /* +0x0D (1=no, 2=yes) */
    u8 timeOfDay;      /* +0x0E (1..5) */
    u8 facingCat;      /* +0x0F (1..4) */
    s8 mood;           /* +0x10 */
    u8 pad11;          /* +0x11 */
    u16 zoneRuleGroup; /* +0x12 */
    u16 zoneTag;       /* +0x14 */
} Bb2ReactionContext;

typedef struct {
    u16 index;
    u8 dir;
    u8 frame;
    u32 unk4;
    u32 unk8;
} Bb2RailNpcWork;

/* Mirrors stock effect_emotion_bubble.c layout so stock UpdateHeldTask/DrawTask work directly */
typedef struct {
    FieldEffects *effects;
    G3DResource *resources[4];
    G3DModel *models[4];
    G3DActor *actors[4];
    u16 depthOffset;
} Bb2EmotionBubbleRes;

typedef struct {
    u32 kind;
    BOOL playSE;
    Bb2EmotionBubbleRes *emotionBubble;
    FieldActor *actor;
    FieldActorIdentity identity;
    Field *field;
} Bb2EmotionBubbleParams;

typedef struct {
    Bb2EmotionBubbleParams params;
    u32 state;
    int timer;
    BOOL done;
    fx32 height;
    fx32 speed;
    /* Extended fields for follower custom bubble */
    Bb2EmotionBubbleRes localBubble;
    u32 animTick;
    u8 emoteId;
    u8 phase;
    u16 pad;
} Bb2FollowerEmoteTaskWork;

typedef struct {
    FieldEffects *effects;
    G3DResource *resources[3];
    G3DModel *models[2];
    G3DAnimation *anim;
    G3DActor *actors[2];
    u32 mode;   /* 0=recall, 1=release */
    u32 timer;
} Bb2PokeballEffectWork;

typedef struct {
    u32 lastZoneId;
    u32 tempRecallZoneId;

    Bb2GridXZ warpOrigin;
    u32 warpOriginZoneId;
    BOOL hasWarpOrigin;

    FieldActor *actor;
    u32 trailWriteSeq;
    VecFx32 baseWorldPos;
    u16 pushbackDist;
    s8 mood;
    VecFx32 camDir;
    fx32 jumpArcOffsetY;
    u16 partySlot;
    u16 heldItem;
    u16 dialogueParam;
    MMSystem *actorSystem;
    Bb2FollowerGridQueue queue;
    u32 resetGen;
    u16 activeSpecies;
    u16 activeForm;
    BOOL isMoving;
    FieldActor *playerActor;

    u32 ledgeReplaySeq;
    u32 ledgeReadSeq;
    Bb2GridXZ interpPlayer;
    Bb2GridXZ stepDest;
    fx32 stepProgress;
    Bb2GridXZ stepStart;
    BOOL inCustomEmote;
    u16 activeObjCode;

    BOOL snapValid;
    u32 snapZoneId;
    Bb2GridXZ snapPlayer;
    Bb2GridXZ snapFollower;
    fx32 snapFollowerY;
    u32 snapFollowerDir;

    u8 slideActive;
    u32 slideFrame;
    VecFx32 slideFromPos;
    VecFx32 slideToPos;

    BOOL pendingScreenYCheck;
    u32 pendingLedgeSeq;

    BOOL playReleaseEffect;
    u8 emoteLock;
    u16 activeGfxId;
    BOOL suspended;
    Bb2GridXZ prevPlayerGrid;
    BOOL hasPrevPlayerGrid;
    fx32 prevPlayerWorldX;
    fx32 prevPlayerWorldZ;
    u8 despawnedBlocked;
    u32 lastLeadPid;
    FieldActor *lastTerrainActor;
    Bb2GridXZ lastTerrainPos;

    Bb2RailTrailSample railTrail[64];
    u8 railHead;
    u8 railCount;
    u8 railActive;

    Bb2ReactionSeq seq;
    Bb2ReactionKeyframe kfs[10];
    u16 activeAnimId;
    u16 activeCryFlag;
    u16 activeAnimSpecies;
    u16 activeAnimForm;
    u8 activeStepIdx;
    u8 activeEmoteId;
    u8 kfIdx;
    u8 kfFrame;
    u8 savedFaceDir;
    u8 noVerticalBounce;
    VecFx32 emoteOffset;

    Bb2PlayerTrailSample playerTrail[64];
    BOOL initedConstants;
} Bb2FollowerState;

static Bb2FollowerState sFollower;
static FieldActorSceneNodeVTable sFollowerSceneNodeVTable;
static BOOL sFollowerVTableReady;
static fx32 sRemoteFollowerJumpY[8];

static fx32 follower_get_remote_jump_y(const FieldActor *actor) {
    if (actor != NULL && actor->uid >= 0x00E8u && actor->uid < 0x00F0u) {
        return sRemoteFollowerJumpY[actor->uid - 0x00E8u];
    }
    return 0;
}

static void bb2_follower_scene_node_update(FieldActor *actor);

static inline s32 iabs32(s32 v) { return v < 0 ? -v : v; }

static inline u16 rd16_le(const u8 *p) {
    return (u16)((u16)p[0] | ((u16)p[1] << 8));
}

static void follower_ensure_init(void) {
    if (!sFollower.initedConstants) {
        MI_CpuFill8(&sFollower, 0, sizeof(sFollower));
        sFollower.lastZoneId = 0xFFFFu;
        sFollower.tempRecallZoneId = 0xFFFFu;
        sFollower.partySlot = 0xFFFFu;
        sFollower.initedConstants = TRUE;
    }
    if (!sFollowerVTableReady) {
        sFollowerSceneNodeVTable = FIELD_ACTOR_VTABLE_WALKING;
        sFollowerSceneNodeVTable.update = bb2_follower_scene_node_update;
        sFollowerVTableReady = TRUE;
    }
}

/* ============================================================================
 * Helpers: Zone Allowlist, Directions, Distance, Validation
 * ============================================================================ */

static BOOL follower_is_zone_allowed(u32 zoneId) {
    if (zoneId > 0x04F3u) {
        return FALSE;
    }
    return ((bb2_al4_u8(BB2_AL4_ZONE_ALLOWLIST + (zoneId >> 3)) >> (zoneId & 7u)) & 1u) != 0u;
}

static s32 follower_adj_dir(Bb2GridXZ from, Bb2GridXZ to) {
    s32 dx = (s32)to.x - (s32)from.x;
    s32 dz = (s32)to.z - (s32)from.z;
    if (dx == 0 && dz == -1) return DIR_UP;
    if (dx == 0 && dz == 1)  return DIR_DOWN;
    if (dx == -1 && dz == 0) return DIR_LEFT;
    if (dx == 1 && dz == 0)  return DIR_RIGHT;
    return -1;
}

static fx32 follower_manhattan_progress(Bb2GridXZ tile, fx32 worldX, fx32 worldZ) {
    fx32 cx = ((fx32)tile.x << 16) + 0x8000;
    fx32 cz = ((fx32)tile.z << 16) + 0x8000;
    fx32 d = iabs32(cx - worldX) + iabs32(cz - worldZ);
    return (d > 0xFFFF) ? 0 : (0x10000 - d);
}

static void follower_lerp_tile_center(Bb2GridXZ fromTile, Bb2GridXZ toTile, fx32 t, fx32 *outX, fx32 *outZ) {
    if (t < 0) t = 0;
    if (t > 0x10000) t = 0x10000;
    *outX = ((fx32)fromTile.x << 16) + 0x8000 + ((s32)toTile.x - (s32)fromTile.x) * t;
    *outZ = ((fx32)fromTile.z << 16) + 0x8000 + ((s32)toTile.z - (s32)fromTile.z) * t;
}

static fx32 follower_oct_dist(fx32 dx, fx32 dz) {
    fx32 ax = iabs32(dx);
    fx32 az = iabs32(dz);
    fx32 mx = ax > az ? ax : az;
    fx32 mn = ax > az ? az : ax;
    return mx + ((mn * 3) >> 3);
}

static BOOL follower_is_warp_origin(Bb2GridXZ tile) {
    return sFollower.hasWarpOrigin &&
           sFollower.warpOriginZoneId == sFollower.lastZoneId &&
           tile.x == sFollower.warpOrigin.x &&
           tile.z == sFollower.warpOrigin.z;
}

static BOOL follower_is_valid(void) {
    MMSystem *sys = sFollower.actorSystem;
    FieldActor *a = sFollower.actor;
    uintptr_t base, end, addr;

    if (sys == NULL || a == NULL || sys->actorHeap == NULL) {
        return FALSE;
    }
    base = (uintptr_t)sys->actorHeap;
    end = base + (uintptr_t)sys->actorCapacity * sizeof(FieldActor);
    addr = (uintptr_t)a;
    if (addr < base || addr >= end || ((addr - base) % sizeof(FieldActor)) != 0) {
        return FALSE;
    }
    if ((a->flags & 1u) == 0u || a->uid != BB2_FOLLOWER_UID) {
        return FALSE;
    }
    if (a->modelId != BB2_FOLLOWER_OBJ_NORMAL && a->modelId != BB2_FOLLOWER_OBJ_LARGE) {
        return FALSE;
    }
    return TRUE;
}

/* Scripts may spawn their own NPC as uid 0xF0 (BW1's Bianca), so the follower is uid + template. */
BOOL bb2_follower_is_actor(const FieldActor *a) {
    return a != NULL && (a->flags & 1u) != 0u && a->uid == BB2_FOLLOWER_UID &&
           (a->modelId == BB2_FOLLOWER_OBJ_NORMAL || a->modelId == BB2_FOLLOWER_OBJ_LARGE);
}

static FieldActor *follower_find_existing_actor(MMSystem *sys) {
    u32 i;
    if (sys == NULL || sys->actorHeap == NULL) {
        return NULL;
    }
    for (i = 0; i < sys->actorCapacity; i++) {
        FieldActor *a = &sys->actorHeap[i];
        if (bb2_follower_is_actor(a)) {
            return a;
        }
    }
    return NULL;
}

static BOOL follower_is_tile_free_of_other_actors(MMSystem *sys, FieldActor *player, Bb2GridXZ tile) {
    u32 i;
    if (sys == NULL || sys->actorHeap == NULL) {
        return FALSE;
    }
    for (i = 0; i < sys->actorCapacity; i++) {
        FieldActor *a = &sys->actorHeap[i];
        if ((a->flags & 1u) == 0u) continue;
        if (a == player || a == sFollower.actor) continue;
        if (CheckActorVolumeOverGPosition(a, tile.x, tile.z, TRUE)) {
            return FALSE;
        }
    }
    return TRUE;
}

static BOOL follower_is_step_passable(MMSystem *sys, FieldActor *player, Bb2GridXZ from, Bb2GridXZ to,
                                      fx32 refY, fx32 *outY) {
    s32 dir = follower_adj_dir(from, to);
    VecFx32 wp;
    u32 tileType = 0;
    fx32 y = 0;

    if (dir < 0) return FALSE;
    if (!follower_is_tile_free_of_other_actors(sys, player, to)) return FALSE;
    if (follower_is_warp_origin(to)) return FALSE;
    if (ActorRouteCollCheckOneTileInDirection(player, (u16)dir) > 1) return FALSE;

    wp.x = ((fx32)to.x << 16) + 0x8000;
    wp.y = refY;
    wp.z = ((fx32)to.z << 16) + 0x8000;
    if (GetTileTypeAtPositionByActor(player, &wp, &tileType)) {
        if ((tileType & 0x100000u) != 0u) {
            return FALSE;
        }
    }
    if (!GetHeightFromMap(player, &wp, &y)) {
        return FALSE;
    }
    if (outY == NULL) {
        if (y != refY) return FALSE;
    } else {
        if (iabs32(y - refY) > 0x10000) return FALSE;
        *outY = y;
    }
    return TRUE;
}

static void follower_sync_script_and_params(FieldActor *actor) {
    if (actor == NULL) return;
    actor->scriptId = follower_is_zone_allowed(sFollower.lastZoneId) ? BB2_FOLLOWER_TALK_SCRIPT : 0xFFFFu;
    actor->userParam0 = sFollower.partySlot;
    actor->userParam1 = sFollower.heldItem;
    actor->userParam2 = sFollower.dialogueParam;
}

static void follower_set_world_pos_with_pushback(const VecFx32 *pos) {
    VecFx32 adj;
    sFollower.baseWorldPos = *pos;
    adj = *pos;
    if (sFollower.pushbackDist != 0u && sFollower.playerActor != NULL) {
        fx32 dx = pos->x - sFollower.playerActor->wPosition.x;
        fx32 dz = pos->z - sFollower.playerActor->wPosition.z;
        adj.x += (dx >> 4) * (s32)sFollower.pushbackDist;
        adj.z += (dz >> 4) * (s32)sFollower.pushbackDist;
    }
    if (sFollower.actor != NULL) {
        SetActorWPositionValue(sFollower.actor, &adj);
    }
}

static void follower_sync_world_pos_to_grid(void) {
    VecFx32 pos;
    if (sFollower.actor == NULL) return;
    pos.x = ((fx32)sFollower.actor->gPos.x << 16) + 0x8000;
    pos.y = sFollower.actor->wPosition.y;
    pos.z = ((fx32)sFollower.actor->gPos.z << 16) + 0x8000;
    follower_set_world_pos_with_pushback(&pos);
}

static void follower_update_cam_dir(Field *field) {
    FieldCamera *fcam;
    G3DCamera *cam;
    VecFx32 eye, tgt, dir;

    sFollower.camDir.x = 0;
    sFollower.camDir.y = 0;
    sFollower.camDir.z = 0;
    if (field == NULL) return;
    fcam = Field_GetCameraSystem(field);
    if (fcam == NULL) return;
    cam = FieldCamera_GetG3DCamera(fcam);
    if (cam == NULL) return;
    GFL_G3DCameraGetLookatPosition(cam, &eye);
    GFL_G3DCameraGetLookatTarget(cam, &tgt);
    dir.x = eye.x - tgt.x;
    dir.y = eye.y - tgt.y;
    dir.z = eye.z - tgt.z;
    if (dir.y > 0 && dir.z > 0) {
        VEC_Normalize(&dir, &dir);
        sFollower.camDir = dir;
    }
}

/* ============================================================================
 * Pokéball Recall / Release 3D VFX (AL4_0x0220C510..0x0220C684)
 * ============================================================================ */

static void bb2_pokeball_fx_init(FieldEffectTask *task, void *workPtr) {
    Bb2PokeballEffectWork *w = (Bb2PokeballEffectWork *)workPtr;
    const u32 *param = (const u32 *)FieldEffects_GetObjectParam(task);
    ArcTool *arc;
    int i;

    MI_CpuFill8(w, 0, sizeof(*w));
    w->effects = (FieldEffects *)(uintptr_t)param[0];
    w->mode = param[1];
    arc = FieldEffects_GetArc(w->effects);
    if (arc == NULL) return;

    for (i = 0; i < 3; i++) {
        w->resources[i] = GFL_G3DSystemReadArcToolResource(arc, 187u + (u32)i);
        if (i < 2 && w->resources[i] != NULL) {
            GFL_G3DResourceUploadTexData(w->resources[i]);
            w->models[i] = GFL_G3DMdlCreate(w->resources[i], 0, w->resources[i]);
            if (w->models[i] != NULL) {
                NNS_G3dMdlSetMdlFogEnableFlagAll(GFL_G3DMdlGetEngineModel(w->models[i])->resMdl, FALSE);
            }
        }
    }
    if (w->models[1] != NULL && w->resources[2] != NULL) {
        w->anim = GFL_G3DAnimCreate(w->models[1], w->resources[2], 0);
    }
    if (w->models[0] != NULL) {
        w->actors[0] = GFL_G3DActorCreate(w->models[0], NULL, 0);
    }
    if (w->models[1] != NULL) {
        w->actors[1] = GFL_G3DActorCreate(w->models[1], &w->anim, (w->anim != NULL) ? 1 : 0);
        if (w->actors[1] != NULL && w->anim != NULL) {
            GFL_G3DActorBindAnim(w->actors[1], 0);
        }
    }
}

static void bb2_pokeball_fx_delete(FieldEffectTask *task, void *workPtr) {
    Bb2PokeballEffectWork *w = (Bb2PokeballEffectWork *)workPtr;
    int i;
    (void)task;

    for (i = 0; i < 2; i++) {
        if (w->actors[i] != NULL) GFL_G3DActorFree(w->actors[i]);
        if (w->models[i] != NULL) GFL_G3DMdlFree(w->models[i]);
    }
    if (w->anim != NULL) GFL_G3DAnimFree(w->anim);
    for (i = 0; i < 3; i++) {
        if (w->resources[i] != NULL) {
            if (i < 2) GFL_G3DResourceFreeTexData(w->resources[i]);
            GFL_G3DResourceFree(w->resources[i]);
        }
    }
}

static void bb2_pokeball_fx_update(FieldEffectTask *task, void *workPtr) {
    Bb2PokeballEffectWork *w = (Bb2PokeballEffectWork *)workPtr;
    if (w->mode == 0u) {
        w->timer++;
        if (w->timer > 3u) {
            FieldEffects_DeleteObject(task);
        }
    } else {
        if (w->timer < 2u) {
            w->timer++;
        } else {
            if (w->actors[1] == NULL || !GFL_G3DActorStepAnimFrame(w->actors[1], 0, FX32_ONE)) {
                FieldEffects_DeleteObject(task);
            }
        }
    }
}

static void bb2_pokeball_fx_draw(FieldEffectTask *task, void *workPtr) {
    Bb2PokeballEffectWork *w = (Bb2PokeballEffectWork *)workPtr;
    SRTMatrix srt;
    G3DActor *act = (w->mode != 0u && w->timer >= 2u) ? w->actors[1] : w->actors[0];
    if (act == NULL) return;

    MI_CpuFill8(&srt, 0, sizeof(srt));
    srt.scale.x = FX32_ONE;
    srt.scale.y = FX32_ONE;
    srt.scale.z = FX32_ONE;
    MTX_Identity33_(&srt.rotation);
    FieldEffects_GetObjectPosition(task, &srt.translation);
    GFL_G3DSystemDrawObjBBoxCull(act, &srt);
}

static const FieldEffectTaskVTable sPokeballEffectVTable = {
    sizeof(Bb2PokeballEffectWork),
    bb2_pokeball_fx_init,
    bb2_pokeball_fx_delete,
    bb2_pokeball_fx_update,
    bb2_pokeball_fx_draw,
};

static void follower_spawn_pokeball_vfx(Field *field, FieldActor *actor, u32 mode) {
    FieldEffects *effects;
    VecFx32 pos;
    u32 param[2];

    if (field == NULL || actor == NULL) return;
    effects = Field_GetFieldEffects(field);
    if (effects == NULL) return;

    pos = actor->wPosition;
    pos.z += FX32_CONST(6);
    param[0] = (u32)(uintptr_t)effects;
    param[1] = mode;
    FieldEffects_TCBCreate(effects, &sPokeballEffectVTable, &pos, 0, param, sizeof(param));
}

/* ============================================================================
 * Lifecycle: Snapshot, Reset, Despawn, Hooks
 * ============================================================================ */

static void follower_snapshot(void) {
    if (follower_is_valid() && sFollower.queue.initialized) {
        sFollower.snapValid = TRUE;
        sFollower.snapZoneId = sFollower.lastZoneId;
        sFollower.snapPlayer.x = sFollower.queue.lastPlayerX;
        sFollower.snapPlayer.z = sFollower.queue.lastPlayerZ;
        sFollower.snapFollower.x = sFollower.actor->gPos.x;
        sFollower.snapFollower.z = sFollower.actor->gPos.z;
        sFollower.snapFollowerY = sFollower.actor->wPosition.y;
        sFollower.snapFollowerDir = sFollower.actor->faceDirection;
    }
}

static void follower_reset_runtime(void) {
    sFollower.actor = NULL;
    sFollower.railCount = 0;
    sFollower.railActive = 0;
    sFollower.isMoving = FALSE;
    sFollower.pendingLedgeSeq = 0;
    sFollower.ledgeReplaySeq = 0;
    sFollower.jumpArcOffsetY = 0;
    sFollower.trailWriteSeq = 0;
    sFollower.ledgeReadSeq = 0;
    sFollower.slideActive = 0;
    sFollower.emoteLock = 0;
    sFollower.inCustomEmote = FALSE;
    MI_CpuFill8(&sFollower.queue, 0, sizeof(sFollower.queue));
    sFollower.resetGen++;
}

static void follower_despawn(void) {
    if (follower_is_valid()) {
        DeleteActor(sFollower.actor);
    }
    follower_reset_runtime();
}

FieldActor *bb2_follower_get_actor(void) {
    follower_ensure_init();
    return sFollower.actor;
}

void bb2_follower_on_delete_actor(FieldActor *actor) {
    follower_ensure_init();
    if (actor != NULL && actor == sFollower.actor) {
        follower_snapshot();
        sFollower.actor = NULL;
        sFollower.isMoving = FALSE;
        MI_CpuFill8(&sFollower.queue, 0, sizeof(sFollower.queue));
    }
}

void bb2_follower_on_suspend_all(MMSystem *system) {
    follower_ensure_init();
    if (sFollower.actorSystem == system) {
        follower_snapshot();
    }
    if (sFollower.actorSystem == system || sFollower.actorSystem == NULL) {
        sFollower.actorSystem = system;
        sFollower.suspended = TRUE;
    }
}

void bb2_follower_on_wakeup_all(MMSystem *system) {
    follower_ensure_init();
    if (sFollower.actorSystem == NULL || sFollower.actorSystem == system) {
        sFollower.actorSystem = system;
        sFollower.suspended = FALSE;
        if (sFollower.actor != NULL && !follower_is_valid()) {
            follower_reset_runtime();
        }
    }
}

void bb2_follower_on_detach_field(MMSystem *system) {
    follower_ensure_init();
    if (sFollower.actorSystem == system) {
        follower_snapshot();
        follower_reset_runtime();
        sFollower.actorSystem = NULL;
        sFollower.suspended = FALSE;
    }
}

void bb2_follower_on_system_free(MMSystem *system) {
    follower_ensure_init();
    if (sFollower.actorSystem == system) {
        follower_reset_runtime();
        sFollower.actorSystem = NULL;
        sFollower.suspended = FALSE;
    }
}

void bb2_follower_patch_npc_config(u16 objCode, FieldActorConfig *config) {
    follower_ensure_init();
    if (config == NULL) return;
    if ((objCode == BB2_FOLLOWER_OBJ_NORMAL || objCode == BB2_FOLLOWER_OBJ_LARGE) &&
        objCode == sFollower.activeObjCode && sFollower.activeGfxId != 0u) {
        config->rscIndices.resource1 = sFollower.activeGfxId;
    }
}

/* ============================================================================
 * Lead Party Lookup & Actor Spawning
 * ============================================================================ */

static PartyPkm *follower_get_lead_pkm(Field *field, u32 *outSlot) {
    PokemonParty *party;
    u32 count, i;

    if (outSlot != NULL) *outSlot = 0xFFFFu;
    if (field == NULL || field->gameData == NULL) return NULL;
    party = GameData_GetParty(field->gameData);
    if (party == NULL) return NULL;
    count = PokemonParty_GetPkmCount(party);
    if (count > 6u) count = 6u;
    for (i = 0; i < count; i++) {
        PartyPkm *pkm = PokemonParty_GetPkm(party, i);
        if (pkm == NULL) continue;
        if (PokemonParty_GetParam(pkm, PKM_PARAM_IS_EGG, NULL) != 0u) continue;
        if (PokemonParty_GetParam(pkm, PKM_PARAM_HP, NULL) == 0u) continue;
        if (outSlot != NULL) *outSlot = i;
        return pkm;
    }
    return NULL;
}

static void follower_init_queue(Bb2GridXZ playerTile) {
    sFollower.queue.lastPlayerX = playerTile.x;
    sFollower.queue.lastPlayerZ = playerTile.z;
    sFollower.queue.gen = sFollower.resetGen;
    sFollower.queue.species = sFollower.activeSpecies;
    sFollower.queue.form = sFollower.activeForm;
    sFollower.queue.initialized = 1;
    sFollower.queue.spawned = 1;
    sFollower.queue.head = 0;
    sFollower.queue.count = 0;
    sFollower.isMoving = FALSE;
}

static BOOL follower_spawn_actor(MMSystem *sys, Bb2GridXZ tile, fx32 y, u32 dir) {
    ZoneNPC npc;
    FieldActor *actor;
    FieldBillboardActor *fba;
    u16 mat = 0, flags = 0;

    if (sys == NULL || follower_find_existing_actor(sys) != NULL || !bb2_actor_has_free_slot(sys)) {
        return FALSE;
    }

    /* Evict stale cached material for 0x200B/0x200C if no live actor uses it */
    fba = FieldActorSystem_GetFieldBillboardActor(sys);
    if (fba != NULL && FieldBillboardActor_FindCachedObjMat(fba, sFollower.activeObjCode, &mat, &flags) == TRUE) {
        BOOL inUse = FALSE;
        u32 i;
        for (i = 0; i < sys->actorCapacity; i++) {
            FieldActor *a = &sys->actorHeap[i];
            if ((a->flags & 1u) != 0u && a->modelId == sFollower.activeObjCode) {
                inUse = TRUE;
                break;
            }
        }
        if (!inUse) {
            FieldBillboardActor_UnloadCachedMaterial(fba, sFollower.activeObjCode);
        }
    }

    MI_CpuFill8(&npc, 0, sizeof(npc));
    npc.uid = BB2_FOLLOWER_UID;
    npc.modelId = sFollower.activeObjCode;
    npc.moveCode = 0;
    npc.evType = 0;
    npc.spawnFlag = 0xFFFFu;
    npc.scriptId = follower_is_zone_allowed(sFollower.lastZoneId) ? BB2_FOLLOWER_TALK_SCRIPT : 0xFFFFu;
    npc.direction = (u16)dir;
    npc.areaW = 1;
    npc.areaH = 1;
    npc.isRail = FALSE;
    npc.pos.grid.x = (u16)tile.x;
    npc.pos.grid.z = (u16)tile.z;
    npc.pos.grid.y = y;

    actor = CreateNewActorByEntityNoWKOBJCODE(sys, &npc, sFollower.lastZoneId);
    if (actor == NULL) {
        return FALSE;
    }

    sFollower.actor = actor;
    sFollower.isMoving = FALSE;
    follower_sync_script_and_params(actor);
    actor->sceneNodeVTable = &sFollowerSceneNodeVTable;
    actor->flags |= 0x8020u;
    actor->movementFlags &= ~0x100000u;
    actor->wPosition.y = y;
    follower_sync_world_pos_to_grid();

    if (sFollower.playReleaseEffect) {
        sFollower.playReleaseEffect = FALSE;
        follower_spawn_pokeball_vfx(sys->field, actor, 1u);
    }
    return TRUE;
}

static BOOL follower_try_initial_spawn(MMSystem *sys, FieldActor *player, Bb2GridXZ playerTile, fx32 playerY) {
    FieldActor *existing = follower_find_existing_actor(sys);
    fx32 snappedY = playerY;
    VecFx32 pwp;

    if (existing != NULL) {
        Bb2GridXZ exTile = { existing->gPos.x, existing->gPos.z };
        fx32 mapY = 0;
        VecFx32 ewp;
        ewp.x = ((fx32)exTile.x << 16) + 0x8000;
        ewp.y = existing->wPosition.y;
        ewp.z = ((fx32)exTile.z << 16) + 0x8000;

        if (existing->modelId == sFollower.activeObjCode &&
            existing->config.rscIndices.resource1 == sFollower.activeGfxId &&
            existing->zoneId == sFollower.lastZoneId &&
            follower_adj_dir(playerTile, exTile) >= 0 &&
            GetHeightFromMap(player, &ewp, &mapY) &&
            iabs32(mapY - existing->wPosition.y) <= 0x10000 &&
            follower_is_tile_free_of_other_actors(sys, player, exTile)) {
            sFollower.actor = existing;
            follower_sync_script_and_params(existing);
            existing->sceneNodeVTable = &sFollowerSceneNodeVTable;
            existing->flags |= 0x8020u;
            existing->movementFlags &= ~0x100000u;
            follower_init_queue(playerTile);
            follower_sync_world_pos_to_grid();
            return TRUE;
        }
        DeleteActor(existing);
    }

    if (follower_manhattan_progress(playerTile, player->wPosition.x, player->wPosition.z) != 0x10000) {
        return FALSE;
    }

    pwp.x = ((fx32)playerTile.x << 16) + 0x8000;
    pwp.y = playerY;
    pwp.z = ((fx32)playerTile.z << 16) + 0x8000;
    {
        fx32 mapY = 0;
        if (GetHeightFromMap(player, &pwp, &mapY) && iabs32(mapY - playerY) <= 0x7FF) {
            snappedY = mapY;
        }
    }

    /* 1. Try restoring from snapshot */
    if (sFollower.snapValid &&
        sFollower.snapZoneId == sFollower.lastZoneId &&
        sFollower.snapPlayer.x == playerTile.x &&
        sFollower.snapPlayer.z == playerTile.z &&
        iabs32(sFollower.snapFollowerY - snappedY) <= 0x10000) {
        fx32 outY = snappedY;
        if (follower_is_step_passable(sys, player, playerTile, sFollower.snapFollower, snappedY, &outY)) {
            if (follower_spawn_actor(sys, sFollower.snapFollower, outY, sFollower.snapFollowerDir)) {
                sFollower.snapValid = FALSE;
                follower_init_queue(playerTile);
                return TRUE;
            }
        }
    }

    /* 2. Try directly behind player */
    {
        u32 pdir = player->faceDirection & 3u;
        Bb2GridXZ behind;
        fx32 outY = snappedY;
        behind.x = (s16)(playerTile.x - kCardDx[pdir]);
        behind.z = (s16)(playerTile.z - kCardDz[pdir]);
        if (follower_is_step_passable(sys, player, playerTile, behind, snappedY, &outY)) {
            if (follower_spawn_actor(sys, behind, outY, pdir)) {
                sFollower.snapValid = FALSE;
                follower_init_queue(playerTile);
                return TRUE;
            }
        }
    }
    return FALSE;
}

/* ============================================================================
 * Grid Queue & Player Trail Helpers
 * ============================================================================ */

static Bb2QueueStepResult follower_queue_step(Bb2GridXZ playerPos, MMSystem *sys, FieldActor *player) {
    Bb2QueueStepResult res = { 0, 0, 0 };
    Bb2FollowerGridQueue *q = &sFollower.queue;

    if (!q->initialized || q->gen != sFollower.resetGen ||
        q->species != sFollower.activeSpecies || q->form != sFollower.activeForm) {
        u8 wasSpawned = q->spawned;
        MI_CpuFill8(q, 0, sizeof(*q));
        q->lastPlayerX = playerPos.x;
        q->lastPlayerZ = playerPos.z;
        q->gen = sFollower.resetGen;
        q->species = sFollower.activeSpecies;
        q->form = sFollower.activeForm;
        q->initialized = 1;
        res.action = wasSpawned ? 3u : 0u;
        return res;
    }

    if (playerPos.x != q->lastPlayerX || playerPos.z != q->lastPlayerZ) {
        s32 dist = iabs32((s32)playerPos.x - (s32)q->lastPlayerX) +
                   iabs32((s32)playerPos.z - (s32)q->lastPlayerZ);
        if (dist == 1 && q->count < 8u) {
            u32 tail = (u32)(q->head + q->count) & 7u;
            q->ring[tail].x = q->lastPlayerX;
            q->ring[tail].z = q->lastPlayerZ;
            q->count++;
            q->lastPlayerX = playerPos.x;
            q->lastPlayerZ = playerPos.z;
        } else {
            u8 wasSpawned = q->spawned;
            MI_CpuFill8(q, 0, sizeof(*q));
            q->lastPlayerX = playerPos.x;
            q->lastPlayerZ = playerPos.z;
            q->gen = sFollower.resetGen;
            q->species = sFollower.activeSpecies;
            q->form = sFollower.activeForm;
            q->initialized = 1;
            res.action = wasSpawned ? 3u : 0u;
            return res;
        }
    }

    if (q->count > 0u) {
        Bb2GridXZ next = q->ring[q->head];
        if (!follower_is_tile_free_of_other_actors(sys, player, next)) {
            u8 wasSpawned = q->spawned;
            MI_CpuFill8(q, 0, sizeof(*q));
            q->lastPlayerX = playerPos.x;
            q->lastPlayerZ = playerPos.z;
            q->gen = sFollower.resetGen;
            q->species = sFollower.activeSpecies;
            q->form = sFollower.activeForm;
            q->initialized = 1;
            res.action = wasSpawned ? 3u : 0u;
            return res;
        }
        q->head = (u8)((q->head + 1u) & 7u);
        q->count--;
        res.action = q->spawned ? 2u : 1u;
        q->spawned = 1;
        res.targetX = next.x;
        res.targetZ = next.z;
    }
    return res;
}

static void follower_record_player_trail(FieldActor *player) {
    Bb2PlayerTrailSample cur;
    u32 count = sFollower.trailWriteSeq;

    cur.worldX = player->wPosition.x;
    cur.worldY = player->wPosition.y;
    cur.worldZ = player->wPosition.z;
    cur.jumpOffsetY = player->wPositionOffset.y;
    cur.gridX = player->gPos.x;
    cur.gridZ = player->gPos.z;
    cur.drawStatus = (u16)player->drawStatus;
    cur.faceDir = (u8)(player->faceDirection & 3u);
    cur.isJumping = (player->nextActionCommand >= 0x38u && player->nextActionCommand <= 0x3Bu &&
                     (player->movementFlags & 0x400u) == 0u) ? 1u : 0u;

    if (count > 0u) {
        const Bb2PlayerTrailSample *prev = &sFollower.playerTrail[(count - 1u) & 63u];
        if (memcmp(prev, &cur, sizeof(cur)) == 0) {
            return;
        }
    }
    sFollower.playerTrail[count & 63u] = cur;
    sFollower.trailWriteSeq = count + 1u;
}

static BOOL follower_lookup_trail_height(fx32 x, fx32 z, fx32 *outY, fx32 *outJumpY) {
    u32 total = sFollower.trailWriteSeq;
    u32 limit = (total < 64u) ? total : 64u;
    u32 i;
    for (i = 0; i < limit; i++) {
        const Bb2PlayerTrailSample *s = &sFollower.playerTrail[(total - 1u - i) & 63u];
        if (s->worldX == x && s->worldZ == z) {
            *outY = s->worldY;
            *outJumpY = s->jumpOffsetY;
            return TRUE;
        }
    }
    return FALSE;
}

static u32 follower_find_ledge_takeoff_seq(Bb2GridXZ tile) {
    u32 total = sFollower.trailWriteSeq;
    /* Jump samples can already carry the landing tile. Never rediscover a
     * played arc there, even if idle frames leave the trail unchanged.
     * Keep the samples themselves for terrain interpolation. */
    u32 unread = total - sFollower.ledgeReadSeq;
    u32 limit = (unread < 64u) ? unread : 64u;
    u32 i;
    for (i = 0; i < limit; i++) {
        u32 seq = total - 1u - i;
        const Bb2PlayerTrailSample *s = &sFollower.playerTrail[seq & 63u];
        if (s->isJumping && s->gridX == tile.x && s->gridZ == tile.z) {
            /* Walk back to the first sample of this jump */
            while (i + 1u < limit) {
                const Bb2PlayerTrailSample *prev = &sFollower.playerTrail[(seq - 1u) & 63u];
                if (!prev->isJumping) break;
                seq--;
                i++;
            }
            return seq + 1u; /* 1-based */
        }
    }
    return 0;
}

/* ============================================================================
 * Smooth Mid-Frame Interpolation & Custom Billboard Renderer (AL4_0x0220CBC8/CD08)
 * ============================================================================ */

static void follower_update_interp(void) {
    FieldActor *actor = sFollower.actor;
    FieldActor *player = sFollower.playerActor;
    fx32 progress;
    VecFx32 pos;
    fx32 mapY = 0, jumpY = 0;

    if (!sFollower.isMoving || actor == NULL || player == NULL) {
        return;
    }
    if (sFollower.ledgeReplaySeq != 0u || sFollower.slideActive) {
        return;
    }

    progress = follower_manhattan_progress(sFollower.interpPlayer, player->wPosition.x, player->wPosition.z);
    if (progress < sFollower.stepProgress) {
        progress = sFollower.stepProgress;
    }
    sFollower.stepProgress = progress;

    follower_lerp_tile_center(sFollower.stepStart, sFollower.stepDest, progress, &pos.x, &pos.z);
    if (follower_lookup_trail_height(pos.x, pos.z, &mapY, &jumpY)) {
        pos.y = mapY;
        sFollower.jumpArcOffsetY = jumpY;
    } else {
        pos.y = actor->wPosition.y;
        if (GetHeightFromMap(player, &pos, &mapY)) {
            pos.y = mapY;
        }
        sFollower.jumpArcOffsetY = 0;
    }
    follower_set_world_pos_with_pushback(&pos);

    if (progress <= 0xFFFF) {
        FieldActor_SetDrawStatus(actor, player->drawStatus);
        actor->movementFlags = (actor->movementFlags & ~0x460u) | 0x20u;
    } else {
        FieldActor_SetDrawStatus(actor, 0);
        actor->movementFlags = (actor->movementFlags & ~0x460u) | 0x440u;
        actor->initGPosition.x = sFollower.stepDest.x;
        actor->initGPosition.z = sFollower.stepDest.z;
        sFollower.isMoving = FALSE;
    }
}

static void follower_sync_billboard_pos(FieldActor *actor) {
    Bb2RailNpcWork *work;
    FieldBillboardActor *fba;
    BillboardActorSystem *bbSys;
    BillboardActorScene *bbScene;
    u16 dir;
    BOOL isEmoteCmd;
    BOOL isPaused;
    VecFx32 offset = { 0, 0, 0 };
    u16 face;
    u32 frame;
    s32 bias = 0;

    if (actor == NULL) {
        return;
    }
    work = (Bb2RailNpcWork *)FieldActor_GetBillboardActorWorkPtr(actor);
    if (work == NULL || work->index == 0xFFFFu) {
        return;
    }
    fba = FieldActor_GetFieldBillboardActor(actor);
    if (fba == NULL) return;
    bbSys = FieldBillboardActor_GetBillboardActorSystem(fba);
    if (bbSys == NULL) return;
    bbScene = BillboardActorSystem_GetScene(bbSys);
    if (bbScene == NULL) return;

    dir = GetActorFaceDirection(actor);
    if (work->dir != (u8)dir) {
        work->dir = (u8)dir;
        work->frame = 0;
        work->unk8 = 0;
        BillboardActorSystem_SetActorAnim(bbSys, work->index, dir);
    }

    isEmoteCmd = (actor == sFollower.actor && actor->nextActionCommand == 0x4Bu && (actor->movementFlags & 0x400u) == 0u);
    isPaused = (actor->flags & 0x10u) != 0u;
    frame = work->frame;
    face = (u16)((dir << 1) + (frame >= 10u ? 1u : 0u));

    {
        BillboardActorHandle *handle = &bbSys->handles[work->index];
        BillboardActorTexMat *texMat = &bbSys->texMats[handle->texMat];
        if (texMat->texResource != NULL) {
            BillboardActorSystem_TransferFace(bbSys, texMat, face);
        } else {
            BillboardActorScene_SetActorFace(bbScene, handle->actor, &face);
        }
    }

    if (isEmoteCmd) {
        if (!isPaused && sFollower.inCustomEmote) {
            offset = sFollower.emoteOffset;
        }
    } else if (!isPaused) {
        fx32 jumpY = (actor == sFollower.actor) ? sFollower.jumpArcOffsetY : follower_get_remote_jump_y(actor);
        if (jumpY > 0) {
            offset.y = jumpY;
        } else if ((frame >= 5u && frame <= 9u) || frame >= 15u) {
            offset.y = -0x2000;
        }
    }

    /* Camera depth & stair bias (0x0220CE68..0x0220CFB8) */
    if (actor == sFollower.actor && sFollower.camDir.y > 0) {
        FieldActor *player = FindPlayerFieldActor(GetActorMModelSystem(actor));
        if (player != NULL) {
            s32 dy = player->wPosition.y - actor->wPosition.y;
            if (dy != 0) {
                s32 dz = actor->wPosition.z - player->wPosition.z;
                if ((dy > 0) == (dz > 0)) {
                    s32 adx = iabs32(player->wPosition.x - actor->wPosition.x);
                    s32 adz = iabs32(dz);
                    if (adx <= adz) {
                        s32 pdy = iabs32(dy) >> 8;
                        s32 pdz = adz >> 8;
                        if (pdz >= 64 && pdy <= 2048 && pdz <= (pdy << 2)) {
                            s32 spriteSize = (sFollower.activeObjCode == BB2_FOLLOWER_OBJ_LARGE) ? 64 : 32;
                            s32 num = spriteSize * (sFollower.camDir.y * pdy - sFollower.camDir.z * pdz);
                            s32 den = sFollower.camDir.y * pdz + sFollower.camDir.z * pdy;
                            s32 acc = 0;
                            s32 sb = 4;
                            while (acc < num && sb < 32) {
                                sb++;
                                acc += den;
                            }
                            bias = sb;
                        }
                    }
                }
            }
        }
    }
    if (actor == sFollower.actor) {
        if (sFollower.activeObjCode == BB2_FOLLOWER_OBJ_LARGE) {
            bias += 10;
        }
    } else if ((actor->modelId & 0xF000u) == 0xE000u) {
        u32 idx = (u32)((actor->modelId >> 1) & 0x7FFu);
        if (((bb2_follower_get_sprite_flags(idx) >> 7) & 1u) != 0u) {
            bias += 10;
        }
    }
    if (bias != 0) {
        offset.x += sFollower.camDir.x * bias;
        offset.y += sFollower.camDir.y * bias;
        offset.z += sFollower.camDir.z * bias;
    }

    SetActorWPositionOffset(actor, &offset);
    CopyActorPositionAllAdd(actor, &offset);
    RailActorAnim_AddHeightOffset(actor, &offset);
    BillboardActorScene_SetActorPosition(bbScene, work->index, &offset);
}

static void bb2_follower_scene_node_update(FieldActor *actor) {
    Bb2RailNpcWork *work;
    FieldBillboardActor *fba;
    BillboardActorSystem *bbSys;
    u16 dir;
    BOOL changed;
    BOOL isEmoteCmd;
    BOOL isPaused;
    BOOL advanceFrame = FALSE;
    u32 frame;

    if (actor == sFollower.actor) {
        follower_update_interp();
    }

    work = (Bb2RailNpcWork *)FieldActor_GetBillboardActorWorkPtr(actor);
    if (work == NULL || work->index == 0xFFFFu) {
        return;
    }
    fba = FieldActor_GetFieldBillboardActor(actor);
    if (fba == NULL) return;
    bbSys = FieldBillboardActor_GetBillboardActorSystem(fba);
    if (bbSys == NULL) return;

    dir = GetActorFaceDirection(actor);
    changed = (work->dir != (u8)dir);
    if (changed) {
        work->dir = (u8)dir;
        work->frame = 0;
        work->unk8 = 0;
        BillboardActorSystem_SetActorAnim(bbSys, work->index, dir);
    }

    RailActor_UpdateVisibilityAndAnimation(actor, bbSys, work->index, changed, FALSE);
    {
        BillboardActorHandle *handle = &bbSys->handles[work->index];
        BOOL wasAnimating = handle->animate;
        BillboardActorSystem_SetActorAnimating(bbSys, work->index, FALSE);

        isEmoteCmd = (actor == sFollower.actor && actor->nextActionCommand == 0x4Bu && (actor->movementFlags & 0x400u) == 0u);
        isPaused = (actor->flags & 0x10u) != 0u;

        if (isEmoteCmd) {
            if (!isPaused) {
                advanceFrame = TRUE;
            }
        } else {
            advanceFrame = (!isPaused && wasAnimating);
        }
    }

    frame = work->frame;
    follower_sync_billboard_pos(actor);

    if (advanceFrame) {
        work->frame = (u8)((frame >= 19u) ? 0u : (frame + 1u));
    }
}

/* ============================================================================
 * Shadow Group & Billboard Light Sync
 * ============================================================================ */

static void follower_sync_terrain_and_lights(void) {
    FieldActor *a = sFollower.actor;
    FieldBillboardActor *fba;
    BillboardActorSystem *bbSys;
    u16 bbIdx;
    u32 shadowGroup, i;

    if (a == NULL) return;
    if (sFollower.lastTerrainActor != a ||
        sFollower.lastTerrainPos.x != a->gPos.x ||
        sFollower.lastTerrainPos.z != a->gPos.z) {
        u32 tileFlags;
        FieldActor_CacheTerrainInfo(a);
        tileFlags = GetTileFlags(GetCachedTileUnderActor(a));
        FieldActor_SetShadowGroup(a, (tileFlags >> 8) & 1u);
        sFollower.lastTerrainActor = a;
        sFollower.lastTerrainPos.x = a->gPos.x;
        sFollower.lastTerrainPos.z = a->gPos.z;
    }

    fba = FieldActor_GetFieldBillboardActor(a);
    if (fba == NULL) return;
    bbSys = FieldBillboardActor_GetBillboardActorSystem(fba);
    if (bbSys == NULL) return;
    bbIdx = (u16)FieldActor_GetBillboardActorIdx(a, 0);
    if (bbIdx == 0xFFFFu) return;

    shadowGroup = FieldActor_GetShadowGroup(a);
    for (i = 0; i < 4u; i++) {
        BillboardActorSystem_SetActorLight(bbSys, bbIdx, (i == (shadowGroup ? 3u : 0u)) ? TRUE : FALSE, i);
    }
}

/* ============================================================================
 * Main Per-Frame Follower Update (AL4_0x0220DDA4)
 * ============================================================================ */

void bb2_follower_update(MMSystem *sys) {
    FieldActor *player;
    Field *field;
    u32 zoneId;
    u16 *work5004;
    u16 *work5005;
    PartyPkm *lead;
    u32 leadSlot = 0xFFFFu;
    u32 species, form, pid, isShiny;
    s32 spriteIdx;
    u8 spriteFlags;
    Bb2GridXZ playerGrid;
    BOOL playerMoveDisabled;

    follower_ensure_init();
    if (sys == NULL) return;
    if (sFollower.suspended || (sys->flags & 0x10u) == 0u) {
        return;
    }

    sFollower.actorSystem = sys;
    player = FindPlayerFieldActor(sys);
    field = sys->field;
    sFollower.playerActor = player;

    if (player == NULL || field == NULL) {
        follower_despawn();
        sFollower.snapValid = FALSE;
        return;
    }

    follower_update_cam_dir(field);
    zoneId = Field_GetPlayerStateZoneID(field);

    /* Zone change detection */
    if (zoneId != sFollower.lastZoneId) {
        if (sFollower.lastZoneId != 0xFFFFu && follower_is_valid() &&
            (sFollower.queue.initialized || sFollower.railActive) &&
            sFollower.actor->zoneId == (u16)sFollower.lastZoneId) {
            sFollower.actor->zoneId = (u16)zoneId;
            sFollower.actor->movementFlags &= ~0x4000u;
            sFollower.snapValid = FALSE;
            sFollower.lastZoneId = zoneId;
        } else {
            follower_despawn();
            sFollower.snapValid = FALSE;
            sFollower.lastZoneId = zoneId;
        }
    }

    playerGrid.x = player->gPos.x;
    playerGrid.z = player->gPos.z;

    /* Warp-origin exclusion & mood decay on player steps */
    if ((player->flags & 4u) != 0u) {
        sFollower.warpOrigin = playerGrid;
        sFollower.warpOriginZoneId = zoneId;
        sFollower.hasWarpOrigin = TRUE;
    } else if (sFollower.hasPrevPlayerGrid) {
        s32 dx = (s32)playerGrid.x - (s32)sFollower.prevPlayerGrid.x;
        s32 dz = (s32)playerGrid.z - (s32)sFollower.prevPlayerGrid.z;
        s32 d2 = dx * dx + dz * dz;
        if (d2 > 1) {
            sFollower.warpOrigin = playerGrid;
            sFollower.warpOriginZoneId = zoneId;
            sFollower.hasWarpOrigin = TRUE;
        } else if (d2 == 1 && sFollower.actor != NULL) {
            if (sFollower.mood > 0) sFollower.mood--;
            else if (sFollower.mood < 0) sFollower.mood++;
        }
    }
    sFollower.prevPlayerGrid = playerGrid;
    sFollower.hasPrevPlayerGrid = TRUE;

    /* Re-adopt orphaned actor if present */
    if (sFollower.actor == NULL) {
        FieldActor *orphan = follower_find_existing_actor(sys);
        if (orphan != NULL &&
            (orphan->modelId == BB2_FOLLOWER_OBJ_NORMAL || orphan->modelId == BB2_FOLLOWER_OBJ_LARGE)) {
            sFollower.actor = orphan;
            if (orphan->zoneId != (u16)zoneId) {
                follower_despawn();
                sFollower.snapValid = FALSE;
            }
        }
    }

    /* Quicksand active check */
    if (g_GameSystem != NULL &&
        GameEvent_HasCallbackInChain(GSYS_GetNowEvent(g_GameSystem), EventMapChangeQuicksand_Callback, 8u)) {
        if (follower_is_valid()) {
            follower_spawn_pokeball_vfx(field, sFollower.actor, 0u);
            sFollower.playReleaseEffect = TRUE;
        }
        follower_despawn();
        sFollower.snapValid = FALSE;
        return;
    }

    /* Zone allowlist & player visibility */
    if (!follower_is_zone_allowed(zoneId) || (player->flags & 4u) != 0u) {
        follower_despawn();
        sFollower.snapValid = FALSE;
        return;
    }

    /* EventWork 0x5004 recall/toggle control */
    work5004 = bb2_event_work_get_work_ptr(BB2_WORK_FOLLOWER_TOGGLE);
    if (work5004 != NULL) {
        if (*work5004 == 3u) {
            if (sFollower.tempRecallZoneId == 0xFFFFu) {
                sFollower.tempRecallZoneId = zoneId;
            } else if (sFollower.tempRecallZoneId != zoneId) {
                *work5004 = 0u;
                sFollower.tempRecallZoneId = 0xFFFFu;
                if (sFollower.actor == NULL) {
                    sFollower.playReleaseEffect = TRUE;
                }
            }
        } else {
            sFollower.tempRecallZoneId = 0xFFFFu;
        }
        if (*work5004 == 2u) {
            *work5004 = 0u;
            if (sFollower.actor == NULL) {
                sFollower.playReleaseEffect = TRUE;
            }
        }
    }

    if ((work5004 != NULL && *work5004 != 0u) ||
        (field->gameData != NULL && GetFieldFollowerCfg(field->gameData)->index != 0xFFu)) {
        if (follower_is_valid()) {
            follower_spawn_pokeball_vfx(field, sFollower.actor, 0u);
            sFollower.playReleaseEffect = TRUE;
        }
        follower_despawn();
        sFollower.snapValid = FALSE;
        return;
    }

    /* EventWork 0x5005 relative direction */
    playerMoveDisabled = IsActorMovementDisabled(player);
    work5005 = bb2_event_work_get_work_ptr(BB2_WORK_FOLLOWER_REL_DIR);
    if (work5005 != NULL && !playerMoveDisabled) {
        if (follower_is_valid()) {
            Bb2GridXZ fgrid = { sFollower.actor->gPos.x, sFollower.actor->gPos.z };
            s32 rdir = follower_adj_dir(playerGrid, fgrid);
            *work5005 = (rdir >= 0) ? (u16)rdir : 0xFFFFu;
        } else {
            *work5005 = 0xFFFFu;
        }
    }

    /* Player vehicle / form gating */
    {
        u8 ctrlType = player->config.spriteControllerType;
        if (ctrlType != 1u) {
            if (ctrlType == 9u || player->modelId == 0xEEu || player->modelId == 0xF7u || playerMoveDisabled) {
                return;
            }
            if (follower_is_valid()) {
                follower_spawn_pokeball_vfx(field, sFollower.actor, 0u);
                sFollower.playReleaseEffect = TRUE;
            }
            follower_despawn();
            sFollower.snapValid = FALSE;
            return;
        }
    }

    /* Resolve lead Pokémon sprite */
    lead = follower_get_lead_pkm(field, &leadSlot);
    if (lead == NULL) {
        follower_despawn();
        sFollower.snapValid = FALSE;
        return;
    }
    species = PokemonParty_GetParam(lead, PKM_PARAM_SPECIES, NULL);
    form = PokemonParty_GetParam(lead, PKM_PARAM_FORM, NULL);
    pid = PokemonParty_GetParam(lead, PKM_PARAM_PID, NULL);
    isShiny = PokemonParty_IsRare(lead) ? 1u : 0u;

    if (pid != sFollower.lastLeadPid) {
        sFollower.lastLeadPid = pid;
        sFollower.mood = 0;
    }

    spriteIdx = bb2_follower_get_sprite_index((u16)species, form);
    if (spriteIdx < 0 && form != 0u) {
        spriteIdx = bb2_follower_get_sprite_index((u16)species, 0u);
    }
    if (spriteIdx < 0) {
        follower_despawn();
        sFollower.snapValid = FALSE;
        return;
    }

    spriteFlags = bb2_follower_get_sprite_flags((u32)spriteIdx);
    sFollower.partySlot = (u16)leadSlot;
    sFollower.activeSpecies = (u16)species;
    sFollower.activeForm = (u16)form;
    sFollower.activeObjCode = (u16)(BB2_FOLLOWER_OBJ_NORMAL + ((spriteFlags >> 7) & 1u));
    sFollower.pushbackDist = (u16)(spriteFlags & 0x1Fu);
    sFollower.activeGfxId = (u16)(BB2_FOLLOWER_GFX_BASE + ((u32)spriteIdx << 1) + isShiny);

    /* Clear emoteLock when talk emote finishes */
    if (sFollower.emoteLock && follower_is_valid()) {
        if (sFollower.actor->nextActionCommand != 0x4Bu || (sFollower.actor->movementFlags & 0x400u) != 0u) {
            sFollower.emoteLock = 0;
            sFollower.inCustomEmote = FALSE;
        }
    }

    /* Cutscene / movement-disabled handling (0x0220E166..0x0220E49E) */
    if (playerMoveDisabled) {
        BOOL playerMoved = (player->wPosition.x != sFollower.prevPlayerWorldX ||
                            player->wPosition.z != sFollower.prevPlayerWorldZ);
        sFollower.prevPlayerWorldX = player->wPosition.x;
        sFollower.prevPlayerWorldZ = player->wPosition.z;

        if (!sFollower.emoteLock && !sFollower.railActive) {
            if (sFollower.slideActive && follower_is_valid()) {
                sFollower.slideFrame++;
                if (sFollower.slideFrame < 16u) {
                    VecFx32 cur;
                    cur.x = sFollower.slideFromPos.x +
                            ((sFollower.slideToPos.x - sFollower.slideFromPos.x) * (s32)sFollower.slideFrame) / 16;
                    cur.y = sFollower.slideFromPos.y +
                            ((sFollower.slideToPos.y - sFollower.slideFromPos.y) * (s32)sFollower.slideFrame) / 16;
                    cur.z = sFollower.slideFromPos.z +
                            ((sFollower.slideToPos.z - sFollower.slideFromPos.z) * (s32)sFollower.slideFrame) / 16;
                    follower_set_world_pos_with_pushback(&cur);
                } else {
                    sFollower.slideActive = 0;
                    follower_set_world_pos_with_pushback(&sFollower.slideToPos);
                    sFollower.actor->gPos.x = (s16)(sFollower.slideToPos.x >> 16);
                    sFollower.actor->gPos.z = (s16)(sFollower.slideToPos.z >> 16);
                    sFollower.actor->initGPosition = sFollower.actor->gPos;
                    follower_init_queue(playerGrid);
                    follower_snapshot();
                }
                follower_sync_terrain_and_lights();
                follower_sync_billboard_pos(sFollower.actor);
                return;
            }

            if (follower_is_valid() && !playerMoved) {
                Bb2GridXZ ft = { sFollower.actor->gPos.x, sFollower.actor->gPos.z };
                BOOL blocked = !follower_is_tile_free_of_other_actors(sys, player, ft);
                if (!blocked && sFollower.pushbackDist != 0u) {
                    Bb2GridXZ pushTile = { (s16)(ft.x + (ft.x - playerGrid.x)), (s16)(ft.z + (ft.z - playerGrid.z)) };
                    blocked = !follower_is_tile_free_of_other_actors(sys, player, pushTile);
                }
                if (blocked) {
                    u32 pdir = player->faceDirection & 3u;
                    u32 tries[3];
                    int t;
                    BOOL slid = FALSE;
                    tries[0] = (pdir < 2u) ? DIR_LEFT : DIR_UP;
                    tries[1] = (pdir < 2u) ? DIR_RIGHT : DIR_DOWN;
                    tries[2] = pdir ^ 1u;
                    for (t = 0; t < 3; t++) {
                        Bb2GridXZ cand = { (s16)(playerGrid.x + kCardDx[tries[t]]),
                                           (s16)(playerGrid.z + kCardDz[tries[t]]) };
                        fx32 outY = player->wPosition.y;
                        if (cand.x == ft.x && cand.z == ft.z) continue;
                        if (follower_is_step_passable(sys, player, playerGrid, cand, player->wPosition.y, &outY)) {
                            sFollower.slideActive = 1;
                            sFollower.slideFrame = 0;
                            sFollower.slideFromPos = sFollower.baseWorldPos;
                            sFollower.slideToPos.x = ((fx32)cand.x << 16) + 0x8000;
                            sFollower.slideToPos.y = outY;
                            sFollower.slideToPos.z = ((fx32)cand.z << 16) + 0x8000;
                            slid = TRUE;
                            break;
                        }
                    }
                    if (!slid) {
                        follower_despawn();
                        sFollower.despawnedBlocked = 1;
                    }
                    return;
                }
            }

            if (!follower_is_valid() && !sFollower.despawnedBlocked &&
                field->routineID == 3u && (player->flags & ACTOR_FLAG_RAIL) == 0u) {
                follower_try_initial_spawn(sys, player, playerGrid, player->wPosition.y);
            }
        }

        if (follower_is_valid()) {
            /* Live sprite refresh during movement-disabled */
            if (sFollower.actor->modelId != sFollower.activeObjCode ||
                sFollower.actor->config.rscIndices.resource1 != sFollower.activeGfxId) {
                Bb2GridXZ curTile = { sFollower.actor->gPos.x, sFollower.actor->gPos.z };
                fx32 curY = sFollower.actor->wPosition.y;
                u32 curDir = sFollower.actor->faceDirection;
                follower_despawn();
                if (follower_spawn_actor(sys, curTile, curY, curDir)) {
                    sFollower.actor->movementFlags |= 8u;
                    follower_init_queue(playerGrid);
                }
            }
            if (follower_is_valid()) {
                follower_sync_script_and_params(sFollower.actor);
                follower_sync_terrain_and_lights();
            }
        }

        if (!playerMoved) {
            return;
        }
    } else {
        sFollower.despawnedBlocked = 0;
        sFollower.prevPlayerWorldX = player->wPosition.x;
        sFollower.prevPlayerWorldZ = player->wPosition.z;
    }

    /* Live sprite refresh (normal state) */
    if (follower_is_valid() &&
        (sFollower.actor->modelId != sFollower.activeObjCode ||
         sFollower.actor->config.rscIndices.resource1 != sFollower.activeGfxId)) {
        Bb2GridXZ curTile = { sFollower.actor->gPos.x, sFollower.actor->gPos.z };
        fx32 curY = sFollower.actor->wPosition.y;
        u32 curDir = sFollower.actor->faceDirection;
        follower_despawn();
        if (follower_spawn_actor(sys, curTile, curY, curDir)) {
            follower_init_queue(playerGrid);
        }
    }

    /* Rail Following Mode */
    if ((player->flags & ACTOR_FLAG_RAIL) != 0u) {
        VecFx32 pw = player->wPosition;
        sFollower.railActive = 1;
        if (sFollower.railCount == 0u) {
            sFollower.railHead = 0;
            sFollower.railTrail[0].x = pw.x;
            sFollower.railTrail[0].y = pw.y;
            sFollower.railTrail[0].z = pw.z;
            sFollower.railTrail[0].dir = player->faceDirection;
            sFollower.railCount = 1;
        } else {
            Bb2RailTrailSample *h = &sFollower.railTrail[sFollower.railHead];
            if (follower_oct_dist(pw.x - h->x, pw.z - h->z) > 0x1FFF) {
                sFollower.railHead = (u8)((sFollower.railHead + 1u) & 63u);
                sFollower.railTrail[sFollower.railHead].x = pw.x;
                sFollower.railTrail[sFollower.railHead].y = pw.y;
                sFollower.railTrail[sFollower.railHead].z = pw.z;
                sFollower.railTrail[sFollower.railHead].dir = player->faceDirection;
                if (sFollower.railCount < 64u) sFollower.railCount++;
            }
        }

        /* Walk backward to arc-length 0x10000 (1 tile) */
        {
            fx32 accum = 0;
            u32 idx = sFollower.railHead;
            VecFx32 prevP = pw;
            VecFx32 targetP = pw;
            u32 targetDir = player->faceDirection;
            BOOL found = FALSE;
            u32 i;

            for (i = 0; i < sFollower.railCount; i++) {
                const Bb2RailTrailSample *s = &sFollower.railTrail[idx];
                fx32 seg = follower_oct_dist(prevP.x - s->x, prevP.z - s->z);
                if (accum + seg >= 0x10000 && seg > 0) {
                    fx32 need = 0x10000 - accum;
                    targetP.x = prevP.x + (s32)(((s64)(s->x - prevP.x) * need) / seg);
                    targetP.y = prevP.y + (s32)(((s64)(s->y - prevP.y) * need) / seg);
                    targetP.z = prevP.z + (s32)(((s64)(s->z - prevP.z) * need) / seg);
                    targetDir = s->dir;
                    found = TRUE;
                    break;
                }
                accum += seg;
                prevP.x = s->x;
                prevP.y = s->y;
                prevP.z = s->z;
                idx = (idx - 1u) & 63u;
            }

            if (found) {
                Bb2GridXZ rt = { (s16)(targetP.x >> 16), (s16)(targetP.z >> 16) };
                if (!follower_is_valid()) {
                    follower_spawn_actor(sys, rt, targetP.y, targetDir);
                }
                if (follower_is_valid()) {
                    fx32 moved = follower_oct_dist(targetP.x - sFollower.baseWorldPos.x,
                                                   targetP.z - sFollower.baseWorldPos.z);
                    follower_set_world_pos_with_pushback(&targetP);
                    sFollower.actor->gPos.x = rt.x;
                    sFollower.actor->gPos.z = rt.z;
                    sFollower.actor->initGPosition = sFollower.actor->gPos;
                    if (moved > 0x40) {
                        SetActorFaceDirection(sFollower.actor, (u16)targetDir);
                        FieldActor_SetDrawStatus(sFollower.actor, player->drawStatus);
                    } else {
                        FieldActor_SetDrawStatus(sFollower.actor, 0);
                    }
                    follower_sync_script_and_params(sFollower.actor);
                    follower_sync_terrain_and_lights();
                    follower_sync_billboard_pos(sFollower.actor);
                }
            }
        }
        return;
    } else if (sFollower.railActive) {
        sFollower.railActive = 0;
        sFollower.railCount = 0;
        follower_despawn();
    }

    /* Record player grid/ledge trail */
    follower_record_player_trail(player);

    /* Ensure actor is spawned */
    if (!follower_is_valid()) {
        if (!follower_try_initial_spawn(sys, player, playerGrid, player->wPosition.y)) {
            return;
        }
        follower_sync_terrain_and_lights();
        return;
    }

    /* Active 2-tile ledge jump replay */
    if (sFollower.ledgeReplaySeq != 0u) {
        u32 seq0 = sFollower.ledgeReplaySeq - 1u;
        if (seq0 < sFollower.trailWriteSeq && (sFollower.trailWriteSeq - seq0) <= 64u) {
            const Bb2PlayerTrailSample *s = &sFollower.playerTrail[seq0 & 63u];
            VecFx32 pos = { s->worldX, s->worldY, s->worldZ };
            sFollower.ledgeReadSeq = seq0 + 1u;
            sFollower.pendingLedgeSeq = 0;
            sFollower.jumpArcOffsetY = s->jumpOffsetY;
            follower_set_world_pos_with_pushback(&pos);
            sFollower.actor->gPos.x = s->gridX;
            sFollower.actor->gPos.z = s->gridZ;
            SetActorFaceDirection(sFollower.actor, s->faceDir);
            FieldActor_SetDrawStatus(sFollower.actor, s->drawStatus);
            if (s->isJumping) {
                sFollower.ledgeReplaySeq++;
                follower_sync_terrain_and_lights();
                follower_sync_billboard_pos(sFollower.actor);
                return;
            }
            /* Landed from ledge jump */
            sFollower.ledgeReplaySeq = 0;
            sFollower.jumpArcOffsetY = 0;
            sFollower.actor->initGPosition = sFollower.actor->gPos;
            sFollower.stepStart.x = s->gridX;
            sFollower.stepStart.z = s->gridZ;
            sFollower.stepDest = sFollower.stepStart;
            sFollower.isMoving = FALSE;
            follower_init_queue(playerGrid);
            follower_sync_terrain_and_lights();
            follower_sync_billboard_pos(sFollower.actor);
            return;
        }
        sFollower.ledgeReplaySeq = 0;
        sFollower.jumpArcOffsetY = 0;
    }

    /* Normal grid queue step */
    {
        Bb2QueueStepResult step = follower_queue_step(playerGrid, sys, player);
        if (step.action == 3u) {
            /* Check if player just jumped a 2-tile ledge */
            Bb2GridXZ fgrid = { sFollower.actor->gPos.x, sFollower.actor->gPos.z };
            u32 ledgeSeq = follower_find_ledge_takeoff_seq(fgrid);
            if (ledgeSeq != 0u) {
                sFollower.ledgeReplaySeq = ledgeSeq;
                follower_sync_terrain_and_lights();
                return;
            }
            follower_despawn();
            return;
        }
        if (step.action == 1u || step.action == 2u) {
            Bb2GridXZ fromTile = { sFollower.actor->gPos.x, sFollower.actor->gPos.z };
            Bb2GridXZ toTile = { step.targetX, step.targetZ };
            s32 dir = follower_adj_dir(fromTile, toTile);
            if (dir < 0) {
                follower_despawn();
                return;
            }
            sFollower.stepStart = fromTile;
            sFollower.stepDest = toTile;
            sFollower.interpPlayer = playerGrid;
            sFollower.stepProgress = 0;
            sFollower.isMoving = TRUE;
            sFollower.actor->gPos.x = toTile.x;
            sFollower.actor->gPos.z = toTile.z;
            SetActorFaceDirection(sFollower.actor, (u16)dir);
            sFollower.pendingLedgeSeq = 0;
        }
    }

    /* Check ledge jump takeoff when stationary on takeoff tile */
    if (!sFollower.isMoving && (player->movementFlags & 0x420u) == 0x400u) {
        Bb2GridXZ fgrid = { sFollower.actor->gPos.x, sFollower.actor->gPos.z };
        u32 ledgeSeq = follower_find_ledge_takeoff_seq(fgrid);
        if (ledgeSeq != 0u) {
            if (sFollower.pendingLedgeSeq == ledgeSeq) {
                sFollower.ledgeReplaySeq = ledgeSeq;
                sFollower.pendingLedgeSeq = 0;
            } else {
                sFollower.pendingLedgeSeq = ledgeSeq;
            }
        } else {
            sFollower.pendingLedgeSeq = 0;
        }
    } else if (sFollower.isMoving) {
        follower_update_interp();
    }

    if (follower_is_valid()) {
        follower_sync_script_and_params(sFollower.actor);
        follower_sync_terrain_and_lights();
        /* Push newly started step / updated interpolation into the billboard on
         * the same frame so there is no 1-frame stall on tile transitions. */
        follower_sync_billboard_pos(sFollower.actor);
    }
}

/* ============================================================================
 * Interactive Talk / Emote / Reaction Engine (AL4_0x0220C050..0x0220D8AA)
 * ============================================================================ */

static void follower_read_field_fx_range(Field *field, u32 fileId, u32 offset, u32 size, void *dst) {
    FieldEffects *fx = (field != NULL) ? Field_GetFieldEffects(field) : NULL;
    ArcTool *arc = (fx != NULL) ? FieldEffects_GetArc(fx) : NULL;
    if (arc != NULL) {
        GFL_ArcToolReadRange(arc, fileId, offset, size, dst);
    } else {
        MI_CpuFill8(dst, 0, size);
    }
}

static void follower_apply_mood_and_friendship(PartyPkm *pkm) {
    s32 m = (s32)sFollower.mood + (s32)sFollower.seq.moodDelta;
    if (m < -127) m = -127;
    if (m > 127)  m = 127;
    sFollower.mood = (s8)m;

    if (pkm != NULL && sFollower.seq.friendshipDelta != 0) {
        s32 h = (s32)PokemonParty_GetParam(pkm, PKM_PARAM_HAPPINESS, NULL) + (s32)sFollower.seq.friendshipDelta;
        if (h < 0)   h = 0;
        if (h > 255) h = 255;
        PokemonParty_SetParam(pkm, PKM_PARAM_HAPPINESS, (u32)h);
    }
}

static u16 follower_match_reaction_rules(Field *field, u32 startIdx, u32 count, const Bb2ReactionContext *ctx) {
    u8 chunk[12 * 20];
    while (count > 0u) {
        u32 n = (count > 12u) ? 12u : count;
        u32 i;
        follower_read_field_fx_range(field, 190u, startIdx * 20u, n * 20u, chunk);
        for (i = 0; i < n; i++) {
            const u8 *r = chunk + i * 20u;
            u16 w10 = rd16_le(r + 10);
            u16 reactionId = (u16)(w10 >> 6);
            u16 w8, flagReq, terrainReq, zoneTagReq;
            u8 b2, itemReq, hpReq, statusReq, npcReq, typeReq, weatherReq, waterReq, todReq;
            u8 moodIdx, friendIdx, natReq, spGrpReq, genderReq, faceReq;

            if (reactionId == 0u) continue;
            if (GFL_RandomLC(100u) >= r[17]) continue;

            flagReq = rd16_le(r + 18);
            if (flagReq != 0u &&
                !EventWork_FlagGet(GameData_GetEventWork(field->gameData), flagReq)) {
                continue;
            }

            itemReq = r[3] & 31u;
            if (itemReq != 0u) {
                if (itemReq == 9u) {
                    if (ctx->hasItem != 0u) continue;
                } else {
                    if (ctx->itemKind != itemReq) continue;
                }
            }

            hpReq = r[0];
            if (hpReq != 0u && ctx->hpBracket != hpReq) continue;

            b2 = r[2];
            statusReq = (u8)(b2 >> 5);
            if (statusReq != 0u) {
                if (statusReq == 7u) {
                    if (ctx->statusKind == 1u) continue;
                } else if (ctx->statusKind != statusReq) {
                    continue;
                }
            }

            npcReq = (u8)(w10 & 7u);
            if (npcReq != 0u) {
                if (npcReq == 5u) {
                    if (ctx->nearbyNpcs <= 4u) continue;
                } else if (ctx->nearbyNpcs != npcReq) {
                    continue;
                }
            }

            typeReq = r[4] & 31u;
            if (typeReq != 0u && ctx->type1 != typeReq && ctx->type2 != typeReq) continue;

            w8 = rd16_le(r + 8);
            weatherReq = (u8)(w8 & 7u);
            if (weatherReq != 0u && ctx->weatherCat != weatherReq) continue;

            terrainReq = rd16_le(r + 14);
            if (terrainReq != 0u && terrainReq != ctx->terrainCat) continue;

            waterReq = r[5];
            if (waterReq != 0u && ctx->isWaterTile != waterReq) continue;

            zoneTagReq = rd16_le(r + 12);
            if (zoneTagReq != 0u && ctx->zoneTag != zoneTagReq) continue;

            todReq = (u8)((w10 >> 3) & 7u);
            if (todReq != 0u && ctx->timeOfDay != todReq) continue;

            moodIdx = r[1] & 15u;
            if (moodIdx != 0u) {
                s8 lo, hi;
                if (moodIdx > 10u) continue;
                lo = (s8)bb2_al4_u8(BB2_AL4_MOOD_RANGES + (u32)(moodIdx - 1u) * 2u);
                hi = (s8)bb2_al4_u8(BB2_AL4_MOOD_RANGES + (u32)(moodIdx - 1u) * 2u + 1u);
                if (ctx->mood < lo || ctx->mood > hi) continue;
            }

            friendIdx = (u8)(r[1] >> 4);
            if (friendIdx != 0u) {
                u8 lo, hi;
                if (friendIdx > 10u) continue;
                lo = bb2_al4_u8(BB2_AL4_FRIEND_RANGES + (u32)(friendIdx - 1u) * 2u);
                hi = bb2_al4_u8(BB2_AL4_FRIEND_RANGES + (u32)(friendIdx - 1u) * 2u + 1u);
                if (ctx->happiness < lo || ctx->happiness > hi) continue;
            }

            natReq = b2 & 7u;
            if (natReq != 0u && ctx->natureGroup != natReq) continue;

            spGrpReq = r[6];
            if (spGrpReq != 0u) {
                if (spGrpReq <= 249u) {
                    if (ctx->speciesGroup != spGrpReq) continue;
                } else if (spGrpReq == 255u) {
                    continue;
                } else {
                    u8 lo = bb2_al4_u8(BB2_AL4_SPECIES_GROUP_RANGES + (u32)(spGrpReq - 250u) * 2u);
                    u8 hi = bb2_al4_u8(BB2_AL4_SPECIES_GROUP_RANGES + (u32)(spGrpReq - 250u) * 2u + 1u);
                    if (ctx->speciesGroup < lo || ctx->speciesGroup > hi) continue;
                }
            }

            genderReq = (u8)((b2 >> 3) & 3u);
            if (genderReq != 0u && ctx->genderCat != genderReq) continue;

            faceReq = (u8)(w8 >> 13);
            if (faceReq != 0u && ctx->facingCat != faceReq) continue;

            return reactionId;
        }
        startIdx += n;
        count -= n;
    }
    return 0;
}

static void bb2_emote_task_init(FieldEffectTask *task, void *workPtr) {
    Bb2FollowerEmoteTaskWork *w = (Bb2FollowerEmoteTaskWork *)workPtr;
    const Bb2EmotionBubbleParams *p = (const Bb2EmotionBubbleParams *)FieldEffects_GetObjectParam(task);

    MI_CpuFill8(w, 0, sizeof(*w));
    w->params = *p;
    w->params.emotionBubble = &w->localBubble;
    w->localBubble.effects = Field_GetFieldEffects(w->params.field);
    w->localBubble.depthOffset = 4;
    w->emoteId = sFollower.activeEmoteId;
    w->speed = FX32_CONST(6);

    if (w->emoteId != 0u && w->emoteId <= 14u && w->localBubble.effects != NULL) {
        ArcTool *arc = FieldEffects_GetArc(w->localBubble.effects);
        u16 baseFile = bb2_al4_u16(BB2_AL4_EMOTE_FILES + (u32)w->emoteId * 2u);
        if (arc != NULL && baseFile != 0u) {
            int i;
            for (i = 0; i < 2; i++) {
                G3DResource *res = GFL_G3DSystemReadArcToolResource(arc, baseFile + (u32)i);
                w->localBubble.resources[i] = res;
                if (res != NULL) {
                    GFL_G3DResourceUploadTexData(res);
                    w->localBubble.models[i] = GFL_G3DMdlCreate(res, 0, res);
                    if (w->localBubble.models[i] != NULL) {
                        NNS_G3dMdlSetMdlFogEnableFlagAll(GFL_G3DMdlGetEngineModel(w->localBubble.models[i])->resMdl, FALSE);
                        w->localBubble.actors[i] = GFL_G3DActorCreate(w->localBubble.models[i], NULL, 0);
                    }
                }
            }
        }
    }
    FieldEffects_UpdateObject(task);
}

static void bb2_emote_task_delete(FieldEffectTask *task, void *workPtr) {
    Bb2FollowerEmoteTaskWork *w = (Bb2FollowerEmoteTaskWork *)workPtr;
    int i;
    (void)task;

    for (i = 0; i < 2; i++) {
        if (w->localBubble.actors[i] != NULL) GFL_G3DActorFree(w->localBubble.actors[i]);
        if (w->localBubble.models[i] != NULL) GFL_G3DMdlFree(w->localBubble.models[i]);
        if (w->localBubble.resources[i] != NULL) {
            GFL_G3DResourceFreeTexData(w->localBubble.resources[i]);
            GFL_G3DResourceFree(w->localBubble.resources[i]);
        }
    }
}

static void bb2_emote_task_update(FieldEffectTask *task, void *workPtr) {
    Bb2FollowerEmoteTaskWork *w = (Bb2FollowerEmoteTaskWork *)workPtr;

    if (w->phase == 0u) {
        if (sFollower.activeAnimId != 0u && sFollower.kfIdx < 10u) {
            const Bb2ReactionKeyframe *kf = &sFollower.kfs[sFollower.kfIdx];
            if (kf->dirCmd != 0xFFu) {
                u8 dur = (kf->duration == 0u) ? 1u : kf->duration;
                if (sFollower.kfFrame == 0u) {
                    sFollower.emoteOffset.x += (fx32)kf->dx << 12;
                    if (!sFollower.noVerticalBounce) {
                        sFollower.emoteOffset.y += (fx32)kf->dy << 12;
                    }
                    sFollower.emoteOffset.z += (fx32)kf->dz << 12;
                    if (kf->playCry != 0u &&
                        (sFollower.activeCryFlag == 0x094Bu || sFollower.activeCryFlag == 0x094Cu)) {
                        u32 h = PokemonVoice_Play(sFollower.activeAnimSpecies, sFollower.activeAnimForm,
                                                  0x40u, 0, 0, 0, 0, NULL);
                        if (sFollower.activeCryFlag == 0x094Cu) {
                            PokemonVoice_AdjustSpeed(h, -2720);
                        }
                    }
                    if (kf->dirCmd >= 1u && kf->dirCmd <= 4u && sFollower.actor != NULL) {
                        ChangeActorDirection(sFollower.actor, (u16)(kf->dirCmd - 1u));
                    }
                }
                sFollower.kfFrame++;
                if (sFollower.kfFrame >= dur) {
                    sFollower.kfFrame = 0;
                    sFollower.kfIdx++;
                }
                return;
            }
        }

        /* Keyframes complete -> transition to emote bubble phase */
        sFollower.activeAnimId = 0;
        sFollower.emoteOffset.x = 0;
        sFollower.emoteOffset.y = 0;
        sFollower.emoteOffset.z = 0;
        if (sFollower.actor != NULL) {
            ChangeActorDirection(sFollower.actor, sFollower.savedFaceDir);
        }
        w->phase = 1u;
        if (w->emoteId != 0u) {
            GFL_SoundSEPlay(0x054Cu);
        } else {
            w->done = TRUE;
            return;
        }
    }

    w->animTick++;
    w->params.kind = (w->animTick >> 2) & 1u;
    FieldEffectEmotionBubble_UpdateHeldTask(task, workPtr);
}

static void bb2_emote_task_draw(FieldEffectTask *task, void *workPtr) {
    Bb2FollowerEmoteTaskWork *w = (Bb2FollowerEmoteTaskWork *)workPtr;

    if (sFollower.pendingScreenYCheck) {
        sFollower.pendingScreenYCheck = FALSE;
        if (sFollower.playerActor != NULL) {
            int sx = 0, sy = 0;
            NNS_G3dWorldPosToScrPos(&sFollower.playerActor->wPosition, &sx, &sy);
            if (sy > 159) {
                sFollower.dialogueParam |= 0x1000u;
                if (sFollower.actor != NULL) {
                    sFollower.actor->userParam2 = sFollower.dialogueParam;
                }
            }
        }
    }

    if (w->emoteId != 0u && w->phase != 0u && w->localBubble.actors[w->params.kind] != NULL) {
        FieldEffectEmotionBubble_DrawTask(task, workPtr);
    }
}

static const FieldEffectTaskVTable sFollowerEmoteTaskVTable = {
    sizeof(Bb2FollowerEmoteTaskWork),
    bb2_emote_task_init,
    bb2_emote_task_delete,
    bb2_emote_task_update,
    bb2_emote_task_draw,
};

BOOL bb2_follower_handle_mark_wait_excl(FieldActor *actor) {
    u16 *work5006;
    u16 cmd;
    u32 *moveWork;
    MMSystem *sys;
    Field *field;
    FieldEffects *fx;
    PartyPkm *pkm;
    u32 slot = 0xFFFFu;
    u32 stepCount = 0;

    follower_ensure_init();
    if (actor == NULL || actor != sFollower.actor) {
        return FALSE;
    }

    work5006 = bb2_event_work_get_work_ptr(BB2_WORK_FOLLOWER_EMOTE_CMD);
    cmd = (work5006 != NULL) ? *work5006 : 0u;
    if (work5006 != NULL) {
        *work5006 = 0u;
    }
    sFollower.inCustomEmote = (cmd != 0u);
    if (cmd == 0u) {
        return FALSE;
    }

    sFollower.emoteLock = 1;
    moveWork = FieldActor_InitMoveCommandWork(actor, 8u);
    sys = GetActorMModelSystem(actor);
    field = GetMMSystemField(sys);
    fx = Field_GetFieldEffects(field);
    pkm = follower_get_lead_pkm(field, &slot);

    sFollower.activeAnimId = 0;
    sFollower.dialogueParam = 0;
    sFollower.activeEmoteId = 0;

    if (pkm != NULL) {
        if (cmd == 1u) {
            Bb2ReactionContext ctx;
            u32 item, hp, maxHp, status, nature, gender, species, weather, tileType = 0, dir;
            u32 nearby = 0;
            u16 zoneMeta[2] = { 0, 0 };
            u16 reactionId = 0;
            RTCTime rtc;
            FieldActor *player = FindPlayerFieldActor(sys);

            MI_CpuFill8(&ctx, 0, sizeof(ctx));
            item = PokemonParty_GetParam(pkm, PKM_PARAM_ITEM, NULL);
            ctx.hasItem = (item != 0u) ? 1u : 0u;
            ctx.itemKind = (item == 0u) ? 8u : ((item >= 149u && item <= 212u) ? 6u : 4u);

            hp = PokemonParty_GetParam(pkm, PKM_PARAM_HP, NULL);
            maxHp = PokemonParty_GetParam(pkm, PKM_PARAM_MAX_HP, NULL);
            if (hp * 100u >= maxHp * 100u) ctx.hpBracket = 1u;
            else if (hp * 100u >= maxHp * 75u) ctx.hpBracket = 2u;
            else if (hp * 100u >= maxHp * 50u) ctx.hpBracket = 3u;
            else if (hp * 100u >= maxHp * 25u) ctx.hpBracket = 4u;
            else ctx.hpBracket = 5u;

            status = PokemonParty_GetParam(pkm, PKM_PARAM_STATUS, NULL);
            if (status & 0x88u)      ctx.statusKind = 5u;
            else if (status & 0x07u) ctx.statusKind = 8u;
            else if (status & 0x10u) ctx.statusKind = 2u;
            else if (status & 0x20u) ctx.statusKind = 3u;
            else if (status & 0x40u) ctx.statusKind = 4u;
            else                     ctx.statusKind = 1u;

            ctx.type1 = (u8)(PokemonParty_GetParam(pkm, PKM_PARAM_TYPE1, NULL) + 1u);
            ctx.type2 = (u8)(PokemonParty_GetParam(pkm, PKM_PARAM_TYPE2, NULL) + 1u);
            ctx.happiness = (u8)PokemonParty_GetParam(pkm, PKM_PARAM_HAPPINESS, NULL);

            nature = PokemonParty_GetParam(pkm, PKM_PARAM_NATURE, NULL);
            ctx.natureGroup = (nature <= 24u) ? bb2_al4_u8(BB2_AL4_NATURE_GROUPS + nature) : 0u;

            gender = PokemonParty_GetParam(pkm, PKM_PARAM_SEX, NULL);
            ctx.genderCat = (u8)((gender != 0u ? 1u : 0u) + 1u);

            species = PokemonParty_GetParam(pkm, PKM_PARAM_SPECIES, NULL);
            if (species <= 0x043Du) {
                follower_read_field_fx_range(field, 194u, species, 1u, &ctx.speciesGroup);
            }

            if (player != NULL && sys != NULL && sys->actorHeap != NULL) {
                u32 i;
                for (i = 0; i < sys->actorCapacity; i++) {
                    FieldActor *a = &sys->actorHeap[i];
                    if ((a->flags & 1u) == 0u || a == player || a == actor) continue;
                    if (iabs32((s32)a->gPos.x - (s32)actor->gPos.x) <= 1 &&
                        iabs32((s32)a->gPos.z - (s32)actor->gPos.z) <= 1) {
                        nearby++;
                    }
                }
            }
            ctx.nearbyNpcs = (nearby > 5u) ? 5u : (u8)nearby;

            weather = GetNowWeather(field->gameData);
            ctx.weatherCat = (weather == 0u) ? 1u : ((weather == 2u) ? 3u : 0u);

            {
                VecFx32 wp = actor->wPosition;
                if (!GetTileTypeAtPositionByActor(actor, &wp, &tileType)) {
                    tileType = 0;
                }
            }
            {
                u16 tc = (u16)(tileType & 0xFFFFu);
                ctx.terrainCat = (tc >= 2u && tc <= 36u) ? bb2_al4_u8(BB2_AL4_TERRAIN_CATS + (u32)(tc - 2u)) : 0u;
            }
            ctx.isWaterTile = ((tileType & 0x40000u) != 0u) ? 2u : 1u;

            RTC_GetCachedTime(&rtc);
            if (rtc.hour <= 3u)       ctx.timeOfDay = 5u;
            else if (rtc.hour <= 9u)  ctx.timeOfDay = 1u;
            else if (rtc.hour <= 16u) ctx.timeOfDay = 2u;
            else if (rtc.hour <= 19u) ctx.timeOfDay = 3u;
            else                      ctx.timeOfDay = 4u;

            ctx.mood = sFollower.mood;
            dir = GetActorFaceDirection(actor);
            ctx.facingCat = (dir <= 3u) ? bb2_al4_u8(BB2_AL4_FACE_CATS + dir) : 0u;

            if (sFollower.lastZoneId <= 0x04E5u) {
                follower_read_field_fx_range(field, 191u, sFollower.lastZoneId * 4u, 4u, zoneMeta);
            }
            ctx.zoneRuleGroup = zoneMeta[0];
            ctx.zoneTag = zoneMeta[1];

            reactionId = follower_match_reaction_rules(field, 0u, 12u, &ctx);
            if (reactionId == 0u && ctx.zoneRuleGroup != 0u) {
                reactionId = follower_match_reaction_rules(field, 40u + (u32)ctx.zoneRuleGroup * 30u, 30u, &ctx);
            }
            if (reactionId == 0u) {
                reactionId = follower_match_reaction_rules(field, 12u, 58u, &ctx);
            }

            if (reactionId != 0u) {
                follower_read_field_fx_range(field, 192u, (u32)(reactionId - 1u) * 52u, sizeof(sFollower.seq),
                                             &sFollower.seq);
                sFollower.activeStepIdx = 0;
                sFollower.heldItem = (u16)item;
                sFollower.activeAnimSpecies = (u16)species;
                sFollower.activeAnimForm = (u16)PokemonParty_GetParam(pkm, PKM_PARAM_FORM, NULL);
            } else {
                MI_CpuFill8(&sFollower.seq, 0xFF, sizeof(sFollower.seq));
                sFollower.seq.hasBranch = 0;
                sFollower.seq.friendshipDelta = 0;
                sFollower.seq.moodDelta = 0;
                sFollower.activeStepIdx = 5;
            }
        } else if (cmd == 2u || cmd == 3u) {
            u16 nextId = (cmd == 2u) ? sFollower.seq.yesNextId : sFollower.seq.noNextId;
            if (nextId != 0u) {
                follower_read_field_fx_range(field, 192u, (u32)(nextId - 1u) * 52u, sizeof(sFollower.seq),
                                             &sFollower.seq);
                sFollower.activeStepIdx = 0;
            } else {
                sFollower.activeStepIdx = 5;
            }
        } else {
            sFollower.activeStepIdx++;
        }

        for (stepCount = 0; stepCount < 5u; stepCount++) {
            if (sFollower.seq.steps[stepCount].animId == 0xFFFFu) break;
        }

        if (sFollower.activeStepIdx < stepCount) {
            const Bb2ReactionStep *st = &sFollower.seq.steps[sFollower.activeStepIdx];
            u16 msg = (st->msgId != 0u) ? (u16)(st->msgId + 16u) : 0u;
            u16 flags = (sFollower.activeStepIdx + 1u < stepCount)
                            ? 0x0400u
                            : (sFollower.seq.hasBranch ? 0x0800u : 0u);

            sFollower.activeAnimId = st->animId;
            sFollower.activeCryFlag = st->cryFlag;
            sFollower.activeEmoteId = (st->emoteId <= 14u) ? st->emoteId : 0u;
            sFollower.kfIdx = 0;
            sFollower.kfFrame = 0;
            sFollower.emoteOffset.x = 0;
            sFollower.emoteOffset.y = 0;
            sFollower.emoteOffset.z = 0;
            sFollower.savedFaceDir = (u8)GetActorFaceDirection(actor);
            sFollower.noVerticalBounce = (sFollower.activeAnimSpecies == 50u || sFollower.activeAnimSpecies == 51u) ? 1u : 0u;

            if (sFollower.activeAnimId != 0u) {
                follower_read_field_fx_range(field, 193u, (u32)(sFollower.activeAnimId - 1u) * 80u,
                                             sizeof(sFollower.kfs), sFollower.kfs);
            }
            sFollower.dialogueParam = (u16)(msg | flags);
            if (sFollower.activeStepIdx + 1u >= stepCount) {
                follower_apply_mood_and_friendship(pkm);
            }
        } else if (cmd != 4u) {
            follower_apply_mood_and_friendship(pkm);
        }
    }

    sFollower.pendingScreenYCheck = TRUE;
    actor->userParam1 = sFollower.heldItem;
    actor->userParam2 = sFollower.dialogueParam;

    {
        Bb2EmotionBubbleParams eparams;
        VecFx32 pos = actor->wPosition;
        FieldEffectTask *task;

        MI_CpuFill8(&eparams, 0, sizeof(eparams));
        eparams.kind = 0;
        eparams.playSE = FALSE;
        eparams.actor = actor;
        FieldActor_GetIdentity(actor, &eparams.identity);
        eparams.field = field;
        task = FieldEffects_TCBCreate(fx, &sFollowerEmoteTaskVTable, &pos, 0, &eparams, sizeof(eparams));
        if (moveWork != NULL) {
            moveWork[1] = (u32)(uintptr_t)task;
        }
    }

    FieldActor_NextActionCommandState(actor);
    return TRUE;
}

BOOL bb2_follower_get_local_pose(int32_t *outX, int32_t *outY, int32_t *outZ, u8 *outDir, u8 *outMoving, int32_t *outJumpY) {
    if (sFollower.actor == NULL) {
        return FALSE;
    }
    if (outX != NULL) *outX = (s32)sFollower.actor->wPosition.x;
    if (outY != NULL) *outY = (s32)sFollower.actor->wPosition.y;
    if (outZ != NULL) *outZ = (s32)sFollower.actor->wPosition.z;
    if (outDir != NULL) *outDir = (u8)(GetActorFaceDirection(sFollower.actor) & 3u);
    if (outMoving != NULL) *outMoving = sFollower.isMoving ? 1u : 0u;
    if (outJumpY != NULL) *outJumpY = (s32)sFollower.jumpArcOffsetY;
    return TRUE;
}

void bb2_follower_sync_remote_actor(Field *field, FieldActor *actor, fx32 jumpY) {
    FieldBillboardActor *fba;
    BillboardActorSystem *bbSys;
    u16 bbIdx;
    u32 tileFlags, shadowGroup, i;

    if (actor == NULL) {
        return;
    }
    follower_ensure_init();
    if (actor->sceneNodeVTable != &sFollowerSceneNodeVTable) {
        actor->sceneNodeVTable = &sFollowerSceneNodeVTable;
    }
    actor->flags &= ~0x10u;
    if (actor->uid >= 0x00E8u && actor->uid < 0x00F0u) {
        sRemoteFollowerJumpY[actor->uid - 0x00E8u] = jumpY;
    }
    if (sFollower.actor == NULL && field != NULL) {
        follower_update_cam_dir(field);
    }

    tileFlags = GetTileFlags(GetCachedTileUnderActor(actor));
    FieldActor_SetShadowGroup(actor, (tileFlags >> 8) & 1u);

    fba = FieldActor_GetFieldBillboardActor(actor);
    if (fba == NULL) return;
    bbSys = FieldBillboardActor_GetBillboardActorSystem(fba);
    if (bbSys == NULL) return;
    bbIdx = (u16)FieldActor_GetBillboardActorIdx(actor, 0);
    if (bbIdx == 0xFFFFu) return;

    shadowGroup = FieldActor_GetShadowGroup(actor);
    for (i = 0; i < 4u; i++) {
        BillboardActorSystem_SetActorLight(bbSys, bbIdx, (i == (shadowGroup ? 3u : 0u)) ? TRUE : FALSE, i);
    }
}
