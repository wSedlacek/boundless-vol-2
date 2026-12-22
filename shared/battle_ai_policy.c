/* Boundless AI policy rules — independently tested contracts. */
#include "battle_ai_strategy.h"

#if defined(__arm__) && !defined(SDK_PORT_3DS)
#define BAI_VM_FN __attribute__((section(".ai_vm")))
#else
#define BAI_VM_FN
#endif

/* Status effects have their own rules. Glare can paralyze a Ground type,
 * and a failed secondary effect never invalidates a damaging attack. */
BAI_VM_FN int bai_status_fails(uint32_t move, uint32_t condition, uint32_t types,
                     uint32_t status, int already, uint32_t attacker, uint32_t defender) {
    if (condition == BAI_SEED) return already || (types & (1u << 11)); /* Grass */
    if (condition == BAI_CONFUSION) return already || defender == 20u; /* Own Tempo */
    if (condition == BAI_YAWN) {
        if (already) return 1;
        condition = BAI_SLEEP;
    }
    if (defender == 272u || defender == 213u) return 1; /* Purifying Salt, Comatose */
    switch (condition) {
    case BAI_SLEEP:
        return status || defender == 15u || defender == 72u || defender == 175u; /* Insomnia, Vital Spirit, Sweet Veil */
    case BAI_BURN:
        return status || (types & (1u << 9)) || defender == 41u || defender == 85u ||
               defender == 199u || defender == 270u; /* Fire, Water Veil, Heatproof, Water Bubble, Thermal Exchange */
    case BAI_POISON:
        return status || defender == 17u || defender == 257u || /* Immunity, Pastel Veil */
               (attacker != 212u && (types & ((1u << 3) | (1u << 8)))); /* Corrosion */
    case BAI_PARALYSIS:
        return status || defender == 7u || (types & (1u << 12)) || /* Limber, Electric */
               (move == 86u && (types & (1u << 4))); /* Thunder Wave vs Ground */
    default:
        return 0;
    }
}

/* Return the native side-effect index, or -1 for unrelated moves. */
BAI_VM_FN int bai_side_effect(uint32_t move) {
    switch (move) {
    case 115: return 0; /* Reflect */
    case 113: return 1; /* Light Screen */
    case 219: return 2; /* Safeguard */
    case 366: return 4; /* Tailwind */
    case 191: return 6; /* Spikes */
    case 390: return 7; /* Toxic Spikes */
    case 446: return 8; /* Stealth Rock */
    case 564: return 9; /* Sticky Web (BB2 extended side effect) */
    default: return -1;
    }
}

BAI_VM_FN int bai_side_full(uint32_t effect, uint32_t layers) {
    return layers >= (effect == 6 ? 3u : effect == 7 ? 2u : 1u);
}

int bai_move_is_known(uint32_t difficulty, uint32_t pp, int revealed, int hidden_stab) {
    if (pp == 0u) return 0;
    if (difficulty >= BAI_DIFF_CHALLENGE) return 1;
    if (revealed) return 1;
    if (difficulty == BAI_DIFF_NORMAL && hidden_stab) return 1;
    return 0;
}

int32_t bai_hazard_damage(int32_t max_hp, uint32_t rock_eff, uint32_t spike_layers,
                          int grounded, int boots_or_magic_guard) {
    if (boots_or_magic_guard || max_hp <= 0) return 0;
    int32_t dmg = 0;
    if (rock_eff >= 1u && rock_eff <= 5u) {
        int32_t sr = (max_hp * (1 << (rock_eff - 1u))) >> 5;
        dmg += (sr > 0) ? sr : 1;
    }
    if (spike_layers != 0u && grounded) {
        int32_t sp = (spike_layers >= 3u) ? (max_hp >> 2)
                   : ((spike_layers == 2u) ? ((max_hp * 43) >> 8) : (max_hp >> 3));
        dmg += (sp > 0) ? sp : 1;
    }
    return dmg;
}

uint16_t bai_rank_after_hazards(uint16_t offensive_score, int32_t cur_hp, int32_t max_hp,
                               int32_t hazard_hp, uint32_t worst_incoming_eff) {
    if (max_hp <= 0) max_hp = 1;
    if (hazard_hp >= cur_hp) return 1u; /* Faints on entry. */
    if (offensive_score == 0u) return 2u; /* Healthy support/wall survivor. */
    int32_t surv = cur_hp - hazard_hp;
    uint32_t scaled = offensive_score;
    if (surv * 4 < max_hp) scaled >>= 2;
    else if (surv * 2 < max_hp) scaled >>= 1;
    else if (surv * 4 < max_hp * 3) scaled = (scaled * 3u) >> 2;
    if (worst_incoming_eff <= 2u) scaled = (scaled * 9u) >> 3;
    else if (worst_incoming_eff >= 5u) scaled = (scaled * 3u) >> 2;
    else if (worst_incoming_eff == 4u) scaled = (scaled * 7u) >> 3;
    return (scaled > 3u) ? (uint16_t)scaled : 3u;
}

BAI_VM_FN int bai_status_or_damage_blocked(uint32_t move_type, int damaging, int powder, int priority,
                                 uint32_t def_ability, int grass_or_goggles, int mold_breaker,
                                 int gastro_acid, int sound_bullet_wind_block) {
    if (powder && grass_or_goggles) return 1;
    if (mold_breaker || gastro_acid) return 0;
    if (move_type == 11u /* Grass */ && def_ability == 157u /* Sap Sipper */) return 1;
    if (move_type == 12u /* Electric */ &&
        (def_ability == 10u || def_ability == 31u || def_ability == 78u || def_ability == 410u /* Thunder Fist */)) return 1;
    if (move_type == 10u /* Water */ &&
        (def_ability == 11u || def_ability == 114u || def_ability == 87u || def_ability == 411u /* Storm Commander */)) return 1;
    if (move_type == 9u /* Fire */ &&
        (def_ability == 18u || def_ability == 273u)) return 1;
    if (move_type == 4u /* Ground */ &&
        (def_ability == 297u /* Earth Eater */ ||
         (damaging && (def_ability == 26u /* Levitate */ || def_ability == 312u /* Eelevate */))))
        return 1;
    if (def_ability == 142u /* Overcoat */ && powder) return 1;
    if (sound_bullet_wind_block) return 1;
    if (!damaging && def_ability == 283u /* Good as Gold */) return 1;
    if (bai_priority_blocked(priority, def_ability)) return 1;
    return 0;
}

void bai_reveal_reset(BaiRevealState *st) {
    if (!st) return;
    st->battle_key = 0u;
    for (uint32_t i = 0u; i < BAI_REVEAL_BUCKETS * BAI_REVEAL_SLOTS; ++i)
        st->moves[i] = 0u;
}

int bai_reveal_observe(BaiRevealState *st, uintptr_t battle_key, uint32_t mon_bucket,
                       uint16_t prev_move, uint16_t candidate) {
    if (!st) return 0;
    if (battle_key == 0u || battle_key != st->battle_key) {
        bai_reveal_reset(st);
        st->battle_key = battle_key;
    }
    if (mon_bucket >= BAI_REVEAL_BUCKETS) mon_bucket = 0u;
    uint16_t *row = &st->moves[mon_bucket * BAI_REVEAL_SLOTS];
    uint16_t prev = prev_move;
    int revealed = 0;
    for (uint32_t j = 0u; j < BAI_REVEAL_SLOTS; ++j) {
        if (prev != 0u && (row[j] == prev || row[j] == 0u)) {
            row[j] = prev;
            prev = 0u;
        }
        if (candidate != 0u && row[j] == candidate) revealed = 1;
    }
    return revealed;
}

static BaiRevealState s_ai_rev;

/* Observe positions once per actual turn. Repeated VM scoring and rejected
 * switch proposals cannot fabricate an A-B-A loop. A new foe or lower foe
 * HP breaks the cycle. The six field positions include both sides. */
typedef struct {
    uintptr_t battle;
    uint16_t turn, hp;
    uint8_t mon, previous, foe, loop;
} SwitchTrace;
static SwitchTrace trace[6];

typedef struct {
    uintptr_t battle;
    uint16_t turn, move;
    uint8_t mon, target;
} TrainerPlan;
static TrainerPlan plans[6];

BAI_VM_FN void bai_record_plan(uintptr_t battle, unsigned turn, unsigned pos, unsigned mon,
                     unsigned move, unsigned target) {
    if (pos < 6) plans[pos] = (TrainerPlan){battle, turn, move, mon, target};
}

BAI_VM_FN unsigned bai_partner_plan(uintptr_t battle, unsigned turn, unsigned pos, unsigned ally_pos,
                          unsigned ally, unsigned* target) {
    if (!battle || pos >= 6 || ally_pos >= 6 || pos == ally_pos || ((pos ^ ally_pos) & 1)) return 0;
    const TrainerPlan* p = &plans[ally_pos];
    if (p->battle != battle || p->turn != turn || p->mon != ally) return 0;
    *target = p->target;
    return p->move;
}

/* Singles only. Count returns to the same two revealed opponents, once per
 * turn even when the VM scores all four moves more than once. */
static struct {
    uintptr_t battle;
    uint16_t turn, types, previous_types;
    uint8_t current, previous, changes, quiet;
} pivots;

BAI_VM_FN unsigned bai_predicted_types(uintptr_t battle, unsigned turn, unsigned foe, unsigned types,
                             unsigned difficulty, int replacement) {
    if (!battle || difficulty == BAI_DIFF_EASY) return 0;
    if (battle != pivots.battle || turn < pivots.turn || turn > pivots.turn + 1u || replacement) {
        pivots.battle = battle;
        pivots.changes = pivots.quiet = 0;
    } else if (turn != pivots.turn && foe == pivots.current) {
        if (pivots.changes && ++pivots.quiet >= 3) pivots.changes = 0;
    } else if (turn != pivots.turn) {
        pivots.quiet = 0;
        if (!pivots.changes || foe != pivots.previous) pivots.changes = 1;
        else if (pivots.changes < 4) ++pivots.changes;
        pivots.previous = pivots.current;
        pivots.previous_types = pivots.types;
    }
    pivots.turn = turn;
    pivots.current = foe;
    pivots.types = types;
    return pivots.changes >= (difficulty == BAI_DIFF_CHALLENGE ? 2 : 4)
        ? pivots.previous_types + 1u : 0;
}

int bai_switch_loop(uintptr_t battle, unsigned pos, unsigned turn, unsigned mon,
                    unsigned foe, unsigned foe_hp) {
    if (pos >= 6 || !battle) return 0;
    SwitchTrace *s = &trace[pos];
    if (s->battle == battle && turn == s->turn) return s->loop && mon == s->mon && foe == s->foe;
    int continuous = s->battle == battle && turn == (unsigned)s->turn + 1 &&
                     s->foe == foe && foe_hp >= s->hp;
    s->loop = continuous && mon != s->mon && s->previous == mon;
    s->previous = continuous ? s->mon : 255;
    s->mon = mon;
    s->battle = battle;
    s->turn = turn;
    s->hp = foe_hp;
    s->foe = foe;
    return s->loop;
}

BaiRevealState *ai_reveal_state(void) {
    return &s_ai_rev;
}

__attribute__((used))
void ai_reset_revealed_moves(void) {
    pivots.battle = 0;
    bai_reveal_reset(&s_ai_rev);
    for (unsigned i = 0; i < 6; ++i) trace[i].battle = plans[i].battle = 0;
}

int bai_usable_pivot_blocks_hard_switch(int is_pivot, uint32_t pp, int status_pivot,
                                        uint32_t forecast_dmg) {
    if (!is_pivot || pp == 0u) return 0;
    if (status_pivot) return 1;
    return forecast_dmg > 0u;
}

int bai_walled_switch_tier(uint32_t max_dmg, int32_t opp_max_hp) {
    if (opp_max_hp <= 0) return BAI_WALL_STAY;
    if ((int32_t)(max_dmg * 10u) < opp_max_hp) return BAI_WALL_SOFT;
    if ((int32_t)(max_dmg * 6u) < opp_max_hp) return BAI_WALL_MED;
    if ((int32_t)(max_dmg * 4u) < opp_max_hp) return BAI_WALL_MILD;
    return BAI_WALL_STAY;
}

int bai_walled_switch_roll_ok(int tier, int32_t turns_out, int roll_1_to_100) {
    if (tier == BAI_WALL_SOFT)
        return turns_out > 0 && roll_1_to_100 <= (int)(turns_out * 4 + 9);
    if (tier == BAI_WALL_MED)
        return turns_out > 2 && roll_1_to_100 < (int)(turns_out + 5);
    if (tier == BAI_WALL_MILD)
        return turns_out > 3 && roll_1_to_100 < (int)(turns_out + 1);
    return 0;
}

int bai_choiced_switch_desire(uint32_t dmg, int32_t opp_cur_hp, int32_t opp_max_hp) {
    if (dmg == 0u) return BAI_SWITCH_IF_REPLACEMENT;
    if ((int32_t)(dmg << 1) >= opp_cur_hp) return BAI_SWITCH_STAY; /* Can 2HKO */
    if (opp_max_hp <= 0) return BAI_SWITCH_STAY;
    if ((int32_t)(dmg * 10u) <= opp_max_hp) return BAI_SWITCH_IF_REPLACEMENT;
    if ((int32_t)(dmg * 5u) <= opp_max_hp) return BAI_SWITCH_ROLL_75;
    if ((int32_t)(dmg * 3u) <= opp_max_hp) return BAI_SWITCH_ROLL_60;
    return BAI_SWITCH_STAY;
}

BAI_VM_FN int bai_move_kos_defender(int32_t forecast_dmg, int32_t def_hp) {
    return forecast_dmg >= def_hp && def_hp > 0;
}

BAI_VM_FN int bai_next_room(int active, uint32_t duration, uint32_t elapsed, uint32_t setup) {
    if (setup == 433u) return !active; /* Trick Room toggles immediately. */
    return active && (!duration || elapsed + 1u < duration);
}

BAI_VM_FN int bai_moves_first(int priority, int32_t speed, int32_t other_speed, int room) {
    if (priority) return priority > 0;
    return room ? speed < other_speed : speed > other_speed;
}

BAI_VM_FN int bai_priority_blocked(int priority, uint32_t ability) {
    return priority > 0 && (ability == 214u || ability == 219u || ability == 296u);
}

/* Two different moves may combine, but one remaining PP cannot pay for both.
 * Track the best complete pair across moves in either order. */
BAI_VM_FN void bai_setup_hits(int32_t hits[3], int32_t damage, uint32_t move, int status_setup,
                    int first_next_turn, uint32_t pp) {
    if (!pp || damage <= 0) return;
    int32_t now = (status_setup && move == 389u /* Sucker Punch */) ? 0 : damage;
    int32_t next = first_next_turn && !bai_opener(move) ? damage : 0;
    bai_project_pair(hits, now, next, next, pp);
}

BAI_VM_FN int bai_setup_speed_boost_kind(uint32_t move_id) {
    switch (move_id) {
    case 97u: case 366u: case 397u: case 475u: case 504u: case 508u: case 868u:
        return BAI_SPEED_BOOST_DOUBLE;
    case 229u: case 349u: case 483u: case 488u: case 748u: case 775u:
    case 799u: case 837u: case 872u: case 882u: case 885u:
        return BAI_SPEED_BOOST_PLUS_50;
    default:
        return BAI_SPEED_BOOST_NONE;
    }
}

BAI_VM_FN int32_t bai_adjust_speed_for_setup(int boost_kind, int32_t speed) {
    if (boost_kind == BAI_SPEED_BOOST_DOUBLE) return speed << 1;
    if (boost_kind == BAI_SPEED_BOOST_PLUS_50) return speed + (speed >> 1);
    return speed;
}

uint32_t bai_multihit_scale_vs_disguise(uint32_t power_scale, uint32_t hit_count,
                                        int disguise_intact, int mold_breaker) {
    if (mold_breaker || !disguise_intact || hit_count <= 1u || power_scale < 0x2000u)
        return power_scale;
    return power_scale - 0x1000u;
}

BAI_VM_FN int32_t bai_apply_immunity_score_penalty(int32_t score, int blocked) {
    if (!blocked) return score;
    int32_t sc = score - 20;
    return (sc < 0) ? 0 : sc;
}
