/* Boundless AI policy rules — independently tested contracts. */
#include "battle_ai_policy.h"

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

int bai_status_or_damage_blocked(uint32_t move_type, int damaging, int powder, int priority,
                                 uint32_t def_ability, int grass_or_goggles, int mold_breaker,
                                 int gastro_acid, int sound_bullet_wind_block) {
    if (powder && grass_or_goggles) return 1;
    if (mold_breaker || gastro_acid) return 0;
    if (move_type == 11u /* Grass */ && def_ability == 157u /* Sap Sipper */) return 1;
    if (move_type == 12u /* Electric */ &&
        (def_ability == 10u || def_ability == 31u || def_ability == 78u)) return 1;
    if (move_type == 10u /* Water */ &&
        (def_ability == 11u || def_ability == 114u || def_ability == 87u)) return 1;
    if (move_type == 9u /* Fire */ &&
        (def_ability == 18u || def_ability == 273u)) return 1;
    if (move_type == 4u /* Ground */ &&
        (def_ability == 297u /* Earth Eater */ ||
         (damaging && (def_ability == 26u /* Levitate */ || def_ability == 312u /* Eelevate */))))
        return 1;
    if (def_ability == 142u /* Overcoat */ && powder) return 1;
    if (sound_bullet_wind_block) return 1;
    if (!damaging && def_ability == 283u /* Good as Gold */) return 1;
    if (priority && (def_ability == 214u /* Queenly Majesty */ || def_ability == 219u /* Dazzling */ ||
                     def_ability == 296u /* Armor Tail */)) return 1;
    return 0;
}
