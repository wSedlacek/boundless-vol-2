#ifndef BW2_ADDRS_H
#define BW2_ADDRS_H

#include <stdint.h>

// ============================================================================
// Pokémon Black 2 (USA, Europe) /
// Boundless Black 2 v1.1.0 + Boundless Collection r30.1 Addresses & Config Bits
//
// Thumb addresses in bw2_thumb.ld and payload/linker.ld include the Thumb bit.
// ARM-mode NitroSDK helpers (DC_FlushRange, IC_InvalidateRange) keep LSB = 0.
// ============================================================================

// Link fixed Thumb targets directly so callers need no address literal or BLX.
#define BW2_THUMB(name, pointer_type) extern __typeof__(*(pointer_type)0) name

// Common function pointer typedefs
typedef uint32_t  (*fn_u32_void)(void);
typedef uint32_t  (*fn_u32_u32)(uint32_t);
typedef uint32_t  (*fn_u32_2u32)(uint32_t, uint32_t);
typedef uint32_t  (*fn_u32_3u32)(uint32_t, uint32_t, uint32_t);
typedef uint32_t  (*fn_u32_4u32)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t  (*fn_u32_6u32)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t  (*fn_u32_ptr)(void*);
typedef uint32_t  (*fn_u32_ptr_u16)(void*, uint16_t);
typedef uint32_t  (*fn_u32_ptr_u32)(void*, uint32_t);
typedef uint32_t  (*fn_u32_ptr_2u32)(void*, uint32_t, uint32_t);
typedef uint32_t  (*fn_u32_ptr_3u32)(void*, uint32_t, uint32_t, uint32_t);
typedef uint32_t  (*fn_u32_2ptr)(void*, void*);
typedef uint32_t  (*fn_u32_ptr_2ptr)(void*, void*, void*);
typedef uint32_t  (*fn_u32_3ptr)(void*, void*, void*);
typedef uint32_t  (*fn_u32_4ptr)(void*, void*, void*, void*);
typedef void*     (*fn_ptr_u32)(uint32_t);
typedef void*     (*fn_ptr_2u32)(uint32_t, uint32_t);
typedef void*     (*fn_ptr_3u32)(uint32_t, uint32_t, uint32_t);
typedef void*     (*fn_ptr_4u32)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void*     (*fn_ptr_ptr)(void*);
typedef void*     (*fn_ptr_ptr_u32)(void*, uint32_t);
typedef void*     (*fn_ptr_ptr_2u32)(void*, uint32_t, uint32_t);
typedef void*     (*fn_ptr_ptr_3u32)(void*, uint32_t, uint32_t, uint32_t);
typedef void*     (*fn_ptr_ptr_u32_ptr_u32)(void*, uint32_t, void*, uint32_t);
typedef void*     (*fn_ptr_3ptr)(void*, void*, void*);
typedef void*     (*fn_ptr_3ptr_u32)(void*, void*, void*, uint32_t);
typedef void*     (*fn_ptr_4ptr)(void*, void*, void*, void*);
typedef uint16_t* (*fn_u16ptr_ptr_u32)(void*, uint32_t);
typedef const uint16_t* (*fn_c16ptr_ptr)(void*);
typedef void      (*fn_void_void)(void);
typedef void      (*fn_void_u32)(uint32_t);
typedef void      (*fn_void_2u32)(uint32_t, uint32_t);
typedef void      (*fn_void_6u32)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
typedef void      (*fn_void_ptr)(void*);
typedef void      (*fn_void_ptr_cptr)(void*, const void*);
typedef void      (*fn_void_2ptr)(void*, void*);
typedef void      (*fn_void_3ptr)(void*, void*, void*);
typedef void      (*fn_void_ptr_u32)(void*, uint32_t);
typedef void      (*fn_void_ptr_2u32)(void*, uint32_t, uint32_t);
typedef void      (*fn_void_ptr_3u32)(void*, uint32_t, uint32_t, uint32_t);
typedef void      (*fn_void_ptr_4u32)(void*, uint32_t, uint32_t, uint32_t, uint32_t);
typedef void      (*fn_void_ptr_u32_ptr)(void*, uint32_t, void*);
typedef void      (*fn_void_ptr_u32_ptr_u32)(void*, uint32_t, void*, uint32_t);
typedef void      (*fn_void_ptr_ptr_u32)(void*, void*, uint32_t);
typedef void      (*fn_void_ptr_cptr_u32)(void*, const void*, uint32_t);
typedef void      (*fn_void_u32_ptr_u32)(uint32_t, void*, uint32_t);

// ============================================================================
// Persistent SaveData Config[0..1] & EventWork Assignments
//   Config[0] bit 11: UI THEME      (0 = BLACK 2, 1 = WHITE 2)
//   Config[0] bit 12: (unused / reserved)
//   Config[0] bit 13: QUICK SAVE    (0 = OFF, 1 = ON)
//   Config[0] bit 14: BAG AUTO-SORT (0 = ON [default], 1 = OFF)
//   Config[0] bit 15: OVERWORLD ENC (0 = ON [default], 1 = OFF)
//   Config[1] bits 9..12 (flags bits 6..9), XOR 0xC:
//     COLOR THEME (0=DEFAULT, 1=BLUE, 2=PINK, 3=RED, 4=GREEN,
//                  5=PURPLE, 6=GOLD, 7=TEAL, 8=BLACK)
//   EventWork 0x5014: Season Override (0=Auto/RTC, 1..4=Spring..Winter)
//   EventWork 0x5015: Day Cycle Mode  (0=1h Fake RTC [default], 1=Real DS Clock)
//   EventWork 0x5016: Quick Throw Last Used Poké Ball itemId
//   EventWork 0x5017: Infinite Repel SELECT Menu Unlock (0=Hidden, 1=Unlocked via Wii)
//   EventWork 0x50BF: Per-pocket Bag Sort Preferences (3 bits x 5 pockets)
// ============================================================================

#define BB2_CFG0_UI_THEME_W2_BIT       (1u << 11)
#define BB2_CFG0_QUICK_SAVE_BIT        (1u << 13)
#define BB2_CFG0_BAG_AUTOSORT_OFF_BIT  (1u << 14)
#define BB2_CFG0_OW_ENC_OFF_BIT        (1u << 15)

#define BB2_WORK_SEASON_OVERRIDE       0x5014u
#define BB2_WORK_DAY_CYCLE             0x5015u
#define BB2_WORK_LAST_POKEBALL         0x5016u
#define BB2_WORK_INF_REPEL_UNLOCK      0x5017u
#define BB2_WORK_BAG_SORT_PREFS        0x50BFu

// ============================================================================
// Core ARM9 Addresses (Pokémon Black 2 USA / Boundless Black 2 v1.1.0)
// ============================================================================

#define B2_SAVEDATA_GLOBAL_PTR          (*(void**)0x0209A338u)

BW2_THUMB(B2_Snd_PlaySE, fn_void_u32);
BW2_THUMB(B2_SaveData_GetPlayerInfo, fn_ptr_ptr);
BW2_THUMB(B2_SaveData_GetConfig, fn_ptr_ptr);
BW2_THUMB(B2_GetTrainerGender, fn_u32_ptr);
BW2_THUMB(B2_Config_SetTextSpeed, fn_void_ptr_u32);
BW2_THUMB(B2_Config_SetSound, fn_void_ptr_u32);
BW2_THUMB(B2_Config_SetBattleScene, fn_void_ptr_u32);
BW2_THUMB(B2_Config_GetBattleStyle, fn_u32_ptr);
BW2_THUMB(B2_Config_SetBattleStyle, fn_void_ptr_u32);
BW2_THUMB(B2_Config_SetButtonMode, fn_void_ptr_u32);
BW2_THUMB(B2_SaveData_GetEventWork, fn_ptr_ptr);
BW2_THUMB(B2_SaveData_GetKeySystem, fn_ptr_ptr);
BW2_THUMB(B2_KeySystem_SetDifficulty, fn_void_ptr_u32);
BW2_THUMB(B2_KeySystem_GetDifficulty, fn_u32_ptr);

BW2_THUMB(B2_GameSys_GetGameData, fn_ptr_ptr);
BW2_THUMB(B2_GameData_GetPlayerState, fn_ptr_ptr);
BW2_THUMB(B2_GetGameDataPlayerInfo, fn_ptr_ptr);
BW2_THUMB(B2_GameData_GetSeason, fn_u32_u32);
BW2_THUMB(B2_PlayerState_GetWPos, fn_ptr_ptr);
BW2_THUMB(B2_GameData_StartSave, fn_void_ptr);
BW2_THUMB(B2_GameData_UpdateSave, fn_u32_ptr);

BW2_THUMB(B2_EventWork_CheckFlag, fn_u32_ptr_u32);
BW2_THUMB(B2_EventWork_GetWorkPtr, fn_u16ptr_ptr_u32);

BW2_THUMB(B2_PokePara_GetParam, fn_u32_ptr_2u32);
BW2_THUMB(B2_PokePara_SetParam, fn_void_ptr_2u32);
BW2_THUMB(B2_PokePara_IsShiny, fn_u32_ptr);
BW2_THUMB(B2_PML_UtilGetPkmLvExp, fn_u32_3u32);
BW2_THUMB(B2_PokePara_CalcStats, fn_void_ptr);
BW2_THUMB(B2_PokeParty_GetPkmCount, fn_u32_ptr);
BW2_THUMB(B2_PokeParty_GetPkm, fn_ptr_ptr_u32);

BW2_THUMB(B2_GFL_FontGetCharWidth, fn_u32_ptr_u16);
BW2_THUMB(B2_GFL_WordSetFormatStrbuf, fn_void_3ptr);
BW2_THUMB(B2_Field_CanOpenMenu, fn_u32_void);
BW2_THUMB(B2_CheckOverridenTrainerBattleBG, fn_u32_2u32);

typedef void*     (*fn_gfl_heap_alloc)(uint32_t, uint32_t, uint32_t, const char*, uint32_t);
BW2_THUMB(B2_GFL_HeapAllocate, fn_gfl_heap_alloc);
BW2_THUMB(B2_GFL_HeapFree, fn_void_ptr);
BW2_THUMB(B2_GCTX_HIDGetPressedKeys, fn_u32_void);
BW2_THUMB(B2_GCTX_HIDGetHeldKeys, fn_u32_void);
BW2_THUMB(B2_RTC_GetDate, fn_void_ptr);

BW2_THUMB(B2_GFL_BitmapFill, fn_void_ptr_u32);
BW2_THUMB(B2_GFL_BMPWIN_Delete, fn_void_ptr);
BW2_THUMB(B2_BmpWindow_GetSizeX, fn_u32_ptr);
BW2_THUMB(B2_BmpWindow_GetBitmap, fn_ptr_ptr);
BW2_THUMB(B2_GFL_StringBufCreate, fn_ptr_2u32);
BW2_THUMB(B2_GFL_StrBufFree, fn_void_ptr);
BW2_THUMB(B2_GFL_StringBufLoadString, fn_void_ptr_cptr);
BW2_THUMB(B2_GFL_StringBufGetStringPtr, fn_c16ptr_ptr);
BW2_THUMB(B2_GFL_MsgDataCreate, fn_ptr_4u32);
BW2_THUMB(B2_GFL_MsgDataDelete, fn_void_ptr);
BW2_THUMB(B2_GFL_MsgDataLoadStrbufNew, fn_ptr_ptr_u32);
BW2_THUMB(B2_ArcSys_ReadDataOffset, fn_void_ptr_4u32);

// ARM-mode NitroSDK cache maintenance (LSB = 0 for ARM interworking via BLX!)
#define B2_DC_FlushRange                ((fn_void_ptr_u32)0x0207B0ACu)
#define B2_IC_InvalidateRange           ((fn_void_ptr_u32)0x0207B0E8u)

// ============================================================================
// Boundless Black 2 v1.1.0 AL[4] & Collection r30.1 AL[6] Addresses
// ============================================================================

BW2_THUMB(B2_GetActiveLevelCap, fn_u32_void);
BW2_THUMB(B2_Collection_GetOptionFlags, fn_u32_void);
BW2_THUMB(B2_Collection_SetOptionFlags, fn_void_u32);
BW2_THUMB(B2_Collection_GetOptionStr, fn_u32_u32);

// Collection r30.1 Battle Info BSS (0x022364A8 = ViewCore*, 0x022364AC..0x02236648 = freed 0x19C B slot)
#define B2_COL_VIEW_CORE_PTR            ((void* volatile*)0x022364A8u)
#define B2_COL_BATTLE_INFO_BSS          0x022364ACu

// Relocated Overworld Encounters layout inside Autoload[7] (matching tools/nds/build_patch.py)
#define BB2_OW_AL6_BASE                 0x0223F980u
#define BB2_OW_BSS_BASE                 0x02240D80u
#define BB2_OW_BSS_SIZE                 0x00000D40u

// ============================================================================
// Shared Inline Helpers
// ============================================================================

static inline uint16_t* bb2_get_config_ptr(void) {
    void* sd = B2_SAVEDATA_GLOBAL_PTR;
    return sd ? (uint16_t*)B2_SaveData_GetConfig(sd) : (uint16_t*)0;
}

static inline uint32_t bb2_get_player_gender(void) {
    void* sd = B2_SAVEDATA_GLOBAL_PTR;
    if (!sd) return 0u;
    void* pi = B2_SaveData_GetPlayerInfo(sd);
    return pi ? (B2_GetTrainerGender(pi) & 1u) : 0u;
}

#endif // BW2_ADDRS_H
