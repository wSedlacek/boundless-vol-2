/* BW2/Boundless v1.1.0 ABI bindings. All addresses refer to native functions. */
#include "redux_abilities.h"
#define FN(type, address) ((type)(uintptr_t)(address))

static void native_types(void *mon, uint32_t result[2]) {
    uint32_t pair = FN(uint32_t (*)(void *), 0x021BAFFDu)(mon);
    result[0] = FN(uint32_t (*)(uint32_t), 0x021CE53Du)(pair);
    result[1] = FN(uint32_t (*)(uint32_t), 0x021CE545u)(pair);
}

static void native_restore_item(void *battle, uint32_t owner, uint32_t item) {
    uint8_t *effect = FN(void *(*)(void *, uint32_t, uint32_t), 0x021AC3E5u)(battle, 0x20u, owner);
    if (!effect) return;
    *(uint16_t *)(effect + 4) = (uint16_t)item;
    effect[6] = (uint8_t)owner;
    effect[7] = 1u; /* Consume the recovery record, preventing repeated restoration. */
    FN(void (*)(void *, void *), 0x021AC409u)(battle, effect);
}

const ReduxAbilityEngine redux_ability_engine = {
    FN(uint32_t (*)(uint32_t), 0x021BCF71u),
    FN(void (*)(uint32_t, uint32_t), 0x021BCF19u),
    FN(uint32_t (*)(uint32_t, uint32_t), 0x021BCED1u),
    FN(void *(*)(void *, uint32_t), 0x021AB835u),
    FN(uint32_t (*)(void *, uint32_t), 0x021BB1B5u),
    native_types,
    FN(uint32_t (*)(uint32_t), 0x0202186Du),
    FN(uint32_t (*)(void *), 0x021BB341u),
    FN(uint32_t (*)(void *), 0x021BBF41u),
    native_restore_item,
    FN(uint32_t (*)(uint32_t), 0x02026BF5u),
    FN(uint32_t (*)(void *, void *, void *, void *), 0x01FFFAF1u),
};

typedef struct { uint32_t event; uintptr_t callback; } NativeAbilityEvent;
_Static_assert(sizeof(NativeAbilityEvent) == 8, "BW2 event table ABI requires 8-byte entries");
#define CALLBACK(fn) ((uintptr_t)(fn))
#define TABLE_ACCESSOR(name, ...) \
    static const NativeAbilityEvent name##_table[] = { __VA_ARGS__ }; \
    __attribute__((used)) const NativeAbilityEvent *name(uint32_t *count) { \
        *count = sizeof(name##_table) / sizeof(name##_table[0]); \
        return name##_table; \
    }

/* Compose existing native behavior rather than duplicating its implementation. */
TABLE_ACCESSOR(ReduxAbility_HeatproofEvents,
    {0x38u, 0x021C006Du}, {0x6Bu, 0x021C0091u}, /* Heatproof power and burn damage */
    {0x65u, 0x021BED2Du}, {0x67u, 0x021BEEF5u}, /* Water Veil prevention/popup */
    {0x8Au, 0x021BED41u}, {0x55u, 0x021BED41u}, {0x02u, 0x021BED51u})
TABLE_ACCESSOR(ReduxAbility_RivalryEvents,
    {0x38u, CALLBACK(ReduxAbility_Rivalry)})
TABLE_ACCESSOR(ReduxAbility_TruantEvents,
    {0x1Eu, CALLBACK(ReduxAbility_Truant)}, {0x21u, 0x021C05ADu}, {0x02u, 0x021C0601u})
TABLE_ACCESSOR(ReduxAbility_HeavyMetalEvents,
    {0x3Cu, CALLBACK(ReduxAbility_MetalDefense)},
    {0x13u, CALLBACK(ReduxAbility_MetalSpeed)}, {0x7Bu, 0x021C2411u})
TABLE_ACCESSOR(ReduxAbility_LightMetalEvents,
    {0x3Cu, CALLBACK(ReduxAbility_MetalDefense)},
    {0x13u, CALLBACK(ReduxAbility_MetalSpeed)}, {0x7Bu, 0x021C2439u})
TABLE_ACCESSOR(ReduxAbility_PickupEvents,
    {0x77u, 0x021C1401u}, {0x54u, CALLBACK(ReduxAbility_Pickup)})
