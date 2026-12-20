#ifndef BB2_COMPAT_H
#define BB2_COMPAT_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifndef NULL
#define NULL ((void *)0)
#endif

#ifdef __cplusplus
extern "C" {
#endif

#define BB2_AL4_BASE 0x021FD080u
#define BB2_AL6_BASE 0x02232080u

#define BB2_COMPAT_VERSION_STAMP "boundless-b2 1.1.0-enhanced-redux"
#define BB2_V11_AL4_MIN_SIZE     150000u

/* Initialize Boundless Black 2 compat tables from an in-memory romfs:/boundless_al4.bin image. */
bool bb2_compat_init_buf(const uint8_t *file_buf, size_t file_size);

/* Optional Collection r27/r29.1 AL[6] image (romfs:/boundless_al6.bin). */
bool bb2_compat_init_al6_buf(const uint8_t *file_buf, size_t file_size);

/* Optional Definitive Moves AL[8] image (romfs:/boundless_al8.bin). */
bool bb2_compat_init_al8_buf(const uint8_t *file_buf, size_t file_size);

/* Optional OST V24/V25/V35+ wild species BGM table (romfs:/boundless_ost_wild.bin). */
bool bb2_compat_init_wild_bgm_buf(const uint8_t *file_buf, size_t file_size);

/* Verify loaded RomFS tables (and optional romfs:/compat_version.txt contents) match this ELF. */
bool bb2_compat_verify_romfs(const char *compat_version_txt, char *err_buf, size_t err_buf_len);

/* Read-only access to AL[4] constant tables extracted from the user's ROM. */
const uint8_t *bb2_al4_ptr(uint32_t ds_addr, size_t min_bytes);
uint8_t bb2_al4_u8(uint32_t ds_addr);
uint16_t bb2_al4_u16(uint32_t ds_addr);
uint32_t bb2_al4_u32(uint32_t ds_addr);

/* Read-only access to optional Collection r27/r29.1 AL[6] tables extracted from the user's ROM. */
const uint8_t *bb2_al6_ptr(uint32_t ds_addr, size_t min_bytes);
uint32_t bb2_al6_u32(uint32_t ds_addr);
uint32_t bb2_al6_base(void);
size_t bb2_al6_size(void);
uint32_t bb2_al6_find(const uint8_t *needle, size_t needle_len);

/* Read-only access to optional Definitive Moves AL[8] tables extracted from the user's ROM. */
const uint8_t *bb2_al8_ptr(uint32_t ds_addr, size_t min_bytes);
uint32_t bb2_al8_base(void);
size_t bb2_al8_size(void);

/* Read-only access to optional OST wild species BGM table ({u16 species, u16 packed}[]). */
const uint8_t *bb2_wild_bgm_table(uint32_t *out_count);

#ifdef __cplusplus
}
#endif

#endif /* BB2_COMPAT_H */
