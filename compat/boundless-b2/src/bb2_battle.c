#include "bb2_battle.h"
#include "bb2_battle_moves.h"
#include "bb2_compat.h"
#include "bb2_ext_save.h"
#include "bb2_mega.h"
#include "bb2_pml.h"

#include "battle/battle_action.h"
#include "battle/battle_event.h"
#include "battle/battle_field.h"
#include "battle/battle_handler.h"
#include "battle/battle_main.h"
#include "battle/battle_pokemon_param.h"
#include "battle/battle_tables.h"
#include "battle/client/client.h"
#include "battle/handler/handler_ability_handlers.h"
#include "battle/handler/handler_common.h"
#include "battle/record/record_battle_pokemon_set.h"
#include "battle/server/server_calculation.h"
#include "battle/server/server_command.h"
#include "battle/server/server_flow.h"
#include "battle/server/server_flow_sub.h"
#include "battle/view/view_core.h"
#include "constants/abilities.h"
#include "constants/arc.h"
#include "constants/battle.h"
#include "constants/items.h"
#include "constants/moves.h"
#include "constants/pokemon.h"
#include "constants/types.h"
#include "gfl/archive/archive_arc_tool.h"
#include "nitro/mi.h"
#include "pml/pml_item.h"
#include "pml/pml_move_tool.h"
#include "pml/pml_pokemon_party.h"
#include "pml/pml_pokemon_personal.h"
#include "system/game/game_data.h"
#include "system/game/game_event_work.h"
#include "system/game/game_system.h"
#include "system/save_data/save_data_save_control.h"
#include "system/ui/ui_key_info.h"
#include "difficulty_picker.h"
#include "gym_field_rules.h"

#define gym_var BattleEventVar_GetValue
#define gym_mon GetBattleMon
#define gym_stat GetBattleMonStat
#define gym_contact(move) getMoveFlag(move, MOVE_FLAG_CONTACT)
#define gym_status GetBattleMonStatus
#define gym_scale BattleEventVar_MulValue
#define gym_rewrite BattleEventVar_RewriteValue
#define gym_floating BattleServerFlow_IsFloating

static void gym_heal(void *flow, unsigned id, unsigned shift) {
    BattleMon *mon = GetBattleMon(flow, id);
    if (!mon || !mon->core.hp || mon->core.hp == mon->core.maxHP) return;
    BattleHandlerRecoverHPParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_RECOVER_HP, id);
    if (!p) return;
    p->targetIndex = id;
    p->amount = mon->core.maxHP >> shift;
    if (!p->amount) p->amount = 1;
    BattleHandler_PopWork(flow, p);
}

static void gym_raise(void *flow, unsigned id, unsigned stat) {
    BattleHandlerStatChangeParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_STAT_CHANGE, id);
    if (!p) return;
    p->stat = stat;
    p->change = 1;
    p->count = 1;
    p->monIds[0] = id;
    BattleHandler_PopWork(flow, p);
}

static void gym_cure(void *flow, unsigned id, unsigned status) {
    BattleHandlerCureConditionParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_CURE_CONDITION, id);
    if (!p) return;
    p->condition = status;
    p->count = 1;
    p->monIds[0] = id;
    BattleHandler_PopWork(flow, p);
}

#ifdef GFR_INCLUDE_UNWRITTEN
#define gym_clear clear_side_hazards
static void gym_rocks(void *flow, unsigned id) {
    BattleHandlerAddSideEffectParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_ADD_SIDE_EFFECT, id);
    if (!p) return;
    p->side = GetOpposingSide(GetSideFromMonID(id));
    p->effect = SIDE_CONDITION_STEALTH_ROCK;
    p->cont = MakeConditionPermanent();
    BattleHandler_PopWork(flow, p);
}
#endif
#include "gym_field_events.h"
static uint8_t gymRule;

extern GameSystem *g_GameSystem;

/* ============================================================================
 * Shared Boundless Black 2 Battle State
 * ============================================================================ */

typedef struct {
    BattleServerFlow *flow;
    u32 leavingMask;
    u32 inProgress;
    u32 activeGasMask;
    u32 suppressedMask;
} BB2NeutralizingGasState;

typedef struct {
    u32 weather; /* 0=none, 1=Desolate Land, 2=Primordial Sea, 5=Delta Stream */
    BattleServerFlow *flow;
    u32 transitioning;
    u32 ownerMonId;
} BB2PrimalWeatherState;

typedef struct BB2RuinCtx {
    BattleServerFlow *flow;
    u32 statMonId;
    u32 activeMask;
    u32 immuneMask;
    struct BB2RuinCtx *prev;
} BB2RuinCtx;

typedef struct BB2DamageMoveCtx {
    BattleServerFlow *flow;
    BattleMon *attacker;
    BattleMonSet *targets;
    u16 moveId;
    BattleFlowHitWork *hitWork;
    BOOL isParentalBond;
    u32 protectChipMask;
    BOOL chipPopupShown;
    u32 teraShellMask;
    u32 teraPopupMask;
    u16 initialHp[24];
    struct BB2DamageMoveCtx *prev;
} BB2DamageMoveCtx;

typedef struct BB2SimpleDmgCtx {
    BattleServerFlow *flow;
    BattleMon *mon;
    u16 prevHp;
    BOOL damaged;
    struct BB2SimpleDmgCtx *prev;
} BB2SimpleDmgCtx;

typedef struct {
    u32 protectChipMask;
    BattleServerFlow *flow;
    BattleMon *attacker;
    u16 moveId;
    u32 spikyShieldMask;
    u32 kingsShieldMask;
} BB2ProtectShieldCtx;

typedef struct BB2DancerFrame {
    u16 moveId;
    BOOL succeeded;
    u8 origAttackerId;
    u8 origTargetPos;
    struct BB2DancerFrame *prev;
} BB2DancerFrame;

typedef struct BB2ActiveFightCtx {
    BattleServerFlow *flow;
    u8 monId;
    BOOL weatherPopupShown;
    struct BB2ActiveFightCtx *prev;
} BB2ActiveFightCtx;

static BB2NeutralizingGasState s_ngas;
static BB2PrimalWeatherState s_primal;
static BB2RuinCtx *s_ruinCtx = NULL;
static BB2DamageMoveCtx s_dmgMovePool[4];
static int s_dmgMoveDepth = 0;
static BB2DamageMoveCtx *s_dmgMoveCtx = NULL;
static BB2SimpleDmgCtx *s_simpleDmgCtx = NULL;
static BB2ProtectShieldCtx s_protectCtx;
static BB2DancerFrame *s_dancerFrame = NULL;
static u32 s_dancerSeq = 0;
static BOOL s_inDancer = FALSE;
static BB2ActiveFightCtx *s_activeFightCtx = NULL;
static BattleMon *s_currentMoveInputMon = NULL;

static u32 s_battleBondMask = 0;
static u32 s_powerConstructMask = 0;
static u8 s_zygardeBaseForm[24];
static u32 s_zeroToHeroMask = 0;
static u32 s_disguiseBustedMask = 0;
static u32 s_disguisePendingBreakMask = 0;
static u8 s_faintCount[4];
static u16 s_ballFetch[4];
static u8 s_expShareMsgShown = 0;
static BOOL s_oppSuppress = FALSE;
static u32 s_typeEffOneShot = 0;

/* ============================================================================
 * Lifecycle Resets
 * ============================================================================ */

void bb2_battle_reset_ngas(void) {
    MI_CpuFill8(&s_ngas, 0, sizeof(s_ngas));
}

void bb2_battle_init_state(void) {
    MI_CpuFill8(&s_ngas, 0, sizeof(s_ngas));
    MI_CpuFill8(&s_primal, 0, sizeof(s_primal));
    s_primal.ownerMonId = 24;
    s_ruinCtx = NULL;
    s_dmgMoveDepth = 0;
    s_dmgMoveCtx = NULL;
    s_simpleDmgCtx = NULL;
    MI_CpuFill8(&s_protectCtx, 0, sizeof(s_protectCtx));
    s_dancerFrame = NULL;
    s_dancerSeq = 0;
    s_inDancer = FALSE;
    s_activeFightCtx = NULL;
    s_currentMoveInputMon = NULL;
    s_battleBondMask = 0;
    s_powerConstructMask = 0;
    MI_CpuFill8(s_zygardeBaseForm, 0, sizeof(s_zygardeBaseForm));
    s_zeroToHeroMask = 0;
    s_disguiseBustedMask = 0;
    s_disguisePendingBreakMask = 0;
    MI_CpuFill8(s_faintCount, 0, sizeof(s_faintCount));
    MI_CpuFill8(s_ballFetch, 0, sizeof(s_ballFetch));
    s_expShareMsgShown = 0;
    s_oppSuppress = FALSE;
    s_typeEffOneShot = 0;
    bb2_mega_init_battle();
    gymRule = GFR_NONE;
    bb2_moves_init_battle();
}

void bb2_battle_on_turn_start(void) {
    s_protectCtx.protectChipMask = 0;
    s_protectCtx.spikyShieldMask = 0;
    s_protectCtx.kingsShieldMask = 0;
}

/* ============================================================================
 * Difficulty Gate:
 *   Easy (0):      Level caps OFF; Switch & Trainer Battle Bag ON
 *   Normal (1):    Base hard caps (no Edge EXP) in Vol. I; full-game Edge EXP
 *                  caps in Vol. II; forced Set & Trainer Battle Bag OFF
 *   Challenge (2): Same cap rules as Normal (+1..+4 Vol. II offsets); forced Set
 *                  & Trainer Battle Bag OFF
 * ============================================================================ */

u32 bb2_battle_get_difficulty_mode(void) {
    if (g_GameSystem == NULL) {
        return GAME_DIFFICULTY_NORMAL;
    }
    GameData *gd = GSYS_GetGameData(g_GameSystem);
    if (gd == NULL) {
        return GAME_DIFFICULTY_NORMAL;
    }
    SaveControl *sc = GameData_GetSaveControl(gd);
    if (sc == NULL) {
        return GAME_DIFFICULTY_NORMAL;
    }
    KeyInfoSave *ki = getKeyInfoSaveBlk(sc);
    if (ki == NULL) {
        return GAME_DIFFICULTY_NORMAL;
    }
    return GetGameDifficulty(ki);
}

BOOL bb2_battle_is_easy_difficulty(void) {
    return bb2_battle_get_difficulty_mode() == GAME_DIFFICULTY_EASY;
}

static uint8_t s_bb2NewGameDifficulty = GAME_DIFFICULTY_NORMAL;

void bb2_set_new_game_difficulty(uint8_t difficulty) {
    if (difficulty <= GAME_DIFFICULTY_CHALLENGE) {
        s_bb2NewGameDifficulty = difficulty;
    }
}

uint8_t bb2_get_new_game_difficulty(void) {
    return s_bb2NewGameDifficulty;
}

void bb2_apply_new_game_difficulty(SaveControl *save) {
    if (save == NULL) {
        return;
    }
    KeyInfoSave *ki = getKeyInfoSaveBlk(save);
    if (ki != NULL) {
        SetGameDifficulty(ki, s_bb2NewGameDifficulty);
    }
}

const u16 *bb2_default_memory_link_player_name(void) {
    return kBb2DefaultMemoryLinkName;
}

BOOL bb2_battle_check_event_flag(u16 flagId) {
    SaveControl *sc = SaveControl_GetInstance();
    if (sc == NULL) {
        return FALSE;
    }
    EventWork *ew = getConstDataBlock(sc);
    if (ew == NULL) {
        return FALSE;
    }
    return EventWork_FlagGet(ew, flagId) ? TRUE : FALSE;
}

/* ============================================================================
 * 18x18 Fairy Type Chart + Delta Stream
 * ============================================================================ */

u32 bb2_get_type_effectiveness(u8 atkType, u8 defType) {
    u32 ov = s_typeEffOneShot;
    if (ov != 0 && ov == (0x10000u | ((u32)atkType << 8) | defType)) {
        s_typeEffOneShot = 0;
        return TYPE_EFFECTIVENESS_DOUBLE;
    }
    if (atkType > 17u || defType > 17u) {
        return TYPE_EFFECTIVENESS_NORMAL;
    }
    u8 v = bb2_al4_u8(BB2_AL4_TYPE_CHART + (u32)atkType * 18u + (u32)defType);
    if (v == 0) return TYPE_EFFECTIVENESS_IMMUNE;
    if (v == 2) return TYPE_EFFECTIVENESS_HALF;
    if (v == 8) return TYPE_EFFECTIVENESS_DOUBLE;
    return TYPE_EFFECTIVENESS_NORMAL;
}

u32 bb2_get_type_weaknesses(u8 atkType, u8 *outTypes) {
    if (atkType > 17u || outTypes == NULL) {
        return 0;
    }
    u32 count = 0;
    for (u8 def = 0; def < 18u; def++) {
        u8 v = bb2_al4_u8(BB2_AL4_TYPE_CHART + (u32)atkType * 18u + (u32)def);
        if (v <= 3u) {
            outTypes[count++] = def;
        }
    }
    return count;
}

u32 bb2_check_type_effectiveness(u8 moveType, u8 defType) {
    u32 eff = bb2_get_type_effectiveness(moveType, defType);
    if (s_primal.weather == 5u && s_primal.flow != NULL &&
        defType == TYPE_FLYING && eff == TYPE_EFFECTIVENESS_DOUBLE) {
        BattleEventVar_Push(0x4453);
        BattleEventVar_SetRewriteOnceValue(BATTLE_EVAR_FAIL_FLAG, 0);
        BattleEvent_CallHandlers(s_primal.flow, BATTLE_EVENT_GET_WEATHER);
        s32 suppressed = BattleEventVar_GetValue(BATTLE_EVAR_FAIL_FLAG);
        BattleEventVar_Pop(0x4454);
        if (suppressed == 0) {
            eff = TYPE_EFFECTIVENESS_NORMAL;
        }
    }
    return eff;
}

/* ============================================================================
 * Dynamic Move Type for Battle Move-Select Buttons (ov168/ov169)
 * ============================================================================ */

void bb2_set_current_move_input_mon(BattleMon *mon) {
    s_currentMoveInputMon = mon;
}

BattleMon *bb2_get_current_move_input_mon(void) {
    return s_currentMoveInputMon;
}

static BOOL is_held_item_suppressed(BattleMon *mon) {
    if (mon == NULL) {
        return TRUE;
    }
    if (GetBattleMonStat(mon, BATTLEMON_EFFECTIVE_ABILITY) == ABILITY_KLUTZ) {
        return TRUE;
    }
    if (CheckCondition(mon, CONDITION_EMBARGO)) {
        return TRUE;
    }
    if (IsFieldEffectActive(FIELD_CONDITION_MAGIC_ROOM)) {
        return TRUE;
    }
    return FALSE;
}

u8 bb2_get_dynamic_move_type_for_mon(u16 move, BattleMon *mon) {
    if (mon == NULL) {
        mon = s_currentMoveInputMon;
    }
    if (mon != NULL) {
        if (move == 904u /* Ivy Cudgel */) {
            if (mon->core.species == 1051u /* Ogerpon */) {
                if (mon->form == 1u) return TYPE_WATER;
                if (mon->form == 2u) return TYPE_FIRE;
                if (mon->form == 3u) return TYPE_ROCK;
            }
        } else if (move == 783u /* Aura Wheel */) {
            if (mon->core.species == 890u /* Morpeko */ && mon->form == 1u) {
                return TYPE_DARK;
            }
            return TYPE_ELECTRIC;
        } else if (move == 686u /* Revelation Dance */) {
            return PokemonTypePair_GetType1(GetPokemonType(mon));
        } else if (move == 718u /* Multi-Attack */) {
            if (!is_held_item_suppressed(mon)) {
                u16 held = GetBattleMonHeldItem(mon);
                if (held >= 781u && held <= 797u) {
                    return (u8)bb2_al4_u16(0x02211DDAu + (u32)(held - 781u) * 4u + 2u);
                }
            }
            return TYPE_NORMAL;
        } else if (move == MOVE_JUDGMENT) {
            if (!is_held_item_suppressed(mon)) {
                u16 held = GetBattleMonHeldItem(mon);
                if (held == 798u /* Pixie Plate */) {
                    return BB2_TYPE_FAIRY;
                }
                if (IsArceusPlate(held)) {
                    return (u8)ItemGetParam(held, 0x0C);
                }
            }
            return TYPE_NORMAL;
        }
    }
    return (u8)PML_MoveGetParam(move, MOVE_PARAM_TYPE);
}

/* ============================================================================
 * Neutralizing Gas (256) & Comatose (213)
 * ============================================================================ */

static const u16 s_immuneAbilities[] = {
    121, 161, 176, 197, 208, 209, 210, 211,
    213, 225, 241, 248, 266, 267, 278, 304
};

BOOL bb2_ngas_is_immune_ability(u16 ability) {
    for (u32 i = 0; i < NELEMS(s_immuneAbilities); i++) {
        if (s_immuneAbilities[i] == ability) {
            return TRUE;
        }
    }
    return FALSE;
}

BOOL bb2_is_gastro_acid_blocked_ability(u16 ability) {
    return bb2_ngas_is_immune_ability(ability);
}

static u32 ngas_compute_active_mask(u32 excludeMonId) {
    if (s_ngas.flow == NULL) {
        return 0;
    }
    u32 mask = 0;
    for (u8 id = 0; id < 24; id++) {
        if (id == excludeMonId || (s_ngas.leavingMask & (1u << id))) {
            continue;
        }
        if (BattleServerFlow_GetMonBattlePosition(s_ngas.flow, id) >= BATTLE_POSITION_MAX) {
            continue;
        }
        BattleMon *m = GetBattleMon(s_ngas.flow, id);
        if (m == NULL || m->core.hp == 0 || m->core.transformed) {
            continue;
        }
        if (m->ability == 256u && !CheckCondition(m, CONDITION_GASTRO_ACID)) {
            if (BattleEvent_SeekItem(BATTLE_EVENT_FACTOR_ABILITY, id) != NULL) {
                mask |= (1u << id);
            }
        }
    }
    return mask;
}

BOOL bb2_ngas_is_suppressed(BattleMon *mon) {
    if (mon == NULL || s_ngas.flow == NULL) {
        return FALSE;
    }
    if (mon->ability == 256u) {
        return mon->core.transformed ? TRUE : FALSE;
    }
    if (mon->ability == 0 || bb2_ngas_is_immune_ability(mon->ability)) {
        return FALSE;
    }
    return ngas_compute_active_mask(24u) != 0;
}

BOOL bb2_ngas_check_condition(BattleMon *mon, u32 cond) {
    if (CheckCondition(mon, cond)) {
        return TRUE;
    }
    if (cond == CONDITION_GASTRO_ACID) {
        return bb2_ngas_is_suppressed(mon);
    }
    return FALSE;
}

static void ngas_sync(u32 excludeMonId) {
    if (s_ngas.flow == NULL || s_ngas.inProgress) {
        return;
    }
    s_ngas.inProgress = 1;
    u32 oldActive = s_ngas.activeGasMask;
    u32 newActive = ngas_compute_active_mask(excludeMonId);
    s_ngas.activeGasMask = newActive;

    if (newActive != 0) {
        for (u8 id = 0; id < 24; id++) {
            if (id == excludeMonId || (s_ngas.leavingMask & (1u << id))) {
                continue;
            }
            if (BattleServerFlow_GetMonBattlePosition(s_ngas.flow, id) >= BATTLE_POSITION_MAX) {
                continue;
            }
            BattleMon *m = GetBattleMon(s_ngas.flow, id);
            if (m == NULL || m->core.hp == 0) continue;
            if (m->ability != 0 && m->ability != 256u && !bb2_ngas_is_immune_ability(m->ability)) {
                if (!(s_ngas.suppressedMask & (1u << id))) {
                    s_ngas.suppressedMask |= (1u << id);
                    BattleEventItem *item = BattleEvent_SeekItem(BATTLE_EVENT_FACTOR_ABILITY, id);
                    if (item != NULL && BattleEventItem_GetSubID(item) == ABILITY_ILLUSION) {
                        CommonIllusionBreak(item, s_ngas.flow, id);
                    }
                    if (item != NULL && (BattleEventItem_GetSubID(item) == ABILITY_SLOW_START ||
                                         BattleEventItem_GetSubID(item) == 255u)) {
                        item->work[0] = 0;
                    }
                }
            }
        }
    } else if (oldActive != 0) {
        u32 toReactivate = s_ngas.suppressedMask;
        s_ngas.suppressedMask = 0;
        BattleHandlerMessageParam *msg = BattleHandler_PushWork(s_ngas.flow, BATTLE_HANDLER_MESSAGE, 0);
        if (msg != NULL) {
            BattleHandler_StringSetup(&msg->string, BATTLE_VIEW_STRING_STD, 254);
            BattleHandler_PopWork(s_ngas.flow, msg);
        }
        /* Re-trigger suppressed abilities in descending speed order */
        u8 ids[6];
        u16 spds[6];
        u32 n = 0;
        for (u8 id = 0; id < 24 && n < 6; id++) {
            if (!(toReactivate & (1u << id)) || id == excludeMonId) continue;
            if (BattleServerFlow_GetMonBattlePosition(s_ngas.flow, id) >= BATTLE_POSITION_MAX) continue;
            BattleMon *m = GetBattleMon(s_ngas.flow, id);
            if (m == NULL || m->core.hp == 0) continue;
            ids[n] = id;
            spds[n] = BattleServerFlow_CalculationSpeed(s_ngas.flow, m, FALSE);
            n++;
        }
        for (u32 i = 0; i < n; i++) {
            for (u32 j = i + 1; j < n; j++) {
                if (spds[j] > spds[i]) {
                    u16 ts = spds[i]; spds[i] = spds[j]; spds[j] = ts;
                    u8 ti = ids[i]; ids[i] = ids[j]; ids[j] = ti;
                }
            }
        }
        for (u32 i = 0; i < n; i++) {
            ServerEvent_ChangeAbilityAfter(s_ngas.flow, ids[i]);
        }
    }

    s_ngas.inProgress = 0;
}

void bb2_ngas_on_clear_mon_effects(BattleServerFlow *flow, BattleMon *mon, BOOL isRotation) {
    (void)isRotation;
    if (s_ngas.flow != flow) {
        MI_CpuFill8(&s_ngas, 0, sizeof(s_ngas));
        s_ngas.flow = flow;
    }
    if (mon != NULL && mon->core.monId < 24) {
        s_ngas.leavingMask |= (1u << mon->core.monId);
    }
    ngas_sync(24u);
}

BOOL bb2_comatose_check_condition(BattleMon *mon, u32 cond) {
    if (cond == CONDITION_SLEEP && mon != NULL && GetBattleMonStat(mon, BATTLEMON_ABILITY) == 213u) {
        return TRUE;
    }
    return CheckCondition(mon, cond);
}

u32 bb2_comatose_get_status(BattleMon *mon) {
    if (mon != NULL && GetBattleMonStat(mon, BATTLEMON_ABILITY) == 213u) {
        return CONDITION_SLEEP;
    }
    return GetBattleMonStatus(mon);
}

/* ============================================================================
 * Primal Weather (189=Primordial Sea, 190=Desolate Land, 191=Delta Stream)
 * ============================================================================ */

void bb2_primal_weather_validate(BattleServerFlow *flow, u32 excludeMonId) {
    if (s_primal.weather == 0 || s_primal.flow != flow || s_primal.transitioning) {
        return;
    }
    u16 neededAbil = (s_primal.weather == 1u) ? 190u : (s_primal.weather == 2u ? 189u : 191u);
    for (u8 id = 0; id < 24; id++) {
        if (id == excludeMonId) continue;
        if (BattleServerFlow_GetMonBattlePosition(flow, id) >= BATTLE_POSITION_MAX) continue;
        BattleMon *m = GetBattleMon(flow, id);
        if (m == NULL || m->core.hp == 0 || m->core.conditions[CONDITION_GASTRO_ACID].raw != 0) continue;
        if (BattleEvent_SeekItem(BATTLE_EVENT_FACTOR_ABILITY, id) == NULL) continue;
        if (GetBattleMonStat(m, BATTLEMON_EFFECTIVE_ABILITY) == neededAbil) {
            s_primal.ownerMonId = id;
            return;
        }
    }
    u32 oldW = s_primal.weather;
    s_primal.ownerMonId = 24;
    s_primal.transitioning = 1;
    s_primal.weather = 0;

    ServerControl_ChangeWeatherCore(flow, BTL_WEATHER_NONE, 0);
    BattleHandlerMessageParam *msg = BattleHandler_PushWork(flow, BATTLE_HANDLER_MESSAGE, 0);
    if (msg != NULL) {
        u16 msgId = (oldW == 1u) ? 235u : (oldW == 2u ? 237u : 241u);
        BattleHandler_StringSetup(&msg->string, BATTLE_VIEW_STRING_STD, msgId);
        BattleHandler_PopWork(flow, msg);
    }
    s_primal.transitioning = 0;
}

BOOL bb2_primal_weather_blocks_change(BattleServerFlow *flow) {
    bb2_primal_weather_validate(flow, 24u);
    return (s_primal.flow == flow && s_primal.weather != 0);
}

u8 bb2_get_weather_with_sun_override(BattleServerFlow *flow, u8 monId, BOOL showPopup) {
    u8 w = ServerEvent_GetWeather(flow);
    if (monId >= 24) {
        return w;
    }
    BattleEventVar_Push(0x534F);
    BattleEventVar_SetConstValue(BATTLE_EVAR_MON, monId);
    BattleEventVar_SetRewriteOnceValue(BATTLE_EVAR_FAIL_FLAG, 0);
    BattleEvent_CallHandlers(flow, BB2_BATTLE_EVENT_FORCE_SUN_CHECK);
    s32 flag = BattleEventVar_GetValue(BATTLE_EVAR_FAIL_FLAG);
    BattleEventVar_Pop(0x534F);
    if (flag == 0) {
        return w;
    }
    if (showPopup && w != BTL_WEATHER_SUN && s_activeFightCtx != NULL &&
        s_activeFightCtx->flow == flow && s_activeFightCtx->monId == monId &&
        !s_activeFightCtx->weatherPopupShown) {
        s_activeFightCtx->weatherPopupShown = TRUE;
        BattleHandler_PushRun(flow, BATTLE_HANDLER_ABILITY_POPUP_ADD, monId);
        BattleHandler_PushRun(flow, BATTLE_HANDLER_ABILITY_POPUP_REMOVE, monId);
    }
    return BTL_WEATHER_SUN;
}

/* Master BattleEvent_CallHandlersCore wrapper (Neutralizing Gas + Primal Weather + Event 276 + Switch-in HP) */
void bb2_battle_call_handlers_wrapped(BattleServerFlow *flow, u32 event, u32 factorType, BOOL checkSkip,
                                      void (*coreFn)(BattleServerFlow *, u32, u32, BOOL)) {
    if (s_ngas.flow != flow) {
        MI_CpuFill8(&s_ngas, 0, sizeof(s_ngas));
        s_ngas.flow = flow;
    }
    BOOL recheckAfter = FALSE;
    if (event == BATTLE_EVENT_MEMBER_IN) {
        u32 monId = (u32)BattleEventVar_GetValue(BATTLE_EVAR_MON);
        if (monId < 24) {
            s_ngas.leavingMask &= ~(1u << monId);
        }
        ngas_sync(24u);
        recheckAfter = TRUE;
    } else if (event == BATTLE_EVENT_MOVE_SEQUENCE_END || event == BATTLE_EVENT_CHANGE_ABILITY_AFTER ||
               event == BATTLE_EVENT_TURN_CHECK_END || event == BATTLE_EVENT_BEFORE_FAINT) {
        ngas_sync(24u);
        recheckAfter = TRUE;
    } else if (event == BATTLE_EVENT_SWITCH_OUT) {
        ngas_sync((u32)BattleEventVar_GetValue(BATTLE_EVAR_MON));
        recheckAfter = TRUE;
    }

    if (s_primal.weather != 0 && s_primal.flow == flow && !s_primal.transitioning) {
        bb2_primal_weather_validate(flow, event == BATTLE_EVENT_BEFORE_FAINT
                                        ? (u32)BattleEventVar_GetValue(BATTLE_EVAR_MON)
                                        : 24u);
        if (event == BATTLE_EVENT_CHECK_NO_EFFECT_3 &&
            BattleEventVar_GetValue(BATTLE_EVAR_NO_EFFECT_FLAG) == 0) {
            u16 move = (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE);
            if (PML_MoveGetParam(move, MOVE_PARAM_CATEGORY) != MOVE_CATEGORY_STATUS) {
                u8 mType = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE);
                if ((s_primal.weather == 1u && mType == TYPE_WATER) ||
                    (s_primal.weather == 2u && mType == TYPE_FIRE)) {
                    BattleEventVar_RewriteValue(BATTLE_EVAR_NO_EFFECT_FLAG, 1);
                }
            }
        }
    }

    /* Switch-in hazard HP threshold tracking */
    if (event == BATTLE_EVENT_MEMBER_IN) {
        u8 monId = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MON);
        BattleMon *mon = (monId < 24) ? GetBattleMon(flow, monId) : NULL;
        BB2SimpleDmgCtx ctx;
        ctx.flow = flow;
        ctx.mon = mon;
        ctx.prevHp = (mon != NULL) ? mon->core.hp : 0;
        ctx.damaged = FALSE;
        ctx.prev = s_simpleDmgCtx;
        s_simpleDmgCtx = &ctx;

        coreFn(flow, event, factorType, checkSkip);

        s_simpleDmgCtx = ctx.prev;
        if (ctx.damaged && mon != NULL && mon->core.hp > 0 &&
            (u32)mon->core.hp * 2u <= mon->core.maxHP && (u32)ctx.prevHp * 2u > mon->core.maxHP) {
            BattleEventVar_Push(0x7E49);
            BattleEventVar_SetConstValue(BATTLE_EVAR_MON, mon->core.monId);
            BattleEventVar_SetConstValue(BATTLE_EVAR_NO_EFFECT_FLAG, ctx.prevHp);
            BattleEvent_CallHandlers(flow, BB2_BATTLE_EVENT_HP_HALF_CROSSED);
            BattleEventVar_Pop(0x7E49);
        }
    } else {
        coreFn(flow, event, factorType, checkSkip);
    }

    if (factorType == BATTLE_EVENT_FACTOR_ALL && gymRule)
        gym_event(flow, gymRule, event);
    if (event == BATTLE_EVENT_CALCULATION_DAMAGE && factorType == BATTLE_EVENT_FACTOR_ALL) {
        bb2_gym_field_apply_damage(flow);
    }

    if (!s_oppSuppress &&
        (event == BATTLE_EVENT_MOVE_SEQUENCE_END || event == BATTLE_EVENT_CHANGE_ABILITY_AFTER ||
         event == BATTLE_EVENT_SWITCH_OUT || event == BATTLE_EVENT_TURN_CHECK_END)) {
        s_oppSuppress = TRUE;
        BattleEventVar_Push(0x7E4B);
        BattleEvent_CallHandlers(flow, BB2_BATTLE_EVENT_FIELD_REEVAL);
        BattleEventVar_Pop(0x7E4B);
        s_oppSuppress = FALSE;
    }

    if (recheckAfter) {
        ngas_sync(24u);
    }
    if (event == BATTLE_EVENT_MEMBER_IN || event == BATTLE_EVENT_CHANGE_ABILITY_AFTER ||
        event == BATTLE_EVENT_SWITCH_OUT || event == BATTLE_EVENT_BEFORE_FAINT) {
        bb2_primal_weather_validate(flow, 24u);
    }
}

/* ============================================================================
 * Symmetric Gym & Elite Four Field Effects (Vol. II & Unwritten)
 * ============================================================================ */

uint8_t bb2_gym_field_rule_for_mainmod(BattleMainModule *mainMod) {
    BattleSetup *setup;
    uint16_t t1 = 0u, t3 = 0u;
    if (mainMod == NULL || !bb2_is_unwritten_base()) {
        return GFR_NONE;
    }
    setup = GetBattleSetupParam(mainMod);
    if (setup == NULL || setup->battleType != 1u || setup->fieldSituation.commMode != 0u) {
        return GFR_NONE;
    }
    if (setup->trainers[1] != NULL) {
        t1 = (uint16_t)setup->trainers[1]->trainerId;
    }
    if (setup->trainers[3] != NULL) {
        t3 = (uint16_t)setup->trainers[3]->trainerId;
    }
    return gfr_for_battle(setup->fieldSituation.env.zoneId, t1, t3);
}

static uint32_t bb2_gym_field_eval_rule(uint8_t rule, BattleMon *atk, BattleMon *def,
                                        uint16_t moveId, uint8_t moveType, int effectiveness) {
    GymFieldMoveCtx ctx;
    if (!gfr_rule_is_damage(rule) || moveId == 0u) {
        return GFR_RATIO_ONE;
    }
    if (rule == GFR_BEDROCK && def && def->core.hp == def->core.maxHP && effectiveness >= 4) return 3072;
    MI_CpuFill8(&ctx, 0, sizeof(ctx));
    ctx.move_id       = moveId;
    ctx.move_type     = moveType;
    ctx.move_acc      = (uint8_t)PML_MoveGetParam(moveId, MOVE_PARAM_ACCURACY);
    ctx.move_priority = (int8_t)PML_MoveGetParam(moveId, MOVE_PARAM_PRIORITY);
    ctx.is_sound      = (uint8_t)gfr_is_sound_move(moveId, (uint8_t)(getMoveFlag(moveId, 8) != 0));
    ctx.is_contact    = (uint8_t)(getMoveFlag(moveId, 0) != 0);
    ctx.is_punch      = (uint8_t)(getMoveFlag(moveId, 7) != 0);
    ctx.def_speed_stage = 6u;
    if (atk != NULL) {
        ctx.atk_hp          = (uint16_t)GetBattleMonStat(atk, BATTLEMON_HP);
        ctx.atk_max_hp      = (uint16_t)GetBattleMonStat(atk, BATTLEMON_MAX_HP);
        ctx.atk_took_damage = (uint8_t)(GetTurnFlag(atk, 2) != 0);
    }
    if (def != NULL) {
        u32 st;
        ctx.def_hp          = (uint16_t)GetBattleMonStat(def, BATTLEMON_HP);
        ctx.def_max_hp      = (uint16_t)GetBattleMonStat(def, BATTLEMON_MAX_HP);
        ctx.def_speed_stage = (uint8_t)GetBattleMonStat(def, BATTLEMON_SPEED_STAGE);
        ctx.def_poisoned    = (uint8_t)(CheckCondition(def, CONDITION_POISON) != 0);
        for (st = BATTLEMON_ATTACK_STAGE; st <= BATTLEMON_EVASION_STAGE; st++) {
            if (GetBattleMonStat(def, st) > 6u) {
                ctx.def_has_boost = 1u;
                break;
            }
        }
    }
    if (atk && def) {
        uint32_t ratio = gym_ratio(rule, atk->core.monId, def->core.monId, moveId,
                                   moveType, PML_MoveGetParam(moveId, MOVE_PARAM_CATEGORY));
        if (ratio != GFR_RATIO_ONE) return ratio;
    }
    return gfr_damage_ratio(rule, &ctx);
}

uint32_t bb2_gym_field_eval_ratio(BattleMainModule *mainMod, BattleMon *atk, BattleMon *def,
                                  uint16_t moveId, uint8_t moveType, int effectiveness) {
    uint8_t rule = bb2_gym_field_rule_for_mainmod(mainMod);
    return bb2_gym_field_eval_rule(rule, atk, def, moveId, moveType, effectiveness);
}

void bb2_gym_field_on_start_weather(BattleServerFlow *flow, u8 *weatherInOut) {
    uint8_t rule, w;
    if (flow == NULL || weatherInOut == NULL) {
        return;
    }
    rule = bb2_gym_field_rule_for_mainmod(flow->mainModule);
    gym_reset();
    gymRule = rule;
    if (rule == GFR_ELECTRIC_TERRAIN) bb2_terrain_set(flow, BB2_TERRAIN_ELECTRIC, 0xff);
    if (rule == GFR_GRASSY_TERRAIN) bb2_terrain_set(flow, BB2_TERRAIN_GRASSY, 0xff);
    if (rule == GFR_PSYCHIC_TERRAIN) bb2_terrain_set(flow, BB2_TERRAIN_PSYCHIC, 0xff);
    w = gfr_opening_weather(rule);
    if (w != 0u) {
        *weatherInOut = w;
    }
}

BOOL bb2_gym_field_on_battle_start(BattleServerFlow *flow) {
    uint8_t rule;
    uint16_t msgId;
    if (flow == NULL) {
        return FALSE;
    }
    rule = bb2_gym_field_rule_for_mainmod(flow->mainModule);
    gym.opening = 0;
    msgId = gfr_start_msg_id(rule);
    if (msgId == 0u) {
        return FALSE;
    }
    BattleServerCommandQueue_PutMessage(flow->queue, SC_MESSAGE_STD, msgId, SC_MESSAGE_ARG_END);
    return TRUE;
}

void bb2_gym_field_apply_damage(BattleServerFlow *flow) {
    uint8_t rule;
    uint32_t ratio;
    u8 atkId, defId;
    u16 moveId;
    u8 moveType;
    BattleMon *atk, *def;
    if (flow == NULL) {
        return;
    }
    rule = bb2_gym_field_rule_for_mainmod(flow->mainModule);
    if (!gfr_rule_is_damage(rule)) {
        return;
    }
    atkId    = (u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER);
    defId    = (u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER);
    moveId   = (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE);
    moveType = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE);
    atk      = (atkId < 24u) ? GetBattleMon(flow, atkId) : NULL;
    def      = (defId < 24u) ? GetBattleMon(flow, defId) : NULL;
    ratio    = bb2_gym_field_eval_rule(rule, atk, def, moveId, moveType,
                                         BattleEventVar_GetValue(BATTLE_EVAR_EFFECTIVENESS));
    if (ratio != GFR_RATIO_ONE) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, (s32)ratio);
    }
}

/* ============================================================================
 * Dark/Fairy Aura + Aura Break & Ruin Abilities
 * ============================================================================ */

void bb2_call_move_power_with_auras(BattleServerFlow *flow) {
    BattleEventVar_SetValue(BATTLE_EVAR_FLAG, 0);
    BattleEvent_CallHandlers(flow, BATTLE_EVENT_MOVE_POWER);
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) != BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) &&
        BattleEventVar_GetValue(BATTLE_EVAR_MOVE_CATEGORY) != MOVE_CATEGORY_STATUS) {
        u32 mask = (u32)BattleEventVar_GetValue(BATTLE_EVAR_FLAG);
        u32 type = (u32)BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE);
        if ((type == TYPE_DARK && (mask & 1u)) || (type == BB2_TYPE_FAIRY && (mask & 2u))) {
            s32 mul = (mask & 4u) ? 0x0C00 : 0x1548;
            BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, mul);
        }
    }
}

void bb2_call_stat_handlers_with_ruin(BattleServerFlow *flow, u32 event) {
    BB2RuinCtx ctx;
    ctx.flow = flow;
    ctx.statMonId = (u32)BattleEventVar_GetValue(event == BATTLE_EVENT_ATTACK_POWER
                                                 ? BATTLE_EVAR_ATTACKER
                                                 : BATTLE_EVAR_DEFENDER);
    ctx.activeMask = 0;
    ctx.immuneMask = 0;
    ctx.prev = s_ruinCtx;
    s_ruinCtx = &ctx;

    BattleEvent_CallHandlers(flow, event);

    s_ruinCtx = ctx.prev;

    u32 cat = (u32)BattleEventVar_GetValue(BATTLE_EVAR_MOVE_CATEGORY);
    if (cat == MOVE_CATEGORY_PHYSICAL || cat == MOVE_CATEGORY_SPECIAL) {
        u32 bit = (event == BATTLE_EVENT_ATTACK_POWER)
                  ? (cat == MOVE_CATEGORY_PHYSICAL ? 1u : 4u)
                  : (cat == MOVE_CATEGORY_PHYSICAL ? 2u : 8u);
        if ((ctx.activeMask & bit) && !(ctx.immuneMask & bit)) {
            BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x0C00);
        }
    }
}

/* ============================================================================
 * Form Change Persistence & Special Species Mechanics
 * ============================================================================ */

void bb2_write_mon_to_src(BattleMon *mon, BOOL revertForm) {
    if (mon == NULL) return;
    BOOL setStrict = (!revertForm && !mon->core.transformed && mon->core.species == 928u);
    BOOL prevStrict = setStrict ? bb2_auto_form_is_strict() : FALSE;
    if (setStrict) {
        bb2_auto_form_set_strict(TRUE);
    }
    u16 savedHp = mon->core.hp;
    BOOL isZygarde = (!mon->core.transformed && mon->core.species == 1008u);

    BattleMon_WriteToSrc(mon, revertForm);

    if (revertForm) {
        bb2_mega_on_write_to_src_revert(mon);
        if (isZygarde) {
            u32 maxHp = PokemonParty_GetParam(mon->core.src, PKM_PARAM_MAX_HP, NULL);
            PokemonParty_SetParam(mon->core.src, PKM_PARAM_HP, savedHp < maxHp ? savedHp : maxHp);
        }
        if (!mon->core.transformed && mon->core.species == 1084u &&
            mon->core.baseForm == 0 && mon->core.baseAbility == 304u) {
            PokemonParty_SetParam(mon->core.src, PKM_PARAM_ABILITY, 304u);
        }
    }
    if (setStrict) {
        bb2_auto_form_set_strict(prevStrict);
    }
}

void bb2_on_mon_fainted_record(u8 monId) {
    if (monId < 24) {
        u8 cid = GetClientIDFromMonID(monId);
        if (cid < 4 && s_faintCount[cid] < 5) {
            s_faintCount[cid]++;
        }
    }
}

void bb2_on_mon_fainted_clear(BattleMon *mon) {
    BOOL isZygarde = (mon != NULL && mon->core.species == 1008u && !mon->core.transformed);
    bb2_mega_on_fainted_revert(mon);
    Clear_ForFainted(mon);
    if (isZygarde) {
        if (mon->core.monId < 24) {
            s_powerConstructMask &= ~(1u << mon->core.monId);
        }
        mon->core.maxHP = (u16)PokemonParty_GetParam(mon->core.src, PKM_PARAM_MAX_HP, NULL);
        mon->core.hp = 0;
        PokemonParty_SetParam(mon->core.src, PKM_PARAM_HP, 0);
    }
}

void bb2_change_form_wrapped(BattleMon *mon, u8 form, BOOL readdAbilityOnServer) {
    if (mon == NULL) return;
    BOOL isTerapagos = (!mon->core.transformed && mon->core.species == 1084u);
    BOOL isMinior = (!mon->core.transformed && mon->core.species == 928u);
    BOOL isZygarde = (!mon->core.transformed && mon->core.species == 1008u);
    BOOL didRemoveAbil = FALSE;

    if (readdAbilityOnServer && isTerapagos && form == 1u &&
        GetBattleMonStat(mon, BATTLEMON_ABILITY) == 304u) {
        AbilityEvent_RemoveItem(mon);
        didRemoveAbil = TRUE;
    }

    u16 oldMaxHp = mon->core.maxHP;
    u16 oldHp = mon->core.hp;
    if (isZygarde) {
        PokemonParty_SetParam(mon->core.src, PKM_PARAM_HP, oldHp);
    }
    BOOL prevStrict = isMinior ? bb2_auto_form_is_strict() : FALSE;
    if (isMinior) {
        bb2_auto_form_set_strict(TRUE);
    }

    ChangeForm(mon, form);

    if (isMinior) {
        bb2_auto_form_set_strict(prevStrict);
    }
    if (isTerapagos && form == 1u && GetBattleMonStat(mon, BATTLEMON_ABILITY) == 304u) {
        ChangeAbility(mon, 305u /* Tera Shell */);
    }
    if (isZygarde) {
        u16 newMaxHp = (u16)PokemonParty_GetParam(mon->core.src, PKM_PARAM_MAX_HP, NULL);
        u16 newHp = oldHp;
        if (oldHp != 0) {
            if (oldMaxHp < newMaxHp) {
                newHp = (u16)(oldHp + (newMaxHp - oldMaxHp));
            }
            if (newHp > newMaxHp) {
                newHp = newMaxHp;
            }
        }
        mon->core.maxHP = newMaxHp;
        mon->core.hp = newHp;
        PokemonParty_SetParam(mon->core.src, PKM_PARAM_HP, newHp);
        SetWeight(mon, (u16)PML_PersonalGetParamSingle(mon->core.species, form, PERSONAL_WEIGHT));
    } else if (!mon->core.transformed &&
               (mon->core.species == 938u || mon->core.species == 928u ||
                mon->core.species == 939u || mon->core.species == 1084u ||
                mon->core.species == 903u)) {
        SetWeight(mon, (u16)PML_PersonalGetParamSingle(mon->core.species, form, PERSONAL_WEIGHT));
    }

    if (didRemoveAbil) {
        AbilityEvent_AddItem(mon);
    }
}

void bb2_clear_for_switch_set_form(BattleMon *mon, u8 form) {
    if (mon == NULL) return;
    u8 id = mon->core.monId;
    if (id < 24 && !mon->core.transformed) {
        if ((mon->core.species == 873u || mon->core.species == 945u) &&
            (s_disguiseBustedMask & (1u << id))) {
            form = 1u;
        } else if (mon->core.species == 938u && (s_zeroToHeroMask & (1u << id))) {
            form = 1u;
        } else if (mon->core.species == 1008u && (s_powerConstructMask & (1u << id)) &&
                   (mon->core.baseForm == 1u || mon->core.baseForm == 2u)) {
            form = 4u;
        } else if (mon->core.species == 712u && (s_battleBondMask & (1u << id))) {
            form = 3u;
        } else {
            u8 megaForm = 0;
            if (bb2_mega_get_active_form(id, &megaForm)) {
                form = megaForm;
            }
        }
    }
    mon->form = form;
    PokemonParty_SetParam(mon->core.src, PKM_PARAM_FORM, form);
    if (!mon->core.transformed && mon->core.species == 1084u &&
        form == 0 && mon->core.baseAbility == 304u) {
        PokemonParty_SetParam(mon->core.src, PKM_PARAM_ABILITY, 304u);
    }
}

void bb2_clear_for_switch_in_post(BattleMon *mon) {
    if (mon == NULL || mon->core.transformed || mon->core.monId >= 24) return;
    bb2_mega_on_switch_in_restore(mon);
    u8 id = mon->core.monId;
    if (mon->core.species == 1008u && (s_powerConstructMask & (1u << id))) {
        mon->core.baseForm = s_zygardeBaseForm[id];
    } else if (mon->core.species == 712u && (s_battleBondMask & (1u << id))) {
        mon->core.baseForm = 2u;
    } else if (((mon->core.species == 873u || mon->core.species == 945u) &&
                (s_disguiseBustedMask & (1u << id))) ||
               (mon->core.species == 938u && (s_zeroToHeroMask & (1u << id)))) {
        mon->core.baseForm = 0u;
    }
}

void bb2_cramorant_check_surf(BattleServerFlow *flow, BattleMon *attacker, u16 move, u32 effectiveness) {
    if (move == MOVE_SURF && effectiveness != TYPE_EFFECTIVENESS_IMMUNE && attacker != NULL &&
        !attacker->core.transformed && attacker->core.species == 865u &&
        attacker->core.hp > 0 && attacker->form == 0 &&
        GetBattleMonStat(attacker, BATTLEMON_EFFECTIVE_ABILITY) == 241u) {
        u8 newForm = ((u32)attacker->core.hp * 2u > attacker->core.maxHP) ? 1u : 2u;
        BattleHandlerChangeFormParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_FORM, attacker->core.monId);
        if (p != NULL) {
            p->monIndex = attacker->core.monId;
            p->form = newForm;
            BattleHandler_PopWork(flow, p);
        }
    }
}

/* ============================================================================
 * Effective Contact, Redirection Ignore, Protect/Shields, Disguise/Ice Face
 * ============================================================================ */

BOOL bb2_check_effective_contact(BattleServerFlow *flow, u16 moveId, u8 attackerId) {
    BOOL contact = getMoveFlag(moveId, MOVE_FLAG_CONTACT);
    if (!contact || flow == NULL || attackerId >= 24) {
        return contact;
    }
    BattleEventVar_Push(0x7E35);
    BattleEventVar_SetConstValue(BATTLE_EVAR_ATTACKER, attackerId);
    BattleEventVar_SetRewriteOnceValue(BATTLE_EVAR_NO_EFFECT_FLAG, 1);
    BattleEvent_CallHandlers(flow, BB2_BATTLE_EVENT_CONTACT_OVERRIDE);
    s32 res = BattleEventVar_GetValue(BATTLE_EVAR_NO_EFFECT_FLAG);
    BattleEventVar_Pop(0x7E35);
    return res != 0;
}

BOOL bb2_check_ignore_redirection(BattleServerFlow *flow, u8 attackerId, u16 moveId) {
    if (flow == NULL || attackerId >= 24) return FALSE;
    BattleEventVar_Push(0x7E36);
    BattleEventVar_SetConstValue(BATTLE_EVAR_ATTACKER, attackerId);
    BattleEventVar_SetConstValue(BATTLE_EVAR_MOVE, moveId);
    BattleEventVar_SetRewriteOnceValue(BATTLE_EVAR_NO_EFFECT_FLAG, 0);
    BattleEvent_CallHandlers(flow, BB2_BATTLE_EVENT_IGNORE_REDIRECTION);
    s32 res = BattleEventVar_GetValue(BATTLE_EVAR_NO_EFFECT_FLAG);
    BattleEventVar_Pop(0x7E36);
    return res != 0;
}

u32 bb2_check_protect_bypass(BattleServerFlow *flow, u8 attackerId, u16 moveId) {
    if (flow == NULL || attackerId >= 24) return 0;
    if (!bb2_check_effective_contact(flow, moveId, attackerId)) return 0;
    BattleEventVar_Push(0x7E38);
    BattleEventVar_SetConstValue(BATTLE_EVAR_ATTACKER, attackerId);
    BattleEventVar_SetConstValue(BATTLE_EVAR_MOVE, moveId);
    BattleEventVar_SetRewriteOnceValue(BATTLE_EVAR_NO_EFFECT_FLAG, 0);
    BattleEvent_CallHandlers(flow, BB2_BATTLE_EVENT_PROTECT_BYPASS);
    u32 res = (u32)BattleEventVar_GetValue(BATTLE_EVAR_NO_EFFECT_FLAG);
    BattleEventVar_Pop(0x7E38);
    return res;
}

void bb2_set_protect_ctx(BattleServerFlow *flow, BattleMon *attacker, u16 moveId) {
    s_protectCtx.protectChipMask = 0;
    s_protectCtx.flow = flow;
    s_protectCtx.attacker = attacker;
    s_protectCtx.moveId = moveId;
}

BOOL bb2_check_protect_break_extra(BattleServerFlow *flow, BattleMon *attacker, BattleMon *target, u16 moveId) {
    if (attacker == NULL || target == NULL) return FALSE;
    u32 bypass = bb2_check_protect_bypass(flow, attacker->core.monId, moveId);
    if (bypass == 1u) {
        return TRUE;
    }
    if (bypass == 2u) {
        if (getMoveFlag(moveId, MOVE_FLAG_PROTECT) && target->core.monId < 24) {
            s_protectCtx.protectChipMask |= (1u << target->core.monId);
        }
        return TRUE;
    }
    if (target->core.monId < 24 && (s_protectCtx.kingsShieldMask & (1u << target->core.monId))) {
        return PML_MoveGetParam(moveId, MOVE_PARAM_CATEGORY) == MOVE_CATEGORY_STATUS;
    }
    return FALSE;
}

void bb2_on_protect_blocked_hit(BattleServerFlow *flow, BattleMon *attacker, BattleMon *target, u16 moveId) {
    if (flow == NULL || attacker == NULL || target == NULL) return;
    u8 atkId = attacker->core.monId;
    u8 tgtId = target->core.monId;
    if (atkId == tgtId || tgtId >= 24) return;

    BOOL spiky = (s_protectCtx.spikyShieldMask & (1u << tgtId)) != 0;
    BOOL kings = (s_protectCtx.kingsShieldMask & (1u << tgtId)) != 0;
    if (!spiky && !kings) return;
    if (!bb2_check_effective_contact(flow, moveId, atkId)) return;

    if (spiky) {
        BattleHandlerDamageParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_DAMAGE, tgtId);
        if (p != NULL) {
            p->targetIndex = atkId;
            p->amount = (u16)DivideMaxHPZeroCheck(attacker, 8);
            BattleHandler_StringSetup(&p->string, BATTLE_VIEW_STRING_SET, 430);
            BattleHandler_AddArg(&p->string, atkId);
            BattleHandler_PopWork(flow, p);
        }
    } else if (kings) {
        BattleHandlerStatChangeParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_STAT_CHANGE, tgtId);
        if (p != NULL) {
            p->stat = BATTLEMON_ATTACK_STAGE;
            p->change = -1;
            p->count = 1;
            p->monIds[0] = atkId;
            BattleHandler_PopWork(flow, p);
        }
    }
}

void bb2_protect_mark_shield(u8 monId, u16 moveId) {
    if (monId >= 24) return;
    s_protectCtx.spikyShieldMask &= ~(1u << monId);
    s_protectCtx.kingsShieldMask &= ~(1u << monId);
    if (moveId == 588u /* King's Shield */) {
        s_protectCtx.kingsShieldMask |= (1u << monId);
    } else if (moveId == 596u /* Spiky Shield */) {
        s_protectCtx.spikyShieldMask |= (1u << monId);
    }
}

BOOL bb2_is_kings_or_spiky_shield(u16 moveId) {
    return (moveId == 588u || moveId == 596u);
}

void bb2_side_guard_protect_wrapper(BattleEventHandlerFn origHandler, BattleEventItem *item,
                                    BattleServerFlow *flow, u8 side, s32 *work) {
    u8 attackerId = (u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER);
    u16 move = (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE);
    u32 bypass = bb2_check_protect_bypass(flow, attackerId, move);
    if (bypass == 1u) {
        return;
    }
    if (bypass == 2u) {
        u8 defId = (u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER);
        BattleEventVar_Push(0x7E39);
        BattleEventVar_SetConstValue(BATTLE_EVAR_ATTACKER, attackerId);
        BattleEventVar_SetConstValue(BATTLE_EVAR_DEFENDER, defId);
        BattleEventVar_SetConstValue(BATTLE_EVAR_MOVE, move);
        BattleEventVar_SetRewriteOnceValue(BATTLE_EVAR_NO_EFFECT_FLAG, 0);
        origHandler(item, flow, side, work);
        s32 blocked = BattleEventVar_GetValue(BATTLE_EVAR_NO_EFFECT_FLAG);
        BattleEventVar_Pop(0x7E39);
        if (blocked != 0 && defId < 24 && getMoveFlag(move, MOVE_FLAG_PROTECT)) {
            s_protectCtx.protectChipMask |= (1u << defId);
        }
        return;
    }
    origHandler(item, flow, side, work);
}

BOOL bb2_check_disguise_endure(BattleServerFlow *flow, BattleMon *attacker, BattleMon *target, u16 moveId,
                               u16 *adjustedDamage, BattleFlowDamageEntry *entry) {
    if (flow == NULL || attacker == NULL || target == NULL || adjustedDamage == NULL) return FALSE;
    if (*adjustedDamage == 0 || target == attacker ||
        PML_MoveGetParam(moveId, MOVE_PARAM_CATEGORY) == MOVE_CATEGORY_STATUS) {
        return FALSE;
    }
    BattleEventVar_Push(0x7E3A);
    BattleEventVar_SetConstValue(BATTLE_EVAR_ATTACKER, attacker->core.monId);
    BattleEventVar_SetConstValue(BATTLE_EVAR_DEFENDER, target->core.monId);
    BattleEventVar_SetConstValue(BATTLE_EVAR_MOVE, moveId);
    BattleEventVar_SetRewriteOnceValue(BATTLE_EVAR_NO_EFFECT_FLAG, 0);
    BattleEvent_CallHandlers(flow, BB2_BATTLE_EVENT_DISGUISE_CHECK);
    s32 busted = BattleEventVar_GetValue(BATTLE_EVAR_NO_EFFECT_FLAG);
    BattleEventVar_Pop(0x7E3A);
    if (busted != 0 && target->core.monId < 24) {
        s_disguiseBustedMask |= (1u << target->core.monId);
        s_disguisePendingBreakMask |= (1u << target->core.monId);
        *adjustedDamage = 0;
        if (entry != NULL) {
            entry->critical = 0;
            entry->fixedDamage = 0;
            entry->effectiveness = TYPE_EFFECTIVENESS_NORMAL;
        }
        return TRUE;
    }
    return FALSE;
}

void bb2_on_record_damage_post(BattleServerFlow *flow, BattleMon *target) {
    if (flow == NULL || target == NULL || target->core.monId >= 24) return;
    u8 id = target->core.monId;
    bb2_moves_on_damage_received(id);
    if (s_disguisePendingBreakMask & (1u << id)) {
        s_disguisePendingBreakMask &= ~(1u << id);
        BattleHandlerChangeFormParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_FORM, id);
        if (p != NULL) {
            p->monIndex = id;
            p->form = 1u;
            BattleHandler_StringSetup(&p->string, BATTLE_VIEW_STRING_SET, 0xDE);
            BattleHandler_AddArg(&p->string, id);
            BattleHandler_PopWork(flow, p);
        }
        if (!target->core.transformed && target->core.species == 873u /* Mimikyu Disguise Gen 8+ 1/8 chip */) {
            BattleHandlerDamageParam *d = BattleHandler_PushWork(flow, BATTLE_HANDLER_DAMAGE, id);
            if (d != NULL) {
                d->targetIndex = id;
                d->amount = (u16)DivideMaxHPZeroCheck(target, 8);
                BattleHandler_PopWork(flow, d);
            }
        }
    }
}

/* ============================================================================
 * Tera Shell, Parental Bond, Dancer, SimpleDamage HP 50%, Stat Stage Raise
 * ============================================================================ */

u32 bb2_check_tera_shell_effectiveness(BattleServerFlow *flow, BattleMon *attacker, BattleMon *defender,
                                       u16 move, u32 eff) {
    if (flow == NULL || attacker == NULL || defender == NULL) return eff;
    if (eff >= TYPE_EFFECTIVENESS_NORMAL && eff <= TYPE_EFFECTIVENESS_QUADRUPLE &&
        move != MOVE_STRUGGLE && PML_MoveGetParam(move, MOVE_PARAM_CATEGORY) != MOVE_CATEGORY_STATUS) {
        BattleEventVar_Push(0x7E40);
        BattleEventVar_SetConstValue(BATTLE_EVAR_ATTACKER, attacker->core.monId);
        BattleEventVar_SetConstValue(BATTLE_EVAR_DEFENDER, defender->core.monId);
        BattleEventVar_SetConstValue(BATTLE_EVAR_MOVE, move);
        BattleEventVar_SetRewriteOnceValue(BATTLE_EVAR_NO_EFFECT_FLAG, 0);
        BattleEvent_CallHandlers(flow, BB2_BATTLE_EVENT_TERA_SHELL_CHECK);
        s32 res = BattleEventVar_GetValue(BATTLE_EVAR_NO_EFFECT_FLAG);
        BattleEventVar_Pop(0x7E40);
        if (res != 0) {
            return TYPE_EFFECTIVENESS_HALF;
        }
    }
    return eff;
}

void bb2_tera_shell_check_popup(BattleServerFlow *flow, u8 defenderId, u32 fixedDamage) {
    if (s_dmgMoveCtx != NULL && s_dmgMoveCtx->flow == flow && fixedDamage == 0 && defenderId < 24) {
        if ((s_dmgMoveCtx->teraShellMask & (1u << defenderId)) &&
            !(s_dmgMoveCtx->teraPopupMask & (1u << defenderId))) {
            s_dmgMoveCtx->teraPopupMask |= (1u << defenderId);
            BattleHandler_PushRun(flow, BATTLE_HANDLER_ABILITY_POPUP_ADD, defenderId);
            BattleHandler_PushRun(flow, BATTLE_HANDLER_ABILITY_POPUP_REMOVE, defenderId);
        }
    }
}

void bb2_damage_move_ctx_push(BattleServerFlow *flow, BattleMon *attacker, BattleMonSet *targets, u16 moveId,
                              const u32 *effIn, u32 *effOut) {
    if (s_dmgMoveDepth >= (int)NELEMS(s_dmgMovePool)) {
        MI_CpuCopy8(effIn, effOut, 24 * sizeof(u32));
        return;
    }
    BB2DamageMoveCtx *ctx = &s_dmgMovePool[s_dmgMoveDepth++];
    MI_CpuFill8(ctx, 0, sizeof(*ctx));
    ctx->flow = flow;
    ctx->attacker = attacker;
    ctx->targets = targets;
    ctx->moveId = moveId;
    ctx->protectChipMask = s_protectCtx.protectChipMask;
    s_protectCtx.protectChipMask = 0;
    ctx->prev = s_dmgMoveCtx;
    s_dmgMoveCtx = ctx;

    MI_CpuCopy8(effIn, effOut, 24 * sizeof(u32));
    if (targets != NULL && moveId != MOVE_STRUGGLE &&
        PML_MoveGetParam(moveId, MOVE_PARAM_CATEGORY) != MOVE_CATEGORY_STATUS) {
        u32 cnt = BattleMonSet_GetCount(targets);
        for (u32 i = 0; i < cnt; i++) {
            BattleMon *t = BattleMonSet_Get(targets, i);
            if (t == NULL || t == attacker || t->core.monId >= 24) continue;
            u8 tid = t->core.monId;
            ctx->initialHp[tid] = t->core.hp;
            u32 eff = EffectivenessTable_GetValue(effOut, tid);
            if (eff >= TYPE_EFFECTIVENESS_NORMAL && eff <= TYPE_EFFECTIVENESS_QUADRUPLE) {
                if (bb2_check_tera_shell_effectiveness(flow, attacker, t, moveId, eff) == TYPE_EFFECTIVENESS_HALF) {
                    EffectivenessTable_Set(effOut, tid, TYPE_EFFECTIVENESS_HALF);
                    ctx->teraShellMask |= (1u << tid);
                }
            }
        }
    }
}

void bb2_damage_move_ctx_pop(void) {
    if (s_dmgMoveCtx != NULL) {
        s_dmgMoveCtx = s_dmgMoveCtx->prev;
        if (s_dmgMoveDepth > 0) {
            s_dmgMoveDepth--;
        }
    }
}

BOOL bb2_check_parental_bond_and_shuriken(BattleServerFlow *flow, BattleMon *attacker, BattleMonSet *targets,
                                          u16 moveId, BattleFlowHitWork *hitWork, BOOL stockRet) {
    if (attacker != NULL && hitWork != NULL && moveId == 594u /* Water Shuriken */ &&
        !attacker->core.transformed && attacker->core.species == 712u && attacker->form == 3u &&
        GetBattleMonStat(attacker, BATTLEMON_EFFECTIVE_ABILITY) == 210u /* Battle Bond */) {
        hitWork->count = 3;
    }
    if (s_dmgMoveCtx != NULL && s_dmgMoveCtx->flow == flow &&
        s_dmgMoveCtx->attacker == attacker && s_dmgMoveCtx->moveId == moveId) {
        s_dmgMoveCtx->hitWork = hitWork;
        s_dmgMoveCtx->isParentalBond = FALSE;
        if (!stockRet && PML_MoveGetParam(moveId, MOVE_PARAM_CATEGORY) != MOVE_CATEGORY_STATUS &&
            targets != NULL && BattleMonSet_GetCount(targets) == 1) {
            BOOL blacklisted = FALSE;
            for (u32 i = 0; i < 32u; i++) {
                if (bb2_al4_u16(0x02220F28u + i * 2u) == moveId) {
                    blacklisted = TRUE;
                    break;
                }
            }
            if (!blacklisted) {
                BattleEventVar_Push(0x7E42);
                BattleEventVar_SetConstValue(BATTLE_EVAR_ATTACKER, attacker->core.monId);
                BattleEventVar_SetRewriteOnceValue(BATTLE_EVAR_NO_EFFECT_FLAG, 0);
                BattleEvent_CallHandlers(flow, BB2_BATTLE_EVENT_PARENTAL_BOND_CHECK);
                s32 active = BattleEventVar_GetValue(BATTLE_EVAR_NO_EFFECT_FLAG);
                BattleEventVar_Pop(0x7E42);
                if (active != 0) {
                    s_dmgMoveCtx->isParentalBond = TRUE;
                    hitWork->count = 2;
                    hitWork->checkEachHit = 0;
                    hitWork->multiHit = TRUE;
                    return TRUE;
                }
            }
        }
    }
    return stockRet;
}

BOOL bb2_is_parental_bond_second_hit(BattleServerFlow *flow) {
    return (s_dmgMoveCtx != NULL && s_dmgMoveCtx->flow == flow &&
            s_dmgMoveCtx->isParentalBond && s_dmgMoveCtx->hitWork != NULL &&
            s_dmgMoveCtx->hitWork->hitsDone == 1);
}

BOOL bb2_is_in_dancer(void) {
    return s_inDancer;
}

void bb2_dancer_record_move_end(u16 moveId, BOOL succeeded) {
    if (s_dancerFrame != NULL && !s_inDancer) {
        s_dancerFrame->moveId = moveId;
        s_dancerFrame->succeeded = succeeded;
    }
}

static BOOL is_dancer_move(u16 moveId) {
    for (u32 i = 0; i < 12u; i++) {
        if (bb2_al4_u16(0x02220ED8u + i * 2u) == moveId) {
            return TRUE;
        }
    }
    return FALSE;
}

void bb2_server_control_fight_wrapped(BattleServerFlow *flow, BattleMon *mon, BattleAction *action,
                                      u32 key,
                                      void (*fightFn)(BattleServerFlow *, BattleMon *, BattleAction *, u32)) {
    BB2ActiveFightCtx fightCtx;
    fightCtx.flow = flow;
    fightCtx.monId = (mon != NULL) ? mon->core.monId : BATTLE_MONID_NONE;
    fightCtx.weatherPopupShown = FALSE;
    fightCtx.prev = s_activeFightCtx;
    s_activeFightCtx = &fightCtx;

    BB2DancerFrame frame;
    frame.moveId = 0;
    frame.succeeded = FALSE;
    frame.origAttackerId = fightCtx.monId;
    frame.origTargetPos = (action != NULL) ? (u8)action->bits.target : 0;
    frame.prev = s_dancerFrame;
    s_dancerFrame = &frame;

    fightFn(flow, mon, action, key);

    s_dancerFrame = frame.prev;
    s_activeFightCtx = fightCtx.prev;

    if (frame.succeeded && !s_inDancer && frame.moveId != 0 && is_dancer_move(frame.moveId) && flow != NULL) {
        /* Scan active on-field mons with Dancer (216) */
        u8 dancers[6];
        u16 spds[6];
        u32 n = 0;
        for (u8 id = 0; id < 24 && n < 6; id++) {
            if (id == frame.origAttackerId) continue;
            if (BattleServerFlow_GetMonBattlePosition(flow, id) >= BATTLE_POSITION_MAX) continue;
            BattleMon *m = GetBattleMon(flow, id);
            if (m == NULL || m->core.hp == 0) continue;
            if (GetBattleMonStat(m, BATTLEMON_EFFECTIVE_ABILITY) == 216u) {
                dancers[n] = id;
                spds[n] = BattleServerFlow_CalculationSpeed(flow, m, FALSE);
                n++;
            }
        }
        for (u32 i = 0; i < n; i++) {
            for (u32 j = i + 1; j < n; j++) {
                if (spds[j] > spds[i]) {
                    u16 ts = spds[i]; spds[i] = spds[j]; spds[j] = ts;
                    u8 ti = dancers[i]; dancers[i] = dancers[j]; dancers[j] = ti;
                }
            }
        }
        for (u32 i = 0; i < n && flow->result <= 3; i++) {
            BattleMon *reactor = GetBattleMon(flow, dancers[i]);
            if (reactor == NULL || reactor->core.hp == 0) continue;
            u8 targetPos = BattleServerFlow_GetMonBattlePosition(flow, frame.origAttackerId);
            if (IsAllyMonID(dancers[i], frame.origAttackerId) && frame.origTargetPos < BATTLE_POSITION_MAX) {
                targetPos = frame.origTargetPos;
            }
            BattleAction copyAct;
            copyAct.raw = 0;
            copyAct.bits.action = BATTLE_ACTION_FIGHT;
            copyAct.bits.target = targetPos;
            copyAct.bits.move = frame.moveId;

            u8 savedFlag = (u8)(reactor->turnFlags[0] & 0x08u);
            s_inDancer = TRUE;
            BattleHandler_PushRun(flow, BATTLE_HANDLER_ABILITY_POPUP_ADD, dancers[i]);
            BattleHandler_PushRun(flow, BATTLE_HANDLER_ABILITY_POPUP_REMOVE, dancers[i]);
            fightFn(flow, reactor, &copyAct, FALSE);
            s_inDancer = FALSE;
            reactor->turnFlags[0] = (u8)((reactor->turnFlags[0] & ~0x08u) | savedFlag);
        }
    }
}

u32 bb2_simple_damage_core_wrapped(BattleServerFlow *flow, BattleMon *mon, u16 damage, BattleHandlerString *msg,
                                   u32 (*origFn)(BattleServerFlow *, BattleMon *, u16, BattleHandlerString *)) {
    u16 prevHp = (mon != NULL) ? mon->core.hp : 0;
    u32 ret = origFn(flow, mon, damage, msg);
    if (s_simpleDmgCtx != NULL && s_simpleDmgCtx->flow == flow && s_simpleDmgCtx->mon == mon) {
        if (damage != 0) s_simpleDmgCtx->damaged = TRUE;
        return ret;
    }
    if (mon != NULL && mon->core.hp > 0 &&
        (u32)mon->core.hp * 2u <= mon->core.maxHP && (u32)prevHp * 2u > mon->core.maxHP) {
        BattleEventVar_Push(0x7E49);
        BattleEventVar_SetConstValue(BATTLE_EVAR_MON, mon->core.monId);
        BattleEventVar_SetConstValue(BATTLE_EVAR_NO_EFFECT_FLAG, prevHp);
        BattleEvent_CallHandlers(flow, BB2_BATTLE_EVENT_HP_HALF_CROSSED);
        BattleEventVar_Pop(0x7E49);
    }
    return ret;
}

void bb2_on_stat_stage_changed(BattleServerFlow *flow, BattleMon *mon, u32 stat, u8 oldStage, u8 newStage) {
    if (!s_oppSuppress && newStage > oldStage && stat >= 1u && stat <= 7u && mon != NULL) {
        BattleEventVar_Push(0x7E4A);
        BattleEventVar_SetConstValue(BATTLE_EVAR_MON, mon->core.monId);
        BattleEventVar_SetConstValue(BATTLE_EVAR_STAT, (s32)stat);
        BattleEventVar_SetConstValue(BATTLE_EVAR_AMOUNT, (s32)(newStage - oldStage));
        BattleEvent_CallHandlers(flow, BB2_BATTLE_EVENT_STAT_STAGE_RAISED);
        BattleEventVar_Pop(0x7E4A);
    }
}

/* ============================================================================
 * Gen 6+ Rules: Powder/Sheer Cold/Prankster/Toxic/Corrosion/Electric-Para/etc.
 * ============================================================================ */

BOOL bb2_check_no_effect_extra(BattleMon *attacker, BattleMon *target, u16 moveId) {
    if (attacker == NULL || target == NULL || attacker == target) {
        return FALSE;
    }
    /* Grass immunity to Powder moves (Gen 6+) */
    if (DoesMonHaveType(target, TYPE_GRASS) &&
        (moveId == MOVE_POISON_POWDER || moveId == MOVE_STUN_SPORE || moveId == MOVE_SLEEP_POWDER ||
         moveId == MOVE_SPORE || moveId == MOVE_COTTON_SPORE || moveId == MOVE_RAGE_POWDER)) {
        return TRUE;
    }
    /* Ice immunity to Sheer Cold (Gen 7+) */
    if (moveId == MOVE_SHEER_COLD && DoesMonHaveType(target, TYPE_ICE)) {
        return TRUE;
    }
    /* Dark immunity to Prankster status moves (Gen 7+) */
    if (PML_MoveGetParam(moveId, MOVE_PARAM_CATEGORY) == MOVE_CATEGORY_STATUS &&
        GetBattleMonStat(attacker, BATTLEMON_EFFECTIVE_ABILITY) == ABILITY_PRANKSTER &&
        !IsAllyMonID(attacker->core.monId, target->core.monId) &&
        DoesMonHaveType(target, TYPE_DARK)) {
        return TRUE;
    }
    return FALSE;
}

BOOL bb2_is_guaranteed_hit_extra(BattleMon *attacker, u16 moveId) {
    return (moveId == MOVE_TOXIC && attacker != NULL && DoesMonHaveType(attacker, TYPE_POISON));
}

u32 bb2_add_condition_check_fail_extra(BattleServerFlow *flow, BattleMon *attacker, BattleMon *target,
                                       u32 condition, u32 stockResult) {
    u32 res = stockResult;
    if (res == 2u && condition == CONDITION_POISON && attacker != NULL && target != NULL) {
        BattleEventVar_Push(0x7E32);
        BattleEventVar_SetConstValue(BATTLE_EVAR_ATTACKER, attacker->core.monId);
        BattleEventVar_SetConstValue(BATTLE_EVAR_DEFENDER, target->core.monId);
        BattleEventVar_SetRewriteOnceValue(BATTLE_EVAR_FAIL_FLAG, 2);
        BattleEvent_CallHandlers(flow, BB2_BATTLE_EVENT_CORROSION_CHECK);
        res = (u32)BattleEventVar_GetValue(BATTLE_EVAR_FAIL_FLAG);
        BattleEventVar_Pop(0x7E32);
    }
    if (res == 0 && condition == CONDITION_PARALYSIS && target != NULL &&
        DoesMonHaveType(target, TYPE_ELECTRIC)) {
        return 2u;
    }
    if (res == 0 && bb2_terrain_blocks_status(flow, target, condition)) {
        return 2u;
    }
    return res;
}

BOOL bb2_is_mold_breaker_ignored_ability(u16 ab, BOOL (*stockFn)(u16)) {
    if (ab == 197u || ab == 213u || ab == 230u || ab == 231u || ab == 232u) {
        return FALSE;
    }
    if (ab >= 165u && ab <= 188u) return ((0x00804453u >> (ab - 165u)) & 1u) != 0;
    if (ab >= 197u && ab <= 219u) return ((0x00621004u >> (ab - 197u)) & 1u) != 0;
    if (ab >= 230u && ab <= 257u) return ((0x08054400u >> (ab - 230u)) & 1u) != 0;
    if (ab >= 270u && ab <= 299u) return ((0x2C00203Du >> (ab - 270u)) & 1u) != 0;
    if (ab >= 305u && ab <= 314u) return ((0x00000281u >> (ab - 305u)) & 1u) != 0;
    if (ab == 404u || (ab >= 409u && ab <= 411u)) return TRUE;
    return stockFn(ab);
}

BOOL bb2_is_unremovable_item(u16 species, u16 item) {
    for (u32 i = 0; i < 174u; i++) {
        u16 tblItem = bb2_al4_u16(0x02213940u + i * 4u);
        u16 tblSpecies = bb2_al4_u16(0x02213940u + i * 4u + 2u);
        if (tblItem == item && tblSpecies != 0 && tblSpecies == species) {
            return TRUE;
        }
    }
    return GiratinaArceusGenesectItemCheck(species, item);
}

BOOL bb2_has_safety_goggles(BattleServerFlow *flow, u8 monId) {
    if (flow == NULL || monId >= 24) return FALSE;
    BattleMon *m = GetBattleMon(flow, monId);
    if (m == NULL) return FALSE;
    return (GetBattleMonHeldItem(m) == 816u && BattleServerFlow_CanUseHeldItem(flow, monId));
}

u32 bb2_get_ripen_multiplier(BattleServerFlow *flow, u8 monId) {
    if (flow == NULL || monId >= 24) return 1u;
    BattleMon *m = GetBattleMon(flow, monId);
    if (m != NULL && GetBattleMonStat(m, BATTLEMON_EFFECTIVE_ABILITY) == 247u /* Ripen */) {
        return 2u;
    }
    return 1u;
}

void bb2_on_berry_consumed(BattleServerFlow *flow, BattleMon *mon, u16 item, u32 flag) {
    if (flow == NULL || mon == NULL || !PML_ItemIsBerry(item)) return;
    BattleEventVar_Push(0x7E31);
    BattleEventVar_SetConstValue(BATTLE_EVAR_MON, mon->core.monId);
    BattleEventVar_SetConstValue(BATTLE_EVAR_ITEM, item);
    BattleEventVar_SetConstValue(BATTLE_EVAR_NO_EFFECT_FLAG, (s32)flag);
    BattleEvent_CallHandlers(flow, BB2_BATTLE_EVENT_BERRY_CONSUMED);
    BattleEventVar_Pop(0x7E31);
}

void bb2_on_item_consumed_post(BattleServerFlow *flow, BattleMon *mon, u16 oldItem, u16 newItem, BOOL recordConsumed) {
    if (flow == NULL || mon == NULL) return;
    bb2_on_berry_consumed(flow, mon, oldItem, 0);
    (void)newItem;
    (void)recordConsumed;
}

void bb2_on_ball_throw_failed(BattleMon *mon, u16 item) {
    if (mon != NULL && mon->core.monId < 24) {
        u32 cid = mon->core.monId / 6u;
        if (cid < 4 && s_ballFetch[cid] == 0) {
            s_ballFetch[cid] = item;
        }
    }
}

BOOL bb2_is_gorilla_tactics_locked(BattleClient *client, BattleMon *mon, u16 move, BattleViewStringParam *param) {
    (void)client;
    if (mon == NULL || move == MOVE_STRUGGLE) return FALSE;
    if (GetBattleMonStat(mon, BATTLEMON_EFFECTIVE_ABILITY) == 255u /* Gorilla Tactics */) {
        BattleEventItem *item = BattleEvent_SeekItem(BATTLE_EVENT_FACTOR_ABILITY, GetMonID(mon));
        if (item != NULL && BattleEventItem_GetSubID(item) == 255u &&
            item->work[0] != 0 && (u16)item->work[0] != move) {
            if (param != NULL) {
                BattleView_StringParam_Setup(param, BATTLE_VIEW_STRING_STD, 0x64);
                BattleView_StringParam_AddArg(param, GetMonID(mon));
                BattleView_StringParam_AddArg(param, item->work[0]);
            }
            return TRUE;
        }
    }
    return FALSE;
}

void bb2_clear_gorilla_tactics_on_switch(BattleMon *mon) {
    if (mon == NULL) return;
    BattleEventItem *item = BattleEvent_SeekItem(BATTLE_EVENT_FACTOR_ABILITY, GetMonID(mon));
    if (item != NULL && BattleEventItem_GetSubID(item) == 255u) {
        item->work[0] = 0;
    }
}

BOOL bb2_is_assault_vest_blocked(BattleMon *mon, u16 move, BattleViewStringParam *param) {
    if (mon == NULL || move == MOVE_STRUGGLE) return FALSE;
    if (GetBattleMonHeldItem(mon) == 813u /* Assault Vest */ && !is_held_item_suppressed(mon) &&
        PML_MoveGetParam(move, MOVE_PARAM_CATEGORY) == MOVE_CATEGORY_STATUS) {
        if (param != NULL) {
            BattleView_StringParam_Setup(param, BATTLE_VIEW_STRING_STD, 0x67);
            BattleView_StringParam_AddArg(param, GetMonID(mon));
            BattleView_StringParam_AddArg(param, move);
        }
        return TRUE;
    }
    return FALSE;
}

/* ============================================================================
 * Level Cap & Exp. Share All
 * ============================================================================ */

/* Vol. II Johto smooth +2 ladder: Chuck 66 -> Jasmine 68 -> Morty 70 -> Falkner 72 ->
 * Bugsy 74 -> Pryce 76 -> Whitney 78 -> Clair & Radio Tower 80 -> Act III / Lance 90 */
static const uint8_t kJohtoBaseCaps[9] = { 66u, 68u, 70u, 72u, 74u, 76u, 78u, 80u, 90u };

static u32 count_johto_badges(EventWork *ew) {
    u32 jb = 0u;
    for (u16 f = 0x3F62u; f <= 0x3F69u; ++f) {
        if (EventWork_FlagGet(ew, f)) {
            ++jb;
        }
    }
    return jb;
}

u32 bb2_battle_get_post_unova_cap(bool is_unwritten_base) {
    if (!is_unwritten_base) {
        return 0u; /* Vol. I keeps Base BB2 v1.1.0 level caps verbatim (no Johto cap override). */
    }
    SaveControl *sc = SaveControl_GetInstance();
    if (sc == NULL) {
        return 0u;
    }
    EventWork *ew = getConstDataBlock(sc);
    if (ew == NULL || !EventWork_FlagGet(ew, 0x0960u)) {
        return 0u;
    }
    /* Post-Unova Champion: keep Vol. II Level Caps ON continuously through Johto Gyms,
     * Johto League & Mt. Silver Red (matches nds/payload/difficulty_rules.c). */
    if (EventWork_FlagGet(ew, 0x3211u)) {
        return 100u; /* Mt. Silver Red defeated -> Lv 100 cap */
    }
    /* Flag 0x352B = Johto Hall of Fame (scr_1693, checked by Mt. Silver gate scr_1695) -> Red cap 95 (shared Normal & Challenge) */
    if (EventWork_FlagGet(ew, 0x352Bu)) {
        return 95u;
    }
    u32 jb = count_johto_badges(ew);
    u32 jcap = (u32)kJohtoBaseCaps[jb];
    /* Work 0x5182 >= 1 = Johto Victory Road Silver #3 (tr_1260, Ace Lv 88) defeated -> Indigo Plateau cap 90 */
    if (jb >= 8u) {
        uint16_t *vr_done = bb2_event_work_get_work_ptr(0x5182u);
        if (vr_done == NULL || *vr_done == 0u) {
            jcap = 87u;
        }
    }
    return jcap;
}

void bb2_battle_apply_tr3d_scaling(u32 trainerId, PokemonParty *party, bool is_unwritten_base) {
    if (party == NULL || !is_unwritten_base) {
        return;
    }
    /* Dynamic Level Scaling for ALL Nonlinear Johto Act II Gyms, Routes, Dungeons, Rocket HQ, Lyra & Silver #2 */
    s32 j_lv_delta = 0;
    if (trainerId >= 1002u && trainerId <= 1266u) {
        static const u16 kAct2Gyms[18][3] = {
            { 1002u, 1010u, 72u }, /* Routes 32/34/35/36 Act II early trainers (excl. Act I Route 37 tr_1011/1013/1014/1074) */
            { 1016u, 1016u, 74u }, /* Route 46 Act II trainer */
            { 1018u, 1021u, 74u }, /* Route 42/43 & Lake of Rage trainers */
            { 1023u, 1027u, 78u }, /* Route 44 Elites (Lois, Phil, Edgar, Cybil, Allen) */
            { 1075u, 1081u, 72u }, /* Sprout Tower (Sages + Elder Li; excl. Act I Route 37 tr_1074) */
            { 1084u, 1103u, 72u }, /* Violet Gym (Falkner + 2) + Route 32 / Union Cave / Route 33 */
            { 1104u, 1108u, 74u }, /* Azalea Gym (Bugsy + 4 incl. Twins tr_1107) */
            { 1109u, 1112u, 72u }, /* Slowpoke Well Team Flare & Admin Mable (excl. tr_1113 Act I Lyra) */
            { 1114u, 1117u, 72u }, /* Slowpoke Well Team Rocket */
            { 1118u, 1136u, 74u }, /* Route 34 / 35 / National Park / Route 36 */
            { 1137u, 1141u, 78u }, /* Goldenrod Gym (Whitney + 4) */
            { 1142u, 1147u, 74u }, /* Goldenrod Tunnel & Team Flare Admin Bryony */
            { 1148u, 1185u, 76u }, /* Mahogany Gym (Pryce + 5) + Routes 42/43/44/45 + Mahogany Rocket HQ + Xerosic/Calem/Aliana */
            { 1205u, 1234u, 80u }, /* Lake of Rage Rocket HQ / Proton + Blackthorn Gym (Clair + 5) + Radio Tower Grunts/Bryony */
            { 1240u, 1241u, 76u }, /* Route 46 Camper Ted & Picnicker Erin */
            { 1244u, 1251u, 80u }, /* Silver #2, Underground Grunts & Blackthorn Lyra (excl. Act III Bell Tower tr_1252/1253) */
            { 1256u, 1259u, 76u }, /* Mt. Mortar & Black Belt Kiyo */
            { 1263u, 1266u, 76u }, /* Route 47 / 48 coastal trainers */
        };
        u32 base_cap = 0u;
        for (u32 g = 0u; g < 18u; ++g) {
            if (trainerId >= kAct2Gyms[g][0] && trainerId <= kAct2Gyms[g][1]) {
                base_cap = kAct2Gyms[g][2];
                break;
            }
        }
        if (base_cap != 0u) {
            SaveControl *sc = SaveControl_GetInstance();
            EventWork *ew = (sc != NULL) ? getConstDataBlock(sc) : NULL;
            if (ew != NULL && EventWork_FlagGet(ew, 0x0960u)) {
                u32 jb = count_johto_badges(ew);
                if (jb >= 3u) {
                    /* Clamp jb >= 8 to 7 (Cap 80) so skipped Act II trainers never snap back to delta=0 post-8th-badge. */
                    u32 eff_jb = (jb > 7u) ? 7u : jb;
                    j_lv_delta = (s32)kJohtoBaseCaps[eff_jb] - (s32)base_cap;
                }
            }
        }
    }
    /* Dynamic Cap Clamp for Unova Postgame Black Tower / White Treehollow Boss Trainers (tr_183..202, 504..505).
     * Preserve Challenge Mode's native +4 zone bonus above the shared cap (up to Lv 100). */
    u32 bt_cap = ((trainerId >= 183u && trainerId <= 202u) || (trainerId >= 504u && trainerId <= 505u))
                     ? bb2_battle_get_level_cap()
                     : 0u;
    if (bt_cap != 0u && bb2_battle_get_difficulty_mode() == GAME_DIFFICULTY_CHALLENGE) {
        bt_cap += 4u;
        if (bt_cap > 100u) bt_cap = 100u;
    }
    if (j_lv_delta == 0 && bt_cap == 0u) {
        return;
    }
    u32 n = PokemonParty_GetPkmCount(party);
    for (u32 k = 0u; k < n; ++k) {
        PartyPkm *mon = PokemonParty_GetPkm(party, k);
        if (mon == NULL) continue;
        u32 cur_lv = PokemonParty_GetParam(mon, PKM_PARAM_LEVEL, NULL);
        s32 nl_s = (s32)cur_lv + j_lv_delta;
        if (nl_s < 1) nl_s = 1;
        u32 nl = (u32)nl_s;
        if (bt_cap != 0u && nl > bt_cap) nl = bt_cap;
        if (nl > 100u) nl = 100u;
        if (nl != cur_lv) {
            u16 sp = (u16)PokemonParty_GetParam(mon, PKM_PARAM_SPECIES, NULL);
            u16 fm = (u16)PokemonParty_GetParam(mon, PKM_PARAM_FORM, NULL);
            PokemonParty_SetParam(mon, PKM_PARAM_EXP, PML_UtilGetPkmLvExp(sp, fm, (u16)nl));
            PokemonParty_RecalcStats(mon);
            PokemonParty_SetParam(mon, PKM_PARAM_HP, PokemonParty_GetParam(mon, PKM_PARAM_MAX_HP, NULL));
        }
    }
}

u32 bb2_battle_get_level_cap(void) {
    u32 badgeMask = 0u;
    if (g_GameSystem != NULL) {
        GameData *gd = GSYS_GetGameData(g_GameSystem);
        if (gd != NULL) {
            TrainerCardSave *tc = getTrainerCardDataBlkAddress(gd);
            if (tc != NULL) {
                badgeMask = ((const u32 *)tc)[1];
            }
        }
    }
    return bb2_get_level_cap(badgeMask);
}

u32 bb2_apply_level_cap_and_get_level(BattleMon *mon, u32 *expInOut) {
    u32 lvl = GetBattleMonStat(mon, BATTLEMON_LEVEL);
    u32 cap = bb2_battle_get_level_cap();
    if (cap != 0u && cap < 100u) {
        bool is_unwritten_base = bb2_is_unwritten_base();
        if (is_unwritten_base ? (lvl > cap) : (lvl >= cap)) {
            return 100u;
        }
        /* Vol. II: Edge EXP (bank up to 1 below cap + 1). Vol. I: Base hard cap at exact cap (no Edge EXP). */
        u32 capExp = is_unwritten_base
            ? (PML_UtilGetPkmLvExp(mon->core.species, mon->form, (u16)(cap + 1u)) - 1u)
            : PML_UtilGetPkmLvExp(mon->core.species, mon->form, (u16)cap);
        if (mon->core.exp >= capExp) {
            return 100u;
        }
        if (expInOut != NULL) {
            u32 maxGain = capExp - mon->core.exp;
            if (*expInOut > maxGain) {
                *expInOut = maxGain;
            }
        }
    }
    return lvl;
}

void bb2_reset_exp_share_msg_flag(void) {
    s_expShareMsgShown = 0;
}

BOOL bb2_try_emit_bench_exp_msg(BattleServerCommandQueue *queue) {
    if (s_expShareMsgShown == 0) {
        s_expShareMsgShown = 1;
        BattleServerCommandQueue_PutMessage(queue, SC_MESSAGE_STD, 0xF5, SC_MESSAGE_ARG_END);
        return TRUE;
    }
    return FALSE;
}

BOOL bb2_can_evolve_by_level_now(PartyPkm *pkm) {
    if (pkm == NULL) return FALSE;
    u16 species = (u16)PokemonParty_GetParam(pkm, PKM_PARAM_SPECIES, NULL);
    u16 form = (u16)PokemonParty_GetParam(pkm, PKM_PARAM_FORM, NULL);
    u32 lvl = PokemonParty_GetParam(pkm, PKM_PARAM_LEVEL, NULL);
    u16 evoBuf[7 * 3];
    GFL_ArcSystemRead(evoBuf, ARCID_EVOLUTIONS, bb2_evo_get_form_file_id(species, form));
    for (u32 i = 0; i < 7u; i++) {
        u16 method = evoBuf[i * 3u + 0u];
        u16 param = evoBuf[i * 3u + 1u];
        u16 target = evoBuf[i * 3u + 2u];
        if (method == 4u /* EVO_LEVEL */ && target != 0 && param <= lvl) {
            return TRUE;
        }
    }
    return FALSE;
}

/* ============================================================================
 * SCN1 Native Wrapper: Heavy-Duty Boots (item 814) Hazard Immunity
 * ============================================================================ */

u8 bb2_scn1_get_hazard_target_side(u8 monId, BattleServerFlow *flow, u32 hazardKind) {
    (void)hazardKind;
    u8 side = GetSideFromMonID(monId);
    if (flow != NULL && monId < 24) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m != NULL && GetBattleMonHeldItem(m) == 814u /* Heavy-Duty Boots */ &&
            BattleServerFlow_CanUseHeldItem(flow, monId)) {
            return (u8)(side ^ 1u); /* Non-matching side -> skips entry hazard */
        }
    }
    return side;
}

/* ============================================================================
 * Persistent Charge (Gen 9)
 * ============================================================================ */

void bb2_charge_update_on_move_param(u8 monId, u16 moveId, u8 moveType) {
    if (monId >= 24) return;
    BattleEventItem *item = BattleEvent_SeekItem(BATTLE_EVENT_FACTOR_MOVE, monId);
    if (item != NULL && BattleEventItem_GetSubID(item) == MOVE_CHARGE && item->work[0] == 2) {
        item->work[1] = (moveId != MOVE_CHARGE && moveType == TYPE_ELECTRIC) ? 1 : 0;
    }
}

/* ============================================================================
 * Native C Gen 6-9 Ability & Item Handlers (replaces DS ARMv5 AL4 tables)
 * ============================================================================ */

static void bb2_handler_ate_type_pass2(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)flow; (void)work;
    if ((u8)BattleEventVar_GetValue(BATTLE_EVAR_MON) != monId) return;
    if ((u8)BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE) != TYPE_NORMAL) return;
    u16 ab = BattleEventItem_GetSubID(item);
    u8 newType = TYPE_NORMAL;
    if (ab == 182u) newType = BB2_TYPE_FAIRY;     /* Pixilate */
    else if (ab == 184u) newType = TYPE_FLYING;   /* Aerilate */
    else if (ab == 174u) newType = TYPE_ICE;      /* Refrigerate */
    else if (ab == 206u) newType = TYPE_ELECTRIC; /* Galvanize */
    if (newType != TYPE_NORMAL) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_MOVE_TYPE, newType);
    }
}

static void bb2_handler_ate_power(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if ((u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) != monId) return;
    u16 move = (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE);
    if (PML_MoveGetType(move) == TYPE_NORMAL) {
        BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x1333); /* 1.2x Gen 7+ */
    }
}

static const BattleEventHandlerEntry s_handlersAte[] = {
    { BB2_BATTLE_EVENT_GET_MOVE_PARAM_PASS2, bb2_handler_ate_type_pass2 },
    { BATTLE_EVENT_MOVE_POWER,               bb2_handler_ate_power },
};

static void bb2_handler_tough_claws(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if ((u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) != monId) return;
    u16 move = (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE);
    if (bb2_check_effective_contact(flow, move, monId)) {
        BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x14CD); /* 1.3x */
    }
}

static const BattleEventHandlerEntry s_handlersToughClaws[] = {
    { BATTLE_EVENT_MOVE_POWER, bb2_handler_tough_claws },
};

static void bb2_handler_fur_coat(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if ((u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) != monId) return;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MOVE_CATEGORY) == MOVE_CATEGORY_PHYSICAL) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x2000); /* 2.0x Def */
    }
}

static const BattleEventHandlerEntry s_handlersFurCoat[] = {
    { BATTLE_EVENT_TARGET_DEFENSE, bb2_handler_fur_coat },
};

static void bb2_handler_fluffy(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if ((u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) != monId) return;
    u8 atkId = (u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER);
    u16 move = (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE);
    if (bb2_check_effective_contact(flow, move, atkId)) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x0800); /* 0.5x */
    }
    if (BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE) == TYPE_FIRE) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x2000); /* 2.0x */
    }
}

static const BattleEventHandlerEntry s_handlersFluffy[] = {
    { BATTLE_EVENT_CALCULATION_DAMAGE, bb2_handler_fluffy },
};

static void bb2_handler_parental_bond(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if ((u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_NO_EFFECT_FLAG, 1);
    }
}

static const BattleEventHandlerEntry s_handlersParentalBond[] = {
    { BB2_BATTLE_EVENT_PARENTAL_BOND_CHECK, bb2_handler_parental_bond },
};

static void bb2_handler_aura(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)flow; (void)monId; (void)work;
    u16 ab = BattleEventItem_GetSubID(item);
    u32 bit = (ab == 186u) ? 1u : (ab == 187u ? 2u : 4u);
    u32 cur = (u32)BattleEventVar_GetValue(BATTLE_EVAR_FLAG);
    BattleEventVar_SetValue(BATTLE_EVAR_FLAG, (s32)(cur | bit));
}

static const BattleEventHandlerEntry s_handlersAura[] = {
    { BATTLE_EVENT_MOVE_POWER, bb2_handler_aura },
};

static void bb2_handler_primal_weather_in(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if ((u8)BattleEventVar_GetValue(BATTLE_EVAR_MON) != monId) return;
    u16 ab = BattleEventItem_GetSubID(item);
    u32 w = (ab == 190u) ? 1u : (ab == 189u ? 2u : 5u);
    u8 baseW = (ab == 190u) ? BTL_WEATHER_SUN : (ab == 189u ? BTL_WEATHER_RAIN : BTL_WEATHER_NONE);
    s_primal.weather = w;
    s_primal.flow = flow;
    s_primal.ownerMonId = monId;
    s_primal.transitioning = 1;
    BattleHandler_PushRun(flow, BATTLE_HANDLER_ABILITY_POPUP_ADD, monId);
    if (baseW != BTL_WEATHER_NONE) {
        ServerControl_ChangeWeatherCore(flow, baseW, 0xFF);
    }
    BattleHandler_PushRun(flow, BATTLE_HANDLER_ABILITY_POPUP_REMOVE, monId);
    s_primal.transitioning = 0;
}

static const BattleEventHandlerEntry s_handlersPrimalWeather[] = {
    { BATTLE_EVENT_MEMBER_IN,            bb2_handler_primal_weather_in },
    { BATTLE_EVENT_CHANGE_ABILITY_AFTER, bb2_handler_primal_weather_in },
};

static void bb2_handler_corrosion(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if ((u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_FLAG, 0);
    }
}

static const BattleEventHandlerEntry s_handlersCorrosion[] = {
    { BB2_BATTLE_EVENT_CORROSION_CHECK, bb2_handler_corrosion },
};

static void bb2_handler_disguise(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if ((u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) != monId) return;
    BattleMon *m = GetBattleMon(flow, monId);
    if (m == NULL || m->core.transformed || m->form != 0) return;
    u16 ab = BattleEventItem_GetSubID(item);
    if (ab == 248u /* Ice Face */) {
        u16 move = (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE);
        if (PML_MoveGetParam(move, MOVE_PARAM_CATEGORY) != MOVE_CATEGORY_PHYSICAL) return;
    }
    BattleEventVar_RewriteValue(BATTLE_EVAR_NO_EFFECT_FLAG, 1);
}

static const BattleEventHandlerEntry s_handlersDisguise[] = {
    { BB2_BATTLE_EVENT_DISGUISE_CHECK, bb2_handler_disguise },
};

static void bb2_handler_gorilla_tactics_atk(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if ((u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) != monId) return;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MOVE_CATEGORY) == MOVE_CATEGORY_PHYSICAL) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x1800); /* 1.5x Atk */
    }
}

static void bb2_handler_gorilla_tactics_lock(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow;
    if ((u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u16 move = (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE);
        if (move != MOVE_STRUGGLE && work[0] == 0) {
            work[0] = move;
        }
    }
}

static const BattleEventHandlerEntry s_handlersGorillaTactics[] = {
    { BATTLE_EVENT_ATTACK_POWER,        bb2_handler_gorilla_tactics_atk },
    { BATTLE_EVENT_MOVE_SEQUENCE_START, bb2_handler_gorilla_tactics_lock },
};

static void bb2_handler_unseen_fist(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if ((u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_NO_EFFECT_FLAG, 1);
    }
}

static const BattleEventHandlerEntry s_handlersUnseenFist[] = {
    { BB2_BATTLE_EVENT_PROTECT_BYPASS, bb2_handler_unseen_fist },
};

static void bb2_handler_slush_rush(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if ((u8)BattleEventVar_GetValue(BATTLE_EVAR_MON) != monId) return;
    if (ServerEvent_GetWeather(flow) == BTL_WEATHER_HAIL) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x2000);
    }
}

static const BattleEventHandlerEntry s_handlersSlushRush[] = {
    { BATTLE_EVENT_CALCULATION_SPEED, bb2_handler_slush_rush },
};

static void bb2_handler_tera_shell(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if ((u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) != monId) return;
    BattleMon *m = GetBattleMon(flow, monId);
    if (m != NULL && m->core.hp == m->core.maxHP && m->core.maxHP > 0) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_NO_EFFECT_FLAG, 1);
    }
}

static const BattleEventHandlerEntry s_handlersTeraShell[] = {
    { BB2_BATTLE_EVENT_TERA_SHELL_CHECK, bb2_handler_tera_shell },
};

static void bb2_handler_ruin(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)flow; (void)work;
    if (s_ruinCtx == NULL) return;
    u16 ab = BattleEventItem_GetSubID(item);
    /* 284=Tablets(Atk,bit1), 285=Sword(Def,bit2), 286=Vessel(SpA,bit4), 287=Beads(SpD,bit8) */
    u32 bit = (ab == 284u) ? 1u : (ab == 285u ? 2u : (ab == 286u ? 4u : 8u));
    s_ruinCtx->activeMask |= bit;
    if (s_ruinCtx->statMonId == monId) {
        s_ruinCtx->immuneMask |= bit;
    }
}

static const BattleEventHandlerEntry s_handlersRuin[] = {
    { BATTLE_EVENT_ATTACK_POWER,   bb2_handler_ruin },
    { BATTLE_EVENT_TARGET_DEFENSE, bb2_handler_ruin },
};

static void bb2_handler_pixie_plate(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if ((u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) != monId) return;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE) == BB2_TYPE_FAIRY) {
        BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x1333); /* 1.2x */
    }
}

static const BattleEventHandlerEntry s_handlersPixiePlate[] = {
    { BATTLE_EVENT_MOVE_POWER, bb2_handler_pixie_plate },
};

static void bb2_handler_assault_vest(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if ((u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) != monId) return;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MOVE_CATEGORY) == MOVE_CATEGORY_SPECIAL) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x1800); /* 1.5x SpD */
    }
}

static const BattleEventHandlerEntry s_handlersAssaultVest[] = {
    { BATTLE_EVENT_TARGET_DEFENSE, bb2_handler_assault_vest },
};

static void bb2_handler_safety_goggles_weather(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if ((u8)BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_FLAG, 1);
    }
}

static void bb2_handler_safety_goggles_powder(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if ((u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) != monId) return;
    u16 move = (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE);
    if (move == MOVE_POISON_POWDER || move == MOVE_STUN_SPORE || move == MOVE_SLEEP_POWDER ||
        move == MOVE_SPORE || move == MOVE_COTTON_SPORE || move == MOVE_RAGE_POWDER) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_NO_EFFECT_FLAG, 1);
    }
}

static const BattleEventHandlerEntry s_handlersSafetyGoggles[] = {
    { BATTLE_EVENT_CHECK_WEATHER_DAMAGE, bb2_handler_safety_goggles_weather },
    { BATTLE_EVENT_CHECK_NO_EFFECT_3, bb2_handler_safety_goggles_powder },
};

static void bb2_handler_battle_bond_shuriken(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (monId >= 24 || (u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) != monId) return;
    BattleMon *m = GetBattleMon(flow, monId);
    if (m == NULL || m->core.transformed || m->core.species != 712u || m->form != 3u) return;
    if (GetBattleMonStat(m, BATTLEMON_EFFECTIVE_ABILITY) != 210u) return;
    if ((u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE) != 594u /* Water Shuriken */) return;
    BattleEventVar_RewriteValue(BATTLE_EVAR_POWER, 20);
}

static void bb2_handler_battle_bond_ko(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (monId >= 24 || (u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) != monId) return;
    if ((s_battleBondMask & (1u << monId)) != 0u) return;
    BattleMon *m = GetBattleMon(flow, monId);
    if (m == NULL || m->core.transformed || m->core.species != 712u || m->core.hp == 0 || m->form != 2u) return;

    u32 targetCount = (u32)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_COUNT);
    BOOL koOpposing = FALSE;
    for (u32 i = 0; i < targetCount && i < 6u; i++) {
        u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1 + i);
        if (tid < 24 && !IsAllyMonID(monId, tid)) {
            BattleMon *t = GetBattleMon(flow, tid);
            if (t != NULL && t->core.hp == 0) {
                koOpposing = TRUE;
                break;
            }
        }
    }
    if (!koOpposing) return;

    BOOL oppAlive = FALSE;
    for (u8 oid = 0; oid < 24; oid++) {
        if (!IsAllyMonID(monId, oid)) {
            BattleMon *om = GetBattleMon(flow, oid);
            if (om != NULL && om->core.hp > 0) {
                oppAlive = TRUE;
                break;
            }
        }
    }
    if (!oppAlive) return;

    s_battleBondMask |= (1u << monId);
    BattleHandlerChangeFormParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_FORM, monId);
    if (p != NULL) {
        p->popup = 1;
        p->monIndex = monId;
        p->form = 3u; /* Ash-Greninja */
        BattleHandler_StringSetup(&p->string, BATTLE_VIEW_STRING_SET, 0xDE);
        BattleHandler_AddArg(&p->string, monId);
        BattleHandler_PopWork(flow, p);
    }
}

static const BattleEventHandlerEntry s_handlersBattleBond[] = {
    { BATTLE_EVENT_MOVE_BASE_POWER, bb2_handler_battle_bond_shuriken },
    { 0x83,                         bb2_handler_battle_bond_ko },
};

static void bb2_handler_dummy_noop(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)monId; (void)work;
}

static const BattleEventHandlerEntry s_handlersMarkerOnly[] = {
    { BATTLE_EVENT_ACTION_START, bb2_handler_dummy_noop },
};

BattleEventItem *bb2_ability_add_extra_item(BattleMon *mon, u16 ability, u8 monId, u32 pri, u32 subPri) {
    (void)mon;
    const BattleEventHandlerEntry *tbl = NULL;
    u32 count = 0;

    switch (ability) {
    case 174u: /* Refrigerate */
    case 182u: /* Pixilate */
    case 184u: /* Aerilate */
    case 206u: /* Galvanize */
        tbl = s_handlersAte; count = NELEMS(s_handlersAte); break;
    case 181u: /* Tough Claws */
        tbl = s_handlersToughClaws; count = NELEMS(s_handlersToughClaws); break;
    case 169u: /* Fur Coat */
        tbl = s_handlersFurCoat; count = NELEMS(s_handlersFurCoat); break;
    case 218u: /* Fluffy */
        tbl = s_handlersFluffy; count = NELEMS(s_handlersFluffy); break;
    case 185u: /* Parental Bond */
        tbl = s_handlersParentalBond; count = NELEMS(s_handlersParentalBond); break;
    case 186u: /* Dark Aura */
    case 187u: /* Fairy Aura */
    case 188u: /* Aura Break */
        tbl = s_handlersAura; count = NELEMS(s_handlersAura); break;
    case 189u: /* Primordial Sea */
    case 190u: /* Desolate Land */
    case 191u: /* Delta Stream */
        tbl = s_handlersPrimalWeather; count = NELEMS(s_handlersPrimalWeather); break;
    case 212u: /* Corrosion */
        tbl = s_handlersCorrosion; count = NELEMS(s_handlersCorrosion); break;
    case 209u: /* Disguise */
    case 248u: /* Ice Face */
        tbl = s_handlersDisguise; count = NELEMS(s_handlersDisguise); break;
    case 210u: /* Battle Bond */
        tbl = s_handlersBattleBond; count = NELEMS(s_handlersBattleBond); break;
    case 255u: /* Gorilla Tactics */
        tbl = s_handlersGorillaTactics; count = NELEMS(s_handlersGorillaTactics); break;
    case 260u: /* Unseen Fist */
        tbl = s_handlersUnseenFist; count = NELEMS(s_handlersUnseenFist); break;
    case 202u: /* Slush Rush */
        tbl = s_handlersSlushRush; count = NELEMS(s_handlersSlushRush); break;
    case 305u: /* Tera Shell */
        tbl = s_handlersTeraShell; count = NELEMS(s_handlersTeraShell); break;
    case 284u: /* Tablets of Ruin */
    case 285u: /* Sword of Ruin */
    case 286u: /* Vessel of Ruin */
    case 287u: /* Beads of Ruin */
        tbl = s_handlersRuin; count = NELEMS(s_handlersRuin); break;
    case 216u: /* Dancer */
    case 256u: /* Neutralizing Gas */
        tbl = s_handlersMarkerOnly; count = NELEMS(s_handlersMarkerOnly); break;
    default:
        return bb2_ability_add_extra_item_gen69(mon, ability, monId, pri, subPri);
    }

    BattleEventItem *item = BattleEvent_AddItem(BATTLE_EVENT_FACTOR_ABILITY, ability, pri, subPri, monId, tbl, count);
    if (ability == 216u && item != NULL) {
        item->work[0] = (s32)(++s_dancerSeq);
    }
    return item;
}

BattleEventItem *bb2_item_add_extra_item(BattleMon *mon, u16 itemId, u8 monId, u32 pri, u32 subPri) {
    (void)mon;
    const BattleEventHandlerEntry *tbl = NULL;
    u32 count = 0;

    switch (itemId) {
    case 798u: /* Pixie Plate */
        tbl = s_handlersPixiePlate; count = NELEMS(s_handlersPixiePlate); break;
    case 813u: /* Assault Vest */
        tbl = s_handlersAssaultVest; count = NELEMS(s_handlersAssaultVest); break;
    case 816u: /* Safety Goggles */
        tbl = s_handlersSafetyGoggles; count = NELEMS(s_handlersSafetyGoggles); break;
    default:
        return bb2_item_add_extra_item_gen69(mon, itemId, monId, pri, subPri);
    }

    return BattleEvent_AddItem(BATTLE_EVENT_FACTOR_ITEM, itemId, pri, subPri, monId, tbl, count);
}
