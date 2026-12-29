#ifndef BB2_MEGA_H
#define BB2_MEGA_H

#include <stdbool.h>
#include "types.h"
#include "struct_decls.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Battle lifecycle */
void bb2_mega_init_battle(void);

/* Move Select UI hooks (client.c FIGHT_SEQUENCE_*) */
void bb2_mega_on_move_select_start(BattleMainModule *mainModule, BattleMon *mon);
void bb2_mega_on_move_select_poll(BOOL screenIdle);
void bb2_mega_on_move_select_end(BOOL cancelled);

/* Server-flow hooks (server_flow.c) */
void bb2_mega_on_member_in(BattleServerFlow *flow, BattleMon *mon);
void bb2_mega_process_turn_evolutions(BattleServerFlow *flow);

/* Form preservation & reversion hooks (bb2_battle.c / bb2_battle_info.c) */
BOOL bb2_mega_is_mon_mega(u8 monId);
BOOL bb2_mega_get_active_form(u8 monId, u8 *outForm);
void bb2_mega_on_switch_in_restore(BattleMon *mon);
void bb2_mega_on_fainted_revert(BattleMon *mon);
void bb2_mega_on_write_to_src_revert(BattleMon *mon);

/* Client-side Mega Evolution animation hook (client.c BattleClient_ScChangeForm).
 * Returns -1 if this SC_CHANGE_FORM is not a Mega Evolution (caller runs vanilla path),
 * 0 while the cutscene is still playing, or 1 when finished. */
int bb2_mega_sc_change_form_step(BattleMainModule *mainModule, BattlePokemonCon *pokemonCon,
                                 BattleViewCore *viewCore, s32 *seq, u8 monId, u8 dstForm,
                                 BOOL chapterSkipping);

#ifdef __cplusplus
}
#endif

#endif /* BB2_MEGA_H */
