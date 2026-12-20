#ifndef BB2_BATTLE_INFO_H
#define BB2_BATTLE_INFO_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Active BattleViewCore tracking (client.c & move_effect_battle_view_effect.c) */
void bb2_battle_info_set_view_core(void *view_core);
void bb2_battle_info_on_effect_exit(void);

/* Type icons beside HP bars (called right after BattleViewGauge_Update) */
void bb2_battle_info_on_gauge_update(void *gauge);

/* Move effectiveness pills (called right after BattleViewInput_DrawMoveTiles) */
void bb2_battle_info_draw_move_effectiveness(void *bitmap, uint32_t battle_rule,
                                             const uint16_t moves[4]);

/* Target-select effectiveness pills (called around BattleViewInput_DrawTargetPanels) */
void bb2_battle_info_set_target_move(uint16_t move);
bool bb2_battle_info_target_slot_has_pill(uint32_t battle_rule, const void *target_param, int slot);
void bb2_battle_info_draw_target_effectiveness(void *bitmap, uint32_t battle_rule,
                                               const void *target_param);

/* Poké Ball catch % Gen 5 capsule pills in Battle Bag (list cards & detail screen) */
void bb2_battle_info_draw_ball_catch_pct(void *palette_fade, void *bitmap, uint16_t ball_item, bool is_detail);

/* Quick Throw Last Used Poké Ball (EventWork 0x5016, wild battle Root Menu HUD & X/touch trigger) */
void bb2_quick_throw_save_last_ball(uint16_t item_id);
void bb2_quick_throw_on_root_start(void *main_module, void *pokemon_con, void *view_core,
                                   void *proc_mon, uint32_t bag_mode, bool is_first_action,
                                   bool target_hiding, int heap_id);
uint16_t bb2_quick_throw_poll(void);
void bb2_quick_throw_clear(void);

/* Shiny Escape Confirmation helper (called from BattleClient_ActionSelectEscape) */
bool bb2_battle_try_shiny_escape_prompt(void *main_module, void *pokemon_con,
                                        void *proc_mon, void *view_core);

#ifdef __cplusplus
}
#endif

#endif /* BB2_BATTLE_INFO_H */
