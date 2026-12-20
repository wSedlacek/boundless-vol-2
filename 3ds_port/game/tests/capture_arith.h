/* DS display-capture blend arithmetic (ARCHITECTURE §6.6 / frigate-base kernel).
 * Pure host-side reference: no GPU, HAL, or I/O. Resident GPU capture must match. */
#ifndef NITRO_CAPTURE_ARITH_H
#define NITRO_CAPTURE_ARITH_H
#include <stddef.h>
#include <stdint.h>

#define NITRO_CAPTURE_BANK_PAGES 8
#define NITRO_CAPTURE_PAGE_HALFWORDS 0x2000u
#define NITRO_CAPTURE_BANK_HALFWORDS (NITRO_CAPTURE_BANK_PAGES * NITRO_CAPTURE_PAGE_HALFWORDS)

static inline unsigned nitro_capture_min16(unsigned value)
{
    return value > 16u ? 16u : value;
}

/* (A * alphaA * EVA + B * alphaB * EVB + 8) / 16 per RGB5 channel; opaque if a
 * counted source (nonzero factor) contributes. MelonDS / frigate-base rounding. */
uint16_t nitro_capture_blend(uint16_t value_a, uint16_t value_b, unsigned eva, unsigned evb);

/* One DISPCAPCNT line into dst bank pages. Returns captured width, or 0. */
unsigned nitro_capture_line(uint32_t dispcapcnt, uint32_t dispcnt, int line,
                            const uint32_t *source_a, const uint32_t *line_3d,
                            uint8_t *const dst[NITRO_CAPTURE_BANK_PAGES],
                            const uint8_t *const src_b[NITRO_CAPTURE_BANK_PAGES]);

#endif
