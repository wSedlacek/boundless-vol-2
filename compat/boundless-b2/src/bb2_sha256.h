#ifndef BB2_SHA256_H
#define BB2_SHA256_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint32_t state[8];
    uint64_t bitlen;
    uint8_t buf[64];
    size_t buflen;
} Bb2Sha256Ctx;

void bb2_sha256_init(Bb2Sha256Ctx *ctx);
void bb2_sha256_update(Bb2Sha256Ctx *ctx, const void *data, size_t len);
void bb2_sha256_final(Bb2Sha256Ctx *ctx, uint8_t out[32]);

#ifdef __cplusplus
}
#endif

#endif /* BB2_SHA256_H */
