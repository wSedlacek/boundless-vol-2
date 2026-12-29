#include "bw2_addrs.h"
#include "gym_field_rules.h"

extern uint32_t bb2_is_unwritten_base_layer(void);

extern void*    B2_GetFieldEffectData_FN(void*);
extern uint32_t B2_ServerControl_AfterSwitchIn_FN(void*);
extern void     B2_BattleServerCommandQueue_PutMessage_FN(void*, uint32_t, uint32_t, uint32_t);
extern void     B2_BattleEvent_CallHandlers_FN(void*, uint32_t);
extern void     B2_BattleEventVar_MulValue_FN(uint32_t, int32_t);
extern uint32_t B2_BattleEventVar_GetValue_FN(uint32_t);
extern void*    B2_GetBattleMon_FN(void*, uint32_t);
extern int32_t  B2_GetBattleMonStat_FN(void*, uint32_t);
extern uint32_t B2_GetTurnFlag_FN(void*, uint32_t);
extern uint32_t B2_CheckCondition_FN(void*, uint32_t);
extern uint32_t B2_PML_MoveGetParam_FN(uint32_t, uint32_t);
extern uint32_t B2_PML_MoveGetFlag_FN(uint32_t, uint32_t);

/* Symmetric Gym & Elite Four Field Effects (NDS ARM5TE counterpart to bb2_battle.c).
 * Vol. I retains the original event handlers. */
extern uint32_t B2_GetMonID_FN(void*);
extern uint32_t B2_GetBattleMonStatus_FN(void*);
extern void *GymPush(void*, unsigned, unsigned);
extern void GymPop(void*, void*);
extern unsigned gym_floating(void*, unsigned);
extern unsigned gym_rewrite(unsigned, int);
#define gym_var B2_BattleEventVar_GetValue_FN
#define gym_mon B2_GetBattleMon_FN
#define gym_stat B2_GetBattleMonStat_FN
#define gym_contact(move) B2_PML_MoveGetFlag_FN(move, 0)
#define gym_status B2_GetBattleMonStatus_FN
#define gym_scale B2_BattleEventVar_MulValue_FN

/* OV167 BattleHandler work layouts, including the four-byte header. */
static void gym_heal(void *flow, unsigned id, unsigned shift) {
    void *mon = gym_mon(flow, id);
    unsigned hp = gym_stat(mon, 13), max = gym_stat(mon, 14);
    if (!hp || hp == max) return;
    uint8_t *p = GymPush(flow, 5, id);
    if (!p) return;
    *(uint16_t *)(p + 4) = (max >> shift) ? (max >> shift) : 1;
    p[6] = id;
    GymPop(flow, p);
}

static void gym_raise(void *flow, unsigned id, unsigned stat) {
    uint8_t *p = GymPush(flow, 14, id);
    if (!p) return;
    *(uint32_t *)(p + 4) = stat;
    p[12] = p[15] = 1;
    p[16] = id;
    GymPop(flow, p);
}

static void gym_cure(void *flow, unsigned id, unsigned status) {
    uint8_t *p = GymPush(flow, 11, id);
    if (!p) return;
    *(uint32_t *)(p + 4) = status;
    p[8] = id;
    p[20] = 1;
    GymPop(flow, p);
}
#include "gym_field_events.h"
static uint8_t gymRule;

__attribute__((used))
void Hook_GymField_Event(void *flow, unsigned event) {
    B2_BattleEvent_CallHandlers_FN(flow, event);
    if (gymRule) gym_event(flow, gymRule, event);
}

uint8_t nds_gym_field_rule_for_mainmod(void* mainMod) {
    if (mainMod == (void*)0 || !bb2_is_unwritten_base_layer()) {
        return GFR_NONE;
    }
    const uint8_t* setup = *(const uint8_t* const*)mainMod;
    if (setup == (const uint8_t*)0) {
        return GFR_NONE;
    }
    /* setup->battleType (+0x00) == 1 (trainer) and setup->fieldSituation.commMode (+0x20) == 0 */
    if (*(const uint32_t*)setup != 1u || setup[0x20u] != 0u) {
        return GFR_NONE;
    }
    const uint32_t* tr1 = *(const uint32_t* const*)(setup + 0x4Cu);
    const uint32_t* tr3 = *(const uint32_t* const*)(setup + 0x54u);
    uint16_t t1 = (tr1 != (const uint32_t*)0) ? (uint16_t)(*tr1) : 0u;
    uint16_t t3 = (tr3 != (const uint32_t*)0) ? (uint16_t)(*tr3) : 0u;
    return gfr_for_battle(*(const uint16_t *)(setup + 0x12), t1, t3);
}

static uint32_t nds_gym_field_eval_rule(uint8_t rule, void* atk, void* def,
                                        uint16_t moveId, uint8_t moveType) {
    if (!gfr_rule_is_damage(rule) || moveId == 0u) {
        return GFR_RATIO_ONE;
    }
    GymFieldMoveCtx ctx = {0};
    ctx.move_id       = moveId;
    ctx.move_type     = moveType;
    ctx.move_acc      = (uint8_t)B2_PML_MoveGetParam_FN(moveId, 4u /* ACCURACY */);
    ctx.move_priority = (int8_t)B2_PML_MoveGetParam_FN(moveId, 6u /* PRIORITY */);
    ctx.is_sound      = (uint8_t)gfr_is_sound_move(moveId, (uint8_t)(B2_PML_MoveGetFlag_FN(moveId, 8u) != 0u));
    ctx.is_contact    = (uint8_t)(B2_PML_MoveGetFlag_FN(moveId, 0u) != 0u);
    ctx.is_punch      = (uint8_t)(B2_PML_MoveGetFlag_FN(moveId, 7u) != 0u);
    ctx.def_speed_stage = 6u;
    if (atk != (void*)0) {
        ctx.atk_hp          = (uint16_t)B2_GetBattleMonStat_FN(atk, 0x0Du /* HP */);
        ctx.atk_max_hp      = (uint16_t)B2_GetBattleMonStat_FN(atk, 0x0Eu /* MAX_HP */);
        ctx.atk_took_damage = (uint8_t)(B2_GetTurnFlag_FN(atk, 2u) != 0u);
    }
    if (def != (void*)0) {
        ctx.def_hp          = (uint16_t)B2_GetBattleMonStat_FN(def, 0x0Du /* HP */);
        ctx.def_max_hp      = (uint16_t)B2_GetBattleMonStat_FN(def, 0x0Eu /* MAX_HP */);
        ctx.def_speed_stage = (uint8_t)B2_GetBattleMonStat_FN(def, 5u /* SPEED_STAGE */);
        ctx.def_poisoned    = (uint8_t)(B2_CheckCondition_FN(def, 5u /* POISON */) != 0u);
        for (uint32_t st = 1u; st <= 7u; st++) {
            if (B2_GetBattleMonStat_FN(def, st) > 6) {
                ctx.def_has_boost = 1u;
                break;
            }
        }
    }
    if (atk && def && rule == GFR_ROLLING_MOMENTUM)
        return gym_ratio(rule, B2_GetMonID_FN(atk), B2_GetMonID_FN(def), moveId, moveType, 0);
    return gfr_damage_ratio(rule, &ctx);
}

uint32_t nds_gym_field_eval_ratio(void* mainMod, void* atk, void* def,
                                  uint16_t moveId, uint8_t moveType) {
    uint8_t rule = nds_gym_field_rule_for_mainmod(mainMod);
    return nds_gym_field_eval_rule(rule, atk, def, moveId, moveType);
}

/* OV167 @ 0x0219F59A inside BattleServerFlow_StartBattle: inject opening weather (0xFF permanent). */
__attribute__((used))
void* Hook_GymField_GetFieldEffect(void* mainMod) {
    uint8_t* fs = (uint8_t*)B2_GetFieldEffectData_FN(mainMod);
    gym_reset();
    gymRule = nds_gym_field_rule_for_mainmod(mainMod);
    if (fs != (uint8_t*)0) {
        uint8_t rule = gymRule;
        uint8_t w = gfr_opening_weather(rule);
        if (w != 0u) {
            fs[8u] = w;
        }
    }
    return fs;
}

/* OV167 @ 0x0219F648 inside BattleServerFlow_StartBattle: announce damage field banner after switch-in. */
__attribute__((used))
uint32_t Hook_GymField_AfterSwitchIn(void* flow) {
    uint32_t res = B2_ServerControl_AfterSwitchIn_FN(flow);
    void* mainMod = *(void* const*)((const uint8_t*)flow + 4u);
    uint8_t rule = nds_gym_field_rule_for_mainmod(mainMod);
    gym.opening = 0;
    uint16_t msgId = gfr_start_msg_id(rule);
    if (msgId != 0u) {
        void* queue = *(void* const*)((const uint8_t*)flow + 12u);
        B2_BattleServerCommandQueue_PutMessage_FN(queue, 90u /* SC_MESSAGE_STD */, msgId, 0xFFFF0000u);
        return 1u;
    }
    return res;
}

/* OV167 @ 0x021A5ABA inside ServerEvent_CalculationDamage: apply field multiplier via MulValue. */
__attribute__((used))
void Hook_GymField_CalcDamage(void* flow, uint32_t event) {
    B2_BattleEvent_CallHandlers_FN(flow, event);
    void* mainMod = *(void* const*)((const uint8_t*)flow + 4u);
    uint8_t rule = nds_gym_field_rule_for_mainmod(mainMod);
    if (!gfr_rule_is_damage(rule)) {
        return;
    }
    uint32_t atkId    = B2_BattleEventVar_GetValue_FN(3u /* ATTACKER */);
    uint32_t defId    = B2_BattleEventVar_GetValue_FN(4u /* DEFENDER */);
    uint16_t moveId   = (uint16_t)B2_BattleEventVar_GetValue_FN(0x12u /* MOVE */);
    uint8_t  moveType = (uint8_t)B2_BattleEventVar_GetValue_FN(0x16u /* MOVE_TYPE */);
    void* atk = (atkId < 24u) ? B2_GetBattleMon_FN(flow, atkId) : (void*)0;
    void* def = (defId < 24u) ? B2_GetBattleMon_FN(flow, defId) : (void*)0;
    uint32_t ratio = nds_gym_field_eval_rule(rule, atk, def, moveId, moveType);
    if (ratio != GFR_RATIO_ONE) {
        B2_BattleEventVar_MulValue_FN(0x35u /* RATIO */, (int32_t)ratio);
    }
}

/* Definitive Moves owns the inner StatChangeApplied event dispatch. */
extern void GymStatApplied(void*, unsigned, void*, unsigned, int);
__attribute__((used))
void Hook_GymField_Stat(void *flow, unsigned source, void *mon, unsigned stat, int change) {
    GymStatApplied(flow, source, mon, stat, change);
    if (gymRule == GFR_FIRST_LESSON) gym_boost(flow, gymRule, B2_GetMonID_FN(mon), change);
}
