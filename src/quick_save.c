#include "bw2_addrs.h"

// ============================================================================
// Feature: Quick Save (OV 12 EventSave_Update @ 0x0215C54E)
// Bypasses the slow save animation and writes the save file directly when
// QUICK SAVE (Config[0] bit 13) is enabled in Options.
// ============================================================================

typedef void (*fn_printq_print)(void*, void*, uint32_t, uint32_t, void*, void*);

#define B2_PrintQueue_Print             ((fn_printq_print)0x02021C55u)
#define B2_WordSet_CreateDefault        ((fn_ptr_u32)0x020241D5u)
#define B2_WordSet_Free                 ((fn_void_ptr)0x02024275u)
#define B2_WordSet_CopyPlayerName       ((fn_void_ptr_u32_ptr)0x020245A9u)
#define B2_BmpWindow_DrawFrame          ((fn_void_ptr_3u32)0x02024E81u)
#define B2_BmpWindow_Transfer1          ((fn_void_ptr)0x02048245u)
#define B2_BmpWindow_Transfer2          ((fn_void_ptr)0x0204826Du)
#define B2_BmpWindow_Transfer3          ((fn_void_ptr)0x020484D5u)

#define B2_OV12_EventSave_Update        ((fn_u32_2ptr)0x02163B39u)
#define B2_OV12_Report_PrintMessage     ((fn_void_ptr_u32)0x02163F39u)
#define B2_OV12_Report_UpdatePrintQueue ((fn_u32_ptr)0x02164111u)
#define B2_OV36_MsgBG_GetFont           ((fn_ptr_ptr)0x0218799Du)

#define REPORT_STATE_WAIT_PRINT     6u
#define REPORT_STATE_WAIT_MESSAGE   0x0Eu
#define REPORT_STATE_WAIT_KEY_TIMER 0x10u
#define REPORT_STATE_QUICK_SAVING   0x15u
#define REPORT_STATE_QUICK_PRINT    0x16u

static uint32_t is_quick_save_enabled(void) {
    uint16_t* cfg = bb2_get_config_ptr();
    if (!cfg) return 0u;
    return (cfg[0] & BB2_CFG0_QUICK_SAVE_BIT) ? 1u : 0u;
}

__attribute__((used))
uint32_t c_hook_event_save_update(uint8_t* work, uint32_t* state) {
    if (!is_quick_save_enabled()) {
        return B2_OV12_EventSave_Update(work, state);
    }

    uint32_t st = *state;
    if (st == REPORT_STATE_WAIT_PRINT) {
        if (B2_OV12_Report_UpdatePrintQueue(work) == 1u) {
            void* gd = B2_GameSys_GetGameData(*(void**)(work + 4u));
            B2_GameData_StartSave(gd);
            *state = REPORT_STATE_QUICK_SAVING;
        }
        return 2u;
    }

    if (st == REPORT_STATE_QUICK_SAVING) {
        void* gd = B2_GameSys_GetGameData(*(void**)(work + 4u));
        uint32_t result = 0u;
        for (uint32_t steps = 0u; steps < 64u; ++steps) {
            result = B2_GameData_UpdateSave(gd);
            if (result == 2u || result == 3u) {
                break;
            }
        }
        if (result == 2u) {
            uint8_t* report = *(uint8_t**)(work + 0x1Cu);
            uint32_t heapId = *(uint16_t*)(work + 0x10u);
            B2_Snd_PlaySE(0x558u);
            void* wordSet = B2_WordSet_CreateDefault(heapId);
            void* msgData = *(void**)(report + 4u);
            void* str = B2_GFL_MsgDataLoadStrbufNew(msgData, 5u);
            void* strBuf = *(void**)(report + 0x18u);
            B2_WordSet_CopyPlayerName(wordSet, 0u, B2_GetGameDataPlayerInfo(gd));
            B2_GFL_WordSetFormatStrbuf(wordSet, strBuf, str);
            B2_GFL_StrBufFree(str);
            B2_WordSet_Free(wordSet);

            void* win = *(void**)(report + 8u);
            void* bmp = B2_BmpWindow_GetBitmap(win);
            B2_GFL_BitmapFill(bmp, 15u);
            B2_BmpWindow_DrawFrame(win, 2u, 1u, 13u);
            void* printQueue = *(void**)(report + 0x14u);
            void* msgBg = *(void**)(work + 0x0Cu);
            void* font = B2_OV36_MsgBG_GetFont(msgBg);
            B2_PrintQueue_Print(printQueue, bmp, 0u, 0u, strBuf, font);
            *(uint32_t*)(report + 0x0Cu) = 1u;
            B2_BmpWindow_Transfer1(win);
            B2_BmpWindow_Transfer2(win);
            B2_BmpWindow_Transfer3(win);
            *state = REPORT_STATE_QUICK_PRINT;
        } else if (result == 3u) {
            B2_OV12_Report_PrintMessage(work, 7u);
            *state = REPORT_STATE_WAIT_MESSAGE;
        }
        return 2u;
    }

    if (st == REPORT_STATE_QUICK_PRINT) {
        if (B2_OV12_Report_UpdatePrintQueue(work) == 1u) {
            uint8_t* report = *(uint8_t**)(work + 0x1Cu);
            *(uint32_t*)(report + 0x4Cu) = 90u; // ~1 second or A/B
            *state = REPORT_STATE_WAIT_KEY_TIMER;
        }
        return 2u;
    }

    return B2_OV12_EventSave_Update(work, state);
}
