#include "bb2_ow_encounters.h"
#include "bb2_battle.h"
#include "bb2_collection.h"
#include "bb2_compat.h"
#include "bb2_follower.h"
#include "ow_temperament.h"
#include "ow_interact.h"
#include "bb2_overworld.h"

#include "constants/directions.h"
#include "constants/pokemon.h"
#include "field/actor/actor.h"
#include "field/actor/actor_action_command.h"
#include "field/actor/actor_internal.h"
#include "field/encounter/encounter.h"
#include "field/encounter/encounter_event_wild_battle.h"
#include "field/encounter/encounter_pokemon_set.h"
#include "field/event/event_battle.h"
#include "field/event/event_data.h"
#include "field/map/map.h"
#include "field/map/map_attribute.h"
#include "field/player/player.h"
#include "field/weather/weather_light.h"
#include "gfl/gfl_gf_standard.h"
#include "gfl/heap/heap.h"
#include "gfl/input/input_key.h"
#include "nitro/mi.h"
#include "pml/pml_pokemon_party.h"
#include "pml/pml_pokemon_personal.h"
#include "system/battle/battle_setup.h"
#include "system/game/game_data.h"
#include "system/game/game_field_event.h"
#include "system/game/game_system.h"
#include "system/save_data/save_data_encounter.h"
#include "system/save_data/save_data_save_control.h"

#include <string.h>
#ifdef __3DS__
#include <nitro_port_otel.h>
extern uint16_t LiveSyncExt_NormalizeSpecies(uint16_t species);
extern u64 svcGetSystemTick(void);
/* 1 DS field tick = 2 V-blanks = 2 * 560,190 DS cycles; 3DS ARM11 tick runs at 8x DS clock. */
#define OW_ARM11_TICKS_PER_FIELD_TICK  8963040ull
#endif

#define BB2_OW_ENC_MAX_SLOTS         12u
#define BB2_OW_ENC_UID_BASE          0xFFE0u
#define BB2_OW_ENC_OBJCODE_MASK      0xF000u
#define BB2_OW_ENC_OBJCODE_PREFIX    0xE000u
#define BB2_OW_ENC_MAX_SPRITE_IDX    0x05B0u
#define BB2_OW_ENC_RESOURCE_BASE     0x03CFu
#define BB2_OW_ENC_RESOURCE_LIMIT    0x0F31u
#define BB2_OW_ENC_TEMPLATE_NORMAL   0x200Bu
#define BB2_OW_ENC_TEMPLATE_LARGE    0x200Cu
#define BB2_OW_ENC_FLAG_LONG_LIFE    0x8000u
#define BB2_OW_ENC_ALLOWED_FLAGS     (BATTLE_SETUP_FLAG_MET_AMANITA | BATTLE_SETUP_FLAG_DARK_GRASS | BATTLE_SETUP_FLAG_BOXES_FULL)

typedef struct {
    FieldActor *actor;
    fx32 worldY;
    s16 gridX;
    s16 gridY;
    s16 gridZ;
    u16 objCode;
    u16 species;
    u16 form;
    u16 level;
    u16 encType;
    u32 battleFlags;
    PartyPkm pkm;
} OwEncSlot;

typedef struct {
    u32 expireTick;
    u32 nextMoveTick;
    s16 anchorX;
    s16 anchorZ;
    s16 targetX;
    s16 targetZ;
    u8 facingDir;
    u8 isMoving;
    u8 aggroState;
    u8 aggroWait;
    u8 baseSpe;
    OwPursuit pursuit;
    OwCombatant self; /* sized up once per spawn */
} OwEncSlotMotion;

typedef struct {
    FieldG3DMapper *g3dMapper;
    EncounterSystem *encSys;
    FieldActor *playerActor;
    MapMatrix *mapMatrix;
    EventData *eventData;
} OwEncMapCtx;

static struct {
    Field *field;
    GameSystem *gsys;
    u32 zoneId;
    u32 pendingBattleSlotOneBased;
    u16 activeCount;
    u16 lastTargetCap;
    u16 lastValidTileCount;
    u16 respawnCount;
    OwEncSlot slots[BB2_OW_ENC_MAX_SLOTS];
} sOwState;

static struct {
    u32 tick;
    u32 realTick;
    u32 pauseUntilTick;
    u32 reactPauseUntil;
    u32 pounceAfter;
    u64 lastSysTick;
    u64 realFrac;
    u8 realClockInit;
    u8 aBuf;
    u8 holdSlot;
    u8 runTimer;
    OwEncSlotMotion motion[BB2_OW_ENC_MAX_SLOTS];
} sOwWander;

static struct {
    u32 nextAmbientSpawnTick;
    u32 ambientSpawnCount;
} sOwAmbient;

static struct {
    Field *lastField;
    OwEncSlot *lastSlot;
    FieldActor *lastActor;
    u16 randomHookCount;
    u16 owBattleCount;
    u32 lastStatus;
    u32 inVanillaEncCheck;
} sOwRt;

static const s8 sRing8Offsets[8][2] = {
    {  0, -1 },
    {  1, -1 },
    {  1,  0 },
    {  1,  1 },
    {  0,  1 },
    { -1,  1 },
    { -1,  0 },
    { -1, -1 },
};

static inline s32 iabs32(s32 v) { return v < 0 ? -v : v; }

/* ============================================================================
 * 1. Dynamic Pokemon Overworld OBJCODE Patch (0xE000..0xEFFF)
 * ============================================================================ */

BOOL bb2_ow_enc_patch_npc_config(const MMSystem *actorSystem, u16 objCode, FieldActorConfig *config)
{
    u32 isShiny, spriteIdx, resourceId;
    u16 templateObjCode;

    if ((objCode & BB2_OW_ENC_OBJCODE_MASK) != BB2_OW_ENC_OBJCODE_PREFIX) {
        return FALSE;
    }
    isShiny = (u32)(objCode & 1u);
    spriteIdx = (u32)((objCode >> 1) & 0x7FFu);
    resourceId = BB2_OW_ENC_RESOURCE_BASE + (spriteIdx << 1) + isShiny;
    if (resourceId >= BB2_OW_ENC_RESOURCE_LIMIT) {
        GetNPCMdlInfoForOBJCODE(actorSystem, BB2_OW_ENC_TEMPLATE_NORMAL, config);
        return TRUE;
    }
    templateObjCode = (u16)(BB2_OW_ENC_TEMPLATE_NORMAL + ((bb2_follower_get_sprite_flags(spriteIdx) >> 7) & 1u));
    GetNPCMdlInfoForOBJCODE(actorSystem, templateObjCode, config);
    config->rscIndices.resource1 = (u16)resourceId;
    config->uid = objCode;
    return TRUE;
}

/* ============================================================================
 * 2. Actor Validation / Spawn / Despawn
 * ============================================================================ */

static FieldActor *ow_validate_actor(MMSystem *actorSystem, const OwEncSlot *slot, u32 slotIdx)
{
    FieldActor *a;
    uintptr_t base, addr, end;

    if (actorSystem == NULL || slot == NULL || slot->actor == NULL || actorSystem->actorHeap == NULL) {
        return NULL;
    }
    a = slot->actor;
    base = (uintptr_t)actorSystem->actorHeap;
    end = base + (uintptr_t)actorSystem->actorCapacity * sizeof(FieldActor);
    addr = (uintptr_t)a;
    if (addr < base || addr >= end || ((addr - base) % sizeof(FieldActor)) != 0) {
        return NULL;
    }
    if ((a->flags & 3u) != 3u || a->uid != (u16)(BB2_OW_ENC_UID_BASE + slotIdx)) {
        return NULL;
    }
    return a;
}

static void ow_despawn_actor(MMSystem *actorSystem, OwEncSlot *slot, u32 slotIdx)
{
    FieldActor *a = ow_validate_actor(actorSystem, slot, slotIdx);
    if (a != NULL) {
        DeleteActor(a);
    }
    slot->actor = NULL;
}

static FieldActor *ow_spawn_slot_actor(MMSystem *actorSystem, OwEncSlot *slot, u32 slotIdx, u32 dir)
{
    ZoneNPC npc;

    if (actorSystem == NULL || !bb2_actor_has_free_slot(actorSystem)) {
        return NULL;
    }
    MI_CpuFill8(&npc, 0, sizeof(npc));
    npc.uid = (u16)(BB2_OW_ENC_UID_BASE + slotIdx);
    npc.modelId = slot->objCode;
    npc.moveCode = 0;
    npc.evType = 0;
    npc.spawnFlag = 0;
    npc.scriptId = 0xFFFFu;
    npc.direction = (u16)dir;
    npc.isRail = FALSE;
    npc.pos.grid.x = (u16)slot->gridX;
    npc.pos.grid.z = (u16)slot->gridZ;
    npc.pos.grid.y = slot->worldY;
    slot->actor = CreateNewActorByEntityNoWKOBJCODE(actorSystem, &npc, sOwState.zoneId);
    if (slot->actor != NULL) {
        slot->actor->movementFlags |= 0x100000u; /* transient OW encounter: never serialize into SaveData */
    }
    return slot->actor;
}

static void ow_update_snapshot(OwEncSlot *slot)
{
    if (slot == NULL) {
        sOwRt.lastActor = NULL;
        sOwRt.lastSlot = NULL;
        return;
    }
    sOwRt.lastField = sOwState.field;
    sOwRt.lastSlot = slot;
    sOwRt.lastActor = slot->actor;
}

void bb2_ow_enc_on_map_unload(EncounterSystem *encSys)
{
    if (encSys != NULL && sOwState.field == encSys->field) {
        MMSystem *actorSystem = Field_GetActorSystem(encSys->field);
        u32 i;
        for (i = 0; i < BB2_OW_ENC_MAX_SLOTS; i++) {
            FieldActor *a = ow_validate_actor(actorSystem, &sOwState.slots[i], i);
            if (a != NULL && sOwState.pendingBattleSlotOneBased == 0u) {
                sOwState.slots[i].gridX = a->gPos.x;
                sOwState.slots[i].gridY = a->gPos.y;
                sOwState.slots[i].gridZ = a->gPos.z;
                sOwWander.motion[i].facingDir = (u8)(a->faceDirection & 3u);
            }
            ow_despawn_actor(actorSystem, &sOwState.slots[i], i);
            sOwWander.motion[i].isMoving = 0;
        }
        sOwWander.aBuf = 0;
        sOwWander.holdSlot = 0;
        sOwWander.runTimer = 0;
        sOwRt.lastActor = NULL;
        sOwState.field = NULL;
        sOwWander.realClockInit = 0u;
    }
}

/* The per-frame hook respawns saved encounters, but it does not run while a menu is open over the
 * reloaded field, so bring them back here before the screen fades in. */
void bb2_ow_enc_on_map_load(EncounterSystem *encSys)
{
    Field *field = encSys->field;
    MMSystem *actorSystem = Field_GetActorSystem(field);
    u32 i;

    if (!bb2_col_is_ow_encounters_enabled() || sOwState.field != NULL ||
        sOwState.zoneId != Field_GetPlayerStateZoneID(field)) {
        return;
    }
    sOwState.field = field;
    sOwWander.pauseUntilTick = sOwWander.tick + 120u;
    sOwWander.reactPauseUntil = sOwWander.realTick + 12u;
    for (i = 0; i < BB2_OW_ENC_MAX_SLOTS; i++) {
        OwEncSlot *s = &sOwState.slots[i];
        if (s->objCode == 0u || sOwState.pendingBattleSlotOneBased == i + 1u) continue; /* free, or just battled */
        if (bb2_phenomenon_pos_occupied(encSys, s->gridX, s->gridY, s->gridZ, TRUE)) continue;
        if (ow_spawn_slot_actor(actorSystem, s, i, sOwWander.motion[i].facingDir) != NULL) {
            sOwState.respawnCount++;
        }
    }
}

/* ============================================================================
 * 3. Map Queries & Tile Connectivity
 * ============================================================================ */

static void ow_init_map_ctx(OwEncMapCtx *ctx, Field *field, FieldActor *playerActor)
{
    GameData *gd;
    ctx->encSys = Field_GetEncounterSystem(field);
    ctx->g3dMapper = Field_GetG3DMapper(field);
    ctx->playerActor = playerActor;
    gd = (ctx->encSys != NULL) ? ctx->encSys->gameData : NULL;
    ctx->mapMatrix = (gd != NULL) ? GetMapMatrixSystem(gd) : NULL;
    ctx->eventData = (gd != NULL) ? GameData_GetEventData(gd) : NULL;
}

static s32 ow_min_chebyshev_dist(s16 x, s16 y, s16 z, const OwEncSlot *exclude)
{
    s32 minDist = 5;
    u32 i;

    for (i = 0; i < BB2_OW_ENC_MAX_SLOTS; i++) {
        const OwEncSlot *s = &sOwState.slots[i];
        s32 dx, dz, d;
        if (s == exclude || s->objCode == 0u || s->gridY != y) {
            continue;
        }
        dx = iabs32((s32)s->gridX - (s32)x);
        dz = iabs32((s32)s->gridZ - (s32)z);
        d = dx > dz ? dx : dz;
        if (d < minDist) minDist = d;
        if (sOwWander.motion[i].isMoving != 0u) {
            dx = iabs32((s32)sOwWander.motion[i].targetX - (s32)x);
            dz = iabs32((s32)sOwWander.motion[i].targetZ - (s32)z);
            d = dx > dz ? dx : dz;
            if (d < minDist) minDist = d;
        }
    }
    return minDist;
}

static BOOL ow_is_disallowed_tile(u32 tileType)
{
    u16 cls = (u16)(tileType & 0xFFFFu);
    if ((cls >= 0x51u && cls <= 0x58u) ||
        (cls >= 0x72u && cls <= 0x79u) ||
        (cls >= 0x94u && cls <= 0x97u) ||
        (cls >= 0xA0u && cls <= 0xA8u) ||
        cls == 0x18u || cls == 0x28u || cls == 0x40u || cls == 0x7Cu || cls == 0xB0u) {
        return TRUE;
    }
    return FALSE;
}

static BOOL ow_is_in_current_zone(const OwEncMapCtx *ctx, const VecFx32 *wpos)
{
    if (ctx->mapMatrix == NULL) {
        return FALSE;
    }
    if (!RangeCheckChunkCoordinateWorld(ctx->mapMatrix, wpos->x, wpos->z)) {
        return FALSE;
    }
    return GetZoneIDAtMatrixXZWorld(ctx->mapMatrix, wpos->x, wpos->z) == (u16)sOwState.zoneId;
}

static BOOL ow_is_tile_clear_and_connected(const OwEncMapCtx *ctx, const VecFx32 *wpos,
                                           u32 tileType, u32 encType, s32 gridY)
{
    s32 gx, gz, dz, dx;
    u8 passableMask = 0;
    u8 cardMask, seed, visited, prev;
    u32 k;

    if (ctx->mapMatrix == NULL || ctx->eventData == NULL ||
        ow_is_disallowed_tile(tileType) || !ow_is_in_current_zone(ctx, wpos)) {
        return FALSE;
    }

    gx = (s16)(wpos->x >> 16);
    gz = (s16)(wpos->z >> 16);
    for (dz = -2; dz <= 2; dz++) {
        s32 lim = 2 - iabs32(dz);
        for (dx = -lim; dx <= lim; dx++) {
            VecFx32 wp;
            wp.x = ((gx + dx) << 16) + 0x8000;
            wp.y = wpos->y;
            wp.z = ((gz + dz) << 16) + 0x8000;
            if (GetWarpAtPosition(ctx->eventData, &wp) != WARP_ID_NONE) {
                return FALSE;
            }
        }
    }

    for (k = 0; k < 8u; k++) {
        VecFx32 np;
        u32 nt;
        fx32 nh;
        BOOL ntIsSurf, curIsSurf;

        np.x = wpos->x + ((s32)sRing8Offsets[k][0] << 16);
        np.y = wpos->y;
        np.z = wpos->z + ((s32)sRing8Offsets[k][1] << 16);
        if (!ow_is_in_current_zone(ctx, &np)) continue;
        nt = GetTileTypeAtPosition(ctx->g3dMapper, &np);
        if ((nt & 0x10000u) != 0u || (nt & 0xFFFFu) == 0xFFFFu) continue;
        if (!GetHeightFromMap(ctx->playerActor, &np, &nh) || nh != wpos->y) continue;
        if (ow_is_disallowed_tile(nt)) return FALSE;
        ntIsSurf = (bb2_decide_encounter_type_by_terrain(nt, 0) == ENCTYPE_SURF);
        curIsSurf = (encType == ENCTYPE_SURF);
        if (ntIsSurf != curIsSurf) continue;
        if (bb2_phenomenon_pos_occupied(ctx->encSys, (s16)(np.x >> 16), (s16)gridY, (s16)(np.z >> 16), TRUE)) {
            continue;
        }
        passableMask |= (u8)(1u << k);
    }

    cardMask = (u8)(passableMask & 0x55u);
    seed = (u8)(cardMask & (u8)(-(s8)cardMask));
    if (seed == 0u || seed == cardMask) {
        return FALSE;
    }
    visited = seed;
    prev = 0;
    while (visited != prev) {
        prev = visited;
        visited |= (u8)((((u32)visited << 1) | ((u32)visited >> 7) |
                         ((u32)visited >> 1) | ((u32)visited << 7)) & passableMask);
    }
    return (cardMask & (u8)(~visited)) == 0u;
}

/* ============================================================================
 * 4. Spawn Candidate Search & Slot Population
 * ============================================================================ */

static OwEncSlot *ow_find_spawn_slot_and_tile(Field *field, FieldPlayer *player, u32 encType,
                                              BOOL isAmbient, u32 *outSlotIdx, u32 *outDir,
                                              u32 initialValidTileCount)
{
    FieldActor *playerActor = FieldPlayer_GetActor(player);
    OwEncMapCtx ctx;
    s32 radius, centerX, centerY, centerZ;
    OwEncSlot *freeSlot = NULL;
    u32 freeIdx = 0;
    u32 nearbySame = 0, nearbyGrass = 0;
    u32 i;
    u32 validTileCount = initialValidTileCount;
    u32 seed;
    s32 bestMetric = 1000;
    u32 preferTallGrass = 0;
    struct { u32 score; s16 dx; s16 dz; } best[2];
    s32 facingDx = 0, facingDz = 0;
    s32 dx, dz;
    u32 cap, currentNearby;
    s16 bdx, bdz;

    ow_init_map_ctx(&ctx, field, playerActor);
    if (isAmbient) {
        radius = 4;
        centerX = ((s32)playerActor->gPos.x << 16) + 0x8000;
        centerZ = ((s32)playerActor->gPos.z << 16) + 0x8000;
    } else {
        radius = 3;
        centerX = playerActor->wPosition.x;
        centerZ = playerActor->wPosition.z;
    }
    centerY = playerActor->wPosition.y;

    for (i = 0; i < BB2_OW_ENC_MAX_SLOTS; i++) {
        OwEncSlot *s = &sOwState.slots[i];
        if (s->objCode == 0u) {
            freeSlot = s;
            freeIdx = i;
        } else if (s->gridY == playerActor->gPos.y) {
            s32 sdx = (s32)s->gridX - (s32)playerActor->gPos.x;
            s32 sdz = (s32)s->gridZ - (s32)playerActor->gPos.z;
            if (s->encType == encType && sdx >= -6 && sdx <= 6 && sdz >= -6 && sdz <= 6) {
                nearbySame++;
            }
            if (s->encType <= ENCTYPE_GRASS_RARE && sdx >= -7 && sdx <= 7 && sdz >= -7 && sdz <= 7) {
                nearbyGrass++;
            }
        }
    }
    *outSlotIdx = freeIdx;

    best[0].score = 0xFFFFFFFFu; best[0].dx = 0; best[0].dz = 0;
    best[1].score = 0xFFFFFFFFu; best[1].dx = 0; best[1].dz = 0;

    switch (playerActor->faceDirection & 3u) {
    case DIR_UP:    facingDz = -1; break;
    case DIR_DOWN:  facingDz =  1; break;
    case DIR_LEFT:  facingDx = -1; break;
    case DIR_RIGHT: facingDx =  1; break;
    }

    seed = (sOwState.zoneId * 0x9E3779B9u) ^
           ((sOwAmbient.ambientSpawnCount + (u32)sOwRt.randomHookCount) * 0x045D9F3Bu);

    for (dz = -radius; dz <= radius; dz++) {
        for (dx = -radius; dx <= radius; dx++) {
            VecFx32 wpos;
            u32 tileType;
            fx32 h;
            s16 gx, gy, gz;
            s32 minDist;
            BOOL isTall;
            s32 metric;

            if (dx == 0 && dz == 0) continue;
            wpos.x = centerX + (dx << 16);
            wpos.y = centerY;
            wpos.z = centerZ + (dz << 16);
            tileType = GetTileTypeAtPosition(ctx.g3dMapper, &wpos);
            if ((tileType & 0x10000u) != 0u) continue;
            if (bb2_decide_encounter_type_by_terrain(tileType, 0) != (int)encType) continue;
            if (!GetHeightFromMap(playerActor, &wpos, &h) || h != centerY) continue;
            if (!ow_is_in_current_zone(&ctx, &wpos)) continue;

            gx = (s16)(playerActor->gPos.x + dx);
            gy = playerActor->gPos.y;
            gz = (s16)(playerActor->gPos.z + dz);
            minDist = ow_min_chebyshev_dist(gx, gy, gz, NULL);
            if (minDist == 0) {
                validTileCount++;
                continue;
            }
            if (bb2_phenomenon_pos_occupied(ctx.encSys, gx, gy, gz, TRUE)) {
                continue;
            }
            isTall = MapTile_IsTallGrass(tileType & 0xFFFFu);
            metric = (dx * dx + dz * dz) * 8 - (dx * facingDx + dz * facingDz);
            if (metric < bestMetric) {
                bestMetric = metric;
                preferTallGrass = isTall ? 1u : 0u;
            }
            validTileCount++;
            if (minDist >= 3) {
                u32 hv = seed ^ ((u32)(s32)gx * 0x85EBCA6Bu) ^ ((u32)(s32)gz * 0xC2B2AE35u);
                u32 score;
                u32 bucket = isTall ? 1u : 0u;
                hv ^= hv >> 16;
                hv *= 0x7FEB352Du;
                score = ((hv >> 4) ^ (hv >> 19)) + ((5u - (u32)minDist) << 28);
                if (score < best[bucket].score &&
                    ow_is_tile_clear_and_connected(&ctx, &wpos, tileType, encType, gy)) {
                    best[bucket].score = score;
                    best[bucket].dx = (s16)dx;
                    best[bucket].dz = (s16)dz;
                }
            }
        }
    }

    if (preferTallGrass != 0u) {
        if (validTileCount <= 32u) {
            cap = (validTileCount + 15u) >> 4;
        } else {
            cap = ((171u * validTileCount + 0xFFFFF1F9u) >> 12) + 2u;
        }
        currentNearby = nearbyGrass;
    } else if (encType == ENCTYPE_SURF) {
        cap = (69u * validTileCount + 0x3C6u) >> 10;
        if (cap > 5u) cap = 5u;
        currentNearby = nearbySame;
    } else {
        u32 scaled = (79u * validTileCount + 0x403u) >> 11;
        cap = (validTileCount != 0u) ? 1u : 0u;
        if (scaled != 0u) cap = scaled;
        currentNearby = nearbySame;
    }

    sOwState.lastTargetCap = (u16)cap;
    sOwState.lastValidTileCount = (u16)validTileCount;

    if (freeSlot == NULL || currentNearby >= cap || best[preferTallGrass].score == 0xFFFFFFFFu) {
        return NULL;
    }
    bdx = best[preferTallGrass].dx;
    bdz = best[preferTallGrass].dz;
    freeSlot->gridX = (s16)(playerActor->gPos.x + bdx);
    freeSlot->gridY = playerActor->gPos.y;
    freeSlot->gridZ = (s16)(playerActor->gPos.z + bdz);
    freeSlot->worldY = centerY;
    freeSlot->battleFlags = preferTallGrass ? 0u : BB2_OW_ENC_FLAG_LONG_LIFE;
    if (bdx != 0) {
        *outDir = (bdx > 0) ? DIR_LEFT : DIR_RIGHT;
    } else {
        *outDir = (bdz >= 1) ? DIR_UP : DIR_DOWN;
    }
    return freeSlot;
}

static void ow_size_up(PartyPkm *mon, u32 level, OwCombatant *out)
{
    u32 sum = 0u, p;
    BOOL wasEncrypted = PokemonParty_DecryptPkm(mon);
    for (p = PKM_PARAM_MAX_HP; p <= PKM_PARAM_SP_DEFENSE; p++) {
        sum += PokemonParty_GetParam(mon, p, NULL);
    }
    out->power = ow_stat_power(sum, level);
    out->type[0] = (u8)PokemonParty_GetParam(mon, PKM_PARAM_TYPE1, NULL);
    out->type[1] = (u8)PokemonParty_GetParam(mon, PKM_PARAM_TYPE2, NULL);
    PokemonParty_EncryptPkm(mon, wasEncrypted);
}

static u32 ow_pid_hash(const OwEncSlot *slot)
{
    u32 h = 0u;
    memcpy(&h, &slot->pkm.base.pid, 4);
    h ^= h >> 16;
    h *= 0x45D9F3Bu;
    h ^= h >> 16;
    return h;
}

static BOOL ow_populate_slot(Field *field, PartyPkm *pkm, OwEncSlot *slot, u32 slotIdx,
                             u32 dir, u32 encType, u32 battleFlags)
{
    u32 species = PokemonParty_GetParam(pkm, PKM_PARAM_SPECIES, NULL);
    u32 form = PokemonParty_GetParam(pkm, PKM_PARAM_FORM, NULL);
    u32 level = PokemonParty_GetLevel(pkm);
    s32 spriteIdx;
    u32 isShiny, prevFlags, w0, w1, r, x, jitter, expire;
    OwEncSlotMotion *mot;

    if (species == 0u || level == 0u || level > 100u || form > 31u) {
        return FALSE;
    }
    spriteIdx = bb2_follower_get_sprite_index((u16)species, form);
    if (spriteIdx < 0 && form != 0u) {
        spriteIdx = bb2_follower_get_sprite_index((u16)species, 0u);
    }
    if (spriteIdx < 0 || (u32)spriteIdx > BB2_OW_ENC_MAX_SPRITE_IDX) {
        return FALSE;
    }
    isShiny = PokemonParty_IsRare(pkm) ? 1u : 0u;
    slot->objCode = (u16)(BB2_OW_ENC_OBJCODE_PREFIX | ((u32)spriteIdx << 1) | isShiny);
    if (ow_spawn_slot_actor(Field_GetActorSystem(field), slot, slotIdx, dir) == NULL) {
        slot->objCode = 0u;
        return FALSE;
    }
    slot->species = (u16)species;
    slot->form = (u16)form;
    slot->level = (u16)level;
    slot->encType = (u16)encType;
    prevFlags = slot->battleFlags;
    slot->battleFlags = prevFlags | (battleFlags & BATTLE_SETUP_FLAG_DARK_GRASS);
    memcpy(&slot->pkm, pkm, sizeof(PartyPkm));

    memcpy(&w0, (const u8 *)&slot->pkm + 0, 4);
    memcpy(&w1, (const u8 *)&slot->pkm + 4, 4);
    r = w0 ^ (w1 * 0x9E3779B9u);
    mot = &sOwWander.motion[slotIdx];
    mot->aggroState = OW_AGGRO_GRACE;
    mot->aggroWait = (u8)OW_SPAWN_GRACE_TICKS;
    mot->baseSpe = (u8)PML_PersonalGetParamSingle(species, form, 3u);
    if (!mot->baseSpe) mot->baseSpe = 50u;
    ow_size_up(pkm, level, &mot->self);
    mot->pursuit.nature = (u8)PokemonParty_GetParam(pkm, PKM_PARAM_NATURE, NULL);
    mot->nextMoveTick = sOwWander.tick + ow_wander_interval(mot->baseSpe, ow_pid_hash(slot));
    x = (r >> 22) & 0xFFu;
    jitter = x + (x >> 1);
    expire = sOwWander.tick + 960u + jitter;
    if ((prevFlags & BB2_OW_ENC_FLAG_LONG_LIFE) == 0u) {
        expire -= (jitter + 0x3C3u) >> 2;
    }
    mot->expireTick = expire;
    mot->anchorX = slot->gridX;
    mot->anchorZ = slot->gridZ;
    mot->facingDir = (u8)dir;
    mot->isMoving = 0;

    sOwRt.lastStatus = 8u;
    sOwState.activeCount++;
    ow_update_snapshot(slot);
    return TRUE;
}

/* ============================================================================
 * 5. Random Battle Intercept & Main Per-Frame Grid Hook
 * ============================================================================ */

GameEvent *bb2_ow_enc_intercept_random_battle(GameSystem *gsys, Field *field, BattleSetup *setup,
                                              u8 callerReturns, u32 mode, u8 nIndex)
{
    PokemonParty *foeParty;
    PartyPkm *wildPkm;
    FieldPlayer *player;
    u32 tileType;
    int encType;
    u32 slotIdx = 0, dir = 0;
    OwEncSlot *slot;

    if (!bb2_col_is_ow_encounters_enabled() ||
        callerReturns != 0u || mode != ENCOUNTER_MODE_NORMAL || nIndex != N_POKEMON_NONE ||
        sOwRt.inVanillaEncCheck == 0u || setup == NULL ||
        setup->battleType != 0u || setup->battleStyle != 0u ||
        (setup->flags & ~BB2_OW_ENC_ALLOWED_FLAGS) != 0u ||
        Field_GetResolvedControllerTypeID(field) != 0u) {
        return EventWildBattleCall_CreateCore(gsys, field, setup, callerReturns, mode, nIndex);
    }

    sOwRt.randomHookCount++;
    sOwRt.lastStatus = 1u;

    foeParty = BattleSetup_GetParty(setup, 1);
    if (foeParty == NULL || PokemonParty_GetPkmCount(foeParty) != 1) {
        return EventWildBattleCall_CreateCore(gsys, field, setup, callerReturns, mode, nIndex);
    }
    wildPkm = PokemonParty_GetPkm(foeParty, 0);
    player = Field_GetPlayer(field);
    tileType = FieldPlayer_GetTileTypeUnder(player);
    encType = bb2_decide_encounter_type_by_terrain(tileType, 0);
    sOwRt.lastStatus = 3u;

    if (encType < 0 || encType > ENCTYPE_SURF || encType == ENCTYPE_GRASS_SHAKING) {
        return EventWildBattleCall_CreateCore(gsys, field, setup, callerReturns, mode, nIndex);
    }

    slot = ow_find_spawn_slot_and_tile(field, player, (u32)encType, FALSE, &slotIdx, &dir, 1u);
    if (slot != NULL) {
        if (ow_populate_slot(field, wildPkm, slot, slotIdx, dir, (u32)encType, setup->flags)) {
            BattleSetup_Free(setup);
            return NULL;
        }
        return EventWildBattleCall_CreateCore(gsys, field, setup, callerReturns, mode, nIndex);
    }
    if (sOwState.activeCount != 0u) {
        BattleSetup_Free(setup);
        return NULL;
    }
    return EventWildBattleCall_CreateCore(gsys, field, setup, callerReturns, mode, nIndex);
}

/* ============================================================================
 * 5b. 7-Tier Temperament Reactions, Fleeing, Speed-Scaled Chases & Repels (#106/#108)
 * ============================================================================ */

static const u8 s_ow_tier_give_up[7]    = { 2u, 2u, 1u, 1u, 1u, 3u, 5u };
static const u8 s_ow_tier_search_min[7] = { 0u, 0u, 0u, 0u, 64u, 96u, 144u };
static const s8 s_ow_tier_spe_bias[7]   = { 8, 0, -8, 0, -10, 0, 12 };

static const s8 s_ow_dx[4] = { 0, 0, -1, 1 };
static const s8 s_ow_dz[4] = { -1, 1, 0, 0 };

static u8 ow_move_pace(u32 tier, u32 baseSpe, u32 h, u32 tick, BOOL chasing, u16 *outWalkCmd)
{
    static const u8 kChase[6][3] = {
        { 135u, ACTION_COMMAND_WALK_2F, 2u },
        { 118u, ACTION_COMMAND_WALK_2F, 0u },
        { 104u, ACTION_COMMAND_WALK_4F, 5u },
        {  82u, ACTION_COMMAND_WALK_4F, 6u },
        {  58u, ACTION_COMMAND_WALK_4F, 7u },
        {  38u, ACTION_COMMAND_WALK_8F, 8u },
    };
    static const u8 kFlee[4][3] = {
        { 125u, ACTION_COMMAND_WALK_4F, 4u },
        { 105u, ACTION_COMMAND_WALK_4F, 5u },
        {  75u, ACTION_COMMAND_WALK_4F, 6u },
        {  45u, ACTION_COMMAND_WALK_4F, 7u },
    };
    s32 eff = (s32)baseSpe + (s32)s_ow_tier_spe_bias[tier] + ((s32)((h >> 12) & 7u) - 3);
    const u8 (*tbl)[3] = chasing ? kChase : kFlee;
    u32 n = chasing ? 6u : 4u;
    u16 wk = ACTION_COMMAND_WALK_8F;
    u8 wait = 9u;
    for (u32 k = 0u; k < n; ++k) {
        if (eff >= (s32)tbl[k][0]) {
            wk = tbl[k][1];
            wait = tbl[k][2] ? tbl[k][2] : (u8)(2u + (tick & 1u));
            break;
        }
    }
    *outWalkCmd = wk;
    if (!chasing && ((tick ^ h) & 3u) == 0u) wait++;
    return wait;
}

/* Sizes up the first party member that can battle; returns its level, or 0 if there is none. */
static u32 ow_lead(GameSystem *gsys, OwCombatant *out)
{
    PokemonParty *party = GameData_GetParty(GSYS_GetGameData(gsys));
    u32 first = PokemonParty_GetFirstBattleReady(party);
    PartyPkm *mon;
    u32 level;

    MI_CpuFill8(out, 0, sizeof(*out));
    if (first >= (u32)PokemonParty_GetPkmCount(party)) return 0u;
    mon = PokemonParty_GetPkm(party, first);
    level = PokemonParty_GetLevel(mon);
    ow_size_up(mon, level, out);
    return level;
}

static BOOL ow_is_repel_active(GameSystem *gsys)
{
    if (bb2_is_infinite_repel_active()) return TRUE;
    if (gsys == NULL) return FALSE;
    GameData *gd = GSYS_GetGameData(gsys);
    SaveControl *sc = (gd != NULL) ? GameData_GetSaveControl(gd) : SaveControl_GetInstance();
    if (sc == NULL) return FALSE;
    EncounterSave *es = SaveControl_GetEncounterSave(sc);
    if (es == NULL) return FALSE;
    return !EncounterSave_IsRepelDepleted(es);
}

static BOOL ow_adjacent(s32 x, s32 z, const FieldActor *actor)
{
    return actor && iabs32(x - actor->gPos.x) + iabs32(z - actor->gPos.z) == 1;
}

static u16 ow_dir_toward(const FieldActor *actor, const FieldActor *tgt)
{
    s32 dx = (s32)tgt->gPos.x - (s32)actor->gPos.x;
    s32 dz = (s32)tgt->gPos.z - (s32)actor->gPos.z;
    return (iabs32(dx) > iabs32(dz)) ? (dx < 0 ? DIR_LEFT : DIR_RIGHT) : (dz < 0 ? DIR_UP : DIR_DOWN);
}

static FieldActor *ow_adj_target(s32 x, s32 z, FieldActor *player, FieldActor *follower)
{
    if (ow_adjacent(x, z, player)) return player;
    if (follower && ow_adjacent(x, z, follower)) return follower;
    return NULL;
}

static BOOL ow_tile_step_ok(const OwEncMapCtx *ctx, const OwEncSlot *slot, s32 gx, s32 gz)
{
    if (ow_min_chebyshev_dist(gx, slot->gridY, gz, slot) < 1 ||
        bb2_phenomenon_pos_occupied(ctx->encSys, gx, slot->gridY, gz, TRUE)) return FALSE;
    VecFx32 pos = slot->actor->wPosition;
    pos.x += (gx - slot->gridX) * 65536;
    pos.z += (gz - slot->gridZ) * 65536;
    if (!ow_is_in_current_zone(ctx, &pos)) return FALSE;
    u32 tile = GetTileTypeAtPosition(ctx->g3dMapper, &pos);
    fx32 height;
    if ((tile & 0x10000u) || bb2_decide_encounter_type_by_terrain(tile, 0) != slot->encType ||
        !GetHeightFromMap(ctx->playerActor, &pos, &height) || height != slot->worldY) return FALSE;
    return TRUE;
}

/* Search the 15x15 neighborhood in breadth-first order. */
static int ow_chase_direction(const OwEncMapCtx *ctx, OwEncSlot *slot, FieldActor *follower)
{
    u8 first[225], queue[225];
    int head = 0, tail = 0;
    memset(first, 0xff, sizeof(first));
    first[112] = 4;
    queue[tail++] = 112;
    while (head < tail) {
        int cur = queue[head++];
        for (int dir = 0; dir < 4; dir++) {
            int x = cur % 15 + s_ow_dx[dir], z = cur / 15 + s_ow_dz[dir];
            if (x < 0 || z < 0 || x >= 15 || z >= 15) continue;
            int idx = z * 15 + x;
            if (first[idx] != 0xff) continue;
            first[idx] = cur == 112 ? dir : first[cur];
            int gx = slot->gridX + x - 7, gz = slot->gridZ + z - 7;
            if (!ow_tile_step_ok(ctx, slot, gx, gz)) continue;
            if (ow_adj_target(gx, gz, ctx->playerActor, follower) != NULL) return first[idx];
            queue[tail++] = idx;
        }
    }
    return -1;
}

static int ow_flee_direction(const OwEncMapCtx *ctx, OwEncSlot *slot, FieldActor *follower, u32 seed)
{
    s32 mx = slot->gridX, mz = slot->gridZ;
    s32 px = ctx->playerActor->gPos.x, pz = ctx->playerActor->gPos.z;
    s32 bestSq = (mx - px) * (mx - px) + (mz - pz) * (mz - pz);
    int bestDir = -1;
    for (u32 k = 0u; k < 4u; ++k) {
        u32 d = (k + seed) & 3u;
        s32 nx = mx + s_ow_dx[d];
        s32 nz = mz + s_ow_dz[d];
        s32 nSq = (nx - px) * (nx - px) + (nz - pz) * (nz - pz);
        if (nSq <= bestSq) continue;
        if (follower && nx == follower->gPos.x && nz == follower->gPos.z) continue;
        if (!ow_tile_step_ok(ctx, slot, nx, nz)) continue;
        bestSq = nSq;
        bestDir = (int)d;
    }
    return bestDir;
}

static void ow_halt_slot_on_tile(OwEncSlot *slot, u32 slotIdx, s16 tx, s16 ty, s16 tz, u16 faceDir)
{
    FieldActor *actor = slot->actor;
    if (actor != NULL) {
        VecFx32 pos;
        pos.x = ow_interact_tile_center_fx32(tx);
        pos.y = actor->wPosition.y;
        pos.z = ow_interact_tile_center_fx32(tz);
        SetActorWPositionAll(actor, &pos, faceDir);
        ChangeActorDirection(actor, faceDir);
        FieldActor_SetDrawStatus(actor, DRAW_STATUS_STOP);
    }
    slot->gridX = tx;
    slot->gridY = ty;
    slot->gridZ = tz;
    sOwWander.motion[slotIdx].anchorX = tx;
    sOwWander.motion[slotIdx].anchorZ = tz;
    sOwWander.motion[slotIdx].targetX = tx;
    sOwWander.motion[slotIdx].targetZ = tz;
    sOwWander.motion[slotIdx].facingDir = (u8)(faceDir & 3u);
    sOwWander.motion[slotIdx].isMoving = 0u;
}

static void ow_step_actor(OwEncSlot *s, OwEncSlotMotion *m, int dir, u16 walkCmd)
{
    m->isMoving = TRUE;
    m->anchorX = m->targetX = (s16)(s->gridX + s_ow_dx[dir & 3]);
    m->anchorZ = m->targetZ = (s16)(s->gridZ + s_ow_dz[dir & 3]);
    FieldActor_SetActionCommand(s->actor, GetActionCommandForDirection((u16)dir, walkCmd));
}

static u32 ow_real_tick_advance(void)
{
#ifdef __3DS__
    return ow_real_tick_step(svcGetSystemTick(), OW_ARM11_TICKS_PER_FIELD_TICK,
                             &sOwWander.realClockInit, &sOwWander.lastSysTick,
                             &sOwWander.realFrac);
#else
    return 1u;
#endif
}

static int ow_player_terrain(Field *field, FieldPlayer *player, const FieldActor *playerActor)
{
    int wTerrain = bb2_decide_encounter_type_by_terrain(FieldPlayer_GetTileTypeUnder(player), 0);
    FieldG3DMapper *mapper = Field_GetG3DMapper(field);
    if (mapper != NULL && playerActor != NULL &&
        Field_GetResolvedControllerTypeID(field) == 0u) {
        VecFx32 pos;
        pos.x = ow_interact_tile_center_fx32(playerActor->gPos.x);
        pos.y = playerActor->wPosition.y;
        pos.z = ow_interact_tile_center_fx32(playerActor->gPos.z);
        int gTerrain = bb2_decide_encounter_type_by_terrain(GetTileTypeAtPosition(mapper, &pos), 0);
        return gTerrain == wTerrain ? gTerrain : -1;
    }
    return wTerrain;
}

static BOOL ow_react_tick(Field *field, FieldActor *player, u32 i, u32 leadLevel, const OwCombatant *lead,
                          int terrain, BOOL repelActive, u32 running, u32 realAdv, u32 curRealTick)
{
    OwEncSlot *s = &sOwState.slots[i];
    OwEncSlotMotion *m = &sOwWander.motion[i];
    u32 tick = sOwWander.tick;
    u32 waitDec = ow_is_grace_state(m->aggroState) ? realAdv : 1u;
    if (m->aggroWait > waitDec) m->aggroWait -= (u8)waitDec;
    else m->aggroWait = 0u;

    if (m->aggroState == OW_AGGRO_GRACE) {
        if (m->aggroWait != 0u) return FALSE;
        m->aggroState = OW_AGGRO_IDLE;
        m->pursuit.x = player->gPos.x;
        m->pursuit.z = player->gPos.z;
        m->pursuit.pressure = 0;
    }

    u32 tier = ow_species_temperament(s->species);
    if (tier >= 7u) tier = OW_TEMP_CALM;
    u32 h = ow_pid_hash(s);
    BOOL repelled = (repelActive && s->level < leadLevel);
    s32 react = ow_reaction(tier, h, ow_threat_gap(bb2_al4_ptr(BB2_AL4_TYPE_CHART, 18u * 18u), s->level, &m->self, lead),
                            repelled, running);
    s32 dx = (s32)player->gPos.x - (s32)s->gridX;
    s32 dz = (s32)player->gPos.z - (s32)s->gridZ;
    s32 adx = iabs32(dx);
    s32 adz = iabs32(dz);
    u32 faceDir = (u32)(GetActorFaceDirection(s->actor) & 3u);
    u32 sameLayer = (player->gPos.y == s->gridY) ? 1u : 0u;
    u32 onTerrain = (terrain == (int)s->encType) ? 1u : 0u;
    u32 aware = (m->aggroState != OW_AGGRO_IDLE && m->aggroState != OW_AGGRO_SEARCHING) ? 1u : 0u;
    u32 sensed = (aware != 0u || ow_can_detect(dx, dz, faceDir, 4, running) != 0u) ? 1u : 0u;
    u32 pursued = ow_pursuit_step(&m->pursuit, player->gPos.x, player->gPos.z,
                                  s->gridX, s->gridZ, sameLayer && sensed && (onTerrain || react < 0));
    u32 noticeWait = ow_notice_ticks(tier, react, repelActive, h, running);
    u32 searchWait = s_ow_tier_search_min[tier] + (((h >> 9) & 7u) * 7u);
    u8 mark = OW_MARK_CLEAR;
    u32 act = ow_threat_step(pursued, tier, m->pursuit.nature,
                             react, sameLayer, dx, dz, faceDir, running, onTerrain,
                             s_ow_tier_give_up[tier], noticeWait, searchWait,
                             &m->aggroState, &m->aggroWait, &mark);

    if (act == OW_REACT_ACT_IDLE) return FALSE;
    if (act == OW_REACT_ACT_CLEAR) {
        bb2_ow_emotion_set(i, field, s->actor, OW_MARK_CLEAR);
        return FALSE;
    }

    if (m->expireTick < tick + 120u) m->expireTick = tick + 120u;
    m->nextMoveTick = tick + 60u;
    bb2_ow_emotion_set(i, field, s->actor, mark);

    if (act == OW_REACT_ACT_LOOK_AROUND) {
        if ((m->aggroWait & 31u) == 0u && !m->isMoving && IsAllActorActionCommandFinished(s->actor)) {
            FieldActor_SetActionCommand(s->actor, (u16)(((m->aggroWait >> 5) + h) & 3u));
        }
        return FALSE;
    }
    if (act == OW_REACT_ACT_LOOK_PLAYER) {
        if (!m->isMoving && IsAllActorActionCommandFinished(s->actor)) {
            u16 needDir = ow_dir_toward(s->actor, player);
            if (GetActorFaceDirection(s->actor) != needDir) {
                FieldActor_SetActionCommand(s->actor, needDir);
            }
        }
        return FALSE;
    }

    FieldActor *follower = bb2_follower_get_actor();
    if (follower && (follower->gPos.y != s->gridY ||
        !ow_adjacent(player->gPos.x, player->gPos.z, follower))) follower = NULL;

    if (act == OW_REACT_ACT_FLEE) {
        if (m->aggroWait != 0u || m->isMoving || !IsAllActorActionCommandFinished(s->actor)) return FALSE;
        OwEncMapCtx ctx;
        ow_init_map_ctx(&ctx, field, player);
        if (!ctx.g3dMapper || !ctx.encSys || !ctx.mapMatrix || !ctx.eventData) return FALSE;
        u16 walkCmd = ACTION_COMMAND_WALK_4F;
        u8 stepWait = ow_move_pace(tier,
                                   m->baseSpe + pursued * OW_PURSUIT_SPEED_BONUS + running * OW_RUN_SPEED_BONUS,
                                   h, tick, FALSE, &walkCmd);
        int dir = ow_flee_direction(&ctx, s, follower, h >> 12);
        if (dir >= 0) ow_step_actor(s, m, dir, walkCmd);
        m->aggroWait = stepWait;
        return FALSE;
    }

    FieldActor *adj = ow_adj_target(s->gridX, s->gridZ, player, follower);
    if (adj != NULL || adx + adz == 0) {
        if (m->isMoving || !IsAllActorActionCommandFinished(s->actor)) return FALSE;
        if (adj != NULL) {
            u16 needDir = ow_dir_toward(s->actor, adj);
            if (GetActorFaceDirection(s->actor) != needDir) {
                FieldActor_SetActionCommand(s->actor, needDir);
                m->aggroWait = 2u;
                return FALSE;
            }
            if (m->aggroWait == 0u && curRealTick >= sOwWander.pounceAfter && !repelled) {
                return TRUE;
            }
        }
        return FALSE;
    }

    if (m->aggroWait != 0u || m->isMoving || !IsAllActorActionCommandFinished(s->actor)) return FALSE;
    OwEncMapCtx ctx;
    ow_init_map_ctx(&ctx, field, player);
    if (!ctx.g3dMapper || !ctx.encSys || !ctx.mapMatrix || !ctx.eventData) return FALSE;
    u16 walkCmd = ACTION_COMMAND_WALK_4F;
    u8 stepWait = ow_move_pace(tier,
                               m->baseSpe + pursued * OW_PURSUIT_SPEED_BONUS + running * OW_RUN_SPEED_BONUS,
                               h, tick, TRUE, &walkCmd);
    int dir = ow_chase_direction(&ctx, s, follower);
    if (dir >= 0) ow_step_actor(s, m, dir, walkCmd);
    m->aggroWait = stepWait;
    return FALSE;
}

GameEvent *bb2_ow_enc_check_for_event(void *work_ctx, GameSystem *gsys, Field *field,
                                      BOOL aPressed, Bb2VanillaRandomEncFn vanillaFn)
{
    MMSystem *actorSystem = Field_GetActorSystem(field);
    u32 zoneId = Field_GetPlayerStateZoneID(field);
    u32 prevTick, curTick;
    u32 prevRealTick, curRealTick, realAdv;
    FieldPlayer *player = Field_GetPlayer(field);
    FieldActor *playerActor = FieldPlayer_GetActor(player);
    s16 frontX = 0, frontY = 0, frontZ = 0;
    OwEncSlot *interactSlot = NULL;
    u32 interactIdx = 0;
    OwEncSlot *lastValidSlot = NULL;
    GameEvent *ev;
    u32 i;

    /* 0. Respect OVERWORLD ENC. Options toggle (Config word 0 bit 15, inverted).
     * Under PR #108, Repels do not suppress spawns; lower-level spawns flee instead. */
    if (!bb2_col_is_ow_encounters_enabled()) {
        if (sOwState.field != NULL) {
            if (sOwState.field == field) {
                for (i = 0; i < BB2_OW_ENC_MAX_SLOTS; i++) {
                    if (sOwState.slots[i].objCode != 0u) {
                        ow_despawn_actor(actorSystem, &sOwState.slots[i], i);
                    }
                }
            }
            MI_CpuFill8(&sOwState, 0, sizeof(sOwState));
            MI_CpuFill8(&sOwWander, 0, sizeof(sOwWander));
            MI_CpuFill8(&sOwAmbient, 0, sizeof(sOwAmbient));
            MI_CpuFill8(&sOwRt, 0, sizeof(sOwRt));
        }
        return vanillaFn(work_ctx, gsys, field);
    }

    /* 1. Session / Zone / Post-Battle maintenance */
    if ((sOwState.field == NULL || sOwState.field == field) &&
        sOwState.gsys == gsys && sOwState.zoneId == zoneId) {
        prevTick = sOwWander.tick;
        prevRealTick = sOwWander.realTick;
        realAdv = ow_real_tick_advance();
        if (sOwState.field == NULL) {
            sOwWander.pauseUntilTick = prevTick + 120u;
            sOwWander.reactPauseUntil = prevRealTick + 12u;
        }
        sOwState.field = field;
        curTick = prevTick + 1u;
        curRealTick = prevRealTick + realAdv;
        sOwWander.tick = curTick;
        sOwWander.realTick = curRealTick;
        if (sOwState.pendingBattleSlotOneBased != 0u) {
            u32 idx = sOwState.pendingBattleSlotOneBased - 1u;
            ow_despawn_actor(actorSystem, &sOwState.slots[idx], idx);
            sOwState.pendingBattleSlotOneBased = 0u;
            sOwState.slots[idx].objCode = 0u;
            sOwWander.pauseUntilTick = prevTick + 121u;
            sOwWander.reactPauseUntil = prevRealTick + 13u;
            sOwRt.lastStatus = 0x200u;
            if (sOwState.activeCount > 0u) sOwState.activeCount--;
        }
    } else {
        for (i = 0; i < BB2_OW_ENC_MAX_SLOTS; i++) {
            if (sOwState.slots[i].objCode != 0u && sOwState.field == field) {
                ow_despawn_actor(actorSystem, &sOwState.slots[i], i);
            }
            sOwState.slots[i].actor = NULL;
            sOwState.slots[i].objCode = 0u;
        }
        sOwRt.lastActor = NULL;
        sOwRt.lastSlot = NULL;
        sOwState.activeCount = 0;
        sOwState.lastTargetCap = 0;
        sOwState.lastValidTileCount = 0;
        sOwState.pendingBattleSlotOneBased = 0;
        sOwState.zoneId = zoneId;
        sOwState.gsys = gsys;
        sOwState.field = field;
        sOwWander.pauseUntilTick = 0;
        sOwWander.reactPauseUntil = 0;
        sOwWander.pounceAfter = 0;
        sOwWander.realClockInit = 0;
        sOwWander.aBuf = 0;
        sOwWander.holdSlot = 0;
        sOwWander.runTimer = 0;
        sOwWander.tick = 1u;
        prevTick = 0;
        curTick = 1u;
        prevRealTick = 0;
        realAdv = ow_real_tick_advance();
        curRealTick = realAdv;
        sOwWander.realTick = curRealTick;
        sOwAmbient.nextAmbientSpawnTick = 0;
        sOwAmbient.ambientSpawnCount = 0;
    }

    /* 2. Actor Sync, Respawn, and A-Button detection */
    u32 rawA = (GCTX_HIDGetPressedKeys() & PAD_BUTTON_A) != 0u ? 1u : 0u;
    u32 moveStatus = FieldPlayer_GetMoveStatus(player);
    u32 observeStatus = FieldPlayer_GetMoveObserveStatus(player);
    u16 faceDir = GetActorFaceDirection(playerActor);
    u16 moveDir = FieldPlayer_GetMoveDirectionByKey(player, GCTX_HIDGetHeldKeys());
    u32 pendingTurn = (moveDir <= 3u && moveDir != (faceDir & 3u)) ? 1u : 0u;
    BOOL interactA = ow_interact_a_step(rawA, aPressed ? 1u : 0u,
                                        moveStatus, observeStatus, pendingTurn, &sOwWander.aBuf) != 0u;
    u16 targetDir = ow_interact_target_dir(faceDir, moveDir, pendingTurn);
    s16 targetX = 0, targetY = 0, targetZ = 0;
    u32 interactBestRank = 0u;
    u32 holdBestRank = 0u;
    u32 holdBestIdx = 0u;
    if (!interactA && sOwWander.aBuf == 0u) {
        sOwWander.holdSlot = 0u;
    }
    if (!interactA && rawA != 0u && sOwWander.aBuf != 0u) {
        ow_interact_front_tile(playerActor->gPos.x, playerActor->gPos.y, playerActor->gPos.z,
                               targetDir, &targetX, &targetY, &targetZ);
    }
    FieldPlayer_GetGPositionInFront(player, &frontX, &frontY, &frontZ);
    for (i = 0; i < BB2_OW_ENC_MAX_SLOTS; i++) {
        OwEncSlot *s = &sOwState.slots[i];
        FieldActor *a;
        if (s->objCode == 0u) continue;

        a = ow_validate_actor(actorSystem, s, i);
        if (a != NULL) {
            s->gridX = a->gPos.x;
            s->gridY = a->gPos.y;
            s->gridZ = a->gPos.z;
            sOwWander.motion[i].facingDir = (u8)(a->faceDirection & 3u);
            if (sOwWander.motion[i].isMoving != 0u && FieldActor_EndActionCommand(a)) {
                sOwWander.motion[i].isMoving = 0;
            }
        } else {
            sOwWander.motion[i].isMoving = 0;
            s->actor = NULL;
            if (s->gridY != playerActor->gPos.y) continue;
            if (iabs32((s32)s->gridX - (s32)playerActor->gPos.x) > 6 ||
                iabs32((s32)s->gridZ - (s32)playerActor->gPos.z) > 6) continue;
            if (bb2_phenomenon_pos_occupied(Field_GetEncounterSystem(field), s->gridX, s->gridY, s->gridZ, TRUE)) {
                continue;
            }
            if (ow_spawn_slot_actor(actorSystem, s, i, sOwWander.motion[i].facingDir) == NULL) {
                continue;
            }
            sOwState.respawnCount++;
        }

        if (interactA) {
            const FieldActor *act = s->actor;
            u32 isMoving = (act != NULL && sOwWander.motion[i].isMoving != 0u) ? 1u : 0u;
            s16 ix = isMoving ? act->initGPosition.x : s->gridX;
            s16 iy = isMoving ? act->initGPosition.y : s->gridY;
            s16 iz = isMoving ? act->initGPosition.z : s->gridZ;
            u32 rank = ow_interact_tile_rank(frontX, frontY, frontZ,
                                             s->gridX, s->gridY, s->gridZ,
                                             isMoving, ix, iy, iz);
            if (rank > interactBestRank) {
                interactBestRank = rank;
                interactIdx = i;
                interactSlot = s;
            }
        } else if (rawA != 0u && sOwWander.aBuf != 0u) {
            const FieldActor *act = s->actor;
            u32 isMoving = (act != NULL && sOwWander.motion[i].isMoving != 0u) ? 1u : 0u;
            s16 ix = isMoving ? act->initGPosition.x : s->gridX;
            s16 iy = isMoving ? act->initGPosition.y : s->gridY;
            s16 iz = isMoving ? act->initGPosition.z : s->gridZ;
            u32 rank = ow_interact_tile_rank(targetX, targetY, targetZ,
                                             s->gridX, s->gridY, s->gridZ,
                                             isMoving, ix, iy, iz);
            if (rank > holdBestRank) {
                holdBestRank = rank;
                holdBestIdx = i;
            }
        }
        lastValidSlot = s;
    }

    if (!interactA && holdBestRank != 0u) {
        OwEncSlot *hs = &sOwState.slots[holdBestIdx];
        ow_halt_slot_on_tile(hs, holdBestIdx, targetX, targetY, targetZ, ow_opposite_dir(targetDir));
        sOwWander.holdSlot = (u8)(holdBestIdx + 1u);
        sOwWander.motion[holdBestIdx].nextMoveTick = curTick + 60u;
        if (sOwWander.motion[holdBestIdx].expireTick < curTick + 30u) {
            sOwWander.motion[holdBestIdx].expireTick = curTick + 30u;
        }
    }

    /* Explicit interaction takes priority over a pounce. */
    BOOL pounce = FALSE;
    if (!interactSlot && lastValidSlot && curRealTick >= sOwWander.reactPauseUntil) {
        int terrain = ow_player_terrain(field, player, playerActor);
        OwCombatant lead;
        u32 leadLevel = ow_lead(gsys, &lead);
        BOOL repelActive = ow_is_repel_active(gsys);
        u32 running = ow_run_noise_step(FieldActor_GetActionCommand(playerActor), &sOwWander.runTimer);
        for (i = 0; i < BB2_OW_ENC_MAX_SLOTS; i++) {
            OwEncSlot *s = &sOwState.slots[i];
            if (sOwWander.holdSlot == i + 1u) continue;
            if (s->objCode && s->actor &&
                ow_react_tick(field, playerActor, i, leadLevel, &lead, terrain, repelActive, running, realAdv, curRealTick)) {
                interactSlot = s;
                interactIdx = i;
                pounce = TRUE;
                break;
            }
        }
    }

    /* 3. Start wild battle */
    if (interactSlot != NULL) {
        PokemonParty *foeParty;
        BattleSetup *setup;
        BattleFieldStatus status;

        sOwRt.lastStatus = 0x100u;
        ow_update_snapshot(interactSlot);
        foeParty = PokemonParty_Create(HEAPID_GAME_EVENT);
        if (foeParty != NULL) {
            PokemonParty_AddPkm(foeParty, &interactSlot->pkm);
            setup = BattleSetup_Create(HEAPID_GAME_EVENT);
            if (setup != NULL) {
                MI_CpuFill8(&status, 0, sizeof(status));
                SaveBattleFieldStatus(&status, GSYS_GetGameData(gsys), field);
                BattleSetup_SetWildNormal(setup, GSYS_GetGameData(gsys), foeParty, &status, FALSE, HEAPID_GAME_EVENT);
                GFL_HeapFree(foeParty);
                if ((interactSlot->battleFlags & BATTLE_SETUP_FLAG_DARK_GRASS) != 0u) {
                    BattleSetup_SetFlag(setup, BATTLE_SETUP_FLAG_DARK_GRASS);
                }
                ev = EventWildBattleCall_CreateCore(gsys, field, setup, 0, ENCOUNTER_MODE_NORMAL, N_POKEMON_NONE);
                if (ev != NULL) {
                    sOwWander.pounceAfter = curRealTick + OW_POUNCE_COOLDOWN_TICKS;
                    sOwWander.realClockInit = 0u;
                    sOwWander.aBuf = 0u;
                    sOwWander.holdSlot = 0u;
                    sOwWander.runTimer = 0u;
                    for (i = 0; i < BB2_OW_ENC_MAX_SLOTS; i++) {
                        sOwWander.motion[i].aggroState = OW_AGGRO_IDLE;
                        sOwWander.motion[i].aggroWait = 0u;
                        sOwWander.motion[i].pursuit.pressure = 0;
                    }
                    if (!pounce && interactSlot->actor != NULL && playerActor != NULL) {
                        ow_halt_slot_on_tile(interactSlot, interactIdx, frontX, frontY, frontZ,
                                             ow_opposite_dir(playerActor->faceDirection));
                        bb2_ow_emotion_combat_start(field, playerActor, OW_MARK_EXCLAIM);
                    } else if (interactSlot->actor != NULL) {
                        bb2_ow_emotion_combat_start(field, interactSlot->actor, OW_MARK_ENGAGE);
                    }
                    if (FieldPlayer_GetMoveStatus(player) == PLAYER_MOVE_STATUS_TURN && playerActor != NULL) {
                        FieldActor_FreeActionCommand(playerActor);
                        FieldActor_SetDrawStatus(playerActor, DRAW_STATUS_STOP);
                    }
                    FieldPlayer_ForceBrake(player);
                    sOwState.pendingBattleSlotOneBased = interactIdx + 1u;
                    sOwRt.owBattleCount++;
                    return ev;
                }
                BattleSetup_Free(setup);
            } else {
                GFL_HeapFree(foeParty);
            }
        }
    }

    /* 4. Vanilla Random Encounter Check (with interception armed) */
    sOwRt.inVanillaEncCheck = 1u;
    ev = vanillaFn(work_ctx, gsys, field);
    sOwRt.inVanillaEncCheck = 0u;
    if (ev != NULL) {
        if (sOwRt.lastStatus != 8u) {
            ow_update_snapshot(lastValidSlot);
        }
        return ev;
    }

    /* 5. Per-Slot Expiration & Wandering AI */
    if (curTick < sOwWander.pauseUntilTick || interactA) {
        if (sOwRt.lastStatus != 8u) {
            ow_update_snapshot(lastValidSlot);
        }
        return NULL;
    }
    {
        u32 tickHash = curTick * 0x9E3779B9u;
        OwEncSlot *lastAlive = NULL;
        for (i = 0; i < BB2_OW_ENC_MAX_SLOTS; i++) {
            OwEncSlot *s = &sOwState.slots[i];
            OwEncSlotMotion *mot = &sOwWander.motion[i];
            u32 pidWord, r, startDir, k;
            OwEncMapCtx ctx;

            if (s->objCode == 0u) continue;
            if (sOwWander.holdSlot == i + 1u) {
                lastAlive = s;
                continue;
            }
            if (curTick >= mot->expireTick && mot->isMoving == 0u) {
                ow_despawn_actor(actorSystem, s, i);
                s->objCode = 0u;
                if (sOwState.activeCount > 0u) sOwState.activeCount--;
                continue;
            }
            if (s->actor == NULL) continue;
            lastAlive = s;
            if (mot->isMoving != 0u || curTick < mot->nextMoveTick) continue;
            if (s->gridX == frontX && s->gridY == frontY && s->gridZ == frontZ) continue;
            if (s->gridY != playerActor->gPos.y ||
                iabs32((s32)s->gridX - (s32)playerActor->gPos.x) > 6 ||
                iabs32((s32)s->gridZ - (s32)playerActor->gPos.z) > 6) continue;

            memcpy(&pidWord, &s->pkm.base.pid, 4);
            r = pidWord ^ tickHash;
            mot->nextMoveTick = curTick + ow_wander_interval(mot->baseSpe, r);
            if (!IsAllActorActionCommandFinished(s->actor)) continue;

            ow_init_map_ctx(&ctx, field, playerActor);
            startDir = (r >> 10) & 3u;
            for (k = 0; k < 4u; k++) {
                u32 dir = (startDir + k) & 3u;
                s32 ddx = (dir == DIR_LEFT) ? -1 : ((dir == DIR_RIGHT) ? 1 : 0);
                s32 ddz = (dir == DIR_UP) ? -1 : ((dir == DIR_DOWN) ? 1 : 0);
                s16 nx = (s16)(s->gridX + ddx);
                s16 nz = (s16)(s->gridZ + ddz);
                VecFx32 nwpos;
                u32 ntile;
                fx32 nh;

                if (nx - mot->anchorX < -2 || nx - mot->anchorX > 2 ||
                    nz - mot->anchorZ < -2 || nz - mot->anchorZ > 2) continue;
                if (nx == playerActor->gPos.x && s->gridY == playerActor->gPos.y && nz == playerActor->gPos.z) {
                    continue;
                }
                if (ow_min_chebyshev_dist(nx, s->gridY, nz, s) < 3) continue;
                if (bb2_phenomenon_pos_occupied(ctx.encSys, nx, s->gridY, nz, TRUE)) continue;

                nwpos.x = s->actor->wPosition.x + (ddx << 16);
                nwpos.y = s->actor->wPosition.y;
                nwpos.z = s->actor->wPosition.z + (ddz << 16);
                ntile = GetTileTypeAtPosition(ctx.g3dMapper, &nwpos);
                if ((ntile & 0x10000u) != 0u) continue;
                if (bb2_decide_encounter_type_by_terrain(ntile, 0) != (int)s->encType) continue;
                if (!GetHeightFromMap(playerActor, &nwpos, &nh) || nh != s->worldY) continue;
                if (!ow_is_tile_clear_and_connected(&ctx, &nwpos, ntile, s->encType, s->gridY)) continue;

                mot->isMoving = 1u;
                mot->targetX = nx;
                mot->targetZ = nz;
                FieldActor_SetActionCommand(s->actor, GetActionCommandForDirection((u16)dir, ow_wander_walk(mot->baseSpe)));
                break;
            }
        }
        ow_update_snapshot(lastAlive);
    }

    /* 6. Ambient Periodic Spawning */
    if (curTick < sOwAmbient.nextAmbientSpawnTick) {
        return NULL;
    }
    sOwAmbient.nextAmbientSpawnTick = prevTick + 16u;
    if (sOwState.activeCount > 11u || Field_GetResolvedControllerTypeID(field) != 0u) {
        return NULL;
    }
    {
        EncounterSystem *encSys = Field_GetEncounterSystem(field);
        PokemonParty *party;
        int playerEncType;
        u32 onDarkGrass, targetEncType;
        OwEncSlot *slot = NULL;
        u32 slotIdx = 0, dir = 0;
        EncounterManager manager;
        WildPkmParam params[2];
        int count;
        PartyPkm pkm;
        u32 battleFlags;

        if (encSys == NULL || encSys->field != field || encSys->gameData == NULL || encSys->encounterData == NULL) {
            return NULL;
        }
        if (GetMapMatrixSystem(encSys->gameData) == NULL) return NULL;
        if (!bb2_encounter_is_active_checked(encSys, 1)) return NULL;
        party = GameData_GetParty(encSys->gameData);
        if (party == NULL || howManyPokesAreAbleToFight(party) == 0) return NULL;

        playerEncType = bb2_decide_encounter_type_by_terrain(FieldPlayer_GetTileTypeUnder(player), 0);
        onDarkGrass = (playerEncType == ENCTYPE_GRASS_RARE) ? 1u : 0u;
        targetEncType = (playerEncType == ENCTYPE_SURF) ? (u32)ENCTYPE_SURF : onDarkGrass;

        if (encSys->encounterData->userData[targetEncType] != 0u) {
            slot = ow_find_spawn_slot_and_tile(field, player, targetEncType, TRUE, &slotIdx, &dir,
                                               (playerEncType == (int)targetEncType) ? 1u : 0u);
        }
        if (targetEncType == ENCTYPE_GRASS && slot == NULL &&
            encSys->encounterData->userData[ENCTYPE_GRASS_RARE] != 0u) {
            targetEncType = ENCTYPE_GRASS_RARE;
            slot = ow_find_spawn_slot_and_tile(field, player, ENCTYPE_GRASS_RARE, TRUE, &slotIdx, &dir, onDarkGrass);
        }
        if (slot == NULL) return NULL;

        CreateEncounterManager(&manager, encSys->gameData, (int)targetEncType, ENCOUNTER_MODE_NORMAL,
                               FieldWeather_GetWeatherId(Field_GetWeatherSystem(field)));
        manager.repelActive = FALSE; /* PR #108: Repels never suppress overworld spawns; lower-level spawns flee instead */
        if (manager.pairActive || manager.doubleBattle) return NULL;

        MI_CpuFill8(params, 0, sizeof(params));
        count = FieldEncounter_GenWilds(encSys->encounterData, &manager, (u16)sOwState.zoneId, params);
        if (count != 1 || params[0].species == 0u || params[0].level == 0u) return NULL;

        MI_CpuFill8(&pkm, 0, sizeof(pkm));
        FieldEncounter_CreateWildPkm(&pkm, &manager, &params[0]);
        battleFlags = (targetEncType == ENCTYPE_GRASS_RARE) ? BATTLE_SETUP_FLAG_DARK_GRASS : 0u;
        if (ow_populate_slot(field, &pkm, slot, slotIdx, dir, targetEncType, battleFlags)) {
            sOwAmbient.nextAmbientSpawnTick = prevTick + 7u;
            sOwAmbient.ambientSpawnCount++;
#ifdef __3DS__
            {
                NitroOtelAttr attrs[4];
                uint16_t sp = LiveSyncExt_NormalizeSpecies(params[0].species);
                NitroOtel_AttrInt(&attrs[0], "game.pokemon.species", (int64_t)sp);
                NitroOtel_AttrInt(&attrs[1], "game.pokemon.level", (int64_t)params[0].level);
                NitroOtel_AttrInt(&attrs[2], "game.zone.id", (int64_t)sOwState.zoneId);
                NitroOtel_AttrInt(&attrs[3], "game.encounter.type", (int64_t)targetEncType);
                NitroPort_OtelLogAttrsF(NITRO_OTEL_SEV_TRACE, "game.encounter", attrs, 4u,
                                        "overworld pokemon spawned species=%u lv=%u zone=%u",
                                        (unsigned)sp, (unsigned)params[0].level, (unsigned)sOwState.zoneId);
            }
#endif
        }
    }
    return NULL;
}
