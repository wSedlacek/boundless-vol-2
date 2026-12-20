#ifndef BB2_BATTLE_EXT_H
#define BB2_BATTLE_EXT_H

#include "types.h"
#include "struct_decls.h"
#include "battle/select/select_party_list_main.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Feature 1: Battle Scan (Hold L/R when opening Party in battle to inspect enemy team) */
u8 bb2_battle_scan_get_client_id(BattleMainModule *mainModule, BattleClient *client,
                                 BattlePartyListParam *param, u8 mode);

/* Feature 2: 3D Animated Battle Backgrounds */
BOOL bb2_battle_has_3d_backdrops(void);
u32 bb2_battle_bg_table_id(void);
void bb2_battle_resolve_def_3d_bg(const void *bgTableBytes, u32 tableSize,
                                  BattleMainModule *mainModule, u32 battleStyle, u32 battleType,
                                  u32 bgType, u32 terrain, u16 zoneId, u8 envSeason, u16 studioMode,
                                  u8 *ioFieldId, u8 *ioFieldSeason, u8 *ioStageId);
void bb2_battle_apply_3d_bg(BattleFieldStatus *status, GameData *gameData, u16 zoneId);
void bb2_battle_apply_trainer_bg(BattleFieldStatus *status, u32 trainerId);

/* Feature 3: Enemy Battle AI Overhaul */
void bb2_ai_update_party_illusion_disguises(BattleMainModule *mainModule, BattleParty *party, u8 clientId);
u32 bb2_ai_calc_damage(BattleServerFlow *flow, u8 attackerId, u8 defenderId, u16 move,
                       BOOL withEffectiveness, u32 damageRoll);
BOOL bb2_ai_should_switch_if_choiced(BattleClient *client, BattleMon *mon, BattleMon *target);
void bb2_ai_pick_best_mon_to_switch_into(BattleClient *client, u8 *list, u8 count, BattleMon *defender);

/* Upgraded Battle AI VM Opcodes (ov170 sTrainerAICommands slots 44, 63, 81, 94, 104) */
BOOL bb2_ai_op44_if_type_eff(VM *vm, void *work);
BOOL bb2_ai_op63_move_param_or_flag(VM *vm, void *work);
BOOL bb2_ai_op81_if_target_is_ally(VM *vm, void *work);
BOOL bb2_ai_op94_target_attacker_cat(VM *vm, void *work);
BOOL bb2_ai_op104_grounded_terrain(VM *vm, void *work);

/* Helpers exported by src/battle/client/client.c for bb2_battle_ai.c */
BattleMainModule *bb2_client_get_main_module(BattleClient *client);
BOOL bb2_client_check_mon_to_switch_with_se_move(BattleClient *client, BattleMon *target, s32 minEffectiveness);
BOOL bb2_client_is_unselectable_move(BattleClient *client, BattleMon *mon, u16 moveId);

#ifdef __cplusplus
}
#endif

#endif /* BB2_BATTLE_EXT_H */
