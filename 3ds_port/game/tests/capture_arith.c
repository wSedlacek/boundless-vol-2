#include "capture_arith.h"
#include <string.h>

#define DISPCAPCNT_SOURCE_A_3D (1u << 24)
#define DISPCAPCNT_SOURCE_B_FIFO (1u << 25)

uint16_t nitro_capture_blend(uint16_t value_a, uint16_t value_b, unsigned eva, unsigned evb)
{
    unsigned a_a = value_a >> 15;
    unsigned a_b = value_b >> 15;
    unsigned r = ((value_a & 0x1Fu) * a_a * eva + (value_b & 0x1Fu) * a_b * evb + 8u) >> 4;
    unsigned g = (((value_a >> 5) & 0x1Fu) * a_a * eva + ((value_b >> 5) & 0x1Fu) * a_b * evb + 8u) >> 4;
    unsigned b = (((value_a >> 10) & 0x1Fu) * a_a * eva + ((value_b >> 10) & 0x1Fu) * a_b * evb + 8u) >> 4;
    unsigned a = (eva != 0 && a_a) || (evb != 0 && a_b);

    return (uint16_t)((r > 31u ? 31u : r) | ((g > 31u ? 31u : g) << 5) | ((b > 31u ? 31u : b) << 10) | (a << 15));
}

static void capture_size(uint32_t dispcapcnt, unsigned *width, unsigned *height)
{
    static const unsigned widths[4] = {128, 256, 256, 256};
    static const unsigned heights[4] = {128, 64, 128, 192};
    unsigned size = (dispcapcnt >> 20) & 3u;

    *width = widths[size];
    *height = heights[size];
}

static uint32_t write_start(uint32_t dispcapcnt, unsigned width, int line)
{
    return ((((dispcapcnt >> 18) & 3u) << 14) + (uint32_t)line * width) & (NITRO_CAPTURE_BANK_HALFWORDS - 1u);
}

static int bank_mapped(const uint8_t *const pages[NITRO_CAPTURE_BANK_PAGES])
{
    int i;

    for (i = 0; i < NITRO_CAPTURE_BANK_PAGES; i++) {
        if (pages[i] == NULL) {
            return 0;
        }
    }
    return 1;
}

static uint16_t source_a_3d(const uint32_t *line_3d, unsigned x)
{
    uint32_t dot = line_3d != NULL ? line_3d[x] : 0;

    return (uint16_t)(((dot >> 19) & 0x1Fu) | (((dot >> 11) & 0x1Fu) << 5) | (((dot >> 3) & 0x1Fu) << 10) |
                      (unsigned)((dot >> 27) != 0) << 15);
}

static uint16_t source_a_composed(const uint32_t *source_a, unsigned x)
{
    uint32_t dot = source_a[x];

    return (uint16_t)(((dot >> 17) & 0x1Fu) | (((dot >> 9) & 0x1Fu) << 5) | (((dot >> 1) & 0x1Fu) << 10) | (1u << 15));
}

unsigned nitro_capture_line(uint32_t dispcapcnt, uint32_t dispcnt, int line, const uint32_t *source_a,
                            const uint32_t *line_3d, uint8_t *const dst[NITRO_CAPTURE_BANK_PAGES],
                            const uint8_t *const src_b[NITRO_CAPTURE_BANK_PAGES])
{
    unsigned width, height;
    unsigned eva = nitro_capture_min16(dispcapcnt & 0x1Fu);
    unsigned evb = nitro_capture_min16((dispcapcnt >> 8) & 0x1Fu);
    unsigned source = (dispcapcnt >> 29) & 3u;
    int from_fifo = (dispcapcnt & DISPCAPCNT_SOURCE_B_FIFO) != 0;
    int have_b = from_fifo || bank_mapped(src_b);
    uint32_t dst_index, src_b_index = (uint32_t)line * 256u;
    uint16_t values_a[256], values_b[256], out[256];
    int source_a_is_3d = (dispcapcnt & DISPCAPCNT_SOURCE_A_3D) != 0;
    unsigned x;

    capture_size(dispcapcnt, &width, &height);
    if (line < 0 || (unsigned)line >= height || !bank_mapped((const uint8_t *const *)dst)) {
        return 0;
    }
    dst_index = write_start(dispcapcnt, width, line);
    if (((dispcnt >> 16) & 3u) != 2u) {
        src_b_index += ((dispcapcnt >> 26) & 3u) << 14;
    }
    src_b_index &= NITRO_CAPTURE_BANK_HALFWORDS - 1u;

    if (have_b && !from_fifo) {
        memcpy(values_b, src_b[src_b_index / NITRO_CAPTURE_PAGE_HALFWORDS] +
                             (src_b_index % NITRO_CAPTURE_PAGE_HALFWORDS) * 2u,
               width * 2u);
    } else {
        memset(values_b, 0, width * 2u);
    }
    if (source != 1u) {
        if (source_a_is_3d) {
            for (x = 0; x < width; x++) {
                values_a[x] = source_a_3d(line_3d, x);
            }
        } else if (source_a != NULL) {
            for (x = 0; x < width; x++) {
                values_a[x] = source_a_composed(source_a, x);
            }
        } else {
            memset(values_a, 0, width * 2u);
        }
    }
    if (source == 0u) {
        memcpy(out, values_a, width * 2u);
    } else if (source == 1u) {
        memcpy(out, values_b, width * 2u);
    } else {
        for (x = 0; x < width; x++) {
            out[x] = nitro_capture_blend(values_a[x], values_b[x], eva, evb);
        }
    }
    memcpy(dst[dst_index / NITRO_CAPTURE_PAGE_HALFWORDS] + (dst_index % NITRO_CAPTURE_PAGE_HALFWORDS) * 2u, out,
           width * 2u);
    return width;
}
