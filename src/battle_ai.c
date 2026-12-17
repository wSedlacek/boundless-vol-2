#include <stdint.h>
#include "battle_ai_policy.h"

/* Boundless enemy AI policy hooks.
 * Uses native Boundless/BW2 battle scripts (a/1/6/9) and engine damage helpers.
 * Implements Boundless information policy, hazard-aware switching, immunity
 * eligibility, and modern deterministic prediction — not imported AI scripts.
 */

// --- Verified Boundless Black 2 (Black 2 USA/EU) Function Addresses (Thumb LSB=1) ---

// ARM9
typedef uint32_t (*fn_u32_ptr)(void*);
typedef uint32_t (*fn_u32_u32)(uint32_t);
typedef uint32_t (*fn_u32_2u32)(uint32_t, uint32_t);

#define B2_VM_Read32               ((fn_u32_ptr)0x02015A05)
#define B2_PML_MoveGetParam        ((fn_u32_2u32)0x02021281)
#define B2_PML_MoveGetFlag         ((fn_u32_2u32)0x02021411)
#define B2_PML_MoveGetType         ((fn_u32_u32)0x02021721)
#define B2_PML_MoveGetBasePower    ((fn_u32_u32)0x02021731)
#define B2_PML_MoveIsDamaging      ((fn_u32_u32)0x0202186D)
#define B2_PML_ItemIsBerry         ((fn_u32_u32)0x02026BF5)

// Overlay 167 (Battle Main)
// The battle client uses this same query with a null message buffer.
#define B2_Unselectable ((int (*)(void*, void*, uint32_t, void*))0x021B47B9u)
#define B2_MovePriority ((uint32_t (*)(void*, uint32_t, void*))0x021A0381u)
#define B2_ConditionTurns ((fn_u32_u32)0x021CE33Du)
typedef uint32_t (*fn_u32_void)(void);
typedef uint32_t (*fn_u32_ptr_u32)(void*, uint32_t);
typedef int32_t  (*fn_i32_ptr)(void*);
typedef int32_t  (*fn_i32_ptr_u32)(void*, uint32_t);
typedef void*    (*fn_ptr_ptr)(void*);
typedef void*    (*fn_ptr_ptr_u32)(void*, uint32_t);
typedef void*    (*fn_ptr_3ptr)(void*, void*, void*);
typedef void     (*fn_void_ptr)(void*);
typedef void     (*fn_void_2ptr)(void*, void*);
typedef void     (*fn_void_ptr_u32)(void*, uint32_t);
typedef void     (*fn_void_ptr_2u32)(void*, uint32_t, uint32_t);
typedef uint32_t (*fn_u32_ptr_2u32)(void*, uint32_t, uint32_t);
typedef uint32_t (*fn_u32_ptr_3u32)(void*, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*fn_u32_ptr_i32_ptr)(void*, int32_t, void*);
typedef uint32_t (*fn_u32_ptr_ptr_u32)(void*, void*, uint32_t);
typedef int32_t  (*fn_i32_ptr_ptr_u32)(void*, void*, uint32_t);
typedef void     (*fn_get_move_param)(void*, uint32_t, void*, void*);
typedef void     (*fn_calc_damage)(void*, void*, void*, void*, uint32_t, uint32_t, uint32_t, uint32_t, uint16_t*);

#define B2_BtlSetup_GetBattleStyle       ((fn_u32_ptr)0x0219BD81)
#define B2_MainMod_GetActiveSlots        ((fn_u32_ptr_u32)0x0219C3E5)
#define B2_GetIllusionDisguise           ((fn_ptr_3ptr)0x0219CC59)
#define B2_GetPokeParam                  ((fn_ptr_ptr_u32)0x0219D211)
#define B2_IsAllyMonID                   ((fn_u32_2u32)0x0219D301)
#define B2_GetSideFromMonID              ((fn_u32_u32)0x0219D31D)
#define B2_GetBattleMonFromParty         ((fn_ptr_ptr_u32)0x0219D4F5)
#define B2_Server_GetServerFlow          ((fn_ptr_ptr)0x0219F38D)
#define B2_ServerEvent_CalcDamage        ((fn_calc_damage)0x0221FD11) /* AL[4] Disguise/Ice Face wrapper -> OV167 0x021A5919 */
#define B2_AL4_CheckDisguiseIceFace      ((uint32_t (*)(void*, uint32_t))0x0221E9BD)
#define B2_ServerEvent_GetWeather        ((fn_u32_ptr)0x021A6561)
#define B2_ServerEvent_GetMoveParam      ((fn_get_move_param)0x021A9FCD)
#define B2_GetBattleMon                  ((fn_ptr_ptr_u32)0x021AB835)
#define B2_GetMonPos                     ((fn_u32_ptr_u32)0x021AB841)
#define B2_GetMoveTypeEff                ((fn_u32_ptr_3u32)0x021AB8ED)
#define B2_ExpandOpponents               ((fn_u32_ptr_i32_ptr)0x021ABAA9)
#define B2_GetTurnHistory                ((fn_ptr_ptr)0x021ABC71)
#define B2_GetBattleTerrain              ((fn_u32_ptr)0x021ABCB5)
#define B2_CalculateSpeed                ((fn_i32_ptr_ptr_u32)0x021ABD09)
#define B2_CheckSideCondition            ((fn_u32_ptr_2u32)0x021ABE05)
#define B2_GetSideConditionCount         ((fn_u32_ptr_2u32)0x021ABE11)
#define B2_CheckIfMonToSwitchToWithSE    ((fn_u32_ptr_ptr_u32)0x021B5799)
#define B2_BtlClient_GetParty            ((fn_ptr_ptr)0x021B9181)
#define B2_GetMonID                      ((fn_u32_ptr)0x021BAC41)
#define B2_GetBattleMonMoveCount         ((fn_u32_ptr)0x021BAC49)
#define B2_MoveGetID                     ((fn_u32_ptr_u32)0x021BACC1)
#define B2_GetMovePP                     ((fn_u32_ptr_u32)0x021BAD85)
#define B2_FindMoveSlot                  ((fn_u32_ptr_u32)0x021BAF79)
#define B2_GetPokeType                   ((fn_u32_ptr)0x021BAFFD)
#define B2_DoesMonHaveType               ((fn_u32_ptr_u32)0x021BB015)
#define B2_GetSrcData                    ((fn_ptr_ptr)0x021BB045)
#define B2_SetIllusionDisguise           ((fn_void_2ptr)0x021BB049)
#define B2_ClearIllusion                 ((fn_void_ptr)0x021BB055)
#define B2_GetIllusionSrcData            ((fn_ptr_ptr)0x021BB065)
#define B2_GetBattleMonStat              ((fn_i32_ptr_u32)0x021BB1B5)
#define B2_GetBattleMonHeldItem          ((fn_u32_ptr)0x021BB341)
#define B2_IsFainted                     ((fn_u32_ptr)0x021BB369)
#define B2_CanPokemonBattle              ((fn_u32_ptr)0x021BB37D)
#define B2_GetTurnFlag                   ((fn_u32_ptr_u32)0x021BB3B1)
#define B2_GetTurnsOnField              ((fn_u32_ptr)0x021BB3A5)
#define B2_GetAdditionalConditionFlag    ((fn_u32_ptr_u32)0x021BB3DD)
#define B2_GetHPRatio                    ((fn_i32_ptr)0x021BB445)
#define B2_GetBattleMonStatus            ((fn_u32_ptr)0x021BBAA9)
#define B2_CheckCondition                ((fn_u32_ptr_u32)0x021BBAC5)
#define B2_GetConditionData              ((fn_u32_ptr_u32)0x021BBB15)
#define B2_GetPreviousMoveUsed           ((fn_u32_ptr)0x021BBFB9)
#define B2_IsIllusionEnabled             ((fn_u32_ptr)0x021BC425)
#define B2_MoveEvent_AddItem             ((fn_void_ptr_2u32)0x021C5B05)
#define B2_MoveEvent_RemoveItem          ((fn_void_ptr_u32)0x021C5BBD)
#define B2_BattleRandom                  ((fn_u32_u32)0x021BD0C1)
#define B2_GetTypeEffectiveness          ((fn_u32_2u32)0x021BD161)
#define B2_GetTypeEffectivenessVsMon     ((fn_u32_2u32)0x021BD1B1)
#define B2_GetTypeEffectivenessMult      ((fn_u32_2u32)0x021BD1FD)
#define B2_fixed_round                   ((fn_u32_2u32)0x021BD325)
#define B2_DivideMaxHPZeroCheck          ((fn_i32_ptr_u32)0x021BD389)
#define B2_BattleRandRange               ((fn_u32_2u32)0x021BD3A1)
#define B2_ItemGetParam                  ((fn_u32_2u32)0x021BD885)
#define B2_TurnHistory_GetFaintCount     ((fn_u32_ptr_u32)0x021CCB15)
#define B2_TurnHistory_GetFaintedMonID   ((fn_u32_ptr_2u32)0x021CCB25)
#define B2_IsItemUnremovable             ((fn_u32_ptr_2u32)0x021CDF29)
#define B2_ConditionElapsed              ((fn_u32_ptr_u32)0x021BBB1D)
#define B2_Condition_GetParam            ((fn_u32_u32)0x021CE3C1)
#define B2_PokeTypePair_GetType1         ((fn_u32_u32)0x021CE53D)
#define B2_PokeTypePair_GetType2         ((fn_u32_u32)0x021CE545)
#define B2_PokeTypePair_IsMonotype       ((fn_u32_u32)0x021CE5E9)
#define B2_BattleField_GetWeather        ((fn_u32_void)0x021D59B1)

// Overlay 170 (Battle AI VM)
typedef uint32_t (*fn_ai_cond_jump)(void*, uint32_t, int32_t, int32_t, int32_t);
#define B2_AIConditionalJump             ((fn_ai_cond_jump)0x021817F5)
#define B2_AIGetTargetMonID              ((fn_u32_ptr_u32)0x02181861)
#define B2_AIGetPokeParam                ((fn_ptr_ptr_u32)0x021819FD)

// --- Types (Boundless Black 2: 0..16 vanilla, 17=Fairy, 18=Typeless) ---
enum {
    TYPE_NORMAL   = 0,
    TYPE_FIGHTING = 1,
    TYPE_FLYING   = 2,
    TYPE_POISON   = 3,
    TYPE_GROUND   = 4,
    TYPE_ROCK     = 5,
    TYPE_BUG      = 6,
    TYPE_GHOST    = 7,
    TYPE_STEEL    = 8,
    TYPE_FIRE     = 9,
    TYPE_WATER    = 10,
    TYPE_GRASS    = 11,
    TYPE_ELECTRIC = 12,
    TYPE_PSYCHIC  = 13,
    TYPE_ICE      = 14,
    TYPE_DRAGON   = 15,
    TYPE_DARK     = 16,
    TYPE_FAIRY    = 17,
    TYPE_NULL     = 18,
};

// --- Real Boundless Black 2 Ability IDs ---
enum {
    ABIL_BATTLE_ARMOR    = 4,
    ABIL_VOLT_ABSORB     = 10,
    ABIL_WATER_ABSORB    = 11,
    ABIL_FLASH_FIRE      = 18,
    ABIL_LEVITATE        = 26,
    ABIL_LIGHTNINGROD    = 31,
    ABIL_CHLOROPHYLL     = 34,
    ABIL_SOUNDPROOF      = 43,
    ABIL_THICK_FAT       = 47,
    ABIL_SHELL_ARMOR     = 75,
    ABIL_MOTOR_DRIVE     = 78,
    ABIL_HEATPROOF       = 85,
    ABIL_DRY_SKIN        = 87,
    ABIL_SKILL_LINK      = 92,
    ABIL_SOLAR_POWER     = 94,
    ABIL_NORMALIZE       = 96,
    ABIL_SNIPER          = 97,
    ABIL_TECHNICIAN      = 101,
    ABIL_MOLD_BREAKER    = 104,
    ABIL_TINTED_LENS     = 110,
    ABIL_SCRAPPY         = 113,
    ABIL_STORM_DRAIN     = 114,
    ABIL_FLOWER_GIFT     = 122,
    ABIL_OVERCOAT        = 142,
    ABIL_ILLUSION        = 149,
    ABIL_SAP_SIPPER      = 157,
    ABIL_TURBOBLAZE      = 163,
    ABIL_TERAVOLT        = 164,
    // Modern BB2 abilities
    ABIL_BULLETPROOF     = 171,
    ABIL_REFRIGERATE     = 174,
    ABIL_PIXILATE        = 182,
    ABIL_AERILATE        = 184,
    ABIL_GALVANIZE       = 206,
    ABIL_CORROSION       = 212,
    ABIL_QUEENLY_MAJESTY = 214,
    ABIL_FLUFFY          = 218,
    ABIL_DAZZLING        = 219,
    ABIL_PURIFYING_SALT  = 272,
    ABIL_WELL_BAKED_BODY = 273,
    ABIL_WIND_RIDER      = 274,
    ABIL_GOOD_AS_GOLD    = 283,
    ABIL_ARMOR_TAIL      = 296,
    ABIL_EARTH_EATER     = 297,
    ABIL_EELEVATE        = 312,
};

// --- Real Boundless Black 2 Move IDs ---
enum {
    MOVE_DOUBLESLAP      = 3,
    MOVE_COMET_PUNCH     = 4,
    MOVE_DOUBLE_KICK     = 24,
    MOVE_TWINEEDLE       = 41,
    MOVE_PIN_MISSILE     = 42,
    MOVE_HYPER_BEAM      = 63,
    MOVE_SEISMIC_TOSS    = 69,
    MOVE_SOLARBEAM       = 76,
    MOVE_AGILITY         = 97,
    MOVE_NIGHT_SHADE     = 101,
    MOVE_SELFDESTRUCT    = 120,
    MOVE_SKULL_BASH      = 130,
    MOVE_SPIKE_CANNON    = 131,
    MOVE_DREAM_EATER     = 138,
    MOVE_BARRAGE         = 140,
    MOVE_SKY_ATTACK      = 143,
    MOVE_PSYWAVE         = 149,
    MOVE_EXPLOSION       = 153,
    MOVE_FURY_SWIPES     = 154,
    MOVE_BONEMERANG      = 155,
    MOVE_SUPER_FANG      = 162,
    MOVE_STRUGGLE        = 165,
    MOVE_TRIPLE_KICK     = 167,
    MOVE_FLAIL           = 175,
    MOVE_REVERSAL        = 179,
    MOVE_BONE_RUSH       = 198,
    MOVE_BATON_PASS      = 226,
    MOVE_PURSUIT         = 228,
    MOVE_RAPID_SPIN      = 229,
    MOVE_FACADE          = 263,
    MOVE_NATURE_POWER    = 267,
    MOVE_REVENGE         = 279,
    MOVE_KNOCK_OFF       = 282,
    MOVE_ERUPTION        = 284,
    MOVE_WEATHER_BALL    = 311,
    MOVE_WATER_SPOUT     = 323,
    MOVE_BULLET_SEED     = 331,
    MOVE_ICICLE_SPEAR    = 333,
    MOVE_DRAGON_DANCE    = 349,
    MOVE_ROCK_BLAST      = 350,
    MOVE_WAKE_UP_SLAP    = 358,
    MOVE_BRINE           = 362,
    MOVE_NATURAL_GIFT    = 363,
    MOVE_TAILWIND        = 366,
    MOVE_U_TURN          = 369,
    MOVE_PAYBACK         = 371,
    MOVE_ROCK_POLISH     = 397,
    MOVE_GIGA_IMPACT     = 416,
    MOVE_AVALANCHE       = 419,
    MOVE_DOUBLE_HIT      = 458,
    MOVE_VENOSHOCK       = 474,
    MOVE_AUTOTOMIZE      = 475,
    MOVE_STORM_THROW     = 480,
    MOVE_QUIVER_DANCE    = 483,
    MOVE_FLAME_CHARGE    = 488,
    MOVE_STORED_POWER    = 500,
    MOVE_SHELL_SMASH     = 504,
    MOVE_HEX             = 506,
    MOVE_SHIFT_GEAR      = 508,
    MOVE_ACROBATICS      = 512,
    MOVE_RETALIATE       = 514,
    MOVE_VOLT_SWITCH     = 521,
    MOVE_FROST_BREATH    = 524,
    MOVE_DUAL_CHOP       = 530,
    MOVE_TAIL_SLAP       = 541,
    MOVE_TECHNO_BLAST    = 546,
    // Modern BB2 moves
    MOVE_FREEZE_DRY      = 573,
    MOVE_PARTING_SHOT    = 575,
    MOVE_SOLAR_BLADE     = 669,
    MOVE_POWER_TRIP      = 681,
    MOVE_STOMPING_TANTRUM = 707,
    MOVE_SCALE_SHOT      = 799,
    MOVE_METEOR_BEAM     = 800,
    MOVE_FLIP_TURN       = 812,
    MOVE_TRIPLE_AXEL     = 813,
    MOVE_DUAL_WINGBEAT   = 814,
    MOVE_WICKED_BLOW     = 817,
    MOVE_FLOWER_TRICK    = 870,
    MOVE_TRAILBLAZE      = 885,
    MOVE_ELECTRO_SHOT    = 905,
    MOVE_TEMPER_FLARE    = 915,
};

// --- Real Boundless Black 2 Item IDs ---
enum {
    ITEM_DOUSE_DRIVE = 116,
    ITEM_SHOCK_DRIVE = 117,
    ITEM_BURN_DRIVE  = 118,
    ITEM_CHILL_DRIVE = 119,
    ITEM_POWER_HERB  = 271,
    ITEM_FLYING_GEM  = 556,
    ITEM_SAFETY_GOGGLES = 816,
};

// Put Illusion disguise index in .data so it's included in flat payload.bin (no .bss needed)
static uint32_t g_IllusionDisguiseIdx __attribute__((section(".data"))) = 0;

// --- Static Move Lookup Tables (BB2 Real Move IDs) ---

static const uint16_t kNaturePowerTerrainMoves[9] = {
    402, // Seed Bomb
    161, // Tri Attack
    59,  // Blizzard
    161, // Tri Attack
    426, // Mud Bomb
    157, // Rock Slide
    89,  // Earthquake
    56,  // Hydro Pump
    58,  // Ice Beam
};

static const uint16_t kBulletproofMoves[] = {
    491, // Acid Spray
    396, // Aura Sphere
    140, // Barrage
    331, // Bullet Seed
    121, // Egg Bomb
    486, // Electro Ball
    412, // Energy Ball
    411, // Focus Blast
    360, // Gyro Ball
    301, // Ice Ball
    443, // Magnet Bomb
    426, // Mud Bomb
    190, // Octazooka
    350, // Rock Blast
    439, // Rock Wrecker
    402, // Seed Bomb
    247, // Shadow Ball
    188, // Sludge Bomb
    311, // Weather Ball
    192, // Zap Cannon
};

static const uint16_t kWindMoves[] = {
    403, // Air Slash
    542, // Hurricane
    257, // Heat Wave
    466, // Ominous Wind
    318, // Silver Wind
    16,  // Gust
    59,  // Blizzard
    572, // Petal Blizzard (BB2)
    584, // Fairy Wind (BB2)
    177, // Aeroblast
    196, // Icy Wind
    366, // Tailwind
    239, // Twister
    18,  // Whirlwind
    314, // Air Cutter
};

static const uint16_t kAlwaysCritMoves[] = {
    MOVE_STORM_THROW,
    MOVE_FROST_BREATH,
    MOVE_WICKED_BLOW,
    MOVE_FLOWER_TRICK,
    818u, // Surging Strikes (3-hit guaranteed crit)
};

static int move_in_table(const uint16_t* tbl, uint32_t count, uint32_t moveId) {
    for (uint32_t i = 0; i < count; i++) {
        if ((uint32_t)tbl[i] == moveId) return 1;
    }
    return 0;
}

static int has_mold_breaker(void* mon) {
    int32_t abil = B2_GetBattleMonStat(mon, 0x11);
    return (abil == ABIL_MOLD_BREAKER || abil == ABIL_TERAVOLT || abil == ABIL_TURBOBLAZE) &&
           !B2_CheckCondition(mon, 0x10);
}

static int is_ally_fainted_last_turn(void* sf, uint32_t monID) {
    void* hist = B2_GetTurnHistory(sf);
    uint32_t cnt = B2_TurnHistory_GetFaintCount(hist, 1);
    for (uint32_t i = 0; i < cnt; i++) {
        uint32_t fid = B2_TurnHistory_GetFaintedMonID(hist, 1, i);
        if (B2_IsAllyMonID(monID, fid)) return 1;
    }
    return 0;
}

// Compute effective type effectiveness (0..5) using BB2's Fairy-aware chart,
// handling Scrappy, Corrosion, and Freeze-Dry vs Water cleanly!
static uint32_t calc_type_eff_vs_mon(uint32_t moveType, uint32_t moveId, uint32_t atkAbil, uint32_t defTypePair, int grounded) {
    if (moveType == TYPE_NULL) return 3;

    uint32_t t1 = B2_PokeTypePair_GetType1(defTypePair);
    uint32_t t2 = B2_PokeTypePair_GetType2(defTypePair);
    int mono = (B2_PokeTypePair_IsMonotype(defTypePair) != 0);

    uint32_t e1, e2;
    if (grounded && moveType == TYPE_GROUND && t1 == TYPE_FLYING) {
        e1 = 3;
    } else if (moveId == MOVE_FREEZE_DRY && t1 == TYPE_WATER) {
        e1 = 4; // 2x Super Effective
    } else if (atkAbil == ABIL_SCRAPPY && (moveType == TYPE_NORMAL || moveType == TYPE_FIGHTING) && t1 == TYPE_GHOST) {
        e1 = 3; // Neutral
    } else if (atkAbil == ABIL_CORROSION && moveType == TYPE_POISON && t1 == TYPE_STEEL) {
        e1 = 3; // Neutral
    } else {
        e1 = B2_GetTypeEffectiveness(moveType, t1);
    }

    if (mono) return e1;

    if (grounded && moveType == TYPE_GROUND && t2 == TYPE_FLYING) {
        e2 = 3;
    } else if (moveId == MOVE_FREEZE_DRY && t2 == TYPE_WATER) {
        e2 = 4;
    } else if (atkAbil == ABIL_SCRAPPY && (moveType == TYPE_NORMAL || moveType == TYPE_FIGHTING) && t2 == TYPE_GHOST) {
        e2 = 3;
    } else if (atkAbil == ABIL_CORROSION && moveType == TYPE_POISON && t2 == TYPE_STEEL) {
        e2 = 3;
    } else {
        e2 = B2_GetTypeEffectiveness(moveType, t2);
    }

    return B2_GetTypeEffectivenessMult(e1, e2);
}

// Shared move-flag immunity helper (used by both AI and Battle Info HUD)
__attribute__((noinline))
int ai_is_sound_or_bulletproof_blocked(uint32_t moveId, uint32_t abil) {
    if (abil == ABIL_SOUNDPROOF && B2_PML_MoveGetFlag(moveId, 8) != 0) return 1;
    if (abil == ABIL_BULLETPROOF && move_in_table(kBulletproofMoves, sizeof(kBulletproofMoves)/2, moveId)) return 1;
    if (abil == ABIL_WIND_RIDER && move_in_table(kWindMoves, sizeof(kWindMoves)/2, moveId)) return 1;
    return 0;
}

// Check if defender's ability grants immunity to (moveType, moveId)
static int is_immune_by_ability(uint32_t moveType, uint32_t moveId, void* defMon) {
    int32_t abil = B2_GetBattleMonStat(defMon, 0x11);

    if (moveType == TYPE_FIRE) {
        if (abil == ABIL_FLASH_FIRE || abil == ABIL_WELL_BAKED_BODY) return 1;
    } else if (moveType == TYPE_ELECTRIC) {
        if (abil == ABIL_VOLT_ABSORB || abil == ABIL_LIGHTNINGROD || abil == ABIL_MOTOR_DRIVE) return 1;
    } else if (moveType == TYPE_WATER) {
        if (abil == ABIL_WATER_ABSORB || abil == ABIL_STORM_DRAIN || abil == ABIL_DRY_SKIN) return 1;
    } else if (moveType == TYPE_GRASS) {
        if (abil == ABIL_SAP_SIPPER) return 1;
    } else if (moveType == TYPE_GROUND) {
        if (abil == ABIL_EARTH_EATER) return 1;
        if (abil == ABIL_LEVITATE || abil == ABIL_EELEVATE)
            return !bai_ground_hits_air(moveId, B2_GetBattleMonHeldItem(defMon) & 0xffffu, bai_gravity());
    }

    return moveId && ai_is_sound_or_bulletproof_blocked(moveId, (uint32_t)abil);
}

// Shared helper for variable-BP moves (Electro Ball, Gyro Ball, Rage Fist, weight moves)
__attribute__((noinline))
static uint32_t resolve_variable_bp(void* sf, void* atk, void* def, uint32_t moveId, uint32_t bp) {
    if (moveId == 486u /* Electro Ball */ || moveId == 360u /* Gyro Ball */) {
        int32_t sA = B2_CalculateSpeed(sf, atk, 0);
        int32_t sD = B2_CalculateSpeed(sf, def, 0);
        if (moveId == 486u) {
            if (sD <= 0) sD = 1;
            return (sA >= sD * 4) ? 150u : (sA >= sD * 3) ? 120u : (sA >= sD * 2) ? 80u : (sA >= sD) ? 60u : 40u;
        }
        if (sA <= 0) sA = 1;
        return (sD >= sA * 6) ? 150u : (sD >= sA * 4) ? 100u : (sD >= sA * 3) ? 75u : (sD >= sA * 2) ? 50u : 25u;
    }
    if (moveId == 889u /* Rage Fist */) {
        int32_t r = B2_GetHPRatio(atk);
        if (r <= 0x23668) return bp << 2;
        if (r <= 0x42000) return bp + (bp << 1);
        return (r < 0x64000) ? (bp << 1) : bp;
    }
    if (bp <= 1u && (moveId == 67u || moveId == 447u || moveId == 484u || moveId == 535u)) return 60u;
    return bp;
}

// Use the same prerequisite as each move handler for active battlers.
static int attack_unavailable(void* atk, void* def, uint32_t move) {
    if (move == 252u /* Fake Out */) return B2_GetAdditionalConditionFlag(atk, 0);
    if (move == 660u /* First Impression */) return B2_GetTurnsOnField(atk) > 0;
    return move == MOVE_DREAM_EATER && !B2_CheckCondition(def, BAI_SLEEP);
}

// Returns fixed-point Q12 power scale (0x1000 = 1.0x) for special damage-scaling moves
static uint32_t get_move_power_scale(void* sf, void* atk, void* def, uint32_t moveId, uint32_t useRandomRoll) {
    // Flail / Reversal: scale based on attacker HP ratio (Q12 * 100; 100% = 0x64000)
    if (moveId == MOVE_FLAIL || moveId == MOVE_REVERSAL) {
        int32_t ratio = B2_GetHPRatio(atk);
        if (ratio >= 0x44C00) return 0x1000;      // >= 68.75%: 20 BP (1x)
        if (ratio >= 0x23668) return 0x2000;      // >= 35.4%:  40 BP (2x)
        if (ratio >= 0x14D34) return 0x4000;      // >= 20.8%:  80 BP (4x)
        if (ratio >= 0x0A6CC) return 0x5000;      // >= 10.4%: 100 BP (5x)
        if (ratio >= 0x042CC) return 0x7800;      // >=  4.1%: 150 BP (7.5x)
        return 0xA000;                            // <   4.1%: 200 BP (10x)
    }

    // Eruption / Water Spout: scale linearly with attacker HP ratio
    if (moveId == MOVE_ERUPTION || moveId == MOVE_WATER_SPOUT) {
        return bai_hp_power_scale(B2_GetHPRatio(atk));
    }

    // Note: Electro Ball (486), Gyro Ball (360), and Rage Fist (889) resolve variable BP
    // natively inside B2_ServerEvent_CalcDamage; resolve_variable_bp() is used for bench switch scoring.

    // Venoshock: 2x if target poisoned
    if (moveId == MOVE_VENOSHOCK) {
        return B2_CheckCondition(def, 5) ? 0x2000 : 0x1000;
    }

    // Hex: 2x if target has any major status
    if (moveId == MOVE_HEX) {
        return (B2_GetBattleMonStatus(def) != 0) ? 0x2000 : 0x1000;
    }

    // Facade excludes sleep and freeze.
    if (moveId == MOVE_FACADE) {
        uint32_t status = B2_GetBattleMonStatus(atk);
        return (status == BAI_PARALYSIS || status == BAI_BURN || status == BAI_POISON) ? 0x2000 : 0x1000;
    }

    // Dream Eater requires sleep but never receives Wake-Up Slap's bonus.
    if (moveId == MOVE_DREAM_EATER) return B2_CheckCondition(def, 2) ? 0x1000 : 0;
    if (moveId == MOVE_WAKE_UP_SLAP) {
        return B2_CheckCondition(def, 2) ? 0x2000 : 0x1000;
    }

    // Brine: 2x if target <= 50% HP
    if (moveId == MOVE_BRINE) {
        return (B2_GetHPRatio(def) <= 0x32000) ? 0x2000 : 0x1000;
    }

    // Acrobatics: 2x if no held item or Flying Gem
    if (moveId == MOVE_ACROBATICS) {
        uint32_t item = B2_GetBattleMonHeldItem(atk);
        return (item == 0 || item == ITEM_FLYING_GEM) ? 0x2000 : 0x1000;
    }

    // Knock Off: 1.5x if target holds a removable item
    if (moveId == MOVE_KNOCK_OFF) {
        if (B2_GetBattleMonHeldItem(def) != 0) {
            uint8_t atkID = *((uint8_t*)atk + 0x19);
            uint8_t defID = *((uint8_t*)def + 0x19);
            if (B2_IsItemUnremovable(sf, atkID, defID) == 0) {
                return 0x1800; // 1.5x
            }
        }
        return 0x1000;
    }

    // Retaliate: 2x if an ally fainted last turn
    if (moveId == MOVE_RETALIATE) {
        uint8_t atkID = *((uint8_t*)atk + 0x19);
        return is_ally_fainted_last_turn(sf, atkID) ? 0x2000 : 0x1000;
    }

    // Weather Ball: 2x in weather
    if (moveId == MOVE_WEATHER_BALL) {
        return (B2_ServerEvent_GetWeather(sf) > 0) ? 0x2000 : 0x1000;
    }

    // SolarBeam / Solar Blade: 0x1000 in sun or with Power Herb, else treat as 0 (2-turn risk)
    if (moveId == MOVE_SOLARBEAM || moveId == MOVE_SOLAR_BLADE) {
        if (B2_ServerEvent_GetWeather(sf) == 1) return 0x1000;
        uint32_t item = B2_GetBattleMonHeldItem(atk);
        if (item == ITEM_POWER_HERB) return 0x1000;
        // Sun-related abilities do not remove a charge turn on their own.
        return 0;
    }

    // Electro Shot: 1-turn in rain or with Power Herb
    if (moveId == MOVE_ELECTRO_SHOT) {
        if (B2_ServerEvent_GetWeather(sf) == 2) return 0x1000;
        uint32_t item = B2_GetBattleMonHeldItem(atk);
        return (item == ITEM_POWER_HERB) ? 0x1000 : 0;
    }

    // Other 2-turn charge moves (Skull Bash, Sky Attack, Meteor Beam)
    if (moveId == MOVE_SKULL_BASH || moveId == MOVE_SKY_ATTACK || moveId == MOVE_METEOR_BEAM) {
        uint32_t item = B2_GetBattleMonHeldItem(atk);
        if (item == ITEM_POWER_HERB) return 0x1000;
        if (useRandomRoll == 0u) return 0x0800; // Deterministic amortized 2-turn value
        return (B2_BattleRandRange(0, 100) < 60) ? 0x1000 : 0;
    }

    // 2-hit moves (incl. Gear Grind 544, Double Iron Bash 742, Dragon Darts 751)
    static const uint16_t kTwoHit[] = {
        MOVE_DOUBLE_KICK, MOVE_TWINEEDLE, MOVE_BONEMERANG, MOVE_DOUBLE_HIT,
        MOVE_DUAL_CHOP, MOVE_DUAL_WINGBEAT, 544u, 742u, 751u,
    };
    if (move_in_table(kTwoHit, sizeof(kTwoHit)/2, moveId)) {
        return 0x2000; // 2x
    }

    // 3-hit moves (Triple Kick, Triple Axel, Surging Strikes 818)
    if (moveId == MOVE_TRIPLE_KICK || moveId == MOVE_TRIPLE_AXEL || moveId == 818u) {
        return 0x3000; // 3x
    }

    // 2-5 multi-hit moves (Skill Link = 5x, else expected ~3x)
    static const uint16_t kMultiHit[] = {
        MOVE_DOUBLESLAP, MOVE_COMET_PUNCH, MOVE_PIN_MISSILE, MOVE_SPIKE_CANNON,
        MOVE_BARRAGE, MOVE_FURY_SWIPES, MOVE_BONE_RUSH, MOVE_BULLET_SEED,
        MOVE_ICICLE_SPEAR, MOVE_ROCK_BLAST, MOVE_TAIL_SLAP, MOVE_SCALE_SHOT,
    };
    if (move_in_table(kMultiHit, sizeof(kMultiHit)/2, moveId)) {
        int32_t abil = B2_GetBattleMonStat(atk, 0x11);
        return (abil == ABIL_SKILL_LINK) ? 0x5000 : 0x3000;
    }

    // Payback / Avalanche / Revenge: 2x if slower
    if (moveId == MOVE_PAYBACK || moveId == MOVE_AVALANCHE || moveId == MOVE_REVENGE) {
        int32_t sAtk = B2_CalculateSpeed(sf, atk, 0);
        int32_t sDef = B2_CalculateSpeed(sf, def, 0);
        return (sAtk < sDef) ? 0x2000 : 0x1000;
    }

    // Stomping Tantrum / Temper Flare: 2x if previous move failed (turn flag 6)
    if (moveId == MOVE_STOMPING_TANTRUM || moveId == MOVE_TEMPER_FLARE) {
        return B2_GetTurnFlag(atk, 6) ? 0x2000 : 0x1000;
    }

    // Stored Power / Power Trip: 20 BP + 20 BP per positive stat stage
    if (moveId == MOVE_STORED_POWER || moveId == MOVE_POWER_TRIP) {
        int32_t boosts = 0;
        for (uint32_t s = 1; s < 8; s++) {
            int32_t stg = B2_GetBattleMonStat(atk, s) - 6;
            if (stg > 0) boosts += stg;
        }
        return (boosts > 0) ? (uint32_t)((boosts + 1) << 12) : 0x1000;
    }

    // Hyper Beam / Giga Impact: penalize recharge slightly (0 if used last turn)
    if (moveId == MOVE_HYPER_BEAM || moveId == MOVE_GIGA_IMPACT) {
        if (B2_GetPreviousMoveUsed(atk) == moveId) {
            return B2_GetTurnFlag(atk, 6) ? 0x1000 : 0;
        }
    }

    return 0x1000;
}

// ============================================================================
// HOOK 1 (OV 167 @ 0x021AB954): AICalcDamage
// ============================================================================
__attribute__((used, section(".text.ai_entry")))
uint32_t Hook_AI_CalcDamage(void* sf, uint32_t atkID, uint32_t defID, uint32_t moveId,
                            uint32_t applyTypeEff, uint32_t useRandomRoll) {
    if (moveId == 0) return 0;

    void* pokeCon = *(void**)((uint8_t*)sf + 8);
    void* atk = B2_GetPokeParam(pokeCon, atkID);
    void* def = B2_GetPokeParam(pokeCon, defID);
    int32_t atkAbil = B2_GetBattleMonStat(atk, 0x11);
    int moldBreaker = has_mold_breaker(atk);

    // This flag belongs to the current field stint. Bench candidates get a
    // fresh opening turn, so do not put this check in the shared BP scaler.
    if (attack_unavailable(atk, def, moveId)) return 0;

    // Fixed-damage moves
    if (moveId == MOVE_NIGHT_SHADE || moveId == MOVE_SEISMIC_TOSS || moveId == MOVE_PSYWAVE) {
        if (applyTypeEff != 0u) {
            uint32_t immType = (moveId == MOVE_NIGHT_SHADE) ? TYPE_NORMAL
                             : (moveId == MOVE_PSYWAVE)     ? TYPE_DARK : TYPE_GHOST;
            if (B2_DoesMonHaveType(def, immType) && !(immType == TYPE_GHOST && atkAbil == ABIL_SCRAPPY)) return 0;
        }
        return (uint32_t)*((uint8_t*)atk + 0x18); // attacker level
    }
    if (moveId == MOVE_SUPER_FANG) {
        if (applyTypeEff != 0u && B2_DoesMonHaveType(def, TYPE_GHOST) && atkAbil != ABIL_SCRAPPY) return 0;
        int32_t dmg = (*(int16_t*)((uint8_t*)def + 0x10)) >> 1;
        return (dmg > 0) ? (uint32_t)dmg : 1u;
    }

    // Nature Power -> resolve to terrain move
    if (moveId == MOVE_NATURE_POWER) {
        uint32_t terr = B2_GetBattleTerrain(sf);
        if (terr >= 5 && terr <= 13) {
            moveId = kNaturePowerTerrainMoves[terr - 5];
        } else {
            moveId = 161; // Tri Attack
        }
    }

    if (!B2_PML_MoveIsDamaging(moveId)) return 0;

    // Increment simulation counter at ServerFlow + 0x774
    uint32_t* simCnt = (uint32_t*)((uint8_t*)sf + 0x774);
    (*simCnt)++;

    if (B2_IsIllusionEnabled(def)) {
        void* mainMod = *(void**)((uint8_t*)sf + 4);
        def = B2_GetIllusionDisguise(mainMod, pokeCon, def);
    }

    // Use BB2's own GetMoveTypeEff (handles Fairy, Freeze-Dry, Scrappy, etc.!) unless caller disabled type eff
    uint32_t typeEff = (applyTypeEff != 0u) ? B2_GetMoveTypeEff(sf, atkID, defID, moveId) : 3u;
    uint32_t powerScale = get_move_power_scale(sf, atk, def, moveId, useRandomRoll);

    // MoveParam buffer (0x30 bytes is plenty; vanilla allocates 0x14..0x28)
    uint8_t moveParam[0x30];
    B2_ServerEvent_GetMoveParam(sf, moveId, atk, moveParam);

    // Struggle is typeless
    if (moveId == MOVE_STRUGGLE) {
        moveParam[6] = TYPE_NULL;
        typeEff = 3;
    }

    // Weather Ball dynamic type
    uint32_t proxyMove = 0;
    if (moveId == MOVE_WEATHER_BALL) {
        uint32_t w = B2_ServerEvent_GetWeather(sf);
        if (w == 1)      { moveParam[6] = TYPE_FIRE;  proxyMove = 53;  } // Flamethrower
        else if (w == 2) { moveParam[6] = TYPE_WATER; proxyMove = 57;  } // Surf
        else if (w == 3) { moveParam[6] = TYPE_ICE;   proxyMove = 58;  } // Ice Beam
        else if (w == 4) { moveParam[6] = TYPE_ROCK;  proxyMove = 157; } // Rock Slide
    }

    // Natural Gift dynamic type & power
    if (moveId == MOVE_NATURAL_GIFT) {
        uint32_t item = B2_GetBattleMonHeldItem(atk) & 0xFFFF;
        if (B2_PML_ItemIsBerry(item)) {
            uint32_t ngType = B2_ItemGetParam(item, 0x0C) & 0xFF;
            uint32_t ngPow  = B2_ItemGetParam(item, 0x0B);
            moveParam[6] = (uint8_t)ngType;
            if (applyTypeEff != 0u) {
                typeEff = calc_type_eff_vs_mon(ngType, moveId, (uint32_t)atkAbil, B2_GetPokeType(def), bai_gravity());
            }
            if (ngPow == 90)       powerScale = 0x1200; // 90/80
            else if (ngPow == 100) powerScale = 0x1400; // 100/80
        } else {
            powerScale = 0;
        }
    }

    // Techno Blast dynamic drive type
    if (moveId == MOVE_TECHNO_BLAST) {
        uint32_t item = B2_GetBattleMonHeldItem(atk);
        if (item == ITEM_CHILL_DRIVE)      { moveParam[6] = TYPE_ICE;      proxyMove = 58; }
        else if (item == ITEM_DOUSE_DRIVE) { moveParam[6] = TYPE_WATER;    proxyMove = 57; }
        else if (item == ITEM_BURN_DRIVE)  { moveParam[6] = TYPE_FIRE;     proxyMove = 53; }
        else if (item == ITEM_SHOCK_DRIVE) { moveParam[6] = TYPE_ELECTRIC; proxyMove = 85; }
    }

    if (proxyMove != 0 && applyTypeEff != 0u) {
        typeEff = B2_GetMoveTypeEff(sf, atkID, defID, proxyMove);
    }

    if (bai_balloon_blocks(moveParam[6], moveId, B2_GetBattleMonHeldItem(def) & 0xFFFFu) && !bai_gravity())
        powerScale = 0;

    // Ability immunities (unless Mold Breaker / Teravolt / Turboblaze)
    if (!moldBreaker && powerScale != 0) {
        if (is_immune_by_ability((uint32_t)moveParam[6], moveId, def)) {
            powerScale = 0;
        }
    }

    // Guaranteed-crit moves (unless target has Battle/Shell Armor or Lucky Chant)
    uint32_t isCrit = 0;
    if (move_in_table(kAlwaysCritMoves, sizeof(kAlwaysCritMoves)/2, moveId)) {
        int32_t defAbil = B2_GetBattleMonStat(def, 0x11);
        uint32_t defSide = B2_GetSideFromMonID(defID);
        int blocked = (!moldBreaker && (defAbil == ABIL_BATTLE_ARMOR || defAbil == ABIL_SHELL_ARMOR))
                      || (B2_CheckSideCondition(sf, defSide, 5) != 0);
        if (!blocked) {
            isCrit = 1;
        }
    }

    // Multi-hit moves into intact Disguise/Ice Face: first hit is absorbed; remaining hits land (+ Disguise 1/8 chip in AL[4])
    powerScale = bai_multihit_scale_vs_disguise(
        powerScale, B2_PML_MoveGetParam(moveId, 8u),
        B2_AL4_CheckDisguiseIceFace(def, moveId) != 0u, moldBreaker);

    uint16_t dmg = 0;
    uint32_t fixedRoll = (useRandomRoll == 0) ? 1u : 0u;
    B2_ServerEvent_CalcDamage(sf, atk, def, moveParam, typeEff, powerScale, isCrit, fixedRoll, &dmg);

    (*simCnt)--;

    // Pursuit: occasionally factor in 2x switch-out damage if it would KO (only on live randomized queries)
    if (moveId == MOVE_PURSUIT && useRandomRoll != 0u) {
        int16_t defHP = *(int16_t*)((uint8_t*)def + 0x10);
        if ((int32_t)(dmg << 1) >= (int32_t)defHP && B2_BattleRandRange(1, 100) > 59) {
            dmg = (uint16_t)(dmg << 1);
        }
    }

    return (uint32_t)dmg;
}

// ============================================================================
// HOOK 2 (OV 167 @ 0x021B5C4C): PickBestMonToSwitchInto
// Scores every bench candidate's best damaging move against the player's active mon
// (accounting for STAB, Technician, -ate abilities, Weather Ball, Natural Gift,
// Techno Blast, Freeze-Dry, Scrappy, Corrosion, Mold Breaker, immunity abilities,
// and smart Illusion disguise selection).
// ============================================================================

static uint32_t adjust_switch_move_power(void* btlClient, void* candMon, void* enemyMon,
                                         uint32_t moveId, uint32_t bpFixed, uint32_t moveType,
                                         uint32_t eff, int moldBreaker) {
    void* btlServer = *(void**)(*(uint8_t**)btlClient + 8);
    void* sf = B2_Server_GetServerFlow(btlServer);
    int32_t candAbil = B2_GetBattleMonStat(candMon, 0x11);
    int32_t enemyAbil = B2_GetBattleMonStat(enemyMon, 0x11);

    // Move-specific power scaling (pure 32-bit math: bpFixed>>12 is <= 16000, scale <= 0xA000)
    uint32_t scale = get_move_power_scale(sf, candMon, enemyMon, moveId, 0u);
    if (scale == 0) return 0;
    uint32_t val = (bpFixed >> 12) * scale;

    // Guaranteed-crit bonus
    if (move_in_table(kAlwaysCritMoves, sizeof(kAlwaysCritMoves)/2, moveId)) {
        uint32_t enemySide = B2_GetSideFromMonID(B2_GetMonID(enemyMon));
        if ((moldBreaker || (enemyAbil != ABIL_BATTLE_ARMOR && enemyAbil != ABIL_SHELL_ARMOR)) &&
            B2_CheckSideCondition(sf, enemySide, 5) == 0) {
            val = (candAbil == ABIL_SNIPER) ? (val * 3) : (val * 2);
        }
    }

    // Technician (1.5x for BP <= 60)
    if (candAbil == ABIL_TECHNICIAN && B2_PML_MoveGetBasePower(moveId) <= 60) {
        val += (val >> 1);
    }

    // STAB (1.5x)
    if (B2_DoesMonHaveType(candMon, moveType)) {
        val += (val >> 1);
    }

    // Tinted Lens (2x on resisted hits)
    if (candAbil == ABIL_TINTED_LENS && eff <= 2 && eff > 0) {
        val <<= 1;
    }

    // Defender resistance/weakness abilities (unless Mold Breaker)
    if (!moldBreaker) {
        if (enemyAbil == ABIL_HEATPROOF && moveType == TYPE_FIRE) {
            val >>= 1;
        } else if (enemyAbil == ABIL_THICK_FAT && (moveType == TYPE_FIRE || moveType == TYPE_ICE)) {
            val >>= 1;
        } else if (enemyAbil == ABIL_PURIFYING_SALT && moveType == TYPE_GHOST) {
            val >>= 1;
        } else if ((enemyAbil == ABIL_DRY_SKIN || enemyAbil == ABIL_FLUFFY) && moveType == TYPE_FIRE) {
            val <<= 1;
        }
    }

    return val;
}

static int ai_opp_move_is_known(void* sf, void* opp, uint32_t slot, uint32_t mid);

static uint32_t converted_type(uint32_t type, uint32_t ability) {
    if (ability == ABIL_NORMALIZE) return TYPE_NORMAL;
    if (type != TYPE_NORMAL) return type;
    if (ability == ABIL_GALVANIZE) return TYPE_ELECTRIC;
    if (ability == ABIL_REFRIGERATE) return TYPE_ICE;
    if (ability == ABIL_AERILATE) return TYPE_FLYING;
    if (ability == ABIL_PIXILATE) return TYPE_FAIRY;
    return type;
}

static uint32_t incoming_type(uint32_t type, uint32_t move, void* enemy, void* candidate,
                              uint32_t types, uint32_t item, int gravity) {
    if ((!gravity && bai_balloon_blocks(type, move, item)) ||
        (!has_mold_breaker(enemy) && is_immune_by_ability(type, move, candidate))) return 0;
    return calc_type_eff_vs_mon(type, move, B2_GetBattleMonStat(enemy, 0x11), types,
                                bai_ground_hits_air(move, item, gravity));
}

/* Do not run active-battler damage events against a bench ID. Prefer actual
 * known attack types to a guess from typing. A known immunity is evidence. */
static uint32_t incoming_effectiveness(void* sf, void* enemy, void* candidate,
                                       uint32_t types, uint32_t item, int gravity) {
    uint32_t count = B2_GetBattleMonMoveCount(enemy);
    uint32_t ability = B2_GetBattleMonStat(enemy, 0x11);
    uint32_t worst = 0;
    int known = 0;
    for (uint32_t i = 0; i < count; ++i) {
        uint32_t move = B2_MoveGetID(enemy, i);
        if (!ai_opp_move_is_known(sf, enemy, i, move) || !B2_PML_MoveIsDamaging(move)) continue;
        if (attack_unavailable(enemy, candidate, move)) continue;
        known = 1;
        uint32_t type = converted_type(B2_PML_MoveGetType(move), ability);
        if (move == MOVE_WEATHER_BALL) {
            static const uint8_t weatherTypes[] = {TYPE_NORMAL, TYPE_FIRE, TYPE_WATER, TYPE_ICE, TYPE_ROCK};
            uint32_t weather = B2_ServerEvent_GetWeather(sf);
            if (weather < 5) type = weatherTypes[weather];
        }
        uint32_t eff = incoming_type(type, move, enemy, candidate, types, item, gravity);
        if (eff > worst) worst = eff;
    }
    if (known) return worst;
    uint32_t pair = B2_GetPokeType(enemy);
    uint32_t first = incoming_type(B2_PokeTypePair_GetType1(pair), 0, enemy, candidate,
                                   types, item, gravity);
    if (B2_PokeTypePair_IsMonotype(pair)) return first;
    uint32_t second = incoming_type(B2_PokeTypePair_GetType2(pair), 0, enemy, candidate,
                                   types, item, gravity);
    return first > second ? first : second;
}

static uint16_t score_candidate_mon(void* btlClient, void* candMon, void* enemyMon, uint32_t enemyTypePair) {
    if (B2_IsFainted(candMon)) return 0;
    uint32_t moveCount = B2_GetBattleMonMoveCount(candMon);
    if (moveCount == 0) return 0;

    void* btlServer = *(void**)(*(uint8_t**)btlClient + 8);
    void* sf = B2_Server_GetServerFlow(btlServer);
    int32_t candAbil = B2_GetBattleMonStat(candMon, 0x11);
    int moldBreaker = has_mold_breaker(candMon);
    uint32_t candTypePair = B2_GetPokeType(candMon);
    uint32_t enemyItem = B2_GetBattleMonHeldItem(enemyMon) & 0xFFFFu;
    uint32_t candItem = B2_GetBattleMonHeldItem(candMon) & 0xFFFFu;

    int32_t curHP = (int32_t)*(int16_t*)((uint8_t*)candMon + 0x10);
    int32_t maxHP = (int32_t)*(int16_t*)((uint8_t*)candMon + 0x0E);
    if (maxHP <= 0) maxHP = 1;
    uint32_t mySide = B2_GetSideFromMonID(B2_GetMonID(candMon));
    uint32_t rockEff = 0u;
    if (B2_CheckSideCondition(sf, mySide, 8u /* STEALTH_ROCK */) != 0u)
        rockEff = calc_type_eff_vs_mon(TYPE_ROCK, 0u, 0u, candTypePair, 0);
    uint32_t spLayers = B2_GetSideConditionCount(sf, mySide, 6u /* SPIKES */);
    uint32_t t1 = B2_PokeTypePair_GetType1(candTypePair);
    uint32_t t2 = B2_PokeTypePair_GetType2(candTypePair);
    int gravity = bai_gravity();
    int grounded = bai_grounded(candItem, gravity, t1 == TYPE_FLYING || t2 == TYPE_FLYING ||
                                candAbil == ABIL_LEVITATE || candAbil == ABIL_EELEVATE);
    int32_t hazDmg = bai_hazard_damage(maxHP, rockEff, spLayers, grounded,
                                       candItem == 814u /* Boots */ || candAbil == 98 /* Magic Guard */);
    if (hazDmg >= curHP) return 1u;

    uint16_t bestScore = 0;

    for (uint32_t m = 0; m < moveCount; m++) {
        if (B2_GetMovePP(candMon, m) == 0) continue;
        uint32_t moveId = B2_MoveGetID(candMon, m);
        if (!B2_PML_MoveIsDamaging(moveId)) continue;
        if (moveId == MOVE_SELFDESTRUCT || moveId == MOVE_EXPLOSION) continue;

        if (moveId == MOVE_NATURE_POWER) {
            uint32_t terr = B2_GetBattleTerrain(sf);
            moveId = (terr >= 5 && terr <= 13) ? kNaturePowerTerrainMoves[terr - 5] : 161u;
        }

        uint32_t origType = B2_PML_MoveGetType(moveId);
        uint32_t moveType = converted_type(origType, candAbil);
        uint32_t bp = resolve_variable_bp(sf, candMon, enemyMon, moveId, B2_PML_MoveGetBasePower(moveId));

        if (origType == TYPE_NORMAL && moveType != origType) bp = B2_fixed_round(bp, 0x1333);

        // Dynamic move types
        if (moveId == MOVE_WEATHER_BALL) {
            // get_move_power_scale applies the weather boost once, after effectiveness.
            uint32_t w = B2_ServerEvent_GetWeather(sf);
            if (w == 1)      moveType = TYPE_FIRE;
            else if (w == 2) moveType = TYPE_WATER;
            else if (w == 3) moveType = TYPE_ICE;
            else if (w == 4) moveType = TYPE_ROCK;
        } else if (moveId == MOVE_NATURAL_GIFT) {
            uint32_t item = B2_GetBattleMonHeldItem(candMon) & 0xFFFF;
            if (B2_PML_ItemIsBerry(item)) {
                moveType = B2_ItemGetParam(item, 0x0C) & 0xFF;
                bp = B2_ItemGetParam(item, 0x0B);
            } else {
                bp = 0;
            }
        } else if (moveId == MOVE_TECHNO_BLAST) {
            int16_t item = *(int16_t*)((uint8_t*)candMon + 0x12);
            if (item == ITEM_CHILL_DRIVE)      moveType = TYPE_ICE;
            else if (item == ITEM_DOUSE_DRIVE) moveType = TYPE_WATER;
            else if (item == ITEM_BURN_DRIVE)  moveType = TYPE_FIRE;
            else if (item == ITEM_SHOCK_DRIVE) moveType = TYPE_ELECTRIC;
        }

        if (bp == 0) continue;

        // Reflect alternative-stat scaling for Body Press (776, candDef) & Foul Play (492, enemyAtk)
        if (moveId == 776u || moveId == 492u) {
            int32_t refStat = (moveId == 776u) ? B2_GetBattleMonStat(candMon, 9) : B2_GetBattleMonStat(enemyMon, 8);
            int32_t myAtk   = B2_GetBattleMonStat(candMon, 8);
            if (refStat * 2 >= myAtk * 3)     bp = (bp * 3u) >> 1;
            else if (refStat > myAtk)         bp = (bp * 5u) >> 2;
            else if (refStat * 3 < myAtk * 2) bp = (bp * 3u) >> 2;
        }

        uint32_t eff = calc_type_eff_vs_mon(moveType, moveId, (uint32_t)candAbil, enemyTypePair,
                                            bai_ground_hits_air(moveId, enemyItem, gravity));
        if (eff == 0 || (!gravity && bai_balloon_blocks(moveType, moveId, enemyItem))) continue;

        if (!moldBreaker && is_immune_by_ability(moveType, moveId, enemyMon)) {
            continue;
        }

        // Convert eff (1..5) to Q16 multiplier: 0.25x, 0.5x, 1x, 2x, 4x
        uint32_t bpFixed;
        if (eff == 1)      bpFixed = bp << 14;
        else if (eff == 2) bpFixed = bp << 15;
        else if (eff == 3) bpFixed = bp << 16;
        else if (eff == 4) bpFixed = bp << 17;
        else               bpFixed = bp << 18;

        uint32_t adj = adjust_switch_move_power(btlClient, candMon, enemyMon, moveId, bpFixed, moveType, eff, moldBreaker);
        uint16_t score = (uint16_t)(adj >> 16);
        if (score > bestScore) bestScore = score;
    }

    uint32_t worstIn = incoming_effectiveness(sf, enemyMon, candMon, candTypePair, candItem, gravity);
    return bai_rank_after_hazards(bestScore, curHP, maxHP, hazDmg, worstIn);
}

static void sort_candidates_desc(uint8_t* candidates, uint16_t* scores, uint32_t count) {
    for (uint32_t i = 0; i < count; i++) {
        for (uint32_t j = i + 1; j < count; j++) {
            if (scores[j] > scores[i]) {
                uint16_t ts = scores[i]; scores[i] = scores[j]; scores[j] = ts;
                uint8_t tc = candidates[i]; candidates[i] = candidates[j]; candidates[j] = tc;
            }
        }
    }
}

__attribute__((used, section(".text.ai_entry")))
uint32_t Hook_AI_PickBestMonToSwitchInto(void* btlClient, uint8_t* candidates, uint32_t count, void* enemyMon) {
    if (count == 0) return 0;
    if (count > 6) count = 6;

    uint32_t enemyTypePair = B2_GetPokeType(enemyMon);
    void* party = B2_BtlClient_GetParty(btlClient);

    uint8_t orderCopy[6];
    uint16_t scores[6], original[6];

    for (uint32_t i = 0; i < count; i++) {
        orderCopy[i] = candidates[i];
        void* mon = B2_GetBattleMonFromParty(party, candidates[i]);
        original[i] = scores[i] = score_candidate_mon(btlClient, mon, enemyMon, enemyTypePair);
    }

    // Pass 1: find true best candidate for Illusion disguise tracking
    sort_candidates_desc(orderCopy, scores, count);
    if (count > 1) {
        void* topMon = B2_GetBattleMonFromParty(party, orderCopy[0]);
        if (B2_GetBattleMonStat(topMon, 0x11) == ABIL_ILLUSION) {
            g_IllusionDisguiseIdx = orderCopy[1];
        } else {
            g_IllusionDisguiseIdx = orderCopy[0];
        }
    } else {
        g_IllusionDisguiseIdx = orderCopy[0];
    }

    uint8_t trueTop = orderCopy[0];

    // Pass 2: score candidates with slight Illusion randomization
    for (uint32_t i = 0; i < count; i++) {
        void* mon = B2_GetBattleMonFromParty(party, candidates[i]);
        uint16_t sc = original[i];
        if (sc >= 2u && B2_GetBattleMonStat(mon, 0x11) == ABIL_ILLUSION) {
            if (candidates[i] == trueTop) {
                if (B2_BattleRandom(100) > 50) {
                    sc >>= 1;
                    if (sc < 2u) sc = 2u; // Never demote a survivor into lethal-hazard tier (1)
                }
            } else if (sc >= 80 && B2_BattleRandom(100) > 50) {
                sc <<= 1;
            }
        }
        scores[i] = sc;
    }

    sort_candidates_desc(candidates, scores, count);
    return count;
}

// ============================================================================
// HOOK 3 (OV 167 @ 0x0219D604): InitIllusionDisguise
// Disguises AI Illusion Pokémon using g_IllusionDisguiseIdx when valid.
// ============================================================================
__attribute__((used, section(".text.ai_entry")))
void Hook_AI_InitIllusionDisguise(void* mainMod, void* party, uint32_t clientId) {
    uint8_t partyCount = *((uint8_t*)party + 0x18);
    int32_t lastAlive = (int32_t)partyCount - 1;
    while (lastAlive > 0) {
        void* mon = ((void**)party)[lastAlive];
        if (B2_CanPokemonBattle(mon)) break;
        lastAlive--;
    }

    uint32_t activeSlots = B2_BtlSetup_GetBattleStyle(mainMod);
    if (activeSlots != 3) {
        activeSlots = B2_MainMod_GetActiveSlots(mainMod, clientId);
    }

    for (int32_t i = (int32_t)activeSlots; i < (int32_t)partyCount; i++) {
        void* mon = ((void**)party)[i];
        if (B2_GetBattleMonStat(mon, 0x11) == ABIL_ILLUSION) {
            if (lastAlive > i) {
                uint32_t idx = g_IllusionDisguiseIdx;
                if (idx >= partyCount || idx == (uint32_t)i || !B2_CanPokemonBattle(((void**)party)[idx])) {
                    idx = (uint32_t)lastAlive;
                }
                void* targetMon = ((void**)party)[idx];
                B2_SetIllusionDisguise(mon, B2_GetSrcData(targetMon));
            } else {
                void* curSrc = B2_GetIllusionSrcData(mon);
                void* mainRef = *(void**)((uint8_t*)mainMod + 0x2BC);
                if (curSrc != mainRef) {
                    B2_ClearIllusion(mon);
                }
            }
        }
    }

    for (uint32_t i = 0; i < (uint32_t)partyCount; i++) {
        B2_IsIllusionEnabled(((void**)party)[i]);
    }
}

// ============================================================================
// HOOK 4 (OV 167 @ 0x021B51AC): ShouldSwitchIfChoicedIntoIneffectiveMove
// Upgrades vanilla switch check to handle BOTH Choice/Encore-locked mons AND
// non-locked mons that are walled by the opponent (Advanced Enemy Switch AI).
// ============================================================================

static int is_pivot_move(uint32_t moveId) {
    return (moveId == MOVE_U_TURN || moveId == MOVE_VOLT_SWITCH ||
            moveId == MOVE_FLIP_TURN || moveId == MOVE_PARTING_SHOT ||
            moveId == MOVE_BATON_PASS);
}

static uint32_t should_switch_non_choiced(void* btlClient, void* selfMon, void* enemyMon) {
    void* btlServer = *(void**)(*(uint8_t**)btlClient + 8);
    void* sf = B2_Server_GetServerFlow(btlServer);

    uint8_t selfID = *((uint8_t*)selfMon + 0x19);
    uint32_t pos = B2_GetMonPos(sf, selfID);
    uint8_t oppIDs[6];
    uint32_t oppCount = B2_ExpandOpponents(sf, (int32_t)(pos | 0x100u), oppIDs);

    // Turns on field stored at BattleMon + 0x146
    int16_t turnsOut = B2_GetTurnsOnField(selfMon);

    // Don't hard-switch if we already have a usable pivot move (PP > 0, and non-immune if damaging)
    uint32_t moveCnt = B2_GetBattleMonMoveCount(selfMon);
    uint32_t myID0 = B2_GetMonID(selfMon);
    uint32_t enemyID0 = B2_GetMonID(enemyMon);
    for (uint32_t i = 0; i < moveCnt; i++) {
        uint32_t pp = B2_GetMovePP(selfMon, i);
        uint32_t pmid = B2_MoveGetID(selfMon, i);
        if (!is_pivot_move(pmid) || !pp || B2_Unselectable(btlClient, selfMon, pmid, 0)) continue;
        if (pmid == MOVE_PARTING_SHOT && !has_mold_breaker(selfMon) &&
            !B2_CheckCondition(enemyMon, 0x10)) {
            uint32_t ability = B2_GetBattleMonStat(enemyMon, 0x11);
            if (ability == 283u || ai_is_sound_or_bulletproof_blocked(pmid, ability)) continue;
        }
        uint32_t dmg = (pmid == MOVE_BATON_PASS || pmid == MOVE_PARTING_SHOT)
                           ? 0u
                           : Hook_AI_CalcDamage(sf, myID0, enemyID0, pmid, 1, 0);
        if (bai_usable_pivot_blocks_hard_switch(
                1, pp, pmid == MOVE_BATON_PASS || pmid == MOVE_PARTING_SHOT, dmg)) {
            return 0;
        }
    }

    uint32_t wantSwitch = 0;
    for (uint32_t o = 0; o < oppCount; o++) {
        void* opp = B2_GetBattleMon(sf, oppIDs[o]);
        int16_t oppCurHP = *(int16_t*)((uint8_t*)opp + 0x10);
        int16_t oppMaxHP = *(int16_t*)((uint8_t*)opp + 0x0E);
        uint32_t myID = B2_GetMonID(selfMon);
        uint32_t oppID = B2_GetMonID(opp);

        uint32_t maxDmg = 0;
        for (uint32_t m = 0; m < moveCnt; m++) {
            if (B2_GetMovePP(selfMon, m) == 0) continue;
            uint32_t mid = B2_MoveGetID(selfMon, m);
            if (B2_Unselectable(btlClient, selfMon, mid, 0)) continue;
            uint32_t dmg = Hook_AI_CalcDamage(sf, myID, oppID, mid, 1, 0);
            if ((int32_t)(dmg << 1) >= (int32_t)oppCurHP) return 0; // Can 2HKO -> stay in!
            if (dmg > maxDmg) maxDmg = dmg;
        }

        int tier = bai_walled_switch_tier(maxDmg, oppMaxHP);
        if (tier == BAI_WALL_STAY) return 0;
        if (bai_walled_switch_roll_ok(tier, turnsOut, (int)B2_BattleRandRange(1, 100))) {
            wantSwitch = 1;
        }
    }

    if (!wantSwitch) return 0;
    return (B2_CheckIfMonToSwitchToWithSE(btlClient, enemyMon, 2) != 0) ? 1u : 0u;
}

__attribute__((used, section(".text.ai_entry")))
uint32_t Hook_AI_ShouldSwitchIfChoiced(void* btlClient, void* selfMon, void* enemyMon) {
    uint32_t lockedMove = 0;

    if (B2_CheckCondition(selfMon, 0x1B)) {
        lockedMove = B2_Condition_GetParam(B2_GetConditionData(selfMon, 0x1B));
    } else if (B2_CheckCondition(selfMon, 0x17)) {
        lockedMove = B2_Condition_GetParam(B2_GetConditionData(selfMon, 0x17));
    } else {
        // Not choice/encore-locked -> run Advanced Enemy Switch AI
        return should_switch_non_choiced(btlClient, selfMon, enemyMon);
    }

    if (lockedMove == 0) return 0;

    // Tormented or Disabled on locked move -> switch!
    if (B2_CheckCondition(selfMon, 0x0C)) return 1;
    if (B2_CheckCondition(selfMon, 0x0D)) {
        uint32_t disMove = B2_Condition_GetParam(B2_GetConditionData(selfMon, 0x0D));
        if (disMove == lockedMove) return 1;
    }

    // 0 PP or Status move locked -> switch!
    uint32_t slot = B2_FindMoveSlot(selfMon, lockedMove);
    if (B2_GetMovePP(selfMon, slot) == 0) return 1;
    if (!B2_PML_MoveIsDamaging(lockedMove)) return 1;

    void* btlServer = *(void**)(*(uint8_t**)btlClient + 8);
    void* sf = B2_Server_GetServerFlow(btlServer);
    uint32_t myID = B2_GetMonID(selfMon);
    uint32_t oppID = B2_GetMonID(enemyMon);
    uint32_t dmg = Hook_AI_CalcDamage(sf, myID, oppID, lockedMove, 1, 0);
    int16_t oppCurHP = *(int16_t*)((uint8_t*)enemyMon + 0x10);
    int16_t oppMaxHP = *(int16_t*)((uint8_t*)enemyMon + 0x0E);
    int desire = bai_choiced_switch_desire(dmg, oppCurHP, oppMaxHP);
    if (desire == BAI_SWITCH_STAY) return 0;
    if (desire == BAI_SWITCH_IF_REPLACEMENT) {
        return (B2_CheckIfMonToSwitchToWithSE(btlClient, enemyMon, 1) != 0) ? 1u : 0u;
    }
    if (desire == BAI_SWITCH_ROLL_75) {
        if (B2_CheckIfMonToSwitchToWithSE(btlClient, enemyMon, 2) != 0) {
            return (B2_BattleRandRange(1, 100) > 24) ? 1u : 0u;
        }
        return 0;
    }
    if (desire == BAI_SWITCH_ROLL_60) {
        if (B2_CheckIfMonToSwitchToWithSE(btlClient, enemyMon, 4) != 0) {
            return (B2_BattleRandRange(1, 100) > 39) ? 1u : 0u;
        }
    }
    return 0;
}

// ============================================================================
// HOOK 5 (OV 170 @ 0x02181920): GuessAbility
// Returns the opponent's actual ability unless suppressed by Gastro Acid.
// ============================================================================
__attribute__((used, section(".text.ai_entry")))
int32_t Hook_AI_GuessAbility(void* ai, uint32_t targetArg, uint32_t monID) {
    (void)targetArg;
    void* mon = B2_AIGetPokeParam(ai, monID);
    if (B2_CheckCondition(mon, 0x10)) return 0; // Gastro Acid / suppressed
    return B2_GetBattleMonStat(mon, 0x11);
}

// ============================================================================
// HOOKS 6-14 (OV 170 Opcode Table @ 0x02181CB4):
// Boundless Battle AI VM opcode handlers (native script opcodes)
// ============================================================================

static int32_t adjust_speed_for_setup_move(uint32_t moveId, int32_t speed) {
    return bai_adjust_speed_for_setup(bai_setup_speed_boost_kind(moveId), speed);
}

extern uint32_t bb2_get_difficulty_mode(void);

/* Easy: revealed IDs only. Normal: revealed + hidden STAB. Challenge: full set. Always skip 0 PP.
 * Exact move IDs are stored so Transform/Mimic/Sketch never invent knowledge from slot churn. */
__attribute__((noinline))
static int ai_opp_move_is_known(void* sf, void* opp, uint32_t slot, uint32_t mid) {
    uint32_t pp = B2_GetMovePP(opp, slot);
    uint32_t diff = bb2_get_difficulty_mode();
    uint32_t id = B2_GetMonID(opp);
    if (id >= 12u) id -= 12u;
    if (id >= 12u) id = 0u;
    int revealed = bai_reveal_observe(ai_reveal_state(), (uintptr_t)sf, id,
                                      (uint16_t)B2_GetPreviousMoveUsed(opp), (uint16_t)mid);
    int stab = (B2_DoesMonHaveType(opp, B2_PML_MoveGetParam(mid, 0u)) != 0u);
    return bai_move_is_known(diff, pp, revealed, stab);
}

// Helper: classify mon as Physical (1) or Special (2) attacker using only known moves (falls back to Atk vs SpA)
static uint32_t classify_attacker_category(void* sf, void* mon) {
    uint32_t cnt = B2_GetBattleMonMoveCount(mon);
    uint32_t catFound = 0;
    for (uint32_t i = 0; i < cnt; i++) {
        uint32_t mid = B2_MoveGetID(mon, i);
        if (!ai_opp_move_is_known(sf, mon, i, mid)) continue;
        uint32_t cat = B2_PML_MoveGetParam(mid, 2); // 0=Status, 1=Phys, 2=Spec
        if (cat == 0) continue;
        if (catFound == 0) {
            catFound = cat;
        } else if (catFound != cat) {
            goto fallback_stats;
        }
    }
    if (catFound != 0) return catFound;

fallback_stats:
    return (B2_GetBattleMonStat(mon, 8) >= B2_GetBattleMonStat(mon, 10)) ? 1u : 2u;
}

// op 44 (0x2C): AIIfTypeEffectiveness (with temporary item event attachment)
__attribute__((used, section(".text.ai_entry")))
uint32_t Hook_AI_Op44_IfTypeEff(void* vm, uint8_t* ai) {
    int32_t cmpEff = (int32_t)B2_VM_Read32(vm);
    int32_t jumpOff = (int32_t)B2_VM_Read32(vm);

    void* sf  = *(void**)(ai + 0xB4);
    void* atk = *(void**)(ai + 0xBC);
    void* def = *(void**)(ai + 0xC0);
    uint16_t moveId = *(uint16_t*)(ai + 2);

    uint32_t atkID = B2_GetMonID(atk);
    uint32_t defID = B2_GetMonID(def);
    uint32_t statC = (uint32_t)B2_GetBattleMonStat(atk, 0x0C);

    B2_MoveEvent_AddItem(atk, moveId, statC);
    int32_t eff = (int32_t)B2_GetMoveTypeEff(sf, atkID, defID, moveId);
    B2_MoveEvent_RemoveItem(atk, moveId);

    B2_AIConditionalJump(vm, 2 /* EQ */, eff, cmpEff, jumpOff);
    return *(uint32_t*)(ai + 0xC4);
}

// op 46 (0x2E): Jump if any active opponent outspeeds user and can KO target
__attribute__((used, section(".text.ai_entry")))
uint32_t Hook_AI_Op46_OppOutspeedsAndKOs(void* vm, uint8_t* ai) {
    uint32_t targetArg = B2_VM_Read32(vm);
    uint32_t targetMonID = B2_AIGetTargetMonID(ai, targetArg);
    void* targetMon = B2_AIGetPokeParam(ai, targetMonID);
    int32_t jumpOff = (int32_t)B2_VM_Read32(vm);

    void* sf = *(void**)(ai + 0xB4);
    void* atk = *(void**)(ai + 0xBC);
    uint8_t tMonByte = *((uint8_t*)targetMon + 0x19);
    uint32_t pos = B2_GetMonPos(sf, tMonByte);
    uint8_t oppIDs[6];
    uint32_t oppCount = B2_ExpandOpponents(sf, (int32_t)(pos | 0x100u), oppIDs);

    int32_t targetHP = B2_GetBattleMonStat(targetMon, 0x0D);
    int32_t mySpeed = B2_CalculateSpeed(sf, atk, 1);
    uint32_t selected = *(uint16_t*)(ai + 2);
    int ownPriority = selected ? (int)B2_MovePriority(sf, selected, atk) : 7;
    uint32_t ability = B2_CheckCondition(targetMon, 0x10) ? 0 : B2_GetBattleMonStat(targetMon, 0x11);

    for (uint32_t i = 0; i < oppCount; i++) {
        void* opp = B2_GetBattleMon(sf, oppIDs[i]);
        uint32_t moveCnt = B2_GetBattleMonMoveCount(opp);
        int32_t oppSpeed = B2_CalculateSpeed(sf, opp, 1);
        uint32_t oppID = B2_GetMonID(opp);
        uint32_t tgtID = B2_GetMonID(targetMon);

        for (uint32_t m = 0; m < moveCnt; m++) {
            uint32_t mid = B2_MoveGetID(opp, m);
            if (!ai_opp_move_is_known(sf, opp, m, mid)) continue;
            if (!B2_PML_MoveIsDamaging(mid)) continue;
            int priority = (int)B2_MovePriority(sf, mid, opp);
            if (bai_priority_blocked(priority - 7, ability) && !has_mold_breaker(opp)) continue;
            // This turn's native speeds already include Trick Room.
            if (bai_moves_first(priority - ownPriority, oppSpeed, mySpeed, 0)) {
                int32_t dmg = (int32_t)Hook_AI_CalcDamage(sf, oppID, tgtID, mid, 1, 0);
                if (B2_AIConditionalJump(vm, 6 /* LE */, targetHP, dmg, jumpOff) != 0) {
                    return *(uint32_t*)(ai + 0xC4);
                }
            }
        }
    }
    return *(uint32_t*)(ai + 0xC4);
}

// op 66 (0x42): Jump if target has NO move dealing >= 1/4 of user's Max HP
__attribute__((used, section(".text.ai_entry")))
uint32_t Hook_AI_Op66_TargetWeakDmg(void* vm, uint8_t* ai) {
    void* sf  = *(void**)(ai + 0xB4);
    void* atk = *(void**)(ai + 0xBC);
    void* def = *(void**)(ai + 0xC0);

    uint32_t moveCnt = B2_GetBattleMonMoveCount(def);
    int32_t quarterHP = B2_DivideMaxHPZeroCheck(atk, 4);
    int32_t jumpOff = (int32_t)B2_VM_Read32(vm);

    uint32_t defID = B2_GetMonID(def);
    uint32_t atkID = B2_GetMonID(atk);

    for (uint32_t m = 0; m < moveCnt; m++) {
        uint32_t mid = B2_MoveGetID(def, m);
        if (!ai_opp_move_is_known(sf, def, m, mid)) continue;
        int32_t dmg = (int32_t)Hook_AI_CalcDamage(sf, defID, atkID, mid, 1, 0);
        if (dmg >= quarterHP) {
            return *(uint32_t*)(ai + 0xC4);
        }
    }

    B2_AIConditionalJump(vm, 6 /* LE */, 1, 1, jumpOff);
    return *(uint32_t*)(ai + 0xC4);
}

// op 68 (0x44): Jump if user is asleep and will remain asleep next turn
__attribute__((used, section(".text.ai_entry")))
uint32_t Hook_AI_Op68_SleepTurnsRemain(void* vm, uint8_t* ai) {
    void* atk = *(void**)(ai + 0xBC);
    int32_t jumpOff = (int32_t)B2_VM_Read32(vm);

    if (B2_CheckCondition(atk, 2)) {
        int32_t curTurns = (int32_t)B2_ConditionElapsed(atk, 2) + 1;
        int32_t maxTurns = (int32_t)B2_ConditionTurns(B2_GetConditionData(atk, 2));
        B2_AIConditionalJump(vm, 0 /* LT */, curTurns, maxTurns, jumpOff);
    }
    return *(uint32_t*)(ai + 0xC4);
}

// op 89 (0x59): Jump if ALL active opponents have speed >= user's speed
__attribute__((used, section(".text.ai_entry")))
uint32_t Hook_AI_Op89_AllOppsFasterOrTied(void* vm, uint8_t* ai) {
    int32_t jumpOff = (int32_t)B2_VM_Read32(vm);
    void* sf  = *(void**)(ai + 0xB4);
    void* atk = *(void**)(ai + 0xBC);

    uint8_t atkByte = *((uint8_t*)atk + 0x19);
    uint32_t pos = B2_GetMonPos(sf, atkByte);
    uint8_t oppIDs[6];
    uint32_t oppCount = B2_ExpandOpponents(sf, (int32_t)(pos | 0x100u), oppIDs);

    int32_t mySpeed = B2_CalculateSpeed(sf, atk, 1);
    for (uint32_t i = 0; i < oppCount; i++) {
        void* opp = B2_GetBattleMon(sf, oppIDs[i]);
        int32_t oppSpeed = B2_CalculateSpeed(sf, opp, 1);
        if (oppSpeed < mySpeed) {
            return *(uint32_t*)(ai + 0xC4);
        }
    }

    B2_AIConditionalJump(vm, 0 /* LT */, 1, 2, jumpOff);
    return *(uint32_t*)(ai + 0xC4);
}

// op 94 (0x5E): Store target's dominant attacking category (1=Phys, 2=Spec) in ai->result
__attribute__((used, section(".text.ai_entry")))
uint32_t Hook_AI_Op94_TargetAttackerCat(void* vm, uint8_t* ai) {
    (void)vm;
    void* sf  = *(void**)(ai + 0xB4);
    void* def = *(void**)(ai + 0xC0);
    *(uint32_t*)(ai + 0x38) = classify_attacker_category(sf, def);
    return *(uint32_t*)(ai + 0xC4);
}

// op 96 (0x60): Jump if AI's selected move KOs target (atk -> def vs defHP)
__attribute__((used, section(".text.ai_entry")))
uint32_t Hook_AI_Op96_MoveKOsCheck(void* vm, uint8_t* ai) {
    int32_t jumpOff = (int32_t)B2_VM_Read32(vm);
    void* sf  = *(void**)(ai + 0xB4);
    void* atk = *(void**)(ai + 0xBC);
    void* def = *(void**)(ai + 0xC0);
    uint16_t moveId = *(uint16_t*)(ai + 2);

    uint32_t atkID = B2_GetMonID(atk);
    uint32_t defID = B2_GetMonID(def);
    int32_t dmg = (int32_t)Hook_AI_CalcDamage(sf, atkID, defID, moveId, 1, 0);
    int32_t defHP = B2_GetBattleMonStat(def, 0x0D);

    B2_AIConditionalJump(vm, 6 /* LE */, defHP, dmg, jumpOff);
    return *(uint32_t*)(ai + 0xC4);
}

// op 100 (0x64): Jump if NO active opponent has a move dealing >= 1/3 of user's Max HP
__attribute__((used, section(".text.ai_entry")))
uint32_t Hook_AI_Op100_NoOppDealsThirdHP(void* vm, uint8_t* ai) {
    void* sf  = *(void**)(ai + 0xB4);
    void* atk = *(void**)(ai + 0xBC);

    uint8_t atkByte = *((uint8_t*)atk + 0x19);
    uint32_t pos = B2_GetMonPos(sf, atkByte);
    uint8_t oppIDs[6];
    uint32_t oppCount = B2_ExpandOpponents(sf, (int32_t)(pos | 0x100u), oppIDs);
    int32_t jumpOff = (int32_t)B2_VM_Read32(vm);

    int32_t thirdHP = B2_DivideMaxHPZeroCheck(atk, 3);
    uint32_t atkID = B2_GetMonID(atk);

    for (uint32_t i = 0; i < oppCount; i++) {
        void* opp = B2_GetBattleMon(sf, oppIDs[i]);
        uint32_t moveCnt = B2_GetBattleMonMoveCount(opp);
        uint32_t oppID = B2_GetMonID(opp);
        for (uint32_t m = 0; m < moveCnt; m++) {
            uint32_t mid = B2_MoveGetID(opp, m);
            if (!ai_opp_move_is_known(sf, opp, m, mid)) continue;
            int32_t dmg = (int32_t)Hook_AI_CalcDamage(sf, oppID, atkID, mid, 1, 0);
            if (dmg >= thirdHP) {
                return *(uint32_t*)(ai + 0xC4);
            }
        }
    }

    B2_AIConditionalJump(vm, 6 /* LE */, 1, 1, jumpOff);
    return *(uint32_t*)(ai + 0xC4);
}

/* OV167 IsFieldEffectActive loads sField at 0x021D5A7C. TurnCheck reads
 * conditions at +0x28 and elapsed turns at +0x48, both indexed by effect. */
static int room_after_setup(uint32_t move) {
    const uint32_t *field = (const uint32_t*)0x021DD8E8u;
    int active = ((fn_u32_u32)0x021D5A75u)(1u);
    return bai_next_room(active, B2_ConditionTurns(field[0x28 / 4 + 1]),
                         field[0x48 / 4 + 1], move);
}

// op 105: one setup turn, then a projected priority-zero follow-up.
__attribute__((used, section(".text.ai_entry")))
uint32_t Hook_AI_Op105_OppKOsOr2HKOs(void* vm, uint8_t* ai) {
    int32_t jumpOff = (int32_t)B2_VM_Read32(vm);
    void* sf  = *(void**)(ai + 0xB4);
    void* atk = *(void**)(ai + 0xBC);
    uint16_t curMove = *(uint16_t*)(ai + 2);

    uint8_t atkByte = *((uint8_t*)atk + 0x19);
    uint32_t pos = B2_GetMonPos(sf, atkByte);
    uint8_t oppIDs[6];
    uint32_t oppCount = B2_ExpandOpponents(sf, (int32_t)(pos | 0x100u), oppIDs);

    int32_t myHP = B2_GetBattleMonStat(atk, 0x0D);
    // Flag zero requests uninverted speed. Apply the boost before Trick Room.
    int32_t myAdjSpeed = adjust_speed_for_setup_move(curMove, B2_CalculateSpeed(sf, atk, 0));
    int room = room_after_setup(curMove);
    int status = !B2_PML_MoveIsDamaging(curMove);
    uint32_t ability = B2_CheckCondition(atk, 0x10) ? 0 : B2_GetBattleMonStat(atk, 0x11);
    uint32_t atkID = B2_GetMonID(atk);

    for (uint32_t i = 0; i < oppCount; i++) {
        void* opp = B2_GetBattleMon(sf, oppIDs[i]);
        uint32_t moveCnt = B2_GetBattleMonMoveCount(opp);
        int32_t oppSpeed = B2_CalculateSpeed(sf, opp, 0);
        uint32_t oppID = B2_GetMonID(opp);
        int32_t hits[3] = {0, 0, 0};
        for (uint32_t m = 0; m < moveCnt; m++) {
            uint32_t mid = B2_MoveGetID(opp, m);
            if (!ai_opp_move_is_known(sf, opp, m, mid) || !B2_PML_MoveIsDamaging(mid)) continue;
            // Native event includes ability modifiers. Priority zero is encoded as 7.
            int priority = (int)B2_MovePriority(sf, mid, opp) - 7;
            if (bai_priority_blocked(priority, ability) && !has_mold_breaker(opp)) continue;
            int first = bai_moves_first(priority, oppSpeed, myAdjSpeed, room);
            int32_t damage = (int32_t)Hook_AI_CalcDamage(sf, oppID, atkID, mid, 1, 0);
            bai_setup_hits(hits, damage, mid, status, first, B2_GetMovePP(opp, m));
            int32_t dmg = hits[2];
            if (B2_AIConditionalJump(vm, 6 /* LE */, myHP, dmg, jumpOff) != 0) {
                return *(uint32_t*)(ai + 0xC4);
            }
        }
    }
    return *(uint32_t*)(ai + 0xC4);
}

static int is_powder_move(uint32_t moveId) {
    return (moveId == 77  /* PoisonPowder */ ||
            moveId == 78  /* Stun Spore */   ||
            moveId == 79  /* Sleep Powder */ ||
            moveId == 147 /* Spore */        ||
            moveId == 178 /* Cotton Spore */ ||
            moveId == 600 /* Powder */       ||
            moveId == 750 /* Magic Powder */);
}

static int is_opponent_targeting_move(uint32_t moveId) {
    // a/0/2/1 byte 20 via PML_MoveGetParam(moveId, 27):
    // 0=OtherSelect, 3=EnemySelect, 4=OtherAll, 5=EnemyAll, 9=EnemyRandom, 13=OtherSelectAny
    // Excludes Self (7), Ally (1,2,6), All/Haze (8), Field (10), EnemySide/Hazards (11), FriendSide (12)
    uint32_t tgt = B2_PML_MoveGetParam(moveId, 27);
    return (tgt == 0 || tgt == 3 || tgt == 4 || tgt == 5 || tgt == 9 || tgt == 13);
}

/* Restrict the new status penalty to a single opposing target. Another
 * target may still be vulnerable to a spread move. Allies have separate scripts. */
static int status_wasted(void* atk, void* def, uint32_t move, uint32_t atkAbility, uint32_t defAbility) {
    if (B2_PML_MoveGetParam(move, 1) != 1u || B2_PML_MoveGetParam(move, 27) != 0u) return 0;
    uint32_t condition = B2_PML_MoveGetParam(move, 11);
    if (condition != BAI_PARALYSIS && condition != BAI_SLEEP && condition != BAI_BURN &&
        condition != BAI_POISON && condition != BAI_CONFUSION && condition != BAI_YAWN &&
        condition != BAI_SEED) return 0;
    uint32_t pair = B2_GetPokeType(def);
    uint32_t types = (1u << B2_PokeTypePair_GetType1(pair)) | (1u << B2_PokeTypePair_GetType2(pair));
    if (B2_CheckCondition(atk, 0x10)) atkAbility = 0;
    if (has_mold_breaker(atk) || B2_CheckCondition(def, 0x10)) defAbility = 0;
    return bai_status_fails(move, condition, types, B2_GetBattleMonStatus(def),
                            B2_CheckCondition(def, condition), atkAbility, defAbility);
}

// op 81 (0x51): IfTargetIsAlly — runs as the entry instruction of Basic AI (a/1/6/9[0] @ 0x0000).
// When evaluating an opponent-targeting move in Basic AI (ai[0x45] == 0), penalize moves
// that are absorbed or nullified by the defender's ability / powder immunity — covering BOTH
// damaging AND status moves (e.g. Stun Spore / Sleep Powder / Leech Seed / Strength Sap vs Sap Sipper,
// Thunder Wave / Eerie Impulse vs Lightning Rod / Volt Absorb / Motor Drive,
// Will-O-Wisp vs Flash Fire / Well-Baked Body, Soak vs Water Absorb / Storm Drain / Dry Skin,
// Ground vs Earth Eater, Wind vs Wind Rider, Sound vs Soundproof, Status vs Good as Gold,
// Priority vs Dazzling / Queenly Majesty / Armor Tail, Powder vs Grass / Overcoat / Safety Goggles).
__attribute__((used, section(".text.ai_entry")))
uint32_t Hook_AI_Op81_IfTargetIsAlly(void* vm, uint8_t* ai) {
    int32_t jumpOff = (int32_t)B2_VM_Read32(vm);
    uint32_t atkSide = (uint32_t)(ai[0x94] & 1u);
    uint32_t defSide = (uint32_t)(ai[0x95] & 1u);

    if (ai[0x45] == 0) {
        void* atk = *(void**)(ai + 0xBC);
        void* def = *(void**)(ai + 0xC0);
        uint32_t moveId = (uint32_t)(*(uint16_t*)(ai + 2));
        uint32_t slot = (uint32_t)ai[1];

        int blocked = 0;
        int effect = bai_side_effect(moveId);
        if (atk && effect >= 0 && slot < 4) {
            void* sf = *(void**)(ai + 0xB4);
            // Side screens protect the user. Hazards go on the opposing side.
            uint32_t side = atkSide ^ (effect >= 6);
            blocked = bai_side_full(effect, B2_GetSideConditionCount(sf, side, effect));
        } else if (atk && def && atkSide != defSide && moveId && slot < 4 &&
                   is_opponent_targeting_move(moveId)) {
            int isDamaging = (B2_PML_MoveIsDamaging(moveId) != 0);
            uint32_t moveType = B2_PML_MoveGetType(moveId);
            int32_t atkAbil = B2_GetBattleMonStat(atk, 0x11);

            if (isDamaging) {
                moveType = converted_type(moveType, atkAbil);
                if (moveId == MOVE_WEATHER_BALL) {
                    uint32_t w = B2_BattleField_GetWeather();
                    if (w == 1)      moveType = TYPE_FIRE;
                    else if (w == 2) moveType = TYPE_WATER;
                    else if (w == 3) moveType = TYPE_ICE;
                    else if (w == 4) moveType = TYPE_ROCK;
                }
            }

            int powder = is_powder_move(moveId);
            int32_t defAbil = B2_GetBattleMonStat(def, 0x11);
            int goggles = powder && (B2_DoesMonHaveType(def, TYPE_GRASS) ||
                                     (B2_GetBattleMonHeldItem(def) & 0xFFFFu) == ITEM_SAFETY_GOGGLES);
            if (moveType == TYPE_GROUND && (defAbil == ABIL_LEVITATE || defAbil == ABIL_EELEVATE) &&
                bai_ground_hits_air(moveId, B2_GetBattleMonHeldItem(def) & 0xffffu, bai_gravity()))
                defAbil = 0;
            blocked = attack_unavailable(atk, def, moveId) ||
                      (!isDamaging && status_wasted(atk, def, moveId, atkAbil, defAbil)) ||
                      bai_status_or_damage_blocked(
                moveType, isDamaging, powder,
                (int8_t)B2_PML_MoveGetParam(moveId, 6) > 0,
                (uint32_t)defAbil, goggles, has_mold_breaker(atk),
                B2_CheckCondition(def, 0x10) != 0,
                ai_is_sound_or_bulletproof_blocked(moveId, (uint32_t)defAbil));
        }
        if (blocked) {
            int32_t* scorePtr = (int32_t*)(ai + 4 + slot * 4);
            *scorePtr = bai_apply_immunity_score_penalty(*scorePtr, 1);
        }
    }

    B2_AIConditionalJump(vm, 2 /* EQ */, (int32_t)atkSide, (int32_t)defSide, jumpOff);
    return *(uint32_t*)(ai + 0xC4);
}
