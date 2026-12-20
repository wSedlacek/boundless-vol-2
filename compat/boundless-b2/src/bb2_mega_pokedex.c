#include "bb2_mega_pokedex.h"
#include "bb2_ext_save.h"

#include "types.h"
#include "constants/arc.h"
#include "gfl/archive/archive_arc_tool.h"

#define MEGA_DEX_BASE_MSG_ID  1271u
#define MEGA_DEX_COUNT        130u
#define MEGA_DEX_MIN_BANK_CNT 1401u

/* Exact 1:1 mapping from (rom_species << 4) | form -> a/0/0/2[442, 450] slot (1271 + idx). */
static const uint16_t kMegaDexEntries[MEGA_DEX_COUNT] = {
    0x0031u, 0x0032u, 0x0061u, 0x0062u, 0x0063u, 0x0091u, 0x0092u, 0x00C1u,
    0x00F1u, 0x0121u, 0x019Fu, 0x01A2u, 0x01A3u, 0x0241u, 0x0343u, 0x0411u,
    0x0441u, 0x0471u, 0x0502u, 0x05E1u, 0x05E2u, 0x0631u, 0x0731u, 0x0791u,
    0x07F1u, 0x0821u, 0x0831u, 0x0851u, 0x08E1u, 0x08F1u, 0x0951u, 0x0961u,
    0x0962u, 0x09A1u, 0x0A01u, 0x0B51u, 0x0D01u, 0x0D41u, 0x0D61u, 0x0E31u,
    0x0E51u, 0x0F81u, 0x0FE1u, 0x1011u, 0x1041u, 0x11A1u, 0x12E1u, 0x12F1u,
    0x1321u, 0x1341u, 0x1361u, 0x13F1u, 0x1431u, 0x14E1u, 0x1621u, 0x1661u,
    0x1671u, 0x1672u, 0x16A1u, 0x1751u, 0x1781u, 0x17C1u, 0x17D1u, 0x17E1u,
    0x17F1u, 0x1801u, 0x18E1u, 0x1AC1u, 0x1BD1u, 0x1BD2u, 0x1C01u, 0x1C02u,
    0x1CC1u, 0x1DB1u, 0x1DE1u, 0x1E51u, 0x1EB1u, 0x1F41u, 0x2121u, 0x2131u,
    0x2211u, 0x2301u, 0x2391u, 0x25C1u, 0x2611u, 0x26F1u, 0x32B1u, 0x32E1u,
    0x2C81u, 0x3221u, 0x2CD6u, 0x3642u, 0x3643u, 0x3301u, 0x3B41u, 0x2E21u,
    0x39A1u, 0x3F05u, 0x3C71u, 0x38C1u, 0x2E61u, 0x3B21u, 0x41E3u, 0x3F51u,
    0x4081u, 0x4161u, 0x3DB1u, 0x3901u, 0x3DE1u, 0x2F51u, 0x3791u, 0x2E81u,
    0x3121u, 0x31B1u, 0x33E2u, 0x34E1u, 0x34A1u, 0x3581u, 0x3921u, 0x3601u,
    0x33C1u, 0x3A41u, 0x3C22u, 0x3C23u, 0x3991u, 0x3541u, 0x3AD3u, 0x3AD4u,
    0x3AD5u, 0x3ED1u,
};

static uint8_t sMegaDexBankState = 0u; /* 0=unprobed, 1=base(1271), 2=mega(>=1401) */

bool bb2_mega_dex_bank_ready(void)
{
    if (sMegaDexBankState == 0u) {
        u16 hdr[2] = { 0u, 0u };
        GFL_ArcSystemReadRange(hdr, ARCID_SYSTEM_MESSAGE, 442u, 0u, sizeof(hdr));
        sMegaDexBankState = (hdr[1] >= MEGA_DEX_MIN_BANK_CNT) ? 2u : 1u;
    }
    return sMegaDexBankState == 2u;
}

int bb2_mega_dex_find_slot(uint16_t species, uint16_t form)
{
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

uint16_t bb2_mega_dex_min_form_count(uint16_t species)
{
    if (species == 0u || species >= 2048u || !bb2_mega_dex_bank_ready()) {
        return 0u;
    }
    uint16_t cnt = 0u;
    for (uint32_t i = 0u; i < MEGA_DEX_COUNT; i++) {
        uint16_t entry = kMegaDexEntries[i];
        if ((uint16_t)(entry >> 4) == species) {
            uint16_t need = (uint16_t)((entry & 0xFu) + 1u);
            if (need > cnt) {
                cnt = need;
            }
        }
    }
    return cnt;
}

uint32_t bb2_mega_dex_form_msg_id(uint16_t species, uint16_t form, uint32_t fallback_id)
{
    if (form > 0u && bb2_mega_dex_bank_ready()) {
        int slot = bb2_mega_dex_find_slot(species, form);
        if (slot >= 0) {
            return MEGA_DEX_BASE_MSG_ID + (uint32_t)slot;
        }
    }
    return fallback_id;
}

void bb2_mega_dex_register_seen(uint16_t species, uint16_t form, bool is_shiny)
{
    if (form == 0u || !bb2_mega_dex_bank_ready()) {
        return;
    }
    if (bb2_mega_dex_find_slot(species, form) < 0) {
        return;
    }
    uint16_t fc = bb2_dex_get_ext_form_count(species);
    uint16_t mfc = bb2_mega_dex_min_form_count(species);
    if (mfc > fc) {
        fc = mfc;
    }
    if (fc > form) {
        bb2_dex_ext_mark_form_seen(species, fc, form, is_shiny);
    }
}
