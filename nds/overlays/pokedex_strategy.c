// Layer 1 Vol. I — Native In-Game Strategy Guide Pokédex Integration
//
// Seamlessly integrates live Strategy Guide data into the native BW2 Pokédex
// using ONE unified 5-tab bottom navigation bar and authentic BW2 Summary Screen styling:
//   [ INFO | AREA | MOVES | CRY | FORMS ]
//
// Visual design unifies Game Freak's Black 2 / White 2 Pokédex color scheme
// (crimson 8x8 grid #BA2010/#821808, charcoal #383838, warm paper #EBEBEB/#DBDBDB,
// black outlines #181818, gold #F7BE18) with the Pokémon Summary Screen's structured layout:
//   - Official native BW2 Type (a/0/8/2[34..51]) and Physical/Special/Status (a/0/8/2[56..58])
//     hardware OAM sprites via GFL_CLACT on both Top (SUB) and Bottom (MAIN) screens
//   - Split two-tone Base Stats panel (charcoal left rail + 45°-chamfered paper panel)
//   - Signature Gen 5 chamfered "Ability >>", "Weak >>" (2-row capable), "Evo >>" ribbons
//   - Master–Detail MOVES Inspector: 3 filter tabs [ LVL | TM/HM | EGG ], 6 touchable rows,
//     1 centered pager, and live Top-Screen Move Inspector with a/0/0/2[402] descriptions
//   - Drops Unova Dex completely and always defaults to Habitat Dex (HABITAT + NATIONAL)

#include <stdint.h>

// ============================================================================
// Verified Pokémon Black 2 (USA, Europe) / Boundless Black 2 v1.1.0 addresses
// ============================================================================

#define DEX_RGB555(r, g, b) \
    ((uint16_t)((((uint32_t)(r) >> 3) & 31u) | \
                ((((uint32_t)(g) >> 3) & 31u) << 5) | \
                ((((uint32_t)(b) >> 3) & 31u) << 10)))

#define DEX_PRINTSYS_LSB(letter, shadow, bg) \
    ((((uint32_t)(letter) & 31u) << 10) | \
     (((uint32_t)(shadow) & 31u) << 5) | \
     ((uint32_t)(bg) & 31u))

typedef uint32_t (*fn_u32_void)(void);
typedef uint32_t (*fn_u32_u32)(uint32_t);
typedef uint32_t (*fn_u32_2u32)(uint32_t, uint32_t);
typedef uint32_t (*fn_u32_3u32)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*fn_u32_ptr)(void*);
typedef uint32_t (*fn_u32_ptr_u32)(void*, uint32_t);
typedef uint32_t (*fn_u32_ptr_3u32)(void*, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*fn_u32_ptr_4u32)(void*, uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*fn_u32_ptr_6u32)(void*, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*fn_u32_ptr_ptr_u32)(void*, void*, uint32_t);
typedef void*    (*fn_ptr_ptr)(void*);
typedef void*    (*fn_ptr_2u32)(uint32_t, uint32_t);
typedef void*    (*fn_ptr_4u32)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void*    (*fn_ptr_ptr_u32)(void*, uint32_t);
typedef void*    (*fn_clact_create)(void*, uint32_t, uint32_t, uint32_t, const void*, uint32_t, uint32_t);
typedef void     (*fn_void_u32)(uint32_t);
typedef void     (*fn_void_2u32)(uint32_t, uint32_t);
typedef void     (*fn_void_3u32)(uint32_t, uint32_t, uint32_t);
typedef void     (*fn_void_2u32_s32)(uint32_t, uint32_t, int32_t);
typedef void     (*fn_void_ptr)(void*);
typedef void     (*fn_void_ptr_u32)(void*, uint32_t);
typedef void     (*fn_void_ptr_2u32)(void*, uint32_t, uint32_t);
typedef void     (*fn_void_ptr_3u32)(void*, uint32_t, uint32_t, uint32_t);
typedef void     (*fn_void_ptr_4u32)(void*, uint32_t, uint32_t, uint32_t, uint32_t);
typedef void     (*fn_void_ptr_u32_cptr)(void*, uint32_t, const void*);
typedef void     (*fn_arc_load_ofs)(void*, uint32_t, uint32_t, uint32_t, void*);
typedef void     (*fn_void_2ptr)(void*, void*);
typedef void     (*fn_void_2ptr_u32)(void*, void*, uint32_t);
typedef void     (*fn_void_3ptr)(void*, void*, void*);
typedef void     (*fn_bmp_fill_area)(void*, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
typedef void     (*fn_print_color)(void*, int32_t, int32_t, const void*, void*, uint32_t);
typedef uint32_t (*fn_font_width)(const void*, void*, uint32_t);
typedef void     (*fn_gx_load_pltt)(const void*, uint32_t, uint32_t);
typedef void     (*fn_zukan_get_disp)(void*, uint32_t, void*, void*, void*, uint32_t);
typedef uint32_t (*fn_tp_get_trg)(uint32_t*, uint32_t*);
typedef void     (*fn_ov296_card_update)(void*, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

// ARM9 system / input / audio / cache
#define DEX_Snd_PlaySE                ((fn_void_u32)0x02006255u)
#define DEX_HeapFree                  ((fn_void_ptr)0x0203A24Du)
#define DEX_TP_GetPointTrg            ((fn_tp_get_trg)0x0203DAC9u)
#define DEX_HID_GetPressed            ((fn_u32_void)0x0203DEFDu)
#define DEX_HID_GetHeld               ((fn_u32_void)0x0203DF21u)
#define DEX_HID_GetRepeat             ((fn_u32_void)0x0203DF45u)
#define DEX_DC_FlushRange             ((fn_void_ptr_u32)0x0207B0ACu) // ARM mode (LSB=0)
#define DEX_ARM_UDiv                  ((fn_u32_2u32)0x0208D868u)     // ARM mode (LSB=0)

// ARM9 Personal & ZukanSave
typedef void*    (*fn_pers_load)(uint32_t species, uint32_t form, uint32_t heap_id);
typedef uint32_t (*fn_pers_get)(void* rec, uint32_t param_id);

#define DEX_Personal_Load             ((fn_pers_load)0x02020275u)
#define DEX_Personal_Free             ((fn_void_ptr)0x020202A5u)
#define DEX_Personal_GetParam         ((fn_pers_get)0x020202ADu)

#define DEX_ZukanSave_FromGameData    ((fn_ptr_ptr)0x0200D191u)
#define DEX_ZukanSave_SetDexMode      ((fn_void_ptr_u32)0x0200D1E5u)
#define DEX_ZukanSave_SetLastSpecies  ((fn_void_ptr_u32)0x0200D201u)
#define DEX_ZukanSave_GetDisplayInfo  ((fn_zukan_get_disp)0x0200D3C9u)
#define DEX_ZukanSave_IsCaught        ((fn_u32_ptr_u32)0x0200D661u)
#define DEX_ZukanSave_IsSeen          ((fn_u32_ptr_u32)0x0200D7F5u)
#define DEX_ZukanSave_HasSeenVariant  ((fn_u32_ptr_4u32)0x0200D8D5u)
#define DEX_ZukanSave_GetSpindaPid    ((fn_u32_ptr_u32)0x0200DA19u)

// AL[4] Boundless Pokédex form helpers (exact parity with OV 298 FORMS tab)
#define DEX_AL4_GetDexFormCount       ((fn_u32_u32)0x021FD979u)
#define DEX_AL4_SelectDisplayVariant  ((fn_void_ptr_4u32)0x021FD991u)

// ARM9 Official Type & Category Icon Asset Helpers (a/0/8/2)
#define DEX_TypeIcon_GetPlttNo        ((fn_u32_u32)0x0202D7E9u)      // 0..17 -> 0/1/2 (incl. Fairy!)
#define DEX_TypeIcon_GetCgrDatId      ((fn_u32_u32)0x0202D7F5u)      // 0..17 -> 34..51
#define DEX_CatIcon_GetPlttNo         ((fn_u32_u32)0x0202D801u)      // 0..2  -> 0/1
#define DEX_CatIcon_GetCgrDatId       ((fn_u32_u32)0x0202D80Du)      // 0..2  -> 56..58

// ARM9 Archive / MsgData / StrBuf
#define DEX_ArcCreateHandle           ((fn_ptr_2u32)0x0204AA31u)
#define DEX_ArcFreeHandle             ((fn_void_ptr)0x0204AB0Du)
#define DEX_ArcGetDataSize            ((fn_u32_ptr_u32)0x0204AC0Du)
#define DEX_ArcLoadDataOfs            ((fn_arc_load_ofs)0x0204AC59u)
#define DEX_MsgDataCreate             ((fn_ptr_4u32)0x0204875Du)
#define DEX_MsgDataDelete             ((fn_void_ptr)0x020487D5u)
#define DEX_MsgDataLoadStrBufNew      ((fn_ptr_ptr_u32)0x0204898Du)
#define DEX_StrBufFree                ((fn_void_ptr)0x02048565u)

// ARM9 BG / BMPWIN / Text
#define DEX_BG_AllocVram              ((fn_u32_3u32)0x02044565u)
#define DEX_BG_FreeVram               ((fn_void_3u32)0x02044669u)
#define DEX_BG_SetPriority            ((fn_void_2u32)0x02044BD9u)
#define DEX_BG_SetVisible             ((fn_void_2u32)0x02044C99u)
#define DEX_BG_ClearScreenCode        ((fn_void_u32)0x02045739u)
#define DEX_BG_LoadScreenV_Req        ((fn_void_u32)0x02045B7Du)
#define DEX_BG_SetScroll              ((fn_void_2u32_s32)0x02045E1Du)
#define DEX_BitmapFillArea            ((fn_bmp_fill_area)0x020470F9u)
#define DEX_BitmapFill                ((fn_void_ptr_u32)0x0204713Du)
#define DEX_BmpWin_TransVramChar      ((fn_void_ptr)0x02048245u)
#define DEX_BmpWin_MakeScreen         ((fn_void_ptr)0x0204826Du)
#define DEX_PRINTSYS_PrintColor       ((fn_print_color)0x02021D29u)
#define DEX_Font_GetWidth             ((fn_font_width)0x02022889u)
#define DEX_GX_LoadBGPltt             ((fn_gx_load_pltt)0x020754B9u) // MAIN (Bottom screen)
#define DEX_GXS_LoadBGPltt            ((fn_gx_load_pltt)0x02075535u) // SUB  (Top screen)

// ARM9 Native Hardware OAM Sprite Engine (GFL_CLGRP / GFL_CLACT)
#define DEX_CLGRP_CGR_Register        ((fn_u32_ptr_4u32)0x0204B81Du)
#define DEX_CLGRP_CGR_Release         ((fn_void_u32)0x0204B98Du)
#define DEX_CLGRP_PLTT_RegisterEx     ((fn_u32_ptr_6u32)0x0204BBB9u)
#define DEX_CLGRP_PLTT_Release        ((fn_void_u32)0x0204BCD1u)
#define DEX_CLGRP_CELLANIM_Register   ((fn_u32_ptr_3u32)0x0204BDE1u)
#define DEX_CLGRP_CELLANIM_Release    ((fn_void_u32)0x0204BE65u)
#define DEX_CLACT_WK_Create           ((fn_clact_create)0x0204C041u)
#define DEX_CLACT_WK_Remove           ((fn_void_ptr)0x0204C109u)
#define DEX_CLACT_SetVisible          ((fn_void_ptr_u32)0x0204C125u)
#define DEX_CLACT_SetAutoAnm          ((fn_void_ptr_u32)0x0204C319u)
#define DEX_CLACT_SetPlttNo           ((fn_void_ptr_2u32)0x0204C379u)
#define DEX_CLACT_SetBgPri            ((fn_void_ptr_u32)0x0204C469u) // bits 16..17 = OAM BG priority (0..3)

// Overlay 296 (Pokédex Card Engine)
#define DEX_OV296_CardUpdate          ((fn_ov296_card_update)0x0219DE51u)
#define DEX_OV296_CardHide            ((fn_void_ptr)0x0219E0C9u)
#define DEX_OV296_DrawBall            ((fn_void_ptr)0x0219EA01u)

// Overlay 298 (Zukan Detail & Bottom Nav Bar)
#define DEX_OV298_TabMgrOnButton      ((fn_void_2ptr_u32)0x0219FC71u)
#define DEX_OV298_ParamGetGameData    ((fn_ptr_ptr)0x0219FD25u)
#define DEX_OV298_ParamGetDispWork    ((fn_ptr_ptr)0x0219FD29u)
#define DEX_OV298_ParamGetSpecies     ((fn_u32_ptr)0x0219FD41u)
#define DEX_OV298_DetailStartTabOrig  ((fn_void_2ptr)0x021A061Du)
#define DEX_OV298_DispGetClactUnit    ((fn_ptr_ptr)0x021A08E5u)
#define DEX_OV298_NavCreateBtnsOrig   ((fn_ptr_ptr_u32)0x021A0AE1u)
#define DEX_OV298_NavBtnSetEnable     ((fn_void_ptr_2u32)0x021A0D01u)
#define DEX_OV298_NavBtnSetVisible    ((fn_void_ptr_2u32)0x021A0D11u)
#define DEX_OV298_NavBtnIsVisible     ((fn_u32_ptr_u32)0x021A0D21u)
#define DEX_OV298_NavBtnGetClact      ((fn_ptr_ptr_u32)0x021A0D59u)
#define DEX_OV298_NavBtnSetPos        ((fn_void_ptr_u32_cptr)0x021A0D65u)
#define DEX_OV298_NavBtnTrigger       ((fn_void_ptr_u32)0x021A0D91u)
#define DEX_OV298_NavInitOrig         ((fn_void_ptr_3u32)0x021A1455u)
#define DEX_OV298_NavGetClick         ((fn_u32_ptr)0x021A14ADu)
#define DEX_OV298_NavGetHold          ((fn_u32_ptr)0x021A14F9u)
#define DEX_OV298_InfoOnMonChangeOrig ((fn_void_3ptr)0x021A2CD9u)
#define DEX_OV298_InfoPostInitOrig    ((fn_void_3ptr)0x021A3129u)
#define DEX_OV298_BlendStartOut       ((fn_void_ptr)0x0219FE65u)
#define DEX_OV298_InfoEndHookOrig     ((fn_void_3ptr)0x021A3125u)

// Overlay 302 (Zukan Top Controller)
#define DEX_OV302_FreeList            ((fn_void_ptr)0x021AD01Du)
#define DEX_OV302_FreeHabitatList     ((fn_void_ptr)0x021AD031u)
#define DEX_OV302_BuildDexList        ((fn_u32_ptr_ptr_u32)0x021AD625u)
#define DEX_HEAPID_POKEDEX            0x69u

// Resident ROM TM Move-ID tables
#define ARM9_STD_TM_MOVE_TBL          ((const uint16_t*)0x02090C84u)
#define AL4_EXT_TM_TBL                ((const ExtTmEntry*)0x0221417Au)
#define AL8_EXT_TM_TBL                ((const ExtTmEntry*)0x02242C60u)
#define EXT_TM_BASE_COUNT             100u
#define EXT_TM_MAX_COUNT              105u

// NARC Archive IDs (verified in ARM9 ARC table @ 0x02099A20)
#define ARC_MSG_SYSTEM    2u    // a/0/0/2
#define ARC_PERSONAL      16u   // a/0/1/6
#define ARC_LEARNSETS     18u   // a/0/1/8
#define ARC_EVOLUTIONS    19u   // a/0/1/9
#define ARC_WAZADATA      21u   // a/0/2/1 (raw 36-byte move data: preserves acc==101 always-hit!)
#define ARC_ITEM_MISC     25u   // a/0/2/5 ([1687] = TML1 extended TM96-199 + HM07)
#define ARC_SCRIPT_MISC   65u   // a/0/6/5 ([1017] = SCN1 Mega / Primal / Ultra table)
#define ARC_TYPE_ICONS    82u   // a/0/8/2 ([33] NCLR, [34..51] Types, [56..58] Categories, [61/64] CellAnim)
#define ARC_EGG_MOVES     124u  // a/1/2/4

// File / Bank IDs
#define BANK_ITEM_NAMES      64u
#define BANK_SPECIES_NAMES   90u
#define BANK_ABILITY_NAMES   374u
#define BANK_MOVE_DESCS      402u
#define BANK_MOVE_NAMES      403u
#define MEGA_TABLE_FILE_IDX  1017u
#define MEGA_TABLE_START_OFS 6156u   // 0x180C inside SCN1 container a/0/6/5[1017]
#define MEGA_TABLE_END_OFS   8586u   // 0x218A (135 x 18-byte records)
#define TML1_FILE_IDX        1687u
#define ICON_PLTT_DAT_ID     33u
#define ICON_MAIN_PAL_OFS    0x40u  // byte offset passed to PLTT_RegisterEx for MAIN OBJ
#define ICON_MAIN_PAL_COLORS (3u * 16u)
#define ICON_NCLR_DATA_OFS   0x28u  // RLCN header + TTLP section header (uncompressed)
#define MAIN_OBJ_PLTT_VRAM   ((volatile uint16_t*)0x05000200u)
#define BLEND_PLANE_OBJ      0x10u
#define ICON_CELL_DAT_ID     61u     // mapping mode 2 (OBJ_1D_64K), center-anchored (-16, -8)
#define ICON_ANIM_DAT_ID     64u

// Key masks (NDS keypad)
#define KEY_A       0x0001u
#define KEY_B       0x0002u
#define KEY_SELECT  0x0004u
#define KEY_START   0x0008u
#define KEY_RIGHT   0x0010u
#define KEY_LEFT    0x0020u
#define KEY_UP      0x0040u
#define KEY_DOWN    0x0080u
#define KEY_R       0x0100u
#define KEY_L       0x0200u
#define KEY_X       0x0400u
#define KEY_Y       0x0800u

// SE IDs matching OV 298 InfoTab click & denied beep sounds
#define SE_DEX_CLICK  0x054Au
#define SE_DEX_BEEP   0x0557u

#define EVO_FLAG_MEGA      0x01u
#define EVO_FLAG_EXPLICIT  0x02u
#define EVO_FLAG_PREEVO    0x04u
#define EVO_FLAG_BASEFORM   0x08u
#define EVO_FLAG_SEEN       0x10u
#define EVO_FLAG_SKIP_STAGE 0x20u

// Nav bar tab indices (0=INFO, 1=AREA, 2=CRY, 3=FORMS, 4=MOVES, 5=NONE)
#define NAV_TAB_INFO   0u
#define NAV_TAB_AREA   1u
#define NAV_TAB_CRY    2u
#define NAV_TAB_FORMS  3u
#define NAV_TAB_MOVES  4u
#define NAV_TAB_NONE   5u

// Appended MOVES button sprite animations in a/1/5/7[13, 28, 45]
#define MOVES_ANIM_NORMAL  31u
#define MOVES_ANIM_PRESSED 32u

// BG frames & palette slots
#define TOP_BG_FRAME   6u    // SUB BG2 (Top physical screen)
#define BTM_BG_FRAME   2u    // MAIN BG2 (Bottom touch screen, above y=168..191 nav bar)
#define PANEL_PAL_SLOT 12u

// Native BW2 Pokédex 16-Color Palette (sampled directly from vanilla Pokédex INFO screen!)
#define COL_CLEAR      0u   // Transparent
#define COL_GRID_RED   1u   // Vanilla Pokédex crimson grid fill (#BA2010)
#define COL_GRID_LINE  2u   // Vanilla Pokédex crimson grid 1px seam (#821808)
#define COL_CARD_LIGHT 3u   // Vanilla Pokédex warm-neutral paper card (#EBEBEB)
#define COL_CARD_LINE  4u   // Vanilla Pokédex subtle paper 8x8 grid (#DBDBDB)
#define COL_CHARCOAL   5u   // Vanilla Pokédex dark charcoal box/rail/ribbon (#383838)
#define COL_INK        6u   // High-contrast primary dark ink on paper (#242424)
#define COL_TEXT_SH    7u   // Soft neutral shadow on paper & silver bevel (#B8B8B8)
#define COL_BLACK      8u   // Vanilla Pokédex crisp 1px outlines & header bar (#181818)
#define COL_WHITE      9u   // Vanilla Pokédex crisp white text on charcoal (#FBFBFB)
#define COL_YELLOW     10u  // Vanilla Pokédex gold chamfer & accents (#F7BE18)
#define COL_CRIMSON    11u  // High-contrast crimson (4x weak, HA, low stat, ///) (#C82018)
#define COL_ORANGE     12u  // High-contrast burnt orange (2x weak, mid stat) (#D06810)
#define COL_GREEN      13u  // High-contrast green (good stat) (#289838)
#define COL_BLUE       14u  // High-contrast cobalt (elite stat, Mega) (#2070C8)
#define COL_CHAR_LIGHT 15u  // High-contrast dark-slate subtext on paper (#545458)

#define MOVES_ROWS_PER_PAGE  6u
#define MOVES_SUB_LEVELUP    0u
#define MOVES_SUB_TMHM       1u
#define MOVES_SUB_EGG        2u
#define MOVES_SUB_TUTOR      3u

#define MAX_LV_MOVES    72u
#define MAX_EGG_MOVES   32u
#define MAX_TUT_MOVES   68u   // Holds all 7 Special + 60 Shard BW2 Move Tutor moves (fixes Mew!)
#define MAX_TM_MOVES    224u  // Holds all 101 std + 105 ext = 206 TMs/HMs (fixes Mew!)
#define MAX_EVO_ROWS    12u
#define MAX_EVO_CHAIN   4u
#define MAX_EVO_JUMPS   16u
#define DEX_PREEVO_CAP  1600u
#define MAX_TOP_ICONS   14u   // Holds up to 11 Resistances + 3 Immunities simultaneously via native OAM!
#define MAX_BTM_ICONS   6u
#define CLGRP_INVALID   0xFFFFFFFFu

// Stack-allocated GFL_StrBuf (exact ARM9 header layout @ 0x02048548)
#define STRBUF_MAGIC  0xB6F8D2ECu
#define STRBUF_CAP    64u

typedef struct {
    uint16_t max_len;
    uint16_t len;
    uint32_t magic;
    uint16_t chars[STRBUF_CAP];
} LocalStrBuf;

typedef struct {
    int16_t  pos_x;
    int16_t  pos_y;
    uint16_t anmseq;
    uint8_t  softpri;
    uint8_t  bgpri;
} ClwkInitData;

typedef struct {
    uint16_t item_id;
    uint16_t move_id;
    uint16_t tm_num;
    uint16_t tml_idx;
} ExtTmEntry;

typedef struct {
    uint16_t species;
    uint16_t form;
    uint16_t egg_idx;
} EggFormEntry;

typedef struct {
    uint8_t  hp, atk, def, spe, spa, spd;
    uint8_t  type1, type2;
    uint8_t  catch_rate;
    uint8_t  form_cnt;
    uint16_t form_base;
    uint16_t abil1, abil2, abil_h;
    uint16_t ev_yield;
    uint16_t item_common;
    uint16_t item_rare;
    uint16_t item_dark;
    uint16_t base_exp;
    uint8_t  gender_ratio;
    uint8_t  hatch_cycles;
    uint8_t  base_friend;
    uint8_t  growth_rate;
    uint8_t  egg_group1;
    uint8_t  egg_group2;
    uint8_t  tut_special;
    uint8_t  tm_bits[13];
    uint32_t tut_driftveil;
    uint32_t tut_lentimas;
    uint32_t tut_humilau;
    uint32_t tut_nacrene;
} PersonalInfo;

typedef struct {
    uint8_t type;
    uint8_t category;
    uint8_t power;
    uint8_t accuracy; // Raw byte: 0 or >=101 means always-hit ("---")!
    uint8_t pp;
    int8_t  priority;
} MoveInfo;

typedef struct {
    uint16_t move_id;
    uint8_t  level;
    uint8_t  is_egg;
} MoveRow;

typedef struct {
    uint16_t move_id;
    uint16_t num;
    uint8_t  is_hm;
    uint8_t  pad;
} TmRow;

typedef struct {
    uint16_t move_id;
    uint16_t num;     // level (0=Evo), TM/HM number, 0 for Egg, or Tutor city (0..4)
    uint8_t  kind;    // 0=Level-Up, 1=TM, 2=HM, 3=Egg, 4=Tutor
    uint8_t  pad;
} UnifiedMoveEntry;

typedef struct {
    uint16_t target_sp;
    uint16_t method;
    uint16_t param;
    uint8_t  target_form;
    uint8_t  flags;   // bit 0: is_mega, bit 1: has_explicit_form, bit 2: is_pre_evo, bit 3: is_base_form
} EvoRow;

typedef struct {
    uint16_t sp;
    uint8_t  form;
    uint8_t  pad;
} EvoChainNode;

typedef struct {
    void*    chrbuf;
    uint16_t sizeX;
    uint16_t sizeY;
    uint16_t colSize;
    uint16_t pad;
} LocalBmpData;

typedef struct {
    uint16_t flags;
    uint8_t  frame;
    uint8_t  posX;
    uint8_t  posY;
    uint8_t  sizeX;
    uint8_t  sizeY;
    uint8_t  vSizeX;
    uint8_t  vSizeY;
    uint8_t  pltt;
    uint16_t chrPos;
    void*    bmp;
} LocalBmpWin;

typedef struct {
    uint8_t  top_ready;
    uint8_t  btm_ready;
    uint8_t  active;
    uint8_t  cache_valid;
    LocalBmpWin  win_top;
    LocalBmpData bmp_top;
    LocalBmpWin  win_btm;
    LocalBmpData bmp_btm;
    void*    font;
    void*    clact_unit;
    void*    msg_species;
    void*    msg_moves;
    void*    msg_move_descs;
    void*    msg_abils;
    void*    msg_items;
    void*    arc_personal;
    void*    arc_learnsets;
    void*    arc_evos;
    void*    arc_moves;
    void*    arc_egg;
    void*    arc_tml1;
    void*    arc_mega;
    void*    arc_icons;
    uint32_t mega_file_sz;
    uint32_t tml1_file_sz;
    uint16_t tml1_entries;
    uint16_t tml1_stride;
    uint16_t heap_id;
    uint16_t species;
    uint8_t  form;
    uint8_t  form_cnt;
    uint8_t  seen_form_cnt;
    uint8_t  seen_form_pos;
    uint8_t  evo_sel;        // Currently highlighted jump target in evo_jumps[]
    void*    zukan;
    uint8_t  move_subtab;
    uint8_t  move_page;
    uint8_t  move_sel;
    uint16_t cache_species;
    uint8_t  cache_form;
    uint8_t  evo_chain_cnt;
    uint8_t  evo_chain_cur;  // Index of current Pokémon inside evo_chain[]
    uint8_t  evo_tail_branches; // >1 if final displayed node branches into N evolutions
    uint8_t  evo_tail_all_seen; // 1 if all tail branch targets have been seen
    uint8_t  evo_has_mega;   // 1 if this evolution line has a seen Mega/Primal/Ultra form
    uint8_t  evo_jump_cnt;
    uint8_t  evo_modal;      // 1 when full-screen Top EVOLUTIONS browser is open (for 3+ branch lines like Eevee)
    uint8_t  evo_modal_top;  // Top visible scroll index inside EVOLUTIONS browser
    uint8_t  info_page;      // 0=Combat Overview (Stats/Abilities/Weak/Evo), 1=Matchups & Details (SELECT toggle)
    uint8_t  btm_icons_defer; // 1 until the MAIN icon palette has been darkened to the page's blend level
    uint8_t  icon_colors_ok;  // 1 once icon_colors holds the source NCLR colors
    int16_t  icon_ev;         // Blend EV last written into the MAIN icon palette (-1 = never)
    uint16_t icon_colors[ICON_MAIN_PAL_COLORS];
    // Native BW2 GFL_CLACT sprite handles for official a/0/8/2 Type & Category icons
    uint32_t pltt_sub;
    uint32_t pltt_main;
    uint32_t cell_icons;
    uint32_t cat_cgr_main[3];
    uint32_t top_cgr[MAX_TOP_ICONS];
    void*    top_clwk[MAX_TOP_ICONS];
    void*    btm_clwk[MAX_BTM_ICONS];
    // Per-(species, form) cached live ROM data (zero stack pressure & instant taps!)
    PersonalInfo cur_p;
    uint16_t lv_cnt;
    uint16_t egg_cnt;
    uint16_t tm_cnt;
    uint16_t tut_cnt;
    uint16_t evo_cnt;
    MoveRow  lv_cache[MAX_LV_MOVES];
    MoveRow  egg_cache[MAX_EGG_MOVES];
    TmRow    tm_cache[MAX_TM_MOVES];
    TmRow    tut_cache[MAX_TUT_MOVES];
    EvoRow   evo_cache[MAX_EVO_ROWS];
    EvoChainNode evo_chain[MAX_EVO_CHAIN];
    EvoRow   evo_jumps[MAX_EVO_JUMPS];
    UnifiedMoveEntry active_list[MAX_TM_MOVES];
    uint16_t active_cnt;
    uint16_t pad_end;
} DexPanelState;

static DexPanelState s_dex;

// Shared 24.5 KB 4bpp render scratch canvas in OV 302 BSS (0 bytes from Heap 0x95!)
static uint8_t s_canvas[32u * 24u * 32u] __attribute__((aligned(4)));

// Shared bounded I/O & text scratch in OV 302 BSS (keeps ARM9 stack usage < 400 bytes!)
static uint8_t  s_io_buf[540u] __attribute__((aligned(4))); // Exact multiple of 18B (30 Mega records)
static uint16_t s_desc_flat[224u];

// Persistent cross-tab state (survives InfoTab teardown/startup during INFO <-> MOVES switch)
static uint8_t  s_is_moves_tab = 0u;
static uint16_t s_form_species = 0u;
static uint8_t  s_form_override = 0u;
static uint8_t  s_form_has_override = 0u;
static void*    s_pokedex_work = 0; // Active OV 302 PokedexWork* (for promoting Habitat/Search jumps to National Dex)
static void*    s_nav_bar = 0;
static uint8_t  s_nav_has_prev_next = 1u;
static uint8_t  s_nav_modal_locked  = 0u;
static uint8_t  s_nav_unlock_pending = 0u;

// Build-time populated reverse pre-evolution map indexed by Personal/Evo entry (0..1599).
// Packed uint16_t: (pre_form << 11) | pre_species (0 if basic/root stage).
// Patched in-place into OV 302 .rodata from live a/0/1/6 + a/0/1/9 by build_patch.py / build_unwritten_base.py.
__attribute__((used, aligned(4)))
const uint16_t kDexPreEvoTable[DEX_PREEVO_CAP] = { 0x5052u, 0x4556u };

// Exact regional/alternate form Egg Move index table matching a/2/9/6[58]+0x1474 (verified by verify_rom.py!)
static const EggFormEntry kEggFormTable[50] = {
    {   19u,  1u, 1086u }, {   20u,  1u, 1086u }, {   27u,  1u, 1087u }, {   28u,  1u, 1087u },
    {   37u,  1u, 1088u }, {   38u,  1u, 1088u }, {   50u,  1u, 1089u }, {   51u,  1u, 1089u },
    {   52u,  1u, 1090u }, {   52u,  2u, 1091u }, {   53u,  1u, 1090u }, {   58u,  1u, 1092u },
    {   59u,  1u, 1092u }, {   74u,  1u, 1093u }, {   75u,  1u, 1093u }, {   76u,  1u, 1093u },
    {   77u,  1u, 1094u }, {   78u,  1u, 1094u }, {   79u,  1u, 1095u }, {   80u,  1u, 1095u },
    {   83u,  1u, 1096u }, {   88u,  1u, 1097u }, {   89u,  1u, 1097u }, {  100u,  1u, 1098u },
    {  101u,  1u, 1098u }, {  128u,  1u, 1099u }, {  128u,  2u, 1100u }, {  128u,  3u, 1101u },
    {  194u,  1u, 1102u }, {  199u,  1u, 1095u }, {  211u,  1u, 1103u }, {  215u,  1u, 1104u },
    {  222u,  1u, 1105u }, {  263u,  1u, 1106u }, {  264u,  1u, 1106u }, {  550u,  2u, 1107u },
    {  554u,  1u, 1108u }, {  555u,  2u, 1108u }, {  562u,  1u, 1109u }, {  570u,  1u, 1110u },
    {  571u,  1u, 1110u }, {  618u,  1u, 1111u }, {  929u,  1u, 1112u }, {  929u,  2u, 1113u },
    {  929u,  3u, 1114u }, {  930u,  1u, 1115u }, {  930u,  2u, 1116u }, {  930u,  3u, 1117u },
    {  941u,  1u, 1118u }, {  941u,  2u, 1119u },
};

// Native BW2 Pokédex 16-color BGR555 palette (exact match to vanilla Pokédex bottom screen!)
static const uint16_t kDexPanelPal[16] = {
    0x0000u,                       // 0: COL_CLEAR
    DEX_RGB555(186, 32, 16),       // 1: COL_GRID_RED   (exact vanilla Pokédex crimson grid)
    DEX_RGB555(130, 24, 8),        // 2: COL_GRID_LINE  (exact vanilla Pokédex grid seam)
    DEX_RGB555(235, 235, 235),     // 3: COL_CARD_LIGHT (exact vanilla Pokédex paper)
    DEX_RGB555(219, 219, 219),     // 4: COL_CARD_LINE  (exact vanilla Pokédex paper grid)
    DEX_RGB555(56, 56, 56),        // 5: COL_CHARCOAL   (exact vanilla Pokédex charcoal)
    DEX_RGB555(36, 36, 36),        // 6: COL_INK        (crisp dark ink on paper)
    DEX_RGB555(184, 184, 184),     // 7: COL_TEXT_SH    (soft neutral paper shadow / bevel)
    DEX_RGB555(24, 24, 24),        // 8: COL_BLACK      (exact vanilla Pokédex 1px border)
    DEX_RGB555(251, 251, 251),     // 9: COL_WHITE      (exact vanilla Pokédex white)
    DEX_RGB555(247, 190, 24),      // 10: COL_YELLOW    (exact vanilla Pokédex gold)
    DEX_RGB555(200, 32, 24),       // 11: COL_CRIMSON   (bold 4x weak / HA / low stat / red ///)
    DEX_RGB555(208, 104, 16),      // 12: COL_ORANGE    (bold 2x weak / mid stat)
    DEX_RGB555(40, 152, 56),       // 13: COL_GREEN     (bold good stat)
    DEX_RGB555(32, 112, 200),      // 14: COL_BLUE      (bold elite stat / Mega)
    DEX_RGB555(84, 84, 88),        // 15: COL_CHAR_LIGHT (readable dark-slate subtext)
};

static const char* const kTypeShort[18] = {
    "NRM", "FGT", "FLY", "PSN", "GRD", "RCK",
    "BUG", "GHO", "STL", "FIR", "WTR", "GRS",
    "ELC", "PSY", "ICE", "DRG", "DRK", "FAI"
};

static const char* const kStatLabels[6] = {
    "HP", "Attack", "Defense", "Sp. Atk", "Sp. Def", "Speed"
};

// Exact BW2/BB2 Move Tutor tables (verified bit-for-bit against OV 36 @ 0x021D0BD4 & a/0/1/6[0x38..0x4B])
static const uint16_t kTutorSpecial[7] = {
    518u, 519u, 520u, 338u, 307u, 308u, 434u
};
static const uint16_t kTutorDriftveil[15] = {
    450u, 343u, 162u, 530u, 324u, 442u, 402u, 529u, 340u, 67u, 441u, 253u, 9u, 7u, 8u
};
static const uint16_t kTutorLentimas[17] = {
    277u, 335u, 414u, 492u, 356u, 393u, 334u, 387u, 276u, 527u, 196u, 401u, 399u, 428u, 406u, 304u, 231u
};
static const uint16_t kTutorHumilau[13] = {
    20u, 173u, 282u, 235u, 257u, 272u, 215u, 366u, 143u, 220u, 202u, 409u, 355u
};
static const uint16_t kTutorNacrene[15] = {
    380u, 388u, 180u, 495u, 270u, 271u, 478u, 472u, 283u, 200u, 278u, 289u, 446u, 214u, 285u
};
static const char* const kTutorCityNames[5] = {
    "Special Tutor", "Driftveil", "Lentimas", "Humilau", "Nacrene"
};
static const char* const kEggGroupNames[16] = {
    "None", "Monster", "Water 1", "Bug", "Flying", "Field", "Fairy", "Grass",
    "Human-Like", "Water 3", "Mineral", "Amorphous", "Water 2", "Ditto", "Dragon", "Undiscovered"
};
static const char* const kGrowthRateNames[6] = {
    "Med. Fast", "Erratic", "Fluctuating", "Med. Slow", "Fast", "Slow"
};

// Gen 6+ 18x18 Type Effectiveness Chart (row = attacking type, col = defending type)
static const uint8_t kTypeChart[18][18] = {
    //        Nrm Fgt Fly Psn Grd Rck Bug Gho Stl Fir Wtr Grs Elc Psy Ice Drg Drk Fai
    /* Nrm */ { 2,  2,  2,  2,  2,  1,  2,  0,  1,  2,  2,  2,  2,  2,  2,  2,  2,  2 },
    /* Fgt */ { 4,  2,  1,  1,  2,  4,  1,  0,  4,  2,  2,  2,  2,  1,  4,  2,  4,  1 },
    /* Fly */ { 2,  4,  2,  2,  2,  1,  4,  2,  1,  2,  2,  4,  1,  2,  2,  2,  2,  2 },
    /* Psn */ { 2,  2,  2,  1,  1,  1,  2,  1,  0,  2,  2,  4,  2,  2,  2,  2,  2,  4 },
    /* Grd */ { 2,  2,  0,  4,  2,  4,  1,  2,  4,  4,  2,  1,  4,  2,  2,  2,  2,  2 },
    /* Rck */ { 2,  1,  4,  2,  1,  2,  4,  2,  1,  4,  2,  2,  2,  2,  4,  2,  2,  2 },
    /* Bug */ { 2,  1,  1,  1,  2,  2,  2,  1,  1,  1,  2,  4,  2,  4,  2,  2,  4,  1 },
    /* Gho */ { 0,  2,  2,  2,  2,  2,  2,  4,  2,  2,  2,  2,  2,  4,  2,  2,  1,  2 },
    /* Stl */ { 2,  2,  2,  2,  2,  4,  2,  2,  1,  1,  1,  2,  1,  2,  4,  2,  2,  4 },
    /* Fir */ { 2,  2,  2,  2,  2,  1,  4,  2,  4,  1,  1,  4,  2,  2,  4,  1,  2,  2 },
    /* Wtr */ { 2,  2,  2,  2,  4,  4,  2,  2,  2,  4,  1,  1,  2,  2,  2,  1,  2,  2 },
    /* Grs */ { 2,  2,  1,  1,  4,  4,  1,  2,  1,  1,  4,  1,  2,  2,  2,  1,  2,  2 },
    /* Elc */ { 2,  2,  4,  2,  0,  2,  2,  2,  2,  2,  4,  1,  1,  2,  2,  1,  2,  2 },
    /* Psy */ { 2,  4,  2,  4,  2,  2,  2,  2,  1,  2,  2,  2,  2,  1,  2,  2,  0,  2 },
    /* Ice */ { 2,  2,  4,  2,  4,  2,  2,  2,  1,  1,  1,  4,  2,  2,  1,  4,  2,  2 },
    /* Drg */ { 2,  2,  2,  2,  2,  2,  2,  2,  1,  2,  2,  2,  2,  2,  2,  4,  2,  0 },
    /* Drk */ { 2,  1,  2,  2,  2,  2,  2,  4,  2,  2,  2,  2,  2,  4,  2,  2,  1,  1 },
    /* Fai */ { 2,  4,  2,  1,  2,  2,  2,  2,  1,  1,  2,  2,  2,  2,  2,  4,  4,  2 },
};

// ============================================================================
// Low-Level Freestanding Helpers
// ============================================================================

static void zero_bytes(void* dst, uint32_t n) {
    uint8_t* p = (uint8_t*)dst;
    for (uint32_t i = 0u; i < n; i++) p[i] = 0u;
}

static uint32_t udiv_small(uint32_t num, uint32_t den) {
    if (den == 0u) return 0u;
    return DEX_ARM_UDiv(num, den);
}

static uint32_t get_arc_file_count(void* arc) {
    if (!arc) return 0u;
    return *(const uint16_t*)((const uint8_t*)arc + 0x4Eu);
}

static uint32_t get_msg_str_count(void* msg_data) {
    if (!msg_data) return 0u;
    const uint8_t* hdr = *(const uint8_t* const*)msg_data;
    if (!hdr) return 0u;
    return *(const uint16_t*)(hdr + 2u);
}

static void sb_init(LocalStrBuf* sb) {
    sb->max_len = STRBUF_CAP;
    sb->len = 0u;
    sb->magic = STRBUF_MAGIC;
    sb->chars[0] = 0xFFFFu;
}

static void sb_push(LocalStrBuf* sb, uint16_t ch) {
    if (sb->len + 1u < sb->max_len) {
        sb->chars[sb->len++] = ch;
        sb->chars[sb->len] = 0xFFFFu;
    }
}

static void sb_append_ascii(LocalStrBuf* sb, const char* s) {
    if (!s) return;
    while (*s) {
        sb_push(sb, (uint16_t)(uint8_t)(*s));
        s++;
    }
}

static void sb_append_u32(LocalStrBuf* sb, uint32_t val) {
    uint16_t tmp[12];
    uint32_t n = 0u;
    if (val == 0u) {
        sb_push(sb, (uint16_t)'0');
        return;
    }
    while (val > 0u && n < 12u) {
        uint32_t q = udiv_small(val, 10u);
        uint32_t r = val - q * 10u;
        tmp[n++] = (uint16_t)('0' + r);
        val = q;
    }
    while (n > 0u) {
        sb_push(sb, tmp[--n]);
    }
}

static void sb_append_u32_pad(LocalStrBuf* sb, uint32_t val, uint32_t width, uint16_t pad_ch) {
    uint32_t digits = 1u;
    if (val >= 100u) digits = 3u;
    else if (val >= 10u) digits = 2u;
    while (digits < width) {
        sb_push(sb, pad_ch);
        digits++;
    }
    sb_append_u32(sb, val);
}

static void sb_append_msg(LocalStrBuf* sb, void* msg_data, uint32_t str_id, uint32_t max_chars) {
    if (!msg_data) return;
    uint32_t str_cnt = get_msg_str_count(msg_data);
    if (str_id >= str_cnt) return;
    void* loaded = DEX_MsgDataLoadStrBufNew(msg_data, str_id);
    if (!loaded) return;
    uint16_t len = *(const uint16_t*)((const uint8_t*)loaded + 2u);
    const uint16_t* chars = (const uint16_t*)((const uint8_t*)loaded + 8u);
    uint32_t written = 0u;
    for (uint32_t i = 0u; i < len && written < max_chars; i++) {
        uint16_t c = chars[i];
        if (c == 0xFFFFu) break;
        if (c == 0xFFFEu || c == 0xF000u) {
            if (c == 0xF000u && i + 2u < len) {
                uint16_t argc = chars[i + 2u];
                i += 2u + argc;
            }
            continue;
        }
        sb_push(sb, c);
        written++;
    }
    DEX_StrBufFree(loaded);
}

// Pixel-measured truncation with clean "..." ellipsis so no long ability/move/evo ever clips!
static void sb_fit_width(LocalStrBuf* sb, uint32_t max_w) {
    if (!s_dex.font || max_w == 0u) return;
    if (DEX_Font_GetWidth(sb, s_dex.font, 0u) <= max_w) return;

    while (sb->len > 1u) {
        sb->len--;
        sb->chars[sb->len] = 0xFFFFu;
        // Trim trailing space before adding "..."
        while (sb->len > 1u && sb->chars[sb->len - 1u] == (uint16_t)' ') {
            sb->len--;
            sb->chars[sb->len] = 0xFFFFu;
        }
        if (sb->len + 3u < sb->max_len) {
            uint16_t saved_len = sb->len;
            sb_push(sb, (uint16_t)'.');
            sb_push(sb, (uint16_t)'.');
            sb_push(sb, (uint16_t)'.');
            if (DEX_Font_GetWidth(sb, s_dex.font, 0u) <= max_w) return;
            sb->len = saved_len;
            sb->chars[sb->len] = 0xFFFFu;
        }
    }
}

// ============================================================================
// Native 5-Tab Bottom Navigation Bar Helpers (OV 298)
// Visual tab order: [0: INFO (btn 6)] [1: AREA (btn 5)] [4: MOVES (btn 2)]
//                   [2: CRY  (btn 4)] [3: FORMS (btn 3)]
// ============================================================================

static uint32_t nav_tab_to_btn(uint32_t tab_idx) {
    switch (tab_idx) {
        case NAV_TAB_INFO:  return 6u;
        case NAV_TAB_AREA:  return 5u;
        case NAV_TAB_CRY:   return 4u;
        case NAV_TAB_FORMS: return 3u;
        case NAV_TAB_MOVES: return 2u;
        default:            return 9u;
    }
}

static uint32_t nav_ret_to_btn(uint32_t ret_id) {
    switch (ret_id) {
        case 6u: case 15u: return 6u;
        case 7u: case 16u: return 5u;
        case 8u: case 17u: return 4u;
        case 9u: case 18u: return 3u;
        case 5u: case 14u: return 2u;
        default:           return 9u;
    }
}

static uint32_t nav_ret_to_tab(uint32_t ret_id) {
    switch (ret_id) {
        case 6u: case 15u: return NAV_TAB_INFO;
        case 7u: case 16u: return NAV_TAB_AREA;
        case 8u: case 17u: return NAV_TAB_CRY;
        case 9u: case 18u: return NAV_TAB_FORMS;
        case 5u: case 14u: return NAV_TAB_MOVES;
        default:           return NAV_TAB_NONE;
    }
}

static uint32_t nav_get_btn_id(void* nav_bar, uint32_t btn_idx) {
    const uint8_t* nb = (const uint8_t*)nav_bar;
    const uint32_t* def_ptr = *(const uint32_t* const*)(nb + 0x68u + btn_idx * 8u);
    return def_ptr ? *def_ptr : 0u;
}

// Dynamically center all visible nav tabs (5-tab, 4-tab AREA-hidden, 4-tab FORMS-hidden, or 3-tab!)
static void nav_recenter_visible_tabs(void* nav_bar) {
    if (!nav_bar) return;
    uint8_t* nb = (uint8_t*)nav_bar;
    void* mgr = *(void**)(nb + 0x2Cu);
    if (!mgr) return;

    static const uint8_t kOrderBtns[5] = { 6u, 5u, 2u, 4u, 3u }; // INFO, AREA, MOVES, CRY, FORMS
    uint8_t vis_btns[5];
    uint32_t vis_cnt = 0u;
    for (uint32_t i = 0u; i < 5u; i++) {
        uint32_t b = kOrderBtns[i];
        if (DEX_OV298_NavBtnIsVisible(mgr, nav_get_btn_id(nav_bar, b))) {
            vis_btns[vis_cnt++] = (uint8_t)b;
        }
    }
    if (vis_cnt == 0u || vis_cnt > 5u) return;

    // 5 tabs -> x=48..176; 4 tabs -> x=64..160; 3 tabs -> x=80..144 (each button is 32px wide)
    uint32_t start_x = 128u - vis_cnt * 16u;
    for (uint32_t i = 0u; i < vis_cnt; i++) {
        uint16_t pos[2];
        pos[0] = (uint16_t)(start_x + i * 32u);
        pos[1] = 168u;
        DEX_OV298_NavBtnSetPos(mgr, nav_get_btn_id(nav_bar, vis_btns[i]), pos);
    }
}

static void nav_start_pulse_impl(void* nav_bar) {
    uint8_t* nb = (uint8_t*)nav_bar;
    uint32_t pulse_tab = *(const uint32_t*)(nb + 0x18u);
    uint32_t btn_idx = nav_tab_to_btn(pulse_tab);
    if (btn_idx == 9u) return;
    void* mgr = *(void**)(nb + 0x2Cu);
    if (!mgr) return;
    void* clact = DEX_OV298_NavBtnGetClact(mgr, nav_get_btn_id(nav_bar, btn_idx));
    if (clact) {
        DEX_CLACT_SetPlttNo(clact, 2u, 0u);
    }
}

static void nav_stop_pulse_impl(void* nav_bar) {
    uint8_t* nb = (uint8_t*)nav_bar;
    uint32_t pulse_tab = *(const uint32_t*)(nb + 0x18u);
    uint32_t btn_idx = nav_tab_to_btn(pulse_tab);
    if (btn_idx == 9u) return;
    void* mgr = *(void**)(nb + 0x2Cu);
    if (!mgr) return;
    void* clact = DEX_OV298_NavBtnGetClact(mgr, nav_get_btn_id(nav_bar, btn_idx));
    if (clact) {
        DEX_CLACT_SetPlttNo(clact, 0u, 0u);
    }
    *(uint32_t*)(nb + 0x18u) = NAV_TAB_NONE;
}

static void nav_set_tab_impl(void* nav_bar, uint32_t tab_idx) {
    uint8_t* nb = (uint8_t*)nav_bar;
    nav_recenter_visible_tabs(nav_bar);
    if (*(const uint32_t*)(nb + 0x10u) != 0u) return;

    uint32_t prev_pulse = *(const uint32_t*)(nb + 0x18u);
    uint32_t restore = 0u;
    *(uint32_t*)(nb + 0x14u) = tab_idx;
    if (tab_idx == prev_pulse) {
        *(uint32_t*)(nb + 0x18u) = NAV_TAB_NONE;
        restore = 1u;
    }
    nav_stop_pulse_impl(nav_bar);
    nav_start_pulse_impl(nav_bar);
    if (restore) {
        *(uint32_t*)(nb + 0x18u) = prev_pulse;
    }
}

// ============================================================================
// Native BW2 Type & Category OAM Sprite Manager (a/0/8/2[33..64])
// ============================================================================

static void init_icon_handles(void) {
    s_dex.pltt_sub   = CLGRP_INVALID;
    s_dex.pltt_main  = CLGRP_INVALID;
    s_dex.cell_icons = CLGRP_INVALID;
    for (uint32_t i = 0u; i < 3u; i++) s_dex.cat_cgr_main[i] = CLGRP_INVALID;
    for (uint32_t i = 0u; i < MAX_TOP_ICONS; i++) {
        s_dex.top_cgr[i]  = CLGRP_INVALID;
        s_dex.top_clwk[i] = 0;
    }
    for (uint32_t i = 0u; i < MAX_BTM_ICONS; i++) {
        s_dex.btm_clwk[i] = 0;
    }
}

static void clear_top_icons(void) {
    for (uint32_t i = 0u; i < MAX_TOP_ICONS; i++) {
        if (s_dex.top_clwk[i]) {
            DEX_CLACT_WK_Remove(s_dex.top_clwk[i]);
            s_dex.top_clwk[i] = 0;
        }
        if (s_dex.top_cgr[i] != CLGRP_INVALID) {
            DEX_CLGRP_CGR_Release(s_dex.top_cgr[i]);
            s_dex.top_cgr[i] = CLGRP_INVALID;
        }
    }
}

static void clear_btm_icons(void) {
    for (uint32_t i = 0u; i < MAX_BTM_ICONS; i++) {
        if (s_dex.btm_clwk[i]) {
            DEX_CLACT_WK_Remove(s_dex.btm_clwk[i]);
            s_dex.btm_clwk[i] = 0;
        }
    }
}

static void set_btm_icons_visible(uint32_t vis) {
    for (uint32_t i = 0u; i < MAX_BTM_ICONS; i++) {
        if (s_dex.btm_clwk[i]) {
            DEX_CLACT_SetVisible(s_dex.btm_clwk[i], vis);
        }
    }
}

static void release_all_icon_resources(void) {
    clear_top_icons();
    clear_btm_icons();
    for (uint32_t i = 0u; i < 3u; i++) {
        if (s_dex.cat_cgr_main[i] != CLGRP_INVALID) {
            DEX_CLGRP_CGR_Release(s_dex.cat_cgr_main[i]);
            s_dex.cat_cgr_main[i] = CLGRP_INVALID;
        }
    }
    if (s_dex.cell_icons != CLGRP_INVALID) {
        DEX_CLGRP_CELLANIM_Release(s_dex.cell_icons);
        s_dex.cell_icons = CLGRP_INVALID;
    }
    if (s_dex.pltt_sub != CLGRP_INVALID) {
        DEX_CLGRP_PLTT_Release(s_dex.pltt_sub);
        s_dex.pltt_sub = CLGRP_INVALID;
    }
    if (s_dex.pltt_main != CLGRP_INVALID) {
        DEX_CLGRP_PLTT_Release(s_dex.pltt_main);
        s_dex.pltt_main = CLGRP_INVALID;
    }
    if (s_dex.arc_icons) {
        DEX_ArcFreeHandle(s_dex.arc_icons);
        s_dex.arc_icons = 0;
    }
}

static void setup_icon_resources(void) {
    init_icon_handles();
    if (!s_dex.clact_unit) return;
    s_dex.arc_icons = DEX_ArcCreateHandle(ARC_TYPE_ICONS, s_dex.heap_id);
    if (!s_dex.arc_icons) return;

    s_dex.cell_icons = DEX_CLGRP_CELLANIM_Register(s_dex.arc_icons, ICON_CELL_DAT_ID, ICON_ANIM_DAT_ID, s_dex.heap_id);
    if (s_dex.cell_icons == CLGRP_INVALID) return;

    // SUB (Top Screen, vramType = 1) palette for Type icons (INFO Weaknesses + MOVES Inspector) & Category icon
    s_dex.pltt_sub = DEX_CLGRP_PLTT_RegisterEx(s_dex.arc_icons, ICON_PLTT_DAT_ID, 1u, 0x40u, 0u, 3u, s_dex.heap_id);

    // MAIN (Bottom Screen, vramType = 0) palette + 3 static Category CGRs (Status / Physical / Special)
    if (s_is_moves_tab) {
        s_dex.pltt_main = DEX_CLGRP_PLTT_RegisterEx(s_dex.arc_icons, ICON_PLTT_DAT_ID, 0u, ICON_MAIN_PAL_OFS, 0u, 3u, s_dex.heap_id);
        if (s_dex.pltt_main != CLGRP_INVALID) {
            // Keep the source colors so tab fades can darken only these palettes
            // (the touch bar shares MAIN OBJ and must stay lit).
            uint8_t hdr[ICON_NCLR_DATA_OFS];
            DEX_ArcLoadDataOfs(s_dex.arc_icons, ICON_PLTT_DAT_ID, 0u, sizeof(hdr), hdr);
            if (hdr[0x10] == 'T' && hdr[0x11] == 'T' && hdr[0x12] == 'L' && hdr[0x13] == 'P' &&
                hdr[0x24] == 0x10u && hdr[0x25] == 0u && hdr[0x26] == 0u && hdr[0x27] == 0u) {
                DEX_ArcLoadDataOfs(s_dex.arc_icons, ICON_PLTT_DAT_ID, ICON_NCLR_DATA_OFS,
                                   sizeof(s_dex.icon_colors), s_dex.icon_colors);
                s_dex.icon_colors_ok = 1u;
            }
            s_dex.icon_ev = -1;
            for (uint32_t c = 0u; c < 3u; c++) {
                uint32_t dat_id = DEX_CatIcon_GetCgrDatId(c);
                s_dex.cat_cgr_main[c] = DEX_CLGRP_CGR_Register(s_dex.arc_icons, dat_id, 0u, 0u, s_dex.heap_id);
            }
        }
    }
}

// Spawn one official 32x16 native icon on TOP screen (SUB, surface=1) at top-left (left_x, top_y).
// Note: a/0/8/2[61] NCER is center-anchored (-16, -8), so center = (left_x + 16, top_y + 8).
static uint32_t add_top_icon(uint32_t dat_id, uint32_t pal_no, int32_t left_x, int32_t top_y) {
    if (!s_dex.clact_unit || !s_dex.arc_icons ||
        s_dex.pltt_sub == CLGRP_INVALID || s_dex.cell_icons == CLGRP_INVALID) {
        return 0u;
    }
    uint32_t slot = MAX_TOP_ICONS;
    for (uint32_t i = 0u; i < MAX_TOP_ICONS; i++) {
        if (!s_dex.top_clwk[i]) { slot = i; break; }
    }
    if (slot >= MAX_TOP_ICONS) return 0u;

    uint32_t cgr = DEX_CLGRP_CGR_Register(s_dex.arc_icons, dat_id, 0u, 1u, s_dex.heap_id);
    if (cgr == CLGRP_INVALID) return 0u;

    ClwkInitData wk;
    wk.pos_x   = (int16_t)(left_x + 16);
    wk.pos_y   = (int16_t)(top_y + 8);
    wk.anmseq  = 0u;
    wk.softpri = 0u;
    wk.bgpri   = 1u;
    void* clwk = DEX_CLACT_WK_Create(s_dex.clact_unit, cgr, s_dex.pltt_sub, s_dex.cell_icons, &wk, 1u, s_dex.heap_id);
    if (!clwk) {
        DEX_CLGRP_CGR_Release(cgr);
        return 0u;
    }
    DEX_CLACT_SetPlttNo(clwk, pal_no, 1u);
    DEX_CLACT_SetBgPri(clwk, 1u);
    DEX_CLACT_SetAutoAnm(clwk, 0u);
    DEX_CLACT_SetVisible(clwk, 1u);
    s_dex.top_cgr[slot]  = cgr;
    s_dex.top_clwk[slot] = clwk;
    return 1u;
}

static uint32_t add_top_type_icon(uint32_t type_id, int32_t left_x, int32_t vis_top_y) {
    if (type_id >= 18u) type_id = 0u;
    // Type icon NCGR has 2px transparent top margin (visible 32x12 sits at rows 2..13)
    return add_top_icon(DEX_TypeIcon_GetCgrDatId(type_id), DEX_TypeIcon_GetPlttNo(type_id), left_x, vis_top_y - 2);
}

static uint32_t add_top_cat_icon(uint32_t cat_id, int32_t left_x, int32_t vis_top_y) {
    if (cat_id > 2u) cat_id = 0u;
    // Category icon NCGR has 1px transparent top margin (visible 28x14 sits at rows 1..14)
    return add_top_icon(DEX_CatIcon_GetCgrDatId(cat_id), DEX_CatIcon_GetPlttNo(cat_id), left_x, vis_top_y - 1);
}

// Spawn one official 28x14 Category icon on BOTTOM screen (MAIN, surface=0) using pre-loaded static CGR!
static uint32_t set_btm_cat_icon(uint32_t slot, uint32_t cat_id, int32_t left_x, int32_t vis_top_y) {
    if (slot >= MAX_BTM_ICONS || cat_id > 2u) return 0u;
    if (!s_dex.clact_unit || s_dex.pltt_main == CLGRP_INVALID ||
        s_dex.cell_icons == CLGRP_INVALID || s_dex.cat_cgr_main[cat_id] == CLGRP_INVALID) {
        return 0u;
    }
    ClwkInitData wk;
    wk.pos_x   = (int16_t)(left_x + 16);
    wk.pos_y   = (int16_t)(vis_top_y - 1 + 8);
    wk.anmseq  = 0u;
    wk.softpri = 0u;
    wk.bgpri   = 1u;
    void* clwk = DEX_CLACT_WK_Create(s_dex.clact_unit, s_dex.cat_cgr_main[cat_id],
                                     s_dex.pltt_main, s_dex.cell_icons, &wk, 0u, s_dex.heap_id);
    if (!clwk) return 0u;
    DEX_CLACT_SetPlttNo(clwk, DEX_CatIcon_GetPlttNo(cat_id), 1u);
    DEX_CLACT_SetBgPri(clwk, 1u);
    DEX_CLACT_SetAutoAnm(clwk, 0u);
    DEX_CLACT_SetVisible(clwk, s_dex.btm_icons_defer ? 0u : 1u);
    s_dex.btm_clwk[slot] = clwk;
    return 1u;
}

// ============================================================================
// Pixel-Authentic Gen 5 BW2 Pokédex Drawing Primitives
// ============================================================================

static void fill_rect(void* bmp, uint32_t x, uint32_t y, uint32_t w, uint32_t h, uint32_t col) {
    if (w == 0u || h == 0u) return;
    DEX_BitmapFillArea(bmp, x, y, w, h, col);
}

static void draw_text_sb(void* bmp, int32_t x, int32_t y, const LocalStrBuf* sb, uint32_t fg, uint32_t sh) {
    if (!s_dex.font) return;
    uint32_t col = DEX_PRINTSYS_LSB(fg, sh, 0u);
    DEX_PRINTSYS_PrintColor(bmp, x, y, sb, s_dex.font, col);
}

static void draw_text_sb_fit(void* bmp, int32_t x, int32_t y, uint32_t max_w,
                             LocalStrBuf* sb, uint32_t fg, uint32_t sh) {
    sb_fit_width(sb, max_w);
    draw_text_sb(bmp, x, y, sb, fg, sh);
}

static void draw_text(void* bmp, int32_t x, int32_t y, const char* s, uint32_t fg, uint32_t sh) {
    LocalStrBuf sb;
    sb_init(&sb);
    sb_append_ascii(&sb, s);
    draw_text_sb(bmp, x, y, &sb, fg, sh);
}

static void draw_text_right(void* bmp, int32_t right_x, int32_t y, const LocalStrBuf* sb, uint32_t fg, uint32_t sh) {
    if (!s_dex.font) return;
    uint32_t w = DEX_Font_GetWidth(sb, s_dex.font, 0u);
    draw_text_sb(bmp, right_x - (int32_t)w, y, sb, fg, sh);
}

// Native BW2 Pokédex Crimson 8x8 Grid (exact pixel match to vanilla Pokédex bottom screen!)
static void draw_pokedex_grid(void* bmp, uint32_t y0, uint32_t h) {
    fill_rect(bmp, 0u, y0, 256u, h, COL_GRID_RED);
    for (uint32_t gx = 0u; gx < 256u; gx += 8u) {
        fill_rect(bmp, gx, y0, 1u, h, COL_GRID_LINE);
    }
    uint32_t y_end = y0 + h;
    uint32_t gy = (y0 + 7u) & ~7u;
    for (; gy < y_end; gy += 8u) {
        fill_rect(bmp, 0u, gy, 256u, 1u, COL_GRID_LINE);
    }
}

// Subtle 8x8 graph grid clipped inside a paper card
static void draw_silver_grid_lines(void* bmp, uint32_t x, uint32_t y, uint32_t w, uint32_t h) {
    uint32_t x_end = x + w;
    uint32_t y_end = y + h;
    for (uint32_t gx = (x + 7u) & ~7u; gx < x_end; gx += 8u) {
        fill_rect(bmp, gx, y, 1u, h, COL_CARD_LINE);
    }
    for (uint32_t gy = (y + 7u) & ~7u; gy < y_end; gy += 8u) {
        fill_rect(bmp, x, gy, w, 1u, COL_CARD_LINE);
    }
}

// Unified Pokédex + Summary Screen Split Stat Block:
// Left dark charcoal rail (exact match to bottom flavor box!) + right 45°-chamfered paper panel!
static void draw_summary_stat_panel(void* bmp, uint32_t lx, uint32_t split_x, uint32_t y, uint32_t right_w, uint32_t h, uint32_t cut) {
    uint32_t lw = split_x - lx;
    fill_rect(bmp, lx, y, lw, h, COL_CHARCOAL);
    for (uint32_t gx = (lx + 8u) & ~7u; gx < split_x; gx += 8u) {
        fill_rect(bmp, gx, y + 1u, 1u, h - 2u, COL_CHAR_LIGHT);
    }
    for (uint32_t gy = (y + 8u) & ~7u; gy < y + h - 1u; gy += 8u) {
        fill_rect(bmp, lx + 1u, gy, lw - 1u, 1u, COL_CHAR_LIGHT);
    }
    fill_rect(bmp, lx, y,          lw, 1u, COL_BLACK);
    fill_rect(bmp, lx, y,          1u, h,  COL_BLACK);
    fill_rect(bmp, lx, y + h - 1u, lw, 1u, COL_BLACK);
    fill_rect(bmp, lx + 1u, y + 1u, lw - 1u, 1u, COL_CHAR_LIGHT);

    for (uint32_t dy = 0u; dy < h; dy++) {
        uint32_t trim = (dy < cut) ? (cut - dy) : 0u;
        uint32_t row_w = (right_w > trim) ? (right_w - trim) : 0u;
        if (row_w == 0u) continue;
        fill_rect(bmp, split_x, y + dy, row_w, 1u, COL_CARD_LIGHT);
        if (((y + dy) & 7u) == 0u && dy > 0u && dy + 1u < h) {
            fill_rect(bmp, split_x + 1u, y + dy, row_w > 2u ? (row_w - 2u) : 0u, 1u, COL_CARD_LINE);
        }
    }
    for (uint32_t gx = (split_x + 8u) & ~7u; gx < split_x + right_w - 1u; gx += 8u) {
        uint32_t dx_from_r = (split_x + right_w - 1u) - gx;
        uint32_t y_start = (dx_from_r < cut) ? (y + (cut - dx_from_r) + 1u) : (y + 1u);
        if (y_start < y + h - 1u) {
            fill_rect(bmp, gx, y_start, 1u, (y + h - 1u) - y_start, COL_CARD_LINE);
        }
    }
    fill_rect(bmp, split_x, y, right_w - cut, 1u, COL_BLACK);
    fill_rect(bmp, split_x, y, 1u, h, COL_BLACK);
    fill_rect(bmp, split_x, y + h - 1u, right_w, 1u, COL_BLACK);
    fill_rect(bmp, split_x + right_w - 1u, y + cut, 1u, h - cut, COL_BLACK);
    for (uint32_t i = 0u; i <= cut; i++) {
        fill_rect(bmp, split_x + (right_w - cut) + i - 1u, y + i, 2u, 1u, COL_BLACK);
    }
}

// Signature Gen 5 Summary "Ability >>" Two-Tone Ribbon in Native Pokédex Charcoal + Paper!
static void draw_summary_ribbon(void* bmp, uint32_t y, uint32_t h, uint32_t tab_w, const char* label) {
    uint32_t half = h >> 1;
    uint32_t x0 = 6u;
    uint32_t x_end = 250u;
    uint32_t split = x0 + tab_w;

    for (uint32_t dy = 0u; dy < h; dy++) {
        uint32_t d = (dy < half) ? (half - dy) : (dy - half);
        uint32_t indent = d >> 1;
        uint32_t lx = x0 + indent;
        uint32_t rx = x_end - indent;
        uint32_t chevron = (half > d) ? (half - d) : 0u;
        uint32_t mid = split + (chevron >> 1);

        fill_rect(bmp, lx,      y + dy, 1u, 1u, COL_BLACK);
        fill_rect(bmp, rx - 1u, y + dy, 1u, 1u, COL_BLACK);

        if (mid > lx + 1u) {
            fill_rect(bmp, lx + 1u, y + dy, mid - (lx + 1u), 1u, COL_CHARCOAL);
        }
        fill_rect(bmp, mid,      y + dy, 2u, 1u, COL_CARD_LIGHT);
        fill_rect(bmp, mid + 2u, y + dy, 2u, 1u, COL_CHARCOAL);
        fill_rect(bmp, mid + 4u, y + dy, 2u, 1u, COL_CARD_LIGHT);
        fill_rect(bmp, mid + 6u, y + dy, 1u, 1u, COL_CHAR_LIGHT);
        uint32_t rstart = mid + 7u;
        if (rx - 1u > rstart) {
            fill_rect(bmp, rstart, y + dy, (rx - 1u) - rstart, 1u, COL_CARD_LIGHT);
            if (((y + dy) & 7u) == 0u && dy > 0u && dy + 1u < h) {
                fill_rect(bmp, rstart, y + dy, (rx - 1u) - rstart, 1u, COL_CARD_LINE);
            }
        }
    }
    fill_rect(bmp, x0 + (half >> 1), y,          (x_end - x0) - (half & ~1u), 1u, COL_BLACK);
    fill_rect(bmp, x0 + (half >> 1), y + h - 1u, (x_end - x0) - (half & ~1u), 1u, COL_BLACK);

    draw_text(bmp, (int32_t)x0 + 8, (int32_t)y, label, COL_WHITE, COL_BLACK);
}

static void draw_summary_subbox(void* bmp, uint32_t x, uint32_t y, uint32_t w, uint32_t h) {
    fill_rect(bmp, x, y, w, h, COL_CARD_LIGHT);
    draw_silver_grid_lines(bmp, x + 1u, y, w - 2u, h - 1u);
    fill_rect(bmp, x,          y,          1u, h,  COL_BLACK);
    fill_rect(bmp, x + w - 1u, y,          1u, h,  COL_BLACK);
    fill_rect(bmp, x,          y + h - 1u, w,  1u, COL_BLACK);
}

// Pixel-exact replica of native BW2 top header bar (/// INFO, /// AREA, /// CRY, /// FORMS)
static void draw_bw2_top_header(void* bmp, const char* title) {
    fill_rect(bmp, 0u, 0u,  256u, 20u, COL_BLACK);
    fill_rect(bmp, 0u, 20u, 256u, 1u,  COL_YELLOW);
    fill_rect(bmp, 0u, 21u, 256u, 1u,  COL_BLACK);

    for (uint32_t s = 0u; s < 3u; s++) {
        uint32_t sx = 1u + s * 4u;
        for (uint32_t dy = 0u; dy < 18u; dy++) {
            uint32_t shift = (17u - dy) >> 1;
            if (sx + shift < 24u) {
                fill_rect(bmp, sx + shift, 1u + dy, 2u, 1u, COL_CRIMSON);
            }
        }
    }

    for (uint32_t dy = 0u; dy < 20u; dy++) {
        uint32_t edge = 228u - (dy >> 1);
        fill_rect(bmp, edge, dy, 2u, 1u, COL_YELLOW);
        fill_rect(bmp, edge + 2u, dy, 256u - (edge + 2u), 1u, COL_CARD_LIGHT);
    }
    fill_rect(bmp, 228u, 0u, 28u, 2u, COL_YELLOW);
    fill_rect(bmp, 218u, 20u, 38u, 1u, COL_BLACK);

    draw_text(bmp, 22, 3, title, COL_WHITE, COL_INK);
}

static void draw_bw2_metal_btn(void* bmp, uint32_t x, uint32_t y, uint32_t w, uint32_t h, uint32_t enabled) {
    uint32_t rim  = enabled ? COL_CARD_LIGHT : COL_CHAR_LIGHT;
    uint32_t fill = enabled ? COL_CHARCOAL   : COL_INK;
    fill_rect(bmp, x + 2u, y,      w - 4u, h,      COL_BLACK);
    fill_rect(bmp, x + 1u, y + 1u, w - 2u, h - 2u, COL_BLACK);
    fill_rect(bmp, x,      y + 2u, w,      h - 4u, COL_BLACK);

    fill_rect(bmp, x + 2u, y + 1u, w - 4u, h - 2u, rim);
    fill_rect(bmp, x + 1u, y + 2u, w - 2u, h - 4u, rim);

    fill_rect(bmp, x + 3u, y + 2u, w - 6u, h - 4u, fill);
    fill_rect(bmp, x + 2u, y + 3u, w - 4u, h - 6u, fill);
}

static void draw_tri_arrow(void* bmp, uint32_t x, uint32_t y, uint32_t right, uint32_t col) {
    if (right) {
        fill_rect(bmp, x,      y,      1u, 7u, col);
        fill_rect(bmp, x + 1u, y + 1u, 1u, 5u, col);
        fill_rect(bmp, x + 2u, y + 2u, 1u, 3u, col);
        fill_rect(bmp, x + 3u, y + 3u, 1u, 1u, col);
    } else {
        fill_rect(bmp, x + 3u, y,      1u, 7u, col);
        fill_rect(bmp, x + 2u, y + 1u, 1u, 5u, col);
        fill_rect(bmp, x + 1u, y + 2u, 1u, 3u, col);
        fill_rect(bmp, x,      y + 3u, 1u, 1u, col);
    }
}

// Crisp 9x9 native Nintendo DS circular button icon (btn_id: 0=Ⓐ, 1=Ⓨ, 2=Ⓑ) matching vanilla Pokédex "Ⓐ :INFO"
static void draw_ds_btn_circle(void* bmp, uint32_t x, uint32_t y, uint32_t btn_id, uint32_t col) {
    // 9x9 circular outline (2px bevel corners, exact 1px ring)
    fill_rect(bmp, x + 2u, y,      5u, 1u, col);
    fill_rect(bmp, x + 2u, y + 8u, 5u, 1u, col);
    fill_rect(bmp, x,      y + 2u, 1u, 5u, col);
    fill_rect(bmp, x + 8u, y + 2u, 1u, 5u, col);
    fill_rect(bmp, x + 1u, y + 1u, 1u, 1u, col);
    fill_rect(bmp, x + 7u, y + 1u, 1u, 1u, col);
    fill_rect(bmp, x + 1u, y + 7u, 1u, 1u, col);
    fill_rect(bmp, x + 7u, y + 7u, 1u, 1u, col);
    if (btn_id == 0u) {
        // Crisp 3x5 'A' centered inside (x+3..5, y+2..6)
        fill_rect(bmp, x + 4u, y + 2u, 1u, 1u, col);
        fill_rect(bmp, x + 3u, y + 3u, 1u, 4u, col);
        fill_rect(bmp, x + 5u, y + 3u, 1u, 4u, col);
        fill_rect(bmp, x + 4u, y + 4u, 1u, 1u, col);
    } else if (btn_id == 1u) {
        // Crisp 3x5 'Y' centered inside (x+3..5, y+2..6)
        fill_rect(bmp, x + 3u, y + 2u, 1u, 2u, col);
        fill_rect(bmp, x + 5u, y + 2u, 1u, 2u, col);
        fill_rect(bmp, x + 4u, y + 4u, 1u, 3u, col);
    } else {
        // Crisp 3x5 'B' centered inside (x+3..5, y+2..6)
        fill_rect(bmp, x + 3u, y + 2u, 1u, 5u, col);
        fill_rect(bmp, x + 4u, y + 2u, 1u, 1u, col);
        fill_rect(bmp, x + 4u, y + 4u, 1u, 1u, col);
        fill_rect(bmp, x + 4u, y + 6u, 1u, 1u, col);
        fill_rect(bmp, x + 5u, y + 3u, 1u, 1u, col);
        fill_rect(bmp, x + 5u, y + 5u, 1u, 1u, col);
    }
}

static void draw_pokedex_corner_notch(void* bmp, uint32_t x, uint32_t y) {
    for (uint32_t dy = 0u; dy < 5u; dy++) {
        uint32_t w = 40u + dy;
        fill_rect(bmp, x, y + dy, w, 1u, COL_BLACK);
    }
    for (uint32_t s = 0u; s < 3u; s++) {
        uint32_t sx = x + 23u + s * 4u;
        fill_rect(bmp, sx + 0u, y + 1u, 2u, 1u, COL_YELLOW);
        fill_rect(bmp, sx + 1u, y + 2u, 2u, 1u, COL_YELLOW);
        fill_rect(bmp, sx + 2u, y + 3u, 2u, 1u, COL_YELLOW);
    }
}

static void draw_pokedex_dark_box(void* bmp, uint32_t x, uint32_t y, uint32_t w, uint32_t h) {
    draw_pokedex_corner_notch(bmp, x, y - 5u);
    fill_rect(bmp, x, y, w, h, COL_BLACK);
    fill_rect(bmp, x + 1u, y + 1u, w - 2u, h - 2u, COL_CHARCOAL);
    fill_rect(bmp, x + 1u, y + 1u, w - 2u, 1u, COL_CHAR_LIGHT);
}

// Pixel-art micro-tag pills for [HA] and [+M] (5px glyphs centered with 2px inner padding on all sides — never escapes!)
static void draw_micro_tag(void* bmp, uint32_t x, uint32_t y, uint32_t fill_col, uint32_t is_mega) {
    // 17x11 outer black border, 15x9 inner fill -> 2px top/bottom inner margin around 5px glyphs!
    fill_rect(bmp, x,      y,      17u, 11u, COL_BLACK);
    fill_rect(bmp, x + 1u, y + 1u, 15u,  9u, fill_col);
    uint32_t gx = x + 3u;
    uint32_t gy = y + 3u;
    if (!is_mega) {
        // "HA": 4x5 'H' at gx+1, 1px gap, 4x5 'A' at gx+6 (total 9px centered in 15px -> 3px pad both sides!)
        uint32_t hx = gx + 1u;
        fill_rect(bmp, hx,      gy,      1u, 5u, COL_WHITE);
        fill_rect(bmp, hx + 3u, gy,      1u, 5u, COL_WHITE);
        fill_rect(bmp, hx + 1u, gy + 2u, 2u, 1u, COL_WHITE);
        uint32_t ax = hx + 5u;
        fill_rect(bmp, ax + 1u, gy,      2u, 1u, COL_WHITE);
        fill_rect(bmp, ax,      gy + 1u, 1u, 4u, COL_WHITE);
        fill_rect(bmp, ax + 3u, gy + 1u, 1u, 4u, COL_WHITE);
        fill_rect(bmp, ax + 1u, gy + 2u, 2u, 1u, COL_WHITE);
    } else {
        // "+M": 5x5 '+' at gx, 1px gap, 5x5 'M' at gx+6 (total 11px centered in 15px -> 2px pad both sides!)
        fill_rect(bmp, gx + 2u, gy,      1u, 5u, COL_WHITE);
        fill_rect(bmp, gx,      gy + 2u, 5u, 1u, COL_WHITE);
        uint32_t mx = gx + 6u;
        fill_rect(bmp, mx,      gy,      1u, 5u, COL_WHITE);
        fill_rect(bmp, mx + 4u, gy,      1u, 5u, COL_WHITE);
        fill_rect(bmp, mx + 1u, gy + 1u, 1u, 1u, COL_WHITE);
        fill_rect(bmp, mx + 3u, gy + 1u, 1u, 1u, COL_WHITE);
        fill_rect(bmp, mx + 2u, gy + 2u, 1u, 1u, COL_WHITE);
    }
}

// Compact label pill (sprite-alloc fallback only)
static void draw_pill_badge(void* bmp, uint32_t x, uint32_t y, uint32_t w, uint32_t h,
                            uint32_t fill_col, const char* txt) {
    fill_rect(bmp, x,      y,      w,      h,      COL_BLACK);
    fill_rect(bmp, x + 1u, y + 1u, w - 2u, h - 2u, fill_col);
    LocalStrBuf sb;
    sb_init(&sb);
    sb_append_ascii(&sb, txt);
    uint32_t tw = s_dex.font ? DEX_Font_GetWidth(&sb, s_dex.font, 0u) : (w - 4u);
    int32_t tx = (int32_t)x + (((int32_t)w - (int32_t)tw) / 2);
    if (tx < (int32_t)x + 2) tx = (int32_t)x + 2;
    draw_text_sb(bmp, tx, (int32_t)y - 1, &sb, COL_WHITE, fill_col);
}

// Pixel-measured word wrapper for live in-game BW2 move descriptions (a/0/0/2[402])
// Uses s_desc_flat in BSS (0 stack pressure) and appends "..." if truncated past max_lines.
static void draw_wrapped_msg_desc(void* bmp, int32_t x, int32_t y, uint32_t max_w,
                                  uint32_t max_lines, uint32_t line_h,
                                  void* msg_data, uint32_t str_id, uint32_t fg, uint32_t sh) {
    if (!msg_data || !s_dex.font) return;
    if (str_id >= get_msg_str_count(msg_data)) return;
    void* loaded = DEX_MsgDataLoadStrBufNew(msg_data, str_id);
    if (!loaded) return;
    uint16_t raw_len = *(const uint16_t*)((const uint8_t*)loaded + 2u);
    const uint16_t* raw_chars = (const uint16_t*)((const uint8_t*)loaded + 8u);

    uint32_t flen = 0u;
    for (uint32_t i = 0u; i < raw_len && flen < 223u; i++) {
        uint16_t c = raw_chars[i];
        if (c == 0xFFFFu) break;
        if (c == 0xF000u) {
            if (i + 2u < raw_len) i += 2u + raw_chars[i + 2u];
            continue;
        }
        if (c == 0xFFFEu || c == (uint16_t)'\n' || c == (uint16_t)'\r') {
            if (flen > 0u && s_desc_flat[flen - 1u] != (uint16_t)' ') s_desc_flat[flen++] = (uint16_t)' ';
            continue;
        }
        if (c == (uint16_t)' ' && (flen == 0u || s_desc_flat[flen - 1u] == (uint16_t)' ')) continue;
        s_desc_flat[flen++] = c;
    }
    DEX_StrBufFree(loaded);

    uint32_t pos = 0u;
    uint32_t line = 0u;
    while (pos < flen && line < max_lines) {
        while (pos < flen && s_desc_flat[pos] == (uint16_t)' ') pos++;
        if (pos >= flen) break;

        LocalStrBuf sb;
        sb_init(&sb);
        uint32_t last_space_src = 0u;
        uint32_t last_space_len = 0u;
        uint32_t p = pos;
        while (p < flen && sb.len + 1u < sb.max_len) {
            uint16_t c = s_desc_flat[p];
            if (c == (uint16_t)' ') {
                last_space_src = p;
                last_space_len = sb.len;
            }
            sb_push(&sb, c);
            uint32_t w = DEX_Font_GetWidth(&sb, s_dex.font, 0u);
            if (w > max_w) {
                if (last_space_len > 0u) {
                    sb.len = (uint16_t)last_space_len;
                    sb.chars[sb.len] = 0xFFFFu;
                    p = last_space_src + 1u;
                } else if (sb.len > 1u) {
                    sb.len--;
                    sb.chars[sb.len] = 0xFFFFu;
                }
                break;
            }
            p++;
        }
        // If this is the final visible line and text still remains, signal truncation with "..."
        if (line + 1u == max_lines && p < flen) {
            sb_push(&sb, (uint16_t)'.');
            sb_push(&sb, (uint16_t)'.');
            sb_push(&sb, (uint16_t)'.');
            sb_fit_width(&sb, max_w);
        }
        draw_text_sb(bmp, x, y + (int32_t)(line * line_h), &sb, fg, sh);
        pos = p;
        line++;
    }
}

// ============================================================================
// Bounds-Safe Live ROM NARC Loaders (All Cached in OV 302 BSS)
// ============================================================================

static uint32_t resolve_entry_idx(uint32_t species, uint32_t form, uint16_t form_base, uint8_t form_cnt) {
    if (form > 0u && form < form_cnt && form_base > 0u) {
        return (uint32_t)form_base + (form - 1u);
    }
    return species;
}

static uint32_t resolve_egg_idx(uint32_t species, uint32_t form) {
    if (form > 0u) {
        for (uint32_t i = 0u; i < 50u; i++) {
            if (kEggFormTable[i].species == species && kEggFormTable[i].form == form) {
                return kEggFormTable[i].egg_idx;
            }
        }
    }
    return species;
}

static void parse_personal_bytes(const uint8_t* raw, uint32_t sz, PersonalInfo* out) {
    zero_bytes(out, sizeof(*out));
    if (!raw || sz < 0x35u) return;

    out->hp           = raw[0x00];
    out->atk          = raw[0x01];
    out->def          = raw[0x02];
    out->spe          = raw[0x03];
    out->spa          = raw[0x04];
    out->spd          = raw[0x05];
    out->type1        = raw[0x06] < 18u ? raw[0x06] : 0u;
    out->type2        = raw[0x07] < 18u ? raw[0x07] : out->type1;
    out->catch_rate   = raw[0x08];
    out->ev_yield     = (uint16_t)(raw[0x0A] | ((uint16_t)raw[0x0B] << 8));
    out->item_common  = (uint16_t)(raw[0x0C] | ((uint16_t)raw[0x0D] << 8));
    out->item_rare    = (uint16_t)(raw[0x0E] | ((uint16_t)raw[0x0F] << 8));
    out->item_dark    = (uint16_t)(raw[0x10] | ((uint16_t)raw[0x11] << 8));
    out->gender_ratio = raw[0x12];
    out->hatch_cycles = raw[0x13];
    out->base_friend  = raw[0x14];
    out->growth_rate  = raw[0x15];
    out->egg_group1   = raw[0x16];
    out->egg_group2   = raw[0x17];
    out->form_base    = (uint16_t)(raw[0x1C] | ((uint16_t)raw[0x1D] << 8));
    out->form_cnt     = raw[0x20] > 0u ? raw[0x20] : 1u;
    out->base_exp     = (uint16_t)(raw[0x22] | ((uint16_t)raw[0x23] << 8));

    for (uint32_t i = 0u; i < 13u; i++) {
        out->tm_bits[i] = raw[0x28u + i];
    }

    // Exact BB2 extended 16-bit ability codec (tools/unwritten_lib.py:326):
    // B2 01 magic at 0x39..0x3B, high bytes of ability1/ability2/hidden at 0x35..0x37!
    uint32_t has_ext = (sz >= 60u && raw[0x39] == 0x42u && raw[0x3A] == 0x32u && raw[0x3B] == 0x01u);
    out->abil1  = (uint16_t)(raw[0x18] | (has_ext ? ((uint16_t)raw[0x35] << 8) : 0u));
    out->abil2  = (uint16_t)(raw[0x19] | (has_ext ? ((uint16_t)raw[0x36] << 8) : 0u));
    out->abil_h = (uint16_t)(raw[0x1A] | (has_ext ? ((uint16_t)raw[0x37] << 8) : 0u));

    // Exact BW2/BB2 Move Tutor bitfields (verified against OV 36 @ 0x021D0BD4):
    // 0x38[6:0] = Special (Pledges/Ultimates/Draco Meteor); 0x3C..0x4B = 4 Shard Tutor cities!
    if (sz >= 0x39u) {
        out->tut_special = raw[0x38] & 0x7Fu;
    }
    if (sz >= 0x4Cu) {
        out->tut_driftveil = (uint32_t)raw[0x3C] | ((uint32_t)raw[0x3D] << 8)
                           | ((uint32_t)raw[0x3E] << 16) | ((uint32_t)raw[0x3F] << 24);
        out->tut_lentimas  = (uint32_t)raw[0x40] | ((uint32_t)raw[0x41] << 8)
                           | ((uint32_t)raw[0x42] << 16) | ((uint32_t)raw[0x43] << 24);
        out->tut_humilau   = (uint32_t)raw[0x44] | ((uint32_t)raw[0x45] << 8)
                           | ((uint32_t)raw[0x46] << 16) | ((uint32_t)raw[0x47] << 24);
        out->tut_nacrene   = (uint32_t)raw[0x48] | ((uint32_t)raw[0x49] << 8)
                           | ((uint32_t)raw[0x4A] << 16) | ((uint32_t)raw[0x4B] << 24);
    }
}

static void load_personal(uint32_t species, uint32_t form, PersonalInfo* out) {
    zero_bytes(out, sizeof(*out));
    if (!s_dex.arc_personal) return;

    uint32_t fcnt = get_arc_file_count(s_dex.arc_personal);
    if (species >= fcnt) return;

    // Length-limited read via DEX_ArcLoadDataOfs so oversized members (e.g., index 709) can never overflow!
    uint32_t bsz = DEX_ArcGetDataSize(s_dex.arc_personal, species);
    if (bsz > 96u) bsz = 96u;
    if (bsz < 0x35u) return;
    DEX_ArcLoadDataOfs(s_dex.arc_personal, species, 0u, bsz, s_io_buf);
    parse_personal_bytes(s_io_buf, bsz, out);

    if (form > 0u && form < out->form_cnt && out->form_base > 0u) {
        uint32_t fidx = (uint32_t)out->form_base + (form - 1u);
        if (fidx < fcnt) {
            uint8_t  fcnt_saved  = out->form_cnt;
            uint16_t fbase_saved = out->form_base;
            uint32_t fsz = DEX_ArcGetDataSize(s_dex.arc_personal, fidx);
            if (fsz > 96u) fsz = 96u;
            if (fsz >= 0x35u) {
                DEX_ArcLoadDataOfs(s_dex.arc_personal, fidx, 0u, fsz, s_io_buf);
                parse_personal_bytes(s_io_buf, fsz, out);
                out->form_cnt  = fcnt_saved;
                out->form_base = fbase_saved;
            }
        }
    }
}

static void read_move_info(uint32_t move_id, MoveInfo* out) {
    zero_bytes(out, sizeof(*out));
    if (!s_dex.arc_moves) return;
    uint32_t fcnt = get_arc_file_count(s_dex.arc_moves);
    if (move_id >= fcnt) return;
    uint32_t sz = DEX_ArcGetDataSize(s_dex.arc_moves, move_id);
    if (sz < 8u) return;
    uint8_t raw[8];
    DEX_ArcLoadDataOfs(s_dex.arc_moves, move_id, 0u, 8u, raw);
    out->type     = raw[0] < 18u ? raw[0] : 0u;
    out->category = raw[2] <= 2u ? raw[2] : 0u;
    out->power    = raw[3];
    out->accuracy = raw[4]; // Preserves raw 101 for always-hit moves like Swift / Aura Sphere!
    out->pp       = raw[5];
    out->priority = (int8_t)raw[6];
}

static uint32_t load_evos_and_megas(uint32_t species, uint32_t form, uint32_t entry_idx, EvoRow* dst, uint32_t max_rows) {
    uint32_t cnt = 0u;

    if (s_dex.arc_evos) {
        uint32_t fcnt = get_arc_file_count(s_dex.arc_evos);
        uint32_t idx = (entry_idx < fcnt) ? entry_idx : species;
        if (idx < fcnt) {
            uint32_t sz = DEX_ArcGetDataSize(s_dex.arc_evos, idx);
            if (sz > 60u) sz = 60u;
            if (sz >= 6u) {
                uint8_t evo_raw[60];
                DEX_ArcLoadDataOfs(s_dex.arc_evos, idx, 0u, sz, evo_raw);
                uint32_t slots = udiv_small(sz, 6u);
                for (uint32_t i = 0u; i < slots && cnt < max_rows; i++) {
                    uint16_t method = (uint16_t)(evo_raw[i * 6u + 0u] | ((uint16_t)evo_raw[i * 6u + 1u] << 8));
                    uint16_t param  = (uint16_t)(evo_raw[i * 6u + 2u] | ((uint16_t)evo_raw[i * 6u + 3u] << 8));
                    uint16_t raw_t  = (uint16_t)(evo_raw[i * 6u + 4u] | ((uint16_t)evo_raw[i * 6u + 5u] << 8));
                    if (method == 0u || (raw_t & 0x7FFu) == 0u) continue;
                    uint32_t hi = (raw_t >> 11) & 0x1Fu;
                    uint16_t tsp = raw_t & 0x7FFu;
                    uint8_t tfm = 0u;
                    uint8_t flg = 0u;
                    if (hi > 0u) {
                        tfm = (uint8_t)(hi - 1u);
                        flg = 2u; // explicit form switch (e.g. Quilava -> Hisuian Typhlosion)
                    } else if (form > 0u) {
                        // Inherit same regional form silently (no redundant [F2] tag!)
                        PersonalInfo tp;
                        load_personal(tsp, 0u, &tp);
                        if (form < tp.form_cnt) {
                            tfm = (uint8_t)form;
                        }
                    }
                    dst[cnt].method      = method;
                    dst[cnt].param       = param;
                    dst[cnt].target_sp   = tsp;
                    dst[cnt].target_form = tfm;
                    dst[cnt].flags       = flg;
                    cnt++;
                }
            }
        }
    }

    // Boundless Black 2 engine injects Eevee's 8th evolution (Water Stone -> Vaporeon) outside the 7-slot a/0/1/9 file
    if (species == 133u && form == 0u && cnt < max_rows) {
        uint32_t has_vap = 0u;
        for (uint32_t k = 0u; k < cnt; k++) {
            if (dst[k].target_sp == 134u && (dst[k].flags & 1u) == 0u) { has_vap = 1u; break; }
        }
        if (!has_vap) {
            dst[cnt].method      = 8u;   // Evolution Stone
            dst[cnt].param       = 84u;  // Water Stone
            dst[cnt].target_sp   = 134u; // Vaporeon
            dst[cnt].target_form = 0u;
            dst[cnt].flags       = 0u;
            cnt++;
        }
    }

    // Stream live SCN1 Mega / Primal / Ultra records from a/0/6/5[1017] in 540B chunks (30 x 18B records)!
    // Layout verified against tools/unwritten_lib.py:1882:
    //   +0 u16 sp, +2 u16 item, +4 u16 weight, +6 u16 abil, +8 u8 base_form, +9 u8 tgt_form, +10 u16 req_move
    if (s_dex.arc_mega && s_dex.mega_file_sz >= MEGA_TABLE_END_OFS) {
        uint32_t ofs = MEGA_TABLE_START_OFS;
        while (ofs + 18u <= MEGA_TABLE_END_OFS && cnt < max_rows) {
            uint32_t rem = MEGA_TABLE_END_OFS - ofs;
            uint32_t chunk = (rem > sizeof(s_io_buf)) ? sizeof(s_io_buf) : rem;
            chunk = udiv_small(chunk, 18u) * 18u;
            if (chunk == 0u) break;
            DEX_ArcLoadDataOfs(s_dex.arc_mega, MEGA_TABLE_FILE_IDX, ofs, chunk, s_io_buf);
            for (uint32_t off = 0u; off + 18u <= chunk && cnt < max_rows; off += 18u) {
                const uint8_t* r = s_io_buf + off;
                uint16_t rec_sp   = (uint16_t)(r[0] | ((uint16_t)r[1] << 8));
                uint16_t rec_item = (uint16_t)(r[2] | ((uint16_t)r[3] << 8));
                uint8_t  base_fm  = r[8];
                uint8_t  tgt_fm   = r[9];
                uint16_t req_mv   = (uint16_t)(r[10] | ((uint16_t)r[11] << 8));
                if (rec_sp == 0u || tgt_fm == 0u) continue;
                if (rec_sp == species && base_fm == form) {
                    dst[cnt].target_sp   = rec_sp;
                    dst[cnt].target_form = tgt_fm;
                    if (rec_item > 0u) {
                        dst[cnt].method = 1u; // Hold item (Mega Stone / Orb / Rusted Sword / Ultranecrozium Z)
                        dst[cnt].param  = rec_item;
                    } else if (req_mv > 0u) {
                        dst[cnt].method = 2u; // Know move (Rayquaza Dragon Ascent)
                        dst[cnt].param  = req_mv;
                    } else {
                        dst[cnt].method = 0u;
                        dst[cnt].param  = 0u;
                    }
                    dst[cnt].flags = 1u | 2u; // is_mega | has_explicit_form
                    cnt++;
                }
            }
            ofs += chunk;
        }
    }

    return cnt;
}

static uint32_t load_levelup_moves(uint32_t species, uint32_t entry_idx, MoveRow* dst, uint32_t max_entries) {
    uint32_t cnt = 0u;
    if (!s_dex.arc_learnsets) return 0u;
    uint32_t fcnt = get_arc_file_count(s_dex.arc_learnsets);
    uint32_t idx = (entry_idx < fcnt) ? entry_idx : species;
    if (idx >= fcnt) return 0u;

    uint32_t sz = DEX_ArcGetDataSize(s_dex.arc_learnsets, idx);
    if (sz > sizeof(s_io_buf)) sz = sizeof(s_io_buf);
    if (sz < 4u) return 0u;
    DEX_ArcLoadDataOfs(s_dex.arc_learnsets, idx, 0u, sz, s_io_buf);

    uint32_t move_cnt = get_arc_file_count(s_dex.arc_moves);
    for (uint32_t off = 0u; off + 4u <= sz && cnt < max_entries; off += 4u) {
        uint16_t mv = (uint16_t)(s_io_buf[off] | ((uint16_t)s_io_buf[off + 1u] << 8));
        uint16_t lv = (uint16_t)(s_io_buf[off + 2u] | ((uint16_t)s_io_buf[off + 3u] << 8));
        if (mv == 0xFFFFu && lv == 0xFFFFu) break;
        if (mv == 0u || (move_cnt > 0u && mv >= move_cnt)) continue;
        dst[cnt].move_id = mv;
        dst[cnt].level   = (uint8_t)(lv > 100u ? 100u : lv);
        dst[cnt].is_egg  = 0u;
        cnt++;
    }
    return cnt;
}

static uint32_t load_egg_moves(uint32_t species, uint32_t form, MoveRow* dst, uint32_t max_entries) {
    uint32_t cnt = 0u;
    if (!s_dex.arc_egg) return 0u;
    uint32_t fcnt = get_arc_file_count(s_dex.arc_egg);
    uint32_t idx = resolve_egg_idx(species, form);
    if (idx >= fcnt) idx = species;
    if (idx >= fcnt) return 0u;

    uint32_t sz = DEX_ArcGetDataSize(s_dex.arc_egg, idx);
    if (sz > 128u) sz = 128u;
    if (sz < 4u) return 0u;
    DEX_ArcLoadDataOfs(s_dex.arc_egg, idx, 0u, sz, s_io_buf);

    uint32_t move_cnt = get_arc_file_count(s_dex.arc_moves);
    uint16_t egg_n = (uint16_t)(s_io_buf[0] | ((uint16_t)s_io_buf[1] << 8));
    for (uint32_t i = 0u; i < egg_n && (2u + (i + 1u) * 2u) <= sz && cnt < max_entries; i++) {
        uint16_t mv = (uint16_t)(s_io_buf[2u + i * 2u] | ((uint16_t)s_io_buf[3u + i * 2u] << 8));
        if (mv == 0u || (move_cnt > 0u && mv >= move_cnt)) continue;
        dst[cnt].move_id = mv;
        dst[cnt].level   = 0u;
        dst[cnt].is_egg  = 1u;
        cnt++;
    }
    return cnt;
}

static uint32_t load_tm_moves(uint32_t entry_idx, TmRow* dst, uint32_t max_tms) {
    uint32_t cnt = 0u;
    uint32_t move_cnt = get_arc_file_count(s_dex.arc_moves);

    // TM01..TM92
    for (uint32_t bit = 0u; bit < 92u && cnt < max_tms; bit++) {
        if ((s_dex.cur_p.tm_bits[bit >> 3] & (uint8_t)(1u << (bit & 7u))) != 0u) {
            uint16_t mid = ARM9_STD_TM_MOVE_TBL[bit];
            if (mid > 0u && (move_cnt == 0u || mid < move_cnt)) {
                dst[cnt].move_id = mid;
                dst[cnt].num     = (uint16_t)(bit + 1u);
                dst[cnt].is_hm   = 0u;
                cnt++;
            }
        }
    }
    // TM93..TM95
    for (uint32_t bit = 92u; bit < 95u && cnt < max_tms; bit++) {
        if ((s_dex.cur_p.tm_bits[bit >> 3] & (uint8_t)(1u << (bit & 7u))) != 0u) {
            uint16_t mid = ARM9_STD_TM_MOVE_TBL[bit + 6u];
            if (mid > 0u && (move_cnt == 0u || mid < move_cnt)) {
                dst[cnt].move_id = mid;
                dst[cnt].num     = (uint16_t)(bit + 1u);
                dst[cnt].is_hm   = 0u;
                cnt++;
            }
        }
    }

    // Extended TM96..TM194/TM199 + HM07 via bounds-checked TML1 table (a/0/2/5[1687])
    uint8_t  hm7_compat = 0u;
    uint16_t hm7_move   = 0u;
    if (s_dex.arc_tml1 && s_dex.tml1_stride > 0u && s_dex.tml1_file_sz >= 8u && entry_idx < s_dex.tml1_entries) {
        const ExtTmEntry* ext = AL8_EXT_TM_TBL;
        uint32_t ext_max = EXT_TM_MAX_COUNT;
        if (ext[0].item_id != 1024u || ext[0].move_id != 581u || ext[0].tm_num != 96u || ext[0].tml_idx != 101u) {
            ext = AL4_EXT_TM_TBL;
            ext_max = EXT_TM_BASE_COUNT;
        }
        uint32_t byte_in_row = entry_idx >> 3;
        uint8_t  bit_mask    = (uint8_t)(1u << (entry_idx & 7u));
        if (byte_in_row < s_dex.tml1_stride) {
            for (uint32_t i = 0u; i < ext_max && cnt < max_tms; i++) {
                uint16_t iid = ext[i].item_id;
                uint16_t mid = ext[i].move_id;
                uint16_t tmn = ext[i].tm_num;
                uint16_t tid = ext[i].tml_idx;
                if (iid == 0u || mid == 0u || tid < 101u || tid > 254u) break;
                uint32_t ofs = 8u + (uint32_t)(tid - 101u) * (uint32_t)s_dex.tml1_stride + byte_in_row;
                if (ofs >= s_dex.tml1_file_sz) continue;
                uint8_t b = 0u;
                DEX_ArcLoadDataOfs(s_dex.arc_tml1, TML1_FILE_IDX, ofs, 1u, &b);
                if ((b & bit_mask) != 0u && (move_cnt == 0u || mid < move_cnt)) {
                    if (tmn == 0u || tmn > 200u) {
                        hm7_compat = 1u;
                        hm7_move   = mid;
                    } else {
                        dst[cnt].move_id = mid;
                        dst[cnt].num     = tmn;
                        dst[cnt].is_hm   = 0u;
                        cnt++;
                    }
                }
            }
        }
    }

    // HM01..HM06
    for (uint32_t bit = 95u; bit < 101u && cnt < max_tms; bit++) {
        if ((s_dex.cur_p.tm_bits[bit >> 3] & (uint8_t)(1u << (bit & 7u))) != 0u) {
            uint16_t mid = ARM9_STD_TM_MOVE_TBL[bit - 3u];
            if (mid > 0u && (move_cnt == 0u || mid < move_cnt)) {
                dst[cnt].move_id = mid;
                dst[cnt].num     = (uint16_t)(bit - 94u);
                dst[cnt].is_hm   = 1u;
                cnt++;
            }
        }
    }
    if (hm7_compat && hm7_move > 0u && cnt < max_tms) {
        dst[cnt].move_id = hm7_move;
        dst[cnt].num     = 7u;
        dst[cnt].is_hm   = 1u;
        cnt++;
    }
    return cnt;
}

static uint32_t load_tutor_moves(const PersonalInfo* p, TmRow* dst, uint32_t max_tut) {
    uint32_t cnt = 0u;
    uint32_t move_cnt = get_arc_file_count(s_dex.arc_moves);
    const uint16_t* const tbls[5] = {
        kTutorSpecial, kTutorDriftveil, kTutorLentimas, kTutorHumilau, kTutorNacrene
    };
    const uint8_t lens[5] = { 7u, 15u, 17u, 13u, 15u };
    const uint32_t masks[5] = {
        (uint32_t)p->tut_special, p->tut_driftveil, p->tut_lentimas, p->tut_humilau, p->tut_nacrene
    };
    for (uint32_t c = 0u; c < 5u; c++) {
        uint32_t mask = masks[c];
        if (mask == 0u) continue;
        const uint16_t* t = tbls[c];
        uint32_t n = lens[c];
        for (uint32_t b = 0u; b < n && cnt < max_tut; b++) {
            if ((mask & (1u << b)) != 0u) {
                uint16_t mid = t[b];
                if (mid > 0u && (move_cnt == 0u || mid < move_cnt)) {
                    dst[cnt].move_id = mid;
                    dst[cnt].num     = (uint16_t)c; // Tutor city index (0..4)
                    dst[cnt].is_hm   = 0u;
                    dst[cnt].pad     = 0u;
                    cnt++;
                }
            }
        }
    }
    return cnt;
}

static void rebuild_active_move_list(void) {
    uint32_t cnt = 0u;
    if (s_dex.move_subtab == MOVES_SUB_LEVELUP) {
        for (uint32_t i = 0u; i < s_dex.lv_cnt && cnt < MAX_TM_MOVES; i++) {
            s_dex.active_list[cnt].move_id = s_dex.lv_cache[i].move_id;
            s_dex.active_list[cnt].num     = s_dex.lv_cache[i].level;
            s_dex.active_list[cnt].kind    = 0u;
            cnt++;
        }
    } else if (s_dex.move_subtab == MOVES_SUB_TMHM) {
        for (uint32_t i = 0u; i < s_dex.tm_cnt && cnt < MAX_TM_MOVES; i++) {
            s_dex.active_list[cnt].move_id = s_dex.tm_cache[i].move_id;
            s_dex.active_list[cnt].num     = s_dex.tm_cache[i].num;
            s_dex.active_list[cnt].kind    = s_dex.tm_cache[i].is_hm ? 2u : 1u;
            cnt++;
        }
    } else if (s_dex.move_subtab == MOVES_SUB_EGG) {
        for (uint32_t i = 0u; i < s_dex.egg_cnt && cnt < MAX_TM_MOVES; i++) {
            s_dex.active_list[cnt].move_id = s_dex.egg_cache[i].move_id;
            s_dex.active_list[cnt].num     = 0u;
            s_dex.active_list[cnt].kind    = 3u;
            cnt++;
        }
    } else {
        for (uint32_t i = 0u; i < s_dex.tut_cnt && cnt < MAX_TM_MOVES; i++) {
            s_dex.active_list[cnt].move_id = s_dex.tut_cache[i].move_id;
            s_dex.active_list[cnt].num     = s_dex.tut_cache[i].num;
            s_dex.active_list[cnt].kind    = 4u;
            cnt++;
        }
    }
    s_dex.active_cnt = (uint16_t)cnt;
}

static uint32_t lookup_entry_idx_for(uint32_t sp, uint32_t form) {
    if (form == 0u) return sp;
    PersonalInfo tp;
    load_personal(sp, 0u, &tp);
    return resolve_entry_idx(sp, form, tp.form_base, tp.form_cnt);
}

static uint32_t is_species_form_seen(void* zukan, uint32_t sp, uint32_t form, uint32_t heap_id);

static uint32_t has_seen_mega_for(uint32_t sp, uint32_t form) {
    if (!s_dex.arc_mega || s_dex.mega_file_sz < MEGA_TABLE_END_OFS) return 0u;
    uint32_t ofs = MEGA_TABLE_START_OFS;
    while (ofs + 18u <= MEGA_TABLE_END_OFS) {
        uint32_t rem = MEGA_TABLE_END_OFS - ofs;
        uint32_t chunk = (rem > sizeof(s_io_buf)) ? sizeof(s_io_buf) : rem;
        chunk = udiv_small(chunk, 18u) * 18u;
        if (chunk == 0u) break;
        DEX_ArcLoadDataOfs(s_dex.arc_mega, MEGA_TABLE_FILE_IDX, ofs, chunk, s_io_buf);
        for (uint32_t off = 0u; off + 18u <= chunk; off += 18u) {
            const uint8_t* r = s_io_buf + off;
            uint16_t rec_sp = (uint16_t)(r[0] | ((uint16_t)r[1] << 8));
            if (rec_sp == sp && r[8] == form && r[9] > 0u &&
                is_species_form_seen(s_dex.zukan, rec_sp, r[9], s_dex.heap_id)) {
                return 1u;
            }
        }
        ofs += chunk;
    }
    return 0u;
}

static uint32_t find_mega_base_form(uint32_t sp, uint32_t form, uint8_t* out_base_form) {
    if (form == 0u || !s_dex.arc_mega || s_dex.mega_file_sz < MEGA_TABLE_END_OFS) return 0u;
    uint32_t ofs = MEGA_TABLE_START_OFS;
    while (ofs + 18u <= MEGA_TABLE_END_OFS) {
        uint32_t rem = MEGA_TABLE_END_OFS - ofs;
        uint32_t chunk = (rem > sizeof(s_io_buf)) ? sizeof(s_io_buf) : rem;
        chunk = udiv_small(chunk, 18u) * 18u;
        if (chunk == 0u) break;
        DEX_ArcLoadDataOfs(s_dex.arc_mega, MEGA_TABLE_FILE_IDX, ofs, chunk, s_io_buf);
        for (uint32_t off = 0u; off + 18u <= chunk; off += 18u) {
            const uint8_t* r = s_io_buf + off;
            uint16_t rec_sp = (uint16_t)(r[0] | ((uint16_t)r[1] << 8));
            if (rec_sp == sp && r[9] == form) {
                if (out_base_form) *out_base_form = r[8];
                return 1u;
            }
        }
        ofs += chunk;
    }
    return 0u;
}

// Loads direct species evolutions (excluding Megas) for any (sp, form), returning count.
static uint32_t load_direct_species_evos(uint32_t sp, uint32_t form, EvoChainNode* out_nodes, uint32_t max_nodes) {
    if (!s_dex.arc_evos) return 0u;
    uint32_t fcnt = get_arc_file_count(s_dex.arc_evos);
    uint32_t entry_idx = lookup_entry_idx_for(sp, form);
    uint32_t idx = (entry_idx < fcnt) ? entry_idx : sp;
    if (idx >= fcnt) return 0u;

    uint32_t sz = DEX_ArcGetDataSize(s_dex.arc_evos, idx);
    if (sz > 60u) sz = 60u;
    if (sz < 6u) return 0u;
    uint8_t evo_raw[60];
    DEX_ArcLoadDataOfs(s_dex.arc_evos, idx, 0u, sz, evo_raw);

    uint32_t cnt = 0u;
    uint32_t slots = udiv_small(sz, 6u);
    for (uint32_t i = 0u; i < slots && cnt < max_nodes; i++) {
        uint16_t method = (uint16_t)(evo_raw[i * 6u + 0u] | ((uint16_t)evo_raw[i * 6u + 1u] << 8));
        uint16_t raw_t  = (uint16_t)(evo_raw[i * 6u + 4u] | ((uint16_t)evo_raw[i * 6u + 5u] << 8));
        uint16_t tsp    = raw_t & 0x7FFu;
        if (method == 0u || tsp == 0u) continue;
        uint32_t hi = (raw_t >> 11) & 0x1Fu;
        uint8_t tfm = 0u;
        if (hi > 0u) {
            tfm = (uint8_t)(hi - 1u);
        } else if (form > 0u) {
            PersonalInfo tp;
            load_personal(tsp, 0u, &tp);
            if (form < tp.form_cnt) tfm = (uint8_t)form;
        }
        // Deduplicate same target species in chain summary (e.g. Toxtricity Amped/Low Key or Wurmple)
        uint32_t dup = 0u;
        for (uint32_t k = 0u; k < cnt; k++) {
            if (out_nodes[k].sp == tsp && out_nodes[k].form == tfm) { dup = 1u; break; }
        }
        if (!dup) {
            out_nodes[cnt].sp   = tsp;
            out_nodes[cnt].form = tfm;
            out_nodes[cnt].pad  = 0u;
            cnt++;
        }
    }
    // Boundless Black 2 engine injects Eevee's 8th evolution (Water Stone -> Vaporeon)
    if (sp == 133u && form == 0u && cnt < max_nodes) {
        uint32_t has_vap = 0u;
        for (uint32_t k = 0u; k < cnt; k++) {
            if (out_nodes[k].sp == 134u) { has_vap = 1u; break; }
        }
        if (!has_vap) {
            out_nodes[cnt].sp   = 134u;
            out_nodes[cnt].form = 0u;
            out_nodes[cnt].pad  = 0u;
            cnt++;
        }
    }
    return cnt;
}

// Builds full Evolution Line chain (for Row 1) and interactive Jump Target list (for Row 2 + A/Y buttons)!
static uint32_t is_species_form_seen(void* zukan, uint32_t sp, uint32_t form, uint32_t heap_id) {
    if (!zukan || sp == 0u || !DEX_ZukanSave_IsSeen(zukan, sp)) {
        return 0u;
    }
    uint32_t dex_fc = DEX_AL4_GetDexFormCount(sp);
    if (dex_fc <= 1u) {
        return (form == 0u) ? 1u : 0u;
    }
    if (form >= dex_fc) {
        return 0u;
    }
    uint32_t sex = 0u, rare = 0u, disp_form = 0u;
    DEX_ZukanSave_GetDisplayInfo(zukan, sp, &sex, &rare, &disp_form, heap_id);
    if (disp_form == form) {
        return 1u;
    }
    if (DEX_ZukanSave_HasSeenVariant(zukan, sp, 2u, 0u, form) ||
        DEX_ZukanSave_HasSeenVariant(zukan, sp, 2u, 1u, form)) {
        return 1u;
    }
    return 0u;
}

static void resolve_seen_sex_rare_for_form(void* zukan, uint32_t sp, uint32_t form, uint32_t heap_id,
                                           uint32_t* out_sex, uint32_t* out_rare) {
    uint32_t sex = 0u, rare = 0u, disp_form = 0u;
    if (zukan && DEX_ZukanSave_IsSeen(zukan, sp)) {
        DEX_ZukanSave_GetDisplayInfo(zukan, sp, &sex, &rare, &disp_form, heap_id);
        if (sex > 2u)  sex  = 0u;
        if (rare > 1u) rare = 0u;
        if (form != disp_form &&
            !DEX_ZukanSave_HasSeenVariant(zukan, sp, sex, rare, form) &&
            DEX_ZukanSave_HasSeenVariant(zukan, sp, sex, rare ^ 1u, form)) {
            rare ^= 1u;
        }
    }
    if (out_sex)  *out_sex  = sex;
    if (out_rare) *out_rare = rare;
}

static void commit_displayed_form(void* zukan, uint32_t sp, uint32_t form, uint32_t heap_id) {
    if (!zukan || sp == 0u || !is_species_form_seen(zukan, sp, form, heap_id)) return;
    uint32_t sex = 0u, rare = 0u;
    resolve_seen_sex_rare_for_form(zukan, sp, form, heap_id, &sex, &rare);
    DEX_AL4_SelectDisplayVariant(zukan, sp, sex, rare, form);
}

static uint32_t evo_jump_has_target(uint32_t jcnt, uint16_t tsp, uint8_t tfm) {
    if (tsp == s_dex.species && tfm == s_dex.form) return 1u;
    for (uint32_t i = 0u; i < jcnt; i++) {
        if (s_dex.evo_jumps[i].target_sp == tsp && s_dex.evo_jumps[i].target_form == tfm) {
            return 1u;
        }
    }
    return 0u;
}

static void build_evo_line_cache(uint32_t cur_entry_idx) {
    s_dex.evo_chain_cnt     = 0u;
    s_dex.evo_chain_cur     = 0u;
    s_dex.evo_tail_branches = 0u;
    s_dex.evo_tail_all_seen = 0u;
    s_dex.evo_has_mega      = 0u;
    s_dex.evo_jump_cnt      = 0u;

    // Detect if currently viewing a Mega/Primal/Ultra form (e.g. Mega Charizard X -> base Charizard)
    uint8_t  mega_base_form = 0u;
    uint32_t is_mega_form   = find_mega_base_form(s_dex.species, s_dex.form, &mega_base_form);

    uint16_t line_sp   = s_dex.species;
    uint8_t  line_form = is_mega_form ? mega_base_form : s_dex.form;
    uint32_t line_entry = is_mega_form ? lookup_entry_idx_for(line_sp, line_form) : cur_entry_idx;

    // 1. Walk kDexPreEvoTable backwards up to 2 hops to find ancestors (Root -> ... -> Current)
    EvoChainNode anc[3];
    uint32_t anc_cnt = 0u;
    uint32_t walk_entry = line_entry;
    for (uint32_t step = 0u; step < 2u; step++) {
        if (walk_entry == 0u || walk_entry >= DEX_PREEVO_CAP) break;
        uint16_t packed = kDexPreEvoTable[walk_entry];
        if (packed == 0u || packed == 0x5052u || packed == 0x4556u) break;
        uint16_t psp = packed & 0x7FFu;
        uint8_t  pfm = (uint8_t)((packed >> 11) & 0x1Fu);
        if (psp == 0u || psp == line_sp) break;
        anc[anc_cnt].sp   = psp;
        anc[anc_cnt].form = pfm;
        anc[anc_cnt].pad  = 0u;
        anc_cnt++;
        walk_entry = lookup_entry_idx_for(psp, pfm);
    }

    // Push ancestors from root -> direct pre-evo
    for (int32_t i = (int32_t)anc_cnt - 1; i >= 0 && s_dex.evo_chain_cnt < MAX_EVO_CHAIN; i--) {
        s_dex.evo_chain[s_dex.evo_chain_cnt++] = anc[i];
    }
    // Push current stage
    s_dex.evo_chain_cur = s_dex.evo_chain_cnt;
    if (s_dex.evo_chain_cnt < MAX_EVO_CHAIN) {
        s_dex.evo_chain[s_dex.evo_chain_cnt].sp   = line_sp;
        s_dex.evo_chain[s_dex.evo_chain_cnt].form = line_form;
        s_dex.evo_chain[s_dex.evo_chain_cnt].pad  = 0u;
        s_dex.evo_chain_cnt++;
    }

    // 2. Walk forward along linear evolutions (stop & note branch count if >=2 distinct species!)
    uint16_t f_sp = line_sp;
    uint8_t  f_fm = line_form;
    for (uint32_t step = 0u; step < 2u && s_dex.evo_chain_cnt < MAX_EVO_CHAIN; step++) {
        EvoChainNode nexts[10];
        uint32_t n = load_direct_species_evos(f_sp, f_fm, nexts, 10u);
        if (n == 0u) break;
        if (n == 1u) {
            if (nexts[0].sp == f_sp) break;
            s_dex.evo_chain[s_dex.evo_chain_cnt++] = nexts[0];
            f_sp = nexts[0].sp;
            f_fm = nexts[0].form;
        } else {
            uint32_t same_sp = 1u;
            for (uint32_t k = 1u; k < n; k++) {
                if (nexts[k].sp != nexts[0].sp) { same_sp = 0u; break; }
            }
            if (same_sp) {
                s_dex.evo_chain[s_dex.evo_chain_cnt++] = nexts[0];
                f_sp = nexts[0].sp;
                f_fm = nexts[0].form;
            } else {
                s_dex.evo_tail_branches = (uint8_t)n;
                uint32_t all_seen = 1u;
                for (uint32_t k = 0u; k < n; k++) {
                    if (!is_species_form_seen(s_dex.zukan, nexts[k].sp, nexts[k].form, s_dex.heap_id)) {
                        all_seen = 0u;
                        break;
                    }
                }
                s_dex.evo_tail_all_seen = (uint8_t)all_seen;
                break;
            }
        }
    }

    // Only advertise +M when at least one Mega/Primal/Ultra form in this line has been seen
    if (is_mega_form || has_seen_mega_for(line_sp, line_form)) {
        s_dex.evo_has_mega = 1u;
    } else if (s_dex.evo_tail_branches == 0u && s_dex.evo_chain_cnt > 0u) {
        const EvoChainNode* tail = &s_dex.evo_chain[s_dex.evo_chain_cnt - 1u];
        if (has_seen_mega_for(tail->sp, tail->form)) {
            s_dex.evo_has_mega = 1u;
        }
    }

    // 3. Populate interactive jump list strictly with SEEN targets:
    //    (a) Direct forward evos & Megas if seen; if a direct non-Mega stage is unseen,
    //        bridge across it to any seen Stage 3 descendants so missing middle stages don't dead-end.
    //    (b) Return to Base Form if currently viewing a Mega/Primal form (when seen).
    //    (c) Nearest seen ancestor (direct Pre-Evo if seen, else Stage 1 Base Stage if seen).
    uint32_t jcnt = 0u;
    for (uint32_t i = 0u; i < s_dex.evo_cnt && jcnt < MAX_EVO_JUMPS; i++) {
        const EvoRow* e = &s_dex.evo_cache[i];
        if (is_species_form_seen(s_dex.zukan, e->target_sp, e->target_form, s_dex.heap_id)) {
            if (!evo_jump_has_target(jcnt, e->target_sp, e->target_form)) {
                s_dex.evo_jumps[jcnt] = *e;
                s_dex.evo_jumps[jcnt].flags |= EVO_FLAG_SEEN;
                jcnt++;
            }
        } else if ((e->flags & EVO_FLAG_MEGA) == 0u) {
            EvoChainNode nexts[10];
            uint32_t n2 = load_direct_species_evos(e->target_sp, e->target_form, nexts, 10u);
            for (uint32_t k = 0u; k < n2 && jcnt < MAX_EVO_JUMPS; k++) {
                if (is_species_form_seen(s_dex.zukan, nexts[k].sp, nexts[k].form, s_dex.heap_id) &&
                    !evo_jump_has_target(jcnt, nexts[k].sp, nexts[k].form)) {
                    s_dex.evo_jumps[jcnt].target_sp   = nexts[k].sp;
                    s_dex.evo_jumps[jcnt].target_form = nexts[k].form;
                    s_dex.evo_jumps[jcnt].method      = 0u;
                    s_dex.evo_jumps[jcnt].param       = 0u;
                    s_dex.evo_jumps[jcnt].flags       = EVO_FLAG_SEEN | EVO_FLAG_SKIP_STAGE;
                    jcnt++;
                }
            }
        }
    }
    if (is_mega_form && jcnt < MAX_EVO_JUMPS &&
        is_species_form_seen(s_dex.zukan, s_dex.species, mega_base_form, s_dex.heap_id) &&
        !evo_jump_has_target(jcnt, s_dex.species, mega_base_form)) {
        s_dex.evo_jumps[jcnt].target_sp   = s_dex.species;
        s_dex.evo_jumps[jcnt].target_form = mega_base_form;
        s_dex.evo_jumps[jcnt].method      = 0u;
        s_dex.evo_jumps[jcnt].param       = 0u;
        s_dex.evo_jumps[jcnt].flags       = EVO_FLAG_BASEFORM | EVO_FLAG_SEEN;
        jcnt++;
    }
    for (uint32_t step = 0u; step < anc_cnt && jcnt < MAX_EVO_JUMPS; step++) {
        if (is_species_form_seen(s_dex.zukan, anc[step].sp, anc[step].form, s_dex.heap_id)) {
            if (!evo_jump_has_target(jcnt, anc[step].sp, anc[step].form)) {
                s_dex.evo_jumps[jcnt].target_sp   = anc[step].sp;
                s_dex.evo_jumps[jcnt].target_form = anc[step].form;
                s_dex.evo_jumps[jcnt].method      = 0u;
                s_dex.evo_jumps[jcnt].param       = 0u;
                s_dex.evo_jumps[jcnt].flags       = (uint8_t)(EVO_FLAG_PREEVO | EVO_FLAG_SEEN |
                                                              ((step > 0u) ? EVO_FLAG_SKIP_STAGE : 0u));
                jcnt++;
            }
            break;
        }
    }
    s_dex.evo_jump_cnt = (uint8_t)jcnt;
    if (s_dex.evo_sel >= s_dex.evo_jump_cnt) {
        s_dex.evo_sel = 0u;
    }
}

// Loads Personal + Evos + Megas + Evolution Line + Learnset + Egg + TM/HM ONCE per (species, form)!
static void ensure_species_caches(void) {
    if (s_dex.cache_valid && s_dex.cache_species == s_dex.species && s_dex.cache_form == s_dex.form) {
        rebuild_active_move_list();
        return;
    }

    load_personal(s_dex.species, s_dex.form, &s_dex.cur_p);
    s_dex.form_cnt = s_dex.cur_p.form_cnt;
    if (s_dex.form >= s_dex.form_cnt) {
        s_dex.form = 0u;
        load_personal(s_dex.species, 0u, &s_dex.cur_p);
    }

    // Count seen forms so Form X/N and START cycling reflect only seen forms!
    uint32_t seen_cnt = 0u;
    uint32_t seen_pos = 1u;
    for (uint32_t f = 0u; f < s_dex.form_cnt; f++) {
        if (f == s_dex.form || is_species_form_seen(s_dex.zukan, s_dex.species, f, s_dex.heap_id)) {
            seen_cnt++;
            if (f == s_dex.form) seen_pos = seen_cnt;
        }
    }
    s_dex.seen_form_cnt = (uint8_t)(seen_cnt > 0u ? seen_cnt : 1u);
    s_dex.seen_form_pos = (uint8_t)seen_pos;

    uint32_t entry_idx = resolve_entry_idx(s_dex.species, s_dex.form, s_dex.cur_p.form_base, s_dex.cur_p.form_cnt);
    s_dex.evo_cnt = (uint16_t)load_evos_and_megas(s_dex.species, s_dex.form, entry_idx, s_dex.evo_cache, MAX_EVO_ROWS);
    if (!s_is_moves_tab) {
        build_evo_line_cache(entry_idx);
    }
    if (s_is_moves_tab) {
        s_dex.lv_cnt  = (uint16_t)load_levelup_moves(s_dex.species, entry_idx, s_dex.lv_cache, MAX_LV_MOVES);
        s_dex.egg_cnt = (uint16_t)load_egg_moves(s_dex.species, s_dex.form, s_dex.egg_cache, MAX_EGG_MOVES);
        s_dex.tm_cnt  = (uint16_t)load_tm_moves(entry_idx, s_dex.tm_cache, MAX_TM_MOVES);
        s_dex.tut_cnt = (uint16_t)load_tutor_moves(&s_dex.cur_p, s_dex.tut_cache, MAX_TUT_MOVES);
    } else {
        s_dex.lv_cnt  = 0u;
        s_dex.egg_cnt = 0u;
        s_dex.tm_cnt  = 0u;
        s_dex.tut_cnt = 0u;
    }

    s_dex.cache_species = s_dex.species;
    s_dex.cache_form    = s_dex.form;
    s_dex.cache_valid   = 1u;
    rebuild_active_move_list();
}

// ============================================================================
// Evolution Formatting (Matches Boundless Black 2 Evolution Engine Codec)
// ============================================================================

static void format_evo_condition(LocalStrBuf* sb, const EvoRow* e, uint32_t src_species) {
    if (e->flags & 1u) { // Mega / Primal / Ultra
        if (e->method == 1u) {
            sb_append_ascii(sb, "Hold ");
            sb_append_msg(sb, s_dex.msg_items, e->param, 20u);
        } else if (e->method == 2u) {
            sb_append_ascii(sb, "Know ");
            sb_append_msg(sb, s_dex.msg_moves, e->param, 20u);
        } else {
            sb_append_ascii(sb, "Mega Evolution");
        }
        return;
    }

    uint32_t m = e->method;
    uint32_t p = e->param;
    switch (m) {
        case 1u:
        case 39u: sb_append_ascii(sb, "Friendship"); break;
        case 2u:
        case 36u: sb_append_ascii(sb, "Friendship (Day)"); break;
        case 3u:
        case 37u: sb_append_ascii(sb, "Friendship (Night)"); break;
        case 4u:  sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); break;
        case 5u:  sb_append_ascii(sb, "Link Cable / Trade"); break;
        case 6u:  sb_append_ascii(sb, "Trade w/ "); sb_append_msg(sb, s_dex.msg_items, p, 18u); break;
        case 7u:
            if (p > 0u) {
                sb_append_ascii(sb, "Trade w/ ");
                sb_append_msg(sb, s_dex.msg_species, p, 16u);
            } else if (src_species == 588u) {
                sb_append_ascii(sb, "Trade w/ Shelmet");
            } else if (src_species == 616u) {
                sb_append_ascii(sb, "Trade w/ Karrablast");
            } else {
                sb_append_ascii(sb, "Link Cable / Trade");
            }
            break;
        case 8u:
        case 44u: sb_append_msg(sb, s_dex.msg_items, p, 18u); break;
        case 9u:  sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " Atk>Def"); break;
        case 10u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " Atk=Def"); break;
        case 11u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " Atk<Def"); break;
        case 12u:
        case 13u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); break;
        case 14u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " +Slot"); break;
        case 15u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " Split"); break;
        case 16u: sb_append_ascii(sb, "High Beauty"); break;
        case 17u: sb_append_msg(sb, s_dex.msg_items, p, 16u); sb_append_ascii(sb, " (M)"); break;
        case 18u: sb_append_msg(sb, s_dex.msg_items, p, 16u); sb_append_ascii(sb, " (F)"); break;
        case 19u: sb_append_ascii(sb, "Hold "); sb_append_msg(sb, s_dex.msg_items, p, 16u); sb_append_ascii(sb, " Day"); break;
        case 20u: sb_append_ascii(sb, "Hold "); sb_append_msg(sb, s_dex.msg_items, p, 16u); sb_append_ascii(sb, " Ngt"); break;
        case 21u: sb_append_ascii(sb, "Know "); sb_append_msg(sb, s_dex.msg_moves, p, 18u); break;
        case 22u: sb_append_ascii(sb, "w/ "); sb_append_msg(sb, s_dex.msg_species, p, 16u); break;
        case 23u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " (Male)"); break;
        case 24u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " (Female)"); break;
        case 25u: sb_append_ascii(sb, "Chargestone Cave"); break;
        case 26u: sb_append_ascii(sb, "Moss Rock"); break;
        case 27u: sb_append_ascii(sb, "Ice Rock"); break;
        case 32u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " (Day)"); break;
        case 33u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " (Night)"); break;
        case 34u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p & 0xFFu); sb_append_ascii(sb, " +Dark"); break;
        case 35u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " (Rain)"); break;
        case 38u: sb_append_ascii(sb, "Walk 1000 / Lv. Up"); break;
        case 41u: sb_append_msg(sb, s_dex.msg_items, p, 16u); sb_append_ascii(sb, " (Night)"); break;
        case 42u: sb_append_ascii(sb, "Friend + Fairy Move"); break;
        case 43u: sb_append_ascii(sb, "Lv. "); sb_append_u32(sb, p); sb_append_ascii(sb, " (Dusk)"); break;
        case 45u:
            sb_append_ascii(sb, "Lv. ");
            sb_append_u32(sb, p & 0xFFu);
            sb_append_ascii(sb, (p & 0x100u) ? " (Low Key)" : " (Amped)");
            break;
        default:
            sb_append_ascii(sb, "Method "); sb_append_u32(sb, m); break;
    }
}

static uint32_t is_gmax_item(uint16_t item_id) {
    if (item_id == 0u || !s_dex.msg_items) return 0u;
    LocalStrBuf sb;
    sb_init(&sb);
    sb_append_msg(&sb, s_dex.msg_items, item_id, 24u);
    if (sb.len >= 2u && sb.chars[sb.len - 2u] == (uint16_t)' ' && sb.chars[sb.len - 1u] == (uint16_t)'G') {
        return 1u;
    }
    return 0u;
}

static void format_evo_line(LocalStrBuf* sb, const EvoRow* e, uint32_t src_species) {
    sb_init(sb);
    if (e->flags & 1u) {
        if (e->target_form > 0u) {
            sb_append_ascii(sb, "F");
            sb_append_u32(sb, (uint32_t)e->target_form + 1u);
            sb_append_ascii(sb, ": ");
        }
        format_evo_condition(sb, e, src_species);
    } else {
        sb_append_msg(sb, s_dex.msg_species, e->target_sp, 14u);
        if ((e->flags & 2u) && e->target_form > 0u) {
            sb_append_ascii(sb, " [F");
            sb_append_u32(sb, (uint32_t)e->target_form + 1u);
            sb_append_ascii(sb, "]");
        }
        sb_append_ascii(sb, "  ");
        format_evo_condition(sb, e, src_species);
    }
}

// ============================================================================
// INFO Tab Renderer — Native Pokédex Palette + Official BW2 Type Icon Sprites!
// ============================================================================

// Renders ALL 4x and 2x weaknesses using authentic BW2 32x12 Type icons (a/0/8/2[34..51]).
// Automatically expands to a clean Row 2 subbox whenever 5+ weaknesses exist (e.g. Tyranitar/Abomasnow),
// so NO weakness is ever dropped! Returns number of weakness rows used (1 or 2).
static uint32_t render_weakness_icons(void* bmp, uint32_t ribbon_y, uint32_t t1, uint32_t t2) {
    uint8_t w4[8], w2[12];
    uint32_t n4 = 0u, n2 = 0u;
    for (uint32_t atk = 0u; atk < 18u; atk++) {
        uint32_t m = kTypeChart[atk][t1];
        if (t2 != t1) m = m * kTypeChart[atk][t2];
        else          m = m * 2u;
        if (m >= 16u && n4 < 8u)      w4[n4++] = (uint8_t)atk;
        else if (m >= 8u && n2 < 12u) w2[n2++] = (uint8_t)atk;
    }

    if (n4 == 0u && n2 == 0u) {
        draw_text(bmp, 86, (int32_t)ribbon_y, "None", COL_INK, COL_TEXT_SH);
        return 1u;
    }

    // INFO win_top starts at posY = 2 tiles (+16px physical screen offset!)
    // Weak ribbon is 16px tall (top border ribbon_y, 1px paper ribbon_y+1, 12px icon ribbon_y+2..+13, 1px paper +14, bot border +15)
    // Weak Row 2 subbox is 15px tall (1px paper row2_y, 12px icon row2_y+1..+12, 1px paper +13, bot border +14)
    const int32_t scr_y_off = 16;
    const uint32_t row1_max_x = 246u;
    const uint32_t row2_y = ribbon_y + 16u;
    uint32_t used_row2 = 0u;

    // Pre-calculate exact Row 1 width so 4x and 2x NEVER split awkwardly mid-group!
    // If both 4x and 2x exist and won't ALL fit on Row 1, place 4x on Row 1 and ALL 2x cleanly on Row 2!
    uint32_t w4_total = (n4 > 0u) ? (15u + n4 * 33u) : 0u;
    uint32_t w2_total = (n2 > 0u) ? (15u + n2 * 33u) : 0u;
    uint32_t gap_4_2  = (n4 > 0u && n2 > 0u) ? 4u : 0u;
    uint32_t all_fit_row1 = (85u + w4_total + gap_4_2 + w2_total <= row1_max_x + 1u);

    uint32_t x = 85u;
    uint32_t cur_row = 0u;

    if (n4 > 0u) {
        draw_text(bmp, (int32_t)x, (int32_t)ribbon_y + 1, "4x", COL_CRIMSON, COL_TEXT_SH);
        x += 15u;
        for (uint32_t i = 0u; i < n4; i++) {
            if (cur_row == 0u && (x + 32u) > row1_max_x) {
                cur_row = 1u;
                used_row2 = 1u;
                draw_summary_subbox(bmp, 10u, row2_y, 236u, 15u);
                x = 15u;
            }
            if (x + 32u > 244u) break;
            int32_t vis_y = (cur_row == 0u) ? ((int32_t)ribbon_y + 2 + scr_y_off) : ((int32_t)row2_y + 1 + scr_y_off);
            if (!add_top_type_icon(w4[i], (int32_t)x, vis_y)) {
                draw_pill_badge(bmp, x, (cur_row == 0u) ? (ribbon_y + 2u) : (row2_y + 1u), 28u, 12u, COL_CRIMSON, kTypeShort[w4[i]]);
            }
            x += 33u;
        }
        if (n2 > 0u) x += 4u;
    }

    if (n2 > 0u) {
        // When both 4x and 2x exist and don't all fit on Row 1, start the entire 2x group cleanly on Row 2!
        if (cur_row == 0u && n4 > 0u && !all_fit_row1) {
            cur_row = 1u;
            used_row2 = 1u;
            draw_summary_subbox(bmp, 10u, row2_y, 236u, 15u);
            x = 15u;
        }
        draw_text(bmp, (int32_t)x, (cur_row == 0u) ? ((int32_t)ribbon_y + 1) : (int32_t)row2_y, "2x", COL_INK, COL_TEXT_SH);
        x += 15u;

        for (uint32_t i = 0u; i < n2; i++) {
            if (cur_row == 0u && (x + 32u) > row1_max_x) {
                cur_row = 1u;
                used_row2 = 1u;
                draw_summary_subbox(bmp, 10u, row2_y, 236u, 15u);
                x = 30u; // Clean indent matching 2x column when pure-2x overflows past 4 icons
            }
            if (x + 32u > 244u) break;
            int32_t vis_y = (cur_row == 0u) ? ((int32_t)ribbon_y + 2 + scr_y_off) : ((int32_t)row2_y + 1 + scr_y_off);
            if (!add_top_type_icon(w2[i], (int32_t)x, vis_y)) {
                draw_pill_badge(bmp, x, (cur_row == 0u) ? (ribbon_y + 2u) : (row2_y + 1u), 28u, 12u, COL_ORANGE, kTypeShort[w2[i]]);
            }
            x += 33u;
        }
    }

    return used_row2 ? 2u : 1u;
}

static void render_info_top_screen(void* bmp) {
    clear_top_icons();
    const PersonalInfo* p = &s_dex.cur_p;
    uint32_t bst = (uint32_t)p->hp + p->atk + p->def + p->spa + p->spd + p->spe;

    // 1. Native Pokédex Crimson 8x8 Grid seamlessly matching the bottom screen!
    DEX_BitmapFill(bmp, COL_CLEAR);
    draw_pokedex_grid(bmp, 6u, 170u);

    // 2. Unified Pokédex + Summary Split Stat Panel (y=6..80, h=75 — clean 1px+ padding top & bottom!)
    draw_summary_stat_panel(bmp, 6u, 80u, 6u, 170u, 75u, 12u);

    LocalStrBuf sb;
    const uint8_t stats[6] = { p->hp, p->atk, p->def, p->spa, p->spd, p->spe };
    for (uint32_t i = 0u; i < 6u; i++) {
        uint32_t y = 8u + i * 10u;
        uint32_t val = stats[i];

        sb_init(&sb);
        sb_append_ascii(&sb, kStatLabels[i]);
        uint32_t lw = s_dex.font ? DEX_Font_GetWidth(&sb, s_dex.font, 0u) : 32u;
        int32_t dot_x = 74 - (int32_t)lw - 6;
        if (dot_x > 8) fill_rect(bmp, (uint32_t)dot_x, y + 4u, 2u, 2u, COL_TEXT_SH);
        draw_text_right(bmp, 74, (int32_t)y - 2, &sb, COL_WHITE, COL_BLACK);

        sb_init(&sb);
        sb_append_u32(&sb, val);
        draw_text_right(bmp, 108, (int32_t)y - 2, &sb, COL_INK, COL_TEXT_SH);

        uint32_t bar_x = 114u;
        uint32_t bar_w = 118u;
        fill_rect(bmp, bar_x,      y + 2u, bar_w,      6u, COL_BLACK);
        fill_rect(bmp, bar_x + 1u, y + 3u, bar_w - 2u, 4u, COL_CHARCOAL);

        uint32_t capped = val > 200u ? 200u : val;
        uint32_t fill_w = udiv_small(capped * (bar_w - 2u), 200u);
        if (fill_w < 3u && val > 0u) fill_w = 3u;
        uint32_t bar_col = (val >= 120u) ? COL_BLUE
                         : (val >= 90u)  ? COL_GREEN
                         : (val >= 60u)  ? COL_ORANGE
                         : COL_CRIMSON;
        fill_rect(bmp, bar_x + 1u, y + 3u, fill_w, 4u, bar_col);
    }

    // Crisp divider + Total & Catch Rate row (divider y=68, glyphs 69..78, 1px paper 79, bot border 80)
    fill_rect(bmp, 81u, 68u, 168u, 1u, COL_TEXT_SH);
    sb_init(&sb);
    sb_append_ascii(&sb, "Total");
    uint32_t tot_w = s_dex.font ? DEX_Font_GetWidth(&sb, s_dex.font, 0u) : 28u;
    fill_rect(bmp, (uint32_t)(74 - (int32_t)tot_w - 6), 73u, 2u, 2u, COL_YELLOW);
    draw_text_right(bmp, 74, 67, &sb, COL_WHITE, COL_BLACK);

    sb_init(&sb);
    sb_append_u32(&sb, bst);
    draw_text_right(bmp, 108, 67, &sb, COL_INK, COL_TEXT_SH);

    draw_text(bmp, 122, 67, "SEL 1/2", COL_CHAR_LIGHT, COL_TEXT_SH);

    sb_init(&sb);
    sb_append_ascii(&sb, "Catch ");
    sb_append_u32(&sb, p->catch_rate);
    draw_text_right(bmp, 245, 67, &sb, COL_INK, COL_TEXT_SH);

    // 3. Pokédex Charcoal + Paper "Ability >>" Ribbon (y=83..97, h=15) + HA Subbox (y=98..111, h=14)
    draw_summary_ribbon(bmp, 83u, 15u, 68u, "Ability");
    sb_init(&sb);
    if (p->abil1 > 0u) {
        sb_append_msg(&sb, s_dex.msg_abils, p->abil1, 24u);
        if (p->abil2 > 0u && p->abil2 != p->abil1) {
            sb_append_ascii(&sb, " / ");
            sb_append_msg(&sb, s_dex.msg_abils, p->abil2, 24u);
        }
    } else {
        sb_append_ascii(&sb, "None");
    }
    draw_text_sb_fit(bmp, 88, 83, 158u, &sb, COL_INK, COL_TEXT_SH);

    draw_summary_subbox(bmp, 10u, 98u, 236u, 14u);
    uint32_t has_unique_ha = (p->abil_h > 0u && p->abil_h != p->abil1 && p->abil_h != p->abil2);
    draw_micro_tag(bmp, 14u, 99u, has_unique_ha ? COL_CRIMSON : COL_CHAR_LIGHT, 0u);
    uint32_t ha_max_w = 204u;
    if (s_dex.seen_form_cnt > 1u) {
        LocalStrBuf fb;
        sb_init(&fb);
        sb_append_ascii(&fb, "Form ");
        sb_append_u32(&fb, (uint32_t)s_dex.seen_form_pos);
        sb_append_ascii(&fb, "/");
        sb_append_u32(&fb, (uint32_t)s_dex.seen_form_cnt);
        uint32_t fw = s_dex.font ? DEX_Font_GetWidth(&fb, s_dex.font, 0u) : 44u;
        draw_text_right(bmp, 242, 97, &fb, COL_CHAR_LIGHT, COL_TEXT_SH);
        ha_max_w = (200u > fw) ? (200u - fw) : 130u;
    }
    sb_init(&sb);
    if (p->abil_h > 0u) {
        sb_append_msg(&sb, s_dex.msg_abils, p->abil_h, 28u);
    } else {
        sb_append_ascii(&sb, "None");
    }
    draw_text_sb_fit(bmp, 36, 97, ha_max_w, &sb, COL_INK, COL_TEXT_SH);

    // 4. Chamfered "Weak >>" Ribbon (y=114..129, h=16) + optional Row 2 (y=130..144, h=15)
    draw_summary_ribbon(bmp, 114u, 16u, 68u, "Weak");
    uint32_t weak_rows = render_weakness_icons(bmp, 114u, p->type1, p->type2);

    // 5. Native Evolution Line Chain (h=15) + Interactive Jump Subbox (h=14) — ZERO border collisions!
    uint32_t chain_cnt = s_dex.evo_chain_cnt;
    uint32_t jcnt      = s_dex.evo_jump_cnt;
    uint32_t evo_y     = (weak_rows >= 2u) ? 147u : ((jcnt > 0u) ? 135u : 140u);
    draw_summary_ribbon(bmp, evo_y, 15u, 68u, "Evo");

    if (chain_cnt <= 1u && s_dex.evo_tail_branches == 0u && !s_dex.evo_has_mega) {
        draw_text(bmp, 88, (int32_t)evo_y, "No Evolutions", COL_INK, COL_TEXT_SH);
    } else {
        const uint32_t max_chain_w = 156u;
        uint32_t extra_w = 0u;
        if (s_dex.evo_tail_branches > 1u) extra_w += 44u; // " ▶ 8 Evos"
        if (s_dex.evo_has_mega)           extra_w += 22u; // " +M"

        uint32_t total_w = extra_w;
        uint32_t node_w[MAX_EVO_CHAIN];
        uint8_t  node_seen_arr[MAX_EVO_CHAIN];
        for (uint32_t i = 0u; i < chain_cnt; i++) {
            uint32_t is_cur = (i == s_dex.evo_chain_cur);
            uint32_t seen = is_cur || is_species_form_seen(s_dex.zukan, s_dex.evo_chain[i].sp, s_dex.evo_chain[i].form, s_dex.heap_id);
            node_seen_arr[i] = (uint8_t)seen;
            sb_init(&sb);
            if (seen) {
                sb_append_msg(&sb, s_dex.msg_species, s_dex.evo_chain[i].sp, 14u);
            } else {
                sb_append_ascii(&sb, "?????");
            }
            node_w[i] = s_dex.font ? DEX_Font_GetWidth(&sb, s_dex.font, 0u) : 40u;
            total_w += node_w[i];
            if (i > 0u) total_w += 8u;
        }

        uint32_t avail_names = (max_chain_w > extra_w + (chain_cnt > 1u ? (chain_cnt - 1u) * 8u : 0u))
                               ? (max_chain_w - extra_w - (chain_cnt > 1u ? (chain_cnt - 1u) * 8u : 0u))
                               : 40u;
        uint32_t per_node_cap = (chain_cnt > 0u) ? udiv_small(avail_names, chain_cnt) : 60u;
        if (per_node_cap < 28u) per_node_cap = 28u;

        uint32_t cx = 87u;
        for (uint32_t i = 0u; i < chain_cnt; i++) {
            if (i > 0u) {
                if (cx + 10u > 246u) break;
                draw_tri_arrow(bmp, cx + 1u, evo_y + 4u, 1u, COL_CHARCOAL);
                cx += 7u;
            }
            uint32_t is_cur = (i == s_dex.evo_chain_cur);
            uint32_t node_seen = node_seen_arr[i];
            sb_init(&sb);
            if (node_seen) {
                sb_append_msg(&sb, s_dex.msg_species, s_dex.evo_chain[i].sp, 14u);
            } else {
                sb_append_ascii(&sb, "?????");
            }
            uint32_t cap = (total_w <= max_chain_w) ? 156u : per_node_cap;
            if (total_w > max_chain_w && is_cur && cap + 10u < avail_names) {
                cap += 6u;
            }
            if (node_seen && s_dex.font && DEX_Font_GetWidth(&sb, s_dex.font, 0u) > cap) {
                while (sb.len > 2u) {
                    sb.len--;
                    sb.chars[sb.len] = (uint16_t)'.';
                    sb.chars[sb.len + 1u] = 0xFFFFu;
                    sb.len++;
                    uint32_t w = DEX_Font_GetWidth(&sb, s_dex.font, 0u);
                    if (w <= cap) break;
                    sb.len--;
                    sb.chars[sb.len] = 0xFFFFu;
                }
            }
            uint32_t w = s_dex.font ? DEX_Font_GetWidth(&sb, s_dex.font, 0u) : 36u;
            if (cx + w > 246u) {
                sb_fit_width(&sb, (246u > cx) ? (246u - cx) : 0u);
                w = s_dex.font ? DEX_Font_GetWidth(&sb, s_dex.font, 0u) : 0u;
            }
            draw_text_sb(bmp, (int32_t)cx, (int32_t)evo_y, &sb,
                         is_cur ? COL_CRIMSON : (node_seen ? COL_INK : COL_CHAR_LIGHT), COL_TEXT_SH);
            if (is_cur && w > 2u) {
                fill_rect(bmp, cx, evo_y + 12u, w, 1u, COL_CRIMSON);
            }
            cx += w + 2u;
        }

        if (s_dex.evo_tail_branches > 1u && cx + 38u <= 246u) {
            draw_tri_arrow(bmp, cx + 1u, evo_y + 4u, 1u, COL_CHARCOAL);
            cx += 7u;
            sb_init(&sb);
            if (s_dex.evo_tail_all_seen) {
                sb_append_u32(&sb, s_dex.evo_tail_branches);
                sb_append_ascii(&sb, " Evos");
            } else {
                sb_append_ascii(&sb, "?????");
            }
            draw_text_sb(bmp, (int32_t)cx, (int32_t)evo_y, &sb, COL_CHAR_LIGHT, COL_TEXT_SH);
            cx += (s_dex.font ? DEX_Font_GetWidth(&sb, s_dex.font, 0u) : 32u) + 2u;
        }
        if (s_dex.evo_has_mega && cx + 18u <= 244u) {
            draw_micro_tag(bmp, cx + 1u, evo_y + 2u, COL_BLUE, 1u);
        }
    }

    // Row 2: Seen-only Evo jump bar — 1 seen target: Ⓐ jumps directly; 2+ seen targets: Ⓐ/Ⓨ opens picker!
    if (jcnt > 0u) {
        const EvoRow* jt = &s_dex.evo_jumps[0];
        uint32_t sub_y = evo_y + 15u;
        uint32_t sub_h = (sub_y + 14u <= 176u) ? 14u : (176u - sub_y);
        draw_summary_subbox(bmp, 10u, sub_y, 236u, sub_h);

        uint32_t right_limit = 242u;
        if (jcnt >= 2u) {
            sb_init(&sb);
            sb_append_ascii(&sb, "All");
            uint32_t cw = s_dex.font ? DEX_Font_GetWidth(&sb, s_dex.font, 0u) : 16u;
            draw_text_right(bmp, 242, (int32_t)sub_y - 1, &sb, COL_CRIMSON, COL_TEXT_SH);
            uint32_t y_icon_x = (240u > cw + 10u) ? (240u - cw - 10u) : 210u;
            draw_ds_btn_circle(bmp, y_icon_x, sub_y + 2u, 1u, COL_CRIMSON);
            right_limit = (y_icon_x > 4u) ? (y_icon_x - 4u) : 200u;
        }

        uint32_t a_col = (jt->flags & EVO_FLAG_MEGA) ? COL_BLUE
                       : ((jt->flags & (EVO_FLAG_PREEVO | EVO_FLAG_BASEFORM)) ? COL_CHARCOAL : COL_CRIMSON);
        draw_ds_btn_circle(bmp, 14u, sub_y + 2u, 0u, a_col);

        if (jt->flags & EVO_FLAG_MEGA) {
            sb_init(&sb);
            sb_append_ascii(&sb, (jt->method == 1u && is_gmax_item(jt->param)) ? "G-Max  " : "Mega  ");
            format_evo_condition(&sb, jt, s_dex.species);
            draw_text_sb_fit(bmp, 27, (int32_t)sub_y - 1, (right_limit > 27u) ? (right_limit - 27u) : 80u,
                             &sb, COL_BLUE, COL_TEXT_SH);
        } else if (jt->flags & EVO_FLAG_BASEFORM) {
            sb_init(&sb);
            sb_append_msg(&sb, s_dex.msg_species, jt->target_sp, 14u);
            sb_append_ascii(&sb, "  Base Form");
            draw_text_sb_fit(bmp, 27, (int32_t)sub_y - 1, (right_limit > 27u) ? (right_limit - 27u) : 80u,
                             &sb, COL_INK, COL_TEXT_SH);
        } else if (jt->flags & EVO_FLAG_PREEVO) {
            sb_init(&sb);
            sb_append_msg(&sb, s_dex.msg_species, jt->target_sp, 14u);
            sb_append_ascii(&sb, (jt->flags & EVO_FLAG_SKIP_STAGE) ? "  Base Stage" : "  Pre-Evo");
            draw_text_sb_fit(bmp, 27, (int32_t)sub_y - 1, (right_limit > 27u) ? (right_limit - 27u) : 80u,
                             &sb, COL_INK, COL_TEXT_SH);
        } else if (jt->flags & EVO_FLAG_SKIP_STAGE) {
            sb_init(&sb);
            sb_append_msg(&sb, s_dex.msg_species, jt->target_sp, 14u);
            sb_append_ascii(&sb, "  Stage 3");
            draw_text_sb_fit(bmp, 27, (int32_t)sub_y - 1, (right_limit > 27u) ? (right_limit - 27u) : 80u,
                             &sb, COL_INK, COL_TEXT_SH);
        } else {
            format_evo_line(&sb, jt, s_dex.species);
            draw_text_sb_fit(bmp, 27, (int32_t)sub_y - 1, (right_limit > 27u) ? (right_limit - 27u) : 80u,
                             &sb, COL_INK, COL_TEXT_SH);
        }
    }
}

// ============================================================================
// INFO Page 2 — Defensive Matchups (0x Immunities, 1/4x & 1/2x Resistances)
//               + Training & Breeding Details (toggled via SELECT on INFO!)
// ============================================================================

static uint32_t render_resist_icons(void* bmp, uint32_t ribbon_y, uint32_t t1, uint32_t t2) {
    uint8_t r4[8], r2[12];
    uint32_t n4 = 0u, n2 = 0u;
    for (uint32_t atk = 0u; atk < 18u; atk++) {
        uint32_t m = kTypeChart[atk][t1];
        if (t2 != t1) m = m * kTypeChart[atk][t2];
        else          m = m * 2u;
        if (m == 1u && n4 < 8u)       r4[n4++] = (uint8_t)atk;
        else if (m == 2u && n2 < 12u) r2[n2++] = (uint8_t)atk;
    }

    if (n4 == 0u && n2 == 0u) {
        draw_text(bmp, 88, (int32_t)ribbon_y, "None", COL_CHAR_LIGHT, COL_TEXT_SH);
        return 1u;
    }

    const int32_t  scr_y_off  = 16;
    const uint32_t row1_max_x = 246u;
    const uint32_t row2_y     = ribbon_y + 16u;
    const uint32_t row3_y     = row2_y + 15u;

    LocalStrBuf lb;
    sb_init(&lb); sb_append_ascii(&lb, "1/4");
    uint32_t w_lbl4 = (s_dex.font ? DEX_Font_GetWidth(&lb, s_dex.font, 0u) : 16u) + 3u;
    sb_init(&lb); sb_append_ascii(&lb, "1/2");
    uint32_t w_lbl2 = (s_dex.font ? DEX_Font_GetWidth(&lb, s_dex.font, 0u) : 16u) + 3u;

    uint32_t w4_total = (n4 > 0u) ? (w_lbl4 + n4 * 33u) : 0u;
    uint32_t w2_total = (n2 > 0u) ? (w_lbl2 + n2 * 33u) : 0u;
    uint32_t gap_4_2  = (n4 > 0u && n2 > 0u) ? 4u : 0u;
    uint32_t all_fit_row1 = (85u + w4_total + gap_4_2 + w2_total <= row1_max_x + 1u);

    uint32_t x = 85u;
    uint32_t cur_row = 0u;
    uint32_t rows_used = 1u;

    if (n4 > 0u) {
        draw_text(bmp, (int32_t)x, (int32_t)ribbon_y + 1, "1/4", COL_BLUE, COL_TEXT_SH);
        x += w_lbl4;
        for (uint32_t i = 0u; i < n4; i++) {
            if (cur_row == 0u && (x + 32u) > row1_max_x) {
                cur_row = 1u;
                rows_used = 2u;
                draw_summary_subbox(bmp, 10u, row2_y, 236u, 15u);
                x = 15u;
            }
            if (x + 32u > 244u) break;
            int32_t vis_y = (cur_row == 0u) ? ((int32_t)ribbon_y + 2 + scr_y_off) : ((int32_t)row2_y + 1 + scr_y_off);
            if (!add_top_type_icon(r4[i], (int32_t)x, vis_y)) {
                draw_pill_badge(bmp, x, (cur_row == 0u) ? (ribbon_y + 2u) : (row2_y + 1u), 28u, 12u, COL_BLUE, kTypeShort[r4[i]]);
            }
            x += 33u;
        }
        if (n2 > 0u) x += 4u;
    }

    if (n2 > 0u) {
        if (cur_row == 0u && n4 > 0u && !all_fit_row1) {
            cur_row = 1u;
            rows_used = 2u;
            draw_summary_subbox(bmp, 10u, row2_y, 236u, 15u);
            x = 15u;
        }
        int32_t ly = (cur_row == 0u) ? ((int32_t)ribbon_y + 1) : (int32_t)row2_y;
        draw_text(bmp, (int32_t)x, ly, "1/2", COL_GREEN, COL_TEXT_SH);
        x += w_lbl2;
        uint32_t cont_x = 15u + w_lbl2;

        for (uint32_t i = 0u; i < n2; i++) {
            if (cur_row == 0u && (x + 32u) > row1_max_x) {
                cur_row = 1u;
                if (rows_used < 2u) {
                    rows_used = 2u;
                    draw_summary_subbox(bmp, 10u, row2_y, 236u, 15u);
                }
                x = cont_x;
            } else if (cur_row == 1u && (x + 32u) > 244u) {
                cur_row = 2u;
                rows_used = 3u;
                draw_summary_subbox(bmp, 10u, row3_y, 236u, 15u);
                x = cont_x;
            }
            if (x + 32u > 244u) break;
            uint32_t box_y = (cur_row == 0u) ? (ribbon_y + 2u)
                           : (cur_row == 1u) ? (row2_y + 1u)
                           : (row3_y + 1u);
            if (!add_top_type_icon(r2[i], (int32_t)x, (int32_t)box_y + scr_y_off)) {
                draw_pill_badge(bmp, x, box_y, 28u, 12u, COL_GREEN, kTypeShort[r2[i]]);
            }
            x += 33u;
        }
    }

    return rows_used;
}

static void render_info_details_page(void* bmp) {
    clear_top_icons();
    const PersonalInfo* p = &s_dex.cur_p;

    // 1. Native Pokédex Crimson 8x8 Grid
    DEX_BitmapFill(bmp, COL_CLEAR);
    draw_pokedex_grid(bmp, 6u, 170u);

    // 2. Native Charcoal + Gold Page Header Banner (y=6..23, h=18)
    fill_rect(bmp, 6u, 6u, 244u, 18u, COL_BLACK);
    fill_rect(bmp, 7u, 7u, 242u, 16u, COL_CHARCOAL);
    fill_rect(bmp, 7u, 7u, 242u, 1u,  COL_CHAR_LIGHT);
    fill_rect(bmp, 7u, 22u, 242u, 1u, COL_YELLOW);

    LocalStrBuf sb;
    sb_init(&sb);
    sb_append_msg(&sb, s_dex.msg_species, s_dex.species, 14u);
    if (s_dex.seen_form_cnt > 1u) {
        sb_append_ascii(&sb, " F");
        sb_append_u32(&sb, (uint32_t)s_dex.seen_form_pos);
        sb_append_ascii(&sb, "/");
        sb_append_u32(&sb, (uint32_t)s_dex.seen_form_cnt);
    }
    draw_text_sb_fit(bmp, 12, 8, 142u, &sb, COL_WHITE, COL_BLACK);

    sb_init(&sb);
    sb_append_ascii(&sb, "SEL: Stats  2/2");
    draw_text_right(bmp, 244, 8, &sb, COL_YELLOW, COL_BLACK);

    // 3. "Immune >>" Ribbon (y=26..41, h=16) with official BW2 32x12 Type OAM Sprites!
    draw_summary_ribbon(bmp, 26u, 16u, 68u, "Immune");
    uint32_t imm_cnt = 0u;
    uint32_t ix = 86u;
    for (uint32_t atk = 0u; atk < 18u; atk++) {
        uint32_t m = kTypeChart[atk][p->type1];
        if (p->type2 != p->type1) m = m * kTypeChart[atk][p->type2];
        else                      m = m * 2u;
        if (m == 0u && ix + 32u <= 246u) {
            if (!add_top_type_icon(atk, (int32_t)ix, 26 + 2 + 16)) {
                draw_pill_badge(bmp, ix, 28u, 28u, 12u, COL_CHARCOAL, kTypeShort[atk]);
            }
            ix += 33u;
            imm_cnt++;
        }
    }
    if (imm_cnt == 0u) {
        draw_text(bmp, 88, 26, "None", COL_CHAR_LIGHT, COL_TEXT_SH);
    }

    // 4. "Resist >>" Ribbon (y=44..59, h=16) + up to 2 subboxes so all 11+ resistances fit cleanly!
    draw_summary_ribbon(bmp, 44u, 16u, 68u, "Resist");
    uint32_t res_rows = render_resist_icons(bmp, 44u, p->type1, p->type2);

    // 5. Training & Breeding Split Panel (5 rows x 15px inside h=80, zero border collisions!)
    uint32_t panel_y = (res_rows >= 3u) ? 93u : ((res_rows == 2u) ? 79u : 65u);
    draw_summary_stat_panel(bmp, 6u, 80u, panel_y, 170u, 80u, 10u);

    static const char* const kDetailLbls[5] = {
        "EV Yield", "Wild Item", "Gender", "Egg Group", "Growth"
    };
    for (uint32_t i = 0u; i < 5u; i++) {
        uint32_t ry = panel_y + 3u + i * 15u;
        sb_init(&sb);
        sb_append_ascii(&sb, kDetailLbls[i]);
        uint32_t lw = s_dex.font ? DEX_Font_GetWidth(&sb, s_dex.font, 0u) : 44u;
        int32_t dot_x = 74 - (int32_t)lw - 6;
        if (dot_x > 8) fill_rect(bmp, (uint32_t)dot_x, ry + 5u, 2u, 2u, COL_TEXT_SH);
        draw_text_right(bmp, 74, (int32_t)ry - 1, &sb, COL_WHITE, COL_BLACK);
        if (i < 4u) {
            fill_rect(bmp, 81u, ry + 12u, 168u, 1u, COL_TEXT_SH);
        }
    }

    // Row 0: EV Yield (bits: HP[1:0], Atk[3:2], Def[5:4], Spe[7:6], SpA[9:8], SpD[11:10])
    static const uint8_t kEvShift[6] = { 0u, 2u, 4u, 8u, 10u, 6u };
    static const char* const kEvName[6] = { "HP", "Atk", "Def", "SpA", "SpD", "Spe" };
    sb_init(&sb);
    uint32_t ev_any = 0u;
    for (uint32_t i = 0u; i < 6u; i++) {
        uint32_t v = ((uint32_t)p->ev_yield >> kEvShift[i]) & 3u;
        if (v > 0u) {
            if (ev_any) sb_append_ascii(&sb, ", ");
            sb_append_ascii(&sb, "+");
            sb_append_u32(&sb, v);
            sb_append_ascii(&sb, " ");
            sb_append_ascii(&sb, kEvName[i]);
            ev_any = 1u;
        }
    }
    if (!ev_any) sb_append_ascii(&sb, "None");
    draw_text_sb_fit(bmp, 86, (int32_t)(panel_y + 2u), 158u, &sb, COL_INK, COL_TEXT_SH);

    // Row 1: Wild Held Items
    sb_init(&sb);
    if (p->item_common > 0u && p->item_common == p->item_rare) {
        sb_append_ascii(&sb, "100% ");
        sb_append_msg(&sb, s_dex.msg_items, p->item_common, 20u);
    } else if (p->item_common > 0u && p->item_rare > 0u) {
        sb_append_ascii(&sb, "50% ");
        sb_append_msg(&sb, s_dex.msg_items, p->item_common, 14u);
        sb_append_ascii(&sb, " / 5% ");
        sb_append_msg(&sb, s_dex.msg_items, p->item_rare, 14u);
    } else if (p->item_common > 0u) {
        sb_append_ascii(&sb, "50% ");
        sb_append_msg(&sb, s_dex.msg_items, p->item_common, 20u);
    } else if (p->item_rare > 0u) {
        sb_append_ascii(&sb, "5% ");
        sb_append_msg(&sb, s_dex.msg_items, p->item_rare, 20u);
    } else if (p->item_dark > 0u) {
        sb_append_ascii(&sb, "1% ");
        sb_append_msg(&sb, s_dex.msg_items, p->item_dark, 20u);
    } else {
        sb_append_ascii(&sb, "None");
    }
    draw_text_sb_fit(bmp, 86, (int32_t)(panel_y + 17u), 158u, &sb, COL_INK, COL_TEXT_SH);

    // Row 2: Gender Ratio
    sb_init(&sb);
    switch (p->gender_ratio) {
        case 255u: sb_append_ascii(&sb, "Genderless"); break;
        case 0u:   sb_append_ascii(&sb, "100% Male"); break;
        case 254u: sb_append_ascii(&sb, "100% Female"); break;
        case 31u:  sb_append_ascii(&sb, "87.5% M / 12.5% F"); break;
        case 63u:  sb_append_ascii(&sb, "75% M / 25% F"); break;
        case 127u: sb_append_ascii(&sb, "50% M / 50% F"); break;
        case 191u: sb_append_ascii(&sb, "25% M / 75% F"); break;
        case 223u: sb_append_ascii(&sb, "12.5% M / 87.5% F"); break;
        default: {
            uint32_t fp = udiv_small((uint32_t)p->gender_ratio * 100u + 127u, 254u);
            if (fp > 100u) fp = 100u;
            sb_append_u32(&sb, 100u - fp);
            sb_append_ascii(&sb, "% M / ");
            sb_append_u32(&sb, fp);
            sb_append_ascii(&sb, "% F");
            break;
        }
    }
    draw_text_sb_fit(bmp, 86, (int32_t)(panel_y + 32u), 158u, &sb, COL_INK, COL_TEXT_SH);

    // Row 3: Egg Groups
    uint32_t eg1 = (p->egg_group1 < 16u) ? p->egg_group1 : 0u;
    uint32_t eg2 = (p->egg_group2 < 16u) ? p->egg_group2 : 0u;
    sb_init(&sb);
    if (eg1 == 0u && eg2 == 0u) {
        sb_append_ascii(&sb, "None");
    } else if (eg2 == 0u || eg2 == eg1) {
        sb_append_ascii(&sb, kEggGroupNames[eg1]);
    } else {
        sb_append_ascii(&sb, kEggGroupNames[eg1]);
        sb_append_ascii(&sb, " / ");
        sb_append_ascii(&sb, kEggGroupNames[eg2]);
    }
    draw_text_sb_fit(bmp, 86, (int32_t)(panel_y + 47u), 158u, &sb, COL_INK, COL_TEXT_SH);

    // Row 4: Growth Rate (left) + Base EXP (right)
    uint32_t gr = (p->growth_rate < 6u) ? p->growth_rate : 0u;
    draw_text(bmp, 86, (int32_t)(panel_y + 62u), kGrowthRateNames[gr], COL_INK, COL_TEXT_SH);

    sb_init(&sb);
    sb_append_ascii(&sb, "EXP ");
    sb_append_u32(&sb, p->base_exp);
    draw_text_right(bmp, 244, (int32_t)(panel_y + 62u), &sb, COL_CHAR_LIGHT, COL_TEXT_SH);
}

// ============================================================================
// Multi-Branch EVOLUTIONS Browser Overlay (Top Screen — opened with Ⓨ for 3+ branches like Eevee!)
// Shows 6 scrollable rows at a time in the exact native Pokédex crimson/charcoal/paper palette.
// ============================================================================
#define EVO_MODAL_ROWS 6u

static void render_evo_modal_top_screen(void* bmp) {
    clear_top_icons();
    DEX_BitmapFill(bmp, COL_CLEAR);
    draw_pokedex_grid(bmp, 6u, 170u);

    uint32_t jcnt = s_dex.evo_jump_cnt;
    if (jcnt == 0u) {
        s_dex.evo_modal = 0u;
        render_info_top_screen(bmp);
        return;
    }
    if (s_dex.evo_sel >= jcnt) s_dex.evo_sel = 0u;
    if (s_dex.evo_sel < s_dex.evo_modal_top) s_dex.evo_modal_top = s_dex.evo_sel;
    if (s_dex.evo_sel >= s_dex.evo_modal_top + EVO_MODAL_ROWS) {
        s_dex.evo_modal_top = (uint8_t)(s_dex.evo_sel - EVO_MODAL_ROWS + 1u);
    }

    // 1. Native Charcoal + Gold Title Banner (y=8..27, h=20 — generous 4px vertical margins!)
    fill_rect(bmp, 6u, 8u, 244u, 20u, COL_BLACK);
    fill_rect(bmp, 7u, 9u, 242u, 18u, COL_CHARCOAL);
    fill_rect(bmp, 7u, 9u, 242u, 1u,  COL_CHAR_LIGHT);
    fill_rect(bmp, 7u, 26u, 242u, 1u, COL_YELLOW);

    LocalStrBuf sb;
    sb_init(&sb);
    sb_append_msg(&sb, s_dex.msg_species, s_dex.species, 14u);
    sb_append_ascii(&sb, "  Evolutions");
    draw_text_sb_fit(bmp, 12, 11, 184u, &sb, COL_WHITE, COL_BLACK);

    sb_init(&sb);
    sb_append_u32(&sb, (uint32_t)s_dex.evo_sel + 1u);
    sb_append_ascii(&sb, " / ");
    sb_append_u32(&sb, jcnt);
    draw_text_right(bmp, 244, 11, &sb, COL_YELLOW, COL_BLACK);

    // 2. 6-Row Native Paper List Box (y=30..146, 6 x 19px rows + 1px outer frame)
    fill_rect(bmp, 6u, 30u, 244u, 116u, COL_BLACK);
    fill_rect(bmp, 7u, 31u, 242u, 114u, COL_CARD_LIGHT);
    draw_silver_grid_lines(bmp, 7u, 31u, 242u, 114u);

    uint32_t has_scroll = (jcnt > EVO_MODAL_ROWS) ? 1u : 0u;
    uint32_t row_w = has_scroll ? 236u : 242u;
    uint32_t cond_right = has_scroll ? 240u : 245u;

    for (uint32_t r = 0u; r < EVO_MODAL_ROWS; r++) {
        uint32_t idx = (uint32_t)s_dex.evo_modal_top + r;
        uint32_t ry  = 31u + r * 19u;
        if (idx >= jcnt) continue;

        const EvoRow* e = &s_dex.evo_jumps[idx];
        uint32_t is_sel = (idx == s_dex.evo_sel);
        uint32_t can_jump = (e->flags & EVO_FLAG_SEEN) != 0u;

        if (is_sel) {
            uint32_t hl_col = can_jump ? COL_YELLOW : COL_TEXT_SH;
            fill_rect(bmp, 7u, ry, row_w, 19u, COL_CHARCOAL);
            fill_rect(bmp, 7u, ry, row_w, 1u, hl_col);
            fill_rect(bmp, 7u, ry + 18u, row_w, 1u, hl_col);
            fill_rect(bmp, 7u, ry, 1u, 19u, hl_col);
            fill_rect(bmp, 7u + row_w - 1u, ry, 1u, 19u, hl_col);
            draw_tri_arrow(bmp, 11u, ry + 6u, 1u, hl_col);
        } else if (r + 1u < EVO_MODAL_ROWS) {
            fill_rect(bmp, 7u, ry + 18u, row_w, 1u, COL_TEXT_SH);
        }

        uint32_t fg_name = is_sel ? (can_jump ? COL_WHITE : COL_TEXT_SH)
                                  : (can_jump ? ((e->flags & 1u) ? COL_BLUE : COL_INK) : COL_CHAR_LIGHT);
        uint32_t sh_name = is_sel ? COL_BLACK : COL_TEXT_SH;
        uint32_t fg_cond = is_sel ? (can_jump ? COL_YELLOW : COL_TEXT_SH)
                                  : (can_jump ? ((e->flags & 1u) ? COL_BLUE : COL_CHAR_LIGHT) : COL_CHAR_LIGHT);

        // Target name (left)
        sb_init(&sb);
        if (e->flags & 1u) {
            uint32_t gmax = (e->method == 1u && is_gmax_item(e->param));
            sb_append_ascii(&sb, gmax ? "G-Max" : "Mega");
            if (!gmax && e->target_form > 1u) {
                sb_append_ascii(&sb, " F");
                sb_append_u32(&sb, (uint32_t)e->target_form + 1u);
            }
        } else {
            sb_append_msg(&sb, s_dex.msg_species, e->target_sp, 14u);
            if ((e->flags & 2u) && e->target_form > 0u) {
                sb_append_ascii(&sb, " [F");
                sb_append_u32(&sb, (uint32_t)e->target_form + 1u);
                sb_append_ascii(&sb, "]");
            }
        }
        draw_text_sb_fit(bmp, 19, (int32_t)ry + 3, 86u, &sb, fg_name, sh_name);

        // Method / condition (right-aligned, pixel-fitted so never collides with name!)
        sb_init(&sb);
        if (e->flags & EVO_FLAG_BASEFORM) {
            sb_append_ascii(&sb, "Base Form");
        } else if (e->flags & EVO_FLAG_PREEVO) {
            sb_append_ascii(&sb, (e->flags & EVO_FLAG_SKIP_STAGE) ? "Base Stage" : "Pre-Evo");
        } else if (e->flags & EVO_FLAG_SKIP_STAGE) {
            sb_append_ascii(&sb, "Stage 3");
        } else {
            format_evo_condition(&sb, e, s_dex.species);
        }
        sb_fit_width(&sb, (cond_right > 110u) ? (cond_right - 110u) : 120u);
        draw_text_right(bmp, (int32_t)cond_right, (int32_t)ry + 3, &sb, fg_cond, sh_name);
    }

    // Optional right-edge native scrollbar when >6 targets (e.g. Eevee's 9!)
    if (has_scroll) {
        fill_rect(bmp, 243u, 31u, 6u, 114u, COL_CHARCOAL);
        uint32_t thumb_h = udiv_small(112u * EVO_MODAL_ROWS, jcnt);
        if (thumb_h < 16u) thumb_h = 16u;
        uint32_t max_top = jcnt - EVO_MODAL_ROWS;
        uint32_t thumb_y = 32u + ((max_top > 0u) ? udiv_small((112u - thumb_h) * s_dex.evo_modal_top, max_top) : 0u);
        fill_rect(bmp, 244u, thumb_y, 4u, thumb_h, COL_YELLOW);
    }

    // 3. Native Charcoal Footer Bar with circular DS glyphs (y=151..171, h=21)
    fill_rect(bmp, 6u, 151u, 244u, 21u, COL_BLACK);
    fill_rect(bmp, 7u, 152u, 242u, 19u, COL_CHARCOAL);
    fill_rect(bmp, 7u, 152u, 242u, 1u,  COL_CHAR_LIGHT);

    if ((s_dex.evo_jumps[s_dex.evo_sel].flags & EVO_FLAG_SEEN) != 0u) {
        draw_ds_btn_circle(bmp, 16u, 157u, 0u, COL_YELLOW);
        draw_text(bmp, 29, 155, "Jump", COL_WHITE, COL_BLACK);
    } else {
        draw_text(bmp, 16, 155, "Unseen", COL_TEXT_SH, COL_BLACK);
    }

    draw_text(bmp, 94, 155, "D-Pad: Scroll", COL_TEXT_SH, COL_BLACK);

    draw_ds_btn_circle(bmp, 192u, 157u, 2u, COL_WHITE);
    draw_text(bmp, 205, 155, "Close", COL_WHITE, COL_BLACK);
}

// ============================================================================
// MOVES Tab — Native BW2 Master–Detail Move Inspector with Official Sprites!
//   Bottom Screen: 3 Filter Tabs [ LVL | TM/HM | EGG ] + 6 Touchable Rows + 1 Pager
//                  with Official BW2 Physical / Special / Status OAM Sprites!
//   Top Screen:    Live Move Inspector with Official BW2 Type & Category OAM Sprites
//                  + Power Bar, Raw Accuracy (--- for Always-Hit!), Priority, PP & Desc!
// ============================================================================

static void format_move_learn_tag(LocalStrBuf* sb, const UnifiedMoveEntry* e, uint32_t verbose) {
    if (e->kind == 0u) {
        if (e->num == 0u) {
            sb_append_ascii(sb, verbose ? "On Evo" : "Evo");
        } else {
            sb_append_ascii(sb, "Lv.");
            if (e->num >= 100u) {
                sb_append_u32(sb, e->num);
            } else {
                sb_append_u32_pad(sb, e->num, 2u, (uint16_t)' ');
            }
        }
    } else if (e->kind == 1u) {
        // Always full "TM01".."TM199" (never abbreviated "T199"!)
        sb_append_ascii(sb, "TM");
        sb_append_u32_pad(sb, e->num, e->num >= 100u ? 3u : 2u, (uint16_t)'0');
    } else if (e->kind == 2u) {
        sb_append_ascii(sb, "HM");
        sb_append_u32_pad(sb, e->num, 2u, (uint16_t)'0');
    } else if (e->kind == 4u) {
        uint32_t city = (e->num < 5u) ? e->num : 0u;
        sb_append_ascii(sb, verbose ? kTutorCityNames[city] : "Tut");
    } else {
        sb_append_ascii(sb, verbose ? "Egg Move" : "Egg");
    }
}

static void clamp_move_cursor(void) {
    uint32_t cnt = s_dex.active_cnt;
    uint32_t total_pages = (cnt == 0u) ? 1u : udiv_small(cnt + MOVES_ROWS_PER_PAGE - 1u, MOVES_ROWS_PER_PAGE);
    if (s_dex.move_page >= total_pages) s_dex.move_page = 0u;
    uint32_t start = (uint32_t)s_dex.move_page * MOVES_ROWS_PER_PAGE;
    uint32_t on_page = (cnt > start) ? (cnt - start) : 0u;
    if (on_page > MOVES_ROWS_PER_PAGE) on_page = MOVES_ROWS_PER_PAGE;
    if (on_page == 0u) s_dex.move_sel = 0u;
    else if (s_dex.move_sel >= on_page) s_dex.move_sel = (uint8_t)(on_page - 1u);
}

static void render_moves_top_screen(void* bmp) {
    clear_top_icons();

    // 1. Native BW2 "/// MOVES" top bar with species name right-aligned
    draw_bw2_top_header(bmp, "MOVES");

    LocalStrBuf sb;
    sb_init(&sb);
    sb_append_msg(&sb, s_dex.msg_species, s_dex.species, 16u);
    if (s_dex.seen_form_cnt > 1u) {
        sb_append_ascii(&sb, " F");
        sb_append_u32(&sb, (uint32_t)s_dex.seen_form_pos);
        sb_append_ascii(&sb, "/");
        sb_append_u32(&sb, (uint32_t)s_dex.seen_form_cnt);
    }
    sb_fit_width(&sb, 130u);
    draw_text_right(bmp, 214, 3, &sb, COL_WHITE, COL_INK);

    // 2. Native Pokédex Crimson 8x8 Grid backdrop (y=22..191)
    draw_pokedex_grid(bmp, 22u, 170u);

    clamp_move_cursor();
    uint32_t cnt = s_dex.active_cnt;

    if (cnt == 0u) {
        draw_pokedex_dark_box(bmp, 6u, 72u, 244u, 48u);
        const char* msg = (s_dex.move_subtab == MOVES_SUB_EGG)
                        ? "This Pokémon has no Egg Moves."
                        : (s_dex.move_subtab == MOVES_SUB_TMHM)
                        ? "No compatible TMs or HMs."
                        : (s_dex.move_subtab == MOVES_SUB_TUTOR)
                        ? "No compatible Move Tutor moves."
                        : "No Level-Up moves found.";
        draw_text(bmp, 20, 88, msg, COL_WHITE, COL_BLACK);
        return;
    }

    uint32_t sel_idx = (uint32_t)s_dex.move_page * MOVES_ROWS_PER_PAGE + (uint32_t)s_dex.move_sel;
    if (sel_idx >= cnt) sel_idx = 0u;
    const UnifiedMoveEntry* cur = &s_dex.active_list[sel_idx];
    uint16_t mid = cur->move_id;

    MoveInfo mi;
    read_move_info(mid, &mi);

    // 3. Move Title Banner (x=6..250, y=27..45, h=18) in Pokédex Charcoal + Gold Accent
    fill_rect(bmp, 6u, 27u, 244u, 18u, COL_BLACK);
    fill_rect(bmp, 7u, 28u, 242u, 16u, COL_CHARCOAL);
    fill_rect(bmp, 7u, 28u, 242u, 1u,  COL_CHAR_LIGHT);
    fill_rect(bmp, 7u, 43u, 242u, 1u,  COL_YELLOW);

    LocalStrBuf tag_sb;
    sb_init(&tag_sb);
    format_move_learn_tag(&tag_sb, cur, 1u);
    uint32_t tag_w = s_dex.font ? DEX_Font_GetWidth(&tag_sb, s_dex.font, 0u) : 48u;
    draw_text_right(bmp, 244, 29, &tag_sb, COL_YELLOW, COL_BLACK);

    sb_init(&sb);
    sb_append_msg(&sb, s_dex.msg_moves, mid, 24u);
    uint32_t max_title_w = (232u > tag_w + 16u) ? (232u - tag_w - 8u) : 140u;
    draw_text_sb_fit(bmp, 12, 29, max_title_w, &sb, COL_WHITE, COL_BLACK);

    // 4. Split Two-Tone Move Stats Panel (x=6..250, y=45..105, h=60) — matches INFO & Summary Screen!
    draw_summary_stat_panel(bmp, 6u, 80u, 45u, 170u, 60u, 10u);

    static const char* const kMoveLbls[4] = { "Type", "Power", "Accuracy", "PP" };
    for (uint32_t i = 0u; i < 4u; i++) {
        uint32_t ry = 49u + i * 13u;
        sb_init(&sb);
        sb_append_ascii(&sb, kMoveLbls[i]);
        uint32_t lw = s_dex.font ? DEX_Font_GetWidth(&sb, s_dex.font, 0u) : 30u;
        int32_t dot_x = 74 - (int32_t)lw - 6;
        if (dot_x > 8) fill_rect(bmp, (uint32_t)dot_x, ry + 5u, 2u, 2u, COL_TEXT_SH);
        draw_text_right(bmp, 74, (int32_t)ry - 1, &sb, COL_WHITE, COL_BLACK);
    }

    // Row 0 (y=49): OFFICIAL BW2 32x12 Type Sprite + OFFICIAL BW2 28x14 Category Sprite + Label!
    if (!add_top_type_icon(mi.type, 86, 49)) {
        draw_pill_badge(bmp, 86u, 49u, 32u, 12u, COL_CHARCOAL, kTypeShort[mi.type]);
    }
    if (!add_top_cat_icon(mi.category, 122, 48)) {
        draw_pill_badge(bmp, 122u, 49u, 28u, 12u, COL_CHARCOAL,
                        (mi.category == 1u) ? "PHY" : ((mi.category == 2u) ? "SPC" : "STA"));
    }
    const char* cat_word = (mi.category == 1u) ? "Physical" : ((mi.category == 2u) ? "Special" : "Status");
    draw_text(bmp, 156, 48, cat_word, COL_INK, COL_TEXT_SH);

    // Row 1 (y=62): Power value + bar (check Status FIRST so Me First never displays "Var"!)
    sb_init(&sb);
    if (mi.category == 0u || mi.power == 0u) sb_append_ascii(&sb, "---");
    else if (mi.power == 1u)                 sb_append_ascii(&sb, "Var");
    else                                     sb_append_u32(&sb, mi.power);
    draw_text_sb(bmp, 86, 61, &sb, COL_INK, COL_TEXT_SH);
    if (mi.category != 0u && mi.power > 1u) {
        uint32_t bx = 118u, bw = 122u;
        fill_rect(bmp, bx,      64u, bw,      6u, COL_BLACK);
        fill_rect(bmp, bx + 1u, 65u, bw - 2u, 4u, COL_CHARCOAL);
        uint32_t cap = mi.power > 150u ? 150u : mi.power;
        uint32_t fw = udiv_small(cap * (bw - 2u), 150u);
        if (fw < 4u) fw = 4u;
        uint32_t pcol = (mi.power >= 100u) ? COL_BLUE
                      : (mi.power >= 75u)  ? COL_GREEN
                      : (mi.power >= 50u)  ? COL_ORANGE
                      : COL_CRIMSON;
        fill_rect(bmp, bx + 1u, 65u, fw, 4u, pcol);
    }

    // Row 2 (y=75): Raw Accuracy (0 or >=101 -> "---" for always-hit moves like Swift!) + Priority
    sb_init(&sb);
    if (mi.accuracy > 0u && mi.accuracy <= 100u) {
        sb_append_u32(&sb, mi.accuracy);
        sb_append_ascii(&sb, "%");
    } else {
        sb_append_ascii(&sb, "---");
    }
    draw_text_sb(bmp, 86, 74, &sb, COL_INK, COL_TEXT_SH);
    if (mi.priority != 0) {
        sb_init(&sb);
        sb_append_ascii(&sb, mi.priority > 0 ? "Priority +" : "Priority -");
        sb_append_u32(&sb, (uint32_t)(mi.priority > 0 ? mi.priority : -mi.priority));
        draw_text_right(bmp, 244, 74, &sb, COL_INK, COL_TEXT_SH);
    }

    // Row 3 (y=88): PP (+ Form toggle hint if multi-form)
    sb_init(&sb);
    sb_append_u32(&sb, mi.pp);
    draw_text_sb(bmp, 86, 87, &sb, COL_INK, COL_TEXT_SH);
    if (s_dex.form_cnt > 1u) {
        draw_text(bmp, 174, 87, "START: Form", COL_INK, COL_TEXT_SH);
    }

    // 5. Native Pokédex Dark-Charcoal Move Description Box (x=6..250, y=114..186, h=72)
    draw_pokedex_dark_box(bmp, 6u, 114u, 244u, 72u);
    draw_wrapped_msg_desc(bmp, 14, 119, 228u, 4u, 15u, s_dex.msg_move_descs, mid, COL_WHITE, COL_BLACK);
}

// Bottom Screen Touch Layout (ONE 4-tab list [ LVL | TM | EGG | TUT ] + ONE clean pager above y=168 nav bar!)
#define SUBTAB_Y        5u
#define SUBTAB_H        19u
#define SUBTAB_W        60u
#define SUBTAB_0_X      6u
#define SUBTAB_1_X      67u
#define SUBTAB_2_X      128u
#define SUBTAB_3_X      189u

#define MLIST_Y         24u
#define MLIST_ROW_Y0    27u
#define MLIST_ROW_H     18u

#define PAGER_Y         144u
#define PAGER_H         19u
#define PAGER_PREV_X    6u
#define PAGER_PREV_W    60u
#define PAGER_NEXT_X    190u
#define PAGER_NEXT_W    60u

static void draw_move_subtab(void* bmp, uint32_t x, const char* label, uint32_t count, uint32_t active) {
    uint32_t y = active ? SUBTAB_Y : (SUBTAB_Y + 2u);
    uint32_t h = active ? (SUBTAB_H + 1u) : (SUBTAB_H - 2u);

    fill_rect(bmp, x + 2u, y,      SUBTAB_W - 4u, h,      COL_BLACK);
    fill_rect(bmp, x + 1u, y + 1u, SUBTAB_W - 2u, h - 1u, COL_BLACK);
    fill_rect(bmp, x,      y + 2u, SUBTAB_W,      h - 2u, COL_BLACK);

    if (active) {
        fill_rect(bmp, x + 2u, y + 1u, SUBTAB_W - 4u, 2u,     COL_YELLOW);
        fill_rect(bmp, x + 1u, y + 3u, SUBTAB_W - 2u, h - 2u, COL_CARD_LIGHT);
    } else {
        fill_rect(bmp, x + 2u, y + 1u, SUBTAB_W - 4u, 1u,     COL_CHAR_LIGHT);
        fill_rect(bmp, x + 1u, y + 2u, SUBTAB_W - 2u, h - 2u, COL_CHARCOAL);
    }

    LocalStrBuf sb;
    sb_init(&sb);
    sb_append_ascii(&sb, label);
    sb_append_ascii(&sb, " ");
    sb_append_u32(&sb, count);
    uint32_t tw = s_dex.font ? DEX_Font_GetWidth(&sb, s_dex.font, 0u) : 50u;
    int32_t tx = (int32_t)x + (((int32_t)SUBTAB_W - (int32_t)tw) / 2);
    if (active) {
        draw_text_sb(bmp, tx, (int32_t)y + 3, &sb, COL_INK, COL_TEXT_SH);
    } else {
        draw_text_sb(bmp, tx, (int32_t)y + 2, &sb, COL_WHITE, COL_BLACK);
    }
}

static void render_moves_btm_screen(void* bmp) {
    clear_btm_icons();

    // 1. Native Pokédex Crimson 8x8 Grid filling y=0..167 right down to the 5-tab bottom bar!
    draw_pokedex_grid(bmp, 0u, 168u);

    clamp_move_cursor();
    uint32_t cnt = s_dex.active_cnt;
    uint32_t total_pages = (cnt == 0u) ? 1u : udiv_small(cnt + MOVES_ROWS_PER_PAGE - 1u, MOVES_ROWS_PER_PAGE);

    // 2. Main Move List Warm Paper Card (x=6..250, y=24..139, h=115)
    fill_rect(bmp, 6u, MLIST_Y, 244u, 115u, COL_BLACK);
    fill_rect(bmp, 7u, MLIST_Y + 1u, 242u, 113u, COL_CARD_LIGHT);
    draw_silver_grid_lines(bmp, 7u, MLIST_Y + 1u, 242u, 113u);

    // 3. 4 Clean Category Filter Tabs across the top (drawn AFTER card so active tab merges seamlessly!)
    draw_move_subtab(bmp, SUBTAB_0_X, "LVL", s_dex.lv_cnt,  s_dex.move_subtab == MOVES_SUB_LEVELUP);
    draw_move_subtab(bmp, SUBTAB_1_X, "TM",  s_dex.tm_cnt,  s_dex.move_subtab == MOVES_SUB_TMHM);
    draw_move_subtab(bmp, SUBTAB_2_X, "EGG", s_dex.egg_cnt, s_dex.move_subtab == MOVES_SUB_EGG);
    draw_move_subtab(bmp, SUBTAB_3_X, "TUT", s_dex.tut_cnt, s_dex.move_subtab == MOVES_SUB_TUTOR);

    // 4. 6 Spacious 18px Touchable Move Rows (y=27..135) with OFFICIAL BW2 Category Icons!
    if (cnt == 0u) {
        draw_text(bmp, 22, 74, "No moves in this category.", COL_INK, COL_TEXT_SH);
    } else {
        uint32_t start = (uint32_t)s_dex.move_page * MOVES_ROWS_PER_PAGE;
        for (uint32_t i = 0u; i < MOVES_ROWS_PER_PAGE && (start + i) < cnt; i++) {
            const UnifiedMoveEntry* e = &s_dex.active_list[start + i];
            uint32_t ry = MLIST_ROW_Y0 + i * MLIST_ROW_H;
            uint32_t selected = (i == s_dex.move_sel);

            if (selected) {
                fill_rect(bmp, 8u,  ry,      240u, 17u, COL_BLACK);
                fill_rect(bmp, 9u,  ry + 1u, 238u, 15u, COL_YELLOW);
                fill_rect(bmp, 10u, ry + 2u, 236u, 13u, COL_CHARCOAL);
                draw_tri_arrow(bmp, 13u, ry + 5u, 1u, COL_YELLOW);
            } else if ((i & 1u) != 0u) {
                fill_rect(bmp, 8u, ry, 240u, 17u, COL_CARD_LINE);
            }

            uint32_t fg = selected ? COL_WHITE : COL_INK;
            uint32_t sh = selected ? COL_BLACK : COL_TEXT_SH;

            // Left column: Lv.100 / TM199 / HM07 / Evo / Egg (x=19..56 -> 37px wide!)
            LocalStrBuf c1;
            sb_init(&c1);
            format_move_learn_tag(&c1, e, 0u);
            draw_text_sb_fit(bmp, 19, (int32_t)ry + 1, 38u, &c1, selected ? COL_YELLOW : COL_INK, sh);

            // Move name (pixel-measured inside x=58..180 -> 122px wide!)
            LocalStrBuf nm;
            sb_init(&nm);
            sb_append_msg(&nm, s_dex.msg_moves, e->move_id, 24u);
            draw_text_sb_fit(bmp, 58, (int32_t)ry + 1, 122u, &nm, fg, sh);

            // OFFICIAL BW2 28x14 Physical / Special / Status OAM sprite + Power!
            MoveInfo mi;
            read_move_info(e->move_id, &mi);
            if (!set_btm_cat_icon(i, mi.category, 182, (int32_t)ry + 2)) {
                draw_pill_badge(bmp, 184u, ry + 2u, 27u, 12u, COL_CHARCOAL,
                                (mi.category == 1u) ? "PHY" : ((mi.category == 2u) ? "SPC" : "STA"));
            }

            LocalStrBuf psb;
            sb_init(&psb);
            if (mi.category == 0u || mi.power == 0u) sb_append_ascii(&psb, "--");
            else if (mi.power == 1u)                 sb_append_ascii(&psb, "Var");
            else                                     sb_append_u32(&psb, mi.power);
            draw_text_right(bmp, 242, (int32_t)ry + 1, &psb, fg, sh);
        }
    }

    // 5. ONE Single Clean Centered Pager Bar (y=144..163)
    uint32_t can_page = (total_pages > 1u);
    draw_bw2_metal_btn(bmp, PAGER_PREV_X, PAGER_Y, PAGER_PREV_W, PAGER_H, can_page);
    draw_tri_arrow(bmp, PAGER_PREV_X + 10u, PAGER_Y + 6u, 0u, can_page ? COL_WHITE : COL_CHAR_LIGHT);
    draw_text(bmp, (int32_t)PAGER_PREV_X + 20, (int32_t)PAGER_Y + 2, "Prev",
              can_page ? COL_WHITE : COL_TEXT_SH, COL_BLACK);

    fill_rect(bmp, 70u, PAGER_Y + 1u, 116u, PAGER_H - 2u, COL_BLACK);
    fill_rect(bmp, 71u, PAGER_Y + 2u, 114u, PAGER_H - 4u, COL_CHARCOAL);
    LocalStrBuf pg;
    sb_init(&pg);
    sb_append_ascii(&pg, "Page ");
    sb_append_u32(&pg, (uint32_t)s_dex.move_page + 1u);
    sb_append_ascii(&pg, " / ");
    sb_append_u32(&pg, total_pages);
    uint32_t pw = s_dex.font ? DEX_Font_GetWidth(&pg, s_dex.font, 0u) : 56u;
    draw_text_sb(bmp, 71 + ((114 - (int32_t)pw) / 2), (int32_t)PAGER_Y + 2, &pg, COL_WHITE, COL_BLACK);

    draw_bw2_metal_btn(bmp, PAGER_NEXT_X, PAGER_Y, PAGER_NEXT_W, PAGER_H, can_page);
    draw_text(bmp, (int32_t)PAGER_NEXT_X + 14, (int32_t)PAGER_Y + 2, "Next",
              can_page ? COL_WHITE : COL_TEXT_SH, COL_BLACK);
    draw_tri_arrow(bmp, PAGER_NEXT_X + 46u, PAGER_Y + 6u, 1u, can_page ? COL_WHITE : COL_CHAR_LIGHT);
}

// ============================================================================
// Zero-Heap VRAM Canvas & Sync Helpers
// ============================================================================

static uint32_t init_local_bmpwin(LocalBmpWin* win, LocalBmpData* bmp,
                                  uint32_t frame, uint32_t pos_y, uint32_t w_tiles, uint32_t h_tiles) {
    uint32_t bytes = w_tiles * h_tiles * 32u;
    uint32_t chr_pos = DEX_BG_AllocVram(frame, bytes, 1u);
    if (chr_pos == 0xFFFFFFFFu) return 0u;

    bmp->chrbuf  = s_canvas;
    bmp->sizeX   = (uint16_t)(w_tiles * 8u);
    bmp->sizeY   = (uint16_t)(h_tiles * 8u);
    bmp->colSize = 0x20u;
    bmp->pad     = 0u;

    win->flags  = 0x0001u;
    win->frame  = (uint8_t)frame;
    win->posX   = 0u;
    win->posY   = (uint8_t)pos_y;
    win->sizeX  = (uint8_t)w_tiles;
    win->sizeY  = (uint8_t)h_tiles;
    win->vSizeX = (uint8_t)w_tiles;
    win->vSizeY = (uint8_t)h_tiles;
    win->pltt   = (uint8_t)PANEL_PAL_SLOT;
    win->chrPos = (uint16_t)chr_pos;
    win->bmp    = bmp;
    return 1u;
}

static void free_local_bmpwin(LocalBmpWin* win) {
    uint32_t bytes = (uint32_t)win->sizeX * (uint32_t)win->sizeY * 32u;
    DEX_BG_FreeVram((uint32_t)win->frame, (uint32_t)win->chrPos, bytes);
}

static void redraw_panels(void) {
    if (!s_dex.active || !s_dex.top_ready) return;

    ensure_species_caches();

    if (s_is_moves_tab) {
        render_moves_top_screen(&s_dex.bmp_top);
    } else if (s_dex.evo_modal) {
        render_evo_modal_top_screen(&s_dex.bmp_top);
    } else if (s_dex.info_page) {
        render_info_details_page(&s_dex.bmp_top);
    } else {
        render_info_top_screen(&s_dex.bmp_top);
    }
    DEX_DC_FlushRange(s_canvas, (uint32_t)s_dex.win_top.sizeX * (uint32_t)s_dex.win_top.sizeY * 32u);
    DEX_BmpWin_TransVramChar(&s_dex.win_top);
    DEX_BmpWin_MakeScreen(&s_dex.win_top);
    DEX_BG_LoadScreenV_Req(TOP_BG_FRAME);

    if (s_is_moves_tab && s_dex.btm_ready) {
        render_moves_btm_screen(&s_dex.bmp_btm);
        DEX_DC_FlushRange(s_canvas, (uint32_t)s_dex.win_btm.sizeX * (uint32_t)s_dex.win_btm.sizeY * 32u);
        DEX_BmpWin_TransVramChar(&s_dex.win_btm);
        DEX_BmpWin_MakeScreen(&s_dex.win_btm);
        DEX_BG_LoadScreenV_Req(BTM_BG_FRAME);
    }
}

static void hide_foreign_sprites(void* tab_work) {
    if (!tab_work) return;
    uint8_t* tw = (uint8_t*)tab_work;
    for (uint32_t i = 0u; i < 6u; i++) {
        void* spr = *(void**)(tw + 0x1Cu + i * 0x14u);
        if (spr) {
            DEX_CLACT_SetVisible(spr, 0u);
        }
    }
}

static void hide_bottom_card_for_moves(void* tab_work) {
    if (!tab_work) return;
    void* btm_card = *(void**)((uint8_t*)tab_work + 4u);
    if (btm_card) {
        DEX_OV296_CardHide(btm_card);
    }
    // Reset residual OV 296 Y-scroll (-24px) on MAIN BG2 so canvas fills y=0..167 with ZERO gap!
    DEX_BG_SetScroll(BTM_BG_FRAME, 0u, 0);
    DEX_BG_SetScroll(BTM_BG_FRAME, 3u, 0);
    DEX_BG_SetVisible(0u, 0u);
    DEX_BG_SetVisible(3u, 0u);
    DEX_BG_SetPriority(BTM_BG_FRAME, 1u);
    DEX_BG_SetVisible(BTM_BG_FRAME, 1u);
}

static void sync_species_from_param(void* param) {
    uint16_t sp = (uint16_t)DEX_OV298_ParamGetSpecies(param);
    uint8_t form = 0u;
    void* game_data = param ? DEX_OV298_ParamGetGameData(param) : 0;
    void* zukan = game_data ? DEX_ZukanSave_FromGameData(game_data) : 0;
    s_dex.zukan = zukan;

    // Preserve user's seen form selection seamlessly across INFO <-> MOVES for the same species!
    if (s_form_has_override && s_form_species == sp && is_species_form_seen(zukan, sp, s_form_override, s_dex.heap_id)) {
        form = s_form_override;
    } else {
        s_form_has_override = 0u;
        s_form_species = sp;
        if (zukan) {
            uint32_t sex = 0u, rare = 0u, disp_form = 0u;
            DEX_ZukanSave_GetDisplayInfo(zukan, sp, &sex, &rare, &disp_form, s_dex.heap_id);
            if (disp_form < 32u) form = (uint8_t)disp_form;
        }
        s_form_override = form;
    }

    s_dex.species       = sp;
    s_dex.form          = form;
    s_dex.evo_sel       = 0u;
    s_dex.evo_modal     = 0u;
    s_dex.evo_modal_top = 0u;
    s_dex.info_page     = 0u;
    s_dex.move_page     = 0u;
    s_dex.move_sel      = 0u;
    s_dex.cache_valid   = 0u;
}

// Refreshes the native OV 296 bottom-screen Pokédex card with the exact seen/caught details
// that the player has unlocked for (sp, form).
static void refresh_bottom_card(void* tab_work, void* param, uint16_t sp, uint8_t form) {
    if (!tab_work || !param || s_is_moves_tab) return;
    void* btm_card = *(void**)((uint8_t*)tab_work + 4u);
    if (!btm_card) return;

    uint32_t sex = 0u, rare = 0u, pid = 0u, is_caught = 0u;
    void* game_data = DEX_OV298_ParamGetGameData(param);
    if (game_data) {
        void* zukan = DEX_ZukanSave_FromGameData(game_data);
        if (zukan) {
            is_caught = DEX_ZukanSave_IsCaught(zukan, sp);
            resolve_seen_sex_rare_for_form(zukan, sp, form, s_dex.heap_id, &sex, &rare);
            if (sp == 327u) {
                pid = DEX_ZukanSave_GetSpindaPid(zukan, 0u);
            }
        }
    }
    DEX_OV296_CardUpdate(btm_card, sp, form, sex, rare, pid, is_caught ? 1u : 0u);
}

static void nav_enable_national_mode(uint32_t show_arrows) {
    if (!s_nav_bar) return;
    uint8_t* nb = (uint8_t*)s_nav_bar;
    void* mgr = *(void**)(nb + 0x2Cu);
    if (!mgr) return;
    *(uint32_t*)(nb + 0x08u) = 0u; // mode = National
    DEX_OV298_NavBtnSetVisible(mgr, nav_get_btn_id(s_nav_bar, 5u), 1u);
    DEX_OV298_NavBtnSetEnable(mgr, nav_get_btn_id(s_nav_bar, 5u), 1u);
    if (show_arrows) {
        *(uint32_t*)(nb + 0x3Cu) = 1u; // showArrows = TRUE
        s_nav_has_prev_next = 1u;
        DEX_OV298_NavBtnSetVisible(mgr, nav_get_btn_id(s_nav_bar, 7u), 1u);
        DEX_OV298_NavBtnSetVisible(mgr, nav_get_btn_id(s_nav_bar, 8u), 1u);
        if (!s_nav_modal_locked) {
            DEX_OV298_NavBtnSetEnable(mgr, nav_get_btn_id(s_nav_bar, 7u), 1u);
            DEX_OV298_NavBtnSetEnable(mgr, nav_get_btn_id(s_nav_bar, 8u), 1u);
        }
    }
    nav_recenter_visible_tabs(s_nav_bar);
}

// Promotes an active Habitat or Search Detail session into the full National Dex list so
// jumping to an evolution outside the current subset is a genuine full jump (UP/DOWN, AREA,
// and backing out with cursor on target_sp all work natively!).
static uint32_t promote_to_national_list(void* param, void* zukan, uint16_t target_sp) {
    if (!s_pokedex_work || !param || !zukan) return 0u;
    uint8_t* pw = (uint8_t*)s_pokedex_work;
    uint8_t* detail = *(uint8_t**)(pw + 0x38u);
    if (!detail) return 0u;

    DEX_ZukanSave_SetDexMode(zukan, 1u); // DEX_NATIONAL
    uint16_t* new_list = 0;
    uint32_t new_cnt = DEX_OV302_BuildDexList(zukan, &new_list, DEX_HEAPID_POKEDEX);
    if (!new_list || new_cnt == 0u) return 0u;

    uint16_t new_idx = 0u;
    uint32_t found = 0u;
    for (uint32_t i = 0u; i < new_cnt; i++) {
        if (new_list[i] == target_sp) {
            new_idx = (uint16_t)i;
            found = 1u;
            break;
        }
    }
    if (!found) {
        DEX_HeapFree(new_list);
        return 0u;
    }

    // Swap DetailParam + DetailCommon pointers BEFORE freeing old Habitat/Search lists!
    *(const uint16_t**)(detail + 0x08u) = new_list;
    *(uint16_t*)(detail + 0x0Cu)        = (uint16_t)new_cnt;
    *(uint16_t*)(detail + 0x0Eu)        = new_idx;
    *(uint32_t*)(detail + 0x14u)        = 0u; // mode = National
    *(const uint16_t**)((uint8_t*)param + 24u) = new_list;
    *(uint16_t*)((uint8_t*)param + 28u)        = (uint16_t)new_cnt;
    uint16_t* idx_ptr = *(uint16_t* const*)((const uint8_t*)param + 32u);
    if (idx_ptr) *idx_ptr = new_idx;

    DEX_OV302_FreeHabitatList(s_pokedex_work);
    DEX_OV302_FreeList(s_pokedex_work);
    *(uint16_t**)(pw + 0x0Cu) = new_list;
    *(uint16_t*)(pw + 0x10u)  = (uint16_t)new_cnt;
    *(uint16_t*)(pw + 0x12u)  = 0u; // searched = FALSE
    *(uint32_t*)(pw + 0x30u)  = 0u; // fromHabitat = FALSE

    nav_enable_national_mode(new_cnt > 1u ? 1u : 0u);
    return 1u;
}

// Performs a full Pokédex jump to a SEEN evolution / Mega / Base Form / Pre-Evolution target.
// Unseen species and unseen forms are strictly blocked!
static void jump_to_evo_target(void* common_work, void* tab_work, void* param, const EvoRow* jt) {
    if (!jt || jt->target_sp == 0u || !param) return;

    uint16_t tsp = jt->target_sp;
    uint8_t  tfm = jt->target_form;
    void* game_data = DEX_OV298_ParamGetGameData(param);
    void* zukan     = game_data ? DEX_ZukanSave_FromGameData(game_data) : 0;
    if (!is_species_form_seen(zukan, tsp, tfm, s_dex.heap_id)) {
        DEX_Snd_PlaySE(SE_DEX_BEEP);
        return;
    }

    // Free our SUB CGRs first so OV296_CardUpdate always has maximum headroom!
    clear_top_icons();

    // Persist the chosen seen form into the Pokédex save (same as selecting it in FORMS tab)
    commit_displayed_form(zukan, tsp, tfm, s_dex.heap_id);

    if (tsp == s_dex.species) {
        // Same-species seen Mega / Primal / Base Form jump!
        s_dex.form          = tfm;
        s_form_species      = tsp;
        s_form_override     = tfm;
        s_form_has_override = 1u;
        s_dex.evo_sel       = 0u;
        s_dex.move_page     = 0u;
        s_dex.move_sel      = 0u;
        s_dex.cache_valid   = 0u;
        refresh_bottom_card(tab_work, param, tsp, tfm);
        DEX_Snd_PlaySE(SE_DEX_CLICK);
        redraw_panels();
        return;
    }

    // Cross-species full jump: locate tsp in current list, or promote Habitat/Search -> National Dex!
    uint32_t synced_to_list = 0u;
    const uint16_t* sp_list = *(const uint16_t* const*)((const uint8_t*)param + 24u);
    uint16_t        sp_cnt  = *(const uint16_t*)((const uint8_t*)param + 28u);
    uint16_t*       idx_ptr = *(uint16_t* const*)((const uint8_t*)param + 32u);
    if (sp_list && idx_ptr) {
        for (uint32_t i = 0u; i < sp_cnt; i++) {
            if (sp_list[i] == tsp) {
                *idx_ptr = (uint16_t)i;
                synced_to_list = 1u;
                break;
            }
        }
    }
    if (!synced_to_list) {
        synced_to_list = promote_to_national_list(param, zukan, tsp);
    }
    if (!synced_to_list) {
        DEX_Snd_PlaySE(SE_DEX_BEEP);
        redraw_panels();
        return;
    }

    DEX_ZukanSave_SetLastSpecies(zukan, tsp);
    s_form_species      = tsp;
    s_form_override     = tfm;
    s_form_has_override = 1u;

    // Run OV 298's native mon-change path (respects exact caught/seen details, Spinda, etc.!)
    DEX_OV298_InfoOnMonChangeOrig(common_work, tab_work, param);
    hide_foreign_sprites(tab_work);

    sync_species_from_param(param);
    DEX_Snd_PlaySE(SE_DEX_CLICK);
    redraw_panels();
}

// ============================================================================
// Hook Entry Points (called from src/pokedex_trampolines.s)
// ============================================================================

__attribute__((used))
uint32_t c_hook_dex_param_get_species(void* param) {
    const uint16_t* list = *(const uint16_t* const*)((const uint8_t*)param + 24u);
    const uint16_t* idxp = *(const uint16_t* const*)((const uint8_t*)param + 32u);
    return (uint32_t)list[*idxp];
}

// Safe ZukanSave_GetDisplayInfo wrapper for OV 298 (INFO/AREA/CRY/FORMS):
__attribute__((used))
void c_hook_dex_get_display_info(void* zukan, uint32_t sp, uint32_t* out_sex,
                                 uint32_t* out_rare, uint32_t* out_form, uint32_t heap_id) {
    uint32_t def_sex = 0u;
    void* prec = DEX_Personal_Load(sp, 0u, heap_id);
    if (prec) {
        uint32_t gr = DEX_Personal_GetParam(prec, 0x14u);
        DEX_Personal_Free(prec);
        if (gr == 254u)      def_sex = 1u; // 100% Female
        else if (gr == 255u) def_sex = 2u; // Genderless
    }
    if (out_sex)  *out_sex  = def_sex;
    if (out_rare) *out_rare = 0u;
    if (out_form) *out_form = 0u;

    if (zukan && DEX_ZukanSave_IsSeen(zukan, sp)) {
        DEX_ZukanSave_GetDisplayInfo(zukan, sp, out_sex, out_rare, out_form, heap_id);
        if (out_sex  && *out_sex  > 2u)   *out_sex  = def_sex;
        if (out_rare && *out_rare > 1u)   *out_rare = 0u;
        if (out_form && *out_form >= 32u) *out_form = 0u;
    }
    if (out_form && s_form_has_override && s_form_species == sp &&
        is_species_form_seen(zukan, sp, s_form_override, heap_id)) {
        *out_form = s_form_override;
        if (out_rare) {
            uint32_t sex = out_sex ? *out_sex : def_sex;
            if (!DEX_ZukanSave_HasSeenVariant(zukan, sp, sex, *out_rare, s_form_override) &&
                DEX_ZukanSave_HasSeenVariant(zukan, sp, sex, *out_rare ^ 1u, s_form_override)) {
                *out_rare ^= 1u;
            }
        }
    }
}

__attribute__((used))
uint32_t c_hook_dex_default_habitat(void* zukan_save, void* list_out, uint32_t heap_id) {
    s_pokedex_work      = list_out ? (void*)((uint8_t*)list_out - 0x0Cu) : 0;
    s_form_has_override = 0u;
    if (zukan_save) {
        // Drop Unova Dex completely and always default to Habitat Dex (mode 2) on Pokédex open
        DEX_ZukanSave_SetDexMode(zukan_save, 2u);
    }
    return DEX_OV302_BuildDexList(zukan_save, list_out, heap_id);
}

__attribute__((used))
void c_hook_dex_detail_start_tab(void* param, void* detail_work) {
    uint32_t* tab_id_ptr = (uint32_t*)((uint8_t*)param + 4u);
    uint32_t tab_id = *tab_id_ptr;
    if (tab_id == 5u) {
        s_is_moves_tab = 1u;
        *tab_id_ptr = 1u;
    } else {
        s_is_moves_tab = 0u;
        // If entering FORMS tab (4), clear form override so FORMS tab updates saved display form cleanly
        if (tab_id == 4u) {
            s_form_has_override = 0u;
        }
    }
    DEX_OV298_DetailStartTabOrig(param, detail_work);
}

static void nav_set_modal_lock(uint32_t lock) {
    if (!s_nav_bar) return;
    void* mgr = *(void**)((uint8_t*)s_nav_bar + 0x2Cu);
    if (!mgr) return;
    if (lock) {
        s_nav_unlock_pending = 0u;
        if (!s_nav_modal_locked) {
            DEX_OV298_NavBtnSetEnable(mgr, nav_get_btn_id(s_nav_bar, 0u), 0u);
            DEX_OV298_NavBtnSetEnable(mgr, nav_get_btn_id(s_nav_bar, 7u), 0u);
            DEX_OV298_NavBtnSetEnable(mgr, nav_get_btn_id(s_nav_bar, 8u), 0u);
            s_nav_modal_locked = 1u;
        }
    } else if (s_nav_modal_locked) {
        DEX_OV298_NavBtnSetEnable(mgr, nav_get_btn_id(s_nav_bar, 0u), 1u);
        if (s_nav_has_prev_next) {
            DEX_OV298_NavBtnSetEnable(mgr, nav_get_btn_id(s_nav_bar, 7u), 1u);
            DEX_OV298_NavBtnSetEnable(mgr, nav_get_btn_id(s_nav_bar, 8u), 1u);
        }
        s_nav_modal_locked = 0u;
        s_nav_unlock_pending = 0u;
    }
}

__attribute__((used))
void c_hook_dex_detail_on_button(void* tab_mgr, void* common_work, uint32_t btn_ret, void* detail_work) {
    // While EVOLUTIONS browser modal is open on INFO: ignore idle (0), B (2/11), and UP/DOWN (3/4/12/13);
    // only touch-clicking another tab (5..9 / 14..18) or X exit (1/10) closes the modal and unlocks nav!
    if (s_dex.active && !s_is_moves_tab && s_dex.evo_modal) {
        if (btn_ret == 0u || btn_ret == 2u || btn_ret == 11u ||
            btn_ret == 3u || btn_ret == 4u || btn_ret == 12u || btn_ret == 13u) {
            return;
        }
        s_dex.evo_modal = 0u;
        nav_set_modal_lock(0u);
    }

    // Clear form override when user exits detail (X/B = 1/2) or browses UP/DOWN (3/4/12/13)
    if (btn_ret == 1u || btn_ret == 2u || btn_ret == 3u || btn_ret == 4u || btn_ret == 12u || btn_ret == 13u) {
        s_form_has_override = 0u;
    }
    if (btn_ret == 5u && detail_work) {
        *(uint32_t*)((uint8_t*)detail_work + 0x28u) = 5u;
    }

    uint32_t mapped = btn_ret;
    if (s_is_moves_tab) {
        if (btn_ret == 5u)       mapped = 6u;
        else if (btn_ret == 6u)  mapped = 5u;
        else if (btn_ret == 14u) mapped = 15u;
        else if (btn_ret == 15u) mapped = 14u;
    }

    DEX_OV298_TabMgrOnButton(tab_mgr, common_work, mapped);
}

__attribute__((used))
void* c_hook_dex_nav_create_buttons(void* init_struct, uint32_t heap_id) {
    if (init_struct) {
        uint8_t* btns = *(uint8_t**)init_struct;
        if (btns) {
            uint8_t* b_moves = btns + 2u * 0x20u;
            const uint8_t* b_forms = btns + 3u * 0x20u;
            *(uint16_t*)(b_moves + 0x0Au) = *(const uint16_t*)(b_forms + 0x0Au);
            *(uint16_t*)(b_moves + 0x0Cu) = *(const uint16_t*)(b_forms + 0x0Cu);
            *(uint16_t*)(b_moves + 0x0Eu) = *(const uint16_t*)(b_forms + 0x0Eu);
            *(uint16_t*)(b_moves + 0x10u) = MOVES_ANIM_NORMAL;
            *(uint16_t*)(b_moves + 0x12u) = MOVES_ANIM_NORMAL;
            *(uint16_t*)(b_moves + 0x14u) = MOVES_ANIM_PRESSED;
            *(uint32_t*)(b_moves + 0x18u) = 0u;
            *(uint32_t*)(b_moves + 0x1Cu) = SE_DEX_CLICK;
        }
    }
    return DEX_OV298_NavCreateBtnsOrig(init_struct, heap_id);
}

__attribute__((used))
void c_hook_dex_nav_key_input(void* nav_bar) {
    s_nav_bar = nav_bar;
    // Deferred unlock after modal closes: wait until B/UP/DOWN are released so OV 298 never eats a stale edge!
    if (s_nav_unlock_pending) {
        if ((DEX_HID_GetHeld() & (KEY_B | KEY_UP | KEY_DOWN)) == 0u) {
            nav_set_modal_lock(0u);
        }
        return;
    }
    // While EVOLUTIONS browser modal is open on INFO, swallow D-pad / L / R so OV 298 doesn't change species/tabs!
    if (s_dex.active && !s_is_moves_tab && s_dex.evo_modal) return;

    uint8_t* nb = (uint8_t*)nav_bar;
    void* mgr = *(void**)(nb + 0x2Cu);
    if (!mgr) return;

    uint32_t trig = DEX_HID_GetPressed();
    uint32_t rep  = DEX_HID_GetRepeat();
    uint32_t cur_tab = *(const uint32_t*)(nb + 0x14u);

    static const uint8_t kOrderTabs[5] = {
        NAV_TAB_INFO, NAV_TAB_AREA, NAV_TAB_MOVES, NAV_TAB_CRY, NAV_TAB_FORMS
    };
    static const uint8_t kOrderBtns[5] = { 6u, 5u, 2u, 4u, 3u };

    uint32_t go_left  = (rep & KEY_LEFT) != 0u;
    uint32_t go_right = (rep & KEY_RIGHT) != 0u;
    if (cur_tab == NAV_TAB_INFO || cur_tab == NAV_TAB_MOVES) {
        if (trig & KEY_L) go_left = 1u;
        if (trig & KEY_R) go_right = 1u;
    }

    uint32_t target_btn = 9u;
    if (go_left || go_right) {
        uint32_t pos = 0u;
        for (uint32_t i = 0u; i < 5u; i++) {
            if (kOrderTabs[i] == cur_tab) { pos = i; break; }
        }
        for (uint32_t step = 1u; step <= 4u; step++) {
            uint32_t npos = go_right ? ((pos + step) >= 5u ? (pos + step - 5u) : (pos + step))
                                     : ((pos + 5u - step) >= 5u ? (pos - step) : (pos + 5u - step));
            uint32_t cand_btn = kOrderBtns[npos];
            if (DEX_OV298_NavBtnIsVisible(mgr, nav_get_btn_id(nav_bar, cand_btn))) {
                target_btn = cand_btn;
                break;
            }
        }
    }

    if (target_btn != 9u) {
        DEX_OV298_NavBtnTrigger(mgr, nav_get_btn_id(nav_bar, target_btn));
    }

    if ((trig & (KEY_UP | KEY_DOWN)) == 0u) {
        if (rep & KEY_UP) {
            DEX_OV298_NavBtnTrigger(mgr, nav_get_btn_id(nav_bar, 8u));
        } else if (rep & KEY_DOWN) {
            DEX_OV298_NavBtnTrigger(mgr, nav_get_btn_id(nav_bar, 7u));
        }
    }

    uint32_t click_ret = DEX_OV298_NavGetClick(nav_bar);
    uint32_t hold_ret  = DEX_OV298_NavGetHold(nav_bar);

    if (click_ret != 0u) {
        uint32_t sel_btn = nav_ret_to_btn(click_ret);
        uint32_t sel_tab = nav_ret_to_tab(click_ret);
        if (sel_btn != 9u && sel_tab != NAV_TAB_NONE) {
            for (uint32_t b = 2u; b <= 6u; b++) {
                uint32_t en = (b == sel_btn) ? 0u : 1u;
                DEX_OV298_NavBtnSetEnable(mgr, nav_get_btn_id(nav_bar, b), en);
            }
            *(uint32_t*)(nb + 0x18u) = sel_tab;
            nav_start_pulse_impl(nav_bar);
        }
    }

    if (hold_ret >= 14u && hold_ret <= 18u) {
        nav_stop_pulse_impl(nav_bar);
    }
}

__attribute__((used))
uint32_t c_hook_dex_nav_tab_to_btn(uint32_t tab_idx) {
    return nav_tab_to_btn(tab_idx);
}

__attribute__((used))
void c_hook_dex_nav_start_pulse(void* nav_bar) {
    nav_start_pulse_impl(nav_bar);
}

__attribute__((used))
void c_hook_dex_nav_stop_pulse(void* nav_bar) {
    nav_stop_pulse_impl(nav_bar);
}

__attribute__((used))
void c_hook_dex_nav_info_init(void* nav_bar, uint32_t mode, uint32_t tab_idx, uint32_t has_prev_next) {
    s_nav_bar            = nav_bar;
    s_nav_has_prev_next  = (uint8_t)(has_prev_next != 0u);
    s_nav_modal_locked   = 0u;
    s_nav_unlock_pending = 0u;
    if (s_is_moves_tab) tab_idx = NAV_TAB_MOVES;
    DEX_OV298_NavInitOrig(nav_bar, mode, tab_idx, has_prev_next);
    nav_recenter_visible_tabs(nav_bar);
}

__attribute__((used))
void c_hook_dex_nav_info_set_tab(void* nav_bar, uint32_t tab_idx) {
    if (s_is_moves_tab) tab_idx = NAV_TAB_MOVES;
    nav_set_tab_impl(nav_bar, tab_idx);
}

__attribute__((used))
void c_hook_dex_nav_set_tab(void* nav_bar, uint32_t tab_idx) {
    nav_set_tab_impl(nav_bar, tab_idx);
}

__attribute__((used))
void c_hook_dex_info_init(void* common_work, void* tab_work, void* param) {
    DEX_OV298_InfoPostInitOrig(common_work, tab_work, param);

    zero_bytes(&s_dex, sizeof(s_dex));
    init_icon_handles();
    if (!common_work || !tab_work || !param) return;

    uint16_t heap_id = *(uint16_t*)common_work;
    s_dex.heap_id = heap_id;
    s_dex.font    = *(void**)((uint8_t*)tab_work + 0x110u);

    // 1. Acquire required VRAM windows FIRST before taking over any native display layers!
    uint32_t top_ok = 0u;
    uint32_t btm_ok = 1u;
    if (s_is_moves_tab) {
        top_ok = init_local_bmpwin(&s_dex.win_top, &s_dex.bmp_top, TOP_BG_FRAME, 0u, 32u, 24u);
        if (top_ok) {
            btm_ok = init_local_bmpwin(&s_dex.win_btm, &s_dex.bmp_btm, BTM_BG_FRAME, 0u, 32u, 21u);
        }
    } else {
        top_ok = init_local_bmpwin(&s_dex.win_top, &s_dex.bmp_top, TOP_BG_FRAME, 2u, 32u, 22u);
    }

    // If either VRAM allocation failed, unwind cleanly and leave vanilla Pokédex intact!
    if (!top_ok || !btm_ok) {
        if (top_ok) free_local_bmpwin(&s_dex.win_top);
        if (s_is_moves_tab && top_ok && btm_ok) free_local_bmpwin(&s_dex.win_btm);
        zero_bytes(&s_dex, sizeof(s_dex));
        init_icon_handles();
        return;
    }

    s_dex.top_ready = 1u;
    s_dex.btm_ready = s_is_moves_tab ? 1u : 0u;

    // 2. Now safely take over display layers & load Pokédex palette
    hide_foreign_sprites(tab_work);
    DEX_BG_SetVisible(4u, 0u);
    DEX_BG_SetVisible(7u, 1u);
    DEX_BG_SetScroll(TOP_BG_FRAME, 0u, 0);
    DEX_BG_SetScroll(TOP_BG_FRAME, 3u, 0);
    DEX_BG_SetPriority(TOP_BG_FRAME, 1u);
    DEX_BG_SetVisible(TOP_BG_FRAME, 1u);
    DEX_BG_ClearScreenCode(TOP_BG_FRAME);

    DEX_DC_FlushRange((void*)kDexPanelPal, sizeof(kDexPanelPal));
    DEX_GXS_LoadBGPltt(kDexPanelPal, PANEL_PAL_SLOT * 32u, sizeof(kDexPanelPal));

    if (s_is_moves_tab) {
        DEX_BG_SetVisible(5u, 0u);
        hide_bottom_card_for_moves(tab_work);
        DEX_BG_ClearScreenCode(BTM_BG_FRAME);
        DEX_GX_LoadBGPltt(kDexPanelPal, PANEL_PAL_SLOT * 32u, sizeof(kDexPanelPal));
    } else {
        DEX_BG_SetVisible(5u, 1u);
    }

    // 3. Acquire native CLACT_UNIT & register official BW2 a/0/8/2 Type & Category icon resources
    void* disp_work = DEX_OV298_ParamGetDispWork(param);
    if (disp_work) {
        s_dex.clact_unit = DEX_OV298_DispGetClactUnit(disp_work);
    }
    setup_icon_resources();

    // 4. Open live ROM text banks & NARC handles
    s_dex.msg_species    = DEX_MsgDataCreate(0u, ARC_MSG_SYSTEM, BANK_SPECIES_NAMES, heap_id);
    s_dex.msg_moves      = DEX_MsgDataCreate(0u, ARC_MSG_SYSTEM, BANK_MOVE_NAMES,    heap_id);
    s_dex.msg_move_descs = DEX_MsgDataCreate(0u, ARC_MSG_SYSTEM, BANK_MOVE_DESCS,    heap_id);
    s_dex.msg_abils      = DEX_MsgDataCreate(0u, ARC_MSG_SYSTEM, BANK_ABILITY_NAMES, heap_id);
    s_dex.msg_items      = DEX_MsgDataCreate(0u, ARC_MSG_SYSTEM, BANK_ITEM_NAMES,    heap_id);
    s_dex.arc_personal   = DEX_ArcCreateHandle(ARC_PERSONAL,   heap_id);
    s_dex.arc_learnsets  = DEX_ArcCreateHandle(ARC_LEARNSETS,  heap_id);
    s_dex.arc_evos       = DEX_ArcCreateHandle(ARC_EVOLUTIONS, heap_id);
    s_dex.arc_moves      = DEX_ArcCreateHandle(ARC_WAZADATA,   heap_id);
    s_dex.arc_egg        = DEX_ArcCreateHandle(ARC_EGG_MOVES,  heap_id);
    s_dex.arc_tml1       = DEX_ArcCreateHandle(ARC_ITEM_MISC,  heap_id);
    s_dex.arc_mega       = DEX_ArcCreateHandle(ARC_SCRIPT_MISC, heap_id);

    // Validate TML1 header & total file size before any offset reads
    if (s_dex.arc_tml1 && TML1_FILE_IDX < get_arc_file_count(s_dex.arc_tml1)) {
        uint32_t tsz = DEX_ArcGetDataSize(s_dex.arc_tml1, TML1_FILE_IDX);
        if (tsz >= 8u) {
            uint8_t thdr[8];
            zero_bytes(thdr, sizeof(thdr));
            DEX_ArcLoadDataOfs(s_dex.arc_tml1, TML1_FILE_IDX, 0u, 8u, thdr);
            if (thdr[0] == 'T' && thdr[1] == 'M' && thdr[2] == 'L' && thdr[3] == '1') {
                s_dex.tml1_file_sz = tsz;
                s_dex.tml1_entries = (uint16_t)(thdr[4] | ((uint16_t)thdr[5] << 8));
                s_dex.tml1_stride  = (uint16_t)(thdr[6] | ((uint16_t)thdr[7] << 8));
            }
        }
    }

    // Validate SCN1 Mega/Primal/Ultra container a/0/6/5[1017] without allocating 24 KB on Heap 0x95!
    if (s_dex.arc_mega && MEGA_TABLE_FILE_IDX < get_arc_file_count(s_dex.arc_mega)) {
        uint32_t msz = DEX_ArcGetDataSize(s_dex.arc_mega, MEGA_TABLE_FILE_IDX);
        if (msz >= MEGA_TABLE_END_OFS) {
            uint8_t mhdr[4];
            zero_bytes(mhdr, sizeof(mhdr));
            DEX_ArcLoadDataOfs(s_dex.arc_mega, MEGA_TABLE_FILE_IDX, 0u, 4u, mhdr);
            if (mhdr[0] == 'S' && mhdr[1] == 'C' && mhdr[2] == 'N' && mhdr[3] == '1') {
                s_dex.mega_file_sz = msz;
            }
        }
    }

    // Include SUB OBJ (bit 4 = 0x10) in OV 298's SUB fade plane1 so top-screen Type & Category icons
    // fade smoothly in hardware lockstep with the rest of the top screen during tab switches & exits!
    {
        uint32_t* sub_fade = *(uint32_t**)((uint8_t*)tab_work + 0x10u);
        if (sub_fade) {
            sub_fade[0] |= 0x10u;
        }
    }
    // Hide bottom MOVES OAM icons until their palette matches the page fade
    // (first Blend_Update sync, or the first active frame as a fallback).
    s_dex.btm_icons_defer = s_is_moves_tab ? 1u : 0u;

    s_dex.active = 1u;
    sync_species_from_param(param);
    redraw_panels();
}

__attribute__((used))
void c_hook_dex_info_mon_change(void* common_work, void* tab_work, void* param) {
    clear_top_icons();
    DEX_OV298_InfoOnMonChangeOrig(common_work, tab_work, param);
    if (!s_dex.active) return;

    hide_foreign_sprites(tab_work);
    if (s_is_moves_tab) {
        hide_bottom_card_for_moves(tab_work);
    }
    sync_species_from_param(param);
    redraw_panels();
}

__attribute__((used))
uint32_t c_hook_dex_info_touch(void* common_work, void* tab_work, void* param) {
    (void)common_work;
    (void)tab_work;
    (void)param;
    if (!s_dex.active || !s_is_moves_tab) return 0u;

    uint32_t tx = 0u, ty = 0u;
    if (!DEX_TP_GetPointTrg(&tx, &ty)) return 0u;

    // 1. Category Filter Tabs (y=5..24): [ LVL ] [ TM ] [ EGG ] [ TUT ]
    if (ty >= SUBTAB_Y && ty < (SUBTAB_Y + SUBTAB_H)) {
        uint8_t new_tab = s_dex.move_subtab;
        if (tx >= SUBTAB_0_X && tx < (SUBTAB_0_X + SUBTAB_W))      new_tab = MOVES_SUB_LEVELUP;
        else if (tx >= SUBTAB_1_X && tx < (SUBTAB_1_X + SUBTAB_W)) new_tab = MOVES_SUB_TMHM;
        else if (tx >= SUBTAB_2_X && tx < (SUBTAB_2_X + SUBTAB_W)) new_tab = MOVES_SUB_EGG;
        else if (tx >= SUBTAB_3_X && tx < (SUBTAB_3_X + SUBTAB_W)) new_tab = MOVES_SUB_TUTOR;
        if (new_tab != s_dex.move_subtab) {
            s_dex.move_subtab = new_tab;
            s_dex.move_page   = 0u;
            s_dex.move_sel    = 0u;
            DEX_Snd_PlaySE(SE_DEX_CLICK);
            redraw_panels();
            return 1u;
        }
        return 0u;
    }

    // 2. Touchable Move Rows (y=27..135): instant zero-NARC-read lookup from cached active_list!
    if (ty >= MLIST_ROW_Y0 && ty < (MLIST_ROW_Y0 + MOVES_ROWS_PER_PAGE * MLIST_ROW_H) && tx >= 8u && tx < 248u) {
        uint32_t row = udiv_small(ty - MLIST_ROW_Y0, MLIST_ROW_H);
        uint32_t start = (uint32_t)s_dex.move_page * MOVES_ROWS_PER_PAGE;
        if (row < MOVES_ROWS_PER_PAGE && (start + row) < s_dex.active_cnt) {
            if (s_dex.move_sel != (uint8_t)row) {
                s_dex.move_sel = (uint8_t)row;
                DEX_Snd_PlaySE(SE_DEX_CLICK);
                redraw_panels();
            }
            return 1u;
        }
        return 0u;
    }

    // 3. Single Centered Pager Bar (y=144..163): [ ◀ Prev ] / [ Next ▶ ]
    if (ty >= PAGER_Y && ty < (PAGER_Y + PAGER_H)) {
        uint32_t cnt = s_dex.active_cnt;
        uint32_t pages = (cnt == 0u) ? 1u : udiv_small(cnt + MOVES_ROWS_PER_PAGE - 1u, MOVES_ROWS_PER_PAGE);
        if (pages <= 1u) return 0u;
        if (tx >= PAGER_PREV_X && tx < (PAGER_PREV_X + PAGER_PREV_W)) {
            s_dex.move_page = (s_dex.move_page == 0u) ? (uint8_t)(pages - 1u) : (uint8_t)(s_dex.move_page - 1u);
            s_dex.move_sel = 0u;
            DEX_Snd_PlaySE(SE_DEX_CLICK);
            redraw_panels();
            return 1u;
        } else if (tx >= PAGER_NEXT_X && tx < (PAGER_NEXT_X + PAGER_NEXT_W)) {
            s_dex.move_page = (uint8_t)(s_dex.move_page + 1u);
            if (s_dex.move_page >= pages) s_dex.move_page = 0u;
            s_dex.move_sel = 0u;
            DEX_Snd_PlaySE(SE_DEX_CLICK);
            redraw_panels();
            return 1u;
        }
    }
    return 0u;
}

__attribute__((used))
void c_hook_dex_info_keys(void* common_work, void* tab_work, void* param) {
    if (!s_dex.active) return;

    // Reveal deferred bottom MOVES OAM icons once OV 298 enters State 3 (fade-in complete!)
    if (s_dex.btm_icons_defer) {
        s_dex.btm_icons_defer = 0u;
        set_btm_icons_visible(1u);
    }

    uint32_t keys = DEX_HID_GetPressed();
    uint32_t rep  = DEX_HID_GetRepeat();
    if (keys == 0u && rep == 0u) return;

    // While EVOLUTIONS browser modal is open: D-pad scrolls, A jumps, B/Y close cleanly!
    if (!s_is_moves_tab && s_dex.evo_modal) {
        uint32_t jcnt = s_dex.evo_jump_cnt;
        if (jcnt == 0u) {
            s_dex.evo_modal = 0u;
            s_nav_unlock_pending = 1u;
            redraw_panels();
            return;
        }
        if (keys & (KEY_Y | KEY_B)) {
            s_dex.evo_modal = 0u;
            s_nav_unlock_pending = 1u;
            DEX_Snd_PlaySE(SE_DEX_CLICK);
            redraw_panels();
            return;
        }
        if (keys & KEY_A) {
            if (s_dex.evo_sel >= jcnt) s_dex.evo_sel = 0u;
            EvoRow target = s_dex.evo_jumps[s_dex.evo_sel];
            if ((target.flags & EVO_FLAG_SEEN) == 0u) {
                DEX_Snd_PlaySE(SE_DEX_BEEP);
                return;
            }
            s_dex.evo_modal = 0u;
            s_nav_unlock_pending = 1u;
            jump_to_evo_target(common_work, tab_work, param, &target);
            return;
        }
        if (rep & KEY_DOWN) {
            s_dex.evo_sel = (uint8_t)((s_dex.evo_sel + 1u) >= jcnt ? 0u : (s_dex.evo_sel + 1u));
            DEX_Snd_PlaySE(SE_DEX_CLICK);
            redraw_panels();
            return;
        }
        if (rep & KEY_UP) {
            s_dex.evo_sel = (uint8_t)((s_dex.evo_sel == 0u) ? (jcnt - 1u) : (s_dex.evo_sel - 1u));
            DEX_Snd_PlaySE(SE_DEX_CLICK);
            redraw_panels();
            return;
        }
        if (rep & (KEY_RIGHT | KEY_R)) {
            uint32_t n = (uint32_t)s_dex.evo_sel + EVO_MODAL_ROWS;
            s_dex.evo_sel = (uint8_t)((n >= jcnt) ? (jcnt - 1u) : n);
            DEX_Snd_PlaySE(SE_DEX_CLICK);
            redraw_panels();
            return;
        }
        if (rep & (KEY_LEFT | KEY_L)) {
            s_dex.evo_sel = (uint8_t)((s_dex.evo_sel >= EVO_MODAL_ROWS) ? (s_dex.evo_sel - EVO_MODAL_ROWS) : 0u);
            DEX_Snd_PlaySE(SE_DEX_CLICK);
            redraw_panels();
            return;
        }
        return;
    }

    if (keys == 0u) return;

    if ((keys & KEY_START) && s_dex.form_cnt > 1u) {
        uint8_t next_form = s_dex.form;
        for (uint32_t step = 1u; step < s_dex.form_cnt; step++) {
            uint8_t cand = (uint8_t)(((uint32_t)s_dex.form + step) >= s_dex.form_cnt
                                     ? ((uint32_t)s_dex.form + step - s_dex.form_cnt)
                                     : ((uint32_t)s_dex.form + step));
            if (is_species_form_seen(s_dex.zukan, s_dex.species, cand, s_dex.heap_id)) {
                next_form = cand;
                break;
            }
        }
        if (next_form == s_dex.form) return;
        commit_displayed_form(s_dex.zukan, s_dex.species, next_form, s_dex.heap_id);
        s_dex.form          = next_form;
        s_form_species      = s_dex.species;
        s_form_override     = next_form;
        s_form_has_override = 1u;
        s_dex.evo_sel       = 0u;
        s_dex.evo_modal     = 0u;
        s_dex.evo_modal_top = 0u;
        s_dex.move_page     = 0u;
        s_dex.move_sel      = 0u;
        s_dex.cache_valid   = 0u;
        clear_top_icons();
        refresh_bottom_card(tab_work, param, s_dex.species, s_dex.form);
        DEX_Snd_PlaySE(SE_DEX_CLICK);
        redraw_panels();
        return;
    }

    if (!s_is_moves_tab) {
        if (keys & KEY_SELECT) {
            s_dex.info_page ^= 1u;
            DEX_Snd_PlaySE(SE_DEX_CLICK);
            redraw_panels();
            return;
        }
        if ((keys & KEY_Y) && s_dex.evo_jump_cnt >= 2u) {
            s_dex.info_page = 0u;
            s_dex.evo_modal = 1u;
            s_dex.evo_modal_top = 0u;
            nav_set_modal_lock(1u);
            DEX_Snd_PlaySE(SE_DEX_CLICK);
            redraw_panels();
            return;
        }
        if ((keys & KEY_A) && !s_dex.info_page && s_dex.evo_jump_cnt > 0u) {
            if (s_dex.evo_jump_cnt >= 2u) {
                s_dex.evo_modal = 1u;
                s_dex.evo_modal_top = 0u;
                nav_set_modal_lock(1u);
                DEX_Snd_PlaySE(SE_DEX_CLICK);
                redraw_panels();
                return;
            }
            EvoRow target = s_dex.evo_jumps[0];
            if ((target.flags & EVO_FLAG_SEEN) == 0u) {
                DEX_Snd_PlaySE(SE_DEX_BEEP);
                return;
            }
            jump_to_evo_target(common_work, tab_work, param, &target);
            return;
        }
        return;
    }

    // MOVES Tab button controls:
    //   X / SELECT: switch move category tab (LVL -> TM -> EGG -> TUT)
    //   A:          advance move selection (wraps cleanly to next page!)
    //   Y:          advance page
    if (keys & (KEY_X | KEY_SELECT)) {
        s_dex.move_subtab = (uint8_t)(s_dex.move_subtab + 1u);
        if (s_dex.move_subtab > MOVES_SUB_TUTOR) s_dex.move_subtab = MOVES_SUB_LEVELUP;
        s_dex.move_page = 0u;
        s_dex.move_sel  = 0u;
        DEX_Snd_PlaySE(SE_DEX_CLICK);
        redraw_panels();
        return;
    }

    uint32_t cnt = s_dex.active_cnt;
    if (cnt == 0u) return;
    uint32_t pages = udiv_small(cnt + MOVES_ROWS_PER_PAGE - 1u, MOVES_ROWS_PER_PAGE);

    if (keys & KEY_A) {
        uint32_t abs_idx = (uint32_t)s_dex.move_page * MOVES_ROWS_PER_PAGE + (uint32_t)s_dex.move_sel + 1u;
        if (abs_idx >= cnt) abs_idx = 0u;
        s_dex.move_page = (uint8_t)udiv_small(abs_idx, MOVES_ROWS_PER_PAGE);
        s_dex.move_sel  = (uint8_t)(abs_idx - (uint32_t)s_dex.move_page * MOVES_ROWS_PER_PAGE);
        DEX_Snd_PlaySE(SE_DEX_CLICK);
        redraw_panels();
        return;
    }
    if ((keys & KEY_Y) && pages > 1u) {
        s_dex.move_page = (uint8_t)(s_dex.move_page + 1u);
        if (s_dex.move_page >= pages) s_dex.move_page = 0u;
        s_dex.move_sel = 0u;
        DEX_Snd_PlaySE(SE_DEX_CLICK);
        redraw_panels();
        return;
    }
}

__attribute__((used))
void c_hook_dex_info_start_out(uint32_t* main_fade, uint32_t exit_kind) {
    // OV298 commits the transition here, after touch or key input resolves.
    // Only Close/Return also dismiss the navigation sprites on MAIN OBJ.
    // Tab switches keep MAIN OBJ out of the hardware fade (the touch bar
    // stays lit) and darken the icon palettes in c_hook_dex_info_sync_icons.
    if (s_dex.active && s_is_moves_tab) {
        if (exit_kind == 2u) {
            main_fade[0] |= BLEND_PLANE_OBJ;
        } else if (!s_dex.icon_colors_ok) {
            set_btm_icons_visible(0u);
        }
    }
    DEX_OV298_BlendStartOut(main_fade);
}

// Runs right after OV298's per-frame Blend_Update on the Info/Moves page.
// main_fade = {plane1, plane2, ev, step, wait}; ev 16 = lit, 0 = black.
__attribute__((used))
void c_hook_dex_info_sync_icons(const uint32_t* main_fade) {
    if (!s_dex.active || !s_is_moves_tab || !s_dex.icon_colors_ok ||
        s_dex.pltt_main == CLGRP_INVALID || !main_fade) {
        return;
    }
    // Closing the whole screen fades MAIN OBJ in hardware; darkening the
    // palette as well would fade the icons twice.
    if (main_fade[0] & BLEND_PLANE_OBJ) return;

    int32_t ev = (int32_t)main_fade[2];
    if (ev < 0) ev = 0;
    if (ev > 16) ev = 16;
    if (ev != s_dex.icon_ev) {
        // Same math as the hardware brightness-down blend (EVY = 16 - ev).
        uint32_t evy = 16u - (uint32_t)ev;
        volatile uint16_t* dst = MAIN_OBJ_PLTT_VRAM + (ICON_MAIN_PAL_OFS / 2u);
        for (uint32_t i = 0u; i < ICON_MAIN_PAL_COLORS; i++) {
            uint32_t c = s_dex.icon_colors[i];
            uint32_t r = c & 31u, g = (c >> 5) & 31u, b = (c >> 10) & 31u;
            r -= (r * evy) >> 4;
            g -= (g * evy) >> 4;
            b -= (b * evy) >> 4;
            dst[i] = (uint16_t)(r | (g << 5) | (b << 10));
        }
        s_dex.icon_ev = (int16_t)ev;
    }
    if (s_dex.btm_icons_defer) {
        s_dex.btm_icons_defer = 0u;
        set_btm_icons_visible(1u);
    }
}

__attribute__((used))
void c_hook_dex_info_end(void* common_work, void* tab_work, void* param) {
    // Unwind each resource independently so partial init never leaks!
    s_nav_bar            = 0;
    s_nav_modal_locked   = 0u;
    s_nav_unlock_pending = 0u;
    release_all_icon_resources();

    if (s_dex.top_ready) {
        free_local_bmpwin(&s_dex.win_top);
        s_dex.top_ready = 0u;
    }
    if (s_dex.btm_ready) {
        free_local_bmpwin(&s_dex.win_btm);
        s_dex.btm_ready = 0u;
    }

    if (s_dex.active) {
        if (s_dex.msg_species)    DEX_MsgDataDelete(s_dex.msg_species);
        if (s_dex.msg_moves)      DEX_MsgDataDelete(s_dex.msg_moves);
        if (s_dex.msg_move_descs) DEX_MsgDataDelete(s_dex.msg_move_descs);
        if (s_dex.msg_abils)      DEX_MsgDataDelete(s_dex.msg_abils);
        if (s_dex.msg_items)      DEX_MsgDataDelete(s_dex.msg_items);
        if (s_dex.arc_personal)   DEX_ArcFreeHandle(s_dex.arc_personal);
        if (s_dex.arc_learnsets)  DEX_ArcFreeHandle(s_dex.arc_learnsets);
        if (s_dex.arc_evos)       DEX_ArcFreeHandle(s_dex.arc_evos);
        if (s_dex.arc_moves)      DEX_ArcFreeHandle(s_dex.arc_moves);
        if (s_dex.arc_egg)        DEX_ArcFreeHandle(s_dex.arc_egg);
        if (s_dex.arc_tml1)       DEX_ArcFreeHandle(s_dex.arc_tml1);
        if (s_dex.arc_mega)       DEX_ArcFreeHandle(s_dex.arc_mega);

        DEX_BG_ClearScreenCode(TOP_BG_FRAME);
        DEX_BG_LoadScreenV_Req(TOP_BG_FRAME);
        if (s_is_moves_tab) {
            DEX_BG_ClearScreenCode(BTM_BG_FRAME);
            DEX_BG_LoadScreenV_Req(BTM_BG_FRAME);
            DEX_BG_SetScroll(BTM_BG_FRAME, 0u, 0);
            DEX_BG_SetScroll(BTM_BG_FRAME, 3u, 0);
            DEX_BG_SetVisible(0u, 1u);
            DEX_BG_SetVisible(2u, 1u);
            DEX_BG_SetVisible(3u, 1u);
        }
        DEX_BG_SetVisible(4u, 1u);
        DEX_BG_SetVisible(5u, 1u);
        DEX_BG_SetVisible(7u, 1u);

        zero_bytes(&s_dex, sizeof(s_dex));
        init_icon_handles();
    }
    // Restore OV 298's original SUB fade plane1 (clear SUB OBJ bit 4) before returning
    if (tab_work) {
        uint32_t* sub_fade = *(uint32_t**)((uint8_t*)tab_work + 0x10u);
        if (sub_fade) {
            sub_fade[0] &= ~0x10u;
        }
    }
    DEX_OV298_InfoEndHookOrig(common_work, tab_work, param);
}
