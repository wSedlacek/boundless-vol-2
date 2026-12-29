#ifndef BB2_TRAINER_DIFFICULTY_H
#define BB2_TRAINER_DIFFICULTY_H

#include <stdint.h>

/* The last TRPOKE member is an empty TR3D header in Vol. I.
 * Unwritten moves the member after its additional trainers. */
static inline uint16_t bb2_tr3d_count(const uint32_t header[4])
{
    if (header[0] != 0x44335254u || (uint16_t)header[1] != 1u || header[2] != 288u)
        return 0;
    return (uint16_t)(header[1] >> 16);
}

#endif
