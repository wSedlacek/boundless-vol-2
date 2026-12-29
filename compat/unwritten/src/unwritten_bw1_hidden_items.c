#include "unwritten_bw1_hidden_items.h"
#include "unwritten_bw1_offsets.h"
#include "constants/arc.h"
#include "gfl/archive/archive_arc_tool.h"

#include <string.h>

_Static_assert(sizeof(HiddenItem) == 10, "unwritten_bw1_hidden_items.bin packs 10-byte HiddenItem records");

static HiddenItem sUnwrittenBw1HiddenItems[UNWRITTEN_BW1_HIDDEN_ITEM_COUNT];
static u16 sUnwrittenBw1HiddenItemCount;

enum { UNWRITTEN_SINNOH_HIDDEN_MAX = 512u };
static HiddenItem sUnwrittenSinnohHiddenItems[UNWRITTEN_SINNOH_HIDDEN_MAX];
static u16 sUnwrittenSinnohHiddenItemCount;
static bool sUnwrittenSinnohHiddenLoaded;

bool unwritten_bw1_hidden_items_load(const uint8_t *buf, size_t len)
{
    if (buf == NULL || len != 8u + sizeof(sUnwrittenBw1HiddenItems) || memcmp(buf, "V3HI", 4) != 0 ||
        (buf[4] | (buf[5] << 8) | (buf[6] << 16) | ((u32)buf[7] << 24)) != UNWRITTEN_BW1_HIDDEN_ITEM_COUNT) {
        return false;
    }
    memcpy(sUnwrittenBw1HiddenItems, buf + 8u, sizeof(sUnwrittenBw1HiddenItems));
    sUnwrittenBw1HiddenItemCount = UNWRITTEN_BW1_HIDDEN_ITEM_COUNT;
    return true;
}

const HiddenItem *unwritten_bw1_hidden_items(u16 *count)
{
    *count = sUnwrittenBw1HiddenItemCount;
    return sUnwrittenBw1HiddenItemCount != 0u ? sUnwrittenBw1HiddenItems : NULL;
}

const HiddenItem *unwritten_sinnoh_hidden_items(u16 *count)
{
    if (!sUnwrittenSinnohHiddenLoaded) {
        sUnwrittenSinnohHiddenLoaded = true;
        u32 bytes = GFL_ArcSystemGetDataLength(ARCID_POKEDEX_HABITAT, UNWRITTEN_SINNOH_HIDDEN_TABLE_FILE);
        if (bytes >= sizeof(HiddenItem) && (bytes % sizeof(HiddenItem)) == 0u) {
            u32 cap = bytes / sizeof(HiddenItem);
            if (cap > UNWRITTEN_SINNOH_HIDDEN_MAX) {
                cap = UNWRITTEN_SINNOH_HIDDEN_MAX;
            }
            GFL_ArcSystemReadRange(sUnwrittenSinnohHiddenItems, ARCID_POKEDEX_HABITAT,
                                   UNWRITTEN_SINNOH_HIDDEN_TABLE_FILE, 0u, cap * sizeof(HiddenItem));
            sUnwrittenSinnohHiddenItemCount = (u16)cap;
        }
    }
    *count = sUnwrittenSinnohHiddenItemCount;
    return sUnwrittenSinnohHiddenItemCount != 0u ? sUnwrittenSinnohHiddenItems : NULL;
}

bool unwritten_bw1_hidden_item_flag(u32 zoneId, u16 scriptId, u16 *outFlag)
{
    u32 k = (u32)scriptId - UNWRITTEN_BW1_HIDDEN_ITEM_SCRIPT_START;
    if (!UNWRITTEN_IS_BW1_ZONE(zoneId) || scriptId < UNWRITTEN_BW1_HIDDEN_ITEM_SCRIPT_START || k >= sUnwrittenBw1HiddenItemCount) {
        return false;
    }
    *outFlag = (u16)(sUnwrittenBw1HiddenItems[k].index + HIDDEN_ITEM_FLAG_START);
    return true;
}
