#ifndef BB2_NUZLOCKE_H
#define BB2_NUZLOCKE_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Nuzlocke EventFlags (stored in Boundless RGNF TLV 0x3400..0x3FFF) */
#define BB2_NUZ_AREA_FLAG_BASE   0x3B20u /* 122 area flags: 0x3B20..0x3B99 */
#define BB2_NUZ_FLAG_ACTIVE      0x3B9Au
#define BB2_NUZ_FLAG_DUPES       0x3B9Bu
#define BB2_NUZ_FLAG_SHINY       0x3B9Cu
#define BB2_NUZ_FLAG_GIFTS       0x3B9Du
#define BB2_NUZ_FLAG_SET_STYLE   0x3B9Eu

/* Core queries */
bool bb2_nuzlocke_is_supported(void);
bool bb2_nuzlocke_clause(uint32_t idx); /* 0=active, 1=dupes, 2=shiny, 3=gifts/statics/dexnav, 4=set */
bool bb2_nuzlocke_is_pkm_dead(const void *party_pkm);

/* New Game intro opt-in & clauses (ov294 + ov162) */
void bb2_nuzlocke_intro_cmd(int32_t arg);
void bb2_nuzlocke_intro_commit(void *save_control);
const uint16_t *bb2_nuzlocke_get_intro_string(uint32_t msg_id);

/* Set battle style enforcement (ov167) */
uint32_t bb2_nuzlocke_filter_battle_style(uint32_t style);

/* Wild battle entry & Gift Pokémon area tracking (ov036 + ov012) */
void bb2_nuzlocke_on_wild_battle_start(void *gsys, void *setup, bool is_special);
void bb2_nuzlocke_on_gift_pkm(void *game_data);

/* Poké Ball refusal (ov167 view_core + ov286 select_bag_main) */
bool bb2_nuzlocke_check_ball_blocked(void *main_module, bool stock_blocked);
const uint16_t *bb2_nuzlocke_get_ball_refused_msg(void);

/* Post-battle fainted -> dead mark (ov166) */
void bb2_nuzlocke_on_battle_return(void *party);

/* Revive block (ov165 party_list + ov167 server_flow_sub) */
bool bb2_nuzlocke_blocks_field_revive(const void *party_pkm, uint16_t item_id, int heap_id);
bool bb2_nuzlocke_blocks_battle_revive(void *main_module, void *target_mon);

/* Party screen dead-mon grayscale + Release-only menu (ov165) */
void bb2_nuzlocke_grayscale_palette(uint16_t *pal16);
void bb2_nuzlocke_set_dead_menu(bool active);
bool bb2_nuzlocke_is_dead_menu(void);

/* Whiteout game-over screen (ov295) */
const uint16_t *bb2_nuzlocke_get_gameover_msg(void);
uint32_t bb2_nuzlocke_filter_gameover_keys(uint32_t keys);

#ifdef __cplusplus
}
#endif

#endif /* BB2_NUZLOCKE_H */
