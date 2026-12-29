#ifndef BB2_PML_H
#define BB2_PML_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifndef NULL
#define NULL ((void *)0)
#endif

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint16_t species;
    uint16_t form;
    uint16_t sprite_base;
    uint16_t icon_file;
    uint16_t icon_palette;
    uint16_t voice_id;
    uint16_t sprite_offset;
} Bb2FormAsset;

struct ArcTool;
#define BB2_ARC_BATCH_COUNT 64u
typedef struct {
    uint32_t first, count;
    struct { uint32_t start, end; } entries[BB2_ARC_BATCH_COUNT];
    uint8_t data[8192];
} Bb2ArcBatch;

bool bb2_arc_read_batch(struct ArcTool *arc, uint32_t first, Bb2ArcBatch *batch);

/* Domain A helpers */
uint32_t bb2_remap_arc_file_id(uint32_t arc_id, uint32_t file_id);
bool bb2_area_has_seasons(uint16_t area_id);
void bb2_set_drawing_field_billboards(bool active);
bool bb2_should_suppress_billboard_fog(uint16_t zone_id);

/* Domain C helpers: species, forms, icons, sprites, exp, level caps, evolution */
bool bb2_find_form_asset(uint16_t species, uint16_t form, Bb2FormAsset *out);
bool bb2_get_icon_index(uint16_t species, uint16_t form, bool egg, uint32_t *out_idx);
bool bb2_get_icon_palette(uint16_t species, uint16_t form, bool egg, uint8_t *out_pal);
bool bb2_get_pokemon_sprite_base(uint16_t species, uint16_t form, uint32_t rare, uint32_t dir, bool egg,
                                 uint32_t *base, uint32_t *dir_off, uint32_t *sex_off, uint32_t *rare_off);
bool bb2_is_kyurem_transformed(uint16_t species, uint8_t form);
uint32_t bb2_item_get_arceus_plate_type(uint16_t item);

void bb2_auto_form_set_strict(uint32_t strict);
uint32_t bb2_auto_form_is_strict(void);
void bb2_auto_form_set_pending_item(void *pkm, uint32_t new_form);
void *bb2_auto_form_get_pending_pkm(void);
uint32_t bb2_auto_form_get_pending_form(void);
bool bb2_is_auto_form_managed(uint16_t species, uint32_t form);
uint32_t bb2_compute_auto_form(uint16_t species, uint32_t pid, uint32_t sex, uint32_t item);

bool bb2_is_unwritten_base(void);
uint32_t bb2_get_level_cap(uint32_t badge_mask);
uint32_t bb2_grow_table_get_lv_exp(const unsigned int *cache, uint32_t level);

void bb2_cache_game_data(void *game_data);
void *bb2_get_cached_game_data(void);
void bb2_evo_clear_pending(void);
void bb2_evo_set_pending(uint32_t pid, uint16_t species, uint16_t form_plus_1);
bool bb2_evo_match_pending(uint32_t pid, uint16_t species, uint16_t *out_form);
uint16_t bb2_evo_get_form_file_id(uint16_t species, uint16_t form);
bool bb2_toxtricity_nature_matches(uint32_t form_idx, uint32_t nature);

/* Domain D helpers: items, trainers, cries, streamed BGM, beacons, Fairy UI */
bool bb2_item_get_ext_graphics_id(uint16_t item, uint32_t is_palette, unsigned int *out_id);
bool bb2_item_is_unholdable(uint16_t item);
bool bb2_item_is_dummy(uint16_t item);

uint8_t bb2_trainer_class_get_sex(uint16_t tr_class);
uint16_t bb2_trainer_class_get_eye_bgm(uint16_t tr_class);
uint16_t bb2_trainer_class_get_front_sprite(uint16_t tr_class);
bool bb2_trainer_class_get_back_sprite(uint16_t tr_class, uint16_t *out_sprite);
int bb2_boss_trainer_find(uint16_t trainer_id, uint8_t *out_slots);

bool bb2_voice_get_resource(uint16_t species, uint16_t form, unsigned int *out_wave_arc);
bool bb2_voice_is_custom(uint16_t species, uint16_t form);
int16_t bb2_bgm_seq_to_stream(uint32_t seq_no);
uint16_t bb2_beacon_remap_zone(uint16_t zone_id);
uint8_t bb2_type_icon_palette(uint32_t type);

#ifdef __cplusplus
}
#endif

#endif /* BB2_PML_H */
