// Layer 1 Vol. I — Battle Info HUD Redesign (Backported from 3DS Port)
//
// Upgrades Boundless Collection r29.1's Battle Info (OV 168 + AL[6]) with:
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
//   4. Preserves Collection r29.1's Battle Bag Poke Ball Catch % overlay
//      and Options Menu BATTLE INFO toggle bit (Config::padding2 bit 12).

#include "bw2_addrs.h"
#include "battle_ai_policy.h"
#include "gym_field_rules.h"

extern uint8_t  nds_gym_field_rule_for_mainmod(void* mainMod);
extern uint32_t nds_gym_field_eval_ratio(void* mainMod, void* atk, void* def,
                                         uint16_t moveId, uint8_t moveType);

#define ABIL_EELEVATE 312u

#define BB2_RGB555(r, g, b) \
    ((uint16_t)((((uint32_t)(r) >> 3) & 31u) | \
                ((((uint32_t)(g) >> 3) & 31u) << 5) | \
                ((((uint32_t)(b) >> 3) & 31u) << 10)))

// Verified BW2 USA v1.1.0 ARM9 / OV 167 / OV 168 / AL[4] / AL[6] addresses
typedef void     (*fn_void_2ptr_c)(void*, const void*);
typedef void     (*fn_void_u32_cptr_u32)(uint32_t, const void*, uint32_t);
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

#define B2_Col_GetFlags               B2_Collection_GetOptionFlags

BW2_THUMB(B2_AL4_BattleViewGauge_Main, fn_void_ptr);
BW2_THUMB(B2_AL4_BattleViewGauge_Exit, fn_void_ptr);
BW2_THUMB(B2_AL4_GetMoveType, fn_get_move_type);

extern void*    B2_OV167_ViewCore_GetMon_FN(void*, uint32_t);
extern uint32_t B2_GetPokeType_FN(void*);
extern int32_t  B2_GetBattleMonStat_FN(void*, uint32_t);
extern uint32_t B2_GetBattleMonHeldItem_FN(void*);
extern uint32_t B2_IsFainted_FN(void*);
extern uint32_t B2_GetTypeEffectiveness_FN(uint32_t, uint32_t);
extern uint32_t B2_GetTypeEffectivenessMult_FN(uint32_t, uint32_t);
extern uint32_t B2_PokeTypePair_GetType1_FN(uint32_t);
extern uint32_t B2_PokeTypePair_GetType2_FN(uint32_t);
extern uint32_t B2_PokeTypePair_IsMonotype_FN(uint32_t);
extern uint32_t B2_PML_MoveGetFlag_FN(uint32_t, uint32_t);
extern uint32_t B2_PML_MoveGetParam_FN(uint32_t, uint32_t);
extern void     B2_GFL_BitmapFillArea_FN(void*, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
extern void     B2_PaletteFade_WriteData_FN(void*, const void*, uint32_t, uint32_t, uint32_t);
extern uint32_t B2_OV168_GetPaletteFade_FN(void);
extern uint32_t B2_OV168_GetBattleType_FN(void);
extern uint32_t B2_PokePara_GetParam_BI_FN(void*, uint32_t, uint32_t);
extern uint32_t B2_PokePara_IsShiny_BI_FN(void*);
extern void     B2_TextRendererDrawToBitmap_FN(void*, int32_t, int32_t, void*, void*);
extern uint32_t B2_FontGetBlockWidth_FN(void*, void*, uint32_t);
extern void     B2_PaletteFade_LoadFromVRAM_FN(void*, uint32_t, uint32_t, uint32_t);
extern uint32_t B2_CLACT_AllocChars_FN(uint32_t, uint32_t, uint32_t);
extern void     B2_CLACT_FreeChars_FN(uint32_t);
extern void     B2_CLACT_WriteCharData_FN(uint32_t, const void*, uint32_t, uint32_t, uint32_t);
extern uint32_t B2_CLACT_LoadPlttRange_FN(void*, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
extern void     B2_CLACT_FreePltt_FN(uint32_t);
extern void     B2_CLACT_ReplacePlttData_FN(uint32_t, const void*, uint32_t);
extern uint32_t B2_CLACT_GetPlttVramAddr_FN(uint32_t, uint32_t);
extern uint32_t B2_CLACT_LoadCellAnims_FN(void*, uint32_t, uint32_t, uint32_t);
extern void     B2_CLACT_FreeCellAnims_FN(uint32_t);

#define B2_OV167_ViewCore_GetMon      B2_OV167_ViewCore_GetMon_FN
#define B2_OV167_GetPokeType          B2_GetPokeType_FN
#define B2_OV167_GetBattleMonStat     B2_GetBattleMonStat_FN
#define B2_OV167_GetHeldItem          B2_GetBattleMonHeldItem_FN
#define B2_OV167_IsFainted            B2_IsFainted_FN
#define B2_OV167_GetTypeEff           B2_GetTypeEffectiveness_FN
BW2_THUMB(B2_OV167_GetTypePairEff, fn_u32_2u32);
#define B2_OV167_GetTypeEffMult       B2_GetTypeEffectivenessMult_FN
#define B2_OV167_PokeType_Get1        B2_PokeTypePair_GetType1_FN
#define B2_OV167_PokeType_Get2        B2_PokeTypePair_GetType2_FN
#define B2_OV167_PokeType_IsMono      B2_PokeTypePair_IsMonotype_FN
BW2_THUMB(B2_OV167_StartTargetSelect, fn_void_3ptr);
#define B2_PokePara_GetParam_BI       B2_PokePara_GetParam_BI_FN
#define B2_PokePara_IsShiny_BI        B2_PokePara_IsShiny_BI_FN

extern void c_dex_register_mega_seen(uint32_t species, uint32_t form, uint32_t isShiny);

#define B2_OV168_GetPaletteFade       B2_OV168_GetPaletteFade_FN
#define B2_OV168_GetBattleType        B2_OV168_GetBattleType_FN
BW2_THUMB(B2_OV168_DrawMoveTiles, fn_void_2ptr_c);
BW2_THUMB(B2_OV168_DrawTargetPanels, fn_void_3ptr);

#define B2_PML_MoveGetParam           B2_PML_MoveGetParam_FN
#define B2_TextRendererDrawToBitmap   B2_TextRendererDrawToBitmap_FN
#define B2_FontGetBlockWidth          B2_FontGetBlockWidth_FN
#define B2_PaletteFade_WriteData      B2_PaletteFade_WriteData_FN
#define B2_PaletteFade_LoadFromVRAM   B2_PaletteFade_LoadFromVRAM_FN
BW2_THUMB(B2_AppMenu_GetUINarcIdx, fn_u32_void);
BW2_THUMB(B2_AppMenu_GetTypePlttFile, fn_u32_void);
BW2_THUMB(B2_AppMenu_GetTypeCellFile, fn_u32_u32);
BW2_THUMB(B2_AppMenu_GetTypeAnimFile, fn_u32_u32);
#define B2_GFL_BitmapFillArea         B2_GFL_BitmapFillArea_FN
BW2_THUMB(B2_GFL_ArcCreateHandle, fn_ptr_2u32);
BW2_THUMB(B2_GFL_ArcFreeHandle, fn_void_ptr);
#define B2_CLACT_AllocChars           B2_CLACT_AllocChars_FN
#define B2_CLACT_FreeChars            B2_CLACT_FreeChars_FN
#define B2_CLACT_WriteCharData        B2_CLACT_WriteCharData_FN
#define B2_CLACT_LoadPlttRange        B2_CLACT_LoadPlttRange_FN
#define B2_CLACT_FreePltt             B2_CLACT_FreePltt_FN
#define B2_CLACT_ReplacePlttData      B2_CLACT_ReplacePlttData_FN
#define B2_CLACT_GetPlttVramAddr      B2_CLACT_GetPlttVramAddr_FN
#define B2_CLACT_LoadCellAnims        B2_CLACT_LoadCellAnims_FN
#define B2_CLACT_FreeCellAnims        B2_CLACT_FreeCellAnims_FN
BW2_THUMB(B2_CLACT_UnitCreate, fn_ptr_3u32);
BW2_THUMB(B2_CLACT_UnitDelete, fn_void_ptr);
BW2_THUMB(B2_CLACT_ActorCreate, fn_actor_create);
BW2_THUMB(B2_CLACT_ActorDelete, fn_void_ptr);
BW2_THUMB(B2_CLACT_SetVisible, fn_void_ptr_u32);
BW2_THUMB(B2_CLACT_IsVisible, fn_u32_ptr);
BW2_THUMB(B2_CLACT_SetPos, fn_void_ptr_ptr_u32);
BW2_THUMB(B2_CLACT_GetPos, fn_void_ptr_ptr_u32);
BW2_THUMB(B2_CLACT_SetPalette, fn_void_ptr_2u32);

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

// Stored directly in Collection r29.1's freed Battle Info BSS (0x0223635C..0x022364F8,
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

#define S_OVERLAY ((Bb2TypeIconOverlay*)B2_COL_BATTLE_INFO_BSS)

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

__attribute__((noinline))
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

__attribute__((noinline))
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

static void qt_clear_hud(void);

extern void ai_reset_revealed_moves(void);

__attribute__((used))
void c_hook_battle_info_gauge_exit(void* gauge) {
    ai_reset_revealed_moves();
    qt_clear_hud();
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

        /* Replacing a battler clears mon.visible (bit 29) before nameActor slides in;
         * only require mon.shown (bit 3) and mirror nameActor's own visibility below. */
        if (nameActor == (void*)0 || (flags & 0x00000008u) == 0u) {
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

                // Allocate in Main RAM (not ARM9 DTCM stack) because B2_CLACT_WriteCharData
                // uploads tiles via GX_LoadOBJ (DMA3), which cannot read from DTCM.
                uint8_t* tileBuf = (uint8_t*)B2_GFL_HeapAllocate(heapId | 0x8000u, 256u, 0u, "ti", 1u);
                if (tileBuf != (uint8_t*)0) {
                    build_slash_type_icon_tiles(tileBuf, curT0, curT1, colorBase);

                    uint32_t ch = B2_CLACT_AllocChars(256u, 0u, heapId);
                    B2_CLACT_WriteCharData(ch, tileBuf, 256u, 0u, 0u);
                    B2_GFL_HeapFree(tileBuf);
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
        void* vc = *B2_COL_VIEW_CORE_PTR;
        if (vc != (void*)0 && gfr_rule_is_damage(nds_gym_field_rule_for_mainmod(*(void* const*)vc))) {
            maxRight -= 10;
        }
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
    BB2_RGB555( 24,  24,  24), // 11: dark border & shadow (exact match to native status bar RGB 24,24,24)
    BB2_RGB555( 32, 168,  96), // 12: emerald 2x fill
    BB2_RGB555(208,  52,  68), // 13: coral-crimson 1/2 fill
    BB2_RGB555( 84,  92, 108), // 14: slate 0x fill
    BB2_RGB555(226, 166,  24), // 15: radiant gold 4x fill
};

enum {
    EFF_G_UP = 0, EFF_G_DN, EFF_G_NO, EFF_G_X,
    EFF_G_0, EFF_G_1, EFF_G_2, EFF_G_3, EFF_G_4, EFF_G_5, EFF_G_6, EFF_G_7, EFF_G_8, EFF_G_9,
    EFF_G_SLASH, EFF_G_PCT, EFF_G_BALL,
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
    { 0x0E, 0x01, 0x06, 0x01, 0x0E }, // '3' (w=4)
    { 0x09, 0x09, 0x0F, 0x01, 0x01 }, // '4' (w=4)
    { 0x0F, 0x08, 0x0E, 0x01, 0x0E }, // '5' (w=4)
    { 0x06, 0x08, 0x0E, 0x09, 0x06 }, // '6' (w=4)
    { 0x0F, 0x01, 0x02, 0x04, 0x04 }, // '7' (w=4)
    { 0x06, 0x09, 0x06, 0x09, 0x06 }, // '8' (w=4)
    { 0x06, 0x09, 0x07, 0x01, 0x06 }, // '9' (w=4)
    { 0x01, 0x01, 0x02, 0x04, 0x04 }, // '/' (w=3)
    { 0x19, 0x1A, 0x04, 0x0B, 0x13 }, // '%' (w=5)
    { 0x0E, 0x1F, 0x1B, 0x1F, 0x0E }, // Poke Ball emblem (w=5)
};
static const uint8_t kEffGlyphW[EFF_G_COUNT] = {
    5, 5, 5, 3,
    4, 3, 4, 4, 4, 4, 4, 4, 4, 4,
    3, 5, 5,
};

__attribute__((noinline))
static void bi_fill_row(void* bmp, int x, int y, int w, uint8_t color) {
    B2_GFL_BitmapFillArea(bmp, (uint32_t)x, (uint32_t)y, (uint32_t)w, 1u, color);
}

__attribute__((noinline))
static void eff_draw_glyph(void* bmp, int x, int y, uint8_t g, uint8_t color) {
    uint8_t w = kEffGlyphW[g];
    for (int row = 0; row < 5; row++) {
        uint8_t bits = kEffGlyphRows[g][row];
        for (int col = 0; col < (int)w; col++) {
            if ((bits >> (w - 1u - (uint8_t)col)) & 1u) {
                bi_fill_row(bmp, x + col, y + row, 1, color);
            }
        }
    }
}

__attribute__((noinline))
static void eff_draw_capsule_ex(void* bmp, int x0, int y0, int w, int h,
                                uint8_t borderCol, uint8_t textCol,
                                uint8_t fillCol, uint8_t hiCol, uint8_t shadeCol,
                                const uint8_t* tokens, int tokenCount) {
    for (int y = 0; y < h; y++) {
        int dy = (y < h - 1 - y) ? y : (h - 1 - y);
        int cut = (dy == 0) ? 2 : ((dy == 1 && h > 8) ? 1 : 0);
        int rowW = w - cut * 2;
        if (rowW <= 0) continue;
        bi_fill_row(bmp, x0 + cut, y0 + y, rowW, borderCol);
        if (y > 0 && y < h - 1) {
            int pad = (dy == 1 && cut == 1) ? 2 : 1;
            int innerW = rowW - pad * 2;
            if (innerW > 0) {
                uint8_t body = (y == 1) ? hiCol : ((y == h - 2) ? shadeCol : fillCol);
                bi_fill_row(bmp, x0 + cut + pad, y0 + y, innerW, body);
            }
        }
    }

    int totalW = 0;
    for (int i = 0; i < tokenCount; i++) {
        totalW += kEffGlyphW[tokens[i]];
        if (i + 1 < tokenCount) totalW += (tokens[i] == EFF_G_BALL) ? 2 : 1;
    }
    int curX = x0 + ((w - totalW) >> 1);
    int curY = y0 + ((h - 5) >> 1);
    for (int pass = 0; pass < 2; pass++) {
        int tx = curX;
        uint8_t col = pass ? textCol : borderCol;
        int ty = pass ? curY : (curY + 1);
        for (int i = 0; i < tokenCount; i++) {
            eff_draw_glyph(bmp, tx, ty, tokens[i], col);
            tx += kEffGlyphW[tokens[i]] + ((tokens[i] == EFF_G_BALL) ? 2 : 1);
        }
    }
}

__attribute__((noinline))
static void eff_draw_capsule(void* bmp, int x0, int y0, int w, int h,
                             uint8_t fillCol, uint8_t hiCol, uint8_t shadeCol,
                             const uint8_t* tokens, int tokenCount) {
    eff_draw_capsule_ex(bmp, x0, y0, w, h, 11u, 1u, fillCol, hiCol, shadeCol, tokens, tokenCount);
}

static void eff_load_palette(void) {
    void* pf = (void*)B2_OV168_GetPaletteFade();
    if (pf != (void*)0) {
        B2_PaletteFade_WriteData(pf, kEffPalSlots11To15, 1u /* SUB_BG */,
                                 0xD0u + 11u, sizeof(kEffPalSlots11To15));
    }
}

/* Display-only immunity checks, independent of enemy decision making. */
static int hud_move_is_blocked(uint32_t move, uint32_t ability) {
    if (ability == 43u) /* Soundproof: native sound flag */
        return B2_PML_MoveGetFlag_FN(move, 8u) != 0;
    if (ability == 171u) { /* Bulletproof */
        switch (move) {
            case 121: case 140: case 188: case 190: case 247: case 301:
            case 311: case 331: case 350: case 360: case 396: case 402:
            case 411: case 412: case 426: case 439: case 443: case 486:
            case 491: case 545: case 676: return 1;
        }
    }
    if (ability == 274u) { /* Wind Rider */
        switch (move) {
            case 16: case 18: case 59: case 177: case 196: case 239:
            case 257: case 314: case 318: case 366: case 403: case 466:
            case 542: case 572: case 584: return 1;
        }
    }
    return 0;
}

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
    /* Gravity has the same grounding effect as Iron Ball for Ground hits. */
    if (moveType == 4u && bai_gravity()) defItem = 278u;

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
    if (bai_balloon_blocks(moveType, moveId, defItem)) return 0u;
    if (aab == 104u || aab == 163u || aab == 164u) return eff;
    uint32_t ab = B2_OV167_GetBattleMonStat(mon, 0x11u);
    if (ab == 25u /* Wonder Guard */) return (eff >= 4u) ? eff : 0u;
    if (hud_move_is_blocked(moveId, ab)) return 0u;
    /* Iron Ball & Thousand Arrows ground Levitate/Eelevate targets */
    if (moveType == 4u && (defItem == 278u || moveId == 614u) && (ab == 26u || ab == ABIL_EELEVATE)) return eff;
    uint16_t key = (uint16_t)((moveType << 10) | ab);
    for (uint32_t i = 0u; i < 12u; i++) {
        if (kAbImm[i] == key) return 0u;
    }
    return eff;
}

typedef struct {
    uint8_t fill, hi, shade, w, count;
    uint8_t toks[4];
} EffPill;

static const EffPill* eff_resolve_pill(uint32_t eff) {
    static const EffPill kPills[6] = {
        /* 0: 0x   */ { 14u,  2u, 11u, 22u, 3u, { EFF_G_NO, EFF_G_0, EFF_G_X, 0u } },
        /* 1: 1/4  */ {  8u, 13u, 11u, 25u, 4u, { EFF_G_DN, EFF_G_1, EFF_G_SLASH, EFF_G_4 } },
        /* 2: 1/2  */ { 13u,  7u,  8u, 25u, 4u, { EFF_G_DN, EFF_G_1, EFF_G_SLASH, EFF_G_2 } },
        /* 3: 1x   */ {  0u,  0u,  0u,  0u, 0u, { 0u, 0u, 0u, 0u } },
        /* 4: 2x   */ { 12u,  9u, 10u, 22u, 3u, { EFF_G_UP, EFF_G_2, EFF_G_X, 0u } },
        /* 5: 4x   */ { 15u,  3u,  4u, 22u, 3u, { EFF_G_UP, EFF_G_4, EFF_G_X, 0u } },
    };
    return (eff <= 5u && kPills[eff].count != 0u) ? &kPills[eff] : (const EffPill*)0;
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
        void* mainMod = *(void* const*)vc;
        uint32_t sSlot = *(const uint32_t*)((const uint8_t*)input + 0x68u);
        void* atk = (sSlot != 0xFFFFFFFFu)
            ? *(void* const*)((const uint8_t*)input + 0x330u + ((sSlot >> 17) & 0xCu))
            : (void*)0;
        if (atk == (void*)0) atk = *(void* const*)0x02211FA8u;

        for (int t = 0; t < targetCount; t++) {
            void* foe = B2_OV167_ViewCore_GetMon(vc, startViewPos + (uint32_t)t * 2u);
            if (foe == (void*)0 || B2_OV167_IsFainted(foe) != 0u) {
                continue;
            }
            uint32_t eff = eff_apply_immunity(input, foe, move, moveType, B2_OV167_GetTypePairEff(moveType, B2_OV167_GetPokeType(foe)));

            int effRight = xRight;
            const EffPill* p = eff_resolve_pill(eff);
            if (p != (const EffPill*)0) {
                eff_draw_capsule(bmp, xRight - (int)p->w, yBase + yOff[t], (int)p->w, pillH,
                                 p->fill, p->hi, p->shade, p->toks, (int)p->count);
                effRight = xRight - (int)p->w - 1;
            }
            if (eff > 0u) {
                uint32_t gfr = nds_gym_field_eval_ratio(mainMod, atk, foe, move, (uint8_t)moveType);
                if (gfr != GFR_RATIO_ONE) {
                    static const uint8_t kFldUp[1] = { EFF_G_UP };
                    static const uint8_t kFldDn[1] = { EFF_G_DN };
                    int fw = 9;
                    int fx = effRight - fw;
                    int fy = yBase + yOff[t];
                    if (gfr > GFR_RATIO_ONE) {
                        eff_draw_capsule(bmp, fx, fy, fw, pillH, 15u, 3u, 4u, kFldUp, 1);
                    } else {
                        eff_draw_capsule(bmp, fx, fy, fw, pillH, 13u, 7u, 8u, kFldDn, 1);
                    }
                }
            }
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

__attribute__((noinline))
static const EffPill* target_slot_pill(void* work, const void* targetParam, int slot) {
    void* vc = *B2_COL_VIEW_CORE_PTR;
    uint16_t mv = S_OVERLAY->targetMove;
    if (work == (void*)0 || targetParam == (void*)0 || !battle_info_enabled() ||
        vc == (void*)0 || mv == 0u) {
        return (const EffPill*)0;
    }
    uint32_t battleRule = *(const uint32_t*)((const uint8_t*)work + 0x50u);
    int count = (battleRule == 2u /* TRIPLE */) ? 6 : 4;
    if (slot < 0 || slot >= count) {
        return (const EffPill*)0;
    }
    if (B2_PML_MoveGetParam(mv, 2u /* CATEGORY */) == 0u) {
        return (const EffPill*)0;
    }
    const uint8_t* slotPtr = (const uint8_t*)targetParam + (uint32_t)slot * 12u;
    int16_t hp = *(const int16_t*)(slotPtr + 4u);
    uint8_t selectable = (uint8_t)((slotPtr[0] >> 2) & 1u);
    if (hp == 0 || selectable == 0u) {
        return (const EffPill*)0;
    }
    void* targetMon = B2_OV167_ViewCore_GetMon(vc, (uint32_t)(slot + 2));
    if (targetMon == (void*)0 || B2_OV167_IsFainted(targetMon) != 0u) {
        return (const EffPill*)0;
    }
    uint32_t moveType = B2_AL4_GetMoveType(mv, work);
    uint32_t eff = eff_apply_immunity(work, targetMon, mv, moveType, B2_OV167_GetTypePairEff(moveType, B2_OV167_GetPokeType(targetMon)));
    return eff_resolve_pill(eff);
}

__attribute__((used))
void c_hook_print_target_name(void* bmp, int32_t x, int32_t y, void* str, void* font,
                              void* work, int32_t slot, const void* param) {
    if ((slot & 1) == 0 && target_slot_pill(work, param, slot) != (const EffPill*)0) {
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
        const EffPill* p = target_slot_pill(work, targetParam, i);
        if (p == (const EffPill*)0) {
            continue;
        }
        int isFoe = (i & 1);
        int pillH = (triple || !isFoe) ? 9 : 10;
        int x0    = (int)kTargetCenterX[triple][i] - ((int)p->w >> 1);
        int y0    = isFoe ? 35 : 78;
        eff_draw_capsule(bmp, x0, y0, (int)p->w, pillH, p->fill, p->hi, p->shade, p->toks, (int)p->count);
    }
}

// ============================================================================
// Native Gen 5 Battle Bag Capture % Pills (OV 286 List Cards + Detail Screen)
// Replaces Collection r27's crude 3x5 monochrome white text with color-coded
// 3-tone Gen 5 rounded capsule pills using unused Sub BG Palette 12 slots 3..14:
//   - 100%    : Cyan-Teal (Guaranteed)
//   - 70..99% : Emerald Green (High)
//   - 35..69% : Warm Amber-Gold (Medium)
//   - 0..34%  : Crimson Red (Low)
// ============================================================================

typedef uint32_t (*fn_u32_3ptr_u32)(void*, void*, void*, uint32_t);
typedef uint32_t (*fn_u32_ptr_u32_ptr)(void*, uint32_t, void*);
typedef uint32_t (*fn_u32_3u32)(uint32_t, uint32_t, uint32_t);
typedef void*    (*fn_ptr_ptr)(void*);
typedef void     (*fn_ov286_draw_qty)(void*, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

BW2_THUMB(B2_OV167_GetCompetitor, fn_u32_ptr);
BW2_THUMB(B2_OV167_GetDexCaughtCount, fn_u32_ptr);
BW2_THUMB(B2_OV167_EnumSideMons, fn_u32_ptr_u32_ptr);
BW2_THUMB(B2_OV167_GetMonById, fn_ptr_ptr_u32);
BW2_THUMB(B2_OV167_CheckMainFlag, fn_u32_ptr_u32);
BW2_THUMB(B2_OV167_GetDarkGrassRate, fn_u32_ptr);
BW2_THUMB(B2_OV167_CalcBallRate, fn_u32_3ptr_u32);
BW2_THUMB(B2_OV167_GetSpecies, fn_u32_ptr);
BW2_THUMB(B2_OV167_GetStatus, fn_u32_ptr);
BW2_THUMB(B2_PML_PersonalGetParam, fn_u32_3u32);
BW2_THUMB(B2_PassPower_ApplyCapture, fn_u32_u32);
BW2_THUMB(B2_FX_Div, fn_u32_2u32);
BW2_THUMB(B2_FX_Sqrt, fn_u32_u32);
#define B2_ARM_UDiv_BI                ((fn_u32_2u32)0x0208D868u)
BW2_THUMB(B2_BmpWindow_GetBitmap_BI, fn_ptr_ptr);
BW2_THUMB(B2_OV286_DrawItemQty_Orig, fn_ov286_draw_qty);

typedef uint64_t (*fn_col_lmul)(uint64_t, uint64_t);
BW2_THUMB(B2_COL_LMUL, fn_col_lmul);

// Exact ((uint64_t)a * b + roundAdd) >> shift reusing Collection r29.1's __aeabi_lmul (zero libgcc!)
__attribute__((noinline))
static uint32_t u32_mul_shr(uint32_t a, uint32_t b, uint32_t roundAdd, uint32_t shift) {
    uint64_t p = B2_COL_LMUL((uint64_t)a, (uint64_t)b) + (uint64_t)roundAdd;
    return ((uint32_t)(p >> 32) << (32u - shift)) | ((uint32_t)p >> shift);
}

__attribute__((noinline))
static uint32_t u32_mul_q12(uint32_t a, uint32_t b) {
    return u32_mul_shr(a, b, 0x800u, 12u);
}

// Exact Gen 5 capture + critical-capture probability (0..100), or -1 if unavailable.
int32_t bb2_calc_catch_pct(uint16_t itemId) {
    void* vc = *B2_COL_VIEW_CORE_PTR;
    if (vc == (void*)0 || itemId == 0u) return -1;
    void* mainMod = *(void**)vc;
    if (mainMod == (void*)0) return -1;
    if (B2_OV167_GetCompetitor(mainMod) != 0u) return -1;

    void* f8 = *(void**)((uint8_t*)mainMod + 8u);
    if (f8 == (void*)0) return -1;
    void* srvFlow = *(void**)((uint8_t*)f8 + 0x44u);
    if (srvFlow == (void*)0) return -1;

    uint8_t ids[6];
    uint32_t cnt = B2_OV167_EnumSideMons(mainMod, 0x600u, ids);
    if (cnt == 0u || cnt > 6u) return -1;

    void* mon = (void*)0;
    uint32_t alive = 0u;
    void* monTbl = *(void**)((uint8_t*)srvFlow + 8u);
    for (uint32_t i = 0u; i < cnt; ++i) {
        void* m = B2_OV167_GetMonById(monTbl, ids[i]);
        if (m != (void*)0 && B2_OV167_IsFainted(m) == 0u) {
            mon = m;
            alive++;
        }
    }
    if (alive != 1u || mon == (void*)0) return -1;
    if (itemId == 1u /* Master Ball */) return 100;

    uint32_t maxHp = B2_OV167_GetBattleMonStat(mon, 0xEu);
    uint32_t curHp = B2_OV167_GetBattleMonStat(mon, 0xDu);
    if (maxHp == 0u) return -1;
    uint32_t hpTerm = 3u * maxHp;
    if (2u * curHp >= hpTerm) return 0;

    uint32_t a = (hpTerm - 2u * curHp) << 12;
    if (B2_OV167_CheckMainFlag(mainMod, 0x20u)) {
        a = u32_mul_q12(a, B2_OV167_GetDarkGrassRate(srvFlow));
    }
    uint32_t species = B2_OV167_GetSpecies(mon);
    uint32_t form    = B2_OV167_GetBattleMonStat(mon, 0x13u);
    uint32_t cRate   = B2_PML_PersonalGetParam(species, form, 8u) & 0xFFFFu;
    a *= cRate;

    uint32_t ballRate = B2_OV167_CalcBallRate(srvFlow, mon, mon, itemId);
    a = u32_mul_q12(a, ballRate);
    a = B2_ARM_UDiv_BI(a, hpTerm);

    uint32_t st = B2_OV167_GetStatus(mon);
    if (st == 2u || st == 3u) {
        a = u32_mul_q12(a, 0x2800u); // 2.5x Sleep / Freeze
    } else if (st == 1u || st == 4u || st == 5u) {
        a = u32_mul_q12(a, 0x1800u); // 1.5x Paralyze / Poison / Burn
    }

    int32_t aSigned = (int32_t)B2_PassPower_ApplyCapture(a);
    if (aSigned >= 0x000FF000) return 100;
    if (aSigned <= 0) return 0;
    uint32_t au = (uint32_t)aSigned;

    // Exact Gen 5 3-shake probability b (0..65536)
    uint32_t b = B2_FX_Div(0x000FF000u, au);
    b = B2_FX_Sqrt(b);
    b = B2_FX_Sqrt(b);
    b = B2_FX_Div(0x10000000u, b);
    uint32_t shake = b >> 12;
    if (shake > 0x10000u) shake = 0x10000u;

    // Exact Gen 5 Critical Capture probability (0..255 out of 256)
    static const uint16_t kCritTh[5] = { 30u, 150u, 300u, 450u, 600u };
    uint32_t caught = B2_OV167_GetDexCaughtCount(mainMod);
    uint32_t cmult = 0u;
    for (uint32_t i = 0u; i < 5u; ++i) {
        if (caught > kCritTh[i]) cmult += 0x0800u;
    }

    uint32_t crit = 0u;
    if (cmult != 0u) {
        uint32_t cScaled = u32_mul_q12(au, cmult);
        crit = B2_ARM_UDiv_BI(cScaled, 6u) >> 12;
        if (crit > 256u) crit = 256u;
    }

    uint32_t p2 = u32_mul_shr(shake, shake, 0u, 16u);
    uint32_t p3 = u32_mul_shr(p2, shake, 0u, 16u);
    uint32_t pTotal = ((256u - crit) * p3 + crit * shake) >> 8;
    uint32_t pct = (pTotal * 100u + 0x8000u) >> 16;
    if (pct > 100u) pct = 100u;
    return (int32_t)pct;
}

// 4 Gen 5 color-coded tiers packed into unused Sub BG Palette 12 slots 3..14
static const uint16_t kCatchPalSlots3To14[12] = {
    // 3..5: 100% Guaranteed — Gen 5 Cyan-Teal
    BB2_RGB555(118, 240, 232), BB2_RGB555( 26, 178, 176), BB2_RGB555( 14, 114, 118),
    // 6..8: 70..99% High — Gen 5 Emerald Green
    BB2_RGB555(132, 232, 116), BB2_RGB555( 54, 178,  62), BB2_RGB555( 28, 116,  38),
    // 9..11: 35..69% Medium — Gen 5 Warm Amber-Gold
    BB2_RGB555(248, 212,  92), BB2_RGB555(216, 148,  24), BB2_RGB555(148,  92,  12),
    // 12..14: 0..34% Low — Gen 5 Crimson Red
    BB2_RGB555(248, 128, 120), BB2_RGB555(212,  56,  56), BB2_RGB555(136,  28,  32),
};

__attribute__((noinline))
static int catch_build_tokens(int32_t pct, int withBallIcon, uint8_t outToks[5], int padX, int* outW) {
    int n = 0;
    if (withBallIcon) {
        outToks[n++] = EFF_G_BALL;
    }
    if (pct >= 100) {
        outToks[n++] = EFF_G_1;
        outToks[n++] = EFF_G_0;
        outToks[n++] = EFF_G_0;
    } else if (pct >= 10) {
        uint32_t tens = ((uint32_t)pct * 205u) >> 11; // exact floor(pct/10) for 0..99
        uint32_t ones = (uint32_t)pct - tens * 10u;
        outToks[n++] = (uint8_t)(EFF_G_0 + tens);
        outToks[n++] = (uint8_t)(EFF_G_0 + ones);
    } else {
        outToks[n++] = (uint8_t)(EFF_G_0 + (uint32_t)pct);
    }
    outToks[n++] = EFF_G_PCT;
    int w = 0;
    for (int i = 0; i < n; ++i) {
        w += kEffGlyphW[outToks[i]];
        if (i + 1 < n) w += (outToks[i] == EFF_G_BALL) ? 2 : 1;
    }
    *outW = w + padX * 2;
    return n;
}

__attribute__((used))
void c_hook_battle_bag_draw_qty(void* work, uint32_t itemIdx, uint32_t slot, uint32_t winIdx,
                                uint32_t arg4, uint32_t yOff, uint32_t arg6) {
    B2_OV286_DrawItemQty_Orig(work, itemIdx, slot, winIdx, arg4, yOff, arg6);

    if (!battle_info_enabled() || work == (void*)0) return;
    if (*(const uint8_t*)((const uint8_t*)work + 0x533u) != 2u /* POKE BALLS pocket */) return;

    const uint8_t* param = *(const uint8_t* const*)work;
    if (param == (void*)0) return;
    if (*(const uint32_t*)(param + 8u) != 0u) return;   // non-standard bag mode
    if (param[0x29u] == 0u || param[0x28u] != 0u) return; // not wild or catching blocked
    if (itemIdx >= 36u) return;

    uint16_t itemId = *(const uint16_t*)((const uint8_t*)work + 0x270u + itemIdx * 4u);
    if (itemId == 0u) return;

    int32_t pct = bb2_calc_catch_pct(itemId);
    if (pct < 0) return;

    void* pf = *(void* const*)((const uint8_t*)work + 8u);
    if (pf != (void*)0) {
        B2_PaletteFade_WriteData(pf, kCatchPalSlots3To14, 1u /* SUB_BG */,
                                 0xC0u + 3u, sizeof(kCatchPalSlots3To14));
    }

    void* win = *(void* const*)((const uint8_t*)work + 0x28u + winIdx * 8u);
    if (win == (void*)0) return;
    void* bmp = B2_BmpWindow_GetBitmap_BI(win);
    if (bmp == (void*)0) return;

    // 4 Gen 5 tiers: hiC = 3 + tier*3, fillC = hiC + 1, shC = hiC + 2
    uint32_t tier = (pct >= 100) ? 0u : ((pct >= 70) ? 1u : ((pct >= 35) ? 2u : 3u));
    uint8_t hiC   = (uint8_t)(3u + tier * 3u);
    uint8_t fillC = (uint8_t)(hiC + 1u);
    uint8_t shC   = (uint8_t)(hiC + 2u);

    int isDetail = (winIdx == 32u);
    uint8_t toks[5];
    int pillW;
    int n = catch_build_tokens(pct, isDetail, toks, isDetail ? 4 : 3, &pillW);
    int pillH = 11;
    int xRight = isDetail ? 78 : 47;
    int y0     = isDetail ? 2  : 6;

    eff_draw_capsule_ex(bmp, xRight - pillW, y0, pillW, pillH,
                        1u /* native shadow border */, 15u /* native white text */,
                        fillC, hiC, shC, toks, n);
}

// ============================================================================
// Quick Throw Last Used Poké Ball (OV 167 + OV 168 + ARM9 Infowin)
// - Persists last-thrown Poké Ball itemId in EventWork 0x5016 across turns/saves.
// - Falls back to first owned Poké Ball in Bag pocket 0 if unset or out of stock.
// - Enforces all vanilla wild-capture checks + Collection r27 Nuzlocke catch lock.
// - Natively replaces unused IR/ONLINE/WIRELESS tiles inside ARM9 Infowin
//   (a/0/4/9 unused tiles 0x60..0x7F, native palette & exact 0x1F metallic border,
//   zero BMPWINs or overlays!) with "[X] <BALL> xNN XX%" centered between the
//   clock and battery, and restores Infowin natively when leaving the Root Menu.
// ============================================================================

typedef struct {
    uint16_t item;
    uint16_t count;
} QtBagSlot;

typedef uint32_t  (*fn_qt_bag_pocket)(void*, uint32_t, QtBagSlot**, uint32_t*);
typedef uint16_t* (*fn_qt_ev_work)(void*, uint32_t);
typedef uint32_t  (*fn_qt_tp_trg)(uint32_t*, uint32_t*);
typedef void      (*fn_qt_set_item)(void*, uint32_t, uint32_t, uint32_t);
typedef void      (*fn_qt_start_root)(void*, void*, uint32_t, void*);
typedef void*     (*fn_qt_msg_create)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void*     (*fn_qt_msg_load)(void*, uint32_t);
typedef const uint16_t* (*fn_qt_strbuf_ptr)(void*);

#define QT_INFOWIN_GLOBAL_PTR         (*(uint8_t**)0x021417FCu)
#define QT_BGSYS_GLOBAL_PTR           (*(uint8_t**)0x0214190Cu)
BW2_THUMB(QT_BagSave_GetPocketPtr, fn_qt_bag_pocket);
BW2_THUMB(QT_HID_GetPressedKeys, fn_u32_void);
BW2_THUMB(QT_TP_GetPointTrg, fn_qt_tp_trg);
BW2_THUMB(QT_Snd_PlaySE, fn_void_u32);
BW2_THUMB(QT_BG_LoadScreenReq, fn_void_u32);
BW2_THUMB(QT_BmpWindow_MakeTrans, fn_void_ptr);
BW2_THUMB(QT_GFL_StrBufFree, fn_void_ptr);
BW2_THUMB(QT_GFL_StrBufGetPtr, fn_qt_strbuf_ptr);
BW2_THUMB(QT_GFL_MsgDataCreate, fn_qt_msg_create);
BW2_THUMB(QT_GFL_MsgDataDelete, fn_void_ptr);
BW2_THUMB(QT_GFL_MsgDataLoadStrBuf, fn_qt_msg_load);

BW2_THUMB(QT_OV167_GetBag, fn_ptr_ptr_u32);
BW2_THUMB(QT_OV167_GetFoeAliveCount, fn_u32_ptr_u32);
BW2_THUMB(QT_OV167_ItemGetParam, fn_u32_2u32);
BW2_THUMB(QT_OV167_ActionParam_SetItem, fn_qt_set_item);
BW2_THUMB(QT_OV167_CanThrowBallBlocked, fn_u32_ptr);
BW2_THUMB(QT_OV167_ReserveItem, fn_void_ptr_2u32);
BW2_THUMB(QT_OV167_ClearReservedItem, fn_void_ptr_2u32);
BW2_THUMB(QT_OV167_ClientChangeState, fn_void_ptr_u32);
BW2_THUMB(QT_OV167_CloseRootMenu, fn_void_ptr);
BW2_THUMB(QT_OV167_CheckRootMenuResult, fn_u32_ptr);
BW2_THUMB(QT_OV167_CommitBagItem, fn_void_ptr);
BW2_THUMB(QT_Col_StartRootMenu, fn_qt_start_root);
BW2_THUMB(QT_Col_Nuzlocke_CatchBlocked, fn_u32_ptr_u32);

// BB2_WORK_LAST_POKEBALL (0x5016u) defined in bw2_addrs.h
#define QT_STRIP_X0                   9u   /* px 72..199 (16 tiles = 128px centered between clock & battery) */
#define QT_STRIP_W                    16u
#define QT_STRIP_W_PX                 128

typedef struct {
    void*    client;
    uint16_t ballId;
    uint8_t  visible;
} QtState;

static QtState s_qt;
__attribute__((used)) uint8_t g_qt_hide_comm;

__attribute__((noinline))
static uint16_t* qt_infowin_fill_blank(uint8_t* iw) {
    uint8_t* sys = QT_BGSYS_GLOBAL_PTR;
    if (iw == (uint8_t*)0 || sys == (uint8_t*)0) return (uint16_t*)0;
    uint16_t* scr = *(uint16_t**)(sys + (uint32_t)iw[6] * 0x2Cu + 8u);
    if (scr == (uint16_t*)0) return (uint16_t*)0;
    uint16_t base = (uint16_t)((*(const uint32_t*)iw) | ((uint32_t)iw[7] << 12));
    for (uint32_t x = 6u; x < 28u; ++x) {
        scr[x]       = (uint16_t)(base + 0x0Fu);
        scr[32u + x] = (uint16_t)(base + 0x1Fu);
    }
    return scr;
}

__attribute__((noinline))
static void qt_clear_hud(void) {
    int wasVis = (s_qt.visible != 0u || g_qt_hide_comm != 0u);
    s_qt.visible = 0u;
    g_qt_hide_comm = 0u;
    if (wasVis) {
        uint8_t* iw = QT_INFOWIN_GLOBAL_PTR;
        if (iw != (uint8_t*)0) {
            qt_infowin_fill_blank(iw);
            QT_BG_LoadScreenReq(iw[6]);
            *(uint16_t*)(iw + 4u) |= 0x1Cu; // natively redraw IR / ONLINE / WIRELESS on next VBlank
        }
    }
}

static uint16_t* qt_last_ball_ptr(void) {
    return B2_EventWork_GetWorkPtr((void*)0, BB2_WORK_LAST_POKEBALL);
}

static void qt_set_last_ball(uint16_t itemId) {
    if (itemId == 0u || QT_OV167_ItemGetParam(itemId, 0xFu) != 4u) return;
    uint16_t* p = qt_last_ball_ptr();
    if (p != (uint16_t*)0) {
        *p = itemId;
    }
}

static int qt_resolve_ball(void* client, uint16_t* outBallId, uint16_t* outQty) {
    if (client == (void*)0) return 0;
    void* mainMod = *(void**)client;
    void* viewCore = *(void**)((uint8_t*)client + 0x54u);
    if (mainMod == (void*)0 || viewCore == (void*)0) return 0;

    // Wild battle only, items enabled, first selecting mon, catchable, 1 live foe, not semi-invuln, not Nuzlocke-locked
    if (B2_OV167_GetCompetitor(mainMod) != 0u) return 0;
    if (*((const uint8_t*)client + 0x1B2u) != 0u) return 0;
    if (*((const uint8_t*)client + 0x125u) != *((const uint8_t*)client + 0x127u)) return 0;
    if (B2_OV167_CheckMainFlag(mainMod, 0x40u) != 0u) return 0;
    void* vcF8 = *(void**)((uint8_t*)viewCore + 8u);
    if (vcF8 == (void*)0 || QT_OV167_GetFoeAliveCount(vcF8, 1u) != 1u) return 0;
    if (QT_OV167_CanThrowBallBlocked(client) != 0u) return 0;
    if (QT_Col_Nuzlocke_CatchBlocked(mainMod, 0x10000u) != 0u) return 0;

    void* bag = QT_OV167_GetBag(mainMod, 0u);
    if (bag == (void*)0) return 0;

    QtBagSlot* slots = (QtBagSlot*)0;
    uint32_t cap = 0u;
    QT_BagSave_GetPocketPtr(bag, 0u /* ITEMS pocket contains Poke Balls */, &slots, &cap);
    if (slots == (QtBagSlot*)0 || cap == 0u) return 0;

    uint16_t* lp = qt_last_ball_ptr();
    uint16_t want = (lp != (uint16_t*)0) ? *lp : 0u;
    uint16_t firstBall = 0u;
    uint16_t firstQty = 0u;

    for (uint32_t i = 0u; i < cap; ++i) {
        uint16_t id  = slots[i].item;
        uint16_t qty = slots[i].count;
        if (id == 0u || qty == 0u) continue;
        if (QT_OV167_ItemGetParam(id, 0xFu) != 4u) continue;
        if (id == want) {
            *outBallId = id;
            *outQty = qty;
            return 1;
        }
        if (firstBall == 0u) {
            firstBall = id;
            firstQty = qty;
        }
    }
    if (firstBall != 0u) {
        *outBallId = firstBall;
        *outQty = firstQty;
        return 1;
    }
    return 0;
}

__attribute__((used))
void c_hook_quick_throw_on_commit_bag_item(void* viewCore, uint32_t itemId) {
    QT_OV167_CommitBagItem(viewCore);
    if (itemId != 0u && itemId < 0xFFFFu) {
        qt_set_last_ball((uint16_t)itemId);
    }
}

__attribute__((used))
void c_hook_quick_throw_start_root_menu(void* viewCore, void* mon, uint32_t canReturn, void* actionParam, void* client) {
    s_qt.client = client;
    s_qt.visible = 0u;
    QT_Col_StartRootMenu(viewCore, mon, canReturn, actionParam);
}

// Packed 3x5 bitmaps: 0..9 (10), A..Z (26), 'x' (36), '%' (37) -> 38 * 2 = 76 B total
#define M35(r0,r1,r2,r3,r4) ((uint16_t)(((r0)<<12)|((r1)<<9)|((r2)<<6)|((r3)<<3)|(r4)))
static const uint16_t kMiniFont[38] = {
    M35(7,5,5,5,7), M35(2,6,2,2,7), M35(7,1,7,4,7), M35(7,1,7,1,7), M35(5,5,7,1,1), // 0..4
    M35(7,4,7,1,7), M35(7,4,7,5,7), M35(7,1,2,2,2), M35(7,5,7,5,7), M35(7,5,7,1,7), // 5..9
    M35(2,5,7,5,5), M35(6,5,6,5,6), M35(3,4,4,4,3), M35(6,5,5,5,6), M35(7,4,6,4,7), // A..E
    M35(7,4,6,4,4), M35(3,4,5,5,3), M35(5,5,7,5,5), M35(7,2,2,2,7), M35(1,1,1,5,2), // F..J
    M35(5,5,6,5,5), M35(4,4,4,4,7), M35(5,7,7,5,5), M35(6,5,5,5,5), M35(2,5,5,5,2), // K..O
    M35(6,5,6,4,4), M35(2,5,5,7,3), M35(6,5,6,5,5), M35(3,4,2,1,6), M35(7,2,2,2,2), // P..T
    M35(5,5,5,5,2), M35(5,5,5,5,2), M35(5,5,7,7,5), M35(5,5,2,5,5), M35(5,5,2,2,2), // U..Y
    M35(7,1,2,4,7), M35(0,5,2,5,0), M35(5,1,2,4,5),                                 // Z, x, %
};

__attribute__((noinline))
static void qt_tile_px(uint8_t* tiles, int x, int y, uint8_t col) {
    if ((uint32_t)x >= (uint32_t)QT_STRIP_W_PX) return;
    uint32_t ti = ((uint32_t)y >> 3) * QT_STRIP_W + ((uint32_t)x >> 3);
    uint8_t* dst = &tiles[ti * 32u + ((uint32_t)y & 7u) * 4u + (((uint32_t)x & 7u) >> 1)];
    if (x & 1) *dst = (uint8_t)((*dst & 0x0Fu) | (col << 4));
    else       *dst = (uint8_t)((*dst & 0xF0u) | (col & 0x0Fu));
}

__attribute__((noinline))
static void qt_tile_glyph35(uint8_t* tiles, int x, uint8_t gi, uint8_t col) {
    uint16_t bits = kMiniFont[gi];
    for (int r = 0; r < 5; ++r) {
        uint32_t row = (bits >> (12 - r * 3)) & 7u;
        for (int c = 0; c < 3; ++c) {
            if ((row >> (2 - c)) & 1u) qt_tile_px(tiles, x + c, 4 + r, col);
        }
    }
}

__attribute__((noinline))
static int qt_append_dec(uint8_t* dst, int n, uint32_t v) {
    if (v >= 100u) {
        dst[n++] = 1u;
        dst[n++] = 0u;
        dst[n++] = 0u;
    } else if (v >= 10u) {
        uint32_t t = (v * 205u) >> 11;
        dst[n++] = (uint8_t)t;
        dst[n++] = (uint8_t)(v - t * 10u);
    } else {
        dst[n++] = (uint8_t)v;
    }
    return n;
}

__attribute__((used))
void c_hook_quick_throw_draw_root_hud(void* cancelWin, void* work) {
    QT_BmpWindow_MakeTrans(cancelWin);
    qt_clear_hud();
    if (work == (void*)0) return;

    uint16_t ballId = 0u, qty = 0u;
    if (!qt_resolve_ball(s_qt.client, &ballId, &qty)) return;

    uint8_t* iw = QT_INFOWIN_GLOBAL_PTR;
    uint16_t* scr = qt_infowin_fill_blank(iw);
    if (scr == (uint16_t*)0) return;

    // 16x2 native 4bpp tiles matching Infowin 0x0F (top) & 0x1F (bottom + exact metallic bevel!)
    uint32_t tiles32[QT_STRIP_W * 16u];
    uint8_t* tiles = (uint8_t*)tiles32;
    for (uint32_t i = 0u; i < QT_STRIP_W * 16u; ++i) tiles32[i] = 0x11111111u;
    for (uint32_t t = 0u; t < QT_STRIP_W; ++t) {
        uint32_t* bot = &tiles32[(QT_STRIP_W + t) * 8u];
        bot[4] = 0xFFFFFFFFu; // y=12 exact native 0x1F
        bot[5] = 0xEEEEEEEEu; // y=13 exact native 0x1F
        bot[6] = 0x22222222u; // y=14 exact native 0x1F
    }

    // Build single glyph sequence: "<BALL NAME> xNN  XX%" (0xFF = space)
    uint8_t seq[28];
    int n = 0, sp = 1;
    uint32_t heapId = *(const uint16_t*)((const uint8_t*)work + 0x2C4u);
    void* msg = QT_GFL_MsgDataCreate(1u, 2u, 64u, heapId);
    void* nameBuf = (msg != (void*)0) ? QT_GFL_MsgDataLoadStrBuf(msg, ballId) : (void*)0;
    if (nameBuf != (void*)0) {
        const uint16_t* src = QT_GFL_StrBufGetPtr(nameBuf);
        for (int i = 0; src[i] != 0xFFFFu && n < 14; ++i) {
            uint16_t ch = src[i];
            if (ch == (uint16_t)' ') {
                seq[n++] = 0xFFu;
                sp++;
            } else {
                if (ch == 0x00E9u || ch == 0x00C9u) ch = (uint16_t)'E';
                else if (ch >= (uint16_t)'a' && ch <= (uint16_t)'z') ch = (uint16_t)(ch - 32u);
                if (ch >= (uint16_t)'A' && ch <= (uint16_t)'Z') seq[n++] = (uint8_t)(10u + ch - (uint16_t)'A');
            }
        }
        QT_GFL_StrBufFree(nameBuf);
    }
    if (msg != (void*)0) QT_GFL_MsgDataDelete(msg);

    seq[n++] = 0xFFu;
    seq[n++] = 36u; // 'x'
    n = qt_append_dec(seq, n, (qty > 99u) ? 99u : (uint32_t)qty);

    int32_t pct = battle_info_enabled() ? bb2_calc_catch_pct(ballId) : -1;
    int pctStart = n;
    if (pct >= 0) {
        seq[n++] = 0xFFu;
        sp--; // 3px + 2px = 5px (6px visual gap before XX%)
        n = qt_append_dec(seq, n, (uint32_t)pct);
        seq[n++] = 37u; // '%'
    }

    int totalW = 14 + n * 4 - sp; // 9px (X) + 6px gap - 1px trailing + glyphs (spaces=3px, pct gap=5px)
    int curX = (QT_STRIP_W_PX - totalW) >> 1;

    // Native 9x9 round Nintendo DS (X) button (y=2..10, mirrored rows 0..4, crisp 5x5 diagonal dark X)
    static const uint16_t kBtnX[5] = { 0x07Cu, 0x0FEu, 0x1BBu, 0x1D7u, 0x1EFu };
    for (int r = 0; r < 9; ++r) {
        uint16_t fill = kBtnX[(r < 5) ? r : (8 - r)];
        for (int c = 0; c < 9; ++c) {
            if ((fill >> (8 - c)) & 1u) qt_tile_px(tiles, curX + c, 2 + r, 3u);
        }
    }
    curX += 15; // 9px button + 6px breathing room

    // Render entire strip at y=4..8 (4px word spaces, 6px symmetric section gaps)
    for (int i = 0; i < n; ++i) {
        if (i == pctStart) curX += 2;
        if (seq[i] == 0xFFu) curX--;
        else qt_tile_glyph35(tiles, curX, seq[i], (i >= pctStart) ? 4u : 3u);
        curX += 4;
    }

    // Copy 32-bit words directly into Sub BG6 (Infowin) char VRAM at charBase + 0x60 (CPU copy avoids DTCM->DMA!)
    uint32_t charBase = *(const uint32_t*)iw;
    uint32_t charBlk = (*(volatile uint16_t*)0x0400100Cu >> 2) & 0xFu;
    volatile uint32_t* vram = (volatile uint32_t*)(0x06200000u + (charBlk << 14) + ((charBase + 0x60u) << 5));
    for (uint32_t i = 0u; i < QT_STRIP_W * 16u; ++i) vram[i] = tiles32[i];
    uint16_t base = (uint16_t)(charBase | ((uint32_t)iw[7] << 12));
    for (uint32_t i = 0u; i < QT_STRIP_W; ++i) {
        scr[QT_STRIP_X0 + i]       = (uint16_t)(base + 0x60u + i);
        scr[32u + QT_STRIP_X0 + i] = (uint16_t)(base + 0x70u + i);
    }
    *(uint16_t*)(iw + 4u) &= (uint16_t)~0x1Cu;
    QT_BG_LoadScreenReq(iw[6]);

    s_qt.ballId    = ballId;
    s_qt.visible   = 1u;
    g_qt_hide_comm = 1u;
}

__attribute__((used))
uint32_t c_hook_quick_throw_check_root_menu(void* viewCore, void* client) {
    uint32_t res = QT_OV167_CheckRootMenuResult(viewCore);
    if (res != 0u) {
        qt_clear_hud();
        return res;
    }
    if (!s_qt.visible || s_qt.ballId == 0u) return 0u;

    int triggered = ((QT_HID_GetPressedKeys() & 0x0400u /* KEY_X */) != 0u);
    if (!triggered) {
        uint32_t tx = 0u, ty = 0u;
        if (QT_TP_GetPointTrg(&tx, &ty) && tx >= 64u && tx <= 215u && ty <= 14u) {
            triggered = 1;
        }
    }
    if (!triggered) return 0u;

    uint16_t ballId = s_qt.ballId;
    QT_Snd_PlaySE(0x54Du); // SEQ_SE_DECIDE2 (battle bag item selection SE)
    qt_clear_hud();
    QT_OV167_CloseRootMenu(viewCore);

    uint8_t monIdx = *((const uint8_t*)client + 0x125u);
    QT_OV167_ClearReservedItem(client, monIdx, 0u);
    void* actionParam = *(void**)((uint8_t*)client + 0x0Cu);
    QT_OV167_ActionParam_SetItem(actionParam, ballId, 0u, 0u);
    qt_set_last_ball(ballId);
    *((uint8_t*)client + 0x1BAu) |= 4u; // Poké Ball used flag (0x125 + 0x95)
    QT_OV167_ReserveItem(client, monIdx, ballId);
    QT_OV167_ClientChangeState(client, 0x021B4429u); // Done state -> closes lower screen & executes turn
    return 5u; // > 4 skips Root Menu switch table cleanly
}
