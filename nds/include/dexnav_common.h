#ifndef DEXNAV_COMMON_H
#define DEXNAV_COMMON_H

#include <stdbool.h>
#include <stdint.h>

#ifndef NULL
#define NULL ((void *)0)
#endif

typedef uint8_t  u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t   s8;
typedef int16_t  s16;
typedef int32_t  s32;
typedef int32_t  BOOL;
typedef u16      HeapID;

#ifndef TRUE
#define TRUE  1
#define FALSE 0
#endif

/* ============================================================================
 * Basic Freestanding Helpers (no libgcc / libc dependencies)
 * ============================================================================ */

static inline void dn_zero(void *dst, u32 len) {
    u8 *p = (u8 *)dst;
    while (len--) {
        *p++ = 0u;
    }
}

static inline u32 dn_udiv32(u32 num, u32 den) {
    if (den == 0u) return 0u;
    u32 q = 0u, r = 0u;
    for (int i = 31; i >= 0; i--) {
        r = (r << 1) | ((num >> i) & 1u);
        if (r >= den) {
            r -= den;
            q |= (1u << i);
        }
    }
    return q;
}

static inline u32 dn_umod32(u32 num, u32 den) {
    if (den == 0u) return 0u;
    u32 r = 0u;
    for (int i = 31; i >= 0; i--) {
        r = (r << 1) | ((num >> i) & 1u);
        if (r >= den) {
            r -= den;
        }
    }
    return r;
}

/* ============================================================================
 * Hardware & BW2 Constants (Verified against Black 2 US IREO / pokebw2)
 * ============================================================================ */

#define RGB555(r, g, b) \
    ((u16)((((u32)(r) >> 3) & 31u) | ((((u32)(g) >> 3) & 31u) << 5) | ((((u32)(b) >> 3) & 31u) << 10)))

#define PRINT_COLOR(text, shadow, bg) \
    ((u16)((((u32)(text) & 0x1Fu) << 10) | (((u32)(shadow) & 0x1Fu) << 5) | ((u32)(bg) & 0x1Fu)))

/* Official BW2 ARCID_FONT[5] palette colors */
#define DEX_COL_DARK    PRINT_COLOR(1, 2, 0)    /* Native BW2 dark ink + soft gray shadow on white card */
#define DEX_COL_RED     PRINT_COLOR(3, 4, 0)    /* Native BW2 crimson accent on white card */
#define DEX_COL_BLUE    PRINT_COLOR(5, 6, 0)    /* Native BW2 cobalt accent on white card */
#define DEX_COL_WHITE   PRINT_COLOR(15, 2, 0)   /* Native Pokédex white + silver shadow on dark charcoal bar */
#define DEX_COL_TASKBTN PRINT_COLOR(14, 15, 3)  /* AppTaskMenuWindow native button text */

/* Sound effects */
#define DEXNAV_SE_MOVE   0x0548u
#define DEXNAV_SE_SELECT 0x054Cu
#define DEXNAV_SE_CANCEL 0x0551u
#define DEXNAV_SE_CLOSE  0x0556u
#define DEXNAV_SE_FAIL   0x0557u
#define DEXNAV_SE_TAB    0x054Eu

/* Archives */
#define ARCID_SYSTEM_MESSAGE         2u
#define ARCID_POKEICON               7u
#define ARCID_FONT                   23u
#define ARCID_POKEDEX_GRA            157u
#define ARCID_POKEMON_FOOTPRINT      165u
#define ARCID_DOWSING                192u
#define ARCID_POKEMON_FOOTPRINT_FORM 229u
#define FOOTPRINT_FORM_NONE          0xFFFFu

/* Text banks inside ARCID_SYSTEM_MESSAGE */
#define TEXT_BANK_ITEM_NAMES         64u
#define TEXT_BANK_SPECIES_NAMES      90u
#define TEXT_BANK_PLACE_NAMES        109u
#define TEXT_BANK_ABILITY_NAMES      374u
#define TEXT_BANK_MOVE_NAMES         403u
#define TEXT_BANK_POKEDEX_ENTRIES    442u

/* Items & Species */
#define ITEM_SHINY_CHARM             632u
#define SPECIES_GIRATINA             487u
#define SPECIES_SHAYMIN              492u
#define SPECIES_ARCEUS               493u
#define SPECIES_TORNADUS             641u
#define SPECIES_THUNDURUS            642u
#define SPECIES_LANDORUS             645u
#define SPECIES_KYUREM               646u
#define SPECIES_KELDEO               647u

/* Types */
#define TYPE_NULL                    18u

/* Heaps */
#define HEAPID_USER                  0x01u
#define HEAPID_TRAINER_CARD          0x26u

/* Personal data fields */
#define PERSONAL_TYPE_1              6u
#define PERSONAL_TYPE_2              7u
#define PERSONAL_ABILITY_1           26u
#define PERSONAL_ABILITY_2           27u
#define PERSONAL_ABILITY_HIDDEN      28u
#define PERSONAL_NO_FLIP             35u

/* Pokemon graphic direction */
#define POKEMON_GRAPHIC_DIRECTION_FRONT 0u

/* TouchBar sequences */
#define TOUCHBAR_SEQUENCE_CLOSE          0u
#define TOUCHBAR_SEQUENCE_RETURN         1u
#define TOUCHBAR_SEQUENCE_CLOSE_PRESSED  8u
#define TOUCHBAR_SEQUENCE_RETURN_PRESSED 9u

/* Keypad masks */
#define PAD_BUTTON_A                 0x0001u
#define PAD_BUTTON_B                 0x0002u
#define PAD_KEY_RIGHT                0x0010u
#define PAD_KEY_LEFT                 0x0020u
#define PAD_KEY_UP                   0x0040u
#define PAD_KEY_DOWN                 0x0080u
#define PAD_BUTTON_R                 0x0100u
#define PAD_BUTTON_L                 0x0200u

/* Field Subscreen IDs */
#define FIELD_SUBSCREEN_ID_DEFAULT   0u
#define FIELD_SUBSCREEN_ID_DEXNAV    13u

/* GX / BGSystem / CellActor / Wipe constants */
#define PALTYPE_MAIN_BG              0u
#define PALTYPE_SUB_BG               4u

#define GX_VRAM_NONE                 0x000u
#define GX_VRAM_BG_128_A             0x001u
#define GX_VRAM_OBJ_128_B            0x002u
#define GX_VRAM_SUB_BG_128_C         0x004u
#define GX_VRAM_SUB_OBJ_128_D        0x008u
#define GX_VRAM_BGEXTPLTT_NONE       0x000u
#define GX_VRAM_SUB_BGEXTPLTT_NONE   0x000u
#define GX_VRAM_OBJEXTPLTT_NONE      0x000u
#define GX_VRAM_SUB_OBJEXTPLTT_NONE  0x000u
#define GX_VRAM_TEX_NONE             0x000u
#define GX_VRAM_TEXPLTT_NONE         0x000u
#define GX_OBJVRAMMODE_CHAR_1D_128K  0x00200010u

#define GX_DISP_SELECT_SUB_MAIN      0u
#define GX_DISP_SELECT_MAIN_SUB      1u
#define GX_DISPMODE_GRAPHICS         1u
#define GX_BGMODE_0                  0u
#define GX_BG0_AS_2D                 0u
#define GX_PLANEMASK_OBJ             0x10u

#define BGRES_256x256                1u
#define BGMODE_TEXT                  0u
#define GX_BG_COLORMODE_16           0u
#define GX_BG_EXTPLTT_01             0u
#define GX_BG_AREAOVER_XLU           0u
#define GX_BG_SCRBASE(off)           ((u8)((off) / 0x800u))
#define GX_BG_CHARBASE(off)          ((u8)((off) / 0x4000u))

#define BG_MOVE_RIGHT                1u

#define CELL_ACTOR_VRAM_MAIN         0u
#define CELL_ACTOR_VRAM_SUB          1u
#define CELL_ACTOR_SURFACE_MAIN      0u
#define CELL_ACTOR_SURFACE_SUB       1u
#define CELL_ACTOR_PALETTE_ADD       0u

#define WIPE_MODE_BOTH               0
#define WIPE_TYPE_FADE_OUT           0
#define WIPE_TYPE_FADE_IN            1
#define WIPE_COLOR_BLACK             0u

/* B2DEXNAV persistent RAM offsets (0x0A0C bytes at 0x02208B04) */
#define BB2_DEXNAV_MAX_SPECIES_INDEX 0x04FFu
#define BB2_DEXNAV_OFF_CHAIN_SP      0x0A00u
#define BB2_DEXNAV_OFF_CHAIN_CNT     0x0A02u

/* BB2 v1.1.0 AL[4] extended species display number table (internal 710..1085 -> NatDex#) */
#define BB2_AL4_EXT_DISP_NUM_TABLE   0x022069E8u

/* Hardware MMIO registers */
#define REG_GX_BLDCNT                (*(volatile u16 *)0x04000050u)
#define REG_GX_MASTER_BRIGHT         (*(volatile u16 *)0x0400006Cu)
#define REG_GX_POWCNT                (*(volatile u16 *)0x04000304u)
#define REG_GXS_DB_BLDCNT            (*(volatile u16 *)0x04001050u)
#define REG_GXS_DB_MASTER_BRIGHT     (*(volatile u16 *)0x0400106Cu)

/* ============================================================================
 * BW2 & Boundless Black 2 Struct Definitions (Exact ABI Layouts)
 * ============================================================================ */

typedef struct {
    u32 x;
    u32 y;
    u32 screenSize;
    u32 screenOffset;
    u8  resolution;
    u8  colorMode;
    u8  screenBase;
    u8  charBase;
    u32 charSize;
    u8  extPaletteSlot;
    u8  priority;
    u8  areaOverflow;
    u32 mosaic;
} BGSetup;

typedef struct {
    u32 bgMain;
    u32 bgExtPaletteMain;
    u32 bgSub;
    u32 bgExtPaletteSub;
    u32 objMain;
    u32 objExtPaletteMain;
    u32 objSub;
    u32 objExtPaletteSub;
    u32 texture;
    u32 texturePalette;
    u32 objMappingMain;
    u32 objMappingSub;
} BGSystemVRAMConfig;

typedef struct {
    u32  displayMode;
    u32  bgModeMain;
    u32  bgModeSub;
    BOOL bg0Is3D;
} BGSystemLCDConfig;

typedef struct {
    s16 x;
    s16 y;
    u16 sequence;
    u8  priority;
    u8  bgPriority;
} CellActorSetup;

typedef struct {
    s16 x;
    s16 y;
} CellActorPosition;

typedef struct {
    void *str;
    u16   color;
    u32   type;
} AppTaskMenuItem;

typedef struct {
    u32   fmt;
    BOOL  bExtendedPlt;
    u32   szByte;
    void *pRawData;
} NNSG2dPaletteData;

typedef struct {
    u16   H;
    u16   W;
    u32   pixelFmt;
    u32   mappingType;
    u32   characterFmt;
    u32   szByte;
    void *pRawData;
} NNSG2dCharacterData;

typedef struct {
    u16 screenWidth;
    u16 screenHeight;
    u16 colorMode;
    u16 screenFormat;
    u32 szByte;
    u32 rawData[1];
} NNSG2dScreenData;

typedef struct {
    s16 x;
    s16 y;
    s16 z;
    s16 pad06;
} GridPosition;

typedef struct {
    u16 species : 11;
    u16 form    : 5;
    u8  minLevel;
    u8  maxLevel;
} WildEncounterSlot;

#define WILD_ENCOUNTER_FORM_RANDOM 0x1Fu
#define ENCTYPE_GRASS              0u
#define ENCTYPE_GRASS_RARE         1u
#define ENCTYPE_GRASS_SHAKING      2u
#define ENCTYPE_SURF               3u
#define ENCTYPE_SURF_RARE          4u

typedef struct {
    u8                userData[7];
    u8                flags         : 7;
    u8                fishingEnable : 1;
    WildEncounterSlot grass[12];
    WildEncounterSlot grassRare[12];
    WildEncounterSlot grassShaking[12];
    WildEncounterSlot surf[5];
    WildEncounterSlot surfRare[5];
    WildEncounterSlot fishing[5];
    WildEncounterSlot fishingRare[5];
} EncounterData;

typedef struct {
    u16 zoneId;
    s16 x;
    s16 y;
    s16 z;
    s32 height;
    u8  kind;
    u8  active    : 4;
    u8  suspended : 2;
    u8  triggered : 2;
} RareEncounterSpot;

typedef struct {
    s16               x;
    s16               y;
    s16               z;
    u8                rateBlockCounter;
    u8                rateStepIncrement;
    u32               rateStepCounter;
    u32               terrain;
    u16               encounterRate;
    u8                pad12[2];
    u32               phenomenonSteps;
    RareEncounterSpot rareSpot;
} EncounterState;

typedef struct {
    u32    screenId;
    u32    nextScreenId;
    u32    state;
    HeapID heapId;
    u32    returnScreenId;
    void  *field;
    void (*callback)(void *work);
    void  *callbackWork;
    void  *work;
    u32    unused[2];
} FieldSubscreen;

/* BB2 v1.1.0 sDexNavState at 0x02215644 (verified byte-by-byte against AL[4] / DXNV / DXNP) */
typedef struct {
    u16 species;             /* +0x00 */
    u8  form;                /* +0x02 */
    u8  active_mode;         /* +0x03: 0=off, 1=grass, 2=water */
    u8  min_lv;              /* +0x04 */
    u8  max_lv;              /* +0x05 */
    u16 zone_id;             /* +0x06 */
    u8  step_timer;          /* +0x08 */
    u8  grace_steps;         /* +0x09 */
    u8  pending_spawn;       /* +0x0A */
    u8  status;              /* +0x0B: 0=ok, 1=got away, 2=no room, 3=ran away */
    u8  last_mode;           /* +0x0C */
    u8  rolled;              /* +0x0D */
    u8  rolled_lv;           /* +0x0E */
    u8  rolled_shiny;        /* +0x0F */
    u8  rolled_ha;           /* +0x10 */
    u8  rolled_perfect_ivs;  /* +0x11 */
    u16 rolled_item;         /* +0x12 */
    u16 egg_move_file;       /* +0x14 */
    u16 rolled_egg_move;     /* +0x16 */
    u8  rolled_ability_slot; /* +0x18 */
    u8  in_battle_flag;      /* +0x19 */
} Bb2DexNavState;

#define BB2_DEXNAV_MAX_ZONE_SPECIES 24u

typedef struct {
    u16 species;
    u8  form;
    u8  mode;     /* 1=Land, 2=Water */
    u8  min_lv;
    u8  max_lv;
    u8  caught;
    u8  seen;
} Bb2DexNavZoneEntry;

/* ============================================================================
 * Verified Black 2 US (IREO) ARM9 / OV12 / OV36 Function Pointers (Thumb | 1)
 * ============================================================================ */

#define FN_StringBufCreate                ((void *(*)(u32, HeapID))0x02048531u)
#define FN_StringBufFree                  ((void  (*)(void *))0x02048565u)
#define FN_StringBufLoadString            ((void  (*)(void *, const u16 *))0x02048615u)
#define FN_FontCreate                     ((void *(*)(u32, u32, u32, BOOL, HeapID))0x02022D59u)
#define FN_FontFree                       ((void  (*)(void *))0x02022DA9u)
#define FN_FontGetBlockWidth              ((u32   (*)(const void *, void *, u32))0x02022889u)
#define FN_TextRendererDrawToBitmapEx     ((void  (*)(void *, s16, s16, const void *, void *, u16))0x02021D29u)
#define FN_MessageSystemLoadData          ((void *(*)(BOOL, u16, u16, HeapID))0x0204875Du)
#define FN_MessageDataFree                ((void  (*)(void *))0x020487D5u)
#define FN_MessageDataLoadStringBuffer    ((void  (*)(void *, u32, void *))0x02048839u)
#define FN_MessageDataLoadStringBufferNew ((void *(*)(void *, u32))0x0204898Du)
#define FN_MessageDataGetLineCount        ((u32   (*)(void *))0x020489E9u)

#define FN_PrintQueue_CreateDefault       ((void *(*)(HeapID))0x02021999u)
#define FN_PrintQueue_Free                ((void  (*)(void *))0x02021A19u)
#define FN_PrintQueue_Clear               ((void  (*)(void *))0x02021C45u)
#define FN_PrintQueue_Main                ((void  (*)(void *))0x02021A3Du)

#define FN_HeapCreateChild                ((void  (*)(HeapID, HeapID, u32))0x0203A15Du)
#define FN_HeapDelete                     ((void  (*)(HeapID))0x0203A1D1u)
#define FN_HeapAllocate                   ((void *(*)(HeapID, u32, BOOL, const char *, u32))0x0203A1FDu)
#define FN_HeapFree                       ((void  (*)(void *))0x0203A24Du)

#define FN_ArcSystemCreateFileHandle      ((void *(*)(u32, HeapID))0x0204AA31u)
#define FN_ArcToolFree                    ((void  (*)(void *))0x0204AB0Du)
#define FN_G2DIOLoadArcNCLR               ((void  (*)(void *, u32, u32, u32, u32, u32, HeapID))0x0204B125u)
#define FN_G2DIOLoadArcNCLRDefault        ((void  (*)(void *, u32, u32, u32, u32, HeapID))0x0204B0D5u)
#define FN_G2DIOReadNCLRArc               ((void *(*)(void *, u32, NNSG2dPaletteData **, HeapID))0x0204B37Du)
#define FN_G2DIOReadBGNCGRArc             ((void *(*)(void *, u32, BOOL, NNSG2dCharacterData **, HeapID))0x0204B28Du)
#define FN_G2DIOReadOBJNCGRArc            ((void *(*)(void *, u32, BOOL, NNSG2dCharacterData **, HeapID))0x0204B2DDu)
#define FN_G2DIOReadNSCRArc               ((void *(*)(void *, u32, BOOL, NNSG2dScreenData **, HeapID))0x0204B32Du)
#define FN_BGSystemLoadNCLRDefault        ((void  (*)(u32, u32, u32, u32, u32, HeapID))0x0204B0B9u)
#define FN_BGSystemLoadArcNCGRStatic      ((u32   (*)(void *, u32, u32, u32, u32, BOOL, HeapID))0x0204ADA9u)
#define FN_LoadBGScreenNoReserve          ((void  (*)(void *, u32, u8, u32, u32, BOOL, HeapID))0x0204AF51u)

#define FN_BGSystemCreate                 ((void  (*)(HeapID))0x020444A5u)
#define FN_BGSystemFree                   ((void  (*)(void))0x02044529u)
#define FN_BGSystemSetVRAMBanks           ((void  (*)(const BGSystemVRAMConfig *))0x02046C41u)
#define FN_BGSystemSetLCDConfig           ((void  (*)(const BGSystemLCDConfig *))0x02044711u)
#define FN_BGSystemSetDisplayLayout       ((void  (*)(u32))0x02046DF9u)
#define FN_BGSystemCreateBG               ((void  (*)(u8, const BGSetup *, u8))0x0204476Du)
#define FN_BGSystemReleaseBG              ((void  (*)(u8))0x02044B85u)
#define FN_BGSystemSetBGEnabled           ((void  (*)(u8, BOOL))0x02044C99u)
#define FN_BGSystemSetBGEnabledA          ((void  (*)(u32, BOOL))0x02046CFDu)
#define FN_BGSystemSetBGEnabledB          ((void  (*)(u32, BOOL))0x02046D85u)
#define FN_BGSystemSetEnabledBGsA         ((void  (*)(u32))0x02046D39u)
#define FN_BGSystemSetEnabledBGsB         ((void  (*)(u32))0x02046DC1u)
#define FN_BGSystemSetBGPriority          ((void  (*)(u8, u8))0x02044BD9u)
#define FN_BGSystemClearScript            ((void  (*)(u8))0x02045739u)
#define FN_BGSystemClearCharCore          ((void  (*)(u8, u32, u32, HeapID))0x020450CDu)
#define FN_BGSystemFillChar               ((void  (*)(u32, u32, u32, u32))0x02045119u)
#define FN_BGSystemFreeFilledChar         ((void  (*)(u32, u32, u32))0x02045265u)
#define FN_BGSystemFillScriptArea         ((void  (*)(u8, u16, u8, u8, u8, u8, u8))0x02045605u)
#define FN_BGSystemSetScriptTile          ((void  (*)(u8, u32, u32, u16))0x0204694Du)
#define FN_BGSystemSetScriptPaletteNumber ((void  (*)(u8, u8, u8, u8, u8, u8))0x0204566Du)
#define FN_BGSystemLoadChar               ((void  (*)(u8, const void *, u32, u32))0x02045081u)
#define FN_BGSystemLoadScript             ((void  (*)(u8))0x02044F91u)
#define FN_BGSystemQueueScriptLoad        ((void  (*)(u8))0x02045B7Du)
#define FN_BGSystemUploadStdPalette       ((void  (*)(u8, const void *, u16, u16))0x02045321u)
#define FN_BGSystemMoveBGRequest          ((void  (*)(u8, u32, s32))0x02045E1Du)
#define FN_BGSystemUpdate                 ((void  (*)(void))0x02045A5Du)

#define FN_BmpWindow_InitAllocator        ((void  (*)(HeapID))0x02048081u)
#define FN_BmpWindow_FreeAllocator        ((void  (*)(void))0x020480A9u)
#define FN_BmpWindow_CreateDynamic        ((void *(*)(u8, u8, u8, u8, u8, u8, u8))0x020480C1u)
#define FN_BmpWindow_Free                 ((void  (*)(void *))0x02048211u)
#define FN_BmpWindow_GetBitmap            ((void *(*)(void *))0x020484F5u)
#define FN_BmpWindow_FlushMap             ((void  (*)(void *))0x0204826Du)
#define FN_BmpWindow_FlushChar            ((void  (*)(void *))0x02048245u)
#define FN_BmpWindow_GetBGIndex           ((u8    (*)(void *))0x020484D5u)
#define FN_BitmapFill                     ((void  (*)(void *, u8))0x0204713Du)

#define PTR_CellActorSystemSetupSplit     ((const void *)0x02093F08u)
#define FN_CellActorSystem_Create         ((void  (*)(const void *, const BGSystemVRAMConfig *, HeapID))0x0204B6A9u)
#define FN_CellActorSystem_Delete         ((void  (*)(void))0x0204B759u)
#define FN_CellActorSystem_Draw           ((void  (*)(void))0x0204B795u)
#define FN_CellActorSystem_VBlank         ((void  (*)(void))0x0204B7C9u)
#define FN_CellActorUnit_Create           ((void *(*)(u16, u16, HeapID))0x0204BF1Du)
#define FN_CellActorUnit_Delete           ((void  (*)(void *))0x0204BF99u)
#define FN_CellActorUnit_UseSystemRenderer ((void (*)(void *))0x0204C029u)
#define FN_CellActorSystem_LoadPltt       ((u32   (*)(void *, u32, u32, u16, HeapID))0x0204BBA1u)
#define FN_CellActorSystem_LoadPlttRange  ((u32   (*)(void *, u32, u32, u16, u16, u16, HeapID))0x0204BBB9u)
#define FN_CellActorSystem_LoadChars      ((u32   (*)(void *, u32, BOOL, u32, HeapID))0x0204B81Du)
#define FN_CellActorSystem_LoadCellAnims  ((u32   (*)(void *, u32, u32, HeapID))0x0204BDE1u)
#define FN_CellActorSystem_FreePltt       ((void  (*)(u32))0x0204BCD1u)
#define FN_CellActorSystem_FreeChars      ((void  (*)(u32))0x0204B98Du)
#define FN_CellActorSystem_FreeCellAnims  ((void  (*)(u32))0x0204BE65u)
#define FN_CellActor_Create               ((void *(*)(void *, u32, u32, u32, const CellActorSetup *, u32, HeapID))0x0204C041u)
#define FN_CellActor_Delete               ((void  (*)(void *))0x0204C109u)
#define FN_CellActor_SetVisible           ((void  (*)(void *, BOOL))0x0204C125u)
#define FN_CellActor_SetSequence          ((void  (*)(void *, u32))0x0204C489u)
#define FN_CellActor_SetPalette           ((void  (*)(void *, u32, u32))0x0204C379u)
#define FN_CellActor_SetFlip              ((void  (*)(void *, u32, BOOL))0x0204C2B1u)
#define FN_CellActor_SetAutoAnim          ((void  (*)(void *, BOOL))0x0204C521u)
#define FN_CellActor_SetAutoAnimSpeed     ((void  (*)(void *, s32))0x0204C53Du)
#define FN_CellActor_IsAnimActive         ((BOOL  (*)(void *))0x0204C561u)
#define FN_CellActor_SetSurfacePosition   ((void  (*)(void *, const CellActorPosition *, u16))0x0204C141u)

#define FN_getUINarcIdx                          ((u32 (*)(void))0x0202D7E1u)
#define FN_AppMenuCommon_GetBarBgPaletteFile     ((u32 (*)(void))0x0202D821u)
#define FN_AppMenuCommon_GetBarBgCharFile        ((u32 (*)(void))0x0202D825u)
#define FN_AppMenuCommon_GetBarScreenFile        ((u32 (*)(void))0x0202D829u)
#define FN_AppMenuCommon_GetTouchBarPaletteFile  ((u32 (*)(void))0x0202D811u)
#define FN_AppMenuCommon_GetTouchBarCharFile     ((u32 (*)(void))0x0202D815u)
#define FN_AppMenuCommon_GetTouchBarCellFile     ((u32 (*)(u32))0x0202D819u)
#define FN_AppMenuCommon_GetTouchBarAnimFile     ((u32 (*)(u32))0x0202D81Du)
#define FN_AppMenuCommon_GetTypeIconPaletteFile  ((u32 (*)(void))0x0202D7E5u)
#define FN_AppMenuCommon_GetTypeIconCharFile     ((u32 (*)(u32))0x0202D7F5u)
#define FN_AppMenuCommon_GetTypeIconCellFile     ((u32 (*)(u32))0x0202D7F9u)
#define FN_AppMenuCommon_GetTypeIconAnimFile     ((u32 (*)(u32))0x0202D7FDu)
#define FN_AppMenuCommon_GetMarkingIconPaletteFile ((u32 (*)(void))0x0202D945u)
#define FN_AppMenuCommon_GetMarkingIconCharFile  ((u32 (*)(u32))0x0202D949u)
#define FN_AppMenuCommon_GetMarkingIconCellFile  ((u32 (*)(u32))0x0202D94Du)
#define FN_AppMenuCommon_GetMarkingIconAnimFile  ((u32 (*)(u32))0x0202D951u)

#define FN_AppTaskMenuResource_Create       ((void *(*)(u8, u8, void *, void *, HeapID))0x0202E169u)
#define FN_AppTaskMenuResource_Free         ((void  (*)(void *))0x0202E1DDu)
#define FN_AppTaskMenuWindow_CreateEx       ((void *(*)(void *, const AppTaskMenuItem *, u8, u8, u8, u8, u32, BOOL, HeapID))0x0202E211u)
#define FN_AppTaskMenuWindow_Free           ((void  (*)(void *))0x0202E34Du)
#define FN_AppTaskMenuWindow_Update         ((void  (*)(void *))0x0202E37Du)
#define FN_AppTaskMenuWindow_SetActive      ((void  (*)(void *, BOOL))0x0202E41Du)
#define FN_AppTaskMenuWindow_SetFlashing    ((void  (*)(void *, BOOL))0x0202E431u)
#define FN_AppTaskMenuWindow_IsFlashFinished ((BOOL (*)(void *))0x0202E439u)

#define FN_BlinkPaletteAnim_Create          ((void *(*)(u16, u16, u16, HeapID))0x02035025u)
#define FN_BlinkPaletteAnim_Free            ((void  (*)(void *))0x02035179u)
#define FN_BlinkPaletteAnim_Main            ((void  (*)(void *))0x02035199u)
#define FN_BlinkPaletteAnim_SetPalBufArcTool ((void (*)(void *, void *, u32, u32, u32))0x02035105u)

#define FN_InfoWindow_Init                  ((void  (*)(u8, u8, void *, HeapID))0x0202A345u)
#define FN_InfoWindow_Update                ((void  (*)(void))0x0202A3E1u)
#define FN_InfoWindow_Exit                  ((void  (*)(void))0x0202A6F1u)

#define FN_WipeSet                          ((void  (*)(int, int, int, u16, s32, s32, u32))0x020279B5u)
#define FN_WipeIsFinished                   ((BOOL  (*)(void))0x02027ACDu)
#define FN_SoundSEPlay                      ((void  (*)(u32))0x02006255u)
#define FN_HIDGetPressedKeys                ((u32   (*)(void))0x0203DEFDu)
#define FN_HIDGetTouchPressedPoint          ((BOOL  (*)(u32 *, u32 *))0x0203DAC9u)
#define FN_VBlankTCBAdd                     ((void *(*)(void (*)(void *, void *), void *, u32))0x020056FDu)
#define FN_TCBRemove                        ((void  (*)(void *))0x0203A6A9u)
#define FN_GXx_SetMasterBrightness          ((void  (*)(volatile u16 *, int))0x02074971u)
#define FN_DC_FlushRange                    ((void  (*)(const void *, u32))0x0207B0ACu)
#define FN_GXS_LoadOBJPltt                  ((void  (*)(const void *, u32, u32))0x0207560Du)

#define FN_PokemonIcon_GetPaletteFile       ((u32   (*)(void))0x02021115u)
#define FN_PokemonIcon_GetPalette           ((u8    (*)(u32, u32, u32, BOOL))0x02021035u)
#define FN_PokemonParty_GetIconIndex        ((u32   (*)(u32, u32, u32, BOOL))0x02020F95u)
#define FN_MakePokemonGraphicArcHandle      ((void *(*)(HeapID))0x02033E25u)
#define FN_PokemonGraphic_LoadCellActorChars ((u32  (*)(void *, u32, u32, u32, BOOL, u32, BOOL, u32, u32, HeapID))0x02033E79u)
#define FN_PokemonGraphic_LoadCellActorPltt  ((u32  (*)(void *, u32, u32, u32, BOOL, u32, BOOL, u32, u16, HeapID))0x02033E35u)
#define FN_PokemonGraphic_LoadCellActorAnims ((u32  (*)(u32, u32, u32, BOOL, u32, BOOL, u32, u32, HeapID))0x02033EF5u)
#define FN_PML_PersonalGetParamSingle       ((u32   (*)(u32, u32, u32))0x0201EF1Du)

#define FN_GSYS_GetGameData                 ((void *(*)(void *))0x02016AD9u)
#define FN_GameData_GetPlayerState          ((void *(*)(void *))0x020171F5u)
#define FN_PlayerState_GetZoneID            ((u16   (*)(void *))0x02017545u)
#define FN_ZoneData_GetPlaceNameID          ((u16   (*)(u16))0x02018C81u)
#define FN_GameData_GetBag                  ((void *(*)(void *))0x02017355u)
#define FN_BagSave_CheckAmount              ((BOOL  (*)(void *, u16, u16, HeapID))0x02008475u)
#define FN_GameData_GetEventData            ((void *(*)(void *))0x02017241u)
#define FN_GameData_GetPokedex              ((void *(*)(void *))0x0200D191u)
#define FN_PokemonDex_IsCaught              ((BOOL  (*)(void *, u16))0x0200D661u)
#define FN_PokemonDex_IsSeen                ((BOOL  (*)(void *, u16))0x0200D7F5u)
#define FN_GameData_GetEncounterState       ((EncounterState *(*)(void *))0x020174A5u)

/* OV 12 / OV 36 functions (ONLY call from DXNP during Field!) */
#define FN_OV36_Field_GetGameSystem         ((void *(*)(void *))0x021804BDu)
#define FN_OV36_Field_GetEncounterSystem    ((void *(*)(void *))0x02180525u)
#define FN_OV36_Field_GetPlayer             ((void *(*)(void *))0x021804F1u)
#define FN_OV36_FieldPlayer_GetActor        ((void *(*)(void *))0x0219A6A1u)
#define FN_OV12_FieldActor_GetGPosition     ((void  (*)(void *, GridPosition *))0x02167295u)
#define FN_OV36_Encounter_CancelPhenomenon  ((void  (*)(void *))0x021A2175u)
#define FN_OV36_FieldSubscreen_IsReady      ((BOOL  (*)(FieldSubscreen *))0x0219839Du)
#define FN_OV36_FieldSubscreen_RequestChg   ((void  (*)(FieldSubscreen *, u32))0x0219846Du)

/* Inline NitroSDK / GFL helpers */
static inline void dn_GX_SetMasterBrightness(int b) {
    FN_GXx_SetMasterBrightness(&REG_GX_MASTER_BRIGHT, b);
}
static inline void dn_GXS_SetMasterBrightness(int b) {
    FN_GXx_SetMasterBrightness(&REG_GXS_DB_MASTER_BRIGHT, b);
}
static inline void dn_GX_SetDispSelect(u32 sel) {
    REG_GX_POWCNT = (u16)((REG_GX_POWCNT & ~0x8000u) | ((sel & 1u) << 15));
}
static inline void dn_G2_BlendNone(void)  { REG_GX_BLDCNT = 0u; }
static inline void dn_G2S_BlendNone(void) { REG_GXS_DB_BLDCNT = 0u; }

static inline void dn_BmpWindow_Transfer(void *win) {
    FN_BmpWindow_FlushChar(win);
    FN_BmpWindow_FlushMap(win);
    FN_BGSystemQueueScriptLoad(FN_BmpWindow_GetBGIndex(win));
}

/* ============================================================================
 * Shared Persistent Buffer, Text, Icon, TouchBar & Shiny Odds Helpers
 * ============================================================================ */

static inline u16 dn_rd16le(const u8 *p) {
    return (u16)((u16)p[0] | ((u16)p[1] << 8));
}

static inline void dn_wr16le(u8 *p, u16 v) {
    p[0] = (u8)(v & 0xFFu);
    p[1] = (u8)(v >> 8);
}

static inline u16 dn_get_search_level(const u8 *buf, u16 species) {
    if (buf == NULL || species > BB2_DEXNAV_MAX_SPECIES_INDEX) return 0u;
    return dn_rd16le(buf + (u32)species * 2u);
}

static inline u16 dn_get_chain_species(const u8 *buf) {
    return (buf != NULL) ? dn_rd16le(buf + BB2_DEXNAV_OFF_CHAIN_SP) : 0u;
}

static inline u16 dn_get_chain_count(const u8 *buf) {
    return (buf != NULL) ? dn_rd16le(buf + BB2_DEXNAV_OFF_CHAIN_CNT) : 0u;
}

static inline void dn_reset_chain(u8 *buf) {
    if (buf != NULL) dn_wr16le(buf + BB2_DEXNAV_OFF_CHAIN_CNT, 0u);
}

static char *dn_append_str(char *dst, char *end, const char *src) {
    while (*src != '\0' && dst < end) {
        *dst++ = *src++;
    }
    *dst = '\0';
    return dst;
}

static char *dn_append_u32(char *dst, char *end, u32 val) {
    char tmp[12];
    int n = 0;
    if (val == 0u) {
        tmp[n++] = '0';
    } else {
        while (val > 0u && n < 11) {
            u32 q = dn_udiv32(val, 10u);
            tmp[n++] = (char)('0' + (val - q * 10u));
            val = q;
        }
    }
    while (n > 0 && dst < end) {
        *dst++ = tmp[--n];
    }
    *dst = '\0';
    return dst;
}

static inline char *dn_append_u32_pad3(char *dst, char *end, u32 val) {
    if (val < 100u && dst < end) *dst++ = '0';
    if (val < 10u && dst < end)  *dst++ = '0';
    return dn_append_u32(dst, end, val);
}

static void dn_load_ascii_strbuf(void *sb, const char *text) {
    u16 buf[120];
    u32 n = 0u;
    while (text[n] != '\0' && n < 119u) {
        buf[n] = (text[n] == '\n') ? 0xFFFEu : (u16)(u8)text[n];
        n++;
    }
    buf[n] = 0xFFFFu;
    FN_StringBufLoadString(sb, buf);
}

static void dn_draw_ascii(void *bmp, void *font, void *sb, s16 x, s16 y, const char *text, u16 color) {
    dn_load_ascii_strbuf(sb, text);
    FN_TextRendererDrawToBitmapEx(bmp, x, y, sb, font, color);
}

static s16 dn_measure_ascii(void *font, void *sb, const char *text) {
    dn_load_ascii_strbuf(sb, text);
    return (s16)FN_FontGetBlockWidth(sb, font, 0u);
}

static s16 dn_draw_msg_id(void *bmp, void *font, void *sb, s16 x, s16 y,
                          u16 text_bank, u32 msg_id, u16 color, HeapID heap_id) {
    s16 width = 0;
    void *md = FN_MessageSystemLoadData(FALSE, ARCID_SYSTEM_MESSAGE, text_bank, heap_id);
    if (md == NULL) return 0;
    FN_MessageDataLoadStringBuffer(md, msg_id, sb);
    width = (s16)FN_FontGetBlockWidth(sb, font, 0u);
    FN_TextRendererDrawToBitmapEx(bmp, x, y, sb, font, color);
    FN_MessageDataFree(md);
    return width;
}

/* Load genuine AppMenuCommon bottom glossy touch bar onto rows 21..23 */
static void dn_load_native_touch_bar_bg(u8 bg, u16 base_tile, u16 max_tiles, u8 pal_slot, HeapID heap_id) {
    void *arc = FN_ArcSystemCreateFileHandle(FN_getUINarcIdx(), heap_id);
    if (arc == NULL) return;

    u32 pal_type = (bg < 4u) ? PALTYPE_MAIN_BG : PALTYPE_SUB_BG;
    FN_G2DIOLoadArcNCLRDefault(arc, FN_AppMenuCommon_GetBarBgPaletteFile(), pal_type,
                               (u32)pal_slot * 32u, 32u, heap_id);

    NNSG2dCharacterData *ch = NULL;
    void *ch_file = FN_G2DIOReadBGNCGRArc(arc, FN_AppMenuCommon_GetBarBgCharFile(), FALSE, &ch, heap_id);
    bool loaded_chars = false;
    if (ch_file != NULL && ch != NULL && ch->pRawData != NULL && ch->szByte <= (u32)max_tiles * 32u) {
        FN_BGSystemLoadChar(bg, ch->pRawData, ch->szByte, base_tile);
        loaded_chars = true;
    }
    if (ch_file != NULL) FN_HeapFree(ch_file);

    if (loaded_chars) {
        NNSG2dScreenData *scr = NULL;
        void *scr_file = FN_G2DIOReadNSCRArc(arc, FN_AppMenuCommon_GetBarScreenFile(), FALSE, &scr, heap_id);
        if (scr_file != NULL && scr != NULL) {
            const u16 *src = (const u16 *)scr->rawData;
            for (u32 ty = 21u; ty < 24u; ty++) {
                for (u32 tx = 0u; tx < 32u; tx++) {
                    u16 entry = src[ty * 32u + tx];
                    u16 flags = (u16)(entry & 0x0C00u);
                    u16 tid   = (u16)((entry & 0x03FFu) + base_tile);
                    FN_BGSystemSetScriptTile(bg, tx, ty, (u16)(((u16)pal_slot << 12) | flags | tid));
                }
            }
            FN_BGSystemLoadScript(bg);
        }
        if (scr_file != NULL) FN_HeapFree(scr_file);
    }
    FN_ArcToolFree(arc);
}

/* Official Pokémon 32x32 Icon helpers */
static void dn_upload_pokeicon_palettes(u8 bg, void *icon_arc, u8 base_pal, u8 sil_pal,
                                        u16 sil_color, HeapID heap_id) {
    NNSG2dPaletteData *pal_data = NULL;
    void *pal_file = FN_G2DIOReadNCLRArc(icon_arc, FN_PokemonIcon_GetPaletteFile(), &pal_data, heap_id);
    if (pal_file != NULL && pal_data != NULL && pal_data->pRawData != NULL) {
        const u16 *src = (const u16 *)pal_data->pRawData;
        FN_BGSystemUploadStdPalette(bg, src, 3u * 32u, (u16)(base_pal * 32u));
        if (sil_pal < 16u) {
            /* Must live in Main RAM (not DTCM stack) for NDS DMA upload. */
            u16 *sil = (u16 *)FN_HeapAllocate(heap_id, 32u, TRUE, "dnsil", 1);
            if (sil != NULL) {
                sil[0] = 0u;
                for (int i = 1; i < 16; i++) sil[i] = sil_color;
                FN_DC_FlushRange(sil, 32u);
                FN_BGSystemUploadStdPalette(bg, sil, 32u, (u16)(sil_pal * 32u));
                FN_HeapFree(sil);
            }
        }
    }
    if (pal_file != NULL) FN_HeapFree(pal_file);
}

static void dn_place_icon_tiles_4x4(u8 bg, u32 tx, u32 ty, u16 base_tile, u8 pal_slot) {
    for (u32 r = 0u; r < 4u; r++) {
        for (u32 c = 0u; c < 4u; c++) {
            u16 map = (u16)(((u16)pal_slot << 12) | (base_tile + r * 4u + c));
            FN_BGSystemSetScriptTile(bg, tx + c, ty + r, map);
        }
    }
}

static void dn_load_pokeicon_frames(void *icon_arc, u16 species, u8 form, u8 bg,
                                    u32 dst_tile_f0, u32 dst_tile_f1, HeapID heap_id) {
    NNSG2dCharacterData *ch = NULL;
    u32 file_id = FN_PokemonParty_GetIconIndex(species, form, 0u, FALSE);
    void *file = FN_G2DIOReadOBJNCGRArc(icon_arc, file_id, FALSE, &ch, heap_id);
    if (file != NULL && ch != NULL && ch->pRawData != NULL) {
        const u8 *raw = (const u8 *)ch->pRawData;
        if (ch->szByte >= 0x200u) {
            FN_BGSystemLoadChar(bg, raw, 0x200u, dst_tile_f0);
        }
        if (dst_tile_f1 != 0xFFFFFFFFu) {
            if (ch->szByte >= 0x400u) {
                FN_BGSystemLoadChar(bg, raw + 0x200u, 0x200u, dst_tile_f1);
            } else if (ch->szByte >= 0x200u) {
                FN_BGSystemLoadChar(bg, raw, 0x200u, dst_tile_f1);
            }
        }
    }
    if (file != NULL) FN_HeapFree(file);
}

/* Exact ORAS + Boundless Collection DexNav Shiny Odds Denominator (bit-exact with AL[6] & 3DS) */
static u32 dn_q32_mul_hi(u32 a, u32 b) {
    u32 a0 = a & 0xFFFFu, a1 = a >> 16;
    u32 b0 = b & 0xFFFFu, b1 = b >> 16;
    u32 p00 = a0 * b0;
    u32 p01 = a0 * b1;
    u32 p10 = a1 * b0;
    u32 p11 = a1 * b1;
    u32 mid = (p00 >> 16) + (p01 & 0xFFFFu) + (p10 & 0xFFFFu);
    return p11 + (p01 >> 16) + (p10 >> 16) + (mid >> 16);
}

static u32 dn_q32_pow(u32 base, u32 exp) {
    u32 res = 0xFFFFFFFFu;
    while (exp > 0u) {
        if (exp & 1u) res = dn_q32_mul_hi(res, base);
        base = dn_q32_mul_hi(base, base);
        exp >>= 1;
    }
    return res;
}

static u32 dn_dexnav_oras_target(u32 search_lv) {
    u32 s = (search_lv > 999u) ? 999u : search_lv;
    u32 num;
    if (search_lv > 200u)      num = s + 600u;
    else if (search_lv > 100u) num = (s + 200u) * 2u;
    else                       num = s * 6u;
    return dn_udiv32(num + 99u, 100u);
}

static u32 dn_calc_shiny_denom(u16 search_lv, u32 next_chain, u32 wild_rolls, bool has_charm) {
    static const u16 kTierThresh[6] = { 0, 5, 10, 25, 50, 100 };
    static const u8  kTierRolls[6]  = { 0, 1, 2, 3, 4, 6 };

    u32 slv_next = (u32)search_lv + 1u;
    u32 tier_rolls = 0u;
    for (int i = 5; i >= 0; i--) {
        if (slv_next >= kTierThresh[i]) {
            tier_rolls = kTierRolls[i];
            break;
        }
    }
    u32 dexnav_rolls = tier_rolls + (next_chain >= 100u ? 12u : (next_chain >= 50u ? 4u : 0u));
    u32 p_not = dn_q32_mul_hi(dn_q32_pow(0xFFF00000u, dexnav_rolls), dn_q32_pow(0xFFF80000u, wild_rolls));

    /* ORAS DexNav shiny is always hard-locked ON in Boundless Black 2 Enhanced */
    u32 target = dn_dexnav_oras_target(search_lv);
    u32 q_oras = ~(target * 0x00068DB9u);
    u32 charm_rolls = has_charm ? 3u : 1u;
    u32 c = dn_umod32(next_chain, 100u);
    u32 p_oras;
    if (c == 50u) {
        p_oras = dn_q32_pow(q_oras, charm_rolls + 9u);
    } else if (c == 0u) {
        p_oras = dn_q32_pow(q_oras, charm_rolls + 14u);
    } else if (dn_umod32(c, 5u) == 0u) {
        p_oras = dn_q32_pow(q_oras, charm_rolls + 4u);
    } else {
        p_oras = dn_q32_mul_hi(dn_q32_pow(q_oras, charm_rolls + 4u), 0x0A3D70A4u) +
                 dn_q32_mul_hi(dn_q32_pow(q_oras, charm_rolls), 0xF5C28F5Cu);
    }
    p_not = dn_q32_mul_hi(p_not, p_oras);

    u32 p_shiny = ~p_not;
    if (p_shiny == 0u) return 99999u;
    u32 denom = dn_udiv32(0xFFFFFFFFu, p_shiny);
    if (denom > 99999u) denom = 99999u;
    if (denom == 0u) denom = 1u;
    return denom;
}

#endif /* DEXNAV_COMMON_H */
