#include "bw2_addrs.h"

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

// --- 1. Overworld Encounters Settings Toggle Runtime Gates (OV 36) ---

__attribute__((used))
uint32_t c_hook_ow_field_tick(uint32_t a0, uint32_t a1, uint32_t a2) {
    if (is_ow_encounters_enabled()) {
        return BB2_OW_FIELD_TICK_FN(a0, a1, a2);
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
