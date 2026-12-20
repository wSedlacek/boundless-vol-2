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

/* Overworld encounter reaction states (stored in 3 bits [2:0] on NDS). */
#define OW_AGGRO_IDLE            0u
#define OW_AGGRO_NOTICE          1u
#define OW_AGGRO_CHASING         2u
#define OW_AGGRO_SEARCHING       3u
#define OW_AGGRO_SPOOKED         4u
#define OW_AGGRO_FLEEING         5u
#define OW_AGGRO_GRACE           6u

/* Overhead emotion bubble kinds (FLDEFF_GYOE / FieldEffectEmotionBubble). */
#define OW_MARK_EXCLAIM          0u
#define OW_MARK_QUESTION         1u
#define OW_MARK_ELLIPSIS         3u
#define OW_MARK_ANGRY            5u
#define OW_MARK_ENGAGE           6u
#define OW_MARK_SCARED           7u
#define OW_MARK_CLEAR            0xFFu

/* Action directives returned by ow_react_step(). */
#define OW_REACT_ACT_IDLE        0u
#define OW_REACT_ACT_CLEAR       1u
#define OW_REACT_ACT_LOOK_PLAYER 2u
#define OW_REACT_ACT_LOOK_AROUND 3u
#define OW_REACT_ACT_FLEE        4u
#define OW_REACT_ACT_CHASE       5u

/*
 * Advance an overworld wild Pokémon's reaction state by one field tick.
 * Wild Pokémon notice a nearby player even before the player steps onto their
 * terrain (turning to watch with '...'), but only chase, flee, or pounce once
 * the player is on the spawn's terrain (e.g. grass or water).
 */
static inline uint32_t ow_react_step(int32_t react,
                                     uint32_t sameLayer,
                                     int32_t adx,
                                     int32_t adz,
                                     uint32_t onTerrain,
                                     uint32_t giveUp,
                                     uint32_t noticeWait,
                                     uint32_t searchWait,
                                     uint8_t *ioState,
                                     uint8_t *ioWait,
                                     uint8_t *outMark) {
    uint32_t st = *ioState;
    if (react == 0) {
        *outMark = OW_MARK_CLEAR;
        if (st != OW_AGGRO_IDLE) {
            *ioState = OW_AGGRO_IDLE;
            return OW_REACT_ACT_CLEAR;
        }
        return OW_REACT_ACT_IDLE;
    }

    int32_t sight = react < 0 ? -react : react;
    uint32_t active = (st != OW_AGGRO_IDLE && st != OW_AGGRO_SEARCHING) ? 1u : 0u;
    int32_t range = sight + ((onTerrain != 0u && active != 0u) ? (int32_t)giveUp : 0);
    uint32_t inSight = (sameLayer != 0u && adx <= range && adz <= range) ? 1u : 0u;

    if (inSight == 0u) {
        if (st == OW_AGGRO_IDLE) {
            *outMark = OW_MARK_CLEAR;
            return OW_REACT_ACT_IDLE;
        }
        if (st == OW_AGGRO_CHASING || st == OW_AGGRO_SEARCHING) {
            if (st != OW_AGGRO_SEARCHING) {
                *ioState = OW_AGGRO_SEARCHING;
                *ioWait = (uint8_t)searchWait;
            } else if (*ioWait == 0u) {
                *ioState = OW_AGGRO_IDLE;
                *outMark = OW_MARK_CLEAR;
                return OW_REACT_ACT_CLEAR;
            }
            *outMark = OW_MARK_QUESTION;
            return OW_REACT_ACT_LOOK_AROUND;
        }
        *ioState = OW_AGGRO_IDLE;
        *outMark = OW_MARK_CLEAR;
        return OW_REACT_ACT_CLEAR;
    }

    if (react < 0) {
        if (onTerrain == 0u) {
            if (st != OW_AGGRO_SPOOKED) {
                *ioState = OW_AGGRO_SPOOKED;
                *ioWait = (st == OW_AGGRO_FLEEING) ? 0u : (uint8_t)noticeWait;
            }
            *outMark = OW_MARK_ELLIPSIS;
            return OW_REACT_ACT_LOOK_PLAYER;
        }
        if (st != OW_AGGRO_SPOOKED && st != OW_AGGRO_FLEEING) {
            *ioState = OW_AGGRO_SPOOKED;
            *ioWait = (uint8_t)noticeWait;
            *outMark = OW_MARK_ELLIPSIS;
            return OW_REACT_ACT_LOOK_PLAYER;
        }
        if (st == OW_AGGRO_SPOOKED) {
            if (*ioWait != 0u) {
                *outMark = OW_MARK_ELLIPSIS;
                return OW_REACT_ACT_LOOK_PLAYER;
            }
            *ioState = OW_AGGRO_FLEEING;
        }
        *outMark = OW_MARK_SCARED;
        return OW_REACT_ACT_FLEE;
    }

    if (onTerrain == 0u) {
        if (st != OW_AGGRO_NOTICE) {
            *ioState = OW_AGGRO_NOTICE;
            *ioWait = (st == OW_AGGRO_CHASING || st == OW_AGGRO_SEARCHING) ? 0u : (uint8_t)noticeWait;
        }
        *outMark = OW_MARK_ELLIPSIS;
        return OW_REACT_ACT_LOOK_PLAYER;
    }
    if (st == OW_AGGRO_IDLE || st == OW_AGGRO_SPOOKED || st == OW_AGGRO_FLEEING) {
        *ioState = OW_AGGRO_NOTICE;
        *ioWait = (uint8_t)noticeWait;
        *outMark = OW_MARK_ELLIPSIS;
        return OW_REACT_ACT_LOOK_PLAYER;
    }
    if (st == OW_AGGRO_NOTICE) {
        if (*ioWait != 0u) {
            *outMark = OW_MARK_ELLIPSIS;
            return OW_REACT_ACT_LOOK_PLAYER;
        }
        *ioState = OW_AGGRO_CHASING;
    } else if (st == OW_AGGRO_SEARCHING) {
        *ioState = OW_AGGRO_CHASING;
        *ioWait = 0u;
    }
    *outMark = OW_MARK_ANGRY;
    return OW_REACT_ACT_CHASE;
}

/* Grace/reaction states whose countdowns track real-world time under Fast-Forward. */
static inline uint32_t ow_is_grace_state(uint32_t st) {
    return (st == OW_AGGRO_GRACE || st == OW_AGGRO_NOTICE || st == OW_AGGRO_SPOOKED) ? 1u : 0u;
}

/*
 * Advance a real-world 30 Hz tick accumulator from monotonic hardware clock ticks
 * (e.g. 3DS ARM11 svcGetSystemTick() at 268,111,856 Hz -> 8,963,040 ticks per
 * 33.43 ms DS field tick). Keeps overworld grace periods consistent in real-world
 * time under Fast-Forward while clamping long pauses (HOME Menu / battle / sleep)
 * to a single normal field tick.
 */
static inline uint32_t ow_real_tick_step(uint64_t nowTicks,
                                         uint64_t ticksPerFieldTick,
                                         uint8_t *ioInit,
                                         uint64_t *ioLastTicks,
                                         uint64_t *ioFracTicks) {
    if (*ioInit == 0u) {
        *ioInit = 1u;
        *ioLastTicks = nowTicks;
        *ioFracTicks = 0u;
        return 1u;
    }
    uint64_t dt = nowTicks - *ioLastTicks;
    *ioLastTicks = nowTicks;
    if (dt > ticksPerFieldTick * 2u) {
        dt = ticksPerFieldTick;
    }
    *ioFracTicks += dt;
    uint32_t adv = 0u;
    while (*ioFracTicks >= ticksPerFieldTick) {
        *ioFracTicks -= ticksPerFieldTick;
        adv++;
    }
    return adv;
}

#endif /* BOUNDLESS_OW_INTERACT_H */
