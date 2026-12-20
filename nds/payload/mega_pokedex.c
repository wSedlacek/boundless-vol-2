#include "bw2_addrs.h"
#include "mega_dex_table.h"

// ============================================================================
// Feature: In-Game Mega / Primal / Ultra / Gigantamax Pokédex Support (AL[4])
// Maps all 130 Mega forms to a/0/0/2[442] (entries) & a/0/0/2[450] (names)
// indices 1271..1400, self-gated on a/0/0/2[442] str_cnt >= 1401 (Layer 2).
// ============================================================================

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
