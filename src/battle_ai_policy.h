#ifndef BOUNDLESS_BATTLE_AI_POLICY_H
#define BOUNDLESS_BATTLE_AI_POLICY_H
#include <stdint.h>

/* Boundless AI policy contracts (Layer 1). Pure rules for native-script hooks. */

enum {
    BAI_DIFF_EASY = 0,
    BAI_DIFF_NORMAL = 1,
    BAI_DIFF_CHALLENGE = 2,
};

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

void ai_reset_revealed_moves(void);

#endif
