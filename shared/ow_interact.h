#ifndef BOUNDLESS_OW_INTERACT_H
#define BOUNDLESS_OW_INTERACT_H

#include <stdint.h>
#include "ow_temperament.h"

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
#define OW_AGGRO_SETTLED         7u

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

typedef struct {
    int16_t x, z;
    uint8_t pressure, nature;
} OwPursuit;

/* Compare both player positions to the same target tile. A fleeing Pokémon
 * can keep its distance even while the player follows it step for step. */
static inline uint32_t ow_pursuit_step(OwPursuit *p, int32_t x, int32_t z,
                                       int32_t mx, int32_t mz, uint32_t reachable) {
    int32_t dx = x - p->x, dz = z - p->z;
    p->x = (int16_t)x;
    p->z = (int16_t)z;
    int32_t rx = mx - x, rz = mz - z;
    if (!reachable || rx < -4 || rx > 4 || rz < -4 || rz > 4) {
        p->pressure = 0;
    } else if (dx * rx + dz * rz < 0) {
        p->pressure = 0;
    } else if ((uint32_t)dx * dx + (uint32_t)dz * dz == 1) {
        p->pressure = p->pressure ? 48 : 18;
    } else if (p->pressure) {
        p->pressure--;
    }
    return p->pressure > 18;
}

/* Keep casual steps at 32 or 16 frames. Reserve faster commands for reactions. */
static inline uint32_t ow_wander_walk(uint32_t speed) {
    return speed < 60u ? 4u : 8u;
}

static inline uint32_t ow_wander_interval(uint32_t speed, uint32_t seed) {
    if (speed > 128u) speed = 128u;
    return 132u - (speed >> 1) + ((seed >> 17) & 31u);
}

#define OW_SPAWN_GRACE_TICKS 4u
/* After a battle, the next adjacent wild Pokémon waits this long before pouncing (~1.5 s). */
#define OW_POUNCE_COOLDOWN_TICKS 45u
/* Field ticks a player's running/biking noise lingers after a fast step (~0.27 s). */
#define OW_RUN_NOISE_TICKS 8u
#define OW_RUN_SPEED_BONUS 30u

/* True when the player's action command is running (DASH/DASH_UPHILL) or biking (WALK_2F). */
static inline uint32_t ow_acmd_is_fast(uint16_t acmd) {
    return ((acmd >= 0x14u && acmd <= 0x17u) ||
            (acmd >= 0x58u && acmd <= 0x5Bu) ||
            (acmd >= 0xA3u && acmd <= 0xA6u)) ? 1u : 0u;
}

/* Advance player running/biking noise timer once per field tick; returns 1 while noisy/running. */
static inline uint32_t ow_run_noise_step(uint16_t playerAcmd, uint8_t *ioRunTimer) {
    if (ow_acmd_is_fast(playerAcmd)) {
        *ioRunTimer = (uint8_t)OW_RUN_NOISE_TICKS;
    } else if (*ioRunTimer != 0u) {
        (*ioRunTimer)--;
    }
    return *ioRunTimer != 0u ? 1u : 0u;
}

/*
 * Whether an unaware wild Pokémon facing `faceDir` detects a player at offset
 * `(dx, dz) = (player - wild)`. Walking/standing is only detected inside the
 * forward vision cone (`fwd > 0 && side <= fwd + 1`) within `sight` tiles so
 * players can sneak up from behind or the side. Running/biking breaks stealth
 * (audible in all directions within `sight`, and visible 1 tile farther ahead).
 */
static inline uint32_t ow_can_detect(int32_t dx, int32_t dz, uint32_t faceDir,
                                     int32_t sight, uint32_t running) {
    int32_t adx = dx < 0 ? -dx : dx;
    int32_t adz = dz < 0 ? -dz : dz;
    int32_t fwd, side;
    switch (faceDir & 3u) {
    case 0u: fwd = -dz; side = adx; break; /* UP */
    case 1u: fwd =  dz; side = adx; break; /* DOWN */
    case 2u: fwd = -dx; side = adz; break; /* LEFT */
    default: fwd =  dx; side = adz; break; /* RIGHT */
    }
    if (running != 0u && adx <= sight && adz <= sight) {
        return 1u;
    }
    int32_t visRange = sight + (running != 0u ? 1 : 0);
    return (fwd > 0 && side <= fwd + 1 && adx <= visRange && adz <= visRange) ? 1u : 0u;
}

static inline uint32_t ow_notice_ticks(uint32_t tier, int32_t react, uint32_t repel,
                                       uint32_t hash, uint32_t running) {
    static const uint8_t base[7] = { 5, 8, 10, 14, 18, 13, 9 };
    uint32_t ticks;
    if (react > 0) {
        /* Territorial, aggressive and ferocious chasers pause 8, 6 and 4 ticks. */
        ticks = 8u - 2u * (tier - OW_TEMP_TERRITORIAL) + ((hash >> 6) & 3u);
    } else {
        ticks = base[tier];
        if (react < 0 && repel && ticks > 8u) ticks = 8u;
        ticks += ((hash >> 6) & 7u);
    }
    if (running != 0u) {
        ticks = (ticks + 1u) >> 1;
        if (ticks < 2u) ticks = 2u;
    }
    return ticks;
}

/* Gen V nature order. Skittish individuals startle a little sooner. */
static inline int32_t ow_startle_delay(uint32_t nature) {
    static const int8_t delay[25] = {
         0, -1,  2,  0,  0,  2,  0,  2, -1,  0,
        -2, -2,  0, -1, -1,  0, -1,  1,  0, -1,
         2, -1,  1,  0,  0
    };
    return nature < 25 ? delay[nature] : 0;
}

/* What the wild Pokémon and the player's lead size each other up by. */
typedef struct {
    uint16_t power;
    uint8_t type[2];
} OwCombatant;

/* Battle stats minus the flat terms (5 each, plus level + 10 on HP), so power scales with level. */
static inline uint16_t ow_stat_power(uint32_t statSum, uint32_t level) {
    return (uint16_t)(statSum > level + 35u ? statSum - level - 35u : 1u);
}

/* How hard a Pokémon's best STAB type hits, in 64ths of a neutral matchup: 112 at 4x, 80 at 2x,
 * 56 resisted, 52 at 1/4x and 48 when immune. `chart` is the game's 18x18 table (0 immune,
 * 2 resisted, 4 neutral, 8 super effective). */
static inline uint32_t ow_type_force(const uint8_t *chart, const uint8_t *atk, const uint8_t *def) {
    uint32_t best = 0u;
    for (uint32_t a = 0u; a < 2u; ++a) {
        const uint8_t *row = chart + atk[a] * 18u;
        uint32_t hit = row[def[0]] * (def[1] == def[0] ? 4u : row[def[1]]);
        if (hit > best) best = hit;
    }
    return 48u + best;
}

/*
 * How far the wild Pokémon outclasses the lead (negative: is outclassed), in levels of its own
 * growth: two of the same species differ by exactly their level gap in a neutral matchup.
 */
static inline int32_t ow_threat_gap(const uint8_t *chart, uint32_t wildLevel,
                                    const OwCombatant *wild, const OwCombatant *lead) {
    int32_t own = (int32_t)(wild->power * ow_type_force(chart, wild->type, lead->type));
    int32_t foe = (int32_t)(lead->power * ow_type_force(chart, lead->type, wild->type));
    return (int32_t)wildLevel * (own - foe) / own;
}

/*
 * Signed reaction of a wild Pokémon: +sight (Chebyshev tiles) to chase, -sight to flee, 0 if
 * unbothered. `gap` comes from ow_threat_gap; `hash` gives each individual stable courage (-3..+3)
 * and sight (-1..+1) noise. A repelled Pokémon always flees.
 *
 *   tier            sight   chases (gap >= chase)   flees (-gap >= flee)
 *   0 timid         5       never                   -5
 *   1 shy           4       never                   +1
 *   2 wary          3       never                   +5
 *   3 calm          3       never                   never
 *   4 territorial   3       -3                      +12
 *   5 aggressive    4       -7                      +20
 *   6 ferocious     5       -15                     never
 *
 * Aggressive and ferocious spawns past their window still chase with a chance out of 256 that
 * halves every 16 levels toward a small floor, so a few always pick a hopeless fight.
 */
static inline int32_t ow_reaction(uint32_t tier, uint32_t hash, int32_t gap,
                                  uint32_t repelled, uint32_t running) {
    static const uint8_t kSight[7]  = { 5, 4, 3, 3, 3, 4, 5 };
    static const int8_t  kChase[3]  = { -3, -7, -15 };
    static const int8_t  kFlee[6]   = { -5, 1, 5, 0, 12, 20 };
    static const uint8_t kFloor[2]  = { 8, 20 };
    static const uint8_t kSpan[2]   = { 112, 160 };
    if (tier == OW_TEMP_CALM && !repelled) return 0;

    uint32_t sv = (hash >> 4) & 3u;
    int32_t sight = (int32_t)kSight[tier] + (sv == 3u) - (sv == 0u);
    if (repelled) return -sight;

    gap += (int32_t)((hash & 3u) + ((hash >> 2) & 3u)) - 3;
    int32_t chaseGap = gap + (running ? 3 : 0);
    if (tier >= OW_TEMP_TERRITORIAL && chaseGap >= kChase[tier - OW_TEMP_TERRITORIAL]) return sight;
    if (tier >= OW_TEMP_AGGRESSIVE) {
        uint32_t excess = (uint32_t)(kChase[tier - OW_TEMP_TERRITORIAL] - chaseGap);
        uint32_t span = kSpan[tier - OW_TEMP_AGGRESSIVE];
        uint32_t q = excess >> 4;
        uint32_t hi = q < 8u ? span >> q : 0u;
        uint32_t chance = kFloor[tier - OW_TEMP_AGGRESSIVE] + hi - (((hi - (hi >> 1)) * (excess & 15u)) >> 4);
        if ((hash >> 24) < chance) return sight;
    }
    int32_t fleeGap = gap - (running ? 5 : 0);
    return tier != OW_TEMP_FEROCIOUS && -fleeGap >= kFlee[tier] ? -sight : 0;
}

/*
 * Advance an overworld wild Pokémon's reaction state by one field tick.
 * Unaware wild Pokémon only detect a walking player inside their forward vision
 * cone (allowing stealth approach from behind/side), while running/biking is
 * audible in all directions and visible 1 tile farther ahead. Fearful/repelled
 * Pokémon (react < 0) flee even when the player is outside their terrain, while
 * aggressive Pokémon (react > 0) only chase or pounce on matching terrain.
 */
static inline uint32_t ow_react_step(int32_t react,
                                     uint32_t sameLayer,
                                     int32_t dx,
                                     int32_t dz,
                                     uint32_t faceDir,
                                     uint32_t running,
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

    uint32_t canAct = (react < 0 || onTerrain != 0u) ? 1u : 0u;
    int32_t sight = react < 0 ? -react : react;
    uint32_t active = (st != OW_AGGRO_IDLE && st != OW_AGGRO_SEARCHING) ? 1u : 0u;
    uint32_t inSight = 0u;
    if (sameLayer != 0u) {
        if (active != 0u) {
            int32_t adx = dx < 0 ? -dx : dx;
            int32_t adz = dz < 0 ? -dz : dz;
            int32_t range = sight + (canAct != 0u ? (int32_t)giveUp : 0);
            inSight = (adx <= range && adz <= range) ? 1u : 0u;
        } else {
            inSight = ow_can_detect(dx, dz, faceDir, sight, running);
        }
    }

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

    uint32_t notice = react < 0 ? OW_AGGRO_SPOOKED : OW_AGGRO_NOTICE;
    uint32_t moving = react < 0 ? OW_AGGRO_FLEEING : OW_AGGRO_CHASING;
    if (st == OW_AGGRO_SETTLED) {
        if (!canAct) {
            *outMark = OW_MARK_CLEAR;
            return OW_REACT_ACT_IDLE;
        }
        if (react > 0 && *ioWait < 2u) *ioWait = 2u;
    } else if (st == moving || (react > 0 && st == OW_AGGRO_SEARCHING)) {
        if (st == OW_AGGRO_SEARCHING) *ioWait = 0;
    } else {
        if (st != notice) {
            *ioState = (uint8_t)notice;
            *ioWait = (uint8_t)noticeWait;
        }
        if (*ioWait) {
            *outMark = OW_MARK_ELLIPSIS;
            return OW_REACT_ACT_LOOK_PLAYER;
        }
    }

    if (!canAct) {
        /* Release the wander timer once, without noticing the same player again. */
        *ioState = OW_AGGRO_SETTLED;
        *outMark = OW_MARK_CLEAR;
        return OW_REACT_ACT_CLEAR;
    }
    *ioState = (uint8_t)moving;
    *outMark = react < 0 ? OW_MARK_SCARED : OW_MARK_ANGRY;
    return react < 0 ? OW_REACT_ACT_FLEE : OW_REACT_ACT_CHASE;
}

static inline uint32_t ow_threat_step(uint32_t pursued, uint32_t tier, uint32_t nature,
                                      int32_t react, uint32_t sameLayer, int32_t dx, int32_t dz,
                                      uint32_t faceDir, uint32_t running,
                                      uint32_t onTerrain, uint32_t giveUp, uint32_t noticeWait,
                                      uint32_t searchWait, uint8_t *state, uint8_t *wait, uint8_t *mark) {
    int32_t delay = ow_startle_delay(nature);
    if (pursued) {
        /* Calm species stand their ground during active pursuit only.
         * Never reverse a retreat caused by a stronger lead or Repel. */
        if (!react && tier == OW_TEMP_CALM) {
            *state = OW_AGGRO_SPOOKED;
            *mark = OW_MARK_ELLIPSIS;
            return OW_REACT_ACT_LOOK_PLAYER;
        }
        if (!react) react = tier >= OW_TEMP_TERRITORIAL ? 4 : -4;
        noticeWait = react > 0 ? 3u + OW_TEMP_FEROCIOUS - tier : 3u + tier;
    }
    int32_t effNotice = (int32_t)noticeWait + delay;
    if (effNotice < 1) effNotice = 1;
    if ((pursued || running) &&
        (*state == OW_AGGRO_NOTICE || *state == OW_AGGRO_SPOOKED) &&
        *wait > (uint32_t)effNotice) {
        *wait = (uint8_t)effNotice;
    }
    return ow_react_step(react, sameLayer, dx, dz, faceDir, running, onTerrain, giveUp,
                         (uint32_t)effNotice, searchWait, state, wait, mark);
}

#define OW_PURSUIT_SPEED_BONUS 25u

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
