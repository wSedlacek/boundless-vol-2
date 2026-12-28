#include "vol3_bw1_hidden_items.h"
#include "vol3_bw1_offsets.h"
#include "constants/arc.h"
#include "gfl/archive/archive_arc_tool.h"

#include <string.h>

_Static_assert(sizeof(HiddenItem) == 10, "vol3_bw1_hidden_items.bin packs 10-byte HiddenItem records");

static HiddenItem sVol3Bw1HiddenItems[VOL3_BW1_HIDDEN_ITEM_COUNT];
static u16 sVol3Bw1HiddenItemCount;

enum { VOL3_SINNOH_HIDDEN_MAX = 512u };
static HiddenItem sVol3SinnohHiddenItems[VOL3_SINNOH_HIDDEN_MAX];
static u16 sVol3SinnohHiddenItemCount;
static bool sVol3SinnohHiddenLoaded;

bool vol3_bw1_hidden_items_load(const uint8_t *buf, size_t len)
{
    if (buf == NULL || len != 8u + sizeof(sVol3Bw1HiddenItems) || memcmp(buf, "V3HI", 4) != 0 ||
        (buf[4] | (buf[5] << 8) | (buf[6] << 16) | ((u32)buf[7] << 24)) != VOL3_BW1_HIDDEN_ITEM_COUNT) {
        return false;
    }
    memcpy(sVol3Bw1HiddenItems, buf + 8u, sizeof(sVol3Bw1HiddenItems));
    sVol3Bw1HiddenItemCount = VOL3_BW1_HIDDEN_ITEM_COUNT;
    return true;
}

const HiddenItem *vol3_bw1_hidden_items(u16 *count)
{
    *count = sVol3Bw1HiddenItemCount;
    return sVol3Bw1HiddenItemCount != 0u ? sVol3Bw1HiddenItems : NULL;
}

const HiddenItem *vol3_sinnoh_hidden_items(u16 *count)
{
    if (!sVol3SinnohHiddenLoaded) {
        sVol3SinnohHiddenLoaded = true;
        u32 bytes = GFL_ArcSystemGetDataLength(ARCID_POKEDEX_HABITAT, VOL3_SINNOH_HIDDEN_TABLE_FILE);
        if (bytes >= sizeof(HiddenItem) && (bytes % sizeof(HiddenItem)) == 0u) {
            u32 cap = bytes / sizeof(HiddenItem);
            if (cap > VOL3_SINNOH_HIDDEN_MAX) {
                cap = VOL3_SINNOH_HIDDEN_MAX;
            }
            GFL_ArcSystemReadRange(sVol3SinnohHiddenItems, ARCID_POKEDEX_HABITAT,
                                   VOL3_SINNOH_HIDDEN_TABLE_FILE, 0u, cap * sizeof(HiddenItem));
            sVol3SinnohHiddenItemCount = (u16)cap;
        }
    }
    *count = sVol3SinnohHiddenItemCount;
    return sVol3SinnohHiddenItemCount != 0u ? sVol3SinnohHiddenItems : NULL;
}

bool vol3_bw1_hidden_item_flag(u32 zoneId, u16 scriptId, u16 *outFlag)
{
    u32 k = (u32)scriptId - VOL3_BW1_HIDDEN_ITEM_SCRIPT_START;
    if (!VOL3_IS_BW1_ZONE(zoneId) || scriptId < VOL3_BW1_HIDDEN_ITEM_SCRIPT_START || k >= sVol3Bw1HiddenItemCount) {
        return false;
    }
    *outFlag = (u16)(sVol3Bw1HiddenItems[k].index + HIDDEN_ITEM_FLAG_START);
    return true;
}
