#ifndef VOL3_FRACTURE_H
#define VOL3_FRACTURE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "vol3_save_timeskip.h"

#if !defined(BB2_HOST_TEST)
#include "types.h"
#include "struct_decls.h"
#endif

#ifdef __cplusplus
extern "C" {
#endif

#define VOL3_GHETSIS_GIANT_CHASM_TRAINER_ID 345u
#define VOL3_TRAINER_GIOVANNI_SILPH 1178u
#define VOL3_GIANT_CHASM_CAVE_ZONE_ID       604u
#define VOL3_GIANT_CHASM_STORY_WORK_ID      0x4072u
#define VOL3_ASPERTIA_HOUSE_ZONE_ID         428u
#define VOL3_ILEX_FOREST_ZONE_ID            1120u
/* Kanto, added after Johto's zones by tools/vol3/kanto.py (CELL_START and PLANT_ENTRY) */
#define VOL3_VIRIDIAN_GYM_ZONE_ID           1268u
#define VOL3_POWER_PLANT_CELLS_ZONE_ID      1269u
#define VOL3_POWER_PLANT_HALL_ZONE_ID       1270u
#define VOL3_ESCAPE_START_X                 3
#define VOL3_ESCAPE_START_Z                 5
#define VOL3_JOIN_X                         12
#define VOL3_JOIN_Z                         18
/* Rosa's Act II battle tile (tools/vol3/build_vol3_pak.py: CODE_LANDINGS) */
#define VOL3_RETURN1_X                      15
#define VOL3_RETURN1_Z                      16

/* Pure host-testable Giant Chasm Fracture, Return #1/#2 & Story Action core. */
typedef bool (*Vol3Vault2IsOccupiedFn)(const uint8_t box_mon_136[VOL3_BOX_MON_RAW_BYTES], void *ctx);
typedef bool (*Vol3Vault2InsertBoxMonFn)(const uint8_t box_mon_136[VOL3_BOX_MON_RAW_BYTES], void *ctx);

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
} Vol3Vault2Layout;

bool vol3_fracture_should_trigger_for_state(uint16_t trainer_id, uint16_t zone_id, bool is_victory);
bool vol3_fracture_should_trigger_return1_for_state(uint16_t trainer_id, uint16_t zone_id, bool is_victory);
bool vol3_fracture_check_lethal_lockout_core(
    uint16_t trainer_id,
    uint16_t zone_id,
    bool target_is_enemy,
    uint32_t enemy_alive_count,
    int32_t target_hp,
    uint16_t *io_damage);
bool vol3_fracture_check_faint_lockout_core(
    uint16_t trainer_id,
    uint16_t zone_id,
    bool target_is_enemy,
    uint32_t enemy_alive_count);

bool vol3_fracture_apply_transition_core(
    void *rosa_blocks, uint32_t rosa_blocks_size,
    void *rosa_extra, uint32_t rosa_extra_size,
    void *live_dex_buf, uint32_t live_dex_size,
    bool *out_need_clear_live_roster,
    bool *out_need_aspertia_spawn);

bool vol3_fracture_apply_return_from_act1_core(
    void *rosa_blocks, uint32_t rosa_blocks_size,
    void *rosa_extra, uint32_t rosa_extra_size,
    void *live_dex_buf, uint32_t live_dex_size,
    bool *out_need_clear_live_roster,
    bool *out_need_aspertia_spawn);

/* `insert_mon` returns false once the boxes are full: the vault then stays active for another visit. */
bool vol3_fracture_restore_vault2_core(
    const Vol3Vault2Layout *layout,
    void *live_dex_buf,
    uint32_t live_dex_size,
    Vol3Vault2IsOccupiedFn is_occupied,
    Vol3Vault2InsertBoxMonFn insert_mon,
    void *ctx,
    uint16_t *out_restored_count);

bool vol3_story_apply_true_ending_core(void *live_dex_buf, uint32_t live_dex_size);
bool vol3_act3_hm_allowed_core(uint8_t stage, bool is_bw1, uint16_t item_id, uint8_t johto_badge_mask);
uint16_t vol3_story_execute_action_core(
    uint16_t action,
    void *live_dex_buf,
    uint32_t live_dex_size,
    uint16_t *out_warp_zone);
uint16_t vol3_story_write_virtual_work_core(
    uint16_t work_id,
    uint16_t val,
    void *live_dex_buf,
    uint32_t live_dex_size,
    uint16_t *out_warp_zone);

#if !defined(BB2_HOST_TEST)
void vol3_mud_tick(Field *field);
void vol3_fracture_reset_battle_lockout(void);
uint16_t vol3_fracture_get_active_zone_id(void);
bool vol3_ruins_dot_visible(uint16_t tag);
bool vol3_fracture_check_lethal_lockout(
    BattleMainModule *mainModule, BattlePokemonCon *pokemonCon, BattleMon *target, u16 *damage);
bool vol3_fracture_check_faint_lockout(
    BattleMainModule *mainModule, BattlePokemonCon *pokemonCon, BattleMon *target);
bool vol3_fracture_is_lockout_active(void);
BOOL vol3_fracture_run_lockout_client(BattleMainModule *mainModule, BattleViewCore *viewCore, s32 *seq);
bool vol3_fracture_should_trigger_after_battle(GameData *gameData, const BattleSetup *setup);
bool vol3_fracture_should_trigger_return1_after_battle(GameData *gameData, const BattleSetup *setup);
bool vol3_fracture_execute(GameData *gameData);
bool vol3_fracture_on_return1_victory(GameData *gameData);
void vol3_fracture_check_return1_warp(GameSystem *gsys, GameData *gameData);
void vol3_prepare_true_ending_continue_spawn(GameSystem *gsys, GameData *gameData);
void vol3_act3_vault_hms(SaveControl *save);
void vol3_act3_reset_hm_sync_cache(void);
bool vol3_sinnoh_begin_party(GameData *gameData, PartyPkm *starter);
bool vol3_sinnoh_trainer_back(uint32_t trainerClass, uint16_t *sprite);
uint32_t vol3_sinnoh_visited(GameData *gameData);
uint16_t vol3_sinnoh_marsh_visitor(GameData *game, uint16_t zone);
uint16_t vol3_sinnoh_outbreak(GameData *game);
void vol3_sinnoh_discover(GameData *gameData, uint16_t zone);
void vol3_sinnoh_visit_center(GameData *gameData, uint16_t zone);
uint16_t vol3_sinnoh_return_center(GameData *gameData);
bool vol3_sinnoh_fog_cleared(GameData *gameData, uint16_t zone);
uint8_t vol3_battle_badges(GameData *gameData, uint8_t fallback);
uint16_t vol3_obedience_limit(GameData *gameData, uint8_t badges);
void vol3_boxing_load(const uint8_t *rails);
bool vol3_boxing_push(int x, int z, int dx, int dz);
bool vol3_boxing_draw(unsigned i, s32 *x, s32 *z);
bool vol3_sinnoh_pc_locked(GameData *gameData);
u16 vol3_sinjoh_lunge(Field *field);
void vol3_act3_sync_hms(GameData *gameData, bool announce);
bool vol3_act3_hm_item_allowed(GameData *gameData, u16 item_id);
bool vol3_act3_hm_event_allowed(GameData *gameData, u32 hm_event_kind);
bool vol3_act3_hm_move_allowed(GameData *gameData, u16 move_id);
GameEvent *vol3_fracture_create_exit_event(GameSystem *gsys);
bool vol3_fracture_prepare_act3_return(SaveControl *save);
bool vol3_fracture_restore_vault2(GameData *gameData, BoxSaveAccessor *boxes);
u16 vol3_story_execute_action(GameSystem *gsys, u16 action);
u8 vol3_honey_shakes(u32 tree);
bool vol3_tablet_interact(FieldScriptEnv *env, u16 *result, u16 action);
u16 vol3_berry_interact(FieldScriptEnv *env, u16 action);
u16 vol3_story_execute_action_ex(GameSystem *gsys, u16 action, bool *out_chained_event);
#endif

#ifdef __cplusplus
}
#endif

#endif /* VOL3_FRACTURE_H */
