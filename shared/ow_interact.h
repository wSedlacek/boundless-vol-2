#ifndef BOUNDLESS_OW_INTERACT_H
#define BOUNDLESS_OW_INTERACT_H

#include <stdint.h>

/* Matches FieldPlayer moveStatus / observeStatus enums on both NDS and 3DS. */
#define OW_PLAYER_MOVE_NONE      0u
#define OW_PLAYER_MOVE_STEP      1u
#define OW_PLAYER_MOVE_TURN      2u

#define OW_PLAYER_OBSERVE_NONE   0u
#define OW_PLAYER_OBSERVE_START  1u
#define OW_PLAYER_OBSERVE_MOVING 2u
#define OW_PLAYER_OBSERVE_END    3u

#define OW_INTERACT_A_BUF_TICKS  10u

/*
 * Advance the overworld A-button interaction gate by one field tick.
 * Accepts A immediately when grid-aligned (idle, braking, or turning in place),
 * and buffers an early A-press during a step or same-frame direction turn until
 * the player finishes stepping or turns to face the requested side.
 */
static inline uint32_t ow_interact_a_step(uint32_t rawA, uint32_t vanillaA,
                                          uint32_t moveStatus, uint32_t observeStatus,
                                          uint32_t pendingTurn,
                                          uint8_t *aBuf) {
    uint32_t canInteractNow = (pendingTurn == 0u &&
                               (moveStatus != OW_PLAYER_MOVE_STEP ||
                                observeStatus == OW_PLAYER_OBSERVE_NONE ||
                                observeStatus == OW_PLAYER_OBSERVE_END)) ? 1u : 0u;
    if (rawA != 0u) {
        *aBuf = canInteractNow ? 1u : (uint8_t)OW_INTERACT_A_BUF_TICKS;
    }
    uint32_t trigger = (vanillaA != 0u || (canInteractNow != 0u && *aBuf != 0u)) ? 1u : 0u;
    if (canInteractNow != 0u) {
        *aBuf = 0u;
    } else if (*aBuf != 0u) {
        (*aBuf)--;
    }
    return trigger;
}

/*
 * Match the player's front tile against a roaming wild encounter slot from any side,
 * including its initGPosition while the wild Pokémon is mid-step (wandering or fleeing).
 */
static inline uint32_t ow_interact_tile_match(int16_t frontX, int16_t frontY, int16_t frontZ,
                                              int16_t gridX, int16_t gridY, int16_t gridZ,
                                              uint32_t isMoving,
                                              int16_t initX, int16_t initY, int16_t initZ) {
    if (gridX == frontX && gridY == frontY && gridZ == frontZ) {
        return 1u;
    }
    if (isMoving != 0u && initX == frontX && initY == frontY && initZ == frontZ) {
        return 1u;
    }
    return 0u;
}

static inline uint16_t ow_opposite_dir(uint16_t dir) {
    return (uint16_t)((dir & 3u) ^ 1u);
}

#endif /* BOUNDLESS_OW_INTERACT_H */
