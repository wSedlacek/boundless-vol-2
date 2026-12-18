#include "bw2_addrs.h"

// ============================================================================
// Feature: Difficulty-Driven Rules, Edge EXP Level Caps, TR3D Trainer Overrides
//          & Collection Options Flags Override
//   - Easy Mode (0):      Level caps OFF; Shift/Set choice (defaults to Set via
//                         Config_Init ARM9 patch); battle items ON.
//   - Normal Mode (1):    Full-game Edge EXP level caps ON (Unova -> Johto -> Red);
//                         Forced Set battle style; no Battle Bag items in Trainer battles.
//   - Challenge Mode (2): Full-game Edge EXP level caps ON (+1..+4 native zone offsets
//                         in Redux); Forced Set; no Battle Bag items in Trainer battles.
//   - TR3D Overrides:     a/0/9/2[1329] 3-difficulty Nature/IV/EV/Shiny overrides +
//                         dynamic nonlinear Act II Johto Gym scaling & Black Tower clamp.
// ============================================================================

#define B2_OV167_BattleMon_GetLevel     ((fn_u32_ptr_u32)0x021BB1B5u)
#define B2_AL4_TrainerParty_Orig        ((fn_void_u32_ptr_u32)0x02216AB9u)

uint32_t bb2_get_difficulty_mode(void) {
    void* sd = B2_SAVEDATA_GLOBAL_PTR;
    if (!sd) return 1u;
    void* ks = B2_SaveData_GetKeySystem(sd);
    if (!ks) return 1u;
    return B2_KeySystem_GetDifficulty(ks);
}

static uint16_t s_tr3d_count = 0xFFFFu; // 0xFFFF=unknown, 0=Base Enhanced, 1272=Redux

static uint32_t bb2_get_tr3d_count(void) {
    if (s_tr3d_count == 0xFFFFu) {
        uint32_t hdr[4];
        hdr[0] = 0u; hdr[1] = 0u;
        B2_ArcSys_ReadDataOffset(hdr, 0x5Cu, 1329u, 0u, 16u);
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
    uint32_t diff = bb2_get_difficulty_mode();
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
    uint16_t species = *(uint16_t*)(btlMon + 0x0Cu);
    uint8_t  form    = *(uint8_t*)(btlMon + 0x141u);
    uint32_t edgeExp = B2_PML_UtilGetPkmLvExp(species, form, cap + 1u) - 1u;
    uint32_t curExp  = *(uint32_t*)(btlMon + 0x08u);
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
    uint32_t curExp = *(uint32_t*)(pkm + 0x08u);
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
    ((fn_void_ptr)0x021B91B1u)(client);
    // Restrict strictly to human player clients (client->clientType @ +0x1AF == 0; AI clients == 1 stay untouched)
    if (bb2_get_difficulty_mode() != 0u && client != (void*)0 && *((uint8_t*)client + 0x1AFu) == 0u) {
        void* main_mod = *(void**)client;
        // BattleMain_GetCompetitor(main_mod): 0=Wild, 1=Trainer, 2=Subway, 3=Comm
        if (main_mod != (void*)0 && ((fn_u32_ptr)0x0219BED5u)(main_mod) == 1u) {
            *((uint8_t*)client + 0x1B2u) = 1u; // Native client->noItemFlag = 1
        }
    }
}

// 3-Difficulty Trainer Nature / IV / EV / Shiny Override (a/0/9/2[1329] 'TR3D')
// Header (16 B): u32 magic ('TR3D'), u16 version (1), u16 trainer_count (0 in Base, 1272 in Redux), u32 stride (288), u32 rsv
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
    B2_AL4_TrainerParty_Orig(diff == 2u && source >= 871u && source <= 930u
                             ? source : trainerId, pokeParty, heapId);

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
// - Bit 4 (Collection fast overworld) is always cleared. FAST BATTLES is bit 5 only.
__attribute__((used))
uint32_t c_hook_collection_get_option_flags(void) {
    uint16_t* cfg = bb2_get_config_ptr();
    uint32_t flags = 0x1700u;
    if (cfg) {
        uint16_t raw = cfg[1];
        if ((raw & 7u) == 1u) {
            flags = (((uint32_t)raw >> 3) & ~((0xFu << 6) | (1u << 4))) | (1u << 8) | (1u << 9) | (1u << 10);
        }
    }
    return flags;
}
