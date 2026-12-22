#ifndef BB2_EXT_SAVE_H
#define BB2_EXT_SAVE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifndef NULL
#define NULL ((void *)0)
#endif

#ifdef __cplusplus
extern "C" {
#endif

/* Main 1 MiB save geometry (Boundless Black 2) */
#define BB2_FLASH_SIZE           0x100000u
#define BB2_SAVE_MAIN_OFFSET     0x000000u
#define BB2_SAVE_BACKUP_OFFSET   0x0C5000u
#define BB2_SAVE_AREA_SIZE       0x036300u
#define BB2_SAVE_TOTAL_SIZE      0x0362C4u
#define BB2_SAVE_CRCS_OFFSET     0x036200u
#define BB2_SAVE_FOOTER_OFFSET   0x0362B4u
#define BB2_SAVE_BLOCK_COUNT     90u
#define BB2_SAVE_MAGIC           0x31053527u

#define BB2_SAVE_BLOCK_BOX_EXTRA_START 73u /* blocks 73..88 = boxes 24..39 */
#define BB2_SAVE_BLOCK_BOX_EXTRA_MAIN  89u /* BoxExtraMainSave (0x290 bytes) */
#define BB2_BOX_MAX_TRAY               40u

#define BB2_DEXEXT_MIN_PAYLOAD   0x44E0u
#define BB2_DEXEXT_MAX_PAYLOAD   0x5658u
#define BB2_DEXEXT_PACKED_SIZE   0x2722u
#define BB2_DEXNAV_PAYLOAD_SIZE  0x0A0Cu

/* Extended Bag / Item limits */
#define BB2_ITEM_LAST            1178u /* 0x049A */
#define BB2_TMHM_POCKET_CAP      224u  /* 101 stock + up to 105+ extra TMs/HMs (TM96..TM199 + HM07) */

/* Extended Pokédex species range */
#define BB2_EXT_SPECIES_FIRST    710u
#define BB2_EXT_SPECIES_LAST     1085u
#define BB2_EXT_SPECIES_COUNT    376u
#define BB2_NATDEX_MAX           1025u

/* Save load/step result codes matching pokebw2 */
#define BB2_SAVE_LOAD_NONE       0u
#define BB2_SAVE_LOAD_OK         1u
#define BB2_SAVE_LOAD_OK_PARTIAL 2u
#define BB2_SAVE_LOAD_BROKEN     3u
#define BB2_SAVE_LOAD_ERROR      4u

#define BB2_SAVE_STEP_CONTINUE   0u
#define BB2_SAVE_STEP_LAST       1u
#define BB2_SAVE_STEP_OK         2u
#define BB2_SAVE_STEP_NG         3u

typedef struct {
    void *sv;
    uint8_t *data;
    uint32_t main_offset;
    uint32_t backup_offset;
    uint32_t save_size;
    uint32_t block_count;
    uint32_t *count;
    uint32_t *prev_count;
    uint8_t *state;
    uint8_t *pass;
    uint32_t (*get_block_offset)(void *sv, uint32_t block_id);
    uint32_t (*get_block_size)(void *sv, uint32_t block_id);
    uint16_t (*calc_crc16)(const void *ptr, uint32_t len);
    void (*fill_footer)(void *sv);
    bool (*flash_read)(uint32_t addr, void *dst, uint32_t len);
    bool (*flash_write)(uint32_t addr, const void *src, uint32_t len);
    uint32_t (*stock_save_step)(void *sv, int *pass_ended);
} Bb2SaveCtx;

typedef struct {
    uint16_t names[16][20];
    uint8_t wallpapers[16];
} Bb2BoxExtraMainSave; /* sizeof == 0x290 */

typedef struct {
    uint16_t id;
    uint16_t count;
} Bb2BagItem;

/* Box block 89 callbacks (used by gSaveBlockData) */
unsigned int bb2_box_extra_main_get_size(void);
void bb2_box_extra_main_init(void *block);

/* Main save lifecycle hooks (called from save_backup_system.c / save_data_save_control.c) */
bool bb2_is_main_save(const Bb2SaveCtx *ctx);
uint32_t bb2_on_save_load(const Bb2SaveCtx *ctx, uint32_t stock_load_result);
void bb2_on_new_game(void);
void bb2_on_begin_save(const Bb2SaveCtx *ctx);
uint32_t bb2_on_save_step_single(const Bb2SaveCtx *ctx, int *pass_ended);
void bb2_on_save_erase(bool (*flash_read)(uint32_t, void *, uint32_t),
                       bool (*flash_write)(uint32_t, const void *, uint32_t));

/* EventWork extended flags & works (called from game_event_work.c) */
void bb2_event_work_init_ext(void);
uint8_t *bb2_event_work_get_flag_byte(uint16_t flag);
uint16_t *bb2_event_work_get_work_ptr(uint16_t work);

/* Frequently accessed EventWork / TLV state accessors */
uint16_t bb2_get_level_cap_override(void); /* work 0x5001 (0x0220bd22) */
uint16_t bb2_get_alt_style(void);          /* work 0x5002 (0x0220bd24) */
void bb2_set_alt_style(uint16_t style);
uint8_t *bb2_get_fusion_slot(int slot);    /* slot 0..1, 140 bytes each */
uint8_t *bb2_get_dexnav_buf(void);         /* 0xA0C bytes */
uint32_t bb2_get_load_generation(void);

/* Extended Bag / TM-HM / Free Space hooks (called from save_data_bag.c) */
int32_t bb2_item_ext_dense_index(uint32_t item_id);
uint8_t bb2_item_ext_pocket(uint32_t item_id);
int bb2_extra_tmhm_find_index(uint16_t item_id); /* 0..104 or -1 */
const uint8_t *bb2_extra_tmhm_table(uint32_t *out_count);
uint16_t bb2_extra_tmhm_move_id(uint16_t item_id);
bool bb2_extra_tmhm_is_hm(uint16_t item_id);
uint8_t bb2_extra_tmhm_bit_index(uint16_t item_id);
uint16_t bb2_extra_tmhm_num_flags(uint16_t item_id);
bool bb2_extra_move_is_hm(uint16_t move_id);
void bb2_bag_init_ext(void *bag);
bool bb2_bag_get_tmhm_virtual_pocket(void *bag, Bb2BagItem **out_items, uint32_t *out_cap);
bool bb2_bag_is_ext_free_space(uint16_t item_id);
void bb2_bag_set_ext_free_space(uint16_t item_id, bool in_free_space);

/* Extended Pokédex accessors (called from save_data_pokedex.c) */
bool bb2_dex_is_ext_species(uint16_t species);
uint16_t bb2_dex_natdex_to_species(uint16_t nat_id);
uint16_t bb2_dex_get_ext_form_count(uint16_t species);
uint16_t bb2_dex_get_stock_form_count(uint16_t species);
bool bb2_dex_ext_get_bit(uint16_t species, uint32_t section);
void bb2_dex_ext_set_bit(uint16_t species, uint32_t section, bool val);
uint16_t bb2_dex_ext_get_displayed_form(uint16_t species);
void bb2_dex_ext_set_displayed_form(uint16_t species, uint16_t form);
bool bb2_dex_ext_has_seen_form(uint16_t species, uint32_t form, bool shiny);
void bb2_dex_ext_set_displayed_form_flags(uint16_t species, uint32_t form, bool shiny);
bool bb2_dex_ext_is_displayed_form_shiny(uint16_t species);
void bb2_dex_ext_mark_form_seen(uint16_t species, uint32_t form_count, uint32_t form, bool shiny);
void bb2_dex_ext_set_displayed_sex_shiny(uint16_t species, uint32_t sex, uint32_t rare);
bool bb2_dex_is_allowed_ext_form(uint16_t species, uint32_t form);

/* Read-only extended state accessors (for LiveSync snapshot/diffing) */
const uint8_t *bb2_ext_get_dex_section(uint32_t section, uint16_t *out_len);
uint32_t bb2_ext_get_form_entries(uint16_t *out_species, uint32_t *out_normal,
                                  uint32_t *out_shiny, uint32_t max_entries);
const uint8_t *bb2_ext_get_tmhm_buf(uint8_t *out_len);
const uint8_t *bb2_ext_get_evnt_buf(uint16_t *out_len);
const uint8_t *bb2_ext_get_rgnf_buf(uint16_t *out_len);
const uint8_t *bb2_ext_get_rgnv_buf(uint16_t *out_len);
const uint8_t *bb2_ext_get_hvar_buf(uint16_t *out_len);

#ifdef __cplusplus
}
#endif

#endif /* BB2_EXT_SAVE_H */
