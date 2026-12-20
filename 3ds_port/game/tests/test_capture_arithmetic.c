/* Exhaustive capture blend arithmetic + same-bank feedback (title path). Host-only. */
#include "capture_arith.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned widen6(unsigned c)
{
    return (c << 2) | (c >> 4);
}

static unsigned expected(unsigned a, unsigned b, unsigned fa, unsigned fb, int aa, int ab)
{
    if (fa > 16) {
        fa = 16;
    }
    if (fb > 16) {
        fb = 16;
    }
    unsigned out = ((aa ? a * fa : 0) + (ab ? b * fb : 0) + 8) / 16;
    return out > 31 ? 31 : out;
}

int main(void)
{
    uint8_t *mem = calloc(0x20000, 1), *previous = calloc(0x20000, 1);
    uint8_t *dst[8];
    const uint8_t *src[8];
    uint32_t dots[256];
    unsigned factors[19];
    unsigned alpha[3] = {0, 1, 31};
    unsigned checks = 0;
    unsigned i, ai, ab, fi, fj, b, x, frame;

    assert(mem && previous);
    for (i = 0; i < 8; i++) {
        dst[i] = mem + i * 16384;
        src[i] = previous + i * 16384;
    }
    for (i = 0; i < 17; i++) {
        factors[i] = i;
    }
    factors[17] = 17;
    factors[18] = 31;

    for (ai = 0; ai < 3; ai++) {
        for (ab = 0; ab < 2; ab++) {
            for (fi = 0; fi < 19; fi++) {
                for (fj = 0; fj < 19; fj++) {
                    for (b = 0; b < 32; b++) {
                        unsigned fa = factors[fi], fb = factors[fj];
                        for (x = 0; x < 128; x++) {
                            unsigned a = x & 63, a8 = (alpha[ai] << 3) | (alpha[ai] >> 2);
                            dots[x] = (a8 << 24) | (widen6(a) << 16) | (widen6(63 - a) << 8) | widen6((a * 7) & 63);
                            uint16_t old = (uint16_t)(b | ((31 - b) << 5) | (((b * 7) & 31) << 10) | (ab << 15));
                            memcpy(previous + x * 2, &old, 2);
                        }
                        /* 128x128 A+B, source A = 3D */
                        assert(nitro_capture_line(0xc1000000u | fa | (fb << 8), 0, 0, NULL, dots, dst, src) == 128);
                        for (x = 0; x < 128; x++) {
                            unsigned a = x & 63;
                            uint16_t actual;
                            unsigned want =
                                expected(a >> 1, b, fa, fb, alpha[ai] != 0, (int)ab) |
                                (expected((63 - a) >> 1, 31 - b, fa, fb, alpha[ai] != 0, (int)ab) << 5) |
                                (expected(((a * 7) & 63) >> 1, (b * 7) & 31, fa, fb, alpha[ai] != 0, (int)ab) << 10) |
                                ((((alpha[ai] != 0 && fa != 0) || (ab && fb != 0)) ? 1u : 0u) << 15);
                            memcpy(&actual, mem + x * 2, 2);
                            assert(actual == want);
                            checks++;
                        }
                    }
                }
            }
        }
    }

    /* Same-bank feedback, as used by the title. Quantize after every frame. */
    for (i = 0; i < 8; i++) {
        src[i] = dst[i];
    }
    {
        uint16_t history[128];
        memset(history, 0, sizeof(history));
        memset(mem, 0, 0x20000);
        for (frame = 0; frame < 1000; frame++) {
            unsigned fa = frame & 1 ? 8 : 12, fb = 16 - fa;
            for (x = 0; x < 128; x++) {
                dots[x] = 0xff000000u | widen6((x + frame) & 63) * 0x10101u;
            }
            assert(nitro_capture_line(0xc1000000u | fa | (fb << 8), 0, 0, NULL, dots, dst, src) == 128);
            for (x = 0; x < 128; x++) {
                unsigned a = ((x + frame) & 63) >> 1;
                uint16_t actual;
                unsigned c = expected(a, history[x] & 31, fa, fb, 1, history[x] >> 15);
                history[x] = (uint16_t)(0x8000u | c | (c << 5) | (c << 10));
                memcpy(&actual, mem + x * 2, 2);
                assert(actual == history[x]);
                checks++;
            }
        }
    }

    free(mem);
    free(previous);
    printf("Capture arithmetic: %u exact captured-halfword checks, including 1000 feedback frames, pass\n", checks);
    return 0;
}
