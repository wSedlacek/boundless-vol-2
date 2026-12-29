#ifndef UNWRITTEN_SLOTS_H
#define UNWRITTEN_SLOTS_H

#include <stdbool.h>
#include <stdint.h>

enum { VEILSTONE_GAME_CORNER = 136, VEILSTONE_BONUS_EARNED = 19, VEILSTONE_SPINS = 15 };
enum { SLOT_NORMAL, SLOT_SHINY, SLOT_DITTO };
enum { MOON_YELLOW, MOON_RED, MOON_WHITE };

typedef struct {
    bool enabled, visiting, missed, guaranteed, special, tired;
    uint8_t tier, jackpot, stamina, variant, moon, order[3], step, remaining, target;
    uint16_t round;
} VeilstoneBonus;

// Reforged's room shuffle uses a save-local seed. Keep the field RNG untouched.
static inline unsigned veilstone_tier(uint32_t seed, unsigned machine)
{
    uint8_t tiers[] = {0,5,1,1,4,4,2,2,2,3,3,3};
    for (unsigned i = 0; i < 11; i++) {
        for (unsigned j = i + 1; j < 12; j++) {
            seed = seed * 0x41C64E6Du + 0x6073u;
            unsigned k = (seed >> 16) % 12;
            uint8_t tmp = tiers[i];
            tiers[i] = tiers[k];
            tiers[k] = tmp;
        }
    }
    return tiers[machine % 12];
}

// Overlay 101 chooses a jackpot and stamina together, then rolls the face.
static inline void veilstone_visit(VeilstoneBonus *b, unsigned qualityRoll, unsigned faceRoll)
{
    static const uint8_t weights[6][6] = {
        {5,10,10,10,15,50}, {5,10,10,10,15,50}, {5,15,10,15,15,40},
        {5,15,15,15,10,40}, {5,20,15,20,10,30}, {5,20,15,20,10,30}
    };
    static const uint8_t result[] = {3,1,5,2,4,0};
    const uint8_t *w = weights[b->tier];
    unsigned roll = qualityRoll % 100, i = 0;
    while (i < 5 && roll >= w[i]) {
        roll -= w[i];
        i++;
    }
    b->jackpot = result[i] / 3;
    unsigned quality = result[i] % 3;
    static const uint8_t shiny[] = {5,20,75}, ditto[] = {75,20,5};
    b->stamina = 50 + 20 * quality;
    b->variant = faceRoll % 100 < shiny[quality] ? SLOT_SHINY :
                 faceRoll % 100 >= 100u - ditto[quality] ? SLOT_DITTO : SLOT_NORMAL;
    b->visiting = true;
}

static inline void veilstone_round(VeilstoneBonus *b)
{
    if (b->round < 999) b->round++;
    b->remaining = VEILSTONE_SPINS;
    b->guaranteed = b->special = b->tired = false;
}

static inline void veilstone_spin(VeilstoneBonus *b, unsigned order, unsigned red, unsigned white)
{
    static const uint8_t orders[6][3] = {
        {0,1,2}, {0,2,1}, {1,0,2}, {1,2,0}, {2,0,1}, {2,1,0}
    };
    for (unsigned i = 0; i < 3; i++) b->order[i] = orders[order % 6][i];
    b->step = 0;
    b->missed = false;
    b->moon = MOON_YELLOW;
    if (!b->special) {
        unsigned rate = (b->tier / 2) * 2;
        if (red % 100 < 3 + rate) b->moon = MOON_RED;
        else if (white % 100 < 1 + rate) b->moon = MOON_WHITE;
        b->special = b->moon != MOON_YELLOW;
    }
}

// A quit discards the session. Only a natural end reports a completed streak.
static inline unsigned veilstone_result(VeilstoneBonus *b, unsigned continuation, unsigned decay)
{
    if (!b->remaining) return 0;
    if (!b->missed && b->moon == MOON_WHITE) b->guaranteed = true;
    if (!b->missed && b->moon == MOON_RED) b->tired = true;
    if (--b->remaining) return 0;

    if (b->guaranteed || continuation % 100 < b->stamina) {
        static const uint8_t ten[] = {25,20,15,15,10,5}, five[] = {20,15,15,15,15,10};
        unsigned chance = decay % 100;
        unsigned loss = b->tired || chance < ten[b->tier] ? 10 :
                        chance < ten[b->tier] + five[b->tier] ? 5 : 0;
        b->stamina = b->stamina > loss ? b->stamina - loss : 0;
        veilstone_round(b);
        return 0;
    }
    unsigned finished = b->round;
    *b = (VeilstoneBonus){.enabled = true, .tier = b->tier};
    return finished;
}

#endif
