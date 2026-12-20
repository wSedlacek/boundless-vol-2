#include "bb2_cascade.h"
#include "bb2_battle.h"
#include "bb2_battle_moves.h"
#include "battle_ai_strategy.h"
#include "battle/handler/handler_ability_handlers.h"

extern int bb2_room_after_setup(u32 move);

#include "battle/ai/ai_trainer_ai.h"
#include "battle/battle_field.h"
#include "battle/battle_handler.h"
#include "battle/battle_main.h"
#include "battle/battle_pokemon_param.h"
#include "battle/client/client.h"
#include "battle/handler/handler_common.h"
#include "battle/handler/handler_move_handlers.h"
#include "battle/record/record_faint_record.h"
#include "battle/server/server.h"
#include "battle/server/server_calculation.h"
#include "battle/server/server_flow.h"
#include "constants/battle.h"
#include "constants/items.h"
#include "constants/moves.h"
#include "constants/types.h"
#include "nitro/mi.h"
#include "pml/pml_item.h"
#include "pml/pml_move_tool.h"
#include "system/game/game_vm.h"

/* Native Boundless AI adapters. The legacy filename is retained for the patch
 * stack; shared policy rules are pinned to the Vol. II source integration lock. */

#define BB2_TYPE_FAIRY 17u
#define BB2_TYPE_NULL  18u

enum {
    BB2_ABIL_BATTLE_ARMOR    = 4,
    BB2_ABIL_VOLT_ABSORB     = 10,
    BB2_ABIL_WATER_ABSORB    = 11,
    BB2_ABIL_FLASH_FIRE      = 18,
    BB2_ABIL_LEVITATE        = 26,
    BB2_ABIL_LIGHTNINGROD    = 31,
    BB2_ABIL_CHLOROPHYLL     = 34,
    BB2_ABIL_SOUNDPROOF      = 43,
    BB2_ABIL_THICK_FAT       = 47,
    BB2_ABIL_OVERGROW        = 65,
    BB2_ABIL_BLAZE           = 66,
    BB2_ABIL_TORRENT         = 67,
    BB2_ABIL_SWARM           = 68,
    BB2_ABIL_SHELL_ARMOR     = 75,
    BB2_ABIL_MOTOR_DRIVE     = 78,
    BB2_ABIL_RIVALRY         = 79,
    BB2_ABIL_HEATPROOF       = 85,
    BB2_ABIL_DRY_SKIN        = 87,
    BB2_ABIL_SKILL_LINK      = 92,
    BB2_ABIL_SOLAR_POWER     = 94,
    BB2_ABIL_NORMALIZE       = 96,
    BB2_ABIL_SNIPER          = 97,
    BB2_ABIL_TECHNICIAN      = 101,
    BB2_ABIL_MOLD_BREAKER    = 104,
    BB2_ABIL_TINTED_LENS     = 110,
    BB2_ABIL_SCRAPPY         = 113,
    BB2_ABIL_STORM_DRAIN     = 114,
    BB2_ABIL_FLOWER_GIFT     = 122,
    BB2_ABIL_HEAVY_METAL     = 134,
    BB2_ABIL_LIGHT_METAL     = 135,
    BB2_ABIL_OVERCOAT        = 142,
    BB2_ABIL_ILLUSION        = 149,
    BB2_ABIL_SAP_SIPPER      = 157,
    BB2_ABIL_TURBOBLAZE      = 163,
    BB2_ABIL_TERAVOLT        = 164,
    BB2_ABIL_BULLETPROOF     = 171,
    BB2_ABIL_REFRIGERATE     = 174,
    BB2_ABIL_PIXILATE        = 182,
    BB2_ABIL_AERILATE        = 184,
    BB2_ABIL_GALVANIZE       = 206,
    BB2_ABIL_CORROSION       = 212,
    BB2_ABIL_QUEENLY_MAJESTY = 214,
    BB2_ABIL_FLUFFY          = 218,
    BB2_ABIL_DAZZLING        = 219,
    BB2_ABIL_PURIFYING_SALT  = 272,
    BB2_ABIL_WELL_BAKED_BODY = 273,
    BB2_ABIL_WIND_RIDER      = 274,
    BB2_ABIL_GOOD_AS_GOLD    = 283,
    BB2_ABIL_ARMOR_TAIL      = 296,
    BB2_ABIL_EARTH_EATER     = 297,
    BB2_ABIL_DRAGONIZE       = 309,
    BB2_ABIL_EELEVATE        = 312,
};

enum {
    BB2_MOVE_FREEZE_DRY       = 573,
    BB2_MOVE_PARTING_SHOT     = 575,
    BB2_MOVE_SOLAR_BLADE      = 669,
    BB2_MOVE_POWER_TRIP       = 681,
    BB2_MOVE_STOMPING_TANTRUM = 707,
    BB2_MOVE_SCALE_SHOT       = 799,
    BB2_MOVE_METEOR_BEAM      = 800,
    BB2_MOVE_FLIP_TURN        = 812,
    BB2_MOVE_TRIPLE_AXEL      = 813,
    BB2_MOVE_DUAL_WINGBEAT    = 814,
    BB2_MOVE_WICKED_BLOW      = 817,
    BB2_MOVE_FLOWER_TRICK     = 870,
    BB2_MOVE_TRAILBLAZE       = 885,
    BB2_MOVE_ELECTRO_SHOT     = 905,
    BB2_MOVE_TEMPER_FLARE     = 915,
};

static u32 s_illusionDisguiseIdx = 0;

static const u16 kNaturePowerTerrainMoves[9] = {
    402, /* Seed Bomb */
    161, /* Tri Attack */
    59,  /* Blizzard */
    161, /* Tri Attack */
    426, /* Mud Bomb */
    157, /* Rock Slide */
    89,  /* Earthquake */
    56,  /* Hydro Pump */
    58,  /* Ice Beam */
};

static const u16 kBulletproofMoves[] = {
    491, 396, 140, 690, 331, 121, 486, 412, 411, 360, 301,
    443, 426, 296, 190, 676, 780, 350, 439, 545, 402, 247, 188, 903, 311, 192,
};

static const u16 kWindMoves[] = {
    403, 542, 257, 466, 318, 16, 59, 572, 584, 177, 196, 366, 239, 18, 314,
    13, 846, 848, 847, 831,
};

static const u16 kAlwaysCritMoves[] = {
    MOVE_STORM_THROW,
    MOVE_FROST_BREATH,
    BB2_MOVE_WICKED_BLOW,
    BB2_MOVE_FLOWER_TRICK,
    729u, /* Zippy Zap */
    818u, /* Surging Strikes */
};

static int move_in_table(const u16 *tbl, u32 count, u32 moveId) {
    for (u32 i = 0; i < count; i++) {
        if ((u32)tbl[i] == moveId) {
            return 1;
        }
    }
    return 0;
}

static int has_mold_breaker(BattleMon *mon) {
    u32 abil = GetBattleMonStat(mon, BATTLEMON_EFFECTIVE_ABILITY);
    return (abil == BB2_ABIL_MOLD_BREAKER || abil == BB2_ABIL_TERAVOLT || abil == BB2_ABIL_TURBOBLAZE);
}

static int is_ally_fainted_last_turn(BattleServerFlow *sf, u8 monId) {
    BattleFaintRecord *hist = BattleServerFlow_GetFaintRecord(sf);
    u32 cnt = BattleFaintRecord_GetCount(hist, 1);
    for (u32 i = 0; i < cnt; i++) {
        u8 fid = BattleFaintRecord_GetMonId(hist, 1, (u8)i);
        if (IsAllyMonID(monId, fid)) {
            return 1;
        }
    }
    return 0;
}

static u32 projected_type_eff(u32 moveType, u32 moveId, u32 atkAbil, PokemonTypePair defTypePair, int grounded) {
    if (moveType >= BB2_TYPE_NULL) {
        return TYPE_EFFECTIVENESS_NORMAL;
    }

    u8 t1 = PokemonTypePair_GetType1(defTypePair);
    u32 t2 = PokemonTypePair_GetType2(defTypePair);
    BOOL mono = PokemonTypePair_IsMonotype(defTypePair);

    u32 e1;
    if (grounded && moveType == TYPE_GROUND && t1 == TYPE_FLYING) {
        e1 = TYPE_EFFECTIVENESS_NORMAL;
    } else if (moveId == BB2_MOVE_FREEZE_DRY && t1 == TYPE_WATER) {
        e1 = TYPE_EFFECTIVENESS_DOUBLE;
    } else if (atkAbil == BB2_ABIL_SCRAPPY && (moveType == TYPE_NORMAL || moveType == TYPE_FIGHTING) && t1 == TYPE_GHOST) {
        e1 = TYPE_EFFECTIVENESS_NORMAL;
    } else if (atkAbil == BB2_ABIL_CORROSION && moveType == TYPE_POISON && t1 == TYPE_STEEL) {
        e1 = TYPE_EFFECTIVENESS_NORMAL;
    } else if (atkAbil == 412u /* Nihil Core */ && moveType == TYPE_DRAGON && t1 == BB2_TYPE_FAIRY) {
        e1 = TYPE_EFFECTIVENESS_NORMAL;
    } else {
        e1 = (u32)GetTypeEffectiveness((u8)moveType, t1);
    }

    if (mono) {
        return e1;
    }

    u32 e2;
    if (grounded && moveType == TYPE_GROUND && t2 == TYPE_FLYING) {
        e2 = TYPE_EFFECTIVENESS_NORMAL;
    } else if (moveId == BB2_MOVE_FREEZE_DRY && t2 == TYPE_WATER) {
        e2 = TYPE_EFFECTIVENESS_DOUBLE;
    } else if (atkAbil == BB2_ABIL_SCRAPPY && (moveType == TYPE_NORMAL || moveType == TYPE_FIGHTING) && t2 == TYPE_GHOST) {
        e2 = TYPE_EFFECTIVENESS_NORMAL;
    } else if (atkAbil == BB2_ABIL_CORROSION && moveType == TYPE_POISON && t2 == TYPE_STEEL) {
        e2 = TYPE_EFFECTIVENESS_NORMAL;
    } else if (atkAbil == 412u /* Nihil Core */ && moveType == TYPE_DRAGON && t2 == BB2_TYPE_FAIRY) {
        e2 = TYPE_EFFECTIVENESS_NORMAL;
    } else {
        e2 = (u32)GetTypeEffectiveness((u8)moveType, (u8)t2);
    }

    return GetTypeEffectivenessMultiplier(e1, e2);
}

static u32 calc_type_eff_vs_mon(u32 type, u32 move, u32 ability, PokemonTypePair pair) {
    return projected_type_eff(type, move, ability, pair, IsFieldEffectActive(2) || move == 614);
}

int bb2_ai_is_sound_or_bulletproof_blocked(u32 moveId, u32 abil) {
    if (abil == BB2_ABIL_SOUNDPROOF && getMoveFlag((u16)moveId, MOVE_FLAG_SOUND)) return 1;
    if (abil == BB2_ABIL_BULLETPROOF && move_in_table(kBulletproofMoves, NELEMS(kBulletproofMoves), moveId)) return 1;
    if (abil == BB2_ABIL_WIND_RIDER && move_in_table(kWindMoves, NELEMS(kWindMoves), moveId)) return 1;
    return 0;
}

static int is_immune_by_ability(u32 moveType, u32 moveId, BattleMon *defMon) {
    u32 abil = GetBattleMonStat(defMon, BATTLEMON_EFFECTIVE_ABILITY);

    if (moveType == TYPE_FIRE) {
        if (abil == BB2_ABIL_FLASH_FIRE || abil == BB2_ABIL_WELL_BAKED_BODY) return 1;
    } else if (moveType == TYPE_ELECTRIC) {
        if (abil == BB2_ABIL_VOLT_ABSORB || abil == BB2_ABIL_LIGHTNINGROD || abil == BB2_ABIL_MOTOR_DRIVE || abil == 410u /* Thunder Fist */) return 1;
    } else if (moveType == TYPE_WATER) {
        if (abil == BB2_ABIL_WATER_ABSORB || abil == BB2_ABIL_STORM_DRAIN || abil == BB2_ABIL_DRY_SKIN || abil == 411u /* Storm Commander */) return 1;
    } else if (moveType == TYPE_GRASS) {
        if (abil == BB2_ABIL_SAP_SIPPER) return 1;
    } else if (moveType == TYPE_GROUND) {
        if (abil == BB2_ABIL_LEVITATE || abil == BB2_ABIL_EARTH_EATER || abil == BB2_ABIL_EELEVATE) return 1;
    }

    return bb2_ai_is_sound_or_bulletproof_blocked(moveId, abil);
}

static u32 resolve_variable_bp(BattleServerFlow *sf, BattleMon *atk, BattleMon *def, u32 moveId, u32 bp) {
    if (sf != NULL && (moveId == 486u /* Electro Ball */ || moveId == 360u /* Gyro Ball */)) {
        s32 sA = BattleServerFlow_CalculationSpeed(sf, atk, FALSE);
        s32 sD = BattleServerFlow_CalculationSpeed(sf, def, FALSE);
        if (moveId == 486u) {
            if (sD <= 0) sD = 1;
            return (sA >= sD * 4) ? 150u : (sA >= sD * 3) ? 120u : (sA >= sD * 2) ? 80u : (sA >= sD) ? 60u : 40u;
        }
        if (sA <= 0) sA = 1;
        return (sD >= sA * 6) ? 150u : (sD >= sA * 4) ? 100u : (sD >= sA * 3) ? 75u : (sD >= sA * 2) ? 50u : 25u;
    }
    if (moveId == 889u /* Rage Fist */) {
        s32 r = GetHPRatio(atk);
        if (r <= 0x23668) return bp << 2;
        if (r <= 0x42000) return bp + (bp << 1);
        return (r < 0x64000) ? (bp << 1) : bp;
    }
    if (moveId == MOVE_FLAIL || moveId == MOVE_REVERSAL) return 20u;
    if (moveId == 216u /* Return */ || moveId == 218u /* Frustration */) return 102u;
    if (moveId == 237u /* Hidden Power */) return 60u;
    if (bp <= 1u && (moveId == 67u || moveId == 447u || moveId == 484u || moveId == 535u)) {
        return 60u;
    }
    return bp;
}

static int attack_unavailable(BattleMon *atk, BattleMon *def, uint32_t move) {
    if (move == 252u /* Fake Out */) return GetAdditionalConditionFlag(atk, 0);
    if (move == 660u /* First Impression */) return BattleMon_GetTurnsOnField(atk) > 0;
    return move == MOVE_DREAM_EATER && !CheckCondition(def, BAI_SLEEP);
}

static unsigned active_item(BattleServerFlow *sf, BattleMon *mon) {
    return BattleServerFlow_CanUseHeldItem(sf, GetMonID(mon)) ? GetBattleMonHeldItem(mon) : 0;
}

static int grounded_mon(BattleMon *mon, unsigned item);

static u32 get_move_power_scale(BattleServerFlow *sf, BattleMon *atk, BattleMon *def, u32 moveId) {
    /* Note: Flail/Reversal/Natural Gift/Return/Frustration/Hidden Power/Electro Ball/Gyro Ball/weight moves
     * and Body Press/Foul Play/Psyshock/Psystrike/Secret Sword run their native move events inside
     * bb2_cascade_ai_calc_damage (via MoveEvent_AddItem); bench switch scoring handles them in
     * resolve_variable_bp() and adjust_switch_move_power(). */

    if (moveId == MOVE_ERUPTION || moveId == MOVE_WATER_SPOUT || moveId == 820u /* Dragon Energy */) {
        return bai_hp_power_scale(GetHPRatio(atk));
    }

    if (moveId == MOVE_VENOSHOCK || moveId == 839u /* Barb Barrage */) {
        return CheckCondition(def, CONDITION_POISON) ? 0x2000u : 0x1000u;
    }

    if (moveId == MOVE_HEX || moveId == 844u /* Infernal Parade */) {
        return (GetBattleMonStatus(def) != 0) ? 0x2000u : 0x1000u;
    }

    /* Bolt Beak (754) / Fishious Rend (755): 2x if attacker moves before target */
    if (moveId == 754u || moveId == 755u) {
        u16 sAtk = BattleServerFlow_CalculationSpeed(sf, atk, TRUE);
        u16 sDef = BattleServerFlow_CalculationSpeed(sf, def, TRUE);
        return (sAtk > sDef) ? 0x2000u : 0x1000u;
    }

    /* Rising Voltage (804): 2x if Electric Terrain and defender is grounded */
    if (moveId == 804u) {
        return (bb2_terrain_get() == BB2_TERRAIN_ELECTRIC && grounded_mon(def, active_item(sf, def))) ? 0x2000u : 0x1000u;
    }

    /* Expanding Force (797): 1.5x if Psychic Terrain and attacker is grounded */
    if (moveId == 797u) {
        return (bb2_terrain_get() == BB2_TERRAIN_PSYCHIC && grounded_mon(atk, active_item(sf, atk))) ? 0x1800u : 0x1000u;
    }

    if (moveId == MOVE_FACADE) {
        u32 status = GetBattleMonStatus(atk);
        return (status != 0 && status != CONDITION_SLEEP && status != CONDITION_FREEZE) ? 0x2000u : 0x1000u;
    }

    if (moveId == MOVE_WAKE_UP_SLAP || moveId == MOVE_DREAM_EATER) {
        return CheckCondition(def, CONDITION_SLEEP) ? 0x2000u : 0x1000u;
    }

    if (moveId == MOVE_BRINE) {
        return (GetHPRatio(def) <= 0x32000) ? 0x2000u : 0x1000u;
    }

    if (moveId == MOVE_ACROBATICS) {
        u16 item = atk->core.heldItem;
        return (item == 0 || item == ITEM_FLYING_GEM) ? 0x2000u : 0x1000u;
    }

    if (moveId == MOVE_KNOCK_OFF) {
        if (GetBattleMonHeldItem(def) != 0) {
            if (!IsItemSwapBlocked(sf, atk->core.monId, def->core.monId)) {
                return 0x1800u;
            }
        }
        return 0x1000u;
    }

    if (moveId == MOVE_RETALIATE) {
        return is_ally_fainted_last_turn(sf, atk->core.monId) ? 0x2000u : 0x1000u;
    }

    if (moveId == MOVE_WEATHER_BALL) {
        return (ServerEvent_GetWeather(sf) > 0) ? 0x2000u : 0x1000u;
    }

    if (moveId == MOVE_SOLAR_BEAM || moveId == BB2_MOVE_SOLAR_BLADE) {
        if (ServerEvent_GetWeather(sf) == BTL_WEATHER_SUN) return 0x1000u;
        if (atk->core.heldItem == ITEM_POWER_HERB) return 0x1000u;
        u32 abil = GetBattleMonStat(atk, BATTLEMON_EFFECTIVE_ABILITY);
        if (abil == BB2_ABIL_CHLOROPHYLL || abil == BB2_ABIL_SOLAR_POWER || abil == BB2_ABIL_FLOWER_GIFT) {
            return 0x1000u;
        }
        return 0u;
    }

    if (moveId == BB2_MOVE_ELECTRO_SHOT) {
        if (ServerEvent_GetWeather(sf) == BTL_WEATHER_RAIN) return 0x1000u;
        return (atk->core.heldItem == ITEM_POWER_HERB) ? 0x1000u : 0u;
    }

    if (moveId == MOVE_SKULL_BASH || moveId == MOVE_SKY_ATTACK || moveId == BB2_MOVE_METEOR_BEAM) {
        if (atk->core.heldItem == ITEM_POWER_HERB) return 0x1000u;
        return (BattleCalculation_RandomRange(0, 100) < 60) ? 0x1000u : 0u;
    }

    static const u16 kTwoHit[] = {
        MOVE_DOUBLE_KICK, MOVE_TWINEEDLE, MOVE_BONEMERANG, MOVE_DOUBLE_HIT,
        MOVE_DUAL_CHOP, BB2_MOVE_DUAL_WINGBEAT, 544u, 742u, 751u, 888u, 911u,
    };
    if (move_in_table(kTwoHit, NELEMS(kTwoHit), moveId)) {
        return 0x2000u;
    }

    /* Escalating 3-hit moves: Triple Kick (10+20+30=6x base) & Triple Axel (20+40+60=6x base) */
    if (moveId == MOVE_TRIPLE_KICK || moveId == BB2_MOVE_TRIPLE_AXEL) {
        return 0x6000u;
    }
    /* Flat 3-hit moves: Surging Strikes (818) & Triple Dive (865) */
    if (moveId == 818u || moveId == 865u) {
        return 0x3000u;
    }
    /* Population Bomb (860): ~9x with Wide Lens/Compound Eyes/Skill Link, ~6x raw */
    if (moveId == 860u) {
        u32 abil = GetBattleMonStat(atk, BATTLEMON_EFFECTIVE_ABILITY);
        return (GetBattleMonHeldItem(atk) == 265u /* Wide Lens */ ||
                abil == 14u || abil == BB2_ABIL_SKILL_LINK) ? 0x9000u : 0x6000u;
    }

    static const u16 kMultiHit[] = {
        MOVE_DOUBLE_SLAP, MOVE_COMET_PUNCH, 31u /* Fury Attack */, MOVE_PIN_MISSILE, MOVE_SPIKE_CANNON,
        MOVE_BARRAGE, MOVE_FURY_SWIPES, 292u /* Arm Thrust */, MOVE_BONE_RUSH, MOVE_BULLET_SEED,
        MOVE_ICICLE_SPEAR, MOVE_ROCK_BLAST, MOVE_TAIL_SLAP, 594u /* Water Shuriken */,
        BB2_MOVE_SCALE_SHOT,
    };
    if (move_in_table(kMultiHit, NELEMS(kMultiHit), moveId)) {
        u32 abil = GetBattleMonStat(atk, BATTLEMON_EFFECTIVE_ABILITY);
        return (abil == BB2_ABIL_SKILL_LINK) ? 0x5000u : 0x3000u;
    }

    if (moveId == MOVE_PAYBACK || moveId == MOVE_AVALANCHE || moveId == MOVE_REVENGE) {
        u16 sAtk = BattleServerFlow_CalculationSpeed(sf, atk, TRUE);
        u16 sDef = BattleServerFlow_CalculationSpeed(sf, def, TRUE);
        return (sAtk < sDef) ? 0x2000u : 0x1000u;
    }

    if (moveId == BB2_MOVE_STOMPING_TANTRUM || moveId == BB2_MOVE_TEMPER_FLARE) {
        return GetTurnFlag(atk, 6) ? 0x2000u : 0x1000u;
    }

    if (moveId == MOVE_STORED_POWER || moveId == BB2_MOVE_POWER_TRIP) {
        s32 boosts = 0;
        for (u32 s = 1; s < 8; s++) {
            s32 stg = (s32)GetBattleMonStat(atk, s) - 6;
            if (stg > 0) boosts += stg;
        }
        return (boosts > 0) ? (u32)((boosts + 1) << 12) : 0x1000u;
    }

    if (moveId == MOVE_HYPER_BEAM || moveId == MOVE_GIGA_IMPACT) {
        if (GetPreviousMoveUsed(atk) == moveId) {
            return GetTurnFlag(atk, 6) ? 0x1000u : 0u;
        }
    }

    return 0x1000u;
}

/* ============================================================================
 * HOOK 1: AICalculationDamage (src/battle/server/server_flow.c)
 * ============================================================================ */

u32 bb2_cascade_ai_calc_damage(BattleServerFlow *flow, u8 attackerId, u8 defenderId, u16 move,
                               BOOL withEffectiveness, u32 damageRoll) {
    (void)damageRoll;
    if (move == 0) {
        return 0;
    }

    u32 moveId = move;
    BattleMon *atk = GetPokemonParam(flow->pokemonCon, attackerId);
    BattleMon *def = GetPokemonParam(flow->pokemonCon, defenderId);
    u32 atkAbil = GetBattleMonStat(atk, BATTLEMON_EFFECTIVE_ABILITY);
    int moldBreaker = has_mold_breaker(atk);

    if (attack_unavailable(atk, def, moveId)) return 0;
    if (moveId == MOVE_NIGHT_SHADE) {
        if (DoesMonHaveType(def, TYPE_NORMAL)) return 0;
        return atk->core.level;
    }
    if (moveId == MOVE_SEISMIC_TOSS) {
        if (DoesMonHaveType(def, TYPE_GHOST) && atkAbil != BB2_ABIL_SCRAPPY) return 0;
        return atk->core.level;
    }
    if (moveId == MOVE_PSYWAVE) {
        if (DoesMonHaveType(def, TYPE_DARK)) return 0;
        return atk->core.level;
    }
    if (moveId == MOVE_SUPER_FANG) {
        if (DoesMonHaveType(def, TYPE_GHOST) && atkAbil != BB2_ABIL_SCRAPPY) return 0;
        u32 dmg = def->core.hp >> 1;
        return (dmg > 0) ? dmg : 1u;
    }

    if (moveId == MOVE_NATURE_POWER) {
        u32 terr = GetBattleTerrain(flow);
        if (terr >= 5 && terr <= 13) {
            moveId = kNaturePowerTerrainMoves[terr - 5];
        } else {
            moveId = MOVE_TRI_ATTACK;
        }
    }

    if (!PML_MoveIsDamaging((u16)moveId)) {
        return 0;
    }

    if (IsIllusionEnabled(def)) {
        def = GetIllusionDisguise(flow->mainModule, flow->pokemonCon, def);
    }

    /* Zero out priority attacks blocked by Psychic Terrain or Dazzling/Queenly Majesty/Armor Tail */
    if ((int)ServerEvent_GetMovePriority(flow, (u16)moveId, atk) > 7) {
        if (bb2_terrain_get() == BB2_TERRAIN_PSYCHIC && grounded_mon(def, active_item(flow, def))) {
            return 0;
        }
        u32 dAbil = CheckCondition(def, 0x10) ? 0u : GetBattleMonStat(def, BATTLEMON_EFFECTIVE_ABILITY);
        if (!moldBreaker && (dAbil == BB2_ABIL_DAZZLING || dAbil == BB2_ABIL_QUEENLY_MAJESTY || dAbil == BB2_ABIL_ARMOR_TAIL)) {
            return 0;
        }
    }

    flow->simulationDepth++;

    u32 typeEff = withEffectiveness ? CalculationMoveEffectiveness(flow, attackerId, defenderId, (u16)moveId)
                                    : TYPE_EFFECTIVENESS_NORMAL;
    if (withEffectiveness && typeEff == 0u && atkAbil == 412u /* Nihil Core */ &&
        PML_MoveGetType((u16)moveId) == TYPE_DRAGON) {
        typeEff = calc_type_eff_vs_mon(TYPE_DRAGON, moveId, 412u, GetPokemonType(def));
    }
    u32 powerScale = get_move_power_scale(flow, atk, def, moveId);

    static const u16 kNativeCalcEventMoves[] = {
        67u /*Low Kick*/, 175u /*Flail*/, 179u /*Reversal*/, 216u /*Return*/,
        218u /*Frustration*/, 237u /*Hidden Power*/, 360u /*Gyro Ball*/,
        363u /*Natural Gift*/, 447u /*Grass Knot*/, 473u /*Psyshock*/,
        484u /*Heavy Slam*/, 486u /*Electro Ball*/, 492u /*Foul Play*/,
        535u /*Heat Crash*/, 540u /*Psystrike*/, 548u /*Secret Sword*/,
        776u /*Body Press*/,
    };
    BOOL addedMoveEv = FALSE;
    if (move_in_table(kNativeCalcEventMoves, NELEMS(kNativeCalcEventMoves), moveId)) {
        addedMoveEv = MoveEvent_AddItem(atk, (u16)moveId, GetBattleMonStat(atk, BATTLEMON_SPEED)) != FALSE;
    }

    BattleFlowMoveParam moveParam;
    MI_CpuFill8(&moveParam, 0, sizeof(moveParam));
    ServerEvent_GetMoveParam(flow, (u16)moveId, atk, &moveParam);

    if (moveId == MOVE_STRUGGLE) {
        moveParam.type = (u8)BB2_TYPE_NULL;
        typeEff = TYPE_EFFECTIVENESS_NORMAL;
    }

    u16 proxyMove = 0;
    if (moveId == MOVE_WEATHER_BALL) {
        u8 w = ServerEvent_GetWeather(flow);
        if (w == BTL_WEATHER_SUN)       { moveParam.type = TYPE_FIRE;  proxyMove = MOVE_FLAMETHROWER; }
        else if (w == BTL_WEATHER_RAIN) { moveParam.type = TYPE_WATER; proxyMove = MOVE_SURF; }
        else if (w == BTL_WEATHER_HAIL) { moveParam.type = TYPE_ICE;   proxyMove = MOVE_ICE_BEAM; }
        else if (w == BTL_WEATHER_SANDSTORM) { moveParam.type = TYPE_ROCK;  proxyMove = MOVE_ROCK_SLIDE; }
    }

    if (moveId == 237u /* Hidden Power */ && withEffectiveness) {
        typeEff = calc_type_eff_vs_mon(moveParam.type, moveId, atkAbil, GetPokemonType(def));
    }

    if (moveId == MOVE_NATURAL_GIFT) {
        u16 item = GetBattleMonHeldItem(atk);
        if (PML_ItemIsBerry(item)) {
            if (withEffectiveness) {
                typeEff = calc_type_eff_vs_mon(moveParam.type, moveId, atkAbil, GetPokemonType(def));
            }
        } else {
            powerScale = 0;
        }
    }

    if (moveId == MOVE_TECHNO_BLAST) {
        u16 item = atk->core.heldItem;
        if (item == ITEM_CHILL_DRIVE)      { moveParam.type = TYPE_ICE;      proxyMove = MOVE_ICE_BEAM; }
        else if (item == ITEM_DOUSE_DRIVE) { moveParam.type = TYPE_WATER;    proxyMove = MOVE_SURF; }
        else if (item == ITEM_BURN_DRIVE)  { moveParam.type = TYPE_FIRE;     proxyMove = MOVE_FLAMETHROWER; }
        else if (item == ITEM_SHOCK_DRIVE) { moveParam.type = TYPE_ELECTRIC; proxyMove = MOVE_THUNDERBOLT; }
    }

    if (proxyMove != 0 && withEffectiveness) {
        typeEff = CalculationMoveEffectiveness(flow, attackerId, defenderId, proxyMove);
    }

    if (!moldBreaker && powerScale != 0) {
        if (is_immune_by_ability(moveParam.type, moveId, def)) {
            powerScale = 0;
        }
    }

    if (!powerScale || !typeEff) {
        if (addedMoveEv) MoveEvent_RemoveItem(atk, (u16)moveId);
        flow->simulationDepth--;
        return 0; /* Never turn a blocked attack into minimum damage. */
    }

    BOOL isCrit = FALSE;
    if (move_in_table(kAlwaysCritMoves, NELEMS(kAlwaysCritMoves), moveId)) {
        u32 defAbil = GetBattleMonStat(def, BATTLEMON_EFFECTIVE_ABILITY);
        u8 defSide = GetSideFromMonID(defenderId);
        BOOL blocked = (!moldBreaker && (defAbil == BB2_ABIL_BATTLE_ARMOR || defAbil == BB2_ABIL_SHELL_ARMOR)) ||
                       BattleServerFlow_IsSideEffectSet(flow, defSide, SIDE_CONDITION_LUCKY_CHANT);
        if (!blocked) {
            isCrit = TRUE;
        }
    }

    u16 dmg = 0;
    BOOL fixedRoll = (damageRoll == 0) ? TRUE : FALSE;
    ServerEvent_CalculationDamage(flow, atk, def, &moveParam, typeEff, powerScale, isCrit, fixedRoll, &dmg);
    if (addedMoveEv) MoveEvent_RemoveItem(atk, (u16)moveId);

    flow->simulationDepth--;

    if (moveId == MOVE_PURSUIT) {
        if ((u32)(dmg << 1) >= (u32)def->core.hp && BattleCalculation_RandomRange(1, 100) > 59) {
            dmg = (u16)(dmg << 1);
        }
    }

    return dmg;
}

/* ============================================================================
 * HOOK 2: PickBestMonToSwitchInto (src/battle/client/client.c)
 * ============================================================================ */

static BattleServerFlow *client_get_server_flow(BattleClient *client) {
    BattleMainModule *mainMod = bb2_client_get_main_module(client);
    if (mainMod == NULL || mainMod->server == NULL) {
        return NULL;
    }
    return BattleServer_GetFlow(mainMod->server);
}

static u32 adjust_switch_move_power(BattleClient *client, BattleMon *candMon, BattleMon *enemyMon,
                                    u32 moveId, u32 bpFixed, u32 moveType, u32 eff, int moldBreaker) {
    BattleServerFlow *sf = client_get_server_flow(client);
    if (sf == NULL) {
        return bpFixed >> 12;
    }
    u32 candAbil = GetBattleMonStat(candMon, BATTLEMON_EFFECTIVE_ABILITY);
    u32 enemyAbil = GetBattleMonStat(enemyMon, BATTLEMON_EFFECTIVE_ABILITY);

    u32 scale = get_move_power_scale(sf, candMon, enemyMon, moveId);
    if (moveId == MOVE_FLAIL || moveId == MOVE_REVERSAL) {
        s32 ratio = GetHPRatio(candMon);
        scale = (ratio >= 0x44C00) ? 0x1000u : (ratio >= 0x23668) ? 0x2000u
              : (ratio >= 0x14D34) ? 0x4000u : (ratio >= 0x0A6CC) ? 0x5000u
              : (ratio >= 0x042CC) ? 0x7800u : 0xA000u;
    }
    if (scale == 0) return 0;
    u32 val = (bpFixed >> 12) * scale;

    if (move_in_table(kAlwaysCritMoves, NELEMS(kAlwaysCritMoves), moveId)) {
        u8 enemySide = GetSideFromMonID(GetMonID(enemyMon));
        if ((moldBreaker || (enemyAbil != BB2_ABIL_BATTLE_ARMOR && enemyAbil != BB2_ABIL_SHELL_ARMOR)) &&
            !BattleServerFlow_IsSideEffectSet(sf, enemySide, SIDE_CONDITION_LUCKY_CHANT)) {
            val = (candAbil == BB2_ABIL_SNIPER) ? ((val * 9u) >> 2) : (val + (val >> 1));
        }
    }

    u32 effBp = ((bpFixed >> (13u + eff)) * scale) >> 12;
    if (candAbil == BB2_ABIL_TECHNICIAN && effBp > 0u && effBp <= 60u) {
        val += (val >> 1);
    }

    /* Vol. II Pinch abilities (Overgrow/Blaze/Torrent/Swarm: always-on ~1.156x, 1.5x at <= 1/3 HP) */
    if ((candAbil == BB2_ABIL_OVERGROW && moveType == TYPE_GRASS) ||
        (candAbil == BB2_ABIL_BLAZE && moveType == TYPE_FIRE) ||
        (candAbil == BB2_ABIL_TORRENT && moveType == TYPE_WATER) ||
        (candAbil == BB2_ABIL_SWARM && moveType == TYPE_BUG)) {
        s32 curHP = (s32)GetBattleMonStat(candMon, BATTLEMON_HP);
        s32 maxHP = (s32)GetBattleMonStat(candMon, BATTLEMON_MAX_HP);
        if (maxHP > 0 && curHP * 3 <= maxHP) val += (val >> 1);
        else val += (val >> 3) + (val >> 5);
    }

    /* Vol. II Rivalry (1.25x whenever attacker and defender share any type) */
    if (candAbil == BB2_ABIL_RIVALRY) {
        PokemonTypePair cPair = GetPokemonType(candMon);
        u8 ct1 = PokemonTypePair_GetType1(cPair);
        u8 ct2 = PokemonTypePair_GetType2(cPair);
        if ((ct1 < 18u && DoesMonHaveType(enemyMon, ct1)) ||
            (ct2 < 18u && DoesMonHaveType(enemyMon, ct2))) {
            val += (val >> 2);
        }
    }

    /* Storm Commander (411): Rain boosts Water and Dragon moves ~1.3x */
    if (candAbil == 411u && ServerEvent_GetWeather(sf) == BTL_WEATHER_RAIN &&
        (moveType == TYPE_WATER || moveType == TYPE_DRAGON)) {
        val += (val >> 2) + (val >> 4);
    }

    if (DoesMonHaveType(candMon, (u8)moveType)) {
        val += (val >> 1);
    }

    if (candAbil == BB2_ABIL_TINTED_LENS && eff <= 2 && eff > 0) {
        val <<= 1;
    }

    if (!moldBreaker) {
        if (enemyAbil == BB2_ABIL_HEATPROOF && moveType == TYPE_FIRE) {
            val >>= 1;
        } else if (enemyAbil == BB2_ABIL_THICK_FAT && (moveType == TYPE_FIRE || moveType == TYPE_ICE)) {
            val >>= 1;
        } else if (enemyAbil == BB2_ABIL_PURIFYING_SALT && moveType == TYPE_GHOST) {
            val >>= 1;
        } else if (enemyAbil == BB2_ABIL_DRY_SKIN && moveType == TYPE_FIRE) {
            val += (val >> 2);
        } else if (enemyAbil == BB2_ABIL_FLUFFY && moveType == TYPE_FIRE) {
            val <<= 1;
        } else if (PML_MoveGetParam((u16)moveId, MOVE_PARAM_CATEGORY) == 1) {
            if (enemyAbil == BB2_ABIL_HEAVY_METAL) val -= (val >> 3) + (val >> 4);
            else if (enemyAbil == BB2_ABIL_LIGHT_METAL) val += (val >> 2);
        }
    }

    return val;
}

static int ai_opp_move_is_known(const BattleServerFlow *sf, BattleMon *opp, u8 slot, u16 mid);

static uint32_t converted_type(uint32_t type, uint32_t ability) {
    if (ability == BB2_ABIL_NORMALIZE) return TYPE_NORMAL;
    if (type != TYPE_NORMAL) return type;
    if (ability == BB2_ABIL_GALVANIZE) return TYPE_ELECTRIC;
    if (ability == BB2_ABIL_REFRIGERATE) return TYPE_ICE;
    if (ability == BB2_ABIL_AERILATE) return TYPE_FLYING;
    if (ability == BB2_ABIL_PIXILATE) return BB2_TYPE_FAIRY;
    if (ability == BB2_ABIL_DRAGONIZE) return TYPE_DRAGON;
    return type;
}

static uint32_t incoming_type(uint32_t type, uint32_t move, BattleMon *enemy, BattleMon *candidate,
                              uint32_t types, uint32_t item, int gravity) {
    if ((!gravity && bai_balloon_blocks(type, move, item)) ||
        (!has_mold_breaker(enemy) && is_immune_by_ability(type, move, candidate))) return 0;
    return projected_type_eff(type, move, GetBattleMonStat(enemy, 0x11), types,
                                bai_ground_hits_air(move, item, gravity));
}

/* Do not run active-battler damage events against a bench ID. Prefer actual
 * known attack types to a guess from typing. A known immunity is evidence. */
static uint32_t incoming_effectiveness(BattleServerFlow *sf, BattleMon *enemy, BattleMon *candidate,
                                       uint32_t types, uint32_t item, int gravity) {
    uint32_t count = GetBattleMonMoveCount(enemy);
    uint32_t ability = GetBattleMonStat(enemy, 0x11);
    uint32_t worst = 0;
    int known = 0;
    for (uint32_t i = 0; i < count; ++i) {
        uint32_t move = MoveGetID(enemy, i);
        if (!ai_opp_move_is_known(sf, enemy, i, move) || !PML_MoveIsDamaging(move)) continue;
        if (attack_unavailable(enemy, candidate, move)) continue;
        known = 1;
        uint32_t type = converted_type(PML_MoveGetType(move), ability);
        if (move == MOVE_WEATHER_BALL) {
            static const uint8_t weatherTypes[] = {TYPE_NORMAL, TYPE_FIRE, TYPE_WATER, TYPE_ICE, TYPE_ROCK};
            uint32_t weather = ServerEvent_GetWeather(sf);
            if (weather < 5) type = weatherTypes[weather];
        }
        uint32_t eff = incoming_type(type, move, enemy, candidate, types, item, gravity);
        if (eff > worst) worst = eff;
    }
    if (known) return worst;
    uint32_t pair = GetPokemonType(enemy);
    uint32_t first = incoming_type(PokemonTypePair_GetType1(pair), 0, enemy, candidate,
                                   types, item, gravity);
    if (PokemonTypePair_IsMonotype(pair)) return first;
    uint32_t second = incoming_type(PokemonTypePair_GetType2(pair), 0, enemy, candidate,
                                   types, item, gravity);
    return first > second ? first : second;
}

static int grounded_mon(BattleMon *mon, unsigned item) {
    unsigned ability = GetBattleMonStat(mon, 17);
    return bai_grounded(item, IsFieldEffectActive(2), DoesMonHaveType(mon, TYPE_FLYING) ||
                        ability == BB2_ABIL_LEVITATE || ability == BB2_ABIL_EELEVATE);
}

static int entry_cost(BattleServerFlow *sf, BattleMon *mon, unsigned item) {
    unsigned side = GetSideFromMonID(GetMonID(mon));
    unsigned rock = BattleServerFlow_IsSideEffectSet(sf, side, 8)
        ? projected_type_eff(TYPE_ROCK, 0, 0, GetPokemonType(mon), 0) : 0;
    return bai_hazard_damage(GetBattleMonStat(mon, 14), rock, BattleServerFlow_GetSideEffectLayers(sf, side, 6),
                             grounded_mon(mon, item), item == 819 || GetBattleMonStat(mon, 17) == 98);
}

typedef struct { int live, safe, vulnerable, absorber; } Bench;

static Bench inspect_bench(BattleServerFlow *sf, BattleMon *self, BattleMon *enemy) {
    Bench result = {0,0,0,0};
    BattleParty *party = BattleServerFlow_GetMonParty(sf, GetMonID(self));
    unsigned n = GetNumberMonsInParty(party);
    for (unsigned i = 0; i < n; ++i) {
        BattleMon *mon = GetBattleMonFromParty(party, i);
        if (!mon || !CanPokemonBattle(mon) || BattleServerFlow_IsMonInBattle(sf, GetMonID(mon))) continue;
        unsigned item = active_item(sf, mon);
        int cost = entry_cost(sf, mon, item);
        if (cost) result.vulnerable++;
        if (cost >= (int)GetBattleMonStat(mon, 13)) continue;
        result.live++;
        if (grounded_mon(mon, item) && DoesMonHaveType(mon, TYPE_POISON) && item != 819)
            result.absorber++;
        if (enemy && incoming_effectiveness(sf, enemy, mon, GetPokemonType(mon), item, IsFieldEffectActive(2)) < 3)
            result.safe++;
    }
    return result;
}

static int switch_loop(BattleServerFlow *sf, BattleMon *self, BattleMon *enemy) {
    unsigned id = GetMonID(self);
    return bai_switch_loop((uintptr_t)sf, BattleServerFlow_GetMonBattlePosition(sf, id), GetTurnCounter(sf), id,
                           GetMonID(enemy), GetBattleMonStat(enemy, 13));
}

static u16 score_candidate_mon(BattleClient *client, BattleMon *candMon, BattleMon *enemyMon,
                               PokemonTypePair enemyTypePair) {
    if (IsFainted(candMon)) return 0;
    u8 moveCount = GetBattleMonMoveCount(candMon);
    if (moveCount == 0) return 0;

    BattleServerFlow *sf = client_get_server_flow(client);
    u32 candAbil = GetBattleMonStat(candMon, BATTLEMON_EFFECTIVE_ABILITY);
    int moldBreaker = has_mold_breaker(candMon);
    PokemonTypePair candTypePair = GetPokemonType(candMon);
    u16 candItem = GetBattleMonHeldItem(candMon);

    /* Entry-hazard survivability check (Stealth Rock & Spikes unless Heavy-Duty Boots or Magic Guard) */
    s32 curHP = (s32)candMon->core.hp;
    s32 maxHP = (s32)candMon->core.maxHP;
    if (maxHP <= 0) maxHP = 1;
    u32 rockEff = 0, spLayers = 0;
    if (sf != NULL) {
        u8 side = GetSideFromMonID(GetMonID(candMon));
        if (BattleServerFlow_IsSideEffectSet(sf, side, SIDE_CONDITION_STEALTH_ROCK))
            rockEff = calc_type_eff_vs_mon(TYPE_ROCK, 0u, 0u, candTypePair);
        spLayers = BattleServerFlow_GetSideEffectLayers(sf, side, SIDE_CONDITION_SPIKES);
    }
    int grounded = grounded_mon(candMon, candItem);
    s32 hazDmg = bai_hazard_damage(maxHP, rockEff, spLayers, grounded,
                                  candItem == 819u || candAbil == 98u);
    if (hazDmg >= curHP) {
        return 1u; /* Would faint on entry -> rank last behind surviving candidates */
    }

    u16 bestScore = 0;

    for (u8 m = 0; m < moveCount; m++) {
        if (GetMovePP(candMon, m) == 0) continue;
        u32 moveId = MoveGetID(candMon, m);
        if (!PML_MoveIsDamaging((u16)moveId)) continue;
        if (moveId == MOVE_SELFDESTRUCT || moveId == MOVE_EXPLOSION) continue;

        if (moveId == MOVE_NATURE_POWER) {
            u32 terr = (sf != NULL) ? GetBattleTerrain(sf) : 0;
            moveId = (terr >= 5 && terr <= 13) ? kNaturePowerTerrainMoves[terr - 5] : MOVE_TRI_ATTACK;
        }

        u32 origType = PML_MoveGetType((u16)moveId);
        u32 moveType = converted_type(origType, candAbil);
        u32 bp = resolve_variable_bp(sf, candMon, enemyMon, moveId, PML_MoveGetBasePower((u16)moveId));

        if ((origType == TYPE_NORMAL && moveType != origType) || candAbil == BB2_ABIL_NORMALIZE) {
            bp = FixedRound(bp, 0x1333);
        }

        if (moveId == MOVE_WEATHER_BALL) {
            u8 w = GetFieldWeather();
            if (w == BTL_WEATHER_SUN)       { moveType = TYPE_FIRE;  bp = 100; }
            else if (w == BTL_WEATHER_RAIN) { moveType = TYPE_WATER; bp = 100; }
            else if (w == BTL_WEATHER_HAIL) { moveType = TYPE_ICE;   bp = 100; }
            else if (w == BTL_WEATHER_SANDSTORM) { moveType = TYPE_ROCK;  bp = 100; }
        } else if (moveId == MOVE_NATURAL_GIFT) {
            u16 item = GetBattleMonHeldItem(candMon);
            if (PML_ItemIsBerry(item)) {
                moveType = ItemGetParam(item, 0x0C) & 0xFFu;
                bp = ItemGetParam(item, 0x0B);
            } else {
                bp = 0;
            }
        } else if (moveId == MOVE_TECHNO_BLAST) {
            u16 item = candMon->core.heldItem;
            if (item == ITEM_CHILL_DRIVE)      moveType = TYPE_ICE;
            else if (item == ITEM_DOUSE_DRIVE) moveType = TYPE_WATER;
            else if (item == ITEM_BURN_DRIVE)  moveType = TYPE_FIRE;
            else if (item == ITEM_SHOCK_DRIVE) moveType = TYPE_ELECTRIC;
        }

        if (bp == 0) continue;

        /* Reflect alternative-stat scaling for Body Press (776, candDef) & Foul Play (492, enemyAtk) */
        if (moveId == 776u || moveId == 492u) {
            s32 refStat = (moveId == 776u) ? (s32)GetBattleMonStat(candMon, BATTLEMON_DEFENSE)
                                           : (s32)GetBattleMonStat(enemyMon, BATTLEMON_ATTACK);
            s32 myAtk   = (s32)GetBattleMonStat(candMon, BATTLEMON_ATTACK);
            if (refStat * 2 >= myAtk * 3)     bp = (bp * 3u) >> 1;
            else if (refStat > myAtk)         bp = (bp * 5u) >> 2;
            else if (refStat * 3 < myAtk * 2) bp = (bp * 3u) >> 2;
        }

        u32 eff = calc_type_eff_vs_mon(moveType, moveId, candAbil, enemyTypePair);
        if (eff == 0) continue;

        if (!moldBreaker && is_immune_by_ability(moveType, moveId, enemyMon)) {
            continue;
        }

        u32 bpFixed;
        if (eff == 1)      bpFixed = bp << 14;
        else if (eff == 2) bpFixed = bp << 15;
        else if (eff == 3) bpFixed = bp << 16;
        else if (eff == 4) bpFixed = bp << 17;
        else               bpFixed = bp << 18;

        u32 adj = adjust_switch_move_power(client, candMon, enemyMon, moveId, bpFixed, moveType, eff, moldBreaker);
        u16 score = (u16)(adj >> 16);
        if (score > bestScore) bestScore = score;
    }

    u32 incoming = incoming_effectiveness(sf, enemyMon, candMon, candTypePair, candItem, IsFieldEffectActive(2));
    return bai_rank_after_hazards(bestScore, curHP, maxHP, hazDmg, incoming);
}

static void sort_candidates_desc(u8 *candidates, u16 *scores, u32 count) {
    for (u32 i = 0; i < count; i++) {
        for (u32 j = i + 1; j < count; j++) {
            if (scores[j] > scores[i]) {
                u16 ts = scores[i]; scores[i] = scores[j]; scores[j] = ts;
                u8 tc = candidates[i]; candidates[i] = candidates[j]; candidates[j] = tc;
            }
        }
    }
}

void bb2_cascade_pick_best_mon_to_switch_into(BattleClient *client, u8 *list, u8 count, BattleMon *defender) {
    if (count == 0) return;
    if (count > 6) count = 6;

    PokemonTypePair enemyTypePair = GetPokemonType(defender);
    BattleParty *party = BattleClient_GetParty(client);

    u8 orderCopy[6];
    u16 scores[6];

    for (u8 i = 0; i < count; i++) {
        orderCopy[i] = list[i];
        BattleMon *mon = GetBattleMonFromParty(party, list[i]);
        scores[i] = score_candidate_mon(client, mon, defender, enemyTypePair);
    }

    sort_candidates_desc(orderCopy, scores, count);
    if (count > 1) {
        BattleMon *topMon = GetBattleMonFromParty(party, orderCopy[0]);
        if (GetBattleMonStat(topMon, BATTLEMON_EFFECTIVE_ABILITY) == BB2_ABIL_ILLUSION) {
            s_illusionDisguiseIdx = orderCopy[1];
        } else {
            s_illusionDisguiseIdx = orderCopy[0];
        }
    } else {
        s_illusionDisguiseIdx = orderCopy[0];
    }

    u8 trueTop = orderCopy[0];

    for (u8 i = 0; i < count; i++) {
        BattleMon *mon = GetBattleMonFromParty(party, list[i]);
        u16 sc = score_candidate_mon(client, mon, defender, enemyTypePair);
        if (GetBattleMonStat(mon, BATTLEMON_EFFECTIVE_ABILITY) == BB2_ABIL_ILLUSION) {
            if (list[i] == trueTop) {
                if (BattleRandom(100) > 50) sc >>= 1;
            } else if (sc >= 80 && BattleRandom(100) > 50) {
                sc <<= 1;
            }
        }
        scores[i] = sc;
    }

    sort_candidates_desc(list, scores, count);
}

/* ============================================================================
 * HOOK 3: UpdatePartyIllusionDisguises (src/battle/battle_main.c)
 * ============================================================================ */

void bb2_cascade_update_party_illusion_disguises(BattleMainModule *mainModule, BattleParty *party, u8 clientId) {
    u8 partyCount = party->count;
    s32 lastAlive = (s32)partyCount - 1;
    while (lastAlive > 0) {
        if (CanPokemonBattle(party->mons[lastAlive])) {
            break;
        }
        lastAlive--;
    }

    u32 activeSlots = BattleSetup_GetBattleStyle(mainModule);
    if (activeSlots != BTL_STYLE_ROTATION) {
        activeSlots = GetClientPositionCount(mainModule, clientId);
    }

    for (s32 i = (s32)activeSlots; i < (s32)partyCount; i++) {
        BattleMon *mon = party->mons[i];
        if (GetBattleMonStat(mon, BATTLEMON_EFFECTIVE_ABILITY) == BB2_ABIL_ILLUSION) {
            if (lastAlive > i) {
                u32 idx = s_illusionDisguiseIdx;
                if (idx >= partyCount || idx == (u32)i || !CanPokemonBattle(party->mons[idx])) {
                    idx = (u32)lastAlive;
                }
                SetIllusionDisguise(mon, GetSrcData(party->mons[idx]));
            } else {
                if (BattleMon_GetViewSrcData(mon) != mainModule->wildIllusionPkm) {
                    BattleMon_ResetIllusion(mon);
                }
            }
        }
    }

    for (u32 i = 0; i < (u32)partyCount; i++) {
        IsIllusionEnabled(party->mons[i]);
    }
}

/* ============================================================================
 * HOOK 4: ShouldSwitchIfChoicedIntoIneffectiveMove (src/battle/client/client.c)
 * ============================================================================ */

static int is_pivot_move(u32 moveId) {
    return (moveId == MOVE_U_TURN || moveId == MOVE_VOLT_SWITCH ||
            moveId == BB2_MOVE_FLIP_TURN || moveId == BB2_MOVE_PARTING_SHOT ||
            moveId == MOVE_BATON_PASS || moveId == 881u /* Chilly Reception */);
}

static BOOL should_switch_non_choiced(BattleClient *client, BattleMon *selfMon, BattleMon *enemyMon) {
    BattleServerFlow *sf = client_get_server_flow(client);
    if (sf == NULL || selfMon == NULL || enemyMon == NULL) return FALSE;
    u8 pos = BattleServerFlow_GetMonBattlePosition(sf, selfMon->core.monId);
    u8 oppIds[6];
    u8 oppCount = HandlerGetAlivePartyCount(sf, (u16)(pos | 0x100u), oppIds);
    Bench bench = inspect_bench(sf, selfMon, enemyMon);
    if (!bench.safe || switch_loop(sf, selfMon, enemyMon)) return FALSE;
    u16 turnsOut = selfMon->turnsOnField;

    u8 moveCnt = GetBattleMonMoveCount(selfMon);
    for (u8 i = 0; i < moveCnt; i++) {
        u16 mid = MoveGetID(selfMon, i);
        if (is_pivot_move(mid) && GetMovePP(selfMon, i) != 0) {
            int statusPivot = (mid == MOVE_BATON_PASS || mid == BB2_MOVE_PARTING_SHOT || mid == 881u);
            u32 forecast = statusPivot ? 0 : bb2_cascade_ai_calc_damage(sf, GetMonID(selfMon), GetMonID(enemyMon), mid, TRUE, 0);
            if (bai_usable_pivot_blocks_hard_switch(1, GetMovePP(selfMon, i), statusPivot, forecast)) return FALSE;
        }
    }

    BOOL wantSwitch = FALSE;
    for (u8 o = 0; o < oppCount; o++) {
        BattleMon *opp = GetBattleMon(sf, oppIds[o]);
        s32 oppCurHP = (s32)opp->core.hp;
        s32 oppMaxHP = (s32)opp->core.maxHP;
        u8 myId = GetMonID(selfMon);
        u8 oppId = GetMonID(opp);

        u32 maxDmg = 0;
        for (u8 m = 0; m < moveCnt; m++) {
            u16 mid = MoveGetID(selfMon, m);
            u32 dmg = bb2_cascade_ai_calc_damage(sf, myId, oppId, mid, TRUE, 0);
            if ((s32)(dmg << 1) >= oppCurHP) return FALSE;
            if (dmg > maxDmg) maxDmg = dmg;
        }

        if ((s32)(maxDmg * 10u) < oppMaxHP) {
            if (turnsOut > 0 && (s32)BattleCalculation_RandomRange(1, 100) <= ((s32)turnsOut * 4 + 9)) {
                wantSwitch = TRUE;
            }
        } else if ((s32)(maxDmg * 6u) < oppMaxHP) {
            if (turnsOut > 2 && (s32)BattleCalculation_RandomRange(1, 100) < ((s32)turnsOut + 5)) {
                wantSwitch = TRUE;
            }
        } else if ((s32)(maxDmg * 4u) < oppMaxHP) {
            if (turnsOut > 3 && (s32)BattleCalculation_RandomRange(1, 100) < ((s32)turnsOut + 1)) {
                wantSwitch = TRUE;
            }
        } else {
            return FALSE;
        }
    }

    if (!wantSwitch) return FALSE;
    return bb2_client_check_mon_to_switch_with_se_move(client, enemyMon, 2);
}

BOOL bb2_cascade_should_switch_if_choiced(BattleClient *client, BattleMon *mon, BattleMon *target) {
    u16 lockedMove = 0;

    if (CheckCondition(mon, CONDITION_CHOICE_LOCK)) {
        lockedMove = Condition_GetParam(GetConditionContinuationParam(mon, CONDITION_CHOICE_LOCK));
    } else if (CheckCondition(mon, CONDITION_ENCORE)) {
        lockedMove = Condition_GetParam(GetConditionContinuationParam(mon, CONDITION_ENCORE));
    } else {
        return should_switch_non_choiced(client, mon, target);
    }

    if (lockedMove == 0) return FALSE;

    if (CheckCondition(mon, CONDITION_TORMENT)) return TRUE;
    if (CheckCondition(mon, CONDITION_DISABLE)) {
        u16 disMove = Condition_GetParam(GetConditionContinuationParam(mon, CONDITION_DISABLE));
        if (disMove == lockedMove) return TRUE;
    }

    u8 slot = BattleMon_FindMoveSlot(mon, lockedMove);
    if (slot >= 4 || GetMovePP(mon, slot) == 0) return TRUE;
    if (!PML_MoveIsDamaging(lockedMove)) return TRUE;

    BattleServerFlow *sf = client_get_server_flow(client);
    if (sf == NULL || target == NULL) return FALSE;
    u32 dmg = bb2_cascade_ai_calc_damage(sf, GetMonID(mon), GetMonID(target), lockedMove, TRUE, 0);

    if (dmg == 0) {
        return bb2_client_check_mon_to_switch_with_se_move(client, target, 1);
    }

    if ((s32)(dmg << 1) >= (s32)target->core.hp) return FALSE;

    s32 oppMaxHP = (s32)target->core.maxHP;
    if ((s32)(dmg * 10u) <= oppMaxHP) {
        return bb2_client_check_mon_to_switch_with_se_move(client, target, 1);
    }
    if ((s32)(dmg * 5u) <= oppMaxHP) {
        if (bb2_client_check_mon_to_switch_with_se_move(client, target, 2)) {
            return (BattleCalculation_RandomRange(1, 100) > 24) ? TRUE : FALSE;
        }
        return FALSE;
    }
    if ((s32)(dmg * 3u) <= oppMaxHP) {
        if (bb2_client_check_mon_to_switch_with_se_move(client, target, 4)) {
            return (BattleCalculation_RandomRange(1, 100) > 39) ? TRUE : FALSE;
        }
    }
    return FALSE;
}

/* ============================================================================
 * HOOKS 6-14: Upgraded Battle AI VM Opcodes (src/battle/ai/ai_trainer_ai.c)
 * ============================================================================ */

static int32_t setup_speed(BattleServerFlow *sf, BattleMon *mon, unsigned move, int speed) {
    if (move == 366) return BattleServerFlow_IsSideEffectSet(sf, GetSideFromMonID(GetMonID(mon)), 4)
                            ? speed : speed * 2; /* Tailwind is a side effect */
    int kind = bai_setup_speed_boost_kind(move);
    if (!kind) return speed;
    int stage = GetBattleMonStat(mon, 5);
    if (stage == 6 && GetBattleMonStat(mon, 17) != 86 && GetBattleMonStat(mon, 17) != 126)
        return bai_adjust_speed_for_setup(kind, speed);
    int delta = kind == BAI_SPEED_BOOST_DOUBLE ? 2 : 1;
    return bai_stage_scale(speed, stage, bai_stage_after(stage, delta, GetBattleMonStat(mon, 17)));
}


/* Fair opponent move-knowledge filter for AI threat forecasting & category inference:
 *   - Always skips 0-PP moves in every mode.
 *   - Easy (0):      Only move IDs actually revealed in THIS battle.
 *   - Normal (1):    Revealed move IDs + honest STAB threat estimation (hidden non-STAB stays hidden).
 *   - Challenge (2): Full-moveset competitive threat forecasting. */
static int ai_opp_move_is_known(const BattleServerFlow *sf, BattleMon *opp, u8 slot, u16 mid) {
    u32 id = GetMonID(opp);
    if (id >= 12u) id -= 12u;
    int revealed = bai_reveal_observe(ai_reveal_state(), (uintptr_t)sf, id,
                                     GetPreviousMoveUsed(opp), mid);
    return bai_move_is_known(bb2_battle_get_difficulty_mode(), GetMovePP(opp, slot), revealed,
                            DoesMonHaveType(opp, PML_MoveGetParam(mid, MOVE_PARAM_TYPE)));
}

static s32 classify_attacker_category(const BattleServerFlow *sf, BattleMon *mon) {
    u8 cnt = GetBattleMonMoveCount(mon);
    u32 catFound = 0;
    for (u8 i = 0; i < cnt; i++) {
        u16 mid = MoveGetID(mon, i);
        if (!ai_opp_move_is_known(sf, mon, i, mid)) continue;
        u32 cat = PML_MoveGetParam(mid, MOVE_PARAM_CATEGORY);
        if (cat == 0) continue;
        if (catFound == 0) {
            catFound = cat;
        } else if (catFound != cat) {
            goto fallback_stats;
        }
    }
    if (catFound != 0) return (s32)catFound;

fallback_stats:
    return (GetBattleMonStat(mon, BATTLEMON_ATTACK) >= GetBattleMonStat(mon, BATTLEMON_SP_ATTACK)) ? 1 : 2;
}

BOOL bb2_cascade_ai_op44_if_type_eff(VM *vm, void *work) {
    TrainerAIContext *ai = (TrainerAIContext *)work;
    s32 cmpEff = (s32)VM_Read32(vm);
    s32 jumpOff = (s32)VM_Read32(vm);

    BattleServerFlow *sf = ai->serverFlow;
    BattleMon *atk = ai->attacker;
    BattleMon *def = ai->defender;
    u16 moveId = ai->moveId;

    u8 atkId = GetMonID(atk);
    u8 defId = GetMonID(def);
    u32 statC = GetBattleMonStat(atk, BATTLEMON_SPEED);

    MoveEvent_AddItem(atk, moveId, statC);
    s32 eff = (s32)CalculationMoveEffectiveness(sf, atkId, defId, moveId);
    MoveEvent_RemoveItem(atk, moveId);

    AIConditionalJump(vm, 2 /* AI_CMP_EQ */, eff, cmpEff, jumpOff);
    return ai->commandReturn;
}

static int surviving_hit(BattleServerFlow *sf, BattleMon *source, BattleMon *target, unsigned move, int damage) {
    int hp = GetBattleMonStat(target, 13);
    if (damage < hp) return damage;
    return bai_survival_damage(hp, GetBattleMonStat(target, 14), damage, active_item(sf, target),
        GetBattleMonStat(target, 17), has_mold_breaker(source), PML_MoveGetParam(move, 8));
}

/* One turn of known chip. Use a single poison tick as a lower bound for
 * escalating poison. Don't infer future weather or a partner's selection. */
static int residual(BattleServerFlow *sf, BattleMon *mon) {
    unsigned a = GetBattleMonStat(mon, 17);
    unsigned item = active_item(sf, mon);
    int hp = GetBattleMonStat(mon, 14);
    int tick = hp >> 4;
    if (!tick) tick = 1;
    int loss = (item == 234 || (item == 281 && DoesMonHaveType(mon, TYPE_POISON))) ? -tick : 0;
    unsigned status = GetBattleMonStatus(mon);
    if (status == BAI_POISON && a == 90) loss -= (hp >> 3); /* Poison Heal */
    if (a == 98) return loss; /* Magic Guard */
    if ((status == BAI_POISON && a != 90) || status == BAI_BURN) loss += tick;
    if (CheckCondition(mon, BAI_SEED)) loss += hp >> 3;
    unsigned weather = ServerEvent_GetWeather(sf);
    if (item != 816 && a != 142) {
        if (weather == 4 && a != 8 && a != 146 && a != 159 &&
            !DoesMonHaveType(mon, TYPE_ROCK) && !DoesMonHaveType(mon, TYPE_GROUND) &&
            !DoesMonHaveType(mon, TYPE_STEEL)) loss += tick;
        if (weather == 3 && a != 81 && a != 115 && !DoesMonHaveType(mon, TYPE_ICE)) loss += tick;
    }
    return loss;
}

BOOL bb2_cascade_ai_op46_opp_outspeeds_and_kos(VM *vm, void *work) {
    TrainerAIContext *ai = (TrainerAIContext *)work;
    u32 targetArg = VM_Read32(vm);
    u8 targetPos = TrainerAI_GetTargetPosition(ai, targetArg);
    BattleMon *targetMon = TrainerAI_GetBattleMon(ai, targetPos);
    s32 jumpOff = (s32)VM_Read32(vm);

    BattleServerFlow *sf = ai->serverFlow;
    BattleMon *atk = ai->attacker;
    if (sf == NULL || targetMon == NULL || atk == NULL) {
        return ai->commandReturn;
    }
    u8 pos = BattleServerFlow_GetMonBattlePosition(sf, targetMon->core.monId);
    u8 oppIds[6];
    u8 oppCount = HandlerGetAlivePartyCount(sf, (u16)(pos | 0x100u), oppIds);

    s32 targetHP = (s32)GetBattleMonStat(targetMon, BATTLEMON_HP);
    s32 mySpeed = (s32)BattleServerFlow_CalculationSpeed(sf, atk, TRUE);

    for (u8 i = 0; i < oppCount; i++) {
        BattleMon *opp = GetBattleMon(sf, oppIds[i]);
        u8 moveCnt = GetBattleMonMoveCount(opp);
        s32 oppSpeed = (s32)BattleServerFlow_CalculationSpeed(sf, opp, TRUE);
        u8 oppId = GetMonID(opp);
        u8 tgtId = GetMonID(targetMon);

        for (u8 m = 0; m < moveCnt; m++) {
            u16 mid = MoveGetID(opp, m);
            if (!ai_opp_move_is_known(sf, opp, m, mid) || !PML_MoveIsDamaging(mid)) continue;
            int priority = ServerEvent_GetMovePriority(sf, mid, opp);
            if (priority > 7 && bb2_terrain_get() == BB2_TERRAIN_PSYCHIC && grounded_mon(targetMon, active_item(sf, targetMon))) continue;
            if (bai_priority_blocked(priority - 7, GetBattleMonStat(targetMon, 17)) && !has_mold_breaker(opp)) continue;
            s32 dmg = (s32)bb2_cascade_ai_calc_damage(sf, oppId, tgtId, mid, TRUE, 0);
            int own = ai->moveId ? ServerEvent_GetMovePriority(sf, ai->moveId, atk) : 7;
            dmg = surviving_hit(sf, opp, targetMon, mid, dmg);
            if (bai_moves_first(priority - own, oppSpeed, mySpeed, 0)) {
                if (AIConditionalJump(vm, 6 /* AI_CMP_LE */, targetHP, dmg, jumpOff)) {
                    return ai->commandReturn;
                }
            }
        }
    }
    return ai->commandReturn;
}

BOOL bb2_cascade_ai_op66_target_weak_dmg(VM *vm, void *work) {
    TrainerAIContext *ai = (TrainerAIContext *)work;
    BattleServerFlow *sf = ai->serverFlow;
    BattleMon *atk = ai->attacker;
    BattleMon *def = ai->defender;

    u8 moveCnt = GetBattleMonMoveCount(def);
    s32 quarterHP = (s32)DivideMaxHPZeroCheck(atk, 4);
    s32 jumpOff = (s32)VM_Read32(vm);

    u8 defId = GetMonID(def);
    u8 atkId = GetMonID(atk);

    for (u8 m = 0; m < moveCnt; m++) {
        u16 mid = MoveGetID(def, m);
        if (!ai_opp_move_is_known(sf, def, m, mid)) continue;
        s32 dmg = (s32)bb2_cascade_ai_calc_damage(sf, defId, atkId, mid, TRUE, 0);
        if (dmg >= quarterHP) {
            return ai->commandReturn;
        }
    }

    AIConditionalJump(vm, 6 /* AI_CMP_LE */, 1, 1, jumpOff);
    return ai->commandReturn;
}

BOOL bb2_cascade_ai_op68_sleep_turns_remain(VM *vm, void *work) {
    TrainerAIContext *ai = (TrainerAIContext *)work;
    BattleMon *atk = ai->attacker;
    s32 jumpOff = (s32)VM_Read32(vm);

    if (CheckCondition(atk, CONDITION_SLEEP)) {
        s32 curTurns = (s32)atk->core.conditionCounters[CONDITION_SLEEP] + 1;
        s32 maxTurns = (s32)Condition_GetTurns(atk->core.conditions[CONDITION_SLEEP]);
        AIConditionalJump(vm, 0 /* AI_CMP_LT */, curTurns, maxTurns, jumpOff);
    }
    return ai->commandReturn;
}

BOOL bb2_cascade_ai_op89_all_opps_faster_or_tied(VM *vm, void *work) {
    TrainerAIContext *ai = (TrainerAIContext *)work;
    s32 jumpOff = (s32)VM_Read32(vm);
    BattleServerFlow *sf = ai->serverFlow;
    BattleMon *atk = ai->attacker;

    u8 pos = BattleServerFlow_GetMonBattlePosition(sf, atk->core.monId);
    u8 oppIds[6];
    u8 oppCount = HandlerGetAlivePartyCount(sf, (u16)(pos | 0x100u), oppIds);

    s32 mySpeed = (s32)BattleServerFlow_CalculationSpeed(sf, atk, TRUE);
    for (u8 i = 0; i < oppCount; i++) {
        BattleMon *opp = GetBattleMon(sf, oppIds[i]);
        s32 oppSpeed = (s32)BattleServerFlow_CalculationSpeed(sf, opp, TRUE);
        if (oppSpeed < mySpeed) {
            return ai->commandReturn;
        }
    }

    AIConditionalJump(vm, 0 /* AI_CMP_LT */, 1, 2, jumpOff);
    return ai->commandReturn;
}

BOOL bb2_cascade_ai_op94_target_attacker_cat(VM *vm, void *work) {
    (void)vm;
    TrainerAIContext *ai = (TrainerAIContext *)work;
    ai->result = classify_attacker_category(ai->serverFlow, ai->defender);
    return ai->commandReturn;
}

BOOL bb2_cascade_ai_op96_move_kos_check(VM *vm, void *work) {
    TrainerAIContext *ai = (TrainerAIContext *)work;
    s32 jumpOff = (s32)VM_Read32(vm);
    BattleServerFlow *sf = ai->serverFlow;
    BattleMon *atk = ai->attacker;
    BattleMon *def = ai->defender;
    u16 moveId = ai->moveId;
    if (sf == NULL || atk == NULL || def == NULL) {
        return ai->commandReturn;
    }

    s32 dmg = (s32)bb2_cascade_ai_calc_damage(sf, GetMonID(atk), GetMonID(def), moveId, TRUE, 0);
    s32 defHP = (s32)GetBattleMonStat(def, BATTLEMON_HP);

    AIConditionalJump(vm, 6 /* AI_CMP_LE */, defHP, dmg, jumpOff);
    return ai->commandReturn;
}

BOOL bb2_cascade_ai_op100_no_opp_deals_third_hp(VM *vm, void *work) {
    TrainerAIContext *ai = (TrainerAIContext *)work;
    BattleServerFlow *sf = ai->serverFlow;
    BattleMon *atk = ai->attacker;

    u8 pos = BattleServerFlow_GetMonBattlePosition(sf, atk->core.monId);
    u8 oppIds[6];
    u8 oppCount = HandlerGetAlivePartyCount(sf, (u16)(pos | 0x100u), oppIds);
    s32 jumpOff = (s32)VM_Read32(vm);

    s32 thirdHP = (s32)DivideMaxHPZeroCheck(atk, 3);
    u8 atkId = GetMonID(atk);

    for (u8 i = 0; i < oppCount; i++) {
        BattleMon *opp = GetBattleMon(sf, oppIds[i]);
        u8 moveCnt = GetBattleMonMoveCount(opp);
        u8 oppId = GetMonID(opp);
        for (u8 m = 0; m < moveCnt; m++) {
            u16 mid = MoveGetID(opp, m);
            if (!ai_opp_move_is_known(sf, opp, m, mid)) continue;
            s32 dmg = (s32)bb2_cascade_ai_calc_damage(sf, oppId, atkId, mid, TRUE, 0);
            if (dmg >= thirdHP) {
                return ai->commandReturn;
            }
        }
    }

    AIConditionalJump(vm, 6 /* AI_CMP_LE */, 1, 1, jumpOff);
    return ai->commandReturn;
}

BOOL bb2_cascade_ai_op105_opp_kos_or_2hkos(VM *vm, void *work) {
    TrainerAIContext *ai = (TrainerAIContext *)work;
    s32 jumpOff = (s32)VM_Read32(vm);
    BattleServerFlow *sf = ai->serverFlow;
    BattleMon *atk = ai->attacker;
    u16 curMove = ai->moveId;

    uint8_t atkByte = GetMonID(atk);
    uint32_t pos = BattleServerFlow_GetMonBattlePosition(sf, atkByte);
    uint8_t oppIDs[6];
    uint32_t oppCount = HandlerGetAlivePartyCount(sf, (int32_t)(pos | 0x600u), oppIDs);

    int32_t myHP = GetBattleMonStat(atk, 0x0D);
    // Flag zero requests uninverted speed. Apply the boost before Trick Room.
    int32_t myAdjSpeed = setup_speed(sf, atk, curMove, BattleServerFlow_CalculationSpeed(sf, atk, 0));
    int room = bb2_room_after_setup(curMove);
    unsigned item = active_item(sf, atk);
    int total = 0, chip = residual(sf, atk);
    int speed = BattleServerFlow_CalculationSpeed(sf, atk, 1);
    int priority_now = curMove ? (int)ServerEvent_GetMovePriority(sf, curMove, atk) : 7;
    int status = !PML_MoveIsDamaging(curMove);
    uint32_t ability = CheckCondition(atk, 0x10) ? 0 : GetBattleMonStat(atk, 0x11);
    uint32_t atkID = GetMonID(atk);

    for (uint32_t i = 0; i < oppCount; i++) {
        BattleMon *opp = GetBattleMon(sf, oppIDs[i]);
        uint32_t moveCnt = GetBattleMonMoveCount(opp);
        int32_t oppSpeed = BattleServerFlow_CalculationSpeed(sf, opp, 0);
        uint32_t oppID = GetMonID(opp);
        int hits[3] = {0, 0, 0};
        for (uint32_t m = 0; m < moveCnt; m++) {
            uint32_t mid = MoveGetID(opp, m);
            if (!ai_opp_move_is_known(sf, opp, m, mid) || !PML_MoveIsDamaging(mid)) continue;
            // Native event includes ability modifiers. Priority zero is encoded as 7.
            int priority = (int)ServerEvent_GetMovePriority(sf, mid, opp) - 7;
            if (priority > 0 && bb2_terrain_get() == BB2_TERRAIN_PSYCHIC && grounded_mon(atk, item)) continue;
            if (bai_priority_blocked(priority, ability) && !has_mold_breaker(opp)) continue;
            int first = bai_moves_first(priority, oppSpeed, myAdjSpeed, room);
            if (BattleServerFlow_IsTargetOutOfRange(sf, oppID, atkID, mid)) continue;
            int32_t damage = (int32_t)bb2_cascade_ai_calc_damage(sf, oppID, atkID, mid, 1, 0);
            if (!damage) continue;
            int special = PML_MoveGetParam(mid, 2) == 2 && mid != 473 && mid != 540 && mid != 548;
            int delta = bai_defense_delta(curMove, special, ability, item);
            int projected = damage;
            /* Fixed damage ignores Defense and Special Defense. */
            if (delta && mid != MOVE_NIGHT_SHADE && mid != MOVE_SEISMIC_TOSS &&
                mid != MOVE_SUPER_FANG && mid != MOVE_PSYWAVE && GetBattleMonStat(opp, 17) != 109) {
                int stage = GetBattleMonStat(atk, special ? 4 : 2);
                projected = bai_stage_scale(damage, bai_stage_after(stage, delta, ability), stage);
            }
            int earlier = bai_moves_first(priority + 7 - priority_now, BattleServerFlow_CalculationSpeed(sf, opp, 1), speed, 0);
            int now = status && mid == 389 ? 0 : surviving_hit(sf, opp, atk, mid, earlier ? damage : projected);
            int next = first && !bai_opener(mid) ? projected : 0;
            int alone = chip > 0 ? next : surviving_hit(sf, opp, atk, mid, next);
            bai_project_pair(hits, now, next, alone, GetMovePP(opp, m));
        }
        total += hits[2]; /* each reachable foe gets one action per turn */
    }
    if (chip > 0) total += chip;
    AIConditionalJump(vm, 6 /* LE */, myHP, total, jumpOff);
    return ai->commandReturn;
}

static int is_powder_move(u16 moveId) {
    return (moveId == 77  /* PoisonPowder */ ||
            moveId == 78  /* Stun Spore */   ||
            moveId == 79  /* Sleep Powder */ ||
            moveId == 147 /* Spore */        ||
            moveId == 178 /* Cotton Spore */);
}

static int is_opponent_targeting_move(u16 moveId) {
    s32 tgt = PML_MoveGetParam(moveId, MOVE_PARAM_TARGET);
    return (tgt == 0 || tgt == 3 || tgt == 4 || tgt == 5 || tgt == 9 || tgt == 13);
}

static int status_wasted(BattleServerFlow *sf, BattleMon *atk, BattleMon *def, uint32_t move, uint32_t atkAbility, uint32_t defAbility) {
    if (PML_MoveGetParam(move, 1) != 1u) return 0;
    uint32_t tgt = PML_MoveGetParam(move, 27);
    if (tgt != 0u) {
        if (tgt != 5u) return 0;
        uint8_t oppIDs[6];
        if (HandlerGetAlivePartyCount(sf, (u16)(BattleServerFlow_GetMonBattlePosition(sf, GetMonID(atk)) | 0x100u), oppIDs) > 1u)
            return 0;
    }
    uint32_t condition = PML_MoveGetParam(move, 11);
    if (condition != BAI_PARALYSIS && condition != BAI_SLEEP && condition != BAI_BURN &&
        condition != BAI_POISON && condition != BAI_CONFUSION && condition != BAI_YAWN &&
        condition != BAI_SEED) return 0;
    Bb2TerrainKind terr = bb2_terrain_get();
    if (terr != BB2_TERRAIN_NONE && grounded_mon(def, active_item(sf, def))) {
        if (terr == BB2_TERRAIN_MISTY && condition != BAI_SEED) return 1;
        if (terr == BB2_TERRAIN_ELECTRIC && (condition == BAI_SLEEP || condition == BAI_YAWN)) return 1;
    }
    uint32_t pair = GetPokemonType(def);
    uint32_t types = (1u << PokemonTypePair_GetType1(pair)) | (1u << PokemonTypePair_GetType2(pair));
    if (CheckCondition(atk, 0x10)) atkAbility = 0;
    if (has_mold_breaker(atk) || CheckCondition(def, 0x10)) defAbility = 0;
    return bai_status_fails(move, condition, types, GetBattleMonStatus(def),
                            CheckCondition(def, condition), atkAbility, defAbility);
}
static int has_reserve(BattleServerFlow *sf, BattleMon *mon) {
    /* Only count available members. Never inspect unrevealed bench sets. */
    unsigned id = GetMonID(mon);
    for (int other = 0; other < 2; ++other) {
        BattleParty *party = other ? BattleServerFlow_GetAllyParty(sf, id) : BattleServerFlow_GetMonParty(sf, id);
        if (!party) continue;
        unsigned n = GetNumberMonsInParty(party);
        for (unsigned i = 0; i < n; ++i) {
            BattleMon *m = GetBattleMonFromParty(party, i);
            if (m && CanPokemonBattle(m) && !BattleServerFlow_IsMonInBattle(sf, GetMonID(m))) return 1;
        }
    }
    return 0;
}

static int hazardous_side(BattleServerFlow *sf, BattleMon *atk, int effect, int full) {
    uint8_t ids[6];
    unsigned n = HandlerGetAlivePartyCount(sf, BattleServerFlow_GetMonBattlePosition(sf, GetMonID(atk)) | 0x600, ids);
    int reflected = 0, absorber = 0;
    for (unsigned i = 0; i < n; ++i) {
        BattleMon *foe = GetBattleMon(sf, ids[i]);
        if (GetBattleMonStat(foe, 17) == 156 && !has_mold_breaker(atk)) reflected = 1;
        if (effect == 7 && DoesMonHaveType(foe, TYPE_POISON) &&
            grounded_mon(foe, active_item(sf, foe))) absorber = 1;
    }
    return bai_hazard_score(n && has_reserve(sf, GetBattleMon(sf, ids[0])), full, reflected, absorber);
}

static int roost_hit(BattleServerFlow *sf, BattleMon *foe, BattleMon *atk, unsigned move, int damage) {
    if (!DoesMonHaveType(atk, TYPE_FLYING)) return damage;
    unsigned pair = GetPokemonType(atk);
    unsigned other = PokemonTypePair_GetType1(pair);
    if (other == TYPE_FLYING) other = PokemonTypePair_GetType2(pair);
    if (other == TYPE_FLYING || other == BB2_TYPE_NULL) other = TYPE_NORMAL;
    unsigned ability = GetBattleMonStat(foe, 17);
    unsigned type = converted_type(PML_MoveGetType(move), ability);
    int ground = bai_ground_hits_air(move, active_item(sf, atk), IsFieldEffectActive(2));
    int before = projected_type_eff(type, move, ability, pair, ground);
    int after = projected_type_eff(type, move, ability, other * 257u, ground);
    if (!after) return 0;
    if (!before && type == TYPE_GROUND) {
        /* The live damage query returns zero for Flying. Re-evaluate the
         * neutral hit without changing the live battler's typing. */
        if (bai_balloon_blocks(type, move, active_item(sf, atk)) && !IsFieldEffectActive(2)) return 0;
        damage = bb2_cascade_ai_calc_damage(sf, GetMonID(foe), GetMonID(atk), move, 0, 0);
        before = 3;
    }
    if (!before) return damage;
    return after > before ? damage << (after-before) : damage >> (before-after);
}

static int recovery(BattleServerFlow *sf, BattleMon *atk, unsigned move) {
    unsigned id = GetMonID(atk);
    int hp = GetBattleMonStat(atk, 13), max = GetBattleMonStat(atk, 14);
    if (hp >= max) return (move == 816u && GetBattleMonStatus(atk) != 0) ? 2 : -20;
    uint8_t ids[6];
    unsigned n = HandlerGetAlivePartyCount(sf, BattleServerFlow_GetMonBattlePosition(sf, id) | 0x600, ids);
    int before = 0, after = 0, race = 0;
    int speed = BattleServerFlow_CalculationSpeed(sf, atk, 1);
    int priority = ServerEvent_GetMovePriority(sf, move, atk);
    int psyTerr = (bb2_terrain_get() == BB2_TERRAIN_PSYCHIC && grounded_mon(atk, active_item(sf, atk)));
    for (unsigned i = 0; i < n; ++i) {
        BattleMon *foe = GetBattleMon(sf, ids[i]);
        int early = 0, late = 0;
        if (residual(sf, foe) > 0) race = 1;
        for (unsigned j = 0; j < GetBattleMonMoveCount(foe); ++j) {
            unsigned mid = MoveGetID(foe, j);
            if (!ai_opp_move_is_known(sf, foe, j, mid) || !PML_MoveIsDamaging(mid) ||
                mid == 389 || BattleServerFlow_IsTargetOutOfRange(sf, ids[i], id, mid)) continue;
            int prio = ServerEvent_GetMovePriority(sf, mid, foe);
            if (prio > 7 && psyTerr) continue;
            if (bai_priority_blocked(prio-7, GetBattleMonStat(atk, 17)) && !has_mold_breaker(foe)) continue;
            int damage = bb2_cascade_ai_calc_damage(sf, ids[i], id, mid, 1, 0);
            if (bai_moves_first(prio-priority, BattleServerFlow_CalculationSpeed(sf, foe, 1), speed, 0)) {
                if (damage > early) early = damage;
            } else {
                if (move == 355) damage = roost_hit(sf, foe, atk, mid, damage);
                if (damage > late) late = damage;
            }
        }
        /* One foe cannot use both its fast and slow attacks on the same turn. */
        if (early >= hp || early >= late) before += early;
        else after += late;
    }
    int heal = (move == 791u || move == 816u) ? (max >> 2) : (max >> 1);
    return bai_recovery_score_amt(hp, max, heal, before, after, residual(sf, atk), race);
}

static int can_finish(BattleServerFlow *sf, BattleMon *atk, BattleMon *def, const int* initial) {
    for (unsigned i = 0; i < GetBattleMonMoveCount(atk); ++i) {
        unsigned m = MoveGetID(atk, i);
        if (initial[i] <= 0 || !GetMovePP(atk, i) || !PML_MoveIsDamaging(m) || PML_MoveGetParam(m, 4) < 100 ||
            BattleServerFlow_IsTargetOutOfRange(sf, GetMonID(atk), GetMonID(def), m)) continue;
        int dmg = bb2_cascade_ai_calc_damage(sf, GetMonID(atk), GetMonID(def), m, 1, 0);
        if (surviving_hit(sf, atk, def, m, dmg) >= (int)GetBattleMonStat(def, 13)) return 1;
    }
    return 0;
}

static int setup_score(BattleServerFlow *sf, BattleMon *atk, BattleMon *def, unsigned move, unsigned mask, const int* initial) {
    unsigned ability = GetBattleMonStat(atk, 17);
    int unaware = GetBattleMonStat(def, 17) == 109 && !has_mold_breaker(atk);
    int useful = 0;
    for (unsigned i = 1; i <= 5; ++i) {
        if (!(mask & (1u << i))) continue;
        int stage = GetBattleMonStat(atk, i);
        if (bai_stage_after(stage, 1, ability) > stage && (!unaware || i == 5)) useful = 1;
    }
    if (!useful) return -8;
    for (unsigned i = 0; i < GetBattleMonMoveCount(def); ++i) {
        unsigned m = MoveGetID(def, i);
        if (!ai_opp_move_is_known(sf, def, i, m)) continue;
        if (m == 114) return -4; /* Haze */
        if (m != 499 && m != 18 && m != 46 && m != 509 && m != 525) continue;
        if (BattleServerFlow_IsTargetOutOfRange(sf, GetMonID(def), GetMonID(atk), m)) continue;
        if (PML_MoveIsDamaging(m) && !CalculationMoveEffectiveness(sf, GetMonID(def), GetMonID(atk), m))
            continue;
        if (m == 499) return -4; /* Clear Smog */
        if ((ability != 21 || has_mold_breaker(def)) && has_reserve(sf, atk)) return -3;
    }
    if (can_finish(sf, atk, def, initial)) return -3;
    return move == 504 && active_item(sf, atk) == 214 ? 2 : 0;
}

static int partner_score(BattleServerFlow *sf, BattleMon *atk, BattleMon *def, unsigned move, unsigned target) {
    unsigned id = GetMonID(atk), pos = BattleServerFlow_GetMonBattlePosition(sf, id);
    uint8_t ids[6];
    unsigned n = HandlerGetAlivePartyCount(sf, pos | 0x400, ids);
    int score = 0;
    for (unsigned i = 0; i < n; ++i) {
        BattleMon *ally = GetBattleMon(sf, ids[i]);
        unsigned ap = BattleServerFlow_GetMonBattlePosition(sf, ids[i]);
        unsigned aim = 255;
        unsigned plan = bai_partner_plan((uintptr_t)sf, GetTurnCounter(sf), pos, ap, ids[i], &aim);
        unsigned ability = GetBattleMonStat(ally, 17);
        int guard = plan == 182 || plan == 197;
        if (target == 4 && PML_MoveIsDamaging(move)) {
            int dmg = bb2_cascade_ai_calc_damage(sf, id, ids[i], move, 1, 0);
            int benefit = !has_mold_breaker(atk) &&
                (((move == 435 || move == 570) && ((ability == 78 && GetBattleMonStat(ally, 5) < 12) ||
                                                   (ability == 31 && GetBattleMonStat(ally, 3) < 12) ||
                                                   ((ability == 10 || ability == 410) && GetBattleMonStat(ally, 13) < GetBattleMonStat(ally, 14)))) ||
                 (move == 57 && (((ability == 11 || ability == 87) &&
                                  GetBattleMonStat(ally, 13) < GetBattleMonStat(ally, 14)) ||
                                 ((ability == 114 || ability == 411) && GetBattleMonStat(ally, 3) < 12))) ||
                 (move == 436 && (ability == 18 || (ability == 273 && GetBattleMonStat(ally, 2) < 12))) ||
                 ((move == 89 || move == 523) && ability == 297 &&
                  GetBattleMonStat(ally, 13) < GetBattleMonStat(ally, 14)) ||
                 (move == 572 && ability == 157 && GetBattleMonStat(ally, 1) < 12));
            int delta = bai_partner_score(dmg, GetBattleMonStat(ally, 13), benefit, guard);
            if (delta < 0) return delta;
            score += delta;
        }
        if ((move == 182 || move == 197) && plan && PML_MoveGetParam(plan, 27) == 4 &&
            bb2_cascade_ai_calc_damage(sf, ids[i], id, plan, 1, 0)) score += 4;
        if (move == 366 && !BattleServerFlow_IsSideEffectSet(sf, pos & 1u, 4)) {
            int speed = BattleServerFlow_CalculationSpeed(sf, ally, 0);
            int foe = BattleServerFlow_CalculationSpeed(sf, def, 0);
            if (speed < foe && speed * 2 > foe) score += bb2_room_after_setup(move) ? -3 : 3;
        }
        if (plan && aim == BattleServerFlow_GetMonBattlePosition(sf, GetMonID(def)) && target == 0 &&
            PML_MoveIsDamaging(move) && PML_MoveIsDamaging(plan) &&
            PML_MoveGetParam(plan, 27) == 0 && PML_MoveGetParam(plan, 4) >= 100 &&
            bai_moves_first((int)ServerEvent_GetMovePriority(sf, plan, ally) - (int)ServerEvent_GetMovePriority(sf, move, atk),
                            BattleServerFlow_CalculationSpeed(sf, ally, 1), BattleServerFlow_CalculationSpeed(sf, atk, 1), 0)) {
            int dmg = bb2_cascade_ai_calc_damage(sf, ids[i], GetMonID(def), plan, 1, 0);
            uint8_t foes[6];
            if (surviving_hit(sf, ally, def, plan, dmg) >= (int)GetBattleMonStat(def, 13) &&
                HandlerGetAlivePartyCount(sf, pos | 0x100, foes) > 1) score -= 3;
        }
    }
    return score;
}

static int strategy_score(BattleServerFlow *sf, BattleMon *atk, BattleMon *def, unsigned move, const int* initial) {
    unsigned side = GetSideFromMonID(GetMonID(atk));
    unsigned target = PML_MoveGetParam(move, 27);
    int score = 0;
    if (move == 105 || move == 135 || move == 208 || move == 234 || move == 235 ||
        move == 236 || move == 303 || move == 355 || move == 456 || move == 659 ||
        move == 791 || move == 816)
        return recovery(sf, atk, move);
    if (move == 668) {
        if (GetBattleMonStat(def, 1) == 0) return -20; /* Target already at -6 Atk: fails */
        if (GetBattleMonStat(atk, 13) < GetBattleMonStat(atk, 14)) return recovery(sf, atk, move);
        return 0; /* Full HP: still valuable as a physical Attack drop */
    }
    unsigned mask = bai_setup_mask(move);
    if (mask) return setup_score(sf, atk, def, move, mask, initial);
    if (((move == 229 || move == 866) && CalculationMoveEffectiveness(sf, GetMonID(atk), GetMonID(def), move)) ||
        move == 432) {
        Bench bench = inspect_bench(sf, atk, 0);
        if (bench.vulnerable) score += 4;
        else if (bench.live && !bench.absorber && BattleServerFlow_IsSideEffectSet(sf, side, 7)) score += 2;
    }
    if (is_pivot_move(move)) {
        Bench bench = inspect_bench(sf, atk, def);
        int dmg = PML_MoveIsDamaging(move)
            ? bb2_cascade_ai_calc_damage(sf, GetMonID(atk), GetMonID(def), move, 1, 0) : 0;
        int ko = surviving_hit(sf, atk, def, move, dmg) >= (int)GetBattleMonStat(def, 13);
        int regen = GetBattleMonStat(atk, 17) == 144 &&
                    GetBattleMonStat(atk, 13) * 3 <= GetBattleMonStat(atk, 14) * 2;
        int boosted = move != MOVE_BATON_PASS && (GetBattleMonStat(atk, 1) > 6 ||
                      GetBattleMonStat(atk, 3) > 6 || GetBattleMonStat(atk, 5) > 6);
        /* Do not trade an immediate knockout for Regenerator healing. */
        if (!ko && can_finish(sf, atk, def, initial)) return -4;
        if (dmg || !PML_MoveIsDamaging(move))
            score += bai_pivot_score(bench.live, bench.safe, boosted, regen, switch_loop(sf, atk, def), ko);
    }
    if (move == 182 || move == 197) {
        unsigned last = GetPreviousMoveUsed(atk);
        if (last == 182 || last == 197) score -= 5;
    }
    if (target == 4 || target == 0 || move == 182 || move == 197 || move == 366)
        score += partner_score(sf, atk, def, move, target);
    return score;
}

/* Op 81 (0x51): AIIfTargetIsAlly — Basic AI guard against ability-absorbed & powder-immune moves */
BOOL bb2_cascade_ai_op81_if_target_is_ally(VM *vm, void *work) {
    TrainerAIContext *ai = (TrainerAIContext *)work;
    s32 jumpOff = (s32)VM_Read32(vm);
    u32 atkSide = (u32)(ai->attackerPosition & 1u);
    u32 defSide = (u32)(ai->defenderPosition & 1u);

    if (ai->scriptIndex == 0 && atkSide != defSide) {
        BattleMon *atk = ai->attacker;
        BattleMon *def = ai->defender;
        u16 moveId = ai->moveId;
        u8 slot = ai->moveIdx;

        int blocked = 0, delta = 0;
        BattleServerFlow *sf = ai->serverFlow;
        int effect = bai_side_effect(moveId);
        if (atk && moveId == 694u && slot < 4) {
            /* Aurora Veil fails unless Hail/Snow is active or if Aurora Veil is already up. */
            blocked = (ServerEvent_GetWeather(sf) != BTL_WEATHER_HAIL) || bb2_aurora_veil_is_active((u8)atkSide);
        } else if (atk && effect >= 0 && slot < 4) {
            /* Side screens protect the user. Hazards go on the opposing side. */
            uint32_t side = atkSide ^ (effect >= 6);
            uint32_t layers = (effect == 9)
                ? (uint32_t)(bb2_sticky_web_is_active((u8)side) ? 1u : 0u)
                : (uint32_t)BattleServerFlow_GetSideEffectLayers(sf, (u8)side, (u32)effect);
            blocked = bai_side_full((uint32_t)effect, layers);
            if (effect >= 6) delta = hazardous_side(sf, atk, effect, blocked);
        } else if (atk && def && moveId && slot < 4 &&
                   is_opponent_targeting_move(moveId)) {
            int isDamaging = (PML_MoveIsDamaging(moveId) != 0);
            uint32_t moveType = PML_MoveGetType(moveId);
            int32_t atkAbil = GetBattleMonStat(atk, 0x11);

            if (isDamaging) {
                moveType = converted_type(moveType, atkAbil);
                if (moveId == MOVE_WEATHER_BALL) {
                    uint32_t w = ServerEvent_GetWeather(sf);
                    if (w == 1)      moveType = TYPE_FIRE;
                    else if (w == 2) moveType = TYPE_WATER;
                    else if (w == 3) moveType = TYPE_ICE;
                    else if (w == 4) moveType = TYPE_ROCK;
                }
            }

            int powder = is_powder_move(moveId);
            int32_t defAbil = GetBattleMonStat(def, 0x11);
            int goggles = powder && (DoesMonHaveType(def, TYPE_GRASS) ||
                                     (GetBattleMonHeldItem(def) & 0xFFFFu) == 816u);
            if (moveType == TYPE_GROUND && (defAbil == BB2_ABIL_LEVITATE || defAbil == BB2_ABIL_EELEVATE) &&
                bai_ground_hits_air(moveId, GetBattleMonHeldItem(def) & 0xffffu, IsFieldEffectActive(2)))
                defAbil = 0;
            int isPrio = (int)ServerEvent_GetMovePriority(sf, moveId, atk) > 7;
            int mb = has_mold_breaker(atk);
            int gastro = CheckCondition(def, 0x10) != 0;
            int psychicBlock = isPrio && bb2_terrain_get() == BB2_TERRAIN_PSYCHIC && grounded_mon(def, active_item(sf, def));
            int bounceBlock = !isDamaging && !mb && !gastro && defAbil == 156 /* Magic Bounce */ &&
                              getMoveFlag(moveId, MOVE_FLAG_REFLECTABLE) != 0;
            blocked = attack_unavailable(atk, def, moveId) ||
                      psychicBlock || bounceBlock ||
                      (!isDamaging && status_wasted(sf, atk, def, moveId, atkAbil, defAbil)) ||
                      bai_status_or_damage_blocked(
                moveType, isDamaging, powder,
                isPrio,
                (uint32_t)defAbil, goggles, mb,
                gastro,
                bb2_ai_is_sound_or_bulletproof_blocked(moveId, (uint32_t)defAbil));
        }
        if (slot < 4 && moveId && atk && def) {
            int* scorePtr = &ai->scores[slot];
            const int* initial = ai->initialScores;
            if (initial[slot] > 0 && *scorePtr > 0) {
                if (blocked) *scorePtr = bai_apply_immunity_score_penalty(*scorePtr, 1);
                else {
                    delta += strategy_score(sf, atk, def, moveId, initial);
                    *scorePtr = *scorePtr + delta > 0 ? *scorePtr + delta : 0;
                }
            }
        }
    } else if (ai->scriptIndex == 0 && atkSide == defSide && (ai->aiFlags & 0x80u) == 0u) {
        /* PR #109: Without Double/Multi Battle AI (0x80 / a/1/6/9[7]), scripts 0..2 all skip ally
         * targets and leave selectable moves at score 100, which passes the `< 100` ally filter. */
        u16 moveId = ai->moveId;
        u8 slot = ai->moveIdx;
        if (slot < 4 && moveId && is_opponent_targeting_move(moveId)) {
            int *scorePtr = &ai->scores[slot];
            const int *initial = ai->initialScores;
            if (initial[slot] > 0 && *scorePtr > 0) {
                *scorePtr = bai_apply_immunity_score_penalty(*scorePtr, 1);
            }
        }
    }

    AIConditionalJump(vm, 2 /* AI_CMP_EQ */, (s32)atkSide, (s32)defSide, jumpOff);
    return ai->commandReturn;
}
