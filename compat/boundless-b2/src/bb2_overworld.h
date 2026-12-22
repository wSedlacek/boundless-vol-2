#ifndef BB2_OVERWORLD_H
#define BB2_OVERWORLD_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifndef NULL
#define NULL ((void *)0)
#endif

#ifdef __cplusplus
extern "C" {
#endif

/* ============================================================================
 * Field Zone & Respawn Tables
 * ============================================================================ */

/* Extra respawn/teleport zones (AL4 0x02216C00 12x8B & 0x02216C60 16x4B) */
bool bb2_respawn_find_extra(uint16_t index, uint16_t *out_zone, uint16_t *out_x,
                            uint16_t *out_z, uint16_t *out_main_zone);
bool bb2_respawn_find_discover_flag(uint16_t main_zone, uint16_t *out_flag);

/* Expanded trainer defeated flag IDs (>816 -> ext EventWork) */
uint16_t bb2_trainer_flag_id(uint16_t trainer_id);

/* Extra hidden item flags (AL4 0x02216DB4 + 0x02216ED4, 144 entries) */
bool bb2_hidden_item_find_extra(uint16_t script_id, uint16_t zone_id, uint16_t *out_flag);

/* Wild & Trainer battle BGM / cutin effect overrides */
void bb2_battle_override_wild_env(uint16_t zone_id, uint16_t *bgm, uint16_t *win_bgm);
void bb2_battle_override_trainer_env(uint16_t trainer_id, uint16_t zone_id,
                                     unsigned int *effect, uint16_t *bgm, uint16_t *win_bgm);
bool bb2_battle_has_ost_wild_species_table(void);
bool bb2_battle_decide_wild_species_ost(int32_t species, int32_t form,
                                        unsigned int *encounter_effect, uint16_t *bgm);

/* Custom Boss/Gym Battle Cutins (AL4 0x02216168 & 0x022161A8) */
int32_t bb2_cutin_on_start_event(int32_t effect);
const void *bb2_cutin_get_param(uint32_t selection);
uint32_t bb2_cutin_remap_file(uint32_t arc_id, uint32_t file_id);

/* Zone-specific rendering / map / rail / quicksand / shop / PWT tables */
bool bb2_get_custom_proj_mtx_offset(uint16_t zone_id, uint16_t *out_val);
bool bb2_quicksand_should_skip_draw_in(uint16_t zone_id);
const void *bb2_get_rail_multipatt_table(unsigned int *out_count);
const void *bb2_get_pwt_tournament_info(int32_t tournament);
const void *bb2_get_bp_shop_items_normal(unsigned int *out_count);
uint32_t bb2_pwt_extra_win_count(void);
uint32_t bb2_item_get_tm_display_num(uint16_t item_id);
uint32_t bb2_shop_get_custom_mart_price(const uint16_t *items_buf, uint32_t file_id,
                                        uint16_t item_id, uint32_t stock_price);

/* QoL / EventWork toggles */
uint32_t bb2_apply_autorun_keys(uint32_t held_keys);
bool bb2_is_infinite_repel_active(void);
void bb2_apply_fake_rtc_time(uint32_t *hour, uint32_t *minute, uint32_t *second);
uint16_t bb2_get_custom_protagonist_work(void);
uint32_t bb2_subway_resume_partner_base(uint32_t gender);
uint32_t bb2_subway_create_partner_base(uint8_t variant);
void bb2_record_johto_badge_date(uint16_t effect_id, uint8_t year, uint8_t month, uint8_t day);

/* Dynamic encounter season overrides (AL4 0x02216594, 16x6B) */
bool bb2_dyn_enc_eval_season(uint16_t zone_id, uint8_t *out_season);
bool bb2_dyn_enc_needs_reload(uint16_t zone_id, uint8_t *out_season);
void bb2_dyn_enc_set_cached(uint16_t zone_id, uint8_t season);

/* Hidden Hollow starter grottoes (AL4 0x02219E40 & 0x02219E9A) */
bool bb2_hollow_get_starter_species(uint8_t hollow, uint16_t out_species[4]);
bool bb2_hollow_find_custom_objcode(uint16_t species, uint16_t *out_objcode);

/* DayCare regional forms & extended baby tables (AL4 0x02206BA4 & 0x02206684) */
typedef struct {
    uint16_t species;
    uint16_t form;
    uint16_t child_species;
    uint16_t child_form;
    uint32_t egg_moves_addr;
    uint32_t egg_move_count;
} Bb2RegionalBreedEntry;

typedef struct {
    uint16_t parent_species;
    uint16_t child_species;
    uint16_t form_check_species;
    uint16_t child_form;
} Bb2ExtBabyEntry;

bool bb2_breed_find_regional(uint16_t species, uint16_t form, Bb2RegionalBreedEntry *out);
bool bb2_breed_has_regional_child(uint16_t child_species);
bool bb2_breed_find_ext_baby(uint16_t parent_species, Bb2ExtBabyEntry *out);
bool bb2_breed_is_ext_baby_form(uint16_t species, uint16_t form);

/* Party-menu Move Relearner handoff (ov012 <-> ov165) */
void bb2_set_active_field_party_param(void *param);
void *bb2_get_active_field_party_param(void);

/* Rename from the overworld party Summary (Vol. II #103, event_proc_link.c): whether
 * this Summary's parameter (a PokemonStatusParam) may start a rename, and to start
 * one, the Summary then leaving as with Back on the page it shows */
bool bb2_party_rename_allowed(const void *summaryParam);
void bb2_party_rename_request(const void *summaryParam, uint8_t page);

/* Extra coin/script message window cleanup (ov012 <-> ov036) */
void bb2_set_coin_window(void *win);
void *bb2_get_coin_window(void);

/* Follower / OW Encounter dense sprite index lookup (AL4 0x0220F760/F048/F584/F094) */
int32_t bb2_follower_get_sprite_index(uint16_t species, uint32_t form);
uint8_t bb2_follower_get_sprite_flags(uint32_t sprite_idx);

/* DexNav state shared across ov012 & ov036 */
typedef struct {
    uint16_t species;
    uint8_t form;
    uint8_t active_mode;   /* 0=off, 1=grass, 2=water */
    uint8_t min_lv;
    uint8_t max_lv;
    uint16_t zone_id;
    uint8_t step_timer;
    uint8_t grace_steps;
    uint8_t pending_spawn; /* 1 when full-screen DexNav picked a species */
    uint8_t status;        /* 0=ok, 1=got away, 2=no room, 3=ran away */
    uint8_t last_mode;
    uint8_t rolled;
    uint8_t rolled_lv;
    uint8_t rolled_shiny;
    uint8_t rolled_ha;
    uint8_t rolled_perfect_ivs;
    uint16_t rolled_item;
    uint16_t egg_move_file;
    uint16_t rolled_egg_move;
    uint8_t rolled_ability_slot;
    uint8_t in_battle_flag;
    void *saved_gsys;
    void *pending_param;
    uint16_t pending_species;
    uint16_t pending_egg_move;
    uint8_t pending_perfect_ivs;
    uint8_t pending_ability_slot;
    bool placing_spot;
} Bb2DexNavState;

Bb2DexNavState *bb2_dexnav_get_state(void);

#ifdef __cplusplus
}
#endif

#endif /* BB2_OVERWORLD_H */
