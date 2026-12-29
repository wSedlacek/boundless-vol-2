#ifndef BB2_TRAINER_REMATCH_H
#define BB2_TRAINER_REMATCH_H

#include <stdint.h>

/* Shared Talk-to-Rematch eligibility rules (NDS ARM5TE + 3DS ARM11).
 *
 * Generic field trainers use scriptId 3000..6999 (SCRIPTS_GLOBAL_TRAINER):
 *   3000..4999 -> single / double pair member 1 (trainerId = scriptId - 3000)
 *   5000..6999 -> double pair member 2          (trainerId = scriptId - 5000)
 *
 * Line-of-sight ambushes call C TrainerFlagGet directly, so returning 0 only
 * inside ScriptCommand_GameState_TrainerFlagGet enables talk-to-rematch
 * without re-enabling ambushes. Story/gym/custom scripts (<3000),
 * Doctor/Nurse healers, and prize-item givers remain untouched.
 */

static inline uint16_t bb2_trainer_id_from_scrid(uint16_t script_id) {
    if (script_id >= 3000u && script_id < 5000u) {
        return (uint16_t)(script_id - 3000u);
    }
    if (script_id >= 5000u && script_id < 7000u) {
        return (uint16_t)(script_id - 5000u);
    }
    return 0xFFFFu;
}

static inline int bb2_trainer_rematch_eligible(uint16_t script_id, uint16_t trainer_id,
                                               uint32_t heals, uint32_t reward_item) {
    if (script_id < 3000u || script_id >= 7000u) {
        return 0;
    }
    if (trainer_id == 0u || trainer_id != bb2_trainer_id_from_scrid(script_id)) {
        return 0;
    }
    if (heals != 0u || reward_item != 0u) {
        return 0;
    }
    return 1;
}

#endif /* BB2_TRAINER_REMATCH_H */
