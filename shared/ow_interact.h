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
    uint32_t trigger = ((canInteractNow != 0u) && (vanillaA != 0u || *aBuf != 0u)) ? 1u : 0u;
    if (canInteractNow != 0u) {
        *aBuf = 0u;
    } else if (*aBuf != 0u) {
        (*aBuf)--;
    }
    return trigger;
}

/*
 * Resolve which cardinal direction the player is aiming A toward on this tick:
 * if a direction key just requested a turn (pendingTurn != 0), aim along moveDir
 * so buffered same-frame DIR+A can immediately halt the wild Pokémon on that tile.
 */
static inline uint16_t ow_interact_target_dir(uint16_t faceDir, uint16_t moveDir,
                                              uint32_t pendingTurn) {
    return (uint16_t)(((pendingTurn != 0u) ? moveDir : faceDir) & 3u);
}

/* Compute the grid tile 1 step ahead of (px, py, pz) along cardinal direction `dir`. */
static inline void ow_interact_front_tile(int16_t px, int16_t py, int16_t pz,
                                          uint16_t dir,
                                          int16_t *outX, int16_t *outY, int16_t *outZ) {
    uint16_t d = (uint16_t)(dir & 3u);
    *outX = (int16_t)(px + (d == 2u ? -1 : (d == 3u ? 1 : 0)));
    *outY = py;
    *outZ = (int16_t)(pz + (d == 0u ? -1 : (d == 1u ? 1 : 0)));
}

/* Center world coordinate (fx32) for a grid X or Z tile index. */
static inline int32_t ow_interact_tile_center_fx32(int16_t gridCoord) {
    return ((int32_t)gridCoord << 16) + 0x8000;
}

/*
 * Rank how well a roaming wild encounter slot matches the player's target tile:
 *   2 = exact gPos match (preferred if two slots ever touch the same tile transiently)
 *   1 = mid-step initGPosition match (the tile the wild Pokémon is stepping out of)
 *   0 = no match
 */
static inline uint32_t ow_interact_tile_rank(int16_t frontX, int16_t frontY, int16_t frontZ,
                                             int16_t gridX, int16_t gridY, int16_t gridZ,
                                             uint32_t isMoving,
                                             int16_t initX, int16_t initY, int16_t initZ) {
    if (gridX == frontX && gridY == frontY && gridZ == frontZ) {
        return 2u;
    }
    if (isMoving != 0u && initX == frontX && initY == frontY && initZ == frontZ) {
        return 1u;
    }
    return 0u;
}

/*
 * Match the player's front tile against a roaming wild encounter slot from any side,
 * including its initGPosition while the wild Pokémon is mid-step (wandering or fleeing).
 */
static inline uint32_t ow_interact_tile_match(int16_t frontX, int16_t frontY, int16_t frontZ,
                                              int16_t gridX, int16_t gridY, int16_t gridZ,
                                              uint32_t isMoving,
                                              int16_t initX, int16_t initY, int16_t initZ) {
    return ow_interact_tile_rank(frontX, frontY, frontZ,
                                 gridX, gridY, gridZ,
                                 isMoving, initX, initY, initZ) != 0u ? 1u : 0u;
}

static inline uint16_t ow_opposite_dir(uint16_t dir) {
    return (uint16_t)((dir & 3u) ^ 1u);
}

#endif /* BOUNDLESS_OW_INTERACT_H */
