#include <stdint.h>
#include "zone_bg_table.h"
#include "mega_dex_table.h"

// ============================================================================
// Verified Pokémon Black 2 (USA, Europe) / Boundless Black 2 v1.0.10 addresses
// (LSB = 1 for Thumb interworking via BLX)
// ============================================================================

// ARM9 functions
typedef uint32_t (*fn_u32_void)(void);
typedef uint32_t (*fn_u32_u32)(uint32_t);
typedef uint32_t (*fn_u32_u32_u32)(uint32_t, uint32_t);
typedef uint32_t (*fn_u32_3u32)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*fn_u32_6u32)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*fn_u32_ptr)(void*);
typedef uint32_t (*fn_u32_ptr_u32)(void*, uint32_t);
typedef void*    (*fn_ptr_ptr)(void*);
typedef void*    (*fn_ptr_ptr_u32)(void*, uint32_t);
typedef void*    (*fn_ptr_ptr_2u32)(void*, uint32_t, uint32_t);
typedef void*    (*fn_ptr_3ptr)(void*, void*, void*);
typedef void*    (*fn_ptr_evscript)(void*, uint32_t, void*, uint32_t);
typedef void*    (*fn_clact_add)(void*, uint32_t, uint32_t, uint32_t, const void*, uint32_t, uint32_t);
typedef uint16_t* (*fn_u16ptr_ptr_u32)(void*, uint32_t);
typedef void     (*fn_void_void)(void);
typedef void     (*fn_void_u32)(uint32_t);
typedef void     (*fn_void_ptr)(void*);
typedef void     (*fn_void_ptr_u32)(void*, uint32_t);
typedef void     (*fn_void_ptr_2u32)(void*, uint32_t, uint32_t);
typedef void     (*fn_void_ptr_3u32)(void*, uint32_t, uint32_t, uint32_t);
typedef void     (*fn_void_ptr_4u32)(void*, uint32_t, uint32_t, uint32_t, uint32_t);
typedef void     (*fn_void_u32_ptr_u32)(uint32_t, void*, uint32_t);
typedef uint32_t (*fn_u32_ptr_2u32)(void*, uint32_t, uint32_t);
typedef void     (*fn_void_ptr_ptr_u32)(void*, const void*, uint32_t);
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
#define B2_SaveData_GetConfig            ((fn_ptr_ptr)0x02008DDD)
#define B2_SaveData_GetEventWork         ((fn_ptr_ptr)0x0200A5E5)
#define B2_SaveData_GetKeySystem         ((fn_ptr_ptr)0x020104A5)
#define B2_EventWork_CheckFlag           ((fn_u32_ptr_u32)0x020191AD)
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
#define B2_OV140_AllocWork               ((fn_ptr_ptr_2u32)0x0203AAED)
#define B2_OV140_GetGameData             ((fn_ptr_ptr)0x02016AD9)
// ARM-mode NitroSDK cache maintenance (LSB = 0 for ARM interworking via BLX!)
#define B2_DC_FlushRange                 ((fn_void_ptr_u32)0x0207B0AC)
#define B2_IC_InvalidateRange            ((fn_void_ptr_u32)0x0207B0E8)

// Boundless Black 2 AL[4] & Collection AL[6] functions
#define B2_GetActiveLevelCap             ((fn_u32_void)0x02215715)
#define B2_Collection_GetOptionFlags     ((fn_u32_void)0x02232089)
#define B2_Collection_SetOptionFlags     ((fn_void_u32)0x022320AD)
#define B2_Collection_GetOptionStr       ((fn_u32_u32)0x022320C9)

// OV 140 & Overworld Encounters helper addresses
#define B2_GFL_BMPWIN_Delete             ((fn_void_ptr)0x02048211)
#define B2_CLACT_Add                     ((fn_clact_add)0x0204C041)
#define B2_CLACT_Delete                  ((fn_void_ptr)0x0204C109)
#define B2_CLACT_SetPos                  ((fn_void_ptr_ptr_u32)0x0204C141)
#define B2_CLACT_SetDrawFlag             ((fn_void_ptr_2u32)0x0204C379)
#define B2_CLACT_SetAnmSeq               ((fn_void_ptr_u32)0x0204C4B9)
#define B2_CLACT_SetAnmFrame             ((fn_void_ptr_u32)0x0204C505)
#define B2_CLACT_SetAutoAnmFlag          ((fn_void_ptr_u32)0x0204C521)
#define B2_CLACT_UnitDelete              ((fn_void_ptr)0x0204BF99)
#define B2_CLACT_SysMain                 ((fn_void_void)0x0204B795)
#define B2_OV140_HeapFreeHelper          ((fn_void_ptr)0x0203A24D)
#define B2_OV140_ScrollOrig              ((fn_void_ptr_3u32)0x0219CEEF)
// ARM-mode signed/unsigned divide helper used by OV 140 @ 0x0219EADE (LSB = 0 for ARM!)
#define B2_ARM_UDiv                      ((fn_u32_u32_u32)0x0208D868)

// Relocated Overworld Encounters addresses (matching tools/build_patch.py)
#define BB2_OW_AL6_BASE                  0x0223DB80u
#define BB2_OW_BSS_BASE                  0x0223EF80u
#define BB2_OW_BSS_SIZE                  0x00000D40u
#define BB2_OW_FIELD_TICK_FN             ((fn_u32_3u32)(BB2_OW_AL6_BASE + 0x005Cu + 1u))
#define BB2_OW_DESPAWN_SLOT_FN           ((fn_void_ptr_ptr_u32)(BB2_OW_AL6_BASE + 0x0804u + 1u))
#define BB2_OW_WILD_ENCOUNTER_FN         ((fn_u32_6u32)(BB2_OW_AL6_BASE + 0x0990u + 1u))
#define BB2_OW_ORIG_WILD_FN_PTR          ((const uint32_t*)(BB2_OW_AL6_BASE + 0x0AE0u))
#define BB2_OW_ORIG_FIELD_TICK_FN        ((fn_u32_3u32)0x01FFFE5Du)
#define BB2_OV36_GET_ACTORSYS_FN         ((fn_ptr_ptr)0x021804B9u)

// Unused bit 15 of vanilla Config+0 (bits 0..10 are vanilla BW2 options; bits 11..15 are unused).
// 0 (default on fresh & existing saves) = Overworld Encounters ON; 1 = OFF.
#define BB2_CFG0_OW_ENC_OFF_BIT          (1u << 15)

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
        case 156u: // Cheren (Normal)
        case 764u: // Cheren (Challenge)
            bg = 0x46u + 1u;
            break;
        case 154u: // Burgh (Normal)
        case 766u: // Burgh (Challenge)
            bg = 0x20u + 1u;
            break;
        case 153u: // Elesa (Normal — runway lighting override)
        case 767u: // Elesa (Challenge — runway lighting override)
            bg = 0x2Au + 1u;
            *(uint16_t*)(btlFieldStatus + 0x0A) = 0x1C9u;
            *(uint16_t*)(btlFieldStatus + 0x0C) = 0x17u;
            break;
        case 158u: // Clay (Normal)
        case 768u: // Clay (Challenge)
            bg = 0x52u + 1u;
            break;
        case 0xABu: // Aspertia Gym Trainer 1 (Youngster Pedro)
            bg = 0x1Eu + 1u;
            break;
        case 0xACu: // Aspertia Gym Trainer 2 (Lass Serena)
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
//   - Easy Mode (0):      Level caps OFF; Shift/Set option available; Bag items ON.
//   - Normal Mode (1):    Full-game Edge EXP level caps ON (Unova -> Johto -> Red);
//                         forces Set battle style (hides Battle Style in Options);
//                         disables Battle Bag items in Trainer battles.
//   - Challenge Mode (2): Full-game Edge EXP level caps ON (Unova -> Johto -> Red);
//                         forces Set battle style (hides Battle Style in Options);
//                         disables Battle Bag items in Trainer battles.
//   - All Modes:          LEVEL CAP row removed (repurposed to 3D BACKDROPS).
// ============================================================================

uint32_t bb2_get_difficulty_mode(void) {
    void* sd = B2_SAVEDATA_GLOBAL_PTR;
    if (!sd) return 1u;
    void* ks = B2_SaveData_GetKeySystem(sd);
    if (!ks) return 1u;
    return B2_KeySystem_GetDifficulty(ks);
}

static uint32_t get_difficulty_mode(void) {
    return bb2_get_difficulty_mode();
}

static uint16_t s_tr3d_count = 0xFFFFu; // 0xFFFF=unknown, 0=Base Enhanced, 1272=Redux

static uint32_t bb2_get_tr3d_count(void) {
    if (s_tr3d_count == 0xFFFFu) {
        uint32_t hdr[4];
        hdr[0] = 0u; hdr[1] = 0u;
        ((fn_void_ptr_4u32)0x0204A941u)(hdr, 0x5Cu, 1329u, 0u, 16u);
        s_tr3d_count = (uint16_t)((hdr[0] == 0x44335254u) ? ((hdr[1] >> 16) & 0xFFFFu) : 0u);
    }
    return (uint32_t)s_tr3d_count;
}

static uint32_t bb2_is_redux_layer(void) {
    return bb2_get_tr3d_count() > 0u;
}

static uint32_t count_johto_badges(void* ev) {
    uint32_t jb = 0u;
    for (uint32_t f = 0x3F62u; f <= 0x3F69u; ++f) {
        if (B2_EventWork_CheckFlag(ev, f)) ++jb;
    }
    return jb;
}

// Redux Johto smooth +2 ladder: Chuck 66 -> Jasmine 68 -> Morty 70 -> Falkner 72 -> Bugsy 74 -> Pryce 76 -> Whitney 78 -> Clair & Radio Tower 80 -> Act III / Lance 90
static const uint8_t kJohtoReduxCaps[9] = { 66u, 68u, 70u, 72u, 74u, 76u, 78u, 80u, 90u };

__attribute__((used))
uint32_t c_hook_get_difficulty_level_cap(void) {
    uint32_t diff = get_difficulty_mode();
    if (diff == 0u) return 0u; // Easy Mode: level caps OFF
    uint32_t is_redux = bb2_is_redux_layer();
    uint32_t chal_rx = (diff == 2u && is_redux) ? 1u : 0u;
    void* sd = B2_SAVEDATA_GLOBAL_PTR;
    void* ev = sd ? B2_SaveData_GetEventWork(sd) : (void*)0;
    // Flag 0x0960 = Unova Hall of Fame (Post-Unova Champion); keeps Level Caps ON through Johto & Mt. Silver!
    if (ev && B2_EventWork_CheckFlag(ev, 0x0960u)) {
        // Flag 0x0AFA = Mt. Silver Red defeated -> Lv 100 post-final-boss cap
        if (B2_EventWork_CheckFlag(ev, 0x0AFAu)) return 100u;
        // Flag 0x352B = Johto Hall of Fame (scr_1693, checked by Mt. Silver gate scr_1695) -> Red cap (Normal 95, Challenge +4 = 99)
        if (B2_EventWork_CheckFlag(ev, 0x352Bu)) return 95u + (chal_rx ? 4u : 0u);
        uint32_t jb = count_johto_badges(ev);
        // Challenge Mode adds B2W2's native +4 Johto zone offset (70..84, VR 91, Lance 94) so cap matches boss ace!
        if (is_redux) {
            uint32_t jcap = (uint32_t)kJohtoReduxCaps[jb];
            // Work 0x5182 >= 1 = Johto Victory Road Silver #3 (tr_1260, Lv 85-87) defeated -> Indigo Plateau cap 90!
            if (jb >= 8u) {
                uint16_t* vr_done = B2_EventWork_GetWorkPtr(ev, 0x5182u);
                if (!vr_done || *vr_done == 0u) jcap = 87u;
            }
            return jcap + (chal_rx ? 4u : 0u);
        }
        return (jb < 8u) ? (76u + (jb << 1)) : 95u;
    }

    uint32_t cap = B2_GetActiveLevelCap();
    if (is_redux) {
        static const uint8_t kUnovaBase[8]  = { 15u, 21u, 28u, 34u, 38u, 45u, 53u, 58u };
        static const uint8_t kUnovaRedux[8] = { 13u, 18u, 24u, 30u, 35u, 41u, 47u, 52u };
        for (uint32_t i = 0u; i < 8u; ++i) {
            if (cap == (uint32_t)kUnovaBase[i]) {
                // Challenge Mode adds B2W2's native Unova zone offset (+1/+1/+2/+2/+3/+3/+4/+4 = 1 + (i >> 1))
                return (uint32_t)kUnovaRedux[i] + (chal_rx ? (1u + (i >> 1)) : 0u);
            }
        }
        // Flag 0x0375 = Ghetsis defeated: Lv 57 (Challenge 61) for Colress/Ghetsis -> Lv 62 (Challenge 66) for E4/Iris
        uint32_t late = (cap == 74u && ev && !B2_EventWork_CheckFlag(ev, 0x0375u)) ? 57u : 62u;
        return late + (chal_rx ? 4u : 0u);
    }
    return cap ? cap : 74u;
}

__attribute__((used))
uint32_t c_hook_clamp_battle_exp_edge(uint8_t* btlMon, uint32_t paramId, uint32_t* expGainPtr) {
    uint32_t level = B2_OV167_BattleMon_GetLevel(btlMon, paramId);
    uint32_t cap = c_hook_get_difficulty_level_cap();
    if (cap == 0u || cap >= 100u) {
        return level;
    }
    if (level > cap) {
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
    if (cap == 0u || cap >= 100u) {
        return targetExp;
    }
    uint32_t edgeExp = B2_PML_UtilGetPkmLvExp(species, form, cap + 1u) - 1u;
    uint32_t curExp = *(uint32_t*)(pkm + 0x08);
    uint32_t ceilExp = (curExp > edgeExp) ? curExp : edgeExp;
    return (targetExp > ceilExp) ? ceilExp : targetExp;
}

__attribute__((used))
uint32_t c_hook_dexnav_clamp_level(uint32_t level) {
    uint32_t cap = c_hook_get_difficulty_level_cap();
    if (cap != 0u && cap < 100u && level >= cap) {
        level = (cap >= 2u) ? (cap - 1u) : 1u;
    }
    return level;
}

__attribute__((used))
uint32_t c_hook_get_battle_style(void* config) {
    if (get_difficulty_mode() != 0u) {
        return 1u; // Normal & Challenge Mode: force Set battle style
    }
    // Easy Mode: leave Switch/Set to the player's Options setting (governed by Difficulty Mode, not Nuzlocke)
    return B2_Config_GetBattleStyle(config);
}

// --- Normal & Challenge Mode: disable Battle Bag items in Trainer battles (Easy allows items; Wild allows Poké Balls) ---
__attribute__((used))
void c_hook_challenge_no_battle_items(void* client) {
    // Call original OV 167 helper (0x021B91B0) called from BattleClient_Create @ 0x021B17C6
    ((fn_void_ptr)0x021B91B1)(client);
    // Restrict strictly to human player clients (client->clientType @ +0x1AF == 0; AI clients == 1 stay untouched)
    if (get_difficulty_mode() != 0u && client != (void*)0 && *((uint8_t*)client + 0x1AF) == 0u) {
        void* main_mod = *(void**)client;
        // BattleMain_GetCompetitor(main_mod): 0=Wild, 1=Trainer, 2=Subway, 3=Comm
        if (main_mod != (void*)0 && ((fn_u32_ptr)0x0219BED5)(main_mod) == 1u) {
            *((uint8_t*)client + 0x1B2) = 1u; // Native client->noItemFlag = 1
        }
    }
}

// --- Feature 7: 3-Difficulty Trainer Nature / IV / EV / Shiny Override (a/0/9/2[1329] 'TR3D') ---
// Header (16 B): u32 magic ('TR3D'), u16 version (1), u16 trainer_count (0 in Base, 1272 in Redux), u32 stride (288), u32 rsv
// Body: trainer_count * 3 tiers (0=Easy, 1=Normal, 2=Challenge) * 6 slots * 16 B:
//   [0]=flags (bit0=Nature, bit1=IVs, bit2=EVs, bit3=Shiny), [1]=nature, [2..7]=ivs[6], [8..13]=evs[6], [14..15]=pad
#define B2_AL4_TrainerParty_Orig         ((fn_void_u32_ptr_u32)0x02216AB9u)
#define B2_ArcSys_ReadDataOffset         ((fn_void_ptr_4u32)0x0204A941u)
#define B2_PokeParty_GetPkm              ((fn_ptr_ptr_u32)0x0201FF09u)
#define B2_PokePara_SetParam             ((fn_void_ptr_2u32)0x0201CD1Du)
#define B2_PokePara_GetParam             ((fn_u32_ptr_2u32)0x0201CCF9u)
#define B2_PokePara_CalcStats            ((fn_void_ptr)0x0201D5F5u)

__attribute__((used))
void c_hook_trainer_party_difficulty(uint32_t trainerId, void* pokeParty, uint32_t heapId) {
    // 1. Run original TrainerData_MakeParty + BB2 AL[4] legacy hook first
    B2_AL4_TrainerParty_Orig(trainerId, pokeParty, heapId);

    // 2. Check cached TR3D count from a/0/9/2[1329] (0 in Base Enhanced, 1272 in Redux)
    if (trainerId >= bb2_get_tr3d_count()) {
        return;
    }

    // 3. Dynamic Level Scaling for Nonlinear Johto Act II Gyms, Route 44 Elites & Silver #2
    int32_t j_lv_delta = 0;
    if (trainerId >= 1023u && trainerId <= 1244u) {
        uint32_t rel = trainerId - 1023u;
        static const uint8_t kAct2Gyms[7][3] = {
            {   0u,   4u, 78u }, // 1023..1027 Route 44 Elites (Lois, Phil, Cybil, Allen)
            {  61u,  63u, 72u }, // 1084..1086 Violet Gym (Falkner + 2)
            {  81u,  85u, 74u }, // 1104..1108 Azalea Gym (Bugsy + 4 incl. Twins tr_1107)
            { 114u, 118u, 78u }, // 1137..1141 Goldenrod Gym (Whitney + 4)
            { 125u, 130u, 76u }, // 1148..1153 Mahogany Gym (Pryce + 5)
            { 185u, 190u, 80u }, // 1208..1213 Blackthorn Gym (Clair + 5)
            { 221u, 221u, 80u }, // 1244       Silver #2 (Goldenrod Underground)
        };
        uint32_t base_ace = 0u;
        for (uint32_t g = 0u; g < 7u; ++g) {
            if (rel >= kAct2Gyms[g][0] && rel <= kAct2Gyms[g][1]) {
                base_ace = kAct2Gyms[g][2];
                break;
            }
        }
        if (base_ace != 0u) {
            void* sd = B2_SAVEDATA_GLOBAL_PTR;
            void* ev = sd ? B2_SaveData_GetEventWork(sd) : (void*)0;
            if (ev && B2_EventWork_CheckFlag(ev, 0x0960u)) {
                uint32_t jb = count_johto_badges(ev);
                if (jb >= 3u && jb <= 7u) {
                    j_lv_delta = (int32_t)kJohtoReduxCaps[jb] - (int32_t)base_ace;
                }
            }
        }
    }

    // 3b. Dynamic Cap Clamp for Unova Postgame Black Tower / White Treehollow Boss Trainers (tr_183..202, 504..505)
    uint32_t bt_cap = ((trainerId - 183u) <= 19u || (trainerId - 504u) <= 1u)
        ? c_hook_get_difficulty_level_cap() : 0u;

    // 4. Read 96-byte (6 slots * 16 B) record for (trainerId, diff)
    uint32_t diff = get_difficulty_mode();
    if (diff > 2u) diff = 1u;
    uint8_t slots[96];
    B2_ArcSys_ReadDataOffset(slots, 0x5Cu, 1329u, 16u + (trainerId * 3u + diff) * 96u, 96u);

    uint32_t n = B2_PokeParty_GetPkmCount(pokeParty);
    for (uint32_t k = 0u; k < n; k++) {
        const uint8_t* rec = &slots[k * 16u];
        uint8_t fl = rec[0];
        if ((fl & 0x0Fu) == 0u && j_lv_delta == 0 && bt_cap == 0u) continue;
        void* mon = B2_PokeParty_GetPkm(pokeParty, k);
        if (fl & 1u) {
            B2_PokePara_SetParam(mon, 0x70u, (uint32_t)rec[1]);
        }
        for (uint32_t s = 0u; s < 6u; s++) {
            if ((fl & 2u) && rec[2u + s] != 0xFFu) {
                B2_PokePara_SetParam(mon, 0x46u + s, (uint32_t)rec[2u + s]);
            }
            if (fl & 4u) {
                B2_PokePara_SetParam(mon, 0x0Du + s, (uint32_t)rec[8u + s]);
            }
        }
        if (fl & 8u) {
            uint32_t pid = B2_PokePara_GetParam(mon, 0u, 0u);
            B2_PokePara_SetParam(mon, 7u, (pid >> 16) ^ (pid & 0xFFFFu));
        }
        if (j_lv_delta != 0 || bt_cap != 0u) {
            uint32_t cur_lv = B2_PokePara_GetParam(mon, 0x9Eu, 0u);
            uint32_t nl = (uint32_t)((int32_t)cur_lv + j_lv_delta);
            if (bt_cap && nl > bt_cap) nl = bt_cap;
            if (nl > 100u) nl = 100u;
            if (nl != cur_lv) {
                B2_PokePara_SetParam(mon, 8u, B2_PML_UtilGetPkmLvExp(
                    B2_PokePara_GetParam(mon, 5u, 0u), B2_PokePara_GetParam(mon, 0x6Fu, 0u), nl));
            }
        }
        B2_PokePara_CalcStats(mon);
        B2_PokePara_SetParam(mon, 0xA0u, B2_PokePara_GetParam(mon, 0xA1u, 0u));
    }
}

// Replaces Collection AL[6] @ 0x02232088 (Collection_GetOptionFlags):
// - Uninitialized saves default to 0x1700 (BATTLE INFO ON + SHINY SPARKLE, DEXNAV SHINY & SHINY ODDS hard-locked ON).
// - Initialized saves mask off bits 6..9 (COLOR THEME storage) and always force bits 8, 9 & 10 ON.
__attribute__((used))
uint32_t c_hook_collection_get_option_flags(void) {
    void* sd = B2_SAVEDATA_GLOBAL_PTR;
    uint32_t flags = 0x1700u;
    if (sd) {
        uint16_t* cfg = (uint16_t*)B2_SaveData_GetConfig(sd);
        if (cfg) {
            uint16_t raw = cfg[1];
            if ((raw & 7u) == 1u) {
                flags = (((uint32_t)raw >> 3) & ~(0xFu << 6)) | (1u << 8) | (1u << 9) | (1u << 10);
            }
        }
    }
    return flags;
}

static inline uint32_t is_ow_encounters_enabled(void) {
    void* sd = B2_SAVEDATA_GLOBAL_PTR;
    if (!sd) return 1u;
    uint16_t* cfg = (uint16_t*)B2_SaveData_GetConfig(sd);
    if (!cfg) return 1u;
    return ((*cfg & BB2_CFG0_OW_ENC_OFF_BIT) == 0u) ? 1u : 0u;
}

static void copy_bytes(void* dst, const void* src, uint32_t n) {
    uint8_t* d = (uint8_t*)dst;
    const uint8_t* s = (const uint8_t*)src;
    for (uint32_t i = 0u; i < n; ++i) {
        d[i] = s[i];
        __asm__ volatile("" ::: "memory");
    }
}

// ============================================================================
// Feature 6b: Overworld Encounters Settings Toggle Runtime Gates (OV 36)
//   - ON  (default): full Overworld Encounters spawning + wild encounter routing.
//   - OFF: despawns any lingering transient OW slots, skips spawner tick, and
//          routes wild encounters directly to classic random encounter handler.
// ============================================================================

__attribute__((used))
uint32_t c_hook_ow_field_tick(uint32_t a0, uint32_t a1, uint32_t a2) {
    if (is_ow_encounters_enabled()) {
        return BB2_OW_FIELD_TICK_FN(a0, a1, a2);
    }
    volatile uint32_t* bss_field = (volatile uint32_t*)BB2_OW_BSS_BASE;
    if (*bss_field != 0u) {
        if (*bss_field == a2) {
            void* actorSys = BB2_OV36_GET_ACTORSYS_FN((void*)a2);
            for (uint32_t i = 0u; i < 12u; ++i) {
                uint8_t* slot = (uint8_t*)(BB2_OW_BSS_BASE + 0x18u + i * 0xF8u);
                if (*(uint16_t*)(slot + 0x0Eu) != 0u) {
                    BB2_OW_DESPAWN_SLOT_FN(actorSys, slot, i);
                }
            }
        }
        uint32_t* p = (uint32_t*)BB2_OW_BSS_BASE;
        for (uint32_t i = 0u; i < (BB2_OW_BSS_SIZE >> 2); ++i) {
            p[i] = 0u;
        }
    }
    return BB2_OW_ORIG_FIELD_TICK_FN(a0, a1, a2);
}

__attribute__((used))
uint32_t c_hook_ow_wild_encounter(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3, uint32_t a4, uint32_t a5) {
    if (is_ow_encounters_enabled()) {
        return BB2_OW_WILD_ENCOUNTER_FN(a0, a1, a2, a3, a4, a5);
    }
    // Read relocated wild-battle target from OW AL6 literal pool (0x02234185: Collection wild-battle/Nuzlocke hook -> 0x02168645)
    fn_u32_6u32 orig_wild = (fn_u32_6u32)(*BB2_OW_ORIG_WILD_FN_PTR);
    return orig_wild(a0, a1, a2, a3, a4, a5);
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

// ============================================================================
// Feature 8: Backported Stability & Bugfix Hooks
//   1. OV 287 Battle Party Summary word-wrapping (ability & move descriptions)
//   2. SaveControl_InitNewGame / SaveControl_Erase: reset B2DEXEXT & B2DEXNAV RAM
//   3. OV 36 FieldPropAnimController_Dynamic_Update: non-NULL &zero_fx32 frame ptr
//   4. OV 36 FindScriptActor(SCRIPT_ACTOR_SELF): return ScriptWork_GetParentActor
// ============================================================================

typedef uint32_t (*fn_u32_ptr_u16)(void*, uint16_t);
typedef void*    (*fn_strbuf_create)(uint32_t, uint32_t);
typedef void     (*fn_void_ptr_cptr)(void*, const void*);
typedef const uint16_t* (*fn_c16ptr_ptr)(void*);
typedef void     (*fn_void_ptr_u32_ptr)(void*, uint32_t, void*);

#define B2_GFL_FontGetCharWidth          ((fn_u32_ptr_u16)0x020231DDu)
#define B2_BmpWindow_GetSizeX            ((fn_u32_ptr)0x020484D9u)
#define B2_GFL_StringBufCreate           ((fn_strbuf_create)0x02048531u)
#define B2_GFL_StringBufLoadString       ((fn_void_ptr_cptr)0x02048615u)
#define B2_GFL_StringBufGetStringPtr     ((fn_c16ptr_ptr)0x020486F1u)

static void* battle_party_wrap_string(void* str, void* font, uint32_t maxWidth, uint32_t heapId) {
    if (!str || !font || maxWidth < 16u) {
        return str;
    }
    const uint16_t* src = B2_GFL_StringBufGetStringPtr(str);
    const uint16_t term = 0xFFFFu;
    const uint16_t cmdIdent = 0xF000u;
    const uint16_t chNewline = 0xFFFEu;

    uint32_t lineW = 0u;
    uint32_t needsWrap = 0u;
    const uint16_t* p = src;
    while (*p != term) {
        if (*p == cmdIdent) {
            p += 3u + p[2];
            continue;
        }
        if (*p == chNewline) {
            lineW = 0u;
            p++;
            continue;
        }
        lineW += B2_GFL_FontGetCharWidth(font, *p);
        if (lineW > maxWidth) {
            needsWrap = 1u;
            break;
        }
        p++;
    }
    if (!needsWrap) {
        return str;
    }

    uint16_t out[256];
    const uint32_t cap = 256u;
    uint32_t outLen = 0u;
    int32_t lastSpaceOut = -1;
    uint32_t widthAfterSpace = 0u;
    uint32_t curLineW = 0u;

    p = src;
    while (*p != term && outLen + 2u < cap) {
        if (*p == cmdIdent) {
            uint32_t cmdLen = 3u + p[2];
            for (uint32_t k = 0u; k < cmdLen && outLen + 2u < cap; ++k) {
                out[outLen++] = p[k];
            }
            p += cmdLen;
            continue;
        }
        uint16_t ch = (*p == chNewline) ? (uint16_t)' ' : *p;
        if (ch == (uint16_t)' ') {
            if (curLineW == 0u || (outLen > 0u && out[outLen - 1u] == (uint16_t)' ')) {
                p++;
                continue;
            }
            lastSpaceOut = (int32_t)outLen;
            widthAfterSpace = 0u;
            uint32_t cw = B2_GFL_FontGetCharWidth(font, ch);
            out[outLen++] = ch;
            curLineW += cw;
            p++;
            continue;
        }
        uint32_t cw = B2_GFL_FontGetCharWidth(font, ch);
        if (curLineW + cw > maxWidth && curLineW > 0u) {
            if (lastSpaceOut >= 0) {
                out[lastSpaceOut] = chNewline;
                curLineW = widthAfterSpace;
                lastSpaceOut = -1;
                widthAfterSpace = 0u;
            } else {
                out[outLen++] = chNewline;
                curLineW = 0u;
            }
        }
        out[outLen++] = ch;
        curLineW += cw;
        if (lastSpaceOut >= 0) {
            widthAfterSpace += cw;
        }
        p++;
    }
    out[outLen] = term;
    void* wrapped = B2_GFL_StringBufCreate(outLen + 1u, heapId);
    if (wrapped) {
        B2_GFL_StringBufLoadString(wrapped, out);
        B2_GFL_StrBufFree(str);
        return wrapped;
    }
    return str;
}

__attribute__((used))
void* c_hook_ov287_load_wrap_ability_desc(void* msgData, uint32_t abilityId, uint8_t* work) {
    void* str = B2_GFL_MsgDataLoadStrbufNew(msgData, abilityId);
    uint8_t* param = *(uint8_t**)work;
    void* font = *(void**)(param + 0x0Cu);
    uint32_t heapId = *(uint16_t*)(param + 0x10u);
    void* win = *(void**)(work + 0x1F80u);
    uint32_t maxWidth = B2_BmpWindow_GetSizeX(win) * 8u - 4u;
    return battle_party_wrap_string(str, font, maxWidth, heapId);
}

__attribute__((used))
void* c_hook_ov287_load_wrap_move_desc(void* msgData, uint32_t msgId, uint8_t* work, uint32_t windowIdx) {
    void* str = B2_GFL_MsgDataLoadStrbufNew(msgData, msgId);
    uint8_t* param = *(uint8_t**)work;
    void* font = *(void**)(param + 0x0Cu);
    uint32_t heapId = *(uint16_t*)(param + 0x10u);
    void* win = *(void**)(work + 0x1F70u + (windowIdx << 3));
    uint32_t maxWidth = B2_BmpWindow_GetSizeX(win) * 8u - 4u;
    return battle_party_wrap_string(str, font, maxWidth, heapId);
}

static void mem_fill8(void* dst, uint8_t val, uint32_t n) {
    uint8_t* d = (uint8_t*)dst;
    for (uint32_t i = 0u; i < n; ++i) {
        d[i] = val;
        __asm__ volatile("" ::: "memory");
    }
}

static void bb2_reset_ext_save_ram(void* sv, uint32_t markFresh) {
    // Matches BB2 v1.1.0 AL[4] @ 0x02203CF0..0x02203DA4 fresh-state initialization
    uint32_t* aux = (uint32_t*)0x022088C4u;
    uint32_t* ext = (uint32_t*)0x02209510u;
    aux[0x58u >> 2] += 1u; // load_generation++

    mem_fill8((void*)0x02209538u, 0u, 0x0080u); // B2DEXEXT header
    mem_fill8((void*)0x02209638u, 0u, 0x2722u); // B2DEXEXT payload
    mem_fill8((void*)0x0220C3B4u, 0u, 0x0180u);
    mem_fill8((void*)0x0220C29Cu, 0u, 0x0118u);
    aux[0] = 0u;
    aux[1] = 0u;
    mem_fill8((void*)0x022088CCu, 0u, 0x0040u);
    aux[0x48u >> 2] = 0u;
    aux[0x4Cu >> 2] = 0u;
    aux[0x50u >> 2] = 0u;
    aux[0x54u >> 2] = 0u;
    mem_fill8((void*)0x0220C11Cu, 0u, 0x0180u);
    mem_fill8((void*)0x0220BEDCu, 0u, 0x0240u);
    mem_fill8((void*)0x0220BE5Cu, 0u, 0x0080u);
    mem_fill8((void*)0x02208B04u, 0u, 0x0A0Cu); // B2DEXNAV RAM

    copy_bytes((void*)0x02209538u, (const void*)0x02207DB0u, 8u);   // "B2DEXEXT"
    ext[0x30u >> 2] = 0x00800001u;
    *(uint32_t*)0x02209544u = 0x000044E0u;
    *(uint32_t*)0x02209548u = 0x00001000u;
    copy_bytes((void*)0x0220955Cu, (const void*)0x02207DB8u, 16u);  // salt
    mem_fill8((void*)0x02209D62u, 0xFFu, 0x09A0u);

    if (markFresh) {
        ext[0x00u >> 2] = (uint32_t)sv;
        ext[0x1Cu >> 2] = 0x000044E0u;
        ext[0x0Cu >> 2] = 1u;
        ext[0x10u >> 2] = 0u;
        ext[0x08u >> 2] = 0u;
        ext[0x04u >> 2] = 2u;
    } else {
        ext[0x04u >> 2] = 0u;
        ext[0x08u >> 2] = 0u;
        ext[0x10u >> 2] = 0u;
    }
}

__attribute__((used))
void c_hook_save_init_new_game(void* sv) {
    bb2_reset_ext_save_ram(sv, 1u);
    ((fn_void_ptr)0x0203AD95u)(sv); // initSaveBlkCallbacks
}

__attribute__((used))
void c_hook_save_erase(void* saveCtrl) {
    ((fn_void_ptr)0x022043F9u)(saveCtrl); // BB2 v1.1.0 flash erase + SaveData_Erase
    bb2_reset_ext_save_ram((void*)0, 0u);
}

__attribute__((used))
void c_hook_g3d_set_anim_frame_zero(void* actor, uint32_t idx, void* framePtr) {
    int32_t zero = 0;
    ((fn_void_ptr_u32_ptr)0x020499E5u)(actor, idx, framePtr ? framePtr : &zero);
}

__attribute__((used))
void* c_hook_find_script_actor_self(void* env) {
    void* work = ((fn_ptr_ptr)0x02155185u)(env); // FieldScriptEnv_GetScriptWork
    if (!work) {
        return (void*)0;
    }
    return *(void**)((uint8_t*)work + 8u); // ScriptWork_GetParentActor
}

// ============================================================================
// Feature 9: In-Game Mega / Primal / Ultra / Gigantamax Pokédex Support
// Maps all 130 Mega forms to a/0/0/2[442] (entries) & a/0/0/2[450] (names)
// indices 1271..1400, self-gated on a/0/0/2[442] str_cnt >= 1401 (Layer 2a).
// ============================================================================

typedef uint32_t (*fn_u32_3u32)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*fn_u32_4u32)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void     (*fn_void_2ptr)(void*, void*);

#define B2_PokePara_IsShiny        ((fn_u32_ptr)0x0201CDADu)
#define B2_AL4_FormDescMsgId_Orig  ((fn_u32_3u32)0x021FE1CDu)
#define B2_AL4_RegDexForm_Orig     ((fn_void_2ptr)0x021FD275u)
#define B2_AL4_SetExtFormSeen      ((fn_u32_4u32)0x02204009u)
#define B2_AL4_FORM_COUNT_TBL      ((const uint16_t*)0x02205348u)

static uint8_t g_mega_dex_bank_state = 0u; // 0=unprobed, 1=base(1271), 2=mega(>=1401)

static int mega_dex_bank_ready(void) {
    if (g_mega_dex_bank_state == 0u) {
        uint16_t hdr[2];
        hdr[0] = 0u; hdr[1] = 0u;
        B2_ArcSys_ReadDataOffset(hdr, 2u, 442u, 0u, 4u);
        g_mega_dex_bank_state = (hdr[1] >= MEGA_DEX_MIN_BANK_CNT) ? 2u : 1u;
    }
    return g_mega_dex_bank_state == 2u;
}

static int mega_dex_find_slot(uint32_t species, uint32_t form) {
    if (species == 0u || species >= 2048u || form == 0u || form >= 16u) {
        return -1;
    }
    uint16_t key = (uint16_t)((species << 4) | form);
    for (uint32_t i = 0u; i < MEGA_DEX_COUNT; i++) {
        if (kMegaDexEntries[i] == key) {
            return (int)i;
        }
    }
    return -1;
}

__attribute__((used))
uint32_t c_hook_dex_get_form_count(uint32_t species) {
    uint32_t cnt = 0u;
    const uint16_t* tbl = B2_AL4_FORM_COUNT_TBL;
    for (uint32_t i = 0u; i < 84u; i++) {
        if (tbl[i * 2u] == species) {
            cnt = tbl[i * 2u + 1u];
            break;
        }
    }
    if (species > 0u && species < 2048u && mega_dex_bank_ready()) {
        for (uint32_t i = 0u; i < MEGA_DEX_COUNT; i++) {
            uint16_t entry = kMegaDexEntries[i];
            if ((uint32_t)(entry >> 4) == species) {
                uint32_t need = (uint32_t)(entry & 0xFu) + 1u;
                if (need > cnt) {
                    cnt = need;
                }
            }
        }
    }
    return cnt;
}

__attribute__((used))
uint32_t c_hook_dex_form_msg_id(uint32_t species, uint32_t form, uint32_t defaultId) {
    if (form > 0u && mega_dex_bank_ready()) {
        int slot = mega_dex_find_slot(species, form);
        if (slot >= 0) {
            return MEGA_DEX_BASE_MSG_ID + (uint32_t)slot;
        }
    }
    return B2_AL4_FormDescMsgId_Orig(species, form, defaultId);
}

__attribute__((used))
void c_dex_register_mega_seen(uint32_t species, uint32_t form, uint32_t isShiny) {
    if (form == 0u || !mega_dex_bank_ready()) {
        return;
    }
    if (mega_dex_find_slot(species, form) < 0) {
        return;
    }
    uint32_t fc = c_hook_dex_get_form_count(species);
    if (fc > form) {
        B2_AL4_SetExtFormSeen(species, fc, form, isShiny ? 1u : 0u);
    }
}

__attribute__((used))
void c_hook_dex_register_form(void* dex, void* mon) {
    B2_AL4_RegDexForm_Orig(dex, mon);
    if (mon == (void*)0 || !mega_dex_bank_ready()) {
        return;
    }
    if (B2_PokePara_GetParam(mon, 0x4Cu, 0u) != 0u) {
        return; // Egg
    }
    uint32_t species = B2_PokePara_GetParam(mon, 5u, 0u);
    uint32_t form    = B2_PokePara_GetParam(mon, 0x6Fu, 0u);
    if (form > 0u && mega_dex_find_slot(species, form) >= 0) {
        uint32_t isShiny = B2_PokePara_IsShiny(mon) ? 1u : 0u;
        c_dex_register_mega_seen(species, form, isShiny);
    }
}
