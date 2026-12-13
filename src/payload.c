#include <stdint.h>
#include "zone_bg_table.h"

// ============================================================================
// Verified Pokémon Black 2 (USA, Europe) / Boundless Black 2 v1.0.10 addresses
// (LSB = 1 for Thumb interworking via BLX)
// ============================================================================

// ARM9 functions
typedef uint32_t (*fn_u32_void)(void);
typedef uint32_t (*fn_u32_u32)(uint32_t);
typedef uint32_t (*fn_u32_u32_u32)(uint32_t, uint32_t);
typedef uint32_t (*fn_u32_3u32)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*fn_u32_ptr)(void*);
typedef uint32_t (*fn_u32_ptr_u32)(void*, uint32_t);
typedef void*    (*fn_ptr_ptr)(void*);
typedef void*    (*fn_ptr_ptr_u32)(void*, uint32_t);
typedef void*    (*fn_ptr_3ptr)(void*, void*, void*);
typedef void*    (*fn_ptr_evscript)(void*, uint32_t, void*, uint32_t);
typedef uint16_t* (*fn_u16ptr_ptr_u32)(void*, uint32_t);
typedef void     (*fn_void_u32)(uint32_t);
typedef void     (*fn_void_ptr)(void*);
typedef void     (*fn_void_ptr_u32)(void*, uint32_t);
typedef void     (*fn_void_3ptr)(void*, void*, void*);

#define B2_GCTX_HIDGetPressedKeys        ((fn_u32_void)0x0203DEFD)
#define B2_GCTX_HIDGetHeldKeys           ((fn_u32_void)0x0203DF21)
#define B2_Field_CanOpenMenu             ((fn_u32_void)0x02027ACD)
#define B2_GameSys_GetGameData           ((fn_ptr_ptr)0x02016AD9)
#define B2_GameData_GetParty             ((fn_ptr_ptr)0x02017365)
#define B2_PokeParty_GetPkmCount         ((fn_u32_ptr)0x0201FDF9)
#define B2_GameData_GetSeason            ((fn_u32_u32)0x020173AD)
#define B2_EventWork_GetWorkPtr          ((fn_u16ptr_ptr_u32)0x02019295)
#define B2_RTC_GetDate                   ((fn_void_ptr)0x0204424D)
#define B2_GameData_GetPlayerState       ((fn_ptr_ptr)0x020171F5)
#define B2_PlayerState_GetWPos           ((fn_ptr_ptr)0x0201751D)
#define B2_CheckOverridenTrainerBattleBG ((fn_u32_u32_u32)0x020307FD)
#define B2_GFL_MsgDataLoadStrbufNew      ((fn_ptr_ptr_u32)0x0204898D)
#define B2_GFL_WordSetFormatStrbuf       ((fn_void_3ptr)0x02024921)
#define B2_GFL_StrBufFree                ((fn_void_ptr)0x02048565)

// Field Overworld overlays (OV 12 & OV 33, always resident with OV 36)
#define B2_OV12_EventScriptCall_Create   ((fn_ptr_evscript)0x0215366D)
#define B2_OV33_FieldEventCheckArea      ((fn_ptr_3ptr)0x02176EC5)

// SaveData / Config / KeySystem / EXP / Cache / Sound ARM9 functions
#define B2_SAVEDATA_GLOBAL_PTR           (*(void**)0x0209A338)
#define B2_SaveData_GetKeySystem         ((fn_ptr_ptr)0x020104A5)
#define B2_KeySystem_GetDifficulty       ((fn_u32_ptr)0x02010529)
#define B2_Config_GetBattleStyle         ((fn_u32_ptr)0x02008A69)
#define B2_Config_SetTextSpeed           ((fn_void_ptr_u32)0x02008A1D)
#define B2_Config_SetSound               ((fn_void_ptr_u32)0x02008A39)
#define B2_Config_SetBattleScene         ((fn_void_ptr_u32)0x02008A55)
#define B2_Config_SetBattleStyle         ((fn_void_ptr_u32)0x02008A71)
#define B2_Config_SetButtonMode          ((fn_void_ptr_u32)0x02008AD1)
#define B2_PML_UtilGetPkmLvExp           ((fn_u32_3u32)0x0201D5B5)
#define B2_PML_MoveGetBasePower          ((fn_u32_u32)0x02021731)
#define B2_Snd_PlaySE                    ((fn_void_u32)0x02006255)
#define B2_OV140_ProcInitHelper          ((fn_u32_u32)0x0203CE0D)
#define B2_OV140_GetGameData             ((fn_ptr_ptr)0x02016AD9)
// ARM-mode NitroSDK cache maintenance (LSB = 0 for ARM interworking via BLX!)
#define B2_DC_FlushRange                 ((fn_void_ptr_u32)0x0207B0AC)
#define B2_IC_InvalidateRange            ((fn_void_ptr_u32)0x0207B0E8)

// Boundless Black 2 AL[4] & Collection AL[6] functions
#define B2_GetActiveLevelCap             ((fn_u32_void)0x02214861)
#define B2_Collection_GetOptionFlags     ((fn_u32_void)0x02232089)
#define B2_Collection_SetOptionFlags     ((fn_void_u32)0x022320AD)
#define B2_Nuzlocke_GetBattleStyle       ((fn_u32_ptr)0x02233AB1)

// Overlay 167 (Battle Main) functions
#define B2_OV167_GetPlayerClientID       ((fn_u32_u32)0x021B9175)
#define B2_OV167_IsMultiBattle           ((fn_u32_u32)0x0219BEED)
#define B2_OV167_BattleMon_GetLevel      ((fn_u32_ptr_u32)0x021BB1B5)

// Overlay 287 (Battle PokeList / Summary) functions
#define B2_OV287_InitPokeListSlot        ((fn_void_3ptr)0x021F9AE1)
#define B2_OV287_CheckCanSwitch          ((fn_u32_u32)0x021FA0E1)
#define B2_OV287_FormatSwitchError       ((fn_u32_u32)0x021FA159)

// ============================================================================
// Feature 1: Battle Scan
// Hold L1 (0x200) or R1 (0x100) when opening Pokémon/Summary in battle to
// inspect the enemy team (typing, true stats, full movesets, abilities, items).
// ============================================================================

__attribute__((used))
uint32_t c_hook_get_client_id(uint32_t orig_r0, uint8_t* param, uint32_t* btlClient, uint32_t mode) {
    uint32_t isScanning = 0;
    uint32_t clientID;

    if (mode == 0) {
        uint32_t keys = B2_GCTX_HIDGetHeldKeys();
        if (keys & 0x200u) { // L button held
            isScanning = 1;
            uint32_t mainMod = btlClient[0];
            uint32_t isMulti = B2_OV167_IsMultiBattle(mainMod);
            if (isMulti != 0 && *(*(uint32_t**)mainMod) != 0) {
                clientID = 3; // Second enemy trainer in Multi/Double battle
            } else {
                clientID = 1; // Primary enemy trainer / wild Pokémon
            }
        } else if (keys & 0x100u) { // R button held
            isScanning = 1;
            clientID = 1;
        } else {
            clientID = B2_OV167_GetPlayerClientID(orig_r0);
        }
    } else {
        clientID = B2_OV167_GetPlayerClientID(orig_r0);
    }

    // Store Battle Scan flag in unused BattlePokeListParam+0x3C
    *(uint32_t*)(param + 0x3C) = isScanning;
    return clientID;
}

__attribute__((used))
void c_hook_init_slot(void* work, void* pkm, uint8_t* slot) {
    // Run 100% of Boundless Black 2's InitPokeListSlot (preserves Gen 1-9 & custom move types)
    B2_OV287_InitPokeListSlot(work, pkm, slot);

    if (pkm != 0) {
        uint8_t* param = *(uint8_t**)work;
        if (*(uint32_t*)(param + 0x3C) != 0) {
            // Hide enemy EXP values cleanly
            *(uint32_t*)(slot + 0x1C) = 0;
            *(uint32_t*)(slot + 0x20) = 0;
            *(uint32_t*)(slot + 0x24) = 0;
        }
    }
}

__attribute__((used))
uint32_t c_hook_check_can_switch(void* work) {
    uint8_t* param = *(uint8_t**)work;
    if (*(uint32_t*)(param + 0x3C) != 0) {
        return 7; // Custom error code: scanning opponent's party
    }
    return B2_OV287_CheckCanSwitch((uint32_t)work);
}

__attribute__((used))
uint32_t c_hook_format_switch_error(uint8_t* work) {
    uint8_t* param = *(uint8_t**)work;
    if (*(uint32_t*)(param + 0x3C) != 0) {
        void* msgData = *(void**)(work + 0x1EA0);
        void* wordSet = *(void**)(work + 0x1EA4);
        void* dstBuf  = *(void**)(work + 0x1EA8);
        // Message 0x6C in a/0/0/2[2]: "That's not your Pokémon!"
        void* strBuf  = B2_GFL_MsgDataLoadStrbufNew(msgData, 0x6C);
        B2_GFL_WordSetFormatStrbuf(wordSet, dstBuf, strBuf);
        B2_GFL_StrBufFree(strBuf);
        return 0; // Do not allow switch
    }
    return B2_OV287_FormatSwitchError((uint32_t)work);
}

// ============================================================================
// Feature 2: 3D Animated Battle Backgrounds (Cascade White -> Boundless Black 2)
// Repurposes Collection Options bit 11 (formerly LEVEL CAP):
//   bit 11 == 0 (default): 3D BACKDROPS ON  (Cascade White 3D scenes)
//   bit 11 == 1:           3D BACKDROPS OFF (classic 2D BB2 backgrounds)
// All Cascade White bgIDs >= 21 are shifted by +1 to preserve BB2 bgID 21.
// Johto zones (zoneID >= 615) fall through untouched to BB2's native ZoneData.
// ============================================================================

__attribute__((used, aligned(4)))
const uint16_t OPT_STR_3D_TITLE[] = {
    '3','D',' ','B','A','C','K','D','R','O','P','S', 0xFFFFu
};

__attribute__((used, aligned(4)))
const uint16_t OPT_STR_3D_DESC[] = {
    'O','N',' ','u','s','e','s',' ','C','a','s','c','a','d','e',' ','W','h','i','t','e',' ','3','D',' ','s','c','e','n','e','s','.', 0xFFFEu,
    'O','F','F',' ','u','s','e','s',' ','c','l','a','s','s','i','c',' ','2','D',' ','b','a','c','k','g','r','o','u','n','d','s','.', 0xFFFFu
};

static inline uint32_t is_3d_backdrops_enabled(void) {
    return (B2_Collection_GetOptionFlags() & (1u << 11)) == 0u;
}

__attribute__((used))
uint32_t c_hook_save_btl_field_status(uint32_t gameData, uint32_t zoneID, uint8_t* btlFieldStatus) {
    uint32_t season = B2_GameData_GetSeason(gameData);

    if (!is_3d_backdrops_enabled()) {
        return season;
    }

    if (zoneID < 615u) {
        *(uint32_t*)btlFieldStatus = (uint32_t)ZONE_BG_TABLE[zoneID];

        // Special Unova sub-zone coordinate overrides (exact Cascade White bounds, bgID + 1)
        if (zoneID == 0x1BDu || zoneID == 0x1BEu || zoneID == 0x227u ||
            zoneID == 0x17Fu || zoneID == 0x149u) {
            void* pState = B2_GameData_GetPlayerState((void*)gameData);
            int32_t* wpos = (int32_t*)B2_PlayerState_GetWPos(pState);
            int32_t wx = wpos[0];
            int32_t wy = wpos[1];
            int32_t wz = wpos[2];

            if (zoneID == 0x1BEu) {
                if (wy <= 0) {
                    *(uint32_t*)btlFieldStatus = 0x18u + 1u;
                }
            } else if (zoneID == 0x1BDu) {
                if (wz < (0x96 << 14)) {
                    *(uint32_t*)btlFieldStatus = 0x1Au + 1u;
                }
            } else if (zoneID == 0x227u) {
                if (wy < 0 && (uint32_t)(wz + (int32_t)0xFDE08000u) <= (0xB0u << 13)) {
                    *(uint32_t*)btlFieldStatus = 0x32u + 1u;
                }
            } else if (zoneID == 0x149u) {
                if (wz <= 0x01AD8000) {
                    *(uint32_t*)btlFieldStatus = 0x3Fu + 1u;
                }
            } else { // zoneID == 0x17Fu
                if (wx > 0x01D97FFF && wz <= 0x01B58000) {
                    *(uint32_t*)btlFieldStatus = 0x41u + 1u;
                }
            }
        }
    }

    return season;
}

__attribute__((used))
uint32_t c_hook_set_trainer_local(uint32_t trClass, uint32_t bgID, uint8_t* btlFieldStatus, uint32_t trainerID) {
    uint32_t bg = B2_CheckOverridenTrainerBattleBG(trClass, bgID);
    *(uint32_t*)btlFieldStatus = bg;

    if (!is_3d_backdrops_enabled()) {
        return bg;
    }

    uint16_t zoneID = *(uint16_t*)(btlFieldStatus + 0x0A);

    switch (trainerID) {
        case 0x99u: // Cheren
            bg = 0x46u + 1u;
            break;
        case 0x9Cu: // Burgh
            bg = 0x20u + 1u;
            break;
        case 0x9Du: // Elesa (runway lighting override)
            bg = 0x2Au + 1u;
            *(uint16_t*)(btlFieldStatus + 0x0A) = 0x1C9u;
            *(uint16_t*)(btlFieldStatus + 0x0C) = 0x17u;
            break;
        case 0x9Eu: // Clay
            bg = 0x52u + 1u;
            break;
        case 0xABu: // Hugh 1
            bg = 0x1Eu + 1u;
            break;
        case 0xACu: // Hugh 2
            bg = 0x1Fu + 1u;
            break;
        case 0xD2u:
        case 0xD3u:
            *(uint32_t*)(btlFieldStatus + 0x04) = 6u; // Pedestal override
            break;
        case 0x15Au:
            if (zoneID == 0x60u) {
                bg = 0x4Au + 1u;
            }
            break;
        default:
            break;
    }

    return bg;
}

// ============================================================================
// Feature 3: Difficulty-Driven Edge EXP Level Caps, Forced Set & Options Cleanup
//   - Easy Mode (0):      Level caps OFF; normal Shift/Set option available.
//   - Normal Mode (1):    Edge EXP level caps ON; Shift/Set option available.
//   - Challenge Mode (2): Edge EXP level caps ON; forces Set battle style;
//                         hides the Battle Style (Shift/Set) row in Options.
//   - All Modes:          LEVEL CAP row removed (repurposed to 3D BACKDROPS).
// ============================================================================

static uint32_t get_difficulty_mode(void) {
    void* sd = B2_SAVEDATA_GLOBAL_PTR;
    if (!sd) return 1u;
    void* ks = B2_SaveData_GetKeySystem(sd);
    if (!ks) return 1u;
    return B2_KeySystem_GetDifficulty(ks);
}

__attribute__((used))
uint32_t c_hook_get_difficulty_level_cap(void) {
    if (get_difficulty_mode() == 0u) {
        return 0u; // Easy Mode: level caps disabled
    }
    uint32_t cap = B2_GetActiveLevelCap();
    // Layer 2a Redux EXP-calibrated Unova level caps (auto-detected cleanly from Redux a/0/2/1: Cut=65 BP & Rock Smash=60 BP).
    // Layer 1 Base (Cut=50, Rock Smash=40) retains vanilla BB2 caps [15,21,28,34,38,45,53,58,74] untouched!
    if (B2_PML_MoveGetBasePower(15u) == 65u && B2_PML_MoveGetBasePower(249u) == 60u) {
        switch (cap) {
            case 15u: return 13u; // Badge 1: Cheren
            case 21u: return 18u; // Badge 2: Roxie
            case 28u: return 24u; // Badge 3: Burgh
            case 34u: return 30u; // Badge 4: Elesa
            case 38u: return 35u; // Badge 5: Clay
            case 45u: return 41u; // Badge 6: Skyla
            case 53u: return 47u; // Badge 7: Drayden
            case 58u: return 52u; // Badge 8: Marlon
            case 74u: return 62u; // Unova League: E4 (60) & Iris (62)
            default:  break;      // Postgame / Johto (>=100 or 0) unchanged
        }
    }
    return cap;
}

__attribute__((used))
uint32_t c_hook_clamp_battle_exp_edge(uint8_t* btlMon, uint32_t paramId, uint32_t* expGainPtr) {
    uint32_t level = B2_OV167_BattleMon_GetLevel(btlMon, paramId);
    uint32_t cap = c_hook_get_difficulty_level_cap();
    if (cap == 0u) {
        return level;
    }
    if (level > cap || cap >= 100u) {
        return 100u;
    }
    uint16_t species = *(uint16_t*)(btlMon + 0x0C);
    uint8_t  form    = *(uint8_t*)(btlMon + 0x141);
    uint32_t edgeExp = B2_PML_UtilGetPkmLvExp(species, form, cap + 1u) - 1u;
    uint32_t curExp  = *(uint32_t*)(btlMon + 0x08);
    if (curExp >= edgeExp) {
        return 100u;
    }
    uint32_t maxGain = edgeExp - curExp;
    if (*expGainPtr > maxGain) {
        *expGainPtr = maxGain;
    }
    return level;
}

__attribute__((used))
uint32_t c_hook_clamp_exp_at_level_edge(uint32_t species, uint32_t form, uint32_t targetLevel, uint8_t* pkm) {
    uint32_t targetExp = B2_PML_UtilGetPkmLvExp(species, form, targetLevel);
    uint32_t cap = c_hook_get_difficulty_level_cap();
    if (cap == 0u) {
        return targetExp;
    }
    uint32_t edgeExp = (cap < 100u)
        ? (B2_PML_UtilGetPkmLvExp(species, form, cap + 1u) - 1u)
        : B2_PML_UtilGetPkmLvExp(species, form, 100u);
    uint32_t curExp = *(uint32_t*)(pkm + 0x08);
    uint32_t ceilExp = (curExp > edgeExp) ? curExp : edgeExp;
    return (targetExp > ceilExp) ? ceilExp : targetExp;
}

__attribute__((used))
uint32_t c_hook_dexnav_clamp_level(uint32_t level) {
    uint32_t cap = c_hook_get_difficulty_level_cap();
    if (cap != 0u && level >= cap) {
        level = (cap >= 2u) ? (cap - 1u) : 1u;
    }
    return level;
}

__attribute__((used))
uint32_t c_hook_get_battle_style(void* config) {
    if (get_difficulty_mode() == 2u) {
        return 1u; // Challenge Mode: force Set battle style
    }
    return B2_Config_GetBattleStyle(config);
}

__attribute__((used))
uint32_t c_hook_get_battle_style_nuz(void* config) {
    if (get_difficulty_mode() == 2u) {
        return 1u; // Challenge Mode: force Set battle style
    }
    return B2_Nuzlocke_GetBattleStyle(config);
}

// --- Challenge Mode: disable Battle Bag items in Trainer battles (Easy/Normal allow items; Wild allows Poké Balls) ---
__attribute__((used))
void c_hook_challenge_no_battle_items(void* client) {
    // Call original OV 167 helper (0x021B91B0) called from BattleClient_Create @ 0x021B17C6
    ((fn_void_ptr)0x021B91B1)(client);
    // Restrict strictly to human player clients (client->clientType @ +0x1AF == 0; AI clients == 1 stay untouched)
    if (get_difficulty_mode() == 2u && client != (void*)0 && *((uint8_t*)client + 0x1AF) == 0u) {
        void* main_mod = *(void**)client;
        // BattleMain_GetCompetitor(main_mod): 0=Wild, 1=Trainer, 2=Subway, 3=Comm
        if (main_mod != (void*)0 && ((fn_u32_ptr)0x0219BED5)(main_mod) == 1u) {
            *((uint8_t*)client + 0x1B2) = 1u; // Native client->noItemFlag = 1
        }
    }
}

// --- OV 140 Options Menu: hide Row 2 (Battle Style) cleanly in Challenge Mode ---

typedef struct __attribute__((packed)) {
    uint16_t descId;
    uint16_t count;
    uint8_t  btns[4];
} Ov140RowMeta;

typedef struct __attribute__((packed)) {
    uint32_t row;
    uint32_t val;
    uint32_t xText;
    uint32_t yText;
    uint16_t xBox;
    uint16_t yBox;
    uint16_t wBox;
    uint16_t hBox;
} Ov140Button;

typedef struct __attribute__((packed)) {
    uint16_t msgId;
    uint16_t pad;
    uint8_t  x;
    uint8_t  y;
    uint8_t  w;
    uint8_t  h;
} Ov140Window;

static void patch_hw(uint32_t addr, uint16_t expected, uint16_t replacement) {
    volatile uint16_t* p = (volatile uint16_t*)addr;
    if (*p == expected) {
        *p = replacement;
    }
}

static void ov140_hide_battle_style_row(void) {
    // 1. Shift row stripe palettes (0x0219eed8, 17 bytes)
    uint8_t* palettes = (uint8_t*)0x0219EED8;
    for (uint32_t i = 2u; i < 16u; ++i) {
        palettes[i] = palettes[i + 1u];
    }

    // 2. Shift row metadata (0x0219eeea, 17 x 8B) and decrement button indices >= 7 by 2
    Ov140RowMeta* rows = (Ov140RowMeta*)0x0219EEEA;
    for (uint32_t i = 2u; i < 16u; ++i) {
        rows[i] = rows[i + 1u];
        uint32_t cnt = rows[i].count;
        if (cnt > 4u) cnt = 4u;
        for (uint32_t k = 0u; k < cnt; ++k) {
            rows[i].btns[k] = (uint8_t)(rows[i].btns[k] - 2u);
        }
    }

    // 3. Shift button descriptors (0x0219ef74, 36 x 24B), decrementing row by 1 & y by 24px
    Ov140Button* btns = (Ov140Button*)0x0219EF74;
    for (uint32_t i = 5u; i < 34u; ++i) {
        btns[i] = btns[i + 2u];
        btns[i].row   -= 1u;
        btns[i].yText -= 24u;
        btns[i].yBox   = (uint16_t)(btns[i].yBox - 24u);
    }

    // 4. Shift window table (0x0219ebe4, 53 x 8B -> 50 entries: 34 buttons + 16 titles)
    Ov140Window* wins = (Ov140Window*)0x0219EBE4;
    for (uint32_t i = 5u; i < 34u; ++i) {
        wins[i] = wins[i + 2u];
        wins[i].y = (uint8_t)(wins[i].y - 3u);
    }
    wins[34] = wins[36];
    wins[35] = wins[37];
    for (uint32_t i = 36u; i < 50u; ++i) {
        wins[i] = wins[i + 3u];
        wins[i].y = (uint8_t)(wins[i].y - 3u);
    }

    // 5. Update 3-choice alignment bitmasks (Speed Level moved from buttons 23..25 -> 21..23)
    *(volatile uint32_t*)0x0219D8B0 = 0x00200001u;
    *(volatile uint32_t*)0x0219D8B4 = 0x00800004u;
    *(volatile uint32_t*)0x0219D8B8 = 0x00400002u;
    // Update Touch sound-preview state offset (&state[3] 0x2EF -> &state[2] 0x2EE)
    *(volatile uint32_t*)0x0219E93C = 0x000002EEu;

    // 6. Adjust row/button/window loop bounds & max scroll (17->16 rows, 36->34 btns, 53->50 wins)
    patch_hw(0x0219CF2Eu, 0x3698u, 0x3690u); // adds r6, #0x98 -> #0x90 (34 sprites)
    patch_hw(0x0219CF7Eu, 0x2B10u, 0x2B0Fu); // cmp r3, #0x10 -> #0x0f
    patch_hw(0x0219CFC8u, 0x2D35u, 0x2D32u); // cmp r5, #0x35 -> #0x32 (16 stripes)
    patch_hw(0x0219D02Au, 0x2F24u, 0x2F22u); // cmp r7, #0x24 -> #0x22 (34 btns)
    patch_hw(0x0219D032u, 0x3525u, 0x3515u); // adds r5, #0x25 -> #0x15 (&wins[34].x)
    patch_hw(0x0219D062u, 0x2E11u, 0x2E10u); // cmp r6, #0x11 -> #0x10 (16 rows)
    patch_hw(0x0219D0DAu, 0x2D24u, 0x2D22u); // cmp r5, #0x24 -> #0x22 (34 sprites)
    patch_hw(0x0219D76Cu, 0x2B19u, 0x2B17u); // cmp r3, #0x19 -> #0x17 (max 3-choice btn 23)
    patch_hw(0x0219D81Au, 0x2B35u, 0x2B32u); // cmp r3, #0x35 -> #0x32 (50 wins)
    patch_hw(0x0219D988u, 0x3390u, 0x3388u); // adds r3, #0x90 -> #0x88 (34 sprites)
    patch_hw(0x0219DABEu, 0x2324u, 0x2322u); // movs r3, #0x24 -> #0x22 (sentinel)
    patch_hw(0x0219DE2Eu, 0x2803u, 0x2802u); // cmp r0, #3 -> #2 (Sound row moved 3->2)
    patch_hw(0x0219DE4Cu, 0x2D10u, 0x2D0Fu); // cmp r5, #0x10 -> #0x0f
    patch_hw(0x0219E45Eu, 0x2124u, 0x2122u); // movs r1, #0x24 -> #0x22 (sentinel)
    patch_hw(0x0219E492u, 0x2B10u, 0x2B0Fu); // cmp r3, #0x10 -> #0x0f
    patch_hw(0x0219E4A6u, 0x2380u, 0x2374u); // movs r3, #0x80 -> #0x74 (max scroll 0xE8)
    patch_hw(0x0219E4C8u, 0x2B10u, 0x2B0Fu); // cmp r3, #0x10 -> #0x0f
    patch_hw(0x0219E560u, 0x2B12u, 0x2B11u); // cmp r3, #0x12 -> #0x11 (max cursor CANCEL=17)
    patch_hw(0x0219E566u, 0x2312u, 0x2311u); // movs r3, #0x12 -> #0x11
    patch_hw(0x0219E58Cu, 0x2312u, 0x2311u); // movs r3, #0x12 -> #0x11
    patch_hw(0x0219E5DAu, 0x2A12u, 0x2A11u); // cmp r2, #0x12 -> #0x11
    patch_hw(0x0219E616u, 0x2810u, 0x280Fu); // cmp r0, #0x10 -> #0x0f (touch row)
    patch_hw(0x0219E6CCu, 0x2E24u, 0x2E22u); // cmp r6, #0x24 -> #0x22 (touch btns)
    patch_hw(0x0219E6D4u, 0x2B10u, 0x2B0Fu); // cmp r3, #0x10 -> #0x0f
    patch_hw(0x0219E6EAu, 0x2B11u, 0x2B10u); // cmp r3, #0x11 -> #0x10 (CONFIRM=16)
    patch_hw(0x0219E6F0u, 0x2612u, 0x2611u); // movs r6, #0x12 -> #0x11 (CANCEL=17)
    patch_hw(0x0219E70Au, 0x2E10u, 0x2E0Fu); // cmp r6, #0x10 -> #0x0f
    patch_hw(0x0219E71Cu, 0x2E12u, 0x2E11u); // cmp r6, #0x12 -> #0x11
    patch_hw(0x0219E722u, 0x2311u, 0x2310u); // movs r3, #0x11 -> #0x10
    patch_hw(0x0219E728u, 0x2B12u, 0x2B11u); // cmp r3, #0x12 -> #0x11
    patch_hw(0x0219E72Cu, 0x2312u, 0x2311u); // movs r3, #0x12 -> #0x11
    patch_hw(0x0219E744u, 0x2B12u, 0x2B11u); // cmp r3, #0x12 -> #0x11
    patch_hw(0x0219E748u, 0x2312u, 0x2311u); // movs r3, #0x12 -> #0x11
    patch_hw(0x0219E758u, 0x2380u, 0x2374u); // movs r3, #0x80 -> #0x74 (drag scroll 0xE8)
    patch_hw(0x0219E920u, 0x2B11u, 0x2B10u); // cmp r3, #0x11 -> #0x10 (CONFIRM=16)
    patch_hw(0x0219E924u, 0x2B12u, 0x2B11u); // cmp r3, #0x12 -> #0x11 (CANCEL=17)
    patch_hw(0x0219E9F0u, 0x2211u, 0x2210u); // movs r2, #0x11 -> #0x10 (memcmp 16 B)

    B2_DC_FlushRange((void*)0x0219CE80, 0x2494u);
    B2_IC_InvalidateRange((void*)0x0219CE80, 0x2494u);
}

__attribute__((used))
uint32_t c_hook_ov140_proc_init(uint32_t arg0) {
    uint32_t res = B2_OV140_ProcInitHelper(arg0);
    if (get_difficulty_mode() == 2u) {
        ov140_hide_battle_style_row();
    }
    return res;
}

__attribute__((used))
void* c_hook_ov140_after_load(void* arg0, uint8_t* work) {
    if (get_difficulty_mode() == 2u) {
        uint8_t* s = work + 0x3B4;
        for (uint32_t i = 2u; i < 16u; ++i) {
            s[i] = s[i + 1u];
        }
        s[16] = 0u;
    }
    return B2_OV140_GetGameData(arg0);
}

__attribute__((used))
void c_hook_ov140_commit_vanilla(uint8_t* s) {
    void* cfg = *(void**)(s + 0x14);
    B2_Config_SetTextSpeed(cfg, s[0]);
    B2_Config_SetBattleScene(cfg, s[1]);
    if (get_difficulty_mode() == 2u) {
        B2_Config_SetBattleStyle(cfg, 1u); // Force Set in Challenge Mode
        B2_Config_SetSound(cfg, s[2]);
        B2_Config_SetButtonMode(cfg, s[3]);
    } else {
        B2_Config_SetBattleStyle(cfg, s[2]);
        B2_Config_SetSound(cfg, s[3]);
        B2_Config_SetButtonMode(cfg, s[4]);
    }
}

__attribute__((used))
void c_hook_ov140_save_options(uint32_t* procState, uint32_t unused, uint8_t* work) {
    (void)unused;
    uint8_t* s = work + 0x2EC;
    c_hook_ov140_commit_vanilla(s);

    uint8_t* ext = (get_difficulty_mode() == 2u) ? (s + 4) : (s + 5);
    uint32_t flags = 0u;
    if (ext[0]) flags |= (1u << 0);
    if (ext[1]) flags |= (1u << 1);
    if (ext[2]) flags |= (1u << 2);
    if (ext[3]) flags |= (1u << 3);
    if (ext[4]) flags |= (1u << 4);
    if (ext[5]) flags |= (1u << 5);
    flags |= ((uint32_t)(ext[6] & 3u) << 6);
    if (ext[7]) flags |= (1u << 8);
    if (ext[8]) flags |= (1u << 9);
    if (ext[9]) flags |= (1u << 10);
    if (ext[10] == 0u) flags |= (1u << 11); // 0 = ON (default), 1 = OFF
    if (ext[11]) flags |= (1u << 12);

    if (B2_Collection_GetOptionFlags() != flags) {
        B2_Collection_SetOptionFlags(flags);
    }
    B2_Snd_PlaySE(0x558u);
    procState[0] = 0x0219D18Du;
    procState[2] = 0u;
}

// ============================================================================
// Feature 4: SELECT Quick Menu (Portable PC, Change Season, Auto Run, Close)
// Hooks OV 36 @ 0x02181840 (end of FieldEventProvider_Grid_CheckForEvent).
// Pressing SELECT while standing idle with >= 1 party Pokémon launches common
// script 10091 (appended inside a/0/5/6[1244], right alongside PC script 10090).
// ============================================================================

__attribute__((used))
void* c_hook_portable_pc_check_select(void* field, void* gameSys, void* arg2, uint32_t moveState) {
    void* ev = B2_OV33_FieldEventCheckArea(field, gameSys, arg2);
    if (ev != 0) {
        return ev;
    }
    if ((B2_GCTX_HIDGetPressedKeys() & 0x0004u) == 0u) { // SELECT button
        return 0;
    }
    if (moveState != 0u && moveState != 3u) {
        return 0;
    }
    if (B2_Field_CanOpenMenu() == 0u) {
        return 0;
    }
    uint32_t* subscreen = *(uint32_t**)((uint8_t*)field + 0x24);
    if (subscreen != 0 && *subscreen == 6u) {
        return 0;
    }
    void* gd = B2_GameSys_GetGameData(gameSys);
    if (!gd) {
        return 0;
    }
    void* party = B2_GameData_GetParty(gd);
    if (!party || B2_PokeParty_GetPkmCount(party) == 0u) {
        return 0;
    }
    uint32_t heapID = *(uint16_t*)field;
    return B2_OV12_EventScriptCall_Create(gameSys, 10091u, 0, heapID);
}

// ============================================================================
// Feature 4b: Persistent Season Override (ARM9 @ 0x02034F6C, RTC_GetCurrentSeason)
// Reads BB2 persistent EventWork var 0x5014 (0=Auto/RTC, 1..4=Spring..Winter).
// ============================================================================

__attribute__((used))
uint32_t c_hook_rtc_get_season(void) {
    uint16_t* p = B2_EventWork_GetWorkPtr((void*)0, 0x5014u);
    if (p != (void*)0) {
        uint16_t v = *p;
        if (v >= 1u && v <= 4u) {
            return (uint32_t)(v - 1u);
        }
    }
    uint32_t date[4];
    B2_RTC_GetDate(date);
    return (date[1] - 1u) & 3u;
}

// ============================================================================
// Feature 6: Overworld Encounter Transient Actor (0xE000..0xEFFF) Save Exclusion
// ARM9 @ 0x0200FB70 (ActorSave_Save) & 0x0200FBB8 (ActorSave_Load).
// Prevents transient wild overworld Pokemon actors from persisting in save RAM.
// ============================================================================

typedef void     (*fn_actor_init)(void*);
typedef uint32_t (*fn_actor_iter_save)(void*, void**, uint32_t*);
typedef void     (*fn_actor_save_one)(void*, void*);
typedef void*    (*fn_actor_iter_load)(void*);
typedef void     (*fn_actor_load_one)(void*, void*, void*);

__attribute__((used))
void c_hook_actor_save_save(void* system, void* save) {
    ((fn_actor_init)0x0200FB5Du)(save);
    uint32_t index = 0u;
    void* actor = (void*)0;
    uint8_t* entry = (uint8_t*)save;
    while (((fn_actor_iter_save)0x0200FDD9u)(system, &actor, &index) == 1u) {
        uint32_t moveFlags = *(const uint32_t*)((const uint8_t*)actor + 4u);
        uint16_t modelId   = *(const uint16_t*)((const uint8_t*)actor + 10u);
        if ((moveFlags & 0x00100000u) == 0u && (modelId & 0xF000u) != 0xE000u) {
            ((fn_actor_save_one)0x0200FBE5u)(actor, entry);
            entry += 0x50u;
        }
    }
}

__attribute__((used))
void c_hook_actor_save_load(void* system, void* save) {
    uint8_t* entry = (uint8_t*)save;
    for (uint32_t i = 0u; i < 64u; i++, entry += 0x50u) {
        uint32_t flags   = *(const uint32_t*)(entry + 0u);
        uint16_t modelId = *(const uint16_t*)(entry + 16u);
        if ((flags & 1u) != 0u && (modelId & 0xF000u) != 0xE000u) {
            void* actor = ((fn_actor_iter_load)0x0200FE11u)(system);
            ((fn_actor_load_one)0x0200FC85u)(actor, entry, system);
        }
    }
    *(uint16_t*)((uint8_t*)system + 6u) = 64u;
}
