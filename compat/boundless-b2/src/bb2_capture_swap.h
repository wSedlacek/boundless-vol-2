#ifndef BB2_CAPTURE_SWAP_H
#define BB2_CAPTURE_SWAP_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Prompt modes shared with PokedexNickname (OV 297) */
enum {
    BB2_PROMPT_NORMAL             = 0,
    BB2_PROMPT_ASK_SWAP           = 1,
    BB2_PROMPT_SHOW_SWAPPED_MSG   = 2,
    BB2_PROMPT_SHOW_TRANSFER_ONLY = 3,
    BB2_PROMPT_STATIC_REROLL      = 4,
};

/* ============================================================================
 * Post-Capture Full-Party Swap (pokemon-unwritten Layer 1 Vol. I #23)
 * ============================================================================ */

/* Called at the start of EventBattleReturn_Main / EventBattleCall_Callback to clear state. */
void bb2_capswap_reset(void);

/* Records the victory BGM ID before a real post-capture evolution fades it out. */
void bb2_capswap_note_win_bgm(uint16_t bgm_id);

/* Called in EventBattleReturn when party is full during capture.
 * Returns true if there is an empty PC box slot and swap flow should take over
 * (caller should leave work->boxMessage = NULL to suppress premature PC transfer text). */
bool bb2_capswap_begin_full_party(void *game_data, uint16_t box_msg_id, int *out_box);

/* Called in EventBattleReturn STEP_STORE_CAUGHT instead of depositing immediately.
 * Returns true if the caught PartyPkm was stashed for the post-battle swap prompt. */
bool bb2_capswap_stash_caught(const void *party_pkm, bool is_new_dex);

/* Returns true if a full-party swap prompt is pending after EventBattleReturn finishes. */
bool bb2_capswap_is_pending(void);

/* Creates the GameEvent running Ask Swap -> Party Screen (mode 18) -> Swap/Box + confirmation. */
void *bb2_capswap_create_event(void *gsys, void *game_data);

/* True while Party List mode 18 is open for Capture Swap (allows swapping Eggs into Box). */
bool bb2_capswap_is_in_pokelist(void);

/* ============================================================================
 * PokedexNickname / PokedexRegistration Prompt Hooks (OV 297)
 * ============================================================================ */

uint8_t bb2_capswap_get_prompt_mode(void);
bool bb2_capswap_suppress_cry(void);

/* Formats custom prompt string into dst_strbuf and sets *out_skip_yesno if applicable.
 * Returns true if handled (caller should skip default nickname template formatting). */
bool bb2_capswap_format_prompt(void *wordset, void *dst_strbuf, void *msg_data,
                               void *box_data, uint32_t dest_box, uint8_t *out_skip_yesno);

/* ============================================================================
 * Collection r28/r29 Static Re-roll
 * ============================================================================ */

/* Wraps a static wild encounter event so fleeing asks "Meet the Pokemon again?":
 * YES returns to the field and waits for A to re-roll with a fresh shiny check. */
void *bb2_static_reroll_wrap_event(void *gsys, void *field,
                                   uint16_t species, uint8_t level, uint8_t form, uint16_t flags);

#ifdef __cplusplus
}
#endif

#endif /* BB2_CAPTURE_SWAP_H */
