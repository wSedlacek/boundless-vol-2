#include "bw2_addrs.h"
#include "difficulty_picker.h"

BW2_THUMB(B2_BattleClient_LoadAIItems, fn_void_ptr);
BW2_THUMB(B2_BattleSetup_GetBattleType, fn_u32_ptr);

// ============================================================================
// Feature: Difficulty-Driven Rules, Vol. II Edge EXP Level Caps, TR3D Trainer Overrides
//          & Collection Options Flags Override
//   - Easy Mode (0):      Level caps OFF; Shift/Set choice (defaults to Set via
//                         Config_Init ARM9 patch); battle items ON.
//   - Normal Mode (1):    Vol. I keeps Base BB2 v1.1.0 level caps (Unova 15..74,
//                         no Johto cap override, no Edge EXP); Vol. II enables
//                         full-game Edge EXP level caps (Unova -> Johto -> Red,
//                         major boss Aces +1 above cap); Forced Set; no Battle
//                         Bag items in Trainer battles.
//   - Challenge Mode (2): Shares the same cap rules as Normal (Base caps without
//                         Edge EXP in Vol. I; full-game Edge EXP caps in Vol. II
//                         so native +1..+4 zone bonus levels sit above the cap);
//                         Forced Set; no Battle Bag items in Trainer battles.
//   - TR3D Overrides:     a/0/9/2[1329] 3-difficulty Nature/IV/EV/Shiny overrides +
//                         dynamic nonlinear Act II Johto Gym scaling & Black Tower clamp.
// ============================================================================

BW2_THUMB(B2_OV167_BattleMon_GetLevel, fn_u32_ptr_u32);
BW2_THUMB(B2_AL4_TrainerParty_Orig, fn_void_u32_ptr_u32);

uint32_t bb2_get_difficulty_mode(void) {
    void* sd = B2_SAVEDATA_GLOBAL_PTR;
    if (!sd) return 1u;
    void* ks = B2_SaveData_GetKeySystem(sd);
    if (!ks) return 1u;
    return B2_KeySystem_GetDifficulty(ks);
}

static uint16_t s_tr3d_count = 0xFFFFu; // 0xFFFF=unknown, 0=Vol. I, 1272=Vol. II

static uint32_t bb2_get_tr3d_count(void) {
    if (s_tr3d_count == 0xFFFFu) {
        uint32_t hdr[4];
        hdr[0] = 0u; hdr[1] = 0u;
        B2_ArcSys_ReadDataOffset(hdr, 0x5Cu, 1329u, 0u, 16u);
        s_tr3d_count = (uint16_t)((hdr[0] == 0x44335254u) ? ((hdr[1] >> 16) & 0xFFFFu) : 0u);
    }
    return (uint32_t)s_tr3d_count;
}

static uint32_t bb2_is_vol2_layer(void) {
    return bb2_get_tr3d_count() > 0u;
}

static uint32_t count_johto_badges(void* ev) {
    uint32_t jb = 0u;
    for (uint32_t f = 0x3F62u; f <= 0x3F69u; ++f) {
        if (B2_EventWork_CheckFlag(ev, f)) ++jb;
    }
    return jb;
}

// Vol. II Johto smooth +2 ladder: Chuck 66 -> Jasmine 68 -> Morty 70 -> Falkner 72 -> Bugsy 74 -> Pryce 76 -> Whitney 78 -> Clair & Radio Tower 80 -> Act III / Lance 90
static const uint8_t kJohtoVol2Caps[9] = { 66u, 68u, 70u, 72u, 74u, 76u, 78u, 80u, 90u };

__attribute__((used))
uint32_t c_hook_get_difficulty_level_cap(void) {
    uint32_t diff = bb2_get_difficulty_mode();
    if (diff == 0u) return 0u; // Easy Mode: level caps OFF
    if (!bb2_is_vol2_layer()) {
        // Vol. I keeps Base Boundless Black 2 v1.1.0 level caps verbatim (no Johto cap override).
        return B2_GetActiveLevelCap();
    }
    void* sd = B2_SAVEDATA_GLOBAL_PTR;
    void* ev = sd ? B2_SaveData_GetEventWork(sd) : (void*)0;
    // Flag 0x0960 = Unova Hall of Fame (Post-Unova Champion); keeps Vol. II Level Caps ON through Johto & Mt. Silver!
    if (ev && B2_EventWork_CheckFlag(ev, 0x0960u)) {
        // Flag 0x3211 = Mt. Silver Red defeated (trainer 834) -> Lv 100 post-final-boss cap
        if (B2_EventWork_CheckFlag(ev, 0x3211u)) return 100u;
        // Flag 0x352B = Johto Hall of Fame (scr_1693, checked by Mt. Silver gate scr_1695) -> Red cap 95 (shared Normal & Challenge)
        if (B2_EventWork_CheckFlag(ev, 0x352Bu)) return 95u;
        uint32_t jb = count_johto_badges(ev);
        // Normal & Challenge share the exact same player cap (66..80, VR 87, Lance 90) so Challenge +4 enemy bonus levels stay above the cap!
        uint32_t jcap = (uint32_t)kJohtoVol2Caps[jb];
        // Work 0x5182 >= 1 = Johto Victory Road Silver #3 (tr_1260, Ace Lv 88) defeated -> Indigo Plateau cap 90!
        if (jb >= 8u) {
            uint16_t* vr_done = B2_EventWork_GetWorkPtr(ev, 0x5182u);
            if (!vr_done || *vr_done == 0u) jcap = 87u;
        }
        return jcap;
    }

    uint32_t cap = B2_GetActiveLevelCap();
    static const uint8_t kUnovaBase[8]  = { 15u, 21u, 28u, 34u, 38u, 45u, 53u, 58u };
    static const uint8_t kUnovaVol2[8] = { 13u, 18u, 24u, 30u, 35u, 41u, 47u, 52u };
    for (uint32_t i = 0u; i < 8u; ++i) {
        if (cap == (uint32_t)kUnovaBase[i]) {
            // Normal & Challenge share kUnovaVol2[i] so Challenge +1..+4 native zone offsets sit above the player's cap!
            return (uint32_t)kUnovaVol2[i];
        }
    }
    // Flag 0x0375 = Ghetsis defeated: Lv 57 for Colress/Ghetsis -> Lv 62 for E4/Iris (shared Normal & Challenge)
    return (cap == 74u && ev && !B2_EventWork_CheckFlag(ev, 0x0375u)) ? 57u : 62u;
}

__attribute__((used))
uint32_t c_hook_clamp_battle_exp_edge(uint8_t* btlMon, uint32_t paramId, uint32_t* expGainPtr) {
    uint32_t level = B2_OV167_BattleMon_GetLevel(btlMon, paramId);
    uint32_t cap = c_hook_get_difficulty_level_cap();
    if (cap == 0u || cap >= 100u) {
        return level;
    }
    uint32_t edge = bb2_is_vol2_layer();
    if (level >= cap + edge) {
        return 100u;
    }
    uint16_t species = *(uint16_t*)(btlMon + 0x0Cu);
    uint8_t  form    = *(uint8_t*)(btlMon + 0x141u);
    uint32_t capExp  = B2_PML_UtilGetPkmLvExp(species, form, cap + edge) - edge;
    uint32_t curExp  = *(uint32_t*)(btlMon + 0x08u);
    if (curExp >= capExp) {
        return 100u;
    }
    uint32_t maxGain = capExp - curExp;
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
    uint32_t edge = bb2_is_vol2_layer();
    uint32_t capExp = B2_PML_UtilGetPkmLvExp(species, form, cap + edge) - edge;
    uint32_t curExp = *(uint32_t*)(pkm + 0x08u);
    uint32_t ceilExp = (curExp > capExp) ? curExp : capExp;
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
    if (bb2_get_difficulty_mode() != 0u) {
        return 1u; // Normal & Challenge Mode: force Set battle style
    }
    // Easy Mode: honor Options (New Game defaults to Set; player may still pick Shift)
    return B2_Config_GetBattleStyle(config);
}

// Normal & Challenge Mode: disable Battle Bag items in Trainer battles (Easy allows items; Wild allows Poké Balls)
__attribute__((used))
void c_hook_challenge_no_battle_items(void* client) {
    // Call original OV 167 helper (0x021B91B0) called from BattleClient_Create @ 0x021B17C6
    B2_BattleClient_LoadAIItems(client);
    // Restrict strictly to human player clients (client->clientType @ +0x1AF == 0; AI clients == 1 stay untouched)
    if (bb2_get_difficulty_mode() != 0u && client != (void*)0 && *((uint8_t*)client + 0x1AFu) == 0u) {
        void* main_mod = *(void**)client;
        // BattleMain_GetCompetitor(main_mod): 0=Wild, 1=Trainer, 2=Subway, 3=Comm
        if (main_mod != (void*)0 && B2_BattleSetup_GetBattleType(main_mod) == 1u) {
            *((uint8_t*)client + 0x1B2u) = 1u; // Native client->noItemFlag = 1
        }
    }
}

// 3-Difficulty Trainer Nature / IV / EV / Shiny Override (a/0/9/2[1329] 'TR3D')
// Header (16 B): u32 magic ('TR3D'), u16 version (1), u16 trainer_count (0 in Base, 1272 in Vol. II), u32 stride (288), u32 rsv
// Body: trainer_count * 3 tiers (0=Easy, 1=Normal, 2=Challenge) * 6 slots * 16 B:
//   [0]=flags (bit0=Nature, bit1=IVs, bit2=EVs, bit3=Shiny), [1]=nature, [2..7]=ivs[6], [8..13]=evs[6], [14..15]=pad
__attribute__((used))
void c_hook_trainer_party_difficulty(uint32_t trainerId, void* pokeParty, uint32_t heapId) {
    if (trainerId >= bb2_get_tr3d_count()) {
        B2_AL4_TrainerParty_Orig(trainerId, pokeParty, heapId);
        return;
    }
    // TR3D slot zero stores an optional party source in its two reserved bytes.
    // Only the party loader sees it. AI, flags and prizes use the map trainer.
    uint32_t diff = bb2_get_difficulty_mode();
    if (diff > 2u) diff = 1u;
    uint8_t slots[96];
    B2_ArcSys_ReadDataOffset(slots, 0x5Cu, 1329u, 16u + (trainerId * 3u + diff) * 96u, 96u);

    uint32_t source = slots[14] | ((uint32_t)slots[15] << 8);
    B2_AL4_TrainerParty_Orig(diff == 2u && source >= 871u && source <= 999u
                             ? source : trainerId, pokeParty, heapId);

    // 3. Dynamic Level Scaling for ALL Nonlinear Johto Act II Gyms, Routes, Dungeons, Rocket HQ, Lyra & Silver #2
    int32_t j_lv_delta = 0;
    if (trainerId >= 1002u && trainerId <= 1266u) {
        // Columns: { lo_tid, hi_tid, base_cap } for every Chapter 12 (Act II, 3..7 Johto Badges) trainer.
        // Excludes Act I (0..2 badges: Chuck/Jasmine/Morty/Olivine/Cianwood/Ecruteak/Silver #1/Lyra #1)
        // and Act III (8+ badges: Route 26/27/Dragon's Den 1187..1201, Lysandre 1235..1236, E4/Lance, VR/Mt. Silver).
        // Shifting every slot by kJohtoVol2Caps[eff_jb] - base_cap preserves each Gym Leader's +1 Ace bonus in any order.
        static const uint16_t kAct2Gyms[18][3] = {
            { 1002u, 1010u, 72u }, // Routes 32/34/35/36 Act II early trainers (excl. Act I Route 37 tr_1011/1013/1014/1074)
            { 1016u, 1016u, 74u }, // Route 46 Act II trainer
            { 1018u, 1021u, 74u }, // Route 42/43 & Lake of Rage trainers
            { 1023u, 1027u, 78u }, // Route 44 Elites (Lois, Phil, Edgar, Cybil, Allen)
            { 1075u, 1081u, 72u }, // Sprout Tower (Sages + Elder Li; excl. Act I Route 37 tr_1074)
            { 1084u, 1103u, 72u }, // Violet Gym (Falkner + 2) + Route 32 / Union Cave / Route 33
            { 1104u, 1108u, 74u }, // Azalea Gym (Bugsy + 4 incl. Twins tr_1107)
            { 1109u, 1112u, 72u }, // Slowpoke Well Team Flare & Admin Mable (excl. tr_1113 Act I Lyra)
            { 1114u, 1117u, 72u }, // Slowpoke Well Team Rocket
            { 1118u, 1136u, 74u }, // Route 34 / 35 / National Park / Route 36
            { 1137u, 1141u, 78u }, // Goldenrod Gym (Whitney + 4)
            { 1142u, 1147u, 74u }, // Goldenrod Tunnel & Team Flare Admin Bryony
            { 1148u, 1185u, 76u }, // Mahogany Gym (Pryce + 5) + Routes 42/43/44/45 + Mahogany Rocket HQ + Xerosic/Calem/Aliana
            { 1205u, 1234u, 80u }, // Lake of Rage Rocket HQ / Proton + Blackthorn Gym (Clair + 5) + Radio Tower Grunts/Bryony
            { 1240u, 1241u, 76u }, // Route 46 Camper Ted & Picnicker Erin
            { 1244u, 1251u, 80u }, // Silver #2, Underground Grunts & Blackthorn Lyra (excl. Act III Bell Tower tr_1252/1253)
            { 1256u, 1259u, 76u }, // Mt. Mortar & Black Belt Kiyo
            { 1263u, 1266u, 76u }, // Route 47 / 48 coastal trainers
        };
        uint32_t base_cap = 0u;
        for (uint32_t g = 0u; g < 18u; ++g) {
            if (trainerId >= kAct2Gyms[g][0] && trainerId <= kAct2Gyms[g][1]) {
                base_cap = kAct2Gyms[g][2];
                break;
            }
        }
        if (base_cap != 0u) {
            void* sd = B2_SAVEDATA_GLOBAL_PTR;
            void* ev = sd ? B2_SaveData_GetEventWork(sd) : (void*)0;
            if (ev && B2_EventWork_CheckFlag(ev, 0x0960u)) {
                uint32_t jb = count_johto_badges(ev);
                if (jb >= 3u) {
                    // Clamp jb >= 8 to 7 (Cap 80) so skipped Act II trainers never snap back to delta=0 post-8th-badge.
                    uint32_t eff_jb = (jb > 7u) ? 7u : jb;
                    j_lv_delta = (int32_t)kJohtoVol2Caps[eff_jb] - (int32_t)base_cap;
                }
            }
        }
    }

    // 3b. Dynamic Cap Clamp for Unova Postgame Black Tower / White Treehollow Boss Trainers (tr_183..202, 504..505)
    // Preserve Challenge Mode's native +4 zone bonus above the shared cap (up to Lv 100).
    uint32_t bt_cap = ((trainerId - 183u) <= 19u || (trainerId - 504u) <= 1u)
        ? c_hook_get_difficulty_level_cap() : 0u;
    if (bt_cap != 0u && diff == 2u) {
        bt_cap += 4u;
        if (bt_cap > 100u) bt_cap = 100u;
    }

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

// Default Collection option flags for uninitialized saves:
// - 0x1F21 (BATTLE INFO + HARDLOCKED + FAST BATTLES ON, bit 11 = 1 -> 3D BACKDROPS OFF)
//   for Definitive 3D backgrounds.
// - Patched to 0x1721 (bit 11 = 0 -> 3D BACKDROPS ON by default) when BOUNDLESS_LOCAL_EXTENSION
//   overrides the 3D backgrounds.
__attribute__((used))
const uint32_t BB2_DEFAULT_OPT_FLAGS = 0x1F21u;

// Replaces Collection AL[6] @ 0x02232088 (Collection_GetOptionFlags):
// - Uninitialized saves default to BB2_DEFAULT_OPT_FLAGS (BATTLE INFO + SHINY SPARKLE/DEXNAV/ODDS ON;
//   bit 11 controls 3D BACKDROPS default: 1 = OFF for Definitive, 0 = ON for local override).
// - Initialized saves mask off bits 6..9 (COLOR THEME storage) and always force bits 8, 9 & 10 ON.
// - Bit 4 (Collection fast overworld) is always cleared. FAST BATTLES is bit 5 only.
__attribute__((used))
uint32_t c_hook_collection_get_option_flags(void) {
    uint16_t* cfg = bb2_get_config_ptr();
    uint32_t flags = *(const volatile uint32_t*)&BB2_DEFAULT_OPT_FLAGS;
    if (cfg) {
        uint16_t raw = cfg[1];
        if ((raw & 7u) == 1u) {
            flags = (((uint32_t)raw >> 3) & ~((0xFu << 6) | (1u << 4))) | (1u << 8) | (1u << 9) | (1u << 10);
        }
    }
    return flags;
}

typedef void* (*fn_arc_load_data_3)(uint32_t arc_id, uint32_t file_id, uint32_t heap_id);
BW2_THUMB(B2_ArcTool_LoadData_3, fn_arc_load_data_3);

// Hooks Definitive Edition's OV 168 @ 0x021DEEE8 (a/1/5/1 table load in BattleViewEffect_Init):
// selects a/1/5/1[3] when the unified 3D BACKDROPS option (bit 11 inverted) is ON,
// or a/1/5/1[4] (classic 2D backgrounds) when OFF.
__attribute__((used))
void* c_hook_def_3d_bg_arc_load(uint32_t arc_id, uint32_t file_id, uint32_t heap_id) {
    (void)file_id;
    uint32_t flags = c_hook_collection_get_option_flags();
    uint32_t target = (flags & (1u << 11)) ? 4u : 3u;
    return B2_ArcTool_LoadData_3(arc_id, target, heap_id);
}

// ============================================================================
// Always-on Memory Link & Save-Tied New Game Difficulty Picker (OV 162)
//   - Memory Link is always active on all volumes; if no BW1 save was linked,
//     player name/gender fall back to canonical Hilbert (Male).
//   - Difficulty is chosen on New Game from the Start Menu and applied to RAM
//     SaveControl in NewGame_Exit without writing flash, so starting a New Game
//     without saving never modifies an existing save's difficulty.
//   - TODO: Explore how to handle Black City / White Forest switching now that
//     Unova Link's Key System is removed.
// ============================================================================

typedef struct {
    uint32_t id;
    uint16_t name[8];
    uint8_t  gender;
    uint8_t  version;
    uint8_t  linked;
    uint8_t  pad;
} B2MemoryLinkPlayer;

__attribute__((used))
uint32_t c_hook_memory_link_get_gender(const void* link, uint32_t index) {
    if (link && index < 3u) {
        const B2MemoryLinkPlayer* p = &((const B2MemoryLinkPlayer*)link)[index];
        if (p->linked) {
            return (uint32_t)p->gender;
        }
    }
    return BB2_DEFAULT_MEMORY_LINK_GENDER;
}

__attribute__((used))
const uint16_t* c_hook_memory_link_get_name(const void* link, uint32_t index) {
    if (link && index < 3u) {
        const B2MemoryLinkPlayer* p = &((const B2MemoryLinkPlayer*)link)[index];
        if (p->linked && p->name[0] != 0u && p->name[0] != 0xFFFFu) {
            return p->name;
        }
    }
    return kBb2DefaultMemoryLinkName;
}

typedef void* (*fn_bmpwin_create_dyn)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
typedef void  (*fn_printq_print_color_dr)(void*, void*, uint32_t, uint32_t, void*, void*, uint32_t);
typedef void  (*fn_ov162_draw_frame)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
typedef void  (*fn_ov162_set_item_pal)(void*, uint32_t, int32_t, uint32_t);
typedef int32_t (*fn_ov162_get_screen_row)(void*, int32_t);
typedef void  (*fn_bg_move_req)(uint32_t, uint32_t, int32_t);

BW2_THUMB(B2_BmpWindow_CreateDynamic_DR, fn_bmpwin_create_dyn);
BW2_THUMB(B2_BmpWindow_FlushMap_DR, fn_void_ptr);
BW2_THUMB(B2_BmpWindow_FlushChar_DR, fn_void_ptr);
BW2_THUMB(B2_PrintQueue_Main_DR, fn_void_ptr);
BW2_THUMB(B2_PrintQueue_IsEmpty_DR, fn_u32_ptr);
BW2_THUMB(B2_PrintQueue_IsBmpQueued_DR, fn_u32_2ptr);
BW2_THUMB(B2_PrintQueue_PrintColor_DR, fn_printq_print_color_dr);
BW2_THUMB(B2_BGSystem_QueueScriptLoad_DR, fn_void_u32);
BW2_THUMB(B2_BGSystem_MoveBGRequest_DR, fn_bg_move_req);
BW2_THUMB(B2_OV162_OpenNewGameWarning, fn_void_ptr);
BW2_THUMB(B2_OV162_CloseNotice, fn_void_ptr_u32);
BW2_THUMB(B2_OV162_DrawFrame, fn_ov162_draw_frame);
BW2_THUMB(B2_OV162_SetItemActorsVisible, fn_void_ptr_u32);
BW2_THUMB(B2_OV162_SetItemPalette, fn_ov162_set_item_pal);
BW2_THUMB(B2_OV162_GetScreenRow, fn_ov162_get_screen_row);
BW2_THUMB(B2_OV162_WipeOut, fn_u32_ptr_u32);
BW2_THUMB(B2_OV162_NewGame_ImportOutside, fn_void_ptr);

static uint8_t s_new_game_difficulty = BB2_DIFFICULTY_NORMAL;
static uint8_t s_diff_cursor = BB2_DIFFICULTY_NORMAL;

static void start_menu_print_ascii(uint8_t* work, uint32_t x, uint32_t y, const char* text, uint32_t color) {
    uint16_t utf16[96];
    uint32_t n = 0u;
    while (text[n] != '\0' && n < 95u) {
        utf16[n] = (text[n] == '\n') ? 0xFFFEu : (uint16_t)(uint8_t)text[n];
        n++;
    }
    utf16[n] = 0xFFFFu;
    void* str = B2_GFL_StringBufCreate(n + 2u, 0x0Bu);
    B2_GFL_StringBufLoadString(str, utf16);
    void* win = *(void**)(work + 0x13Cu);
    void* bmp = B2_BmpWindow_GetBitmap(win);
    void* pq = *(void**)(work + 0x84u);
    void* font = *(void**)(work + 0x74u);
    B2_PrintQueue_PrintColor_DR(pq, bmp, x, y, str, font, color);
    work[0x140u] = 1u;
    B2_GFL_StrBufFree(str);
}

static void start_menu_redraw_diff_picker(uint8_t* work) {
    void* win = *(void**)(work + 0x13Cu);
    B2_GFL_BitmapFill(B2_BmpWindow_GetBitmap(win), 0u);
    start_menu_print_ascii(work, 0u, 0u, BB2_DIFFICULTY_PICKER_TITLE, 0x14C0u);
    for (uint32_t i = 0u; i < BB2_DIFFICULTY_COUNT; i++) {
        uint32_t col = (i == (uint32_t)s_diff_cursor) ? 0x14C0u : 0x0440u;
        if (i == (uint32_t)s_diff_cursor) {
            start_menu_print_ascii(work, 0u, 24u + i * 40u, ">", col);
        }
        start_menu_print_ascii(work, 10u, 24u + i * 40u, kBb2DifficultyNames[i], col);
        start_menu_print_ascii(work, 10u, 40u + i * 40u, kBb2DifficultyNotes[i], 0x0440u);
    }
    start_menu_print_ascii(work, BB2_DIFFICULTY_PICKER_FOOTER_X, 142u, BB2_DIFFICULTY_PICKER_FOOTER, 0x0440u);
    B2_BmpWindow_FlushMap_DR(win);
    B2_BGSystem_QueueScriptLoad_DR(0u);
}

static void start_menu_open_diff_picker(uint8_t* work) {
    *(void**)(work + 0x13Cu) = B2_BmpWindow_CreateDynamic_DR(
        0u,
        BB2_DIFFICULTY_PICKER_WIN_X,
        BB2_DIFFICULTY_PICKER_WIN_Y,
        BB2_DIFFICULTY_PICKER_WIN_W,
        BB2_DIFFICULTY_PICKER_WIN_H,
        5u,
        1u);
    start_menu_redraw_diff_picker(work);
    B2_OV162_DrawFrame(32u, 1u, 32u, 22u, 2u);
    B2_BGSystem_MoveBGRequest_DR(1u, 0u, 256);
    B2_BGSystem_MoveBGRequest_DR(1u, 3u, 0);
    B2_BGSystem_MoveBGRequest_DR(2u, 0u, 256);
    B2_BGSystem_MoveBGRequest_DR(2u, 3u, 0);
    B2_OV162_SetItemActorsVisible(work, 0u);
}

static uint32_t start_menu_cancel_to_select(uint8_t* work) {
    B2_Snd_PlaySE(0x0551u); // SEQ_SE_CANCEL1
    B2_OV162_CloseNotice(work, 0u);
    int32_t row = B2_OV162_GetScreenRow(work, (int32_t)(int8_t)work[0x180u]);
    uint8_t item = work[0x170u + work[0x179u]];
    B2_OV162_SetItemPalette(work, item, row, 2u); // ITEM_PALETTE_SELECTED
    work[0x17Bu] = 0u;
    return 5u; // STATE_SELECT
}

__attribute__((used))
uint32_t c_hook_start_menu_new_game(void* workPtr) {
    uint8_t* work = (uint8_t*)workPtr;
    void* pq = *(void**)(work + 0x84u);
    uint8_t seq = work[0x17Bu];

    if (seq == 0u) {
        if (work[0x170u] == 1u) { // items[0] == ITEM_NEW_GAME (no existing save)
            work[0x17Bu] = 3u;
        } else {
            B2_OV162_OpenNewGameWarning(work);
            work[0x17Bu] = 1u;
        }
    } else if (seq == 1u) {
        if (B2_PrintQueue_IsEmpty_DR(pq) == 1u) {
            work[0x17Bu] = 2u;
        }
    } else if (seq == 2u) {
        uint32_t keys = B2_GCTX_HIDGetPressedKeys();
        if (keys & 1u) { // PAD_BUTTON_A
            B2_Snd_PlaySE(0x054Cu); // SEQ_SE_DECIDE1
            B2_OV162_CloseNotice(work, 0u);
            work[0x17Bu] = 3u;
        } else if (keys & 2u) { // PAD_BUTTON_B
            return start_menu_cancel_to_select(work);
        }
    } else if (seq == 3u) {
        s_diff_cursor = BB2_DIFFICULTY_NORMAL;
        start_menu_open_diff_picker(work);
        work[0x17Bu] = 4u;
    } else if (seq == 4u) {
        if (B2_PrintQueue_IsEmpty_DR(pq) == 1u) {
            work[0x17Bu] = 5u;
        }
    } else if (seq == 5u) {
        uint32_t keys = B2_GCTX_HIDGetPressedKeys();
        if (keys & (0x40u | 0x80u)) { // PAD_KEY_UP | PAD_KEY_DOWN
            s_diff_cursor = bb2_difficulty_picker_step(s_diff_cursor, (keys & 0x40u) ? -1 : 1);
            B2_Snd_PlaySE(0x0548u); // SEQ_SE_SELECT1
            start_menu_redraw_diff_picker(work);
            work[0x17Bu] = 4u;
        } else if (keys & 1u) { // PAD_BUTTON_A
            B2_Snd_PlaySE(0x054Cu); // SEQ_SE_DECIDE1
            s_new_game_difficulty = s_diff_cursor;
            B2_OV162_CloseNotice(work, 1u);
            work[0x17Au] = 1u; // ITEM_NEW_GAME
            work[0x17Bu] = 0u; // FREE_BEGIN
            return B2_OV162_WipeOut(work, 1u); // STATE_FREE
        } else if (keys & 2u) { // PAD_BUTTON_B
            return start_menu_cancel_to_select(work);
        }
    }

    B2_PrintQueue_Main_DR(pq);
    if (work[0x140u] != 0u) {
        void* win = *(void**)(work + 0x13Cu);
        if (!B2_PrintQueue_IsBmpQueued_DR(pq, B2_BmpWindow_GetBitmap(win))) {
            B2_BmpWindow_FlushChar_DR(win);
            work[0x140u] = 0u;
        }
    }
    return 8u; // STATE_NEW_GAME
}

__attribute__((used))
void c_hook_new_game_apply_difficulty(void* save) {
    B2_OV162_NewGame_ImportOutside(save);
    if (save) {
        void* ks = B2_SaveData_GetKeySystem(save);
        if (ks) {
            uint8_t diff = (s_new_game_difficulty <= BB2_DIFFICULTY_CHALLENGE)
                ? s_new_game_difficulty : BB2_DIFFICULTY_NORMAL;
            B2_KeySystem_SetDifficulty(ks, (uint32_t)diff);
        }
    }
}
