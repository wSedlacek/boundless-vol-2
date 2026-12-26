#ifndef BB2_SHARED_TRANSITIONS_H
#define BB2_SHARED_TRANSITIONS_H

#include <stdint.h>

/*
 * Boundless Black 2 Battle Transitions V28 (35 Legendary Cut-Ins, by teezgo).
 * Platform-neutral species/slot lookup and timing rules shared between the
 * native 3DS C implementation and host unit tests; mirrors the NDS OV 36 /
 * OV 146 V28 patch byte-for-byte.
 */

#define BB2_TR_DRAGON_COUNT      30u
#define BB2_TR_A116_BASE_SLOT   310u /* a/1/1/6[310..429]: 30 * 4 entries (BMD0, BCA0, BTA0, pad) */
#define BB2_TR_A116_KANTO_BASE  429u /* + kanto_slot (1..5) => a/1/1/6[430..434] */
#define BB2_TR_A116_BW1_FLY     435u /* a/1/1/6[435..438]: BW1 Fly BMD0s shifted past V28 */

#define BB2_TR_MODEL_FORCES     153u /* 0x99: a/1/1/8[36] WILD_FORCES_OF_NATURE */
#define BB2_TR_MODEL_DRAGON     163u /* 0xA3: a/1/1/8[38] WILD_LEGENDARY_DRAGON */

#define BB2_TR_EFFECT_DRAGON   0x21u
#define BB2_TR_EFFECT_FORCES   0x22u
#define BB2_TR_CUTIN_FORCES    36u   /* a/1/1/8[36] WILD_FORCES_OF_NATURE */
#define BB2_TR_CUTIN_DRAGON    38u   /* a/1/1/8[38] WILD_LEGENDARY_DRAGON */
#define BB2_TR_SE_REGI_BEEP  0x056Bu

typedef enum {
    BB2_TR_WIDE_NONE        = 0u, /* Not a V28 transition: keep vanilla port behavior */
    BB2_TR_WIDE_NATIVE_1TO1 = 1u, /* Native 5:3 ortho ([-80..+80]), 1:1 unstretched artwork */
    BB2_TR_WIDE_REGI_BLACK  = 2u, /* Native 5:3 ortho + seamless full-widescreen pure black clear */
    BB2_TR_WIDE_COVER_X     = 3u, /* Native 5:3 live 3D field (zero pop) + overlay X scaled to cover margins */
} Bb2TrWidescreenMode;

typedef struct {
    uint8_t pending_slot; /* 0 or 1..30 (consumed in LoadG3DSceneTemplate) */
    uint8_t active_slot;  /* 0 or 1..30 (slots 15..30 remap to 7 on load) */
    uint8_t orig_slot;    /* 0 or 1..30 (preserved pre-remap for widescreen mode lookup) */
    uint8_t kanto_slot;   /* 0 or 1..5 (Zapdos=1, Articuno=2, Moltres=3, Mewtwo=4, Mew=5) */
    uint8_t frame_subcnt; /* 3/4-speed cadence counter (skip every 4th update frame) */
} Bb2TransitionState;

/* 1-based slot index (1..30) matching NDS OV 36 table @ 0x021D5738. */
static inline uint8_t bb2_tr_find_dragon_slot(int32_t species) {
    static const uint16_t kSpecies[BB2_TR_DRAGON_COUNT] = {
        /*  1..3  Hoenn Weather Trio */  382u,  383u,  384u,
        /*  4..6  Sinnoh Creation    */  483u,  484u,  487u,
        /*  7..8  Johto Tower Duo    */  250u,  249u,
        /*  9..12 Hoenn/Sinnoh Regis */  377u,  378u,  379u,  486u,
        /* 13..14 Galar Regis (BB2)  */ 1070u, 1071u,
        /* 15..18 Johto Beasts/Celeb */  243u,  244u,  245u,  251u,
        /* 19..22 Hoenn Eon/Mythical */  381u,  380u,  385u,  386u,
        /* 23..27 Sinnoh Myth/Sub    */  492u,  493u,  491u,  488u,  485u,
        /* 28..30 Lake Guardians     */  480u,  481u,  482u,
    };
    uint32_t i;
    if (species <= 0 || species > 0xFFFF) {
        return 0u;
    }
    for (i = 0u; i < BB2_TR_DRAGON_COUNT; i++) {
        if (kSpecies[i] == (uint16_t)species) {
            return (uint8_t)(i + 1u);
        }
    }
    return 0u;
}

/* Kanto birds + Mewtwo/Mew (form == 0 only), matching OV 36 @ 0x021C600C. */
static inline uint8_t bb2_tr_find_kanto_slot(int32_t species, int32_t form) {
    static const uint8_t kKanto[8] = {
        2u, /* 144 Articuno */
        1u, /* 145 Zapdos   */
        3u, /* 146 Moltres  */
        0u, /* 147 Dratini  */
        0u, /* 148 Dragonair*/
        0u, /* 149 Dragonite*/
        4u, /* 150 Mewtwo   */
        5u, /* 151 Mew      */
    };
    if (form != 0 || species < 144 || species > 151) {
        return 0u;
    }
    return kKanto[species - 144];
}

/*
 * Resolve V28 keyList (0x24..0x26) and post-load active_slot from 0-based
 * dragon slot index (0..29). Mirrors OV 36 @ 0x021D1F66..0x021D2036.
 */
static inline uint16_t bb2_tr_resolve_dragon_keylist(uint8_t slot0, uint8_t *io_active_slot) {
    if (slot0 < 3u) {
        return 0x24u;
    }
    if (slot0 < 14u) {
        uint8_t d = (uint8_t)(slot0 - 3u);
        if (d <= 2u) {
            return (uint16_t)(0x24u + d); /* Dialga=0x24, Palkia=0x25, Giratina=0x26 */
        }
        return (d < 5u) ? 0x25u : 0x26u; /* Ho-Oh/Lugia=0x25, 6 Regis=0x26 */
    }
    if (io_active_slot != 0) {
        *io_active_slot = 7u;
    }
    return (slot0 == 21u /* Deoxys */ || slot0 == 24u /* Darkrai */) ? 0x26u : 0x25u;
}

/* Compute signed GX_SetMasterBrightness level (-16..+16) during STATE_UPDATE. */
static inline int bb2_tr_compute_update_brightness(uint8_t active_slot, uint16_t frame, uint8_t key_list) {
    uint32_t evy = 0u;
    if (active_slot >= 9u) {
        if (frame < 8u) {
            evy = 16u;
        } else if (frame >= 82u) {
            evy = (uint32_t)(frame - 82u) * 2u;
            if (evy > 16u) {
                evy = 16u;
            }
        }
        return -(int)evy;
    }
    if (active_slot >= 4u) {
        uint16_t t0 = (active_slot < 6u) ? 48u : (active_slot == 6u ? 50u : 82u);
        if (frame >= t0) {
            uint32_t d = (uint32_t)(frame - t0);
            evy = (key_list == 0x26u) ? (d * 3u) : (d * 2u);
            if (evy > 16u) {
                evy = 16u;
            }
        }
        return ((((uint32_t)(key_list - 0x24u)) >> 1) != 0u) ? -(int)evy : (int)evy;
    }
    return 0;
}

/* Compute signed GX_SetMasterBrightness level (-16 or +16) during STATE_WAIT_FADE. */
static inline int bb2_tr_compute_wait_fade_brightness(uint8_t active_slot, uint8_t key_list) {
    if (active_slot < 4u) {
        return 0;
    }
    return ((((uint32_t)(key_list - 0x24u)) >> 1) != 0u) ? -16 : 16;
}

/* True if the 6 Regis should play the braille-flash SE (0x056B) on this frame. */
static inline int bb2_tr_should_play_regi_se(uint8_t active_slot, uint16_t frame) {
    if (active_slot < 9u || frame < 9u) {
        return 0;
    }
    uint16_t d = (uint16_t)(frame - 9u);
    return (d <= 0x30u && (d & 7u) == 0u) ? 1 : 0;
}

/*
 * Native 3DS 5:3 widescreen layout mode for a V28 transition cut-in:
 *   - Hoenn Trio (1..3), Dialga (4), Palkia (5), Ho-Oh (7), Lugia (8), Kanto 5:
 *     native 1:1 5:3 ortho ([-80..+80]), keeping symbols/clocks/stars unstretched
 *     while background shards/bursts/live 3D field fill all 400x240 pixels.
 *   - 6 Regis (9..14): native 1:1 5:3 ortho + full-screen pure black 3D clear so
 *     circular braille dots float cleanly on seamless black without edge leaks.
 *   - Giratina (6) & slots 15..30: native 5:3 live 3D overworld (zero pop/zoom)
 *     with the full-frame overlay plane scaled horizontally to cover side margins.
 */
static inline uint8_t bb2_tr_widescreen_mode(uint8_t orig_slot, uint8_t kanto_slot, uint16_t effect_id) {
    if (effect_id == BB2_TR_CUTIN_DRAGON && orig_slot != 0u) {
        if (orig_slot >= 9u && orig_slot <= 14u) {
            return (uint8_t)BB2_TR_WIDE_REGI_BLACK;
        }
        if (orig_slot == 6u || orig_slot >= 15u) {
            return (uint8_t)BB2_TR_WIDE_COVER_X;
        }
        return (uint8_t)BB2_TR_WIDE_NATIVE_1TO1;
    }
    if (effect_id == BB2_TR_CUTIN_FORCES && kanto_slot != 0u) {
        return (uint8_t)BB2_TR_WIDE_NATIVE_1TO1;
    }
    return (uint8_t)BB2_TR_WIDE_NONE;
}

/* Orthographic half-width (fx32) matching 256 + 2*wide_extra (0x40000 @ 4:3, 0x50000 @ 5:3). */
static inline int32_t bb2_tr_wide_ortho_half_w(int wide_extra) {
    if (wide_extra <= 0) {
        return 0x40000;
    }
    return 0x40000 + wide_extra * 0x800;
}

/* Horizontal overlay scale (fx32) spanning [-64..+64] to [-half_w..+half_w] (0x1000 @ 4:3, 0x1400 @ 5:3). */
static inline int32_t bb2_tr_wide_cover_scale_x(int wide_extra) {
    if (wide_extra <= 0) {
        return 0x1000;
    }
    return 0x1000 + wide_extra * 0x20;
}

#endif /* BB2_SHARED_TRANSITIONS_H */
