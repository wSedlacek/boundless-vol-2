#include "unwritten_bw1_gyms.h"
#include "unwritten_bw1_offsets.h"
#include "unwritten_bw1_statics.h"
#include "unwritten_campaign.h"
#include "unwritten_fracture.h"
#include "unwritten_fracture_ui.h"
#include "unwritten_save_timeskip.h"
#include "unwritten_ui_events.h"

#include "constants/arc.h"
#include "constants/items.h"
#include "field/field_grid.h"
#include "system/zone/zone_data.h"
#include "constants/directions.h"
#include "constants/sound.h"
#include "field/actor/actor.h"
#include "field/event/event_map_change.h"
#include "field/map/map.h"
#include "field/map/map_g3d_mapper.h"
#include "field/map/map_no_grid_mapper.h"
#include "system/save_data/save_data_gimmick.h"
#include "field/map/map_expansion_obj.h"
#include "field/player/player.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/heap/heap.h"
#include "gfl/input/input_key.h"
#include "nitro/fx.h"
#include "system/game/game_data.h"
#include "system/game/game_event.h"
#include "system/game/game_event_work.h"
#include "system/game/game_system.h"
#include "system/save_data/save_data_bag.h"
#include "system/sound/sound_system.h"

#define UNWRITTEN_BW1_ZONE_STRIATON_GYM       (UNWRITTEN_BW1_ZONE_BASE + 7u)   /* 1287 */
#define UNWRITTEN_BW1_ZONE_ROUTE_1            (UNWRITTEN_BW1_ZONE_BASE + UNWRITTEN_BW1_RAW_ROUTE_1)
#define UNWRITTEN_BW1_WORK_ROUTE_1_DEMO       0x407Cu /* Route 1 script 634: 2 once Juniper's catching demo ends */
#define UNWRITTEN_BW1_ZONE_NACRENE_GYM        (UNWRITTEN_BW1_ZONE_BASE + 18u)  /* 1298 */
#define UNWRITTEN_BW1_ZONE_NACRENE_B1F        (UNWRITTEN_BW1_ZONE_BASE + 19u)  /* 1299 */
#define UNWRITTEN_BW1_ZONE_CASTELIA_GYM       (UNWRITTEN_BW1_ZONE_BASE + 29u)  /* 1309 */
#define UNWRITTEN_BW1_ZONE_CASTELIA_CITY      (UNWRITTEN_BW1_ZONE_BASE + 31u)  /* 1311 */
#define UNWRITTEN_BW1_ZONE_CASTELIA_PIER      (UNWRITTEN_BW1_ZONE_BASE + 36u)  /* 1316 (Liberty Pier) */
#define UNWRITTEN_BW1_ZONE_DRIFTVEIL_GYM      (UNWRITTEN_BW1_ZONE_BASE + 97u)  /* 1377 */
#define UNWRITTEN_BW1_ZONE_MISTRALTON_GYM     (UNWRITTEN_BW1_ZONE_BASE + 108u) /* 1388 */
#define UNWRITTEN_BW1_ZONE_OPELUCID_GYM       (UNWRITTEN_BW1_ZONE_BASE + 121u) /* 1401 */
#define UNWRITTEN_BW1_ZONE_DESERT_RESORT_EXT  (UNWRITTEN_BW1_ZONE_BASE + 157u) /* 1437 */
#define UNWRITTEN_BW1_ZONE_DESERT_RESORT_IN   (UNWRITTEN_BW1_ZONE_BASE + 158u) /* 1438 */
#define UNWRITTEN_BW1_ZONE_RELIC_CASTLE_1F    (UNWRITTEN_BW1_ZONE_BASE + 160u) /* 1440 */

#define UNWRITTEN_ITEM_DEXNAV                 431u
#define UNWRITTEN_ITEM_LIBERTY_PASS           574u
#define UNWRITTEN_ITEM_BEEDRILLITE            685u
#define UNWRITTEN_ITEM_KEY_STONE              1001u

/* Script 14 numbers the switches by type, not by row. The last three actors are curtains. */
static const struct { u8 x, z; } kStriatonTiles[] = {
    {12, 16}, {15, 36}, {9, 26}, {12, 36}, {15, 26}, {9, 36}, {12, 26}, {15, 16}, {9, 16},
    {12, 34}, {12, 24}, {12, 14},
};

#define GYM_RESOURCE(i) { ARCID_GIMMICK_TBL, (i) + 1, 0, 0 }
static const G3DSceneResourceSetup kStriatonResources[] = {
    GYM_RESOURCE(0), GYM_RESOURCE(1), GYM_RESOURCE(2), GYM_RESOURCE(3), GYM_RESOURCE(4),
    GYM_RESOURCE(5), GYM_RESOURCE(6), GYM_RESOURCE(7), GYM_RESOURCE(8), GYM_RESOURCE(9),
    GYM_RESOURCE(10), GYM_RESOURCE(11), GYM_RESOURCE(12), GYM_RESOURCE(13), GYM_RESOURCE(14),
};
#undef GYM_RESOURCE

static const G3DSceneAnimationSetup kStriatonAnims[] = {
    {1, 0}, {2, 0}, {4, 0}, {5, 0}, {7, 0}, {8, 0}, {10, 0}, {12, 0}, {14, 0},
};
#define GYM_ACTOR(model, anim, count) { model, 0, model, 0, &kStriatonAnims[anim], count }
static const G3DSceneActorSetup kStriatonActors[] = {
    GYM_ACTOR(0, 0, 2), GYM_ACTOR(3, 2, 2), GYM_ACTOR(6, 4, 2),
    GYM_ACTOR(0, 0, 2), GYM_ACTOR(3, 2, 2), GYM_ACTOR(6, 4, 2),
    GYM_ACTOR(0, 0, 2), GYM_ACTOR(3, 2, 2), GYM_ACTOR(6, 4, 2),
    GYM_ACTOR(9, 6, 1), GYM_ACTOR(11, 7, 1), GYM_ACTOR(13, 8, 1),
};
#undef GYM_ACTOR
static const G3DSceneSetup kStriatonScene = {
    kStriatonResources, NELEMS(kStriatonResources), kStriatonActors, NELEMS(kStriatonActors),
};

static Field *sStriatonField;
static u16 sOpenCurtains;

static void striaton_init(Field *field)
{
    if (Field_GetPlayerStateZoneID(field) != UNWRITTEN_BW1_ZONE_STRIATON_GYM ||
        GFL_ArcSystemGetDataMax(ARCID_GIMMICK_TBL) < 16) {
        return;
    }
    FieldExpObjSystem *objects = Field_GetExpObjSystem(field);
    LoadFieldExpandObjData(objects, &kStriatonScene, 0);
    sStriatonField = field;
    for (u16 i = 0; i < NELEMS(kStriatonTiles); i++) {
        SRTMatrix *matrix = FieldExpObj_GetActorMatrixPtr(objects, 0, i);
        matrix->translation.x = (kStriatonTiles[i].x << 16) + 0x8000;
        matrix->translation.z = (kStriatonTiles[i].z << 16) + 0x8000;
        for (u16 j = 0; j < kStriatonActors[i].animationCount; j++) {
            FieldExpObjAnim *anim = FieldExpObj_GetAnimInfo(objects, 0, i, j);
            FieldExpObj_SetAnim(objects, 0, i, j, TRUE);
            FieldExpObjAnim_SetLooped(anim, FALSE);
            FieldExpObjAnim_SetPaused(anim, TRUE);
        }
    }
    /* Continuing inside the gym can skip the map's curtain setup script. */
    GameData *gd = GSYS_GetGameData(Field_GetGameSystem(field));
    u16 progress = *EventWork_GetWorkPtr(GameData_GetEventWork(gd), 0x4082);
    static const u8 masks[] = {0, 0, 1, 3, 7, 7};
    unwritten_striaton_restore(progress < NELEMS(masks) ? masks[progress] : 0);
}

static void striaton_end(Field *field)
{
    if (field == sStriatonField) {
        FieldExpObj_FreeScene(Field_GetExpObjSystem(field), 0);
        sStriatonField = NULL;
    }
}

static BOOL striaton_blocked(Field *field, s16 x, s16 z, u16 dir)
{
    /* Allow a player saved beyond an unsolved curtain in an older build to walk back. */
    if (field == sStriatonField && dir == DIR_UP && x >= 9 && x <= 15) {
        for (u16 i = 0; i < 3; i++) {
            if (z == kStriatonTiles[9 + i].z && !(sOpenCurtains & (1u << i))) {
                return TRUE;
            }
        }
    }
    return FALSE;
}

void unwritten_striaton_restore(u16 mask)
{
    if (!sStriatonField) {
        return;
    }
    FieldExpObjSystem *objects = Field_GetExpObjSystem(sStriatonField);
    sOpenCurtains = mask & 7;
    for (u16 i = 0; i < 3; i++) {
        FieldExpObjAnim *anim = FieldExpObj_GetAnimInfo(objects, 0, 9 + i, 0);
        FieldExpObjAnim_SetPaused(anim, TRUE);
        FieldExpObj_SetAnimFrame(objects, 0, 9 + i, 0,
                                 (sOpenCurtains & (1u << i)) ? FieldExpObjAnim_GetLastFrame(anim) : 0);
    }
}

void unwritten_striaton_open(u16 row)
{
    if (sStriatonField && row < 3) {
        FieldExpObjSystem *objects = Field_GetExpObjSystem(sStriatonField);
        sOpenCurtains |= 1u << row;
        FieldExpObjAnim_SetPaused(FieldExpObj_GetAnimInfo(objects, 0, 9 + row, 0), FALSE);
    }
}

void unwritten_striaton_switch(u16 button, BOOL pressed)
{
    if (!sStriatonField || button >= 9) {
        return;
    }
    FieldExpObjSystem *objects = Field_GetExpObjSystem(sStriatonField);
    for (u16 j = 0; j < kStriatonActors[button].animationCount; j++) {
        FieldExpObjAnim *anim = FieldExpObj_GetAnimInfo(objects, 0, button, j);
        FieldExpObj_SetAnimFrame(objects, 0, button, j, 0);
        FieldExpObjAnim_SetPaused(anim, !pressed);
    }
}

/* Resource numbers are local to each BW1 scene in the expanded gimmick archive. */
typedef struct {
    u8 model;
    s8 x, y, z;
    u8 anim, count;
    u8 yaw;
} GymObject;

static const GymObject kBooks[] = {{0, 13, 0, 9, 1, 1}};

static const GymObject kHoney[] = {
    {3,26,0,17,12,2}, {3,38,0,17,12,2}, {3,20,0,21,12,2}, {3,32,0,21,12,2},
    {3,44,0,21,12,2}, {3,26,0,25,12,2}, {3,32,0,29,12,2}, {3,44,0,29,12,2},
    {0,30,0,17}, {1,34,0,17}, {0,24,0,21}, {1,28,0,21}, {0,36,0,21},
    {1,40,0,21}, {1,22,0,25}, {1,28,0,29}, {0,36,0,29}, {1,40,0,29},
    {26,32,0,17}, {26,26,0,21}, {26,38,0,21}, {26,20,0,25},
    {26,26,0,29}, {26,38,0,29}, {26,32,0,33},
    {27,32,0,17}, {27,26,0,21}, {27,38,0,21}, {27,20,0,25},
    {27,26,0,29}, {27,38,0,29}, {27,32,0,33},
};

static const GymObject kMine[] = {
    {0,20,50,25}, {0,20,40,21}, {0,10,40,25}, {0,15,30,25},
    {0,10,30,21}, {1,15,50,21}, {2,15,-40,24,7,1}, {0,15,50,25},
};

static const GymObject kCannons[] = {
    {0,15,0,28,1,8,0}, {0,10,2,19,1,8,0}, {0,20,4,29,1,8,1}, {0,10,4,25,1,8,3},
    {0,15,4,13,1,8,1}, {0,5,6,8,1,8,2}, {0,7,6,36,1,8,3}, {0,26,6,34,1,8,0},
    {0,24,6,6,1,8,1}, {0,15,10,3,1,8,2},
};

static const GymObject kDragons[] = {
    {0,12,0,31,4,8,2}, {1,12,0,29,14,2,2}, {2,12,0,29,12,2,2}, {16,17,0,29,17,1}, {16,7,0,29,17,1},
    {0,42,0,21,4,8}, {1,42,0,23,14,2}, {2,42,0,23,12,2}, {16,37,0,22,17,1}, {16,47,0,22,17,1},
    {0,27,6,26,4,8}, {1,27,6,28,14,2}, {2,27,6,28,12,2}, {16,22,6,27,17,1}, {16,32,6,27,17,1},
    {3,32,0,32,18,1},
};

static Field *sGym;
static u16 sZone;
static u32 *sState;
static FieldExpObjSystem *sObjects;

static void set_animation(u16 actor, u16 anim, BOOL finished, BOOL play)
{
    FieldExpObjAnim *info = FieldExpObj_GetAnimInfo(sObjects, 0, actor, anim);
    FieldExpObj_SetAnim(sObjects, 0, actor, anim, TRUE);
    FieldExpObjAnim_SetLooped(info, FALSE);
    FieldExpObj_SetAnimFrame(sObjects, 0, actor, anim, finished ? FieldExpObjAnim_GetLastFrame(info) : 0);
    FieldExpObjAnim_SetPaused(info, !play);
}

static void load_scene(const GymObject *items, u16 count, u16 base, u16 resources)
{
    G3DSceneResourceSetup files[28];
    G3DSceneActorSetup actors[32];
    G3DSceneAnimationSetup animations[28];
    for (u16 i = 0; i < resources; i++) {
        files[i] = (G3DSceneResourceSetup){ARCID_GIMMICK_TBL, base + i, 0, 0};
        animations[i] = (G3DSceneAnimationSetup){i, 0};
    }
    for (u16 i = 0; i < count; i++) {
        const GymObject *item = &items[i];
        actors[i] = (G3DSceneActorSetup){item->model, 0, item->model, 0, &animations[item->anim], item->count};
    }
    G3DSceneSetup scene = {files, resources, actors, count};
    LoadFieldExpandObjData(sObjects, &scene, 0);
    for (u16 i = 0; i < count; i++) {
        SRTMatrix *matrix = FieldExpObj_GetActorMatrixPtr(sObjects, 0, i);
        matrix->translation.x = items[i].x * 65536 + 0x8000;
        matrix->translation.y = items[i].y * 65536;
        matrix->translation.z = items[i].z * 65536 + 0x8000;
        if (items == kDragons && i % 5 < 3) {
            matrix->translation.z -= 0x8000;
        }
        if (items[i].yaw) {
            u16 angle = items[i].yaw * 0x4000;
            MTX_RotY33_(&matrix->rotation, FX_SinIdx(angle), FX_CosIdx(angle));
        }
        FieldExpObj_SetActorCulling(sObjects, 0, i, TRUE);
    }
}

static const u8 kPlateMasks[] = {3,12,24,32,64,192,0};

static void update_honey(void)
{
    for (u16 i = 0; i < 7; i++) {
        BOOL open = (*sState & kPlateMasks[i]) == kPlateMasks[i];
        FieldExpObj_SetActorHidden(sObjects, 0, 18 + i, open);
        FieldExpObj_SetActorHidden(sObjects, 0, 25 + i, !open);
    }
    for (u16 i = 0; i < 10; i++) {
        static const u8 switches[] = {0,1,2,3,3,4,5,6,6,7};
        FieldExpObj_SetActorHidden(sObjects, 0, 8 + i, (*sState >> switches[i]) & 1);
    }
}

typedef struct { u8 x, z, width, depth; s8 y; } MineFloor;
static const MineFloor kFloors[] = {
    {7,19,17,1,50}, {7,23,17,1,50}, {13,24,5,3,50},
    {7,19,17,1,40}, {7,20,1,3,40}, {7,23,17,1,40},
    {7,19,6,1,30}, {7,23,11,1,30},
};
static const s8 kLiftEnds[] = {40,50,30,40,50,-59};

static void position_lift(u16 index)
{
    const GymObject *lift = &kMine[index];
    s32 height = (sState[index] ? kLiftEnds[index] : lift->y) * 65536;
    FieldExpObj_GetActorMatrixPtr(sObjects, 0, index)->translation.y = height;
    HeightExList *list = FieldG3DMapper_GetHeightEx(Field_GetG3DMapper(sGym));
    u8 half = index == 5 ? 1 : 2;
    HeightEx_SetAreaInUse(8 + index, FALSE, list);
    HeightEx_SetArea(8 + index, lift->x - half, lift->z - 1, half * 2 + 1, 3, height, 0x800000, list);
}

static void init_mine(void)
{
    HeightExList *list = FieldG3DMapper_GetHeightEx(Field_GetG3DMapper(sGym));
    for (u8 i = 0; i < NELEMS(kFloors); i++) {
        const MineFloor *f = &kFloors[i];
        HeightEx_SetArea(i, f->x, f->z, f->width, f->depth, f->y * 65536, 0x800000, list);
    }
    EventWork *work = GameData_GetEventWork(GSYS_GetGameData(Field_GetGameSystem(sGym)));
    for (u8 i = 0; i < NELEMS(kLiftEnds); i++) {
        position_lift(i);
        /* The scripts test transient flags, including on Continue inside the mine. */
        if ((kMine[i].y < kLiftEnds[i]) != (sState[i] != 0)) {
            EventWork_FlagSet(work, 10 + i);
        } else {
            EventWork_FlagReset(work, 10 + i);
        }
    }
}

static void dragon_pose(u16 index, BOOL play);

static void update_gym_floor(void)
{
    VecFx32 pos;
    FieldPlayer_GetWPosition(Field_GetPlayer(sGym), &pos);
    BOOL lower = pos.y <= 4 * 65536 && pos.x >= 16 * 65536 && pos.z >= 30 * 65536;
    for (u8 i = 10; i < 16; i++) {
        FieldExpObj_SetActorHidden(sObjects, 0, i, lower);
    }
}

void unwritten_gym_init(Field *field)
{
    u16 zone = Field_GetPlayerStateZoneID(field);
    if (zone == UNWRITTEN_BW1_ZONE_STRIATON_GYM) {
        striaton_init(field);
        return;
    }
    if (zone != UNWRITTEN_BW1_ZONE_NACRENE_GYM && zone != UNWRITTEN_BW1_ZONE_CASTELIA_GYM &&
        zone != UNWRITTEN_BW1_ZONE_DRIFTVEIL_GYM && zone != UNWRITTEN_BW1_ZONE_MISTRALTON_GYM &&
        zone != UNWRITTEN_BW1_ZONE_OPELUCID_GYM) {
        return;
    }
    if (GFL_ArcSystemGetDataMax(ARCID_GIMMICK_TBL) < 96) {
        return;
    }
    sGym = field;
    sZone = zone;
    sObjects = Field_GetExpObjSystem(field);
    GameData *gd = GSYS_GetGameData(Field_GetGameSystem(field));
    GimmickState *state = GameData_GetGimmickState(gd);
    sState = GimmickState_GetUserData(state, GimmickState_GetID(state));
    switch (zone) {
    case UNWRITTEN_BW1_ZONE_NACRENE_GYM:
        load_scene(kBooks, NELEMS(kBooks), 16, 2);
        FieldExpObj_GetActorMatrixPtr(sObjects, 0, 0)->translation.x = 13 * 65536;
        *sState = *EventWork_GetWorkPtr(GameData_GetEventWork(gd), 0x408a) == 7;
        set_animation(0, 0, *sState, FALSE);
        break;
    case UNWRITTEN_BW1_ZONE_CASTELIA_GYM:
        load_scene(kHoney, NELEMS(kHoney), 18, 28);
        update_honey();
        for (u8 i = 0; i < 8; i++) {
            set_animation(i, 0, (*sState >> i) & 1, FALSE);
            set_animation(i, 1, (*sState >> i) & 1, FALSE);
        }
        break;
    case UNWRITTEN_BW1_ZONE_DRIFTVEIL_GYM:
        load_scene(kMine, NELEMS(kMine), 46, 8);
        init_mine();
        break;
    case UNWRITTEN_BW1_ZONE_MISTRALTON_GYM:
        load_scene(kCannons, NELEMS(kCannons), 54, 9);
        break;
    case UNWRITTEN_BW1_ZONE_OPELUCID_GYM:
        load_scene(kDragons, NELEMS(kDragons), 77, 19);
        for (u8 i = 0; i < 3; i++) {
            dragon_pose(i, FALSE);
        }
        FieldExpObj_GetActorMatrixPtr(sObjects, 0, 15)->translation = (VecFx32){32 << 16, 0, 32 << 16};
        FieldExpObj_SetAnim(sObjects, 0, 15, 0, TRUE);
        update_gym_floor();
        break;
    }
}

void unwritten_gym_end(Field *field)
{
    striaton_end(field);
    if (field == sGym) {
        FieldExpObj_FreeScene(sObjects, 0);
        sGym = NULL;
        sObjects = NULL;
        sState = NULL;
        sZone = 0;
    }
}

BOOL unwritten_gym_blocked(Field *field, s16 x, s16 z, u16 dir)
{
    if (field == sGym && dir == DIR_UP) {
        if (sZone == UNWRITTEN_BW1_ZONE_NACRENE_GYM && x == 12 && z == 9 && !*sState) {
            return TRUE;
        }
        if (sZone == UNWRITTEN_BW1_ZONE_CASTELIA_GYM) {
            for (u8 i = 0; i < 7; i++) {
                const GymObject *wall = &kHoney[18 + i];
                if (x >= wall->x - 1 && x <= wall->x + 1 && z == wall->z) {
                    return (*sState & kPlateMasks[i]) != kPlateMasks[i];
                }
            }
        }
    }
    return striaton_blocked(field, x, z, dir);
}

void unwritten_gym_books(BOOL reveal)
{
    if (sZone == UNWRITTEN_BW1_ZONE_NACRENE_GYM) {
        *sState = 1;
        set_animation(0, 0, !reveal, reveal);
    }
}

u16 unwritten_gym_plates(void)
{
    return sZone == UNWRITTEN_BW1_ZONE_CASTELIA_GYM ? *sState : 0;
}

void unwritten_gym_press(u16 button)
{
    if (sZone == UNWRITTEN_BW1_ZONE_CASTELIA_GYM && button < 8) {
        *sState |= 1u << button;
        set_animation(button, 0, FALSE, TRUE);
        set_animation(button, 1, FALSE, TRUE);
        update_honey();
    }
}

typedef struct {
    u16 index;
    fx32 target;
} LiftRide;

static GameEventReturnCode ride_lift(GameEvent *event, u32 *frame, void *data)
{
    LiftRide *ride = data;
    u16 index = ride->index;
    FieldPlayer *player = Field_GetPlayer(sGym);
    VecFx32 pos;
    FieldPlayer_GetWPosition(player, &pos);
    fx32 step = index == 5 ? 65536 : 16384;
    fx32 distance = ride->target - pos.y;
    if (distance > step || distance < -step) {
        pos.y += distance > 0 ? step : -step;
        FieldExpObj_GetActorMatrixPtr(sObjects, 0, index)->translation.y = pos.y;
        FieldPlayer_SetWPosition(player, &pos);
        return GAMEEVENT_CONTINUE;
    }
    if (index == 7) {
        FieldExpObj_GetActorMatrixPtr(sObjects, 0, index)->translation.y = ride->target;
    } else {
        sState[index] = !sState[index];
        position_lift(index);
    }
    pos.y = ride->target;
    FieldPlayer_SetWPosition(player, &pos);
    FieldPlayer_SyncState(player);
    return GAMEEVENT_DONE;
}

static GameEvent *move_lift(u16 index, s16 height)
{
    if (sZone != UNWRITTEN_BW1_ZONE_DRIFTVEIL_GYM) {
        return NULL;
    }
    GameEvent *event = GameEvent_Create(Field_GetGameSystem(sGym), NULL, ride_lift, sizeof(LiftRide));
    if (event) {
        LiftRide *ride = GameEvent_GetData(event);
        ride->index = index;
        ride->target = height * 65536;
    }
    return event;
}

GameEvent *unwritten_gym_lift(u16 index)
{
    if (sZone != UNWRITTEN_BW1_ZONE_DRIFTVEIL_GYM || index >= NELEMS(kLiftEnds)) {
        return NULL;
    }
    return move_lift(index, sState[index] ? kMine[index].y : kLiftEnds[index]);
}

void unwritten_gym_prepare_freight(void)
{
    if (sZone == UNWRITTEN_BW1_ZONE_DRIFTVEIL_GYM) {
        FieldPlayer *player = Field_GetPlayer(sGym);
        VecFx32 pos;
        FieldPlayer_GetWPosition(player, &pos);
        pos.y = 55 * 65536;
        FieldExpObj_GetActorMatrixPtr(sObjects, 0, 7)->translation.y = pos.y;
        FieldPlayer_SetWPosition(player, &pos);
    }
}

GameEvent *unwritten_gym_freight(BOOL leaving)
{
    return move_lift(7, leaving ? 55 : 50);
}

void unwritten_gym_jump(u16 dir)
{
    if (sZone == UNWRITTEN_BW1_ZONE_OPELUCID_GYM && (dir == DIR_LEFT || dir == DIR_RIGHT)) {
        FieldPlayer *player = Field_GetPlayer(sGym);
        FieldActor *actor = FieldPlayer_GetActor(player);
        s16 x = GetGPositionX(actor) + (dir == DIR_LEFT ? -1 : 1);
        s16 z = GetGPositionZ(actor);
        SetActorGPosition(actor, x, z == 27 ? 6 : 0, z, dir);
        FieldPlayer_SyncState(player);
        GFL_SoundSEPlay(SEQ_SE_FLD_138);
    }
}

static void dragon_pose(u16 index, BOOL play)
{
    u16 base = index * 5;
    u16 state = sState[index] & 3;
    static const u8 poses[] = {1, 0, 2, 5};
    /* Each neck has a straight, left and right pair of rail segments.
     * With both arms down the neck reaches none of the three platforms. */
    static const u8 routes[3][3][2] = {
        {{32,29},{31,73},{30,65}},
        {{10,13},{12,71},{11,70}},
        {{46,47},{49,67},{48,74}},
    };
    NoGridMapper *mapper = Field_GetNoGridMapper(sGym);
    for (u8 route = 0; route < 3; route++) {
        for (u8 j = 0; j < 2; j++) {
            FieldNoGridMapper_SetLineEnabled(mapper, routes[index][route][j], route == state);
        }
    }
    for (u16 i = 0; i < 8; i++) {
        FieldExpObj_SetAnim(sObjects, 0, base, i, FALSE);
    }
    set_animation(base, poses[state], !play, play);
    if (!play) {
        for (u8 side = 0; side < 2; side++) {
            u16 down = (state >> side) & 1;
            FieldExpObj_SetAnim(sObjects, 0, base + 1 + side, 1 - down, FALSE);
            set_animation(base + 1 + side, down, TRUE, FALSE);
            set_animation(base + 3 + side, 0, down, FALSE);
        }
    }
}

void unwritten_gym_restore_dragon(u16 index)
{
    if (sZone == UNWRITTEN_BW1_ZONE_OPELUCID_GYM && index < 3) {
        dragon_pose(index, FALSE);
    }
}

void unwritten_gym_dragon(u16 index, u16 side, BOOL head)
{
    if (sZone != UNWRITTEN_BW1_ZONE_OPELUCID_GYM || index >= 3 || side >= 2) {
        return;
    }
    if (head) {
        sState[index] ^= 1u << side;
        dragon_pose(index, TRUE);
    } else {
        u16 wing = 5 * index + 1 + side;
        u16 anim = 1 - ((sState[index] >> side) & 1);
        FieldExpObj_SetAnim(sObjects, 0, wing, 1 - anim, FALSE);
        set_animation(wing, anim, FALSE, TRUE);
        set_animation(wing + 2, 0, FALSE, TRUE);
    }
}

typedef struct {
    u8 cannon, direction, x, y, z;
} Flight;
static const Flight kFlights[] = {
    {0,DIR_UP,15,2,19}, {0,DIR_DOWN,15,0,35}, {1,DIR_RIGHT,21,2,19}, {1,DIR_LEFT,3,4,19},
    {2,DIR_LEFT,10,4,29}, {3,DIR_UP,10,4,13}, {3,DIR_RIGHT,20,4,25}, {4,DIR_RIGHT,25,4,13},
    {4,DIR_LEFT,5,4,13}, {5,DIR_DOWN,5,6,34}, {6,DIR_RIGHT,26,6,36}, {7,DIR_UP,26,6,4},
    {8,DIR_LEFT,15,10,6}, {9,DIR_DOWN,15,0,32},
};

typedef struct {
    FieldPlayer *player;
    const Flight *flight;
    struct {
        u32 count, reserved;
        float points[120][3];
    } path;
} CannonRide;

static GameEventReturnCode fly(GameEvent *event, u32 *frame, void *data)
{
    CannonRide *ride = data;
    const Flight *flight = ride->flight;
    const GymObject *c = &kCannons[flight->cannon];
    FieldActor *actor = FieldPlayer_GetActor(ride->player);
    if (*frame >= ride->path.count) {
        SetActorGPosition(actor, flight->x, flight->y, flight->z, flight->direction);
        FieldPlayer_SyncState(ride->player);
        return GAMEEVENT_DONE;
    }
    const float *point = ride->path.points[(*frame)++];
    VecFx32 pos = {c->x * 65536 + 32768 + (s32)(point[0] * 4096),
                   c->y * 65536 + (s32)(point[1] * 4096),
                   c->z * 65536 + 32768 + (s32)(point[2] * 4096)};
    SetActorWPositionValue(actor, &pos);
    return GAMEEVENT_CONTINUE;
}

static BOOL approaching(const GridPosition *pos, u16 dir, const GymObject *object, int distance)
{
    static const u16 keys[] = {PAD_KEY_UP, PAD_KEY_DOWN, PAD_KEY_LEFT, PAD_KEY_RIGHT};
    static const int dx[] = {0,0,-1,1}, dz[] = {-1,1,0,0};
    return dir < DIR_COUNT && (GCTX_HIDGetHeldKeys() & keys[dir]) &&
           pos->x + dx[dir] * distance == object->x && pos->z + dz[dir] * distance == object->z;
}

static void launch(GameSystem *gsys, FieldPlayer *player, GridPosition *pos, u16 dir)
{
    for (u16 i = 0; i < NELEMS(kFlights); i++) {
        const Flight *flight = &kFlights[i];
        if (dir != flight->direction || !approaching(pos, dir, &kCannons[flight->cannon], 2)) {
            continue;
        }
        u32 size = GFL_ArcSystemGetDataLength(ARCID_GIMMICK_TBL, 63 + i);
        if (size < 8 || size > sizeof(((CannonRide *)0)->path)) {
            return;
        }
        GameEvent *event = GameEvent_Create(gsys, NULL, fly, sizeof(CannonRide));
        if (event) {
            CannonRide *ride = GameEvent_GetData(event);
            ride->player = player;
            ride->flight = flight;
            GFL_ArcSystemRead(&ride->path, ARCID_GIMMICK_TBL, 63 + i);
            ride->path.count = (size - 8) / sizeof(ride->path.points[0]);
            GFL_SoundSEPlay(SEQ_SE_FLD_134);
            GSYS_SetNowEvent(gsys, event);
        }
        return;
    }
}

static bool ensure_item(BagSave *bag, u16 item)
{
    return BagSave_GetExistingItemCount(bag, item) != 0u || BagSave_AddItem(bag, item, 1u, HEAPID_USER);
}

void unwritten_bw1_gyms_tick(Field *field)
{
    if (field == NULL) {
        return;
    }
    /* Pump queued trilogy in-world announcements across both BW1 and BW2/Johto eras. */
    extern GameSystem *GSYS_GetActive(void);
    GameSystem *gsys = GSYS_GetActive();
    GameData *gd = (gsys != NULL) ? GSYS_GetGameData(gsys) : NULL;

    if (gd && UNWRITTEN_IS_SINNOH_ZONE(Field_GetPlayerStateZoneID(field))) {
        unwritten_mud_tick(field);
        // Saves made in the retired tunnels still have a surface spawn in these four works.
        u16 *origin = EventWork_GetWorkPtr(GameData_GetEventWork(gd), UNWRITTEN_SINNOH_SURFACE_WORK);
        if (Field_GetPlayerStateZoneID(field) == UNWRITTEN_SINNOH_UNDERGROUND) {
            if (!GSYS_CheckNowEvent(gsys) && Field_GetMessageBGSystem(field)) {
                u16 zone = UNWRITTEN_SINNOH_ZONE_BASE + 411;
                VecFx32 dst = { FIELD_GRID_TO_FX32(112), 16 * FX32_ONE, FIELD_GRID_TO_FX32(880) };
                if (UNWRITTEN_IS_SINNOH_ZONE(origin[0]) && origin[1] < 960 && origin[2] < 960 &&
                    GetZoneMatrixId(origin[0]) == GetZoneMatrixId(zone)) {
                    zone = origin[0];
                    dst.x = FIELD_GRID_TO_FX32(origin[1]);
                    dst.z = FIELD_GRID_TO_FX32(origin[2]);
                    dst.y = (s16)origin[3] * FX32_ONE;
                }
                GameEvent *warp = EventMapChangeWarp_CreateGrid(gsys, field, zone, &dst, DIR_DOWN, FALSE);
                if (warp) GSYS_SetNowEvent(gsys, warp);
            }
            return;
        }
        if (!(origin[1] & 0x8000u)) {
            BagSave *bag = GameData_GetBag(gd);
            if (bag && (!BagSave_GetExistingItemCount(bag, ITEM_EXPLORER_KIT) ||
                        BagSave_SubItem(bag, ITEM_EXPLORER_KIT, 1, HEAPID_USER))) {
                origin[1] = 0xffff;
                origin[3] = 0; /* Quick Tram starts at the southern platform */
                origin[2] = 0; /* clear the former Z coordinate before tracking carryover rewards */
            }
        }
    }
    unwritten_ui_events_tick(field);
    unwritten_campaign_check_final_save(gsys, gd);
    unwritten_fracture_check_return1_warp(gsys, gd);
    if (!unwritten_is_bw1_era()) {
        if (gd && unwritten_save_take_reunion()) {
            (void)unwritten_campaign_deposit_legacy_box_to_pc(gd, GameData_GetBoxSaveAccessor(gd));
        }
        return;
    }
    u16 zoneId = Field_GetPlayerStateZoneID(field);
    /* Act I DexNav: Juniper hands it over on Route 1 right after her catching demo. */
    if (zoneId == UNWRITTEN_BW1_ZONE_ROUTE_1 && gd != NULL && GSYS_CheckNowEvent(gsys) == FALSE) {
        u16 *demo = EventWork_GetWorkPtr(GameData_GetEventWork(gd), UNWRITTEN_BW1_WORK_ROUTE_1_DEMO);
        BagSave *bag = GameData_GetBag(gd);
        if (demo != NULL && *demo >= 2u && bag != NULL && BagSave_GetExistingItemCount(bag, UNWRITTEN_ITEM_DEXNAV) == 0u &&
            BagSave_AddItem(bag, UNWRITTEN_ITEM_DEXNAV, 1u, HEAPID_USER)) {
            unwritten_ui_queue_announcement(
                SEQ_ME_KEYITEM,
                "Professor Juniper gave you\nthe DexNav!",
                "Use it from the Bag to find\nPokemon hiding nearby.");
            unwritten_ui_events_tick(field);
        }
    }
    /* Fixed Point 3: BW1 Ancient Key Stone discovery at Desert Resort / Relic Castle (after Badge 3 Burgh). */
    if ((zoneId == UNWRITTEN_BW1_ZONE_DESERT_RESORT_EXT ||
         zoneId == UNWRITTEN_BW1_ZONE_DESERT_RESORT_IN ||
         zoneId == UNWRITTEN_BW1_ZONE_RELIC_CASTLE_1F) &&
        unwritten_bw1_badge_count() >= 3u &&
        !unwritten_save_is_bw1_mega_ring_claimed()) {
        BagSave *bag = (gd != NULL) ? GameData_GetBag(gd) : NULL;
        if (bag != NULL && GSYS_CheckNowEvent(gsys) == FALSE &&
            ensure_item(bag, UNWRITTEN_ITEM_KEY_STONE) && ensure_item(bag, UNWRITTEN_ITEM_BEEDRILLITE)) {
            unwritten_save_record_bw1_mega_stone(UNWRITTEN_ITEM_BEEDRILLITE);
            unwritten_save_mark_bw1_mega_ring_claimed();
            unwritten_ui_queue_announcement(
                SEQ_ME_KEYITEM,
                "An ancient Key Stone resonates\nfrom beneath the desert sands!",
                "You obtained the Key Stone and\nBeedrillite! Mega Evolution awaits!");
            unwritten_ui_events_tick(field);
        }
    }

    /* Act I Liberty Pass discovery at Castelia Liberty Pier (zone 1316) / Castelia City (after Badge 3 Burgh). */
    if ((zoneId == UNWRITTEN_BW1_ZONE_CASTELIA_PIER || zoneId == UNWRITTEN_BW1_ZONE_CASTELIA_CITY) &&
        unwritten_bw1_badge_count() >= 3u &&
        !unwritten_save_is_bw1_liberty_pass_claimed()) {
        BagSave *bag = (gd != NULL) ? GameData_GetBag(gd) : NULL;
        if (bag != NULL && GSYS_CheckNowEvent(gsys) == FALSE && ensure_item(bag, UNWRITTEN_ITEM_LIBERTY_PASS)) {
            unwritten_save_mark_bw1_liberty_pass_claimed();
            unwritten_ui_queue_announcement(
                SEQ_ME_KEYITEM,
                "You received the Liberty Pass!\nA ferry awaits at Liberty Pier.",
                "Sail to Liberty Garden to meet\nVictini during Act I!");
            unwritten_ui_events_tick(field);
        }
    }

    /* Check A-button interaction on the Act I spread legendary static shrines. */
    unwritten_bw1_statics_tick(field);

    if (field == sGym && sZone == UNWRITTEN_BW1_ZONE_OPELUCID_GYM) {
        update_gym_floor();
    }
    if (field == sStriatonField || field == sGym) {
        FieldExpObj_StepAllAnimations(Field_GetExpObjSystem(field));
    }
    if (field != sGym || GSYS_CheckNowEvent(gsys) ||
        (sZone != UNWRITTEN_BW1_ZONE_NACRENE_GYM && sZone != UNWRITTEN_BW1_ZONE_CASTELIA_GYM &&
         sZone != UNWRITTEN_BW1_ZONE_MISTRALTON_GYM)) {
        return;
    }
    FieldPlayer *player = Field_GetPlayer(field);
    if (player == NULL || FieldPlayer_CheckMoveBusy(player)) {
        return;
    }
    FieldActor *actor = FieldPlayer_GetActor(player);
    if (actor == NULL) {
        return;
    }
    GridPosition pos;
    FieldActor_GetGPosition(actor, &pos);
    u16 dir = GetActorFaceDirection(actor);
    switch (zoneId) {
    case UNWRITTEN_BW1_ZONE_NACRENE_GYM:
        if (*sState && pos.x == 12 && pos.z == 11 && dir == DIR_UP && (GCTX_HIDGetHeldKeys() & PAD_KEY_UP)) {
            VecFx32 dst = {(5 << 16) + 0x8000, 0, (17 << 16) + 0x8000};
            GameEvent *warp = EventMapChangeWarp_CreateGrid(gsys, field, UNWRITTEN_BW1_ZONE_NACRENE_B1F, &dst, DIR_UP, FALSE);
            if (warp) GSYS_SetNowEvent(gsys, warp);
        }
        break;
    case UNWRITTEN_BW1_ZONE_CASTELIA_GYM:
        for (u8 i = 0; i < 7; i++) {
            const GymObject *wall = &kHoney[18 + i];
            if ((dir == DIR_UP || dir == DIR_DOWN) && approaching(&pos, dir, wall, 1) &&
                (dir == DIR_DOWN || (*sState & kPlateMasks[i]) == kPlateMasks[i])) {
                GFL_SoundSEPlay(SEQ_SE_FLD_134);
                SetActorGPosition(actor, wall->x, 0, wall->z + (dir == DIR_UP ? -2 : 2), dir);
                FieldPlayer_SyncState(player);
                break;
            }
        }
        break;
    case UNWRITTEN_BW1_ZONE_MISTRALTON_GYM:
        launch(gsys, player, &pos, dir);
        break;
    default:
        break;
    }
}
