#include "bw2_addrs.h"

// ============================================================================
// Feature: Bag Auto-Sort (OV 142 Field Bag + OV 286 Battle Bag)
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

typedef uint32_t (*fn_bag_get_pocket_ptr)(void*, uint32_t, BagSlotItem**, uint32_t*);
typedef void*    (*fn_heap_alloc)(uint32_t, uint32_t, uint32_t, const char*, uint32_t);

#define B2_BagSave_GetPocketPtr       ((fn_bag_get_pocket_ptr)0x020080FDu)
#define B2_BagSave_SortItemBlocks     ((fn_void_ptr)0x020086C1u)
#define B2_PML_ItemArcHandleCreate    ((fn_ptr_u32)0x02026721u)
#define B2_PML_ItemArcHandleReadFile  ((fn_ptr_ptr_2u32)0x0202672Du)
#define B2_PML_ItemGetParam           ((fn_u32_ptr_u32)0x02026821u)
#define B2_PML_ItemGetTMMoveID        ((fn_u32_u32)0x02026AE5u)
#define B2_BB2_ItemGetTMBitMask       ((fn_u32_u32)0x0221356Fu)
#define B2_GFL_HeapAllocate           ((fn_heap_alloc)0x0203A1FDu)
#define B2_GFL_ArcSystemReadHeapNew   ((fn_ptr_3u32)0x0204A935u)
#define B2_GFL_ArcToolFree            ((fn_void_ptr)0x0204AB0Du)

enum {
    BAG_SORT_TYPE   = 0u,
    BAG_SORT_NUMBER = 1u,
    BAG_SORT_NAME   = 2u,
    BAG_SORT_MOST   = 3u,
    BAG_SORT_FEWEST = 4u,
};

static uint32_t is_bag_autosort_enabled(void) {
    uint16_t* cfg = bb2_get_config_ptr();
    if (!cfg) return 1u;
    return (cfg[0] & BB2_CFG0_BAG_AUTOSORT_OFF_BIT) ? 0u : 1u;
}

static uint32_t bag_normalize_sort(uint32_t pocket, uint32_t sortType) {
    if (pocket == 2u) return (sortType == BAG_SORT_NAME) ? BAG_SORT_NAME : BAG_SORT_NUMBER;
    if (pocket == 4u) return (sortType == BAG_SORT_NAME) ? BAG_SORT_NAME : BAG_SORT_TYPE;
    return (sortType == BAG_SORT_NUMBER || sortType > BAG_SORT_FEWEST) ? BAG_SORT_TYPE : sortType;
}

static uint16_t* bag_get_sort_prefs_ptr(void) {
    void* sd = B2_SAVEDATA_GLOBAL_PTR;
    void* ev = sd ? B2_SaveData_GetEventWork(sd) : (void*)0;
    return ev ? B2_EventWork_GetWorkPtr(ev, BB2_WORK_BAG_SORT_PREFS) : (uint16_t*)0;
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
                uint16_t* sb = (uint16_t*)B2_GFL_MsgDataLoadStrbufNew(msgData, strId);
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
    if (!bag || !is_bag_autosort_enabled()) return;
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
    if (work && is_bag_autosort_enabled()) {
        uint8_t* param = *(uint8_t**)work;
        void* bag = param ? *(void**)param : (void*)0;
        if (bag) {
            B2_BagSave_SortItemBlocks(bag);
            bag_autosort_pockets(bag, heapId, (1u << 0) | (1u << 1) | (1u << 3));
        }
    }
    return B2_GFL_ArcSystemReadHeapNew(arcId, fileId, heapId);
}
