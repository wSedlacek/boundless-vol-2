#ifndef BB2_BATTLE_MOVES_H
#define BB2_BATTLE_MOVES_H

#include "types.h"
#include "struct_decls.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    BB2_TERRAIN_NONE = 0,
    BB2_TERRAIN_ELECTRIC = 1,
    BB2_TERRAIN_GRASSY = 2,
    BB2_TERRAIN_MISTY = 3,
    BB2_TERRAIN_PSYCHIC = 4,
} Bb2TerrainKind;

/* Battle lifecycle & turn/switch hooks */
void bb2_moves_init_battle(void);
void bb2_moves_on_turn_end(BattleServerFlow *flow);
void bb2_moves_on_member_in(BattleServerFlow *flow, BattleMon *mon);
void bb2_moves_on_damage_received(u8 defenderId);

/* Terrain, Sticky Web & Aurora Veil queries/clearers */
Bb2TerrainKind bb2_terrain_get(void);
void bb2_terrain_set(BattleServerFlow *flow, Bb2TerrainKind kind, u8 setterMonId);
void clear_side_hazards(BattleServerFlow *flow, u8 monId, u8 side);
void bb2_terrain_clear(BattleServerFlow *flow);
void bb2_sticky_web_clear(BattleServerFlow *flow, u8 side);
BOOL bb2_sticky_web_is_active(u8 side);
void bb2_aurora_veil_clear(BattleServerFlow *flow, u8 side);
BOOL bb2_aurora_veil_is_active(u8 side);
BOOL bb2_terrain_blocks_status(BattleServerFlow *flow, BattleMon *target, u32 condition);
BOOL bb2_terrain_blocks_priority_move(BattleServerFlow *flow, BattleMon *attacker, BattleMon *target, s32 priority);
void bb2_terrain_apply_damage_mods(BattleServerFlow *flow, BattleMon *attacker, BattleMon *defender, u16 moveId,
                                   u8 moveType, u32 *powerRatioInOut, u32 *dmgRatioInOut);
BOOL bb2_move_is_blocked_by_cooldown_or_throat_chop(BattleServerFlow *flow, BattleMon *mon, u16 moveId,
                                                    u16 *outMsgId);
void bb2_moves_on_move_used(BattleMon *mon, u16 moveId, BOOL succeeded);
void bb2_moves_on_stat_change_applied(u8 monId, s32 change);
u32 bb2_moves_override_type_effectiveness(BattleServerFlow *flow, BattleMon *attacker, BattleMon *target,
                                          u16 moveId, u8 moveType, u8 defenseType, u32 effectiveness);
BOOL bb2_moves_ignores_floating(u16 moveId);
BOOL bb2_moves_is_laser_focus_active(u8 monId);
BOOL bb2_moves_is_glaive_rush_active(u8 monId);

/* Extra Gen 6-9 move, ability, and item BattleEventItem registration */
BOOL bb2_move_add_extra_item(BattleMon *mon, u16 move, u32 subPriority);
BattleEventItem *bb2_ability_add_extra_item_gen69(BattleMon *mon, u16 ability, u8 monId, u32 pri, u32 subPri);
BattleEventItem *bb2_item_add_extra_item_gen69(BattleMon *mon, u16 itemId, u8 monId, u32 pri, u32 subPri);

#ifdef __cplusplus
}
#endif

#endif /* BB2_BATTLE_MOVES_H */
