#include "bw2_addrs.h"
#include "ow_temperament.h"

// ============================================================================
// Feature: Overworld QoL & Overworld Encounters Integration
//   1. Overworld Encounters Runtime Toggle Gates (OV 36)
//   2. Overworld Transient Actor (0xE000..0xEFFF) Save/Load Exclusion (ARM9)
//   3. SELECT Quick Menu (Portable PC, Change Season, Day Cycle, Auto Run, Wii Infinite Repel) (OV 36)
//   4. Persistent Season Override (ARM9 RTC_GetCurrentSeason, EventWork 0x5014)
//   5. Fake RTC 1h Full Day Cycle (ARM9 GFL_RTCGetTime/Seconds, EventWork 0x5015)
// ============================================================================

typedef void* (*fn_ptr_evscript)(void*, uint32_t, void*, uint32_t);
typedef void  (*fn_actor_init)(void*);
typedef uint32_t (*fn_actor_iter_save)(void*, void**, uint32_t*);
typedef void  (*fn_actor_save_one)(void*, void*);
typedef void* (*fn_actor_iter_load)(void*);
typedef void  (*fn_actor_load_one)(void*, void*, void*);

#define B2_OV12_EventScriptCall_Create  ((fn_ptr_evscript)0x0215366Du)
#define B2_OV33_FieldEventCheckArea     ((fn_ptr_3ptr)0x02176EC5u)
#define B2_OV36_GetActorSystem          ((fn_ptr_ptr)0x021804B9u)

#define BB2_OW_FIELD_TICK_FN            ((fn_u32_3u32)(BB2_OW_AL6_BASE + 0x005Cu + 1u))
#define BB2_OW_DESPAWN_SLOT_FN          ((fn_void_ptr_cptr_u32)(BB2_OW_AL6_BASE + 0x0804u + 1u))
#define BB2_OW_WILD_ENCOUNTER_FN        ((fn_u32_6u32)(BB2_OW_AL6_BASE + 0x0990u + 1u))
#define BB2_OW_ORIG_WILD_FN_PTR         ((const uint32_t*)(BB2_OW_AL6_BASE + 0x0AE0u))
#define BB2_OW_ORIG_FIELD_TICK_FN       ((fn_u32_3u32)0x01FFFE5Du)

static inline uint32_t is_ow_encounters_enabled(void) {
    uint16_t* cfg = bb2_get_config_ptr();
    if (!cfg) return 1u;
    return ((*cfg & BB2_CFG0_OW_ENC_OFF_BIT) == 0u) ? 1u : 0u;
}

// --- 1a. Aggressive Overworld Encounters (chase + pounce) ---
//
// Overworld Encounters v1.0.9 keeps 12 spawn slots at BSS+0x18 (stride 0xF8):
//   +0x00 actor (MMDL*), +0x04 encounter zone, +0x08 x, +0x0A layer, +0x0C z,
//   +0x0E sprite id (0 = free), +0x10 species, +0x16 spawn tile behavior, +0x1C PokePara.
// Each slot has a 0x14-byte movement record at BSS+0xBC0:
//   +0x00 despawn frame, +0x04 next wander frame, +0x08/+0x0A wander home x/z,
//   +0x0C/+0x0E step target x/z, +0x11 stepping flag.
// BSS+0xBB8 counts field ticks (one per 2 vsync). Directions: 0 up, 1 down, 2 left, 3 right.
//
// Bold enough spawns (see ow_slot_sight) notice a nearby player standing on their
// terrain, chase them while staying on that terrain, and start the battle once they stand
// next to the player or the player's follower. Chasers cover a tile every 12 vsync: faster
// than walking (16), slower than running (8). The original bump check (patched to call
// c_hook_ow_bump_check) accepts these pounces.

#define OW_SLOT_COUNT            12u
#define OW_SLOT_BASE             (BB2_OW_BSS_BASE + 0x18u)
#define OW_SLOT_STRIDE           0xF8u
#define OW_MOVE_BASE             (BB2_OW_BSS_BASE + 0xBC0u)
#define OW_MOVE_STRIDE           0x14u
#define OW_FRAME_PTR             ((volatile uint32_t*)(BB2_OW_BSS_BASE + 0xBB8u))

#define OW_AGGRO_GIVE_UP         3      // extra tiles beyond sight before a chaser loses interest
#define OW_AGGRO_NOTICE_TICKS    8u     // pause after first spotting the player
#define OW_AGGRO_WALK_KIND       16u    // walk acmd speed: 8 = 32 vsync/tile, 12 = 16 (walk), 16 = 8 (run)
#define OW_AGGRO_STEP_TICKS      6u     // ticks between chase step starts (12 vsync per tile)
#define OW_AGGRO_COOLDOWN        180u   // field ticks after a pounce before another

typedef uint32_t (*fn_u32_ptr_ptr_u32)(void*, void*, uint32_t);
typedef uint32_t (*fn_u32_ptr_4u32)(void*, uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*fn_u32_3u32_ptr)(uint32_t, uint32_t, uint32_t, void*);

#define B2_OV36_GetPlayer               ((fn_ptr_ptr)0x021804F1u)
#define B2_OV36_GetMMDLSys              ((fn_ptr_ptr)0x02180525u)
#define B2_Player_GetMMDL               ((fn_ptr_ptr)0x0219A6A1u)
#define B2_MMDLSYS_SearchGridPos        ((fn_u32_ptr_4u32)0x021A278Du)
#define B2_Map_GetAttr                  ((fn_u32_2ptr)0x021A29D1u)
#define B2_MapAttr_GetBehavior          ((fn_u32_2u32)0x021A1B15u)
#define B2_Field_GetEncountZone         ((fn_u32_3ptr)0x0215E8C9u)
#define B2_MMDL_CanSetAcmd              ((fn_u32_ptr)0x02166E45u)
#define B2_MMDL_SetAcmd                 ((fn_void_ptr_u32)0x02166E89u)
#define B2_Acmd_WalkCode                ((fn_u32_2u32)0x0218EFBDu)
// GameData party getter (stub at 0x0201735C jumps to the Collection's handler); same as capture_swap.c.
#define OW_GameData_GetParty            ((fn_ptr_ptr)0x0201735Du)

#define BB2_OW_GET_SLOT_ACTOR_FN        ((fn_u32_ptr_ptr_u32)(BB2_OW_AL6_BASE + 0x0820u + 1u))
#define BB2_OW_MAP_CTX_INIT_FN          ((fn_void_3ptr)(BB2_OW_AL6_BASE + 0x0C3Cu + 1u))
#define BB2_OW_SPACING_FN               ((fn_u32_3u32_ptr)(BB2_OW_AL6_BASE + 0x0C90u + 1u))

static uint16_t s_ow_aggro_cooldown;
static uint16_t s_ow_aggro_chasing;               // bit per slot
static uint8_t  s_ow_aggro_wait[OW_SLOT_COUNT];   // ticks until next chase step

static inline int32_t ow_abs(int32_t v) { return v < 0 ? -v : v; }

static inline uint8_t* ow_slot(uint32_t i) { return (uint8_t*)(OW_SLOT_BASE + i * OW_SLOT_STRIDE); }
static inline uint8_t* ow_move(uint32_t i) { return (uint8_t*)(OW_MOVE_BASE + i * OW_MOVE_STRIDE); }

// Temperament (tools/ow_temperament.py -> src/ow_temperament.h) decides whether a spawn
// chases, scaled by how its level compares with the player's lead:
//   tier            sight   chases when wild level >= lead level - margin
//   1 territorial   3       margin 3
//   2 aggressive    4       margin 7
//   3 ferocious     5       margin 15
// Tier 0 (calm) never chases.
static const uint8_t s_ow_tier_sight[4]  = { 0u, 3u, 4u, 5u };
static const uint8_t s_ow_tier_margin[4] = { 0u, 3u, 7u, 15u };

// Level of the first party member that can battle (not an Egg, not fainted); 0 if none.
static uint32_t ow_lead_level(void* gameSys) {
    void* gd = B2_GameSys_GetGameData(gameSys);
    void* party = gd ? OW_GameData_GetParty(gd) : (void*)0;
    if (!party) return 0u;
    uint32_t n = B2_PokeParty_GetPkmCount(party);
    for (uint32_t k = 0u; k < n; ++k) {
        void* mon = B2_PokeParty_GetPkm(party, k);
        if (!mon || B2_PokePara_GetParam(mon, 0x4Cu, 0u) != 0u) continue;   // Egg
        if (B2_PokePara_GetParam(mon, 0xA0u, 0u) == 0u) continue;          // fainted
        return B2_PokePara_GetParam(mon, 0x9Eu, 0u);
    }
    return 0u;
}

// Sight range (Chebyshev tiles) if this spawn is bold enough to chase the player's lead,
// else 0.
static uint32_t ow_slot_sight(const uint8_t* slot, uint32_t leadLevel) {
    uint32_t tier = ow_species_temperament(*(const uint16_t*)(slot + 0x10u));
    if (tier == 0u) return 0u;
    uint32_t wildLevel = *(const uint16_t*)(slot + 0x14u);
    if (wildLevel + s_ow_tier_margin[tier] < leadLevel) return 0u;
    return s_ow_tier_sight[tier];
}

// Can the encounter in `slot` stand on grid tile (x, z)? Mirrors the wander checks in the
// original tick so chasers stay on their own terrain and encounter zone.
static uint32_t ow_tile_ok(uint8_t* slot, const uint8_t* actor, void* mmdlSys, const uint32_t* ctx,
                           void* playerMmdl, int32_t x, int32_t z) {
    int32_t layer = *(const int16_t*)(slot + 0x0Au);
    if (BB2_OW_SPACING_FN((uint32_t)x, (uint32_t)layer, (uint32_t)z, slot) < 1u) return 0u;
    if (B2_MMDLSYS_SearchGridPos(mmdlSys, (uint32_t)x, (uint32_t)layer, (uint32_t)z, 1u) != 0u) return 0u;

    uint32_t vec[3];
    vec[0] = *(const uint32_t*)(actor + 0x44u) + ((uint32_t)(x - *(const int16_t*)(actor + 0x3Cu)) << 16);
    vec[1] = *(const uint32_t*)(actor + 0x48u);
    vec[2] = *(const uint32_t*)(actor + 0x4Cu) + ((uint32_t)(z - *(const int16_t*)(actor + 0x40u)) << 16);
    uint32_t attr = B2_Map_GetAttr((void*)ctx[0], vec);
    if ((attr & 0x00010000u) != 0u) return 0u;
    if (B2_MapAttr_GetBehavior(attr, 0u) != *(const uint16_t*)(slot + 0x16u)) return 0u;

    uint32_t zone[16];
    if (B2_Field_GetEncountZone(playerMmdl, vec, zone) == 0u) return 0u;
    return zone[0] == *(const uint32_t*)(slot + 0x04u) ? 1u : 0u;
}

// The Following Pokémon (or a story partner) is the MMDL allocated right after the player
// (MMDL stride 0x100) with status bit 15 set, standing on a tile next to the player.
// Chasers treat touching it as touching the player, so the follower is never a shield.
static const uint8_t* ow_follower(const uint8_t* pm) {
    const uint8_t* f = pm + 0x100u;
    if ((*(const uint32_t*)f & 0x8000u) == 0u) return (const uint8_t*)0;
    if (*(const uint16_t*)(f + 0x3Eu) != *(const uint16_t*)(pm + 0x3Eu)) return (const uint8_t*)0;
    int32_t d = ow_abs((int32_t)*(const int16_t*)(f + 0x3Cu) - *(const int16_t*)(pm + 0x3Cu)) +
                ow_abs((int32_t)*(const int16_t*)(f + 0x40u) - *(const int16_t*)(pm + 0x40u));
    return d == 1 ? f : (const uint8_t*)0;
}

// Manhattan distance from grid (x, z) to an MMDL's grid tile.
static inline int32_t ow_grid_dist(int32_t x, int32_t z, const uint8_t* m) {
    return ow_abs(x - *(const int16_t*)(m + 0x3Cu)) + ow_abs(z - *(const int16_t*)(m + 0x40u));
}

// Breadth-first search over the chaser's terrain (a 15x15 window centred on it) for the
// shortest route to any tile next to the player or their follower. Returns the first
// direction to step (0 up, 1 down, 2 left, 3 right) or 0xFF when no route exists.
#define OW_PATH_R    7
#define OW_PATH_W    (2 * OW_PATH_R + 1)
#define OW_PATH_N    (OW_PATH_W * 16)          // rows use a 16-wide stride (no divide)

static uint32_t ow_path_dir(uint8_t* slot, const uint8_t* actor, void* mmdlSys, const uint32_t* ctx,
                            const uint8_t* pm, const uint8_t* follower) {
    static const int8_t kDx[4] = { 0, 0, -1, 1 };
    static const int8_t kDz[4] = { -1, 1, 0, 0 };
    volatile uint8_t seen[OW_PATH_N];    // volatile: keep clang from emitting memset
    uint8_t first[OW_PATH_N];
    uint8_t queue[OW_PATH_N];
    for (uint32_t k = 0u; k < OW_PATH_N; ++k) seen[k] = 0u;

    int32_t ox = *(const int16_t*)(actor + 0x3Cu) - OW_PATH_R;
    int32_t oz = *(const int16_t*)(actor + 0x40u) - OW_PATH_R;
    uint32_t start = (OW_PATH_R << 4) | OW_PATH_R;
    uint32_t head = 0u, tail = 0u;
    seen[start] = 1u;
    queue[tail++] = (uint8_t)start;

    while (head < tail) {
        uint32_t cur = queue[head++];
        int32_t cx = (int32_t)(cur & 15u), cz = (int32_t)(cur >> 4);
        for (uint32_t d = 0u; d < 4u; ++d) {
            int32_t nx = cx + kDx[d], nz = cz + kDz[d];
            if (nx < 0 || nz < 0 || nx >= OW_PATH_W || nz >= OW_PATH_W) continue;
            uint32_t idx = ((uint32_t)nz << 4) | (uint32_t)nx;
            if (seen[idx]) continue;
            seen[idx] = 1u;
            int32_t gx = ox + nx, gz = oz + nz;
            if (!ow_tile_ok(slot, actor, mmdlSys, ctx, (void*)pm, gx, gz)) continue;
            first[idx] = (cur == start) ? (uint8_t)d : first[cur];
            if (ow_grid_dist(gx, gz, pm) == 1 || (follower && ow_grid_dist(gx, gz, follower) == 1)) {
                return first[idx];
            }
            queue[tail++] = (uint8_t)idx;
        }
    }
    return 0xFFu;
}

// Terrain behavior under the player's current grid tile (the tile it is stepping onto).
static uint32_t ow_player_behavior(const uint32_t* ctx, const uint8_t* pm) {
    uint32_t vec[3];
    vec[0] = ((uint32_t)(int32_t)*(const int16_t*)(pm + 0x3Cu) << 16) + 0x8000u;
    vec[1] = *(const uint32_t*)(pm + 0x48u);
    vec[2] = ((uint32_t)(int32_t)*(const int16_t*)(pm + 0x40u) << 16) + 0x8000u;
    return B2_MapAttr_GetBehavior(B2_Map_GetAttr((void*)ctx[0], vec), 0u);
}

// `gameSys` is the GameSystem; `fieldMap` is the FIELDMAP the OW tick's 0x0218xxxx getters take.
static void ow_aggro_tick(uint32_t gameSys, uint32_t fieldMap) {
    if (s_ow_aggro_cooldown != 0u) s_ow_aggro_cooldown--;
    if (*(volatile uint32_t*)BB2_OW_BSS_BASE != fieldMap) return;

    void* actorSys = B2_OV36_GetActorSystem((void*)fieldMap);
    void* player = B2_OV36_GetPlayer((void*)fieldMap);
    if (!actorSys || !player) return;
    uint8_t* pm = (uint8_t*)B2_Player_GetMMDL(player);
    if (!pm) return;
    void* mmdlSys = B2_OV36_GetMMDLSys((void*)fieldMap);
    int32_t px = *(const int16_t*)(pm + 0x3Cu);
    uint16_t py = *(const uint16_t*)(pm + 0x3Eu);
    int32_t pz = *(const int16_t*)(pm + 0x40u);
    uint32_t frame = *OW_FRAME_PTR;

    // Aggression only applies while the player stands on a chaser's own terrain (its grass,
    // water, ...). Stepping off it makes every chaser lose interest.
    uint32_t ctx[5];
    BB2_OW_MAP_CTX_INIT_FN(ctx, (void*)fieldMap, pm);
    if (ctx[0] == 0u) return;
    uint32_t playerBehavior = ow_player_behavior(ctx, pm);
    uint32_t leadLevel = ow_lead_level((void*)gameSys);
    const uint8_t* follower = ow_follower(pm);

    for (uint32_t i = 0u; i < OW_SLOT_COUNT; ++i) {
        uint8_t* slot = ow_slot(i);
        uint8_t* mv = ow_move(i);
        uint16_t bit = (uint16_t)(1u << i);
        if (s_ow_aggro_wait[i] != 0u) s_ow_aggro_wait[i]--;

        uint32_t sight = *(const uint16_t*)(slot + 0x0Eu) != 0u ? ow_slot_sight(slot, leadLevel) : 0u;
        if (sight == 0u) {
            s_ow_aggro_chasing &= (uint16_t)~bit;
            continue;
        }
        void* actor = (void*)BB2_OW_GET_SLOT_ACTOR_FN(actorSys, slot, i);
        if (!actor) {
            s_ow_aggro_chasing &= (uint16_t)~bit;
            continue;
        }

        int32_t mx = *(const int16_t*)((const uint8_t*)actor + 0x3Cu);
        int32_t mz = *(const int16_t*)((const uint8_t*)actor + 0x40u);
        int32_t dx = px - mx;
        int32_t dz = pz - mz;
        int32_t adx = ow_abs(dx), adz = ow_abs(dz);
        int32_t range = (int32_t)sight + ((s_ow_aggro_chasing & bit) ? OW_AGGRO_GIVE_UP : 0);
        if (*(const uint16_t*)((const uint8_t*)actor + 0x3Eu) != py || adx > range || adz > range ||
            playerBehavior != *(const uint16_t*)(slot + 0x16u)) {
            s_ow_aggro_chasing &= (uint16_t)~bit;
            continue;
        }

        // Keep chasers from despawning or wandering off mid-chase.
        if ((int32_t)(*(uint32_t*)(mv + 0x00u) - frame) < 120) *(uint32_t*)(mv + 0x00u) = frame + 120u;
        *(uint32_t*)(mv + 0x04u) = frame + 60u;

        if ((s_ow_aggro_chasing & bit) == 0u) {
            s_ow_aggro_chasing |= bit;
            s_ow_aggro_wait[i] = (uint8_t)OW_AGGRO_NOTICE_TICKS;
            continue;
        }
        // Next to the player or their follower: the bump check pounces.
        if (adx + adz <= 1 || (follower && ow_grid_dist(mx, mz, follower) <= 1)) continue;
        if (s_ow_aggro_wait[i] != 0u || B2_MMDL_CanSetAcmd(actor) == 0u) continue;

        if (ctx[3] == 0u || ctx[4] == 0u) return;

        uint32_t dir = ow_path_dir(slot, (const uint8_t*)actor, mmdlSys, ctx, pm, follower);
        if (dir == 0xFFu) {           // cut off for now: look again after a short pause
            s_ow_aggro_wait[i] = (uint8_t)OW_AGGRO_STEP_TICKS;
            continue;
        }
        int32_t nx = mx + ((dir == 2u) ? -1 : (dir == 3u) ? 1 : 0);
        int32_t nz = mz + ((dir == 0u) ? -1 : (dir == 1u) ? 1 : 0);

        mv[0x11u] = 1u;
        *(int16_t*)(mv + 0x08u) = (int16_t)nx;   // drag the wander home along
        *(int16_t*)(mv + 0x0Au) = (int16_t)nz;
        *(int16_t*)(mv + 0x0Cu) = (int16_t)nx;
        *(int16_t*)(mv + 0x0Eu) = (int16_t)nz;
        B2_MMDL_SetAcmd(actor, B2_Acmd_WalkCode(dir, OW_AGGRO_WALK_KIND));
        s_ow_aggro_wait[i] = (uint8_t)OW_AGGRO_STEP_TICKS;
    }
}

// Replaces the original "player bumped into this encounter" test inside the OW tick.
// `frame` is the tick's stack frame: +0x54 player MMDL, +0x58 FIELDMAP, +0x60 bump flag,
// +0x68/+0x6C/+0x70 player front tile z/layer/x.
__attribute__((used))
uint32_t c_hook_ow_bump_check(uint8_t* slot, const uint8_t* frame) {
    if (*(const uint32_t*)(frame + 0x60u) != 0u &&
        *(const uint16_t*)(slot + 0x08u) == *(const uint16_t*)(frame + 0x70u) &&
        *(const uint16_t*)(slot + 0x0Au) == *(const uint16_t*)(frame + 0x6Cu) &&
        *(const uint16_t*)(slot + 0x0Cu) == *(const uint16_t*)(frame + 0x68u)) {
        return 1u;
    }

    if (s_ow_aggro_cooldown != 0u) return 0u;
    uint32_t i = 0u;
    while (i < OW_SLOT_COUNT && ow_slot(i) != slot) ++i;
    if (i >= OW_SLOT_COUNT) return 0u;
    if ((s_ow_aggro_chasing & (1u << i)) == 0u || s_ow_aggro_wait[i] != 0u) return 0u;
    if (ow_move(i)[0x11u] != 0u) return 0u;

    const uint8_t* pm = *(const uint8_t* const*)(frame + 0x54u);
    void* actor = *(void* const*)slot;
    if (!pm || !actor || B2_MMDL_CanSetAcmd(actor) == 0u) return 0u;
    if (*(const uint16_t*)(slot + 0x0Au) != *(const uint16_t*)(pm + 0x3Eu)) return 0u;
    int32_t sx = *(const int16_t*)(slot + 0x08u), sz = *(const int16_t*)(slot + 0x0Cu);
    const uint8_t* follower = ow_follower(pm);
    if (ow_grid_dist(sx, sz, pm) != 1 && (!follower || ow_grid_dist(sx, sz, follower) != 1)) return 0u;

    // The player may have just stepped out of the grass since the last chase update.
    uint32_t ctx[5];
    BB2_OW_MAP_CTX_INIT_FN(ctx, *(void* const*)(frame + 0x58u), (void*)pm);
    if (ctx[0] == 0u || ow_player_behavior(ctx, pm) != *(const uint16_t*)(slot + 0x16u)) return 0u;

    s_ow_aggro_cooldown = (uint16_t)OW_AGGRO_COOLDOWN;
    s_ow_aggro_chasing = 0u;
    return 1u;
}

// --- 1b. Overworld Encounters Settings Toggle Runtime Gates (OV 36) ---

__attribute__((used))
uint32_t c_hook_ow_field_tick(uint32_t a0, uint32_t a1, uint32_t a2) {
    if (is_ow_encounters_enabled()) {
        uint32_t ev = BB2_OW_FIELD_TICK_FN(a0, a1, a2);
        if (ev == 0u) ow_aggro_tick(a1, a2);
        return ev;
    }
    volatile uint32_t* bss_field = (volatile uint32_t*)BB2_OW_BSS_BASE;
    if (*bss_field != 0u) {
        if (*bss_field == a2) {
            void* actorSys = B2_OV36_GetActorSystem((void*)a2);
            for (uint32_t i = 0u; i < 12u; ++i) {
                uint8_t* slot = (uint8_t*)(BB2_OW_BSS_BASE + 0x18u + i * 0xF8u);
                if (*(uint16_t*)(slot + 0x0Eu) != 0u) {
                    BB2_OW_DESPAWN_SLOT_FN(actorSys, slot, i);
                }
            }
        }
        uint32_t* p = (uint32_t*)BB2_OW_BSS_BASE;
        for (uint32_t i = 0u; i < (BB2_OW_BSS_SIZE >> 2); ++i) {
            p[i] = 0u;
        }
    }
    return BB2_OW_ORIG_FIELD_TICK_FN(a0, a1, a2);
}

__attribute__((used))
uint32_t c_hook_ow_wild_encounter(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3, uint32_t a4, uint32_t a5) {
    if (is_ow_encounters_enabled()) {
        return BB2_OW_WILD_ENCOUNTER_FN(a0, a1, a2, a3, a4, a5);
    }
    // Relocated wild-battle target in OW AL6 literal pool -> Collection wild-battle/Nuzlocke hook -> StartWildBattle
    fn_u32_6u32 orig_wild = (fn_u32_6u32)(*BB2_OW_ORIG_WILD_FN_PTR);
    return orig_wild(a0, a1, a2, a3, a4, a5);
}

// --- 2. Overworld Encounter Transient Actor (0xE000..0xEFFF) Save/Load Exclusion ---

__attribute__((used))
void c_hook_actor_save_save(void* system, void* save) {
    // ARM9 0x0200FC06 copies zone +0x0A to +0x10 and model +0x0C to +0x12.
    ((fn_actor_init)0x0200FB5Du)(save);
    uint32_t index = 0u;
    void* actor = (void*)0;
    uint8_t* entry = (uint8_t*)save;
    while (((fn_actor_iter_save)0x0200FDD9u)(system, &actor, &index) == 1u) {
        uint32_t moveFlags = *(const uint32_t*)((const uint8_t*)actor + 4u);
        uint16_t modelId   = *(const uint16_t*)((const uint8_t*)actor + 0x0Cu);
        if ((moveFlags & 0x00100000u) == 0u && (modelId & 0xF000u) != 0xE000u) {
            ((fn_actor_save_one)0x0200FBE5u)(actor, entry);
            entry += 0x50u;
        }
    }
}

__attribute__((used))
void c_hook_actor_save_load(void* system, void* save) {
    uint8_t* entry = (uint8_t*)save;
    for (uint32_t i = 0u; i < 64u; i++, entry += 0x50u) {
        uint32_t flags   = *(const uint32_t*)(entry + 0u);
        uint16_t modelId = *(const uint16_t*)(entry + 0x12u);
        if ((flags & 1u) != 0u && (modelId & 0xF000u) != 0xE000u) {
            void* actor = ((fn_actor_iter_load)0x0200FE11u)(system);
            ((fn_actor_load_one)0x0200FC85u)(actor, entry, system);
        }
    }
    *(uint16_t*)((uint8_t*)system + 6u) = 64u;
}

// --- 3. SELECT Quick Menu (Portable PC, Change Season, Auto Run, Close) ---

__attribute__((used))
void* c_hook_portable_pc_check_select(void* field, void* gameSys, void* arg2, uint32_t moveState) {
    if ((B2_GCTX_HIDGetPressedKeys() & 0x0004u) != 0u &&
        (moveState == 0u || moveState == 3u) &&
        B2_Field_CanOpenMenu() != 0u) {
        uint32_t* subscreen = *(uint32_t**)((uint8_t*)field + 0x24u);
        if (subscreen == (void*)0 || *subscreen != 6u) {
            void* gd = B2_GameSys_GetGameData(gameSys);
            void* party = gd ? B2_GameData_GetParty(gd) : (void*)0;
            if (party && B2_PokeParty_GetPkmCount(party) != 0u) {
                uint32_t heapID = *(uint16_t*)field;
                return B2_OV12_EventScriptCall_Create(gameSys, 10091u, (void*)0, heapID);
            }
        }
    }
    return B2_OV33_FieldEventCheckArea(field, gameSys, arg2);
}

// --- 4. Persistent Season Override (ARM9 @ 0x02034F6C, RTC_GetCurrentSeason) ---

__attribute__((used))
uint32_t c_hook_rtc_get_season(void) {
    uint16_t* p = B2_EventWork_GetWorkPtr((void*)0, BB2_WORK_SEASON_OVERRIDE);
    if (p != (void*)0) {
        uint16_t v = *p;
        if (v >= 1u && v <= 4u) {
            return (uint32_t)(v - 1u);
        }
    }
    uint32_t date[4];
    B2_RTC_GetDate(date);
    return (date[1] - 1u) & 3u;
}

// --- 5. Fake RTC (1 real hour = full 24h in-game day cycle, EventWork 0x5015) ---

static void bb2_get_effective_time(uint32_t* outH, uint32_t* outM, uint32_t* outS) {
    const volatile uint32_t* hw = (const volatile uint32_t*)0x021418E4u;
    uint32_t h = hw[0];
    uint32_t m = hw[1];
    uint32_t s = hw[2];
    if (h >= 24u) h = 0u;
    if (m >= 60u) m = 0u;
    if (s >= 60u) s = 0u;

    uint16_t* mode = B2_EventWork_GetWorkPtr((void*)0, BB2_WORK_DAY_CYCLE);
    if (mode != (void*)0 && *mode == 1u) {
        *outH = h;
        *outM = m;
        *outS = s;
        return;
    }

    // 1 real hour (3600 s) -> 24 in-game hours (86400 s): 150 real s = 1 in-game hour.
    // Exact division-free reciprocals over realSec in [0..3599]:
    //   fh = floor(realSec / 150)  via (realSec * 437) >> 16
    //   fm = floor(remSec / 60)    via (remSec * 34953) >> 21
    uint32_t realSec = m * 60u + s;
    uint32_t fh = (realSec * 437u) >> 16;
    if (fh >= 24u) fh = 23u;
    uint32_t remSec = (realSec - fh * 150u) * 24u;
    uint32_t fm = (remSec * 34953u) >> 21;
    if (fm >= 60u) fm = 59u;
    uint32_t fs = remSec - fm * 60u;
    *outH = fh;
    *outM = fm;
    *outS = fs;
}

__attribute__((used))
void c_hook_rtc_get_time(uint32_t* outTime) {
    if (!outTime) return;
    bb2_get_effective_time(&outTime[0], &outTime[1], &outTime[2]);
}

__attribute__((used))
uint32_t c_hook_rtc_get_time_seconds(void) {
    uint32_t h, m, s;
    bb2_get_effective_time(&h, &m, &s);
    return h * 3600u + m * 60u + s;
}
