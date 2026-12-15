#include "bw2_addrs.h"

// ============================================================================
// Feature: Battle Scan (Ported from Cascade White 2 -> Boundless Black 2)
// Hold L (0x200) or R (0x100) when opening Pokémon/Summary in battle to
// inspect the enemy team (typing, true stats, full movesets, abilities, items).
// ============================================================================

#define B2_OV167_GetPlayerClientID  ((fn_u32_u32)0x021B9175u)
#define B2_OV167_IsMultiBattle      ((fn_u32_u32)0x0219BEEDu)

#define B2_OV287_InitPokeListSlot   ((fn_void_3ptr)0x021F9AE1u)
#define B2_OV287_CheckCanSwitch     ((fn_u32_u32)0x021FA0E1u)
#define B2_OV287_FormatSwitchError  ((fn_u32_u32)0x021FA159u)

__attribute__((used))
uint32_t c_hook_get_client_id(uint32_t orig_r0, uint8_t* param, uint32_t* btlClient, uint32_t mode) {
    uint32_t isScanning = 0u;
    uint32_t clientID;

    if (mode == 0u) {
        uint32_t keys = B2_GCTX_HIDGetHeldKeys();
        if (keys & 0x200u) { // L button held
            isScanning = 1u;
            uint32_t mainMod = btlClient[0];
            uint32_t isMulti = B2_OV167_IsMultiBattle(mainMod);
            if (isMulti != 0u && *(*(uint32_t**)mainMod) != 0u) {
                clientID = 3u; // Second enemy trainer in Multi/Double battle
            } else {
                clientID = 1u; // Primary enemy trainer / wild Pokémon
            }
        } else if (keys & 0x100u) { // R button held
            isScanning = 1u;
            clientID = 1u;
        } else {
            clientID = B2_OV167_GetPlayerClientID(orig_r0);
        }
    } else {
        clientID = B2_OV167_GetPlayerClientID(orig_r0);
    }

    // Store Battle Scan flag in unused BattlePokeListParam+0x3C
    *(uint32_t*)(param + 0x3Cu) = isScanning;
    return clientID;
}

__attribute__((used))
void c_hook_init_slot(void* work, void* pkm, uint8_t* slot) {
    // Run 100% of Boundless Black 2's InitPokeListSlot (preserves Gen 1-9 & custom move types)
    B2_OV287_InitPokeListSlot(work, pkm, slot);

    if (pkm != (void*)0) {
        uint8_t* param = *(uint8_t**)work;
        if (*(uint32_t*)(param + 0x3Cu) != 0u) {
            // Hide enemy EXP values cleanly
            *(uint32_t*)(slot + 0x1Cu) = 0u;
            *(uint32_t*)(slot + 0x20u) = 0u;
            *(uint32_t*)(slot + 0x24u) = 0u;
        }
    }
}

__attribute__((used))
uint32_t c_hook_check_can_switch(void* work) {
    uint8_t* param = *(uint8_t**)work;
    if (*(uint32_t*)(param + 0x3Cu) != 0u) {
        return 7u; // Custom error code: scanning opponent's party
    }
    return B2_OV287_CheckCanSwitch((uint32_t)work);
}

__attribute__((used))
uint32_t c_hook_format_switch_error(uint8_t* work) {
    uint8_t* param = *(uint8_t**)work;
    if (*(uint32_t*)(param + 0x3Cu) != 0u) {
        void* msgData = *(void**)(work + 0x1EA0u);
        void* wordSet = *(void**)(work + 0x1EA4u);
        void* dstBuf  = *(void**)(work + 0x1EA8u);
        // Message 0x6C in a/0/0/2[2]: "That's not your Pokémon!"
        void* strBuf  = B2_GFL_MsgDataLoadStrbufNew(msgData, 0x6Cu);
        B2_GFL_WordSetFormatStrbuf(wordSet, dstBuf, strBuf);
        B2_GFL_StrBufFree(strBuf);
        return 0u; // Do not allow switch
    }
    return B2_OV287_FormatSwitchError((uint32_t)work);
}
