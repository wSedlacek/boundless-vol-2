#include "bw2_addrs.h"

BW2_THUMB(B2_GetUnpackedPaletteData, fn_u32_2ptr);
BW2_THUMB(B2_MedalBox_GetRank, fn_u32_ptr);
BW2_THUMB(B2_TC_InitRank, fn_void_ptr);
BW2_THUMB(B2_TC_LoadCardPalette, fn_void_ptr_2u32);
BW2_THUMB(B2_TC_GetFrontChar, fn_u32_u32);
BW2_THUMB(B2_TC_GetFrontScreen, fn_u32_u32);
BW2_THUMB(B2_TC_LoadBackScreen, fn_void_ptr_u32);

// ============================================================================
// Feature: Runtime Black 2 / White 2 UI Theme Switch, White 2 Intro Skin Picker
//          & 8-Color BGR555 Accent Theme (Backported from 3DS port -> DS)
// ============================================================================

typedef void (*fn_void_clact_setup)(void*, uint32_t, void*, uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*fn_printq_print_color)(void*, void*, uint32_t, uint32_t, void*, void*, uint32_t);

BW2_THUMB(B2_PrintQueue_PrintColor, fn_printq_print_color);
BW2_THUMB(B2_GFL_BGSetScriptPalNum, fn_void_6u32);
BW2_THUMB(B2_GFL_BGQueueScriptLoad, fn_void_u32);
BW2_THUMB(B2_GFL_G3DManagerNewScene, fn_u32_2ptr);
BW2_THUMB(B2_GFL_BGLoadNCLRDefault, fn_void_6u32);
BW2_THUMB(B2_GFL_G2DIOReadFileById, fn_ptr_4u32);
BW2_THUMB(B2_GFL_G2DIOReadFileByArc, fn_ptr_ptr_3u32);
BW2_THUMB(B2_CLACT_LoadPlttDataFromArc, fn_ptr_ptr_3u32);
BW2_THUMB(B2_CLACT_ResSetupPlttRange, fn_void_clact_setup);
BW2_THUMB(B2_BB2_InitArcHandle, fn_void_ptr_u32);

enum {
    ACCENT_DEFAULT = 0,
    ACCENT_BLUE    = 1,
    ACCENT_PINK    = 2,
    ACCENT_RED     = 3,
    ACCENT_GREEN   = 4,
    ACCENT_PURPLE  = 5,
    ACCENT_GOLD    = 6,
    ACCENT_TEAL    = 7,
    ACCENT_BLACK   = 8,
    ACCENT_COUNT   = 9,
};

enum {
    ACCENT_BASE_BLUE = 0,
    ACCENT_BASE_PINK = 1,
    ACCENT_BASE_ALL  = 2,
};

static uint32_t is_ui_theme_white2(void) {
    uint16_t* cfg = bb2_get_config_ptr();
    if (!cfg) return 0u;
    return (cfg[0] & BB2_CFG0_UI_THEME_W2_BIT) ? 1u : 0u;
}

static uint32_t get_color_theme_raw(void) {
    uint16_t* cfg = bb2_get_config_ptr();
    if (!cfg) return ACCENT_DEFAULT;
    uint16_t raw = cfg[1];
    if ((raw & 7u) != 1u) {
        return ACCENT_DEFAULT;
    }
    uint32_t val = (((uint32_t)raw >> 9) & 0xFu) ^ 0xCu;
    return (val < (uint32_t)ACCENT_COUNT) ? val : (uint32_t)ACCENT_DEFAULT;
}

static uint32_t get_color_theme_resolved(uint32_t playerGender) {
    uint32_t v = get_color_theme_raw();
    if (v <= (uint32_t)ACCENT_DEFAULT || v >= (uint32_t)ACCENT_COUNT) {
        return (playerGender & 1u) ? (uint32_t)ACCENT_PINK : (uint32_t)ACCENT_BLUE;
    }
    return v;
}

static uint32_t get_color_theme_base_gender(uint32_t playerGender) {
    return (get_color_theme_resolved(playerGender) == (uint32_t)ACCENT_PINK) ? 1u : 0u;
}

// Exact integer BGR555 selective palette recoloring ported from NitroPort_AccentRecolorBgr555
typedef struct {
    uint8_t sh[3];
    uint8_t mid[3];
    uint8_t hi[3];
    int16_t chromaGain;
    int16_t lumaBoost;
} AccentRamp;

static const AccentRamp kAccentThemes[ACCENT_COUNT] = {
    /* DEFAULT */ { {  2, 11, 29 }, {  4, 17, 31 }, { 14, 24, 31 }, 256, 256 },
    /* BLUE    */ { {  2, 11, 29 }, {  4, 17, 31 }, { 14, 24, 31 }, 256, 256 },
    /* PINK    */ { { 24,  4, 12 }, { 31, 11, 18 }, { 31, 19, 23 }, 248, 256 },
    /* RED     */ { { 24,  2,  3 }, { 31,  5,  6 }, { 31, 13, 13 }, 264, 244 },
    /* GREEN   */ { {  2, 20, 10 }, {  5, 27, 14 }, { 14, 30, 19 }, 258, 282 },
    /* PURPLE  */ { { 12,  3, 25 }, { 17,  6, 30 }, { 22, 13, 31 }, 260, 236 },
    /* GOLD    */ { { 26, 15,  1 }, { 31, 23,  3 }, { 31, 28, 10 }, 272, 326 },
    /* TEAL    */ { {  1, 18, 20 }, {  4, 26, 27 }, { 14, 30, 30 }, 256, 274 },
    /* BLACK   */ { { 12, 13, 15 }, { 15, 16, 18 }, { 18, 19, 21 },  32, 148 },
};

static int32_t sdiv32(int32_t num, int32_t den) {
    if (den == 0) return 0;
    uint32_t neg = 0u;
    uint32_t a, b;
    if (num < 0) { neg ^= 1u; a = (uint32_t)(-num); } else { a = (uint32_t)num; }
    if (den < 0) { neg ^= 1u; b = (uint32_t)(-den); } else { b = (uint32_t)den; }
    uint32_t q = 0u;
    uint32_t rem = 0u;
    for (int i = 31; i >= 0; --i) {
        rem = (rem << 1) | ((a >> i) & 1u);
        if (rem >= b) {
            rem -= b;
            q |= (1u << i);
        }
    }
    return neg ? -(int32_t)q : (int32_t)q;
}

static uint16_t accent_recolor_bgr555(uint16_t color, uint32_t baseMode, uint32_t targetTheme) {
    if (targetTheme <= (uint32_t)ACCENT_DEFAULT || targetTheme >= (uint32_t)ACCENT_COUNT) {
        return color;
    }
    if ((baseMode == ACCENT_BASE_BLUE || baseMode == ACCENT_BASE_ALL) && targetTheme == ACCENT_BLUE) {
        return color;
    }
    if (baseMode == ACCENT_BASE_PINK && targetTheme == ACCENT_PINK) {
        return color;
    }

    int32_t top = color & 0x8000;
    int32_t r = color & 31;
    int32_t g = (color >> 5) & 31;
    int32_t b = (color >> 10) & 31;

    int32_t maxc = (r > g) ? ((r > b) ? r : b) : ((g > b) ? g : b);
    int32_t minc = (r < g) ? ((r < b) ? r : b) : ((g < b) ? g : b);
    int32_t delta = maxc - minc;
    if (delta == 0 || maxc == 0) {
        return color;
    }

    int32_t h;
    if (maxc == r) {
        h = sdiv32((g - b) * 960, delta);
        if (h < 0) h += 5760;
    } else if (maxc == g) {
        h = 1920 + sdiv32((b - r) * 960, delta);
    } else {
        h = 3840 + sdiv32((r - g) * 960, delta);
    }
    if (h >= 5760) h -= 5760;

    int32_t w;
    if (baseMode == ACCENT_BASE_ALL) {
        w = 256;
    } else {
        int32_t centerH  = (baseMode == ACCENT_BASE_PINK) ? 5472 : 3280;
        int32_t fullBand = (baseMode == ACCENT_BASE_PINK) ? 448 : 480;
        int32_t edgeBand = (baseMode == ACCENT_BASE_PINK) ? 672 : 720;
        int32_t diff = h - centerH;
        if (diff > 2880) diff -= 5760;
        else if (diff < -2880) diff += 5760;
        int32_t adiff = (diff < 0) ? -diff : diff;
        if (adiff <= fullBand) {
            w = 256;
        } else if (adiff < edgeBand) {
            w = sdiv32((edgeBand - adiff) * 256, edgeBand - fullBand);
        } else {
            return color;
        }
    }

    int32_t y256 = 54 * r + 183 * g + 19 * b;
    int32_t yn = sdiv32(y256 * 256, 7936);

    if (targetTheme == ACCENT_BLACK) {
        int32_t scale = (148 * (256 - yn) + 88 * yn) >> 8;
        y256 = (y256 * scale) >> 8;
        if (y256 < 0) y256 = 0;
        else if (y256 > 7936) y256 = 7936;
        int32_t gy = (y256 + 128) >> 8;
        int32_t nb = (gy >= 4 && gy < 31) ? (gy + 1) : gy;
        int32_t fr = (r * (256 - w) + gy * w + 128) >> 8;
        int32_t fg = (g * (256 - w) + gy * w + 128) >> 8;
        int32_t fb = (b * (256 - w) + nb * w + 128) >> 8;
        if (fr < 0) fr = 0; else if (fr > 31) fr = 31;
        if (fg < 0) fg = 0; else if (fg > 31) fg = 31;
        if (fb < 0) fb = 0; else if (fb > 31) fb = 31;
        return (uint16_t)(top | fr | (fg << 5) | (fb << 10));
    }

    int32_t l2 = maxc + minc;
    int32_t denom = (l2 <= 31) ? l2 : (62 - l2);
    if (denom < 1) denom = 1;
    int32_t sHsl = sdiv32(delta * 256, denom);
    if (sHsl > 256) sHsl = 256;

    const AccentRamp* th = &kAccentThemes[targetTheme];
    int32_t lboost = th->lumaBoost;
    if (lboost != 256) {
        int32_t a = yn * 2;
        int32_t b2 = (256 - yn) * 2;
        int32_t liftEnv = (a < b2) ? a : b2;
        int32_t adj = ((lboost - 256) * liftEnv) >> 8;
        y256 = (y256 * (256 + adj)) >> 8;
        if (y256 < 0) y256 = 0;
        else if (y256 > 7936) y256 = 7936;
        yn = sdiv32(y256 * 256, 7936);
    }

    int32_t tr, tg, tb;
    if (yn <= 128) {
        int32_t t = yn * 2;
        tr = ((int32_t)th->sh[0] * (256 - t) + (int32_t)th->mid[0] * t) >> 8;
        tg = ((int32_t)th->sh[1] * (256 - t) + (int32_t)th->mid[1] * t) >> 8;
        tb = ((int32_t)th->sh[2] * (256 - t) + (int32_t)th->mid[2] * t) >> 8;
    } else {
        int32_t t = (yn - 128) * 2;
        tr = ((int32_t)th->mid[0] * (256 - t) + (int32_t)th->hi[0] * t) >> 8;
        tg = ((int32_t)th->mid[1] * (256 - t) + (int32_t)th->hi[1] * t) >> 8;
        tb = ((int32_t)th->mid[2] * (256 - t) + (int32_t)th->hi[2] * t) >> 8;
    }

    int32_t yt256 = 54 * tr + 183 * tg + 19 * tb;
    if (yt256 < 1) yt256 = 1;
    int32_t pr, pg, pb;
    if (y256 <= yt256) {
        pr = sdiv32(tr * y256, yt256);
        pg = sdiv32(tg * y256, yt256);
        pb = sdiv32(tb * y256, yt256);
    } else {
        int32_t rem = 7936 - yt256;
        int32_t num = y256 - yt256;
        if (rem < 1) rem = 1;
        pr = tr + sdiv32((31 - tr) * num, rem);
        pg = tg + sdiv32((31 - tg) * num, rem);
        pb = tb + sdiv32((31 - tb) * num, rem);
    }

    int32_t gy = (y256 + 128) >> 8;
    int32_t strength = (sHsl * (int32_t)th->chromaGain) >> 8;
    if (strength > 256) strength = 256;
    int32_t nr = gy + (((pr - gy) * strength) >> 8);
    int32_t ng = gy + (((pg - gy) * strength) >> 8);
    int32_t nb = gy + (((pb - gy) * strength) >> 8);

    int32_t fr = (r * (256 - w) + nr * w + 128) >> 8;
    int32_t fg = (g * (256 - w) + ng * w + 128) >> 8;
    int32_t fb = (b * (256 - w) + nb * w + 128) >> 8;
    if (fr < 0) fr = 0; else if (fr > 31) fr = 31;
    if (fg < 0) fg = 0; else if (fg > 31) fg = 31;
    if (fb < 0) fb = 0; else if (fb > 31) fb = 31;
    return (uint16_t)(top | fr | (fg << 5) | (fb << 10));
}

static void accent_recolor_palette(uint16_t* colors, uint32_t count, uint32_t baseMode, uint32_t targetTheme) {
    if (!colors || count == 0u) return;
    if (targetTheme <= (uint32_t)ACCENT_DEFAULT || targetTheme >= (uint32_t)ACCENT_COUNT) return;
    if ((baseMode == ACCENT_BASE_BLUE || baseMode == ACCENT_BASE_ALL) && targetTheme == ACCENT_BLUE) return;
    if (baseMode == ACCENT_BASE_PINK && targetTheme == ACCENT_PINK) return;
    for (uint32_t i = 0u; i < count; ++i) {
        colors[i] = accent_recolor_bgr555(colors[i], baseMode, targetTheme);
    }
}

// --- Open ArcTool* -> arcId tracker (only the 13 theme/accent-relevant archives) ---
#define ARCID_BTLV           11u
#define ARCID_FIELD_MENU     70u
#define ARCID_P_STATUS       77u
#define ARCID_ITEMMENU       87u
#define ARCID_B_BAG          98u
#define ARCID_B_PLIST        99u
#define ARCID_POKEDEX_GRA    157u
#define ARCID_INTRO          168u
#define ARCID_TVT            170u
#define ARCID_REPORT         193u
#define ARCID_FIELD_SAVEANIM 197u
#define ARCID_C_GEAR         287u
#define ARCID_GIMMICK        303u

#define ARC_MAP_SLOTS 16u
typedef struct {
    void*    arc;
    uint16_t arcId;
    uint16_t pad;
} ArcMapEntry;

static ArcMapEntry s_arc_map[ARC_MAP_SLOTS];
static uint32_t    s_arc_map_count;

static uint32_t is_theme_tracked_arc(uint32_t arcId) {
    if (arcId >= 320u) return 0u;
    static const uint32_t kTrackedMask[10] = {
        /*   0.. 31 */ (1u << ARCID_BTLV),
        /*  32.. 63 */ 0u,
        /*  64.. 95 */ (1u << (ARCID_FIELD_MENU - 64u)) | (1u << (ARCID_P_STATUS - 64u)) | (1u << (ARCID_ITEMMENU - 64u)),
        /*  96..127 */ (1u << (ARCID_B_BAG - 96u)) | (1u << (ARCID_B_PLIST - 96u)),
        /* 128..159 */ (1u << (ARCID_POKEDEX_GRA - 128u)),
        /* 160..191 */ (1u << (ARCID_INTRO - 160u)) | (1u << (ARCID_TVT - 160u)),
        /* 192..223 */ (1u << (ARCID_REPORT - 192u)) | (1u << (ARCID_FIELD_SAVEANIM - 192u)),
        /* 224..255 */ 0u,
        /* 256..287 */ (1u << (ARCID_C_GEAR - 256u)),
        /* 288..319 */ (1u << (ARCID_GIMMICK - 288u)),
    };
    return (kTrackedMask[arcId >> 5] >> (arcId & 31u)) & 1u;
}

static void arc_map_del(void* arc) {
    uint32_t n = s_arc_map_count;
    for (uint32_t i = 0u; i < n; ++i) {
        if (s_arc_map[i].arc == arc) {
            s_arc_map[i] = s_arc_map[n - 1u];
            s_arc_map_count = n - 1u;
            return;
        }
    }
}

static void arc_map_put(void* arc, uint32_t arcId) {
    if (!is_theme_tracked_arc(arcId)) {
        // Evict stale pointer if a heap was destroyed without GFL_ArcToolFree.
        if (s_arc_map_count != 0u) {
            arc_map_del(arc);
        }
        return;
    }
    uint32_t n = s_arc_map_count;
    for (uint32_t i = 0u; i < n; ++i) {
        if (s_arc_map[i].arc == arc) {
            s_arc_map[i].arcId = (uint16_t)arcId;
            return;
        }
    }
    if (n < ARC_MAP_SLOTS) {
        s_arc_map[n].arc = arc;
        s_arc_map[n].arcId = (uint16_t)arcId;
        s_arc_map_count = n + 1u;
    }
}

static uint32_t arc_map_get(void* arc) {
    uint32_t n = s_arc_map_count;
    for (uint32_t i = 0u; i < n; ++i) {
        if (s_arc_map[i].arc == arc) {
            return (uint32_t)s_arc_map[i].arcId;
        }
    }
    return 0xFFFFu;
}

__attribute__((used))
void c_hook_arc_track_create(void* arc, uint32_t arcId) {
    B2_BB2_InitArcHandle(arc, arcId);
    arc_map_put(arc, arcId);
}

__attribute__((used))
void c_hook_arc_track_free(void* arc) {
    if (s_arc_map_count != 0u) {
        arc_map_del(arc);
    }
    B2_GFL_HeapFree(arc);
}

// --- Central NCLR / ReadNCLR / CellActor palette remapper (UI THEME + COLOR THEME) ---

static uint8_t  s_pending_nclr_accent = 0u;
static uint8_t  s_pending_nclr_base   = 0u;
static uint16_t s_pending_nclr_req_sz = 0u;
static uint8_t  s_pending_pltt_accent = 0u;
static uint8_t  s_pending_pltt_base   = 0u;

static uint32_t remap_ui_theme_nclr(uint32_t arcId, uint32_t fileId) {
    if (!is_ui_theme_white2()) {
        return fileId;
    }
    switch (arcId) {
        case ARCID_P_STATUS:
            if (fileId == 1u) return 0u;
            if (fileId == 3u) return 2u;
            break;
        case ARCID_REPORT:
            if (fileId == 3u) return 2u;
            break;
        case ARCID_B_BAG:
            if (fileId == 2u) return 1u;
            break;
        case ARCID_B_PLIST:
            if (fileId == 20u) return 19u;
            break;
        case ARCID_BTLV:
            if (fileId == 0x1AFu) return 0x1AEu;
            if (fileId == 0x1B1u) return 0x1B0u;
            if (fileId == 0x168u) return 0x167u;
            break;
        case ARCID_INTRO:
            if (fileId == 2u) return 1u;
            break;
        case ARCID_GIMMICK:
            if (fileId == 4u) return 5u;
            break;
        case ARCID_FIELD_MENU:
            if (fileId == 1u) return 0u;
            break;
        default:
            break;
    }
    return fileId;
}

static uint32_t resolve_nclr_accent(uint32_t arcId, uint32_t fileId, uint32_t* outBase, uint32_t* outTarget, uint32_t* outReqSz) {
    *outBase = ACCENT_BASE_BLUE;
    *outTarget = ACCENT_DEFAULT;
    if (outReqSz) *outReqSz = 0u;
    uint32_t raw = get_color_theme_raw();
    if (raw == ACCENT_DEFAULT) {
        return fileId;
    }
    uint32_t gender = bb2_get_player_gender();
    uint32_t target = get_color_theme_resolved(gender);
    uint32_t baseG  = get_color_theme_base_gender(gender);

    if (arcId == ARCID_ITEMMENU) {
        if (fileId == 4u || fileId == 1u) {
            *outBase = (fileId == 1u) ? ACCENT_BASE_PINK : ACCENT_BASE_BLUE;
            *outTarget = target;
            return fileId;
        }
        if (fileId == 8u) {
            if (target != ACCENT_PINK) {
                *outBase = ACCENT_BASE_BLUE;
                *outTarget = target;
                if (outReqSz) *outReqSz = 0x20u;
            }
            return fileId;
        }
        if (fileId == 0x10u || fileId == 0x0Cu) {
            *outBase = (fileId == 0x0Cu) ? ACCENT_BASE_PINK : ACCENT_BASE_BLUE;
            *outTarget = target;
            return fileId;
        }
    } else if (arcId == ARCID_C_GEAR) {
        if (fileId == 0u || fileId == 1u) {
            *outBase = baseG ? ACCENT_BASE_PINK : ACCENT_BASE_BLUE;
            *outTarget = target;
            return baseG;
        }
        if (fileId == 4u || fileId == 5u) {
            *outBase = baseG ? ACCENT_BASE_PINK : ACCENT_BASE_BLUE;
            *outTarget = target;
            return 4u + baseG;
        }
        if (fileId == 14u || fileId == 15u) {
            *outBase = baseG ? ACCENT_BASE_PINK : ACCENT_BASE_BLUE;
            *outTarget = target;
            return 14u + baseG;
        }
        if (fileId == 6u || fileId == 7u) {
            if (target != ACCENT_BLUE && target != ACCENT_PINK) {
                *outBase = ACCENT_BASE_ALL;
                *outTarget = target;
            }
            return fileId;
        }
    } else if (arcId == ARCID_POKEDEX_GRA) {
        if (fileId == 0x68u || fileId == 0x69u) {
            if (target == ACCENT_BLUE || target == ACCENT_RED) {
                return 0x68u;
            }
            if (target == ACCENT_PINK) {
                return 0x69u;
            }
            *outBase = ACCENT_BASE_PINK;
            *outTarget = target;
            return 0x68u;
        }
    } else if (arcId == ARCID_TVT) {
        if (fileId == 6u || fileId == 7u) {
            *outBase = baseG ? ACCENT_BASE_PINK : ACCENT_BASE_BLUE;
            *outTarget = target;
            return baseG ? 6u : 7u;
        }
    } else if (arcId == ARCID_FIELD_SAVEANIM) {
        if (fileId == 1u) {
            *outBase = baseG ? ACCENT_BASE_PINK : ACCENT_BASE_BLUE;
            *outTarget = target;
            return fileId;
        }
    }
    return fileId;
}

__attribute__((used))
void* c_hook_nclr_read_by_id(uint32_t arcId, uint32_t fileId, uint32_t comp, uint32_t heapId) {
    if (!is_theme_tracked_arc(arcId)) {
        s_pending_nclr_accent = 0u;
        s_pending_nclr_req_sz = 0u;
        return B2_GFL_G2DIOReadFileById(arcId, fileId, comp, heapId);
    }
    fileId = remap_ui_theme_nclr(arcId, fileId);
    uint32_t baseMode, target, reqSz;
    fileId = resolve_nclr_accent(arcId, fileId, &baseMode, &target, &reqSz);
    s_pending_nclr_base = (uint8_t)baseMode;
    s_pending_nclr_accent = (uint8_t)target;
    s_pending_nclr_req_sz = (uint16_t)reqSz;
    return B2_GFL_G2DIOReadFileById(arcId, fileId, comp, heapId);
}

__attribute__((used))
void* c_hook_nclr_read_by_arc(void* arc, uint32_t fileId, uint32_t comp, uint32_t heapId) {
    uint32_t arcId = arc_map_get(arc);
    if (arcId == 0xFFFFu) {
        s_pending_nclr_accent = 0u;
        s_pending_nclr_req_sz = 0u;
        return B2_GFL_G2DIOReadFileByArc(arc, fileId, comp, heapId);
    }
    fileId = remap_ui_theme_nclr(arcId, fileId);
    uint32_t baseMode, target, reqSz;
    fileId = resolve_nclr_accent(arcId, fileId, &baseMode, &target, &reqSz);
    s_pending_nclr_base = (uint8_t)baseMode;
    s_pending_nclr_accent = (uint8_t)target;
    s_pending_nclr_req_sz = (uint16_t)reqSz;
    return B2_GFL_G2DIOReadFileByArc(arc, fileId, comp, heapId);
}

__attribute__((used))
void c_hook_nclr_recolor_and_flush(void* pRawData, uint32_t size) {
    uint32_t target = s_pending_nclr_accent;
    uint32_t baseMode = s_pending_nclr_base;
    uint32_t reqSz = s_pending_nclr_req_sz;
    s_pending_nclr_accent = 0u;
    s_pending_nclr_req_sz = 0u;
    if (target != 0u && pRawData && size >= 2u && (reqSz == 0u || size == reqSz)) {
        accent_recolor_palette((uint16_t*)pRawData, size >> 1, baseMode, target);
    }
    B2_DC_FlushRange(pRawData, size);
}

typedef struct {
    uint32_t fmt;
    uint32_t bExtendedPltt;
    uint32_t szByte;
    void*    pRawData;
} NnsPlttData;

__attribute__((used))
void* c_hook_g2dio_read_nclr_by_id(uint32_t arcId, uint32_t fileId, uint32_t comp, uint32_t heapId) {
    fileId = remap_ui_theme_nclr(arcId, fileId);
    return B2_GFL_G2DIOReadFileById(arcId, fileId, comp, heapId);
}

__attribute__((used))
void* c_hook_g2dio_read_nclr_arc(void* arc, uint32_t fileId, NnsPlttData** outPltt, uint32_t heapId) {
    uint32_t arcId = arc_map_get(arc);
    uint32_t baseMode = ACCENT_BASE_BLUE;
    uint32_t target = ACCENT_DEFAULT;
    if (arcId != 0xFFFFu) {
        fileId = remap_ui_theme_nclr(arcId, fileId);
        fileId = resolve_nclr_accent(arcId, fileId, &baseMode, &target, (uint32_t*)0);
    }
    void* buf = B2_GFL_G2DIOReadFileByArc(arc, fileId, 0u, heapId);
    if (!buf) return (void*)0;
    uint32_t ok = B2_GetUnpackedPaletteData(buf, outPltt);
    if (!ok) {
        B2_GFL_HeapFree(buf);
        return (void*)0;
    }
    if (target != 0u && outPltt && *outPltt && (*outPltt)->pRawData && (*outPltt)->szByte >= 2u) {
        uint16_t* cols = (uint16_t*)(*outPltt)->pRawData;
        uint32_t n = (*outPltt)->szByte >> 1;
        if (arcId == ARCID_C_GEAR && fileId == 6u) {
            for (uint32_t row = 0u; row + 16u <= n; row += 16u) {
                accent_recolor_palette(cols + row, 9u, baseMode, target);
            }
        } else {
            accent_recolor_palette(cols, n, baseMode, target);
        }
    }
    return buf;
}

__attribute__((used))
void* c_hook_clact_load_pltt_data(void* arc, uint32_t fileId, uint32_t heapId, uint32_t arg3) {
    uint32_t arcId = arc_map_get(arc);
    if (arcId == 0xFFFFu) {
        s_pending_pltt_accent = 0u;
        return B2_CLACT_LoadPlttDataFromArc(arc, fileId, heapId, arg3);
    }
    uint32_t baseMode, target;
    fileId = resolve_nclr_accent(arcId, fileId, &baseMode, &target, (uint32_t*)0);
    s_pending_pltt_base = (uint8_t)baseMode;
    s_pending_pltt_accent = (uint8_t)target;
    return B2_CLACT_LoadPlttDataFromArc(arc, fileId, heapId, arg3);
}

__attribute__((used))
void c_hook_clact_setup_pltt_range(void* mgr, uint32_t idx, void* rawFile, uint32_t vramType,
                                   uint32_t offset, uint32_t start, uint32_t count) {
    uint32_t target = s_pending_pltt_accent;
    uint32_t baseMode = s_pending_pltt_base;
    s_pending_pltt_accent = 0u;
    if (target != 0u && rawFile) {
        NnsPlttData* pltt = (NnsPlttData*)0;
        if (B2_GetUnpackedPaletteData(rawFile, &pltt) && pltt && pltt->pRawData) {
            uint8_t* ptr = (uint8_t*)pltt->pRawData;
            uint32_t sz = pltt->szByte;
            if (start != 0u && (start << 5) < sz) {
                ptr += (start << 5);
                sz -= (start << 5);
            }
            if (count != 0u && (count << 5) < sz) {
                sz = (count << 5);
            }
            accent_recolor_palette((uint16_t*)ptr, sz >> 1, baseMode, target);
            B2_DC_FlushRange(ptr, sz);
            // NNS_G2dUnpackNCL mutates pRawData from relative offset to absolute pointer in place;
            // restore the relative offset so B2_CLACT_ResSetupPlttRange unpacks cleanly.
            pltt->pRawData = (void*)((uintptr_t)pltt->pRawData - (uintptr_t)pltt);
        }
    }
    B2_CLACT_ResSetupPlttRange(mgr, idx, rawFile, vramType, offset, start, count);
}

// --- Non-NCLR Overlay Hooks for UI Theme & Color Theme ---

__attribute__((used))
uint32_t c_hook_ui_theme_is_white2(void) {
    return is_ui_theme_white2();
}

__attribute__((used))
uint32_t c_hook_ui_theme_get_game_version(void) {
    return is_ui_theme_white2() ? 0x16u : 0x17u; // VERSION_WHITE2=22, VERSION_BLACK2=23
}

__attribute__((used))
uint32_t c_hook_accent_is_pink(void* playerInfo) {
    uint32_t gender = playerInfo ? (B2_GetTrainerGender(playerInfo) & 1u) : 0u;
    return (get_color_theme_resolved(gender) == ACCENT_PINK) ? 1u : 0u;
}

__attribute__((used))
uint32_t c_hook_cgear_init_base_gender(void* playerInfo) {
    uint32_t gender = playerInfo ? (B2_GetTrainerGender(playerInfo) & 1u) : 0u;
    uint32_t target = get_color_theme_resolved(gender);
    uint32_t baseG = get_color_theme_base_gender(gender);
    // Recolor OV 79 sDarkColors[2] @ 0x021ED7F4 in-place for SetDark/ShowAlert/PanelTask/BlendPanels
    volatile uint16_t* dark = (volatile uint16_t*)0x021ED7F4u;
    dark[0] = accent_recolor_bgr555(0x0441u, ACCENT_BASE_BLUE, target);
    dark[1] = accent_recolor_bgr555(0x0423u, ACCENT_BASE_PINK, target);
    B2_DC_FlushRange((void*)0x021ED7F4u, 4u);
    return baseG;
}

__attribute__((used))
void c_hook_start_menu_load_bg_tail(uint32_t arcId, uint32_t fileId, uint32_t type,
                                    uint32_t offset, uint32_t size, uint32_t heapId) {
    B2_GFL_BGLoadNCLRDefault(arcId, fileId, type, offset, size, heapId);
    if (is_ui_theme_white2()) {
        B2_GFL_BGSetScriptPalNum(3u, 0u, 0u, 32u, 24u, 4u);
        B2_GFL_BGSetScriptPalNum(6u, 0u, 0u, 32u, 24u, 4u);
        B2_GFL_BGQueueScriptLoad(3u);
        B2_GFL_BGQueueScriptLoad(6u);
    }
}

__attribute__((used))
void c_hook_start_menu_print_player_name(void* queue, void* bmp, uint32_t x, uint32_t y,
                                         void* str, void* font, uint32_t origColor) {
    uint32_t raw = get_color_theme_raw();
    uint32_t color = origColor;
    if (raw != ACCENT_DEFAULT) {
        if (raw == ACCENT_PINK || raw == ACCENT_RED) {
            color = 0x14C0u; // PRINT_COLOR(5, 6, 0)
        } else if (raw == ACCENT_BLACK) {
            color = 0x0440u; // PRINT_COLOR(1, 2, 0)
        } else {
            color = 0x0C80u; // PRINT_COLOR(3, 4, 0)
        }
    }
    B2_PrintQueue_PrintColor(queue, bmp, x, y, str, font, color);
}

__attribute__((used))
uint32_t c_hook_medal_box_get_rank_palette(void* medalSave) {
    uint32_t rank = B2_MedalBox_GetRank(medalSave);
    if (rank == 4u && !is_ui_theme_white2()) {
        rank = 5u;
    }
    return rank;
}

typedef struct {
    uint32_t arcId;
    uint32_t fileId;
    uint32_t flag;
} G3dResSetup;

typedef struct {
    const G3dResSetup* res;
    uint32_t           resCount;
    const void*        actors;
    uint32_t           actorCount;
} G3dSceneSetup;

static const G3dResSetup kIntroWhite2Res[6] = {
    { ARCID_INTRO, 23u, 0u }, { ARCID_INTRO, 19u, 0u }, { ARCID_INTRO, 20u, 0u },
    { ARCID_INTRO, 21u, 0u }, { ARCID_INTRO, 14u, 0u }, { ARCID_INTRO, 15u, 0u },
};

__attribute__((used))
uint32_t c_hook_intro_g3d_new_scene(void* mgr, const G3dSceneSetup* origSetup) {
    if (is_ui_theme_white2() && origSetup && origSetup->res && origSetup->resCount == 6u &&
        origSetup->res[0].arcId == ARCID_INTRO) {
        G3dResSetup w2Res[6];
        for (uint32_t i = 0u; i < 6u; ++i) {
            w2Res[i] = kIntroWhite2Res[i];
        }
        uint32_t origBmd = origSetup->res[0].fileId;
        if (origBmd == 31u) {
            w2Res[0].fileId = 33u; // White 2 Boy skin picker BMD0
        } else if (origBmd == 32u) {
            w2Res[0].fileId = 34u; // White 2 Girl skin picker BMD0
        } else if (origBmd == 35u) {
            w2Res[0].fileId = 37u; // White 2 Boy BW1/BW2 style picker BMD0
        } else if (origBmd == 36u) {
            w2Res[0].fileId = 38u; // White 2 Girl BW1/BW2 style picker BMD0
        }
        G3dSceneSetup w2Setup;
        w2Setup.res = w2Res;
        w2Setup.resCount = 6u;
        w2Setup.actors = origSetup->actors;
        w2Setup.actorCount = origSetup->actorCount;
        return B2_GFL_G3DManagerNewScene(mgr, &w2Setup);
    }
    return B2_GFL_G3DManagerNewScene(mgr, (void*)origSetup);
}

// OV 186 Trainer Card UI Theme hooks (preserve SaveData, only affect display when !isOtherCard)
static uint32_t tc_is_own_card_w2(uint8_t* work) {
    if (!is_ui_theme_white2() || !work) return 0u;
    uint8_t* data = *(uint8_t**)(work + 0x28u);
    if (!data) return 0u;
    if ((data[4] & 0x08u) != 0u) return 0u; // isOtherCard
    return 1u;
}

__attribute__((used))
void c_hook_tc_init_rank(uint8_t* work) {
    uint8_t* data = *(uint8_t**)(work + 0x28u);
    uint8_t orig = data[0];
    if (tc_is_own_card_w2(work)) data[0] = 0x16u;
    B2_TC_InitRank(work);
    data[0] = orig;
}

__attribute__((used))
void c_hook_tc_load_card_palette(uint8_t* work, uint32_t stars, uint32_t hasDex) {
    uint8_t* data = *(uint8_t**)(work + 0x28u);
    uint8_t orig = data[0];
    if (tc_is_own_card_w2(work)) data[0] = 0x16u;
    B2_TC_LoadCardPalette(work, stars, hasDex);
    data[0] = orig;
}

__attribute__((used))
uint32_t c_hook_tc_get_front_char(uint32_t ver, uint8_t* work) {
    if (tc_is_own_card_w2(work)) ver = 0x16u;
    return B2_TC_GetFrontChar(ver);
}

__attribute__((used))
uint32_t c_hook_tc_get_front_screen(uint32_t ver, uint8_t* work) {
    if (tc_is_own_card_w2(work)) ver = 0x16u;
    return B2_TC_GetFrontScreen(ver);
}

__attribute__((used))
void c_hook_tc_load_back_screen(uint8_t* work, uint32_t ver) {
    if (tc_is_own_card_w2(work)) ver = 0x16u;
    B2_TC_LoadBackScreen(work, ver);
}
