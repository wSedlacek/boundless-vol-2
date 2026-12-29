#include "bw2_addrs.h"
#include "trainer_rematch.h"
#include "pc_battle_bgs.h"

// ============================================================================
// Feature: Talk-to-Rematch Beaten Generic Field Trainers (OV 12),
// Battle Form-Change / Mega Evolution Roar (OV 167/168), and
// PC-Port 3D Battle Stages (OV 36)
// ============================================================================

extern uint32_t c_hook_collection_get_option_flags(void);

typedef struct {
    uint32_t bgId;
    uint32_t terrain;
    uint8_t  weather;
    uint8_t  season;
    uint16_t zoneId;
    uint8_t  hour;
    uint8_t  minute;
} Bb2BattleFieldStatus;

typedef uint32_t (*fn_u32_2ptr_u32)(void*, void*, uint32_t);
typedef void*    (*fn_ptr_void)(void);
typedef void*    (*fn_ptr_2ptr)(void*, void*);
typedef uint32_t (*fn_play_cry)(void*, int, int, int, int, int, int);

// --- 1. Talk-to-Rematch Beaten Generic Field Trainers (OV 12 cmd 0x97) ---

__attribute__((used))
uint32_t c_hook_script_trainer_flag_get(void* vm, void* env) {
    void* gd = ((fn_ptr_ptr)0x02155175u)(env);
    void* ew = ((fn_ptr_ptr)0x02017395u)(gd);
    uint16_t trainer_id = (uint16_t)((fn_u32_2ptr)0x02154911u)(vm, env);
    uint16_t* result = (uint16_t*)((fn_ptr_2ptr)0x021548E9u)(vm, env);
    uint32_t flag = ((fn_u32_ptr_u32)0x02155039u)(ew, (uint32_t)trainer_id);
    if (flag != 0u) {
        void* work = ((fn_ptr_ptr)0x02155185u)(env);
        uint16_t script_id = work ? (uint16_t)((fn_u32_ptr)0x02153EDDu)(work) : 0u;
        if (script_id >= 3000u && script_id < 7000u) {
            uint32_t heals = ((fn_u32_2u32)0x020304E1u)((uint32_t)trainer_id, 9u);
            uint32_t reward = ((fn_u32_2u32)0x020304E1u)((uint32_t)trainer_id, 11u);
            if (bb2_trainer_rematch_eligible(script_id, trainer_id, heals, reward)) {
                flag = 0u;
            }
        }
    }
    *result = (uint16_t)flag;
    return 0u;
}

// --- 2. Battle Form-Change / Mega Evolution Roar (OV 167 SC_CHANGE_FORM) ---

__attribute__((used))
uint32_t c_hook_battle_sc_change_form(void* client, int32_t* seq, const uint32_t* args) {
    uint32_t ret = ((fn_u32_3ptr)0x022216E1u)(client, seq, (void*)args);
    if (ret != 0u && ((fn_u32_ptr)0x021B1991u)(client) == 0u) {
        void* main_mod = *(void**)client;
        void* pkm_con = *(void**)((uint8_t*)client + 4u);
        uint32_t bpos = ((fn_u32_2ptr_u32)0x0219C5F9u)(main_mod, pkm_con, args[0] & 0xFFu);
        uint32_t vpos = ((fn_u32_ptr_u32)0x0219C6DDu)(main_mod, bpos);
        void* mcss = ((fn_ptr_void)0x021E006Du)();
        if (mcss) {
            ((fn_play_cry)0x021E7FB9u)(mcss, (int)vpos, 0, 127, 0, 0, 0);
        }
    }
    return ret;
}

// --- 3. PC-Port 3D Battle Stages (OV 36 zone & trainer selectors) ---

__attribute__((used))
uint32_t c_pc_battle_scene_zone(void* data, Bb2BattleFieldStatus* status) {
    if (status && (c_hook_collection_get_option_flags() & (1u << 11)) == 0u) {
        int bg = bb2_pc_zone_battle_bg(status->zoneId);
        if (bg >= 0) {
            status->bgId = (uint32_t)bg;
        }
    }
    return B2_GameData_GetSeason((uint32_t)data);
}

__attribute__((used, naked))
void Hook_PcBattleSceneZone(void) {
    __asm__("movs r1, r5\n b c_pc_battle_scene_zone");
}

__attribute__((used))
uint32_t c_pc_battle_scene_trainer(uint32_t cls, uint32_t bg, Bb2BattleFieldStatus* status, uint32_t trainer_id) {
    uint32_t res = B2_CheckOverridenTrainerBattleBG(cls, bg);
    if (status) {
        status->bgId = res;
        if ((c_hook_collection_get_option_flags() & (1u << 11)) == 0u) {
            int pc_bg = bb2_pc_trainer_battle_bg(trainer_id);
            if (pc_bg >= 0) {
                status->bgId = (uint32_t)pc_bg;
                res = (uint32_t)pc_bg;
            }
        }
    }
    return res;
}

__attribute__((used, naked))
void Hook_PcBattleSceneTrainer(void) {
    __asm__("add r2, sp, #24\n movs r3, r5\n b c_pc_battle_scene_trainer");
}
