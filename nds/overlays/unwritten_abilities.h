#ifndef BOUNDLESS_UNWRITTEN_ABILITIES_H
#define BOUNDLESS_UNWRITTEN_ABILITIES_H
#include <stdint.h>

/* Native battle event identifiers and value selectors. */
enum {
    RA_EVENT_MON = 2, RA_ATTACKER = 3, RA_DEFENDER = 4,
    RA_MOVE = 0x12, RA_MOVE_TYPE = 0x16, RA_CATEGORY = 0x1A,
    RA_FAILURE = 0x22, RA_POWER_RATIO = 0x31, RA_STAT_RATIO = 0x35,
    RA_HP = 0x0D, RA_MAX_HP = 0x0E, RA_ABILITY = 0x11,
    RA_HEAVY_METAL = 134, RA_LIGHT_METAL = 135,
};

/* Keep engine addresses and effect-work layouts out of the gameplay policies. */
typedef struct {
    uint32_t (*event_value)(uint32_t);
    void (*scale)(uint32_t, uint32_t);
    uint32_t (*replace)(uint32_t, uint32_t);
    void *(*mon)(void *, uint32_t);
    uint32_t (*stat)(void *, uint32_t);
    void (*types)(void *, uint32_t[2]);
    uint32_t (*damaging)(uint32_t);
    uint32_t (*held_item)(void *);
    uint32_t (*consumed_item)(void *);
    void (*restore_item)(void *, uint32_t, uint32_t);
    uint32_t (*is_berry)(uint32_t);
    uint32_t (*trapping)(void *, void *, void *, void *);
} UnwrittenAbilityEngine;
extern const UnwrittenAbilityEngine unwritten_ability_engine;

__attribute__((used)) void Vol2Ability_Pinch(void *, uint32_t, uint32_t);
__attribute__((used)) void Vol2Ability_Rivalry(void *, void *, uint32_t);
__attribute__((used)) void Vol2Ability_Truant(void *, void *, uint32_t, uint32_t *);
__attribute__((used)) void Vol2Ability_MetalDefense(void *, void *, uint32_t);
__attribute__((used)) void Vol2Ability_MetalSpeed(void *, void *, uint32_t);
__attribute__((used)) void Vol2Ability_Pickup(void *, void *, uint32_t);
__attribute__((used)) uint32_t Vol2Ability_Harvest(uint32_t);
__attribute__((used)) uint32_t Vol2Ability_Trapping(void *, void *, void *, void *);
#endif
