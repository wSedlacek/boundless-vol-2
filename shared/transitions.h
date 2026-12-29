#ifndef BB2_SHARED_TRANSITIONS_H
#define BB2_SHARED_TRANSITIONS_H

#include <stdint.h>

/*
 * Boundless Black 2 Battle Transitions V32.3 (84 Legendary, Mythical & Ultra Beast
 * Cut-Ins, by teezgo). Platform-neutral species/slot lookup, SE, and timing rules
 * shared between the native 3DS C implementation and host unit tests; mirrors the
 * NDS OV 36 / OV 146 V32.3 patch byte-for-byte.
 */

#define BB2_TR_DRAGON_COUNT      81u  /* 30 base + 2 gap (0xFFFF) + 49 V32.3 species (slots 1..81) */
#define BB2_TR_NEW_START_SLOT0   32u  /* 0-based index where the 49 new V32.3 species begin */
#define BB2_TR_NEW_COUNT         49u
#define BB2_TR_A116_BASE_SLOT   310u  /* a/1/1/6[310..633]: 81 * 4 entries (Kanto occupies 430..434) */
#define BB2_TR_A116_KANTO_BASE  429u  /* + kanto_slot (1..5) => a/1/1/6[430..434] */
#define BB2_TR_A116_BW1_FLY     634u  /* a/1/1/6[634..637]: BW1 Fly BMD0s shifted past V32.3 */

#define BB2_TR_MODEL_FORCES     153u  /* 0x99: a/1/1/8[36] WILD_FORCES_OF_NATURE */
#define BB2_TR_MODEL_DRAGON     163u  /* 0xA3: a/1/1/8[38] WILD_LEGENDARY_DRAGON */

#define BB2_TR_EFFECT_DRAGON   0x21u
#define BB2_TR_EFFECT_FORCES   0x22u
#define BB2_TR_CUTIN_HEATRAN    34u   /* a/1/1/8[34] used for Heatran (slot 27) in V32.3 */
#define BB2_TR_CUTIN_FORCES     36u   /* a/1/1/8[36] WILD_FORCES_OF_NATURE */
#define BB2_TR_CUTIN_DRAGON     38u   /* a/1/1/8[38] WILD_LEGENDARY_DRAGON */

#define BB2_TR_SLOT_RAYQUAZA     3u   /* 1-based slot: only encounter running at 3/4 update cadence */
#define BB2_TR_SLOT_PALKIA       5u   /* 1-based slot: uses V32 SE profile 5 (frames 10, 38) */
#define BB2_TR_SLOT_HEATRAN     27u   /* 1-based slot: uses cut-in 34 + cleared secondary actor */

#define BB2_TR_SE_REGI_BEEP  0x056Bu
#define BB2_TR_SE_V32_A      0x08DFu
#define BB2_TR_SE_V32_B      0x08E0u

typedef enum {
    BB2_TR_WIDE_NONE        = 0u, /* Not a custom transition: keep vanilla port behavior */
    BB2_TR_WIDE_NATIVE_1TO1 = 1u, /* Native 5:3 ortho ([-80..+80]), 1:1 unstretched artwork */
    BB2_TR_WIDE_REGI_BLACK  = 2u, /* Native 5:3 ortho + seamless full-widescreen pure black clear */
    BB2_TR_WIDE_COVER_X     = 3u, /* Native 5:3 live 3D field (zero pop) + overlay X scaled to cover margins */
} Bb2TrWidescreenMode;

typedef struct {
    uint8_t pending_slot; /* 0 or 1..81 (consumed in LoadG3DSceneTemplate) */
    uint8_t active_slot;  /* 0 or 1..81 (slots 15..81 remap to 6 or 7 on load) */
    uint8_t orig_slot;    /* 0 or 1..81 (preserved pre-remap for widescreen mode lookup) */
    uint8_t kanto_slot;   /* 0 or 1..5 (Zapdos=1, Articuno=2, Moltres=3, Mewtwo=4, Mew=5) */
    uint8_t se_profile;   /* 0 or 1..4 for V32.3 slots 33..81 (mirrors OV 36 state[3]) */
    uint8_t frame_subcnt; /* 3/4-speed cadence counter (Rayquaza only in V32.3) */
} Bb2TransitionState;

/* 1-based slot index (1..81) matching NDS OV 36 table @ 0x021D54B4. */
static inline uint8_t bb2_tr_find_dragon_slot(int32_t species) {
    static const uint16_t kSpecies[BB2_TR_DRAGON_COUNT] = {
        /*  1..3   Hoenn Weather Trio */   382u,  383u,  384u,
        /*  4..6   Sinnoh Creation    */   483u,  484u,  487u,
        /*  7..8   Johto Tower Duo    */   250u,  249u,
        /*  9..12  Hoenn/Sinnoh Regis */   377u,  378u,  379u,  486u,
        /* 13..14  Galar Regis (BB2)  */  1070u, 1071u,
        /* 15..18  Johto Beasts/Celeb */   243u,  244u,  245u,  251u,
        /* 19..22  Hoenn Eon/Mythical */   381u,  380u,  385u,  386u,
        /* 23..27  Sinnoh Myth/Sub    */   492u,  493u,  491u,  488u,  485u,
        /* 28..30  Lake Guardians     */   480u,  481u,  482u,
        /* 31..32  Reserved (Kanto)   */ 0xFFFFu, 0xFFFFu,
        /* 33..35  Unova Mythicals    */   494u,  648u,  649u,
        /* 36..41  Kalos Legend/Myth  */  1000u,  960u, 1008u,  967u, 1065u, 1021u,
        /* 42      Magearna           */  1013u,
        /* 43..46  Tapu Guardians     */  1012u,  961u,  969u,  966u,
        /* 47..51  Alola Light/Myth   */  1001u, 1002u, 1054u,  971u, 1032u,
        /* 52      Eternatus          */   965u,
        /* 53..63  Ultra Beasts (11)  */  1018u, 1017u,  974u, 1037u, 1038u, 1039u,
                                          1040u, 1041u, 1042u, 1043u, 1044u,
        /* 64..69  Galar Box/Crown    */  1003u, 1004u, 1047u,  972u,  959u, 1048u,
        /* 70..73  Treasures of Ruin  */  1014u, 1078u, 1015u, 1016u,
        /* 74..75  Paldea Box Trio    */  1006u, 1007u,
        /* 76..81  Loyal 3/DLC Myth   */  1081u,  968u, 1029u, 1051u, 1084u, 1085u,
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
 * Resolve V32.3 keyList (0x24..0x26), post-load active_slot, and SE profile
 * from 0-based dragon slot index (0..80). Mirrors OV 36 @ 0x021D1F8C & 0x021D51CC.
 */
static inline uint16_t bb2_tr_resolve_dragon_keylist(uint8_t slot0, uint8_t *io_active_slot,
                                                     uint8_t *out_se_profile) {
    static const uint8_t kNewFlags[BB2_TR_NEW_COUNT] = {
        0x00u, 0x00u, 0x00u, 0x03u, 0x03u, 0x01u, 0x0Cu, 0x01u, 0x00u, 0x00u,
        0x00u, 0x00u, 0x00u, 0x00u, 0x00u, 0x01u, 0x08u, 0x01u, 0x00u, 0x01u,
        0x00u, 0x00u, 0x00u, 0x00u, 0x00u, 0x00u, 0x00u, 0x00u, 0x00u, 0x00u,
        0x00u, 0x04u, 0x04u, 0x00u, 0x00u, 0x01u, 0x00u, 0x01u, 0x00u, 0x01u,
        0x00u, 0x10u, 0x00u, 0x01u, 0x00u, 0x00u, 0x00u, 0x0Cu, 0x00u,
    };
    if (out_se_profile != 0) {
        *out_se_profile = 0u;
    }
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
    if (slot0 < BB2_TR_NEW_START_SLOT0) {
        uint32_t bit = (uint32_t)(slot0 - 14u);
        return ((0x000014B7u >> bit) & 1u) ? 0x26u : 0x25u;
    }
    {
        uint8_t idx = (uint8_t)(slot0 - BB2_TR_NEW_START_SLOT0);
        uint8_t fl = (idx < BB2_TR_NEW_COUNT) ? kNewFlags[idx] : 0u;
        uint8_t lo = (uint8_t)(fl & 3u);
        if (out_se_profile != 0) {
            *out_se_profile = (uint8_t)(fl >> 2);
        }
        if (lo >= 2u) {
            if (io_active_slot != 0) {
                *io_active_slot = 6u;
            }
            lo = (uint8_t)(lo - 2u);
        }
        return (lo & 1u) ? 0x26u : 0x25u;
    }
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
        uint16_t t0 = (active_slot == 6u) ? 50u : 112u;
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

/* Resolve V32.3 custom SE (0x08DF / 0x08E0 / 0x056B) for this frame, or 0 if silent. */
static inline uint16_t bb2_tr_resolve_frame_se(uint8_t active_slot, uint8_t se_profile, uint16_t frame) {
    static const uint8_t kSeFrames[5][2] = {
        {  3u, 39u }, /* profile 1: Zacian, Zamazenta */
        {  0u, 37u }, /* profile 2: Necrozma          */
        {  0u, 39u }, /* profile 3: Diancie, Terapagos*/
        {  0u, 41u }, /* profile 4: Koraidon          */
        { 10u, 38u }, /* profile 5: Palkia            */
    };
    uint8_t prof = 0u;
    if (active_slot == BB2_TR_SLOT_PALKIA) {
        prof = 5u;
    } else if ((active_slot == 6u || active_slot == 7u) && se_profile != 0u && se_profile <= 4u) {
        prof = se_profile;
    }
    if (prof != 0u) {
        if (frame == 0u) {
            return 0u;
        }
        if (frame == (uint16_t)kSeFrames[prof - 1u][0]) {
            return BB2_TR_SE_V32_A;
        }
        if (frame == (uint16_t)kSeFrames[prof - 1u][1]) {
            return BB2_TR_SE_V32_B;
        }
        return 0u;
    }
    return bb2_tr_should_play_regi_se(active_slot, frame) ? BB2_TR_SE_REGI_BEEP : 0u;
}

/*
 * Native 3DS 5:3 widescreen layout mode for a V32.3 transition cut-in:
 *   - Hoenn Trio (1..3), Ho-Oh (7), Lugia (8), Kanto 5:
 *     native 1:1 5:3 ortho ([-80..+80]), keeping symbols/bursts unstretched
 *     while the live 3D field fills all 400x240 pixels.
 *   - 6 Regis (9..14): native 1:1 5:3 ortho + full-screen pure black 3D clear so
 *     circular braille dots float cleanly on seamless black without edge leaks.
 *   - Sinnoh Creation Trio (4..6, incl. reworked Dialga/Palkia) & slots 15..81:
 *     native 5:3 live 3D overworld (zero pop/zoom) with the full-frame ci_smr
 *     overlay plane scaled horizontally to cover side margins.
 */
static inline uint8_t bb2_tr_widescreen_mode(uint8_t orig_slot, uint8_t kanto_slot, uint16_t effect_id) {
    if ((effect_id == BB2_TR_CUTIN_DRAGON || effect_id == BB2_TR_CUTIN_HEATRAN) && orig_slot != 0u) {
        if (orig_slot >= 9u && orig_slot <= 14u) {
            return (uint8_t)BB2_TR_WIDE_REGI_BLACK;
        }
        if ((orig_slot >= 4u && orig_slot <= 6u) || orig_slot >= 15u) {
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
