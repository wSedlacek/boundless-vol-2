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
typedef void*    (*fn_ptr_ptr)(void*);
typedef void*    (*fn_ptr_ptr_u32)(void*, uint32_t);
typedef void     (*fn_void_ptr)(void*);
typedef void     (*fn_void_3ptr)(void*, void*, void*);

#define B2_GCTX_HIDGetHeldKeys           ((fn_u32_void)0x0203DF21)
#define B2_GameData_GetSeason            ((fn_u32_u32)0x020173AD)
#define B2_GameData_GetPlayerState       ((fn_ptr_ptr)0x020171F5)
#define B2_PlayerState_GetWPos           ((fn_ptr_ptr)0x0201751D)
#define B2_CheckOverridenTrainerBattleBG ((fn_u32_u32_u32)0x020307FD)
#define B2_GFL_MsgDataLoadStrbufNew      ((fn_ptr_ptr_u32)0x0204898D)
#define B2_GFL_WordSetFormatStrbuf       ((fn_void_3ptr)0x02024921)
#define B2_GFL_StrBufFree                ((fn_void_ptr)0x02048565)

// Overlay 167 (Battle Main) functions
#define B2_OV167_GetPlayerClientID       ((fn_u32_u32)0x021B9175)
#define B2_OV167_IsMultiBattle           ((fn_u32_u32)0x0219BEED)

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
// All Cascade White bgIDs >= 21 are shifted by +1 to preserve BB2 bgID 21.
// Johto zones (zoneID >= 615) fall through untouched to BB2's native ZoneData.
// ============================================================================

__attribute__((used))
uint32_t c_hook_save_btl_field_status(uint32_t gameData, uint32_t zoneID, uint8_t* btlFieldStatus) {
    uint32_t season = B2_GameData_GetSeason(gameData);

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
