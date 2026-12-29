#ifndef BB2_BATTLE_H
#define BB2_BATTLE_H

#include <stdbool.h>
#include <stdint.h>

#include "types.h"
#include "struct_decls.h"
#include "battle/battle_event.h"
#include "battle/battle_handler.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Custom Boundless Black 2 Battle Event IDs (>= 0x100) */
enum {
    BB2_BATTLE_EVENT_BERRY_CONSUMED       = 0x101, /* 257 */
    BB2_BATTLE_EVENT_GET_MOVE_PARAM_PASS2 = 0x102, /* 258 */
    BB2_BATTLE_EVENT_SIDE_EFFECT_ADDED    = 0x103, /* 259 */
    BB2_BATTLE_EVENT_DAMAGE_END_SUB_EXTRA = 0x104, /* 260 */
    BB2_BATTLE_EVENT_GEM_CONSUMED         = 0x105, /* 261 */
    BB2_BATTLE_EVENT_CORROSION_CHECK      = 0x106, /* 262 */
    BB2_BATTLE_EVENT_CONTACT_OVERRIDE     = 0x107, /* 263 */
    BB2_BATTLE_EVENT_PARENTAL_BOND_CHECK  = 0x108, /* 264 */
    BB2_BATTLE_EVENT_INTIMIDATE_REACT     = 0x109, /* 265 */
    BB2_BATTLE_EVENT_DISGUISE_CHECK       = 0x10a, /* 266 */
    BB2_BATTLE_EVENT_RIPEN_MULTIPLIER     = 0x10c, /* 268 */
    BB2_BATTLE_EVENT_IGNORE_REDIRECTION   = 0x10d, /* 269 */
    BB2_BATTLE_EVENT_PROTECT_BYPASS       = 0x10e, /* 270 */
    BB2_BATTLE_EVENT_SPECIAL_PRIORITY     = 0x10f, /* 271 */
    BB2_BATTLE_EVENT_HP_HALF_CROSSED      = 0x110, /* 272 */
    BB2_BATTLE_EVENT_DAMAGE_END_PRE86     = 0x111, /* 273 */
    BB2_BATTLE_EVENT_DANCER_COLLECT       = 0x112, /* 274 */
    BB2_BATTLE_EVENT_STAT_STAGE_RAISED    = 0x113, /* 275 */
    BB2_BATTLE_EVENT_FIELD_REEVAL         = 0x114, /* 276 */
    BB2_BATTLE_EVENT_FORCE_SUN_CHECK      = 0x115, /* 277 */
    BB2_BATTLE_EVENT_TERA_SHELL_CHECK     = 0x116, /* 278 */
    BB2_BATTLE_EVENT_SYMBIOSIS_COLLECT    = 0x117, /* 279 */
};

#define BB2_TYPE_FAIRY 17u
#define BB2_TYPE_NULL  18u

/* Battle lifecycle reset */
void bb2_battle_init_state(void);
void bb2_battle_reset_ngas(void);
void bb2_battle_on_turn_start(void);

/* Difficulty gates: Easy (0) = caps OFF, Switch/Bag ON; Normal (1) & Challenge (2) =
 * forced Set, Trainer Battle Bag OFF, Base hard caps (no Edge EXP) in Vol. I, and
 * full-game Edge EXP caps in Vol. II (Challenge adds native Vol. II zone offsets +1..+4). */
u32 bb2_battle_get_difficulty_mode(void);
BOOL bb2_battle_is_easy_difficulty(void);
void bb2_set_new_game_difficulty(uint8_t difficulty);
uint8_t bb2_get_new_game_difficulty(void);
void bb2_apply_new_game_difficulty(SaveControl *save);
const u16 *bb2_default_memory_link_player_name(void);
BOOL bb2_battle_check_event_flag(u16 flagId);
u32 bb2_battle_get_post_unova_cap(bool is_unwritten_base);
void bb2_battle_apply_tr3d_scaling(u32 trainerId, PokemonParty *party, bool is_unwritten_base);

/* 18x18 Fairy Type Chart + Delta Stream */
#define BB2_AL4_TYPE_CHART 0x02210F6Au
u32 bb2_get_type_effectiveness(u8 atkType, u8 defType);
u32 bb2_get_type_weaknesses(u8 atkType, u8 *outTypes);
u32 bb2_check_type_effectiveness(u8 moveType, u8 defType);

/* Dynamic move type for battle move-select buttons (ov168/ov169) */
void bb2_set_current_move_input_mon(BattleMon *mon);
BattleMon *bb2_get_current_move_input_mon(void);
u8 bb2_get_dynamic_move_type_for_mon(u16 move, BattleMon *mon);

/* Neutralizing Gas (256) & Comatose (213) */
BOOL bb2_ngas_is_immune_ability(u16 ability);
BOOL bb2_ngas_is_suppressed(BattleMon *mon);
BOOL bb2_ngas_check_condition(BattleMon *mon, u32 cond);
void bb2_ngas_on_clear_mon_effects(BattleServerFlow *flow, BattleMon *mon, BOOL isRotation);
void bb2_battle_call_handlers_wrapped(BattleServerFlow *flow, u32 event, u32 factorType, BOOL checkSkip,
                                      void (*coreFn)(BattleServerFlow *, u32, u32, BOOL));
BOOL bb2_comatose_check_condition(BattleMon *mon, u32 cond);
u32 bb2_comatose_get_status(BattleMon *mon);

/* Primal Weather (189/190/191) & Ability-310 Sun override */
void bb2_primal_weather_validate(BattleServerFlow *flow, u32 excludeMonId);
BOOL bb2_primal_weather_blocks_change(BattleServerFlow *flow);
u8 bb2_get_weather_with_sun_override(BattleServerFlow *flow, u8 monId, BOOL showPopup);

/* Ruin abilities (Tablets/Sword/Vessel/Beads) & Dark/Fairy Aura + Aura Break */
void bb2_call_move_power_with_auras(BattleServerFlow *flow);
void bb2_call_stat_handlers_with_ruin(BattleServerFlow *flow, u32 event);

/* Form change persistence (Zygarde 1008, Minior 928, Terapagos 1084, Greninja 712, Palafin 938, Mimikyu 873, Eiscue 945) */
void bb2_write_mon_to_src(BattleMon *mon, BOOL revertForm);
void bb2_on_mon_fainted_clear(BattleMon *mon);
void bb2_on_mon_fainted_record(u8 monId);
void bb2_change_form_wrapped(BattleMon *mon, u8 form, BOOL readdAbilityOnServer);
void bb2_clear_for_switch_set_form(BattleMon *mon, u8 form);
void bb2_clear_for_switch_in_post(BattleMon *mon);
void bb2_cramorant_check_surf(BattleServerFlow *flow, BattleMon *attacker, u16 move, u32 effectiveness);

/* Disguise / Ice Face, Protect / King's Shield / Spiky Shield, Unseen Fist */
BOOL bb2_check_effective_contact(BattleServerFlow *flow, u16 moveId, u8 attackerId);
BOOL bb2_check_ignore_redirection(BattleServerFlow *flow, u8 attackerId, u16 moveId);
u32 bb2_check_protect_bypass(BattleServerFlow *flow, u8 attackerId, u16 moveId);
void bb2_set_protect_ctx(BattleServerFlow *flow, BattleMon *attacker, u16 moveId);
BOOL bb2_check_protect_break_extra(BattleServerFlow *flow, BattleMon *attacker, BattleMon *target, u16 moveId);
void bb2_on_protect_blocked_hit(BattleServerFlow *flow, BattleMon *attacker, BattleMon *target, u16 moveId);
BOOL bb2_check_disguise_endure(BattleServerFlow *flow, BattleMon *attacker, BattleMon *target, u16 moveId,
                               u16 *adjustedDamage, BattleFlowDamageEntry *entry);
void bb2_on_record_damage_post(BattleServerFlow *flow, BattleMon *target);
void bb2_protect_mark_shield(u8 monId, u16 moveId);
BOOL bb2_is_kings_or_spiky_shield(u16 moveId);
void bb2_side_guard_protect_wrapper(BattleEventHandlerFn origHandler, BattleEventItem *item,
                                    BattleServerFlow *flow, u8 side, s32 *work);

/* Tera Shell, Parental Bond, Dancer, Stat Boosts, HP 50% threshold */
u32 bb2_check_tera_shell_effectiveness(BattleServerFlow *flow, BattleMon *attacker, BattleMon *defender,
                                       u16 move, u32 eff);
void bb2_tera_shell_check_popup(BattleServerFlow *flow, u8 defenderId, u32 fixedDamage);
BOOL bb2_check_parental_bond_and_shuriken(BattleServerFlow *flow, BattleMon *attacker, BattleMonSet *targets,
                                          u16 moveId, BattleFlowHitWork *hitWork, BOOL stockRet);
BOOL bb2_is_parental_bond_second_hit(BattleServerFlow *flow);
void bb2_damage_move_ctx_push(BattleServerFlow *flow, BattleMon *attacker, BattleMonSet *targets, u16 moveId,
                              const u32 *effIn, u32 *effOut);
void bb2_damage_move_ctx_pop(void);
BOOL bb2_is_in_dancer(void);
void bb2_dancer_record_move_end(u16 moveId, BOOL succeeded);
void bb2_server_control_fight_wrapped(BattleServerFlow *flow, BattleMon *mon, BattleAction *action,
                                      u32 key,
                                      void (*fightFn)(BattleServerFlow *, BattleMon *, BattleAction *, u32));
u32 bb2_simple_damage_core_wrapped(BattleServerFlow *flow, BattleMon *mon, u16 damage, BattleHandlerString *msg,
                                   u32 (*origFn)(BattleServerFlow *, BattleMon *, u16, BattleHandlerString *));
void bb2_on_stat_stage_changed(BattleServerFlow *flow, BattleMon *mon, u32 stat, u8 oldStage, u8 newStage);

/* Gen 6+ Rules: Powder/Sheer Cold/Prankster/Toxic/Corrosion/Electric-Para/Exp.Share/LevelCap/BallFetch/Berry/Symbiosis */
BOOL bb2_check_no_effect_extra(BattleMon *attacker, BattleMon *target, u16 moveId);
BOOL bb2_is_guaranteed_hit_extra(BattleMon *attacker, u16 moveId);
u32 bb2_add_condition_check_fail_extra(BattleServerFlow *flow, BattleMon *attacker, BattleMon *target,
                                       u32 condition, u32 stockResult);
BOOL bb2_is_gastro_acid_blocked_ability(u16 ability);
BOOL bb2_is_mold_breaker_ignored_ability(u16 ability, BOOL (*stockFn)(u16));
BOOL bb2_is_unremovable_item(u16 species, u16 item);
BOOL bb2_has_safety_goggles(BattleServerFlow *flow, u8 monId);
u32 bb2_get_ripen_multiplier(BattleServerFlow *flow, u8 monId);
void bb2_on_berry_consumed(BattleServerFlow *flow, BattleMon *mon, u16 item, u32 flag);
void bb2_on_item_consumed_post(BattleServerFlow *flow, BattleMon *mon, u16 oldItem, u16 newItem, BOOL recordConsumed);
void bb2_on_ball_throw_failed(BattleMon *mon, u16 item);
BOOL bb2_is_gorilla_tactics_locked(BattleClient *client, BattleMon *mon, u16 move, BattleViewStringParam *param);
void bb2_clear_gorilla_tactics_on_switch(BattleMon *mon);
BOOL bb2_is_assault_vest_blocked(BattleMon *mon, u16 move, BattleViewStringParam *param);

/* Level Cap & Exp. Share All */
u32 bb2_battle_get_level_cap(void);
u32 bb2_apply_level_cap_and_get_level(BattleMon *mon, u32 *expInOut);
void bb2_reset_exp_share_msg_flag(void);
BOOL bb2_try_emit_bench_exp_msg(BattleServerCommandQueue *queue);
BOOL bb2_can_evolve_by_level_now(PartyPkm *pkm);

/* Gen 6-9 Native Ability & Item Handler Registration (replaces DS ARMv5 AL4 function-pointer tables) */
BattleEventItem *bb2_ability_add_extra_item(BattleMon *mon, u16 ability, u8 monId, u32 pri, u32 subPri);
BattleEventItem *bb2_item_add_extra_item(BattleMon *mon, u16 item, u8 monId, u32 pri, u32 subPri);

/* SCN1 Native Hook Wrappers (safe native C fallbacks + Heavy-Duty Boots hazard immunity) */
u8 bb2_scn1_get_hazard_target_side(u8 monId, BattleServerFlow *flow, u32 hazardKind);

/* Persistent Charge (Gen 9) helper */
void bb2_charge_update_on_move_param(u8 monId, u16 moveId, u8 moveType);

/* Symmetric Gym & Elite Four Field Effects (shared/gym_field_rules.h) */
uint8_t bb2_gym_field_rule_for_mainmod(BattleMainModule *mainMod);
uint32_t bb2_gym_field_eval_ratio(BattleMainModule *mainMod, BattleMon *atk, BattleMon *def,
                                  uint16_t moveId, uint8_t moveType, int effectiveness);
void bb2_gym_field_on_start_weather(BattleServerFlow *flow, u8 *weatherInOut);
BOOL bb2_gym_field_on_battle_start(BattleServerFlow *flow);
void bb2_gym_field_apply_damage(BattleServerFlow *flow);

#ifdef __cplusplus
}
#endif

#endif /* BB2_BATTLE_H */
