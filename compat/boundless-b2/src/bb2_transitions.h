#ifndef BB2_TRANSITIONS_H
#define BB2_TRANSITIONS_H

#include <stdbool.h>
#include <stdint.h>
#include "transitions.h"

/*
 * Native 3DS parity implementation of Boundless Black 2 Battle Transitions V32.3
 * (84 Legendary, Mythical & Ultra Beast Cut-Ins, by teezgo). Mirrors NDS OV 36 / OV 146.
 */

/* Called at start of EventBattleCall_DecideEnvWild to reset state for this encounter. */
void bb2_transition_on_decide_wild_begin(int32_t species, int32_t form);

/* Called before returning from EventBattleCall_DecideEnvWild to apply V32.3 effect/BGM override. */
void bb2_transition_on_decide_wild_end(unsigned int *encounter_effect, uint16_t *bgm, bool has_ost_bgm);

/* Called in EventFieldEffect_CreateBattleCutin to map Heatran (34), dragon/new (38), or Kanto (36). */
uint8_t bb2_transition_override_cutin_id(uint8_t cutin_id);

/* Called right after GFL_ArcSystemRead(&file, ARCID_FLD3D_CI_FILE, fileId) in LoadG3DSceneTemplate. */
void bb2_transition_patch_scene_file(uint16_t models[2], uint16_t anim1[4], uint16_t anim2[4], uint16_t *key_list);

/* Called before GFL_G3DSystemDrawObj in Field3DCutin_Draw for Hoenn Trio alpha ramp. */
void bb2_transition_pre_draw_actor(void *res_mdl, uint16_t frame);

/* True when V32.3 keeps Field_SetRenderMode(field, 0) (live 3D field behind cut-in, slots >= 4). */
bool bb2_transition_use_live_field(void);

/* True for the 6 Regis (active_slot >= 9), which open & close on black instead of white. */
bool bb2_transition_is_regi(void);

/* True while any non-vanilla dragon/new transition slot is active (used to stop SE players on cleanup). */
bool bb2_transition_is_active(void);

/* 3DS widescreen layout mode (Bb2TrWidescreenMode) for the active V32.3 cut-in effectId. */
uint8_t bb2_transition_widescreen_mode(uint16_t effect_id);

/* Called at the top of FIELD_3D_CUTIN_STATE_UPDATE; returns true to skip this frame (Rayquaza 3/4 speed). */
bool bb2_transition_should_skip_update_frame(void);

/*
 * Called in place of Field3DCutin_UpdateSound during STATE_UPDATE.
 * Returns true if V32.3 handled sound (caller must skip vanilla UpdateSound).
 */
bool bb2_transition_update_sound(uint16_t frame, uint16_t *out_se);

/*
 * Called in place of Field3DCutin_UpdateFade during STATE_UPDATE / STATE_WAIT_FADE.
 * Returns true if V32.3 handled brightness (sets *out_apply and *out_brightness).
 */
bool bb2_transition_update_fade(uint16_t frame, uint8_t key_list, bool wait_fade_state,
                                bool *out_apply, int *out_brightness);

/* Called in Field3DCutin_FreeG3D to clear active V32.3 state. */
void bb2_transition_reset(void);

#endif /* BB2_TRANSITIONS_H */
