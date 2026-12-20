// ============================================================================
// Feature: Reusable Battle Held Items (consume in-battle, keep after battle)
//
// Gen 5 clears consumed held items (Focus Sash, Gems, Berries, Booster Energy,
// Air Balloon, herbs, etc.) from the party after battle. Mid-battle, only the
// BattleMon held slot is cleared — the underlying PokemonParam often still
// holds the item until end-of-battle sync writes 0.
//
// QoL: when an item is consumed onto BattleMon.consumed_item, immediately write
// it back onto the source PokemonParam, and skip permanent clears of held-item
// param 6 during trainer battle-end sync. BattleMon.held stays 0 so the effect
// cannot retrigger in the same battle; the item returns for the next fight.
// ============================================================================

#include "bw2_addrs.h"
#include <stdint.h>

#define BM_OFF_HELD_ITEM     0x12u
#define BM_OFF_CONSUMED_ITEM 0x14u
#define POKEPARA_PARAM_ITEM  6u

void c_hook_consume_item_to_used(void* battle_mon, uint32_t item) {
    uint8_t* bm = (uint8_t*)battle_mon;
    *(uint16_t*)(bm + BM_OFF_CONSUMED_ITEM) = (uint16_t)item;
    *(uint16_t*)(bm + BM_OFF_HELD_ITEM) = 0u;

    void* poke = *(void**)battle_mon;
    if (poke != (void*)0 && item != 0u) {
        B2_PokePara_SetParam(poke, POKEPARA_PARAM_ITEM, item);
    }
}

void c_hook_battle_end_set_item(void* pokepara, uint32_t param, uint32_t value) {
    if (param == POKEPARA_PARAM_ITEM && value == 0u) {
        return;
    }
    B2_PokePara_SetParam(pokepara, param, value);
}
