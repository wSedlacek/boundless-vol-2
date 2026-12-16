#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "redux_abilities.h"

typedef struct { uint32_t stats[32], types[2], held, used; } Mon;
static Mon mons[2];
static uint32_t vars[64], scales, scaled_variable, ratio, failures, restored, fallback_calls, berry_calls;
static uint32_t value(uint32_t selector) { return vars[selector]; }
static void scale(uint32_t selector, uint32_t multiplier) { ++scales; scaled_variable = selector; ratio = multiplier; }
static uint32_t replace(uint32_t selector, uint32_t replacement) { vars[selector] = replacement; ++failures; return 1; }
static void *mon(void *battle, uint32_t id) { (void)battle; assert(id < 2); return &mons[id]; }
static uint32_t stat(void *m, uint32_t selector) { return ((Mon *)m)->stats[selector]; }
static void types(void *m, uint32_t output[2]) { memcpy(output, ((Mon *)m)->types, 2 * sizeof(uint32_t)); }
static uint32_t damaging(uint32_t move) { return move == 33 || move == 165; } /* Tackle, Struggle */
static uint32_t held(void *m) { return ((Mon *)m)->held; }
static uint32_t consumed(void *m) { return ((Mon *)m)->used; }
static void restore(void *battle, uint32_t owner, uint32_t item) {
    (void)battle;
    assert(mons[owner].held == 0);
    mons[owner].held = item; mons[owner].used = 0; ++restored;
}
static uint32_t berry(uint32_t item) { ++berry_calls; return item == 155; }
static uint32_t trapping(void *battle, void *m, void *cause, void *trapper) {
    (void)battle; (void)m;
    ++fallback_calls; *(uint32_t *)cause = 19; *(uint32_t *)trapper = 7;
    return 3;
}
const ReduxAbilityEngine redux_ability_engine = {
    value, scale, replace, mon, stat, types, damaging, held, consumed, restore, berry, trapping,
};

static void reset(void) {
    memset(mons, 0, sizeof(mons)); memset(vars, 0, sizeof(vars));
    mons[0].stats[RA_HP] = mons[0].stats[RA_MAX_HP] = 100;
    mons[1].stats[RA_HP] = mons[1].stats[RA_MAX_HP] = 100;
    vars[RA_DEFENDER] = 1;
    scales = scaled_variable = ratio = failures = restored = fallback_calls = berry_calls = 0;
}
static void test_pinch(void) {
    const uint32_t ability_types[] = {6, 9, 10, 11};
    for (uint32_t i = 0; i < 4; ++i) {
        reset(); vars[RA_MOVE_TYPE] = ability_types[i];
        ReduxAbility_Pinch(0, 0, ability_types[i]); assert(scales == 1 && ratio == 4710);
        mons[0].stats[RA_HP] = 33;
        ReduxAbility_Pinch(0, 0, ability_types[i]); assert(ratio == 6144);
        mons[0].stats[RA_HP] = 34;
        ReduxAbility_Pinch(0, 0, ability_types[i]); assert(ratio == 4710);
        mons[0].stats[RA_MAX_HP] = 102;
        ReduxAbility_Pinch(0, 0, ability_types[i]); assert(ratio == 6144 && scaled_variable == RA_STAT_RATIO);
        uint32_t before = scales;
        ReduxAbility_Pinch(0, 1, ability_types[i]); assert(scales == before);
        vars[RA_MOVE_TYPE] = 0;
        ReduxAbility_Pinch(0, 0, ability_types[i]); assert(scales == before);
    }
}
static void test_rivalry(void) {
    reset(); mons[0].types[0] = 9; mons[0].types[1] = 18;
    mons[1].types[0] = 10; mons[1].types[1] = 18;
    ReduxAbility_Rivalry(0, 0, 0); assert(scales == 0); /* Empty types do not match. */
    mons[1].types[1] = 9;
    ReduxAbility_Rivalry(0, 0, 0); assert(scales == 1 && ratio == 5120 && scaled_variable == RA_POWER_RATIO);
    mons[0].types[1] = 10;
    ReduxAbility_Rivalry(0, 0, 0); assert(scales == 2); /* Two shared types, one boost. */
    ReduxAbility_Rivalry(0, 0, 1); assert(scales == 2);
}
static void test_truant(void) {
    reset(); uint32_t work[2] = {0, 0};
    vars[RA_MOVE] = 33;
    ReduxAbility_Truant(0, 0, 0, work); assert(work[0] == 1 && work[1] == 0);
    ReduxAbility_Truant(0, 0, 0, work); assert(work[0] == 0 && work[1] == 1 && failures == 1 && vars[RA_FAILURE] == 0x13);
    ReduxAbility_Truant(0, 0, 0, work); assert(work[0] == 1 && work[1] == 0);
    vars[RA_MOVE] = 14; /* Swords Dance is allowed and clears the rest interval. */
    ReduxAbility_Truant(0, 0, 0, work); assert(work[0] == 0 && work[1] == 0 && failures == 1);
    ReduxAbility_Truant(0, 0, 0, work); assert(work[0] == 0 && work[1] == 0);
    vars[RA_MOVE] = 165;
    ReduxAbility_Truant(0, 0, 0, work); assert(work[0] == 1 && work[1] == 0);
    ReduxAbility_Truant(0, 0, 0, work); assert(work[0] == 0 && work[1] == 1 && failures == 2);
    work[0] = 7; work[1] = 8;
    ReduxAbility_Truant(0, 0, 1, work); assert(work[0] == 7 && work[1] == 8);
}
static void test_metals(void) {
    const uint32_t abilities[] = {RA_HEAVY_METAL, RA_LIGHT_METAL};
    for (uint32_t i = 0; i < 2; ++i) {
        reset(); mons[0].stats[RA_ABILITY] = abilities[i];
        vars[RA_DEFENDER] = 0; vars[RA_CATEGORY] = 1;
        ReduxAbility_MetalDefense(0, 0, 0); assert(scales == 1 && ratio == (i ? 3277u : 5120u));
        vars[RA_CATEGORY] = 2;
        ReduxAbility_MetalDefense(0, 0, 0); assert(scales == 1); /* No special-defense change. */
        vars[RA_CATEGORY] = 1; vars[RA_DEFENDER] = 1;
        ReduxAbility_MetalDefense(0, 0, 0); assert(scales == 1);
        ReduxAbility_MetalSpeed(0, 0, 0); assert(scales == 2 && ratio == (i ? 5120u : 3277u));
        vars[RA_EVENT_MON] = 1;
        ReduxAbility_MetalSpeed(0, 0, 0); assert(scales == 2);
    }
}
static void test_pickup(void) {
    reset(); mons[0].used = 271;
    ReduxAbility_Pickup(0, 0, 0); assert(restored == 1 && mons[0].held == 271 && mons[0].used == 0);
    mons[0].held = 0;
    ReduxAbility_Pickup(0, 0, 0); assert(restored == 1); /* Recovery is not repeatable. */
    mons[0].used = 155; mons[0].held = 13;
    ReduxAbility_Pickup(0, 0, 0); assert(restored == 1 && mons[0].held == 13);
    mons[0].held = 0; mons[0].stats[RA_HP] = 0;
    ReduxAbility_Pickup(0, 0, 0); assert(restored == 1);
    mons[0].stats[RA_HP] = 10; vars[RA_EVENT_MON] = 1;
    ReduxAbility_Pickup(0, 0, 0); assert(restored == 1);
}
static void test_harvest(void) {
    reset(); assert(ReduxAbility_Harvest(214) == 1);
    assert(ReduxAbility_Harvest(219) == 1); assert(ReduxAbility_Harvest(271) == 1);
    assert(berry_calls == 0);
    assert(ReduxAbility_Harvest(155) == 1); assert(berry_calls == 1);
    assert(ReduxAbility_Harvest(13) == 0); assert(berry_calls == 2);
}
static void test_run_away(void) {
    reset(); uint32_t cause = 0, trapper = 0;
    mons[0].stats[RA_ABILITY] = 50;
    assert(ReduxAbility_Trapping(0, &mons[0], &cause, &trapper) == 4 && fallback_calls == 0);
    mons[0].stats[RA_ABILITY] = 1;
    assert(ReduxAbility_Trapping(0, &mons[0], &cause, &trapper) == 3 && fallback_calls == 1);
    assert(cause == 19 && trapper == 7);
}
int main(void) {
    test_pinch(); test_rivalry(); test_truant(); test_metals();
    test_pickup(); test_harvest(); test_run_away();
    puts("PASS: Redux ability policy contracts");
    return 0;
}
