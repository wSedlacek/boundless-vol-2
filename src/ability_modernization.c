// Layer 1 Base Enhanced — Deterministic Ability Modernization Hooks (OV 167)
//
// Inspired by Cascade White 2's best deterministic ability improvements, adapted
// cleanly for Boundless Black 2's native 300+ ability table (zero slot overwrites):
//   1. Iron Fist (#89):    1.2x -> 1.3x punch boost (OV167 @ 0x021BE96C)
//   2. Regenerator (#144): 1/3 -> 1/4 max HP on switch-out (OV167 @ 0x021C1DD2)
//   3. Overgrow/Blaze/Torrent/Swarm (#65-68): 1.15x always-on STAB, 1.5x at <=1/3 HP
//   4. Heatproof (#85):    0.5x Fire damage + Burn immunity (reuses native Water Veil handlers)
//   5. Rivalry (#79):      1.25x power when sharing a Type with target (zero gender RNG/penalty)
//   6. Truant (#54):       Allows Status moves on loafing turns (only restricts consecutive attacks)
//   7. Heavy Metal (#134): +25% physical Defense, -20% Speed, + native 2x weight
//   8. Light Metal (#135): +25% Speed, -20% physical Defense, + native 0.5x weight
//   9. Pickup (#53):       Also restores own consumed single-use item on switch-out
//  10. Run Away (#50):     Cannot be trapped (Shadow Tag / Arena Trap / Magnet Pull / Mean Look)
//  11. Harvest (#139):     Also recycles White Herb (214), Mental Herb (219), Power Herb (271)

#include <stdint.h>

typedef uint32_t (*fn_u32_u32)(uint32_t);
typedef uint32_t (*fn_u32_2u32)(uint32_t, uint32_t);
typedef void     (*fn_void_2u32)(uint32_t, uint32_t);
typedef void*    (*fn_ptr_ptr_u32)(void*, uint32_t);
typedef uint32_t (*fn_u32_ptr)(void*);
typedef uint32_t (*fn_u32_ptr_u32)(void*, uint32_t);
typedef void*    (*fn_ptr_ptr_2u32)(void*, uint32_t, uint32_t);
typedef void     (*fn_void_2ptr)(void*, void*);
typedef uint32_t (*fn_u32_4ptr)(void*, void*, void*, void*);

// Verified live BB2 ARM9 & OV 167 addresses
#define B2_PML_MoveIsDamaging       ((fn_u32_u32)0x0202186Du)
#define B2_PML_ItemIsBerry_Harvest  ((fn_u32_u32)0x02026BF5u)

#define B2_OV167_GetBattleMon       ((fn_ptr_ptr_u32)0x021AB835u)
#define B2_OV167_PushWork           ((fn_ptr_ptr_2u32)0x021AC3E5u)
#define B2_OV167_PopWork            ((fn_void_2ptr)0x021AC409u)
#define B2_OV167_GetPokeType        ((fn_u32_ptr)0x021BAFFDu)
#define B2_OV167_GetBattleMonStat   ((fn_u32_ptr_u32)0x021BB1B5u)
#define B2_OV167_GetHeldItem        ((fn_u32_ptr)0x021BB341u)
#define B2_OV167_IsFainted          ((fn_u32_ptr)0x021BB369u)
#define B2_OV167_GetUsedItem        ((fn_u32_ptr)0x021BBF41u)
#define B2_OV167_BtlVar_Rewrite     ((fn_u32_2u32)0x021BCED1u)
#define B2_OV167_BtlVar_Mul         ((fn_void_2u32)0x021BCF19u)
#define B2_OV167_BtlVar_Get         ((fn_u32_u32)0x021BCF71u)
#define B2_OV167_DivideMaxHp        ((fn_u32_ptr_u32)0x021BD375u)
#define B2_OV167_PokeType_Get1      ((fn_u32_u32)0x021CE53Du)
#define B2_OV167_PokeType_Get2      ((fn_u32_u32)0x021CE545u)
#define B2_ITCM_CheckTrapped        ((fn_u32_4ptr)0x01FFFAF1u)

typedef struct {
    uint32_t event;
    uint32_t handler;
} AbilityTriggerEntry;

// ============================================================================
// 1. Overgrow / Blaze / Torrent / Swarm (#65-68): 1.15x always-on, 1.5x pinch
//    Entry hook at OV 167 @ 0x021BE4D4 (CommonLowHPBoostAbility)
// ============================================================================
__attribute__((used))
void Hook_CommonLowHPBoostAbility(void* serverFlow, uint32_t monId, uint32_t typeId) {
    if (monId != B2_OV167_BtlVar_Get(3u)) { // VAR_ATTACKING_MON
        return;
    }
    if (typeId != B2_OV167_BtlVar_Get(0x16u)) { // VAR_MOVE_TYPE
        return;
    }
    void* mon = B2_OV167_GetBattleMon(serverFlow, monId);
    uint32_t hp = B2_OV167_GetBattleMonStat(mon, 0x0Du); // VALUE_CURRENT_HP
    uint32_t third = B2_OV167_DivideMaxHp(mon, 3u);
    B2_OV167_BtlVar_Mul(0x35u, (hp <= third) ? 6144u : 4710u); // 1.5x or 1.15x
}

// ============================================================================
// 2. Heatproof (#85): 0.5x Fire power + full Burn immunity (native Water Veil)
//    AbilityEventAddTable slot @ OV 167 0x021D8134
// ============================================================================
static const AbilityTriggerEntry s_heatproof_tbl[7] = {
    { 0x38u, 0x021C006Du }, // native Heatproof 0.5x Fire move power
    { 0x6Bu, 0x021C0091u }, // native Heatproof 0.5x Burn damage
    { 0x65u, 0x021BED2Du }, // native Water Veil Burn immunity (check fail)
    { 0x67u, 0x021BEEF5u }, // native Water Veil Burn immunity (fail popup)
    { 0x8Au, 0x021BED41u }, // native Water Veil cure existing Burn (act)
    { 0x55u, 0x021BED41u }, // native Water Veil cure existing Burn (switch-in)
    { 0x02u, 0x021BED51u }, // native Water Veil cure existing Burn (abil change)
};

__attribute__((used))
const AbilityTriggerEntry* Hook_EventAddHeatproof(uint32_t* outCount) {
    *outCount = 7u;
    return s_heatproof_tbl;
}

// ============================================================================
// 3. Rivalry (#79): 1.25x move power if attacker & defender share a type
//    AbilityEventAddTable slot @ OV 167 0x021D7FAC
// ============================================================================
static void c_handler_rivalry(void* item, void* serverFlow, uint32_t monId) {
    (void)item;
    if (monId != B2_OV167_BtlVar_Get(3u)) { // VAR_ATTACKING_MON
        return;
    }
    uint32_t defId = B2_OV167_BtlVar_Get(4u); // VAR_DEFENDING_MON
    void* atkMon = B2_OV167_GetBattleMon(serverFlow, monId);
    void* defMon = B2_OV167_GetBattleMon(serverFlow, defId);
    uint32_t tpA = B2_OV167_GetPokeType(atkMon);
    uint32_t tpD = B2_OV167_GetPokeType(defMon);
    uint32_t a1 = B2_OV167_PokeType_Get1(tpA);
    uint32_t a2 = B2_OV167_PokeType_Get2(tpA);
    uint32_t d1 = B2_OV167_PokeType_Get1(tpD);
    uint32_t d2 = B2_OV167_PokeType_Get2(tpD);
    if (a1 == d1 || a1 == d2 || a2 == d1 || a2 == d2) {
        B2_OV167_BtlVar_Mul(0x31u, 5120u); // VAR_MOVE_POWER_RATIO *= 1.25x
    }
}

static const AbilityTriggerEntry s_rivalry_tbl[1] = {
    { 0x38u, (uint32_t)(uintptr_t)c_handler_rivalry },
};

__attribute__((used))
const AbilityTriggerEntry* Hook_EventAddRivalry(uint32_t* outCount) {
    *outCount = 1u;
    return s_rivalry_tbl;
}

// ============================================================================
// 4. Truant (#54): Allows Status moves on loafing turns (attacks still loaf)
//    AbilityEventAddTable slot @ OV 167 0x021D81FC
// ============================================================================
static void c_handler_truant_check(void* item, void* serverFlow, uint32_t monId, uint32_t* work) {
    (void)item;
    (void)serverFlow;
    if (monId != B2_OV167_BtlVar_Get(2u)) { // VAR_MON_ID
        return;
    }
    uint32_t moveId = B2_OV167_BtlVar_Get(0x12u); // VAR_MOVE_ID
    uint32_t isDmg = (moveId != 165u) && (B2_PML_MoveIsDamaging(moveId) != 0u);
    if (work[0] != 0u) {
        if (isDmg) {
            work[1] = B2_OV167_BtlVar_Rewrite(0x22u, 0x13u); // VAR_FAIL_CAUSE = MOVEFAIL_ABILITY
        } else {
            work[1] = 0u;
        }
        work[0] = 0u;
    } else {
        work[1] = 0u;
        if (isDmg) {
            work[0] = 1u;
        }
    }
}

static const AbilityTriggerEntry s_truant_tbl[3] = {
    { 0x1Eu, (uint32_t)(uintptr_t)c_handler_truant_check }, // EVENT_CHECK_MOVE_CANT_USE
    { 0x21u, 0x021C05ADu },                                 // native loafing message popup
    { 0x02u, 0x021C0601u },                                 // native reset work[0] on switch/sleep
};

__attribute__((used))
const AbilityTriggerEntry* Hook_EventAddTruant(uint32_t* outCount) {
    *outCount = 3u;
    return s_truant_tbl;
}

// ============================================================================
// 5. Heavy Metal (#134): +25% Physical Def, -20% Speed, + native 2x weight
//    Light Metal (#135): +25% Speed, -20% Physical Def, + native 0.5x weight
//    AbilityEventAddTable slots @ OV 167 0x021D82CC & 0x021D82D4
// ============================================================================
static void c_handler_heavy_def(void* item, void* sf, uint32_t monId) {
    (void)item; (void)sf;
    if (monId == B2_OV167_BtlVar_Get(4u) && B2_OV167_BtlVar_Get(0x1Au) == 1u) {
        B2_OV167_BtlVar_Mul(0x35u, 5120u); // +25% Physical Defense
    }
}
static void c_handler_heavy_spe(void* item, void* sf, uint32_t monId) {
    (void)item; (void)sf;
    if (monId == B2_OV167_BtlVar_Get(2u)) {
        B2_OV167_BtlVar_Mul(0x35u, 3277u); // -20% Speed
    }
}
static void c_handler_light_def(void* item, void* sf, uint32_t monId) {
    (void)item; (void)sf;
    if (monId == B2_OV167_BtlVar_Get(4u) && B2_OV167_BtlVar_Get(0x1Au) == 1u) {
        B2_OV167_BtlVar_Mul(0x35u, 3277u); // -20% Physical Defense
    }
}
static void c_handler_light_spe(void* item, void* sf, uint32_t monId) {
    (void)item; (void)sf;
    if (monId == B2_OV167_BtlVar_Get(2u)) {
        B2_OV167_BtlVar_Mul(0x35u, 5120u); // +25% Speed
    }
}

static const AbilityTriggerEntry s_heavy_metal_tbl[3] = {
    { 0x3Cu, (uint32_t)(uintptr_t)c_handler_heavy_def }, // EVENT_DEFENDER_GUARD
    { 0x13u, (uint32_t)(uintptr_t)c_handler_heavy_spe }, // EVENT_CALC_SPEED
    { 0x7Bu, 0x021C2411u },                              // native 2x weight
};
static const AbilityTriggerEntry s_light_metal_tbl[3] = {
    { 0x3Cu, (uint32_t)(uintptr_t)c_handler_light_def }, // EVENT_DEFENDER_GUARD
    { 0x13u, (uint32_t)(uintptr_t)c_handler_light_spe }, // EVENT_CALC_SPEED
    { 0x7Bu, 0x021C2439u },                              // native 0.5x weight
};

__attribute__((used))
const AbilityTriggerEntry* Hook_EventAddHeavyMetal(uint32_t* outCount) {
    *outCount = 3u;
    return s_heavy_metal_tbl;
}
__attribute__((used))
const AbilityTriggerEntry* Hook_EventAddLightMetal(uint32_t* outCount) {
    *outCount = 3u;
    return s_light_metal_tbl;
}

// ============================================================================
// 6. Pickup (#53): Keeps native end-of-turn Pickup + restores own consumed item on switch-out
//    AbilityEventAddTable slot @ OV 167 0x021D8274
// ============================================================================
static void c_handler_pickup_switch(void* item, void* serverFlow, uint32_t monId) {
    (void)item;
    if (monId != B2_OV167_BtlVar_Get(2u)) { // VAR_MON_ID
        return;
    }
    void* mon = B2_OV167_GetBattleMon(serverFlow, monId);
    if (B2_OV167_IsFainted(mon) != 0u) {
        return;
    }
    if (B2_OV167_GetHeldItem(mon) != 0u) {
        return;
    }
    uint32_t used = B2_OV167_GetUsedItem(mon);
    if (used == 0u) {
        return;
    }
    uint8_t* p = (uint8_t*)B2_OV167_PushWork(serverFlow, 0x20u, monId); // EFFECT_SET_HELD_ITEM
    *(uint16_t*)(p + 4) = (uint16_t)used;
    *(uint8_t*)(p + 6)  = (uint8_t)monId;
    *(uint8_t*)(p + 7)  = 1u; // fClearConsume = 1
    B2_OV167_PopWork(serverFlow, p);
}

static const AbilityTriggerEntry s_pickup_tbl[2] = {
    { 0x77u, 0x021C1401u },                                  // native end-of-turn Pickup
    { 0x54u, (uint32_t)(uintptr_t)c_handler_pickup_switch }, // EVENT_SWITCH_OUT_END
};

__attribute__((used))
const AbilityTriggerEntry* Hook_EventAddPickup(uint32_t* outCount) {
    *outCount = 2u;
    return s_pickup_tbl;
}

// ============================================================================
// 7. Run Away (#50): Cannot be trapped (BL hook in OV 167 CheckCanSwitchOut @ 0x021B4B06)
// ============================================================================
__attribute__((used))
uint32_t Hook_CheckCanSwitch_RunAway(void* server, void* mon, void* outCause, void* outTrapper) {
    if (B2_OV167_GetBattleMonStat(mon, 0x11u) == 50u) { // VALUE_EFFECTIVE_ABILITY == Run Away
        return 4u; // Free switch-out (same return code as Shed Shell)
    }
    return B2_ITCM_CheckTrapped(server, mon, outCause, outTrapper);
}

// ============================================================================
// 8. Harvest (#139): Also recycles White Herb (214), Mental Herb (219), Power Herb (271)
//    BL hook inside HandlerHarvest @ OV 167 0x021C2382
// ============================================================================
__attribute__((used))
uint32_t Hook_HarvestIsBerryOrHerb(uint32_t itemId) {
    if (itemId == 214u || itemId == 219u || itemId == 271u) {
        return 1u;
    }
    return B2_PML_ItemIsBerry_Harvest(itemId);
}
