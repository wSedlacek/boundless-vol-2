#ifndef BOUNDLESS_BATTLE_AI_POLICY_H
#define BOUNDLESS_BATTLE_AI_POLICY_H
#include <stddef.h>
#include <stdint.h>

/* Boundless AI policy contracts (Layer 1). Pure rules for native-script hooks. */

/* OV167 IsFieldEffectActive. Only call while battle overlay is loaded. */
static inline int bai_gravity(void) {
    return ((uint32_t (*)(uint32_t))0x021D5A75u)(2u) != 0;
}

static inline int bai_grounded(uint32_t item, int gravity, int airborne) {
    return gravity || item == 278u || (!airborne && item != 541u);
}

static inline int bai_ground_hits_air(uint32_t move, uint32_t item, int gravity) {
    return move == 614u || bai_grounded(item, gravity, 1);
}

/* Air Balloon is visible on entry. Mold Breaker bypasses abilities only. */
static inline int bai_balloon_blocks(uint32_t type, uint32_t move, uint32_t item) {
    return type == 4u && move != 614u /* Thousand Arrows */ && item == 541u;
}

/* GetHPRatio returns percent in Q12. Divide by 100 without ARM runtime
 * division. Round to nearest and preserve the one-power minimum at low HP. */
static inline uint32_t bai_hp_power_scale(int32_t percent_q12) {
    if (percent_q12 <= 0) return 0;
    if (percent_q12 >= 0x64000) return 4096u;
    uint32_t scale = ((uint32_t)percent_q12 * 5243u + 262144u) >> 19;
    /* The reciprocal rounds up by less than one Q12 unit. */
    if (scale * 100u > (uint32_t)percent_q12 + 50u) --scale;
    return scale < 28u ? 28u : scale;
}

enum {
    BAI_DIFF_EASY = 0,
    BAI_DIFF_NORMAL = 1,
    BAI_DIFF_CHALLENGE = 2,
};

enum {
    BAI_SPEED_BOOST_NONE = 0,
    BAI_SPEED_BOOST_DOUBLE = 1,   /* Agility / Shell Smash / Shift Gear / … */
    BAI_SPEED_BOOST_PLUS_50 = 2,  /* Dragon Dance / Quiver Dance / … */
};

/* Choiced / walled switch outcomes before replacement existence is checked. */
enum {
    BAI_SWITCH_STAY = 0,
    BAI_SWITCH_IF_REPLACEMENT = 1, /* Switch whenever a better mon exists */
    BAI_SWITCH_ROLL_75 = 2,        /* Switch if replacement exists and roll > 24 */
    BAI_SWITCH_ROLL_60 = 3,        /* Switch if replacement exists and roll > 39 */
};

enum {
    BAI_WALL_STAY = 0,
    BAI_WALL_SOFT = 1,   /* maxDmg*10 < maxHP — needs turnsOut > 0 */
    BAI_WALL_MED = 2,    /* maxDmg*6 < maxHP — needs turnsOut > 2 */
    BAI_WALL_MILD = 3,   /* maxDmg*4 < maxHP — needs turnsOut > 3 */
};

/* Native condition IDs used by single-purpose status moves. */
enum {
    BAI_PARALYSIS = 1, BAI_SLEEP = 2, BAI_BURN = 4, BAI_POISON = 5,
    BAI_CONFUSION = 6, BAI_YAWN = 14, BAI_SEED = 18
};
int bai_status_fails(uint32_t move, uint32_t condition, uint32_t types,
                     uint32_t status, int already, uint32_t attacker, uint32_t defender);
int bai_side_effect(uint32_t move);
int bai_side_full(uint32_t effect, uint32_t layers);
static inline int bai_opener(uint32_t move) {
    return move == 252u /* Fake Out */ || move == 660u /* First Impression */;
}

/* Difficulty move-knowledge filter used by threat/category forecasts. */
int bai_move_is_known(uint32_t difficulty, uint32_t pp, int revealed, int hidden_stab);

/* Entry-hazard damage in HP. Boots/Magic Guard skip; Spikes ignore Flying/Levitate/Balloon. */
int32_t bai_hazard_damage(int32_t max_hp, uint32_t rock_eff /*1..5 or 0*/, uint32_t spike_layers,
                          int grounded, int boots_or_magic_guard);

/* Lethal entry ranks below every survivor. */
uint16_t bai_rank_after_hazards(uint16_t offensive_score, int32_t cur_hp, int32_t max_hp,
                               int32_t hazard_hp, uint32_t worst_incoming_eff /*0..5*/);

/* True when an opponent-targeted move is wasted into an absorber/immunity. */
int bai_status_or_damage_blocked(uint32_t move_type, int damaging, int powder, int priority,
                                 uint32_t def_ability, int grass_or_goggles, int mold_breaker,
                                 int gastro_acid, int sound_bullet_wind_block);

/* Shared Soundproof / Bulletproof / Wind Rider helper used by AI forecasts. */
int ai_is_sound_or_bulletproof_blocked(uint32_t move_id, uint32_t ability);

/* ---- Revealed-move memory (exact IDs; Transform/Mimic/Sketch safe) ---- */

#define BAI_REVEAL_BUCKETS 12u
#define BAI_REVEAL_SLOTS 4u

typedef struct {
    uintptr_t battle_key; /* ServerFlow* or host test key; 0 = cleared */
    uint16_t moves[BAI_REVEAL_BUCKETS * BAI_REVEAL_SLOTS];
} BaiRevealState;

void bai_reveal_reset(BaiRevealState *st);
/* Record prev_move into the mon bucket; return whether candidate is revealed. */
int bai_reveal_observe(BaiRevealState *st, uintptr_t battle_key, uint32_t mon_bucket,
                       uint16_t prev_move, uint16_t candidate);

/* Global payload BSS state used by runtime hooks. */
void ai_reset_revealed_moves(void);
void bai_record_plan(uintptr_t battle, unsigned turn, unsigned pos, unsigned mon,
                     unsigned move, unsigned target);
unsigned bai_partner_plan(uintptr_t battle, unsigned turn, unsigned pos, unsigned ally_pos,
                          unsigned ally, unsigned* target);
unsigned bai_predicted_types(uintptr_t battle, unsigned turn, unsigned foe, unsigned types,
                             unsigned difficulty, int replacement);
static inline int bai_prediction_score(unsigned effectiveness) {
    return !effectiveness ? -3 : effectiveness < 3 ? -1 : effectiveness > 3 ? 2 : 0;
}

int bai_switch_loop(uintptr_t battle, unsigned pos, unsigned turn, unsigned mon,
                    unsigned foe, unsigned foe_hp);
BaiRevealState *ai_reveal_state(void);

/* ---- Switch / pivot / KO decision helpers ---- */

/* Status pivots (Baton Pass / Parting Shot) or damaging pivots with forecast > 0. */
int bai_usable_pivot_blocks_hard_switch(int is_pivot, uint32_t pp, int status_pivot,
                                        uint32_t forecast_dmg);

/* Non-choiced “walled” switch tier from max damaging forecast vs foe max HP. */
int bai_walled_switch_tier(uint32_t max_dmg, int32_t opp_max_hp);
/* Whether the random roll + turns-on-field passes for that tier. */
int bai_walled_switch_roll_ok(int tier, int32_t turns_out, int roll_1_to_100);

/* Choiced/Encore locked damaging move: stay vs switch desire. */
int bai_choiced_switch_desire(uint32_t dmg, int32_t opp_cur_hp, int32_t opp_max_hp);

/* Opcode 96: selected AI move KOs defender (atk → def). */
int bai_move_kos_defender(int32_t forecast_dmg, int32_t def_hp);

/* Forecast a normal-priority follow-up without reading either pending command. */
int bai_next_room(int active, uint32_t duration, uint32_t elapsed, uint32_t setup);
int bai_moves_first(int priority, int32_t speed, int32_t other_speed, int room);
int bai_priority_blocked(int priority, uint32_t ability);
void bai_setup_hits(int32_t hits[3], int32_t damage, uint32_t move, int status_setup,
                    int first_next_turn, uint32_t pp);

int bai_setup_speed_boost_kind(uint32_t move_id);
int32_t bai_adjust_speed_for_setup(int boost_kind, int32_t speed);

/* Multi-hit into intact Disguise/Ice Face: first hit absorbed. */
uint32_t bai_multihit_scale_vs_disguise(uint32_t power_scale, uint32_t hit_count,
                                        int disguise_intact, int mold_breaker);

/* Basic AI immunity score floor after −20 penalty. */
int32_t bai_apply_immunity_score_penalty(int32_t score, int blocked);

/* Without Tag Strategy (0x80), scripts 0..2 skip ally targets completely.
 * Penalize non-ally targets (including Self=7, Field=10, Side=11/12) so OV170
 * rejects the un-scored ally slot while leaving true ally moves (1, 2) alone. */
static inline int bai_unflagged_ally_penalize_target(uint32_t target) {
    return target != 1u && target != 2u;
}

#endif
