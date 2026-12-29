/* Vol. II battle rules. Stateless except for the native per-ability Truant work.
 * Event dispatch supplies the ability owner; policies never inspect difficulty.
 */
#include "unwritten_abilities.h"
#define ENGINE unwritten_ability_engine

void Vol2Ability_Pinch(void *battle, uint32_t owner, uint32_t ability_type) {
    if (ENGINE.event_value(RA_ATTACKER) != owner ||
        ENGINE.event_value(RA_MOVE_TYPE) != ability_type) return;
    void *mon = ENGINE.mon(battle, owner);
    uint32_t maximum = ENGINE.stat(mon, RA_MAX_HP);
    if (!maximum) return;
    /* HP is a native 16-bit value, so this comparison cannot overflow. */
    uint32_t in_pinch = ENGINE.stat(mon, RA_HP) * 3u <= maximum;
    ENGINE.scale(RA_STAT_RATIO, in_pinch ? 6144u : 4710u);
}

void Vol2Ability_Rivalry(void *event, void *battle, uint32_t owner) {
    (void)event;
    if (ENGINE.event_value(RA_ATTACKER) != owner) return;
    uint32_t own[2], target[2];
    ENGINE.types(ENGINE.mon(battle, owner), own);
    ENGINE.types(ENGINE.mon(battle, ENGINE.event_value(RA_DEFENDER)), target);
    for (uint32_t i = 0; i != 2; ++i) {
        /* Type 18 is the native empty type; it must never count as shared. */
        if (own[i] >= 18u) continue;
        for (uint32_t j = 0; j != 2; ++j) {
            if (own[i] == target[j]) {
                ENGINE.scale(RA_POWER_RATIO, 5120u);
                return; /* A dual-type match still grants only one boost. */
            }
        }
    }
}

void Vol2Ability_Truant(void *event, void *battle, uint32_t owner, uint32_t *work) {
    (void)event; (void)battle;
    if (ENGINE.event_value(RA_EVENT_MON) != owner) return;
    uint32_t attack = ENGINE.damaging(ENGINE.event_value(RA_MOVE)) != 0;
    uint32_t must_rest = work[0] != 0;
    work[0] = attack && !must_rest;
    /* Native popup/reset handlers own work[1] and switch/sleep cleanup. */
    work[1] = attack && must_rest ? ENGINE.replace(RA_FAILURE, 0x13u) : 0;
}

static uint32_t metal_ability(void *battle, uint32_t owner) {
    return ENGINE.stat(ENGINE.mon(battle, owner), RA_ABILITY);
}

void Vol2Ability_MetalDefense(void *event, void *battle, uint32_t owner) {
    (void)event;
    if (ENGINE.event_value(RA_DEFENDER) != owner || ENGINE.event_value(RA_CATEGORY) != 1u) return;
    uint32_t ability = metal_ability(battle, owner);
    if (ability == RA_HEAVY_METAL || ability == RA_LIGHT_METAL)
        ENGINE.scale(RA_STAT_RATIO, ability == RA_HEAVY_METAL ? 5120u : 3277u);
}

void Vol2Ability_MetalSpeed(void *event, void *battle, uint32_t owner) {
    (void)event;
    if (ENGINE.event_value(RA_EVENT_MON) != owner) return;
    uint32_t ability = metal_ability(battle, owner);
    if (ability == RA_HEAVY_METAL || ability == RA_LIGHT_METAL)
        ENGINE.scale(RA_STAT_RATIO, ability == RA_HEAVY_METAL ? 3277u : 5120u);
}

void Vol2Ability_Pickup(void *event, void *battle, uint32_t owner) {
    (void)event;
    if (ENGINE.event_value(RA_EVENT_MON) != owner) return;
    void *mon = ENGINE.mon(battle, owner);
    if (!ENGINE.stat(mon, RA_HP) || ENGINE.held_item(mon)) return;
    uint32_t item = ENGINE.consumed_item(mon);
    if (item) ENGINE.restore_item(battle, owner, item);
}

uint32_t Vol2Ability_Harvest(uint32_t item) {
    switch (item) {
        case 214u: /* White Herb */
        case 219u: /* Mental Herb */
        case 271u: /* Power Herb */ return 1;
        default: return ENGINE.is_berry(item);
    }
}

uint32_t Vol2Ability_Trapping(void *battle, void *mon, void *cause, void *trapper) {
    if (ENGINE.stat(mon, RA_ABILITY) == 50u) return 4u; /* Native free-switch result. */
    return ENGINE.trapping(battle, mon, cause, trapper);
}
