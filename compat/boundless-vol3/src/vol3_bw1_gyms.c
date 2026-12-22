#include "vol3_bw1_gyms.h"
#include "vol3_bw1_offsets.h"
#include "vol3_bw1_statics.h"
#include "vol3_campaign.h"
#include "vol3_save_timeskip.h"
#include "vol3_ui_events.h"

#include "constants/arc.h"
#include "constants/directions.h"
#include "constants/sound.h"
#include "field/actor/actor.h"
#include "field/event/event_map_change.h"
#include "field/map/map.h"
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

#define VOL3_BW1_ZONE_STRIATON_GYM       (VOL3_BW1_ZONE_BASE + 7u)   /* 1287 */
#define VOL3_BW1_ZONE_ROUTE_1            (VOL3_BW1_ZONE_BASE + VOL3_BW1_RAW_ROUTE_1)
#define VOL3_BW1_WORK_ROUTE_1_DEMO       0x407Cu /* Route 1 script 634: 2 once Juniper's catching demo ends */
#define VOL3_BW1_ZONE_NACRENE_GYM        (VOL3_BW1_ZONE_BASE + 18u)  /* 1298 */
#define VOL3_BW1_ZONE_NACRENE_B1F        (VOL3_BW1_ZONE_BASE + 19u)  /* 1299 */
#define VOL3_BW1_ZONE_CASTELIA_GYM       (VOL3_BW1_ZONE_BASE + 29u)  /* 1309 */
#define VOL3_BW1_ZONE_CASTELIA_CITY      (VOL3_BW1_ZONE_BASE + 31u)  /* 1311 */
#define VOL3_BW1_ZONE_CASTELIA_PIER      (VOL3_BW1_ZONE_BASE + 36u)  /* 1316 (Liberty Pier) */
#define VOL3_BW1_ZONE_DRIFTVEIL_GYM      (VOL3_BW1_ZONE_BASE + 97u)  /* 1377 */
#define VOL3_BW1_ZONE_MISTRALTON_GYM     (VOL3_BW1_ZONE_BASE + 108u) /* 1388 */
#define VOL3_BW1_ZONE_OPELUCID_GYM       (VOL3_BW1_ZONE_BASE + 121u) /* 1401 */
#define VOL3_BW1_ZONE_DESERT_RESORT_EXT  (VOL3_BW1_ZONE_BASE + 157u) /* 1437 */
#define VOL3_BW1_ZONE_DESERT_RESORT_IN   (VOL3_BW1_ZONE_BASE + 158u) /* 1438 */
#define VOL3_BW1_ZONE_RELIC_CASTLE_1F    (VOL3_BW1_ZONE_BASE + 160u) /* 1440 */

#define VOL3_ITEM_DEXNAV                 431u
#define VOL3_ITEM_LIBERTY_PASS           574u
#define VOL3_ITEM_SCOLIPITE              698u
#define VOL3_ITEM_KEY_STONE              1001u

#define VOL3_PAD_ANY_Y                   (-32768)

typedef struct {
    s16 srcX;
    s16 srcY; /* VOL3_PAD_ANY_Y = wildcard; otherwise matches |pos->y - srcY| <= 4 */
    s16 srcZ;
    s16 dstX;
    s16 dstY;
    s16 dstZ;
    u16 dstDir;
    u16 sfx;
} Vol3GymPad;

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

void vol3_striaton_init(Field *field)
{
    if (Field_GetPlayerStateZoneID(field) != VOL3_BW1_ZONE_STRIATON_GYM ||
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
    vol3_striaton_restore(progress < NELEMS(masks) ? masks[progress] : 0);
}

void vol3_striaton_end(Field *field)
{
    if (field == sStriatonField) {
        FieldExpObj_FreeScene(Field_GetExpObjSystem(field), 0);
        sStriatonField = NULL;
    }
}

BOOL vol3_striaton_blocked(Field *field, s16 x, s16 z, u16 dir)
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

void vol3_striaton_restore(u16 mask)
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

void vol3_striaton_open(u16 row)
{
    if (sStriatonField && row < 3) {
        FieldExpObjSystem *objects = Field_GetExpObjSystem(sStriatonField);
        sOpenCurtains |= 1u << row;
        FieldExpObjAnim_SetPaused(FieldExpObj_GetAnimInfo(objects, 0, 9 + row, 0), FALSE);
    }
}

void vol3_striaton_switch(u16 button, BOOL pressed)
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

/*
 * BW1 Castelia Gym (zone 1309): All 7 honey walls (z=33, 29, 25, 21, 17)
 * bidirectional push-through leading straight to Burgh at (32, 4, y=4) and exit (31, 48).
 * ROM-verified: (32, 14) sits at y=0 (stairs rise to Burgh's y=4 dais).
 */
static const Vol3GymPad kCasteliaPads[] = {
    /* Honey wall 0: (32, 33) */
    { 32, VOL3_PAD_ANY_Y, 34, 32, 0, 31, DIR_UP,   SEQ_SE_FLD_134 },
    { 31, VOL3_PAD_ANY_Y, 34, 32, 0, 31, DIR_UP,   SEQ_SE_FLD_134 },
    { 32, VOL3_PAD_ANY_Y, 32, 32, 0, 35, DIR_DOWN, SEQ_SE_FLD_134 },
    /* Honey walls 1 & 2: (26, 29) & (38, 29) */
    { 26, VOL3_PAD_ANY_Y, 30, 26, 0, 27, DIR_UP,   SEQ_SE_FLD_134 },
    { 26, VOL3_PAD_ANY_Y, 28, 26, 0, 31, DIR_DOWN, SEQ_SE_FLD_134 },
    { 38, VOL3_PAD_ANY_Y, 30, 38, 0, 27, DIR_UP,   SEQ_SE_FLD_134 },
    { 38, VOL3_PAD_ANY_Y, 28, 38, 0, 31, DIR_DOWN, SEQ_SE_FLD_134 },
    /* Honey wall 3: (20, 25) */
    { 20, VOL3_PAD_ANY_Y, 26, 20, 0, 23, DIR_UP,   SEQ_SE_FLD_134 },
    { 20, VOL3_PAD_ANY_Y, 24, 20, 0, 27, DIR_DOWN, SEQ_SE_FLD_134 },
    /* Honey walls 4 & 5: (26, 21) & (38, 21) */
    { 26, VOL3_PAD_ANY_Y, 22, 26, 0, 19, DIR_UP,   SEQ_SE_FLD_134 },
    { 26, VOL3_PAD_ANY_Y, 20, 26, 0, 23, DIR_DOWN, SEQ_SE_FLD_134 },
    { 38, VOL3_PAD_ANY_Y, 22, 38, 0, 19, DIR_UP,   SEQ_SE_FLD_134 },
    { 38, VOL3_PAD_ANY_Y, 20, 38, 0, 23, DIR_DOWN, SEQ_SE_FLD_134 },
    /* Honey wall 6: (32, 17) -> Burgh's gallery (y=0 floor leading up stairs) */
    { 32, VOL3_PAD_ANY_Y, 18, 32, 0, 14, DIR_UP,   SEQ_SE_FLD_134 },
    { 31, VOL3_PAD_ANY_Y, 18, 32, 0, 14, DIR_UP,   SEQ_SE_FLD_134 },
    { 32, VOL3_PAD_ANY_Y, 16, 32, 0, 19, DIR_DOWN, SEQ_SE_FLD_134 },
};

/*
 * BW1 Driftveil Gym (zone 1377): Multi-tier mine-shaft elevators keyed by exact srcY tier
 * Top Entrance (y=50) -> Mid Tier (y=40) -> Lower Tier (y=30) -> Clay's Chamber (15, 12, y=1)
 * + return elevators back to Top Entrance (15, 25, y=50).
 */
static const Vol3GymPad kDriftveilPads[] = {
    /* Top (y=50) -> Mid (y=40) */
    { 13, 50, 24, 12, 40, 23, DIR_UP,   SEQ_SE_FLD_138 },
    { 17, 50, 24, 18, 40, 21, DIR_UP,   SEQ_SE_FLD_138 },
    { 22, 50, 24, 22, 40, 21, DIR_UP,   SEQ_SE_FLD_138 },
    { 14, 50, 20, 12, 40, 23, DIR_DOWN, SEQ_SE_FLD_138 },
    { 16, 50, 20, 18, 40, 21, DIR_DOWN, SEQ_SE_FLD_138 },
    /* Mid (y=40) -> Lower (y=30) */
    {  8, 40, 24,  8, 30, 21, DIR_UP,   SEQ_SE_FLD_138 },
    { 12, 40, 24, 12, 30, 21, DIR_UP,   SEQ_SE_FLD_138 },
    { 18, 40, 20, 17, 30, 23, DIR_DOWN, SEQ_SE_FLD_138 },
    { 22, 40, 20, 17, 30, 23, DIR_DOWN, SEQ_SE_FLD_138 },
    /* Lower (y=30) -> Clay's Chamber (y=1) */
    {  8, 30, 20, 15,  1, 12, DIR_UP,   SEQ_SE_FLD_138 },
    { 12, 30, 20, 15,  1, 12, DIR_UP,   SEQ_SE_FLD_138 },
    { 13, 30, 24, 15,  1, 12, DIR_UP,   SEQ_SE_FLD_138 },
    /* Clay's Chamber (y=1) -> Return to Top Entrance (15, 25, y=50) */
    { 15,  1, 14, 15, 50, 25, DIR_DOWN, SEQ_SE_FLD_138 },
    { 14,  1, 14, 15, 50, 25, DIR_DOWN, SEQ_SE_FLD_138 },
    { 16,  1, 14, 15, 50, 25, DIR_DOWN, SEQ_SE_FLD_138 },
};

/*
 * BW1 Mistralton Gym (zone 1388): cannon launch pad chain with exact ROM platform heights
 * Entrance (15,40,y=0) -> West Platform (y=4) -> Center/East (y=0/y=4) -> Skyla (15,9,y=10) + return cannons.
 */
static const Vol3GymPad kMistraltonPads[] = {
    { 15, VOL3_PAD_ANY_Y, 30,  7,  4, 29, DIR_LEFT,  SEQ_SE_FLD_134 },
    { 14, VOL3_PAD_ANY_Y, 30,  7,  4, 29, DIR_LEFT,  SEQ_SE_FLD_134 },
    { 16, VOL3_PAD_ANY_Y, 30,  7,  4, 29, DIR_LEFT,  SEQ_SE_FLD_134 },
    { 11, VOL3_PAD_ANY_Y, 29, 15,  0, 25, DIR_RIGHT, SEQ_SE_FLD_134 },
    { 24, VOL3_PAD_ANY_Y, 17, 24,  4, 15, DIR_UP,    SEQ_SE_FLD_134 },
    { 25, VOL3_PAD_ANY_Y, 17, 24,  4, 15, DIR_UP,    SEQ_SE_FLD_134 },
    { 17, VOL3_PAD_ANY_Y, 11, 15, 10,  9, DIR_UP,    SEQ_SE_FLD_134 },
    { 17, VOL3_PAD_ANY_Y, 12, 15, 10,  9, DIR_UP,    SEQ_SE_FLD_134 },
    { 11, VOL3_PAD_ANY_Y,  9, 15,  0, 36, DIR_DOWN,  SEQ_SE_FLD_134 },
    { 19, VOL3_PAD_ANY_Y,  9, 15,  0, 36, DIR_DOWN,  SEQ_SE_FLD_134 },
    {  2, VOL3_PAD_ANY_Y, 24, 15,  0, 36, DIR_DOWN,  SEQ_SE_FLD_134 },
    { 28, VOL3_PAD_ANY_Y, 31, 15,  0, 36, DIR_DOWN,  SEQ_SE_FLD_134 },
    { 28, VOL3_PAD_ANY_Y, 15, 15,  0, 36, DIR_DOWN,  SEQ_SE_FLD_134 },
};

/*
 * BW1 Opelucid Gym (zone 1401): twin-dragon bridge traversal with exact ROM platform heights
 * Entrance (27,50,y=0) -> Lower Spine (y=6) -> West/East Wings (y=1) -> Drayden Dais (27,5,y=12) + returns.
 */
static const Vol3GymPad kOpelucidPads[] = {
    { 27, VOL3_PAD_ANY_Y, 38, 27,  6, 34, DIR_UP,    SEQ_SE_FLD_138 },
    { 26, VOL3_PAD_ANY_Y, 38, 27,  6, 34, DIR_UP,    SEQ_SE_FLD_138 },
    { 28, VOL3_PAD_ANY_Y, 38, 27,  6, 34, DIR_UP,    SEQ_SE_FLD_138 },
    { 15, VOL3_PAD_ANY_Y, 34,  6,  1, 29, DIR_LEFT,  SEQ_SE_FLD_138 },
    { 15, VOL3_PAD_ANY_Y, 33,  6,  1, 29, DIR_LEFT,  SEQ_SE_FLD_138 },
    { 11, VOL3_PAD_ANY_Y, 29, 15,  6, 29, DIR_RIGHT, SEQ_SE_FLD_138 },
    { 30, VOL3_PAD_ANY_Y, 34, 48,  1, 29, DIR_RIGHT, SEQ_SE_FLD_138 },
    { 44, VOL3_PAD_ANY_Y, 22, 36,  1, 22, DIR_LEFT,  SEQ_SE_FLD_138 },
    { 30, VOL3_PAD_ANY_Y, 22, 24,  0, 22, DIR_LEFT,  SEQ_SE_FLD_138 },
    { 24, VOL3_PAD_ANY_Y, 22, 27, 12,  5, DIR_UP,    SEQ_SE_FLD_138 },
    { 27,             12,  6, 27,  0, 45, DIR_DOWN,  SEQ_SE_FLD_138 },
    {  0, VOL3_PAD_ANY_Y, 40, 27,  0, 45, DIR_DOWN,  SEQ_SE_FLD_138 },
    { 30, VOL3_PAD_ANY_Y, 35, 27,  0, 45, DIR_DOWN,  SEQ_SE_FLD_138 },
    { 50, VOL3_PAD_ANY_Y, 29, 27,  0, 45, DIR_DOWN,  SEQ_SE_FLD_138 },
    { 13, VOL3_PAD_ANY_Y, 29, 27,  0, 45, DIR_DOWN,  SEQ_SE_FLD_138 },
};

static u16 sLastZoneId = 0u;
static s16 sLastX = -1;
static s16 sLastZ = -1;
static u8  sPadCooldown = 0u;

static void check_pad_table(FieldPlayer *player, FieldActor *actor, const GridPosition *pos,
                            const Vol3GymPad *pads, u32 count)
{
    for (u32 i = 0u; i < count; i++) {
        if (pos->x != pads[i].srcX || pos->z != pads[i].srcZ) {
            continue;
        }
        if (pads[i].srcY != VOL3_PAD_ANY_Y) {
            s32 dy = (s32)pos->y - (s32)pads[i].srcY;
            if (dy < -4 || dy > 4) {
                continue;
            }
        }
        GFL_SoundSEPlay(pads[i].sfx);
        SetActorGPosition(actor, pads[i].dstX, pads[i].dstY, pads[i].dstZ, pads[i].dstDir);
        FieldPlayer_SyncState(player);
        sLastX = pads[i].dstX;
        sLastZ = pads[i].dstZ;
        sPadCooldown = 20u;
        return;
    }
}

static bool ensure_item(BagSave *bag, u16 item)
{
    return BagSave_GetExistingItemCount(bag, item) != 0u || BagSave_AddItem(bag, item, 1u, HEAPID_USER);
}

void vol3_bw1_gyms_tick(Field *field)
{
    if (field == NULL) {
        return;
    }
    /* Pump queued trilogy in-world announcements across both BW1 and BW2/Johto eras. */
    extern GameSystem *GSYS_GetActive(void);
    GameSystem *gsys = GSYS_GetActive();
    GameData *gd = (gsys != NULL) ? GSYS_GetGameData(gsys) : NULL;

    vol3_ui_events_tick(field);
    vol3_campaign_check_final_save(gsys, gd);
    if (!vol3_is_bw1_era()) {
        if (gd && vol3_save_take_reunion()) {
            (void)vol3_campaign_deposit_legacy_box_to_pc(gd, GameData_GetBoxSaveAccessor(gd));
        }
        return;
    }
    u16 zoneId = Field_GetPlayerStateZoneID(field);
    /* Act I DexNav: Juniper hands it over on Route 1 right after her catching demo. */
    if (zoneId == VOL3_BW1_ZONE_ROUTE_1 && gd != NULL && GSYS_CheckNowEvent(gsys) == FALSE) {
        u16 *demo = EventWork_GetWorkPtr(GameData_GetEventWork(gd), VOL3_BW1_WORK_ROUTE_1_DEMO);
        BagSave *bag = GameData_GetBag(gd);
        if (demo != NULL && *demo >= 2u && bag != NULL && BagSave_GetExistingItemCount(bag, VOL3_ITEM_DEXNAV) == 0u &&
            BagSave_AddItem(bag, VOL3_ITEM_DEXNAV, 1u, HEAPID_USER)) {
            vol3_ui_queue_announcement(
                SEQ_ME_KEYITEM,
                "Professor Juniper gave you\nthe DexNav!",
                "Use it from the Bag to find\nPokemon hiding nearby.");
            vol3_ui_events_tick(field);
        }
    }
    /* Fixed Point 3: BW1 Ancient Key Stone discovery at Desert Resort / Relic Castle (after Badge 3 Burgh). */
    if ((zoneId == VOL3_BW1_ZONE_DESERT_RESORT_EXT ||
         zoneId == VOL3_BW1_ZONE_DESERT_RESORT_IN ||
         zoneId == VOL3_BW1_ZONE_RELIC_CASTLE_1F) &&
        vol3_bw1_badge_count() >= 3u &&
        !vol3_save_is_bw1_mega_ring_claimed()) {
        BagSave *bag = (gd != NULL) ? GameData_GetBag(gd) : NULL;
        if (bag != NULL && GSYS_CheckNowEvent(gsys) == FALSE &&
            ensure_item(bag, VOL3_ITEM_KEY_STONE) && ensure_item(bag, VOL3_ITEM_SCOLIPITE)) {
            vol3_save_record_bw1_mega_stone(VOL3_ITEM_SCOLIPITE);
            vol3_save_mark_bw1_mega_ring_claimed();
            vol3_ui_queue_announcement(
                SEQ_ME_KEYITEM,
                "An ancient Key Stone resonates\nfrom beneath the desert sands!",
                "You obtained the Key Stone and\nScolipite! Mega Evolution awaits!");
            vol3_ui_events_tick(field);
        }
    }

    /* Act I Liberty Pass discovery at Castelia Liberty Pier (zone 1316) / Castelia City (after Badge 3 Burgh). */
    if ((zoneId == VOL3_BW1_ZONE_CASTELIA_PIER || zoneId == VOL3_BW1_ZONE_CASTELIA_CITY) &&
        vol3_bw1_badge_count() >= 3u &&
        !vol3_save_is_bw1_liberty_pass_claimed()) {
        BagSave *bag = (gd != NULL) ? GameData_GetBag(gd) : NULL;
        if (bag != NULL && GSYS_CheckNowEvent(gsys) == FALSE && ensure_item(bag, VOL3_ITEM_LIBERTY_PASS)) {
            vol3_save_mark_bw1_liberty_pass_claimed();
            vol3_ui_queue_announcement(
                SEQ_ME_KEYITEM,
                "You received the Liberty Pass!\nA ferry awaits at Liberty Pier.",
                "Sail to Liberty Garden to meet\nVictini during Act I!");
            vol3_ui_events_tick(field);
        }
    }

    /* Check A-button interaction on the Act I spread legendary static shrines. */
    vol3_bw1_statics_tick(field);

    if (field == sStriatonField) {
        FieldExpObj_StepAllAnimations(Field_GetExpObjSystem(field));
    }
    if (zoneId != VOL3_BW1_ZONE_NACRENE_GYM &&
        zoneId != VOL3_BW1_ZONE_CASTELIA_GYM &&
        zoneId != VOL3_BW1_ZONE_DRIFTVEIL_GYM &&
        zoneId != VOL3_BW1_ZONE_MISTRALTON_GYM &&
        zoneId != VOL3_BW1_ZONE_OPELUCID_GYM) {
        sLastZoneId = zoneId;
        sLastX = -1;
        sLastZ = -1;
        sPadCooldown = 0u;
        return;
    }
    if (sLastZoneId != zoneId) {
        sLastZoneId = zoneId;
        sLastX = -1;
        sLastZ = -1;
        sPadCooldown = 15u;
    }
    if (sPadCooldown > 0u) {
        sPadCooldown--;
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
    if (pos.x == sLastX && pos.z == sLastZ) {
        return;
    }
    sLastX = pos.x;
    sLastZ = pos.z;

    switch (zoneId) {
    case VOL3_BW1_ZONE_NACRENE_GYM:
        /* Secret bookshelf passage at (11..12, 11) genuinely warps into Lenora's Basement (zone 1299, x=5, z=17). */
        if ((pos.x == 11 || pos.x == 12) && pos.z == 11 &&
            gsys != NULL && GSYS_CheckNowEvent(gsys) == FALSE) {
            VecFx32 dstPos;
            dstPos.x = (5 << 16) + 0x8000;
            dstPos.y = 0;
            dstPos.z = (17 << 16) + 0x8000;
            GFL_SoundSEPlay(SEQ_SE_FLD_138);
            GameEvent *warp = EventMapChangeWarp_CreateGrid(
                gsys, field, VOL3_BW1_ZONE_NACRENE_B1F, &dstPos, DIR_UP, FALSE);
            if (warp != NULL) {
                GSYS_SetNowEvent(gsys, warp);
                sPadCooldown = 30u;
            }
        }
        break;
    case VOL3_BW1_ZONE_CASTELIA_GYM:
        check_pad_table(player, actor, &pos, kCasteliaPads, (u32)(sizeof(kCasteliaPads) / sizeof(kCasteliaPads[0])));
        break;
    case VOL3_BW1_ZONE_DRIFTVEIL_GYM:
        check_pad_table(player, actor, &pos, kDriftveilPads, (u32)(sizeof(kDriftveilPads) / sizeof(kDriftveilPads[0])));
        break;
    case VOL3_BW1_ZONE_MISTRALTON_GYM:
        check_pad_table(player, actor, &pos, kMistraltonPads, (u32)(sizeof(kMistraltonPads) / sizeof(kMistraltonPads[0])));
        break;
    case VOL3_BW1_ZONE_OPELUCID_GYM:
        check_pad_table(player, actor, &pos, kOpelucidPads, (u32)(sizeof(kOpelucidPads) / sizeof(kOpelucidPads[0])));
        break;
    default:
        break;
    }
}
