/*
 * bb2_battle_moves.c — Native 3DS Gen 6-9 Custom Move Handlers, Ability Handlers,
 * Terrain Engine (Electric / Grassy / Misty / Psychic), Sticky Web, Aurora Veil,
 * Salt Cure, Throat Chop, and Consecutive-Move Cooldowns for Boundless Black 2.
 */

#include "bb2_battle_moves.h"
#include "gym_field_rules.h"
#include "bb2_battle.h"

#include "battle/battle_event.h"
#include "battle/battle_field.h"
#include "battle/battle_handler.h"
#include "battle/battle_main.h"
#include "battle/battle_pokemon_param.h"
#include "battle/handler/handler_common.h"
#include "battle/server/server_calculation.h"
#include "battle/server/server_command.h"
#include "battle/server/server_flow.h"
#include "battle/view/view_core.h"
#include "constants/battle.h"
#include "constants/types.h"
#include "pml/pml_item.h"
#include "pml/pml_move_tool.h"

/* Official BB2 Bank 18 (SC_MESSAGE_SET) & Bank 19 (SC_MESSAGE_STD) message IDs */
#define MSG18_PROTECT_SELF          0x0205u
#define MSG18_LASER_FOCUS           0x0268u
#define MSG18_SMACK_DOWN            0x0468u
#define MSG18_GEOMANCY_CHARGE       0x0487u
#define MSG18_THROAT_CHOP_BLOCK     0x048Au
#define MSG18_SPECTRAL_THIEF        0x048Du
#define MSG18_NO_RETREAT            0x0490u
#define MSG18_CANT_USE_TWICE        0x0496u
#define MSG18_ELECTRO_SHOT_CHARGE   0x049Cu
#define MSG18_ELEC_TERRAIN_SLEEP    0x04A2u
#define MSG18_MISTY_TERRAIN_PROTECT 0x04A5u
#define MSG18_PSYCHIC_TERRAIN_BLOCK 0x04A8u
#define MSG18_STICKY_WEB_CAUGHT     0x04ABu
#define MSG18_BELCH_NO_BERRY        0x04AEu
#define MSG18_SALT_CURE_START       0x04B1u
#define MSG18_SALT_CURE_HURT        0x04B4u
#define MSG18_SYRUP_BOMB_START      0x04B7u

#define MSG19_PARADOX_STAT_BASE     0x00DDu /* 0xDD..0xE1: Atk, Def, SpA, SpD, Spe */
#define MSG19_ELEC_TERRAIN_START    0x00E2u
#define MSG19_ELEC_TERRAIN_END      0x00E3u
#define MSG19_GRASSY_TERRAIN_START  0x00E4u
#define MSG19_GRASSY_TERRAIN_END    0x00E5u
#define MSG19_MISTY_TERRAIN_START   0x00E6u
#define MSG19_MISTY_TERRAIN_END     0x00E7u
#define MSG19_PSYCHIC_TERRAIN_START 0x00E8u
#define MSG19_PSYCHIC_TERRAIN_END   0x00E9u
#define MSG19_SUPREME_OVERLORD      0x00FAu
#define MSG19_AURORA_VEIL_ALLY      0x0100u
#define MSG19_AURORA_VEIL_FOE       0x0101u
#define MSG19_AURORA_VEIL_ALLY_END  0x0102u
#define MSG19_AURORA_VEIL_FOE_END   0x0103u
#define MSG19_STICKY_WEB_ALLY       0x0104u
#define MSG19_STICKY_WEB_FOE        0x0105u
#define MSG19_STICKY_WEB_ALLY_END   0x0106u
#define MSG19_STICKY_WEB_FOE_END    0x0107u

/* ROM-verified BB2 item IDs (a/0/0/2[64]) */
#ifndef ITEM_LIGHT_CLAY
#define ITEM_LIGHT_CLAY             269u
#endif
#define ITEM_BOOSTER_ENERGY         742u
#define ITEM_WELLSPRING_MASK        776u
#define ITEM_HEARTHFLAME_MASK       777u
#define ITEM_CORNERSTONE_MASK       778u
#define ITEM_TERRAIN_EXTENDER       803u
#define ITEM_HEAVY_DUTY_BOOTS       814u
#define ITEM_WEAKNESS_POLICY        815u
#define ITEM_ELECTRIC_SEED          819u
#define ITEM_PSYCHIC_SEED           820u
#define ITEM_MISTY_SEED             821u
#define ITEM_GRASSY_SEED            822u
#define ITEM_MIRROR_HERB            824u

/* Per-battle field & mon tracking */
static Bb2TerrainKind sTerrainKind = BB2_TERRAIN_NONE;
static u8  sTerrainTurns = 0;
static u8  sStickyWebSide[2];
static u8  sAuroraVeilTurns[2];
static u32 sSaltCureMask = 0;
static u8  sThroatChopTurns[24];
static u8  sRageFistHits[24];
static u16 sCooldownMove[24];
static u32 sLastMoveFailedMask = 0;
static u32 sStatLoweredThisTurnMask = 0;
static u32 sIntrepidUsedMask = 0;
static u32 sDauntlessUsedMask = 0;
static u32 sNoRetreatMask = 0;
static u32 sGlaiveRushMask = 0;
static u32 sTarShotMask = 0;
static u32 sOctolockMask = 0;
static u32 sLaserFocusMask = 0;
static u32 sSupersweetUsedMask = 0;
static u32 sParadoxViaBoosterMask = 0;
static u32 sChargeBoostMask = 0;
static u32 sMoltenCoreBoostMask = 0;
static u32 sZeroToHeroSwitchedMask = 0;
static u32 sCommanderUsedMask = 0;
static u8  sSyrupBombTurns[24];
static u8  sParadoxStat[24]; /* 0=none, 1=Atk, 2=Def, 3=SpA, 4=SpD, 5=Spe */
static u16 sCudChewBerry[24];
static u16 sPreDamageHp[24];
static BOOL sMirrorHerbCopying = FALSE;

void bb2_moves_init_battle(void) {
    sTerrainKind = BB2_TERRAIN_NONE;
    sTerrainTurns = 0;
    sStickyWebSide[0] = 0;
    sStickyWebSide[1] = 0;
    sAuroraVeilTurns[0] = 0;
    sAuroraVeilTurns[1] = 0;
    sSaltCureMask = 0;
    sLastMoveFailedMask = 0;
    sStatLoweredThisTurnMask = 0;
    sIntrepidUsedMask = 0;
    sDauntlessUsedMask = 0;
    sNoRetreatMask = 0;
    sGlaiveRushMask = 0;
    sTarShotMask = 0;
    sOctolockMask = 0;
    sLaserFocusMask = 0;
    sSupersweetUsedMask = 0;
    sParadoxViaBoosterMask = 0;
    sChargeBoostMask = 0;
    sMoltenCoreBoostMask = 0;
    sZeroToHeroSwitchedMask = 0;
    sCommanderUsedMask = 0;
    sMirrorHerbCopying = FALSE;
    for (int i = 0; i < 24; i++) {
        sThroatChopTurns[i] = 0;
        sRageFistHits[i] = 0;
        sCooldownMove[i] = 0;
        sSyrupBombTurns[i] = 0;
        sParadoxStat[i] = 0;
        sCudChewBerry[i] = 0;
        sPreDamageHp[i] = 0;
    }
}

/* ============================================================================
 * Helpers: Move Classification & Grounded Checks
 * ============================================================================ */

static BOOL mon_is_grounded(BattleServerFlow *flow, BattleMon *mon) {
    if (!mon || IsFainted(mon)) return FALSE;
    return !BattleServerFlow_IsFloating(flow, GetMonID(mon));
}

static BOOL is_bite_move(u16 m) {
    switch (m) {
    case 44: case 158: case 242: case 305: case 422: case 423: case 424:
    case 622: /* Aqua Fang */ case 706: /* Psychic Fangs */ case 746: /* Jaw Lock */
    case 754: /* Bolt Beak */ case 755: /* Fishious Rend */
        return TRUE;
    default: return FALSE;
    }
}

static BOOL is_pulse_move(u16 m) {
    switch (m) {
    case 352: /* Water Pulse */ case 396: /* Aura Sphere */ case 399: /* Dark Pulse */
    case 406: /* Dragon Pulse */ case 505: /* Heal Pulse */ case 618: /* Origin Pulse */
    case 805: /* Terrain Pulse */
        return TRUE;
    default: return FALSE;
    }
}

static BOOL is_slicing_move(u16 m) {
    switch (m) {
    case 15: /* Cut */ case 75: /* Razor Leaf */ case 163: /* Slash */
    case 210: /* Fury Cutter */ case 332: /* Aerial Ace */ case 348: /* Leaf Blade */
    case 400: /* Night Slash */ case 403: /* Air Slash */ case 404: /* X-Scissor */
    case 427: /* Psycho Cut */ case 440: /* Cross Poison */ case 533: /* Sacred Sword */
    case 534: /* Razor Shell */ case 548: /* Secret Sword */ case 628: /* Sonic Slash */
    case 669: /* Solar Blade */ case 781: /* Behemoth Blade */ case 830: /* Stone Axe */
    case 845: /* Ceaseless Edge */ case 860: /* Population Bomb */ case 869: /* Kowtow Cleave */
    case 875: /* Psyblade */ case 891: /* Bitter Blade */ case 895: /* Aqua Cutter */
    case 910: /* Mighty Cleave */ case 911: /* Tachyon Cutter */
        return TRUE;
    default: return FALSE;
    }
}

static BOOL is_ball_bomb_move(u16 m) {
    switch (m) {
    case 121: case 140: case 188: case 192: case 199: case 247: case 311:
    case 331: case 350: case 360: case 396: case 402: case 411: case 412:
    case 426: case 443: case 465: case 486: case 491: case 536: case 545:
    case 676: /* Pollen Puff */ case 780: /* Pyro Ball */ case 903: /* Syrup Bomb */
        return TRUE;
    default: return FALSE;
    }
}

static BOOL is_wind_move(u16 m) {
    switch (m) {
    case 16: case 18: case 59: case 196: case 239: case 257: case 314:
    case 366: case 466: case 542: case 572: /* Petal Blizzard */ case 584: /* Fairy Wind */
    case 846: /* Bleakwind Storm */ case 847: /* Wildbolt Storm */ case 848: /* Sandsear Storm */
    case 831: /* Springtide Storm */
        return TRUE;
    default: return FALSE;
    }
}

static BOOL is_sound_move(u16 m) {
    return gfr_is_sound_move(m, (uint8_t)(getMoveFlag(m, 8) != 0)) ? TRUE : FALSE;
}

static BOOL is_healing_move(u16 m) {
    switch (m) {
    case 71: case 72: case 105: case 135: case 141: case 156: case 202:
    case 208: case 234: case 235: case 236: case 273: case 275: case 303:
    case 355: case 409: case 456: case 505: case 532: case 570: case 577:
    case 613: case 659: case 666: case 668: case 733: case 791: case 816:
    case 891: case 902:
        return TRUE;
    default: return FALSE;
    }
}

static u32 count_fainted_allies(BattleServerFlow *flow, u8 monId) {
    u32 fainted = 0;
    for (u8 id = 0; id < 24; id++) {
        if (id != monId && IsAllyMonID(monId, id)) {
            BattleMon *pm = GetBattleMon(flow, id);
            if (pm && IsFainted(pm)) fainted++;
        }
    }
    return fainted;
}

static void push_stat_change(BattleServerFlow *flow, u8 monId, u8 targetId, u8 stat, s8 change, BOOL popup) {
    BattleHandlerStatChangeParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_STAT_CHANGE, monId);
    if (!p) return;
    p->popup = popup ? 1 : 0;
    p->count = 1;
    p->monIds[0] = targetId;
    p->stat = stat;
    p->change = change;
    BattleHandler_PopWork(flow, p);
}

static void push_std_msg(BattleServerFlow *flow, u16 msgId) {
    BattleServerCommandQueue_PutMessage(flow->queue, SC_MESSAGE_STD, msgId, SC_MESSAGE_ARG_END);
}

static void push_handler_std_msg(BattleServerFlow *flow, u8 monId, u16 msgId) {
    BattleHandlerMessageParam *mp = BattleHandler_PushWork(flow, BATTLE_HANDLER_MESSAGE, monId);
    if (mp) {
        BattleHandler_StringSetup(&mp->string, BATTLE_VIEW_STRING_STD, msgId);
        BattleHandler_PopWork(flow, mp);
    }
}

static void push_handler_set_msg1(BattleServerFlow *flow, u8 monId, u16 msgId, u32 arg0) {
    BattleHandlerMessageParam *mp = BattleHandler_PushWork(flow, BATTLE_HANDLER_MESSAGE, monId);
    if (mp) {
        BattleHandler_StringSetup(&mp->string, BATTLE_VIEW_STRING_SET, msgId);
        BattleHandler_AddArg(&mp->string, arg0);
        BattleHandler_PopWork(flow, mp);
    }
}

static void push_ability_std_msg(BattleServerFlow *flow, u8 monId, u16 msgId) {
    BattleHandler_PushRun(flow, BATTLE_HANDLER_ABILITY_POPUP_ADD, monId);
    push_handler_std_msg(flow, monId, msgId);
    BattleHandler_PushRun(flow, BATTLE_HANDLER_ABILITY_POPUP_REMOVE, monId);
}

static void push_set_msg1(BattleServerFlow *flow, u16 msgId, u32 arg0) {
    BattleServerCommandQueue_PutMessage(flow->queue, SC_MESSAGE_SET, msgId, arg0, SC_MESSAGE_ARG_END);
}

static void push_set_msg2(BattleServerFlow *flow, u16 msgId, u32 arg0, u32 arg1) {
    BattleServerCommandQueue_PutMessage(flow->queue, SC_MESSAGE_SET, msgId, arg0, arg1, SC_MESSAGE_ARG_END);
}

static void push_consume_item(BattleServerFlow *flow, u8 monId) {
    BattleHandlerConsumeItemParam *cp = BattleHandler_PushWork(flow, BATTLE_HANDLER_CONSUME_ITEM, monId);
    if (cp) {
        cp->monIndex = monId;
        BattleHandler_PopWork(flow, cp);
    }
}

static u8 find_highest_raw_stat(const BattleMon *m) {
    if (!m) return 1;
    static const u8 kStats[5] = { 1, 2, 3, 4, 5 };
    static const u8 kParams[5] = {
        BATTLEMON_ATTACK, BATTLEMON_DEFENSE, BATTLEMON_SP_ATTACK, BATTLEMON_SP_DEFENSE, BATTLEMON_SPEED
    };
    u32 best = 0;
    u8 stat = 1;
    for (int k = 0; k < 5; k++) {
        u32 v = (u32)RawBattleMonStat(m, kParams[k]);
        if (v > best) {
            best = v;
            stat = kStats[k];
        }
    }
    return stat;
}

static void try_trigger_terrain_seed(BattleServerFlow *flow, BattleMon *m) {
    if (!flow || !m || IsFainted(m) || sTerrainKind == BB2_TERRAIN_NONE) return;
    u8 monId = GetMonID(m);
    if (!BattleServerFlow_CanUseHeldItem(flow, monId)) return;
    u16 item = GetBattleMonHeldItem(m);
    u8 boostStat = 0;
    if (item == ITEM_ELECTRIC_SEED && sTerrainKind == BB2_TERRAIN_ELECTRIC) boostStat = 2 /* Def */;
    else if (item == ITEM_GRASSY_SEED && sTerrainKind == BB2_TERRAIN_GRASSY) boostStat = 2 /* Def */;
    else if (item == ITEM_PSYCHIC_SEED && sTerrainKind == BB2_TERRAIN_PSYCHIC) boostStat = 4 /* SpD */;
    else if (item == ITEM_MISTY_SEED && sTerrainKind == BB2_TERRAIN_MISTY) boostStat = 4 /* SpD */;
    if (boostStat != 0) {
        push_consume_item(flow, monId);
        push_stat_change(flow, monId, monId, boostStat, 1, FALSE);
    }
}

static void try_trigger_paradox(BattleServerFlow *flow, BattleMon *m) {
    if (!flow || !m || IsFainted(m)) return;
    u8 monId = GetMonID(m);
    if (monId >= 24) return;
    u16 ab = (u16)GetBattleMonStat(m, BATTLEMON_EFFECTIVE_ABILITY);
    if (ab != 281u /* Protosynthesis */ && ab != 282u /* Quark Drive */) return;

    BOOL fieldActive = (ab == 281u)
        ? (bb2_get_weather_with_sun_override(flow, monId, FALSE) == BTL_WEATHER_SUN)
        : (sTerrainKind == BB2_TERRAIN_ELECTRIC);

    if (fieldActive) {
        if (sParadoxStat[monId] == 0) {
            u8 st = find_highest_raw_stat(m);
            sParadoxStat[monId] = st;
            push_ability_std_msg(flow, monId, (u16)(MSG19_PARADOX_STAT_BASE + (st - 1u)));
        }
    } else if (sParadoxStat[monId] == 0 && GetBattleMonHeldItem(m) == ITEM_BOOSTER_ENERGY &&
               BattleServerFlow_CanUseHeldItem(flow, monId)) {
        u8 st = find_highest_raw_stat(m);
        sParadoxStat[monId] = st;
        sParadoxViaBoosterMask |= (1u << monId);
        push_consume_item(flow, monId);
        push_ability_std_msg(flow, monId, (u16)(MSG19_PARADOX_STAT_BASE + (st - 1u)));
    }
}

static void try_trigger_mimicry(BattleServerFlow *flow, BattleMon *m) {
    if (!flow || !m || IsFainted(m)) return;
    u8 monId = GetMonID(m);
    if ((u16)GetBattleMonStat(m, BATTLEMON_EFFECTIVE_ABILITY) != 250u /* Mimicry */) return;
    if (sTerrainKind == BB2_TERRAIN_NONE) return;
    u8 t = TYPE_ELECTRIC;
    if (sTerrainKind == BB2_TERRAIN_GRASSY) t = TYPE_GRASS;
    else if (sTerrainKind == BB2_TERRAIN_MISTY) t = BB2_TYPE_FAIRY;
    else if (sTerrainKind == BB2_TERRAIN_PSYCHIC) t = TYPE_PSYCHIC;
    if (!DoesMonHaveType(m, t)) {
        BattleHandler_PushRun(flow, BATTLE_HANDLER_ABILITY_POPUP_ADD, monId);
        BattleHandlerChangeTypeParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_TYPE, monId);
        if (p) {
            p->monIndex = monId;
            p->type = PokemonTypePair_MakeMonotype(t);
            BattleHandler_PopWork(flow, p);
        }
        BattleHandler_PushRun(flow, BATTLE_HANDLER_ABILITY_POPUP_REMOVE, monId);
    }
}

/* ============================================================================
 * 1. Terrain & Field/Side Effect Engine
 * ============================================================================ */

Bb2TerrainKind bb2_terrain_get(void) {
    return sTerrainKind;
}

BOOL bb2_aurora_veil_is_active(u8 side) {
    return (side < 2 && sAuroraVeilTurns[side] > 0) ? TRUE : FALSE;
}

static u32 live_side_state(BattleServerFlow *flow, u8 side) {
    return (BattleServerFlow_IsSideEffectSet(flow, side, SIDE_CONDITION_REFLECT) ? 1u : 0u)
         | (BattleServerFlow_IsSideEffectSet(flow, side, SIDE_CONDITION_LIGHT_SCREEN) ? 2u : 0u)
         | (BattleServerFlow_IsSideEffectSet(flow, side, SIDE_CONDITION_TAILWIND) ? 4u : 0u)
         | (BattleServerFlow_IsSideEffectSet(flow, side, SIDE_CONDITION_STEALTH_ROCK) ? 8u : 0u)
         | (bb2_aurora_veil_is_active(side) ? 16u : 0u)
         | (sStickyWebSide[side] ? 32u : 0u)
         | ((BattleServerFlow_GetSideEffectLayers(flow, side, SIDE_CONDITION_SPIKES) & 3u) << 6)
         | ((BattleServerFlow_GetSideEffectLayers(flow, side, SIDE_CONDITION_TOXIC_SPIKES) & 3u) << 8);
}

u32 BB2_LiveFieldState(BattleServerFlow *flow, u8 side) {
    return (1u << 24) | (u32)bb2_terrain_get() | (live_side_state(flow, side) << 4)
         | (live_side_state(flow, side ^ 1u) << 14);
}

BOOL bb2_sticky_web_is_active(u8 side) {
    return (side < 2 && sStickyWebSide[side] != 0) ? TRUE : FALSE;
}

void bb2_sticky_web_clear(BattleServerFlow *flow, u8 side) {
    if (side < 2 && sStickyWebSide[side]) {
        sStickyWebSide[side] = 0;
        if (flow) {
            push_std_msg(flow, side == 0 ? MSG19_STICKY_WEB_ALLY_END : MSG19_STICKY_WEB_FOE_END);
        }
    }
}

void bb2_aurora_veil_clear(BattleServerFlow *flow, u8 side) {
    if (side < 2 && sAuroraVeilTurns[side] > 0) {
        sAuroraVeilTurns[side] = 0;
        if (flow) {
            push_std_msg(flow, side == 0 ? MSG19_AURORA_VEIL_ALLY_END : MSG19_AURORA_VEIL_FOE_END);
        }
    }
}

static void bb2_terrain_set_ex(BattleServerFlow *flow, Bb2TerrainKind kind, u8 setterMonId, BOOL showPopup) {
    if (!flow || kind == BB2_TERRAIN_NONE) return;
    if (showPopup && sTerrainKind == kind) return;
    u8 turns = 5;
    if (setterMonId < 24) {
        BattleMon *m = GetBattleMon(flow, setterMonId);
        if (m && GetBattleMonHeldItem(m) == ITEM_TERRAIN_EXTENDER) {
            turns = 8;
        }
    }
    sTerrainKind = kind;
    /* A Gym opens before send-out. Member-in handles seeds and abilities,
     * and the field banner announces the terrain after both leads appear. */
    if (setterMonId == 0xff) {
        sTerrainTurns = 0;
        return;
    }
    sTerrainTurns = turns;
    u16 msg = MSG19_ELEC_TERRAIN_START;
    if (kind == BB2_TERRAIN_GRASSY) msg = MSG19_GRASSY_TERRAIN_START;
    else if (kind == BB2_TERRAIN_MISTY) msg = MSG19_MISTY_TERRAIN_START;
    else if (kind == BB2_TERRAIN_PSYCHIC) msg = MSG19_PSYCHIC_TERRAIN_START;
    if (showPopup && setterMonId < 24) {
        push_ability_std_msg(flow, setterMonId, msg);
    } else if (setterMonId < 24) {
        push_handler_std_msg(flow, setterMonId, msg);
    } else {
        push_std_msg(flow, msg);
    }

    /* Immediately trigger Terrain Seeds, Quark Drive, and Mimicry on active mons */
    for (u8 id = 0; id < 24; id++) {
        if (!DoesBattleMonExist(&flow->positionPokemon, id)) continue;
        BattleMon *am = GetBattleMon(flow, id);
        if (!am || IsFainted(am)) continue;
        try_trigger_terrain_seed(flow, am);
        try_trigger_paradox(flow, am);
        try_trigger_mimicry(flow, am);
    }
}

void bb2_terrain_set(BattleServerFlow *flow, Bb2TerrainKind kind, u8 setterMonId) {
    bb2_terrain_set_ex(flow, kind, setterMonId, FALSE);
}

void bb2_terrain_clear(BattleServerFlow *flow) {
    if (sTerrainKind == BB2_TERRAIN_NONE) return;
    Bb2TerrainKind old = sTerrainKind;
    sTerrainKind = BB2_TERRAIN_NONE;
    sTerrainTurns = 0;
    if (!flow) return;
    u16 msg = MSG19_ELEC_TERRAIN_END;
    if (old == BB2_TERRAIN_GRASSY) msg = MSG19_GRASSY_TERRAIN_END;
    else if (old == BB2_TERRAIN_MISTY) msg = MSG19_MISTY_TERRAIN_END;
    else if (old == BB2_TERRAIN_PSYCHIC) msg = MSG19_PSYCHIC_TERRAIN_END;
    push_std_msg(flow, msg);
}

BOOL bb2_terrain_blocks_status(BattleServerFlow *flow, BattleMon *target, u32 condition) {
    if (!flow || !target || !mon_is_grounded(flow, target)) return FALSE;
    if (sTerrainKind == BB2_TERRAIN_ELECTRIC && condition == CONDITION_SLEEP) {
        push_set_msg1(flow, MSG18_ELEC_TERRAIN_SLEEP, GetMonID(target));
        return TRUE;
    }
    if (sTerrainKind == BB2_TERRAIN_MISTY &&
        (condition == CONDITION_PARALYSIS || condition == CONDITION_SLEEP ||
         condition == CONDITION_FREEZE || condition == CONDITION_BURN ||
         condition == CONDITION_POISON || condition == CONDITION_CONFUSION)) {
        push_set_msg1(flow, MSG18_MISTY_TERRAIN_PROTECT, GetMonID(target));
        return TRUE;
    }
    return FALSE;
}

BOOL bb2_terrain_blocks_priority_move(BattleServerFlow *flow, BattleMon *attacker, BattleMon *target, s32 priority) {
    if (!flow || !attacker || !target || priority <= 0) return FALSE;
    if (IsAllyMonID(GetMonID(attacker), GetMonID(target))) return FALSE;
    if (sTerrainKind == BB2_TERRAIN_PSYCHIC && mon_is_grounded(flow, target)) {
        push_set_msg1(flow, MSG18_PSYCHIC_TERRAIN_BLOCK, GetMonID(target));
        return TRUE;
    }
    u16 ab = (u16)GetBattleMonStat(target, BATTLEMON_EFFECTIVE_ABILITY);
    if (ab == 214u /* Queenly Majesty */ || ab == 219u /* Dazzling */ || ab == 296u /* Armor Tail */) {
        return TRUE;
    }
    return FALSE;
}

void bb2_terrain_apply_damage_mods(BattleServerFlow *flow, BattleMon *attacker, BattleMon *defender, u16 moveId,
                                   u8 moveType, u32 *powerRatioInOut, u32 *dmgRatioInOut) {
    if (!flow || !attacker || !defender) return;
    if (sTerrainKind != BB2_TERRAIN_NONE) {
        if (mon_is_grounded(flow, attacker)) {
            if ((sTerrainKind == BB2_TERRAIN_ELECTRIC && moveType == TYPE_ELECTRIC) ||
                (sTerrainKind == BB2_TERRAIN_GRASSY && moveType == TYPE_GRASS) ||
                (sTerrainKind == BB2_TERRAIN_PSYCHIC && moveType == TYPE_PSYCHIC)) {
                if (powerRatioInOut) *powerRatioInOut = (*powerRatioInOut * 5325u) >> 12; /* 1.3x */
            }
        }
        if (mon_is_grounded(flow, defender)) {
            if (sTerrainKind == BB2_TERRAIN_MISTY && moveType == TYPE_DRAGON) {
                if (powerRatioInOut) *powerRatioInOut = (*powerRatioInOut * 2048u) >> 12; /* 0.5x */
            }
            if (sTerrainKind == BB2_TERRAIN_GRASSY && (moveId == 89u /* Earthquake */ || moveId == 222u /* Magnitude */ || moveId == 523u /* Bulldoze */)) {
                if (powerRatioInOut) *powerRatioInOut = (*powerRatioInOut * 2048u) >> 12; /* 0.5x */
            }
        }
    }
    /* Aurora Veil halving on defender's side */
    u8 defId = GetMonID(defender);
    u8 atkId = GetMonID(attacker);
    u8 defSide = GetSideFromMonID(defId);
    if (defSide < 2 && sAuroraVeilTurns[defSide] > 0 && dmgRatioInOut) {
        *dmgRatioInOut = (*dmgRatioInOut * 2048u) >> 12;
    }
    /* Glaive Rush: incoming moves deal 2x damage until attacker's next action */
    if (defId < 24 && (sGlaiveRushMask & (1u << defId)) != 0u && dmgRatioInOut) {
        *dmgRatioInOut = (*dmgRatioInOut * 8192u) >> 12;
    }
    /* Tar Shot: defender takes 2x damage from Fire-type moves */
    if (defId < 24 && (sTarShotMask & (1u << defId)) != 0u && moveType == TYPE_FIRE && dmgRatioInOut) {
        *dmgRatioInOut = (*dmgRatioInOut * 8192u) >> 12;
    }
    /* Wind Power / Electromorphosis charge boost: 2x next Electric attack */
    if (atkId < 24 && (sChargeBoostMask & (1u << atkId)) != 0u && moveType == TYPE_ELECTRIC && powerRatioInOut) {
        *powerRatioInOut = (*powerRatioInOut * 8192u) >> 12;
        sChargeBoostMask &= ~(1u << atkId);
    }
}

void bb2_moves_on_member_in(BattleServerFlow *flow, BattleMon *mon) {
    if (!flow || !mon || IsFainted(mon)) return;
    u8 monId = GetMonID(mon);
    u8 side = GetSideFromMonID(monId);

    /* Clear temporary switch-out flags */
    if (monId < 24) {
        sSaltCureMask &= ~(1u << monId);
        sThroatChopTurns[monId] = 0;
        sCooldownMove[monId] = 0;
        sNoRetreatMask &= ~(1u << monId);
        sGlaiveRushMask &= ~(1u << monId);
        sTarShotMask &= ~(1u << monId);
        sOctolockMask &= ~(1u << monId);
        sLaserFocusMask &= ~(1u << monId);
        sChargeBoostMask &= ~(1u << monId);
        sMoltenCoreBoostMask &= ~(1u << monId);
        sSyrupBombTurns[monId] = 0;
        sParadoxStat[monId] = 0;
        sParadoxViaBoosterMask &= ~(1u << monId);
        sCudChewBerry[monId] = 0;
        sPreDamageHp[monId] = mon->core.hp;
    }

    /* Sticky Web entry hazard on grounded non-Boots switch-ins */
    if (side < 2 && sStickyWebSide[side] && mon_is_grounded(flow, mon) &&
        GetBattleMonHeldItem(mon) != ITEM_HEAVY_DUTY_BOOTS) {
        push_set_msg1(flow, MSG18_STICKY_WEB_CAUGHT, monId);
        push_stat_change(flow, monId, monId, 5 /* Speed */, -1, FALSE);
    }

    /* Trigger Terrain Seeds, Paradox abilities, and Mimicry on switch-in */
    try_trigger_terrain_seed(flow, mon);
    try_trigger_paradox(flow, mon);
    try_trigger_mimicry(flow, mon);
}

void bb2_moves_on_damage_received(u8 defenderId) {
    if (defenderId < 24 && sRageFistHits[defenderId] < 6) {
        sRageFistHits[defenderId]++;
    }
}

void bb2_moves_on_turn_end(BattleServerFlow *flow) {
    if (!flow) return;
    sStatLoweredThisTurnMask = 0;

    /* Check if any active mon has Endless Nightmare (413) */
    u8 nightmareSideMask = 0;
    for (u8 id = 0; id < 24; id++) {
        if (!DoesBattleMonExist(&flow->positionPokemon, id)) continue;
        BattleMon *nm = GetBattleMon(flow, id);
        if (nm && !IsFainted(nm) && (u16)GetBattleMonStat(nm, BATTLEMON_EFFECTIVE_ABILITY) == 413u) {
            nightmareSideMask |= (u8)(1u << GetSideFromMonID(id));
        }
    }

    /* Grassy Terrain 1/16 heal, Salt Cure, Syrup Bomb, Octolock, Cud Chew, Endless Nightmare */
    for (u8 monId = 0; monId < 24; monId++) {
        if (!DoesBattleMonExist(&flow->positionPokemon, monId)) continue;
        BattleMon *m = GetBattleMon(flow, monId);
        if (!m || IsFainted(m)) continue;

        if (sTerrainKind == BB2_TERRAIN_GRASSY && mon_is_grounded(flow, m) && m->core.hp < m->core.maxHP) {
            u16 heal = (u16)(m->core.maxHP / 16u);
            if (heal == 0) heal = 1;
            BattleHandlerRecoverHPParam *hp = BattleHandler_PushWork(flow, BATTLE_HANDLER_RECOVER_HP, monId);
            if (hp) {
                hp->targetIndex = monId;
                hp->amount = heal;
                BattleHandler_PopWork(flow, hp);
            }
        }

        if ((sSaltCureMask & (1u << monId)) != 0u && !IsFainted(m)) {
            u32 div = (DoesMonHaveType(m, TYPE_WATER) || DoesMonHaveType(m, TYPE_STEEL)) ? 4u : 8u;
            u16 dmg = (u16)(m->core.maxHP / div);
            if (dmg == 0) dmg = 1;
            BattleHandlerDamageParam *dp = BattleHandler_PushWork(flow, BATTLE_HANDLER_DAMAGE, monId);
            if (dp) {
                dp->targetIndex = monId;
                dp->amount = dmg;
                BattleHandler_StringSetup(&dp->string, BATTLE_VIEW_STRING_SET, MSG18_SALT_CURE_HURT);
                BattleHandler_AddArg(&dp->string, monId);
                BattleHandler_PopWork(flow, dp);
            }
        }

        /* Syrup Bomb: drops target Speed by 1 stage for 3 turns */
        if (sSyrupBombTurns[monId] > 0 && !IsFainted(m)) {
            sSyrupBombTurns[monId]--;
            push_stat_change(flow, monId, monId, 5 /* Speed */, -1, FALSE);
        }

        /* Octolock: drops target Def & SpD by 1 stage each turn while trapped */
        if ((sOctolockMask & (1u << monId)) != 0u && !IsFainted(m)) {
            push_stat_change(flow, monId, monId, 2 /* Def */, -1, FALSE);
            push_stat_change(flow, monId, monId, 4 /* SpD */, -1, FALSE);
        }

        /* Endless Nightmare (413): opposing mons lose 1/16 HP (1/8 if asleep) */
        u8 foeSideBit = (u8)(1u << GetOpposingSide(GetSideFromMonID(monId)));
        if ((nightmareSideMask & foeSideBit) != 0u && !IsFainted(m)) {
            u32 div = CheckCondition(m, CONDITION_SLEEP) ? 8u : 16u;
            u16 dmg = (u16)(m->core.maxHP / div);
            if (dmg == 0) dmg = 1;
            BattleHandlerDamageParam *dp = BattleHandler_PushWork(flow, BATTLE_HANDLER_DAMAGE, monId);
            if (dp) {
                dp->targetIndex = monId;
                dp->amount = dmg;
                BattleHandler_PopWork(flow, dp);
            }
        }

        /* Cud Chew (291): re-eat Berry consumed last turn */
        if (sCudChewBerry[monId] != 0u && !IsFainted(m) &&
            (u16)GetBattleMonStat(m, BATTLEMON_EFFECTIVE_ABILITY) == 291u) {
            u16 berry = sCudChewBerry[monId];
            sCudChewBerry[monId] = 0;
            BattleHandlerForceUseItemParam *fp = BattleHandler_PushWork(flow, BATTLE_HANDLER_FORCE_USE_ITEM, monId);
            if (fp) {
                fp->monIndex = monId;
                fp->item = berry;
                BattleHandler_PopWork(flow, fp);
            }
        }

        if (sThroatChopTurns[monId] > 0) {
            sThroatChopTurns[monId]--;
        }
        sPreDamageHp[monId] = m->core.hp;
    }

    /* Tick Terrain duration */
    if (sTerrainKind != BB2_TERRAIN_NONE && sTerrainTurns > 0) {
        if (--sTerrainTurns == 0) {
            bb2_terrain_clear(flow);
            /* Clear non-Booster Quark Drive boosts when Electric Terrain expires */
            for (u8 id = 0; id < 24; id++) {
                if ((sParadoxViaBoosterMask & (1u << id)) == 0u) {
                    BattleMon *qm = GetBattleMon(flow, id);
                    if (qm && (u16)GetBattleMonStat(qm, BATTLEMON_EFFECTIVE_ABILITY) == 282u) {
                        sParadoxStat[id] = 0;
                    }
                }
            }
        }
    }

    /* Tick Aurora Veil duration */
    for (u8 side = 0; side < 2; side++) {
        if (sAuroraVeilTurns[side] > 0) {
            if (--sAuroraVeilTurns[side] == 0) {
                push_std_msg(flow, side == 0 ? MSG19_AURORA_VEIL_ALLY_END : MSG19_AURORA_VEIL_FOE_END);
            }
        }
    }
}

BOOL bb2_move_is_blocked_by_cooldown_or_throat_chop(BattleServerFlow *flow, BattleMon *mon, u16 moveId,
                                                    u16 *outMsgId) {
    (void)flow;
    if (!mon) return FALSE;
    u8 monId = GetMonID(mon);
    if (monId >= 24) return FALSE;
    if (sThroatChopTurns[monId] > 0 && is_sound_move(moveId)) {
        if (outMsgId) *outMsgId = MSG18_THROAT_CHOP_BLOCK;
        return TRUE;
    }
    if ((moveId == 893u /* Gigaton Hammer */ || moveId == 901u /* Blood Moon */) &&
        sCooldownMove[monId] == moveId) {
        if (outMsgId) *outMsgId = MSG18_CANT_USE_TWICE;
        return TRUE;
    }
    return FALSE;
}

void bb2_moves_on_move_used(BattleMon *mon, u16 moveId, BOOL succeeded) {
    if (!mon) return;
    u8 monId = GetMonID(mon);
    if (monId >= 24) return;
    if (succeeded) {
        sLastMoveFailedMask &= ~(1u << monId);
        if (moveId != 862u /* Glaive Rush */) {
            sGlaiveRushMask &= ~(1u << monId);
        }
        if (moveId != 673u /* Laser Focus */) {
            sLaserFocusMask &= ~(1u << monId);
        }
        if (moveId == 893u || moveId == 901u) {
            sCooldownMove[monId] = moveId;
        } else {
            sCooldownMove[monId] = 0;
        }
    } else {
        sLastMoveFailedMask |= (1u << monId);
        sCooldownMove[monId] = 0;
    }
}

void bb2_moves_on_stat_change_applied(u8 monId, s32 change) {
    if (monId < 24 && change < 0) {
        sStatLoweredThisTurnMask |= (1u << monId);
    }
}

u32 bb2_moves_override_type_effectiveness(BattleServerFlow *flow, BattleMon *attacker, BattleMon *target,
                                          u16 moveId, u8 moveType, u8 defenseType, u32 effectiveness) {
    (void)flow; (void)attacker; (void)target; (void)moveType;
    if (moveId == 573u /* Freeze-Dry */ && defenseType == TYPE_WATER) {
        return TYPE_EFFECTIVENESS_DOUBLE;
    }
    if (moveId == 560u /* Flying Press */) {
        if (effectiveness == TYPE_EFFECTIVENESS_IMMUNE) {
            return TYPE_EFFECTIVENESS_IMMUNE;
        }
        u32 flyEff = bb2_check_type_effectiveness(TYPE_FLYING, defenseType);
        return GetTypeEffectivenessMultiplier(effectiveness, flyEff);
    }
    return effectiveness;
}

BOOL bb2_moves_ignores_floating(u16 moveId) {
    return (moveId == 614u /* Thousand Arrows */) ? TRUE : FALSE;
}

BOOL bb2_moves_is_laser_focus_active(u8 monId) {
    return (monId < 24 && (sLaserFocusMask & (1u << monId)) != 0u) ? TRUE : FALSE;
}

BOOL bb2_moves_is_glaive_rush_active(u8 monId) {
    return (monId < 24 && (sGlaiveRushMask & (1u << monId)) != 0u) ? TRUE : FALSE;
}

/* ============================================================================
 * 2. Gen 6-9 Custom Move Handlers (via MoveEvent_AddItem)
 * ============================================================================ */

static void mv_always_crit(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_CRITICAL_STAGE, 4);
    }
}
static const BattleEventHandlerEntry sMvAlwaysCrit[] = {
    { BATTLE_EVENT_CHECK_CRITICAL, mv_always_crit },
};

static void mv_thousand_arrows_ground(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u32 count = (u32)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_COUNT);
        for (u32 i = 0; i < count; i++) {
            u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1 + i);
            BattleMon *t = GetBattleMon(flow, tid);
            if (!t || IsFainted(t)) continue;
            if (BattleServerFlow_IsFloating(flow, tid) && !CheckCondition(t, CONDITION_SKY_DROP)) {
                BattleHandlerAddConditionParam *ap = BattleHandler_PushWork(flow, BATTLE_HANDLER_ADD_CONDITION, monId);
                if (ap) {
                    ap->targetIndex = tid;
                    ap->condition = CONDITION_SMACK_DOWN;
                    ap->value = MakeConditionPermanent();
                    BattleHandler_StringSetup(&ap->string, BATTLE_VIEW_STRING_SET, MSG18_SMACK_DOWN);
                    BattleHandler_AddArg(&ap->string, tid);
                    BattleHandler_PopWork(flow, ap);
                }
                if (CheckCondition(t, CONDITION_MAGNET_RISE)) {
                    BattleHandlerCureConditionParam *cp = BattleHandler_PushWork(flow, BATTLE_HANDLER_CURE_CONDITION, monId);
                    if (cp) {
                        cp->count = 1; cp->monIds[0] = tid; cp->useString = 1; cp->condition = CONDITION_MAGNET_RISE;
                        BattleHandler_PopWork(flow, cp);
                    }
                }
                if (CheckCondition(t, CONDITION_TELEKINESIS)) {
                    BattleHandlerCureConditionParam *cp = BattleHandler_PushWork(flow, BATTLE_HANDLER_CURE_CONDITION, monId);
                    if (cp) {
                        cp->count = 1; cp->monIds[0] = tid; cp->useString = 1; cp->condition = CONDITION_TELEKINESIS;
                        BattleHandler_PopWork(flow, cp);
                    }
                }
            }
        }
    }
}
static const BattleEventHandlerEntry sMvThousandArrows[] = {
    { 0x83, mv_thousand_arrows_ground },
};

static void mv_body_press_atk(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m) {
            u32 defStat = GetBattleMonStat(m, BATTLEMON_DEFENSE);
            BattleEventVar_RewriteValue(BATTLE_EVAR_ATTACK_POWER, defStat);
        }
    }
}
static const BattleEventHandlerEntry sMvBodyPress[] = {
    { BATTLE_EVENT_ATTACK_POWER, mv_body_press_atk },
};

static void mv_photon_geyser_cat(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m) {
            u32 atk = GetBattleMonStat(m, BATTLEMON_ATTACK);
            u32 spa = GetBattleMonStat(m, BATTLEMON_SP_ATTACK);
            if (atk > spa) {
                BattleEventVar_RewriteValue(BATTLE_EVAR_MOVE_CATEGORY, 1 /* Physical */);
            } else {
                BattleEventVar_RewriteValue(BATTLE_EVAR_MOVE_CATEGORY, 2 /* Special */);
            }
        }
    }
}
static const BattleEventHandlerEntry sMvAdaptiveCat[] = {
    { BATTLE_EVENT_GET_MOVE_PARAM, mv_photon_geyser_cat },
};

static void mv_se_boost_dmg(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_EFFECTIVENESS) >= 4) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 5461 /* 1.333x */);
    }
}
static const BattleEventHandlerEntry sMvSeBoost[] = {
    { BATTLE_EVENT_CALCULATION_DAMAGE, mv_se_boost_dmg },
};

static void mv_hydro_steam_power(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        bb2_get_weather_with_sun_override(flow, monId, FALSE) == BTL_WEATHER_SUN) {
        /* Counteract Sun's 0.5x Water penalty and turn it into 1.5x (3.0x relative to halved) */
        BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x3000);
    }
}
static const BattleEventHandlerEntry sMvHydroSteam[] = {
    { BATTLE_EVENT_MOVE_POWER, mv_hydro_steam_power },
};

static void mv_power_trip_bp(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m) {
            u32 boosts = 0;
            for (u32 st = 1; st <= 7; st++) {
                s32 v = (s32)GetBattleMonStat(m, BATTLEMON_ATTACK_STAGE + st - 1) - 6;
                if (v > 0) boosts += (u32)v;
            }
            BattleEventVar_RewriteValue(BATTLE_EVAR_POWER, 20u + boosts * 20u);
        }
    }
}
static const BattleEventHandlerEntry sMvPowerTrip[] = {
    { BATTLE_EVENT_MOVE_BASE_POWER, mv_power_trip_bp },
};

static void mv_speed_first_2x(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleMon *target = GetBattleMon(flow, (u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER));
        if (target && !GetTurnFlag(target, 1)) {
            BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x2000 /* 2.0x */);
        }
    }
}
static const BattleEventHandlerEntry sMvSpeedFirst2x[] = {
    { BATTLE_EVENT_MOVE_POWER, mv_speed_first_2x },
};

static void mv_hp_ratio_bp(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u16 mid = BattleEventItem_GetSubID(item);
        BattleMon *m = (mid == 912u /* Hard Press */)
            ? GetBattleMon(flow, (u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER))
            : GetBattleMon(flow, monId);
        if (m && m->core.maxHP > 0) {
            u32 baseMax = (mid == 912u) ? 100u : 150u;
            u32 bp = (baseMax * (u32)m->core.hp) / (u32)m->core.maxHP;
            if (bp < 1u) bp = 1u;
            BattleEventVar_RewriteValue(BATTLE_EVAR_POWER, bp);
        }
    }
}
static const BattleEventHandlerEntry sMvHpRatioBp[] = {
    { BATTLE_EVENT_MOVE_BASE_POWER, mv_hp_ratio_bp },
};

static void mv_rage_fist_bp(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId && monId < 24) {
        u32 bp = 50u + (u32)sRageFistHits[monId] * 50u;
        if (bp > 350u) bp = 350u;
        BattleEventVar_RewriteValue(BATTLE_EVAR_POWER, bp);
    }
}
static const BattleEventHandlerEntry sMvRageFist[] = {
    { BATTLE_EVENT_MOVE_BASE_POWER, mv_rage_fist_bp },
};

static void mv_last_respects_bp(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u32 fainted = count_fainted_allies(flow, monId);
        BattleEventVar_RewriteValue(BATTLE_EVAR_POWER, 50u + fainted * 50u);
    }
}
static const BattleEventHandlerEntry sMvLastRespects[] = {
    { BATTLE_EVENT_MOVE_BASE_POWER, mv_last_respects_bp },
};

static void mv_fail_2x(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId && monId < 24 &&
        (sLastMoveFailedMask & (1u << monId)) != 0u) {
        BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x2000);
    }
}
static const BattleEventHandlerEntry sMvFail2x[] = {
    { BATTLE_EVENT_MOVE_POWER, mv_fail_2x },
};

static void mv_lash_out_2x(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId && monId < 24 &&
        (sStatLoweredThisTurnMask & (1u << monId)) != 0u) {
        BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x2000);
    }
}
static const BattleEventHandlerEntry sMvLashOut[] = {
    { BATTLE_EVENT_MOVE_POWER, mv_lash_out_2x },
};

static void mv_status_2x(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleMon *t = GetBattleMon(flow, (u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER));
        u16 mid = BattleEventItem_GetSubID(item);
        if (t) {
            BOOL boost = (mid == 839u /* Barb Barrage */)
                ? CheckCondition(t, CONDITION_POISON)
                : (bb2_comatose_get_status(t) != 0u);
            if (boost) BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x2000);
        }
    }
}
static const BattleEventHandlerEntry sMvStatus2x[] = {
    { BATTLE_EVENT_MOVE_POWER, mv_status_2x },
};

static void mv_half_hp_fixed(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleMon *t = GetBattleMon(flow, (u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER));
        if (t) {
            u16 dmg = (u16)(t->core.hp / 2u);
            if (dmg == 0) dmg = 1;
            BattleEventVar_RewriteValue(BATTLE_EVAR_FIXED_DAMAGE, dmg);
        }
    }
}
static const BattleEventHandlerEntry sMvHalfHp[] = {
    { BATTLE_EVENT_FIXED_DAMAGE, mv_half_hp_fixed },
};

static void mv_first_impression_fail(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && GetAdditionalConditionFlag(m, 0)) {
            BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_CAUSE, 0x1a);
        }
    }
}
static const BattleEventHandlerEntry sMvFirstImpression[] = {
    { BATTLE_EVENT_CHECK_MOVE_FAIL_LATE, mv_first_impression_fail },
};

static void mv_poltergeist_fail(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleMon *t = GetBattleMon(flow, (u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER));
        if (!t || GetBattleMonHeldItem(t) == 0u) {
            BattleEventVar_RewriteValue(BATTLE_EVAR_NO_EFFECT_FLAG, 1);
        }
    }
}
static const BattleEventHandlerEntry sMvPoltergeist[] = {
    { BATTLE_EVENT_CHECK_NO_EFFECT_1, mv_poltergeist_fail },
};

static void mv_belch_fail(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (!m || !PML_ItemIsBerry(GetConsumedItem(m))) {
            push_set_msg2(flow, MSG18_BELCH_NO_BERRY, monId, 562u);
            BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_CAUSE, 0x1a);
        }
    }
}
static const BattleEventHandlerEntry sMvBelch[] = {
    { BATTLE_EVENT_CHECK_MOVE_FAIL_LATE, mv_belch_fail },
};

static void mv_protect_variant_start(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    static const u16 kAllProtectMoves[] = {
        182, 197, 203, 469, 501, 588, 596, 661, 792, 852, 908
    };
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u16 prev = GetPreviousMoveID(GetBattleMon(flow, monId));
        for (u32 i = 0; i < NELEMS(kAllProtectMoves); i++) {
            if (prev == kAllProtectMoves[i]) return;
        }
        BattleHandlerSetCounterParam *cp = BattleHandler_PushWork(flow, BATTLE_HANDLER_SET_COUNTER, monId);
        if (cp) {
            cp->monIndex = monId;
            cp->counter = 3;
            cp->value = 0;
            BattleHandler_PopWork(flow, cp);
        }
    }
}
static void mv_protect_variant_fail(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    static const u8 kProtectFailDenom[] = { 1, 2, 4, 8, 16, 32, 64, 128 };
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        u8 count = GetConditionCount(GetBattleMon(flow, monId), 3);
        if (count != 0) {
            if (count >= NELEMS(kProtectFailDenom)) count = NELEMS(kProtectFailDenom) - 1;
            if (BattleRandom(kProtectFailDenom[count]) != 0) {
                BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_CAUSE, 0x1a);
                return;
            }
        }
        if (IsMonLastInTurnOrder(flow, monId)) {
            BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_CAUSE, 0x1a);
        }
    }
}
static void mv_protect_variant_reset(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        BattleHandlerSetCounterParam *cp = BattleHandler_PushWork(flow, BATTLE_HANDLER_SET_COUNTER, monId);
        if (cp) {
            cp->monIndex = monId;
            cp->counter = 3;
            cp->value = 0;
            BattleHandler_PopWork(flow, cp);
        }
        BattleEventItem_Remove(item);
    }
}
static void mv_protect_variant(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        bb2_protect_mark_shield(monId, BattleEventItem_GetSubID(item));
        BattleHandlerFlagParam *fp = BattleHandler_PushWork(flow, BATTLE_HANDLER_SET_TURN_FLAG, monId);
        if (fp) {
            fp->monIndex = monId;
            fp->flag = 7 /* TURN_FLAG_PROTECT */;
            BattleHandler_PopWork(flow, fp);
        }
        BattleMon *m = GetBattleMon(flow, monId);
        BattleHandlerSetCounterParam *cp = BattleHandler_PushWork(flow, BATTLE_HANDLER_SET_COUNTER, monId);
        if (cp) {
            cp->monIndex = monId;
            cp->counter = 3;
            cp->value = (u8)(GetConditionCount(m, 3) + 1u);
            BattleHandler_PopWork(flow, cp);
        }
        push_handler_set_msg1(flow, monId, MSG18_PROTECT_SELF, monId);
    }
}
static const BattleEventHandlerEntry sMvProtectVariant[] = {
    { BATTLE_EVENT_MOVE_SEQUENCE_START,  mv_protect_variant_start },
    { BATTLE_EVENT_CHECK_MOVE_FAIL_LATE, mv_protect_variant_fail },
    { BATTLE_EVENT_MOVE_EXECUTE_FAIL,    mv_protect_variant_reset },
    { BATTLE_EVENT_UNCATEGORIZED_MOVE,   mv_protect_variant },
};

static void mv_terrain_setter(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u16 mid = BattleEventItem_GetSubID(item);
        Bb2TerrainKind k = BB2_TERRAIN_ELECTRIC;
        if (mid == 580u) k = BB2_TERRAIN_GRASSY;
        else if (mid == 581u) k = BB2_TERRAIN_MISTY;
        else if (mid == 678u) k = BB2_TERRAIN_PSYCHIC;
        if (sTerrainKind == k) return;
        bb2_terrain_set(flow, k, monId);
    }
}
static const BattleEventHandlerEntry sMvTerrainSetter[] = {
    { BATTLE_EVENT_FIELD_EFFECT_MOVE, mv_terrain_setter },
};

static void mv_steel_roller_fail(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId && sTerrainKind == BB2_TERRAIN_NONE) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_CAUSE, 0x1a);
    }
}
static void mv_terrain_clearer(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        bb2_terrain_clear(flow);
    }
}
static const BattleEventHandlerEntry sMvSteelRoller[] = {
    { BATTLE_EVENT_CHECK_MOVE_FAIL_LATE, mv_steel_roller_fail },
    { 0x84,                              mv_terrain_clearer },
};
static const BattleEventHandlerEntry sMvIceSpinner[] = {
    { 0x84, mv_terrain_clearer },
};

static void mv_grassy_glide_pri(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        sTerrainKind == BB2_TERRAIN_GRASSY && mon_is_grounded(flow, GetBattleMon(flow, monId))) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_MOVE_PRIORITY,
                                    BattleEventVar_GetValue(BATTLE_EVAR_MOVE_PRIORITY) + 1);
    }
}
static const BattleEventHandlerEntry sMvGrassyGlide[] = {
    { BATTLE_EVENT_GET_MOVE_PRIORITY, mv_grassy_glide_pri },
};

static void mv_terrain_boost_bp(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u16 mid = BattleEventItem_GetSubID(item);
        if (mid == 804u /* Rising Voltage */ && sTerrainKind == BB2_TERRAIN_ELECTRIC &&
            mon_is_grounded(flow, GetBattleMon(flow, (u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER)))) {
            BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x2000);
        } else if (mid == 797u /* Expanding Force */ && sTerrainKind == BB2_TERRAIN_PSYCHIC &&
                   mon_is_grounded(flow, GetBattleMon(flow, monId))) {
            BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x1800);
        } else if (mid == 875u /* Psyblade */ && sTerrainKind == BB2_TERRAIN_ELECTRIC) {
            BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x1800);
        } else if (mid == 805u /* Terrain Pulse */ && sTerrainKind != BB2_TERRAIN_NONE &&
                   mon_is_grounded(flow, GetBattleMon(flow, monId))) {
            BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x2000);
        }
    }
}
static void mv_terrain_pulse_type(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        sTerrainKind != BB2_TERRAIN_NONE && mon_is_grounded(flow, GetBattleMon(flow, monId))) {
        u8 t = TYPE_ELECTRIC;
        if (sTerrainKind == BB2_TERRAIN_GRASSY) t = TYPE_GRASS;
        else if (sTerrainKind == BB2_TERRAIN_MISTY) t = BB2_TYPE_FAIRY;
        else if (sTerrainKind == BB2_TERRAIN_PSYCHIC) t = TYPE_PSYCHIC;
        BattleEventVar_RewriteValue(BATTLE_EVAR_MOVE_TYPE, t);
    }
}
static const BattleEventHandlerEntry sMvTerrainBoost[] = {
    { BATTLE_EVENT_MOVE_POWER, mv_terrain_boost_bp },
};
static const BattleEventHandlerEntry sMvTerrainPulse[] = {
    { BATTLE_EVENT_REWRITE_MOVE_TYPE, mv_terrain_pulse_type },
    { BATTLE_EVENT_MOVE_POWER,        mv_terrain_boost_bp },
};

static void mv_sticky_web(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u8 foeSide = GetOpposingSide(GetSideFromMonID(monId));
        if (foeSide < 2 && !sStickyWebSide[foeSide]) {
            sStickyWebSide[foeSide] = 1;
            push_handler_std_msg(flow, monId, foeSide == 0 ? MSG19_STICKY_WEB_ALLY : MSG19_STICKY_WEB_FOE);
        }
    }
}
static const BattleEventHandlerEntry sMvStickyWeb[] = {
    { BATTLE_EVENT_UNCATEGORIZED_MOVE_NO_TARGET, mv_sticky_web },
};

static void mv_aurora_veil(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u8 side = GetSideFromMonID(monId);
        if (side < 2 && GetWeather(flow) == BTL_WEATHER_HAIL && sAuroraVeilTurns[side] == 0) {
            BattleMon *m = GetBattleMon(flow, monId);
            sAuroraVeilTurns[side] = (m && GetBattleMonHeldItem(m) == ITEM_LIGHT_CLAY) ? 8 : 5;
            push_handler_std_msg(flow, monId, side == 0 ? MSG19_AURORA_VEIL_ALLY : MSG19_AURORA_VEIL_FOE);
        }
    }
}
static const BattleEventHandlerEntry sMvAuroraVeil[] = {
    { BATTLE_EVENT_UNCATEGORIZED_MOVE_NO_TARGET, mv_aurora_veil },
};

static void mv_screen_break(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u8 foeSide = GetOpposingSide(GetSideFromMonID(monId));
        if (foeSide < 2 && sAuroraVeilTurns[foeSide] > 0) {
            sAuroraVeilTurns[foeSide] = 0;
            push_std_msg(flow, foeSide == 0 ? MSG19_AURORA_VEIL_ALLY_END : MSG19_AURORA_VEIL_FOE_END);
        }
        BattleHandlerRemoveSideEffectParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_REMOVE_SIDE_EFFECT, monId);
        if (p) {
            p->side = foeSide;
            BattleHandler_InitFlags(p->effects, sizeof(p->effects));
            BattleHandler_SetFlag(p->effects, SIDE_CONDITION_REFLECT);
            BattleHandler_SetFlag(p->effects, SIDE_CONDITION_LIGHT_SCREEN);
            BattleHandler_PopWork(flow, p);
        }
    }
}
static const BattleEventHandlerEntry sMvScreenBreak[] = {
    { 0x84, mv_screen_break },
};

void clear_side_hazards(BattleServerFlow *flow, u8 monId, u8 side) {
    if (side < 2 && sStickyWebSide[side]) {
        sStickyWebSide[side] = 0;
        push_std_msg(flow, side == 0 ? MSG19_STICKY_WEB_ALLY_END : MSG19_STICKY_WEB_FOE_END);
    }
    BattleHandlerRemoveSideEffectParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_REMOVE_SIDE_EFFECT, monId);
    if (p) {
        p->side = side;
        BattleHandler_InitFlags(p->effects, sizeof(p->effects));
        BattleHandler_SetFlag(p->effects, SIDE_CONDITION_SPIKES);
        BattleHandler_SetFlag(p->effects, SIDE_CONDITION_TOXIC_SPIKES);
        BattleHandler_SetFlag(p->effects, SIDE_CONDITION_STEALTH_ROCK);
        BattleHandler_PopWork(flow, p);
    }
}
static void mv_mortal_spin_clear(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && CheckCondition(m, CONDITION_LEECH_SEED)) {
            BattleHandlerCureConditionParam *cp = BattleHandler_PushWork(flow, BATTLE_HANDLER_CURE_CONDITION, monId);
            if (cp) { cp->count = 1; cp->monIds[0] = monId; cp->condition = CONDITION_LEECH_SEED; BattleHandler_PopWork(flow, cp); }
        }
        if (m && CheckCondition(m, CONDITION_BIND)) {
            BattleHandlerCureConditionParam *cp = BattleHandler_PushWork(flow, BATTLE_HANDLER_CURE_CONDITION, monId);
            if (cp) { cp->count = 1; cp->monIds[0] = monId; cp->condition = CONDITION_BIND; BattleHandler_PopWork(flow, cp); }
        }
        clear_side_hazards(flow, monId, GetSideFromMonID(monId));
    }
}
static void mv_tidy_up_clear(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        u8 mySide = GetSideFromMonID(monId);
        clear_side_hazards(flow, monId, mySide);
        clear_side_hazards(flow, monId, GetOpposingSide(mySide));
    }
}
static const BattleEventHandlerEntry sMvMortalSpin[] = {
    { BATTLE_EVENT_AFTER_DAMAGE, mv_mortal_spin_clear },
};
static const BattleEventHandlerEntry sMvTidyUp[] = {
    { BATTLE_EVENT_MOVE_EXECUTE_START, mv_tidy_up_clear },
};

static void mv_hazard_attack(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u16 mid = BattleEventItem_GetSubID(item);
        u8 foeSide = GetOpposingSide(GetSideFromMonID(monId));
        BattleHandlerAddSideEffectParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_ADD_SIDE_EFFECT, monId);
        if (p) {
            p->side = foeSide;
            p->effect = (mid == 830u /* Stone Axe */) ? SIDE_CONDITION_STEALTH_ROCK : SIDE_CONDITION_SPIKES;
            p->cont = MakeConditionPermanent();
            BattleHandler_PopWork(flow, p);
        }
    }
}
static const BattleEventHandlerEntry sMvHazardAttack[] = {
    { 0x84, mv_hazard_attack },
};

static void mv_salt_cure_apply(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u32 count = (u32)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_COUNT);
        for (u32 i = 0; i < count; i++) {
            u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1 + i);
            BattleMon *t = GetBattleMon(flow, tid);
            if (tid < 24 && t && !IsFainted(t) && (sSaltCureMask & (1u << tid)) == 0u) {
                sSaltCureMask |= (1u << tid);
                push_set_msg1(flow, MSG18_SALT_CURE_START, tid);
            }
        }
    }
}
static const BattleEventHandlerEntry sMvSaltCure[] = {
    { 0x83, mv_salt_cure_apply },
};

static void mv_throat_chop_apply(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u32 count = (u32)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_COUNT);
        for (u32 i = 0; i < count; i++) {
            u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1 + i);
            if (tid < 24) sThroatChopTurns[tid] = 2;
        }
    }
}
static const BattleEventHandlerEntry sMvThroatChop[] = {
    { 0x83, mv_throat_chop_apply },
};

static void mv_spectral_thief(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_TARGET_COUNT) > 0) {
        u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1);
        BattleMon *t = GetBattleMon(flow, tid);
        if (t && !IsFainted(t)) {
            BOOL stole = FALSE;
            for (u8 st = 1; st <= 7; st++) {
                s32 val = (s32)GetBattleMonStat(t, BATTLEMON_ATTACK_STAGE + st - 1) - 6;
                if (val > 0) {
                    push_stat_change(flow, monId, monId, st, (s8)val, FALSE);
                    push_stat_change(flow, monId, tid, st, (s8)(-val), FALSE);
                    stole = TRUE;
                }
            }
            if (stole) push_set_msg1(flow, MSG18_SPECTRAL_THIEF, monId);
        }
    }
}
static const BattleEventHandlerEntry sMvSpectralThief[] = {
    { BATTLE_EVENT_MOVE_EXECUTE_START, mv_spectral_thief },
};

static void mv_fell_stinger_ko(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u32 count = (u32)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_COUNT);
        for (u32 i = 0; i < count; i++) {
            u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1 + i);
            BattleMon *t = GetBattleMon(flow, tid);
            if (t && IsFainted(t)) {
                push_stat_change(flow, monId, monId, 1 /* Atk */, 3, FALSE);
            }
        }
    }
}
static const BattleEventHandlerEntry sMvFellStinger[] = {
    { 0x83, mv_fell_stinger_ko },
};

static void mv_topsy_turvy(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1);
        BattleMon *t = GetBattleMon(flow, tid);
        if (t) {
            u8 atk = (u8)GetBattleMonStat(t, BATTLEMON_ATTACK_STAGE);
            u8 def = (u8)GetBattleMonStat(t, BATTLEMON_DEFENSE_STAGE);
            u8 spa = (u8)GetBattleMonStat(t, BATTLEMON_SP_ATTACK_STAGE);
            u8 spd = (u8)GetBattleMonStat(t, BATTLEMON_SP_DEFENSE_STAGE);
            u8 spe = (u8)GetBattleMonStat(t, BATTLEMON_SPEED_STAGE);
            u8 acc = (u8)GetBattleMonStat(t, BATTLEMON_ACCURACY_STAGE);
            u8 eva = (u8)GetBattleMonStat(t, BATTLEMON_EVASION_STAGE);
            if (atk != 6 || def != 6 || spa != 6 || spd != 6 || spe != 6 || acc != 6 || eva != 6) {
                BattleHandlerSetStatStageParam *sp = BattleHandler_PushWork(flow, BATTLE_HANDLER_SET_STAT_STAGE, monId);
                if (sp) {
                    sp->monIndex = tid;
                    sp->attack = (u8)(12u - atk);
                    sp->defense = (u8)(12u - def);
                    sp->specialAttack = (u8)(12u - spa);
                    sp->specialDefense = (u8)(12u - spd);
                    sp->speed = (u8)(12u - spe);
                    sp->accuracy = (u8)(12u - acc);
                    sp->evasion = (u8)(12u - eva);
                    BattleHandler_PopWork(flow, sp);
                }
            }
        }
    }
}
static const BattleEventHandlerEntry sMvTopsyTurvy[] = {
    { BATTLE_EVENT_UNCATEGORIZED_MOVE, mv_topsy_turvy },
};

static void mv_strength_sap(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1);
        BattleMon *t = GetBattleMon(flow, tid);
        if (t && GetBattleMonStat(t, BATTLEMON_ATTACK_STAGE) > 0) {
            u16 heal = (u16)GetBattleMonStat(t, BATTLEMON_ATTACK);
            push_stat_change(flow, monId, tid, 1 /* Atk */, -1, FALSE);
            if (BattleHandler_Result(flow) != 0) {
                BattleHandlerRecoverHPParam *hp = BattleHandler_PushWork(flow, BATTLE_HANDLER_RECOVER_HP, monId);
                if (hp) {
                    hp->targetIndex = monId;
                    hp->amount = heal;
                    BattleHandler_PopWork(flow, hp);
                }
            }
        }
    }
}
static const BattleEventHandlerEntry sMvStrengthSap[] = {
    { BATTLE_EVENT_UNCATEGORIZED_MOVE, mv_strength_sap },
};

static void mv_shore_up(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        fx32 ratio = (GetWeather(flow) == BTL_WEATHER_SANDSTORM) ? 0x0AAC : 0x0800;
        BattleEventVar_RewriteValue(BATTLE_EVAR_RATIO, ratio);
    }
}
static const BattleEventHandlerEntry sMvShoreUp[] = {
    { BATTLE_EVENT_CALCULATION_MOVE_HEAL, mv_shore_up },
};

static void mv_flip_turn_switch(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        BattleServerFlow_HasReserveMon(flow, monId) && ServerControl_TrySetOnceFlag(flow)) {
        BattleHandlerSwitchParam *sp = BattleHandler_PushWork(flow, BATTLE_HANDLER_SWITCH, monId);
        if (sp) {
            sp->monIndex = monId;
            BattleHandler_PopWork(flow, sp);
        }
    }
}
static void mv_parting_shot(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1);
        push_stat_change(flow, monId, tid, 1 /* Atk */, -1, FALSE);
        push_stat_change(flow, monId, tid, 3 /* SpA */, -1, FALSE);
        if (BattleServerFlow_HasReserveMon(flow, monId)) {
            BattleHandlerSwitchParam *sp = BattleHandler_PushWork(flow, BATTLE_HANDLER_SWITCH, monId);
            if (sp) {
                sp->monIndex = monId;
                BattleHandler_PopWork(flow, sp);
            }
        }
    }
}
static void mv_chilly_reception(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleHandlerChangeWeatherParam *wp = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_WEATHER, monId);
        if (wp) {
            wp->weather = BTL_WEATHER_HAIL;
            wp->duration = 5;
            BattleHandler_PopWork(flow, wp);
        }
        if (BattleServerFlow_HasReserveMon(flow, monId)) {
            BattleHandlerSwitchParam *sp = BattleHandler_PushWork(flow, BATTLE_HANDLER_SWITCH, monId);
            if (sp) {
                sp->monIndex = monId;
                BattleHandler_PopWork(flow, sp);
            }
        }
    }
}
static const BattleEventHandlerEntry sMvFlipTurn[] = {
    { 0x86, mv_flip_turn_switch },
};
static const BattleEventHandlerEntry sMvPartingShot[] = {
    { BATTLE_EVENT_UNCATEGORIZED_MOVE, mv_parting_shot },
};
static const BattleEventHandlerEntry sMvChillyReception[] = {
    { BATTLE_EVENT_UNCATEGORIZED_MOVE, mv_chilly_reception },
};

static void mv_snowscape(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId && GetWeather(flow) != BTL_WEATHER_HAIL) {
        BattleHandlerChangeWeatherParam *wp = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_WEATHER, monId);
        if (wp) {
            wp->weather = BTL_WEATHER_HAIL;
            wp->duration = 5;
            BattleHandler_PopWork(flow, wp);
        }
    }
}
static const BattleEventHandlerEntry sMvSnowscape[] = {
    { BATTLE_EVENT_FIELD_EFFECT_MOVE, mv_snowscape },
};

static void mv_self_half_recoil(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && !IsFainted(m)) {
            u16 dmg = (u16)((m->core.maxHP + 1u) / 2u);
            BattleHandlerDamageParam *dp = BattleHandler_PushWork(flow, BATTLE_HANDLER_DAMAGE, monId);
            if (dp) {
                dp->targetIndex = monId;
                dp->amount = dmg;
                BattleHandler_PopWork(flow, dp);
            }
        }
    }
}
static const BattleEventHandlerEntry sMvSelfHalfRecoil[] = {
    { BATTLE_EVENT_AFTER_MOVE, mv_self_half_recoil },
};

static void mv_setup_special(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u16 mid = BattleEventItem_GetSubID(item);
        BattleMon *m = GetBattleMon(flow, monId);
        if (!m) return;
        if (mid == 868u /* Fillet Away */) {
            if (m->core.hp <= m->core.maxHP / 2u) return;
            BattleHandlerDamageParam *dp = BattleHandler_PushWork(flow, BATTLE_HANDLER_DAMAGE, monId);
            if (dp) { dp->targetIndex = monId; dp->amount = (u16)(m->core.maxHP / 2u); BattleHandler_PopWork(flow, dp); }
            push_stat_change(flow, monId, monId, 1, 2, FALSE);
            push_stat_change(flow, monId, monId, 3, 2, FALSE);
            push_stat_change(flow, monId, monId, 5, 2, FALSE);
        } else if (mid == 775u /* Clangorous Soul */) {
            if (m->core.hp <= m->core.maxHP / 3u) return;
            BattleHandlerDamageParam *dp = BattleHandler_PushWork(flow, BATTLE_HANDLER_DAMAGE, monId);
            if (dp) { dp->targetIndex = monId; dp->amount = (u16)(m->core.maxHP / 3u); BattleHandler_PopWork(flow, dp); }
            for (u8 st = 1; st <= 5; st++) push_stat_change(flow, monId, monId, st, 1, FALSE);
        } else if (mid == 748u /* No Retreat */) {
            if (monId < 24 && (sNoRetreatMask & (1u << monId)) != 0u) return;
            if (monId < 24) sNoRetreatMask |= (1u << monId);
            for (u8 st = 1; st <= 5; st++) push_stat_change(flow, monId, monId, st, 1, FALSE);
            if (!CheckCondition(m, CONDITION_MEAN_LOOK)) {
                BattleHandlerAddConditionParam *cp = BattleHandler_PushWork(flow, BATTLE_HANDLER_ADD_CONDITION, monId);
                if (cp) {
                    cp->condition = CONDITION_MEAN_LOOK;
                    cp->value = MakeConditionPermanent();
                    cp->targetIndex = monId;
                    BattleHandler_PopWork(flow, cp);
                }
            }
            push_handler_set_msg1(flow, monId, MSG18_NO_RETREAT, monId);
        }
    }
}
static const BattleEventHandlerEntry sMvSetupSpecial[] = {
    { BATTLE_EVENT_UNCATEGORIZED_MOVE, mv_setup_special },
};

static void mv_protect_bypass(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_FLAG, 1);
    }
}
static const BattleEventHandlerEntry sMvProtectBypass[] = {
    { BATTLE_EVENT_CHECK_PROTECT_BREAK, mv_protect_bypass },
};

/* --- Additional Gen 6-9 Moves --- */

static void mv_triple_axel_bp(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        work[0]++;
        BattleEventVar_RewriteValue(BATTLE_EVAR_POWER, (u32)(work[0] * 20));
    }
}
static void mv_triple_axel_hits(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleEventVar_RewriteValue(0x42, 1); /* check accuracy each hit */
        BattleEventVar_RewriteValue(BATTLE_EVAR_HIT_COUNT, 3);
    }
}
static const BattleEventHandlerEntry sMvTripleAxel[] = {
    { BATTLE_EVENT_MOVE_BASE_POWER,     mv_triple_axel_bp },
    { BATTLE_EVENT_CHECK_MULTIHIT_HITS, mv_triple_axel_hits },
};

static void mv_population_bomb_hits(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleEventVar_RewriteValue(0x42, 1); /* check accuracy each hit */
        BattleEventVar_RewriteValue(BATTLE_EVAR_HIT_COUNT, 10);
    }
}
static const BattleEventHandlerEntry sMvPopulationBomb[] = {
    { BATTLE_EVENT_CHECK_MULTIHIT_HITS, mv_population_bomb_hits },
};

static void mv_scale_shot_after(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        push_stat_change(flow, monId, monId, 2 /* Def */, -1, FALSE);
        push_stat_change(flow, monId, monId, 5 /* Spe */, 1, FALSE);
    }
}
static const BattleEventHandlerEntry sMvScaleShot[] = {
    { 0x84, mv_scale_shot_after },
};

static void mv_geomancy_charge(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        push_handler_set_msg1(flow, monId, MSG18_GEOMANCY_CHARGE, monId);
    }
}
static const BattleEventHandlerEntry sMvGeomancy[] = {
    { BATTLE_EVENT_CHARGE_START, mv_geomancy_charge },
};

static void mv_electro_shot_skip(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId && GetWeather(flow) == BTL_WEATHER_RAIN) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_FLAG, 1);
    }
}
static void mv_electro_shot_charge(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        push_handler_set_msg1(flow, monId, MSG18_ELECTRO_SHOT_CHARGE, monId);
        push_stat_change(flow, monId, monId, 3 /* SpA */, 1, FALSE);
    }
}
static void mv_electro_shot_spa(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        push_stat_change(flow, monId, monId, 3 /* SpA */, 1, FALSE);
    }
}
static const BattleEventHandlerEntry sMvElectroShot[] = {
    { BATTLE_EVENT_CHECK_CHARGE_SKIP, mv_electro_shot_skip },
    { BATTLE_EVENT_CHARGE_START,      mv_electro_shot_charge },
    { BATTLE_EVENT_CHARGE_SKIP_FIXED, mv_electro_shot_spa },
};

static void mv_glaive_rush_after(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId && monId < 24) {
        sGlaiveRushMask |= (1u << monId);
    }
}
static const BattleEventHandlerEntry sMvGlaiveRush[] = {
    { BATTLE_EVENT_AFTER_MOVE, mv_glaive_rush_after },
};

static void mv_syrup_bomb(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u32 count = (u32)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_COUNT);
        for (u32 i = 0; i < count; i++) {
            u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1 + i);
            BattleMon *t = GetBattleMon(flow, tid);
            if (tid < 24 && t && !IsFainted(t) && sSyrupBombTurns[tid] == 0) {
                sSyrupBombTurns[tid] = 3;
                push_set_msg1(flow, MSG18_SYRUP_BOMB_START, tid);
            }
        }
    }
}
static const BattleEventHandlerEntry sMvSyrupBomb[] = {
    { 0x83, mv_syrup_bomb },
};

static void mv_psychic_noise(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u32 count = (u32)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_COUNT);
        for (u32 i = 0; i < count; i++) {
            u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1 + i);
            BattleMon *t = GetBattleMon(flow, tid);
            if (t && !IsFainted(t) && !CheckCondition(t, CONDITION_HEAL_BLOCK)) {
                BattleHandlerAddConditionParam *cp = BattleHandler_PushWork(flow, BATTLE_HANDLER_ADD_CONDITION, monId);
                if (cp) {
                    cp->condition = CONDITION_HEAL_BLOCK;
                    cp->value = SetConditionTurns(2);
                    cp->targetIndex = tid;
                    BattleHandler_PopWork(flow, cp);
                }
            }
        }
    }
}
static const BattleEventHandlerEntry sMvPsychicNoise[] = {
    { 0x83, mv_psychic_noise },
};

static void mv_core_enforcer(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u32 count = (u32)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_COUNT);
        for (u32 i = 0; i < count; i++) {
            u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1 + i);
            BattleMon *t = GetBattleMon(flow, tid);
            if (t && !IsFainted(t) && GetTurnFlag(t, 1) && !CheckCondition(t, CONDITION_GASTRO_ACID)) {
                BattleHandlerAddConditionParam *cp = BattleHandler_PushWork(flow, BATTLE_HANDLER_ADD_CONDITION, monId);
                if (cp) {
                    cp->condition = CONDITION_GASTRO_ACID;
                    cp->value = MakeConditionPermanent();
                    cp->targetIndex = tid;
                    BattleHandler_PopWork(flow, cp);
                }
            }
        }
    }
}
static const BattleEventHandlerEntry sMvCoreEnforcer[] = {
    { 0x83, mv_core_enforcer },
};

static void mv_darkest_lariat_def(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_FLAG, 1); /* ignore target defense stages */
    }
}
static void mv_darkest_lariat_acc(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleEventVar_RewriteValue(0x4b, 1); /* ignore target evasion stage */
    }
}
static const BattleEventHandlerEntry sMvDarkestLariat[] = {
    { BATTLE_EVENT_DECIDE_DEFENSE_STAT, mv_darkest_lariat_def },
    { BATTLE_EVENT_CHECK_HIT,           mv_darkest_lariat_acc },
};

static void mv_pollen_puff_check(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        IsAllyMonID(monId, (u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER))) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_FLAG, 1);
    }
}
static void mv_pollen_puff_heal(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER);
        BattleMon *t = GetBattleMon(flow, tid);
        if (t && IsAllyMonID(monId, tid) && t->core.hp < t->core.maxHP) {
            BattleHandlerRecoverHPParam *hp = BattleHandler_PushWork(flow, BATTLE_HANDLER_RECOVER_HP, monId);
            if (hp) {
                hp->targetIndex = tid;
                hp->amount = (u16)((t->core.maxHP + 1u) / 2u);
                BattleHandler_PopWork(flow, hp);
            }
        }
    }
}
static const BattleEventHandlerEntry sMvPollenPuff[] = {
    { BATTLE_EVENT_CHECK_DAMAGE_TO_RECOVER, mv_pollen_puff_check },
    { BATTLE_EVENT_APPLY_DAMAGE_TO_RECOVER, mv_pollen_puff_heal },
};

static void mv_floral_healing(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)monId; (void)work;
    if (sTerrainKind == BB2_TERRAIN_GRASSY) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_RATIO, 0x0AAC /* 2/3 */);
    }
}
static const BattleEventHandlerEntry sMvFloralHealing[] = {
    { BATTLE_EVENT_CALCULATION_MOVE_HEAL, mv_floral_healing },
};

static void mv_stuff_cheeks_fail(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (!m || !PML_ItemIsBerry(GetBattleMonHeldItem(m))) {
            BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_CAUSE, 0x1a);
        }
    }
}
static void mv_stuff_cheeks_use(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && PML_ItemIsBerry(GetBattleMonHeldItem(m))) {
            BattleHandlerForceUseItemParam *fp = BattleHandler_PushWork(flow, BATTLE_HANDLER_FORCE_USE_ITEM, monId);
            if (fp) {
                fp->monIndex = monId;
                fp->item = GetBattleMonHeldItem(m);
                BattleHandler_PopWork(flow, fp);
            }
            push_consume_item(flow, monId);
            push_stat_change(flow, monId, monId, 2 /* Def */, 2, FALSE);
        }
    }
}
static const BattleEventHandlerEntry sMvStuffCheeks[] = {
    { BATTLE_EVENT_CHECK_MOVE_FAIL_LATE, mv_stuff_cheeks_fail },
    { BATTLE_EVENT_UNCATEGORIZED_MOVE,   mv_stuff_cheeks_use },
};

static void mv_tar_shot(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1);
        push_stat_change(flow, monId, tid, 5 /* Speed */, -1, FALSE);
        if (tid < 24) sTarShotMask |= (1u << tid);
    }
}
static const BattleEventHandlerEntry sMvTarShot[] = {
    { BATTLE_EVENT_UNCATEGORIZED_MOVE, mv_tar_shot },
};

static void mv_speed_swap(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1);
        BattleMon *m = GetBattleMon(flow, monId);
        BattleMon *t = GetBattleMon(flow, tid);
        if (m && t) {
            u16 mySpe = (u16)RawBattleMonStat(m, BATTLEMON_SPEED);
            u16 tSpe = (u16)RawBattleMonStat(t, BATTLEMON_SPEED);
            BattleHandlerSetStatusParam *p1 = BattleHandler_PushWork(flow, BATTLE_HANDLER_SET_STATUS, monId);
            if (p1) { p1->monIndex = monId; p1->speed = tSpe; p1->setSpeed = 1; BattleHandler_PopWork(flow, p1); }
            BattleHandlerSetStatusParam *p2 = BattleHandler_PushWork(flow, BATTLE_HANDLER_SET_STATUS, monId);
            if (p2) { p2->monIndex = tid; p2->speed = mySpe; p2->setSpeed = 1; BattleHandler_PopWork(flow, p2); }
        }
    }
}
static const BattleEventHandlerEntry sMvSpeedSwap[] = {
    { BATTLE_EVENT_UNCATEGORIZED_MOVE, mv_speed_swap },
};

static void apply_mean_look_trap(BattleServerFlow *flow, u8 monId, u8 targetId, u8 dependMonId) {
    BattleMon *t = GetBattleMon(flow, targetId);
    if (t && !IsFainted(t) && !CheckCondition(t, CONDITION_MEAN_LOOK)) {
        BattleHandlerAddConditionParam *cp = BattleHandler_PushWork(flow, BATTLE_HANDLER_ADD_CONDITION, monId);
        if (cp) {
            cp->condition = CONDITION_MEAN_LOOK;
            cp->value = MakeConditionDependPokemon(dependMonId);
            cp->targetIndex = targetId;
            BattleHandler_PopWork(flow, cp);
        }
    }
}
static void mv_trap_damage(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u16 mid = BattleEventItem_GetSubID(item);
        u32 count = (u32)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_COUNT);
        for (u32 i = 0; i < count; i++) {
            u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1 + i);
            apply_mean_look_trap(flow, monId, tid, monId);
            if (mid == 746u /* Jaw Lock */) {
                apply_mean_look_trap(flow, monId, monId, tid);
            }
        }
    }
}
static void mv_octolock(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1);
        BattleMon *t = GetBattleMon(flow, tid);
        if (t && !IsFainted(t) && tid < 24 && (sOctolockMask & (1u << tid)) == 0u) {
            apply_mean_look_trap(flow, monId, tid, monId);
            sOctolockMask |= (1u << tid);
        }
    }
}
static const BattleEventHandlerEntry sMvTrapDamage[] = {
    { 0x83, mv_trap_damage },
};
static const BattleEventHandlerEntry sMvOctolock[] = {
    { BATTLE_EVENT_UNCATEGORIZED_MOVE, mv_octolock },
};

static void mv_strip_type_fail(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        u8 req = (BattleEventItem_GetSubID(item) == 682u) ? TYPE_FIRE : TYPE_ELECTRIC;
        BattleMon *m = GetBattleMon(flow, monId);
        if (!m || !DoesMonHaveType(m, req)) {
            BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_CAUSE, 0x1a);
        }
    }
}
static void mv_strip_type_after(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        u8 req = (BattleEventItem_GetSubID(item) == 682u) ? TYPE_FIRE : TYPE_ELECTRIC;
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && DoesMonHaveType(m, req)) {
            u8 t1 = 0, t2 = 0;
            splitTypeCore(m, &t1, &t2);
            u8 nextType = TYPE_NORMAL;
            if (t1 == req && t2 != req && t2 < BB2_TYPE_NULL) nextType = t2;
            else if (t2 == req && t1 != req && t1 < BB2_TYPE_NULL) nextType = t1;
            BattleHandlerChangeTypeParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_TYPE, monId);
            if (p) {
                p->monIndex = monId;
                p->type = PokemonTypePair_MakeMonotype(nextType);
                BattleHandler_PopWork(flow, p);
            }
        }
    }
}
static const BattleEventHandlerEntry sMvStripType[] = {
    { BATTLE_EVENT_CHECK_MOVE_FAIL_LATE, mv_strip_type_fail },
    { BATTLE_EVENT_AFTER_MOVE,           mv_strip_type_after },
};

static void mv_laser_focus_use(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId && monId < 24) {
        sLaserFocusMask |= (1u << monId);
        push_handler_set_msg1(flow, monId, MSG18_LASER_FOCUS, monId);
    }
}
static const BattleEventHandlerEntry sMvLaserFocus[] = {
    { BATTLE_EVENT_UNCATEGORIZED_MOVE, mv_laser_focus_use },
};

static void mv_aura_wheel_type(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && m->core.species == 890u /* Morpeko */ && m->form == 1u) {
            BattleEventVar_RewriteValue(BATTLE_EVAR_MOVE_TYPE, TYPE_DARK);
        }
    }
}
static const BattleEventHandlerEntry sMvAuraWheel[] = {
    { BATTLE_EVENT_REWRITE_MOVE_TYPE, mv_aura_wheel_type },
};

static void mv_ivy_cudgel_type(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && m->core.species == 1051u /* Ogerpon */) {
            u8 t = TYPE_GRASS;
            if (m->form == 1u) t = TYPE_WATER;
            else if (m->form == 2u) t = TYPE_FIRE;
            else if (m->form == 3u) t = TYPE_ROCK;
            BattleEventVar_RewriteValue(BATTLE_EVAR_MOVE_TYPE, t);
        }
    }
}
static const BattleEventHandlerEntry sMvIvyCudgel[] = {
    { BATTLE_EVENT_REWRITE_MOVE_TYPE, mv_ivy_cudgel_type },
};

BOOL bb2_move_add_extra_item(BattleMon *mon, u16 move, u32 subPriority) {
    if (!mon) return FALSE;
    const BattleEventHandlerEntry *tbl = NULL;
    u32 cnt = 0;

    switch (move) {
    case 817u: /* Wicked Blow */
    case 818u: /* Surging Strikes */
    case 870u: /* Flower Trick */
        tbl = sMvAlwaysCrit; cnt = NELEMS(sMvAlwaysCrit); break;
    case 614u: /* Thousand Arrows */
        tbl = sMvThousandArrows; cnt = NELEMS(sMvThousandArrows); break;
    case 776u: /* Body Press */
        tbl = sMvBodyPress; cnt = NELEMS(sMvBodyPress); break;
    case 722u: /* Photon Geyser */
    case 801u: /* Shell Side Arm */
        tbl = sMvAdaptiveCat; cnt = NELEMS(sMvAdaptiveCat); break;
    case 878u: /* Collision Course */
    case 879u: /* Electro Drift */
        tbl = sMvSeBoost; cnt = NELEMS(sMvSeBoost); break;
    case 876u: /* Hydro Steam */
        tbl = sMvHydroSteam; cnt = NELEMS(sMvHydroSteam); break;
    case 681u: /* Power Trip */
        tbl = sMvPowerTrip; cnt = NELEMS(sMvPowerTrip); break;
    case 754u: /* Bolt Beak */
    case 755u: /* Fishious Rend */
        tbl = sMvSpeedFirst2x; cnt = NELEMS(sMvSpeedFirst2x); break;
    case 820u: /* Dragon Energy */
    case 912u: /* Hard Press */
        tbl = sMvHpRatioBp; cnt = NELEMS(sMvHpRatioBp); break;
    case 889u: /* Rage Fist */
        tbl = sMvRageFist; cnt = NELEMS(sMvRageFist); break;
    case 854u: /* Last Respects */
        tbl = sMvLastRespects; cnt = NELEMS(sMvLastRespects); break;
    case 707u: /* Stomping Tantrum */
    case 915u: /* Temper Flare */
        tbl = sMvFail2x; cnt = NELEMS(sMvFail2x); break;
    case 808u: /* Lash Out */
        tbl = sMvLashOut; cnt = NELEMS(sMvLashOut); break;
    case 839u: /* Barb Barrage */
    case 844u: /* Infernal Parade */
        tbl = sMvStatus2x; cnt = NELEMS(sMvStatus2x); break;
    case 717u: /* Nature's Madness */
    case 877u: /* Ruination */
        tbl = sMvHalfHp; cnt = NELEMS(sMvHalfHp); break;
    case 660u: /* First Impression */
        tbl = sMvFirstImpression; cnt = NELEMS(sMvFirstImpression); break;
    case 809u: /* Poltergeist */
        tbl = sMvPoltergeist; cnt = NELEMS(sMvPoltergeist); break;
    case 562u: /* Belch */
        tbl = sMvBelch; cnt = NELEMS(sMvBelch); break;
    case 588u: /* King's Shield */
    case 596u: /* Spiky Shield */
    case 661u: /* Baneful Bunker */
    case 792u: /* Obstruct */
    case 852u: /* Silk Trap */
    case 908u: /* Burning Bulwark */
        tbl = sMvProtectVariant; cnt = NELEMS(sMvProtectVariant); break;
    case 580u: /* Grassy Terrain */
    case 581u: /* Misty Terrain */
    case 604u: /* Electric Terrain */
    case 678u: /* Psychic Terrain */
        tbl = sMvTerrainSetter; cnt = NELEMS(sMvTerrainSetter); break;
    case 798u: /* Steel Roller */
        tbl = sMvSteelRoller; cnt = NELEMS(sMvSteelRoller); break;
    case 861u: /* Ice Spinner */
        tbl = sMvIceSpinner; cnt = NELEMS(sMvIceSpinner); break;
    case 803u: /* Grassy Glide */
        tbl = sMvGrassyGlide; cnt = NELEMS(sMvGrassyGlide); break;
    case 797u: /* Expanding Force */
    case 804u: /* Rising Voltage */
    case 875u: /* Psyblade */
        tbl = sMvTerrainBoost; cnt = NELEMS(sMvTerrainBoost); break;
    case 805u: /* Terrain Pulse */
        tbl = sMvTerrainPulse; cnt = NELEMS(sMvTerrainPulse); break;
    case 564u: /* Sticky Web */
        tbl = sMvStickyWeb; cnt = NELEMS(sMvStickyWeb); break;
    case 694u: /* Aurora Veil */
        tbl = sMvAuroraVeil; cnt = NELEMS(sMvAuroraVeil); break;
    case 706u: /* Psychic Fangs */
    case 873u: /* Raging Bull */
        tbl = sMvScreenBreak; cnt = NELEMS(sMvScreenBreak); break;
    case 866u: /* Mortal Spin */
        tbl = sMvMortalSpin; cnt = NELEMS(sMvMortalSpin); break;
    case 882u: /* Tidy Up */
        tbl = sMvTidyUp; cnt = NELEMS(sMvTidyUp); break;
    case 830u: /* Stone Axe */
    case 845u: /* Ceaseless Edge */
        tbl = sMvHazardAttack; cnt = NELEMS(sMvHazardAttack); break;
    case 864u: /* Salt Cure */
        tbl = sMvSaltCure; cnt = NELEMS(sMvSaltCure); break;
    case 675u: /* Throat Chop */
        tbl = sMvThroatChop; cnt = NELEMS(sMvThroatChop); break;
    case 712u: /* Spectral Thief */
        tbl = sMvSpectralThief; cnt = NELEMS(sMvSpectralThief); break;
    case 565u: /* Fell Stinger */
        tbl = sMvFellStinger; cnt = NELEMS(sMvFellStinger); break;
    case 576u: /* Topsy-Turvy */
        tbl = sMvTopsyTurvy; cnt = NELEMS(sMvTopsyTurvy); break;
    case 668u: /* Strength Sap */
        tbl = sMvStrengthSap; cnt = NELEMS(sMvStrengthSap); break;
    case 659u: /* Shore Up */
        tbl = sMvShoreUp; cnt = NELEMS(sMvShoreUp); break;
    case 575u: /* Parting Shot */
        tbl = sMvPartingShot; cnt = NELEMS(sMvPartingShot); break;
    case 812u: /* Flip Turn */
        tbl = sMvFlipTurn; cnt = NELEMS(sMvFlipTurn); break;
    case 881u: /* Chilly Reception */
        tbl = sMvChillyReception; cnt = NELEMS(sMvChillyReception); break;
    case 883u: /* Snowscape */
        tbl = sMvSnowscape; cnt = NELEMS(sMvSnowscape); break;
    case 720u: /* Mind Blown */
    case 796u: /* Steel Beam */
    case 835u: /* Chloroblast */
        tbl = sMvSelfHalfRecoil; cnt = NELEMS(sMvSelfHalfRecoil); break;
    case 748u: /* No Retreat */
    case 775u: /* Clangorous Soul */
    case 868u: /* Fillet Away */
        tbl = sMvSetupSpecial; cnt = NELEMS(sMvSetupSpecial); break;
    case 593u: /* Hyperspace Hole */
    case 621u: /* Hyperspace Fury */
    case 887u: /* Hyper Drill */
    case 910u: /* Mighty Cleave */
        tbl = sMvProtectBypass; cnt = NELEMS(sMvProtectBypass); break;
    case 813u: /* Triple Axel */
        tbl = sMvTripleAxel; cnt = NELEMS(sMvTripleAxel); break;
    case 860u: /* Population Bomb */
        tbl = sMvPopulationBomb; cnt = NELEMS(sMvPopulationBomb); break;
    case 799u: /* Scale Shot */
        tbl = sMvScaleShot; cnt = NELEMS(sMvScaleShot); break;
    case 601u: /* Geomancy */
        tbl = sMvGeomancy; cnt = NELEMS(sMvGeomancy); break;
    case 905u: /* Electro Shot */
        tbl = sMvElectroShot; cnt = NELEMS(sMvElectroShot); break;
    case 862u: /* Glaive Rush */
        tbl = sMvGlaiveRush; cnt = NELEMS(sMvGlaiveRush); break;
    case 903u: /* Syrup Bomb */
        tbl = sMvSyrupBomb; cnt = NELEMS(sMvSyrupBomb); break;
    case 917u: /* Psychic Noise */
        tbl = sMvPsychicNoise; cnt = NELEMS(sMvPsychicNoise); break;
    case 687u: /* Core Enforcer */
        tbl = sMvCoreEnforcer; cnt = NELEMS(sMvCoreEnforcer); break;
    case 663u: /* Darkest Lariat */
        tbl = sMvDarkestLariat; cnt = NELEMS(sMvDarkestLariat); break;
    case 676u: /* Pollen Puff */
        tbl = sMvPollenPuff; cnt = NELEMS(sMvPollenPuff); break;
    case 666u: /* Floral Healing */
        tbl = sMvFloralHealing; cnt = NELEMS(sMvFloralHealing); break;
    case 747u: /* Stuff Cheeks */
        tbl = sMvStuffCheeks; cnt = NELEMS(sMvStuffCheeks); break;
    case 749u: /* Tar Shot */
        tbl = sMvTarShot; cnt = NELEMS(sMvTarShot); break;
    case 683u: /* Speed Swap */
        tbl = sMvSpeedSwap; cnt = NELEMS(sMvSpeedSwap); break;
    case 662u: /* Spirit Shackle */
    case 677u: /* Anchor Shot */
    case 746u: /* Jaw Lock */
        tbl = sMvTrapDamage; cnt = NELEMS(sMvTrapDamage); break;
    case 753u: /* Octolock */
        tbl = sMvOctolock; cnt = NELEMS(sMvOctolock); break;
    case 682u: /* Burn Up */
    case 892u: /* Double Shock */
        tbl = sMvStripType; cnt = NELEMS(sMvStripType); break;
    case 673u: /* Laser Focus */
        tbl = sMvLaserFocus; cnt = NELEMS(sMvLaserFocus); break;
    case 783u: /* Aura Wheel */
        tbl = sMvAuraWheel; cnt = NELEMS(sMvAuraWheel); break;
    case 904u: /* Ivy Cudgel */
        tbl = sMvIvyCudgel; cnt = NELEMS(sMvIvyCudgel); break;
    default:
        return FALSE;
    }

    BattleEvent_AddItem(BATTLE_EVENT_FACTOR_MOVE, move, 0, subPriority, GetMonID(mon), tbl, cnt);
    return TRUE;
}

/* ============================================================================
 * 2b. Gen 6-9 Held Battle Item Handlers (called from bb2_item_add_extra_item)
 * ============================================================================ */

static void item_weakness_policy(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_SUBSTITUTE_FLAG) == 0 &&
        BattleEventVar_GetValue(BATTLE_EVAR_EFFECTIVENESS) >= 4 &&
        BattleServerFlow_CanUseHeldItem(flow, monId)) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && !IsFainted(m)) {
            push_consume_item(flow, monId);
            push_stat_change(flow, monId, monId, 1 /* Atk */, 2, FALSE);
            push_stat_change(flow, monId, monId, 3 /* SpA */, 2, FALSE);
        }
    }
}
static const BattleEventHandlerEntry sItemWeaknessPolicy[] = {
    { BATTLE_EVENT_DAMAGE_REACTION, item_weakness_policy },
};

static void item_ogerpon_mask(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && m->core.species == 1051u /* Ogerpon */) {
            BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x1333 /* 1.2x */);
        }
    }
}
static const BattleEventHandlerEntry sItemOgerponMask[] = {
    { BATTLE_EVENT_MOVE_POWER, item_ogerpon_mask },
};

static void item_terrain_seed_in(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        try_trigger_terrain_seed(flow, GetBattleMon(flow, monId));
    }
}
static const BattleEventHandlerEntry sItemTerrainSeed[] = {
    { BATTLE_EVENT_MEMBER_IN, item_terrain_seed_in },
};

static void item_mirror_herb(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (sMirrorHerbCopying) return;
    u8 targetMon = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MON);
    s32 amt = (s32)BattleEventVar_GetValue(BATTLE_EVAR_AMOUNT);
    if (targetMon != monId && !IsAllyMonID(monId, targetMon) && amt > 0 &&
        BattleServerFlow_CanUseHeldItem(flow, monId)) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && !IsFainted(m) && GetBattleMonHeldItem(m) == ITEM_MIRROR_HERB) {
            u8 st = (u8)BattleEventVar_GetValue(BATTLE_EVAR_STAT);
            sMirrorHerbCopying = TRUE;
            push_consume_item(flow, monId);
            push_stat_change(flow, monId, monId, st, (s8)amt, FALSE);
            sMirrorHerbCopying = FALSE;
        }
    }
}
static const BattleEventHandlerEntry sItemMirrorHerb[] = {
    { BATTLE_EVENT_STAT_CHANGE_APPLIED, item_mirror_herb },
};

static void item_booster_energy_in(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        try_trigger_paradox(flow, GetBattleMon(flow, monId));
    }
}
static const BattleEventHandlerEntry sItemBoosterEnergy[] = {
    { BATTLE_EVENT_MEMBER_IN, item_booster_energy_in },
};

BattleEventItem *bb2_item_add_extra_item_gen69(BattleMon *mon, u16 itemId, u8 monId, u32 pri, u32 subPri) {
    (void)mon;
    const BattleEventHandlerEntry *tbl = NULL;
    u32 cnt = 0;

    switch (itemId) {
    case ITEM_WEAKNESS_POLICY:
        tbl = sItemWeaknessPolicy; cnt = NELEMS(sItemWeaknessPolicy); break;
    case ITEM_WELLSPRING_MASK:
    case ITEM_HEARTHFLAME_MASK:
    case ITEM_CORNERSTONE_MASK:
        tbl = sItemOgerponMask; cnt = NELEMS(sItemOgerponMask); break;
    case ITEM_ELECTRIC_SEED:
    case ITEM_PSYCHIC_SEED:
    case ITEM_MISTY_SEED:
    case ITEM_GRASSY_SEED:
        tbl = sItemTerrainSeed; cnt = NELEMS(sItemTerrainSeed); break;
    case ITEM_MIRROR_HERB:
        tbl = sItemMirrorHerb; cnt = NELEMS(sItemMirrorHerb); break;
    case ITEM_BOOSTER_ENERGY:
        tbl = sItemBoosterEnergy; cnt = NELEMS(sItemBoosterEnergy); break;
    default:
        return NULL;
    }

    return BattleEvent_AddItem(BATTLE_EVENT_FACTOR_ITEM, itemId, pri, subPri, monId, tbl, cnt);
}

/* ============================================================================
 * 3. Gen 6-9 Custom Ability Handlers (called from bb2_ability_add_extra_item)
 * ============================================================================ */

static void ab_protean(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u16 mid = (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE);
        u8 mtype = PML_MoveGetType(mid);
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && mtype < BB2_TYPE_NULL && !DoesMonHaveType(m, mtype)) {
            BattleHandler_PushRun(flow, BATTLE_HANDLER_ABILITY_POPUP_ADD, monId);
            BattleHandlerChangeTypeParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_TYPE, monId);
            if (p) {
                p->monIndex = monId;
                p->type = PokemonTypePair_MakeMonotype(mtype);
                BattleHandler_PopWork(flow, p);
            }
            BattleHandler_PushRun(flow, BATTLE_HANDLER_ABILITY_POPUP_REMOVE, monId);
        }
    }
}
static const BattleEventHandlerEntry sAbProtean[] = {
    { BATTLE_EVENT_MOVE_SEQUENCE_START, ab_protean },
};

static void ab_bulletproof(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId &&
        is_ball_bomb_move((u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE))) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_NO_EFFECT_FLAG, 1);
    }
}
static const BattleEventHandlerEntry sAbBulletproof[] = {
    { BATTLE_EVENT_CHECK_NO_EFFECT_3, ab_bulletproof },
};

static void ab_competitive(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId &&
        (s32)BattleEventVar_GetValue(BATTLE_EVAR_AMOUNT) < 0) {
        u8 src = (u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER);
        if (src != monId && !IsAllyMonID(monId, src)) {
            push_stat_change(flow, monId, monId, 3 /* SpA */, 2, TRUE);
        }
    }
}
static const BattleEventHandlerEntry sAbCompetitive[] = {
    { BATTLE_EVENT_STAT_CHANGE_APPLIED, ab_competitive },
};

static void ab_move_class_15x(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u16 ab = BattleEventItem_GetSubID(item);
        u16 mid = (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE);
        BOOL match = FALSE;
        if (ab == 173u /* Strong Jaw */) match = is_bite_move(mid);
        else if (ab == 178u /* Mega Launcher */) match = is_pulse_move(mid);
        else if (ab == 292u /* Sharpness */) match = is_slicing_move(mid);
        if (match) BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x1800);
    }
}
static const BattleEventHandlerEntry sAbMoveClass15x[] = {
    { BATTLE_EVENT_MOVE_POWER, ab_move_class_15x },
};

static void ab_gale_wings(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        PML_MoveGetType((u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE)) == TYPE_FLYING) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && m->core.hp == m->core.maxHP) {
            BattleEventVar_RewriteValue(BATTLE_EVAR_MOVE_PRIORITY,
                                        BattleEventVar_GetValue(BATTLE_EVAR_MOVE_PRIORITY) + 1);
        }
    }
}
static const BattleEventHandlerEntry sAbGaleWings[] = {
    { BATTLE_EVENT_GET_MOVE_PRIORITY, ab_gale_wings },
};

static void ab_triage(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        is_healing_move((u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE))) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_MOVE_PRIORITY,
                                    BattleEventVar_GetValue(BATTLE_EVAR_MOVE_PRIORITY) + 3);
    }
}
static const BattleEventHandlerEntry sAbTriage[] = {
    { BATTLE_EVENT_GET_MOVE_PRIORITY, ab_triage },
};

static void ab_gooey(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_SUBSTITUTE_FLAG) == 0 &&
        bb2_check_effective_contact(flow, (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE),
                                    (u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER))) {
        push_stat_change(flow, monId, (u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER), 5 /* Spe */, -1, TRUE);
    }
}
static const BattleEventHandlerEntry sAbGooey[] = {
    { BATTLE_EVENT_DAMAGE_REACTION, ab_gooey },
};

static void ab_stamina(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_SUBSTITUTE_FLAG) == 0) {
        push_stat_change(flow, monId, monId, 2 /* Def */, 1, TRUE);
    }
}
static const BattleEventHandlerEntry sAbStamina[] = {
    { BATTLE_EVENT_DAMAGE_REACTION, ab_stamina },
};

static void ab_water_compaction(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE) == TYPE_WATER) {
        push_stat_change(flow, monId, monId, 2 /* Def */, 2, TRUE);
    }
}
static const BattleEventHandlerEntry sAbWaterCompaction[] = {
    { BATTLE_EVENT_DAMAGE_REACTION, ab_water_compaction },
};

static void ab_steam_engine(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId) {
        u8 t = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE);
        if (t == TYPE_FIRE || t == TYPE_WATER) {
            push_stat_change(flow, monId, monId, 5 /* Spe */, 6, TRUE);
        }
    }
}
static const BattleEventHandlerEntry sAbSteamEngine[] = {
    { BATTLE_EVENT_DAMAGE_REACTION, ab_steam_engine },
};

static void ab_merciless(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleMon *t = GetBattleMon(flow, (u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER));
        if (t && CheckCondition(t, CONDITION_POISON)) {
            BattleEventVar_RewriteValue(BATTLE_EVAR_CRITICAL_STAGE, 4);
        }
    }
}
static const BattleEventHandlerEntry sAbMerciless[] = {
    { BATTLE_EVENT_CHECK_CRITICAL, ab_merciless },
};

static void ab_type_power_boost(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u16 ab = BattleEventItem_GetSubID(item);
        u8 mt = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE);
        if ((ab == 200u || ab == 252u) && mt == TYPE_STEEL) BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x1800);
        else if (ab == 262u && mt == TYPE_ELECTRIC) BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x14CD);
        else if (ab == 263u && mt == TYPE_DRAGON) BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x1800);
        else if (ab == 276u && mt == TYPE_ROCK) BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x1800);
        else if (ab == 199u && mt == TYPE_WATER) BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x2000);
    } else if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId) {
        u16 ab = BattleEventItem_GetSubID(item);
        if (ab == 199u /* Water Bubble */ && BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE) == TYPE_FIRE) {
            BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x0800);
        }
    }
}
static const BattleEventHandlerEntry sAbTypePowerBoost[] = {
    { BATTLE_EVENT_MOVE_POWER, ab_type_power_boost },
};

static void ab_surge_in(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (!m || IsFainted(m)) return;
        u16 ab = BattleEventItem_GetSubID(item);
        Bb2TerrainKind k = BB2_TERRAIN_ELECTRIC;
        if (ab == 227u) k = BB2_TERRAIN_PSYCHIC;
        else if (ab == 228u) k = BB2_TERRAIN_MISTY;
        else if (ab == 229u) k = BB2_TERRAIN_GRASSY;
        bb2_terrain_set_ex(flow, k, monId, TRUE);
    }
}
static const BattleEventHandlerEntry sAbSurge[] = {
    { BATTLE_EVENT_MEMBER_IN,            ab_surge_in },
    { BATTLE_EVENT_CHANGE_ABILITY_AFTER, ab_surge_in },
};

static void ab_seed_sower(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId) {
        bb2_terrain_set_ex(flow, BB2_TERRAIN_GRASSY, monId, TRUE);
    }
}
static const BattleEventHandlerEntry sAbSeedSower[] = {
    { BATTLE_EVENT_DAMAGE_REACTION, ab_seed_sower },
};

static void ab_entry_stat_boost(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId && monId < 24) {
        u16 ab = BattleEventItem_GetSubID(item);
        if (ab == 234u /* Intrepid Sword */ && (sIntrepidUsedMask & (1u << monId)) == 0u) {
            sIntrepidUsedMask |= (1u << monId);
            push_stat_change(flow, monId, monId, 1 /* Atk */, 1, TRUE);
        } else if (ab == 235u /* Dauntless Shield */ && (sDauntlessUsedMask & (1u << monId)) == 0u) {
            sDauntlessUsedMask |= (1u << monId);
            push_stat_change(flow, monId, monId, 2 /* Def */, 1, TRUE);
        }
    }
}
static const BattleEventHandlerEntry sAbEntryStatBoost[] = {
    { BATTLE_EVENT_MEMBER_IN,            ab_entry_stat_boost },
    { BATTLE_EVENT_CHANGE_ABILITY_AFTER, ab_entry_stat_boost },
};

static void ab_ice_scales(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_MOVE_CATEGORY) == 2 /* Special */) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x0800);
    }
}
static const BattleEventHandlerEntry sAbIceScales[] = {
    { BATTLE_EVENT_CALCULATION_DAMAGE, ab_ice_scales },
};

static void ab_shadow_shield(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && m->core.hp == m->core.maxHP) {
            BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x0800);
        }
    }
}
static const BattleEventHandlerEntry sAbShadowShield[] = {
    { BATTLE_EVENT_CALCULATION_DAMAGE, ab_shadow_shield },
};

static void ab_se_damage_mod(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)flow; (void)work;
    u16 ab = BattleEventItem_GetSubID(item);
    if (ab == 232u /* Prism Armor */ && BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_EFFECTIVENESS) >= 4) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x0C00 /* 0.75x */);
    } else if (ab == 233u /* Neuroforce */ && BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
               BattleEventVar_GetValue(BATTLE_EVAR_EFFECTIVENESS) >= 4) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x1400 /* 1.25x */);
    }
}
static const BattleEventHandlerEntry sAbSeDamageMod[] = {
    { BATTLE_EVENT_CALCULATION_DAMAGE, ab_se_damage_mod },
};

static void ab_punk_rock(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (!is_sound_move((u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE))) return;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 5325 /* 1.3x */);
    } else if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x0800 /* 0.5x */);
    }
}
static const BattleEventHandlerEntry sAbPunkRock[] = {
    { BATTLE_EVENT_CALCULATION_DAMAGE, ab_punk_rock },
};

static void ab_surge_surfer(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId && sTerrainKind == BB2_TERRAIN_ELECTRIC) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x2000);
    }
}
static const BattleEventHandlerEntry sAbSurgeSurfer[] = {
    { BATTLE_EVENT_CALCULATION_SPEED, ab_surge_surfer },
};

static void ab_type_immune_absorb(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) != monId) return;
    u16 ab = BattleEventItem_GetSubID(item);
    u8 mt = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE);
    u16 mid = (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE);

    if (ab == 273u /* Well-Baked Body */ && mt == TYPE_FIRE) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_NO_EFFECT_FLAG, 1);
        push_stat_change(flow, monId, monId, 2 /* Def */, 2, TRUE);
    } else if (ab == 297u /* Earth Eater */ && mt == TYPE_GROUND) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_NO_EFFECT_FLAG, 1);
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && m->core.hp < m->core.maxHP) {
            BattleHandlerRecoverHPParam *hp = BattleHandler_PushWork(flow, BATTLE_HANDLER_RECOVER_HP, monId);
            if (hp) { hp->popup = 1; hp->targetIndex = monId; hp->amount = (u16)(m->core.maxHP / 4u); BattleHandler_PopWork(flow, hp); }
        }
    } else if (ab == 274u /* Wind Rider */ && is_wind_move(mid)) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_NO_EFFECT_FLAG, 1);
        push_stat_change(flow, monId, monId, 1 /* Atk */, 1, TRUE);
    } else if (ab == 312u /* Eelevate */ && mt == TYPE_GROUND) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_NO_EFFECT_FLAG, 1);
    } else if (ab == 283u /* Good as Gold */ && PML_MoveGetCategory(mid) == 0 &&
               (u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) != monId) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_NO_EFFECT_FLAG, 1);
    }
}
static const BattleEventHandlerEntry sAbTypeImmune[] = {
    { BATTLE_EVENT_CHECK_NO_EFFECT_3, ab_type_immune_absorb },
};

static void ab_purifying_salt_dmg(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE) == TYPE_GHOST) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x0800);
    }
}
static void ab_purifying_salt_status(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId) {
        u32 cond = (u32)BattleEventVar_GetValue(BATTLE_EVAR_CONDITION);
        if (cond == CONDITION_PARALYSIS || cond == CONDITION_SLEEP || cond == CONDITION_FREEZE ||
            cond == CONDITION_BURN || cond == CONDITION_POISON) {
            BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_FLAG, 1);
        }
    }
}
static const BattleEventHandlerEntry sAbPurifyingSalt[] = {
    { BATTLE_EVENT_CALCULATION_DAMAGE,        ab_purifying_salt_dmg },
    { BATTLE_EVENT_MOVE_CONDITION_CHECK_FAIL, ab_purifying_salt_status },
};

static void ab_supreme_overlord_in(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (!m || IsFainted(m)) return;
        if (count_fainted_allies(flow, monId) > 0) {
            push_ability_std_msg(flow, monId, MSG19_SUPREME_OVERLORD);
        }
    }
}
static void ab_supreme_overlord_pow(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u32 fainted = count_fainted_allies(flow, monId);
        if (fainted > 5) fainted = 5;
        if (fainted > 0) {
            BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, (s32)(4096u + fainted * 410u));
        }
    }
}
static const BattleEventHandlerEntry sAbSupremeOverlord[] = {
    { BATTLE_EVENT_MEMBER_IN,  ab_supreme_overlord_in },
    { BATTLE_EVENT_MOVE_POWER, ab_supreme_overlord_pow },
};

static void ab_ko_stat_boost(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u32 count = (u32)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_COUNT);
        for (u32 i = 0; i < count; i++) {
            u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1 + i);
            BattleMon *t = GetBattleMon(flow, tid);
            if (t && IsFainted(t)) {
                u16 ab = BattleEventItem_GetSubID(item);
                u8 stat = 1;
                if (ab == 265u /* Grim Neigh */ || ab == 267u /* As One (Grim Neigh) */ ||
                    ab == 407u /* Soul Engine */) {
                    stat = 3; /* SpA */
                } else if (ab == 224u /* Beast Boost */ || ab == 312u /* Eelevate */) {
                    stat = find_highest_raw_stat(GetBattleMon(flow, monId));
                }
                push_stat_change(flow, monId, monId, stat, 1, TRUE);
            }
        }
    }
}
static const BattleEventHandlerEntry sAbKoBoost[] = {
    { 0x83, ab_ko_stat_boost },
};

static void ab_soul_heart(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    u8 faintedId = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MON);
    BattleMon *m = GetBattleMon(flow, monId);
    if (faintedId != monId && m && !IsFainted(m)) {
        push_stat_change(flow, monId, monId, 3 /* SpA */, 1, TRUE);
    }
}
static const BattleEventHandlerEntry sAbSoulHeart[] = {
    { BATTLE_EVENT_BEFORE_FAINT, ab_soul_heart },
};

static void ab_orichalcum_hadron_in(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (!m || IsFainted(m)) return;
        u16 ab = BattleEventItem_GetSubID(item);
        if (ab == 288u /* Orichalcum Pulse */) {
            BattleHandlerChangeWeatherParam *wp = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_WEATHER, monId);
            if (wp) { wp->popup = 1; wp->weather = BTL_WEATHER_SUN; wp->duration = 5; BattleHandler_PopWork(flow, wp); }
        } else if (ab == 289u /* Hadron Engine */) {
            bb2_terrain_set_ex(flow, BB2_TERRAIN_ELECTRIC, monId, TRUE);
        }
    }
}
static void ab_orichalcum_hadron_atk(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u16 ab = BattleEventItem_GetSubID(item);
        if (ab == 288u && BattleEventVar_GetValue(BATTLE_EVAR_MOVE_CATEGORY) == 1 &&
            bb2_get_weather_with_sun_override(flow, monId, FALSE) == BTL_WEATHER_SUN) {
            BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 5461 /* 1.333x */);
        } else if (ab == 289u && BattleEventVar_GetValue(BATTLE_EVAR_MOVE_CATEGORY) == 2 &&
                   sTerrainKind == BB2_TERRAIN_ELECTRIC) {
            BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 5461 /* 1.333x */);
        }
    }
}
static const BattleEventHandlerEntry sAbOrichalcumHadron[] = {
    { BATTLE_EVENT_MEMBER_IN,            ab_orichalcum_hadron_in },
    { BATTLE_EVENT_CHANGE_ABILITY_AFTER, ab_orichalcum_hadron_in },
    { BATTLE_EVENT_ATTACK_POWER,         ab_orichalcum_hadron_atk },
};

static void ab_dragonize_type(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE) == TYPE_NORMAL) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_MOVE_TYPE, TYPE_DRAGON);
    }
}
static void ab_dragonize_pow(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        PML_MoveGetType((u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE)) == TYPE_NORMAL) {
        BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x1333 /* 1.2x */);
    }
}
static const BattleEventHandlerEntry sAbDragonize[] = {
    { BB2_BATTLE_EVENT_GET_MOVE_PARAM_PASS2, ab_dragonize_type },
    { BATTLE_EVENT_MOVE_POWER,               ab_dragonize_pow },
};

/* --- Remaining 62 Standard Gen 6-9 Abilities --- */

static void ab_veil_status(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    u8 defId = (u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER);
    if (defId != monId && !IsAllyMonID(monId, defId)) return;
    u16 ab = BattleEventItem_GetSubID(item);
    u32 cond = (u32)BattleEventVar_GetValue(BATTLE_EVAR_CONDITION);
    if (ab == 165u /* Aroma Veil */ &&
        (cond == CONDITION_TAUNT || cond == CONDITION_TORMENT || cond == CONDITION_ENCORE ||
         cond == CONDITION_DISABLE || cond == CONDITION_ATTRACT || cond == CONDITION_HEAL_BLOCK)) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_FLAG, 1);
    } else if (ab == 175u /* Sweet Veil */ && cond == CONDITION_SLEEP) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_FLAG, 1);
    } else if (ab == 257u /* Pastel Veil */ && cond == CONDITION_POISON) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_FLAG, 1);
    } else if (ab == 166u /* Flower Veil */) {
        BattleMon *dm = GetBattleMon(flow, defId);
        if (dm && DoesMonHaveType(dm, TYPE_GRASS) &&
            (cond == CONDITION_PARALYSIS || cond == CONDITION_SLEEP || cond == CONDITION_FREEZE ||
             cond == CONDITION_BURN || cond == CONDITION_POISON)) {
            BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_FLAG, 1);
        }
    }
}
static void ab_flower_veil_stat(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    u8 targetMon = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MON);
    u8 src = (u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER);
    s32 amt = (s32)BattleEventVar_GetValue(BATTLE_EVAR_AMOUNT);
    if ((targetMon == monId || IsAllyMonID(monId, targetMon)) && amt < 0 && src != targetMon &&
        !IsAllyMonID(targetMon, src)) {
        BattleMon *dm = GetBattleMon(flow, targetMon);
        if (dm && DoesMonHaveType(dm, TYPE_GRASS)) {
            BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_FLAG, 1);
        }
    }
}
static void ab_pastel_veil_in(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        for (u8 id = 0; id < 24; id++) {
            if (!DoesBattleMonExist(&flow->positionPokemon, id)) continue;
            if (id != monId && !IsAllyMonID(monId, id)) continue;
            BattleMon *m = GetBattleMon(flow, id);
            if (m && CheckCondition(m, CONDITION_POISON)) {
                BattleHandlerCureConditionParam *cp = BattleHandler_PushWork(flow, BATTLE_HANDLER_CURE_CONDITION, monId);
                if (cp) { cp->popup = 1; cp->condition = CONDITION_POISON; cp->count = 1; cp->monIds[0] = id; BattleHandler_PopWork(flow, cp); }
            }
        }
    }
}
static const BattleEventHandlerEntry sAbVeil[] = {
    { BATTLE_EVENT_MOVE_CONDITION_CHECK_FAIL, ab_veil_status },
};
static const BattleEventHandlerEntry sAbFlowerVeil[] = {
    { BATTLE_EVENT_MOVE_CONDITION_CHECK_FAIL, ab_veil_status },
    { BATTLE_EVENT_CHECK_STAT_CHANGE,         ab_flower_veil_stat },
};
static const BattleEventHandlerEntry sAbPastelVeil[] = {
    { BATTLE_EVENT_MOVE_CONDITION_CHECK_FAIL, ab_veil_status },
    { BATTLE_EVENT_MEMBER_IN,                 ab_pastel_veil_in },
};

static void ab_cheek_pouch(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (!m || IsFainted(m) || m->core.hp >= m->core.maxHP) return;
        u16 used = GetBattleMonHeldItem(m);
        if (used == 0u) used = GetConsumedItem(m);
        if (PML_ItemIsBerry(used)) {
            BattleHandlerRecoverHPParam *hp = BattleHandler_PushWork(flow, BATTLE_HANDLER_RECOVER_HP, monId);
            if (hp) {
                hp->popup = 1;
                hp->targetIndex = monId;
                hp->amount = (u16)(m->core.maxHP / 3u);
                BattleHandler_PopWork(flow, hp);
            }
        }
    }
}
static const BattleEventHandlerEntry sAbCheekPouch[] = {
    { BATTLE_EVENT_USE_ITEM, ab_cheek_pouch },
};

static void ab_magician(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (!m || IsFainted(m) || GetBattleMonHeldItem(m) != 0u) return;
        u32 count = (u32)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_COUNT);
        for (u32 i = 0; i < count; i++) {
            u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1 + i);
            BattleMon *t = GetBattleMon(flow, tid);
            if (t && GetBattleMonHeldItem(t) != 0u && !IsItemSwapBlocked(flow, monId, tid)) {
                u16 stolen = GetBattleMonHeldItem(t);
                BattleHandlerSetItemParam *p1 = BattleHandler_PushWork(flow, BATTLE_HANDLER_SET_ITEM, monId);
                if (p1) { p1->popup = 1; p1->targetIndex = monId; p1->item = stolen; BattleHandler_PopWork(flow, p1); }
                BattleHandlerSetItemParam *p2 = BattleHandler_PushWork(flow, BATTLE_HANDLER_SET_ITEM, monId);
                if (p2) { p2->targetIndex = tid; p2->item = 0; BattleHandler_PopWork(flow, p2); }
                break;
            }
        }
    }
}
static const BattleEventHandlerEntry sAbMagician[] = {
    { 0x83, ab_magician },
};

static void ab_stance_change(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (!m || m->core.transformed || m->core.species != 742u /* Aegislash */) return;
        u16 mid = (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE);
        u8 desired = m->form;
        if (mid == 588u /* King's Shield */) desired = 0u;
        else if (PML_MoveGetCategory(mid) != MOVE_CATEGORY_STATUS) desired = 1u;
        if (desired != m->form) {
            BattleHandlerChangeFormParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_FORM, monId);
            if (p) { p->popup = 1; p->monIndex = monId; p->form = desired; BattleHandler_PopWork(flow, p); }
        }
    }
}
static const BattleEventHandlerEntry sAbStanceChange[] = {
    { BATTLE_EVENT_MOVE_SEQUENCE_START, ab_stance_change },
};

static void ab_grass_pelt(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId &&
        sTerrainKind == BB2_TERRAIN_GRASSY &&
        BattleEventVar_GetValue(BATTLE_EVAR_MOVE_CATEGORY) == MOVE_CATEGORY_PHYSICAL) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x1800 /* 1.5x */);
    }
}
static const BattleEventHandlerEntry sAbGrassPelt[] = {
    { BATTLE_EVENT_TARGET_DEFENSE, ab_grass_pelt },
};

static void ab_symbiosis(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    u8 user = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MON);
    if (user != monId && IsAllyMonID(monId, user)) {
        BattleMon *m = GetBattleMon(flow, monId);
        BattleMon *ally = GetBattleMon(flow, user);
        if (m && ally && !IsFainted(m) && !IsFainted(ally) &&
            GetBattleMonHeldItem(m) != 0u && GetBattleMonHeldItem(ally) == 0u &&
            !IsItemUnremovable(flow, monId)) {
            u16 gift = GetBattleMonHeldItem(m);
            BattleHandlerSetItemParam *p1 = BattleHandler_PushWork(flow, BATTLE_HANDLER_SET_ITEM, monId);
            if (p1) { p1->popup = 1; p1->targetIndex = user; p1->item = gift; BattleHandler_PopWork(flow, p1); }
            BattleHandlerSetItemParam *p2 = BattleHandler_PushWork(flow, BATTLE_HANDLER_SET_ITEM, monId);
            if (p2) { p2->targetIndex = monId; p2->item = 0; BattleHandler_PopWork(flow, p2); }
        }
    }
}
static const BattleEventHandlerEntry sAbSymbiosis[] = {
    { BATTLE_EVENT_ITEM_SET_FIXED, ab_symbiosis },
};

static void ab_hp_threshold_react(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) != monId || monId >= 24) return;
    BattleMon *m = GetBattleMon(flow, monId);
    if (!m || IsFainted(m) || m->core.maxHP == 0) return;
    u16 half = (u16)(m->core.maxHP / 2u);
    if (m->core.hp > half || sPreDamageHp[monId] <= half) return;
    sPreDamageHp[monId] = m->core.hp;

    u16 ab = BattleEventItem_GetSubID(item);
    if (ab == 193u /* Wimp Out */ || ab == 194u /* Emergency Exit */) {
        if (BattleServerFlow_HasReserveMon(flow, monId)) {
            BattleHandlerSwitchParam *sp = BattleHandler_PushWork(flow, BATTLE_HANDLER_SWITCH, monId);
            if (sp) { sp->monIndex = monId; BattleHandler_PopWork(flow, sp); }
        }
    } else if (ab == 201u /* Berserk */) {
        push_stat_change(flow, monId, monId, 3 /* SpA */, 1, TRUE);
    } else if (ab == 271u /* Anger Shell */) {
        push_stat_change(flow, monId, monId, 1 /* Atk */, 1, TRUE);
        push_stat_change(flow, monId, monId, 3 /* SpA */, 1, FALSE);
        push_stat_change(flow, monId, monId, 5 /* Spe */, 1, FALSE);
        push_stat_change(flow, monId, monId, 2 /* Def */, -1, FALSE);
        push_stat_change(flow, monId, monId, 4 /* SpD */, -1, FALSE);
    }
}
static const BattleEventHandlerEntry sAbHpThreshold[] = {
    { BATTLE_EVENT_DAMAGE_REACTION, ab_hp_threshold_react },
};

static void ab_hp_form_check(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) != monId) return;
    BattleMon *m = GetBattleMon(flow, monId);
    if (!m || m->core.transformed || IsFainted(m) || m->core.maxHP == 0) return;
    u16 ab = BattleEventItem_GetSubID(item);
    u8 desired = m->form;
    if (ab == 197u /* Shields Down */) {
        desired = (m->core.hp <= m->core.maxHP / 2u) ? 7u : 0u;
    } else if (ab == 208u /* Schooling */) {
        if (GetBattleMonStat(m, BATTLEMON_LEVEL) >= 20u) {
            desired = (m->core.hp > m->core.maxHP / 4u) ? 1u : 0u;
        }
    } else if (ab == 211u /* Power Construct */) {
        if (m->core.hp <= m->core.maxHP / 2u && m->form < 4u) desired = 4u;
    }
    if (desired != m->form) {
        BattleHandlerChangeFormParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_FORM, monId);
        if (p) { p->popup = 1; p->monIndex = monId; p->form = desired; BattleHandler_PopWork(flow, p); }
    }
}
static void ab_shields_down_status(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && m->form == 0u) {
            BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_FLAG, 1);
        }
    }
}
static const BattleEventHandlerEntry sAbHpForm[] = {
    { BATTLE_EVENT_MEMBER_IN,       ab_hp_form_check },
    { BATTLE_EVENT_TURN_CHECK_END,  ab_hp_form_check },
};
static const BattleEventHandlerEntry sAbShieldsDown[] = {
    { BATTLE_EVENT_MEMBER_IN,                 ab_hp_form_check },
    { BATTLE_EVENT_TURN_CHECK_END,            ab_hp_form_check },
    { BATTLE_EVENT_MOVE_CONDITION_CHECK_FAIL, ab_shields_down_status },
};

static void ab_stakeout(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleMon *t = GetBattleMon(flow, (u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER));
        if (t && t->turnsOnField == 0) {
            BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x2000 /* 2.0x */);
        }
    }
}
static const BattleEventHandlerEntry sAbStakeout[] = {
    { BATTLE_EVENT_MOVE_POWER, ab_stakeout },
};

static void ab_long_reach(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_NO_EFFECT_FLAG, 0);
    }
}
static const BattleEventHandlerEntry sAbLongReach[] = {
    { BB2_BATTLE_EVENT_CONTACT_OVERRIDE, ab_long_reach },
};

static void ab_liquid_voice(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId &&
        is_sound_move((u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE))) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_MOVE_TYPE, TYPE_WATER);
    }
}
static const BattleEventHandlerEntry sAbLiquidVoice[] = {
    { BB2_BATTLE_EVENT_GET_MOVE_PARAM_PASS2, ab_liquid_voice },
};

static void ab_innards_out(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId && monId < 24) {
        BattleMon *m = GetBattleMon(flow, monId);
        u8 atkId = (u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER);
        BattleMon *atk = GetBattleMon(flow, atkId);
        if (m && IsFainted(m) && atk && !IsFainted(atk) && sPreDamageHp[monId] > 0) {
            BattleHandlerDamageParam *dp = BattleHandler_PushWork(flow, BATTLE_HANDLER_DAMAGE, monId);
            if (dp) { dp->popup = 1; dp->targetIndex = atkId; dp->amount = sPreDamageHp[monId]; BattleHandler_PopWork(flow, dp); }
        }
    }
}
static const BattleEventHandlerEntry sAbInnardsOut[] = {
    { BATTLE_EVENT_DAMAGE_REACTION, ab_innards_out },
};

static void ab_ally_power_boost(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)flow; (void)work;
    u8 atkId = (u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER);
    if (atkId != monId && IsAllyMonID(monId, atkId)) {
        u16 ab = BattleEventItem_GetSubID(item);
        if (ab == 249u /* Power Spot */ ||
            (ab == 217u /* Battery */ && BattleEventVar_GetValue(BATTLE_EVAR_MOVE_CATEGORY) == MOVE_CATEGORY_SPECIAL)) {
            BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 5325 /* 1.3x */);
        }
    }
}
static const BattleEventHandlerEntry sAbAllyPowerBoost[] = {
    { BATTLE_EVENT_MOVE_POWER, ab_ally_power_boost },
};

static void ab_receiver(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    u8 faintedId = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MON);
    if (faintedId != monId && IsAllyMonID(monId, faintedId)) {
        BattleMon *fm = GetBattleMon(flow, faintedId);
        if (fm) {
            u16 copied = (u16)GetBattleMonStat(fm, BATTLEMON_ABILITY);
            if (copied != 0 && copied != 222u && copied != 223u && copied != 25u /* Wonder Guard */) {
                BattleHandlerAbilityChangeParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_ABILITY_CHANGE, monId);
                if (p) { p->popup = 1; p->targetIndex = monId; p->ability = copied; BattleHandler_PopWork(flow, p); }
            }
        }
    }
}
static const BattleEventHandlerEntry sAbReceiver[] = {
    { BATTLE_EVENT_BEFORE_FAINT, ab_receiver },
};

static void ab_rks_system(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (!m) return;
        u16 held = GetBattleMonHeldItem(m);
        if (held >= 781u && held <= 797u) {
            static const u8 kMemTypes[17] = {
                TYPE_FIGHTING, TYPE_FLYING, TYPE_POISON, TYPE_GROUND, TYPE_ROCK, TYPE_BUG,
                TYPE_GHOST, TYPE_STEEL, TYPE_FIRE, TYPE_WATER, TYPE_GRASS, TYPE_ELECTRIC,
                TYPE_PSYCHIC, TYPE_ICE, TYPE_DRAGON, TYPE_DARK, BB2_TYPE_FAIRY
            };
            u8 t = kMemTypes[held - 781u];
            if (!DoesMonHaveType(m, t)) {
                BattleHandlerChangeTypeParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_TYPE, monId);
                if (p) { p->monIndex = monId; p->type = PokemonTypePair_MakeMonotype(t); BattleHandler_PopWork(flow, p); }
            }
        }
    }
}
static const BattleEventHandlerEntry sAbRksSystem[] = {
    { BATTLE_EVENT_MEMBER_IN, ab_rks_system },
};

static void ab_full_metal_body(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId &&
        (s32)BattleEventVar_GetValue(BATTLE_EVAR_AMOUNT) < 0) {
        u8 src = (u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER);
        if (src != monId) {
            u16 ab = BattleEventItem_GetSubID(item);
            BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_FLAG, 1);
            if (ab == 240u /* Mirror Armor */ && src < 24) {
                push_stat_change(flow, monId, src, (u8)BattleEventVar_GetValue(BATTLE_EVAR_STAT),
                                 (s8)BattleEventVar_GetValue(BATTLE_EVAR_AMOUNT), TRUE);
            }
        }
    }
}
static const BattleEventHandlerEntry sAbStatDropBlock[] = {
    { BATTLE_EVENT_CHECK_STAT_CHANGE, ab_full_metal_body },
};

static void ab_cotton_down(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_SUBSTITUTE_FLAG) == 0) {
        for (u8 id = 0; id < 24; id++) {
            if (id != monId && DoesBattleMonExist(&flow->positionPokemon, id)) {
                BattleMon *m = GetBattleMon(flow, id);
                if (m && !IsFainted(m)) push_stat_change(flow, monId, id, 5 /* Speed */, -1, TRUE);
            }
        }
    }
}
static const BattleEventHandlerEntry sAbCottonDown[] = {
    { BATTLE_EVENT_DAMAGE_REACTION, ab_cotton_down },
};

static void ab_sand_spit(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId &&
        GetWeather(flow) != BTL_WEATHER_SANDSTORM) {
        BattleHandlerChangeWeatherParam *wp = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_WEATHER, monId);
        if (wp) { wp->popup = 1; wp->weather = BTL_WEATHER_SANDSTORM; wp->duration = 5; BattleHandler_PopWork(flow, wp); }
    }
}
static const BattleEventHandlerEntry sAbSandSpit[] = {
    { BATTLE_EVENT_DAMAGE_REACTION, ab_sand_spit },
};

static void ab_mimicry_in(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        try_trigger_mimicry(flow, GetBattleMon(flow, monId));
    }
}
static const BattleEventHandlerEntry sAbMimicry[] = {
    { BATTLE_EVENT_MEMBER_IN, ab_mimicry_in },
};

static void ab_screen_cleaner(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        for (u8 side = 0; side < 2; side++) {
            bb2_aurora_veil_clear(flow, side);
            BattleHandlerRemoveSideEffectParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_REMOVE_SIDE_EFFECT, monId);
            if (p) {
                p->side = side;
                BattleHandler_InitFlags(p->effects, sizeof(p->effects));
                BattleHandler_SetFlag(p->effects, SIDE_CONDITION_REFLECT);
                BattleHandler_SetFlag(p->effects, SIDE_CONDITION_LIGHT_SCREEN);
                BattleHandler_PopWork(flow, p);
            }
        }
    }
}
static const BattleEventHandlerEntry sAbScreenCleaner[] = {
    { BATTLE_EVENT_MEMBER_IN,            ab_screen_cleaner },
    { BATTLE_EVENT_CHANGE_ABILITY_AFTER, ab_screen_cleaner },
};

static void ab_contact_reaction(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) != monId ||
        BattleEventVar_GetValue(BATTLE_EVAR_SUBSTITUTE_FLAG) != 0) return;
    u8 atkId = (u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER);
    if (!bb2_check_effective_contact(flow, (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE), atkId)) return;

    u16 ab = BattleEventItem_GetSubID(item);
    if (ab == 253u /* Perish Body */) {
        u8 targets[2] = { monId, atkId };
        for (int k = 0; k < 2; k++) {
            BattleMon *tm = GetBattleMon(flow, targets[k]);
            if (tm && !IsFainted(tm) && !CheckCondition(tm, CONDITION_PERISH_SONG)) {
                BattleHandlerAddConditionParam *cp = BattleHandler_PushWork(flow, BATTLE_HANDLER_ADD_CONDITION, monId);
                if (cp) { cp->popup = (k == 0) ? 1 : 0; cp->condition = CONDITION_PERISH_SONG; cp->value = SetConditionTurns(3); cp->targetIndex = targets[k]; BattleHandler_PopWork(flow, cp); }
            }
        }
    } else if (ab == 254u /* Wandering Spirit */) {
        BattleMon *am = GetBattleMon(flow, atkId);
        if (am && !IsFainted(am)) {
            u16 foeAb = (u16)GetBattleMonStat(am, BATTLEMON_ABILITY);
            if (foeAb != 0 && foeAb != 254u && foeAb != 25u) {
                BattleHandlerAbilityChangeParam *p1 = BattleHandler_PushWork(flow, BATTLE_HANDLER_ABILITY_CHANGE, monId);
                if (p1) { p1->popup = 1; p1->targetIndex = atkId; p1->ability = 254u; BattleHandler_PopWork(flow, p1); }
                BattleHandlerAbilityChangeParam *p2 = BattleHandler_PushWork(flow, BATTLE_HANDLER_ABILITY_CHANGE, monId);
                if (p2) { p2->targetIndex = monId; p2->ability = foeAb; BattleHandler_PopWork(flow, p2); }
            }
        }
    } else if (ab == 268u /* Lingering Aroma */) {
        BattleMon *am = GetBattleMon(flow, atkId);
        if (am && !IsFainted(am) && (u16)GetBattleMonStat(am, BATTLEMON_ABILITY) != 268u) {
            BattleHandlerAbilityChangeParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_ABILITY_CHANGE, monId);
            if (p) { p->popup = 1; p->targetIndex = atkId; p->ability = 268u; BattleHandler_PopWork(flow, p); }
        }
    }
}
static const BattleEventHandlerEntry sAbContactReaction[] = {
    { BATTLE_EVENT_DAMAGE_REACTION, ab_contact_reaction },
};

static void ab_quick_draw(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId &&
        PML_MoveGetCategory((u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE)) != MOVE_CATEGORY_STATUS &&
        BattleRandom(100) < 30u) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_SPECIAL_PRIORITY, 2);
    }
}
static const BattleEventHandlerEntry sAbQuickDraw[] = {
    { BATTLE_EVENT_CHECK_SPECIAL_PRIORITY, ab_quick_draw },
};

static void ab_curious_medicine(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        u8 allies[6];
        u8 cnt = 0;
        for (u8 id = 0; id < 24 && cnt < 6; id++) {
            if (id != monId && IsAllyMonID(monId, id) && DoesBattleMonExist(&flow->positionPokemon, id)) {
                allies[cnt++] = id;
            }
        }
        if (cnt > 0) {
            BattleHandlerResetStatStageParam *rp = BattleHandler_PushWork(flow, BATTLE_HANDLER_RESET_STAT_STAGE, monId);
            if (rp) {
                rp->count = cnt;
                for (u8 i = 0; i < cnt; i++) rp->monIndices[i] = allies[i];
                BattleHandler_PopWork(flow, rp);
            }
        }
    }
}
static const BattleEventHandlerEntry sAbCuriousMedicine[] = {
    { BATTLE_EVENT_MEMBER_IN, ab_curious_medicine },
};

static void ab_thermal_exchange_hit(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE) == TYPE_FIRE) {
        push_stat_change(flow, monId, monId, 1 /* Atk */, 1, TRUE);
    }
}
static void ab_thermal_exchange_burn(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_CONDITION) == CONDITION_BURN) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_FLAG, 1);
    }
}
static const BattleEventHandlerEntry sAbThermalExchange[] = {
    { BATTLE_EVENT_DAMAGE_REACTION,           ab_thermal_exchange_hit },
    { BATTLE_EVENT_MOVE_CONDITION_CHECK_FAIL, ab_thermal_exchange_burn },
};

static void ab_guard_dog_stat(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_STAT) == 1 &&
        (s32)BattleEventVar_GetValue(BATTLE_EVAR_AMOUNT) < 0) {
        u8 src = (u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER);
        BattleMon *sm = GetBattleMon(flow, src);
        if (sm && (u16)GetBattleMonStat(sm, BATTLEMON_EFFECTIVE_ABILITY) == 22u /* Intimidate */) {
            BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_FLAG, 1);
            push_stat_change(flow, monId, monId, 1 /* Atk */, 1, TRUE);
        }
    }
}
static void ab_guard_dog_switch(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_FLAG, 1);
    }
}
static const BattleEventHandlerEntry sAbGuardDog[] = {
    { BATTLE_EVENT_CHECK_STAT_CHANGE,        ab_guard_dog_stat },
    { BATTLE_EVENT_CHECK_FORCE_SWITCH_BLOCKED, ab_guard_dog_switch },
};

static void ab_charge_on_hit(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId && monId < 24) {
        u16 ab = BattleEventItem_GetSubID(item);
        if (ab == 280u /* Electromorphosis */ ||
            (ab == 277u /* Wind Power */ && is_wind_move((u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE)))) {
            sChargeBoostMask |= (1u << monId);
        }
    }
}
static const BattleEventHandlerEntry sAbChargeOnHit[] = {
    { BATTLE_EVENT_DAMAGE_REACTION, ab_charge_on_hit },
};

static void ab_paradox_in(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        try_trigger_paradox(flow, GetBattleMon(flow, monId));
    }
}
static void ab_paradox_weather(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    BattleMon *m = GetBattleMon(flow, monId);
    if (!m || IsFainted(m) || monId >= 24) return;
    if ((u16)GetBattleMonStat(m, BATTLEMON_EFFECTIVE_ABILITY) == 281u /* Protosynthesis */) {
        if (bb2_get_weather_with_sun_override(flow, monId, FALSE) != BTL_WEATHER_SUN &&
            (sParadoxViaBoosterMask & (1u << monId)) == 0u) {
            sParadoxStat[monId] = 0;
        }
        try_trigger_paradox(flow, m);
    }
}
static void ab_paradox_atk(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId && monId < 24) {
        u8 cat = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MOVE_CATEGORY);
        if ((sParadoxStat[monId] == 1 && cat == MOVE_CATEGORY_PHYSICAL) ||
            (sParadoxStat[monId] == 3 && cat == MOVE_CATEGORY_SPECIAL)) {
            BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 5325 /* 1.3x */);
        }
    }
}
static void ab_paradox_def(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId && monId < 24) {
        u8 cat = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MOVE_CATEGORY);
        if ((sParadoxStat[monId] == 2 && cat == MOVE_CATEGORY_PHYSICAL) ||
            (sParadoxStat[monId] == 4 && cat == MOVE_CATEGORY_SPECIAL)) {
            BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 5325 /* 1.3x */);
        }
    }
}
static void ab_paradox_spe(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId && monId < 24 && sParadoxStat[monId] == 5) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x1800 /* 1.5x */);
    }
}
static const BattleEventHandlerEntry sAbParadox[] = {
    { BATTLE_EVENT_MEMBER_IN,            ab_paradox_in },
    { BATTLE_EVENT_AFTER_WEATHER_CHANGE, ab_paradox_weather },
    { BATTLE_EVENT_CHANGE_ABILITY_AFTER, ab_paradox_in },
    { BATTLE_EVENT_ATTACK_POWER,         ab_paradox_atk },
    { BATTLE_EVENT_TARGET_DEFENSE,       ab_paradox_def },
    { BATTLE_EVENT_CALCULATION_SPEED,    ab_paradox_spe },
};

static void ab_opportunist(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (sMirrorHerbCopying) return;
    u8 targetMon = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MON);
    s32 amt = (s32)BattleEventVar_GetValue(BATTLE_EVAR_AMOUNT);
    if (targetMon != monId && !IsAllyMonID(monId, targetMon) && amt > 0) {
        sMirrorHerbCopying = TRUE;
        push_stat_change(flow, monId, monId, (u8)BattleEventVar_GetValue(BATTLE_EVAR_STAT), (s8)amt, TRUE);
        sMirrorHerbCopying = FALSE;
    }
}
static const BattleEventHandlerEntry sAbOpportunist[] = {
    { BATTLE_EVENT_STAT_CHANGE_APPLIED, ab_opportunist },
};

static void ab_cud_chew(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId && monId < 24) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (!m) return;
        u16 used = GetBattleMonHeldItem(m);
        if (used == 0u) used = GetConsumedItem(m);
        if (PML_ItemIsBerry(used)) sCudChewBerry[monId] = used;
    }
}
static const BattleEventHandlerEntry sAbCudChew[] = {
    { BATTLE_EVENT_USE_ITEM, ab_cud_chew },
};

static void ab_costar(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        for (u8 id = 0; id < 24; id++) {
            if (id != monId && IsAllyMonID(monId, id) && DoesBattleMonExist(&flow->positionPokemon, id)) {
                BattleMon *ally = GetBattleMon(flow, id);
                if (ally && !IsFainted(ally)) {
                    BattleHandlerSetStatStageParam *sp = BattleHandler_PushWork(flow, BATTLE_HANDLER_SET_STAT_STAGE, monId);
                    if (sp) {
                        sp->monIndex = monId;
                        sp->attack = (u8)GetBattleMonStat(ally, BATTLEMON_ATTACK_STAGE);
                        sp->defense = (u8)GetBattleMonStat(ally, BATTLEMON_DEFENSE_STAGE);
                        sp->specialAttack = (u8)GetBattleMonStat(ally, BATTLEMON_SP_ATTACK_STAGE);
                        sp->specialDefense = (u8)GetBattleMonStat(ally, BATTLEMON_SP_DEFENSE_STAGE);
                        sp->speed = (u8)GetBattleMonStat(ally, BATTLEMON_SPEED_STAGE);
                        sp->accuracy = (u8)GetBattleMonStat(ally, BATTLEMON_ACCURACY_STAGE);
                        sp->evasion = (u8)GetBattleMonStat(ally, BATTLEMON_EVASION_STAGE);
                        BattleHandler_PopWork(flow, sp);
                    }
                    break;
                }
            }
        }
    }
}
static const BattleEventHandlerEntry sAbCostar[] = {
    { BATTLE_EVENT_MEMBER_IN, ab_costar },
};

static void ab_toxic_debris(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_MOVE_CATEGORY) == MOVE_CATEGORY_PHYSICAL) {
        BattleHandlerAddSideEffectParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_ADD_SIDE_EFFECT, monId);
        if (p) {
            p->side = GetOpposingSide(GetSideFromMonID(monId));
            p->effect = SIDE_CONDITION_TOXIC_SPIKES;
            p->cont = MakeConditionPermanent();
            BattleHandler_PopWork(flow, p);
        }
    }
}
static const BattleEventHandlerEntry sAbToxicDebris[] = {
    { BATTLE_EVENT_DAMAGE_REACTION, ab_toxic_debris },
};

static void ab_mycelium_might(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId &&
        PML_MoveGetCategory((u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE)) == MOVE_CATEGORY_STATUS) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_SPECIAL_PRIORITY, 0 /* act last in bracket */);
    }
}
static const BattleEventHandlerEntry sAbMyceliumMight[] = {
    { BATTLE_EVENT_CHECK_SPECIAL_PRIORITY, ab_mycelium_might },
};

static void ab_minds_eye_imm(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER_TYPE) == TYPE_GHOST) {
        u8 mt = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE);
        if (mt == TYPE_NORMAL || mt == TYPE_FIGHTING) {
            BattleEventVar_RewriteValue(BATTLE_EVAR_FORCE_NORMAL_FLAG, 1);
        }
    }
}
static void ab_minds_eye_acc(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_EVASION_STAGE) > 6) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_EVASION_STAGE, 6); /* ignore positive evasion */
    }
}
static void ab_minds_eye_stat(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_STAT) == 6 /* Accuracy */ &&
        (s32)BattleEventVar_GetValue(BATTLE_EVAR_AMOUNT) < 0) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_FLAG, 1);
    }
}
static const BattleEventHandlerEntry sAbMindsEye[] = {
    { BATTLE_EVENT_CHECK_TYPE_EFFECTIVENESS, ab_minds_eye_imm },
    { BATTLE_EVENT_CHECK_HIT,                ab_minds_eye_acc },
    { BATTLE_EVENT_CHECK_STAT_CHANGE,        ab_minds_eye_stat },
};

static void ab_supersweet_syrup(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId && monId < 24 &&
        (sSupersweetUsedMask & (1u << monId)) == 0u) {
        sSupersweetUsedMask |= (1u << monId);
        for (u8 id = 0; id < 24; id++) {
            if (!IsAllyMonID(monId, id) && DoesBattleMonExist(&flow->positionPokemon, id)) {
                BattleMon *fm = GetBattleMon(flow, id);
                if (fm && !IsFainted(fm)) push_stat_change(flow, monId, id, 7 /* Evasion */, -1, TRUE);
            }
        }
    }
}
static const BattleEventHandlerEntry sAbSupersweetSyrup[] = {
    { BATTLE_EVENT_MEMBER_IN, ab_supersweet_syrup },
};

static void ab_hospitality(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        for (u8 id = 0; id < 24; id++) {
            if (id != monId && IsAllyMonID(monId, id) && DoesBattleMonExist(&flow->positionPokemon, id)) {
                BattleMon *ally = GetBattleMon(flow, id);
                if (ally && !IsFainted(ally) && ally->core.hp < ally->core.maxHP) {
                    BattleHandlerRecoverHPParam *hp = BattleHandler_PushWork(flow, BATTLE_HANDLER_RECOVER_HP, monId);
                    if (hp) {
                        hp->popup = 1;
                        hp->targetIndex = id;
                        hp->amount = (u16)(ally->core.maxHP / 4u);
                        BattleHandler_PopWork(flow, hp);
                    }
                }
            }
        }
    }
}
static const BattleEventHandlerEntry sAbHospitality[] = {
    { BATTLE_EVENT_MEMBER_IN, ab_hospitality },
};

static void ab_toxic_chain(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        u32 count = (u32)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_COUNT);
        for (u32 i = 0; i < count; i++) {
            u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1 + i);
            BattleMon *t = GetBattleMon(flow, tid);
            if (t && !IsFainted(t) && !CheckCondition(t, CONDITION_POISON) &&
                !DoesMonHaveType(t, TYPE_POISON) && !DoesMonHaveType(t, TYPE_STEEL) &&
                BattleRandom(100) < 30u) {
                BattleHandlerAddConditionParam *cp = BattleHandler_PushWork(flow, BATTLE_HANDLER_ADD_CONDITION, monId);
                if (cp) {
                    cp->popup = 1;
                    cp->condition = CONDITION_POISON;
                    cp->value = MakeConditionBadlyPoisoned();
                    cp->targetIndex = tid;
                    BattleHandler_PopWork(flow, cp);
                }
            }
        }
    }
}
static const BattleEventHandlerEntry sAbToxicChain[] = {
    { 0x83, ab_toxic_chain },
};

static void ab_teraform_zero(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (!m || IsFainted(m)) return;
        BOOL popped = FALSE;
        if (GetWeather(flow) != BTL_WEATHER_NONE) {
            BattleHandlerChangeWeatherParam *wp = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_WEATHER, monId);
            if (wp) { wp->popup = 1; wp->weather = BTL_WEATHER_NONE; wp->duration = 0; BattleHandler_PopWork(flow, wp); popped = TRUE; }
        }
        if (sTerrainKind != BB2_TERRAIN_NONE) {
            if (!popped) BattleHandler_PushRun(flow, BATTLE_HANDLER_ABILITY_POPUP_ADD, monId);
            bb2_terrain_clear(flow);
            if (!popped) BattleHandler_PushRun(flow, BATTLE_HANDLER_ABILITY_POPUP_REMOVE, monId);
        }
    }
}
static const BattleEventHandlerEntry sAbTeraformZero[] = {
    { BATTLE_EVENT_MEMBER_IN,            ab_teraform_zero },
    { BATTLE_EVENT_CHANGE_ABILITY_AFTER, ab_teraform_zero },
};

static void ab_poison_puppeteer(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_CONDITION) == CONDITION_POISON) {
        u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER);
        BattleMon *t = GetBattleMon(flow, tid);
        if (t && !IsFainted(t) && !CheckCondition(t, CONDITION_CONFUSION)) {
            BattleHandlerAddConditionParam *cp = BattleHandler_PushWork(flow, BATTLE_HANDLER_ADD_CONDITION, monId);
            if (cp) {
                cp->popup = 1;
                cp->condition = CONDITION_CONFUSION;
                cp->value = SetConditionTurns((u8)(2 + BattleRandom(4)));
                cp->targetIndex = tid;
                BattleHandler_PopWork(flow, cp);
            }
        }
    }
}
static const BattleEventHandlerEntry sAbPoisonPuppeteer[] = {
    { BATTLE_EVENT_CONDITION_CONFIRMED, ab_poison_puppeteer },
};

/* --- BB2 Custom Abilities 308, 311, 312 (KO boost), 313, 314 --- */

static void ab_piercing_drill_break(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        bb2_check_effective_contact(flow, (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE), monId)) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_FLAG, 1);
    }
}
static void ab_piercing_drill_dmg(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        bb2_check_effective_contact(flow, (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE), monId)) {
        BattleMon *t = GetBattleMon(flow, (u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER));
        if (t && GetTurnFlag(t, 7 /* TURN_FLAG_PROTECT */)) {
            BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x0C00 /* 0.75x through protect */);
        }
    }
}
static const BattleEventHandlerEntry sAbPiercingDrill[] = {
    { BATTLE_EVENT_CHECK_PROTECT_BREAK, ab_piercing_drill_break },
    { BATTLE_EVENT_CALCULATION_DAMAGE,  ab_piercing_drill_dmg },
};

static void ab_spicy_spray(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_SUBSTITUTE_FLAG) == 0) {
        u8 atkId = (u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER);
        BattleMon *am = GetBattleMon(flow, atkId);
        if (am && !IsFainted(am) && !DoesMonHaveType(am, TYPE_FIRE) && !CheckCondition(am, CONDITION_BURN)) {
            BattleHandlerAddConditionParam *cp = BattleHandler_PushWork(flow, BATTLE_HANDLER_ADD_CONDITION, monId);
            if (cp) {
                cp->popup = 1;
                cp->condition = CONDITION_BURN;
                cp->value = MakeConditionPermanent();
                cp->targetIndex = atkId;
                BattleHandler_PopWork(flow, cp);
            }
        }
    }
}
static const BattleEventHandlerEntry sAbSpicySpray[] = {
    { BATTLE_EVENT_DAMAGE_REACTION, ab_spicy_spray },
};

static const BattleEventHandlerEntry sAbEelevate[] = {
    { BATTLE_EVENT_CHECK_NO_EFFECT_3, ab_type_immune_absorb },
    { 0x83,                           ab_ko_stat_boost },
};

static void ab_fire_mane(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE) == TYPE_FIRE) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x1800 /* 1.5x Atk/SpA on Fire moves */);
    }
}
static const BattleEventHandlerEntry sAbFireMane[] = {
    { BATTLE_EVENT_ATTACK_POWER, ab_fire_mane },
};

static void ab_aura_guard(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId &&
        bb2_check_effective_contact(flow, (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE),
                                    (u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER))) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x0800 /* 0.5x contact damage */);
    }
}
static const BattleEventHandlerEntry sAbAuraGuard[] = {
    { BATTLE_EVENT_CALCULATION_DAMAGE, ab_aura_guard },
};

/* --- BB2 Custom G-Max Abilities (400..413) --- */

static void ab_canopy_in(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (!m || IsFainted(m)) return;
        if (GetWeather(flow) != BTL_WEATHER_NONE) {
            BattleHandlerChangeWeatherParam *wp = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_WEATHER, monId);
            if (wp) { wp->popup = 1; wp->weather = BTL_WEATHER_NONE; wp->duration = 0; BattleHandler_PopWork(flow, wp); }
        }
        bb2_terrain_set_ex(flow, BB2_TERRAIN_GRASSY, monId, TRUE);
    }
}
static void ab_canopy_weather(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)monId; (void)work;
    BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_FLAG, 1);
}
static const BattleEventHandlerEntry sAbCanopy[] = {
    { BATTLE_EVENT_MEMBER_IN,            ab_canopy_in },
    { BATTLE_EVENT_CHANGE_ABILITY_AFTER, ab_canopy_in },
    { BATTLE_EVENT_GET_WEATHER,          ab_canopy_weather },
};

static void ab_deadeye_crit(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_CRITICAL_STAGE,
                                    BattleEventVar_GetValue(BATTLE_EVAR_CRITICAL_STAGE) + 1);
    }
}
static void ab_deadeye_dmg(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        BattleEventVar_GetValue(0x45 /* critical flag */) != 0) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x1800 /* 1.5x crit damage */);
    }
}
static const BattleEventHandlerEntry sAbDeadeye[] = {
    { BATTLE_EVENT_CHECK_CRITICAL,     ab_deadeye_crit },
    { BATTLE_EVENT_CALCULATION_DAMAGE, ab_deadeye_dmg },
};

static void ab_boiler(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId) {
        u8 mt = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE);
        if (mt == TYPE_WATER || mt == TYPE_FIRE) {
            push_stat_change(flow, monId, monId, 5 /* Speed */, 2, TRUE);
        }
    }
}
static const BattleEventHandlerEntry sAbBoiler[] = {
    { BATTLE_EVENT_DAMAGE_REACTION, ab_boiler },
};

static void ab_quicksand_in(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        BattleHandlerChangeWeatherParam *wp = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_WEATHER, monId);
        if (wp) { wp->popup = 1; wp->weather = BTL_WEATHER_SANDSTORM; wp->duration = 5; BattleHandler_PopWork(flow, wp); }
    }
}
static void ab_quicksand_trap(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    u8 escMon = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MON);
    if (!IsAllyMonID(monId, escMon)) {
        BattleMon *em = GetBattleMon(flow, escMon);
        if (em && mon_is_grounded(flow, em)) {
            BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_FLAG, 1);
        }
    }
}
static const BattleEventHandlerEntry sAbQuicksand[] = {
    { BATTLE_EVENT_MEMBER_IN,            ab_quicksand_in },
    { BATTLE_EVENT_CHANGE_ABILITY_AFTER, ab_quicksand_in },
    { BATTLE_EVENT_CHECK_ESCAPE_BLOCKED, ab_quicksand_trap },
};

static void ab_stun_shock_pow(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        is_sound_move((u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE))) {
        BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 5325 /* 1.3x */);
    }
}
static void ab_stun_shock_poison(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        bb2_check_effective_contact(flow, (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE), monId)) {
        u32 count = (u32)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_COUNT);
        for (u32 i = 0; i < count; i++) {
            u8 tid = (u8)BattleEventVar_GetValue(BATTLE_EVAR_TARGET_1 + i);
            BattleMon *t = GetBattleMon(flow, tid);
            if (t && !IsFainted(t) && !CheckCondition(t, CONDITION_POISON) &&
                !DoesMonHaveType(t, TYPE_POISON) && !DoesMonHaveType(t, TYPE_STEEL) &&
                BattleRandom(100) < 30u) {
                BattleHandlerAddConditionParam *cp = BattleHandler_PushWork(flow, BATTLE_HANDLER_ADD_CONDITION, monId);
                if (cp) { cp->popup = 1; cp->condition = CONDITION_POISON; cp->value = MakeConditionPermanent(); cp->targetIndex = tid; BattleHandler_PopWork(flow, cp); }
            }
        }
    }
}
static const BattleEventHandlerEntry sAbStunShock[] = {
    { BATTLE_EVENT_MOVE_POWER, ab_stun_shock_pow },
    { 0x83,                    ab_stun_shock_poison },
};

static void ab_one_blow_pow(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        bb2_check_effective_contact(flow, (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE), monId)) {
        BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x1333 /* 1.2x */);
    }
}
static const BattleEventHandlerEntry sAbOneBlow[] = {
    { BATTLE_EVENT_MOVE_POWER,          ab_one_blow_pow },
    { BATTLE_EVENT_CHECK_PROTECT_BREAK, ab_piercing_drill_break },
};

static void ab_rapid_flow_spe(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId && GetWeather(flow) == BTL_WEATHER_RAIN) {
        BattleEventVar_MulValue(BATTLE_EVAR_RATIO, 0x2000 /* 2.0x in Rain */);
    }
}
static const BattleEventHandlerEntry sAbRapidFlow[] = {
    { BATTLE_EVENT_CHECK_PROTECT_BREAK, ab_piercing_drill_break },
    { BATTLE_EVENT_CALCULATION_SPEED,   ab_rapid_flow_spe },
};

static void ab_soul_engine_self_drop(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        (s32)BattleEventVar_GetValue(BATTLE_EVAR_AMOUNT) < 0) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_FAIL_FLAG, 1);
    }
}
static const BattleEventHandlerEntry sAbSoulEngine[] = {
    { 0x83,                           ab_ko_stat_boost },
    { BATTLE_EVENT_CHECK_STAT_CHANGE, ab_soul_engine_self_drop },
};

static void ab_underdog(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        BattleMon *t = GetBattleMon(flow, (u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER));
        if (m && t) {
            u32 myTot = (u32)m->core.maxHP + (u32)RawBattleMonStat(m, BATTLEMON_ATTACK) +
                        (u32)RawBattleMonStat(m, BATTLEMON_DEFENSE) + (u32)RawBattleMonStat(m, BATTLEMON_SP_ATTACK) +
                        (u32)RawBattleMonStat(m, BATTLEMON_SP_DEFENSE) + (u32)RawBattleMonStat(m, BATTLEMON_SPEED);
            u32 foeTot = (u32)t->core.maxHP + (u32)RawBattleMonStat(t, BATTLEMON_ATTACK) +
                         (u32)RawBattleMonStat(t, BATTLEMON_DEFENSE) + (u32)RawBattleMonStat(t, BATTLEMON_SP_ATTACK) +
                         (u32)RawBattleMonStat(t, BATTLEMON_SP_DEFENSE) + (u32)RawBattleMonStat(t, BATTLEMON_SPEED);
            if (foeTot > myTot) {
                BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 5325 /* 1.3x */);
            }
        }
    }
}
static const BattleEventHandlerEntry sAbUnderdog[] = {
    { BATTLE_EVENT_MOVE_POWER, ab_underdog },
};

static void ab_molten_core_imm(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId && monId < 24) {
        u8 mt = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE);
        if (mt == TYPE_FIRE || mt == TYPE_GROUND) {
            BattleEventVar_RewriteValue(BATTLE_EVAR_NO_EFFECT_FLAG, 1);
            sMoltenCoreBoostMask |= (1u << monId);
        }
    }
}
static void ab_molten_core_pow(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId && monId < 24 &&
        BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE) == TYPE_FIRE &&
        (sMoltenCoreBoostMask & (1u << monId)) != 0u) {
        BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x1800 /* 1.5x */);
    }
}
static const BattleEventHandlerEntry sAbMoltenCore[] = {
    { BATTLE_EVENT_CHECK_NO_EFFECT_3, ab_molten_core_imm },
    { BATTLE_EVENT_MOVE_POWER,        ab_molten_core_pow },
};

static void ab_thunder_fist_imm(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE) == TYPE_ELECTRIC) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_NO_EFFECT_FLAG, 1);
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && m->core.hp < m->core.maxHP) {
            BattleHandlerRecoverHPParam *hp = BattleHandler_PushWork(flow, BATTLE_HANDLER_RECOVER_HP, monId);
            if (hp) { hp->popup = 1; hp->targetIndex = monId; hp->amount = (u16)(m->core.maxHP / 4u); BattleHandler_PopWork(flow, hp); }
        }
    }
}
static void ab_thunder_fist_pow(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        getMoveFlag((u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE), 7 /* MOVE_FLAG_PUNCH */)) {
        BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 0x1333 /* 1.2x */);
    }
}
static const BattleEventHandlerEntry sAbThunderFist[] = {
    { BATTLE_EVENT_CHECK_NO_EFFECT_3, ab_thunder_fist_imm },
    { BATTLE_EVENT_MOVE_POWER,        ab_thunder_fist_pow },
};

static void ab_storm_commander_imm(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE) == TYPE_WATER) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_NO_EFFECT_FLAG, 1);
        push_stat_change(flow, monId, monId, 3 /* SpA */, 1, TRUE);
    }
}
static void ab_storm_commander_pow(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId && GetWeather(flow) == BTL_WEATHER_RAIN) {
        u8 mt = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE);
        if (mt == TYPE_WATER || mt == TYPE_DRAGON) {
            BattleEventVar_MulValue(BATTLE_EVAR_POWER_RATIO, 5325 /* 1.3x */);
        }
    }
}
static const BattleEventHandlerEntry sAbStormCommander[] = {
    { BATTLE_EVENT_CHECK_NO_EFFECT_3, ab_storm_commander_imm },
    { BATTLE_EVENT_MOVE_POWER,        ab_storm_commander_pow },
};

static void ab_nihil_core_imm(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE) == TYPE_DRAGON &&
        BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER_TYPE) == BB2_TYPE_FAIRY) {
        BattleEventVar_RewriteValue(BATTLE_EVAR_FORCE_NORMAL_FLAG, 1);
    }
}
static void ab_nihil_core_def(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_MOVE_TYPE) == TYPE_DRAGON) {
        BattleMon *t = GetBattleMon(flow, (u8)BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER));
        if (t) {
            u8 cat = (u8)BattleEventVar_GetValue(BATTLE_EVAR_MOVE_CATEGORY);
            u32 rawDef = (u32)RawBattleMonStat(t, (cat == MOVE_CATEGORY_SPECIAL) ? BATTLEMON_SP_DEFENSE : BATTLEMON_DEFENSE);
            BattleEventVar_RewriteValue(BATTLE_EVAR_DEFENSE, rawDef);
        }
    }
}
static const BattleEventHandlerEntry sAbNihilCore[] = {
    { BATTLE_EVENT_CHECK_TYPE_EFFECTIVENESS, ab_nihil_core_imm },
    { BATTLE_EVENT_TARGET_DEFENSE,           ab_nihil_core_def },
};

static void ab_noop_marker(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)monId; (void)work;
}
static const BattleEventHandlerEntry sAbMarker[] = {
    { BATTLE_EVENT_ACTION_START, ab_noop_marker },
};

/* --- Final 5 Species-Specific Gen 8-9 Abilities (100% 164/164 Coverage) --- */

static void ab_gulp_missile_trigger(BattleServerFlow *flow, u8 monId, u16 mid) {
    if (mid == 57u /* Surf */ || mid == 291u /* Dive */) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && !m->core.transformed && m->core.species == 865u /* Cramorant */ && m->form == 0u && !IsFainted(m)) {
            u8 dstForm = (m->core.hp > m->core.maxHP / 2u) ? 1u /* Gulping */ : 2u /* Gorging */;
            BattleHandlerChangeFormParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_FORM, monId);
            if (p) { p->popup = 1; p->monIndex = monId; p->form = dstForm; BattleHandler_PopWork(flow, p); }
        }
    }
}
static void ab_gulp_missile_move(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId) {
        ab_gulp_missile_trigger(flow, monId, (u16)BattleEventVar_GetValue(BATTLE_EVAR_MOVE));
    }
}
static void ab_gulp_missile_dive_charge(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER) == monId && flow && flow->moveParam) {
        ab_gulp_missile_trigger(flow, monId, flow->moveParam->move);
    }
}
static void ab_gulp_missile_hit(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_DEFENDER) == monId &&
        BattleEventVar_GetValue(BATTLE_EVAR_SUBSTITUTE_FLAG) == 0) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && !m->core.transformed && m->core.species == 865u && (m->form == 1u || m->form == 2u)) {
            u8 oldForm = m->form;
            u8 atkId = (u8)BattleEventVar_GetValue(BATTLE_EVAR_ATTACKER);
            BattleMon *am = GetBattleMon(flow, atkId);
            BattleHandlerChangeFormParam *fp = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_FORM, monId);
            if (fp) { fp->popup = 1; fp->monIndex = monId; fp->form = 0u; BattleHandler_PopWork(flow, fp); }
            if (am && !IsFainted(am)) {
                u16 dmg = (u16)(am->core.maxHP / 4u);
                if (dmg == 0) dmg = 1;
                BattleHandlerDamageParam *dp = BattleHandler_PushWork(flow, BATTLE_HANDLER_DAMAGE, monId);
                if (dp) { dp->targetIndex = atkId; dp->amount = dmg; BattleHandler_PopWork(flow, dp); }
                if (oldForm == 1u) {
                    push_stat_change(flow, monId, atkId, 2 /* Def */, -1, FALSE);
                } else if (!CheckCondition(am, CONDITION_PARALYSIS) && !DoesMonHaveType(am, TYPE_ELECTRIC)) {
                    BattleHandlerAddConditionParam *cp = BattleHandler_PushWork(flow, BATTLE_HANDLER_ADD_CONDITION, monId);
                    if (cp) { cp->condition = CONDITION_PARALYSIS; cp->value = MakeConditionPermanent(); cp->targetIndex = atkId; BattleHandler_PopWork(flow, cp); }
                }
            }
        }
    }
}
static const BattleEventHandlerEntry sAbGulpMissile[] = {
    { BATTLE_EVENT_CHARGE_START,    ab_gulp_missile_dive_charge },
    { 0x84,                         ab_gulp_missile_move },
    { BATTLE_EVENT_DAMAGE_REACTION, ab_gulp_missile_hit },
};

static void ab_hunger_switch(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && !m->core.transformed && m->core.species == 890u /* Morpeko */ && !IsFainted(m)) {
            BattleHandlerChangeFormParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_FORM, monId);
            if (p) { p->popup = 1; p->monIndex = monId; p->form = (m->form == 0u) ? 1u : 0u; BattleHandler_PopWork(flow, p); }
        }
    }
}
static const BattleEventHandlerEntry sAbHungerSwitch[] = {
    { BATTLE_EVENT_TURN_CHECK_END, ab_hunger_switch },
};

static void ab_zero_to_hero_out(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)flow; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId && monId < 24) {
        sZeroToHeroSwitchedMask |= (1u << monId);
    }
}
static void ab_zero_to_hero_in(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId && monId < 24 &&
        (sZeroToHeroSwitchedMask & (1u << monId)) != 0u) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && !m->core.transformed && m->core.species == 938u /* Palafin */ && m->form == 0u) {
            BattleHandlerChangeFormParam *p = BattleHandler_PushWork(flow, BATTLE_HANDLER_CHANGE_FORM, monId);
            if (p) { p->popup = 1; p->monIndex = monId; p->form = 1u; BattleHandler_PopWork(flow, p); }
        }
    }
}
static const BattleEventHandlerEntry sAbZeroToHero[] = {
    { BATTLE_EVENT_SWITCH_OUT, ab_zero_to_hero_out },
    { BATTLE_EVENT_MEMBER_IN,  ab_zero_to_hero_in },
};

static void ab_commander(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (!m || IsFainted(m) || m->core.species != 941u /* Tatsugiri */) return;
        for (u8 id = 0; id < 24; id++) {
            if (id != monId && IsAllyMonID(monId, id) && DoesBattleMonExist(&flow->positionPokemon, id) &&
                (sCommanderUsedMask & (1u << id)) == 0u) {
                BattleMon *ally = GetBattleMon(flow, id);
                if (ally && !IsFainted(ally) && ally->core.species == 940u /* Dondozo */) {
                    sCommanderUsedMask |= (1u << id);
                    for (u8 st = 1; st <= 5; st++) {
                        push_stat_change(flow, monId, id, st, 2, st == 1);
                    }
                    break;
                }
            }
        }
    }
}
static const BattleEventHandlerEntry sAbCommander[] = {
    { BATTLE_EVENT_MEMBER_IN,        ab_commander },
    { BATTLE_EVENT_TURN_CHECK_BEGIN, ab_commander },
};

static void ab_embody_aspect(BattleEventItem *item, BattleServerFlow *flow, u8 monId, s32 *work) {
    (void)item; (void)work;
    if (BattleEventVar_GetValue(BATTLE_EVAR_MON) == monId) {
        BattleMon *m = GetBattleMon(flow, monId);
        if (m && !IsFainted(m) && m->core.species == 1051u /* Ogerpon */) {
            u8 st = 5; /* Teal -> Speed */
            if (m->form == 1u) st = 4; /* Wellspring -> SpD */
            else if (m->form == 2u) st = 1; /* Hearthflame -> Atk */
            else if (m->form == 3u) st = 2; /* Cornerstone -> Def */
            push_stat_change(flow, monId, monId, st, 1, TRUE);
        }
    }
}
static const BattleEventHandlerEntry sAbEmbodyAspect[] = {
    { BATTLE_EVENT_MEMBER_IN,            ab_embody_aspect },
    { BATTLE_EVENT_CHANGE_ABILITY_AFTER, ab_embody_aspect },
};

BattleEventItem *bb2_ability_add_extra_item_gen69(BattleMon *mon, u16 ability, u8 monId, u32 pri, u32 subPri) {
    (void)mon;
    const BattleEventHandlerEntry *tbl = NULL;
    u32 cnt = 0;

    switch (ability) {
    case 165u: /* Aroma Veil */
    case 175u: /* Sweet Veil */
        tbl = sAbVeil; cnt = NELEMS(sAbVeil); break;
    case 166u: /* Flower Veil */
        tbl = sAbFlowerVeil; cnt = NELEMS(sAbFlowerVeil); break;
    case 257u: /* Pastel Veil */
        tbl = sAbPastelVeil; cnt = NELEMS(sAbPastelVeil); break;
    case 167u: /* Cheek Pouch */
        tbl = sAbCheekPouch; cnt = NELEMS(sAbCheekPouch); break;
    case 168u: /* Protean */
    case 236u: /* Libero */
        tbl = sAbProtean; cnt = NELEMS(sAbProtean); break;
    case 170u: /* Magician */
        tbl = sAbMagician; cnt = NELEMS(sAbMagician); break;
    case 171u: /* Bulletproof */
        tbl = sAbBulletproof; cnt = NELEMS(sAbBulletproof); break;
    case 172u: /* Competitive */
        tbl = sAbCompetitive; cnt = NELEMS(sAbCompetitive); break;
    case 173u: /* Strong Jaw */
    case 178u: /* Mega Launcher */
    case 292u: /* Sharpness */
        tbl = sAbMoveClass15x; cnt = NELEMS(sAbMoveClass15x); break;
    case 176u: /* Stance Change */
        tbl = sAbStanceChange; cnt = NELEMS(sAbStanceChange); break;
    case 177u: /* Gale Wings */
        tbl = sAbGaleWings; cnt = NELEMS(sAbGaleWings); break;
    case 179u: /* Grass Pelt */
        tbl = sAbGrassPelt; cnt = NELEMS(sAbGrassPelt); break;
    case 180u: /* Symbiosis */
        tbl = sAbSymbiosis; cnt = NELEMS(sAbSymbiosis); break;
    case 193u: /* Wimp Out */
    case 194u: /* Emergency Exit */
    case 201u: /* Berserk */
    case 271u: /* Anger Shell */
        tbl = sAbHpThreshold; cnt = NELEMS(sAbHpThreshold); break;
    case 197u: /* Shields Down */
        tbl = sAbShieldsDown; cnt = NELEMS(sAbShieldsDown); break;
    case 198u: /* Stakeout */
        tbl = sAbStakeout; cnt = NELEMS(sAbStakeout); break;
    case 203u: /* Long Reach */
        tbl = sAbLongReach; cnt = NELEMS(sAbLongReach); break;
    case 204u: /* Liquid Voice */
        tbl = sAbLiquidVoice; cnt = NELEMS(sAbLiquidVoice); break;
    case 205u: /* Triage */
        tbl = sAbTriage; cnt = NELEMS(sAbTriage); break;
    case 208u: /* Schooling */
    case 211u: /* Power Construct */
        tbl = sAbHpForm; cnt = NELEMS(sAbHpForm); break;
    case 215u: /* Innards Out */
        tbl = sAbInnardsOut; cnt = NELEMS(sAbInnardsOut); break;
    case 217u: /* Battery */
    case 249u: /* Power Spot */
        tbl = sAbAllyPowerBoost; cnt = NELEMS(sAbAllyPowerBoost); break;
    case 222u: /* Receiver */
    case 223u: /* Power of Alchemy */
        tbl = sAbReceiver; cnt = NELEMS(sAbReceiver); break;
    case 225u: /* RKS System */
        tbl = sAbRksSystem; cnt = NELEMS(sAbRksSystem); break;
    case 230u: /* Full Metal Body */
    case 240u: /* Mirror Armor */
        tbl = sAbStatDropBlock; cnt = NELEMS(sAbStatDropBlock); break;
    case 238u: /* Cotton Down */
        tbl = sAbCottonDown; cnt = NELEMS(sAbCottonDown); break;
    case 245u: /* Sand Spit */
        tbl = sAbSandSpit; cnt = NELEMS(sAbSandSpit); break;
    case 250u: /* Mimicry */
        tbl = sAbMimicry; cnt = NELEMS(sAbMimicry); break;
    case 251u: /* Screen Cleaner */
        tbl = sAbScreenCleaner; cnt = NELEMS(sAbScreenCleaner); break;
    case 253u: /* Perish Body */
    case 254u: /* Wandering Spirit */
    case 268u: /* Lingering Aroma */
        tbl = sAbContactReaction; cnt = NELEMS(sAbContactReaction); break;
    case 259u: /* Quick Draw */
        tbl = sAbQuickDraw; cnt = NELEMS(sAbQuickDraw); break;
    case 261u: /* Curious Medicine */
        tbl = sAbCuriousMedicine; cnt = NELEMS(sAbCuriousMedicine); break;
    case 270u: /* Thermal Exchange */
        tbl = sAbThermalExchange; cnt = NELEMS(sAbThermalExchange); break;
    case 275u: /* Guard Dog */
        tbl = sAbGuardDog; cnt = NELEMS(sAbGuardDog); break;
    case 277u: /* Wind Power */
    case 280u: /* Electromorphosis */
        tbl = sAbChargeOnHit; cnt = NELEMS(sAbChargeOnHit); break;
    case 281u: /* Protosynthesis */
    case 282u: /* Quark Drive */
        tbl = sAbParadox; cnt = NELEMS(sAbParadox); break;
    case 290u: /* Opportunist */
        tbl = sAbOpportunist; cnt = NELEMS(sAbOpportunist); break;
    case 291u: /* Cud Chew */
        tbl = sAbCudChew; cnt = NELEMS(sAbCudChew); break;
    case 294u: /* Costar */
        tbl = sAbCostar; cnt = NELEMS(sAbCostar); break;
    case 295u: /* Toxic Debris */
        tbl = sAbToxicDebris; cnt = NELEMS(sAbToxicDebris); break;
    case 298u: /* Mycelium Might */
        tbl = sAbMyceliumMight; cnt = NELEMS(sAbMyceliumMight); break;
    case 299u: /* Mind's Eye */
        tbl = sAbMindsEye; cnt = NELEMS(sAbMindsEye); break;
    case 300u: /* Supersweet Syrup */
        tbl = sAbSupersweetSyrup; cnt = NELEMS(sAbSupersweetSyrup); break;
    case 301u: /* Hospitality */
        tbl = sAbHospitality; cnt = NELEMS(sAbHospitality); break;
    case 302u: /* Toxic Chain */
        tbl = sAbToxicChain; cnt = NELEMS(sAbToxicChain); break;
    case 306u: /* Teraform Zero */
        tbl = sAbTeraformZero; cnt = NELEMS(sAbTeraformZero); break;
    case 307u: /* Poison Puppeteer */
        tbl = sAbPoisonPuppeteer; cnt = NELEMS(sAbPoisonPuppeteer); break;
    case 308u: /* Piercing Drill */
        tbl = sAbPiercingDrill; cnt = NELEMS(sAbPiercingDrill); break;
    case 311u: /* Spicy Spray */
        tbl = sAbSpicySpray; cnt = NELEMS(sAbSpicySpray); break;
    case 312u: /* Eelevate (Ground immune + KO highest-stat boost) */
        tbl = sAbEelevate; cnt = NELEMS(sAbEelevate); break;
    case 313u: /* Fire Mane */
        tbl = sAbFireMane; cnt = NELEMS(sAbFireMane); break;
    case 314u: /* Aura Guard */
        tbl = sAbAuraGuard; cnt = NELEMS(sAbAuraGuard); break;
    case 183u: /* Gooey */
    case 221u: /* Tangling Hair */
        tbl = sAbGooey; cnt = NELEMS(sAbGooey); break;
    case 192u: /* Stamina */
        tbl = sAbStamina; cnt = NELEMS(sAbStamina); break;
    case 195u: /* Water Compaction */
        tbl = sAbWaterCompaction; cnt = NELEMS(sAbWaterCompaction); break;
    case 243u: /* Steam Engine */
        tbl = sAbSteamEngine; cnt = NELEMS(sAbSteamEngine); break;
    case 196u: /* Merciless */
        tbl = sAbMerciless; cnt = NELEMS(sAbMerciless); break;
    case 199u: /* Water Bubble */
    case 200u: /* Steelworker */
    case 252u: /* Steely Spirit */
    case 262u: /* Transistor */
    case 263u: /* Dragon's Maw */
    case 276u: /* Rocky Payload */
        tbl = sAbTypePowerBoost; cnt = NELEMS(sAbTypePowerBoost); break;
    case 226u: /* Electric Surge */
    case 227u: /* Psychic Surge */
    case 228u: /* Misty Surge */
    case 229u: /* Grassy Surge */
        tbl = sAbSurge; cnt = NELEMS(sAbSurge); break;
    case 269u: /* Seed Sower */
        tbl = sAbSeedSower; cnt = NELEMS(sAbSeedSower); break;
    case 234u: /* Intrepid Sword */
    case 235u: /* Dauntless Shield */
        tbl = sAbEntryStatBoost; cnt = NELEMS(sAbEntryStatBoost); break;
    case 246u: /* Ice Scales */
        tbl = sAbIceScales; cnt = NELEMS(sAbIceScales); break;
    case 231u: /* Shadow Shield */
        tbl = sAbShadowShield; cnt = NELEMS(sAbShadowShield); break;
    case 232u: /* Prism Armor */
    case 233u: /* Neuroforce */
        tbl = sAbSeDamageMod; cnt = NELEMS(sAbSeDamageMod); break;
    case 244u: /* Punk Rock */
        tbl = sAbPunkRock; cnt = NELEMS(sAbPunkRock); break;
    case 207u: /* Surge Surfer */
        tbl = sAbSurgeSurfer; cnt = NELEMS(sAbSurgeSurfer); break;
    case 273u: /* Well-Baked Body */
    case 274u: /* Wind Rider */
    case 283u: /* Good as Gold */
    case 297u: /* Earth Eater */
        tbl = sAbTypeImmune; cnt = NELEMS(sAbTypeImmune); break;
    case 272u: /* Purifying Salt */
        tbl = sAbPurifyingSalt; cnt = NELEMS(sAbPurifyingSalt); break;
    case 293u: /* Supreme Overlord */
        tbl = sAbSupremeOverlord; cnt = NELEMS(sAbSupremeOverlord); break;
    case 220u: /* Soul-Heart */
        tbl = sAbSoulHeart; cnt = NELEMS(sAbSoulHeart); break;
    case 224u: /* Beast Boost */
    case 264u: /* Chilling Neigh */
    case 265u: /* Grim Neigh */
    case 266u: /* As One (Chilling Neigh) */
    case 267u: /* As One (Grim Neigh) */
        tbl = sAbKoBoost; cnt = NELEMS(sAbKoBoost); break;
    case 288u: /* Orichalcum Pulse */
    case 289u: /* Hadron Engine */
        tbl = sAbOrichalcumHadron; cnt = NELEMS(sAbOrichalcumHadron); break;
    case 309u: /* Dragonize */
        tbl = sAbDragonize; cnt = NELEMS(sAbDragonize); break;
    /* BB2 Custom G-Max Abilities (400..413) */
    case 400u: /* Canopy */
        tbl = sAbCanopy; cnt = NELEMS(sAbCanopy); break;
    case 401u: /* Deadeye */
        tbl = sAbDeadeye; cnt = NELEMS(sAbDeadeye); break;
    case 402u: /* Boiler */
        tbl = sAbBoiler; cnt = NELEMS(sAbBoiler); break;
    case 403u: /* Quicksand */
        tbl = sAbQuicksand; cnt = NELEMS(sAbQuicksand); break;
    case 404u: /* Stun Shock */
        tbl = sAbStunShock; cnt = NELEMS(sAbStunShock); break;
    case 405u: /* One Blow */
        tbl = sAbOneBlow; cnt = NELEMS(sAbOneBlow); break;
    case 406u: /* Rapid Flow */
        tbl = sAbRapidFlow; cnt = NELEMS(sAbRapidFlow); break;
    case 407u: /* Soul Engine */
        tbl = sAbSoulEngine; cnt = NELEMS(sAbSoulEngine); break;
    case 408u: /* Underdog */
        tbl = sAbUnderdog; cnt = NELEMS(sAbUnderdog); break;
    case 409u: /* Molten Core */
        tbl = sAbMoltenCore; cnt = NELEMS(sAbMoltenCore); break;
    case 410u: /* Thunder Fist */
        tbl = sAbThunderFist; cnt = NELEMS(sAbThunderFist); break;
    case 411u: /* Storm Commander */
        tbl = sAbStormCommander; cnt = NELEMS(sAbStormCommander); break;
    case 412u: /* Nihil Core */
        tbl = sAbNihilCore; cnt = NELEMS(sAbNihilCore); break;
    case 237u: /* Ball Fetch */
    case 239u: /* Propeller Tail */
    case 242u: /* Stalwart */
    case 413u: /* Endless Nightmare (turn-end chip in bb2_moves_on_turn_end) */
        tbl = sAbMarker; cnt = NELEMS(sAbMarker); break;
    case 241u: /* Gulp Missile */
        tbl = sAbGulpMissile; cnt = NELEMS(sAbGulpMissile); break;
    case 258u: /* Hunger Switch */
        tbl = sAbHungerSwitch; cnt = NELEMS(sAbHungerSwitch); break;
    case 278u: /* Zero to Hero */
        tbl = sAbZeroToHero; cnt = NELEMS(sAbZeroToHero); break;
    case 279u: /* Commander */
        tbl = sAbCommander; cnt = NELEMS(sAbCommander); break;
    case 303u: /* Embody Aspect */
        tbl = sAbEmbodyAspect; cnt = NELEMS(sAbEmbodyAspect); break;
    default:
        return NULL;
    }

    return BattleEvent_AddItem(BATTLE_EVENT_FACTOR_ABILITY, ability, pri, subPri, monId, tbl, cnt);
}
