// Layer 1 Base Enhanced — Battle Info HUD Redesign (Backported from 3DS Port)
//
// Upgrades Boundless Collection r26's Battle Info (OV 168 + AL[6]) with:
//   1. Compact 9x9 Rounded Type Badges with 5x5 Pokemon HOME-style white emblems
//      and diagonal '/' dual-type split (1 OAM sprite per battler, 3 dynamic
//      16-color palettes shared across 6 slots supporting all 18x18 dual types).
//   2. Caught Wild Foe [Ball] [Type] Name layout in BattleViewGauge_DrawName
//      (xText = 12 clamped for 10+ char names inside the 64px name bitmap, type
//      icon placed at -47..-39 with zero gauge shift, keeping Mega icon slot free).
//   3. Polished Rounded Gen 5 Move Effectiveness Pills (4x, 2x, 1/2, 1/4, 0x)
//      using unused PALFADE_BUFFER_SUB_BG Palette 13 slots 11..15 with 1px dark
//      rim, glossy top bevel, and 5px drop-shadowed glyphs (Singles/Doubles/Triples),
//      plus move-name right-clamping so long names never collide with pills.
//   4. Preserves Collection r27's Battle Bag Poke Ball Catch % overlay (0x02233664)
//      and Options Menu BATTLE INFO toggle bit (Config::padding2 bit 12).

#include <stdint.h>

#define ABIL_EELEVATE 312u

#define BB2_RGB555(r, g, b) \
    ((uint16_t)((((uint32_t)(r) >> 3) & 31u) | \
                ((((uint32_t)(g) >> 3) & 31u) << 5) | \
                ((((uint32_t)(b) >> 3) & 31u) << 10)))

// Verified BW2 USA v1.0.10 ARM9 / OV 167 / OV 168 / AL[4] / AL[6] addresses
typedef uint32_t (*fn_u32_void)(void);
typedef uint32_t (*fn_u32_u32)(uint32_t);
typedef uint32_t (*fn_u32_2u32)(uint32_t, uint32_t);
typedef uint32_t (*fn_u32_ptr)(void*);
typedef uint32_t (*fn_u32_ptr_u32)(void*, uint32_t);
typedef void*    (*fn_ptr_2u32)(uint32_t, uint32_t);
typedef void*    (*fn_ptr_3u32)(uint32_t, uint32_t, uint32_t);
typedef void*    (*fn_ptr_ptr_u32)(void*, uint32_t);
typedef void     (*fn_void_u32)(uint32_t);
typedef void     (*fn_void_ptr)(void*);
typedef void     (*fn_void_ptr_u32)(void*, uint32_t);
typedef void     (*fn_void_ptr_2u32)(void*, uint32_t, uint32_t);
typedef void     (*fn_void_2ptr)(void*, const void*);
typedef void     (*fn_void_3ptr)(void*, void*, void*);
typedef void     (*fn_void_ptr_ptr_u32)(void*, void*, uint32_t);
typedef void     (*fn_void_u32_ptr_u32)(uint32_t, const void*, uint32_t);
typedef uint32_t (*fn_load_pltt)(void*, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*fn_load_cell)(void*, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*fn_alloc_char)(uint32_t, uint32_t, uint32_t);
typedef void     (*fn_write_char)(uint32_t, const void*, uint32_t, uint32_t, uint32_t);
typedef void*    (*fn_actor_create)(void*, uint32_t, uint32_t, uint32_t, const void*, uint32_t, uint32_t);
typedef void     (*fn_pf_load_vram)(void*, uint32_t, uint32_t, uint32_t);
typedef void     (*fn_pf_write_data)(void*, const void*, uint32_t, uint32_t, uint32_t);
typedef void     (*fn_bmp_fill)(void*, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*fn_font_width)(void*, void*, uint32_t);
typedef void     (*fn_text_draw)(void*, int32_t, int32_t, void*, void*);
typedef uint32_t (*fn_get_move_type)(uint32_t, void*);

#define B2_Col_GetFlags               ((fn_u32_void)0x02232089u)
#define B2_COL_VIEW_CORE_PTR          ((void* volatile*)0x02236050u)

#define B2_AL4_BattleViewGauge_Main   ((fn_void_ptr)0x02221731u)
#define B2_AL4_BattleViewGauge_Exit   ((fn_void_ptr)0x02221741u)
#define B2_AL4_GetMoveType            ((fn_get_move_type)0x0221183Du)

#define B2_OV167_ViewCore_GetMon      ((fn_ptr_ptr_u32)0x021CEEC1u)
#define B2_OV167_GetPokeType          ((fn_u32_ptr)0x021BAFFDu)
#define B2_OV167_GetBattleMonStat     ((fn_u32_ptr_u32)0x021BB1B5u)
#define B2_OV167_GetHeldItem          ((fn_u32_ptr)0x021BB341u)
#define B2_OV167_IsFainted            ((fn_u32_ptr)0x021BB369u)
#define B2_OV167_GetTypeEff           ((fn_u32_2u32)0x021BD161u)
#define B2_OV167_GetTypePairEff       ((fn_u32_2u32)0x021BD1B1u)
#define B2_OV167_GetTypeEffMult       ((fn_u32_2u32)0x021BD1FDu)
#define B2_OV167_PokeType_Get1        ((fn_u32_u32)0x021CE53Du)
#define B2_OV167_PokeType_Get2        ((fn_u32_u32)0x021CE545u)
#define B2_OV167_PokeType_IsMono      ((fn_u32_u32)0x021CE5E9u)
#define B2_OV167_StartTargetSelect    ((fn_void_3ptr)0x021CEF95u)
#define B2_PokePara_GetParam_BI       ((uint32_t (*)(void*, uint32_t, uint32_t))0x0201CCF9u)
#define B2_PokePara_IsShiny_BI        ((uint32_t (*)(void*))0x0201CDADu)

extern void c_dex_register_mega_seen(uint32_t species, uint32_t form, uint32_t isShiny);

#define B2_OV168_GetPaletteFade       ((fn_u32_void)0x021E00B9u)
#define B2_OV168_GetBattleType        ((fn_u32_void)0x021E00F9u)
#define B2_OV168_DrawMoveTiles        ((fn_void_2ptr)0x021ED81Du)
#define B2_OV168_DrawTargetPanels     ((fn_void_3ptr)0x021EDC59u)

#define B2_PML_MoveGetParam           ((fn_u32_2u32)0x02021281u)
#define B2_TextRendererDrawToBitmap   ((fn_text_draw)0x02021CFDu)
#define B2_FontGetBlockWidth          ((fn_font_width)0x02022889u)
#define B2_PaletteFade_WriteData      ((fn_pf_write_data)0x02026E65u)
#define B2_PaletteFade_LoadFromVRAM   ((fn_pf_load_vram)0x02026F7Du)
#define B2_AppMenu_GetUINarcIdx       ((fn_u32_void)0x0202D7E1u)
#define B2_AppMenu_GetTypePlttFile    ((fn_u32_void)0x0202D7E5u)
#define B2_AppMenu_GetTypeCellFile    ((fn_u32_u32)0x0202D7F9u)
#define B2_AppMenu_GetTypeAnimFile    ((fn_u32_u32)0x0202D7FDu)
#define B2_GFL_BitmapFillArea         ((fn_bmp_fill)0x020470F9u)
#define B2_GFL_ArcCreateHandle        ((fn_ptr_2u32)0x0204AA31u)
#define B2_GFL_ArcFreeHandle          ((fn_void_ptr)0x0204AB0Du)
#define B2_CLACT_AllocChars           ((fn_alloc_char)0x0204B8BDu)
#define B2_CLACT_FreeChars            ((fn_void_u32)0x0204B98Du)
#define B2_CLACT_WriteCharData        ((fn_write_char)0x0204BAB9u)
#define B2_CLACT_LoadPlttRange        ((fn_load_pltt)0x0204BBB9u)
#define B2_CLACT_FreePltt             ((fn_void_u32)0x0204BCD1u)
#define B2_CLACT_ReplacePlttData      ((fn_void_u32_ptr_u32)0x0204BD11u)
#define B2_CLACT_GetPlttVramAddr      ((fn_u32_2u32)0x0204BDC1u)
#define B2_CLACT_LoadCellAnims        ((fn_load_cell)0x0204BDE1u)
#define B2_CLACT_FreeCellAnims        ((fn_void_u32)0x0204BE65u)
#define B2_CLACT_UnitCreate           ((fn_ptr_3u32)0x0204BF1Du)
#define B2_CLACT_UnitDelete           ((fn_void_ptr)0x0204BF99u)
#define B2_CLACT_ActorCreate          ((fn_actor_create)0x0204C041u)
#define B2_CLACT_ActorDelete          ((fn_void_ptr)0x0204C109u)
#define B2_CLACT_SetVisible           ((fn_void_ptr_u32)0x0204C125u)
#define B2_CLACT_IsVisible            ((fn_u32_ptr)0x0204C139u)
#define B2_CLACT_SetPos               ((fn_void_ptr_ptr_u32)0x0204C141u)
#define B2_CLACT_GetPos               ((fn_void_ptr_ptr_u32)0x0204C179u)
#define B2_CLACT_SetPalette           ((fn_void_ptr_2u32)0x0204C379u)

typedef struct {
    uint32_t fmt;
    uint32_t bExtendedPlt;
    uint32_t szByte;
    void*    pRawData;
} NnsPaletteData;

typedef struct {
    int16_t  x;
    int16_t  y;
    uint16_t animSeq;
    uint8_t  drawPrio;
    uint8_t  bgPrio;
} CellActorSetup;

typedef struct {
    int16_t x;
    int16_t y;
} CellActorPos;

// Stored directly in Collection r27's freed Battle Info BSS (0x02236054..0x022361F0,
// 412 bytes zeroed by do_autoload at boot -> 0 bytes added to payload.bin!).
typedef struct {
    void*    gauge;
    void*    unit;
    uint32_t pltt_res;
    uint32_t cell_anim_res;
    uint32_t char_res[8];
    void*    actors[8];
    uint8_t  built[8];
    uint8_t  types[8][2];
    int8_t   nameLeftX[8];
    uint16_t palBuf[48];
    uint16_t targetMove;
} Bb2TypeIconOverlay;

#define S_OVERLAY ((Bb2TypeIconOverlay*)0x02236054u)

static inline int battle_info_enabled(void) {
    return (B2_Col_GetFlags() & (1u << 12)) != 0u;
}

static void mem_zero(void* dst, uint32_t n) {
    uint8_t* p = (uint8_t*)dst;
    while (n--) {
        *p++ = 0u;
    }
}

// ============================================================================
// Compact 9x9 Rounded Type Badges with 5x5 HOME-style Emblems & '/' Split
// ============================================================================

static const uint16_t kTypeTriplets[18][3] = {
    /*  0: Normal   */ { BB2_RGB555(206, 210, 202), BB2_RGB555(162, 166, 156), BB2_RGB555(104, 108, 100) },
    /*  1: Fighting */ { BB2_RGB555(248, 122, 108), BB2_RGB555(214,  68,  56), BB2_RGB555(140,  34,  30) },
    /*  2: Flying   */ { BB2_RGB555(172, 206, 255), BB2_RGB555(122, 166, 240), BB2_RGB555( 70, 108, 184) },
    /*  3: Poison   */ { BB2_RGB555(212, 128, 240), BB2_RGB555(168,  76, 204), BB2_RGB555(108,  40, 140) },
    /*  4: Ground   */ { BB2_RGB555(248, 192, 114), BB2_RGB555(220, 146,  62), BB2_RGB555(146,  86,  32) },
    /*  5: Rock     */ { BB2_RGB555(224, 204, 142), BB2_RGB555(188, 164,  96), BB2_RGB555(124, 104,  52) },
    /*  6: Bug      */ { BB2_RGB555(192, 232,  92), BB2_RGB555(148, 196,  40), BB2_RGB555( 94, 134,  18) },
    /*  7: Ghost    */ { BB2_RGB555(156, 136, 224), BB2_RGB555(108,  88, 180), BB2_RGB555( 62,  48, 120) },
    /*  8: Steel    */ { BB2_RGB555(172, 204, 220), BB2_RGB555(122, 160, 178), BB2_RGB555( 72, 104, 122) },
    /*  9: Fire     */ { BB2_RGB555(255, 148,  92), BB2_RGB555(242,  96,  40), BB2_RGB555(174,  48,  16) },
    /* 10: Water    */ { BB2_RGB555(112, 192, 255), BB2_RGB555( 54, 148, 240), BB2_RGB555( 26,  94, 176) },
    /* 11: Grass    */ { BB2_RGB555(132, 228, 132), BB2_RGB555( 76, 190,  76), BB2_RGB555( 40, 126,  42) },
    /* 12: Electric */ { BB2_RGB555(255, 230,  96), BB2_RGB555(246, 198,  28), BB2_RGB555(182, 130,  10) },
    /* 13: Psychic  */ { BB2_RGB555(255, 140, 186), BB2_RGB555(244,  86, 142), BB2_RGB555(174,  42,  92) },
    /* 14: Ice      */ { BB2_RGB555(150, 238, 250), BB2_RGB555( 84, 210, 228), BB2_RGB555( 40, 146, 168) },
    /* 15: Dragon   */ { BB2_RGB555(142, 152, 252), BB2_RGB555( 90, 100, 228), BB2_RGB555( 48,  54, 162) },
    /* 16: Dark     */ { BB2_RGB555(132, 120, 162), BB2_RGB555( 84,  74, 108), BB2_RGB555( 44,  38,  64) },
    /* 17: Fairy    */ { BB2_RGB555(255, 184, 224), BB2_RGB555(242, 136, 198), BB2_RGB555(176,  76, 136) },
};

// Packed 5x5 Pokemon HOME-style white emblems (2 bits per pixel: 0='.', 1='W', 2='a', 3='d')
#define P0 0u
#define PW 1u
#define Pa 2u
#define Pd 3u
#define E5(a,b,c,d,e) ((uint16_t)((a) | ((b) << 2) | ((c) << 4) | ((d) << 6) | ((e) << 8)))

static const uint16_t kTypeEmblems5[18][5] = {
    /*  0: Normal   */ { E5(P0,PW,PW,PW,P0), E5(PW,P0,P0,P0,PW), E5(PW,P0,PW,P0,PW), E5(PW,P0,P0,P0,PW), E5(P0,PW,PW,PW,P0) },
    /*  1: Fighting */ { E5(P0,PW,Pd,PW,P0), E5(PW,PW,Pd,PW,PW), E5(PW,P0,PW,PW,PW), E5(P0,PW,PW,PW,PW), E5(P0,P0,PW,PW,P0) },
    /*  2: Flying   */ { E5(P0,P0,PW,PW,PW), E5(P0,PW,PW,Pd,P0), E5(PW,PW,PW,PW,PW), E5(P0,PW,PW,Pd,P0), E5(P0,P0,Pa,P0,P0) },
    /*  3: Poison   */ { E5(P0,PW,PW,PW,P0), E5(PW,PW,PW,PW,PW), E5(PW,Pd,PW,Pd,PW), E5(P0,PW,PW,PW,P0), E5(P0,P0,PW,P0,P0) },
    /*  4: Ground   */ { E5(P0,P0,PW,P0,P0), E5(P0,PW,PW,Pd,P0), E5(PW,PW,Pd,PW,PW), E5(PW,PW,PW,PW,PW), E5(P0,PW,PW,PW,P0) },
    /*  5: Rock     */ { E5(P0,PW,PW,PW,P0), E5(PW,PW,PW,Pd,PW), E5(PW,PW,Pd,PW,PW), E5(P0,Pd,PW,P0,PW), E5(P0,P0,P0,PW,P0) },
    /*  6: Bug      */ { E5(PW,P0,P0,P0,PW), E5(P0,PW,PW,PW,P0), E5(PW,PW,Pd,PW,PW), E5(PW,PW,Pd,PW,PW), E5(P0,PW,PW,PW,P0) },
    /*  7: Ghost    */ { E5(P0,PW,PW,PW,P0), E5(PW,PW,PW,PW,PW), E5(PW,Pd,PW,Pd,PW), E5(PW,PW,PW,PW,PW), E5(PW,P0,PW,P0,PW) },
    /*  8: Steel    */ { E5(P0,PW,PW,PW,P0), E5(PW,PW,P0,PW,PW), E5(PW,P0,P0,P0,PW), E5(PW,PW,P0,PW,PW), E5(P0,PW,PW,PW,P0) },
    /*  9: Fire     */ { E5(P0,P0,PW,P0,P0), E5(P0,PW,PW,PW,P0), E5(PW,PW,P0,PW,PW), E5(PW,PW,PW,PW,PW), E5(P0,PW,PW,PW,P0) },
    /* 10: Water    */ { E5(P0,P0,PW,P0,P0), E5(P0,PW,PW,PW,P0), E5(PW,PW,PW,PW,PW), E5(PW,PW,P0,PW,PW), E5(P0,PW,PW,PW,P0) },
    /* 11: Grass    */ { E5(P0,P0,PW,PW,PW), E5(P0,PW,PW,PW,PW), E5(PW,PW,P0,PW,PW), E5(PW,P0,PW,PW,P0), E5(PW,P0,P0,P0,P0) },
    /* 12: Electric */ { E5(P0,PW,PW,PW,P0), E5(PW,PW,PW,PW,P0), E5(P0,P0,PW,PW,P0), E5(P0,PW,PW,P0,P0), E5(P0,PW,P0,P0,P0) },
    /* 13: Psychic  */ { E5(P0,Pa,PW,Pa,P0), E5(PW,P0,PW,P0,PW), E5(PW,PW,Pd,PW,PW), E5(PW,P0,PW,P0,PW), E5(P0,Pa,PW,Pa,P0) },
    /* 14: Ice      */ { E5(P0,P0,PW,P0,P0), E5(PW,P0,PW,P0,PW), E5(P0,PW,Pd,PW,P0), E5(PW,P0,PW,P0,PW), E5(P0,P0,PW,P0,P0) },
    /* 15: Dragon   */ { E5(PW,PW,P0,PW,P0), E5(PW,PW,PW,PW,P0), E5(P0,Pa,PW,PW,P0), E5(PW,PW,PW,PW,P0), E5(P0,PW,PW,P0,P0) },
    /* 16: Dark     */ { E5(P0,Pa,PW,PW,P0), E5(PW,PW,PW,Pa,P0), E5(PW,PW,P0,P0,P0), E5(PW,PW,PW,Pa,P0), E5(P0,Pa,PW,PW,P0) },
    /* 17: Fairy    */ { E5(P0,P0,PW,P0,P0), E5(P0,PW,PW,PW,P0), E5(PW,PW,PW,PW,PW), E5(P0,PW,PW,PW,P0), E5(P0,P0,PW,P0,P0) },
};

static inline uint8_t emblem_apply(uint32_t t, int ex, int ey, uint8_t curCol, uint8_t shadeCol) {
    if (ex >= 0 && ex < 5 && ey >= 0 && ey < 5) {
        uint32_t px = (kTypeEmblems5[t][ey] >> (ex * 2)) & 3u;
        if (px == PW) return 2u;
        if (px == Pa) return 3u;
        if (px == Pd) return shadeCol;
    }
    return curCol;
}

static void tile_set_px4(uint8_t tileBuf[256], int x, int y, uint8_t color) {
    if (x < 0 || x >= 16 || y < 0 || y >= 16) {
        return;
    }
    int tileOff = (y >= 8 ? 0x80 : 0x00) + (x >= 8 ? 0x20 : 0x00);
    int byteOff = tileOff + (y & 7) * 4 + ((x & 7) >> 1);
    if (x & 1) {
        tileBuf[byteOff] = (uint8_t)((tileBuf[byteOff] & 0x0Fu) | ((color & 0x0Fu) << 4));
    } else {
        tileBuf[byteOff] = (uint8_t)((tileBuf[byteOff] & 0xF0u) | (color & 0x0Fu));
    }
}

static void build_slash_type_icon_tiles(uint8_t tileBuf[256], uint32_t t1, uint32_t t2, uint8_t colorBase) {
    mem_zero(tileBuf, 256u);
    if (t1 > 17u) {
        return;
    }
    int isDual = (t2 <= 17u && t2 != t1);
    uint8_t main1  = (uint8_t)(colorBase + 1u);
    uint8_t shade1 = (uint8_t)(colorBase + 2u);
    uint8_t main2  = (uint8_t)(colorBase + 4u);
    uint8_t shade2 = (uint8_t)(colorBase + 5u);

    for (int y = 0; y < 9; y++) {
        for (int x = 0; x < 9; x++) {
            int dx = (x < 8 - x) ? x : (8 - x);
            int dy = (y < 8 - y) ? y : (8 - y);
            if (dx + dy <= 1) {
                continue;
            }
            if (dx == 0 || dy == 0 || (dx == 1 && dy == 1)) {
                tile_set_px4(tileBuf, x, y, 1u);
                continue;
            }
            uint8_t col;
            if (!isDual) {
                col = (y >= 7) ? shade1 : main1;
                col = emblem_apply(t1, x - 2, y - 2, col, shade1);
            } else {
                int diag = x + y - 8;
                if (diag == 0) {
                    col = 1u;
                } else if (diag < 0) {
                    col = emblem_apply(t1, x - 1, y - 1, main1, shade1);
                } else {
                    col = (y >= 7) ? shade2 : main2;
                    col = emblem_apply(t2, x - 3, y - 3, col, shade2);
                }
            }
            tile_set_px4(tileBuf, x, y, col);
        }
    }
}

static void type_overlay_upload_pals(void) {
    Bb2TypeIconOverlay* s = S_OVERLAY;
    if (s->pltt_res == 0u) {
        return;
    }
    NnsPaletteData palData;
    palData.fmt          = 0u;
    palData.bExtendedPlt = 0u;
    palData.szByte       = sizeof(s->palBuf);
    palData.pRawData     = (void*)s->palBuf;
    B2_CLACT_ReplacePlttData(s->pltt_res, &palData, 3u);

    void* pf = (void*)B2_OV168_GetPaletteFade();
    if (pf != (void*)0) {
        uint32_t vramAddr = B2_CLACT_GetPlttVramAddr(s->pltt_res, 0u);
        B2_PaletteFade_LoadFromVRAM(pf, 2u /* MAIN_OBJ */, vramAddr >> 1, sizeof(s->palBuf));
    }
}

static void type_overlay_free_slot(int vp) {
    Bb2TypeIconOverlay* s = S_OVERLAY;
    if (s->actors[vp] != (void*)0) {
        B2_CLACT_ActorDelete(s->actors[vp]);
        s->actors[vp] = (void*)0;
    }
    if (s->char_res[vp] != 0u) {
        B2_CLACT_FreeChars(s->char_res[vp]);
        s->char_res[vp] = 0u;
    }
    s->types[vp][0] = 0xFFu;
    s->types[vp][1] = 0xFFu;
    s->built[vp]    = 0u;
}

static void type_overlay_free(void) {
    Bb2TypeIconOverlay* s = S_OVERLAY;
    if (s->gauge == (void*)0) {
        return;
    }
    for (int vp = 0; vp < 8; vp++) {
        type_overlay_free_slot(vp);
    }
    if (s->unit != (void*)0) {
        B2_CLACT_UnitDelete(s->unit);
        s->unit = (void*)0;
    }
    if (s->cell_anim_res != 0u) {
        B2_CLACT_FreeCellAnims(s->cell_anim_res);
        s->cell_anim_res = 0u;
    }
    if (s->pltt_res != 0u) {
        B2_CLACT_FreePltt(s->pltt_res);
        s->pltt_res = 0u;
    }
    s->gauge = (void*)0;
}

extern void ai_reset_revealed_moves(void);

__attribute__((used))
void c_hook_battle_info_gauge_exit(void* gauge) {
    ai_reset_revealed_moves();
    type_overlay_free();
    mem_zero(S_OVERLAY->nameLeftX, sizeof(S_OVERLAY->nameLeftX));
    S_OVERLAY->targetMove = 0u;
    *B2_COL_VIEW_CORE_PTR = (void*)0;
    B2_AL4_BattleViewGauge_Exit(gauge);
}

__attribute__((used))
void c_hook_battle_info_gauge_update(void* gauge) {
    B2_AL4_BattleViewGauge_Main(gauge);

    void* vc = *B2_COL_VIEW_CORE_PTR;
    if (gauge == (void*)0 || !battle_info_enabled() || vc == (void*)0 ||
        ((*(const uint32_t*)((const uint8_t*)gauge + 0x460u)) & 0x03000000u) != 0u) {
        type_overlay_free();
        return;
    }

    Bb2TypeIconOverlay* s = S_OVERLAY;
    uint32_t heapId = *(const uint16_t*)((const uint8_t*)gauge + 0x468u);
    int palDirty = 0;

    if (s->gauge != gauge) {
        type_overlay_free();
        void* arc = B2_GFL_ArcCreateHandle(B2_AppMenu_GetUINarcIdx(), heapId | 0x8000u);
        if (arc == (void*)0) {
            return;
        }
        mem_zero(s->palBuf, sizeof(s->palBuf));
        for (int p = 0; p < 3; p++) {
            s->palBuf[p * 16 + 0] = 0x0000u;
            s->palBuf[p * 16 + 1] = BB2_RGB555(20, 22, 30);
            s->palBuf[p * 16 + 2] = BB2_RGB555(255, 255, 255);
            s->palBuf[p * 16 + 3] = BB2_RGB555(224, 232, 244);
        }
        // Rows 13..15 (0x1A0..0x1FF) are unused in normal battles (rows 10..12 at
        // 0x140..0x180 are used by BattleViewCellActor move effect actors; row 13
        // is Pokestar Studios film mode only, which studioMode == 0 excludes).
        s->pltt_res = B2_CLACT_LoadPlttRange(
            arc, B2_AppMenu_GetTypePlttFile(), 0u, 0x1A0u, 0u, 3u, heapId);
        type_overlay_upload_pals();
        s->cell_anim_res = B2_CLACT_LoadCellAnims(
            arc, B2_AppMenu_GetTypeCellFile(1u), B2_AppMenu_GetTypeAnimFile(1u), heapId);
        B2_GFL_ArcFreeHandle(arc);
        s->unit = B2_CLACT_UnitCreate(8u, 0u, heapId);
        s->gauge = gauge;
        for (int i = 0; i < 8; i++) {
            s->types[i][0] = 0xFFu;
            s->types[i][1] = 0xFFu;
        }
    }

    int isWild = (B2_OV168_GetBattleType() == 0u);

    for (int vp = 0; vp < 8; vp++) {
        const uint8_t* entry = (const uint8_t*)gauge + 0x40u + (uint32_t)vp * 0x84u;
        void* nameActor = *(void* const*)entry;
        uint32_t flags = *(const uint32_t*)(entry + 0x70u);

        if (nameActor == (void*)0 || (flags & 0x20000008u) != 0x20000008u) {
            if (s->built[vp]) {
                type_overlay_free_slot(vp);
            }
            continue;
        }

        void* mon = B2_OV167_ViewCore_GetMon(vc, (uint32_t)vp);
        uint8_t curT0 = 18u, curT1 = 18u;
        if (mon != (void*)0) {
            void* srcPkm = *(void* const*)mon;
            if (srcPkm != (void*)0) {
                uint32_t sp = *(const uint16_t*)((const uint8_t*)mon + 0x0Cu);
                uint32_t fm = B2_PokePara_GetParam_BI(srcPkm, 0x6Fu, 0u);
                if (fm > 0u) {
                    c_dex_register_mega_seen(sp, fm, B2_PokePara_IsShiny_BI(srcPkm));
                }
            }
            uint32_t tp = B2_OV167_GetPokeType(mon);
            uint32_t t0 = (tp >> 8) & 0xFFu;
            uint32_t t1 = tp & 0xFFu;
            if (t0 == t1) {
                t1 = 18u;
            }
            if (t0 > 17u) {
                t0 = t1;
                t1 = 18u;
            }
            curT0 = (uint8_t)(t0 <= 17u ? t0 : 18u);
            curT1 = (uint8_t)(t1 <= 17u ? t1 : 18u);
        }

        int subSlot = (vp >= 6) ? (vp - 6) : vp;
        int palIdx  = subSlot >> 1;
        uint8_t colorBase = (uint8_t)((subSlot & 1) ? 10u : 4u);

        if (!s->built[vp] || s->types[vp][0] != curT0 || s->types[vp][1] != curT1) {
            if (s->built[vp]) {
                type_overlay_free_slot(vp);
            }
            s->built[vp]    = 1u;
            s->types[vp][0] = curT0;
            s->types[vp][1] = curT1;

            if (curT0 <= 17u) {
                uint32_t t0 = curT0;
                uint32_t t1 = (curT1 <= 17u) ? curT1 : t0;
                uint16_t* slotPal = &s->palBuf[palIdx * 16 + colorBase];
                slotPal[0] = kTypeTriplets[t0][0];
                slotPal[1] = kTypeTriplets[t0][1];
                slotPal[2] = kTypeTriplets[t0][2];
                slotPal[3] = kTypeTriplets[t1][0];
                slotPal[4] = kTypeTriplets[t1][1];
                slotPal[5] = kTypeTriplets[t1][2];
                palDirty = 1;

                uint8_t tileBuf[256];
                build_slash_type_icon_tiles(tileBuf, curT0, curT1, colorBase);

                uint32_t ch = B2_CLACT_AllocChars(256u, 0u, heapId);
                B2_CLACT_WriteCharData(ch, tileBuf, 256u, 0u, 0u);
                s->char_res[vp] = ch;

                CellActorSetup setup = { 0, 0, 0u, 0u, 1u };
                void* actor = B2_CLACT_ActorCreate(
                    s->unit, ch, s->pltt_res, s->cell_anim_res, &setup, 0u, heapId);
                s->actors[vp] = actor;
                if (actor != (void*)0) {
                    B2_CLACT_SetPalette(actor, (uint32_t)palIdx, 1u);
                }
            }
        }

        if (s->actors[vp] != (void*)0) {
            uint32_t visible = B2_CLACT_IsVisible(nameActor);
            int isFoe  = (*(const uint32_t*)(entry + 0x44u) != 0u);
            int caught = (isFoe && isWild && (*(const uint8_t*)(entry + 0x6Fu) != 0u));
            int nameLeftX = (s->nameLeftX[vp] != 0) ? (int)s->nameLeftX[vp]
                                                    : (isFoe ? -40 : -48);
            int iconLeftOff = caught ? -47 : (nameLeftX - 11);

            CellActorPos pos;
            B2_CLACT_GetPos(nameActor, &pos, 0u);
            pos.x = (int16_t)(pos.x + iconLeftOff + 16);
            pos.y = (int16_t)(pos.y - 1);

            B2_CLACT_SetVisible(s->actors[vp], visible);
            B2_CLACT_SetPos(s->actors[vp], &pos, 0u);
        }
    }

    if (palDirty) {
        type_overlay_upload_pals();
    }
}

// ============================================================================
// Caught Wild Foe [Ball] [Type] Name Layout (OV 168 @ 0x021F0F82)
// ============================================================================

__attribute__((used))
void c_hook_gauge_draw_name(void* bmp, int32_t xText, void* str, void* font,
                            void* gauge, void* entry, int32_t yText) {
    int isFoe = (*(const uint32_t*)((const uint8_t*)entry + 0x44u) != 0u);
    int caughtWild = (isFoe && B2_OV168_GetBattleType() == 0u &&
                      *(const uint8_t*)((const uint8_t*)entry + 0x6Fu) != 0u);

    if (caughtWild && battle_info_enabled()) {
        int32_t nameW = (int32_t)B2_FontGetBlockWidth(str, font, 0u);
        xText = 12;
        if (xText + nameW > 64) {
            xText = 64 - nameW;
            if (xText < 10) {
                xText = 10;
            }
        }
    }

    uint32_t diff = (uint32_t)((const uint8_t*)entry - ((const uint8_t*)gauge + 0x40u));
    uint32_t slotIdx = 0u;
    while (diff >= 0x84u && slotIdx < 8u) {
        diff -= 0x84u;
        slotIdx++;
    }
    if (diff == 0u && slotIdx < 8u) {
        S_OVERLAY->nameLeftX[slotIdx] = (int8_t)((isFoe ? -48 : -56) + xText);
    }

    B2_TextRendererDrawToBitmap(bmp, xText, yText, str, font);
}

// ============================================================================
// Move Name Right-Clamping (OV 168 @ 0x021EDAB6)
// ============================================================================

__attribute__((used))
void c_hook_print_move_name(void* bmp, int32_t x, int32_t y, void* str, void* font) {
    if (battle_info_enabled()) {
        int32_t w = (int32_t)B2_FontGetBlockWidth(str, font, 0u);
        int32_t tileLeft = (x < 128) ? 14 : 142;
        int32_t maxRight = (x < 128) ? 87 : 215;
        if (x + w > maxRight) {
            x = maxRight - w;
            if (x < tileLeft) {
                x = tileLeft;
            }
        }
    }
    B2_TextRendererDrawToBitmap(bmp, x, y, str, font);
}

// ============================================================================
// Polished Rounded Gen 5 Move Effectiveness Pills (OV 168 @ 0x021EAD84)
// ============================================================================

static const uint16_t kEffPalSlots11To15[5] = {
    BB2_RGB555( 22,  26,  36), // 11: dark border & shadow
    BB2_RGB555( 32, 168,  96), // 12: emerald 2x fill
    BB2_RGB555(208,  52,  68), // 13: coral-crimson 1/2 fill
    BB2_RGB555( 84,  92, 108), // 14: slate 0x fill
    BB2_RGB555(226, 166,  24), // 15: radiant gold 4x fill
};

enum {
    EFF_G_UP = 0, EFF_G_DN, EFF_G_NO, EFF_G_X,
    EFF_G_0, EFF_G_1, EFF_G_2, EFF_G_4, EFF_G_SLASH,
    EFF_G_COUNT,
};

static const uint8_t kEffGlyphRows[EFF_G_COUNT][5] = {
    { 0x00, 0x04, 0x0E, 0x1F, 0x00 }, // up triangle (w=5)
    { 0x00, 0x1F, 0x0E, 0x04, 0x00 }, // down triangle (w=5)
    { 0x11, 0x0A, 0x04, 0x0A, 0x11 }, // X cross (w=5)
    { 0x00, 0x05, 0x02, 0x05, 0x00 }, // 'x' (w=3)
    { 0x06, 0x09, 0x09, 0x09, 0x06 }, // '0' (w=4)
    { 0x02, 0x06, 0x02, 0x02, 0x07 }, // '1' (w=3)
    { 0x0E, 0x01, 0x06, 0x08, 0x0F }, // '2' (w=4)
    { 0x09, 0x09, 0x0F, 0x01, 0x01 }, // '4' (w=4)
    { 0x01, 0x01, 0x02, 0x04, 0x04 }, // '/' (w=3)
};
static const uint8_t kEffGlyphW[EFF_G_COUNT] = { 5, 5, 5, 3, 4, 3, 4, 4, 3 };

static void eff_draw_glyph(void* bmp, int x, int y, uint8_t g, uint8_t color) {
    uint8_t w = kEffGlyphW[g];
    for (int row = 0; row < 5; row++) {
        uint8_t bits = kEffGlyphRows[g][row];
        for (int col = 0; col < (int)w; col++) {
            if ((bits >> (w - 1u - (uint8_t)col)) & 1u) {
                B2_GFL_BitmapFillArea(bmp, (uint32_t)(x + col), (uint32_t)(y + row), 1u, 1u, color);
            }
        }
    }
}

static void eff_draw_capsule(void* bmp, int x0, int y0, int w, int h,
                             uint8_t fillCol, uint8_t hiCol, uint8_t shadeCol,
                             const uint8_t* tokens, int tokenCount) {
    const uint8_t borderCol = 11u;
    for (int y = 0; y < h; y++) {
        int dy = (y < h - 1 - y) ? y : (h - 1 - y);
        int cut = (dy == 0) ? 2 : (dy == 1 ? 1 : 0);
        if (h <= 8 && dy == 1) {
            cut = 0;
        }
        int lx = x0 + cut;
        int rx = x0 + w - 1 - cut;
        if (lx > rx) {
            continue;
        }
        if (y == 0 || y == h - 1) {
            B2_GFL_BitmapFillArea(bmp, (uint32_t)lx, (uint32_t)(y0 + y), (uint32_t)(rx - lx + 1), 1u, borderCol);
        } else {
            uint8_t body = (y == 1) ? hiCol : ((y == h - 2) ? shadeCol : fillCol);
            B2_GFL_BitmapFillArea(bmp, (uint32_t)lx, (uint32_t)(y0 + y), 1u, 1u, borderCol);
            B2_GFL_BitmapFillArea(bmp, (uint32_t)rx, (uint32_t)(y0 + y), 1u, 1u, borderCol);
            if (dy == 1 && cut == 1) {
                B2_GFL_BitmapFillArea(bmp, (uint32_t)(lx + 1), (uint32_t)(y0 + y), 1u, 1u, borderCol);
                B2_GFL_BitmapFillArea(bmp, (uint32_t)(rx - 1), (uint32_t)(y0 + y), 1u, 1u, borderCol);
                if (rx - lx - 3 > 0) {
                    B2_GFL_BitmapFillArea(bmp, (uint32_t)(lx + 2), (uint32_t)(y0 + y), (uint32_t)(rx - lx - 3), 1u, body);
                }
            } else if (rx - lx - 1 > 0) {
                B2_GFL_BitmapFillArea(bmp, (uint32_t)(lx + 1), (uint32_t)(y0 + y), (uint32_t)(rx - lx - 1), 1u, body);
            }
        }
    }

    int totalW = 0;
    for (int i = 0; i < tokenCount; i++) {
        totalW += kEffGlyphW[tokens[i]];
        if (i + 1 < tokenCount) {
            totalW += 1;
        }
    }
    int curX = x0 + ((w - totalW) >> 1);
    int curY = y0 + ((h - 5) >> 1);

    int tx = curX;
    for (int i = 0; i < tokenCount; i++) {
        eff_draw_glyph(bmp, tx, curY + 1, tokens[i], borderCol);
        tx += kEffGlyphW[tokens[i]] + 1;
    }
    tx = curX;
    for (int i = 0; i < tokenCount; i++) {
        eff_draw_glyph(bmp, tx, curY, tokens[i], 1u);
        tx += kEffGlyphW[tokens[i]] + 1;
    }
}

static void eff_load_palette(void) {
    void* pf = (void*)B2_OV168_GetPaletteFade();
    if (pf != (void*)0) {
        B2_PaletteFade_WriteData(pf, kEffPalSlots11To15, 1u /* SUB_BG */,
                                 0xD0u + 11u, sizeof(kEffPalSlots11To15));
    }
}

extern int ai_is_sound_or_bulletproof_blocked(uint32_t moveId, uint32_t abil);

__attribute__((noinline))
static uint32_t eff_single_type(uint32_t moveType, uint16_t moveId, uint32_t defType,
                                uint32_t aab, uint32_t defItem) {
    if (moveId == 573u /* Freeze-Dry */ && defType == 10u /* Water */) return 4u;
    if (moveId == 614u /* Thousand Arrows */ && defType == 2u /* Flying */) return 3u;
    if (moveType == 4u /* Ground */ && defType == 2u /* Flying */ && defItem == 278u /* Iron Ball */) return 3u;
    if ((aab == 113u /* Scrappy */ || aab == 299u /* Mind's Eye */) &&
        (moveType == 0u || moveType == 1u) && defType == 7u /* Ghost */) {
        return 3u;
    }
    uint32_t e = B2_OV167_GetTypeEff(moveType, defType);
    if (e == 0u && defItem == 543u /* Ring Target */) return 3u;
    return e;
}

__attribute__((noinline))
static uint32_t eff_apply_immunity(const void* work, void* mon, uint16_t moveId, uint32_t moveType, uint32_t eff) {
    /* Packed (type << 10) | abilityId -> 2 bytes each (24 B total) */
    static const uint16_t kAbImm[12] = {
        ( 4u << 10) |  26u, /* Levitate */
        ( 4u << 10) | 297u, /* Earth Eater */
        ( 4u << 10) | ABIL_EELEVATE, /* Eelevate (Mega Eelektross) */
        ( 9u << 10) |  18u, /* Flash Fire */
        ( 9u << 10) | 273u, /* Well-Baked Body */
        (10u << 10) |  11u, /* Water Absorb */
        (10u << 10) |  87u, /* Dry Skin */
        (10u << 10) | 114u, /* Storm Drain */
        (11u << 10) | 157u, /* Sap Sipper */
        (12u << 10) |  10u, /* Volt Absorb */
        (12u << 10) |  31u, /* Lightningrod */
        (12u << 10) |  78u, /* Motor Drive */
    };
    uint32_t s = *(const uint32_t*)((const uint8_t*)work + 0x68u);
    void* atk = (s != 0xFFFFFFFFu)
        ? *(void* const*)((const uint8_t*)work + 0x330u + ((s >> 17) & 0xCu))
        : (void*)0;
    if (atk == (void*)0) atk = *(void* const*)0x02211FA8u;
    uint32_t aab = (atk != (void*)0) ? B2_OV167_GetBattleMonStat(atk, 0x11u) : 0u;
    uint32_t defItem = B2_OV167_GetHeldItem(mon);

    /* Recompute authoritative per-type effectiveness when special move/item/ability rules apply */
    if (moveId == 573u /* Freeze-Dry */ || moveId == 614u /* Thousand Arrows */ ||
        moveId == 560u /* Flying Press */ || defItem == 543u /* Ring Target */ ||
        defItem == 278u /* Iron Ball */ || aab == 113u || aab == 299u) {
        uint32_t tp = B2_OV167_GetPokeType(mon);
        uint32_t t1 = B2_OV167_PokeType_Get1(tp);
        uint32_t t2 = B2_OV167_PokeType_Get2(tp);
        uint32_t e1 = eff_single_type(moveType, moveId, t1, aab, defItem);
        uint32_t e2 = B2_OV167_PokeType_IsMono(tp) ? 3u : eff_single_type(moveType, moveId, t2, aab, defItem);
        eff = B2_OV167_GetTypeEffMult(e1, e2);
        if (moveId == 560u /* Flying Press: Fighting + Flying */ && eff > 0u) {
            uint32_t f1 = eff_single_type(2u, 0u, t1, aab, defItem);
            uint32_t f2 = B2_OV167_PokeType_IsMono(tp) ? 3u : eff_single_type(2u, 0u, t2, aab, defItem);
            eff = B2_OV167_GetTypeEffMult(eff, B2_OV167_GetTypeEffMult(f1, f2));
        }
    }
    if (eff == 0u) return 0u;
    if (moveType == 4u && moveId != 614u && defItem == 541u /* Air Balloon */) return 0u;
    if (aab == 104u || aab == 163u || aab == 164u) return eff;
    uint32_t ab = B2_OV167_GetBattleMonStat(mon, 0x11u);
    if (ab == 25u /* Wonder Guard */) return (eff >= 4u) ? eff : 0u;
    if (ai_is_sound_or_bulletproof_blocked(moveId, ab)) return 0u;
    /* Iron Ball & Thousand Arrows ground Levitate/Eelevate targets */
    if (moveType == 4u && (defItem == 278u || moveId == 614u) && (ab == 26u || ab == ABIL_EELEVATE)) return eff;
    uint16_t key = (uint16_t)((moveType << 10) | ab);
    for (uint32_t i = 0u; i < 12u; i++) {
        if (kAbImm[i] == key) return 0u;
    }
    return eff;
}

static int eff_resolve_pill(uint32_t eff, const uint8_t** outToks, int* outTokCount,
                            uint8_t* outFill, uint8_t* outHi, uint8_t* outShade, int* outW) {
    static const uint8_t kTImmune[3]  = { EFF_G_NO, EFF_G_0, EFF_G_X };
    static const uint8_t kTQuarter[4] = { EFF_G_DN, EFF_G_1, EFF_G_SLASH, EFF_G_4 };
    static const uint8_t kTHalf[4]    = { EFF_G_DN, EFF_G_1, EFF_G_SLASH, EFF_G_2 };
    static const uint8_t kTDouble[3]  = { EFF_G_UP, EFF_G_2, EFF_G_X };
    static const uint8_t kTQuad[3]    = { EFF_G_UP, EFF_G_4, EFF_G_X };

    switch (eff) {
    case 0u:
        *outFill = 14u; *outHi = 2u;  *outShade = 11u;
        *outToks = kTImmune;  *outTokCount = 3; *outW = 22;
        return 1;
    case 1u:
        *outFill = 8u;  *outHi = 13u; *outShade = 11u;
        *outToks = kTQuarter; *outTokCount = 4; *outW = 25;
        return 1;
    case 2u:
        *outFill = 13u; *outHi = 7u;  *outShade = 8u;
        *outToks = kTHalf;    *outTokCount = 4; *outW = 25;
        return 1;
    case 4u:
        *outFill = 12u; *outHi = 9u;  *outShade = 10u;
        *outToks = kTDouble;  *outTokCount = 3; *outW = 22;
        return 1;
    case 5u:
        *outFill = 15u; *outHi = 3u;  *outShade = 4u;
        *outToks = kTQuad;    *outTokCount = 3; *outW = 22;
        return 1;
    default:
        return 0;
    }
}

__attribute__((used))
void c_hook_battle_info_draw_move_tiles(void* input, const uint16_t* moves) {
    B2_OV168_DrawMoveTiles(input, moves);

    void* vc = *B2_COL_VIEW_CORE_PTR;
    if (!battle_info_enabled() || vc == (void*)0 || input == (void*)0 || moves == (void*)0) {
        return;
    }

    uint32_t battleRule = *(const uint32_t*)((const uint8_t*)input + 0x50u);
    void* bmp = *(void* const*)((const uint8_t*)input + 0x2B0u);
    if (bmp == (void*)0) {
        return;
    }

    eff_load_palette();

    int targetCount = 1;
    uint32_t startViewPos = 1u;
    int pillH = 10;
    int yOff[3] = { 10, 0, 0 };

    if (battleRule == 1u /* DOUBLE */) {
        targetCount = 2;
        startViewPos = 3u;
        pillH = 9;
        yOff[0] = 6;
        yOff[1] = 16;
    } else if (battleRule == 2u /* TRIPLE */) {
        targetCount = 3;
        startViewPos = 3u;
        pillH = 8;
        yOff[0] = 4;
        yOff[1] = 13;
        yOff[2] = 22;
    } else if (battleRule == 3u /* ROTATION: front active foe = BTL_VPOS_FAR_2 */) {
        startViewPos = 3u;
    }

    for (int m = 0; m < 4; m++) {
        uint16_t move = moves[m];
        if (move == 0u || B2_PML_MoveGetParam(move, 2u /* CATEGORY */) == 0u) {
            continue;
        }
        uint32_t moveType = B2_AL4_GetMoveType(move, input);
        int xRight = (m & 1) ? 242 : 114;
        int yBase  = (m >= 2) ? 48 : 0;

        for (int t = 0; t < targetCount; t++) {
            void* foe = B2_OV167_ViewCore_GetMon(vc, startViewPos + (uint32_t)t * 2u);
            if (foe == (void*)0 || B2_OV167_IsFainted(foe) != 0u) {
                continue;
            }
            uint32_t eff = eff_apply_immunity(input, foe, move, moveType, B2_OV167_GetTypePairEff(moveType, B2_OV167_GetPokeType(foe)));

            const uint8_t* toks;
            int tokCount, pillW;
            uint8_t fillC, hiC, shC;
            if (!eff_resolve_pill(eff, &toks, &tokCount, &fillC, &hiC, &shC, &pillW)) {
                continue;
            }

            eff_draw_capsule(bmp, xRight - pillW, yBase + yOff[t], pillW, pillH,
                             fillC, hiC, shC, toks, tokCount);
        }
    }
}

// ============================================================================
// Target-Select Effectiveness Pills (Doubles & Triples: OV 167 + OV 168)
// ============================================================================

__attribute__((used))
void c_hook_battle_info_start_target_select(void* lowerScreen, void* procMon, void* actionParam) {
    uint16_t mv = 0u;
    if (actionParam != (void*)0) {
        uint32_t raw = *(const uint32_t*)actionParam;
        mv = (uint16_t)((raw << 9) >> 16);
    }
    S_OVERLAY->targetMove = mv;
    B2_OV167_StartTargetSelect(lowerScreen, procMon, actionParam);
}

static int target_slot_pill(void* work, const void* targetParam, int slot,
                            const uint8_t** outToks, int* outTokCount,
                            uint8_t* outFill, uint8_t* outHi, uint8_t* outShade, int* outW) {
    void* vc = *B2_COL_VIEW_CORE_PTR;
    uint16_t mv = S_OVERLAY->targetMove;
    if (work == (void*)0 || targetParam == (void*)0 || !battle_info_enabled() ||
        vc == (void*)0 || mv == 0u) {
        return 0;
    }
    uint32_t battleRule = *(const uint32_t*)((const uint8_t*)work + 0x50u);
    int count = (battleRule == 2u /* TRIPLE */) ? 6 : 4;
    if (slot < 0 || slot >= count) {
        return 0;
    }
    if (B2_PML_MoveGetParam(mv, 2u /* CATEGORY */) == 0u) {
        return 0;
    }
    const uint8_t* slotPtr = (const uint8_t*)targetParam + (uint32_t)slot * 12u;
    int16_t hp = *(const int16_t*)(slotPtr + 4u);
    uint8_t selectable = (uint8_t)((slotPtr[0] >> 2) & 1u);
    if (hp == 0 || selectable == 0u) {
        return 0;
    }
    void* targetMon = B2_OV167_ViewCore_GetMon(vc, (uint32_t)(slot + 2));
    if (targetMon == (void*)0 || B2_OV167_IsFainted(targetMon) != 0u) {
        return 0;
    }
    uint32_t moveType = B2_AL4_GetMoveType(mv, work);
    uint32_t eff = eff_apply_immunity(work, targetMon, mv, moveType, B2_OV167_GetTypePairEff(moveType, B2_OV167_GetPokeType(targetMon)));
    return eff_resolve_pill(eff, outToks, outTokCount, outFill, outHi, outShade, outW);
}

__attribute__((used))
void c_hook_print_target_name(void* bmp, int32_t x, int32_t y, void* str, void* font,
                              void* work, int32_t slot, const void* param) {
    const uint8_t* toks;
    int tokCount, pillW;
    uint8_t fillC, hiC, shC;
    if ((slot & 1) == 0 &&
        target_slot_pill(work, param, slot, &toks, &tokCount, &fillC, &hiC, &shC, &pillW)) {
        y -= 4;
    }
    B2_TextRendererDrawToBitmap(bmp, x, y, str, font);
}

__attribute__((used))
void c_hook_battle_info_draw_target_panels(void* work, void* task, void* targetParam) {
    static const uint8_t kTargetCenterX[2][6] = {
        { 64u, 192u, 192u,  64u,   0u,  0u },
        { 48u, 208u, 128u, 128u, 208u, 48u },
    };

    B2_OV168_DrawTargetPanels(work, task, targetParam);

    void* vc = *B2_COL_VIEW_CORE_PTR;
    uint16_t mv = S_OVERLAY->targetMove;
    if (work == (void*)0 || targetParam == (void*)0 || !battle_info_enabled() ||
        vc == (void*)0 || mv == 0u) {
        return;
    }
    if (B2_PML_MoveGetParam(mv, 2u /* CATEGORY */) == 0u) {
        return;
    }
    void* bmp = *(void* const*)((const uint8_t*)work + 0x2B0u);
    if (bmp == (void*)0) {
        return;
    }

    eff_load_palette();

    uint32_t battleRule = *(const uint32_t*)((const uint8_t*)work + 0x50u);
    int triple = (battleRule == 2u /* TRIPLE */) ? 1 : 0;
    int count  = triple ? 6 : 4;

    for (int i = 0; i < count; i++) {
        const uint8_t* toks;
        int tokCount, pillW;
        uint8_t fillC, hiC, shC;
        if (!target_slot_pill(work, targetParam, i, &toks, &tokCount, &fillC, &hiC, &shC, &pillW)) {
            continue;
        }
        int isFoe = (i & 1);
        int pillH = (triple || !isFoe) ? 9 : 10;
        int x0    = (int)kTargetCenterX[triple][i] - (pillW >> 1);
        int y0    = isFoe ? 35 : 78;
        eff_draw_capsule(bmp, x0, y0, pillW, pillH, fillC, hiC, shC, toks, tokCount);
    }
}
