#ifndef UNWRITTEN_SAFARI_H
#define UNWRITTEN_SAFARI_H

#include <stdint.h>

typedef struct {
    uint8_t catchRate, escapeRate;
    uint8_t catchStage, escapeStage;
} UnwrittenSafari;

static inline unsigned unwritten_safari_adjust(unsigned rate, unsigned stage)
{
    return stage < 6 ? rate * 2 / (8 - stage) : rate * (stage - 4) / 2;
}

static inline void unwritten_safari_bait(UnwrittenSafari *s, unsigned roll)
{
    if (s->catchStage < 12) s->catchStage++;
    if (roll % 10 && s->escapeStage < 12) s->escapeStage++;
}

static inline void unwritten_safari_mud(UnwrittenSafari *s, unsigned roll)
{
    if (s->escapeStage) s->escapeStage--;
    if (roll % 10 && s->catchStage) s->catchStage--;
}

static inline int unwritten_safari_flees(const UnwrittenSafari *s, unsigned roll)
{
    return roll % 255 <= unwritten_safari_adjust(s->escapeRate, s->escapeStage);
}

static inline unsigned unwritten_safari_threshold(const UnwrittenSafari *s)
{
    // Full health and a 1.5x Safari Ball. Round the stage before the ball modifier.
    unsigned rate = unwritten_safari_adjust(s->catchRate, s->catchStage) / 2;
    if (rate >= 255) return 65536;
    if (!rate) return 0;

    // Platinum uses two integer square roots. The fourth root is always below 64.
    unsigned ratio = (255u << 16) / rate;
    unsigned root = 0;
    for (unsigned bit = 32; bit; bit >>= 1) {
        unsigned n = root | bit;
        if (n * n * n * n <= ratio) root = n;
    }
    return (65535u << 4) / root;
}

#endif
