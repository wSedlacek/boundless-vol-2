#ifndef VOL3_CAMPAIGN_H
#define VOL3_CAMPAIGN_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "types.h"
#include "system/zone/zone_data.h"
#include "vol3_bw1_offsets.h"

#ifdef __cplusplus
extern "C" {
#endif

/*
 * Selects the starting era for a New Game.
 * `main_3ds.c` may call `vol3_campaign_set_boot_era_override()` when an optional
 * `start_era.txt` ("bw1" / "bw2") is present in the runtime directory.
 */
void vol3_campaign_set_boot_era_override(uint8_t era);
void vol3_campaign_set_pending_new_game_era(uint8_t era);
uint8_t vol3_campaign_get_pending_new_game_era(void);
void vol3_campaign_select_new_game_era(uint8_t era);
void vol3_campaign_apply_era_protagonist(void);
void vol3_campaign_prepare_act_intro(SaveControl *save, Config *config);
enum { VOL3_SWITCH_TRAINER = 0x7F02, VOL3_MAP_CHANGE_ERA = 0x7F03, VOL3_MAP_CHANGE_REGION = 0x7F04, VOL3_TIME_TRAVEL = 33, VOL3_DEFOG_MENU = 34, VOL3_TRAVEL_TARGET = 0x10000 };
bool vol3_can_travel(GameData *gd);
bool vol3_map_is_past(void);
bool vol3_time_map_open(void);
void vol3_open_time_map(void);
void vol3_close_time_map(void);
bool vol3_map_can_toggle(void);
bool vol3_map_is_kanto(void);
void vol3_map_select_region(u16 zone);
void vol3_map_toggle_region(void);
void vol3_enable_map_toggle(void);
void vol3_toggle_time_map(void);
void vol3_travel_to_era(GameSystem *gsys, u16 zone);
void vol3_campaign_restore_act1_partner(GameData *gd);
void vol3_campaign_swap_trainer(GameData *gd);
bool vol3_prepare_partner(GameData *gd);
void vol3_switch_trainer(GameSystem *gsys);
void vol3_ensure_playing_character(GameSystem *gsys, bool want_hilbert);
void vol3_ensure_playing_character_for_warp(GameSystem *gsys, bool want_hilbert);
bool vol3_campaign_load_new_game_spawn(ZoneSpawnInfo *spawn);

/* Context-aware runtime ID relocation while active_era == VOL3_ERA_BW1. */
u16 vol3_relocate_bw1_zone_if_needed(u16 zoneId);
u16 vol3_relocate_bw1_trainer_if_needed(u16 trainerId);
u16 vol3_remap_bw1_bgm_if_needed(u16 bgmId);
bool vol3_remap_bw1_demo3d_if_needed(u16 *demoIdInOut);

/* The Black 2 zone at the same place as `zoneId`, so Act I keeps Black 2's per-zone rules (follower
 * allowlist and reactions); VOL3_NO_BB2_ZONE for places Black 2 lacks or leaves unused. Other zones map to themselves. */
#define VOL3_NO_BB2_ZONE 0xFFFFu
u32 vol3_bb2_equivalent_zone(u32 zoneId);
#define VOL3_RAIL_NONE 0xFFFFFFFFu
u32 vol3_bw1_rail_header(u16 zone, bool *flyByRail);
/* The zone whose Black 2 3D battle background `zoneId` uses: the equivalent Black 2 zone when both
 * cartridges give the place the same battle background, else `zoneId` itself. */
u16 vol3_bb2_battle_bg_zone(u16 zoneId);

/* BW1 ov021 exact 3D terrain slope/offset tables loaded from romfs:/vol3_bw1_heights.bin. */
bool vol3_bw1_heights_load(const uint8_t *buf, size_t len);
bool vol3_bw1_heights_ready(void);
const fx16 *vol3_bw1_get_slope_table(u32 *out_count);
const fx32 *vol3_bw1_get_offset_table(u32 *out_count);

/* Accepts only Vol. III's own RomFS stamp. */
bool vol3_compat_verify_romfs(const char *compat_version_txt, char *err_buf, size_t err_buf_len);

void vol3_campaign_on_bw1_hof_clear(GameData *gameData);
bool vol3_campaign_prepare_continue(SaveControl *save);
void vol3_campaign_check_final_save(GameSystem *gsys, GameData *gameData);
void vol3_campaign_request_final_save(void);
/* A joke outcome: the credits and THE END, then a plain reset. Nothing is saved. */
void vol3_campaign_request_gag_ending(void);
/* Losing to one of these ends the game that way, after its message in system bank 42. gag_endings.py adds them. */
enum {
    VOL3_LOSS_NONE = 0,
    VOL3_LOSS_N = 4,
    VOL3_LOSS_GHETSIS_CASTLE,
    VOL3_LOSS_GHETSIS_CHASM,
    VOL3_LOSS_GIOVANNI,
    VOL3_LOSS_GHETSIS_RETURN,
};
typedef struct {
    u16 stateWork;
    u16 species;
    u8 level;
} Vol3Roamer;

#define VOL3_ROAMER_COUNT 5
extern const Vol3Roamer vol3_roamers[VOL3_ROAMER_COUNT];
void vol3_roamers_move(GameData *game, u16 zone);
void vol3_roamers_battle_end(GameData *game, BattleSetup *setup);
void vol3_campaign_note_trainer_battle(const BattleSetup *setup);
enum {
    VOL3_HG_OFFSET = 3047 - 1004,
    VOL3_HG_CYCLING = VOL3_HG_OFFSET + 1013,
    VOL3_HG_SURF = VOL3_HG_OFFSET + 1014,
    VOL3_PT_BASE = 3368,
    VOL3_PT_OFFSET = VOL3_PT_BASE - 1004,
    VOL3_PT_END = VOL3_PT_BASE + 219 - 1,
    VOL3_PT_SURF = VOL3_PT_OFFSET + 1151,
    VOL3_PT_BICYCLE = VOL3_PT_OFFSET + 1189,
};
bool vol3_toggle_gb_sounds(GameData *gd);
u16 vol3_music(GameData *gd, u16 seq);
u8 vol3_zone_bgm_season(GameData *gd, s32 zoneId, u8 season);
void vol3_battle_music(GameData *gd, u16 *bgm, u16 *win);
u32 vol3_travel_bgm(u16 zone, u32 original);
void vol3_campaign_override_wild_bgm(u16 zone, u16 species, u16 *bgm, u16 *winBgm);
void vol3_campaign_override_trainer_bgm(u16 trainerId, u16 zone, u16 *bgm, u16 *winBgm);
void vol3_campaign_override_frontier_bgm(u16 zone, u16 trainerFileNo, u16 *bgm, u16 *winBgm);
u32 vol3_campaign_boss_loss_message(void);
u32 vol3_campaign_credits_speed(void);
GameEvent *vol3_campaign_create_boss_loss_ending(GameSystem *gsys);
/* The credits, then THE END. Every act ends with it. The field must be closed. START skips the credits. */
GameEvent *vol3_campaign_create_credits_event(GameSystem *gsys);
void vol3_campaign_red_defeated(void);
u16 vol3_sinnoh_npc_action(GameData *game, u16 action);
/* Midnight clears the visible era's daily flags. This clears the other era's. */
void vol3_campaign_reset_other_daily(EventWork *live);
bool vol3_campaign_return_to_title(void);
u16 vol3_campaign_deposit_legacy_box_to_pc(GameData *gameData, BoxSaveAccessor *boxes);
u16 vol3_campaign_deposit_legacy_box_to_pc_ex(GameData *gameData, BoxSaveAccessor *boxes, bool announce);
void vol3_campaign_get_protagonist_name_u16(bool hilbert, u16 out_u16[8]);
void vol3_campaign_get_protagonist_name_utf8(bool hilbert, char out_utf8[24]);
void vol3_campaign_fill_wordset_slot(WordSet *wordSet, u32 index);
void vol3_campaign_on_bw1_badge_awarded(GameData *gameData, u8 badge_idx);
void vol3_campaign_on_bw1_trainer_defeated(GameData *gameData, u16 trainerId);
u16 vol3_sinnoh_badge_leader_class(u8 badge);
bool vol3_sinnoh_badge_obtained(GameData *gd, u8 badge);
bool vol3_sinnoh_badge_case_unlocked(GameData *gd);
void vol3_sinnoh_badge_get_date(GameData *gd, u8 badge, u8 *year, u8 *month, u8 *day);
void vol3_sinnoh_sync_badge_dates(GameData *gd);

/* Act I reads BW1's town map (art, places, text) and its own Pokédex area maps: Black 2's file -> Act I's. */
u32 vol3_bw1_remap_arc_file(u32 arcId, u32 fileId);

/* Act I's Gym Badge case (tools/vol3/bw1_badge_case.py). */
u32 vol3_badge_case_file(u32 file); /* Black 2's trainer card graphics file -> Act I's */
u16 vol3_badge_case_leader_class(u8 badge);
int vol3_badge_case_model(u8 badge); /* the Black 2 badge whose 3D model Act I's shows, or -1 */
void vol3_badge_case_get_date(u8 badge, u8 *year, u8 *month, u8 *day);

/* Real Memory Link bridge (Act I BW1 -> Act II BW2 scripts 0x02B2..0x02B5). */
bool vol3_memory_link_is_active(void);
u8 vol3_memory_link_get_gender(void);
u8 vol3_memory_link_get_starter(void);
u16 vol3_memory_link_get_var(u16 index);
const u16 *vol3_memory_link_get_player_name(void);

/* Milestone 4: Era-aware Edge EXP Level Caps (BW1 9-step curve vs BW2/Johto curve). */
u32 vol3_get_effective_level_cap(u32 bw2_badge_mask);
u32 vol3_apply_level_cap_and_get_level(BattleMon *mon, u32 *expInOut);
BOOL vol3_party_is_level_capped_for_candy(PartyPkm *pkm);

#ifdef __cplusplus
}
#endif

#endif /* VOL3_CAMPAIGN_H */
