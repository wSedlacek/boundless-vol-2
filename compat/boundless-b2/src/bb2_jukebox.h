#ifndef BB2_JUKEBOX_H
#define BB2_JUKEBOX_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Persistent track ID in B2DEXEXT 'RGNV' EventWork 0x51FF (0 = Default). */
uint16_t bb2_jukebox_get_track(void);
void bb2_jukebox_set_track(uint16_t bgm_id);

/* Gameplay lifecycle (refcounted across FieldSound_Create/Free). */
void bb2_jukebox_set_gameplay_active(bool active);
bool bb2_jukebox_is_gameplay_active(void);

/* Shared override policy (delegates to shared/jukebox_catalog.h). */
bool bb2_jukebox_is_overridable_seq(uint16_t seq_id);
void bb2_jukebox_note_zone_bgm(uint16_t bgm_id);
uint16_t bb2_jukebox_get_restore_bgm(uint16_t fallback);
uint32_t bb2_jukebox_decide_zone_bgm(uint32_t orig_bgm);
/* Returns true if the FieldSound request should be dropped (e.g. fade-out). */
bool bb2_jukebox_filter_field_request(int *cmd, uint32_t *bgm, uint16_t *fade_out);

/* Catalog & Options UI helpers. */
uint32_t bb2_jukebox_track_count(void);
uint16_t bb2_jukebox_track_id(uint32_t idx);
uint32_t bb2_jukebox_find_index(uint16_t bgm_id);
uint32_t bb2_jukebox_step_track(uint32_t cur_idx, int dir);
uint32_t bb2_jukebox_step_category(uint32_t cur_idx, int dir);
void bb2_jukebox_format_label(uint32_t idx, char *buf, size_t cap);
void bb2_jukebox_format_desc(uint32_t idx, char *buf, size_t cap);

#ifdef __cplusplus
}
#endif

#endif /* BB2_JUKEBOX_H */
