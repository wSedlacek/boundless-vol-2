#include <stdint.h>

// ============================================================================
// Backported Field QoL & Visual Customization Suite (from 3DS port -> DS):
//   1. Persistent Touch-Only Quick Field Menu (QUICK MENU)
//   2. Quick Save (QUICK SAVE)
//   3. Runtime Black 2 / White 2 UI Theme Switch (UI THEME: BLACK 2 / WHITE 2)
//   4. Runtime 8-Color Accent Theme (COLOR THEME: Blue/Pink/Red/Green/Purple/Gold/Teal/Black)
// ============================================================================

typedef uint32_t (*fn_u32_void)(void);
typedef uint32_t (*fn_u32_u32)(uint32_t);
typedef uint32_t (*fn_u32_ptr)(void*);
typedef uint32_t (*fn_u32_ptr_u32)(void*, uint32_t);
typedef uint32_t (*fn_u32_2ptr)(void*, void*);
typedef uint32_t (*fn_u32_3ptr)(void*, void*, void*);
typedef void*    (*fn_ptr_u32)(uint32_t);
typedef void*    (*fn_ptr_ptr)(void*);
typedef void     (*fn_void_u32_u32)(uint32_t, uint32_t);
typedef void     (*fn_void_clact_setup)(void*, uint32_t, void*, uint32_t, uint32_t, uint32_t, uint32_t);
typedef void*    (*fn_ptr_ptr_u32)(void*, uint32_t);
typedef void*    (*fn_ptr_2ptr_u32)(void*, void*, uint32_t);
typedef void*    (*fn_ptr_u32_u32_u32_u32)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void*    (*fn_ptr_ptr_u32_u32_u32)(void*, uint32_t, uint32_t, uint32_t);
typedef void*    (*fn_ptr_u32_u32_ptr_u32)(uint32_t, uint32_t, void*, uint32_t);
typedef void*    (*fn_ptr_ptr_u32_ptr_u32)(void*, uint32_t, void*, uint32_t);
typedef void*    (*fn_ptr_2ptr)(void*, void*);
typedef void     (*fn_void_u32)(uint32_t);
typedef void     (*fn_void_ptr)(void*);
typedef void     (*fn_void_2ptr)(void*, void*);
typedef void     (*fn_void_ptr_u32)(void*, uint32_t);
typedef void     (*fn_void_ptr_2u32)(void*, uint32_t, uint32_t);
typedef void     (*fn_void_ptr_3u32)(void*, uint32_t, uint32_t, uint32_t);
typedef void     (*fn_void_ptr_4u32)(void*, uint32_t, uint32_t, uint32_t, uint32_t);
typedef void     (*fn_void_6u32)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
typedef void     (*fn_void_ptr_u32_ptr)(void*, uint32_t, void*);
typedef void     (*fn_void_3ptr)(void*, void*, void*);
typedef void     (*fn_printq_print)(void*, void*, uint32_t, uint32_t, void*, void*);
typedef void     (*fn_printq_print_color)(void*, void*, uint32_t, uint32_t, void*, void*, uint32_t);

// ARM9 addresses
#define B2_SAVEDATA_GLOBAL_PTR             (*(void**)0x0209A338u)
#define B2_SaveData_GetConfig              ((fn_ptr_ptr)0x02008DDDu)
#define B2_SaveData_GetPlayerInfo          ((fn_ptr_ptr)0x02008DD1u)
#define B2_GetTrainerGender                ((fn_u32_ptr)0x02008BF1u)
#define B2_Snd_PlaySE                      ((fn_void_u32)0x02006255u)
#define B2_GameSys_GetGameData             ((fn_ptr_ptr)0x02016AD9u)
#define B2_GameEvent_GetData               ((fn_ptr_ptr)0x02016EDDu)
#define B2_GameEvent_Replace               ((fn_void_2ptr)0x02016D51u)
#define B2_GetGameDataPlayerInfo           ((fn_ptr_ptr)0x0201736Du)
#define B2_GameData_SetLastSubscreen       ((fn_void_ptr_u32)0x020173E1u)
#define B2_GameData_StartSave              ((fn_void_ptr)0x0201782Du)
#define B2_GameData_UpdateSave             ((fn_u32_ptr)0x02017851u)
#define B2_PrintQueue_Print                ((fn_printq_print)0x02021C55u)
#define B2_PrintQueue_PrintColor           ((fn_printq_print_color)0x02021C7Du)
#define B2_WordSet_CreateDefault           ((fn_ptr_u32)0x020241D5u)
#define B2_WordSet_Free                    ((fn_void_ptr)0x02024275u)
#define B2_WordSet_CopyPlayerName          ((fn_void_ptr_u32_ptr)0x020245A9u)
#define B2_WordSet_FormatStrBuf            ((fn_void_3ptr)0x02024921u)
#define B2_BmpWindow_DrawFrame             ((fn_void_ptr_3u32)0x02024E81u)
#define B2_GFL_WipeIsFinished              ((fn_u32_void)0x02027ACDu)
#define B2_GFL_HeapFree                    ((fn_void_ptr)0x0203A24Du)
#define B2_GFL_BGSetScriptPalNum           ((fn_void_6u32)0x0204566Du)
#define B2_GFL_BGQueueScriptLoad           ((fn_void_u32)0x02045B7Du)
#define B2_GFL_BitmapFill                  ((fn_void_ptr_u32)0x0204713Du)
#define B2_BmpWindow_Transfer1             ((fn_void_ptr)0x02048245u)
#define B2_BmpWindow_Transfer2             ((fn_void_ptr)0x0204826Du)
#define B2_BmpWindow_Transfer3             ((fn_void_ptr)0x020484D5u)
#define B2_BmpWindow_GetBitmap             ((fn_ptr_ptr)0x020484F5u)
#define B2_GFL_StrBufFree                  ((fn_void_ptr)0x02048565u)
#define B2_GFL_MsgDataLoadStrBufNew        ((fn_ptr_ptr_u32)0x0204898Du)
#define B2_GFL_G3DManagerNewScene          ((fn_u32_2ptr)0x02049E01u)
#define B2_GFL_BGLoadNCLRDefault           ((fn_void_6u32)0x0204B0B9u)
#define B2_GFL_G2DIOReadFileById           ((fn_ptr_u32_u32_u32_u32)0x0204B4E5u)
#define B2_GFL_G2DIOReadFileByArc          ((fn_ptr_ptr_u32_u32_u32)0x0204B601u)
#define B2_CLACT_SetVisible                ((fn_void_ptr_u32)0x0204C125u)
#define B2_CLACT_SetAnmSeq                 ((fn_void_ptr_u32)0x0204C4B9u)
#define B2_CLACT_LoadPlttDataFromArc       ((fn_ptr_ptr_u32_u32_u32)0x02215AB5u)
#define B2_CLACT_ResSetupPlttRange         ((fn_void_clact_setup)0x0204D9F5u)
#define B2_BB2_InitArcHandle               ((fn_void_ptr_u32)0x02215A51u)
#define B2_DC_FlushRange                   ((fn_void_ptr_u32)0x0207B0ACu)

// OV 12 / OV 36 functions
#define B2_OV12_EventFieldMenu_Create      ((fn_ptr_2ptr_u32)0x0215A7A5u)
#define B2_OV12_EventFieldMenu_Callback    ((fn_u32_3ptr)0x0215A875u)
#define B2_OV12_EventSave_Update           ((fn_u32_2ptr)0x02163B39u)
#define B2_OV12_Report_PrintMessage        ((fn_void_ptr_u32)0x02163F39u)
#define B2_OV12_Report_UpdatePrintQueue    ((fn_u32_ptr)0x02164111u)
#define B2_OV12_DisableAllActorsMovement   ((fn_void_ptr)0x0216740Du)
#define B2_OV12_EnableAllActorsMovement    ((fn_void_ptr)0x02167451u)

#define B2_OV36_Field_GetActorSystem       ((fn_ptr_ptr)0x021804B9u)
#define B2_OV36_Field_GetGameSystem        ((fn_ptr_ptr)0x021804BDu)
#define B2_OV36_Field_GetHeapID            ((fn_u32_ptr)0x021804C1u)
#define B2_OV36_Field_GetSubscreen         ((fn_ptr_ptr)0x02180509u)
#define B2_OV36_MsgBG_GetFont              ((fn_ptr_ptr)0x0218799Du)
#define B2_OV36_EventFieldMenuReturn_Create ((fn_ptr_2ptr_u32)0x0218B12Du)
#define B2_OV36_FieldSubscreen_CheckEvents ((fn_ptr_ptr_u32)0x02198379u)
#define B2_OV36_FieldSubscreen_IsReady     ((fn_u32_ptr)0x0219839Du)
#define B2_OV36_FieldSubscreen_GetIDForChg ((fn_u32_ptr_u32)0x02198411u)
#define B2_OV36_FieldSubscreen_GetScreenID ((fn_u32_ptr)0x021984CDu)
#define B2_OV36_FieldSubscreen_ResetReturn ((fn_void_ptr)0x021984E5u)
#define B2_OV36_FieldSubscreen_LoadBackdrop ((fn_void_ptr_u32)0x02198885u)
#define B2_OV36_FieldMenu_Free             ((fn_void_ptr)0x0219FB69u)
#define B2_OV36_FieldMenu_Update           ((fn_void_ptr)0x0219FC61u)
#define B2_OV36_FieldMenu_UpdateKeys       ((fn_void_ptr)0x021A05B9u)
#define B2_OV36_FieldMenu_UpdateTouch      ((fn_void_ptr)0x021A06C9u)
#define B2_OV36_FieldMenu_SelectOrCancel   ((fn_void_ptr_u32)0x021A0771u)

// ============================================================================
// Persistent Config Bits (SaveData -> Config[0..1], zero save-format breakage)
//   Config[0] bit 11: UI THEME      (0 = BLACK 2, 1 = WHITE 2)
//   Config[0] bit 12: QUICK MENU    (0 = OFF, 1 = ON)
//   Config[0] bit 13: QUICK SAVE    (0 = OFF, 1 = ON)
//   Config[0] bit 14: BAG AUTO-SORT (0 = ON [default], 1 = OFF)
//   Config[1] bits 9..12 (flags bits 6..9), XOR 0xC:
//     COLOR THEME (0 = DEFAULT [gender], 1=BLUE, 2=PINK, 3=RED, 4=GREEN,
//                  5=PURPLE, 6=GOLD, 7=TEAL, 8=BLACK)
// ============================================================================

#define BB2_CFG0_UI_THEME_W2_BIT           (1u << 11)
#define BB2_CFG0_QUICK_MENU_BIT            (1u << 12)
#define BB2_CFG0_QUICK_SAVE_BIT            (1u << 13)
#define BB2_CFG0_BAG_AUTOSORT_OFF_BIT      (1u << 14)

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

static uint16_t* get_config_ptr(void) {
    void* sd = B2_SAVEDATA_GLOBAL_PTR;
    if (!sd) return (uint16_t*)0;
    return (uint16_t*)B2_SaveData_GetConfig(sd);
}

uint32_t bb2_is_ui_theme_white2(void) {
    uint16_t* cfg = get_config_ptr();
    if (!cfg) return 0u;
    return (cfg[0] & BB2_CFG0_UI_THEME_W2_BIT) ? 1u : 0u;
}

void bb2_set_ui_theme_white2(uint32_t white2) {
    uint16_t* cfg = get_config_ptr();
    if (!cfg) return;
    if (white2) cfg[0] = (uint16_t)(cfg[0] | BB2_CFG0_UI_THEME_W2_BIT);
    else        cfg[0] = (uint16_t)(cfg[0] & (uint16_t)~BB2_CFG0_UI_THEME_W2_BIT);
}

uint32_t bb2_is_quick_menu_enabled(void) {
    uint16_t* cfg = get_config_ptr();
    if (!cfg) return 0u;
    return (cfg[0] & BB2_CFG0_QUICK_MENU_BIT) ? 1u : 0u;
}

void bb2_set_quick_menu_enabled(uint32_t enabled) {
    uint16_t* cfg = get_config_ptr();
    if (!cfg) return;
    if (enabled) cfg[0] = (uint16_t)(cfg[0] | BB2_CFG0_QUICK_MENU_BIT);
    else         cfg[0] = (uint16_t)(cfg[0] & (uint16_t)~BB2_CFG0_QUICK_MENU_BIT);
}

uint32_t bb2_is_quick_save_enabled(void) {
    uint16_t* cfg = get_config_ptr();
    if (!cfg) return 0u;
    return (cfg[0] & BB2_CFG0_QUICK_SAVE_BIT) ? 1u : 0u;
}

void bb2_set_quick_save_enabled(uint32_t enabled) {
    uint16_t* cfg = get_config_ptr();
    if (!cfg) return;
    if (enabled) cfg[0] = (uint16_t)(cfg[0] | BB2_CFG0_QUICK_SAVE_BIT);
    else         cfg[0] = (uint16_t)(cfg[0] & (uint16_t)~BB2_CFG0_QUICK_SAVE_BIT);
}

uint32_t bb2_is_bag_autosort_enabled(void) {
    uint16_t* cfg = get_config_ptr();
    if (!cfg) return 1u;
    return (cfg[0] & BB2_CFG0_BAG_AUTOSORT_OFF_BIT) ? 0u : 1u;
}

void bb2_set_bag_autosort_enabled(uint32_t enabled) {
    uint16_t* cfg = get_config_ptr();
    if (!cfg) return;
    if (enabled) cfg[0] = (uint16_t)(cfg[0] & (uint16_t)~BB2_CFG0_BAG_AUTOSORT_OFF_BIT);
    else         cfg[0] = (uint16_t)(cfg[0] | BB2_CFG0_BAG_AUTOSORT_OFF_BIT);
}

uint32_t bb2_get_color_theme_raw(void) {
    uint16_t* cfg = get_config_ptr();
    if (!cfg) return ACCENT_DEFAULT;
    uint16_t raw = cfg[1];
    if ((raw & 7u) != 1u) {
        return ACCENT_DEFAULT;
    }
    uint32_t val = (((uint32_t)raw >> 9) & 0xFu) ^ 0xCu;
    return (val < (uint32_t)ACCENT_COUNT) ? val : (uint32_t)ACCENT_DEFAULT;
}

uint32_t bb2_get_player_gender(void) {
    void* sd = B2_SAVEDATA_GLOBAL_PTR;
    if (!sd) return 0u;
    void* pi = B2_SaveData_GetPlayerInfo(sd);
    if (!pi) return 0u;
    return B2_GetTrainerGender(pi) & 1u;
}

uint32_t bb2_get_color_theme_resolved(uint32_t playerGender) {
    uint32_t v = bb2_get_color_theme_raw();
    if (v <= (uint32_t)ACCENT_DEFAULT || v >= (uint32_t)ACCENT_COUNT) {
        return (playerGender & 1u) ? (uint32_t)ACCENT_PINK : (uint32_t)ACCENT_BLUE;
    }
    return v;
}

uint32_t bb2_get_color_theme_base_gender(uint32_t playerGender) {
    return (bb2_get_color_theme_resolved(playerGender) == (uint32_t)ACCENT_PINK) ? 1u : 0u;
}

// ============================================================================
// Feature 9: Quick Save (OV 12 EventSave_Update)
// ============================================================================

#define REPORT_STATE_WAIT_PRINT     6u
#define REPORT_STATE_WAIT_MESSAGE   0x0Eu
#define REPORT_STATE_WAIT_KEY_TIMER 0x10u
#define REPORT_STATE_QUICK_SAVING   0x15u
#define REPORT_STATE_QUICK_PRINT    0x16u

__attribute__((used))
uint32_t c_hook_event_save_update(uint8_t* work, uint32_t* state) {
    if (!bb2_is_quick_save_enabled()) {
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
            void* str = B2_GFL_MsgDataLoadStrBufNew(msgData, 5u);
            void* strBuf = *(void**)(report + 0x18u);
            B2_WordSet_CopyPlayerName(wordSet, 0u, B2_GetGameDataPlayerInfo(gd));
            B2_WordSet_FormatStrBuf(wordSet, strBuf, str);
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
            *(uint32_t*)(report + 0x4Cu) = 90u; // 150 - 60: ~1 second or A/B
            *state = REPORT_STATE_WAIT_KEY_TIMER;
        }
        return 2u;
    }

    return B2_OV12_EventSave_Update(work, state);
}

// ============================================================================
// Feature 10: Persistent Touch-Only Quick Field Menu (QUICK MENU)
// ============================================================================

#define QUICK_MENU_DARK_AFTER_FRAMES 4u
#define FIELD_SUBSCREEN_DEFAULT      0u
#define FIELD_SUBSCREEN_FIELD_MENU   1u
#define FIELD_SUBSCREEN_ENTRALINK    4u
#define FIELD_SUBSCREEN_STANDBY_2    5u
#define FIELD_SUBSCREEN_FUNFEST      10u
#define FIELD_MENU_RESULT_SELECTED   3u
#define FIELD_MENU_RESULT_CANCELLED  4u
#define FIELD_MENU_STATE_INPUT       3u
#define FIELD_MENU_STATE_DONE        10u
#define FIELD_MENU_EV_STATE_SELECTED 2u
#define FIELD_MENU_EV_STATE_APP_RES  6u
#define FIELD_MENU_EV_STATE_QEND     10u

static uint32_t s_quick_event_frames = 0u;
static uint8_t  s_quick_dark = 0u;
static uint8_t  s_quick_active = 0u;
static uint8_t  s_quick_wanted = 0u;
static void*    s_quick_menu_ptr = (void*)0;
static void*    s_quick_event_work = (void*)0;

static void ds_gxs_set_master_brightness(int32_t b) {
    volatile uint16_t* reg = (volatile uint16_t*)0x0400106Cu;
    if (b == 0) {
        *reg = 0u;
    } else if (b > 0) {
        *reg = (uint16_t)((1u << 14) | ((uint32_t)b & 0x1Fu));
    } else {
        *reg = (uint16_t)((2u << 14) | ((uint32_t)(-b) & 0x1Fu));
    }
}

static uint32_t quick_menu_wanted(void) {
    return (s_quick_wanted && bb2_is_quick_menu_enabled()) ? 1u : 0u;
}

static void quick_menu_reset(void) {
    s_quick_event_frames = 0u;
    s_quick_dark = 0u;
    s_quick_active = 0u;
}

static void* quick_menu_get_field_menu(uint8_t* subscreen) {
    if (subscreen && *(uint32_t*)(subscreen + 0u) == FIELD_SUBSCREEN_FIELD_MENU) {
        return *(void**)(subscreen + 0x20u);
    }
    return (void*)0;
}

static void quick_menu_resume(uint8_t* menu) {
    if (menu && menu == (uint8_t*)s_quick_menu_ptr && *(uint32_t*)(menu + 0x0Cu) == FIELD_MENU_STATE_DONE) {
        *(uint32_t*)(menu + 0x28u) = 0u; // cancel = FALSE
        *(uint32_t*)(menu + 0x2Cu) = 0u; // keyMode = FALSE
        void* cursor = *(void**)(menu + 0x128u);
        if (cursor) {
            B2_CLACT_SetAnmSeq(cursor, 0u);
            B2_CLACT_SetVisible(cursor, 0u);
        }
        *(uint32_t*)(menu + 0x0Cu) = FIELD_MENU_STATE_INPUT;
    }
}

static void* quick_menu_create_event(void* gsys, void* field, uint32_t heapId) {
    void* ev = B2_OV12_EventFieldMenu_Create(gsys, field, heapId);
    if (ev) {
        uint8_t* work = (uint8_t*)B2_GameEvent_GetData(ev);
        s_quick_event_work = work;
        *(uint32_t*)(work + 0x14u) = FIELD_MENU_EV_STATE_SELECTED;
        B2_OV12_DisableAllActorsMovement(B2_OV36_Field_GetActorSystem(field));
    }
    return ev;
}

__attribute__((used))
void c_hook_qm_load_zone_set_subscreen(void* gameData, uint32_t subscreenId) {
    if (quick_menu_wanted()) {
        subscreenId = FIELD_SUBSCREEN_FIELD_MENU;
    }
    B2_GameData_SetLastSubscreen(gameData, subscreenId);
}

__attribute__((used))
void* c_hook_qm_on_x(void* gsys, void* field, uint32_t heapId, uint32_t* menuOpenedOut) {
    if (!bb2_is_quick_menu_enabled()) {
        return B2_OV12_EventFieldMenu_Create(gsys, field, heapId);
    }
    uint8_t* sub = (uint8_t*)B2_OV36_Field_GetSubscreen(field);
    uint32_t screen = B2_OV36_FieldSubscreen_GetScreenID(sub);
    if (screen == FIELD_SUBSCREEN_FIELD_MENU) {
        uint8_t* menu = (uint8_t*)quick_menu_get_field_menu(sub);
        if (menu && menu == (uint8_t*)s_quick_menu_ptr) {
            if (B2_OV36_FieldSubscreen_IsReady(sub)) {
                if (*(uint32_t*)(menu + 0x0Cu) == FIELD_MENU_STATE_INPUT) {
                    B2_OV36_FieldMenu_SelectOrCancel(menu, 1u);
                }
                s_quick_wanted = 0u;
            }
            if (menuOpenedOut) *menuOpenedOut = 0u;
            return (void*)0;
        }
        return B2_OV12_EventFieldMenu_Create(gsys, field, heapId);
    }
    if (screen == FIELD_SUBSCREEN_DEFAULT || screen == FIELD_SUBSCREEN_STANDBY_2 ||
        screen == FIELD_SUBSCREEN_ENTRALINK || screen == FIELD_SUBSCREEN_FUNFEST) {
        if (menuOpenedOut) *menuOpenedOut = 0u;
        if (B2_OV36_FieldSubscreen_IsReady(sub)) {
            s_quick_wanted = 1u;
            return B2_OV36_EventFieldMenuReturn_Create(gsys, field, FIELD_SUBSCREEN_FIELD_MENU);
        }
        return (void*)0;
    }
    return B2_OV12_EventFieldMenu_Create(gsys, field, heapId);
}

__attribute__((used))
void* c_hook_qm_check_subscreen(uint8_t* sub, uint32_t enabled, void* gsys, void* field) {
    if (enabled && sub) {
        if (quick_menu_wanted() && B2_OV36_FieldSubscreen_IsReady(sub)) {
            uint32_t screen = B2_OV36_FieldSubscreen_GetScreenID(sub);
            if (screen == FIELD_SUBSCREEN_DEFAULT || screen == FIELD_SUBSCREEN_STANDBY_2) {
                return B2_OV36_EventFieldMenuReturn_Create(gsys, field, FIELD_SUBSCREEN_FIELD_MENU);
            }
        }
        void* menu = quick_menu_get_field_menu(sub);
        if (menu && menu == s_quick_menu_ptr) {
            uint32_t retId = *(uint32_t*)(sub + 0x10u);
            if (retId == FIELD_MENU_RESULT_SELECTED) {
                B2_OV36_FieldSubscreen_ResetReturn(sub);
                return quick_menu_create_event(gsys, field, B2_OV36_Field_GetHeapID(field));
            }
            if (retId == FIELD_MENU_RESULT_CANCELLED) {
                B2_OV36_FieldSubscreen_ResetReturn(sub);
                s_quick_wanted = 0u;
                uint32_t target = B2_OV36_FieldSubscreen_GetIDForChg(sub, FIELD_SUBSCREEN_DEFAULT);
                return B2_OV36_EventFieldMenuReturn_Create(gsys, field, target);
            }
        }
    }
    return B2_OV36_FieldSubscreen_CheckEvents(sub, enabled);
}

__attribute__((used))
void c_hook_qm_menu_created(uint32_t arg0, uint32_t arg1, uint8_t* menu) {
    // Replaces GFL_NetSetIconScreen(0, tmpHeapId) at tail of FieldMenu_Create
    ((fn_void_u32_u32)0x02042BA9u)(arg0, arg1);
    quick_menu_reset();
    uint8_t menuType = *(menu + 0x21u);
    if (bb2_is_quick_menu_enabled() && menuType != 1u) {
        s_quick_menu_ptr = menu;
        *(uint32_t*)(menu + 0x2Cu) = 0u; // keyMode = FALSE
        *(uint32_t*)(menu + 0x24u) = 0u; // cursorDirty = FALSE
        void* cursor = *(void**)(menu + 0x128u);
        if (cursor) {
            B2_CLACT_SetVisible(cursor, 0u);
        }
    } else {
        s_quick_menu_ptr = (void*)0;
    }
}

__attribute__((used))
void c_hook_qm_menu_free(void* menu) {
    if (menu == s_quick_menu_ptr) {
        s_quick_menu_ptr = (void*)0;
    }
    quick_menu_reset();
    B2_OV36_FieldMenu_Free(menu);
}

__attribute__((used))
void c_hook_qm_menu_update(void* menu, uint32_t active) {
    if (menu && menu == s_quick_menu_ptr) {
        s_quick_active = active ? 1u : 0u;
        if (bb2_is_quick_menu_enabled()) {
            if (active) {
                s_quick_event_frames = 0u;
                if (s_quick_dark && B2_GFL_WipeIsFinished()) {
                    ds_gxs_set_master_brightness(0);
                    s_quick_dark = 0u;
                }
            } else {
                if (s_quick_event_frames < QUICK_MENU_DARK_AFTER_FRAMES) {
                    s_quick_event_frames++;
                } else if (!s_quick_dark && B2_GFL_WipeIsFinished()) {
                    ds_gxs_set_master_brightness(-16);
                    s_quick_dark = 1u;
                }
            }
        }
    }
    B2_OV36_FieldMenu_Update(menu);
}

__attribute__((used))
void c_hook_qm_load_backdrop(void* subscreen, uint32_t tmpHeapId, void* menu) {
    if (menu && menu == s_quick_menu_ptr) {
        return; // Quick Menu leaves upper screen to the overworld
    }
    B2_OV36_FieldSubscreen_LoadBackdrop(subscreen, tmpHeapId);
}

__attribute__((used))
void c_hook_qm_update_keys(void* menu) {
    if (menu && menu == s_quick_menu_ptr) {
        return; // D-Pad / buttons belong to the player in Quick Menu
    }
    B2_OV36_FieldMenu_UpdateKeys(menu);
}

__attribute__((used))
void c_hook_qm_update_touch(void* menu) {
    if (menu && menu == s_quick_menu_ptr && !s_quick_active) {
        return; // Ignore touch while another field event is running
    }
    B2_OV36_FieldMenu_UpdateTouch(menu);
}

__attribute__((used))
uint32_t c_hook_qm_event_callback(void* event, uint32_t* state, uint8_t* work) {
    uint32_t wstate = *(uint32_t*)(work + 0x14u);
    if (wstate == FIELD_MENU_EV_STATE_QEND) {
        void* field = *(void**)(work + 0x0Cu);
        uint8_t* sub = (uint8_t*)B2_OV36_Field_GetSubscreen(field);
        if (!B2_OV36_FieldSubscreen_IsReady(sub)) {
            return 0u;
        }
        B2_OV36_FieldSubscreen_ResetReturn(sub);
        B2_OV12_EnableAllActorsMovement(B2_OV36_Field_GetActorSystem(field));
        if (work == (uint8_t*)s_quick_event_work) {
            s_quick_event_work = (void*)0;
        }
        if (B2_OV36_FieldSubscreen_GetScreenID(sub) == FIELD_SUBSCREEN_FIELD_MENU) {
            quick_menu_resume((uint8_t*)quick_menu_get_field_menu(sub));
            return 1u;
        }
        void* gsys = *(void**)(work + 0x08u);
        B2_GameEvent_Replace(event, B2_OV36_EventFieldMenuReturn_Create(gsys, field, FIELD_SUBSCREEN_FIELD_MENU));
        return 0u;
    }
    if (work == (uint8_t*)s_quick_event_work && wstate == FIELD_MENU_EV_STATE_APP_RES &&
        *(uint32_t*)(work + 0x44u) == 0u) {
        *(uint32_t*)(work + 0x14u) = FIELD_MENU_EV_STATE_QEND;
        return 0u;
    }
    uint32_t ret = B2_OV12_EventFieldMenu_Callback(event, state, work);
    if (ret != 0u && work == (uint8_t*)s_quick_event_work) {
        s_quick_event_work = (void*)0;
    }
    return ret;
}

// ============================================================================
// Feature 11 & 12: Runtime UI Theme (Black 2 / White 2) & 8-Color Accent Theme
// ============================================================================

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
    // ARM-mode NitroSDK signed divide helper? Use simple freestanding unsigned division so zero libgcc dependency!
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

// --- Open ArcTool* -> arcId tracker (32 slots) ---
#define ARC_MAP_SLOTS 32u
typedef struct {
    void*    arc;
    uint16_t arcId;
    uint16_t pad;
} ArcMapEntry;

static ArcMapEntry s_arc_map[ARC_MAP_SLOTS];

static void arc_map_put(void* arc, uint32_t arcId) {
    uint32_t freeSlot = ARC_MAP_SLOTS;
    for (uint32_t i = 0u; i < ARC_MAP_SLOTS; ++i) {
        if (s_arc_map[i].arc == arc) {
            s_arc_map[i].arcId = (uint16_t)arcId;
            return;
        }
        if (s_arc_map[i].arc == (void*)0 && freeSlot == ARC_MAP_SLOTS) {
            freeSlot = i;
        }
    }
    if (freeSlot < ARC_MAP_SLOTS) {
        s_arc_map[freeSlot].arc = arc;
        s_arc_map[freeSlot].arcId = (uint16_t)arcId;
    }
}

static uint32_t arc_map_get(void* arc) {
    for (uint32_t i = 0u; i < ARC_MAP_SLOTS; ++i) {
        if (s_arc_map[i].arc == arc) {
            return (uint32_t)s_arc_map[i].arcId;
        }
    }
    return 0xFFFFu;
}

static void arc_map_del(void* arc) {
    for (uint32_t i = 0u; i < ARC_MAP_SLOTS; ++i) {
        if (s_arc_map[i].arc == arc) {
            s_arc_map[i].arc = (void*)0;
            return;
        }
    }
}

__attribute__((used))
void c_hook_arc_track_create(void* arc, uint32_t arcId) {
    B2_BB2_InitArcHandle(arc, arcId);
    arc_map_put(arc, arcId);
}

__attribute__((used))
void c_hook_arc_track_free(void* arc) {
    arc_map_del(arc);
    B2_GFL_HeapFree(arc);
}

// --- Central NCLR / ReadNCLR / CellActor palette remapper (UI THEME + COLOR THEME) ---
// ARCIDs (verified from b2_us include/constants/arc.h):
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

static uint8_t s_pending_nclr_accent = 0u;
static uint8_t s_pending_nclr_base   = 0u;
static uint16_t s_pending_nclr_req_sz = 0u;
static uint8_t s_pending_pltt_accent = 0u;
static uint8_t s_pending_pltt_base   = 0u;

static uint32_t remap_ui_theme_nclr(uint32_t arcId, uint32_t fileId) {
    if (!bb2_is_ui_theme_white2()) {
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
    uint32_t raw = bb2_get_color_theme_raw();
    if (raw == ACCENT_DEFAULT) {
        return fileId;
    }
    uint32_t gender = bb2_get_player_gender();
    uint32_t target = bb2_get_color_theme_resolved(gender);
    uint32_t baseG  = bb2_get_color_theme_base_gender(gender);

    if (arcId == ARCID_ITEMMENU) {
        if (fileId == 4u || fileId == 1u) {
            *outBase = (fileId == 1u) ? ACCENT_BASE_PINK : ACCENT_BASE_BLUE;
            *outTarget = target;
            return fileId;
        }
        if (fileId == 8u) {
            // ItemMenuDisplay_Init loads fileId=8 twice: first full NCLR (size=0), then 0x20 B slot 0 overwrite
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
            // C-Gear panelColors (file 6) & skinColors (file 7)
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

// ReadNCLR / ReadNCLRArc hooks (for PaletteFade_LoadNCLREx, C-Gear lamp/panel/skin colors, CommXtransceiver)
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
    fileId = remap_ui_theme_nclr(arcId, fileId);
    uint32_t baseMode, target;
    fileId = resolve_nclr_accent(arcId, fileId, &baseMode, &target, (uint32_t*)0);
    void* buf = B2_GFL_G2DIOReadFileByArc(arc, fileId, 0u, heapId);
    if (!buf) return (void*)0;
    uint32_t ok = ((fn_u32_2ptr)0x020602D9u)(buf, outPltt);
    if (!ok) {
        B2_GFL_HeapFree(buf);
        return (void*)0;
    }
    if (target != 0u && outPltt && *outPltt && (*outPltt)->pRawData && (*outPltt)->szByte >= 2u) {
        uint16_t* cols = (uint16_t*)(*outPltt)->pRawData;
        uint32_t n = (*outPltt)->szByte >> 1;
        if (arcId == ARCID_C_GEAR && fileId == 6u) {
            // panelColors: only first 9 of each 16-color row
            for (uint32_t row = 0u; row + 16u <= n; row += 16u) {
                accent_recolor_palette(cols + row, 9u, baseMode, target);
            }
        } else {
            accent_recolor_palette(cols, n, baseMode, target);
        }
    }
    return buf;
}

// CellActorSystem_LoadPlttRange hooks (Bag Pocket Tabs, C-Gear OBJ, C-Gear Help)
__attribute__((used))
void* c_hook_clact_load_pltt_data(void* arc, uint32_t fileId, uint32_t heapId, uint32_t arg3) {
    uint32_t arcId = arc_map_get(arc);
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
        if (((fn_u32_2ptr)0x020602D9u)(rawFile, &pltt) && pltt && pltt->pRawData) {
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
        }
    }
    B2_CLACT_ResSetupPlttRange(mgr, idx, rawFile, vramType, offset, start, count);
}

// --- Non-NCLR Overlay Hooks for UI Theme & Color Theme ---

__attribute__((used))
uint32_t c_hook_ui_theme_is_white2(void) {
    return bb2_is_ui_theme_white2();
}

__attribute__((used))
uint32_t c_hook_ui_theme_get_game_version(void) {
    return bb2_is_ui_theme_white2() ? 0x16u : 0x17u; // VERSION_WHITE2=22, VERSION_BLACK2=23
}

__attribute__((used))
uint32_t c_hook_accent_is_pink(void* playerInfo) {
    uint32_t gender = playerInfo ? (B2_GetTrainerGender(playerInfo) & 1u) : 0u;
    return (bb2_get_color_theme_resolved(gender) == ACCENT_PINK) ? 1u : 0u;
}

__attribute__((used))
uint32_t c_hook_cgear_init_base_gender(void* playerInfo) {
    uint32_t gender = playerInfo ? (B2_GetTrainerGender(playerInfo) & 1u) : 0u;
    uint32_t target = bb2_get_color_theme_resolved(gender);
    uint32_t baseG = bb2_get_color_theme_base_gender(gender);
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
    if (bb2_is_ui_theme_white2()) {
        B2_GFL_BGSetScriptPalNum(3u, 0u, 0u, 32u, 24u, 4u);
        B2_GFL_BGSetScriptPalNum(6u, 0u, 0u, 32u, 24u, 4u);
        B2_GFL_BGQueueScriptLoad(3u);
        B2_GFL_BGQueueScriptLoad(6u);
    }
}

__attribute__((used))
void c_hook_start_menu_print_player_name(void* queue, void* bmp, uint32_t x, uint32_t y,
                                         void* str, void* font, uint32_t origColor) {
    uint32_t raw = bb2_get_color_theme_raw();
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
    uint32_t rank = ((fn_u32_ptr)0x0200FA4Du)(medalSave);
    if (rank == 4u && !bb2_is_ui_theme_white2()) {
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
    if (bb2_is_ui_theme_white2() && origSetup && origSetup->res && origSetup->resCount == 6u &&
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
    if (!bb2_is_ui_theme_white2() || !work) return 0u;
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
    ((fn_void_ptr)0x021A9C81u)(work);
    data[0] = orig;
}

__attribute__((used))
void c_hook_tc_load_card_palette(uint8_t* work, uint32_t stars, uint32_t hasDex) {
    uint8_t* data = *(uint8_t**)(work + 0x28u);
    uint8_t orig = data[0];
    if (tc_is_own_card_w2(work)) data[0] = 0x16u;
    ((fn_void_ptr_2u32)0x021A7CDDu)(work, stars, hasDex);
    data[0] = orig;
}

__attribute__((used))
uint32_t c_hook_tc_get_front_char(uint32_t ver, uint8_t* work) {
    if (tc_is_own_card_w2(work)) ver = 0x16u;
    return ((fn_u32_u32)0x021A7EA1u)(ver);
}

__attribute__((used))
uint32_t c_hook_tc_get_front_screen(uint32_t ver, uint8_t* work) {
    if (tc_is_own_card_w2(work)) ver = 0x16u;
    return ((fn_u32_u32)0x021A7EB1u)(ver);
}

__attribute__((used))
void c_hook_tc_load_back_screen(uint8_t* work, uint32_t ver) {
    if (tc_is_own_card_w2(work)) ver = 0x16u;
    ((fn_void_ptr_u32)0x021A80D9u)(work, ver);
}

// ============================================================================
// Feature 13: Bag Auto-Sort (OV 142 Field Bag + OV 286 Battle Bag)
//   - Master toggle persisted in Config[0] bit 14 (0 = ON default, 1 = OFF).
//   - Per-pocket preferred sort mode persisted in EventWork 0x50BF (3 bits per
//     pocket 0..4; 0 = default [Type for Items/Med/Berries/Key, Number for TMs],
//     1..5 = sortType + 1). Updated automatically whenever the player uses the
//     native Bag Sort menu (Type / Number / Name / Most / Fewest).
//   - Name sort reads live item/TM move names from a/0/0/2[64]/[403], supporting
//     all 1,179+ BB2 items without vanilla OV 142's sItemNameOrder[639] OOB read.
// ============================================================================

typedef struct {
    uint16_t item;
    uint16_t count;
} BagSlotItem;

typedef struct {
    uint32_t k[3];
    BagSlotItem slot;
} BagSortRec; // 16 bytes

typedef uint32_t  (*fn_bag_get_pocket_ptr)(void*, uint32_t, BagSlotItem**, uint32_t*);
typedef void*     (*fn_ptr_ptr_2u32)(void*, uint32_t, uint32_t);
typedef void*     (*fn_heap_alloc)(uint32_t, uint32_t, uint32_t, const char*, uint32_t);
typedef void*     (*fn_arc_read_heap_new)(uint32_t, uint32_t, uint32_t);
typedef uint16_t* (*fn_ev_get_work_ptr)(void*, uint32_t);

#define B2_BagSave_GetPocketPtr       ((fn_bag_get_pocket_ptr)0x020080FDu)
#define B2_BagSave_SortItemBlocks     ((fn_void_ptr)0x020086C1u)
#define B2_SaveData_GetEventWork_Bag  ((fn_ptr_ptr)0x0200A5E5u)
#define B2_EventWork_GetWorkPtr_Bag   ((fn_ev_get_work_ptr)0x02019295u)
#define B2_PML_ItemArcHandleCreate    ((fn_ptr_u32)0x02026721u)
#define B2_PML_ItemArcHandleReadFile  ((fn_ptr_ptr_2u32)0x0202672Du)
#define B2_PML_ItemGetParam           ((fn_u32_ptr_u32)0x02026821u)
#define B2_PML_ItemGetTMMoveID        ((fn_u32_u32)0x02026AE5u)
#define B2_BB2_ItemGetTMBitMask       ((fn_u32_u32)0x0221356Fu)
#define B2_GFL_HeapAllocate           ((fn_heap_alloc)0x0203A1FDu)
#define B2_GFL_MsgDataCreate          ((fn_ptr_u32_u32_u32_u32)0x0204875Du)
#define B2_GFL_MsgDataDelete          ((fn_void_ptr)0x020487D5u)
#define B2_GFL_ArcSystemReadHeapNew   ((fn_arc_read_heap_new)0x0204A935u)
#define B2_GFL_ArcToolFree            ((fn_void_ptr)0x0204AB0Du)

#define BB2_WORK_BAG_SORT_PREFS       0x50BFu

enum {
    BAG_SORT_TYPE   = 0u,
    BAG_SORT_NUMBER = 1u,
    BAG_SORT_NAME   = 2u,
    BAG_SORT_MOST   = 3u,
    BAG_SORT_FEWEST = 4u,
};

static uint32_t bag_normalize_sort(uint32_t pocket, uint32_t sortType) {
    if (pocket == 2u) return (sortType == BAG_SORT_NAME) ? BAG_SORT_NAME : BAG_SORT_NUMBER;
    if (pocket == 4u) return (sortType == BAG_SORT_NAME) ? BAG_SORT_NAME : BAG_SORT_TYPE;
    return (sortType == BAG_SORT_NUMBER || sortType > BAG_SORT_FEWEST) ? BAG_SORT_TYPE : sortType;
}

static uint16_t* bag_get_sort_prefs_ptr(void) {
    void* sd = B2_SAVEDATA_GLOBAL_PTR;
    void* ev = sd ? B2_SaveData_GetEventWork_Bag(sd) : (void*)0;
    return ev ? B2_EventWork_GetWorkPtr_Bag(ev, BB2_WORK_BAG_SORT_PREFS) : (uint16_t*)0;
}

static uint32_t bag_get_saved_sort(uint32_t pocket) {
    uint16_t* p = (pocket < 5u) ? bag_get_sort_prefs_ptr() : (uint16_t*)0;
    uint32_t code = p ? (((uint32_t)(*p) >> (pocket * 3u)) & 7u) : 0u;
    uint32_t raw = (code >= 1u && code <= 5u) ? (code - 1u) : ((pocket == 2u) ? BAG_SORT_NUMBER : BAG_SORT_TYPE);
    return bag_normalize_sort(pocket, raw);
}

static void bag_set_saved_sort(uint32_t pocket, uint32_t sortType) {
    if (pocket >= 5u) return;
    uint16_t* p = bag_get_sort_prefs_ptr();
    if (!p) return;
    uint32_t shift = pocket * 3u;
    uint32_t norm = bag_normalize_sort(pocket, sortType);
    *p = (uint16_t)(((*p) & ~(7u << shift)) | ((norm + 1u) << shift));
}

static void bag_copy_rec(BagSortRec* dst, const BagSortRec* src) {
    const uint32_t* s = (const uint32_t*)src;
    uint32_t* d = (uint32_t*)dst;
    for (uint32_t i = 0u; i < 4u; ++i) {
        d[i] = s[i];
        __asm__ volatile("" ::: "memory");
    }
}

static uint32_t bag_rec_gt(const BagSortRec* a, const BagSortRec* b) {
    for (uint32_t i = 0u; i < 3u; ++i) {
        if (a->k[i] != b->k[i]) return a->k[i] > b->k[i];
    }
    return a->slot.item > b->slot.item;
}

__attribute__((noinline))
static void bag_sort_pocket(void* bag, uint32_t pocket, uint32_t sortType, uint32_t heapId, void** sharedItemArc) {
    if (!bag || pocket >= 5u) return;

    BagSlotItem* items = (BagSlotItem*)0;
    uint32_t max = 0u;
    B2_BagSave_GetPocketPtr(bag, pocket, &items, &max);
    if (!items || max <= 1u) return;

    uint32_t count = 0u;
    for (uint32_t i = 0u; i < max; ++i) {
        if (items[i].item != 0u && items[i].count != 0u) {
            if (count != i) {
                items[count] = items[i];
                items[i].item = 0u;
                items[i].count = 0u;
            }
            count++;
        } else {
            items[i].item = 0u;
            items[i].count = 0u;
        }
    }
    if (count <= 1u) return;

    BagSortRec* arr = (BagSortRec*)B2_GFL_HeapAllocate(heapId, count * (uint32_t)sizeof(BagSortRec), 0u, "bs", 1u);
    if (!arr) return;

    sortType = bag_normalize_sort(pocket, sortType);
    void* msgData = (void*)0;
    void* localArc = (void*)0;
    void* arc = sharedItemArc ? *sharedItemArc : (void*)0;

    if (sortType == BAG_SORT_NAME) {
        msgData = B2_GFL_MsgDataCreate(0u, 2u, (pocket == 2u) ? 403u : 64u, heapId);
    } else if (sortType != BAG_SORT_NUMBER && !arc) {
        arc = B2_PML_ItemArcHandleCreate(heapId);
        if (sharedItemArc) *sharedItemArc = arc;
        else localArc = arc;
    }

    for (uint32_t i = 0u; i < count; ++i) {
        uint16_t id = items[i].item;
        uint16_t cnt = items[i].count;
        arr[i].slot = items[i];
        arr[i].k[0] = 0u;
        arr[i].k[1] = 0u;
        arr[i].k[2] = 0u;
        if (sortType == BAG_SORT_NAME) {
            if (msgData) {
                uint32_t strId = (pocket == 2u) ? B2_PML_ItemGetTMMoveID(id) : (uint32_t)id;
                uint16_t* sb = (uint16_t*)B2_GFL_MsgDataLoadStrBufNew(msgData, strId);
                if (sb) {
                    const uint16_t* ch = sb + 4;
                    for (uint32_t k = 0u; k < 12u; ++k) {
                        uint16_t c = ch[k];
                        if (c == 0xFFFFu || c == 0u) break;
                        if (c >= 'a' && c <= 'z') c = (uint16_t)(c - 32u);
                        else if (c == 0x00E9u || c == 0x00C9u) c = 'E';
                        uint32_t b = (c <= 0x7Eu) ? (uint32_t)c : 0x7Fu;
                        arr[i].k[k >> 2] |= b << ((3u - (k & 3u)) * 8u);
                    }
                    B2_GFL_StrBufFree(sb);
                }
            }
        } else if (sortType == BAG_SORT_NUMBER) {
            arr[i].k[0] = B2_BB2_ItemGetTMBitMask(id);
        } else {
            uint32_t kind = 0u, sidx = 0u;
            if (arc) {
                void* data = B2_PML_ItemArcHandleReadFile(arc, id, heapId);
                if (data) {
                    kind = B2_PML_ItemGetParam(data, 0x0Fu);
                    sidx = B2_PML_ItemGetParam(data, 0x11u);
                    B2_GFL_HeapFree(data);
                }
            }
            if (sortType == BAG_SORT_TYPE) {
                arr[i].k[0] = kind;
                arr[i].k[1] = sidx;
            } else {
                uint32_t c = (cnt > 999u) ? 999u : (uint32_t)cnt;
                arr[i].k[0] = (sortType == BAG_SORT_MOST) ? (999u - c) : c;
                arr[i].k[1] = kind;
                arr[i].k[2] = sidx;
            }
        }
    }

    if (msgData) B2_GFL_MsgDataDelete(msgData);
    if (localArc) B2_GFL_ArcToolFree(localArc);

    for (uint32_t gap = count >> 1; gap > 0u; gap >>= 1) {
        for (uint32_t i = gap; i < count; ++i) {
            BagSortRec tmp;
            bag_copy_rec(&tmp, &arr[i]);
            uint32_t j = i;
            while (j >= gap && bag_rec_gt(&arr[j - gap], &tmp)) {
                bag_copy_rec(&arr[j], &arr[j - gap]);
                j -= gap;
            }
            bag_copy_rec(&arr[j], &tmp);
        }
    }

    for (uint32_t i = 0u; i < count; ++i) {
        items[i] = arr[i].slot;
    }
    B2_GFL_HeapFree(arr);
}

static void bag_autosort_pockets(void* bag, uint32_t heapId, uint32_t pocketMask) {
    if (!bag || !bb2_is_bag_autosort_enabled()) return;
    void* sharedArc = (void*)0;
    for (uint32_t p = 0u; p < 5u; ++p) {
        if ((pocketMask & (1u << p)) != 0u) {
            bag_sort_pocket(bag, p, bag_get_saved_sort(p), heapId, &sharedArc);
        }
    }
    if (sharedArc) {
        B2_GFL_ArcToolFree(sharedArc);
    }
}

__attribute__((used))
void c_hook_bag_init_autosort(void* bag, uint8_t* work) {
    B2_BagSave_SortItemBlocks(bag);
    if (work) {
        uint32_t heapId = *(uint16_t*)(work + 0x54Cu);
        bag_autosort_pockets(bag, heapId, 0x1Fu);
    }
}

__attribute__((used))
void c_hook_bag_menu_sort(uint8_t* work, uint32_t sortType) {
    if (!work) return;
    void* bag = *(void**)(work + 0x18u);
    uint32_t pocket = *(uint32_t*)(work + 0x82Cu);
    uint32_t heapId = *(uint16_t*)(work + 0x54Cu);
    *(uint32_t*)(work + 0x1F4Cu) = sortType;
    bag_set_saved_sort(pocket, sortType);
    bag_sort_pocket(bag, pocket, sortType, heapId, (void**)0);
    *(uint32_t*)(work + 0x838u) = 0xFFFFu;
}

__attribute__((used))
void* c_hook_battle_bag_autosort(uint32_t arcId, uint32_t fileId, uint32_t heapId, uint8_t* work) {
    if (work && bb2_is_bag_autosort_enabled()) {
        uint8_t* param = *(uint8_t**)work;
        void* bag = param ? *(void**)param : (void*)0;
        if (bag) {
            B2_BagSave_SortItemBlocks(bag);
            bag_autosort_pockets(bag, heapId, (1u << 0) | (1u << 1) | (1u << 3));
        }
    }
    return B2_GFL_ArcSystemReadHeapNew(arcId, fileId, heapId);
}
