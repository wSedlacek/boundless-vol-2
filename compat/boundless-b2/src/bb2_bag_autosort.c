#include "bb2_bag_autosort.h"
#include "bb2_collection.h"
#include "bb2_ext_save.h"

#include "types.h"
#include "constants/arc.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/heap/heap.h"
#include "gfl/text/text_message_data.h"
#include "gfl/text/text_string_buffer.h"
#include "pml/pml_item.h"
#include "system/save_data/save_data_bag.h"

#include <string.h>

#define BB2_WORK_BAG_SORT_PREFS 0x50BFu

typedef struct {
    u32 k[3];
    BagItem slot;
} Bb2BagSortRec;

static uint32_t normalize_sort(uint32_t pocket, uint32_t sort_type)
{
    if (pocket == 2u) {
        return (sort_type == BB2_BAG_SORT_NAME) ? BB2_BAG_SORT_NAME : BB2_BAG_SORT_NUMBER;
    }
    if (pocket == 4u) {
        return (sort_type == BB2_BAG_SORT_NAME) ? BB2_BAG_SORT_NAME : BB2_BAG_SORT_TYPE;
    }
    return (sort_type == BB2_BAG_SORT_NUMBER || sort_type > BB2_BAG_SORT_FEWEST) ? BB2_BAG_SORT_TYPE : sort_type;
}

static uint32_t get_saved_sort(uint32_t pocket)
{
    uint16_t *p = (pocket < 5u) ? bb2_event_work_get_work_ptr(BB2_WORK_BAG_SORT_PREFS) : NULL;
    uint32_t code = (p != NULL) ? (((uint32_t)(*p) >> (pocket * 3u)) & 7u) : 0u;
    uint32_t raw = (code >= 1u && code <= 5u) ? (code - 1u)
                                              : ((pocket == 2u) ? BB2_BAG_SORT_NUMBER : BB2_BAG_SORT_TYPE);
    return normalize_sort(pocket, raw);
}

void bb2_bag_save_pocket_sort_pref(uint32_t pocket, uint32_t sort_type)
{
    if (pocket >= 5u) {
        return;
    }
    uint16_t *p = bb2_event_work_get_work_ptr(BB2_WORK_BAG_SORT_PREFS);
    if (p == NULL) {
        return;
    }
    uint32_t shift = pocket * 3u;
    uint32_t norm = normalize_sort(pocket, sort_type);
    *p = (uint16_t)(((*p) & ~(7u << shift)) | ((norm + 1u) << shift));
}

static bool rec_gt(const Bb2BagSortRec *a, const Bb2BagSortRec *b)
{
    for (u32 i = 0u; i < 3u; ++i) {
        if (a->k[i] != b->k[i]) {
            return a->k[i] > b->k[i];
        }
    }
    return a->slot.item > b->slot.item;
}

static u32 item_tm_sort_key(u16 id)
{
    int extra = bb2_extra_tmhm_find_index(id);
    if (extra >= 0) {
        u16 nf = bb2_extra_tmhm_num_flags(id);
        /* Sort HMs after TMs, matching TM01..TM199 then HM01..HM07 */
        if (bb2_extra_tmhm_is_hm(id)) {
            return 1000u + (u32)(nf & 0xFFu);
        }
        return (u32)(nf & 0xFFu);
    }
    if (id >= 328u && id <= 419u) {
        return (u32)(id - 328u + 1u); /* TM01..TM92 */
    }
    if (id >= 618u && id <= 620u) {
        return (u32)(id - 618u + 93u); /* TM93..TM95 */
    }
    if (id >= 420u && id <= 425u) {
        return 1000u + (u32)(id - 420u + 1u); /* HM01..HM06 */
    }
    return 2000u + (u32)id;
}

static void sort_pocket_impl(BagSave *bag, uint32_t pocket, uint32_t sort_type, HeapID heap_id)
{
    if (bag == NULL || pocket >= 5u) {
        return;
    }
    u32 max = 0u;
    BagItem *items = BagSave_GetPocketItems(bag, pocket, &max);
    if (items == NULL || max <= 1u) {
        return;
    }

    u32 count = 0u;
    for (u32 i = 0u; i < max; ++i) {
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
    if (count <= 1u) {
        return;
    }

    Bb2BagSortRec *arr = GFL_HeapAllocate(heap_id, count * (u32)sizeof(Bb2BagSortRec), FALSE, "bb2_bag_autosort.c", 1);
    if (arr == NULL) {
        return;
    }

    sort_type = normalize_sort(pocket, sort_type);
    MessageData *msg_data = NULL;
    if (sort_type == BB2_BAG_SORT_NAME) {
        msg_data = GFL_MessageSystemLoadData(FALSE, ARCID_SYSTEM_MESSAGE, (pocket == 2u) ? 403u : 64u, heap_id);
    }

    for (u32 i = 0u; i < count; ++i) {
        u16 id = items[i].item;
        u16 cnt = items[i].count;
        arr[i].slot = items[i];
        arr[i].k[0] = 0u;
        arr[i].k[1] = 0u;
        arr[i].k[2] = 0u;

        if (sort_type == BB2_BAG_SORT_NAME) {
            if (msg_data != NULL) {
                u32 str_id = (pocket == 2u) ? (u32)PML_ItemGetTMMoveID(id) : (u32)id;
                StringBuf *sb = GFL_MessageDataLoadStringBufferNew(msg_data, str_id);
                if (sb != NULL) {
                    const u16 *ch = GFL_StringBufGetStringPtr(sb);
                    for (u32 k = 0u; k < 12u; ++k) {
                        u16 c = ch[k];
                        if (c == 0xFFFFu || c == 0u) {
                            break;
                        }
                        if (c >= 'a' && c <= 'z') {
                            c = (u16)(c - 32u);
                        } else if (c == 0x00E9u || c == 0x00C9u) {
                            c = 'E';
                        }
                        u32 b = (c <= 0x7Eu) ? (u32)c : 0x7Fu;
                        arr[i].k[k >> 2] |= b << ((3u - (k & 3u)) * 8u);
                    }
                    GFL_StringBufFree(sb);
                }
            }
        } else if (sort_type == BB2_BAG_SORT_NUMBER) {
            arr[i].k[0] = item_tm_sort_key(id);
        } else {
            u32 kind = 0u, sidx = 0u;
            ItemData *data = PML_ItemReadDataFile(id, ITEM_FILE_DATA, heap_id);
            if (data != NULL) {
                kind = (u32)PML_ItemGetParam(data, ITEM_PARAM_KIND);
                sidx = (u32)PML_ItemGetParam(data, ITEM_PARAM_SORT_INDEX);
                GFL_HeapFree(data);
            }
            if (sort_type == BB2_BAG_SORT_TYPE) {
                arr[i].k[0] = kind;
                arr[i].k[1] = sidx;
            } else {
                u32 c = (cnt > 999u) ? 999u : (u32)cnt;
                arr[i].k[0] = (sort_type == BB2_BAG_SORT_MOST) ? (999u - c) : c;
                arr[i].k[1] = kind;
                arr[i].k[2] = sidx;
            }
        }
    }

    if (msg_data != NULL) {
        GFL_MessageDataFree(msg_data);
    }

    /* Shell sort (fast, zero recursion, zero extra allocation) */
    for (u32 gap = count >> 1; gap > 0u; gap >>= 1) {
        for (u32 i = gap; i < count; ++i) {
            Bb2BagSortRec tmp = arr[i];
            u32 j = i;
            while (j >= gap && rec_gt(&arr[j - gap], &tmp)) {
                arr[j] = arr[j - gap];
                j -= gap;
            }
            arr[j] = tmp;
        }
    }

    for (u32 i = 0u; i < count; ++i) {
        items[i] = arr[i].slot;
    }
    GFL_HeapFree(arr);
}

void bb2_bag_sort_pocket(void *bag_save, uint32_t pocket, uint32_t sort_type, int heap_id)
{
    sort_pocket_impl((BagSave *)bag_save, pocket, sort_type, (HeapID)heap_id);
}

static void autosort_pockets(BagSave *bag, HeapID heap_id, u32 pocket_mask)
{
    if (bag == NULL || !bb2_col_is_bag_autosort_enabled()) {
        return;
    }
    for (uint32_t p = 0u; p < 5u; ++p) {
        if ((pocket_mask & (1u << p)) != 0u) {
            sort_pocket_impl(bag, p, get_saved_sort(p), heap_id);
        }
    }
}

void bb2_bag_autosort_field_bag(void *bag_save, int heap_id)
{
    autosort_pockets((BagSave *)bag_save, (HeapID)heap_id, 0x1Fu);
}

void bb2_bag_autosort_battle_bag(void *bag_save, int heap_id)
{
    autosort_pockets((BagSave *)bag_save, (HeapID)heap_id, (1u << 0) | (1u << 1) | (1u << 3));
}
