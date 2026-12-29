#ifndef GYM_FIELD_EVENTS_H
#define GYM_FIELD_EVENTS_H

#include "gym_field_rules.h"

/* A battle has exactly one rule. Index by party mon ID so a switch doesn't
 * refresh a once-per-battle trigger. Never write this state during forecasts. */
typedef struct {
    uint16_t move[24];
    uint8_t count[24];
    uint8_t pending[2], relay[2];
    uint8_t opening, hit;
} GymFieldState;

static GymFieldState gym;

static void gym_reset(void) {
    for (unsigned i = 0; i < sizeof(gym); ++i) ((uint8_t *)&gym)[i] = 0;
    gym.opening = 1;
}

static uint32_t gym_ratio(uint8_t rule, unsigned a, unsigned d, uint16_t move,
                          unsigned type, unsigned category) {
    if (a >= 24 || d >= 24) return GFR_RATIO_ONE;
    if (rule == GFR_ROLLING_MOMENTUM && gym.move[a] == move)
        return GFR_RATIO_ONE + gym.count[a] * 410u;
#ifdef GFR_INCLUDE_UNWRITTEN
    if (rule == GFR_MUSEUM_GUARD && gym.count[d]) return GFR_RATIO_050;
    if (rule == GFR_STEELWORKS && category == 1 && !gym.count[d]) return GFR_RATIO_050;
    if (rule == GFR_POWER_GRID && type != 12 && gym.count[a]) return GFR_RATIO_130;
#else
    (void)type;
    (void)category;
#endif
    return GFR_RATIO_ONE;
}

static void gym_boost(void *flow, unsigned rule, unsigned id, int change) {
    if (rule == GFR_FIRST_LESSON && id < 24 && !gym.count[id] && change > 0) {
        gym.count[id] = 1;
        gym_heal(flow, id, 3);
    }
}

static void gym_event(void *flow, unsigned rule, unsigned event) {
    if (!rule) return;
#ifdef GFR_INCLUDE_UNWRITTEN
    /* The native dispatcher also runs for events without a variable frame. */
    switch (event) {
    case 3: case 4: case 0x13: case 0x1e: case 0x4c: case 0x54: case 0x55:
    case 0x5b: case 0x5d: case 0x77: case 0xa3: break;
    default: return;
    }
#endif
    if (event == 0x4c) { /* DAMAGE_REACTION_POST, after a real hit */
        unsigned a = gym_var(3), d = gym_var(4), move = gym_var(0x12);
        if (a >= 24 || d >= 24 || !gym_var(0x32)) return;
        unsigned side = a >= 12;
        void *target = gym_mon(flow, d);
        if (!target) return;
        unsigned hp = gym_stat(target, 13);
        if (rule == GFR_ROLLING_MOMENTUM) gym.hit = 1;
        if (rule == GFR_SECOND_WIND && !gym.count[a] && gym_contact(move)) {
            gym.count[a] = 1;
            gym_heal(flow, a, 4);
        }
        if (gym_var(0x46)) return; /* Substitute */
        if (rule == GFR_LIGHTHOUSE_FORGE && hp && gym_var(0x38) >= 4 && !gym.count[d]) {
            gym.count[d] = 1;
            gym_raise(flow, d, 2);
        }
#ifdef GFR_INCLUDE_UNWRITTEN
        unsigned type = gym_var(0x16);
        if (rule == GFR_TABLE_SERVICE && gym_var(0x38) >= 4 && !gym.pending[side]) {
            gym.pending[side] = 1;
            gym_heal(flow, a, 3);
        }
        if (rule == GFR_FIGHTING_SPIRIT && hp && gym_contact(move) && !gym.count[d]) {
            gym.count[d] = 1;
            gym_raise(flow, d, 1);
        }
        if (rule == GFR_FAULT_LINE && type == 5 && !gym.pending[side]) {
            gym.pending[side] = 1;
            gym_rocks(flow, a);
        }
        if (rule == GFR_CERULEAN_POOL && type == 10) gym_clear(flow, a, side);
        if (rule == GFR_POWER_GRID) gym.count[a] = type == 12;
        if (rule == GFR_STEELWORKS && gym_var(0x1a) == 1) gym.count[d] = 1;
        if (rule == GFR_MUSEUM_GUARD) gym.count[d] = 0;
        if (rule == GFR_PHANTOM_STAGE && !hp) {
            gym.move[a] = move;
            gym.count[a] = 2;
        }
#else
        (void)side;
#endif
        return;
    }
    if (event == 3) { /* MOVE_SEQUENCE_START */
        gym.hit = 0;
        return;
    }
    unsigned id = gym_var(2); /* BATTLE_EVAR_MON */
    if (id >= 24) {
        if (event == 0x77 && rule == GFR_SWARM_RELAY)
            for (unsigned i = 0; i < 2; ++i) if (gym.relay[i]) --gym.relay[i];
        return;
    }
    unsigned side = id >= 12;
    uint8_t *n = &gym.count[id];
    void *mon = gym_mon(flow, id);
    if (!mon) return;
    switch (event) {
    case 4: /* MOVE_SEQUENCE_END */
        if (rule == GFR_ROLLING_MOMENTUM) {
            unsigned move = gym_var(0x12);
            if (!gym.hit || gym.move[id] != move) *n = 0;
            gym.move[id] = move;
            if (gym.hit && *n < 4) ++*n;
        }
        break;
    case 0x13: /* CALCULATION_SPEED */
        if (rule == GFR_HIGH_ALTITUDE && gym_floating(flow, id)) gym_scale(0x35, GFR_RATIO_120);
        if (rule == GFR_SWARM_RELAY && gym.relay[side]) gym_scale(0x35, 8192);
#ifdef GFR_INCLUDE_UNWRITTEN
        if (rule == GFR_ICE_BREAKER && gym_stat(mon, 13) * 2 <= gym_stat(mon, 14)) gym_scale(0x35, 6144);
        if (rule == GFR_THIN_ICE && *n) gym_scale(0x35, 2731);
#endif
        break;
    case 0x54: /* SWITCH_OUT */
        if (rule == GFR_ROLLING_MOMENTUM || rule == GFR_POWER_GRID ||
            rule == GFR_PHANTOM_STAGE || rule == GFR_MUSEUM_GUARD) *n = 0;
        break;
    case 0xa3: /* BEFORE_FAINT */
        if (rule == GFR_SWARM_RELAY || rule == GFR_MUSEUM_GUARD) ++gym.pending[side];
        break;
    case 0x55: /* MEMBER_IN */
        if (rule == GFR_SWARM_RELAY && gym.pending[side]) {
            --gym.pending[side];
            gym.relay[side] = 2;
        }
#ifdef GFR_INCLUDE_UNWRITTEN
        if (rule == GFR_MUSEUM_GUARD && gym.pending[side]) {
            --gym.pending[side];
            *n = 1;
        }
        if (rule == GFR_THIN_ICE) *n = !gym.opening;
        if (rule == GFR_RIPTIDE && !*n && !gym.opening && gym_stat(mon, 13) < gym_stat(mon, 14)) {
            *n = 1;
            gym_heal(flow, id, 3);
        }
        if (rule == GFR_CHAMPIONS_ARENA && !*n) {
            *n = 1;
            unsigned best = 8;
            for (unsigned stat = 9; stat <= 12; ++stat)
                if (gym_stat(mon, stat) > gym_stat(mon, best)) best = stat;
            gym_raise(flow, id, best - 7);
        }
#endif
        break;
    case 0x5b: /* CHECK_STAT_CHANGE */
        if (rule == GFR_DRAGONS_DEN && (int32_t)gym_var(0x20) < 0 &&
            gym_var(3) < 24 && (gym_var(3) >= 12) != side &&
            gym_stat(mon, 13) * 2 < gym_stat(mon, 14)) gym_rewrite(0x41, 1);
        break;
    case 0x5d: /* STAT_CHANGE_APPLIED */
        gym_boost(flow, rule, id, (int32_t)gym_var(0x20));
        break;
    case 0x1e: /* CHECK_MOVE_FAIL */
        if (rule == GFR_PHANTOM_STAGE && *n == 1 && gym.move[id] == gym_var(0x12))
            gym_rewrite(0x22, 1);
        break;
    case 0x77: /* TURN_CHECK_END */
        if (rule == GFR_SECOND_WIND || rule == GFR_FIGHTING_SPIRIT || rule == GFR_THIN_ICE) *n = 0;
        if (rule == GFR_PHANTOM_STAGE && *n) --*n;
        if (rule == GFR_HAUNTED_FLOOR || (rule == GFR_OVERGROWTH && !*n)) {
            unsigned status = gym_status(mon);
            if (status && (rule == GFR_OVERGROWTH || *n == status)) {
                gym_cure(flow, id, status);
                *n = rule == GFR_OVERGROWTH;
            } else *n = status;
        }
        break;
    }
}
#endif
