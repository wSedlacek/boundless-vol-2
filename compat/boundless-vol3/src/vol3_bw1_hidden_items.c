#include "vol3_bw1_hidden_items.h"
#include "vol3_bw1_offsets.h"

#include <string.h>

_Static_assert(sizeof(HiddenItem) == 10, "vol3_bw1_hidden_items.bin packs 10-byte HiddenItem records");

static HiddenItem sVol3Bw1HiddenItems[VOL3_BW1_HIDDEN_ITEM_COUNT];
static u16 sVol3Bw1HiddenItemCount;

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

bool vol3_bw1_hidden_item_flag(u32 zoneId, u16 scriptId, u16 *outFlag)
{
    u32 k = (u32)scriptId - VOL3_BW1_HIDDEN_ITEM_SCRIPT_START;
    if (!VOL3_IS_BW1_ZONE(zoneId) || scriptId < VOL3_BW1_HIDDEN_ITEM_SCRIPT_START || k >= sVol3Bw1HiddenItemCount) {
        return false;
    }
    *outFlag = (u16)(sVol3Bw1HiddenItems[k].index + HIDDEN_ITEM_FLAG_START);
    return true;
}
