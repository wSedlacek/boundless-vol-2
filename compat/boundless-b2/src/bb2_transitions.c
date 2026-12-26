#include "bb2_transitions.h"
#include "transitions_v28.h"

#ifndef NULL
#define NULL ((void *)0)
#endif

static Bb2TransitionState s_tr;

void bb2_transition_reset(void) {
    s_tr.pending_slot = 0u;
    s_tr.active_slot = 0u;
    s_tr.orig_slot = 0u;
    s_tr.kanto_slot = 0u;
    s_tr.frame_subcnt = 0u;
}

void bb2_transition_on_decide_wild_begin(int32_t species, int32_t form) {
    uint8_t slot;
    bb2_transition_reset();
    slot = bb2_tr_find_dragon_slot(species);
    if (slot != 0u) {
        s_tr.pending_slot = slot;
        s_tr.active_slot = slot;
        s_tr.orig_slot = slot;
        return;
    }
    s_tr.kanto_slot = bb2_tr_find_kanto_slot(species, form);
}

void bb2_transition_on_decide_wild_end(unsigned int *encounter_effect, uint16_t *bgm, bool has_ost_bgm) {
    if (s_tr.pending_slot != 0u) {
        if (encounter_effect != NULL) {
            *encounter_effect = BB2_TR_EFFECT_DRAGON;
        }
        return;
    }
    if (s_tr.kanto_slot != 0u) {
        if (encounter_effect != NULL) {
            *encounter_effect = BB2_TR_EFFECT_FORCES;
        }
        if (!has_ost_bgm && bgm != NULL) {
            *bgm = 0x0469u; /* SEQ_BGM_VS_TSUYOPOKE fallback when no OST table is loaded */
        }
    }
}

void bb2_transition_patch_scene_file(uint16_t *models0, uint16_t *anim1_0, uint16_t *anim1_1, uint16_t *key_list) {
    if (models0 == NULL) {
        return;
    }
    if (*models0 == BB2_TR_MODEL_FORCES && s_tr.kanto_slot != 0u) {
        *models0 = (uint16_t)(BB2_TR_A116_KANTO_BASE + (uint16_t)s_tr.kanto_slot);
        return;
    }
    if (*models0 == BB2_TR_MODEL_DRAGON && s_tr.pending_slot != 0u) {
        uint8_t slot0 = (uint8_t)(s_tr.pending_slot - 1u);
        uint16_t base = (uint16_t)(BB2_TR_A116_BASE_SLOT + (uint16_t)slot0 * 4u);
        s_tr.pending_slot = 0u;
        *models0 = base;
        if (anim1_0 != NULL) {
            *anim1_0 = (uint16_t)(base + 1u);
        }
        if (anim1_1 != NULL) {
            *anim1_1 = (uint16_t)(base + 2u);
        }
        if (key_list != NULL) {
            *key_list = bb2_tr_resolve_dragon_keylist(slot0, &s_tr.active_slot);
        }
    }
}

void bb2_transition_pre_draw_actor(void *res_mdl, uint16_t frame) {
    uint8_t *raw;
    uint32_t size_hdr;
    uint32_t alpha;

    if (res_mdl == NULL || s_tr.active_slot < 1u || s_tr.active_slot > 3u) {
        return;
    }
    raw = (uint8_t *)res_mdl;
    size_hdr = (uint32_t)raw[0] | ((uint32_t)raw[1] << 8) | ((uint32_t)raw[2] << 16) | ((uint32_t)raw[3] << 24);
    if (size_hdr != 0x1964u || raw[0x233] != 1u) {
        return;
    }
    alpha = (uint32_t)frame * 2u;
    if (alpha > 31u) {
        alpha = 31u;
    }
    raw[0x232] = (uint8_t)alpha;
    raw[0x230] = (alpha != 0u) ? 0xC0u : 0x00u;
}

bool bb2_transition_use_live_field(void) {
    return s_tr.active_slot >= 4u;
}

bool bb2_transition_is_regi(void) {
    return s_tr.active_slot >= 9u;
}

uint8_t bb2_transition_widescreen_mode(uint16_t effect_id) {
    return bb2_tr_widescreen_mode(s_tr.orig_slot, s_tr.kanto_slot, effect_id);
}

bool bb2_transition_should_skip_update_frame(void) {
    if (s_tr.pending_slot == 0u && s_tr.active_slot == 0u && s_tr.kanto_slot == 0u) {
        return false;
    }
    s_tr.frame_subcnt++;
    return (s_tr.frame_subcnt & 3u) == 0u;
}

bool bb2_transition_update_sound(uint16_t frame, uint16_t *out_se) {
    if (out_se != NULL) {
        *out_se = 0u;
    }
    if (s_tr.active_slot == 0u) {
        return false; /* Vanilla (and Kanto, which uses keyList 17) */
    }
    if (bb2_tr_should_play_regi_se(s_tr.active_slot, frame) && out_se != NULL) {
        *out_se = BB2_TR_SE_REGI_BEEP;
    }
    return true;
}

bool bb2_transition_update_fade(uint16_t frame, uint8_t key_list, bool wait_fade_state,
                                bool *out_apply, int *out_brightness) {
    if (out_apply != NULL) {
        *out_apply = false;
    }
    if (out_brightness != NULL) {
        *out_brightness = 0;
    }
    if (s_tr.active_slot == 0u) {
        return false; /* Vanilla / Kanto */
    }
    if (s_tr.active_slot <= 3u) {
        return true; /* Hoenn Weather Trio: no mid-cutin brightness fade */
    }
    if (out_apply != NULL) {
        *out_apply = true;
    }
    if (out_brightness != NULL) {
        *out_brightness = wait_fade_state
            ? bb2_tr_compute_wait_fade_brightness(s_tr.active_slot, key_list)
            : bb2_tr_compute_update_brightness(s_tr.active_slot, frame, key_list);
    }
    return true;
}
