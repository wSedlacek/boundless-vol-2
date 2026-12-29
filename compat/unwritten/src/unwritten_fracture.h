#ifndef UNWRITTEN_FRACTURE_H
#define UNWRITTEN_FRACTURE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "unwritten_save_timeskip.h"

#if !defined(BB2_HOST_TEST)
#include "types.h"
#include "struct_decls.h"
#endif

#ifdef __cplusplus
extern "C" {
#endif

#define UNWRITTEN_GHETSIS_GIANT_CHASM_TRAINER_ID 345u
#define UNWRITTEN_TRAINER_GIOVANNI_SILPH 1178u
#define UNWRITTEN_GIANT_CHASM_CAVE_ZONE_ID       604u
#define UNWRITTEN_GIANT_CHASM_STORY_WORK_ID      0x4072u
#define UNWRITTEN_ASPERTIA_HOUSE_ZONE_ID         428u
#define UNWRITTEN_ILEX_FOREST_ZONE_ID            1120u
/* Kanto, added after Johto's zones by tools/unwritten/kanto.py (CELL_START and PLANT_ENTRY) */
#define UNWRITTEN_VIRIDIAN_GYM_ZONE_ID           1268u
#define UNWRITTEN_POWER_PLANT_CELLS_ZONE_ID      1269u
#define UNWRITTEN_POWER_PLANT_HALL_ZONE_ID       1270u
#define UNWRITTEN_ESCAPE_START_X                 3
#define UNWRITTEN_ESCAPE_START_Z                 5
#define UNWRITTEN_JOIN_X                         12
#define UNWRITTEN_JOIN_Z                         18
/* Rosa's Act II battle tile (tools/unwritten/build_unwritten_pak.py: CODE_LANDINGS) */
#define UNWRITTEN_RETURN1_X                      15
#define UNWRITTEN_RETURN1_Z                      16

/* Pure host-testable Giant Chasm Fracture, Return #1/#2 & Story Action core. */
typedef bool (*UnwrittenVault2IsOccupiedFn)(const uint8_t box_mon_136[UNWRITTEN_BOX_MON_RAW_BYTES], void *ctx);
typedef bool (*UnwrittenVault2InsertBoxMonFn)(const uint8_t box_mon_136[UNWRITTEN_BOX_MON_RAW_BYTES], void *ctx);

typedef struct {
    uint32_t save_size;
    uint32_t extra_size;
    uint32_t party_count_offset;
    uint32_t party_mons_offset;
    uint32_t party_mon_stride;
    uint32_t box_tray_count;
    const uint32_t *box_tray_offsets;
    uint32_t box_slots_per_tray;
    bool has_daycare;
    uint32_t daycare_used_offsets[2];
    uint32_t daycare_pkm_offsets[2];
} UnwrittenVault2Layout;

bool unwritten_fracture_should_trigger_for_state(uint16_t trainer_id, uint16_t zone_id, bool is_victory);
bool unwritten_fracture_should_trigger_return1_for_state(uint16_t trainer_id, uint16_t zone_id, bool is_victory);
bool unwritten_fracture_check_lethal_lockout_core(
    uint16_t trainer_id,
    uint16_t zone_id,
    bool target_is_enemy,
    uint32_t enemy_alive_count,
    int32_t target_hp,
    uint16_t *io_damage);
bool unwritten_fracture_check_faint_lockout_core(
    uint16_t trainer_id,
    uint16_t zone_id,
    bool target_is_enemy,
    uint32_t enemy_alive_count);

bool unwritten_fracture_apply_transition_core(
    void *rosa_blocks, uint32_t rosa_blocks_size,
    void *rosa_extra, uint32_t rosa_extra_size,
    void *live_dex_buf, uint32_t live_dex_size,
    bool *out_need_clear_live_roster,
    bool *out_need_aspertia_spawn);

bool unwritten_fracture_apply_return_from_act1_core(
    void *rosa_blocks, uint32_t rosa_blocks_size,
    void *rosa_extra, uint32_t rosa_extra_size,
    void *live_dex_buf, uint32_t live_dex_size,
    bool *out_need_clear_live_roster,
    bool *out_need_aspertia_spawn);

/* `insert_mon` returns false once the boxes are full: the vault then stays active for another visit. */
bool unwritten_fracture_restore_vault2_core(
    const UnwrittenVault2Layout *layout,
    void *live_dex_buf,
    uint32_t live_dex_size,
    UnwrittenVault2IsOccupiedFn is_occupied,
    UnwrittenVault2InsertBoxMonFn insert_mon,
    void *ctx,
    uint16_t *out_restored_count);

bool unwritten_story_apply_true_ending_core(void *live_dex_buf, uint32_t live_dex_size);
bool unwritten_act3_hm_allowed_core(uint8_t stage, bool is_bw1, uint16_t item_id, uint8_t johto_badge_mask);
uint16_t unwritten_story_execute_action_core(
    uint16_t action,
    void *live_dex_buf,
    uint32_t live_dex_size,
    uint16_t *out_warp_zone);
uint16_t unwritten_story_write_virtual_work_core(
    uint16_t work_id,
    uint16_t val,
    void *live_dex_buf,
    uint32_t live_dex_size,
    uint16_t *out_warp_zone);

#if !defined(BB2_HOST_TEST)
void unwritten_mud_tick(Field *field);
void unwritten_fracture_reset_battle_lockout(void);
uint16_t unwritten_fracture_get_active_zone_id(void);
bool unwritten_ruins_dot_visible(uint16_t tag);
bool unwritten_fracture_check_lethal_lockout(
    BattleMainModule *mainModule, BattlePokemonCon *pokemonCon, BattleMon *target, u16 *damage);
bool unwritten_fracture_check_faint_lockout(
    BattleMainModule *mainModule, BattlePokemonCon *pokemonCon, BattleMon *target);
bool unwritten_fracture_is_lockout_active(void);
BOOL unwritten_fracture_run_lockout_client(BattleMainModule *mainModule, BattleViewCore *viewCore, s32 *seq);
bool unwritten_fracture_should_trigger_after_battle(GameData *gameData, const BattleSetup *setup);
bool unwritten_fracture_should_trigger_return1_after_battle(GameData *gameData, const BattleSetup *setup);
bool unwritten_fracture_execute(GameData *gameData);
bool unwritten_fracture_on_return1_victory(GameData *gameData);
void unwritten_fracture_check_return1_warp(GameSystem *gsys, GameData *gameData);
void unwritten_prepare_true_ending_continue_spawn(GameSystem *gsys, GameData *gameData);
void unwritten_act3_vault_hms(SaveControl *save);
void unwritten_act3_reset_hm_sync_cache(void);
bool unwritten_sinnoh_begin_party(GameData *gameData, PartyPkm *starter);
bool unwritten_sinnoh_trainer_back(uint32_t trainerClass, uint16_t *sprite);
uint32_t unwritten_sinnoh_visited(GameData *gameData);
uint16_t unwritten_sinnoh_marsh_visitor(GameData *game, uint16_t zone);
uint16_t unwritten_sinnoh_outbreak(GameData *game);
void unwritten_sinnoh_discover(GameData *gameData, uint16_t zone);
void unwritten_sinnoh_visit_center(GameData *gameData, uint16_t zone);
uint16_t unwritten_sinnoh_return_center(GameData *gameData);
bool unwritten_sinnoh_fog_cleared(GameData *gameData, uint16_t zone);
uint8_t unwritten_battle_badges(GameData *gameData, uint8_t fallback);
uint16_t unwritten_obedience_limit(GameData *gameData, uint8_t badges);
void unwritten_boxing_load(const uint8_t *rails);
bool unwritten_boxing_push(int x, int z, int dx, int dz);
bool unwritten_boxing_draw(unsigned i, s32 *x, s32 *z);
bool unwritten_sinnoh_pc_locked(GameData *gameData);
u16 unwritten_sinjoh_lunge(Field *field);
void unwritten_act3_sync_hms(GameData *gameData, bool announce);
bool unwritten_act3_hm_item_allowed(GameData *gameData, u16 item_id);
bool unwritten_act3_hm_event_allowed(GameData *gameData, u32 hm_event_kind);
bool unwritten_act3_hm_move_allowed(GameData *gameData, u16 move_id);
GameEvent *unwritten_fracture_create_exit_event(GameSystem *gsys);
bool unwritten_fracture_prepare_act3_return(SaveControl *save);
bool unwritten_fracture_restore_vault2(GameData *gameData, BoxSaveAccessor *boxes);
u16 unwritten_story_execute_action(GameSystem *gsys, u16 action);
u8 unwritten_honey_shakes(u32 tree);
bool unwritten_tablet_interact(FieldScriptEnv *env, u16 *result, u16 action);
u16 unwritten_berry_interact(FieldScriptEnv *env, u16 action);
u16 unwritten_story_execute_action_ex(GameSystem *gsys, u16 action, bool *out_chained_event);
#endif

#ifdef __cplusplus
}
#endif

#endif /* UNWRITTEN_FRACTURE_H */
