#ifndef BB2_B2ST_H
#define BB2_B2ST_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifndef NULL
#define NULL ((void *)0)
#endif

#ifdef __cplusplus
extern "C" {
#endif

/* Returns true if the MultiCellDataBank uses Boundless 0xB202 or 0xB203 magic
 * (single-cell sprites needing Z-offset suppression during MultiCellSprite_DrawQuad). */
bool bb2_b2st_suppress_z(const void *mc_bank);

/* Decodes the active B2ST animation frame (v5 LZ11 or v6 raw DEFLATE w/ preset dict)
 * when mc_bank has magic 0xB203 and bin+0x40 has "B2ST", and uploads the 4bpp rows
 * to texture VRAM via GX_LoadTex. Returns true if an upload occurred. */
bool bb2_b2st_step_and_upload(const void *mc_bank,
                              void *bin,
                              uint16_t fallback_frame_idx,
                              bool load_tcb_busy,
                              uint32_t vram_tex_addr,
                              uint32_t *out_row_bytes,
                              uint32_t *out_height,
                              const uint8_t **out_pixels);

#ifdef __cplusplus
}
#endif

#endif /* BB2_B2ST_H */
