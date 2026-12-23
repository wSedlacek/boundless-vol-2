#ifndef BB2_COLLECTION_H
#define BB2_COLLECTION_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Collection r29.1 + Vol. I / Vol. II option bits stored in Config::padding2 ((opts << 3) | 1u)
 * and Config[0] bits 11, 13, 14, 15. 100% compatible with DS/melonDS 1 MiB saves. */
#define BB2_COL_OPT_SPEED_MASTER    (1u << 0)  /* 0x0001 */
#define BB2_COL_OPT_INSTANT_TEXT    (1u << 1)  /* 0x0002 */
#define BB2_COL_OPT_INSTANT_HP      (1u << 2)  /* 0x0004 */
#define BB2_COL_OPT_INSTANT_EXP     (1u << 3)  /* 0x0008 */
#define BB2_COL_OPT_FAST_OVERWORLD  (1u << 4)  /* 0x0010 */
#define BB2_COL_OPT_FAST_ANIMATIONS (1u << 5)  /* 0x0020 */
#define BB2_COL_OPT_INSTANT_UI_MASK 0x000Eu    /* bits 1..3: Instant Text + HP/EXP */
#define BB2_COL_OPT_FAST_SPEED_MASK BB2_COL_OPT_FAST_ANIMATIONS
#define BB2_COL_OPT_SPEED_LEVEL_MSK (3u << 6)  /* legacy (repurposed into COLOR THEME bits 6..9) */
#define BB2_COL_OPT_COLOR_THEME_MSK (0xFu << 6)/* 0x03C0: DS COLOR THEME (XOR 0xC) */
#define BB2_COL_OPT_COLOR_DEFAULT   (0xCu << 6)/* 0x0300: DS ACCENT_DEFAULT (0 ^ 0xC) */
#define BB2_COL_OPT_SHINY_SPARKLE   (1u << 8)  /* 0x0100 (hard-locked ON) */
#define BB2_COL_OPT_DEXNAV_ORAS     (1u << 9)  /* 0x0200 (hard-locked ON) */
#define BB2_COL_OPT_SHINY_ODDS      (1u << 10) /* 0x0400 (hard-locked ON) */
#define BB2_COL_OPT_HARDLOCKED_MASK (BB2_COL_OPT_SHINY_SPARKLE | BB2_COL_OPT_DEXNAV_ORAS | BB2_COL_OPT_SHINY_ODDS)
#define BB2_COL_OPT_3D_BACKDROPS_OFF (1u << 11) /* 0x0800 (inverted: 0=3D ON, 1=2D OFF) */
#define BB2_COL_OPT_LEVEL_CAP_OFF    BB2_COL_OPT_3D_BACKDROPS_OFF
#define BB2_COL_OPT_BATTLE_INFO      (1u << 12) /* 0x1000 */
#ifdef BB2_3D_BACKDROPS_DEFAULT_ON
#define BB2_COL_OPT_DEFAULT          (BB2_COL_OPT_BATTLE_INFO | BB2_COL_OPT_HARDLOCKED_MASK | BB2_COL_OPT_SPEED_MASTER | BB2_COL_OPT_FAST_ANIMATIONS) /* 0x1721 (3D ON, Fast Battles ON) */
#else
#define BB2_COL_OPT_DEFAULT          (BB2_COL_OPT_BATTLE_INFO | BB2_COL_OPT_HARDLOCKED_MASK | BB2_COL_OPT_3D_BACKDROPS_OFF | BB2_COL_OPT_SPEED_MASTER | BB2_COL_OPT_FAST_ANIMATIONS) /* 0x1F21 (3D OFF, Fast Battles ON) */
#endif

/* Config word 0 custom option bits (100% bit-exact parity with nds/include/bw2_addrs.h):
 *   bit 11: UI THEME      (0 = Black 2 [default], 1 = White 2)
 *   bit 13: QUICK SAVE    (DS option bit; 3DS always uses quick save and leaves bit 13 untouched)
 *   bit 14: BAG AUTO-SORT (0 = ON [default], 1 = OFF)
 *   bit 15: OVERWORLD ENC (0 = ON [default], 1 = OFF) */
#define BB2_CFG0_UI_THEME_WHITE2_BIT  (1u << 11)
#define BB2_CFG0_QUICK_SAVE_BIT       (1u << 13)
#define BB2_CFG0_BAG_AUTOSORT_OFF_BIT (1u << 14)
#define BB2_CFG0_OW_ENC_OFF_BIT       (1u << 15)

/* Options read/write */
uint16_t bb2_col_get_options(void);
uint16_t bb2_col_get_options_from_cfg(const void *config_ptr);
void bb2_col_set_options_to_cfg(void *config_ptr, uint16_t opts);
bool bb2_col_is_ow_encounters_enabled(void);
bool bb2_col_is_ow_encounters_enabled_from_cfg(const void *config_ptr);
void bb2_col_set_ow_encounters_enabled_to_cfg(void *config_ptr, bool enabled);
bool bb2_col_is_bag_autosort_enabled(void);
bool bb2_col_is_bag_autosort_enabled_from_cfg(const void *config_ptr);
void bb2_col_set_bag_autosort_enabled_to_cfg(void *config_ptr, bool enabled);
int bb2_col_get_ui_theme_from_cfg(const void *config_ptr);
void bb2_col_set_ui_theme_to_cfg(void *config_ptr, int white2);
int bb2_col_get_color_theme_from_cfg(const void *config_ptr);
void bb2_col_set_color_theme_to_cfg(void *config_ptr, int theme);
void bb2_col_sync_themes_from_cfg(const void *config_ptr);
bool bb2_col_is_battle_style_locked(void);

/* Feature checks */
bool bb2_col_is_instant_ui_from_opts(uint16_t opts);
bool bb2_col_is_fast_speed_from_opts(uint16_t opts);
bool bb2_col_is_instant_text(void);
bool bb2_col_is_instant_hp(void);
bool bb2_col_is_instant_exp(void);
bool bb2_col_is_fast_overworld(void);
uint32_t bb2_col_get_fast_anim_mult(void);
bool bb2_col_is_shiny_sparkle(void);
bool bb2_col_is_dexnav_oras(void);
bool bb2_col_is_shiny_odds(void);
bool bb2_col_is_3d_backdrops_enabled(void);
bool bb2_col_is_battle_info(void);

/* DexNav Collection helpers */
uint8_t bb2_col_cap_dexnav_level(uint8_t lv);
bool bb2_col_dexnav_oras_shiny_roll(uint16_t species, uint32_t chain, bool has_charm);
uint32_t bb2_col_dexnav_calc_shiny_denom(uint16_t search_lv, uint32_t next_chain,
                                         uint32_t wild_rolls, bool has_charm);

/* Shiny Sparkle hooks (ov036) */
void bb2_shiny_sparkle_on_dexnav_update(void *game_data);
void bb2_shiny_sparkle_on_phenom_update(void *game_data);
void bb2_shiny_sparkle_on_field_update(void *field);
void bb2_shiny_sparkle_on_map_unload(void *field);
void bb2_shiny_sparkle_apply_wild_lock(uint32_t encounter_mode, uint16_t species,
                                       uint8_t *io_shiny_lock);

#ifdef __cplusplus
}
#endif

#endif /* BB2_COLLECTION_H */
